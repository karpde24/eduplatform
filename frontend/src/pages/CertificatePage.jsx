import { useParams } from 'react-router-dom'
import { FaGraduationCap, FaPrint } from 'react-icons/fa'
import { ErrorBox, Loader } from '../components/ui'
import { fmtDate, fmtDuration, useFetch } from '../hooks'

export default function CertificatePage() {
  const { number } = useParams()
  const { data: c, loading, error } = useFetch(`/certificates/${number}`)
  if (loading) return <Loader />
  if (error) return <div className="container page"><ErrorBox>{error}</ErrorBox></div>
  return (
    <div className="container page">
      <div className="certificate">
        <div className="certificate-inner">
          <div className="cert-logo"><FaGraduationCap /> EduPlatform</div>
          <div className="cert-title">СЕРТИФІКАТ</div>
          <div className="cert-sub">про успішне завершення курсу</div>
          <div className="cert-name">{c.student}</div>
          <div className="cert-text">успішно завершив(-ла) онлайн-курс</div>
          <div className="cert-course">«{c.course}»</div>
          <div className="cert-details">
            <div><span>Категорія</span><b>{c.category}</b></div>
            <div><span>Обсяг</span><b>{fmtDuration(c.duration_min)}</b></div>
            <div><span>Підсумковий бал</span><b>{c.final_score}%</b></div>
          </div>
          <div className="cert-footer">
            <div><b>{c.teacher}</b><span>викладач курсу</span></div>
            <div><b>{fmtDate(c.issued_at)}</b><span>дата видачі</span></div>
            <div><b>№ {c.number}</b><span>номер для перевірки</span></div>
          </div>
        </div>
      </div>
      <div className="center"><button className="btn btn-ghost" onClick={() => window.print()}><FaPrint /> Друкувати</button></div>
    </div>
  )
}
