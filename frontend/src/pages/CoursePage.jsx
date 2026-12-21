import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { FaChevronDown, FaChevronRight, FaClock, FaLayerGroup, FaLockOpen, FaUsers } from 'react-icons/fa'
import { api } from '../api'
import { useAuth } from '../auth'
import { CourseCover } from '../components/CourseCard'
import { ErrorBox, KindIcon, Loader, Stars } from '../components/ui'
import { fmtDate, fmtDuration, fmtMoney, useFetch } from '../hooks'

function Program({ program }) {
  const [open, setOpen] = useState({ 0: true })
  return (
    <div className="program">
      {program.children.map((m, i) => (
        <div key={m.id} className="program-module">
          <button className="program-head" onClick={() => setOpen({ ...open, [i]: !open[i] })}>
            {open[i] ? <FaChevronDown /> : <FaChevronRight />}
            <b>Модуль {i + 1}. {m.title}</b>
            <span className="muted">{m.lesson_count} уроки · {fmtDuration(m.duration_min)}</span>
          </button>
          {open[i] && m.children.map((l) => (
            <div key={l.id} className="program-lesson">
              <KindIcon kind={l.kind} /> {l.title}
              {l.is_preview && <span className="preview-tag"><FaLockOpen /> Попередній перегляд</span>}
              <span className="muted">{fmtDuration(l.duration_min)}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

function EnrollBox({ course, reload }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [promo, setPromo] = useState('')
  const [quote, setQuote] = useState(course.quote)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const enrolled = course.enrollment && course.enrollment.status !== 'cancelled'

  const applyPromo = () => api.get(`/courses/${course.id}/quote?promo_code=${encodeURIComponent(promo)}`)
    .then((q) => { setQuote(q); setError(null) }).catch((e) => setError(e.message))
  const enroll = async () => {
    if (!user) { navigate('/login'); return }
    setBusy(true)
    try {
      await api.post(`/courses/${course.id}/enroll`, { promo_code: quote.promo_code })
      navigate(`/learn/${course.id}`)
    } catch (e) { setError(e.message); reload() } finally { setBusy(false) }
  }
  const firstPreview = course.program.children.flatMap((m) => m.children).find((l) => l.is_preview)

  return (
    <div className="card enroll-box">
      <CourseCover slug={course.category.slug} small />
      <div className="enroll-price">
        {quote.final !== quote.original && <s className="muted">{fmtMoney(quote.original)}</s>}
        <span className={quote.final === 0 ? 'price-free' : 'price'}>{fmtMoney(quote.final)}</span>
      </div>
      {quote.discount > 0 && <div className="discount-note">{quote.description}</div>}
      {enrolled ? (
        <Link to={`/learn/${course.id}`} className="btn btn-primary btn-block">Продовжити навчання</Link>
      ) : (
        <>
          {course.price > 0 && user?.role !== 'teacher' && (
            <div className="promo">
              <input placeholder="Промокод" value={promo} onChange={(e) => setPromo(e.target.value)} />
              <button className="btn btn-ghost" onClick={applyPromo} disabled={!promo}>Застосувати</button>
            </div>
          )}
          <button className="btn btn-primary btn-block" onClick={enroll} disabled={busy || user?.role === 'teacher'}>
            {course.price > 0 ? 'Оплатити та записатися' : 'Записатися безкоштовно'}
          </button>
        </>
      )}
      <ErrorBox>{error}</ErrorBox>
      {firstPreview && !enrolled && <p className="muted small">Перший модуль доступний для попереднього перегляду після входу.</p>}
      <ul className="enroll-facts">
        <li><FaLayerGroup /> {course.module_count} модулі, {course.lesson_count} уроків</li>
        <li><FaClock /> {fmtDuration(course.duration_min)} навчального контенту</li>
        <li><FaUsers /> {course.students} студентів</li>
      </ul>
    </div>
  )
}

export default function CoursePage() {
  const { id } = useParams()
  const { data: course, loading, error, reload } = useFetch(`/courses/${id}`)
  if (loading) return <Loader />
  if (error) return <div className="container page"><ErrorBox>{error}</ErrorBox></div>
  return (
    <>
      <section className="course-hero">
        <div className="container">
          <div className="breadcrumbs"><Link to="/catalog">Каталог</Link> / {course.category.name}</div>
          <h1>{course.title}</h1>
          <p className="lead">{course.short_description}</p>
          <div className="course-hero-meta">
            <span><Stars value={course.rating} /> {course.rating ?? 'немає оцінок'} ({course.reviews_count} відгуків)</span>
            <span>Рівень: <b>{course.level_title}</b></span>
            <span>Викладач: <b>{course.teacher.full_name}</b></span>
          </div>
        </div>
      </section>
      <div className="container page course-layout">
        <div>
          <section className="card"><h2>Про курс</h2><p>{course.description}</p></section>
          <section className="card"><h2>Програма курсу</h2><Program program={course.program} /></section>
          <section className="card teacher-card">
            <h2>Викладач</h2>
            <div className="teacher-row">
              <span className="avatar avatar-lg">{course.teacher.full_name.split(' ').map((p) => p[0]).join('')}</span>
              <div><b>{course.teacher.full_name}</b><p className="muted">{course.teacher.bio}</p></div>
            </div>
          </section>
          <section className="card">
            <h2>Відгуки студентів</h2>
            {course.reviews.length === 0 && <p className="muted">Відгуків ще немає.</p>}
            {course.reviews.map((r, i) => (
              <div key={i} className="review">
                <div><b>{r.user}</b> <Stars value={r.rating} /> <span className="muted small">{fmtDate(r.created_at)}</span></div>
                {r.comment && <p>{r.comment}</p>}
              </div>
            ))}
          </section>
        </div>
        <EnrollBox course={course} reload={reload} />
      </div>
    </>
  )
}
