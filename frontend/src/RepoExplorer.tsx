import { type FormEvent, useMemo, useState } from 'react'
import { fetchRepoTree, type RepoTree } from './api'
import { buildTree } from './buildTree'
import FileTree from './FileTree'
import TaskForm from './TaskForm'

export default function RepoExplorer() {
  const [repoUrl, setRepoUrl] = useState('')
  const [tree, setTree] = useState<RepoTree | null>(null)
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
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="explorer">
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
        <button type="submit" disabled={loading}>
          {loading ? 'Loading files...' : 'Load files'}
        </button>
      </form>

      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}

      {tree && (
        <div className="tree-panel">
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
          <TaskForm repoUrl={`https://github.com/${tree.owner}/${tree.repo}`} />

          <h3>All files</h3>
          {nodes.length > 0 ? (
            <FileTree nodes={nodes} />
          ) : (
            <p>No code files found in this repo.</p>
          )}
        </div>
      )}
    </section>
  )
}
