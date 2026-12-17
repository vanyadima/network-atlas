"""Подсети и сканирование."""
from alembic import op
import sqlalchemy as sa

revision, down_revision = "0003", "0002"
C, I, S, D = sa.Column, sa.Integer, sa.String, sa.DateTime

def pk():
    return C("id", I, primary_key=True)

def upgrade():
    op.create_table("subnets", pk(), C("name", S(80), nullable=False), C("cidr", S(18), nullable=False, unique=True),
                    C("scanner", S(40), nullable=False))
    op.create_table("scan_jobs", pk(),
                    C("subnet_id", I, sa.ForeignKey("subnets.id", ondelete="CASCADE"), nullable=False, index=True),
                    C("status", S(10), nullable=False, index=True), C("checked", I, nullable=False),
                    C("total", I, nullable=False), C("found", I, nullable=False), C("error", sa.Text, nullable=False),
                    C("started_at", D), C("finished_at", D))
    op.create_table("scan_results", pk(),
                    C("job_id", I, sa.ForeignKey("scan_jobs.id", ondelete="CASCADE"), nullable=False, index=True),
                    C("device_id", I, sa.ForeignKey("devices.id", ondelete="SET NULL"), index=True),
                    C("ip", S(45), nullable=False), C("mac", S(17), nullable=False),
                    C("outcome", S(10), nullable=False), C("seen_at", D, nullable=False, server_default=sa.func.now()))

def downgrade():
    for table in ("scan_results", "scan_jobs", "subnets"):
        op.drop_table(table)
