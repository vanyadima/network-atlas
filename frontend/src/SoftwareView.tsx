import { useEffect, useState } from 'react'
import { api } from './api'
import ImagePicker, { imageUrl } from './ImagePicker'

export type Category = { id: number; name: string }
export type Software = { id: number; name: string; version: string; category_id: number; vendor: string
  description: string; image_id?: string | null; icon: string; website: string; comment: string; devices: number }
type Props = { readOnly: boolean; onError: (e: unknown) => void }

export default function SoftwareView({ readOnly, onError }: Props) {
  const [items, setItems] = useState<Software[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [form, setForm] = useState<Software | null>(null)
  const [query, setQuery] = useState(''), [filter, setFilter] = useState(0), [name, setName] = useState('')
  const load = () => Promise.all([api<Software[]>('/software'), api<Category[]>('/categories')])
    .then(([s, c]) => { setItems(s); setCategories(c) }).catch(onError)
  useEffect(() => { load() }, [])
  const act = (p: Promise<unknown>) => p.then(load).catch(onError)
  const set = (patch: Partial<Software>) => setForm({ ...form!, ...patch })
  const input = (key: 'name' | 'version' | 'vendor' | 'icon' | 'website', label: string) =>
    <label>{label}<input value={form![key]} onChange={e => set({ [key]: e.target.value })} /></label>
  const area = (key: 'description' | 'comment', label: string) =>
    <label>{label}<textarea value={form![key]} onChange={e => set({ [key]: e.target.value })} /></label>
  const rows = items.filter(x => (!filter || x.category_id === filter) &&
    `${x.name} ${x.version} ${x.vendor}`.toLowerCase().includes(query.toLowerCase()))

  return <>
    <div className="toolbar">
      <input placeholder="Поиск по названию" value={query} onChange={e => setQuery(e.target.value)} />
      <select value={filter} onChange={e => setFilter(+e.target.value)}>
        <option value={0}>Все категории</option>
        {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      {!readOnly && <button className="primary" disabled={!categories.length} onClick={() => setForm({
        id: 0, name: '', version: '', category_id: filter || categories[0].id, vendor: '', description: '',
        icon: '', website: '', comment: '', devices: 0 })}>Добавить программу</button>}
    </div>
    {form && <fieldset className="editor" disabled={readOnly}>
      {input('name', 'Название')}{input('version', 'Версия')}
      <label>Категория<select value={form.category_id} onChange={e => set({ category_id: +e.target.value })}>
        {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select></label>
      {input('vendor', 'Производитель или разработчик')}{input('icon', 'Значок (эмодзи)')}{input('website', 'Официальный сайт')}
      <ImagePicker value={form.image_id} onChange={image_id => set({ image_id })} onError={onError} />
      {area('description', 'Описание')}{area('comment', 'Комментарии')}
      <div className="toolbar">
        {!readOnly && <button className="primary" onClick={() => api(form.id ? `/software/${form.id}` : '/software', form.id ? 'PUT' : 'POST', form)
          .then(() => { setForm(null); load() }).catch(onError)}>Сохранить</button>}
        <button onClick={() => setForm(null)}>Отмена</button>
      </div>
    </fieldset>}
    <table>
      <thead><tr><th>Программа</th><th>Версия</th><th>Категория</th><th>Разработчик</th><th>Устройств</th><th /></tr></thead>
      <tbody>{rows.map(x => <tr key={x.id}>
        <td>{x.image_id ? <img className="mini" src={imageUrl(x.image_id)} alt="" /> : x.icon || '📦'} {x.name}{x.website && <> <a href={x.website} target="_blank" rel="noreferrer">сайт</a></>}</td>
        <td>{x.version}</td><td>{categories.find(c => c.id === x.category_id)?.name}</td><td>{x.vendor}</td><td>{x.devices}</td>
        <td><button onClick={() => setForm(x)}>{readOnly ? 'Открыть' : 'Изменить'}</button>{' '}
          {!readOnly && <button className="danger" onClick={() => confirm(`Удалить «${x.name}»? Программа будет снята со всех устройств.`) && act(api(`/software/${x.id}`, 'DELETE'))}>Удалить</button>}</td>
      </tr>)}</tbody>
    </table>
    {!rows.length && <p className="muted">Программы не найдены.</p>}
    <h3>Категории</h3>
    {!readOnly && <div className="toolbar">
      <input placeholder="Новая категория" value={name} onChange={e => setName(e.target.value)} />
      <button disabled={!name.trim()} onClick={() => act(api('/categories', 'POST', { name }).then(() => setName('')))}>Добавить категорию</button>
    </div>}
    {categories.map(c => <div className="row" key={c.id}><span>{c.name}</span>
      {!readOnly && <>
        <button onClick={() => { const value = prompt('Новое название', c.name)?.trim(); if (value) act(api(`/categories/${c.id}`, 'PUT', { name: value })) }}>Переименовать</button>
        <button className="danger" onClick={() => confirm(`Удалить категорию «${c.name}»?`) && act(api(`/categories/${c.id}`, 'DELETE'))}>Удалить</button>
      </>}
    </div>)}
  </>
}
