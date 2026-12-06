"""Add structured color metadata without rewriting historical references."""
from alembic import op
import sqlalchemy as sa
revision = 'himatex_002'
down_revision = 'v2_001'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('catalogs', sa.Column('color_code', sa.String(24), nullable=True))
    op.add_column('catalogs', sa.Column('color_name', sa.String(60), nullable=True))
    op.add_column('catalogs', sa.Column('manufacturer_id', sa.Integer(), nullable=True))
    op.add_column('catalogs', sa.Column('color_hex', sa.String(7), nullable=True))
    op.create_foreign_key('fk_catalog_color_manufacturer', 'catalogs', 'catalogs', ['manufacturer_id'], ['id'])
    op.create_index('uq_catalog_color_code_manufacturer', 'catalogs', ['color_code', sa.text('coalesce(manufacturer_id, 0)')], unique=True)


def downgrade():
    op.drop_index('uq_catalog_color_code_manufacturer', table_name='catalogs')
    op.drop_constraint('fk_catalog_color_manufacturer', 'catalogs', type_='foreignkey')
    for name in ('color_hex', 'manufacturer_id', 'color_name', 'color_code'):
        op.drop_column('catalogs', name)
