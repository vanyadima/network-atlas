import { useEffect, useState } from 'react'
import { Background, Controls, MarkerType, ReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { api } from './api'

export type Obj = { ref: string; name: string }
export type Dependency = { id: number; source: string; target: string; kind: string; description: string; comment: string }
type Props = { readOnly: boolean; theme: 'dark' | 'light'; onError: (e: unknown) => void }

export const ICON: Record<string, string> = { device: '🖥️', software: '📦', service: '⚙️' }
export const label = (objects: Obj[], ref: string) => `${ICON[ref.split(':')[0]]} ${objects.find(o => o.ref === ref)?.name ?? 'удалено'}`
const empty = { id: 0, source: '', target: '', kind: 'использует', description: '', comment: '' }

/** Слои слева направо: зависящий объект левее того, от чего он зависит. */
function levels(list: Dependency[]) {
  const level = new Map<string, number>()
  list.forEach(d => { level.set(d.source, 0); level.set(d.target, 0) })
  for (let i = 0; i < Math.min(level.size, 20); i++)
    list.forEach(d => level.set(d.target, Math.max(level.get(d.target)!, level.get(d.source)! + 1)))
  return level
}

export default function DependencyView({ readOnly, theme, onError }: Props) {
  const [objects, setObjects] = useState<Obj[]>([])
  const [list, setList] = useState<Dependency[]>([])
  const [form, setForm] = useState<Dependency>(empty)
  const [focus, setFocus] = useState(''), [service, setService] = useState('')
  const load = () => Promise.all([api<Obj[]>('/objects'), api<Dependency[]>('/dependencies')])
    .then(([o, d]) => { setObjects(o); setList(d) }).catch(onError)
  useEffect(() => { load() }, [])
  const act = (p: Promise<unknown>) => p.then(load).catch(onError)

  const shown = focus ? list.filter(d => d.source === focus || d.target === focus) : list
  const level = levels(shown), rows: number[] = []
  const nodes = [...level].map(([ref, x]) => {
    const y = rows[x] = (rows[x] ?? -1) + 1
    return { id: ref, position: { x: x * 290, y: y * 90 }, data: { label: label(objects, ref) },
      sourcePosition: 'right' as never, targetPosition: 'left' as never }
  })
  const edges = shown.map(d => ({ id: String(d.id), source: d.source, target: d.target, label: d.kind,
    markerEnd: { type: MarkerType.ArrowClosed } }))
  const pick = (key: 'source' | 'target', title: string) => <label>{title}
    <select value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })}>
      <option value="">Выберите объект</option>
      {objects.map(o => <option key={o.ref} value={o.ref}>{label(objects, o.ref)}</option>)}
    </select></label>

  return <>
    {!readOnly && <fieldset className="editor">
      {pick('source', 'Источник (кто зависит)')}
      <label>Тип связи<input list="kinds" value={form.kind} onChange={e => setForm({ ...form, kind: e.target.value })} /></label>
      <datalist id="kinds">{['использует', 'получает данные из', 'работает на', 'подключён к'].map(k => <option key={k} value={k} />)}</datalist>
      {pick('target', 'Получатель (от чего зависит)')}
      <label>Описание<input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></label>
      <label>Комментарий<input value={form.comment} onChange={e => setForm({ ...form, comment: e.target.value })} /></label>
      <div className="toolbar">
        <button className="primary" disabled={!form.source || !form.target || !form.kind.trim()}
          onClick={() => api(form.id ? `/dependencies/${form.id}` : '/dependencies', form.id ? 'PUT' : 'POST', form)
            .then(() => { setForm(empty); load() }).catch(onError)}>{form.id ? 'Сохранить связь' : 'Создать зависимость'}</button>
        {!!form.id && <button onClick={() => setForm(empty)}>Отмена</button>}
      </div>
      <div className="toolbar">
        <input placeholder="Новый сервис" value={service} onChange={e => setService(e.target.value)} />
        <button disabled={!service.trim()} onClick={() => act(api('/services', 'POST', { name: service }).then(() => setService('')))}>Добавить сервис</button>
        <select value="" onChange={e => { const o = objects.find(x => x.ref === e.target.value)
          if (o && confirm(`Удалить сервис «${o.name}» и его зависимости?`)) act(api(`/services/${o.ref.split(':')[1]}`, 'DELETE')) }}>
          <option value="">Удалить сервис</option>
          {objects.filter(o => o.ref.startsWith('service:')).map(o => <option key={o.ref} value={o.ref}>{o.name}</option>)}
        </select>
      </div>
    </fieldset>}
    <div className="toolbar">
      <select aria-label="Показать связи объекта" value={focus} onChange={e => setFocus(e.target.value)}>
        <option value="">Все зависимости</option>
        {objects.map(o => <option key={o.ref} value={o.ref}>{label(objects, o.ref)}</option>)}
      </select>
    </div>
    {shown.length ? <div className="graph">
      <ReactFlow key={shown.map(d => d.id + d.source + d.target).join() + objects.length} nodes={nodes} edges={edges}
        colorMode={theme} fitView fitViewOptions={{ maxZoom: 1 }} nodesConnectable={false} nodesDraggable={false} deleteKeyCode={null}>
        <Background /><Controls showInteractive={false} />
      </ReactFlow>
    </div> : <p className="muted">Зависимостей пока нет.</p>}
    <table>
      <thead><tr><th>Источник</th><th>Тип связи</th><th>Получатель</th><th>Описание</th><th>Комментарий</th><th /></tr></thead>
      <tbody>{shown.map(d => <tr key={d.id}>
        <td>{label(objects, d.source)}</td><td>{d.kind}</td><td>{label(objects, d.target)}</td><td>{d.description}</td><td>{d.comment}</td>
        <td>{!readOnly && <><button onClick={() => setForm(d)}>Изменить</button>{' '}
          <button className="danger" onClick={() => confirm('Удалить зависимость?') && act(api(`/dependencies/${d.id}`, 'DELETE'))}>Удалить</button></>}</td>
      </tr>)}</tbody>
    </table>
  </>
}
