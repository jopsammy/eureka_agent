/**
 * f13 B2/T2 D-B2-2：CS-03 待办清单消费链测试（先红后绿，2026-09-23）。
 *
 * 覆盖缺口（evidence/B1/02 矩阵 G-03-L1/L2）：PinnedTodoPanel 与
 * selectActiveTodoInfo 零通道 A 资产——本文件补齐数据链 + 渲染两层。
 *
 * 数据链（实现真相）：
 *   messageIdsByTopic → message.blocks → isTodoWriteBlock
 *   （type==='tool' && rawMcpToolResponse.tool.name==='TodoWrite' && Array.isArray(args.todos)）
 *   → 取遍历序最后一个 TodoWrite block → metadata.rawMcpToolResponse.arguments.todos
 *   → activeTodo = 第一个 in_progress ?? 第一个 pending；completed/totalCount 计数。
 *
 * 红侧证据：evidence/B2/06_D-B2-2_待办消费链_红侧.txt（反事实预期：取最早 block / 行数+1）
 * 绿侧证据：evidence/B2/07_D-B2-2_待办消费链_绿侧.txt
 */
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { beforeAll, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import { selectActiveTodoInfo } from '@renderer/store/messageBlock'
import messageBlockReducer from '@renderer/store/messageBlock'
import newMessageReducer from '@renderer/store/newMessage'
import type { RootState } from '@renderer/store'
import type { Message } from '@renderer/types/newMessage'
// 路径修正（G.4 OB-22 清零）：__tests__ → components → Inputbar → home，
// 正确相对深度为 ../../../（import type 运行时被擦除，故此前运行面未显形）
import type { TodoItem } from '../../../Messages/Tools/MessageAgentTools/types'
import { PinnedTodoPanel } from '../PinnedTodoPanel'

const mocks = vi.hoisted(() => ({
  store: null as unknown as ReturnType<typeof buildStore>
}))

function buildStore(preloaded?: Partial<RootState>) {
  return configureStore({
    reducer: combineReducers({ messages: newMessageReducer, messageBlocks: messageBlockReducer }),
    preloadedState: preloaded as never
  })
}

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  return {
    useAppDispatch: () => mocks.store.dispatch,
    useAppSelector: (selector: (state: never) => unknown) =>
      selector(
        useSyncExternalStore(
          (onStoreChange: () => void) => mocks.store.subscribe(onStoreChange),
          () => mocks.store.getState()
        ) as never
      ),
    useAppStore: () => mocks.store,
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

vi.mock('@renderer/store/thunk/messageThunk', () => ({
  removeBlocksThunk: vi.fn(() => async () => undefined)
}))

// ---- 构造器（对齐实现的数据链形状） ----------------------------------------------

// 类型收窄说明（G.4 OB-22 清零）：TodoItem.activeForm 契约必填，但真实 TodoWrite
// 载荷存在缺 activeForm 的旧格式——工厂保留缺省形态以覆盖该真实数据形（断言全在
// content/status/计数面，activeForm 缺省不进入断言），故此处仅收窄类型面不动运行时数据
const todoItem = (content: string, status: TodoItem['status'], activeForm?: string): TodoItem =>
  ({
    content,
    status,
    ...(activeForm ? { activeForm } : {})
  }) as TodoItem

const todoWriteBlock = (blockId: string, messageId: string, todos: TodoItem[]) => ({
  id: blockId,
  messageId,
  type: 'tool' as const,
  createdAt: '2026-09-23T00:00:00Z',
  status: 'success' as const,
  toolId: `tool_${blockId}`,
  metadata: {
    rawMcpToolResponse: {
      tool: { name: 'TodoWrite' },
      arguments: { todos }
    }
  }
})

const message = (messageId: string, blocks: string[]): Message =>
  ({
    id: messageId,
    role: 'assistant',
    assistantId: 'assistant_f13',
    topicId: 'topic_f13',
    createdAt: '2026-09-23T00:00:00Z',
    status: 'success',
    blocks
  }) as unknown as Message

type Fixture = { messages: Message[]; blocks: Array<ReturnType<typeof todoWriteBlock>> }

const buildState = ({ messages, blocks }: Fixture): RootState =>
  ({
    messages: {
      ids: messages.map((m) => m.id),
      entities: Object.fromEntries(messages.map((m) => [m.id, m])),
      messageIdsByTopic: { topic_f13: messages.map((m) => m.id) },
      currentTopicId: 'topic_f13',
      loadingByTopic: {},
      fulfilledByTopic: {},
      displayCount: 10
    },
    messageBlocks: {
      ids: blocks.map((b) => b.id),
      entities: Object.fromEntries(blocks.map((b) => [b.id, b]))
    }
  }) as unknown as RootState

// ---- Part 1：选择器数据链 --------------------------------------------------------

describe('selectActiveTodoInfo — CS-03 数据链（G-03-L2）', () => {
  it('空 topic（无消息）→ undefined', () => {
    const info = selectActiveTodoInfo(buildState({ messages: [], blocks: [] }), 'topic_f13')
    expect(info).toBeUndefined()
  })

  it('多消息多 TodoWrite block → 取遍历序最后一个（最新）block 的 todos', () => {
    const early = [todoItem('早期任务A', 'completed')]
    const late = [todoItem('最新任务B', 'in_progress'), todoItem('最新任务C', 'pending')]
    const state = buildState({
      messages: [message('m1', ['b1']), message('m2', ['b2'])],
      blocks: [todoWriteBlock('b1', 'm1', early), todoWriteBlock('b2', 'm2', late)]
    })
    const info = selectActiveTodoInfo(state, 'topic_f13')!
    expect(info.todos.map((t) => t.content)).toEqual(['最新任务B', '最新任务C'])
    expect(info.blockIdsByMessage).toEqual({ m1: ['b1'], m2: ['b2'] })
  })

  it('activeTodo 优先级：in_progress > pending；均无 → undefined', () => {
    const withProgress = buildState({
      messages: [message('m1', ['b1'])],
      blocks: [todoWriteBlock('b1', 'm1', [todoItem('挂起项', 'pending'), todoItem('进行项', 'in_progress')])]
    })
    expect(selectActiveTodoInfo(withProgress, 'topic_f13')!.activeTodo?.content).toBe('进行项')

    const allDone = buildState({
      messages: [message('m1', ['b1'])],
      blocks: [todoWriteBlock('b1', 'm1', [todoItem('已完成', 'completed')])]
    })
    expect(selectActiveTodoInfo(allDone, 'topic_f13')!.activeTodo).toBeUndefined()
  })

  it('计数：completedCount/totalCount 等值', () => {
    const state = buildState({
      messages: [message('m1', ['b1'])],
      blocks: [
        todoWriteBlock('b1', 'm1', [
          todoItem('a', 'completed'),
          todoItem('b', 'completed'),
          todoItem('c', 'in_progress'),
          todoItem('d', 'pending')
        ])
      ]
    })
    const info = selectActiveTodoInfo(state, 'topic_f13')!
    expect(info.completedCount).toBe(2)
    expect(info.totalCount).toBe(4)
  })

  it('非法载荷防御（#12804）：todos 非数组 / 其他工具名 / 非工具块 → 不识别为待办块', () => {
    const badTodos = { ...todoWriteBlock('b1', 'm1', []), metadata: { rawMcpToolResponse: { tool: { name: 'TodoWrite' }, arguments: { todos: 'not-an-array' } } } }
    const otherTool = { ...todoWriteBlock('b2', 'm2', []), metadata: { rawMcpToolResponse: { tool: { name: 'read' }, arguments: { todos: [] } } } }
    const state = {
      messages: {
        ids: ['m1', 'm2'],
        entities: { m1: message('m1', ['b1']), m2: message('m2', ['b2']) },
        messageIdsByTopic: { topic_f13: ['m1', 'm2'] }
      },
      messageBlocks: { ids: ['b1', 'b2'], entities: { b1: badTodos, b2: otherTool } }
    } as unknown as RootState
    expect(selectActiveTodoInfo(state, 'topic_f13')).toBeUndefined()
  })
})

// ---- Part 2：组件渲染 ------------------------------------------------------------

const renderPanel = () =>
  render(
    <I18nextProvider i18n={i18n}>
      <PinnedTodoPanel topicId="topic_f13" />
    </I18nextProvider>
  )

describe('PinnedTodoPanel — CS-03 渲染（G-03-L1）', () => {
  beforeAll(async () => {
    if (!i18n.isInitialized) {
      await i18n.use(initReactI18next).init({ resources: { 'zh-CN': { translation: zhCn } }, lng: 'zh-CN' })
    }
  })

  it('无待办 → 渲染 null（面板不出现）', () => {
    mocks.store = buildStore(buildState({ messages: [], blocks: [] }))
    const { container } = renderPanel()
    expect(container.innerHTML).toBe('')
  })

  it('有待办 → 面板出现；折叠默认态 header 显示 activeTodo（in_progress → activeForm），列表行同在 DOM（max-height 折叠非卸载）', () => {
    mocks.store = buildStore(
      buildState({
        messages: [message('m1', ['b1'])],
        blocks: [
          todoWriteBlock('b1', 'm1', [
            todoItem('第一步', 'completed'),
            todoItem('正在做的第二步', 'in_progress', '执行第二步中')
          ])
        ]
      })
    )
    renderPanel()
    // header 一处 + 折叠列表行一处（折叠是 max-height:0，元素仍在 DOM）
    expect(screen.getAllByText('执行第二步中').length).toBe(2)
  })

  it('展开 → 全部 todos 行渲染（in_progress 行显示 activeForm）；header 切换为完成计数标题', async () => {
    mocks.store = buildStore(
      buildState({
        messages: [message('m1', ['b1'])],
        blocks: [
          todoWriteBlock('b1', 'm1', [
            todoItem('第一步', 'completed'),
            todoItem('第二步', 'completed'),
            todoItem('第三步', 'in_progress', '执行第三步'),
            todoItem('第四步', 'pending')
          ])
        ]
      })
    )
    renderPanel()
    // 折叠态「执行第三步」= header + 第三行共 2 处；点击 header（第一个匹配）展开
    expect(screen.getAllByText('执行第三步').length).toBe(2)
    await userEvent.click(screen.getAllByText('执行第三步')[0])
    expect(screen.getByText('第一步')).toBeTruthy()
    expect(screen.getByText('第二步')).toBeTruthy()
    expect(screen.getByText('第四步')).toBeTruthy()
    // 展开后 header 切换为计数标题；「执行第三步」只剩列表第三行 1 处
    expect(screen.getByText('已完成 2/4 个任务')).toBeTruthy()
    expect(screen.getAllByText('执行第三步').length).toBe(1)
  })

  it('关闭按钮 → 对全部 TodoWrite block 批量派发 removeBlocksThunk', async () => {
    const { removeBlocksThunk } = await import('@renderer/store/thunk/messageThunk')
    mocks.store = buildStore(
      buildState({
        messages: [message('m1', ['b1', 'b1x']), message('m2', ['b2'])],
        blocks: [todoWriteBlock('b1', 'm1', [todoItem('t1', 'pending')]), todoWriteBlock('b2', 'm2', [todoItem('t2', 'pending')])]
      })
    )
    renderPanel()
    // CloseButton 为 styled div（无 role），按 X 图标容器点击：取 header 内最后一个可点元素
    const headers = document.querySelectorAll('div')
    const close = Array.from(headers).find((d) => d.getAttribute('class') && d.textContent === '' && d.querySelector('svg'))
    expect(close).toBeTruthy()
    fireEvent.click(close!)
    await vi.waitFor(() => {
      expect(removeBlocksThunk).toHaveBeenCalledWith('topic_f13', 'm1', ['b1'])
      expect(removeBlocksThunk).toHaveBeenCalledWith('topic_f13', 'm2', ['b2'])
    })
  })
})
