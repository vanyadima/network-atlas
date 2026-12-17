import { useState } from 'react'
import { api } from './api'

export default function SettingsView({ onError }: { onError: (e: unknown) => void }) {
  const [old, setOld] = useState(''), [next, setNext] = useState(''), [done, setDone] = useState(false)
  return <div className="editor">
    <h3>Смена пароля</h3>
    <label>Текущий пароль<input type="password" value={old} onChange={e => setOld(e.target.value)} /></label>
    <label>Новый пароль (от 8 символов)<input type="password" autoComplete="new-password" value={next} onChange={e => setNext(e.target.value)} /></label>
    <button className="primary" disabled={!old || next.length < 8} onClick={() => api<{ token: string }>('/password', 'POST', { old, new: next })
      .then(r => { sessionStorage.setItem('token', r.token); setOld(''); setNext(''); setDone(true) }).catch(onError)}>Сменить пароль</button>
    {done && <p role="status">Пароль изменён.</p>}
  </div>
}
