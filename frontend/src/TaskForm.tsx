import { type FormEvent, useState } from 'react'
import { type Plan, type SelectedFile, selectFiles } from './api'
import ChangesPanel from './ChangesPanel'
import PickedFile from './PickedFile'
import PlanPanel from './PlanPanel'

export default function TaskForm({ repoUrl }: { repoUrl: string }) {
  const [task, setTask] = useState('')
  // The task we searched for. The user may edit the box after searching.
  const [searchedTask, setSearchedTask] = useState('')
  // null means we have not asked yet. An empty list means nothing was found.
  const [files, setFiles] = useState<SelectedFile[] | null>(null)
  // We keep the files with the plan, so a late plan for an old search is ignored.
  const [planned, setPlanned] = useState<{
    files: SelectedFile[]
    plan: Plan | null
  } | null>(null)
  const plan = planned && planned.files === files ? planned.plan : null
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setFiles(null)
    setSearchedTask(task.trim())

    try {
      setFiles(await selectFiles(repoUrl, task.trim()))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <section className="pane task-panel">
        <form onSubmit={handleSubmit}>
          <label htmlFor="task">What do you want to change?</label>
          <textarea
            id="task"
            rows={3}
            maxLength={1000}
            placeholder="Example: Add pagination to the user list"
            value={task}
            onChange={(event) => setTask(event.target.value)}
          />
          <button
            type="submit"
            className={files?.length ? 'button-secondary' : undefined}
            disabled={loading || task.trim().length < 5}
          >
            {loading ? 'Finding files...' : 'Find files'}
          </button>
        </form>

        {loading && (
          <p className="subtitle" role="status">
            The AI is reading the file list. This can take up to a minute.
          </p>
        )}

        {error && (
          <p className="error-text" role="alert">
            {error}
          </p>
        )}

        {files?.length === 0 && (
          <p>
            No matching files found. Try describing the task in more detail.
          </p>
        )}

        {files && files.length > 0 && (
          <>
            <h3>Files for this task</h3>
            <ul className="picked-files">
              {files.map((file) => (
                <PickedFile key={file.path} repoUrl={repoUrl} file={file} />
              ))}
            </ul>
            <PlanPanel
              repoUrl={repoUrl}
              task={searchedTask}
              paths={files.map((file) => file.path)}
              plan={plan}
              onPlan={(newPlan) => setPlanned({ files, plan: newPlan })}
            />
          </>
        )}
      </section>

      <section className="pane changes-pane">
        <h2>Code changes</h2>
        {plan && plan.steps.length > 0 ? (
          <ChangesPanel
            repoUrl={repoUrl}
            task={searchedTask}
            steps={plan.steps}
          />
        ) : (
          <p className="empty">
            The suggested code will show here. First find the files, then make a
            plan.
          </p>
        )}
      </section>
    </>
  )
}
