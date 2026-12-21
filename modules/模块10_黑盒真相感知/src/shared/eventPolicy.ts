/**
 * shared/eventPolicy.ts——事件流策略层（2026-09-21 修正调优轮，变更档
 * 20260921_模块10_事件流与面板四区归因分析.md §2.1）。
 *
 * 设计公理（人类三轮裁决批准）：
 * - P1 事件流原子单位 =「有意义的变化」；速率/强度不是行材料，属时间轴直方图。
 * - P2 内核事件语义为分类权威：opencode schema 自注 `*.delta` = live-only
 *   stream fragments（仅为实时观看存在）、`*.ended` = replayable boundary。
 *   本策略忠实消费该二分：live-only 进聚合行演出，replayable 进行。
 * - P3 演出密度保留但换载体：聚合行计数逐真实事件跳动（I2 动即真动），
 *   定格后成普通行入缓冲与导出（P4 演出与导出同源）。
 * - 未知类型默认成行（fail-visible：新事件宁可出现，不可静默消失——A3 同构）。
 *
 * 纯逻辑、零 DOM、零宿主 API、零时钟（时刻一律入参注入）。
 */

// ---------------------------------------------------------------------------
// ① 分类表（S1 核事件流三类）
// ---------------------------------------------------------------------------

export type KernelEventClass = 'stream' | 'streamEnd' | 'milestone' | 'suppress'

/** live-only 流（delta 族）→ 聚合行；kind = 聚合行语义标签（P2：内核 schema 权威二分） */
export const STREAM_KIND_LABEL: Readonly<Record<string, string>> = {
  'session.next.text.delta': '生成中',
  'session.next.reasoning.delta': '思考中',
  'session.next.compaction.delta': '压缩中'
}

/** 流收尾（replayable 边界，但语义 = 冻结对应对齐行，不另成行） */
export const STREAM_END_KIND: Readonly<Record<string, string>> = {
  'session.next.text.ended': '生成中',
  'session.next.reasoning.ended': '思考中',
  'session.next.compaction.ended': '压缩中'
}

/**
 * 抑制组（不成行，仅计直方图）——承载面换位而非减信息：
 * - server.heartbeat：通道活由 channelAlive + PULSE AGE（I5 本职）承载；
 * - session.updated/diff：会话记录簿记，真值由 B 区快照承载；
 * - message.updated / message.part.updated：内核 schema 明注 V1-only 兼容面；
 * - plugin.added：目录刷新全量重报每插件一条（data 仅 {id} 无信息量），真值由
 *   catalog.updated 承载（批5 根因②；2026-09-21 导出包实证 24 条挤在 0.349s）。
 */
export const SUPPRESSED_TYPES: ReadonlySet<string> = new Set([
  'server.heartbeat',
  'session.updated',
  'session.diff',
  'message.updated',
  'message.part.updated',
  'plugin.added'
])

export function classifyKernelEvent(type: string): KernelEventClass {
  if (type in STREAM_KIND_LABEL) return 'stream'
  if (type in STREAM_END_KIND) return 'streamEnd'
  if (SUPPRESSED_TYPES.has(type)) return 'suppress'
  return 'milestone'
}

// ---------------------------------------------------------------------------
// ② 里程碑行摘要（B 类 replayable 边界 + C 类兼容层成行者）
// ---------------------------------------------------------------------------

/** cherry tap 归一化载荷（缺字段如实缺，不补默认值；内容字段一律不收——#9 隐私） */
export interface KernelEventFields {
  readonly type: string
  readonly atMs: number
  readonly sessionId?: string | null
  readonly toolName?: string | null
  readonly callId?: string | null
  readonly agent?: string | null
  readonly model?: string | null
  readonly finish?: string | null
  readonly tokensIn?: number | null
  readonly tokensOut?: number | null
  readonly cost?: number | null
  readonly attempt?: number | null
  readonly errorName?: string | null
  readonly status?: string | null
  /**
   * T9-N6c（E29-β P1-A 补）：V1 等价信号派生用——消息角色（message.updated 的 data.info.role）。
   * 枚举非内容字段（user/assistant），不违 #9 隐私。仅用于在 trackTurn 内派生回合边界。
   */
  readonly role?: string | null
  /** T9-N6c：用户/助手消息 id（message.updated 的 data.info.id）——同消息重复 updated 去重用。 */
  readonly messageId?: string | null
  /**
   * 1.8.0（E57-c / T③ 基线对照）：本事件信封字节数（pythonJsonDumpsBytes 口径——
   * Python json.dumps(event, ensure_ascii=False) 默认分隔符的 UTF-8 字节数，与 SB0 M1
   * 基线复算脚本逐字一致）。由宿主 tap 处对原始事件对象计算注入；缺省 = 不计入
   * envelopeMetrics（旧宿主形态，降级容忍）。
   */
  readonly envelopeBytes?: number | null
  /**
   * 1.8.0（E57-d 越权检出）：subagent-start/finish 声称的父会话 id（cherry 行 id，
   * session_* 形态——M1 基线 E1/E8 实证字段形态）。仅 cherry 内部扁平形态在位；
   * 核 v2 事件嵌套形态缺省 null。
   */
  readonly parentSessionId?: string | null
  /** 1.8.0（E57-d）：subagent-start/finish 声称的子会话核 id（ses_* 形态）。 */
  readonly childSessionId?: string | null
}

/** 会话短 id（面板/导出可读形态；不足 4 位原样） */
export function shortSession(sessionId: string | null | undefined): string {
  if (!sessionId) return ''
  return sessionId.length > 4 ? sessionId.slice(-4) : sessionId
}

function fmtCost(cost: number | null): string {
  if (cost === null) return ''
  return cost >= 0.01 ? `$${Math.round(cost * 100) / 100}` : `$${cost.toFixed(4)}`
}

/** 里程碑行摘要（type 已由渲染层单独显示；摘要只放该事件的增量事实） */
export function milestoneSummary(f: KernelEventFields): string {
  const sid = shortSession(f.sessionId)
  switch (f.type) {
    case 'session.next.prompt.admitted':
      // 1.4.0（E29-β P1-A）：内核收到提示（admitted）与送模型可见（prompted）必须可分——
      // 原折叠为同一摘要，无法回答「内核收到但未送模型」（OB-30 候选 b）。
      return sid ? `内核收到提示 ses_${sid}` : '内核收到提示'
    case 'session.next.prompted':
      return sid ? `提示送模型 ses_${sid}` : '提示送模型'
    case 'session.created':
      return sid ? `新会话 ses_${sid}` : '新会话'
    case 'session.next.step.started': {
      const who = [f.agent, f.model].filter((x) => x && x !== '').join('/')
      return who ? `开始一步 ${who}` : '开始一步'
    }
    case 'session.next.step.ended': {
      const tok =
        f.tokensIn !== null && f.tokensOut !== null && f.tokensIn !== undefined && f.tokensOut !== undefined
          ? ` tokens=${f.tokensIn}/${f.tokensOut}`
          : ''
      const cost = f.cost !== null && f.cost !== undefined ? ` cost=${fmtCost(f.cost)}` : ''
      return `步完成${tok}${cost}${f.finish ? ` finish=${f.finish}` : ''}`
    }
    case 'session.next.step.failed':
      return `步失败 ${f.errorName ?? ''}`.trim()
    case 'session.next.agent.switched':
      return `切换 agent ${f.agent ?? ''}`.trim()
    case 'session.next.model.switched':
      return `切换 model ${f.model ?? ''}`.trim()
    case 'session.next.retried':
      return `重试 第${f.attempt ?? '?'}次 ${f.errorName ?? ''}`.trim()
    case 'session.next.compaction.started':
      return '上下文压缩开始'
    case 'session.status':
      return `状态 ${f.status ?? ''}`.trim()
    case 'subagent-start':
      return sid ? `子代理启动 ses_${sid}` : '子代理启动'
    case 'permission.v2.asked':
      return '权限询问'
    case 'permission.v2.answered':
      return '权限已答'
    case 'u6_signal.v2.published':
      return 'U6 信号'
    case 'server.connected':
      return '通道连接'
    case 'server.disconnected':
      return '通道断开'
    case 'error':
      return `错误 ${f.errorName ?? ''}`.trim()
    default:
      return '' // 未列举类型：type 即全部已知信息，摘要留空（fail-visible 成行）
  }
}

// ---------------------------------------------------------------------------
// ③ 聚合行状态机（S1-A 流行 + S1-B 工具行；watcher 聚合语义的泛化）
// ---------------------------------------------------------------------------

/** 流断窗（对齐 WATCHER_COALESCE_WINDOW_MS 语义：窗内无新事件即定格） */
export const STREAM_FREEZE_WINDOW_MS = 3_000 as const
/** 工具行收尾窗（长工具合法运行分钟级；仅防事件丢失后的永久悬挂行） */
export const TOOL_FREEZE_WINDOW_MS = 120_000 as const

export interface AggregateRow {
  /** 唯一键：流 = `s:${kind}:${sessionId}`；工具 = `t:${callId}` */
  readonly key: string
  readonly kind: 'stream' | 'tool'
  /** 行语义标签（生成中/思考中/bash…） */
  label: string
  count: number
  openedAtMs: number
  lastAtMs: number
  /** live = 计数在跳；frozen = 定格成事实行 */
  frozen: boolean
  frozenKind?: 'ended' | 'ok' | 'fail' | 'timeout'
  errorName?: string
}

/** 流行键（多会话并行时每 (kind, session) 恰一行） */
export function streamKey(kindLabel: string, sessionId: string | null | undefined): string {
  return `s:${kindLabel}:${sessionId ?? ''}`
}

function fmtDur(ms: number): string {
  return `${Math.max(1, Math.round(ms / 100) / 10)}s`
}

/**
 * 聚合行文案投影（live/frozen 两态；多会话并行由 label 已携带区分）。
 * live 文案即「演出」：计数逐真实事件增长；frozen 文案即「导出事实」。
 */
export function aggregateRowSummary(row: AggregateRow, multiSession: boolean): string {
  if (row.kind === 'stream') {
    const tag = multiSession ? ' ·多会话' : ''
    if (!row.frozen) return `▸ ${row.label} ×${row.count}${tag}`
    const dur = fmtDur(row.lastAtMs - row.openedAtMs)
    if (row.frozenKind === 'timeout') return `▪ ${row.label.replace(/中$/, '')} ×${row.count} · ${dur}（未收尾）`
    return `▪ ${row.label.replace(/中$/, '')} ×${row.count} · ${dur}`
  }
  // 工具行生命周期：▸ 输入中 → ▸ 运行中 → ✓/✗/▪ 定格
  if (!row.frozen) {
    const phase = row.label.startsWith('@run') ? '运行中' : '输入中'
    const name = row.label.replace(/^@run:/, '')
    const n = row.count > 0 ? ` ×${row.count}` : ''
    return `▸ ${name} ${phase}${n}`
  }
  const name = row.label.replace(/^@run:/, '')
  const dur = fmtDur(row.lastAtMs - row.openedAtMs)
  if (row.frozenKind === 'ok') return `✓ ${name} · ${dur}`
  if (row.frozenKind === 'fail') return `✗ ${name} · ${dur}${row.errorName ? ` ${row.errorName}` : ''}`
  return `▪ ${name}（未收尾）`
}

/**
 * 聚合器——策略核心状态机。宿主（orchestrator）经 tick 驱动：
 * - onStreamDelta / onStreamEnd：流行开行/跳动/定格；
 * - onToolEvent：工具行生命周期（input.started→input.delta→called→progress→success/failed）；
 * - freezeExpired(nowMs)：每 tick 收尾超窗行（防悬挂）。
 * 行的本体由宿主持有（缓冲内原位更新，watcher 先例）；本类只持语义态。
 */
export class StreamAggregator {
  private readonly rows = new Map<string, AggregateRow>()

  /** 当前 live 行数（宿主判断「是否有多会话并行」的依据） */
  get liveCount(): number {
    let n = 0
    for (const r of this.rows.values()) if (!r.frozen) n += 1
    return n
  }

  /** 多会话并行标注：同类流行存在 >1 个不同会话（确定性推导，非猜测） */
  isMultiSession(kindLabel: string): boolean {
    const sessions = new Set<string>()
    for (const r of this.liveStreamsOfKind(kindLabel)) sessions.add(r.key.split(':').slice(2).join(':'))
    return sessions.size > 1
  }

  /** 同类全部 live 流行（新流开启/收尾时全体重标注 ·多会话 用） */
  liveStreamsOfKind(kindLabel: string): AggregateRow[] {
    const out: AggregateRow[] = []
    for (const r of this.rows.values()) if (r.kind === 'stream' && !r.frozen && r.label === kindLabel) out.push(r)
    return out
  }

  /** live 流行句柄（宿主原位更新缓冲行用）；无进行中行 → null */
  liveStream(kindLabel: string, sessionId: string | null | undefined, nowMs: number): AggregateRow | null {
    const key = streamKey(kindLabel, sessionId)
    const row = this.rows.get(key)
    if (!row || row.frozen) return null
    if (nowMs - row.lastAtMs > STREAM_FREEZE_WINDOW_MS) return null // 超窗 = 语义上已定格
    return row
  }

  openStream(kindLabel: string, sessionId: string | null | undefined, nowMs: number): AggregateRow {
    const key = streamKey(kindLabel, sessionId)
    const row: AggregateRow = { key, kind: 'stream', label: kindLabel, count: 0, openedAtMs: nowMs, lastAtMs: nowMs, frozen: false }
    this.rows.set(key, row)
    return row
  }

  /** 流行收尾（ended 或超窗）：定格并返回定格态；无行 → null（无信息可定格） */
  freezeStream(kindLabel: string, sessionId: string | null | undefined, nowMs: number, mode: 'ended' | 'timeout'): AggregateRow | null {
    const key = streamKey(kindLabel, sessionId)
    const row = this.rows.get(key)
    if (!row || row.frozen) return null
    row.frozen = true
    row.frozenKind = mode
    row.lastAtMs = Math.max(row.lastAtMs, nowMs)
    return row
  }

  // ---- 工具行 ----

  liveTool(callId: string, nowMs: number): AggregateRow | null {
    const row = this.rows.get(`t:${callId}`)
    if (!row || row.frozen) return null
    if (nowMs - row.lastAtMs > TOOL_FREEZE_WINDOW_MS) return null
    return row
  }

  /** 开/取工具行（input.started 与 called 双入口均可达——事件序防御） */
  ensureTool(callId: string, name: string, nowMs: number, running: boolean): AggregateRow {
    const key = `t:${callId}`
    let row = this.rows.get(key)
    if (!row || row.frozen) {
      row = { key, kind: 'tool', label: name, count: 0, openedAtMs: nowMs, lastAtMs: nowMs, frozen: false }
      this.rows.set(key, row)
    }
    if (running) row.label = `@run:${name}` // called → 运行态（时长以 openedAt 记）
    return row
  }

  freezeTool(callId: string, nowMs: number, outcome: 'ok' | 'fail' | 'timeout', errorName?: string): AggregateRow | null {
    const row = this.rows.get(`t:${callId}`)
    if (!row || row.frozen) return null
    row.frozen = true
    row.frozenKind = outcome
    row.errorName = errorName
    row.lastAtMs = Math.max(row.lastAtMs, nowMs)
    return row
  }

  /** 定格已过期悬挂行（宿主每 tick 调用；返回本 tick 定格的行） */
  freezeExpired(nowMs: number): AggregateRow[] {
    const frozen: AggregateRow[] = []
    for (const row of this.rows.values()) {
      if (row.frozen) continue
      const win = row.kind === 'stream' ? STREAM_FREEZE_WINDOW_MS : TOOL_FREEZE_WINDOW_MS
      if (nowMs - row.lastAtMs > win) {
        row.frozen = true
        row.frozenKind = 'timeout'
        frozen.push(row)
      }
    }
    return frozen
  }

  /** 已定格行出清（宿主可周期性丢弃远期定格态，防 Map 无界——有界纪律） */
  pruneFrozen(): number {
    let before = this.rows.size
    for (const [k, r] of this.rows) if (r.frozen) this.rows.delete(k)
    return before - this.rows.size
  }
}

// ---------------------------------------------------------------------------
// ④ 活动直方图（TIMELINE 独立数据源——与事件缓冲驱逐彻底解耦）
// ---------------------------------------------------------------------------

/** 30 桶 × 10s = 5 分钟窗（与 panelLayout.TIMELINE_BUCKETS/BUCKET_MS 同数——panelLayout.test 钉死相等） */
export const HISTOGRAM_BUCKETS = 30 as const
export const HISTOGRAM_BUCKET_MS = 10_000 as const
export const HISTOGRAM_WINDOW_MS = HISTOGRAM_BUCKETS * HISTOGRAM_BUCKET_MS

/** 强度来源分类（契约 bySource 键；与事件流源标签一一对应） */
export type ActivitySource = 'kernel' | 'watcher' | 'governance' | 'gate' | 'session'

export interface HistogramBucket {
  startMs: number
  total: number
  bySource: Partial<Record<ActivitySource, number>>
}

/**
 * 滚动活动直方图——按**底层发生数**计数（每 delta +1、每 watcher 帧 +1、每行事件 +1）。
 * 强度真相：流式期最右桶实时攀升；静默期归零（空闲即静止，I2）。
 */
export class ActivityHistogram {
  private readonly counts = new Map<number, Partial<Record<ActivitySource, number>>>()

  add(atMs: number, source: ActivitySource, n = 1): void {
    const bucket = Math.floor(atMs / HISTOGRAM_BUCKET_MS) * HISTOGRAM_BUCKET_MS
    const cur = this.counts.get(bucket) ?? {}
    cur[source] = (cur[source] ?? 0) + n
    this.counts.set(bucket, cur)
    // 顺手出窗（写入路径自洁，读路径零扫描成本）
    const cutoff = atMs - HISTOGRAM_WINDOW_MS
    for (const b of this.counts.keys()) if (b < cutoff) this.counts.delete(b)
  }

  /** 快照（零填充 30 桶；末桶 = 含 now 的桶——流式期右端柱实时攀升；同一输入同一输出） */
  snapshot(nowMs: number): HistogramBucket[] {
    const endBoundary = Math.ceil(nowMs / HISTOGRAM_BUCKET_MS) * HISTOGRAM_BUCKET_MS
    const out: HistogramBucket[] = []
    for (let i = 0; i < HISTOGRAM_BUCKETS; i += 1) {
      const start = endBoundary - (HISTOGRAM_BUCKETS - i) * HISTOGRAM_BUCKET_MS
      const by = this.counts.get(start)
      let total = 0
      if (by) for (const v of Object.values(by)) total += v ?? 0
      out.push({ startMs: start, total, bySource: by ? { ...by } : {} })
    }
    return out
  }
}
