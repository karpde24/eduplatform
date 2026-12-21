import { Link } from 'react-router-dom'
import { FaCertificate, FaChalkboardTeacher, FaLaptopCode } from 'react-icons/fa'
import CourseCard from '../components/CourseCard'
import { Loader } from '../components/ui'
import { useFetch } from '../hooks'

export default function Home() {
  const { data: courses, loading } = useFetch('/courses?sort=popular')
  const { data: categories } = useFetch('/categories')
  return (
    <>
      <section className="hero">
        <div className="container hero-inner">
          <div>
            <h1>Навчайтеся онлайн у зручному темпі</h1>
            <p>Курси з програмування, маркетингу, дизайну та аналізу даних від практиків. Відеолекції, тести після кожного модуля та сертифікат після завершення.</p>
            <div className="hero-actions">
              <Link to="/catalog" className="btn btn-primary btn-lg">Переглянути курси</Link>
              <Link to="/register" className="btn btn-light btn-lg">Стати викладачем</Link>
            </div>
          </div>
          <div className="hero-features">
            <div><FaLaptopCode /><b>Відеолекції та матеріали</b><span>доступ 24/7</span></div>
            <div><FaChalkboardTeacher /><b>Викладачі-практики</b><span>перевірка тестів і фідбек</span></div>
            <div><FaCertificate /><b>Сертифікати</b><span>з публічною перевіркою</span></div>
          </div>
        </div>
      </section>
      <div className="container page">
        <div className="category-row">
          {categories?.map((c) => (
            <Link key={c.id} to={`/catalog?category=${c.id}`} className="category-pill">
              <b>{c.name}</b><span>{c.courses} курсів</span>
            </Link>
          ))}
        </div>
        <div className="section-head"><h2>Популярні курси</h2><Link to="/catalog">Усі курси →</Link></div>
        {loading ? <Loader /> : <div className="grid">{courses?.slice(0, 6).map((c) => <CourseCard key={c.id} course={c} />)}</div>}
      </div>
    </>
  )
}
