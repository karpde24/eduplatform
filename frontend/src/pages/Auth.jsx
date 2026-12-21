import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { ErrorBox } from '../components/ui'

const HOME = { student: '/dashboard', teacher: '/teacher', admin: '/admin' }

export function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState(null)
  const submit = (e) => {
    e.preventDefault()
    login(form.email, form.password).then((u) => navigate(HOME[u.role])).catch((err) => setError(err.message))
  }
  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={submit}>
        <h1>Вхід</h1>
        <label>Email<input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        <label>Пароль<input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
        <ErrorBox>{error}</ErrorBox>
        <button className="btn btn-primary btn-block">Увійти</button>
        <p className="muted small">Немає облікового запису? <Link to="/register">Зареєструватися</Link></p>
        <div className="demo-accounts">
          <b>Демо-доступи:</b>
          {[['student@edu.ua', 'student123', 'Студент'], ['koval@edu.ua', 'teacher123', 'Викладач'], ['admin@edu.ua', 'admin123', 'Адміністратор']].map(([e, p, r]) => (
            <button type="button" key={e} className="link-btn" onClick={() => setForm({ email: e, password: p })}>{r}: {e}</button>
          ))}
        </div>
      </form>
    </div>
  )
}

export function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'student' })
  const [error, setError] = useState(null)
  const submit = (e) => {
    e.preventDefault()
    register(form).then((u) => navigate(HOME[u.role])).catch((err) => setError(err.message))
  }
  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={submit}>
        <h1>Реєстрація</h1>
        <div className="role-switch">
          {[['student', 'Я студент'], ['teacher', 'Я викладач']].map(([r, t]) => (
            <button type="button" key={r} className={form.role === r ? 'active' : ''} onClick={() => setForm({ ...form, role: r })}>{t}</button>
          ))}
        </div>
        <label>Ім'я та прізвище<input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></label>
        <label>Email<input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        <label>Пароль (мін. 6 символів)<input type="password" minLength={6} required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
        <ErrorBox>{error}</ErrorBox>
        <button className="btn btn-primary btn-block">Створити обліковий запис</button>
        <p className="muted small">Вже маєте акаунт? <Link to="/login">Увійти</Link></p>
      </form>
    </div>
  )
}
