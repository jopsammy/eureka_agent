import { readFileSync } from 'node:fs'

import * as ops from '@renderer/hooks/useMessageOperations'
import * as fork from '@renderer/utils/forkAccessibility'
import { describe, expect, it } from 'vitest'

/**
 * Fork 可用性加固（2026-12-11 叶 G · GUI）。
 *
 * 覆盖用户裁决：
 *  - 摘要块 fork（data-eureka-fork-source="compaction-boundary" + operation_id）；
 *  - 首条消息禁用 / 未同步禁用（isForkTargetDisabled）；
 *  - 默认 fork 幂等 + 「再次分叉」新 nonce（request id 与 idempotency key 同源）；
 *  - 桥错误 message 透传（extractBridgeErrorMessage）；
 *  - 无 boundary 时顶部渲染摘要块（不与边界插槽重复）。
 *
 * 纯逻辑 / 静态扫描 → renderer project（jsdom 纯逻辑例外，AGENTS §4.8）。
 */

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')

// 以命名空间动态取用，使「函数不存在」表现为可定位的断言失败（而非整文件 collect 失败），
// 让 RED 阶段能同时看到静态扫描与纯函数的每一条失败。
const anyOps = ops as unknown as Record<string, any>
const anyFork = fork as unknown as Record<string, any>

const blockSource = read('../CompactionBoundaryBlock.tsx')
const menubarSource = read('../MessageMenubar.tsx')
const agentSessionSource = read('../../../agents/components/AgentSessionMessages.tsx')
const opsSource = read('../../../../hooks/useMessageOperations.ts')
const forkSource = read('../../../../utils/forkAccessibility.ts')

describe('摘要块 fork 入口（CompactionBoundaryBlock）', () => {
  it('存在 compaction-boundary fork 机判锚并调用 eurekaActions.fork(operation.operation_id)', () => {
    expect(blockSource).toContain('data-eureka-fork-source="compaction-boundary"')
    expect(blockSource).toMatch(/eurekaActions\.fork\(\s*operation\.operation_id/)
  })

  it('摘要块 fork 走「再次分叉」时使用 nonce（显式新建）', () => {
    expect(blockSource).toContain('newForkNonce')
    expect(blockSource).toMatch(/handleFork\(\s*\{\s*nonce/)
  })
})

describe('isForkTargetDisabled（首条 / 未同步禁用，普通消息可用）', () => {
  it('函数存在', () => {
    expect(typeof anyFork.isForkTargetDisabled).toBe('function')
  })

  it('首条消息（无更早可复制历史）禁用，即使内核 id 已同步', () => {
    const fn = anyFork.isForkTargetDisabled as (a: unknown) => boolean
    expect(fn({ kernelId: 'msg_abc', isFirstMessage: true })).toBe(true)
  })

  it('未同步（本地 uuid / 非 msg / 非 cmp）禁用', () => {
    const fn = anyFork.isForkTargetDisabled as (a: unknown) => boolean
    expect(fn({ kernelId: 'a1b2c3-local-uuid', isFirstMessage: false })).toBe(true)
    expect(fn({ kernelId: 'round_msg_x', isFirstMessage: false })).toBe(true)
  })

  it('普通消息（非首条 + 已同步 msg）可用', () => {
    const fn = anyFork.isForkTargetDisabled as (a: unknown) => boolean
    expect(fn({ kernelId: 'msg_abc', isFirstMessage: false })).toBe(false)
  })

  it('摘要目标 cmp_ 视为已同步（可 fork）', () => {
    const fn = anyFork.isForkTargetDisabled as (a: unknown) => boolean
    expect(fn({ kernelId: 'cmp_operation_1', isFirstMessage: false })).toBe(false)
  })
})

describe('默认幂等 + 再次分叉 nonce（request id 与 idempotency key 同源）', () => {
  it('默认 request id 确定（同消息同 id）', () => {
    const fn = anyOps.eurekaForkRequestId as (id: string, nonce?: string) => string
    expect(fn('msg_1')).toBe('ui-msg_1')
    expect(fn('msg_1')).toBe(fn('msg_1'))
  })

  it('带 nonce 的 request id 与默认不同（新 child）', () => {
    const fn = anyOps.eurekaForkRequestId as (id: string, nonce?: string) => string
    expect(fn('msg_1', 'n1')).not.toBe(fn('msg_1'))
    expect(fn('msg_1', 'n1')).not.toBe(fn('msg_1', 'n2'))
  })

  it('idempotency key 随 nonce 变化，且尾段 = 同源 request id（canonical 同源）', () => {
    const reqId = anyOps.eurekaForkRequestId as (id: string, nonce?: string) => string
    const keyFn = anyOps.eurekaForkIdempotencyKey as (sid: string, id: string, nonce?: string) => string
    const base = keyFn('ses_1', 'msg_1')
    const withNonce = keyFn('ses_1', 'msg_1', 'n1')
    expect(withNonce).not.toBe(base)
    expect(withNonce).toBe(`cap.fork:ses_1:msg_1:${reqId('msg_1', 'n1')}`)
    expect(base).toBe(`cap.fork:ses_1:msg_1:${reqId('msg_1')}`)
  })

  it('callEurekaCapability 将显式 requestId 同步写入两个头（request-id 与 idempotency key 同源）', async () => {
    const callFn = anyOps.callEurekaCapability as (
      base: string,
      cap: string,
      sid: string,
      target: unknown,
      fetchImpl: unknown
    ) => Promise<unknown>
    const calls: Array<{ url: string; init?: RequestInit }> = []
    const fetchImpl = (async (input: string | URL | Request, init?: RequestInit) => {
      calls.push({ url: String(input), init })
      return { ok: true, status: 201, json: async () => ({ data: { id: 'ses_child' } }) }
    }) as unknown as typeof fetch

    await callFn('http://127.0.0.1:8770', 'fork', 'ses_1', { messageId: 'msg_1', requestId: 'ui-msg_1-n1' }, fetchImpl)
    expect(calls).toHaveLength(1)
    const headers = calls[0].init?.headers as Record<string, string>
    expect(headers['X-Eureka-Request-Id']).toBe('ui-msg_1-n1')
    expect(headers['X-Eureka-Idempotency-Key']).toBe('cap.fork:ses_1:msg_1:ui-msg_1-n1')
  })

  it('newForkNonce 产生非空且互不相同的 nonce', () => {
    const fn = anyFork.newForkNonce as () => string
    const a = fn()
    const b = fn()
    expect(typeof a).toBe('string')
    expect(a.length).toBeGreaterThan(0)
    expect(a).not.toBe(b)
  })
})

describe('extractBridgeErrorMessage（错误透传，失败回退由调用方给通用文案）', () => {
  it('兼容 { error: { message } }', () => {
    const fn = anyFork.extractBridgeErrorMessage as (d: unknown) => string | null
    expect(fn({ error: { message: 'fork target has no copyable history' } })).toBe(
      'fork target has no copyable history'
    )
  })

  it('兼容 { message }', () => {
    const fn = anyFork.extractBridgeErrorMessage as (d: unknown) => string | null
    expect(fn({ message: 'parent busy' })).toBe('parent busy')
  })

  it('兼容嵌套 data.error.message', () => {
    const fn = anyFork.extractBridgeErrorMessage as (d: unknown) => string | null
    expect(fn({ data: { error: { message: 'compaction in progress' } } })).toBe('compaction in progress')
  })

  it('兼容 { error: "字符串" } 与 data.error 字符串', () => {
    const fn = anyFork.extractBridgeErrorMessage as (d: unknown) => string | null
    expect(fn({ error: 'boom' })).toBe('boom')
    expect(fn({ data: { error: 'nested boom' } })).toBe('nested boom')
  })

  it('空 / 非法 / 非对象 → null（调用方回退通用文案）', () => {
    const fn = anyFork.extractBridgeErrorMessage as (d: unknown) => string | null
    expect(fn(null)).toBeNull()
    expect(fn(undefined)).toBeNull()
    expect(fn('oops')).toBeNull()
    expect(fn({})).toBeNull()
    expect(fn({ error: { code: 500 } })).toBeNull()
  })
})

describe('无 boundary message 时顶部渲染摘要块（不重复两份）', () => {
  it('AgentSessionMessages 在 succeededCompaction 且无 boundary group 时渲染摘要块', () => {
    // 顶部兜底：有成功压缩但找不到边界 group key ⇒ 顶部渲染。
    expect(agentSessionSource).toMatch(/succeededCompaction\s*&&\s*!compactionBoundaryGroupKey/)
    // 无 boundary 时才顶部渲染 ⇒ 不与边界插槽重复两份。
    expect(agentSessionSource).toMatch(/key === compactionBoundaryGroupKey && succeededCompaction/)
  })

  it('贴出摘要块时透传 topicId（供桥 session 解析与 fork）', () => {
    expect(agentSessionSource).toMatch(/<CompactionBoundaryBlock\s+operation=\{succeededCompaction\}\s+topicId=\{sessionTopicId\}/)
  })
})

describe('MessageMenubar fork 入口（默认 full + 再次分叉 + 错误透传；exclusive 不暴露）', () => {
  it('默认 fork = full（forkFull）；菜单不再暴露 exclusive fork(message.id)', () => {
    expect(menubarSource).toContain('eurekaActions.forkFull')
    expect(menubarSource).not.toContain('eurekaActions.fork(message.id)')
  })

  it('接入 newForkNonce / runForkWithToast（isForkTargetDisabled 不再用于菜单）', () => {
    expect(menubarSource).toContain('newForkNonce')
    expect(menubarSource).toContain('runForkWithToast')
    expect(menubarSource).not.toContain('isForkTargetDisabled')
  })

  it('新增「再次分叉」机判锚 data-eureka-fork-mode="again"', () => {
    expect(menubarSource).toContain('data-eureka-fork-mode="again"')
  })

  it('纯逻辑 helper 落在独立轻量模块 forkAccessibility（不拖入 useMessageOperations mock 面）', () => {
    expect(forkSource).toContain('export function extractBridgeErrorMessage')
    expect(forkSource).toContain('export function isForkTargetDisabled')
    expect(forkSource).toContain('export function newForkNonce')
    expect(forkSource).toContain('export function resolveForkFeedback')
  })

  it('桥调用能力仍在 useMessageOperations（request id / idempotency key / callEurekaCapability）', () => {
    expect(opsSource).toContain('export function eurekaForkRequestId')
    expect(opsSource).toContain('export function eurekaForkIdempotencyKey')
    expect(opsSource).toContain('export async function callEurekaCapability')
  })
})
