import { useCallback, useEffect, useState } from 'react'
import { fetchHealth } from '../api/health'
import type { HealthResponse } from '../types/health'
import '../App.css'

export function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setHealth(await fetchHealth())
    } catch (err) {
      setHealth(null)
      setError(err instanceof Error ? err.message : 'Failed to reach API')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <main className="app">
      <header>
        <p className="eyebrow">F1 Immersion</p>
        <h1>System health</h1>
        <p className="subtitle">Live status from the FastAPI backend and Postgres.</p>
      </header>

      {loading && <p className="status-message">Checking health…</p>}

      {error && (
        <section className="panel panel-error" aria-live="polite">
          <h2>Unreachable</h2>
          <p>{error}</p>
          <p className="hint">Start Postgres, then the API on port 8000.</p>
        </section>
      )}

      {health && (
        <section
          className={`panel ${health.status === 'ok' ? 'panel-ok' : 'panel-degraded'}`}
          aria-live="polite"
        >
          <div className="status-row">
            <span className="label">Status</span>
            <span className={`badge badge-${health.status}`}>{health.status}</span>
          </div>
          <dl>
            <div>
              <dt>Service</dt>
              <dd>{health.service}</dd>
            </div>
            <div>
              <dt>Database</dt>
              <dd>{health.database}</dd>
            </div>
            <div>
              <dt>Timestamp (UTC)</dt>
              <dd>
                <time dateTime={health.timestamp}>{health.timestamp}</time>
              </dd>
            </div>
          </dl>
        </section>
      )}

      <button type="button" className="refresh" onClick={() => void load()} disabled={loading}>
        Refresh
      </button>
    </main>
  )
}
