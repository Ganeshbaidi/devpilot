import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import PickedFile from './PickedFile'

const file = { path: 'src/Login.jsx', reason: 'Has the login button' }

beforeEach(() => {
  render(<PickedFile repoUrl="https://github.com/octo/demo" file={file} />)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function clickFile() {
  fireEvent.click(screen.getByRole('button'))
}

describe('PickedFile', () => {
  it('loads the code once, then hides and shows it', async () => {
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(Response.json({ content: 'const a = 1' }))

    clickFile()
    expect(screen.getByRole('status')).toHaveTextContent('Loading code...')
    expect(await screen.findByText('const a = 1')).toBeInTheDocument()

    clickFile()
    expect(screen.queryByText('const a = 1')).not.toBeInTheDocument()

    clickFile()
    expect(screen.getByText('const a = 1')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('shows the error sent by the backend', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({ detail: 'File is too large.' }, { status: 413 }),
    )
    clickFile()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'File is too large.',
    )
  })
})
