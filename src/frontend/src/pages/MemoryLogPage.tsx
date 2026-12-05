import { useEffect, useMemo, useState } from 'react'
import {
  api,
  ApiError,
  type MemoryDetail,
  type MemoryItem,
  type MemoryListResponse,
  type StatsResponse,
} from '../api/client'
import { ChannelTag, IndexStateChip, SourceBadge } from '../components/badges'

interface MemoryLogPageProps {
  slug: string | null
}

const SOURCE_OPTIONS = [
  { value: '', label: '全部来源' },
  { value: 'standard', label: '规范区 standard' },
  { value: 'native', label: '原生区 native' },
]

const CHANNEL_OPTIONS = [
  { value: '', label: '全部途径' },
  { value: 'manual', label: '手动 manual' },
  { value: 'session-end', label: '会话结束 session-end' },
  { value: 'import', label: '导入 import' },
  { value: 'ai-draft', label: 'AI 草稿 ai-draft' },
]

function formatTime(iso: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function messageOf(err: unknown): string {
  return err instanceof ApiError ? err.message : '请求失败'
}

/**
 * P1 记忆日志面板（M1 · 只读）。
 *
 * 结构：筛选条 + 左记忆列表 + 右详情（Master–Detail 同高，各自内部滚动）。
 * 零写入：无编辑按钮、无生命周期入口（M2 / M3 范围）。
 */
export function MemoryLogPage({ slug }: MemoryLogPageProps) {
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [source, setSource] = useState('')
  const [channel, setChannel] = useState('')

  const [list, setList] = useState<MemoryListResponse | null>(null)
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [listLoading, setListLoading] = useState(false)
  const [listError, setListError] = useState<string | null>(null)

  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detail, setDetail] = useState<MemoryDetail | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [detailError, setDetailError] = useState<string | null>(null)

  // 搜索防抖：300ms
  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQuery(query), 300)
    return () => window.clearTimeout(timer)
  }, [query])

  // 项目切换 → 清空选中项与详情（DR-UI-001 约束 5：上下文一致，不留残影）
  useEffect(() => {
    setSelectedId(null)
    setDetail(null)
    setDetailError(null)
  }, [slug])

  // 列表 + 统计：项目、搜索词、筛选条件任一变化即重取
  useEffect(() => {
    if (!slug) {
      setList(null)
      setStats(null)
      return
    }
    let cancelled = false
    setListLoading(true)
    setListError(null)

    const params = {
      query: debouncedQuery.trim() || undefined,
      source: source || undefined,
      channel: channel || undefined,
    }

    api
      .memories(slug, params)
      .then((res) => {
        if (cancelled) return
        setList(res)
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setListError(messageOf(err))
        setList(null)
      })
      .finally(() => {
        if (!cancelled) setListLoading(false)
      })

    api
      .stats(slug)
      .then((res) => {
        if (!cancelled) setStats(res)
      })
      .catch(() => {
        if (!cancelled) setStats(null)
      })

    return () => {
      cancelled = true
    }
  }, [slug, debouncedQuery, source, channel])

  // 详情
  useEffect(() => {
    if (!slug || !selectedId) {
      // 选中项被清空（切项目 / 清筛选）时必须复位 loading，否则骨架屏会一直挂着
      setDetail(null)
      setDetailLoading(false)
      return
    }
    let cancelled = false
    setDetailLoading(true)
    setDetailError(null)
    api
      .memory(slug, selectedId)
      .then((res) => {
        if (!cancelled) setDetail(res)
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setDetailError(messageOf(err))
        setDetail(null)
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [slug, selectedId])

  const effectiveState = useMemo(() => {
    if (list?.mode === 'search') return list.search_index_state ?? list.index_state
    return list?.index_state ?? stats?.index_state ?? null
  }, [list, stats])

  const hasFilters = Boolean(query.trim() || source || channel)

  return (
    <>
      <header className="page-header">
        <div>
          <div className="page-header__crumbs">工作空间 / 记忆系统</div>
          <h1 className="page-header__title">记忆日志</h1>
          <p className="page-header__sub">
            {slug
              ? `项目 ${slug} · 按项目隔离，只读浏览`
              : '请先在左侧选择项目'}
          </p>
        </div>
        <div className="page-header__meta">
          {stats && (
            <>
              <span className="chip chip--muted">活跃 {stats.active}</span>
              <span className="chip chip--muted">原生 {stats.native}</span>
              <span className="chip chip--muted">归档 {stats.archived}</span>
            </>
          )}
          {effectiveState && <IndexStateChip state={effectiveState} />}
        </div>
      </header>

      <div className="toolbar">
        <input
          className="input toolbar__search"
          type="search"
          placeholder="搜索记忆标题或正文（关键词检索，不做语义搜索）"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="搜索记忆"
        />
        <select
          className="select toolbar__select"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          aria-label="按来源筛选"
        >
          {SOURCE_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <select
          className="select toolbar__select"
          value={channel}
          onChange={(e) => setChannel(e.target.value)}
          aria-label="按写入途径筛选"
        >
          {CHANNEL_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        {hasFilters && (
          <button
            type="button"
            className="btn"
            onClick={() => {
              setQuery('')
              setSource('')
              setChannel('')
            }}
          >
            清除筛选
          </button>
        )}
      </div>

      {/* 索引降级：如实提示，且不冒充「没有记忆」（AC-05） */}
      {effectiveState === 'bm25-only' && (
        <div className="banner banner--warn">
          <span className="banner__title">降级（关键词检索）</span>
          <span>嵌入服务不可用，当前只有 BM25 关键词检索能力；向量/语义检索未启用。</span>
        </div>
      )}
      {effectiveState === 'stale' && (
        <div className="banner banner--info">
          <span className="banner__title">索引待更新</span>
          <span>部分最新变更尚未进入索引，检索结果可能滞后于磁盘内容。</span>
        </div>
      )}
      {effectiveState === 'unavailable' && (
        <div className="banner banner--danger">
          <span className="banner__title">索引不可用</span>
          <span>无法读取索引状态，检索结果可能不完整。</span>
        </div>
      )}

      {listError && (
        <div className="banner banner--danger">
          <span className="banner__title">加载失败</span>
          <span>{listError}</span>
        </div>
      )}

      <div className="master-detail">
        <section className="pane pane--list" aria-label="记忆列表">
          <div className="pane__head">
            <span>
              {list?.mode === 'search' ? '检索结果' : '记忆条目'} · {list?.total ?? 0} 条
            </span>
            {list?.mode === 'search' && <span>关键词检索</span>}
          </div>
          <div className="pane__body">
            {listLoading && !list && (
              <div>
                {[0, 1, 2, 3, 4].map((i) => (
                  <div className="skeleton" key={i}>
                    <div className="skeleton__line" />
                    <div className="skeleton__line skeleton__line--short" />
                    <div className="skeleton__line skeleton__line--tiny" />
                  </div>
                ))}
              </div>
            )}

            {!listLoading && !listError && list && list.items.length === 0 && (
              <EmptyList mode={list.mode} hasFilters={hasFilters} />
            )}

            {list?.items.map((item: MemoryItem) => (
              <button
                type="button"
                key={item.id}
                className="memory-row"
                aria-current={selectedId === item.id}
                onClick={() => setSelectedId(item.id)}
              >
                <div className="memory-row__title">{item.title || '（无标题）'}</div>
                <div className="memory-row__meta">
                  <SourceBadge source={item.source} />
                  <ChannelTag channel={item.channel} />
                  <span>{item.type}</span>
                  <span>·</span>
                  <span>{formatTime(item.updated_at)}</span>
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="pane pane--detail" aria-label="记忆详情">
          <div className="pane__body">
            {detailLoading && (
              <div className="detail">
                <div className="skeleton__line" style={{ width: '55%', height: '18px' }} />
                <div className="skeleton__line skeleton__line--short" />
                <div className="skeleton__line" />
                <div className="skeleton__line" />
                <div className="skeleton__line skeleton__line--tiny" />
              </div>
            )}

            {!detailLoading && detailError && (
              <div className="empty">
                <div className="empty__title">详情加载失败</div>
                <div className="empty__hint">{detailError}</div>
              </div>
            )}

            {!detailLoading && !detailError && detail && (
              <article className="detail">
                <h2 className="detail__title">{detail.title || '（无标题）'}</h2>
                <div className="detail__meta">
                  <SourceBadge source={detail.source} />
                  <ChannelTag channel={detail.channel} />
                  <span className="chip chip--muted">{detail.type}</span>
                  <span>更新 {formatTime(detail.updated_at)}</span>
                  <span>创建 {formatTime(detail.created_at)}</span>
                  <span className="chip chip--muted">{detail.id}</span>
                </div>
                <div className="detail__body">{detail.body}</div>
                {detail.file_path && <div className="detail__path">{detail.file_path}</div>}
              </article>
            )}

            {!detailLoading && !detailError && !detail && (
              <div className="empty">
                <div className="empty__title">选择一条记忆</div>
                <div className="empty__hint">在左侧列表点开任意条目，这里显示它的完整正文与元信息。</div>
              </div>
            )}
          </div>
        </section>
      </div>
    </>
  )
}

function EmptyList({ mode, hasFilters }: { mode: 'list' | 'search'; hasFilters: boolean }) {
  if (mode === 'search' || hasFilters) {
    return (
      <div className="empty">
        <div className="empty__title">没有匹配的记忆</div>
        <div className="empty__hint">当前筛选条件下没有命中。试着换个关键词，或清除筛选看全部条目。</div>
      </div>
    )
  }
  return (
    <div className="empty">
      <div className="empty__title">该项目还没有记忆</div>
      <div className="empty__hint">该项目目录下暂无记忆条目。换一个项目看看，或等待会话结束后自动沉淀。</div>
    </div>
  )
}
