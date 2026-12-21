/**
 * F17 R5 / D4（B4+B5 批）：ConnectionRecoveryBar 呈现与交互——浏览器套件（s0402 前端闸门）。
 *
 * 机判判据（设计稿 §4.1 V2/V3）：
 *   V2 独立状态显式区分：断连窗口内 DOM 存在恢复条锚点 `data-recovery-bar`；
 *   V3 人类提示 + 可打断：点击「停止自动恢复」后条变停止态（`已停止自动恢复`）且出现「继续」。
 * 数据源 = 协调器只读视图（真单例 + 真 register/notifyConnectionState；无 mock 断言实现细节）。
 */
import { act, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

import { connectionRecoveryCoordinator } from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'

import ConnectionRecoveryBar from '../ConnectionRecoveryBar'

const S = 'sess-bar-f17r5b4b5'

const settle = async (): Promise<void> => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 20))
  })
}

const registerBinding = (): void =>
  connectionRecoveryCoordinator.register({
    sessionId: S,
    kind: 'channel',
    turnStartedAt: Date.now(),
    isMessageActive: () => true,
    kernelSessionId: () => 'ses_k',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    pullResume: async () => ({ ok: true })
  })

describe('F17 R5 D4 ConnectionRecoveryBar（恢复条）', () => {
  beforeEach(() => {
    connectionRecoveryCoordinator.__disposeAllForTest()
  })
  afterEach(() => {
    connectionRecoveryCoordinator.__disposeAllForTest()
  })

  it('无恢复进行 ⇒ 条不在场（默认渲染不受影响）', async () => {
    render(<ConnectionRecoveryBar sessionId={S} />)
    await settle()
    expect(document.querySelector('[data-recovery-bar]')).toBeNull()
  })

  it('断边沿 ⇒ 恢复条在场 + 文案含「自动恢复中」+ 停止按钮在场', async () => {
    registerBinding()
    render(<ConnectionRecoveryBar sessionId={S} />)
    await act(async () => {
      connectionRecoveryCoordinator.notifyConnectionState(S, false)
    })
    await settle()
    expect(document.querySelector('[data-recovery-bar]')).not.toBeNull()
    expect(document.body.textContent).toContain('自动恢复中')
    expect(document.querySelector('[data-testid="connection-recovery-stop"]')).not.toBeNull()
  })

  it('点击「停止自动恢复」⇒ 条变停止态 + 出现「继续」按钮（可打断）', async () => {
    registerBinding()
    render(<ConnectionRecoveryBar sessionId={S} />)
    await act(async () => {
      connectionRecoveryCoordinator.notifyConnectionState(S, false)
    })
    await settle()

    const stop = document.querySelector<HTMLButtonElement>('[data-testid="connection-recovery-stop"]')
    expect(stop).not.toBeNull()
    await act(async () => {
      stop!.click()
    })
    await settle()

    expect(document.body.textContent).toContain('已停止自动恢复')
    expect(document.querySelector('[data-testid="connection-recovery-stop"]')).toBeNull()
    const retry = document.querySelector<HTMLButtonElement>('[data-testid="connection-recovery-retry"]')
    expect(retry).not.toBeNull()

    // 继续 ⇒ 回到恢复态（探测）
    await act(async () => {
      retry!.click()
    })
    await settle()
    expect(document.body.textContent).toContain('自动恢复中')
  })
})
