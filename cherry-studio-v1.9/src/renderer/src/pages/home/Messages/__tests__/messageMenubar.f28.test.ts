import { readFileSync } from 'node:fs'
import { DEFAULT_MESSAGE_MENUBAR_BUTTON_IDS, SESSION_MESSAGE_MENUBAR_BUTTON_IDS } from '@renderer/config/registry/messageMenubar'
import {
  callEurekaCapability,
  callUrslRewind,
  resolveAgentCherrySessionIdFromTopic
} from '@renderer/hooks/useMessageOperations'
import { describe, expect, it, vi } from 'vitest'

// f28 WP3 静态断言：三能力机判锚 / i18n key 引用 / 三语 key 集一致 / 不跨模块 import。
// 红先证：F28_WP3_RED=1 时启用反事实断言（期望失败），正向跑不启用。

const RED = typeof process !== 'undefined' && process.env?.F28_WP3_RED === '1'

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')

const menubarSource = read('../MessageMenubar.tsx')
const groupMenubarSource = read('../MessageGroupMenuBar.tsx')
const opsSource = read('../../../../hooks/useMessageOperations.ts')

// f39/f28 I4：`undo`（URSL undo/recovery 子树）并入 messageMenubar.eureka；能力 key 仍为
// compact/failed/fork/revert，`undo` 由 MessageMenubar 的撤销/恢复入口引用。
// 2026-12-10：压缩完成/进行中反馈新增 compactInProgress / compactSucceeded 两 key。
// 2026-12-11：fork 可用性加固新增 forkAgain / forkDisabled / forkSucceeded 三 key。
// 2026-12-11（叶 G）：默认分叉改 full，新增 forkSession / forkFromHere 两 key。
const EUREKA_KEYS = [
  'compact',
  'compactInProgress',
  'compactSucceeded',
  'failed',
  'fork',
  'forkAgain',
  'forkDisabled',
  'forkFromHere',
  'forkSession',
  'forkSucceeded',
  'forking',
  'forkingHint',
  'revert',
  'undo'
]

const localeEurekaKeys = (rel: string): string[] => {
  const parsed = JSON.parse(read(rel)) as { messageMenubar?: { eureka?: Record<string, unknown> } }
  return Object.keys(parsed.messageMenubar?.eureka ?? {}).sort()
}

describe('MessageMenubar eureka 能力项静态锚 (f28 WP3)', () => {
  it('三能力机判锚存在（revert / compact / fork）', () => {
    expect(menubarSource).toContain('data-eureka-capability="revert"')
    expect(menubarSource).toContain('data-eureka-capability="compact"')
    expect(menubarSource).toContain('data-eureka-capability="fork"')
  })

  it('compact 项不按档位条件渲染（人类手动入口与 agent 自压缩暴露解耦）', () => {
    expect(menubarSource).not.toContain('compactionVisible')
    expect(menubarSource).not.toContain('isCompactionMenuVisible')
  })

  it('四项 i18n key 引用存在', () => {
    expect(menubarSource).toContain('messageMenubar.eureka.revert')
    expect(menubarSource).toContain('messageMenubar.eureka.compact')
    expect(menubarSource).toContain('messageMenubar.eureka.fork')
    expect(menubarSource).toContain('messageMenubar.eureka.failed')
  })

  it('三能力接线（revert/fork 经 eurekaActions，compact 经状态服务，不自造业务逻辑）', () => {
    expect(menubarSource).toContain('useEurekaCapabilityActions(message.topicId)')
    expect(menubarSource).toContain('eurekaActions.revert(message.id)')
    expect(menubarSource).toContain('compactionStatusStore.start(compactionSessionId)')
    // 2026-12-11（叶 G）：GUI 默认 fork = full（无 messageID）；exclusive 不再在菜单暴露。
    expect(menubarSource).toContain('eurekaActions.forkFull')
  })

  it('未引入 modules/ 实现 import（只经桥端点接线）', () => {
    expect(menubarSource).not.toMatch(/from\s+['"][^'"]*\bmodules\//)
    expect(menubarSource).not.toMatch(/import\s*\(\s*['"][^'"]*\bmodules\//)
  })
})

describe('i18n 三语 messageMenubar.eureka key 集 (f28 WP3)', () => {
  it('zh-cn / en-us / zh-tw 三语 key 集一致且恰为 14 key（4 能力 + undo 子树 + 2 压缩反馈 + 3 fork 可用性 + 2 会话分叉 + 2 fork 运行可见性）', () => {
    const zhCn = localeEurekaKeys('../../../../i18n/locales/zh-cn.json')
    const enUs = localeEurekaKeys('../../../../i18n/locales/en-us.json')
    const zhTw = localeEurekaKeys('../../../../i18n/locales/zh-tw.json')

    expect(zhCn).toEqual(EUREKA_KEYS)
    expect(enUs).toEqual(EUREKA_KEYS)
    expect(zhTw).toEqual(EUREKA_KEYS)
  })

  it('RED counterfactual：锚断言可失败（区分力证明）', () => {
    if (!RED) return
    expect(menubarSource).toContain('data-eureka-capability="unrevert"')
  })
})

// ==== 压缩持久状态 / 终止 / 重试（2026-12-10，status 驱动；替代旧 compactBusy 单次反馈）====
// 桥对「已在进行中」的 409 返回 202 {inflight:true}；renderer 走 CompactionStatusService 单例，
// 连点 single-flight，压缩中点击 = 终止；失败/终止 = 重试；only_summary（can_compact=false）才禁用。
describe('压缩状态接线 + 终止/重试 + 防重复点击 (2026-12-10)', () => {
  it('MessageMenubar 接 CompactionStatusService（useCompactionStatus / start / cancel）', () => {
    expect(menubarSource).toContain('useCompactionStatus')
    expect(menubarSource).toContain('compactionStatusStore.start')
    expect(menubarSource).toContain('compactionStatusStore.cancel')
    expect(menubarSource).toContain('compaction.actions.retry')
    expect(menubarSource).toContain('messageMenubar.eureka.compactInProgress')
  })

  it('compact 菜单项按状态禁用（only_summary）且仍接 handleCompact', () => {
    expect(menubarSource).toContain('isCompactItemDisabled(compactionStatus)')
    expect(menubarSource).toContain('disabled: !eurekaCapabilityEnabled || compactDisabled')
    expect(menubarSource).toContain('onClick: () => void handleCompact()')
  })

  it('callEurekaCapability 对 202 返回 ok=true 且 data.inflight 透传', async () => {
    const inflight = { ok: true, inflight: true, capability: 'compact', session_id: 'ses_x' }
    const fetchImpl = vi.fn(async () => ({
      ok: true,
      status: 202,
      json: async () => inflight
    })) as unknown as typeof fetch

    const result = await callEurekaCapability('http://127.0.0.1:8770', 'compact', 'ses_x', {}, fetchImpl)

    expect(result.ok).toBe(true)
    expect(result.status).toBe(202)
    expect((result.data as { inflight?: boolean } | undefined)?.inflight).toBe(true)
  })
})

// ==== AM 用户消息撤回（W3 渲染层）====
// 语义 =「撤回该用户消息及其后全部」。user-only 内联撤销按钮；点击 → confirm → rewind；
// 成功后按 cherry id 刷新历史；桥端点 POST /api/session/:sid/rewind {request_id, before_message_id}。
type RewindFetchCall = { url: string; init?: RequestInit }

const makeRewindFetch = (
  handler: (call: RewindFetchCall) => Promise<{ ok: boolean; status: number; json?: () => Promise<unknown> }>
) => {
  const calls: RewindFetchCall[] = []
  const impl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const call = { url: String(input), init }
    calls.push(call)
    return handler(call)
  })
  return { fetchImpl: impl as unknown as typeof fetch, calls }
}

describe('AM user-undo 注册（session scope only）', () => {
  it('Session scope 按钮集含 user-undo，Chat/default 不含（只加 Session）', () => {
    expect(SESSION_MESSAGE_MENUBAR_BUTTON_IDS).toContain('user-undo')
    expect(DEFAULT_MESSAGE_MENUBAR_BUTTON_IDS).not.toContain('user-undo')
  })

  it('MessageMenubar 内联撤销机判锚存在', () => {
    expect(menubarSource).toContain('data-eureka-undo="inline"')
    expect(menubarSource).toContain('data-eureka-undo-scope="turn"')
  })

  it('接线 useUrslUndoActions.rewind + toKernelMessageId（不自造后端）', () => {
    expect(menubarSource).toContain('urslActions.rewind')
    expect(menubarSource).toContain('toKernelMessageId(message.id)')
  })
})

describe('AM callUrslRewind（桥端点 POST 形状）', () => {
  it('POST /api/session/<ses>/rewind，body 含 request_id + before_message_id，解析收据', async () => {
    const receipt = { v: 'eureka.undo.receipt/1', verdict: 'complete', status: 'ok', receipt_id: 'r1' }
    const { fetchImpl, calls } = makeRewindFetch(async () => ({ ok: true, status: 200, json: async () => receipt }))
    const result = await callUrslRewind('http://127.0.0.1:8770', 'ses_abc', 'msg_1', fetchImpl)

    expect(calls).toHaveLength(1)
    expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_abc/rewind')
    expect(calls[0].init?.method).toBe('POST')
    const body = JSON.parse(String(calls[0].init?.body))
    expect(body.before_message_id).toBe('msg_1')
    expect(typeof body.request_id).toBe('string')
    expect(result.ok).toBe(true)
    expect(result.view?.verdict).toBe('complete')
  })

  it('blocked 200 → 解析为 UrslBlockedView', async () => {
    const blocked = { v: 'eureka.undo.blocked/1', reason: 'no_safe_checkpoint', request_id: 'r1' }
    const { fetchImpl } = makeRewindFetch(async () => ({ ok: true, status: 200, json: async () => blocked }))
    const result = await callUrslRewind('http://127.0.0.1:8770', 'ses_abc', 'msg_1', fetchImpl)
    expect(result.ok).toBe(true)
    expect(result.blocked?.reason).toBe('no_safe_checkpoint')
  })

  it('无 base → no_bridge 且不发请求', async () => {
    const { fetchImpl, calls } = makeRewindFetch(async () => ({ ok: true, status: 200, json: async () => ({}) }))
    const result = await callUrslRewind('', 'ses_abc', 'msg_1', fetchImpl)
    expect(result.error).toBe('no_bridge')
    expect(calls).toHaveLength(0)
  })

  it('RED counterfactual：无桥时若仍发请求则断言失败（区分力证明）', async () => {
    if (!RED) return
    const { fetchImpl, calls } = makeRewindFetch(async () => ({ ok: true, status: 200, json: async () => ({}) }))
    await callUrslRewind('', 'ses_abc', 'msg_1', fetchImpl)
    expect(calls.length).toBeGreaterThan(0)
  })
})

describe('AM rewind 历史刷新（cherry id 解析 + 刷新接线）', () => {
  it('agent-session topic → cherry sessionId；普通 topic → null', () => {
    expect(resolveAgentCherrySessionIdFromTopic('agent-session:cherry123')).toBe('cherry123')
    expect(resolveAgentCherrySessionIdFromTopic('topic-home')).toBeNull()
    expect(resolveAgentCherrySessionIdFromTopic(undefined)).toBeNull()
  })

  it('useUrslUndoActions 成功后按 cherry id 刷新（clearSessionDirty + loadAgentSessionMessagesThunk）', () => {
    expect(opsSource).toContain('/rewind')
    expect(opsSource).toContain('before_message_id')
    expect(opsSource).toContain('clearSessionDirty')
    expect(opsSource).toContain('loadAgentSessionMessagesThunk')
    expect(opsSource).toContain('extractAgentSessionIdFromTopicId')
  })
})

// W 叶 W3（2026-12-14）：Eureka 会话消息级删除走会话硬删——隐藏单条/组删除按钮。
describe('W 叶 W3：Eureka 会话隐藏消息级删除按钮', () => {
  it('MessageMenubar 单条 delete renderer 在 eureka 下早期 return null', () => {
    expect(menubarSource).toContain('delete: ({')
    expect(menubarSource).toContain('if (eurekaCapabilityEnabled) {')
    expect(menubarSource).toMatch(/if \(eurekaCapabilityEnabled\) \{\s*return null\s*\}/)
  })

  it('MessageGroupMenuBar 组删除按钮在 eureka 下条件不渲染', () => {
    expect(groupMenubarSource).toContain('eurekaCapabilityEnabled')
    expect(groupMenubarSource).toMatch(/\{!eurekaCapabilityEnabled && \(\s*<Button[\s\S]*?handleDeleteGroup/)
  })
})
