from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel as PydanticBaseModel, Field, model_validator, ConfigDict

class BaseModel(PydanticBaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)

Category = Literal['Poncho', 'Chalina', 'Ruana', 'Ruana con manga', 'Ruana de dos caras', 'Poncho con botones y capucha', 'Mantilla', 'Mantilla con mangas', 'Mantilla de dos caras', 'Chompa institucional']


class Login(BaseModel):
    username: str
    password: str


class ProductIn(BaseModel):
    sku: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=60)
    color: str = Field(min_length=1, max_length=100)
    size: str | None = Field(default=None, max_length=30)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)

    @model_validator(mode='after')
    def check_size(self):
        self.size = self.size.strip() if self.size else None
        if self.category == 'Chompa institucional' and not self.size:
            raise ValueError('La chompa institucional requiere talla o medida.')
        if self.category != 'Chompa institucional' and self.size:
            raise ValueError('Las tallas se usan únicamente en chompas institucionales.')
        return self


class MaterialIn(BaseModel):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    color: str = Field(min_length=1, max_length=80)
    unit: Literal['kg']
    minimum: Decimal = Field(default=0, ge=0, max_digits=14, decimal_places=4)
    cost: Decimal = Field(default=0, ge=0, max_digits=12, decimal_places=2)


class RecipeItem(BaseModel):
    material_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=4)


class RecipeIn(BaseModel):
    confirmed: bool = False
    lines: list[RecipeItem]

    @model_validator(mode='after')
    def unique_lines(self):
        if len({x.material_id for x in self.lines}) != len(self.lines):
            raise ValueError('Un material no puede repetirse en la ficha técnica.')
        if self.confirmed and not self.lines:
            raise ValueError('Una ficha confirmada debe contener materiales.')
        return self


class ReceiptIn(BaseModel):
    kind: Literal['producto', 'material']
    item_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=4)
    reason: str = Field(min_length=3, max_length=180)

    @model_validator(mode='after')
    def integer_products(self):
        if self.kind == 'producto' and self.quantity != int(self.quantity):
            raise ValueError('Los productos deben ingresarse en unidades enteras.')
        return self


class ProductionIn(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100000)


class SaleIn(ProductionIn):
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    date: date
    customer: str = Field(default='Consumidor final', min_length=1, max_length=120)
    channel: str = Field(default='tienda', min_length=1, max_length=60)

    @model_validator(mode='after')
    def not_future(self):
        if self.date > date.today():
            raise ValueError('La venta no puede tener fecha futura.')
        return self
