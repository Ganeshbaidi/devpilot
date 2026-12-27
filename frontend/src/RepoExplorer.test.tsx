import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import RepoExplorer from './RepoExplorer'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function submitUrl(url: string) {
  fireEvent.change(screen.getByLabelText('GitHub repository URL'), {
    target: { value: url },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Load files' }))
}

describe('RepoExplorer', () => {
  it('shows a loading state, then the file tree', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({
        owner: 'octo',
        repo: 'demo',
        branch: 'main',
        files: ['README.md', 'src/App.jsx'],
        total_files: 2,
        truncated: false,
      }),
    )
    render(<RepoExplorer />)
    submitUrl('https://github.com/octo/demo')

    expect(
      screen.getByRole('button', { name: 'Loading files...' }),
    ).toBeDisabled()
    expect(await screen.findByText('octo/demo')).toBeInTheDocument()
    expect(screen.getByText('src')).toBeInTheDocument()
    expect(screen.getByText('App.jsx')).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][1]?.body).toBe(
      JSON.stringify({ repo_url: 'https://github.com/octo/demo' }),
    )
  })

  it('shows the error message sent by the backend', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({ detail: 'Repository not found.' }, { status: 404 }),
    )
    render(<RepoExplorer />)
    submitUrl('https://github.com/octo/missing')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Repository not found.',
    )
    expect(screen.getByRole('button', { name: 'Load files' })).toBeEnabled()
  })
})
