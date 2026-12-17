export type Iface = { name: string; ip: string | null; mac: string | null }
export type DeviceType = { id: number; name: string }
export type Device = {
  id?: number; name: string; type_id: number; vendor: string; model: string
  description: string; comment: string; image_id?: string | null; interfaces: Iface[]; created_at?: string; updated_at?: string
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const res = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sessionStorage.getItem('token')}` },
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => { throw new Error('Сервер недоступен') })
  if (res.status === 401 && path !== '/login') { sessionStorage.clear(); location.reload() }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) throw new Error(data?.detail ?? `Ошибка сервера (${res.status})`)
  return data as T
}
