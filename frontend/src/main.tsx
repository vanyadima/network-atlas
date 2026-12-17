import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, Device, DeviceType } from './api'
import DevicePanel from './DevicePanel'
import MapView from './MapView'
import ScanView from './ScanView'
import SoftwareView from './SoftwareView'
import DependencyView from './DependencyView'
import AdminView from './AdminView'
import SettingsView from './SettingsView'
import SoftwareMap from './SoftwareMap'
import './styles.css'

function Login({ onDone }: { onDone: () => void }) {
  const [login, setLogin] = useState(''), [password, setPassword] = useState(''), [error, setError] = useState('')
  return (
    <form className="login" onSubmit={e => {
      e.preventDefault()
      api<{ token: string; role: string }>('/login', 'POST', { login, password })
        .then(r => { sessionStorage.setItem('token', r.token); sessionStorage.setItem('role', r.role); onDone() })
        .catch(x => setError(x.message))
    }}>
      <h1>Network Atlas</h1>
      <label>Логин<input value={login} onChange={e => setLogin(e.target.value)} autoFocus required /></label>
      <label>Пароль<input type="password" value={password} onChange={e => setPassword(e.target.value)} required /></label>
      {error && <p className="error">{error}</p>}
      <button className="primary">Войти</button>
    </form>
  )
}

function Workspace() {
  const [page, setPage] = useState<'map' | 'devices' | 'types' | 'scan' | 'software' | 'deps' | 'admin' | 'settings' | 'softmap'>('map')
  const [devices, setDevices] = useState<Device[]>([])
  const [types, setTypes] = useState<DeviceType[]>([])
  const [selected, setSelected] = useState<Device | null>(null)
  const [query, setQuery] = useState(''), [filter, setFilter] = useState(0), [sort, setSort] = useState<'name' | 'type' | 'ip'>('name')
  const [error, setError] = useState(''), [newType, setNewType] = useState('')
  const [theme, setTheme] = useState(localStorage.getItem('theme') ?? 'dark')
  const [mini, setMini] = useState(localStorage.getItem('mini') === '1')
  const readOnly = sessionStorage.getItem('role') === 'viewer'
  const fail = (e: unknown) => setError((e as Error).message)
  const load = () => Promise.all([api<Device[]>('/devices'), api<DeviceType[]>('/types')])
    .then(([d, t]) => { setDevices(d); setTypes(t); setError('') }).catch(fail)
  useEffect(() => { load() }, [])
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem('theme', theme) }, [theme])

  const typeName = (id: number) => types.find(t => t.id === id)?.name ?? ''
  const key = (d: Device) => sort === 'name' ? d.name : sort === 'type' ? typeName(d.type_id) : d.interfaces[0]?.ip ?? ''
  const rows = devices
    .filter(d => (!filter || d.type_id === filter) &&
      [d.name, d.vendor, d.model, ...d.interfaces.flatMap(i => [i.ip, i.mac])].join(' ').toLowerCase().includes(query.toLowerCase()))
    .sort((a, b) => key(a).localeCompare(key(b), 'ru', { numeric: true }))
  const typeAction = (path: string, method: string, body?: unknown) => api(path, method, body).then(load).catch(fail)

  return (
    <div className="app">
      <nav className={mini ? 'mini-nav' : ''}>
        <button data-i="☰" title="Свернуть или развернуть меню" onClick={() => { localStorage.setItem('mini', mini ? '0' : '1'); setMini(!mini) }}>☰ Network Atlas</button>
        <button data-i="🧩" title="Карта программ" className={page === 'softmap' ? 'active' : ''} onClick={() => { setPage('softmap'); setSelected(null) }}>Карта программ</button>
        <button className={page === 'map' ? 'active' : ''} onClick={() => setPage('map')} data-i="🗺️" title="Карта сети">Карта сети</button>
        <button className={page === 'devices' ? 'active' : ''} onClick={() => setPage('devices')} data-i="🖥️" title="Устройства">Устройства</button>
        <button className={page === 'types' ? 'active' : ''} onClick={() => { setPage('types'); setSelected(null) }} data-i="🏷️" title="Типы устройств">Типы устройств</button>
        <button className={page === 'scan' ? 'active' : ''} onClick={() => { setPage('scan'); setSelected(null) }} data-i="📡" title="Подсети и сканирование">Подсети и сканирование</button>
        <button className={page === 'software' ? 'active' : ''} onClick={() => { setPage('software'); setSelected(null) }} data-i="📦" title="Программное обеспечение">Программное обеспечение</button>
        <button className={page === 'deps' ? 'active' : ''} onClick={() => { setPage('deps'); setSelected(null) }} data-i="🔗" title="Зависимости">Зависимости</button>
        {sessionStorage.getItem('role') === 'admin' && <button className={page === 'admin' ? 'active' : ''} onClick={() => { setPage('admin'); setSelected(null) }} data-i="🛠️" title="Административная панель">Административная панель</button>}
        <button className={page === 'settings' ? 'active' : ''} onClick={() => { setPage('settings'); setSelected(null) }} data-i="⚙️" title="Настройки">Настройки</button>
        <span />
        <button data-i="🌓" title="Сменить тему" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>{theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'}</button>
        <button onClick={() => { sessionStorage.clear(); location.reload() }} data-i="🚪" title="Выйти">Выйти</button>
      </nav>
      <main>
        {error && <p className="error" role="alert">{error}</p>}
        {page === 'map' ? <MapView devices={devices} types={types} readOnly={readOnly} theme={theme === 'light' ? 'light' : 'dark'}
          onOpen={setSelected} onError={fail} /> : page === 'softmap' ? <SoftwareMap readOnly={readOnly} theme={theme === 'light' ? 'light' : 'dark'} onError={fail} /> : page === 'admin' ? <AdminView onError={fail} /> : page === 'settings' ? <SettingsView onError={fail} /> : page === 'deps' ? <DependencyView readOnly={readOnly} theme={theme === 'light' ? 'light' : 'dark'} onError={fail} /> : page === 'software' ? <SoftwareView readOnly={readOnly} onError={fail} /> : page === 'scan' ? <ScanView devices={devices} readOnly={readOnly} onChanged={load} onError={fail} /> : page === 'devices' ? <>
          <div className="toolbar">
            <input placeholder="Поиск по названию, IP, MAC" value={query} onChange={e => setQuery(e.target.value)} />
            <select value={filter} onChange={e => setFilter(+e.target.value)}>
              <option value={0}>Все типы</option>
              {types.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
            {!readOnly && <button className="primary" disabled={!types.length} onClick={() => setSelected({
              name: '', type_id: types[0].id, vendor: '', model: '', description: '', comment: '', interfaces: [],
            })}>Создать устройство</button>}
          </div>
          <table>
            <thead><tr>{([['name', 'Название'], ['type', 'Тип'], ['ip', 'IP-адрес']] as const).map(([k, label]) =>
              <th key={k}><button onClick={() => setSort(k)}>{label}{sort === k ? ' ↓' : ''}</button></th>)}<th>MAC-адрес</th></tr></thead>
            <tbody>{rows.map(d => (
              <tr key={d.id} tabIndex={0} className={selected?.id === d.id ? 'active' : ''}
                onClick={() => setSelected(d)} onKeyDown={e => e.key === 'Enter' && setSelected(d)}>
                <td>{d.name}</td><td>{typeName(d.type_id)}</td>
                <td>{d.interfaces.map(i => i.ip).filter(Boolean).join(', ')}</td>
                <td>{d.interfaces.map(i => i.mac).filter(Boolean).join(', ')}</td>
              </tr>
            ))}</tbody>
          </table>
          {!rows.length && <p className="muted">Устройства не найдены. Создайте устройство или измените поиск.</p>}
        </> : <>
          {!readOnly && <div className="toolbar">
            <input placeholder="Название нового типа" value={newType} onChange={e => setNewType(e.target.value)} />
            <button className="primary" disabled={!newType.trim()} onClick={() => typeAction('/types', 'POST', { name: newType }).then(() => setNewType(''))}>Добавить тип</button>
          </div>}
          {types.map(t => (
            <div className="row" key={t.id}>
              <span>{t.name}</span>
              {!readOnly && <>
                <button onClick={() => { const name = prompt('Новое название', t.name); if (name?.trim()) typeAction(`/types/${t.id}`, 'PUT', { name }) }}>Переименовать</button>
                <button className="danger" onClick={() => confirm(`Удалить тип «${t.name}»?`) && typeAction(`/types/${t.id}`, 'DELETE')}>Удалить</button>
              </>}
            </div>
          ))}
        </>}
      </main>
      {selected && <DevicePanel key={selected.id ?? 'new'} device={selected} types={types} readOnly={readOnly}
        onClose={() => setSelected(null)} onSaved={() => { setSelected(null); load() }} onError={fail} />}
    </div>
  )
}

function App() {
  const [auth, setAuth] = useState(!!sessionStorage.getItem('token'))
  return auth ? <Workspace /> : <Login onDone={() => setAuth(true)} />
}
createRoot(document.getElementById('root')!).render(<App />)
