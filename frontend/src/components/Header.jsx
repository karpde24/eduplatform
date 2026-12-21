import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { FaBell, FaGraduationCap, FaSignOutAlt } from 'react-icons/fa'
import { api } from '../api'
import { useAuth } from '../auth'

function Notifications() {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState({ unread: 0, items: [] })
  const ref = useRef(null)
  const navigate = useNavigate()
  const load = () => api.get('/notifications').then(setData).catch(() => {})
  useEffect(() => { load(); const t = setInterval(load, 30000); return () => clearInterval(t) }, [])
  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false) }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])
  const toggle = () => {
    setOpen(!open)
    if (!open && data.unread) api.post('/notifications/read-all').then(() => setTimeout(load, 4000))
  }
  return (
    <div className="notif" ref={ref}>
      <button className="icon-btn" onClick={toggle} aria-label="Сповіщення">
        <FaBell />{data.unread > 0 && <span className="notif-count">{data.unread}</span>}
      </button>
      {open && (
        <div className="notif-panel">
          <div className="notif-head">Сповіщення</div>
          {data.items.length === 0 && <div className="notif-empty">Сповіщень немає</div>}
          {data.items.slice(0, 8).map((n) => (
            <div key={n.id} className={`notif-item ${n.is_read ? '' : 'unread'}`}
              onClick={() => { if (n.link) { navigate(n.link); setOpen(false) } }}>
              <div className="notif-title">{n.title}</div>
              <div className="notif-msg">{n.message}</div>
              <div className="notif-date">{new Date(n.created_at).toLocaleString('uk-UA', { dateStyle: 'short', timeStyle: 'short' })}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Header() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  return (
    <header className="header">
      <div className="container header-inner">
        <Link to="/" className="logo"><FaGraduationCap /> EduPlatform</Link>
        <nav className="nav">
          <NavLink to="/catalog">Каталог</NavLink>
          {user?.role === 'student' && <NavLink to="/dashboard">Моє навчання</NavLink>}
          {(user?.role === 'teacher' || user?.role === 'admin') && <NavLink to="/teacher">Кабінет викладача</NavLink>}
          {user?.role === 'admin' && <NavLink to="/admin">Адмін-панель</NavLink>}
        </nav>
        <div className="header-right">
          {user ? (
            <>
              <Notifications />
              <div className="user-chip">
                <span className="avatar">{user.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}</span>
                <span className="user-name">{user.full_name}</span>
              </div>
              <button className="icon-btn" title="Вийти" onClick={() => { logout(); navigate('/') }}><FaSignOutAlt /></button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost">Увійти</Link>
              <Link to="/register" className="btn btn-primary">Реєстрація</Link>
            </>
          )}
        </div>
      </div>
    </header>
  )
}
