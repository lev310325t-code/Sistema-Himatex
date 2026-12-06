from datetime import date
import csv
import io
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models as m, schemas as s, services as svc
from .auth import current_user, hasher, token_for
from .config import settings
from .database import get_db

app = FastAPI(title='Sistema-Himatex', version='1.0.0')
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(','), allow_credentials=False,
                   allow_methods=['*'], allow_headers=['*'])
DB = Depends(get_db)
AUTH = Depends(current_user)


def record(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name != 'password_hash'}


@app.exception_handler(IntegrityError)
async def conflict(request: Request, exc):
    return JSONResponse(status_code=409, content={'detail': 'Código duplicado o datos que incumplen las restricciones de la base de datos.'})


@app.get('/api/health')
def health(db: Session = DB):
    db.execute(text('SELECT 1'))
    return {'status': 'ok'}


@app.post('/api/auth/login')
def login(data: s.Login, db: Session = DB):
    user = db.scalar(select(m.User).where(m.User.username == data.username.strip().lower()))
    if not user or not user.active or user.role not in {'administrador', 'supervisor'} or not hasher.verify(data.password, user.password_hash):
        raise HTTPException(401, 'Usuario o contraseña incorrectos.')
    return {'access_token': token_for(user), 'token_type': 'bearer', 'username': user.username, 'role': user.role}


@app.get('/api/products')
def products(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Product).order_by(m.Product.id))]


@app.post('/api/products', status_code=201)
def create_product(data: s.ProductIn, db: Session = DB, user=AUTH):
    from .v2 import permit, audit
    permit(user, 'administrador', 'supervisor')
    audit(db, user, 'create_product', str(identifier) if 'identifier' in locals() else 'alta')
    from .v2 import category_check
    category_check(db, data.category)
    p = m.Product(**data.model_dump())
    db.add(p)
    db.commit()
    return record(p)


@app.put('/api/products/{identifier}')
def update_product(identifier: int, data: s.ProductIn, db: Session = DB, user=AUTH):
    from .v2 import permit, audit
    permit(user, 'administrador', 'supervisor')
    audit(db, user, 'update_product', str(identifier) if 'identifier' in locals() else 'alta')
    from .v2 import category_check
    category_check(db, data.category)
    p = svc.require(db, m.Product, identifier)
    for key, value in data.model_dump().items():
        setattr(p, key, value)
    db.commit()
    return record(p)


@app.get('/api/materials')
def materials(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Material).order_by(m.Material.id))]


@app.post('/api/materials', status_code=201)
def create_material(data: s.MaterialIn, db: Session = DB, user=AUTH):
    from .v2 import permit, audit
    permit(user, 'administrador', 'supervisor')
    audit(db, user, 'create_material', str(identifier) if 'identifier' in locals() else 'alta')
    item = m.Material(**data.model_dump())
    db.add(item)
    db.commit()
    return record(item)


@app.put('/api/materials/{identifier}')
def update_material(identifier: int, data: s.MaterialIn, db: Session = DB, user=AUTH):
    from .v2 import permit, audit
    permit(user, 'administrador', 'supervisor')
    audit(db, user, 'update_material', str(identifier) if 'identifier' in locals() else 'alta')
    svc.inventory_lock(db)
    item = svc.require(db, m.Material, identifier)
    if data.unit != item.unit:
        raise HTTPException(409, 'Crea otro material para cambiar de unidad y evitar mezclar cantidades.')
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    db.commit()
    return record(item)


@app.get('/api/products/{identifier}/recipe')
def recipe(identifier: int, db: Session = DB, user=AUTH):
    p = svc.require(db, m.Product, identifier)
    return {'confirmed': p.recipe_confirmed, 'lines': [record(x) for x in db.scalars(select(m.RecipeLine).where(m.RecipeLine.product_id == identifier))]}


@app.put('/api/products/{identifier}/recipe')
def save_recipe(identifier: int, data: s.RecipeIn, db: Session = DB, user=AUTH):
    from .v2 import permit, audit
    permit(user, 'administrador', 'supervisor')
    audit(db, user, 'save_recipe', str(identifier) if 'identifier' in locals() else 'alta')
    svc.inventory_lock(db)
    p = svc.require(db, m.Product, identifier)
    for line in data.lines:
        svc.require(db, m.Material, line.material_id)
    db.execute(delete(m.RecipeLine).where(m.RecipeLine.product_id == identifier))
    db.add_all(m.RecipeLine(product_id=identifier, **line.model_dump()) for line in data.lines)
    p.recipe_confirmed = data.confirmed
    db.commit()
    return {'message': 'Ficha técnica guardada.'}


@app.get('/api/simulator')
def simulator(product_id: int, quantity: int = Query(gt=0, le=100000), db: Session = DB, user=AUTH):
    return svc.simulate(db, product_id, quantity)


@app.get('/api/sales/export')
def export_sales(db: Session = DB, user=AUTH):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['fecha', 'producto_id', 'sku', 'cantidad', 'precio_unitario', 'total_bs', 'canal'])
    for sale, p in db.execute(select(m.Sale, m.Product).join(m.Product, m.Sale.product_id == m.Product.id).order_by(m.Sale.date, m.Sale.id)):
        writer.writerow([sale.date, p.id, p.sku, sale.quantity, sale.unit_price, sale.total_amount, sale.channel])
    return StreamingResponse(iter([output.getvalue()]), media_type='text/csv; charset=utf-8', headers={'Content-Disposition': 'attachment; filename=ventas.csv'})


@app.get('/api/sales')
def sales(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Sale).order_by(m.Sale.id.desc()).limit(200))]


@app.get('/api/dashboard')
def dashboard(db: Session = DB, user=AUTH):
    sales = db.scalars(select(m.Sale).where(m.Sale.date >= date.today().replace(day=1), m.Sale.date <= date.today())).all()
    products = db.scalars(select(m.Product)).all()
    materials = db.scalars(select(m.Material)).all()
    return {'monthly_sales': sum(x.total_amount for x in sales),
            'monthly_units': sum(x.quantity for x in sales), 'finished_units': sum(x.stock for x in products),
            'active_orders': len(db.scalars(select(m.Production).where(m.Production.status.in_(['pendiente', 'en_produccion']))).all()),
            'alerts': [f'{x.name} ({x.color}): {x.stock} {x.unit}; mínimo {x.minimum}.' for x in materials if x.stock < x.minimum],
            'pending_recipes': sum(not x.recipe_confirmed for x in products)}


@app.get('/api/planning')
def planning(months: int = Query(default=3, ge=1, le=12), safety: int = Query(default=0, ge=0, le=10000), db: Session = DB, user=AUTH):
    return svc.baseline_plan(db, months, safety)

from .v2 import router
app.include_router(router)
