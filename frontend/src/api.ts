export const API_BASE_URL =
  import.meta.env.VITE_API_URL || 'http://localhost:8000'

export type RepoTree = {
  owner: string
  repo: string
  branch: string
  files: string[]
  total_files: number
  truncated: boolean
}

export async function fetchRepoTree(repoUrl: string): Promise<RepoTree> {
  const response = await fetch(`${API_BASE_URL}/api/repo/tree`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ repo_url: repoUrl }),
  })

  if (!response.ok) {
    // Our backend sends a readable message in "detail" for known errors.
    const body = await response.json().catch(() => null)
    const message =
      typeof body?.detail === 'string'
        ? body.detail
        : `Request failed (HTTP ${response.status})`
    throw new Error(message)
  }

  return response.json()
}
