import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import TaskForm from './TaskForm'

const repoUrl = 'https://github.com/octo/demo'

beforeEach(() => {
  render(<TaskForm repoUrl={repoUrl} />)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function mockReply(body: object, status = 200) {
  return vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(Response.json(body, { status }))
}

function submitTask(task: string) {
  fireEvent.change(screen.getByLabelText('What do you want to change?'), {
    target: { value: task },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Find files' }))
}

describe('TaskForm', () => {
  it('keeps the button off until a task is typed', () => {
    expect(screen.getByRole('button', { name: 'Find files' })).toBeDisabled()
  })

  it('shows the chosen files and reasons', async () => {
    const fetchMock = mockReply({
      files: [{ path: 'src/Login.jsx', reason: 'Has the login button' }],
    })
    submitTask('Fix the login button')

    expect(
      screen.getByRole('button', { name: 'Finding files...' }),
    ).toBeDisabled()
    expect(await screen.findByText('src/Login.jsx')).toBeInTheDocument()
    expect(screen.getByText('Has the login button')).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][1]?.body).toBe(
      JSON.stringify({ repo_url: repoUrl, task: 'Fix the login button' }),
    )
  })

  it('shows a message when no files match', async () => {
    mockReply({ files: [] })
    submitTask('Fix the login button')
    expect(await screen.findByText(/No matching files/)).toBeInTheDocument()
  })

  it('shows the error sent by the backend', async () => {
    mockReply({ detail: 'The AI is busy.' }, 502)
    submitTask('Fix the login button')
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The AI is busy.',
    )
  })
})
