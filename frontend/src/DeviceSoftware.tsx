import { useEffect, useState } from 'react'
import { api } from './api'
import type { Software } from './SoftwareView'

type Props = { deviceId: number; readOnly: boolean; onError: (e: unknown) => void }

export default function DeviceSoftware({ deviceId, readOnly, onError }: Props) {
  const [all, setAll] = useState<Software[]>([])
  const [ids, setIds] = useState<number[]>([])
  const url = `/devices/${deviceId}/software`
  const load = () => Promise.all([api<Software[]>('/software'), api<number[]>(url)])
    .then(([s, i]) => { setAll(s); setIds(i) }).catch(onError)
  useEffect(() => { load() }, [])
  const act = (id: number, method: string) => api(`${url}/${id}`, method).then(load).catch(onError)
  const title = (s: Software) => `${s.name} ${s.version}`

  return <>
    <h3>Программное обеспечение</h3>
    {all.filter(s => ids.includes(s.id)).map(s => <div className="row" key={s.id}>
      <span>{s.icon || '📦'} {title(s)}</span>
      {!readOnly && <button onClick={() => act(s.id, 'DELETE')}>Убрать</button>}
    </div>)}
    {!ids.length && <p className="muted">Программы не назначены.</p>}
    {!readOnly && <select value="" onChange={e => act(+e.target.value, 'POST')}>
      <option value="">Добавить из каталога</option>
      {all.filter(s => !ids.includes(s.id)).map(s => <option key={s.id} value={s.id}>{title(s)}</option>)}
    </select>}
  </>
}
