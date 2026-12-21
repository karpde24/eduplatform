import { FaStar, FaRegStar, FaPlayCircle, FaFileAlt, FaClipboardCheck } from 'react-icons/fa'

export const Loader = () => <div className="loader"><span /></div>
export const ErrorBox = ({ children }) => (children ? <div className="alert alert-error">{children}</div> : null)
export const Empty = ({ children }) => <div className="empty">{children}</div>

export function ProgressBar({ value, small }) {
  return (
    <div className={`progress ${small ? 'progress-sm' : ''}`}>
      <div className="progress-fill" style={{ width: `${Math.min(100, value)}%` }} />
    </div>
  )
}

export function Stars({ value, onChange }) {
  return (
    <span className="stars">
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} onClick={onChange ? () => onChange(i) : undefined} style={{ cursor: onChange ? 'pointer' : 'default' }}>
          {i <= Math.round(value || 0) ? <FaStar /> : <FaRegStar />}
        </span>
      ))}
    </span>
  )
}

export const KindIcon = ({ kind }) =>
  kind === 'video' ? <FaPlayCircle className="kind-icon video" /> : kind === 'quiz' ? <FaClipboardCheck className="kind-icon quiz" /> : <FaFileAlt className="kind-icon text" />

export const KIND_TITLES = { video: 'Відеолекція', text: 'Матеріал', quiz: 'Тест' }

export function StatTile({ label, value, icon }) {
  return (
    <div className="stat-tile">
      {icon && <div className="stat-icon">{icon}</div>}
      <div><div className="stat-value">{value}</div><div className="stat-label">{label}</div></div>
    </div>
  )
}

export function Badge({ children, tone = 'neutral' }) {
  return <span className={`badge badge-${tone}`}>{children}</span>
}

// Мінімальний рендер Markdown для навчальних матеріалів (заголовки, списки, жирний, код)
export function Markdown({ text }) {
  const inline = (s) => s
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
  const html = []
  let list = false
  for (const line of (text || '').split('\n')) {
    if (line.startsWith('- ')) { if (!list) { html.push('<ul>'); list = true } html.push(`<li>${inline(line.slice(2))}</li>`); continue }
    if (list) { html.push('</ul>'); list = false }
    if (line.startsWith('## ')) html.push(`<h3>${inline(line.slice(3))}</h3>`)
    else if (line.trim()) html.push(`<p>${inline(line)}</p>`)
  }
  if (list) html.push('</ul>')
  return <div className="markdown" dangerouslySetInnerHTML={{ __html: html.join('') }} />
}
