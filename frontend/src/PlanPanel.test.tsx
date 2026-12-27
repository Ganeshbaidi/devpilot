import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Plan } from './api'
import PlanPanel from './PlanPanel'

const repoUrl = 'https://github.com/octo/demo'
const task = 'Fix the login button'
const paths = ['src/Login.jsx']

// PlanPanel gets the plan from its parent, so the test needs a small parent.
function Parent() {
  const [plan, setPlan] = useState<Plan | null>(null)
  return (
    <PlanPanel
      repoUrl={repoUrl}
      task={task}
      paths={paths}
      plan={plan}
      onPlan={setPlan}
    />
  )
}

beforeEach(() => {
  render(<Parent />)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function clickMakePlan() {
  fireEvent.click(screen.getByRole('button', { name: 'Make plan' }))
}

describe('PlanPanel', () => {
  it('sends the task and files, then shows the plan', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({
        summary: 'Fix the click handler.',
        steps: [
          { path: 'src/Login.jsx', action: 'edit', change: 'Call onLogin' },
          { path: 'src/new.js', action: 'create', change: 'Add a helper' },
        ],
        skipped_files: ['big.js'],
        extra_files: ['src/extra.js'],
      }),
    )
    clickMakePlan()

    expect(
      screen.getByRole('button', { name: 'Making a plan...' }),
    ).toBeDisabled()
    expect(
      await screen.findByText('Fix the click handler.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Call onLogin')).toBeInTheDocument()
    expect(screen.getByText(/new file/)).toBeInTheDocument()
    expect(screen.getByText(/big\.js/)).toBeInTheDocument()
    expect(screen.getByText('Also read: src/extra.js')).toBeInTheDocument()
    expect(fetchMock.mock.calls[0][1]?.body).toBe(
      JSON.stringify({ repo_url: repoUrl, task, paths }),
    )
  })

  it('shows the error sent by the backend', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      Response.json({ detail: 'The AI is busy.' }, { status: 502 }),
    )
    clickMakePlan()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The AI is busy.',
    )
  })
})
