"""configuracion bolsas fabricantes

Revision ID: 18d26febd447
Revises: himatex_002
Create Date: 2026-12-03 23:31:29.676047

"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '18d26febd447'
down_revision: Union[str, Sequence[str], None] = 'himatex_002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'catalogs',
        sa.Column(
            'bag_weight_kg',
            sa.Numeric(14, 4),
            nullable=True
        )
    )

    op.add_column(
        'catalogs',
        sa.Column(
            'bag_reference_price',
            sa.Numeric(12, 2),
            nullable=True
        )
    )


def downgrade() -> None:
    op.drop_column('catalogs', 'bag_reference_price')
    op.drop_column('catalogs', 'bag_weight_kg')
