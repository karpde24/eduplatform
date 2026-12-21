import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { FaClipboardCheck, FaMoneyBillWave, FaPlus, FaStar, FaUsers } from 'react-icons/fa'
import { Badge, Loader, StatTile } from '../../components/ui'
import { fmtMoney, useFetch } from '../../hooks'

const STATUS = { published: ['Опубліковано', 'success'], draft: ['Чернетка', 'warn'], archived: ['Архів', 'neutral'] }

export default function TeacherDashboard() {
  const { data: stats, loading } = useFetch('/teacher/stats')
  const { data: recent } = useFetch('/teacher/attempts/recent')
  if (loading) return <Loader />
  const total = (k) => stats.reduce((s, c) => s + (c[k] || 0), 0)
  const rated = stats.filter((c) => c.rating)
  const chart = stats.filter((c) => c.status === 'published').map((c) => ({
    name: c.title.length > 22 ? `${c.title.slice(0, 22)}…` : c.title,
    'Середній бал, %': c.avg_score ?? 0, '% завершення': c.completion_rate,
  }))

  return (
    <div className="container page">
      <div className="section-head">
        <h1>Кабінет викладача</h1>
        <div className="row-gap">
          <Link className="btn btn-ghost" to="/teacher/reviews"><FaClipboardCheck /> Перевірка тестів {total('pending') > 0 && <span className="pill-count">{total('pending')}</span>}</Link>
          <Link className="btn btn-primary" to="/teacher/courses/new"><FaPlus /> Новий курс</Link>
        </div>
      </div>
      <div className="stats-row">
        <StatTile icon={<FaUsers />} label="Студентів на курсах" value={total('students')} />
        <StatTile icon={<FaClipboardCheck />} label="Спроб тестів" value={total('attempts')} />
        <StatTile icon={<FaStar />} label="Середній рейтинг" value={rated.length ? (rated.reduce((s, c) => s + c.rating, 0) / rated.length).toFixed(2) : '—'} />
        <StatTile icon={<FaMoneyBillWave />} label="Дохід від курсів" value={fmtMoney(total('revenue'))} />
      </div>
      <section className="card">
        <h2>Статистика успішності студентів</h2>
        <div style={{ height: 260 }}>
          <ResponsiveContainer>
            <BarChart data={chart}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} /><YAxis domain={[0, 100]} />
              <Tooltip /><Legend />
              <Bar dataKey="Середній бал, %" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              <Bar dataKey="% завершення" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
      <section className="card">
        <h2>Мої курси</h2>
        <table className="table">
          <thead><tr><th>Курс</th><th>Статус</th><th>Студентів</th><th>Завершили</th><th>Сер. бал</th><th>Здали тести</th><th>Рейтинг</th><th>Дохід</th><th /></tr></thead>
          <tbody>
            {stats.map((c) => (
              <tr key={c.course_id}>
                <td><Link to={`/courses/${c.course_id}`}>{c.title}</Link></td>
                <td><Badge tone={STATUS[c.status][1]}>{STATUS[c.status][0]}</Badge></td>
                <td>{c.students}</td><td>{c.completed} ({c.completion_rate}%)</td>
                <td>{c.avg_score ?? '—'}{c.avg_score != null && '%'}</td>
                <td>{c.pass_rate ?? '—'}{c.pass_rate != null && '%'}</td>
                <td>{c.rating ?? '—'}</td><td>{fmtMoney(c.revenue)}</td>
                <td><Link className="btn btn-ghost btn-sm" to={`/teacher/courses/${c.course_id}`}>Редагувати</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="card">
        <h2>Останні спроби тестів</h2>
        <table className="table">
          <thead><tr><th>Студент</th><th>Тест</th><th>Курс</th><th>Результат</th><th>Дата</th></tr></thead>
          <tbody>
            {recent?.slice(0, 8).map((a) => (
              <tr key={a.id}>
                <td>{a.student}</td><td>{a.lesson_title}</td><td className="muted">{a.course_title}</td>
                <td>{a.status === 'pending_review' ? <Badge tone="warn">На перевірці</Badge> : <Badge tone={a.passed ? 'success' : 'danger'}>{a.percent}%</Badge>}</td>
                <td className="muted">{new Date(a.created_at).toLocaleDateString('uk-UA')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
