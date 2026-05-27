import type { LocationPoint } from '../types/locations'

export interface TrackPoint {
  t: number
  x: number
  y: number
  z: number
}

export interface DriverSeries {
  driverNumber: number
  points: TrackPoint[]
}

export interface TrackBounds {
  minX: number
  maxX: number
  minY: number
  maxY: number
  minZ: number
  maxZ: number
}

export interface TrackReplayIndex {
  drivers: DriverSeries[]
  minTime: number
  maxTime: number
  bounds: TrackBounds
}

export interface CarPosition {
  driverNumber: number
  x: number
  y: number
  z: number
}

const DRIVER_COLORS = [
  '#e10600',
  '#3671c6',
  '#27f4d2',
  '#ffd700',
  '#ff87bc',
  '#969696',
  '#52e252',
  '#ffa500',
  '#458b82',
  '#b90b2e',
  '#ac5cff',
  '#00a0de',
  '#c0c0c0',
  '#8b4513',
  '#ff6b6b',
  '#4ecdc4',
  '#ffe66d',
  '#a8dadc',
  '#f4a261',
  '#2a9d8f',
]

export function colorForDriver(driverNumber: number): string {
  return DRIVER_COLORS[driverNumber % DRIVER_COLORS.length]
}

export function buildTrackReplayIndex(
  pointsByDriver: Record<string, LocationPoint[]>,
): TrackReplayIndex | null {
  const drivers: DriverSeries[] = []
  let minTime = Infinity
  let maxTime = -Infinity
  let minX = Infinity
  let maxX = -Infinity
  let minY = Infinity
  let maxY = -Infinity
  let minZ = Infinity
  let maxZ = -Infinity

  for (const [key, rows] of Object.entries(pointsByDriver)) {
    if (!rows.length) continue

    const driverNumber = Number(key)
    const points: TrackPoint[] = rows
      .map((row) => ({
        t: Date.parse(row.date),
        x: row.x,
        y: row.y,
        z: row.z,
      }))
      .filter((p) => Number.isFinite(p.t))
      .sort((a, b) => a.t - b.t)

    if (!points.length) continue

    minTime = Math.min(minTime, points[0].t)
    maxTime = Math.max(maxTime, points[points.length - 1].t)

    for (const p of points) {
      minX = Math.min(minX, p.x)
      maxX = Math.max(maxX, p.x)
      minY = Math.min(minY, p.y)
      maxY = Math.max(maxY, p.y)
      minZ = Math.min(minZ, p.z)
      maxZ = Math.max(maxZ, p.z)
    }

    drivers.push({ driverNumber, points })
  }

  drivers.sort((a, b) => a.driverNumber - b.driverNumber)

  if (!drivers.length || !Number.isFinite(minTime) || !Number.isFinite(maxTime)) {
    return null
  }

  return {
    drivers,
    minTime,
    maxTime,
    bounds: { minX, maxX, minY, maxY, minZ, maxZ },
  }
}

function interpolatePointAt(points: TrackPoint[], timeMs: number): TrackPoint | null {
  if (!points.length || timeMs < points[0].t) return null
  if (timeMs >= points[points.length - 1].t) return points[points.length - 1]

  let lo = 0
  let hi = points.length - 1

  while (lo <= hi) {
    const mid = (lo + hi) >> 1
    if (points[mid].t <= timeMs) {
      lo = mid + 1
    } else {
      hi = mid - 1
    }
  }

  const before = points[Math.max(0, hi)]
  const after = points[Math.min(points.length - 1, lo)]
  if (!before || !after) return before ?? after ?? null
  if (before.t === after.t) return before

  const ratio = (timeMs - before.t) / (after.t - before.t)
  return {
    t: timeMs,
    x: before.x + (after.x - before.x) * ratio,
    y: before.y + (after.y - before.y) * ratio,
    z: before.z + (after.z - before.z) * ratio,
  }
}

export function positionsAtTime(index: TrackReplayIndex, timeMs: number): CarPosition[] {
  const positions: CarPosition[] = []

  for (const series of index.drivers) {
    const point = interpolatePointAt(series.points, timeMs)
    if (point) {
      positions.push({
        driverNumber: series.driverNumber,
        x: point.x,
        y: point.y,
        z: point.z,
      })
    }
  }

  return positions
}

export interface CanvasTransform {
  scale: number
  offsetX: number
  offsetY: number
  height: number
}

export function createCanvasTransform(
  bounds: TrackBounds,
  width: number,
  height: number,
  padding = 40,
): CanvasTransform {
  const spanX = bounds.maxX - bounds.minX || 1
  const spanY = bounds.maxY - bounds.minY || 1
  const innerW = width - padding * 2
  const innerH = height - padding * 2
  const scale = Math.min(innerW / spanX, innerH / spanY)

  return {
    scale,
    offsetX: padding - bounds.minX * scale,
    offsetY: padding - bounds.minY * scale,
    height,
  }
}

export function toCanvasCoords(
  x: number,
  y: number,
  transform: CanvasTransform,
): { cx: number; cy: number } {
  return {
    cx: x * transform.scale + transform.offsetX,
    cy: transform.height - (y * transform.scale + transform.offsetY),
  }
}
