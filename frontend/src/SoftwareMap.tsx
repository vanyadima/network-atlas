import { useEffect, useState } from 'react'
import { Background, ConnectionMode, Controls, MarkerType, Node, ReactFlow, useNodesState } from '@xyflow/react'
import { api } from './api'
import { Dependency, label, Obj } from './DependencyView'

type Props = { readOnly: boolean; theme: 'dark' | 'light'; onError: (e: unknown) => void }
type Spot = { x: number; y: number }

export default function SoftwareMap({ readOnly, theme, onError }: Props) {
  const [objects, setObjects] = useState<Obj[]>([])
  const [list, setList] = useState<Dependency[]>([])
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([])
  const load = () => Promise.all([api<Obj[]>('/objects'), api<Dependency[]>('/dependencies'), api<Record<string, Spot>>('/software-map')])
    .then(([o, d, spots]) => {
      const programs = o.filter(x => !x.ref.startsWith('device:'))
      setObjects(programs)
      setList(d.filter(x => !x.source.startsWith('device:') && !x.target.startsWith('device:')))
      setNodes(programs.map((x, i) => ({ id: x.ref, position: spots[x.ref] ?? { x: (i % 4) * 240, y: Math.floor(i / 4) * 120 },
        data: { label: label(programs, x.ref) }, sourcePosition: 'right' as never, targetPosition: 'left' as never })))
    }).catch(onError)
  useEffect(() => { load() }, [])
  const act = (p: Promise<unknown>) => p.catch(onError).then(load)
  const edges = list.map(d => ({ id: String(d.id), source: d.source, target: d.target, label: d.kind, markerEnd: { type: MarkerType.ArrowClosed } }))

  return <div className="map">
    <p className="muted">Протяните линию от программы, которая зависит, к той, от которой она зависит. Нажмите на линию, чтобы изменить или удалить связь. Программы берутся из каталога.</p>
    <div className="canvas">
      <ReactFlow nodes={nodes} edges={edges} onNodesChange={onNodesChange} colorMode={theme} connectionMode={ConnectionMode.Strict}
        nodesDraggable={!readOnly} nodesConnectable={!readOnly} deleteKeyCode={null}
        onNodeDragStop={(_, __, moved) => moved.forEach(n => api(`/software-map/${n.id}`, 'PUT', n.position).catch(onError))}
        onConnect={c => act(api('/dependencies', 'POST', { source: c.source, target: c.target, kind: 'использует' }))}
        onEdgeClick={(_, e) => {
          const d = list.find(x => String(x.id) === e.id)
          if (readOnly || !d) return
          const kind = prompt('Тип связи (очистите поле, чтобы удалить связь)', d.kind)
          if (kind === null) return
          act(kind.trim() ? api(`/dependencies/${d.id}`, 'PUT', { ...d, kind }) : api(`/dependencies/${d.id}`, 'DELETE'))
        }}>
        <Background /><Controls showInteractive={false} />
      </ReactFlow>
    </div>
    {!objects.length && <p className="muted">Добавьте программы в разделе «Программное обеспечение».</p>}
  </div>
}
