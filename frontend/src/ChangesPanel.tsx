import { useState } from 'react'
import { type CodeChanges, fetchChanges, type PlanStep } from './api'
import DiffView from './DiffView'

type Props = {
  repoUrl: string
  task: string
  steps: PlanStep[]
}

export default function ChangesPanel({ repoUrl, task, steps }: Props) {
  const [result, setResult] = useState<CodeChanges | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleClick() {
    setLoading(true)
    setError('')
    setResult(null)

    try {
      setResult(await fetchChanges(repoUrl, task, steps))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="changes-panel">
      <button type="button" onClick={handleClick} disabled={loading}>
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
          <h3>Suggested changes</h3>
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
        </>
      )}
    </div>
  )
}
