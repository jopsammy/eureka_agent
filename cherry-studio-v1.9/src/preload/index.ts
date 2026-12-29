// T14.5：IdePanel* 19 类型投影已迁出至模块8（@eureka/ide-panel），此处 type-only 消费
import type {
  IdePanelFsEventFrame,
  IdePanelGateChangeFrame,
  IdePanelGateStateResult,
  IdePanelListTreeResult,
  IdePanelPanelTraceEvent,
  IdePanelReadFileResult,
  IdePanelRevealResult,
  IdePanelSaveFileResult,
  IdePanelSearchOpts,
  IdePanelSearchResult,
  IdePanelSessionDiffResult,
  IdePanelTerminalStreamEvent,
  IdePanelWatcherHealthFrame,
  IdePanelWatchRootsResult
} from '@ide-panel/governance'
// ---- F21 M4-B2 人类终端（2026-10-09）：契约提案 ipc 1.0.0→1.1.0 / types 1.1.0→1.2.0
//（Geass 落盘；本批零 public/ 写入）。dist 未重建期以**局部结构类型**承载（M4-S
// `diffable` 同款临时态）——落盘 + M4-C dist 重建后收敛为 @ide-panel/governance 投影。
// 变更档 = .trae/documents/20261009_模块8_人类终端实现.md §3.3 阻断项②。
/** ide-panel:terminal-spawn 请求（契约 §3.5：cols 20..500 / rows 5..200 / cwd 可选）。 */
interface IdePanelHumanTerminalSpawnOpts {
  cols: number
  rows: number
  cwd?: string
}
/** ide-panel:terminal-spawn 响应（terminal_id = 主进程 PTY id，ht- 前缀）。 */
interface IdePanelHumanTerminalSpawnResult {
  terminal_id: string
  pid: number
  cols: number
  rows: number
  shell: string
}
/** write/resize 响应（applied 恒 true——失败经 [IDE_PANEL_*] reject 承载）。 */
interface IdePanelHumanTerminalApplyResult {
  applied: true
}
/** kill 响应（幂等：已不存在 → killed:false 不报错）。 */
interface IdePanelHumanTerminalKillResult {
  killed: boolean
}
/** ide-panel:human-terminal-event 推送帧（两态互斥：data / exit_code 不同帧——契约 §3.5）。 */
type IdePanelHumanTerminalStreamEvent =
  | { terminal_id: string; data: string; event_id: string }
  | { terminal_id: string; exit_code: number; signal?: number; event_id: string }
// 2026-12-05 PDF 浏览二进制通道：模块8 dist 尚未重建（dist/types.d.ts 滞后于 src/types.ts），
// 与上方人类终端同法以局部结构类型承载；dist 重建后可收敛为 '@ide-panel/governance' 投影。
// 通道 = 字面量 'ide-panel:read-file-binary'；请求 { path }；响应见组级契约。
interface IdePanelReadFileBinaryResult {
  dataBase64: string
  mime: string
  stat: { mtimeMs: number; size: number }
  hash: string
}
// f9-blackbox T4（2026-09-18，授权条目③+⑧）：blackbox 帧/快照类型 type-only 消费
//（模块10 dist 投影；type-only = 编译期擦除，运行时零引用——depDag 反向 allowlist 已列入）
import type { BlackboxSnapshot, ChainFrame, PulseFrame, RendererProbeSection } from '@eureka/blackbox'
import type { GovernanceChildStatusResult, PermissionUpdate, U6Signal } from '@shared/agents/types'
// F21 E4（2026-10-05）：E60 多开产品内入口——payload 类型 type-only 自主进程服务
//（编译期擦除、运行时零引用；跨区 type-only 先例 = '../renderer/src/types/selectionTypes'）
import type {
  EurekaAwaitReadyResult,
  EurekaConfigSeedPayload,
  EurekaInstanceInfo,
  EurekaIpcEnvelope,
  EurekaSeedReadResult,
  EurekaSpawnMode,
  EurekaSpawnPreview,
  EurekaSpawnResult
} from '../main/services/EurekaInstanceLauncher'
// f42 P1.9（2026-11-26）：TUI 一键拉起载荷类型（type-only = 编译期擦除、运行时零引用）
import type { EurekaTuiSpawnPreview, EurekaTuiSpawnResult } from '../main/services/EurekaTuiLauncher'
// f44 F44-A（2026-12-02）：本地降级模型状态/探测载荷类型（type-only = 编译期擦除、运行时零引用）
import type { LocalModelProbe, LocalModelStatus } from '../main/services/EurekaLocalModelService'
// f43 P1（2026-12-03）：运行时协调器载荷类型（type-only = 编译期擦除、运行时零引用）
import type {
  EnsureEurekaRuntimeOptions,
  EurekaRuntimeIpcEnvelope,
  RuntimeEventRecord,
  RuntimeHandle
} from '../main/services/EurekaRuntimeManager'
import type {
  EurekaFileObject,
  EurekaFilesIpcEnvelope,
  EurekaFilesListQuery,
  EurekaFilesUploadOptions
} from '../main/services/EurekaFilesService'
// 2026-12-08 模块7：议会提示词快照类型（type-only = 编译期擦除、运行时零引用）
import type { EurekaCouncilPromptSnapshot } from '../main/services/EurekaCouncilPromptService'
// 1.0.0-k：跨窗口档位变更事件载荷类型（type-only = 编译期擦除、运行时零引用）
import type { EurekaTierChangedPayload } from '../main/services/EurekaModeControlService'
// 1.0.0-c（2026-12-19）：诊断导出结果类型（type-only = 编译期擦除、运行时零引用）
import type { EurekaDiagnosticsResult } from '../main/services/EurekaDiagnostics'
// 2026-12-10 模块0：MCP 服务器管理快照/配置类型（type-only = 编译期擦除、运行时零引用）
import type {
  EurekaMcpIpcEnvelope,
  McpArtifactResult,
  McpDiagnostics,
  McpNormalizedResult,
  McpPromptsResult,
  McpResourcesResult,
  McpServerConfig,
  McpSnapshot,
  McpTestResult
} from '../main/services/EurekaMcpService'
// f45 P12（2026-12-03）：自定义代理注册表载荷类型（type-only = 编译期擦除、运行时零引用）
import type {
  EurekaAgentBindRequest,
  EurekaAgentCreateRequest,
  EurekaAgentIpcEnvelope,
  EurekaAgentRecord,
  EurekaAgentTool,
  EurekaAgentUpdateRequest,
  EurekaProviderCatalog
} from '../main/services/EurekaAgentRegistryService'
// 2026-12-09 上下文用量：模型上下文上限只读投影（type-only = 编译期擦除、运行时零引用）
import type { ProviderLimitsMap } from '../main/services/agents/services/prokaryonProviderContract'
import type {
  EurekaGovernancePromptDefault,
  EurekaGovernancePromptEntry,
  EurekaGovernancePromptFamily,
  EurekaGovernancePromptResetResult,
  EurekaGovernancePromptResetTarget,
  EurekaGovernancePromptSnapshot
} from '../main/services/EurekaGovernancePromptService'
import type {
  EurekaProjectDecision,
  EurekaProjectInitProgressEvent,
  EurekaProjectInitResult,
  EurekaProjectIpcEnvelope,
  EurekaProjectProbeResult
} from '../main/services/EurekaProjectInitService'
import type { TokenUsageData } from '@cherrystudio/analytics-client'
import { electronAPI } from '@electron-toolkit/preload'
import type { SpanEntity, TokenUsage } from '@mcp-trace/trace-core'
import type { SpanContext } from '@opentelemetry/api'
import type { GitBashPathInfo, UpgradeChannel } from '@shared/config/constant'
import type { LogLevel, LogSourceWithContext } from '@shared/config/logger'
import type {
  FileChangeEvent,
  LanClientEvent,
  LanFileCompleteMessage,
  LanHandshakeAckMessage,
  LocalTransferConnectPayload,
  LocalTransferState,
  WebviewKeyEvent
} from '@shared/config/types'
import type { MCPServerLogEntry } from '@shared/config/types'
import type { ExternalAppInfo } from '@shared/externalApp/types'
import { IpcChannel } from '@shared/IpcChannel'
import type { Notification } from '@types'
import type {
  AddMemoryOptions,
  AssistantMessage,
  FileListResponse,
  FileMetadata,
  FileUploadResponse,
  GetApiServerStatusResult,
  KnowledgeBaseParams,
  KnowledgeItem,
  KnowledgeSearchResult,
  MCPServer,
  MemoryConfig,
  MemoryListOptions,
  MemorySearchOptions,
  OcrProvider,
  OcrResult,
  Provider,
  RestartApiServerStatusResult,
  S3Config,
  Shortcut,
  StartApiServerStatusResult,
  StopApiServerStatusResult,
  SupportedOcrFile,
  ThemeMode,
  WebDavConfig
} from '@types'
import type { OpenDialogOptions } from 'electron'
import { contextBridge, ipcRenderer, shell, webUtils } from 'electron'
import type { CreateDirectoryOptions } from 'webdav'

import type { ActionItem } from '../renderer/src/types/selectionTypes'

type DirectoryListOptions = {
  recursive?: boolean
  maxDepth?: number
  includeHidden?: boolean
  includeFiles?: boolean
  includeDirectories?: boolean
  maxEntries?: number
  searchPattern?: string
}

export function tracedInvoke(channel: string, spanContext: SpanContext | undefined, ...args: any[]) {
  if (spanContext) {
    const data = { type: 'trace', context: spanContext }
    return ipcRenderer.invoke(channel, ...args, data)
  }
  return ipcRenderer.invoke(channel, ...args)
}

// Custom APIs for renderer
// f14 SB4b / O1（2026-10-01）：导出供测试直取暴露面（contextBridge 捕获亦可）。运行时行为不变。
// f29 W6-B：eurekaProject IPC 信封拆包（主进程返回 {success,data,error}，preload 对 renderer 暴露纯结果）
const unwrapEurekaProject = async <T>(
  pending: Promise<EurekaProjectIpcEnvelope<T>>
): Promise<T> => {
  const envelope = await pending
  if (!envelope || envelope.success !== true) {
    throw new Error(envelope?.error?.message ?? 'eureka-project IPC failed')
  }
  return envelope.data as T
}

// 2026-12-14 WP-D：三族治理提示词 IPC 信封拆包（失败抛 Error；成功返回 typed 结果）。
const unwrapEurekaGovernancePrompt = async <T>(
  pending: Promise<EurekaProjectIpcEnvelope<T>>
): Promise<T> => {
  const envelope = await pending
  if (!envelope || envelope.success !== true) {
    throw new Error(envelope?.error?.message ?? 'eureka-governance-prompt IPC failed')
  }
  return envelope.data as T
}

// f44 F44-A（2026-12-02）：本地模型 IPC 信封拆包（失败抛 Error；成功返回 typed 结果）。
const unwrapEurekaLocalModel = async <T>(pending: Promise<EurekaIpcEnvelope<T>>): Promise<T> => {
  const envelope = await pending
  if (!envelope || envelope.success !== true) {
    throw new Error(envelope?.error ?? 'eureka-local-model IPC failed')
  }
  return envelope.data as T
}

// f43 P1（2026-12-03）：运行时协调器 IPC 信封拆包（失败抛 Error；成功返回 typed 结果）。
const unwrapEurekaRuntime = async <T>(pending: Promise<EurekaRuntimeIpcEnvelope<T>>): Promise<T> => {
  const envelope = await pending
  if (!envelope || envelope.success !== true) {
    throw new Error(envelope?.error ?? 'eureka-runtime IPC failed')
  }
  return envelope.data as T
}

// f48 W4-C4（2026-12-04）：eureka 托盘/退出/健康 IPC 暴露面。
// 测试自省通道仅在 EUREKA_TEST_HOOKS=1 暴露；非 test env 时 window.eureka.test 不存在（FC13）。
const EUREKA_TEST_HOOKS_ENABLED = process.env.EUREKA_TEST_HOOKS === '1'

export interface EurekaTrayHealthPayload {
  state: 'orange' | 'gray'
  snapshot?: unknown
}

export interface EurekaTestHooks {
  requestClose(windowId?: number): Promise<unknown>
  tray: {
    invoke(action: string): Promise<unknown>
    describe(): Promise<unknown>
  }
  exit: {
    request(scope?: string): Promise<unknown>
  }
  window: {
    describe(): Promise<unknown>
  }
  describe(): Promise<unknown>
}

export interface EurekaApi {
  getHealth(): Promise<EurekaTrayHealthPayload>
  onHealthChange(callback: (payload: EurekaTrayHealthPayload) => void): () => void
  hideAll(): Promise<unknown>
  showAll(): Promise<unknown>
  test?: EurekaTestHooks
}

// 思考档位（2026-12-10，reasoning-level-control）：桥代理核 provider catalog 的只读形状
// （脱敏；无 options 值）。renderer 经 `window.api.eurekaProviderCatalog.get()` 消费。
// 注：与注册表 `EurekaAgentRegistryService.EurekaProviderCatalog` 区分（后者仅 models/variants
// 少 capabilities；本面 add-only 带 model_variants / model_capabilities）。
export interface EurekaReasoningCatalogCapability {
  supported: boolean
  levels: string[]
  closable: boolean
  approximate: Record<string, string>
  source: string
}

export interface EurekaReasoningCatalogEntry {
  models: string[]
  variants: string[]
  default_variant: string | null
  unknown_variant_policy: string
  model_variants: Record<string, string[]>
  model_default_variant: Record<string, string | null>
  model_capabilities: Record<string, EurekaReasoningCatalogCapability>
}

export interface EurekaReasoningCatalog {
  providers: Record<string, EurekaReasoningCatalogEntry>
}

export const api = {
  getAppInfo: () => ipcRenderer.invoke(IpcChannel.App_Info),
  getDiskInfo: (directoryPath: string): Promise<{ free: number; size: number } | null> =>
    ipcRenderer.invoke(IpcChannel.App_GetDiskInfo, directoryPath),
  reload: () => ipcRenderer.invoke(IpcChannel.App_Reload),
  quit: () => ipcRenderer.invoke(IpcChannel.App_Quit),
  setProxy: (proxy: string | undefined, bypassRules?: string) =>
    ipcRenderer.invoke(IpcChannel.App_Proxy, proxy, bypassRules),
  checkForUpdate: () => ipcRenderer.invoke(IpcChannel.App_CheckForUpdate),
  quitAndInstall: () => ipcRenderer.invoke(IpcChannel.App_QuitAndInstall),
  setLanguage: (lang: string) => ipcRenderer.invoke(IpcChannel.App_SetLanguage, lang),
  setEnableSpellCheck: (isEnable: boolean) => ipcRenderer.invoke(IpcChannel.App_SetEnableSpellCheck, isEnable),
  setSpellCheckLanguages: (languages: string[]) => ipcRenderer.invoke(IpcChannel.App_SetSpellCheckLanguages, languages),
  setLaunchOnBoot: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetLaunchOnBoot, isActive),
  setLaunchToTray: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetLaunchToTray, isActive),
  setTray: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetTray, isActive),
  setTrayOnClose: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetTrayOnClose, isActive),
  setTestPlan: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetTestPlan, isActive),
  setTestChannel: (channel: UpgradeChannel) => ipcRenderer.invoke(IpcChannel.App_SetTestChannel, channel),
  setTheme: (theme: ThemeMode) => ipcRenderer.invoke(IpcChannel.App_SetTheme, theme),
  handleZoomFactor: (delta: number, reset: boolean = false) =>
    ipcRenderer.invoke(IpcChannel.App_HandleZoomFactor, delta, reset),
  setAutoUpdate: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetAutoUpdate, isActive),
  select: (options: Electron.OpenDialogOptions) => ipcRenderer.invoke(IpcChannel.App_Select, options),
  hasWritePermission: (path: string) => ipcRenderer.invoke(IpcChannel.App_HasWritePermission, path),
  resolvePath: (path: string) => ipcRenderer.invoke(IpcChannel.App_ResolvePath, path),
  isPathInside: (childPath: string, parentPath: string) =>
    ipcRenderer.invoke(IpcChannel.App_IsPathInside, childPath, parentPath),
  setAppDataPath: (path: string) => ipcRenderer.invoke(IpcChannel.App_SetAppDataPath, path),
  getDataPathFromArgs: () => ipcRenderer.invoke(IpcChannel.App_GetDataPathFromArgs),
  copy: (oldPath: string, newPath: string, occupiedDirs: string[] = []) =>
    ipcRenderer.invoke(IpcChannel.App_Copy, oldPath, newPath, occupiedDirs),
  setStopQuitApp: (stop: boolean, reason: string) => ipcRenderer.invoke(IpcChannel.App_SetStopQuitApp, stop, reason),
  flushAppData: () => ipcRenderer.invoke(IpcChannel.App_FlushAppData),
  isNotEmptyDir: (path: string) => ipcRenderer.invoke(IpcChannel.App_IsNotEmptyDir, path),
  relaunchApp: (options?: Electron.RelaunchOptions) => ipcRenderer.invoke(IpcChannel.App_RelaunchApp, options),
  resetData: () => ipcRenderer.invoke(IpcChannel.App_ResetData),
  openWebsite: (url: string) => ipcRenderer.invoke(IpcChannel.Open_Website, url),
  getCacheSize: () => ipcRenderer.invoke(IpcChannel.App_GetCacheSize),
  clearCache: () => ipcRenderer.invoke(IpcChannel.App_ClearCache),
  logToMain: (source: LogSourceWithContext, level: LogLevel, message: string, data: any[]) =>
    ipcRenderer.invoke(IpcChannel.App_LogToMain, source, level, message, data),
  setFullScreen: (value: boolean): Promise<void> => ipcRenderer.invoke(IpcChannel.App_SetFullScreen, value),
  isFullScreen: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.App_IsFullScreen),
  getSystemFonts: (): Promise<string[]> => ipcRenderer.invoke(IpcChannel.App_GetSystemFonts),
  getIpCountry: (): Promise<string> => ipcRenderer.invoke(IpcChannel.App_GetIpCountry),
  mockCrashRenderProcess: () => ipcRenderer.invoke(IpcChannel.APP_CrashRenderProcess),
  mac: {
    isProcessTrusted: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.App_MacIsProcessTrusted),
    requestProcessTrust: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.App_MacRequestProcessTrust)
  },
  notification: {
    send: (notification: Notification) => ipcRenderer.invoke(IpcChannel.Notification_Send, notification)
  },
  system: {
    getDeviceType: () => ipcRenderer.invoke(IpcChannel.System_GetDeviceType),
    getHostname: () => ipcRenderer.invoke(IpcChannel.System_GetHostname),
    getCpuName: () => ipcRenderer.invoke(IpcChannel.System_GetCpuName),
    checkGitBash: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.System_CheckGitBash),
    getGitBashPath: (): Promise<string | null> => ipcRenderer.invoke(IpcChannel.System_GetGitBashPath),
    getGitBashPathInfo: (): Promise<GitBashPathInfo> => ipcRenderer.invoke(IpcChannel.System_GetGitBashPathInfo),
    setGitBashPath: (newPath: string | null): Promise<boolean> =>
      ipcRenderer.invoke(IpcChannel.System_SetGitBashPath, newPath)
  },
  kernel: {
    ensureReady: (): Promise<{ restarted: boolean; providers: number }> =>
      ipcRenderer.invoke(IpcChannel.Kernel_EnsureReady)
  },
  /**
   * F3-A（f26·2026-11-07）：UI 唯一模式通道——渲染层只传 tier id
   * （`sage|command|council|madness`），主进程读机器令牌并带 `X-Eureka-Mode-Token`
   * POST 桥。渲染层不得直接 fetch 模式端点；失败/IPC reject 由调用方回滚前档。
   */
  eurekaApplyTier: (
    tier: 'sage' | 'command' | 'council' | 'madness'
  ): Promise<{ default_reply?: string; ec7_enabled?: boolean }> =>
    ipcRenderer.invoke(IpcChannel.EurekaApplyTier, tier),
  /** F3-A：回读桥当前档位（GET 公开只读；渲染层启动据此同步 UI，不只信 localStorage）。 */
  eurekaGetTier: (): Promise<{ tier?: string; mode?: string; active?: boolean }> =>
    ipcRenderer.invoke(IpcChannel.EurekaGetTier),
  /**
   * f26 W4-M1c/C5：同步 madoka 层启闭到模块3 单一状态源（主进程读令牌 → POST /api/madoka/state）。
   * 渲染层不直接 fetch；失败由调用方回滚 / 登记，不改变渲染层主门控。
   */
  eurekaSetMadokaEnabled: (enabled: boolean): Promise<{ enabled?: boolean; mode?: string }> =>
    ipcRenderer.invoke(IpcChannel.EurekaSetMadokaEnabled, enabled),
  /**
   * 1.0.0-k：跨窗口档位同步订阅（main → renderer `eureka:tier-changed`，载荷不含令牌）。
   * 返回安全退订函数（幂等；退订后迟到事件不再回调）。
   */
  eurekaOnTierChanged: (callback: (payload: EurekaTierChangedPayload) => void): (() => void) => {
    const channel = 'eureka:tier-changed'
    let active = true
    const listener = (_event: Electron.IpcRendererEvent, payload: EurekaTierChangedPayload) => {
      if (!active) return
      callback(payload)
    }
    ipcRenderer.on(channel, listener)
    return () => {
      if (!active) return
      active = false
      ipcRenderer.removeListener(channel, listener)
    }
  },
  /**
   * 2026-12-08 模块7：「指挥·议会」档议会提示词（内部 IPC，非 public 契约）。
   * 通道与 main 侧 `EurekaCouncilPromptService.EUREKA_COUNCIL_PROMPT_CHANNELS` 同值（字面量，不改 IpcChannel）；
   * 失败经 IPC reject 向上抛，由渲染层 UI 显式呈现（不假绿）。
   */
  eurekaCouncilPrompt: {
    get: (): Promise<EurekaCouncilPromptSnapshot> => ipcRenderer.invoke('eureka-council-prompt:get'),
    put: (text: string): Promise<EurekaCouncilPromptSnapshot> =>
      ipcRenderer.invoke('eureka-council-prompt:put', { text }),
    reset: (): Promise<EurekaCouncilPromptSnapshot> => ipcRenderer.invoke('eureka-council-prompt:reset')
  },
  /**
   * 2026-12-10 模块0：MCP 服务器管理（内部 IPC，非 public 契约）。
   * 通道与 main 侧 `EurekaMcpService.EUREKA_MCP_CHANNELS` 同值（字面量，不改 IpcChannel）；
   * 返回统一信封 {success,data?,error?{code,message}}，由渲染层显式呈现（不假绿）。
   */
  eurekaMcp: {
    get: (): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> => ipcRenderer.invoke('eureka-mcp-get'),
    put: (servers: Record<string, McpServerConfig>): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> =>
      ipcRenderer.invoke('eureka-mcp-put', { servers }),
    reload: (): Promise<EurekaMcpIpcEnvelope<McpSnapshot>> => ipcRenderer.invoke('eureka-mcp-reload'),
    test: (config: McpServerConfig): Promise<EurekaMcpIpcEnvelope<McpTestResult>> =>
      ipcRenderer.invoke('eureka-mcp-test', config),
    diagnostics: (): Promise<EurekaMcpIpcEnvelope<McpDiagnostics>> =>
      ipcRenderer.invoke('eureka-mcp-diagnostics'),
    artifact: (id: string): Promise<EurekaMcpIpcEnvelope<McpArtifactResult>> =>
      ipcRenderer.invoke('eureka-mcp-artifact', id),
    // Wave B（2026-12-10）：resources / prompts 浏览与读取（spec-v2 §2.5）。
    resources: (id: string): Promise<EurekaMcpIpcEnvelope<McpResourcesResult>> =>
      ipcRenderer.invoke('eureka-mcp-resources', id),
    readResource: (id: string, uri: string): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> =>
      ipcRenderer.invoke('eureka-mcp-resource-read', { id, uri }),
    prompts: (id: string): Promise<EurekaMcpIpcEnvelope<McpPromptsResult>> =>
      ipcRenderer.invoke('eureka-mcp-prompts', id),
    getPrompt: (
      id: string,
      name: string,
      args?: Record<string, string>
    ): Promise<EurekaMcpIpcEnvelope<McpNormalizedResult>> =>
      ipcRenderer.invoke('eureka-mcp-prompt-get', { id, name, arguments: args })
  },
  devTools: {
    toggle: () => ipcRenderer.invoke(IpcChannel.System_ToggleDevTools)
  },
  zip: {
    compress: (text: string) => ipcRenderer.invoke(IpcChannel.Zip_Compress, text),
    decompress: (text: Buffer) => ipcRenderer.invoke(IpcChannel.Zip_Decompress, text)
  },
  backup: {
    restore: (path: string) => ipcRenderer.invoke(IpcChannel.Backup_Restore, path),
    // Direct backup methods (copy IndexedDB/LocalStorage directories directly)
    backup: (fileName: string, destinationPath: string, skipBackupFile: boolean) =>
      ipcRenderer.invoke(IpcChannel.Backup_Backup, fileName, destinationPath, skipBackupFile),
    backupToWebdav: (webdavConfig: WebDavConfig) => ipcRenderer.invoke(IpcChannel.Backup_BackupToWebdav, webdavConfig),
    restoreFromWebdav: (webdavConfig: WebDavConfig) =>
      ipcRenderer.invoke(IpcChannel.Backup_RestoreFromWebdav, webdavConfig),
    listWebdavFiles: (webdavConfig: WebDavConfig) =>
      ipcRenderer.invoke(IpcChannel.Backup_ListWebdavFiles, webdavConfig),
    checkConnection: (webdavConfig: WebDavConfig) =>
      ipcRenderer.invoke(IpcChannel.Backup_CheckConnection, webdavConfig),
    createDirectory: (webdavConfig: WebDavConfig, path: string, options?: CreateDirectoryOptions) =>
      ipcRenderer.invoke(IpcChannel.Backup_CreateDirectory, webdavConfig, path, options),
    deleteWebdavFile: (fileName: string, webdavConfig: WebDavConfig) =>
      ipcRenderer.invoke(IpcChannel.Backup_DeleteWebdavFile, fileName, webdavConfig),
    backupToLocalDir: (fileName: string, localConfig: { localBackupDir?: string; skipBackupFile?: boolean }) =>
      ipcRenderer.invoke(IpcChannel.Backup_BackupToLocalDir, fileName, localConfig),
    restoreFromLocalBackup: (fileName: string, localBackupDir?: string) =>
      ipcRenderer.invoke(IpcChannel.Backup_RestoreFromLocalBackup, fileName, localBackupDir),
    listLocalBackupFiles: (localBackupDir?: string) =>
      ipcRenderer.invoke(IpcChannel.Backup_ListLocalBackupFiles, localBackupDir),
    deleteLocalBackupFile: (fileName: string, localBackupDir?: string) =>
      ipcRenderer.invoke(IpcChannel.Backup_DeleteLocalBackupFile, fileName, localBackupDir),
    checkWebdavConnection: (webdavConfig: WebDavConfig) =>
      ipcRenderer.invoke(IpcChannel.Backup_CheckConnection, webdavConfig),
    backupToS3: (s3Config: S3Config) => ipcRenderer.invoke(IpcChannel.Backup_BackupToS3, s3Config),
    restoreFromS3: (s3Config: S3Config) => ipcRenderer.invoke(IpcChannel.Backup_RestoreFromS3, s3Config),
    listS3Files: (s3Config: S3Config) => ipcRenderer.invoke(IpcChannel.Backup_ListS3Files, s3Config),
    deleteS3File: (fileName: string, s3Config: S3Config) =>
      ipcRenderer.invoke(IpcChannel.Backup_DeleteS3File, fileName, s3Config),
    checkS3Connection: (s3Config: S3Config) => ipcRenderer.invoke(IpcChannel.Backup_CheckS3Connection, s3Config),
    createLanTransferBackup: (data: string, destinationPath?: string): Promise<string> =>
      ipcRenderer.invoke(IpcChannel.Backup_CreateLanTransferBackup, data, destinationPath),
    deleteLanTransferBackup: (filePath: string): Promise<boolean> =>
      ipcRenderer.invoke(IpcChannel.Backup_DeleteLanTransferBackup, filePath)
  },
  file: {
    select: (options?: OpenDialogOptions): Promise<FileMetadata[] | null> =>
      ipcRenderer.invoke(IpcChannel.File_Select, options),
    upload: (file: FileMetadata) => ipcRenderer.invoke(IpcChannel.File_Upload, file),
    delete: (fileId: string) => ipcRenderer.invoke(IpcChannel.File_Delete, fileId),
    deleteDir: (dirPath: string) => ipcRenderer.invoke(IpcChannel.File_DeleteDir, dirPath),
    deleteExternalFile: (filePath: string) => ipcRenderer.invoke(IpcChannel.File_DeleteExternalFile, filePath),
    deleteExternalDir: (dirPath: string) => ipcRenderer.invoke(IpcChannel.File_DeleteExternalDir, dirPath),
    move: (path: string, newPath: string) => ipcRenderer.invoke(IpcChannel.File_Move, path, newPath),
    moveDir: (dirPath: string, newDirPath: string) => ipcRenderer.invoke(IpcChannel.File_MoveDir, dirPath, newDirPath),
    rename: (path: string, newName: string) => ipcRenderer.invoke(IpcChannel.File_Rename, path, newName),
    renameDir: (dirPath: string, newName: string) => ipcRenderer.invoke(IpcChannel.File_RenameDir, dirPath, newName),
    read: (fileId: string, detectEncoding?: boolean) =>
      ipcRenderer.invoke(IpcChannel.File_Read, fileId, detectEncoding),
    readExternal: (filePath: string, detectEncoding?: boolean) =>
      ipcRenderer.invoke(IpcChannel.File_ReadExternal, filePath, detectEncoding),
    clear: (spanContext?: SpanContext) => ipcRenderer.invoke(IpcChannel.File_Clear, spanContext),
    get: (filePath: string): Promise<FileMetadata | null> => ipcRenderer.invoke(IpcChannel.File_Get, filePath),
    createTempFile: (fileName: string): Promise<string> => ipcRenderer.invoke(IpcChannel.File_CreateTempFile, fileName),
    mkdir: (dirPath: string) => ipcRenderer.invoke(IpcChannel.File_Mkdir, dirPath),
    write: (filePath: string, data: Uint8Array | string) => ipcRenderer.invoke(IpcChannel.File_Write, filePath, data),
    writeWithId: (id: string, content: string) => ipcRenderer.invoke(IpcChannel.File_WriteWithId, id, content),
    open: (options?: OpenDialogOptions) => ipcRenderer.invoke(IpcChannel.File_Open, options),
    openPath: (path: string) => ipcRenderer.invoke(IpcChannel.File_OpenPath, path),
    save: (path: string, content: string | NodeJS.ArrayBufferView, options?: any) =>
      ipcRenderer.invoke(IpcChannel.File_Save, path, content, options),
    selectFolder: (options?: OpenDialogOptions): Promise<string | null> =>
      ipcRenderer.invoke(IpcChannel.File_SelectFolder, options),
    saveImage: (name: string, data: string): Promise<boolean> =>
      ipcRenderer.invoke(IpcChannel.File_SaveImage, name, data),
    binaryImage: (fileId: string) => ipcRenderer.invoke(IpcChannel.File_BinaryImage, fileId),
    base64Image: (fileId: string): Promise<{ mime: string; base64: string; data: string }> =>
      ipcRenderer.invoke(IpcChannel.File_Base64Image, fileId),
    saveBase64Image: (data: string) => ipcRenderer.invoke(IpcChannel.File_SaveBase64Image, data),
    savePastedImage: (imageData: Uint8Array, extension?: string) =>
      ipcRenderer.invoke(IpcChannel.File_SavePastedImage, imageData, extension),
    download: (url: string, isUseContentType?: boolean) =>
      ipcRenderer.invoke(IpcChannel.File_Download, url, isUseContentType),
    copy: (fileId: string, destPath: string) => ipcRenderer.invoke(IpcChannel.File_Copy, fileId, destPath),
    base64File: (fileId: string) => ipcRenderer.invoke(IpcChannel.File_Base64File, fileId),
    pdfInfo: (fileId: string) => ipcRenderer.invoke(IpcChannel.File_GetPdfInfo, fileId),
    getPathForFile: (file: File) => webUtils.getPathForFile(file),
    openFileWithRelativePath: (file: FileMetadata) => ipcRenderer.invoke(IpcChannel.File_OpenWithRelativePath, file),
    isTextFile: (filePath: string): Promise<boolean> => ipcRenderer.invoke(IpcChannel.File_IsTextFile, filePath),
    isDirectory: (filePath: string): Promise<boolean> => ipcRenderer.invoke(IpcChannel.File_IsDirectory, filePath),
    getDirectoryStructure: (dirPath: string) => ipcRenderer.invoke(IpcChannel.File_GetDirectoryStructure, dirPath),
    listDirectory: (dirPath: string, options?: DirectoryListOptions) =>
      ipcRenderer.invoke(IpcChannel.File_ListDirectory, dirPath, options),
    checkFileName: (dirPath: string, fileName: string, isFile: boolean) =>
      ipcRenderer.invoke(IpcChannel.File_CheckFileName, dirPath, fileName, isFile),
    validateNotesDirectory: (dirPath: string) => ipcRenderer.invoke(IpcChannel.File_ValidateNotesDirectory, dirPath),
    startFileWatcher: (dirPath: string, config?: any) =>
      ipcRenderer.invoke(IpcChannel.File_StartWatcher, dirPath, config),
    stopFileWatcher: () => ipcRenderer.invoke(IpcChannel.File_StopWatcher),
    pauseFileWatcher: () => ipcRenderer.invoke(IpcChannel.File_PauseWatcher),
    resumeFileWatcher: () => ipcRenderer.invoke(IpcChannel.File_ResumeWatcher),
    batchUploadMarkdown: (filePaths: string[], targetPath: string) =>
      ipcRenderer.invoke(IpcChannel.File_BatchUploadMarkdown, filePaths, targetPath),
    onFileChange: (callback: (data: FileChangeEvent) => void) => {
      const listener = (_event: Electron.IpcRendererEvent, data: any) => {
        if (data && typeof data === 'object') {
          callback(data)
        }
      }
      ipcRenderer.on('file-change', listener)
      return () => ipcRenderer.off('file-change', listener)
    },
    showInFolder: (path: string): Promise<void> => ipcRenderer.invoke(IpcChannel.File_ShowInFolder, path)
  },
  fs: {
    read: (pathOrUrl: string, encoding?: BufferEncoding) => ipcRenderer.invoke(IpcChannel.Fs_Read, pathOrUrl, encoding),
    readText: (pathOrUrl: string): Promise<string> => ipcRenderer.invoke(IpcChannel.Fs_ReadText, pathOrUrl)
  },
  pdf: {
    extractText: (data: Uint8Array | ArrayBuffer | string): Promise<string> =>
      ipcRenderer.invoke(IpcChannel.Pdf_ExtractText, data)
  },
  export: {
    toWord: (markdown: string, fileName: string) => ipcRenderer.invoke(IpcChannel.Export_Word, markdown, fileName)
  },
  obsidian: {
    getVaults: () => ipcRenderer.invoke(IpcChannel.Obsidian_GetVaults),
    getFolders: (vaultName: string) => ipcRenderer.invoke(IpcChannel.Obsidian_GetFiles, vaultName),
    getFiles: (vaultName: string) => ipcRenderer.invoke(IpcChannel.Obsidian_GetFiles, vaultName)
  },
  openPath: (path: string) => ipcRenderer.invoke(IpcChannel.Open_Path, path),
  shortcuts: {
    update: (shortcuts: Shortcut[]) => ipcRenderer.invoke(IpcChannel.Shortcuts_Update, shortcuts)
  },
  knowledgeBase: {
    create: (base: KnowledgeBaseParams, context?: SpanContext) =>
      tracedInvoke(IpcChannel.KnowledgeBase_Create, context, base),
    reset: (base: KnowledgeBaseParams) => ipcRenderer.invoke(IpcChannel.KnowledgeBase_Reset, base),
    delete: (id: string) => ipcRenderer.invoke(IpcChannel.KnowledgeBase_Delete, id),
    add: ({
      base,
      item,
      userId,
      forceReload = false
    }: {
      base: KnowledgeBaseParams
      item: KnowledgeItem
      userId?: string
      forceReload?: boolean
    }) => ipcRenderer.invoke(IpcChannel.KnowledgeBase_Add, { base, item, forceReload, userId }),
    remove: ({ uniqueId, uniqueIds, base }: { uniqueId: string; uniqueIds: string[]; base: KnowledgeBaseParams }) =>
      ipcRenderer.invoke(IpcChannel.KnowledgeBase_Remove, { uniqueId, uniqueIds, base }),
    search: ({ search, base }: { search: string; base: KnowledgeBaseParams }, context?: SpanContext) =>
      tracedInvoke(IpcChannel.KnowledgeBase_Search, context, { search, base }),
    rerank: (
      { search, base, results }: { search: string; base: KnowledgeBaseParams; results: KnowledgeSearchResult[] },
      context?: SpanContext
    ) => tracedInvoke(IpcChannel.KnowledgeBase_Rerank, context, { search, base, results })
  },
  memory: {
    add: (messages: string | AssistantMessage[], options?: AddMemoryOptions) =>
      ipcRenderer.invoke(IpcChannel.Memory_Add, messages, options),
    search: (query: string, options: MemorySearchOptions) =>
      ipcRenderer.invoke(IpcChannel.Memory_Search, query, options),
    list: (options?: MemoryListOptions) => ipcRenderer.invoke(IpcChannel.Memory_List, options),
    delete: (id: string) => ipcRenderer.invoke(IpcChannel.Memory_Delete, id),
    update: (id: string, memory: string, metadata?: Record<string, any>) =>
      ipcRenderer.invoke(IpcChannel.Memory_Update, id, memory, metadata),
    get: (id: string) => ipcRenderer.invoke(IpcChannel.Memory_Get, id),
    setConfig: (config: MemoryConfig) => ipcRenderer.invoke(IpcChannel.Memory_SetConfig, config),
    deleteUser: (userId: string) => ipcRenderer.invoke(IpcChannel.Memory_DeleteUser, userId),
    deleteAllMemoriesForUser: (userId: string) =>
      ipcRenderer.invoke(IpcChannel.Memory_DeleteAllMemoriesForUser, userId),
    getUsersList: () => ipcRenderer.invoke(IpcChannel.Memory_GetUsersList),
    migrateMemoryDb: () => ipcRenderer.invoke(IpcChannel.Memory_MigrateMemoryDb)
  },
  window: {
    setMinimumSize: (width: number, height: number) =>
      ipcRenderer.invoke(IpcChannel.Windows_SetMinimumSize, width, height),
    resetMinimumSize: () => ipcRenderer.invoke(IpcChannel.Windows_ResetMinimumSize),
    getSize: (): Promise<[number, number]> => ipcRenderer.invoke(IpcChannel.Windows_GetSize)
  },
  fileService: {
    upload: (provider: Provider, file: FileMetadata): Promise<FileUploadResponse> =>
      ipcRenderer.invoke(IpcChannel.FileService_Upload, provider, file),
    list: (provider: Provider): Promise<FileListResponse> => ipcRenderer.invoke(IpcChannel.FileService_List, provider),
    delete: (provider: Provider, fileId: string) => ipcRenderer.invoke(IpcChannel.FileService_Delete, provider, fileId),
    retrieve: (provider: Provider, fileId: string): Promise<FileUploadResponse> =>
      ipcRenderer.invoke(IpcChannel.FileService_Retrieve, provider, fileId)
  },
  selectionMenu: {
    action: (action: string) => ipcRenderer.invoke('selection-menu:action', action)
  },

  vertexAI: {
    getAuthHeaders: (params: { projectId: string; serviceAccount?: { privateKey: string; clientEmail: string } }) =>
      ipcRenderer.invoke(IpcChannel.VertexAI_GetAuthHeaders, params),
    getAccessToken: (params: { projectId: string; serviceAccount?: { privateKey: string; clientEmail: string } }) =>
      ipcRenderer.invoke(IpcChannel.VertexAI_GetAccessToken, params),
    clearAuthCache: (projectId: string, clientEmail?: string) =>
      ipcRenderer.invoke(IpcChannel.VertexAI_ClearAuthCache, projectId, clientEmail)
  },
  ovms: {
    isSupported: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.Ovms_IsSupported),
    addModel: (modelName: string, modelId: string, modelSource: string, task: string) =>
      ipcRenderer.invoke(IpcChannel.Ovms_AddModel, modelName, modelId, modelSource, task),
    stopAddModel: () => ipcRenderer.invoke(IpcChannel.Ovms_StopAddModel),
    getModels: () => ipcRenderer.invoke(IpcChannel.Ovms_GetModels),
    isRunning: () => ipcRenderer.invoke(IpcChannel.Ovms_IsRunning),
    getStatus: () => ipcRenderer.invoke(IpcChannel.Ovms_GetStatus),
    runOvms: () => ipcRenderer.invoke(IpcChannel.Ovms_RunOVMS),
    stopOvms: () => ipcRenderer.invoke(IpcChannel.Ovms_StopOVMS)
  },
  config: {
    set: (key: string, value: any, isNotify: boolean = false) =>
      ipcRenderer.invoke(IpcChannel.Config_Set, key, value, isNotify),
    get: (key: string) => ipcRenderer.invoke(IpcChannel.Config_Get, key)
  },
  miniWindow: {
    show: () => ipcRenderer.invoke(IpcChannel.MiniWindow_Show),
    hide: () => ipcRenderer.invoke(IpcChannel.MiniWindow_Hide),
    close: () => ipcRenderer.invoke(IpcChannel.MiniWindow_Close),
    toggle: () => ipcRenderer.invoke(IpcChannel.MiniWindow_Toggle),
    setPin: (isPinned: boolean) => ipcRenderer.invoke(IpcChannel.MiniWindow_SetPin, isPinned)
  },
  aes: {
    encrypt: (text: string, secretKey: string, iv: string) =>
      ipcRenderer.invoke(IpcChannel.Aes_Encrypt, text, secretKey, iv),
    decrypt: (encryptedData: string, iv: string, secretKey: string) =>
      ipcRenderer.invoke(IpcChannel.Aes_Decrypt, encryptedData, iv, secretKey)
  },
  mcp: {
    removeServer: (server: MCPServer) => ipcRenderer.invoke(IpcChannel.Mcp_RemoveServer, server),
    restartServer: (server: MCPServer) => ipcRenderer.invoke(IpcChannel.Mcp_RestartServer, server),
    stopServer: (server: MCPServer) => ipcRenderer.invoke(IpcChannel.Mcp_StopServer, server),
    listTools: (server: MCPServer, context?: SpanContext) => tracedInvoke(IpcChannel.Mcp_ListTools, context, server),
    callTool: (
      { server, name, args, callId }: { server: MCPServer; name: string; args: any; callId?: string },
      context?: SpanContext
    ) => tracedInvoke(IpcChannel.Mcp_CallTool, context, { server, name, args, callId }),
    listPrompts: (server: MCPServer) => ipcRenderer.invoke(IpcChannel.Mcp_ListPrompts, server),
    getPrompt: ({ server, name, args }: { server: MCPServer; name: string; args?: Record<string, any> }) =>
      ipcRenderer.invoke(IpcChannel.Mcp_GetPrompt, { server, name, args }),
    listResources: (server: MCPServer) => ipcRenderer.invoke(IpcChannel.Mcp_ListResources, server),
    getResource: ({ server, uri }: { server: MCPServer; uri: string }) =>
      ipcRenderer.invoke(IpcChannel.Mcp_GetResource, { server, uri }),
    getInstallInfo: () => ipcRenderer.invoke(IpcChannel.Mcp_GetInstallInfo),
    checkMcpConnectivity: (server: any) => ipcRenderer.invoke(IpcChannel.Mcp_CheckConnectivity, server),
    uploadDxt: async (file: File) => {
      const buffer = await file.arrayBuffer()
      return ipcRenderer.invoke(IpcChannel.Mcp_UploadDxt, buffer, file.name)
    },
    abortTool: (callId: string) => ipcRenderer.invoke(IpcChannel.Mcp_AbortTool, callId),
    resolveHubTool: (nameOrId: string): Promise<{ serverId: string; toolName: string } | null> =>
      ipcRenderer.invoke(IpcChannel.Mcp_ResolveHubTool, nameOrId),
    getServerVersion: (server: MCPServer): Promise<string | null> =>
      ipcRenderer.invoke(IpcChannel.Mcp_GetServerVersion, server),
    getServerLogs: (server: MCPServer): Promise<MCPServerLogEntry[]> =>
      ipcRenderer.invoke(IpcChannel.Mcp_GetServerLogs, server),
    onServerLog: (callback: (log: MCPServerLogEntry & { serverId?: string }) => void) => {
      const listener = (_event: Electron.IpcRendererEvent, log: MCPServerLogEntry & { serverId?: string }) => {
        callback(log)
      }
      ipcRenderer.on(IpcChannel.Mcp_ServerLog, listener)
      return () => ipcRenderer.off(IpcChannel.Mcp_ServerLog, listener)
    }
  },
  python: {
    execute: (script: string, context?: Record<string, any>, timeout?: number) =>
      ipcRenderer.invoke(IpcChannel.Python_Execute, script, context, timeout)
  },
  shell: {
    openExternal: (url: string, options?: Electron.OpenExternalOptions) => {
      // Defense-in-depth: validate URL scheme before forwarding to shell.openExternal
      const ALLOWED_PROTOCOLS = ['http:', 'https:', 'mailto:', 'obsidian:']
      try {
        const parsed = new URL(url)
        if (!ALLOWED_PROTOCOLS.includes(parsed.protocol)) {
          return Promise.reject(new Error(`Blocked openExternal for untrusted URL scheme: ${parsed.protocol}`))
        }
      } catch {
        return Promise.reject(new Error('Blocked openExternal for invalid URL'))
      }
      return shell.openExternal(url, options)
    }
  },
  copilot: {
    getAuthMessage: (headers?: Record<string, string>) =>
      ipcRenderer.invoke(IpcChannel.Copilot_GetAuthMessage, headers),
    getCopilotToken: (device_code: string, headers?: Record<string, string>) =>
      ipcRenderer.invoke(IpcChannel.Copilot_GetCopilotToken, device_code, headers),
    saveCopilotToken: (access_token: string) => ipcRenderer.invoke(IpcChannel.Copilot_SaveCopilotToken, access_token),
    getToken: (headers?: Record<string, string>) => ipcRenderer.invoke(IpcChannel.Copilot_GetToken, headers),
    logout: () => ipcRenderer.invoke(IpcChannel.Copilot_Logout),
    getUser: (token: string) => ipcRenderer.invoke(IpcChannel.Copilot_GetUser, token)
  },
  cherryin: {
    saveToken: (accessToken: string, refreshToken?: string) =>
      ipcRenderer.invoke(IpcChannel.CherryIN_SaveToken, accessToken, refreshToken),
    hasToken: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.CherryIN_HasToken),
    getBalance: (apiHost: string) => ipcRenderer.invoke(IpcChannel.CherryIN_GetBalance, apiHost),
    logout: (apiHost: string) => ipcRenderer.invoke(IpcChannel.CherryIN_Logout, apiHost),
    startOAuthFlow: (oauthServer: string, apiHost?: string) =>
      ipcRenderer.invoke(IpcChannel.CherryIN_StartOAuthFlow, oauthServer, apiHost),
    exchangeToken: (code: string, state: string) => ipcRenderer.invoke(IpcChannel.CherryIN_ExchangeToken, code, state)
  },
  // Binary related APIs
  isBinaryExist: (name: string) => ipcRenderer.invoke(IpcChannel.App_IsBinaryExist, name),
  getBinaryPath: (name: string) => ipcRenderer.invoke(IpcChannel.App_GetBinaryPath, name),
  installUVBinary: () => ipcRenderer.invoke(IpcChannel.App_InstallUvBinary),
  installBunBinary: () => ipcRenderer.invoke(IpcChannel.App_InstallBunBinary),
  installOvmsBinary: () => ipcRenderer.invoke(IpcChannel.App_InstallOvmsBinary),
  protocol: {
    onReceiveData: (callback: (data: { url: string; params: any }) => void) => {
      const listener = (_event: Electron.IpcRendererEvent, data: { url: string; params: any }) => {
        callback(data)
      }
      ipcRenderer.on('protocol-data', listener)
      return () => {
        ipcRenderer.off('protocol-data', listener)
      }
    }
  },
  externalApps: {
    detectInstalled: (): Promise<ExternalAppInfo[]> => ipcRenderer.invoke(IpcChannel.ExternalApps_DetectInstalled)
  },
  nutstore: {
    getSSOUrl: () => ipcRenderer.invoke(IpcChannel.Nutstore_GetSsoUrl),
    decryptToken: (token: string) => ipcRenderer.invoke(IpcChannel.Nutstore_DecryptToken, token),
    getDirectoryContents: (token: string, path: string) =>
      ipcRenderer.invoke(IpcChannel.Nutstore_GetDirectoryContents, token, path)
  },
  searchService: {
    openSearchWindow: (uid: string, show?: boolean) => ipcRenderer.invoke(IpcChannel.SearchWindow_Open, uid, show),
    closeSearchWindow: (uid: string) => ipcRenderer.invoke(IpcChannel.SearchWindow_Close, uid),
    openUrlInSearchWindow: (uid: string, url: string) => ipcRenderer.invoke(IpcChannel.SearchWindow_OpenUrl, uid, url)
  },
  webview: {
    setOpenLinkExternal: (webviewId: number, isExternal: boolean) =>
      ipcRenderer.invoke(IpcChannel.Webview_SetOpenLinkExternal, webviewId, isExternal),
    setSpellCheckEnabled: (webviewId: number, isEnable: boolean) =>
      ipcRenderer.invoke(IpcChannel.Webview_SetSpellCheckEnabled, webviewId, isEnable),
    printToPDF: (webviewId: number) => ipcRenderer.invoke(IpcChannel.Webview_PrintToPDF, webviewId),
    saveAsHTML: (webviewId: number) => ipcRenderer.invoke(IpcChannel.Webview_SaveAsHTML, webviewId),
    onFindShortcut: (callback: (payload: WebviewKeyEvent) => void) => {
      const listener = (_event: Electron.IpcRendererEvent, payload: WebviewKeyEvent) => {
        callback(payload)
      }
      ipcRenderer.on(IpcChannel.Webview_SearchHotkey, listener)
      return () => {
        ipcRenderer.off(IpcChannel.Webview_SearchHotkey, listener)
      }
    }
  },
  storeSync: {
    subscribe: () => ipcRenderer.invoke(IpcChannel.StoreSync_Subscribe),
    unsubscribe: () => ipcRenderer.invoke(IpcChannel.StoreSync_Unsubscribe),
    onUpdate: (action: any) => ipcRenderer.invoke(IpcChannel.StoreSync_OnUpdate, action)
  },
  selection: {
    hideToolbar: () => ipcRenderer.invoke(IpcChannel.Selection_ToolbarHide),
    writeToClipboard: (text: string) => ipcRenderer.invoke(IpcChannel.Selection_WriteToClipboard, text),
    determineToolbarSize: (width: number, height: number) =>
      ipcRenderer.invoke(IpcChannel.Selection_ToolbarDetermineSize, width, height),
    setEnabled: (enabled: boolean) => ipcRenderer.invoke(IpcChannel.Selection_SetEnabled, enabled),
    setTriggerMode: (triggerMode: string) => ipcRenderer.invoke(IpcChannel.Selection_SetTriggerMode, triggerMode),
    setFollowToolbar: (isFollowToolbar: boolean) =>
      ipcRenderer.invoke(IpcChannel.Selection_SetFollowToolbar, isFollowToolbar),
    setRemeberWinSize: (isRemeberWinSize: boolean) =>
      ipcRenderer.invoke(IpcChannel.Selection_SetRemeberWinSize, isRemeberWinSize),
    setFilterMode: (filterMode: string) => ipcRenderer.invoke(IpcChannel.Selection_SetFilterMode, filterMode),
    setFilterList: (filterList: string[]) => ipcRenderer.invoke(IpcChannel.Selection_SetFilterList, filterList),
    processAction: (actionItem: ActionItem, isFullScreen: boolean = false) =>
      ipcRenderer.invoke(IpcChannel.Selection_ProcessAction, actionItem, isFullScreen),
    closeActionWindow: () => ipcRenderer.invoke(IpcChannel.Selection_ActionWindowClose),
    minimizeActionWindow: () => ipcRenderer.invoke(IpcChannel.Selection_ActionWindowMinimize),
    pinActionWindow: (isPinned: boolean) => ipcRenderer.invoke(IpcChannel.Selection_ActionWindowPin, isPinned),
    getLinuxEnvInfo: () => ipcRenderer.invoke(IpcChannel.Selection_GetLinuxEnvInfo)
  },
  agentTools: {
    respondToPermission: (payload: {
      requestId: string
      behavior: 'allow' | 'deny'
      updatedInput?: Record<string, unknown>
      message?: string
      updatedPermissions?: PermissionUpdate[]
    }) => ipcRenderer.invoke(IpcChannel.AgentToolPermission_Response, payload)
  },
  /**
   * S4.5 T13 + T14 Batch 2：C1/C2 IDE 面板——E1 进程内 IPC 命名空间 ide-panel:
   *（设计书 v2 E1.2/E17/E18/E19；载荷校验在主进程，非法载荷 reject 且 message
   * 含 [IDE_PANEL_*] 错误码；契约 public/schema/ide_panel 1.0.0）
   */
  idePanel: {
    readFile: (path: string): Promise<IdePanelReadFileResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_ReadFile, { path }),
    /**
     * 2026-12-05 PDF 浏览：二进制原始字节通道（字面量通道，不复用 IpcChannel）。
     * 主进程 stat → 超 64MB 拒 [IDE_PANEL_FILE_TOO_LARGE] → 原始 Buffer → base64 + mime + MD5。
     */
    readFileBinary: (path: string): Promise<IdePanelReadFileBinaryResult> =>
      ipcRenderer.invoke('ide-panel:read-file-binary', { path }),
    listTree: (root: string, depth?: number): Promise<IdePanelListTreeResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_ListTree, { root, depth }),
    saveFile: (path: string, content: string, baseHash?: string): Promise<IdePanelSaveFileResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_SaveFile, { path, content, baseHash }),
    /** E19 全局搜索（行级命中 + truncated 截断标注）。 */
    search: (root: string, pattern: string, opts?: IdePanelSearchOpts): Promise<IdePanelSearchResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_Search, { root, pattern, opts }),
    /** E5 三态跳转（ok/clamped/missing——missing 是响应态非错误）。 */
    reveal: (path: string, line: number, lineEnd?: number): Promise<IdePanelRevealResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_Reveal, { path, line, lineEnd }),
    /** E17 门控状态查询（主进程权威求值，renderer 只消费）。 */
    getGateState: (root: string): Promise<IdePanelGateStateResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_GetGateState, { root }),
    /** E18 会话基线 diff（modified/added/deleted 清单）。 */
    sessionDiff: (sessionId: string): Promise<IdePanelSessionDiffResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_SessionDiff, { sessionId }),
    /** E14 多 root 显式监听（幂等对账：返回调用后全量 watching 清单）。 */
    watchRoots: (roots: string[]): Promise<IdePanelWatchRootsResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_WatchRoots, { roots }),
    unwatchRoots: (roots: string[]): Promise<IdePanelWatchRootsResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_UnwatchRoots, { roots }),
    /**
     * F21 M4-B2：新建人类终端（PTY spawn；上限 8 由主进程权威 enforce，UI 同源置灰）。
     * cwd 缺省由主进程兜底 homedir；提供时主进程校验绝对路径 + 存在目录（不合法 →
     * [IDE_PANEL_INVALID_PAYLOAD]）。人类直操面——不经 agent 治理链。
     */
    humanTerminalSpawn: (opts: IdePanelHumanTerminalSpawnOpts): Promise<IdePanelHumanTerminalSpawnResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_TerminalSpawn, opts),
    /** 写入按键/粘贴数据（PTY 回显是真相源——renderer 不本地 echo）；已退出 → [IDE_PANEL_TERMINAL_GONE]。 */
    humanTerminalWrite: (terminalId: string, data: string): Promise<IdePanelHumanTerminalApplyResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_TerminalWrite, { terminal_id: terminalId, data }),
    /** 终端尺寸变化（FitAddon fit 后上报）；已退出 → [IDE_PANEL_TERMINAL_GONE]。 */
    humanTerminalResize: (terminalId: string, cols: number, rows: number): Promise<IdePanelHumanTerminalApplyResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_TerminalResize, { terminal_id: terminalId, cols, rows }),
    /** 关闭终端（幂等：已退出/不存在 → { killed: false }——关 tab 直觉 = 杀进程）。 */
    humanTerminalKill: (terminalId: string): Promise<IdePanelHumanTerminalKillResult> =>
      ipcRenderer.invoke(IpcChannel.IdePanel_TerminalKill, { terminal_id: terminalId }),
    /**
     * 2026-12-05 IDE 文件复制粘贴：把 sources 实体复制到 destDir（字面量通道，不复用 IpcChannel）。
     * 重名自动改名 `名称 - 副本` / `名称 - 副本 (2)`；门控锁定 → reject [IDE_PANEL_GATE_LOCKED]。
     */
    copyEntries: (
      sources: string[],
      destDir: string
    ): Promise<{ copied: Array<{ source: string; dest: string }> }> =>
      ipcRenderer.invoke('ide-panel:file-copy', { sources, destDir }),
    /** fs-event 电平帧订阅（防抖 + E2 指纹闸门过滤后推送；返回退订函数）。 */
    onFsEvent: (callback: (frame: IdePanelFsEventFrame) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: IdePanelFsEventFrame) => callback(frame)
      ipcRenderer.on(IpcChannel.IdePanel_FsEvent, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_FsEvent, listener)
    },
    /** E17 gate-change 电平推送订阅（锁态翻转帧；另有 10s 轮询兜底在主进程）。 */
    onGateChange: (callback: (frame: IdePanelGateChangeFrame) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: IdePanelGateChangeFrame) => callback(frame)
      ipcRenderer.on(IpcChannel.IdePanel_GateChange, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_GateChange, listener)
    },
    /** E6 面板追踪事件订阅（工具完成级时间线；event_id 面板端二次去重）。 */
    onTraceEvent: (callback: (event: IdePanelPanelTraceEvent) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, event: IdePanelPanelTraceEvent) => callback(event)
      ipcRenderer.on(IpcChannel.IdePanel_TraceEvent, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_TraceEvent, listener)
    },
    /** E6 终端流事件订阅（三态帧：开始/增量/结束——chunk 与 exit_code 不同帧）。 */
    onTerminalEvent: (callback: (event: IdePanelTerminalStreamEvent) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, event: IdePanelTerminalStreamEvent) => callback(event)
      ipcRenderer.on(IpcChannel.IdePanel_TerminalEvent, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_TerminalEvent, listener)
    },
    /** F7 §七 降级可见性：watcher 宿主健康/降级事件订阅（时间线显式条目源，返回退订函数）。 */
    onWatcherHealth: (callback: (event: IdePanelWatcherHealthFrame) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, event: IdePanelWatcherHealthFrame) => callback(event)
      ipcRenderer.on(IpcChannel.IdePanel_WatcherHealth, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_WatcherHealth, listener)
    },
    /** F21 M4-B2：人类终端流事件订阅（data/exit 两态互斥；按 terminal_id 过滤消费，返回退订函数）。 */
    onHumanTerminalEvent: (callback: (event: IdePanelHumanTerminalStreamEvent) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, event: IdePanelHumanTerminalStreamEvent) => callback(event)
      ipcRenderer.on(IpcChannel.IdePanel_HumanTerminalEvent, listener)
      return () => ipcRenderer.off(IpcChannel.IdePanel_HumanTerminalEvent, listener)
    }
  },
  /**
   * f9-blackbox T4（2026-09-18，add-only；契约 = public/schema/blackbox/ipc.schema.json @1.1.0）：
   * 黑盒真相感知面——invoke（getSnapshot / panelVisibility / exportDiagnostics[T7]）
   * + 推送订阅（snapshot 电平 / pulse 恒 500ms 不可见节拍 / chain 链层帧，均返回退订函数）。
   * pulse/chain 为常驻订阅（面板开合不释放）；snapshot 随面板开合存废（§九 节拍三层级）。
   */
  blackbox: {
    /** 按需拉取一次全量真相快照（不经电平闸门，消费方自负频率）。 */
    getSnapshot: (): Promise<{ snapshot: BlackboxSnapshot }> => ipcRenderer.invoke(IpcChannel.Blackbox_GetSnapshot),
    /** 面板开/关上报（1.1.0 新增；面板挂载/卸载时调用，驱动主进程 tier③ 采样闸门）。 */
    panelVisibility: (open: boolean): Promise<{ applied: boolean }> =>
      ipcRenderer.invoke(IpcChannel.Blackbox_PanelVisibility, { open }),
    /**
     * 渲染层健康上报（1.2.0 新增，E29-α P0-A；契约 = ipc.schema.json @1.2.0）：
     * 1Hz 节流（pulse 帧驱动）、fire-and-forget——失败即弃不重试不阻塞（不得成为新卡顿源）。
     * report 形状 = snapshot 1.3.0 rendererProbe 节。
     */
    renderReport: (report: RendererProbeSection): Promise<{ accepted: true }> =>
      ipcRenderer.invoke(IpcChannel.Blackbox_RenderReport, { report }),
    /** 诊断导出（T7 落地；当前主进程侧为显式 BLACKBOX_EXPORT_FAILED 占位——fail-visible）。 */
    exportDiagnostics: (targetDir: string): Promise<{ exportPath: string }> =>
      ipcRenderer.invoke(IpcChannel.Blackbox_ExportDiagnostics, { targetDir }),
    /** 快照电平帧订阅（面板专属，收起即退订）。 */
    onSnapshot: (callback: (frame: { kind: 'snapshot'; snapshot: BlackboxSnapshot; sentAtMs: number }) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: { kind: 'snapshot'; snapshot: BlackboxSnapshot; sentAtMs: number }) => callback(frame)
      ipcRenderer.on(IpcChannel.Blackbox_Snapshot, listener)
      return () => ipcRenderer.off(IpcChannel.Blackbox_Snapshot, listener)
    },
    /** 不可见节拍订阅（恒 500ms；唯一用途 = 本地量 PULSE AGE，不驱动画）。 */
    onPulse: (callback: (frame: PulseFrame) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: PulseFrame) => callback(frame)
      ipcRenderer.on(IpcChannel.Blackbox_Pulse, listener)
      return () => ipcRenderer.off(IpcChannel.Blackbox_Pulse, listener)
    },
    /** 链层帧订阅（常驻；5 节点态 + 链线形态——链线最终判定在渲染层本地完成）。 */
    onChain: (callback: (frame: ChainFrame) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: ChainFrame) => callback(frame)
      ipcRenderer.on(IpcChannel.Blackbox_Chain, listener)
      return () => ipcRenderer.off(IpcChannel.Blackbox_Chain, listener)
    },
    /**
     * 导出脱敏进度订阅（f9-blackbox T7 增量补齐；契约已含该通道——补实现不属契约变更）。
     * #19：一次性事件驱动反馈 sanitizing→sanitized→exported，transient 订阅，非周期动画。
     */
    onExportProgress: (callback: (frame: { stage: 'sanitizing' | 'sanitized' | 'exported'; atMs: number }) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, frame: { stage: 'sanitizing' | 'sanitized' | 'exported'; atMs: number }) =>
        callback(frame)
      ipcRenderer.on(IpcChannel.Blackbox_ExportProgress, listener)
      return () => ipcRenderer.off(IpcChannel.Blackbox_ExportProgress, listener)
    }
  },
  agentSessionStream: {
    subscribe: (sessionId: string) => ipcRenderer.invoke(IpcChannel.AgentSessionStream_Subscribe, { sessionId }),
    unsubscribe: (sessionId: string) => ipcRenderer.invoke(IpcChannel.AgentSessionStream_Unsubscribe, { sessionId }),
    abort: (sessionId: string) => ipcRenderer.invoke(IpcChannel.AgentSessionStream_Abort, { sessionId }),
    /**
     * f39 W7-3：main→renderer 终止 record 推送（root human stop 无 IPC 返回路径）。
     * 载荷 = `TerminalRecord | RootTerminalRecord`；renderer 负责投影为 terminalFacts。
     */
    onTerminalRecord: (callback: (record: Record<string, unknown>) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, record: Record<string, unknown>) => callback(record)
      ipcRenderer.on('agent-session-stream:terminal-record', listener)
      return () => ipcRenderer.off('agent-session-stream:terminal-record', listener)
    },
    /**
     * F02-R9 H6：terminal 专用优先通道（main→renderer；从普通 chunk 流队列剥离）。
     * 载荷与 chunk 通道同构（`{sessionId, agentId, type:'chunk', chunk:{type:'raw',rawValue}}`），
     * renderer 侧用同一终态处理链；内部 IPC，非 public/ 契约。
     */
    onTerminalFrame: (callback: (chunk: Record<string, unknown>) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, chunk: Record<string, unknown>) => callback(chunk)
      ipcRenderer.on('agent-session-stream:terminal-frame', listener)
      return () => ipcRenderer.off('agent-session-stream:terminal-frame', listener)
    },
    /**
     * F02-R9 H6：能力握手（enabled=false 回退普通 chunk 通道；页面 reload 自动失效）。
     */
    setTerminalFrameChannel: (enabled: boolean): Promise<{ ok: boolean; enabled: boolean }> =>
      ipcRenderer.invoke('agent-session-stream:terminal-frame-ready', { enabled }),
    /**
     * F02-R10 WP4：停止确认调优（内部 A/B；非 public/ 契约）。
     * `mirrorWake` 默认 ON（事件驱动唤醒）；OFF ⇒ 逐字回退旧固定 50ms 确认节奏。
     * 主进程忽略未知字段；调用失败不影响停止主链。
     */
    setStopTuning: (tuning: { mirrorWake?: boolean }): Promise<{ ok: boolean; mirrorWake: boolean }> =>
      ipcRenderer.invoke('agent-session-stream:set-stop-tuning', tuning ?? {}),
    /**
     * f39 W8-R：run 级 append-only terminalRecordStore（与 renderer localStorage facts 分离）。
     * 查询只读；旧 run record 不被新 run 覆盖；主键 `(sessionId,runId)`。
     */
    terminalRecordStore: {
      get: (input: { sessionId: string; runId: string }): Promise<Record<string, unknown> | null> =>
        ipcRenderer.invoke('agent-session-stream:terminal-record-get', input),
      list: (sessionId: string): Promise<Array<Record<string, unknown>>> =>
        ipcRenderer.invoke('agent-session-stream:terminal-record-list', { sessionId }),
      getByFrameId: (frameId: string): Promise<Record<string, unknown> | null> =>
        ipcRenderer.invoke('agent-session-stream:terminal-record-by-frame', { frameId })
    },
    /**
     * S3b 回传修复：按治理子会话 id 反查 Madoka 事务状态（委派块自愈收口）。
     * 仅作状态/终态查询，不触发任何治理动作。
     */
    // f14 SB4b / O1（2026-10-01）：透传 actorSessionId（§5.5 越权闸门「谁在发起」）；
    // 可选参数，**向后兼容**——不传即维持旧载荷形状 { sessionId }。
    getGovernanceChildStatus: (sessionId: string, actorSessionId?: string): Promise<GovernanceChildStatusResult> =>
      ipcRenderer.invoke(IpcChannel.AgentSessionStream_GetGovernanceChildStatus, { sessionId, actorSessionId }),
    /**
     * 停止全停（2026-08-24 人类裁决）：中断治理子会话执行，事务落 execution_failed（人类中止）。
     * f14 SB4b / O1：透传 actorSessionId（control 面「谁在发起」）；可选，向后兼容。
     */
    interruptGovernanceChild: (sessionId: string, actorSessionId?: string): Promise<{ ok: boolean }> =>
      ipcRenderer.invoke(IpcChannel.AgentSessionStream_InterruptGovernanceChild, { sessionId, actorSessionId }),
    /**
     * 2026-08-25 方案C：查询子会话生命周期状态（idle/opening/running/stopping/
     * succeeded/failed/unknown）。渲染层只显示协调器裁决的状态，不自行猜测。
     * f14 SB4b / O1：透传 actorSessionId（observe 面）；可选，向后兼容。
     */
    getGovernanceChildLifecycle: (
      sessionId: string,
      actorSessionId?: string
    ): Promise<{ childSessionId: string; state: string; reason?: string; cause?: 'human_terminated' }> =>
      ipcRenderer.invoke(IpcChannel.AgentSessionStream_GetGovernanceChildLifecycle, { sessionId, actorSessionId }),
    /**
     * F-L/F-M Batch 1（2026-08-30）：会话 dirty 标记查询/清除——事件到达且无人观看
     * 时主进程 relay 置位；打开视图时查询决定是否先快照重拉，快照注入后清除。
     */
    isSessionDirty: (sessionId: string): Promise<{ dirty: boolean }> =>
      ipcRenderer.invoke(IpcChannel.AgentSessionStream_IsSessionDirty, { sessionId }),
    clearSessionDirty: (sessionId: string): Promise<{ success: boolean }> =>
      ipcRenderer.invoke(IpcChannel.AgentSessionStream_ClearSessionDirty, { sessionId }),
    /**
     * D2-main（F20 Wave2 Track M，2026-10-12）：按 cherry 会话 id 查核运行态（busy 查询
     * IPC）。渲染层视图挂载时调用——判断「这个会话还在跑吗」（unknown ⇒ 保守未运行）。
     * 通道常量就地表（与主进程 sessionStreamIpc.ts 同字符串——packages/shared/IpcChannel.ts
     * 不在本批写面，登记见变更档）。
     */
    getKernelRunningState: (
      sessionId: string
    ): Promise<{ running: boolean; kernelSessionId?: string; source: 'mirror' | 'http' | 'no-mapping' | 'unknown' }> =>
      ipcRenderer.invoke('agent-session-stream:get-kernel-running-state', { sessionId }),
    /**
     * F701-a INT-W13 HOST（2026-11-16）：V2 `/state` 单会话读模型（失败关闭）。
     * `{ok:true,data}` = 合法 SessionStateView；`{ok:false,error,code}` = 非 2xx/超时/形状错
     * （**不得**当空视图；调用方静默不合并即可）。通道常量就地表（与主进程同字符串）。
     */
    getKernelSessionState: (
      sessionId: string
    ): Promise<
      { ok: true; data: Record<string, unknown> } | { ok: false; error: string; code?: string }
    > => ipcRenderer.invoke('agent-session-stream:get-kernel-session-state', { sessionId }),
    /**
     * F701-a INT-W13 HOST：BP `/api/session/active` 活动快照（失败关闭）。
     * `data.session_ids` 来自核 busy 集（与旧 `/status` 同源）；失败**不得**当空集合。
     */
    getKernelActiveSessions: (): Promise<
      | { ok: true; data: Record<string, unknown> }
      | { ok: false; error: string; code?: string }
    > => ipcRenderer.invoke('agent-session-stream:get-kernel-active-sessions'),
    /**
     * 模块17 #8（2026-12-12）：传输健康读面（桥 `/healthz.comm` → 双态传输标签）。
     * `{ok:true,data:{as_of_ms,threshold_version,channels}}`；非 2xx/超时/缺 comm ⇒
     * `{ok:false,...}`（失败关闭；调用方保留上一帧，不得当空视图/确认断开）。
     * 通道常量就地表（与主进程同字符串）。
     */
    getTransportHealth: (): Promise<
      | { ok: true; data: Record<string, unknown> }
      | { ok: false; error: string; code?: string }
    > => ipcRenderer.invoke('agent-session-stream:get-transport-health'),
    /**
     * f39 W3（2026-11-06）：子树活动聚合查询（cherry 权威；renderer 只消费，不自行 BFS）。
     * 请求 `{sessionId}`；响应 `SubtreeActivity`（active/runningRuns/runningSessionIds/
     * activityUnknown/source/observedAt）。查询失败时主进程返回 `activityUnknown=true`
     * （fail-closed；不得当作静默/已完成）。通道常量就地表（与主进程同字符串）。
     */
    clusterSubtreeActivity: (
      sessionId: string
    ): Promise<{
      sessionId: string
      active: boolean
      runningRuns: Array<{
        sessionId: string
        kernelSessionId?: string
        runId?: string | null
        state: string
        idSpace?: 'cherry'
      }>
      runningSessionIds: string[]
      activityUnknown: boolean
      source: 'kernel_status_children' | 'cherry_projection' | 'mixed' | 'unknown'
      observedAt: string
      spawnGraceUntil?: string
      kernelRootSessionId?: string
      kernelOnlyAudit?: string[]
    }> => ipcRenderer.invoke('agent-session-stream:cluster-subtree-activity', { sessionId }),
    /**
     * f27 WP-D（2026-10-17，变更档 20261017_模块0_f27WP-D终止与上级留言.md）：
     * 集群树终止——node（单节点）/ subtree（自身+后代级联）域；主进程复用既有停止链
     * （§5.5 gate + 协调器确证 + 终态不可逆）。越权/缺 actor ⇒ IPC rejection fail-loud
     * （消费方不得吞）。通道常量就地表（与主进程 sessionStreamIpc.ts 同字符串——
     * packages/shared/IpcChannel.ts 不在本批写面，登记见变更档）。
     */
    clusterTerminateNode: (
      sessionId: string,
      scope: 'node' | 'subtree',
      actorSessionId?: string,
      options?: {
        note?: string | null
        tags?: string[]
        reasonCode?: 'direction_drift' | 'insufficient_evidence' | 'human_withdrawal' | 'human_note' | null
        idempotencyKey?: string
      }
    ): Promise<{ ok: boolean; state: string; reason?: string; scope: 'node' | 'subtree'; record?: unknown }> => {
      // R2-1：3 实参调用载荷仍恰为 3 键（preloadActorForward 旧锁）；4 实参按需展开可选键。
      const payload: Record<string, unknown> = { sessionId, scope, actorSessionId }
      if (options) {
        if (options.idempotencyKey !== undefined) payload.idempotencyKey = options.idempotencyKey
        if (options.note !== undefined) payload.note = options.note
        if (options.tags !== undefined) payload.tags = options.tags
        if (options.reasonCode !== undefined) payload.reasonCode = options.reasonCode
      }
      return ipcRenderer.invoke('agent-session-stream:cluster-terminate', payload)
    },
    /**
     * f27 WP-D：上级留言投递（I6 留言可选）——向 `parentSessionId` 指定会话投一条说明留言。
     * 空 text 消费方（hook）短路不调用；主进程侧另有空留言防御（{delivered:false,reason:'empty'}）。
     * 载荷键 `parentSessionId`（C3 冻结逐字）；目标由调用方从 C1 VM `parentId` 解析
     * （不投被终止节点自身）。越权 ⇒ IPC rejection fail-loud。
     */
    clusterSendParentMessage: (
      parentSessionId: string,
      text: string,
      actorSessionId?: string
    ): Promise<{ delivered: boolean; reason?: 'empty' | 'unresolved' | 'bridge-error' }> =>
      ipcRenderer.invoke('agent-session-stream:cluster-send-parent-message', {
        parentSessionId,
        text,
        actorSessionId
      }),
    /**
     * B6（f27 追加批，2026-10-22）：F34 `subagent.arbitration` 叠加态订阅（main → renderer）。
     * 载荷已在主进程完成 kernel→cherry 映射；`kernelSessionId` 保留原始核 id（add-only）。
     * 返回退订函数。
     */
    onArbitration: (callback: (payload: Record<string, unknown>) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, payload: Record<string, unknown>) => callback(payload)
      ipcRenderer.on(IpcChannel.AgentSessionStream_Arbitration, listener)
      return () => ipcRenderer.off(IpcChannel.AgentSessionStream_Arbitration, listener)
    },
    /**
     * B3 P0-1 data_0005：拉取会话合并映射快照（被删行 topicId → 主行缓存失效重建
     * 的权威源）。无快照或已消费时返回 null。
     */
    getSessionMergeMap: (): Promise<{
      version: number
      createdAt: string
      appliedAt: string | null
      merges: Array<{ kernelId: string; keptId: string; removedId: string; rule: string }>
    } | null> => ipcRenderer.invoke(IpcChannel.AgentSession_GetSessionMergeMap),
    /**
     * B3 P0-1 data_0005：渲染层完成 Dexie 缓存重指后标记快照已消费（幂等防重放）。
     */
    markSessionMergeMapApplied: (): Promise<{ success: boolean }> =>
      ipcRenderer.invoke(IpcChannel.AgentSession_MarkSessionMergeMapApplied),
    /**
     * DK-2（2026-09-26）：u6 awaiting 持久化真相对账拉取——启动/激活时读主进程
     * u6_awaiting_signals 未核销行（与 GES 频道订阅解耦，OB-9 无订阅丢帧兜底）。
     */
    getU6AwaitingSignals: (): Promise<U6Signal[]> => ipcRenderer.invoke(IpcChannel.AgentSession_GetU6AwaitingSignals),
    /**
     * DK-2（2026-09-26）：主进程 tap 落账后的零触点推送订阅（main → renderer）；
     * 返回退订函数。推送丢失由 getU6AwaitingSignals 对账拉取兜底。
     */
    onU6AwaitingPublished: (callback: (signal: U6Signal) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, signal: U6Signal) => callback(signal)
      ipcRenderer.on(IpcChannel.AgentSession_U6AwaitingPublished, listener)
      return () => ipcRenderer.off(IpcChannel.AgentSession_U6AwaitingPublished, listener)
    },
    onChunk: (
      callback: (chunk: {
        sessionId: string
        agentId: string
        type: string
        chunk?: any
        error?: any
        /** F17 R5 / M1（2026-10-06）：type='connection-state' 载荷（GES 断/回边沿）。 */
        connection?: { connected: boolean; atMs: number }
        userMessage?: {
          chatId: string
          userId: string
          userName: string
          text: string
          images?: Array<{ data: string; media_type: string }>
          files?: Array<{ filename: string; media_type: string; size: number }>
        }
      }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        chunk: {
          sessionId: string
          agentId: string
          type: string
          chunk?: any
          error?: any
          connection?: { connected: boolean; atMs: number }
          userMessage?: {
            chatId: string
            userId: string
            userName: string
            text: string
            images?: Array<{ data: string; media_type: string }>
            files?: Array<{ filename: string; media_type: string; size: number }>
          }
        }
      ) => {
        callback(chunk)
      }
      ipcRenderer.on(IpcChannel.AgentSessionStream_Chunk, listener)
      return () => ipcRenderer.off(IpcChannel.AgentSessionStream_Chunk, listener)
    },
    onSessionChanged: (
      callback: (data: { agentId: string; sessionId: string; headless?: boolean }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        data: { agentId: string; sessionId: string; headless?: boolean }
      ) => {
        callback(data)
      }
      ipcRenderer.on(IpcChannel.AgentSession_Changed, listener)
      return () => ipcRenderer.off(IpcChannel.AgentSession_Changed, listener)
    },
    /**
     * F21 R17 D5（2026-10-11）：会话列表变更广播订阅（建行登记 / 核镜像回填完成（K3 口）/
     * 自愈收口）——渲染层 useSessions 据此重拉列表。payload.agentId 缺省/null = 全量刷新。
     */
    onSessionsListChanged: (callback: (data: { agentId?: string | null }) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, data: { agentId?: string | null }) => {
        callback(data)
      }
      ipcRenderer.on(IpcChannel.AgentSession_ListChanged, listener)
      return () => ipcRenderer.off(IpcChannel.AgentSession_ListChanged, listener)
    }
  },
  wechat: {
    onQrLogin: (
      callback: (data: { channelId: string; agentId: string; url: string; status: string; userId?: string }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        data: { channelId: string; agentId: string; url: string; status: string; userId?: string }
      ) => {
        callback(data)
      }
      ipcRenderer.on(IpcChannel.WeChat_QrLogin, listener)
      return () => ipcRenderer.off(IpcChannel.WeChat_QrLogin, listener)
    },
    hasCredentials: (channelId: string): Promise<{ exists: boolean; userId?: string }> =>
      ipcRenderer.invoke(IpcChannel.WeChat_HasCredentials, channelId)
  },
  feishu: {
    onQrLogin: (
      callback: (data: {
        channelId: string
        agentId: string
        url: string
        status: string
        appId?: string
        appSecret?: string
      }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        data: { channelId: string; agentId: string; url: string; status: string; appId?: string; appSecret?: string }
      ) => {
        callback(data)
      }
      ipcRenderer.on(IpcChannel.Feishu_QrLogin, listener)
      return () => ipcRenderer.off(IpcChannel.Feishu_QrLogin, listener)
    }
  },
  channel: {
    onLog: (
      callback: (log: { timestamp: number; level: string; message: string; channelId: string }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        log: { timestamp: number; level: string; message: string; channelId: string }
      ) => {
        callback(log)
      }
      ipcRenderer.on(IpcChannel.Channel_Log, listener)
      return () => ipcRenderer.off(IpcChannel.Channel_Log, listener)
    },
    onStatusChange: (
      callback: (status: { channelId: string; connected: boolean; error?: string }) => void
    ): (() => void) => {
      const listener = (
        _event: Electron.IpcRendererEvent,
        status: { channelId: string; connected: boolean; error?: string }
      ) => {
        callback(status)
      }
      ipcRenderer.on(IpcChannel.Channel_StatusChange, listener)
      return () => ipcRenderer.off(IpcChannel.Channel_StatusChange, listener)
    },
    getLogs: (
      channelId: string
    ): Promise<Array<{ timestamp: number; level: string; message: string; channelId: string }>> =>
      ipcRenderer.invoke(IpcChannel.Channel_GetLogs, channelId),
    getStatuses: (): Promise<Array<{ channelId: string; connected: boolean; error?: string }>> =>
      ipcRenderer.invoke(IpcChannel.Channel_GetStatuses)
  },
  quoteToMainWindow: (text: string) => ipcRenderer.invoke(IpcChannel.App_QuoteToMain, text),
  setDisableHardwareAcceleration: (isDisable: boolean) =>
    ipcRenderer.invoke(IpcChannel.App_SetDisableHardwareAcceleration, isDisable),
  setUseSystemTitleBar: (isActive: boolean) => ipcRenderer.invoke(IpcChannel.App_SetUseSystemTitleBar, isActive),
  trace: {
    saveData: (topicId: string) => ipcRenderer.invoke(IpcChannel.TRACE_SAVE_DATA, topicId),
    getData: (topicId: string, traceId: string, modelName?: string) =>
      ipcRenderer.invoke(IpcChannel.TRACE_GET_DATA, topicId, traceId, modelName),
    saveEntity: (entity: SpanEntity) => ipcRenderer.invoke(IpcChannel.TRACE_SAVE_ENTITY, entity),
    getEntity: (spanId: string) => ipcRenderer.invoke(IpcChannel.TRACE_GET_ENTITY, spanId),
    bindTopic: (topicId: string, traceId: string) => ipcRenderer.invoke(IpcChannel.TRACE_BIND_TOPIC, topicId, traceId),
    tokenUsage: (spanId: string, usage: TokenUsage) => ipcRenderer.invoke(IpcChannel.TRACE_TOKEN_USAGE, spanId, usage),
    cleanHistory: (topicId: string, traceId: string, modelName?: string) =>
      ipcRenderer.invoke(IpcChannel.TRACE_CLEAN_HISTORY, topicId, traceId, modelName),
    cleanTopic: (topicId: string, traceId?: string) =>
      ipcRenderer.invoke(IpcChannel.TRACE_CLEAN_TOPIC, topicId, traceId),
    openWindow: (topicId: string, traceId: string, autoOpen?: boolean, modelName?: string) =>
      ipcRenderer.invoke(IpcChannel.TRACE_OPEN_WINDOW, topicId, traceId, autoOpen, modelName),
    setTraceWindowTitle: (title: string) => ipcRenderer.invoke(IpcChannel.TRACE_SET_TITLE, title),
    addEndMessage: (spanId: string, modelName: string, context: string) =>
      ipcRenderer.invoke(IpcChannel.TRACE_ADD_END_MESSAGE, spanId, modelName, context),
    cleanLocalData: () => ipcRenderer.invoke(IpcChannel.TRACE_CLEAN_LOCAL_DATA),
    addStreamMessage: (spanId: string, modelName: string, context: string, message: any) =>
      ipcRenderer.invoke(IpcChannel.TRACE_ADD_STREAM_MESSAGE, spanId, modelName, context, message)
  },
  anthropic_oauth: {
    startOAuthFlow: () => ipcRenderer.invoke(IpcChannel.Anthropic_StartOAuthFlow),
    completeOAuthWithCode: (code: string) => ipcRenderer.invoke(IpcChannel.Anthropic_CompleteOAuthWithCode, code),
    cancelOAuthFlow: () => ipcRenderer.invoke(IpcChannel.Anthropic_CancelOAuthFlow),
    getAccessToken: () => ipcRenderer.invoke(IpcChannel.Anthropic_GetAccessToken),
    hasCredentials: () => ipcRenderer.invoke(IpcChannel.Anthropic_HasCredentials),
    clearCredentials: () => ipcRenderer.invoke(IpcChannel.Anthropic_ClearCredentials)
  },
  ocr: {
    ocr: (file: SupportedOcrFile, provider: OcrProvider): Promise<OcrResult> =>
      ipcRenderer.invoke(IpcChannel.OCR_ocr, file, provider),
    listProviders: (): Promise<string[]> => ipcRenderer.invoke(IpcChannel.OCR_ListProviders)
  },
  cherryai: {
    generateSignature: (params: { method: string; path: string; query: string; body: Record<string, any> }) =>
      ipcRenderer.invoke(IpcChannel.Cherryai_GetSignature, params)
  },
  windowControls: {
    minimize: (): Promise<void> => ipcRenderer.invoke(IpcChannel.Windows_Minimize),
    maximize: (): Promise<void> => ipcRenderer.invoke(IpcChannel.Windows_Maximize),
    unmaximize: (): Promise<void> => ipcRenderer.invoke(IpcChannel.Windows_Unmaximize),
    close: (): Promise<void> => ipcRenderer.invoke(IpcChannel.Windows_Close),
    isMaximized: (): Promise<boolean> => ipcRenderer.invoke(IpcChannel.Windows_IsMaximized),
    onMaximizedChange: (callback: (isMaximized: boolean) => void): (() => void) => {
      const channel = IpcChannel.Windows_MaximizedChanged
      const listener = (_: Electron.IpcRendererEvent, isMaximized: boolean) => callback(isMaximized)
      ipcRenderer.on(channel, listener)
      return () => {
        ipcRenderer.removeListener(channel, listener)
      }
    }
  },
  apiServer: {
    getStatus: (): Promise<GetApiServerStatusResult> => ipcRenderer.invoke(IpcChannel.ApiServer_GetStatus),
    start: (): Promise<StartApiServerStatusResult> => ipcRenderer.invoke(IpcChannel.ApiServer_Start),
    restart: (): Promise<RestartApiServerStatusResult> => ipcRenderer.invoke(IpcChannel.ApiServer_Restart),
    stop: (): Promise<StopApiServerStatusResult> => ipcRenderer.invoke(IpcChannel.ApiServer_Stop),
    onReady: (callback: () => void): (() => void) => {
      const listener = () => {
        callback()
      }
      ipcRenderer.on(IpcChannel.ApiServer_Ready, listener)
      return () => {
        ipcRenderer.removeListener(IpcChannel.ApiServer_Ready, listener)
      }
    }
  },
  /**
   * F21 E4（2026-10-05，内部 IPC 非 public 契约）：E60 多开产品内入口——
   * 实例态查询 / spawn 预览（不拉起）/ spawn 拉起。
   * dev v1 仅 regular（浅隔离多开）；self-iteration 参数位预留 E5（F21 批P3）填充。
   *
   * F21 R4-B（2026-10-06）：spawnInstance 增可选 seed（多开配置单向播种——人类裁决方案 B，
   * 默认勾选携带 llm 白名单 + onboarding 标志；缺省 undefined = 不播种，旧行为不变）；
   * readSeed = 新实例首启一次性读取（主进程读后即删）。
   */
  eurekaInstance: {
    getInfo: (): Promise<EurekaInstanceInfo> => ipcRenderer.invoke(IpcChannel.EurekaInstance_GetInfo),
    previewSpawn: (
      mode: EurekaSpawnMode = 'regular'
    ): Promise<EurekaIpcEnvelope<EurekaSpawnPreview>> =>
      ipcRenderer.invoke(IpcChannel.EurekaInstance_PreviewSpawn, { mode }),
    spawnInstance: (
      mode: EurekaSpawnMode = 'regular',
      seed?: EurekaConfigSeedPayload
    ): Promise<EurekaIpcEnvelope<EurekaSpawnResult>> =>
      ipcRenderer.invoke(IpcChannel.EurekaInstance_Spawn, { mode, seed }),
    readSeed: (): Promise<EurekaIpcEnvelope<EurekaSeedReadResult>> =>
      ipcRenderer.invoke(IpcChannel.EurekaInstance_ReadSeed),
    /**
     * F21 R8-1b（2026-10-07）：等待实例就绪（runtime_ports_<tag>.json 出现 + vite/api 口
     * LISTENING；超时默认 180s）。spawn 返回仅代表进程已拉——就绪真相以本通道为准。
     */
    awaitReady: (
      instanceTag: string,
      timeoutMs?: number
    ): Promise<EurekaIpcEnvelope<EurekaAwaitReadyResult>> =>
      ipcRenderer.invoke(IpcChannel.EurekaInstance_AwaitReady, { instanceTag, timeoutMs })
  },
  /**
   * f42 P1.9（2026-11-26，人类 [V3]）：GUI 一键拉起 module16 TUI（内部 IPC，非 public 契约）。
   * 拉起实例**恒 spawned、无裁决通道**（--surface-parent 令牌）。
   * f42 T0-M（2026-11-27）：主进程改为 BrowserWindow + node-pty——invoke 三通道不变，新增
   * input/resize（renderer→main send）与 data/exit（main→renderer send）四个通道。
   * 通道以字面量表达（与 main 侧 `EurekaTuiLauncher.EUREKA_TUI_CHANNELS` 同值；不复用 IpcChannel.ts/.js，
   * 原因见变更档 §2.3 K3——`.js` 为 Vite 运行时权威且不在本批授权）。
   */
  eurekaTui: {
    /** 能力描述（本地静态，不触达 IPC）。 */
    getInfo: (): {
      available: boolean
      channels: {
        preview: string
        spawn: string
        kill: string
        input: string
        resize: string
        data: string
        exit: string
      }
    } => ({
      available: true,
      channels: {
        preview: 'eureka-tui:preview',
        spawn: 'eureka-tui:spawn',
        kill: 'eureka-tui:kill',
        input: 'eureka-tui:input',
        resize: 'eureka-tui:resize',
        data: 'eureka-tui:data',
        exit: 'eureka-tui:exit'
      }
    }),
    previewSpawn: (): Promise<EurekaIpcEnvelope<EurekaTuiSpawnPreview>> =>
      ipcRenderer.invoke('eureka-tui:preview'),
    spawn: (payload?: { workspaceRoot?: string; model?: string }): Promise<EurekaIpcEnvelope<EurekaTuiSpawnResult>> =>
      ipcRenderer.invoke('eureka-tui:spawn', payload),
    kill: (pid?: number): Promise<EurekaIpcEnvelope<{ killed: number[] }>> =>
      ipcRenderer.invoke('eureka-tui:kill', { pid }),
    /** renderer → main：向当前 PTY 写入按键/粘贴数据（PTY 回显是真相源——renderer 不本地 echo）。 */
    input: (data: string): void => ipcRenderer.send('eureka-tui:input', data),
    /** renderer → main：上报 xterm FitAddon 计算后的尺寸。 */
    resize: (cols: number, rows: number): void => ipcRenderer.send('eureka-tui:resize', { cols, rows }),
    /** main → renderer：PTY 输出增量（短周期合批后下发；返回退订函数）。 */
    onData: (callback: (data: string) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, data: string) => callback(data)
      ipcRenderer.on('eureka-tui:data', listener)
      return () => ipcRenderer.off('eureka-tui:data', listener)
    },
    /** main → renderer：PTY 退出帧（{code, signal}；返回退订函数）。 */
    onExit: (callback: (info: { code: number; signal?: number }) => void): (() => void) => {
      const listener = (_event: Electron.IpcRendererEvent, info: { code: number; signal?: number }) => callback(info)
      ipcRenderer.on('eureka-tui:exit', listener)
      return () => ipcRenderer.off('eureka-tui:exit', listener)
    }
  },
  /**
   * g3a（2026-11-29）：文件代理主进程薄客户端（内部 IPC，非 public 契约）。
   * 通道与 main 侧 `EurekaFilesService.EUREKA_FILES_CHANNELS` 同值（字面量，不改 IpcChannel）。
   */
  eurekaFiles: {
    upload: (opts: EurekaFilesUploadOptions): Promise<EurekaFilesIpcEnvelope<EurekaFileObject>> =>
      ipcRenderer.invoke('eureka-files-upload', opts),
    list: (query?: EurekaFilesListQuery): Promise<EurekaFilesIpcEnvelope<unknown>> =>
      ipcRenderer.invoke('eureka-files-list', query),
    remove: (fileId: string): Promise<EurekaFilesIpcEnvelope<unknown>> =>
      ipcRenderer.invoke('eureka-files-delete', { fileId })
  },
  /**
   * f45 P12（2026-12-03）：自定义代理注册表（内部 IPC，非 public 契约）。
   * 通道与 main 侧 `EurekaAgentRegistryService.EUREKA_AGENT_CHANNELS` 同值（字面量，不改 IpcChannel）。
   */
  eurekaAgents: {
    list: (): Promise<EurekaAgentIpcEnvelope> => ipcRenderer.invoke('eureka-agents:list'),
    get: (id: string): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> =>
      ipcRenderer.invoke('eureka-agents:get', id),
    create: (req: EurekaAgentCreateRequest): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> =>
      ipcRenderer.invoke('eureka-agents:create', req),
    update: (req: EurekaAgentUpdateRequest): Promise<EurekaAgentIpcEnvelope<EurekaAgentRecord>> =>
      ipcRenderer.invoke('eureka-agents:update', req),
    remove: (id: string): Promise<EurekaAgentIpcEnvelope> =>
      ipcRenderer.invoke('eureka-agents:remove', id),
    tools: (): Promise<EurekaAgentIpcEnvelope<{ tools: EurekaAgentTool[] }>> =>
      ipcRenderer.invoke('eureka-agents:tools'),
    bind: (req: EurekaAgentBindRequest): Promise<EurekaAgentIpcEnvelope> =>
      ipcRenderer.invoke('eureka-agents:bind', req),
    catalog: (): Promise<EurekaAgentIpcEnvelope<EurekaProviderCatalog>> =>
      ipcRenderer.invoke('eureka-agents:catalog')
  },
  eurekaProject: {
    probe: (root: string): Promise<EurekaProjectProbeResult> =>
      unwrapEurekaProject(ipcRenderer.invoke('eureka-project:probe', root)),
    init: (root: string, options?: { force?: boolean }): Promise<EurekaProjectInitResult> =>
      unwrapEurekaProject(ipcRenderer.invoke('eureka-project:init', root, options)),
    onInitProgress: (listener: (payload: EurekaProjectInitProgressEvent) => void): (() => void) => {
      const channel = 'eureka-project:init-progress'
      const handler = (_event: Electron.IpcRendererEvent, payload: EurekaProjectInitProgressEvent) =>
        listener(payload)
      ipcRenderer.on(channel, handler)
      return () => ipcRenderer.removeListener(channel, handler)
    },
    getDecision: (root: string): Promise<EurekaProjectDecision | null> =>
      unwrapEurekaProject(ipcRenderer.invoke('eureka-project:get-decision', root)),
    setDecision: (root: string, value: EurekaProjectDecision): Promise<void> =>
      unwrapEurekaProject(ipcRenderer.invoke('eureka-project:set-decision', root, value)),
    clearDecision: (root: string): Promise<void> =>
      unwrapEurekaProject(ipcRenderer.invoke('eureka-project:clear-decision', root)),
    defaultRoot: (): Promise<string> => unwrapEurekaProject(ipcRenderer.invoke('eureka-project:default-root'))
  },
  /** 2026-12-14：本实例 HSG baseUrl/port（多实例 offset；只读内部 IPC）。 */
  eurekaHsg: {
    getInfo: (): Promise<{ baseUrl: string; port: number }> =>
      ipcRenderer.invoke('eureka-hsg:info')
  },
  /** 2026-12-14 WP-D：三族治理提示词深度设置（只读写当前活动会话工程仓副本；内部 IPC，非 public 契约）。 */
  eurekaGovernancePrompt: {
    resolveDefault: (family: EurekaGovernancePromptFamily): Promise<EurekaGovernancePromptDefault> =>
      unwrapEurekaGovernancePrompt(ipcRenderer.invoke('eureka-governance-prompt:resolve-default', family)),
    read: (root: string): Promise<EurekaGovernancePromptSnapshot> =>
      unwrapEurekaGovernancePrompt(ipcRenderer.invoke('eureka-governance-prompt:read', root)),
    write: (
      root: string,
      family: EurekaGovernancePromptFamily,
      content: string
    ): Promise<EurekaGovernancePromptEntry> =>
      unwrapEurekaGovernancePrompt(
        ipcRenderer.invoke('eureka-governance-prompt:write', root, family, content)
      ),
    reset: (
      root: string,
      target: EurekaGovernancePromptResetTarget
    ): Promise<EurekaGovernancePromptResetResult> =>
      unwrapEurekaGovernancePrompt(ipcRenderer.invoke('eureka-governance-prompt:reset', root, target))
  },
  localTransfer: {
    getState: (): Promise<LocalTransferState> => ipcRenderer.invoke(IpcChannel.LocalTransfer_ListServices),
    startScan: (): Promise<LocalTransferState> => ipcRenderer.invoke(IpcChannel.LocalTransfer_StartScan),
    stopScan: (): Promise<LocalTransferState> => ipcRenderer.invoke(IpcChannel.LocalTransfer_StopScan),
    connect: (payload: LocalTransferConnectPayload): Promise<LanHandshakeAckMessage> =>
      ipcRenderer.invoke(IpcChannel.LocalTransfer_Connect, payload),
    disconnect: (): Promise<void> => ipcRenderer.invoke(IpcChannel.LocalTransfer_Disconnect),
    onServicesUpdated: (callback: (state: LocalTransferState) => void): (() => void) => {
      const channel = IpcChannel.LocalTransfer_ServicesUpdated
      const listener = (_: Electron.IpcRendererEvent, state: LocalTransferState) => callback(state)
      ipcRenderer.on(channel, listener)
      return () => {
        ipcRenderer.removeListener(channel, listener)
      }
    },
    onClientEvent: (callback: (event: LanClientEvent) => void): (() => void) => {
      const channel = IpcChannel.LocalTransfer_ClientEvent
      const listener = (_: Electron.IpcRendererEvent, event: LanClientEvent) => callback(event)
      ipcRenderer.on(channel, listener)
      return () => {
        ipcRenderer.removeListener(channel, listener)
      }
    },
    sendFile: (filePath: string): Promise<LanFileCompleteMessage> =>
      ipcRenderer.invoke(IpcChannel.LocalTransfer_SendFile, { filePath }),
    cancelTransfer: (): Promise<void> => ipcRenderer.invoke(IpcChannel.LocalTransfer_CancelTransfer)
  },
  /**
   * f44 F44-A（2026-12-02）：本地降级模型（内部 IPC，非 public 契约）。
   * 通道以字面量表达（与 main 侧 `EurekaLocalModelService.EUREKA_LOCAL_MODEL_CHANNELS` 同值；
   * 不改 IpcChannel.ts/.js）；失败经 unwrap 抛 Error。
   */
  eurekaLocalModel: {
    status: (): Promise<LocalModelStatus> =>
      unwrapEurekaLocalModel(ipcRenderer.invoke('eureka-local-model:status')),
    ensure: (): Promise<LocalModelStatus> =>
      unwrapEurekaLocalModel(ipcRenderer.invoke('eureka-local-model:ensure')),
    stop: async (): Promise<void> => {
      await unwrapEurekaLocalModel<null>(ipcRenderer.invoke('eureka-local-model:stop'))
    },
    restart: (): Promise<LocalModelStatus> =>
      unwrapEurekaLocalModel(ipcRenderer.invoke('eureka-local-model:restart')),
    probe: (): Promise<LocalModelProbe[]> =>
      unwrapEurekaLocalModel(ipcRenderer.invoke('eureka-local-model:probe'))
  },
  /**
   * f43 P1（2026-12-03）：主进程运行时协调器（内部 IPC，非 public 契约）。
   * 通道以字面量表达（与 main 侧 `EurekaRuntimeManager.EUREKA_RUNTIME_CHANNELS` 同值；
   * 不改 IpcChannel.ts/.js）；失败经 unwrap 抛 Error。默认 `EUREKA_LAZY_RUNTIME=0` 时
   * `ensure` 返回 `blocked(lazy_runtime_disabled)`，不改变现有一步全栈行为。
   */
  eurekaRuntime: {
    ensure: (opts: EnsureEurekaRuntimeOptions): Promise<RuntimeHandle> =>
      unwrapEurekaRuntime(ipcRenderer.invoke('eureka-runtime:ensure', opts)),
    status: (appInstanceId?: string): Promise<RuntimeHandle> =>
      unwrapEurekaRuntime(ipcRenderer.invoke('eureka-runtime:status', appInstanceId)),
    identity: (): Promise<{ appInstanceId: string; configFingerprint: string }> =>
      unwrapEurekaRuntime(ipcRenderer.invoke('eureka-runtime:identity')),
    events: (limit?: number): Promise<RuntimeEventRecord[]> =>
      unwrapEurekaRuntime(ipcRenderer.invoke('eureka-runtime:events', limit))
  },
  /**
   * 1.0.0-c（2026-12-19）：诊断导出（只读；字面量通道，与 main `EUREKA_DIAGNOSTICS_CHANNELS` 同值；
   * 不写 public 契约 / 不改 IpcChannel）。export 失败返回 `{path:'', errors}`；reveal 仅允许本次已导出路径。
   */
  eurekaDiagnostics: {
    export: (): Promise<EurekaDiagnosticsResult> => ipcRenderer.invoke('eureka-diagnostics:export'),
    reveal: (targetPath: string): Promise<boolean> => ipcRenderer.invoke('eureka-diagnostics:reveal', targetPath)
  },
  /**
   * 2026-12-09 上下文用量（GUI 小水杯）：模型上下文上限只读投影（内部 IPC，非 public 契约）。
   * 通道以字面量表达（与 main `prokaryonProviderContract.EUREKA_PROVIDER_LIMITS_CHANNEL` 同值；
   * 不改 IpcChannel.ts/.js）；缺失/不可读 → 空表（renderer 降级，只显输入 tokens）。
   */
  eurekaProviderLimits: {
    get: (): Promise<ProviderLimitsMap> => ipcRenderer.invoke('eureka-provider-limits:get'),
    sync: (
      provider: unknown,
      modelId: string,
      context: number | null
    ): Promise<{ ok: boolean; changed: boolean; skippedReason?: string; error?: string }> =>
      ipcRenderer.invoke('eureka-provider-limits:sync', { provider, modelId, context }),
    /**
     * 2026-12-11 limits 新鲜度：主进程 sync 后广播变更事件，订阅时刷新分母。
     * 返回解绑函数；通道走字面量（不改 IpcChannel.ts/.js）。
     */
    onChanged: (callback: () => void): (() => void) => {
      const listener = () => callback()
      ipcRenderer.on('eureka-provider-limits:changed', listener)
      return () => {
        ipcRenderer.removeListener('eureka-provider-limits:changed', listener)
      }
    }
  },
  /**
   * 思考档位（2026-12-10，reasoning-level-control W3c）：provider catalog 只读投影
   * （核 `/api/provider/catalog` 经桥 `/api/providers/catalog` 代理；内部 IPC，非 public 契约）。
   * 不可达 / 失败 → null（renderer 隐藏控件/仅 auto，禁回退静态档）。
   */
  eurekaProviderCatalog: {
    get: (): Promise<EurekaReasoningCatalog | null> => ipcRenderer.invoke('eureka-provider-catalog:get')
  },
  analytics: {
    trackTokenUsage: (data: TokenUsageData) => ipcRenderer.invoke(IpcChannel.Analytics_TrackTokenUsage, data)
  }
}

// f48 W4-C4（2026-12-04）：独立暴露 `window.eureka`（与 `api` 并列）。核心面恒在；
// test 仅 EUREKA_TEST_HOOKS=1 时挂载（生产不可达）。
const eurekaCore: EurekaApi = {
  getHealth: (): Promise<EurekaTrayHealthPayload> => ipcRenderer.invoke(IpcChannel.EurekaTray_GetHealth),
  onHealthChange: (callback: (payload: EurekaTrayHealthPayload) => void): (() => void) => {
    const listener = (_event: Electron.IpcRendererEvent, payload: EurekaTrayHealthPayload) => callback(payload)
    ipcRenderer.on(IpcChannel.EurekaTray_HealthChanged, listener)
    return () => ipcRenderer.removeListener(IpcChannel.EurekaTray_HealthChanged, listener)
  },
  hideAll: (): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTray_HideAll),
  showAll: (): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTray_ShowAll)
}

const eurekaTestHooks: EurekaTestHooks = {
  requestClose: (windowId?: number): Promise<unknown> =>
    ipcRenderer.invoke(IpcChannel.EurekaTest_RequestClose, windowId),
  tray: {
    invoke: (action: string): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTest_TrayInvoke, action),
    describe: (): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTest_TrayDescribe)
  },
  exit: {
    request: (scope?: string): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTest_ExitRequest, scope)
  },
  window: {
    describe: (): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTest_WindowDescribe)
  },
  describe: (): Promise<unknown> => ipcRenderer.invoke(IpcChannel.EurekaTest_Describe)
}

export const eurekaApi: EurekaApi = EUREKA_TEST_HOOKS_ENABLED
  ? { ...eurekaCore, test: eurekaTestHooks }
  : eurekaCore

// 2026-12-04：主进程目标经 additionalArguments 透传（渲染进程 env 不继承主进程 env）。
const eurekaTarget =
  process.argv.find((arg) => arg.startsWith('--eureka-target='))?.slice('--eureka-target='.length) ?? ''

// Use `contextBridge` APIs to expose Electron APIs to
// renderer only if context isolation is enabled, otherwise
// just add to the DOM global.
if (process.contextIsolated) {
  try {
    contextBridge.exposeInMainWorld('electron', electronAPI)
    contextBridge.exposeInMainWorld('api', api)
    contextBridge.exposeInMainWorld('eureka', eurekaApi)
    contextBridge.exposeInMainWorld('eurekaTarget', eurekaTarget)
  } catch (error) {
    console.error('[Preload]Failed to expose APIs:', error as Error)
  }
} else {
  window.electron = electronAPI
  window.api = api
  window.eureka = eurekaApi
  ;(window as unknown as { eurekaTarget: string }).eurekaTarget = eurekaTarget
}

export type WindowApiType = typeof api
export type EurekaApiType = EurekaApi
