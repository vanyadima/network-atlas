import { useEffect, useState } from 'react'
import { api } from './api'
import { Dependency, label, Obj } from './DependencyView'

export default function DeviceDependencies({ deviceId, onError }: { deviceId: number; onError: (e: unknown) => void }) {
  const [objects, setObjects] = useState<Obj[]>([])
  const [list, setList] = useState<Dependency[]>([])
  useEffect(() => {
    const ref = `device:${deviceId}`
    Promise.all([api<Obj[]>('/objects'), api<Dependency[]>('/dependencies')])
      .then(([o, d]) => { setObjects(o); setList(d.filter(x => x.source === ref || x.target === ref)) }).catch(onError)
  }, [deviceId])
  return <>
    <h3>Зависимости</h3>
    {list.map(d => <p key={d.id}>{label(objects, d.source)} <i>{d.kind}</i> {label(objects, d.target)}</p>)}
    {!list.length && <p className="muted">Нет. Добавляются в разделе «Зависимости».</p>}
  </>
}
