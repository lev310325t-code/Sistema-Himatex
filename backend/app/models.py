from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, func, Integer, Numeric, String, UniqueConstraint, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default='administrador')
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Product(Base):
    # Cada fila es una variante vendible: modelo + combinación de colores + talla opcional.
    __tablename__ = 'products'
    __table_args__ = (CheckConstraint('price >= 0'), CheckConstraint('stock >= 0'))
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(60))
    color: Mapped[str] = mapped_column(String(100))
    size: Mapped[str | None] = mapped_column(String(30), nullable=True)
    price: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    recipe_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)


class Material(Base):
    __tablename__ = 'materials'
    __table_args__ = (CheckConstraint('stock >= 0'), CheckConstraint('minimum >= 0'), CheckConstraint('cost >= 0'))
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    color: Mapped[str] = mapped_column(String(80))
    unit: Mapped[str] = mapped_column(String(20))
    stock: Mapped[float] = mapped_column(Numeric(14, 4), default=0)
    minimum: Mapped[float] = mapped_column(Numeric(14, 4), default=0)
    cost: Mapped[float] = mapped_column(Numeric(12, 2), default=0)


class RecipeLine(Base):
    __tablename__ = 'recipe_lines'
    __table_args__ = (UniqueConstraint('product_id', 'material_id'), CheckConstraint('quantity > 0'))
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id'))
    material_id: Mapped[int] = mapped_column(ForeignKey('materials.id'))
    quantity: Mapped[float] = mapped_column(Numeric(14, 4))


class Production(Base):
    __tablename__ = 'production'
    __table_args__ = (CheckConstraint('quantity > 0'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id'))
    quantity: Mapped[int] = mapped_column(Integer)
    received: Mapped[int] = mapped_column(Integer, default=0)
    recipe_snapshot: Mapped[list] = mapped_column(JSON, default=list)
    responsible: Mapped[str] = mapped_column(String(120), default='')
    close_reason: Mapped[str] = mapped_column(String(300), default='')
    status: Mapped[str] = mapped_column(String(30), default='pendiente')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ProductionMaterial(Base):
    # Copia del consumo usado al iniciar; posteriores cambios de receta no alteran la orden.
    __tablename__ = 'production_materials'
    id: Mapped[int] = mapped_column(primary_key=True)
    production_id: Mapped[int] = mapped_column(ForeignKey('production.id'))
    material_id: Mapped[int] = mapped_column(ForeignKey('materials.id'))
    quantity: Mapped[float] = mapped_column(Numeric(14, 4))


class Sale(Base):
    __tablename__ = 'sales'
    __table_args__ = (CheckConstraint('quantity > 0'), CheckConstraint('unit_price >= 0'))
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id'))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Numeric(16, 6))
    total_amount: Mapped[float] = mapped_column(Numeric(16, 2))
    date: Mapped[date] = mapped_column(Date, index=True)
    customer: Mapped[str] = mapped_column(String(120), default='Consumidor final')
    channel: Mapped[str] = mapped_column(String(60), default='tienda')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Movement(Base):
    __tablename__ = 'movements'
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey('products.id'), nullable=True)
    material_id: Mapped[int | None] = mapped_column(ForeignKey('materials.id'), nullable=True)
    quantity: Mapped[float] = mapped_column(Numeric(14, 4))
    reason: Mapped[str] = mapped_column(String(180))
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (CheckConstraint('(product_id IS NULL) <> (material_id IS NULL)'),)


class Catalog(Base):
    __tablename__ = 'catalogs'
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(30))
    name: Mapped[str] = mapped_column(String(120))
    contact: Mapped[str] = mapped_column(String(150), default='')
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    color_code: Mapped[str | None] = mapped_column(String(24), nullable=True)
    color_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    manufacturer_id: Mapped[int | None] = mapped_column(ForeignKey('catalogs.id'), nullable=True)
    color_hex: Mapped[str | None] = mapped_column(String(7), nullable=True)
    bag_weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    bag_reference_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    __table_args__ = (UniqueConstraint('kind', 'name'),
        Index('uq_catalog_color_code_manufacturer', color_code, func.coalesce(manufacturer_id, 0), unique=True),)


class Document(Base):
    __tablename__ = 'documents'
    id: Mapped[int] = mapped_column(primary_key=True)
    request_key: Mapped[str] = mapped_column(String(80), unique=True)
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default='borrador')
    date: Mapped[date] = mapped_column(Date)
    reference: Mapped[str] = mapped_column(String(120), default='')
    notes: Mapped[str] = mapped_column(String(500), default='')
    party_id: Mapped[int | None] = mapped_column(ForeignKey('catalogs.id'), nullable=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey('production.id'), nullable=True)
    lines: Mapped[list] = mapped_column(JSON)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Audit(Base):
    __tablename__ = 'audit'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    action: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
