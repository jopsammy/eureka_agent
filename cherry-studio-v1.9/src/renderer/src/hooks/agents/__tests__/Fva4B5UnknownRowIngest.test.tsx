/**
 * F20 批4-0 通道 A（FV-4）——B5 断点证伪记录：D-4 ingest 把 unknown 判终态跳过。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 P0（B5）
 * 变更档：.trae/documents/20261013_模块0_F20批4_0通道A证伪测试.md
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 useRunningDelegatedSessions（renderHook 真挂载；registry = 真单例；
 *     订阅/投影/反查 effect 全真）。零 vi.mock——唯一 mock = window.api 反查桥（证伪输入）。
 *   - 证伪输入 = unknown 记录行（经真实出生路径 ingestBlockStatus('unknown') 建立）+
 *     反查 mock 返 {ok:true,status:'running'}（桥日志实证形态）。
 *   - FV-4a：反事实断言「unknown 行进入权威反查」——现状
 *     useRunningDelegatedSessions.ts:62-63 `deriveProjections(record.state).isTerminal ⇒ continue`
 *     （unknown∈TERMINAL_STATES）⇒ 该行被永久跳过反查 ⇒ 预期红。
 *   - FV-4b：反事实断言「行投影为 running（进返回集合）」——行/卡双失修观感 ⇒ 预期红
 *     （B5 主因：零反查；次因交叉引用 FV-2/B3：即便反查 ingest 亦 no-op）。
 *   - **本文件是批4 修复（刀1②「UNKNOWN 纳入反查面」+ 刀1③ 契约边）的 RED 基线：修复后应翻绿。**
 *
 * 器械自检（差分对照，证判据非恒假）：同 harness 内「无记录行」（默认 requested，非终态）
 * 确实进入反查且投影 running——effect 循环与桥接线活着；红 = 仅 unknown 行被跳过（差分即归因）。
 */
import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { useRunningDelegatedSessions } from '../useRunningDelegatedSessions'
import type { DelegatedSessionItem } from '../useDelegatedSessions'

/** 证伪输入：权威反查 mock（桥日志形态；非被证对象）。 */
const probe = vi.hoisted(() => ({ bridge: vi.fn() }))

const entry = (childId: string): DelegatedSessionItem => ({
  key: childId,
  childSessionId: childId,
  origin: 'block',
  displayName: `FVA-4 行 ${childId}`,
  child: null,
  block: null,
  unattributed: false
})

const installBridge = () => {
  Object.defineProperty(window, 'api', {
    value: {
      ...(window as { api?: object }).api,
      agentSessionStream: { getGovernanceChildStatus: probe.bridge }
    },
    configurable: true,
    writable: true
  })
}

const bridgeCalledFor = (childId: string) => probe.bridge.mock.calls.some((c) => c[0] === childId)

const flushMicrotasks = async (ticks = 10) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
}

beforeEach(() => {
  probe.bridge.mockReset().mockResolvedValue({ ok: true, status: 'running' })
  installBridge()
  subagentStateRegistry.clear()
})

describe('FV-4（B5）：D-4 ingest 把 unknown 判终态跳过——unknown 行永不进反查', () => {
  it('FV-4a 反事实断言：unknown 记录行应进入权威反查——预期红（isTerminal(unknown) ⇒ continue）', async () => {
    // unknown 记录行（真实出生路径：restored 块 ingest 面）
    subagentStateRegistry.ingestBlockStatus('child-fva4-u1', 'unknown')
    // 差分对照行：无记录（默认 requested，非终态）
    const entries = [entry('child-fva4-u1'), entry('child-fva4-fresh1')]

    const { result } = renderHook(() => useRunningDelegatedSessions(entries, 'actor-fva4'))
    await act(async () => {
      await flushMicrotasks()
    })

    // 器械自检 1（差分对照）：fresh 行确实进入反查——effect 循环与桥接线活着
    expect(bridgeCalledFor('child-fva4-fresh1'), '自检：非终态行确实进入反查').toBe(true)
    // 器械自检 2（对照判据非恒假）：fresh 行反查 running ⇒ ingest 驱动 ⇒ 投影进运行集合
    expect(result.current.has('child-fva4-fresh1'), '自检：running 行确实投影进集合').toBe(true)

    // ── 反事实断言（B5 证伪记录本体）─────────────────────────────────────────
    // useRunningDelegatedSessions.ts:62-63：record=unknown ⇒ isTerminal=true ⇒ continue
    // ——该行被永久跳过反查（行/卡双失修）。若断点不存在：unknown 行也应进入反查
    //（批4 刀1②「UNKNOWN 纳入反查面」语义）。
    expect(bridgeCalledFor('child-fva4-u1'), 'B5 反事实：unknown 行应进入权威反查').toBe(true)
  })

  it('FV-4b 反事实断言：unknown 行应投影为 running（进返回集合）——预期红（行/卡双失修观感）', async () => {
    subagentStateRegistry.ingestBlockStatus('child-fva4-u2', 'unknown')
    const entries = [entry('child-fva4-u2')]

    const { result } = renderHook(() => useRunningDelegatedSessions(entries, 'actor-fva4'))
    await act(async () => {
      await flushMicrotasks()
    })

    // 器械自检（状态快照；批4 修复连带更新）：修前断言「记录仍栖息 unknown——无任何写面
    // 推动它」，那正是 B5 缺陷态本体；修复后反查写面已生效 ⇒ registry 经重开原语被推动到
    // running（写面动作发生性证明），下方反事实断言其投影面（返回集合）。
    expect(
      subagentStateRegistry.project('child-fva4-u2').state,
      '自检：权威 running 经重开原语已推动记录离开 unknown'
    ).toBe('running')

    // ── 反事实断言（B5 主因证伪记录本体；次因 B3 见 FV-2）─────────────────────
    // 若断点不存在：权威 running ⇒ 行投影为运行（委派区呼吸点在场）。
    expect(result.current.has('child-fva4-u2'), 'B5 反事实：unknown 行应投影为 running').toBe(true)
  })
})
