import { useEffect, useState } from 'react'
import ReviewQueue from './ReviewQueue'
import {
  loadDashboard,
  reconcileWaiver,
  resolveReview,
  synchronizeWaiver,
} from './api'
import type {
  DashboardData,
  ReviewAudit,
  ReviewDecision,
  SyncRecord,
} from './api'

type View =
  | 'Overview'
  | 'Members'
  | 'Waivers'
  | 'Review Queue'
  | 'Audit Log'
type Action = 'reconcile' | 'synchronize'

const views: View[] = [
  'Overview',
  'Members',
  'Waivers',
  'Review Queue',
  'Audit Log',
]

const statusLabels: Record<string, string> = {
  synced: 'Synced',
  duplicate: 'Duplicate',
  review_required: 'Needs review',
  failed: 'Failed',
  pending: 'Pending',
}

const descriptions: Record<View, string> = {
  Overview: 'Monitor waiver compliance and synchronization activity.',
  Members: 'Inspect member records and effective waiver status.',
  Waivers: 'Reconcile incoming waivers and safely process updates.',
  'Review Queue': 'Resolve ambiguous identities through verified manual review.',
  'Audit Log': 'Review the history of synchronization attempts.',
}

function formatDate(value: string | null) {
  return value ? new Date(value).toLocaleString() : '—'
}

function Status({ value }: { value: string }) {
  return (
    <span className={`status-pill ${value}`}>
      <span className="status-dot" />
      {statusLabels[value] ?? value}
    </span>
  )
}

function AuditTable({
  records,
  decisions,
}: {
  records: SyncRecord[]
  decisions: ReviewAudit[]
}) {
  const manualReasons = new Map(
    decisions.map((item) => [item.sync_id, item.reason]),
  )
  if (!records.length) {
    return <div className="empty">No synchronization records found.</div>
  }

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Waiver</th>
            <th>Member</th>
            <th>Status</th>
            <th>Processed</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <tr key={record.sync_id}>
              <td className="identifier">{record.waiver_id}</td>
              <td>{record.member_id ?? '—'}</td>
              <td><Status value={record.status} /></td>
              <td>{formatDate(record.processed_at)}</td>
              <td className="muted audit-details">
                {record.error_message ?? (
                  manualReasons.has(record.sync_id)
                    ? `Manual review: ${manualReasons.get(record.sync_id)}`
                    : 'Completed successfully'
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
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
  const [notice, setNotice] = useState<string | null>(null)
  const [noticeTone, setNoticeTone] = useState<
    'success' | 'warning' | 'error'
  >('success')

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
        setError(
          cause instanceof Error
            ? cause.message
            : 'Unable to load dashboard',
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })

    return () => controller.abort()
  }, [refresh])

  function reload() {
    setLoading(true)
    setRefresh((value) => value + 1)
  }

  function navigate(next: View) {
    setView(next)
    setSearch('')
    setFilter('all')
  }

  async function processWaiver(id: string, action: Action) {
    setBusy(id)
    setNotice(null)

    try {
      if (action === 'reconcile') {
        const result = await reconcileWaiver(id)

        setNoticeTone(
          result.status === 'matched' ? 'success' : 'warning',
        )
        const candidates = result.candidate_ids.join(', ') || 'None'

        setNotice(
          `${id}: ${result.status}. ${result.reason} ` +
          `Candidates: ${candidates}.`,
        )
      } else {
        const result = await synchronizeWaiver(id)

        setNoticeTone(
          result.status === 'synced'
            ? 'success'
            : result.status === 'failed'
              ? 'error' : 'warning',
        )

        setNotice(
          `${id}: ${statusLabels[result.status]}. ` +
          (result.error_message ?? 'Synchronization successful.'),
        )

        reload()
      }
    } catch (cause) {
      setNoticeTone('error')
      setNotice(
        cause instanceof Error
          ? cause.message
          : 'Operation failed.',
      )
    } finally {
      setBusy(null)
    }
  }

  async function resolveManualReview(
    waiverId: string,
    decision: ReviewDecision,
  ) {
    setBusy(waiverId)
    setNotice(null)

    try {
      const result = await resolveReview(waiverId, decision)

      setNoticeTone(
        result.status === 'synced' ? 'success' : 'warning',
      )

      setNotice(
        `${waiverId}: ${statusLabels[result.status]}. ` +
        (result.error_message ?? 'Manual review completed.'),
      )

      reload()
    } catch (cause) {
      setNoticeTone('error')
      setNotice(
        cause instanceof Error
          ? cause.message
          : 'Unable to resolve review.',
      )
    } finally {
      setBusy(null)
    }
  }

  const demoMode = data?.demoMode.enabled ?? false
  const reviews = data?.reviews ?? []
  const reviewDecisions = data?.reviewDecisions ?? []
  const members = data?.members ?? []
  const waivers = data?.waivers ?? []
  const history = data?.history ?? []
  const summary = data?.summary

  const signed = members.filter(
    (member) => member.waiver_signed,
  ).length

  const compliance = members.length
    ? (signed / members.length) * 100
    : 0

  const query = search.trim().toLowerCase()

  const filteredMembers = members.filter((member) => {
    const match = `${member.member_id} ${member.first_name} ${
      member.last_name
    }`.toLowerCase().includes(query)

    return match && (
      filter === 'all' ||
      (filter === 'signed' && member.waiver_signed) ||
      (filter === 'unsigned' && !member.waiver_signed)
    )
  })

  const filteredWaivers = waivers.filter((waiver) =>
    `${waiver.waiver_id} ${waiver.first_name} ${waiver.last_name}`
      .toLowerCase().includes(query),
  )

  const filteredHistory = history.filter((record) =>
    (filter === 'all' || record.status === filter) &&
    `${record.waiver_id} ${record.member_id ?? ''}`
      .toLowerCase().includes(query),
  )

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">G</div>
          <div>
            <strong>GymOperations</strong>
            <small>Operations workspace</small>
          </div>
        </div>

        <nav aria-label="Main navigation">
          {views.map((item) => (
            <button
              key={item}
              className={item === view ? 'nav active' : 'nav'}
              aria-current={item === view ? 'page' : undefined}
              onClick={() => navigate(item)}
            >
              {item}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="connection">
            <span className={`connection-dot ${
              error ? 'disconnected' : ''
            }`} />
            {error ? 'Connection unavailable' :
              loading ? 'Connecting' : 'API connected'}
          </div>
          <small>Synthetic data environment</small>
        </div>
      </aside>

      <main className="workspace">
        <header className="page-header">
          <div>
            <h1>{view}</h1>
            <p>{descriptions[view]}</p>
          </div>

          <button
            className="button secondary"
            onClick={reload}
            disabled={loading || busy !== null}
          >
            {loading ? 'Refreshing…' : 'Refresh data'}
          </button>
        </header>

        {demoMode && (
          <div className="demo-banner" role="status">
            <strong>Public demonstration</strong>
            <span>
              Explore synthetic operational records.
              Data modification is disabled.
            </span>
          </div>
        )}

        {error && (
          <div className="error-banner" role="alert">
            Unable to load dashboard: {error}
          </div>
        )}

        {notice && (
          <div className={`notice ${noticeTone}`} role="status">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)}>
              Dismiss
            </button>
          </div>
        )}

        {!data && loading && (
          <div className="panel empty">Loading operational data…</div>
        )}

        {data && view === 'Overview' && (
          <>
            <div className="metric-grid">
              {[
                ['Total members', members.length],
                ['Waivers received', waivers.length],
                ['Synchronized', summary?.synced ?? 0],
                ['Open reviews', reviews.length],
              ].map(([label, value]) => (
                <section className="metric" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </section>
              ))}
            </div>

            <div className="overview-grid">
              <section className="panel">
                <h2>Waiver compliance</h2>
                <div className="compliance-value">
                  {compliance.toFixed(1)}<span>%</span>
                </div>
                <div
                  className="progress-track"
                  role="progressbar"
                  aria-label="Waiver compliance"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={compliance}
                >
                  <div style={{ width: `${compliance}%` }} />
                </div>
                <div className="legend">
                  <span>{signed} signed</span>
                  <span>{members.length - signed} unsigned</span>
                </div>
              </section>

              <section className="panel">
                <h2>Synchronization outcomes</h2>
                <div className="outcomes">
                  {[
                    ['Successful', summary?.synced ?? 0],
                    ['Duplicates', summary?.duplicate ?? 0],
                    ['Review required', summary?.review_required ?? 0],
                    ['Failed', summary?.failed ?? 0],
                    ['Pending', summary?.pending ?? 0],
                  ].map(([label, value]) => (
                    <div className="outcome" key={label}>
                      <span>{label}</span>
                      <strong>{value}</strong>
                    </div>
                  ))}
                </div>
              </section>
            </div>

            <section className="panel table-panel">
              <div className="panel-header">
                <h2>Recent activity</h2>
                <button
                  className="button secondary"
                  onClick={() => navigate('Audit Log')}
                >
                  View audit log
                </button>
              </div>
              <AuditTable
                records={history.slice(0, 5)}
                decisions={reviewDecisions}
              />
            </section>
          </>
        )}

        {data && view === 'Members' && (
          <section className="panel table-panel">
            <div className="toolbar">
              <input
                aria-label="Search members"
                placeholder="Search name or member ID"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
              <select
                aria-label="Filter waiver status"
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              >
                <option value="all">All members</option>
                <option value="signed">Signed</option>
                <option value="unsigned">Unsigned</option>
              </select>
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Member ID</th>
                    <th>Name</th>
                    <th>Waiver status</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredMembers.map((member) => (
                    <tr key={member.member_id}>
                      <td className="identifier">{member.member_id}</td>
                      <td>
                        {member.first_name} {member.last_name}
                      </td>
                      <td>
                        <Status value={
                          member.waiver_signed ? 'signed' : 'unsigned'
                        } />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!filteredMembers.length && (
                <div className="empty">No matching members.</div>
              )}
            </div>
          </section>
        )}

        {data && view === 'Waivers' && (
          <section className="panel table-panel">
            <div className="toolbar">
              <input
                aria-label="Search waivers"
                placeholder="Search name or waiver ID"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Waiver ID</th>
                    <th>Name</th>
                    <th>Provided member ID</th>
                    <th>Signed at</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredWaivers.map((waiver) => (
                    <tr key={waiver.waiver_id}>
                      <td className="identifier">{waiver.waiver_id}</td>
                      <td>
                        {waiver.first_name} {waiver.last_name}
                      </td>
                      <td>{waiver.provided_member_id ?? '—'}</td>
                      <td>{formatDate(waiver.signed_at)}</td>
                      <td>
                        <div className="actions">
                          <button
                            className="button secondary"
                            disabled={busy !== null || loading || !!error}
                            onClick={() => void processWaiver(
                              waiver.waiver_id, 'reconcile',
                            )}
                          >
                            Reconcile
                          </button>
                          <button
                            className="button primary"
                            disabled={demoMode || busy !== null || loading || !!error}
                            title={demoMode ? 'Read-only demonstration' : undefined}
                            onClick={() => void processWaiver(
                              waiver.waiver_id, 'synchronize',
                            )}
                          >
                            {busy === waiver.waiver_id
                              ? 'Working…' : 'Sync'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!filteredWaivers.length && (
                <div className="empty">No matching waivers.</div>
              )}
            </div>
          </section>
        )}

        {data && view === 'Review Queue' && (
          <ReviewQueue
            reviews={reviews}
            decisions={reviewDecisions}
            members={members}
            disabled={loading || busy !== null || !!error}
            readOnly={demoMode}
            onResolve={(id, decision) =>
              void resolveManualReview(id, decision)
            }
          />
        )}

        {data && view === 'Audit Log' && (
          <section className="panel table-panel">
            <div className="toolbar">
              <input
                aria-label="Search synchronization history"
                placeholder="Search waiver or member ID"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
              <select
                aria-label="Filter synchronization results"
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              >
                <option value="all">All outcomes</option>
                {Object.entries(statusLabels).map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </div>

            <AuditTable
              records={filteredHistory}
              decisions={reviewDecisions}
            />
          </section>
        )}

        <footer>
          GymOperations Lab · Independent software prototype
        </footer>
      </main>
    </div>
  )
}

export default App
