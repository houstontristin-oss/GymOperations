import { useEffect, useState } from 'react'
import {
  loadDashboard,
  reconcileWaiver,
  resolveReview,
  synchronizeWaiver,
} from './api'
import type {
  DashboardData,
  MatchResult,
  ReviewAudit,
  ReviewDecision,
  SyncRecord,
} from './api'
import ReviewQueue from './ReviewQueue'

type View = 'Overview' | 'Members' | 'Waivers' | 'Review Queue' | 'Audit Log'
type Tone = 'success' | 'warning' | 'error'

const views: { id: View; label: string }[] = [
  { id: 'Overview', label: 'Front desk' },
  { id: 'Waivers', label: 'Waiver register' },
  { id: 'Review Queue', label: 'Needs review' },
  { id: 'Members', label: 'Members' },
  { id: 'Audit Log', label: 'Activity journal' },
]
const pageTitles: Record<View, string> = {
  Overview: 'Front desk',
  Members: 'Membership directory',
  Waivers: 'Waiver register',
  'Review Queue': 'Identity review',
  'Audit Log': 'Activity journal',
}
const statusLabels: Record<string, string> = {
  synced: 'Synced',
  duplicate: 'Duplicate',
  review_required: 'Needs review',
  failed: 'No match / failed',
  pending: 'Pending',
  signed: 'On file',
  unsigned: 'Missing',
  matched: 'Matched',
  review: 'Needs review',
  unmatched: 'No match',
}

function formatDate(value: string | null) {
  return value ? new Date(value).toLocaleString() : '—'
}
function dateGroup(value: string | null) {
  return value ? new Date(value).toLocaleDateString(undefined, {
    weekday: 'long', month: 'long', day: 'numeric', year: 'numeric',
  }) : 'Date unavailable'
}
function Status({ value }: { value: string }) {
  return <span className={`status status-${value}`}>{statusLabels[value] ?? value}</span>
}

function Journal({
  records, decisions, compact = false,
}: { records: SyncRecord[]; decisions: ReviewAudit[]; compact?: boolean }) {
  if (!records.length) return <p className="empty">No activity matches this view.</p>
  const reasons = new Map(decisions.map((item) => [item.sync_id, item.reason]))
  const ordered = [...records].sort((a, b) =>
    (b.processed_at ? Date.parse(b.processed_at) : 0) - (a.processed_at ? Date.parse(a.processed_at) : 0),
  )
  const groups = new Map<string, SyncRecord[]>()
  ordered.forEach((record) => {
    const day = dateGroup(record.processed_at)
    groups.set(day, [...(groups.get(day) ?? []), record])
  })
  return (
    <div className={`journal ${compact ? 'journal-compact' : ''}`}>
      {Array.from(groups.entries()).map(([day, entries]) => (
        <section className="journal-day" key={day}>
          <h3>{day}</h3>
          <ol>
            {entries.map((record) => (
              <li key={record.sync_id} className={`journal-entry outcome-${record.status}`}>
                <time dateTime={record.processed_at ?? undefined}>
                  {record.processed_at ? new Date(record.processed_at).toLocaleTimeString(undefined, {
                    hour: 'numeric', minute: '2-digit', second: '2-digit',
                  }) : '—'}
                </time>
                <div className="entry-copy">
                  <div className="entry-title">
                    <span className="identifier">{record.waiver_id}</span>
                    {record.member_id && <span className="entry-member">Member {record.member_id}</span>}
                  </div>
                  <p>{record.error_message ?? (reasons.has(record.sync_id)
                    ? `Manual review: ${reasons.get(record.sync_id)}`
                    : record.status === 'synced' ? 'Waiver successfully synchronized.' : statusLabels[record.status])}</p>
                </div>
                <Status value={record.status} />
              </li>
            ))}
          </ol>
        </section>
      ))}
    </div>
  )
}

function App() {
  const [view, setView] = useState<View>('Overview')
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refresh, setRefresh] = useState(0)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [busy, setBusy] = useState<string | null>(null)
  const [notice, setNotice] = useState<{ message: string; tone: Tone } | null>(null)
  const [matches, setMatches] = useState<Record<string, MatchResult>>({})
  const [reviewSelection, setReviewSelection] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    loadDashboard(controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return
        setData(result)
        setError(null)
      })
      .catch((cause: unknown) => {
        if (controller.signal.aborted) return
        setError(cause instanceof Error ? cause.message : 'Unable to load records.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [refresh])

  function reload() {
    setLoading(true)
    setMatches({})
    setRefresh((value) => value + 1)
  }

  function navigate(next: View, reviewId = '') {
    setView(next)
    setSearch('')
    setFilter('all')
    setReviewSelection(reviewId)
    setNotice(null)
  }

  const demoMode = data?.demoMode?.enabled ?? false
  const disabled = loading || busy !== null || !!error
  const members = data?.members ?? []
  const waivers = data?.waivers ?? []
  const reviews = data?.reviews ?? []
  const decisions = data?.reviewDecisions ?? []
  const history = data?.history ?? []
  const summary = data?.summary
  const signed = members.filter((member) => member.waiver_signed).length
  const unsigned = members.length - signed
  const compliance = members.length ? signed / members.length * 100 : 0
  const query = search.trim().toLowerCase()
  const syncedIds = new Set(history.filter((item) => item.status === 'synced').map((item) => item.waiver_id))
  const reviewIds = new Set(reviews.map((item) => item.waiver.waiver_id))

  async function processWaiver(id: string, action: 'reconcile' | 'synchronize') {
    if (disabled || (action === 'synchronize' && demoMode)) return
    setBusy(id)
    setNotice(null)
    try {
      if (action === 'reconcile') {
        const result = await reconcileWaiver(id)
        setMatches((previous) => ({ ...previous, [id]: result }))
        setNotice({
          message: `${id}: ${result.reason} Candidates: ${result.candidate_ids.join(', ') || 'None'}.`,
          tone: result.status === 'matched' ? 'success' : 'warning',
        })
      } else {
        const result = await synchronizeWaiver(id)
        setNotice({
          message: `${id}: ${statusLabels[result.status]}. ${result.error_message ?? 'Waiver synchronized.'}`,
          tone: result.status === 'synced' ? 'success' : result.status === 'failed' ? 'error' : 'warning',
        })
        reload()
      }
    } catch (cause) {
      setNotice({ message: cause instanceof Error ? cause.message : 'Operation failed.', tone: 'error' })
    } finally {
      setBusy(null)
    }
  }

  async function resolveManualReview(id: string, decision: ReviewDecision) {
    if (disabled || demoMode) return
    setBusy(id)
    setNotice(null)
    try {
      const result = await resolveReview(id, decision)
      setNotice({
        message: `${id}: ${statusLabels[result.status]}. ${result.error_message ?? 'Manual review completed.'}`,
        tone: result.status === 'synced' ? 'success' : 'warning',
      })
      reload()
    } catch (cause) {
      setNotice({ message: cause instanceof Error ? cause.message : 'Review could not be saved.', tone: 'error' })
    } finally {
      setBusy(null)
    }
  }

  const filteredMembers = members.filter((member) =>
    `${member.member_id} ${member.first_name} ${member.last_name}`.toLowerCase().includes(query) &&
    (filter === 'all' || (filter === 'signed' && member.waiver_signed) ||
      (filter === 'unsigned' && !member.waiver_signed)),
  )
  const filteredWaivers = waivers.filter((waiver) =>
    `${waiver.waiver_id} ${waiver.first_name} ${waiver.last_name} ${waiver.provided_member_id ?? ''}`.toLowerCase().includes(query) &&
    (filter === 'all' || (filter === 'review' && reviewIds.has(waiver.waiver_id)) ||
      (filter === 'synced' && syncedIds.has(waiver.waiver_id)) ||
      (filter === 'other' && !reviewIds.has(waiver.waiver_id) && !syncedIds.has(waiver.waiver_id))),
  )
  const filteredHistory = history.filter((record) =>
    (filter === 'all' || record.status === filter) &&
    `${record.waiver_id} ${record.member_id ?? ''}`.toLowerCase().includes(query),
  )

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button
              type="button"
              className="brand"
              onClick={() => navigate('Overview')}
              aria-label="GymOperations — Return to front desk"
              title="Return to front desk"
            >
              <span className="brand-mark" aria-hidden="true">GO<span>.</span></span>
              <span>
                <strong>GymOperations</strong>
                <small>Waiver operations</small>
              </span>
            </button>
        <nav aria-label="Main navigation">
          {views.map((item) => (
            <button key={item.id} className={view === item.id ? 'nav-link active' : 'nav-link'}
              aria-current={view === item.id ? 'page' : undefined}
              onClick={() => navigate(item.id)}>
              <span>{item.label}</span>
              {item.id === 'Review Queue' && data && reviews.length > 0 &&
                <span className="nav-count">{reviews.length}</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="connection"><span className={`connection-light ${error ? 'offline' : ''}`} />
            {error ? 'Connection unavailable' : loading ? 'Connecting' : 'API connected'}
          </div>
          <small>Synthetic records</small>
        </div>
      </aside>

      <main className="workspace">
        <header className="page-header">
          <div><h1>{pageTitles[view]}</h1>
            {view === 'Overview' && <p>Waiver follow-up and membership compliance.</p>}
          </div>
          <button className="button secondary" disabled={loading || busy !== null} onClick={reload}>
            {loading ? 'Refreshing…' : 'Refresh records'}
          </button>
        </header>

        {demoMode && <div className="demo-banner" role="status"><strong>Public demonstration</strong>
          <span>Synthetic records · changes disabled</span></div>}
        {error && <div className="notice error" role="alert">Could not refresh records: {error}. Any displayed records may be out of date.</div>}
        {notice && <div className={`notice ${notice.tone}`} role="status"><span>{notice.message}</span>
          <button onClick={() => setNotice(null)}>Dismiss</button></div>}
        {!data && loading && <p className="empty">Loading records…</p>}

        {data && view === 'Overview' && (
          <>
            <div className="desk-layout">
              <section className="work-list">
                <div className="section-heading"><h2>Needs attention</h2><span className="count-label">{reviews.length} open reviews</span></div>
                {reviews.length ? reviews.map((item) => (
                  <button className="work-row" key={item.waiver.waiver_id}
                    onClick={() => navigate('Review Queue', item.waiver.waiver_id)}>
                    <span className="identifier">{item.waiver.waiver_id}</span>
                    <span className="work-name"><strong>{item.waiver.first_name} {item.waiver.last_name}</strong><small>{item.reason}</small></span>
                    <span className="work-end">{item.candidates.length} {item.candidates.length === 1 ? 'candidate' : 'candidates'} <span aria-hidden="true">→</span></span>
                  </button>
                )) : <p className="empty">No waivers currently need review.</p>}
                <button className="text-action" onClick={() => navigate('Waivers')}>Open waiver register <span aria-hidden="true">→</span></button>
              </section>

              <section className="compliance-panel">
                <div className="section-heading"><h2>Waivers on file</h2></div>
                <div className="compliance-value">{compliance.toFixed(1)}<span>%</span></div>
                <div className="progress-track" role="progressbar" aria-label="Members with waivers on file" aria-valuemin={0} aria-valuemax={100} aria-valuenow={compliance}>
                  <div style={{ width: `${compliance}%` }} />
                </div>
                <div className="compliance-legend"><span>{signed} on file</span><span>{unsigned} missing</span></div>
                <button className="text-action" onClick={() => { navigate('Members'); setFilter('unsigned') }}>
                  Find members missing a waiver <span aria-hidden="true">→</span>
                </button>
              </section>
            </div>

            <section className="register-strip" aria-label="Operational totals">
              <div><span>Total members</span><strong>{members.length}</strong></div>
              <div><span>Waivers received</span><strong>{waivers.length}</strong></div>
              <div><span>Successful syncs</span><strong>{summary?.synced ?? 0}</strong></div>
            </section>

            <div className="lower-desk">
              <section className="activity-panel">
                <div className="section-heading"><h2>Recent activity</h2><button className="text-action" onClick={() => navigate('Audit Log')}>Full journal →</button></div>
                <Journal records={history.slice(0, 5)} decisions={decisions} compact />
              </section>
              <section className="outcomes-panel">
                <div className="section-heading"><h2>Sync outcomes</h2></div>
                <dl className="outcome-list">
                  {[
                    ['Successful', summary?.synced ?? 0],
                    ['Duplicates', summary?.duplicate ?? 0],
                    ['Review attempts', summary?.review_required ?? 0],
                    ['Failed', summary?.failed ?? 0],
                    ['Pending', summary?.pending ?? 0],
                    ['Total attempts', summary?.total_attempts ?? 0],
                  ].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
                </dl>
              </section>
            </div>
          </>
        )}

        {data && view === 'Members' && <section className="work-surface">
          <div className="directory-summary"><strong>{members.length} members</strong><span>{signed} with waiver on file · {unsigned} missing</span></div>
          <div className="toolbar">
            <input aria-label="Search members" placeholder="Search name or member ID" value={search} onChange={(event) => setSearch(event.target.value)} />
            <select aria-label="Filter waiver status" value={filter} onChange={(event) => setFilter(event.target.value)}>
              <option value="all">All members</option><option value="signed">Waiver on file</option><option value="unsigned">Missing waiver</option>
            </select>
          </div>
          <div className="table-scroll"><table><thead><tr><th>Member ID</th><th>Name</th><th>Waiver</th></tr></thead>
            <tbody>{filteredMembers.map((member) => <tr key={member.member_id}>
              <td className="identifier">{member.member_id}</td><td>{member.first_name} {member.last_name}</td>
              <td><Status value={member.waiver_signed ? 'signed' : 'unsigned'} /></td>
            </tr>)}</tbody></table></div>
          {!filteredMembers.length && <p className="empty">No matching members.</p>}
        </section>}

        {data && view === 'Waivers' && <section className="work-surface document-register">
          <div className="toolbar">
            <input aria-label="Search waivers" placeholder="Search waiver, name or member ID" value={search} onChange={(event) => setSearch(event.target.value)} />
            <select aria-label="Filter waiver register" value={filter} onChange={(event) => setFilter(event.target.value)}>
              <option value="all">All documents</option><option value="review">Needs review</option><option value="synced">Synchronized</option><option value="other">Other waivers</option>
            </select>
          </div>
          <div className="register-caption">{filteredWaivers.length} of {waivers.length} documents</div>
          {filteredWaivers.map((waiver) => {
            const result = matches[waiver.waiver_id]
            const status = syncedIds.has(waiver.waiver_id) ? 'synced' : reviewIds.has(waiver.waiver_id)
              ? 'review_required' : result?.status
            return <article className="document-row" key={waiver.waiver_id}>
              <div className="document-id"><span className="document-icon" aria-hidden="true"><i /><i /><i /></span><span className="identifier">{waiver.waiver_id}</span></div>
              <div className="document-info">
                <h2>{waiver.first_name} {waiver.last_name}</h2>
                <p>Signed {formatDate(waiver.signed_at)}</p>
                <p>Member ID supplied: <span className="identifier">{waiver.provided_member_id ?? 'Not supplied'}</span></p>
                {result && <div className="match-result"><Status value={result.status} /><span>{result.reason} Candidates: {result.candidate_ids.join(', ') || 'None'}.</span></div>}
              </div>
              <div className="document-actions">
                {status && <Status value={status} />}
                <div className="actions">
                  <button className="button secondary" disabled={disabled} onClick={() => void processWaiver(waiver.waiver_id, 'reconcile')}>Check match</button>
                  <button className="button primary" disabled={disabled || demoMode} title={demoMode ? 'Read-only demonstration' : undefined}
                    onClick={() => void processWaiver(waiver.waiver_id, 'synchronize')}>{busy === waiver.waiver_id ? 'Working…' : 'Sync waiver'}</button>
                </div>
                {reviewIds.has(waiver.waiver_id) && <button className="text-action" onClick={() => navigate('Review Queue', waiver.waiver_id)}>Inspect review →</button>}
              </div>
            </article>
          })}
          {!filteredWaivers.length && <p className="empty">No matching waiver documents.</p>}
        </section>}

        {data && view === 'Review Queue' && <ReviewQueue key={reviewSelection} initialId={reviewSelection}
          reviews={reviews} decisions={decisions} members={members} disabled={disabled}
          readOnly={demoMode} onResolve={(id, decision) => void resolveManualReview(id, decision)} />}

        {data && view === 'Audit Log' && <section className="work-surface">
          <div className="toolbar">
            <input aria-label="Search synchronization history" placeholder="Search waiver or member ID" value={search} onChange={(event) => setSearch(event.target.value)} />
            <select aria-label="Filter synchronization results" value={filter} onChange={(event) => setFilter(event.target.value)}>
              <option value="all">All outcomes</option>
              {['synced', 'duplicate', 'review_required', 'failed', 'pending'].map((value) => <option key={value} value={value}>{statusLabels[value]}</option>)}
            </select>
          </div>
          <div className="register-caption">{filteredHistory.length} of {history.length} entries</div>
          <Journal records={filteredHistory} decisions={decisions} />
        </section>}

        <footer>GymOperations Lab · Independent software prototype</footer>
      </main>
    </div>
  )
}

export default App
