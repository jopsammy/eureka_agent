/**
 * D-B6-F 门控活跃信号核真相派生测试（f13-infra-sweep B6 支线，2026-09-24）。
 *
 * 变更文档：.trae/documents/20260924_模块0_门控活跃信号核真相派生修复.md（先红后绿：
 * 修前红 = 案45 run/await 两轮活测实锤——桥接直驱回合 gate 全路径未锁 + saveFile 写盘
 * 成功；本文件用例以「extra-prop 变量传入 busy dep」形态在修前实现上可跑出红——
 * 旧实现忽略该 dep → busy 会话不入快照）。
 *
 * 覆盖（D-B6-F 修复四判据）：
 * - 桥接直驱 busy（relay 空 + 核 busy 表含 kernelId）→ 快照含 running 会话（红锚）；
 * - busy 查询悬挂（桥死形态）→ 1s race 截断 + 整体 fail-closed（不缓存失败）；
 * - busy 查询抛异常 → 整体 fail-closed（E17.1：绝不 fail-open）；
 * - idle 结果不缓存：两次求值 busy dep 调用计数 = 2（写路径特权操作每次取新鲜真相，
 *   杜绝「idle 缓存窗口内开回合」fail-open 缝）；
 * - deps 缺省（无 busy dep）→ 行为同旧（零调用，既有测试/接线兼容）；
 * - setEmitter（D-B6-E）：无 options 构造实例经 setEmitter 注入后翻转帧送达 emit。
 */
import { describe, expect, it, vi } from 'vitest'

import { GateEvaluator, createSessionRegistryGateSource } from '../gateState'

const ROOT_A = 'D:/work/project-a'

type GateRows = Array<{
  id: string
  name: string
  agent_session_id: string | null
  parent_session_id: string | null
  accessible_paths: string[]
}>

function mainRow(kernelId: string, roots: string[] = [ROOT_A]): GateRows[number] {
  return {
    id: `cherry-main-${kernelId}`,
    name: 'eureka',
    agent_session_id: kernelId,
    parent_session_id: null,
    accessible_paths: roots
  }
}

const okChildQuery = () => Promise.resolve({ ok: true, status: 'execution_succeeded' })

describe('D-B6-F 核真相 busy 腿（桥接直驱回合覆盖）', () => {
  it('红锚：relay 空（桥接直驱不经 invoke）+ 核 busy 表含 kernelId → 快照必须含 running 会话', async () => {
    const busyMock = vi.fn(() => Promise.resolve(['ses_kernel_direct_1']))
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_kernel_direct_1')] as GateRows),
      listActiveKernelSessions: () => [],
      queryChildStatus: okChildQuery,
      listKernelBusySessionIds: busyMock
    }
    const source = createSessionRegistryGateSource(deps)

    const snapshot = await source()
    // 修前红断言：busy 表驱动的主会话回合必须进快照（D-B6-F：saveFile 前置据此锁写路径）
    expect(snapshot).toEqual({
      available: true,
      sessions: [
        { session_id: 'cherry-main-ses_kernel_direct_1', agent: 'eureka', status: 'running', root: ROOT_A }
      ]
    })
  })

  it('relay 活跃（产品 UI 路径）与核 busy 表并集：双源任一即 running（既有 UI 路径零劣化）', async () => {
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_relay_1')] as GateRows),
      listActiveKernelSessions: () => ['ses_relay_1'],
      queryChildStatus: okChildQuery,
      listKernelBusySessionIds: () => Promise.resolve([])
    }
    const source = createSessionRegistryGateSource(deps)

    const snapshot = await source()
    expect(snapshot).toEqual({
      available: true,
      sessions: [
        { session_id: 'cherry-main-ses_relay_1', agent: 'eureka', status: 'running', root: ROOT_A }
      ]
    })
  })

  it('busy 查询悬挂（桥死形态）→ 1s race 截断 + 整体 fail-closed（不缓存失败）', async () => {
    const hanging = vi.fn(() => new Promise<string[]>(() => undefined))
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_hang_1')] as GateRows),
      listActiveKernelSessions: () => [],
      queryChildStatus: okChildQuery,
      listKernelBusySessionIds: hanging
    }
    const source = createSessionRegistryGateSource(deps, { queryTimeoutMs: 60 })

    const t0 = performance.now()
    const snapshot = await source()
    const elapsed = performance.now() - t0
    expect(snapshot).toEqual({ available: false, cause: 'kernel-busy-status-unreachable' })
    // 标定：race 截断上界 = queryTimeoutMs（默认 GATE_QUERY_TIMEOUT_MS=3500ms，F21 R9-2β
    // 重标定——共享桥实测最差 2406ms×1.46；本用例注入 60ms
    // 缩短窗——超时语义同型，RC-3 M7 桥死 ≤1.5s 标定的微缩复刻）
    expect(elapsed).toBeLessThan(500)
  })

  it('busy 查询抛异常 → 整体 fail-closed（E17.1：源异常绝不 fail-open）', async () => {
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_throw_1')] as GateRows),
      listActiveKernelSessions: () => [],
      queryChildStatus: okChildQuery,
      listKernelBusySessionIds: () => Promise.reject(new Error('bridge down'))
    }
    const source = createSessionRegistryGateSource(deps)

    const snapshot = await source()
    expect(snapshot).toEqual({ available: false, cause: 'kernel-busy-status-unreachable' })
  })

  it('idle 结果不缓存：连续两次求值 busy dep 调用计数 = 2（写路径每次新鲜真相）', async () => {
    const busyMock = vi.fn(() => Promise.resolve([]))
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_idle_1')] as GateRows),
      listActiveKernelSessions: () => [],
      queryChildStatus: okChildQuery,
      listKernelBusySessionIds: busyMock
    }
    const source = createSessionRegistryGateSource(deps)

    await source()
    await source()
    expect(busyMock).toHaveBeenCalledTimes(2)
  })

  it('deps 缺省（无 busy dep）→ 零查询零波及（既有测试/接线兼容，行为同旧）', async () => {
    const deps = {
      loadGateSessions: () => Promise.resolve([mainRow('ses_legacy_1')] as GateRows),
      listActiveKernelSessions: () => [],
      queryChildStatus: okChildQuery
    }
    const source = createSessionRegistryGateSource(deps)

    const snapshot = await source()
    expect(snapshot).toEqual({ available: true, sessions: [] })
  })
})

describe('D-B6-E setEmitter（无 options 构造实例的 emit 后注入）', () => {
  it('setEmitter 注入后 evaluateNow 翻转帧送达 emit 回调；null 恢复 no-op', async () => {
    const emitted: Array<{ root: string; locked: boolean }> = []
    const evaluator = new GateEvaluator({ source: () => Promise.resolve({ available: true, sessions: [] }) })
    evaluator.setEmitter((frame) => emitted.push({ root: frame.root, locked: frame.locked }))

    const r = await evaluator.evaluateNow(ROOT_A)
    expect(r.locked).toBe(false)
    expect(emitted).toEqual([{ root: ROOT_A, locked: false }])

    evaluator.setEmitter(null)
    await evaluator.evaluateNow(ROOT_A)
    expect(emitted).toHaveLength(1) // null 后零推送
  })
})
