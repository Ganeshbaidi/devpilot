import { type FormEvent, useState } from 'react'
import { downloadFile } from './downloadFile'

const PATCH_NAME = 'devpilot.patch'

type Props = {
  patch: string
  loading: boolean
  onReject: (reason: string) => void
}

export default function ReviewPanel({ patch, loading, onReject }: Props) {
  const [decision, setDecision] = useState<'none' | 'approved' | 'rejected'>(
    'none',
  )
  const [reason, setReason] = useState('')

  function handleApprove() {
    downloadFile(PATCH_NAME, patch)
    setDecision('approved')
  }

  function handleReject(event: FormEvent) {
    event.preventDefault()
    onReject(reason.trim())
  }

  return (
    <div className="review-panel">
      <div className="review-buttons">
        <button type="button" onClick={handleApprove} disabled={loading}>
          Approve and download
        </button>
        <button
          type="button"
          className="button-secondary"
          onClick={() => setDecision('rejected')}
          disabled={loading}
        >
          Reject
        </button>
      </div>

      {decision === 'approved' && (
        <p role="status">
          Downloaded <code>{PATCH_NAME}</code>. Move it to your project folder
          and run <code>git apply {PATCH_NAME}</code>.
        </p>
      )}

      {decision === 'rejected' && (
        <form onSubmit={handleReject}>
          <label htmlFor="reject-reason">What should be different?</label>
          <textarea
            id="reject-reason"
            rows={2}
            maxLength={1000}
            placeholder="Example: Use the word Reset, not Clear"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
          />
          <button type="submit" disabled={loading || reason.trim().length < 3}>
            {loading ? 'Trying again...' : 'Try again'}
          </button>
        </form>
      )}
    </div>
  )
}
