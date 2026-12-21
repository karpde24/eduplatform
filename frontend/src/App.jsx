import { Navigate, Route, Routes } from 'react-router-dom'
import Header from './components/Header'
import { Loader } from './components/ui'
import { useAuth } from './auth'
import Home from './pages/Home'
import Catalog from './pages/Catalog'
import CoursePage from './pages/CoursePage'
import Learn from './pages/Learn'
import Dashboard from './pages/Dashboard'
import CertificatePage from './pages/CertificatePage'
import { Login, Register } from './pages/Auth'
import TeacherDashboard from './pages/teacher/TeacherDashboard'
import CourseEditor from './pages/teacher/CourseEditor'
import Reviews from './pages/teacher/Reviews'
import AdminPanel from './pages/admin/AdminPanel'

function Guard({ roles, children }) {
  const { user, ready } = useAuth()
  if (!ready) return <Loader />
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <>
      <Header />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/catalog" element={<Catalog />} />
          <Route path="/courses/:id" element={<CoursePage />} />
          <Route path="/certificates/:number" element={<CertificatePage />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/learn/:courseId" element={<Guard><Learn /></Guard>} />
          <Route path="/learn/:courseId/lesson/:lessonId" element={<Guard><Learn /></Guard>} />
          <Route path="/dashboard" element={<Guard roles={['student', 'admin']}><Dashboard /></Guard>} />
          <Route path="/teacher" element={<Guard roles={['teacher', 'admin']}><TeacherDashboard /></Guard>} />
          <Route path="/teacher/courses/new" element={<Guard roles={['teacher', 'admin']}><CourseEditor /></Guard>} />
          <Route path="/teacher/courses/:id" element={<Guard roles={['teacher', 'admin']}><CourseEditor /></Guard>} />
          <Route path="/teacher/reviews" element={<Guard roles={['teacher', 'admin']}><Reviews /></Guard>} />
          <Route path="/admin" element={<Guard roles={['admin']}><AdminPanel /></Guard>} />
          <Route path="*" element={<div className="container page"><h2>Сторінку не знайдено</h2></div>} />
        </Routes>
      </main>
      <footer className="footer"><div className="container">EduPlatform © 2026 · Курсова робота з дисципліни «Документування ПЗ та шаблони проєктування»</div></footer>
    </>
  )
}
