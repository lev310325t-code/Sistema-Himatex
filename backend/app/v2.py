"""Documentos transaccionales y circuito de producción de la versión 0.2."""
from datetime import date
from decimal import Decimal
from io import BytesIO, StringIO
from typing import Literal
import csv
from xml.sax.saxutils import escape
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, ConfigDict, model_validator
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from . import models as m, services as svc
from .database import get_db
from .auth import current_user, hasher

router = APIRouter(prefix='/api')
DB = Depends(get_db)
AUTH = Depends(current_user)
ROLES = ['administrador', 'supervisor', 'almacen', 'ventas']
PERMISSIONS = {'administrador': ['catalogos', 'fichas', 'ordenes', 'almacen', 'ventas', 'usuarios', 'reportes'],
               'supervisor': ['catalogos', 'fichas', 'ordenes', 'almacen', 'ventas', 'reportes'],
               'almacen': ['almacen', 'reportes'], 'ventas': ['ventas', 'reportes']}
KINDS = Literal['inicial_lana', 'compra_lana', 'salida_lana', 'devolucion_lana', 'recepcion_produccion', 'inicial_prendas', 'salida_prendas', 'venta']
MATERIAL_KINDS = {'inicial_lana', 'compra_lana', 'salida_lana', 'devolucion_lana'}


def permit(user, *roles):
    if user.role not in roles:
        raise HTTPException(403, 'Tu cargo no permite realizar esta operación.')


def audit(db, user, action, detail):
    db.add(m.Audit(user_id=user.id, action=action, detail=detail[:500]))


def record(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns if c.name != 'password_hash'}


def category_check(db, name):
    if not db.scalar(select(m.Catalog).where(m.Catalog.kind == 'categoria', m.Catalog.name == name, m.Catalog.active == True)):
        raise HTTPException(422, 'Registra primero una categoría activa en Parámetros.')


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, allow_inf_nan=False)


class CatalogIn(Strict):
    kind: Literal['categoria', 'modelo', 'color', 'unidad', 'motivo_salida', 'fabricante', 'cliente', 'proveedor']
    name: str = Field(min_length=1, max_length=120)
    contact: str = Field(default='', max_length=150)
    active: bool = True
    color_code: str | None = Field(default=None, min_length=1, max_length=24, pattern=r'^[A-Za-z0-9_-]+$')
    color_name: str | None = Field(default=None, min_length=1, max_length=60)
    manufacturer_id: int | None = Field(default=None, gt=0)
    color_hex: str | None = Field(default=None, pattern=r'^#[0-9a-fA-F]{6}$')

    # Configuración de bolsas por fabricante
    bag_weight_kg: Decimal | None = Field(
        default=None, gt=0, max_digits=14, decimal_places=4
    )
    bag_reference_price: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )

    @model_validator(mode='after')
    def color_fields(self):
        if any(x is not None for x in (self.color_code, self.color_name, self.manufacturer_id, self.color_hex)):
            if self.kind != 'color' or not self.color_code or not self.color_name:
                raise ValueError('El color requiere código y nombre; estos campos son exclusivos de colores.')
            self.color_code = self.color_code.upper()

        if self.kind != 'fabricante':
            if self.bag_weight_kg is not None or self.bag_reference_price is not None:
                raise ValueError('El peso y precio por bolsa son exclusivos de fabricantes.')

        return self


def validate_color(db, data, identifier=None):
    if not data.color_code:
        return
    if data.manufacturer_id:
        maker = db.get(m.Catalog, data.manufacturer_id)
        if not maker or maker.kind != 'fabricante' or (not maker.active and (identifier is None or db.get(m.Catalog, identifier).manufacturer_id != maker.id)):
            raise HTTPException(422, 'Selecciona un fabricante activo.')
    q = select(m.Catalog).where(m.Catalog.color_code == data.color_code,
        func.coalesce(m.Catalog.manufacturer_id, 0) == (data.manufacturer_id or 0))
    if identifier is not None:
        q = q.where(m.Catalog.id != identifier)
    if db.scalar(q):
        raise HTTPException(409, 'El código ya existe para ese fabricante (o sin fabricante confirmado).')


class UserIn(Strict):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False, allow_inf_nan=False)
    username: str = Field(min_length=5, max_length=80)
    password: str = Field(min_length=8, max_length=12)
    role: Literal['administrador', 'supervisor']

    @model_validator(mode='after')
    def password_policy(self):
        self.username = self.username.lower()
        from .security import check_credentials
        check_credentials(self.username, self.password)
        p = self.password
        if not (any(c.isupper() for c in p) and any(c.islower() for c in p) and any(c.isdigit() for c in p) and any(not c.isalnum() for c in p)):
            raise ValueError('La contraseña requiere mayúscula, minúscula, número y símbolo.')
        return self


class UserAccess(Strict):
    role: Literal['administrador', 'supervisor']
    active: bool


class DocLine(Strict):
    item_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=4)
    price: Decimal = Field(default=0, ge=0, max_digits=12, decimal_places=2)
    unit: Literal['kg', 'unidad', 'docena', 'bolsa'] = 'unidad'
    bag_weight_kg: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=4)


class DocIn(Strict):
    request_key: str = Field(min_length=8, max_length=80)
    kind: KINDS
    date: date
    reference: str = Field(default='', max_length=120)
    notes: str = Field(default='', max_length=500)
    party_id: int | None = Field(default=None, gt=0)
    order_id: int | None = Field(default=None, gt=0)
    lines: list[DocLine] = Field(min_length=1, max_length=100)

    @model_validator(mode='after')
    def validate_lines(self):
        if self.date > date.today():
            raise ValueError('No se permiten fechas futuras.')
        if len({x.item_id for x in self.lines}) != len(self.lines):
            raise ValueError('Combina las cantidades de un mismo artículo en una sola fila.')
        if self.kind == 'salida_prendas' and len(self.notes) < 5:
            raise ValueError('Indica el motivo de salida: baja, donación u otro, con al menos cinco caracteres.')
        for x in self.lines:
            if x.unit == 'bolsa':
                if self.kind != 'compra_lana' or x.quantity != x.quantity.to_integral_value() or x.bag_weight_kg is None or x.price <= 0:
                    raise ValueError('La compra por bolsa requiere bolsas enteras, peso y precio positivo por bolsa.')
                if x.quantity * x.bag_weight_kg >= Decimal('10000000000'):
                    raise ValueError('La cantidad en kg supera el límite permitido.')
                continue
            if x.bag_weight_kg is not None:
                raise ValueError('El peso por bolsa solo corresponde a compras por bolsa.')
            if self.kind in MATERIAL_KINDS and x.unit != 'kg':
                raise ValueError('La lana se registra en kg.')
            if self.kind not in MATERIAL_KINDS and (x.unit == 'kg' or x.quantity != int(x.quantity)):
                raise ValueError('Las prendas requieren cantidades enteras y unidad o docena.')
            if self.kind != 'venta' and self.kind not in MATERIAL_KINDS and x.unit != 'unidad':
                raise ValueError('La recepción de prendas se registra en unidades.')
        return self


class OrderIn(Strict):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100000)
    responsible: str = Field(min_length=1, max_length=120)


class CloseIn(Strict):
    reason: str = Field(min_length=5, max_length=300)


@router.get('/auth/me')
def me(user=AUTH):
    return {**record(user), 'permissions': PERMISSIONS[user.role]}


@router.get('/catalogs')
def catalogs(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Catalog).order_by(m.Catalog.kind, m.Catalog.name))]


@router.post('/catalogs', status_code=201)
def create_catalog(data: CatalogIn, db: Session = DB, user=AUTH):
    if data.kind == 'cliente':
        permit(user, 'administrador', 'supervisor', 'ventas')
    else:
        permit(user, 'administrador', 'supervisor')
    validate_color(db, data)
    if data.color_code:
        # Stable reference for existing product/material string fields, max 80 characters.
        suffix = f' [F{data.manufacturer_id}]' if data.manufacturer_id else ''
        data.name = f'{data.color_code} - {data.color_name}'[:80-len(suffix)] + suffix
    if db.scalar(select(m.Catalog).where(m.Catalog.kind == data.kind, func.lower(m.Catalog.name) == data.name.lower())):
        raise HTTPException(409, 'Ya existe ese registro en el catálogo.')
    item = m.Catalog(**data.model_dump())
    db.add(item)
    audit(db, user, 'alta_catalogo', f'{data.kind}: {data.name}')
    db.commit()
    return record(item)


@router.put('/catalogs/{identifier}')
def update_catalog(identifier: int, data: CatalogIn, db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor')
    item = svc.require(db, m.Catalog, identifier)
    # Category/model/color stored by name in product v0.2; avoid orphaning historical references.
    if data.kind != item.kind or (item.kind in {'categoria', 'modelo', 'color'} and data.name != item.name):
        raise HTTPException(409, 'Conserva el tipo y nombre de parámetros; puedes desactivarlos y crear otros.')
    metadata = {'color_code', 'color_name', 'manufacturer_id', 'color_hex'}
    if metadata.intersection(data.model_fields_set) and not data.color_code:
        raise HTTPException(422, 'No se pueden borrar los datos de identificación del color.')
    validate_color(db, data, identifier)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    audit(db, user, 'cambio_catalogo', str(identifier))
    db.commit()
    return record(item)


@router.get('/users')
def users(db: Session = DB, user=AUTH):
    permit(user, 'administrador')
    return {'roles': {k: v for k, v in PERMISSIONS.items() if k in {'administrador', 'supervisor'}}, 'users': [record(x) for x in db.scalars(select(m.User).order_by(m.User.id))]}


@router.post('/users', status_code=201)
def create_user(data: UserIn, db: Session = DB, user=AUTH):
    permit(user, 'administrador')
    item = m.User(username=data.username, password_hash=hasher.hash(data.password), role=data.role)
    db.add(item)
    audit(db, user, 'alta_usuario', data.username)
    db.commit()
    return record(item)


@router.put('/users/{identifier}/access')
def access(identifier: int, data: UserAccess, db: Session = DB, user=AUTH):
    permit(user, 'administrador')
    svc.inventory_lock(db)
    item = svc.require(db, m.User, identifier)
    if identifier == user.id and (not data.active or data.role != 'administrador'):
        raise HTTPException(409, 'No puedes quitar tu propio acceso de administrador.')
    item.active, item.role = data.active, data.role
    audit(db, user, 'cambio_acceso', f'{identifier}: {data.role}; activo={data.active}')
    db.commit()
    return record(item)


@router.get('/audit')
def audit_list(db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor')
    return [record(x) for x in db.scalars(select(m.Audit).order_by(m.Audit.id.desc()).limit(500))]


@router.get('/production')
def orders(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Production).order_by(m.Production.id.desc()))]


@router.post('/production', status_code=201)
def create_order(data: OrderIn, db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor')
    svc.inventory_lock(db)
    p = svc.require(db, m.Product, data.product_id)
    recipe = db.scalars(select(m.RecipeLine).where(m.RecipeLine.product_id == p.id)).all()
    if not p.recipe_confirmed or not recipe:
        raise HTTPException(409, 'Confirma consumos medidos en la ficha antes de emitir la orden.')
    item = m.Production(**data.model_dump(), recipe_snapshot=[{'material_id': x.material_id, 'quantity': str(x.quantity * data.quantity)} for x in recipe])
    db.add(item)
    audit(db, user, 'crear_orden', p.sku)
    db.commit()
    return record(item)


def order_materials(db, order_id):
    result = {}
    for doc in db.scalars(select(m.Document).where(m.Document.order_id == order_id, m.Document.status == 'confirmado')):
        if doc.kind in {'salida_lana', 'devolucion_lana'}:
            for x in doc.lines:
                key = x['item_id']
                result[key] = result.get(key, Decimal(0)) + Decimal(x['quantity']) * (-1 if doc.kind == 'devolucion_lana' else 1)
    return result


@router.get('/production/{identifier}/consumption')
def consumption(identifier: int, db: Session = DB, user=AUTH):
    order = svc.require(db, m.Production, identifier)
    net = order_materials(db, identifier)
    standard = {x['material_id']: Decimal(x['quantity']) for x in order.recipe_snapshot}
    return {'order': record(order), 'materials': [{'material_id': k, 'standard': standard.get(k, 0), 'net_delivered': net.get(k, 0),
        'per_received': net.get(k, 0) / order.received if order.received and order.status == 'terminada' else None} for k in sorted(set(net) | set(standard))],
        'note': 'La entrega neta incluye merma y trabajo en curso. Solo interpretar como consumo al cerrar y conciliar devoluciones.'}


@router.post('/production/{identifier}/close')
def close(identifier: int, data: CloseIn, db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor')
    svc.inventory_lock(db)
    order = svc.require(db, m.Production, identifier)
    if order.status in {'terminada', 'cancelada'}:
        raise HTTPException(409, 'La orden ya está cerrada.')
    net = order_materials(db, identifier)
    order.status = 'cancelada' if not order.received and not any(net.values()) else 'terminada'
    order.close_reason = data.reason
    audit(db, user, 'cerrar_orden', f'OP-{identifier}: {data.reason}')
    db.commit()
    return record(order)


def doc_permission(user, kind):
    if kind == 'venta':
        permit(user, 'administrador', 'supervisor', 'ventas')
    else:
        permit(user, 'administrador', 'supervisor', 'almacen')


def base_quantity(line):
    if line.unit == 'bolsa':
        return line.quantity * line.bag_weight_kg
    return line.quantity * (12 if line.unit == 'docena' else 1)


def validate_bag_weights(db, data, previous=None):
    old = {x['item_id']: x for x in (previous or [])}
    for line in data.lines:
        if line.unit != 'bolsa':
            continue
        prior = old.get(line.item_id)
        if prior and prior.get('unit') == 'bolsa' and Decimal(str(prior['bag_weight_kg'])) == line.bag_weight_kg:
            continue
        material = svc.require(db, m.Material, line.item_id)
        color = db.scalar(select(m.Catalog).where(m.Catalog.kind == 'color', m.Catalog.name == material.color))
        maker = db.get(m.Catalog, color.manufacturer_id) if color and color.manufacturer_id else None
        if not maker or maker.kind != 'fabricante' or not maker.active or maker.bag_weight_kg is None:
            raise HTTPException(422, 'Configura el peso por bolsa del fabricante de esta lana.')
        if line.bag_weight_kg != maker.bag_weight_kg:
            raise HTTPException(422, 'El peso por bolsa cambió. Quita la fila y vuelve a agregarla.')


def validate_doc_refs(db, data):
    if data.party_id:
        party = svc.require(db, m.Catalog, data.party_id)
        expected = 'cliente' if data.kind == 'venta' else 'proveedor'
        if not party.active or party.kind != expected:
            raise HTTPException(422, f'Selecciona un {expected} activo.')
    if data.kind == 'compra_lana' and not data.party_id:
        raise HTTPException(422, 'La compra requiere proveedor.')
    if data.kind in {'salida_lana', 'devolucion_lana', 'recepcion_produccion'}:
        if not data.order_id:
            raise HTTPException(422, 'Selecciona una orden de producción.')
        order = svc.require(db, m.Production, data.order_id)
        if order.status in {'terminada', 'cancelada'}:
            raise HTTPException(409, 'La orden está cerrada.')
    elif data.order_id:
        raise HTTPException(422, 'Este documento no requiere orden de producción.')
    for x in data.lines:
        item = svc.require(db, m.Material if data.kind in MATERIAL_KINDS else m.Product, x.item_id)
        if data.kind in MATERIAL_KINDS and item.unit != 'kg':
            raise HTTPException(422, 'Esta versión gestiona lana en kg. No mezcles unidades.')
        if data.kind == 'recepcion_produccion' and x.item_id != order.product_id:
            raise HTTPException(422, 'La prenda debe corresponder a la orden.')


@router.get('/documents')
def docs(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Document).order_by(m.Document.id.desc()))]


@router.post('/documents', status_code=201)
def create_doc(data: DocIn, db: Session = DB, user=AUTH):
    doc_permission(user, data.kind)
    existing = db.scalar(select(m.Document).where(m.Document.request_key == data.request_key))
    if existing:
        if existing.user_id != user.id:
            raise HTTPException(409, 'La referencia de solicitud ya está usada.')
        original = DocIn(**{k: getattr(existing, k) for k in DocIn.model_fields})
        if original.model_dump() != data.model_dump():
            raise HTTPException(409, f'La solicitud ya creó DOC-{existing.id}. Retoma ese borrador para cambiarlo.')
        return record(existing)
    validate_doc_refs(db, data)
    validate_bag_weights(db, data)
    item = m.Document(**data.model_dump(exclude={'lines'}), lines=[x.model_dump(mode='json') for x in data.lines], user_id=user.id)
    db.add(item)
    audit(db, user, 'borrador', data.kind)
    db.commit()
    return record(item)


@router.put('/documents/{identifier}')
def edit_doc(identifier: int, data: DocIn, db: Session = DB, user=AUTH):
    svc.inventory_lock(db)
    item = svc.require(db, m.Document, identifier)
    doc_permission(user, item.kind)
    if item.status != 'borrador' or data.kind != item.kind or data.request_key != item.request_key:
        raise HTTPException(409, 'Solo se puede editar el contenido de un borrador.')
    validate_doc_refs(db, data)
    validate_bag_weights(db, data, item.lines)
    for k, v in data.model_dump(exclude={'lines'}).items():
        setattr(item, k, v)
    item.lines = [x.model_dump(mode='json') for x in data.lines]
    audit(db, user, 'editar_borrador', str(identifier))
    db.commit()
    return record(item)


@router.post('/documents/{identifier}/confirm')
def confirm(identifier: int, db: Session = DB, user=AUTH):
    svc.inventory_lock(db)
    doc = svc.require(db, m.Document, identifier)
    doc_permission(user, doc.kind)
    if doc.status != 'borrador':
        raise HTTPException(409, 'El documento ya fue procesado; no se repetirá el movimiento.')
    data = DocIn(**{k: getattr(doc, k) for k in DocIn.model_fields})
    validate_doc_refs(db, data)
    order = db.get(m.Production, doc.order_id) if doc.order_id else None
    if doc.kind == 'salida_lana':
        if order.status != 'pendiente':
            raise HTTPException(409, 'La entrega de esta orden ya fue confirmada.')
        actual = {x.item_id: x.quantity for x in data.lines}
        expected = {x['material_id']: Decimal(x['quantity']) for x in order.recipe_snapshot}
        if actual != expected:
            permit(user, 'administrador', 'supervisor')
            if len(doc.notes) < 5:
                raise HTTPException(422, 'Documenta el motivo de la sustitución o cambio de cantidad.')
    if doc.kind == 'recepcion_produccion':
        if order.status != 'en_produccion':
            raise HTTPException(409, 'Primero confirma la entrega de lana.')
        qty = sum(int(x.quantity) for x in data.lines)
        if order.received + qty > order.quantity:
            raise HTTPException(409, 'La recepción supera la cantidad pendiente de la orden.')
    net = order_materials(db, order.id) if order else {}
    # Validate every row before changing stock. Commit all movements and state together.
    for x in data.lines:
        item = svc.require(db, m.Material if doc.kind in MATERIAL_KINDS else m.Product, x.item_id)
        base = base_quantity(x)
        if doc.kind in {'salida_lana', 'salida_prendas', 'venta'} and item.stock < base:
            raise HTTPException(409, f'Existencia insuficiente: {item.name}.')
        if doc.kind == 'devolucion_lana' and net.get(x.item_id, Decimal(0)) < x.quantity:
            raise HTTPException(409, 'No puedes devolver más lana que la entregada a esa orden.')
    for x in data.lines:
        material = doc.kind in MATERIAL_KINDS
        item = svc.require(db, m.Material if material else m.Product, x.item_id)
        base = base_quantity(x)
        signed = -base if doc.kind in {'salida_lana', 'salida_prendas', 'venta'} else base
        item.stock += signed if material else int(signed)
        svc.movement(db, user, signed, f'DOC-{doc.id} {doc.kind}', **({'material_id': item.id} if material else {'product_id': item.id}))
        if doc.kind == 'venta':
            party = db.get(m.Catalog, doc.party_id) if doc.party_id else None
            db.add(m.Sale(product_id=item.id, quantity=int(base), unit_price=x.price / (12 if x.unit == 'docena' else 1), total_amount=x.price * x.quantity,
                          date=doc.date, customer=party.name if party else 'Sin cliente identificado', channel='tienda'))
    if doc.kind == 'salida_lana':
        order.status = 'en_produccion'
    if doc.kind == 'recepcion_produccion':
        order.received += sum(int(x.quantity) for x in data.lines)
        # Full receipt does not close: returns and reconciliation must happen first.
    doc.status, doc.confirmed_at = 'confirmado', m.now()
    audit(db, user, 'confirmar_documento', f'DOC-{doc.id} {doc.kind}')
    db.commit()
    return record(doc)


@router.post('/documents/{identifier}/discard')
def discard(identifier: int, db: Session = DB, user=AUTH):
    svc.inventory_lock(db)
    doc = svc.require(db, m.Document, identifier)
    doc_permission(user, doc.kind)
    if doc.status != 'borrador':
        raise HTTPException(409, 'Los confirmados conservan su historial. No se borran ni se editan.')
    doc.status = 'descartado'
    audit(db, user, 'descartar_borrador', str(identifier))
    db.commit()
    return record(doc)


def kardex_rows(db, kind, item_id):
    cls = m.Material if kind == 'material' else m.Product
    item = svc.require(db, cls, item_id)
    column = m.Movement.material_id if kind == 'material' else m.Movement.product_id
    balance = Decimal(0)
    rows = []
    for mov in db.scalars(select(m.Movement).where(column == item_id).order_by(m.Movement.id)):
        balance += mov.quantity
        rows.append({'id': mov.id, 'date': str(mov.created_at), 'reference': mov.reason, 'incoming': max(mov.quantity, 0),
                     'outgoing': max(-mov.quantity, 0), 'balance': balance, 'user_id': mov.user_id})
    return {'item': record(item), 'unit': item.unit if kind == 'material' else 'unidad', 'rows': rows, 'balance': balance}


@router.get('/reports/kardex')
def kardex(kind: Literal['material', 'producto'], item_id: int, db: Session = DB, user=AUTH):
    return kardex_rows(db, kind, item_id)


def pdf(title, headers, rows, note=''):
    buf = BytesIO()
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(title), styles['Title']), Spacer(1, 12)]
    table = Table([[Paragraph(escape(str(x)), styles['BodyText']) for x in row] for row in [headers, *rows]], repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfece4')), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), .3, colors.lightgrey), ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    story += [table, Spacer(1, 12), Paragraph(escape(note), styles['BodyText'])]
    SimpleDocTemplate(buf).build(story)
    return Response(buf.getvalue(), media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename=reporte-textil.pdf'})


@router.get('/reports/kardex.pdf')
def kardex_pdf(kind: Literal['material', 'producto'], item_id: int, db: Session = DB, user=AUTH):
    data = kardex_rows(db, kind, item_id)
    return pdf(f"Kardex físico — {data['item']['name']}", ['Registro', 'Documento', 'Entrada', 'Salida', 'Saldo'],
        [[r['date'][:16], r['reference'], r['incoming'], r['outgoing'], r['balance']] for r in data['rows']],
        f"Unidad: {data['unit']}. Orden de registro. Saldo: {data['balance']}.")


@router.get('/documents/{identifier}/pdf')
def doc_pdf(identifier: int, db: Session = DB, user=AUTH):
    doc = svc.require(db, m.Document, identifier)
    rows = []
    for x in doc.lines:
        item = svc.require(db, m.Material if doc.kind in MATERIAL_KINDS else m.Product, x['item_id'])
        line = DocLine(**x)
        unit = f'bolsa ({line.bag_weight_kg} kg)' if line.unit == 'bolsa' else line.unit
        rows.append([getattr(item, 'code', getattr(item, 'sku', '')), item.name, x['quantity'], unit, x['price']])
    creator = svc.require(db, m.User, doc.user_id)
    return pdf(f'DOC-{doc.id} · {doc.kind} · {doc.status}', ['Código', 'Artículo', 'Cantidad', 'Unidad', 'Precio Bs'], rows,
        f'Fecha operación: {doc.date}. Registro: {doc.created_at}. Responsable: {creator.username}. Referencia: {doc.reference}. OP: {doc.order_id or "—"}. {doc.notes}. Un borrador no modifica existencias.')


def valued_wool(db, item_id):
    """PEPS por orden de confirmación. Las devoluciones reingresan al costo de salida."""
    item = svc.require(db, m.Material, item_id)
    layers, by_order, rows = [], {}, []
    for doc in db.scalars(select(m.Document).where(m.Document.status == 'confirmado', m.Document.kind.in_(MATERIAL_KINDS)).order_by(m.Document.confirmed_at, m.Document.id)):
        for x in doc.lines:
            if x['item_id'] != item_id:
                continue
            line = DocLine(**x)
            q = base_quantity(line); value = Decimal(0)
            if doc.kind in {'compra_lana', 'inicial_lana'}:
                cost = line.price / line.bag_weight_kg if line.unit == 'bolsa' else line.price
                if cost <= 0:
                    raise HTTPException(409, f'DOC-{doc.id} no tiene costo positivo validado. Revisa el kardex físico.')
                layers.append([q, cost]); value = line.quantity * line.price
            elif doc.kind == 'salida_lana':
                remaining = q
                allocations = by_order.setdefault(doc.order_id, [])
                for layer in layers:
                    take = min(remaining, layer[0])
                    if take:
                        layer[0] -= take;remaining -= take;value += take * layer[1]
                        allocations.append([take, layer[1]])
                    if not remaining: break
                if remaining:
                    raise HTTPException(409, 'Faltan capas de costo para valorar el historial.')
            else:
                remaining = q
                # Devolver primero la última capa de la entrega: convención explícita para mezcla no identificada.
                for allocation in reversed(by_order.get(doc.order_id, [])):
                    take = min(remaining, allocation[0])
                    if take:
                        allocation[0] -= take;remaining -= take;value += take * allocation[1]
                        layers.append([take, allocation[1]])
                    if not remaining: break
                if remaining:
                    raise HTTPException(409, 'Devolución sin costo de salida identificable.')
            incoming = doc.kind != 'salida_lana'
            balance = sum((a[0] for a in layers), Decimal(0))
            total = sum((a[0] * a[1] for a in layers), Decimal(0))
            rows.append({'document':f'DOC-{doc.id}', 'date':str(doc.confirmed_at), 'incoming':q if incoming else 0,
                         'outgoing':0 if incoming else q, 'movement_value':value.quantize(Decimal('.01')), 'balance':balance,
                         'balance_value':total.quantize(Decimal('.01'))})
    return {'item':record(item), 'method':'PEPS por confirmación; devoluciones desde la última capa de la entrega original', 'rows':rows,
            'balance_value':sum((a[0]*a[1] for a in layers),Decimal(0)).quantize(Decimal('.01')),
            'note':'Valoración operativa de lana, no estado contable certificado. Sin trazabilidad de lotes físicos. Los ingresos deben tener costo validado.'}


@router.get('/reports/wool-valued')
def valued_report(item_id: int, db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor', 'almacen')
    return valued_wool(db, item_id)


@router.get('/reports/wool-valued.pdf')
def valued_pdf(item_id: int, db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor', 'almacen')
    data=valued_wool(db,item_id)
    return pdf(f"Kardex valorado de lana — {data['item']['name']}", ['Doc.','Entrada kg','Salida kg','Valor mov. Bs','Saldo kg','Saldo Bs'],
        [[r['document'],r['incoming'],r['outgoing'],r['movement_value'],r['balance'],r['balance_value']] for r in data['rows']],data['method']+'. '+data['note'])


@router.get('/inventory/movements')
def movements(db: Session = DB, user=AUTH):
    return [record(x) for x in db.scalars(select(m.Movement).order_by(m.Movement.id.desc()).limit(500))]


@router.get('/roles')
def roles_catalog(user=AUTH):
    permit(user, 'administrador', 'supervisor')
    return {key: value for key, value in PERMISSIONS.items() if key in {'administrador', 'supervisor'}}


@router.get('/reports/movements')
def warehouse_report(warehouse: Literal['insumos', 'terminados'], direction: Literal['ingreso', 'salida'],
                     start: date | None = None, end: date | None = None, format: Literal['json', 'csv'] = 'json',
                     db: Session = DB, user=AUTH):
    permit(user, 'administrador', 'supervisor')
    if start and end and start > end:
        raise HTTPException(422, 'La fecha inicial no puede superar la final.')
    groups = {
        ('insumos','ingreso'): {'inicial_lana','compra_lana','devolucion_lana'},
        ('insumos','salida'): {'salida_lana'},
        ('terminados','ingreso'): {'inicial_prendas','recepcion_produccion'},
        ('terminados','salida'): {'salida_prendas','venta'},
    }
    query = select(m.Document).where(m.Document.status == 'confirmado', m.Document.kind.in_(groups[(warehouse,direction)]))
    if start: query = query.where(m.Document.date >= start)
    if end: query = query.where(m.Document.date <= end)
    rows = []
    for doc in db.scalars(query.order_by(m.Document.date,m.Document.id)):
        responsible = svc.require(db,m.User,doc.user_id)
        for line in doc.lines:
            article = svc.require(db,m.Material if warehouse=='insumos' else m.Product,line['item_id'])
            qty = base_quantity(DocLine(**line))
            rows.append({'document':f'DOC-{doc.id}','date':str(doc.date),'kind':doc.kind,
                'code':getattr(article,'code',getattr(article,'sku','')),'name':article.name,
                'quantity':qty,'unit':'kg' if warehouse=='insumos' else 'unidad','reference':doc.reference,
                'notes':doc.notes,'responsible':responsible.username})
    if format == 'csv':
        buf=StringIO();writer=csv.writer(buf)
        columns=['document','date','kind','code','name','quantity','unit','reference','notes','responsible']
        writer.writerow(columns)
        for row in rows:
            values=[str(row[k]) for k in columns]
            writer.writerow(["'"+v if v.startswith(('=','+','-','@')) else v for v in values])
        return Response('\ufeff'+buf.getvalue(),media_type='text/csv; charset=utf-8',
            headers={'Content-Disposition':'attachment; filename=movimientos-himatex.csv'})
    return {'warehouse':warehouse,'direction':direction,'rows':rows,
            'total_quantity':sum((r['quantity'] for r in rows),Decimal(0)),
            'unit':'kg' if warehouse=='insumos' else 'unidad',
            'note':'Solo documentos confirmados. Las salidas de prendas incluyen ventas y otras salidas diferenciadas.'}
