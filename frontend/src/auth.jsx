import { createContext, useContext, useEffect, useState } from 'react'
import { api, tokenStore } from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    if (!tokenStore.get()) { setReady(true); return }
    api.get('/auth/me').then(setUser).catch(() => tokenStore.clear()).finally(() => setReady(true))
  }, [])

  const handleToken = (data) => { tokenStore.set(data.access_token); setUser(data.user); return data.user }
  const login = (email, password) => api.post('/auth/login', { email, password }).then(handleToken)
  const register = (payload) => api.post('/auth/register', payload).then(handleToken)
  const logout = () => { tokenStore.clear(); setUser(null) }

  return <AuthContext.Provider value={{ user, ready, login, register, logout }}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
