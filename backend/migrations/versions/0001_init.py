"""Пользователи, типы устройств, устройства, интерфейсы."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0001", None
S, T = sa.String, sa.Text

def pk():
    return sa.Column("id", sa.Integer, primary_key=True)

def col(name, type_, null=False, **kw):
    return sa.Column(name, type_, nullable=null, **kw)

def upgrade():
    op.create_table("users", pk(), col("login", S(64), unique=True), col("password_hash", S(200)),
                    col("role", S(10)), sa.CheckConstraint("role in ('admin','editor','viewer')"))
    types = op.create_table("device_types", pk(), col("name", S(80), unique=True))
    op.bulk_insert(types, [{"name": n} for n in (
        "Компьютер", "Сервер", "Ноутбук", "Роутер", "Коммутатор", "Принтер", "Точка доступа",
        "NAS", "Виртуальная машина", "Контроллер", "Прочее оборудование")])
    op.create_table("devices", pk(), col("name", S(120), index=True),
                    col("type_id", sa.Integer, index=True), col("vendor", S(120)), col("model", S(120)),
                    col("description", T), col("comment", T),
                    col("created_at", sa.DateTime, server_default=sa.func.now()),
                    col("updated_at", sa.DateTime, server_default=sa.func.now()),
                    sa.ForeignKeyConstraint(["type_id"], ["device_types.id"]))
    op.create_table("device_interfaces", pk(), col("device_id", sa.Integer, index=True),
                    col("name", S(60)), col("ip", S(45), True, index=True), col("mac", S(17), True, unique=True),
                    sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"))

def downgrade():
    for table in ("device_interfaces", "devices", "device_types", "users"):
        op.drop_table(table)
