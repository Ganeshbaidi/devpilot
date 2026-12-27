import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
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

  it('opens the code changes step after a plan, and closes it on a new search', async () => {
    mockReply({ files: [{ path: 'src/a.js', reason: 'Main file' }] })
    submitTask('Fix the login button')
    const makePlan = await screen.findByRole('button', { name: 'Make plan' })
    expect(
      screen.getByText(/suggested code will show here/),
    ).toBeInTheDocument()

    mockReply({
      summary: 'Rename a.',
      steps: [{ path: 'src/a.js', action: 'edit', change: 'Rename a' }],
      skipped_files: [],
      extra_files: [],
    })
    fireEvent.click(makePlan)
    expect(
      await screen.findByRole('button', { name: 'Suggest changes' }),
    ).toBeEnabled()

    mockReply({ files: [] })
    submitTask('Another task')
    expect(
      screen.queryByRole('button', { name: 'Suggest changes' }),
    ).not.toBeInTheDocument()
    expect(await screen.findByText(/No matching files/)).toBeInTheDocument()
  })

  it('ignores a late plan for an old search', async () => {
    mockReply({ files: [{ path: 'src/a.js', reason: 'Main file' }] })
    submitTask('Fix the login button')
    const makePlan = await screen.findByRole('button', { name: 'Make plan' })

    let sendPlan: (reply: Response) => void = () => {}
    vi.spyOn(globalThis, 'fetch').mockReturnValueOnce(
      new Promise((resolve) => {
        sendPlan = resolve
      }),
    )
    fireEvent.click(makePlan)

    mockReply({ files: [{ path: 'src/b.js', reason: 'Other file' }] })
    submitTask('Another task')
    await screen.findByText('src/b.js')

    await act(async () => {
      sendPlan(
        Response.json({
          summary: 'Old plan',
          steps: [{ path: 'src/a.js', action: 'edit', change: 'Rename a' }],
          skipped_files: [],
          extra_files: [],
        }),
      )
      await new Promise((resolve) => setTimeout(resolve, 20))
    })
    expect(screen.queryByText('Old plan')).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Suggest changes' }),
    ).not.toBeInTheDocument()
  })
})
