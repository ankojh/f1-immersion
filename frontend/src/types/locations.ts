export interface LocationPoint {
  date: string
  driver_number: number
  meeting_key: number
  session_key: number
  x: number
  y: number
  z: number
}

export interface TrackPathPoint {
  date?: string
  x: number
  y: number
  z: number
}

export interface SessionLocationsResponse {
  mode: string
  session_key: number
  session: {
    session_name: string
    session_type: string
    circuit_short_name: string
    country_name: string
    date_start: string
    date_end: string
    year: number
    [key: string]: unknown
  }
  date_start: string
  date_end: string
  session_date_start?: string
  session_date_end?: string
  offset_seconds?: number
  window_seconds?: number
  chunk_count?: number
  loaded_chunk_count?: number
  loaded_chunks?: number[]
  loaded_this_call?: number[]
  next_missing_chunk?: number | null
  is_complete?: boolean
  driver_colors?: Record<string, string>
  track_path?: TrackPathPoint[]
  start_finish?: TrackPathPoint | null
  driver_numbers: number[]
  total_points: number
  points_by_driver: Record<string, LocationPoint[]>
}
