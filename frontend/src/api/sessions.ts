import type { SessionListResponse } from '../types/sessions'

export interface SessionListParams {
  year?: number
  country_name?: string
  session_type?: string
}

export async function fetchSessions(
  params: SessionListParams = {},
): Promise<SessionListResponse> {
  const search = new URLSearchParams()
  if (params.year !== undefined) search.set('year', String(params.year))
  if (params.country_name) search.set('country_name', params.country_name)
  if (params.session_type) search.set('session_type', params.session_type)

  const query = search.toString()
  const url = query ? `/api/sessions?${query}` : '/api/sessions'
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`Failed to load sessions (${response.status})`)
  }
  return response.json() as Promise<SessionListResponse>
}
