import { useEffect, useState } from 'react'
import { api, ApiError, type ProjectItem } from '../api/client'

interface SidebarProps {
  projects: ProjectItem[]
  activeSlug: string | null
  tab: 'overview' | 'memory'
  loading: boolean
  onSelectProject: (slug: string) => void
  onSelectTab: (tab: 'overview' | 'memory') => void
}

/**
 * 左侧栏：品牌 + 当前项目上下文 + 域导航。
 *
 * 项目上下文是全局状态（DR-UI-001 约束 5「项目上下文一致」）——
 * 切换项目后列表、统计、详情必须全部跟随，不允许有静默不跟随的面板。
 */
export function Sidebar({
  projects,
  activeSlug,
  tab,
  loading,
  onSelectProject,
  onSelectTab,
}: SidebarProps) {
  // 派生而非 state：加载完成、列表变空时提示自动消失，不会残留
  const projectWarning = !loading && projects.length === 0 ? '后端未连接或数据根为空' : null

  const active = projects.find((p) => p.slug === activeSlug) ?? null

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand__mark">AH</span>
        <span>
          <div className="brand__name">AgentHub</div>
          <div className="brand__sub">Claude Code 资产工作台</div>
        </span>
      </div>

      <div className="field">
        <span className="field__title">当前项目</span>
        <select
          className="select"
          value={activeSlug ?? ''}
          onChange={(e) => onSelectProject(e.target.value)}
          aria-label="当前项目"
        >
          {projects.length === 0 && <option value="">{loading ? '加载中…' : '（无可用项目）'}</option>}
          {projects.map((p) => (
            <option key={p.slug} value={p.slug}>
              {p.label}
            </option>
          ))}
        </select>
        {projectWarning && <span className="brand__sub">{projectWarning}</span>}
      </div>

      <div className="field">
        <span className="field__title">工作空间</span>
        <nav className="nav">
          <button
            type="button"
            className="nav__item"
            aria-current={tab === 'overview' ? 'page' : undefined}
            onClick={() => onSelectTab('overview')}
          >
            <span>总览</span>
          </button>
          <button
            type="button"
            className="nav__item"
            aria-current={tab === 'memory' ? 'page' : undefined}
            onClick={() => onSelectTab('memory')}
          >
            <span>记忆系统</span>
            <span className="nav__count">{active ? active.active : '—'}</span>
          </button>
          <button type="button" className="nav__item" disabled title="S 系列里程碑接入">
            <span>Skill 资产</span>
            <span className="nav__count">—</span>
          </button>
          <button type="button" className="nav__item" disabled title="A 系列里程碑接入">
            <span>Agent 配置</span>
            <span className="nav__count">—</span>
          </button>
          <button type="button" className="nav__item" disabled title="A 系列里程碑接入">
            <span>模型字典</span>
            <span className="nav__count">—</span>
          </button>
        </nav>
      </div>

      <div className="sidebar__foot">
        <span>M1 · 只读里程碑</span>
        <span>后端 127.0.0.1:8765</span>
        <span>无写入口</span>
      </div>
    </aside>
  )
}

/** 首屏拉项目列表，失败时如实提示而不是静默空列表。 */
export function useProjects() {
  const [projects, setProjects] = useState<ProjectItem[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    api
      .projects()
      .then((res) => {
        if (cancelled) return
        setProjects(res.items)
        setError(null)
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setError(err instanceof ApiError ? err.message : '项目列表加载失败')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return { projects, error, loading }
}
