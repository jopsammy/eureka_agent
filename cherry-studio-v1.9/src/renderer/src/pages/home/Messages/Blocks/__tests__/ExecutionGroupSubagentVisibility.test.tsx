/**
 * 折叠组吞委派块 —— 先红后绿用例（模块8 折叠组隐患修复）。
 *
 * 变更文档：.trae/documents/20260914_模块8_折叠组吞委派块修复.md
 * 来源断面：20260914_模块0_治理子会话不显现排查.md §6.9（人类裁定「先修折叠组隐患」）、
 *           20260914_模块8_子会话呈现断点.md §3.3-未闭合项②（B 登记的潜在隐患）。
 *
 * 判据：块顺序 [tool, subagent, main_text]（均已终态、末尾有非空汇总文本）时，
 *       SUBAGENT（委派框）必须「顶层可见」——不得被收进默认收起的 ToolBlockGroup。
 *
 * 测试层位：渲染层分组逻辑（MessageBlockRenderer 内的 groupCompletedExecutionBlocks）
 *  + 真实 MessageBlockRenderer / DelegationGroup / SubagentBlock / antd Collapse 的 DOM 呈现。
 *  非被测叶子组件以 @renderer alias 形式 mock（Browser Mode 约定，见 AGENTS.md §4.8）。
 */
import { configureStore } from '@reduxjs/toolkit'
import { fireEvent, render, screen, within } from '@testing-library/react'
import type { PropsWithChildren } from 'react'
import { Provider } from 'react-redux'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import messageBlocksReducer, { upsertManyBlocks } from '@renderer/store/messageBlock'
import {
  AssistantMessageStatus,
  MessageBlockStatus,
  MessageBlockType,
  type MainTextMessageBlock,
  type Message,
  type MessageBlock,
  type SubagentMessageBlock,
  type ToolMessageBlock
} from '@renderer/types/newMessage'

// ---- 依赖桩（Browser Mode：vi.mock 一律用 @renderer alias 形式）----
// T3（f8 规则 3）：下钻断言需观测 NAVIGATE_SUBAGENT 的 emit 载荷 ⇒ 用 hoisted spy（仅测试机制，非断言语义变更）。
const eventMocks = vi.hoisted(() => ({ emit: vi.fn() }))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key }),
  initReactI18next: { type: '3rdParty', init: vi.fn() },
  Trans: ({ children }: PropsWithChildren) => children
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: eventMocks.emit, off: vi.fn() }
}))

// store：index.tsx 走真实 react-redux useSelector（Provider 供 messageBlocks 真 reducer）；
// ToolBlockGroup 的 useAppSelector 只读 toolPermissions.requests —— 由本桩提供。
vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: (state: { toolPermissions: { requests: Record<string, never> } }) => unknown) =>
    selector({ toolPermissions: { requests: {} } }),
  useAppDispatch: () => vi.fn(),
  useAppStore: () => ({}),
  default: {},
  persistor: {},
  handleSaveData: () => {}
}))

// 非被测叶子组件（保持被测链：index.tsx 分组 + ToolBlockGroup + SubagentBlock + ToolBlock）
vi.mock('@renderer/pages/home/Messages/Tools/MessageTools', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Tools/ToolHeader', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Tools/ToolApprovalActions', () => ({
  default: () => null,
  ToolApprovalActionsComponent: () => null
}))
vi.mock('@renderer/pages/home/Messages/Tools/hooks/useToolApproval', () => ({
  useToolApproval: () => ({
    isWaiting: false,
    isExecuting: false,
    isSubmitting: false,
    confirm: vi.fn(),
    cancel: vi.fn()
  })
}))
vi.mock('@renderer/pages/home/Messages/Tools/MessageAgentTools/GenericTools', () => ({
  getEffectiveStatus: () => 'done',
  ToolStatusIndicator: () => null
}))
vi.mock('@renderer/utils/userConfirmation', () => ({ isToolPending: () => false }))
vi.mock('@renderer/pages/home/Messages/Blocks/MainTextBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ThinkingBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/CitationBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/CompactBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ErrorBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/FileBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/ImageBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/PlaceholderBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/TranslationBlock', () => ({ default: () => null }))
vi.mock('@renderer/pages/home/Messages/Blocks/VideoBlock', () => ({ default: () => null }))

import MessageBlockRenderer, { groupCompletedExecutionBlocks } from '../index'

// ---------- 受控输入：块顺序 [tool, subagent, main_text] ----------
const makeCompletedToolBlock = (id = 'blk-tool'): ToolMessageBlock =>
  ({
    id,
    messageId: 'msg-1',
    type: MessageBlockType.TOOL,
    createdAt: '2026-09-14T00:00:00.000Z',
    status: MessageBlockStatus.SUCCESS,
    toolId: 'tool-write',
    toolName: 'write',
    metadata: { rawMcpToolResponse: { id: 'call-1', status: 'done', tool: { id: 'tool-write', name: 'write' } } }
  }) as unknown as ToolMessageBlock

const makeDoneSubagentBlock = (id = 'blk-subagent'): SubagentMessageBlock => ({
  id,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-14T00:00:01.000Z',
  status: MessageBlockStatus.DONE,
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  task: '写入治理锚点 S2:步1',
  childSessionId: 'child-1'
})

const makeFinalMainTextBlock = (id = 'blk-main'): MainTextMessageBlock => ({
  id,
  messageId: 'msg-1',
  type: MessageBlockType.MAIN_TEXT,
  createdAt: '2026-09-14T00:00:02.000Z',
  status: MessageBlockStatus.SUCCESS,
  content: '最终汇总文本'
})

const makeAssistantMessage = (blocks: string[] = ['blk-tool', 'blk-subagent', 'blk-main']): Message =>
  ({
    id: 'msg-1',
    role: 'assistant',
    assistantId: 'agent-1',
    topicId: 'topic-1',
    createdAt: '2026-09-14T00:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks
  }) as unknown as Message

const SUBAGENT_ID = 'blk-subagent'
const DELEGATED_SELECTOR = '[data-gov-block="delegated-block"]'
// T3（f8 规则 3）：委派组标记
const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'

// T3 受控输入工厂（不改既有工厂，避免动到批 1 断言）：显式指定 id/状态/归属键。
const makeSubagentBlock = (
  id: string,
  status: MessageBlockStatus,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock => ({
  id,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-14T00:00:01.000Z',
  status,
  subagent: { name: `subagent-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  ...overrides
})

// 受控渲染辅助：真 store + 真 reducer + 真 MessageBlockRenderer。
const renderMessage = (input: MessageBlock[]) => {
  const message = makeAssistantMessage(input.map((b) => b.id))
  const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
  store.dispatch(upsertManyBlocks(input))
  return render(
    <Provider store={store}>
      <MessageBlockRenderer blocks={message.blocks} message={message} />
    </Provider>
  )
}

// ============ 断言 1：纯分组 —— SUBAGENT 不得被折叠组吸收 ============
describe('groupCompletedExecutionBlocks 纯分组（[tool, subagent, main_text]）', () => {
  it('SUBAGENT 必须是顶层元素，不在任何折叠数组内', () => {
    const grouped = groupCompletedExecutionBlocks(
      [makeCompletedToolBlock(), makeDoneSubagentBlock(), makeFinalMainTextBlock()],
      true
    )

    const subagentInsideFold = grouped.some(
      (element) => Array.isArray(element) && element.some((block) => block.id === SUBAGENT_ID)
    )
    const subagentTopLevel = grouped.some((element) => !Array.isArray(element) && element.id === SUBAGENT_ID)

    // 状态快照（红归因锚）：折叠数组以 [a,b] 记，顶层元素以 id 记
    const shape = grouped
      .map((element) => (Array.isArray(element) ? `[${element.map((block) => block.id).join(',')}]` : element.id))
      .join(' | ')

    expect(subagentInsideFold, `grouped = ${shape}`).toBe(false)
    expect(subagentTopLevel, `grouped = ${shape}`).toBe(true)
  })
})

// ============ 机制锚用例已退休（f8 收口，2026-09-14，人类裁定 1）============
// 原「机制锚：ToolBlockGroup 默认收起语义」用例依赖 ToolBlockGroup 内一条**生产不可达**的
// SUBAGENT 渲染分支（groupCompletedExecutionBlocks 按块类型排除委派，委派恒走顶层路径）。
// 该死分支被删除，其唯一锚点用例随之退休——属死码清除的**必然连带**（Guardrail ⑥），非放宽断言；
// 该因果链的覆盖已由下方 I1 用例（7 种排列：SUBAGENT 不在任何折叠数组内 + 顶层可达）与
// T5 的 DelegationNxMAdversarial 用例承接。依据见
// .trae/documents/20260914_模块8_死码清除与中止副标.md §2.2。

// ============ 断言 2：DOM —— 委派框首屏顶层可见 ============
describe('MessageBlockRenderer DOM（[tool, subagent, main_text]）', () => {
  it('未展开任何折叠组时，委派框即已顶层渲染', () => {
    const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
    store.dispatch(upsertManyBlocks([makeCompletedToolBlock(), makeDoneSubagentBlock(), makeFinalMainTextBlock()]))

    const { container } = render(
      <Provider store={store}>
        <MessageBlockRenderer blocks={makeAssistantMessage().blocks} message={makeAssistantMessage()} />
      </Provider>
    )

    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(1)
  })
})

// ============ I1 顺序无关不变量（表驱动排列组合）============
// 依据：f8-delegation-presentation spec §四 I1 / §五规则 1；tasks §一 T1 闭合判据②。
// 断言：对块序列的任意排列，SUBAGENT 恒「不在任何折叠数组内」且作为顶层元素在场
//      （顶层元素 = 走 index.tsx 顶层 switch(block.type) → SubagentBlock 路径；
//       本 Task 的「可感知」定义，不要求计数）。
// 覆盖排列：尾随 / 中间 / 交叉 / 前置 / 纯委派 / 单元素 / 多委派。
interface PermutationCase {
  name: string
  blocks: () => MessageBlock[]
}

const groupedShape = (grouped: (MessageBlock[] | MessageBlock)[]): string =>
  grouped
    .map((element) => (Array.isArray(element) ? `[${element.map((b) => b.id).join(',')}]` : element.id))
    .join(' | ')

describe('I1 顺序无关不变量：SUBAGENT 不在任何折叠数组内且顶层可达', () => {
  const cases: PermutationCase[] = [
    // 单元素
    { name: '[subagent]', blocks: () => [makeDoneSubagentBlock()] },
    // 纯委派 + 文本
    { name: '[subagent, main_text]', blocks: () => [makeDoneSubagentBlock(), makeFinalMainTextBlock('blk-main-a')] },
    // 前置
    {
      name: '[subagent, tool, main_text]',
      blocks: () => [makeDoneSubagentBlock(), makeCompletedToolBlock('blk-tool-a'), makeFinalMainTextBlock('blk-main-b')]
    },
    // 尾随（上一批已覆盖的排列，回归钉住）
    {
      name: '[tool, subagent, main_text]',
      blocks: () => [makeCompletedToolBlock('blk-tool-b'), makeDoneSubagentBlock(), makeFinalMainTextBlock('blk-main-c')]
    },
    // 尾随（多个执行细节在前）
    {
      name: '[tool, tool, subagent, main_text]',
      blocks: () => [
        makeCompletedToolBlock('blk-tool-c1'),
        makeCompletedToolBlock('blk-tool-c2'),
        makeDoneSubagentBlock(),
        makeFinalMainTextBlock('blk-main-d')
      ]
    },
    // 中间 / 交叉（顺序启发式的盲区 —— 本题核心红锚）
    {
      name: '[tool, subagent, tool, main_text]',
      blocks: () => [
        makeCompletedToolBlock('blk-tool-d1'),
        makeDoneSubagentBlock(),
        makeCompletedToolBlock('blk-tool-d2'),
        makeFinalMainTextBlock('blk-main-e')
      ]
    },
    // 交叉 + 多委派
    {
      name: '[tool, subagent, tool, subagent, main_text]',
      blocks: () => [
        makeCompletedToolBlock('blk-tool-e1'),
        makeDoneSubagentBlock('blk-subagent-e1'),
        makeCompletedToolBlock('blk-tool-e2'),
        makeDoneSubagentBlock('blk-subagent-e2'),
        makeFinalMainTextBlock('blk-main-f')
      ]
    }
  ]

  it.each(cases)('纯分组 $name：SUBAGENT 为顶层元素、不在任何折叠数组内', ({ blocks }) => {
    const input = blocks()
    const grouped = groupCompletedExecutionBlocks(input, true)
    const shape = groupedShape(grouped)
    const subagentIds = input.filter((b) => b.type === MessageBlockType.SUBAGENT).map((b) => b.id)

    const insideFold = grouped.some(
      (element) => Array.isArray(element) && element.some((b) => b.type === MessageBlockType.SUBAGENT)
    )
    const topLevelIds = grouped.filter((element) => !Array.isArray(element)).map((element) => (element as MessageBlock).id)

    expect(insideFold, `grouped = ${shape}`).toBe(false)
    for (const id of subagentIds) {
      expect(topLevelIds, `grouped = ${shape}`).toContain(id)
    }
  })

  it.each(cases)('DOM $name：未展开任何折叠组时委派即已顶层可感知', ({ blocks }) => {
    const input = blocks()
    const message = makeAssistantMessage(input.map((b) => b.id))
    const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
    store.dispatch(upsertManyBlocks(input))

    const { container } = render(
      <Provider store={store}>
        <MessageBlockRenderer blocks={message.blocks} message={message} />
      </Provider>
    )

    const M = input.filter((b) => b.type === MessageBlockType.SUBAGENT).length

    if (M === 1) {
      // 单委派不建组（退化组无信息增量）：保持 T1 原义——1 个委派框顶层可见
      expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(1)
      return
    }

    // M ≥ 2（f8 T3 规则 3；Guardrail ⑥ 必然连带，见变更文档 §4.4）：同级 M 个委派收成一个
    // 委派「组」，主线仅占 1 行摘要 ⇒ 不再是 M 个独立委派框。断言语义**升级**（非放宽）为：
    //   ① 委派组摘要行在场；
    //   ② 组计数与真实 M 对账（计数一致）；
    //   ③ 展开后可到达全部 M 个委派块本体（补钉 I1「可展开到达块本体」这一原断言未覆盖的要求）。
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, 'grouped DOM 应含委派组摘要行').not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe(String(M))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)

    fireEvent.click(screen.getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(M)
  })
})

// ============ T3 规则 3：委派组（计数 / 收起 / 摘要 / 下钻 / 递归）============
// 依据：f8-delegation-presentation spec §四 I2/I3/I5、§五规则 3；tasks §一 T3 判据①②③；
//       checklist §一 机械闸门 M2/M3/M5。
describe('T3 委派组 I5：运行中的委派不得默认收起', () => {
  it('同级 2 个均在运行 ⇒ 组默认展开，两个运行条目已在主线 DOM（无需手动展开）', () => {
    const input = [
      makeCompletedToolBlock('t-i5'),
      makeSubagentBlock('i5-a', MessageBlockStatus.WRITING),
      makeSubagentBlock('i5-b', MessageBlockStatus.WRITING),
      makeFinalMainTextBlock('m-i5')
    ]
    const { container } = renderMessage(input)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '同级 2 个委派应形成委派组').not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('2')
    expect(group?.getAttribute('data-delegation-running')).toBe('2')
    // I5：运行中 ⇒ 未收起（默认展开），运行条目「正在进行」可见
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(2)
  })

  it('负例对照：全部完成 ⇒ 组默认收起（收成一行摘要），条目不在主线 DOM', () => {
    const input = [
      makeCompletedToolBlock('t-i5b'),
      makeSubagentBlock('i5c-a', MessageBlockStatus.DONE),
      makeSubagentBlock('i5c-b', MessageBlockStatus.DONE),
      makeFinalMainTextBlock('m-i5b')
    ]
    const { container } = renderMessage(input)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    expect(group?.getAttribute('data-delegation-running')).toBe('0')
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)
  })
})

describe('T3 委派组 I3：同级 M 个委派不使主线线性膨胀', () => {
  // 主线委派相关「顶层行」= 组摘要行 + 未建组的单委派条目（组内条目属组内容，不在主线顶层计数）
  const mainLineDelegationRows = (container: HTMLElement): number =>
    container.querySelectorAll(`${GROUP_SELECTOR}, ${DELEGATED_SELECTOR}`).length

  it.each([[1], [2], [5]])('M=%i 全部完成：主线委派顶层行数恒为 1（与 M 不呈线性）', (M) => {
    const subs = Array.from({ length: M }, (_, i) => makeSubagentBlock(`i3-${M}-${i}`, MessageBlockStatus.DONE))
    const input = [makeCompletedToolBlock(`t-i3-${M}`), ...subs, makeFinalMainTextBlock(`m-i3-${M}`)]
    const { container } = renderMessage(input)

    expect(mainLineDelegationRows(container)).toBe(1)

    if (M >= 2) {
      const group = container.querySelector(GROUP_SELECTOR)
      expect(group).not.toBeNull()
      expect(group?.getAttribute('data-delegation-total')).toBe(String(M))
      expect(group?.getAttribute('data-delegation-running')).toBe('0')
    }
  })

  it('计数一致性：3 个委派（2 运行中 + 1 完成）⇒ N=3 / M运行中=2 与真实状态对账，且组默认展开', () => {
    const input = [
      makeSubagentBlock('cc-1', MessageBlockStatus.WRITING),
      makeSubagentBlock('cc-2', MessageBlockStatus.WRITING),
      makeSubagentBlock('cc-3', MessageBlockStatus.DONE),
      makeFinalMainTextBlock('cc-m')
    ]
    const { container } = renderMessage(input)
    const group = container.querySelector(GROUP_SELECTOR)

    expect(group).not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('3')
    expect(group?.getAttribute('data-delegation-running')).toBe('2')
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
  })
})

describe('T3 委派组摘要行：完成后展开可见每个委派的摘要行', () => {
  it('M=3 全部完成：收起为 1 行；展开后 3 个委派摘要行（谁 + 状态 + 一行结论）在场', () => {
    const input = [
      makeSubagentBlock('sr-1', MessageBlockStatus.DONE),
      makeSubagentBlock('sr-2', MessageBlockStatus.DONE),
      makeSubagentBlock('sr-3', MessageBlockStatus.DONE),
      makeFinalMainTextBlock('sr-m')
    ]
    const { container } = renderMessage(input)

    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)

    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))

    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
    // 摘要行三要素：谁（子代理名）+ 状态（done 文案）+ 一行结论（ref 锚点）
    for (const i of [1, 2, 3]) {
      expect(within(container).getByText(`subagent-sr-${i}`)).toBeTruthy()
    }
    expect(within(container).getAllByText('message.subagent.done')).toHaveLength(3)
  })
})

describe('T3 委派组 I2：2 层嵌套可下钻到叶子（复用既有只读详情入口）', () => {
  beforeEach(() => {
    eventMocks.emit.mockClear()
  })

  it('层级1 组条目 → NAVIGATE_SUBAGENT(child-1)；详情（同一渲染管道）内再现委派组 → NAVIGATE_SUBAGENT(child-2)', () => {
    // 层级 1：宿主消息含 2 个同级委派（D1 → child-1），全部完成 ⇒ 组收起
    const level1 = [
      makeSubagentBlock('L1-a', MessageBlockStatus.DONE, { childSessionId: 'child-1', ref: 'L1:步1' }),
      makeSubagentBlock('L1-b', MessageBlockStatus.DONE, { childSessionId: 'child-1b', ref: 'L1:步2' })
    ]
    const first = renderMessage(level1)
    expect(first.container.querySelector(GROUP_SELECTOR)).not.toBeNull()

    fireEvent.click(within(first.container).getByText('message.subagent.groupTitle'))
    fireEvent.click(within(first.container).getAllByText('message.subagent.viewInDelegation')[0].closest('button')!)

    // 下钻入口 = 既有 SubagentBlock「在委派区查看」→ NAVIGATE_SUBAGENT（AgentChat 消费 → 子会话只读详情）
    expect(eventMocks.emit).toHaveBeenLastCalledWith('NAVIGATE_SUBAGENT', { childSessionId: 'child-1', ref: 'L1:步1' })
    first.unmount()

    // 层级 2：child-1 的只读详情内再有同级委派 ⇒ 同构委派组（AgentSessionMessages 走同一 MessageBlockRenderer）
    const level2 = [
      makeSubagentBlock('L2-a', MessageBlockStatus.DONE, {
        childSessionId: 'child-2',
        parentSessionId: 'child-1',
        ref: 'L2:步1'
      }),
      makeSubagentBlock('L2-b', MessageBlockStatus.DONE, {
        childSessionId: 'child-2b',
        parentSessionId: 'child-1',
        ref: 'L2:步2'
      })
    ]
    const second = renderMessage(level2)
    expect(second.container.querySelector(GROUP_SELECTOR), '详情内应再现同构委派组').not.toBeNull()

    fireEvent.click(within(second.container).getByText('message.subagent.groupTitle'))
    fireEvent.click(within(second.container).getAllByText('message.subagent.viewInDelegation')[0].closest('button')!)

    expect(eventMocks.emit).toHaveBeenLastCalledWith('NAVIGATE_SUBAGENT', { childSessionId: 'child-2', ref: 'L2:步1' })
  })
})

// ============ T4 规则 4：三态显式 + 未归属占位（I4）============
// 依据：f8-delegation-presentation spec §四 I4 / §五规则 4；tasks §一 T4；checklist 机械闸门 M4、红线 R2。
// 核心红锚（GN-004 独立实测确认）：全 FAILED 或 DONE+FAILED 时组 running=0 ⇒ 收紧，
// 且摘要走通用文案 groupSummary（「N 个委派已完成」）⇒ 失败被说成「已完成」（违反 I4/R2）。
// 「取消」事实结论：渲染层 SubagentMessageBlock.status 无独立取消态，取消/人类中止与失败
// 均落 FAILED（见变更文档 §1.4）⇒ 合并计入失败标记，UI 不伪造区分。
describe('T4 规则 4（I4）：失败在收起态显式可见，不得并入「已完成」', () => {
  it('DONE+FAILED 同级组：running=0 收起，表头仍显式标出失败，摘要不得为「已完成」', () => {
    const input = [
      makeCompletedToolBlock('t-t4-fail'),
      makeSubagentBlock('t4-done', MessageBlockStatus.DONE, { parentSessionId: 'ses-main', ref: 'T4:步1' }),
      makeSubagentBlock('t4-failed', MessageBlockStatus.FAILED, {
        parentSessionId: 'ses-main',
        ref: 'T4:步2',
        decision: '执行失败'
      }),
      makeFinalMainTextBlock('m-t4-fail')
    ]
    const { container } = renderMessage(input)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, 'DONE+FAILED 同级委派应形成委派组').not.toBeNull()
    // 收敛态（running=0）⇒ 组收起：组内条目不在主线 DOM（「收一行摘要」语义不变）
    expect(group?.getAttribute('data-delegation-running')).toBe('0')
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)

    // ① 失败/成功计数落 data 属性（机器可核对，与真实数据对账）
    expect(group?.getAttribute('data-delegation-failed')).toBe('1')
    expect(group?.getAttribute('data-delegation-done')).toBe('1')
    // ② 收起态表头仍显式标出「有失败」（I4：失败不得静默）
    expect(within(container).getByText('message.subagent.groupFailed')).toBeTruthy()
    // ③ 摘要不得把失败说成「已完成」：走 mixed 文案，且不出现通用完成文案
    expect(within(container).queryByText('message.subagent.groupSummary')).toBeNull()
    expect(within(container).getByText('message.subagent.groupSummaryMixed')).toBeTruthy()
    // ④ 标记特异性：已归属组不得带未归属标签
    expect(container.querySelector('[data-delegation-unattributed="true"]')).toBeNull()
  })

  it('负例对照：全部 DONE ⇒ 无失败徽标，摘要仍为「已完成」（不误报失败）', () => {
    const input = [
      makeSubagentBlock('t4-ok-1', MessageBlockStatus.DONE, { parentSessionId: 'ses-ok', ref: 'T4K:步1' }),
      makeSubagentBlock('t4-ok-2', MessageBlockStatus.DONE, { parentSessionId: 'ses-ok', ref: 'T4K:步2' })
    ]
    const { container } = renderMessage(input)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    expect(group?.getAttribute('data-delegation-failed')).toBe('0')
    expect(within(container).queryByText('message.subagent.groupFailed')).toBeNull()
    expect(within(container).getByText('message.subagent.groupSummary')).toBeTruthy()
    expect(within(container).queryByText('message.subagent.groupSummaryMixed')).toBeNull()
  })
})

describe('T4 规则 4（I4）：未归属委派不得静默，须显式占位', () => {
  it('parentSessionId === null 的组：表头显式标出「未归属」，且组内条目仍可展开到达', () => {
    const input = [
      makeCompletedToolBlock('t-t4-own'),
      makeSubagentBlock('t4-u1', MessageBlockStatus.DONE, { parentSessionId: null, ref: 'T4U:步1' }),
      makeSubagentBlock('t4-u2', MessageBlockStatus.DONE, { parentSessionId: null, ref: 'T4U:步2' }),
      makeFinalMainTextBlock('m-t4-own')
    ]
    const { container } = renderMessage(input)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '未归属委派不得隐藏（须成组呈现）').not.toBeNull()
    // 显式占位：未归属标签 + 机器可核对标记
    expect(container.querySelector('[data-delegation-unattributed="true"]')).not.toBeNull()
    expect(within(container).getByText('message.subagent.unattributed')).toBeTruthy()
    // 「不隐藏」的强形式：可展开到达块本体
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(2)
  })

  it('负例对照：已归属（parentSessionId 非空）组不得带未归属标签', () => {
    const input = [
      makeSubagentBlock('t4-o1', MessageBlockStatus.DONE, { parentSessionId: 'ses-parent', ref: 'T4O:步1' }),
      makeSubagentBlock('t4-o2', MessageBlockStatus.DONE, { parentSessionId: 'ses-parent', ref: 'T4O:步2' })
    ]
    const { container } = renderMessage(input)
    expect(container.querySelector(GROUP_SELECTOR)).not.toBeNull()
    expect(container.querySelector('[data-delegation-unattributed="true"]')).toBeNull()
  })
})

describe('T4 规则 4（I4）：组内条目三态区分（T3 既有呈现，证据复钉）', () => {
  it('展开 DONE+FAILED 组：done 条目与 failed 条目各自呈现状态文案', () => {
    const input = [
      makeSubagentBlock('t4-mix-done', MessageBlockStatus.DONE, { parentSessionId: 'ses-mix', ref: 'T4M:步1' }),
      makeSubagentBlock('t4-mix-fail', MessageBlockStatus.FAILED, {
        parentSessionId: 'ses-mix',
        ref: 'T4M:步2',
        decision: '执行失败'
      })
    ]
    const { container } = renderMessage(input)

    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))

    expect(within(container).getAllByText('message.subagent.done')).toHaveLength(1)
    expect(within(container).getAllByText('message.subagent.failed')).toHaveLength(1)
  })
})

// ============ F21 R13-C（2026-10-11）：同一委派块 id 重复引用不得双渲染 ============
// 变更档：.trae/documents/20261011_模块8_R13C_委派双渲染.md §1.3 次因。
// 现场实证（会话 session_1791654234141_t185ukkd8，recon2）：同一消息 blocks 数组含
// blk_subagent_<child> 两次相邻 ⇒ 委派组误计 total=2 且组内渲染两条（单人委派被
// 呈现为两条独立条目）。判据：同一 block id 在同一消息内只呈现一次，计数对账真实
// 委派对（不同 id 不受影响）。
describe('F21 R13-C：同一 block id 重复引用（重放/脏数据残留）呈现唯一', () => {
  it('blocks 数组含同一委派块 id 两次 ⇒ 唯一呈现（不建组、无 total=2 假计数）', () => {
    const dup = makeDoneSubagentBlock('blk-subagent-dup')
    const message = makeAssistantMessage(['blk-subagent-dup', 'blk-subagent-dup'])
    const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
    store.dispatch(upsertManyBlocks([dup]))

    const { container } = render(
      <Provider store={store}>
        <MessageBlockRenderer blocks={message.blocks} message={message} />
      </Provider>
    )

    expect(container.querySelector(GROUP_SELECTOR), '单委派不得因重复引用建组').toBeNull()
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(1)
  })

  it('负例对照：两个不同委派块 id（同归属）不受去重影响 ⇒ 组 total=2', () => {
    const a = makeSubagentBlock('dup-a', MessageBlockStatus.DONE, { parentSessionId: 'ses-dup' })
    const b = makeSubagentBlock('dup-b', MessageBlockStatus.DONE, { parentSessionId: 'ses-dup' })
    const message = makeAssistantMessage(['dup-a', 'dup-b'])
    const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
    store.dispatch(upsertManyBlocks([a, b]))

    const { container } = render(
      <Provider store={store}>
        <MessageBlockRenderer blocks={message.blocks} message={message} />
      </Provider>
    )

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '不同 id 的真两个委派仍建组').not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('2')
  })
})
