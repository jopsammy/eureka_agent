import { readFileSync } from 'node:fs'

import * as ops from '@renderer/hooks/useMessageOperations'
import { describe, expect, it } from 'vitest'

/**
 * 2026-12-11（叶 G）：legacy applied compaction（operation_id=null）摘要块可 fork。
 *
 * live 事实：GET /compaction 对 legacy 会话返回 state=succeeded / summary 非空 / operation_id=null；
 * 对同一父会话直接 POST /fork {}（无 messageID）实测 201，子会话得到合成 session.compaction。
 * ⇒ 摘要块无 operation_id 时应走 full fork（body {}）。
 *
 * bridge 约束（只读核对，不可改）：canonical 键 = cap.fork:<sid>:<target>:<request_id>，
 * 且模块3 `capability_keys._segment` **禁止 request_id 含冒号**（"不得包含 ':'"）。
 * 故 full request id 使用 bridge-safe `-` 分隔，仍保证默认确定性 / nonce 新 id / 两 header 同源。
 */

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')
const anyOps = ops as unknown as Record<string, any>

const blockSource = read('../CompactionBoundaryBlock.tsx')
const opsSource = read('../../../../hooks/useMessageOperations.ts')

describe('摘要块 canFork 不再依赖 operation_id（legacy 可 fork）', () => {
  it('canFork 只要求 bridgeBaseURL + topicId', () => {
    expect(blockSource).not.toMatch(/canFork\s*=[^\n]*operation\.operation_id/)
    expect(blockSource).toMatch(/canFork\s*=\s*Boolean\(bridgeBaseURL\)\s*&&\s*Boolean\(topicId\)/)
  })

  it('无 operation_id 走 forkFull，有则走 fork(operation_id)', () => {
    expect(blockSource).toContain('eurekaActions.forkFull')
    expect(blockSource).toMatch(/eurekaActions\.fork\(\s*operation\.operation_id/)
  })
})

describe('forkFull request id / idempotency key（同源 + bridge-safe 无冒号）', () => {
  it('eurekaForkFullRequestId 存在', () => {
    expect(typeof anyOps.eurekaForkFullRequestId).toBe('function')
  })

  it('默认 full request id 确定且不含冒号（bridge _segment 禁冒号）', () => {
    const fn = anyOps.eurekaForkFullRequestId as (sid: string, nonce?: string) => string
    const r = fn('ses_1')
    expect(r).toBe(fn('ses_1'))
    expect(r).not.toContain(':')
  })

  it('again nonce → 新 request id（且互不相同）', () => {
    const fn = anyOps.eurekaForkFullRequestId as (sid: string, nonce?: string) => string
    expect(fn('ses_1', 'n1')).not.toBe(fn('ses_1'))
    expect(fn('ses_1', 'n1')).not.toBe(fn('ses_1', 'n2'))
    expect(fn('ses_1', 'n1')).not.toContain(':')
  })

  it('idempotency key 尾段 = 同源 request id，且 target 段 = session（与 bridge _targets_for 一致）', () => {
    const rid = anyOps.eurekaForkFullRequestId as (sid: string, nonce?: string) => string
    const keyFn = anyOps.eurekaForkFullIdempotencyKey as (sid: string, requestId: string) => string
    expect(keyFn('ses_1', rid('ses_1'))).toBe(`cap.fork:ses_1:session:${rid('ses_1')}`)
    expect(keyFn('ses_1', rid('ses_1', 'n1'))).toBe(`cap.fork:ses_1:session:${rid('ses_1', 'n1')}`)
  })
})

type FetchCall = { url: string; init?: RequestInit }
const makeFetch = () => {
  const calls: FetchCall[] = []
  const impl = (async (input: string | URL | Request, init?: RequestInit) => {
    calls.push({ url: String(input), init })
    return { ok: true, status: 201, json: async () => ({ data: { id: 'ses_child' } }) }
  }) as unknown as typeof fetch
  return { impl, calls }
}

describe('callEurekaCapability full fork（body {}，无 messageID；两 header 同源）', () => {
  it('full=true → POST /fork，body={}，request-id 与 idempotency key 同源', async () => {
    const call = anyOps.callEurekaCapability as (
      base: string,
      cap: string,
      sid: string,
      target: unknown,
      fetchImpl: unknown
    ) => Promise<unknown>
    const { impl, calls } = makeFetch()
    await call('http://127.0.0.1:8770', 'fork', 'ses_1', { full: true }, impl)

    expect(calls).toHaveLength(1)
    expect(calls[0].url).toBe('http://127.0.0.1:8770/api/session/ses_1/fork')
    const body = JSON.parse(String(calls[0].init?.body))
    expect(body).toEqual({})
    const headers = calls[0].init?.headers as Record<string, string>
    const rid = headers['X-Eureka-Request-Id']
    expect(typeof rid).toBe('string')
    expect(rid).not.toContain(':')
    expect(headers['X-Eureka-Idempotency-Key']).toBe(`cap.fork:ses_1:session:${rid}`)
  })

  it('full=true + 显式 requestId（again nonce）→ 两 header 同源使用该 id', async () => {
    const call = anyOps.callEurekaCapability as (
      base: string,
      cap: string,
      sid: string,
      target: unknown,
      fetchImpl: unknown
    ) => Promise<unknown>
    const ridFn = anyOps.eurekaForkFullRequestId as (sid: string, nonce?: string) => string
    const explicit = ridFn('ses_1', 'nonce-x')
    const { impl, calls } = makeFetch()
    await call('http://127.0.0.1:8770', 'fork', 'ses_1', { full: true, requestId: explicit }, impl)
    const headers = calls[0].init?.headers as Record<string, string>
    expect(headers['X-Eureka-Request-Id']).toBe(explicit)
    expect(headers['X-Eureka-Idempotency-Key']).toBe(`cap.fork:ses_1:session:${explicit}`)
  })

  it('普通 fork 仍必须 messageId（不得被 full 放宽）', () => {
    const capPath = anyOps.capabilityPath as (cap: string, sid: string, target?: unknown) => string
    expect(() => capPath('fork', 'ses_1', {})).toThrow(/messageId/)
    expect(capPath('fork', 'ses_1', { full: true })).toBe('/api/session/ses_1/fork')
  })

  it('普通 fork（messageId）幂等键语义不变', async () => {
    const call = anyOps.callEurekaCapability as (
      base: string,
      cap: string,
      sid: string,
      target: unknown,
      fetchImpl: unknown
    ) => Promise<unknown>
    const { impl, calls } = makeFetch()
    await call('http://127.0.0.1:8770', 'fork', 'ses_1', { messageId: 'msg_1' }, impl)
    const headers = calls[0].init?.headers as Record<string, string>
    expect(headers['X-Eureka-Request-Id']).toBe('ui-msg_1')
    expect(headers['X-Eureka-Idempotency-Key']).toBe('cap.fork:ses_1:msg_1:ui-msg_1')
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ messageID: 'msg_1' })
  })
})

describe('useEurekaCapabilityActions 暴露 forkFull', () => {
  it('源码存在 forkFull 分支（无 messageId → run("fork", { full: true })）', () => {
    expect(opsSource).toContain('forkFull')
    expect(opsSource).toMatch(/full:\s*true/)
  })
})
