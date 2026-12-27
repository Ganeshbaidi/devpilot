import { useState } from 'react'
import { fetchFileContent, type SelectedFile } from './api'

type Props = {
  repoUrl: string
  file: SelectedFile
}

export default function PickedFile({ repoUrl, file }: Props) {
  const [open, setOpen] = useState(false)
  // null means the code has not been loaded yet. A file can also be empty: ''.
  const [content, setContent] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleToggle() {
    const willOpen = !open
    setOpen(willOpen)
    // Load the code only the first time the file is opened.
    if (!willOpen || content !== null || loading) return

    setLoading(true)
    setError('')
    try {
      setContent(await fetchFileContent(repoUrl, file.path))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <li>
      <button
        type="button"
        className="file-toggle"
        aria-expanded={open}
        onClick={handleToggle}
      >
        <code>{file.path}</code>
        <span>{open ? 'Hide code' : 'Show code'}</span>
      </button>
      <p>{file.reason}</p>

      {open && loading && <p role="status">Loading code...</p>}
      {open && error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
      {open && content !== null && (
        <pre className="file-code">
          <code>{content || '(This file is empty)'}</code>
        </pre>
      )}
    </li>
  )
}
