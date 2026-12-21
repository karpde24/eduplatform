import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

// Завантаження даних із REST API зі станами loading / error та перезавантаженням
export function useFetch(url, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const load = useCallback(() => {
    if (!url) return
    setLoading(true)
    api.get(url).then((d) => { setData(d); setError(null) }).catch((e) => setError(e.message)).finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps])
  useEffect(() => { load() }, [load])
  return { data, error, loading, reload: load, setData }
}

export const fmtMoney = (v) => (v === 0 ? 'Безкоштовно' : `${Number(v).toLocaleString('uk-UA')} грн`)
export const fmtDate = (s) => (s ? new Date(s).toLocaleDateString('uk-UA', { day: 'numeric', month: 'long', year: 'numeric' }) : '—')
export const fmtDuration = (m) => (m >= 60 ? `${Math.floor(m / 60)} год ${m % 60 ? `${m % 60} хв` : ''}` : `${m} хв`)
export const LEVELS = { beginner: 'Початковий', intermediate: 'Середній', advanced: 'Просунутий' }
