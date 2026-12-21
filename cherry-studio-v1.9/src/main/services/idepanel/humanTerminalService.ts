/**
 * 人类终端 PTY 服务（F21 M4-B2，2026-10-09）。
 *
 * 变更文档：.trae/documents/20261009_模块8_人类终端实现.md（模块8-20261009-02）；
 * 提案 = 20261008_模块8_人类终端立案与可行性.md §3.4（主进程持 PTY / 清理钩子 /
 * 独立推送通道）；契约 = public/schema/ide_panel @1.1.0 提案（4 handler +
 * HumanTerminalStreamEvent + IDE_PANEL_TERMINAL_GONE；**Geass 落盘**）。
 *
 * 定位（治理/安全注记见变更档第四章）：
 * - 人类终端 = 人类直操（输入只来自 renderer xterm onData）——**不经 agent 治理链**，
 *   不产生 permission 裁决、不进 U1、不受 Geass/Homura/GN-004 调度（人类主权面）；
 * - 与「用户自己手动开一个 PowerShell」同权同源（spawn 用户身份、无提权、纯本机）；
 * - agent（核内 LLM）无本通道 IPC 面 ⇒ 不构成 agent 执行路径。
 *
 * 结构（提案 §3.4）：
 * - `Map<terminal_id, handle>`：ownerWebContentsId 记账 + cols/rows + seq + finished；
 * - spawn / write / resize / kill 四个操作面（handler 层 zod 校验后进入）；
 * - onData → data 帧（含 event_id，帧级去重就绪）；onExit → exit 帧 + 清理 + 幂等；
 * - 清理钩子（主进程权威）：owner webContents 的 render-process-gone / destroyed /
 *   主 frame did-start-navigation（含 reload）→ 杀 owner 名下全部；app before-quit →
 *   killAll（registerHumanTerminalCleanup，main/index.ts 启动序列调用）。
 *
 * 可测试性：PTY 工厂 / emit / cwd 校验 / 缺省目录全部可注入（单测以 mock PTY 替身
 * 全覆盖）；真身经 createRequire 惰性加载（bundledBinaries.ts 先例——模块求值期
 * 不触原生件，测试模块图零副作用）。
 */
import { createRequire } from 'node:module'
import { isAbsolute } from 'node:path'
import { statSync } from 'node:fs'
import { homedir } from 'node:os'
import { app, webContents as electronWebContents } from 'electron'

import { loggerService } from '@logger'

import { buildHostSubprocessEnv } from '../runtime/runtimePaths'

const logger = loggerService.withContext('HumanTerminalService')

const require_ = createRequire(import.meta.url)

/** 存活终端上限（资源护栏 §4.16 精神；提案 §3.1 裁定 = 8）。 */
export const HUMAN_TERMINAL_MAX = 8

/** 单帧 data 上限（契约 data 1..65536）。 */
export const HUMAN_TERMINAL_DATA_MAX = 65536

/**
 * spawn 后 UTF-8 前置注入（中文 round-trip 方案，提案 §2.3/§6）：
 * 代码页 65001 + PowerShell 输出编码显式 UTF-8（`| Out-Null` 吸收 chcp 回显）。
 */
export const HUMAN_TERMINAL_INIT_COMMAND =
  'chcp 65001 | Out-Null; [Console]::OutputEncoding=[Text.Encoding]::UTF8\r'

/** PTY 壳（Windows = powershell；其余平台 v1 = bash——跨平台面登记，Windows 为主验证面）。 */
export function defaultShell(): { file: string; args: string[] } {
  if (process.platform === 'win32') {
    // probe 实证参数（-NoLogo 去横幅；-NoProfile 确定性——用户 profile 干扰为已知 v1 取舍，登记）
    return { file: 'powershell.exe', args: ['-NoLogo', '-NoProfile'] }
  }
  return { file: process.env.SHELL ?? 'bash', args: [] }
}

/** PTY 实例最小面（node-pty IPty 结构投影——mock 替身按此注入）。 */
export interface PtyLike {
  readonly pid: number
  onData(callback: (data: string) => void): void
  onExit(callback: (event: { exitCode: number; signal?: number }) => void): void
  write(data: string): void
  resize(cols: number, rows: number): void
  kill(signal?: string): void
}

export interface PtySpawnOptions {
  name?: string
  cols: number
  rows: number
  cwd: string
  env: NodeJS.ProcessEnv
}

export type PtySpawnFn = (file: string, args: string[], options: PtySpawnOptions) => PtyLike

export interface HumanTerminalSpawnInput {
  cols: number
  rows: number
  cwd?: string
}

export interface HumanTerminalSpawnResult {
  terminal_id: string
  pid: number
  cols: number
  rows: number
  shell: string
}

/** 推送帧（契约 HumanTerminalStreamEvent 两态投影——data/exit 互斥）。 */
export type HumanTerminalFrame =
  | { terminal_id: string; data: string; event_id: string }
  | { terminal_id: string; exit_code: number; signal?: number; event_id: string }

/** terminal_id 不存在/已退出（handler 层映射 IDE_PANEL_TERMINAL_GONE——显式不静默）。 */
export class HumanTerminalGoneError extends Error {
  constructor(terminalId: string) {
    super(`终端不存在或已退出: ${terminalId}`)
    this.name = 'HumanTerminalGoneError'
  }
}

/** 存活数达上限（§3.1 上限 8；handler 层映射 INVALID_PAYLOAD，登记待 M4-C 复核专用码）。 */
export class HumanTerminalLimitError extends Error {
  constructor() {
    super(`人类终端数量已达上限（${HUMAN_TERMINAL_MAX}）`)
    this.name = 'HumanTerminalLimitError'
  }
}

/** cwd 提供但非法（非绝对路径 / 不存在 / 非目录——契约 §3.5：INVALID_PAYLOAD）。 */
export class HumanTerminalInvalidCwdError extends Error {
  constructor(cwd: string) {
    super(`cwd 非法（要求绝对路径且存在目录）: ${cwd}`)
    this.name = 'HumanTerminalInvalidCwdError'
  }
}

interface HumanTerminalHandle {
  id: string
  pty: PtyLike
  ownerWebContentsId: number
  cols: number
  rows: number
  seq: number
  shell: string
  finished: boolean
  /** 用户显式 kill（关 tab）——抑制 exit 帧（关闭是意图动作，非自然终止）。 */
  killed: boolean
  frameSeq: number
}

export interface HumanTerminalServiceOptions {
  spawnPty?: PtySpawnFn
  emit?: (frame: HumanTerminalFrame) => void
  validateCwd?: (cwd: string) => boolean
  defaultCwd?: () => string
  /** H3：spawn env 来源（默认 process.env）；打包态经 buildHostSubprocessEnv 前置 bundled 工具目录。 */
  env?: () => NodeJS.ProcessEnv
  isPackaged?: () => boolean
}

/** 缺省 cwd 校验：绝对路径 + 存在目录（statSync 同步——spawn 前置，毫秒级）。 */
export function defaultValidateCwd(cwd: string): boolean {
  if (!isAbsolute(cwd)) return false
  try {
    return statSync(cwd).isDirectory()
  } catch {
    return false
  }
}

/** 缺省 PTY 工厂（惰性加载原生件——模块求值期零副作用，bundledBinaries 先例）。 */
function defaultSpawnPty(file: string, args: string[], options: PtySpawnOptions): PtyLike {
  const nodePty = require_('@homebridge/node-pty-prebuilt-multiarch') as {
    spawn: (file: string, args: string[], options: PtySpawnOptions) => PtyLike
  }
  return nodePty.spawn(file, args, options)
}

export class HumanTerminalService {
  private readonly terminals = new Map<string, HumanTerminalHandle>()
  private readonly spawnPty: PtySpawnFn
  private readonly validateCwd: (cwd: string) => boolean
  private readonly defaultCwdFn: () => string
  private readonly envFn: () => NodeJS.ProcessEnv
  private readonly isPackagedFn: () => boolean
  private emitFrame: (frame: HumanTerminalFrame) => void
  private seq = 0

  constructor(options: HumanTerminalServiceOptions = {}) {
    this.spawnPty = options.spawnPty ?? defaultSpawnPty
    this.validateCwd = options.validateCwd ?? defaultValidateCwd
    this.defaultCwdFn = options.defaultCwd ?? homedir
    this.emitFrame = options.emit ?? (() => undefined)
    this.envFn = options.env ?? (() => process.env)
    this.isPackagedFn =
      options.isPackaged ??
      (() => {
        const env = this.envFn()
        return (
          (env.EUREKA_IS_PACKAGED ?? '').trim() === '1' ||
          (env.EUREKA_PACKAGED ?? '').trim() === '1' ||
          Boolean((app as unknown as { isPackaged?: boolean } | undefined)?.isPackaged)
        )
      })
  }

  /** emit 出口注入（gateEvaluator.setEmitter 先例——生产在 registerIdePanelIpc 接线）。 */
  setEmitter(emit: (frame: HumanTerminalFrame) => void): void {
    this.emitFrame = emit
  }

  /** 存活终端数（上限门 + 测试观测面）。 */
  size(): number {
    return this.terminals.size
  }

  spawn(ownerWebContentsId: number, input: HumanTerminalSpawnInput): HumanTerminalSpawnResult {
    if (this.terminals.size >= HUMAN_TERMINAL_MAX) {
      throw new HumanTerminalLimitError()
    }
    const cwd = this.resolveCwd(input.cwd)
    const { file, args } = defaultShell()
    const baseEnv = this.envFn()
    const env = buildHostSubprocessEnv({
      env: baseEnv,
      isPackaged: this.isPackagedFn(),
      runtimeRoot: baseEnv.EUREKA_RUNTIME_ROOT,
      modulesDir: baseEnv.EUREKA_MODULES_DIR
    }) as NodeJS.ProcessEnv
    this.seq += 1
    const id = `ht-${this.seq}-${Math.random().toString(36).slice(2, 8)}`
    const pty = this.spawnPty(file, args, {
      name: 'xterm-256color',
      cols: input.cols,
      rows: input.rows,
      cwd,
      env
    })
    const handle: HumanTerminalHandle = {
      id,
      pty,
      ownerWebContentsId,
      cols: input.cols,
      rows: input.rows,
      seq: this.seq,
      shell: file,
      finished: false,
      killed: false,
      frameSeq: 0
    }
    pty.onData((data) => {
      const current = this.terminals.get(id)
      if (!current || current !== handle) return
      handle.frameSeq += 1
      this.emitFrame({ terminal_id: id, data, event_id: `${id}:e${handle.frameSeq}` })
    })
    pty.onExit((event) => {
      const current = this.terminals.get(id)
      if (!current || current !== handle) return
      this.terminals.delete(id)
      handle.finished = true
      if (!handle.killed) {
        handle.frameSeq += 1
        const frame: HumanTerminalFrame = {
          terminal_id: id,
          exit_code: event.exitCode,
          ...(typeof event.signal === 'number' ? { signal: event.signal } : {}),
          event_id: `${id}:e${handle.frameSeq}`
        }
        this.emitFrame(frame)
      }
      logger.info('human terminal exited', { terminal_id: id, exitCode: event.exitCode })
    })
    this.terminals.set(id, handle)
    // UTF-8 前置注入（首帧提示符前——PS 尚未进入交互循环，回显被 Out-Null 吸收）
    try {
      pty.write(HUMAN_TERMINAL_INIT_COMMAND)
    } catch (error) {
      logger.warn('human terminal init command failed', { terminal_id: id, error: String(error) })
    }
    logger.info('human terminal spawned', { terminal_id: id, pid: pty.pid, shell: file, cwd, ownerWebContentsId })
    return { terminal_id: id, pid: pty.pid, cols: input.cols, rows: input.rows, shell: file }
  }

  write(terminalId: string, data: string): void {
    const handle = this.requireTerminal(terminalId)
    handle.pty.write(data)
  }

  resize(terminalId: string, cols: number, rows: number): void {
    const handle = this.requireTerminal(terminalId)
    handle.pty.resize(cols, rows)
    handle.cols = cols
    handle.rows = rows
  }

  /** kill 幂等：不存在 → false（不报错——关闭可重复触发，契约 §3.5）。 */
  kill(terminalId: string): boolean {
    const handle = this.terminals.get(terminalId)
    if (!handle) return false
    this.terminals.delete(terminalId)
    handle.killed = true
    try {
      handle.pty.kill()
    } catch (error) {
      logger.warn('human terminal kill failed', { terminal_id: terminalId, error: String(error) })
    }
    return true
  }

  /** owner 清理（render-process-gone / destroyed / 主 frame 导航）——返回杀掉的终端数。 */
  killByOwner(ownerWebContentsId: number): number {
    let killed = 0
    for (const [id, handle] of [...this.terminals]) {
      if (handle.ownerWebContentsId !== ownerWebContentsId) continue
      this.kill(id)
      killed += 1
    }
    return killed
  }

  /** app before-quit：全杀（尽力同步——kill 即发信号不等回执）。 */
  killAll(): void {
    for (const id of [...this.terminals.keys()]) this.kill(id)
  }

  private resolveCwd(cwd: string | undefined): string {
    if (cwd === undefined) return this.defaultCwdFn()
    if (!this.validateCwd(cwd)) throw new HumanTerminalInvalidCwdError(cwd)
    return cwd
  }

  private requireTerminal(terminalId: string): HumanTerminalHandle {
    const handle = this.terminals.get(terminalId)
    if (!handle || handle.finished) throw new HumanTerminalGoneError(terminalId)
    return handle
  }
}

/** 生产单例（emit 由 registerIdePanelIpc 经 setEmitter 接线）。 */
export const humanTerminalService = new HumanTerminalService()

/** webContents 替身最小面（清理钩子挂接——测试经 deps 注入假身）。 */
export interface WebContentsLike {
  id: number
  on(event: string, listener: (...args: unknown[]) => void): void
}

export interface HumanTerminalCleanupDeps {
  app?: { on: (event: string, listener: (...args: unknown[]) => void) => unknown }
  listWebContents?: () => WebContentsLike[]
  /** 测试注入（缺省 = 生产单例 humanTerminalService）。 */
  service?: HumanTerminalService
}

/**
 * 清理钩子接线（main/index.ts 启动序列在 registerIdePanelIpc 之后调用；提案 §3.4）：
 * - `web-contents-created` → 逐个挂 owner 清理（render-process-gone / destroyed /
 *   主 frame did-start-navigation〔含 reload——v1 语义：reload 即杀，无跨进程回放〕）；
 * - 注册时对既有 webContents 补挂（主窗口在 whenReady 早期已创建）；
 * - `before-quit` → killAll。
 * deps 注入面 = 单测（electron mock 无 on 面——不得在生产路径外调用真身）。
 */
export function registerHumanTerminalCleanup(deps?: HumanTerminalCleanupDeps): void {
  const appApi = deps?.app ?? (app as unknown as HumanTerminalCleanupDeps['app'])
  const listWebContents =
    deps?.listWebContents ?? (() => electronWebContents.getAllWebContents() as unknown as WebContentsLike[])
  const service = deps?.service ?? humanTerminalService
  const attached = new WeakSet<object>()
  const attach = (contents: WebContentsLike): void => {
    if (attached.has(contents)) return
    attached.add(contents)
    const owner = contents.id
    contents.on('render-process-gone', () => {
      const killed = service.killByOwner(owner)
      if (killed > 0) logger.info('human terminals killed (render-process-gone)', { owner, killed })
    })
    contents.on('destroyed', () => {
      service.killByOwner(owner)
    })
    contents.on('did-start-navigation', (...args: unknown[]) => {
      // electron 签名: (event, url, isInPlace, isMainFrame, ...) —— isMainFrame = args[3]
      if (args[3] === true) {
        const killed = service.killByOwner(owner)
        if (killed > 0) logger.info('human terminals killed (main-frame navigation)', { owner, killed })
      }
    })
  }
  appApi?.on('web-contents-created', (...args: unknown[]) => attach(args[1] as WebContentsLike))
  for (const contents of listWebContents()) attach(contents)
  appApi?.on('before-quit', () => {
    service.killAll()
  })
}
