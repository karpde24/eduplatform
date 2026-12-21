import { Link } from 'react-router-dom'
import { FaAward, FaBookOpen, FaCheckDouble, FaClipboardList } from 'react-icons/fa'
import { useAuth } from '../auth'
import CourseCard from '../components/CourseCard'
import { Badge, Empty, Loader, ProgressBar, StatTile } from '../components/ui'
import { fmtDate, fmtMoney, useFetch } from '../hooks'

const STATUS_TONE = { active: 'info', completed: 'success', cancelled: 'neutral' }

export default function Dashboard() {
  const { user } = useAuth()
  const { data: enrollments, loading } = useFetch('/me/enrollments')
  const { data: certificates } = useFetch('/me/certificates')
  const { data: attempts } = useFetch('/me/attempts')
  const { data: recommended } = useFetch('/me/recommendations')
  if (loading) return <Loader />
  const active = enrollments.filter((e) => e.status === 'active')
  const avg = attempts?.length ? Math.round(attempts.reduce((s, a) => s + a.percent, 0) / attempts.length) : 0

  return (
    <div className="container page">
      <h1>Вітаємо, {user.full_name.split(' ')[0]}!</h1>
      <div className="stats-row">
        <StatTile icon={<FaBookOpen />} label="Курсів у навчанні" value={active.length} />
        <StatTile icon={<FaCheckDouble />} label="Завершено курсів" value={enrollments.filter((e) => e.status === 'completed').length} />
        <StatTile icon={<FaAward />} label="Сертифікатів" value={certificates?.length ?? 0} />
        <StatTile icon={<FaClipboardList />} label="Середній бал тестів" value={`${avg}%`} />
      </div>

      <div className="dash-grid">
        <section className="card">
          <h2>Мої курси</h2>
          {enrollments.length === 0 && <Empty>Ви ще не записані на жоден курс. <Link to="/catalog">Перейти до каталогу</Link></Empty>}
          {enrollments.map((e) => (
            <div key={e.id} className="enrollment-row">
              <div className="enrollment-info">
                <Link to={`/learn/${e.course.id}`}><b>{e.course.title}</b></Link>
                <div className="muted small">{e.course.teacher} · записано {fmtDate(e.enrolled_at)} · {fmtMoney(e.price_paid)}</div>
                <div className="enrollment-progress"><ProgressBar value={e.progress} small /> <span className="small">{e.lessons_done}/{e.lesson_count} уроків · {e.progress}%</span></div>
              </div>
              <div className="enrollment-actions">
                <Badge tone={STATUS_TONE[e.status]}>{e.status_title}</Badge>
                {e.certificate
                  ? <Link className="btn btn-ghost btn-sm" to={`/certificates/${e.certificate}`}>Сертифікат</Link>
                  : <Link className="btn btn-primary btn-sm" to={`/learn/${e.course.id}`}>Продовжити</Link>}
              </div>
            </div>
          ))}
        </section>
        <section className="card">
          <h2>Історія тестів</h2>
          <table className="table">
            <thead><tr><th>Тест</th><th>Бал</th><th>Статус</th></tr></thead>
            <tbody>
              {attempts?.slice(0, 8).map((a) => (
                <tr key={a.id}>
                  <td><div>{a.lesson_title}</div><div className="muted small">{a.course_title}</div></td>
                  <td>{a.percent}%</td>
                  <td>{a.status === 'pending_review' ? <Badge tone="warn">Перевіряється</Badge> : a.passed ? <Badge tone="success">Складено</Badge> : <Badge tone="danger">Не складено</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>

      <div className="section-head"><h2>Рекомендовані курси</h2></div>
      <div className="grid grid-4">{recommended?.map((c) => <CourseCard key={c.id} course={c} reason={c.reason} />)}</div>
    </div>
  )
}
