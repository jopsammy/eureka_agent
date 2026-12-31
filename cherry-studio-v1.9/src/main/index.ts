// don't reorder this file, it's used to initialize the app data dir and
// other which should be run before the main process is ready
// 2026-12-15：packaged 态最早期的 env / userData / 工程根初始化（必须早于 bootstrap 与 @main/config）
import './services/runtime/packagedBootstrap'
// eslint-disable-next-line
import './bootstrap'

import '@main/config'

import { loggerService } from '@logger'
import { electronApp, optimizer } from '@electron-toolkit/utils'
import { replaceDevtoolsFont } from '@main/utils/windowUtil'
import { app, BrowserWindow, crashReporter, ipcMain } from 'electron'
import installExtension, { REACT_DEVELOPER_TOOLS, REDUX_DEVTOOLS } from 'electron-devtools-installer'
import { isDev, isLinux, isWin } from './constant'

import process from 'node:process'
import fs from 'node:fs'

import { registerIpc } from './ipc'
import {
  buildRuntimePorts,
  getProjectRoot,
  isSelfIteration,
  resolveBridgeBaseUrl,
  resolveRuntimePortsPath,
  resolveServicePort,
  writeRuntimePorts
} from './apiServer/portSpectrum'
import { agentService, sessionService } from './services/agents'
import { schedulerService } from './services/agents/services/SchedulerService'
import { bootstrapBuiltinAgents } from './services/agents/services/builtin/BuiltinAgentBootstrap'
import { channelManager } from './services/agents/services/channels'
import { registerSessionStreamIpc } from './services/agents/services/channels/sessionStreamIpc'
// S4.5 T13：C1 IDE 面板——E1 进程内 IPC 命名空间 ide-panel:（readFile/listTree/saveFile + fs-event）
import { registerIdePanelIpc } from './services/idepanel/idePanelIpc'
import { registerHumanTerminalCleanup } from './services/idepanel/humanTerminalService'
import { wireIdePanelToEureka } from './services/idepanel/idePanelWiring'
// f29 追加波 W6-B：工程仓初始化核心 IPC（probe / init / decision 记忆）
import { registerEurekaHsgIpc } from './services/eurekaHsgIpc'
import { registerEurekaGovernancePromptIpc } from './services/eurekaGovernancePromptIpc'
import { registerEurekaProjectInitIpc } from './services/eurekaProjectInitIpc'
// f9-blackbox T4（2026-09-18 人类批准，授权条目⑥）：黑盒主进程探针层注册（add-only）
import { registerBlackboxRuntime } from './services/blackbox'
import { analyticsService } from './services/AnalyticsService'
import { apiServerService } from './services/ApiServerService'
import { bridgeProcessManager } from './services/BridgeProcessManager'
import {
  applyMadokaEnabledThroughBridge,
  flushPendingModeControl,
  hasPendingModeControl
} from './services/EurekaModeControlService'
import { createEurekaAuxServices } from './services/EurekaAuxServices'
import { eurekaLocalModelService } from './services/EurekaLocalModelService'
import { eurekaTuiLauncher } from './services/EurekaTuiLauncher'
import { eurekaLocalFetch } from './services/eurekaLocalFetch'
import { createEurekaEngageProbe } from './services/eurekaEngageProbe'
import {
  eurekaRuntimeManager,
  isLazyRuntimeEnabled,
  resolveRuntimeFlags,
  type RuntimeStepProvider
} from './services/EurekaRuntimeManager'
import {
  installEurekaRuntimeProviders,
  startFirstScreenWatcher,
  type ProviderWiringReason
} from './services/runtime/firstScreenRuntimeWiring'
import { startF34EMainActionServer, stopF34EMainActionServer } from './services/agents/services/F34EMainActionServer'
import { appMenuService } from './services/AppMenuService'
import { configManager } from './services/ConfigManager'
import { lanTransferClientService } from './services/lanTransfer'
import mcpService from './services/MCPService'
import { localTransferService } from './services/LocalTransferService'
import { nodeTraceService } from './services/NodeTraceService'
import powerMonitorService from './services/PowerMonitorService'
import { reduxService } from './services/ReduxService'
import {
  CHERRY_STUDIO_PROTOCOL,
  handleProtocolUrl,
  registerProtocolClient,
  setupAppImageDeepLink
} from './services/ProtocolClient'
import selectionService, { initSelectionService } from './services/SelectionService'
import { registerShortcuts } from './services/ShortcutService'
import { resolveEurekaInstanceTag, TrayService } from './services/TrayService'
import { versionService } from './services/VersionService'
import { windowService } from './services/WindowService'
import { initWebviewHotkeys } from './services/WebviewService'
import { EurekaBackendHealthService } from './services/EurekaBackendHealthService'
import { EurekaControlEndpoint } from './services/EurekaControlEndpoint'
import { census, createDefaultCensusDeps } from './services/EurekaInstanceCensus'
import { eurekaWindowRegistry } from './services/EurekaWindowRegistry'
import {
  createBlockingBeforeQuitHandler,
  createEurekaLifecycle,
  createSpawnExitRunner,
  deriveExitSurfaces,
  shutdownManagedRuntimeResources,
  type EurekaLifecycle,
  type EurekaTrayLike
} from './services/EurekaLifecycleBootstrap'
import { isMadokaEnabled } from './services/madokaActivity'
import { runAsyncFunction } from './utils'
import { shouldDisableSystemProxy } from './utils/proxyGate'
import { isOvmsSupported } from './services/OvmsManager'
import { extractRtkBinaries } from './utils/rtk'

const logger = loggerService.withContext('MainEntry')

// f43 P3（2026-12-03）：chatbox-only + 预热接线开关。
// 缺省 `EUREKA_LAZY_RUNTIME=0` = 现有一步全栈行为不变；仅 =1 时延后主进程 runtime 服务，
// 并在 renderer 真实首屏可交互（同一 strict 门）后触发 `ensureEurekaRuntime({trigger:'prewarm'})`。
const lazyRuntimeEnabled = isLazyRuntimeEnabled()
let deferredRuntimeServices: Promise<void> | null = null

// f48 W4-C4（2026-12-04）：eureka 生命周期装配单元（bootstrap/before-quit/will-quit 共用）。
let eurekaLifecycle: EurekaLifecycle | null = null

function resolveSelfOffset(): number | undefined {
  const raw = process.env.EUREKA_SPECTRUM_OFFSET
  if (typeof raw !== 'string' || raw.trim() === '') return undefined
  const parsed = Number(raw)
  return Number.isInteger(parsed) ? parsed : undefined
}

// H1：打包态退出托管资源关闭（bridge/runtimeManager provider/aux/localModel/TUI 精确 owned PID）。
// 绝不调用 start_dev.py / 系统 python / 裸 PY 模块名（打包态 projectRoot 无脚本会 ENOENT）。
async function shutdownManagedEurekaResources(): Promise<void> {
  const result = await shutdownManagedRuntimeResources({
    bridgeStop: () => bridgeProcessManager.stop(),
    runtimeShutdown: () => eurekaRuntimeManager.shutdown(),
    auxDispose: () => {
      eurekaAuxService?.dispose()
    },
    localModelStop: () => eurekaLocalModelService.stop(),
    tuiKill: () => eurekaTuiLauncher.kill()
  })
  if (!result.ok) {
    throw new Error(`packaged managed shutdown partial failures: ${result.errors.join('; ')}`)
  }
}

function setupEurekaLifecycle(): void {
  const selfTag = resolveEurekaInstanceTag()
  const offset = resolveSelfOffset()
  const envIsolation = process.env.EUREKA_ISOLATION
  eurekaLifecycle = createEurekaLifecycle({
    isEurekaMode: () => isMadokaEnabled(),
    resolveHandles: () => eurekaRuntimeManager.resolvedUrl(),
    selfPid: () => process.pid,
    selfTag,
    envIsolation,
    offset,
    createHealthService: (options) => new EurekaBackendHealthService(options),
    createControlEndpoint: (options) => new EurekaControlEndpoint(options),
    tray: TrayService.getInstance() as unknown as EurekaTrayLike,
    registry: eurekaWindowRegistry,
    census: () => census(createDefaultCensusDeps({ selfTag, envIsolation, offset })),
    runner: createSpawnExitRunner({ cwd: getProjectRoot(), projectRoot: getProjectRoot() }),
    startDev: { entry: 'start_dev.py' },
    // H1：打包态（app.isPackaged / EUREKA_IS_PACKAGED=1）退出不走 start_dev.py/python/裸模块名。
    isPackaged: () =>
      app.isPackaged ||
      (process.env.EUREKA_IS_PACKAGED ?? '').trim() === '1' ||
      (process.env.EUREKA_PACKAGED ?? '').trim() === '1',
    shutdownManaged: () => shutdownManagedEurekaResources(),
    // f48 W5（L1）：退出一刻按 census + runtime 派生 surfaces（J2/J4/H1「实际使用」口径）。
    // 共享组件精确定位来自 `guardian_config.instance_guard_env` 注入的 env（缺失 → BLOCKED，不杀）。
    resolveSurfaces: (censusResult) =>
      deriveExitSurfaces({
        census: censusResult,
        runtime: eurekaRuntimeManager.resolvedUrl(),
        kernelBackendEnv: process.env.EUREKA_KERNEL_BACKEND,
        opencodeDisposeOwnedAvailable: false,
        kernelGuardPath: process.env.EUREKA_KERNEL_STANDALONE_GUARD_PATH,
        bridgeGuardPath: process.env.EUREKA_BRIDGE_STANDALONE_GUARD_PATH,
        guardianPidfile: process.env.EUREKA_F34_GUARD_PIDFILE_PATH
      }).surfaces,
    // f48 W5（L2）：托盘/控制端点确认彻底退出后与 X 同构触发 Electron 退出。
    requestAppQuit: () => {
      app.isQuitting = true
      app.quit()
    },
    ipc: {
      handle: (channel, listener) => {
        ipcMain.handle(channel, listener as any)
      },
      removeHandler: (channel) => ipcMain.removeHandler(channel),
      broadcast: (channel, payload) => {
        for (const win of BrowserWindow.getAllWindows()) {
          if (!win.isDestroyed()) {
            try {
              win.webContents.send(channel, payload)
            } catch {
              /* 窗口销毁竞态：忽略 */
            }
          }
        }
      }
    },
    closeWindow: (windowId) => {
      const target =
        typeof windowId === 'number' ? BrowserWindow.fromId(windowId) : windowService.getMainWindow()
      target?.close()
    },
    requestTrayExit: () => TrayService.getInstance()?.requestEurekaExit(),
    logger: {
      info: (message, meta) => logger.info(message, meta as any),
      warn: (message, meta) => logger.warn(message, meta as any),
      error: (message, meta) => logger.error(message, meta as any)
    }
  })
  const lifecycle = eurekaLifecycle
  // f48 W5（L3）：before-quit 阻塞至编排完成（preventDefault + await + app.quit），带重入守卫。
  const blockingBeforeQuit = createBlockingBeforeQuitHandler({
    handleBeforeQuit: (reason) => lifecycle.handleBeforeQuit(reason),
    isEurekaMode: () => isMadokaEnabled(),
    requestAppQuit: () => {
      app.isQuitting = true
      app.quit()
    }
  })
  app.on('before-quit', (event) => {
    void blockingBeforeQuit(event)
  })
  void lifecycle.bootstrap().catch((error) => logger.warn('eureka lifecycle bootstrap failed', { error }))
}


/** P3 接线：api/models/agent 委托给「被延后启动的主进程服务」的真实完成，不伪造 ready。 */
function deferredServiceProvider(
  id: string,
  inspect: () => Promise<{ status: 'ok' | 'skipped' | 'degraded' | 'failed'; detail?: string; errorCode?: string }>
): RuntimeStepProvider {
  return {
    id,
    async ensure() {
      try {
        await (deferredRuntimeServices ?? Promise.resolve())
      } catch (error) {
        return {
          status: 'failed' as const,
          errorCode: 'deferred_services_failed',
          detail: `${id}: deferred main services failed: ${error instanceof Error ? error.message : String(error)}`
        }
      }
      try {
        return await inspect()
      } catch (error) {
        return {
          status: 'failed' as const,
          errorCode: 'step_threw',
          detail: `${id}: ${error instanceof Error ? error.message : String(error)}`
        }
      }
    }
  }
}

// f43 P5（2026-12-03）：activation/governance 真实 deps（治理握手读 madoka 单一状态源；首 prompt
// 经桥 create session + send prompt 真实受理）。任一失败由 provider 返 degraded，不伪造 ready。
function resolveEngageBridgeBase(): string {
  try {
    return String(resolveBridgeBaseUrl() ?? '').replace(/\/+$/, '')
  } catch {
    return ''
  }
}

// 2026-12-15 返修（F2/F3）：内核直连 base 用于携带客户端 session_id 的确定性探针 create
// （内核路由支持 session_id；桥 create 不转发，无法在 create 超时/取消后按 id 清理）。
function resolveEngageKernelBase(): string {
  try {
    const resolved = eurekaRuntimeManager.resolvedUrl()?.kernelBaseUrl
    return String(resolved || process.env.EUREKA_KERNEL_BASE_URL || '').replace(/\/+$/, '')
  } catch {
    return ''
  }
}

// madoka aux 子部分（HSG / 崔判官 CUI producer）：桥就绪后 best-effort 拉起，不阻断 eureka ready。
// 依赖注入真实 Electron app 信息（isPackaged/userData），服务本体不直连 Electron（便于单测）。
let eurekaAuxService: ReturnType<typeof createEurekaAuxServices> | null = null
function ensureEurekaAux(trigger: string): void {
  // 2026-12-29 评审：chatbox 目标显式不拉 aux（2026-12-04 回归：chatbox 不得拉 CUI producer）。
  // 门控下沉到本体（原先只在 startFirstScreenWatcher 的注入点包了一层，index.ts:684 传给
  // installEurekaRuntimeProviders 的是未门控的 → engage 路径可绕过；且裸比较未 trim，与
  // resolveRuntimeFlags() 的 trim + 缺省 'full' 不一致）。所有调用点共用这一处判定。
  if (resolveRuntimeFlags().target === 'chatbox') return
  try {
    if (!eurekaAuxService) {
      eurekaAuxService = createEurekaAuxServices({
        isPackaged: () => app.isPackaged,
        getProjectRoot,
        getUserDataDir: () => app.getPath('userData')
      })
    }
    void eurekaAuxService.ensure({ bridgeBaseUrl: resolveEngageBridgeBase(), trigger }).catch(() => {})
  } catch (error) {
    logger.warn('[eureka-aux] ensure failed (non-blocking)', { error })
  }
}

// 2026-12-15：探针控制器（真实 create+prompt 链路不变 + 有界重试/取消 + 探针会话清理，
// 避免 dummy prompt 的 question 挂起与本地 mirror 幽灵会话）。模块实现与单测见
// `services/eurekaEngageProbe.ts` / `services/__tests__/eurekaEngageProbe.test.ts`。
const eurekaEngageProbe = createEurekaEngageProbe({
  resolveBaseUrl: resolveEngageBridgeBase,
  resolveKernelBaseUrl: resolveEngageKernelBase,
  logger: {
    info: (message, meta) => logger.info(message, meta as any),
    warn: (message, meta) => logger.warn(message, meta as any),
    error: (message, meta) => logger.error(message, meta as any),
    debug: (message, meta) => logger.debug(message, meta as any)
  },
  cleanupLocalMirror: async (kernelSessionId) => {
    await sessionService.cleanupProbeKernelMirrorSession(kernelSessionId)
  }
})

async function resolveEurekaAgentForActivation(): Promise<{ agentId?: string; detail?: string }> {
  try {
    const result = (await agentService.listAgents({ limit: 100 })) as {
      agents?: Array<{ id?: string; type?: string }>
      total?: number
    }
    const agents = result?.agents ?? []
    const eureka = agents.find((a) => a?.type === 'eureka')
    if (eureka?.id) return { agentId: eureka.id }
    return { detail: `no eureka agent after bootstrap (total ${result?.total ?? agents.length})` }
  } catch (error) {
    return { detail: `listAgents failed: ${error instanceof Error ? error.message : String(error)}` }
  }
}

// enable local crash reports
crashReporter.start({
  companyName: 'EurekaAgent',
  productName: 'EurekaAgent',
  submitURL: '',
  uploadToServer: false
})

/**
 * Disable hardware acceleration if setting is enabled
 */
const disableHardwareAcceleration = configManager.getDisableHardwareAcceleration()
if (disableHardwareAcceleration) {
  app.disableHardwareAcceleration()
}

// W91 补丁 B（2026-12-02）：系统代理门控（仅显式声明时绕过，不默认关闭）。
// 死系统代理（如 127.0.0.1:7890 未运行）会让主进程 fetch 本机桥
// `net::ERR_PROXY_CONNECTION_FAILED` → madoka 同步失败 → undo 503。
// 触发：EUREKA_NO_PROXY=1 或 NO_PROXY/no_proxy 含 `*`；必须在 app ready 前追加。
if (shouldDisableSystemProxy(process.env)) {
  app.commandLine.appendSwitch('no-proxy-server')
}

/**
 * Disable chromium's window animations
 * main purpose for this is to avoid the transparent window flashing when it is shown
 * (especially on Windows for SelectionAssistant Toolbar)
 * Know Issue: https://github.com/electron/electron/issues/12130#issuecomment-627198990
 */
if (isWin) {
  app.commandLine.appendSwitch('wm-window-animations-disabled')
}

/**
 * Enable GlobalShortcutsPortal for Linux Wayland Protocol
 * see: https://www.electronjs.org/docs/latest/api/global-shortcut
 */
if (isLinux && process.env.XDG_SESSION_TYPE === 'wayland') {
  app.commandLine.appendSwitch('enable-features', 'GlobalShortcutsPortal')
}

/**
 * Set window class and name for Linux
 * This ensures the window manager identifies the app correctly on both X11 and Wayland
 */
if (isLinux) {
  app.commandLine.appendSwitch('class', 'EurekaAgent')
  app.commandLine.appendSwitch('name', 'EurekaAgent')
}

// DocumentPolicyIncludeJSCallStacksInCrashReports: Enable features for unresponsive renderer js call stacks
// EarlyEstablishGpuChannel,EstablishGpuChannelAsync: Enable features for early establish gpu channel
// speed up the startup time
// https://github.com/microsoft/vscode/pull/241640/files
app.commandLine.appendSwitch(
  'enable-features',
  'DocumentPolicyIncludeJSCallStacksInCrashReports,EarlyEstablishGpuChannel,EstablishGpuChannelAsync'
)

// E59（F14d/SB8·L1，2026-10-02）：CDP 端口 env 化 + 可用端口选取。
// 端口谱唯一真相源 = src/main/apiServer/port_spectrum.json；解析优先级 = 专用 env
// （EUREKA_CDP_PORT）> offset + base（9333）；free_scan 跳过 Windows TCP 保留段与在占口
// （9222 落保留段 9193-9292 的旧教训见下）。dev-only 门控不变。
// 变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
let resolvedCdpPort: number | null = null
// f43 P5b：测试专用 CDP 门——EUREKA_E2E_CDP=1 时才在非 dev（prebuilt/production）开启；生产默认关。
const e2eCdpEnabled = process.env.EUREKA_E2E_CDP === '1'
if (isDev || e2eCdpEnabled) {
  resolvedCdpPort = resolveServicePort('cdp')
  app.commandLine.appendSwitch('remote-debugging-port', String(resolvedCdpPort))
  // 2026-09-14 追加：开启渲染进程**原生分配采样**——上一轮只能看到 V8 heap / DOM，
  // 看不到 GB 级原生内存的分配者。开启后 Memory.getAllTimeSamplingProfile 的样本
  // 将带原生调用栈（而非仅 "<V8 Heap>"），是取 defect_stack 的唯一直接入口。
  // 变更文档：.trae/documents/20260914_模块0_OOM消融测量方法修复.md
  app.commandLine.appendSwitch('enable-heap-profiling', 'native')
}

  /**
   * E59：把本实例**实际监听端口**落盘到 runtime_ports.json（探针发现落点）。
   * CDP 特殊——`appendSwitch` 后无法改口，故以 `GET /json/version` 复验：复验通过写实际口，
   * 失败写 null（如实，不伪造——I7 器械自检）。api 口由 ApiServer onListening 自行补齐。
   *
   * F21 Wave3 F4（2026-10-07，变更档 20261007_模块0_核口漂移与实例agent缺失修复.md）：
   * api 字段**读回透传**——本函数晚于 ApiServer onListening 运行时，buildRuntimePorts
   * 构造的 ports.api=null 会在合并写中覆盖 server.ts:111 已落盘的实际口（wave3 实证
   * dev-200/dev-100 api=null 而口实际活）。读回现值显式透传 = portSpectrum「cdp/api
   * 仅显式提供才纳入」意图的落实（cdp 如实 null 语义不变）。
   */
  async function publishRuntimePorts(): Promise<void> {
    // E61（F14d/SB8·L3）：自迭代模式下**发行版也落盘** runtime_ports.json —— 其 `mode` +
    // `appVersion` 是「记录点」承载（固定版本实例以自迭代模式启动即记录点）。
    if (!isDev && !isSelfIteration() && !e2eCdpEnabled) return
    let actualCdp: number | null = null
    if (resolvedCdpPort) {
      try {
        const res = await eurekaLocalFetch(`http://127.0.0.1:${resolvedCdpPort}/json/version`, {
          signal: AbortSignal.timeout(2000)
        })
        if (res.ok) actualCdp = resolvedCdpPort
      } catch {
        actualCdp = null
      }
    }
    let prevApi: number | null = null
    try {
      const raw = JSON.parse(fs.readFileSync(resolveRuntimePortsPath(), 'utf-8')) as {
        ports?: { api?: unknown }
      }
      if (typeof raw.ports?.api === 'number' && Number.isInteger(raw.ports.api) && raw.ports.api > 0) {
        prevApi = raw.ports.api
      }
    } catch {
      /* 首写/损坏 → null */
    }
    const path = writeRuntimePorts(
      buildRuntimePorts({ appVersion: app.getVersion(), cdp: actualCdp, api: prevApi })
    )
    logger.info('runtime_ports.json written', { path, cdp: actualCdp, api: prevApi })
  }

app.on('web-contents-created', (_, webContents) => {
  webContents.session.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        'Document-Policy': ['include-js-call-stacks-in-crash-reports']
      }
    })
  })

  webContents.on('unresponsive', async () => {
    // Interrupt execution and collect call stack from unresponsive renderer
    logger.error('Renderer unresponsive start')
    const callStack = await webContents.mainFrame.collectJavaScriptCallStack()
    logger.error(`Renderer unresponsive js call stack\n ${callStack}`)
  })
})

// F-G（2026-08-29 观测面修复）：dev 与生产同样注册全局异常处理并落盘——
// 此前仅生产注册，dev 下主进程 uncaughtException 只走 Electron 默认弹窗、不留任何
// 日志（④-b 活测「JavaScript 报错弹窗」无法归因的观测面根因）。
process.on('uncaughtException', (error) => {
  logger.error('Uncaught Exception:', error)
})

process.on('unhandledRejection', (reason, promise) => {
  logger.error(`Unhandled Rejection at: ${promise} reason: ${reason}`)
})

// Check for single instance lock
if (!app.requestSingleInstanceLock()) {
  app.quit()
  process.exit(0)
} else {
  // This method will be called when Electron has finished
  // initialization and is ready to create browser windows.
  // Some APIs can only be used after this event occurs.

  void app.whenReady().then(async () => {
    // Record current version for tracking
    // A preparation for v2 data refactoring
    versionService.recordCurrentVersion()

    // E59：CDP 复验 + 运行时实际端口落盘（失败不阻断启动，仅登记）
    void publishRuntimePorts().catch((error) => logger.warn('publishRuntimePorts failed', { error }))

    // F34-E（C-2-B，2026-10-21）：外部 guard 的终止 / 上级留言动作桥。
    // loopback + ephemeral port + 随机 token；sidecar 缺失/启动失败不阻断应用启动。
    void startF34EMainActionServer()
      .then((info) =>
        logger.info('F34-E main action server ready', {
          baseUrl: info.baseUrl,
          sidecarPath: info.sidecarPath
        })
      )
      .catch((error) => logger.warn('F34-E main action server start failed', { error }))

    // F14d/SB8·F-1 批4（U-1，2026-10-03）：打包/发行版由**主进程代管桥**（与管核/CDP/API 同构）。
    // dev 由 start_dev.py 起桥（EUREKA_BRIDGE_EXTERNAL=1 或 !app.isPackaged）→ 本管理器不动作（不双起）。
    // 就绪判定 = sidecar 实际口（fail-loud）；失败仅记 ERROR（消费方兜底，不崩应用）。
    if (app.isPackaged && !lazyRuntimeEnabled) {
      // 2026-12-04：packaged 桥与 EurekaAuxServices 共用 userData 根（CUI 目录同源）。
      process.env.EUREKA_USER_DATA_DIR = app.getPath('userData')
      void bridgeProcessManager
        .ensureReadyAndWait()
        .then((ready) => {
          if (!ready) {
            logger.warn('主进程代管桥未就绪（消费方将 fail-loud）')
            return
          }
          // 桥就绪后 best-effort 拉起 madoka aux 子部分（HSG / CUI），失败不阻断应用。
          ensureEurekaAux('packaged-bridge')
        })
        .catch((error) => logger.warn('主进程代管桥失败', { error }))
    }

    initWebviewHotkeys()
    // Set app user model id for windows
    electronApp.setAppUserModelId(import.meta.env.VITE_MAIN_BUNDLE_ID || 'com.eurekaagent.app')

    // Mac: Hide dock icon before window creation when launch to tray is set
    const isLaunchToTray = configManager.getLaunchToTray()
    if (isLaunchToTray) {
      app.dock?.hide()
    }

    // Check for backup restore marker and complete restoration (highest priority, before window creation)
    const { BackupManager } = await import('./services/BackupManager')
    await BackupManager.handleStartupRestore()

    const mainWindow = windowService.createMainWindow()

    new TrayService()
    // f48 W4-C4：eureka 模式装配 health/control/tray/IPC + before-quit/will-quit 退出编排。
    setupEurekaLifecycle()

    // Setup macOS application menu
    appMenuService?.setupApplicationMenu()

    nodeTraceService.init()
    powerMonitorService.init()
    analyticsService.init()

    // Extract bundled rtk binary to ~/.cherrystudio/bin/ on first run
    extractRtkBinaries().catch((error) => {
      logger.warn('Failed to extract rtk binaries (non-fatal)', {
        error: error instanceof Error ? error.message : String(error)
      })
    })

    app.on('activate', function () {
      const mainWindow = windowService.getMainWindow()
      if (!mainWindow || mainWindow.isDestroyed()) {
        windowService.createMainWindow()
      } else {
        windowService.showMainWindow()
      }
    })

    registerShortcuts(mainWindow)

    await registerIpc(mainWindow, app)
    registerEurekaProjectInitIpc()
    registerEurekaHsgIpc()
    registerEurekaGovernancePromptIpc()
    localTransferService.startDiscovery({ resetList: true })

    replaceDevtoolsFont(mainWindow)

    // Setup deep link for AppImage on Linux
    await setupAppImageDeepLink()

    if (isDev) {
      installExtension([REDUX_DEVTOOLS, REACT_DEVELOPER_TOOLS])
        .then((name) => logger.info(`Added Extension:  ${name}`))
        .catch((err) => logger.error('An error occurred: ', err))
    }

    //start selection assistant service
    initSelectionService()

    // f43 P3（2026-12-03）：把「agents bootstrap + API server + mirror/GES + channels」收成
    // 可延后的单一服务启动函数。lazy 模式下等到 chatbox 真实首屏可交互后再跑；缺省=立即跑。
    const startDeferredRuntimeServices = async (): Promise<void> => {
      // Initialize built-in agents (sequential to avoid SQLITE_BUSY)
      // TODO: v2 lifecycle
      await bootstrapBuiltinAgents()

      // Start API server if enabled or if agents exist
      try {
        const config = await apiServerService.getCurrentConfig()
        logger.info('API server config:', config)

        // Check if there are any agents
        let shouldStart = config.enabled
        if (!shouldStart) {
          try {
            const { total } = await agentService.listAgents({ limit: 1 })
            if (total > 0) {
              shouldStart = true
              logger.info(`Detected ${total} agent(s), auto-starting API server`)
            }
          } catch (error: any) {
            logger.warn('Failed to check agent count:', error)
          }
        }

        if (shouldStart) {
          await apiServerService.start()
        }

        // Restore CherryClaw schedulers after services are ready
        await schedulerService.restoreSchedulers()

        // Register IPC handlers for session stream before starting channels
        registerSessionStreamIpc()
        // S4.5 T13：C1 IDE 面板 IPC（E1 最小集）
        registerIdePanelIpc()
        // F21 M4-B2：人类终端清理钩子（owner webContents 生命周期 → 杀其名下 PTY；
        // app before-quit → killAll。主窗口已在 whenReady 早期创建——注册时补挂既有 webContents）
        registerHumanTerminalCleanup()
        // S4.5 T14 Batch 2：C2 面板 wiring（E17 门控源 + E18 基线前置 + E6 聚合器）
        wireIdePanelToEureka()
        // f9-blackbox T4：黑盒主进程探针层（pulse/链层恒 500ms 常驻节拍 + IPC 注册；
        // 装配失败仅 log 不抛穿——黑盒不进关键路径）
        registerBlackboxRuntime()

        // Start CherryClaw channel adapters (Telegram, etc.)
        await channelManager.start()
      } catch (error: any) {
        logger.error('Failed to check/start API server:', error)
      }

      // 2026-09-20 F1：接线 T-15B 补救钩子——store 就绪后若启动决策曾吃 fallback，
      // 自愈重载真实配置并按需补启动（此前该方法全仓无调用点，补救从未生效）。
      // 非阻塞，不进关键路径。
      void reduxService.whenReady().then(async () => {
        try {
          const restarted = await apiServerService.reevaluateStartupIfFallback()
          if (restarted) {
            logger.info('API server re-evaluated after Redux store ready: started with healed config')
          }
        } catch (error: any) {
          logger.warn('API server startup re-evaluation failed:', error)
        }
      })
    }

    const runDeferredRuntimeServices = (reason: string): Promise<void> => {
      if (!deferredRuntimeServices) {
        logger.info(`[f43] starting deferred runtime services (${reason})`)
        deferredRuntimeServices = runAsyncFunction(startDeferredRuntimeServices)
      }
      return deferredRuntimeServices
    }

    // f43 P3 + H4：首屏 watcher（provider 注入抽到 installEurekaRuntimeProviders；
    // ready/timeout 与 prewarm 开/关都 setProviders；仅 ready 且 prewarm=true 做背景 prewarm）。
    const wireEurekaProviders = (reason: ProviderWiringReason): void => {
      const result = installEurekaRuntimeProviders({
        env: process.env,
        isPackaged: app.isPackaged,
        getProjectRoot,
        runtimeManager: eurekaRuntimeManager,
        deferredServiceProvider,
        apiServerRunning: () => apiServerService.isRunning(),
        agentsTotal: async () => {
          const listing = await agentService.listAgents({ limit: 1 })
          return listing?.total ?? 0
        },
        probe: eurekaEngageProbe,
        ensureEurekaAux,
        resolveEurekaAgentForActivation,
        runDeferredRuntimeServices,
        exists: (target) => fs.existsSync(target),
        logger: {
          info: (message, meta) => logger.info(message, meta as any),
          warn: (message, meta) => logger.warn(message, meta as any)
        }
      })
      logger.info('[f43] runtime providers wired', { reason, installed: result.installed, injected: result.injected })
    }

    if (lazyRuntimeEnabled) {
      startFirstScreenWatcher({
        isPackaged: app.isPackaged,
        flags: resolveRuntimeFlags(),
        runtimeManager: eurekaRuntimeManager,
        window: mainWindow,
        wireProviders: wireEurekaProviders,
        runDeferredRuntimeServices: (reason) => {
          void runDeferredRuntimeServices(reason)
        },
        // 2026-12-28：lazy 打包路径下「桥就绪 → ensureEurekaAux」被跳过（只在 !lazy 分支调），
        // 未 engage 时 HSG（星轨）永不启动 → 星轨页报「未启动：请运行 serve.py」。
        // prewarm settled（桥已起）补一次 aux ensure（best-effort；madoka 门控在服务内）。
        // chatbox 目标显式不拉 aux（2026-12-04 回归：chatbox 不得拉 CUI producer；且此处
        // onPrewarmSettled 的 madoka=false 是异步发生，不能只靠服务内读 madoka 态）。
        ensureEurekaAux,
        logger: {
          info: (message, meta) => logger.info(message, meta as any),
          warn: (message, meta) => logger.warn(message, meta as any)
        },
        onPrewarmSettled: () => {
          // 2026-12-04 回归修复：chatbox 目标由主进程强制 madoka=false（不依赖渲染层 target 透传），
          // 再对渲染层可能的 pending 做 flush 并短重试。
          if ((process.env.EUREKA_TARGET ?? '').toLowerCase() === 'chatbox') {
            void applyMadokaEnabledThroughBridge(false).catch(() => {})
          }
          const flushWithRetry = async (attempt = 0): Promise<void> => {
            await flushPendingModeControl().catch(() => {})
            if (hasPendingModeControl() && attempt < 8) {
              setTimeout(() => void flushWithRetry(attempt + 1), 1500)
            }
          }
          void flushWithRetry()
        }
      })
    } else {
      void runDeferredRuntimeServices('eager-default')
    }
  })

  registerProtocolClient(app)

  // macOS specific: handle protocol when app is already running

  app.on('open-url', (event, url) => {
    event.preventDefault()
    handleProtocolUrl(url)
  })

  const handleOpenUrl = (args: string[]) => {
    const url = args.find((arg) => arg.startsWith(CHERRY_STUDIO_PROTOCOL + '://'))
    if (url) handleProtocolUrl(url)
  }

  // for windows to start with url
  handleOpenUrl(process.argv)

  // Listen for second instance
  app.on('second-instance', (_event, argv) => {
    windowService.showMainWindow()

    // Protocol handler for Windows/Linux
    // The commandLine is an array of strings where the last item might be the URL
    handleOpenUrl(argv)
  })

  app.on('browser-window-created', (_, window) => {
    optimizer.watchWindowShortcuts(window)
  })

  app.on('before-quit', () => {
    app.isQuitting = true

    // quit selection service
    if (selectionService) {
      selectionService.quit()
    }

    lanTransferClientService.dispose()
    localTransferService.dispose()
  })

  app.on('will-quit', async () => {
    // 简单的资源清理，不阻塞退出流程
    if (isOvmsSupported) {
      const { ovmsManager } = await import('./services/OvmsManager')
      if (ovmsManager) {
        await ovmsManager.stopOvms()
      } else {
        logger.warn('Unexpected behavior: undefined ovmsManager, but OVMS should be supported.')
      }
    }

    try {
      // 2026-12-04：关机先取消桥的有界重启循环（防 owned 桥在退出窗口再被拉起成孤儿桥）。
      // stop() 幂等（置 stopped / 清定时器 / kill owned / 重置预算），重复调用安全。
      bridgeProcessManager.stop()
      // f48 W5（L5）：will-quit 兜底编排（幂等：exitStarted 已置则返回 lastResult，不重复编排；
      // before-quit 已阻塞式保证主路径，此处兜底 Electron 不 await async 监听的情形）。
      try {
        await eurekaLifecycle?.handleBeforeQuit('will-quit')
      } catch (error) {
        logger.warn('eureka will-quit orchestration fallback failed', { error })
      }
      // f48 W4-C4：停止 eureka health 轮询 + 控制在知端点（不破坏既有清理）。
      await eurekaLifecycle?.shutdown()
      // f43 robustness3：退出时按 manager 记录精确释放 owned 资源（shared attach 不动）。
      await eurekaRuntimeManager.shutdown()
      // madoka aux 子部分（HSG / CUI）：只释放本进程 spawn 的 owned，attach 的不动。
      eurekaAuxService?.dispose()
      // H1：本地降级模型（llama）与 TUI 也按自身 owned PID 精确清理（幂等）。
      await eurekaLocalModelService.stop()
      eurekaTuiLauncher.kill()
      schedulerService.stopAll()
      await channelManager.stop()
      await analyticsService.destroy()
      await mcpService.cleanup()
      await apiServerService.stop()
      await stopF34EMainActionServer()
    } catch (error) {
      logger.warn('Error cleaning up services:', error as Error)
    }

    // finish the logger
    logger.finish()
  })

  // In this file you can include the rest of your app"s specific main process
  // code. You can also put them in separate files and require them here.
}
