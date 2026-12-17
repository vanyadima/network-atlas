"""Сервисы и зависимости."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0005", "0004"
C, I, S, T = sa.Column, sa.Integer, sa.String, sa.Text
TABLES = {"device": "devices", "software": "software", "service": "services"}

def upgrade():
    op.create_table("services", C("id", I, primary_key=True), C("name", S(120), nullable=False, unique=True))
    refs, checks = [], []
    for side in ("source", "target"):
        names = [f"{side}_{k}_id" for k in TABLES]
        refs += [C(n, I, sa.ForeignKey(f"{t}.id", ondelete="CASCADE"), index=True) for n, t in zip(names, TABLES.values())]
        checks.append(sa.CheckConstraint(" + ".join(f"(case when {n} is null then 0 else 1 end)" for n in names) + " = 1"))
    op.create_table("dependencies", C("id", I, primary_key=True), C("kind", S(80), nullable=False),
                    C("description", T, nullable=False), C("comment", T, nullable=False), *refs, *checks)

def downgrade():
    op.drop_table("dependencies")
    op.drop_table("services")
