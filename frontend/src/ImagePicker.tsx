import { useEffect, useState } from 'react'
import { api } from './api'

export type Img = { id: string; name: string }
export const imageUrl = (id: string) => `/api/images/${id}`

export async function uploadImage(file: File) {
  const res = await fetch(`/api/images?name=${encodeURIComponent(file.name)}`, {
    method: 'POST', body: file, headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` } })
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new Error(data?.detail ?? 'Не удалось загрузить файл (не больше 2 МБ)')
  return data.id as string
}

type Props = { value?: string | null; onChange: (id: string | null) => void; onError: (e: unknown) => void }

export default function ImagePicker({ value, onChange, onError }: Props) {
  const [images, setImages] = useState<Img[]>([])
  const load = () => api<Img[]>('/images').then(setImages).catch(onError)
  useEffect(() => { load() }, [])
  return <label>Изображение
    {value && <img className="preview" src={imageUrl(value)} alt="" />}
    <select value={value ?? ''} onChange={e => onChange(e.target.value || null)}>
      <option value="">Стандартный значок</option>
      {images.map(i => <option key={i.id} value={i.id}>{i.name}</option>)}
    </select>
    <input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => {
      const file = e.target.files?.[0]
      if (file) uploadImage(file).then(id => { load(); onChange(id) }).catch(onError)
    }} />
  </label>
}
