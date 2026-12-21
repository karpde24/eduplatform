import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { FaPlus, FaTrash } from 'react-icons/fa'
import { api } from '../../api'
import { Badge, ErrorBox, KIND_TITLES, KindIcon, Loader } from '../../components/ui'
import { LEVELS, useFetch } from '../../hooks'

function InfoForm({ initial, categories, onSave, saveLabel }) {
  const [f, setF] = useState(initial)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  return (
    <form className="form-grid" onSubmit={(e) => { e.preventDefault(); onSave({ ...f, price: Number(f.price), category_id: Number(f.category_id) }) }}>
      <label className="span-2">Назва курсу<input required minLength={3} value={f.title} onChange={set('title')} /></label>
      <label className="span-2">Короткий опис<input value={f.short_description} onChange={set('short_description')} /></label>
      <label className="span-2">Повний опис<textarea rows={4} value={f.description} onChange={set('description')} /></label>
      <label>Категорія<select required value={f.category_id} onChange={set('category_id')}>
        <option value="">—</option>{categories?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
      <label>Рівень<select value={f.level} onChange={set('level')}>{Object.entries(LEVELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
      <label>Ціна, грн (0 — безкоштовно)<input type="number" min={0} value={f.price} onChange={set('price')} /></label>
      <div className="form-actions"><button className="btn btn-primary">{saveLabel}</button></div>
    </form>
  )
}

const EMPTY_Q = { text: '', qtype: 'single', points: 1, correct_text: '', options: [{ text: '', is_correct: true }, { text: '', is_correct: false }] }

function QuestionForm({ lessonId, onSaved }) {
  const [q, setQ] = useState(EMPTY_Q)
  const [error, setError] = useState(null)
  const setOpt = (i, patch) => setQ({ ...q, options: q.options.map((o, j) => (j === i ? { ...o, ...patch } : q.qtype === 'single' && patch.is_correct ? { ...o, is_correct: false } : o)) })
  const save = () => api.post(`/teacher/lessons/${lessonId}/questions`, { ...q, points: Number(q.points), options: q.qtype === 'text' ? [] : q.options })
    .then((d) => { setQ(EMPTY_Q); setError(null); onSaved(d) }).catch((e) => setError(e.message))
  return (
    <div className="subform">
      <div className="form-row">
        <input className="grow" placeholder="Текст питання" value={q.text} onChange={(e) => setQ({ ...q, text: e.target.value })} />
        <select value={q.qtype} onChange={(e) => setQ({ ...q, qtype: e.target.value })}>
          <option value="single">Одна відповідь</option><option value="multiple">Кілька відповідей</option><option value="text">Відкрита відповідь</option>
        </select>
        <input type="number" min={1} style={{ width: 70 }} value={q.points} onChange={(e) => setQ({ ...q, points: e.target.value })} title="Бали" />
      </div>
      {q.qtype === 'text' ? (
        <input placeholder="Еталонна відповідь (точний збіг зараховується автоматично)" value={q.correct_text} onChange={(e) => setQ({ ...q, correct_text: e.target.value })} />
      ) : (
        <>
          {q.options.map((o, i) => (
            <div key={i} className="form-row">
              <input type={q.qtype === 'single' ? 'radio' : 'checkbox'} checked={o.is_correct} onChange={(e) => setOpt(i, { is_correct: e.target.checked })} title="Правильна" />
              <input className="grow" placeholder={`Варіант ${i + 1}`} value={o.text} onChange={(e) => setOpt(i, { text: e.target.value })} />
            </div>
          ))}
          <button type="button" className="link-btn" onClick={() => setQ({ ...q, options: [...q.options, { text: '', is_correct: false }] })}>+ варіант</button>
        </>
      )}
      <ErrorBox>{error}</ErrorBox>
      <button type="button" className="btn btn-ghost btn-sm" onClick={save}>Додати питання</button>
    </div>
  )
}

function LessonForm({ moduleId, onSaved }) {
  const [l, setL] = useState({ kind: 'video', title: '', video_url: '', content: '', is_preview: false })
  const [error, setError] = useState(null)
  const save = () => api.post(`/teacher/modules/${moduleId}/lessons`, l)
    .then((d) => { setL({ ...l, title: '', video_url: '', content: '' }); setError(null); onSaved(d) }).catch((e) => setError(e.message))
  return (
    <div className="subform">
      <div className="form-row">
        <select value={l.kind} onChange={(e) => setL({ ...l, kind: e.target.value })}>
          <option value="video">Відеолекція</option><option value="text">Текстовий матеріал</option><option value="quiz">Тест</option>
        </select>
        <input className="grow" placeholder="Назва уроку" value={l.title} onChange={(e) => setL({ ...l, title: e.target.value })} />
        <label className="radio"><input type="checkbox" checked={l.is_preview} onChange={(e) => setL({ ...l, is_preview: e.target.checked })} /> превʼю</label>
      </div>
      {l.kind === 'video' && <input placeholder="Посилання на відео (mp4)" value={l.video_url} onChange={(e) => setL({ ...l, video_url: e.target.value })} />}
      <textarea rows={3} placeholder={l.kind === 'quiz' ? 'Інструкція до тесту' : 'Матеріал (підтримується Markdown)'} value={l.content} onChange={(e) => setL({ ...l, content: e.target.value })} />
      <ErrorBox>{error}</ErrorBox>
      <button type="button" className="btn btn-ghost btn-sm" onClick={save}><FaPlus /> Додати урок</button>
    </div>
  )
}

export default function CourseEditor() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data: categories } = useFetch('/categories')
  const { data: course, setData, loading, error: loadError } = useFetch(id ? `/teacher/courses/${id}` : null)
  const [moduleTitle, setModuleTitle] = useState('')
  const [openLesson, setOpenLesson] = useState(null)
  const [error, setError] = useState(null)
  const run = (p) => p.then((d) => { if (d) setData(d); setError(null) }).catch((e) => setError(e.message))

  if (!id) {
    return (
      <div className="container page narrow">
        <h1>Новий курс</h1>
        <div className="card">
          <InfoForm categories={categories} saveLabel="Створити курс"
            initial={{ title: '', short_description: '', description: '', category_id: '', level: 'beginner', price: 0 }}
            onSave={(f) => api.post('/teacher/courses', f).then((c) => navigate(`/teacher/courses/${c.id}`)).catch((e) => setError(e.message))} />
          <ErrorBox>{error}</ErrorBox>
        </div>
      </div>
    )
  }
  if (loading && !course) return <Loader />
  if (loadError) return <div className="container page"><ErrorBox>{loadError}</ErrorBox></div>

  return (
    <div className="container page narrow">
      <div className="section-head">
        <h1>Редагування курсу</h1>
        <div className="row-gap">
          <Badge tone={course.status === 'published' ? 'success' : 'warn'}>{course.status === 'published' ? 'Опубліковано' : 'Чернетка'}</Badge>
          {course.status === 'published'
            ? <button className="btn btn-ghost" onClick={() => run(api.post(`/teacher/courses/${id}/status`, { status: 'draft' }))}>Зняти з публікації</button>
            : <button className="btn btn-primary" onClick={() => run(api.post(`/teacher/courses/${id}/status`, { status: 'published' }))}>Опублікувати</button>}
        </div>
      </div>
      <ErrorBox>{error}</ErrorBox>
      <section className="card">
        <h2>Основна інформація</h2>
        <InfoForm key={course.id} categories={categories} initial={course} saveLabel="Зберегти" onSave={(f) => run(api.patch(`/teacher/courses/${id}`, f))} />
      </section>
      <section className="card">
        <h2>Модулі та уроки</h2>
        {course.modules.map((m, i) => (
          <div key={m.id} className="editor-module">
            <div className="editor-module-head">
              <b>Модуль {i + 1}. {m.title}</b>
              <button className="icon-btn danger" title="Видалити модуль" onClick={() => run(api.del(`/teacher/modules/${m.id}`).then(() => api.get(`/teacher/courses/${id}`)))}><FaTrash /></button>
            </div>
            {m.lessons.map((l) => (
              <div key={l.id} className="editor-lesson">
                <div className="editor-lesson-head" onClick={() => setOpenLesson(openLesson === l.id ? null : l.id)}>
                  <KindIcon kind={l.kind} /> <span className="grow">{l.title}</span>
                  <span className="muted small">{KIND_TITLES[l.kind]}{l.kind === 'quiz' && ` · ${l.questions.length} питань`}{l.is_preview && ' · превʼю'}</span>
                  <button className="icon-btn danger" onClick={(e) => { e.stopPropagation(); run(api.del(`/teacher/lessons/${l.id}`).then(() => api.get(`/teacher/courses/${id}`))) }}><FaTrash /></button>
                </div>
                {openLesson === l.id && l.kind === 'quiz' && (
                  <div className="editor-quiz">
                    {l.questions.map((q, qi) => (
                      <div key={q.id} className="small">{qi + 1}. {q.text} <span className="muted">({q.points} б.) — {q.qtype === 'text' ? q.correct_text : q.options.filter((o) => o.is_correct).map((o) => o.text).join(', ')}</span></div>
                    ))}
                    <QuestionForm lessonId={l.id} onSaved={setData} />
                  </div>
                )}
              </div>
            ))}
            <LessonForm moduleId={m.id} onSaved={setData} />
          </div>
        ))}
        <div className="form-row">
          <input className="grow" placeholder="Назва нового модуля" value={moduleTitle} onChange={(e) => setModuleTitle(e.target.value)} />
          <button className="btn btn-primary" disabled={!moduleTitle} onClick={() => run(api.post(`/teacher/courses/${id}/modules`, { title: moduleTitle }).then((d) => { setModuleTitle(''); return d }))}><FaPlus /> Додати модуль</button>
        </div>
      </section>
    </div>
  )
}
