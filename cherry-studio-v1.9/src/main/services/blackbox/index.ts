/**
 * services/blackbox/index.ts——黑盒探针层生产装配（f9 T4，cherry 主进程侧）。
 *
 * f9 授权条目（拓扑 v4 §六，2026-09-18 人类批准，add-only = 只追加、不改既有行为）：
 * ① 本目录（新增）探针层 + IPC 注册；⑦ electron.vite.config.ts alias；
 * ⑧ tsconfig.node.json paths；⑨ GlobalEventStream.isConnected 只读访问器；
 * #23 四文件 watcher 健康访问器（watcherHost/utilityProcessHost/watcherHostClient/idePanelIpc）。
 *
 * 装配内容：
 * - 探针执行体（executors.ts 工厂 + 真实宿主 API：globalThis.fetch / node:net /
 *   perf_hooks.monitorEventLoopDelay / app.getAppMetrics+getOSProcessId / watcher 访问器）；
 * - BlackboxRuntime（runtime.ts：pulse/链层恒 500ms 常驻 + 面板层随 panelVisibility 开合）；
 * - IPC invoke 3 通道（getSnapshot / panelVisibility / exportDiagnostics[T7 已落地，见 ./export.ts]）；
 * - 真相活动注入：globalEventStream.tap（§九 单点订阅——黑盒不自建第二条 SSE）→
 *   KRL/BRG 活动 + 事件缓冲；idePanelService.onFrameEmitted → WCH/M9 活动 + 事件缓冲。
 *
 * 纪律：黑盒不进关键路径（装配失败只 log，不抛穿启动序列）；不新增 fs watcher。
 */
import { createHash } from 'node:crypto'
import {
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
  readFileSync,
  readdirSync,
  readSync,
  statSync,
  unlinkSync,
  writeFileSync
} from 'node:fs'
import { connect as netConnect } from 'node:net'
import { join } from 'node:path'
import { monitorEventLoopDelay } from 'node:perf_hooks'
import process from 'node:process'

import { loggerService } from '@logger'
import { isDev } from '@main/constant'
import { windowService } from '@main/services/WindowService'
import { app, ipcMain } from 'electron'

import { IpcChannel } from '@shared/IpcChannel'

import type { BlackboxHost, ChainFrame, DelegationSourceResult, KernelEventFields, M8TruthSource, RendererProbeSection, SessionStatus } from '@eureka/blackbox'
import { pythonJsonDumpsBytes } from '@eureka/blackbox'
import { config } from '../../apiServer/config'
import { eurekaLocalFetch } from '../eurekaLocalFetch'
import { getProjectRoot, readBridgeSidecar, resolveRuntimePortsPath } from '../../apiServer/portSpectrum'
import { apiServerService } from '../ApiServerService'
import { childSessionCoordinator, globalEventStream, sessionRelay } from '../agents/services/EurekaAgentService'
import { sessionService } from '../agents/services/SessionService'
import { eurekaInstanceLauncher } from '../EurekaInstanceLauncher'
import { gateEvaluator } from '../idepanel/gateState'
import { idePanelService } from '../idepanel/idePanelIpc'
import { bridgeRuntimeParams } from './bridgeRuntimeParams'
import { buildDelegationSample } from './delegationSampling'
import { createHttpExecutor, createInternalExecutor, createTcpExecutor } from './executors'
import { BlackboxExportError, BringupRecorder, denoiseAppLogLines, runDiagnosticsExport } from './export'
import { makeCuiHandler, makeN5Handler, makeN6Handler, makeWatcherHandler } from './handlers'
import { BlackboxRuntime } from './runtime'
import { buildAppErrorDigest, buildTargetDiagnostics } from './targetDiagnostics'
import type { AppErrorDigestReport, DiagnosticsFs, TargetDiagnosticsReport } from './targetDiagnostics'

const logger = loggerService.withContext('Blackbox')

/**
 * anyaforger-full-wiring U1a · 词汇对齐声明（仅观察、不判死）。
 *
 * 黑盒的 `SessionStatus`（idle/opening/running/stopping/succeeded/failed/cancelled/unknown）与
 * `FiveState`（ACTIVE/IDLE/ABSENT/UNKNOWN/FAILED）是**观测判定**词汇：
 * - 不冒充 canonical 四轴（lifecycle/liveness/suspend_kind/transport + terminal_resumable 三态）真相；
 * - 不参与运行期防呆（runtimeDefense=false）：不新增 kill/终止/写会话终态路径；
 * - unknown≠dead：UNKNOWN 只表示不可观测/fail-closed，绝不映射 `disconnected_confirmed`；
 * - FAILED 仅为探针观测失败，不是会话终态，不触发 terminate / 不写 lifecycle。
 */
export const BLACKBOX_LEXICON_ALIGNMENT = {
  observeOnly: true,
  canonicalTruth: false,
  runtimeDefense: false,
  sessionStatusToCanonical: {
    succeeded: 'lifecycle=completed',
    failed: 'lifecycle=failed (observation verdict; not canonical truth)',
    cancelled: 'lifecycle=interrupted+terminal_resumable=false',
    unknown: 'unknown (no evidence; unknown≠dead; not canonical lifecycle)',
    running: 'observed running (observation only; not canonical lifecycle=running)',
    idle: 'observed idle (observation only)',
    opening: 'observed opening (observation only)',
    stopping: 'observed stopping (observation only)'
  },
  fiveStateToCanonical: {
    ACTIVE: 'observed active (observation only)',
    IDLE: 'observed idle (observation only)',
    ABSENT: 'observed absent (observation only)',
    UNKNOWN: 'unobservable (unknown≠dead; never disconnected_confirmed)',
    FAILED: 'probe observation failed (not session terminal; no terminate/lifecycle write)'
  }
} as const

/** 生产单例（registerBlackboxRuntime 幂等）。 */
let runtime: BlackboxRuntime | null = null

// ---------------------------------------------------------------------------
// dist md5 指纹对（snapshot.meta.distMd5：当时跑的是哪份代码——真相锚点）
// ---------------------------------------------------------------------------

function md5OfFile(path: string): string | null {
  try {
    return createHash('md5').update(readFileSync(path)).digest('hex')
  } catch {
    return null // 缺失为 null + 由导出包 reason 承载（snapshot 契约 meta.distMd5 描述）
  }
}

function distMd5Pair(): { blackbox: string | null; idePanel: string | null } {
  // dev 形态对齐模块9 hostLifecycle 先例（appPath/.. = 仓根）；生产打包形态未覆盖 → null（诚实）
  const root = join(app.getAppPath(), '..')
  return {
    blackbox: md5OfFile(join(root, 'modules', '模块10_黑盒真相感知', 'dist', 'index.js')),
    idePanel: md5OfFile(join(root, 'modules', '模块8_IDE协同面', 'dist', 'index.js'))
  }
}

// ---------------------------------------------------------------------------
// 宿主注入面组装（internal 处理器工厂 = ./handlers.ts，harness 复用同码）
// ---------------------------------------------------------------------------

/**
 * CUI producer `f1_status.json` 数据目录（与 EurekaAuxServices.resolveCuiDataDir 同款规则）：
 * `EUREKA_CUI_DATA_DIR` 覆盖优先；packaged → `<userData>/eureka/cui`；
 * dev → `<projectRoot>/runtime/instances/<tag>/cui`（tag = EUREKA_RUNTIME_TAG ||
 * EUREKA_INSTANCE_TAG || 'dev-default'）。只读派生，不创建目录。
 */
function resolveCuiDataDir(): string {
  const envDir = (process.env.EUREKA_CUI_DATA_DIR ?? '').trim()
  if (envDir) return envDir
  if (app.isPackaged) return join(app.getPath('userData'), 'eureka', 'cui')
  const tag =
    (process.env.EUREKA_RUNTIME_TAG ?? '').trim() ||
    (process.env.EUREKA_INSTANCE_TAG ?? '').trim() ||
    'dev-default'
  return join(getProjectRoot(), 'runtime', 'instances', tag, 'cui')
}

function buildBlackboxHost(): BlackboxHost {
  const elHistogram = monitorEventLoopDelay({ resolution: 100 })
  elHistogram.enable()

  const http = createHttpExecutor((url, init) => eurekaLocalFetch(url, init))
  const tcp = createTcpExecutor(
    (host, port, timeoutMs) =>
      new Promise((resolve) => {
        const sock = netConnect({ host, port })
        const timer = setTimeout(() => {
          sock.destroy()
          resolve({ ok: false, code: 'TIMEOUT' })
        }, timeoutMs)
        sock.once('connect', () => {
          clearTimeout(timer)
          sock.destroy()
          resolve({ ok: true })
        })
        sock.once('error', (err) => {
          clearTimeout(timer)
          sock.destroy()
          resolve({ ok: false, code: (err as NodeJS.ErrnoException).code ?? 'UNKNOWN' })
        })
      })
  )

  const internal = createInternalExecutor({
    // 1.4.0（E29-β P2-C）：N5 增 apiPort/apiHost；E34（2026-09-30）apiPort 改取
    // apiServerService.getActualPort()（server.address() 真实绑定值，含顺延态）而非
    // config.peek() 配置值——导出包必须如实反映本实例真实端口，与端口 owner（pid）
    // 对账一致；未就绪/未监听 = null 不伪造（与 1.4.0 语义一致）。经服务面转发而非
    // 直连 apiServer 单例，保持测试替身化边界（server→app 是 fastify 重链）。
    N5: makeN5Handler(elHistogram, () => apiServerService.isRunning(), () => {
      return { port: apiServerService.getActualPort(), host: config.peek()?.host ?? null }
    }),
    N6: makeN6Handler({
      getMainWindow: () => windowService.getMainWindow(),
      getAppMetrics: () => app.getAppMetrics()
    }),
    'WCH-HEARTBEAT': makeWatcherHandler(() => idePanelService.getWatcherHealthSnapshot(), 6000),
    // 1.4.0（probes registry）CUI-PRODUCER：只读崔判官 producer 的 f1_status.json
    // （producer 每 10s 原子重写；陈旧/缺席/不可解析 → field_missing → UNKNOWN，不判 FAILED）。
    'CUI-PRODUCER': makeCuiHandler({
      readFile: (p) => readFileSync(p, 'utf8'),
      statMtimeMs: (p) => statSync(p).mtimeMs,
      now: () => Date.now(),
      resolveDataDir: resolveCuiDataDir
    })
  })
  return {
    executors: { http, tcp, internal },
    enabledContext: () => ({
      mode: isDev ? 'dev' : 'prod',
      // watcher_host_enabled：宿主已构建（面板至少打开过一次）即视为启用；
      // 从未构建 → 未启用 → WCH 链面 UNKNOWN（诚实：无真相面）
      watcherHostEnabled: idePanelService.getWatcherHealthSnapshot() !== null,
      implemented: true // T2 已交付端点机制（生产 8770 生效待桥接重启，探针层如实呈现）
    }),
    nowMs: () => Date.now(),
    uptimeMs: () => Math.round(process.uptime() * 1000),
    distMd5: distMd5Pair,
    // F14d/SB8·F-1·D8（probes registry 1.2.0 运行期参数化探针）：宿主探针层在执行时解析注入
    // 运行期参数。runtime.bridgeActualBase = 本实例桥**实际** base URL（读绑定者 sidecar，
    // 批2 落地 resolveBridgeActualBase()）——offset≠0（多开/自迭代）下磁盘期望口与谱观察值
    // 均非实际口，桥口寻址探针必须取此值。sidecar 缺席/未就绪 → null → 编排层落
    // not_instrumented → UNKNOWN（fail-closed，绝不静默回落静态 8770）。绑定产物只存在于
    // 主进程内存，永不回写 public/ 契约（registry.runtimeParams.policy）。解析逻辑抽至
    // ./bridgeRuntimeParams（纯 Node，可单测）。
    runtimeParams: bridgeRuntimeParams,
    // #16 判据①落地：SSE 断开事件（connected 翻转）= 通道已死判据（触点⑨ 只读访问器）
    channelAlive: () => globalEventStream.isConnected,
    sessions: {
      listSessions: async () => {
        const rows = await sessionService.listGateSessions()
        return rows.map((r) => {
          // 1.1.0 会话环分层（裁决甲）：recency 排序键 = sessions.updated_at（ISO 文本 → epoch ms；解析失败落 null 不编造）
          // 1.3.0（E29-α）：source 一并投影（listGateSessions 已回传列，零新增查询）
          // 1.8.0（E57-a）：rowId/name 一并投影——tree 重建的节点 id 与 agentName 数据面
          //（同一查询零新增；name 经导出侧 deepSanitizeExport 统一脱敏）
          const parsed = Date.parse(r.updated_at)
          return {
            agentSessionId: r.agent_session_id,
            parentSessionId: r.parent_session_id,
            updatedAtMs: Number.isFinite(parsed) ? parsed : null,
            source: r.source,
            rowId: r.id,
            name: r.name
          }
        })
      },
      listActiveKernelSessionIds: () => sessionRelay.listActiveKernelSessionIds(),
      // ChildSessionCoordinator.getStatus → { state } 投影（七态与契约 SessionStatus 同域）
      // M13 H1=A（snapshot.schema 1.9.0）：协调器终态 'cancelled'（人类/治理终止，非失败）已由模块10
      // SessionStatus 扩入契约——直接消费模块10 类型，不再窄化断言（原 `as SessionStatus`
      // 遮蔽了契约缺口；等价性由 types.ts union 与 dist 重建保证）。
      childStatus: (id): SessionStatus => childSessionCoordinator.getStatus(id).state
    },
    governance: {
      // E17 门控推送缓存反查：首个锁定中的已跟踪 root（未跟踪根不观测——登记限制）
      lockRoot: () => {
        for (const root of gateEvaluator.trackedRoots()) {
          const st = gateEvaluator.getLastState(root)
          if (st?.locked) return `${root}（${st.reason?.kind ?? 'locked'}）`
        }
        return null
      },
      // S4 阀门差分面（2026-09-21 修正调优轮）：全部 tracked root 的锁定态全集，
      // orchestrator tier3 差分 → 锁定/解锁迁移入事件流（E 区 lockRoot = 状态快照，分工不重复）
      gateStates: () =>
        gateEvaluator.trackedRoots().map((root) => {
          const st = gateEvaluator.getLastState(root)
          return { root, locked: st?.locked ?? false, reasonKind: st?.reason?.kind ?? null }
        })
    },
    // ---- 1.3.0（E29-α P0-B/P0-C）add-only 可选注入面 ----
    // M8 真相面：watcher 健康快照投影（host 未建 = null → orchestrator M8 保持 UNKNOWN 诚实）
    m8: (): M8TruthSource | null => {
      const hs = idePanelService.getWatcherHealthSnapshot()
      if (hs === null) return null
      return {
        watcherState: hs.state,
        isHung: hs.isHung,
        lastHeartbeatAtMs: hs.lastHeartbeatAtMs,
        lastFrameAtMs: hs.lastHeartbeatAtMs,
        watchedRoots: hs.lastHeartbeat?.watchedRoots ?? [],
        desiredRoots: hs.desiredRoots ?? null
      }
    },
    // 委派明细源（1.3.0 E29-α P0-C；1.7.0 E50-a 升级双口径采样）：
    // active turn 优先（原口径）；active 为空（导出天然发生在空闲窗）→ 回退最近活跃
    // 主会话采样——采样口径经 delegation.sampledFrom 显式标注，不冒充 active。
    // 返回 null = 回退后仍无任何子会话（orchestrator 落 no_active_parent）；抛错由编排层兜底 data_source_error。
    delegation: (): Promise<DelegationSourceResult | null> =>
      buildDelegationSample({
        activeKernelSessionIds: () => sessionRelay.listActiveKernelSessionIds(),
        gateRows: async () =>
          (await sessionService.listGateSessions()).map((r) => ({
            id: r.id,
            agentSessionId: r.agent_session_id,
            parentSessionId: r.parent_session_id,
            updatedAtMs: Number.isFinite(Date.parse(r.updated_at)) ? Date.parse(r.updated_at) : null
          })),
        fetchChildren: async (parentRowId) =>
          (await sessionService.listChildSessions(parentRowId)).map((k) => ({
            id: k.id ?? null,
            agentSessionId: k.agent_session_id ?? null,
            parentSessionId: k.parent_session_id ?? null,
            source: k.source ?? null,
            governanceType: k.governance_type ?? null
          })),
        childStatusOf: (childKey) => childSessionCoordinator.getStatus(childKey).state
      })
  }
}

// ---------------------------------------------------------------------------
// 真相活动注入（SSE tap 单点订阅 + watcher 帧出口）
// ---------------------------------------------------------------------------

/**
 * 核 SSE 事件 → 策略入口载荷归一（2026-09-21 修正调优轮；批5 根因① v2 解包）。
 * 只抽取枚举型非内容字段（#9 隐私：delta 文本/工具 input 一律不取）；
 * 字段名对齐 opencode schema（sessionID/callID/name/tool/finish/cost/tokens/attempt/status）。
 * 导出仅为其建立单测面（__tests__/kernelEventFields.test.ts），运行时消费方不变。
 */
export function kernelEventFields(event: unknown, atMs: number): KernelEventFields {
  const e = (event ?? {}) as Record<string, unknown>
  // 批5 根因① v2 envelope 解包（双兼容）：核 v2 事件载荷全部嵌在 data 内层
  // （{type, data:{sessionID, status, tokens, cost, finish, agent, model, callID,
  // tool, name…}, id, metadata, durable…}——opencode-v2-openapi.json）；cherry 内部
  // 事件（如 subagent-start）仍为扁平顶层形态。实证（导出包 2026-09-21 23:08）：
  // 原顶层读取除 type 外恒空——52 条 session.status 摘要恒「状态」无值、
  // step.ended 全部无 tokens/cost/finish。双层回退：v2 优先、顶层兜底。
  const v2 = typeof e.data === 'object' && e.data !== null ? (e.data as Record<string, unknown>) : null
  const str = (v: unknown): string | null => (typeof v === 'string' && v !== '' ? v : null)
  const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null)
  const tokens = (v2?.tokens ?? e.tokens ?? null) as Record<string, unknown> | null
  const error = (v2?.error ?? e.error ?? null) as Record<string, unknown> | null
  // T9-N6c（E29-β P1-A 补）：message.updated 的角色/消息 id 嵌在 data.info 内层
  // （V1 /event properties.info.role|id，实测 kernel_v2_probe.json）。枚举 id/角色非内容字段。
  const info = (v2?.info ?? e.info ?? null) as Record<string, unknown> | null
  const type = str(e.type) ?? 'unknown'
  return {
    type,
    atMs,
    sessionId: str(v2?.sessionID ?? e.sessionID),
    toolName: str(v2?.name ?? e.name) ?? str(v2?.tool ?? e.tool) ?? (type === 'session.next.shell.started' ? 'shell' : null),
    callId: str(v2?.callID ?? e.callID),
    agent: str(v2?.agent ?? e.agent),
    model: str(v2?.model ?? e.model),
    finish: str(v2?.finish ?? e.finish),
    tokensIn: num(tokens?.input),
    tokensOut: num(tokens?.output),
    cost: num(v2?.cost ?? e.cost),
    attempt: num(v2?.attempt ?? e.attempt),
    errorName: str((error as { name?: unknown } | null)?.name) ?? str(v2?.status ?? e.status),
    status: str(v2?.status ?? e.status),
    role: str(info?.role ?? v2?.role ?? e.role),
    messageId: str(info?.id ?? v2?.messageID ?? e.messageID),
    // 1.8.0（E57-d）：subagent-start/finish 声称对（cherry 内部扁平顶层形态——M1 基线
    // E1/E8 实证字段；核 v2 嵌套形态无此两键 → null 诚实）
    parentSessionId: str(e.parentSessionId),
    childSessionId: str(e.childSessionId),
    // 1.8.0（E57-c / T③ 基线对照）：本事件信封字节数——pythonJsonDumpsBytes 与 SB0 M1
    // 基线复算口径（json.dumps(ensure_ascii=False) 默认分隔符）逐字一致，运行期采样与
    // 基线表同表可比。对原始事件对象整体计量（v2 嵌套含包装层——与桥侧帧字节一致）。
    envelopeBytes: pythonJsonDumpsBytes(event)
  }
}

function wireTruthSources(orchestrator: BlackboxRuntime['orchestrator']): void {
  // U0 归一核事件（tap = 观察者语义，不主动建连——§九 单点订阅铁律）。
  // 2026-09-21 修正调优轮：逐条 append 改策略入流（eventPolicy 分类权威）——
  // delta 族聚合一行 ×N（token 刷屏根治）、里程碑/未知类型逐条成行、
  // 抑制组仅计直方图；内核 schema 自注 live-only/replayable 二分为依据。
  globalEventStream.tap((event) => {
    const atMs = Date.now()
    orchestrator.appendKernelEvent(kernelEventFields(event, atMs))
  })

  // watcher 帧（FsEventFrame：kind + path）——聚合入流（2026-09-20 人类指令，变更档
  // 20260920_模块10_启动噪声与事件聚合.md §2.2）：3s 窗内连续帧原位合并为一行 ×N，
  // 不再逐帧刷爆事件流；WCH 活跃仍经 noteActivity 全量注入（链温热/M9 真相不变）
  idePanelService.onFrameEmitted((frame) => {
    const atMs = Date.now()
    const f = frame as { kind?: unknown; path?: unknown }
    const kind = typeof f.kind === 'string' ? f.kind : 'frame'
    const path = typeof f.path === 'string' ? f.path : ''
    orchestrator.appendWatcherFrame(kind, path, atMs)
  })
}

// ---------------------------------------------------------------------------
// IPC 注册（blackbox: 命名空间，ipc.schema.json @1.1.0）
// ---------------------------------------------------------------------------

/** 显式错误码（ipc.schema errorCodes 全集四值）。 */
export const BLACKBOX_ERRORS = {
  INVALID_PAYLOAD: 'BLACKBOX_INVALID_PAYLOAD',
  PROBE_UNREACHABLE: 'BLACKBOX_PROBE_UNREACHABLE',
  EXPORT_FAILED: 'BLACKBOX_EXPORT_FAILED',
  UNKNOWN_CHANNEL: 'BLACKBOX_UNKNOWN_CHANNEL'
} as const

export class BlackboxError extends Error {
  constructor(
    public readonly code: string,
    message: string
  ) {
    super(`[${code}] ${message}`)
    this.name = 'BlackboxError'
  }
}

function registerBlackboxIpc(rt: BlackboxRuntime, bringup: BringupRecorder): void {
  ipcMain.handle(IpcChannel.Blackbox_GetSnapshot, async () => {
    // 渲染层 IPC 活动 = RND 真实活动注入
    rt.orchestrator.noteActivity('RND', Date.now())
    return { snapshot: await rt.orchestrator.getSnapshot() }
  })

  ipcMain.handle(IpcChannel.Blackbox_PanelVisibility, async (_event, payload: unknown) => {
    rt.orchestrator.noteActivity('RND', Date.now())
    const open = (payload as { open?: unknown })?.open
    if (typeof open !== 'boolean') {
      throw new BlackboxError(BLACKBOX_ERRORS.INVALID_PAYLOAD, 'blackbox:panelVisibility 载荷校验失败：open 须为 boolean')
    }
    rt.handlePanelVisibility(open)
    return { applied: true }
  })

  // 1.2.0（E29-α P0-A）：渲染层健康上报（ipc.schema.json @1.2.0）。观测非关键路径——
  // 渲染层 fire-and-forget；此处只存末次值（ingestRendererReport 内部拒非法载荷不抛穿）。
  ipcMain.handle(IpcChannel.Blackbox_RenderReport, async (_event, payload: unknown) => {
    const report = (payload as { report?: unknown } | null | undefined)?.report
    if (report === null || typeof report !== 'object' || typeof (report as { asOfMs?: unknown }).asOfMs !== 'number' || !Number.isFinite((report as { asOfMs: number }).asOfMs)) {
      throw new BlackboxError(BLACKBOX_ERRORS.INVALID_PAYLOAD, 'blackbox:renderReport 载荷校验失败：report.asOfMs 须为有限数')
    }
    rt.orchestrator.noteActivity('RND', Date.now()) // 渲染层上报到达 = RND 真实活动注入
    rt.orchestrator.ingestRendererReport(report as RendererProbeSection)
    return { accepted: true }
  })

  // T7 已落地（P6，./export.ts）：诊断导出包四件 + 脱敏进度推送（#9/#19）。
  // 导出失败只回契约错误码（BLACKBOX_EXPORT_FAILED），不抛穿未分类异常。
  ipcMain.handle(IpcChannel.Blackbox_ExportDiagnostics, async (_event, payload: unknown) => {
    rt.orchestrator.noteActivity('RND', Date.now())
    const targetDir = (payload as { targetDir?: unknown })?.targetDir
    if (typeof targetDir !== 'string' || targetDir.trim().length === 0) {
      throw new BlackboxError(BLACKBOX_ERRORS.INVALID_PAYLOAD, 'blackbox:exportDiagnostics 载荷校验失败：targetDir 须为非空字符串')
    }
    const emitProgress = (stage: 'sanitizing' | 'sanitized' | 'exported', atMs: number) => {
      try {
        const win = windowService.getMainWindow()
        if (win && !win.isDestroyed()) win.webContents.send(IpcChannel.Blackbox_ExportProgress, { stage, atMs })
      } catch {
        // 进度是反馈不是真相：窗口销毁等推送失败不阻断导出（#19 一次性事件驱动）
      }
    }
    try {
      return await runDiagnosticsExport(
        {
          getSnapshot: () => rt.orchestrator.getSnapshot(),
          bringup,
          nowMs: () => Date.now(),
          emitProgress,
          appLogTail: readAppLogTail,
          // F21 R9-1a：来源实例标识——与 R8-3 徽标 / EurekaInstance_GetInfo IPC 同一单例
          // 同一方法（单一真相源）；源抛异常由 safeInstanceInfo 兜为诚实缺席，不炸导出。
          instanceInfo: () => eurekaInstanceLauncher.getInstanceInfo(),
          // 2026-12-20（模块10 导出增强）：实机诊断面（只读、fail-open；导出侧再有 2s 保护）
          targetDiagnostics: collectRealTargetDiagnostics,
          appErrorDigest: collectRealAppErrorDigest
        },
        targetDir
      )
    } catch (e) {
      if (e instanceof BlackboxExportError) {
        throw new BlackboxError(e.code, e.message)
      }
      throw new BlackboxError(BLACKBOX_ERRORS.EXPORT_FAILED, `诊断导出失败：${String(e)}`)
    }
  })
}

// ---------------------------------------------------------------------------
// P2-A 崩溃前环形落盘（1.4.0 E29-β；主进程装配期定时器，保留最近 240 份）
// ---------------------------------------------------------------------------

const RING_INTERVAL_MS = 30_000
/**
 * 保留帧数 240（30s/帧 ≈ 2h，覆盖 2026-12-15 事故窗 13:22–14:10 ~48min 及前后余量）。
 * 容量依据：实测单帧 ring JSON ≈ 90.6KB（2026-12-15 17:18–17:22 十帧 90603–90608B），
 * 240 帧 ≈ 21.7MB/userData（每 30s 写 ~90KB ≈ 3KB/s）；原值 10（≈5min）事故后已无法复盘。
 * 依据 = `.trae/documents/20261215_模块10_blackbox判别与历史窗口修复.md`。
 */
const RING_KEEP = 240

/**
 * 每 30s 把精简（全量）快照写 userData/blackbox_ring/ring_<ts>.json，保留最近 RING_KEEP 份。
 * 目的 = 主进程崩溃/挂起时导出器（同体）无法导出时的崩溃前证据（设计档 §2.3 P2-A/G1）。
 * 只 log 不抛穿（黑盒不进关键路径）。注意：本定时器在主进程装配层，不属模块10 链面
 * 「零周期定时器」纪律范围（该纪律约束链面渲染层，见模块10 AGENTS.md §3.4）。
 */
function startBlackboxRing(rt: BlackboxRuntime): void {
  const dir = join(app.getPath('userData'), 'blackbox_ring')
  setInterval(() => {
    void (async () => {
      try {
        const snap = await rt.orchestrator.getSnapshot()
        mkdirSync(dir, { recursive: true })
        writeFileSync(join(dir, `ring_${Date.now()}.json`), JSON.stringify(snap), 'utf8')
        const files = readdirSync(dir).filter((f) => f.startsWith('ring_') && f.endsWith('.json')).sort()
        for (const f of files.slice(0, Math.max(0, files.length - RING_KEEP))) {
          try {
            unlinkSync(join(dir, f))
          } catch {
            // 单份删除失败不影响其余；下轮重试
          }
        }
      } catch (e) {
        logger.warn(`[blackbox] ring 落盘失败（不进关键路径）：${String(e)}`)
      }
    })()
  }, RING_INTERVAL_MS)
}

/**
 * 主进程文件日志尾（1.4.0 E29-β P2-B/G8；1.7.0 E50-c 去噪）：读 userData/logs 下最新
 * app.*.log，**先滤 2Hz `isRunning check` debug 噪声行再取尾 maxLines**（窄规则见
 * export.ts isAppLogNoiseLine——SA0 实证噪声占 200 行预算 88%），并回传统计三计数
 * （raw_tail / noise_filtered / kept——去噪透明可审计）。只读、失败不抛（返回 null 形态
 * 说明由导出侧承载）；逐行脱敏由导出侧 buildAppLogTail 统一执行。
 */
export function readAppLogTail(maxLines: number): import('./export').AppLogTailResult {
  try {
    const dir = join(app.getPath('userData'), 'logs')
    const files = readdirSync(dir)
      .filter((f) => f.startsWith('app.') && f.endsWith('.log'))
      .sort()
    if (files.length === 0) return { lines: [], rawTailCount: 0, noiseFiltered: 0 }
    const content = readFileSync(join(dir, files[files.length - 1]), 'utf8')
    const rawTail = content.split(/\r?\n/).slice(-maxLines * 12) // 先滤后取尾：读大尾窗供过滤后仍有满额信息行（12x 余量 = 88% 噪声基线的 8x+ 安全线）
    const { kept, noiseFiltered } = denoiseAppLogLines(rawTail)
    return { lines: kept.slice(-maxLines), rawTailCount: rawTail.length, noiseFiltered }
  } catch (e) {
    return { lines: [`[blackbox] app log tail 读取失败：${String(e)}`], rawTailCount: 0, noiseFiltered: 0 }
  }
}

// ---------------------------------------------------------------------------
// 2026-12-20（模块10 导出增强）：目标机诊断 / 错误摘要生产采集（只读、fail-open）
// ---------------------------------------------------------------------------

function readNodeFileTail(
  path: string,
  maxBytes: number
): { text: string; bytesRead: number; truncated: boolean; size: number } | null {
  try {
    const st = statSync(path)
    if (!st.isFile()) return null
    const size = st.size
    const start = Math.max(0, size - maxBytes)
    const length = size - start
    if (length <= 0) return { text: '', bytesRead: 0, truncated: start > 0, size }
    const fd = openSync(path, 'r')
    try {
      const buf = Buffer.alloc(length)
      const bytesRead = readSync(fd, buf, 0, length, start)
      return { text: buf.subarray(0, bytesRead).toString('utf8'), bytesRead, truncated: start > 0, size }
    } finally {
      closeSync(fd)
    }
  } catch {
    return null
  }
}

const nodeDiagnosticsFs: DiagnosticsFs = {
  exists: (p) => {
    try {
      return existsSync(p)
    } catch {
      return false
    }
  },
  stat: (p) => {
    try {
      const s = statSync(p)
      return { isDirectory: s.isDirectory(), isFile: s.isFile(), size: s.size, mtimeMs: s.mtimeMs }
    } catch {
      return null
    }
  },
  readDir: (p) => {
    try {
      return readdirSync(p, { withFileTypes: true }).map((d) => ({
        name: d.name,
        isDirectory: d.isDirectory(),
        isFile: d.isFile()
      }))
    } catch {
      return null
    }
  },
  readFile: (p) => {
    try {
      return readFileSync(p, 'utf8')
    } catch {
      return null
    }
  },
  readFileTail: readNodeFileTail
}

/** 安全 TCP connect 探测本机端口（400ms 超时，不抛；ECONNREFUSED=false，其它失败 null+reason）。 */
function probeLocalTcp(port: number): Promise<{ listening: boolean | null; method: string; reason: string | null }> {
  return new Promise((resolve) => {
    let settled = false
    let timer: ReturnType<typeof setTimeout> | undefined
    const sock = netConnect({ host: '127.0.0.1', port })
    const finish = (listening: boolean | null, reason: string | null): void => {
      if (settled) return
      settled = true
      if (timer !== undefined) clearTimeout(timer)
      try {
        sock.destroy()
      } catch {
        // ignore
      }
      resolve({ listening, method: 'tcp_connect', reason })
    }
    timer = setTimeout(() => finish(null, 'timeout'), 400)
    sock.once('connect', () => finish(true, null))
    sock.once('error', (err) => {
      const code = (err as NodeJS.ErrnoException).code
      if (code === 'ECONNREFUSED') finish(false, code)
      else finish(null, typeof code === 'string' && code !== '' ? code : 'connect_error')
    })
    sock.on('error', () => {
      // 迟到错误不得升级为 uncaught；finish 已幂等
    })
  })
}

function resolveRuntimeRootForDiagnostics(): string | null {
  const envRoot = (process.env.EUREKA_RUNTIME_ROOT ?? '').trim()
  if (envRoot !== '') return envRoot
  const resources = (process as unknown as { resourcesPath?: unknown }).resourcesPath
  if (typeof resources === 'string' && resources.trim() !== '') return join(resources, 'runtime')
  try {
    return join(getProjectRoot(), 'resources', 'runtime')
  } catch {
    return null
  }
}

function readUserDataDirSafe(): string | null {
  try {
    const p = app.getPath('userData')
    if (typeof p === 'string' && p.trim() !== '') return p
  } catch {
    // fallback env
  }
  const env = (process.env.EUREKA_USER_DATA_DIR ?? '').trim()
  return env !== '' ? env : null
}

function readAppVersionSafe(): string | null {
  try {
    const v = app.getVersion()
    return typeof v === 'string' && v.trim() !== '' ? v : null
  } catch {
    return null
  }
}

function readIsPackagedSafe(): boolean | null {
  try {
    return typeof app.isPackaged === 'boolean' ? app.isPackaged : null
  } catch {
    return null
  }
}

async function collectRealTargetDiagnostics(): Promise<TargetDiagnosticsReport> {
  let runtimePorts: unknown = null
  let runtimePortsReason: string | null = null
  try {
    const raw = readFileSync(resolveRuntimePortsPath(), 'utf8')
    runtimePorts = JSON.parse(raw) as unknown
  } catch (e) {
    const code = (e as NodeJS.ErrnoException | null)?.code
    runtimePortsReason = code === 'ENOENT' ? 'runtime_ports_missing' : 'runtime_ports_unreadable'
  }
  let bridgeSidecar: Record<string, unknown> | null = null
  try {
    const sc = readBridgeSidecar()
    if (sc !== null && typeof sc === 'object') bridgeSidecar = sc as Record<string, unknown>
  } catch {
    bridgeSidecar = null
  }
  let instanceInfo: { instanceTag: string; mode: string; spectrumOffset: number } | null = null
  try {
    const info = eurekaInstanceLauncher.getInstanceInfo()
    if (info !== null && typeof info === 'object' && typeof info.instanceTag === 'string' && info.instanceTag !== '') {
      instanceInfo = { instanceTag: info.instanceTag, mode: info.mode, spectrumOffset: info.spectrumOffset }
    }
  } catch {
    instanceInfo = null
  }
  const modulesRootEnv = (process.env.EUREKA_MODULES_DIR ?? '').trim()
  return buildTargetDiagnostics({
    now: () => Date.now(),
    env: process.env,
    app: {
      version: readAppVersionSafe(),
      isPackaged: readIsPackagedSafe(),
      platform: process.platform,
      arch: process.arch
    },
    instanceInfo,
    runtimeRoot: resolveRuntimeRootForDiagnostics(),
    modulesRoot: modulesRootEnv !== '' ? modulesRootEnv : null,
    userDataDir: readUserDataDirSafe(),
    fs: nodeDiagnosticsFs,
    runtimePorts,
    runtimePortsReason,
    bridgeSidecar,
    probePort: probeLocalTcp
  })
}

async function collectRealAppErrorDigest(): Promise<AppErrorDigestReport> {
  const userDataDir = readUserDataDirSafe()
  const logsDir = userDataDir !== null ? join(userDataDir, 'logs') : null
  return buildAppErrorDigest({ now: () => Date.now(), logsDir, fs: nodeDiagnosticsFs })
}

// ---------------------------------------------------------------------------
// 装配入口（main/index.ts 启动序列调用，授权条目⑥）
// ---------------------------------------------------------------------------

/** f9 T4 装配：黑盒探针层注册（幂等；失败只 log 不抛穿——黑盒不进关键路径）。 */
export function registerBlackboxRuntime(): void {
  if (runtime) return
  try {
    // T7：bringup 有界缓冲（orchestrator 消费侧；容量论证见 20260918_模块10_诊断导出.md §一）
    const bringup = new BringupRecorder(Date.now())
    const rt = new BlackboxRuntime({
      host: buildBlackboxHost(),
      emitFrame: (channel, frame) => {
        const win = windowService.getMainWindow()
        if (win && !win.isDestroyed()) win.webContents.send(channel, frame)
        // 链帧过手处挂 bringup 观察者（只读记录，零副作用）
        if (channel === IpcChannel.Blackbox_Chain) bringup.observeChainFrame(frame as ChainFrame)
      },
      log: (line) => logger.warn(line)
    })
    runtime = rt
    wireTruthSources(rt.orchestrator)
    registerBlackboxIpc(rt, bringup)
    rt.start()
    startBlackboxRing(rt) // 1.4.0（E29-β P2-A）：崩溃前环形落盘（30s / 保留 RING_KEEP=240 份；见 RING_KEEP 注）
    logger.info('blackbox runtime registered（pulse/链层恒 500ms；面板层随 panelVisibility 开合）')
  } catch (e) {
    logger.error(`[blackbox] 装配失败（不进关键路径，主流程不受影响）：${String(e)}`)
  }
}
