import { useState } from 'react'
import { api } from '../../api'
import { Badge, Empty, ErrorBox, Loader } from '../../components/ui'
import { useFetch } from '../../hooks'

function AttemptCard({ attempt, onDone }) {
  const [points, setPoints] = useState(Object.fromEntries(attempt.questions.map((q) => [q.id, q.points])))
  const [comment, setComment] = useState('')
  const [error, setError] = useState(null)
  const submit = () => api.post(`/teacher/attempts/${attempt.id}/review`, { points, comment }).then(onDone).catch((e) => setError(e.message))
  return (
    <div className="card attempt">
      <div className="section-head">
        <div><b>{attempt.student}</b> · {attempt.lesson_title}<div className="muted small">{attempt.course_title} · {new Date(attempt.created_at).toLocaleString('uk-UA')}</div></div>
        <Badge tone="warn">Очікує перевірки</Badge>
      </div>
      <table className="table">
        <thead><tr><th>Питання</th><th>Відповідь студента</th><th>Еталон</th><th>Бали</th></tr></thead>
        <tbody>
          {attempt.questions.map((q) => (
            <tr key={q.id} className={q.needs_review ? 'highlight' : ''}>
              <td>{q.text}</td><td><b>{q.answer || '—'}</b></td><td className="muted">{q.expected}</td>
              <td>
                {q.needs_review
                  ? <input type="number" min={0} max={q.max_points} step={0.5} style={{ width: 70 }} value={points[q.id]} onChange={(e) => setPoints({ ...points, [q.id]: Number(e.target.value) })} />
                  : <span>{q.points}</span>} / {q.max_points}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="form-row">
        <input className="grow" placeholder="Коментар для студента" value={comment} onChange={(e) => setComment(e.target.value)} />
        <button className="btn btn-primary" onClick={submit}>Зарахувати оцінку</button>
      </div>
      <ErrorBox>{error}</ErrorBox>
    </div>
  )
}

export default function Reviews() {
  const { data, loading, reload } = useFetch('/teacher/attempts/pending')
  if (loading) return <Loader />
  return (
    <div className="container page narrow">
      <h1>Перевірка тестів</h1>
      <p className="muted">Відкриті відповіді, що не збіглися з еталоном дослівно, потрапляють сюди. Після оцінювання студент отримує сповіщення.</p>
      {data.length === 0 && <Empty>Усі тести перевірено 🎉</Empty>}
      {data.map((a) => <AttemptCard key={a.id} attempt={a} onDone={reload} />)}
    </div>
  )
}
