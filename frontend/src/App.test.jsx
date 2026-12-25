import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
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
})
