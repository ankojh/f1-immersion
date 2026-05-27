import type { SessionLocationsResponse } from '../types/locations'

async function responseErrorMessage(response: Response, fallback: string): Promise<string> {
  const body = await response.text()
  if (!body) return `${fallback} (${response.status})`

  try {
    const parsed = JSON.parse(body) as { detail?: unknown }
    if (parsed.detail) {
      return `${fallback} (${response.status}): ${JSON.stringify(parsed.detail)}`
    }
  } catch {
    // Fall through to the raw body below.
  }

  return `${fallback} (${response.status}): ${body}`
}

export async function fetchSessionLocations(
  sessionKey: number,
  offsetSeconds = 0,
): Promise<SessionLocationsResponse> {
  const safeOffsetSeconds = Math.max(0, offsetSeconds)
  const query = new URLSearchParams({
    offset_seconds: String(safeOffsetSeconds),
    chunk_minutes: '1',
    max_chunks: '1',
  })

  const response = await fetch(`/api/openf1/sessions/${sessionKey}/location-cache?${query}`)
  if (!response.ok) {
    throw new Error(await responseErrorMessage(response, 'Failed to load session locations'))
  }

  return response.json() as Promise<SessionLocationsResponse>
}
