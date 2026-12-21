/**
 * E6 main 聚合器（S4.5 T14 · Batch 2，设计书 v2/v2.1 E6.2——R8 双档流式的
 * main 侧数据源；渲染层 follow/流式档/xterm 承载归 Batch 3）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §2.4/§3.3。
 *
 * 双源（E6.2「main 聚合器（agent 事件流 + chokidar 双源）」）：
 * - agent 事件流：GlobalEventStream 全局 tap（R-07 扩展——按 sessionID 频道
 *   分发无「订阅全部」入口，tap 为观察者：先于频道分发、不改变 dropped 语义）；
 * - chokidar 源：fs-event 管道帧经 onFsFrame 接入（外部编辑器改动同样进时间
 *   线——E6.3 验收⑦ 双源完备性数据面）。
 *
 * 转换（工具完成级——E6.1 摘要档粒度）：
 * - tool.called(bash) → 终端开始帧（command 回显，无 chunk/exit_code）；
 * - tool.success/failed(bash) → 终端结束帧（exit_code 0/1）+ trace(kind=bash)；
 *   obs⑩ Fix-1（2026-10-06，.trae/documents/20261006_模块0_终端stdout流式修复.md）：
 *   success 事件 data.result（bash 输出全文，桥接 u0_kernel_adapter.py:1125 已转发）
 *   在结束帧之前按行边界分片发射为 chunk 帧——原「核事件面无 stdout 增量流、通路
 *   预留」注释的前提已被推翻（完成时输出全文已在事件面）；执行期间增量流（running
 *   part.updated 的 output 渐增差分）仍为 Fix-2 预留，本批不涉。
 * - F21 B1（2026-10-06，契约 ide_panel 1.1.0）：三态终端帧携带 invocation_id（= callID，
 *   多终端实例键——渲染层按 (session_id, invocation_id) 分桶为调用级 tab；callID 已于
 *   :166 提取（bashCommands 记忆用），本批补上「最后一跳」；无 callID 异常帧缺省不产空串）。
 * - F21 D1（2026-10-06）：session_id **双层回退**（data 优先、顶层兜底）——原单读顶层，
 *   真实桥接信封（sessionID 在 data 内）下 live 帧 session_id 恒空（跨会话混组、
 *   xterm agent 标签 (未命名)）；变更档 20261006_模块0_终端帧sessionID双层回退修复.md。
 * - tool.success/failed(edit|write) → trace(kind=edit|write, path=input.filePath)；
 *
 * event_id 去重（E6.3 验收①红锚）：核事件 id 派生（trace:/term: 前缀区分双面）
 * + seen-set LRU 上限——同核事件重复投递（SSE 重放/tap 重连）零重复帧。
 */
import { loggerService } from '@logger'

import type { IdePanelPanelTraceEvent, IdePanelTerminalStreamEvent } from '@ide-panel/governance'

const logger = loggerService.withContext('IdePanelTrace')

/** 核事件形态（与 EurekaAgentService.KernelEvent 同构—— duck-typed 注入避免模块图耦合）。 */
export interface KernelEventLike {
  id?: unknown
  type?: unknown
  data?: unknown
  sessionID?: unknown
  [key: string]: unknown
}

/** seen-set 上限（防长会话内存膨胀；超过即最旧淘汰——去重窗口退化为近期窗口）。 */
const SEEN_SET_MAX = 10_000

/** fs 帧 200ms 合并窗（与面板端批合并同窗口——同帧短窗重复兜底）。 */
const FS_DEDUP_WINDOW_MS = 200

/**
 * F21 R14 Lane B（2026-10-11，变更档 20261011_模块8_R14B_IDE卡顿性能.md）：fs 热路径
 * 合并（热点④——噪声传导链治理；保守口径：**不改变语义，只合并频率**——不删路径、
 * 不改事件字段形态、不动既有 path|kind 200ms 幂等窗）。
 *
 * 背景（L3/R12A 实测）：repo 持续写入（dev 日志 ~65KB/s）→单路径 ~3.9 帧/s fs 事件
 * →trace→渲染层 store 批刷新，是面板重渲噪声的放大链一环。
 *
 * 热路径判定：同路径在 FS_CHURN_WINDOW_MS 窗内发射 ≥ FS_CHURN_THRESHOLD 次即判「热」
 * （>1.5Hz 持续 = 机器连续写入特征；人类保存/编辑器写入远低于阈值——正常路径行为
 * 逐字节不变）。热路径后续帧按路径并入 pendingFs（同路径保最新帧），由单一 trailing
 * 定时器在 FS_CHURN_FLUSH_MS 后批量 flush（每路径恰 1 条，内容 = 最新帧——频率合并）。
 * 冷却：到达帧时窗内发射数不足阈值 → 退热恢复即时发射（热记忆不粘滞）。
 * stop() 先 flush pending 再停表（收尾事件零丢失）。
 *
 * 刷新窗标定（可复算）：500ms ≈ L3/R12A 实测同路径帧间隔 ~256ms（~3.9 帧/s）×
 * 安全系数 ~2（合并后 ≤2 帧/s，延迟上界 500ms；原 200ms 幂等窗已建立同数量级延迟界）。
 * 资源有界：pendingFs ≤ 活跃路径数（flush 即清）；fsPathEmits 每路径 ≤ 阈值+1 时间戳
 * （滚动剪枝 + 超限清扫）；单一定时器。
 */
export const FS_CHURN_WINDOW_MS = 2000
export const FS_CHURN_THRESHOLD = 3
export const FS_CHURN_FLUSH_MS = 500

/**
 * obs⑩ Fix-1：chunk 帧单帧字符上限。标定依据：IPC 结构化克隆载荷有界（8KiB 级
 * 小帧）；渲染层 store 配额 = F21 B1 分桶（每桶 200 帧 ring + 桶上限 50——原
 * TERMINAL_MAX 1000 全局尾窗退役）→ 8192 字符/帧下总环容量 ≈ 80MiB 级理论上界、
 * 常态远低。改值须过 traceAggregator.test.ts 分片用例（契约常量）。
 */
export const TERMINAL_CHUNK_MAX = 8192

/**
 * result 正文按行边界聚合分片（单帧 ≤TERMINAL_CHUNK_MAX；窗内无换行的超长行在
 * 上限处硬切；内容零改写——拼接恒等原文，ANSI/控制字符原样保真）。
 */
function splitResultChunks(result: string): string[] {
  const chunks: string[] = []
  let start = 0
  while (start < result.length) {
    let end = Math.min(start + TERMINAL_CHUNK_MAX, result.length)
    if (end < result.length) {
      // 行边界对齐：窗内最后一个换行处切（\n 保留在帧尾，行不撕裂）
      const nl = result.lastIndexOf('\n', end)
      if (nl > start) end = nl + 1
    }
    chunks.push(result.slice(start, end))
    start = end
  }
  return chunks
}

type ToolKind = 'edit' | 'write' | 'bash' | 'grep' | 'glob' | 'webfetch' | 'websearch'

function asRecord(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {}
}

function asString(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

/**
 * opencode 工具名 → 面板 trace kind。
 *
 * edit/write/bash 维持原三类语义；本批扩展只读/搜索类小写工具名
 * （grep/glob/webfetch/websearch）纳入 trace 面板（渲染层专用渲染器已存在）。
 * 其余工具仍不产生面板帧（读类操作零渲染成本）。
 *
 * 注：扩展 kind 需同步 public/schema/ide_panel/types.schema.json 的
 * PanelTraceEvent.kind 枚举（走主线程 s0601），本文件不改契约。
 */
export function traceKindOf(tool: string): ToolKind | null {
  if (tool === 'edit') return 'edit'
  if (tool === 'write') return 'write'
  if (tool === 'bash') return 'bash'
  if (tool === 'grep') return 'grep'
  if (tool === 'glob') return 'glob'
  if (tool === 'webfetch') return 'webfetch'
  if (tool === 'websearch') return 'websearch'
  return null
}

export interface TraceAggregatorDeps {
  /** 全局核事件订阅（生产 = GlobalEventStream.tap；返回注销函数）。 */
  subscribeKernelEvents: (listener: (event: KernelEventLike) => void) => () => void
  emitTrace: (event: IdePanelPanelTraceEvent) => void
  emitTerminal: (event: IdePanelTerminalStreamEvent) => void
  /** sessionId → agent 名（生产 = 会话登记反查 + 缓存；缺省 'main'）。 */
  resolveAgent?: (sessionId: string) => string
  now?: () => string
  newEventId?: () => string
}

export class TraceAggregator {
  // T9-M（OB-24）：构造器（:89-94）恒以默认值垫底再 spread 覆盖，六个 dep 在实例上
  // 全部必在——原 `Required<Pick<...3键>> & TraceAggregatorDeps` 交叉未收窄可选三键，
  // 造成 :130/:131/:132/:221/:222 TS2722/TS2532。按实际不变式收窄为全量 Required
  // （纯类型面，运行时零变更）。
  private readonly deps: Required<TraceAggregatorDeps>
  private unsubscribe: (() => void) | null = null
  private readonly seen = new Set<string>()
  /** fs 帧幂等窗（path|kind → 窗内标记）。 */
  private readonly fsSeenWindow = new Map<string, number>()
  /** F21 R14 Lane B：fs 路径发射时间戳（路径 → 窗内发射时刻；滚动剪枝，有界）。 */
  private readonly fsPathEmits = new Map<string, number[]>()
  /** F21 R14 Lane B：fs 热路径集（合并发射档——见 FS_CHURN_* 注释）。 */
  private readonly hotFsPaths = new Set<string>()
  /** F21 R14 Lane B：热路径待发帧（路径 → 最新帧；同路径保最新 = 合并频率）。 */
  private readonly pendingFs = new Map<string, { root: string; path: string; kind: string }>()
  /** F21 R14 Lane B：热路径 trailing flush 定时器（单一定时器——全窗批量）。 */
  private fsFlushTimer: ReturnType<typeof setTimeout> | null = null
  /**
   * bash 命令记忆（callID → command）：结束帧需回显命令，而核 tool.success/
   * failed 事件不一定携带 input（实施期实测登记——勘察 §1.7）——called 时记忆，
   * 收口时回查（事件自带 input 时优先）。
   */
  private readonly bashCommands = new Map<string, string>()

  constructor(deps: TraceAggregatorDeps) {
    this.deps = {
      resolveAgent: () => 'main',
      now: () => new Date().toISOString(),
      newEventId: () => `evt_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
      ...deps
    }
  }

  start(): void {
    if (this.unsubscribe) return
    this.unsubscribe = this.deps.subscribeKernelEvents((event) => this.handleKernelEvent(event))
  }

  stop(): void {
    if (this.fsFlushTimer) {
      clearTimeout(this.fsFlushTimer)
      this.fsFlushTimer = null
    }
    // F21 R14 Lane B：停表前 flush 热路径 pending（收尾事件零丢失；
    // emitIdePanelPush 自带窗口销毁守卫，stop 时安全）。
    this.flushFsPending()
    this.unsubscribe?.()
    this.unsubscribe = null
    this.fsSeenWindow.clear()
    this.fsPathEmits.clear()
    this.hotFsPaths.clear()
  }

  /** seen-set 去重（E6.3 验收①）：重复 event_id 零重复帧。 */
  private dedup(eventId: string): boolean {
    if (this.seen.has(eventId)) return false
    this.seen.add(eventId)
    if (this.seen.size > SEEN_SET_MAX) {
      const oldest = this.seen.values().next().value
      if (oldest !== undefined) this.seen.delete(oldest)
    }
    return true
  }

  /** 核事件入口（生产经 tap 自动流入；测试直接注入）。 */
  handleKernelEvent(event: KernelEventLike): void {
    try {
      const type = asString(event.type)
      if (!type.startsWith('session.next.tool.')) return
      const data = asRecord(event.data)
      const tool = asString(data.tool)
      const kind = traceKindOf(tool)
      if (!kind) return

      // F21 D1（2026-10-06）：会话归属键**双层回退**（data 优先、顶层兜底）——桥接归一
      // 事件把 sessionID 放 data 内（u0_kernel_adapter.py `_mk_mapped_event {id,type,data}`），
      // 顶层形态为存量兼容（同 EurekaAgentService.fieldOf 口径）。原单读顶层 →
      // 真实信封下帧 session_id 恒空 → 会话分组跨会话混组、xterm agent 标签 (未命名)。
      const sessionId = asString(data.sessionID) || asString(event.sessionID)
      const agent = asString(data.agent) || this.deps.resolveAgent(sessionId)
      const kernelId = asString(event.id) || this.deps.newEventId()
      const ts = this.deps.now()
      const input = asRecord(data.input)
      const callID = asString(data.callID)

      if (type === 'session.next.tool.called') {
        if (kind === 'bash') {
          const command = asString(input.command)
          if (!command) return
          if (callID) this.bashCommands.set(callID, command)
          const eventId = `term:${kernelId}`
          if (!this.dedup(eventId)) return
          // 开始帧：无 chunk 且无 exit_code（三态互斥——schema oneOf 钉死）；
          // F21 B1：带 invocation_id（= callID——多终端实例键，1.1.0）
          this.deps.emitTerminal({
            session_id: sessionId,
            agent,
            command,
            ...(callID ? { invocation_id: callID } : {}),
            stream: 'stdout',
            ts,
            event_id: eventId
          })
        }
        return
      }

      if (type === 'session.next.tool.success' || type === 'session.next.tool.failed') {
        const failed = type === 'session.next.tool.failed'
        if (kind === 'bash') {
          // 结束帧命令回显：事件 input 优先，回查 called 记忆（success 事件常不带 input）
          const command = asString(input.command) || (callID ? (this.bashCommands.get(callID) ?? '') : '')
          if (!command) return
          const eventId = `term:${kernelId}`
          if (!this.dedup(eventId)) return
          // obs⑩ Fix-1：bash 输出正文 chunk 帧——success 的 data.result（桥接
          // :1125 已转发 state.output 全文）在结束帧之前按行边界分片发射。V1
          // result 合流不可分 → stream='stdout' 如实；failed 事件无 result 字段
          // → asString 空 → 零 chunk（行为不变）；空/非字符串 result 同零。
          // event_id 独立后缀 #c${i} 防撞 start/exit 帧；同核事件重放由父键
          // term:${kernelId} dedup 先行闸吸收（chunk+exit 零重复）。
          const result = asString(data.result)
          if (result) {
            const chunks = splitResultChunks(result)
            for (let i = 0; i < chunks.length; i++) {
              this.deps.emitTerminal({
                session_id: sessionId,
                agent,
                command,
                ...(callID ? { invocation_id: callID } : {}),
                stream: 'stdout',
                chunk: chunks[i],
                ts,
                event_id: `${eventId}#c${i}`
              })
            }
          }
          // 结束帧：带 exit_code 无 chunk（退出码摘要条目）；F21 B1：带 invocation_id
          this.deps.emitTerminal({
            session_id: sessionId,
            agent,
            command,
            ...(callID ? { invocation_id: callID } : {}),
            stream: 'stdout',
            exit_code: failed ? 1 : 0,
            ts,
            event_id: eventId
          })
        }
        const traceId = `trace:${kernelId}`
        if (!this.dedup(traceId)) return
        const filePath = asString(input.filePath) || undefined
        const bashCommand = kind === 'bash' ? asString(input.command) || (callID ? (this.bashCommands.get(callID) ?? '') : '') : ''
        if (callID && kind === 'bash') this.bashCommands.delete(callID) // 收口后记忆释放
        const summary =
          kind === 'bash'
            ? `${failed ? '失败' : '完成'}: ${bashCommand}`
            : `${kind} ${filePath ?? ''}${failed ? '（失败）' : ''}`.trim()
        if (!summary) return
        this.deps.emitTrace({
          kind,
          path: filePath,
          agent,
          session_id: sessionId,
          summary,
          ...(kind === 'bash' ? { exit_code: failed ? 1 : 0 } : {}),
          ts,
          event_id: traceId
        })
      }
    } catch (error) {
      logger.warn('trace aggregator event handling failed (non-blocking)', {
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /** chokidar/fs-event 源接入（无核 event_id——path+kind 短窗幂等兜底）。
   *  F21 R14 Lane B：热路径合并（见 FS_CHURN_*——频率合并，语义零改）。 */
  onFsFrame(frame: { root: string; path: string; kind: string }): void {
    const key = `${frame.path}|${frame.kind}`
    const now = Date.now()
    const last = this.fsSeenWindow.get(key)
    if (last !== undefined && now - last < FS_DEDUP_WINDOW_MS) return
    this.fsSeenWindow.set(key, now)
    if (this.fsSeenWindow.size > SEEN_SET_MAX) {
      for (const [k, t] of this.fsSeenWindow) {
        if (now - t >= FS_DEDUP_WINDOW_MS) this.fsSeenWindow.delete(k)
      }
    }
    if (this.hotFsPaths.has(frame.path)) {
      if (this.isFsHot(frame.path, now)) {
        // 热路径：并入 pending（同路径保最新帧），trailing flush 合并发射
        this.pendingFs.set(frame.path, frame)
        this.scheduleFsFlush()
        return
      }
      // 冷却（窗内发射数已不足阈值）→ 退热，本帧起恢复即时发射
      this.hotFsPaths.delete(frame.path)
    }
    this.emitFsTrace(frame)
    this.noteFsEmission(frame.path, now)
  }

  /** 单条 fs trace 发射（形态与改前逐字节一致——语义零改）。 */
  private emitFsTrace(frame: { root: string; path: string; kind: string }): void {
    this.deps.emitTrace({
      kind: 'fs',
      path: frame.path,
      agent: 'filesystem',
      session_id: frame.root,
      summary: `${frame.kind}: ${frame.path}`,
      ts: this.deps.now(),
      event_id: this.deps.newEventId()
    })
  }

  /** 热判定（顺带剪枝：仅保留窗内发射时间戳——数组有界）。 */
  private isFsHot(path: string, now: number): boolean {
    const emits = this.fsPathEmits.get(path)
    if (!emits) return false
    let drop = 0
    while (drop < emits.length && now - emits[drop] >= FS_CHURN_WINDOW_MS) drop += 1
    if (drop > 0) emits.splice(0, drop)
    return emits.length >= FS_CHURN_THRESHOLD
  }

  /** 发射记账（达阈值入热；超限清扫陈旧路径——Map 有界）。 */
  private noteFsEmission(path: string, now: number): void {
    const emits = this.fsPathEmits.get(path) ?? []
    emits.push(now)
    while (emits.length > 0 && now - emits[0] >= FS_CHURN_WINDOW_MS) emits.shift()
    this.fsPathEmits.set(path, emits)
    if (emits.length >= FS_CHURN_THRESHOLD) this.hotFsPaths.add(path)
    if (this.fsPathEmits.size > SEEN_SET_MAX) {
      for (const [p, arr] of this.fsPathEmits) {
        const lastAt = arr[arr.length - 1]
        if (lastAt === undefined || now - lastAt >= FS_CHURN_WINDOW_MS) this.fsPathEmits.delete(p)
      }
    }
  }

  /** 单一 trailing flush 定时器（首个 pending 起算 FS_CHURN_FLUSH_MS；窗内持续帧不重置——批量化）。 */
  private scheduleFsFlush(): void {
    if (this.fsFlushTimer) return
    this.fsFlushTimer = setTimeout(() => {
      this.fsFlushTimer = null
      this.flushFsPending()
    }, FS_CHURN_FLUSH_MS)
  }

  /** 批量 flush：每路径恰 1 条（内容 = 窗内最新帧）。 */
  private flushFsPending(): void {
    if (this.pendingFs.size === 0) return
    const frames = [...this.pendingFs.values()]
    this.pendingFs.clear()
    const now = Date.now()
    for (const frame of frames) {
      this.emitFsTrace(frame)
      this.noteFsEmission(frame.path, now)
    }
  }
}
