import { useState } from 'react'
import type {
  Member,
  ReviewAudit,
  ReviewDecision,
  ReviewItem,
  ReviewMember,
  ReviewWaiver,
} from './api'

interface Props {
  reviews: ReviewItem[]
  decisions: ReviewAudit[]
  members: Member[]
  disabled: boolean
  readOnly: boolean
  initialId: string
  onResolve: (waiverId: string, decision: ReviewDecision) => void
}

type Evidence = {
  label: string
  submitted: (waiver: ReviewWaiver) => string | null
  candidate: (member: ReviewMember) => string | null
}
const fields: Evidence[] = [
  { label: 'First name', submitted: (w) => w.first_name, candidate: (m) => m.first_name },
  { label: 'Last name', submitted: (w) => w.last_name, candidate: (m) => m.last_name },
  { label: 'Email', submitted: (w) => w.email, candidate: (m) => m.email },
  { label: 'Date of birth', submitted: (w) => w.date_of_birth, candidate: (m) => m.date_of_birth },
  { label: 'Member ID', submitted: (w) => w.member_id, candidate: (m) => m.member_id },
]

function normalize(value: string | null) {
  return (value ?? '').trim().replace(/\s+/g, ' ').toLowerCase()
}

function evidenceStatus(submitted: string | null, candidate: string | null) {
  if (!normalize(submitted) || !normalize(candidate)) return { type: 'missing', label: 'Missing evidence' }
  return normalize(submitted) === normalize(candidate)
    ? { type: 'match', label: 'Agrees' }
    : { type: 'conflict', label: 'Differs' }
}

function ReviewForm({
  item, signedIds, disabled, readOnly, onResolve,
}: {
  item: ReviewItem
  signedIds: Set<string>
  disabled: boolean
  readOnly: boolean
  onResolve: Props['onResolve']
}) {
  const [selected, setSelected] = useState('')
  const [reason, setReason] = useState('')
  const [verified, setVerified] = useState(false)
  const waiver = item.waiver
  const locked = disabled || readOnly

  function alreadySigned(member: ReviewMember) {
    return member.waiver_signed || signedIds.has(member.member_id)
  }
  const validCandidate = item.candidates.some((member) =>
    member.member_id === selected && !alreadySigned(member),
  )
  const canSubmit = !locked && validCandidate && verified &&
    reason.trim().length >= 10 && reason.trim().length <= 500

  return (
    <section className="review-document">
      <header className="review-document-header">
        <div><span className="identifier">{waiver.waiver_id}</span><h2>{waiver.first_name} {waiver.last_name}</h2></div>
        <span className="status status-review_required">Needs review</span>
      </header>
      <div className="review-warning"><strong>{item.reason}</strong><p>Compare the records below. Confirm identity against an independent source before choosing a member.</p></div>
      <form onSubmit={(event) => {
        event.preventDefault()
        if (!canSubmit) return
        onResolve(waiver.waiver_id, { member_id: selected, identity_verified: true, reason: reason.trim() })
      }}>
        <fieldset className="comparison-fieldset">
          <legend>Compare identity evidence</legend>
          <div className="comparison-key"><span className="evidence-match">Agrees</span><span className="evidence-conflict">Differs</span><span className="evidence-missing">Missing evidence</span></div>
          {!item.candidates.length && <p className="empty">No matching candidates are available. Leave this waiver unresolved.</p>}
          <div className="table-scroll comparison-scroll">
            <table className="comparison-table">
              <thead><tr>
                <th scope="col">Field</th>
                <th scope="col" className="submitted-column">Submitted waiver<br /><span className="identifier">{waiver.waiver_id}</span></th>
                {item.candidates.map((candidate) => (
                  <th scope="col" key={candidate.member_id} className={selected === candidate.member_id ? 'selected-column' : ''}>
                    <label className="candidate-select">
                      <input type="radio" name="candidate" value={candidate.member_id}
                        checked={selected === candidate.member_id} disabled={locked || alreadySigned(candidate)}
                        onChange={() => { setSelected(candidate.member_id); setVerified(false); setReason('') }} />
                      <span><strong>{candidate.member_id}</strong><small>{candidate.first_name} {candidate.last_name}</small></span>
                    </label>
                    {alreadySigned(candidate) && <span className="status status-signed">Already signed</span>}
                  </th>
                ))}
              </tr></thead>
              <tbody>{fields.map((field) => (
                <tr key={field.label}>
                  <th scope="row">{field.label}</th>
                  <td className="submitted-column">{field.submitted(waiver) ?? 'Not supplied'}</td>
                  {item.candidates.map((candidate) => {
                    const value = field.candidate(candidate)
                    const result = evidenceStatus(field.submitted(waiver), value)
                    return <td key={candidate.member_id} className={`evidence-cell ${selected === candidate.member_id ? 'selected-column' : ''}`}>
                      <span>{value ?? 'Not supplied'}</span>
                      <small className={`evidence-${result.type}`}>{result.label}</small>
                    </td>
                  })}
                </tr>
              ))}</tbody>
            </table>
          </div>
        </fieldset>
        <div className="resolution-area">
          <div className="section-heading"><h3>Record your verification</h3><span className="muted">{selected ? `Selected: ${selected}` : 'No member selected'}</span></div>
          {readOnly && <p className="readonly-note">This demonstration allows inspection only. Run locally to resolve waivers.</p>}
          <label htmlFor="review-reason">How did you verify this member?</label>
          <textarea id="review-reason" rows={3} value={reason} minLength={10} maxLength={500}
            disabled={locked} required placeholder="Describe the independent verification performed."
            onChange={(event) => { setReason(event.target.value); setVerified(false) }} />
          <div className="character-count">{reason.length}/500</div>
          <label className="verification-check"><input type="checkbox" checked={verified} disabled={locked}
            onChange={(event) => setVerified(event.target.checked)} /> I independently verified the selected member’s identity.</label>
          <div className="resolution-footer">
            <span className="muted">Leave unresolved if you cannot confirm the identity.</span>
            <button type="submit" className="button primary" disabled={!canSubmit}>
              {readOnly ? 'Read-only demonstration' : disabled ? 'Please wait…' : 'Confirm and sync waiver'}
            </button>
          </div>
        </div>
      </form>
    </section>
  )
}

export default function ReviewQueue({
  reviews, decisions, members, disabled, readOnly, initialId, onResolve,
}: Props) {
  const [activeId, setActiveId] = useState(initialId)
  const selected = reviews.find((item) => item.waiver.waiver_id === activeId) ?? reviews[0]
  const signedIds = new Set(members.filter((member) => member.waiver_signed).map((member) => member.member_id))
  return (
    <div className="review-workspace">
      <div className="review-layout">
        <section className="review-inbox">
          <div className="section-heading"><h2>Waiting for review</h2><span className="count-label">{reviews.length}</span></div>
          {reviews.map((item) => <button key={item.waiver.waiver_id}
            className={`inbox-row ${selected?.waiver.waiver_id === item.waiver.waiver_id ? 'active' : ''}`}
            disabled={disabled} onClick={() => setActiveId(item.waiver.waiver_id)}>
            <span className="identifier">{item.waiver.waiver_id}</span>
            <strong>{item.waiver.first_name} {item.waiver.last_name}</strong>
            <small>{item.reason}</small>
            <span className="muted">{item.candidates.length} {item.candidates.length === 1 ? 'candidate' : 'candidates'}</span>
          </button>)}
          {!reviews.length && <p className="empty">No pending identity reviews.</p>}
        </section>
        {selected ? <ReviewForm key={selected.waiver.waiver_id} item={selected} signedIds={signedIds}
          disabled={disabled} readOnly={readOnly} onResolve={onResolve} /> :
          <div className="work-surface empty">All current manual reviews are complete.</div>}
      </div>
      <section className="work-surface">
        <div className="section-heading"><h2>Previous manual decisions</h2><span className="muted">{decisions.length} recorded</span></div>
        {!decisions.length ? <p className="empty">No manual decisions have been recorded.</p> :
          <div className="table-scroll">
            <table><thead><tr><th>Waiver</th><th>Member</th><th>Resolved</th><th>Verification explanation</th></tr></thead>
              <tbody>{decisions.map((record) => <tr key={record.sync_id}>
                <td className="identifier">{record.waiver_id}</td><td>{record.member_id}</td>
                <td>{new Date(record.processed_at).toLocaleString()}</td><td className="wrap-cell">{record.reason}</td>
              </tr>)}</tbody></table>
          </div>}
      </section>
    </div>
  )
}
