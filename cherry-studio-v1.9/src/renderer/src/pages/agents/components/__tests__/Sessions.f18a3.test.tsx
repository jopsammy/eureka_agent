/**
 * F18 A3 / E3 —— 渲染面：左栏委派列表接线统一数据源（J3-DOM 三源一致；变更档
 * .trae/documents/20261005_模块0_F18A3渲染面三源一致接线.md）。
 *
 * 判据口径（变更档 §1.2 实证核实登记）：
 * - 状态条（AgentChat.tsx:112-114）= **running-only**（delegatedBlocks.filter(运行中)，
 *   全收敛后 :510 整条消失）⇒ J3 取 **S_bar ⊆ S_left**（状态条每条在左栏可见）+ 左栏无重复，
 *   不取严格相等（左栏含已收敛条目供回看，严格相等在收敛态天然不成立）。
 * - S_bar 锚 = fixture block 面「运行中」子集（本任务禁改 AgentChat.tsx，不渲染状态条；
 *   状态条 DOM 键 data-delegated-running-item={childSessionId ?? ref}（AgentChat.tsx:544）取值源
 *   即 block 面）。运行中判定复用产品真实函数 isActiveBlockStatus（subagentState.ts:309，
 *   AgentChat:113 对未归属块的同款回退口径）；有 childSessionId 的块在真机经状态机投影
 *   （runningChildIds）判定，测试环境无 registry ⇒ 以块 status 的 isActiveBlockStatus 等价锚定
 *   （投影自块/会话状态派生，一致时等价——近似口径登记于变更档 §1.4）。
 * - 键空间归一：S_bar 键化 = childSessionId 优先、缺失回退 `ref:<ref>`（≡ hook batchKeyOf /
 *   左栏 data-delegation-key 同 id 空间；S_bar 原始口径 childSessionId ?? ref 经 ref: 前缀归一）。
 *
 * F19 R4b（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md）：人类裁「孙辈
 * （depth≥2）默认折叠在父条目下，点击逐层展开；防臃肿基准 = 默认视口只见 depth-1」——
 * 对**深层条目默认可见**的旧钉法（2026-10-05）构成显式语义更新（新指令优先）。**非放宽**
 * （Guardrail ⑥）：① 深层条目可达性判据保留（改为展开态验证——一句 chevron 点击后）；
 * ② J3 不变量（无重复 + S_bar ⊆ S_left）在展开态全量复核；③ 另补默认态折叠钉（两态皆钉）。
 * 运行中孙辈在默认态随折叠隐藏（可达 = 展开；状态条条目点击仍可直达）——边界登记于变更档。
 *
 * 红先证（popper-sword-coding ⑤）：深层委派场景（block 面孙辈、DB 直接子无）修前
 * S_left 缺 grandchild-1 而 S_bar 含之 ⇒ 红；接线后绿。同步 DOM 判定，无窗口常量。
 * mock 策略：mock useDelegatedSessions 的两个上游（useChildSessions / useDelegatedSubagentBlocks），
 * 真实 useDelegatedSessions + mergeDelegatedSessions + sectionDelegations + buildLayeredDelegation
 * + resolveIdentity + roleOfSubagent 全链进测试（禁镜像实现 mock）。
 */
import { fireEvent, render, screen } from '@testing-library/react'
import i18n from 'i18next'
import type { PropsWithChildren } from 'react'
import { createElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import type { AgentSessionEntity, ChildSessionEntity } from '@renderer/types'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { isActiveBlockStatus } from '@renderer/services/subagent/subagentState'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
import Sessions from '../Sessions'

const mocks = vi.hoisted(() => ({
  createDefaultSession: vi.fn(),
  dispatch: vi.fn(),
  emit: vi.fn(),
  listChannels: vi.fn(),
  reload: vi.fn(),
  sessionsState: {
    sessions: [] as AgentSessionEntity[],
    total: 0,
    isLoading: false,
    error: undefined as unknown,
    deleteSession: vi.fn(),
    hasMore: false,
    loadMore: vi.fn(),
    isLoadingMore: false,
    isValidating: false,
    reload: undefined as unknown,
    reorderSessions: vi.fn()
  },
  // DB 面（useChildSessions 上游）可变态
  childSessionsState: {
    childSessions: [] as ChildSessionEntity[],
    reload: vi.fn()
  },
  // block 面（useDelegatedSubagentBlocks 上游）可变态——统一视图第二源
  delegatedBlocksState: {
    delegatedBlocks: [] as SubagentMessageBlock[]
  },
  chatState: {
    activeSessionIdMap: {} as Record<string, string>
  }
}))

vi.mock('@renderer/hooks/agents/useSessions', () => ({
  useSessions: () => mocks.sessionsState
}))

vi.mock('@renderer/hooks/agents/useAgentClient', () => ({
  useAgentClient: () => ({ listChannels: mocks.listChannels })
}))

vi.mock('@renderer/hooks/agents/useAgent', () => ({
  useAgent: () => ({ agent: undefined, isLoading: false })
}))

vi.mock('@renderer/hooks/agents/useCreateDefaultSession', () => ({
  useCreateDefaultSession: () => ({ createDefaultSession: mocks.createDefaultSession, creatingSession: false })
}))

// 上游双源 mock（真实 useDelegatedSessions 消费这两个 hook；导出面完整——§4.8 行为差异 1）
vi.mock('@renderer/hooks/agents/useChildSessions', () => ({
  useChildSessions: () => mocks.childSessionsState
}))

vi.mock('@renderer/hooks/agents/useDelegatedSubagentBlocks', () => ({
  useDelegatedSubagentBlocks: () => mocks.delegatedBlocksState.delegatedBlocks,
  getSubagentKindColor: () => '#d4a017'
}))

// 注意：**不** mock '@renderer/hooks/agents/useDelegatedSessions'——真实统一视图链是被测对象

vi.mock('@renderer/hooks/useRuntime', () => ({
  useRuntime: () => ({ chat: mocks.chatState })
}))

vi.mock('@renderer/store', () => ({
  useAppDispatch: () => mocks.dispatch
}))

vi.mock('@renderer/store/newMessage', () => ({
  newMessagesActions: { setTopicFulfilled: vi.fn() }
}))

vi.mock('@renderer/store/runtime', () => ({
  setActiveSessionIdAction: vi.fn((payload: unknown) => ({ type: 'runtime/setActiveSessionId', payload }))
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: mocks.emit }
}))

vi.mock('@renderer/utils/error', () => ({
  formatErrorMessage: (error: unknown) => (error instanceof Error ? error.message : String(error)),
  formatErrorMessageWithPrefix: (error: unknown, prefix: string) =>
    `${prefix}: ${error instanceof Error ? error.message : String(error)}`
}))

vi.mock('@renderer/utils/agentSession', () => ({
  buildAgentSessionTopicId: (sessionId: string) => `agent-session:${sessionId}`,
  isAgentSessionTopicId: () => false,
  extractAgentSessionIdFromTopicId: (topicId: string) => topicId,
  getChannelTypeIcon: () => undefined,
  getModelFilterByAgentType: () => ({}),
  getAgentTypeLabel: () => ''
}))

vi.mock('@renderer/components/DraggableList/virtual-list', () => ({
  default: ({
    list,
    header,
    children
  }: {
    list: AgentSessionEntity[]
    header?: React.ReactNode
    children: (item: AgentSessionEntity) => React.ReactNode
  }) =>
    createElement(
      'div',
      null,
      header,
      ...list.map((item, index) => createElement('div', { key: item.id ?? index }, children(item)))
    )
}))

vi.mock('@renderer/pages/agents/components/SessionItem', () => ({
  default: ({ session }: { session: AgentSessionEntity }) =>
    createElement('div', { 'data-testid': `session-item-${session.id}` }, session.name ?? session.id)
}))

vi.mock('@renderer/components/AddButton', () => ({
  default: ({
    children,
    onClick,
    disabled
  }: PropsWithChildren<{ onClick?: () => void; disabled?: boolean }>) =>
    createElement('button', { type: 'button', onClick, disabled }, children)
}))

// 工厂体内禁 JSX（createElement 替代）：dep scanner 解析 mock 工厂不转 JSX，工厂内 JSX ⇒
// PARSE_ERROR ⇒ pre-bundling 跳过 ⇒ 动态优化 reload ⇒ react 双实例（实证 test_reports/f18_a3_red.txt）
vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: PropsWithChildren) => createElement('div', null, children) }
}))

const i18nInstance = i18n.createInstance()
const zhCnResources = ((zhCn as { default?: unknown }).default ?? zhCn) as Record<string, unknown>

const renderWithI18n = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

// ---- 夹具（block 面：与 hook 层 useDelegatedSessions.test.tsx 同构；DB 面经 zod 工厂） ----

const subBlock = (over: Partial<SubagentMessageBlock> & { ref: string }): SubagentMessageBlock => ({
  id: `block-${over.ref}-${over.childSessionId ?? 'na'}`,
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-05T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: `agent:${over.ref}`, kind: 'task' },
  task: '',
  childSessionId: null,
  parentSessionId: null,
  ...over
})

const dbChild = async (id: string, name?: string): Promise<ChildSessionEntity> => {
  const { buildChildSessionEntity } = await import('../../../../../../../tests/factories/agentEntities')
  return buildChildSessionEntity({
    id,
    name: name ?? `直接子${id}`,
    governance_type: `${id}任务`,
    source: 'delegation',
    parent_session_id: 'session-parent-test'
  })
}

const PARENT = 'session-parent-test'

/** S_left 探针：左栏条目键集合（data-delegation-key = hook batchKeyOf 键） */
const leftKeysOf = (container: HTMLElement): string[] =>
  Array.from(container.querySelectorAll('[data-delegation-key]')).map((el) => el.getAttribute('data-delegation-key') ?? '')

/**
 * S_bar 锚：fixture block 面「运行中」子集键化——isActiveBlockStatus 为产品真实判定函数
 * （AgentChat:113 未归属块同款口径；childSessionId 块的 registry 投影以块 status 等价锚定，
 * 见文件头注口径登记）；键空间归一 = childSessionId 优先 / `ref:` 回退（≡ batchKeyOf）。
 */
const barKeysOf = (blocks: SubagentMessageBlock[]): string[] =>
  blocks
    .filter((b) => isActiveBlockStatus(b.status))
    .map((b) => (typeof b.childSessionId === 'string' && b.childSessionId.trim() !== '' ? b.childSessionId : `ref:${b.ref}`))

/** J3-DOM 断言：器械自检（锚点命中数）+ 无重复 + S_bar ⊆ S_left */
const assertJ3 = (container: HTMLElement, blocks: SubagentMessageBlock[], expectedCount: number): void => {
  const left = leftKeysOf(container)
  const bar = barKeysOf(blocks)
  console.log(`[F18A3-PROBE] S_left=${JSON.stringify(left)} S_bar=${JSON.stringify(bar)}`)
  expect(left.length, `器械自检：条目锚点命中数（0 = 观测未发生/未接线）`).toBe(expectedCount)
  expect(new Set(left).size, 'J3 无重复：左栏键唯一').toBe(left.length)
  for (const k of bar) {
    expect(left, `J3: S_bar ⊆ S_left（缺行：${k}）`).toContain(k)
  }
}

describe('F18 A3 / E3 左栏接线统一数据源（J3-DOM）', () => {
  beforeAll(async () => {
    await i18nInstance.use(initReactI18next).init({
      lng: 'zh-CN',
      fallbackLng: 'zh-CN',
      resources: { 'zh-CN': { translation: zhCnResources } },
      interpolation: { escapeValue: false }
    })
  })

  beforeEach(() => {
    mocks.dispatch.mockClear()
    mocks.createDefaultSession.mockClear()
    mocks.emit.mockClear()
    mocks.reload.mockReset().mockResolvedValue(undefined)
    mocks.listChannels.mockReset().mockResolvedValue({ data: [] })
    mocks.sessionsState.sessions = []
    mocks.sessionsState.error = undefined
    mocks.sessionsState.isLoading = false
    mocks.sessionsState.isValidating = false
    mocks.sessionsState.reload = mocks.reload
    mocks.childSessionsState.childSessions = []
    mocks.childSessionsState.reload.mockReset().mockResolvedValue(undefined)
    mocks.delegatedBlocksState.delegatedBlocks = []
    mocks.chatState.activeSessionIdMap = { 'agent-a': PARENT }
  })

  it('T1 深层并入（RED 主锚）：block 面孙辈在左栏（R4b：默认折叠于父下，展开达），S_bar ⊆ S_left', async () => {
    mocks.childSessionsState.childSessions = [await dbChild('child-a'), await dbChild('child-b')]
    const blocks = [
      subBlock({ ref: 'S2:步1', childSessionId: 'child-a', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:步2', childSessionId: 'grandchild-1', parentSessionId: 'child-a' })
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // F19 R4b 默认态：只见 depth-1（防臃肿基准；孙辈折叠于父条目下）
    const defaultKeys = leftKeysOf(container)
    expect(defaultKeys, 'R4b：默认含 depth-1').toEqual(expect.arrayContaining(['child-a', 'child-b']))
    expect(defaultKeys, 'R4b：孙辈默认折叠').not.toContain('grandchild-1')

    // 展开 child-a ⇒ 深层条目可见（原修前红锚语义保留：S_left 含 grandchild-1）
    fireEvent.click(container.querySelector('[data-delegation-expand="child-a"]') as Element)
    expect(leftKeysOf(container), 'T1 深层并入：grandchild-1 ∈ S_left（展开态）').toContain('grandchild-1')
    assertJ3(container, blocks, 3)
  })

  it('T1-b displayName 兜底：block-only 条目显示 subagent.name（不冒充 DB 名）', async () => {
    mocks.childSessionsState.childSessions = []
    const blocks = [subBlock({ ref: 'S2:步2', childSessionId: 'grandchild-1', parentSessionId: PARENT })]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    renderWithI18n(<Sessions agentId="agent-a" />)

    expect(screen.getByText('agent:S2:步2')).toBeInTheDocument()
  })

  it('T2 N=4 并行：左栏 4 条无缺行无重复（双源 1 + block-only 3）', async () => {
    mocks.childSessionsState.childSessions = [await dbChild('child-a')]
    const blocks = [
      subBlock({ ref: 'S2:p1', childSessionId: 'child-a', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:p2', childSessionId: 'gc-1', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:p3', childSessionId: 'gc-2', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:p4', childSessionId: 'gc-3', parentSessionId: PARENT })
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    assertJ3(container, blocks, 4)
  })

  it('T3 N=8 并行：左栏 8 条无缺行无重复（双源 1 + block-only 7）', async () => {
    mocks.childSessionsState.childSessions = [await dbChild('child-a')]
    const blocks = [
      subBlock({ ref: 'S2:p1', childSessionId: 'child-a', parentSessionId: PARENT }),
      ...Array.from({ length: 7 }, (_, i) =>
        subBlock({ ref: `S2:p${i + 2}`, childSessionId: `gc-${i}`, parentSessionId: PARENT })
      )
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    // F18 A5 连带（变更档 §2.3）：阈值=8 ⇒ 不折叠——本档 J3 判据（无缺行无重复）在不折叠配置下
    // 原样保留；默认 6 折叠态（S_left 可见 6 + omitted 2 + 展开后 ⊆）由 Sessions.f18a5 正面钉住。
    const { container } = renderWithI18n(<Sessions agentId="agent-a" delegationWindowLimit={8} />)

    assertJ3(container, blocks, 8)
  })

  it('T4 双源去重：同 childSessionId 双源同现 ⇒ 左栏单行（origin=both 归并；R4b 展开态复核）', async () => {
    mocks.childSessionsState.childSessions = [await dbChild('child-a')]
    const blocks = [
      subBlock({ ref: 'S2:步1', childSessionId: 'child-a', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:步2', childSessionId: 'grandchild-1', parentSessionId: 'child-a' })
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // F19 R4b 默认态：孙辈折叠 ⇒ 仅 depth-1 一行（防臃肿）
    expect(leftKeysOf(container), 'R4b：默认仅 depth-1').toEqual(['child-a'])
    // 展开后全量复核（J3 不变量 + 双源归并单行）
    fireEvent.click(container.querySelector('[data-delegation-expand="child-a"]') as Element)
    assertJ3(container, blocks, 2)
    expect(container.querySelectorAll('[data-delegation-key="child-a"]')).toHaveLength(1)
  })

  it('T5 同 ref 异 childSessionId 多路并列：两行各自成项（去重键 = id 非 ref）', () => {
    const blocks = [
      subBlock({ ref: 'S2:步9', childSessionId: 'child-x', parentSessionId: PARENT }),
      subBlock({ ref: 'S2:步9', childSessionId: 'child-y', parentSessionId: PARENT })
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    assertJ3(container, blocks, 2)
    expect(leftKeysOf(container).sort()).toEqual(['child-x', 'child-y'])
  })

  it('T6 未归属显式：childSessionId 缺失 ⇒ ref: 回退键一行 + 未归属标记（S_bar ref 口径 ⊆）', () => {
    const blocks = [subBlock({ ref: 'S2:步4', childSessionId: null, parentSessionId: null })]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    assertJ3(container, blocks, 1)
    expect(leftKeysOf(container)).toEqual(['ref:S2:步4'])
    expect(screen.getByTestId('delegated-unattributed')).toBeInTheDocument()
  })

  it('T7 收敛态对照：block 全 DONE（S_bar=∅）⇒ 展开后左栏全量可见（回看语义，⊆ 恒成立）', async () => {
    mocks.childSessionsState.childSessions = [await dbChild('child-a')]
    const blocks = [
      subBlock({ ref: 'S2:步1', childSessionId: 'child-a', parentSessionId: PARENT, status: MessageBlockStatus.DONE }),
      subBlock({
        ref: 'S2:步2',
        childSessionId: 'grandchild-1',
        parentSessionId: 'child-a',
        status: MessageBlockStatus.DONE
      })
    ]
    mocks.delegatedBlocksState.delegatedBlocks = blocks

    const { container } = renderWithI18n(<Sessions agentId="agent-a" />)

    // S_bar = ∅（全部收敛 ⇒ 状态条消失）；R4b 默认态仅 depth-1（防臃肿），展开后 = 统一视图全量 2 条
    expect(leftKeysOf(container), 'R4b：默认仅 depth-1').toEqual(['child-a'])
    fireEvent.click(container.querySelector('[data-delegation-expand="child-a"]') as Element)
    assertJ3(container, blocks, 2)
    expect(barKeysOf(blocks)).toEqual([])
  })
})
