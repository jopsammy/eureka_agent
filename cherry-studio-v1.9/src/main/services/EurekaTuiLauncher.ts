/**
 * f42（2026-11-26 人类 [V3] 逐文件授权；f42 T0-M 主进程重构）：GUI 一键拉起 module16 Rust TUI。
 *
 * 语义（人类裁决 2026-11-26）：**不做多标签/多窗口容器**。GUI 按钮「人点拉起」= **人类起源**——
 * 经 `--surface-origin human:gui` 令牌使 module16 `SurfaceMode` 判为 `root`（root_gui），**在 TUI
 * 自身内裁决**（普通 question 框，**不新增 TUI→GUI 组件**）。机器路径（P2.3 `spawn_tui` 工具）走
 * `--surface-parent <id>` → `spawned`，与本 launcher 无关；`--surface-parent` 优先级高于人类令牌。
 *
 * 机制依据（只读核实）：
 * - module16 真实 CLI：`--surface-origin human:gui`（human→root_gui；模块16 侧 P2.2 引入）+
 *   `--bridge <url>`（`src/app.rs:267-282` `parse_bridge_url`）。终端直起无令牌 → root；
 *   `--surface-parent <id>` → spawned（优先级最高，机器起源用）。**注意**：任务文本写 `--bridge-url`，
 *   实际二进制解析 `--bridge`——本 launcher 按真实参数发（否则 TUI 回落默认口）。见变更档 §2.3 K1。
 * - 端口/桥解析复用既有 `portSpectrum`（`resolveBridgeBaseUrl` / `getProjectRoot`）。
 * - env 消毒镜像 `EurekaInstanceLauncher.INSTANCE_STATE_ENV_KEYS` 全族 + surface 键（防父实例
 *   态/父 surface 上下文串染；TUI 经 --bridge/--surface-parent 显式寻址）。
 *
 * 进程/窗口形态（f42 T0-M 重构，2026-11-27）：**最小化独立 BrowserWindow + node-pty 起 eureka-tui**。
 * - 旧 `child_process.spawn(windowsHide:false)`（旧 conhost 自动分配控制台）路径废弃——改由 node-pty
 *   提供真实 PTY（CONIN$/CONOUT$），进程承载在**独立最小 BrowserWindow**的 renderer xterm 中显示。
 * - 窗口仿 `NodeTraceService.openTraceWindow`（共享 preload / dev 载 vite URL，prod 载本地 html）。
 * - node-pty 走 `createRequire(import.meta.url)` **惰性加载**（`humanTerminalService` 先例——模块求值期
 *   零副作用，测试模块图不触原生件）。
 * - **多开语义（2026-12-08 人类指令「每按一次就多开一个 tui」）**：`spawn()` 每次都新建独立
 *   BrowserWindow + node-pty（**不再 focus/复用现有窗口**）。会话按窗口 `webContents.id` 存入
 *   `sessions` Map，1:1 路由 input/resize/output；`kill(pid)` 只清对应会话、`kill()` 清全部。
 * - `app before-quit` 按**自身 pid** 精确清理（`ownPids` 表；**禁止按进程名杀**）。
 *
 * 通道（内部 IPC 非 public 契约）：不复用 `IpcChannel.ts/.js` 的原因见变更档 §2.3 K3
 * （`.js` 是 Vite 运行时权威且不在本批 7 文件授权内；仅改 `.ts` 会运行时死键 + 破 sync 守卫）。
 * 故通道以字面量常量表达（先例：`preload/index.ts:535` 裸 `'protocol-data'`），
 * main（本文件）与 preload 两侧同值，并由单测源读一致性断言钉死。
 *
 * 双向接线（数据面）：
 * - PTY `onData` → 短定时器（8–16ms）合批 → `eureka-tui:data` 推 renderer；窗口未 did-finish-load 时
 *   先缓冲，载入后 flush（避免首屏丢字/洪泛）。
 * - renderer `eureka-tui:input` / `eureka-tui:resize`（ipcMain.on）→ 按 sender 匹配对应会话窗口 → 写回该会话 PTY。
 * - PTY `onExit` → 窗口存活则推 `eureka-tui:exit {code, signal}`；窗口 `closed` → 精确清理该会话（不影响其他会话）。
 *
 * 变更档：.trae/documents/20261126_模块0_f42cherry深链与一键拉起.md
 */
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'

import { loggerService } from '@logger'
import { app, BrowserWindow, ipcMain } from 'electron'

import { getProjectRoot, resolveBridgeBaseUrl } from '../apiServer/portSpectrum'
import { eurekaControlEndpoint, type EurekaControlEnv } from './EurekaControlEndpoint'
import { getEurekaControlEnvSource } from './EurekaLifecycleBootstrap'
import { buildHostSubprocessEnv } from './runtime/runtimePaths'
import { ensureWritableDir } from './runtime/packagedDataDirs'

const logger = loggerService.withContext('EurekaTuiLauncher')

const require_ = createRequire(import.meta.url)

/** f42 内部 IPC 通道（字面量；preload 侧同值——见文件头 K3）。 */
export const EUREKA_TUI_CHANNELS = {
  preview: 'eureka-tui:preview',
  spawn: 'eureka-tui:spawn',
  kill: 'eureka-tui:kill',
  // renderer → main（send）
  input: 'eureka-tui:input',
  resize: 'eureka-tui:resize',
  // main → renderer（send）
  data: 'eureka-tui:data',
  exit: 'eureka-tui:exit'
} as const

/** 人类起源令牌：`--surface-origin human:gui` 使拉起实例判为 root（root_gui，TUI 内可裁决）。 */
export const TUI_SURFACE_ORIGIN = 'human:gui'

/** module16 TUI 二进制基名（平台后缀按 `process.platform` 派生）。 */
const TUI_BINARY_BASENAME = 'eureka-tui'
const TUI_BINARY_SUFFIX = process.platform === 'win32' ? '.exe' : ''

/** module16 TUI 二进制相对工程根的路径（dev：target/release 单文件；packaged 见 `binaryPath()`）。 */
export const TUI_BINARY_REL = [
  'modules',
  '模块16_TUI终端面',
  'target',
  'release',
  `${TUI_BINARY_BASENAME}${TUI_BINARY_SUFFIX}`
] as const

/** spawn env 消毒键（镜像 EurekaInstanceLauncher.INSTANCE_STATE_ENV_KEYS 全族 + surface 键）。 */
export const TUI_SANITIZE_ENV_KEYS = [
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_INSTANCE_TAG',
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_VITE_PORT',
  'EUREKA_CDP_PORT',
  'EUREKA_API_PORT',
  'EUREKA_KERNEL_PORT',
  'EUREKA_BRIDGE_PORT',
  'EUREKA_KERNEL_BASE_URL',
  'EUREKA_BRIDGE_HOST',
  'EUREKA_BRIDGE_BASE_URL',
  'EUREKA_LEDGER_PATH',
  'EUREKA_SUBMISSION_LEDGER_PATH',
  'EUREKA_BRIDGE_LOG_DIR',
  'EUREKA_BRIDGE_STDERR_PATH',
  'EUREKA_BRIDGE_GUARDIAN_EVENTS',
  'EUREKA_BRIDGE_ANCHORS_DIR',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_DEV_USER_DATA',
  'EUREKA_BRIDGE_SIDECAR_PATH',
  'EUREKA_RUNTIME_PORTS_FILE',
  // f48 E3：控制端点是**本实例专属**——父实例的 control 上下文不得串染子 TUI（先消毒再由
  // spawn 注入本实例 descriptor；见 buildTuiSpawnEnv 第二参数）。
  'EUREKA_CONTROL_BASE_URL',
  'EUREKA_CONTROL_TOKEN',
  'EUREKA_CONTROL_DESCRIPTOR_PATH',
  'XDG_DATA_HOME',
  'XDG_CACHE_HOME',
  'XDG_CONFIG_HOME',
  'XDG_STATE_HOME',
  // surface 上下文（防父 surface 串染）
  'EUREKA_SURFACE_PARENT',
  'EUREKA_SURFACE_ORIGIN',
  'EUREKA_SURFACE_ID',
  'EUREKA_SURFACE_LISTEN_FILE',
  // 初始工程仓（防父 env 串染/残留；仅由 spawn 的 workspaceRoot 显式注入）
  'EUREKA_TUI_WORKSPACE_ROOT',
  // 2026-12-29：模型绑定（防父 env 串染；仅由 spawn 的 model 显式注入）
  'EUREKA_TUI_MODEL',
  'EUREKA_TUI_PROVIDER'
] as const

/** PTY 初始尺寸（renderer FitAddon 载入后会经 resize 覆盖）。 */
const DEFAULT_COLS = 80
const DEFAULT_ROWS = 24

/** 输出合批窗口（ms）：把连续 onData 合并后再 send，避免 IPC 洪泛（8–16ms 区间）。 */
const OUTPUT_COALESCE_MS = 12

export interface EurekaTuiSpawnPreview {
  binaryPath: string
  binaryExists: boolean
  bridgeUrl: string | null
  bridgeError: string | null
  surfaceOrigin: string
  args: string[]
}

export interface EurekaTuiSpawnResult {
  pid: number
  binaryPath: string
  bridgeUrl: string
  surfaceOrigin: string
  args: string[]
}

/** node-pty 实例最小面（结构投影——mock 替身按此注入）。 */
export interface TuiPty {
  readonly pid: number
  onData(callback: (data: string) => void): void
  onExit(callback: (event: { exitCode: number; signal?: number }) => void): void
  write(data: string): void
  resize(cols: number, rows: number): void
  kill(signal?: string): void
}

export interface TuiPtySpawnOptions {
  name: string
  cols: number
  rows: number
  cwd: string
  env: NodeJS.ProcessEnv
}

export type TuiPtySpawnFn = (file: string, args: string[], options: TuiPtySpawnOptions) => TuiPty

/** 缺省 PTY 工厂（惰性加载原生件——模块求值期零副作用，humanTerminalService 先例）。 */
function defaultSpawnPty(file: string, args: string[], options: TuiPtySpawnOptions): TuiPty {
  const nodePty = require_('@homebridge/node-pty-prebuilt-multiarch') as {
    spawn: (file: string, args: string[], opts: TuiPtySpawnOptions) => TuiPty
  }
  return nodePty.spawn(file, args, options)
}

/** f48 W4.1：TUI 注入面（含 descriptor 路径；与 endpoint 同源）。 */
export interface EurekaTuiControlEnv extends EurekaControlEnv {
  descriptorPath?: string
}

export interface EurekaTuiLauncherDeps {
  spawnPty?: TuiPtySpawnFn
  createWindow?: () => BrowserWindow
  projectRoot?: () => string
  resolveBridgeUrl?: () => string
  binaryExists?: (binPath: string) => boolean
  isPackaged?: () => boolean
  userDataPath?: () => string
  /**
   * f48 E3/W4.1：本实例控制端点 env（TUI control client 消费）。
   * 缺省先读 bootstrap 注册表（`getEurekaControlEnvSource`，同一实例），
   * 回退模块级单例 `eurekaControlEndpoint.getControlEnv()`。
   */
  controlEnv?: () => EurekaTuiControlEnv | null
}

/** 单个 TUI 会话（窗口 + PTY + 输出缓冲状态；多开——每个窗口/PTY 一个实例）。 */
interface TuiSession {
  window: BrowserWindow
  /** 会话键（= window.webContents.id；input/resize/output 按此 1:1 路由）。 */
  webContentsId: number
  pty: TuiPty
  pid: number
  binaryPath: string
  bridgeUrl: string
  surfaceOrigin: string
  args: string[]
  /** 窗口 did-finish-load 完成（完成前输出只缓冲不发送）。 */
  loaded: boolean
  /** PTY 是否仍存活（exit 后置 false，屏蔽后续 input/resize 写入）。 */
  ptyAlive: boolean
  /** 输出缓冲（未 loaded 或等待合批时累积）。 */
  buffer: string
  /** 合批定时器（短周期；exit/close 时清）。 */
  flushTimer: ReturnType<typeof setTimeout> | null
}

/** 构造 TUI 参数：`--surface-origin human:gui`（人类起源→root_gui）+ `--bridge <url>`（真实二进制参数）。 */
export function buildTuiArgs(bridgeUrl: string): string[] {
  return ['--surface-origin', TUI_SURFACE_ORIGIN, '--bridge', bridgeUrl]
}

/** spawn 可选请求（当前仅初始工程仓根；无则保持既有行为）。 */
export interface EurekaTuiSpawnRequest {
  workspaceRoot?: string
  /** 当前会话模型绑定（`provider:modelId`）；缺省 → TUI 用其默认。 */
  model?: string
}

/** env 消毒（去掉全族实例态 + surface 键，其余继承）。 */
export function buildTuiSpawnEnv(
  baseEnv: Record<string, string | undefined>,
  control?: EurekaTuiControlEnv | null,
  workspaceRoot?: string | null,
  model?: string | null
): Record<string, string | undefined> {
  const env: Record<string, string | undefined> = { ...baseEnv }
  for (const key of TUI_SANITIZE_ENV_KEYS) delete env[key]
  // f48 E3：注入本实例控制端点 env（TUI control client = E2 消费 URL/token/tag）。
  // control 缺席（端点未启动）→ 不注入（诚实：TUI 无系统退出路径，不伪造可用端点）。
  if (control) {
    env.EUREKA_CONTROL_BASE_URL = control.baseUrl
    env.EUREKA_CONTROL_TOKEN = control.token
    env.EUREKA_INSTANCE_TAG = control.instanceTag
    // f48 W4.1：同时注入 descriptor 路径（与 endpoint 落盘同源；供 TUI/诊断按文件读取）。
    if (control.descriptorPath) env.EUREKA_CONTROL_DESCRIPTOR_PATH = control.descriptorPath
  }
  // 2026-12-17 BK：GUI 初始工程仓传递——消毒之后注入（避免被消毒抹掉）；无/空白不注入。
  if (typeof workspaceRoot === 'string') {
    const root = workspaceRoot.trim()
    if (root) env.EUREKA_TUI_WORKSPACE_ROOT = root
  }
  // 2026-12-29：当前会话模型绑定（`provider:modelId`）→ TUI 新建会话用同一 provider/model，
  // 不再落到 TUI 写死的 deepseek/deepseek-flash（本机未配 deepseek key 时每回合
  // model_credential_missing）。拆分失败/空值 → 不注入（保持 TUI 默认）。
  if (typeof model === 'string') {
    const raw = model.trim()
    const idx = raw.indexOf(':')
    if (idx > 0 && idx < raw.length - 1) {
      const provider = raw.slice(0, idx).trim()
      const modelId = raw.slice(idx + 1).trim()
      if (provider && modelId) {
        env.EUREKA_TUI_PROVIDER = provider
        env.EUREKA_TUI_MODEL = modelId
      }
    }
  }
  return env
}

export class EurekaTuiLauncher {
  private readonly spawnPty: TuiPtySpawnFn
  private readonly createWindowFn: () => BrowserWindow
  private readonly binaryExistsFn: (binPath: string) => boolean
  /** 自身拉起且存活的 PTY pid（精确清理面；禁按进程名）。 */
  private readonly ownPids = new Set<number>()
  /** 全部自有 TUI 会话（多开；key = window.webContents.id）。 */
  private readonly sessions = new Map<number, TuiSession>()
  private handlersRegistered = false
  private beforeQuitBound = false

  constructor(private readonly deps: EurekaTuiLauncherDeps = {}) {
    this.spawnPty = deps.spawnPty ?? defaultSpawnPty
    this.createWindowFn = deps.createWindow ?? (() => this.createBrowserWindow())
    this.binaryExistsFn = deps.binaryExists ?? ((file: string) => {
      try {
        return fs.existsSync(file)
      } catch {
        return false
      }
    })
  }

  private root(): string {
    return (this.deps.projectRoot ?? getProjectRoot)()
  }

  private isPackaged(): boolean {
    return Boolean(this.deps.isPackaged ? this.deps.isPackaged() : app?.isPackaged)
  }

  private userDataPath(): string {
    if (this.deps.userDataPath) return this.deps.userDataPath()
    return app.getPath('userData')
  }

  /** 平台 + 打包感知的二进制路径（packaged → resources/eureka-tui/；dev → target/release）。 */
  binaryPath(): string {
    const fileName = `${TUI_BINARY_BASENAME}${TUI_BINARY_SUFFIX}`
    if (this.isPackaged()) {
      return path.join(process.resourcesPath, 'eureka-tui', fileName)
    }
    return path.join(this.root(), ...TUI_BINARY_REL)
  }

  private surfaceOrigin(): string {
    return TUI_SURFACE_ORIGIN
  }

  private resolveBridge(): { url: string | null; error: string | null } {
    try {
      const url = (this.deps.resolveBridgeUrl ?? resolveBridgeBaseUrl)()
      if (typeof url !== 'string' || url.length === 0) return { url: null, error: 'bridge url 为空' }
      return { url, error: null }
    } catch (e) {
      return { url: null, error: e instanceof Error ? e.message : String(e) }
    }
  }

  /** f48 E3/W4.1：解析本实例控制端点 env（未接线/未启动 → null，不伪造可用端点）。 */
  private resolveControlEnv(): EurekaTuiControlEnv | null {
    if (this.deps.controlEnv) return this.deps.controlEnv()
    // f48 W4.1：优先读 bootstrap 注册的同一端点实例（同源 base/token/tag/descriptor）。
    const source = getEurekaControlEnvSource()
    if (source) {
      const env = source.getControlEnv()
      if (env) {
        const descriptorPath = source.getState?.()?.descriptorPath ?? undefined
        return descriptorPath ? { ...env, descriptorPath } : { ...env }
      }
    }
    // 回退模块级单例（旧接线；未启动 → null）。
    const env = eurekaControlEndpoint.getControlEnv()
    if (!env) return null
    const descriptorPath = eurekaControlEndpoint.getState().descriptorPath ?? undefined
    return descriptorPath ? { ...env, descriptorPath } : { ...env }
  }

  private binaryExists(binPath: string): boolean {
    return this.binaryExistsFn(binPath)
  }

  /** 预览（不拉起）：二进制路径/存在性 + 桥解析 + 将发送参数（供二次确认回显）。 */
  preview(): EurekaTuiSpawnPreview {
    const binaryPath = this.binaryPath()
    const bridge = this.resolveBridge()
    const surfaceOrigin = this.surfaceOrigin()
    const args = bridge.url ? buildTuiArgs(bridge.url) : []
    return {
      binaryPath,
      binaryExists: this.binaryExists(binaryPath),
      bridgeUrl: bridge.url,
      bridgeError: bridge.error,
      surfaceOrigin,
      args
    }
  }

  /** 创建最小独立 BrowserWindow（仿 NodeTraceService.openTraceWindow；共享 preload + dev/prod 双载）。 */
  private createBrowserWindow(): BrowserWindow {
    // Windows 用 WCO（Window Controls Overlay）替换原生白色标题栏：控制区着色为 TUI 底色，
    // 消除 TUI 上方白条/白边。渲染层（tuiTerminal）据 navigator.windowControlsOverlay 预留顶部
    // 高度并铺拖拽区，使 TUI 内容落在控制区下方（详见变更档 20261204_模块0_TUI窗口标题栏配色对齐.md）。
    const isWin = process.platform === 'win32'
    const win = new BrowserWindow({
      width: 900,
      height: 600,
      minWidth: 480,
      minHeight: 320,
      autoHideMenuBar: true,
      title: 'Eureka TUI',
      // 与 TUI 底色（Solarized Light #fdf6e3）一致，防首帧闪白/深。
      backgroundColor: '#fdf6e3',
      ...(isWin
        ? {
            titleBarStyle: 'hidden' as const,
            titleBarOverlay: {
              color: '#fdf6e3',
              symbolColor: '#586e75',
              height: 32
            }
          }
        : {}),
      webPreferences: {
        preload: path.join(__dirname, '../preload/index.js'),
        contextIsolation: true,
        nodeIntegration: false,
        sandbox: false,
        devTools: process.env['ELECTRON_RENDERER_URL'] ? true : false
      }
    })
    const devUrl = process.env['ELECTRON_RENDERER_URL']
    if (devUrl) {
      void win.loadURL(devUrl + '/tuiTerminal.html')
    } else {
      void win.loadFile(path.join(__dirname, '../renderer/tuiTerminal.html'))
    }
    return win
  }

  /** 多开级联：相对**最近创建且存活**的会话窗口偏移 +24px（不改变窗口标题，避免页面加载覆盖）。 */
  private cascadeNewWindow(win: BrowserWindow): void {
    const all = [...this.sessions.values()]
    let prev = all[all.length - 1]
    // 最近窗口若已销毁（closed 尚未清出 Map 的边界），回退到仍存活的最新会话。
    while (prev && prev.window.isDestroyed()) {
      all.pop()
      prev = all[all.length - 1]
    }
    if (!prev) return
    try {
      if (typeof prev.window.getPosition === 'function' && typeof win.setPosition === 'function') {
        const [x, y] = prev.window.getPosition()
        win.setPosition(x + 24, y + 24)
      }
    } catch {
      /* 假窗口/已销毁：跳过级联偏移（不影响多开主路径） */
    }
  }

  /**
   * 拉起 TUI（人类起源→root_gui）。**多开**：每次调用都新建独立 BrowserWindow + node-pty，
   * 不复用/不 focus 现有窗口（2026-12-08 人类指令「每按一次就多开一个 tui」）。
   */
  spawn(opts?: EurekaTuiSpawnRequest): EurekaTuiSpawnResult {
    const binaryPath = this.binaryPath()
    if (!this.binaryExists(binaryPath)) {
      throw new Error(`TUI 二进制缺席：${binaryPath}（先 cargo build --release 构建 modules/模块16_TUI终端面）`)
    }
    const bridge = this.resolveBridge()
    if (bridge.url === null) {
      throw new Error(`bridge 地址不可解析：${bridge.error ?? 'unknown'}（TUI 需 --bridge <url>）`)
    }
    const bridgeUrl: string = bridge.url
    const surfaceOrigin = this.surfaceOrigin()
    const args = buildTuiArgs(bridgeUrl)
    // f48 E3：注入本实例控制端点（URL/token/tag）；未启动则 null（不注入）。
    const control = this.resolveControlEnv()
    // 消毒语义保持不变；打包态额外前置 bundled 工具 PATH（H3，不改全局 process.env.PATH）。
    const sanitized = buildTuiSpawnEnv(process.env, control, opts?.workspaceRoot, opts?.model)
    const env = buildHostSubprocessEnv({
      env: sanitized,
      isPackaged: this.isPackaged(),
      runtimeRoot: process.env.EUREKA_RUNTIME_ROOT,
      modulesDir: process.env.EUREKA_MODULES_DIR
    })
    // 强制 truecolor：Windows 无 COLORTERM 信号时，module16 会降级 256 色近似，底色与
    // #fdf6e3 有差 → 接缝重现。classify_color_env 认 COLORTERM/TERM/EUREKA_TRUECOLOR。
    env.TERM = 'xterm-256color'
    env.COLORTERM = 'truecolor'
    env.EUREKA_TRUECOLOR = '1'
    // H5：打包态可写 cwd 落 <userData>/eureka/tui（不写安装目录/userData 根外）。
    const cwd = this.isPackaged() ? path.join(this.userDataPath(), 'eureka', 'tui') : this.root()
    if (this.isPackaged()) ensureWritableDir(cwd)

    const win = this.createWindowFn()
    // 多开：新窗口在已有会话时级联偏移 +24px（测试假窗口缺 getPosition/setPosition 时安全跳过）。
    this.cascadeNewWindow(win)
    let pty: TuiPty
    try {
      pty = this.spawnPty(binaryPath, args, {
        name: 'xterm-256color',
        cols: DEFAULT_COLS,
        rows: DEFAULT_ROWS,
        cwd,
        env: env as NodeJS.ProcessEnv
      })
    } catch (e) {
      // PTY 起失败 → 销毁窗口，避免孤儿空窗（fail-loud）。
      try {
        win.destroy()
      } catch {
        /* 已销毁 */
      }
      throw new Error(`TUI PTY spawn 异常：${e instanceof Error ? e.message : String(e)}`)
    }
    const pid = pty.pid
    if (pid === undefined || pid === null) {
      try {
        pty.kill()
      } catch {
        /* 尽力清理 */
      }
      try {
        win.destroy()
      } catch {
        /* 已销毁 */
      }
      throw new Error(`TUI PTY 未获得 pid（binary=${binaryPath}）`)
    }

    const session: TuiSession = {
      window: win,
      webContentsId: win.webContents.id,
      pty,
      pid,
      binaryPath,
      bridgeUrl,
      surfaceOrigin,
      args,
      loaded: false,
      ptyAlive: true,
      buffer: '',
      flushTimer: null
    }
    this.sessions.set(session.webContentsId, session)
    this.ownPids.add(pid)
    this.wireSession(session)
    this.bindBeforeQuit()
    logger.info('TUI 已拉起（人类起源 · BrowserWindow + node-pty）', { pid, surfaceOrigin, bridgeUrl })
    return this.toResult(session)
  }

  private toResult(session: TuiSession): EurekaTuiSpawnResult {
    return {
      pid: session.pid,
      binaryPath: session.binaryPath,
      bridgeUrl: session.bridgeUrl,
      surfaceOrigin: session.surfaceOrigin,
      args: session.args
    }
  }

  /** 会话接线：窗口加载/关闭 + PTY 数据/退出。 */
  private wireSession(session: TuiSession): void {
    const win = session.window

    win.webContents.on('did-finish-load', () => {
      session.loaded = true
      // 首屏缓冲一次性 flush（含载入前 PTY 已吐出的输出）。
      this.flushOutput(session)
    })

    win.on('closed', () => {
      this.teardownSession(session)
    })

    session.pty.onData((data: string) => {
      this.onPtyData(session, data)
    })

    session.pty.onExit(({ exitCode, signal }) => {
      this.onPtyExit(session, exitCode, signal)
    })
  }

  private onPtyData(session: TuiSession, data: string): void {
    if (!data) return
    session.buffer += data
    // 窗口未完成加载 → 只缓冲（did-finish-load 时统一 flush）；已加载 → 合批后发送。
    if (session.loaded) this.scheduleFlush(session)
  }

  private scheduleFlush(session: TuiSession): void {
    if (session.flushTimer) return
    session.flushTimer = setTimeout(() => {
      session.flushTimer = null
      this.flushOutput(session)
    }, OUTPUT_COALESCE_MS)
    // 不因待发合批阻止主进程退出。
    session.flushTimer.unref?.()
  }

  private flushOutput(session: TuiSession): void {
    if (session.flushTimer) {
      clearTimeout(session.flushTimer)
      session.flushTimer = null
    }
    if (!session.loaded) return // 仍未完成加载：保留缓冲，待 did-finish-load 再 flush。
    if (!session.buffer) return
    const payload = session.buffer
    session.buffer = ''
    const win = session.window
    if (win.isDestroyed() || win.webContents.isDestroyed()) return
    win.webContents.send(EUREKA_TUI_CHANNELS.data, payload)
  }

  private onPtyExit(session: TuiSession, code: number, signal?: number): void {
    session.ptyAlive = false
    this.ownPids.delete(session.pid)
    // 退出前把残留输出送出，再推 exit 帧。
    this.flushOutput(session)
    const win = session.window
    if (!win.isDestroyed() && !win.webContents.isDestroyed()) {
      try {
        win.webContents.send(EUREKA_TUI_CHANNELS.exit, { code, signal })
      } catch (e) {
        logger.warn('TUI exit 帧发送失败', { error: e instanceof Error ? e.message : String(e) })
      }
    }
  }

  /**
   * 窗口关闭：精确清理**该会话**（删 Map + 清定时器/缓冲 + 杀对应 PTY + ownPids.delete）。
   * 幂等：只删属于本会话的键（`closed` 与 `kill` 双路径重复进入时不重复杀、不误删他人）。
   */
  private teardownSession(session: TuiSession): void {
    if (this.sessions.get(session.webContentsId) === session) {
      this.sessions.delete(session.webContentsId)
    }
    if (session.flushTimer) {
      clearTimeout(session.flushTimer)
      session.flushTimer = null
    }
    session.buffer = ''
    if (session.ptyAlive) {
      try {
        session.pty.kill()
      } catch {
        /* 已退出/无权限：忽略（精确清理尽力而为） */
      }
      session.ptyAlive = false
    }
    this.ownPids.delete(session.pid)
  }

  /**
   * 仅按**自身 pid** 精确清理（禁止按名杀）：未跟踪的 pid 一律不杀。
   * - 带 pid → 只清 `session.pid === pid` 的会话（不存在则返回空）。
   * - 省略 pid → 清理**全部**自有会话（before-quit 与既有 `launcher.kill()` 依赖此语义）。
   * 逐个：先删 Map、清 timer/buffer，仅存活才 kill PTY，close 窗口（失败回退 destroy）。
   */
  kill(pid?: number): { killed: number[] } {
    const targets = [...this.sessions.values()].filter((s) => pid === undefined || s.pid === pid)
    const killed: number[] = []
    for (const session of targets) {
      // 先删 Map，避免窗口 closed 回调与新 spawn / 重复 kill 竞争。
      if (this.sessions.get(session.webContentsId) === session) {
        this.sessions.delete(session.webContentsId)
      }
      if (session.flushTimer) {
        clearTimeout(session.flushTimer)
        session.flushTimer = null
      }
      session.buffer = ''
      if (session.ptyAlive) {
        try {
          session.pty.kill()
        } catch {
          /* 已退出/无权限：忽略 */
        }
        session.ptyAlive = false
        killed.push(session.pid)
      }
      this.ownPids.delete(session.pid)

      const win = session.window
      if (!win.isDestroyed()) {
        try {
          win.close()
        } catch {
          try {
            win.destroy()
          } catch {
            /* 已销毁 */
          }
        }
      }
    }
    return { killed }
  }

  /** 按 sender 找到对应会话（多开 1:1 路由；找不到 → null）。 */
  private findSessionBySender(sender: Electron.WebContents): TuiSession | null {
    for (const session of this.sessions.values()) {
      if (session.window.webContents === sender) return session
    }
    return null
  }

  /** renderer → main：写回**对应会话** PTY（按 sender 路由，非单例）。 */
  private onRendererInput(event: Electron.IpcMainEvent, data: unknown): void {
    const session = this.findSessionBySender(event.sender)
    if (!session || session.window.isDestroyed()) return
    if (typeof data !== 'string' || !session.ptyAlive) return
    try {
      session.pty.write(data)
    } catch (e) {
      logger.warn('TUI input 写入失败', { error: e instanceof Error ? e.message : String(e) })
    }
  }

  /** renderer → main：resize **对应会话** PTY（按 sender 路由 + 数值合法性）。 */
  private onRendererResize(event: Electron.IpcMainEvent, size: unknown): void {
    const session = this.findSessionBySender(event.sender)
    if (!session || session.window.isDestroyed()) return
    if (!size || typeof size !== 'object') return
    const { cols, rows } = size as { cols?: unknown; rows?: unknown }
    if (typeof cols !== 'number' || typeof rows !== 'number') return
    if (!Number.isFinite(cols) || !Number.isFinite(rows)) return
    const safeCols = Math.max(1, Math.floor(cols))
    const safeRows = Math.max(1, Math.floor(rows))
    if (!session.ptyAlive) return
    try {
      session.pty.resize(safeCols, safeRows)
    } catch (e) {
      logger.warn('TUI resize 失败', { error: e instanceof Error ? e.message : String(e) })
    }
  }

  /** 内部 IPC 通道注册（幂等；信封失败不静默）。 */
  registerIpcHandlers(): void {
    if (this.handlersRegistered) return
    this.handlersRegistered = true

    ipcMain.handle(EUREKA_TUI_CHANNELS.preview, () => {
      try {
        return { success: true, data: this.preview() }
      } catch (e) {
        return this.errorEnvelope(e)
      }
    })
    ipcMain.handle(EUREKA_TUI_CHANNELS.spawn, (_e, req?: EurekaTuiSpawnRequest) => {
      try {
        const workspaceRoot =
          req && typeof req === 'object' && typeof req.workspaceRoot === 'string' ? req.workspaceRoot : undefined
        const model = req && typeof req === 'object' && typeof req.model === 'string' ? req.model : undefined
        const request: EurekaTuiSpawnRequest = {}
        if (workspaceRoot !== undefined) request.workspaceRoot = workspaceRoot
        if (model !== undefined) request.model = model
        return { success: true, data: this.spawn(Object.keys(request).length > 0 ? request : undefined) }
      } catch (e) {
        return this.errorEnvelope(e)
      }
    })
    ipcMain.handle(EUREKA_TUI_CHANNELS.kill, (_e, req?: { pid?: number }) => {
      try {
        const pid = req && typeof req.pid === 'number' ? req.pid : undefined
        return { success: true, data: this.kill(pid) }
      } catch (e) {
        return this.errorEnvelope(e)
      }
    })
    ipcMain.on(EUREKA_TUI_CHANNELS.input, (event, data: unknown) => {
      this.onRendererInput(event, data)
    })
    ipcMain.on(EUREKA_TUI_CHANNELS.resize, (event, size: unknown) => {
      this.onRendererResize(event, size)
    })
  }

  private errorEnvelope(e: unknown): { success: false; error: string } {
    const msg = e instanceof Error ? e.message : String(e)
    logger.error('TUI IPC 失败', { error: msg })
    return { success: false, error: msg }
  }

  /** app before-quit 一次性绑定（按自身 pid 清理；app.on 缺席——如测试替身——安全跳过）。 */
  private bindBeforeQuit(): void {
    if (this.beforeQuitBound) return
    this.beforeQuitBound = true
    if (typeof app?.on !== 'function') return
    app.on('before-quit', () => {
      const { killed } = this.kill()
      if (killed.length) logger.info('TUI 退出清理（按自身 pid）', { killed })
    })
  }
}

export const eurekaTuiLauncher = new EurekaTuiLauncher()
