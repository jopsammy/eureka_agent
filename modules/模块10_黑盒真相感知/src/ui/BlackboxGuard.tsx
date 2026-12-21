/**
 * BlackboxGuard.tsx —— 两级 ErrorBoundary（f9 T8 / checklist M11，2026-09-19 人类裁决设计）。
 *
 * 核心口径 = **黑盒永不自证：每层黑盒部件的「死活」由它的上一层观测者转译**：
 * - 后台黑盒（主进程探针 runtime）死 → pulse 停 → 链线断续 + 节点 UNKNOWN 暗格——
 *   PULSE AGE 不区分「黑盒死 / 主进程整个死」（融合稿 §2.4 结构性盲区），不敢断言
 *   ⇒ 维持 UNKNOWN 暗格，**不亮** OFFLINE（亮了就等于谎报"确证是黑盒死了"，违 A3）；
 * - 界面黑盒（链角标 / 面板组件）崩 → 本 Guard 经 React ErrorBoundary **机制级确证
 *   捕获**（非猜测）⇒ 确证死亡 ⇒ 立静态 OFFLINE 墓碑；爆炸半径锁在黑盒内部
 *   （纪律 6：黑盒不进关键路径——组件崩不得拖垮 AgentNavbar）。
 *
 * 两级独立（人类裁决补要求：区分常驻小仪表与完整面板的死亡）：
 * - chain 级（常驻小仪表）：墓碑立链原位，**点击墓碑 = 手动重挂载复活**（人类主动
 *   动作驱动，不自动重试——防崩溃循环）；
 * - panel 级（完整展开）：墓碑立面板锚定位，[关闭] = 卸载面板——Guard 随 open=false
 *   整体卸载、捕获状态自然清零，下次从链点开 = 全新实例（自然复活路径）。
 *
 * 墓碑形态纪律：静态零动效（非周期、非装饰，过融合稿 §7.2 清单）；黑底米白细线框
 * + 等宽 OFFLINE 小字；**不用赤**（Q8：全局唯一告警赤仅链节点 FAILED，色值见 chainGeometry）；
 * tooltip 携带真实 error.message（I1：墓碑内容回链到真实捕获事件，非编造文案）；
 * 域标记复用所在面（data-blackbox="chain|panel"，不新增域值）。
 */
import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'

import { COLOR_BG, COLOR_BORDER, COLOR_PRESENT, FONT_STACK } from '../shared/chainGeometry'

export interface BlackboxGuardProps {
  /** chain = 常驻小仪表（墓碑点击复活）；panel = 完整面板（关闭即卸载复活） */
  readonly variant: 'chain' | 'panel'
  /** panel 变体必填：关闭面板（宿主 setOpen(false) → Guard 整体卸载 = 状态清零） */
  readonly onClosePanel?: () => void
  /** 可选（React 19 createElement 第三参传 children 的类型纪律：required children 会误报宿主侧 TS2769） */
  readonly children?: ReactNode
}

export interface BlackboxGuardState {
  readonly error: Error | null
}

const BASE_STYLE = {
  background: COLOR_BG,
  border: `1px solid ${COLOR_BORDER}`,
  color: COLOR_PRESENT,
  fontFamily: FONT_STACK,
  borderRadius: 0,
  WebkitAppRegion: 'no-drag' // §4.4：父容器是拖拽区，显式脱离
} as const

export class BlackboxGuard extends Component<BlackboxGuardProps, BlackboxGuardState> {
  state: BlackboxGuardState = { error: null }

  static getDerivedStateFromError(error: Error): BlackboxGuardState {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // fail-visible：显式留痕（不静默消失）；一次性事件，非周期上报
    console.error('[blackbox] OFFLINE —— 渲染层崩溃被 Guard 确证捕获:', error.message, info.componentStack)
  }

  /** 链位复活：人类点击墓碑 → 清错重挂载子树（再崩再捕获回墓碑，无自动循环） */
  private readonly reset = (): void => this.setState({ error: null })

  render(): ReactNode {
    const { error } = this.state
    if (!error) return this.props.children

    if (this.props.variant === 'chain') {
      // 链位墓碑：立在链原位（顶栏内联）；点击 = 复活
      return (
        <span
          data-blackbox="chain"
          role="button"
          title={`BLACKBOX OFFLINE（确证：渲染层崩溃）——${error.message}；点击尝试重新挂载`}
          onClick={this.reset}
          style={{ ...BASE_STYLE, display: 'inline-flex', alignItems: 'center', padding: '1px 6px', cursor: 'pointer', fontSize: 11, letterSpacing: '.08em' }}>
          OFFLINE
        </span>
      )
    }

    // 面板位墓碑：立在面板锚定位（与 BlackboxPanel 非 FULL 同位）；[关闭] = 卸载复活
    return (
      <div
        data-blackbox="panel"
        style={{
          ...BASE_STYLE,
          position: 'absolute',
          top: '100%',
          right: 0,
          marginTop: 8,
          zIndex: 1200,
          padding: '8px 10px',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          whiteSpace: 'nowrap',
          fontSize: 11
        }}>
        <span title={error.message}>BLACKBOX OFFLINE · 面板已崩溃</span>
        <button
          type="button"
          onClick={this.props.onClosePanel}
          style={{ ...BASE_STYLE, fontSize: 10, padding: '1px 6px', cursor: 'pointer' }}>
          关闭（可从生命链重新打开）
        </button>
      </div>
    )
  }
}
