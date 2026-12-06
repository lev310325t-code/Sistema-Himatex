from datetime import date
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select, text
from .models import Material, Movement, Product, Production, ProductionMaterial, RecipeLine, Sale


def inventory_lock(db):
    # Serializa las escrituras de inventario en PostgreSQL. Se libera al terminar la transacción.
    # Suficiente para una pequeña empresa; se puede pasar a bloqueos por artículo al escalar.
    if db.bind.dialect.name == 'postgresql':
        db.execute(text('SELECT pg_advisory_xact_lock(690855)'))


def require(db, model, identifier):
    obj = db.get(model, identifier)
    if obj is None:
        raise HTTPException(404, 'Registro no encontrado.')
    return obj


def movement(db, user, quantity, reason, *, product_id=None, material_id=None):
    db.add(Movement(product_id=product_id, material_id=material_id, quantity=quantity, reason=reason, user_id=user.id))


def simulate(db, product_id, quantity):
    p = require(db, Product, product_id)
    recipe = db.scalars(select(RecipeLine).where(RecipeLine.product_id == p.id)).all()
    rows = []
    capacity = None
    for line in recipe:
        m = require(db, Material, line.material_id)
        needed = line.quantity * quantity
        units = int(m.stock // line.quantity)
        capacity = units if capacity is None else min(capacity, units)
        rows.append({'material_id': m.id, 'material': m.name, 'color': m.color, 'unit': m.unit,
                     'required': float(needed), 'available': float(m.stock), 'missing': float(max(Decimal(0), needed - m.stock))})
    return {'product_id': p.id, 'quantity': quantity, 'confirmed': p.recipe_confirmed,
            'capacity': capacity if p.recipe_confirmed else None, 'materials': rows}


def month_back(d, offset):
    index = d.year * 12 + d.month - 1 - offset
    return date(index // 12, index % 12 + 1, 1)


def baseline_plan(db, months=3, safety=0):
    # Promedio de meses cerrados. No es un modelo ML entrenado ni demanda no observada.
    from .config import settings
    today = date.today()
    cutoff = today.replace(day=1)
    start = month_back(cutoff, months)
    all_sales = db.scalars(select(Sale).where(Sale.date < cutoff)).all()
    rows = []
    for p in db.scalars(select(Product).order_by(Product.id)):
        history = [s for s in all_sales if s.product_id == p.id]
        # Exige una venta previa al período para no contar como cero un historial que aún no existía.
        try:
            coverage_ok = date.fromisoformat(settings.history_complete_start) <= start and date.fromisoformat(settings.history_complete_end) >= cutoff.fromordinal(cutoff.toordinal() - 1)
        except ValueError:
            coverage_ok = False
        sufficient = coverage_ok and any(s.date < start for s in history)
        units = sum(s.quantity for s in history if s.date >= start)
        forecast = int((Decimal(units) / months).to_integral_value(rounding='ROUND_CEILING')) if sufficient else None
        underway = sum(o.quantity - o.received for o in db.scalars(select(Production).where(
            Production.product_id == p.id, Production.status.in_(['pendiente', 'en_produccion']))))
        recommended = max(0, forecast + safety - p.stock - underway) if forecast is not None else None
        rows.append({'product_id': p.id, 'sku': p.sku, 'product': p.name, 'color': p.color,
                     'stock': p.stock, 'scheduled': underway, 'forecast': forecast, 'safety': safety,
                     'recommended': recommended, 'recipe_confirmed': p.recipe_confirmed,
                     'status': 'estimación básica' if sufficient else 'historial insuficiente o cobertura sin verificar'})
    return {'method': 'Promedio de ventas de meses cerrados; referencia inicial, sin ML entrenado.',
            'period_start': str(start), 'period_end_exclusive': str(cutoff), 'months': months, 'rows': rows}
