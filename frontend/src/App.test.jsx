import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.useRealTimers()
})

describe('App', () => {
  it('shows Connected (ok) when backend health succeeds', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ status: 'ok' }),
    })

    render(<App />)

    expect(screen.getByText('DevPilot')).toBeInTheDocument()
    expect(await screen.findByText('Connected (ok)')).toBeInTheDocument()
  })

  it('shows Disconnected when backend health fails', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(
      new Error('Network error'),
    )

    render(<App />)

    expect(await screen.findByText('Disconnected')).toBeInTheDocument()
    expect(screen.getByText(/Network error/)).toBeInTheDocument()
  })

  it('rechecks backend health when clicking Recheck connection', async () => {
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockRejectedValueOnce(new Error('Offline'))
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ status: 'ok' }),
      })

    render(<App />)
    expect(await screen.findByText('Disconnected')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Recheck connection' }))

    expect(await screen.findByText('Connected (ok)')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('explains a slow start, then hides the message', async () => {
    vi.useFakeTimers()
    let reply
    vi.spyOn(globalThis, 'fetch').mockReturnValueOnce(
      new Promise((resolve) => {
        reply = resolve
      }),
    )
    render(<App />)
    expect(screen.queryByText(/waking up/)).not.toBeInTheDocument()

    await act(() => vi.advanceTimersByTimeAsync(3000))
    expect(screen.getByText(/waking up/)).toBeInTheDocument()

    await act(async () => reply(Response.json({ status: 'ok' })))
    expect(screen.getByText('Connected (ok)')).toBeInTheDocument()
    expect(screen.queryByText(/waking up/)).not.toBeInTheDocument()
  })
})
