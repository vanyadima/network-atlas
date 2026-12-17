import { useEffect, useState } from 'react'
import { api } from './api'
import { Img, imageUrl } from './ImagePicker'

type User = { id: number; login: string; role: string; password?: string }
type Entry = { id: number; at: string; user: string; action: string }
const ROLES: Record<string, string> = { admin: 'Администратор', editor: 'Редактирование', viewer: 'Просмотр' }
const empty: User = { id: 0, login: '', role: 'viewer', password: '' }

export default function AdminView({ onError }: { onError: (e: unknown) => void }) {
  const [users, setUsers] = useState<User[]>([])
  const [images, setImages] = useState<Img[]>([])
  const [log, setLog] = useState<Entry[]>([])
  const [form, setForm] = useState<User>(empty)
  const load = () => Promise.all([api<User[]>('/users'), api<Img[]>('/images'), api<Entry[]>('/audit')])
    .then(([u, i, l]) => { setUsers(u); setImages(i); setLog(l) }).catch(onError)
  useEffect(() => { load() }, [])
  const act = (p: Promise<unknown>) => p.then(load).catch(onError)

  return <>
    <h3>Пользователи и роли</h3>
    <div className="toolbar">
      <input placeholder="Логин" value={form.login} onChange={e => setForm({ ...form, login: e.target.value })} />
      <input type="password" autoComplete="new-password" placeholder={form.id ? 'Новый пароль (необязательно)' : 'Пароль от 8 символов'}
        value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
      <select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}>
        {Object.entries(ROLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select>
      <button className="primary" disabled={!form.login} onClick={() => api(form.id ? `/users/${form.id}` : '/users', form.id ? 'PUT' : 'POST', form)
        .then(() => { setForm(empty); load() }).catch(onError)}>{form.id ? 'Сохранить' : 'Создать пользователя'}</button>
      {!!form.id && <button onClick={() => setForm(empty)}>Отмена</button>}
    </div>
    {users.map(u => <div className="row" key={u.id}><span>{u.login}, {ROLES[u.role].toLowerCase()}</span>
      <button onClick={() => setForm({ ...u, password: '' })}>Изменить</button>
      <button className="danger" onClick={() => confirm(`Удалить пользователя «${u.login}»?`) && act(api(`/users/${u.id}`, 'DELETE'))}>Удалить</button>
    </div>)}
    <h3>Изображения</h3>
    {images.map(i => <div className="row" key={i.id}><img className="preview" src={imageUrl(i.id)} alt="" /><span>{i.name}</span>
      <button className="danger" onClick={() => confirm(`Удалить «${i.name}»?`) && act(api(`/images/${i.id}`, 'DELETE'))}>Удалить</button>
    </div>)}
    {!images.length && <p className="muted">Загрузите изображение в карточке устройства или программы.</p>}
    <h3>Журнал действий (последние 300)</h3>
    <table><tbody>{log.map(a => <tr key={a.id}><td>{new Date(a.at).toLocaleString('ru-RU')}</td><td>{a.user}</td><td>{a.action}</td></tr>)}</tbody></table>
  </>
}
