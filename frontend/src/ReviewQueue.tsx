import { useState } from 'react'
import type {
  Member,
  ReviewAudit,
  ReviewDecision,
  ReviewItem,
} from './api'

interface ReviewQueueProps {
  reviews: ReviewItem[]
  decisions: ReviewAudit[]
  members: Member[]
  disabled: boolean
  readOnly: boolean
  onResolve: (
    waiverId: string,
    decision: ReviewDecision,
  ) => void
}

function ReviewForm({
  review,
  signedIds,
  disabled,
  onResolve,
}: {
  review: ReviewItem
  signedIds: Set<string>
  disabled: boolean
  onResolve: ReviewQueueProps['onResolve']
}) {
  const [selected, setSelected] = useState('')
  const [verified, setVerified] = useState(false)
  const [reason, setReason] = useState('')

  const waiver = review.waiver

  const validCandidate = review.candidates.some(
    (candidate) =>
      candidate.member_id === selected &&
      !candidate.waiver_signed &&
      !signedIds.has(candidate.member_id),
  )

  const canSubmit =
    validCandidate &&
    verified &&
    reason.trim().length >= 10 &&
    reason.trim().length <= 500 &&
    !disabled

  return (
    <section className="panel review-detail">
      <div className="review-heading">
        <h2>Review {waiver.waiver_id}</h2>
        <span className="status-pill review_required">
          <span className="status-dot" />
          Needs review
        </span>
      </div>

      <div className="review-warning">
        {review.reason}
        <p>
          Independently verify the member's identity before
          selecting a candidate.
        </p>
      </div>

      <div className="submitted-identity">
        <h3>Submitted waiver</h3>
        <strong>
          {waiver.first_name} {waiver.last_name}
        </strong>
        <dl>
          <dt>Email</dt>
          <dd>{waiver.email ?? 'Not provided'}</dd>

          <dt>Date of birth</dt>
          <dd>{waiver.date_of_birth ?? 'Not provided'}</dd>

          <dt>Provided member ID</dt>
          <dd>{waiver.member_id ?? 'Not provided'}</dd>
        </dl>
      </div>

      <form
        className="review-form"
        onSubmit={(event) => {
          event.preventDefault()

          if (!canSubmit) return

          onResolve(waiver.waiver_id, {
            member_id: selected,
            identity_verified: true,
            reason: reason.trim(),
          })
        }}
      >
        <fieldset className="candidate-fieldset">
          <legend>Potential member matches</legend>

          {!review.candidates.length && (
            <p>No eligible matching candidates were found.</p>
          )}

          <div className="candidate-grid">
            {review.candidates.map((candidate) => {
              const alreadySigned =
                candidate.waiver_signed ||
                signedIds.has(candidate.member_id)

              return (
                <label
                  key={candidate.member_id}
                  className={`candidate-card ${
                    selected === candidate.member_id
                      ? 'selected' : ''
                  } ${alreadySigned ? 'unavailable' : ''}`}
                >
                  <div className="candidate-top">
                    <span className="identifier">
                      {candidate.member_id}
                    </span>

                    <input
                      type="radio"
                      name="review-candidate"
                      value={candidate.member_id}
                      checked={selected === candidate.member_id}
                      disabled={disabled || alreadySigned}
                      onChange={() =>
                        setSelected(candidate.member_id)
                      }
                    />
                  </div>

                  <strong>
                    {candidate.first_name} {candidate.last_name}
                  </strong>

                  <span className="muted">
                    {candidate.email ?? 'Email unavailable'}
                  </span>

                  <span className="muted">
                    {candidate.date_of_birth ?? 'DOB unavailable'}
                  </span>

                  {alreadySigned && (
                    <span className="status-pill signed">
                      Already signed
                    </span>
                  )}
                </label>
              )
            })}
          </div>
        </fieldset>

        <label className="review-label" htmlFor="review-reason">
          Verification explanation
        </label>

        <textarea
          id="review-reason"
          value={reason}
          minLength={10}
          maxLength={500}
          rows={4}
          disabled={disabled}
          placeholder="Describe how the member's identity was verified."
          onChange={(event) => setReason(event.target.value)}
          required
        />

        <div className="character-count">
          {reason.length}/500
        </div>

        <label className="verification-check">
          <input
            type="checkbox"
            checked={verified}
            disabled={disabled}
            onChange={(event) =>
              setVerified(event.target.checked)
            }
          />
          <span>
            I have independently verified the selected member's
            identity.
          </span>
        </label>

        <button
          className="button primary resolve-button"
          type="submit"
          disabled={!canSubmit}
        >
          {disabled
              ? 'Resolution unavailable'
              : 'Resolve and synchronize'}
        </button>
      </form>
    </section>
  )
}

export default function ReviewQueue({
  reviews,
  decisions,
  members,
  disabled,
  readOnly,
  onResolve,
}: ReviewQueueProps) {
  const [selectedId, setSelectedId] = useState('')

  const selected =
    reviews.find(
      (item) => item.waiver.waiver_id === selectedId,
    ) ?? reviews[0]

  const signedIds = new Set(
    members
      .filter((member) => member.waiver_signed)
      .map((member) => member.member_id),
  )

  return (
    <div className="review-workspace">
      <div className="review-layout">
        <section className="panel review-list">
          <div className="review-heading">
            <h2>Pending reviews</h2>
            <span className="review-count">
              {reviews.length}
            </span>
          </div>

          {!reviews.length && (
            <div className="empty">
              No waivers currently require manual review.
            </div>
          )}

          {reviews.map((item) => (
            <button
              key={item.waiver.waiver_id}
              className={`review-list-item ${
                selected?.waiver.waiver_id ===
                item.waiver.waiver_id ? 'active' : ''
              }`}
              disabled={disabled}
              onClick={() =>
                setSelectedId(item.waiver.waiver_id)
              }
            >
              <span className="identifier">
                {item.waiver.waiver_id}
              </span>

              <strong>
                {item.waiver.first_name}{' '}
                {item.waiver.last_name}
              </strong>

              <span className="muted">{item.reason}</span>

              <span className="candidate-count">
                {item.candidates.length}{' '}
                {item.candidates.length === 1
                  ? 'candidate' : 'candidates'}
              </span>
            </button>
          ))}
        </section>

        {selected ? (
          <ReviewForm
            key={selected.waiver.waiver_id}
            review={selected}
            signedIds={signedIds}
            disabled={disabled || readOnly}
            onResolve={onResolve}
          />
        ) : (
          <section className="panel empty">
            All manual reviews are complete.
          </section>
        )}
      </div>

      <section className="panel table-panel">
        <div className="panel-header">
          <h2>Manual resolution history</h2>
        </div>

        {!decisions.length ? (
          <div className="empty">
            No manual resolutions have been recorded.
          </div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Waiver</th>
                  <th>Member</th>
                  <th>Resolved at</th>
                  <th>Verification explanation</th>
                </tr>
              </thead>
              <tbody>
                {decisions.map((record) => (
                  <tr key={record.sync_id}>
                    <td className="identifier">
                      {record.waiver_id}
                    </td>
                    <td>{record.member_id}</td>
                    <td>
                      {new Date(
                        record.processed_at,
                      ).toLocaleString()}
                    </td>
                    <td className="audit-details">
                      {record.reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}