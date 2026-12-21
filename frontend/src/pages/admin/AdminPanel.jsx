import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { FaBook, FaMoneyBillWave, FaUserGraduate, FaUsers } from 'react-icons/fa'
import { api } from '../../api'
import { Badge, ErrorBox, Loader, StatTile } from '../../components/ui'
import { fmtMoney, useFetch } from '../../hooks'

const ROLE_TITLES = { student: 'Студент', teacher: 'Викладач', admin: 'Адміністратор' }

function Overview() {
  const { data } = useFetch('/admin/dashboard')
  const { data: finance } = useFetch('/admin/reports/finance')
  if (!data || !finance) return <Loader />
  return (
    <>
      <div className="stats-row">
        <StatTile icon={<FaUsers />} label="Користувачів" value={data.users} />
        <StatTile icon={<FaBook />} label="Курсів" value={data.courses} />
        <StatTile icon={<FaUserGraduate />} label="Записів на курси" value={data.enrollments} />
        <StatTile icon={<FaMoneyBillWave />} label="Загальний дохід" value={fmtMoney(data.revenue)} />
      </div>
      <div className="card">
        <h2>Дохід по місяцях, {new Date().getFullYear()}</h2>
        <ReportChart report={finance} />
      </div>
    </>
  )
}

function Users() {
  const { data, reload } = useFetch('/admin/users')
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'teacher' })
  const [error, setError] = useState(null)
  const update = (id, patch) => api.patch(`/admin/users/${id}`, patch).then(reload).catch((e) => setError(e.message))
  const create = (e) => { e.preventDefault(); api.post('/admin/users', form).then(() => { setForm({ ...form, full_name: '', email: '', password: '' }); reload() }).catch((err) => setError(err.message)) }
  if (!data) return <Loader />
  return (
    <>
      <form className="card form-row" onSubmit={create}>
        <input required placeholder="ПІБ" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <input required type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input required type="password" minLength={6} placeholder="Пароль" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>{Object.entries(ROLE_TITLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <button className="btn btn-primary">Додати користувача</button>
      </form>
      <ErrorBox>{error}</ErrorBox>
      <div className="card">
        <table className="table">
          <thead><tr><th>#</th><th>ПІБ</th><th>Email</th><th>Роль</th><th>Статус</th><th>Зареєстрований</th><th /></tr></thead>
          <tbody>
            {data.map((u) => (
              <tr key={u.id}>
                <td>{u.id}</td><td>{u.full_name}</td><td className="muted">{u.email}</td>
                <td><select value={u.role} onChange={(e) => update(u.id, { role: e.target.value })}>{Object.entries(ROLE_TITLES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></td>
                <td>{u.is_active ? <Badge tone="success">Активний</Badge> : <Badge tone="danger">Заблокований</Badge>}</td>
                <td className="muted">{new Date(u.created_at).toLocaleDateString('uk-UA')}</td>
                <td><button className="btn btn-ghost btn-sm" onClick={() => update(u.id, { is_active: !u.is_active })}>{u.is_active ? 'Заблокувати' : 'Розблокувати'}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function Courses() {
  const { data, reload } = useFetch('/admin/courses')
  const [error, setError] = useState(null)
  if (!data) return <Loader />
  const setStatus = (id, status) => api.post(`/admin/courses/${id}/status`, { status }).then(reload).catch((e) => setError(e.message))
  return (
    <div className="card">
      <ErrorBox>{error}</ErrorBox>
      <table className="table">
        <thead><tr><th>Курс</th><th>Категорія</th><th>Викладач</th><th>Ціна</th><th>Студентів</th><th>Рейтинг</th><th>Статус</th></tr></thead>
        <tbody>
          {data.map((c) => (
            <tr key={c.id}>
              <td><Link to={`/courses/${c.id}`}>{c.title}</Link></td><td>{c.category.name}</td><td>{c.teacher.full_name}</td>
              <td>{fmtMoney(c.price)}</td><td>{c.students}</td><td>{c.rating ?? '—'}</td>
              <td><select value={c.status} onChange={(e) => setStatus(c.id, e.target.value)}>
                <option value="published">Опубліковано</option><option value="draft">Чернетка</option><option value="archived">Архів</option></select></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Categories() {
  const { data, reload } = useFetch('/categories')
  const [form, setForm] = useState({ name: '', slug: '', description: '' })
  const [error, setError] = useState(null)
  if (!data) return <Loader />
  return (
    <>
      <form className="card form-row" onSubmit={(e) => { e.preventDefault(); api.post('/admin/categories', form).then(() => { setForm({ name: '', slug: '', description: '' }); reload() }).catch((err) => setError(err.message)) }}>
        <input required placeholder="Назва" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <input required placeholder="slug (латиницею)" value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} />
        <input className="grow" placeholder="Опис" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <button className="btn btn-primary">Додати категорію</button>
      </form>
      <ErrorBox>{error}</ErrorBox>
      <div className="card">
        <table className="table">
          <thead><tr><th>Назва</th><th>Slug</th><th>Опис</th><th>Курсів</th><th /></tr></thead>
          <tbody>{data.map((c) => (
            <tr key={c.id}><td><b>{c.name}</b></td><td className="muted">{c.slug}</td><td>{c.description}</td><td>{c.courses}</td>
              <td><button className="btn btn-ghost btn-sm" onClick={() => api.del(`/admin/categories/${c.id}`).then(reload).catch((e) => setError(e.message))}>Видалити</button></td></tr>
          ))}</tbody>
        </table>
      </div>
    </>
  )
}

function Promo() {
  const { data, reload } = useFetch('/admin/promo-codes')
  const [form, setForm] = useState({ code: '', discount_percent: 10, max_uses: '' })
  const [error, setError] = useState(null)
  if (!data) return <Loader />
  const create = (e) => {
    e.preventDefault()
    api.post('/admin/promo-codes', { ...form, discount_percent: Number(form.discount_percent), max_uses: form.max_uses ? Number(form.max_uses) : null })
      .then(() => { setForm({ code: '', discount_percent: 10, max_uses: '' }); reload() }).catch((err) => setError(err.message))
  }
  return (
    <>
      <form className="card form-row" onSubmit={create}>
        <input required placeholder="Код" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} />
        <input type="number" min={1} max={100} placeholder="Знижка, %" value={form.discount_percent} onChange={(e) => setForm({ ...form, discount_percent: e.target.value })} />
        <input type="number" min={1} placeholder="Ліміт використань" value={form.max_uses} onChange={(e) => setForm({ ...form, max_uses: e.target.value })} />
        <button className="btn btn-primary">Створити промокод</button>
      </form>
      <ErrorBox>{error}</ErrorBox>
      <div className="card">
        <table className="table">
          <thead><tr><th>Код</th><th>Знижка</th><th>Використано</th><th>Діє до</th><th>Статус</th><th /></tr></thead>
          <tbody>{data.map((p) => (
            <tr key={p.id}><td><b>{p.code}</b></td><td>{p.discount_percent}%</td><td>{p.used_count}{p.max_uses ? ` / ${p.max_uses}` : ''}</td>
              <td>{p.valid_until ? new Date(p.valid_until).toLocaleDateString('uk-UA') : 'безстроково'}</td>
              <td>{p.is_active ? <Badge tone="success">Активний</Badge> : <Badge tone="neutral">Вимкнений</Badge>}</td>
              <td><button className="btn btn-ghost btn-sm" onClick={() => api.patch(`/admin/promo-codes/${p.id}`).then(reload)}>{p.is_active ? 'Вимкнути' : 'Увімкнути'}</button></td></tr>
          ))}</tbody>
        </table>
      </div>
    </>
  )
}

function ReportChart({ report }) {
  const c = report.chart
  if (!c) return null
  const data = c.data.map((r) => ({ ...r, [c.x]: String(r[c.x]).length > 20 ? `${String(r[c.x]).slice(0, 20)}…` : r[c.x] }))
  return (
    <div style={{ height: 280 }} key={report.key}>
      <ResponsiveContainer>
        {c.type === 'line' ? (
          <LineChart data={data}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey={c.x} /><YAxis /><Tooltip />
            <Line type="monotone" isAnimationActive={false} dataKey={c.y} stroke="#4f46e5" strokeWidth={3} dot={{ r: 4 }} /></LineChart>
        ) : (
          <BarChart data={data}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey={c.x} tick={{ fontSize: 12 }} /><YAxis /><Tooltip />
            <Bar isAnimationActive={false} dataKey={c.y} fill="#4f46e5" radius={[4, 4, 0, 0]} /></BarChart>
        )}
      </ResponsiveContainer>
    </div>
  )
}

function Reports() {
  const [key, setKey] = useState('popularity')
  const [year, setYear] = useState(new Date().getFullYear())
  const { data: report, loading } = useFetch(`/admin/reports/${key}${key === 'finance' ? `?year=${year}` : ''}`)
  return (
    <>
      <div className="tabs-sub">
        {[['popularity', 'Популярність курсів'], ['teachers', 'Рейтинг викладачів'], ['finance', 'Фінансові показники']].map(([k, t]) => (
          <button key={k} className={key === k ? 'active' : ''} onClick={() => setKey(k)}>{t}</button>
        ))}
        {key === 'finance' && <select value={year} onChange={(e) => setYear(e.target.value)}>{[2025, 2026].map((y) => <option key={y}>{y}</option>)}</select>}
      </div>
      {loading || !report ? <Loader /> : (
        <div className="card">
          <div className="section-head"><h2>{report.title}</h2><span className="muted small">сформовано {new Date(report.generated_at).toLocaleString('uk-UA')}</span></div>
          <div className="summary">{Object.entries(report.summary).map(([k, v]) => <div key={k}><span>{k}</span><b>{typeof v === 'number' ? v.toLocaleString('uk-UA') : v}</b></div>)}</div>
          <ReportChart report={report} />
          <table className="table">
            <thead><tr>{report.columns.map((c) => <th key={c.key}>{c.label}</th>)}</tr></thead>
            <tbody>{report.rows.map((r, i) => <tr key={i}>{report.columns.map((c) => <td key={c.key}>{r[c.key] ?? '—'}</td>)}</tr>)}</tbody>
          </table>
        </div>
      )}
    </>
  )
}

const TABS = { overview: ['Огляд', Overview], reports: ['Звіти', Reports], users: ['Користувачі', Users], courses: ['Курси', Courses], categories: ['Категорії', Categories], promo: ['Промокоди', Promo] }

export default function AdminPanel() {
  const [tab, setTab] = useState('overview')
  const Component = TABS[tab][1]
  return (
    <div className="container page">
      <h1>Адмін-панель</h1>
      <div className="tabs">{Object.entries(TABS).map(([k, [t]]) => <button key={k} className={tab === k ? 'active' : ''} onClick={() => setTab(k)}>{t}</button>)}</div>
      <Component />
    </div>
  )
}
