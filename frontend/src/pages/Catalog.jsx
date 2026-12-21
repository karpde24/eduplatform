import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { FaSearch } from 'react-icons/fa'
import CourseCard from '../components/CourseCard'
import { Empty, Loader } from '../components/ui'
import { LEVELS, useFetch } from '../hooks'

export default function Catalog() {
  const [params, setParams] = useSearchParams()
  const [q, setQ] = useState(params.get('q') || '')
  const { data: categories } = useFetch('/categories')
  const { data: teachers } = useFetch('/teachers')
  const query = params.toString()
  const { data: courses, loading } = useFetch(`/courses?${query}`)

  const set = (key, value) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value); else next.delete(key)
    setParams(next)
  }
  useEffect(() => { const t = setTimeout(() => set('q', q.trim()), 350); return () => clearTimeout(t) }, [q]) // eslint-disable-line

  return (
    <div className="container page catalog">
      <aside className="filters card">
        <h3>Фільтри</h3>
        <label>Категорія
          <select value={params.get('category') || ''} onChange={(e) => set('category', e.target.value)}>
            <option value="">Усі категорії</option>
            {categories?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </label>
        <label>Рівень складності</label>
        <div className="radio-list">
          {[['', 'Будь-який'], ...Object.entries(LEVELS)].map(([k, v]) => (
            <label key={k} className="radio"><input type="radio" name="level" checked={(params.get('level') || '') === k} onChange={() => set('level', k)} /> {v}</label>
          ))}
        </div>
        <label>Викладач
          <select value={params.get('teacher') || ''} onChange={(e) => set('teacher', e.target.value)}>
            <option value="">Усі викладачі</option>
            {teachers?.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}
          </select>
        </label>
        <label>Вартість
          <select value={params.get('price') || ''} onChange={(e) => set('price', e.target.value)}>
            <option value="">Будь-яка</option><option value="free">Безкоштовні</option><option value="paid">Платні</option>
          </select>
        </label>
        <button className="btn btn-ghost btn-block" onClick={() => { setQ(''); setParams({}) }}>Скинути фільтри</button>
      </aside>
      <section>
        <div className="catalog-top">
          <div className="search"><FaSearch /><input placeholder="Пошук за назвою, темою або викладачем…" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <select value={params.get('sort') || 'popular'} onChange={(e) => set('sort', e.target.value)}>
            <option value="popular">Спочатку популярні</option><option value="new">Спочатку нові</option>
            <option value="price_asc">Дешевші</option><option value="price_desc">Дорожчі</option>
          </select>
        </div>
        <p className="muted">Знайдено курсів: {courses?.length ?? 0}</p>
        {loading ? <Loader /> : courses?.length ? (
          <div className="grid grid-3">{courses.map((c) => <CourseCard key={c.id} course={c} />)}</div>
        ) : <Empty>За вашим запитом курсів не знайдено</Empty>}
      </section>
    </div>
  )
}
