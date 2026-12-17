import { useCallback, useEffect, useRef, useState } from 'react'
import { Background, ConnectionMode, Controls, Edge, Handle, Node, NodeProps, Position, ReactFlow, ReactFlowProvider,
  useEdgesState, useNodesState, useReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { api, Device, DeviceType } from './api'
import Shape, { ShapeData } from './Shape'
import { imageUrl } from './ImagePicker'

const ICONS: Record<string, string> = { 'Компьютер': '🖥️', 'Сервер': '🗄️', 'Ноутбук': '💻', 'Роутер': '🌐',
  'Коммутатор': '🔀', 'Принтер': '🖨️', 'Точка доступа': '📶', 'NAS': '💾', 'Виртуальная машина': '🧊', 'Контроллер': '🎛️' }

type DeviceNode = Node<{ deviceId: number; name: string; ip: string; type: string; image?: string | null }, 'device'>

function Card({ data }: NodeProps<DeviceNode>) {
  return (
    <div className="card" title={data.type}>
      {[Position.Top, Position.Right, Position.Bottom, Position.Left].map(p => <Handle key={p} id={p} type="source" position={p} />)}
      {data.image ? <img className="preview" src={imageUrl(data.image)} alt="" /> : <span className="icon">{ICONS[data.type] ?? '📦'}</span>}
      <div><b>{data.name}</b><small>{data.ip}</small></div>
    </div>
  )
}
const nodeTypes = { device: Card, shape: Shape }

function sides(nodes: { id: number; x: number; y: number }[], source: number, target: number) {
  const a = nodes.find(n => n.id === source), b = nodes.find(n => n.id === target)
  if (!a || !b) return {}
  const dx = b.x - a.x, dy = b.y - a.y
  const [from, to] = Math.abs(dx) > Math.abs(dy)
    ? dx > 0 ? ['right', 'left'] : ['left', 'right']
    : dy > 0 ? ['bottom', 'top'] : ['top', 'bottom']
  return { sourceHandle: from, targetHandle: to }
}

type MapInfo = { id: number; name: string }
type EdgeData = { id: number; source: number; target: number; label: string; color: string }
type Content = { shapes: ShapeData[]; nodes: { id: number; device_id: number; x: number; y: number }[]; edges: EdgeData[] }
type Props = { devices: Device[]; types: DeviceType[]; readOnly: boolean; theme: 'dark' | 'light'; onOpen: (d: Device) => void; onError: (e: unknown) => void }

function Canvas({ devices, types, readOnly, theme, onOpen, onError }: Props) {
  const [maps, setMaps] = useState<MapInfo[]>([])
  const [mapId, setMapId] = useState(0)
  const [nodes, setNodes, onNodesChange] = useNodesState<Node<any>>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([])
  const flow = useReactFlow()

  const loadMaps = (select?: number) => api<MapInfo[]>('/maps').then(m => {
    setMaps(m)
    setMapId(current => select ?? (m.some(x => x.id === current) ? current : m[0]?.id ?? 0))
  }).catch(onError)
  useEffect(() => { loadMaps() }, [])

  const saveShape = (x: ShapeData) => api(`/shapes/${x.id}`, 'PUT', x).catch(onError).then(() => loadRef.current())
  const loadRef = useRef(() => {})
  const load = useCallback(() => {
    if (!mapId) { setNodes([]); setEdges([]); return }
    api<Content>(`/maps/${mapId}`).then(c => {
      setNodes([...c.shapes.map(x => ({ id: 's' + x.id, type: 'shape', position: { x: x.x, y: x.y }, width: x.w, height: x.h, zIndex: -1,
        data: { shape: x, save: readOnly ? undefined : saveShape } })), ...c.nodes.flatMap(n => {
        const d = devices.find(x => x.id === n.device_id)
        return d ? [{ id: String(n.id), type: 'device' as const, position: { x: n.x, y: n.y },
          data: { deviceId: n.device_id, name: d.name, image: d.image_id, ip: d.interfaces.find(i => i.ip)?.ip ?? '', type: types.find(t => t.id === d.type_id)?.name ?? '' } }] : []
      })])
      setEdges(c.edges.map(e => ({ id: String(e.id), label: e.label, data: { ...e }, style: e.color ? { stroke: e.color, strokeWidth: 2 } : undefined, source: String(e.source), target: String(e.target),
        ...sides(c.nodes, e.source, e.target) })))
    }).catch(onError)
  }, [mapId, devices, types])
  loadRef.current = load
  useEffect(load, [load])
  const addShape = (kind: 'area' | 'line') => {
    const c = flow.screenToFlowPosition({ x: window.innerWidth / 2, y: window.innerHeight / 2 })
    change(api(`/maps/${mapId}/shapes`, 'POST', { kind, label: kind === 'area' ? 'Область' : '', color: '#8b7cf6',
      x: c.x, y: c.y, w: kind === 'area' ? 320 : 300, h: kind === 'area' ? 200 : 24 }))
  }

  const change = (p: Promise<unknown>) => p.catch(onError).then(load)
  const free = devices.filter(d => !nodes.some(n => n.data.deviceId === d.id))
  const addDevice = (id: number) => {
    const c = flow.screenToFlowPosition({ x: window.innerWidth / 2, y: window.innerHeight / 2 })
    const shift = (nodes.length % 8) * 24
    change(api(`/maps/${mapId}/nodes`, 'POST', { device_id: id, x: c.x + shift, y: c.y + shift }))
  }
  const name = maps.find(m => m.id === mapId)?.name ?? ''
  const createMap = () => {
    const value = prompt('Название новой карты')?.trim()
    if (value) api<MapInfo>('/maps', 'POST', { name: value }).then(m => loadMaps(m.id)).catch(onError)
  }
  const renameMap = () => {
    const value = prompt('Новое название карты', name)?.trim()
    if (value) api(`/maps/${mapId}`, 'PUT', { name: value }).then(() => loadMaps()).catch(onError)
  }
  const selected = [...nodes, ...edges].some(x => x.selected)
  const removeSelected = () => flow.deleteElements({ nodes: nodes.filter(n => n.selected), edges: edges.filter(e => e.selected) })

  return (
    <div className="map">
      <div className="toolbar">
        <select aria-label="Карта" value={mapId} onChange={e => setMapId(+e.target.value)}>
          {maps.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
        </select>
        {!readOnly && <>
          <button onClick={createMap}>Новая карта</button>
          <button disabled={!mapId} onClick={renameMap}>Переименовать</button>
          <button className="danger" disabled={!mapId} onClick={() => confirm(`Удалить карту «${name}»? Устройства останутся в базе.`) &&
            api(`/maps/${mapId}`, 'DELETE').then(() => loadMaps()).catch(onError)}>Удалить карту</button>
          <select value="" disabled={!mapId || !free.length} onChange={e => addDevice(+e.target.value)}>
            <option value="">Добавить устройство на карту</option>
            {free.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <button disabled={!mapId} onClick={() => addShape('area')}>Добавить область</button>
          <button disabled={!mapId} onClick={() => addShape('line')}>Добавить линию</button>
          <button disabled={!selected} onClick={removeSelected}>Убрать с карты выбранное</button>
        </>}
      </div>
      {!readOnly && nodes.filter(n => n.selected && n.type === 'shape').slice(0, 1).map(n => {
        const x: ShapeData = n.data.shape
        return <div className="toolbar" key={n.id}>
          <input aria-label="Подпись" placeholder="Подпись" defaultValue={x.label} onBlur={e => e.target.value !== x.label && saveShape({ ...x, label: e.target.value })} />
          <input type="color" aria-label="Цвет" defaultValue={x.color} onBlur={e => e.target.value !== x.color && saveShape({ ...x, color: e.target.value })} />
          {x.kind === 'line' && <button onClick={() => saveShape({ ...x, w: x.h, h: x.w })}>Повернуть</button>}
        </div>
      })}
      {!readOnly && edges.filter(e => e.selected).slice(0, 1).map(e => {
        const x = e.data as EdgeData
        const save = (patch: Partial<EdgeData>) => change(api(`/edges/${x.id}`, 'PUT', { ...x, ...patch }))
        return <div className="toolbar" key={e.id}>
          <input aria-label="Подпись связи" placeholder="Подпись связи" defaultValue={x.label} onBlur={ev => ev.target.value !== x.label && save({ label: ev.target.value })} />
          <input type="color" aria-label="Цвет связи" defaultValue={x.color || '#8b7cf6'} onBlur={ev => ev.target.value !== x.color && save({ color: ev.target.value })} />
        </div>
      })}
      <div className="canvas">
        <ReactFlow key={mapId} nodes={nodes} edges={edges} nodeTypes={nodeTypes} colorMode={theme} fitView
          fitViewOptions={{ maxZoom: 1 }} connectionMode={ConnectionMode.Loose}
          nodesDraggable={!readOnly} nodesConnectable={!readOnly} deleteKeyCode={readOnly ? null : ['Delete', 'Backspace']}
          onNodesChange={onNodesChange} onEdgesChange={onEdgesChange}
          onNodeClick={(_, n) => { const d = devices.find(x => x.id === n.data.deviceId); if (d) onOpen(d) }}
          onNodeDragStop={(_, __, moved) => moved.forEach(n => n.type === 'shape'
            ? saveShape({ ...n.data.shape, ...n.position })
            : api(`/nodes/${n.id}`, 'PUT', n.position).catch(onError))}
          onConnect={c => change(api(`/maps/${mapId}/edges`, 'POST', { source: +c.source, target: +c.target }))}
          onDelete={({ nodes: gone, edges: cut }) => change((async () => {
            const ids = new Set(gone.map(n => n.id))
            for (const e of cut) if (!ids.has(e.source) && !ids.has(e.target)) await api(`/edges/${e.id}`, 'DELETE')
            for (const n of gone) await api(n.id.startsWith('s') ? `/shapes/${n.id.slice(1)}` : `/nodes/${n.id}`, 'DELETE')
          })())}>
          <Background />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  )
}

export default function MapView(props: Props) {
  return <ReactFlowProvider><Canvas {...props} /></ReactFlowProvider>
}
