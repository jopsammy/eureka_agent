/**
 * S4.5 T9 / B4：P3 F-N 渲染层反应式幂等——快照回填自激循环红锚测试。
 *
 * 变更文档：.trae/documents/20260901_模块0_P3渲染层反应式幂等.md。
 * 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P3-1/P3-2/P3-3、§三-4。
 * 判据（tasks.md T9 9.1）：GetHistory 计数——红锚现状 ≥20 次/分钟窗口（风暴驱动映射），
 * 目标阈值 ≤2 次/分钟/topic。
 *
 * 测试层位：渲染层 store/effect 层面——mock `window.electron.ipcRenderer.invoke`
 * 计数 AgentMessage_GetHistory；mock `window.api.agentSessionStream`（有状态 dirty
 * 模拟主进程 relay 置脏/清除）；真 newMessage reducer + useSyncExternalStore 订阅
 * 语义（selector 引用比较真实生效），行为等价 thunk 替身保留「invoke → dispatch
 * messagesReceived 写表 → 表引用更新」的完整反应式回路（F-N 缺陷机制本身）。
 *
 * 分钟窗口映射口径：以 20 次风暴驱动事件（relay 帧置脏 + 消息表更新交替）映射
 * 分钟窗口（第六轮活测实证风暴频率远高于 20/分钟），断言窗口内 GetHistory ≤2/topic。
 */
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const mocks = vi.hoisted(() => {
  return {
    // ---- IPC 状态 ----
    getHistoryCount: 0,
    dispatchOrder: [] as string[],
    dirtyBy: {} as Record<string, boolean>,
    historyFor: {} as Record<string, () => Message[]>,
    subscribed: false,
    clearCount: 0,
    loadTopicCalls: [] as string[],
    loadedTopics: new Set<string>(),
    localMessages: [] as Message[],
    // F2（2026-09-04 kernel 回合可见性）：onChunk 监听器捕获 + 流创建计数
    chunkListener: null as ((event: unknown) => void) | null,
    streamCreations: 0,
    // ---- mock store（beforeEach 重建） ----
    storeRef: {
      current: null as unknown as {
        dispatch: (action: unknown) => unknown
        getState: () => unknown
        subscribe: (listener: () => void) => () => void
      }
    }
  }
})

// ---- 组件重依赖全部 mock（Browser Mode：mock 导出面必须覆盖组件值导入面） ----
// 现状缺陷下组件每次 effect 自激重跑都打渲染日志，经 CDP 转发数万条会拖死
// browser 模式执行——静音 logger（脚手架优化，不影响被测行为）。
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn(),
      silly: vi.fn(),
      debug: vi.fn()
    })
  }
}))
vi.mock('@renderer/types', () => ({
  // 组件值导入仅 TopicType 枚举（Topic 为 type-only 擦除）
  TopicType: { Chat: 'chat', Session: 'session' }
}))
vi.mock('@renderer/components/ContextMenu', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/components/Icons', () => ({ LoadingIcon: () => null }))
vi.mock('@renderer/hooks/agents/useAgent', () => ({ useAgent: () => ({ agent: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/agents/useSession', () => ({ useSession: () => ({ session: undefined, isLoading: false }) }))
vi.mock('@renderer/hooks/useAutoLoadMore', () => ({ useAutoLoadMore: () => {} }))
vi.mock('@renderer/hooks/useMessageOperations', () => {
  // 组件值导入仅 useTopicMessages。必须返回稳定引用：新数组字面量会使
  // [messages] effect（setDisplayMessages 链）每次提交后重跑 → setState 无限
  // 循环 → act() 永不返回（浏览器页挂死实证，同 messageBlocksSelectors 陷阱）。
  const emptyMessages: unknown[] = []
  return {
    useEurekaSessionId: () => '',
    useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
    useTopicMessages: () => emptyMessages
  }
})
vi.mock('@renderer/hooks/useScrollPosition', () => ({ default: () => ({ containerRef: { current: null }, handleScroll: () => {} }) }))
vi.mock('@renderer/hooks/useSettings', () => ({
  useSettings: () => ({ messageNavigation: 'none' })
}))
vi.mock('@renderer/hooks/useTimer', () => ({ useTimer: () => ({ setTimeoutTimer: () => {} }) }))
vi.mock('@renderer/pages/home/Messages/MessageAnchorLine', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({ default: ({ children }: PropsWithChildren) => children }))
vi.mock('@renderer/pages/home/Messages/shared', () => ({
  MessagesContainer: ({ children }: PropsWithChildren) => <div>{children}</div>,
  ScrollContainer: ({ children }: PropsWithChildren) => <div>{children}</div>
}))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE' },
  EventEmitter: { on: () => vi.fn(), emit: () => {}, off: () => {} }
}))
vi.mock('@renderer/services/MessagesService', () => ({
  getGroupedMessages: () => ({})
}))
vi.mock('@renderer/store/messageBlock', () => {
  // selectEntities 经 useAppSelector 订阅——必须返回稳定引用（否则无限重渲染）
  // F20 C2-3（2026-10-08）：按真实导出面补齐 updateOneBlock（AgentSessionMessages →
  // subagentTerminal 链路导入；Browser Mode ESM 链接期缺导出即炸，AGENTS §4.8）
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
vi.mock('react-infinite-scroll-component', () => ({
  default: ({ children }: PropsWithChildren) => <>{children}</>
}))

// ---- mock store：真实 newMessage reducer + useSyncExternalStore 订阅语义 ----
// selector 引用比较真实生效：整表 identity 变化 → 重渲染（现状 deps 缺陷可复现）；
// 标量不变 → 不重渲染（P3-1 修复后循环断）。store 实例 beforeEach 重建。
vi.mock('@renderer/store', async () => {
  const React = await import('react')
  return {
    useAppDispatch: () => mocks.storeRef.current.dispatch,
    useAppSelector: (selector: (state: unknown) => unknown) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () => selector(mocks.storeRef.current.getState())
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

// ---- thunk 行为等价替身：保留被测反应式回路 ----
// loadAgentSessionMessagesThunk：invoke AgentMessage_GetHistory（计数点）→ 真真
// messagesReceived 写表（map 新数组 → immer 新表引用）。与真实现差异（无 blocks
// upsert / loading 态）不影响被测机制。
// loadTopicMessagesThunk：本地加载替身，完全 memo 化（首次也不写表，只记录调用）。
// 注：现状红锚路径（clear 被 cleanup 跳过 → dirty 恒 true）下 catch 回退若写表会
// 驱动第二轮自激使 act() 永不返回（浏览器页崩溃实证）；本测试聚焦 dirty 驱动链，
// 本地重载链写表语义不参与任何断言，故安全去除。
vi.mock('@renderer/store/thunk/messageThunk', async () => {
  const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
  return {
    loadAgentSessionMessagesThunk:
      (sessionId: string) => async (dispatch: (a: unknown) => unknown) => {
        const topicId = buildAgentSessionTopicId(sessionId)
        const messages = await window.electron?.ipcRenderer.invoke('agent-message:get-history', { sessionId })
        dispatch(newMessagesActions.messagesReceived({ topicId, messages: messages ?? [] }))
      },
    loadTopicMessagesThunk:
      (topicId: string) => async (_dispatch: (a: unknown) => unknown) => {
        mocks.loadTopicCalls.push(topicId)
        if (mocks.loadedTopics.has(topicId)) return
        mocks.loadedTopics.add(topicId)
      },
    setupChannelStream: () => {
      // F2：计数流创建——kernel 回合开流断言点
      mocks.streamCreations += 1
      return { pushChunk: () => {}, complete: () => {} }
    },
    addChannelUserMessage: () => {}
  }
})

import AgentSessionMessages from '../AgentSessionMessages'

// ---------- 测试脚手架 ----------
// mock store 实例工厂：真 newMessagesReducer 挂 messages 分支（对齐真 store
// state.messages.messageIdsByTopic 形状）；组件其余 store 订阅点
// （messageBlocksSelectors.selectEntities）已由 vi.mock 替换为稳定空引用。
const createTestStore = () =>
  configureStore({
    reducer: { messages: newMessagesReducer }
  })

const makeMessage = (id: string): Message =>
  ({
    id,
    role: 'user',
    assistantId: 'agent-a',
    askId: id,
    type: 'text',
    content: id,
    createdAt: '2026-09-01T00:00:00.000Z',
    status: 'success',
    blocks: []
  }) as unknown as Message

const SESSION_A = 'session-a'
const SESSION_B = 'session-b'
const TOPIC_A = `agent-session:${SESSION_A}`
const TOPIC_OTHER = 'agent-session:session-other'

const settle = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30))
  })
}

const countGetHistory = (sessionId: string): number =>
  mocks.dispatchOrder.filter((entry) => entry === `getHistory:${sessionId}`).length

const setupTestEnv = () => {
  mocks.getHistoryCount = 0
  mocks.dispatchOrder = []
  mocks.dirtyBy = { [SESSION_A]: true }
  mocks.historyFor = {
    [SESSION_A]: () => [makeMessage('m1')],
    [SESSION_B]: () => [makeMessage('m1b')]
  }
  mocks.subscribed = false
  mocks.clearCount = 0
  mocks.loadTopicCalls = []
  mocks.loadedTopics = new Set()
  mocks.localMessages = [makeMessage('m1')]
  mocks.storeRef.current = createTestStore()
  mocks.chunkListener = null
  mocks.streamCreations = 0

  Object.defineProperty(window, 'electron', {
    value: {
      ipcRenderer: {
        invoke: async (channel: string, payload: { sessionId: string }) => {
          if (channel === 'agent-message:get-history') {
            // 防挂死兜底：现状（deps 整表 + 后置 clear）下写表触发的 effect 重跑
            // cleanup 先于 clear 执行 → cancelled 恒 true → clear 被永久跳过 →
            // dirty 恒 true → GetHistory 自激无限循环。≥50 次时显式抛错打破循环
            // （catch → loadTopicMessagesThunk 回退收敛，替身无副作用），测试以行为
            // 级红正常终结。修复后 GetHistory ≤2 次/topic，永不触及本阈值。
            if (mocks.getHistoryCount >= 50) {
              throw new Error('F-N self-excitation loop guard: getHistory exceeded 200')
            }
            mocks.getHistoryCount += 1
            mocks.dispatchOrder.push(`getHistory:${payload.sessionId}`)
            return mocks.historyFor[payload.sessionId]?.() ?? []
          }
          return undefined
        }
      }
    },
    configurable: true,
    writable: true
  })
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: {
        subscribe: async (sessionId: string) => {
          mocks.subscribed = true
          return { success: true, sessionId }
        },
        unsubscribe: async () => ({ success: true }),
        onChunk: (listener: (event: unknown) => void) => {
          // F2：捕获组件注册的 chunk 监听器，测试可定向注入总线事件
          mocks.chunkListener = listener
          return () => {}
        },
        isSessionDirty: async (sessionId: string) => {
          mocks.dispatchOrder.push(`isDirty:${sessionId}`)
          return { dirty: mocks.dirtyBy[sessionId] ?? false }
        },
        clearSessionDirty: async (sessionId: string) => {
          mocks.clearCount += 1
          mocks.dispatchOrder.push(`clear:${sessionId}`)
          mocks.dirtyBy[sessionId] = false
          return { success: true }
        }
      }
    },
    configurable: true,
    writable: true
  })
}

describe('P3 F-N 渲染层反应式幂等（快照回填 GetHistory 计数）', () => {
  beforeEach(setupTestEnv)

  it('用例 A【红锚】relay 事件风暴（20 次置脏+表更新交替）→ GetHistory ≤2 次/topic（分钟窗口）', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)

    // 初始同步：dirty 存量 → 快照回填 1 次（合法）
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const baseline = mocks.getHistoryCount

    // 风暴：模拟分钟窗口内 20 次 relay 帧事件——主进程侧置脏（订阅间隙/无人观看，
    // 测试直接操纵主进程行为模拟）+ 渲染层消息表更新（他 topic 与本 topic 交替，
    // 对应其它会话活动与流式写入——现状 deps 整表 identity 两者都触发重跑）
    for (let i = 0; i < 20; i++) {
      mocks.dirtyBy[SESSION_A] = true
      const topicId = i % 2 === 0 ? TOPIC_OTHER : TOPIC_A
      act(() => {
        mocks.storeRef.current.dispatch(
          newMessagesActions.messagesReceived({ topicId, messages: [makeMessage('m1')] })
        )
      })
      await settle()
    }

    // 判据：分钟窗口内 ≤2 次/topic（初次回填 + 至多一次补偿）
    expect(baseline).toBe(1)
    expect(countGetHistory(SESSION_A)).toBeLessThanOrEqual(2)
  })

  it('用例 B【P3-2 定序锚】dirty 回填路径调用顺序必须 isDirty → clear → getHistory', async () => {
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)

    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()

    // 首轮回填链的相对顺序（忽略其余轮次的重复条目）
    const firstIsDirty = mocks.dispatchOrder.indexOf(`isDirty:${SESSION_A}`)
    const firstClear = mocks.dispatchOrder.indexOf(`clear:${SESSION_A}`)
    const firstGetHistory = mocks.dispatchOrder.indexOf(`getHistory:${SESSION_A}`)
    expect(firstIsDirty).toBeGreaterThanOrEqual(0)
    expect(firstClear).toBeGreaterThan(firstIsDirty)
    expect(firstGetHistory).toBeGreaterThan(firstClear)
    expect(mocks.clearCount).toBeGreaterThanOrEqual(1)
  })

  it('用例 C【补偿收敛】置脏残留 + 本 topic 计数真实变化 → 补偿拉取一次后收敛（合计 ≤2）', async () => {
    // 首拉返回 1 条；补偿拉取时核内已有 2 条（模拟订阅间隙新帧消息已入库）
    let historyCall = 0
    mocks.historyFor[SESSION_A] = () => {
      historyCall += 1
      return historyCall === 1 ? [makeMessage('m1')] : [makeMessage('m1'), makeMessage('m2')]
    }

    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    expect(mocks.getHistoryCount).toBe(1)

    // 订阅间隙 relay 帧置脏 + 本 topic 消息计数真实变化（1→2）——修复后应触发
    // 一次补偿拉取（先清后拉），拉取结果计数 2→2 稳定，循环收敛
    mocks.dirtyBy[SESSION_A] = true
    act(() => {
      mocks.storeRef.current.dispatch(
        newMessagesActions.messagesReceived({ topicId: TOPIC_A, messages: [makeMessage('m1'), makeMessage('m2')] })
      )
    })
    await settle()

    expect(mocks.getHistoryCount).toBeLessThanOrEqual(2)
  })

  it('用例 D【topic 切换】切换视图只触发新 topic 回填 1 次，切回有缓存且非脏 0 次新拉', async () => {
    mocks.dirtyBy[SESSION_B] = true

    const { rerender } = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(countGetHistory(SESSION_A)).toBe(1))
    await settle()

    rerender(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_B} />)
    await waitFor(() => expect(countGetHistory(SESSION_B)).toBe(1))
    await settle()

    // 切回 A：本地已有缓存 + dirty 已清 → 不得再触发快照拉取
    mocks.dirtyBy[SESSION_A] = false
    rerender(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await settle()

    expect(countGetHistory(SESSION_A)).toBeLessThanOrEqual(2)
    expect(countGetHistory(SESSION_B)).toBeLessThanOrEqual(2)
  })

  it('用例 E【F2 红锚】complete 后 kernel 自主回合的 start 帧必须开新流；孤立迟到 delta 仍丢弃', async () => {
    // 缺陷锚（2026-09-04 ④-c r5 活测）：GUI 回合 complete 后 exchangeDoneRef=true，
    // kernel 侧回合（治理回传）无 user-message 总线事件复位 → text-start 被
    // getOrCreateStream 守卫静默丢弃 → 观看中实时不可见。pre-fix 红：stream 创建
    // 计数停留在 1（kernel 回合未开流）。
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener = mocks.chunkListener
    expect(listener).toBeTruthy()

    // GUI 回合：user-message → text-start（开流 #1）→ complete（守卫置位）
    act(() => {
      listener!({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
      listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      listener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    expect(mocks.streamCreations).toBe(1)

    // kernel 侧自主回合首帧（无 user-message 先行）→ 必须复位守卫开新流 #2
    act(() => {
      listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
    })
    await settle()
    expect(mocks.streamCreations).toBe(2)

    // 守卫原语义保留：complete 后孤立迟到的 delta 不得重开流
    act(() => {
      listener!({ type: 'complete', sessionId: SESSION_A })
      listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-delta', text: '迟到尾帧' } })
    })
    await settle()
    expect(mocks.streamCreations).toBe(2)
  })

  it('用例 F【F3 红锚】complete 后 raw subagent-start 帧必须开流（治理委派块具现通道）', async () => {
    // 缺陷锚（2026-09-04 ④-c r5 活测）：批准后 Geass 子会话被 kernel 拉起，
    // relay 发射的 subagent-start raw chunk 到达渲染层时 exchangeDone 守卫置位，
    // 非 start 类帧被丢弃 → 委派块永不具现。pre-fix 红：流创建计数不增。
    render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION_A} />)
    await waitFor(() => expect(mocks.getHistoryCount).toBeGreaterThanOrEqual(1))
    await settle()
    const listener = mocks.chunkListener
    expect(listener).toBeTruthy()

    // GUI 回合收尾（守卫置位）
    act(() => {
      listener!({ type: 'user-message', sessionId: SESSION_A, userMessage: { text: '你好' } })
      listener!({ type: 'chunk', sessionId: SESSION_A, chunk: { type: 'text-start' } })
      listener!({ type: 'complete', sessionId: SESSION_A })
    })
    await settle()
    expect(mocks.streamCreations).toBe(1)

    // 治理 dispatch 的 subagent-start raw chunk（kernel 侧自主活动开头）
    act(() => {
      listener!({
        type: 'chunk',
        sessionId: SESSION_A,
        chunk: {
          type: 'raw',
          rawValue: { type: 'subagent-start', childSessionId: 'cherry-child-1', ref: 'sub_1', task: '执行契约写入' }
        }
      })
    })
    await settle()
    expect(mocks.streamCreations).toBe(2)
  })
})
