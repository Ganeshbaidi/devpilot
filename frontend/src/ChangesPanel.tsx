import { useState } from 'react'
import {
  type CodeChanges,
  fetchChanges,
  type PlanStep,
  type Rejection,
} from './api'
import DiffView from './DiffView'
import ReviewPanel from './ReviewPanel'

type Props = {
  repoUrl: string
  task: string
  steps: PlanStep[]
}

export default function ChangesPanel({ repoUrl, task, steps }: Props) {
  const [result, setResult] = useState<CodeChanges | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const patch = result?.changes.map((change) => change.diff).join('') ?? ''

  async function loadChanges(rejected?: Rejection) {
    setLoading(true)
    setError('')

    // The old suggestion stays on screen until a new one arrives.
    try {
      setResult(await fetchChanges(repoUrl, task, steps, rejected))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="changes-panel">
      <button
        type="button"
        className={result ? 'button-secondary' : undefined}
        onClick={() => loadChanges()}
        disabled={loading}
      >
        {loading ? 'Writing code...' : 'Suggest changes'}
      </button>

      {loading && (
        <p className="subtitle" role="status">
          The AI is writing the changes. This can take a minute or two.
        </p>
      )}

      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}

      {result && (
        <>
          <p className="subtitle">
            These are only suggestions. Nothing in the repo has changed.
          </p>
          {result.changes.map((change) => (
            <DiffView key={change.path} path={change.path} diff={change.diff} />
          ))}
          {result.unchanged_files.length > 0 && (
            <p className="subtitle">
              In the plan, but not changed: {result.unchanged_files.join(', ')}
            </p>
          )}
          {/* A new patch means a new key, so the review starts fresh. */}
          <ReviewPanel
            key={patch}
            patch={patch}
            loading={loading}
            onReject={(reason) => loadChanges({ reason, patch })}
          />
        </>
      )}
    </div>
  )
}
