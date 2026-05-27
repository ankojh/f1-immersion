export interface SessionSummary {
  session_key: number
  meeting_key: number
  session_name: string
  session_type: string
  circuit_short_name: string
  country_name: string
  location: string
  year: number
  date_start: string
  date_end: string
  is_cancelled: boolean
}

export interface SessionListResponse {
  count: number
  sessions: SessionSummary[]
}
