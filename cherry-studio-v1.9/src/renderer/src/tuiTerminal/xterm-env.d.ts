/**
 * f42 T0-R（2026-12-01）：xterm 运行期模块的本地环境声明。
 *
 * 背景：仓库根 node_modules **无** `@xterm/xterm` / `@xterm/addon-fit`（仅存在
 * `modules/模块8_IDE协同面/node_modules`），且 `tsconfig.web.json` 未为其登记 paths
 * （本批不得改 tsconfig）。vite build 经 electron.vite.config.ts 的 alias 解析到模块8，
 * 但 tsc/IDE 的类型解析走不到别名 —— 故在此仅声明本渲染入口实际用到的 API 面。
 *
 * `*.css`（含 `@xterm/xterm/css/xterm.css`）由 vite/client 的 `declare module '*.css'`
 * 覆盖（env.d.ts 已 `/// <reference types="vite/client" />`），此处不再重复声明。
 */

declare module '@xterm/xterm' {
  export interface IDisposable {
    dispose(): void
  }

  export interface ITerminalDimensions {
    cols: number
    rows: number
  }

  export interface ITerminalOptions {
    cursorBlink?: boolean
    fontSize?: number
    fontFamily?: string
    theme?: Record<string, string>
    scrollback?: number
    [key: string]: unknown
  }

  /** 终端 addon 的最小结构（loadAddon 入参）。 */
  export interface ITerminalAddon {
    activate?: (terminal: Terminal) => void
    dispose?: () => void
  }

  export class Terminal {
    constructor(options?: ITerminalOptions)
    open(parent: HTMLElement): void
    write(data: string | Uint8Array): void
    onData(listener: (data: string) => void): IDisposable
    onResize(listener: (size: ITerminalDimensions) => void): IDisposable
    loadAddon(addon: ITerminalAddon): void
    dispose(): void
  }
}

declare module '@xterm/addon-fit' {
  export interface ITerminalDimensions {
    cols: number
    rows: number
  }

  export class FitAddon {
    constructor()
    fit(): void
    proposeDimensions(): ITerminalDimensions | undefined
    /**
     * ITerminalAddon 契约成员（`Terminal.loadAddon` 入参所需）。
     *
     * 背景（f42 T0-M/R 复核 2026-12-01）：模块8 dist 的 `IdeTerminal.d.ts` 会把 **真实**
     * `@xterm/xterm` 类型（其 `ITerminalAddon.activate` 为必填）拉入本 program；而本入口对
     * `@xterm/addon-fit` 走本地 ambient 声明（node_modules 解析不到）。两者合并后
     * `ITerminalAddon.activate` 为必填 → 本 `FitAddon` 必须声明 `activate`，否则
     * `term.loadAddon(fit)` 报 TS2741。参数用 `unknown`（超类型）以对真实/本地两种
     * Terminal 类型均协变兼容。
     */
    activate(terminal: unknown): void
    dispose(): void
  }
}
