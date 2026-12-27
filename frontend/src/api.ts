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

export type SelectedFile = {
  path: string
  reason: string
}

export type PlanStep = {
  path: string
  action: 'edit' | 'create'
  change: string
}

export type Plan = {
  summary: string
  steps: PlanStep[]
  skipped_files: string[]
  extra_files: string[]
}

export type CodeChanges = {
  changes: { path: string; diff: string }[]
  unchanged_files: string[]
}

// What we send when the user rejects a suggestion.
export type Rejection = {
  reason: string
  patch: string
}

// Sends data to our backend and returns its reply, or throws a readable error.
async function postJson(path: string, data: object) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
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

export function fetchRepoTree(repoUrl: string): Promise<RepoTree> {
  return postJson('/api/repo/tree', { repo_url: repoUrl })
}

export async function selectFiles(
  repoUrl: string,
  task: string,
): Promise<SelectedFile[]> {
  const result = await postJson('/api/repo/select-files', {
    repo_url: repoUrl,
    task,
  })
  return result.files
}

export async function fetchFileContent(
  repoUrl: string,
  path: string,
): Promise<string> {
  const result = await postJson('/api/repo/file', { repo_url: repoUrl, path })
  return result.content
}

export function fetchPlan(
  repoUrl: string,
  task: string,
  paths: string[],
): Promise<Plan> {
  return postJson('/api/repo/plan', { repo_url: repoUrl, task, paths })
}

export function fetchChanges(
  repoUrl: string,
  task: string,
  steps: PlanStep[],
  rejected?: Rejection,
): Promise<CodeChanges> {
  return postJson('/api/repo/changes', {
    repo_url: repoUrl,
    task,
    steps,
    feedback: rejected?.reason,
    previous_patch: rejected?.patch,
  })
}
