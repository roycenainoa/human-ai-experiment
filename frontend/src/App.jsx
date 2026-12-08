import { useEffect, useState } from 'react'

export default function App() {
  const [health, setHealth] = useState({ state: 'loading' })

  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.json()
      })
      .then((data) => setHealth({ state: 'ok', data }))
      .catch((err) => setHealth({ state: 'error', message: err.message }))
  }, [])

  return (
    <main style={{ fontFamily: 'system-ui, sans-serif', padding: '2rem' }}>
      <h1>Group Decision Experiment</h1>
      <p>
        Backend health:{' '}
        {health.state === 'loading' && 'checking…'}
        {health.state === 'ok' && <strong>{health.data.status}</strong>}
        {health.state === 'error' && <strong style={{ color: 'crimson' }}>unreachable ({health.message})</strong>}
      </p>
    </main>
  )
}
