import { Node, NodeProps, NodeResizer } from '@xyflow/react'

export type ShapeData = { id: number; kind: 'area' | 'line'; label: string; color: string; x: number; y: number; w: number; h: number }
type ShapeNode = Node<{ shape: ShapeData; save?: (s: ShapeData) => void }, 'shape'>

export default function Shape({ data: { shape, save }, selected, width = shape.w, height = shape.h }: NodeProps<ShapeNode>) {
  return <>
    <NodeResizer isVisible={selected && !!save} minWidth={20} minHeight={20}
      onResizeEnd={(_, p) => save?.({ ...shape, x: p.x, y: p.y, w: p.width, h: p.height })} />
    {shape.kind === 'area'
      ? <div className="area" style={{ borderColor: shape.color, background: shape.color + '22' }}><b style={{ color: shape.color }}>{shape.label}</b></div>
      : <div className="line"><i style={width >= height ? { width: '100%', height: 3, background: shape.color } : { height: '100%', width: 3, background: shape.color }} /><b>{shape.label}</b></div>}
  </>
}
