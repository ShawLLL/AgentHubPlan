import { api, ApiError, type ProjectItem } from '../api/client'
import { IndexStateChip } from '../components/badges'
import { useEffect, useMemo, useState } from 'react'

interface OverviewPageProps {
  projects: ProjectItem[]
  activeSlug: string | null
  onSelectProject: (slug: string) => void
}

/**
 * 总览页（M1 占位实现）。
 *
 * 真实数据只覆盖 memory 域——skill-admin / agent-admin 随 S / A 里程碑接入，
 * 对应列显示「—」而不是编造数字。
 */
export function OverviewPage({ projects, activeSlug, onSelectProject }: OverviewPageProps) {
  const [detailError, setDetailError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const totals = useMemo(() => {
    const active = projects.reduce((sum, p) => sum + p.active, 0)
    const native = projects.reduce((sum, p) => sum + p.native, 0)
    const projectsWithMemories = projects.filter((p) => p.active > 0).length
    return { active, native, projectsWithMemories }
  }, [projects])

  // 总览页做一次轻量自检：确认后端可达（避免展示一份看起来正常其实没连上的数据）
  useEffect(() => {
    const probeSlug = activeSlug ?? projects[0]?.slug
    if (!probeSlug) return
    let cancelled = false
    setLoading(true)
    api
      .stats(probeSlug)
      .then(() => {
        if (!cancelled) setDetailError(null)
      })
      .catch((err: unknown) => {
        if (!cancelled) setDetailError(err instanceof ApiError ? err.message : '后端连接异常')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [activeSlug, projects])

  return (
    <>
      <header className="page-header">
        <div>
          <div className="page-header__crumbs">工作空间 / 总览</div>
          <h1 className="page-header__title">工作台总览</h1>
          <p className="page-header__sub">所有项目资产一览。M1 只读，仅 memory 域接入真实数据。</p>
        </div>
      </header>

      <div className="overview">
        {detailError && (
          <div className="banner banner--danger" style={{ marginBottom: 14 }}>
            <span className="banner__title">后端未连接</span>
            <span>{detailError}</span>
          </div>
        )}

        <div className="stat-grid">
          <div className="stat">
            <div className="stat__label">
              <span className="badge badge--cat-memory">记忆</span>
              <span>活跃条目</span>
            </div>
            <div className="stat__value">{loading ? '…' : totals.active}</div>
            <div className="stat__hint">跨 {projects.length} 个项目合计</div>
          </div>
          <div className="stat">
            <div className="stat__label">
              <span className="badge badge--cat-memory-outline">原生</span>
              <span>原生区条目</span>
            </div>
            <div className="stat__value">{loading ? '…' : totals.native}</div>
            <div className="stat__hint">Claude Code 自动写入</div>
          </div>
          <div className="stat">
            <div className="stat__label">
              <span className="badge badge--cat-skill">Skill</span>
              <span>技能资产</span>
            </div>
            <div className="stat__value">—</div>
            <div className="stat__hint">S 系列里程碑接入</div>
          </div>
          <div className="stat">
            <div className="stat__label">
              <span className="badge badge--cat-agent">Agent</span>
              <span>子代理定义</span>
            </div>
            <div className="stat__value">—</div>
            <div className="stat__hint">A 系列里程碑接入</div>
          </div>
        </div>

        <div className="card">
          <div className="card__head">
            <div>
              <h2 className="card__title">项目资产分布</h2>
              <p className="card__sub">点击行切换当前项目上下文</p>
            </div>
            <span className="chip chip--muted">{totals.projectsWithMemories} 个项目有记忆</span>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>项目</th>
                <th>Memory</th>
                <th>原生区</th>
                <th>归档</th>
                <th>回收站</th>
                <th>索引状态</th>
                <th>最后写入</th>
              </tr>
            </thead>
            <tbody>
              {projects.length === 0 && (
                <tr>
                  <td colSpan={7} className="table__empty">
                    没有发现任何项目目录
                  </td>
                </tr>
              )}
              {projects.map((p) => (
                <tr
                  key={p.slug}
                  onClick={() => onSelectProject(p.slug)}
                  style={{ cursor: 'pointer' }}
                  aria-selected={p.slug === activeSlug}
                >
                  <td>
                    <strong>{p.label}</strong>
                    <div style={{ fontSize: 11, color: 'var(--sem-faint)' }}>{p.slug}</div>
                  </td>
                  <td className="num">{p.active}</td>
                  <td className="num">{p.native}</td>
                  <td className="num">{p.archived}</td>
                  <td className="num">{p.trashed}</td>
                  <td>
                    <IndexStateChip state={p.index_state} />
                  </td>
                  <td style={{ fontSize: 12, color: 'var(--sem-muted)' }}>
                    {p.last_write_at ? p.last_write_at.slice(0, 16).replace('T', ' ') : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="notice" style={{ marginTop: 16 }}>
          M1 里程碑只做 memory 浏览闭环（只读）。Skill 资产、Agent 配置、模型字典随 S / A 系列里程碑接入，
          届时本页的「—」将替换为真实计数。
        </div>
      </div>
    </>
  )
}
