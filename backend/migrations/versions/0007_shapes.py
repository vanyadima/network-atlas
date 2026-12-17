"""Области и линии карты, стиль связей, карта программ."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0007", "0006"
C, S, F = sa.Column, sa.String, sa.Float

def upgrade():
    op.add_column("map_edges", C("label", S(80), nullable=False, server_default=""))
    op.add_column("map_edges", C("color", S(7), nullable=False, server_default=""))
    op.create_table("map_shapes", C("id", sa.Integer, primary_key=True),
                    C("map_id", sa.Integer, sa.ForeignKey("maps.id", ondelete="CASCADE"), nullable=False, index=True),
                    C("kind", S(5), nullable=False), C("label", S(80), nullable=False), C("color", S(7), nullable=False),
                    *(C(n, F, nullable=False) for n in "xywh"))
    op.create_table("software_map_positions", C("ref", S(30), primary_key=True),
                    C("x", F, nullable=False), C("y", F, nullable=False))

def downgrade():
    op.drop_table("software_map_positions")
    op.drop_table("map_shapes")
    op.drop_column("map_edges", "color")
    op.drop_column("map_edges", "label")
