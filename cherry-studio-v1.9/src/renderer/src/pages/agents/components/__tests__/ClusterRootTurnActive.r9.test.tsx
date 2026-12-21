/**
 * R9 T3 · H（2026-10-27）：真实活跃源 hook（**不 mock**，G-T2b P1-8）。
 *
 * 覆盖：`useClusterRootTurnActive` 经真实 store 的 `messages.loadingByTopic` +
 * `isTopicRunning` 求值（与输入栏停止钮同源），以及 `topicLoadingOf` 的键语义。
 */
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import store from '@renderer/store'
import { newMessagesActions } from '@renderer/store/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'

import { topicLoadingOf, useClusterRootTurnActive } from '../../hooks/useClusterRootTurnActive'

const ROOT = 'root-r9-real'
const TOPIC = buildAgentSessionTopicId(ROOT)

const Probe = ({ sid }: { sid: string | null }) => (
  <span data-r9-real-active={String(useClusterRootTurnActive(sid))} />
)

const setLoading = (loading: boolean): void => {
  act(() => {
    store.dispatch(newMessagesActions.setTopicLoading({ topicId: TOPIC, loading }))
  })
}

afterEach(() => {
  setLoading(false)
  cleanup()
})

describe('useClusterRootTurnActive（真实 store，无 mock）', () => {
  it('loadingByTopic[topicId] 翻转 ⇒ active 翻转（真实订阅）', () => {
    const { container } = render(<Probe sid={ROOT} />)
    const anchor = (): string | null =>
      container.querySelector('[data-r9-real-active]')?.getAttribute('data-r9-real-active') ?? null

    expect(anchor(), '器械自检：探针组件已渲染').toBe('false')

    setLoading(true)
    expect(anchor()).toBe('true')

    setLoading(false)
    expect(anchor()).toBe('false')
    // 红先证（反事实）：false 时若断言 true 必抛
    expect(() => expect(anchor()).toBe('true')).toThrow()
  })

  it('null 会话 ⇒ 不活跃（不读任何 topic）', () => {
    const { container } = render(<Probe sid={null} />)
    const value = container.querySelector('[data-r9-real-active]')?.getAttribute('data-r9-real-active')
    expect(value).toBe('false')
  })

  it('topicLoadingOf：按 topic 键取 loading（缺键 / 空 topic ⇒ false）', () => {
    expect(topicLoadingOf({ [TOPIC]: true }, TOPIC)).toBe(true)
    expect(topicLoadingOf({ [TOPIC]: true }, `${TOPIC}-other`)).toBe(false)
    expect(topicLoadingOf(undefined, TOPIC)).toBe(false)
    expect(topicLoadingOf({ [TOPIC]: true }, '')).toBe(false)
    expect(() => expect(topicLoadingOf({}, TOPIC)).toBe(true)).toThrow()
  })
})
