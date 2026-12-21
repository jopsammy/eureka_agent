/**
 * f37 H-13b（2026-10-31）· Homura-s-gun 宿主挂点辅助。
 *
 * 职责（CONTRACT.md §H-13b）：
 * - portal host：在 `document.body` 上惰性创建稳定宿主（`[data-hsg-host]`），供 overlay / 错误墓碑挂载，
 *   避免被顶栏布局（transform / overflow）裁切；
 * - 局部 error boundary：HSG 子树抛错只葬送自身（紧凑墓碑 + 重试），不炸主聊天；
 * - 生命周期：宿主按 refcount 创建 / 释放，不在模块加载期触碰 DOM。
 *
 * 边界：不 import 模块13 `ui/react/src`；只消费 `@eureka/hsg-ui` 公开导出面（由 H-13b 调用方进行）。
 * 注：本文件保持 `.ts`（写面定义），故不使用 JSX 语法，等价以 `createElement` 构造。
 */
import { Component, Fragment, createElement, useEffect, type ErrorInfo, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

export const HSG_HOST_ATTR = 'data-hsg-host'

let hostEl: HTMLElement | null = null
let hostOwners = 0

function createHostElement(): HTMLElement | null {
  if (typeof document === 'undefined' || !document.body) return null
  const element = document.createElement('div')
  element.setAttribute(HSG_HOST_ATTR, 'true')
  document.body.appendChild(element)
  return element
}

/**
 * 惰性确保 portal host 存在并返回（不持有所有权）。
 * 已挂载的既有宿主优先复用（例如热重载 / 二次挂载）。
 */
export function getHsgHostElement(): HTMLElement | null {
  if (typeof document === 'undefined') return null
  if (hostEl && hostEl.isConnected) return hostEl
  const existing = document.querySelector<HTMLElement>(`[${HSG_HOST_ATTR}]`)
  if (existing) {
    hostEl = existing
    return existing
  }
  hostEl = createHostElement()
  return hostEl
}

/** 取得宿主所有权（按 refcount +1；首个持有者负责创建）。 */
export function acquireHsgHost(): HTMLElement | null {
  hostOwners += 1
  return getHsgHostElement()
}

/** 释放宿主所有权（按 refcount -1；归零即移除本次创建的宿主）。 */
export function releaseHsgHost(): void {
  if (typeof document === 'undefined') return
  hostOwners = Math.max(0, hostOwners - 1)
  if (hostOwners === 0 && hostEl) {
    hostEl.remove()
    hostEl = null
  }
}

export interface HsgPortalProps {
  children: ReactNode
  /** 测试 / 特殊宿主可显式传入目标；缺省使用惰性 portal host。 */
  host?: HTMLElement | null
}

/** 把子树挂到 body 级宿主；浏览器缺席（SSR / 测试早期）时退化为不渲染。 */
export function HsgPortal({ children, host }: HsgPortalProps) {
  if (typeof document === 'undefined') return null
  const target = host ?? getHsgHostElement()
  if (!target) return null
  return createPortal(children, target)
}

export interface HsgHostBoundaryProps {
  children: ReactNode
  /** 观测出口（不改变恢复语义）。 */
  onError?: (error: Error) => void
  /** 墓碑标题（默认「星座面板异常」）。 */
  title?: string
}

interface HsgHostBoundaryState {
  error: Error | null
  retryKey: number
}

const TOMBSTONE_STYLE = {
  position: 'fixed',
  right: 24,
  bottom: 24,
  zIndex: 2101,
  display: 'grid',
  gap: 6,
  maxWidth: 360,
  padding: '12px 14px',
  border: '1px solid rgba(248, 113, 113, 0.55)',
  borderRadius: 12,
  background: 'rgba(54, 16, 26, 0.96)',
  color: '#ffd9df',
  fontSize: 12,
  boxShadow: '0 18px 48px rgba(0, 0, 0, 0.5)'
} as const

const TITLE_STYLE = { color: '#f87171', fontSize: 13 } as const
const MESSAGE_STYLE = { wordBreak: 'break-all', opacity: 0.85, fontSize: 10.5 } as const
const ACTIONS_STYLE = { display: 'flex', gap: 8, marginTop: 4 } as const
const BUTTON_STYLE = {
  border: '1px solid rgba(255, 255, 255, 0.18)',
  borderRadius: 7,
  background: 'rgba(255, 255, 255, 0.06)',
  color: '#e6ecff',
  fontSize: 11,
  padding: '4px 10px',
  cursor: 'pointer'
} as const

/**
 * 局部 error boundary：只葬送 HSG 子树，绝不向主聊天冒泡。
 * 墓碑通过 portal host 渲染（顶栏崩溃时仍可见），提供「重试」与「关闭」。
 */
export class HsgHostBoundary extends Component<HsgHostBoundaryProps, HsgHostBoundaryState> {
  state: HsgHostBoundaryState = { error: null, retryKey: 0 }

  static getDerivedStateFromError(error: Error): Partial<HsgHostBoundaryState> {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    this.props.onError?.(error)
    console.error('[hsg-host] render failed', error, info)
  }

  private handleRetry = (): void => {
    this.setState((prev) => ({ error: null, retryKey: prev.retryKey + 1 }))
  }

  private handleDismiss = (): void => {
    this.setState({ error: null })
  }

  private renderTombstone(): ReactNode {
    const message = this.state.error?.message || this.state.error?.name || '未知错误'
    return createElement(
      HsgPortal,
      null,
      createElement(
        'div',
        { 'data-hsg-host-guard': 'tombstone', role: 'alert', style: TOMBSTONE_STYLE },
        createElement('strong', { style: TITLE_STYLE }, this.props.title ?? '星座面板异常'),
        createElement('span', { style: MESSAGE_STYLE }, message),
        createElement(
          'div',
          { style: ACTIONS_STYLE },
          createElement(
            'button',
            { type: 'button', 'data-hsg-host-retry': 'true', onClick: this.handleRetry, style: BUTTON_STYLE },
            '重试'
          ),
          createElement(
            'button',
            { type: 'button', 'data-hsg-host-dismiss': 'true', onClick: this.handleDismiss, style: BUTTON_STYLE },
            '关闭'
          )
        )
      )
    )
  }

  render(): ReactNode {
    if (this.state.error) return this.renderTombstone()
    return createElement(Fragment, { key: this.state.retryKey }, this.props.children)
  }
}

export interface HsgHostProps {
  children: ReactNode
  onError?: (error: Error) => void
}

/**
 * 常驻宿主：持有 portal host 生命周期 + 局部 error boundary。
 * 子节点（trigger）仍内联渲染在顶栏；overlay 自身为 fixed，墓碑经 portal 落到 body。
 */
export function HsgHost({ children, onError }: HsgHostProps) {
  useEffect(() => {
    acquireHsgHost()
    return () => releaseHsgHost()
  }, [])

  return createElement(HsgHostBoundary, { onError, children })
}

export default HsgHost
