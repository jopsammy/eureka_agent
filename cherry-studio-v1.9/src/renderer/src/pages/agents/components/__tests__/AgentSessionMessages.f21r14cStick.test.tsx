/**
 * F21 R14 Lane C / 案4：AgentSessionMessages ↔ useStickToBottom 接线集成（通道 A，红先证两跑）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14C_自动跟随下拉.md
 * 覆盖（hook 单测 useStickToBottom.f21r14c.test.tsx 之外的「接线面」）：
 * - R2 恢复①：SEND_MESSAGE 事件 → recoverToBottom（直接回底 + 恢复跟随）；
 * - R3 恢复③：只读子视图「新流开启」边沿（捕获 onChunk 注入 user-message）→ 直接回底；
 * - 两案均含「释放态内容增高不跟随」红对照（证明 release 确实生效、恢复确有作用）。
 * 恢复②（remount）由 hook 单测 G7 覆盖（组件 key=sessionId 重挂载 ⇒ hook 重挂载同构）。
 *
 * 红先证两跑制（AGENTS §4.13）：每条判据 = 反事实断言（故意期望错误 ⇒ 期望
 * AssertionError）+ 正向断言。mock 与 historyPaging.test.tsx 同法（该 harness 已在
 * renderer-browser 实证）；差异：EventService 用真微型 emitter（可触发 SEND_MESSAGE）、
 * NarrowLayout 保真 ref 透传（stick 内容观测点）、onChunk 回调捕获（流边沿注入）。
 */
/// <reference types="@vitest/browser/context" />
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const SESSION = 'session-r14c'
const SEND_MESSAGE_EVENT = 'SEND_MESSAGE'
const TOTAL_MESSAGES = 12

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const mocks = vi.hoisted(() => {
  const emitterHandlers = new Map<string, Set<(payload?: unknown) => void>>()
  return {
    storeRef: {
      current: null as unknown as {
        dispatch: (a: unknown) => unknown
        getState: () => unknown
        subscribe: (listener: () => void) => () => void
      }
    },
    captured: { onChunk: null as null | ((event: unknown) => void) },
    emitter: {
      on(name: string, cb: (payload?: unknown) => void) {
        if (!emitterHandlers.has(name)) emitterHandlers.set(name, new Set())
        emitterHandlers.get(name)!.add(cb)
        return () => emitterHandlers.get(name)!.delete(cb)
      },
      emit(name: string) {
        for (const cb of emitterHandlers.get(name) ?? []) cb()
      }
    }
  }
})

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))
vi.mock('@renderer/types', () => ({
  TopicType: { Chat: 'chat', Session: 'session' }
}))
vi.mock('@renderer/components/ContextMenu', () => ({
  default: ({ children }: PropsWithChildren) => <div>{children}</div>
}))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ messageNavigation: 'none' })
}))
// useTimer 真等价：loadMoreMessages 的 300ms 补页节流语义保留 + setTimeoutTimer
// **跨渲染稳定**（生产 useTimer = useCallback 稳定引用；若每次渲染新建函数，
// useScrollPosition 恢复 effect 每渲染重跑 scrollTo(0)，抹掉程序性滚动——R14C 实证）
vi.mock('@renderer/hooks/useTimer', () => {
  const timers = new Map<string, ReturnType<typeof setTimeout>>()
  const setTimeoutTimer = (name: string, fn: () => void, ms?: number) => {
    const prev = timers.get(name)
    if (prev) clearTimeout(prev)
    const timer = setTimeout(fn, ms ?? 0)
    timers.set(name, timer)
    return () => clearTimeout(timer)
  }
  return { useTimer: () => ({ setTimeoutTimer }) }
})
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({
  default: ({ messages }: { messages: Message[] }) => (
    <div data-testid="msg-group" data-msg-id={messages[0]?.id} style={{ height: 200, flexShrink: 0 }} />
  )
}))
// NarrowLayout 保真：ref 透传（React 19 ref-as-prop）+ style 保真 + data-testid（增高注入点）
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({
  default: ({
    children,
    style,
    ref
  }: PropsWithChildren<{ style?: React.CSSProperties; ref?: React.Ref<HTMLDivElement | null> }>) => (
    <div data-testid="narrow" ref={ref} style={style}>
      {children}
    </div>
  )
}))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
// EventService：真微型 emitter（SEND_MESSAGE 触发面——组件经 EventEmitter.on 订阅）
// （vi.mock 工厂不得引用顶层变量：EVENT_NAMES 值直接内联，与 vi.hoisted 的 emitter 分离）
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE' },
  EventEmitter: {
    on: (name: string, cb: (payload?: unknown) => void) => mocks.emitter.on(name, cb),
    emit: (name: string) => mocks.emitter.emit(name),
    off: () => {}
  }
}))
vi.mock('@renderer/services/MessagesService', () => ({
  getGroupedMessages: (messages: Message[]) => Object.fromEntries(messages.map((m) => [m.id, [m]]))
}))
vi.mock('@renderer/store/messageBlock', () => {
  const emptyEntities: Record<string, never> = {}
  return {
    updateOneBlock: (payload: unknown) => ({ type: 'messageBlock/updateOneBlock', payload }),
    messageBlocksSelectors: { selectEntities: () => emptyEntities }
  }
})
vi.mock('@renderer/store/u6Signal', () => ({
  u6SignalActions: { signalReceived: vi.fn() }
}))
vi.mock('@renderer/utils/abortController', () => ({ addAbortController: () => {} }))
vi.mock('@ide-panel/governance', () => ({
  GOV_BLOCK_CLASS: 'gov-block',
  GOV_VISUAL: { accent: '#d97706', border: '#d97706', bg: 'rgba(217,119,6,0.06)' }
}))
vi.mock('antd', () => ({ Spin: () => null, Button: () => null }))
vi.mock('lucide-react', () => ({
  ChevronDown: () => null,
  ChevronRight: () => null,
  ChevronUp: () => null,
  ShieldCheck: () => null,
  Archive: () => null,
  GitFork: () => null,
  CircleX: () => null,
  LoaderCircle: () => null,
  RotateCw: () => null
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))
vi.mock('@renderer/hooks/useMessageOperations', async () => {
  const React = await import('react')
  const { selectMessagesForTopic } = await import('@renderer/store/newMessage')
  const EMPTY: Message[] = []
  return {
    useEurekaSessionId: () => '',
    useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
    // F21 R14E 起 AgentSessionMessages 另导入 selectNewTopicLoading（WorkingIndicator 驱动；
    // Browser Mode mock 导出面须与组件导入面一致——AGENTS §4.8，缺名即 ESM 链接期炸）
    selectNewTopicLoading: () => false,
    useTopicMessages: (topicId: string) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () =>
          selectMessagesForTopic(
            mocks.storeRef.current.getState() as Parameters<typeof selectMessagesForTopic>[0],
            topicId
          ) ?? EMPTY
      )
  }
})
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        const messages = (await window.electron?.ipcRenderer.invoke('agent-message:get-history', {
          sessionId
        })) as Message[]
        dispatch(newMessagesActions.messagesReceived({ topicId, messages: messages ?? [] }))
      },
    loadTopicMessagesThunk: () => async () => {},
    setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {}, isClosed: false }),
    addChannelUserMessage: () => {}
  }
})
vi.mock('@renderer/store', async () => {
  const React = await import('react')
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(mocks.storeRef.current.subscribe, () =>
        selector(mocks.storeRef.current.getState())
      ),
    useAppStore: () => mocks.storeRef.current,
    default: {
      dispatch: (a: unknown) => mocks.storeRef.current.dispatch(a),
      getState: () => mocks.storeRef.current.getState(),
      subscribe: (cb: () => void) => mocks.storeRef.current.subscribe(cb)
    },
    persistor: {},
    handleSaveData: () => {}
  }
})

import AgentSessionMessages from '../AgentSessionMessages'

const VIEWPORT_H = 300

// jsdom project（无布局语义：scrollHeight 恒 0、RO 为 no-op 桩）不收本判据——
// 本文件唯一权威执行面 = renderer-browser（既有 browser 文件同族红噪的收敛护栏）。
const isJsdom = typeof navigator !== 'undefined' && /jsdom/i.test(navigator.userAgent)

const makeMessage = (i: number): Message =>
  ({
    id: `m${String(i).padStart(2, '0')}`,
    role: 'user',
    assistantId: 'agent-a',
    askId: `m${String(i).padStart(2, '0')}`,
    type: 'text',
    content: `history message ${i}`,
    createdAt: new Date(Date.UTC(2026, 9, 11, 0, i, 0)).toISOString(),
    status: 'success',
    blocks: []
  }) as unknown as Message

const HISTORY: Message[] = Array.from({ length: TOTAL_MESSAGES }, (_, i) => makeMessage(i))

const createTestStore = () => configureStore({ reducer: { messages: newMessagesReducer } })

const setupTestEnv = () => {
  mocks.storeRef.current = createTestStore()
  mocks.captured.onChunk = null
  Object.defineProperty(window, 'keyv', {
    value: { get: () => undefined, set: vi.fn() },
    configurable: true,
    writable: true
  })
  Object.defineProperty(window, 'electron', {
    value: {
      ipcRenderer: {
        invoke: async (channel: string) => {
          if (channel === 'agent-message:get-history') return HISTORY
          return undefined
        }
      }
    },
    configurable: true,
    writable: true
  })
  Object.defineProperty(window, 'api', {
    value: {
      agentSessionStream: {
        subscribe: async () => ({ success: true }),
        unsubscribe: async () => ({ success: true }),
        onChunk: (cb: (event: unknown) => void) => {
          mocks.captured.onChunk = cb
          return () => {
            mocks.captured.onChunk = null
          }
        },
        isSessionDirty: async () => ({ dirty: true }),
        clearSessionDirty: async () => ({ success: true }),
        abort: async () => ({ success: true })
      }
    },
    configurable: true,
    writable: true
  })
}

const scrollEl = () => document.getElementById('messages') as HTMLElement

const renderView = (readOnly = false) => {
  const utils = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} readOnly={readOnly} />)
  scrollEl().style.height = `${VIEWPORT_H}px`
  return utils
}

const groupEls = () => Array.from(document.querySelectorAll<HTMLElement>('[data-testid="msg-group"]'))

const awaitInitialPage = async () => {
  await waitFor(
    () => {
      expect(groupEls().length).toBeGreaterThan(0)
    },
    { timeout: 4000 }
  )
  await act(async () => {
    await sleep(250) // 覆盖挂载恢复安定窗（rAF+60/160ms）
  })
}

const atBottom = (el: HTMLElement, tol = 5) => el.scrollTop >= el.scrollHeight - el.clientHeight - tol

/** 释放：wheel 上滚（判据主信号；与 hook 监听同事件链） */
const wheelUp = async (el: HTMLElement) => {
  await act(async () => {
    el.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, bubbles: true }))
    await sleep(30)
  })
}

/** 内容增高注入：向内容外壳（NarrowLayout 保真 mock）追加定高块 ⇒ RO 触发。
 *  插入 DOM 首位——外层 style 为 column-reverse（组件真实布局）：首子 = 视觉底 =
 *  流式新增内容的真实位置（避免插入视觉顶部触发浏览器 overflow-anchor 的自动补偿）。 */
const appendGrowth = async (h: number) => {
  await act(async () => {
    const narrow = document.querySelector('[data-testid="narrow"]') as HTMLElement
    const growth = document.createElement('div')
    growth.style.height = `${h}px`
    growth.style.flexShrink = '0'
    narrow.insertBefore(growth, narrow.firstChild)
    await sleep(80)
  })
}

describe.skipIf(isJsdom)('AgentSessionMessages × useStickToBottom 接线（R14C 案4，红先证两跑）', () => {
  beforeEach(() => {
    setupTestEnv()
  })

  it('R2 恢复①：SEND_MESSAGE ⇒ 直接回底 + 恢复跟随（含释放态红对照）', { timeout: 20000 }, async () => {
    renderView()
    await awaitInitialPage()
    const el = scrollEl()
    // 初始在底（挂载恢复）
    expect(atBottom(el)).toBe(true)

    // 释放：wheel 上滚 ⇒ 增高不跟随（红对照）
    await wheelUp(el)
    await appendGrowth(400)
    const sh1 = el.scrollHeight
    // RED：反事实断言「释放态仍跟随（贴底）」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(el.scrollTop).toBeGreaterThanOrEqual(sh1 - el.clientHeight - 5)).toThrow()
    // GREEN：冻结在释放位置
    expect(el.scrollTop).toBeLessThan(sh1 - el.clientHeight - 10)

    // 发送消息（接线：SEND_MESSAGE → recoverToBottom）
    await act(async () => {
      mocks.emitter.emit(SEND_MESSAGE_EVENT)
      await sleep(260) // 安定窗（160ms）+ 余量
    })
    // GREEN：直接回底
    expect(atBottom(el)).toBe(true)
    // 恢复跟随：再增高 ⇒ 继续锚底
    await appendGrowth(220)
    await waitFor(() => expect(atBottom(el)).toBe(true))
  })

  it('R3 恢复③：只读子视图新流开启边沿（user-message 帧）⇒ 直接回底 + 恢复跟随', { timeout: 20000 }, async () => {
    renderView(true)
    await awaitInitialPage()
    const el = scrollEl()
    expect(atBottom(el)).toBe(true)

    // 释放 + 拉开到历史位（视口离开底部）
    await wheelUp(el)
    await act(async () => {
      el.scrollTop = el.scrollTop - 300
      await sleep(60)
    })

    // 新流开启边沿：捕获的 onChunk 注入子会话 user-message
    // （子会话无发送入口；loadingMap 无生产消费方 → 以流开启边沿同语义实现，见变更档）
    const onChunk = mocks.captured.onChunk
    expect(onChunk).toBeTruthy()
    await act(async () => {
      onChunk!({ sessionId: SESSION, type: 'user-message', userMessage: { text: '下一轮', images: [] } })
      await sleep(260)
    })
    // RED：反事实断言「边沿后仍停留历史位（未恢复）」——故意期望错误 ⇒ 必须抛 AssertionError
    expect(() => expect(el.scrollTop).toBeLessThan(200)).toThrow()
    // GREEN：直接回底
    expect(atBottom(el)).toBe(true)
    // 跟随保持：增高跟随
    await appendGrowth(300)
    await waitFor(() => expect(atBottom(el)).toBe(true))
  })
})
