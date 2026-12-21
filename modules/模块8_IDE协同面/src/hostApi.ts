/**
 * window.api.idePanel 类型化访问面（S4.5 T14.5）。
 *
 * cherry preload（src/preload/index.ts）暴露的 idePanel IPC 面——运行时由宿主
 * 提供，模块8 不自带实现。此处仅做结构化类型声明 + 取用封装，不污染全局
 * Window 类型（避免与 cherry env.d.ts 的 Window['api'] 声明冲突）。
 */
import type {
  IdePanelFsEventFrame,
  IdePanelGateChangeFrame,
  IdePanelFileCopyResult,
  IdePanelGateStateResult,
  IdePanelHumanTerminalApplyResult,
  IdePanelHumanTerminalKillResult,
  IdePanelHumanTerminalSpawnOpts,
  IdePanelHumanTerminalSpawnResult,
  IdePanelHumanTerminalStreamEvent,
  IdePanelListTreeResult,
  IdePanelPanelTraceEvent,
  IdePanelReadFileBinaryResult,
  IdePanelReadFileResult,
  IdePanelRevealResult,
  IdePanelSaveFileResult,
  IdePanelSearchOpts,
  IdePanelSearchResult,
  IdePanelSessionDiffResult,
  IdePanelTerminalStreamEvent,
  IdePanelWatcherHealthFrame,
  IdePanelWatchRootsResult
} from './types'

export interface IdePanelApi {
  readFile(path: string): Promise<IdePanelReadFileResult>
  /** 2026-12-05 PDF 浏览：二进制原始字节通道（字面量 'ide-panel:read-file-binary'；64MB 上限）。 */
  readFileBinary(path: string): Promise<IdePanelReadFileBinaryResult>
  /** 2026-12-05 资源树复制/粘贴：把 sources 实体复制到 destDir（字面量 'ide-panel:file-copy'）。 */
  copyEntries(sources: string[], destDir: string): Promise<IdePanelFileCopyResult>
  listTree(root: string, depth?: number): Promise<IdePanelListTreeResult>
  saveFile(path: string, content: string, baseHash?: string): Promise<IdePanelSaveFileResult>
  sessionDiff(sessionId: string): Promise<IdePanelSessionDiffResult>
  search(root: string, pattern: string, opts?: IdePanelSearchOpts): Promise<IdePanelSearchResult>
  reveal(path: string, line: number, lineEnd?: number): Promise<IdePanelRevealResult>
  getGateState(root: string): Promise<IdePanelGateStateResult>
  watchRoots(roots: string[]): Promise<IdePanelWatchRootsResult>
  unwatchRoots(roots: string[]): Promise<IdePanelWatchRootsResult>
  onFsEvent(callback: (frame: IdePanelFsEventFrame) => void): () => void
  onGateChange(callback: (frame: IdePanelGateChangeFrame) => void): () => void
  onTraceEvent(callback: (event: IdePanelPanelTraceEvent) => void): () => void
  onTerminalEvent(callback: (event: IdePanelTerminalStreamEvent) => void): () => void
  /** F7 §七：watcher 宿主健康/降级事件订阅（时间线显式降级条目源）。 */
  onWatcherHealth(callback: (event: IdePanelWatcherHealthFrame) => void): () => void
  /** F21 M4-B2：新建人类终端（PTY spawn；上限 8 由主进程权威 enforce）。 */
  humanTerminalSpawn(opts: IdePanelHumanTerminalSpawnOpts): Promise<IdePanelHumanTerminalSpawnResult>
  /** F21 M4-B2：写入按键/粘贴数据（PTY 回显是真相源）；已退出 → [IDE_PANEL_TERMINAL_GONE]。 */
  humanTerminalWrite(terminalId: string, data: string): Promise<IdePanelHumanTerminalApplyResult>
  /** F21 M4-B2：终端尺寸变化上报（FitAddon fit 后）。 */
  humanTerminalResize(terminalId: string, cols: number, rows: number): Promise<IdePanelHumanTerminalApplyResult>
  /** F21 M4-B2：关闭终端（幂等：已不存在 → { killed:false }）。 */
  humanTerminalKill(terminalId: string): Promise<IdePanelHumanTerminalKillResult>
  /** F21 M4-B2：人类终端流事件订阅（data/exit 两态互斥；按 terminal_id 过滤消费）。 */
  onHumanTerminalEvent(callback: (event: IdePanelHumanTerminalStreamEvent) => void): () => void
}

/** 取用宿主 idePanel API（非 cherry 渲染进程环境 fail-fast）。 */
export function idePanelApi(): IdePanelApi {
  const api = (window as unknown as { api?: { idePanel?: IdePanelApi } }).api?.idePanel
  if (!api) {
    throw new Error('[ide-panel] window.api.idePanel 不可用——模块8 组件须运行于 cherry 渲染进程（preload 提供 IPC 面）')
  }
  return api
}

/**
 * cherry preload 既有 `window.api.file` 面的结构化投影（2026-12-05，资源树新建条目）。
 * 仅声明本任务所需的最小方法集；不污染全局 Window 类型。宿主未提供（旧 dist / 非
 * cherry 渲染进程）时 `hostFileApi` 返回 null（fail-soft，调用方给可见错误）。
 *
 * 注意：不使用 `rename` / `renameDir`（其主进程实现会强制追加 `.md`）；重命名一律用
 * `move` / `moveDir`（原生 fs.rename）。
 */
export interface HostFileMetadata {
  name?: string
  path?: string
  size?: number
  [key: string]: unknown
}

export interface HostFileApi {
  mkdir(dirPath: string): Promise<unknown>
  get(filePath: string): Promise<HostFileMetadata | null>
  move(filePath: string, newPath: string): Promise<unknown>
  moveDir(dirPath: string, newDirPath: string): Promise<unknown>
  deleteExternalFile(filePath: string): Promise<unknown>
  deleteExternalDir(dirPath: string): Promise<unknown>
}

const HOST_FILE_METHODS: ReadonlyArray<keyof HostFileApi> = [
  'mkdir',
  'get',
  'move',
  'moveDir',
  'deleteExternalFile',
  'deleteExternalDir'
]

/** 取用宿主 file API（结构化；缺任一必需方法 → null，调用方显式反馈不可用）。 */
export function hostFileApi(): HostFileApi | null {
  const file = (window as unknown as { api?: { file?: Partial<HostFileApi> } }).api?.file
  if (!file) return null
  for (const method of HOST_FILE_METHODS) {
    if (typeof file[method] !== 'function') return null
  }
  return file as HostFileApi
}

/**
 * 2026-12-05 资源树「在文件资源管理器中显示」：复用 cherry preload 既有
 * `window.api.file.showInFolder(path)`（FileStorage.showInFolder → shell.showItemInFolder）。
 *
 * fail-soft：宿主无该方法（旧 dist / 非 cherry 渲染进程）→ no-op 返回；底层 reject →
 * 吞掉（显示动作失败不阻断 UI）。**不得**把 showInFolder 加入 `HOST_FILE_METHODS`
 * 必需集——那会让缺该方法的宿主整体判为不可用（破坏既有 mock/向后兼容）。
 */
export function hostShowInFolder(path: string): Promise<void> | void {
  try {
    const file = (window as unknown as { api?: { file?: { showInFolder?: (p: string) => Promise<void> | void } } })
      .api?.file
    const fn = file?.showInFolder
    if (typeof fn !== 'function') return
    const result = fn.call(file, path)
    if (result && typeof (result as Promise<void>).then === 'function') {
      return Promise.resolve(result).then(
        () => undefined,
        () => undefined
      )
    }
    return
  } catch {
    return
  }
}
