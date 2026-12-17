import { useEffect, useState } from 'react'
import { api, Device } from './api'

type Job = { status: string; checked: number; total: number; found: number; error: string; started_at: string | null; finished_at: string | null }
type Subnet = { id: number; name: string; cidr: string; mask: string; scanner: string; devices: number; job: Job | null }
export type Result = { id: number; device_id: number | null; ip: string; mac: string; outcome: string; seen_at: string }
type Props = { devices: Device[]; readOnly: boolean; onChanged: () => void; onError: (e: unknown) => void }

const STATUS: Record<string, string> = { queued: 'В очереди', running: 'Сканируется', done: 'Завершено', error: 'Ошибка' }
const active = (j: Job | null) => j?.status === 'queued' || j?.status === 'running'
const seconds = (j: Job) => j.started_at ? Math.round(((j.finished_at ? Date.parse(j.finished_at) : Date.now()) - Date.parse(j.started_at)) / 1000) : 0
const empty = { id: 0, name: '', cidr: '', scanner: 'local' }

export default function ScanView({ devices, readOnly, onChanged, onError }: Props) {
  const [subnets, setSubnets] = useState<Subnet[]>([])
  const [results, setResults] = useState<Result[]>([])
  const [picked, setPicked] = useState<number[]>([])
  const [form, setForm] = useState(empty)
  const [target, setTarget] = useState<Record<number, number>>({})
  const load = () => Promise.all([api<Subnet[]>('/subnets'), api<Result[]>('/results')])
    .then(([s, r]) => { setSubnets(s); setResults(r) }).catch(onError)
  const busy = subnets.some(s => active(s.job))
  const found = subnets.reduce((sum, s) => sum + (s.job?.found ?? 0), 0)
  useEffect(() => { load() }, [])
  useEffect(() => { if (busy) { const t = setInterval(load, 2000); return () => clearInterval(t) } }, [busy])
  useEffect(() => { onChanged() }, [busy, found])
  const act = (p: Promise<unknown>) => p.then(() => { load(); onChanged() }).catch(onError)
  const deviceName = (id: number | null) => devices.find(d => d.id === id)?.name ?? 'удалено'
  const conflicts = results.filter(r => r.outcome === 'conflict')
  const fresh = results.filter(r => r.outcome === 'new')

  return <>
    {!readOnly && <>
      <div className="toolbar">
        <button className="primary" disabled={!subnets.length} onClick={() =>
          act(api('/scans', 'POST', { subnet_ids: picked.length ? picked : subnets.map(s => s.id) }))}>Сканировать сеть</button>
        <span className="muted">{picked.length ? `Выбрано подсетей: ${picked.length}` : 'Будут проверены все подсети'}</span>
      </div>
      <div className="toolbar">
        <button onClick={() => api<{ leases: number; renamed: number }>('/mikrotik/hostnames', 'POST')
          .then(r => { alert(`Имён в MikroTik: ${r.leases}. Переименовано устройств: ${r.renamed}.`); onChanged() }).catch(onError)}>Получить имена из MikroTik</button>
      </div>
      <div className="toolbar">
        <input placeholder="Название" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
        <input placeholder="192.168.1.0/24" value={form.cidr} onChange={e => setForm({ ...form, cidr: e.target.value })} />
        <input aria-label="Сканер" title="Имя сканирующего узла" value={form.scanner} onChange={e => setForm({ ...form, scanner: e.target.value })} />
        <button disabled={!form.name || !form.cidr} onClick={() => api(form.id ? `/subnets/${form.id}` : '/subnets', form.id ? 'PUT' : 'POST', form)
          .then(() => { setForm(empty); load() }).catch(onError)}>{form.id ? 'Сохранить подсеть' : 'Добавить подсеть'}</button>
        {!!form.id && <button onClick={() => setForm(empty)}>Отмена</button>}
      </div>
    </>}
    <table>
      <thead><tr><th>Подсеть</th><th>Адрес и маска</th><th>Устройств</th><th>Последнее сканирование</th><th>Статус</th><th /></tr></thead>
      <tbody>{subnets.map(s => <tr key={s.id}>
        <td><label className="check"><input type="checkbox" checked={picked.includes(s.id)}
          onChange={e => setPicked(e.target.checked ? [...picked, s.id] : picked.filter(x => x !== s.id))} />{s.name}</label></td>
        <td>{s.cidr}<br /><small className="muted">{s.mask}</small></td>
        <td>{s.devices}</td>
        <td>{s.job?.finished_at ? new Date(s.job.finished_at).toLocaleString('ru-RU') : 'Не было'}</td>
        <td>{s.job ? STATUS[s.job.status] : 'Ожидает запуска'}
          {s.job && s.job.status !== 'queued' && <div><progress max={s.job.total || 1} value={s.job.checked} /><br />
            <small>Проверено {s.job.checked} из {s.job.total}, найдено {s.job.found}, {seconds(s.job)} с</small></div>}
          {s.job?.error && <div className="error">{s.job.error}</div>}</td>
        <td>{!readOnly && <>
          <button onClick={() => setForm(s)}>Изменить</button>{' '}
          <button className="danger" onClick={() => confirm(`Удалить подсеть «${s.name}»? История её сканирований тоже удалится.`) && act(api(`/subnets/${s.id}`, 'DELETE'))}>Удалить</button>
        </>}</td>
      </tr>)}</tbody>
    </table>
    {!!conflicts.length && <h3>Конфликты адресов</h3>}
    {conflicts.map(r => <div className="toolbar" key={r.id}>
      <span>{r.ip} отвечает с MAC {r.mac}. Совпадает с записью «{deviceName(r.device_id)}».</span>
      {!readOnly && <>
        <select value={target[r.id] ?? r.device_id ?? ''} onChange={e => setTarget({ ...target, [r.id]: +e.target.value })}>
          <option value="" disabled>Выберите устройство</option>
          {devices.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
        <button onClick={() => act(api(`/results/${r.id}/resolve`, 'POST', { action: 'assign', device_id: target[r.id] ?? r.device_id }))}>Назначить адреса ему</button>
        <button onClick={() => act(api(`/results/${r.id}/resolve`, 'POST', { action: 'new' }))}>Создать новое</button>
        <button onClick={() => act(api(`/results/${r.id}/resolve`, 'POST', { action: 'ignore' }))}>Игнорировать</button>
      </>}
    </div>)}
    {!!fresh.length && <h3>Недавно обнаруженные новые устройства</h3>}
    {fresh.map(r => <div className="row" key={r.id}><span>{deviceName(r.device_id)}: {r.ip}, {r.mac}</span>
      <small className="muted">{new Date(r.seen_at).toLocaleString('ru-RU')}</small></div>)}
  </>
}
