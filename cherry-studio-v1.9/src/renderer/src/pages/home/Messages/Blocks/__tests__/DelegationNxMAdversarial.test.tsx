/**
 * f8-delegation-presentation / T5 —— N 层 × M 并行对抗用例（永久回归资产，受控渲染层）。
 *
 * 变更文档：.trae/documents/20260914_模块8_委派对抗用例资产.md
 * 来源断面：spec.md §四不变量 I1/I3/I4/I5、§五规则 1-4；tasks.md §一 T5；
 *           checklist.md §一机械闸门 M1/M3/M4/M5、§三红线 R1/R3/R4。
 * 上游资产（本文件复用其 mock 面与工厂，零改动）：
 *   - 20260914_模块8_折叠判据换源.md（T1：委派永不进执行折叠组；单层 7 排列 I1 用例）
 *   - 20260914_模块8_委派组呈现.md（T3：DelegationGroup 计数/收起/下钻）
 *   - 20260914_模块8_委派三态显式.md（T4：失败收起态可见 / groupSummaryMixed / 未归属标签）
 *
 * 增量（相对既有用例）：把上述不变量从「单层」扩展到「N 层 × M 并行」并叠加
 * 「块顺序排列」与「三态 / 未归属」变体。I2 的**真实端到端下钻**由姊妹文件
 * `pages/agents/__tests__/DelegationDrilldownE2E.test.tsx` 承载（本文件不做同构冒充）。
 *
 * 口径（人类裁定 2026-09-14）：I3「1 行」**只约束收敛态**；运行态维持展开
 * （可见行 = M+1 属预期，由 I5 优先），不得把运行态当 I3 违反。
 *
 * 常量标定：本文件每条受控输入均为单条 assistant 消息（块数 ≤ 12），不经分页
 * （AGENT_PAGE_SIZE=5 仅用于 AgentSessionMessages 的多消息分页，与本层无关）。
 */
import { configureStore } from '@reduxjs/toolkit'
import { act, fireEvent, render, waitFor, within } from '@testing-library/react'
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

// ---- 依赖桩（Browser Mode：vi.mock 一律用 @renderer alias 形式，见 AGENTS.md §4.8）----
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

// 非被测叶子组件（保持被测链：index.tsx 分组 + ToolBlockGroup + DelegationGroup + SubagentBlock）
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

import MessageBlockRenderer from '../index'

// ============ 受控输入工厂 ============
const MSG_ID = 'msg-nxm'

const makeCompletedToolBlock = (id: string): ToolMessageBlock =>
  ({
    id,
    messageId: MSG_ID,
    type: MessageBlockType.TOOL,
    createdAt: '2026-09-14T00:00:00.000Z',
    status: MessageBlockStatus.SUCCESS,
    toolId: 'tool-write',
    toolName: 'write',
    metadata: { rawMcpToolResponse: { id: `call-${id}`, status: 'done', tool: { id: 'tool-write', name: 'write' } } }
  }) as unknown as ToolMessageBlock

const makeFinalMainTextBlock = (id: string): MainTextMessageBlock => ({
  id,
  messageId: MSG_ID,
  type: MessageBlockType.MAIN_TEXT,
  createdAt: '2026-09-14T00:00:02.000Z',
  status: MessageBlockStatus.SUCCESS,
  content: '最终汇总文本'
})

/**
 * 委派块工厂：显式归属键（parentSessionId）——`null` 即「未归属」（I4 未归属占位判据）。
 * `childSessionId = child-${id}` 保证下钻入口 payload 可辨识。
 */
const makeDel = (
  id: string,
  status: MessageBlockStatus,
  parentSessionId: string | null,
  overrides: Partial<SubagentMessageBlock> = {}
): SubagentMessageBlock => ({
  id,
  messageId: MSG_ID,
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-14T00:00:01.000Z',
  status,
  subagent: { name: `subagent-${id}`, kind: 'governance' },
  ref: `ref-${id}`,
  task: `task-${id}`,
  childSessionId: `child-${id}`,
  parentSessionId,
  ...overrides
})

const makeAssistantMessage = (blockIds: string[]): Message =>
  ({
    id: MSG_ID,
    role: 'assistant',
    assistantId: 'agent-1',
    topicId: 'topic-1',
    createdAt: '2026-09-14T00:00:00.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: blockIds
  }) as unknown as Message

/** 受控渲染：真 store + 真 reducer + 真 MessageBlockRenderer（与 T1/T3/T4 同源基建）。 */
const renderBlocks = (blocks: MessageBlock[]) => {
  const message = makeAssistantMessage(blocks.map((b) => b.id))
  const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
  store.dispatch(upsertManyBlocks(blocks))
  return render(
    <Provider store={store}>
      <MessageBlockRenderer blocks={message.blocks} message={message} />
    </Provider>
  )
}

const GROUP_SELECTOR = '[data-gov-block="delegation-group"]'
const DELEGATED_SELECTOR = '[data-gov-block="delegated-block"]'

/** 主线委派「顶层行」= 组摘要行 + 未建组的单委派条目（组内容不计入顶层）。 */
const mainLineDelegationRows = (container: HTMLElement): number =>
  container.querySelectorAll(`${GROUP_SELECTOR}, ${DELEGATED_SELECTOR}`).length

/** 构造「一层」：M 个同归属委派，可选前置工具块与尾部汇总文本（复现真实消息形态）。 */
const makeLevel = (
  prefix: string,
  M: number,
  status: MessageBlockStatus,
  parentSessionId: string | null,
  opts: { withTool?: boolean; withTail?: boolean; statuses?: MessageBlockStatus[] } = {}
): MessageBlock[] => {
  const blocks: MessageBlock[] = []
  if (opts.withTool ?? true) blocks.push(makeCompletedToolBlock(`tool-${prefix}`))
  for (let i = 0; i < M; i++) {
    blocks.push(makeDel(`${prefix}-${i}`, opts.statuses?.[i] ?? status, parentSessionId))
  }
  if (opts.withTail ?? true) blocks.push(makeFinalMainTextBlock(`main-${prefix}`))
  return blocks
}

beforeEach(() => {
  eventMocks.emit.mockClear()
})

// ============ I3 不淹没：N 层 × M 并行，收敛态主线委派顶层行数恒为 1 ============
describe('T5 I3 不淹没：N 层 × M 并行（收敛态主线足迹恒 1 行）', () => {
  // 人类裁定（2026-09-14）：M3 的「1 行」只约束收敛态；运行态由 I5 优先，不在此断言。
  const nxmCases: { N: number; M: number }[] = [
    { N: 2, M: 2 },
    { N: 3, M: 3 }
  ]

  it.each(nxmCases)('$N 层 × $M：逐层收敛态主线委派顶层行数恒为 1（与 M 不呈线性）', ({ N, M }) => {
    for (let level = 1; level <= N; level++) {
      const parent = level === 1 ? 'ses-main' : `ses-L${level - 1}`
      const { container, unmount } = renderBlocks(makeLevel(`L${level}`, M, MessageBlockStatus.DONE, parent))
      expect(mainLineDelegationRows(container), `第 ${level} 层主线委派顶层行数`).toBe(1)
      const group = container.querySelector(GROUP_SELECTOR)
      expect(group, `第 ${level} 层应形成委派组`).not.toBeNull()
      expect(group?.getAttribute('data-delegation-total')).toBe(String(M))
      expect(group?.getAttribute('data-delegation-running')).toBe('0')
      unmount()
    }
  })

  it('M=5（比 3×3 更宽）：收敛态仍恒 1 行，组计数与真实 M 对账', () => {
    const { container } = renderBlocks(makeLevel('W5', 5, MessageBlockStatus.DONE, 'ses-main'))
    expect(mainLineDelegationRows(container)).toBe(1)
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group?.getAttribute('data-delegation-total')).toBe('5')
  })
})

// ============ I5 运行可见：N 层 × M 并行，运行态不得默认收起 ============
describe('T5 I5 运行可见：N 层 × M 并行，运行态不被收起', () => {
  it('2 层 × 2 全运行中：组默认展开，运行条目在主 DOM（无需手动展开）', () => {
    for (const level of [1, 2]) {
      const parent = level === 1 ? 'ses-main' : 'ses-L1'
      const { container, unmount } = renderBlocks(makeLevel(`R2-${level}`, 2, MessageBlockStatus.WRITING, parent))
      const group = container.querySelector(GROUP_SELECTOR)
      expect(group, `第 ${level} 层应形成委派组`).not.toBeNull()
      expect(group?.getAttribute('data-delegation-running')).toBe('2')
      expect(container.querySelectorAll(DELEGATED_SELECTOR), `第 ${level} 层运行条目可见`).toHaveLength(2)
      unmount()
    }
  })

  it('3 层 × 3 混合（2 运行中 + 1 完成）：组展开，running 与真实状态对账', () => {
    const statuses = [MessageBlockStatus.WRITING, MessageBlockStatus.WRITING, MessageBlockStatus.DONE]
    const { container } = renderBlocks(makeLevel('R3', 3, MessageBlockStatus.DONE, 'ses-main', { statuses }))
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('3')
    expect(group?.getAttribute('data-delegation-running')).toBe('2')
    // 运行态 ⇒ 未收起：3 个条目（含 1 个已完成）全部在主 DOM
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
  })
})

// ============ I1 顺序无关（N×M 叠加：M=3 + 块顺序变体）============
// 增量：T1 的表驱动覆盖「单个委派」的 7 排列；此处叠加「M=3 多委派」的排列变体，
// 断言按归属聚合的可见性与块顺序无关（红线 R1 顺序敏感）。
describe('T5 I1 顺序无关（M=3 叠加块顺序变体）', () => {
  const mk = (ids: string[]) => ids.map((id) => makeDel(id, MessageBlockStatus.DONE, 'ses-main'))
  const t = (id: string) => makeCompletedToolBlock(id)
  const main = () => makeFinalMainTextBlock('main-perm')

  const permCases: { name: string; blocks: () => MessageBlock[] }[] = [
    { name: '尾随 [tool, d1, d2, d3, main]', blocks: () => [t('pt-tail'), ...mk(['pd1', 'pd2', 'pd3']), main()] },
    {
      name: '中间 [tool, d1, tool, d2, tool, d3, main]',
      blocks: () => [t('pm-1'), ...mk(['pe1']), t('pm-2'), ...mk(['pe2']), t('pm-3'), ...mk(['pe3']), main()]
    },
    {
      name: '交叉 [d1, tool, d2, tool, d3, main]',
      blocks: () => [...mk(['px1']), t('pc-1'), ...mk(['px2']), t('pc-2'), ...mk(['px3']), main()]
    },
    { name: '前置 [d1, d2, d3, tool, main]', blocks: () => [...mk(['pq1', 'pq2', 'pq3']), t('pf-1'), main()] }
  ]

  it.each(permCases)('排列 $name：M=3 恒聚合为 1 组、计数=3、可展开到达全部块本体', ({ blocks }) => {
    const { container } = renderBlocks(blocks())
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '委派可见性不得随块顺序变化（R1）').not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('3')
    // 收敛态收起为一行摘要；可展开到达全部块本体（R4 收纳后不可达）
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
  })
})

// ============ I4 三态 + 未归属（N×M 叠加）============
// 「取消 / 人类中止」在渲染层数据面与失败**不可区分**（同落 FAILED，见 T4 变更文档 §1.4），
// 故「取消」以 FAILED 承载（不伪造区分）。
describe('T5 I4 三态显式：N 层 × M 并行，失败在收起态亦可见', () => {
  it('3 委派（1 完成 + 1 失败 + 1 取消→FAILED）：收敛收起、失败徽标可见、摘要不得为「已完成」', () => {
    const statuses = [MessageBlockStatus.DONE, MessageBlockStatus.FAILED, MessageBlockStatus.FAILED]
    const blocks = makeLevel('F3', 3, MessageBlockStatus.DONE, 'ses-main', { statuses }).map((b) =>
      b.type === MessageBlockType.SUBAGENT
        ? ({
            ...b,
            decision: (b as SubagentMessageBlock).status === MessageBlockStatus.FAILED ? '执行失败' : ''
          } as MessageBlock)
        : b
    )
    const { container } = renderBlocks(blocks)

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    // 收敛态（running=0）⇒ 收起；失败不得静默（R2）
    expect(group?.getAttribute('data-delegation-running')).toBe('0')
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(0)
    expect(group?.getAttribute('data-delegation-done')).toBe('1')
    expect(group?.getAttribute('data-delegation-failed')).toBe('2')
    // 收起态表头仍显式标出「有失败」
    expect(within(container).getByText('message.subagent.groupFailed')).toBeTruthy()
    // 摘要不得把失败说成「已完成」
    expect(within(container).queryByText('message.subagent.groupSummary')).toBeNull()
    expect(within(container).getByText('message.subagent.groupSummaryMixed')).toBeTruthy()
  })

  it('嵌套层（L2）同形：失败在 L2 的收起态可见（层级无关的 I4）', () => {
    const statuses = [MessageBlockStatus.DONE, MessageBlockStatus.FAILED]
    const { container } = renderBlocks(makeLevel('L2F', 2, MessageBlockStatus.DONE, 'ses-L1', { statuses }))
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group).not.toBeNull()
    expect(group?.getAttribute('data-delegation-failed')).toBe('1')
    expect(within(container).getByText('message.subagent.groupFailed')).toBeTruthy()
    expect(within(container).getByText('message.subagent.groupSummaryMixed')).toBeTruthy()
  })
})

describe('T5 I4 未归属占位：N 层 × M 并行，未归属不得隐藏', () => {
  it.each([
    { name: 'L1（顶层）', prefix: 'UA1' },
    { name: 'L2（嵌套）', prefix: 'UA2' }
  ])('$name：parentSessionId=null 的组显式标出「未归属」且可展开到达块本体', ({ prefix }) => {
    const { container } = renderBlocks(makeLevel(prefix, 3, MessageBlockStatus.DONE, null))
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '未归属委派不得隐藏（须成组呈现）').not.toBeNull()
    expect(container.querySelector('[data-delegation-unattributed="true"]')).not.toBeNull()
    expect(within(container).getByText('message.subagent.unattributed')).toBeTruthy()
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR)).toHaveLength(3)
  })

  it('负例对照：已归属数组不得带未归属标签（标记特异性）', () => {
    const { container } = renderBlocks(makeLevel('OWN', 3, MessageBlockStatus.DONE, 'ses-main'))
    expect(container.querySelector(GROUP_SELECTOR)).not.toBeNull()
    expect(container.querySelector('[data-delegation-unattributed="true"]')).toBeNull()
  })
})

// ============ O-4（GN-004 MEDIUM）「运行中含失败」永久用例 ============
// 场景：同一委派组内**同时存在运行中（WRITING）与失败（FAILED）**（running>0 且 failed>0）。
// 行为依据（T4 附录 A-6 / 红线 R2）：运行态由 I5 强制展开 + 失败徽标常驻表头；失败不得静默。
// 口径说明：运行态 allSettled=false ⇒ **不渲染任何摘要行**（既非 groupSummary 也非 groupSummaryMixed），
// 故「不含已完成语义」以 groupSummary 缺席钉住；收敛含失败态的 groupSummaryMixed 在场由 T4/T5
// 既有用例承载（本用例不重复堆叠，避免过饱和）。
describe('O-4 运行中含失败：running>0 且 failed>0（I5 × I4 交叉边界）', () => {
  it('组默认展开、失败标记可见、摘要不含「已完成」、计数与真实数据对账', () => {
    const statuses = [MessageBlockStatus.WRITING, MessageBlockStatus.FAILED, MessageBlockStatus.DONE]
    const { container } = renderBlocks(makeLevel('RF', 3, MessageBlockStatus.DONE, 'ses-main', { statuses }))

    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '运行中含失败仍须成组呈现（不得隐藏）').not.toBeNull()

    // (4) 计数与真实数据对账
    expect(group?.getAttribute('data-delegation-total')).toBe('3')
    expect(group?.getAttribute('data-delegation-running')).toBe('1')
    expect(group?.getAttribute('data-delegation-failed')).toBe('1')
    expect(group?.getAttribute('data-delegation-done')).toBe('1')

    // (1) I5 运行可见：running>0 ⇒ 组默认展开（无需手动点击即见运行/失败条目）
    expect(container.querySelectorAll(DELEGATED_SELECTOR), '运行中含失败 ⇒ 组不得默认收起').toHaveLength(3)

    // (2) 失败标记可见（data-* + 表头失败徽标文案；与收起态同一常驻分支）
    expect(container.querySelector('[data-delegation-failed="1"]')).not.toBeNull()
    expect(within(container).getByText('message.subagent.groupFailed')).toBeTruthy()

    // (3) 摘要不含「已完成」语义（R2 静默）；运行态无摘要行 ⇒ mixed 亦不出现
    expect(within(container).queryByText('message.subagent.groupSummary')).toBeNull()
    expect(within(container).queryByText('message.subagent.groupSummaryMixed')).toBeNull()
  })
})

// ============ F18 A2 / E1 消息流委派组收敛态可展开（J1-DOM 消息流侧）============
// 变更档：20261005_模块0_F18A2委派区吞行修复.md。判据 = spec §三.E1：保留 I5「运行中不收起」，
// 收敛态（含跃迁自动收起）必须可再展开查看全部条目。器械自检：收敛/展开两态 DOM 计数双侧锚定。
describe('F18 A2 / E1 消息流委派组收敛态可展开（J1-DOM 消息流侧）', () => {
  it('全收敛 8 条：收敛态收起为一行，点击组头可展开查看全部 8 条', () => {
    const blocks = Array.from({ length: 8 }, (_, i) => makeDel(`E1A-${i}`, MessageBlockStatus.DONE, 'ses-main'))
    const { container } = renderBlocks(blocks)
    const group = container.querySelector(GROUP_SELECTOR)
    expect(group, '8 条同归属收敛委派应成组').not.toBeNull()
    expect(group?.getAttribute('data-delegation-total')).toBe('8')
    expect(group?.getAttribute('data-delegation-running')).toBe('0')
    // 器械自检：收敛态收起确实发生（组内容目不在主 DOM）
    expect(container.querySelectorAll(DELEGATED_SELECTOR), '器械自检：收敛态收起确实发生').toHaveLength(0)
    // 展开路径：点击组头 → 全部 8 条可见
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    expect(container.querySelectorAll(DELEGATED_SELECTOR), '收敛态可展开查看全部条目').toHaveLength(8)
  })

  it('跃迁收敛（7 终态 + 1 运行 → 全终态）：自动收起后仍可再展开全部 8 条', async () => {
    const mk = (lastStatus: MessageBlockStatus) =>
      Array.from({ length: 8 }, (_, i) =>
        makeDel(`E1B-${i}`, i === 7 ? lastStatus : MessageBlockStatus.DONE, 'ses-main')
      )
    const initial = mk(MessageBlockStatus.WRITING)
    const message = makeAssistantMessage(initial.map((b) => b.id))
    const store = configureStore({ reducer: { messageBlocks: messageBlocksReducer } })
    store.dispatch(upsertManyBlocks(initial))
    const { container } = render(
      <Provider store={store}>
        <MessageBlockRenderer blocks={message.blocks} message={message} />
      </Provider>
    )
    // 器械自检①：运行中 I5 强制展开确实发生（8 条在主 DOM）
    expect(container.querySelectorAll(DELEGATED_SELECTOR), '器械自检：运行中不收起（I5）确实发生').toHaveLength(8)
    // 末条收敛 → allSettled 跃迁 → 自动收起。
    // 窗口标定：dispatch 须 act 包裹驱动 React 重渲染；antd Collapse 收起经 CSSMotion 动画
    // （~300ms），DOM 移除发生在动画末——waitFor timeout 2000ms = motion 时长 ×3 安全系数 + 轮询裕量；
    // 无 act/waitFor 时断言抢在收敛前 = 器械假红（本用例首跑即因此误报，修正器械后归因）。
    act(() => {
      store.dispatch(upsertManyBlocks(mk(MessageBlockStatus.DONE)))
    })
    // 收敛判据 = state 级（`.ant-collapse-item-active` 计数，F16 E2 同口径）——CSSMotion 的
    // DOM 移除依赖 rAF 动画末帧（失焦节流，陷阱③），以「DOM 移除」作判据会把动画时序误当
    // 产品状态（本用例前两跑即此器械假红：store=done / running=0 已收敛而 DOM 未移除）。
    await waitFor(
      () =>
        expect(
          container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`),
          '器械自检：全终态跃迁后自动收起（state 级）确实发生'
        ).toHaveLength(0),
      { timeout: 2000 }
    )
    // 收敛态可再展开查看全部条目（state 级展开 + 条目计数双侧）
    fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
    await waitFor(
      () => {
        expect(container.querySelectorAll(`${GROUP_SELECTOR} .ant-collapse-item-active`), '收敛态可再展开（state 级）').toHaveLength(1)
        expect(container.querySelectorAll(DELEGATED_SELECTOR), '跃迁收敛后可再展开全部条目').toHaveLength(8)
      },
      { timeout: 2000 }
    )
  })
})

// ============ I2 结构性（层级无关的呈现可达性）============
// 说明：本层只钉「同一渲染管道对更深层数据再现同构委派组」（结构性），
// **真实端到端下钻**（点击 → 导航 → child session 加载 → 内层渲染）由姊妹文件
// DelegationDrilldownE2E.test.tsx 承载，本层不冒充端到端。
describe('T5 I2 结构性：N 层逐层均再现同构委派组（真实链路见姊妹文件）', () => {
  it('L1/L2/L3 三层逐层渲染：每层均成组、可展开到达全部块本体', () => {
    for (const level of [1, 2, 3]) {
      const parent = level === 1 ? 'ses-main' : `ses-L${level - 1}`
      const { container, unmount } = renderBlocks(makeLevel(`H${level}`, 3, MessageBlockStatus.DONE, parent))
      expect(container.querySelector(GROUP_SELECTOR), `第 ${level} 层委派组在场`).not.toBeNull()
      fireEvent.click(within(container).getByText('message.subagent.groupTitle'))
      expect(container.querySelectorAll(DELEGATED_SELECTOR), `第 ${level} 层可展开条目数`).toHaveLength(3)
      unmount()
    }
  })
})
