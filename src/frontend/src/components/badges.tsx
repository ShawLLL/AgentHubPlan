import type { IndexState, MemorySource } from '../api/client'

/**
 * 来源徽章 —— 分类色（DR-UI-001 约束 1 / 验收项 1）。
 *
 * 规范区（standard）与原生区（native）同属 memory 域，因此共用 memory 分类色；
 * 两者靠**形态**区分（实底 / 描边），不靠新增颜色，避免颜色双担。
 */
const SOURCE_TEXT: Record<MemorySource, string> = {
  standard: '规范区',
  native: '原生区',
}

export function SourceBadge({ source }: { source: MemorySource }) {
  const cls = source === 'standard' ? 'badge badge--cat-memory' : 'badge badge--cat-memory-outline'
  return <span className={cls}>{SOURCE_TEXT[source]}</span>
}

/**
 * 索引状态 —— 状态色（与分类色严格分离）。
 * AC-05：索引不可用时显示「降级（关键词检索）」，不显示「没有记忆」。
 */
const INDEX_TEXT: Record<IndexState, string> = {
  ok: '索引正常',
  'bm25-only': '降级（关键词检索）',
  stale: '索引待更新',
  rebuilding: '重建中',
  unavailable: '索引不可用',
}

const INDEX_TONE: Record<IndexState, string> = {
  ok: 'chip--ok',
  'bm25-only': 'chip--warn',
  stale: 'chip--warn',
  rebuilding: 'chip--info',
  unavailable: 'chip--danger',
}

export function IndexStateChip({ state }: { state: IndexState }) {
  return <span className={`chip ${INDEX_TONE[state]}`}>{INDEX_TEXT[state]}</span>
}

/** 写入途径（channel）—— 中性呈现，不占用分类色/状态色。 */
const CHANNEL_TEXT: Record<string, string> = {
  manual: '手动',
  'session-end': '会话结束',
  import: '导入',
  'ai-draft': 'AI 草稿',
}

export function ChannelTag({ channel }: { channel: string }) {
  return <span className="chip chip--muted">{CHANNEL_TEXT[channel] ?? channel}</span>
}
