/**
 * f13 T7.5 / D5 裁决落地——会话历史分页三重死锁修复·红锚测试（先红后绿）。
 *
 * 变更档：.trae/documents/20260924_模块8_会话历史分页三死锁修复.md
 * 归因链：evidence/B5/d_b5_1_fix/attribution.json#deadlock（2026-09-23 活测三事实：
 * 滚轮无效 / scrollTo 值变零 scroll 事件 / autoLoad 929>265 退出）。
 *
 * 红侧形态（任务指定）：>5 条历史时向上滚动加载不触发——断言 displayMessages
 * 增长失败 = 红暴露。
 *
 * 测试层位与分层口径：
 * - 物理滚轮层（Electron/Chromium 对 column-reverse 反向滚动容器的滚轮失效）
 *   以 Electron 活测归因证据为准（attribution.json 死锁①，人类亲历）；
 * - 本测试在 playwright chromium（vitest browser，CDP isTrusted 真输入）下钉
 *   「真滚轮输入 → 滚动 → 加载」行为链的可复现形态，以及「拖拽滚动条等价路径」
 *   （scrollTop 置顶 + scroll 事件）与「加载到尽头」「prepend 保位」的行为契约。
 *
 * mock 边界（与 snapshotLoop.test.tsx 同法）：child session「核数据源」替身
 * （loadAgentSessionMessagesThunk 经 window.electron.ipcReader.invoke 注入），
 * 真 newMessage reducer + 真 useTopicMessages selector + 真布局链
 * （shared 容器 / InfiniteScroll / useAutoLoadMore / useScrollPosition 全真）。
 */
/// <reference types="@vitest/browser/context" />
import { act, render, waitFor } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { configureStore } from '@reduxjs/toolkit'
import newMessagesReducer, { newMessagesActions } from '@renderer/store/newMessage'
import type { Message } from '@renderer/types/newMessage'

const SESSION = 'session-hist'
/** 标定：12 条 > AGENT_PAGE_SIZE(5) 两页余量，覆盖「加载一页后仍有更多」与「尽头」两态 */
const TOTAL_MESSAGES = 12

const mocks = vi.hoisted(() => {
  return {
    storeRef: {
      current: null as unknown as {
        dispatch: (a: unknown) => unknown
        getState: () => unknown
        subscribe: (listener: () => void) => () => void
      }
    }
  }
})

// ---- 组件重依赖 mock（Browser Mode：mock 导出面必须覆盖组件值导入面）----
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
// useTimer 真等价：loadMoreMessages 的 300ms 补页节流语义保留。
// F21 R14C 修正（2026-10-11）：setTimeoutTimer 必须**跨渲染稳定**（生产 useTimer 为
// useCallback 稳定引用）——原 mock 每次渲染新建函数 ⇒ useScrollPosition 恢复 effect
// （deps 含 setTimeoutTimer）每渲染重跑并 scrollTo(0)，抹掉一切程序性滚动（保真缺陷）。
// 下为按 key 清理的稳定单例（与真实 hook 的 key 语义一致）。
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
// MessageGroup 高度桩：每条消息一组、固定 200px——为滚动容器提供确定性内容高度
// （活测标定：单消息均高 ~185px(929/5)，200px 同量级），并提供组计数锚点
vi.mock('@renderer/pages/home/Messages/MessageGroup', () => ({
  default: ({ messages }: { messages: Message[] }) => (
    <div data-testid="msg-group" data-msg-id={messages[0]?.id} style={{ height: 200, flexShrink: 0 }} />
  )
}))
// NarrowLayout 透传但保真 style（组件传入 column-reverse 布局样式，滚动布局链的一部分）
vi.mock('@renderer/pages/home/Messages/NarrowLayout', () => ({
  default: ({ children, style }: PropsWithChildren<{ style?: React.CSSProperties }>) => (
    <div style={style}>{children}</div>
  )
}))
vi.mock('@renderer/pages/home/Markdown/Markdown', () => ({ default: () => null }))
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SEND_MESSAGE: 'SEND_MESSAGE' },
  EventEmitter: { on: () => () => {}, emit: vi.fn(), off: () => {} }
}))
// getGroupedMessages：每条消息独立成组、保序（displayMessages 新→旧 → DOM 序新→旧，
// ScrollContainer column-reverse 视觉旧上新下——与生产同构）
vi.mock('@renderer/services/MessagesService', () => ({
  getGroupedMessages: (messages: Message[]) => Object.fromEntries(messages.map((m) => [m.id, [m]]))
}))
vi.mock('@renderer/store/messageBlock', () => {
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
vi.mock('@ide-panel/governance', () => ({
  GOV_BLOCK_CLASS: 'gov-block',
  GOV_VISUAL: { accent: '#d97706', border: '#d97706', bg: 'rgba(217,119,6,0.06)' }
}))
// 2026-12-11（叶 G）：antd / lucide 导出面须覆盖组件值导入面（AGENTS §4.8）：
// CompactionStatusBanner 用 Button + CircleX/LoaderCircle/RotateCw；CompactionBoundaryBlock 用
// Archive/ChevronUp/GitFork（ChevronDown 已在）。缺任一即 ESM 链接期炸整文件。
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
// useMessageOperations：仅替 useTopicMessages，且保持 store 驱动（真 selector
// memo 化，引用稳定——messagesReceived 写表后新引用触发重渲染，分页 effect 生效）
// F21 R14（2026-10-11）：组件另导入 selectNewTopicLoading（Lane E WorkingIndicator 驱动）
// ——Browser Mode mock 导出面须与组件导入面一致（AGENTS §4.8），补足缺名。
vi.mock('@renderer/hooks/useMessageOperations', async () => {
  const React = await import('react')
  const { selectMessagesForTopic } = await import('@renderer/store/newMessage')
  const EMPTY: Message[] = []
  return {
    selectNewTopicLoading: () => false,
    // 2026-12-11（叶 G）：组件链还导入 useEurekaSessionId（compaction）与
    // useEurekaCapabilityActions（CompactionBoundaryBlock fork 接线）——导出面须覆盖。
    useEurekaSessionId: () => '',
    useEurekaCapabilityActions: () => ({ revert: vi.fn(), compact: vi.fn(), fork: vi.fn() }),
    useTopicMessages: (topicId: string) =>
      React.useSyncExternalStore(
        mocks.storeRef.current.subscribe,
        () =>
          selectMessagesForTopic(
            // hoisted 替身 getState 类型面为 unknown（mock 装配期真实 store 注入），
            // 此处收窄到 selector 入参类型（G.4 OB-22 清零，零运行时影响）
            mocks.storeRef.current.getState() as Parameters<typeof selectMessagesForTopic>[0],
            topicId
          ) ?? EMPTY
      )
  }
})
// 核数据源替身：loadAgentSessionMessagesThunk 经 ipc 注入 TOTAL_MESSAGES 条历史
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
    setupChannelStream: () => ({ pushChunk: () => {}, complete: () => {} }),
    addChannelUserMessage: () => {}
  }
})
// mock store：真 newMessage reducer（messages 分支形状对齐真 store）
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

// ---------- 脚手架 ----------
const VIEWPORT_H = 300

const makeMessage = (i: number): Message =>
  ({
    id: `m${String(i).padStart(2, '0')}`,
    role: 'user',
    assistantId: 'agent-a',
    askId: `m${String(i).padStart(2, '0')}`,
    type: 'text',
    content: `history message ${i}`,
    createdAt: new Date(Date.UTC(2026, 8, 24, 0, i, 0)).toISOString(),
    status: 'success',
    blocks: []
  }) as unknown as Message

const HISTORY: Message[] = Array.from({ length: TOTAL_MESSAGES }, (_, i) => makeMessage(i))

const createTestStore = () => configureStore({ reducer: { messages: newMessagesReducer } })

const setupTestEnv = () => {
  mocks.storeRef.current = createTestStore()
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
        onChunk: () => () => {},
        isSessionDirty: async () => ({ dirty: true }),
        clearSessionDirty: async () => ({ success: true }),
        abort: async () => ({ success: true })
      }
    },
    configurable: true,
    writable: true
  })
}

const renderView = () => {
  const utils = render(<AgentSessionMessages agentId="agent-a" sessionId={SESSION} />)
  // 视口约束先行（活测 265px 同量级）：必须在首屏消息到场前设置——组件「首屏锚底」
  // effect 在 displayMessages 首次注入时执行，此时高度已受约束才有真实滚动区
  scrollEl().style.height = `${VIEWPORT_H}px`
  return utils
}

const groupEls = () => Array.from(document.querySelectorAll<HTMLElement>('[data-testid="msg-group"]'))

const scrollEl = () => document.getElementById('messages') as HTMLElement

/** 等待首屏分页稳定：核注入 → displayMessages=5 组 + 首屏锚底完成
 *  （锚底延时 120ms = useScrollPosition 位置恢复重试窗 50ms × 2.4 + 余量） */
const awaitInitialPage = async () => {
  await waitFor(
    () => {
      expect(groupEls().length).toBeGreaterThan(0)
    },
    { timeout: 4000 }
  )
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 250))
  })
}

describe('AgentSessionMessages 历史分页加载（D5 三重死锁红锚）', () => {
  beforeEach(() => {
    setupTestEnv()
  })

  // UI 流「闪上下滚」修复（2026-12-09）红先证回归集：
  // 症状 = 旧会话（长历史）进入/发送时视口被两套滚动控制器反复改写（先顶部/旧位置再跳底）。
  // 判据 = 采样挂载后 scrollTop 轨迹（act 之外，让异步消息落盘自然提交），断言
  // 「内容可见后到落底的延迟足够短」「不在旧位置停驻」「发送(messages 变化)不塌缩/不上跳」。
  const sampleTrajectory = async (durationMs: number) => {
    const t0 = performance.now()
    const samples: Array<{ t: number; top: number; sh: number; ch: number }> = []
    // 注意：采样必须在 act 之外——act 会把 React 更新批处理到回调结束才提交，
    // 采样窗内 DOM 不反映异步消息落盘（实测 sh 恒 300）。此处让更新自然提交。
    await new Promise<void>((resolve) => {
      const tick = () => {
        const el = document.getElementById('messages') as HTMLElement | null
        if (el) {
          samples.push({
            t: Math.round(performance.now() - t0),
            top: Math.round(el.scrollTop),
            sh: Math.round(el.scrollHeight),
            ch: Math.round(el.clientHeight)
          })
        }
        if (performance.now() - t0 >= durationMs) resolve()
        else requestAnimationFrame(tick)
      }
      requestAnimationFrame(tick)
    })
    return samples
  }

  /** 内容可见(可滚动)后首次「远离底部(>30px)」→ 首次「到达底部(≤5px)」的延迟(ms)。
   *  修复后应约 1 帧(~16ms)；修复前（双控制器竞争）为空历史顶置 ~80ms。 */
  const tallFarToBottomDelay = (samples: Array<{ t: number; top: number; sh: number; ch: number }>) => {
    const tall = (s: (typeof samples)[number]) => s.sh - s.ch > 10
    const far = (s: (typeof samples)[number]) => tall(s) && s.sh - s.ch - s.top > 30
    const atBottom = (s: (typeof samples)[number]) => tall(s) && s.sh - s.ch - s.top <= 5
    const firstFar = samples.find(far)
    if (!firstFar) return 0
    const firstBottom = samples.find((s) => s.t >= firstFar.t && atBottom(s))
    return firstBottom ? firstBottom.t - firstFar.t : Number.POSITIVE_INFINITY
  }

  it('修复回归①：旧会话重启进入（keyv 空）不「先到顶部再跳底」', { timeout: 20000 }, async () => {
    // keyv 空 = 重启后 MemoryStorage 为空（见变更档 §1.3）：旧实现会 scrollTo(0)+50ms 重试，
    // 与吸底 settle(80ms) 冲突 ⇒ 内容先显顶部一段时间再跳底。
    renderView()
    const samples = await sampleTrajectory(500)
    const el = scrollEl()
    // 非空性前置（防空过）：采样窗内内容必须确实加载变高、容器确实可滚动；
    // 否则下面的「最终在底」会在 0 >= -5 下空过、tallFarToBottomDelay 无 far 样本返 0 也会空过。
    expect(el.scrollHeight - el.clientHeight).toBeGreaterThan(10)
    // 最终稳定在底部（remount ⇒ 落底语义不变）
    expect(el.scrollTop).toBeGreaterThanOrEqual(el.scrollHeight - el.clientHeight - 5)
    // 内容可见后不应在顶部/远离底部长时间停驻（修复前 ~70-80ms，修复后 ~1 帧）
    expect(tallFarToBottomDelay(samples)).toBeLessThanOrEqual(40)
  })

  it('修复回归②：旧会话重进（keyv 保存非底位置 600）不恢复旧位置、直接落底', { timeout: 20000 }, async () => {
    Object.defineProperty(window, 'keyv', {
      value: { get: (k: string) => (k.includes('agent-session') ? 600 : undefined), set: vi.fn() },
      configurable: true,
      writable: true
    })
    renderView()
    const samples = await sampleTrajectory(500)
    const el = scrollEl()
    // 非空性前置（防空过）：同用例①——保证内容确已加载变高、容器可滚动后，再断言落位。
    expect(el.scrollHeight - el.clientHeight).toBeGreaterThan(10)
    expect(el.scrollTop).toBeGreaterThanOrEqual(el.scrollHeight - el.clientHeight - 5)
    // 旧实现会恢复并停在 600（非底中间态）；修复后 restore:false ⇒ 无此停驻。
    const midStops = samples.filter((s) => s.sh - s.ch > 10 && s.sh - s.ch - s.top > 30 && s.top > 100)
    expect(midStops.length).toBe(0)
    expect(tallFarToBottomDelay(samples)).toBeLessThanOrEqual(40)
  })

  it('修复回归③：旧会话已加载多页后发送新任务（messages 变化）不塌缩、不上下跳', { timeout: 20000 }, async () => {
    const { buildAgentSessionTopicId } = await import('@renderer/utils/agentSession')
    renderView()
    await awaitInitialPage()
    const el = scrollEl()
    // 顶端加载一页（>5 组 = 多页已加载，模拟用户回看历史）
    el.scrollTop = el.scrollTop - (el.scrollHeight - el.clientHeight)
    el.dispatchEvent(new Event('scroll'))
    await act(async () => {
      await new Promise((r) => setTimeout(r, 700))
    })
    const before = { groups: groupEls().length, top: el.scrollTop, sh: el.scrollHeight }
    expect(before.groups).toBeGreaterThan(5)
    // 模拟「发送新任务」：messages 集合变化（追加一条新 user 消息，权威 REPLACE）
    const newMsg = { ...makeMessage(TOTAL_MESSAGES), id: 'm-new', askId: 'm-new' } as unknown as Message
    mocks.storeRef.current.dispatch(
      newMessagesActions.messagesReceived({
        topicId: buildAgentSessionTopicId(SESSION),
        messages: [...HISTORY, newMsg]
      })
    )
    const samples = await sampleTrajectory(400)
    const minSh = Math.min(...samples.map((s) => s.sh))
    const minTop = Math.min(...samples.map((s) => s.top))
    // 修复前：重置回首页 ⇒ 内容塌缩 sh 2030→1030（-1000）、视口上跳 top 1000→0（再补页下跳）。
    // 修复后：内容高度基本不变（窗口整体前移，最旧一组滚出可视上方 → 浏览器原生
    // scroll-anchoring 至多回退约 1 组高度 = 200px，属正常内容锚定，非缺陷）。
    expect(minSh).toBeGreaterThanOrEqual(before.sh - 100)
    expect(minTop).toBeGreaterThanOrEqual(before.top - 300)
  })

  it('红锚：真滚轮向上滚动应加载更早历史（displayMessages 增长）', { timeout: 20000 }, async () => {
    const { cdp } = await import('@vitest/browser/context')
    renderView()
    await awaitInitialPage()
    const before = groupEls().length
    const el = scrollEl()

    // 探针：滚动坐标系与滚轮行为（红侧诊断留痕，落盘证据引用）
    const probe = {
      initialScrollTop: el.scrollTop,
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
      afterWheelScrollTop: null as number | null
    }
    console.info('[T75-red-probe]', JSON.stringify(probe))

    // 真用户滚轮输入（CDP Input.dispatchMouseEvent，与活测探针
    // f13_b5_d_b5_1_probe_cdpwheel 同一物理路径——忠实复现生产死锁①输入形态）
    // 标定：3 × deltaY(400)=1200px —— 视口 300px、一页内容 5×200=1000px，
    // 三格滚轮跨越一整页余量，确保若滚动可达则必然越过加载阈值
    const rect = el.getBoundingClientRect()
    const cx = Math.round(rect.left + rect.width / 2)
    const cy = Math.round(rect.top + rect.height / 2)
    for (let i = 0; i < 3; i++) {
      // CDPSession 类型面无 send（@vitest/browser 版本类型缺口；运行时 CDP 通道
      // 实测可用——本用例 browser 模式真实驱动滚轮），此处收窄适配（G.4 OB-22 清零）
      await (cdp() as unknown as { send: (method: string, params?: unknown) => Promise<unknown> }).send(
        'Input.dispatchMouseEvent',
        {
        type: 'mouseWheel',
        x: cx,
        y: cy,
        deltaX: 0,
        deltaY: -400
      })
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 60))
      })
    }
    probe.afterWheelScrollTop = el.scrollTop
    console.info('[T75-red-probe] afterWheel', JSON.stringify(probe))

    // 红锚断言：向上滚动后更早历史应进入 displayMessages（组数 > 5）
    // 窗口标定：loadMore 节流 300ms（实现者设计）×3 安全系数 + 渲染余量 ≈ 2000ms
    await waitFor(
      () => {
        expect(groupEls().length).toBeGreaterThan(TOTAL_MESSAGES > 5 ? 5 : before)
      },
      { timeout: 2000 }
    )
  })

  it('拖拽滚动条等价路径：scrollTop 置顶 + scroll 事件应触发加载（行为保全契约）', { timeout: 20000 }, async () => {
    renderView()
    await awaitInitialPage()
    const el = scrollEl()

    // 置顶（从底到顶推尽：负值域 0 → -(sh-ch)；坐标系探针留痕）
    el.scrollTop = el.scrollTop - (el.scrollHeight - el.clientHeight)
    el.dispatchEvent(new Event('scroll'))
    console.info(
      '[T75-red-probe] drag-to-top',
      JSON.stringify({ scrollTop: el.scrollTop, scrollHeight: el.scrollHeight, clientHeight: el.clientHeight })
    )

    await waitFor(
      () => {
        expect(groupEls().length).toBeGreaterThan(5)
      },
      { timeout: 2000 }
    )
  })

  it('首屏锚底：初始视口位于最新消息端（正值域底部）', { timeout: 20000 }, async () => {
    renderView()
    await awaitInitialPage()
    const el = scrollEl()
    // 正向容器 + 内层 column-reverse：初始视口必须在底部（最新消息端）——
    // 等价原 column-reverse「scroll origin 在底」语义；容差 5px（子像素）
    expect(el.scrollTop).toBeGreaterThanOrEqual(el.scrollHeight - el.clientHeight - 5)
  })

  it('prepend 保位：加载更早历史后视口内容不跳变', { timeout: 20000 }, async () => {
    renderView()
    await awaitInitialPage()
    const el = scrollEl()

    // 置顶触发加载（先建立「用户正在顶部回看」的视口状态，再测量基准）
    el.scrollTop = el.scrollTop - (el.scrollHeight - el.clientHeight)
    el.dispatchEvent(new Event('scroll'))

    // 视觉顶组 = DOM 序最后一组（displayMessages 新→旧 + 内层 column-reverse）
    // 基准在置顶后、加载回调（300ms）前测量——scrollTop 赋值同步生效
    const topGroupBefore = groupEls()[groupEls().length - 1]
    const topIdBefore = topGroupBefore.dataset.msgId
    const topRectBefore = topGroupBefore.getBoundingClientRect().top

    await waitFor(
      () => {
        expect(groupEls().length).toBeGreaterThan(5)
      },
      { timeout: 2000 }
    )

    // 保位断言：原视觉顶组仍钉在原视觉位置（±5px 容差，子像素/边框）
    const topGroupAfter = groupEls().find((g) => g.dataset.msgId === topIdBefore)
    expect(topGroupAfter).toBeDefined()
    expect(Math.abs(topGroupAfter!.getBoundingClientRect().top - topRectBefore)).toBeLessThan(5)
  })

  it('尽头判据：反复向上加载直至核侧历史尽头（hasMore=false 后不再增长）', { timeout: 30000 }, async () => {
    renderView()
    await awaitInitialPage()
    const el = scrollEl()

    // 反复置顶触发加载，直至全量到场（12 条 → 12 组）
    for (let round = 0; round < 5; round++) {
      el.scrollTop = el.scrollTop - (el.scrollHeight - el.clientHeight)
      el.dispatchEvent(new Event('scroll'))
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 500))
      })
    }
    // 全量到场：分页组数 = TOTAL_MESSAGES（每消息一组）
    expect(groupEls().length).toBe(TOTAL_MESSAGES)

    // 尽头后再触发不增长、不回退
    const atEnd = groupEls().length
    el.dispatchEvent(new Event('scroll'))
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 500))
    })
    expect(groupEls().length).toBe(atEnd)
  })
})
