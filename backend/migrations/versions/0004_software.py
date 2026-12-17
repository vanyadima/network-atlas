"""Каталог ПО."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0004", "0003"
C, I, S, T = sa.Column, sa.Integer, sa.String, sa.Text

def upgrade():
    cats = op.create_table("software_categories", C("id", I, primary_key=True), C("name", S(80), nullable=False, unique=True))
    op.bulk_insert(cats, [{"name": n} for n in (
        "Операционные системы", "СУБД", "Системы мониторинга", "Виртуализация", "Сетевое ПО",
        "Веб-серверы", "Бизнес-приложения", "Средства резервного копирования", "Прочее")])
    op.create_table("software", C("id", I, primary_key=True), C("name", S(120), nullable=False),
                    C("version", S(60), nullable=False),
                    C("category_id", I, sa.ForeignKey("software_categories.id"), nullable=False, index=True),
                    C("vendor", S(120), nullable=False), C("description", T, nullable=False),
                    C("icon", S(8), nullable=False), C("website", S(300), nullable=False), C("comment", T, nullable=False),
                    sa.UniqueConstraint("name", "version"))
    op.create_table("device_software",
                    C("device_id", I, sa.ForeignKey("devices.id", ondelete="CASCADE"), primary_key=True),
                    C("software_id", I, sa.ForeignKey("software.id", ondelete="CASCADE"), primary_key=True, index=True))

def downgrade():
    for table in ("device_software", "software", "software_categories"):
        op.drop_table(table)
