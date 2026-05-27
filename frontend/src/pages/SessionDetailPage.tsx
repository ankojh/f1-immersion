import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchSessionLocations } from '../api/locations'
import { TrackCanvas } from '../components/TrackCanvas'
import { buildTrackReplayIndex } from '../lib/trackReplay'
import type { TrackPathPoint } from '../types/locations'
import './SessionDetailPage.css'

function formatUtcTime(ms: number): string {
  const formatted = new Intl.DateTimeFormat('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    timeZone: 'UTC',
  }).format(new Date(ms))
  return `${formatted} UTC`
}

export function SessionDetailPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const sessionKey = Number(sessionId)

  const [loading, setLoading] = useState(true)
  const [fetchingSnapshot, setFetchingSnapshot] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [chunkError, setChunkError] = useState<string | null>(null)
  const [sessionName, setSessionName] = useState('')
  const [circuit, setCircuit] = useState('')
  const [playbackMs, setPlaybackMs] = useState(0)
  const [sessionStartMs, setSessionStartMs] = useState(0)
  const [sessionEndMs, setSessionEndMs] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [replayIndex, setReplayIndex] = useState<ReturnType<typeof buildTrackReplayIndex>>(null)
  const [driverColors, setDriverColors] = useState<Record<string, string>>({})
  const [trackPath, setTrackPath] = useState<TrackPathPoint[]>([])
  const [startFinish, setStartFinish] = useState<TrackPathPoint | null>(null)
  const hasSnapshotRef = useRef(false)
  const loadedMinutesRef = useRef<Set<number>>(new Set())
  const inFlightMinutesRef = useRef<Set<number>>(new Set())

  useEffect(() => {
    hasSnapshotRef.current = false
    loadedMinutesRef.current = new Set()
    inFlightMinutesRef.current = new Set()
    setLoading(true)
    setError(null)
    setChunkError(null)
    setPlaybackMs(0)
    setIsPlaying(false)
    setSessionStartMs(0)
    setSessionEndMs(0)
    setReplayIndex(null)
    setDriverColors({})
    setTrackPath([])
    setStartFinish(null)
  }, [sessionKey])

  useEffect(() => {
    if (!Number.isFinite(sessionKey)) {
      setError('Invalid session id')
      setLoading(false)
      return
    }

    const requestedMinute = Math.max(0, Math.floor(playbackMs / 60_000))
    if (hasSnapshotRef.current && loadedMinutesRef.current.has(requestedMinute)) {
      return
    }
    if (inFlightMinutesRef.current.has(requestedMinute)) {
      return
    }

    let cancelled = false
    const loadDelayMs = isPlaying ? 0 : 350
    const timeout = window.setTimeout(() => {
      const load = async () => {
        setFetchingSnapshot(true)
        inFlightMinutesRef.current.add(requestedMinute)
        if (!hasSnapshotRef.current) setLoading(true)
        setChunkError(null)
        try {
          const data = await fetchSessionLocations(sessionKey, requestedMinute * 60)
          if (cancelled) return
          loadedMinutesRef.current.add(requestedMinute)

          const start = Date.parse(data.session_date_start ?? data.session.date_start)
          const end = Date.parse(data.session_date_end ?? data.session.date_end)

          setSessionName(String(data.session.session_name ?? 'Session'))
          setCircuit(String(data.session.circuit_short_name ?? ''))
          if (Number.isFinite(start)) setSessionStartMs(start)
          if (Number.isFinite(end)) setSessionEndMs(end)
          setDriverColors(data.driver_colors ?? {})
          setTrackPath(data.track_path ?? [])
          setStartFinish(data.start_finish ?? null)

          const index = buildTrackReplayIndex(data.points_by_driver)
          if (index) setReplayIndex(index)
          hasSnapshotRef.current = true
        } catch (err) {
          if (!cancelled) {
            const message = err instanceof Error ? err.message : 'Failed to load session'
            if (hasSnapshotRef.current) {
              setChunkError(message)
            } else {
              setReplayIndex(null)
              setError(message)
            }
          }
        } finally {
          if (!cancelled) {
            setLoading(false)
            setFetchingSnapshot(false)
          }
          inFlightMinutesRef.current.delete(requestedMinute)
        }
      }

      void load()
    }, loadDelayMs)

    return () => {
      cancelled = true
      window.clearTimeout(timeout)
    }
  }, [sessionKey, Math.max(0, Math.floor(playbackMs / 60_000)), isPlaying])

  const sessionDurationSeconds = useMemo(() => {
    if (!sessionStartMs || !sessionEndMs) return 0
    return Math.max(0, Math.floor((sessionEndMs - sessionStartMs) / 1000))
  }, [sessionStartMs, sessionEndMs])

  useEffect(() => {
    if (!isPlaying || !sessionDurationSeconds) return

    let lastFrame = performance.now()
    let frameId = 0
    const playbackRate = 1

    const tick = (now: number) => {
      const elapsedMs = (now - lastFrame) * playbackRate
      lastFrame = now
      setPlaybackMs((current) => {
        const next = Math.max(0, current + elapsedMs)
        if (next >= sessionDurationSeconds * 1000) {
          setIsPlaying(false)
          return sessionDurationSeconds * 1000
        }
        return next
      })
      frameId = requestAnimationFrame(tick)
    }

    frameId = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frameId)
  }, [isPlaying, sessionDurationSeconds])

  const selectedTimeMs = sessionStartMs + playbackMs
  const offsetSeconds = playbackMs / 1000

  const carCount = replayIndex?.drivers.length ?? 0
  const canShowTimeControls = sessionStartMs > 0 && sessionEndMs > sessionStartMs

  return (
    <main className="session-detail">
      <header className="session-detail-header">
        <Link to="/sessions" className="back-link">
          ← Sessions
        </Link>
        <div>
          <p className="eyebrow">Track replay</p>
          <h1>{sessionName || `Session ${sessionKey}`}</h1>
          {circuit && <p className="subtitle">{circuit}</p>}
        </div>
      </header>

      {loading && (
        <section className="panel panel-loading">
          <p>Loading location data…</p>
          <p className="hint">Loading cached location chunks from OpenF1.</p>
        </section>
      )}

      {error && !loading && (
        <section className="panel panel-error">
          <p>{error}</p>
        </section>
      )}

      {canShowTimeControls && !loading && !error && (
        <>
          <section className="time-controls">
            <div className="time-controls-top">
              <span className="time-label">Session time</span>
              <time className="time-readout">{formatUtcTime(selectedTimeMs)}</time>
              <span className="car-count">
                {fetchingSnapshot ? 'Loading chunk…' : `${carCount} cars on track`}
              </span>
            </div>
            <div className="playback-controls">
              <button
                type="button"
                className="playback-button"
                onClick={() => setIsPlaying((current) => !current)}
              >
                {isPlaying ? 'Pause' : 'Play'}
              </button>
              <input
                className="time-slider"
                aria-label="Session time"
                type="range"
                min={0}
                max={sessionDurationSeconds}
                step={1}
                value={Math.floor(offsetSeconds)}
                onChange={(e) => {
                  setIsPlaying(false)
                  setPlaybackMs(Number(e.target.value) * 1000)
                }}
              />
            </div>
            <div className="time-range-labels">
              <span>{formatUtcTime(sessionStartMs)}</span>
              <span>{formatUtcTime(sessionEndMs)}</span>
            </div>
            {fetchingSnapshot && <p className="chunk-status">Fetching this minute of telemetry…</p>}
            {chunkError && <p className="chunk-status chunk-status-error">{chunkError}</p>}
          </section>

          {replayIndex ? (
            <TrackCanvas
              index={replayIndex}
              timeMs={selectedTimeMs}
              driverColors={driverColors}
              trackPath={trackPath}
              startFinish={startFinish}
            />
          ) : (
            <section className="panel panel-loading">
              <p>
                {fetchingSnapshot
                  ? 'Loading location data for this minute…'
                  : 'No OpenF1 location data loaded for this minute.'}
              </p>
            </section>
          )}
        </>
      )}
    </main>
  )
}
