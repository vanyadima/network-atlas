import { useEffect, useState } from 'react'
import { api, Device, DeviceType, Iface } from './api'
import DeviceSoftware from './DeviceSoftware'
import DeviceDependencies from './DeviceDependencies'
import ImagePicker from './ImagePicker'
import type { Result } from './ScanView'

type Props = { device: Device; types: DeviceType[]; readOnly: boolean; onClose: () => void; onSaved: () => void; onError: (e: unknown) => void }

export default function DevicePanel({ device, types, readOnly, onClose, onSaved, onError }: Props) {
  const [d, setD] = useState(device)
  const [history, setHistory] = useState<Result[]>([])
  useEffect(() => { if (device.id) api<Result[]>(`/devices/${device.id}/history`).then(setHistory).catch(onError) }, [])
  const set = (patch: Partial<Device>) => setD({ ...d, ...patch })
  const setIface = (n: number, patch: Partial<Iface>) =>
    set({ interfaces: d.interfaces.map((x, i) => (i === n ? { ...x, ...patch } : x)) })
  const run = (p: Promise<unknown>) => p.then(onSaved).catch(onError)
  const text = (key: 'name' | 'vendor' | 'model', label: string) => (
    <label>{label}<input value={d[key]} onChange={e => set({ [key]: e.target.value })} /></label>
  )
  const area = (key: 'description' | 'comment', label: string) => (
    <label>{label}<textarea value={d[key]} onChange={e => set({ [key]: e.target.value })} /></label>
  )
  const date = (v?: string) => (v ? new Date(v).toLocaleString('ru-RU') : '')

  return (
    <aside className="panel">
      <header><h2>{d.id ? device.name : 'Новое устройство'}</h2><button onClick={onClose}>Закрыть</button></header>
      <fieldset disabled={readOnly}>
        {text('name', 'Название')}
        <label>Тип<select value={d.type_id} onChange={e => set({ type_id: +e.target.value })}>
          {types.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select></label>
        <ImagePicker value={d.image_id} onChange={image_id => set({ image_id })} onError={onError} />
        {text('vendor', 'Производитель')}
        {text('model', 'Модель')}
        {area('description', 'Описание')}
        {area('comment', 'Комментарий администратора')}
        <h3>Сетевые интерфейсы</h3>
        {d.interfaces.map((f, n) => (
          <div className="iface" key={n}>
            <input placeholder="Имя (eth0)" value={f.name} onChange={e => setIface(n, { name: e.target.value })} />
            <input placeholder="IP-адрес" value={f.ip ?? ''} onChange={e => setIface(n, { ip: e.target.value })} />
            <input placeholder="MAC-адрес" value={f.mac ?? ''} onChange={e => setIface(n, { mac: e.target.value })} />
            <button onClick={() => set({ interfaces: d.interfaces.filter((_, i) => i !== n) })}>Убрать</button>
          </div>
        ))}
        <button onClick={() => set({ interfaces: [...d.interfaces, { name: '', ip: '', mac: '' }] })}>Добавить интерфейс</button>
        {!readOnly && <div className="actions">
          <button className="primary" onClick={() => run(api(d.id ? `/devices/${d.id}` : '/devices', d.id ? 'PUT' : 'POST', d))}>Сохранить</button>
          {d.id && <button className="danger" onClick={() => confirm(`Удалить «${device.name}»?`) && run(api(`/devices/${d.id}`, 'DELETE'))}>Удалить</button>}
        </div>}
      </fieldset>
      {d.id && <DeviceSoftware deviceId={d.id} readOnly={readOnly} onError={onError} />}
      {d.id && <DeviceDependencies deviceId={d.id} onError={onError} />}
      {d.id && <p className="muted">Добавлено: {date(d.created_at)}<br />Изменено: {date(d.updated_at)}</p>}
      {d.id && <><h3>История обнаружения</h3>
        <p className="muted">{history.length ? history.map(h => <span key={h.id}>{date(h.seen_at)}: {h.ip}, {h.mac}<br /></span>) : 'Не обнаруживалось при сканировании'}</p></>}
    </aside>
  )
}
