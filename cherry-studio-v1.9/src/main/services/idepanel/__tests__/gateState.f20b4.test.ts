/**
 * F20 批4 Track M（2026-10-13）：M-2 门控扫描风暴根治（候选集收窄 + 陈旧行判死 + 单轮并发帽）
 * —— 红先证两跑。
 *
 * 变更档：.trae/documents/20261013_模块0_F20批4主进程修复批.md
 * 根因主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 P1（人类开治理
 * 面板 ⇒ 门控订阅对全表 1582 条未终态子会话行 10s/轮并发真查 ⇒ 桥饱和 437×10053 ⇒ 全链
 * fail-closed 9 分钟；totalCount 1582→342 自然收缩 = 行可判死）+ §五 刀2。
 *
 * 红主断言（修前红）：
 *   R-M2-A：全表含他根子树行（根闲置 + 行超窗无活动）⇒ 扫描集不含该行（现状全表必查 ⇒ 必红）。
 *   R-M2-B：判死行不进快照（不入 sessions——与终态备忘命中行同通道跳过）。
 *   R-M2-C（复活锚）：根转激活 ⇒ 该行回候选被查（证明判死非永久拉黑，语义收窄自愈）。
 *   R-M2-D：单轮残余真查同轮在飞数 ≤ 8（GATE_CHILD_QUERY_CONCURRENCY；现状 Promise.all
 *           无界并发 20 ⇒ 必红）。
 *
 * 手法库：#4 可控时钟（tuning.now 注入——TTL 过期与超窗判据确定性推进）+ #7 变因对照。
 * 观测面：queryChildStatus 调用集（候选集直接证据）+ 快照 sessions（锁定面投影）+
 *   在飞计数器（并发帽波形）。
 * 基线：改前行为快照（全表必查 + 无界并发）+ 期望终态（收窄/判死/复活/有界）。
 * 兼容锚：行缺 updated_at（既有 rc3/kernelBusy 固定件 5 字段形态）⇒ 不判死保持可查（fail-closed）。
 */
import { describe, expect, it, vi } from 'vitest'

import { createSessionRegistryGateSource } from '../gateState'
import type { SessionRegistryGateDeps } from '../gateState'

type GateRows = Awaited<ReturnType<SessionRegistryGateDeps['loadGateSessions']>>

interface Harness {
  rows: GateRows
  activeKernelIds: string[]
  queryMock: ReturnType<typeof vi.fn>
}

/** 可控时钟基点（假想 epoch）；用例内推进。 */
function makeRows(nowMs: number): GateRows {
  const iso = (ageMs: number) => new Date(nowMs - ageMs).toISOString()
  return [
    // 根 A：激活（active turn 在飞）
    { id: 'rootA', name: 'A', agent_session_id: 'ses_rootA', parent_session_id: null, accessible_paths: ['D:/w/a'] },
    // cA1：激活根子树 + 行陈旧（2h 无活动）⇒ 候选（判据 a 命中——收窄只看子树不看行龄）
    {
      id: 'cA1',
      name: 'GN-004',
      agent_session_id: 'kernel-cA1',
      parent_session_id: 'rootA',
      accessible_paths: ['D:/w/a'],
      updated_at: iso(2 * 3_600_000)
    },
    // 根 B：闲置
    { id: 'rootB', name: 'B', agent_session_id: 'ses_rootB', parent_session_id: null, accessible_paths: ['D:/w/b'] },
    // cB1：他根子树（根闲置）+ 行超窗无活动（2h）+ 子不在核 busy ⇒ 判死（本批靶行）
    {
      id: 'cB1',
      name: 'GN-004',
      agent_session_id: 'kernel-cB1',
      parent_session_id: 'rootB',
      accessible_paths: ['D:/w/b'],
      updated_at: iso(2 * 3_600_000)
    },
    // cB2：他根子树但行新鲜（10s 前更新）⇒ 候选（判据 b——近期活动不判死）
    {
      id: 'cB2',
      name: 'Homura',
      agent_session_id: 'kernel-cB2',
      parent_session_id: 'rootB',
      accessible_paths: ['D:/w/b'],
      updated_at: iso(10_000)
    }
  ]
}

function buildHarness(nowMs: number, activeKernelIds: string[] = ['ses_rootA']): Harness {
  const queryMock = vi.fn(async () => ({ ok: true, status: 'running' }))
  return { rows: makeRows(nowMs), activeKernelIds, queryMock }
}

function buildSource(h: Harness, nowMs: number) {
  const deps: SessionRegistryGateDeps = {
    loadGateSessions: () => Promise.resolve(h.rows),
    listActiveKernelSessions: () => h.activeKernelIds,
    queryChildStatus: h.queryMock
  }
  return createSessionRegistryGateSource(deps, { now: () => nowMs })
}

describe('F20 批4 M-2：门控扫描候选集收窄 + 陈旧行判死（R-M2 红先证）', () => {
  it('R-M2-A 红→绿主断言：激活根子树行被查；他根子树超窗行不被查（现状全表必查 ⇒ 必红）', async () => {
    const h = buildHarness(1_000_000)
    const source = buildSource(h, 1_000_000)
    const snapshot = await source()

    expect(snapshot.available).toBe(true)
    expect(h.queryMock).toHaveBeenCalledWith('kernel-cA1')
    expect(h.queryMock).toHaveBeenCalledWith('kernel-cB2')
    // 红锚（修复前）：全表扫描 ⇒ kernel-cB1 也被真查（1582 风暴形态——主档 §三 P1）
    expect(h.queryMock).not.toHaveBeenCalledWith('kernel-cB1')
  })

  it('R-M2-B：判死行不进快照（不入 sessions——锁定面不含已判死行）', async () => {
    const h = buildHarness(1_000_000)
    const source = buildSource(h, 1_000_000)
    const snapshot = await source()
    expect(snapshot.available).toBe(true)
    if (!snapshot.available) return
    const ids = snapshot.sessions.map((s) => s.session_id)
    expect(ids).toContain('cA1')
    expect(ids).toContain('cB2')
    // 红锚（修复前）：cB1 被查得非终态 ⇒ 入快照锁定其根工作区
    expect(ids).not.toContain('cB1')
  })

  it('R-M2-C 复活锚：根转激活 ⇒ 判死行回候选被查（非永久拉黑；语义收窄自愈）', async () => {
    const h = buildHarness(1_000_000)
    const first = buildSource(h, 1_000_000)
    await first()
    expect(h.queryMock).not.toHaveBeenCalledWith('kernel-cB1')

    // 推进可控时钟 > TTL 5s（防 statusCache 折叠混淆「复活重查」证据）+ 根 B 转激活
    h.activeKernelIds = ['ses_rootA', 'ses_rootB']
    const second = buildSource(h, 1_000_000 + 6_000)
    await second()

    expect(h.queryMock).toHaveBeenCalledWith('kernel-cB1')
  })

  it('R-M2-D 并发帽锚：20 条残余真查同轮在飞 ≤ 8（现状 Promise.all 无界 ⇒ 必红）', async () => {
    const nowMs = 1_000_000
    const iso = new Date(nowMs - 3_600_000).toISOString()
    const rows: GateRows = [
      { id: 'rootC', name: 'C', agent_session_id: 'ses_rootC', parent_session_id: null, accessible_paths: ['D:/w/c'] },
      ...Array.from({ length: 20 }, (_, i) => ({
        id: `cC${i}`,
        name: 'GN-004',
        agent_session_id: `kernel-cC${i}`,
        parent_session_id: 'rootC',
        accessible_paths: ['D:/w/c'],
        updated_at: iso
      }))
    ]
    let inFlight = 0
    let maxInFlight = 0
    const queryMock = vi.fn(async () => {
      inFlight += 1
      maxInFlight = Math.max(maxInFlight, inFlight)
      await new Promise((resolve) => setTimeout(resolve, 5))
      inFlight -= 1
      return { ok: true, status: 'running' }
    })
    const deps: SessionRegistryGateDeps = {
      loadGateSessions: () => Promise.resolve(rows),
      listActiveKernelSessions: () => ['ses_rootC'],
      queryChildStatus: queryMock
    }
    const source = createSessionRegistryGateSource(deps, { now: () => nowMs })
    await source()

    expect(queryMock).toHaveBeenCalledTimes(20)
    // 红锚（修复前）：Promise.all 无界并发 ⇒ maxInFlight = 20（桥 worker 池饱和放大器）；
    // 修复后帽 = GATE_CHILD_QUERY_CONCURRENCY（8 = 共享桥 worker 24 × 1/3，变更档 §2.2）
    expect(maxInFlight).toBeLessThanOrEqual(8)
  })

  it('R-M2-E 兼容锚：行缺 updated_at（既有固定件 5 字段形态）⇒ 不判死保持可查（fail-closed）', async () => {
    const h = buildHarness(1_000_000)
    // 剥掉 updated_at ⇒ 无陈旧证据 ⇒ 不得判死（生产行实存该列；此锚钉测试兼容语义）
    h.rows = h.rows.map((r) => {
      const { updated_at: _drop, ...rest } = r as { updated_at?: string }
      return rest
    }) as GateRows
    const source = buildSource(h, 1_000_000)
    await source()
    expect(h.queryMock).toHaveBeenCalledWith('kernel-cB1')
  })
})
