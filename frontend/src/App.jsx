import { useEffect, useState } from 'react'
import { API_BASE_URL } from './api'
import RepoExplorer from './RepoExplorer'

async function fetchBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`)
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  const data = await response.json()
  return data.status || 'unknown'
}

function App() {
  const [status, setStatus] = useState('checking')
  const [backendStatus, setBackendStatus] = useState('')
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    let cancelled = false

    fetchBackendHealth()
      .then((value) => {
        if (cancelled) return
        setBackendStatus(value)
        setStatus('ok')
      })
      .catch((err) => {
        if (cancelled) return
        setBackendStatus('')
        setErrorMessage(err.message || 'Could not reach backend')
        setStatus('error')
      })

    return () => {
      cancelled = true
    }
  }, [])

  async function handleRecheck() {
    setStatus('checking')
    setErrorMessage('')

    try {
      const value = await fetchBackendHealth()
      setBackendStatus(value)
      setStatus('ok')
    } catch (err) {
      setBackendStatus('')
      setErrorMessage(err.message || 'Could not reach backend')
      setStatus('error')
    }
  }

  return (
    <main className="page">
      <div className="card">
        <header className="header">
          <h1>DevPilot</h1>
          <p className="subtitle">AI coding assistant with human approval</p>
        </header>

        <section className="status-row" aria-live="polite">
          <span className="status-label">Backend status</span>
          <span className={`badge badge-${status}`}>
            {status === 'checking' && 'Checking...'}
            {status === 'ok' && `Connected (${backendStatus})`}
            {status === 'error' && 'Disconnected'}
          </span>
        </section>

        {status === 'error' && (
          <p className="error-text">
            Could not reach <code>{API_BASE_URL}/health</code> ({errorMessage}).
            Make sure FastAPI is running.
          </p>
        )}

        <div className="actions">
          <button
            type="button"
            onClick={handleRecheck}
            disabled={status === 'checking'}
          >
            {status === 'checking' ? 'Checking...' : 'Recheck connection'}
          </button>
        </div>

        <RepoExplorer />
      </div>
    </main>
  )
}

export default App
