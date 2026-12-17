"""ORM-модели. Схема меняется только миграциями Alembic."""
from datetime import datetime
from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10))  # admin | editor | viewer

class DeviceType(Base):
    __tablename__ = "device_types"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

class Device(Base):
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    type_id: Mapped[int] = mapped_column(ForeignKey("device_types.id"), index=True)
    vendor: Mapped[str] = mapped_column(String(120), default="")
    model: Mapped[str] = mapped_column(String(120), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    image_id: Mapped[str | None] = mapped_column(ForeignKey("images.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    interfaces: Mapped[list["Interface"]] = relationship(cascade="all, delete-orphan", lazy="selectin")

class Interface(Base):
    __tablename__ = "device_interfaces"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(60), default="")
    ip: Mapped[str | None] = mapped_column(String(45), index=True)
    mac: Mapped[str | None] = mapped_column(String(17), unique=True)

class Map(Base):
    __tablename__ = "maps"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

class MapNode(Base):
    """Размещение устройства на карте; само устройство не дублируется."""
    __tablename__ = "map_nodes"
    id: Mapped[int] = mapped_column(primary_key=True)
    map_id: Mapped[int] = mapped_column(ForeignKey("maps.id", ondelete="CASCADE"))
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    x: Mapped[float]
    y: Mapped[float]

class MapEdge(Base):
    __tablename__ = "map_edges"
    id: Mapped[int] = mapped_column(primary_key=True)
    map_id: Mapped[int] = mapped_column(ForeignKey("maps.id", ondelete="CASCADE"))
    source_id: Mapped[int] = mapped_column(ForeignKey("map_nodes.id", ondelete="CASCADE"))
    target_id: Mapped[int] = mapped_column(ForeignKey("map_nodes.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(80), default="")
    color: Mapped[str] = mapped_column(String(7), default="")

class Subnet(Base):
    __tablename__ = "subnets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    cidr: Mapped[str] = mapped_column(String(18), unique=True)
    scanner: Mapped[str] = mapped_column(String(40), default="local")

class ScanJob(Base):
    __tablename__ = "scan_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    subnet_id: Mapped[int] = mapped_column(ForeignKey("subnets.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(10), default="queued")
    checked: Mapped[int] = mapped_column(default=0)
    total: Mapped[int] = mapped_column(default=0)
    found: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]

class ScanResult(Base):
    __tablename__ = "scan_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("scan_jobs.id", ondelete="CASCADE"))
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    ip: Mapped[str] = mapped_column(String(45))
    mac: Mapped[str] = mapped_column(String(17))
    outcome: Mapped[str] = mapped_column(String(10))  # new | updated | conflict | resolved
    seen_at: Mapped[datetime] = mapped_column(server_default=func.now())

class SoftwareCategory(Base):
    __tablename__ = "software_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

class Software(Base):
    __tablename__ = "software"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    version: Mapped[str] = mapped_column(String(60), default="")
    category_id: Mapped[int] = mapped_column(ForeignKey("software_categories.id"))
    vendor: Mapped[str] = mapped_column(String(120), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(8), default="")
    website: Mapped[str] = mapped_column(String(300), default="")
    image_id: Mapped[str | None] = mapped_column(ForeignKey("images.id", ondelete="SET NULL"))
    comment: Mapped[str] = mapped_column(Text, default="")

class DeviceSoftware(Base):
    __tablename__ = "device_software"
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), primary_key=True)
    software_id: Mapped[int] = mapped_column(ForeignKey("software.id", ondelete="CASCADE"), primary_key=True)

class Service(Base):
    __tablename__ = "services"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)

class Dependency(Base):
    __tablename__ = "dependencies"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    source_device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    source_software_id: Mapped[int | None] = mapped_column(ForeignKey("software.id", ondelete="CASCADE"))
    source_service_id: Mapped[int | None] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"))
    target_device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    target_software_id: Mapped[int | None] = mapped_column(ForeignKey("software.id", ondelete="CASCADE"))
    target_service_id: Mapped[int | None] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"))

class Image(Base):
    __tablename__ = "images"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    mime: Mapped[str] = mapped_column(String(20))
    data: Mapped[bytes] = mapped_column(deferred=True)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(server_default=func.now())
    user: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(200))

class MapShape(Base):
    __tablename__ = "map_shapes"
    id: Mapped[int] = mapped_column(primary_key=True)
    map_id: Mapped[int] = mapped_column(ForeignKey("maps.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(5))  # area | line
    label: Mapped[str] = mapped_column(String(80), default="")
    color: Mapped[str] = mapped_column(String(7))
    x: Mapped[float]
    y: Mapped[float]
    w: Mapped[float]
    h: Mapped[float]

class SoftPosition(Base):
    __tablename__ = "software_map_positions"
    ref: Mapped[str] = mapped_column(String(30), primary_key=True)
    x: Mapped[float]
    y: Mapped[float]
