export type SyncStatus =
  | 'pending'
  | 'synced'
  | 'review_required'
  | 'failed'
  | 'duplicate'

export interface Member {
  member_id: string
  first_name: string
  last_name: string
  waiver_signed: boolean
}

export interface Waiver {
  waiver_id: string
  first_name: string
  last_name: string
  provided_member_id: string | null
  signed_at: string
}

export interface SyncRecord {
  sync_id: string
  waiver_id: string
  member_id: string | null
  status: SyncStatus
  processed_at: string | null
  error_message: string | null
}

export interface Summary {
  total_attempts: number
  synced: number
  duplicate: number
  review_required: number
  failed: number
  pending: number
}

export interface MatchResult {
  status: 'matched' | 'review' | 'unmatched'
  member_id: string | null
  candidate_ids: string[]
  reason: string
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    const body = await response.json().catch(() => null)

    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : `Request failed (${response.status})`,
    )
  }

  return response.json() as Promise<T>
}

export async function loadDashboard(signal: AbortSignal) {
  const options = { signal }

  const [members, waivers, history, summary] =
    await Promise.all([
      request<Member[]>('/members', options),
      request<Waiver[]>('/waivers', options),
      request<SyncRecord[]>('/synchronizations', options),
      request<Summary>('/synchronizations/summary', options),
    ])

  return { members, waivers, history, summary }
}

export function reconcileWaiver(id: string) {
  return request<MatchResult>(
    `/waivers/${encodeURIComponent(id)}/reconciliation`,
  )
}

export function synchronizeWaiver(id: string) {
  return request<SyncRecord>(
    `/waivers/${encodeURIComponent(id)}/synchronize`,
    { method: 'POST' },
  )
}

export type DashboardData = Awaited<
  ReturnType<typeof loadDashboard>
>
