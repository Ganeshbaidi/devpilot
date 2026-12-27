import { type FormEvent, useMemo, useState } from 'react'
import { fetchRepoTree, type RepoTree } from './api'
import { buildTree } from './buildTree'
import ExampleChange from './ExampleChange'
import FileTree from './FileTree'
import TaskForm from './TaskForm'

export default function RepoExplorer() {
  const [repoUrl, setRepoUrl] = useState('')
  const [tree, setTree] = useState<RepoTree | null>(null)
  // Stays true after the first repo loads, so the start page never comes back.
  const [opened, setOpened] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const nodes = useMemo(() => buildTree(tree?.files ?? []), [tree])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setTree(null)

    try {
      setTree(await fetchRepoTree(repoUrl.trim()))
      setOpened(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={opened ? 'explorer' : 'explorer start'}>
      <section className="repo-bar">
        {!opened && (
          <>
            <h2>Describe a change. Review the code before you use it.</h2>
            <p className="lead">
              Paste a public GitHub repo. DevPilot finds the right files, writes
              a plan and suggests the code. You approve or reject it.
            </p>
          </>
        )}
        <form onSubmit={handleSubmit}>
          <label htmlFor="repo-url">GitHub repository URL</label>
          <input
            id="repo-url"
            type="url"
            required
            placeholder="https://github.com/owner/repo"
            value={repoUrl}
            onChange={(event) => setRepoUrl(event.target.value)}
          />
          <button
            type="submit"
            className={tree ? 'button-secondary' : undefined}
            disabled={loading}
          >
            {loading ? 'Loading files...' : 'Load files'}
          </button>
        </form>
        {error && (
          <p className="error-text" role="alert">
            {error}
          </p>
        )}
      </section>

      {!opened && <ExampleChange />}

      {tree && (
        <div className="workspace">
          <aside className="pane tree-pane">
            <h2>
              {tree.owner}/{tree.repo}
            </h2>
            <p className="subtitle">
              Branch {tree.branch}, {tree.total_files} files
            </p>
            {tree.truncated && (
              <p className="subtitle">
                This repo is large, so only some of its files are shown.
              </p>
            )}
            {nodes.length > 0 ? (
              <FileTree nodes={nodes} />
            ) : (
              <p>No code files found in this repo.</p>
            )}
          </aside>
          <TaskForm repoUrl={`https://github.com/${tree.owner}/${tree.repo}`} />
        </div>
      )}
    </div>
  )
}
