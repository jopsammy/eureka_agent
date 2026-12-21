import { readFileSync } from 'node:fs'
import {
  COMPACTION_POLL_INTERVAL_MS,
  compactionCancelPath,
  createCompactionStatusStore,
  isCompactItemDisabled,
  isCompacting,
  normalizeCompactionOperation,
  normalizeCompactionStatus
} from '@renderer/services/CompactionStatusService'
import { describe, expect, it, vi } from 'vitest'

// 纯逻辑（jsdom renderer project）：压缩状态服务契约 + 单飞 + 终止/重试 + only_summary 禁用。
// 红先证（反事实）：COMPACTION_STATUS_RED=1 时启用反事实断言（期望失败），正向跑不启用。
const RED = typeof process !== 'undefined' && process.env?.COMPACTION_STATUS_RED === '1'

const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8')

type FetchCall = { url: string; init?: RequestInit; method: string }

const jsonResponse = (status: number, body: unknown) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body
})

const opCompacting = {
  operation_id: 'op_1',
  state: 'compacting',
  phase: 'generating',
  started_at_ms: 1000,
  updated_at_ms: 1000,
  can_cancel: true,
  initiator: 'human'
}

interface Rig {
  store: ReturnType<typeof createCompactionStatusStore>
  calls: FetchCall[]
  timers: { fn: () => void; ms: number; cleared: boolean }[]
}

const createRig = (handler: (call: FetchCall) => Promise<ReturnType<typeof jsonResponse>>): Rig => {
  const calls: FetchCall[] = []
  const timers: { fn: () => void; ms: number; cleared: boolean }[] = []
  const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const call: FetchCall = { url: String(input), init, method: init?.method ?? 'GET' }
    calls.push(call)
    return handler(call)
  }) as unknown as typeof fetch
  const store = createCompactionStatusStore({
    getBaseUrl: () => 'http://127.0.0.1:8770',
    fetchImpl,
    setTimeoutImpl: (fn, ms) => {
      timers.push({ fn, ms, cleared: false })
      return timers.length as unknown as ReturnType<typeof setTimeout>
    },
    clearTimeoutImpl: (handle) => {
      const index = (handle as unknown as number) - 1
      if (timers[index]) timers[index].cleared = true
    }
  })
  return { store, calls, timers }
}

describe('CompactionStatusService 归一', () => {
  it('GET 状态归一 + can_compact=false 触发禁用（回滚不受影响由菜单项独立接线）', () => {
    const status = normalizeCompactionStatus({
      ok: true,
      operation: null,
      can_compact: false,
      block_reason: 'only_summary',
      has_applied_compaction: true,
      has_new_content: false
    })
    expect(status?.can_compact).toBe(false)
    expect(status?.block_reason).toBe('only_summary')
    expect(isCompactItemDisabled(status)).toBe(true)

    const menubar = read('../../pages/home/Messages/MessageMenubar.tsx')
    // 回滚项禁用只由 bridge base 决定，与本压缩状态解耦（不随 only_summary 禁用回退/撤销）。
    expect(menubar).toContain("key: 'eureka-revert'")
    expect(menubar).toContain('disabled: !eurekaCapabilityEnabled,')
  })

  it('未知 state 归 failed（不得静默当通过）；缺 operation_id 归 null', () => {
    expect(normalizeCompactionOperation({ operation_id: 'op_x', state: 'weird' })?.state).toBe('failed')
    expect(normalizeCompactionOperation({ state: 'compacting' })).toBeNull()
  })

  it('RED counterfactual：only_summary 若被误判为可压缩，禁用断言必红（区分力证明）', () => {
    if (!RED) return
    const status = normalizeCompactionStatus({
      ok: true,
      operation: null,
      can_compact: false,
      block_reason: 'only_summary',
      has_applied_compaction: true,
      has_new_content: false
    })
    // 反事实：故意断言「不禁用」——正确实现下必失败。
    expect(isCompactItemDisabled(status)).toBe(false)
  })
})

describe('POST summarize 202 → compacting，不当作失败', () => {
  it('202 {inflight,operation} ⇒ state=compacting 且 error=null', async () => {
    const rig = createRig(async (call) =>
      call.url.endsWith('/summarize') ? jsonResponse(202, { ok: true, inflight: false, operation: opCompacting }) : jsonResponse(200, {})
    )
    const result = await rig.store.start('ses_1')
    expect(result.ok).toBe(true)
    expect(result.kind).toBe('started')
    const snapshot = rig.store.getSnapshot('ses_1')
    expect(snapshot?.operation?.state).toBe('compacting')
    expect(snapshot?.operation?.error).toBeNull()
    expect(isCompacting(snapshot)).toBe(true)
  })

  it('compacting 时按 1.5s 调度轮询（受观测短周期口径约束）', async () => {
    const rig = createRig(async (call) =>
      call.url.endsWith('/summarize') ? jsonResponse(202, { ok: true, inflight: false, operation: opCompacting }) : jsonResponse(200, {})
    )
    await rig.store.start('ses_1')
    expect(rig.timers.some((timer) => timer.ms === COMPACTION_POLL_INTERVAL_MS && !timer.cleared)).toBe(true)
  })
})

describe('连点 single-flight：只有一次 POST', () => {
  it('并发两次 start ⇒ 仅一个 summarize 请求，第二次 join', async () => {
    let release: () => void = () => {}
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    const rig = createRig(async (call) => {
      if (call.url.endsWith('/summarize')) {
        await gate
        return jsonResponse(202, { ok: true, inflight: false, operation: opCompacting })
      }
      return jsonResponse(200, {})
    })

    const first = rig.store.start('ses_1')
    const second = rig.store.start('ses_1')
    // 同步阶段：fetch 已发起一次，第二次未新发。
    expect(rig.calls.filter((call) => call.url.endsWith('/summarize'))).toHaveLength(1)

    release()
    const [a, b] = await Promise.all([first, second])
    expect(a.ok).toBe(true)
    expect(b.ok).toBe(true)
    expect(rig.calls.filter((call) => call.url.endsWith('/summarize'))).toHaveLength(1)
  })
})

describe('失败 → 重试再次 POST', () => {
  it('500 ⇒ state=failed（error 保留）；retry ⇒ 新 POST 并回到 compacting', async () => {
    let mode: 'fail' | 'ok' = 'fail'
    const rig = createRig(async (call) => {
      if (call.url.endsWith('/summarize')) {
        return mode === 'fail'
          ? jsonResponse(500, { ok: false, error: 'model_timeout' })
          : jsonResponse(202, { ok: true, inflight: false, operation: opCompacting })
      }
      return jsonResponse(200, {})
    })

    const failed = await rig.store.start('ses_1')
    expect(failed.ok).toBe(false)
    const afterFail = rig.store.getSnapshot('ses_1')
    expect(afterFail?.operation?.state).toBe('failed')
    expect(afterFail?.operation?.error).toBe('model_timeout')

    mode = 'ok'
    const retried = await rig.store.retry('ses_1')
    expect(retried.ok).toBe(true)
    expect(rig.store.getSnapshot('ses_1')?.operation?.state).toBe('compacting')
    expect(rig.calls.filter((call) => call.url.endsWith('/summarize'))).toHaveLength(2)
  })
})

describe('终止：cancel 端点 + 状态转 cancelled', () => {
  it('cancel 携带 operation_id；POST 202 后刷新为 cancelled', async () => {
    const rig = createRig(async (call) => {
      if (call.url.endsWith('/summarize')) {
        return jsonResponse(202, { ok: true, inflight: false, operation: opCompacting })
      }
      if (call.url.endsWith('/compaction/cancel')) {
        return jsonResponse(202, { ok: true })
      }
      // GET /compaction
      return jsonResponse(200, {
        ok: true,
        operation: { ...opCompacting, state: 'cancelled', can_cancel: false },
        can_compact: false,
        block_reason: null,
        has_applied_compaction: false,
        has_new_content: true
      })
    })

    await rig.store.start('ses_1')
    const result = await rig.store.cancel('ses_1', 'op_1')
    expect(result.ok).toBe(true)

    const cancelCall = rig.calls.find((call) => call.url.endsWith(compactionCancelPath('ses_1')))
    expect(cancelCall?.method).toBe('POST')
    expect(JSON.parse(String(cancelCall?.init?.body)).operation_id).toBe('op_1')
    expect(rig.store.getSnapshot('ses_1')?.operation?.state).toBe('cancelled')
  })
})

describe('成功：摘要与边界可取', () => {
  it('GET succeeded ⇒ upto_seq=42 / summary 可见', async () => {
    const rig = createRig(async () =>
      jsonResponse(200, {
        ok: true,
        operation: { ...opCompacting, state: 'succeeded', can_cancel: false, upto_seq: 42, summary: 'SUMMARY_TEXT' },
        can_compact: true,
        block_reason: null,
        has_applied_compaction: true,
        has_new_content: false
      })
    )
    await rig.store.refresh('ses_1')
    const snapshot = rig.store.getSnapshot('ses_1')
    expect(snapshot?.operation?.state).toBe('succeeded')
    expect(snapshot?.operation?.upto_seq).toBe(42)
    expect(snapshot?.operation?.summary).toBe('SUMMARY_TEXT')
    expect(isCompactItemDisabled(snapshot)).toBe(false)
  })
})

describe('模式无分支：只传 initiator，不按 mode 分支', () => {
  it('summarize 请求体仅 initiator=human；服务/横幅源码无模式分支', async () => {
    const rig = createRig(async (call) =>
      call.url.endsWith('/summarize') ? jsonResponse(202, { ok: true, inflight: false, operation: opCompacting }) : jsonResponse(200, {})
    )
    await rig.store.start('ses_1')
    const summarize = rig.calls.find((call) => call.url.endsWith('/summarize'))
    expect(JSON.parse(String(summarize?.init?.body))).toEqual({ initiator: 'human' })

    const serviceSource = read('../CompactionStatusService.ts')
    const bannerSource = read('../../pages/home/Messages/CompactionStatusBanner.tsx')
    for (const source of [serviceSource, bannerSource]) {
      expect(source).not.toMatch(/\bmode\s*===|permissionMode|'sophist'|'madman'|'sage'/)
    }
  })
})
