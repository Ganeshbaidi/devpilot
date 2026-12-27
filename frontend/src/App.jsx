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
  const [slow, setSlow] = useState(false)

  // The free server sleeps when nobody uses it, so explain a long wait.
  useEffect(() => {
    if (status !== 'checking') return
    const timer = setTimeout(() => setSlow(true), 3000)
    return () => {
      clearTimeout(timer)
      setSlow(false)
    }
  }, [status])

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
    <div className="app">
      <header className="topbar">
        <h1>DevPilot</h1>
        <p className="tagline">AI coding assistant with human approval</p>
        <span className={`badge badge-${status}`} aria-live="polite">
          {status === 'checking' && 'Checking...'}
          {status === 'ok' && `Connected (${backendStatus})`}
          {status === 'error' && 'Disconnected'}
        </span>
      </header>

      {slow && (
        <p className="banner banner-info" role="status">
          The server is waking up. This can take about a minute.
        </p>
      )}

      {status === 'error' && (
        <div className="banner">
          <p>
            Could not reach the server at <code>{API_BASE_URL}</code> (
            {errorMessage}). Please try again in a minute.
          </p>
          <button
            type="button"
            className="button-secondary"
            onClick={handleRecheck}
          >
            Recheck connection
          </button>
        </div>
      )}

      <main>
        <RepoExplorer />
      </main>
    </div>
  )
}

export default App
