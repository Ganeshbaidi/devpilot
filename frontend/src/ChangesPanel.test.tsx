import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { PlanStep } from './api'
import ChangesPanel from './ChangesPanel'
import * as downloads from './downloadFile'

const repoUrl = 'https://github.com/octo/demo'
const task = 'Rename a'
const steps: PlanStep[] = [
  { path: 'src/a.js', action: 'edit', change: 'Rename a to b' },
]
const diff = `diff --git a/src/a.js b/src/a.js
--- a/src/a.js
+++ b/src/a.js
@@ -1,2 +1,2 @@
-const a = 1
+const b = 1
 done
`

beforeEach(() => {
  render(<ChangesPanel repoUrl={repoUrl} task={task} steps={steps} />)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function clickSuggest() {
  fireEvent.click(screen.getByRole('button', { name: 'Suggest changes' }))
}

describe('ChangesPanel', () => {
  it('sends the plan and shows added and removed lines', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({
        changes: [{ path: 'src/a.js', diff }],
        unchanged_files: ['src/c.js'],
      }),
    )
    clickSuggest()

    expect(
      screen.getByRole('button', { name: 'Writing code...' }),
    ).toBeDisabled()
    expect(await screen.findByText('+const b = 1')).toHaveClass('diff-added')
    expect(screen.getByText('-const a = 1')).toHaveClass('diff-removed')
    expect(screen.getByText('done')).not.toHaveAttribute('class')
    expect(screen.queryByText(/diff --git/)).not.toBeInTheDocument()
    expect(screen.getByText(/src\/c\.js/)).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][1]?.body).toBe(
      JSON.stringify({ repo_url: repoUrl, task, steps }),
    )
  })

  it('shows the error sent by the backend', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({ detail: 'The AI is busy.' }, { status: 502 }),
    )
    clickSuggest()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The AI is busy.',
    )
  })

  it('downloads the patch when approved', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({
        changes: [
          { path: 'src/a.js', diff },
          { path: 'src/b.js', diff: 'second diff' },
        ],
        unchanged_files: [],
      }),
    )
    const download = vi
      .spyOn(downloads, 'downloadFile')
      .mockImplementation(() => {})
    clickSuggest()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Approve and download' }),
    )

    expect(download).toHaveBeenCalledWith(
      'devpilot.patch',
      `${diff}second diff`,
    )
    expect(screen.getByText(/git apply/)).toBeInTheDocument()
  })

  it('sends the reason when rejected and shows the new suggestion', async () => {
    const newDiff = diff.replace('const b', 'const c')
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        Response.json({
          changes: [{ path: 'src/a.js', diff }],
          unchanged_files: [],
        }),
      )
      .mockResolvedValueOnce(
        Response.json({
          changes: [{ path: 'src/a.js', diff: newDiff }],
          unchanged_files: [],
        }),
      )
    clickSuggest()
    fireEvent.click(await screen.findByRole('button', { name: 'Reject' }))
    fireEvent.change(screen.getByLabelText('What should be different?'), {
      target: { value: 'Use c' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    expect(await screen.findByText('+const c = 1')).toBeInTheDocument()
    expect(screen.queryByText('+const b = 1')).not.toBeInTheDocument()
    expect(
      screen.queryByLabelText('What should be different?'),
    ).not.toBeInTheDocument()
    const body = JSON.parse(String(fetchMock.mock.calls[1][1]?.body))
    expect(body).toMatchObject({ feedback: 'Use c', previous_patch: diff })
  })
})
