/**
 * probes.registry.json 只读契约投影（f9 P2）。
 *
 * 🔴 唯一数据源 = public/schema/blackbox/probes.registry.json @1.0.0（2026-09-18 P0 冻结，
 * 人类 [V] 裁「P0 补实例层钉死」）。本文件是该实例的**只读投影**：语义不得在此篡改；
 * 逐字段对齐由 src/shared/__tests__/registry.contract.test.ts 钉死——契约变更走 s0601，
 * 契约改则本投影跟着改，除此之外禁止手动偏离。
 *
 * 采用"硬编码投影 + 契约测试钉死"形态（模块9 protocol.ts 先例）：shared/ 零 Node API，
 * 不能读文件；相对路径逃逸模块根会触发正向 depDag 断言，故不运行时 import JSON。
 */
import type { CadenceTier, Observation, ProbeKind } from './types'

/** registry 顶层版本（与 probes.registry.json version 逐字对齐；1.2.0 = F-1 MINOR：桥口端点运行期参数化；
 * 1.3.0 = 核口 KRL-HEALTH 运行期参数化 MINOR：endpointTemplate + params(source=runtime.kernelActualBase)，
 * 消除写死旧核 4096 的静态端点，chainSegments KRL label「核 4096」→「核」；
 * 1.4.0 = 增 HSG-HEALTH / CUI-PRODUCER 两条非链探针〔chainSegment=null〕MINOR，11→13，既有 11 条零变更） */
export const REGISTRY_VERSION = '1.4.0' as const

/** 三阈值（registry.thresholds；标定依据在 registry.thresholds.calibration，此处不复制） */
export const THRESHOLDS = {
  /** 人类可感知下限（仪式感下限；人因参数）：只影响演出放多久，不影响演出说什么 */
  T_MIN_MS: 1200,
  /** ACTIVE/IDLE 分界：余温熄灭后经 25 倍余温时长判 IDLE；初值，复核点 = P3/P4 实测 */
  T_IDLE_MS: 10000,
  /** 链线两态阈值 = 3 × pulse 周期（恒 500ms）；初值，复核点 = P4 冻结主进程实验 */
  T_PATH_OK_MS: 1500
} as const

/** 判定规则集（registry.verdictRuleSet；§2.1 判定区分表的可机械校验形态） */
export const VERDICT_RULE_SET: Readonly<Record<Observation, 'FAILED' | 'UNKNOWN'>> = {
  tcp_refused: 'FAILED',
  tcp_timeout: 'UNKNOWN',
  http_5xx: 'FAILED',
  probe_self_failure: 'UNKNOWN',
  field_missing: 'UNKNOWN',
  not_instrumented: 'UNKNOWN'
} as const

/** 运行期参数声明（1.1.0〔E35〕可选字段；1.2.0〔F-1〕增 runtime.bridgeActualBase；
 * 1.3.0 增 runtime.kernelActualBase——本实例核实际 base URL，读绑定者 sidecar 的 kernelBaseUrl；
 * 核口寻址探针禁用任何字面端口（旧核 4096 在多开/自迭代下非本实例核口）。与 probes.schema.json params items 同形） */
export interface ProbeParamDecl {
  readonly name: string
  readonly source: 'runtime.activeKernelSessionId' | 'runtime.apiActualPort' | 'runtime.bridgeActualBase' | 'runtime.kernelActualBase'
  readonly required: boolean
  readonly description?: string
}

/** 探针条目投影（registry.probes；字段与契约实例一一对应）。
 * 1.1.0〔E35〕四个可选字段：expectStatus（错误语义分支期望态）/ endpointTemplate + params
 * （运行期参数化机制——1.2.0〔F-1〕六条桥口探针实例化）/ discipline（sse_streaming——E33 吸收）。
 * 1.2.0〔F-1〕：桥口六探针（N1/N2/N3/N4/BRG-HIST-ERRSEM/BRG-ABORT-ERRSEM）endpoint 恒 null、
 * 由 endpointTemplate（`{bridgeBase}` ← runtime.bridgeActualBase）+ params 承载。
 * 未声明者（其余五条）判读走 verdictRuleSet 冻结六条，行为与 1.0.x 逐字一致。 */
export interface ProbeEntry {
  readonly id: string
  readonly target: string
  readonly kind: ProbeKind
  readonly endpoint: string | null
  readonly timeoutMs: number
  readonly enabledWhen: string
  readonly T_idle_ms: number | null
  readonly phase: string | null
  readonly chainSegment: number | null
  readonly verdictRules: readonly Observation[]
  readonly cadenceTier: CadenceTier
  /** 错误语义分支期望态：在场时实测 ∈ expectStatus → ACTIVE（fail-closed 确证）；2xx → FAILED（fail-open 复辟）；其余沿冻结六条。 */
  readonly expectStatus?: readonly number[]
  readonly endpointTemplate?: string | null
  readonly params?: readonly ProbeParamDecl[] | null
  readonly discipline?: 'sse_streaming' | null
}

export const PROBES: readonly ProbeEntry[] = [
  { id: 'N1', target: 'U0 治理桥接（本实例实际口）自身死活（融合稿 §2.3 N1）', kind: 'http', endpoint: null, endpointTemplate: 'GET {bridgeBase}/healthz', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar 的 bridgeHost/bridgePort；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: 10000, phase: 'BRIDGE REGISTERED', chainSegment: 3, verdictRules: ['tcp_refused', 'tcp_timeout', 'http_5xx', 'probe_self_failure'], cadenceTier: 2 },
  { id: 'N2', target: '各 Unit 真实末次活动时间戳（自报制 touch_unit；禁止 stat/mtime 反推——§2.3 N2 纪律 1）', kind: 'http', endpoint: null, endpointTemplate: 'GET {bridgeBase}/api/blackbox/units', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: 10000, phase: null, chainSegment: null, verdictRules: ['tcp_timeout', 'http_5xx', 'probe_self_failure', 'field_missing', 'not_instrumented'], cadenceTier: 3 },
  { id: 'N3', target: '治理账本尾部最近 200 条（附 seq 游标）', kind: 'http', endpoint: null, endpointTemplate: 'GET {bridgeBase}/api/blackbox/ledger-tail?n=200', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: null, phase: null, chainSegment: null, verdictRules: ['tcp_timeout', 'http_5xx', 'probe_self_failure', 'field_missing'], cadenceTier: 3 },
  { id: 'N4', target: '待人类裁决清单（Madoka submission_events 投影）', kind: 'http', endpoint: null, endpointTemplate: 'GET {bridgeBase}/api/blackbox/pending', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: null, phase: null, chainSegment: null, verdictRules: ['tcp_timeout', 'http_5xx', 'probe_self_failure', 'field_missing'], cadenceTier: 3 },
  { id: 'N5', target: '主进程事件循环延迟（perf_hooks.monitorEventLoopDelay → p50/p99）+ API server 实际监听口 LISTENING（1.0.3 PATCH〔E34〕：apiPort 改取 server.address() 真实绑定值——端口动态化（默认/持久 23333，被占顺延 +1），取代「API 23334 LISTENING」旧表述；1.0.2 PATCH：detail 增 apiPort/apiHost——消解 OB-27「端口号不可见」；不能取证时 null 不伪造）', kind: 'internal', endpoint: null, timeoutMs: 50, enabledWhen: 'always', T_idle_ms: null, phase: 'API LISTENING', chainSegment: 1, verdictRules: ['probe_self_failure', 'field_missing'], cadenceTier: 2 },
  { id: 'N6', target: '渲染进程存活与内存（webContents.isDestroyed/isLoading + render-process-gone + getOSProcessId→app.getAppMetrics pid 对账内存读数；Electron 41 已移除 getProcessMemoryInfo，2026-09-18 人类裁决等效替代——#11）', kind: 'internal', endpoint: null, timeoutMs: 50, enabledWhen: 'always', T_idle_ms: null, phase: 'UI MOUNTED', chainSegment: 4, verdictRules: ['probe_self_failure', 'field_missing'], cadenceTier: 2 },
  { id: 'N7', target: 'Vite dev server 5173（dev-only；生产 = ABSENT/不适用）', kind: 'tcp', endpoint: '127.0.0.1:5173', timeoutMs: 200, enabledWhen: "mode==='dev'", T_idle_ms: null, phase: 'VITE READY', chainSegment: null, verdictRules: ['tcp_refused', 'tcp_timeout', 'probe_self_failure'], cadenceTier: 3 },
  { id: 'KRL-HEALTH', target: 'opencode 核健康（既有 OpenCodeKernelManager /api/health——融合稿 §2.2 #1；1.3.0 核口运行期参数化——本实例核实际 base URL 读 sidecar.kernelBaseUrl，禁字面旧核 4096）', kind: 'http', endpoint: null, endpointTemplate: 'GET {kernelBase}/api/health', params: [{ name: 'kernelBase', source: 'runtime.kernelActualBase', required: true, description: '本实例核实际 base URL（读 sidecar kernelBaseUrl；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'always', T_idle_ms: null, phase: 'KERNEL READY', chainSegment: 2, verdictRules: ['tcp_refused', 'tcp_timeout', 'http_5xx', 'probe_self_failure'], cadenceTier: 2 },
  { id: 'WCH-HEARTBEAT', target: 'watcher 宿主心跳与生命周期（hostRuntime.tickHeartbeat / HostLifecycle.currentState / watchdog——融合稿 §2.2 #2/#3/#4）', kind: 'internal', endpoint: null, timeoutMs: 50, enabledWhen: 'watcher_host_enabled===true', T_idle_ms: null, phase: 'WATCHER ONLINE', chainSegment: 5, verdictRules: ['probe_self_failure', 'field_missing'], cadenceTier: 2 },
  { id: 'BRG-HIST-ERRSEM', target: '桥历史端点错误语义分支（1.1.0〔E35〕静态可做部分：以无效 id 哨兵探 GET /api/session/:id/message——期望 502/504 fail-closed（核不可达/会话未知/核超时，D-T9B-1 三态语义）；实测 2xx/200-空 = fail-open 复辟信号判 FAILED；哨兵 e35-errsem-invalid 处于核 ses_* 命名空间之外，永不撞真实会话）', kind: 'http', endpoint: null, endpointTemplate: 'GET {bridgeBase}/api/session/e35-errsem-invalid/message', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: null, phase: null, chainSegment: null, verdictRules: ['tcp_refused', 'tcp_timeout', 'probe_self_failure'], cadenceTier: 3, expectStatus: [502, 504] },
  { id: 'BRG-ABORT-ERRSEM', target: '桥中断（abort）端点错误语义分支（1.1.0〔E35〕静态可做部分：以无效 id 哨兵探 POST /api/session/:id/interrupt → 核 /session/:id/abort——期望 502/504 fail-closed；静默 2xx = 对未知会话的静默成功 = fail-open 判 FAILED；真实会话的 abort 语义属运行期参数化探针域，见 runtimeParams）', kind: 'http', endpoint: null, endpointTemplate: 'POST {bridgeBase}/api/session/e35-errsem-invalid/interrupt', params: [{ name: 'bridgeBase', source: 'runtime.bridgeActualBase', required: true, description: '本实例桥实际 base URL（读 sidecar；缺席/未就绪 → 不可解析 → not_instrumented）' }], timeoutMs: 300, enabledWhen: 'implemented===true', T_idle_ms: null, phase: null, chainSegment: null, verdictRules: ['tcp_refused', 'tcp_timeout', 'probe_self_failure'], cadenceTier: 3, expectStatus: [502, 504] },
  { id: 'HSG-HEALTH', target: '锚点星轨 HSG（模块13 ui/serve.py）健康：GET 127.0.0.1:8779/api/summary（madoka 子部分）', kind: 'http', endpoint: 'GET http://127.0.0.1:8779/api/summary', timeoutMs: 300, enabledWhen: 'always', T_idle_ms: null, phase: 'HSG READY', chainSegment: null, verdictRules: ['tcp_refused', 'tcp_timeout', 'http_5xx', 'probe_self_failure'], cadenceTier: 3 },
  { id: 'CUI-PRODUCER', target: '崔判官 CUI checkpoint producer（模块0 u0_cui_producer -> 模块14）存活/状态（madoka 子部分）', kind: 'internal', endpoint: null, timeoutMs: 50, enabledWhen: 'always', T_idle_ms: null, phase: 'CUI PRODUCER', chainSegment: null, verdictRules: ['probe_self_failure', 'field_missing'], cadenceTier: 3 }
] as const

/** 生命链成员与次序（registry.chainSegments；位置 = 身份，由契约钉死） */
export interface ChainSegmentEntry {
  readonly position: number
  readonly member: string
  readonly label: string
  readonly probeId: string
  readonly admissionBasis: string
}

export const CHAIN_SEGMENTS: readonly ChainSegmentEntry[] = [
  { position: 1, member: 'APP', label: '主进程', probeId: 'N5', admissionBasis: 'J1' },
  { position: 2, member: 'KRL', label: '核', probeId: 'KRL-HEALTH', admissionBasis: 'J1' },
  { position: 3, member: 'BRG', label: '桥接', probeId: 'N1', admissionBasis: 'J1' },
  { position: 4, member: 'RND', label: '渲染进程', probeId: 'N6', admissionBasis: 'J1' },
  { position: 5, member: 'WCH', label: 'watcher 宿主', probeId: 'WCH-HEARTBEAT', admissionBasis: 'J3' }
] as const

/** 三面呈现契约（registry.presentation；§2.1/§2.5/§4.3 的可机械校验形态） */
export const PRESENTATION = {
  compressRange: {
    present: ['ACTIVE', 'IDLE'],
    unknown: ['UNKNOWN'],
    failed: ['FAILED'],
    disjointness:
      '「在位」输出与「不明」「不在」输出互不相交；异常态绝不映射为「在位」；「不明」与「不在」视觉可分（§2.5 三条不变式）'
  },
  absent: {
    /** 2026-09-18 人类裁决 #4：与 ACTIVE 同款米白实心点 + 标签仅「不适用」；原「极暗灰留白」作废 */
    panelMark: 'solid_dot_same_as_active',
    panelLabel: '不适用',
    enabledWhenSurface: 'tooltip_and_export_only'
  },
  chainLine: {
    states: ['continuous', 'broken'],
    thresholdRef: 'thresholds.T_path_ok_ms'
  }
} as const

/** 「结构元素」豁免白名单（T1 #15 收紧项；白名单外视觉元素一律受 A1 约束） */
export const STRUCTURAL_WHITELIST = {
  allowed: ['frame', 'separator', 'coordinate_baseline'],
  constraint: '白名单内元素不得携带可读真值以外的信息；白名单外的视觉元素一律受 A1 约束（每个状态承载元素可回链到具体探针字段）'
} as const

/** 多窗口/多实例语义（2026-09-18 人类裁决 #17，落 registry 顶层 multiInstance） */
export const MULTI_INSTANCE = {
  definition: '链上 RND 节点与 PULSE AGE 以主窗口 webContents 为准；存在多个渲染实例时取最近活跃者，并在 tooltip 标注实例数'
} as const

/**
 * 运行期参数化探针机制登记（1.1.0〔E35〕registry 顶层 runtimeParams 只读投影；
 * 四键文本与 probes.registry.json 逐字一致——registry.contract.test 钉死）。
 *
 * 机制要点：静态 registry 只承载 endpointTemplate/params（模板与声明）；运行期取值由
 * 宿主探针层解析注入、永不回写 public/；参数不可解析 → not_instrumented → UNKNOWN
 * （fail-closed）。1.2.0〔F-1〕六条桥口探针实例化（source = runtime.bridgeActualBase）；
 * 真实会话有/空语义（runtime.activeKernelSessionId）的接入属后续批。
 */
export const RUNTIME_PARAMS = {
  policy: '静态 registry 只承载端点模板（endpointTemplate）与参数声明（params）；运行期取值由宿主探针层（cherry 主进程）在执行时解析注入，绑定产物只存在于宿主内存，永不回写本文件——public/ 契约保持静态真相源。参数不可解析（无活跃会话/端口未绑定）时该探针按 not_instrumented → UNKNOWN 判（fail-closed：禁猜测、禁伪造值、禁静态兜底 id）。',
  sources: 'runtime.activeKernelSessionId = 当前活跃核会话 id（真实会话有/空语义的唯一合法载体——confirmed-empty 200[] vs 有消息 200[...] 的区分要求绑定运行期已知、其空/有状态可被独立源对账的真实会话）；runtime.apiActualPort = API server 运行时实际监听口（E34 actualPort 语义：默认/持久 23333、被占顺延，磁盘期望口 ≠ 运行口——探 API server 的参数化探针禁用字面端口；器械须按 pid + 端口 owner 对账，禁跨实例误判）；runtime.bridgeActualBase = 本实例桥实际 base URL（F14d/SB8·F-1·D8；来源 = 绑定者 sidecar bridge_instance.json 的 bridgeHost/bridgePort，经 portSpectrum.resolveBridgeActualBase() / runtime_ports.discover_bridge() 解析——多开/自迭代（offset≠0）下磁盘期望口与谱观察值均非实际口，桥口寻址探针禁用任何字面端口；sidecar 缺席/未就绪 → 不可解析 → not_instrumented → UNKNOWN，绝不静默回落静态默认口）',
  sseDiscipline: 'SSE/事件流端点（桥 /api/event、核 /event）的探针客户端禁用 iter_content(N>1) 类攒缓冲形态——urllib3 对 close-delimited SSE 流是「阻塞攒满 amt 或 EOF」语义，会造成假静默（E33 §4.5：字节 0.42s 到达而应用层 3.14s 才首产，实证 evidence/T9N/e33/）；requests 类「Read timed out」= 客户端读取语义噪声，不是桥/核故障信号；SSE 探针一律 chunk_size=1 或裸 socket/curl 形态。',
  staticLimitation: '静态 registry 无法承载真实会话有/空语义的根因：① 会话 id 只在运行期存在（动态创建、可 rekey、跨实例漂移——E34 多开下双实例 id 空间互不可枚举）；② 静态烤入固定 id 只能行走在错误语义分支（无效 id → 502/504，即 BRG-*-ERRSEM 两探针所探的面），结构性触达不了 confirmed-empty vs 有消息的区分——后者要求运行期绑定真实会话且空/有状态可被独立源对账；③ 把运行期 id 回写静态契约会破坏 public/ 只读真相源地位，且 A 实例的会话 id 对 B 实例是无效 id，静态共享值必然在某一侧失真。故有/空语义 = 运行期参数化探针（endpointTemplate + params + 宿主绑定）的专属域，1.1.0 落契约承载与机制设计（resolveEndpointTemplate fail-closed 解析），不伪装静态闭合（B-E29β-1 边界维持，详见 .trae/documents/20260930_模块10_E35端点探活扩面.md §2.1-D）。'
} as const

/**
 * 运行期端点模板解析（1.1.0〔E35〕机制的可执行内核；纯函数——shared/ 零 Node API 纪律不破）。
 *
 * - 全部 {param} 占位均有值 → 返回绑定产物（例：'GET …/api/session/{sessionId}/message' +
 *   {sessionId:'ses_live_1'} → 'GET …/api/session/ses_live_1/message'）；
 * - 任一占位无值 → 返回 **null**（fail-closed：调用方按 not_instrumented → UNKNOWN 处理，
 *   禁猜测禁伪造值——runtimeParams.policy 的代码级落点）；
 * - 无占位模板 → 原样返回。
 * 绑定产物只存在于调用方内存（宿主探针层），永不回写 registry。
 */
export function resolveEndpointTemplate(template: string, values: Record<string, string>): string | null {
  const placeholders = template.match(/\{([a-zA-Z0-9_]+)\}/g) ?? []
  if (placeholders.length === 0) return template
  let resolved = template
  for (const ph of placeholders) {
    const name = ph.slice(1, -1)
    const v = values[name]
    if (typeof v !== 'string' || v === '') return null
    resolved = resolved.split(ph).join(v)
  }
  return resolved
}
