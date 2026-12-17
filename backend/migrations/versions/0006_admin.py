"""Изображения и журнал действий."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0006", "0005"
C, S = sa.Column, sa.String

def upgrade():
    op.create_table("images", C("id", S(32), primary_key=True), C("name", S(120), nullable=False),
                    C("mime", S(20), nullable=False), C("data", sa.LargeBinary, nullable=False))
    op.create_table("audit_log", C("id", sa.Integer, primary_key=True),
                    C("at", sa.DateTime, nullable=False, server_default=sa.func.now()),
                    C("user", S(64), nullable=False), C("action", S(200), nullable=False))
    for table in ("devices", "software"):
        with op.batch_alter_table(table) as batch:
            batch.add_column(C("image_id", S(32), sa.ForeignKey("images.id", ondelete="SET NULL", name=f"fk_{table}_image")))

def downgrade():
    for table in ("devices", "software"):
        with op.batch_alter_table(table) as batch:
            batch.drop_column("image_id")
    op.drop_table("audit_log")
    op.drop_table("images")
