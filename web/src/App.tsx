import { useEffect, useState } from 'react'
import { Sidebar, useProjects } from './components/Sidebar'
import { MemoryLogPage } from './pages/MemoryLogPage'
import { OverviewPage } from './pages/OverviewPage'

/**
 * AgentHub 工作台宿主壳（M1）。
 *
 * 只做三件事：拉项目列表、维护「当前项目」上下文、切换页签。
 * 业务逻辑在各域模块内，壳子不新增需求。
 */
export function App() {
  const { projects, error, loading } = useProjects()
  const [activeSlug, setActiveSlug] = useState<string | null>(null)
  const [tab, setTab] = useState<'overview' | 'memory'>('overview')

  // 首个项目就位后自动选中，避免停留在「未选项目」的空上下文
  useEffect(() => {
    if (activeSlug === null && projects.length > 0) {
      setActiveSlug(projects[0].slug)
    }
  }, [projects, activeSlug])

  // 项目消失（被删/改名）时回落到第一个可用项目
  useEffect(() => {
    if (activeSlug !== null && projects.length > 0 && !projects.some((p) => p.slug === activeSlug)) {
      setActiveSlug(projects[0].slug)
    }
  }, [projects, activeSlug])

  return (
    <div className="app">
      <Sidebar
        projects={projects}
        activeSlug={activeSlug}
        tab={tab}
        loading={loading}
        onSelectProject={setActiveSlug}
        onSelectTab={setTab}
      />
      <main className="main">
        {error && (
          <div className="banner banner--danger">
            <span className="banner__title">项目列表加载失败</span>
            <span>{error}</span>
          </div>
        )}
        {loading ? (
          <div className="overview">
            <div className="skeleton" style={{ border: 0 }}>
              <div className="skeleton__line" style={{ width: '30%' }} />
              <div className="skeleton__line" />
              <div className="skeleton__line skeleton__line--short" />
            </div>
          </div>
        ) : tab === 'memory' ? (
          <MemoryLogPage slug={activeSlug} />
        ) : (
          <OverviewPage projects={projects} activeSlug={activeSlug} onSelectProject={setActiveSlug} />
        )}
      </main>
    </div>
  )
}
