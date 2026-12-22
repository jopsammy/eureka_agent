// src/main/services/agents/services/EurekaAgentService.ts
// Eureka Agent 流式调用服务——Cherry 1.9.13 侧经 Python U0 桥接访问 opencode serve 核的服务类。
//
// 职责：实现 AgentServiceInterface.invoke()，经 Python U0 跨进程桥接
// （EurekaU0Bridge，默认 http://127.0.0.1:8770，见
// modules/模块0_核适配层/u0_http_bridge.py）访问 opencode serve 核，
// 完成「创建会话 → 下发 prompt → 订阅 SSE → 映射为 TextStreamPart →
// 经 SessionStreamBus 发射到 Cherry IPC 管道」的全链路，产出 AgentStream
// 供 Cherry 渲染层（AiSdkToChunkAdapter）消费。
//
// S2 架构收敛（2026-08-11）：S1 过渡态曾由本服务 fetch 直连 opencode serve
// （http://localhost:4096）；S2 起 invoke 主通路（session / prompt / SSE /
// permission / question）全部经桥接，TS 不再直连核。S3a Task 7（2026-08-14）：
// U0 契约 1.1.0 扩展后 interrupt 与 message 历史读取端点亦入桥接，TS 侧
// RAW_KERNEL_BASE_URL 直连通道全部移除，唯一碰核约束完整落地（见
// .trae/documents/20260813_S3a_U0契约扩展.md）。
//
// 关键约束：
// 1. 禁止 spawn 任何子进程——本服务仅使用 fetch 经桥接访问核。
// 2. SSE→TextStreamPart 映射复制 U0 Python 侧 sse_mapper.py 的同款映射结构，
//    但字段名以 Cherry 渲染层实际消费为准（ai v6 TextStreamPart 中 text-delta /
//    reasoning-delta 使用 `text` 字段，tool-result 使用 `output` 字段）。
// 3. permission.v2.asked / question.v2.asked 绝不转换为 TextStreamPart chunk——
//    留给 U3 通道（EC-7 请示），经 onControlEvent 独立回调暴露或仅记日志。
//    S4.5 T8（2026-09-01）治理请示迁移：governance_question.v2.asked 通道废除，
//    治理/权限请示统一经 U6 question_card 信号（u6_signal.v2.published）呈现
//    （渲染层 u6Signal store + U6QuestionCard）；question.v2.asked 保留为核原生
//    question 事件分类（O-1：opencode Question.Service.ask 生产流存在——
//    opencode/packages/opencode/src/question/index.ts:104，ask/plan 工具触发）。
//
// 端点锚点（与 U0 u0_kernel_adapter.py / u0_http_bridge.py 同构）：
//     POST /api/session                         -> session.create
//     POST /api/session/:sessionID/prompt       -> session.prompt
//     GET  /api/event                           -> event.subscribe (SSE)
//     POST /api/session/:sessionID/interrupt    -> session.interrupt（U0 契约 1.1.0，经桥接）
//     GET  /api/session/:sessionID/message      -> session.messages（U0 契约 1.1.0，经桥接）

import { randomUUID } from 'node:crypto'
import { EventEmitter } from 'node:events'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { resolveBridgeBaseUrl } from '@main/apiServer/portSpectrum'
import { getAvailableProviders } from '@main/apiServer/utils'
import {
  appendDegradedToolAudit,
  isDegradedModelRef
} from '@main/services/eurekaDegradedToolAudit'
import { eurekaLocalModelService } from '@main/services/EurekaLocalModelService'
import {
  EUREKA_LOCAL_PROVIDER_ID,
  isDegradedProviderState,
  pickLocalDefaultModelRef,
  resolveTargetAgent
} from '@main/services/eurekaLocalProvider'
import { eurekaLocalFetch } from '@main/services/eurekaLocalFetch'
import { compareActivationHandshake } from './activationHandshake'
// S4.5 T14 Batch 2（2026-09-02）：E18 基线前置（invoke 挂点见 runInvocation；
// sessionBaseline 为纯注入模块——仅 electron app mock 面，测试安全。其余 C2
// wiring【E17 门控源/E6 聚合器】在 idePanelWiring.ts 由 main 启动序列接线，
// 本文件保持对 idePanelIpc/WindowService 零静态依赖——timing/governance 测试
// 的 resetModules 模块图不因此拉入真实 WindowService，T13 §5.1 怪癖纪律）
import { runBeforeFirstPrompt } from '@main/services/idepanel/sessionBaseline'
import { buildKernelProviderConfig, openCodeKernelManager } from '@main/services/OpenCodeKernelManager'
import type { GovernanceChildStatusResult, U6Signal } from '@shared/agents/types'
import { IpcChannel } from '@shared/IpcChannel'
// T9-B.4 UPC：历史构造器接 L1 单点键派生（fail-open 双轨，变更档
// 20260927_模块0_UPC双路接入与rekey.md §二-①）
import { deriveBlockId, deriveTurnMessageId, ProjectionContractError } from '@shared/projection'
import type { AgentPersistedMessage, GetAgentSessionResponse } from '@types'
import type { TextStreamPart } from 'ai'

// R9 T0 P-3（2026-10-27）：预委派 intent 帧载荷——单一类型源在渲染层 types；此处只做
// type-only 引入（零运行时耦合，不在 packages/shared 建副本）。
import type { SubagentIntentCancelledRawValue, SubagentIntentRawValue } from '../../../../renderer/src/types/subagentIntent'
import { assertMadokaEnabled } from '../../madokaActivity'
import type {
  AgentServiceInterface,
  AgentStream,
  AgentStreamEvent,
  AgentThinkingOptions
} from '../interfaces/AgentStreamInterface'
import {
  buildDenyFeedback,
  classifyDeniedContext,
  describeRejectionClassification,
  evaluateBoundary
} from './a3Boundary'
import {
  type ChildLifecycleStatus,
  ChildSessionCoordinator,
  type ChildSessionStreamChunk,
  type ChildTerminalClassification
} from './channels/ChildSessionCoordinator'
import { GlobalEventStream } from './channels/GlobalEventStream'
import { GLOBAL_STREAM_CHANNEL, sessionStreamBus } from './channels/SessionStreamBus'
// F19 E3（2026-10-05）：Madoka 词表 → 统一状态单点映射（与渲染侧同表镜像），T-03 反查经其消费。
import { mapMadokaStatus } from './channels/subagentState'
import { resolveGovernanceDecision } from './governanceQuestion'
// 缺陷 B（2026-12-04）：prokaryon 核只读静态 provider_contract.json（不读 opencode.json），
// 用户自配 provider 需随 invoke 合并进核契约，见 20261204_模块0_本地provider核契约覆盖修复.md。
import { describeKernelTerminalFailure, mapKernelTerminalFailure } from './kernelCredentialErrors'
import {
  syncProkaryonProviderContract,
  syncProkaryonProviderKeys,
  syncProkaryonSearchProviderKeys
} from './prokaryonProviderContract'
import { sessionService } from './SessionService'
// f14 SB4 / E56：§5.5 越权执行侧闸门（共用本文件森林，单一真相源；避免循环依赖用注册式）。
import { authorizeChildAction, setSubagentControlForest, SubagentControlError } from './subagentControl'
// f14 SB3 / E55 层级递归：森林权威（I3.1~I3.4 + §5.5 可见性 + §5.6 信封注入 + §4.2 契约升级）。
import { type AuditEntry, type Envelope,type ForestDoc, SubagentForest } from './subagentTree'
import { isUpcHistoryProjectionEnabled } from './upcFeatureFlags'

const logger = loggerService.withContext('EurekaAgentService')

// ---- 运行配置（环境变量可覆盖，与 U0 u0_kernel_adapter.py / u0_http_bridge.py 对齐） ----
// S2/S3a 架构（2026-08-14）：全部核交互（含 interrupt / message）经桥接
// （BRIDGE_BASE_URL），TS 无直连核通道（RAW_KERNEL_BASE_URL 已移除）。

// F14d/SB8·F-1（D1）：桥接 base URL **不再**用模块常量硬默认
// （原 `process.env.EUREKA_BRIDGE_BASE_URL ?? 'http://127.0.0.1:8770'` 在 offset≠0 实例
//  静默打 8770 → fetch failed）。统一改**运行时解析** `resolveBridgeBaseUrl()`：
//  env → sidecar 实际口 → 谱期望口（仅单实例基线，WARN）→ fail-loud（非基线且 sidecar 缺席）。
// 见 portSpectrum.ts。**禁止**在模块顶层（import 期）固化。

const KERNEL_HTTP_TIMEOUT_MS: number = Number(process.env.EUREKA_HTTP_TIMEOUT_MS ?? 30_000)
const INTERRUPT_TIMEOUT_MS: number = Number(process.env.EUREKA_INTERRUPT_TIMEOUT_MS ?? 5_000)
const DEFAULT_FINISH_REASON: string = 'unknown'

// ---- 时序故障注入测试族 Batch 2 Wave 3（2026-08-27）窗口常量 ------------------------
// 父锚点：.trae/documents/20260827_模块0_时序故障注入测试族立项.md

/** T-01 回合终态看门狗：无事件窗口（默认 90s）。依据：实测最长首 token 静默 ~28s
 *  （2026-08-24 v4-pro 纯推理期），90s ≈ 3x 最坏观测值 + 冗余；且短于人类判定
 *  「明显卡死」的分钟级阈值。流式期间 delta/reasoning 事件会持续重置本窗口，
 *  只有「事件通路死亡」才会触发。 */
const TURN_WATCHDOG_IDLE_MS: number = Number(process.env.EUREKA_TURN_WATCHDOG_IDLE_MS ?? 90_000)
/** T-01 桥接不可达对账重试上限（默认 3 次，指数退避 1s/2s/4s）。依据：桥接重启
 *  典型恢复时间为秒级；有限次后失败关闭（error 终态 + 语义化错误），绝不永久悬挂。 */
const TURN_WATCHDOG_MAX_RETRIES: number = Number(process.env.EUREKA_TURN_WATCHDOG_MAX_RETRIES ?? 3)
const TURN_WATCHDOG_RETRY_BASE_MS: number = Number(process.env.EUREKA_TURN_WATCHDOG_RETRY_BASE_MS ?? 1_000)
/** WP4（2026-12-09，变更档 20261209_模块8_终态对账鲁棒与failed语义.md）：已知核侧 busy
 *  （此前对账已观测 `state==='running'/'stopping'`）之后桥接短暂不可达时，改用更长有界
 *  退避继续等——不得用「从未 busy 的瞬时 503」那套 3 次有限重试把在跑的回合误杀。
 *  仍须有界：命中上限后失败关闭，不永久悬挂。默认 6 次 + 5s 起步指数退避（5/10/20/40/80s，
 *  末次直接失败关闭）。env 可覆盖（测试提速）。 */
const TURN_WATCHDOG_KNOWN_BUSY_MAX_RETRIES: number = Number(
  process.env.EUREKA_TURN_WATCHDOG_KNOWN_BUSY_MAX_RETRIES ?? 6
)
const TURN_WATCHDOG_KNOWN_BUSY_RETRY_BASE_MS: number = Number(
  process.env.EUREKA_TURN_WATCHDOG_KNOWN_BUSY_RETRY_BASE_MS ?? 5_000
)
/** T-01 「核侧 busy 但零事件」窗口上限（默认 20 ≈ 30min）。依据：busy 状态下零事件
 *  本身已属异常（流式必有 delta/reasoning 帧），30min 零事件与通路死亡不可区分，
 *  超出按失败关闭，防止「busy 重臂」退化为另一种永久悬挂。 */
const TURN_WATCHDOG_MAX_BUSY_WINDOWS: number = Number(process.env.EUREKA_TURN_WATCHDOG_MAX_BUSY_WINDOWS ?? 20)
/** wave-5（2026-12-10，变更档 20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md）：
 *  F34 §九 L106「父等待 = 树级活动豁免」——父回合因等待活跃子代理而零事件时**不计入**
 *  `TURN_WATCHDOG_MAX_BUSY_WINDOWS` 的失败关闭；但仍须有外层硬上限防真永久悬挂。
 *  默认 60min：现场证据（ses_4wyifk2gyfk76chwm2nbdflc）父等待 42min、子代理均活着，
 *  60min 为安全余量且远大于 20 窗（30min）。env 可覆盖（测试提速）。 */
const TURN_WATCHDOG_TREE_MAX_WAIT_MS: number = Number(
  process.env.EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS ?? 3_600_000
)
/** P3 慢=未知（2026-12-12，变更档 20261212_模块0_看护守护slow非dead.md）：
 *  ⚠️ 慢/不可观测 ≠ 死。核「活但不可观测」（/state 探测 timeout/503/ConnectionAborted）
 *  或 busy 零事件达 MAX_BUSY_WINDOWS、或父等待达 TREE_MAX_WAIT 时，看门狗**不再 fail-close
 *  杀活簇**，改为：升级人类信号（U6 root_pacing toast）+ 继续等。纯「不可观测/慢」不再
 *  abort 核 + reject；`failCloseWithAbort` 仅保留给**独立证据**分支（核明确 failed /
 *  lease reclaimed / 核确认无本回合活动 stalled）。
 *  本常量 = 继续等的**兜底上限**：到点只升级更高强度（L3），**仍不杀**（非静默杀阈值）。
 *  标定：05:25 事故核 HTTP 慢持续 ~数分钟；R18 root p95 ≈1s（AGENTS §六）；取 30min
 *  = MAX_BUSY_WINDOWS(20 窗 × 90s ≈ 30min) 一整窗，避免升级刷屏又确保真悬挂会被周期性升级。
 *  env 可覆盖（测试提速）。 */
const TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS: number = Number(
  process.env.EUREKA_TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS ?? 1_800_000
)
/** P3：不可观测期升级人类信号的最小间隔（节流，防每窗口刷 toast）。默认 60s（≈40×R18 p95）。 */
const TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS: number = Number(
  process.env.EUREKA_TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS ?? 60_000
)
/** T-01 对账请求超时（默认 10s）：看门狗对账必须快于窗口量级，悬挂反查 10s 计不可达。 */
const TURN_RECONCILE_TIMEOUT_MS: number = Number(process.env.EUREKA_TURN_RECONCILE_TIMEOUT_MS ?? 10_000)
/** 终态 settle 宽限（2026-12-08 最终回复漏吐修复，变更档 20261208_模块8_最终回复漏吐修复.md）：
 *  app log 实证 `session.next.step.ended`(finish=stop) 可先于同 bot 的 `session.next.text.*`
 *  durable 帧到达（同毫秒/跨帧窗口）。若立即 settle，迟到 text 帧会在 turn-listener 被
 *  `DROPPED(settled)` 丢弃 → live 消息停在 unknown 占位，下一次输入的历史快照才补回。
 *  仅对正常完成（step.ended finish==='stop'）引入该有界宽限，宽限内继续 processKernelEvent；
 *  error / step.failed / abort 不加宽限（终态语义不变）。env 可覆盖（测试/灰度）。 */
const TURN_SETTLE_GRACE_MS: number = Number(process.env.EUREKA_TURN_SETTLE_GRACE_MS ?? 120)
/** T-02 全局 SSE 建连等待超时（默认 10s）：prompt 下发前必须确认建连，超时失败关闭。 */
const SSE_CONNECT_TIMEOUT_MS: number = Number(process.env.EUREKA_SSE_CONNECT_TIMEOUT_MS ?? 10_000)
/** T-14 治理状态反查/中断 fetch 超时（默认 5s）。依据：停止确认闭环按 200ms×10 轮询，
 *  单次反查悬挂不得拖垮整个闭环；与同文件 INTERRUPT_TIMEOUT_MS（5s）口径一致。 */
const GOVERNANCE_HTTP_TIMEOUT_MS: number = Number(process.env.EUREKA_GOVERNANCE_HTTP_TIMEOUT_MS ?? 5_000)

// ---- F20 B6-2c / C1-3（2026-10-07，变更档 20261007_模块0_F20B6C1停链压缩.md）---------
// task 类子会话第一停短路（停链压缩）开关：默认开启；off/0/false 关闭 ? 恢复原
// 「治理首停 → unknown → 会话流二停」两停串行结构（协同 MD §6.3 回退单元 C1-3）。
const STOP_TASK_SHORTCIRCUIT_OFF: boolean = /^(off|0|false)$/i.test(
  process.env.EUREKA_STOP_TASK_SHORTCIRCUIT ?? ''
)
/** 短路路径会话流中断单发重试退避（默认 250ms）。标定算式（变更档 §五）：case1 点击
 *  风暴下中断类 fetch 为毫秒级瞬时失败簇（B6-2.0 §五，5 次 fetch failed；非 5s 超时）；
 *  250ms ≈ 桥 RTT 量级（10~50ms）×5 余量，且 < 协调器轮询间隔 200ms；仅在失败路径
 *  计支，正常路径零退避（不挤占停链 ~1.0~1.5s 预算）。测试可经 env 覆盖提速。 */
const STOP_INTERRUPT_RETRY_BACKOFF_MS: number = Number(
  process.env.EUREKA_STOP_INTERRUPT_RETRY_BACKOFF_MS ?? 250
)

// ---- F20 B6-3d / C1-3 性能迭代（2026-10-07，变更档 20261007_模块0_F20B63d主进程修复.md）----
// 依据：b6_3_rerun_summary.md §六-1——预检三腿串行 1~4s/子 + 确认尾 1.2~2.9s ? 结构性
// 超 1.8s 窗。语义红线不动：三腿判据 / 护栏 / 开关 / 幂等全部保留，仅改编排与节奏。

/** C1-3d-a 预检腿①（kind 本地 DB 读）超时上界，默认 500ms（μs~ms 常态 ×100 余量）；
 * 超时 ? 该腿弃权（'unknown' ? 不短路 ? 回退原两停，fail-safe 语义不变）。 */
const STOP_PRECHECK_KIND_TIMEOUT_MS: number = Number(
  process.env.EUREKA_STOP_PRECHECK_KIND_TIMEOUT_MS ?? 500
)
/** C1-3d-a 预检腿②（桥 status GET）/ 腿③（核 busy 对账）超时上界，默认 1500ms
 * （常态 RTT 10~50ms、风暴窗 ~300ms+ ×3~5 余量）；任一腿超时 ? 该腿弃权 ? 回退原两停。 */
const STOP_PRECHECK_LEG_TIMEOUT_MS: number = Number(
  process.env.EUREKA_STOP_PRECHECK_LEG_TIMEOUT_MS ?? 1500
)
/** C1-3d-c 确认轮询节奏：50ms × 40 = 睡眠预算 2000ms，与原 200ms × 10 等额（「轮询至
 * 上限落 unknown」的 T-13 窗口语义不缩）；粒度 4× 细 ? 检测分辨率 ≈RTT+50ms（原
 * ≈RTT+200ms，实测尾 1.2~2.9s 的主要成分之一）。首查即时 = 协调器既有 probe-then-sleep
 * 结构。标定算式见变更档 §2.4。 */
const STOP_CONFIRM_INTERVAL_MS: number = Number(process.env.EUREKA_STOP_CONFIRM_INTERVAL_MS ?? 50)
const STOP_CONFIRM_ATTEMPTS: number = Number(process.env.EUREKA_STOP_CONFIRM_ATTEMPTS ?? 40)

/** R13.5b attribution instrumentation (env-gated, default OFF). */
const F02_R9B_INSTRUMENT: boolean = process.env.EUREKA_F02R9B_INSTRUMENT === '1'
function f02R9b(stage: string, fields?: Record<string, unknown>): void {
  if (!F02_R9B_INSTRUMENT) return
  try {
    logger.info('F02R9B ' + JSON.stringify({ stage, t: Date.now(), ...(fields ?? {}) }))
  } catch {
    /* instrumentation never throws */
  }
}

/**
 * f43 S5（2026-12-02，变更档 20261202_模块0_f43warm主进程阻塞修复.md）：F20 mirror 诊断日志闸门。
 *
 * 历史形态 = `logger.info('F20-MIRROR-DIAG ...', {...})` **无条件逐事件**——warm 启动核重放期
 * 按会话数刷屏（winston 序列化 + 写盘），叠加 kernel-mirror 回填成为主进程事件循环阻塞源
 * （S4 定位：renderer 探针自测 ≈3s，但日志落盘被推迟到 +120s）。
 *
 * 新形态：默认静默。
 * - VITEST 恒开（既有 r15 器械自检依赖逐事件 `F20-MIRROR-DIAG evt` info 行，且不节流）；
 * - 生产仅 `EUREKA_F20_MIRROR_DIAG=1` 开启，降为 `logger.debug` + 250ms 节流（抑制计数批量补记）；
 * - 关闭时连字段对象都不构造（thunk），避免刷屏期对象分配 / GC 开销。
 */
const F20_MIRROR_DIAG_ENABLED: boolean =
  process.env.EUREKA_F20_MIRROR_DIAG === '1' || Boolean(process.env.VITEST)
const F20_MIRROR_DIAG_THROTTLE_MS = 250
let f20MirrorDiagLastAt = 0
let f20MirrorDiagSuppressed = 0
function f20MirrorDiag(message: string, build: () => Record<string, unknown>): void {
  if (!F20_MIRROR_DIAG_ENABLED) return
  try {
    const isVitest = Boolean(process.env.VITEST)
    const now = Date.now()
    if (!isVitest && now - f20MirrorDiagLastAt < F20_MIRROR_DIAG_THROTTLE_MS) {
      f20MirrorDiagSuppressed += 1
      return
    }
    const suppressed = f20MirrorDiagSuppressed
    f20MirrorDiagSuppressed = 0
    f20MirrorDiagLastAt = now
    const fields = build()
    if (suppressed > 0) fields.suppressedSinceLast = suppressed
    if (isVitest) logger.info(message, fields)
    else logger.debug(message, fields)
  } catch {
    /* diagnostics never throw */
  }
}

// ---- Phase-2 发送路径优化（2026-12-01，人类授权 runInvocation 发送路径优化）------------
/** 发送路径分段计时汇：仅 EUREKA_PERF_TRACE=1 时创建，否则 undefined（零开销）。*/
interface InvokePerfSink {
  providerFetchMs: number
  configReadMs: number
}

/** kernel opencode.json 解析缓存（模块级——EurekaAgentService 按 invoke 实例化，实例字段
 *  不跨发）。失效条件：configPath 变 / mtimeMs 或 size 变 / 解析异常 / 本函数写盘（成功或
 *  失败）/ 文件缺失。避免每发同步 readFileSync+JSON.parse。*/
let kernelOpencodeConfigCache:
  | { path: string; mtimeMs: number; size: number; config: Record<string, any> }
  | null = null

// ---- F20 B8 收敛压缩（2026-10-08，变更档 20261008_模块0_F20B8收敛压缩.md）-------------
// 依据：test_reports/f20_live/b6/b63d_segmentation.md（b63d 段账 tail 主导 1.79~2.13s）
//   + b6_3c_defect_and_latency_analysis.md §B.4（C1 busy coalescing / C2 预检去重）。
// 语义红线不动：仅复用真实桥响应，绝不构造/推断 idle（T-13 三态不放宽）；off ? 逐字节回退。

/** `off|0|false` ? 0（回退）；未设 ? 默认；否则取正数。 */
function parsePositiveMsEnv(raw: string | undefined, fallback: number): number {
  if (raw === undefined) return fallback
  if (/^(off|false)$/i.test(raw)) return 0
  const n = Number(raw)
  return Number.isFinite(n) && n > 0 ? n : 0
}

/** `off|0|false` ? 0（回退）；未设 ? 默认；否则取正整数（R17 K1/K2 页数/条数上限用）。 */
function parsePositiveIntEnv(raw: string | undefined, fallback: number): number {
  if (raw === undefined) return fallback
  if (/^(off|false)$/i.test(raw)) return 0
  const n = Number(raw)
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : 0
}

/** C1：核 busy 快照同窗合并窗口（单飞在途 + 短 TTL），默认 120ms。
 *  标定（变更档 §2.1）：confirm 轮询间隔 50ms ? TTL≈2.4×间隔，最坏「陈旧 busy」延迟
 *  ≤TTL（约 2 拍）；b63d 桥 RTT 常态 10~50ms、风暴窗数百 ms，同窗多子轮询合并收益 > 延迟。
 *  off/0/false ? 0：全新鲜（回退 C1）。 */
const STOP_BUSY_COALESCE_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_STOP_BUSY_COALESCE_MS,
  120
)
/** C2 / O1（W1 2026-10-09）：预检结果去重窗口 + 停止周期阈值，默认 8000ms。
 *  标定：b63d 实测 P1 轮→级联轮同子预检间隔 0.3~1.15s，但级联轮可 >1.85s（R3）——
 *  原 1500ms（≈最坏间隔 ×1.3）覆盖不足，级联轮重复预检未消。取 8s ≈ 1.85s 的 ~4.3× 余量，
 *  覆盖整个「停止周期」（P1 停止轮 + 级联停止轮对同子的重复）。相邻预检间隔 > 此值即开启
 *  新周期（见 `currentStopPrecheckCycle`）。off/0/false ? 0（回退 C2，每次停止各跑预检）。 */
const STOP_PRECHECK_DEDUP_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_STOP_PRECHECK_DEDUP_MS,
  8000
)

// ---- R15 W1-E11（2026-11-18，变更档 20261118_模块0_停止有界fresh复核.md）---------------
// 缺陷：停止确认中 mirror 判 busy 时，`probeKernelBusyNearRealTime` 的 fast-fresh 分支直接
// 返回 true ? 没有独立第二证据源；核已 idle 也只能等 mirror 过期（1200ms）或重播种
//（E5R live 实证：13 拍零 `?fresh=1`，ageMs 24→951 → 停止确认空转约 1s）。
// 修复：停止专用探针在 mirror busy 时允许**有界** fresh 核快照复核（不删缓存、不改 TTL）。
//
// 标定（可复算）：
//  - AFTER_BUSY_POLLS=2：第 1 拍由协调器 probe-then-sleep 零等待触发，可合法读到刚 seed 的
//    真实 busy；第 2 拍起 mirror 至少陈旧 1 个确认间隔（STOP_CONFIRM_INTERVAL_MS=50ms）
//    ? 复核起点 = 2×50 = 100ms。同一取值保持 r15Negative N1（单次直调 = 第 1 拍，零 fresh）
//    语义不变。0 ? 关闭复核。
//  - MAX=3：确认预算 2000ms（50ms×40）；最坏额外 3×RTT(10~50ms) ≈ ≤10% 预算；上限防
//    「核真忙」时的无界轮询。0 ? 关闭复核（逐字节回退 E3 行为）。
//  - MIN_INTERVAL_MS=50：与确认拍间隔同量级；`waitForChange` 可早于 interval 唤醒
//    （ChildSessionCoordinator 唤醒竞争）? 间隔门防唤醒簇连打。
//  - TIMEOUT_MS=500：桥 RTT 常态 10~50ms、风暴窗 ~300ms（同 STOP_PRECHECK_LEG_TIMEOUT_MS
//    的标定口径）×1.6；3×500ms < 2000ms 预算。超时按「不可达」处理（不结算）。
const STOP_FRESH_RECHECK_AFTER_BUSY_POLLS: number = parsePositiveIntEnv(
  process.env.EUREKA_STOP_FRESH_RECHECK_AFTER_BUSY_POLLS,
  2
)
const STOP_FRESH_RECHECK_MAX: number = parsePositiveIntEnv(
  process.env.EUREKA_STOP_FRESH_RECHECK_MAX,
  3
)
const STOP_FRESH_RECHECK_MIN_INTERVAL_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_STOP_FRESH_RECHECK_MIN_INTERVAL_MS,
  50
)
const STOP_FRESH_RECHECK_TIMEOUT_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_STOP_FRESH_RECHECK_TIMEOUT_MS,
  500
)

// 工程根（dev 下 cwd = cherry-studio-v1.9，上一级即工程根）；U1 治理日志真相源
// dev 位于 {工程根}/modules/模块1_治理事件日志/data/events.jsonl；
// packaged 必须写用户数据根（安装目录/工程根 test_reports 只读或不可预期）。
const EUREKA_PROJECT_ROOT: string = process.env.EUREKA_PROJECT_ROOT ?? path.resolve(process.cwd(), '..')

function resolveGovernanceLedgerFile(): string {
  const explicit = (process.env.EUREKA_LEDGER_PATH ?? '').trim()
  if (explicit) return explicit
  const packaged =
    (process.env.EUREKA_IS_PACKAGED ?? process.env.EUREKA_PACKAGED ?? '').trim() === '1'
  if (packaged) {
    const userDataDir = (process.env.EUREKA_USER_DATA_DIR ?? '').trim()
    if (userDataDir) return path.join(userDataDir, 'eureka', 'ledger', 'events.jsonl')
  }
  return path.join(EUREKA_PROJECT_ROOT, 'modules', '模块1_治理事件日志', 'data', 'events.jsonl')
}

const GOVERNANCE_LEDGER_FILE: string = resolveGovernanceLedgerFile()

// ---- opencode SSE 事件模型 --------------------------------------------------------
// 事件帧结构（源码锚点 opencode/packages/schema/src/event.ts）：
//   {"id": "evt_*", "type": "<event.type>", "data": {...}, "sessionID": "ses_*", ...}
// 事件载荷字段位于 `data` 内（如 session.next.text.delta 的 data.delta）。
// 字段读取遵循 U0 `_field` 语义：优先 data，回退事件顶层。

interface KernelEvent {
  id?: unknown
  type?: unknown
  data?: unknown
  sessionID?: unknown
  [key: string]: unknown
}

/** U3 通道的控制事件（permission/question 请示），不入文本流。 */
export interface EurekaControlRequest {
  type: string
  sessionID: string
  requestID: string
  data: Record<string, unknown>
}

export interface EurekaAgentServiceOptions {
  /** permission/question 控制事件回调（U3 通道），默认仅记日志，绝不转为 chunk。 */
  onControlEvent?: (request: EurekaControlRequest) => void
  /**
   * 是否同时经 SessionStreamBus 发射 chunk 到 Cherry IPC 管道（默认 true）。
   * 若接入方走 SessionMessageService 桥接（其会自行转发 bus），应置 false 避免双发射。
   */
  publishToBus?: boolean
}

// ---- 事件分类常量（与 U0 sse_mapper.py 对齐） --------------------------------------

/** 控制面事件（核原生 permission/question 分类，不入文本流）。S4.5 T8：
 *  governance_question.v2.asked 独立请示事件类型已废除（治理请示统一 U6
 *  question_card 信号——PY 侧 A1 改道，本处订阅同步移除，防双轨复辟）；
 *  question.v2.asked 保留为核原生 question 事件分类（O-1 核生产流存在）。 */
const CONTROL_EVENT_TYPES: ReadonlySet<string> = new Set(['permission.v2.asked', 'question.v2.asked'])

/**
 * U6 结构化人机信号信封帧类型（S4.5 T6，契约 U6_human_signal_gateway.pyi 2.0.0）。
 * 桥接侧 U6 publish 经 _sse_bus_publish 定向投递（信封 {type, id=signal_id,
 * data=UiSignal}，顶层 sessionID 由 P1-3 注入），GlobalEventStream 按 sessionID
 * 内存 Map 分发（同 subagent 事件路径，零改动复用）。
 */
export const U6_SIGNAL_EVENT_TYPE = 'u6_signal.v2.published'

/** U6 信号 chunk part 类型（AgentSessionStream_Chunk 推帧载荷形态）。 */
export const U6_SIGNAL_PART_TYPE = 'eureka-u6-signal'

/** U6 信号 chunk part（AiSdkToChunkAdapter default 分支忽略未知 part；渲染层
 * 订阅接线（AgentSessionMessages onChunk）在 adapter 之前拦截入 u6Signal store）。 */
export type U6SignalPart = {
  type: typeof U6_SIGNAL_PART_TYPE
  signal: U6Signal
}

/**
 * 构造 U6 信号 chunk part（processKernelEvent 与 SessionRelay 双接入点共用）。
 * 缺键 fail-closed（对齐 P1-4：缺 signal_id/session_id 的旧帧/残帧跳过全部具现
 * 副作用 + warn 落盘，绝不构造去重键缺失的信号——渲染层 store 按 signal_id 去重）。
 */
export function buildU6SignalPart(event: KernelEvent): U6SignalPart | null {
  const data = fieldOf(event, 'data')
  if (data === null || typeof data !== 'object' || Array.isArray(data)) {
    logger.warn('Eureka u6 signal frame without data payload, skipped (fail-closed)', {
      eventType: asString(event.type)
    })
    return null
  }
  const signal = data as unknown as U6Signal
  if (!asString(signal.signal_id) || !asString(signal.session_id)) {
    logger.warn('Eureka u6 signal missing signal_id/session_id, skipped (P1-4 fail-closed)', {
      eventType: asString(event.type),
      signalId: asString(signal.signal_id),
      signalSessionId: asString(signal.session_id)
    })
    return null
  }
  return { type: U6_SIGNAL_PART_TYPE, signal }
}

// ---- 事件载荷字段读取（复制 U0 `_data_of` / `_field` 语义） ------------------------


function dataOf(event: KernelEvent): Record<string, unknown> {
  const data = event.data
  return data !== null && typeof data === 'object' && !Array.isArray(data) ? (data as Record<string, unknown>) : {}
}


function fieldOf(event: KernelEvent, name: string, fallback: unknown = undefined): unknown {
  const data = dataOf(event)
  if (name in data) return data[name]
  if (name in event) return event[name]
  return fallback
}


/**
 * P1-2/P1-4（2026-09-01 事件归属寻址，变更文档 20260901_模块0_P1事件归属寻址.md）：
 * 治理 subagent 事件的归属键——parentSessionId 优先（治理语义键），载荷 sessionID
 * 等价兜底（P1-1 注入键）。返回空串 = 缺键（旧事件/补投重放路径）。
 */
function subagentEventOwner(event: KernelEvent): string {
  return asString(fieldOf(event, 'parentSessionId')) || asString(fieldOf(event, 'sessionID'))
}

// #region probe-20260914-subagent-visibility（临时探针：纯打印、不改逻辑，查完即整块删除）
// 用途：定位「子会话不可见 / 迟到分片找不到开始」时，事件究竟被哪一条消费通路丢弃。
// 变更文档：.trae/documents/20260914_模块0_治理子会话不显现排查.md §3.1（P2）
const PROBE_EVENT_TYPES = new Set<string>([
  'subagent-start',
  'subagent-finish',
  'session.next.tool.called',
  'session.next.tool.success',
  'session.next.tool.failed',
  'session.next.step.ended'
])

function probeEvent(consumer: string, action: string, event: KernelEvent, kernelSessionId: string): void {
  const type = asString(event.type)
  if (!PROBE_EVENT_TYPES.has(type)) return
  logger.debug(`[probe] ${action}`, {
    consumer,
    type,
    kernelSessionId,
    ref: asString(fieldOf(event, 'ref')),
    childSessionId: asString(fieldOf(event, 'childSessionId')),
    owner: subagentEventOwner(event)
  })
}
// #endregion


function asString(value: unknown, fallback = ''): string {
  if (typeof value === 'string') return value
  if (value === undefined || value === null) return fallback
  return String(value)
}

/**
 * R9-1 live 修复（2026-10-27，dev-14 实证）：GUI eureka 会话经 `SessionMessageService`
 * 以 `publishToBus=false` 创建（防文本双渲染）；turn 内 `subagent-intent` raw part
 * 只进 HTTP SSE，而渲染层 adapter 对未知 raw part 静默忽略 ? intent 永远到不了
 * `agentSessionStream.onChunk` ? ghost 不可能出现（V2b 阻断）。
 *
 * carve-out（与 U6 信号同款先例）：intent / cancel 是**非文本**帧，SSE 路径不消费，
 * 推 bus 无双渲染风险；故不受 `publishToBus=false` 抑制。
 */
export const SUBAGENT_INTENT_PART_TYPES = [
  'subagent-intent',
  'subagent-intent-cancelled',
  // live 第二轮实证：start 也被 publishToBus=false 抑制 ? 渲染层 ghost 只能靠 3s 超时消失
  // （无法原子替换）。start 属「kernel 新活动开头」非文本帧，relay 路径本就经 bus 投递
  // （renderer 有 childSessionId 去重守卫），故与 intent 同列 carve-out。
  'subagent-start'
] as const

export const isSubagentIntentPart = (chunk: unknown): boolean => {
  if (chunk === null || typeof chunk !== 'object') return false
  const part = chunk as { type?: unknown; rawValue?: unknown }
  if (part.type !== 'raw') return false
  const raw = part.rawValue
  if (raw === null || typeof raw !== 'object') return false
  const rawType = (raw as { type?: unknown }).type
  return typeof rawType === 'string' && (SUBAGENT_INTENT_PART_TYPES as readonly string[]).includes(rawType)
}

/**
 * C3（2026-12-09）运行相位 chunk 类型（非文本帧）。
 * 内核 `session.status(phase=...)` → 本 chunk；不物化 assistant、不作 text activity。
 */
export const AGENT_PHASE_PART_TYPE = 'eureka-agent-phase' as const

/** C3 运行相位 chunk 形态（add-only；消费方：chatbox adapter / agents pushChunk）。 */
export interface KernelAgentPhasePart {
  type: typeof AGENT_PHASE_PART_TYPE
  phase: string
  tools: string[]
  atMs: number
  /** cherry 会话 id（渲染层展示侧可不用；进程内诊断/对账用）。 */
  sessionId: string
  /** 内核会话 id（chatbox adapter 据此对齐 message.agentSessionId）。 */
  kernelSessionId: string
}

/** C3：判定 chunk 是否为运行相位帧（carve-out 与 processKernelEvent 共用）。 */
export function isAgentPhasePart(chunk: unknown): boolean {
  return Boolean(chunk && typeof chunk === 'object' && (chunk as { type?: unknown }).type === AGENT_PHASE_PART_TYPE)
}

/** 是否应把该 chunk 推送到 SessionStreamBus（GUI 会话形态下的 carve-out 判定）。 */
export const shouldPublishChunkToBus = (publishToBus: boolean | undefined, chunk: unknown): boolean => {
  if (publishToBus !== false) return true
  const isU6SignalPart = Boolean(chunk && typeof chunk === 'object' && (chunk as { type?: unknown }).type === U6_SIGNAL_PART_TYPE)
  // C3：phase chunk 属非文本运行态帧，两路径都需（SSE + bus），不受 publishToBus=false 抑制。
  return isU6SignalPart || isSubagentIntentPart(chunk) || isAgentPhasePart(chunk)
}

/**
 * C3（2026-12-09）：把内核 `session.status(phase=...)` 构造为 `eureka-agent-phase` chunk。
 * 非 status / 无 phase ? null（不产生相位帧）。tools 去重且 ≤3；atMs 取相位起始时间。
 */
export function buildKernelPhaseChunk(
  event: KernelEvent,
  sessionId: string,
  kernelSessionId: string
): KernelAgentPhasePart | null {
  if (asString(event?.type) !== 'session.status') return null
  const phase = asString(fieldOf(event, 'phase'))
  if (!phase) return null
  const rawTools = fieldOf(event, 'tools')
  const seen = new Set<string>()
  const tools: string[] = []
  if (Array.isArray(rawTools)) {
    for (const raw of rawTools) {
      const name = asString(raw)
      if (!name || seen.has(name)) continue
      seen.add(name)
      tools.push(name)
      if (tools.length >= 3) break
    }
  }
  const rawAt = fieldOf(event, 'phase_started_at_ms') ?? fieldOf(event, 'phaseStartedAtMs')
  const numericAt = typeof rawAt === 'number' ? rawAt : Number(rawAt)
  const atMs = Number.isFinite(numericAt) && numericAt > 0 ? numericAt : Date.now()
  return {
    type: AGENT_PHASE_PART_TYPE,
    phase,
    tools,
    atMs,
    sessionId: sessionId ?? '',
    kernelSessionId: kernelSessionId ?? ''
  }
}

/**
 * C3：最近相位缓存（供重挂载时透传；本批只落缓存 + getter，`getKernelRunningState`
 * 透传需 preload/IPC 改动，登记为残余）。
 */
const recentKernelPhaseBySession = new Map<string, KernelAgentPhasePart>()

/** C3：读取某内核会话最近一次相位（无则 undefined）。 */
export function getRecentKernelPhase(kernelSessionId: string): KernelAgentPhasePart | undefined {
  return recentKernelPhaseBySession.get(kernelSessionId)
}

/**
 * R9 T0 P-3（2026-10-27）：预委派 intent 帧 builder——turn 路径（emitChunk）与 relay
 * 路径（sessionStreamBus.publish）共用同一纯构造，杜绝两处字段漂移。
 *
 * 去重键 `intentKey = ${parentKernelSessionId}:${childKernelSessionId}`：父核 id 与子核
 * id 均为核寻址空间且在同一父下唯一，故同一 child 恒得同键（渲染层据此去重）。
 * 仅在 `subagent.kind === 'task'` 的 live 帧上构造（治理 spawn / 历史重放不产生 intent）。
 */
function buildSubagentIntentRawValue(args: {
  childKernelSessionId: string
  parentKernelSessionId: string
  parentSessionId: string
  ref: string
  task: string
  subagent: Record<string, unknown>
  nowMs?: number
}): SubagentIntentRawValue {
  return {
    type: 'subagent-intent',
    childKernelSessionId: args.childKernelSessionId,
    parentKernelSessionId: args.parentKernelSessionId,
    parentSessionId: args.parentSessionId,
    ref: args.ref,
    intentKey: `${args.parentKernelSessionId}:${args.childKernelSessionId}`,
    task: args.task,
    subagent: { name: asString(args.subagent.name), kind: asString(args.subagent.kind) },
    atMs: args.nowMs ?? Date.now(),
    source: 'main-subagent-start',
    restored: 'unknown'
  }
}

/** R9 T0 P-3：intent 撤消帧 builder（registerChildSession 抛错 / 返回 null 时显式撤消 ghost）。 */
function buildSubagentIntentCancelled(
  intent: SubagentIntentRawValue,
  reason: SubagentIntentCancelledRawValue['reason'],
  nowMs: number = Date.now()
): SubagentIntentCancelledRawValue {
  return {
    type: 'subagent-intent-cancelled',
    childKernelSessionId: intent.childKernelSessionId,
    intentKey: intent.intentKey,
    atMs: nowMs,
    reason
  }
}


function normalizeError(error: unknown): { name: string; message: string } {
  if (error !== null && typeof error === 'object') {
    const e = error as Record<string, unknown>
    const name = typeof e.name === 'string' && e.name ? e.name : 'KernelStepError'
    const message = typeof e.message === 'string' && e.message ? e.message : String(error)
    return { name, message }
  }
  return { name: 'KernelStepError', message: error === undefined || error === null ? '未知核错误' : String(error) }
}

/**
 * 解析桥接/U0 的错误响应文本（{"error": {"name", "message"}}），提升诊断可读性。
 * 非 JSON 或结构不符时回退原始文本（前 500 字符）。
 */
function parseKernelErrorText(text: string): string {
  try {
    const parsed = JSON.parse(text) as Record<string, unknown>
    const err = parsed?.error
    if (err !== null && typeof err === 'object') {
      const e = err as Record<string, unknown>
      const name = typeof e.name === 'string' && e.name ? e.name : 'KernelError'
      const message = typeof e.message === 'string' && e.message ? e.message : text.slice(0, 500)
      return `${name}: ${message}`
    }
  } catch {
    // 非 JSON 错误体，走原始文本
  }
  return text.slice(0, 500)
}

/**
 * 桥接 HTTP JSON 请求（模块级共享实现；S4.5 T8 从实例 requestJson 提取——
 * U6 决策回传路由等模块级导出函数无实例上下文）。fetch 经桥接，本机调用不依赖
 * 代理配置；204 / 空 body 返回 undefined；非 2xx 抛 Error。
 */
async function eurekaBridgeRequest(
  path: string,
  init: RequestInit,
  options: { abortSignal?: AbortSignal; timeoutMs?: number; baseUrl?: string } = {}
): Promise<Record<string, unknown> | undefined> {
  const controller = new AbortController()
  const timeoutMs = options.timeoutMs ?? KERNEL_HTTP_TIMEOUT_MS
  const timer = setTimeout(
    () => controller.abort(new DOMException('Eureka kernel request timeout', 'TimeoutError')),
    timeoutMs
  )
  const onAbort = (): void => controller.abort(options.abortSignal?.reason)
  if (options.abortSignal) {
    if (options.abortSignal.aborted) {
      controller.abort(options.abortSignal.reason)
    } else {
      options.abortSignal.addEventListener('abort', onAbort, { once: true })
    }
  }

  try {
    const base = options.baseUrl ?? resolveBridgeBaseUrl()
    const response = await eurekaLocalFetch(`${base}${path}`, { ...init, signal: controller.signal })
    const text = await response.text()
    if (!response.ok) {
      throw new Error(`Kernel returned HTTP ${response.status} for ${path}: ${parseKernelErrorText(text)}`)
    }
    if (!text) return undefined
    try {
      return JSON.parse(text) as Record<string, unknown>
    } catch {
      return undefined
    }
  } finally {
    clearTimeout(timer)
    options.abortSignal?.removeEventListener('abort', onAbort)
  }
}

// ---- R6 激活 / 版本握手（wave-3，2026-12-10）----------------------------------------
// 首回合 SSE 就绪后一次性拉桥 `/healthz` 比对契约版本；不一致 → 主进程 warn（含双方版本）。
// 不阻断（避免自锁）；进程生命周期只查一次（不放大 healthz 轮询）。
let activationHandshakeChecked = false

async function checkActivationHandshakeOnce(): Promise<void> {
  if (activationHandshakeChecked) return
  activationHandshakeChecked = true
  try {
    const payload = await eurekaBridgeRequest('/healthz', { method: 'GET' }, { timeoutMs: 3_000 })
    if (!payload) {
      logger.warn('Eureka activation handshake: empty /healthz payload (bridge may be older)')
      return
    }
    compareActivationHandshake(payload)
  } catch (error) {
    // 探测失败不阻断会话（版本握手是可见性信号，不是启动门）。
    logger.warn('Eureka activation handshake probe failed (non-fatal)', {
      error: error instanceof Error ? error.message : String(error)
    })
  }
}


/** tool.success 缺少 result 时，用 structured/content/outputPaths 组装结果（复制 U0）。 */
function composeToolResult(data: Record<string, unknown>): Record<string, unknown> | undefined {
  const composed: Record<string, unknown> = {}
  for (const key of ['structured', 'content', 'outputPaths']) {
    if (key in data) composed[key] = data[key]
  }
  return Object.keys(composed).length > 0 ? composed : undefined
}

// ---- 9 种核心 type 的映射实现（复制 U0 映射 + Cherry 渲染层字段适配） ----------------
// 注意：ai v6 TextStreamPart 中 text-delta / reasoning-delta 使用 `text` 字段
// （Cherry AiSdkToChunkAdapter / SessionMessageService 均消费 `text`），故在保留 U0
// `textDelta` 语义字段的同时补齐 `text`，保证渲染层可正常显示。


// T9-B.3 B-4（add-only）：身份字段条件透传——字段在场才并入 chunk（旧形态事件
// 产出的 chunk 与改前逐字节一致 = 行为零变更；新形态事件携带核 part 身份供
// B.4 rekey-on-bind / role 过滤 / 块键派生消费，本批只透传不消费）。
function mapTextStart(event: KernelEvent): TextStreamPart<any> {
  const textID = asString(fieldOf(event, 'textID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  return {
    type: 'text-start',
    ...(textID ? { id: textID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


function mapTextDelta(event: KernelEvent): TextStreamPart<any> {
  const delta = asString(fieldOf(event, 'delta'))
  const messageID = asString(fieldOf(event, 'messageID'))
  const partID = asString(fieldOf(event, 'partID'))
  return {
    type: 'text-delta',
    text: delta,
    textDelta: delta,
    ...(messageID ? { messageID } : {}),
    ...(partID ? { partID } : {})
  } as unknown as TextStreamPart<any>
}


function mapTextEnd(event: KernelEvent): TextStreamPart<any> {
  const textID = asString(fieldOf(event, 'textID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  // 2026-12-08 最终回复漏吐修复（A，变更档 20261208_模块8_最终回复漏吐修复.md）：
  // A3 `_DurableTextMapper` 的 `session.next.text.ended` 携带全文 `data.text`（delta 丢帧
  // 时的回填承诺，见 u0_http_bridge.py `_frame("ended", ... text=full)`）。此前本映射只透
  // textID/messageID，丢弃 ended 全文 ? 渲染层仅有 delta 累积器，delta 缺失时最终文本为空。
  // add-only：仅非空字符串并入 `text`，缺/空不伪造（旧形态事件产出的 chunk 逐字节不变）。
  const text = asString(fieldOf(event, 'text'))
  return {
    type: 'text-end',
    ...(textID ? { id: textID } : {}),
    ...(messageID ? { messageID } : {}),
    ...(text ? { text } : {})
  } as unknown as TextStreamPart<any>
}


function mapReasoningStart(event: KernelEvent): TextStreamPart<any> {
  const reasoningID = asString(fieldOf(event, 'reasoningID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  return {
    type: 'reasoning-start',
    ...(reasoningID ? { id: reasoningID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


function mapReasoningDelta(event: KernelEvent): TextStreamPart<any> {
  const delta = asString(fieldOf(event, 'delta'))
  const messageID = asString(fieldOf(event, 'messageID'))
  const partID = asString(fieldOf(event, 'partID'))
  return {
    type: 'reasoning-delta',
    text: delta,
    textDelta: delta,
    ...(messageID ? { messageID } : {}),
    ...(partID ? { partID } : {})
  } as unknown as TextStreamPart<any>
}


function mapReasoningEnd(event: KernelEvent): TextStreamPart<any> {
  const reasoningID = asString(fieldOf(event, 'reasoningID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  return {
    type: 'reasoning-end',
    ...(reasoningID ? { id: reasoningID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


// Phase-2 A/B（2026-12-01，人类授权 runInvocation 发送路径优化）：prokaryon 新核将
// reasoning 以 `part.reasoning.*` 形态单发（**无** `session.next.reasoning.*` 双发；
// text 才有双发）。原 TYPE_MAPPERS 仅键 `session.next.*` → reasoning 在 main 映射层
// 被丢弃（GUI thinkLen=0）。此处补 `part.reasoning.*` 映射，载荷字段 = `text` +
// 蛇形 `part_id`/`message_id`（区别于 session.next.* 的 `delta`+驼峰 partID/messageID）。
// 仅新增 reasoning 三映射；**不**新增 `part.text.*`（避免与 `session.next.text.*` 双发重复）。
function mapPartReasoningStart(event: KernelEvent): TextStreamPart<any> {
  const partID = asString(fieldOf(event, 'part_id'))
  const messageID = asString(fieldOf(event, 'message_id'))
  return {
    type: 'reasoning-start',
    ...(partID ? { id: partID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


function mapPartReasoningDelta(event: KernelEvent): TextStreamPart<any> {
  const delta = asString(fieldOf(event, 'text'))
  const messageID = asString(fieldOf(event, 'message_id'))
  const partID = asString(fieldOf(event, 'part_id'))
  return {
    type: 'reasoning-delta',
    text: delta,
    textDelta: delta,
    ...(messageID ? { messageID } : {}),
    ...(partID ? { partID } : {})
  } as unknown as TextStreamPart<any>
}


function mapPartReasoningEnd(event: KernelEvent): TextStreamPart<any> {
  const partID = asString(fieldOf(event, 'part_id'))
  const messageID = asString(fieldOf(event, 'message_id'))
  return {
    type: 'reasoning-end',
    ...(partID ? { id: partID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


function mapToolCall(event: KernelEvent): TextStreamPart<any> {
  // T9-B.3 B-4（add-only）：callID 之外补 partID（核 part.id）/messageID（条件透传）
  const partID = asString(fieldOf(event, 'partID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  return {
    type: 'tool-call',
    toolCallId: asString(fieldOf(event, 'callID')),
    toolName: asString(fieldOf(event, 'tool')),
    input: fieldOf(event, 'input') ?? {},
    ...(partID ? { partID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


function mapToolResult(event: KernelEvent): TextStreamPart<any> {
  let result = fieldOf(event, 'result')
  if (result === undefined || result === null) {
    result = composeToolResult(dataOf(event))
  }
  // 渲染层 handleToolResult 消费 `output`；`result` 保留 U0 语义并兼容
  // SessionMessageService TextStreamAccumulator 的 legacy 回退路径。
  // T9-B.3 B-4（add-only）：补 partID/messageID（条件透传）
  const partID = asString(fieldOf(event, 'partID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  return {
    type: 'tool-result',
    toolCallId: asString(fieldOf(event, 'callID')),
    output: result,
    result,
    ...(partID ? { partID } : {}),
    ...(messageID ? { messageID } : {})
  } as unknown as TextStreamPart<any>
}


const SEARCH_RECEIPT_STATES: ReadonlySet<string> = new Set(['FOUND', 'ABSENT', 'INCOMPLETE'])

/**
 * 失败帧 result 是否为 WPD/WFTS 搜索回执（D2=B：ok=false 仅当 state=INCOMPLETE 且无正 witness）。
 *
 * 桥侧已把内核 `tool.result` 的 `content`（含 state/coverage/resume/next_action +
 * partial results）放进失败帧的 `data.result`（u0_http_bridge.py:3517），此处据
 * `state` 枚举识别。**仅此类失败帧**才把 result 透传给渲染层作为 response，
 * 普通工具失败帧（result 无 search state）行为与改前完全一致。
 */
function isSearchReceiptResult(value: unknown): value is Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false
  const state = (value as Record<string, unknown>).state
  return typeof state === 'string' && SEARCH_RECEIPT_STATES.has(state)
}

function mapToolFailed(event: KernelEvent): TextStreamPart<any> {
  // T9-B.3 B-4（add-only）：补 partID/messageID（条件透传）
  const partID = asString(fieldOf(event, 'partID'))
  const messageID = asString(fieldOf(event, 'messageID'))
  // WPD/WFTS（D2=B）：失败帧若携带搜索回执 result，则透传到 chunk 的 output/result，
  // 使 ok=false 的 INCOMPLETE 仍可显示 coverage/next_action/resume（不吞 payload）。
  // 普通工具失败帧不含 search state → failedOutput 为 undefined → 行为与改前一致。
  const rawResult = fieldOf(event, 'result')
  const failedOutput = isSearchReceiptResult(rawResult) ? rawResult : undefined
  const chunk: Record<string, unknown> = {
    type: 'tool-error',
    toolCallId: asString(fieldOf(event, 'callID')),
    error: normalizeError(fieldOf(event, 'error')),
    ...(partID ? { partID } : {}),
    ...(messageID ? { messageID } : {})
  }
  if (failedOutput !== undefined) {
    chunk.output = failedOutput
    chunk.result = failedOutput
    const input = fieldOf(event, 'input')
    if (input !== undefined && input !== null) {
      chunk.input = input
    }
  }
  return chunk as unknown as TextStreamPart<any>
}


function mapStepEnded(event: KernelEvent): TextStreamPart<any> {
  const part: Record<string, unknown> = {
    type: 'finish-step',
    finishReason: asString(fieldOf(event, 'finish'), DEFAULT_FINISH_REASON)
  }
  // token/cost 统计放入 providerMetadata.opencode（渲染层 finish-step 仅消费
  // finishReason/providerMetadata；usage 结构由 finish 事件消费，不在本映射范围）。
  const meta: Record<string, unknown> = {}
  const tokens = fieldOf(event, 'tokens')
  if (tokens !== undefined && tokens !== null && typeof tokens === 'object') {
    meta['tokens'] = tokens
  }
  const cost = fieldOf(event, 'cost')
  if (cost !== undefined && cost !== null) {
    meta['cost'] = cost
  }
  if (Object.keys(meta).length > 0) {
    part['providerMetadata'] = { opencode: meta }
  }
  return part as unknown as TextStreamPart<any>
}


function mapStepFailed(event: KernelEvent): TextStreamPart<any> {
  const normalized = normalizeError(fieldOf(event, 'error'))
  const error = new Error(normalized.message)
  error.name = normalized.name
  return { type: 'error', error } as unknown as TextStreamPart<any>
}

// ---- S2-b 委派显式展示：subagent 事件映射（L0-L1 桥接） ------------------------
// Python 桥接（u0_governance_consumer._publish_subagent_event → u0_http_bridge
// _sse_bus_publish）以 SSE raw 帧（data: <json>\n\n，与核事件同帧格式）注入
// subagent-start / subagent-finish 事件。
// - subagent-start：2026-08-25 起改由 subscribeTurn 回调内的 handleSubagentStart
//   异步登记（sessions 表 + 回填 Cherry session id），不再走纯映射（走同一管道）。
// - subagent-finish：仍走本映射（raw chunk，复用 AiSdkToChunkAdapter raw 通道）。
function mapSubagentFinish(event: KernelEvent): TextStreamPart<any> {
  // F21 R18 J2-2（2026-10-12，变更档 20261012_模块8_R18委派卡丢帧链修复.md §2.2）：
  // 桥侧 finish 帧的 `childSessionId` 键 = **核会话 id**（spawn 句柄；report_submission_execution
  // :1779 / 任务合成器 :179），此前被本映射整键丢弃 ? 渲染层配对单腿依赖 ref（乱序/重放即
  // 丢帧，D4 实证）。add-only **条件透传**为 `childKernelSessionId`（与 F20 C2 subagent-terminal
  // 帧命名惯例同构：childSessionId=cherry 寻址 / childKernelSessionId=核 id 审计；键空间不得
  // 混键——核 id 填 cherry 主键会吞掉渲染层 ref 回退）。缺键时不产出该字段（零字节增量）。
  const childKernelSessionId = asString(fieldOf(event, 'childSessionId'))
  const parentSessionId = asString(fieldOf(event, 'parentSessionId'))
  // W1b 收口 GAP-4（add-only）：若原事件携带 runId/run_id 则透传，供渲染侧按 run 过滤乱序旧 finish；
  // 缺键不产出（零字节增量，不臆造）。
  const runId = asString(fieldOf(event, 'runId')) || asString(fieldOf(event, 'run_id'))
  const correction = fieldOf(event, 'correction')
  const cause = fieldOf(event, 'cause')
  return {
    type: 'raw',
    rawValue: {
      type: 'subagent-finish',
      ref: asString(fieldOf(event, 'ref')),
      ...(childKernelSessionId ? { childKernelSessionId } : {}),
      ...(parentSessionId ? { parentSessionId } : {}),
      ...(runId ? { runId } : {}),
      ...(correction === true ? { correction: true } : {}),
      ...(cause && typeof cause === 'object' && !Array.isArray(cause) ? { cause } : {}),
      anchorPath: asString(fieldOf(event, 'anchorPath')),
      status: asString(fieldOf(event, 'status')),
      decision: asString(fieldOf(event, 'decision'))
    }
  } as unknown as TextStreamPart<any>
}

// T9-B.3 B-3（add-only）：message.updated 进入 chunk 流——record.id（info.id）/
// parentID / role 经 raw chunk 透传（raw 先例 = mapSubagentFinish），供 B.4
// rekey-on-bind 与 user 回声 role 过滤消费，本批只透传不消费。
// 行为零变更核实：processKernelEvent 返回值唯一调用点（:1209）丢弃返回值，
// isTurnComplete 纯事件类型判定；渲染侧 RAW 统一分发（callbacks/index.ts:104）
// 按 rawValue.type 过滤，compact/subagent 两路均忽略 'message.updated'。
function mapMessageUpdated(event: KernelEvent): TextStreamPart<any> {
  const info = fieldOf(event, 'info')
  const infoRecord = info !== null && typeof info === 'object' && !Array.isArray(info)
    ? (info as Record<string, unknown>)
    : {}
  return {
    type: 'raw',
    rawValue: {
      type: 'message.updated',
      recordId: asString(infoRecord['id']),
      parentID: asString(infoRecord['parentID']),
      role: asString(infoRecord['role']),
      sessionID: asString(fieldOf(event, 'sessionID'))
    }
  } as unknown as TextStreamPart<any>
}

// type → 映射函数分发表（复制 U0 `_TYPE_MAPPERS`）
// 注意：start 事件必须映射——渲染层 chunk 管线依赖 text-start/reasoning-start
// 先创建块，否则后续 delta 会因无块而空指针（Cannot convert undefined or null to object）。
const TYPE_MAPPERS: Record<string, (event: KernelEvent) => TextStreamPart<any>> = {
  'session.next.text.delta': mapTextDelta,
  'session.next.text.started': mapTextStart,
  'session.next.text.ended': mapTextEnd,
  'session.next.reasoning.delta': mapReasoningDelta,
  'session.next.reasoning.started': mapReasoningStart,
  'session.next.reasoning.ended': mapReasoningEnd,
  // Phase-2 B（2026-12-01）：prokaryon reasoning 单发形态（无 session.next.* 双发）
  'part.reasoning.started': mapPartReasoningStart,
  'part.reasoning.delta': mapPartReasoningDelta,
  'part.reasoning.ended': mapPartReasoningEnd,
  'session.next.tool.called': mapToolCall,
  'session.next.tool.success': mapToolResult,
  'session.next.tool.failed': mapToolFailed,
  'session.next.step.ended': mapStepEnded,
  'session.next.step.failed': mapStepFailed,
  'subagent-finish': mapSubagentFinish,
  // T9-B.3 B-3（add-only）：record.id 实时供给自此过界（原在此返回 null 被丢弃）
  'message.updated': mapMessageUpdated
}

/**
 * 将 opencode SSE 事件转换为 AI SDK `TextStreamPart`（复制 U0 `map_to_text_stream_part`）。
 *
 * 关键约束：control / internal / unknown 事件返回 null——其中 control 事件由
 * `extractControlRequest()` 单独分流，绝不进入文本流。
 */
// T9-B.3（add-only 导出）：纯映射函数导出供契约测试直调（逻辑零改动）。
export function mapToTextStreamPart(event: KernelEvent): TextStreamPart<any> | null {
  const etype = event.type
  if (typeof etype !== 'string') return null
  if (CONTROL_EVENT_TYPES.has(etype)) return null
  const mapper = TYPE_MAPPERS[etype]
  return mapper ? mapper(event) : null
}

/** 提取 permission/question 控制事件（U3 通道专用，不入文本流，复制 U0）。 */
function extractControlRequest(event: KernelEvent): EurekaControlRequest | null {
  const etype = event.type
  if (typeof etype !== 'string' || !CONTROL_EVENT_TYPES.has(etype)) return null
  return {
    type: etype,
    sessionID: asString(fieldOf(event, 'sessionID')),
    requestID: asString(fieldOf(event, 'id') || fieldOf(event, 'requestID')),
    data: dataOf(event)
  }
}

// ---- AgentStream（EventEmitter 形式，与 opencode 核语义对齐） --------------------


class EurekaAgentStream extends EventEmitter implements AgentStream {
  declare emit: (event: 'data', data: AgentStreamEvent) => boolean
  declare on: (event: 'data', listener: (data: AgentStreamEvent) => void) => this
  declare once: (event: 'data', listener: (data: AgentStreamEvent) => void) => this
  /** opencode session id（取自 session.create），供上层 resume 复用。 */
  sdkSessionId?: string
}

// ---- 服务实现 ----------------------------------------------------------------------


// ---- S4.5 T8：U6 决策回传路由（payload.source 分流，T1 §2.5 三键映射） -----------
// O-3 最终形态口径（2026-09-01）：ask_/gq_ 前缀分流已废除——两前缀的唯一生产者是
// 已移除的合成 tool-call 渲染分支（renderAskCard/renderGovernanceQuestionCard），
// 无存续生产者；U6 载荷自带全部寻址键且渲染卡与回传永远同键（question_id），
// 前缀切片是多余且易错的路由层（ask_per_ 双前缀事故先例）。
// B5 处置：GOVERNANCE_QUESTION_PENDING/EC7_PENDING_ASKS 渲染期登记废除——渲染侧
// awaiting 状态由 u6Adjudication store 承载（T7 F-H ②不漏/③不留），回传寻址由
// u6 载荷五键承载（question_id/source/submission_id/request_id/session_id），
// 主进程无需内存登记（重启后仍可回传，P4-3 友好）。

/** U6 决策回传载荷（渲染层 u6Decision.buildU6DecisionPayload 契约形态）。 */
export interface U6DecisionRoutingPayload {
  question_id: string
  source: 'governance_submission' | 'permission_ask'
  submission_id: string | null
  request_id: string | null
  session_id: string
  decision: { decision: string; selected_option: string | null; comment: string | null }
}

/**
 * 从请示卡提交载荷提取 U6 决策回传载荷（ipc.ts AgentToolPermission_Response
 * handler 调用）。缺键 fail-closed：载荷不合法返回 null（handler 回 {success:false}，
 * 渲染层卡保持 pending 可重试）。
 */
export function extractU6DecisionPayload(
  updatedInput: Record<string, unknown> | undefined
): U6DecisionRoutingPayload | null {
  const u6 = updatedInput?.u6
  if (!u6 || typeof u6 !== 'object' || Array.isArray(u6)) return null
  const p = u6 as Record<string, unknown>
  const decision = p.decision
  if (typeof p.question_id !== 'string' || !p.question_id) return null
  if (p.source !== 'governance_submission' && p.source !== 'permission_ask') return null
  if (typeof p.session_id !== 'string' || !p.session_id) return null
  if (!decision || typeof decision !== 'object') return null
  const d = decision as Record<string, unknown>
  if (typeof d.decision !== 'string' || !d.decision) return null
  return {
    question_id: p.question_id,
    source: p.source,
    submission_id: typeof p.submission_id === 'string' ? p.submission_id : null,
    request_id: typeof p.request_id === 'string' ? p.request_id : null,
    session_id: p.session_id,
    decision: {
      decision: d.decision,
      selected_option: typeof d.selected_option === 'string' ? d.selected_option : null,
      comment: typeof d.comment === 'string' ? d.comment : null
    }
  }
}

/** EC-7 请示卡选项 label -> 核 permission reply 值映射（与 Python U3 build_ec7_options 对齐）。 */
const EC7_LABEL_TO_REPLY: ReadonlyMap<string, 'once' | 'always' | 'reject'> = new Map([
  ['允许一次（仅本次）', 'once'],
  ['始终允许', 'always'],
  ['拒绝并告知理由', 'reject']
])
// 挂起选项：人类选择后不 reply（保持核 permission 挂起——与"不点击就不放行"语义一致）
const EC7_HOLD_LABEL = '挂起稍后决定'

/**
 * 处理 U6 请示卡的人类提交（S4.5 T8 决策回传 8 跳对齐——渲染层 submitU6Decision
 * → respondToPermission IPC（updatedInput.u6 载荷）→ 本函数按 payload.source 分流）：
 *
 * - governance_submission → 复用 resolveGovernanceDecision 语义（label→allow/deny
 *   + rationale）→ POST 桥接 /api/governance/submission/:sid/reply（body 增携
 *   question_id——桥接结算后调 PY u6.resolve 唤醒，8 跳终点保留）；
 * - permission_ask → 复用 EC7 选项三值映射（挂起不 reply，保持核请求挂起）→
 *   POST 桥接 /api/session/:sid/permission/:rid/reply（body 增携 question_id，
 *   桥接透传核 reply 后调 PY u6.resolve——pyi resolve 契约路由）。
 *
 * 渲染卡与决策回传永远同键（question_id，T1 §2.5），不存在半迁移断链形态。
 */
export async function resolveU6QuestionDecision(
  u6: U6DecisionRoutingPayload
): Promise<{ handled: boolean; decision?: 'allow' | 'deny'; reply?: 'once' | 'always' | 'reject' }> {
  const label = u6.decision.selected_option ?? u6.decision.decision

  if (u6.source === 'governance_submission') {
    if (!u6.submission_id) {
      logger.warn('Eureka U6 governance decision without submission_id, rejected', {
        questionId: u6.question_id
      })
      return { handled: false }
    }
    const { decision, rationale } = resolveGovernanceDecision({ u6: label })
    // f23 E5b-1：人类补充说明（comment，填空/补充通道）随 body 原样透传桥接层
    // （add-only 字段；桥接端忽略时行为与旧版等价——向后兼容）。修前 comment 在本
    // 分支被丢弃（permission_ask 分支早已经 message 通道透传）。
    await eurekaBridgeRequest(
      `/api/governance/submission/${u6.submission_id}/reply`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision,
          rationale,
          question_id: u6.question_id,
          comment: u6.decision.comment
        })
      },
      { timeoutMs: 10_000 }
    )
    logger.info('Eureka U6 governance decision replied', {
      questionId: u6.question_id,
      submissionId: u6.submission_id,
      decision
    })
    // DK-2：UI 决策回传成功 → 核销 awaiting 持久化行（fire-and-forget，
    // 核销失败不阻断回传主路径——对账拉取会短暂重见该条，由键级防重兜底）
    u6AwaitingMarkResolvedHook?.(u6.question_id, u6.submission_id)
    return { handled: true, decision }
  }

  // permission_ask：寻址键齐全性 fail-closed（缺 session/request 键拒绝回传）
  if (!u6.request_id || !u6.session_id) {
    logger.warn('Eureka U6 permission decision missing request_id/session_id, rejected', {
      questionId: u6.question_id
    })
    return { handled: false }
  }
  const reply = EC7_LABEL_TO_REPLY.get(label)
  // 挂起选项（或未知 label）：不 reply，保持核 permission 挂起（默认 deny 语义：
  // 人类未裁决 → 不放行）。渲染卡仍收起（载荷已提交，U6 条目由渲染侧管理）。
  if (label === EC7_HOLD_LABEL || !reply) {
    logger.info('Eureka U6 permission ask held (no reply)', {
      questionId: u6.question_id,
      requestId: u6.request_id,
      label: label ?? '(empty)'
    })
    return { handled: true }
  }
  const message =
    label === '拒绝并告知理由'
      ? u6.decision.comment ?? 'EC-7 人类裁决拒绝：契约变更未经批准，不执行（人类三权不可绕过）'
      : u6.decision.comment ?? undefined
  await eurekaBridgeRequest(
    `/api/session/${u6.session_id}/permission/${u6.request_id}/reply`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reply, message, question_id: u6.question_id })
    },
    { timeoutMs: 10_000 }
  )
  logger.info('Eureka U6 permission decision replied', {
    questionId: u6.question_id,
    requestId: u6.request_id,
    reply
  })
  // DK-2：UI 决策回传成功 → 核销 awaiting 持久化行（permission_ask 型
  // submission_id=null，按 question_id 核销；挂起选项不 reply 不核销——请示仍开放）
  u6AwaitingMarkResolvedHook?.(u6.question_id, u6.submission_id)
  return { handled: true, reply }
}

// ---- f23 E5b-3（2026-10-17）：核原生 question 路由（B1 路线） ----------------------
// 变更档：.trae/documents/20261017_模块0_U0契约回传载荷扩展.md；设计正本：
// .trae/specs/f23-ac-paradigm-migration/ledger/e5b_4c_design.md §3.2（Step 2/3）。
// 链路：question.v2.asked 控制事件（携带 tool.callID）→ 本模块登记
// callID → {que_requestID, kernelSessionID} 映射（模块级单例——handleControlRequest 是
// 按 invoke 实例化的类方法，而 IPC 回传 handler 为模块级导出，映射须跨两者存活）→
// 渲染层核原生卡（AskUserQuestionCard kernel 模式，requestId=callID）提交 →
// AgentToolPermission_Response（updatedInput.kernelQuestion）→ resolveKernelQuestionDecision
// → 桥接 reply/reject → U0 → 核。缺键/未登记一律 fail-closed（返回 false，卡保持 pending 可重试）。

/** 核原生卡提交载荷（渲染层 AskUserQuestionCard kernel 模式组装）。 */
export interface KernelQuestionDecisionPayload {
  /** 完整答案矩阵（按题序、每题标签数组；多选=多标签；自定义填空文本作元素）。 */
  answers?: string[][]
  /** 拒绝回答出口（核 reject 端点；agent 收到 "user dismissed" 后继续判断）。 */
  reject?: boolean
}

/**
 * 从卡提交载荷提取核原生 question 决策（ipc.ts AgentToolPermission_Response 调用）。
 * 缺键/非法形态 fail-closed 返回 null（handler 回 {success:false}，卡保持 pending 可重试）。
 */
export function extractKernelQuestionPayload(
  updatedInput: Record<string, unknown> | undefined
): KernelQuestionDecisionPayload | null {
  const kq = updatedInput?.kernelQuestion
  if (!kq || typeof kq !== 'object' || Array.isArray(kq)) return null
  const p = kq as Record<string, unknown>
  if (p.reject === true) return { reject: true }
  const rawAnswers = p.answers
  if (!Array.isArray(rawAnswers) || rawAnswers.length === 0) return null
  const answers: string[][] = []
  for (const row of rawAnswers) {
    if (!Array.isArray(row)) return null
    const labels: string[] = []
    for (const label of row) {
      if (typeof label !== 'string') return null
      labels.push(label)
    }
    answers.push(labels)
  }
  return { answers }
}

/**
 * callID → 核 question 寻址映射（模块级单例）。生命周期：登记于 question.v2.asked
 * 控制事件（登记面 = registerKernelQuestionFromControl）；回答/拒绝成功即删（重复提交
 * fail-closed 不重复投递）；容量上限兜底未应答悬挂条目（LRU 驱逐最旧）。
 */
export class KernelQuestionRelay {
  private readonly entries = new Map<string, { requestID: string; kernelSessionID: string }>()
  /** 容量上限（悬挂未答条目兜底；正常路径解决即删）。 */
  private readonly capacity = 128

  register(callID: string, requestID: string, kernelSessionID: string): void {
    if (this.entries.has(callID)) this.entries.delete(callID)
    this.entries.set(callID, { requestID, kernelSessionID })
    while (this.entries.size > this.capacity) {
      const oldest = this.entries.keys().next().value
      if (oldest === undefined) break
      this.entries.delete(oldest)
    }
  }

  get(callID: string): { requestID: string; kernelSessionID: string } | null {
    return this.entries.get(callID) ?? null
  }

  delete(callID: string): void {
    this.entries.delete(callID)
  }

  /** 该 kernel 会话是否仍有未收尾（待人类回答）的 question 条目。 */
  hasPendingForSession(kernelSessionID: string): boolean {
    for (const entry of this.entries.values()) {
      if (entry.kernelSessionID === kernelSessionID) return true
    }
    return false
  }

  /** turn 收口/中止时清理本会话挂起条目，防陈旧 pending 影响后续回合判定。 */
  clearSession(kernelSessionID: string): void {
    for (const [callID, entry] of [...this.entries.entries()]) {
      if (entry.kernelSessionID === kernelSessionID) this.entries.delete(callID)
    }
  }

  size(): number {
    return this.entries.size
  }

  /** 测试面：清空（用例隔离；运行期不调用）。 */
  clear(): void {
    this.entries.clear()
  }
}

export const kernelQuestionRelay = new KernelQuestionRelay()

type KernelQuestionResolvedListener = () => void
const kernelQuestionResolvedListeners = new Map<string, Set<KernelQuestionResolvedListener>>()

/**
 * 2026-12-15（GAP-04）：question reply/reject 成功后的进程内通知（非 IPC、非新证据源）——
 * 供活跃 turn 清零 watchdog 的 busyWindows / unknown 计时。
 */
export function registerKernelQuestionResolvedListener(
  kernelSessionID: string,
  listener: KernelQuestionResolvedListener
): () => void {
  let listeners = kernelQuestionResolvedListeners.get(kernelSessionID)
  if (!listeners) {
    listeners = new Set()
    kernelQuestionResolvedListeners.set(kernelSessionID, listeners)
  }
  listeners.add(listener)
  return () => {
    const current = kernelQuestionResolvedListeners.get(kernelSessionID)
    if (!current) return
    current.delete(listener)
    if (current.size === 0) kernelQuestionResolvedListeners.delete(kernelSessionID)
  }
}

function notifyKernelQuestionResolved(kernelSessionID: string): void {
  const listeners = kernelQuestionResolvedListeners.get(kernelSessionID)
  if (!listeners) return
  for (const listener of [...listeners]) {
    try {
      listener()
    } catch {
      /* listeners must never throw */
    }
  }
}

/**
 * question.v2.asked 控制事件 → 登记 callID→{que_requestID, kernelSessionID}。
 * 键来源：事件载荷 tool.callID（核 question 工具 execute 透传的 input.tool）+ 事件 id
 * （que_ 请求 id，extractControlRequest 已提取）。缺键不登记（返回 null + warn）。
 */
export function registerKernelQuestionFromControl(
  request: EurekaControlRequest,
  kernelSessionId: string
): string | null {
  const tool = request.data.tool
  const callID =
    tool !== null && typeof tool === 'object' && !Array.isArray(tool)
      ? asString((tool as Record<string, unknown>).callID)
      : ''
  const requestID = request.requestID
  const sessionID = kernelSessionId || request.sessionID
  if (!callID || !requestID || !sessionID) {
    logger.warn('Eureka kernel question control event missing callID/requestID/sessionID, not registered', {
      callID,
      requestID,
      sessionID
    })
    return null
  }
  kernelQuestionRelay.register(callID, requestID, sessionID)
  return callID
}

/**
 * 核原生卡决策回传（B1 路线回传段）：查 callID 映射 → 桥接 reply/reject。
 * - reject → POST /api/session/:sid/question/:rid/reject（无 payload）；
 * - answers → POST /api/session/:sid/question/:rid/reply（body {answers: string[][]}）。
 * 未登记/缺 answers：fail-closed false（卡保持 pending 可重试）；成功即删映射。
 */
export async function resolveKernelQuestionDecision(
  callID: string,
  payload: KernelQuestionDecisionPayload
): Promise<boolean> {
  const entry = kernelQuestionRelay.get(callID)
  if (!entry) {
    logger.warn('Eureka kernel question decision without registered request, fail-closed', { callID })
    return false
  }
  if (payload.reject) {
    await eurekaBridgeRequest(
      `/api/session/${entry.kernelSessionID}/question/${entry.requestID}/reject`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' } },
      { timeoutMs: 10_000 }
    )
    kernelQuestionRelay.delete(callID)
    notifyKernelQuestionResolved(entry.kernelSessionID)
    logger.info('Eureka kernel question rejected (dismissed)', {
      callID,
      requestID: entry.requestID,
      kernelSessionId: entry.kernelSessionID
    })
    return true
  }
  if (!payload.answers || payload.answers.length === 0) {
    logger.warn('Eureka kernel question decision missing answers, fail-closed', { callID })
    return false
  }
  await eurekaBridgeRequest(
    `/api/session/${entry.kernelSessionID}/question/${entry.requestID}/reply`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers: payload.answers })
    },
    { timeoutMs: 10_000 }
  )
  kernelQuestionRelay.delete(callID)
  notifyKernelQuestionResolved(entry.kernelSessionID)
  logger.info('Eureka kernel question replied', {
    callID,
    requestID: entry.requestID,
    kernelSessionId: entry.kernelSessionID,
    questionCount: payload.answers.length
  })
  return true
}

/**
 * 2026-12-12 会话二重投影修复：首回合 createKernelSession 后的「立即绑定」安全包装。
 *
 * 目的：在核 `session.created` 事件到达前，把 UI 会话行绑定到核会话 id，使
 * `registerKernelMirrorSession` 的 P0-2 查重按 ks 命中 UI 行（created:false），
 * 不再新建镜像行 / 目录行。失败只 warn，绝不阻断回合（回合末 persist 仍兜底）。
 *
 * `binder` 可注入（测试用）；缺省走 `sessionService.bindKernelSessionMapping`。
 */
export async function bindKernelSessionMappingSafely(
  sessionId: string,
  kernelSessionId: string,
  binder?: (sessionId: string, kernelSessionId: string) => Promise<unknown>
): Promise<boolean> {
  try {
    if (binder) await binder(sessionId, kernelSessionId)
    else await sessionService.bindKernelSessionMapping(sessionId, kernelSessionId)
    return true
  } catch (error) {
    logger.warn('Eureka kernel->cherry session bind failed (turn continues; persist fallback)', {
      sessionId,
      kernelSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return false
  }
}

class EurekaAgentService implements AgentServiceInterface {
  constructor(private readonly options: EurekaAgentServiceOptions = {}) {}

  // F-L/F-M relay 状态在模块级单例 sessionRelay（见文件底部）——本类 invoke 是
  // 按次实例化的（SessionMessageService 注册表 new），relay 必须在进程级单例上
  // 才能跨 invoke 存活。isSessionDirty/clearSessionDirty 委托到单例。
  public isSessionDirty(cherryId: string): boolean {
    return sessionRelay.isDirty(cherryId)
  }

  public clearSessionDirty(cherryId: string): void {
    sessionRelay.clearDirty(cherryId)
  }

  private registerSessionRelay(kernelSessionId: string, cherryId: string, agentId: string): void {
    sessionRelay.register(kernelSessionId, cherryId, agentId)
  }

  private startChildStreamBridge(childKernelSessionId: string, cherryId: string, agentId: string): void {
    sessionRelay.startChildStreamBridge(childKernelSessionId, cherryId, agentId)
  }

  /**
   * 发起一次 Eureka agent 流式调用（实现 AgentServiceInterface）。
   *
   * 流程：create_session → send_prompt → 订阅 SSE → SSE→TextStreamPart 映射 →
   * emit AgentStreamEvent（同时经 SessionStreamBus 发射到 Cherry IPC 管道）。
   *
   * @param prompt 用户提示文本
   * @param session Cherry agent 会话（session.id / session.agent_id 用于 IPC 总线寻址）
   * @param abortController 取消句柄——abort 时先调核 interrupt 再 emit cancelled
   * @param lastAgentSessionId 上一次的 opencode session id（可复用，退化新建）
   */
  async invoke(
    prompt: string,
    session: GetAgentSessionResponse,
    abortController: AbortController,
    lastAgentSessionId?: string,
    _thinkingOptions?: AgentThinkingOptions,
    _images?: Array<{ data: string; media_type: string }>
  ): Promise<AgentStream> {
    // f26 W4-M1c（C5）：eureka agent 类型在 madoka 关闭时不可调用（防御纵深；主门控在
    // SessionMessageService 路由层）。`code-agent`（纯 chatbox 运行面）不受影响。
    if (session.agent_type === 'eureka') {
      assertMadokaEnabled('eureka-agent-service')
    }
    const aiStream = new EurekaAgentStream()

    // 思考档位透传（2026-12-10，W3b）：从 thinkingOptions 读取会话思考档位并随 prompt 下发。
    // 统一档位以 `variant` 承载（`reasoningLevel` 为兼容别名）；`auto` / 空 → 不发送
    // （核沿用会话绑定 / provider 默认）。`AgentThinkingOptions` 本任务不扩（写面隔离），
    // 此处以结构兼容方式读取可选字段。
    const thinkingOptionsForVariant = _thinkingOptions as
      | (AgentThinkingOptions & { variant?: unknown; reasoningLevel?: unknown })
      | undefined
    const rawReasoningVariant = thinkingOptionsForVariant?.variant ?? thinkingOptionsForVariant?.reasoningLevel
    const reasoningVariant =
      typeof rawReasoningVariant === 'string' &&
      rawReasoningVariant.trim() &&
      rawReasoningVariant.trim().toLowerCase() !== 'auto'
        ? rawReasoningVariant.trim()
        : undefined

    // 异步处理放下一个 tick，让监听者先订阅（与 opencode 核语义对齐）
    setImmediate(() => {
      this.runInvocation(
        prompt,
        session,
        abortController,
        aiStream,
        lastAgentSessionId,
        _thinkingOptions?.agent,
        reasoningVariant
      ).catch(
        (error) => {
          logger.error('Eureka invocation failed', {
            sessionId: session.id,
            error: error instanceof Error ? { name: error.name, message: error.message } : String(error)
          })
          aiStream.emit('data', {
            type: 'error',
            error: error instanceof Error ? error : new Error(String(error))
          })
        }
      )
    })

    return aiStream
  }

  private async runInvocation(
    prompt: string,
    session: GetAgentSessionResponse,
    abortController: AbortController,
    aiStream: EurekaAgentStream,
    lastAgentSessionId?: string,
    selectedAgent?: string,
    reasoningVariant?: string
  ): Promise<void> {
    let kernelSessionId = ''
    let ended = false
    // f45 B7e / f47：本回合生效的 agent 在 try 内按降级判定计算（降级强制 local-chat）。

    // Phase-2 D（2026-12-01）：分段插桩（EUREKA_PERF_TRACE=1 门控；关时 sendT0=0、无计时/无日志 = 零开销）
    const perfTrace = process.env.EUREKA_PERF_TRACE === '1'
    const perfSink: InvokePerfSink | undefined = perfTrace ? { providerFetchMs: 0, configReadMs: 0 } : undefined
    let sendT0 = 0
    let firstVisibleRecorded = false

    // f44 F44-A（A2）：降级工具审计上下文。`degraded` 在 provider/model 解析后置位；
    // 审计只记录、不阻断（失败仅 warn）；toolCallId→toolName 供 result/error 复用工具名。
    let degraded = false
    const toolNameByCallId = new Map<string, string>()

    /** 终止事件只发一次（complete / cancelled / error 互斥）。 */
    const finishOnce = (event: AgentStreamEvent): void => {
      if (ended) return
      ended = true
      aiStream.emit('data', event)
    }

    /** chunk 事件：emit 到 AgentStream + publish 到 SessionStreamBus（IPC 管道）。 */
    const emitChunk = (chunk: TextStreamPart<any>): void => {
      if (ended) return
      // f44 F44-A（A2）：降级模型下的工具调用审计（add-only；不阻断、不改既有消费）。
      // 在 emit 前置 `degraded=true`，确保下游（SSE/StreamBus）都能看到警告标志。
      if (degraded && (chunk.type === 'tool-call' || chunk.type === 'tool-result' || chunk.type === 'tool-error')) {
        try {
          const anyChunk = chunk as unknown as Record<string, any>
          const toolCallId = typeof anyChunk.toolCallId === 'string' ? anyChunk.toolCallId : ''
          let kind: 'called' | 'succeeded' | 'failed'
          if (chunk.type === 'tool-call') {
            kind = 'called'
            if (toolCallId && typeof anyChunk.toolName === 'string') {
              toolNameByCallId.set(toolCallId, anyChunk.toolName)
            }
          } else if (chunk.type === 'tool-result') {
            kind = 'succeeded'
          } else {
            kind = 'failed'
          }
          const toolName =
            typeof anyChunk.toolName === 'string'
              ? anyChunk.toolName
              : toolCallId
                ? toolNameByCallId.get(toolCallId)
                : undefined
          appendDegradedToolAudit({
            ts: new Date().toISOString(),
            sessionId: session.id,
            ...(kernelSessionId ? { kernelSessionId } : {}),
            toolCallId,
            ...(toolName ? { toolName } : {}),
            kind,
            ok: kind !== 'failed',
            degraded: true
          })
          anyChunk.degraded = true
        } catch (error) {
          logger.warn('Eureka degraded tool audit failed (non-blocking)', {
            error: error instanceof Error ? error.message : String(error)
          })
        }
      }
      aiStream.emit('data', { type: 'chunk', chunk })
      // Phase-2 D：首帧（相对 sendT0）——send 之后首个本会话 emitChunk = 主进程收到首帧
      if (perfTrace && sendT0 > 0 && !firstVisibleRecorded) {
        firstVisibleRecorded = true
        try {
          logger.info('Eureka invoke first visible trace', {
            cherrySessionId: session.id,
            kernelSessionId: kernelSessionId || undefined,
            firstVisibleMainMs: Date.now() - sendT0
          })
        } catch {
          /* instrumentation never throws */
        }
      }
      // U6 carve-out（2026-09-04 T16 ④-c 活测实证）：U6 信号 part 不受
      // publishToBus=false 抑制——GUI 会话（SessionMessageService 桥接，publishToBus=false
      // 防文本双渲染）下，turn 内到达的 U6 信号只进 HTTP SSE 流，被渲染层
      // AiSdkToChunkAdapter default 分支静默忽略，而 relay 路径在活动 turn 跳过
      // （防双发），两侧同时不覆盖 → question_card 静默蒸发。U6 part 非文本，
      // SSE 路径不消费，推 bus 无双渲染风险（渲染层按 signal_id 去重兜底）。
      // 生产 gate 统一走已单测的纯判定（U6 carve-out + R9 intent/start carve-out）。
      if (shouldPublishChunkToBus(this.options.publishToBus, chunk)) {
        sessionStreamBus.publish(session.id, {
          sessionId: session.id,
          agentId: session.agent_id,
          type: 'chunk',
          chunk: chunk as TextStreamPart<Record<string, any>>
        })
      }
    }

    try {
      // 步骤 0：每次 Eureka 调用前同步唯一真相源中的 agent prompt/provider；
      // 配置变化时先重启核，避免会话继续使用已过期的治理协议。
      const tReady0 = perfTrace ? Date.now() : 0
      // (a) ensureReady 不改：prokaryon 下近零成本；memo 会跳过 DK-1 notifyReady，破坏回填再武装
      await openCodeKernelManager.ensureReady()
      const ensureReadyMs = perfTrace ? Date.now() - tReady0 : 0

      // (b) provider 合并：本 invoke 内 getAvailableProviders 至多一次（fail-open 保留）
      const getProviders = this.makeProviderResolver(perfSink)
      // f47 本地纯对话降级（主进程唯一真相源）：无标准 provider 且本地服务 running → degraded。
      // 有标准 provider（哪怕 API 故障/超时/503）? isStandardProviderConfigured=true ? 绝不降级。
      // provider 解析失败 → fail-open 视为未降级（不因本判定改变既有失败语义/静默切本地）。
      let providersForDegraded: Awaited<ReturnType<typeof getAvailableProviders>> = []
      try {
        providersForDegraded = await getProviders()
      } catch (error) {
        logger.warn('Eureka degraded check: provider resolution failed (fail-open, assume not degraded)', {
          sessionId: session.id,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      degraded = isDegradedProviderState(providersForDegraded, eurekaLocalModelService.status())
      // 降级强制 local-chat（覆盖 selectedAgent）；非降级保持 selectedAgent / 'eureka'（旧行为）。
      const targetAgent = resolveTargetAgent(degraded, selectedAgent)
      const tModel0 = perfTrace ? Date.now() : 0
      const boundSession = await this.ensureSessionModel(session, getProviders, degraded)
      const ensureModelMs = perfTrace ? Date.now() - tModel0 : 0
      const modelRef = await this.syncKernelProvider(boundSession, getProviders, perfSink)

      // 搜索 Key 同步（1.0.0-e 实机）：用户已在模型服务配置 DeepSeek Key，但当前会话绑定模型
      // 可能不是 DeepSeek provider；prokaryon 核只认 provider_contract + key overlay。这里用已解析的
      // providersForDegraded（不重复调 getAvailableProviders）把所有官方 DeepSeek provider 一并
      // 同步契约 + key。fail-open：只 warn，不阻断 invoke，不记录 key 值。
      if ((process.env.EUREKA_KERNEL_BACKEND || '').trim() === 'prokaryon' && providersForDegraded.length > 0) {
        try {
          const searchKeysSync = syncProkaryonSearchProviderKeys(providersForDegraded)
          if (
            !searchKeysSync.ok ||
            (searchKeysSync.matchedProviderIds.length > 0 && searchKeysSync.skippedProviderIds.length > 0)
          ) {
            logger.warn('Eureka prokaryon DeepSeek search provider sync skipped/failed', {
              matchedProviderIds: searchKeysSync.matchedProviderIds,
              syncedProviderIds: searchKeysSync.syncedProviderIds,
              skippedProviderIds: searchKeysSync.skippedProviderIds,
              errors: searchKeysSync.errors
            })
          }
        } catch (error) {
          logger.warn('Eureka prokaryon DeepSeek search provider sync threw (fail-open)', {
            error: error instanceof Error ? error.message : String(error)
          })
        }
      }

      // 步骤 1：创建会话。eureka 工作目录 = **会话仓优先、回退工程根**（W6-A，2026-12-02）：
      // 取会话 accessible_paths[0]（用户在 Cherry 选定的工程仓）；会话显式空根（未选工程仓）
      // 时仅内核内部 cwd 回退 EUREKA_PROJECT_ROOT——**绝不把该兜底写回会话 accessible_paths /
      // IDE roots / 侧栏分组**（会话级工程仓决策由 agentWorkspace/SessionService 显式空根保留 [],
      // 镜像兜底也保留所属会话空根），避免形成隐藏回跳 D:\eureka_agent。
      const sessionAccessiblePaths = (session as { accessible_paths?: unknown } | null)?.accessible_paths
      const sessionRoot = Array.isArray(sessionAccessiblePaths)
        ? (typeof sessionAccessiblePaths[0] === 'string' ? sessionAccessiblePaths[0].trim() : '')
        : ''
      const workdir = sessionRoot || EUREKA_PROJECT_ROOT
      const tCreate0 = perfTrace ? Date.now() : 0
      kernelSessionId = await this.createKernelSession(
        lastAgentSessionId,
        abortController.signal,
        modelRef,
        workdir,
        targetAgent
      )
      const sessionCreateMs = perfTrace ? Date.now() - tCreate0 : 0
      aiStream.sdkSessionId = kernelSessionId
      logger.info('Eureka kernel session created', { cherrySessionId: session.id, kernelSessionId })

      // 2026-12-12 会话二重投影修复：**立即**把 UI 行绑定到核会话 id（复用/新建均幂等）。
      // 若等到回合末 persist 才写，核 session.created 会先建一条 name=eureka 的镜像行并写目录，
      // 形成「同一核会话两条投影」。bind 失败只 warn（不阻断回合；persist 仍兜底）。
      await bindKernelSessionMappingSafely(session.id, kernelSessionId)

      // 发射 raw init chunk（与原生 agent 行为对齐）：
      // 渲染层 adapter 收到 type='init' 时回调 onSessionUpdate → persistAgentSessionId，
      // 把内核会话 id 持久化到 Cherry（主进程 sessionMessagesTable + 渲染层 DB）。
      // 下一轮消息主进程 getLastAgentSessionId 才能取到它 → createKernelSession 复用
      // 同一 opencode 会话 → 上下文拼接完全由 opencode 原生完成（与原生 opencode 一致）。
      emitChunk({
        type: 'raw',
        rawValue: {
          type: 'init',
          session_id: kernelSessionId,
          slash_commands: [],
          tools: []
        }
      } as unknown as TextStreamPart<any>)

      // 步骤 2：订阅主进程全局事件流的本会话频道（全局订阅器就绪 = 事件通路就绪）。
      // 必须在 prompt 之前——核执行快时回合事件会在订阅前产生并丢失（SSE 不重放）。
      // 2026-08-25 方案C 传输层：不再 per-invoke openSseStream，改为订阅 GlobalEventStream
      // 的单条常驻 SSE（连接 O(1)），session 过滤由主进程内存 Map 完成。
      // F-L/F-M（2026-08-30）：注册常驻 relay——turn 结束后主会话频道仍由 relay
      // 持有订阅（推送续跑/后台事件经 bus 转发 + dirty 标记），turn listener
      // 的 finally 注销不再导致「turn 外事件无消费者」。
      this.registerSessionRelay(kernelSessionId, session.id, session.agent_id)
      // 2026-12-10 C 修复（H1 收敛）：复用分支在订阅前解析终态基线；禁止 undefined 静默当“无旧终态”。
      // 复用被中断/失败会话时，旧 `session.terminal` 可能被核重放并秒杀真实新回合；基线不可得
      // （canonical 有界重试仍不可达）即显式失败关闭。全新会话（非复用）无 prior 终态风险，零额外请求。
      let turnBaseline: TurnTerminalBaseline = { resolved: true, seq: null }
      if (lastAgentSessionId != null && kernelSessionId === lastAgentSessionId) {
        turnBaseline = await this.resolveTurnBaselineTerminalSeq(kernelSessionId, abortController.signal)
        if (!turnBaseline.resolved) {
          throw new Error(
            'Eureka 回合基线无法建立：canonical /api/session/:id/state 有界重试后仍不可达。为避免陈旧终态误杀新回合，已失败关闭——请稍后重试，或检查核/桥健康。'
          )
        }
      }
      const turn = this.subscribeTurn(kernelSessionId, abortController, emitChunk, session, turnBaseline)
      try {
        // T-02（2026-08-27 时序故障注入测试族）：prompt 下发前必须确认全局 SSE 已建连。
        // 缺陷锚：subscribe() 同步注册 listener 后 ensureConnected() 异步建连——
        // 建连窗口内核产生的事件全部丢失（SSE 不重放），首 invoke 冷启动必现。
        // 建连失败/超时 → 抛错走失败关闭（error 终态），绝不带病下发。
        // (d) 温轮已连接即跳过（省 microtask）；冷轮仍 await+超时+失败关闭（SSE 先连红线保留）
        const tWait0 = perfTrace ? Date.now() : 0
        await this.ensureStreamReady()
        const waitConnectMs = perfTrace ? Date.now() - tWait0 : 0

        // S4.5 T14 Batch 2（E18 验收①：会话启动时点原子性）：先落基线清单再发
        // 首指令——顺序前置（await 在 sendKernelPrompt 之前，首改动不漏计）；
        // hooks 内部失败降级 warn 不阻断对话（治理「降级不阻断」先例）。
        // F21 R17 lane S（2026-10-11，变更档 20261011_模块8_R17发送入口基线异步化.md）：
        // 基线捕获已异步化（wiring handler fire-and-forget）——本 await 仅保证「hook 已
        // 执行、捕获已即时启动」，不再等待全量捕获完成（旧版此处同步阻塞 ~3.6~5.2s =
        // 首发送延迟 92.7%，D3 实证 test_reports/f21/r17/d3/REPORT.md）；更新后语义 =
        //「捕获即时启动、发送不等待」（原文保真：上述「先落清单再发首指令」句为旧语义）。
        const beforeHookT0 = perfTrace ? Date.now() : 0
        await runBeforeFirstPrompt({ sessionId: session.id, root: workdir })
        const beforeHookMs = perfTrace ? Date.now() - beforeHookT0 : 0

        // 步骤 3：下发 prompt（订阅已就绪且事件通路已建连，核事件可被实时消费）
        sendT0 = perfTrace ? Date.now() : 0
        await this.sendKernelPrompt(
          kernelSessionId,
          prompt,
          abortController.signal,
          workdir,
          targetAgent,
          modelRef,
          reasoningVariant
        )
        if (perfTrace) {
          // Phase-2 D：全链分段（logger.info 便于采集；关时零扰动）
          logger.info('Eureka invoke perf trace', {
            cherrySessionId: session.id,
            kernelSessionId: kernelSessionId || undefined,
            ensureReadyMs,
            ensureModelMs,
            providerFetchMs: perfSink?.providerFetchMs ?? 0,
            configReadMs: perfSink?.configReadMs ?? 0,
            sessionCreateMs,
            waitConnectMs,
            beforeHookMs,
            sendPromptMs: Date.now() - sendT0
          })
        }
        logger.info('Eureka prompt submitted', { cherrySessionId: session.id, kernelSessionId })

        // 步骤 4 + 5：等待回合终态（isTurnComplete 判定），事件由全局流回调处理
        await turn.promise
      } finally {
        // 注销本会话频道订阅（不再持有独立 SSE 连接；全局流常驻由 GlobalEventStream 自管）
        turn.unsubscribe()
      }

      logger.info('Eureka stream finished', { cherrySessionId: session.id, kernelSessionId })
      finishOnce({ type: 'complete' })
    } catch (error) {
      const isAborted = abortController.signal.aborted || (error instanceof DOMException && error.name === 'AbortError')

      if (isAborted) {
        // 用户取消：先通知核中断，再 emit cancelled（与 opencode 核语义对齐）
        logger.info('Eureka invocation aborted by client', { cherrySessionId: session.id, kernelSessionId })
        const requestedAt = new Date().toISOString()
        const frameId = `trm_${randomUUID()}`
        const idempotencyKey = `global-stop:${session.id}:${requestedAt}`
        // R17-FIX F1（2026-11-22）：busy 快照必须在 interrupt **之前**采集。interrupt 触发核级联后，
        // 已停止的会话不再出现在 busy 中；晚采（原先的惰性采集）会让 finalize 判「全静默」
        // → R-ALL-SILENT-NOOP → 缺 root record（B 类 root DOM 不 flip 的上游）。
        // 与 IPC abort 路径对齐（sessionStreamIpc.ts abort 前采集）；采集失败降级 null（不伪造）。
        let preBusy: Set<string> | null = null
        try {
          preBusy = new Set(await getKernelBusySessionIdsCoalesced())
        } catch {
          preBusy = null
        }
        let abortK: KTarget | undefined
        if (kernelSessionId) {
          abortK = await this.interruptKernelSession(kernelSessionId).catch((interruptError) => {
            logger.warn('Failed to interrupt kernel session', {
              kernelSessionId,
              error: interruptError instanceof Error ? interruptError.message : String(interruptError)
            })
            return undefined
          })
        }
        // f39 W2（spec §5.2.1）：全局停止 = root human 统一记录 + 后代 cascade；
        // 取消 UI 不等待（fire-and-forget），record/帧在 K_target 回填后发射。
        // F20 的「无 record + R-F20-1」只适用于空闲级联路径，本路径有 root record。
        void finalizeHumanGlobalStop({
          sessionId: session.id,
          kernelSessionId: kernelSessionId ?? null,
          preBusyKernelIds: preBusy,
          abortK,
          requestedAt,
          frameId,
          idempotencyKey
        }).catch((cascadeError) => {
          logger.warn('f39 W2 global stop finalize failed (cancel UI unaffected)', {
            cherrySessionId: session.id,
            error: cascadeError instanceof Error ? cascadeError.message : String(cascadeError)
          })
        })
        finishOnce({ type: 'cancelled', error: new Error('Request aborted by client') })
        return
      }

      // B（2026-12-04）：超时前先查核会话终态，避免把 model_credential_missing /
      // provider 失败伪装成「Eureka kernel request timeout」。拿不到终态时保持原错误。
      const timeoutLike =
        error instanceof Error &&
        (error.name === 'TimeoutError' || /kernel request timeout/i.test(error.message))
      if (timeoutLike && kernelSessionId) {
        const mapped = await this.lookupKernelTerminalFailure(kernelSessionId)
        if (mapped) throw new Error(mapped)
      }

      throw error
    }
  }

  /**
   * 超时兜底：只读查询 `/state`，从 `terminal.reason` / `terminal.error_code`
   * （含顶层 `terminal_reason` / `terminal_error_code` 回退）映射明确失败文案。
   * 查询失败 / 非 failed → `null`（调用方保留原错误）。
   */
  private async lookupKernelTerminalFailure(kernelSessionId: string): Promise<string | null> {
    try {
      const body = await this.requestJson(
        `/api/session/${encodeURIComponent(kernelSessionId)}/state`,
        { method: 'GET' },
        { timeoutMs: TURN_RECONCILE_TIMEOUT_MS }
      )
      const view = parseKernelSessionStateData((body?.data ?? body) as unknown)
      const errorCode = terminalErrorCodeOfState(view)
      // 2026-12-18（CONTRACT B4）：上下文溢出优先映射为用户可行动文案（含原码）。
      const overflowMessage = describeKernelContextOverflowFailure(errorCode, errorDetailsOfState(view))
      if (overflowMessage) return overflowMessage
      const mapped = mapKernelTerminalFailure(errorCode)
      if (mapped) return mapped
      if (terminalReasonOfState(view).trim().toLowerCase() === 'failed') {
        // R2 wave-1：不再把任意 failed 谎称为「检查 API Key」；有码走 map，缺码明确契约违例。
        return describeKernelTerminalFailure(errorCode)
      }
      return null
    } catch {
      return null
    }
  }

  // ---- HTTP 内部辅助 ----------------------------------------------------------------

  /**
   * 执行核 HTTP JSON 请求（fetch 经桥接；本机调用不依赖代理配置）。
   * 204 / 空 body 返回 undefined；非 2xx 抛 Error。
   * S4.5 T8：实现委托模块级 eurekaBridgeRequest（U6 决策回传路由等模块级导出
   * 函数无实例上下文，需共享同一桥接请求实现）。
   */
  private async requestJson(
    path: string,
    init: RequestInit,
    options: { abortSignal?: AbortSignal; timeoutMs?: number; baseUrl?: string } = {}
  ): Promise<Record<string, unknown> | undefined> {
    return eurekaBridgeRequest(path, init, options)
  }

  /**
   * Phase-2 (b)（2026-12-01）：单飞惰性 provider resolver——本 invoke 内
   * `getAvailableProviders` 至多调用一次，`ensureSessionModel`/`syncKernelProvider` 共用。
   * 失败清空缓存（保留瞬态失败的下次重试语义），并用旁路 `.catch` 吞掉拒绝避免
   * unhandled rejection（拒绝仍原样抛给 await 方）。sink 用于 providerFetchMs 计时。
   */
  private makeProviderResolver(sink?: InvokePerfSink): () => ReturnType<typeof getAvailableProviders> {
    let cached: ReturnType<typeof getAvailableProviders> | undefined
    return () => {
      if (!cached) {
        const t0 = sink ? Date.now() : 0
        cached = getAvailableProviders()
        if (sink) sink.providerFetchMs += Date.now() - t0
        // 生产实现返回 Promise；单测同步替身（返回数组）无 .catch —— 仅在真 Promise 上挂拒绝清理。
        if (cached && typeof (cached as Promise<unknown>).catch === 'function') {
          cached.catch(() => {
            cached = undefined
          })
        }
      }
      return cached
    }
  }

  /**
   * Phase-2 (d)（2026-12-01）：温轮非阻塞——已连接即跳过 await（省 microtask）；
   * 冷轮（未连接）仍 `await waitUntilConnected(SSE_CONNECT_TIMEOUT_MS)`，超时/失败原样
   * 抛错走失败关闭。**冷轮 SSE 先连红线不破**：只有 isConnected=true（已真实建连）才跳过。
   */
  private async ensureStreamReady(): Promise<void> {
    if (globalEventStream.isConnected) return
    await globalEventStream.waitUntilConnected(SSE_CONNECT_TIMEOUT_MS)
    // R6：首次建连后一次性比对契约版本（不阻断；不一致仅在主进程 warn）。
    void checkActivationHandshakeOnce()
  }

  /**
   * D3-A（2026-10-20）：会话空 model 自愈。
   *
   * 背景：main bootstrap 可能早于渲染层 seed/rehydrate 完成 → eureka agent 行以
   * `model=''` 创建，且没有后续重试；此后每回合 syncKernelProvider 只能静默回退核默认。
   * 本方法在每回合前置做一次幂等自愈：仅当 session.model 为空时，从「已启用且带 key」
   * 的 provider 中取首个可用模型，patch 当前会话绑定（不改 agent 行/产品配置/核）。
   *
   * 安全边界：eureka 类型 model 校验在 BaseService 中跳过；无可用 provider 或写库
   * 失败 → 原样返回（fail-open，保留既有回退路径）。日志只含 providerId/modelId。
   */
  private async ensureSessionModel(
    session: GetAgentSessionResponse,
    getProviders: () => ReturnType<typeof getAvailableProviders> = getAvailableProviders,
    degraded = false
  ): Promise<GetAgentSessionResponse> {
    // f47：降级态强制绑定本地模型 `eureka-local:<model>`（消费者可见降级信号；不抢占用户选择仅在非降级生效）。
    if (degraded) return this.bindDegradedSessionModel(session, getProviders)

    const current = session.model
    if (typeof current === 'string' && current.includes(':')) {
      // f47 恢复自愈：标准 provider 恢复后，若仍绑定旧的 eureka-local → 重绑首个标准模型。
      if (isDegradedModelRef(current)) return this.healRecoveredSessionModel(session, getProviders)
      return session
    }
    try {
      const providers = await getProviders()
      for (const provider of providers ?? []) {
        if (!provider?.id || !provider?.apiKey) continue
        const candidate = (provider.models ?? []).find((model) => !!model?.id)
        if (!candidate) continue
        const model = `${candidate.provider || provider.id}:${candidate.id}`
        await sessionService.updateSession(session.agent_id, session.id, { model })
        session.model = model
        logger.info('Eureka session model self-healed from available providers', {
          sessionId: session.id,
          providerId: candidate.provider || provider.id,
          modelId: candidate.id
        })
        return session
      }
      logger.warn('Eureka session has no bound model and no usable provider for self-heal', {
        sessionId: session.id
      })
      return session
    } catch (error) {
      logger.warn('Eureka session model self-heal failed (fail-open)', {
        sessionId: session.id,
        error: error instanceof Error ? error.message : String(error)
      })
      return session
    }
  }

  /**
   * f47 降级态：把会话模型强制绑定到本地 `eureka-local:<model>`。
   * 失败 fail-open（保留当前模型；调用方仍以 local-chat agent 走核）。
   */
  private async bindDegradedSessionModel(
    session: GetAgentSessionResponse,
    getProviders: () => ReturnType<typeof getAvailableProviders>
  ): Promise<GetAgentSessionResponse> {
    try {
      const providers = await getProviders()
      const localModel = pickLocalDefaultModelRef(providers)
      if (!localModel) {
        logger.warn('Eureka degraded mode: local provider missing; keeping current model', {
          sessionId: session.id
        })
        return session
      }
      if (session.model !== localModel) {
        await sessionService.updateSession(session.agent_id, session.id, { model: localModel })
        session.model = localModel
        logger.info('Eureka degraded mode: session model bound to local provider', {
          sessionId: session.id,
          model: localModel
        })
      }
      return session
    } catch (error) {
      logger.warn('Eureka degraded mode: failed to bind local model (fail-open)', {
        sessionId: session.id,
        error: error instanceof Error ? error.message : String(error)
      })
      return session
    }
  }

  /**
   * f47 恢复自愈：标准 provider 恢复后，把残留的 `eureka-local` 绑定重绑到首个标准模型。
   * 无标准 provider 时保持原样（fail-open）。
   */
  private async healRecoveredSessionModel(
    session: GetAgentSessionResponse,
    getProviders: () => ReturnType<typeof getAvailableProviders>
  ): Promise<GetAgentSessionResponse> {
    try {
      const providers = await getProviders()
      for (const provider of providers ?? []) {
        if (!provider?.id || provider.id === EUREKA_LOCAL_PROVIDER_ID) continue
        if (!provider?.apiKey) continue
        const candidate = (provider.models ?? []).find((model) => !!model?.id)
        if (!candidate) continue
        const model = `${candidate.provider || provider.id}:${candidate.id}`
        await sessionService.updateSession(session.agent_id, session.id, { model })
        session.model = model
        logger.info('Eureka session model recovered from local degraded binding', {
          sessionId: session.id,
          providerId: candidate.provider || provider.id,
          modelId: candidate.id
        })
        return session
      }
      return session
    } catch (error) {
      logger.warn('Eureka session model recovery failed (fail-open)', {
        sessionId: session.id,
        error: error instanceof Error ? error.message : String(error)
      })
      return session
    }
  }

  /**
   * 将 Cherry 侧绑定的模型对应的 provider 同步到 opencode 核的全局 config。
   *
   * opencode serve 的 provider 只能通过全局 config（~/.config/opencode/opencode.json）
   * 注入，且无运行时注册 API。因此每次 invoke 前做幂等同步：若核内已存在同名
   * provider 且 apiKey 一致则跳过写盘；否则合并写入（保留用户原有配置）。
   *
   * @returns 核内 model ref（providerID + modelId）；模型未绑定或 provider 缺失时返回 null
   */
  private async syncKernelProvider(
    session: GetAgentSessionResponse,
    getProviders: () => ReturnType<typeof getAvailableProviders> = getAvailableProviders,
    sink?: InvokePerfSink
  ): Promise<{ providerID: string; modelId: string } | null> {
    const model = session.model
    if (!model || typeof model !== 'string' || !model.includes(':')) {
      logger.warn('Eureka session has no bound model; kernel will fall back to its default', {
        sessionId: session.id,
        model
      })
      return null
    }

    const [providerId, modelId] = model.split(':')
    if (!providerId || !modelId) {
      logger.warn('Invalid Eureka model binding, expected providerId:modelId', { model })
      return null
    }

    const providers = await getProviders()
    const provider = providers.find((p) => p.id === providerId)
    if (!provider) {
      logger.warn('Eureka model provider not found among enabled Cherry providers', { providerId })
      return null
    }

    const { key: providerKey, config: providerConfig } = buildKernelProviderConfig(provider)
    // prokaryon 会话 model.providerID 用原生 provider.id；legacy opencode 路径同样用原生 providerKey
    // （`provider.id`，opencode.json 写入与幂等判断一致）。
    const isProkaryon = (process.env.EUREKA_KERNEL_BACKEND || '').trim() === 'prokaryon'
    const kernelProviderId = isProkaryon ? provider.id : providerKey
    const providerApiKey = typeof provider.apiKey === 'string' ? provider.apiKey.trim() : provider.apiKey
    // 确保选中的模型至少有一个核内可解析的条目
    const models = providerConfig['models'] as Record<string, { name: string }>
    if (!models[modelId]) {
      models[modelId] = { name: modelId }
    }

    // 缺陷 B（2026-12-04，变更档 20261204_模块0_本地provider核契约覆盖修复.md）：
    // prokaryon 核只从静态 provider_contract.json 解析 provider，不读旧核 opencode.json。
    // 在此把当前绑定 provider 合并进核契约（原生 provider.id 条目）；失败/跳过仅 WARN，不阻断
    // invoke，不改既有 opencode 同步语义。放在 providerKey/modelId 已确定之后、opencode.json
    // 读写早退分支之前，确保所有 return 前都执行。
    if (isProkaryon) {
      const contractSync = syncProkaryonProviderContract(provider, modelId)
      if (!contractSync.ok) {
        logger.warn('Eureka prokaryon provider contract sync skipped/failed', {
          providerId: provider.id,
          modelId,
          skippedReason: contractSync.skippedReason,
          error: contractSync.error
        })
      }
      // H1（2026-12-04）：把密钥写入核 key 覆盖文件（原子写 + 幂等）。核按文件
      // mtime 热读并重建 runner ? 改 key / 新 provider 后下一次发消息即生效，
      // 无需重启核 / app。**绝不记录 key 值**。
      const keysSync = syncProkaryonProviderKeys(provider, modelId)
      if (!keysSync.ok) {
        logger.warn('Eureka prokaryon provider keys sync skipped/failed', {
          providerId: provider.id,
          modelId,
          skippedReason: keysSync.skippedReason,
          error: keysSync.error
        })
      }
    }

    const configDir = path.join(os.homedir(), '.config', 'opencode')
    const configPath = path.join(configDir, 'opencode.json')
    let config: Record<string, any> = {}
    try {
      // Phase-2 (c)：mtime+size 缓存——未变复用上次解析对象（浅拷贝防污染），变了才读+parse。
      const tRead0 = sink ? Date.now() : 0
      const st = fs.statSync(configPath) // 文件缺失 → throw（等价旧 existsSync=false 分支）
      const cached = kernelOpencodeConfigCache
      if (cached && cached.path === configPath && cached.mtimeMs === st.mtimeMs && cached.size === st.size) {
        config = { ...cached.config }
      } else {
        config = JSON.parse(fs.readFileSync(configPath, 'utf8'))
        kernelOpencodeConfigCache = { path: configPath, mtimeMs: st.mtimeMs, size: st.size, config }
      }
      if (sink) sink.configReadMs += Date.now() - tRead0
    } catch (error) {
      kernelOpencodeConfigCache = null // 缺失/解析失败 → 丢弃缓存，下次重读
      logger.warn('Failed to parse existing opencode.json; starting fresh', {
        configPath,
        error: error instanceof Error ? error.message : String(error)
      })
      config = {}
    }

    // 幂等：核内已同步过同 key 同 apiKey 且 models 含目标 modelId 时才跳过写盘。
    // 仅比对 apiKey 会漏掉「核配置里 models 缺失目标模型」的情况（2026-08-14 卡死根因：
    // 核重启加载了过期的 config.json/opencode.jsonc 快照，catalog 缺模型 → ModelUnavailableError，
    // 而 Cherry 侧误判已同步 → 零事件静默卡死）。模型条目缺失时必须重新写盘。
    const existing = (config.provider ?? {})[providerKey]
    const existingModels = (existing?.models ?? {}) as Record<string, unknown>
    if (
      existing?.options?.apiKey === providerApiKey &&
      Object.prototype.hasOwnProperty.call(existingModels, modelId)
    ) {
      logger.info('Eureka kernel provider already synced', { providerKey })
      return { providerID: kernelProviderId, modelId }
    }
    if (existing?.options?.apiKey === providerApiKey) {
      logger.warn('Eureka kernel provider apiKey unchanged but model missing in kernel config; rewriting', {
        providerKey,
        modelId
      })
    }

    config.provider = {
      ...(config.provider ?? {}),
      [providerKey]: { ...providerConfig, models }
    }
    try {
      fs.mkdirSync(configDir, { recursive: true })
      fs.writeFileSync(configPath, JSON.stringify(config, null, 2), 'utf8')
      kernelOpencodeConfigCache = null // 写盘成功 → 磁盘已变，强制下次重读
      logger.info('Eureka kernel provider synced (restart opencode serve to load)', { providerKey, configPath })
    } catch (error) {
      kernelOpencodeConfigCache = null // 写盘失败 → 内存与磁盘可能分叉，强制重读
      logger.error('Failed to write opencode config', {
        configPath,
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }

    return { providerID: kernelProviderId, modelId }
  }

  /**
   * 创建核会话。POST /api/session（payload 见二次刺探附录 A.1）。
   * 传 lastAgentSessionId 表示复用已有会话（冲突 409 时退化为新建）。
   * workdir 由调用方传入（会话 accessible_paths[0]，为空回退 EUREKA_PROJECT_ROOT）；
   * 有值时映射为内核 location.directory（新建与复用分支均无条件带 location），
   * 使核会话 cwd 与治理域落点一致。
   */
  private async createKernelSession(
    lastAgentSessionId: string | undefined,
    abortSignal: AbortSignal,
    modelRef?: { providerID: string; modelId: string } | null,
    workdir?: string | null,
    agent: string = 'eureka'
  ): Promise<string> {
    const targetAgent = agent && agent.trim() ? agent.trim() : 'eureka'
    // f45 B7e：已有核会话时**就地重绑** agent（必要时含 model）——避免「同 id + 不同
    // agent」触发核 create_session 409 后退化为全新会话（丢上下文）。重绑失败（会话已
    // 不存在 / 不可用）才退化新建；busy 409 由 prompt 路径的 V3 语义兜底。
    if (lastAgentSessionId) {
      try {
        const bindPayload: Record<string, unknown> = { agent: targetAgent }
        if (modelRef) {
          bindPayload['model'] = { provider: modelRef.providerID, model_id: modelRef.modelId }
        }
        await this.requestJson(
          `/api/session/${lastAgentSessionId}/agent`,
          { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(bindPayload) },
          { abortSignal }
        )
        return lastAgentSessionId
      } catch (error) {
        logger.warn('Failed to rebind/reuse kernel session; creating a fresh one', {
          lastAgentSessionId,
          agent: targetAgent,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    const payload: Record<string, unknown> = { agent: targetAgent }
    // 绑定模型：让 opencode 核使用 Cherry 侧选择的 provider/model，而非默认 fallback
    if (modelRef) {
      payload['model'] = { id: modelRef.modelId, providerID: modelRef.providerID }
    }
    // 架构修复（2026-08-11）：location.directory **无条件**传工程根，不再放在
    // else 分支。此前 if(lastAgentSessionId)/else if(workdir) 结构导致：Cherry
    // 持久化了上次内核 session id 后，复用分支只带 id 不带 location → 内核新建
    // 会话回落进程 cwd（cherry-studio-v1.9），文件/锚点再次错位。
    if (workdir) {
      payload['location'] = { directory: workdir.replace(/\\/g, '/') }
    }

    const body = await this.requestJson(
      '/api/session',
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) },
      { abortSignal }
    )
    const data = (body?.data ?? body) as Record<string, unknown> | undefined
    const id = asString(data?.id)
    if (id) return id
    throw new Error('Kernel session create response missing session id')
  }

  /** 向会话下发 prompt。POST /api/session/:sessionID/prompt（payload 见附录 A.2）。
   *  workdir 可选：非空时映射为 payload.location.directory（与 createKernelSession 同源），
   *  使 prompt 落点与核会话 cwd 一致；为空/缺省不带 location（保持原有行为）。
   *  modelRef 可选：新回合携带当前绑定的核内 model（`{id, providerID}`），让复用核会话
   *  跟随人类新输入的 provider/model——此前模型只靠 `/agent` bind 传播，bind 跳过/失败
   *  而会话被复用时核会锁死在首次绑定的模型。回合内不变（核 busy+变更 → 409 冻结语义
   *  保留，不吞不绕）；`null`/缺省不带 model（旧行为不变）。 */
  private async sendKernelPrompt(
    kernelSessionId: string,
    prompt: string,
    abortSignal: AbortSignal,
    workdir?: string | null,
    agent: string = 'eureka',
    modelRef?: { providerID: string; modelId: string } | null,
    variant?: string
  ): Promise<void> {
    if (!kernelSessionId) throw new Error('kernelSessionId cannot be empty')
    if (!prompt) throw new Error('prompt cannot be empty')

    const targetAgent = agent && agent.trim() ? agent.trim() : 'eureka'
    // f45 B7e：prompt 携带本回合所选 agent（核 prompt 路径按此更新会话绑定并用于本轮；
    // 未选缺省 = eureka，旧行为不变）。
    const payload: Record<string, unknown> = { prompt: { text: prompt }, agent: targetAgent }
    // 回合模型跟随（2026-12-09）：新回合把当前 modelRef 带给核，让 prompt 也能纠正会话绑定
    // （不单依赖 claim 侧 `/agent` bind）。核 `_project_model_body` 已接受 `{id, providerID}`
    // 形并投影为 `{provider, model_id}`；与 createKernelSession 新建分支同形。
    if (modelRef) payload['model'] = { id: modelRef.modelId, providerID: modelRef.providerID }
    // 思考档位（2026-12-10，W3b）：会话级 variant 随 prompt body 顶层下发（核 prompt 路径
    // 按此更新会话绑定并用于本轮）；空 / auto 不下发 = 沿用会话绑定 / provider 默认。
    if (variant) payload['variant'] = variant
    if (workdir) payload['location'] = { directory: workdir.replace(/\\/g, '/') }

    await this.requestJson(
      `/api/session/${kernelSessionId}/prompt`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) },
      { abortSignal }
    )
  }

  /** 中断核会话执行。POST /api/session/:sessionID/interrupt（无 payload，经桥接）。
   *  S3a Task 7（2026-08-14）：U0 契约 1.1.0 后 interrupt 入桥接（见
   *  .trae/documents/20260813_S3a_U0契约扩展.md），不再直连核。
   *  f39 W2：保留响应体（K_target = affectedSessionIds），不再 `-> void`；旧调用点忽略返回值即可。 */
  private async interruptKernelSession(kernelSessionId: string): Promise<InterruptKernelResult> {
    if (!kernelSessionId) return { accepted: false, affectedSessionIds: [] }
    const body = await this.requestJson(
      `/api/session/${kernelSessionId}/interrupt`,
      { method: 'POST' },
      { timeoutMs: INTERRUPT_TIMEOUT_MS }
    )
    return normalizeKernelInterruptResponse(body)
  }

  // ---- 全局事件流订阅与回合终态 -----------------------------------------------------

  /**
   * 订阅主进程全局事件流的本会话频道，返回回合终态 Promise 与注销函数。
   *
   * 2026-08-25 方案C 传输层：主会话不再 per-invoke openSseStream，改为订阅
   * GlobalEventStream 的单条常驻 SSE（连接 O(1)）。事件处理（subagent-start 登记 /
   * processKernelEvent 映射）与终态判定（isTurnComplete）在同一回调内完成。
   *
   * 完成判定：收到本会话回合终态（step.ended finish≠'tool-calls' / step.failed /
   * session.status idle，详见 isTurnComplete）→ resolve；abort（用户取消）→ reject
   * AbortError，由调用方走 cancelled 路径。
   */
  private subscribeTurn(
    kernelSessionId: string,
    abortController: AbortController,
    emitChunk: (chunk: TextStreamPart<any>) => void,
    session: GetAgentSessionResponse,
    /** 2026-12-10 C：订阅前已解析的终态基线（复用分支由 runInvocation 从 canonical 取）。 */
    prefetchedBaseline?: TurnTerminalBaseline
  ): { promise: Promise<void>; unsubscribe: () => void } {
    let settled = false
    let resolveTurn!: () => void
    let rejectTurn!: (error: Error) => void

    const promise = new Promise<void>((resolve, reject) => {
      resolveTurn = resolve
      rejectTurn = reject
    })

    // ---- T-01 终态看门狗（2026-08-27 时序故障注入测试族）--------------------------
    // 缺陷：turn.promise 此前无超时无对账——终态事件丢失（桥接中途死 / SSE 断连跨过
    // 终态 / 零事件）则永久悬挂，级联堵死上游 per-chat 队列。
    // 修复（D3 / W4-02，2026-11-26）：无事件窗口（TURN_WATCHDOG_IDLE_MS）到期 → 主动对账，
    // 证据源 = 核 canonical `/state` 终态视图（GET /api/session/:sid/state，经
    // `parseKernelSessionStateData` 契约校验），**不再重放整段 `/api/session/:sid/message`**：
    //   - 核侧确认回合已结束 → 正常收口（resolve）；
    //   - 核侧仍 busy → 重臂看门狗（有上限，防退化悬挂）；
    //   - 桥接不可达 → 3 次指数退避重试后失败关闭（error 终态 + 语义化错误）；
    //   - 核侧无任何回合活动记录（stalled）→ 失败关闭。
    const turnStartedAt = Date.now()
    // 2026-12-10 陈旧父终态守卫：同一核会话复用发起新回合时，核可能重放上一回合的
    // `session.terminal`（携带旧 seq，reason=failed/interrupted）。turn listener 若无基线守卫
    // 会被陈旧终态立即 settleReject，把真实新回合误判为中断（事故：11:02:48 interrupted 的
    // 会话在 11:07:31 复用后 ~40ms 被旧终态 rejected，而核内新回合仍继续并派发子代理→孤儿，
    // 最终被用户停止级联取消）。基线 = 本回合订阅时已生效的最后终态 seq（与 busy-mirror 同源，
    // `applyKernelBusyMirrorEvent` 常驻 tap 维护，判据见同文件「陈旧 terminal 不误清新 run」）。
    // seq <= 基线 = 上一回合终态，不得结算本回合。
    // 2026-12-10 C：优先用订阅前已解析的基线（复用分支 canonical / map 快路）；未提供时回退 busy-mirror。
    const turnBaselineTerminalSeq =
      prefetchedBaseline?.resolved === true
        ? (prefetchedBaseline.seq ?? undefined)
        : kernelBusyMirrorLastTerminalSeq.get(kernelSessionId)
    let watchdogTimer: ReturnType<typeof setTimeout> | null = null
    let unreachableRetries = 0
    let busyWindows = 0
    // wave-5（2026-12-10）：父等待（树级活动）起点毫秒；null = 当前不在父等待。
    // 与 busyWindows 独立——父等待不递增 busyWindows，但以其为外层硬上限计时。
    let treeWaitStartedAt: number | null = null
    // P3（2026-12-12）：不可观测/慢的「继续等」计时起点（null = 当前可观测）。
    // 用于 TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS 兜底上限（到点只升级更高强度，不杀）。
    let unknownStartedAt: number | null = null
    let lastEscalateAt = 0
    let unknownEscalations = 0
    // 2026-12-08 最终回复漏吐修复（D）：终态 settle 宽限定时器（见 TURN_SETTLE_GRACE_MS）。
    // 仅在 step.ended(finish=stop) 成功分支惰性创建；settle/abort/注销时清理。
    let settleGraceTimer: ReturnType<typeof setTimeout> | null = null
    // 2026-12-15（GAP-04）：新事件 / question replied / 状态变化到达时，清零 busy/unknown 计数。
    const resetWatchdogCountersOnProgress = (): void => {
      if (settled) return
      busyWindows = 0
      unknownStartedAt = null
      unreachableRetries = 0
    }
    const unregisterQuestionResolved = registerKernelQuestionResolvedListener(
      kernelSessionId,
      resetWatchdogCountersOnProgress
    )
    const cleanupWatchdogSession = (): void => {
      unregisterQuestionResolved()
      kernelQuestionRelay.clearSession(kernelSessionId)
    }

    const clearWatchdog = (): void => {
      if (watchdogTimer) {
        clearTimeout(watchdogTimer)
        watchdogTimer = null
      }
    }

    const clearSettleGrace = (): void => {
      if (settleGraceTimer) {
        clearTimeout(settleGraceTimer)
        settleGraceTimer = null
      }
    }

    const settleResolve = (): void => {
      if (settled) return
      settled = true
      clearSettleGrace()
      clearWatchdog()
      cleanupWatchdogSession()
      resolveTurn()
    }

    const settleReject = (error: Error): void => {
      if (settled) return
      settled = true
      clearSettleGrace()
      clearWatchdog()
      cleanupWatchdogSession()
      rejectTurn(error)
    }

    /**
     * wave-5（2026-12-10，变更档 20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md）：
     * 看门狗失败关闭前 **best-effort abort 核**（只 abort 不 delete、幂等、吞错记日志），
     * 防「客户端判死而核继续跑/再 spawn」脑裂。日志带 `abortedKernel=true/false`。
     * 仅 watchdog 失败关闭路径使用；事件驱动的真实终态 reject 不在此列（核已收敛）。
     */
    const failCloseWithAbort = async (reason: string, error: Error): Promise<void> => {
      if (settled) return
      let abortedKernel = false
      let abortFailure: string | null = null
      try {
        const result = await this.interruptKernelSession(kernelSessionId)
        abortedKernel = result.accepted === true
      } catch (abortError) {
        abortFailure = abortError instanceof Error ? abortError.message : String(abortError)
      }
      if (settled) return
      logger.warn('Eureka turn watchdog fail-close: abort kernel attempted', {
        kernelSessionId,
        reason,
        abortedKernel,
        abortFailure,
        busyWindows,
        treeWaitMs: treeWaitStartedAt !== null ? Date.now() - treeWaitStartedAt : null
      })
      settleReject(error)
    }

    const armWatchdog = (delayMs: number = TURN_WATCHDOG_IDLE_MS): void => {
      if (settled) return
      clearWatchdog()
      watchdogTimer = setTimeout(() => {
        void runWatchdog()
      }, delayMs)
    }

    /**
     * P3（2026-12-12，变更档 20261212_模块0_看护守护slow非dead.md）：
     * 升级人类信号（root_pacing toast）——经既有 U6 chunk 通道推给渲染层
     * （`U6SignalPresenter` 按 notification 呈现 `window.toast`；soundscape 消费
     * `payload.kind==='root_pacing'`）。不改渲染层、不新增 IPC。
     */
    const emitUnknownEscalation = (
      reason: string,
      waitedMs: number,
      capHit: boolean,
      extra: Record<string, unknown> = {}
    ): void => {
      unknownEscalations += 1
      const waitedS = Math.round(waitedMs / 1000)
      // 2026-12-15（GAP-08）：pending question 时不得写“内核不可观测”；非等待语境中性化。
      const pendingHuman = extra.pendingHuman === true
      const interruptedState = extra.interruptedState
      const fencingOnly = extra.fencingOnly === true
      const content = pendingHuman
        ? `Eureka 正在等待人类回答（已等待 ${waitedS}s，未卡死/未终止）。`
        : interruptedState === 'resumable'
          ? `Eureka 回合处于可续中断（resumable=true），正在等待自动续跑新 run（已等待 ${waitedS}s，未判失败/未终止）。`
          : fencingOnly
            ? `Eureka 回合租约回收/围栏（fencing，非死亡证据；已等待 ${waitedS}s），按可续中断处理，等待自动续跑；未终止。`
            : interruptedState === 'unknown'
              ? `Eureka 回合中断的可续性不可判定（resumable=null；legacy 未回填，未臆测；已等待 ${waitedS}s），继续观察，未终止。`
              : capHit
                ? `Eureka 内核仍在运行但暂无新事件（已等待 ${waitedS}s）。会话未终止，继续等待；长时间无恢复请人工检查内核。`
                : `Eureka 内核仍在运行但暂无新事件（已等待 ${waitedS}s），未终止，正在继续等待。`
      try {
        const signal: U6Signal = {
          signal_id: `watchdog-unknown-${kernelSessionId}-${unknownEscalations}`,
          signal_type: 'notification',
          level: capHit ? 'L3' : 'L2',
          session_id: session.id,
          parent_session_id: null,
          payload: { kind: 'root_pacing', content, reason, waitedMs, capHit, ...extra },
          created_at: new Date().toISOString()
        }
        emitChunk({ type: U6_SIGNAL_PART_TYPE, signal } as unknown as TextStreamPart<any>)
      } catch (error) {
        logger.warn('Eureka turn watchdog escalation emit failed (non-fatal)', {
          kernelSessionId,
          reason,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      const escalationLog = pendingHuman
        ? 'Eureka turn watchdog: awaiting human answer (pending question), waiting (NOT fail-close kill)'
        : interruptedState === 'resumable'
          ? 'Eureka turn watchdog: interrupted(resumable=true) -> wait for auto-resume (NOT fail-close kill)'
          : fencingOnly
            ? 'Eureka turn watchdog: lease fencing (fencing only, NOT death) -> wait for auto-resume (NOT fail-close kill)'
            : interruptedState === 'unknown'
              ? 'Eureka turn watchdog: interrupted(resumable=null) -> unknown/wait (NOT fail-close kill)'
              : 'Eureka turn watchdog: kernel slow/unobservable -> unknown (waiting, NOT fail-close kill)'
      logger.warn(escalationLog, {
        kernelSessionId,
        reason,
        waitedMs,
        capHit,
        busyWindows,
        unreachableRetries,
        unknownEscalations,
        ...extra
      })
    }

    /**
     * P3：不可观测/慢 → 升级 + 继续等（受 TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS 兜底上限；
     * 兜底上限到点只升级 L3，**不杀**）。升级按 cooldown 节流。
     */
    const waitThroughUnknown = (
      reason: string,
      retryDelayMs: number,
      extra: Record<string, unknown> = {}
    ): void => {
      if (unknownStartedAt === null) unknownStartedAt = Date.now()
      const waitedMs = Date.now() - unknownStartedAt
      const capHit = waitedMs >= TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS
      const now = Date.now()
      const due = capHit || now - lastEscalateAt >= TURN_WATCHDOG_ESCALATE_MIN_INTERVAL_MS
      if (due) {
        emitUnknownEscalation(reason, waitedMs, capHit, extra)
        lastEscalateAt = now
        // 兜底上限到点再升级（非静默杀）→ 重置计窗，下一兜底窗口再升级一次。
        if (capHit) unknownStartedAt = now
      }
      armWatchdog(Math.max(50, retryDelayMs))
    }

    /**
     * Phase0（2026-12-11，变更档 20261211_模块8_anyaforger-Phase0-cherry止血.md）：
     * 共享探树逻辑（busy / stalled / reclaimed 复用，避免复制漂移）。
     * 父回合因等待 task/子代理产生的零事件**不算无活动**（F34 §九 L106）。
     *
     * 返回：
     *   - 'waited'：有活跃后代，已按父等待续等（重臂看门狗、受 TREE_MAX_WAIT 兜底上限），调用方直接 return；
     *   - 'no-active'：无活跃后代（已复位 treeWaitStartedAt，调用方按各自语义决定 fail-close / 计数）；
     *   - 'settled'：探测期间已 settle（调用方直接 return）。
     *   P3（2026-12-12）：达 TREE_MAX_WAIT **不再 fail-close**——升级人类信号 + 续等（返回 'waited'）。
     */
    const probeTreeAndDecideWait = async (
      stateKind: 'busy' | 'stalled' | 'reclaimed'
    ): Promise<'waited' | 'no-active' | 'settled'> => {
      const tree = await probeKernelTreeActivity(kernelSessionId)
      if (settled) return 'settled'
      if (!tree.active) {
        treeWaitStartedAt = null
        return 'no-active'
      }
      if (treeWaitStartedAt === null) treeWaitStartedAt = Date.now()
      const treeWaitMs = Date.now() - treeWaitStartedAt
      if (treeWaitMs >= TURN_WATCHDOG_TREE_MAX_WAIT_MS) {
        // P3（2026-12-12）：兜底上限到点 → 升级人类信号（非静默杀活簇）+ 继续等；
        // 重置计窗，下一兜底窗口再升级一次。绝不 fail-close 杀仍在推进的集群。
        emitUnknownEscalation('tree-wait-max', treeWaitMs, true, {
          activeDescendants: tree.activeKernelSessionIds.length,
          descendantCount: tree.descendantCount,
          source: tree.source,
          stateKind
        })
        lastEscalateAt = Date.now()
        treeWaitStartedAt = Date.now()
        unknownStartedAt = Date.now()
        armWatchdog()
        return 'waited'
      }
      // 父等待：树级活动 = 可观测正证据 ⇒ 不计 unknown、不递增 busyWindows，续等。
      unknownStartedAt = null
      unreachableRetries = 0
      logger.info(
        'Eureka turn watchdog: parent turn waiting on active subagents (tree-active), not counting toward fail-close',
        {
          kernelSessionId,
          stateKind,
          activeDescendants: tree.activeKernelSessionIds.length,
          descendantCount: tree.descendantCount,
          source: tree.source,
          treeWaitMs
        }
      )
      armWatchdog()
      return 'waited'
    }

    const runWatchdog = async (): Promise<void> => {
      if (settled) return
      logger.warn('Eureka turn watchdog fired (no events in idle window)', {
        kernelSessionId,
        idleMs: TURN_WATCHDOG_IDLE_MS,
        busyWindows,
        unreachableRetries
      })
      // WP4：出参承载 failed 终态的语义化文案（保持字符串返回的既有回归契约不变）。
      const detail: ReconcileTurnDetail = {}
      const state = await this.reconcileTurnState(kernelSessionId, turnStartedAt, detail)
      if (settled) return
      if (state === 'completed') {
        logger.info('Eureka turn watchdog reconciled: kernel evidence shows turn completed', { kernelSessionId })
        settleResolve()
        return
      }
      if (state === 'failed') {
        // WP4（2026-12-09）：failed / interrupted 终态必须失败关闭，绝不当作 completed 成功。
        logger.warn('Eureka turn watchdog reconciled: kernel reports failed terminal', {
          kernelSessionId,
          failedMessage: detail.failedMessage
        })
        await failCloseWithAbort(
          'kernel-terminal-failed',
          new Error(
            detail.failedMessage ??
              'Eureka 回合以失败终态结束（failed），且无法从核侧取得具体错误码；按失败关闭'
          )
        )
        return
      }
      // C1（2026-12-15，canonical terminal_resumable 三态；2026-12-17 人类裁决「改 Cherry C1」）：
      //   interrupted(resumable=true)  -> 已中断·可续非运行态：reject（非成功结算），不 abort 核、
      //                                   不保持 pending / 不等待自动续跑（内核不自动续跑，需显式 resume）；
      //   interrupted(resumable=null)  -> 可续性不可判定，非运行态：同样 reject，不猜 true/false；
      //   interrupted(resumable=false) -> 永久不可续（用户显式 stop）⇒ reject（非成功结算），不 abort 核。
      if (state === 'interrupted-resumable' || state === 'interrupted-unknown') {
        const resumableLabel = state === 'interrupted-resumable' ? 'true' : 'null'
        logger.warn(
          `Eureka turn watchdog reconciled: interrupted(resumable=${resumableLabel}) -> non-running reject (NOT fail-close abort, NOT auto-resume wait)`,
          {
            kernelSessionId,
            state,
            terminalResumable: state === 'interrupted-resumable' ? true : null
          }
        )
        settleReject(
          new Error(
            state === 'interrupted-resumable'
              ? 'Eureka 回合已中断·可续（interrupted, resumable=true；非运行态，需显式 resume；内核不自动续跑，不按成功结算）'
              : 'Eureka 回合中断（interrupted, resumable=null；可续性不可判定，非运行态；不按成功结算）'
          )
        )
        return
      }
      if (state === 'interrupted-permanent') {
        logger.warn('Eureka turn watchdog reconciled: interrupted(resumable=false) permanent stop -> reject (no abort)', {
          kernelSessionId,
          terminalResumable: false
        })
        settleReject(
          new Error(detail.failedMessage ?? 'Eureka 回合被中断且不可续（interrupted, resumable=false/用户显式 stop），不按成功结算')
        )
        return
      }
      if (state === 'stalled' || state === 'reclaimed') {
        // Phase0 C1（2026-12-11）：先探树——父回合等待活跃子代理时按「父等待」续等
        // （与 busy 分支对齐，受同一 TREE_MAX_WAIT 硬顶、不递增 busyWindows）。
        //
        // #7 G-2-A（2026-12-12，变更档 20261212_模块17_波动非死亡_连接韧性架构.md §八#7/§十G-2）：
        //   **退役传输证据 fail-close abort**。`stalled`（核 idle 无终态 / HTTP 404，无租约回收
        //   证据）属**纯传输/不可观测证据**，不构成「独立死亡」⇒ **不 abort 核、不 kill 树**，
        //   改升级人类信号 + 继续等（保留 P3 `waitThroughUnknown` 语义）。
        //   abort 仅在**三重独立死亡证据齐备**时发生：
        //     ① `reclaimed`（租约确认回收 lease_expired）
        //     ② 核 idle（确认无本回合活动——reclaimed 只在 `state==='idle'` 产生）
        //     ③ 无活跃后代（probeTree 返回 no-active）
        //   即下方 reclaimed 分支；`stalled` 永不含①租约证据 ⇒ 三重不齐备 ⇒ 永不 abort。
        //   C2：失败文案按证据区分——不得把「看不见」渲染成「已失败 / 已结束」（unknown ≠ dead）。
        const decision = await probeTreeAndDecideWait(state === 'reclaimed' ? 'reclaimed' : 'stalled')
        if (decision !== 'no-active') return
        if (state === 'reclaimed' || detail.leaseReclaimed) {
          // C1（2026-12-15）：`lease_expired` 仅 fencing（M1 policy `fence`，非独立死亡证据）——
          // 核 v2 回收已改为 `interrupted(resumable=true)` + 自动续跑；**不再凭它走三条 abort**。
          // 按「租约回收/围栏（非死亡）→ 可续中断等待自动续跑」升级 + 继续等。
          logger.warn(
            'Eureka turn watchdog: lease fencing (lease_expired, fencing only / NOT death) -> wait for auto-resume (NOT fail-close abort)',
            {
              kernelSessionId,
              reclaimReason: detail.reclaimReason ?? 'lease_expired',
              busyWindows,
              unreachableRetries
            }
          )
          waitThroughUnknown('kernel-lease-fenced', TURN_WATCHDOG_IDLE_MS, {
            stateKind: 'reclaimed',
            fencingOnly: true,
            pendingHuman: kernelQuestionRelay.hasPendingForSession(kernelSessionId)
          })
          return
        }
        // stalled：无独立死亡证据 ⇒ 升级 + 继续等（不 abort 核、不 kill 树）。
        logger.warn(
          'Eureka turn watchdog: kernel idle w/o terminal but NO independent death evidence -> unknown/wait (NOT fail-close abort)',
          { kernelSessionId, busyWindows, unreachableRetries }
        )
        waitThroughUnknown('stalled', TURN_WATCHDOG_IDLE_MS, {
          stateKind: 'stalled',
          pendingHuman: kernelQuestionRelay.hasPendingForSession(kernelSessionId)
        })
        return
      }
      // 2026-12-15（GAP-04/08）：等待人类回答 ≠ busy 异常 / 内核不可观测 / 卡死。
      // 命中（/state suspend_kind=question 或 relay 未收尾 question）→ 不累计 busyWindows、
      // 不升级 slow/unobservable、不 kill；清零计数并保持「等待人类」相位续等。
      const awaitingHuman =
        state === 'awaiting-human' ||
        (state === 'busy' &&
          (detail.awaitingHuman === true || kernelQuestionRelay.hasPendingForSession(kernelSessionId)))
      if (awaitingHuman) {
        busyWindows = 0
        unknownStartedAt = null
        unreachableRetries = 0
        logger.info('Eureka turn watchdog: awaiting human answer (pending question), not counting toward busy/unknown', {
          kernelSessionId,
          state,
          busyWindows,
          unreachableRetries
        })
        armWatchdog()
        return
      }
      if (state === 'busy') {
        // wave-5（2026-12-10）：F34 §九 L106 父等待 = 树级活动豁免——父回合因等待
        // task/子代理产生的零事件**不算无活动**。判据是「无活动」，不是「总时长」。
        const decision = await probeTreeAndDecideWait('busy')
        if (decision !== 'no-active') return
        // 无活跃后代：按「busy 零事件」计入窗口。
        busyWindows += 1
        // WP4：重新确认核侧 busy ? 桥已可达，清除此前的不可达连胜计数。
        unreachableRetries = 0
        if (busyWindows >= TURN_WATCHDOG_MAX_BUSY_WINDOWS) {
          // P3（2026-12-12）：删 fail-close 杀活簇——到限改「升级人类 + 继续等」。
          // 兜底上限（TURN_WATCHDOG_UNKNOWN_MAX_WAIT_MS）到点也只升级更强，不杀。
          waitThroughUnknown('busy-max', TURN_WATCHDOG_IDLE_MS, { busyWindows })
          return
        }
        // 未到 MAX：核可观测（busy）⇒ 重置 unknown 计时。
        unknownStartedAt = null
        armWatchdog()
        return
      }
      // unreachable：桥接不可达 = 核「活但不可观测」。WP4 区分 known-busy / 从未 busy
      // 决定退避上限；P3（2026-12-12）：达到上限**不再 fail-close 杀活簇**，改
      // 「升级人类 + 继续等（有上限退避）」。纯不可观测绝不 abort/杀。
      unreachableRetries += 1
      const knownBusy = busyWindows > 0 || treeWaitStartedAt !== null
      const maxRetries = knownBusy ? TURN_WATCHDOG_KNOWN_BUSY_MAX_RETRIES : TURN_WATCHDOG_MAX_RETRIES
      const retryBaseMs = knownBusy ? TURN_WATCHDOG_KNOWN_BUSY_RETRY_BASE_MS : TURN_WATCHDOG_RETRY_BASE_MS
      if (unreachableRetries >= maxRetries) {
        // P3：不可观测 ≠ 死。升级 + 继续等（退避封顶 30s，避免空转）。
        const cappedBackoff = Math.min(
          Math.max(retryBaseMs, 1_000) * 2 ** Math.min(unreachableRetries - maxRetries, 5),
          30_000
        )
        waitThroughUnknown('unreachable', cappedBackoff, {
          unreachableRetries,
          knownBusy,
          pendingHuman:
            detail.awaitingHuman === true || kernelQuestionRelay.hasPendingForSession(kernelSessionId)
        })
        return
      }
      armWatchdog(retryBaseMs * 2 ** (unreachableRetries - 1))
    }

    const onAbort = (): void => {
      if (settled) return
      settled = true
      clearSettleGrace()
      clearWatchdog()
      cleanupWatchdogSession()
      rejectTurn(new DOMException('Request aborted by client', 'AbortError'))
    }

    // F-L/F-M：标记活动 turn——期间 relay 跳过本会话事件（防与 turn listener 双发）
    // F19 R4c：一并登记 turn 发射器与起点——热扫检出新子会话时经发射器下发（与 turn 流
    // 同 assistant 消息），不再单等 GES 投递腿（e8nest 实证该腿可淤塞 ~11.6s）。
    sessionRelay.markTurnActive(kernelSessionId, emitChunk as unknown as (chunk: unknown) => void, turnStartedAt)
    // F19 R4c：turn 活跃期核快扫接线（无活跃 turn 自停；deps 缺省 = 未接线时零动作）
    ensureDelegationHotWatch()
    const unsubscribeGlobal = globalEventStream.subscribe(kernelSessionId, (event) => {
      if (settled) {
        probeEvent('turn-listener', 'DROPPED(settled)', event, kernelSessionId) // probe-20260914
        // F05-D10（2026-11-08，B03-D10 产品红）：settled 后到达的 subagent-start 仍须完成
        // **账本登记**——E28 归属补发经桥侧异步投递，可能晚于本回合 settle（实测主进程
        // DROPPED(settled)+relay SKIPPED(active-turn) ? registerChildSession 从未调用 ?
        // 委派区「暂无委派」+ DB 孩子未挂父）。此处复用 relay 幂等登记链补登记（父会话
        // bus 具现 + DB 补锚 + 流桥），不向已 settle 的 turn 发射 turn chunk（不改既有
        // turn 事件语义）。与 relay 路径命中同一核 child id，registerChildSession 幂等。
        if (event.type === 'subagent-start') {
          void sessionRelay.reconcileSubagentStart(event, kernelSessionId).catch((error) => {
            logger.error('Eureka settled-turn subagent-start ledger reconcile failed', {
              kernelSessionId,
              error: error instanceof Error ? error.message : String(error)
            })
          })
        }
        return
      }
      probeEvent('turn-listener', 'delivered', event, kernelSessionId) // probe-20260914
      // 每个事件重置无事件窗口（流式期间看门狗永不触发）
      armWatchdog()
      // 2026-12-15（GAP-04）：任何新事件（含 question 回答后的核事件 / 状态变化 / 终态）到达，
      // 清零 busyWindows 与 unknown 计时（防跨间隔永久累计到 busy-max）。
      resetWatchdogCountersOnProgress()
      // 2026-12-10 陈旧父终态守卫：陈旧 terminal（seq <= 回合基线）属上一 run，不得结算本回合，
      // 也不向 stream 发射（避免旧终态帧污染）。真·本回合终态 seq 严格更大才放行；baseline 不可得
      // （全新会话 / busy-mirror 关闭）退回既有行为，不劣化。若守卫放过旧终态而核侧确无新 run，
      // 看门狗到期经 reconcileTurnState 按 terminal_reason 失败关闭（有界、不悬挂、不误绿）。
      const turnMirrorTerminal = mirrorTerminalEventOf(event)
      if (
        turnMirrorTerminal !== null &&
        turnMirrorTerminal.seq !== null &&
        turnBaselineTerminalSeq !== undefined &&
        turnMirrorTerminal.seq <= turnBaselineTerminalSeq
      ) {
        logger.info('Eureka turn ignored stale pre-turn terminal (seq<=baseline, not settling new run)', {
          kernelSessionId,
          seq: turnMirrorTerminal.seq,
          baselineSeq: turnBaselineTerminalSeq,
          terminalReason: turnMirrorTerminal.terminalReason
        })
        return
      }
      // subagent-start 走「登记 + 回填 Cherry session id」异步分支（方案C 走同一管道），
      // 其余事件走同步映射。T-03 连带修复：fire-and-forget 必须带 .catch，
      // 防 unhandled rejection（登记窗口内的异步异常此前被静默吞掉）。
      if (event.type === 'subagent-start') {
        void this.handleSubagentStart(event, session, emitChunk, kernelSessionId, turnStartedAt).catch((error) => {
          logger.error('Eureka handleSubagentStart failed', {
            kernelSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        })
      } else {
        this.processKernelEvent(event, kernelSessionId, emitChunk, session.id)
      }
      if (this.isTurnComplete(event, kernelSessionId)) {
        // B（2026-12-04）：核终态 error_code=model_credential_missing 时以明确错误
        // reject——不得静默 resolve（旧行为）或被超时路径伪装成「内核请求超时」。
        const terminalEventErrorCode = terminalErrorCodeOf(event)
        // 2026-12-18（CONTRACT B4）：上下文溢出优先判（error_code=model_context_overflow 或
        // error_details.category=context_overflow）→ 用户可行动文案，不得被通用 model_* 映射
        // 吞成泛泛「请重试」；.code 仍保留原码（缺失时回落 canonical 码）。
        const terminalOverflowMessage = describeKernelContextOverflowFailure(
          terminalEventErrorCode,
          errorDetailsOfEvent(event)
        )
        if (terminalOverflowMessage) {
          const codeForError =
            typeof terminalEventErrorCode === 'string' && terminalEventErrorCode.trim()
              ? terminalEventErrorCode
              : KERNEL_CONTEXT_OVERFLOW_CODE
          settleReject(kernelTerminalError(codeForError, terminalOverflowMessage))
          return
        }
        const mappedTerminalError = mapKernelTerminalFailure(terminalEventErrorCode)
        if (mappedTerminalError) {
          settleReject(kernelTerminalError(terminalEventErrorCode, mappedTerminalError))
          return
        }
        // WP4（2026-12-09）：durable 终态事件路径——`session.terminal`（及 terminal-bearing
        // `session.idle`）的 reason=failed / interrupted 必须 reject，不得走下方 finish +
        // settleResolve 假成功。事故终态 `{reason:'failed', error_code:null}` 经 WP1 适配器
        // 合成为 `error_code:'TX_UNAVAILABLE'`；`mapKernelTerminalFailure` 不映射它，故必须在
        // 此处按 reason / error_code 失败关闭。**仅作用于 mirror terminal 事件**——非终态事件
        // （`session.next.step.ended` / `session.next.step.failed` / legacy status）的既有语义不变。
        if (mirrorTerminalEventOf(event) !== null) {
          const terminalReason = terminalReasonOfEvent(event)
          const terminalErrorCode = terminalErrorCodeOf(event)
          const failedTerminal =
            terminalReason === 'failed' ||
            (terminalErrorCode != null && terminalReason !== 'completed' && terminalReason !== 'interrupted')
          if (failedTerminal) {
            const failedOverflowMessage = describeKernelContextOverflowFailure(
              terminalErrorCode,
              errorDetailsOfEvent(event)
            )
            settleReject(
              kernelTerminalError(
                terminalErrorCode,
                failedOverflowMessage ?? describeKernelTerminalFailure(terminalErrorCode)
              )
            )
            return
          }
          if (terminalReason === 'interrupted') {
            // C1（2026-12-15）：显式 canonical `terminal_resumable` 三态在场时按三态处理；
            // 2026-12-17 人类裁决「改 Cherry C1」：interrupted 一律非运行态，不得保持 pending /
            // 等待自动续跑（内核不自动续跑，需显式 resume）；true/null/false 均 reject（非成功结算）。
            // pre-1.3 legacy 帧（无 canonical 字段）保留旧 reject 兜底（不进入三态判读）。
            const explicitResumable = terminalResumableExplicitOfEvent(event)
            if (explicitResumable.present) {
              if (explicitResumable.value === false) {
                settleReject(
                  new Error(
                    'Eureka 回合被中断且不可续（terminal reason=interrupted，resumable=false/用户显式 stop），不按成功结算'
                  )
                )
                return
              }
              logger.info(
                'Eureka turn interrupted canonical tri-state -> non-running reject (NOT fail-close abort, NOT auto-resume wait)',
                {
                  kernelSessionId,
                  terminalResumable: explicitResumable.value
                }
              )
              settleReject(
                new Error(
                  explicitResumable.value === true
                    ? 'Eureka 回合已中断·可续（terminal reason=interrupted，resumable=true；非运行态，需显式 resume；内核不自动续跑，不按成功结算）'
                    : 'Eureka 回合中断（terminal reason=interrupted，resumable=null；可续性不可判定，非运行态；不按成功结算）'
                )
              )
              return
            }
            settleReject(new Error('Eureka 回合被中断（terminal reason=interrupted），不按成功结算'))
            return
          }
        }
        // 2026-12-08 最终回复漏吐修复（D）：正常完成（step.ended finish==='stop'）引入有界
        // settle 宽限——宽限窗口内 `settled` 仍为 false，迟到的 `session.next.text.*` 帧继续
        // 经上方 processKernelEvent 落 emitChunk（不再被 DROPPED(settled) 丢弃）；宽限结束再
        // 补发整体 finish part（保证 finish 晚于任何迟到 text）并 settleResolve。error /
        // step.failed / abort 不加宽限（终态语义不变）。若已在宽限窗口内，忽略重复终态，
        // 避免重复 finish / 二次 settle。
        if (event.type === 'session.next.step.ended' && asString(fieldOf(event, 'finish'), 'stop') === 'stop') {
          if (settleGraceTimer) return
          settleGraceTimer = setTimeout(() => {
            settleGraceTimer = null
            if (settled) return
            emitChunk({
              type: 'finish',
              finishReason: 'stop'
            } as unknown as TextStreamPart<any>)
            settleResolve()
          }, TURN_SETTLE_GRACE_MS)
          return
        }
        // 发射整体 finish part：渲染层（AiSdkToChunkAdapter 'finish' case）依赖它
        // 发出 BLOCK_COMPLETE / LLM_RESPONSE_COMPLETE。step.failed 已先行发射 'error' part，
        // 不再重复发 finish。
        if (event.type === 'session.next.step.ended') {
          emitChunk({
            type: 'finish',
            finishReason: asString(fieldOf(event, 'finish'), 'stop')
          } as unknown as TextStreamPart<any>)
        }
        settleResolve()
      }
    })

    // 零事件场景：订阅即启动看门狗（终态丢失/零事件的兜底对账起点）
    armWatchdog()

    if (abortController.signal.aborted) {
      onAbort()
    } else {
      abortController.signal.addEventListener('abort', onAbort, { once: true })
    }

    return {
      promise,
      unsubscribe: () => {
        settled = true
        clearSettleGrace()
        clearWatchdog()
        cleanupWatchdogSession()
        abortController.signal.removeEventListener('abort', onAbort)
        // F-L/F-M：turn 结束 → 移出活动集合，此后本会话事件由常驻 relay 接管
        sessionRelay.markTurnInactive(kernelSessionId)
        unsubscribeGlobal()
      }
    }
  }

  /**
   * T-01 看门狗对账（D3 / W4-02，2026-11-26）：证据源 = 核 canonical `/state` 终态视图
   * （`GET /api/session/:id/state`，经 `parseKernelSessionStateData` 契约校验；失败关闭），
   * **不再重放整段 `/api/session/:id/message`**。判据按 canonical `state` + `terminal` +
   * `terminal_confirmed`（只读消费，不改写终态语义——INV-B-2）：
   *   - completed：`state='terminal'`（契约保证 terminal_confirmed/confirmed）或
   *     `state='idle'` 且已确认 terminal（回合已终结、无新 run）；且终态非 failed/interrupted；
   *   - failed（WP4 2026-12-09）：终态面 `terminal_reason==='failed'` 或存在 `terminal_error_code`
   *     ? 失败关闭（settleReject，含语义化文案）；`terminal_reason==='interrupted'` 亦按失败
   *     关闭（不擅自当成功）；
   *   - busy：`state='running'/'stopping'`（核仍在推进/收尾；中途步 tool-calls 亦落
   *     running ? 不得结算，承接 R15 C-1 使能环教训）→ 重臂看门狗（有界）；
   *   - reclaimed（Phase0 2026-12-11）：`state='idle'` 且视图暴露 `last_status_reason===
   *     'lease_expired'`（或等价可选项）→ 明确按「租约回收/中断」处理，不落 `stalled`
   *     的「终态丢失」；旧 view 无该字段时回退 stalled。**#7（2026-12-12）**：reclaimed 是
   *     唯一携带「租约确认回收」证据者——与 idle / 无活跃后代合成**三重独立死亡证据**时，
   *     看门狗才 abort；文案按「中断(可续)」呈现（非 failed）。
   *   - stalled：`state='idle'` 且无确认 terminal（无回合活动证据），或 `/state` 返回
   *     HTTP 404（会话不存在，best-effort 识别）。**#7 G-2-A**：纯传输/不可观测证据、**无**
   *     租约回收证据 ⇒ 不构成独立死亡 ⇒ 升级人类信号 + 继续等（**不** abort / **不** kill）。
   *   - unreachable：`state='unavailable'` 或 `/state` 读取失败（5xx/超时/形状）→ **P3（2026-12-12）**
   *     升级人类信号 + 继续等（不再 settleReject）。**绝不把「无证据」当「已收敛」**。
   * turnStartedAt 不再参与过滤（canonical `state` 自带当前 run 归属）；保留签名兼容测试。
   */
  private async reconcileTurnState(
    kernelSessionId: string,
    _turnStartedAt: number,
    detail?: ReconcileTurnDetail
  ): Promise<
    | 'completed'
    | 'failed'
    | 'busy'
    | 'awaiting-human'
    | 'stalled'
    | 'reclaimed'
    | 'unreachable'
    | 'interrupted-resumable'
    | 'interrupted-permanent'
    | 'interrupted-unknown'
  > {
    let view: KernelSessionStateParsed
    try {
      const body = await this.requestJson(
        `/api/session/${encodeURIComponent(kernelSessionId)}/state`,
        { method: 'GET' },
        { timeoutMs: TURN_RECONCILE_TIMEOUT_MS }
      )
      view = parseKernelSessionStateData((body?.data ?? body) as unknown)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      // WP4：best-effort 识别「会话不存在」。`eurekaBridgeRequest` 的 Error 不携带结构化
      // status 属性，故仅按消息里的 `HTTP 404` 判定（不伪造 status）；5xx / 超时仍归 unreachable。
      if (/\bHTTP\s+404\b/.test(message)) {
        logger.warn('Eureka turn reconcile /state session gone (HTTP 404)', { kernelSessionId })
        return 'stalled'
      }
      logger.warn('Eureka turn reconcile /state unreachable', { kernelSessionId, error: message })
      return 'unreachable'
    }
    const state = view.state
    if (state === 'unavailable') return 'unreachable'
    // C1（2026-12-15）：canonical 四轴（lifecycle/liveness/suspend_kind/transport）+ terminal_resumable 三态
    // （来自 `/state` 顶层 6 键与 `axes`，axes 优先；legacy 缺失 null，不伪造）。
    const axes = canonicalAxesOfView(view)
    const lifecycle = axes.lifecycle
    const canonicalSignal = hasCanonicalStateSignal(view)
    const terminal = view.terminal
    const terminalStatus = terminal && typeof terminal.status === 'string' ? terminal.status : 'none'
    const terminalConfirmed = view.terminal_confirmed === true && terminalStatus === 'confirmed'
    const reason = terminalReasonOfState(view).trim().toLowerCase()
    const errorCode = terminalErrorCodeOfState(view)
    const failedReason =
      reason === 'failed' ||
      reason === 'error' ||
      reason.startsWith('error') ||
      reason.startsWith('model_') ||
      errorCode != null
    const interruptedReason =
      reason === 'interrupted' || reason === 'cancelled' || reason === 'canceled' || reason === 'human_aborted'
    const completedReason =
      reason === 'completed' || reason === 'done' || reason === 'succeeded' || reason === 'success'
    // WP4（2026-12-09）：终态面优先消费 terminal_reason / terminal_error_code——failed 终态
    // 必须失败关闭（reject），不得因 terminal_confirmed 而误判 completed。
    const terminalLike = state === 'terminal' || (state === 'idle' && terminalConfirmed)
    const lifecycleFailed = lifecycle === 'failed'
    const lifecycleInterrupted = lifecycle === 'interrupted'
    const lifecycleCompleted = lifecycle === 'completed'
    if (terminalLike || lifecycleFailed || lifecycleInterrupted || lifecycleCompleted) {
      if (lifecycleFailed || failedReason) {
        if (detail) {
          // 2026-12-18（CONTRACT B4）：上下文溢出优先 → 可行动文案（含原码）。
          // R2 wave-1：有 code → 具体文案 + 原码；缺码 → 明确契约违例。不再谎称检查 API Key。
          const overflowMessage = describeKernelContextOverflowFailure(errorCode, errorDetailsOfState(view))
          detail.failedMessage = overflowMessage ?? describeKernelTerminalFailure(errorCode)
        }
        return 'failed'
      }
      if (lifecycleInterrupted || interruptedReason) {
        if (!canonicalSignal) {
          // 兼容：pre-1.3 legacy 帧（无任何 canonical 四轴/三态字段）保留既有 failed 行为（不进入三态判读）。
          if (detail) {
            detail.failedMessage = 'Eureka 回合被中断（terminal reason=interrupted），不按成功结算'
          }
          return 'failed'
        }
        // canonical 三态：interrupted(resumable=true/false/null)。
        const resumable = axes.terminal_resumable
        if (detail) {
          detail.terminalResumable = resumable
          if (resumable === true) {
            detail.failedMessage =
              'Eureka 回合处于可续中断（interrupted, resumable=true）：等待自动续跑（非 failed、不 abort）'
          } else if (resumable === false) {
            detail.failedMessage =
              'Eureka 回合被中断且不可续（interrupted, resumable=false：用户显式 stop），不按成功结算'
          } else {
            detail.failedMessage =
              'Eureka 回合中断的可续性不可判定（interrupted, resumable=null；legacy 未回填，不臆测 true/false）'
          }
        }
        if (resumable === true) return 'interrupted-resumable'
        if (resumable === false) return 'interrupted-permanent'
        return 'interrupted-unknown'
      }
      if (lifecycleCompleted || completedReason) {
        return terminalConfirmed || lifecycleCompleted ? 'completed' : 'busy'
      }
      return terminalConfirmed ? 'completed' : 'busy'
    }
    // 2026-12-15（GAP-04）：复用既有等待人类信号（canonical suspend_kind=question 或未收尾
    // question relay 条目）；terminal/idle 分支优先，不被 pending 信号掩盖。
    const awaitingHuman = awaitingHumanOfState(view) || kernelQuestionRelay.hasPendingForSession(kernelSessionId)
    if (lifecycle === 'running' || state === 'running' || state === 'stopping' || state === 'busy') {
      if (awaitingHuman) {
        if (detail) detail.awaitingHuman = true
        return 'awaiting-human'
      }
      // canonical liveness=stalled：真无进展但非终态 ⇒ 返回 stalled（watchdog 只升级/等待，绝不 abort）。
      if (lifecycle === 'running' && axes.liveness === 'stalled') return 'stalled'
      return 'busy'
    }
    if (state === 'idle' || lifecycle === 'starting') {
      // Phase0 C3（2026-12-11）：`idle` 不等于「无活动 / 终态丢失」——若视图暴露租约回收
      // 原因（`last_status_reason==='lease_expired'` 或等价），明确返回 `'reclaimed'`。
      // C1（2026-12-15）：`lease_expired` 仅 fencing（M1 policy `fence`，非死亡证据）；watchdog
      // 不再据此 abort，按可续中断/自动续跑等待。字段为可选：旧 view 无此字段时回退现状。
      const reclaimReason = idleReclaimReasonOfState(view)
      if (reclaimReason === 'lease_expired') {
        if (detail) {
          detail.leaseReclaimed = true
          detail.fencingOnly = true
          detail.reclaimReason = reclaimReason
          detail.failedMessage = leaseReclaimMessage(reclaimReason)
        }
        logger.warn('Eureka turn reconcile /state idle: lease fencing (lease_expired; NOT death evidence)', {
          kernelSessionId,
          reclaimReason
        })
        return 'reclaimed'
      }
      return 'stalled'
    }
    // 未知 state 形态：若 stale/pending question 明确 → awaiting-human；否则 fail-closed
    // （不猜测；按 busy 重臂至有界上限后 reject）。
    if (awaitingHuman) {
      if (detail) detail.awaitingHuman = true
      return 'awaiting-human'
    }
    return 'busy'
  }

  /**
   * 2026-12-10 C 修复（H1 收敛）：订阅前解析“本回合终态基线”。
   *
   * 缺口：busy-mirror 的 `kernelBusyMirrorLastTerminalSeq` 仅当**本进程**经 GES tap 见过该会话终态时才有值。
   * boot `/api/event` 历史回放未处理完即发新回合（u0_http_bridge.py:6214 原生 terminal 泵）、
   * `EUREKA_STOP_BUSY_PUSH=off`、或终态本进程未投递（如 app 重启后前一会话已 interrupted）? map 无值；
   * 若把 `undefined` 静默当“无旧终态”，旧 `session.terminal` 仍会秒杀复用新 run。
   *
   * 修复：快路命中 map 直接用；否则主动从 canonical `GET /api/session/:id/state` 取本会话最后终态 seq，
   * 作为基线再订阅。canonical 有界重试（2 次）仍不可达 ? `resolved:false`，由调用方失败关闭
   * （禁止 fail-open 秒杀）。仅复用分支调用（全新会话无 prior 终态风险）。
   */
  private async resolveTurnBaselineTerminalSeq(
    kernelSessionId: string,
    abortSignal?: AbortSignal
  ): Promise<TurnTerminalBaseline> {
    // 快路：本进程已见该会话终态（busy-mirror tap 常驻维护）。
    if (kernelBusyMirrorLastTerminalSeq.has(kernelSessionId)) {
      const seq = kernelBusyMirrorLastTerminalSeq.get(kernelSessionId)
      return { resolved: true, seq: typeof seq === 'number' ? seq : null }
    }
    // 缺基线：主动取 canonical 最后终态 seq（禁止把 undefined 静默当“无旧终态”）。
    const attempts = 2
    for (let attempt = 1; attempt <= attempts; attempt += 1) {
      if (abortSignal?.aborted) return { resolved: false, seq: null }
      try {
        const body = await this.requestJson(
          `/api/session/${encodeURIComponent(kernelSessionId)}/state`,
          { method: 'GET' },
          { abortSignal, timeoutMs: TURN_RECONCILE_TIMEOUT_MS }
        )
        const view = parseKernelSessionStateData((body?.data ?? body) as unknown)
        return { resolved: true, seq: terminalSeqOfState(view) }
      } catch (error) {
        if (abortSignal?.aborted) return { resolved: false, seq: null }
        if (attempt >= attempts) {
          logger.warn('Eureka turn baseline resolve failed: canonical /state unreachable after bounded retries', {
            kernelSessionId,
            attempts,
            error: error instanceof Error ? error.message : String(error)
          })
          return { resolved: false, seq: null }
        }
        await new Promise<void>((resolve) => setTimeout(resolve, 50))
      }
    }
    return { resolved: false, seq: null }
  }

  /**
   * 登记治理子会话 + 回填 Cherry session id（方案C 走同一管道）。
   * subagent-start 事件带的是内核 childSessionId（Python 桥接 spawn 的核会话），
   * 此处登记进 sessions 表（parent_session_id 锚点 + agent_session_id 指向内核 id），
   * 再把得到的 Cherry session id 回填进 raw chunk 下发渲染层，使子会话能走同一管道。
   * P0-4（2026-09-01）：登记失败显式失败关闭——异常上抛由调用方 .catch 记
   * error，废除降级回内核 id（kernel id 冒充 cherry id 进委派块/流桥/订阅链路
   * = 键空间混用，子会话流静默丢弃）。
   *
   * P1-2/P1-4（2026-09-01 事件归属寻址）：处理前先做归属校验——广播错归属事件
   * （owner != kernelSessionId）跳过 + debug；缺键（无 parentSessionId 且无
   * sessionID，旧事件/补投重放）具现 fail-closed：跳过全部具现副作用 + warn 落盘，
   * 缺键事件永远不产生新实体行（透传类消费不受影响，见 mapSubagentFinish）。
   */
  private async handleSubagentStart(
    event: KernelEvent,
    session: GetAgentSessionResponse,
    emitChunk: (chunk: TextStreamPart<any>) => void,
    kernelSessionId: string,
    /** E51-c 二批：本回合起点毫秒（subscribeTurn 闭包传入）——「重放 vs live」接缝
     * 判定输入（isRestoredSubagentStart；relay 路径无 turn 语义不传，不打标）。 */
    turnStartedAt?: number
  ): Promise<void> {
    const owner = subagentEventOwner(event)
    if (!owner) {
      logger.warn('Eureka subagent-start missing ownership keys, manifestation skipped (P1-4 fail-closed)', {
        eventType: asString(event.type),
        childSessionId: asString(fieldOf(event, 'childSessionId')),
        ref: asString(fieldOf(event, 'ref')),
        task: asString(fieldOf(event, 'task'))
      })
      return
    }
    if (owner !== kernelSessionId) {
      // E28/P1（2026-09-29，变更文档 20260929_模块0_E28委派归属键补发修复.md §2.3）：debug→warn
      // 同族静默面升格——owner 非空但与当前消费会话不匹配（如键落在错误 id 空间）时，
      // 此前 debug 级静默跳过不可观测（id_space_mix_evidence.json 残余风险登记项）。
      logger.warn('Eureka subagent-start ownership mismatch, skipped (P1-2)', {
        owner,
        kernelSessionId,
        eventType: asString(event.type)
      })
      return
    }
    const childKernelSessionId = asString(fieldOf(event, 'childSessionId'))
    const subagent = fieldOf(event, 'subagent')
    // f14 SB6 / E45：subagent 载荷缺失**不得**回落成 Homura/governance——缺省兜底改为
    // 空记录（role/kind 无从判定）→ governanceType 显式 'unknown'（四轴语义真空，不享治理视觉/权限）。
    const subagentRecord =
      subagent !== null && typeof subagent === 'object' ? (subagent as Record<string, unknown>) : {}
    // E5/T9-C.2（2026-09-27）：kind='task'（桥侧合成器产出的普通 task 委派）→
    // 登记走 task 参数化分支（name=任务摘要、source=delegation、task-child 三要素）；
    // 治理形态保持 governanceType 契约（name 在场即取之）——但**缺省不得冒充 Homura**（E45）。
    const isTaskKind = asString(subagentRecord.kind) === 'task'
    const governanceType = isTaskKind ? asString(subagentRecord.name, 'subagent') : asString(subagentRecord.name, 'unknown')
    const ref = asString(fieldOf(event, 'ref'))
    const task = asString(fieldOf(event, 'task'))

    let childSessionId = childKernelSessionId
    if (childKernelSessionId) {
      // R9 T0 P-3（2026-10-27）：预委派 intent 帧——仅 `subagent.kind === 'task'`（治理
      // spawn / 普通文本不发），投递点 = 登记之前、subagent-start 之前（T2 birth ghost
      // 数据源；渲染层按 intentKey 去重、待 start 到达原子替换）。登记失败时必须显式
      // 撤消（cancel 帧），ghost 不靠超时静默消失。intent 是**新增帧**，不改既有
      // subagent-start 字段与时序（start 仍在其后按原样投递）。
      const intent = isTaskKind
        ? buildSubagentIntentRawValue({
            childKernelSessionId,
            parentKernelSessionId: kernelSessionId,
            parentSessionId: session.id,
            ref,
            task,
            subagent: subagentRecord
          })
        : null
      if (intent) {
        emitChunk({ type: 'raw', rawValue: intent } as unknown as TextStreamPart<any>)
      }
      // P0-4（2026-09-01 废除登记失败回退）：登记失败 = 显式失败关闭——异常直接
      // 上抛（调用方 void ...catch 记 error），软失败（返 null：父会话缺失/空参）
      // 同样上抛。kernel id 不得冒充 cherry id 进委派块/流桥/订阅链路（键空间
      // 混用 → 渲染层按真 cherry id 订阅 → 子会话流静默丢弃）。
      let registered: string | null
      try {
        registered = await sessionService.registerChildSession(
          session.id,
          childKernelSessionId,
          governanceType,
          isTaskKind
            ? { kind: 'task', taskSummary: task || asString(subagentRecord.name), dispatchedAt: new Date().toISOString() }
            : task
              ? { kind: 'governance', taskSummary: task, dispatchedAt: new Date().toISOString() }
              : undefined
        )
      } catch (error) {
        if (intent) {
          emitChunk({
            type: 'raw',
            rawValue: buildSubagentIntentCancelled(intent, 'register-failed')
          } as unknown as TextStreamPart<any>)
        }
        throw error
      }
      if (!registered) {
        if (intent) {
          emitChunk({
            type: 'raw',
            rawValue: buildSubagentIntentCancelled(intent, 'register-null')
          } as unknown as TextStreamPart<any>)
        }
        throw new Error(
          `registerChildSession returned null for child ${childKernelSessionId} (parent ${session.id} missing?), refusing kernel-id fallback (P0-4)`
        )
      }
      childSessionId = registered
    }

    // E51-c 二批（帧投递侧打标）：turn 内到达的 subagent-start 可能是 kernel 会话
    // 映射加载时重放的历史子会话帧（桥合成器幂等集为内存态，桥重启后判「首见」照常
    // 合成且恒无 finish）——以核真相源 time.created vs 本回合起点判定；仅 true 时向
    // rawValue 追加 restored 字段（live 帧零字节增量，M1 信封纪律；渲染层据此诞生即
    // 终态 FAILED，逃逸 T1/T2 的 fresh 孤立残块形态在投递缝闭合）。
    const restored =
      turnStartedAt !== undefined
        ? await isRestoredSubagentStart(fetchKernelSessionFromKernel, childKernelSessionId, turnStartedAt)
        : false

    emitChunk({
      type: 'raw',
      rawValue: {
        type: 'subagent-start',
        subagent: subagentRecord,
        ref,
        childSessionId,
        childKernelSessionId,
        parentSessionId: session.id,
        task,
        ...(restored ? { restored: true } : {})
      }
    } as unknown as TextStreamPart<any>)

    // 自动订阅 child 实时流（方案C 走同一管道）：主进程持续观察 child 内核事件，
    // 按 Cherry child id publish 到 SessionStreamBus，渲染层经 subscribe/onChunk
    // 消费（与主会话同管道）。child 终态（stream-ended）后注销监听自动停流。
    // 2026-08-30：桥逻辑抽取为 startChildStreamBridge（turn 内与常驻 relay 双路径复用，
    // 内部幂等 + 含 T-03 终态对账）。
    if (childKernelSessionId) {
      // W1b 收口 GAP-2：本进程新鲜 spawn（已有常规 subagent-start；非历史重放）标记 fresh —
      // 其首次 busy 不重复发 resumed；历史/既有 child 由 restore/backfill 登记，不标记。
      if (!restored) sessionRelay.markChildFreshSpawn(childSessionId)
      // E55 全链递归（turn 路径）：登记森林节点 + 注册子会话常驻订阅 ? 该子会话派生孙会话时
      // start 帧不再被丢弃（与 relay 路径同构，见 registerChildRelay）。
      sessionRelay.registerChildRelay(childKernelSessionId, childSessionId, session.agent_id, session.id)
      this.startChildStreamBridge(childKernelSessionId, childSessionId, session.agent_id)
    }
  }

  /**
   * 处理单个核事件：过滤 → 控制事件分流（U3）→ 文本事件映射发射。
   * 返回是否产生了文本活动（供 idle 完成判定使用）。
   */
  private processKernelEvent(
    event: KernelEvent,
    kernelSessionId: string,
    emitChunk: (chunk: TextStreamPart<any>) => void,
    agentSessionId?: string
  ): boolean {
    // 全局事件流过滤：只处理本会话事件（部分事件无 sessionID，如 server.*，放行后由分类忽略）
    const eventSessionId = asString(fieldOf(event, 'sessionID'))
    if (eventSessionId && eventSessionId !== kernelSessionId) return false

    const etype = event.type
    if (typeof etype !== 'string' || !etype) return false

    // 诊断：记录本会话事件流（临时，定位 A3 reject 后内核终态；定位后降级/移除）
    logger.debug('Eureka kernel event', { type: etype, sessionID: eventSessionId || kernelSessionId })

    // U6 结构化人机信号（S4.5 T6）：不进文本流——构造 eureka-u6-signal part 推
    // AgentSessionStream_Chunk（渲染层 onChunk 拦截入 u6Signal store，按 signal_id
    // 去重）。缺键 fail-closed（buildU6SignalPart 内部跳过 + warn）。返回 false：
    // 信号具现不构成文本活动（不影响 idle 完成判定）。
    if (etype === U6_SIGNAL_EVENT_TYPE) {
      const u6Part = buildU6SignalPart(event)
      if (u6Part) {
        emitChunk(u6Part as unknown as TextStreamPart<any>)
      }
      return false
    }

    // 控制事件（核原生 permission/question）绝不转 chunk —— U3 通道（EC-7 请示）
    // S4.5 T8：governance_question.v2.asked 与桥接注入 question 呈现事件
    // （origin=permission.ask）两个渲染分支已废除——治理/权限请示统一 U6
    // question_card 信号（question_card 渲染归渲染层 U6QuestionCard，回传归
    // resolveU6QuestionDecision 路由）；核原生 question.v2.asked 走
    // handleControlRequest 的 onControlEvent 观察通道（O-1：核生产流存在）。
    // A3 deny 时 handleControlRequest 已带 message reject（CorrectedError），
    // 内核会正常发被拒工具的 tool.failed + step.ended，模型收到拒绝反馈后继续
    // 判断，回合由 isTurnComplete 自然收尾——桥接不干预事件流。
    if (CONTROL_EVENT_TYPES.has(etype)) {
      const control = extractControlRequest(event)
      if (control) {
        this.handleControlRequest(control, kernelSessionId)
      }
      return false
    }

    // C3（2026-12-09）：session.status(phase) → 运行相位 chunk（非文本；不物化 assistant，
    // 亦不作 text activity）。缓存最近相位供重挂载；相位 chunk 走 emitChunk（SSE + bus carve-out）。
    const phaseChunk = buildKernelPhaseChunk(event, agentSessionId ?? '', kernelSessionId)
    if (phaseChunk) {
      recentKernelPhaseBySession.set(kernelSessionId, phaseChunk)
      emitChunk(phaseChunk as unknown as TextStreamPart<any>)
      return false
    }
    // 非 phase 的 session.status（idle/terminal 等）? 相位结束，清缓存（不产生文本活动）。
    if (etype === 'session.status') {
      recentKernelPhaseBySession.delete(kernelSessionId)
      return false
    }

    const part = mapToTextStreamPart(event)
    if (part) {
      // 可见输出（text/reasoning/tool）到达 ? 结束相位（清缓存，UI 侧由消费方 clear）。
      recentKernelPhaseBySession.delete(kernelSessionId)
      emitChunk(part)
      return true
    }

    // 其余事件（server.* / session.status / 未识别）为内部消费事件，不入文本流
    return false
  }

  /**
   * 控制事件分流：
   * - permission.v2.asked → A3 声明层判定：deny 则 reject + 落 U1 并返回 'denied'
   *   （调用方据此主动结束回合）；否则透传档允许本次返回 'handled'。
   * - question.v2.asked → 交给 U3 回调，或默认仅记日志（绝不转为 chunk）。
   * @returns 'denied' 表示本权限被 A3 拒绝（回合应由桥接结束）；否则 'handled'。
   */
  private handleControlRequest(request: EurekaControlRequest, kernelSessionId: string): 'denied' | 'handled' {
    if (request.type === 'permission.v2.asked') {
      const sessionId = kernelSessionId || request.sessionID
      if (!sessionId || !request.requestID) {
        logger.warn('Eureka permission request missing sessionID/requestID, skipped', {
          type: request.type,
          requestID: request.requestID,
          sessionID: sessionId
        })
        return 'handled'
      }

      // A3 声明层判定（治理边界，见 a3Boundary.ts）：
      // permission 三元组 {action, resources} 过声明层，任一资源命中 deny 即
      // 拒绝本次并落 U1 治理日志（source=规则引擎）；命中 ask 则挂起不自动
      // 回复（转交 U3 通道 onControlEvent，完整请示卡渲染属 S3a Task 3 C2）；
      // 否则透传档允许本次。
      const action = asString(request.data.action)
      const resources = Array.isArray(request.data.resources)
        ? request.data.resources.map((r) => String(r)).filter((r) => r.length > 0)
        : []
      logger.info('Eureka permission requested (A3 eval)', { action, resources, requestID: request.requestID })
      const effects = resources.map(
        (resource) => evaluateBoundary('eureka', action, resource.replace(/\\/g, '/'))
      )
      if (effects.includes('deny')) {
        // S3a 语义变更（2026-08-14 人类裁决）：废除 E4「升级 ask」——Madoka 规则绝对。
        // 主链路 / 普通 subagent 直接写契约（public/**、sandbox/public/**）或锚点命中
        // 声明 deny 直接拒绝（硬拒绝兜底，反馈经 buildDenyFeedback 引导走
        // governance_submit 上交），**不再升级 ask 弹卡放行**。旧 E4 语义「人类批准后
        // reply once 放行主线程自己写」是错实现——人类裁决批准的是「变更意图」，不是
        // 「允许主线程写入」；写入权唯一归属 Geass/Homura。与 Python U3 evaluate 同构
        // （删除 E4 升级块后，主链路写契约 → deny）。
        logger.info('Eureka A3 boundary denied permission', { action, resources, requestID: request.requestID })
        // reject 必须带 message：内核将其转为 CorrectedError(feedback) 而非
        // DeclinedError，模型收到拒绝说明后可继续判断（见 rejectPermission 注释）。
        // S3a Task 4（A5 拒绝理由分类 + 反馈路由）：反馈文本由分类登记表按拒绝源
        // 组装（buildDenyFeedback + classifyDeniedContext，与 Python
        // rejection_classifier.py 同构）——拒绝不是单一事件，外部约束（A3）带理由
        // 继续判断；绝不允许 "unknown errors" 类无语义反馈（红线 4）。
        const denySourceKey = classifyDeniedContext('eureka', action, resources.join(',') || action)
        const denyMessage = buildDenyFeedback(denySourceKey, '', resources)
        void this.rejectPermission(sessionId, request.requestID, denyMessage).catch((error) => {
          logger.error('Eureka permission reject failed', {
            type: request.type,
            requestID: request.requestID,
            sessionID: sessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        })
        void this.appendGovernanceEvent({
          agent: 'eureka',
          action,
          resources,
          requestID: request.requestID,
          sessionID: sessionId,
          classification: describeRejectionClassification(denySourceKey)
        }).catch((error) => {
          logger.error('Eureka governance event append failed', {
            requestID: request.requestID,
            error: error instanceof Error ? error.message : String(error)
          })
        })
        return 'denied'
      }

      if (effects.includes('ask')) {
        // ask：挂起不自动回复（不 replyPermission）——声明 effect=ask 语义为
        // 「升级人类裁决」，自动批准会把 ask 当 allow 透传（S3a Task 2.3 修正）。
        // 请求保持挂起，请示卡由桥接注入的 question 呈现事件驱动渲染
        // （S3a Task 3 C2：EC-7 请示闸门闭环）。
        logger.info('Eureka A3 boundary ask (pending, not auto-replied)', {
          action,
          resources,
          requestID: request.requestID,
          sessionID: sessionId
        })
        this.routeAskRequest(request, sessionId)
        return 'handled'
      }

      void this.replyPermission(sessionId, request.requestID).catch((error) => {
        logger.error('Eureka permission reply failed', {
          type: request.type,
          requestID: request.requestID,
          sessionID: sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
      return 'handled'
    }

    if (request.type === 'question.v2.asked') {
      // f23 E5b-3（2026-10-17，B1 路线）：核原生 question 控制事件 → 登记
      // callID→{que_requestID, kernelSessionID}（核原生卡回传路由键；渲染层卡提交
      // 按 requestId=callID 寻址）。原「观察通道」分流保留（下方 handler/else 语义不变）。
      const callID = registerKernelQuestionFromControl(request, kernelSessionId)
      logger.info('Eureka kernel question observed (native card reply registered)', {
        type: request.type,
        requestID: request.requestID,
        sessionID: kernelSessionId || request.sessionID,
        callID: callID ?? '(unregistered)'
      })
    }

    const handler = this.options.onControlEvent
    if (handler) {
      try {
        handler(request)
      } catch (error) {
        logger.error('Eureka control event handler failed', {
          type: request.type,
          requestID: request.requestID,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    } else {
      logger.info('Eureka control request observed (left for U3 channel)', {
        type: request.type,
        requestID: request.requestID,
        sessionID: request.sessionID
      })
    }
    return 'handled'
  }

  /**
   * EC-7 请示挂起路由（S3a Task 2/3）：ask 命中不自动回复（不 replyPermission）——
   * 声明 effect=ask 与 E4 升级共用的挂起路径。转交 U3 通道 onControlEvent（与
   * question.v2.asked 同处理路径）；请求保持挂起，请示卡由桥接注入的 question
   * 呈现事件驱动渲染（renderAskCard），人类裁决 reply 后核继续执行。
   */
  private routeAskRequest(request: EurekaControlRequest, sessionId: string): void {
    const handler = this.options.onControlEvent
    if (handler) {
      try {
        handler(request)
      } catch (error) {
        logger.error('Eureka control event handler failed (ask)', {
          type: request.type,
          requestID: request.requestID,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    } else {
      logger.info('Eureka ask control request observed (left for U3 channel)', {
        type: request.type,
        requestID: request.requestID,
        sessionID: sessionId
      })
    }
  }

  // S4.5 T8（2026-09-01）：isAskCardEvent / renderAskCard / renderGovernanceQuestionCard
  // 三个旧渲染分支已废除——permission ask 请示经 U6 question_card（source=
  // permission_ask）信号由渲染层 U6QuestionCard 呈现，治理上交请示经 U6
  // question_card（source=governance_submission）呈现；回传统一
  // resolveU6QuestionDecision（payload.source 分流）。合成 ask_/gq_ tool-call
  // chunk 不再产出（B4 清理，防旧通道复活）。

  /**
   * 回复权限请求（透传档：批准本次；EC-7 请示卡批准由 Task 9 9.4b 复用）。
   * POST /api/session/:sessionID/permission/:requestID/reply，body `{ reply }`
   * （once=允许一次 / always=始终允许——对齐桥接 reply 端点三值语义）。
   */
  private async replyPermission(
    kernelSessionId: string,
    requestID: string,
    reply: 'once' | 'always' = 'once'
  ): Promise<void> {
    await this.requestJson(
      `/api/session/${kernelSessionId}/permission/${requestID}/reply`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ reply }) },
      { timeoutMs: 10_000 }
    )
    logger.info('Eureka permission auto-approved', { kernelSessionId, requestID, reply })
  }

  /**
   * 拒绝权限请求（A3 声明层 deny）。
   *
   * 关键：reply 必须携带 `message`——内核 permission.ts 的 reply 实现中，
   * `reply:'reject'` 无 message 时 fail DeclinedError（llm.ts isUserDeclined →
   * Effect.interrupt，回合 halt、模型无法继续）；带 message 时 fail
   * CorrectedError(feedback)（内核测试 "returns permission corrections to the
   * model and continues"），工具以失败反馈给模型、step.ended 正常发出，模型
   * 收到拒绝信息后可继续判断（换策略/向用户说明）。这正是 opencode CLI/desktop
   * 的拒绝语义。
   *
   * POST /api/session/:sessionID/permission/:requestID/reply，
   * body `{ reply: 'reject', message: '<拒绝说明>' }`。
   */
  private async rejectPermission(kernelSessionId: string, requestID: string, message: string): Promise<void> {
    await this.requestJson(
      `/api/session/${kernelSessionId}/permission/${requestID}/reply`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reply: 'reject', message })
      },
      { timeoutMs: 10_000 }
    )
    logger.info('Eureka permission rejected (A3 deny)', { kernelSessionId, requestID })
  }

  /**
   * 落 U1 治理日志（permission_裁决，source=规则引擎，decision=deny）。
   * 追加写入 {工程根}/modules/模块1_治理事件日志/data/events.jsonl（JSON lines），
   * 8 必含字段对齐 public/schema/governance_event_log.schema.json；文件不存在时首写创建。
   * S3a Task 4（A5）：rationale 追加拒绝分类标注（classification，含独占裁决归属，
   * 与 Python U1 同口径——spec Case 3：两类拒绝 rationale 分类可区分）。
   */
  private async appendGovernanceEvent(entry: {
    agent: string
    action: string
    resources: string[]
    requestID: string
    sessionID: string
    classification?: string
  }): Promise<void> {
    const event = {
      event_type: 'permission_裁决',
      checkpoint_ref: entry.requestID,
      decision: 'deny',
      rationale:
        `A3 boundary deny: agent=${entry.agent} action=${entry.action} resource=${entry.resources.join(',')}` +
        (entry.classification ? `；${entry.classification}` : ''),
      source: '规则引擎',
      closure_status: '已闭合',
      id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      timestamp: new Date().toISOString()
    }
    await fs.promises.mkdir(path.dirname(GOVERNANCE_LEDGER_FILE), { recursive: true })
    await fs.promises.appendFile(GOVERNANCE_LEDGER_FILE, `${JSON.stringify(event)}\n`, 'utf8')
    logger.info('Eureka governance event appended', {
      event_type: event.event_type,
      decision: event.decision,
      requestID: entry.requestID,
      ledger: GOVERNANCE_LEDGER_FILE
    })
  }

  /**
   * 回合完成判定（对齐 opencode V2 事件模型）。
   *
   * 实测本版本核（V1_API_MIGRATION 中 session.status 已被移除）不再发送遗留的
   * `session.status(idle)` 事件；回合终态由 `session.next.step.ended` 承载：
   *   - finish = 'tool-calls'：本步结束但模型将继续（工具调用中），回合未完；
   *   - finish 为 stop/error 等其他值：整轮结束；
   *   - `session.next.step.failed`：步骤失败，回合结束（error chunk 已先行发射）。
   * 保留 `session.status(idle)` 作为兼容回退。
   */
  private isTurnComplete(event: KernelEvent, kernelSessionId: string): boolean {
    const eventSessionId = asString(fieldOf(event, 'sessionID'))
    if (eventSessionId && eventSessionId !== kernelSessionId) return false

    // H2/B5-G20：终止事件立即 settle。判据与 busy mirror 同源。
    // 但原生 terminal pump 的合成早投影（legacy idle / canonical status）可能先于
    // durable part.text 到达；用它 settle 会让 turn-listener DROP 文本——必须排除。
    const syntheticProjection =
      (event.type === 'session.idle' && fieldOf(event, 'legacy') === true) ||
      (event.type === 'session.status' && fieldOf(event, 'canonical') === true)
    if (!syntheticProjection && mirrorTerminalEventOf(event) !== null) {
      return true
    }

    if (event.type === 'session.next.step.ended') {
      return asString(fieldOf(event, 'finish')) !== 'tool-calls'
    }
    if (event.type === 'session.next.step.failed') {
      return true
    }
    // 兼容遗留事件模型（canonical 合成 status 不据此 settle）
    if (event.type === 'session.status') {
      if (fieldOf(event, 'canonical') === true) return false
      const status = asString(fieldOf(event, 'status'))
      if (status === 'idle' || status === 'terminal') return true
      const state = asString(fieldOf(event, 'state')) || asString(dataOf(event).state)
      return state === 'terminal'
    }
    return false
  }
}

// ---- 历史读取（完全依赖 opencode，Cherry 不存消息副本） ------------------------

export interface KernelMessageRecord {
  id: string
  type: string
  text: string
  createdAt: number
  /**
   * P2 投影鲁棒化（2026-12-10）：核 per-aggregate 单调 seq（桥 BP-2 单页路径 additive 补；
   * 多页/旧核缺失 → undefined）。用于版本门 per-entity 单调与投影水位派生。
   */
  seq?: number
  /** opencode 消息的模型 id（如 deepseek-v4-flash），渲染层据此显示模型头像 */
  modelId?: string
  /** 完整 tool part（用于还原渲染层 ToolMessageBlock，而非文本占位） */
  contentParts?: Array<{
    type?: string
    id?: string
    name?: string
    /** F20 批3 D-1（add-only）：核 ToolPart.metadata 透传（TaskTool 写 sessionId=子核id）——父侧权威守卫映射键。 */
    metadata?: Record<string, unknown>
    state?: {
      status?: string
      input?: Record<string, unknown>
      content?: unknown
      error?: { message?: string }
    }
  }>
  /**
   * 内核 content 的原始顺序（text/tool 交错）——还原渲染层 block 顺序时
   * 必须按此顺序生成（与实时流事件到达顺序一致），否则重建后 tool 全部
   * 堆在 text 之前，出现「工具全上、文本下、委派末」的分层。
   */
  orderedParts?: Array<
    // T9-B.4 UPC（add-only）：text 补 id/messageID、reasoning 补 messageID、
    // tool 补 partID/messageID（B.3 桥侧 _project_message 供给；旧核缺失 → undefined →
    // kernelMessagesToPersisted 走 legacy 派生，行为恒等于现状）
    | { kind: 'text'; text: string; id?: string; messageID?: string }
    | { kind: 'reasoning'; id?: string; messageID?: string; text: string; time?: { start?: number; end?: number } }
    | {
        kind: 'tool'
        id: string
        partID?: string
        messageID?: string
        name?: string
        /** F20 批3 D-1（2026-10-12，add-only）：核 ToolPart.metadata 透传（TaskTool 写
         *  sessionId=子核id / parentSessionId=父核id，opencode task.ts:184-194）——
         *  settleFromParentTaskPart 父侧权威守卫的映射键。旧核/旧桥缺失 → undefined
         *  （行为等于现状）。变更档：20261012_模块0_F20子会话委派态修复批.md */
        metadata?: Record<string, unknown>
        state?: {
          status?: string
          input?: Record<string, unknown>
          content?: unknown
          error?: { message?: string }
      }
    }
  >
  /**
   * 2026-12-09：核历史 assistant 消息的 token 用量（桥 `_project_message` 已投影 `proj.tokens`）。
   * add-only：旧桥/旧核缺失 → undefined（行为不变）。
   */
  tokens?: {
    input?: number
    output?: number
    reasoning?: number
    cache?: { read?: number; write?: number }
  }
}

/** fetchKernelSessionMessages 拉取失败原因（供封装层区分「内核不可达」与「无对应 session」）。 */
export interface KernelMessageFetchErrorInfo {
  kind: 'http' | 'network'
  status?: number
  message?: string
  /**
   * 2026-11-28（Stage0 历史不加载）：桥把内核「会话不存在」的 404 包装成 502
   * （KernelConnectionError，body 内含 `EUREKA_SESSION_NOT_FOUND` / `HTTP 404`）。
   * 该标记 = 映射指针指向的核会话已消亡（死指针），与临时 5xx 区分。
   */
  sessionGone?: boolean
}

export interface KernelMessageFetchOptions {
  /** 失败回调；默认不传时行为与现状一致：吞错返回 []。 */
  onError?: (info: KernelMessageFetchErrorInfo) => void
  /**
   * P2 投影鲁棒化（2026-12-10）：历史响应顶层 `projectionSeq` 回读（= 桥 history 顶层
   * `projectionSeq`；P1 未落地时由单条 `seq` 最大值派生）。缺失（不可判定）→ 不回调
   * （消费方按 legacy 不阻断处理）。
   */
  onProjectionSeq?: (seq: number) => void
}

/**
 * 从 opencode 核拉取会话历史（GET /api/session/:kernelSessionId/message，V2 投影端点，经桥接）。
 * 返回时间正序的纯文本记录。opencode 是消息唯一真相源。
 * S3a Task 7（2026-08-14）：U0 契约 1.1.0 后 message 端点入桥接，不再直连核
 * （见 .trae/documents/20260813_S3a_U0契约扩展.md）。
 */
export async function fetchKernelSessionMessages(
  kernelSessionId: string,
  options?: KernelMessageFetchOptions
): Promise<KernelMessageRecord[]> {
  if (!kernelSessionId) return []

  try {
    const response = await eurekaLocalFetch(`${resolveBridgeBaseUrl()}/api/session/${kernelSessionId}/message`, {
      signal: AbortSignal.timeout(KERNEL_HTTP_TIMEOUT_MS)
    })
    if (!response.ok) {
      // 2026-11-28（Stage0）：死指针的核会话不存在会被桥包装成 502（非 404）。
      // 读 body 识别内核 `EUREKA_SESSION_NOT_FOUND` / `HTTP 404` 语义，归入 session-gone；
      // 其余非 2xx（如真 500）维持 fetch-error。
      let sessionGone = response.status === 404
      let bodyText = ''
      if (!sessionGone) {
        try {
          bodyText = await response.text()
          if (bodyText.includes('EUREKA_SESSION_NOT_FOUND') || /HTTP 404\b/.test(bodyText)) {
            sessionGone = true
          }
        } catch {
          bodyText = ''
        }
      }
      logger.warn('Failed to fetch kernel session messages', {
        kernelSessionId,
        status: response.status,
        sessionGone
      })
      options?.onError?.({
        kind: 'http',
        status: response.status,
        sessionGone,
        message: bodyText ? bodyText.slice(0, 300) : `HTTP ${response.status}`
      })
      return []
    }

    const body = (await response.json()) as { data?: unknown[]; projectionSeq?: unknown }
    const raw = body?.data ?? []

    // 投影端点返回倒序（最新在前），转为时间正序；仅保留 user/assistant 消息
    const records = raw
      .map((m): KernelMessageRecord | null => {
        const record = (m ?? {}) as Record<string, any>
        const type = typeof record.type === 'string' ? record.type : ''
        if (type !== 'user' && type !== 'assistant') return null

        const textParts = Array.isArray(record.content)
          ? (record.content as Array<{ type?: string; text?: string }>).filter(
              (p) => p?.type === 'text' && typeof p?.text === 'string'
            )
          : []
        const text = typeof record.text === 'string' ? record.text : textParts.map((p) => p.text).join('\n')
        // 保留 tool part 供还原 ToolMessageBlock；仅当既无 text 也无 tool（纯 reasoning）时给占位
        const contentArr = Array.isArray(record.content) ? (record.content as Array<Record<string, any>>) : []
        // 按内核 content 原始顺序提取 text/tool part（保留交错顺序，供还原
        // block 顺序与实时流一致）。text parts 拼接为 r.text；tool parts 入
        // contentParts（向后兼容）+ orderedParts（保序）。
        const orderedParts: NonNullable<KernelMessageRecord['orderedParts']> = []
        let textPartsText = ''
        for (const p of contentArr) {
          if (p?.type === 'text' && typeof p?.text === 'string') {
            textPartsText += (textPartsText ? '\n' : '') + p.text
            orderedParts.push({
              kind: 'text',
              text: p.text,
              id: typeof p?.id === 'string' ? p.id : undefined,
              messageID: typeof p?.messageID === 'string' ? p.messageID : undefined
            })
          } else if (p?.type === 'reasoning' && typeof p?.text === 'string' && p.text) {
            // 2026-08-24（x8 根因）：reasoning part 不再丢弃——还原为思考块，
            // 否则纯推理期（如 v4-pro 前 28s 只有 reasoning）历史投影落成
            // 「[无文本输出]」占位气泡；与实时流 ThinkingEffect 形态对齐。
            // 2026-08-25：透传 part.time（start/end 毫秒）供思考块算真实时长，
            // 缺失时思考时间恒显示 0.1s（用户实测反馈）
            orderedParts.push({
              kind: 'reasoning',
              id: typeof p?.id === 'string' ? p.id : undefined,
              messageID: typeof p?.messageID === 'string' ? p.messageID : undefined,
              text: p.text,
              time:
                p?.time && typeof p.time === 'object'
                  ? {
                      start: typeof p.time.start === 'number' ? p.time.start : undefined,
                      end: typeof p.time.end === 'number' ? p.time.end : undefined
                    }
                  : undefined
            })
          } else if (p?.type === 'tool' && typeof p?.id === 'string') {
            orderedParts.push({
              kind: 'tool',
              id: p.id,
              partID: typeof p?.partID === 'string' ? p.partID : undefined,
              messageID: typeof p?.messageID === 'string' ? p.messageID : undefined,
              name: typeof p?.name === 'string' ? p.name : undefined,
              // F20 批3 D-1（add-only）：核 ToolPart.metadata（桥 _project_message 透传）
              // ——TaskTool 写 sessionId=子核id，父侧权威守卫映射键；缺失 → undefined。
              metadata:
                p?.metadata && typeof p.metadata === 'object' && !Array.isArray(p.metadata)
                  ? (p.metadata as Record<string, unknown>)
                  : undefined,
              state:
                p?.state && typeof p.state === 'object'
                  ? {
                      status: typeof p.state?.status === 'string' ? p.state.status : undefined,
                      input:
                        p.state?.input !== null && typeof p.state?.input === 'object' && !Array.isArray(p.state?.input)
                          ? (p.state.input as Record<string, unknown>)
                          : undefined,
                      content: p.state?.content,
                      error:
                        p.state?.error !== null && typeof p.state?.error === 'object'
                          ? { message: typeof p.state?.error?.message === 'string' ? p.state.error.message : undefined }
                          : undefined
                    }
                  : undefined
            })
          }
        }
        // 保留 tool part 供还原 ToolMessageBlock。
        // 2026-08-24（x9 人类反馈）：不再注入「[无文本输出]」占位——运行中快照会
        // 捕到「assistant:[] / 仅 step-start」的 mid-flight 消息（实证：回合前 ~1.5s
        // 处于该形态），人类中止也会永久留下无内容消息；占位气泡体验被明确否决。
        // 空消息不产出任何块，由渲染层空气泡抑制（groupHasVisibleContent）整组跳过。
        const toolParts = orderedParts.filter((p) => p.kind === 'tool') as NonNullable<
          KernelMessageRecord['contentParts']
        >
        const created = (record?.time as { created?: number } | undefined)?.created
        const kernelModel = (record?.model as { id?: unknown } | undefined)?.id
        // 2026-12-09：核历史 usage → tokens 透传（桥已投影 proj.tokens；缺失不写）
        const rawTokens = record?.tokens
        const tokens =
          rawTokens && typeof rawTokens === 'object' && !Array.isArray(rawTokens)
            ? (rawTokens as KernelMessageRecord['tokens'])
            : undefined

        return {
          id: typeof record.id === 'string' ? record.id : '',
          type,
          text,
          createdAt: typeof created === 'number' ? created : 0,
          seq: typeof record.seq === 'number' && Number.isFinite(record.seq) ? record.seq : undefined,
          modelId: typeof kernelModel === 'string' ? kernelModel : undefined,
          contentParts: toolParts,
          orderedParts,
          tokens
        }
      })
      .filter((r): r is KernelMessageRecord => r !== null)
      .reverse()

    // P2（2026-12-10）：projectionSeq 权威序——桥 history 顶层 `projectionSeq`（P1）优先；
    // 缺失时由单条 `seq` 最大值派生（BP-2 单页 additive 补 seq）。均不可得 → 不回调
    // （消费方按 legacy 不阻断处理，版本门降级）。
    const topLevelSeq =
      typeof body?.projectionSeq === 'number' && Number.isFinite(body.projectionSeq) && body.projectionSeq >= 0
        ? body.projectionSeq
        : undefined
    let derivedSeq: number | undefined
    for (const r of records) {
      if (typeof r.seq === 'number' && (derivedSeq === undefined || r.seq > derivedSeq)) derivedSeq = r.seq
    }
    const projectionSeq = topLevelSeq ?? derivedSeq
    if (projectionSeq !== undefined) options?.onProjectionSeq?.(projectionSeq)
    return records
  } catch (error) {
    logger.warn('Failed to fetch kernel session messages', {
      kernelSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    options?.onError?.({
      kind: 'network',
      message: error instanceof Error ? error.message : String(error)
    })
    return []
  }
}

/**
 * 2026-12-11 上下文小水杯：读取核会话压缩纪元（只读桥 `/api/session/:sid/compaction`）。
 * fail-soft：不可达 / 非 2xx / 坏 JSON → 无纪元信号（不阻断历史）。
 */
export interface KernelCompactionInfo {
  lastCompactedSeq: number | null
  lastCompactedAt: number | null
  hasAppliedCompaction: boolean
}

export async function fetchKernelCompactionInfo(kernelSessionId: string): Promise<KernelCompactionInfo> {
  const empty: KernelCompactionInfo = { lastCompactedSeq: null, lastCompactedAt: null, hasAppliedCompaction: false }
  if (!kernelSessionId) return empty
  try {
    const response = await eurekaLocalFetch(`${resolveBridgeBaseUrl()}/api/session/${kernelSessionId}/compaction`, {
      signal: AbortSignal.timeout(KERNEL_HTTP_TIMEOUT_MS)
    })
    if (!response.ok) return empty
    const body = (await response.json()) as {
      operation?: { upto_seq?: unknown; updated_at_ms?: unknown } | null
      has_applied_compaction?: unknown
    }
    const operation = body?.operation
    const seq =
      typeof operation?.upto_seq === 'number' &&
      Number.isFinite(operation.upto_seq) &&
      operation.upto_seq >= 0
        ? operation.upto_seq
        : null
    const at =
      typeof operation?.updated_at_ms === 'number' &&
      Number.isFinite(operation.updated_at_ms) &&
      operation.updated_at_ms > 0
        ? operation.updated_at_ms
        : null
    return {
      lastCompactedSeq: seq,
      lastCompactedAt: at,
      hasAppliedCompaction: body?.has_applied_compaction === true
    }
  } catch {
    return empty
  }
}

// ===== E3 止血（2026-09-27，T9-B.2）：GetHistory 三值信封 ==========================
// 「取不到」（unavailable）与「确认空」（confirmed-empty）在类型层可分——修前裸数组
// 出口（断点 B-6：ipc.ts:315 映射缺失 return [] / :1869-1879 异常静默 return []）使
// 渲染侧 REPLACE 把失败误当真空清空本地。消费方 = AgentMessageDataSource.fetchMessages。
// 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md
export type GetHistoryUnavailableReason =
  | 'mapping-missing'
  | 'kernel-unreachable'
  | 'fetch-error'
  | 'ipc-error'
  | 'session-gone'

export interface GetHistoryResult {
  status: 'ok' | 'confirmed-empty' | 'unavailable'
  /** status != 'ok' 时恒为 [] */
  messages: AgentPersistedMessage[]
  reason?: GetHistoryUnavailableReason
  /**
   * D2 辅（F20 Wave2 Track M，2026-10-12）：核 fetch 成功分支注入的运行态信号
   * （probe busy === true ? true；idle/unknown ? false，不假 busy）。ok 分支恒在场；
   * 非 ok 分支不注入（消费方按 undefined 视为无信号，不判运行）。
   */
  running?: boolean
  /**
   * P2 投影鲁棒化（2026-12-10）：本快照的权威投影版本 = 核 per-aggregate 事件 `seq`
   * （message 级；= 桥 history 顶层 `projectionSeq`，缺失时由单条 `seq` 最大值派生）。
   * 渲染侧单调版本门据此丢弃旧快照、对同/新版本做差集归约。不可判定（P1 未落地/旧桥）
   * → 缺省（消费方按 legacy 不阻断处理）。
   */
  projectionSeq?: number
  /**
   * 2026-12-11 上下文小水杯：解析出的核会话 id（confirmed-empty/ok 分支可下发；供渲染层
   * 订阅实时压缩状态）。additive optional，旧消费方忽略。
   */
  kernelSessionId?: string
  /** 2026-12-11：最近一次压缩边界 seq（= 核 `operation.upto_seq`；null/缺省 = 不可判定）。 */
  lastCompactedSeq?: number | null
  /** 2026-12-11：最近一次压缩完成时间（ms；seq 缺失时的时间戳兜底）。 */
  lastCompactedAt?: number | null
  /** 2026-12-11：后端报告历史已压缩（边界可能不可判定）。 */
  hasAppliedCompaction?: boolean
}

/**
 * 构造 GetHistory 三值信封（ipc.ts AgentMessage_GetHistory handler 委托本函数）：
 * - 映射缺失 → unavailable / mapping-missing（E23 后语义收窄为「真丢失」两形态：
 *   无 sessions 行；或行存在但本地曾有对话而映射指针空）；
 * - E23 两态分离（2026-09-29）：行存在 + 映射指针空 + 本地 session_messages 无行
 *   = 新会话（核会话尚未诞生，核侧必然无历史，不发核 fetch）→ confirmed-empty——
 *   修前此形态被并入 mapping-missing，导致全新会话误显「会话映射缺失」banner；
 * - 核拉取失败 → unavailable：network 类（核不可达）→ kernel-unreachable；HTTP 404
 *   （核会话已不存在，如跨重启存活的 agent_session_id 死指针）→ session-gone；其余
 *   HTTP 非 2xx（如 500）→ fetch-error
 *   （沿 fetchKernelSessionMessages 既有 options.onError 通道上浮，不再静默吞为 []）；
 * - 映射在 + 核应答正常 + records 为空 → confirmed-empty（唯此形态允许下游清空本地）；
 * - 正常有记录 → ok。
 * 变更档：.trae/documents/20260929_模块0_E23新建会话误报两态分离.md
 */
/**
 * F-5（2026-10-07，B6-3d，变更档 20261007_模块0_F20B63d主进程修复.md §2.1）：
 * 主进程侧「本会话已有交换」证据（纯内存零 IO）——confirmed-empty 保守化的第三判据。
 * 背景：agent 会话消息 memory-only（不写 session_messages）? E23 判据
 * 「无本地消息」对活跃交换恒真——映射指针未写就绪的竞态窗内活跃会话被误判
 * brand-new ? confirmed-empty ? REPLACE 清活跃 store（B6-3b §2.3-1：点击后
 * 0.8s 清 3 块 ? 停止面空转）。
 *   ① sessionRelay 节点在场（父表 sessions 或子表 childRelays）= 该会话已创建核会话：
 *      registerSessionRelay / registerChildRelay 在核会话诞生即注册，**先于**映射指针
 *      持久化（经 init chunk → 渲染层 onSessionUpdate → IPC 回写，跨进程往返）——
 *      正是竞态窗的判别信号；
 *   ② 森林后代在场 = 曾发生委派（必非新会话；belt-and-braces，未知根返回空结构不抛错）。
 * 判据不可用（异常）= 无证据（fail 到 E23 原语义侧，不扩大保守面）。
 */
function hasMainProcessExchangeEvidence(cherrySessionId: string): boolean {
  try {
    if (sessionRelay.findByCherryId(cherrySessionId)) return true
    const layered = sessionRelay.layeredDelegation(cherrySessionId)
    return layered.byDepth.slice(1).some((nodes) => nodes.length > 0)
  } catch {
    return false
  }
}

export async function getAgentSessionHistoryEnvelope(sessionId: string): Promise<GetHistoryResult> {
  const mapping = await sessionService.getKernelSessionMapping(sessionId)
  // W3b 在飞源 fallback（2026-10-12，变更档 20261012_模块0_F20RT在飞映射补腿批.md）：
  // 持久映射缺席/指针空（首回合在飞窗——persistAgentSessionId 回合末回写，w3_live 实证
  // map_at_close=None）? sessionRelay 在飞寻址兜底；命中时**行为对齐持久映射命中**（走下方
  // fetch 路径，三值语义 ok/confirmed-empty/unavailable 不变）；agentId 取 relay 注册值
  // （register 于核会话诞生即携带 agent_id，:990）。
  const inFlight = !mapping?.agentSessionId ? sessionRelay.findActiveByCherryId(sessionId) : null
  if (inFlight) {
    logger.info('GetHistory: mapping not persisted but active turn in flight → in-flight source (W3b)', {
      sessionId,
      kernelSessionId: inFlight.kernelSessionId
    })
  }
  if (!mapping && !inFlight) {
    // 真丢失①：sessions 表无该行（行被删 / sessionId 错）——映射真丢失。
    logger.info('GetHistory: no session row (mapping truly missing)', { sessionId, mapping })
    return { status: 'unavailable', messages: [], reason: 'mapping-missing' }
  }
  if (!mapping?.agentSessionId && !inFlight) {
    // E23 两态分离：行存在但映射指针空，按「本地是否曾有过对话」分流——
    // - 新会话：从未建立核会话（session_messages 无行）→ confirmed-empty（不发核
    //   fetch：核会话 id 尚未诞生，核侧必然无历史；confirmed-empty 允许下游 REPLACE，
    //   本地本就无消息，幂等无害，且不触发 unavailable banner）；
    // - 真丢失②：本地曾有对话（persistExchange 逐回合写入 session_messages）而映射
    //   指针空 → 维持 mapping-missing（渲染侧禁 REPLACE + banner 显式提示）。
    const hasLocalHistory = await sessionService.hasLocalSessionMessages(sessionId)
    if (!hasLocalHistory) {
      // F-5（2026-10-07，B6-3d）：「无本地消息」对 agent 会话恒真（memory-only）——
      // 不再单独作为「新会话」证据。主进程侧活跃交换证据在场（relay 节点 / 森林后代，
      // 见 hasMainProcessExchangeEvidence）? 映射指针空 = 跨进程回写竞态而非「核会话
      // 未诞生」? 保守 withheld（不 REPLACE——阻断 B6-3b §2.3-1 点击后 0.8s 清活跃块
      // 链的主进程源头；映射随后写就绪即恢复 ok）。
      if (hasMainProcessExchangeEvidence(sessionId)) {
        logger.warn(
          'GetHistory: mapping not ready but exchange evidence present → confirmed-empty withheld (F-5 conservative)',
          { sessionId }
        )
        return { status: 'unavailable', messages: [], reason: 'mapping-missing' }
      }
      logger.info('GetHistory: brand-new session (row exists, no mapping, no local messages) → confirmed-empty', {
        sessionId
      })
      return { status: 'confirmed-empty', messages: [] }
    }
    logger.warn('GetHistory: local history exists but kernel mapping lost', { sessionId, mapping })
    return { status: 'unavailable', messages: [], reason: 'mapping-missing' }
  }

  const resolvedKernelSessionId = mapping?.agentSessionId || inFlight!.kernelSessionId
  const resolvedAgentId = mapping?.agentId || inFlight!.agentId

  let fetchError: KernelMessageFetchErrorInfo | null = null
  // P2（2026-12-10）：投影版本（快照水位）——由 fetch 回读桥顶层/派生；不可得 → undefined。
  let projectionSeq: number | undefined
  const records = await fetchKernelSessionMessages(resolvedKernelSessionId, {
    onError: (info) => {
      fetchError = info
    },
    onProjectionSeq: (seq) => {
      projectionSeq = seq
    }
  })
  if (fetchError) {
    const info = fetchError as KernelMessageFetchErrorInfo
    logger.warn('GetHistory: kernel fetch failed', { sessionId, kind: info.kind, status: info.status })
    // 404 语义分离（历史不加载根因）：agents.db.sessions.agent_session_id 是跨重启存活的
    // 死指针，指向内核已不存在的会话 ? 桥 GET /message 回 404。404 = 核会话已不存在
    // （session-gone），与 500/网络错误（fetch-error/kernel-unreachable）分开归类。
    let reason: GetHistoryUnavailableReason
    if (info.kind === 'network') {
      reason = 'kernel-unreachable'
    } else if (info.sessionGone === true || info.status === 404) {
      reason = 'session-gone'
    } else {
      reason = 'fetch-error'
    }
    return { status: 'unavailable', messages: [], reason }
  }
  if (records.length === 0) {
    logger.info('GetHistory: confirmed empty', { sessionId, agentSessionId: resolvedKernelSessionId })
    // P2：真空也带版本（INV-2：旧真空不清新内容）——版本可得则透传，否则缺省。
    return {
      status: 'confirmed-empty',
      messages: [],
      ...(projectionSeq !== undefined ? { projectionSeq } : {}),
      kernelSessionId: resolvedKernelSessionId
    }
  }

  // D1（F20 Wave2 Track M，2026-10-12）：核 busy 真相 probe——在飞回合不再投影为终态。
  // 仅 records 非空的 ok 路径调（confirmed-empty 短路在前，零 probe）；结果双用
  // （lastTurnInFlight 传映射、running 注入信封——不双查）；'unknown' ? fail-open
  // 维持 success（与既有三值信封保守语义一致，不假 busy）。
  const kernelBusy = await probeKernelBusyNearRealTime(resolvedKernelSessionId)
  const lastTurnInFlight = kernelBusy === true

  const persisted = kernelMessagesToPersisted(records, resolvedAgentId, sessionId, { lastTurnInFlight })
  // 2026-12-11 上下文小水杯：压缩纪元（只读、fail-soft；不可达 → 无纪元信号）。
  const compaction = await fetchKernelCompactionInfo(resolvedKernelSessionId)
  logger.info('GetHistory: persisted converted', { sessionId, persistedCount: persisted.length })
  return {
    status: 'ok',
    messages: persisted,
    running: lastTurnInFlight,
    ...(projectionSeq !== undefined ? { projectionSeq } : {}),
    kernelSessionId: resolvedKernelSessionId,
    lastCompactedSeq: compaction.lastCompactedSeq,
    lastCompactedAt: compaction.lastCompactedAt,
    hasAppliedCompaction: compaction.hasAppliedCompaction
  }
}

/**
 * T9-B.4 UPC：历史构造器块键派生——身份在场（flag ON 且 part 字段齐备）时经 L1
 * deriveBlockId 单点派生；身份缺失（旧核/异常记录）或 L1 契约拒绝 → legacy 公式
 * 逐字节不变（per-part fail-open，A-3c diff=0 判据）。
 */
function deriveHistoryBlockId(
  part: NonNullable<KernelMessageRecord['orderedParts']>[number],
  legacyId: string
): string {
  if (!isUpcHistoryProjectionEnabled()) return legacyId
  try {
    if (part.kind === 'text' && part.id && part.messageID) {
      return deriveBlockId({ id: part.id, messageID: part.messageID, type: 'text' })
    }
    if (part.kind === 'reasoning' && part.id && part.messageID) {
      return deriveBlockId({ id: part.id, messageID: part.messageID, type: 'reasoning' })
    }
    if (part.kind === 'tool' && part.partID && part.messageID && part.id) {
      // B-12 归一：orderedParts tool 分支 id=callID（既有口径），L1 键以 callID 派生
      return deriveBlockId({ id: part.partID, messageID: part.messageID, type: 'tool', callID: part.id })
    }
    return legacyId
  } catch (error) {
    if (error instanceof ProjectionContractError) {
      // wave-2A（2026-12-10）：身份缺失/旧记录的**设计内** legacy 回退（per-part fail-open），
      // 非失败——降到 debug 去噪，保留可观测。
      logger.debug('UPC history block key derivation rejected, fallback to legacy', {
        code: error.code,
        kind: part.kind,
        legacyId
      })
      return legacyId
    }
    throw error
  }
}

/** T9-B.4 UPC：回合消息键单点化（公式与 legacy `round_<r.id>` 恒等；契约拒绝 → legacy）。 */
function deriveHistoryTurnId(recordId: string): string {
  const legacyId = `round_${recordId}`
  if (!isUpcHistoryProjectionEnabled()) return legacyId
  try {
    return deriveTurnMessageId(recordId)
  } catch (error) {
    if (error instanceof ProjectionContractError) {
      logger.debug('UPC history turn id derivation rejected, fallback to legacy', { code: error.code, recordId })
      return legacyId
    }
    throw error
  }
}

/**
 * 把 opencode 历史记录转换为渲染层可用的 AgentPersistedMessage。
 *
 * 工具调用回合的 assistant 消息还原为 ToolMessageBlock（渲染层 ToolBlockGroup
 * 显示工具卡片），文本 part 还原为 main_text；与实时流（AiSdkToChunkAdapter）
 * 的展示形态一致。
 *
 * S2-b 粒度对齐：内核历史是「每个 step 一条 assistant 消息」（reasoning/text/tool
 * 分条），而实时流是一个回合一条 assistant 消息（含全部块）。若逐条还原，渲染层
 * 会把一个回合显示成 N 条独立「对话」（每次工具调用一条）、折叠失效。因此把
 * 两条 user 消息之间的连续 assistant 消息**合并为一条** Cherry Message（blocks
 * 顺序拼接、messageId 归一化为合并后消息 id），与实时流展示形态一致。
 */
function kernelTokensToUsage(tokens: KernelMessageRecord['tokens']): Record<string, unknown> | undefined {
  if (!tokens) return undefined
  const input = typeof tokens.input === 'number' && Number.isFinite(tokens.input) ? tokens.input : undefined
  const output = typeof tokens.output === 'number' && Number.isFinite(tokens.output) ? tokens.output : undefined
  if (input == null && output == null) return undefined
  const usage: Record<string, unknown> = {
    prompt_tokens: input ?? 0,
    completion_tokens: output ?? 0,
    total_tokens: (input ?? 0) + (output ?? 0)
  }
  if (typeof tokens.reasoning === 'number' && Number.isFinite(tokens.reasoning)) {
    usage.thoughts_tokens = tokens.reasoning
  }
  const details: Record<string, number> = {}
  if (typeof tokens.cache?.read === 'number' && Number.isFinite(tokens.cache.read)) {
    details.cached_tokens = tokens.cache.read
  }
  if (typeof tokens.cache?.write === 'number' && Number.isFinite(tokens.cache.write)) {
    details.cache_creation_input_tokens = tokens.cache.write
  }
  if (Object.keys(details).length > 0) usage.prompt_tokens_details = details
  return usage
}

export function kernelMessagesToPersisted(
  records: KernelMessageRecord[],
  agentId: string,
  sessionId: string,
  /**
   * D1（F20 Wave2 Track M，2026-10-12）：运行态选项——`lastTurnInFlight=true` 且尾回合
   * assistant 存在（最后一条 user 之后有 ≥1 条 assistant record）? 尾回合合并消息
   * status='processing'（仅回合级一处置换，块级 status 零触碰）；非尾回合恒 'success'；
   * busy 但无尾 assistant ? 无操作。纯函数：运行态由调用方（envelope probe）求值传入。
   */
  options?: { lastTurnInFlight?: boolean }
): AgentPersistedMessage[] {
  const topicId = `agent-session:${sessionId}`
  const result: AgentPersistedMessage[] = []

  // 当前正在累积的 assistant 回合（合并目标）
  let currentAssistantId: string | null = null
  let currentAssistant: Record<string, unknown> | null = null
  let accumulatedBlocks: Array<Record<string, unknown>> = []
  // P2（2026-12-10，INV-4/INV-5）：当前回合开跑 user 的 message_id（run opener）= turnId。
  let currentTurnId: string | null = null

  const flushAssistant = (): void => {
    if (currentAssistant && currentAssistantId) {
      result.push({ message: currentAssistant, blocks: accumulatedBlocks } as unknown as AgentPersistedMessage)
    }
    currentAssistantId = null
    currentAssistant = null
    accumulatedBlocks = []
  }

  for (const r of records) {
    const createdAt = new Date(r.createdAt).toISOString()
    const blockIds: string[] = []
    const blocks: Array<Record<string, unknown>> = []

    // 按内核 content 原始顺序生成 blocks（text/tool 交错，与实时流一致）：
    // 内核 content 实际顺序为 [text, tool, text, tool...]（如"第N步已完成"文本在
    // webfetch 工具之前），若固定 tool→text 重建会出现「工具全上、文本下」分层。
    const orderedParts = r.orderedParts
    let textIndex = 0
    if (orderedParts && orderedParts.length > 0) {
      for (const part of orderedParts) {
        if (part.kind === 'reasoning') {
          // reasoning part → thinking block（2026-08-24）：与实时流 ThinkingEffect
          // 渲染对齐；纯推理期不再落「[无文本输出]」占位气泡。
          // 2026-08-25：真实思考时长（part.time end-start，毫秒）；缺失回退 0
          const thinkingMillsec =
            part.time?.start != null && part.time?.end != null ? Math.max(0, part.time.end - part.time.start) : 0
          const thinkingBlockId = deriveHistoryBlockId(part, `blk_thinking_${part.id ?? `${r.id}_r${textIndex}`}`)
          blockIds.push(thinkingBlockId)
          blocks.push({
            id: thinkingBlockId,
            messageId: r.id,
            type: 'thinking',
            createdAt,
            status: 'success',
            content: part.text,
            thinking_millsec: thinkingMillsec
          })
        } else if (part.kind === 'tool') {
          // tool part → ToolMessageBlock（与渲染层 createToolBlock 结构对齐）
          const toolBlockId = deriveHistoryBlockId(part, `blk_tool_${part.id}`)
          const isError = part.state?.status === 'error'
          // F20 批3 D-2（2026-10-12）：非终态保真——kernel 四态不再坍缩二态：
          // error ? error；pending/running ? block.status='processing'（renderer
          // MessageBlockStatus union 无 'running'，取现有非终态值——消费面
          // isCompletedBlockStatus 判非终态 ?）+ rawMcpToolResponse.status='running'
          // （数据面保真——MCPToolResponseStatus 同缺 'running'，但消费面安全：
          // isCompletedStatus 非终态 ? / getEffectiveStatus 透传 ? / 状态指示器
          // 无 case 返回 null 不崩 ?）；completed/缺失 ? 终态（快照已完成场景
          // 语义不变——kernel 完成后原地更新）。变更档：20261012_模块0_F20子会话委派态修复批.md
          const isNonTerminal = part.state?.status === 'pending' || part.state?.status === 'running'
          blockIds.push(toolBlockId)
          blocks.push({
            id: toolBlockId,
            messageId: r.id,
            type: 'tool',
            createdAt,
            status: isError ? 'error' : isNonTerminal ? 'processing' : 'success',
            toolId: part.id,
            toolName: part.name,
            arguments: part.state?.input,
            content: part.state?.content,
            error: part.state?.error?.message ? { message: part.state.error.message } : undefined,
            // 渲染层 MessageTools 依赖 metadata.rawMcpToolResponse，且 MessageTool.ChooseTool
            // 以 tool.type==='provider' 放行普通工具到 MessageAgentTools（AgentToolsType 命中
            // 专属卡片如 EditTool，否则 UnknownToolRenderer 兜底卡片）——构造该结构以还原
            // 工具调用框，与实时流展示形态一致。
            metadata: {
              rawMcpToolResponse: {
                id: part.id,
                tool: { name: part.name ?? 'Tool', type: 'provider' },
                arguments: part.state?.input,
                // 2026-12-10：question 非终态保真为 'pending'（渲染层 AskUserQuestionCard
                // 以 'pending' 判待答；普通工具仍 'running'）。变更档：
                // 20261210_模块0_question历史回填待答态修复.md
                status: isError ? 'error' : isNonTerminal ? (part.name === 'question' ? 'pending' : 'running') : 'done',
                response: part.state?.content,
                toolCallId: part.id
              }
            }
          })
        } else {
          // text part → main_text block（一条消息可能有多个 text part，legacy id 带序号；
          // T9-B.4 UPC：身份在场时经 L1 派生 blk_text_<part.id>，序号计数仅 legacy 路径推进）
          const legacyTextId = `blk_${r.id}_t${textIndex}`
          const blockId = deriveHistoryBlockId(part, legacyTextId)
          if (blockId === legacyTextId) textIndex++
          blockIds.push(blockId)
          blocks.push({ id: blockId, messageId: r.id, type: 'main_text', createdAt, status: 'success', content: part.text })
        }
      }
    } else {
      // 兜底（无 orderedParts）：tool parts + 顶层 text
      for (const part of r.contentParts ?? []) {
        if (part.type !== 'tool' || !part.id) continue
        const toolBlockId = `blk_tool_${part.id}`
        const isError = part.state?.status === 'error'
        // F20 批3 D-2：兜底分支同构（非终态保真，口径同主分支——见上方 D-2 注释）
        const isNonTerminal = part.state?.status === 'pending' || part.state?.status === 'running'
        blockIds.push(toolBlockId)
        blocks.push({
          id: toolBlockId,
          messageId: r.id,
          type: 'tool',
          createdAt,
          status: isError ? 'error' : isNonTerminal ? 'processing' : 'success',
          toolId: part.id,
          toolName: part.name,
          arguments: part.state?.input,
          content: part.state?.content,
          error: part.state?.error?.message ? { message: part.state.error.message } : undefined,
          metadata: {
            rawMcpToolResponse: {
              id: part.id,
              tool: { name: part.name ?? 'Tool', type: 'provider' },
              arguments: part.state?.input,
              // 2026-12-10：兜底分支同构——question 非终态保真为 'pending'。变更档：
              // 20261210_模块0_question历史回填待答态修复.md
              status: isError ? 'error' : isNonTerminal ? (part.name === 'question' ? 'pending' : 'running') : 'done',
              response: part.state?.content,
              toolCallId: part.id
            }
          }
        })
      }
      if (r.text) {
        const blockId = `blk_${r.id}`
        blockIds.push(blockId)
        blocks.push({ id: blockId, messageId: r.id, type: 'main_text', createdAt, status: 'success', content: r.text })
      }
    }

    // 无任何可渲染 part 的空消息（mid-flight 快照、人类中止残留）不再产出占位块
    // （2026-08-24 x9：「[无文本输出]」「[无内容]」占位被人类否决）——零块消息由
    // 渲染层空气泡抑制（groupHasVisibleContent）整组跳过，下轮快照填入后自然出现。

    if (r.type === 'user') {
      flushAssistant()
      // P2（INV-4/INV-5）：user 即本回合 run opener → 其 message_id 作后续 assistant 回合的 turnId。
      currentTurnId = r.id
      result.push({
        message: {
          id: r.id,
          role: 'user',
          assistantId: agentId,
          topicId,
          createdAt,
          status: 'success',
          modelId: r.modelId,
          blocks: blockIds,
          turnId: r.id,
          ...(typeof r.seq === 'number' ? { seq: r.seq } : {})
        },
        blocks
      } as unknown as AgentPersistedMessage)
    } else {
      // assistant：合并到当前回合（同一回合 = 两条 user 消息之间）
      if (!currentAssistant) {
        currentAssistantId = deriveHistoryTurnId(r.id)
        currentAssistant = {
          id: currentAssistantId,
          role: 'assistant',
          assistantId: agentId,
          topicId,
          createdAt, // 回合首条的时间
          status: 'success',
          // 带上模型 id，渲染层 MessageHeader 据此显示模型头像（getModelLogoById）
          modelId: r.modelId,
          blocks: [],
          // P2（INV-5）：显式回合身份 = 回合开跑 user 的 message_id；无 user（历史残缺）
          // 不写（渲染层回退「相邻 assistant」兼容启发式，不承重）。
          ...(currentTurnId ? { turnId: currentTurnId } : {})
        }
      }
      const turnUsage = kernelTokensToUsage(r.tokens)
      if (turnUsage) {
        currentAssistant!.usage = turnUsage
        // 2026-12-11 小水杯：用量归属模型取「提供 tokens 的那条记录」（分母按消息模型），
        // 避免合并回合用首条 assistant 的 modelId 与末条 usage 错配。
        if (typeof r.modelId === 'string' && r.modelId) currentAssistant!.modelId = r.modelId
      }
      // P2（INV-2 单条单调序）：合并回合的 seq = 各 assistant 记录 seq 最大值（版本门 per-entity 用）。
      if (typeof r.seq === 'number') {
        const prevSeq = typeof currentAssistant!.seq === 'number' ? (currentAssistant!.seq as number) : undefined
        currentAssistant!.seq = prevSeq === undefined ? r.seq : Math.max(prevSeq, r.seq)
      }
      // 归一化 block.messageId：合并后所有块归属当前回合消息（渲染层
      // resolveMessageTopicId 据此反查 topic，避免落库时 topicId 解析失败）
      for (const b of blocks) {
        b.messageId = currentAssistantId!
      }
      ;(currentAssistant!.blocks as string[]).push(...blockIds)
      accumulatedBlocks.push(...blocks)
    }
  }
  flushAssistant()

  // D1（F20 Wave2 Track M）：尾回合 in-flight 置换——用现有回合判定结构（两条 user 之间
  // 的 assistant 合并）找尾回合：最后一条 user record 之后有 ≥1 条 assistant record 时，
  // 尾段合并消息 = result 中最后一条 assistant（flush 顺序保证）；仅置该回合的
  // message.status（:2487 创建时的 'success' 的条件化等价置换），块级 status 不动。
  if (options?.lastTurnInFlight) {
    let lastUserIdx = -1
    for (let i = records.length - 1; i >= 0; i--) {
      if (records[i]!.type === 'user') {
        lastUserIdx = i
        break
      }
    }
    const hasTrailingAssistant = records.some((r, i) => r.type === 'assistant' && i > lastUserIdx)
    if (hasTrailingAssistant) {
      for (let i = result.length - 1; i >= 0; i--) {
        const m = result[i]!.message as { role?: string; status?: string }
        if (m.role === 'assistant') {
          m.status = 'processing'
          break
        }
      }
    }
  }

  return result
}

// ---- 2026-08-25 子会话实时流（④r5 用户实测：gn-004 运行期完全失去实时感） ----------
//
// 背景：子会话视图此前唯一更新通道是 1s REST 轮询全量快照——粒度粗、思考时长字段
// 缺失、无流式追加，观感是「思考与语言突然冒出来」。核侧每个 PartUpdated 事件都会
// 实时落库并经全局 /event 流广播（projector 无节流），桥接 /api/event 端点透传
// 全部会话事件，因此子会话具备与主会话同等的 token 级实时数据源。
//
// 本组函数为子会话（治理委派：gn004/homura/geass）提供与主会话同构的 SSE 增量
// 通道：复用同一桥接订阅端点与 TYPE_MAPPERS 事件映射，按 childSessionId 过滤后
// 经监听器转发到渲染层。渲染层在「查看未收口子会话」期间启动本流并暂停 1s 轮询
// （SSE 更新更细更及时），收口/离开视图时停止。

export type SubagentStreamChunk = ChildSessionStreamChunk

/** 解析单帧 SSE 为事件 dict，供子会话协调器使用。 */
function decodeSubagentSseFrame(frame: string): KernelEvent | undefined {
  if (!frame.trim()) return undefined
  const dataLines: string[] = []
  for (const line of frame.split(/\r?\n/)) {
    if (line.startsWith('data:')) {
      dataLines.push(line.slice('data:'.length).trimStart())
    }
  }
  if (dataLines.length === 0) return undefined
  try {
    const parsed = JSON.parse(dataLines.join('\n')) as unknown
    return parsed !== null && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as KernelEvent)
      : undefined
  } catch {
    return undefined
  }
}

/**
 * W1b（2026-12-15）：terminal-bearing 事件识别（协调器终态判定统一入口）。
 * - 原生 `session.terminal`；
 * - compat/terminal-bearing `session.idle`（`terminal` 对象或 `terminal_confirmed:true` 载荷）；
 * - 旧式普通 `session.idle`（无 terminal 载荷）**不**在此列（仅唤醒信号，非终态证据）。
 * 返回终止原因串（可能为空串；缺失不猜测）。
 */
function terminalLifecycleEventOf(event: KernelEvent): { reason: string } | null {
  // 加固 M08：合成早投影（canonical status / legacy idle）不是真实终态证据（对齐 isTurnComplete:3522-3527）
  if (isSyntheticTerminalProjection(event)) return null
  if (event.type === 'session.terminal') return { reason: terminalReasonOfEvent(event) }
  if (event.type === 'session.idle') {
    const terminalBearing =
      mirrorTerminalEventOf(event) !== null || fieldOf(event, 'terminal_confirmed') === true
    if (terminalBearing) return { reason: terminalReasonOfEvent(event) }
  }
  return null
}

/** 加固 M08：原生 terminal pump 合成早投影（先于 durable 文本/真实终态到达，不得据以 settle）。 */
function isSyntheticTerminalProjection(event: KernelEvent): boolean {
  return (
    (event.type === 'session.idle' && fieldOf(event, 'legacy') === true) ||
    (event.type === 'session.status' && fieldOf(event, 'canonical') === true)
  )
}

/** 子会话回合终态判定（镜像类内 isTurnComplete：step.ended finish≠tool-calls / step.failed / status idle / terminal-bearing）。 */
function isSubagentTurnComplete(event: KernelEvent, childSessionId: string): boolean {
  const eventSessionId = asString(fieldOf(event, 'sessionID'))
  if (eventSessionId && eventSessionId !== childSessionId) return false
  if (event.type === 'session.next.step.ended') {
    return asString(fieldOf(event, 'finish')) !== 'tool-calls'
  }
  if (event.type === 'session.next.step.failed') return true
  if (event.type === 'session.status') {
    // 加固 M08：canonical 合成 status 不据此 settle（durable 终态由 session.terminal/非合成 idle 承载）
    if (fieldOf(event, 'canonical') === true) return false
    return asString(fieldOf(event, 'status')) === 'idle'
  }
  if (terminalLifecycleEventOf(event) !== null) return true
  return false
}

/** 子会话回合失败终态（step.failed / finish='error' / terminal 非 completed）——区别于正常结束，供 coordinator 区分 succeeded/failed。 */
function isSubagentTurnFailed(event: KernelEvent, childSessionId: string): boolean {
  const eventSessionId = asString(fieldOf(event, 'sessionID'))
  if (eventSessionId && eventSessionId !== childSessionId) return false
  if (event.type === 'session.next.step.failed') return true
  if (event.type === 'session.next.step.ended') {
    return asString(fieldOf(event, 'finish')) === 'error'
  }
  const terminal = terminalLifecycleEventOf(event)
  if (terminal) {
    const reason = terminal.reason.trim().toLowerCase()
    // W1b：interrupted / failed / 未知原因一律不当作 successful completed（fail-closed）
    return !(reason === 'completed' || reason === 'done' || reason === 'succeeded' || reason === 'success')
  }
  return false
}

/**
 * C1（2026-12-15）：子会话 terminal-bearing 事件 canonical 终态分类（协调器接线）。
 * - 仅 terminal-bearing（session.terminal / terminal-bearing session.idle）触发；其余返回 null（走旧 isTurnFailed/成功语义）；
 * - interrupted 显式 canonical 三态在场（`terminal_resumable` / terminal payload `resumable` / axes）：
 *     true  -> interrupted（2026-12-17 人类裁决「改 Cherry C1」：已中断·可续非运行态，不得保持
 *              running / 不等待自动续跑；协调器投影 unknown，不冒充 succeeded/failed/cancelled）；
 *     null  -> interrupted（可续性不可判定，非运行态；不猜 true/false）；
 *     false -> cancelled（永久不可续/用户显式 stop；对齐 SubagentState cancelled ↔ interrupted(resumable=false)）；
 * - legacy 无 canonical 三态字段 -> 返回 null（旧 isTurnFailed 走 failed(error)，不冒充 succeeded）。
 */
function classifySubagentTurnTerminal(
  event: KernelEvent,
  childSessionId: string
): ChildTerminalClassification | null {
  const eventSessionId = asString(fieldOf(event, 'sessionID'))
  if (eventSessionId && eventSessionId !== childSessionId) return null
  const terminal = terminalLifecycleEventOf(event)
  if (!terminal) return null
  const reason = terminal.reason.trim().toLowerCase()
  if (reason === 'completed' || reason === 'done' || reason === 'succeeded' || reason === 'success') {
    return { kind: 'settle', state: 'succeeded' }
  }
  if (
    reason === 'failed' ||
    reason === 'error' ||
    reason.startsWith('error') ||
    reason.startsWith('model_') ||
    terminalErrorCodeOf(event) != null
  ) {
    return { kind: 'settle', state: 'failed', reason: 'error' }
  }
  if (
    reason === 'interrupted' ||
    reason === 'cancelled' ||
    reason === 'canceled' ||
    reason === 'human_aborted'
  ) {
    const explicit = terminalResumableExplicitOfEvent(event)
    if (!explicit.present) return null
    if (explicit.value === true) {
      return { kind: 'interrupted', resumable: true, why: 'interrupted-resumable' }
    }
    if (explicit.value === false) return { kind: 'settle', state: 'cancelled', cause: 'human_terminated' }
    return { kind: 'interrupted', resumable: null, why: 'interrupted-resumable-unknown' }
  }
  // 未知原因：交旧 isTurnFailed（非 completed 一律 failed(error)），不在此猜测成功。
  return null
}

/** 主进程单条常驻 SSE 订阅 + 内存 Map 分发（2026-08-25 方案C 传输层）。
 *  F14d/SB8·F-1（D7/O-1b）：`bridgeBaseUrl` 传**惰性 getter**（`() => resolveBridgeBaseUrl()`）——
 *  不得在模块顶层 import 期把桥 base URL 烤死为字符串；每次建连经 getter 重取当前实际口，
 *  口变化（桥崩重启 F-5 / B1 顺延）后自然收敛；getter 抛 typed error 由 GES catch 记日志 + 重连。 */
export const globalEventStream = new GlobalEventStream<KernelEvent>({
  bridgeBaseUrl: () => resolveBridgeBaseUrl(),
  decodeFrame: decodeSubagentSseFrame,
  getSessionId: (event) => asString(fieldOf(event, 'sessionID')),
  // F17 R5 / M1（2026-10-06）：连接态边沿（断/回）→ 全局总线频道（'$global'）——
  // 主进程内即时信号经 sessionStreamIpc 透传渲染层（恢复协调器触发源；A1）。
  // 边沿语义见 GlobalEventStream.setConnected（仅状态变化触发）。
  onConnectionChange: (connected, atMs) => {
    sessionStreamBus.publish(GLOBAL_STREAM_CHANNEL, {
      sessionId: GLOBAL_STREAM_CHANNEL,
      agentId: '',
      type: 'connection-state',
      connection: { connected, atMs }
    })
    // F20 W2 / O11(i)：连接断 ? busy mirror 失权威（断窗可能丢 session.status 事件）
    // ? 置 not-ready，强制下次 probe 回退 coalesced 并重播种（T-13：断窗不据旧态判 idle）。
    onKernelStreamConnectionChange(connected)
  }
})

export const childSessionCoordinator = new ChildSessionCoordinator<KernelEvent>({
  subscribe: (sessionId, listener) => globalEventStream.subscribe(sessionId, listener),
  getSessionId: (event) => asString(fieldOf(event, 'sessionID')),
  isTurnComplete: isSubagentTurnComplete,
  isTurnFailed: isSubagentTurnFailed,
  classifyTerminal: classifySubagentTurnTerminal,
  mapEvent: mapToTextStreamPart,
  onListenerError: (childSessionId, error) => {
    logger.warn('subagent chunk listener error', {
      childSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
})

// ---- F-L/F-M 常驻 relay（2026-08-30，变更文档 20260830_模块0 §9）------------------
// 模块级单例：EurekaAgentService 按 invoke 实例化（SessionMessageService 注册表
// new），relay 必须在进程级单例上才能跨 invoke 存活。设计：核消息库为唯一权威
// 持久层，主进程零载荷——只做「事件→bus 转发 + 无订阅者置 dirty」，不缓冲载荷、
// 不接管 turn 生命周期（仍归 subscribeTurn）。
function isKernelTurnComplete(event: KernelEvent, kernelSessionId: string): boolean {
  const eventSessionId = asString(fieldOf(event, 'sessionID'))
  if (eventSessionId && eventSessionId !== kernelSessionId) return false
  if (event.type === 'session.next.step.ended') return asString(fieldOf(event, 'finish')) !== 'tool-calls'
  if (event.type === 'session.next.step.failed') return true
  if (event.type === 'session.status') return asString(fieldOf(event, 'status')) === 'idle'
  return false
}

class SessionRelay {
  /** 已知会话表：kernelSessionId → Cherry 寻址（cherryId 为 bus/渲染层频道键）。 */
  private readonly sessions = new Map<string, { cherryId: string; agentId: string }>()
  /** 常驻 listener 注销句柄（幂等注册防重）。 */
  private readonly unsubscribers = new Map<string, () => void>()
  /** 活动 turn 集合：turn 内事件由 per-turn listener 处理，relay 跳过防双发。 */
  private readonly activeTurns = new Set<string>()
  /** F19 R4c（2026-10-06）：活动 turn 上下文——发射器（热扫 live 帧经 turn 流直达渲染层，
   * 与 turn 事件同 assistant 消息）+ 起点毫秒（接缝判定 isRestoredSubagentStart 输入）。 */
  private readonly turnContexts = new Map<string, { emitter?: (chunk: unknown) => void; startedAt?: number }>
  /** 已建流桥的 child（防 subagent-start 重入导致 coordinator 重复订阅/双发）。 */
  private readonly bridgedChildren = new Set<string>()
  /** W1b：已广播 resumed run-started 的最后去重键（`epoch\0runId`，按 child；含 runId 防同 epoch 吞）。 */
  private readonly childResumedRunKey = new Map<string, string>()
  /** W1b 收口：per-child 当前已处理 running 的 run epoch（同 run 重复 busy/retry 不刷屏）。 */
  private readonly childRunningEpoch = new Map<string, number>()
  /** W1b 收口 GAP-4：per-child 当前 run 身份（resumed/事件 runId 跟踪；terminal 帧 additive 输出源）。 */
  private readonly childCurrentRunId = new Map<string, string>()
  /** W1b 收口 GAP-2：本进程新鲜 spawn（已有常规 subagent-start）；restore/backfill 的既有 child 不入集。 */
  private readonly childFreshSpawn = new Set<string>()
  /** 加固 M03（2026-12-15）：per-child 已观测 terminal 事件序号（任意 terminal 观测递增；restore 迟到探针仲裁）。 */
  private readonly childTerminalObservationSeq = new Map<string, number>()
  /** dirty 标记：事件到达时 bus 无订阅者（无人观看）→ 置脏，供视图打开时快照重拉。 */
  private readonly dirty = new Set<string>()

  // ---- f14 SB3 / E55：层级递归（森林 + 子会话常驻订阅） ----
  /** 会话森林权威（I3.1~I3.4；depth/rootId/ancestors 派生，§5.6 信封注入）。 */
  private readonly forest = new SubagentForest()
  /** kernelSessionId → cherry 寻址（子会话，递归消费 subagent-start；不参与流转发防双发）。 */
  private readonly childRelays = new Map<string, { cherryId: string; agentId: string }>()
  /** kernelSessionId → cherryId（父解析用；由 parentId 直接决定，不依赖 relay 在场）。 */
  private readonly kernelToCherry = new Map<string, string>()

  markTurnActive(kernelSessionId: string, emitter?: (chunk: unknown) => void, startedAt?: number): void {
    this.activeTurns.add(kernelSessionId)
    if (emitter || typeof startedAt === 'number') {
      this.turnContexts.set(kernelSessionId, { emitter, startedAt })
    }
  }

  markTurnInactive(kernelSessionId: string): void {
    this.activeTurns.delete(kernelSessionId)
    this.turnContexts.delete(kernelSessionId)
  }

  /** F19 R4c：活动 turn 发射器（热扫 live 帧与 turn 流同 assistant 消息；无 ? null）。 */
  getTurnEmitter(kernelSessionId: string): ((chunk: unknown) => void) | null {
    return this.turnContexts.get(kernelSessionId)?.emitter ?? null
  }

  /** F19 R4c：活动 turn 起点毫秒（接缝判定输入；无 ? null）。 */
  getTurnStartMs(kernelSessionId: string): number | null {
    return this.turnContexts.get(kernelSessionId)?.startedAt ?? null
  }

  /** S4.5 T14（E17 门控状态源）：主会话活跃 turn 全集（invoke 进行中 = 运行中）。 */
  listActiveKernelSessionIds(): string[] {
    return [...this.activeTurns]
  }

  isDirty(cherryId: string): boolean {
    return this.dirty.has(cherryId)
  }

  clearDirty(cherryId: string): void {
    this.dirty.delete(cherryId)
  }

  /** T9-C.2 B2（2026-09-27）：已知会话表只读访问（回填器父 relay 判定用，add-only）。 */
  getRelay(kernelSessionId: string): { cherryId: string; agentId: string } | null {
    return this.sessions.get(kernelSessionId) ?? null
  }

  /** F19 R4a（2026-10-06）：按 cherry id 反查寻址（订阅补产帧 agentId 取值；未登记 ? null）。 */
  findByCherryId(cherryId: string): { cherryId: string; agentId: string } | null {
    for (const relay of this.sessions.values()) {
      if (relay.cherryId === cherryId) return relay
    }
    for (const relay of this.childRelays.values()) {
      if (relay.cherryId === cherryId) return relay
    }
    return null
  }

  /**
   * W3b（2026-10-12，变更档 20261012_模块0_F20RT在飞映射补腿批.md）：按 cherry id 查**在飞
   * turn** 的核会话寻址（sessions ∩ activeTurns——GUI invoke 主路径的本进程 O(1) 内存真相）。
   * 生命周期证据：register 于核会话诞生（runInvocation :990，先于 init chunk 经渲染层回写的
   * 持久映射——:968-972 竞态窗即本方法的目标窗）；activeTurns 由 markTurnActive/Inactive
   * （:1398/:1452）与 turn 生命周期同界 ? 命中即「该 cherry 会话本进程有在飞回合」。
   * 用途：getSessionRunningState / getAgentSessionHistoryEnvelope 的在飞窗 fallback。
   * 覆盖界定：仅本进程 GUI invoke 驱动的回合（桥接直驱回合不经 relay 登记——由持久映射 +
   * probe 腿覆盖，现状不动）。
   */
  findActiveByCherryId(cherryId: string): { kernelSessionId: string; agentId: string } | null {
    for (const [kernelSessionId, relay] of this.sessions) {
      if (relay.cherryId === cherryId && this.activeTurns.has(kernelSessionId)) {
        return { kernelSessionId, agentId: relay.agentId }
      }
    }
    return null
  }

  /** T9-C.2 B2（2026-09-27）：子会话已建流桥（= 已呈现）只读判定（回填差集幂等键）。 */
  hasBridgedChild(childKernelSessionId: string): boolean {
    return this.bridgedChildren.has(childKernelSessionId)
  }

  /** T9-C.2 B2（2026-09-27）：回填器无订阅者置脏入口（P3-3 同构语义，add-only）。 */
  markDirty(cherryId: string): void {
    this.dirty.add(cherryId)
  }

  /** W1b 收口 GAP-2：标记本进程新鲜 spawn（已有常规 subagent-start）；首次 busy 不重复发 resumed。 */
  markChildFreshSpawn(childCherryId: string): void {
    if (childCherryId) this.childFreshSpawn.add(childCherryId)
  }

  /** W1b 收口 GAP-4：跟踪/更新 per-child 当前 run 身份（无值时不臆造）。 */
  setChildCurrentRunId(childCherryId: string, runId: string | null | undefined): void {
    if (!childCherryId) return
    const normalized = typeof runId === 'string' ? runId.trim() : ''
    if (normalized) this.childCurrentRunId.set(childCherryId, normalized)
  }

  /** W1b 收口 GAP-4：读取 per-child 当前 run 身份（未跟踪 → null）。 */
  getChildCurrentRunId(childCherryId: string): string | null {
    return this.childCurrentRunId.get(childCherryId) ?? null
  }

  /** 加固 M03：记录该 child 观测到 terminal 事件（任意 reason；供 restore 迟到探针判定过期）。 */
  noteChildTerminalObserved(childCherryId: string): void {
    if (!childCherryId) return
    this.childTerminalObservationSeq.set(childCherryId, (this.childTerminalObservationSeq.get(childCherryId) ?? 0) + 1)
  }

  /** 加固 M03：读取 per-child terminal 观测序号（单调递增；未观测过 → 0）。 */
  getChildTerminalObservationSeq(childCherryId: string): number {
    return this.childTerminalObservationSeq.get(childCherryId) ?? 0
  }

  /** P4-1（S4.5 T10.5，2026-09-02）：按 Cherry 会话 id 注销 relay 条目——deleteSession
   * 链路调用，消除幽灵父消费广播（勘察隐患 H1：全类无 unregister，已删会话 listener
   * 仍消费广播/具现 subagent-start/置脏——F-Q 双父土壤）。幂等：未注册返回 false。
   * 范围界定：仅注销父会话条目（sessions/unsubscribers/activeTurns/dirty）；child
   * 流桥（bridgedChildren/childSessionCoordinator）不在本注销范围（登记范围外，见
   * 变更文档 20260902_模块0_P4进程内存态恢复语义.md §5）。 */
  unregisterByCherryId(cherryId: string): boolean {
    let removed = false
    for (const [kernelSessionId, relay] of this.sessions) {
      if (relay.cherryId !== cherryId) continue
      const unsubscribe = this.unsubscribers.get(kernelSessionId)
      if (unsubscribe) {
        unsubscribe()
        this.unsubscribers.delete(kernelSessionId)
      }
      this.sessions.delete(kernelSessionId)
      this.activeTurns.delete(kernelSessionId)
      removed = true
    }
    this.dirty.delete(cherryId)
    return removed
  }

  /** 注册会话常驻 relay（幂等）。turn 结束后 listener 仍存活：推送续跑与后台
   *  子会话事件经 bus 转发给渲染层；无人观看时置 dirty。 */
  register(kernelSessionId: string, cherryId: string, agentId: string): void {
    this.sessions.set(kernelSessionId, { cherryId, agentId })
    this.kernelToCherry.set(kernelSessionId, cherryId)
    // E55：invoke 主会话为森林根（depth=0）；幂等（重复 register 不重建节点）
    if (!this.forest.has(cherryId)) this.forest.register({ id: cherryId, parentId: null })
    if (this.unsubscribers.has(kernelSessionId)) return
    const unsubscribe = globalEventStream.subscribe(kernelSessionId, (event) => {
      // turn 内事件由 per-turn listener（subscribeTurn）处理——relay 跳过防双发
      if (this.activeTurns.has(kernelSessionId)) {
        probeEvent('relay', 'SKIPPED(active-turn)', event, kernelSessionId) // probe-20260914
        return
      }
      probeEvent('relay', 'delivered', event, kernelSessionId) // probe-20260914
      // F-L：subagent-start 全局处理，不再要求活动 turn（治理管道经桥接直接拉起
      // 的 Homura/GN-004 会话在主 turn 结束后才 spawn 的场景）
      if (event.type === 'subagent-start') {
        void this.handleSubagentStart(event, kernelSessionId).catch((error) => {
          logger.error('Eureka relay handleSubagentStart failed', {
            kernelSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        })
        return
      }
      const relay = this.sessions.get(kernelSessionId)
      if (!relay) return
      // S4.5 T6：U6 结构化人机信号（turn 外到达，如 B8 升级通知）——构造
      // eureka-u6-signal part 推 bus + 无订阅者置 dirty（与 relay 既有 chunk
      // 转发语义一致）；不进 mapToTextStreamPart（未知类型返回 null）。
      if (event.type === U6_SIGNAL_EVENT_TYPE) {
        const u6Part = buildU6SignalPart(event)
        if (u6Part) {
          sessionStreamBus.publish(relay.cherryId, {
            sessionId: relay.cherryId,
            agentId: relay.agentId,
            type: 'chunk',
            chunk: u6Part as unknown as TextStreamPart<Record<string, any>>
          })
          // P3-3（S4.5 T9/F-N）：false→true 边沿置位——已脏不重复 add
          if (!sessionStreamBus.hasSubscribers(relay.cherryId) && !this.dirty.has(relay.cherryId)) {
            this.dirty.add(relay.cherryId)
          }
        }
        return
      }
      const part = mapToTextStreamPart(event)
      if (part) {
        sessionStreamBus.publish(relay.cherryId, { sessionId: relay.cherryId, agentId: relay.agentId, type: 'chunk', chunk: part })
        // P3-3（S4.5 T9/F-N）：false→true 边沿置位——已脏不重复 add
        if (!sessionStreamBus.hasSubscribers(relay.cherryId) && !this.dirty.has(relay.cherryId)) {
          this.dirty.add(relay.cherryId)
        }
      }
      // 推送续跑的回合终态：发 complete 关闭渲染层流（与 subscribeTurn 的 finish 同语义）
      if (isKernelTurnComplete(event, kernelSessionId)) {
        sessionStreamBus.publish(relay.cherryId, { sessionId: relay.cherryId, agentId: relay.agentId, type: 'complete' })
        // F2（2026-09-04 kernel 回合可见性）：turn 外终态帧**无条件置脏**——
        // 原 P3-3 语义「有订阅者=已送达」被「观看中渲染层 exchangeDone 守卫丢弃」
        // 形态击穿（④-c r5 活测：批准后的治理回传观看中不可见、切换会话走本地
        // 缓存也不可见）。终态置脏 → 下次视图打开核快照回填补齐（含 user 侧注入
        // 消息），快照幂等，P3-1 计数标量保证收敛。边沿置位防重复 add 保留。
        if (!this.dirty.has(relay.cherryId)) {
          this.dirty.add(relay.cherryId)
        }
      }
    })
    this.unsubscribers.set(kernelSessionId, unsubscribe)
  }

  // ---- f14 SB3 / E55：全链递归辅助（任意 depth 的 subagent-start 均登记） ----

  /** 父 relay 解析：由 kernelSessionId → cherryId 直接决定（不依赖 relay 在场）。
   * F19 R4c：改 public（回填/热扫路径与 relay 处理共用全链父解析——sessions ∪ childRelays
   * ∪ kernelToCherry，任意 depth 子会话的父均可解）。 */
  resolveParentRelay(kernelSessionId: string): { cherryId: string; agentId: string } | null {
    const direct = this.sessions.get(kernelSessionId) ?? this.childRelays.get(kernelSessionId)
    if (direct) return direct
    const cherryId = this.kernelToCherry.get(kernelSessionId)
    return cherryId ? { cherryId, agentId: 'eureka' } : null
  }

  /**
   * 注册子会话常驻订阅（**全链递归**）：子会话自身的核事件中，仅消费 `subagent-start`
   * （? 孙会话 start 可被其父即该子会话的 relay 消费，任意 depth 均登记）；其余事件交回
   * 既有 `ChildSessionCoordinator`（防流转发双发）。幂等。
   */
  registerChildRelay(
    childKernelSessionId: string,
    childCherryId: string,
    agentId: string,
    parentCherryId: string
  ): void {
    if (!childKernelSessionId || !childCherryId) return
    this.kernelToCherry.set(childKernelSessionId, childCherryId)
    // §4.3 会话登记：归属由 parentId 直接决定（不依赖「父是否有 relay」）
    if (!this.forest.has(childCherryId)) {
      this.forest.register({ id: childCherryId, parentId: parentCherryId })
    }
    if (this.childRelays.has(childKernelSessionId)) return
    this.childRelays.set(childKernelSessionId, { cherryId: childCherryId, agentId })
    const unsubscribe = globalEventStream.subscribe(childKernelSessionId, (event) => {
      // 仅递归消费 subagent-start（孙会话登记）；其余事件走下方自然终态观测 / 新 run 观测。
      if (event.type === 'subagent-start') {
        void this.handleSubagentStart(event, childKernelSessionId).catch((error) => {
          logger.error('Eureka child relay handleSubagentStart failed', {
            childKernelSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        })
        return
      }
      // A2 回修（2026-12-10 round 2）：新 run 证据 → bump epoch。同 run 内 natural 与
      // stop/cascade 落同一 epoch（first-wins 恰一帧）；新 run 放行再发。
      //  - session.created：新会话/新 run。
      //  - session.status busy/retry：仅当该 child 已 latch 过终态（上一 run 已结束）才视为新 run；
      //    本 run 内 busy 不动 epoch（防同 completion 的 idle+terminal 被 mid-run busy 拆成两 run）。
      if (event.type === 'session.created') {
        const createdRunId = runIdOfKernelEvent(event)
        const createdEpoch = childTerminalRunEpoch.get(childCherryId) ?? 0
        const createdLatchedCurrent = emittedChildTerminalFrames.get(childCherryId) === `epoch:${createdEpoch}`
        const trackedCreatedRunId = this.childCurrentRunId.get(childCherryId)
        // 加固 M01：终态后重复/迟到 session.created（同 run_id 健）不得误开新 run
        if (createdLatchedCurrent && createdRunId && trackedCreatedRunId && createdRunId === trackedCreatedRunId) {
          return
        }
        bumpChildTerminalRunEpoch(childCherryId)
        if (createdRunId) this.childCurrentRunId.set(childCherryId, createdRunId)
        return
      }
      if (event.type === 'session.status') {
        const status = asString(fieldOf(event, 'status'))
        if (status === 'busy' || status === 'retry') {
          // W1b 收口 GAP-2：busy/retry 视为新 run 的两种情形：
          //  ① 前一 run 已终态（latch 仍属当前 epoch）⇒ bump 新 run；
          //  ② 非新鲜 spawn（restore/既有 child；无 latch）且本 epoch 尚未处理过 running
          //     ⇒ 新进程重启/restore 后迟到 resume 也必须发 resumed。
          // fresh spawn 首 busy 不重复发；同 run 重复 busy/retry 由 running epoch / 去重键挡住。
          const eventRunId = runIdOfKernelEvent(event)
          const latchedToken = emittedChildTerminalFrames.get(childCherryId)
          const currentEpoch = childTerminalRunEpoch.get(childCherryId) ?? 0
          const latchedCurrent = latchedToken === `epoch:${currentEpoch}`
          const isFreshSpawn = this.childFreshSpawn.has(childCherryId)
          const runningSeenForEpoch = this.childRunningEpoch.get(childCherryId) === currentEpoch
          const trackedRunId = this.childCurrentRunId.get(childCherryId)
          // 加固 M01：终态后旧 run（同 run_id）busy 重放 = 旧帧重放，不是新 run（不 bump/不 publish）
          const duplicateLatchedRun =
            latchedCurrent && eventRunId !== null && trackedRunId !== null && eventRunId === trackedRunId
          const opensNewRun = !duplicateLatchedRun && (latchedCurrent || (!isFreshSpawn && !runningSeenForEpoch))
          // 加固 M07 / ADV-3：busy/retry 上可得 run 身份仅在确认新 run、无既有跟踪或同 run 重复时更新；
          // 迟到旧 run busy（eventRunId !== 当前跟踪）不得覆写新 run 身份（防 restore-running rs2 被旧 rs1 污染）。
          if (eventRunId && (opensNewRun || !trackedRunId || trackedRunId === eventRunId)) {
            this.childCurrentRunId.set(childCherryId, eventRunId)
          }
          if (opensNewRun) {
            bumpChildTerminalRunEpoch(childCherryId)
            const epoch = childTerminalRunEpoch.get(childCherryId) ?? 0
            this.publishChildRunResumed({
              childCherryId,
              childKernelSessionId,
              parentCherryId,
              agentId,
              epoch,
              runId: eventRunId
            })
            // resume 新 run：流桥已建但 coordinator 订阅已随上轮终态清理 ⇒ 重新 attach（幂等）
            if (this.bridgedChildren.has(childKernelSessionId)) {
              this.startChildStreamBridge(childKernelSessionId, childCherryId, agentId)
            }
          }
        }
        return
      }
      // A1（2026-12-10 运行态幂等修复）：自然完成/自然失败的**权威终态帧**——此前 stop/cascade
      // 之外无任何发射点 ⇒ 自然完成的 child registry 停在 running/settling（UI 卡「进行中」）。
      // 仅在子会话常驻 relay（本订阅，已具 childCherryId + parentCherryId）观测核终态事件，
      // 对自然 reason 单点补发 cause='natural-settle'，路由呈现父频道；停止语义在此不发。
      // 幂等：emitChildTerminalFrame 的 child+runToken（run epoch）键兜底 natural 与 stop/cascade 去重。
      const terminalEvent = mirrorTerminalEventOf(event)
      if (!terminalEvent) return
      // 加固 M03：任意 terminal 观测递增序号（restore 迟到 running 探针据此丢弃过期响应）
      this.noteChildTerminalObserved(childCherryId)
      const natural = naturalSettleTerminalOf(terminalEvent.terminalReason)
      if (!natural) return
      const terminalRunId = runIdOfKernelEvent(event)
      if (terminalRunId) this.childCurrentRunId.set(childCherryId, terminalRunId)
      emitChildTerminalFrame({
        childSessionId: childCherryId,
        childKernelSessionId,
        terminal: natural.terminal,
        ...(natural.reason ? { reason: natural.reason } : {}),
        cause: 'natural-settle',
        fallbackChannelId: parentCherryId,
        ...(terminalRunId ? { runId: terminalRunId } : {})
      })
    })
    this.unsubscribers.set(childKernelSessionId, unsubscribe)
  }

  /** IV3 森林快照（供门控/呈现数据源/证据；depth/rootId/ancestors 派生）。 */
  treeDoc(): ForestDoc {
    return this.forest.toDoc()
  }

  /** 森林不变量 fail-loud（门控边界调用；有孤儿/环/深度不一致即抛）。 */
  assertTreeValid(): void {
    this.forest.assertValid()
  }

  /** §5.6 宿主侧信封自动注入（agent 零填写）。 */
  envelopeFor(cherryId: string): Envelope {
    return this.forest.injectEnvelope(cherryId)
  }

  /** §5.5 越权控制守卫（fail-loud + 审计）。 */
  assertCanControl(actorCherryId: string, targetCherryId: string): void {
    this.forest.assertCanControl(actorCherryId, targetCherryId)
  }

  /** §5.5 越权查阅守卫（fail-loud + 审计）。 */
  assertCanObserve(actorCherryId: string, targetCherryId: string): void {
    this.forest.assertCanObserve(actorCherryId, targetCherryId)
  }

  /** §5.5 是否祖先（只读，不审计）——供上层做软判定。 */
  isAncestorOf(actorCherryId: string, targetCherryId: string): boolean {
    return this.forest.isAncestorOf(actorCherryId, targetCherryId)
  }

  /** §5.5 派发者派生：target 的直接父（未登记 ? null）。 */
  parentOf(cherryId: string): string | null {
    return this.forest.has(cherryId) ? this.forest.toTreeNode(cherryId).parentId : null
  }

  /** §5.5（f14 SB4b / O1 修复）：target 是否已登记（执行侧闸门「未登记 ? 显式审计跳过」判据）。 */
  hasNode(cherryId: string): boolean {
    return this.forest.has(cherryId)
  }

  /** §5.5（f14 SB4b / O1 修复）：森林越权求值审计只读快照（证据面；审计由 assertCan* 落账）。 */
  auditLog(): AuditEntry[] {
    return this.forest.auditLog()
  }

  /** §4.2 契约升级：按 depth 分层的子树（呈现数据源递归）。 */
  layeredDelegation(rootCherryId: string) {
    return this.forest.toDelegationLayered(rootCherryId)
  }

  /**
   * wave-5（2026-12-10，变更档 20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md）：
   * 本进程**已知** root 后代核会话 id（森林 depth≥1，**零网络**）。供 turn watchdog 的
   * 父等待树级活动豁免使用：registry 优先，避免每窗触发核树探测重网络；空数组表示本进程
   * 未登记任何后代（调用方可回退核 `/children` 派生，做权威兜底）。
   */
  listDescendantKernelSessionIds(rootKernelSessionId: string): string[] {
    if (!rootKernelSessionId) return []
    const rootRelay = this.sessions.get(rootKernelSessionId) ?? this.childRelays.get(rootKernelSessionId)
    const rootCherryId = rootRelay?.cherryId ?? this.kernelToCherry.get(rootKernelSessionId) ?? null
    if (!rootCherryId || !this.forest.has(rootCherryId)) return []
    // cherry id → 核 id 反查（sessions ∪ childRelays ∪ kernelToCherry；首见优先）
    const cherryToKernel = new Map<string, string>()
    for (const [kernelId, relay] of this.sessions) {
      if (!cherryToKernel.has(relay.cherryId)) cherryToKernel.set(relay.cherryId, kernelId)
    }
    for (const [kernelId, relay] of this.childRelays) {
      if (!cherryToKernel.has(relay.cherryId)) cherryToKernel.set(relay.cherryId, kernelId)
    }
    for (const [kernelId, cherryId] of this.kernelToCherry) {
      if (!cherryToKernel.has(cherryId)) cherryToKernel.set(cherryId, kernelId)
    }
    const layered = this.forest.toDelegationLayered(rootCherryId)
    const out: string[] = []
    for (const level of layered.byDepth.slice(1)) {
      for (const node of level) {
        const kernelId = cherryToKernel.get(node.id)
        if (kernelId) out.push(kernelId)
      }
    }
    return out
  }

  /**
   * F05-D10（2026-11-08）：settled 回合丢弃兜底入口。
   *
   * 供 turn-listener 在 `DROPPED(settled)` 分支调用——迟到/晚投的 subagent-start 即使
   * 无法再具现到已 settle 的回合，也**必须完成账本登记**，否则委派区永缺、DB 孩子
   * 不挂父（B03-D10）。复用 relay 幂等登记链；父不可解析/归属不符时与 relay 同款
   * fail-closed（不静默挂根、不伪造成员）。
   */
  reconcileSubagentStart(event: KernelEvent, parentKernelSessionId: string): Promise<void> {
    return this.handleSubagentStart(event, parentKernelSessionId).then(() => {
      // F05-D10：登记/补锚已落 DB，但 settled 后 renderer 多半已不在本会话总线订阅上
      // （subagent-start 帧可能 no-subscriber 丢弃、SUBAGENT_MANIFESTED 不发）? 委派区
      // 仍「暂无委派」。补一次会话列表变更广播，触发 renderer useChildSessions 幂等 BFS
      // reload（onSessionsListChanged 通道，60ms 去抖）——DB 权威行由此回填委派区。
      // 动态 import：sessionStreamIpc 反向 import 本模块，静态 import 会成 TDZ 环
      // （§4.8 零容忍）；调用期两模块均已求值，动态加载安全。
      const agentId = this.resolveParentRelay(parentKernelSessionId)?.agentId ?? null
      void import('./channels/sessionStreamIpc')
        .then((m) => m.broadcastSessionsListChanged(agentId))
        .catch((error) => {
          logger.warn('F05-D10 reconcile list-changed broadcast failed (non-fatal)', {
            error: error instanceof Error ? error.message : String(error)
          })
        })
    })
  }

  /** F-L：无活动 turn 时的 subagent-start 处理。登记 sessions 表 + 建立 child
   * 流桥；不发射委派块（无 invoke 流上下文）。父会话未知时记日志放弃。
   *
   * P1-2/P1-4（2026-09-01 事件归属寻址）：处理前先做归属校验——广播错归属事件
   * （owner != parentKernelSessionId）跳过 + debug；缺键（无 parentSessionId 且无
   * sessionID，旧事件/补投重放）具现 fail-closed：跳过登记/流桥 + warn 落盘，
   * 缺键事件永远不产生新实体行（透传类消费不受影响，见 mapSubagentFinish）。 */
  private async handleSubagentStart(event: KernelEvent, parentKernelSessionId: string): Promise<void> {
    const owner = subagentEventOwner(event)
    if (!owner) {
      logger.warn('Eureka relay subagent-start missing ownership keys, manifestation skipped (P1-4 fail-closed)', {
        eventType: asString(event.type),
        childSessionId: asString(fieldOf(event, 'childSessionId')),
        ref: asString(fieldOf(event, 'ref'))
      })
      return
    }
    if (owner !== parentKernelSessionId) {
      logger.debug('Eureka relay subagent-start ownership mismatch, skipped (P1-2)', {
        owner,
        parentKernelSessionId,
        eventType: asString(event.type)
      })
      return
    }
    // E55 §4.3 门控/登记：父由 parentId 链直接解析（不再要求「父必须有 relay」）。
    const relay = this.resolveParentRelay(parentKernelSessionId)
    if (!relay) {
      // I3.4 无孤儿：父不可解析 ? fail-loud + 标记 orphan（**不得静默挂根**）
      logger.error('Eureka relay subagent-start ORPHAN: parent unresolvable, manifestation skipped (I3.4 fail-loud)', {
        parentKernelSessionId,
        childKernelSessionId: asString(fieldOf(event, 'childSessionId')),
        ref: asString(fieldOf(event, 'ref'))
      })
      return
    }
    const childKernelSessionId = asString(fieldOf(event, 'childSessionId'))
    if (!childKernelSessionId) return
    const subagent = fieldOf(event, 'subagent')
    // f14 SB6 / E45：载荷缺失不冒充 Homura——空记录 + governanceType 显式 'unknown'（同 turn 路径）。
    const subagentRecord =
      subagent !== null && typeof subagent === 'object' ? (subagent as Record<string, unknown>) : {}
    // E5/T9-C.2（2026-09-27）：kind='task' 分流同 turn 内路径（task 参数化登记，
    // 防 Homura 误默认——桥侧合成器产出的普通 task 委派经 relay 消费时同形）。
    const isTaskKind = asString(subagentRecord.kind) === 'task'
    const governanceType = isTaskKind ? asString(subagentRecord.name, 'subagent') : asString(subagentRecord.name, 'unknown')
    const ref = asString(fieldOf(event, 'ref'))
    const task = asString(fieldOf(event, 'task'))
    // R9 T0 P-3（2026-10-27）：预委派 intent 帧——relay 路径与 turn 路径同位置、同条件
    // （仅 kind='task'；先于登记与 subagent-start），经父会话 bus 投递；登记失败时同法
    // publish cancel 后再上抛（不吞原错误、不静默消失）。
    const intent = isTaskKind
      ? buildSubagentIntentRawValue({
          childKernelSessionId,
          parentKernelSessionId,
          parentSessionId: relay.cherryId,
          ref,
          task,
          subagent: subagentRecord
        })
      : null
    if (intent) {
      sessionStreamBus.publish(relay.cherryId, {
        sessionId: relay.cherryId,
        agentId: relay.agentId,
        type: 'chunk',
        chunk: { type: 'raw', rawValue: intent } as unknown as TextStreamPart<Record<string, any>>
      })
      // 与 P3-3 同构：无订阅者边沿置脏（观看中帧经 bus 实时送达，无人观看置脏待回填）。
      if (!sessionStreamBus.hasSubscribers(relay.cherryId) && !this.dirty.has(relay.cherryId)) {
        this.dirty.add(relay.cherryId)
      }
    }
    // P0-4（2026-09-01 废除登记失败回退）：登记失败 = 显式失败关闭——异常直接
    // 上抛（调用方 void ...catch 记 error），软失败（返 null：父会话缺失）同样
    // 上抛；kernel id 不得冒充 cherry id 建流桥（键空间混用 → 子会话帧静默丢流）。
    let registered: string | null
    try {
      registered = await sessionService.registerChildSession(
        relay.cherryId,
        childKernelSessionId,
        governanceType,
        isTaskKind
          ? { kind: 'task', taskSummary: task || asString(subagentRecord.name), dispatchedAt: new Date().toISOString() }
          : undefined
      )
    } catch (error) {
      if (intent) {
        sessionStreamBus.publish(relay.cherryId, {
          sessionId: relay.cherryId,
          agentId: relay.agentId,
          type: 'chunk',
          chunk: {
            type: 'raw',
            rawValue: buildSubagentIntentCancelled(intent, 'register-failed')
          } as unknown as TextStreamPart<Record<string, any>>
        })
      }
      throw error
    }
    if (!registered) {
      if (intent) {
        sessionStreamBus.publish(relay.cherryId, {
          sessionId: relay.cherryId,
          agentId: relay.agentId,
          type: 'chunk',
          chunk: {
            type: 'raw',
            rawValue: buildSubagentIntentCancelled(intent, 'register-null')
          } as unknown as TextStreamPart<Record<string, any>>
        })
      }
      throw new Error(
        `relay registerChildSession returned null for child ${childKernelSessionId} (parent ${relay.cherryId} missing?), refusing kernel-id fallback (P0-4)`
      )
    }
    // E55 全链递归①会话登记：归属由 parentId 直接决定（老父 = 该 relay 的 cherryId）。
    if (!this.forest.has(registered)) {
      this.forest.register({ id: registered, parentId: relay.cherryId })
    }
    // W1b 收口 GAP-2：relay 路径的正常 subagent-start = 本进程新鲜 spawn（已有常规 start 帧），
    // 标记 fresh 使首次 busy 不重复发 resumed；restore/backfill 不标记。
    this.markChildFreshSpawn(registered)
    // E55 全链递归②事件登记：注册子会话常驻订阅 ? 孙会话（任意 depth）start 不再被丢弃。
    // §5.6 宿主侧层级（depth/rootId/ancestors）由森林按 parentId 链自动计算（`envelopeFor`/`treeDoc`，
    // 消费端 O(1) 查表解析）——**不内联进事件信封**（§2.5 原则2 + M1：帧字节数不得增长）。
    this.registerChildRelay(childKernelSessionId, registered, relay.agentId, relay.cherryId)
    this.startChildStreamBridge(childKernelSessionId, registered, relay.agentId)
    // F3（2026-09-04 治理子会话具现）：向父会话 bus 发射委派块 raw chunk——
    // 与 turn 内 handleSubagentStart 的 emitChunk 同构（④-c r5 活测：登记+流桥
    // 都做了但无 chunk，渲染层委派块/DelegatedRunningBar 无源，子会话零具现）。
    // raw 通道经 AiSdkToChunkAdapter 落 SubagentBlock（WRITING），收口由
    // subagent-finish / getGovernanceChildStatus 反查既有路径承担。
    // f14 SB4 / E56（§5.5 投递=observe）：向子会话投递前过执行侧闸门（actor = 派发者 relay.cherryId，
    // 共用 SB3 森林求值）；越权 ? 不投递 + 审计（不得静默越过）。
    const deliveryAuth = authorizeChildAction(relay.cherryId, registered, 'observe')
    if (!deliveryAuth.ok) {
      logger.error('§5.5 投递越权拒绝：跳过 subagent-start 投递', {
        actor: relay.cherryId,
        target: registered,
        reason: deliveryAuth.error.message
      })
      return
    }
    sessionStreamBus.publish(relay.cherryId, {
      sessionId: relay.cherryId,
      agentId: relay.agentId,
      type: 'chunk',
      chunk: {
        type: 'raw',
        rawValue: {
          type: 'subagent-start',
          subagent: subagentRecord,
          ref,
          childSessionId: registered,
          childKernelSessionId,
          parentSessionId: relay.cherryId,
          task
        }
      } as unknown as TextStreamPart<Record<string, any>>
    })
    // P3-3 同构：无订阅者边沿置脏（观看中帧经 bus 实时送达，无人观看置脏待回填）
    if (!sessionStreamBus.hasSubscribers(relay.cherryId) && !this.dirty.has(relay.cherryId)) {
      this.dirty.add(relay.cherryId)
    }
  }

  /**
   * W1b（2026-12-15）：正向 run-started（resume）广播——复用 raw chunk 通道发到直接父
   * cherry 会话频道。冻结载荷（与 renderer 叶逐字一致）：
   * `{type:'subagent-start', resumed:true, runId, childSessionId, childKernelSessionId, parentSessionId}`。
   * 按 (childCherryId, epoch, runId) 去重（GAP-9：同 epoch 下 runId 变化不被吞；同 run 不刷屏）；
   * 无订阅者置脏；同时跟踪 per-child 当前 runId（GAP-4 terminal 帧 additive 输出源）。
   */
  publishChildRunResumed(input: {
    childCherryId: string
    childKernelSessionId: string
    parentCherryId: string
    agentId: string
    epoch: number
    runId?: string | null
  }): boolean {
    const { childCherryId, childKernelSessionId, parentCherryId, agentId, epoch } = input
    if (!childCherryId || !parentCherryId) return false
    const explicitRunId = typeof input.runId === 'string' ? input.runId.trim() : ''
    const runId = explicitRunId || `epoch-${epoch}`
    const dedupeKey = `${epoch}\u0000${runId}`
    if (this.childResumedRunKey.get(childCherryId) === dedupeKey) return false
    this.childResumedRunKey.set(childCherryId, dedupeKey)
    this.childRunningEpoch.set(childCherryId, epoch)
    this.childCurrentRunId.set(childCherryId, runId)
    const rawValue = {
      type: 'subagent-start',
      resumed: true,
      runId,
      childSessionId: childCherryId,
      childKernelSessionId,
      parentSessionId: parentCherryId
    }
    sessionStreamBus.publish(parentCherryId, {
      sessionId: parentCherryId,
      agentId,
      type: 'chunk',
      chunk: { type: 'raw', rawValue } as unknown as TextStreamPart<Record<string, any>>
    })
    if (!sessionStreamBus.hasSubscribers(parentCherryId) && !this.dirty.has(parentCherryId)) {
      this.dirty.add(parentCherryId)
    }
    return true
  }

  /**
   * W1b：restore 观测到子核 /state running 时补发 resumed —— 若上轮终态 latch 仍属当前 epoch
   * 则先 bump（新 run），再走单点去重广播。返回是否实际发射。
   */
  publishChildRunResumedForRunning(input: {
    childCherryId: string
    childKernelSessionId: string
    parentCherryId: string
    agentId: string
    runId?: string | null
  }): boolean {
    const { childCherryId, childKernelSessionId, parentCherryId, agentId } = input
    let epoch = childTerminalRunEpoch.get(childCherryId) ?? 0
    const latchedToken = emittedChildTerminalFrames.get(childCherryId)
    if (latchedToken === `epoch:${epoch}`) {
      bumpChildTerminalRunEpoch(childCherryId)
      epoch = childTerminalRunEpoch.get(childCherryId) ?? 0
    }
    return this.publishChildRunResumed({
      childCherryId,
      childKernelSessionId,
      parentCherryId,
      agentId,
      epoch,
      runId: input.runId
    })
  }

  /** 子会话流桥（方案C 同一管道）：coordinator 订阅 child 核事件，按 Cherry child
   *  id publish 到 SessionStreamBus；建立后立即一次性终态对账（T-03）。幂等。
   *  W1b：已建桥但 coordinator 订阅已随上轮终态 cleanup 时允许重新 attach（resume 新 run）。 */
  startChildStreamBridge(childKernelSessionId: string, cherryId: string, agentId: string): void {
    const alreadyBridged = this.bridgedChildren.has(childKernelSessionId)
    if (alreadyBridged && childSessionCoordinator.isSubscribed(childKernelSessionId)) return
    this.bridgedChildren.add(childKernelSessionId)
    const unregister = childSessionCoordinator.registerListener(childKernelSessionId, (payload) => {
      if (payload.chunk.type === 'stream-ended') {
        sessionStreamBus.publish(cherryId, { sessionId: cherryId, agentId, type: 'complete' })
        unregister()
      } else {
        sessionStreamBus.publish(cherryId, {
          sessionId: cherryId,
          agentId,
          type: 'chunk',
          chunk: payload.chunk as TextStreamPart<Record<string, any>>
        })
        // P3-3 同构（S4.5 T11）：false→true 边沿置位——已脏不重复 add
        if (!sessionStreamBus.hasSubscribers(cherryId) && !this.dirty.has(cherryId)) {
          this.dirty.add(cherryId)
        }
      }
    })
    // R15 W2-E3：流桥是「确保订阅存在」的幂等登记（bridgedChildren 已守护），走显式幂等
    // 入口 `attach`；`start` 为 strict 运行启动（并发复用 ? typed BUSY），两语义不混同。
    void childSessionCoordinator.attach(childKernelSessionId)
    // T-03：订阅建立后立即一次性反查桥接事务投影，已达终态则凭证据直接收口。
    void getGovernanceChildStatus(childKernelSessionId)
      .then((result) => {
        if (!result.ok) return
        // C1 裁决（人类 2026-12-17）：status='interrupted'（含 terminal_resumable 三态）一律
        // 非运行；不得当 succeeded/failed（可续中断不误标完成/失败），协调器沉降为非运行态。
        if (result.status === 'interrupted') {
          const resumable = governanceStatusResumableOf(result)
          if (resumable === false || resumable === undefined) {
            // 永久不可续（false）或 legacy 无三态字段（单参同表 cancelled）→ cancelled。
            childSessionCoordinator.settleFromEvidence(childKernelSessionId, 'cancelled')
          } else {
            // resumable=true/null：已中断·可续/不可判定非运行态（协调器无 blocked 态 → unknown 投影）。
            childSessionCoordinator.settleInterrupted(childKernelSessionId)
          }
          return
        }
        // F19 E3（2026-10-05）：终态判定经单点映射（裸值/execution_* 同表归一，
        // 与渲染侧 mapMadokaStatus 同语义）；仅终态沉降，非终态维持事件驱动不变。
        const mapped = mapMadokaStatus(result.status)
        if (!mapped) return
        if (mapped.to === 'succeeded') {
          childSessionCoordinator.settleFromEvidence(childKernelSessionId, 'succeeded')
        } else if (mapped.to === 'failed') {
          childSessionCoordinator.settleFromEvidence(
            childKernelSessionId,
            'failed',
            mapped.failureKind === 'human_aborted' ? 'human_aborted' : 'error'
          )
        }
      })
      .catch((error) => {
        logger.warn('Eureka child session terminal reconcile failed (kept running)', {
          childKernelSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
  }

  /**
   * R15 W2-E3（2026-11-18，变更档 20261118_模块0_并发复用拒绝与fork.md）：
   * 登记 fork 出来的**独立节点**（新核会话 / 新 cherry 子会话）——森林归属 + kernel→cherry
   * 映射 + 子会话常驻 relay（孙会话递归消费）+ 流桥。
   *
   * 与 relay 路径（`handleSubagentStart`）同款片段，但**不**发 intent / 委派块（fork 无
   * 核侧 subagent-start 事件，由主进程主动建节点）；父由入参直接给出（不依赖父 relay 在场）。
   * 幂等：同 cherryId 已在森林则不重复登记；`registerChildRelay` / 流桥各自幂等。
   */
  registerForkedChild(
    parentCherryId: string,
    childCherryId: string,
    childKernelSessionId: string,
    agentId: string
  ): void {
    if (!parentCherryId || !childCherryId || !childKernelSessionId) return
    this.kernelToCherry.set(childKernelSessionId, childCherryId)
    if (!this.forest.has(childCherryId)) {
      this.forest.register({ id: childCherryId, parentId: parentCherryId })
    }
    this.registerChildRelay(childKernelSessionId, childCherryId, agentId, parentCherryId)
    this.startChildStreamBridge(childKernelSessionId, childCherryId, agentId)
  }
}

export const sessionRelay = new SessionRelay()

// ---- R15 W2-E3 并发需求 fork（2026-11-18，变更档 20261118_模块0_并发复用拒绝与fork.md）----
// 人类裁决：同 session 并发复用 = 拒绝（`childSessionCoordinator.start` typed BUSY）；
// 并发需求 = **fork 新 session**（新 childSessionId ? 独立节点 / 独立 run 作用域，互不抑制）。
// 本 helper 不触碰 `createKernelSession`（主会话通路）与 `registerChildSession`（出生-登记幂等）。

export type ForkChildSessionRunErrorCode =
  | 'EUREKA_FORK_INVALID_INPUT'
  | 'EUREKA_FORK_SESSION_CREATE_FAILED'
  | 'EUREKA_FORK_REGISTER_FAILED'
  | 'EUREKA_FORK_RUN_START_FAILED'

export interface ForkChildSessionRunInput {
  /** 既有父会话 cherry id（fork 节点登记为它的 child）。 */
  parentCherryId: string
  /** 触发 fork 的 busy 子会话核 id——**只作血缘/诊断**，fork 不改动它的 run。 */
  forkedFromKernelSessionId: string
  /** 新节点 agentId（缺省 'eureka'）。 */
  agentId?: string
  /** 治理族 / 委派类型（缺省 'subagent'；与 `registerChildSession` 口径一致）。 */
  governanceType?: string
  /** task 委派登记口径（与 relay 路径同构）。 */
  task?: { taskSummary?: string }
  /** 核工作目录（缺省工程根，与 eureka 主通路一致）。 */
  workdir?: string | null
  /** 模型绑定（缺省不绑定 ? 核默认）。 */
  modelRef?: { providerID: string; modelId: string } | null
  abortSignal?: AbortSignal
}

export type ForkChildSessionRunResult =
  | {
      ok: true
      mode: 'fork'
      forkedFromKernelSessionId: string
      childKernelSessionId: string
      childSessionId: string
      runId: number
    }
  | {
      ok: false
      error: string
      code: ForkChildSessionRunErrorCode
      forkedFromKernelSessionId: string
      /** 已建但未完成后续环节的核会话（**显式**半状态回报，不静默丢弃）。 */
      orphanKernelSessionId?: string
      /** 已登记但未能启动 run 的 cherry 子会话。 */
      orphanChildSessionId?: string
    }

/**
 * 建 fork 用新核会话（`POST /api/session`）。payload 与 `createKernelSession` 新建分支同形；
 * 刻意**不**带 `id`（fork 必须是新会话，绝不复用 busy 会话）。
 */
async function createForkKernelSession(input: {
  workdir?: string | null
  modelRef?: { providerID: string; modelId: string } | null
  abortSignal?: AbortSignal
}): Promise<string> {
  const payload: Record<string, unknown> = { agent: 'eureka' }
  if (input.modelRef) {
    payload['model'] = { id: input.modelRef.modelId, providerID: input.modelRef.providerID }
  }
  if (input.workdir) {
    payload['location'] = { directory: input.workdir.replace(/\\/g, '/') }
  }
  const body = await eurekaBridgeRequest(
    '/api/session',
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) },
    { abortSignal: input.abortSignal }
  )
  const data = (body?.data ?? body) as Record<string, unknown> | undefined
  const id = asString(data?.id)
  if (!id) throw new Error('Fork kernel session create response missing session id')
  return id
}

/**
 * 并发需求 fork：建**新 session** 并作为同一父下的**独立节点**启动一次独立 run。
 *
 * 调用约定：先 `childSessionCoordinator.start(existingSid)`；拿到
 * `EUREKA_CHILD_SESSION_BUSY` 后调用本 helper（原 run 不被触碰，两者互不抑制）。
 * 失败一律 typed error（`code` + orphan 显式回报 + error 级日志），不留无记录的半状态。
 */
export async function forkChildSessionRun(input: ForkChildSessionRunInput): Promise<ForkChildSessionRunResult> {
  const parentCherryId = typeof input?.parentCherryId === 'string' ? input.parentCherryId : ''
  const forkedFromKernelSessionId =
    typeof input?.forkedFromKernelSessionId === 'string' ? input.forkedFromKernelSessionId : ''
  if (!parentCherryId || !forkedFromKernelSessionId) {
    return {
      ok: false,
      error: 'forkChildSessionRun: parentCherryId / forkedFromKernelSessionId 不能为空',
      code: 'EUREKA_FORK_INVALID_INPUT',
      forkedFromKernelSessionId
    }
  }
  const agentId = input.agentId ?? 'eureka'
  const workdir = input.workdir === undefined ? EUREKA_PROJECT_ROOT : input.workdir

  // 1) 新核会话（独立 session ? 独立 run 作用域）
  let childKernelSessionId = ''
  try {
    childKernelSessionId = await createForkKernelSession({
      workdir,
      modelRef: input.modelRef ?? null,
      abortSignal: input.abortSignal
    })
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    logger.warn('R15 E3 fork: kernel session create failed', {
      forkedFromKernelSessionId,
      error: message
    })
    return {
      ok: false,
      error: message,
      code: 'EUREKA_FORK_SESSION_CREATE_FAILED',
      forkedFromKernelSessionId
    }
  }

  // 2) cherry 子会话登记（与 relay 路径同一管道；null ? 父缺失，fail-closed）
  let childSessionId: string | null = null
  try {
    childSessionId = await sessionService.registerChildSession(
      parentCherryId,
      childKernelSessionId,
      input.governanceType ?? 'subagent',
      input.task
        ? { kind: 'task', taskSummary: input.task.taskSummary, dispatchedAt: new Date().toISOString() }
        : undefined
    )
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    logger.error('R15 E3 fork: child session registration failed (orphan kernel session)', {
      forkedFromKernelSessionId,
      childKernelSessionId,
      error: message
    })
    return {
      ok: false,
      error: message,
      code: 'EUREKA_FORK_REGISTER_FAILED',
      forkedFromKernelSessionId,
      orphanKernelSessionId: childKernelSessionId
    }
  }
  if (!childSessionId) {
    logger.error('R15 E3 fork: child session registration returned null (orphan kernel session)', {
      forkedFromKernelSessionId,
      childKernelSessionId,
      parentCherryId
    })
    return {
      ok: false,
      error: `forkChildSessionRun: registerChildSession returned null (parent ${parentCherryId} missing?)`,
      code: 'EUREKA_FORK_REGISTER_FAILED',
      forkedFromKernelSessionId,
      orphanKernelSessionId: childKernelSessionId
    }
  }

  // 3) 启动独立 run（新 id ? 必不 BUSY；若订阅建立失败 = typed error + orphan 显式回报）
  const started = await childSessionCoordinator.start(childKernelSessionId)
  if (!started.ok) {
    logger.error('R15 E3 fork: run start failed (orphan session)', {
      forkedFromKernelSessionId,
      childKernelSessionId,
      childSessionId,
      error: started.error
    })
    return {
      ok: false,
      error: started.error,
      code: 'EUREKA_FORK_RUN_START_FAILED',
      forkedFromKernelSessionId,
      orphanKernelSessionId: childKernelSessionId,
      orphanChildSessionId: childSessionId
    }
  }

  // 4) 独立节点登记（森林 + 子 relay + 流桥）——失败同样显式回报，不静默
  try {
    sessionRelay.registerForkedChild(parentCherryId, childSessionId, childKernelSessionId, agentId)
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    logger.error('R15 E3 fork: node registration failed (orphan session)', {
      forkedFromKernelSessionId,
      childKernelSessionId,
      childSessionId,
      error: message
    })
    return {
      ok: false,
      error: message,
      code: 'EUREKA_FORK_RUN_START_FAILED',
      forkedFromKernelSessionId,
      orphanKernelSessionId: childKernelSessionId,
      orphanChildSessionId: childSessionId
    }
  }

  logger.info('R15 E3 fork: new child session started (independent node)', {
    forkedFromKernelSessionId,
    childKernelSessionId,
    childSessionId,
    runId: started.runId
  })
  return {
    ok: true,
    mode: 'fork',
    forkedFromKernelSessionId,
    childKernelSessionId,
    childSessionId,
    runId: started.runId
  }
}

// ---- R15 C 案（2026-10-11，变更档 20261011_模块8_R15BC_主进程渲染链与扫描环修复.md）--------
// bus 无订阅者丢帧 → **强制置脏**（丢帧不静默）。依据 m2 根因链主因：视图卸载期帧被
// SessionStreamBus 静默丢弃（15:49:43~49 主会话 >1000 帧），此后重挂载零 GetHistory
// ? 尾部永久缺席 store/DOM。bus 侧现已记录丢帧范围 + 广播告警（SessionStreamBus 新增
// takeDropRecord/peekDropRecord/onDrop；告警频道 `$stream-drop-alert` 已导出）；此处把
// 告警镜像进 relay.dirty ? 渲染层经**既有** AgentSessionStream_IsSessionDirty 查询即得
// 「离开期间丢过帧」信号，复用既有 dirty→核快照回补链（渲染侧强拉动作 = 另一 lane）。
// O(1) Set 写；订阅生命周期 = 进程（模块加载一次）；无新增循环/timer（§4.16 规则 4）。
sessionStreamBus.onDrop((alert) => {
  sessionRelay.markDirty(alert.sessionId)
})

// f14 SB4 / E56：把 SB3 森林（单一真相源）注册给 §5.5 执行侧闸门（`subagentControl`）。
// 注册式而非静态 import，避免 EurekaAgentService ? subagentControl 循环依赖。
setSubagentControlForest(sessionRelay)

/**
 * §5.5 执行侧闸门（控制/查阅共用求值）—— f14 SB4b / O1 修复（2026-10-01）：
 *
 * - **取消**「缺 actor 回退 `parentOf(target)`」分支（该回退取「派发者 = 天然祖先」? `isAncestorOf`
 *   恒真 ? **fail-open**，GN-004 `ledger/F14a_46` O1 实证）；
 * - `target` 未登记（无树上下文，如宿主内部以**核 id**调用）? **显式审计跳过**（warn 留痕，不静默；
 *   无祖先链可求值，非 fail-open——内部核 id 路径依赖此跳过，见变更档 §2.4 边界登记）；
 * - `actor` 缺失/空串（target 已登记）? **fail-loud**（`MISSING_ACTOR`，与 `subagentControl.ts`
 *   自身语义一致）；
 * - 显式 actor ? 交森林求值，越权 ? **fail-loud**（`SubagentControlError`）。
 */
// ---- R15 B 案（2026-10-11，变更档 20261011_模块8_R15BC_主进程渲染链与扫描环修复.md）--------
// 缺陷锚（m1 R15 §3）：IDE 根监视触发门控全量扫描（10s/root 扫 agents.db ~1315 子会话，
// 均以核 id 调用）→ 每调用一行 warn（`§5.5 执行侧闸门跳过`，占日志 96.8% / 882MB·日之
// 主体）——写盘本身即负载。本段 = warn 窗口聚合（防洪泛、保审计不静默）；负缓存 / 单飞 /
// 候选收窄见 getGovernanceChildStatus 与 E2 腿（同文件下段）。

/** B-4：未登记 target 审计跳过 warn 的聚合窗口（默认 60s；`off|0|false` ? 0 = 逐条回退）。
 * 标定：? 门控扫描周期（10s/root）——连续洪峰折成每窗 1 行；又 ? 人工浏览日志的时间粒度。 */
const GATE_SKIP_WARN_WINDOW_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_GATE_SKIP_WARN_WINDOW_MS,
  60_000
)

/** 聚合计数（仅 2 个动作键 + 窗口态，有界；无 timer——惰性翻窗，零挂跑风险）。 */
const gateSkipWindowStats = {
  observe: 0,
  control: 0,
  windowStartMs: 0,
  lastTargetSessionId: ''
}

/**
 * B-4：未登记 target 的审计跳过——**窗口聚合**：每窗至多 1 行 warn（首个调用即报；
 * 窗口内后续调用静默累计，下窗首个调用携带全窗计数上报）。保持 f14 SB4b/O1「显式审计
 * 非静默」语义（计数不丢、可有 target 样本），消除逐条写盘的洪泛。
 */
function auditUnregisteredGateTarget(targetSessionId: string, action: 'control' | 'observe'): void {
  gateSkipWindowStats[action] += 1
  gateSkipWindowStats.lastTargetSessionId = targetSessionId
  const now = Date.now()
  const inWindow =
    GATE_SKIP_WARN_WINDOW_MS > 0 && now - gateSkipWindowStats.windowStartMs < GATE_SKIP_WARN_WINDOW_MS
  if (inWindow) return
  logger.warn('§5.5 执行侧闸门跳过：target 未登记（无树上下文）', {
    action,
    aggregateWindowMs: GATE_SKIP_WARN_WINDOW_MS,
    observeCount: gateSkipWindowStats.observe,
    controlCount: gateSkipWindowStats.control,
    lastTargetSessionId: targetSessionId
  })
  gateSkipWindowStats.observe = 0
  gateSkipWindowStats.control = 0
  gateSkipWindowStats.windowStartMs = now
}

function guardChildAction(actorSessionId: string | undefined, targetSessionId: string, action: 'control' | 'observe'): void {
  if (!sessionRelay.hasNode(targetSessionId)) {
    // 未登记 target 无法建立祖先链 ? 显式跳过求值（审计记录，不静默丢弃；
    // R15 B-4：按窗聚合——逐调用一行 warn 曾占日志 96.8%）。
    auditUnregisteredGateTarget(targetSessionId, action)
    return
  }
  const explicit = typeof actorSessionId === 'string' && actorSessionId.trim() !== '' ? actorSessionId : null
  if (!explicit) {
    logger.warn('§5.5 执行侧闸门拒绝：缺少 actorSessionId（fail-loud，不得 fail-open）', { targetSessionId, action })
    throw new SubagentControlError({
      code: 'MISSING_ACTOR',
      message: '缺少 actorSessionId（§5.5 fail-loud，不得以缺省回退 fail-open）'
    })
  }
  const result = authorizeChildAction(explicit, targetSessionId, action)
  if (!result.ok) throw new SubagentControlError(result.error)
}

/**
 * f34 C-f34-3（2026-11-04 人类授权）：**根自指专用门**——只对 guard 发起的根终止开放，
 * 不削弱 §5.5 一般严格祖先门。
 *
 * 放开 `actor === target` 会让人类自控 root 绕过输入栏通路，因此四个条件缺一不可：
 *   1. `driver === 'guard'`（只有 F34E token 路径可置；集群 IPC 不接受 driver）；
 *   2. `actor === target`（守卫对根的自仲裁）；
 *   3. target 已登记（不是未知 id 的审计跳过）；
 *   4. target 是真实树根（`parentOf === null`）。
 *
 * 任一不满足 ? 与一般门同型 FORBIDDEN（fail-loud，不 fail-open）。
 */
function assertGuardRootArbitration(
  actorSessionId: string | undefined,
  targetSessionId: string,
  driver: ClusterTerminateDriver | undefined
): void {
  const selfArbitration =
    driver === 'guard' &&
    typeof actorSessionId === 'string' &&
    actorSessionId === targetSessionId &&
    sessionRelay.hasNode(targetSessionId) &&
    sessionRelay.parentOf(targetSessionId) === null
  if (selfArbitration) return
  throw new SubagentControlError({
    code: 'FORBIDDEN',
    message: `越权控制被拒：root self-arbitration 需要 driver=guard + 已登记根（§5.5 一般门不削弱）`
  })
}

// S4.5 T14 Batch 2 注（2026-09-02）：C2 面板 wiring（E17 门控状态源组合本文件
// sessionRelay/listGateSessions/getGovernanceChildStatus + E6 聚合器 tap
// globalEventStream）不在此处执行——接线入口 = src/main/services/idepanel/
// idePanelWiring.ts 的 wireIdePanelToEureka()，由 main/index.ts 启动序列在
// registerIdePanelIpc() 之后调用（生产单点；本文件模块加载零 idepanel 副作用，
// timing/governance 测试的 resetModules 模块图不受影响）。


// ---- S3b 回传修复（2026-08-21）：委派块自愈收口数据源 ---------------------------

/**
 * 按治理子会话 id 反查 Madoka 事务状态（桥接 GET /api/governance/child/<sid>/status）。
 *
 * 用途：subagent-finish 帧在 SSE 订阅关闭后发布会丢失（per-invoke 生命周期），
 * 委派块因此可能永久 WRITING；渲染层加载会话时对 WRITING 委派块调用本接口
 * 反查终态并自愈收口。不抛异常——桥接不可达/无记录以 { ok: false, error } 返回。
 */
// ---- R15 B 案（2026-10-11）：§5.5 门控扫描「失败→全量重查」自持环破除 --------------------
// 缺陷锚（m1 R15 §3.3）：门控订阅（10s/root）对全表未终态子会话并发真查；单条失败
// （KERNEL_UNREACHABLE / 桥答案 unknown）无负缓存、无单飞（gateState RC-3 明文 fail-closed
// 不缓存）? 桥饱和时「失败→下一轮全量重查→再失败」自持。本段：
//   B-1 无证据类失败负缓存（TTL 默认 45s，env 可覆盖/可关）——失败者 TTL 内退出扫描
//       候选网络链（候选收窄）；只缓存**形状恒等**的失败响应，不缓存成功（新鲜度不变）
//       与有证据结论（NOT_FOUND 可能随登记变化）；越权拒绝（actor 相关）不缓存。
//   B-2 单飞（single-flight）——同 child 并发查询共享同一在途链（零语义增量的去重）。
// 对外契约零变更：命中负缓存返回的形状与真查恒等（fail-closed 语义不变）。

/** B-1：无证据类失败负缓存 TTL（默认 45s；`off|0|false` ? 0 = 关闭，逐次真查回退）。
 * 标定（m1 §5-1 建议 30~60s）：? 扫描周期 10s（失败者每 TTL 至多 1 次真查）；又足够短，
 * 桥恢复后 ≤TTL 内自愈（不会永久遮蔽恢复——TTL 到期即重查）。 */
const GATE_CHILD_NEGATIVE_TTL_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_GATE_CHILD_NEGATIVE_TTL_MS,
  45_000
)

/** B-1：负缓存条目上限（防无界内存；超限淘汰最早插入项）。 */
const GATE_CHILD_NEGATIVE_CACHE_MAX = 4096

interface GateChildNegativeEntry {
  result: GovernanceChildStatusResult
  expiresAtMs: number
}

const gateChildNegativeCache = new Map<string, GateChildNegativeEntry>()
const gateChildInflight = new Map<string, Promise<GovernanceChildStatusResult>>()

/** 仅「无证据类」失败入负缓存：KERNEL_UNREACHABLE（网络不可达）/ 桥接答 unknown。
 * NOT_FOUND（有证据结论，可能随新登记变化）与越权（actor 相关）不入。 */
function isNoEvidenceGateFailure(result: GovernanceChildStatusResult): boolean {
  if (result.ok !== false) return false
  const code = result.error?.code
  return code === 'KERNEL_UNREACHABLE' || code === 'STATUS_UNKNOWN'
}

function readGateChildNegative(childSessionId: string): GovernanceChildStatusResult | null {
  if (GATE_CHILD_NEGATIVE_TTL_MS <= 0) return null
  const entry = gateChildNegativeCache.get(childSessionId)
  if (!entry) return null
  if (Date.now() >= entry.expiresAtMs) {
    gateChildNegativeCache.delete(childSessionId)
    return null
  }
  return entry.result
}

function writeGateChildNegative(childSessionId: string, result: GovernanceChildStatusResult): void {
  if (GATE_CHILD_NEGATIVE_TTL_MS <= 0 || !isNoEvidenceGateFailure(result)) return
  if (gateChildNegativeCache.size >= GATE_CHILD_NEGATIVE_CACHE_MAX && !gateChildNegativeCache.has(childSessionId)) {
    const oldest = gateChildNegativeCache.keys().next().value
    if (oldest !== undefined) gateChildNegativeCache.delete(oldest)
  }
  gateChildNegativeCache.set(childSessionId, {
    result,
    expiresAtMs: Date.now() + GATE_CHILD_NEGATIVE_TTL_MS
  })
}

/**
 * B-1/B-2 查询链主体（R15 起自 `getGovernanceChildStatus` 拆出：越权求值在外，链本身
 * 不含 actor 语义——故可被同 child 的并发调用安全共享）。
 */
async function queryGovernanceChildStatusChain(childSessionId: string): Promise<GovernanceChildStatusResult> {
  // F-A（2026-08-29）：渲染层传入 Cherry id，先解析为核 ses id（桥接事务库以核 id 为 key）
  const kernelSessionId = await resolveGovernanceChildId(childSessionId)
  try {
    // T-14（2026-08-27）：必须带超时——桥接 accept 不响应时 IPC handler 不得永久悬挂
    const response = await eurekaLocalFetch(
      `${resolveBridgeBaseUrl()}/api/governance/child/${encodeURIComponent(kernelSessionId)}/status`,
      { signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS) }
    )
    const body = (await response.json().catch(() => null)) as Record<string, any> | null
    const data = (body?.data ?? body) || {}
    // OV-1 补修（2026-09-14，变更文档 20260914_模块0_修复门控状态源误判永久锁.md）：
    // 两类语义必须分流——「真无记录」（data.ok===false）是**有证据的结论**（下游可判终态）；
    // 「桥接答 unknown」是**无证据**（R-02：下游须 fail-closed，编辑特权默认拒绝）。
    if (data.ok === false) {
      // F19 E2 子因②（2026-10-05）：治理事务「真无记录」（OV-1 有证据结论）= task 类
      // 子会话（无 Madoka 提交）? 以核真相（协调器观测 / busy 表）对账收口；开关关闭
      // 或可信门拒绝 ? null ? 回 NOT_FOUND 旧语义（渲染层 T1 兜底仍在）。
      const taskSettled = await settleTaskChildFromKernelTruth(childSessionId, kernelSessionId)
      if (taskSettled) return taskSettled
      return {
        ok: false,
        error: { code: 'NOT_FOUND', message: data.message ?? '未找到子会话对应的上交记录' }
      }
    }
    if (data.status === 'unknown') {
      return {
        ok: false,
        error: { code: 'STATUS_UNKNOWN', message: data.message ?? '桥接答该子会话状态 unknown（无证据）' }
      }
    }
    const status = typeof data.status === 'string' ? data.status : 'unknown'
    const conclusion = data.execution?.conclusion
    const governanceResult: GovernanceChildStatusResult = {
      ok: true,
      status,
      decision: typeof conclusion?.conclusion === 'string' ? conclusion.conclusion : undefined
    }
    // 加固 M05/M06：治理态与核 `/state` 冲突仲裁——核 terminal/running 优先于旧 governance 快照
    //（仅对词表已知 status 仲裁；词表外保持既有透传语义；`/state` 不可达/idle ⇒ 回退治理结果）。
    if (mapMadokaStatus(status)) {
      const kernelSettled = await settleTaskChildFromKernelState(kernelSessionId)
      if (kernelSettled) return kernelSettled
    }
    return governanceResult
  } catch (error) {
    return {
      ok: false,
      error: {
        code: 'KERNEL_UNREACHABLE',
        message: error instanceof Error ? error.message : 'U0 桥接不可达，无法反查治理子会话状态'
      }
    }
  }
}

export async function getGovernanceChildStatus(
  childSessionId: string,
  actorSessionId?: string,
  options?: {
    /** R15 B（收敛驱动路径专用，如停止确认轮询）：绕过负缓存**读**——每拍取新鲜证据；
     * 失败结果仍照常写入（帮门控扫描节流），仅影响本路径下一拍不再短路。 */
    bypassNegativeCache?: boolean
  }
): Promise<GovernanceChildStatusResult> {
  if (!childSessionId) {
    return { ok: false, error: { code: 'NOT_FOUND', message: 'childSessionId 不能为空' } }
  }
  // f14 SB4 / E56（§5.5 查阅=observe）：越权求值（共用 SB3 森林）；越权 fail-loud 拒绝。
  // R15 B：越权求值先于负缓存/单飞——actor 相关结论不缓存、也绝不跨 actor 共享（防 fail-open）。
  try {
    guardChildAction(actorSessionId, childSessionId, 'observe')
  } catch (error) {
    if (error instanceof SubagentControlError) {
      // 冻结共享类型 code 集不含 FORBIDDEN ? 以 STATUS_UNKNOWN（无证据）承载 fail-closed 语义。
      logger.warn('§5.5 越权查阅被拒', { childSessionId, actorSessionId, code: error.code })
      return { ok: false, error: { code: 'STATUS_UNKNOWN', message: `§5.5 越权拒绝：${error.message}` } }
    }
    throw error
  }
  // B-1：无证据类失败负缓存命中 ? 直接返回（形状与真查恒等；TTL 内零网络——破全量重查环）。
  // 收敛驱动路径（bypassNegativeCache）跳过读：保「每拍新证据」既有语义（T-13 钉死）。
  if (!options?.bypassNegativeCache) {
    const cachedFailure = readGateChildNegative(childSessionId)
    if (cachedFailure) return cachedFailure
  }
  // B-2：单飞——同 child 并发查询共享同一在途链（同一时刻同一真实查询；无 TTL 复用）。
  const inflight = gateChildInflight.get(childSessionId)
  if (inflight) return inflight
  const chain = queryGovernanceChildStatusChain(childSessionId)
  gateChildInflight.set(childSessionId, chain)
  try {
    const result = await chain
    writeGateChildNegative(childSessionId, result)
    return result
  } finally {
    if (gateChildInflight.get(childSessionId) === chain) gateChildInflight.delete(childSessionId)
  }
}

// ---- F20 W2 / O11(i)（2026-10-09，变更档 20261010_模块0_F20W2O11i证据通道push化.md）--------
// ④b-2 证据通道 push 化：核原生事件流（`session.status`）→ cherry 侧 **in-process busy mirror**。
// 依据：F20 note §7.13 表 A（④b-2 confirm 环 ≈0.731s = 轮询腿）+ §7.21 刺探 A（U2 源选型 =
//   核原生 `session.status/idle` → in-process busy mirror，经既有 `GlobalEventStream.tap()`，零改 GES）
//   + 协同锚点 §9.1-F14（(i) 证据通道 push 化 = F20 侧管线；F14 `ChildSessionCoordinator` 零改动）
//   + F14 咨询稿 `plans/04` R1~R7（三态保留 / 绝不构造 idle / idle 判定口径不变 / 时效可复算 + 红先证 /
//   错误 ? 'unknown' / env 回退 / 联合验收）。
//
// T-13 红线（不可让步）：mirror 只反映**真实核观测**（seed = 真实核快照；增量 = 核原生事件），
//   `busy 集不含 sid` = 确证 idle（与 coalesced 同口径）；未就绪 / 过期 / 连接中断 ? pollBusy
//   回退 coalesced，不可达 ? 'unknown'（≠ 已停）——**绝不构造 idle**。结算仍走
//   `ChildSessionCoordinator` 单点（不新增第二写者）。env `EUREKA_STOP_BUSY_PUSH=off|0|false`
//   ? 逐字节回退 coalesced（C1 路径）。
//
// R15 W1-E2（2026-11-18，变更档 20261118_模块0_mirror消费终止事件.md）：增量源扩为**终止事件**——
//   原生 `session.terminal` 与 TX-MAP 单一 compat 输出（`session.idle` + `source_type="session.terminal"`
//   / additive `data.terminal`）。终止 = 真实核观测的「回合已终结」，busy=false 证据；按 per-sid
//   终止 seq 单调 + terminal id 有界去重守卫（旧终态不得误清新 run），seq 不可得时按流序接受。

/** push 通道开关：默认开；`off|0|false` ? 回退 coalesced。 */
const STOP_BUSY_PUSH_ENABLED: boolean = !/^(off|0|false)$/i.test(
  process.env.EUREKA_STOP_BUSY_PUSH ?? ''
)

/** mirror 最大有效期（ms）：seed 之后超过此时长 ? 视为不权威 ? 回退 coalesced 并重播种。
 *  标定：confirm 循环 50ms×40 = 2000ms 预算（`STOP_CONFIRM_INTERVAL_MS`/`STOP_CONFIRM_ATTEMPTS`）；
 *  取 1200ms = 预算 ×0.6（留 ≥1 次回退余量，防「无 idle 事件」场景循环内始终命中旧态），
 *  且 1200ms ? ④b-2 实测 0.731s（b63k3）? 正常停止周期内 mirror 保持权威（快路径生效）。 */
const STOP_BUSY_MIRROR_MAX_AGE_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS,
  1200
)

interface KernelBusyMirror {
  /** 近实时核 busy 集（sessionId）；只由**真实核观测**更新（seed 快照 + `session.status` 事件）。 */
  busy: Set<string>
  /** 是否已有真实 seed 基线（absent ? 确证 idle 判定成立的先决）。 */
  ready: boolean
  /** 最近一次 seed 时刻（ms）。仅 seed 刷新——事件不刷新（防「他会话事件拖住陈旧目标」）。 */
  seededAt: number
}
const kernelBusyMirror: KernelBusyMirror = { busy: new Set(), ready: false, seededAt: 0 }
/** seed 在途窗口内到达的事件增量缓存（防陈旧快照覆盖更新的真实事件）。 */
let kernelBusyMirrorSeeding = false
let kernelBusyMirrorPendingDeltas: Array<{ sid: string; busy: boolean }> = []
/** 终止事件 per-sid 单调 seq（只由终止事件推进；`session.status` 无 seq，不参与守卫）。
 *  跨重连保留（seq 为会话级单调），仅 `stopStopBusyMirror` 全量复位。 */
const kernelBusyMirrorLastTerminalSeq = new Map<string, number>()
/** 已处理终止事件 id 的有界 FIFO（同 terminal 重复帧不重复处理；防单调增长）。 */
const KERNEL_BUSY_MIRROR_TERMINAL_ID_CAP = 512
const kernelBusyMirrorTerminalIds: string[] = []
const kernelBusyMirrorTerminalIdSet = new Set<string>()

const STOP_MIRROR_WAKE_MAX_TIMEOUT_MS = 250
let stopMirrorWakeEnabled = true
export function setStopMirrorWakeEnabled(enabled: boolean): void {
  stopMirrorWakeEnabled = enabled
}
export function isStopMirrorWakeEnabled(): boolean {
  return stopMirrorWakeEnabled
}
const kernelBusyMirrorWaiters = new Map<string, Set<() => void>>()

function notifyKernelBusyMirrorWaiters(sid: string): void {
  const waiters = kernelBusyMirrorWaiters.get(sid)
  if (!waiters || waiters.size === 0) return
  for (const resolve of Array.from(waiters)) resolve()
}

export function waitForKernelBusyChange(sid: string, timeoutMs: number): Promise<void> {
  const requested = Number.isFinite(timeoutMs) ? Math.floor(timeoutMs) : STOP_MIRROR_WAKE_MAX_TIMEOUT_MS
  const bounded = Math.max(1, Math.min(requested, STOP_MIRROR_WAKE_MAX_TIMEOUT_MS))
  return new Promise<void>((resolve) => {
    let settled = false
    let timer: ReturnType<typeof setTimeout> | null = null
    const finish = (): void => {
      if (settled) return
      settled = true
      if (timer !== null) {
        clearTimeout(timer)
        timer = null
      }
      const waiters = kernelBusyMirrorWaiters.get(sid)
      if (waiters) {
        waiters.delete(finish)
        if (waiters.size === 0) kernelBusyMirrorWaiters.delete(sid)
      }
      resolve()
    }
    let waiters = kernelBusyMirrorWaiters.get(sid)
    if (!waiters) {
      waiters = new Set<() => void>()
      kernelBusyMirrorWaiters.set(sid, waiters)
    }
    waiters.add(finish)
    timer = setTimeout(finish, bounded)
  })
}

export function __getKernelBusyMirrorWaiterCountForTest(): number {
  let total = 0
  for (const waiters of kernelBusyMirrorWaiters.values()) total += waiters.size
  return total
}

export function __resetStopMirrorWakeForTest(): void {
  stopMirrorWakeEnabled = true
  for (const waiters of Array.from(kernelBusyMirrorWaiters.values())) {
    for (const resolve of Array.from(waiters)) resolve()
  }
  kernelBusyMirrorWaiters.clear()
}

type MirrorEventSource = 'status' | 'terminal' | 'idle_terminal'

interface MirrorTerminalEvent {
  source: 'terminal' | 'idle_terminal'
  terminalReason: string
  seq: number | null
  terminalId: string
}

/** 非负整数（null = 不可得；不接受布尔/字符串，不猜）。 */
function asNonNegativeInt(value: unknown): number | null {
  return typeof value === 'number' && Number.isInteger(value) && value >= 0 ? value : null
}

/** 终止载荷对象：`data.terminal` 优先，帧级 `terminal` 回退（空对象 = 未承载，不产生证据）。 */
function mirrorTerminalObjectOf(event: KernelEvent): Record<string, unknown> {
  const dataTerminal = dataOf(event).terminal
  if (dataTerminal !== null && typeof dataTerminal === 'object' && !Array.isArray(dataTerminal)) {
    return dataTerminal as Record<string, unknown>
  }
  const frameTerminal = event.terminal
  if (frameTerminal !== null && typeof frameTerminal === 'object' && !Array.isArray(frameTerminal)) {
    return frameTerminal as Record<string, unknown>
  }
  return {}
}

/**
 * 终态 error_code 提取：原生 `session.terminal` 在 `data.error_code`；
 * compat `session.idle` 的 additive `terminal` 在 `data.terminal.error_code`。
 */
function terminalErrorCodeOf(event: KernelEvent): unknown {
  const direct = fieldOf(event, 'error_code')
  if (typeof direct === 'string' && direct) return direct
  return mirrorTerminalObjectOf(event).error_code
}

/**
 * R2 wave-1（2026-12-10）：构造带原码的终态失败 Error。`.code` 附带 canonical error_code
 * （IPC / 上层可按码分派），message 由 `describeKernelTerminalFailure` 保证「有码不谎称 API Key」。
 */
function kernelTerminalError(errorCode: unknown, message: string): Error {
  const err = new Error(message)
  const code = typeof errorCode === 'string' ? errorCode.trim() : ''
  if (code) (err as Error & { code?: string }).code = code
  return err
}

/**
 * WP4（2026-12-09）：事件侧终止原因提取（durable 终态事件路径）。
 * 与 `terminalReasonOfState` 同口径：`terminal_reason` / `reason`（`fieldOf` 已含 `data.*`
 * 优先读取）/ `terminal.reason` / `terminal.terminal_reason`。缺失返回空串（不猜测）。
 * 仅用于 `session.terminal` 与 terminal-bearing `session.idle` 的终态判定。
 */
function terminalReasonOfEvent(event: KernelEvent): string {
  const terminal = mirrorTerminalObjectOf(event)
  return (
    asString(fieldOf(event, 'terminal_reason')) ||
    asString(fieldOf(event, 'reason')) ||
    asString(terminal.reason) ||
    asString(terminal.terminal_reason)
  )
}

/**
 * C1（2026-12-15）：事件侧 canonical `terminal_resumable` 三态显式提取（仅 interrupted 终态使用）。
 * - 显式字段在场（`data.axes` / `terminal_resumable` / terminal payload `resumable`）才 present=true；
 *   boolean 保真；显式 null / 非法值 ⇒ value=null（不可判定，不臆测）；
 * - 全无 ⇒ present=false（pre-1.3 legacy 帧，调用方保留旧兜底兼容）。
 */
function terminalResumableExplicitOfEvent(event: KernelEvent): { present: boolean; value: boolean | null } {
  const terminal = mirrorTerminalObjectOf(event)
  const data = dataOf(event)
  const axes = isPlainRecord(data.axes) ? data.axes : null
  if (axes && ('terminal_resumable' in axes || 'lifecycle' in axes)) {
    const v = axes.terminal_resumable
    return { present: true, value: typeof v === 'boolean' ? v : null }
  }
  if ('terminal_resumable' in data || 'terminal_resumable' in (event as Record<string, unknown>)) {
    const v = fieldOf(event, 'terminal_resumable')
    return { present: true, value: typeof v === 'boolean' ? v : null }
  }
  if ('resumable' in terminal) {
    const v = terminal.resumable
    return { present: true, value: typeof v === 'boolean' ? v : null }
  }
  if ('resumable' in data || 'resumable' in (event as Record<string, unknown>)) {
    const v = fieldOf(event, 'resumable')
    return { present: true, value: typeof v === 'boolean' ? v : null }
  }
  return { present: false, value: null }
}

/**
 * C1 裁决（2026-12-17）：从 task truth 结果读取运行时附加字段
 * `terminal_resumable` → `resumable`（与 renderer readCanonicalResumable 同序；
 * 显式 null 保 null；缺失=undefined legacy 兼容边界）。
 */
function governanceStatusResumableOf(result: GovernanceChildStatusResult): boolean | null | undefined {
  const record = result as unknown as Record<string, unknown>
  if ('terminal_resumable' in record) {
    const raw = record.terminal_resumable
    return typeof raw === 'boolean' ? raw : null
  }
  if ('resumable' in record) {
    const raw = record.resumable
    return typeof raw === 'boolean' ? raw : null
  }
  return undefined
}

/**
 * 2026-12-10 C 修复：canonical `/state` 的“最后终态 seq”提取（订阅前基线源）。
 *
 * `/state` 的 `terminal`（bridge SessionStateView；confirmed 终态 `terminal.seq` 必为整数，
 * 见 `u0_http_bridge._bp3_state_terminal_problem`）优先；回退 prokaryon 顶层 `terminal_seq`
 * （见 `readmodel/query.py:226`）。无终态 / 不可得 ? null（不猜测）。
 */
function terminalSeqOfState(view: KernelSessionStateParsed): number | null {
  const terminal = view.terminal
  if (terminal) {
    const fromTerminal = asNonNegativeInt(terminal.seq) ?? asNonNegativeInt(terminal.terminal_seq)
    if (fromTerminal !== null) return fromTerminal
  }
  return asNonNegativeInt((view as Record<string, unknown>).terminal_seq)
}

/** 回合终态基线（订阅前解析）：`resolved=false` = canonical 不可达（调用方须失败关闭）。 */
export interface TurnTerminalBaseline {
  resolved: boolean
  /** canonical / mirror 的最后终态 seq；null = 确证本会话无终态（全新 / 无 prior terminal）。 */
  seq: number | null
}

/**
 * WP4（2026-12-09）：从 canonical `/state` 视图提取终止原因。
 * 顶层 `terminal_reason` 优先；否则回落 `terminal` 对象内的 `reason` / `terminal_reason`。
 * 缺失返回空串（不猜测）。
 */
function terminalReasonOfState(view: KernelSessionStateParsed): string {
  const direct = typeof view.terminal_reason === 'string' ? view.terminal_reason.trim() : ''
  if (direct) return direct
  const terminal = view.terminal
  if (terminal) {
    const fromReason = typeof terminal.reason === 'string' ? terminal.reason.trim() : ''
    if (fromReason) return fromReason
    const fromTerminalReason = typeof terminal.terminal_reason === 'string' ? terminal.terminal_reason.trim() : ''
    if (fromTerminalReason) return fromTerminalReason
  }
  return ''
}

/**
 * WP4（2026-12-09）：从 canonical `/state` 视图提取终止 error_code。
 * 顶层 `terminal_error_code` 优先；否则回落 `terminal.error_code`。缺失返回 null。
 */
function terminalErrorCodeOfState(view: KernelSessionStateParsed): unknown {
  const direct = view.terminal_error_code
  if (typeof direct === 'string' && direct.trim()) return direct.trim()
  const terminal = view.terminal
  if (terminal && typeof terminal.error_code === 'string' && terminal.error_code.trim()) {
    return terminal.error_code.trim()
  }
  return null
}

// ---- 2026-12-18 CONTRACT B4：上下文溢出 GUI 消费（叶 G） ---------------------------
// 写面约束：`kernelCredentialErrors.ts` 未在 cherry-write-surface 列名 → 不改该文件；
// 在终态错误处置区段做等价映射，文案与 TUI 同语义并含原码 `model_context_overflow`。
const KERNEL_CONTEXT_OVERFLOW_CODE = 'model_context_overflow'
const KERNEL_CONTEXT_OVERFLOW_CATEGORY = 'context_overflow'
const KERNEL_CONTEXT_OVERFLOW_ACTION_MESSAGE =
  '上下文已超出模型上限：请压缩上下文或新建会话，并检查设置页中的 context 配置是否正确（code=model_context_overflow）'

/** 事件侧 `error_details` 提取：`data.error_details`/帧级优先（`fieldOf` 已含 data.*），
 *  回退 `data.terminal.error_details` / 帧级 `terminal.error_details`。缺失返回 null。 */
function errorDetailsOfEvent(event: KernelEvent): Record<string, unknown> | null {
  const direct = fieldOf(event, 'error_details')
  if (isPlainRecord(direct)) return direct
  const terminal = mirrorTerminalObjectOf(event)
  if (isPlainRecord(terminal.error_details)) return terminal.error_details
  return null
}

/** `/state` 视图 `error_details` 提取：`terminal.error_details` 优先，回退顶层
 *  `error_details` / `terminal_error_details`。缺失返回 null。 */
function errorDetailsOfState(view: KernelSessionStateParsed): Record<string, unknown> | null {
  const terminal = view.terminal
  if (terminal && isPlainRecord(terminal.error_details)) return terminal.error_details
  const raw = view as Record<string, unknown>
  if (isPlainRecord(raw.error_details)) return raw.error_details
  if (isPlainRecord(raw.terminal_error_details)) return raw.terminal_error_details
  return null
}

/** 上下文溢出可行动文案（含原码）；非上下文溢出返回 null（交回既有映射，不回归）。 */
function describeKernelContextOverflowFailure(errorCode: unknown, errorDetails: unknown): string | null {
  const code = typeof errorCode === 'string' ? errorCode.trim() : ''
  const details = isPlainRecord(errorDetails) ? errorDetails : null
  const category = details && typeof details.category === 'string' ? details.category.trim() : ''
  if (code !== KERNEL_CONTEXT_OVERFLOW_CODE && category !== KERNEL_CONTEXT_OVERFLOW_CATEGORY) return null
  const parts: string[] = []
  if (details) {
    const promptTokens = asNonNegativeInt(details.prompt_tokens)
    const limitContext = asNonNegativeInt(details.limit_context)
    if (promptTokens !== null && limitContext !== null && limitContext > 0) {
      parts.push(`当前约 ${promptTokens} / 上限 ${limitContext} tokens`)
    }
    const httpStatus = asNonNegativeInt(details.http_status)
    if (httpStatus !== null && httpStatus > 0) parts.push(`HTTP ${httpStatus}`)
    if (typeof details.message === 'string' && details.message.trim()) {
      const compact = details.message.trim().replace(/\s+/g, ' ')
      parts.push(compact.length > 160 ? `${compact.slice(0, 160)}…` : compact)
    }
  }
  return parts.length
    ? `${KERNEL_CONTEXT_OVERFLOW_ACTION_MESSAGE}（${parts.join('；')}）`
    : KERNEL_CONTEXT_OVERFLOW_ACTION_MESSAGE
}

/**
 * Phase0（2026-12-11，变更档 20261211_模块8_anyaforger-Phase0-cherry止血.md）：
 * `idle` 下的租约回收原因提取（可选字段，缺失返回空串，不猜测）。
 *
 * 对齐 K3：优先 `last_status_reason`；兼容等价 `status_reason` 与嵌套 `last_status.reason`。
 * 仅消费「非终态 idle」状态字段——终态 reason 已由 `terminalReasonOfState` 处理，不混用。
 * 旧 view 无这些字段 → 返回空串，调用方回退现有 `'stalled'` 行为（保持兼容）。
 */
function idleReclaimReasonOfState(view: KernelSessionStateParsed): string {
  const direct = (asString(view.last_status_reason) || asString(view.status_reason)).trim()
  if (direct) return direct
  const lastStatus = view.last_status
  if (isPlainRecord(lastStatus)) {
    const nested = asString(lastStatus.reason).trim()
    if (nested) return nested
  }
  return ''
}

/**
 * 2026-12-15（GAP-04/08）：`/state` 视图是否表明会话正在等待人类回答。
 * 只读消费既有可选字段（契约 1.3.0 `suspend_kind=question` / `liveness=suspended`，兼容
 * `awaitingHuman`/`awaiting_human`）；缺失返回 false，不猜测。终态/idle 判定优先级在调用方保留。
 */
function awaitingHumanOfState(view: KernelSessionStateParsed): boolean {
  // C1（2026-12-15）：canonical 四轴优先（axes.suspend_kind=question）；兼容顶层字段/旧别名。
  const axes = canonicalAxesOfView(view)
  if (axes.suspend_kind === 'question') return true
  if (asString(view.suspend_kind) === 'question') return true
  if (view.awaitingHuman === true || view.awaiting_human === true) return true
  return false
}

/**
 * Phase0（2026-12-11）：租约回收的语义化文案。
 * 明确「被租约回收/中断」——**不得**把「看不见」渲染成「已失败 / 已结束」（unknown ≠ dead）。
 * #7 G-2-A（2026-12-12）：reclaimed 呈现「中断(可续)」，**不再**写「失败关闭」/「终态丢失」
 * （§七-5「中断(可续) 显式可见」；中断=可续事实，非 failed 终态）。
 * C1（2026-12-15）：对齐核 v2 回收（interrupted(resumable=true) + 自动续跑）与 M1 policy `fence`：
 * `lease_expired` 仅 fencing（非死亡证据），不再据此 abort；按「中断(可续)」等待自动续跑。
 */
function leaseReclaimMessage(reason: string): string {
  return `Eureka 回合租约回收/围栏（reason=${reason}）：执行租约到期且未续，fencing 仅表示租约失效（非死亡证据，unknown≠dead）；按「中断(可续)」处理，等待自动续跑（非 failed 终态、非失败关闭）`
}

/** 终止事件识别：原生 `session.terminal` / compat terminal-bearing `session.idle`；其余返回 null。 */
function mirrorTerminalEventOf(event: KernelEvent): MirrorTerminalEvent | null {
  const type = asString(event.type)
  const terminal = mirrorTerminalObjectOf(event)
  const hasTerminal = Object.keys(terminal).length > 0
  let source: 'terminal' | 'idle_terminal'
  if (type === 'session.terminal') {
    source = 'terminal'
  } else if (
    type === 'session.idle' &&
    (asString(fieldOf(event, 'source_type')) === 'session.terminal' || hasTerminal)
  ) {
    source = 'idle_terminal'
  } else {
    return null
  }
  const seq =
    asNonNegativeInt(fieldOf(event, 'seq')) ??
    asNonNegativeInt(fieldOf(event, 'terminal_seq')) ??
    asNonNegativeInt(terminal.seq) ??
    asNonNegativeInt(terminal.terminal_seq)
  const terminalReason =
    asString(fieldOf(event, 'terminal_reason')) ||
    asString(fieldOf(event, 'reason')) ||
    asString(terminal.reason) ||
    asString(terminal.terminal_reason)
  const terminalId =
    asString(fieldOf(event, 'terminal_event_id')) ||
    asString(fieldOf(event, 'event_id')) ||
    asString(event.id) ||
    asString(terminal.event_id)
  return { source, terminalReason, seq, terminalId }
}

/**
 * W1b：从核事件提取 run 身份（优先核 `run_id`；否则 `run_start_seq` → `rs<seq>`）。
 * 缺失返回 null（调用方使用主进程 epoch 回退，不猜测）。
 */
function runIdOfKernelEvent(event: KernelEvent): string | null {
  const runId = asString(fieldOf(event, 'run_id')).trim()
  if (runId) return runId
  const runStartSeq = asNonNegativeInt(fieldOf(event, 'run_start_seq'))
  if (runStartSeq !== null) return `rs${runStartSeq}`
  return null
}

/**
 * W1b：从核 `/state` 视图提取 run 身份（优先核 `run_id`；否则 `run_start_seq` /
 * `terminal.run_start_seq` → `rs<seq>`）。缺失返回 null。
 */
function runIdOfKernelStateView(view: KernelSessionStateParsed): string | null {
  const runId = asString(view.run_id).trim()
  if (runId) return runId
  const terminal = view.terminal
  const runStartSeq =
    asNonNegativeInt(view.run_start_seq) ??
    (terminal ? asNonNegativeInt(terminal.run_start_seq) : null)
  if (runStartSeq !== null) return `rs${runStartSeq}`
  return null
}

/**
 * A1（2026-12-10 运行态幂等修复）：核 `terminal_reason` → natural-settle 终态（仅自然完成/自然失败）。
 *
 * 语义表（组级契约冻结）：completed ⇒ succeeded；failed / error* / model_* ⇒ failed(error)；
 * interrupted / human_aborted / cancelled 属**停止语义** ⇒ null（交 stop-confirmed /
 * cascade-complete 既有发射点，不在此层抢发）。词表外 ⇒ null（fail-closed，不冒充）。
 */
function naturalSettleTerminalOf(
  terminalReason: string
): { terminal: SubagentTerminalValue; reason?: SubagentTerminalReason } | null {
  const reason = typeof terminalReason === 'string' ? terminalReason.trim().toLowerCase() : ''
  if (reason === 'completed') return { terminal: 'succeeded' }
  if (
    reason === 'failed' ||
    reason === 'error' ||
    reason.startsWith('error') ||
    reason.startsWith('model_')
  ) {
    return { terminal: 'failed', reason: 'error' }
  }
  return null
}

/** 终止 id 去重（返回 true = 已处理过）。FIFO 封顶 CAP，防集合单调增长。 */
function markKernelBusyMirrorTerminalSeen(terminalId: string): boolean {
  if (!terminalId) return false
  if (kernelBusyMirrorTerminalIdSet.has(terminalId)) return true
  kernelBusyMirrorTerminalIdSet.add(terminalId)
  kernelBusyMirrorTerminalIds.push(terminalId)
  while (kernelBusyMirrorTerminalIds.length > KERNEL_BUSY_MIRROR_TERMINAL_ID_CAP) {
    const dropped = kernelBusyMirrorTerminalIds.shift()
    if (dropped) kernelBusyMirrorTerminalIdSet.delete(dropped)
  }
  return false
}

/** 增量落账（`status` / `terminal` / `idle_terminal` 同路径；seeding 窗口入 pending delta）。 */
function recordKernelBusyMirrorDelta(
  sid: string,
  busy: boolean,
  status: string,
  source: MirrorEventSource,
  terminalReason: string,
  seq: number | null
): void {
  if (kernelBusyMirrorSeeding) {
    kernelBusyMirrorPendingDeltas.push({ sid, busy })
    f20MirrorDiag('F20-MIRROR-DIAG evt', () => ({
      sid, status, busy, seeding: true, source, terminalReason, seq, t: Date.now()
    }))
    f02R9b('mirror_event', { sid, status, busy, seeding: true, source, seq })
    return
  }
  if (busy) kernelBusyMirror.busy.add(sid)
  else kernelBusyMirror.busy.delete(sid)
  f20MirrorDiag('F20-MIRROR-DIAG evt', () => ({
    sid, status, busy, seeding: false, source, terminalReason, seq, t: Date.now()
  }))
  f02R9b('mirror_event', { sid, status, busy, seeding: false, source, seq })
  notifyKernelBusyMirrorWaiters(sid)
}

/**
 * 事件 → mirror 增量（T-13：只认核原生 `session.status` + 终止事件；其余不产生证据）。
 * 终止事件（`session.terminal` / terminal-bearing `session.idle`）? busy=false：
 * - per-sid 单调 seq 守卫：`seq <= lastAppliedTerminalSeq` 不产生证据（陈旧 terminal 不误清新 run）；
 * - terminal id 有界去重：同终止重复帧不重复处理；
 * - seq 不可得 ? 按流序接受（日志 `seq=null`），后续 `session.status(busy)` 仍必须能重新加入。
 */
function applyKernelBusyMirrorEvent(event: KernelEvent): void {
  if (!STOP_BUSY_PUSH_ENABLED) return
  const terminalEvent = mirrorTerminalEventOf(event)
  if (terminalEvent) {
    const sid = asString(fieldOf(event, 'sessionID')) || asString(fieldOf(event, 'aggregate_id'))
    if (!sid) return
    if (markKernelBusyMirrorTerminalSeen(terminalEvent.terminalId)) {
      f20MirrorDiag('F20-MIRROR-DIAG evt', () => ({
        sid,
        status: 'terminal',
        busy: kernelBusyMirror.busy.has(sid),
        seeding: kernelBusyMirrorSeeding,
        source: terminalEvent.source,
        terminalReason: terminalEvent.terminalReason,
        seq: terminalEvent.seq,
        duplicate: true,
        t: Date.now()
      }))
      return
    }
    if (terminalEvent.seq !== null) {
      const lastSeq = kernelBusyMirrorLastTerminalSeq.get(sid)
      if (lastSeq !== undefined && terminalEvent.seq <= lastSeq) {
        f20MirrorDiag('F20-MIRROR-DIAG evt', () => ({
          sid,
          status: 'terminal',
          busy: kernelBusyMirror.busy.has(sid),
          seeding: kernelBusyMirrorSeeding,
          source: terminalEvent.source,
          terminalReason: terminalEvent.terminalReason,
          seq: terminalEvent.seq,
          stale: true,
          t: Date.now()
        }))
        return
      }
      kernelBusyMirrorLastTerminalSeq.set(sid, terminalEvent.seq)
    }
    recordKernelBusyMirrorDelta(
      sid,
      false,
      'terminal',
      terminalEvent.source,
      terminalEvent.terminalReason,
      terminalEvent.seq
    )
    return
  }
  // R15 round2 · F2（Q-A=A，2026-11-24 人类裁决）：legacy 原生 `session.idle`（无 terminal 载荷，
  // 未被上方 terminal 分支消费）**只作唤醒信号**——唤醒 stop-confirm 等待者令其下一拍取 fresh
  // 核快照复核。唤醒 ≠ 证据：**不更新 mirror busy、不构造 idle 证据**（mirror 仅由真实核观测 /
  // 终止事件更新；`session.idle` 绝不作为 idle/停止证据）。
  if (event.type === 'session.idle') {
    const idleSid = asString(fieldOf(event, 'sessionID')) || asString(fieldOf(event, 'aggregate_id'))
    if (idleSid) notifyKernelBusyMirrorWaiters(idleSid)
    return
  }
  if (event.type !== 'session.status') return
  const sid = asString(fieldOf(event, 'sessionID'))
  if (!sid) return
  const status = asString(fieldOf(event, 'status'))
  let busy: boolean
  if (status === 'busy' || status === 'retry') busy = true
  else if (status === 'idle') busy = false
  else return // 未知状态 ? 不产生证据（不构造任何态）
  recordKernelBusyMirrorDelta(sid, busy, status, 'status', '', null)
}

/** 以**真实核快照**重置 mirror 基线，并叠加 seed 窗口内到达的事件增量（不构造任何非真实态）。 */
function seedKernelBusyMirrorFrom(ids: string[]): void {
  if (!STOP_BUSY_PUSH_ENABLED) return
  const snapshot = new Set(ids)
  for (const delta of kernelBusyMirrorPendingDeltas) {
    if (delta.busy) snapshot.add(delta.sid)
    else snapshot.delete(delta.sid)
  }
  kernelBusyMirrorPendingDeltas = []
  kernelBusyMirror.busy = snapshot
  kernelBusyMirror.ready = true
  kernelBusyMirror.seededAt = Date.now()
  f20MirrorDiag('F20-MIRROR-DIAG seed', () => ({ n: snapshot.size, busy: [...snapshot], t: Date.now() }))
}

/** W1-E2 观测面（测试/取证）：mirror 真实状态快照（只读；不产生任何事件语义）。 */
export interface KernelBusyMirrorSnapshotForTest {
  ready: boolean
  seededAt: number
  seeding: boolean
  busy: string[]
  lastTerminalSeq: Record<string, number>
  terminalIdCount: number
}
export function __getKernelBusyMirrorSnapshotForTest(): KernelBusyMirrorSnapshotForTest {
  const lastTerminalSeq: Record<string, number> = {}
  for (const [sid, seq] of kernelBusyMirrorLastTerminalSeq) lastTerminalSeq[sid] = seq
  return {
    ready: kernelBusyMirror.ready,
    seededAt: kernelBusyMirror.seededAt,
    seeding: kernelBusyMirrorSeeding,
    busy: [...kernelBusyMirror.busy],
    lastTerminalSeq,
    terminalIdCount: kernelBusyMirrorTerminalIdSet.size
  }
}

/**
 * O11(i) 证据通道：近实时 busy 判定（`pollBusy` 三态契约不变——见 `ChildSessionCoordinator`
 * `StopOptions.pollBusy`）。快路径 = in-process mirror（无 HTTP）；未就绪 / 过期 / 断连（ready
 * 由连接边沿置 false）? 回退 coalesced（真实核响应）；不可达 ? 'unknown'（T-13：unknown ≠ 已停）。
 */
export async function probeKernelBusyNearRealTime(
  sid: string,
  options: KernelBusyReadOptions = {}
): Promise<boolean | 'unknown'> {
  const fresh = options.fresh === true
  const age = Date.now() - kernelBusyMirror.seededAt
  const mirrorAuthoritative =
    STOP_BUSY_PUSH_ENABLED &&
    kernelBusyMirror.ready &&
    Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS
  if (mirrorAuthoritative) {
    // 权威：mirror 只反映真实核观测；absent ? 确证 idle（与核 busy 集口径一致）。
    const r = kernelBusyMirror.busy.has(sid)
    // R15 W1-E3：fresh 请求下 mirror **busy** 可直接返回（busy 只会让停止确认继续轮询）；
    // mirror **idle** 不得单独作为结算证据——必须再取一次 fresh 核快照复核（见下方回退腿）。
    if (!fresh || r) {
      f20MirrorDiag('F20-MIRROR-DIAG probe', () => ({
        sid,
        branch: fresh ? 'fast-fresh' : 'fast',
        result: r,
        ready: true,
        ageMs: age,
        t: Date.now()
      }))
      f02R9b('mirror_probe', { sid, branch: fresh ? 'fast-fresh' : 'fast', result: r, ageMs: age })
      return r
    }
  }
  // 回退 coalesced（真实核响应；经 getKernelBusySessionIds 顺带重播种 mirror）。
  // R15 W1-E3：fresh ? 回退腿 bypass 120ms 主进程 TTL + 桥 500ms 微缓存。
  try {
    const __t = Date.now()
    const ids = await getKernelBusySessionIdsCoalesced({ fresh })
    const r = ids.includes(sid)
    f20MirrorDiag('F20-MIRROR-DIAG probe', () => ({
      sid,
      branch: fresh ? (mirrorAuthoritative ? 'fresh-confirm' : 'fallback-fresh') : 'fallback',
      result: r,
      ready: kernelBusyMirror.ready,
      ageMs: age,
      t: Date.now()
    }))
    f02R9b('mirror_probe', {
      sid,
      branch: fresh ? (mirrorAuthoritative ? 'fresh-confirm' : 'fallback-fresh') : 'fallback',
      result: r,
      ageMs: age,
      d: Date.now() - __t,
      n: ids.length
    })
    return r
  } catch {
    f20MirrorDiag('F20-MIRROR-DIAG probe', () => ({
      sid,
      branch: fresh ? 'fresh-unknown' : 'fallback-unknown',
      result: 'unknown',
      ready: kernelBusyMirror.ready,
      ageMs: age,
      t: Date.now()
    }))
    f02R9b('mirror_probe', {
      sid,
      branch: fresh ? 'fresh-unknown' : 'fallback-unknown',
      result: 'unknown',
      ageMs: age
    })
    return 'unknown' as const
  }
}

/**
 * R15 W1-E11：单次停止（一个停止确认闭环）的**有界 fresh 复核**预算状态。
 *
 * 一个实例由 `stopGovernanceChild` 每次停止创建、跨全部确认拍复用 ? 上限严格「每 stop」；
 * 缺省传参（不传）= 每次调用新建一个一次性状态 ? 单调用行为与 E3 逐字一致。
 */
export interface StopBusyProbeState {
  /** mirror 判 busy 的拍数（本 stop 内）。 */
  busyPolls: number
  /** 已消耗的 fresh 复核次数（本 stop 内，硬上限 `STOP_FRESH_RECHECK_MAX`）。 */
  freshUsed: number
  /** 上次复核发起时刻（ms）——间隔门。 */
  lastFreshAt: number
  /** 在途复核（并发闸：同一时刻至多一个）。 */
  inflightFresh: Promise<boolean | 'unknown'> | null
}

export function createStopBusyProbeState(): StopBusyProbeState {
  return { busyPolls: 0, freshUsed: 0, lastFreshAt: 0, inflightFresh: null }
}

/**
 * 一次有界 fresh 核快照（`?fresh=1`，bypass 主进程 120ms TTL + 桥 500ms 微缓存）。
 * 窗口 `STOP_FRESH_RECHECK_TIMEOUT_MS`；超时/失败 ? `'unknown'`（调用方不得伪造 idle）。
 * 底层请求不取消——落地后照常重播种 mirror（真实核观测）。
 */
function readKernelBusyFreshBounded(sid: string): Promise<boolean | 'unknown'> {
  const read = getKernelBusySessionIdsCoalesced({ fresh: true }).then(
    (ids) => (ids.includes(sid) ? true : false),
    () => 'unknown' as const
  )
  if (!(STOP_FRESH_RECHECK_TIMEOUT_MS > 0)) return read
  return new Promise<boolean | 'unknown'>((resolve) => {
    let settled = false
    const timer = setTimeout(() => {
      if (settled) return
      settled = true
      resolve('unknown')
    }, STOP_FRESH_RECHECK_TIMEOUT_MS)
    read.then((value) => {
      clearTimeout(timer)
      if (settled) return
      settled = true
      resolve(value)
    })
  })
}

/**
 * R15 W1-E3（2026-11-18，变更档 20261118_模块0_停止确认fresh读.md）：停止确认专用探针。
 *
 * 契约：mirror 快路径返回 false（idle）时**必须**再取一次 fresh 核快照复核（见
 * `probeKernelBusyNearRealTime(sid, {fresh:true})`）；fresh 说 busy ? true（继续轮询，
 * 不得结算）；fresh 不可达 ? 'unknown'（不得当已停）。非停止路径不得使用本函数。
 *
 * R15 W1-E11（2026-11-18，变更档 20261118_模块0_停止有界fresh复核.md）：mirror 判 **busy**
 * 时补一条**有界** fresh 复核腿（缺陷 = busy 侧无第二证据源，只能等 mirror 过期）：
 * - 触发：本 stop 内 mirror busy 已达 `AFTER_BUSY_POLLS` 拍 ∧ 已用 < `MAX` ∧ 距上次 ≥
 *   `MIN_INTERVAL_MS` ∧ 无在途；
 * - 语义：fresh 明确 idle ? false（可结算）；明确 busy ? true（继续轮询）；
 *   超时/不可达 ? true（保持 mirror busy 原语义，**绝不伪造 idle**）；
 * - 边界：mirror idle / 非权威腿仍走 E3 原语义，且**不消耗** busy 复核预算。
 */
/** R15 round2 · F1 停止探测选项（Q-B=A，2026-11-24 人类裁决）。 */
export interface StopBusyProbeOptions {
  /** 首拍 mirror busy 亦允许一次有界 fresh 复核（仅停止确认路径传入）。
   *  缺省 false ? 与 E11 / N1 逐字一致（默认行为不变；`r15Negative` N1 首拍零 fresh 语义保真）。 */
  forceFreshFirstOnBusy?: boolean
}

export function probeKernelBusyForStop(
  sid: string,
  state: StopBusyProbeState = createStopBusyProbeState(),
  options: StopBusyProbeOptions = {}
): Promise<boolean | 'unknown'> {
  const mirrorBusy =
    STOP_BUSY_PUSH_ENABLED &&
    kernelBusyMirror.ready &&
    Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&
    kernelBusyMirror.busy.has(sid)
  if (!mirrorBusy) {
    // E3 原语义（逐字不变）：mirror idle / 非权威 ? fresh 核快照复核才允许结算。
    return probeKernelBusyNearRealTime(sid, { fresh: true })
  }
  state.busyPolls += 1
  // R15 round2 · F1（Q-B=A）：停止确认首拍（busyPolls===1）在 opt-in 下亦取一次有界 fresh，
  // 消除「首拍仅回显陈旧 mirror busy、无权 fresh」的 T1 尾；仍受 MAX / 间隔 / 单在途约束。
  // 默认（不传 options）= false ? E11 / N1 行为逐字不变。
  const forceFirst = options.forceFreshFirstOnBusy === true && state.busyPolls === 1
  const mayRecheck =
    STOP_FRESH_RECHECK_MAX > 0 &&
    state.freshUsed < STOP_FRESH_RECHECK_MAX &&
    (forceFirst ||
      (STOP_FRESH_RECHECK_AFTER_BUSY_POLLS > 0 && state.busyPolls >= STOP_FRESH_RECHECK_AFTER_BUSY_POLLS)) &&
    Date.now() - state.lastFreshAt >= STOP_FRESH_RECHECK_MIN_INTERVAL_MS
  if (!mayRecheck || state.inflightFresh) {
    // 未达触发拍数 / 已用尽上限 / 间隔未到 / 有在途 ? 回显 mirror 观测（继续轮询，不新增请求）。
    return Promise.resolve(true)
  }
  state.freshUsed += 1
  state.lastFreshAt = Date.now()
  const fresh = readKernelBusyFreshBounded(sid)
  state.inflightFresh = fresh
  return fresh.then((r) => {
    if (state.inflightFresh === fresh) state.inflightFresh = null
    f20MirrorDiag('F20-MIRROR-DIAG probe', () => ({
      sid,
      branch: 'bounded-fresh',
      result: r,
      ready: true,
      used: state.freshUsed,
      polls: state.busyPolls,
      t: Date.now()
    }))
    f02R9b('mirror_probe', {
      sid,
      branch: 'bounded-fresh',
      result: r,
      used: state.freshUsed,
      polls: state.busyPolls
    })
    // 'unknown'（超时/不可达）? 保持 mirror busy 语义（true）；绝不当已停。
    return r === 'unknown' ? true : r
  })
}

/**
 * D2-main（F20 Wave2 Track M，2026-10-12，变更档 20261012_模块0_F20RT主进程运行态修复批.md）：
 * 按 cherry 会话 id 查询核运行态（busy 查询 IPC 的 service 腿，方案 c）。
 * - 无映射（含映射行缺 agentSessionId）? {running:false, source:'no-mapping'}；
 * - 有映射 ? `probeKernelBusyNearRealTime`：true ? running:true（在飞）；false ? running:false
 *   （确证 idle——mirror 只反映真实核观测，absent 即确证）；'unknown' ? {running:false,
 *   source:'unknown'}（不假 busy——probe 异常/不可达时保守按未运行处理，与 envelope
 *   fail-open 语义一致）；
 * - source = probe 实际路径（mirror 快路径 / HTTP fallback）——probe 不暴露路径时统一
 *   'mirror'（勿过度工程，审计字段仅为区分 no-mapping/unknown 主语义）。
 *
 * W3b（2026-10-12，变更档 20261012_模块0_F20RT在飞映射补腿批.md）：三级解析——持久映射
 * （上述 probe 逻辑，优先级与语义不变）→ **在飞源**（`sessionRelay.findActiveByCherryId`：
 * 首回合在飞窗持久映射缺席〔persistAgentSessionId 回合末回写，w3_live 实证〕时按本进程
 * turn 真相供能；命中 ? {running:true, kernelSessionId, source:'active-turn'}——在飞即运行，
 * 无须再 probe busy：activeTurns 与 turn 生命周期同界、严格新于 mirror/HTTP 观测，probe 反
 * 引入 HTTP 依赖与 unknown 失败面）→ 都无 ? no-mapping 现状。
 */
export interface SessionRunningState {
  running: boolean
  kernelSessionId?: string
  source: 'mirror' | 'http' | 'active-turn' | 'no-mapping' | 'unknown'
}
export async function getSessionRunningState(cherrySessionId: string): Promise<SessionRunningState> {
  const mapping = await sessionService.getKernelSessionMapping(cherrySessionId)
  if (mapping?.agentSessionId) {
    let probed: boolean | 'unknown'
    try {
      probed = await probeKernelBusyNearRealTime(mapping.agentSessionId)
    } catch {
      // probe 契约本身吞异常落 'unknown'；此处兜底为同语义（不假 busy）。
      return { running: false, kernelSessionId: mapping.agentSessionId, source: 'unknown' }
    }
    if (probed === 'unknown') {
      return { running: false, kernelSessionId: mapping.agentSessionId, source: 'unknown' }
    }
    return { running: probed, kernelSessionId: mapping.agentSessionId, source: 'mirror' }
  }
  // W3b 第②级：持久映射缺席/指针空 ? 在飞源（本进程 GUI turn 真相）
  const inFlight = sessionRelay.findActiveByCherryId(cherrySessionId)
  if (inFlight) {
    return { running: true, kernelSessionId: inFlight.kernelSessionId, source: 'active-turn' }
  }
  return { running: false, source: 'no-mapping' }
}

/** mirror 事件源注销句柄（幂等接线用）。 */
let stopBusyMirrorUntap: (() => void) | null = null
/** 注册 mirror 事件源（GES tap；幂等防重——与 startKernelMirrorRegistration 同款纪律）。 */
export function startStopBusyMirror(): void {
  stopStopBusyMirror()
  if (!STOP_BUSY_PUSH_ENABLED) return
  stopBusyMirrorUntap = globalEventStream.tap((event) => applyKernelBusyMirrorEvent(event))
}
/** 停用 + 复位 mirror（幂等；测试隔离与接线重启用）。 */
export function stopStopBusyMirror(): void {
  if (stopBusyMirrorUntap) {
    stopBusyMirrorUntap()
    stopBusyMirrorUntap = null
  }
  kernelBusyMirror.busy = new Set()
  kernelBusyMirror.ready = false
  kernelBusyMirror.seededAt = 0
  kernelBusyMirrorSeeding = false
  kernelBusyMirrorPendingDeltas = []
  kernelBusyMirrorLastTerminalSeq.clear()
  kernelBusyMirrorTerminalIds.length = 0
  kernelBusyMirrorTerminalIdSet.clear()
}

/**
 * F20 W2 / O11(i)：GES 连接态边沿 → busy mirror 权威性。断（connected=false）? 置 not-ready
 * （断窗可能丢 session.status 事件，旧态不得继续据以判 idle）；重连后由下一次 seed 恢复权威。
 * （与 F17 R5 onConnectionChange 同源边沿；此处只读边沿值，无新增网络动作。）
 */
function onKernelStreamConnectionChange(connected: boolean): void {
  if (!connected) {
    kernelBusyMirror.ready = false
    return
  }
  // R17 K2：GES 重连边沿（断窗丢帧对口）→ 单发缺口自愈（单飞/退避/封顶见 runKernelMirrorGapHealOnce；
  // deps 未接线 = 零动作）。断窗漏收的 session.created 于此补登记。
  const healDeps = kernelMirrorHealDeps
  if (healDeps) {
    void runKernelMirrorGapHealOnce(healDeps.listKernelSessions).catch((error) => {
      logger.warn('kernel mirror reconnect-edge heal error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
  }
}

/**
 * 核真相 busy 会话 id 全集（D-B6-F，2026-09-24，f13 B6 支线）。
 *
 * 桥接 `GET /api/session/status`（薄封装核 GET /session/status——fetch_session_busy
 * 同源真相）。用途 = E17 门控状态源核 busy 腿：桥接直驱回合（与产品 sendKernelPrompt
 * 同端点）不经渲染层 relay 登记，核状态表是驱动方无关的唯一权威。
 *
 * 不吞异常——不可达/超时/非 2xx/形状非法直接上抛，由门控侧
 * createSessionRegistryGateSource 整体 fail-closed（E17.1：无证据即保守锁）。
 *
 * F20 W2 / O11(i)：作为**真实核观测**顺带重播种 busy mirror（零新增 fetch；seed 窗口内
 * 事件增量缓存叠加）。失败路径不构造任何态（mirror 保持原状，由 probe 回退/落 'unknown'）。
 *
 * R15 W1-E3：`{fresh:true}` ? 桥 `?fresh=1`（bypass 桥 500ms 读微缓存；停止确认专用）。
 */
/** R15 W1-E3：显式新鲜读取选项（停止确认专用）。缺省 = 逐字节旧行为。 */
export interface KernelBusyReadOptions {
  /** true ? 请求桥 `?fresh=1`（跳过桥 500ms 微缓存；允许加入同刻在途请求）。 */
  fresh?: boolean
}

export async function getKernelBusySessionIds(
  options: KernelBusyReadOptions = {}
): Promise<string[]> {
  kernelBusyMirrorSeeding = STOP_BUSY_PUSH_ENABLED
  kernelBusyMirrorPendingDeltas = []
  try {
    const path = options.fresh ? '/api/session/status?fresh=1' : '/api/session/status'
    const response = await eurekaLocalFetch(`${resolveBridgeBaseUrl()}${path}`, {
      signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS)
    })
    if (!response.ok) {
      throw new Error(`kernel busy status HTTP ${response.status}`)
    }
    const body = (await response.json().catch(() => null)) as { data?: unknown } | null
    const ids = body?.data
    if (!Array.isArray(ids) || ids.some((id) => typeof id !== 'string')) {
      throw new Error('kernel busy status payload shape invalid (expect {data: string[]})')
    }
    seedKernelBusyMirrorFrom(ids)
    return ids
  } finally {
    kernelBusyMirrorSeeding = false
    kernelBusyMirrorPendingDeltas = []
  }
}

/**
 * R15 B-3（2026-10-11，候选收窄）：核 busy 快照**同窗单飞**——仅合并并发在途请求，
 * **无 TTL 复用**（与「停止链专用」`getKernelBusySessionIdsCoalesced` 的 TTL 缓存不同：
 * 门控面每次新取真实真相，本包装只去重同一时刻的重复请求）。用于 E17 门控 E2 腿
 * （`settleTaskChildFromKernelTruth`）：全表扫描并发时多子同时进 E2 ? busy 端点
 * 至多 1 在途（原逐子各发一次 / 1315 并发，桥 24 worker 槽饱和放大源之一）。
 * 失败不上抛缓存（finally 清理在途引用；调用方照常按失败关闭）。
 */
let kernelBusySingleFlight: Promise<string[]> | null = null
export function getKernelBusySessionIdsSingleFlight(): Promise<string[]> {
  if (kernelBusySingleFlight) return kernelBusySingleFlight
  const tracked = getKernelBusySessionIds().finally(() => {
    if (kernelBusySingleFlight === tracked) kernelBusySingleFlight = null
  })
  kernelBusySingleFlight = tracked
  return tracked
}

// ---- F20 B8 / C1（2026-10-08）：核 busy 快照同窗合并（停止链专用）----------------------
// 单飞：并发的停止链调用共享同一在途 GET（多子 confirm 轮询 / 预检腿③ / cascade 快照）；
// 短 TTL：近同时（非在途）的调用复用最近一次**真实**快照。**只缓存真实响应，绝不构造 idle**
// ? 「恒 busy 不得误报 idle」结构性成立；错误不上抛缓存（fail-closed，调用方按 'unknown'）。
// 门控面（idePanelWiring.listKernelBusySessionIds）继续走全新鲜 `getKernelBusySessionIds`。
interface KernelBusySnapshot {
  ids: string[]
  at: number
}
let kernelBusySnapshotCache: KernelBusySnapshot | null = null
let kernelBusySnapshotInflight: Promise<string[]> | null = null

export async function getKernelBusySessionIdsCoalesced(
  options: KernelBusyReadOptions = {}
): Promise<string[]> {
  if (STOP_BUSY_COALESCE_MS <= 0) return getKernelBusySessionIds(options)
  if (options.fresh) {
    // R15 W1-E3：fresh 跳过 120ms TTL 缓存读（停止确认必须新鲜）；同刻在途请求仍可单飞
    // （在途 = 新数据，非旧缓存）。fresh 结果照常刷新缓存（真实核观测）。
    if (kernelBusySnapshotInflight) return kernelBusySnapshotInflight
    const inflightFresh = getKernelBusySessionIds({ fresh: true }).then(
      (ids) => {
        kernelBusySnapshotCache = { ids, at: Date.now() }
        kernelBusySnapshotInflight = null
        return ids
      },
      (error) => {
        kernelBusySnapshotInflight = null
        throw error
      }
    )
    kernelBusySnapshotInflight = inflightFresh
    return inflightFresh
  }
  const now = Date.now()
  if (kernelBusySnapshotCache && now - kernelBusySnapshotCache.at <= STOP_BUSY_COALESCE_MS) {
    return kernelBusySnapshotCache.ids
  }
  if (kernelBusySnapshotInflight) return kernelBusySnapshotInflight
  const inflight = getKernelBusySessionIds().then(
    (ids) => {
      kernelBusySnapshotCache = { ids, at: Date.now() }
      kernelBusySnapshotInflight = null
      return ids
    },
    (error) => {
      kernelBusySnapshotInflight = null
      throw error
    }
  )
  kernelBusySnapshotInflight = inflight
  return inflight
}

// ---- F701-a INT-W13 HOST（2026-11-16）：V2 `/state` + `/active` 主进程消费 -----------
// 桥端点（BP/TX 已交付，生产端契约见 u0_http_bridge.py:5023/5061）：
//   GET /api/session/{id}/state -> {data: SessionStateView}
//   GET /api/session/active     -> {data: {session_ids, observed_at_ms, source, stale}}
// 失败语义 fail-closed：非 2xx / 超时 / 畸形 JSON / 形状不符一律抛 typed error——
// **不得**把失败当空对象/空集合（静默错误：空 ids 会被下游误读为「确证无活动」）。

/** `/state` 与 `/active` 单次请求上限（5s；与候选契约 §4.13/§4.16 短请求口径一致）。 */
export const KERNEL_SESSION_VIEW_TIMEOUT_MS: number = Number(
  process.env.EUREKA_KERNEL_VIEW_TIMEOUT_MS ?? 5_000
)

export type KernelSessionViewErrorCode = 'http_status' | 'timeout' | 'network' | 'shape'

/** 桥接视图读取的 typed error（IPC 层据此返回 `{ok:false,error}`，不跨 IPC 抛裸异常）。 */
export class KernelSessionViewError extends Error {
  readonly code: KernelSessionViewErrorCode
  constructor(code: KernelSessionViewErrorCode, message: string) {
    super(message)
    this.name = 'KernelSessionViewError'
    this.code = code
  }
}

/** canonical 四轴枚举（public/schema/session/session_lifecycle.schema.json 2.0.0 / session_state_view 1.4.0 axes）。 */
export type KernelLifecycleAxis = 'starting' | 'running' | 'completed' | 'failed' | 'interrupted'
export type KernelLivenessAxis = 'active' | 'suspended' | 'stalled'
export type KernelSuspendKindAxis = 'task' | 'question' | 'io' | 'phase'
export type KernelTransportAxis = 'normal' | 'reconnecting' | 'abnormal' | 'disconnected_confirmed'

/**
 * C1（2026-12-15，anyaforger-full-wiring FC6）：归一后的 canonical 轴快照。
 * 仅显式字段参与；缺失=null（不臆测/不伪造）。`terminal_resumable` 三态：
 * true=可续 / false=用户显式 stop 永久不可续 / null=不可判定（含 legacy 未回填，不得解释为 true/false）。
 */
export interface KernelCanonicalAxes {
  lifecycle: KernelLifecycleAxis | null
  liveness: KernelLivenessAxis | null
  suspend_kind: KernelSuspendKindAxis | null
  transport: KernelTransportAxis | null
  terminal_resumable: boolean | null
}

/** V2 `SessionStateView` 的最小消费面（其余字段原样透传，消费方按需读取）。 */
export interface KernelSessionStateParsed {
  session_id: string
  state: string
  terminal: Record<string, unknown> | null
  terminal_confirmed: boolean
  /** C1：parseKernelSessionStateData 归一后的 canonical 四轴（`axes` 优先于顶层 6 键）。 */
  canonical_axes?: KernelCanonicalAxes
  [key: string]: unknown
}

/**
 * WP4（2026-12-09）：`reconcileTurnState` 的可选出参（add-only）。
 * 用于在不改变既有「字符串返回值」回归契约的前提下，把失败终态的语义化文案带回调用方。
 * 仅在返回 `'failed'` 时填充 `failedMessage`；其余分支不动。
 */
interface ReconcileTurnDetail {
  failedMessage?: string
  /**
   * Phase0（2026-12-11，变更档 20261211_模块8_anyaforger-Phase0-cherry止血.md）：
   * `/state` 视图在 `idle` 下暴露了租约回收原因（`last_status_reason==='lease_expired'`
   * 或等价）→ 记录于此（仅 fencing，非死亡证据；C1 2026-12-15 起不再据此 abort）。
   * 旧 view 无此字段时不置位（回退现状）。
   */
  leaseReclaimed?: boolean
  /** 回收原因原值（用于文案/日志；缺省 null）。 */
  reclaimReason?: string | null
  /**
   * C1（2026-12-15）：lease_expired 仅 fencing（M1 policy `fence`，非独立死亡证据）→ 记 true；
   * watchdog 按可续中断/自动续跑等待，不再走三条 abort。
   */
  fencingOnly?: boolean
  /** C1：canonical `terminal_resumable` 三态（interrupted 终态时；null=不可判定）。 */
  terminalResumable?: boolean | null
  /**
   * 2026-12-15（GAP-04）：`/state` 或既有 question relay 表明会话正在等待人类回答
   * （`suspend_kind=question` / 未收尾 `question.v2.asked`）→ 供 watchdog 走 awaiting-human 相位。
   */
  awaitingHuman?: boolean
}

/** `/state` 消费结果 = 解析面 + 真实 cherry 映射（`null` = 未登记，调用方不得合并）。 */
export interface KernelSessionStateView extends KernelSessionStateParsed {
  /**
   * INT-W14：kernel 会话 id → cherry `childSessionId` 的真实映射（只读 sessionRelay）。
   * 未登记 ? `null`（**不得**用 kernel id 冒充 cherry id；调用方据此放弃合并）。
   */
  cherry_session_id: string | null
}

/** BP `/api/session/active` 快照（`source` 逐字保留，不本地推断）。 */
export interface KernelActiveSessionsView {
  session_ids: string[]
  observed_at_ms: number
  source: string
  [key: string]: unknown
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

const KERNEL_LIFECYCLE_AXES: ReadonlySet<string> = new Set([
  'starting',
  'running',
  'completed',
  'failed',
  'interrupted'
])
const KERNEL_LIVENESS_AXES: ReadonlySet<string> = new Set(['active', 'suspended', 'stalled'])
const KERNEL_SUSPEND_KINDS: ReadonlySet<string> = new Set(['task', 'question', 'io', 'phase'])
const KERNEL_TRANSPORT_AXES: ReadonlySet<string> = new Set([
  'normal',
  'reconnecting',
  'abnormal',
  'disconnected_confirmed'
])

/**
 * C1（2026-12-15）：归一 `/state` 的 canonical 四轴 + `terminal_resumable` 三态。
 * - `axes` 对象在场时为权威结构化投影（schema 1.4.0），逐键优先于顶层 6 轴键；缺失/缺键回落顶层；
 * - 缺失/枚举外 → null（legacy 缺失保持 null/缺省，不伪造）；
 * - `terminal_resumable` 只认真实 boolean（显式 null 保 null）；**不消费旧 `resumable` 别名去臆造 false**；
 * - 应用契约不变量归一：非 running ⇒ liveness=null；非 suspended ⇒ suspend_kind=null；
 *   非 interrupted ⇒ terminal_resumable=null（仅当 lifecycle 已知；lifecycle=null 时不裁剪即不伪造）。
 */
function normalizeKernelCanonicalAxes(data: Record<string, unknown>): KernelCanonicalAxes {
  const rawAxes = isPlainRecord(data.axes) ? data.axes : null
  const pick = (key: string): unknown => (rawAxes && key in rawAxes ? rawAxes[key] : data[key])
  const lifecycleRaw = pick('lifecycle')
  const lifecycle: KernelLifecycleAxis | null =
    typeof lifecycleRaw === 'string' && KERNEL_LIFECYCLE_AXES.has(lifecycleRaw)
      ? (lifecycleRaw as KernelLifecycleAxis)
      : null
  const livenessRaw = pick('liveness')
  let liveness: KernelLivenessAxis | null =
    typeof livenessRaw === 'string' && KERNEL_LIVENESS_AXES.has(livenessRaw)
      ? (livenessRaw as KernelLivenessAxis)
      : null
  const suspendRaw = pick('suspend_kind')
  let suspendKind: KernelSuspendKindAxis | null =
    typeof suspendRaw === 'string' && KERNEL_SUSPEND_KINDS.has(suspendRaw)
      ? (suspendRaw as KernelSuspendKindAxis)
      : null
  const transportRaw = rawAxes && 'transport' in rawAxes ? rawAxes.transport : data.transport
  const transport: KernelTransportAxis | null =
    typeof transportRaw === 'string' && KERNEL_TRANSPORT_AXES.has(transportRaw)
      ? (transportRaw as KernelTransportAxis)
      : null
  const resumableRaw = rawAxes && 'terminal_resumable' in rawAxes ? rawAxes.terminal_resumable : data.terminal_resumable
  let terminalResumable: boolean | null = typeof resumableRaw === 'boolean' ? resumableRaw : null
  if (lifecycle !== null && lifecycle !== 'running') liveness = null
  if (liveness !== 'suspended') suspendKind = null
  if (lifecycle !== null && lifecycle !== 'interrupted') terminalResumable = null
  return {
    lifecycle,
    liveness,
    suspend_kind: suspendKind,
    transport,
    terminal_resumable: terminalResumable
  }
}

/** C1：从已解析 `/state` 视图取归一 canonical 轴（测试/外部构造视图缺 `canonical_axes` 时就地归一）。 */
function canonicalAxesOfView(view: KernelSessionStateParsed): KernelCanonicalAxes {
  if (view.canonical_axes) return view.canonical_axes
  return normalizeKernelCanonicalAxes(view as Record<string, unknown>)
}

/**
 * C1：视图是否携带 canonical 字段信号（顶层 6 轴键或 `axes` 对象）。
 * 全无 ⇒ pre-1.3 legacy 帧（无 canonical 四轴/三态语义），仅该情形保留旧 failed 兜底兼容。
 */
function hasCanonicalStateSignal(view: KernelSessionStateParsed): boolean {
  const raw = view as Record<string, unknown>
  if (isPlainRecord(raw.axes)) return true
  return (
    'lifecycle' in raw ||
    'liveness' in raw ||
    'suspend_kind' in raw ||
    'terminal_resumable' in raw ||
    'transport' in raw
  )
}

/**
 * 纯解析：`/state` 的 `data` 载荷。
 * 形状要求（最小可消费面）：对象 + 非空 `session_id` + 非空 `state`；
 * `terminal` 若在场必须为对象（`null` = 无语义终止视图）；`terminal_confirmed` 若在场必须
 * 为 boolean；`terminal_confirmed=true` 但 `terminal` 缺失 ? 形状错误（禁止声称确认却无视图）。
 * C1：追加归一 `canonical_axes`（不删改原始字段；legacy 缺失保持 null/缺省，不伪造）。
 */
export function parseKernelSessionStateData(data: unknown): KernelSessionStateParsed {
  if (!isPlainRecord(data)) {
    throw new KernelSessionViewError('shape', 'SessionStateView data 必须为对象')
  }
  const sessionId = data.session_id
  if (typeof sessionId !== 'string' || sessionId.trim() === '') {
    throw new KernelSessionViewError('shape', 'SessionStateView 缺 session_id')
  }
  const state = data.state
  if (typeof state !== 'string' || state.trim() === '') {
    throw new KernelSessionViewError('shape', 'SessionStateView 缺 state')
  }
  let terminal: Record<string, unknown> | null = null
  if (data.terminal !== undefined && data.terminal !== null) {
    if (!isPlainRecord(data.terminal)) {
      throw new KernelSessionViewError('shape', 'SessionStateView terminal 不是对象')
    }
    terminal = data.terminal
  }
  let terminalConfirmed = false
  if (data.terminal_confirmed !== undefined) {
    if (typeof data.terminal_confirmed !== 'boolean') {
      throw new KernelSessionViewError('shape', 'SessionStateView terminal_confirmed 不是 boolean')
    }
    terminalConfirmed = data.terminal_confirmed
  }
  if (terminalConfirmed && !terminal) {
    throw new KernelSessionViewError('shape', 'SessionStateView terminal_confirmed=true 但 terminal 缺失')
  }
  return {
    ...data,
    session_id: sessionId,
    state,
    terminal,
    terminal_confirmed: terminalConfirmed,
    canonical_axes: normalizeKernelCanonicalAxes(data)
  }
}

/**
 * 纯解析：`/active` 的 `data` 载荷。
 * 形状要求：对象 + `session_ids: string[]`（每条非空，不静默过滤）+
 * 有限数 `observed_at_ms` + 非空 `source`。
 */
export function parseKernelActiveSessionsData(data: unknown): KernelActiveSessionsView {
  if (!isPlainRecord(data)) {
    throw new KernelSessionViewError('shape', 'active 快照 data 必须为对象')
  }
  const ids = data.session_ids
  if (!Array.isArray(ids) || ids.some((id) => typeof id !== 'string' || id.trim() === '')) {
    throw new KernelSessionViewError('shape', 'active 快照 session_ids 必须为非空字符串数组')
  }
  const observed = data.observed_at_ms
  if (typeof observed !== 'number' || !Number.isFinite(observed)) {
    throw new KernelSessionViewError('shape', 'active 快照缺 observed_at_ms')
  }
  const source = data.source
  if (typeof source !== 'string' || source.trim() === '') {
    throw new KernelSessionViewError('shape', 'active 快照缺 source')
  }
  return { ...data, session_ids: [...ids], observed_at_ms: observed, source }
}

/** 桥接 GET 的 JSON `data` 载荷（非 2xx / 超时 / 畸形 JSON / 缺 data 一律 typed error）。 */
async function fetchKernelViewData(path: string, timeoutMs: number): Promise<unknown> {
  let response: Response
  try {
    response = await eurekaLocalFetch(`${resolveBridgeBaseUrl()}${path}`, {
      signal: AbortSignal.timeout(timeoutMs)
    })
  } catch (error) {
    const name = error instanceof Error ? error.name : ''
    if (name === 'TimeoutError' || name === 'AbortError') {
      throw new KernelSessionViewError('timeout', `桥接请求超时（${timeoutMs}ms）：${path}`)
    }
    throw new KernelSessionViewError(
      'network',
      `桥接请求失败：${path}：${error instanceof Error ? error.message : String(error)}`
    )
  }
  let text: string
  try {
    text = await response.text()
  } catch (error) {
    const name = error instanceof Error ? error.name : ''
    if (name === 'TimeoutError' || name === 'AbortError') {
      throw new KernelSessionViewError('timeout', `桥接响应读取超时（${timeoutMs}ms）：${path}`)
    }
    throw new KernelSessionViewError(
      'network',
      `桥接响应读取失败：${path}：${error instanceof Error ? error.message : String(error)}`
    )
  }
  if (!response.ok) {
    throw new KernelSessionViewError(
      'http_status',
      `桥接返回 HTTP ${response.status}：${path}：${text.slice(0, 300)}`
    )
  }
  let parsed: unknown
  try {
    parsed = JSON.parse(text) as unknown
  } catch {
    throw new KernelSessionViewError('shape', `桥接响应非 JSON：${path}`)
  }
  if (!isPlainRecord(parsed) || !('data' in parsed)) {
    throw new KernelSessionViewError('shape', `桥接响应缺 data 信封：${path}`)
  }
  return parsed.data
}

/**
 * V2 `/state`：读取单会话读模型（失败关闭，绝不返回空成功）。
 *
 * INT-W14：成功解析后附加 `cherry_session_id`——映射源 = `sessionRelay.resolveParentRelay()`
 * （sessions ∪ childRelays ∪ kernelToCherry）。**不直接用 `getRelay()`**：后者只查父会话
 * `sessions` 表，子会话登记在 `childRelays`（`registerChildRelay`）? 只用 getRelay 会让
 * 真实子会话（终止事实的主要对象）恒 `null`。映射现取现用，不缓存假映射。
 */
export async function getKernelSessionState(sessionId: string): Promise<KernelSessionStateView> {
  if (typeof sessionId !== 'string' || sessionId.trim() === '') {
    throw new KernelSessionViewError('shape', 'getKernelSessionState 需要非空 sessionId')
  }
  const data = await fetchKernelViewData(
    `/api/session/${encodeURIComponent(sessionId)}/state`,
    KERNEL_SESSION_VIEW_TIMEOUT_MS
  )
  const view = parseKernelSessionStateData(data)
  const cherrySessionId = sessionRelay.resolveParentRelay(view.session_id)?.cherryId ?? null
  return { ...view, cherry_session_id: cherrySessionId }
}

/** BP `/active`：读取活动会话快照（失败关闭；空数组只会来自合法响应，不来自失败）。 */
export async function getKernelActiveSessions(): Promise<KernelActiveSessionsView> {
  const data = await fetchKernelViewData('/api/session/active', KERNEL_SESSION_VIEW_TIMEOUT_MS)
  return parseKernelActiveSessionsData(data)
}

// ---- F19 E2 子因②（2026-10-05）：task 类子会话（无治理提交）核态对账 ------------------
// 变更档：20261005_模块0_F19E2滞留正在委派收敛.md；spec §四 E2.1 子因② + §五.3。

// 消融/降级开关（spec §7.3「回退……仅保留 T1」运行时落点）：off|0|false 关闭 task 分流
// （回 NOT_FOUND 旧语义）。模块加载期一次求值。
const TASK_CHILD_KERNEL_RECONCILE_OFF = /^(off|0|false)$/i.test(
  process.env.EUREKA_TASK_CHILD_KERNEL_RECONCILE ?? ''
)

// ---- F20 批3 D-1（2026-10-12）：③ 分支父侧权威守卫 ----------------------------------
// 变更档：20261012_模块0_F20子会话委派态修复批.md；根因主档
// 20261012_模块0_F20子会话委派态同构缺陷刺探.md §六 P0：kernel 假 idle 窗（孙辈
// spawn→runner-busy，实测 85s）孙辈不在 busy 集 ? ③ 分支恒 succeeded 误收口。

/**
 * D-1：出生宽限窗（单点定义）。kernel 假 idle 窗实测 85s（主档 §二：父 task part →
 * 下一条 part 85~92s 静默）× ~2 安全系数 ? 180s。父侧无映射/无 task part 证据时：
 * 子会话登记（agents.db `created_at`，UTC ISO）距今小于该窗 ? 按 running 处理（防
 * 假 idle 误收口）；超窗 ? 维持旧口径 succeeded（防真丢卡片永不收口）。
 */
const TASK_CHILD_BIRTH_GRACE_MS = 180_000

/**
 * D-1：父会话消息短缓存 TTL——渲染层 15s 卫生反查 × 多卡并发下防父端点反查风暴。
 * task part state 只前进（pending/running→completed/error 原地更新，主档 §二实证）
 * ? 短 TTL 内陈旧方向只会晚一拍翻终态（单调安全），不会把终态误翻回运行。
 */
const PARENT_TASK_MESSAGES_TTL_MS = 15_000
/** D-1：父消息缓存容量上限（防无界内存；超限淘汰最早插入项）。 */
const PARENT_TASK_MESSAGES_CACHE_MAX = 32

interface ParentTaskMessagesSnapshot {
  at: number
  records: KernelMessageRecord[]
}
const parentTaskMessagesCache = new Map<string, ParentTaskMessagesSnapshot>()
const parentTaskMessagesInflight = new Map<string, Promise<KernelMessageRecord[]>>()

/** D-1：父会话消息拉取（走既有 fetchKernelSessionMessages + TTL 短缓存 + 同窗单飞）。 */
async function fetchParentSessionMessagesCached(kernelSessionId: string): Promise<KernelMessageRecord[]> {
  const cached = parentTaskMessagesCache.get(kernelSessionId)
  if (cached && Date.now() - cached.at <= PARENT_TASK_MESSAGES_TTL_MS) return cached.records
  const inflight = parentTaskMessagesInflight.get(kernelSessionId)
  if (inflight) return inflight
  const tracked = fetchKernelSessionMessages(kernelSessionId).finally(() => {
    if (parentTaskMessagesInflight.get(kernelSessionId) === tracked) {
      parentTaskMessagesInflight.delete(kernelSessionId)
    }
  })
  parentTaskMessagesInflight.set(kernelSessionId, tracked)
  const records = await tracked
  if (parentTaskMessagesCache.size >= PARENT_TASK_MESSAGES_CACHE_MAX && !parentTaskMessagesCache.has(kernelSessionId)) {
    const oldest = parentTaskMessagesCache.keys().next().value
    if (oldest !== undefined) parentTaskMessagesCache.delete(oldest)
  }
  parentTaskMessagesCache.set(kernelSessionId, { at: Date.now(), records })
  return records
}

/**
 * D-1：③ 分支父侧权威守卫——busy 表不含时反查父 kernel 会话的 task tool part
 * （`metadata.sessionId == 子 kernel id`，核 TaskTool 原生写入）的 `state.status`：
 *   - `pending/running` ? running（不收口）；`completed` ? succeeded（父侧实证）；
 *     `error` ? failed；
 *   - 无父映射/无 part/未知形状 ? 出生宽限窗（< GRACE ? running；≥ GRACE ? null）。
 *
 * 权威父源 = agents.db 子行（registerChildSession/核镜像登记写入，重启存活）：
 * `parent_session_id`（父 **Cherry** id——经 getKernelSessionMapping 解析父核 id）+
 * `created_at`（UTC ISO，宽限窗锚点）。任何异常 ? null（**无证据信号**——不虚构、
 * 不放大故障面）。
 *
 * **null 语义更正（R1-3，2026-10-23）**：null = 「无独立收口证据」，**不是**「已收口」。
 * 调用方 `settleTaskChildFromKernelTruth` 起将 null fall-through 结算为
 * `{ ok: true, status: 'unknown' }`（fail-closed）。
 *
 * 〔旧口径引文（缺陷口径，R1-3 反转）：「任何异常 ? null（fall-through 调用方旧口径
 * succeeded——不虚构、不放大故障面）」；缺陷实质：把「无证据」洗成 succeeded〕
 */
async function settleFromParentTaskPart(
  childSessionId: string,
  kernelSessionId: string
): Promise<GovernanceChildStatusResult | null> {
  try {
    const mapping = await sessionService.getKernelSessionMapping(childSessionId)
    if (!mapping?.agentId) return null
    // 行内实存字段（schema 未声明——防御式读取，SessionService.ts:649 同款模式）
    const childRow = (await sessionService.getSession(mapping.agentId, childSessionId)) as
      | ({ parent_session_id?: string | null; created_at?: string | null } | null)
      | undefined
    const registeredAtMs = childRow?.created_at ? Date.parse(childRow.created_at) : NaN
    const withinGrace =
      Number.isFinite(registeredAtMs) && Date.now() - registeredAtMs < TASK_CHILD_BIRTH_GRACE_MS
    const graceRunning: GovernanceChildStatusResult = {
      ok: true,
      status: 'running',
      decision: '核态对账：子会话出生宽限窗内（无父侧 task part 证据，防假 idle 误收口）'
    }
    const parentCherryId = childRow?.parent_session_id
    if (!parentCherryId) return withinGrace ? graceRunning : null
    const parentKernelId = (await sessionService.getKernelSessionMapping(parentCherryId))?.agentSessionId
    if (!parentKernelId) return withinGrace ? graceRunning : null
    const records = await fetchParentSessionMessagesCached(parentKernelId)
    // 正序扫描，取**最后**一个命中 part（同子重委派时最新委派为准）
    let lastPart: { state?: { status?: string } } | null = null
    for (const record of records) {
      for (const part of record.orderedParts ?? []) {
        if (part.kind !== 'tool') continue
        if (asString((part.metadata as { sessionId?: unknown } | undefined)?.sessionId) !== kernelSessionId) continue
        lastPart = part
      }
    }
    if (!lastPart) return withinGrace ? graceRunning : null
    const status = lastPart.state?.status
    if (status === 'pending' || status === 'running') {
      return { ok: true, status: 'running', decision: '核态对账：父侧 task part 仍在执行（父权威）' }
    }
    if (status === 'error') {
      return { ok: true, status: 'failed', decision: '核态对账：父侧 task part 判定失败（父权威）' }
    }
    if (status === 'completed') {
      return { ok: true, status: 'succeeded', decision: '核态对账：父侧 task part 已完成（父侧实证收口）' }
    }
    return withinGrace ? graceRunning : null
  } catch {
    return null
  }
}

/** W1b：核 terminal reason → task 对账 status（仅明确终态；词表外返回 null 不猜测）。 */
function mapKernelTaskTerminalReason(reason: string): 'succeeded' | 'failed' | 'interrupted' | null {
  const normalized = typeof reason === 'string' ? reason.trim().toLowerCase() : ''
  if (normalized === 'completed' || normalized === 'done' || normalized === 'succeeded' || normalized === 'success') {
    return 'succeeded'
  }
  if (
    normalized === 'failed' ||
    normalized === 'error' ||
    normalized.startsWith('error') ||
    normalized.startsWith('model_')
  ) {
    return 'failed'
  }
  if (normalized === 'interrupted' || normalized === 'cancelled' || normalized === 'canceled' || normalized === 'human_aborted') {
    return 'interrupted'
  }
  return null
}

/** W1b：核 lifecycle 等价终态（completed/failed/interrupted 族）；其余返回 null。 */
function mapKernelTaskLifecycleTerminal(lifecycle: string): 'succeeded' | 'failed' | 'interrupted' | null {
  const normalized = typeof lifecycle === 'string' ? lifecycle.trim().toLowerCase() : ''
  if (normalized === 'completed' || normalized === 'succeeded' || normalized === 'done') return 'succeeded'
  if (normalized === 'failed' || normalized === 'error') return 'failed'
  if (normalized === 'interrupted' || normalized === 'cancelled' || normalized === 'canceled') return 'interrupted'
  return null
}

function taskKernelTerminalResult(
  status: 'succeeded' | 'failed' | 'interrupted',
  detail: string
): GovernanceChildStatusResult {
  const decision =
    status === 'succeeded'
      ? `核态对账：核 /state 终态 confirmed（${detail}）`
      : status === 'failed'
        ? `核态对账：核 /state 终态 failed（${detail}）`
        : `核态对账：核 /state 终态 interrupted（${detail}）`
  return { ok: true, status, decision }
}

/**
 * W1b（2026-12-15）：task 类子会话核态真相优先（核 `/state` 读模型；失败/超时/不可达或 idle
 * 返回 null ⇒ 调用方回退既有逻辑，不降级成假终态）。
 *
 * 判定序：
 *   1. `terminal_confirmed===true` + `terminal.reason` ∈ completed/failed/interrupted 族
 *      （或 lifecycle 等价）→ 直接终态（父 task part running/pending、busy 快照、180s 宽限窗不得压过）；
 *   2. `state==='running'` / `lifecycle==='running'` → running（不被旧 coordinator/parent part 压成 succeeded）；
 *   3. 其它（idle/unavailable/形态外）→ null（回退既有逻辑，保守不误判完成）。
 */
async function settleTaskChildFromKernelState(
  kernelSessionId: string
): Promise<GovernanceChildStatusResult | null> {
  let view: KernelSessionStateView
  try {
    view = await getKernelSessionState(kernelSessionId)
  } catch {
    return null
  }
  const state = asString(view.state).trim().toLowerCase()
  // C1（2026-12-15）：canonical 四轴/axes + terminal_resumable 三态（axes 优先于顶层；legacy 缺失 null 不伪造）。
  const axes = canonicalAxesOfView(view)
  const canonicalSignal = hasCanonicalStateSignal(view)
  const lifecycle = axes.lifecycle ?? asString(view.lifecycle).trim().toLowerCase()
  const lifecycleTerminal = mapKernelTaskLifecycleTerminal(lifecycle)
  const interruptedSettlement = (label: string): GovernanceChildStatusResult => {
    if (!canonicalSignal) {
      // 兼容：pre-1.3 legacy 帧（无 canonical 四轴/三态字段）保留既有 interrupted 映射（非运行态）。
      return taskKernelTerminalResult('interrupted', label)
    }
    // C1 裁决（人类 2026-12-17 裁决「改 Cherry C1（推荐）」）：canonical interrupted 一律不得
    // 映射为 status:'running'（不冒充运行中/等待自动续跑）；resumable 三态经运行时附加字段
    // 透传给 renderer（GovernanceChildStatusResult 类型不改，对象字面量 + cast）。
    const withResumable = (
      status: 'interrupted' | 'unknown',
      decision: string,
      value: boolean | null
    ): GovernanceChildStatusResult =>
      ({
        ok: true,
        status,
        decision,
        terminal_resumable: value,
        resumable: value
      }) as GovernanceChildStatusResult
    const resumable = axes.terminal_resumable
    if (resumable === true) {
      return withResumable(
        'interrupted',
        '核态对账：核 /state interrupted(resumable=true) 已中断·可续（非运行态，需显式 resume；内核不自动续跑）',
        true
      )
    }
    if (resumable === false) {
      return withResumable(
        'interrupted',
        '核态对账：核 /state interrupted(resumable=false) 永久不可续（用户显式 stop）',
        false
      )
    }
    return withResumable(
      'interrupted',
      '核态对账：核 /state interrupted(resumable=null) 可续性不可判定（非运行态；legacy 未回填，不臆测 true/false）',
      null
    )
  }
  if (view.terminal_confirmed === true) {
    const reason = terminalReasonOfState(view)
    const mapped = mapKernelTaskTerminalReason(reason) ?? lifecycleTerminal
    if (mapped === 'interrupted') {
      return interruptedSettlement(`reason=${reason || lifecycle || 'unspecified'}`)
    }
    if (mapped) return taskKernelTerminalResult(mapped, `reason=${reason || lifecycle || 'unspecified'}`)
    return {
      ok: true,
      status: 'unknown',
      decision: '核态对账：核 /state terminal_confirmed 但终态原因无法归类（unknown，fail-closed）'
    }
  }
  if (lifecycle === 'interrupted' || lifecycleTerminal === 'interrupted') {
    return interruptedSettlement(`lifecycle=${lifecycle}`)
  }
  if (lifecycleTerminal) return taskKernelTerminalResult(lifecycleTerminal, `lifecycle=${lifecycle}`)
  if (state === 'running' || state === 'busy' || lifecycle === 'running') {
    return { ok: true, status: 'running', decision: '核态对账：核 /state 显示 running（核运行真相优先）' }
  }
  return null
}

/**
 * F19 E2 子因②：task 类子会话的核态对账（治理事务「真无记录」时的第二证据源）。
 *
 * 前提：治理反查 `data.ok===false`（OV-1：**有证据的结论**——该 child 无 Madoka 治理
 * 提交，即 task 委派）；修前直接 NOT_FOUND ? 渲染层自愈反查 `!ok` return ? task 类
 * 委派块永不收口（E2 病灶②）。本函数以核真相补齐收口途径（不依赖 SSE 时序）：
 *   ① 协调器已知终态（succeeded/failed，live 观测证据，含 human_aborted 细分）? 采信；
 *   ② 核 busy 真相表含 ? 'running'（仍在执行——非终态，渲染层继续等，不收口）；
 *   ③ busy 表不含 ? 父侧权威守卫（F20 批3 D-1：反查父 kernel 会话 task tool part
 *      〔metadata.sessionId == 子核 id〕state——pending/running ? running；completed ?
 *      succeeded；error ? failed；无映射/无 part ? 出生宽限窗 180s 内 running、
 *      超窗 ? unknown（R1-3 反转：无独立收口证据不得默认 succeeded））；
 *      〔旧口径引文（缺陷口径，R1-3 反转）：「无映射/无 part ? 出生宽限窗 180s 内
 *      running、超窗维持旧口径 succeeded（与渲染侧状态机 mapKernelEvent
 *      'session.idle'→succeeded 同语义——kernel 假 idle 窗防误收口，见
 *      settleFromParentTaskPart）」〕；
 *   ④ busy 不可达/形状非法 ? 无证据（KERNEL_UNREACHABLE，不虚构终态——fail-closed）。
 *
 * 可信门（credibility gate）：核 id 形态非 `ses_*` 且 cherry→kernel 映射未命中 ?
 * busy 表必不含该 id，直接采信会把映射缺失误收口为 succeeded ? 维持 NOT_FOUND 旧
 * 语义（fail-closed，不虚构）。
 *
 * @returns null = 不适用（开关关闭/可信门拒绝）? 调用方回 NOT_FOUND 旧语义。
 */
async function settleTaskChildFromKernelTruth(
  childSessionId: string,
  kernelSessionId: string
): Promise<GovernanceChildStatusResult | null> {
  if (TASK_CHILD_KERNEL_RECONCILE_OFF) return null
  const __t0 = Date.now()
  f02R9b('truth_start', { childSessionId, kernelSessionId })
  // 可信门：ses_* 直通形态可信；否则须 cherry→kernel 映射命中且与 resolve 结果一致
  let credible = kernelSessionId.startsWith('ses_')
  if (!credible) {
    try {
      const mapping = await sessionService.getKernelSessionMapping(childSessionId)
      credible = mapping?.agentSessionId === kernelSessionId
    } catch {
      credible = false
    }
  }
  f02R9b('truth_gate', { childSessionId, d: Date.now() - __t0, credible })
  if (!credible) return null
  // ⓪ W1b：核 `/state` 真相优先（terminal_confirmed 终态 / running 以核为准；失败/idle 回退旧链）
  const kernelStateSettled = await settleTaskChildFromKernelState(kernelSessionId)
  f02R9b('truth_state', {
    childSessionId,
    kernelSessionId,
    d: Date.now() - __t0,
    hit: kernelStateSettled !== null,
    status: kernelStateSettled ? kernelStateSettled.status : null
  })
  if (kernelStateSettled) return kernelStateSettled
  // ① 协调器 live 观测终态（只读 getStatus，不改协调器语义）
  const lifecycle = childSessionCoordinator.getStatus(kernelSessionId)
  if (lifecycle.state === 'succeeded') {
    return { ok: true, status: 'succeeded', decision: '核态对账：task 类子会话已收口（协调器观测）' }
  }
  if (lifecycle.state === 'failed') {
    return {
      ok: true,
      status: 'failed',
      decision:
        lifecycle.reason === 'human_aborted'
          ? '核态对账：task 类子会话被人类中止（协调器观测）'
          : '核态对账：task 类子会话执行失败（协调器观测）'
    }
  }
  // ②/③/④ 核 busy 真相表（D-B6-F：驱动方无关的唯一权威；重启后仍可判）
  try {
    // R15 B-3（2026-10-11）：同窗单飞——全表扫描并发时多子共享一次真实核真相查询
    // （无 TTL 复用；响应仍为调用时刻的真实核快照，判定口径不变）。
    const __tBusy = Date.now()
    f02R9b('truth_busy_start', { childSessionId, kernelSessionId })
    const busyIds = await getKernelBusySessionIdsSingleFlight()
    f02R9b('truth_busy_end', {
      childSessionId,
      kernelSessionId,
      d: Date.now() - __tBusy,
      n: busyIds.length,
      hit: busyIds.includes(kernelSessionId)
    })
    if (busyIds.includes(kernelSessionId)) {
      return { ok: true, status: 'running' }
    }
    // D-1（F20 批3）：busy 表不含 ≠ 收口——kernel 假 idle 窗（孙辈 spawn→runner-busy，
    // 实测 85s）孙辈不在 busy 集 ? 旧口径恒 succeeded 误收口（主档 §六 P0）。先过父侧
    // 权威守卫；守卫 null = **无独立收口证据** ? R1-3 反转（fail-closed）：无证据不得洗成
    // succeeded，结算为 unknown（有证据的结论——与渲染层 unknown 一等终态同口径）。
    //〔旧口径引文（缺陷口径，R1-3 反转）：「守卫 null（超宽限窗且无父侧证据）才维持旧口径」
    //  ? `return { ok: true, status: 'succeeded', decision: '核态对账：task 类子会话回合已收口
    //  （kernel idle）' }`〕
    // 合法完成路径保持不变：① 协调器 succeeded/failed、② busy 含 running、③ 父 task part
    // pending/running→running / completed→succeeded / error→failed、出生宽限窗→running。
    const __tParent = Date.now()
    const parentGuard = await settleFromParentTaskPart(childSessionId, kernelSessionId)
    f02R9b('truth_parent', {
      childSessionId,
      kernelSessionId,
      d: Date.now() - __tParent,
      hit: parentGuard ? true : false,
      status: parentGuard ? parentGuard.status : null,
      total: Date.now() - __t0
    })
    if (parentGuard) return parentGuard
    return {
      ok: true,
      status: 'unknown',
      decision: '核态对账：task 类子会话无独立收口证据（unknown，fail-closed）'
    }
  } catch (error) {
    logger.warn('F19 E2: task child kernel truth reconcile unavailable (no evidence, fail-closed)', {
      childSessionId,
      kernelSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return {
      ok: false,
      error: { code: 'KERNEL_UNREACHABLE', message: '核 busy 真相不可达，task 类收口证据缺失（fail-closed）' }
    }
  }
}

// ---- F20 B6-6（2026-10-08，变更档 20261008_模块0_F20B6治理停重试与cause落盘.md）------
// F1（缺陷面，B6-3c §A.1/§A.4）：治理两停路径（首停 = 治理确认端点；unknown 回退停 =
// 会话流端点）在发送因**传输级失败**（R2 实证：点击风暴瞬间桥 accept 队列饱和 ?
// `fetch failed` 毫秒级即拒）时补「单发重试一次」——把该路径从「零兜底」补为「一次
// 兜底」；重试仍失败按现行路径继续（unknown，fail-safe 语义不动）。幂等依据 = 核 abort
// 结构性幂等（B6-2a D1-D7 已证）+ 桥容忍重复 abort（两停对核 = 同一 abort）。严格单次。
// F5（观测面，同报告 §四-1-①）：catch 日志补 error.cause 链 + 进程内累计计数——消除
//「fetch failed 确切拒绝机制不可判定」。计数随日志行落盘（最小实现，与 P0-3 灰度计数同构）。

/** F5：进程内累计计数（send 失败 / 已调度重试 / 重试救回）——随 warn/info 日志行落盘。 */
let stopInterruptSendFailTotal = 0
let stopInterruptRetryTotal = 0
let stopInterruptRetryRecoveredTotal = 0

/** F1：传输级发送失败判定——仅该形态值得单发重试（连接未被桥应答）。
 *  命中：undici 网络层 `TypeError: fetch failed`（message 含 'fetch failed'）及其 cause
 *  链连接级错误码。排除：HTTP 状态错误（桥已应答——eurekaBridgeRequest 显式抛出）、
 *  本地 Abort/Timeout（DOMException——重试只会复制同构等待，且非「被拒」形态）。 */
const TRANSPORT_FAILURE_CODES: ReadonlySet<string> = new Set([
  'ECONNREFUSED',
  'ECONNRESET',
  'EPIPE',
  'ECONNABORTED',
  'EAI_AGAIN',
  'ETIMEDOUT',
  'UND_ERR_SOCKET',
  'UND_ERR_CONNECT_TIMEOUT'
])
function isTransportLevelSendFailure(error: unknown): boolean {
  if (!(error instanceof Error)) return false
  if (error.name === 'TimeoutError' || error.name === 'AbortError') return false
  if (error.message.includes('fetch failed')) return true
  let cursor: unknown = error
  for (let depth = 0; cursor instanceof Error && depth < 5; depth++) {
    const code = (cursor as { code?: unknown }).code
    if (typeof code === 'string' && TRANSPORT_FAILURE_CODES.has(code)) return true
    cursor = (cursor as { cause?: unknown }).cause
  }
  return false
}

/** F5：error.cause 链摘要（code/name + message，深度 ≤3，截断 ≤500 防爆）。 */
function describeErrorCause(error: unknown): string | undefined {
  const parts: string[] = []
  let cursor: unknown = error instanceof Error ? (error as { cause?: unknown }).cause : undefined
  for (let depth = 0; cursor != null && depth < 3; depth++) {
    if (cursor instanceof Error) {
      const code = (cursor as { code?: unknown }).code
      parts.push(`${typeof code === 'string' ? code : cursor.name}: ${cursor.message}`)
      cursor = (cursor as { cause?: unknown }).cause
    } else {
      parts.push(String(cursor))
      break
    }
  }
  return parts.length > 0 ? parts.join(' <- ').slice(0, 500) : undefined
}

/** F20 B6-6：治理子中断单发（原始发送 + F5 失败观测；重试编排在入口 `interruptGovernanceChildConfirmed`）。 */
async function tryGovernanceChildInterruptOnce(
  childSessionId: string,
  attempt: 1 | 2,
  terminal?: AbortTerminalProjection
): Promise<{ ok: boolean; status?: string; transportFailure: boolean; abortK?: KTarget }> {
  try {
    // T-14（2026-08-27）：治理子会话停止走桥接 accept 语义（响应时 IPC handler 不阻塞在桥上）
    // R5-11：把同一终止投影随治理中断下发，桥接再原样转给核 abort body。
    const response = await eurekaLocalFetch(
      `${resolveBridgeBaseUrl()}/api/governance/child/${encodeURIComponent(childSessionId)}/interrupt`,
      {
        method: 'POST',
        signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS),
        ...(terminal
          ? {
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ terminal })
            }
          : {})
      }
    )
    const body = (await response.json().catch(() => null)) as Record<string, any> | null
    const data = (body?.data ?? body) || {}
    // P3 插桩（2026-08-28 停止链路立项）：桥接 HTTP 层应答落盘——有 P2 无 P3 即断在桥接
    logger.info('P3 interruptGovernanceChildConfirmed bridge response', {
      childSessionId,
      httpOk: response.ok,
      bridgeOk: data.ok !== false,
      status: typeof data.status === 'string' ? data.status : undefined,
      affectedCount: Array.isArray(data.affectedSessionIds) ? data.affectedSessionIds.length : 0
    })
    // f39 W2：governance-child 腿必须携带 K（U0 `_handle_child_interrupt` 合并 settlement + K）。
    // 未携带 ? abortK 缺省（不伪造）；由调用方登记 R-TARGET-K-ONLY。
    const abortK = normalizeKernelInterruptResponse(data)
    const hasK = abortK.affectedSessionIds.length > 0 || typeof data.accepted === 'boolean' || typeof data.success === 'boolean'
    return {
      ok: response.ok && data.ok !== false,
      status: typeof data.status === 'string' ? data.status : undefined,
      transportFailure: false,
      ...(hasK ? { abortK } : {})
    }
  } catch (error) {
    const transportFailure = isTransportLevelSendFailure(error)
    stopInterruptSendFailTotal += 1
    logger.warn('Failed to interrupt governance child session (confirmed)', {
      childSessionId,
      attempt,
      transportFailure,
      retryScheduled: attempt === 1 && transportFailure,
      error: error instanceof Error ? error.message : String(error),
      cause: describeErrorCause(error),
      interrupt_send_fail_n: stopInterruptSendFailTotal,
      interrupt_retry_n: stopInterruptRetryTotal,
      interrupt_retry_recovered_n: stopInterruptRetryRecoveredTotal
    })
    return { ok: false, transportFailure }
  }
}

/**
 * 停止确认闭环（方案C证据规则）：向桥接发起 interrupt。HTTP 200 不是证据——
 * 只代表桥接受了请求；桥接随后轮询核端 busy，确认 idle 才结算 human_aborted。
 * 返回桥接应答的 status（stopping/unknown 等），供协调器状态收敛。
 *
 * F20 B6-6 F1（2026-10-08）：传输级失败（fetch failed/连接拒绝/reset）? 恰一次退避
 * 重试（`STOP_INTERRUPT_RETRY_BACKOFF_MS`，与短路路径同源常量）；非传输级失败
 * （HTTP 已应答/超时/中止）不重试。返回契约不变（{ok, status?}）。
 */
export async function interruptGovernanceChildConfirmed(
  childSessionId: string,
  terminal?: AbortTerminalProjection
): Promise<{ ok: boolean; status?: string; abortK?: KTarget }> {
  if (!childSessionId) return { ok: false }
  const first = await tryGovernanceChildInterruptOnce(childSessionId, 1, terminal)
  if (first.ok) return { ok: true, status: first.status, ...(first.abortK ? { abortK: first.abortK } : {}) }
  if (!first.transportFailure) {
    return { ok: false, status: first.status, ...(first.abortK ? { abortK: first.abortK } : {}) }
  }
  stopInterruptRetryTotal += 1
  await new Promise((resolve) => setTimeout(resolve, STOP_INTERRUPT_RETRY_BACKOFF_MS))
  const second = await tryGovernanceChildInterruptOnce(childSessionId, 2, terminal)
  const abortK = mergeKTarget(first.abortK, second.abortK)
  if (!second.ok) return { ok: false, status: second.status, ...(abortK ? { abortK } : {}) }
  stopInterruptRetryRecoveredTotal += 1
  logger.info('F20 B6-6 governance child interrupt retry recovered', {
    childSessionId,
    interrupt_send_fail_n: stopInterruptSendFailTotal,
    interrupt_retry_n: stopInterruptRetryTotal,
    interrupt_retry_recovered_n: stopInterruptRetryRecoveredTotal
  })
  return { ok: true, status: second.status, ...(abortK ? { abortK } : {}) }
}

/**
 * 查询治理子会话是否仍在核端运行（busy）。busy → 未确认停止。
 *
 * T-13（2026-08-27 时序故障注入测试族）：三态口径——true=busy / false=确认已停止 /
 * 'unknown'=无法取得证据（桥接不可达等）。「连不上」不是「已停止」的证据（与
 * 「HTTP 200 不是证据」原则对偶）：停止确认闭环收到 'unknown' 必须继续轮询至上限，
 * 不得直接结算 human_aborted。
 */
/**
 * F-I（2026-08-30 停止确认终态词表错配修复）：生产侧账本/投影终态词表为
 * execution_succeeded / execution_failed / rejected
 *（u0_governance_consumer._TERMINAL_SUBMISSION_STATUSES）；保留裸
 * succeeded/failed/unknown 兼容早期桥接应答形态。④-b 活测实证：错配导致
 * 桥接已结算 execution_failed 仍判 busy，轮询耗尽落 unknown、误报停止失败。
 */
const GOVERNANCE_TERMINAL_STATUSES: ReadonlySet<string> = new Set([
  'succeeded',
  'failed',
  'unknown',
  'execution_succeeded',
  'execution_failed',
  'rejected',
  // W1b：核 /state 终态直返词（interrupted → cancelled 语义；停止确认判已收口）
  'cancelled',
  'interrupted'
])
// R-02 注（T14 Batch 2，2026-09-02）：终态词表权威已提取共享常量
// @shared/agents/governanceStatus（五枚举，不含 unknown）；本集合为 F-I（2026-08-30
// 停止确认终态词表错配修复）的 busy 判定专用——'unknown' 是早期桥接应答形态的
// 兼容值（应答 unknown = 已收口，判非 busy），语义与 E17 门控的 fail-closed
// 口径不同（门控侧 unknown 走 source_unavailable），故保留本地六值形态不迁移。

export async function isGovernanceChildBusy(childSessionId: string): Promise<boolean | 'unknown'> {
  // R15 B（2026-10-11）：停止确认轮询是**收敛驱动路径**——每拍必须取新鲜证据
  // （bypassNegativeCache；T-13 钉死 200ms×10 真查节拍）。失败结果仍照常写负缓存
  // （帮门控扫描节流），仅本路径下一拍不再被短路。
  const result = await getGovernanceChildStatus(childSessionId, undefined, { bypassNegativeCache: true })
  if (!result.ok) return 'unknown'
  // 事务已终态即视为核端已收口
  return !GOVERNANCE_TERMINAL_STATUSES.has(result.status ?? '')
}

/**
 * F-A（2026-08-29 停止链路 id 错配修复）：渲染层持有 Cherry session id
 * （handleSubagentStart 回填，sessions 表主键），而协调器/桥接/事务库一律以核
 * ses id 为 key。治理子会话入口统一解析：ses_ 前缀直通；否则经 sessions 表
 * agent_session_id 反查核 id（registerChildSession 已持久化映射，重启后可解析）。
 * 解析不到原样返回，由下游按既有 fail-closed 语义处理（不虚构映射）。
 */

// P0-3 阶段 1 灰度计数（2026-09-01，冻结方案 .trae/documents/20260831_模块0_
// 四端幂等性设计勘察与增强方案.md §二）：resolveGovernanceChildId 解析不到核
// id 时收集误伤证据——error 日志 + 计数随日志行落盘（模块级累计，dev 日志
// 即可，不新建重量级设施）。行为完全不变（维持透传）；阶段 2 翻转（改拒绝）
// 不在本任务，归属已登记（.trae/documents/20260901_模块0_P0幂等化与灰度计数.md）。
let governanceIdUnresolvedTotal = 0
const governanceIdUnresolvedSamples = new Map<string, number>()

function logGovernanceIdUnresolved(
  childSessionId: string,
  reason: 'no-mapping' | 'lookup-error',
  detail?: unknown
): void {
  governanceIdUnresolvedTotal++
  const perId = (governanceIdUnresolvedSamples.get(childSessionId) ?? 0) + 1
  governanceIdUnresolvedSamples.set(childSessionId, perId)
  // 样本表截断（上限 50）：防主进程长程运行内存增长，仅保留最近样本
  if (governanceIdUnresolvedSamples.size > 50) {
    const oldest = governanceIdUnresolvedSamples.keys().next().value
    if (oldest !== undefined) governanceIdUnresolvedSamples.delete(oldest)
  }
  // wave-2A（2026-12-10）：P0-3 阶段 1 灰度——解析不到核 id 是**已知灰度 passthrough**（阶段 2 翻转
  // 另案），行为维持透传（见下方 resolveGovernanceChildId）。属预期、非故障 → 降到 debug 去噪；
  // 灰度证据（totalUnresolved / perIdCount）保留于 payload，阶段 2 翻转取证不受影响。
  logger.debug('P0-3-S1 governance child id unresolved — passthrough retained (grayscale evidence)', {
    childSessionId,
    reason,
    detail: detail instanceof Error ? detail.message : detail,
    totalUnresolved: governanceIdUnresolvedTotal,
    perIdCount: perId,
    sampledIds: governanceIdUnresolvedSamples.size
  })
}

export async function resolveGovernanceChildId(childSessionId: string): Promise<string> {
  if (!childSessionId || childSessionId.startsWith('ses_')) return childSessionId
  // P0-3 阶段 1：解析不到（映射缺失/查询异常）时灰度计数落盘，随后维持既有
  // 透传（行为不变）。
  let unresolvedReason: 'no-mapping' | 'lookup-error' = 'no-mapping'
  let lookupError: unknown
  try {
    const mapping = await sessionService.getKernelSessionMapping(childSessionId)
    const kernelId = mapping?.agentSessionId
    if (kernelId) return kernelId
  } catch (error) {
    lookupError = error
    unresolvedReason = 'lookup-error'
    logger.warn('resolveGovernanceChildId failed, fallback to raw id', {
      childSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
  logGovernanceIdUnresolved(childSessionId, unresolvedReason, lookupError)
  return childSessionId
}


/**
 * F20 E2-②（2026-10-06，变更档 20261005_模块0_F20E1E2停止链路修复.md）：停止确认
 * IPC 的 ok 判定语义 =「已确证终态（子会话不再运行）」而非「失败」——
 *   - `failed`（含 `reason:'human_aborted'`——human_aborted 结算在 IPC 层的到达形态
 *     即协调器 failed 终态；修前 `state==='failed'` 对它已为 true，spec §二#4「漏
 *     human_aborted」前提不成立的口径登记见 redfirst §四）? 确认；
 *   - `succeeded`（自然完成与停止点击竞态）? 确认（修前误报「停止失败」）；
 *   - `unknown`（无证据）/ `idle`（查无此 key）/ `stopping`（在途）? 非确认。
 */
export function isGovernanceStopConfirmedState(state: string): boolean {
  // M13 H1=A（P1-1）：人类终止的协调器终态为 cancelled，亦属已确证终态。
  return state === 'failed' || state === 'succeeded' || state === 'cancelled'
}

/**
 * M13 R2-7：abort optional body 的 terminal 投影（`CancelReason.Terminal` 5 必填字段
 * + R5-11 可选 note/tags/reasonCode；内核 schema 已支持这三项，属既有载体接线）。
 */
export interface AbortTerminalProjection {
  frameId: string
  state: TerminalRecordState
  cause: TerminalCause
  actor: TerminalActor
  confirmedAt: string
  note?: string
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
}

/**
 * M13 R2-7（2026-10-24，变更档 20261024_模块0_M13终止透传.md）→ R5-11（2026-10-25）：
 * `TerminalStopContext` → 核 abort optional body 的 `terminal` 投影。
 *
 * R5-11：`note/tags/reasonCode` 随同一 abort 投影下发到父 `task` 结果（M2 既有载体
 * `CancelReason.Terminal` 已支持这三项），父级不再只看到「人类终止」而无理由。
 * 只做既有字段接线，不新增契约字段；缺省（undefined/null）不下发（内核可选项）。
 * `confirmedAt` 缺省取发送时刻（与终态帧/record 的确认时刻可能相差一个确认轮询窗；
 * 同 `frameId` 保持可关联）。无上下文调用（全局停止等）不适用本函数。
 */
export function toAbortTerminal(context: TerminalStopContext): AbortTerminalProjection {
  const note = typeof context.note === 'string' && context.note.trim() !== '' ? context.note.slice(0, 120) : undefined
  const tags = Array.isArray(context.tags) && context.tags.length > 0 ? context.tags : undefined
  return {
    frameId: context.frameId,
    state: context.state,
    cause: context.cause,
    actor: context.actor,
    confirmedAt: context.confirmedAt ?? new Date().toISOString(),
    ...(note ? { note } : {}),
    ...(tags ? { tags } : {}),
    ...(context.reasonCode ? { reasonCode: context.reasonCode } : {})
  }
}

/** F20 B6-6：会话流中断单发（原始发送 + F5 失败观测；重试编排在 `interruptKernelSessionByIdWithRetry`）。
 *  f39 W2：保留核响应体并归一为 K_target（`result.affectedSessionIds`）；`ok = result.accepted`。 */
async function tryKernelSessionInterruptOnce(
  kernelSessionId: string,
  attempt: 1 | 2,
  terminal?: AbortTerminalProjection
): Promise<{ ok: boolean; transportFailure: boolean; result?: InterruptKernelResult }> {
  try {
    const body = await eurekaBridgeRequest(
      `/api/session/${encodeURIComponent(kernelSessionId)}/interrupt`,
      // M13 R2-7：有 terminal ? 核 abort optional body `{ terminal }`；无 ? 原无 body 调用
      //（legacy 逐字不变）。
      terminal
        ? {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ terminal })
          }
        : { method: 'POST' },
      { timeoutMs: INTERRUPT_TIMEOUT_MS }
    )
    const result = normalizeKernelInterruptResponse(body)
    return { ok: result.accepted, transportFailure: false, result }
  } catch (error) {
    const transportFailure = isTransportLevelSendFailure(error)
    stopInterruptSendFailTotal += 1
    logger.warn('F20-E1 session-stream interrupt failed', {
      kernelSessionId,
      attempt,
      transportFailure,
      retryScheduled: attempt === 1 && transportFailure,
      error: error instanceof Error ? error.message : String(error),
      cause: describeErrorCause(error),
      interrupt_send_fail_n: stopInterruptSendFailTotal,
      interrupt_retry_n: stopInterruptRetryTotal,
      interrupt_retry_recovered_n: stopInterruptRetryRecoveredTotal
    })
    return { ok: false, transportFailure }
  }
}

/**
 * F20 E1（2026-10-06）：会话流端点中断——桥 `/api/session/:id/interrupt`（记录无关，
 * 无上交记录门；`interruptKernelSession` 同端点的模块级形态）。用途：
 *   ① stopGovernanceChild 首停落 unknown（task 类无上交记录）时的核真相腿回收；
 *   ② 级联停止中未登记 cherry 的树外子会话（FI-5 宿主补偿）直停。
 */
async function interruptKernelSessionById(
  kernelSessionId: string,
  terminal?: AbortTerminalProjection
): Promise<InterruptKernelResult> {
  if (!kernelSessionId) return { accepted: false, affectedSessionIds: [] }
  const once = await tryKernelSessionInterruptOnce(kernelSessionId, 1, terminal)
  return once.result ?? { accepted: once.ok, affectedSessionIds: [] }
}

/**
 * F1（2026-10-08）：会话流中断单发 + 传输级失败单发重试一次——治理两停 unknown 回退
 * 专用（B6-3c R2：回退发送亦在风暴窗被毫秒级拒绝且零兜底）。与短路分支既有重试同源
 * （同一退避常量 / 仅失败路径计支 / 严格单次）；非传输级失败（HTTP 已应答/超时）不重试。
 */
async function interruptKernelSessionByIdWithRetry(
  kernelSessionId: string,
  terminal?: AbortTerminalProjection
): Promise<InterruptKernelResult> {
  if (!kernelSessionId) return { accepted: false, affectedSessionIds: [] }
  const first = await tryKernelSessionInterruptOnce(kernelSessionId, 1, terminal)
  if (first.ok || !first.transportFailure) {
    return first.result ?? { accepted: first.ok, affectedSessionIds: [] }
  }
  stopInterruptRetryTotal += 1
  await new Promise((resolve) => setTimeout(resolve, STOP_INTERRUPT_RETRY_BACKOFF_MS))
  const second = await tryKernelSessionInterruptOnce(kernelSessionId, 2, terminal)
  if (!second.ok) {
    return mergeKTarget(first.result, second.result) ?? { accepted: false, affectedSessionIds: [] }
  }
  stopInterruptRetryRecoveredTotal += 1
  logger.info('F20 B6-6 session-stream interrupt retry recovered', {
    kernelSessionId,
    interrupt_send_fail_n: stopInterruptSendFailTotal,
    interrupt_retry_n: stopInterruptRetryTotal,
    interrupt_retry_recovered_n: stopInterruptRetryRecoveredTotal
  })
  return second.result ?? { accepted: true, affectedSessionIds: [] }
}

/**
 * F20 E1：核 busy 真相表确认 idle（`getKernelBusySessionIds` 驱动方无关权威，D-B6-F）。
 * 三态口径与协调器 T-13 一致：true=busy / false=确认 idle / 'unknown'=窗口内无法取证。
 */
async function pollKernelSessionIdle(
  kernelSessionId: string,
  opts: { attempts?: number; intervalMs?: number; fresh?: boolean } = {}
): Promise<boolean | 'unknown'> {
  const attempts = opts.attempts ?? 10
  const intervalMs = opts.intervalMs ?? 200
  // F702 C5（面-B · W4-05）fresh 消费者显式化：
  // 级联停止链的「空闲确认」是关键判定点 —— 默认每拍**显式** `?fresh=1`
  // （经 `readKernelBusyFreshBounded`：bypass EAS 120ms TTL + 桥 500ms 读微缓存，
  // 500ms 有界 + 单在途）。fresh 是**显式旁路**，不是全局新默认：
  // 500ms 桥缓存 / 120ms EAS TTL 对**非 fresh 读者**（门控 / UI / 普通轮询）
  // 保持不变（缓存不删、缺省不改）。
  // 降级（明确、非静默）：fresh 不可达 / 超时 ? 该拍 `'unknown'`，**不得**作为
  // idle 证据（继续轮询）；预算耗尽仍无 fresh 证据 ? `'unknown'`（不当已停）。
  const fresh = opts.fresh !== false
  for (let attempt = 0; attempt < attempts; attempt++) {
    if (fresh) {
      const probe = await readKernelBusyFreshBounded(kernelSessionId)
      if (probe === false) return false
      // probe === true（busy）/ 'unknown'（无证据）? 本拍不结算，继续轮询
    } else {
      try {
        const busy = await getKernelBusySessionIdsCoalesced()
        if (!busy.includes(kernelSessionId)) return false
      } catch {
        // 单次不可达不作为任何一方的证据——继续轮询至上限（与协调器口径一致）
      }
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  return 'unknown'
}

/**
 * F702 C5 测试挂钩：级联停止链空闲确认轮询（观测 fresh 显式性 / 确认时延）。
 * 仅测试使用；生产路径直接走 `pollKernelSessionIdle`。
 */
export async function __pollKernelSessionIdleForTest(
  kernelSessionId: string,
  opts: { attempts?: number; intervalMs?: number; fresh?: boolean } = {}
): Promise<boolean | 'unknown'> {
  return pollKernelSessionIdle(kernelSessionId, opts)
}

/**
 * F20 B6-2c / C1-3（2026-10-07，变更档 20261007_模块0_F20B6C1停链压缩.md）：
 * 子会话注册来源（task / 治理）结构化读取——短路预检腿①。
 *
 * 数据源 = agents.db `sessions.configuration.kind`（登记路径权威写入的持久标记）：
 *   - `task-child`（`registerChildSession` task 参数化）/ `delegation-child`（核镜像
 *     登记的普通委派来源）? 'task'：与「无上交记录」**同构**——`dispatch.child_session_id`
 *     恒为桥治理 spawn 的会话（`_spawn_homura/_spawn_geass/_spawn_gn004`），kernel task
 *     工具 / 普通委派子会话不可能是 Madoka 派发执行体 ? `settle_submission_human_aborted`
 *     必无记录（6.2.0 §四 D8 的静态依据）；
 *   - `governance-child` ? 'governance'（显式否决——结算 = 承重语义，不得短路）；
 *   - 缺省 / `kernel-mirror` / 不可读 ? 'unknown'（弃权，不提供正向）。
 *
 * fail-safe：任何异常（映射缺失 / 查询失败 / 形状不符）一律 'unknown'——由调用方按
 * 「非 task ? 不短路」处理，绝不以缺省值充当 task 证据。
 */
async function readChildOriginKind(childSessionId: string): Promise<'task' | 'governance' | 'unknown'> {
  const __t0 = Date.now()
  try {
    const mapping = await sessionService.getKernelSessionMapping(childSessionId)
    f02R9b('kind_mapping', {
      childSessionId,
      d: Date.now() - __t0,
      agentId: mapping?.agentId ?? null,
      kernelId: mapping?.agentSessionId ?? null
    })
    if (!mapping?.agentId) return 'unknown'
    const __t1 = Date.now()
    const session = await sessionService.getSession(mapping.agentId, childSessionId)
    f02R9b('kind_session', { childSessionId, d: Date.now() - __t1, total: Date.now() - __t0 })
    const kind = (session?.configuration as Record<string, unknown> | undefined)?.kind
    if (kind === 'task-child' || kind === 'delegation-child') return 'task'
    if (kind === 'governance-child') return 'governance'
    return 'unknown'
  } catch {
    f02R9b('kind_error', { childSessionId, d: Date.now() - __t0 })
    return 'unknown'
  }
}

/**
 * C1-3d-a（2026-10-07，变更档 20261007_模块0_F20B63d主进程修复.md §2.2）：预检腿
 * 超时弃权包装——超时 / 异常 ? 返回 abstain（取「使该腿不成立」的弃权值，由调用方
 * 按非短路处理 ? 回退原两停，fail-safe 语义不变）。底层 promise 不取消（预检腿均
 * 只读无副作用），仅不再等待。
 */
function precheckLegWithTimeout<T>(leg: Promise<T>, timeoutMs: number, abstain: T): Promise<T> {
  return new Promise<T>((resolve) => {
    const timer = setTimeout(() => resolve(abstain), timeoutMs)
    leg.then(
      (value) => {
        clearTimeout(timer)
        resolve(value)
      },
      () => {
        clearTimeout(timer)
        resolve(abstain)
      }
    )
  })
}

/**
 * F20 B6-2c / C1-3（2026-10-07）：task 类子会话停止第一停短路判定——结构化 presence
 * 判据，全程零 message 匹配（6.2.0 §六 未闭合项④的选型结论；三腿定义见变更档 §二）：
 *
 *   ① 本地注册来源：仅 'task' 可进入后续腿；'governance' 显式否决；'unknown' 弃权?否决
 *      （本批取严：不以缺省标记充当 task 证据）；
 *   ② 桥治理记录查询原语（GET /api/governance/child/:sid/status）：`ok===true` = 有记录
 *      ? 否决（与腿①矛盾时以有记录为准）；`ok===false` = OV-1 口径「有证据的否定结论」
 *      （与 F19 E2 生产语义同源）；其余形状 / 不可达 ? 否决（fail-safe）；
 *   ③ 核真相对账原语（`settleTaskChildFromKernelTruth`，含可信门 + 三态口径 + 既有
 *      开关）：非 null 且 `ok:true` = 对账可达 ? 成立；null / KERNEL_UNREACHABLE ? 否决。
 *
 * 短路只跳过「注定 {ok:false} 的治理首停」（6.2.0 §四 D8），后续会话流端点 + 核 busy
 * 确认链原样保留（T-13 口径不放宽：unknown 仍非已停证据）。
 *
 * C1-3d-a 编排（2026-10-07）：腿①保持门控首腿（否决即零外呼——timing T-13 计数 10 /
 * c13 T-3 零预检桥查询的既有契约；本地 DB 读 μs~ms 级，风暴窗瓶颈在 HTTP 腿）；
 * 腿②③ `Promise.all` 并行（串行 1~4s/子 → max(两腿)）+ 各腿独立超时上界
 * （任一腿超时 / 异常 ? 弃权 ? 不短路 ? 回退原两停——语义红线不动）。
 */
async function shouldShortCircuitTaskStop(childSessionId: string, kernelSessionId: string): Promise<boolean> {
  if (STOP_TASK_SHORTCIRCUIT_OFF) return false
  const __t0 = Date.now()
  f02R9b('pf_kind_start', { childSessionId, kernelSessionId })
  const originKind = await precheckLegWithTimeout(
    readChildOriginKind(childSessionId),
    STOP_PRECHECK_KIND_TIMEOUT_MS,
    'unknown' as const
  )
  f02R9b('pf_kind_end', { childSessionId, kernelSessionId, kind: originKind, d: Date.now() - __t0 })
  if (originKind !== 'task') return false
  const __tLegs = Date.now()
  f02R9b('pf_legs_start', { childSessionId, kernelSessionId })
  let __tGov = 0
  let __tTruth = 0
  const [bridgeAbsent, reconciled] = await Promise.all([
    precheckLegWithTimeout(
      (async () => {
        const __t = Date.now()
        f02R9b('pf_gov_start', { childSessionId, kernelSessionId })
        try {
          const response = await eurekaLocalFetch(
            `${resolveBridgeBaseUrl()}/api/governance/child/${encodeURIComponent(kernelSessionId)}/status`,
            { signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS) }
          )
          const body = (await response.json().catch(() => null)) as Record<string, any> | null
          const data = (body?.data ?? body) || {}
          __tGov = Date.now()
          f02R9b('pf_gov_end', { childSessionId, kernelSessionId, d: __tGov - __t, ok: data.ok })
          return data.ok === false
        } catch {
          __tGov = Date.now()
          f02R9b('pf_gov_error', { childSessionId, kernelSessionId, d: __tGov - __t })
          return false
        }
      })(),
      STOP_PRECHECK_LEG_TIMEOUT_MS,
      false
    ),
    precheckLegWithTimeout(
      (async () => {
        const __t = Date.now()
        f02R9b('pf_truth_start', { childSessionId, kernelSessionId })
        const result = await settleTaskChildFromKernelTruth(childSessionId, kernelSessionId).then(
          (value) => value,
          () => null
        )
        __tTruth = Date.now()
        f02R9b('pf_truth_end', {
          childSessionId,
          kernelSessionId,
          d: __tTruth - __t,
          ok: result ? result.ok : null,
          status: result ? result.status : null
        })
        return result
      })(),
      STOP_PRECHECK_LEG_TIMEOUT_MS,
      null
    )
  ])
  const __result = bridgeAbsent === true && reconciled !== null && reconciled.ok === true
  f02R9b('pf_done', {
    childSessionId,
    kernelSessionId,
    d: Date.now() - __tLegs,
    bridgeAbsent,
    reconciledOk: reconciled ? reconciled.ok : null,
    short: __result,
    govEndD: __tGov ? __tGov - __tLegs : null,
    truthEndD: __tTruth ? __tTruth - __tLegs : null
  })
  return __result
}

// ---- F20 B8 / C2（2026-10-08）：预检结果去重（单飞 + 短 TTL）-------------------------
// 消除「P1 停止轮」与「级联停止轮」对同一子会话重复跑三腿预检（b63d R1 短路成立 4 次 =
// 2 子 × 2 轮）。只读判定复用；键含 child+kernel（防跨子错配）。fail-safe 语义不变：
// 缓存 false 只会让后续回退原两停（慢路径），不会放行错误短路；off ? 逐字节回退。
//
// F20 O1（W1 2026-10-09）：由「固定 TTL（每子独立计时）」扩围为「**停止周期**」——
// 相邻预检间隔 > STOP_PRECHECK_DEDUP_MS 即开启新周期（清旧周期条目，跨周期隔离）；
// **同一停止周期内的同子重复预检只算一次**（周期内条目不过期）。覆盖 P1 轮→级联轮
// 重复（实测同子间隔可 >1.85s，原 1500ms 窗覆盖不足）。缓存仍只复用**真实判定结果**，
// 绝不构造；缓存 true 对 task 类子会话恒成立（短路结论由 kind 决定，非时序）。
const precheckDedupCache = new Map<string, { result: boolean; cycle: number }>()
const precheckDedupInflight = new Map<string, Promise<boolean>>()
let stopPrecheckCycleEpoch = 0
let stopPrecheckCycleLastAt = 0

/**
 * O1：返回当前停止周期序号。相邻预检间隔 > STOP_PRECHECK_DEDUP_MS ? 开新周期并清旧条目
 * （跨周期条目不得复用——防长窗口下的无界陈旧复用）；每次调用刷新周期活跃时刻。
 */
function currentStopPrecheckCycle(now: number): number {
  if (now - stopPrecheckCycleLastAt > STOP_PRECHECK_DEDUP_MS) {
    stopPrecheckCycleEpoch += 1
    precheckDedupCache.clear()
  }
  stopPrecheckCycleLastAt = now
  return stopPrecheckCycleEpoch
}

async function shouldShortCircuitTaskStopDeduped(
  childSessionId: string,
  kernelSessionId: string
): Promise<boolean> {
  if (STOP_PRECHECK_DEDUP_MS <= 0) return shouldShortCircuitTaskStop(childSessionId, kernelSessionId)
  const key = `${childSessionId}\u0000${kernelSessionId}`
  const cycle = currentStopPrecheckCycle(Date.now())
  const cached = precheckDedupCache.get(key)
  if (cached && cached.cycle === cycle) return cached.result
  const inflight = precheckDedupInflight.get(key)
  if (inflight) return inflight
  const promise = shouldShortCircuitTaskStop(childSessionId, kernelSessionId).then(
    (result) => {
      precheckDedupCache.set(key, { result, cycle })
      precheckDedupInflight.delete(key)
      return result
    },
    (error) => {
      precheckDedupInflight.delete(key)
      throw error
    }
  )
  precheckDedupInflight.set(key, promise)
  return promise
}

/**
 * ???????? / ?????????????????????????
 * - sessionRelay.activeTurns??? getKernelRunningState ???? active-turn ??? running?
 * - kernelBusyMirror?????? busy ??? idle ????????????
 * - coalesced snapshot????????????????????
 * ??**????**?succeeded/failed/cancelled?????unknown ????T-13??
 */
export function invalidateKernelSessionRunningState(kernelSessionId: string): void {
  try {
    sessionRelay.markTurnInactive(kernelSessionId)
  } catch {
    /* session relay ???????? */
  }
  kernelBusyMirror.busy.delete(kernelSessionId)
  kernelBusySnapshotCache = null
  kernelBusySnapshotInflight = null
}

// ---- F20 C2-1（2026-10-08，Task 7，变更档 20261008_模块0_F20C2终态帧发射与收帧.md）------
// 停止完成推终态帧（架构解主体）：确证即广播——收口时点 = 停链确证时刻 + 帧 ε（不再依赖
// 15s 反查冷却 / 0.32s 采样）。依据：协同 MD §4.2 C2-1（修订版）+ §10.1-2（发射点单点收敛）
// + §11.1-2（F19 独立复核：registry 腿与 kernel-only 腿子集不相交，无双帧面）。
//
// 纪律：
// - 发射点单点：registry 腿 = `stopGovernanceChild` **最终返回点**（终态才发——含 succeeded
//   竞态形态、帧携带实际终态；**unknown 不发**——T-13）；kernel-only 腿 = 级联内独立确证点
//   单发（cause='cascade-complete'）；**第一停返回时不得发**（其返回非确证）；级联循环不另发。
// - 幂等：「同子同终态一帧」Set（终态不可逆为依据，防重复点击/重复级联发第二帧）。
// - 路由：被终止 child 的**呈现父频道**（forest 直接父）优先；kernel-only 腿无 cherry 父名
//   ? 回退**级联发起者频道**；渲染层停腿回退 actor。
// - 载荷：SubagentTerminalRawValue——terminal/reason 严格取契约既有枚举（子集）；
//   scope/reasonText/partial 为 F15 愿景预留（add-only、本批不产出）。
// - 通道：sessionStreamBus.publish（F19 R4a 先例 :4395-4403 同款用法）+ dirty 兜底
//   （丢帧可容忍：视图重开由既有对账路径兜底）；帧是「已确证事实的广播」，不携带未确证状态。
// - 回退开关（Task 7.7）：EUREKA_TERMINAL_FRAME=off|0|false ? 发射点直返（系统回 C1 + 兜底）。

/** 帧型字面（生产者侧；渲染层消费枚举双镜像钉同一表——F19 V3.1 先例，漂移由两侧套件各自红）。 */
export const SUBAGENT_TERMINAL_FRAME_TYPE = 'subagent-terminal' as const
/** 终态字面表（? 契约 terminalStates；unknown 不发，不在帧值域）。 */
export const SUBAGENT_TERMINAL_VALUES = ['failed', 'succeeded', 'cancelled'] as const
/** 理由字面表（= 契约 failureKinds；仅 terminal='failed' 时合法）。 */
export const SUBAGENT_TERMINAL_REASONS = ['error', 'human_aborted', 'timeout'] as const

export type SubagentTerminalValue = (typeof SUBAGENT_TERMINAL_VALUES)[number]
export type SubagentTerminalReason = (typeof SUBAGENT_TERMINAL_REASONS)[number]

/** M13 §2.2.1：TerminalRecord actor 值域。 */
export type TerminalActor = 'human' | 'subagent' | 'system' | 'guard'
/** M13 §2.2.1：TerminalRecord state 值域（terminate 记录）。 */
export type TerminalRecordState = 'cancelled' | 'failed'
/** M13 §2.2.1：TerminalRecord cause 值域。 */
export type TerminalCause = 'human_terminated' | 'timeout' | 'arbitrated' | 'failed'
/** f34 T3-4：终止驱动源（record/terminal 归因分支；缺省 = human，向后兼容）。 */
export type ClusterTerminateDriver = 'human' | 'guard'
/** 归因三元组（actor/state/cause 同源，避免 record 与 terminal 投影漂移）。 */
export interface TerminalAttribution {
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
}
/** `opencode/packages/schema/src/cancel-reason.ts:66-71`：human → cancelled + human_terminated。 */
const HUMAN_TERMINAL_ATTRIBUTION: TerminalAttribution = {
  actor: 'human',
  state: 'cancelled',
  cause: 'human_terminated'
}
/** 同闭集：guard → failed + (timeout|arbitrated)；守卫仲裁固定 arbitrated。 */
const GUARD_TERMINAL_ATTRIBUTION: TerminalAttribution = {
  actor: 'guard',
  state: 'failed',
  cause: 'arbitrated'
}
const CLUSTER_TERMINATE_DRIVERS: ReadonlySet<ClusterTerminateDriver> = new Set(['human', 'guard'])

/** f34 T3-4：按驱动源解析终止归因（缺省 human，保持既有语义逐字不变）。 */
export function resolveTerminalAttribution(driver?: ClusterTerminateDriver): TerminalAttribution {
  return driver === 'guard' ? { ...GUARD_TERMINAL_ATTRIBUTION } : { ...HUMAN_TERMINAL_ATTRIBUTION }
}
/** M13 G-D4：reasonCode = 4 字面量（缺省 null）。 */
export type TerminalReasonCode = 'direction_drift' | 'insufficient_evidence' | 'human_withdrawal' | 'human_note'
/** M13 §2.2.1：evidence.kind = 3 种。 */
export type TerminalEvidenceKind = 'action_receipt' | 'idle_confirm' | 'cancel_reason'

export interface TerminalEvidence {
  kind: TerminalEvidenceKind
  id: string
  source: string
  at: string
}

// ---- f39 W2（统一终止语义 2.0.0）------------------------------------------------------
// 依据：.trae/specs/f39-unified-termination/spec.md §2.0/§2.1/§5.2/§5.3；
//       w0/W0-K1_kernel_design.md（K_target 形状 / runId 回退格式）。
// 纪律：本区段只做 run 级聚合所需的**内部类型与纯辅助**；不改 node 兼容面旧字段。

/** f39：K_target = 目标 abort 的响应（唯一地址；不含逐子 abort 汇总）。 */
export interface KTarget {
  accepted: boolean
  /** 核 `ses_*` id 集合（已过滤非 session job id）。 */
  affectedSessionIds: string[]
  confirmedAt?: string
  targetSessionId?: string
}

/** f39：cherry 侧中断结果（旧 boolean 调用点迁移为 `.accepted`）。 */
export type InterruptKernelResult = KTarget

export type TargetTurnSource = 'origin_input' | 'derived' | 'unassigned'
export type RunAffectState = 'cancelled' | 'failed'
export type RunAffectCause = 'human_terminated' | 'arbitrated' | 'hung' | 'timeout' | 'cascade'

/** run 级受影响条目（主键 (sessionId,runId)）。 */
export interface AffectedRun {
  sessionId: string
  runId: string
  turnId?: string | null
  state: RunAffectState
  cause: RunAffectCause
}

/** 后代连带终止条目（只含有 cherry id 的后代 run；kernel-only 由 kernelOnlySessionIds 承载）。 */
export interface CascadeEntry {
  sessionId: string
  runId: string
  turnId?: string | null
  kernelSessionId?: string
  state: 'cancelled'
  cause: 'cascade'
  confirmedAt?: string
}

/** 根记录独立 cause 闭集（不含 cascade）。 */
export type RootTerminalCause = 'arbitrated' | 'hung' | 'timeout' | 'human_terminated'

/** f39：subtree 活动聚合的 run 引用（公共面只出 cherry id 空间）。 */
export interface SubtreeActivityRunRef {
  sessionId: string
  kernelSessionId?: string
  runId?: string | null
  state: string
  idSpace: 'cherry'
}

export interface SubtreeActivity {
  sessionId: string
  active: boolean
  runningRuns: SubtreeActivityRunRef[]
  runningSessionIds: string[]
  activityUnknown: boolean
  source: 'kernel_status_children' | 'cherry_projection' | 'mixed' | 'unknown'
  observedAt: string
  spawnGraceUntil?: string
  kernelRootSessionId?: string
  kernelOnlyAudit?: string[]
}

/** 归一核 abort 响应（含 `{"data":...}` envelope unwrap；只保留 ses_*）。 */
export function normalizeKernelInterruptResponse(
  body: Record<string, unknown> | undefined | null
): InterruptKernelResult {
  const unwrapped =
    body && typeof body === 'object' && 'data' in body
      ? ((body as { data?: unknown }).data as Record<string, unknown> | undefined)
      : (body ?? undefined)
  const raw = (unwrapped ?? {}) as Record<string, unknown>
  const idsRaw = raw.affectedSessionIds ?? raw.cancelledSessionIds
  const affectedSessionIds = Array.isArray(idsRaw)
    ? Array.from(
        new Set(
          idsRaw.filter((value): value is string => typeof value === 'string' && value.startsWith('ses_'))
        )
      )
    : []
  const acceptedRaw = raw.accepted ?? raw.success
  // 空 body / 200 无字段 = 旧语义受理（legacy）；显式 false 才判未受理。
  const accepted = typeof acceptedRaw === 'boolean' ? acceptedRaw : true
  const confirmedAt = typeof raw.confirmedAt === 'string' ? raw.confirmedAt : undefined
  const targetSessionId = typeof raw.targetSessionId === 'string' ? raw.targetSessionId : undefined
  return {
    accepted,
    affectedSessionIds,
    ...(confirmedAt ? { confirmedAt } : {}),
    ...(targetSessionId ? { targetSessionId } : {})
  }
}

/** 首次非空 K 优先；后一次空 K 不得覆盖已有非空 K（R-ABORTK-CONFLICT 由调用方登记）。 */
export function mergeKTarget(prev: KTarget | undefined, next: KTarget | undefined): KTarget | undefined {
  if (!next) return prev
  if (prev && prev.affectedSessionIds.length >= next.affectedSessionIds.length) return prev
  return next
}

/** W0 冻结的 runId 回退格式（cherry_fallback）。 */
export interface RunIncarnation {
  sessionId: string
  runId: string
  startedAtMs: number
  seq: number
  endedAtMs?: number
}

/** M13 CORE-C2：原子终止记录（唯一事实源；恰好 15 个顶层字段）。 */
export interface TerminalRecord {
  frameId: string
  idempotencyKey: string
  targetSessionId: string
  parentSessionId: string
  scope: ClusterTerminateScope
  affected: string[]
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
  requestedAt: string
  confirmedAt: string
  evidence: TerminalEvidence[]
  note: string | null
  tags: string[]
  reasonCode: TerminalReasonCode | null
  // f39 2.0.0 run 级字段（W2 聚合路径填充；node legacy 兼容路径可缺省）。
  targetRunId?: string | null
  targetTurnId?: string | null
  targetTurnSource?: TargetTurnSource
  affectedRuns?: AffectedRun[]
  kernelOnlySessionIds?: string[]
  cascade?: CascadeEntry[]
}

/**
 * f34 C-f34-3（2026-11-04 人类授权「根会话语义特殊处理」）：
 * eureka 根会话语义的一等终止记录。**M13 TerminalRecord 的同构兄弟**，不是对 M13 的修改：
 * - `parentSessionId` 恒 `null`（根无祖先，这是一等根语义，不是缺失/空串/自指）；
 * - `scope='root'` 与 `node|subtree` 区分，避免污染子节点唯一真相源；
 * - `actor='guard'` 仅 guard 发起的根仲裁产出；人类自控 root 仍走输入栏 human_aborted。
 * 契约提案包：test_reports/f34/w1/root_semantics_20261104/contract_package/root_terminal_record.schema.json。
 */
export type RootTerminalScope = 'root'
export interface RootTerminalRecord {
  frameId: string
  idempotencyKey: string
  targetSessionId: string
  parentSessionId: null
  scope: RootTerminalScope
  affected: string[]
  // f39 2.0.0：统一根记录（guard 仲裁 或 human 根/全局停止）。
  actor: 'guard' | 'human'
  state: 'cancelled' | 'failed'
  cause: RootTerminalCause
  requestedAt: string
  confirmedAt: string
  evidence: TerminalEvidence[]
  note: string | null
  tags: string[]
  reasonCode: TerminalReasonCode | null
  // f39 2.0.0 run 级字段（root 例外：affectedRuns 只收后代 run，根 run 由 targetRunId 承载）。
  targetRunId?: string | null
  targetTurnId?: string | null
  targetTurnSource?: TargetTurnSource
  affectedRuns?: AffectedRun[]
  kernelOnlySessionIds?: string[]
  cascade?: CascadeEntry[]
}

/** M13 V-M9：终态帧 observation 投影（7 字段子集；record 缺失则不携带）。 */
export interface TerminalFrameProjection {
  frameId: string
  targetSessionId: string
  parentSessionId: string
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
  confirmedAt: string
}

/**
 * R2-1：停止链可选终止上下文（有上下文 ? 以 cancelled/human_terminated 发射，不写 human_aborted）。
 * R5-11：note/tags/reasonCode 为**既有 M13 record 字段**的同帧说明；随 abort 投影下发给父 task 块
 * （不新增契约字段，不进 M9 7 字段投影）。
 */
export interface TerminalStopContext {
  frameId: string
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
  confirmedAt?: string
  note?: string | null
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
}

  /** 终止终态帧载荷（cherry 内部 raw chunk；非 public 契约——协同 MD §3.6）。 */
  export interface SubagentTerminalRawValue {
  type: typeof SUBAGENT_TERMINAL_FRAME_TYPE
  /** cherry 寻址（渲染层块配对主键——与 childToBlockIdMap 同空间；kernel-only 腿可携核 id）。 */
  childSessionId: string
  /** 核 ses id（审计/深查，可缺省）。 */
  childKernelSessionId?: string
  /** 帧路由锚（发到该父频道；由主进程在发射时补齐）。 */
  parentSessionId?: string
  /** W1b 收口 GAP-4（add-only）：run 身份（可得时输出；渲染侧用于丢弃乱序旧 run 终态帧）。 */
  runId?: string
  /** 终态（? 契约 terminalStates）。 */
  terminal: SubagentTerminalValue
  /** 失败分类（= 契约 failureKinds；terminal='failed' 时附）。 */
  reason?: SubagentTerminalReason
  /** 事件源分类（审计/S2 统一化后区分）。 */
  cause: 'stop-confirmed' | 'cascade-complete' | 'natural-settle'
  /** 主进程确证时刻（真值时点——判据用它算端到端时延）。 */
  atMs: number
  /** 收口文案（沿用既有 decision 语义）。 */
  decision?: string
  /** M13 V-M9：record 观察投影（7 字段；仅终止 record 路径携带，add-only）。 */
  terminalProjection?: TerminalFrameProjection
  // ── 愿景预留（F15，本批不产出、消费端零行为）──
  scope?: 'node' | 'subtree' | 'set'
  reasonText?: string
  partial?: { ref?: string; summary?: string }
}

/** 回退开关（模块加载期一次求值；off ? 发射点直返——系统回 C1 + 15s 反查兜底）。 */
const TERMINAL_FRAME_OFF: boolean = /^(off|0|false)$/i.test(process.env.EUREKA_TERMINAL_FRAME ?? '')

/**
 * A2（2026-12-10 幂等修复）：「同 child + 同 run 仅一个终态值」幂等表。
 *
 * 旧实现 = `Set<`${child}\u0000${terminal}`>` —— 同 child 的 `failed` 与 `cancelled` 各占一 key
 * ⇒ 同一次停止可发两互斥终态帧（运行实证 ses_rtn5… failed+cancelled 同 atMs）。
 * 新实现 = `Map<childSessionId, runToken>` —— 同 child 同 runToken 只准一帧（先到者占位），
 * runToken 变化 = 新 run 允许再发；默认 `__legacy__`（每 child 唯一，兼容「同子同终态一帧」
 * 并顺带压掉互斥双发）。尺寸 ≤ child 数（优于旧无上界 Set，不引入新泄漏）。
 */
/**
 * A2 回修（2026-12-10 round 2）：per-child **run epoch** —— natural-settle 与 stop/cascade
 * **共用同一 run 命名空间**（`epoch:<n>`），消除 `ns:<seq>` vs `__legacy__` 跨源双发。
 * 新 run 证据（子会话 `session.status busy`/`session.created`）bump epoch ⇒ 放行新 run；
 * 同 run 内所有终态帧（natural + stop + cascade）落同一 token ⇒ first-wins 恰一帧。
 * 有界：epoch map 与 latch map 均 ≤ child 数（进程内曾见 child），不引入新泄漏。
 */
const childTerminalRunEpoch = new Map<string, number>()
function currentChildTerminalRunToken(childSessionId: string): string {
  return `epoch:${childTerminalRunEpoch.get(childSessionId) ?? 0}`
}
function bumpChildTerminalRunEpoch(childSessionId: string): void {
  childTerminalRunEpoch.set(childSessionId, (childTerminalRunEpoch.get(childSessionId) ?? 0) + 1)
}
const emittedChildTerminalFrames = new Map<string, string>()

export interface EmitChildTerminalFrameInput {
  childSessionId: string
  childKernelSessionId?: string
  terminal: SubagentTerminalValue
  reason?: SubagentTerminalReason
  cause: SubagentTerminalRawValue['cause']
  decision?: string
  /** W1b 收口 GAP-4（add-only）：run 身份（缺省取 SessionRelay 跟踪的 per-child 当前 runId；均无则不出键）。 */
  runId?: string
  /** 路由回退频道（呈现父不可解析时）：渲染层停腿 = actor；kernel-only 腿 = 级联发起者。 */
  fallbackChannelId?: string
  /** M13 V-M9：可选 record 观察投影（add-only；旧字段/幂等键不变）。 */
  terminalProjection?: TerminalFrameProjection
  /**
   * A2 回修（2026-12-10 round 2）：run 级幂等键（同 child 同 runToken 只发一帧）。缺省 =
   * 当前 child run epoch（`epoch:<n>`，natural/stop/cascade 同源 ⇒ 同 run 互斥、新 run 放行）。
   */
  runToken?: string
}

/**
 * C2-1 终态帧发射（单点收敛 + 同子同终态幂等 + 呈现父频道路由 + dirty 兜底）。
 * @returns 是否实际发射（开关关 / 幂等命中 / 无路由频道 ? false）
 */
export function emitChildTerminalFrame(input: EmitChildTerminalFrameInput): boolean {
  const childSessionId = typeof input.childSessionId === 'string' ? input.childSessionId : ''
  if (!childSessionId) return false
  // 加固 ADV-4：任何终态帧发射尝试（含幂等抑制 false / 无路由 / 开关 off）都表示已观测到该 child 终态
  // ⇒ 统一递增 terminal 观测序号，令在途 restore `/state running` 探针失效（不得在终态之后复活 resumed）。
  sessionRelay.noteChildTerminalObserved(childSessionId)
  if (TERMINAL_FRAME_OFF) return false
  // A2 回修（2026-12-10 round 2）：缺省 = 当前 child run epoch（natural 与 stop/cascade 同源
  // ⇒ 同 run 只一帧；显式 runToken 仍可覆盖，供测试/特殊调用）。新 run 由 epoch bump 放行。
  const runToken =
    typeof input.runToken === 'string' && input.runToken.length > 0
      ? input.runToken
      : currentChildTerminalRunToken(childSessionId)
  const latchedRunToken = emittedChildTerminalFrames.get(childSessionId)
  if (latchedRunToken !== undefined && latchedRunToken === runToken) {
    logger.debug('F20 terminal frame suppressed (duplicate child+run terminal)', {
      childSessionId,
      terminal: input.terminal,
      runToken
    })
    return false
  }
  // 路由：呈现父频道（forest 直接父 = 被停 child 的委派块所在视图）→ 回退发起者频道
  const parentCherryId = sessionRelay.parentOf(childSessionId)
  const channelId = parentCherryId ?? input.fallbackChannelId ?? null
  if (!channelId) {
    logger.warn('F20 terminal frame dropped: no routable channel (frame path best-effort)', {
      childSessionId,
      terminal: input.terminal,
      cause: input.cause
    })
    return false
  }
  emittedChildTerminalFrames.set(childSessionId, runToken)
  const relay = sessionRelay.findByCherryId(channelId)
  const agentId = relay?.agentId ?? 'eureka'
  const atMs = Date.now()
  const decision =
    input.decision ??
    (input.terminal === 'failed' && input.reason === 'human_aborted'
      ? '停止确证：子会话已被人类中止'
      : undefined)
  // W1b 收口 GAP-4（add-only）：显式 runId 优先，否则取 SessionRelay 跟踪值；均无则不出键。
  const explicitRunId = typeof input.runId === 'string' ? input.runId.trim() : ''
  const frameRunId = explicitRunId || sessionRelay.getChildCurrentRunId(childSessionId) || ''
  const rawValue: SubagentTerminalRawValue = {
    type: SUBAGENT_TERMINAL_FRAME_TYPE,
    childSessionId,
    ...(input.childKernelSessionId ? { childKernelSessionId: input.childKernelSessionId } : {}),
    parentSessionId: channelId,
    ...(frameRunId ? { runId: frameRunId } : {}),
    terminal: input.terminal,
    ...(input.reason ? { reason: input.reason } : {}),
    cause: input.cause,
    atMs,
    ...(input.terminalProjection ? { terminalProjection: input.terminalProjection } : {}),
    ...(decision ? { decision } : {})
  }
  // 封装层钉死：与 subagent-start/finish 同构（raw chunk：载荷在 rawValue；v2 envelope 教训）
  const rawFrame = { type: 'raw', rawValue } as unknown as TextStreamPart<Record<string, any>>
  try {
    sessionStreamBus.publish(channelId, {
      sessionId: channelId,
      agentId,
      type: 'chunk',
      chunk: rawFrame
    })
    if (!sessionStreamBus.hasSubscribers(channelId) && !sessionRelay.isDirty(channelId)) {
      sessionRelay.markDirty(channelId)
    }
  } catch (error) {
    // 帧是 best-effort 广播：订阅者异常不得反向破坏停止确认主链（停链结果已定）
    logger.warn('F20 terminal frame publish failed (stop outcome unaffected)', {
      childSessionId,
      channelId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
  // MB-3 观测面（每子一行；帧数==子数 + atMs 与块翻转时差判据的数据源）
  logger.info('F20 terminal frame emitted', {
    childSessionId,
    childKernelSessionId: input.childKernelSessionId,
    channelId,
    terminal: input.terminal,
    reason: input.reason,
    cause: input.cause,
    atMs
  })
  return true
}

/**
 * 停止确认闭环入口：interrupt → 轮询核端 busy → 确认 idle 才 failed(human_aborted)。
 * 渲染层经 IPC 触发；HTTP 200 不算证据。
 */
export async function stopGovernanceChild(
  childSessionId: string,
  actorSessionId?: string,
  terminalContext?: TerminalStopContext,
  options?: { allowGuardRootSelf?: boolean; driver?: ClusterTerminateDriver }
): Promise<ChildLifecycleStatus & { abortK?: KTarget }> {
  // f39 W2：目标 abort 的 K_target 唯一载体（向后兼容：旧 `.state/.reason/.cause` 逐字保留）。
  let abortK: KTarget | undefined
  const captureAbortK = (next: KTarget | undefined): void => {
    abortK = mergeKTarget(abortK, next)
  }
  // f14 SB4 / E56（§5.5 中止=control）：越权求值（共用 SB3 森林）；越权 **fail-loud 拒绝**（抛出）。
  // f34 C-f34-3：**仅** guard 发起的根终止走专用门；其余一律走既有严格祖先门（不削弱）。
  if (options?.allowGuardRootSelf) {
    assertGuardRootArbitration(actorSessionId, childSessionId, options.driver)
  } else {
    guardChildAction(actorSessionId, childSessionId, 'control')
  }
  // F-A：渲染层传入 Cherry id，先解析为核 ses id（协调器/桥接/事务库 key）
  const kernelSessionId = await resolveGovernanceChildId(childSessionId)
  // F20 E2-①（P0-3 阶段 2 翻转，2026-10-06）：未解析且非 ses_ 核 id 形态 ? 显式拒绝
  // （fail-close）——不向桥/核发任何 POST。修前原样透传会把核不认识的 id 打到桥治理
  // 端点（timing.test.ts:581-601 在 pnpm exec 下实证）；灰度计数证据已足（P0-3 阶段 1）。
  if (kernelSessionId === childSessionId && !childSessionId.startsWith('ses_')) {
    logger.error('F20-E2① stopGovernanceChild refused (fail-close): unresolved governance child id, no interrupt sent', {
      childSessionId,
      reason: 'no-mapping'
    })
    return { childSessionId, state: 'unknown' as const }
  }
  // P2 插桩（2026-08-28 停止链路立项）：记录协调器当前状态——终态短路（设计内 no-op）
  // 与 running 态继续 interrupt 在日志上可区分
  logger.info('P2 stopGovernanceChild invoked', {
    childSessionId,
    kernelSessionId,
    coordinatorState: childSessionCoordinator.getStatus(kernelSessionId).state,
    // f14 SB2b / E54 补强（GN-004 O-1 主进程读面）：读唯一状态机的统一状态投影，
    // 使主进程「是否运行中/是否收口」判定经状态机口径（消除 getState() 定义后零读取）。
    unifiedState: childSessionCoordinator.getState(kernelSessionId)
  })
  // ---- F20 B6-2c / C1-3（2026-10-07，变更档 20261007_模块0_F20B6C1停链压缩.md）----
  // task 类子会话（真无上交记录）第一停短路：桥治理端点对该类注定 {ok:false}
  // （6.2.0 §四 D8 实测；两停对核 = 同一 abort，幂等结构性成立）——跳过治理首停，
  // 直走会话流端点 + 核 busy 确认（停链 3.4~4.3s → ~1.0~1.5s）。护栏（fail-safe）：
  // 预检任一腿不确定 ? 原两停串行结构原样保留（见 shouldShortCircuitTaskStop）。
  //
  // F20 C2-1（2026-10-08）：两停/短路结构收口为**单一出口**——终端确证（failed/succeeded）
  // 从出口统一发射终态帧（unknown 不发——T-13）；「第一停返回时不得发」（其返回非确证，
  // 回收腿确证才是终局）。
  let final: ChildLifecycleStatus
  // P1-1（M13 H1=A）：人类终止上下文 ? 协调器终态 cancelled + human_terminated
  //（无上下文调用保持旧 failed(human_aborted) 语义——terminalFrame/e1e2 回归锁）。
  // f34 T3-4：guard 归因（failed/arbitrated）不向协调器传 terminal——协调器缺省即
  // failed，其文档语义「缺省保持旧行为（guard/system/全局停止）」；record/terminal 投影
  // 统一由 terminalContext 决定（不把 guard 的 failed 改写成 cancelled）。
  const humanTerminal =
    terminalContext?.state === 'cancelled' && terminalContext.cause === 'human_terminated'
  const terminalStopOptions = humanTerminal
    ? { terminal: { state: 'cancelled' as const, cause: 'human_terminated' as const } }
    : {}
  // M13 R2-7：核 abort optional body 的 terminal（同一终止事务只取一次时刻——重试发送不漂移；
  // 无上下文 = undefined ? 无 body legacy）。
  const abortTerminal = terminalContext ? toAbortTerminal(terminalContext) : undefined
  const stopWaitForChangeRaw = stopMirrorWakeEnabled ? waitForKernelBusyChange : undefined
  // R15 W1-E3：停止确认只用新鲜证据——pollBusy 一律走 `probeKernelBusyForStop`
  // （fresh：bypass 120ms 主进程 TTL + 桥 500ms 微缓存；mirror 说 idle 时再取 fresh
  // 核快照复核；fresh 不可达 ? 'unknown'，协调器不会结算）。
  // R15 W1-E11：每次停止创建一份有界 fresh 复核预算（本 stop 的全部确认拍共享 ? 硬上限每 stop）。
  // R15 round3 · F4（面-A leader 裁决 / 人类方案）：**user stop 语义点**——进入 coordinator.stop（含 interrupt）
  // 之前，独立入口先发一次**有界 fresh**（复用 E11 `readKernelBusyFreshBounded`：`?fresh=1`、bypass
  // 120ms/500ms、500ms 超时、单在途），结果 **seed 进等待循环首拍（跳过首拍）**：
  // - seed===false（入口已 idle）? 首拍直接 false，无需等被饿死的拍即结算（消除 T1/T3 尾于“入口已闲”场景）；
  // - seed===true（入口忙，正常）? 首拍直接 true（跳过首拍自身 probe，少一次多余 poll），随后按原拍循环；
  // - seed==='unknown'（超时/不可达）? **不注入**，回落原拍循环（绝不当 idle；T-13 口径不变）。
  // 幂等：`f4SeedConsumed` 一次性消费。N1 不受影响（N1 走 probeKernelBusyForStop 默认入口 + 测试自接默认
  // pollBusy，不经本生产 stopPollBusy 的 seed 路径）。成本：每次停止 +1 次本地 HTTP（受 500ms 超时/单在途约束）。
  const f4SeedBusy: boolean | 'unknown' = await readKernelBusyFreshBounded(kernelSessionId)
  let f4SeedConsumed = false
  const stopBusyState = createStopBusyProbeState()
  // R15 round2 · F1（Q-B=A）：停止确认为首拍 busy 也取一次有界 fresh（消除 T1 首拍陈旧回显尾）。
  const stopBusyProbeOptions: StopBusyProbeOptions = { forceFreshFirstOnBusy: true }
  const stopPollBusy = F02_R9B_INSTRUMENT
    ? async (sid: string): Promise<boolean | 'unknown'> => {
        if (!f4SeedConsumed) {
          f4SeedConsumed = true
          if (f4SeedBusy !== 'unknown') {
            f02R9b('confirm_poll_end', { sid, childSessionId, result: f4SeedBusy, seeded: true })
            return f4SeedBusy
          }
        }
        const __t = Date.now()
        f02R9b('confirm_poll_start', { sid, childSessionId })
        const r = await probeKernelBusyForStop(sid, stopBusyState, stopBusyProbeOptions)
        f02R9b('confirm_poll_end', { sid, childSessionId, result: r, d: Date.now() - __t })
        return r
      }
    : async (sid: string): Promise<boolean | 'unknown'> => {
        if (!f4SeedConsumed) {
          f4SeedConsumed = true
          if (f4SeedBusy !== 'unknown') return f4SeedBusy
        }
        return probeKernelBusyForStop(sid, stopBusyState, stopBusyProbeOptions)
      }
  const stopWaitForChange = F02_R9B_INSTRUMENT && stopWaitForChangeRaw
    ? async (sid: string, timeoutMs: number): Promise<unknown> => {
        const __t = Date.now()
        f02R9b('wake_start', { sid, childSessionId, timeoutMs })
        const r = await stopWaitForChangeRaw(sid, timeoutMs)
        f02R9b('wake_end', { sid, childSessionId, d: Date.now() - __t })
        return r
      }
    : stopWaitForChangeRaw
  if (await shouldShortCircuitTaskStopDeduped(childSessionId, kernelSessionId)) {
    logger.info('F20 C1-3 stop short-circuit (task-class child, governance first stop skipped)', {
      childSessionId,
      kernelSessionId
    })
    // C1-3d-c：确认轮询节奏 50ms×40（睡眠预算与原 200ms×10 等额，粒度 4× 细——
    // 确认尾检测分辨率 ≈RTT+50ms；首查即时 = 协调器既有 probe-then-sleep）。
    final = await childSessionCoordinator.stop(kernelSessionId, {
      ...terminalStopOptions,
      interrupt: async (sid) => {
        const first = await interruptKernelSessionById(sid, abortTerminal)
        captureAbortK(first)
        if (first.accepted) return 'accepted'
        // 短路路径唯一一发中断（治理首停已跳）：瞬时失败单发重试一次（退避标定见常量注释）
        await new Promise((resolve) => setTimeout(resolve, STOP_INTERRUPT_RETRY_BACKOFF_MS))
        const second = await interruptKernelSessionById(sid, abortTerminal)
        captureAbortK(second)
        return second.accepted ? 'accepted' : 'error'
      },
      // F20 W2 / O11(i)：证据通道 push 化——优先读 in-process busy mirror，未就绪/异常回退 coalesced。
      pollBusy: stopPollBusy,
      ...(stopWaitForChange ? { waitForChange: stopWaitForChange } : {}),
      confirmIntervalMs: STOP_CONFIRM_INTERVAL_MS,
      confirmAttempts: STOP_CONFIRM_ATTEMPTS
    })
  } else {
    const first = await childSessionCoordinator.stop(kernelSessionId, {
      ...terminalStopOptions,
      interrupt: async (sid) => {
        const r = await interruptGovernanceChildConfirmed(sid, abortTerminal)
        captureAbortK(r.abortK)
        return r.ok ? 'accepted' : 'error'
      },
      pollBusy: isGovernanceChildBusy
    })
    // F20 E1/E2 核真相腿回收（liveplan L-4）：首停落 unknown 的主形态 = task 类子会话
    // （桥治理端点先打核 abort、结算因无上交记录拒 ? {ok:false} ? 协调器 interrupt
    // 'error' ? unknown——核实际已被打停却终局 unknown）。回收：unknown 可重试语义
    // （F-D）上经**会话流端点**（无上交记录门）补一发中断 + 核 busy 真相表确认 idle
    // ? failed(human_aborted)。「无上交记录」不再终局 unknown；桥死/核死仍 unknown
    // （不可达不是已停的证据——T-13 口径不放宽）。
    // C1-3 连带（2026-10-07）：task 类主路径已由上方短路承接；本回收腿保留为
    // 回退面（预检不确定）与治理子会话 unknown 的兜底，语义不变。
    if (first.state === 'unknown') {
      // C1-3d-c：回收腿同源节奏常量（与短路路径一致；治理首停腿保持默认节奏——其尾由
      // 桥内部 200ms×10 主导，外层首拍即收口，且开关回退时原两停治理腿节奏不变）。
      final = await childSessionCoordinator.stop(kernelSessionId, {
        ...terminalStopOptions,
        // F20 B6-6 F1（2026-10-08）：回退发送在传输级失败时单发重试一次（与首停同批补兜底）。
        interrupt: async (sid) => {
          const r = await interruptKernelSessionByIdWithRetry(sid, abortTerminal)
          captureAbortK(r)
          return r.accepted ? 'accepted' : 'error'
        },
        // F20 W2 / O11(i)：证据通道 push 化——同短路路径（mirror 优先，回退 coalesced）。
        pollBusy: stopPollBusy,
        ...(stopWaitForChange ? { waitForChange: stopWaitForChange } : {}),
        confirmIntervalMs: STOP_CONFIRM_INTERVAL_MS,
        confirmAttempts: STOP_CONFIRM_ATTEMPTS
      })
    } else {
      final = first
    }
  }
  // P1-1 边界兜底：真实协调器带 terminal 上下文已落 cancelled（幂等 no-op）；但若下游替身/
  // 旧实现返回 failed，则在此把 M10 收口为 cancelled + human_terminated（与 record 同源）。
  // f34 T3-4：改写仅对 human 上下文（cancelled）生效；guard 的 failed 保持 failed。
  if (terminalContext && terminalContext.state === 'cancelled' && final.state === 'failed') {
    final = childSessionCoordinator.settleFromEvidence(
      kernelSessionId,
      'cancelled',
      undefined,
      undefined,
      terminalContext.cause === 'human_terminated' ? 'human_terminated' : undefined
    )
  }
  // ---- F20 C2-1 发射点（唯一出口）：终态才发；unknown 不发（T-13）----
  // R2-1（M13）：携带终止上下文时，人类终止帧以 cancelled 发射且不带 reason='human_aborted'
  //（旧无上下文调用行为逐字不变——terminalFrame/e1e2 回归锁）。
  if ((final.state === 'failed' || final.state === 'cancelled') && terminalContext) {
    const confirmedAt = terminalContext.confirmedAt ?? new Date().toISOString()
    terminalContext.confirmedAt = confirmedAt
    const parentSessionId = sessionRelay.parentOf(childSessionId)
    emitChildTerminalFrame({
      childSessionId,
      childKernelSessionId: kernelSessionId,
      terminal: terminalContext.state,
      cause: 'stop-confirmed',
      fallbackChannelId: actorSessionId,
      ...(parentSessionId
        ? {
            terminalProjection: {
              frameId: terminalContext.frameId,
              targetSessionId: childSessionId,
              parentSessionId,
              actor: terminalContext.actor,
              state: terminalContext.state,
              cause: terminalContext.cause,
              confirmedAt: terminalContext.confirmedAt
            }
          }
        : {})
    })
  }
  if (final.state === 'failed' || final.state === 'cancelled' || final.state === 'succeeded') {
    invalidateKernelSessionRunningState(kernelSessionId)
  }
  // f34 T3-4：携带终止上下文且已由上方分支发射（failed/cancelled）? 不重复发第二帧；
  // succeeded 竞态仍按既有语义发 succeeded 帧（无上下文路径逐字不变）。
  const emittedTerminalContextFrame =
    !!terminalContext && (final.state === 'failed' || final.state === 'cancelled')
  if ((final.state === 'failed' || final.state === 'succeeded') && !emittedTerminalContextFrame) {
    emitChildTerminalFrame({
      childSessionId,
      childKernelSessionId: kernelSessionId,
      terminal: final.state,
      reason: final.state === 'failed' ? final.reason : undefined,
      cause: 'stop-confirmed',
      fallbackChannelId: actorSessionId
    })
  }
  return { ...final, ...(abortK ? { abortK } : {}) }
}

// ---- f27 WP-D（2026-10-17，变更档 20261017_模块0_f27WP-D终止与上级留言.md）---------------
// 集群树动作段：终止（node / subtree 域）+ 上级留言投递（C3 冻结契约的主进程对端）。
//
// 契约（C3，2026-10-17 主线程冻结；topology §6.1）：
//   `useClusterTreeActions(actorSessionId): { terminateNode(id, scope); sendParentMessage(id, text?) }`；
//   IPC 载荷形状 `{sessionId, scope}` / `{parentSessionId, text, actorSessionId}`。
//   **偏差登记（回报主线程裁定）**：终止载荷在冻结文本 `{sessionId, scope}` 之上补
//   `actorSessionId`——§5.5 越权闸门不可省略「谁在发起」（缺 actor 对已登记目标必然
//   fail-loud，见 guardChildAction；省略将使 F3「终止应成功」不可达）；该字段与同批冻结的
//   留言载荷字段一致，亦为既有 interrupt 通道同款约定（`{sessionId, actorSessionId}`）。
//
// 纪律：
// - I5：终止**一律复用既有停止链**（`stopGovernanceChild`：§5.5 gate fail-loud + 协调器
//   interrupt→核 busy 确证 + C2-1 唯一出口终态帧 + 终态不可逆）；subtree 域的后代级联复用
//   F20 E1 `stopSessionCascade`（逐子走同一停止链，actor=被停节点自身，严格祖先保持）。
//   不另造停止路径、不直杀进程。
// - I6：留言可选——空留言 = 无投递（不发任何 POST）；留言只投 payload 指定的上级会话
//   （`parentSessionId`；由调用方按 C1 VM `parentId` 解析，不投被终止节点自身）。
// - 越权 fail-loud：终止经既有 §5.5 gate（FORBIDDEN/MISSING_ACTOR 抛出）；留言经
//   `assertClusterMessageAuthorized`（同源 gate；目标=演员自身会话时放行——自身注入非越权）。

/** 集群树终止域（C3 冻结载荷 `{sessionId, scope}` 之 scope）。 */
export type ClusterTerminateScope = 'node' | 'subtree'

/**
 * 集群树终止结果（IPC 响应）。ok = 已确证终态（failed 含 human_aborted / succeeded 竞态，
 * 同 `isGovernanceStopConfirmedState` 口径——unknown/idle/stopping 均非确证）。
 */
export interface ClusterTerminateResult {
  ok: boolean
  state: string
  reason?: string
  scope: ClusterTerminateScope
  /**
   * M13 CORE-C2/V-M4：唯一事实源投影（record 缺失 = 不伪造，UI unknown）。
   * f34 C-f34-3：guard 发起的根终止产出 `RootTerminalRecord`（scope=root / parent=null）；
   * 子代理仍为 M13 `TerminalRecord`（15 字段逐字不变）。
   */
  record?: TerminalRecord | RootTerminalRecord | null
}

/** R2-1：terminate 同帧选项（note/tags/reasonCode 进同一 record；idempotencyKey 跨层幂等）。 */
export interface ClusterTerminateOptions {
  note?: string | null
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
  idempotencyKey?: string
  /**
   * f34 T3-4：驱动源。`guard` ? record/terminal 归因 `guard/failed/arbitrated`；
   * 缺省（或 `human`）保持 `human/cancelled/human_terminated` 既有语义。
   */
  driver?: ClusterTerminateDriver
}

/**
 * 上级留言投递结果（IPC 响应）。delivered=false 的 reason：
 * - `empty`：空留言（I6：终止不依赖留言——不视为错误、不发 POST）；
 * - `unresolved`：会话 id 不可解析且非核 ses_ 形态（fail-close 不误打，同 stopGovernanceChild F20 E2-① 口径）；
 * - `bridge-error`：桥/核投递失败（传输失败 / 非 2xx / 桥答非 ok）——不伪造成功。
 */
export interface ClusterParentMessageResult {
  delivered: boolean
  reason?: 'empty' | 'unresolved' | 'bridge-error'
}

/** R2-1：进程内幂等表（有界 256 FIFO；同 key 返回同一 result，停止链只跑一次）。 */
const CLUSTER_TERMINATE_IDEMPOTENCY_LIMIT = 256
const clusterTerminateResults = new Map<string, Promise<ClusterTerminateResult>>()

function rememberClusterTerminate(key: string, run: Promise<ClusterTerminateResult>): void {
  clusterTerminateResults.set(key, run)
  while (clusterTerminateResults.size > CLUSTER_TERMINATE_IDEMPOTENCY_LIMIT) {
    const oldest = clusterTerminateResults.keys().next().value
    if (typeof oldest !== 'string') break
    clusterTerminateResults.delete(oldest)
  }
}

/**
 * P1-4（GN-004 R2R3）：subtree 实际受影响面解析。
 *
 * 停止前取已登记后代 `{cherryId, kernelSessionId}`（并行、保序、失败跳过）——停止后森林可能
 * 被改写，故必须先快照；kernel-only（无 cherry 映射）后代**不得伪造**，此处即排除。
 */
async function resolveRegisteredDescendantPairs(
  sessionId: string
): Promise<Array<{ cherryId: string; kernelSessionId: string }>> {
  let descendantCherryIds: string[] = []
  try {
    const layered = sessionRelay.layeredDelegation(sessionId)
    // byDepth 的 index = 节点绝对 depth（非相对层号）；slice(1) + 排除 target 保证
    // 「已登记后代、去重、不含 target 自身」。
    descendantCherryIds = layered.byDepth
      .slice(1)
      .flat()
      .map((node) => node.id)
      .filter((id) => id !== sessionId)
  } catch (error) {
    logger.warn('f27 P1-4: subtree descendants unavailable (affected=[])', {
      sessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return []
  }
  const unique = Array.from(new Set(descendantCherryIds))
  const resolved = await Promise.all(
    unique.map(async (cherryId) => {
      try {
        const mapping = await sessionService.getKernelSessionMapping(cherryId)
        if (mapping?.agentSessionId) return { cherryId, kernelSessionId: mapping.agentSessionId }
        logger.debug('f27 P1-4: descendant without kernel mapping excluded from affected', { cherryId })
        return null
      } catch (error) {
        logger.warn('f27 P1-4: descendant mapping lookup failed (excluded from affected)', {
          cherryId,
          error: error instanceof Error ? error.message : String(error)
        })
        return null
      }
    })
  )
  return resolved.filter((pair): pair is { cherryId: string; kernelSessionId: string } => pair !== null)
}

/** P1-4：受影响终态集合（实际被停止/投影且已确证的后代）。 */
const AFFECTED_OUTCOME_STATES: ReadonlySet<string> = new Set(['cancelled', 'failed', 'succeeded'])

/**
 * P1-4（A6「实际受影响后代」）：按级联 outcomes 过滤——
 * - 仅保留 outcome ∈ {cancelled, failed, succeeded} 的后代（未确证/被拒/出错排除并留痕）；
 * - kernel-only（无 cherry 映射）不得伪造，排除并 info 留痕；
 * - 去重、保序（按停止前登记序）；不含 target；无后代 ? []。
 *
 * R8-E2b（GN-004 O-2/O-4）：
 * - `excludeSucceeded`：保守停止面（preBusy 不可达）下，已自然完成的 succeeded 后代不是
 *   「被本次终止停下的」——计入会把 UI 误标 cancelled；由终止方在无 busy 证据时排除。
 * - 同核多 cherry 行（映射异常）只保留首项：affected 是 UI id 面，两行同一核会话应一次收敛。
 */
function affectedFromOutcomes(
  pairs: Array<{ cherryId: string; kernelSessionId: string }>,
  report: SessionCascadeStopReport,
  targetSessionId: string,
  options?: { excludeSucceeded?: boolean }
): string[] {
  const outcomeByKernel = new Map(report.outcomes.map((outcome) => [outcome.kernelSessionId, outcome.state]))
  const knownKernel = new Set(pairs.map((pair) => pair.kernelSessionId))
  const kernelOnly = report.tree.filter((id) => !knownKernel.has(id))
  if (kernelOnly.length > 0) {
    logger.info('affected excludes kernel-only descendants', {
      targetSessionId,
      kernelOnly,
      registeredDescendants: pairs.map((pair) => pair.cherryId)
    })
  }
  const seenCherry = new Set<string>()
  const seenKernel = new Set<string>()
  const affected: string[] = []
  for (const pair of pairs) {
    const state = outcomeByKernel.get(pair.kernelSessionId)
    if (!state || !AFFECTED_OUTCOME_STATES.has(state)) {
      logger.info('affected excludes unconfirmed descendant', {
        targetSessionId,
        cherryId: pair.cherryId,
        kernelSessionId: pair.kernelSessionId,
        state: state ?? 'absent'
      })
      continue
    }
    if (options?.excludeSucceeded && state === 'succeeded') {
      logger.info('affected excludes already-succeeded descendant (no busy evidence for termination)', {
        targetSessionId,
        cherryId: pair.cherryId,
        kernelSessionId: pair.kernelSessionId
      })
      continue
    }
    if (seenCherry.has(pair.cherryId)) continue
    if (seenKernel.has(pair.kernelSessionId)) {
      logger.info('affected collapses duplicate kernel id (same kernel, multiple cherry rows)', {
        targetSessionId,
        cherryId: pair.cherryId,
        kernelSessionId: pair.kernelSessionId
      })
      continue
    }
    seenCherry.add(pair.cherryId)
    seenKernel.add(pair.kernelSessionId)
    affected.push(pair.cherryId)
  }
  return affected
}

/**
 * f39 W2：run incarnation 登记（W0 冻结回退格式 `run:<sessionId>:<startedAtMs>:<seq>`）。
 *
 * 说明（残余登记）：主进程当前没有独立 run-start 事件流，`startedAtMs` 取**受理观测时刻**；
 * 同一 session 的同一个未结束 incarnation 稳定复用，终止后标记 endedAt，下一次终止生成新 run。
 * 这是 WP8-C/WP8-R（run 契约/record store）落地前的 **acceptance-snapshot fallback**；
 * 真实 run 起点接入后由 WP8-C 替换，调用方登记 `R-RUN-UNMAPPED` 残余（不静默）。
 */
const runIncarnations = new Map<string, RunIncarnation>()
const runSeqBySession = new Map<string, number>()

function noteRunIncarnation(sessionId: string, atMs: number): RunIncarnation {
  const existing = runIncarnations.get(sessionId)
  if (existing && existing.endedAtMs === undefined) return existing
  const seq = (runSeqBySession.get(sessionId) ?? 0) + 1
  runSeqBySession.set(sessionId, seq)
  const incarnation: RunIncarnation = {
    sessionId,
    runId: `run:${sessionId}:${atMs}:${seq}`,
    startedAtMs: atMs,
    seq
  }
  runIncarnations.set(sessionId, incarnation)
  return incarnation
}

function endRunIncarnation(sessionId: string, atMs: number): void {
  const existing = runIncarnations.get(sessionId)
  if (existing && existing.endedAtMs === undefined) existing.endedAtMs = atMs
}

/**
 * f39 W8/T10：活动观测把**当前活动 run** 固定到 `runIncarnations`（与终止 record 同一源）。
 * renderer `data-run-id` 直接消费该值 ? 与主进程 runIncarnations 逐字一致（不是 renderer 合成值）。
 */
function observeActiveRunIncarnation(sessionId: string, atMs: number): string {
  return noteRunIncarnation(sessionId, atMs).runId
}

/**
 * 确认**非活动**（非 unknown）? 结束观测到的 incarnation；下一次活动 = 新 run。
 * 只在活动快照可判定时调用：`activityUnknown` 不得据此结束 run（fail-closed）。
 */
function settleInactiveRunIncarnation(sessionId: string, atMs: number): void {
  endRunIncarnation(sessionId, atMs)
}

/** 测试隔离：清空 run incarnation 登记（不进产品路径）。 */
export function __resetF39RunIncarnationsForTest(): void {
  runIncarnations.clear()
  runSeqBySession.clear()
}

export interface ComputeSubtreeActivityInput {
  sessionId: string
  kernelRootSessionId: string | null
  busyKernelIds: ReadonlySet<string> | null
  registeredDescendants: Array<{ cherryId: string; kernelSessionId: string }>
  kernelOnlyKernelIds?: string[]
  registryStates?: Record<string, string>
  spawnGraceUntil?: string
  nowMs?: number
  /**
   * f39 W8/T10：把活动 run 绑定到主进程 `runIncarnations`（runId 贯通到投影）。
   * 缺省 false 保持纯函数语义（历史单测/red-first 可复算）；生产 IPC 聚合传 true。
   */
  bindRunIds?: boolean
}

/**
 * registry 的**真实活动证据**态。`requested` 不在其中：主进程 coordinator 对无记录会话
 * 默认 `idle → requested`（`stateFromChildLifecycle`），它只代表「没有 running 证据」，
 * 不代表确有运行 run。核 idle 时若仍计活动会使 root 永久 `waiting_children`（F39-LIVE-2）。
 * `requested` 的保留条件 = 核 busy 不可判定，或 spawn 出生宽限内（fail-closed）。
 */
const REGISTRY_ACTIVE_STATES = new Set(['spawning', 'running', 'blocked', 'settling', 'opening', 'stopping'])

/**
 * f39 W2：subtree 活动纯函数（可注入快照；red-first 可复算）。
 * 非终态 = requested/spawning/running/blocked/settling；unknown/fail-closed 不判 completed。
 */
export function computeSubtreeActivity(input: ComputeSubtreeActivityInput): SubtreeActivity {
  const nowMs = input.nowMs ?? Date.now()
  const busy = input.busyKernelIds
  const activityUnknown = busy === null || input.kernelRootSessionId === null
  const graceMs = input.spawnGraceUntil ? Date.parse(input.spawnGraceUntil) : NaN
  const inGrace = Number.isFinite(graceMs) && nowMs < graceMs
  // `requested` = coordinator 无记录时的 idle 映射：只有核 busy 不可判定或出生宽限内才计活动。
  // F39-LIVE-2b：`running` 若核 busy 已知且不含该会话（核权威 idle、已过出生宽限）? 收敛；
  // 真实 running 由 `busyNow` 保留。其余瞬态（spawning/settling/opening/stopping）与 blocked
  // 保持保守 active（不得因核状态滞后误判静默）。
  const registryCountsAsActive = (state: string | undefined): boolean => {
    if (!state) return false
    if (state === 'running') return busy === null || inGrace
    if (REGISTRY_ACTIVE_STATES.has(state)) return true
    return state === 'requested' && (busy === null || inGrace)
  }
  const runningRuns: SubtreeActivityRunRef[] = []
  const seenSession = new Set<string>()
  const bindRunIds = input.bindRunIds === true
  const pushRun = (sessionId: string, kernelSessionId: string | undefined, state: string): void => {
    if (seenSession.has(sessionId)) return
    seenSession.add(sessionId)
    // f39 W8/T10：runId 来自主进程 runIncarnations（与终止 record 同一源）；不合成。
    const runId = bindRunIds ? observeActiveRunIncarnation(sessionId, nowMs) : undefined
    runningRuns.push({
      sessionId,
      ...(kernelSessionId ? { kernelSessionId } : {}),
      ...(runId ? { runId } : {}),
      state,
      idSpace: 'cherry'
    })
  }

  const registryStates = input.registryStates ?? {}
  if (busy && input.kernelRootSessionId && busy.has(input.kernelRootSessionId)) {
    pushRun(input.sessionId, input.kernelRootSessionId, 'running')
  }
  for (const pair of input.registeredDescendants) {
    const registryState = registryStates[pair.cherryId]
    const busyNow = busy !== null && busy.has(pair.kernelSessionId)
    if (busyNow || registryCountsAsActive(registryState)) {
      pushRun(pair.cherryId, pair.kernelSessionId, busyNow ? 'running' : (registryState ?? 'running'))
    }
  }
  // cherry registry 只补 target 自身（blocked/requested/settling 等）——不重复后代。
  const targetRegistryState = registryStates[input.sessionId]
  if (!seenSession.has(input.sessionId) && targetRegistryState && registryCountsAsActive(targetRegistryState)) {
    pushRun(input.sessionId, input.kernelRootSessionId ?? undefined, targetRegistryState)
  }

  // f39 W8/T10：确认非活动的已知会话 ? 结束其上一条 run incarnation。
  // `activityUnknown` 时不得据此结束（无法区分 idle / 观测失败）。
  if (bindRunIds && !activityUnknown) {
    const known = new Set<string>([input.sessionId])
    for (const pair of input.registeredDescendants) known.add(pair.cherryId)
    for (const id of known) {
      if (!seenSession.has(id)) settleInactiveRunIncarnation(id, nowMs)
    }
    if (!seenSession.has(input.sessionId)) markRootStopIdle(input.sessionId)
  }

  const kernelOnlyAudit = (input.kernelOnlyKernelIds ?? []).filter((id) => busy !== null && busy.has(id))
  const active = runningRuns.length > 0 || kernelOnlyAudit.length > 0 || activityUnknown || inGrace
  const source: SubtreeActivity['source'] = activityUnknown
    ? 'unknown'
    : input.registeredDescendants.length > 0
      ? 'mixed'
      : 'kernel_status_children'
  return {
    sessionId: input.sessionId,
    active,
    runningRuns,
    runningSessionIds: runningRuns.map((run) => run.sessionId),
    activityUnknown,
    source,
    observedAt: new Date(nowMs).toISOString(),
    ...(input.spawnGraceUntil ? { spawnGraceUntil: input.spawnGraceUntil } : {}),
    ...(input.kernelRootSessionId ? { kernelRootSessionId: input.kernelRootSessionId } : {}),
    ...(kernelOnlyAudit.length > 0 ? { kernelOnlyAudit } : {})
  }
}

export interface BuildTerminationAffectInput {
  targetSessionId: string
  targetKernelSessionId: string | null
  targetRunning: boolean
  transaction: { actor: TerminalActor; state: TerminalRecordState; cause: TerminalCause }
  abortK?: KTarget
  registeredDescendants: Array<{ cherryId: string; kernelSessionId: string }>
  outcomes: Array<{ kernelSessionId: string; state: string }>
  activity: SubtreeActivity
  nowMs: number
  root: boolean
}

export interface BuildTerminationAffectResult {
  affectedRuns: AffectedRun[]
  affected: string[]
  cascade: CascadeEntry[]
  kernelOnlySessionIds: string[]
  targetRunId: string | null
}

/**
 * f39 W2：由 K_target ∪ cherryLegConfirmed 计算 run 级受影响面（纯函数）。
 * - 非 root：affectedRuns = target run（若有）+ 后代运行 run；affected = session 投影。
 * - root：affectedRuns 只收后代 run（不含根）；affected = 投影 \ {target}。
 * - kernel-only（无 cherry 映射）进 kernelOnlySessionIds，不进 affectedRuns。
 */
export function buildTerminationAffect(input: BuildTerminationAffectInput): BuildTerminationAffectResult {
  const byKernel = new Map(input.registeredDescendants.map((pair) => [pair.kernelSessionId, pair.cherryId]))
  const kernelByCherry = new Map(input.registeredDescendants.map((pair) => [pair.cherryId, pair.kernelSessionId]))
  const runs = new Map<string, AffectedRun>()
  const kernelOnly = new Set<string>()

  const addRun = (sessionId: string, kernelSessionId?: string): void => {
    if (!sessionId) return
    void kernelSessionId
    const incarnation = noteRunIncarnation(sessionId, input.nowMs)
    const key = `${sessionId}\u0000${incarnation.runId}`
    if (runs.has(key)) return
    if (sessionId === input.targetSessionId) {
      runs.set(key, {
        sessionId,
        runId: incarnation.runId,
        turnId: null,
        state: input.transaction.state === 'failed' ? 'failed' : 'cancelled',
        cause:
          input.transaction.cause === 'human_terminated'
            ? 'human_terminated'
            : (input.transaction.cause as RunAffectCause)
      })
      return
    }
    runs.set(key, {
      sessionId,
      runId: incarnation.runId,
      turnId: null,
      state: 'cancelled',
      cause: 'cascade'
    })
  }

  // target run：非 root 且自身在运行 ? 首位；root 例外：只由 targetRunId 承载。
  let targetRunId: string | null = null
  if (input.targetRunning) {
    const incarnation = noteRunIncarnation(input.targetSessionId, input.nowMs)
    targetRunId = incarnation.runId
    if (!input.root) addRun(input.targetSessionId, input.targetKernelSessionId ?? undefined)
  }

  // K_target（目标 abort 响应）：映射到 cherry 后代；无映射 ? kernel-only。
  for (const kernelId of input.abortK?.affectedSessionIds ?? []) {
    if (input.targetKernelSessionId && kernelId === input.targetKernelSessionId) continue
    const cherryId = byKernel.get(kernelId)
    if (cherryId && cherryId !== input.targetSessionId) {
      addRun(cherryId, kernelId)
    } else if (!cherryId) {
      kernelOnly.add(kernelId)
    }
  }

  // cherryLegConfirmed：registry 腿实际确证停止的后代（排除 succeeded / target）。
  for (const outcome of input.outcomes) {
    if (!(outcome.state === 'cancelled' || outcome.state === 'failed')) continue
    const cherryId = byKernel.get(outcome.kernelSessionId)
    if (cherryId && cherryId !== input.targetSessionId) {
      addRun(cherryId, outcome.kernelSessionId)
    } else if (!cherryId) {
      kernelOnly.add(outcome.kernelSessionId)
    }
  }

  const affectedRuns = Array.from(runs.values())
  const affected: string[] = []
  const seen = new Set<string>()
  for (const run of affectedRuns) {
    if (input.root && run.sessionId === input.targetSessionId) continue
    if (seen.has(run.sessionId)) continue
    seen.add(run.sessionId)
    affected.push(run.sessionId)
  }
  const cascade: CascadeEntry[] = affectedRuns
    .filter((run) => !(run.sessionId === input.targetSessionId && !input.root))
    .map((run) => {
      const kernelSessionId = kernelByCherry.get(run.sessionId)
      return {
        sessionId: run.sessionId,
        runId: run.runId,
        turnId: run.turnId ?? null,
        ...(kernelSessionId ? { kernelSessionId } : {}),
        state: 'cancelled' as const,
        cause: 'cascade' as const
      }
    })

  // 终止事务结束这些 incarnation（下一次同 session 终止 = 新 run）。
  for (const run of affectedRuns) endRunIncarnation(run.sessionId, input.nowMs)
  if (targetRunId && input.root) endRunIncarnation(input.targetSessionId, input.nowMs)

  return {
    affectedRuns,
    affected,
    cascade,
    kernelOnlySessionIds: Array.from(kernelOnly),
    targetRunId
  }
}

/**
 * M13 CORE-C2：构造终止 record（evidence ≥2 且异源）。
 * f34 T3-4：`attribution` 由驱动源解析——human 保持既有
 * `human/cancelled/human_terminated`；guard 为 `guard/failed/arbitrated`。
 */
async function buildHumanTerminalRecord(args: {
  frameId: string
  idempotencyKey: string
  sessionId: string
  parentSessionId: string
  scope: ClusterTerminateScope
  affected: string[]
  requestedAt: string
  confirmedAt: string
  attribution: TerminalAttribution
  options?: ClusterTerminateOptions
  /** f39 2.0.0 run 级字段（subtree 聚合路径提供；node legacy 兼容路径缺省保持 15 字段）。 */
  runs?: {
    targetRunId: string | null
    targetTurnId: string | null
    targetTurnSource: TargetTurnSource
    affectedRuns: AffectedRun[]
    kernelOnlySessionIds: string[]
    cascade: CascadeEntry[]
  }
}): Promise<TerminalRecord> {
  let kernelSessionId = args.sessionId
  try {
    kernelSessionId = await resolveGovernanceChildId(args.sessionId)
  } catch {
    kernelSessionId = args.sessionId
  }
  return {
    frameId: args.frameId,
    idempotencyKey: args.idempotencyKey,
    targetSessionId: args.sessionId,
    parentSessionId: args.parentSessionId,
    scope: args.scope,
    affected: args.affected,
    actor: args.attribution.actor,
    state: args.attribution.state,
    cause: args.attribution.cause,
    requestedAt: args.requestedAt,
    confirmedAt: args.confirmedAt,
    evidence: [
      { kind: 'action_receipt', id: `act:${args.frameId}`, source: 'main', at: args.requestedAt },
      {
        kind: 'idle_confirm',
        id: `idle:${kernelSessionId}:${args.confirmedAt}`,
        source: 'kernel',
        at: args.confirmedAt
      }
    ],
    note: args.options?.note ?? null,
    tags: args.options?.tags ?? [],
    reasonCode: args.options?.reasonCode ?? null,
    ...(args.runs
      ? {
          targetRunId: args.runs.targetRunId,
          targetTurnId: args.runs.targetTurnId,
          targetTurnSource: args.runs.targetTurnSource,
          affectedRuns: args.runs.affectedRuns,
          kernelOnlySessionIds: args.runs.kernelOnlySessionIds,
          cascade: args.runs.cascade
        }
      : {})
  }
}

/**
 * f34 C-f34-3：构造**根**终止 record（`scope=root` / `parentSessionId=null` / `actor=guard`）。
 *
 * 与 `buildHumanTerminalRecord` 同构但不共享 parent 字段：根没有祖先，`null` 是一等语义，
 * 不填自身、不填空串（不伪造血统）。evidence 保持 ≥2 异源（main action_receipt + kernel idle_confirm）。
 */
async function buildRootTerminalRecord(args: {
  frameId: string
  idempotencyKey: string
  sessionId: string
  affected: string[]
  requestedAt: string
  confirmedAt: string
  attribution: TerminalAttribution
  options?: ClusterTerminateOptions
  runs?: {
    targetRunId: string | null
    targetTurnId: string | null
    targetTurnSource: TargetTurnSource
    affectedRuns: AffectedRun[]
    kernelOnlySessionIds: string[]
    cascade: CascadeEntry[]
  }
}): Promise<RootTerminalRecord> {
  let kernelSessionId = args.sessionId
  try {
    kernelSessionId = await resolveGovernanceChildId(args.sessionId)
  } catch {
    kernelSessionId = args.sessionId
  }
  const rootCause: RootTerminalCause =
    args.attribution.actor === 'guard'
      ? args.attribution.cause === 'timeout'
        ? 'timeout'
        : 'arbitrated'
      : 'human_terminated'
  return {
    frameId: args.frameId,
    idempotencyKey: args.idempotencyKey,
    targetSessionId: args.sessionId,
    parentSessionId: null,
    scope: 'root',
    affected: args.affected,
    actor: args.attribution.actor === 'guard' ? 'guard' : 'human',
    state: args.attribution.actor === 'guard' ? 'failed' : 'cancelled',
    cause: rootCause,
    requestedAt: args.requestedAt,
    confirmedAt: args.confirmedAt,
    evidence: [
      { kind: 'action_receipt', id: `act:${args.frameId}`, source: 'main', at: args.requestedAt },
      {
        kind: 'idle_confirm',
        id: `idle:${kernelSessionId}:${args.confirmedAt}`,
        source: 'kernel',
        at: args.confirmedAt
      }
    ],
    note: args.options?.note ?? null,
    tags: [...new Set(['root', ...(args.options?.tags ?? [])])],
    reasonCode: args.options?.reasonCode ?? null,
    ...(args.runs
      ? {
          targetRunId: args.runs.targetRunId,
          targetTurnId: args.runs.targetTurnId,
          targetTurnSource: args.runs.targetTurnSource,
          affectedRuns: args.runs.affectedRuns,
          kernelOnlySessionIds: args.runs.kernelOnlySessionIds,
          cascade: args.runs.cascade
        }
      : {})
  }
}

/** M13 G-D4：reasonCode 值域（4 字面量 + null）。 */
const CLUSTER_TERMINATE_REASON_CODES: ReadonlySet<TerminalReasonCode> = new Set([
  'direction_drift',
  'insufficient_evidence',
  'human_withdrawal',
  'human_note'
])
/** M13 §2.2.1：note 长度上限 120。 */
const CLUSTER_TERMINATE_NOTE_MAX = 120

/**
 * R2-1 续接：terminate options fail-loud 防守（入口、幂等查询之前）。
 *
 * 策略 = **拒绝而非规范化**：tags 的非法项 / 重复项一律抛错，不做静默去重或裁空，
 * 避免产出与 `public/schema/subagent/subagent_cluster_actions.schema.json` 不符的 record。
 * `note/tags/reasonCode/idempotencyKey` 的缺省（undefined/null）保持合法——record 仍按
 * `note ?? null` / `tags ?? []` / `reasonCode ?? null` 以 15 字段键齐备形态输出。
 */
function assertClusterTerminateOptions(options?: ClusterTerminateOptions): void {
  if (!options) return
  const { note, tags, reasonCode, idempotencyKey, driver } = options

  // f34 T3-4：驱动源闭集（fail-loud，不做静默兜底——未知驱动不得被当作 human 落账）。
  if (driver !== undefined && !CLUSTER_TERMINATE_DRIVERS.has(driver)) {
    throw new Error(`terminateClusterNode: 非法 driver=${String(driver)}（值域 human | guard）`)
  }

  if (note !== undefined && note !== null) {
    if (typeof note !== 'string' || note.length > CLUSTER_TERMINATE_NOTE_MAX) {
      throw new Error(
        `terminateClusterNode: 非法 note（须为 string 且长度 <= ${CLUSTER_TERMINATE_NOTE_MAX}，当前 ${typeof note}）`
      )
    }
  }

  if (tags !== undefined && tags !== null) {
    if (!Array.isArray(tags)) {
      throw new Error('terminateClusterNode: 非法 tags（须为 string[]）')
    }
    const seen = new Set<string>()
    for (const tag of tags) {
      if (typeof tag !== 'string' || tag.trim() === '') {
        throw new Error('terminateClusterNode: 非法 tags（每项须为非空 string）')
      }
      if (seen.has(tag)) {
        throw new Error(`terminateClusterNode: 非法 tags（重复项 ${tag}；不做静默去重）`)
      }
      seen.add(tag)
    }
  }

  if (reasonCode !== undefined && reasonCode !== null) {
    if (typeof reasonCode !== 'string' || !CLUSTER_TERMINATE_REASON_CODES.has(reasonCode as TerminalReasonCode)) {
      throw new Error(`terminateClusterNode: 非法 reasonCode=${String(reasonCode)}（值域 4 字面量 + null）`)
    }
  }

  if (idempotencyKey !== undefined && idempotencyKey !== null) {
    if (typeof idempotencyKey !== 'string' || idempotencyKey.trim() === '') {
      throw new Error('terminateClusterNode: 非法 idempotencyKey（须为非空 string）')
    }
  }
}

/**
 * 集群树终止（C3 `terminateNode(id, scope)` 的主进程对端）。
 *
 * - node 域：单节点停止（既有停止链 `stopGovernanceChild`，越权 fail-loud 抛出、
 *   未知 id fail-close 返回 unknown）；
 * - subtree 域：先停自身（含 §5.5 gate——越权时在级联前即拒），再复用 F20 E1
 *   `stopSessionCascade` 停止全部后代（级联 best-effort：节点自身结果为主，级联异常
 *   观测留痕不推翻）。
 *
 * R2-1（M13）：单次 terminate = 单条 `TerminalRecord`。人类终止结果映射为
 * `state='cancelled'` + `cause='human_terminated'`；`succeeded` / `unknown` 不生成 record。
 * 同 `idempotencyKey` 重放返回同一 result（停止链只跑一次）。
 */
export async function terminateClusterNode(
  sessionId: string,
  scope: ClusterTerminateScope,
  actorSessionId?: string,
  options?: ClusterTerminateOptions
): Promise<ClusterTerminateResult> {
  if (!sessionId) throw new Error('terminateClusterNode: sessionId 不能为空')
  if (scope !== 'node' && scope !== 'subtree') {
    throw new Error(`terminateClusterNode: 非法 scope=${String(scope)}（node | subtree）`)
  }
  // R2-1 续接：options 防守必须先于幂等查询与任何停止动作（fail-loud）。
  assertClusterTerminateOptions(options)
  // f34 T3-4：归因只解析一次，record / terminalContext / 返回态共用，避免三处漂移。
  const attribution = resolveTerminalAttribution(options?.driver)

  const requestedAt = new Date().toISOString()
  const frameId = `trm_${randomUUID()}`
  const idempotencyKey = options?.idempotencyKey?.trim() || `term:${sessionId}:${randomUUID()}`
  const cached = clusterTerminateResults.get(idempotencyKey)
  if (cached) return cached

  const run = (async (): Promise<ClusterTerminateResult> => {
    // f39 W2：subtree = activity-scoped；node 保留 legacy 兼容（产品 UI 不再发送 node；
    // coerce→subtree 归 W3 UI 迁移窗口，本叶不擅自改写 node 执行分支）。
    const subtree = scope === 'subtree'
    const effectiveScope: ClusterTerminateScope = scope
    // P1-4：受影响面必须在停止前快照（终态后森林可能被改写）。
    const descendantPairs = subtree ? await resolveRegisteredDescendantPairs(sessionId) : []
    // R8-E2b：停止前冻结 target 核 id——终态后映射可能被改写/瞬时不可解析。
    let targetKernelSessionId: string | null = sessionId.startsWith('ses_') ? sessionId : null
    if (subtree && targetKernelSessionId === null) {
      try {
        const mapping = await sessionService.getKernelSessionMapping(sessionId)
        const mapped = mapping?.agentSessionId
        targetKernelSessionId = typeof mapped === 'string' && mapped.trim() !== '' ? mapped : null
      } catch (error) {
        targetKernelSessionId = null
        logger.warn('f27 R8-E2b: pre-stop target kernel mapping unavailable (kernel leg degrades)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    // R8-E2：停止前冻结核 busy 真值（activity-scoped 的受理快照来源）。
    let preBusyKernelIds: Set<string> | null = null
    if (subtree) {
      try {
        preBusyKernelIds = new Set(await getKernelBusySessionIdsCoalesced())
      } catch (error) {
        preBusyKernelIds = null
        logger.warn('f27 R8-E2: pre-stop kernel busy snapshot unavailable (cascade keeps fail-closed)', {
          sessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    const parentSessionId = sessionRelay.parentOf(sessionId)
    // f34 C-f34-3：**guard 发起的真实树根终止**才允许专用门。
    const isGuardRootArbitration =
      options?.driver === 'guard' &&
      parentSessionId === null &&
      typeof actorSessionId === 'string' &&
      actorSessionId === sessionId &&
      sessionRelay.hasNode(sessionId)
    const terminalContext: TerminalStopContext = {
      frameId,
      actor: attribution.actor,
      state: attribution.state,
      cause: attribution.cause,
      ...(options?.note ? { note: options.note } : {}),
      ...(options?.tags ? { tags: options.tags } : {}),
      ...(options?.reasonCode ? { reasonCode: options.reasonCode } : {})
    }

    // f39 W2：activity-scoped 受理快照（先于 abort；仅 subtree）。
    let activity: SubtreeActivity | null = null
    let kernelOnlyKernelIds: string[] = []
    if (subtree) {
      const registryStates: Record<string, string> = {}
      const readState = (cherryId: string, kernelId: string): void => {
        try {
          registryStates[cherryId] = childSessionCoordinator.getState(kernelId)
        } catch {
          /* registry 读取失败：按未知/保守处理，不伪造终态 */
        }
      }
      if (targetKernelSessionId) readState(sessionId, targetKernelSessionId)
      for (const pair of descendantPairs) readState(pair.cherryId, pair.kernelSessionId)
      if (targetKernelSessionId && preBusyKernelIds !== null) {
        try {
          const tree = await kernelTreeDescendants(targetKernelSessionId)
          const registeredKernel = new Set(descendantPairs.map((pair) => pair.kernelSessionId))
          kernelOnlyKernelIds = tree.filter((id) => !registeredKernel.has(id))
        } catch {
          kernelOnlyKernelIds = []
        }
      }
      activity = computeSubtreeActivity({
        sessionId,
        kernelRootSessionId: targetKernelSessionId,
        busyKernelIds: preBusyKernelIds,
        registeredDescendants: descendantPairs,
        kernelOnlyKernelIds,
        registryStates
      })
      // v12：只有整棵子树全静默（active=false 且 unknown=false）才 no-op already_terminal。
      if (!activity.active && !activity.activityUnknown) {
        logger.info('f39 W2 terminate no-op: runningRuns(subtree)=? (R-ALL-SILENT-NOOP)', {
          sessionId,
          scope: effectiveScope
        })
        return { ok: true, state: 'already_terminal', scope: effectiveScope }
      }
    }

    // 节点自身：既有停止链（终态确证 + 终态帧 C2-1 唯一出口 + 终态不可逆）。
    const final = await stopGovernanceChild(
      sessionId,
      actorSessionId,
      terminalContext,
      isGuardRootArbitration ? { allowGuardRootSelf: true, driver: options?.driver } : undefined
    )
    const abortK = final.abortK
    let affected: string[] = []
    let outcomes: SessionCascadeStopReport['outcomes'] = []
    let affect: BuildTerminationAffectResult | null = null
    if (subtree) {
      try {
        const report = await stopSessionCascade(sessionId, terminalContext, {
          frozenDescendants: descendantPairs,
          preBusyKernelIds,
          actorSessionId,
          targetKernelSessionId,
          kernelConfirmedCancelled: new Set(abortK?.affectedSessionIds ?? [])
        })
        outcomes = report.outcomes
        affected = affectedFromOutcomes(descendantPairs, report, sessionId, {
          excludeSucceeded: preBusyKernelIds === null
        })
        logger.info('f27 WP-D subtree cascade completed', {
          sessionId,
          actorSessionId,
          targetKernelSessionId,
          frozenDescendants: descendantPairs.map((pair) => pair.cherryId),
          preBusyCount: preBusyKernelIds === null ? null : preBusyKernelIds.size,
          children: report.children,
          outcomes: report.outcomes,
          affected,
          kTargetCount: abortK?.affectedSessionIds.length ?? 0
        })
      } catch (error) {
        logger.warn('f27 WP-D subtree cascade failed (node stop unaffected)', {
          sessionId,
          actorSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      if (activity) {
        const targetBusy =
          activity.runningSessionIds.includes(sessionId) ||
          (targetKernelSessionId !== null &&
            (abortK?.affectedSessionIds.includes(targetKernelSessionId) ?? false)) ||
          (preBusyKernelIds !== null &&
            targetKernelSessionId !== null &&
            preBusyKernelIds.has(targetKernelSessionId))
        affect = buildTerminationAffect({
          targetSessionId: sessionId,
          targetKernelSessionId,
          targetRunning: targetBusy,
          transaction: { actor: attribution.actor, state: attribution.state, cause: attribution.cause },
          abortK,
          registeredDescendants: descendantPairs,
          outcomes,
          activity,
          nowMs: Date.now(),
          root: parentSessionId === null
        })
        const hasConfirmed =
          affect.affectedRuns.length > 0 || affect.kernelOnlySessionIds.length > 0
        // P2-10：active 仅因 activityUnknown / 宽限且 K?、无确证 ? 无 record（不伪造 already_terminal）。
        if (!hasConfirmed && activity.activityUnknown) {
          logger.warn('f39 W2 activity unknown and no cancel confirmed — no record (R-ACTIVITY-UNKNOWN-NO-K)', {
            sessionId
          })
          return { ok: false, state: 'unknown', reason: 'activity_unknown_no_cancel', scope: effectiveScope }
        }
      }
    }

    // ---- node legacy（兼容面；逐字保持旧门与 15 字段 record）----
    if (!subtree) {
      if (final.state === 'succeeded') {
        return { ok: true, state: 'succeeded', scope: effectiveScope }
      }
      if (final.state !== 'failed' && final.state !== 'cancelled') {
        return { ok: false, state: final.state, scope: effectiveScope }
      }
      const confirmedAt = terminalContext.confirmedAt ?? new Date().toISOString()
      if (!parentSessionId) {
        return { ok: true, state: terminalContext.state, scope: effectiveScope }
      }
      const record = await buildHumanTerminalRecord({
        frameId,
        idempotencyKey,
        sessionId,
        parentSessionId,
        scope: effectiveScope,
        affected: [],
        requestedAt,
        confirmedAt,
        attribution,
        options
      })
      emitTerminalRecord(record)
      return { ok: true, state: terminalContext.state, scope: effectiveScope, record }
    }

    // ---- subtree（f39 2.0.0 聚合 record）----
    if (!affect || (affect.affectedRuns.length === 0 && affect.kernelOnlySessionIds.length === 0)) {
      // 没有实际受影响 run（例如 abort 未确证 / 只 succeeded）? 不伪造 record。
      const state =
        final.state === 'succeeded'
          ? 'succeeded'
          : final.state === 'failed' || final.state === 'cancelled'
            ? terminalContext.state
            : final.state
      return { ok: final.state === 'succeeded' || final.state === 'cancelled' || final.state === 'failed', state, scope: effectiveScope }
    }
    const confirmedAt = terminalContext.confirmedAt ?? new Date().toISOString()
    const runs = {
      targetRunId: affect.targetRunId,
      targetTurnId: null,
      targetTurnSource: 'unassigned' as TargetTurnSource,
      affectedRuns: affect.affectedRuns,
      kernelOnlySessionIds: affect.kernelOnlySessionIds,
      cascade: affect.cascade
    }
    // root 例外：受影响 run 只收后代；根 run 由 targetRunId 承载。
    if (parentSessionId === null) {
      const rootRecord = await buildRootTerminalRecord({
        frameId,
        idempotencyKey,
        sessionId,
        affected: affect.affected,
        requestedAt,
        confirmedAt,
        attribution,
        options,
        runs
      })
      emitTerminalRecord(rootRecord)
      return { ok: true, state: terminalContext.state, scope: effectiveScope, record: rootRecord }
    }
    const record = await buildHumanTerminalRecord({
      frameId,
      idempotencyKey,
      sessionId,
      parentSessionId,
      scope: effectiveScope,
      affected: affect.affected,
      requestedAt,
      confirmedAt,
      attribution,
      options,
      runs
    })
    emitTerminalRecord(record)
    return { ok: true, state: terminalContext.state, scope: effectiveScope, record }
  })()

  rememberClusterTerminate(idempotencyKey, run)
  try {
    return await run
  } catch (error) {
    clusterTerminateResults.delete(idempotencyKey)
    throw error
  }
}

// ---- f39 W2：人类全局停止的根记录（spec §5.2.1）------------------------------------
// 只承载**根会话**（parentSessionId=null）；非根仍走普通 cascade（无 root record）。
// 记录先于/并行于取消 UI，不阻塞 background；renderer 的父节点投影由 C2/T13 另行消费。
const rootTerminalRecords = new Map<string, RootTerminalRecord>()
/** f39 W7-3：全局停止在途去重（IPC abort 与 channel abort 可能同时到达）。 */
const globalStopInflight = new Map<string, Promise<RootTerminalRecord | null>>()
/** f39 事后幂等：同一逻辑 run 的重复停止共享稳定键 ? 返回已产 record，不新建。 */
const rootTerminalRecordByStopKey = new Map<string, RootTerminalRecord>()

interface RootStopEpochState {
  epoch: number
  hasRecord: boolean
  idleConfirmed: boolean
}
const rootStopEpochBySession = new Map<string, RootStopEpochState>()

function getOrCreateRootStopEpochState(sessionId: string): RootStopEpochState {
  let state = rootStopEpochBySession.get(sessionId)
  if (!state) {
    state = { epoch: 0, hasRecord: false, idleConfirmed: false }
    rootStopEpochBySession.set(sessionId, state)
  }
  return state
}

/**
 * f39 稳定幂等键（run identity 自描述优先，run identity 不可判定时 fail-soft epoch）：
 * `global-stop:{sid}:{runId}` → `global-stop:{sid}:seq:{runStartSeq}` → `global-stop:{sid}:epoch:{stopEpoch ?? 0}`。
 */
export function buildGlobalStopIdempotencyKey(input: {
  sessionId: string
  runId?: string | null
  runStartSeq?: number | null
  stopEpoch?: number | null
}): string {
  const sid = input.sessionId
  if (typeof input.runId === 'string' && input.runId !== '') {
    return `global-stop:${sid}:${input.runId}`
  }
  if (typeof input.runStartSeq === 'number' && Number.isFinite(input.runStartSeq)) {
    return `global-stop:${sid}:seq:${input.runStartSeq}`
  }
  const epoch =
    typeof input.stopEpoch === 'number' && Number.isFinite(input.stopEpoch) ? input.stopEpoch : 0
  return `global-stop:${sid}:epoch:${epoch}`
}

/**
 * epoch 兜底：仅在「上一条 root record 已产 且 观察到先 idle 再 busy」时 +1。
 * 这是 run identity 不可得（activityUnknown / 无 RunRef.runId）时的最后保险；
 * runId 可得时由 `buildGlobalStopIdempotencyKey` 优先使用自描述 runId（不进入本兜底）。
 */
function currentRootStopEpoch(sessionId: string): number {
  const state = getOrCreateRootStopEpochState(sessionId)
  if (state.hasRecord && state.idleConfirmed) {
    state.epoch += 1
    state.hasRecord = false
    state.idleConfirmed = false
  }
  return state.epoch
}

/** 确认 idle（无 record 可回落）? 若上一条 root record 已产，标记「先 idle」，待下次 busy 推进 epoch。 */
function markRootStopIdle(sessionId: string): void {
  const state = rootStopEpochBySession.get(sessionId)
  if (state && state.hasRecord) state.idleConfirmed = true
}

/** 产出一条 root record ? 记账，供下一次 idle→busy 判定新 run。 */
function noteRootStopRecordProduced(sessionId: string): void {
  const state = getOrCreateRootStopEpochState(sessionId)
  state.hasRecord = true
  state.idleConfirmed = false
}

/** 测试隔离：清空事后幂等/epoch 记账（不进产品路径）。 */
export function __resetGlobalStopIdempotencyForTest(): void {
  rootTerminalRecordByStopKey.clear()
  rootStopEpochBySession.clear()
}

/** 测试/诊断查询：按 frameId 取全局停止根记录。 */
export function getRootTerminalRecord(frameId: string): RootTerminalRecord | undefined {
  return rootTerminalRecords.get(frameId)
}

/** 测试/诊断查询：按稳定幂等键取全局停止根记录。 */
export function getRootTerminalRecordByStopKey(stopKey: string): RootTerminalRecord | undefined {
  return rootTerminalRecordByStopKey.get(stopKey)
}

// ---- f39 W8-R / W7-3：run 级 append-only record store（spec §5.2 P1-3）----------------
// 主键 (sessionId,runId)，索引 frameId/idempotencyKey；旧 run record 不被新 run 覆盖；
// retention = 256（仅淘汰最旧，留痕 R-RETENTION-1）。跨重启持久化 = 另轴 R-RETENTION-1。
export type TerminalRecordLike = TerminalRecord | RootTerminalRecord

const TERMINAL_RECORD_HISTORY_LIMIT = 256
interface TerminalRecordStoreEntry {
  sessionId: string
  runId: string
  record: TerminalRecordLike
}

const terminalRecordEntries = new Map<string, TerminalRecordStoreEntry>()
const terminalRecordByFrame = new Map<string, TerminalRecordLike>()
const terminalRecordByIdempotency = new Map<string, TerminalRecordLike>()
const terminalRecordOrder: string[] = []
const terminalRecordListeners = new Set<(record: TerminalRecordLike) => void>()

const terminalRecordKey = (sessionId: string, runId: string): string => `${sessionId}\u0000${runId}`

function pruneTerminalRecords(): void {
  while (terminalRecordEntries.size > TERMINAL_RECORD_HISTORY_LIMIT && terminalRecordOrder.length > 0) {
    const frameId = terminalRecordOrder.shift()
    if (!frameId) break
    const record = terminalRecordByFrame.get(frameId)
    if (!record) continue
    terminalRecordByFrame.delete(frameId)
    terminalRecordByIdempotency.delete(record.idempotencyKey)
    for (const [key, entry] of terminalRecordEntries) {
      if (entry.record.frameId === frameId) terminalRecordEntries.delete(key)
    }
    logger.warn('f39 W8 record store retention evicted oldest record (R-RETENTION-1)', { frameId })
  }
}

function rememberTerminalRecord(record: TerminalRecordLike): TerminalRecordLike {
  const existing = terminalRecordByFrame.get(record.frameId)
  if (existing) return existing
  const existingByIdempotency = terminalRecordByIdempotency.get(record.idempotencyKey)
  if (existingByIdempotency) return existingByIdempotency

  const keys: Array<{ sessionId: string; runId: string }> = []
  if (typeof record.targetRunId === 'string' && record.targetRunId.trim() !== '') {
    keys.push({ sessionId: record.targetSessionId, runId: record.targetRunId })
  }
  for (const run of record.affectedRuns ?? []) {
    if (run && typeof run.sessionId === 'string' && run.sessionId !== '' && typeof run.runId === 'string' && run.runId !== '') {
      keys.push({ sessionId: run.sessionId, runId: run.runId })
    }
  }
  // `list(targetSessionId)` 必须能查到以该会话为 target 的 record（root 例外 / target idle
  // 时 targetRunId 可缺省——不得因此让该 record 对 target 不可见）。
  if (!keys.some((key) => key.sessionId === record.targetSessionId)) {
    keys.push({ sessionId: record.targetSessionId, runId: `target:${record.frameId}` })
  }
  // legacy node record（无 run 字段）：保留可查但不伪造 runId（内部键仅在 store 内使用）。

  for (const key of keys) {
    const mapKey = terminalRecordKey(key.sessionId, key.runId)
    if (terminalRecordEntries.has(mapKey)) {
      logger.warn('f39 W8 record store kept existing run record (no overwrite)', {
        sessionId: key.sessionId,
        runId: key.runId,
        frameId: record.frameId
      })
      continue
    }
    terminalRecordEntries.set(mapKey, { ...key, record })
  }
  terminalRecordByFrame.set(record.frameId, record)
  terminalRecordByIdempotency.set(record.idempotencyKey, record)
  terminalRecordOrder.push(record.frameId)
  pruneTerminalRecords()
  return record
}

/** run 级查询（preload/IPC 唯一消费面；不替代 renderer localStorage terminalFacts）。 */
export const terminalRecordStore = {
  get(input: { sessionId: string; runId: string }): TerminalRecordLike | null {
    if (!input || typeof input.sessionId !== 'string' || typeof input.runId !== 'string') return null
    if (input.sessionId === '' || input.runId === '') return null
    return terminalRecordEntries.get(terminalRecordKey(input.sessionId, input.runId))?.record ?? null
  },
  list(sessionId: string): TerminalRecordLike[] {
    if (typeof sessionId !== 'string' || sessionId === '') return []
    const seen = new Set<string>()
    const out: TerminalRecordLike[] = []
    for (const entry of terminalRecordEntries.values()) {
      if (entry.sessionId !== sessionId) continue
      if (seen.has(entry.record.frameId)) continue
      seen.add(entry.record.frameId)
      out.push(entry.record)
    }
    return out
  },
  getByFrameId(frameId: string): TerminalRecordLike | null {
    if (typeof frameId !== 'string' || frameId === '') return null
    return terminalRecordByFrame.get(frameId) ?? null
  }
}

/** f39 W7-3：record 产生推送给 renderer（main→renderer 投递通道的唯一入口）。 */
export function onTerminalRecordProduced(listener: (record: TerminalRecordLike) => void): () => void {
  terminalRecordListeners.add(listener)
  return () => terminalRecordListeners.delete(listener)
}

function emitTerminalRecord(record: TerminalRecordLike): void {
  try {
    rememberTerminalRecord(record)
    for (const listener of terminalRecordListeners) {
      try {
        listener(record)
      } catch (error) {
        logger.warn('f39 W8 terminal record listener failed (isolated)', {
          frameId: record.frameId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
  } catch (error) {
    logger.warn('f39 W8 terminal record emit failed (cancel UI unaffected)', {
      frameId: record.frameId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

export interface FinalizeHumanGlobalStopInput {
  sessionId: string
  kernelSessionId: string | null
  abortK?: KTarget
  /**
   * f39 W7-3：abort **之前**采集的 busy 快照。缺省时本函数自行采集（可能晚于 abort，
   * 导致已随核级联停止的后代漏计）。IPC abort 路径必须传入。
   */
  preBusyKernelIds?: Set<string> | null
  requestedAt: string
  frameId: string
  idempotencyKey: string
  note?: string | null
}

/**
 * 人类全局停止（输入栏取消）的级联 + 根记录构建：
 * - 先做 activity-scoped 快照（仅整棵子树全静默才 no-op，不产 record）；
 * - 复用 F20 E1 `stopSessionCascade`（后代 `cancelled/cascade`；不阻塞 cancel UI）；
 * - root 例外：affectedRuns 只收后代 run，根 run 由 targetRunId 承载。
 * 返回 null = 非根 / 全静默 / 无确证（不伪造 record）。
 *
 * f39 W7-3：同 sessionId 在途调用合并——IPC abort 与 channel abort 可能同时到达，
 * 不得为一次人类停止产出两条 root record（T6 一条聚合 record）。
 */
export async function finalizeHumanGlobalStop(
  input: FinalizeHumanGlobalStopInput
): Promise<RootTerminalRecord | null> {
  const inflight = globalStopInflight.get(input.sessionId)
  if (inflight) return inflight
  const run = finalizeHumanGlobalStopInner(input)
  globalStopInflight.set(input.sessionId, run)
  try {
    return await run
  } finally {
    if (globalStopInflight.get(input.sessionId) === run) globalStopInflight.delete(input.sessionId)
  }
}

// ---- f39 §7.3-bis：send 窗口 pending-stop 有界重试（root 专属）--------------------------
// 背景（通道 B MDLT）：send 后立刻点停时根尚未 busy ? finalize 走 R-ALL-SILENT-NOOP 返回 null；
// IPC fire-and-forget 且 Fork5a 无本地 abort ? stop intent 丢失。此处以有界重试保留 intent：
// 根一旦 busy 即由正常 finalize 完成 interrupt+cascade+恰一条 record（稳定键事后幂等）。
export const PENDING_STOP_RETRY_MS = 500
export const PENDING_STOP_TIMEOUT_MS = 30_000

interface PendingGlobalStop {
  frameId: string
  idempotencyKey: string
  requestedAt: string
  deadline: number
  timer: ReturnType<typeof setTimeout> | null
  wake: (() => void) | null
  settled: boolean
  result: RootTerminalRecord | null
  resolve: (record: RootTerminalRecord | null) => void
  done: Promise<RootTerminalRecord | null>
}

/** 每 session 至多一条 pending-stop（单飞）；重复点击复用同一条。 */
const pendingGlobalStops = new Map<string, PendingGlobalStop>()

function settlePendingGlobalStop(
  sessionId: string,
  pending: PendingGlobalStop,
  record: RootTerminalRecord | null
): void {
  if (pending.settled) return
  pending.settled = true
  pending.result = record
  if (pending.timer) {
    clearTimeout(pending.timer)
    pending.timer = null
  }
  const wake = pending.wake
  pending.wake = null
  if (pendingGlobalStops.get(sessionId) === pending) pendingGlobalStops.delete(sessionId)
  pending.resolve(record)
  if (wake) wake()
}

async function drivePendingGlobalStop(
  sessionId: string,
  pending: PendingGlobalStop,
  firstPreBusy: Set<string> | null
): Promise<RootTerminalRecord | null> {
  let preBusy: Set<string> | null = firstPreBusy
  while (!pending.settled) {
    if (pendingGlobalStops.get(sessionId) !== pending) return pending.result
    if (Date.now() > pending.deadline) {
      settlePendingGlobalStop(sessionId, pending, null)
      logger.warn('pending global stop timed out without run', { sessionId })
      return null
    }
    let record: RootTerminalRecord | null = null
    try {
      record = await finalizeHumanGlobalStop({
        sessionId,
        kernelSessionId: null,
        preBusyKernelIds: preBusy,
        requestedAt: pending.requestedAt,
        frameId: pending.frameId,
        idempotencyKey: pending.idempotencyKey
      })
    } catch (error) {
      record = null
      logger.warn('pending global stop attempt failed (will retry)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    preBusy = null
    if (pending.settled || pendingGlobalStops.get(sessionId) !== pending) return pending.result ?? record
    if (record) {
      settlePendingGlobalStop(sessionId, pending, record)
      return record
    }
    await new Promise<void>((resolve) => {
      pending.wake = resolve
      pending.timer = setTimeout(() => {
        pending.timer = null
        pending.wake = null
        resolve()
      }, PENDING_STOP_RETRY_MS)
    })
  }
  return pending.result
}

/**
 * 人类全局停止入口（IPC abort 使用）：root 走 pending-stop 有界重试；非根保持原单次 finalize。
 * 同一 sessionId 并发/重复点击复用同一条 pending（单飞），不启新重试循环。
 */
export async function requestHumanGlobalStopWithRetry(
  input: FinalizeHumanGlobalStopInput
): Promise<RootTerminalRecord | null> {
  if (sessionRelay.parentOf(input.sessionId) !== null) {
    return finalizeHumanGlobalStop(input)
  }
  const existing = pendingGlobalStops.get(input.sessionId)
  if (existing) return existing.done
  let resolveFn: (record: RootTerminalRecord | null) => void = () => {}
  const done = new Promise<RootTerminalRecord | null>((resolve) => {
    resolveFn = resolve
  })
  const pending: PendingGlobalStop = {
    frameId: input.frameId,
    idempotencyKey: input.idempotencyKey,
    requestedAt: input.requestedAt,
    deadline: Date.now() + PENDING_STOP_TIMEOUT_MS,
    timer: null,
    wake: null,
    settled: false,
    result: null,
    resolve: resolveFn,
    done
  }
  pendingGlobalStops.set(input.sessionId, pending)
  const firstPreBusy = input.preBusyKernelIds instanceof Set ? input.preBusyKernelIds : null
  return drivePendingGlobalStop(input.sessionId, pending, firstPreBusy)
}

/** 测试隔离：清空 pending-stop 与其定时器（不进产品路径）。 */
export function __resetPendingGlobalStopsForTest(): void {
  for (const [sessionId, pending] of Array.from(pendingGlobalStops.entries())) {
    settlePendingGlobalStop(sessionId, pending, null)
  }
  pendingGlobalStops.clear()
}

/** 测试/诊断：是否仍有该 session 的 pending-stop。 */
export function __hasPendingGlobalStopForTest(sessionId: string): boolean {
  return pendingGlobalStops.has(sessionId)
}

async function finalizeHumanGlobalStopInner(
  input: FinalizeHumanGlobalStopInput
): Promise<RootTerminalRecord | null> {
  try {
    const descendantPairs = await resolveRegisteredDescendantPairs(input.sessionId)
    // f39 W7-3：IPC abort 只带 cherry id；解析 target kernel id（activity-scoped 目标 run
    // 与 targetKernelSessionId 都依赖它；否则 root 目标会被误判 idle，targetRunId 丢失）。
    let kernelSessionId = input.kernelSessionId
    if (!kernelSessionId) {
      try {
        const mapping = await sessionService.getKernelSessionMapping(input.sessionId)
        kernelSessionId = mapping?.agentSessionId ?? null
      } catch {
        kernelSessionId = null
      }
    }
    let preBusy: Set<string> | null =
      input.preBusyKernelIds instanceof Set ? input.preBusyKernelIds : null
    if (preBusy === null) {
      try {
        preBusy = new Set(await getKernelBusySessionIdsCoalesced())
      } catch {
        preBusy = null
      }
    }
    const registryStates: Record<string, string> = {}
    const readState = (cherryId: string, kernelId: string): void => {
      try {
        registryStates[cherryId] = childSessionCoordinator.getState(kernelId)
      } catch {
        /* conservative: unknown */
      }
    }
    if (kernelSessionId) readState(input.sessionId, kernelSessionId)
    for (const pair of descendantPairs) readState(pair.cherryId, pair.kernelSessionId)
    let kernelOnlyIds: string[] = []
    if (kernelSessionId && preBusy !== null) {
      try {
        const tree = await kernelTreeDescendants(kernelSessionId)
        const registeredKernel = new Set(descendantPairs.map((pair) => pair.kernelSessionId))
        kernelOnlyIds = tree.filter((id) => !registeredKernel.has(id))
      } catch {
        kernelOnlyIds = []
      }
    }
    let activity = computeSubtreeActivity({
      sessionId: input.sessionId,
      kernelRootSessionId: kernelSessionId,
      busyKernelIds: preBusy,
      registeredDescendants: descendantPairs,
      kernelOnlyKernelIds: kernelOnlyIds,
      registryStates,
      bindRunIds: true
    })
    if (!activity.active && !activity.activityUnknown) {
      // R17-FIX R-ROOT-NOOP（2026-11-20）：abort 前 busy 快照可能过旧（coalesced TTL /
      // 停止路径竞态）——真实 root-stop 会被误判「全静默」而不产 root record。
      // 在宣告 no-op 前用一次**新鲜** busy 读确认；仅当 root 确实不 busy 才保持 R-ALL-SILENT-NOOP
      // （不伪造 record，不误伤正常 stop）。
      let confirmedBusy: Set<string> | null = null
      try {
        confirmedBusy = new Set(await getKernelBusySessionIdsCoalesced({ fresh: true }))
      } catch {
        confirmedBusy = null
      }
      const candidateBusyIds = new Set<string>()
      if (kernelSessionId !== null) candidateBusyIds.add(kernelSessionId)
      for (const pair of descendantPairs) candidateBusyIds.add(pair.kernelSessionId)
      for (const id of kernelOnlyIds) candidateBusyIds.add(id)
      const anyBusyNow =
        confirmedBusy !== null && Array.from(candidateBusyIds).some((id) => confirmedBusy?.has(id))
      if (!anyBusyNow) {
        logger.info('f39 W2 global stop no-op: runningRuns(subtree)=? (R-ALL-SILENT-NOOP)', {
          sessionId: input.sessionId,
          freshBusyRead: confirmedBusy !== null
        })
        markRootStopIdle(input.sessionId)
        return null
      }
      logger.info('f39 W2 global stop: stale pre-busy snapshot corrected by fresh read (R-ROOT-NOOP)', {
        sessionId: input.sessionId,
        kernelSessionId
      })
      preBusy = confirmedBusy
      activity = computeSubtreeActivity({
        sessionId: input.sessionId,
        kernelRootSessionId: kernelSessionId,
        busyKernelIds: preBusy,
        registeredDescendants: descendantPairs,
        kernelOnlyKernelIds: kernelOnlyIds,
        registryStates,
        bindRunIds: true
      })
    }
    const terminalContext: TerminalStopContext = {
      frameId: input.frameId,
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated'
    }
    const isNonRootStop = sessionRelay.parentOf(input.sessionId) !== null
    let rootInterruptK: KTarget | undefined
    if (isNonRootStop) {
      rootInterruptK = undefined
    } else if (kernelSessionId !== null && preBusy !== null && preBusy.has(kernelSessionId)) {
      try {
        rootInterruptK = await interruptKernelSessionById(
          kernelSessionId,
          toAbortTerminal(terminalContext)
        )
      } catch (error) {
        rootInterruptK = undefined
        logger.warn('f39 global stop root interrupt failed (cascade still proceeds)', {
          sessionId: input.sessionId,
          kernelSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    const effectiveAbortK = rootInterruptK ?? input.abortK
    let outcomes: SessionCascadeStopReport['outcomes'] = []
    try {
      const report = await stopSessionCascade(input.sessionId, terminalContext, {
        frozenDescendants: descendantPairs,
        preBusyKernelIds: preBusy,
        targetKernelSessionId: kernelSessionId
      })
      outcomes = report.outcomes
    } catch (error) {
      logger.warn('f39 W2 global stop cascade failed (root record best-effort)', {
        sessionId: input.sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    // 非根：cascade 已完成；根记录不适用（普通 record 由 terminateClusterNode 路径承载）。
    if (sessionRelay.parentOf(input.sessionId) !== null) return null
    const targetBusy =
      activity.runningSessionIds.includes(input.sessionId) ||
      (kernelSessionId !== null &&
        (effectiveAbortK?.affectedSessionIds.includes(kernelSessionId) ?? false)) ||
      (preBusy !== null && kernelSessionId !== null && preBusy.has(kernelSessionId))
    const affect = buildTerminationAffect({
      targetSessionId: input.sessionId,
      targetKernelSessionId: kernelSessionId,
      targetRunning: targetBusy,
      transaction: { actor: 'human', state: 'cancelled', cause: 'human_terminated' },
      abortK: effectiveAbortK,
      registeredDescendants: descendantPairs,
      outcomes,
      activity,
      nowMs: Date.now(),
      root: true
    })
    // R17-FIX R-ROOT-NOOP：root 自身活跃由 targetRunId 承载（affectedRuns 只收后代）。
    // 仅当「无后代受影响 ∧ 无 kernel-only ∧ root 自身非活跃」才是真正无可记录对象。
    if (
      affect.affectedRuns.length === 0 &&
      affect.kernelOnlySessionIds.length === 0 &&
      affect.targetRunId === null
    ) {
      return null
    }
    // D1/E1b 修复：优先用活动投影中「根当前运行 run」的自描述 runId（同一 incarnation 稳定，
    // 新 run 不同）作幂等键；不再以 affect.targetRunId 首选（它会因本函数结束 incarnation 而
    // 在重复点击间漂移）。runId 不可得时才回退 epoch（fail-soft）。
    const currentRunRef = activity.runningRuns.find((run) => run.sessionId === input.sessionId)
    const runIdForKey = currentRunRef?.runId ?? null
    const stopEpoch = currentRootStopEpoch(input.sessionId)
    const stopKey = buildGlobalStopIdempotencyKey({
      sessionId: input.sessionId,
      runId: runIdForKey,
      stopEpoch
    })
    const existingRecord = rootTerminalRecordByStopKey.get(stopKey)
    if (existingRecord) {
      logger.info('f39 W2 global stop idempotent replay (returning existing root record)', {
        sessionId: input.sessionId,
        stopKey,
        frameId: input.frameId,
        existingFrameId: existingRecord.frameId
      })
      return existingRecord
    }
    const confirmedAt = new Date().toISOString()
    const record = await buildRootTerminalRecord({
      frameId: input.frameId,
      idempotencyKey: stopKey,
      sessionId: input.sessionId,
      affected: affect.affected,
      requestedAt: input.requestedAt,
      confirmedAt,
      attribution: HUMAN_TERMINAL_ATTRIBUTION,
      options: { note: input.note ?? null },
      runs: {
        targetRunId: affect.targetRunId,
        targetTurnId: null,
        targetTurnSource: 'unassigned',
        affectedRuns: affect.affectedRuns,
        kernelOnlySessionIds: affect.kernelOnlySessionIds,
        cascade: affect.cascade
      }
    })
    rootTerminalRecords.set(input.frameId, record)
    rootTerminalRecordByStopKey.set(stopKey, record)
    noteRootStopRecordProduced(input.sessionId)
    emitTerminalRecord(record)
    logger.info('f39 W2 global stop root human record produced', {
      sessionId: input.sessionId,
      frameId: input.frameId,
      affectedRuns: record.affectedRuns?.length ?? 0,
      kernelOnly: record.kernelOnlySessionIds?.length ?? 0
    })
    return record
  } catch (error) {
    logger.warn('f39 W2 global stop root record failed (cancel UI unaffected)', {
      sessionId: input.sessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }
}

/**
 * 留言投递 §5.5 越权闸门（fail-loud + 审计）：
 * - 缺 actor ? MISSING_ACTOR 抛出（反 fail-open，与停止/查阅入口同口径）；
 * - actor == 目标会话 ? 放行（向自身会话注入留言非跨会话控制——典型场景：终止主会话的
 *   直接子，上级=主会话=演员自身）；
 * - 其余 ? `guardChildAction(actor, target, 'control')`（严格祖先；越权 FORBIDDEN 抛出，
 *   未登记目标按既有约定审计跳过）。
 */
function assertClusterMessageAuthorized(actorSessionId: string | undefined, parentSessionId: string): void {
  const explicit = typeof actorSessionId === 'string' && actorSessionId.trim() !== '' ? actorSessionId : null
  if (!explicit) {
    logger.warn('f27 WP-D parent message refused: missing actorSessionId (fail-loud)', { parentSessionId })
    throw new SubagentControlError({
      code: 'MISSING_ACTOR',
      message: '缺少 actorSessionId（§5.5 fail-loud，不得以缺省回退 fail-open）'
    })
  }
  if (explicit === parentSessionId) return
  guardChildAction(explicit, parentSessionId, 'control')
}

/**
 * 上级留言投递（C3 `sendParentMessage(id, text?)` 的主进程对端；I6 留言可选）。
 *
 * 流程：空留言短路（`{delivered:false, reason:'empty'}`，不发 POST）→ §5.5 gate（fail-loud）
 * → cherry→核 id 归一（未解析且非 ses_ 形态 ? fail-close `unresolved`，不误打）→
 * 桥接 `POST /api/session/:sid/prompt`（薄一发）。**不带 agent**——parent 可能是子会话
 * （其代理由会话自身承载），刻意区别于主会话通路 `sendKernelPrompt` 的 `'eureka'` 硬编码。
 * 投递失败（传输 / 非 2xx / 桥答非 ok）? `{delivered:false, reason:'bridge-error'}`（不伪造）。
 */
export async function sendClusterParentMessage(
  parentSessionId: string,
  text: string,
  actorSessionId?: string
): Promise<ClusterParentMessageResult> {
  if (!parentSessionId) throw new Error('sendClusterParentMessage: parentSessionId 不能为空')
  const trimmed = typeof text === 'string' ? text.trim() : ''
  // 空留言 = 无投递（I6：终止不依赖留言）；不视为错误、不触达 gate/POST。
  if (trimmed === '') return { delivered: false, reason: 'empty' }
  // §5.5 越权闸门（fail-loud 抛出，不吞）。
  assertClusterMessageAuthorized(actorSessionId, parentSessionId)
  // F-A 同款：cherry id → 核 ses id 归一。
  const kernelSessionId = await resolveGovernanceChildId(parentSessionId)
  // F20 E2-① 同款 fail-close：未解析且非核 id 形态 ? 不向桥/核发任何 POST。
  if (kernelSessionId === parentSessionId && !parentSessionId.startsWith('ses_')) {
    logger.warn('f27 WP-D parent message dropped: unresolved session id (fail-close)', {
      parentSessionId,
      actorSessionId
    })
    return { delivered: false, reason: 'unresolved' }
  }
  try {
    const response = await eurekaLocalFetch(
      `${resolveBridgeBaseUrl()}/api/session/${encodeURIComponent(kernelSessionId)}/prompt`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: { text: trimmed } }),
        signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS)
      }
    )
    const body = (await response.json().catch(() => null)) as { data?: { ok?: unknown } } | null
    const data = (body?.data ?? body ?? {}) as { ok?: unknown }
    // 与 tryGovernanceChildInterruptOnce 同口径：HTTP ok 且桥答非显式 false ? 受理。
    const delivered = response.ok && data.ok !== false
    logger.info('f27 WP-D parent message delivery', {
      parentSessionId,
      kernelSessionId,
      actorSessionId,
      delivered,
      httpOk: response.ok
    })
    return delivered ? { delivered: true } : { delivered: false, reason: 'bridge-error' }
  } catch (error) {
    logger.warn('f27 WP-D parent message delivery failed (transport)', {
      parentSessionId,
      kernelSessionId,
      actorSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return { delivered: false, reason: 'bridge-error' }
  }
}

/** 查询子会话生命周期状态（渲染层显示用）。 */
export async function getGovernanceChildLifecycle(childSessionId: string, actorSessionId?: string) {
  // f14 SB4 / E56（§5.5 查阅=observe）：越权求值（共用 SB3 森林）；越权 **fail-loud 拒绝**（抛出）。
  guardChildAction(actorSessionId, childSessionId, 'observe')
  // F-A：渲染层传入 Cherry id，先解析为核 ses id
  return childSessionCoordinator.getStatus(await resolveGovernanceChildId(childSessionId))
}

// ---- F20 E1（2026-10-06，变更档 20261005_模块0_F20E1E2停止链路修复.md）：
// 停止级联——会话树全集派生 + 主 idle 补停 + 树外子会话宿主补偿 --------------------------

/** 级联停止报告（S4 观测面结构；主进程 logger 落盘同形状一行 info）。 */
export interface SessionCascadeStopReport {
  actorSessionId: string
  /** 级联面：busy 且已发起停止的后代核 id 集合。 */
  children: string[]
  /** 会话树全集：后代核 id 全集（含非 busy）。 */
  tree: string[]
  /** 级联面来源：registry（sessionRelay 森林 + agents.db 映射）/ kernel（核 parentID 树）。 */
  source: 'registry' | 'kernel' | 'registry+kernel'
  /**
   * 核 busy 真相表可用性（不可达时 registry 腿保守全停、kernel 腿跳过）。
   * R8-E2b 例外：subtree 终止（frozenDescendants 在场）即使不可达仍枚举 kernel 腿并保守全停。
   */
  busyTruth: 'ok' | 'unavailable'
  /** 各后代停止结果（协调器终态或直停结果；actor 越权被拒的子项 state='refused'）。 */
  outcomes: Array<{ kernelSessionId: string; state: string; reason?: string }>
}

/** 级联在途去重（主 busy 路径与 Abort IPC 路径可能并发触发——busy 过滤 + 协调器幂等之外的第二道闸）。 */
interface InflightCascade {
  promise: Promise<SessionCascadeStopReport>
  /** 强 scope = subtree 终止（frozenDescendants 在场）；弱 = abort IPC / 主中止路径。 */
  strong: boolean
}
const sessionCascadeInflight = new Map<string, InflightCascade>()

/**
 * R8-E2（2026-10-26）：subtree 终止的 pre-stop 事实（冻结面）。
 *
 * 背景：`terminateClusterNode` 先停 target，再调用本函数；若本函数在 target 停止后重新派生
 * 后代并用**停止之后**的核 busy 快照过滤，核原生 task 子树级联已把后代打停 ? 后代不在
 * `children/outcomes` ? `affected=[]` ? 渲染层只广播 target（子树不全停）。
 *
 * 因此终止方必须在停止前冻结：
 * - `frozenDescendants`：已登记后代对（不再于停止后重新派生）；
 * - `preBusyKernelIds`：停止前 busy 核 id 集合（`null` = 快照不可达 ? 保守不排除）；
 * - `actorSessionId`：原始发起人（严格祖先）——target 已停后 actor 语义仍稳定。
 */
export interface SessionCascadeScope {
  frozenDescendants?: Array<{ cherryId: string; kernelSessionId: string }>
  preBusyKernelIds?: ReadonlySet<string> | null
  actorSessionId?: string
  /**
   * R8-E2b：停止前冻结的 target 核 id（subtree 终止方传入）。存在时不依赖停止后的映射重解析
   * ——target 终态后映射可能失败/被改写，kernel 腿据此仍可枚举父链后代。
   */
  targetKernelSessionId?: string | null
  kernelConfirmedCancelled?: ReadonlySet<string>
}

/**
 * 核 parentID 树后代全集（kernel 腿派生；FI-5 红——内核单会话 abort 对 API 建的
 * parentID 树无递归，宿主侧补偿）。只读源 = `listKernelSessionsFromKernel`（D1 直连
 * :4096 先例）；不可达 ? 空集（fail-closed，本腿跳过——registry 腿不受影响）。
 */
/**
 * O1（F02-DEEP3，2026-11-09）：子树作用域取直接子会话。
 *
 * 背景：`kernelTreeDescendants` 原实现 `listKernelSessionsFromKernel()` 分页遍历**整张核会话表**
 * （`GET /api/session?limit=200`，最多 60 页 / 30s deadline），只为在内存建 parentID 树；
 * 成本正比于历史会话总数（实测 4637 会话 / 25 页 ≈ 860ms），与终止目标无关——直接主导
 * `D_abort` 的 `A_pre`（≈72%）。核已提供 `GET /session/:id/children`（`SessionPaths.children`，
 * 按 `parent_id` 精确查询），逐层 BFS 即 O(子树)，实测 ≈31ms。
 *
 * 失败语义：任何异常（路由缺席 / 4xx / 形状非法 / 超时）上抛，由调用方回退全表实现
 * （fail-safe：保持原行为，不因优化漏停）。
 */
const KERNEL_CHILDREN_MAX_NODES = 5000

async function childrenOfKernelSession(kernelSessionId: string): Promise<KernelMirrorSessionInfo[]> {
  const baseUrl = requireKernelMirrorBaseUrl()
  const response = await eurekaLocalFetch(
    `${baseUrl}/session/${encodeURIComponent(kernelSessionId)}/children`,
    { signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS) }
  )
  if (!response.ok) throw new Error(`kernel children HTTP ${response.status}`)
  const body = (await response.json().catch(() => null)) as unknown
  const rows = Array.isArray(body) ? body : ((body as Record<string, unknown> | null)?.data as unknown)
  if (!Array.isArray(rows)) throw new Error('kernel children payload shape invalid')
  return rows.map(mapKernelSessionRecord).filter((info): info is KernelMirrorSessionInfo => info !== null)
}

/** 全表 parentID 树后代（O1 前实现；仅在 `/children` 不可用时回退）。 */
async function kernelTreeDescendantsViaFullList(mainKernelSessionId: string): Promise<string[]> {
  const sessions = await listKernelSessionsFromKernel()
  const childrenOf = new Map<string, string[]>()
  for (const info of sessions) {
    if (!info.parentKernelSessionId) continue
    const list = childrenOf.get(info.parentKernelSessionId) ?? []
    list.push(info.kernelSessionId)
    childrenOf.set(info.parentKernelSessionId, list)
  }
  const out: string[] = []
  const queue = [mainKernelSessionId]
  const seen = new Set<string>([mainKernelSessionId])
  while (queue.length > 0) {
    const cur = queue.shift() as string
    for (const childId of childrenOf.get(cur) ?? []) {
      if (seen.has(childId)) continue // 环保护
      seen.add(childId)
      out.push(childId)
      queue.push(childId)
    }
  }
  return out
}

async function kernelTreeDescendants(mainKernelSessionId: string): Promise<string[]> {
  if (!mainKernelSessionId) return []
  try {
    const out: string[] = []
    const queue: string[] = [mainKernelSessionId]
    const seen = new Set<string>([mainKernelSessionId])
    while (queue.length > 0 && out.length < KERNEL_CHILDREN_MAX_NODES) {
      const cur = queue.shift() as string
      const children = await childrenOfKernelSession(cur)
      for (const child of children) {
        const childId = child.kernelSessionId
        if (!childId || seen.has(childId)) continue // 环保护
        seen.add(childId)
        out.push(childId)
        queue.push(childId)
      }
    }
    return out
  } catch (error) {
    // wave-2A（2026-12-10）：prokaryon 无 /children 端点属**桥侧设计内归约**（桥侧派生，
    // 见 u0_http_bridge.py / f34_hang_guard.py），回退全表扫描是预期路径 → 降到 debug。
    logger.debug('F20-E1 kernel tree /children unavailable, fallback to full-table scan (fail-safe)', {
      mainKernelSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return kernelTreeDescendantsViaFullList(mainKernelSessionId).catch((fallbackError) => {
      logger.warn('F20-E1 kernel tree descendants unavailable (kernel leg skipped, fail-closed)', {
        mainKernelSessionId,
        error: fallbackError instanceof Error ? fallbackError.message : String(fallbackError)
      })
      return []
    })
  }
}

/**
 * wave-5（2026-12-10，变更档 20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md）：
 * 父会话**树级活动**只读探测——供 turn watchdog 对齐 F34 §九 L106「父等待 = 树级活动豁免」。
 *
 * 有界、非新增重网络：
 *   ① registry 优先：`sessionRelay.listDescendantKernelSessionIds()`（本进程森林已知后代，零网络）；
 *   ② 本进程未登记后代 → 回退既有 `kernelTreeDescendants()`（`/session/:id/children` BFS，有界；
 *      含既有全表 fail-safe），并以 `TURN_RECONCILE_TIMEOUT_MS` 额外封顶；
 *   ③ 活跃判定 = 后代 id ∩ `getKernelBusySessionIdsCoalesced()`（既有 busy 权威集）。
 * 失败一律返回 `active:false`（不误放行），不抛——维持原失败关闭语义。
 */
interface KernelTreeActivity {
  active: boolean
  activeKernelSessionIds: string[]
  descendantCount: number
  source: 'registry' | 'kernel_children' | 'none'
}

async function kernelTreeDescendantsBounded(mainKernelSessionId: string): Promise<string[]> {
  let timer: ReturnType<typeof setTimeout> | null = null
  const timeout = new Promise<string[]>((resolve) => {
    timer = setTimeout(() => resolve([]), TURN_RECONCILE_TIMEOUT_MS)
  })
  try {
    return await Promise.race([kernelTreeDescendants(mainKernelSessionId).catch(() => []), timeout])
  } finally {
    if (timer) clearTimeout(timer)
  }
}

async function probeKernelTreeActivity(kernelSessionId: string): Promise<KernelTreeActivity> {
  if (!kernelSessionId) return { active: false, activeKernelSessionIds: [], descendantCount: 0, source: 'none' }
  try {
    let descendants = sessionRelay.listDescendantKernelSessionIds(kernelSessionId)
    let source: KernelTreeActivity['source'] = 'registry'
    if (descendants.length === 0) {
      descendants = await kernelTreeDescendantsBounded(kernelSessionId)
      source = descendants.length > 0 ? 'kernel_children' : 'none'
    }
    if (descendants.length === 0) {
      return { active: false, activeKernelSessionIds: [], descendantCount: 0, source }
    }
    let busyIds: string[]
    try {
      busyIds = await getKernelBusySessionIdsCoalesced()
    } catch (error) {
      logger.warn('Eureka turn watchdog tree-activity probe: kernel busy snapshot unavailable', {
        kernelSessionId,
        error: error instanceof Error ? error.message : String(error)
      })
      return { active: false, activeKernelSessionIds: [], descendantCount: descendants.length, source }
    }
    const busySet = new Set(busyIds)
    const activeKernelSessionIds = descendants.filter((id) => busySet.has(id))
    return {
      active: activeKernelSessionIds.length > 0,
      activeKernelSessionIds,
      descendantCount: descendants.length,
      source
    }
  } catch (error) {
    logger.warn('Eureka turn watchdog tree-activity probe failed (treat as not-tree-active)', {
      kernelSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return { active: false, activeKernelSessionIds: [], descendantCount: 0, source: 'none' }
  }
}

/**
 * F20 E1：停止级联统一入口——级联面 =「会话树全集」派生，**不再依赖渲染层
 * `delegatedBlocks ∩ running` 枚举**（spec §四 E1 判据①）：
 *   - registry 腿：sessionRelay 森林后代（cherry id）→ agents.db 已持久化映射 → 核 id；
 *   - kernel 腿：核 `/session` 全量的 parentID 树后代（FI-5 树外子会话——API 建树 /
 *     未登记 cherry 的核会话），与 registry 腿去重后直停（无协调器条目，不具现）；
 *   - busy 过滤：`getKernelBusySessionIds`（驱动方无关权威）——不可达时 registry 腿
 *     保守全停（abort 幂等，宁可过停不漏停）、kernel 腿跳过；
 *   - 逐子走既有停止链 `stopGovernanceChild(childCherry, actor=主会话)`——actor 严格
 *     祖先保持（§5.5 fail-loud；越权被拒子项登记 state='refused' 不吞不炸整个级联），
 *     含 E2 核真相腿回收（task 类无上交记录 ? failed(human_aborted)，liveplan L-4）；
 *   - 主 idle 补停：本入口不依赖主回合在场（busy 过滤为唯一闸门）——主会话 idle
 *     （异步等回传）时点停止仍级联全部子会话（历史立项问题现象第 7 点）。
 * 幂等：与核原生 task 子树级联（FI-3）天然去重（busy 过滤）；在途去重 Set。
 */
export async function stopSessionCascade(
  cherrySessionId: string,
  terminalContext?: TerminalStopContext,
  scope?: SessionCascadeScope
): Promise<SessionCascadeStopReport> {
  const emptyReport: SessionCascadeStopReport = {
    actorSessionId: cherrySessionId,
    children: [],
    tree: [],
    source: 'registry',
    busyTruth: 'ok',
    outcomes: []
  }
  if (!cherrySessionId) return emptyReport
  // R8-E2b（GN-004 O-3/O-11）：同 target 在途级联复用以避免空 report；但**强 scope 不得复用
  // 弱级联**（abort IPC / 主中止路径无 terminal/frozen——其快照可能晚于 target 停止而停止面为空）。
  // 强 scope 遇弱在途 ? await 后补跑自己的一遍（abort 幂等；由本次 preBusy/frozen 保证完整）。
  const strongScope = scope?.frozenDescendants !== undefined
  const inflight = sessionCascadeInflight.get(cherrySessionId)
  if (inflight) {
    if (!strongScope || inflight.strong) {
      logger.info('F20-E1 cascade inflight: reuse in-flight report', {
        actor: cherrySessionId,
        hasTerminalContext: terminalContext !== undefined,
        strongScope,
        inflightStrong: inflight.strong
      })
      return inflight.promise
    }
    logger.info('F20-E1 cascade inflight: weak run in flight, strong scope awaits then reruns', {
      actor: cherrySessionId
    })
    try {
      await inflight.promise
    } catch {
      // 弱 run 失败：不阻断本强 scope 的自有遍（abort 幂等）。
    }
    const promoted = sessionCascadeInflight.get(cherrySessionId)
    if (promoted?.strong) return promoted.promise
  }
  const tracked = runSessionCascade(cherrySessionId, terminalContext, scope)
  const entry: InflightCascade = { promise: tracked, strong: strongScope }
  sessionCascadeInflight.set(cherrySessionId, entry)
  try {
    return await tracked
  } finally {
    if (sessionCascadeInflight.get(cherrySessionId) === entry) sessionCascadeInflight.delete(cherrySessionId)
  }
}

async function runSessionCascade(
  cherrySessionId: string,
  terminalContext?: TerminalStopContext,
  scope?: SessionCascadeScope
): Promise<SessionCascadeStopReport> {
  const report: SessionCascadeStopReport = {
    actorSessionId: cherrySessionId,
    children: [],
    tree: [],
    source: 'registry',
    busyTruth: 'ok',
    outcomes: []
  }
  {
    // busy 真相（先取一次——registry 腿过滤用；不可达 = 保守全停标记）
    // F702 C5（面-B · W4-05）：级联停止的「停止面」快照是关键判定点 ? **显式** `?fresh=1`
    // （不依赖 EAS 120ms TTL / 桥 500ms 微缓存的偶然失效）。fresh 为显式旁路；
    // 非 fresh 读者仍命中 500ms 桥缓存（缓存不删、缺省不改）。不可达 ? busyIds=null
    // ? 下方 `busyTruth='unavailable'` 保守全停（不伪造 idle）。
    let busyIds: string[] | null = null
    try {
      busyIds = await getKernelBusySessionIdsCoalesced({ fresh: true })
    } catch {
      busyIds = null
      report.busyTruth = 'unavailable'
    }

    // ---- registry 腿：森林后代 → 核 id 映射 ----
    // R8-E2：终止方已冻结后代对时直接消费（**不得在 target 停止后重新派生**——森林/映射
    // 可能已被停止动作改写）。未冻结（旧入口 / 主 idle 级联）保持原派生语义。
    let registryChildren: Array<{ cherryId: string; kernelSessionId: string }>
    if (scope?.frozenDescendants) {
      registryChildren = scope.frozenDescendants.map((pair) => ({ ...pair }))
    } else {
      const layered = sessionRelay.layeredDelegation(cherrySessionId)
      const descendantCherryIds = layered.byDepth.slice(1).flat().map((node) => node.id)
      // C1-3d-b（2026-10-07）：映射查找并行化（原 for-await 串行逐子——N 子 × DB RTT
      // 累加；B6-3 §六-1 停链前置段）。map 保序 + filter 去 null ? registryChildren 顺序
      // 与原串行一致（保序落账）；逐子 try/catch 不上抛（原语义）。
      registryChildren = (
        await Promise.all(
          descendantCherryIds.map(async (cherryId) => {
            try {
              const mapping = await sessionService.getKernelSessionMapping(cherryId)
              if (mapping?.agentSessionId) return { cherryId, kernelSessionId: mapping.agentSessionId }
              logger.debug('F20-E1 cascade: descendant without kernel mapping skipped (registry leg)', { cherryId })
              return null
            } catch (error) {
              logger.warn('F20-E1 cascade: descendant mapping lookup failed (skipped)', {
                cherryId,
                error: error instanceof Error ? error.message : String(error)
              })
              return null
            }
          })
        )
      ).filter((c): c is { cherryId: string; kernelSessionId: string } => c !== null)
    }
    // R8-E2b：registry 内部按核 id 去重（同核多个 cherry 行只停一次——避免重复 abort/重复事件）。
    const seenRegistryKernel = new Set<string>()
    registryChildren = registryChildren.filter((pair) => {
      if (seenRegistryKernel.has(pair.kernelSessionId)) {
        logger.debug('F20-E1 cascade: duplicate registry kernel id collapsed', {
          cherryId: pair.cherryId,
          kernelSessionId: pair.kernelSessionId
        })
        return false
      }
      seenRegistryKernel.add(pair.kernelSessionId)
      return true
    })
    const registryKernelIds = registryChildren.map((c) => c.kernelSessionId)
    // R8-E2b：两腿按核 id 去重（registry 内部同核 id 重复只停一次；kernel 腿再排除 registry 面）。
    const registryKernelIdSet = new Set(registryKernelIds)

    // ---- kernel 腿：核 parentID 树后代（树外子会话）----
    // R8-E2b：优先消费停止前冻结的 target 核 id（不再依赖停止后的映射重解析）。
    const frozenTargetKernelId = scope?.targetKernelSessionId
    let mainKernelSessionId: string | null =
      typeof frozenTargetKernelId === 'string' && frozenTargetKernelId.trim() !== '' ? frozenTargetKernelId : null
    if (mainKernelSessionId === null) {
      try {
        const mapping = await sessionService.getKernelSessionMapping(cherrySessionId)
        mainKernelSessionId = mapping?.agentSessionId ?? null
      } catch {
        mainKernelSessionId = null
      }
    }
    // R8-E2b：subtree 语义（frozenDescendants 在场）下，即使 busyTruth 不可达也必须枚举 kernel 腿
    // ——否则 tree 外后代整腿跳过，违反「target + 全部后代 busy=false」。非 subtree 入口维持
    // 原「busy 不可达 ? kernel 腿跳过」语义（主 idle 级联的既有降级面）。
    const frozenSubtree = scope?.frozenDescendants !== undefined
    let kernelOnlyIds: string[] = []
    if (mainKernelSessionId && (busyIds !== null || frozenSubtree)) {
      const kernelDescendants = await kernelTreeDescendants(mainKernelSessionId)
      kernelOnlyIds = kernelDescendants.filter((id) => !registryKernelIdSet.has(id))
    }

    report.tree = [...registryKernelIds, ...kernelOnlyIds]
    report.source = registryKernelIds.length > 0 && kernelOnlyIds.length > 0 ? 'registry+kernel' : kernelOnlyIds.length > 0 ? 'kernel' : 'registry'

    const busyFace = (kernelSessionId: string): boolean =>
      busyIds === null ? true /* busy 真相不可达：保守全停（abort 幂等） */ : busyIds.includes(kernelSessionId)
    // R8-E2：停止面 =「当前 busy ∪ 停止前 busy」。核原生 task 子树级联会在 target abort 时
    // 把后代一并打停 ? 本函数看到的当前 busy 已为 idle；若只看当前 busy，这些「已随 target
    // 停止」的后代会被漏计。preBusy 是终止方在停止前冻结的真实核快照——纳入停止面后仍走
    // 既有停止链（abort 幂等 + 核 idle 确证），只有确证 outcome 才进 affected（不夸大）。
    // R8-E2b：preBusy=null（快照不可达）且为 subtree 语义 ? 无任何 busy 证据，保守全停
    // （abort 幂等；否则「native cascade 已停 + 当前 idle」会再次漏停）。非 subtree 入口保持
    // 原「preBusy 不可达 ? 只看当前 busy」语义。
    const preBusy = scope?.preBusyKernelIds ?? null
    const conservativeSubtreeStop = frozenSubtree && preBusy === null
    const stopFace = (kernelSessionId: string): boolean =>
      conservativeSubtreeStop ||
      busyFace(kernelSessionId) ||
      (preBusy !== null && preBusy.has(kernelSessionId))

    // ---- 停止面执行（并行；registry 腿走既有停止链，kernel-only 直停）----
    const registryFace = registryChildren.filter((c) => stopFace(c.kernelSessionId))
    const kernelFace = kernelOnlyIds.filter((id) => stopFace(id))
    report.children = [...registryFace.map((c) => c.kernelSessionId), ...kernelFace]
    // R8-E2：target 已停后 actor 仍须为合法祖先——原始发起人优先，target 兜底。
    const cascadeActor = scope?.actorSessionId ?? cherrySessionId

    const registryStops = registryFace.map(async ({ cherryId, kernelSessionId }) => {
      try {
        if (terminalContext && scope?.kernelConfirmedCancelled?.has(kernelSessionId)) {
          const idle = await pollKernelSessionIdle(kernelSessionId, {
            attempts: STOP_CONFIRM_ATTEMPTS,
            intervalMs: STOP_CONFIRM_INTERVAL_MS,
            fresh: true
          })
          if (idle === false) {
            emitChildTerminalFrame({
              childSessionId: cherryId,
              childKernelSessionId: kernelSessionId,
              terminal: terminalContext.state,
              cause: 'cascade-complete',
              fallbackChannelId: cascadeActor
            })
            return {
              kernelSessionId,
              state: terminalContext.state === 'cancelled' ? 'cancelled' : 'failed'
            }
          }
        }
        // R2-1：同一终止事务的上下文向下传递（子帧以 cancelled/human_terminated 发射）。
        const status = await stopGovernanceChild(
          cherryId,
          cascadeActor,
          terminalContext ? { ...terminalContext, confirmedAt: undefined } : undefined
        )
        // R8-E2b（GN-004 O-1）：target 停止后子代映射可能不可解析 ? stopGovernanceChild
        // fail-close 为 unknown（未发中断）。已冻结的 kernelSessionId 仍可走核真相腿：
        // 中断 + 核 idle 确证 ? cancelled，避免「两腿皆不覆盖」的静默漏停。
        if (terminalContext && status.state === 'unknown' && kernelSessionId) {
          const interrupted = await interruptKernelSessionById(kernelSessionId, toAbortTerminal(terminalContext))
          if (interrupted.accepted) {
            const idle = await pollKernelSessionIdle(kernelSessionId, {
              attempts: STOP_CONFIRM_ATTEMPTS,
              intervalMs: STOP_CONFIRM_INTERVAL_MS,
              fresh: true
            })
            if (idle === false) {
              emitChildTerminalFrame({
                childSessionId: cherryId,
                childKernelSessionId: kernelSessionId,
                terminal: terminalContext.state,
                cause: 'cascade-complete',
                fallbackChannelId: cascadeActor
              })
              logger.info('F20-E1 cascade child stop recovered via frozen kernel id', {
                cherryId,
                kernelSessionId,
                cascadeActor
              })
              return { kernelSessionId, state: 'cancelled' }
            }
          }
        }
        const state = terminalContext && status.state === 'failed' ? 'cancelled' : status.state
        return {
          kernelSessionId,
          state,
          reason: terminalContext ? undefined : status.reason
        }
      } catch (error) {
        // §5.5 fail-loud 越权（SubagentControlError）等：登记不炸整个级联
        const state = error instanceof SubagentControlError ? 'refused' : 'error'
        logger.warn('F20-E1 cascade child stop rejected/failed', {
          cherryId,
          kernelSessionId,
          state,
          code: error instanceof SubagentControlError ? error.code : undefined,
          error: error instanceof Error ? error.message : String(error)
        })
        return { kernelSessionId, state, reason: error instanceof SubagentControlError ? error.code : undefined }
      }
    })
    const kernelStops = kernelFace.map(async (kernelSessionId) => {
      if (terminalContext && scope?.kernelConfirmedCancelled?.has(kernelSessionId)) {
        const idle = await pollKernelSessionIdle(kernelSessionId, {
          attempts: STOP_CONFIRM_ATTEMPTS,
          intervalMs: STOP_CONFIRM_INTERVAL_MS,
          fresh: true
        })
        if (idle === false) {
          return {
            kernelSessionId,
            state: terminalContext.state === 'cancelled' ? 'cancelled' : 'failed'
          }
        }
      }
      // M13 R2-7：级联腿同一事务携带 terminal（无上下文 ? undefined ? legacy 无 body）。
      const interrupted = await interruptKernelSessionById(
        kernelSessionId,
        terminalContext ? toAbortTerminal(terminalContext) : undefined
      )
      if (!interrupted.accepted) return { kernelSessionId, state: 'unknown' }
      // C1-3d-c：kernel 腿直停确认同源节奏常量（窗口预算与原 10×200 等额，粒度 4× 细）。
      const idle = await pollKernelSessionIdle(kernelSessionId, {
        attempts: STOP_CONFIRM_ATTEMPTS,
        intervalMs: STOP_CONFIRM_INTERVAL_MS,
        fresh: true
      })
      // 直停结果口径：false=核端确认 idle（真停）；'unknown'/true=窗口内未能确认
      if (idle === false) {
        // F20 C2-1②（2026-10-08）：kernel-only 腿**独立确证点**单发（子集与 registry 腿
        // 不相交——kernelOnlyIds 已按 !registryKernelIds.includes 过滤）；无 cherry 父名
        // ? 回退发级联发起者频道（该场景的观看面）。
        // R2-1：携带终止上下文 ? cancelled（不新写 human_aborted）；无上下文行为逐字不变。
        if (terminalContext) {
          emitChildTerminalFrame({
            childSessionId: kernelSessionId,
            childKernelSessionId: kernelSessionId,
            terminal: terminalContext.state,
            cause: 'cascade-complete',
            fallbackChannelId: cherrySessionId
          })
          return { kernelSessionId, state: 'cancelled' }
        }
        emitChildTerminalFrame({
          childSessionId: kernelSessionId,
          childKernelSessionId: kernelSessionId,
          terminal: 'failed',
          reason: 'human_aborted',
          cause: 'cascade-complete',
          fallbackChannelId: cherrySessionId
        })
        return { kernelSessionId, state: 'failed', reason: 'human_aborted' }
      }
      return { kernelSessionId, state: 'unknown' }
    })
    report.outcomes = await Promise.all([...registryStops, ...kernelStops])

    // S4 观测面（spec E1 判据②）：主进程 logger 落盘被级联 child id 集合——渲染层
    // info/warn 不落盘是历史盲区（20260828 立项），主进程落盘是唯一观测面。
    logger.info('F20-E1 cascade stop', {
      actor: cherrySessionId,
      cascadeActor,
      targetKernelSessionId: scope?.targetKernelSessionId ?? null,
      children: report.children,
      tree: report.tree,
      source: report.source,
      busyTruth: report.busyTruth,
      frozenDescendants: scope?.frozenDescendants?.map((pair) => pair.cherryId) ?? null,
      preBusyCount: preBusy === null ? null : preBusy.size,
      conservativeSubtreeStop,
      outcomes: report.outcomes
    })
    return report
  }
}

// ---- D1 子件③（2026-09-25，变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md）：
// 核镜像出生登记接线 ------------------------------------------------------------------
// 登记权威 = SessionService.registerKernelMirrorSession（幂等键 agent_session_id，
// P0-2 查重 + data_0005 UNIQUE 兜底）。本层只负责两个驱动源：
//   ① GES tap 出生登记——session.created 主驱动（载荷 data.info 字段完整直登；稀疏时
//      经 deps.fetchKernelSession 反查核补 parentID/agent/title，勘察 §A3/§D8 缺口），
//      session.updated 幂等兜底（未登记补一次、已登记经正向缓存短路——写放大防护，
//      案66 风暴形态教训）；
//   ② 冷启动差集回填——reconcileDelayMs 后核全量（deps.listKernelSessions）逐条过
//      幂等登记器（created=false 即已登记短路），fail-closed：对账源不可达返回 null
//      不上抛、零写入。
// tap 计入 tapListeners 改变 GES 建连需求面（D-B7-A 看护交互：仅观察记录，不退役看护）。

/** 核会话信息投影（list/fetch 统一形状；字段全部可缺省——登记器内部兜底分类）。 */
export interface KernelMirrorSessionInfo {
  kernelSessionId: string
  parentKernelSessionId?: string
  /**
   * FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
   * Cherry 侧父会话 id（`session_...`）。治理 spawn 的非 kernel parentID 经核
   * `metadata.parentCherryId` 持久化，SSE 丢弃后经本字段自愈镜像行父锚。
   */
  parentCherrySessionId?: string
  agent?: string
  title?: string
  /** E51-c 二批：核侧会话创建时刻（毫秒，`time.created`，u0_kernel_adapter 实帧口径）——
   * 供「重放 vs live」接缝判定（isRestoredSubagentStart）；缺省不设（fail-closed 判 live）。 */
  timeCreated?: number
  /** D2（W4-01，2026-11-26）：核侧会话更新时刻（毫秒，`time.updated`）——热扫增量游标
   * （`start` = time_updated 下界）依据；缺省不设（无游标则退回首屏）。 */
  timeUpdated?: number
  /** 2026-12-18 全量统一：内核 workspace_root（会话归属依据；缺省由登记器按既有逻辑兜底）。 */
  workspaceRoot?: string
  /** 2026-12-22 root 根治：核 session_kind（fork / branch / compact / spawn）。 */
  sessionKind?: string
  /** 2026-12-22 root 根治：核 fork 父会话 id（fork lineage 信号；非 parentID）。 */
  forkParentSessionId?: string
}

export interface KernelMirrorRegistrationDeps {
  /** 核全量会话源（生产 = 核 GET /session 全量，只读；对账脚本同款，勘察 §C7）。 */
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
  /** 冷启动差集回填延迟（默认 20s——核就绪窗口；测试注入小值/大值控制触发）。 */
  reconcileDelayMs?: number
  /** 出生事件载荷稀疏时反查核补字段（生产 = 核 GET /session/:id，只读）。 */
  fetchKernelSession?: (kernelSessionId: string) => Promise<KernelMirrorSessionInfo | null>
  /**
   * DK-1 甲（2026-09-26，变更档 20260926_模块0_D1冷启动回填核未就绪不重试.md）：
   * 核就绪事件源（生产 = openCodeKernelManager.onReady——ensureReady 成功后触发）。
   * 核就绪后触发一次回填（幂等登记器自带短路，重复调用安全）——治「定时器触发锚
   * 早于核拉起」的启动序错配。返回注销函数。
   */
  onKernelReady?: (listener: () => void) => () => void
  /** DK-1 乙：fail-closed 后退避重试的总尝试上限（默认 10，含首次）。 */
  reconcileMaxAttempts?: number
  /** DK-1 乙：退避延迟封顶毫秒（默认 180s；延迟序列 = reconcileDelayMs ×2? 封顶）。 */
  reconcileRetryCapMs?: number
  /**
   * R17 K2：出生事件窗口缺口自愈心跳间隔（默认 600s；`0` 关——测试/降级用；
   * env EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS 可整机覆盖）。触发语义/护栏见
   * runKernelMirrorGapHealOnce（单飞/退避/封顶）。
   */
  healIntervalMs?: number
  /**
   * f43 S5（2026-12-02）：冷启动差集回填的「首屏可交互 + 空闲」gate——核就绪锚与定时器锚
   * 触发回填前统一 await 一次（memoized）。缺省 = 原即时行为（既有单测不受影响）；生产注入
   * `createProductionInteractiveIdleGate`，将重型全量重放移出启动关键路径（启动期只做必要
   * 最小工作）。gate reject/throw = fail-open（warn 后继续回填，数据不丢）。
   * env `EUREKA_KERNEL_MIRROR_DEFER_TO_IDLE=0` 可关闭 defer（消融/回滚），恢复旧即时调度。
   */
  waitForInteractiveIdle?: () => Promise<void>
}

export interface KernelMirrorReconcileResult {
  listed: number
  registered: number
  skipped: number
  failed: number
  /** R17 K1：登记循环总预算截断（仅截断时置位——剩余由 K2 自愈/下次启动补齐）。 */
  truncated?: boolean
}

/** 正向缓存：已登记核 id（写放大防护——session.updated 高频兜底已登记即短路）。 */
const kernelMirrorRegisteredIds = new Set<string>()
/** 在途登记（防同帧并发重复登记；失败/拒绝时移除允许后续事件重试）。 */
const kernelMirrorInflightIds = new Set<string>()
let kernelMirrorUntap: (() => void) | null = null
let kernelMirrorReconcileTimer: ReturnType<typeof setTimeout> | null = null
/** DK-1 甲：核就绪事件注销函数。 */
let kernelMirrorReadyUntap: (() => void) | null = null
/** DK-1：回填单飞（核就绪事件与退避定时器并发触发时只跑一份）。 */
let kernelMirrorReconcileInflight: Promise<KernelMirrorReconcileResult | null> | null = null
/** R17 K2：缺口自愈心跳定时器（unref；stop 清理）。 */
let kernelMirrorHealTimer: ReturnType<typeof setInterval> | null = null
/** R17 K2：自愈当前 deps（GES 重连边沿触发取用；stop 后置 null）。 */
let kernelMirrorHealDeps: KernelMirrorRegistrationDeps | null = null

const DEFAULT_KERNEL_MIRROR_RECONCILE_DELAY_MS: number = Number(
  process.env.EUREKA_KERNEL_MIRROR_RECONCILE_DELAY_MS ?? 20_000
)

/** DK-1 乙：退避重试总尝试上限（默认 10 次含首次；末次约 +23min，变更档「约 +20min」口径）。 */
const DEFAULT_KERNEL_MIRROR_RECONCILE_MAX_ATTEMPTS: number = Number(
  process.env.EUREKA_KERNEL_MIRROR_RECONCILE_MAX_ATTEMPTS ?? 10
)
/** DK-1 乙：退避延迟封顶（默认 180s——20s/40s/80s/160s 后恒 180s）。 */
const DEFAULT_KERNEL_MIRROR_RECONCILE_RETRY_CAP_MS: number = Number(
  process.env.EUREKA_KERNEL_MIRROR_RECONCILE_RETRY_CAP_MS ?? 180_000
)

// ---- R17 K3（2026-10-11，变更档 20261011_模块8_R17核镜像回填分页与缺口自愈.md）：
// 登记面已更新信号（in-process 事件 + 可查状态；供 D5 消费 → 渲染层列表刷新联动）。
// 语义边界：仅在登记面**实际新增**（created>0）时触发（禁洪泛——§5.5 教训）；零新增不发。

/** K3 更新载荷（revision 单调递增 = 「登记面已更新」代际号）。 */
// G2-FIX / GN-004 r9 P2-n2: THREE sources (reconcile / heal / birth). birth ALSO fires when
// created=false (first in-process visibility of a mirror registration; on unique-conflict it is
// emitted by the compensating first session.updated hit on an existing row). revision semantics =
// "registry visibility generation", NOT "inserted row count".
export interface KernelMirrorRegistryUpdate {
  revision: number
  updatedAtMs: number
  source: 'reconcile' | 'heal' | 'birth'
  listed: number
  created: number
  skipped: number
  failed: number
  truncated: boolean
}

let kernelMirrorRegistryRevision = 0
let kernelMirrorRegistryLastUpdate: KernelMirrorRegistryUpdate | null = null
const kernelMirrorRegistryListeners = new Set<(update: KernelMirrorRegistryUpdate) => void>()

/**
 * K3 事件口（in-process；返回退订句柄）。仅登记面实际新增（created>0）时触发——
 * 回填（reconcile）与自愈（heal）两源统一经本口；监听器异常不炸发射侧。
 */
export function onKernelMirrorRegistryUpdated(
  listener: (update: KernelMirrorRegistryUpdate) => void
): () => void {
  kernelMirrorRegistryListeners.add(listener)
  return () => {
    kernelMirrorRegistryListeners.delete(listener)
  }
}

/** K3 可查状态（轮询/对账用；revision 变化即「登记面已更新」——D5 可轮询或订阅）。 */
export function getKernelMirrorRegistryStatus(): {
  revision: number
  updatedAtMs: number
  lastUpdate: KernelMirrorRegistryUpdate | null
} {
  return {
    revision: kernelMirrorRegistryRevision,
    updatedAtMs: kernelMirrorRegistryLastUpdate?.updatedAtMs ?? 0,
    lastUpdate: kernelMirrorRegistryLastUpdate
  }
}

function emitKernelMirrorRegistryUpdated(
  input: Omit<KernelMirrorRegistryUpdate, 'revision' | 'updatedAtMs'>
): void {
  if (input.created <= 0) return // 禁洪泛：登记面未实际新增不发
  kernelMirrorRegistryRevision++
  const update: KernelMirrorRegistryUpdate = {
    ...input,
    revision: kernelMirrorRegistryRevision,
    updatedAtMs: Date.now()
  }
  kernelMirrorRegistryLastUpdate = update
  for (const listener of [...kernelMirrorRegistryListeners]) {
    try {
      listener(update)
    } catch (error) {
      logger.warn('kernel mirror registry update listener error', {
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
}

/** 出生事件载荷字段提取：data.info（核 session.created/updated 的会话投影）→ 登记输入。 */
/**
 * K3-b (G2-FIX / GN-004 r8 P1-1): real-time birth/backfill registration edge.
 *
 * reconcile/heal only run on cold start and long cycle (default 600s); nested child
 * session.created goes through the birth tap and never reaches reconcile, so K3 never
 * fired. root view only subscribes to the root channel and the bus drops frames when
 * listenerCount=0, therefore this is the only reachable edge for nested registrations.
 */
function emitKernelMirrorBirthRegistered(created: boolean): void {
  kernelMirrorRegistryRevision++
  const update: KernelMirrorRegistryUpdate = {
    revision: kernelMirrorRegistryRevision,
    updatedAtMs: Date.now(),
    source: 'birth',
    listed: 1,
    created: created ? 1 : 0,
    skipped: created ? 0 : 1,
    failed: 0,
    truncated: false
  }
  kernelMirrorRegistryLastUpdate = update
  for (const listener of [...kernelMirrorRegistryListeners]) {
    try {
      listener(update)
    } catch (error) {
      logger.warn('kernel mirror registry update listener error', {
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
}

/** 解析核 session metadata（对象 / stringified JSON 容错）；非法 → null。 */
function parseRecordMetadata(raw: unknown): Record<string, unknown> | null {
  if (raw !== null && typeof raw === 'object' && !Array.isArray(raw)) {
    return raw as Record<string, unknown>
  }
  if (typeof raw === 'string' && raw.trim() !== '') {
    try {
      const parsed = JSON.parse(raw) as unknown
      if (parsed !== null && typeof parsed === 'object' && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>
      }
    } catch {
      return null
    }
  }
  return null
}

function extractKernelMirrorPayload(
  event: KernelEvent
): { kernelSessionId: string; fields: Omit<KernelMirrorSessionInfo, 'kernelSessionId'>; sparse: boolean } | null {
  const kernelSessionId = asString(fieldOf(event, 'sessionID'))
  if (!kernelSessionId) return null // fail-closed：缺 sessionID 的出生帧不登记空键
  const info = fieldOf(event, 'info')
  const record = info !== null && typeof info === 'object' ? (info as Record<string, unknown>) : null
  const parentKernelSessionId = record ? asString(record.parentID ?? record.parent_id ?? '') : ''
  // FIX（2026-11-18）：核 `info.metadata.parentCherryId` = Cherry 父会话 id（治理 spawn 的
  // 非 kernel parentID 载体）。SSE 事件与读面（GET /session/:id、列表）同源投影。
  const metadata = record ? parseRecordMetadata(record.metadata) : null
  const parentCherrySessionId = metadata ? asString(metadata.parentCherryId ?? '') : ''
  const agent = record ? asString(record.agent ?? '') : ''
  const title = record ? asString(record.title ?? '') : ''
  // 2026-12-18 全量统一：内核 workspace_root 归属（顶层或 metadata，metadata 可 stringified）。
  const workspaceRoot = record
    ? asString(record.workspace_root ?? (metadata ? metadata.workspace_root : undefined) ?? '').trim()
    : ''
  // 2026-12-22 root 根治：fork 信号（事件 data 顶层 / info / metadata 均可携带）。
  const sessionKind = asString(
    fieldOf(event, 'session_kind', record ? record.session_kind : undefined)
  ).trim()
  const forkParentSessionId = asString(
    fieldOf(
      event,
      'fork_parent_session_id',
      metadata?.fork_parent_session_id ?? (record ? record.fork_parent_session_id : undefined)
    )
  ).trim()
  const fields: Omit<KernelMirrorSessionInfo, 'kernelSessionId'> = {}
  if (parentKernelSessionId) fields.parentKernelSessionId = parentKernelSessionId
  if (parentCherrySessionId) fields.parentCherrySessionId = parentCherrySessionId
  if (agent) fields.agent = agent
  if (title) fields.title = title
  if (workspaceRoot) fields.workspaceRoot = workspaceRoot
  if (sessionKind) fields.sessionKind = sessionKind
  if (forkParentSessionId) fields.forkParentSessionId = forkParentSessionId
  // 稀疏判定：无 info 投影或投影零字段——需反查核补字段（勘察 §D8：载荷完整性未实证）
  const sparse =
    !record ||
    (!parentKernelSessionId &&
      !parentCherrySessionId &&
      !agent &&
      !title &&
      !workspaceRoot &&
      !sessionKind &&
      !forkParentSessionId)
  return { kernelSessionId, fields, sparse }
}

/** tap 处理器（异步 fire-and-forget，调用侧 catch 兜底——tap 同步路径绝不抛）。 */
async function handleKernelMirrorBirthEvent(
  event: KernelEvent,
  fetchKernelSession?: (kernelSessionId: string) => Promise<KernelMirrorSessionInfo | null>
): Promise<void> {
  const type = asString(fieldOf(event, 'type'))
  if (type !== 'session.created' && type !== 'session.updated') return

  const payload = extractKernelMirrorPayload(event)
  if (!payload) {
    logger.warn('kernel mirror birth event missing sessionID, skipped (fail-closed)', { type })
    return
  }
  const { kernelSessionId } = payload
  // 正向缓存 + 在途防重（session.updated 幂等短路）
  if (kernelMirrorRegisteredIds.has(kernelSessionId) || kernelMirrorInflightIds.has(kernelSessionId)) return

  let fields = payload.fields
  if (payload.sparse && fetchKernelSession) {
    kernelMirrorInflightIds.add(kernelSessionId)
    try {
      const fetched = await fetchKernelSession(kernelSessionId)
      if (fetched) {
        fields = {}
        if (fetched.parentKernelSessionId) fields.parentKernelSessionId = fetched.parentKernelSessionId
        if (fetched.parentCherrySessionId) fields.parentCherrySessionId = fetched.parentCherrySessionId
        if (fetched.agent) fields.agent = fetched.agent
        if (fetched.title) fields.title = fetched.title
        if (fetched.workspaceRoot) fields.workspaceRoot = fetched.workspaceRoot
        if (fetched.sessionKind) fields.sessionKind = fetched.sessionKind
        if (fetched.forkParentSessionId) fields.forkParentSessionId = fetched.forkParentSessionId
      }
    } catch (error) {
      // 反查失败降级为载荷字段登记（幂等键仍在，父锚点待自愈）——不阻断出生登记
      logger.warn('kernel mirror fetch-backfill failed, register with payload fields only', {
        kernelSessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  } else {
    kernelMirrorInflightIds.add(kernelSessionId)
  }

  try {
    const result = await sessionService.registerKernelMirrorSession({ kernelSessionId, ...fields })
    // 正向缓存仅在登记成功（含 created=false 幂等命中）后置位；
    // null（fail-closed 无归属 agent）不缓存——后续事件/冷启动回填可重试
    if (result) {
      kernelMirrorRegisteredIds.add(kernelSessionId)
      // real-time birth/backfill edge for root subtree refresh (see emitKernelMirrorBirthRegistered)
      emitKernelMirrorBirthRegistered(result.created)
    }
  } catch (error) {
    logger.warn('kernel mirror birth registration failed', {
      kernelSessionId,
      type,
      error: error instanceof Error ? error.message : String(error)
    })
  } finally {
    kernelMirrorInflightIds.delete(kernelSessionId)
  }
}

/**
 * f43 S5：把控制权交还事件循环一个**宏任务**（setImmediate），让 stdout/IPC/timer 回调得以
 * 执行。仅 `await` 一个立即可解的 promise 只排空微任务队列，不会让出宏任务——数千条连续
 * `await` 的逐会话登记会因此饿死主进程事件循环（S4 warm ~120s 阻塞的机制成分之一）。
 */
function yieldToEventLoop(): Promise<void> {
  return new Promise<void>((resolve) => {
    const timer = setImmediate(resolve)
    ;(timer as { unref?: () => void }).unref?.()
  })
}
/** 回填/自愈逐会话循环的让出步长（每处理 N 条让出一次宏任务）。 */
const KERNEL_MIRROR_LOOP_YIELD_EVERY = 20

/**
 * 冷启动差集回填：核全量逐条过幂等登记器（created=false = 已登记短路计 skipped）。
 * 不查正向缓存——对账即权威核查（缓存只防事件路径写放大）。fail-closed：对账源
 * 不可达/形状非法返回 null，不上抛、零写入。
 *
 * R17 K1（2026-10-11）：登记循环加**总预算 deadline**（超预算 truncated=true 有界提前收束，
 * 剩余由 K2 自愈/下次启动补齐）；收束时经 K3 发「登记面已更新」信号（仅 created>0）。
 *
 * f43 S5（2026-12-02）：逐会话循环每 `KERNEL_MIRROR_LOOP_YIELD_EVERY` 条 `await yieldToEventLoop()`
 * 让出宏任务，避免微任务饥饿主进程事件循环（不改变登记顺序/幂等/预算语义）。
 */
export async function reconcileKernelMirrorSessions(
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
): Promise<KernelMirrorReconcileResult | null> {
  let listed: KernelMirrorSessionInfo[]
  try {
    const result = await listKernelSessions()
    if (!Array.isArray(result)) throw new Error('kernel session list payload is not an array')
    listed = result
  } catch (error) {
    logger.warn('kernel mirror reconcile: list source unreachable (fail-closed, no writes)', {
      error: error instanceof Error ? error.message : String(error)
    })
    return null
  }

  let registered = 0
  let skipped = 0
  let failed = 0
  let truncated = false
  const budgetMs =
    KERNEL_MIRROR_RECONCILE_BUDGET_MS > 0
      ? Date.now() + KERNEL_MIRROR_RECONCILE_BUDGET_MS
      : Number.POSITIVE_INFINITY
  for (const info of listed) {
    if (Date.now() > budgetMs) {
      truncated = true
      logger.warn('kernel mirror reconcile: budget reached (bounded partial; remainder healed by gap sweep)', {
        processed: registered + skipped + failed,
        listed: listed.length
      })
      break
    }
    if ((registered + skipped + failed) % KERNEL_MIRROR_LOOP_YIELD_EVERY === 0) {
      await yieldToEventLoop()
    }
    const kernelSessionId = info?.kernelSessionId
    if (!kernelSessionId || typeof kernelSessionId !== 'string') {
      failed++
      continue
    }
    try {
      const result = await sessionService.registerKernelMirrorSession({
        kernelSessionId,
        ...(info.parentKernelSessionId ? { parentKernelSessionId: info.parentKernelSessionId } : {}),
        ...(info.parentCherrySessionId ? { parentCherrySessionId: info.parentCherrySessionId } : {}),
        ...(info.agent ? { agent: info.agent } : {}),
        ...(info.title ? { title: info.title } : {}),
        ...(info.workspaceRoot ? { workspaceRoot: info.workspaceRoot } : {}),
        ...(info.sessionKind ? { sessionKind: info.sessionKind } : {}),
        ...(info.forkParentSessionId ? { forkParentSessionId: info.forkParentSessionId } : {})
      })
      if (!result) {
        failed++ // fail-closed 拒绝（无归属 agent）——计数留痕，不上抛
        continue
      }
      kernelMirrorRegisteredIds.add(kernelSessionId)
      if (result.created) registered++
      else skipped++
    } catch (error) {
      failed++
      logger.warn('kernel mirror reconcile: register failed', {
        kernelSessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }
  const summary: KernelMirrorReconcileResult = { listed: listed.length, registered, skipped, failed }
  if (truncated) summary.truncated = true
  logger.info('kernel mirror reconcile done', summary)
  // R17 K3：登记面实际新增 ? 发「已更新」信号（零新增不发——禁洪泛）
  emitKernelMirrorRegistryUpdated({
    source: 'reconcile',
    listed: listed.length,
    created: registered,
    skipped,
    failed,
    truncated
  })
  return summary
}

/** 停止出生登记接线（幂等；测试隔离与重启路径用）。 */
export function stopKernelMirrorRegistration(): void {
  if (kernelMirrorUntap) {
    kernelMirrorUntap()
    kernelMirrorUntap = null
  }
  if (kernelMirrorReconcileTimer) {
    clearTimeout(kernelMirrorReconcileTimer)
    kernelMirrorReconcileTimer = null
  }
  if (kernelMirrorReadyUntap) {
    kernelMirrorReadyUntap()
    kernelMirrorReadyUntap = null
  }
  // R17 K2：心跳与重连边沿触发同停（幂等）
  if (kernelMirrorHealTimer) {
    clearInterval(kernelMirrorHealTimer)
    kernelMirrorHealTimer = null
  }
  kernelMirrorHealDeps = null
}

/**
 * DK-1：回填单飞执行——核就绪事件（甲）与退避定时器（乙）并发触发时只跑一份；
 * 返回 null = fail-closed（对账源不可达，调用方据此调度退避重试）。
 */
function runKernelMirrorReconcileOnce(
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
): Promise<KernelMirrorReconcileResult | null> {
  if (kernelMirrorReconcileInflight) return kernelMirrorReconcileInflight
  const inflight: Promise<KernelMirrorReconcileResult | null> = reconcileKernelMirrorSessions(listKernelSessions)
    .catch((error) => {
      logger.warn('kernel mirror reconcile trigger error', {
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    })
    .finally(() => {
      if (kernelMirrorReconcileInflight === inflight) kernelMirrorReconcileInflight = null
    })
  kernelMirrorReconcileInflight = inflight
  return inflight
}

// ---- R17 K2（2026-10-11，变更档 20261011_模块8_R17核镜像回填分页与缺口自愈.md）：
// 出生事件窗口缺口自愈（有界）----------------------------------------------------------------
// 病理（R16 n1 §10-08 子案）：app 在线但出生事件投递窗缺失（GES/桥腿淤塞 ~13min）? 非重启窗
// 的 session.created 漏收永不自愈（冷启动回填只在启动/核就绪触发）。补两条低频有界触发：
//   ① 心跳（默认 600s，env 可关）——长驻期漏收兜底，最坏补窗 ≈ 周期；
//   ② GES 重连边沿（connected=true，onKernelStreamConnectionChange）——断窗丢帧对口，单发。
// 护栏复用（R15BC B-1/B-2 模式）：单飞共享在途（reconcile 在途跳过——回填腿已覆盖）；
// 失败负缓存式有界退避（60s×2^n 封顶 30min，窗内零网络）；正缓存快筛（已登记零 DB 触碰）；
// 单轮登记数封顶（默认 300）+ 轮预算 deadline（默认 60s）——禁洪泛（§5.5 教训）。
/** K2 心跳间隔（默认 600s；off|0|false ? 0 = 关）。 */
const KERNEL_MIRROR_HEAL_INTERVAL_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS,
  600_000
)
/** K2 单轮登记数封顶（默认 300；超限 truncated——下一轮续，防一次洪泛写入）。 */
const KERNEL_MIRROR_HEAL_MAX_REGISTRATIONS: number = parsePositiveIntEnv(
  process.env.EUREKA_KERNEL_MIRROR_HEAL_MAX_REGISTRATIONS,
  300
)
/** K2 失败退避基数（默认 60s；序列 60s/120s/240s… 封顶）。 */
const KERNEL_MIRROR_HEAL_BACKOFF_BASE_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_HEAL_BACKOFF_BASE_MS,
  60_000
)
/** K2 失败退避封顶（默认 30min）。 */
const KERNEL_MIRROR_HEAL_BACKOFF_CAP_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_HEAL_BACKOFF_CAP_MS,
  1_800_000
)
/** K2 单轮预算 deadline（默认 60s；到达 truncated——下一轮续）。 */
const KERNEL_MIRROR_HEAL_BUDGET_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_HEAL_BUDGET_MS,
  60_000
)

export interface KernelMirrorHealResult {
  listed: number
  created: number
  skippedKnown: number
  skippedExisting: number
  failed: number
  truncated: boolean
}

let kernelMirrorHealInflight: Promise<KernelMirrorHealResult | null> | null = null
let kernelMirrorHealFailureCount = 0
let kernelMirrorHealBackoffUntilMs = 0

/**
 * R17 K2：出生事件窗口缺口自愈（单飞 + 退避 + 正缓存快筛 + 封顶）。
 *
 * - 单飞：并发触发共享同一在途；回填（reconcile）在途或退避窗内 ? 直接 null（零动作）。
 * - 列表源失败：失败计数 + 有界指数退避（≠ 洪泛重试）；成功清零。
 * - 正缓存命中 ? skippedKnown（零 DB 触碰）；未命中逐条过幂等登记器（created=false 计
 *   skippedExisting = 幂等命中，不重复计数）。
 * - 有界：单轮登记数封顶 + 轮预算 deadline；超限 truncated 下一轮续。
 * - 收束经 K3 发信号（仅 created>0）；纯空转静默（无新增/无失败不落 info 行）。
 */
export function runKernelMirrorGapHealOnce(
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
): Promise<KernelMirrorHealResult | null> {
  if (kernelMirrorHealInflight) return kernelMirrorHealInflight
  if (Date.now() < kernelMirrorHealBackoffUntilMs) return Promise.resolve(null)
  if (kernelMirrorReconcileInflight) return Promise.resolve(null) // 回填腿在途：其已覆盖全量
  const inflight: Promise<KernelMirrorHealResult | null> = (async () => {
    let listed: KernelMirrorSessionInfo[]
    try {
      const result = await listKernelSessions()
      if (!Array.isArray(result)) throw new Error('kernel session list payload is not an array')
      listed = result
    } catch (error) {
      kernelMirrorHealFailureCount++
      const backoffMs = Math.min(
        KERNEL_MIRROR_HEAL_BACKOFF_BASE_MS * 2 ** (kernelMirrorHealFailureCount - 1),
        KERNEL_MIRROR_HEAL_BACKOFF_CAP_MS
      )
      kernelMirrorHealBackoffUntilMs = Date.now() + backoffMs
      logger.warn('kernel mirror gap heal: list source unreachable (bounded backoff)', {
        failures: kernelMirrorHealFailureCount,
        backoffMs,
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }
    kernelMirrorHealFailureCount = 0
    kernelMirrorHealBackoffUntilMs = 0
    const budgetMs =
      KERNEL_MIRROR_HEAL_BUDGET_MS > 0 ? Date.now() + KERNEL_MIRROR_HEAL_BUDGET_MS : Number.POSITIVE_INFINITY
    const summary: KernelMirrorHealResult = {
      listed: listed.length,
      created: 0,
      skippedKnown: 0,
      skippedExisting: 0,
      failed: 0,
      truncated: false
    }
    for (const info of listed) {
      if (summary.created + summary.skippedExisting >= KERNEL_MIRROR_HEAL_MAX_REGISTRATIONS) {
        summary.truncated = true
        break
      }
      if (Date.now() > budgetMs) {
        summary.truncated = true
        break
      }
      if (
        (summary.created + summary.skippedExisting + summary.skippedKnown + summary.failed) %
          KERNEL_MIRROR_LOOP_YIELD_EVERY ===
        0
      ) {
        await yieldToEventLoop()
      }
      const kernelSessionId = info?.kernelSessionId
      if (!kernelSessionId || typeof kernelSessionId !== 'string') {
        summary.failed++
        continue
      }
      if (kernelMirrorRegisteredIds.has(kernelSessionId)) {
        summary.skippedKnown++
        continue
      }
      try {
        const registered = await sessionService.registerKernelMirrorSession({
          kernelSessionId,
          ...(info.parentKernelSessionId ? { parentKernelSessionId: info.parentKernelSessionId } : {}),
          ...(info.parentCherrySessionId ? { parentCherrySessionId: info.parentCherrySessionId } : {}),
          ...(info.agent ? { agent: info.agent } : {}),
          ...(info.title ? { title: info.title } : {}),
          ...(info.workspaceRoot ? { workspaceRoot: info.workspaceRoot } : {}),
          ...(info.sessionKind ? { sessionKind: info.sessionKind } : {}),
          ...(info.forkParentSessionId ? { forkParentSessionId: info.forkParentSessionId } : {})
        })
        if (!registered) {
          summary.failed++
          continue
        }
        kernelMirrorRegisteredIds.add(kernelSessionId)
        if (registered.created) summary.created++
        else summary.skippedExisting++
      } catch (error) {
        summary.failed++
        logger.warn('kernel mirror gap heal: register failed', {
          kernelSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    if (summary.created > 0 || summary.failed > 0 || summary.truncated) {
      logger.info('kernel mirror gap heal done', summary)
    }
    emitKernelMirrorRegistryUpdated({
      source: 'heal',
      listed: summary.listed,
      created: summary.created,
      skipped: summary.skippedKnown + summary.skippedExisting,
      failed: summary.failed,
      truncated: summary.truncated
    })
    return summary
  })().finally(() => {
    if (kernelMirrorHealInflight === inflight) kernelMirrorHealInflight = null
  })
  kernelMirrorHealInflight = inflight
  return inflight
}

/**
 * 出生登记接线入口：GES tap（session.created/updated）+ 冷启动差集回填。
 * 回填触发锚（DK-1 甲+乙组合，2026-09-26）：
 *   甲）核就绪事件驱动再武装——deps.onKernelReady 触发一次单飞回填；
 *   乙）reconcileDelayMs 定时器 fail-closed 后指数退避重试（延迟 ×2 封顶 capMs，
 *       总尝试上限 maxAttempts 次；成功即收束；上限耗尽静默 fail-closed，
 *       甲路径仍在武装——核后拉起经 ensureReady 成功事件兜底）。
 * 重复调用先停旧接线（幂等防重）。
 */
export function startKernelMirrorRegistration(deps: KernelMirrorRegistrationDeps): { stop: () => void } {
  stopKernelMirrorRegistration()

  // f43 S5（2026-12-02）：冷启动差集回填移出启动关键路径——核就绪锚与定时器锚触发回填前
  // 统一 await 一次 memoized「首屏可交互 + 空闲」gate（生产 = createProductionInteractiveIdleGate）。
  // gate 失败即 fail-open（warn 后继续回填，数据不丢）。env DEFER_TO_IDLE=0 关闭 defer（消融/回滚）。
  const deferToIdle =
    typeof deps.waitForInteractiveIdle === 'function' &&
    process.env.EUREKA_KERNEL_MIRROR_DEFER_TO_IDLE !== '0'
  const waitForIdle = deferToIdle
    ? (() => {
        let memoized: Promise<void> | null = null
        return (): Promise<void> => {
          if (!memoized) {
            memoized = Promise.resolve()
              .then(() => deps.waitForInteractiveIdle!())
              .catch((error) => {
                logger.warn('kernel mirror reconcile: interactive idle gate failed (fail-open)', {
                  error: error instanceof Error ? error.message : String(error)
                })
              })
          }
          return memoized
        }
      })()
    : null
  const runReconcile = (): Promise<KernelMirrorReconcileResult | null> => {
    const run = (): Promise<KernelMirrorReconcileResult | null> =>
      runKernelMirrorReconcileOnce(deps.listKernelSessions)
    return waitForIdle ? waitForIdle().then(run) : run()
  }

  kernelMirrorUntap = globalEventStream.tap((event) => {
    void handleKernelMirrorBirthEvent(event, deps.fetchKernelSession).catch((error) => {
      logger.warn('kernel mirror birth handler error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
  })

  // DK-1 甲：核就绪事件 → 单飞回填（登记器幂等，重复触发安全；f43 S5 经 idle gate 延后）
  if (deps.onKernelReady) {
    kernelMirrorReadyUntap = deps.onKernelReady(() => {
      void runReconcile()
    })
  }

  // DK-1 乙：定时器 + fail-closed 指数退避重试（成功收束 / 上限封顶静默）
  const baseDelayMs = deps.reconcileDelayMs ?? DEFAULT_KERNEL_MIRROR_RECONCILE_DELAY_MS
  const maxAttempts = deps.reconcileMaxAttempts ?? DEFAULT_KERNEL_MIRROR_RECONCILE_MAX_ATTEMPTS
  const retryCapMs = deps.reconcileRetryCapMs ?? DEFAULT_KERNEL_MIRROR_RECONCILE_RETRY_CAP_MS
  const scheduleAttempt = (attempt: number, delayMs: number): void => {
    kernelMirrorReconcileTimer = setTimeout(() => {
      kernelMirrorReconcileTimer = null
      void runReconcile().then((result) => {
        if (result !== null) return // 成功收束（listed=0 亦是成功对账）
        if (attempt >= maxAttempts) {
          logger.warn('kernel mirror reconcile exhausted retries (fail-closed quiescent; kernel-ready re-arm still active)', {
            attempts: attempt
          })
          return
        }
        scheduleAttempt(attempt + 1, Math.min(delayMs * 2, retryCapMs))
      })
    }, delayMs)
    // 防定时器钉住进程退出（vitest/关停路径）
    ;(kernelMirrorReconcileTimer as { unref?: () => void }).unref?.()
  }
  scheduleAttempt(1, baseDelayMs)

  // R17 K2：缺口自愈低频心跳（单飞/退避/封顶见 runKernelMirrorGapHealOnce；unref 不持进程）。
  // deps 落位供 GES 重连边沿触发（onKernelStreamConnectionChange connected=true → 单发）。
  kernelMirrorHealDeps = deps
  const healIntervalMs = deps.healIntervalMs ?? KERNEL_MIRROR_HEAL_INTERVAL_MS
  if (healIntervalMs > 0) {
    kernelMirrorHealTimer = setInterval(() => {
      void runKernelMirrorGapHealOnce(deps.listKernelSessions).catch((error) => {
        logger.warn('kernel mirror gap heal trigger error', {
          error: error instanceof Error ? error.message : String(error)
        })
      })
    }, healIntervalMs)
    ;(kernelMirrorHealTimer as { unref?: () => void }).unref?.()
  }

  logger.info('kernel mirror registration started', {
    reconcileDelayMs: baseDelayMs,
    reconcileMaxAttempts: maxAttempts,
    reconcileRetryCapMs: retryCapMs,
    kernelReadyRearm: !!deps.onKernelReady,
    healIntervalMs,
    deferToIdle
  })
  return { stop: stopKernelMirrorRegistration }
}

// ---- T9-C.2 B2（2026-09-27，变更档 20260927_模块0_普通子会话通路融合落地.md）：
// 委派呈现回填器（差集兜底——A2 桥侧合成器主路的事件丢失窗补呈现）---------------
// 三锚触发（复用 D1 双件套骨架）：冷启动定时器 + 核就绪（DK-1 甲同锚）+ GES 重连
// 边沿（isConnected false→true 轻量内存布尔采样，非网络轮询——D-B7-A watchdog
// setInterval 先例同型）。唯一真相源 = 核 parentID 树（[V] 裁决口径）；与 A2 主路
// 防重复：幂等键 = childKernelSessionId（sessionRelay.bridgedChildren）+ 渲染层
// ref 确定性配对去重双层。父 relay 缺席（父会话未激活）→ 跳过加块（委派区条目由
// D1 登记保证在场——B 案未决点 1 轻量口径，OB-18 同族边界）。
// 呈现差集判据与 A2 合成器同源：title 带 task.ts:159 签名 ` (@X subagent)`
// （治理桥 spawn 的核默认 title「Child session - <ISO>」无签名 → 跳过，防与
// 治理链双发）；agent∈治理三族但 title 带签名（经核 task 拉起）→ 照常回填。

/** B2 差集判定：核 session 记录是否为 task 工具拉起的子会话（title 签名 + parentID）。 */
const TASK_TITLE_SIGNATURE = /\(@\S+ subagent\)\s*$/

export interface DelegationBackfillDeps {
  /** 核全量会话源（生产 = listKernelSessionsFromKernel，D1 同源直连，经 requireKernelMirrorBaseUrl() fail-closed）。 */
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>
  /**
   * R17 K1 / D2：热扫专用轻量源（生产 = listKernelSessionsHotFromKernel，单请求首屏 + 增量）。
   * `sinceMs` 提供时仅拉 `time_updated >= sinceMs` 的增量（`start` 下界）；缺省回退
   * listKernelSessions（旧行为）。防全量分页源被热扫节拍消费放大（§4.16）。
   */
  listKernelSessionsHot?: (sinceMs?: number) => Promise<KernelMirrorSessionInfo[]>
  /** 冷启动回填延迟（默认 20s——与 D1 冷启动同窗；测试注入小值控制触发）。 */
  backfillDelayMs?: number
  /** 核就绪事件源（DK-1 甲同锚；触发一次差集）。 */
  onKernelReady?: (listener: () => void) => () => void
  /**
   * GES 重连探测（生产缺省 = () => globalEventStream.isConnected；false→true
   * 边沿触发一次差集）。依赖注入供测试驱动（测试环境 GES 永不建连）。
   * 轮询间隔 reconnectPollMs 默认 5s——GES RECONNECT_DELAY_MS=1s + watchdog
   * 周期同量级，5s 采样足以捕捉边沿（零网络，内存布尔读取）。
   */
  reconnectProbe?: () => boolean
  /** GES 重连边沿采样间隔（默认 5000ms）。 */
  reconnectPollMs?: number
  /**
   * f43 启动阻塞 1（2026-12-02，变更档 20261202_模块0_f43终局启动阻塞修复与干净统计.md）：
   * 「交互就绪」gate——三锚（冷启动定时器 / 核就绪 / GES 重连边沿）触发回填前统一
   * await 一次（memoized）。缺省注入 = 原即时行为；reject/throw = fail-open（warn 后继续
   * 回填，功能不丢）。热扫路径（ensureDelegationHotWatch / 直接 runDelegationBackfillOnce）
   * 不经此 gate。
   */
  waitForInteractiveIdle?: () => Promise<void>
}

export interface DelegationBackfillResult {
  listed: number
  backfilled: number
  skippedRoot: number
  skippedBridged: number
  skippedGovernance: number
  skippedNoParent: number
  failed: number
}

let delegationBackfillTimer: ReturnType<typeof setTimeout> | null = null
let delegationBackfillReadyUntap: (() => void) | null = null
let delegationBackfillPollTimer: ReturnType<typeof setInterval> | null = null
let delegationBackfillInflight: Promise<DelegationBackfillResult | null> | null = null
/** 回填器自有正向缓存（回填成功即置位——与 bridgedChildren 双判定，防桥置位
 * 时序窗内重复回填；kernelMirrorRegisteredIds 同款模式）。 */
const delegationBackfilledIds = new Set<string>()

const DEFAULT_DELEGATION_BACKFILL_DELAY_MS = 20_000
const DEFAULT_DELEGATION_RECONNECT_POLL_MS = 5000

/** madoka 开关单一配置点（与桥侧 u0_task_subagent_synthesizer 读同一 env 名）。 */
function delegationPresentationEnabled(): boolean {
  const raw = (process.env.EUREKA_SUBAGENT_DELEGATION ?? '').trim().toLowerCase()
  if (!raw) return true
  return !['0', 'false', 'off', 'no'].includes(raw)
}

/** 单飞执行回填差集（并发触发只跑一份；fail-closed 返回 null 不上抛；单测可测面）。
 *
 * F19 R4c（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md）：
 * - 父解析升级**全链**（resolveParentRelay：sessions ∪ childRelays ∪ kernelToCherry）——
 *   修前 getRelay 只查主会话 sessions 表 ? 孙辈（父为子会话）结构性 skippedNoParent；
 * - 登记后补 registerChildRelay（子会话常驻订阅）——孙链可续（与 handleSubagentStart 同构）；
 * - `options.hot`（turn 活跃期热扫）：父有活跃 turn ? 接缝判定（`isRestoredSubagentStart`，
 *   历史帧保持 restored=true）+ 经 turn 发射器下发（与 turn 流同 assistant 消息；延迟到达的
 *   live 帧由逐消息幂等吸收）；无发射器 ? 既有 bus + dirty 路径（冷启动语义恒等）。 */
export function runDelegationBackfillOnce(
  listKernelSessions: () => Promise<KernelMirrorSessionInfo[]>,
  options?: { hot?: boolean }
): Promise<DelegationBackfillResult | null> {
  if (delegationBackfillInflight) return delegationBackfillInflight
  const inflight: Promise<DelegationBackfillResult | null> = (async () => {
    let listed: KernelMirrorSessionInfo[]
    try {
      const result = await listKernelSessions()
      if (!Array.isArray(result)) throw new Error('kernel session list payload is not an array')
      listed = result
    } catch (error) {
      logger.warn('delegation backfill: list source unreachable (fail-closed, no writes)', {
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }
    const summary: DelegationBackfillResult = {
      listed: listed.length,
      backfilled: 0,
      skippedRoot: 0,
      skippedBridged: 0,
      skippedGovernance: 0,
      skippedNoParent: 0,
      failed: 0
    }
    for (const info of listed) {
      const kernelSessionId = info?.kernelSessionId
      if (!kernelSessionId || typeof kernelSessionId !== 'string') {
        summary.failed++
        continue
      }
      const parentKernelSessionId = info.parentKernelSessionId
      const title = info.title ?? ''
      if (!parentKernelSessionId) {
        summary.skippedRoot++
        continue // 根会话
      }
      if (!TASK_TITLE_SIGNATURE.test(title)) {
        // 治理桥 spawn（核默认 title）与无签名子会话：呈现归 A2 合成/治理链
        summary.skippedGovernance++
        continue
      }
      if (sessionRelay.hasBridgedChild(kernelSessionId) || delegationBackfilledIds.has(kernelSessionId)) {
        summary.skippedBridged++
        continue
      }
      const relay = sessionRelay.resolveParentRelay(parentKernelSessionId)
      if (!relay) {
        // 父未激活（relay 缺席）：登记由 D1 保证（OB-18 轻量口径），不加块
        summary.skippedNoParent++
        continue
      }
      try {
        // 等价 handleSubagentStart(relay) 链：task 参数化登记 + 流桥 + F3 具现块
        const registered = await sessionService.registerChildSession(
          relay.cherryId,
          kernelSessionId,
          info.agent ?? 'subagent',
          { kind: 'task', taskSummary: title, dispatchedAt: new Date().toISOString() }
        )
        if (!registered) {
          summary.failed++
          continue
        }
        sessionRelay.startChildStreamBridge(kernelSessionId, registered, relay.agentId)
        // E55 全链递归（F19 R4c 补链）：登记后注册子会话常驻订阅 ? 孙会话（任意 depth）
        // 后续 subagent-start 可被本子 relay 消费（与 handleSubagentStart 路径同构；幂等）。
        sessionRelay.registerChildRelay(kernelSessionId, registered, relay.agentId, relay.cherryId)
        // F19 R4c：热扫 + 父 turn 活跃 ? 接缝判定 + 发射器路由
        let restored = true
        const emitter = options?.hot
          ? (sessionRelay.getTurnEmitter(parentKernelSessionId) as ((chunk: unknown) => void) | null)
          : null
        if (emitter) {
          const parentTurnStart = sessionRelay.getTurnStartMs(parentKernelSessionId)
          // F20 批4 P3（主档 §三）：turnStart 缺失 ? fail-closed toward live（restored=false，
          // 与 isRestoredSubagentStart 注释「fail-closed toward live」同向）——原缺省 true 把
          // 活体误判历史重放 ? 渲染层诞生即 UNKNOWN（P0 栖息面）；真历史重放的残块由渲染层
          // T1/T2 既有判据兜底。
          restored =
            typeof parentTurnStart === 'number'
              ? await isRestoredSubagentStart(fetchKernelSessionFromKernel, kernelSessionId, parentTurnStart)
              : false
        }
        const rawFrame = {
          type: 'raw',
          rawValue: {
            type: 'subagent-start',
            subagent: { name: info.agent || 'subagent', kind: 'task' },
            ref: `task_${kernelSessionId}`,
            childSessionId: registered,
            childKernelSessionId: kernelSessionId,
            parentSessionId: relay.cherryId,
            task: title,
            // E51-c 三批（C22 红证）：backfill 语义 = 「非本 turn 的差集呈现回填」——
            // 凡本投递点产出的 subagent-start 一律 restored=true（历史已存在委派的
            // 补呈现，无「本 turn 实时 spawn」凭证；无须对照时间锚）。渲染层据此
            // 诞生即终态（F19 批次2 Task 2 起 = 显式第三态 UNKNOWN「历史重放·未判定」，
            // 非 FAILED——假失败病灶修正，E51-c 三要素不变）+ persist 落库（fresh 残块
            // 锁在投递缝闭合）；核态对账命中后第三态被真实终态覆盖（C4）。
            // F19 R4c：热扫路径按同一接缝判定给出 restored（本 turn spawn ? false = live）。
            // 变更档：20261005_模块0_F19E1委派误显第三态.md
            restored
          }
        } as unknown as TextStreamPart<Record<string, any>>
        if (emitter) {
          emitter(rawFrame)
        } else {
          sessionStreamBus.publish(relay.cherryId, {
            sessionId: relay.cherryId,
            agentId: relay.agentId,
            type: 'chunk',
            chunk: rawFrame
          })
          if (!sessionStreamBus.hasSubscribers(relay.cherryId) && !sessionRelay.isDirty(relay.cherryId)) {
            sessionRelay.markDirty(relay.cherryId)
          }
        }
        delegationBackfilledIds.add(kernelSessionId)
        summary.backfilled++
      } catch (error) {
        summary.failed++
        logger.warn('delegation backfill: child backfill failed', {
          kernelSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    // 热扫空转零输出（1s 节拍不刷日志）；有回填或冷启动路径照常记录
    if (!options?.hot || summary.backfilled > 0 || summary.failed > 0) {
      logger.info('delegation presentation backfill done', summary)
    }
    return summary
  })().finally(() => {
    if (delegationBackfillInflight === inflight) delegationBackfillInflight = null
  })
  delegationBackfillInflight = inflight
  return inflight
}

/** 导出单测可测面注记：runDelegationBackfillOnce 直接 export（G-1 主动触发路径）。 */

/**
 * f43 启动阻塞 1（2026-12-02）：生产「交互就绪」gate。
 *
 * 委派呈现回填移出冷启动关键路径——三锚触发前先 await 本 gate：等 app ready +
 * 主窗口 did-finish-load + 空闲余量。本文件保持零 electron 静态 import（app 经动态
 * import）。代码级兜底时限（overallTimeoutMs）到点即放行；任何异常一律放行
 * （fail-open，回填功能不丢）。
 */
async function createProductionInteractiveIdleGate(): Promise<void> {
  // 兜底时限必须是「安全阀」而非主信号：主信号 = 主窗口 did-finish-load（渲染层模块图求值
  // 完成后触发，预热态≈31–39s、冷启≈44s）。首锚 onKernelReady 可能在 ~3–4s 就启动本 gate，
  // 若兜底过短（如 15s）会在首屏可交互前提前放行，等于没移出关键路径。故取 120s：
  // 正常由 did-finish-load 主导，只有窗口/加载异常时才由兜底放行（fail-open 不阻塞启动）。
  const overallTimeoutMs = 120_000
  const idleMarginMs = 1_500
  const pollStepMs = 100
  const deadline = Date.now() + overallTimeoutMs
  const unrefDelay = (ms: number): Promise<void> =>
    new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, Math.max(0, ms))
      ;(timer as { unref?: () => void }).unref?.()
    })
  try {
    const { app } = await import('electron')
    // app ready（有界：超时即视为可继续）
    await Promise.race([app.whenReady(), unrefDelay(deadline - Date.now())])
    // 主窗口出现 + 主框架加载完成（出现前轮询；有界）
    while (Date.now() < deadline) {
      const { windowService } = await import('../../WindowService')
      const win = windowService.getMainWindow()
      if (win && !win.isDestroyed()) {
        const wc = win.webContents
        if (!wc) break
        const stillLoading = typeof wc.isLoadingMainFrame === 'function' && wc.isLoadingMainFrame()
        if (stillLoading) {
          await new Promise<void>((resolve) => {
            let settled = false
            const finish = () => {
              if (settled) return
              settled = true
              wc.removeListener('did-finish-load', finish)
              clearTimeout(timer)
              resolve()
            }
            const timer = setTimeout(finish, Math.max(0, deadline - Date.now()))
            ;(timer as { unref?: () => void }).unref?.()
            wc.once('did-finish-load', finish)
          })
        }
        break
      }
      await unrefDelay(Math.min(pollStepMs, deadline - Date.now()))
    }
    // 空闲余量：让首屏交互先落定（仍受 deadline 约束）
    await unrefDelay(Math.min(idleMarginMs, deadline - Date.now()))
  } catch (error) {
    logger.warn('delegation backfill: interactive idle gate failed (fail-open)', {
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

/**
 * B2 回填接线入口（幂等；重复调用先停旧接线——与 startKernelMirrorRegistration
 * 同款纪律）。madoka 开关关（EUREKA_SUBAGENT_DELEGATION）→ 返 null 零挂锚
 * （关 eureka = A2 桥侧零合成 + B2 cherry 侧零回填，呈现能力整体消失）。
 */
export function startDelegationPresentationBackfill(
  deps: DelegationBackfillDeps
): { stop: () => void } | null {
  stopDelegationPresentationBackfill()
  if (!delegationPresentationEnabled()) {
    logger.info('delegation presentation backfill disabled (EUREKA_SUBAGENT_DELEGATION off)')
    return null
  }
  // F19 R4c：热扫 deps 落位（subscribeTurn 的 ensureDelegationHotWatch() 无参调用取用）
  delegationHotWatchDeps = deps
  // f43 启动阻塞 1：交互就绪 gate（memoized——三锚共享同一等待；缺省注入 = 原即时行为）。
  // gate reject/throw ? warn 后放行（fail-open，回填功能不丢）。
  const waitForIdle = deps.waitForInteractiveIdle
    ? (() => {
        let memoized: Promise<void> | null = null
        return (): Promise<void> => {
          if (!memoized) {
            memoized = Promise.resolve()
              .then(() => deps.waitForInteractiveIdle!())
              .catch((error) => {
                logger.warn('delegation backfill: interactive idle gate failed (fail-open)', {
                  error: error instanceof Error ? error.message : String(error)
                })
              })
          }
          return memoized
        }
      })()
    : null
  const backfill = () => {
    void (async () => {
      if (waitForIdle) await waitForIdle()
      await runDelegationBackfillOnce(deps.listKernelSessions)
    })().catch((error) => {
      logger.warn('delegation backfill trigger error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
  }

  // 锚① 冷启动定时器
  delegationBackfillTimer = setTimeout(backfill, deps.backfillDelayMs ?? DEFAULT_DELEGATION_BACKFILL_DELAY_MS)
  ;(delegationBackfillTimer as { unref?: () => void }).unref?.()

  // 锚② 核就绪（DK-1 甲同锚）
  if (deps.onKernelReady) {
    delegationBackfillReadyUntap = deps.onKernelReady(backfill)
  }

  // 锚③ GES 重连边沿（false→true 边沿触发；probe 缺省读 isConnected）
  const pollMs = deps.reconnectPollMs ?? DEFAULT_DELEGATION_RECONNECT_POLL_MS
  const probe = deps.reconnectProbe ?? (() => globalEventStream.isConnected)
  let wasConnected = probe()
  delegationBackfillPollTimer = setInterval(() => {
    const nowConnected = probe()
    if (!wasConnected && nowConnected) backfill()
    wasConnected = nowConnected
  }, pollMs)
  ;(delegationBackfillPollTimer as { unref?: () => void }).unref?.()

  logger.info('delegation presentation backfill started', {
    backfillDelayMs: deps.backfillDelayMs ?? DEFAULT_DELEGATION_BACKFILL_DELAY_MS,
    reconnectPollMs: pollMs,
    kernelReadyAnchor: !!deps.onKernelReady
  })
  return { stop: stopDelegationPresentationBackfill }
}

/** 停止回填接线（幂等；测试隔离与关停路径用）。 */
export function stopDelegationPresentationBackfill(): void {
  if (delegationBackfillTimer) {
    clearTimeout(delegationBackfillTimer)
    delegationBackfillTimer = null
  }
  if (delegationBackfillReadyUntap) {
    delegationBackfillReadyUntap()
    delegationBackfillReadyUntap = null
  }
  if (delegationBackfillPollTimer) {
    clearInterval(delegationBackfillPollTimer)
    delegationBackfillPollTimer = null
  }
  stopDelegationHotWatch()
  delegationHotWatchDeps = null
}

// ---- D2（W4-01，2026-11-26）：热扫改「事件驱动 + 增量」；1Hz 固定轮询移除 ------------------
// 背景：F19 R4c 原以 1000ms setInterval 直连核 GET /session 覆盖「事件投递腿淤塞 ~11.6s」窗口
// （e8nest live 实证：核 created 16:41:32.610 → cherry 送达 16:41:44.174）。该固定 1Hz 轮询在
// 活跃 turn 稳态下恒发 1 req/s（200 行首屏整表重拉），即使无新子会话 —— D2 以此为病灶。
//
// 新形态（保持 F19 R4c 覆盖语义，不回归投递淤塞）：
//   · 事件驱动主路：GES tap 观察 `session.created`（新子会话信号）? 立即触发一次热扫；
//   · 低频安全扫兜底：`DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS`（默认 5s，env 可覆写）固定节拍，
//     仅兜住漏收/淤塞窗口；节拍远低于原 1s，且仅在活跃 turn 存在时运行（无活跃 turn ? 自停/不武装）。
//   · 增量：首屏（无 `start`）拉 200 行后以 `time_updated` 游标推进，后续仅请求 `start=<cursor>`
//     增量（核 v2 `/api/session` `start` = time_updated 下界；旧路由 `/session` 同义），不再整表重拉。
// 幂等原语不变：runDelegationBackfillOnce 单飞 + registerChildSession 查重 + delegationBackfilledIds
// ? 保 D1 口径（K2C=0）与 R2 禁降级终序。
const DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_DELEGATION_HOT_SAFETY_MS,
  5000
)
/** R-10（2026-11-26）：事件静默触发阈值——无任何事件持续超过该值即触发一次安全扫。
 *  默认 2000ms（≤2s SLA）；0/off ? 关闭静默触发（仅保留兜底上限）。 */
const DELEGATION_HOT_SILENCE_SWEEP_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_DELEGATION_HOT_SILENCE_MS,
  2000
)

let delegationHotWatchDeps: DelegationBackfillDeps | null = null
let delegationHotWatchSource: DelegationBackfillDeps | null = null
let delegationHotWatchTimer: ReturnType<typeof setTimeout> | null = null
let delegationHotWatchUntap: (() => void) | null = null
/** 增量游标（毫秒，`time_updated` 下界）：null ? 首屏（无 start）；否则下一拍仅拉 `start=cursor`。 */
let delegationHotSinceMs: number | null = null
/** R-10：静默触发的下一 due 时刻（任意事件重置为 now+silence）。 */
let delegationHotNextSilenceDue = Number.POSITIVE_INFINITY
/** R-10：低频兜底上限的下一 due 时刻（不受事件重置；默认 5s 强制一拍）。 */
let delegationHotNextCeilingDue = Number.POSITIVE_INFINITY

/** 执行一次热扫（事件驱动 + 安全扫共用；单飞由 runDelegationBackfillOnce 保证）。
 *
 * 游标推进 = 覆盖区间 [prevCursor, nowAtSweepStart) 后前移（无缝隙、不重拉）；仅增量源且成功
 * （result !== null）时推进——源不可达（fail-closed 返回 null）时保持游标，下一拍重试该区间。 */
function runDelegationHotSweep(source: DelegationBackfillDeps): void {
  if (sessionRelay.listActiveKernelSessionIds().length === 0) {
    stopDelegationHotWatch()
    return
  }
  const sinceMs = delegationHotSinceMs
  const nextSinceMs = Date.now()
  const incremental = typeof source.listKernelSessionsHot === 'function'
  const lister = incremental
    ? () => source.listKernelSessionsHot!(sinceMs ?? undefined)
    : source.listKernelSessions
  void runDelegationBackfillOnce(lister, { hot: true })
    .then((result) => {
      if (result !== null && incremental) delegationHotSinceMs = nextSinceMs
    })
    .catch((error) => {
      logger.warn('delegation hot watch sweep error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
}

/** R-10：清理单计时器（幂等）。 */
function clearDelegationHotTimer(): void {
  if (delegationHotWatchTimer) {
    clearTimeout(delegationHotWatchTimer)
    delegationHotWatchTimer = null
  }
}

/** R-10：按「静默 due / 兜底上限 due」中较早者重排单计时器（无固定节拍轮询）。 */
function scheduleDelegationHotSafetyCheck(): void {
  clearDelegationHotTimer()
  if (delegationHotWatchSource === null) return
  const due = Math.min(delegationHotNextSilenceDue, delegationHotNextCeilingDue)
  if (!Number.isFinite(due)) return
  delegationHotWatchTimer = setTimeout(onDelegationHotSafetyDue, Math.max(0, due - Date.now()))
  ;(delegationHotWatchTimer as { unref?: () => void }).unref?.()
}

/** R-10：计时器到期——静默到期或兜底上限到期即触发一次热扫（合并为一拍；单飞防叠加）。 */
function onDelegationHotSafetyDue(): void {
  delegationHotWatchTimer = null
  const source = delegationHotWatchSource
  if (source === null) return
  const now = Date.now()
  let shouldSweep = false
  if (now >= delegationHotNextSilenceDue) {
    delegationHotNextSilenceDue = DELEGATION_HOT_SILENCE_SWEEP_MS > 0 ? now + DELEGATION_HOT_SILENCE_SWEEP_MS : Number.POSITIVE_INFINITY
    shouldSweep = true
  }
  if (now >= delegationHotNextCeilingDue) {
    delegationHotNextCeilingDue =
      DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS > 0
        ? now + DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS
        : Number.POSITIVE_INFINITY
    shouldSweep = true
  }
  if (shouldSweep) runDelegationHotSweep(source)
  // runDelegationHotSweep 在无活跃 turn 时 stopDelegationHotWatch（source 置 null）? 不再重排。
  if (delegationHotWatchSource === source) scheduleDelegationHotSafetyCheck()
}

/** R-10：事件观察——任意事件重置静默期（投递腿仍活）；session.created 立即增量热扫。 */
function onDelegationHotWatchEvent(event: unknown): void {
  if (delegationHotWatchSource !== null) {
    delegationHotNextSilenceDue =
      DELEGATION_HOT_SILENCE_SWEEP_MS > 0 ? Date.now() + DELEGATION_HOT_SILENCE_SWEEP_MS : Number.POSITIVE_INFINITY
    scheduleDelegationHotSafetyCheck()
  }
  if ((event as { type?: unknown } | null)?.type !== 'session.created') return
  const active = delegationHotWatchSource
  if (active) runDelegationHotSweep(active)
}

/**
 * 确保热扫在跑的接线入口（幂等）。
 *
 * - 生产：subscribeTurn 在登记活动 turn 后调用（无参 = 取 startDelegationPresentationBackfill
 *   落位的 deps）；deps 未接线（madoka 关/未启动）? 零动作。
 * - 测试：显式传 deps 驱动（VITEST 无参守卫=零自动接线，与回填器自动接线守卫同款）。
 * - 事件驱动：注册 GES tap 观察 `session.created`（新子会话）? 触发一次增量热扫；stop 时注销。
 * - R-10 静默触发：无任何事件超过 `DELEGATION_HOT_SILENCE_SWEEP_MS`（默认 2s）? 触发一次热扫
 *   （异常/淤塞窗口的 ≤2s 检出保证）；`DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS`（默认 5s）为
 *   低频兜底上限（事件洪泛重置静默期时仍每 5s 强制一拍）。无活跃 turn ? 自停；`unref` 不持进程。
 */
export function ensureDelegationHotWatch(deps?: DelegationBackfillDeps): void {
  if (!deps && process.env.VITEST) return
  const source = deps ?? delegationHotWatchDeps
  if (!source) return
  if (!delegationPresentationEnabled()) return
  if (delegationHotWatchSource) {
    delegationHotWatchSource = source
    return
  }
  delegationHotWatchSource = source
  delegationHotSinceMs = null // 新 turn 窗口：首拍走首屏，其后增量
  const now = Date.now()
  delegationHotNextSilenceDue =
    DELEGATION_HOT_SILENCE_SWEEP_MS > 0 ? now + DELEGATION_HOT_SILENCE_SWEEP_MS : Number.POSITIVE_INFINITY
  delegationHotNextCeilingDue =
    DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS > 0 ? now + DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS : Number.POSITIVE_INFINITY
  // 事件驱动主路 + 静默期重置：注册 GES tap。
  delegationHotWatchUntap = globalEventStream.tap((event) => onDelegationHotWatchEvent(event))
  scheduleDelegationHotSafetyCheck()
  logger.info('delegation hot watch started', {
    mode: 'event-driven+silence-triggered-safety',
    silenceIntervalMs: DELEGATION_HOT_SILENCE_SWEEP_MS,
    safetyCeilingMs: DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS
  })
}

/** 停止热扫（幂等；关停/测试隔离用）。 */
export function stopDelegationHotWatch(): void {
  clearDelegationHotTimer()
  if (delegationHotWatchUntap) {
    delegationHotWatchUntap()
    delegationHotWatchUntap = null
  }
  delegationHotWatchSource = null
  delegationHotSinceMs = null
  delegationHotNextSilenceDue = Number.POSITIVE_INFINITY
  delegationHotNextCeilingDue = Number.POSITIVE_INFINITY
}

// ---- F19 R4a（2026-10-06）：订阅即补产（视图打开 → 该层直接子 restored 帧） -------------------
// 病理（e8nest）：L2 的 subagent-start 帧发至 L1 频道时无人观看 ? bus 丢帧（仅置 dirty）；
// 快照回填只含核消息（SUBAGENT 块为桥接合成事件不在核历史）? L2 块结构性缺席。补产 = 视图
// 订阅建立时按 sessions 表直接子行重发 restored 帧（渲染层逐会话作用域幂等吸收重复；
// C4 核态对账 + E2 task 核态分流收口终态）——「每层视图呈现自己发起的直接子委派块」。
/**
 * 补产某会话视图的**直接子**委派块（restored 帧；主视图/子视图统一，逐层同构）。
 * 幂等语义在渲染层（restored 帧逐会话作用域检查）+ 每帧 C3 落库；本函数每次调用
 * 按 DB 行重发（数量有界 = 直接子数），fail-soft（DB 异常 ? 0，不炸视图）。
 */
// ---- F20 批4 刀1①（2026-10-13）：restore 帧权威状态戳 ----------------------------------
// 根因主档 20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 B0：restored 帧无 status 字段
// ? 渲染层块**诞生即 UNKNOWN**（出生即栖息，修正侧 K=0）。帧契约（§五-2 冻结，进程内类型
// 非 public/）：载荷可选 status ∈ 'running'|'succeeded'|'failed'，缺省不发 = 现行为。
// 渲染层消费由 Track R 并行实施（本层只产不消费，接口语义单向）。
type RestoreFrameStatus = 'running' | 'succeeded' | 'failed'

/**
 * F20 批4 刀1①：restored 帧发帧前权威态解析（三序，全部进程内/已缓存，零新增重 IPC）：
 * ① kernel busy mirror（GES push 喂养进程内表）含子 kernel id ? 'running'（与
 *   probeKernelBusyNearRealTime 快路径同权威判据——ready + seed 龄内；不触发 HTTP 回退）；
 * ② mirror 未含 ? 父 task part 权威（复用批3 D-1 settleFromParentTaskPart 15s TTL +
 *   同窗单飞链）：pending/running ? 'running' / completed ? 'succeeded' / error ?
 *   'failed' / 出生宽限窗内无证据 ? 'running'（出生路径正收益）；
 * ③ 不可达/无映射/超宽限窗无证据 ? null（不发 status——fail-closed 现行为，不虚构）。
 */
async function resolveRestoreFrameStatus(
  childCherryId: string,
  childKernelId: string
): Promise<RestoreFrameStatus | null> {
  if (!childCherryId || !childKernelId) return null // kernel id 缺失 ? 结构性无权威源 ? ③
  if (
    STOP_BUSY_PUSH_ENABLED &&
    kernelBusyMirror.ready &&
    Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS &&
    kernelBusyMirror.busy.has(childKernelId)
  ) {
    return 'running'
  }
  try {
    const settled = await settleFromParentTaskPart(childCherryId, childKernelId)
    if (settled?.ok) {
      if (settled.status === 'running') return 'running'
      if (settled.status === 'succeeded') return 'succeeded'
      if (settled.status === 'failed') return 'failed'
    }
  } catch {
    // fail-closed：解析异常不虚构态（③ 缺省不发）
  }
  return null
}

/** W1b 收口 R-5：restore `/state` 探针并发上限（防直接子很多时 N 并发 × 5s 超时）。 */
const RESTORE_STATE_PROBE_CONCURRENCY = 3
/** 加固 M02：探针全局在途计数与等待队列（跨 restore 调用共享，保证全局在途 ≤ 上限）。 */
let restoreStateProbeActive = 0
const restoreStateProbeWaiters: Array<() => void> = []

function acquireRestoreStateProbeSlot(): Promise<void> {
  if (restoreStateProbeActive < RESTORE_STATE_PROBE_CONCURRENCY) {
    restoreStateProbeActive += 1
    return Promise.resolve()
  }
  return new Promise<void>((resolve) => {
    restoreStateProbeWaiters.push(() => {
      restoreStateProbeActive += 1
      resolve()
    })
  })
}

function releaseRestoreStateProbeSlot(): void {
  restoreStateProbeActive = Math.max(0, restoreStateProbeActive - 1)
  const next = restoreStateProbeWaiters.shift()
  if (next) next()
}

/** 有界并发执行 restore `/state` 探针（失败软化；不改变 restored 帧顺序/发射时点；跨调用全局有界）。 */
async function runRestoreStateProbes(tasks: Array<() => Promise<void>>): Promise<void> {
  await Promise.all(
    tasks.map(async (task) => {
      if (!task) return
      await acquireRestoreStateProbeSlot()
      try {
        await task()
      } catch {
        // 探针自身已 catch；此处仅兜底，绝不阻断其余队列。
      } finally {
        releaseRestoreStateProbeSlot()
      }
    })
  )
}

/**
 * W1b：restore 登记后异步探子核 `/state`；若 running 则补发一次 resumed 帧（失败软化、不阻塞恢复）。
 * 注：仅以核 `/state` running 为判据（失败时绝不据陈旧内存快照伪造 resumed）。
 */
async function probeRestoredChildRunningResumed(
  childCherryId: string,
  childKernelId: string,
  parentCherryId: string,
  agentId: string
): Promise<void> {
  const observationSeqAtStart = sessionRelay.getChildTerminalObservationSeq(childCherryId)
  try {
    const view = await getKernelSessionState(childKernelId)
    const axes = canonicalAxesOfView(view)
    const state = asString(view.state).trim().toLowerCase()
    const lifecycle = axes.lifecycle ?? asString(view.lifecycle).trim().toLowerCase()
    if (!(state === 'running' || state === 'busy' || lifecycle === 'running')) return
    // 加固 M03：探针在途期间若已观测到 terminal 证据（任意 reason），迟到的 running 响应视为过期丢弃
    if (sessionRelay.getChildTerminalObservationSeq(childCherryId) !== observationSeqAtStart) return
    // 加固 M04：终态子会话的 restore 未同步 attach 流桥；若核 /state 确为 running（新 run 证据）则补建桥
    const coordState = childSessionCoordinator.getStatus(childKernelId).state
    if (coordState === 'succeeded' || coordState === 'failed' || coordState === 'cancelled' || coordState === 'unknown') {
      try {
        sessionRelay.startChildStreamBridge(childKernelId, childCherryId, agentId)
      } catch {
        // 桥重建失败软化：不阻断 resumed 广播（下次事件/恢复再收敛）
      }
    }
    sessionRelay.publishChildRunResumedForRunning({
      childCherryId,
      childKernelSessionId: childKernelId,
      parentCherryId,
      agentId,
      runId: runIdOfKernelStateView(view)
    })
  } catch (error) {
    logger.debug('W1b restore child /state probe failed (soft, resume frame skipped)', {
      childCherryId,
      childKernelId,
      error: error instanceof Error ? error.message : String(error)
    })
  }
}

export async function restoreDelegationBlocksForView(cherrySessionId: string): Promise<number> {
  if (!cherrySessionId || !delegationPresentationEnabled()) return 0
  let rows: Awaited<ReturnType<typeof sessionService.listChildSessions>> = []
  try {
    rows = await sessionService.listChildSessions(cherrySessionId)
  } catch (error) {
    logger.warn('F19 R4a: restore list children failed (fail-soft, no frames)', {
      cherrySessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return 0
  }
  if (!Array.isArray(rows) || rows.length === 0) return 0
  const agentId = sessionRelay.findByCherryId(cherrySessionId)?.agentId ?? 'eureka'
  // F20 批4 刀1①：行级解析并发（共享 mirror 读 + 父消息 TTL/单飞缓存，延迟 = max 非 Σ）；
  // 发帧保持原行序 + fire-and-forget 语义与渲染层逐会话幂等去重不变。
  const stamped = await Promise.all(
    rows.map(async (row) => {
      const childCherryId = asString((row as { id?: unknown })?.id)
      const childKernelId = asString((row as { agent_session_id?: unknown }).agent_session_id)
      return {
        childCherryId,
        childKernelId,
        source: asString((row as { source?: unknown }).source),
        name: asString((row as { name?: unknown }).name),
        governanceType: asString((row as { governance_type?: unknown }).governance_type),
        status: await resolveRestoreFrameStatus(childCherryId, childKernelId).catch(() => null)
      }
    })
  )
  let emitted = 0
  const probeTasks: Array<() => Promise<void>> = []
  for (const { childCherryId, childKernelId, source, name, governanceType, status } of stamped) {
    if (!childCherryId) continue
    const isTask = source === 'delegation'
    sessionStreamBus.publish(cherrySessionId, {
      sessionId: cherrySessionId,
      agentId,
      type: 'chunk',
      chunk: {
        type: 'raw',
        rawValue: {
          type: 'subagent-start',
          subagent: {
            name: name || governanceType || 'subagent',
            kind: isTask ? 'task' : 'governance',
            ...(governanceType ? { governance_type: governanceType } : {})
          },
          ref: `task_${childKernelId || childCherryId}`,
          childSessionId: childCherryId,
          ...(childKernelId ? { childKernelSessionId: childKernelId } : {}),
          parentSessionId: cherrySessionId,
          task: name,
          ...(status ? { status } : {}),
          restored: true
        }
      } as unknown as TextStreamPart<Record<string, any>>
    })
    emitted++
    // W1b：为直接子登记子会话常驻 relay + 流桥（restore 不重建 → 复活后无帧）；幂等。
    // 只追加登记与可选 resumed，restored 帧输出语义/顺序不变。
    if (childKernelId) {
      try {
        sessionRelay.registerChildRelay(childKernelId, childCherryId, agentId, cherrySessionId)
        // 加固 M04：已终态子会话不无条件 re-attach（防 beginRun 清终态墓碑 + 僵尸订阅）；
        // 核 /state running（真新 run）由后续探针按 M03/M04 判定后补建桥。
        const coordState = childSessionCoordinator.getStatus(childKernelId).state
        const coordTerminal =
          coordState === 'succeeded' || coordState === 'failed' || coordState === 'cancelled' || coordState === 'unknown'
        if (!coordTerminal) {
          sessionRelay.startChildStreamBridge(childKernelId, childCherryId, agentId)
        }
      } catch (error) {
        logger.warn('W1b restore child relay/bridge registration failed (soft)', {
          childCherryId,
          childKernelId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      probeTasks.push(() =>
        probeRestoredChildRunningResumed(childCherryId, childKernelId, cherrySessionId, agentId)
      )
    }
  }
  // W1b 收口 R-5：有界并发后台探针（≤3）；失败软化、不阻塞 restore 返回、不改变 restored 帧顺序。
  if (probeTasks.length > 0) {
    void runRestoreStateProbes(probeTasks).catch((error) => {
      logger.debug('W1b restore /state probe batch failed (soft)', {
        cherrySessionId,
        tasks: probeTasks.length,
        error: error instanceof Error ? error.message : String(error)
      })
    })
  }
  logger.info('F19 R4a: view delegation restore emitted', {
    cherrySessionId,
    children: rows.length,
    emitted
  })
  return emitted
}

// ---- D1 子件③ 生产 deps（只读核查询，fail-closed） ----------------------------------
// 注（架构留痕）：S2/S3a 收敛移除的是 invoke 主通路（session/prompt/SSE/permission/
// question）的 TS 直连核通道；本处为登记链只读对账源（GET /session 全量 + GET
// /session/:id 反查），桥接无对应端点（u0_http_bridge.py 路由表无 list/get），
// 变更档子件③明示「复用对账脚本同款 GET :4096/session 全量源」。只读、带超时、
// 不可达即 fail-closed（回填跳过，事件路径不受影响）。
// D1（W4-07，F702 面-B）：核镜像基址 fail-closed 解析——去除 127.0.0.1:4096 静默默认暗路。
//
// 纪律：env 未设 / 空串 / 非法（非 http(s) 绝对地址）→ 显式抛错，绝不回落 4096 或任意默认值；
// 全部直连核的只读消费点（children / 会话列表 / 热扫 / 旧路由降级 / 单会话反查，共 5 处）
// 统一经本解析器取基址（单一同源、无旁路）。被拒绝 / 成功解析次数经计数器可读（观测/单测面）。
let kernelMirrorBaseUrlResolveRejectedCount = 0
let kernelMirrorBaseUrlResolveSucceededCount = 0

/** 解析并校验核镜像基址；缺失 / 非法 → fail-closed 抛错（不静默回落 4096）。 */
function requireKernelMirrorBaseUrl(): string {
  const raw = (process.env.EUREKA_KERNEL_BASE_URL ?? '').trim()
  if (!raw) {
    kernelMirrorBaseUrlResolveRejectedCount++
    throw new Error('EUREKA_KERNEL_BASE_URL 未设置或为空（D1 fail-closed：不回落 127.0.0.1:4096）')
  }
  let normalized: string
  try {
    const parsed = new URL(raw)
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') throw new Error('unsupported protocol')
    normalized = raw.replace(/\/+$/, '')
  } catch {
    kernelMirrorBaseUrlResolveRejectedCount++
    throw new Error(
      `EUREKA_KERNEL_BASE_URL 非法（D1 fail-closed：须 http(s) 绝对地址，实际 ${JSON.stringify(raw)}）`
    )
  }
  kernelMirrorBaseUrlResolveSucceededCount++
  return normalized
}

export interface KernelMirrorBaseUrlCountersForTest {
  rejected: number
  succeeded: number
}

/** D1 计数器读取（被拒绝 / 成功解析次数）——观测与单测可读面。 */
export function __getKernelMirrorBaseUrlCountersForTest(): KernelMirrorBaseUrlCountersForTest {
  return { rejected: kernelMirrorBaseUrlResolveRejectedCount, succeeded: kernelMirrorBaseUrlResolveSucceededCount }
}

/** D1 计数器复位（单测隔离）。 */
export function __resetKernelMirrorBaseUrlCountersForTest(): void {
  kernelMirrorBaseUrlResolveRejectedCount = 0
  kernelMirrorBaseUrlResolveSucceededCount = 0
}

/** D1 解析器直测钩子（不经网络）：返回规范化基址或抛 fail-closed 错误。 */
export function __resolveKernelMirrorBaseUrlForTest(): string {
  return requireKernelMirrorBaseUrl()
}

// ---- R17 K1（2026-10-11）：回填源分页化常量（§4.16 deadline / 迭代上限纪律）------------
// 依据（变更档 §1.1 只读研究）：旧路由 GET /session 默认 limit=100 且无 offset
// （start=time_updated 下界过滤，仅「更新方向」，取不回更旧会话）? 只能看到前 100；
// 同核 v2 GET /api/session 支持 keyset cursor（limit + cursor.next）? 主路分页循环
// + 旧路由大 limit 单发降级（旧核兜底）。
/** v2 单页条数（默认 200；核默认 50——取 200 减请求数、单页载荷仍小）。 */
const KERNEL_MIRROR_PAGE_LIMIT: number = parsePositiveIntEnv(
  process.env.EUREKA_KERNEL_MIRROR_PAGE_LIMIT,
  200
)
/** 分页循环页数硬上限（默认 60 页 = 12000 条，当前核库 2927 的 ×4 余量）。 */
const KERNEL_MIRROR_MAX_PAGES: number = parsePositiveIntEnv(
  process.env.EUREKA_KERNEL_MIRROR_MAX_PAGES,
  60
)
/** 列表循环 deadline（默认 30s；到达即返回已有页——有界部分集，剩余留 K2 自愈；off ? 仅页上限）。 */
const KERNEL_MIRROR_LIST_DEADLINE_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_LIST_DEADLINE_MS,
  30_000
)
/** 旧路由降级单发 limit（默认 3000 ≥ 当前核库 2927；旧核无 v2 时的有界兜底）。 */
const KERNEL_MIRROR_LEGACY_LIMIT: number = parsePositiveIntEnv(
  process.env.EUREKA_KERNEL_MIRROR_LEGACY_LIMIT,
  3_000
)
/** R-2（2026-11-26）：legacy 全量镜像**有界分页**页数硬上限（默认 50 页 × 200 = 10000 条；
 *  prokaryon legacy `/session` 支持 `cursor=<created_at_ms>:<session_id>` 翻页——见
 *  `session/http_api.py:690` → `execution.py:2102`）。仅全量镜像降级路径启用；热扫仍单发。
 *  0/off ? 不分页（回退 D1-FIX 单发 200 语义）。 */
const KERNEL_MIRROR_LEGACY_MAX_PAGES: number = parsePositiveIntEnv(
  process.env.EUREKA_KERNEL_MIRROR_LEGACY_MAX_PAGES,
  50
)
/** prokaryon 旧路由 `GET /session` 服务端 limit 硬上限（单一同源；勿在他处硬编码）。
 *  依据：`modules/模块i_EurekaProkaryon/readmodel/query.py:34` `_MAX_LIMIT=200`；
 *  `session/execution.py:2107` / `session/router.py:1309` 越界即 400。legacy 兜底默认 3000
 *  在 prokaryon（无 v2 `/api/session`）形态下必然 400 ? 请求前先夹到该上限。 */
const KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT = 200

/** legacy 兜底请求 limit 夹到服务端上限（min(requested, 上限)；至少 1）。 */
function clampLegacyListLimit(limit: number): number {
  return Math.max(1, Math.min(limit, KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT))
}

/** 安全读取响应体文本（测试替身可能无 text()；失败即空串）。 */
async function readResponseTextSafely(response: Response): Promise<string> {
  try {
    if (typeof (response as { text?: unknown }).text === 'function') return await response.text()
  } catch {
    /* ignore */
  }
  return ''
}

/** 从 prokaryon「limit 越界」400 响应体解析服务端上限（如 `limit 必须在 1..200` /
 *  `limit must be an integer in 1..200`）。非 limit 越界语义 ? null（保持 fail-closed 上抛）。 */
function parseKernelSessionListLimitRangeMax(bodyText: string): number | null {
  if (!/limit/i.test(bodyText)) return null
  const match = bodyText.match(/(\d+)\s*\.\.\s*(\d+)/)
  if (!match) return null
  const max = Number(match[2])
  return Number.isInteger(max) && max >= 1 ? max : null
}
/** reconcile 登记循环总预算（默认 120s；超预算 truncated——首轮全量补登有界）。 */
const KERNEL_MIRROR_RECONCILE_BUDGET_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS,
  120_000
)

/** 核 session 记录 → 登记投影（字段宽容：parentID/parent_id/parent 归一）。 */
function mapKernelSessionRecord(record: unknown): KernelMirrorSessionInfo | null {
  if (record === null || typeof record !== 'object') return null
  const r = record as Record<string, unknown>
  // R17-FIX R-PANEL（2026-11-20）：真实核 legacy `GET /session` 行键为 `session_id`
  // （`/api/session` 404）；保留 `id` 优先兼容旧 v2 / 裸数组形状。
  const kernelSessionId = asString(r.id ?? r.session_id)
  if (!kernelSessionId) return null
  const info: KernelMirrorSessionInfo = { kernelSessionId }
  const metadata = parseRecordMetadata(r.metadata)
  const parent = asString(
    r.parentID ?? r.parent_id ?? r.parent ?? (metadata ? metadata.parent_session_id : undefined) ?? ''
  )
  if (parent) info.parentKernelSessionId = parent
  // FIX（2026-11-18）：读面 metadata.parentCherryId（核 state/list 帧投影）。
  const parentCherry = metadata ? asString(metadata.parentCherryId ?? '') : ''
  if (parentCherry) info.parentCherrySessionId = parentCherry
  const agent = asString(r.agent ?? '')
  if (agent) info.agent = agent
  const title = asString(r.title ?? '')
  if (title) info.title = title
  // 2026-12-18 全量统一：顶层 workspace_root 或 metadata.workspace_root（含 stringified metadata）。
  const workspaceRoot = asString(
    r.workspace_root ?? (metadata ? metadata.workspace_root : undefined) ?? ''
  ).trim()
  if (workspaceRoot) info.workspaceRoot = workspaceRoot
  // 2026-12-22 root 根治：fork 信号（顶层 / metadata 读面）。
  const sessionKind = asString(
    r.session_kind ?? r.sessionKind ?? (metadata ? metadata.session_kind : undefined) ?? ''
  ).trim()
  if (sessionKind) info.sessionKind = sessionKind
  const forkParentSessionId = asString(
    r.fork_parent_session_id ??
      r.forkParentSessionId ??
      (metadata ? metadata.fork_parent_session_id : undefined) ??
      ''
  ).trim()
  if (forkParentSessionId) info.forkParentSessionId = forkParentSessionId
  // E51-c 二批：time.created 提取（毫秒；核 Session 对象 time 投影，缺省不设）。
  // R17-FIX R-PANEL：legacy 行以 `created_at_ms` 提供创建时刻（time.created 缺省时兜底）。
  const time = r.time as Record<string, unknown> | null | undefined
  if (time !== null && typeof time === 'object' && typeof time.created === 'number' && Number.isFinite(time.created)) {
    info.timeCreated = time.created
  } else if (typeof r.created_at_ms === 'number' && Number.isFinite(r.created_at_ms)) {
    info.timeCreated = r.created_at_ms
  }
  // D2（W4-01）：time.updated 提取（增量游标依据）；legacy 行以 `updated_at_ms` 兜底。
  if (time !== null && typeof time === 'object' && typeof time.updated === 'number' && Number.isFinite(time.updated)) {
    info.timeUpdated = time.updated
  } else if (typeof r.updated_at_ms === 'number' && Number.isFinite(r.updated_at_ms)) {
    info.timeUpdated = r.updated_at_ms
  }
  return info
}

/** v2 列表页形状解析：{data, cursor.next} ? 续翻；裸数组 / {data}（旧形状）? 终页。
 *  R17-FIX R-PANEL：真实核 legacy `GET /session` 信封为 `{sessions, next_cursor}`（`/api/session`
 *  404 时的降级路由），兼容为「终页」（legacy 无 cursor 翻页）。 */
function parseKernelSessionListPayload(body: unknown): { rows: unknown[]; nextCursor: string | null } | null {
  if (Array.isArray(body)) return { rows: body, nextCursor: null }
  if (body !== null && typeof body === 'object') {
    const record = body as Record<string, unknown>
    if (Array.isArray(record.data)) {
      const cursor = record.cursor
      const next =
        cursor !== null && typeof cursor === 'object'
          ? asString((cursor as Record<string, unknown>).next ?? '')
          : ''
      return { rows: record.data, nextCursor: next || null }
    }
    if (Array.isArray(record.sessions)) {
      const next = asString(record.next_cursor ?? '')
      return { rows: record.sessions, nextCursor: next || null }
    }
  }
  return null
}

/**
 * v2 单页取回（R17 K1）：
 * - 首页任意 4xx（400/401/403/404/405/501 等——路由缺席/认证差异/参数拒绝）? null
 *   （v2 不可用信号 → 旧路由降级）；形状非法 ? null（同上）；中段由调用侧区分处理；
 * - ≥500 / 网络失败 ? 上抛（fail-closed，不降级——核大概率整体不可达）。
 */
async function fetchKernelSessionsPageV2(
  url: string
): Promise<{ rows: unknown[]; nextCursor: string | null } | null> {
  const response = await eurekaLocalFetch(url, { signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS) })
  if (!response.ok) {
    if (response.status >= 400 && response.status < 500) return null
    throw new Error(`kernel session list HTTP ${response.status}`)
  }
  const body = (await response.json().catch(() => null)) as unknown
  return parseKernelSessionListPayload(body)
}

/** 旧路由降级（v2 不可用时的有界兜底；显式 limit——绝不落回核默认 100）。
 *  limit 可覆写：K1 主回填默认 LEGACY_LIMIT；热扫轻量源用 PAGE_LIMIT（单请求有界）。 */
async function listKernelSessionsLegacy(
  limit: number = KERNEL_MIRROR_LEGACY_LIMIT,
  sinceMs?: number,
  options?: { paginate?: boolean }
): Promise<KernelMirrorSessionInfo[]> {
  const baseUrl = requireKernelMirrorBaseUrl()
  // D2：旧路由 `start` 亦为 time_updated 下界（仅更新方向）——增量游标同义透传。
  // R-2：分页仅用于「全量镜像」（无 since）；带 since 的增量恒单发（不叠加 cursor）。
  const sinceQuery =
    typeof sinceMs === 'number' && Number.isFinite(sinceMs) ? `&start=${Math.floor(sinceMs)}` : ''
  const paginate = options?.paginate === true && sinceMs === undefined
  // D1-FIX（2026-11-26）：prokaryon 旧路由硬上限 200；默认 3000 必 400 ? 首请求即夹上限。
  let effectiveLimit = clampLegacyListLimit(limit)
  const requestList = (cursor: string | null): Promise<Response> => {
    const cursorQuery = cursor !== null ? `&cursor=${encodeURIComponent(cursor)}` : ''
    return eurekaLocalFetch(`${baseUrl}/session?limit=${effectiveLimit}${sinceQuery}${cursorQuery}`, {
      signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS)
    })
  }
  const maxPages = paginate && KERNEL_MIRROR_LEGACY_MAX_PAGES > 0 ? KERNEL_MIRROR_LEGACY_MAX_PAGES : 1
  const deadlineMs =
    paginate && KERNEL_MIRROR_LIST_DEADLINE_MS > 0 ? Date.now() + KERNEL_MIRROR_LIST_DEADLINE_MS : Number.POSITIVE_INFINITY
  const collected: KernelMirrorSessionInfo[] = []
  const seen = new Set<string>()
  let cursor: string | null = null
  let pages = 0
  while (pages < maxPages) {
    if (Date.now() > deadlineMs) {
      logger.warn('kernel mirror legacy list: deadline reached (bounded partial list returned)', {
        pages,
        listed: collected.length
      })
      return collected
    }
    let response = await requestList(cursor)
    // 对「limit 越界」400 做一次降级重试（解析服务端上限后 clamp 重发）；其余失败仍 fail-closed。
    if (!response.ok && response.status === 400) {
      const bodyText = await readResponseTextSafely(response)
      const serverMax = parseKernelSessionListLimitRangeMax(bodyText)
      if (serverMax !== null && serverMax < effectiveLimit) {
        logger.warn('kernel mirror legacy list limit rejected; retrying with server max', {
          requested: effectiveLimit,
          serverMax
        })
        effectiveLimit = serverMax
        response = await requestList(cursor)
      }
    }
    if (!response.ok) throw new Error(`kernel session list HTTP ${response.status}`)
    const body = (await response.json().catch(() => null)) as unknown
    // R17-FIX R-PANEL：与 v2 共用形状解析（旧路由真实信封 {sessions,next_cursor} + 行键
    // session_id；保留 Array / {data} 旧形）。形状彻底非法仍 fail-closed，不得静默空。
    const parsed = parseKernelSessionListPayload(body)
    if (parsed === null) throw new Error('kernel session list payload shape invalid')
    pages++
    for (const record of parsed.rows) {
      const info = mapKernelSessionRecord(record)
      if (!info || seen.has(info.kernelSessionId)) continue
      seen.add(info.kernelSessionId)
      collected.push(info)
    }
    if (!paginate) {
      // 单发语义（热扫 / D1-FIX 单发）：不跟 cursor；仅作可见性 warn（不静默截断）。
      if (parsed.nextCursor) {
        logger.warn('kernel mirror legacy list has next_cursor (single-shot fallback; older sessions not fetched)', {
          listed: parsed.rows.length,
          effectiveLimit
        })
      } else if (parsed.rows.length >= effectiveLimit) {
        logger.warn('kernel mirror legacy list hit limit (possibly truncated; v2 /api/session unavailable)', {
          listed: parsed.rows.length,
          effectiveLimit
        })
      }
      return collected
    }
    if (!parsed.nextCursor) return collected
    cursor = parsed.nextCursor
  }
  logger.warn('kernel mirror legacy list: page cap reached (bounded partial list returned)', {
    pages,
    listed: collected.length,
    maxPages
  })
  return collected
}

/**
 * R17 K1：核全量会话源（分页）——v2 GET /api/session cursor 循环（主路）+ 旧路由单发降级（旧核）。
 *
 * 分页依据（变更档 §1.1）：v2 `session.list` = keyset cursor（响应 {data, cursor.next}，
 * 排序键 time_created 稳定）；旧路由无 offset（start 是 time_updated 下界，取不回更旧会话）
 * ? 旧核仅能以大 limit 单发兜底。**核侧零改动**（只读其 HTTP API）。
 *
 * 有界纪律（§4.16）：页数硬上限 × deadline 双保险；超限/到期 warn + 返回已有页（有界部分集，
 * 剩余由 K2 自愈/下次启动补齐）。失败语义：首页 v2 不可用（400/404/405/501/形状非法）?
 * 降级旧路由；其余（网络失败、中段非 2xx/形状非法）上抛 ? reconcile fail-closed 零写入。
 */
export async function listKernelSessionsFromKernel(): Promise<KernelMirrorSessionInfo[]> {
  // D1 fail-closed：基址在函数入口单点解析（env 缺失/非法即抛，不回落 4096）。
  const baseUrl = requireKernelMirrorBaseUrl()
  const collected: KernelMirrorSessionInfo[] = []
  const seen = new Set<string>()
  const deadlineMs =
    KERNEL_MIRROR_LIST_DEADLINE_MS > 0 ? Date.now() + KERNEL_MIRROR_LIST_DEADLINE_MS : Number.POSITIVE_INFINITY
  const appendPage = (raw: unknown[]): void => {
    for (const record of raw) {
      const info = mapKernelSessionRecord(record)
      if (!info || seen.has(info.kernelSessionId)) continue
      seen.add(info.kernelSessionId)
      collected.push(info)
    }
  }
  let cursor: string | null = null
  let pages = 0
  let v2Unavailable = false
  while (pages < KERNEL_MIRROR_MAX_PAGES) {
    if (Date.now() > deadlineMs) {
      logger.warn('kernel mirror list: deadline reached (bounded partial list returned)', {
        pages,
        listed: collected.length
      })
      return collected
    }
    const query =
      cursor === null
        ? `limit=${KERNEL_MIRROR_PAGE_LIMIT}`
        : `limit=${KERNEL_MIRROR_PAGE_LIMIT}&cursor=${encodeURIComponent(cursor)}`
    const page = await fetchKernelSessionsPageV2(`${baseUrl}/api/session?${query}`)
    if (page === null) {
      if (pages === 0) {
        v2Unavailable = true
        break
      }
      throw new Error('kernel v2 session list payload shape invalid (mid-pagination)')
    }
    pages++
    appendPage(page.rows)
    if (!page.nextCursor) return collected
    cursor = page.nextCursor
  }
  if (v2Unavailable) {
    // wave-2A（2026-12-10）：prokaryon 无 v2 /api/session 属**设计内**回退到 legacy 分页，
    // 非失败 → 降到 debug 去噪。
    logger.debug('kernel mirror list: v2 /api/session unavailable, fallback to legacy /session?limit', {
      legacyLimit: KERNEL_MIRROR_LEGACY_LIMIT,
      effectiveLimit: clampLegacyListLimit(KERNEL_MIRROR_LEGACY_LIMIT),
      paginate: true,
      legacyMaxPages: KERNEL_MIRROR_LEGACY_MAX_PAGES
    })
    // R-2（2026-11-26）：全量镜像降级路径启用有界分页（跟随 next_cursor 回填 >200 旧会话）。
    return listKernelSessionsLegacy(undefined, undefined, { paginate: true })
  }
  logger.warn('kernel mirror list: page cap reached (bounded partial list returned)', {
    pages,
    listed: collected.length,
    maxPages: KERNEL_MIRROR_MAX_PAGES
  })
  return collected
}

/**
 * R17 K1 连带护栏：热扫专用轻量源（委派热扫 1s 节拍消费）——**仅 1 次请求**（v2 首屏按
 * time_created DESC，新子会话必在首屏；v2 不可用 ? 旧路由单发 limit=页大小）。
 *
 * 防「全量分页源被 1s 节拍消费」的请求放大：K1 前热扫每拍 1 GET（默认 100 条）；若热扫
 * 复用全量分页源，单拍将升级为 ≤60 GET（2927 条约 15 GET）——活跃 turn 期 1s 节拍下
 * 请求/序列化载荷放大十几倍（§4.16 / §5.5 洪泛教训）。本轻量源保持与 K1 前同阶
 * （1 GET ≈ 200 条/拍）。冷启动/重连/核就绪的委派差集回填仍用全量源（低频触发）。
 */
export async function listKernelSessionsHotFromKernel(sinceMs?: number): Promise<KernelMirrorSessionInfo[]> {
  const baseUrl = requireKernelMirrorBaseUrl()
  // D2（W4-01）：首屏（无 since）→ 后续增量。核 v2 `start` = time_updated 下界；
  // 提供 `sinceMs` 时仅拉增量（请求体可证 `start=`），不再整表重拉首屏 200 行。
  const sinceQuery =
    typeof sinceMs === 'number' && Number.isFinite(sinceMs) ? `&start=${Math.floor(sinceMs)}` : ''
  const page = await fetchKernelSessionsPageV2(
    `${baseUrl}/api/session?limit=${KERNEL_MIRROR_PAGE_LIMIT}${sinceQuery}`
  )
  if (page !== null) {
    return page.rows.map(mapKernelSessionRecord).filter((info): info is KernelMirrorSessionInfo => info !== null)
  }
  return listKernelSessionsLegacy(KERNEL_MIRROR_PAGE_LIMIT, sinceMs)
}

async function fetchKernelSessionFromKernel(kernelSessionId: string): Promise<KernelMirrorSessionInfo | null> {
  try {
    const baseUrl = requireKernelMirrorBaseUrl()
    const response = await eurekaLocalFetch(`${baseUrl}/session/${encodeURIComponent(kernelSessionId)}`, {
      signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS)
    })
    if (!response.ok) return null
    const body = (await response.json().catch(() => null)) as unknown
    return mapKernelSessionRecord(body)
  } catch {
    return null
  }
}

/**
 * E51-c 二批（2026-10-03，变更档 20261003_模块0_会话复用残块锁修复E51c二批.md）：
 * 「重放帧 vs live 帧」接缝判定——turn 内 subagent-start 的子会话是否**历史重放**。
 *
 * 病理（run_C21）：复用会话 r1 提交触发 kernel 会话映射加载 → kernel 重放历史子会话的
 * session.created 帧 → 桥合成器幂等集（内存态，桥重启清零）判「首见」照常合成
 * subagent-start 且恒无配对 finish → 渲染层瞬时新建 WRITING 块（createdAt=now）→
 * 逃逸 T1（30min 陈旧）/T2（60s 还原 grace）双判据 → 恒 writing → delegatedRunning
 * 恒真 → r2 提交锁。
 *
 * 判据（与 reconcileTurnState:1370「created < turnStartedAt 排除历史」同构，非新发明）：
 * 核侧子会话 `time.created < turnStartedAt`（本回合起点，subscribeTurn:1194）? 非本
 * 回合实时 spawn ? 历史重放。时钟同机同钟；live spawn 的 created 晚于 invoke 秒级
 * （prompt 传输 + 模型首响应），历史子会话距 turnStartedAt 为小时/天级——安全余量大。
 *
 * fail-closed toward live：反查失败/404/记录缺 timeCreated 一律 false（G1 优先——
 * 反查不可用不得误杀真 live 委派；残块兜底交渲染层 T1/T2 既有判据）。
 *
 * @param fetchKernelSession 核只读反查源（生产 = fetchKernelSessionFromKernel，D1 直连先例）
 * @param childKernelSessionId 子会话核 id（subagent-start 原始 childSessionId）
 * @param turnStartedAt 本回合起点毫秒（subscribeTurn 闭包）
 */
export async function isRestoredSubagentStart(
  fetchKernelSession: (kernelSessionId: string) => Promise<KernelMirrorSessionInfo | null>,
  childKernelSessionId: string,
  turnStartedAt: number
): Promise<boolean> {
  if (!childKernelSessionId) return false
  try {
    const info = await fetchKernelSession(childKernelSessionId)
    if (!info || typeof info.timeCreated !== 'number' || !Number.isFinite(info.timeCreated)) return false
    return info.timeCreated < turnStartedAt
  } catch {
    return false
  }
}

// ---- DK-2（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md）：
// u6 awaiting 持久化真相接线 ------------------------------------------------------------
// GES dispatch 对无订阅者频道丢帧（GlobalEventStream.ts:322-331）→ 提交时无 UI 订阅
// 的会话其 question_card 永不入渲染层 store（OB-9 呈现链缺失，面3 r1/r2 三档全红）。
// 本层 = 方案甲的主进程侧：挂 u6_signal.v2.published 全局 tap（tap 先行于频道分发，
// 丢帧不影响 tap）→ question_card 落 awaiting 持久化真相（u6_awaiting_signals 表，
// data_0007）→ 落账成功即 publish 推送渲染层（零触点事件源延伸）；渲染层另有
// 启动/激活时对账拉取（useU6AwaitingPull → AgentSession_GetU6AwaitingSignals IPC）
// 双源兜底。核销三路径：awaiting_human state=clear（外部裁决/P2a 结算）/
// UI 决策回传成功（resolveU6QuestionDecision 钩子）/（ignore 不核销——D6：忽略是
// 呈现层状态，账本不动）。

export interface U6AwaitingPersistenceDeps {
  /** question_card 落持久化真相（生产 = u6AwaitingSignalRepository.upsertAwaiting）。 */
  persistQuestionCard: (signal: U6Signal) => Promise<void> | void
  /** awaiting_human state=clear → 按 submission_id 核销。 */
  resolveBySubmissionId: (submissionId: string) => Promise<void> | void
  /** UI 决策回传成功钩子（resolveU6QuestionDecision 调用点；缺省 = 不接线核销）。 */
  markResolvedByQuestionId?: (questionId: string, submissionId: string | null) => Promise<void> | void
  /** 落账成功后推送渲染层（生产 = mainWindow.webContents.send；零触点事件源延伸）。 */
  publish?: (signal: U6Signal) => void
  /**
   * kernel（ses_…）会话 id → Cherry 会话 id 反查（Stage0 2026-11-28 按会话隔离修复）：
   * question_card 在 persist/publish 前补 `channel_session_id` 戳；查不到返回 null →
   * 条目回落「未归属」桶（fail-closed，不当作全会话可见）。
   */
  resolveChannelSessionId?: (kernelSessionId: string) => Promise<string | null> | string | null
}

let u6AwaitingUntap: (() => void) | null = null
/** UI 决策回传核销钩子（startU6AwaitingPersistence 接线；resolveU6QuestionDecision 调用）。 */
let u6AwaitingMarkResolvedHook: ((questionId: string, submissionId: string | null) => void) | null = null

/** question_card 信号的 question_id 提取（payload.question.question_id；缺键 fail-closed）。 */
function extractU6AwaitingQuestionId(signal: U6Signal): string {
  const payload = signal?.payload
  if (!payload || typeof payload !== 'object') return ''
  const question = (payload as Record<string, unknown>).question
  if (!question || typeof question !== 'object') return ''
  const qid = (question as Record<string, unknown>).question_id
  return typeof qid === 'string' ? qid : ''
}

/** tap 处理器（异步 fire-and-forget，调用侧 catch 兜底——tap 同步路径绝不抛）。 */
async function handleU6AwaitingEvent(event: KernelEvent, deps: U6AwaitingPersistenceDeps): Promise<void> {
  if (asString(event.type) !== U6_SIGNAL_EVENT_TYPE) return
  // 缺 signal_id/session_id 的残帧 fail-closed（buildU6SignalPart 同款防线——
  // 持久化真相绝不收录去重键缺失的信号）
  const part = buildU6SignalPart(event)
  if (!part) return
  const signal = part.signal

  if (signal.signal_type === 'question_card') {
    const questionId = extractU6AwaitingQuestionId(signal)
    if (!questionId) {
      logger.warn('u6 awaiting persist: question_card missing question_id, skipped (fail-closed)', {
        signalId: signal.signal_id
      })
      return
    }
    // Stage0（2026-11-28 按会话隔离修复）：主路径 persist/publish 前补 Cherry 会话戳，
    // kernel→cherry 反查失败不阻断落账，只回落「未归属」桶（fail-closed）。
    const stamped = signal as U6Signal & { channel_session_id?: string }
    if (!stamped.channel_session_id && deps.resolveChannelSessionId && signal.session_id) {
      try {
        const cherryId = await deps.resolveChannelSessionId(signal.session_id)
        if (cherryId) stamped.channel_session_id = cherryId
      } catch (error) {
        logger.warn('u6 awaiting channel_session resolve failed (orphan fallback)', {
          signalId: signal.signal_id,
          kernelSessionId: signal.session_id,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    try {
      await deps.persistQuestionCard(signal)
      // 真相先行：落账成功才推送（推送丢失由渲染层启动/激活对账拉取兜底）
      deps.publish?.(signal)
    } catch (error) {
      logger.warn('u6 awaiting persist failed', {
        signalId: signal.signal_id,
        questionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    return
  }

  if (signal.signal_type === 'awaiting_human') {
    const payload = signal.payload as Record<string, unknown>
    const state = asString(payload?.state)
    const submissionId = asString(payload?.submission_id)
    if (state === 'clear' && submissionId) {
      try {
        await deps.resolveBySubmissionId(submissionId)
      } catch (error) {
        logger.warn('u6 awaiting resolve-by-submission failed', {
          submissionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
  }
}

/**
 * u6 awaiting 持久化接线入口：GES tap（u6_signal.v2.published）+ 决策回传核销钩子。
 * 重复调用先停旧接线（幂等防重——与 startKernelMirrorRegistration 同款纪律）。
 */
export function startU6AwaitingPersistence(deps: U6AwaitingPersistenceDeps): { stop: () => void } {
  stopU6AwaitingPersistence()

  u6AwaitingUntap = globalEventStream.tap((event) => {
    void handleU6AwaitingEvent(event, deps).catch((error) => {
      logger.warn('u6 awaiting handler error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
  })

  if (deps.markResolvedByQuestionId) {
    const mark = deps.markResolvedByQuestionId
    u6AwaitingMarkResolvedHook = (questionId, submissionId) => {
      void Promise.resolve(mark(questionId, submissionId)).catch((error) => {
        logger.warn('u6 awaiting mark-resolved failed', {
          questionId,
          submissionId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
    }
  }

  logger.info('u6 awaiting persistence started')
  return { stop: stopU6AwaitingPersistence }
}

/** 停止 awaiting 持久化接线（幂等；测试隔离与重启路径用）。 */
export function stopU6AwaitingPersistence(): void {
  if (u6AwaitingUntap) {
    u6AwaitingUntap()
    u6AwaitingUntap = null
  }
  u6AwaitingMarkResolvedHook = null
}

// 生产自动接线守卫：VITEST 环境跳过自动路径（测试手动调 startKernelMirrorRegistration
// 注入 deps，模块加载零登记副作用——与 timing/governance 既有测试的 resetModules
// 模块图纪律一致）。
if (!process.env.VITEST) {
  startKernelMirrorRegistration({
    listKernelSessions: listKernelSessionsFromKernel,
    fetchKernelSession: fetchKernelSessionFromKernel,
    // DK-1 甲：核就绪事件源——ensureReady 成功（UI invoke / Kernel_EnsureReady IPC
    // 双路径均经 openCodeKernelManager.ensureReady 单点）后触发一次回填再武装
    onKernelReady: (listener) => openCodeKernelManager.onReady(listener),
    // f43 S5：全量差集回填移出启动关键路径（首屏可交互 + 空闲后再重放；fail-open）。
    waitForInteractiveIdle: createProductionInteractiveIdleGate
  })

  // T9-C.2 B2（2026-09-27）：委派呈现回填器生产接线（三锚 = 冷启动 + 核就绪 +
  // GES 重连边沿；madoka 开关 EUREKA_SUBAGENT_DELEGATION 关 = 零挂锚）。
  // R17 K1：热扫专用轻量源（单请求首屏）——防全量分页源被 1s 节拍消费放大。
  startDelegationPresentationBackfill({
    listKernelSessions: listKernelSessionsFromKernel,
    listKernelSessionsHot: listKernelSessionsHotFromKernel,
    onKernelReady: (listener) => openCodeKernelManager.onReady(listener),
    // f43 启动阻塞 1：回填移出冷启动关键路径——三锚先等交互就绪（app ready +
    // 主窗口 did-finish-load + 空闲余量；有界 fail-open）。
    waitForInteractiveIdle: createProductionInteractiveIdleGate
  })

  // F20 W2 / O11(i)（2026-10-09）：停止链证据通道 push 化——注册 busy mirror 事件源
  // （GES tap，零网络副作用；env EUREKA_STOP_BUSY_PUSH=off 时零挂锚）。
  startStopBusyMirror()

  // DK-2：u6 awaiting 持久化真相接线（生产 deps = u6_awaiting_signals 仓储）。
  // 仓储与 WindowService 均经动态 import——本文件对二者保持零静态依赖
  // （T13 §5.1 怪癖纪律：timing/governance/kernelMirror 测试的 resetModules
  // 模块图不得因此拉入真实 DatabaseManager/ConfigManager/WindowService 链——
  // 实测静态导入仓储会经 BaseService→…→ConfigManager 在测试环境崩
  // 「this.store.get is not a function」；推送/接线失败由渲染层对账拉取兜底）。
  void import('../database/u6AwaitingSignalRepository')
    .then(({ u6AwaitingSignalRepository }) => {
      startU6AwaitingPersistence({
        persistQuestionCard: (signal) => u6AwaitingSignalRepository.upsertAwaiting(signal),
        resolveBySubmissionId: (submissionId) => u6AwaitingSignalRepository.markResolvedBySubmissionId(submissionId),
        markResolvedByQuestionId: (questionId, submissionId) =>
          u6AwaitingSignalRepository.markResolved(questionId, submissionId),
        // Stage0：kernel→cherry 反查，主路径 persist/publish 打 channel_session_id 戳。
        resolveChannelSessionId: (kernelSessionId) => sessionService.getCherrySessionIdByKernelId(kernelSessionId),
        publish: (signal) => {
          void import('../../WindowService')
            .then(({ windowService }) => {
              const mainWindow = windowService.getMainWindow()
              if (mainWindow && !mainWindow.isDestroyed()) {
                mainWindow.webContents.send(IpcChannel.AgentSession_U6AwaitingPublished, signal)
              }
            })
            .catch(() => {})
        }
      })
    })
    .catch((error) => {
      logger.warn('u6 awaiting persistence wiring failed', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
}

export default EurekaAgentService
