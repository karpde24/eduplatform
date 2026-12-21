import { Link } from 'react-router-dom'
import { FaCode, FaBullhorn, FaPalette, FaChartBar, FaUserTie, FaClock } from 'react-icons/fa'
import { fmtDuration, fmtMoney } from '../hooks'
import { Stars } from './ui'

const COVERS = {
  programming: ['#4f46e5', '#0ea5e9', FaCode],
  marketing: ['#db2777', '#f97316', FaBullhorn],
  design: ['#7c3aed', '#ec4899', FaPalette],
  data: ['#059669', '#14b8a6', FaChartBar],
}

export function CourseCover({ slug, small }) {
  const [a, b, Icon] = COVERS[slug] || ['#475569', '#94a3b8', FaCode]
  return (
    <div className={`cover ${small ? 'cover-sm' : ''}`} style={{ background: `linear-gradient(135deg, ${a}, ${b})` }}>
      <Icon />
    </div>
  )
}

export default function CourseCard({ course, reason }) {
  return (
    <Link to={`/courses/${course.id}`} className="course-card">
      <CourseCover slug={course.category.slug} />
      <div className="course-card-body">
        <div className="course-card-meta">
          <span className="chip">{course.category.name}</span>
          <span className="chip chip-level">{course.level_title}</span>
        </div>
        <h3>{course.title}</h3>
        <p className="muted">{course.short_description}</p>
        <div className="course-card-teacher"><FaUserTie /> {course.teacher.full_name}</div>
        <div className="course-card-footer">
          <span className="rating">
            <Stars value={course.rating} /> <b>{course.rating ?? '—'}</b>
            <span className="muted"> ({course.reviews_count ?? 0})</span>
          </span>
          <span className="muted"><FaClock /> {fmtDuration(course.duration_min)}</span>
        </div>
        <div className="course-card-price">
          <span className={course.price === 0 ? 'price-free' : 'price'}>{fmtMoney(course.price)}</span>
          {reason && <span className="reason">{reason}</span>}
        </div>
      </div>
    </Link>
  )
}
