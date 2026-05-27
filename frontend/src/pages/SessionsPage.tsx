import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchSessions } from '../api/sessions'
import type { SessionSummary } from '../types/sessions'
import './SessionsPage.css'

const CURRENT_YEAR = new Date().getUTCFullYear()

function formatUtc(iso: string): string {
  const formatted = new Intl.DateTimeFormat('en-GB', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'UTC',
  }).format(new Date(iso))
  return `${formatted} UTC`
}

export function SessionsPage() {
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const [year, setYear] = useState<number>(CURRENT_YEAR)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchSessions({ year })
      setSessions(data.sessions)
    } catch (err) {
      setSessions([])
      setError(err instanceof Error ? err.message : 'Failed to load sessions')
    } finally {
      setLoading(false)
    }
  }, [year])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <main className="sessions-page">
      <header>
        <p className="eyebrow">Historical data</p>
        <h1>Sessions</h1>
        <p className="subtitle">
          Completed sessions from OpenF1 — current and future events are hidden.
        </p>
      </header>

      <div className="sessions-toolbar">
        <label htmlFor="year-filter">
          Season
          <select
            id="year-filter"
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            disabled={loading}
          >
            {[CURRENT_YEAR, CURRENT_YEAR - 1, CURRENT_YEAR - 2].map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="refresh" onClick={() => void load()} disabled={loading}>
          Refresh
        </button>
      </div>

      {loading && <p className="status-message">Loading sessions…</p>}

      {error && (
        <section className="panel panel-error" aria-live="polite">
          <p>{error}</p>
        </section>
      )}

      {!loading && !error && sessions.length === 0 && (
        <p className="status-message">No sessions found for {year}.</p>
      )}

      {!loading && !error && sessions.length > 0 && (
        <p className="session-count">
          {sessions.length} session{sessions.length === 1 ? '' : 's'}
        </p>
      )}

      <ul className="session-list">
        {sessions.map((session) => (
          <li key={session.session_key}>
            <Link to={`/sessions/${session.session_key}`} className="session-card">
              <div className="session-card-header">
                <h2>{session.session_name}</h2>
                <span className="session-type">{session.session_type}</span>
              </div>
              <p className="session-meta">
                {session.circuit_short_name} · {session.country_name} · {session.year}
              </p>
              <dl className="session-times">
                <div>
                  <dt>Start (UTC)</dt>
                  <dd>
                    <time dateTime={session.date_start}>{formatUtc(session.date_start)}</time>
                  </dd>
                </div>
                <div>
                  <dt>End (UTC)</dt>
                  <dd>
                    <time dateTime={session.date_end}>{formatUtc(session.date_end)}</time>
                  </dd>
                </div>
              </dl>
              {session.is_cancelled && <span className="badge-cancelled">Cancelled</span>}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  )
}
