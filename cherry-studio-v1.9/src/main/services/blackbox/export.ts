/**
 * services/blackbox/export.ts——诊断导出（f9 T7/P6，cherry 主进程侧）。
 *
 * 规格唯一权威 = 融合稿 §八 + ipc.schema.json @1.1.0（blackbox:exportDiagnostics invoke
 * + blackbox:export-progress 推送通道）。本文件零契约变更、零 electron import
 * （deps 全注入，vitest node 环境可测；生产装配 = ./index.ts）。
 *
 * 导出包（用户选定 targetDir 下新建 blackbox_YYYYMMDD_HHmmss/）：
 * ├── snapshot.json   采集时刻全量真相快照（脱敏后；缺失字段 null + reason，不省略不填默认值）
 * ├── instance.json   来源实例标识（F21 R9-1a；present + instanceTag/mode/spectrumOffset/pid/ports
 * │                    ——与 R8-3 徽标同真身 EurekaInstanceLauncher.getInstanceInfo；未注入 =
 * │                    present:false + reason，不静默缺文件。**不进 snapshot.json**——
 * │                    snapshot.schema @1.8.0 冻结 additionalProperties:false，契约位走 s0601 另议）
 * ├── timeline.jsonl  事件环缓冲逐行 + 末行 seq 游标（零丢帧对账）
 * ├── bringup.log     启动演出逐项真实耗时表（BringupRecorder 首就绪帧记录）
 * ├── app_log_tail.txt 主进程文件日志尾（末 200 行，去噪 + 语义分级，逐行脱敏；1.8.0 E57-e）
 * ├── tree.json                会话树重建（1.8.0 E57-a；节点=会话、边=parent——V 判据载体）
 * ├── state-timeline.json      状态转移时间线（1.8.0 E57-b；三 scope 结构化 {from,to,asOf,evidence}）
 * ├── envelope-metrics.json    信封度量（1.8.0 E57-c；pythonJsonDumpsBytes 口径对齐 SB0 M1 基线）
 * ├── anomalies.json           异常检出（1.8.0 E57-d；五类检出 + detectors 三值状态）
 * └── README.txt      模板化事实摘要（字符串模板拼装，非 LLM 生成——固定输入得固定输出）
 *
 * 隐私口径（#9 裁决）：路径只留末段文件名（deepSanitizeExport 递归过 collector 同一
 * sanitizeSummary，不另起实现）；提示词片段不进导出包（结构性：导出只读 snapshot/事件缓冲，
 * 从不读取 rationale 等提示词载体）。进度反馈（#19）：sanitizing→sanitized→exported
 * 一次性事件驱动推送，非装饰性周期动画。
 *
 * 纪律：导出是只读操作的延伸——不写任何业务状态；失败归一抛 BlackboxExportError
 * （携带契约错误码），由 IPC 层转 BlackboxError，绝不抛穿为未分类异常。
 */
import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import { sanitizeSummary, THRESHOLDS } from '@eureka/blackbox'
import type { BlackboxSnapshot, ChainFrame, ChainMember } from '@eureka/blackbox'
import { CHAIN_ORDER, MEMBER_DISPLAY, translateReason } from '@eureka/blackbox'

import {
  APP_ERROR_DIGEST_ABSENT_REASON,
  deepSanitizeDiagnosticReport,
  makeAbsentAppErrorDigest,
  makeAbsentTargetDiagnostics,
  TARGET_DIAGNOSTICS_ABSENT_REASON
} from './targetDiagnostics'
import type {
  AppErrorDigestReport,
  DataDirInfo,
  PortDiagnostics,
  TargetDiagnosticsReport
} from './targetDiagnostics'

/** 契约错误码子集（ipc.schema errorCodes 全集见 ./index.ts BLACKBOX_ERRORS）。 */
export type ExportErrorCode = 'BLACKBOX_INVALID_PAYLOAD' | 'BLACKBOX_EXPORT_FAILED'

/** 导出失败归一形态：携带契约错误码，IPC 层据此转 BlackboxError。 */
export class BlackboxExportError extends Error {
  constructor(
    public readonly code: ExportErrorCode,
    message: string
  ) {
    super(`[${code}] ${message}`)
    this.name = 'BlackboxExportError'
  }
}

/** 导出脱敏进度帧（ipc.schema PushChannel ExportProgressFrame 内联载荷，#19）。 */
export type ExportProgressStage = 'sanitizing' | 'sanitized' | 'exported'

// ---------------------------------------------------------------------------
// BringupRecorder——启动演出探针就绪帧有界缓冲（orchestrator 消费侧）
// ---------------------------------------------------------------------------

/** 单成员首就绪记录：首个非 UNKNOWN 判定即为就绪帧（FAILED 也是真实判定，诚实记录）。 */
export interface BringupEntry {
  member: ChainMember
  state: string
  readyAtMs: number
  sinceStartMs: number
}

/** 原始链帧摘要环条目（审计余量，FIFO 淘汰）。 */
interface BringupFrameDigest {
  sentAtMs: number
  nodeStates: string
  lineState: string
}

/**
 * 有界 bringup 环形缓冲（容量论证见变更文档 20260918_模块10_诊断导出.md §一）：
 * - 首就绪表：member 键控，上界 = 链成员数 5（契约 chainSegments 钉死），O(5) 天然有界；
 * - 帧摘要环：容量 64（= 32s 窗口 @500ms，覆盖启动演出全程 + 余量），FIFO 淘汰最旧。
 * 零定时器、零 fs watcher、零业务状态写副作用（tasks.md §四 纪律 5/6）。
 */
export class BringupRecorder {
  /** 帧摘要环容量（FIFO）。 */
  static readonly DIGEST_CAPACITY = 64

  private readonly startedAtMs: number
  private readonly firstReady = new Map<ChainMember, BringupEntry>()
  private readonly digests: BringupFrameDigest[] = []

  constructor(startedAtMs: number) {
    this.startedAtMs = startedAtMs
  }

  /** 链帧观察者（生产挂接点 = index.ts emitFrame 闭包内，blackbox:chain 帧过手处）。 */
  observeChainFrame(frame: ChainFrame): void {
    for (const node of frame.nodes) {
      if (node.state !== 'UNKNOWN' && !this.firstReady.has(node.member)) {
        this.firstReady.set(node.member, {
          member: node.member,
          state: node.state,
          readyAtMs: node.asOfMs,
          sinceStartMs: node.asOfMs - this.startedAtMs
        })
      }
    }
    this.digests.push({
      sentAtMs: frame.sentAtMs,
      nodeStates: frame.nodes.map((n) => `${n.member}=${n.state}`).join(' '),
      lineState: frame.chainLine.state
    })
    if (this.digests.length > BringupRecorder.DIGEST_CAPACITY) {
      this.digests.splice(0, this.digests.length - BringupRecorder.DIGEST_CAPACITY)
    }
  }

  /** 首就绪表（按契约链序输出；未就绪成员不出现，由格式化层显式补 null 行）。 */
  get entries(): BringupEntry[] {
    const out: BringupEntry[] = []
    for (const member of CHAIN_ORDER) {
      const e = this.firstReady.get(member)
      if (e) out.push(e)
    }
    return out
  }

  get startedAt(): number {
    return this.startedAtMs
  }

  /** 帧摘要环只读快照（审计余量消费面）。 */
  get digestRing(): readonly BringupFrameDigest[] {
    return this.digests
  }
}

// ---------------------------------------------------------------------------
// 依赖注入面与编排
// ---------------------------------------------------------------------------

export interface DiagnosticsExportDeps {
  /** 全量真相快照源（生产 = orchestrator.getSnapshot，不经电平闸门）。 */
  getSnapshot(): Promise<BlackboxSnapshot>
  /** bringup 缓冲（生产 = registerBlackboxRuntime 期创建的 BringupRecorder 单例）。 */
  bringup: BringupRecorder
  /** 时钟（导出目录命名与帧时刻）。 */
  nowMs(): number
  /** 进度推送（#19；生产 = webContents.send(blackbox:export-progress)；发送失败不阻断导出）。 */
  emitProgress(stage: ExportProgressStage, atMs: number): void
  /**
   * 主进程文件日志尾源（1.4.0 E29-β P2-B/G8 可选；1.7.0 E50-c 升级为去噪形态）：
   * 返回 { lines = 去噪后尾 N 行, rawTailCount = 过滤前尾窗行数, noiseFiltered = 滤除的噪声行数 }；
   * 缺省 = 不产 app_log_tail.txt 的内容行（仍写文件头，status=unavailable）。逐行脱敏由导出侧统一执行。
   */
  appLogTail?: (maxLines: number) => AppLogTailResult | null
  /**
   * 来源实例标识源（F21 R9-1a 可选；生产 = eurekaInstanceLauncher.getInstanceInfo——
   * 与徽标同真身）。缺省 = instance.json 写 present:false + reason（诚实缺席）。
   */
  instanceInfo?: () => ExportInstanceInfo | null
  /**
   * 目标机诊断源（可选；生产 = ./index.ts 真实只读 collector，测试 = fixture）。
   * 缺省 = target-diagnostics.json 写 absent:true + reason（不静默空文件）；异常/超时 fail-open。
   */
  targetDiagnostics?: () => Promise<TargetDiagnosticsReport | null> | TargetDiagnosticsReport | null
  /**
   * app 日志错误摘要源（可选；生产 = ./index.ts 扫描 userData/logs 最近 app.*.log 尾窗）。
   * 缺省 = app-error-digest.json 写 absent:true + reason；异常/超时 fail-open。
   */
  appErrorDigest?: () => Promise<AppErrorDigestReport | null> | AppErrorDigestReport | null
}

/** 现场采集保护窗（单源最多 2s，失败/超时只落 absent，不阻断导出；对齐「不阻塞主流程 >~2s」）。 */
const LIVE_DIAGNOSTICS_COLLECT_TIMEOUT_MS = 2000

/** app_log_tail 去噪读数（1.7.0 E50-c）：过滤后行 + 透明统计（去噪不静默）。 */
export interface AppLogTailResult {
  /** 去噪后取尾 maxLines 行。 */
  lines: string[]
  /** 过滤前尾窗总行数（统计头用）。 */
  rawTailCount: number
  /** 被滤除的噪声行数（统计头用）。 */
  noiseFiltered: number
}

/**
 * 来源实例标识（F21 R9-1a，2026-10-07 人类裁决「导出须能识别实例」）——导出侧消费契约。
 * 生产真身 = EurekaInstanceLauncher.getInstanceInfo()（与 R8-3 顶栏徽标 / EurekaInstance_GetInfo
 * IPC 同一单例同一方法——单一真相源，不新增第二真相源）。此处只钉消费字段（结构子类型兼容），
 * 不跨层 import launcher 类型。
 */
export interface ExportInstanceInfo {
  /** 实例 tag（baseline=dev-default / 多开=dev-100… / 自迭代=self-iteration-20000…）。 */
  instanceTag: string
  /** 实例形态（launcher 真身投影：'dev' | 'self-iteration'）。 */
  mode: string
  /** 端口谱偏移（0 = baseline）。 */
  spectrumOffset: number
  pid?: number
  ports?: Record<string, unknown>
}

/** instance.json 缺席原因词表（fail-visible：未注入宿主源，不静默缺文件）。 */
export const INSTANCE_INFO_ABSENT_REASON = 'instance_info_not_injected'

/**
 * app_log_tail 噪声行判定（1.7.0 E50-c / OB-55 缺口③）——窄规则三条件与：
 * JSON 日志行 ∧ level=debug ∧ message 精确等于 "isRunning check"（SA0 实证 2Hz 噪声，
 * 200 行预算被吃 88%：evidence/SB7+/e50/e50c_noise_baseline.txt noise=176/200）。
 * 窄规则防误杀：其他 debug 行（如 Listing child sessions）有归因价值，保留。
 */
export function isAppLogNoiseLine(line: string): boolean {
  if (!line.startsWith('{') || !line.endsWith('}')) return false
  try {
    const obj = JSON.parse(line) as { level?: unknown; message?: unknown }
    return obj.level === 'debug' && obj.message === 'isRunning check'
  } catch {
    return false
  }
}

/** 噪声过滤（先滤后取尾由调用侧执行；本函数返回 kept 与计数）。 */
export function denoiseAppLogLines(lines: string[]): { kept: string[]; noiseFiltered: number } {
  const kept = lines.filter((l) => !isAppLogNoiseLine(l))
  return { kept, noiseFiltered: lines.length - kept.length }
}

export interface DiagnosticsExportResult {
  exportPath: string
  redaction: { pathTailOnly: true; promptExcluded: true }
}

/**
 * 导出编排：取快照 → sanitizing → 脱敏 → sanitized → 写四件 → exported。
 * 抛 BlackboxExportError（INVALID_PAYLOAD / EXPORT_FAILED），不抛穿未分类异常。
 */
export async function runDiagnosticsExport(
  deps: DiagnosticsExportDeps,
  targetDir: string
): Promise<DiagnosticsExportResult> {
  if (typeof targetDir !== 'string' || targetDir.trim().length === 0) {
    throw new BlackboxExportError('BLACKBOX_INVALID_PAYLOAD', 'targetDir 须为非空字符串')
  }
  const emit = (stage: ExportProgressStage) => {
    try {
      deps.emitProgress(stage, deps.nowMs())
    } catch {
      // 进度是反馈不是真相：推送失败不阻断导出（#19 一次性事件驱动）
    }
  }
  try {
    const snapshot = await deps.getSnapshot()
    emit('sanitizing')
    const sanitized = deepSanitizeExport(snapshot)
    emit('sanitized')
    const dirName = `blackbox_${formatDirTimestamp(deps.nowMs())}`
    const exportPath = join(targetDir, dirName)
    await mkdir(exportPath, { recursive: true })
    await writeFile(join(exportPath, 'snapshot.json'), buildSnapshotJson(sanitized), 'utf8')
    await writeFile(join(exportPath, 'timeline.jsonl'), buildTimelineJsonl(sanitized), 'utf8')
    await writeFile(join(exportPath, 'bringup.log'), buildBringupLog(deps.bringup, sanitized), 'utf8')
    await writeFile(join(exportPath, 'app_log_tail.txt'), buildAppLogTail(deps.appLogTail?.(200) ?? null), 'utf8')
    // 1.8.0（E57）：导出包 v2 四新文件（各 = 脱敏后对应快照节原文；节缺席〔数据源
    // 不可达〕写显式说明头——同 app_log_tail 先例，不静默空文件）
    await writeFile(join(exportPath, 'tree.json'), buildV2SectionJson(sanitized.tree, 'tree'), 'utf8')
    await writeFile(join(exportPath, 'state-timeline.json'), buildV2SectionJson(sanitized.stateTimeline, 'stateTimeline'), 'utf8')
    await writeFile(join(exportPath, 'envelope-metrics.json'), buildV2SectionJson(sanitized.envelopeMetrics, 'envelopeMetrics'), 'utf8')
    await writeFile(join(exportPath, 'anomalies.json'), buildV2SectionJson(sanitized.anomalies, 'anomalies'), 'utf8')
    // F21 R9-1a：来源实例标识独立文件（不进 snapshot——契约冻结；present/absent 两形态不静默）
    const instanceInfo = safeInstanceInfo(deps)
    await writeFile(join(exportPath, 'instance.json'), buildInstanceJson(instanceInfo, deps.nowMs()), 'utf8')
    // 2026-12-20（模块10 导出增强）：目标机诊断 + 应用日志错误摘要（可选注入；fail-open 两态）
    const collectedAtMs = deps.nowMs()
    const [targetDiagnostics, appErrorDigest] = await Promise.all([
      collectTargetDiagnosticsSafe(deps, collectedAtMs),
      collectAppErrorDigestSafe(deps, collectedAtMs)
    ])
    await writeFile(join(exportPath, 'target-diagnostics.json'), buildTargetDiagnosticsJson(targetDiagnostics), 'utf8')
    await writeFile(join(exportPath, 'app-error-digest.json'), buildAppErrorDigestJson(appErrorDigest), 'utf8')
    await writeFile(
      join(exportPath, 'README.txt'),
      buildReadmeTxt(sanitized, deps.bringup, instanceInfo, targetDiagnostics, appErrorDigest),
      'utf8'
    )
    emit('exported')
    return { exportPath, redaction: { pathTailOnly: true, promptExcluded: true } }
  } catch (e) {
    if (e instanceof BlackboxExportError) throw e
    throw new BlackboxExportError('BLACKBOX_EXPORT_FAILED', `诊断导出失败：${String(e)}`)
  }
}

// ---------------------------------------------------------------------------
// 现场诊断采集（可选注入 + 超时/异常 fail-open）
// ---------------------------------------------------------------------------

type CollectOutcome<T> = { ok: true; value: T } | { ok: false; kind: 'timeout' | 'failed'; error: string }

async function runCollectorWithTimeout<T>(fn: () => Promise<T> | T, timeoutMs: number): Promise<CollectOutcome<T>> {
  let timer: ReturnType<typeof setTimeout> | undefined
  try {
    const work = Promise.resolve().then(fn)
    const timeout = new Promise<never>((_, reject) => {
      timer = setTimeout(() => reject(new Error('collector_timeout')), timeoutMs)
    })
    const value = await Promise.race([work, timeout])
    return { ok: true, value }
  } catch (e) {
    const timeoutHit = e instanceof Error && e.message === 'collector_timeout'
    const message = e instanceof Error ? e.message : String(e)
    return { ok: false, kind: timeoutHit ? 'timeout' : 'failed', error: message }
  } finally {
    if (timer !== undefined) clearTimeout(timer)
  }
}

function collectorReason(base: string, variant: 'timeout' | 'failed' | 'null_result'): string {
  return `${base.replace(/_not_injected$/, '')}_${variant}`
}

async function collectTargetDiagnosticsSafe(
  deps: DiagnosticsExportDeps,
  capturedAtMs: number
): Promise<TargetDiagnosticsReport> {
  if (typeof deps.targetDiagnostics !== 'function') {
    return makeAbsentTargetDiagnostics(TARGET_DIAGNOSTICS_ABSENT_REASON, capturedAtMs)
  }
  const outcome = await runCollectorWithTimeout(() => deps.targetDiagnostics!(), LIVE_DIAGNOSTICS_COLLECT_TIMEOUT_MS)
  if (!outcome.ok) {
    return makeAbsentTargetDiagnostics(
      collectorReason(TARGET_DIAGNOSTICS_ABSENT_REASON, outcome.kind),
      capturedAtMs,
      outcome.error
    )
  }
  if (outcome.value === null || outcome.value === undefined) {
    return makeAbsentTargetDiagnostics(
      collectorReason(TARGET_DIAGNOSTICS_ABSENT_REASON, 'null_result'),
      capturedAtMs
    )
  }
  return deepSanitizeDiagnosticReport(outcome.value)
}

async function collectAppErrorDigestSafe(
  deps: DiagnosticsExportDeps,
  capturedAtMs: number
): Promise<AppErrorDigestReport> {
  if (typeof deps.appErrorDigest !== 'function') {
    return makeAbsentAppErrorDigest(APP_ERROR_DIGEST_ABSENT_REASON, capturedAtMs)
  }
  const outcome = await runCollectorWithTimeout(() => deps.appErrorDigest!(), LIVE_DIAGNOSTICS_COLLECT_TIMEOUT_MS)
  if (!outcome.ok) {
    return makeAbsentAppErrorDigest(
      collectorReason(APP_ERROR_DIGEST_ABSENT_REASON, outcome.kind),
      capturedAtMs,
      outcome.error
    )
  }
  if (outcome.value === null || outcome.value === undefined) {
    return makeAbsentAppErrorDigest(collectorReason(APP_ERROR_DIGEST_ABSENT_REASON, 'null_result'), capturedAtMs)
  }
  return deepSanitizeDiagnosticReport(outcome.value)
}

/** target-diagnostics.json 全文（缩进 2；absent 形态同样合法 JSON）。 */
export function buildTargetDiagnosticsJson(report: TargetDiagnosticsReport): string {
  return JSON.stringify(report, null, 2) + '\n'
}

/** app-error-digest.json 全文（缩进 2；absent 形态同样合法 JSON）。 */
export function buildAppErrorDigestJson(report: AppErrorDigestReport): string {
  return JSON.stringify(report, null, 2) + '\n'
}

// ---------------------------------------------------------------------------
// 纯函数格式化器（固定输入得固定输出；README 模板化纪律的可测面）
// ---------------------------------------------------------------------------

/** #9 脱敏：递归对导出快照全部字符串过 collector 同一 sanitizeSummary（路径只留末段）。 */
export function deepSanitizeExport<T>(value: T): T {
  if (typeof value === 'string') return sanitizeSummary(value) as T
  if (Array.isArray(value)) return value.map((v) => deepSanitizeExport(v)) as T
  if (value !== null && typeof value === 'object') {
    const out: Record<string, unknown> = {}
    for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
      out[k] = deepSanitizeExport(v)
    }
    return out as T
  }
  return value
}

/** snapshot.json 全文（缩进 2，人类可读 + 机器可复核）。 */
export function buildSnapshotJson(snapshot: BlackboxSnapshot): string {
  return JSON.stringify(snapshot, null, 2) + '\n'
}

// ---------------------------------------------------------------------------
// F21 R9-1a：来源实例标识（instance.json + README 实例行）
// ---------------------------------------------------------------------------

/**
 * 实例源安全读取（黑盒不进关键路径纪律：源抛异常/返回 null = 诚实缺席，
 * 不炸导出主流程）；返回值形状不合（instanceTag 非非空串）同样视为缺席不冒充。
 */
export function safeInstanceInfo(deps: DiagnosticsExportDeps): ExportInstanceInfo | null {
  if (typeof deps.instanceInfo !== 'function') return null
  try {
    const info = deps.instanceInfo()
    if (info === null || typeof info !== 'object') return null
    if (typeof info.instanceTag !== 'string' || info.instanceTag.length === 0) return null
    return info
  } catch {
    return null
  }
}

/**
 * instance.json 全文（present 形态 = 标识 + 快照时刻；absent = reason——
 * 同 buildV2SectionJson 哲学：机读可判，不静默空文件）。
 */
export function buildInstanceJson(info: ExportInstanceInfo | null, capturedAtMs: number): string {
  if (info === null) {
    return JSON.stringify({ present: false, reason: INSTANCE_INFO_ABSENT_REASON }, null, 2) + '\n'
  }
  return JSON.stringify({ present: true, ...info, capturedAtMs }, null, 2) + '\n'
}

/** README 实例标识行（与 instance.json 同源同值：在场透传 / 缺席 null + reason 不冒充）。 */
export function buildInstanceTagLine(info: ExportInstanceInfo | null): string {
  if (info === null) {
    return `实例标识: null（${INSTANCE_INFO_ABSENT_REASON}）`
  }
  return `实例标识: ${info.instanceTag}（mode=${info.mode}，offset=${info.spectrumOffset}）`
}

/**
 * 1.8.0（E57）：v2 节文件全文。节在场 = 脱敏后原文（缩进 2）；节缺席（数据源不可达，
 * 如 host 无 sessions 源时 tree 缺席）= 显式说明头（`{ "absent": true, "reason": ... }`
 * 形态 JSON——机读可判，不静默空文件，同 app_log_tail 先例哲学）。
 */
export function buildV2SectionJson(section: unknown, sectionName: string): string {
  if (section === undefined || section === null) {
    return JSON.stringify({ absent: true, reason: `snapshot_section_absent:${sectionName}`, note: '数据源不可达或宿主未注入（降级容忍——见 snapshot.schema.json 1.8.0 该节 description）' }, null, 2) + '\n'
  }
  return JSON.stringify(section, null, 2) + '\n'
}

// ---------------------------------------------------------------------------
// 1.8.0（E57-e）：app_log_tail 语义分级（E50 去噪之上）
// ---------------------------------------------------------------------------

/** 语义类别词表（窄规则关键词映射；未命中 = unknown——不冒充）。 */
export type LogSemanticCategory = 'kernel' | 'session' | 'governance' | 'watcher' | 'bridge' | 'app' | 'unknown'

/** 语义分级行（category + 会话归属提取 + role/depth 当前不可得显式 `-`）。 */
export interface SemanticLogLine {
  level: string
  category: LogSemanticCategory
  sessionId: string | null
  line: string
}

/**
 * 单行语义分级：JSON 日志行 → {level, category, sessionId}；非 JSON 行 category=unknown。
 * 窄规则防误杀：message 关键词按优先级映射（session > governance > kernel > watcher > bridge），
 * 命中词全部来自本仓主进程日志实词（E50/SA0 实测样本）。
 */
export function classifyLogLine(line: string): SemanticLogLine {
  if (line.startsWith('{') && line.endsWith('}')) {
    try {
      const obj = JSON.parse(line) as { level?: unknown; message?: unknown }
      const level = typeof obj.level === 'string' ? obj.level : '-'
      const msg = typeof obj.message === 'string' ? obj.message : ''
      let category: LogSemanticCategory = 'unknown'
      if (/session|subagent|child/i.test(msg)) category = 'session'
      else if (/governance|Homura|Geass|GN-004|Madoka|submission/i.test(msg)) category = 'governance'
      else if (/kernel|SSE|event/i.test(msg)) category = 'kernel'
      else if (/watch|frame/i.test(msg)) category = 'watcher'
      else if (/bridge|8770|u0/i.test(msg)) category = 'bridge'
      else if (msg !== '') category = 'app'
      const ses = /\b(ses_[A-Za-z0-9]+)\b/.exec(msg) ?? /\b(session_\d+_[A-Za-z0-9]+)\b/.exec(msg)
      return { level, category, sessionId: ses !== null ? ses[1] : null, line }
    } catch {
      // 落入下方 unknown 形态
    }
  }
  return { level: '-', category: 'unknown', sessionId: /\b(ses_[A-Za-z0-9]+)\b/.exec(line)?.[1] ?? null, line }
}

/**
 * 语义化 + 同类采样：按 (category, sessionId) 连续重复聚合一行为 `×N`（设计 §7.5
 * 「按 (role, state) 采样」的当前可得近似——role/depth 为 F14a 四轴字段，日志行内
 * 当前不可得，前缀显式 `-` 标注不冒充；E53 落地后经同一路径自然补全）。
 */
export function semanticizeAppLogLines(lines: string[]): Array<{ prefix: string; line: string; count: number }> {
  const out: Array<{ prefix: string; line: string; count: number }> = []
  for (const raw of lines) {
    const c = classifyLogLine(raw)
    // #9 脱敏在最终拼装处统一执行；prefix 不含路径/正文
    const prefix = `[${c.level}][${c.category}] ses=${c.sessionId ?? '-'} role=- depth=-`
    const last = out[out.length - 1]
    if (last !== undefined && last.prefix === prefix && last.line === raw) {
      last.count += 1 // 同 (level,category,sessionId) 且同原文的连续行聚合计数
      continue
    }
    out.push({ prefix, line: raw, count: 1 })
  }
  return out
}

/** timeline.jsonl：事件环缓冲逐行（seq 有序）+ 末行 seq 游标（零丢帧对账，判据③）。 */
export function buildTimelineJsonl(snapshot: BlackboxSnapshot): string {
  const lines = snapshot.eventTail.events.map((e) => JSON.stringify(e))
  lines.push(
    JSON.stringify({
      kind: 'cursor',
      seqCursor: snapshot.eventTail.seqCursor,
      channelAlive: snapshot.eventTail.channelAlive,
      capturedAtMs: snapshot.meta.capturedAtMs
    })
  )
  return lines.join('\n') + '\n'
}

/**
 * app_log_tail.txt——主进程文件日志尾（1.4.0 E29-β P2-B/G8；1.7.0 E50-c 去噪；
 * 1.8.0 E57-e 语义分级）。三级流水：去噪（E50-c 窄规则）→ 语义分级（每行前缀
 * `[level][category] ses=<id|-> role=- depth=-`——role/depth 当前不可得显式 `-`）→
 * 同 (prefix, 原文) 连续聚合计数 ×N。去噪在**导出侧统一收口**（幂等——已去噪输入
 * actualFiltered=0 不影响统计），统计取 max(声明值, 实际值) 不撒谎。input=null →
 * 源不可达，写显式说明行（不静默空文件）。统计头四计数（raw_tail / noise_filtered /
 * kept / semantic_lines）使去噪与分级透明可审计。
 */
export function buildAppLogTail(input: (AppLogTailResult & { noiseFiltered?: number }) | null): string {
  if (input === null) {
    return [
      '# blackbox app log tail（主进程文件日志尾，逐行脱敏——#9：路径只留末段）',
      '# lines=0 status=unavailable',
      '# 源不可达：未注入 appLogTail 读数（宿主未接日志源）'
    ].join('\n') + '\n'
  }
  const { kept, noiseFiltered: actual } = denoiseAppLogLines(input.lines)
  const noiseFiltered = Math.max(input.noiseFiltered ?? 0, actual)
  const semantic = semanticizeAppLogLines(kept)
  const cats = new Map<string, number>()
  for (const s of semantic) cats.set(catOfPrefix(s.prefix), (cats.get(catOfPrefix(s.prefix)) ?? 0) + s.count)
  const catSummary = [...cats.entries()].map(([k, v]) => `${k}=${v}`).join(' ')
  const header = [
    '# blackbox app log tail（主进程文件日志尾，逐行脱敏——#9：路径只留末段）',
    `# lines=${semantic.length} status=ok raw_tail=${input.rawTailCount} noise_filtered(isRunning check debug)=${noiseFiltered} kept=${kept.length}`,
    `# semantic（1.8.0 E57-e 分级透明）: lines=${semantic.length} categories: ${catSummary}（role/depth 当前不可得，显式 -）`
  ]
  const body = semantic.map((s) => `${s.prefix}${s.count > 1 ? ` ×${s.count}` : ''} ${sanitizeSummary(s.line)}`)
  return header.concat(body).join('\n') + '\n'
}

/** prefix 内 category 字段提取（统计头用）。 */
function catOfPrefix(prefix: string): string {
  const m = /\]\[([a-z]+)\]/.exec(prefix)
  return m !== null ? m[1] : 'unknown'
}

/** bringup.log：启动演出逐项真实耗时表（阶段名 + 态 + 耗时；未就绪成员显式 null 行）。 */
export function buildBringupLog(bringup: BringupRecorder, snapshot: BlackboxSnapshot): string {
  const byMember = new Map(bringup.entries.map((e) => [e.member, e]))
  const lines: string[] = [
    '# blackbox bringup log（启动演出逐项真实耗时表）',
    `# startedAtMs=${bringup.startedAt} exportedAtMs=${snapshot.meta.capturedAtMs}`,
    '# 列: member<TAB>state<TAB>readyAtMs<TAB>sinceStartMs（state=UNKNOWN 表示全程未获就绪判定）'
  ]
  let allReady = true
  for (const member of CHAIN_ORDER) {
    const e = byMember.get(member)
    if (e) {
      lines.push(`${member}\t${e.state}\t${e.readyAtMs}\t${e.sinceStartMs}`)
    } else {
      allReady = false
      lines.push(`${member}\tUNKNOWN\tnull\tnull`)
    }
  }
  lines.push(`# status=${allReady ? 'complete' : 'incomplete'} digestRing=${bringup.digestRing.length}/${BringupRecorder.DIGEST_CAPACITY}`)
  return lines.join('\n') + '\n'
}

function pad2(n: number): string {
  return n < 10 ? `0${n}` : String(n)
}

/** 导出目录名时间戳（本地时区 YYYYMMDD_HHmmss；目录名不是真相载体，仅防覆盖）。 */
export function formatDirTimestamp(nowMs: number): string {
  const d = new Date(nowMs)
  return `${d.getFullYear()}${pad2(d.getMonth() + 1)}${pad2(d.getDate())}_${pad2(d.getHours())}${pad2(d.getMinutes())}${pad2(d.getSeconds())}`
}

/** uptime 格式化（HH:MM:SS；README 模板行用）。 */
export function formatUptime(uptimeMs: number): string {
  const totalSec = Math.floor(uptimeMs / 1000)
  const h = Math.floor(totalSec / 3600)
  const m = Math.floor((totalSec % 3600) / 60)
  const s = totalSec % 60
  return `${pad2(h)}:${pad2(m)}:${pad2(s)}`
}

function isoUtc(ms: number): string {
  return new Date(ms).toISOString()
}

function fmtMs(v: number | null): string {
  return v === null ? '—' : `${v}ms`
}

function fmtStateLatency(state: string, latencyMs: number | null): string {
  return `${state}，末次应答 ${fmtMs(latencyMs)}`
}

/**
 * 人读面 reason 双写（f9 措辞层 P3；变更档 §2.4 翻译表面覆盖导出包）：
 * 命中翻译表 → `原码（译名）`；未命中 → 原码（fail-visible，不吞不掩）。
 */
function fmtReason(code: string): string {
  const zh = translateReason(code)
  return zh === code ? code : `${code}（${zh}）`
}

function fmtBool(v: boolean | null | undefined): string {
  if (v === null || v === undefined) return 'null'
  return v ? 'true' : 'false'
}

function fmtNullableNumber(v: number | null | undefined): string {
  return typeof v === 'number' && Number.isFinite(v) ? String(v) : 'null'
}

/** README「目标机诊断」段（与 target-diagnostics.json 同源；摘要，不是全量）。 */
export function buildTargetDiagnosticsReadmeLines(report: TargetDiagnosticsReport | null | undefined): string[] {
  if (report === null || report === undefined) {
    return [`目标机诊断: null（${TARGET_DIAGNOSTICS_ABSENT_REASON}）——见 target-diagnostics.json`]
  }
  if (report.absent) {
    const err = report.error ? ` error=${report.error}` : ''
    return [`目标机诊断: absent=true reason=${report.reason ?? 'unknown'}${err}——见 target-diagnostics.json`]
  }
  const lines: string[] = []
  const app = report.app
  if (app) {
    lines.push(
      `app: version=${app.version ?? 'null'} isPackaged=${fmtBool(app.isPackaged)} platform=${app.platform ?? 'null'}/${app.arch ?? 'null'} instanceTag=${app.instanceTag ?? 'null'} mode=${app.mode ?? 'null'} offset=${app.spectrumOffset ?? 'null'}（source=${app.instanceSource}）`
    )
  } else {
    lines.push('app: null（app 节缺失）')
  }
  const m = report.modules
  if (m) {
    if (m.absent) {
      lines.push(`modules: absent=true reason=${m.reason ?? 'unknown'}`)
    } else {
      const missing = m.missingModules ?? []
      const extra = m.extraDirs ?? []
      const drift = (m.fileCountDrift ?? [])
        .map((d) => `${d.name}:${d.manifestFiles}→${d.actualFiles}(${d.diff >= 0 ? '+' : ''}${d.diff})`)
        .join(', ')
      lines.push(
        `modules: manifest可读=${fmtBool(m.manifestReadable)} manifest模块=${fmtNullableNumber(m.manifestModules)} 实盘目录=${fmtNullableNumber(m.actualModuleDirs)} 缺失=[${missing.length > 0 ? missing.join(', ') : '无'}] 额外=[${extra.length > 0 ? extra.join(', ') : '无'}] 文件数 manifest=${fmtNullableNumber(m.manifestFileCount)} 实盘=${fmtNullableNumber(m.actualFileCount)} diff=${fmtNullableNumber(m.fileCountDiff)} fileCountsMatch=${fmtBool(m.fileCountsMatch)} countsMatch=${fmtBool(m.countsMatch)}${m.manifestReason ? ` manifestReason=${m.manifestReason}` : ''}`
      )
      if (drift !== '') lines.push(`modules 文件数漂移: ${drift}`)
    }
  } else {
    lines.push('modules: null（modules 节缺失）')
  }
  const s = report.services
  if (s?.hsg) {
    lines.push(
      `hsg: port=${fmtNullableNumber(s.hsg.port)}（${s.hsg.portSource}）listening=${fmtBool(s.hsg.listening)} method=${s.hsg.probeMethod ?? 'null'}${s.hsg.reason ? ` reason=${s.hsg.reason}` : ''}`
    )
  } else {
    lines.push('hsg: null（services.hsg 缺失）')
  }
  const cui = s?.cui
  if (cui) {
    if (cui.absent) {
      lines.push(`cui: absent=true reason=${cui.reason ?? 'unknown'}`)
    } else {
      const rep = cui.report
      const repTxt =
        rep === undefined
          ? 'null'
          : rep.exists
            ? `${rep.fileName ?? 'report'}(readable=${fmtBool(rep.readable)}${rep.status !== undefined && rep.status !== null ? ` status=${rep.status}` : ''}${rep.updatedAt !== undefined && rep.updatedAt !== null ? ` updatedAt=${rep.updatedAt}` : ''}${rep.reason ? ` reason=${rep.reason}` : ''})`
            : `absent(${rep.reason ?? 'report_absent'})`
      lines.push(
        `cui: dir存在=${fmtBool(cui.dir?.exists)} 文件数=${fmtNullableNumber(cui.dir?.fileCount)} 非空=${fmtBool(cui.dir?.nonEmpty)} report=${repTxt}`
      )
    }
  } else {
    lines.push('cui: null（services.cui 缺失）')
  }
  const dd = report.dataDirs
  if (dd) {
    if (dd.absent) {
      lines.push(`dataDirs: absent=true reason=${dd.reason ?? 'unknown'}`)
    } else {
      const fmtDir = (name: string, d: DataDirInfo | undefined): string =>
        `${name}=${d ? `${d.exists ? 'present' : 'absent'}(files=${d.fileCount},nonEmpty=${d.nonEmpty})` : 'null'}`
      lines.push(
        `dataDirs: ${fmtDir('hsg', dd.hsg)} ${fmtDir('cui', dd.cui)} ${fmtDir('aux(旧)', dd.aux)} ${fmtDir('auxiliary', dd.auxiliary)} ${fmtDir('bridge', dd.bridge)} ${fmtDir('kernel', dd.kernel)}`
      )
    }
  } else {
    lines.push('dataDirs: null（dataDirs 节缺失）')
  }
  const ports = report.ports
  if (ports) {
    const fmtPort = (name: string, p: PortDiagnostics | undefined): string =>
      p
        ? `${name} expected=${fmtNullableNumber(p.expected)}(${p.expectedSource ?? 'null'}) actual=${fmtNullableNumber(p.actual)}(${p.actualSource ?? 'null'}) listening=${fmtBool(p.listening)}${p.reason ? `(${p.reason})` : ''}`
        : `${name}=null`
    lines.push(
      `ports: ${fmtPort('api', ports.api)}; ${fmtPort('kernel', ports.kernel)}; ${fmtPort('bridge', ports.bridge)}（runtime_ports可读=${fmtBool(ports.runtimePortsReadable)} sidecar=${fmtBool(ports.bridgeSidecarPresent)}）`
    )
  } else {
    lines.push('ports: null（ports 节缺失）')
  }
  const warnings = report.warnings ?? []
  lines.push(
    `overall: status=${report.overall?.status ?? 'unknown'} warnings=${warnings.length}${warnings.length > 0 ? ` top=[${warnings.slice(0, 5).join(' | ')}]` : ''}`
  )
  return lines
}

/** README「错误摘要」段（与 app-error-digest.json 同源；top 指纹计数，尤其 ENOENT/spawn）。 */
export function buildAppErrorDigestReadmeLines(report: AppErrorDigestReport | null | undefined): string[] {
  if (report === null || report === undefined) {
    return [`错误摘要: null（${APP_ERROR_DIGEST_ABSENT_REASON}）——见 app-error-digest.json`]
  }
  if (report.absent) {
    const err = report.error ? ` error=${report.error}` : ''
    return [`错误摘要: absent=true reason=${report.reason ?? 'unknown'}${err}——见 app-error-digest.json`]
  }
  const lines: string[] = []
  const files = report.scannedFiles ?? []
  const items = report.items ?? []
  const fileText = files
    .map((f) => `${f.name}:${f.readBytes}B${f.truncated ? ',截断' : ''}${f.error ? `,${f.error}` : ''}`)
    .join(', ')
  lines.push(
    `错误摘要: 扫描文件=${files.length}（${fileText || '无'}）readBytes=${report.readBytes ?? 0} totalErrorLines=${report.totalErrorLines ?? 0} noiseFiltered=${report.noiseFiltered ?? 0} 指纹组=${items.length}${report.truncatedGroups ? `（截断组 ${report.truncatedGroups}）` : ''}`
  )
  const counts: Record<string, number> = {}
  for (const it of items) counts[it.category] = (counts[it.category] ?? 0) + it.count
  const catText = ['ENOENT', 'spawn', 'i18n', 'kernel', 'bridge', 'other']
    .map((c) => `${c}=${counts[c] ?? 0}`)
    .join(' ')
  lines.push(`错误分类计数(top指纹): ${catText}`)
  if (items.length === 0) {
    lines.push('错误指纹: 0 条（日志未命中错误行）')
  } else {
    lines.push(`错误指纹 top${items.length}（按 count/最近排序）:`)
    for (const it of items.slice(0, 10)) {
      const sample = it.sample.length > 160 ? `${it.sample.slice(0, 160)}…` : it.sample
      lines.push(
        `  - ${it.count}× [${it.category}] level=${it.level ?? '-'} first=${it.firstSeen ?? 'null'} last=${it.lastSeen ?? 'null'} ${sample}`
      )
    }
    if (items.length > 10) lines.push(`  …（共 ${items.length} 条，全量见 app-error-digest.json）`)
  }
  return lines
}

/**
 * README.txt——模板化事实摘要（字符串模板拼装，非 LLM 生成；判据④）。
 * 每个值直接引用快照字段（导出物与界面同源、同样不可伪造——融合稿 §八）。
 */
export function buildReadmeTxt(
  snapshot: BlackboxSnapshot,
  bringup: BringupRecorder,
  instanceInfo?: ExportInstanceInfo | null,
  targetDiagnostics?: TargetDiagnosticsReport | null,
  appErrorDigest?: AppErrorDigestReport | null
): string {
  const lines: string[] = []
  const meta = snapshot.meta
  lines.push('eureka 黑盒诊断导出包')
  lines.push('====================')
  lines.push(`导出时刻: ${isoUtc(meta.capturedAtMs)}`)
  lines.push(buildInstanceTagLine(instanceInfo ?? null))
  lines.push(`主进程 uptime: ${formatUptime(meta.uptimeMs)}`)
  lines.push(`schema 版本: snapshot ${meta.schemaVersion} / ipc 1.2.1`)
  lines.push(`dist md5: blackbox=${meta.distMd5.blackbox ?? 'null'} idePanel=${meta.distMd5.idePanel ?? 'null'}`)
  lines.push('')
  lines.push('链与链线')
  lines.push('--------')
  const cl = snapshot.chainLine
  lines.push(`链线形态: ${cl.state}（PULSE AGE=${cl.pulseAgeMs === null ? 'null' : `${cl.pulseAgeMs}ms`}，T_path_ok=${cl.T_path_ok_ms}ms，判定时刻 ${isoUtc(cl.asOfMs)}）`)
  if (cl.pulseAgeMs === null) {
    lines.push('注: PULSE AGE 为渲染层本地计时（I5）；null = 渲染层未上报（fail-closed，不伪造——1.3.0 起由 blackbox:renderReport 通道填充）。')
  }
  // 1.3.0（E29-α P0-A）：渲染层观测面（rendererProbe 节呈现；缺席 = 渲染层从未上报）
  const rp = snapshot.rendererProbe
  if (rp !== undefined && rp !== null) {
    lines.push('')
    lines.push('渲染层观测（rendererProbe，1Hz 上报）')
    lines.push('--------------------------------')
    lines.push(`上报时刻: ${isoUtc(rp.asOfMs)}（reportAge=${rp.reportAgeMs ?? 'null'}ms${rp.reportAgeMs !== null && rp.reportAgeMs !== undefined && rp.reportAgeMs > 2000 ? '，>2s 通道疑似断流' : ''}）`)
    lines.push(`页面可见性: ${rp.visibility ?? 'null'}，白屏嫌疑: ${rp.blankSuspected === null || rp.blankSuspected === undefined ? 'null（未探测）' : rp.blankSuspected ? '是' : '否'}`)
    lines.push(`渲染层 PULSE AGE: ${rp.pulseAgeMs === null || rp.pulseAgeMs === undefined ? 'null' : `${rp.pulseAgeMs}ms`}，链线形态（渲染层判定）: ${rp.lineState ?? 'null'}`)
    lines.push(`事件循环阻塞: longTask 累计 ${rp.longTaskCount ?? 'null'} 次，最长 ${rp.longTaskMaxMs ?? 'null'}ms，p50=${rp.elDelayP50Ms ?? 'null'}ms p99=${rp.elDelayP99Ms ?? 'null'}ms（长任务时长分位口径）`)
    lines.push(`hydration 时刻: ${rp.hydratedAtMs === null || rp.hydratedAtMs === undefined ? 'null' : isoUtc(rp.hydratedAtMs)}`)
    // 1.7.0（E50-b / E31 未闭合项 4）：promptSubmit 人读行——数据一直在 snapshot，摘要补呈现
    const ps = rp.promptSubmit
    if (ps !== null && ps !== undefined) {
      const acceptedTxt = ps.accepted === null || ps.accepted === undefined ? 'null（在途）' : String(ps.accepted)
      lines.push(`prompt 提交（promptSubmit）: 最近一次 intent=${ps.intent} accepted=${acceptedTxt}${ps.error ? ` error=${ps.error}` : ''}；累计 submit=${ps.submitCount} fail=${ps.failCount}`)
    } else {
      lines.push('prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）')
    }
    // 2026-10-25：集群树 UI 观测面（模块12；契约位待 s0601——本行只读 rendererProbe.clusterTree）
    const ct = rp.clusterTree
    if (ct !== null && ct !== undefined) {
      const b = ct.buckets
      lines.push(
        `集群树 UI（clusterTree）: 面板${ct.open ? '打开' : '关闭'}（present=${ct.present}）trigger=${ct.triggerState ?? 'null'} 根=${ct.activeRootId ?? 'null'} 节点=${ct.nodeCount} 运行=${ct.runningCount} 终止=${ct.terminatedCount} 选中=${ct.selectedNodeId ?? 'null'}`
      )
      lines.push(
        `  终止事实（UI 投影）=${ct.terminalFactsCount} 归档快照=${ct.archivedSnapshotCount} 状态桶: running=${b.running} blocked=${b.blocked} requested=${b.requested} completed=${b.completed} terminated=${b.terminated} unknown=${b.unknown}`
      )
    } else {
      lines.push('集群树 UI（clusterTree）: 本包无读数（未接线或集群树 UI 未挂载，null 诚实——判读见 snapshot.rendererProbe）')
    }
  }
  const busByMember = new Map(snapshot.processBus.map((r) => [r.member, r]))
  CHAIN_ORDER.forEach((member, idx) => {
    const row = busByMember.get(member)
    if (row) {
      lines.push(`链位 ${idx + 1} ${MEMBER_DISPLAY[member]}: ${fmtStateLatency(row.state, row.latencyMs)}，asOf ${isoUtc(row.asOfMs)}`)
    } else {
      lines.push(`链位 ${idx + 1} ${MEMBER_DISPLAY[member]}: UNKNOWN，末次应答 —（无 processBus 行）`)
    }
  })
  lines.push('')
  lines.push('进程总线（6 行，空间序 = 链序 + DEV 第 6 位）')
  lines.push('----------------------------------------')
  for (const row of snapshot.processBus) {
    const extra = row.state === 'ABSENT' && row.enabledWhen ? `，启用条件: ${row.enabledWhen}` : ''
    lines.push(`${MEMBER_DISPLAY[row.member]}: ${fmtStateLatency(row.state, row.latencyMs)}，asOf ${isoUtc(row.asOfMs)}${extra}`)
  }
  lines.push('')
  lines.push('模块活跃矩阵')
  lines.push('------------')
  for (const cell of snapshot.moduleMatrix.cells) {
    const reason = cell.lastActivityAtMs === null && cell.reason ? `，原因: ${fmtReason(cell.reason)}` : ''
    const enabled = cell.state === 'ABSENT' && cell.enabledWhen ? `，启用条件: ${cell.enabledWhen}` : ''
    const last = cell.lastActivityAtMs === null ? 'null' : isoUtc(cell.lastActivityAtMs)
    lines.push(`${cell.unitId}: ${cell.state}，末次活动 ${last}${reason}${enabled}`)
  }
  lines.push('')
  lines.push('治理口（GATE / HUMAN）')
  lines.push('--------------------')
  const gov = snapshot.governance
  lines.push(`待人类裁决: ${gov.pendingCount === null ? `null（${fmtReason(gov.reason ?? 'unknown')}）` : `${gov.pendingCount} 项`}`)
  lines.push(`锁定根: ${gov.lockRoot ?? '无'}`)
  lines.push(`最近治理事件摘要: ${gov.lastEventSummary ?? 'null'}`)
  // 1.3.0（E29-α P0-C）：待裁决明细（列前 8 条防膨胀，全量计数兜底；缺席/不可达如实呈现）
  if (gov.pendingList === null || gov.pendingList === undefined) {
    lines.push(`待裁决明细: ${gov.pendingList === null ? 'null（与待裁决计数同因不可达）' : '本包未含（1.2.0 前旧快照形态）'}`)
  } else if (gov.pendingList.length === 0) {
    lines.push('待裁决明细: 0 条（新鲜窗内无待裁决项）')
  } else {
    lines.push(`待裁决明细: 共 ${gov.pendingList.length} 条（列前 8 条）`)
    for (const p of gov.pendingList.slice(0, 8)) {
      const parts = [p.submissionId]
      if (p.submissionType) parts.push(p.submissionType)
      if (p.status) parts.push(p.status)
      if (p.targetTail) parts.push(p.targetTail)
      if (p.ageMs !== null && p.ageMs !== undefined) parts.push(`age=${Math.round(p.ageMs / 1000)}s`)
      lines.push(`  - ${parts.join(' ')}`)
    }
  }
  // 1.3.0（E29-α P0-C）：委派子会话明细（双 id 空间并排——OB-34 id 混用归因面）
  // 1.7.0（E50-a）：采样口径 sampledFrom 显式呈现（recent_main_fallback 不冒充 active）
  const dlg = snapshot.delegation
  if (dlg !== undefined && dlg !== null) {
    lines.push(
      `委派子会话: 共 ${dlg.children.length} 条${dlg.reason ? `（${fmtReason(dlg.reason)}）` : ''}${dlg.sampledFrom ? `，采样口径=${dlg.sampledFrom}` : ''}`
    )
    for (const c of dlg.children.slice(0, 8)) {
      const ids = `核=${c.sessionId ?? 'null'} 行=${c.rowSessionId ?? 'null'}`
      const meta2 = [c.governanceType, c.source, c.status].filter((x) => x !== null && x !== undefined && x !== '')
      lines.push(`  - ${ids}${meta2.length > 0 ? ` ${meta2.join('/')}` : ''}`)
    }
  }
  // 1.7.0（E50-d / OB-55 缺口④）：watcher 自激对照（desired vs watched + 畸形根标注）
  const wa = snapshot.watcherAudit
  if (wa !== undefined && wa !== null) {
    lines.push('')
    lines.push('watcher 自激对照（watcherAudit，1.7.0 E50-d）')
    lines.push('------------------------------------------')
    const diff = wa.rootsDiff
    lines.push(
      `监听根对照: 期望 ${wa.desiredRoots === null || wa.desiredRoots === undefined ? 'null（源不可达）' : wa.desiredRoots.length} 个 / 实际 ${wa.watchedCount ?? (wa.watchedRoots?.length ?? 'null')} 个，missing=${diff ? diff.missing.length : '—'} extra=${diff ? diff.extra.length : '—'}（extra>0 = 整仓被观测信号；自激强度见下方 aggregatedCount）`
    )
    if (diff && (diff.missing.length > 0 || diff.extra.length > 0)) {
      if (diff.missing.length > 0) lines.push(`  缺失（期望有实际无）: ${diff.missing.slice(0, 8).join(' | ')}`)
      if (diff.extra.length > 0) lines.push(`  多余（实际监听但不在期望集）: ${diff.extra.slice(0, 8).join(' | ')}`)
    }
    if (wa.malformedRoots !== undefined && wa.malformedRoots.length > 0) {
      lines.push(`畸形根标注: ${wa.malformedRoots.length} 条（missing_separator=盘符无分隔符 / not_absolute=非绝对形态 / empty=空串）`)
      for (const m of wa.malformedRoots.slice(0, 8)) {
        lines.push(`  - ${m.root} → ${m.issue}（${m.scope} 侧）`)
      }
    } else {
      lines.push('畸形根标注: 0 条')
    }
    lines.push(`watcher 帧聚合累计（自激强度，源 eventTail.aggregatedCount）: ${snapshot.eventTail.aggregatedCount ?? 'null'}`)
  }
  // 1.4.0（E29-β P1-A）：回合作用域（turnTrace）——admitted（内核收到）与送模型可分
  const tt = snapshot.turnTrace
  if (tt !== undefined && tt !== null && tt.turns.length > 0) {
    lines.push('')
    lines.push('回合作用域（turnTrace，最近 N=32）')
    lines.push('-------------------------------')
    lines.push(`共 ${tt.turns.length} 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）`)
    for (const t of tt.turns.slice(-8)) {
      const gap =
        t.promptAdmittedAtMs != null && t.promptModelVisibleAtMs != null ? `${t.promptModelVisibleAtMs - t.promptAdmittedAtMs}ms` : '—'
      lines.push(
        `  - ${t.turnId} ses=${t.sessionId ?? 'null'} admitted=${t.promptAdmittedAtMs ?? 'null'} 送模型=${t.promptModelVisibleAtMs ?? 'null'} 差=${gap} step=${t.stepCount ?? 'null'} 首工具=${t.firstToolAtMs ?? 'null'} end=${t.endedAtMs ?? '进行中'}${t.endReason ? `(${t.endReason})` : ''}`
      )
    }
  }
  // 1.8.0（E57）：v2 四段——会话树 / 状态时间线 / 信封度量 / 异常检出 + 帧预算口径声明
  const tr = snapshot.tree
  if (tr !== undefined && tr !== null) {
    lines.push('')
    lines.push('会话树（tree，1.8.0 E57-a）')
    lines.push('------------------------')
    const roots = tr.nodes.filter((n) => n.depth === 0)
    const orphans = tr.nodes.filter((n) => n.depth === null)
    lines.push(
      `节点 ${tr.nodes.length}/${tr.totalCount}${tr.truncatedCount > 0 ? `（截断 ${tr.truncatedCount}）` : ''}，根 ${roots.length} 个，深度不可判（孤儿/环）${orphans.length} 个${tr.reason ? `，reason=${tr.reason}` : ''}`
    )
    for (const n of tr.nodes.slice(0, 12)) {
      lines.push(`  - ${'#'.repeat(Math.min(n.depth ?? 0, 6))}${n.depth === null ? '?' : ''} ${n.id} 核=${n.kernelSessionId ?? 'null'} origin=${n.origin ?? 'null'} status=${n.status}${n.agentName ? ` name=${n.agentName}` : ''}`)
    }
    if (tr.nodes.length > 12) lines.push(`  …（共 ${tr.nodes.length} 节点，全量见 tree.json）`)
  }
  const stl = snapshot.stateTimeline
  if (stl !== undefined && stl !== null) {
    lines.push('')
    lines.push('状态时间线（stateTimeline，1.8.0 E57-b）')
    lines.push('--------------------------------------')
    lines.push(`迁移 ${stl.transitions.length} 条（淘汰/截断 ${stl.droppedTransitions ?? 'null'}；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）`)
    for (const t of stl.transitions.slice(-8)) {
      lines.push(`  - ${t.sessionId} [${t.scope}] ${t.from ?? 'null'}→${t.to} @${t.asOfMs}（${t.evidence}）`)
    }
  }
  const em = snapshot.envelopeMetrics
  if (em !== undefined && em !== null) {
    lines.push('')
    lines.push('信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）')
    lines.push('------------------------------------------------------------')
    lines.push(`口径 = ${em.byteMetric.measurement}（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）`)
    for (const r of em.byteMetric.byType.slice(0, 8)) {
      lines.push(`  - ${r.type}: n=${r.count} min=${r.minBytes} p50=${r.p50Bytes} p99=${r.p99Bytes} max=${r.maxBytes} B`)
    }
    lines.push(`事件总数 ${em.byteMetric.totalEvents}${em.byteMetric.otherTypesCount != null ? `（类型溢出 ${em.byteMetric.otherTypesCount}）` : ''}`)
    if (em.spawnLatency !== null) {
      lines.push(`拉起间隔（basis=${em.spawnLatency.basis}，窄于 M3 L-A 端到端口径——不含 LLM 决策耗时，对照只比相对漂移）: n=${em.spawnLatency.samples} p50=${em.spawnLatency.p50Ms ?? 'null'}ms p95=${em.spawnLatency.p95Ms ?? 'null'}ms max=${em.spawnLatency.maxMs ?? 'null'}ms`)
    } else {
      lines.push('拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）')
    }
  }
  const ano = snapshot.anomalies
  if (ano !== undefined && ano !== null) {
    lines.push('')
    lines.push('异常检出（anomalies，1.8.0 E57-d）')
    lines.push('--------------------------------')
    const det = ano.detectors
    lines.push(
      `检出器状态: 结构族=${det.structural.state}${det.structural.absentReasons ? `(${det.structural.absentReasons.join(',')})` : ''} 越权=${det.unauthorized_claims.state} 请示被吞=${det.swallowed_request.state}${det.swallowed_request.absentReasons ? `(${det.swallowed_request.absentReasons.join(',')})` : ''}`
    )
    if (ano.items.length === 0) {
      lines.push('异常条目: 0（须与检出器状态并读——absent ≠ 无异常）')
    } else {
      lines.push(`异常条目: ${ano.items.length}${ano.truncated != null ? `（截断 ${ano.truncated}）` : ''}`)
      for (const a of ano.items.slice(0, 10)) {
        lines.push(`  - [${a.kind}] ${a.detail}`)
      }
    }
  }
  lines.push('')
  lines.push('事件尾（EVENT FLOW）')
  lines.push('------------------')
  const et = snapshot.eventTail
  lines.push(`本包事件 ${et.events.length} 条，seq 游标 ${et.seqCursor === null ? 'null' : et.seqCursor}，首行 seq ${et.firstSeq ?? 'null'}，通道存活 ${et.channelAlive === null ? 'null（形态未核实）' : et.channelAlive}`)
  lines.push(`事件丢弃语义（1.4.0 P1-B）：驱逐 ${et.droppedCount ?? 'null'} / 抑制 ${et.suppressedCount ?? 'null'} / 聚合 ${et.aggregatedCount ?? 'null'}（使 seq 洞可解释）`)
  lines.push('')
  lines.push('启动演出（bringup）')
  lines.push('----------------')
  const readySet = new Set(bringup.entries.map((e) => e.member))
  for (const member of CHAIN_ORDER) {
    if (readySet.has(member)) {
      const e = bringup.entries.find((x) => x.member === member)!
      lines.push(`${MEMBER_DISPLAY[member]}: ${e.state}，就绪耗时 ${e.sinceStartMs}ms`)
    } else {
      lines.push(`${MEMBER_DISPLAY[member]}: UNKNOWN，就绪耗时 —（全程未获就绪判定）`)
    }
  }
  lines.push('')
  // 1.1.0〔E35〕：版本串 @1.0.2 → @1.1.0（该串自 E34 升 1.0.3 起已 stale——E34 未同步本行，
  // 本批一并修正到现值；B-E29β-4 先例 = 描述级修正随契约批同步）。
  lines.push('阈值配置快照（probes.schema.json @1.1.0）')
  lines.push('------------------------------------')
  lines.push(`T_min=${THRESHOLDS.T_MIN_MS}ms T_idle=${THRESHOLDS.T_IDLE_MS}ms T_path_ok=${THRESHOLDS.T_PATH_OK_MS}ms pulse=500ms chain=500ms panel=500ms`)
  lines.push('')
  lines.push('隐私口径（#9 裁决）')
  lines.push('----------------')
  lines.push('路径只保留末段文件名: 是')
  lines.push('提示词片段进入导出包: 否')
  // 1.8.0（E57）：帧预算口径声明（四 v2 节计入哪些面——checklist §七 ≤48KB 判据的口径边界）
  lines.push('')
  lines.push('帧预算口径（1.8.0 E57）')
  lines.push('--------------------')
  lines.push('v2 四节（tree/stateTimeline/envelopeMetrics/anomalies）计入: getSnapshot（IPC 按需）/ ring 崩溃前落盘 / 导出包')
  lines.push('渲染帧（runPanelTier 500ms 周期帧）: 剥离四节不计入——48KB 渲染帧哨兵对 v2 节零增量（契约四节 optional，帧内缺席合法）')
  // E29-β T9-N6d（#5）：能力边界显式登记——避免使用者误判「什么都能查」。
  // 措辞纪律：仓外依赖用「仓外工具层 / 非版本控制依赖」，不笼统写「黑盒覆盖不到」。
  lines.push('')
  lines.push('能力边界（本导出不覆盖的面，结构性——非缺陷）')
  lines.push('--------------------------------------------')
  lines.push('内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）')
  lines.push(
    '仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）'
  )
  lines.push('测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域')
  lines.push('')
  lines.push('目标机诊断（target-diagnostics.json）')
  lines.push('--------------------------------------')
  lines.push(...buildTargetDiagnosticsReadmeLines(targetDiagnostics))
  lines.push('')
  lines.push('错误摘要（app-error-digest.json）')
  lines.push('--------------------------------')
  lines.push(...buildAppErrorDigestReadmeLines(appErrorDigest))
  return lines.join('\n') + '\n'
}
