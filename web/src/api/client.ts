/**
 * 后端 API 客户端（M1 · 只读）。
 *
 * 契约真相源：docs/m1-feature-spec.md 的接口规格表。
 * 一切写动词不在本模块出现——M1 是只读里程碑。
 */

const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://127.0.0.1:8765'

export type IndexState = 'ok' | 'bm25-only' | 'stale' | 'rebuilding' | 'unavailable'
export type MemorySource = 'standard' | 'native'
export type MemoryChannel = 'manual' | 'session-end' | 'import' | 'ai-draft'

export interface ProjectItem {
  slug: string
  label: string
  active: number
  archived: number
  trashed: number
  native: number
  index_state: IndexState
  last_write_at: string | null
}

export interface ProjectListResponse {
  items: ProjectItem[]
  total: number
  data_root: string
}

export interface MemoryItem {
  id: string
  project: string
  title: string
  source: MemorySource
  channel: MemoryChannel
  type: string
  tags: string[]
  archived: boolean
  created_at: string
  updated_at: string
  score?: number
  via?: string[]
}

export interface MemoryListResponse {
  project: string
  mode: 'list' | 'search'
  items: MemoryItem[]
  total: number
  index_state: IndexState
  search_index_state: IndexState | null
}

export interface MemoryDetail {
  id: string
  project: string
  title: string
  source: MemorySource
  channel: MemoryChannel
  type: string
  body: string
  tags: string[]
  archived: boolean
  created_at: string
  updated_at: string
  file_path: string | null
}

export interface StatsResponse {
  project: string
  active: number
  archived: number
  trashed: number
  native: number
  last_write_at: string | null
  index_state: IndexState
}

/** 后端统一错误体：{"detail": {"code": ..., "message": ...}} 或 {"detail": "..."} */
export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, init)
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', '无法连接后端服务（127.0.0.1:8765），请确认它已启动')
  }

  if (!response.ok) {
    let code = 'HTTP_ERROR'
    let message = `请求失败（HTTP ${response.status}）`
    try {
      const body = await response.json()
      const detail = body?.detail
      if (detail && typeof detail === 'object') {
        code = detail.code ?? code
        message = detail.message ?? message
      } else if (typeof detail === 'string') {
        message = detail
      }
    } catch {
      /* 响应体不是 JSON，保留默认文案 */
    }
    throw new ApiError(response.status, code, message)
  }

  return (await response.json()) as T
}

export const api = {
  projects: () => request<ProjectListResponse>('/api/projects'),

  stats: (slug: string) => request<StatsResponse>(`/api/projects/${encodeURIComponent(slug)}/stats`),

  memories: (slug: string, params: { query?: string; source?: string; channel?: string }) => {
    const search = new URLSearchParams()
    if (params.query) search.set('query', params.query)
    if (params.source) search.set('source', params.source)
    if (params.channel) search.set('channel', params.channel)
    const qs = search.toString()
    return request<MemoryListResponse>(
      `/api/projects/${encodeURIComponent(slug)}/memories${qs ? `?${qs}` : ''}`,
    )
  },

  memory: (slug: string, id: string) =>
    request<MemoryDetail>(
      `/api/projects/${encodeURIComponent(slug)}/memories/${encodeURIComponent(id)}`,
    ),
}
