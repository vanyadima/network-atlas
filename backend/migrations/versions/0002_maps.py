"""Карты, узлы и связи."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0002", "0001"

def ref(name, table):
    return sa.Column(name, sa.Integer, sa.ForeignKey(f"{table}.id", ondelete="CASCADE"), nullable=False, index=True)

def pk():
    return sa.Column("id", sa.Integer, primary_key=True)

def upgrade():
    maps = op.create_table("maps", pk(), sa.Column("name", sa.String(80), nullable=False, unique=True))
    op.bulk_insert(maps, [{"name": "Общая инфраструктура"}])
    op.create_table("map_nodes", pk(), ref("map_id", "maps"), ref("device_id", "devices"),
                    sa.Column("x", sa.Float, nullable=False), sa.Column("y", sa.Float, nullable=False),
                    sa.UniqueConstraint("map_id", "device_id"))
    op.create_table("map_edges", pk(), ref("map_id", "maps"), ref("source_id", "map_nodes"),
                    ref("target_id", "map_nodes"), sa.UniqueConstraint("source_id", "target_id"),
                    sa.CheckConstraint("source_id <> target_id"))

def downgrade():
    for table in ("map_edges", "map_nodes", "maps"):
        op.drop_table(table)
