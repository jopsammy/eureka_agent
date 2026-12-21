/**
 * f42 T0-R（2026-12-01）：module16 TUI 独立终端窗口的渲染入口（xterm）。
 *
 * 数据流（与 preload 的 window.api.eurekaTui 接线，全部可选链容错）：
 * - 主 → 渲染：`onData(data)` 写入终端；`onExit(info)` 打印退出行。
 * - 渲染 → 主：`term.onData` 键盘输入经 `input(data)` 回写；`term.onResize`
 *   尺寸变化经 `resize(cols, rows)` 回写；首次 fit 也会触发一次 onResize 上报。
 *
 * 防御：`window.api.eurekaTui` 在测试 / 异常场景可能缺失 → 缺则 no-op 不崩。
 */
import { FitAddon } from '@xterm/addon-fit'
import { Terminal } from '@xterm/xterm'
import '@xterm/xterm/css/xterm.css'
import {
  createEurekaUnicodeWidthProvider,
  type EurekaUnicodeWidthProvider
} from './xtermUnicodeProvider'

interface XtermUnicodeHandling {
  register(provider: EurekaUnicodeWidthProvider): void
  activeVersion: string
}

interface TuiExitInfo {
  code: number | null
}

/** preload 侧 eurekaTui 终端的 PTY 桥面（缺失成员均按可选处理）。 */
interface TuiTerminalApi {
  onData?: (callback: (data: string) => void) => void
  onExit?: (callback: (info: TuiExitInfo) => void) => void
  input?: (data: string) => void
  resize?: (cols: number, rows: number) => void
}

const container = document.getElementById('terminal')

if (container) {
  // Windows WCO（无原生标题栏）：启用时给顶部原生控制区预留高度并铺拖拽带（见 tuiTerminal.html）。
  // 非 WCO 平台 visible=false，不加类 → 终端仍占满整窗。
  const wco = (
    navigator as unknown as {
      windowControlsOverlay?: {
        visible: boolean
        addEventListener?: (type: 'geometrychange', listener: () => void) => void
      }
    }
  ).windowControlsOverlay
  const applyWcoLayout = () => {
    document.body.classList.toggle('wco', Boolean(wco?.visible))
  }
  applyWcoLayout()
  wco?.addEventListener?.('geometrychange', applyWcoLayout)

  const term = new Terminal({
    cursorBlink: true,
    // 对齐已验证的渲染度量（模块8 IdeTerminal.tsx：12px + Menlo 度量串），避免
    // 分数 DPR 下 cell 高度非整导致的逐行亚像素错位。
    fontSize: 12,
    fontFamily: "'Menlo', 'Monaco', 'Courier New', monospace",
    convertEol: false,
    allowProposedApi: true,
    scrollback: 4000,
    // Solarized Light 底色（对齐 eureka-tui 的 Theme::default().bg() = #fdf6e3），与
    // html/body/窗口 backgroundColor 完全一致，杜绝网格取整残留的右/下黑边与逐行亚像素接缝。
    theme: {
      background: '#fdf6e3',
      foreground: '#657b83',
      cursor: '#586e75',
      selectionBackground: '#eee8d5'
    }
  })

  // 宽度语义对齐 Rust unicode-width 0.2.3：必须在首次写入前注册并激活 provider
  // （terminal.unicode 属 proposed API，依赖 allowProposedApi: true）。
  const unicodeProvider = createEurekaUnicodeWidthProvider()
  const unicodeApi = (term as unknown as { unicode?: XtermUnicodeHandling }).unicode
  if (unicodeApi) {
    unicodeApi.register(unicodeProvider)
    unicodeApi.activeVersion = unicodeProvider.version
  }

  const fit = new FitAddon()
  term.loadAddon(fit)
  term.open(container)

  const api = (window as unknown as { api?: { eurekaTui?: TuiTerminalApi } }).api?.eurekaTui

  const fitSafe = () => {
    try {
      fit.fit()
    } catch {
      // 容器尚未完成布局（尺寸为 0）时 fit 会抛错，忽略即可，待 resize 再试。
    }
  }

  // 主 → 渲染：PTY 输出与进程退出。
  api?.onData?.((data) => term.write(data))
  api?.onExit?.((info) => term.write('\r\n[process exited code=' + info.code + ']\r\n'))

  // 渲染 → 主：键盘输入回写。
  term.onData((data) => api?.input?.(data))

  // 渲染 → 主：尺寸变化回写（首次 fit 变更尺寸时也会触发此回调）。
  term.onResize(({ cols, rows }) => api?.resize?.(cols, rows))

  // 首屏 fit + 容器尺寸 / 字体度量 / DPR 变化时重新适配。
  fitSafe()

  // 容器尺寸变化（窗口缩放、布局变化）→ 重新 fit。
  const resizeObserver = new ResizeObserver(() => fitSafe())
  resizeObserver.observe(container)

  // 字体度量就绪后再 fit 一次（首屏若字体尚未加载，按错误度量算出的 cell 高度会偏差）。
  void document.fonts?.ready.then(() => fitSafe())

  // DPR 变化（跨屏拖动 / 系统缩放切换）→ 重新 fit，并在新 DPR 上重新锚定监听。
  const watchDpr = () => {
    const query = window.matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`)
    query.addEventListener(
      'change',
      () => {
        fitSafe()
        watchDpr()
      },
      { once: true }
    )
  }
  watchDpr()

  // 兜底：窗口尺寸变化也重新适配。
  window.addEventListener('resize', () => fitSafe())
}
