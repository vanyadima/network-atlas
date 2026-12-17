"""API карт. Связи создаются только вручную."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, or_, select
from .auth import current_user, db, editor
from .models import Device, Map, MapEdge, MapNode, MapShape, SoftPosition

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
write = [Depends(editor)]

class MapIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)

class Position(BaseModel):
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)

class NodeIn(Position):
    device_id: int

class EdgeIn(BaseModel):
    source: int
    target: int

class ShapeIn(Position):
    kind: str = Field(pattern="^(area|line)$")
    label: str = Field("", max_length=80)
    color: str = Field(pattern="^#[0-9a-fA-F]{6}$")
    w: float = Field(gt=0, le=20000)
    h: float = Field(gt=0, le=20000)

class EdgeStyle(BaseModel):
    label: str = Field("", max_length=80)
    color: str = Field("", pattern="^(#[0-9a-fA-F]{6})?$")

def found(s, model, id):
    obj = s.get(model, id)
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

@router.get("/maps")
def maps(s=Depends(db)):
    return [{"id": m.id, "name": m.name} for m in s.scalars(select(Map).order_by(Map.id))]

@router.post("/maps", status_code=201, dependencies=write)
def add_map(body: MapIn, s=Depends(db)):
    m = Map(name=body.name.strip())
    s.add(m)
    s.commit()
    return {"id": m.id, "name": m.name}

@router.put("/maps/{id}", status_code=204, dependencies=write)
def rename_map(id: int, body: MapIn, s=Depends(db)):
    found(s, Map, id).name = body.name.strip()
    s.commit()

@router.delete("/maps/{id}", status_code=204, dependencies=write)
def delete_map(id: int, s=Depends(db)):
    m = found(s, Map, id)
    s.execute(delete(MapEdge).where(MapEdge.map_id == id))
    s.execute(delete(MapNode).where(MapNode.map_id == id))
    s.execute(delete(MapShape).where(MapShape.map_id == id))
    s.delete(m)
    s.commit()

@router.get("/maps/{id}")
def content(id: int, s=Depends(db)):
    found(s, Map, id)
    return {
        "shapes": [{k: getattr(x, k) for k in ("id", *ShapeIn.model_fields)}
                   for x in s.scalars(select(MapShape).where(MapShape.map_id == id))],
        "nodes": [{"id": n.id, "device_id": n.device_id, "x": n.x, "y": n.y}
                  for n in s.scalars(select(MapNode).where(MapNode.map_id == id))],
        "edges": [{"id": e.id, "source": e.source_id, "target": e.target_id, "label": e.label, "color": e.color}
                  for e in s.scalars(select(MapEdge).where(MapEdge.map_id == id))],
    }

@router.post("/maps/{id}/nodes", status_code=201, dependencies=write)
def add_node(id: int, body: NodeIn, s=Depends(db)):
    found(s, Map, id)
    found(s, Device, body.device_id)
    s.add(MapNode(map_id=id, **body.model_dump()))
    s.commit()

@router.put("/nodes/{id}", status_code=204, dependencies=write)
def move(id: int, body: Position, s=Depends(db)):
    node = found(s, MapNode, id)
    node.x, node.y = body.x, body.y
    s.commit()

@router.delete("/nodes/{id}", status_code=204, dependencies=write)
def remove_node(id: int, s=Depends(db)):
    node = found(s, MapNode, id)
    s.execute(delete(MapEdge).where(or_(MapEdge.source_id == id, MapEdge.target_id == id)))
    s.delete(node)
    s.commit()

@router.post("/maps/{id}/edges", status_code=201, dependencies=write)
def add_edge(id: int, body: EdgeIn, s=Depends(db)):
    a, b = sorted((body.source, body.target))  # связь без направления, без дублей
    if a == b or any(found(s, MapNode, n).map_id != id for n in (a, b)):
        raise HTTPException(422, "Нужны два разных устройства этой карты")
    s.add(MapEdge(map_id=id, source_id=a, target_id=b))
    s.commit()

@router.delete("/edges/{id}", status_code=204, dependencies=write)
def remove_edge(id: int, s=Depends(db)):
    s.delete(found(s, MapEdge, id))
    s.commit()

@router.post("/maps/{id}/shapes", status_code=201, dependencies=write)
def add_shape(id: int, body: ShapeIn, s=Depends(db)):
    found(s, Map, id)
    s.add(MapShape(map_id=id, **body.model_dump()))
    s.commit()

@router.put("/shapes/{id}", status_code=204, dependencies=write)
def edit_shape(id: int, body: ShapeIn, s=Depends(db)):
    shape = found(s, MapShape, id)
    for key, value in body.model_dump().items():
        setattr(shape, key, value)
    s.commit()

@router.delete("/shapes/{id}", status_code=204, dependencies=write)
def remove_shape(id: int, s=Depends(db)):
    s.delete(found(s, MapShape, id))
    s.commit()

@router.put("/edges/{id}", status_code=204, dependencies=write)
def style_edge(id: int, body: EdgeStyle, s=Depends(db)):
    edge = found(s, MapEdge, id)
    edge.label, edge.color = body.label, body.color
    s.commit()

@router.get("/software-map")
def software_map(s=Depends(db)):
    return {p.ref: {"x": p.x, "y": p.y} for p in s.scalars(select(SoftPosition))}

@router.put("/software-map/{ref}", status_code=204, dependencies=write)
def place(ref: str, body: Position, s=Depends(db)):
    if not ref.startswith(("software:", "service:")) or len(ref) > 30:
        raise HTTPException(422, "Неверный объект")
    s.merge(SoftPosition(ref=ref, x=body.x, y=body.y))
    s.commit()
