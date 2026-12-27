import { useState } from 'react'
import { fetchPlan, type Plan } from './api'

type Props = {
  repoUrl: string
  task: string
  paths: string[]
  plan: Plan | null
  onPlan: (plan: Plan | null) => void
}

export default function PlanPanel({
  repoUrl,
  task,
  paths,
  plan,
  onPlan,
}: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleClick() {
    setLoading(true)
    setError('')
    onPlan(null)

    try {
      onPlan(await fetchPlan(repoUrl, task, paths))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="plan-panel">
      <button
        type="button"
        className={plan ? 'button-secondary' : undefined}
        onClick={handleClick}
        disabled={loading}
      >
        {loading ? 'Making a plan...' : 'Make plan'}
      </button>

      {loading && (
        <p className="subtitle" role="status">
          The AI is reading the code. This can take up to a minute.
        </p>
      )}

      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}

      {plan && (
        <>
          <h3>Plan</h3>
          <p>{plan.summary}</p>
          <ol className="plan-steps">
            {plan.steps.map((step) => (
              <li key={`${step.path}: ${step.change}`}>
                <code>{step.path}</code>
                {step.action === 'create' && ' (new file)'}
                <p>{step.change}</p>
              </li>
            ))}
          </ol>
          {plan.steps.length === 0 && (
            <p>
              Try describing the task in more detail, then find files again.
            </p>
          )}
          {plan.extra_files.length > 0 && (
            <p className="subtitle">Also read: {plan.extra_files.join(', ')}</p>
          )}
          {plan.skipped_files.length > 0 && (
            <p className="subtitle">
              Not read (missing, too large or not text):{' '}
              {plan.skipped_files.join(', ')}
            </p>
          )}
        </>
      )}
    </div>
  )
}
