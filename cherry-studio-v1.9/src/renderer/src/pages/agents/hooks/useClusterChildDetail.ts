/**
 * f27 R5 第二批 / L1：子会话详情（任务 / 汇报 / 工具数 / 耗时）。
 *
 * 数据源（FIX_SPEC2 §B）：`dbService.fetchMessages(buildAgentSessionTopicId(childSessionId), false)`
 * （轮询语义：经会话级 gate 单飞/冷却/退避；2026-12-18 GetHistory 自激修复），仅选中节点时读取（`enabled`）；
 * `load` 可注入（测试/离线）。失败 ⇒ 显式 error 串，**不抛、不伪造**。
 *
 * 解析口径：
 * - `task`   = 第一条 `role='user'` 消息的 `MAIN_TEXT` 块内容（多块按 `\n` 拼接）；
 * - `report` = **最后一条含非空 `MAIN_TEXT` 的** `role='assistant'` 消息内容（多块按 `\n` 拼接）。
 *   后续 assistant 若只有 tool / reasoning / 空正文（同 child 重激活后尚未产出、或中止残留），
 *   不得抹掉更早的真实汇报；全空才回落到无汇报（R8 P，2026-10-26）。
 * - `tools`  = 全部消息引用的 `TOOL` 块计数；
 * - `elapsedMs` = 第一条 user `createdAt` → 最后 assistant `updatedAt ?? createdAt`；running ⇒ now - start；
 * - 日期非法 ⇒ `elapsedMs=null`（不猜）；running 时 1s tick 更新。
 */
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import { useEffect, useMemo, useRef, useState } from 'react'

import { f02MarkLatest } from '../../../services/subagent/f02Probe'

export interface ClusterChildDetail {
  status: 'idle' | 'loading' | 'ready' | 'error'
  task: string | null
  report: string | null
  tools: number | null
  elapsedMs: number | null
  startedAt: string | null
  endedAt: string | null
  source: 'message' | null
  error: string | null
  /**
   * R5-10（数据侧）：最后一条 TOOL 块的单行摘要 —— `toolName · command/首个参数`。
   * 无 TOOL 块 / 无任何可读参数 ⇒ null（不伪造）。运行中由 hook 1s tick 实时刷新。
   */
  lastTool: string | null
}

export interface ChildDetailOptions {
  enabled?: boolean
  running?: boolean
  now?: number
  /** R5-01/R5-22：根卡只解析当前回合（从该 user message id 起），不混用历史回合。 */
  originInputId?: string | null
  load?: (topicId: string) => Promise<{ messages: Message[]; blocks: MessageBlock[] }>
  /** running 刷新基础节流（ms）；默认 2000。无变化指数退避，内容变化重置。 */
  refreshThrottleMs?: number
  /** 无变化指数退避上限（ms）；默认 30000（2026-12-18 GetHistory 自激修复）。 */
  maxRefreshBackoffMs?: number
}

/** 快照变化摘要（仅用于退避重置判据）：消息/块数 + 首末消息关键字段 + 末块关键字段。 */
const childSnapshotSignature = (result: {
  messages?: Message[]
  blocks?: MessageBlock[]
}): string => {
  const messages = Array.isArray(result?.messages) ? result.messages : []
  const blocks = Array.isArray(result?.blocks) ? result.blocks : []
  const first = messages[0] as (Message & { updatedAt?: string }) | undefined
  const last = messages.length > 0 ? (messages[messages.length - 1] as Message & { updatedAt?: string }) : undefined
  const lastBlock =
    blocks.length > 0
      ? (blocks[blocks.length - 1] as MessageBlock & { updatedAt?: string })
      : undefined
  return [
    messages.length,
    blocks.length,
    first?.id ?? '',
    last?.id ?? '',
    last?.updatedAt ?? '',
    last?.status ?? '',
    last?.blocks?.length ?? 0,
    lastBlock?.id ?? '',
    lastBlock?.updatedAt ?? '',
    lastBlock?.status ?? ''
  ].join('|')
}

export type ClusterChildDetailParsed = Omit<ClusterChildDetail, 'status' | 'error' | 'source'>

const nonEmpty = (value: unknown): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

const toTime = (iso: string | null | undefined): number | null => {
  if (typeof iso !== 'string' || iso.trim() === '') return null
  const parsed = Date.parse(iso)
  return Number.isFinite(parsed) ? parsed : null
}

const messageTextOf = (
  message: Message | undefined,
  blocksById: Map<string, MessageBlock>
): string | null => {
  if (!message) return null
  const parts: string[] = []
  for (const blockId of message.blocks ?? []) {
    const block = blocksById.get(blockId)
    if (!block || block.type !== MessageBlockType.MAIN_TEXT) continue
    const content = (block as { content?: unknown }).content
    if (typeof content === 'string' && content !== '') parts.push(content)
  }
  return parts.length > 0 ? parts.join('\n') : null
}

/**
 * R8 P：最后一条**有真实正文**的 assistant（消息降序扫描）。
 * `undefined` ⇒ 本 scope 内没有任何 assistant 正文；不得把后续空的 assistant 当作「无汇报」。
 */
const lastAssistantWithTextOf = (
  messages: readonly Message[],
  blocksById: Map<string, MessageBlock>
): string | null => {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index]
    if (!message || message.role !== 'assistant') continue
    const text = messageTextOf(message, blocksById)
    if (text !== null) return text
  }
  return null
}

const countToolBlocks = (messages: readonly Message[], blocksById: Map<string, MessageBlock>): number => {
  let count = 0
  for (const message of messages) {
    if (!message) continue
    for (const blockId of message.blocks ?? []) {
      const block = blocksById.get(blockId)
      if (block && block.type === MessageBlockType.TOOL) count += 1
    }
  }
  return count
}

/** 单行化（换行/连续空白压成单空格；不截断——缩略由 C 组按展示宽度决定）。 */
const singleLine = (value: string): string => value.replace(/\s+/g, ' ').trim()

/** 参数优先键（command 优先，其次常见路径/查询/描述；都没有则取第一个标量值）。 */
const TOOL_ARG_KEYS = ['command', 'cmd', 'file_path', 'path', 'query', 'pattern', 'url', 'description'] as const

const firstScalarOf = (args: Record<string, unknown>): string | null => {
  for (const key of TOOL_ARG_KEYS) {
    const value = args[key]
    if (typeof value === 'string' && value.trim() !== '') return value
    if (typeof value === 'number' && Number.isFinite(value)) return String(value)
  }
  for (const value of Object.values(args)) {
    if (typeof value === 'string' && value.trim() !== '') return value
    if (typeof value === 'number' && Number.isFinite(value)) return String(value)
  }
  return null
}

/** R5-10：TOOL 块 → `toolName · 参数摘要`；无 name 且无参数 → null。 */
export const toolLineOf = (block: MessageBlock | null | undefined): string | null => {
  if (!block || block.type !== MessageBlockType.TOOL) return null
  const record = block as { toolName?: unknown; arguments?: unknown }
  const name = typeof record.toolName === 'string' && record.toolName.trim() !== '' ? record.toolName.trim() : ''
  let detail: string | null = null
  const args = record.arguments
  if (args !== null && typeof args === 'object' && !Array.isArray(args)) {
    detail = firstScalarOf(args as Record<string, unknown>)
  }
  const parts = [name, detail === null ? null : singleLine(detail)].filter(
    (part): part is string => typeof part === 'string' && part !== ''
  )
  if (parts.length === 0) return null
  return singleLine(parts.join(' · '))
}

/** R5-10：最后一条 TOOL 块（消息降序 + 块降序）；无 → null。 */
const lastToolLineOf = (
  messages: readonly Message[],
  blocksById: Map<string, MessageBlock>
): string | null => {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index]
    if (!message) continue
    const blockIds = message.blocks ?? []
    for (let blockIndex = blockIds.length - 1; blockIndex >= 0; blockIndex -= 1) {
      const block = blocksById.get(blockIds[blockIndex])
      if (!block || block.type !== MessageBlockType.TOOL) continue
      const line = toolLineOf(block)
      if (line !== null) return line
    }
  }
  return null
}

/**
 * 纯解析：消息 + 块数组 ⇒ 卡片所需详情字段（task/report/tools/elapsed/start/end）。
 * 无消息 ⇒ task/report/elapsed/start/end = null，tools = 0（真实无工具，不是未知）。
 */
export const parseChildSessionDetail = (
  messages: readonly Message[],
  blocks: readonly MessageBlock[],
  opts: { running?: boolean; now?: number; originInputId?: string | null } = {}
): ClusterChildDetailParsed => {
  // 时间序：DB/核载荷不保证升序（实测有 newest-first 形态）。必须先按
  // `createdAt` 稳定升序，`first user` / `last assistant` 才符合语义；非法日期保持原序。
  const list = (Array.isArray(messages) ? messages : []).slice().sort((a, b) => {
    const ta = Date.parse(a?.createdAt ?? '')
    const tb = Date.parse(b?.createdAt ?? '')
    if (!Number.isFinite(ta) || !Number.isFinite(tb)) return 0
    return ta - tb
  })
  const blocksById = new Map<string, MessageBlock>()
  for (const block of blocks ?? []) {
    if (block && typeof block.id === 'string') blocksById.set(block.id, block)
  }

  // R5-01/R5-22：根卡可指定当前回合 origin；只从该 user 起算 task/report/tools/time，
  // 绝不把上一回合的 task 与本回合的 report 拼在同一张卡。找不到 origin ⇒ 空 scoped（诚实）。
  let scoped: Message[] = list
  const originId = typeof opts.originInputId === 'string' && opts.originInputId.trim() !== ''
    ? opts.originInputId
    : null
  if (originId !== null) {
    const originIndex = list.findIndex((message) => message?.id === originId)
    scoped = originIndex >= 0 ? list.slice(originIndex) : []
  }

  const firstUser = scoped.find((message) => message?.role === 'user')
  let lastAssistant: Message | undefined
  for (let index = scoped.length - 1; index >= 0; index -= 1) {
    if (scoped[index]?.role === 'assistant') {
      lastAssistant = scoped[index]
      break
    }
  }
  // R8 P：汇报取**最后一条有正文的 assistant**（不是盲目取最后一条 assistant）。
  // 实时/重激活形态里，末条 assistant 可能只有 tool / thinking 或空正文；
  // 更早的真实汇报仍应可见，不得显示成「无汇报」。
  const reportEntry = lastAssistantWithTextOf(scoped, blocksById)
  const startedAt = firstUser ? nonEmpty(firstUser.createdAt) : null
  // 核侧合并 assistant 时：message.createdAt 停在回合首条 assistant，真正的结束
  // 时间落在其最后块（main_text / tool）的 createdAt。取消息与块的最大真实时间，
  // 不猜、不补默认值；没有任何有效时间 ⇒ null。
  let endedAt: string | null = null
  if (lastAssistant) {
    let endMs = -Infinity
    let endIso: string | null = null
    const consider = (iso: string | null | undefined): void => {
      const ms = toTime(iso)
      if (ms !== null && ms > endMs) {
        endMs = ms
        endIso = iso ?? null
      }
    }
    consider(lastAssistant.updatedAt)
    consider(lastAssistant.createdAt)
    for (const blockId of lastAssistant.blocks ?? []) {
      const block = blocksById.get(blockId)
      if (!block) continue
      consider((block as { updatedAt?: string }).updatedAt)
      consider(block.createdAt)
    }
    endedAt = endIso
  }

  let elapsedMs: number | null = null
  const startMs = toTime(startedAt)
  if (startMs !== null) {
    if (opts.running === true) {
      const now = typeof opts.now === 'number' && Number.isFinite(opts.now) ? opts.now : Date.now()
      elapsedMs = now - startMs
    } else {
      const endMs = toTime(endedAt)
      if (endMs !== null) elapsedMs = endMs - startMs
    }
  }

  return {
    task: messageTextOf(firstUser, blocksById),
    report: reportEntry ?? null,
    tools: countToolBlocks(scoped, blocksById),
    elapsedMs,
    startedAt,
    endedAt,
    lastTool: lastToolLineOf(scoped, blocksById)
  }
}

const EMPTY_DETAIL: ClusterChildDetail = {
  status: 'idle',
  task: null,
  report: null,
  tools: null,
  elapsedMs: null,
  startedAt: null,
  endedAt: null,
  source: null,
  error: null,
  lastTool: null
}

/** 读取失败显式文案（可直接展示；不含 `—` 占位）。 */
export const childDetailErrorMessageOf = (error: unknown): string => {
  const raw =
    error instanceof Error
      ? error.message
      : typeof error === 'string'
        ? error
        : ''
  return raw.trim() !== '' ? `读取失败：${raw.trim()}` : '读取失败（未知原因）'
}

export const useClusterChildDetail = (
  childSessionId: string | null,
  opts: ChildDetailOptions = {}
): ClusterChildDetail => {
  const enabled = opts.enabled !== false
  const running = opts.running === true
  const { load, now: injectedNow, originInputId } = opts
  const refreshThrottleMs = Math.max(25, opts.refreshThrottleMs ?? 2000)
  const maxRefreshBackoffMs = Math.max(refreshThrottleMs, opts.maxRefreshBackoffMs ?? 30000)

  const [raw, setRaw] = useState<{ messages: Message[]; blocks: MessageBlock[] } | null>(null)
  const [status, setStatus] = useState<ClusterChildDetail['status']>('idle')
  const [error, setError] = useState<string | null>(null)
  const [tick, setTick] = useState(0)
  // R5-10（running 动态）：运行中轻量重读——最后工具/工具数随执行推进；
  // 复用同一 loader 与解析面，不新增数据源、不改卡片渲染。
  // 2026-12-18：改为自适应退避（无变化翻倍至 maxRefreshBackoffMs，内容变化重置基础周期），
  // 避免每 2s 对 running 子会话打全量 GetHistory。
  const [refreshTick, setRefreshTick] = useState(0)
  const loadedKeyRef = useRef<string | null>(null)
  const lastLoadAtRef = useRef(0)
  const refreshIntervalRef = useRef(refreshThrottleMs)
  const lastSnapshotSigRef = useRef<string | null>(null)

  useEffect(() => {
    if (!running || status !== 'ready') return
    const timer = setInterval(() => {
      const nowMs = Date.now()
      const last = lastLoadAtRef.current
      if (last === 0 || nowMs - last >= refreshIntervalRef.current) {
        setRefreshTick((value) => value + 1)
      }
    }, refreshThrottleMs)
    return () => clearInterval(timer)
  }, [running, status, refreshThrottleMs])

  useEffect(() => {
    if (!enabled || !childSessionId) {
      loadedKeyRef.current = null
      lastSnapshotSigRef.current = null
      lastLoadAtRef.current = 0
      refreshIntervalRef.current = refreshThrottleMs
      setRaw(null)
      setStatus('idle')
      setError(null)
      return
    }
    // 同节点刷新：保留旧树（不闪 loading/空态），成功后再替换。
    const childChanged = loadedKeyRef.current !== childSessionId
    if (childChanged) {
      lastSnapshotSigRef.current = null
      lastLoadAtRef.current = 0
      refreshIntervalRef.current = refreshThrottleMs
    }
    const refreshing = loadedKeyRef.current === childSessionId && refreshTick > 0
    loadedKeyRef.current = childSessionId
    let cancelled = false
    if (!refreshing) {
      setStatus('loading')
      setError(null)
      setRaw(null)
    }
    lastLoadAtRef.current = Date.now()

    const loader =
      load ??
      (async (topicId: string) => {
        // 动态导入：避免 `DbService ⇄ store` 模块环在导入期 TDZ（tests 不注入时仍走真实源）。
        const { dbService } = await import('@renderer/services/db/DbService')
        // 轮询语义（forceReload=false）：经会话级 gate 单飞/冷却/退避。
        return dbService.fetchMessages(topicId, false)
      })
    let pending: Promise<{ messages: Message[]; blocks: MessageBlock[] }>
    try {
      pending = Promise.resolve(loader(buildAgentSessionTopicId(childSessionId)))
    } catch (thrown) {
      pending = Promise.reject(thrown)
    }

    pending
      .then((result) => {
        if (cancelled) return
        const signature = childSnapshotSignature(result ?? {})
        const prevSignature = lastSnapshotSigRef.current
        lastSnapshotSigRef.current = signature
        if (prevSignature !== null && prevSignature === signature) {
          refreshIntervalRef.current = Math.min(
            maxRefreshBackoffMs,
            Math.max(refreshThrottleMs, refreshIntervalRef.current * 2)
          )
        } else {
          refreshIntervalRef.current = refreshThrottleMs
        }
        setRaw({ messages: result?.messages ?? [], blocks: result?.blocks ?? [] })
        setStatus('ready')
        // F02 只读取证（默认 OFF）：子会话详情拉取完成（只写 `__f02m`，不进状态、不 await、不抛）。
        // P5 叶 G：latest（覆盖写）—— facts 提交内的第二次 detail 更新也要可见。
        f02MarkLatest('detail_update', childSessionId)
      })
      .catch((thrown: unknown) => {
        if (cancelled) return
        if (refreshing) {
          // 刷新失败：保留上一次真实数据（不把已展示内容清空），只记录错误；失败也退避。
          refreshIntervalRef.current = Math.min(
            maxRefreshBackoffMs,
            Math.max(refreshThrottleMs, refreshIntervalRef.current * 2)
          )
          setError(childDetailErrorMessageOf(thrown))
          return
        }
        setRaw(null)
        setError(childDetailErrorMessageOf(thrown))
        setStatus('error')
      })

    return () => {
      cancelled = true
    }
  }, [childSessionId, enabled, load, refreshTick, refreshThrottleMs, maxRefreshBackoffMs])

  useEffect(() => {
    if (!running || status !== 'ready') return
    const timer = setInterval(() => setTick((value) => value + 1), 1000)
    return () => clearInterval(timer)
  }, [running, status])

  return useMemo(() => {
    if (!raw) {
      if (status === 'error') return { ...EMPTY_DETAIL, status, error }
      if (status === 'loading') return { ...EMPTY_DETAIL, status }
      return EMPTY_DETAIL
    }
    const parsed = parseChildSessionDetail(raw.messages, raw.blocks, {
      running,
      now: injectedNow ?? Date.now(),
      originInputId
    })
    // R8 E3：刷新失败时保留上一次真实数据，但错误必须继续可见（不得静默）。
    return { status: 'ready', ...parsed, source: 'message', error }
  }, [raw, status, error, running, injectedNow, originInputId, tick])
}
