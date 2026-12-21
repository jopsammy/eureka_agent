/**
 * 门控状态源「不可达」语义分流测试（D-2 修复，2026-09-14）
 *
 * 变更文档：.trae/documents/20260914_模块0_修复门控状态源误判永久锁.md
 * 先红用途：修复前本文件用于证明「ok:false（内核明确答『无此会话』）被误判为不可达
 * → 整个状态源 fail-closed → 面板编辑永久锁」这一真实缺陷。
 * 修复后用途：永久回归资产——「明确否定」与「无证据（unknown/超时/异常）」两态不得再混同。
 */
import { describe, expect, it, vi } from 'vitest'

import { createSessionRegistryGateSource } from '../gateState'
import type { SessionRegistryGateDeps } from '../gateState'

type GateRows = Awaited<ReturnType<SessionRegistryGateDeps['loadGateSessions']>>

/** 构造 N 条治理子会话登记行（现场形态：历史残留子会话只增不减）。 */
function buildChildRows(count: number): GateRows {
  return Array.from({ length: count }, (_, i) => ({
    id: `cherry-child-${i}`,
    name: 'GN-004',
    agent_session_id: `kernel-child-${i}`,
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }))
}

function buildDeps(rows: GateRows, queryChildStatus: SessionRegistryGateDeps['queryChildStatus']) {
  const queryMock = vi.fn(queryChildStatus)
  const deps: SessionRegistryGateDeps = {
    loadGateSessions: () => Promise.resolve(rows),
    listActiveKernelSessions: () => [],
    queryChildStatus: queryMock
  }
  return { deps, queryMock }
}

/** 明确否定形态：内核/桥接答**无此记录**（NOT_FOUND）。本机实测 53 条中 51 条如此。 */
const notFoundQuery: SessionRegistryGateDeps['queryChildStatus'] = () =>
  Promise.resolve({ ok: false, error: { code: 'NOT_FOUND', message: '未找到子会话对应的上交记录' } })
/** OV-1 补修：桥接不可达形态（**无证据** → 必须 fail-closed，不得被误判终态）。 */
const kernelUnreachableQuery: SessionRegistryGateDeps['queryChildStatus'] = () =>
  Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE', message: 'U0 桥接不可达' } })
/** OV-1 补修：桥接**答 unknown** 形态（**无证据** → 必须 fail-closed）。 */
const statusUnknownQuery: SessionRegistryGateDeps['queryChildStatus'] = () =>
  Promise.resolve({ ok: false, error: { code: 'STATUS_UNKNOWN', message: '桥接答 unknown' } })
/** OV-1 补修：error.code 缺失形态（契约漂移 → 缺省保守 fail-closed）。 */
const noCodeQuery: SessionRegistryGateDeps['queryChildStatus'] = () => Promise.resolve({ ok: false })
/** 内核「答不知道」形态（R-02：无证据，仍须 fail-closed）。 */
const unknownQuery: SessionRegistryGateDeps['queryChildStatus'] = () =>
  Promise.resolve({ ok: true, status: 'unknown' })
/** 悬挂形态（桥死/无应答，靠门控侧 1s race 截断）。 */
const hangingQuery: SessionRegistryGateDeps['queryChildStatus'] = () => new Promise(() => undefined)

describe('D-2：ok:false（内核明确答「无此会话」）不得判为不可达', () => {
  it('全部子会话 ok:false（NOT_FOUND）→ 状态源 available（不再全局锁），且该行不入快照', async () => {
    const { deps } = buildDeps(buildChildRows(3), notFoundQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(true)
    expect(snap.available ? snap.sessions : []).toHaveLength(0)
  })

  it('ok:false 入终态备忘 → 二次求值零新增网络查询（RC-3 终态单调真理口径）', async () => {
    const { deps, queryMock } = buildDeps(buildChildRows(3), notFoundQuery)
    const src = createSessionRegistryGateSource(deps)
    await src()
    const afterFirst = queryMock.mock.calls.length
    await src()
    expect(queryMock.mock.calls.length).toBe(afterFirst)
  })

  it('R-02 不回归：status=unknown 仍 fail-closed', async () => {
    const { deps } = buildDeps(buildChildRows(2), unknownQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })

  it('R-02 不回归：悬挂/超时仍 fail-closed', async () => {
    const { deps } = buildDeps(buildChildRows(1), hangingQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  }, 20_000)

  it('混合：ok:false + unknown → 仍 fail-closed（真不可达优先，不被明确否定掩盖）', async () => {
    const query: SessionRegistryGateDeps['queryChildStatus'] = (id) =>
      id === 'kernel-child-0'
        ? Promise.resolve({ ok: false })
        : Promise.resolve({ ok: true, status: 'unknown' })
    const { deps } = buildDeps(buildChildRows(2), query)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })

  // -------------------------------------------------------------------------
  // OV-1 补修（2026-09-14，GN-004 警示放行后）：ok:false **必须按 error.code 分流**。
  // 首版把全部 ok:false 判终态 → 桥接不可达/unknown 也被判终态 = fail-open（编辑特权被绕过）。
  // -------------------------------------------------------------------------
  it('OV-1：桥接不可达（KERNEL_UNREACHABLE）→ 仍 fail-closed（保守锁）', async () => {
    const { deps } = buildDeps(buildChildRows(2), kernelUnreachableQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })

  it('OV-1：桥接答 unknown（STATUS_UNKNOWN）→ 仍 fail-closed（保守锁）', async () => {
    const { deps } = buildDeps(buildChildRows(2), statusUnknownQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })

  it('OV-1：error.code 缺失 → 缺省安全方向 fail-closed（防契约漂移）', async () => {
    const { deps } = buildDeps(buildChildRows(2), noCodeQuery)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })

  it('OV-1：混合 NOT_FOUND + KERNEL_UNREACHABLE → fail-closed（无证据优先，不被明确否定掩盖）', async () => {
    const query: SessionRegistryGateDeps['queryChildStatus'] = (id) =>
      id === 'kernel-child-0'
        ? Promise.resolve({ ok: false, error: { code: 'NOT_FOUND', message: 'x' } })
        : Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE', message: 'y' } })
    const { deps } = buildDeps(buildChildRows(2), query)
    const snap = await createSessionRegistryGateSource(deps)()
    expect(snap.available).toBe(false)
  })
})
