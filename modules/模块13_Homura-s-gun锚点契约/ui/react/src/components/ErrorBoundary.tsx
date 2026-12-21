/**
 * H-13a · 局部 error boundary：只葬送 HSG 面板，不炸宿主主聊天。
 * 崩溃时渲染紧凑墓碑卡（tombstone），提供重试 / 关闭两个出口。
 */
import { Component, Fragment, type ErrorInfo, type ReactNode } from 'react'
import styled from 'styled-components'
import { HSG, HSG_FONT, HSG_MONO } from '../theme'

export interface HsgErrorBoundaryProps {
  onClose: () => void
  children: ReactNode
}

interface HsgErrorBoundaryState {
  error: Error | null
  retryKey: number
}

export class HsgErrorBoundary extends Component<HsgErrorBoundaryProps, HsgErrorBoundaryState> {
  state: HsgErrorBoundaryState = { error: null, retryKey: 0 }

  static getDerivedStateFromError(error: Error): Partial<HsgErrorBoundaryState> {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('[hsg-ui] render failed', error, info)
  }

  private handleRetry = (): void => {
    this.setState((prev) => ({ error: null, retryKey: prev.retryKey + 1 }))
  }

  render(): ReactNode {
    if (this.state.error) {
      const message = this.state.error.message || this.state.error.name || '未知错误'
      return (
        <Tombstone data-hsg-boundary="tombstone" role="alert">
          <Title>锚点星座面板异常</Title>
          <Message>{message}</Message>
          <Actions>
            <Button type="button" data-hsg-boundary-retry="true" onClick={this.handleRetry}>
              重试
            </Button>
            <Button type="button" data-hsg-boundary-close="true" onClick={this.props.onClose}>
              关闭
            </Button>
          </Actions>
        </Tombstone>
      )
    }
    return <Fragment key={this.state.retryKey}>{this.props.children}</Fragment>
  }
}

const Tombstone = styled.div`
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 2101;
  display: grid;
  gap: 6px;
  max-width: 360px;
  padding: 12px 14px;
  border: 1px solid rgba(248, 113, 113, 0.55);
  border-radius: 12px;
  background: rgba(54, 16, 26, 0.96);
  color: #ffd9df;
  font-family: ${HSG_FONT};
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.5);
`
const Title = styled.strong`
  color: ${HSG.critical};
  font-size: 13px;
`
const Message = styled.span`
  font-family: ${HSG_MONO};
  font-size: 10.5px;
  word-break: break-all;
  opacity: 0.85;
`
const Actions = styled.div`
  display: flex;
  gap: 8px;
  margin-top: 4px;
`
const Button = styled.button`
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 7px;
  background: rgba(255, 255, 255, 0.06);
  color: ${HSG.text};
  font-size: 11px;
  padding: 4px 10px;
  cursor: pointer;
  &:hover {
    border-color: ${HSG.accent};
  }
`
