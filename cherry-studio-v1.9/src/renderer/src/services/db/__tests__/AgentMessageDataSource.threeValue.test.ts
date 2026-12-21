// A-1【T9-B.2 止血】AgentMessageDataSource.fetchMessages 三值信封消费测试
// （test_design §一 A-1：unavailable → HistoryUnavailableError 显式拒绝，
//   绝不以 {messages:[], blocks:[]} 冒充真空进入 REPLACE 链）。
//
// 变更档：.trae/documents/20260927_模块0_E3会话召回止血三值.md。
//
// 手法库：#5（schema 生成 mock——信封载荷按三值类型生成合法/非法形态；
//   ok 形态消息按 @renderer/types/newMessage Message 类型必填字段
//   {id, role, assistantId, topicId, createdAt, status, blocks} schema 最小生成）。
// 窗口常量：无时间窗——IPC invoke 为即时 resolve/reject 桩，注释依据同 main 套件。
// mock 面：@renderer/databases（Dexie）与 @renderer/store 钉替身；
//   window.electron.ipcRenderer.invoke 由 tests/renderer.setup.ts 全局桩逐用例覆写。
//
// 红形态注明（GN-004 O-4）：修前 HistoryUnavailableError 导出缺席——
//   本套件不静态 import 该类（以 rejects.toMatchObject({name, reason}) 断言），
//   故修前红为**行为红**：unavailable 信封/非法载荷被静默吞为 {[],[]}（fail-open
//   冒充真空），断言「rejects」实际「resolves」。

import type { Message } from '@renderer/types/newMessage'
import { AssistantMessageStatus } from '@renderer/types/newMessage'
import { IpcChannel } from '@shared/IpcChannel'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@renderer/databases', () => ({
  default: {
    message_blocks: {
      where: vi.fn(() => ({ anyOf: vi.fn(() => ({ toArray: vi.fn(async () => []) })) })),
      toArray: vi.fn(async () => [])
    }
  }
}))

vi.mock('@renderer/store', () => ({
  default: { getState: vi.fn(() => ({})), dispatch: vi.fn() }
}))

import { AgentMessageDataSource } from '../AgentMessageDataSource'

const TOPIC_ID = 'agent-session:ses_t9b2_ds'

const invokeMock = () => window.electron.ipcRenderer.invoke as unknown as ReturnType<typeof vi.fn>

/** schema 最小 Message（必填字段见 @renderer/types/newMessage Message 定义） */
const schemaMinimalMessage = (id: string): Message =>
  ({
    id,
    role: 'assistant',
    assistantId: 'agent-eureka',
    topicId: TOPIC_ID,
    createdAt: '2026-09-27T02:05:23.000Z',
    status: AssistantMessageStatus.SUCCESS,
    blocks: []
  }) as Message

describe('A-1 fetchMessages 三值信封消费（渲染 datasource）', () => {
  let ds: AgentMessageDataSource

  beforeEach(() => {
    ds = new AgentMessageDataSource()
    invokeMock().mockReset()
  })

  it('A-1a unavailable / mapping-missing 信封 → HistoryUnavailableError(reason) 拒绝，不冒充真空', async () => {
    invokeMock().mockResolvedValue({ status: 'unavailable', messages: [], reason: 'mapping-missing' })

    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({
      name: 'HistoryUnavailableError',
      reason: 'mapping-missing'
    })
    expect(invokeMock()).toHaveBeenCalledWith(IpcChannel.AgentMessage_GetHistory, { sessionId: 'ses_t9b2_ds' })
  })

  it('A-1b unavailable / kernel-unreachable 信封 → HistoryUnavailableError 携带原 reason', async () => {
    invokeMock().mockResolvedValue({ status: 'unavailable', messages: [], reason: 'kernel-unreachable' })

    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({
      name: 'HistoryUnavailableError',
      reason: 'kernel-unreachable'
    })
  })

  it('A-1c confirmed-empty → 允许返回空（真删除会话可收敛）+ 与 A-1a 三态可分', async () => {
    invokeMock().mockResolvedValue({ status: 'confirmed-empty', messages: [] })

    const result = await ds.fetchMessages(TOPIC_ID)
    expect(result).toEqual({ messages: [], blocks: [] })

    // 三态可分断言：同一 topic，unavailable 拒绝而 confirmed-empty 放行
    invokeMock().mockResolvedValue({ status: 'unavailable', messages: [], reason: 'mapping-missing' })
    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({ name: 'HistoryUnavailableError' })
  })

  it('ok 信封 → 正常组装 message/blocks（消费方契约）', async () => {
    const msg = schemaMinimalMessage('round_msg_ok_1')
    invokeMock().mockResolvedValue({ status: 'ok', messages: [{ message: msg, blocks: [] }] })

    const result = await ds.fetchMessages(TOPIC_ID)
    expect(result.messages.map((m) => m.id)).toEqual(['round_msg_ok_1'])
    expect(result.blocks).toEqual([])
  })

  it('过渡期双判：裸数组（旧 main 形态）按既有数组路径兼容', async () => {
    const msg = schemaMinimalMessage('round_msg_legacy_1')
    invokeMock().mockResolvedValue([{ message: msg, blocks: [] }])

    const result = await ds.fetchMessages(TOPIC_ID)
    expect(result.messages.map((m) => m.id)).toEqual(['round_msg_legacy_1'])
  })

  it('A-1d unavailable / session-gone 信封 → HistoryUnavailableError(session-gone)，不得兜底成 ipc-error', async () => {
    // 核侧会话已不存在（GET /message 回 404）：离散原因必须原样透传，绝不能并进 ipc-error
    // 兜底——否则渲染层会误判为通用 IPC 故障并显示「历史加载失败」+ 无意义重试。
    invokeMock().mockResolvedValue({ status: 'unavailable', messages: [], reason: 'session-gone' })

    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({
      name: 'HistoryUnavailableError',
      reason: 'session-gone'
    })
  })

  it('非法载荷（undefined/null/非信封非数组）→ HistoryUnavailableError(ipc-error)，不冒充真空', async () => {
    invokeMock().mockResolvedValue(undefined)
    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({
      name: 'HistoryUnavailableError',
      reason: 'ipc-error'
    })

    invokeMock().mockResolvedValue({ nope: true })
    await expect(ds.fetchMessages(TOPIC_ID)).rejects.toMatchObject({
      name: 'HistoryUnavailableError',
      reason: 'ipc-error'
    })
  })
})
