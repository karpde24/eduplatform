import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { FaArrowRight, FaCheckCircle, FaRegCircle, FaTrophy } from 'react-icons/fa'
import { api } from '../api'
import { ErrorBox, KIND_TITLES, KindIcon, Loader, Markdown, ProgressBar, Stars } from '../components/ui'
import { fmtDuration, useFetch } from '../hooks'

function Quiz({ lesson, onDone }) {
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { setAnswers({}); setResult(null) }, [lesson.id])

  const setMulti = (qid, oid, checked) => {
    const cur = new Set(answers[qid] || [])
    if (checked) cur.add(oid); else cur.delete(oid)
    setAnswers({ ...answers, [qid]: [...cur] })
  }
  const submit = async (e) => {
    e.preventDefault()
    try {
      const r = await api.post(`/lessons/${lesson.id}/quiz`, { answers })
      setResult(r); setError(null); onDone(r)
    } catch (err) { setError(err.message) }
  }
  const last = lesson.last_attempt
  return (
    <form onSubmit={submit} className="quiz">
      <p className="muted">{lesson.content} Прохідний бал — 60%.</p>
      {last && !result && (
        <div className={`alert ${last.passed ? 'alert-success' : last.status === 'pending_review' ? 'alert-info' : 'alert-warn'}`}>
          Остання спроба: {last.score}/{last.max_score} ({last.percent}%) —{' '}
          {last.status === 'pending_review' ? 'очікує перевірки викладачем' : last.passed ? 'тест складено' : 'не складено'}
          {last.teacher_comment && <div>Коментар викладача: «{last.teacher_comment}»</div>}
        </div>
      )}
      {lesson.questions.map((q, i) => (
        <div key={q.id} className="question">
          <div className="question-title"><b>{i + 1}. {q.text}</b> <span className="muted small">{q.points} б. · {q.qtype === 'multiple' ? 'кілька відповідей' : q.qtype === 'text' ? 'відкрита відповідь' : 'одна відповідь'}</span></div>
          {q.qtype === 'text' ? (
            <input className="input" placeholder="Ваша відповідь" value={answers[q.id] || ''} onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} />
          ) : q.options.map((o) => (
            <label key={o.id} className="option">
              {q.qtype === 'single'
                ? <input type="radio" name={`q${q.id}`} checked={answers[q.id] === o.id} onChange={() => setAnswers({ ...answers, [q.id]: o.id })} />
                : <input type="checkbox" checked={(answers[q.id] || []).includes(o.id)} onChange={(e) => setMulti(q.id, o.id, e.target.checked)} />}
              {o.text}
            </label>
          ))}
        </div>
      ))}
      <ErrorBox>{error}</ErrorBox>
      {result && (
        <div className={`alert ${result.passed ? 'alert-success' : result.status === 'pending_review' ? 'alert-info' : 'alert-warn'}`}>
          Результат: <b>{result.score}/{result.max_score}</b> ({result.percent}%).{' '}
          {result.status === 'pending_review' ? 'Відкриті відповіді передано викладачу на перевірку.' : result.passed ? 'Тест складено!' : 'Спробуйте ще раз.'}
        </div>
      )}
      <button className="btn btn-primary">Надіслати відповіді</button>
    </form>
  )
}

function ReviewForm({ courseId }) {
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('')
  const [sent, setSent] = useState(false)
  if (sent) return <div className="alert alert-success">Дякуємо за відгук!</div>
  return (
    <div className="card review-form">
      <b>Оцініть курс</b> <Stars value={rating} onChange={setRating} />
      <textarea placeholder="Ваш відгук (необов'язково)" value={comment} onChange={(e) => setComment(e.target.value)} />
      <button className="btn btn-ghost" onClick={() => api.post(`/courses/${courseId}/reviews`, { rating, comment }).then(() => setSent(true))}>Надіслати відгук</button>
    </div>
  )
}

export default function Learn() {
  const { courseId, lessonId } = useParams()
  const navigate = useNavigate()
  const { data: view, error, reload } = useFetch(`/learn/${courseId}`)
  const { data: lesson, loading: lessonLoading, error: lessonError } = useFetch(lessonId ? `/lessons/${lessonId}` : null)
  const [busy, setBusy] = useState(false)

  const flat = view ? view.tree.children.flatMap((m) => m.children) : []
  useEffect(() => {
    if (view && !lessonId && flat.length) {
      const next = flat.find((l) => !l.completed) || flat[0]
      navigate(`/learn/${courseId}/lesson/${next.id}`, { replace: true })
    }
  }, [view, lessonId]) // eslint-disable-line

  if (error) return <div className="container page"><ErrorBox>{error}</ErrorBox></div>
  if (!view) return <Loader />
  const idx = flat.findIndex((l) => String(l.id) === lessonId)
  const current = flat[idx]
  const nextLesson = flat[idx + 1]

  const complete = async () => {
    setBusy(true)
    try { await api.post(`/lessons/${lessonId}/complete`); reload(); if (nextLesson) navigate(`/learn/${courseId}/lesson/${nextLesson.id}`) } finally { setBusy(false) }
  }

  return (
    <div className="learn">
      <aside className="learn-sidebar">
        <Link to={`/courses/${courseId}`} className="learn-course-title">{view.course.title}</Link>
        <div className="learn-progress"><ProgressBar value={view.tree.progress} /><span>{view.tree.progress}% пройдено</span></div>
        {view.tree.children.map((m, i) => (
          <div key={m.id} className="learn-module">
            <div className="learn-module-title">Модуль {i + 1}. {m.title} <span className="muted small">{m.progress}%</span></div>
            {m.children.map((l) => (
              <Link key={l.id} to={`/learn/${courseId}/lesson/${l.id}`} className={`learn-lesson ${String(l.id) === lessonId ? 'active' : ''}`}>
                {l.completed ? <FaCheckCircle className="done" /> : <FaRegCircle className="todo" />}
                <span>{l.title}</span><span className="muted small">{fmtDuration(l.duration_min)}</span>
              </Link>
            ))}
          </div>
        ))}
      </aside>
      <section className="learn-main">
        {view.certificate && (
          <div className="cert-banner">
            <FaTrophy /> <div><b>Курс завершено!</b> Ваш сертифікат № {view.certificate}</div>
            <Link className="btn btn-light" to={`/certificates/${view.certificate}`}>Переглянути сертифікат</Link>
          </div>
        )}
        {lessonLoading && <Loader />}
        <ErrorBox>{lessonError}</ErrorBox>
        {lesson && !lessonLoading && (
          <div className="card lesson">
            <div className="lesson-kind"><KindIcon kind={lesson.kind} /> {KIND_TITLES[lesson.kind]} · {lesson.module_title}</div>
            <h1>{lesson.title}</h1>
            {lesson.kind === 'video' && (
              <>
                <video className="video-player" src={lesson.video_url} controls preload="metadata" />
                <Markdown text={lesson.content} />
              </>
            )}
            {lesson.kind === 'text' && <Markdown text={lesson.content} />}
            {lesson.kind === 'quiz' && <Quiz lesson={lesson} onDone={() => reload()} />}
            <div className="lesson-actions">
              {lesson.kind !== 'quiz' && !current?.completed && (
                <button className="btn btn-primary" onClick={complete} disabled={busy}><FaCheckCircle /> Позначити як пройдений</button>
              )}
              {current?.completed && <span className="done-label"><FaCheckCircle /> Урок пройдено</span>}
              {nextLesson && <Link className="btn btn-ghost" to={`/learn/${courseId}/lesson/${nextLesson.id}`}>Наступний урок <FaArrowRight /></Link>}
            </div>
          </div>
        )}
        {view.enrollment_status && <ReviewForm courseId={courseId} />}
      </section>
    </div>
  )
}
