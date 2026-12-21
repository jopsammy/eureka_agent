/**
 * f27 R9-3 / P-2：跨回合 usage 实例纯函数（renderer C1）单测。
 *
 * 契约（CP-V SUP-R9-06 / 规划 §2.2）：
 * - 创建 origin 恒不变（`originInputId` = 首次 spawn 的回合 origin，H3=D）；
 * - 同一 child 出现在多个回合 ⇒ 一个 origin 实例 + 每个后续回合一个 usage 实例
 *   （`instanceId = reuse:<usageOriginInputId>:<childSessionId>`）；
 * - 真实 `childSessionId` 与复用 `instanceId` 分离；**R15 W2-E1**：跨回合 `visibleInTurns`
 *   由 origin **身份行**取并集承载（一个 child 一个节点；reuse 行仍逐回合历史）；
 * - 同 `(usageOriginInputId, childSessionId, turnId)` 只产一条，同回合多次出现合并；
 * - 工时 = usage 区间或 null（不得用旧 created_at 硬算，不得伪 0）；
 * - 稳定排序：turn 时间 → childSessionId → instanceId。
 *
 * 红先证（AGENTS §4.13 两跑制）：
 * - RED：本文件先于实现落盘并跑红（模块不存在 ⇒ 采集期失败）；
 * - GREEN：实现后正向断言全量通过；
 * - 反事实：`反事实判据非恒真` 用例保留「错误期望必须 AssertionError」证明。
 */
import { describe, expect, it } from 'vitest'

import { makeReuseInstanceId, planUsageInstances, type UsageInstancePlan } from '../view/usageInstances'

// ============ 样例装置（回合时间轴） ============

const T1 = { id: 'turn-1', originInputId: 'msg_root_t1', startedAtMs: 0, endedAtMs: 2000 }
const T2 = { id: 'turn-2', originInputId: 'msg_root_t2', startedAtMs: 3000, endedAtMs: 6000 }
const T3 = { id: 'turn-3', originInputId: 'msg_root_t3', startedAtMs: 7000, endedAtMs: 9000 }
const T4_OPEN = { id: 'turn-4', originInputId: 'msg_root_t4', startedAtMs: 10000, endedAtMs: null }

const mustThrowAssertion = (fn: () => void): boolean => {
    try {
        fn()
        return false
    } catch (error) {
        const name = error instanceof Error ? error.name : ''
        return name === 'AssertionError'
    }
}

// ============ 用例 ============

describe('planUsageInstances（R9-3 跨回合 usage）', () => {
    it('单回合单 child：只产出 origin 实例，instanceId = 真实 sessionId', () => {
        const plan = planUsageInstances({
            turns: [T1],
            usages: [{ childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 }],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        expect(plan.edges).toEqual([])
        expect(plan.instances).toHaveLength(1)
        expect(plan.instances[0]).toMatchObject({
            instanceId: 'session_child_1',
            childSessionId: 'session_child_1',
            usageOriginInputId: 'msg_root_t1',
            turnIds: ['turn-1'],
            visibleInTurns: ['turn-1'],
            firstSeenAt: 1000,
            lastSeenAt: 1500,
            workTimeMs: 500,
            usageCount: 1
        })
    })

    it('跨两回合复用：origin 不变 + 一个 reuse 实例 + 一条 reuse 边（工时不取旧 created_at）', () => {
        const plan = planUsageInstances({
            turns: [T1, T2],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        expect(plan.instances).toHaveLength(2)
        const [origin, reuse] = plan.instances
        expect(origin.instanceId).toBe('session_child_1')
        expect(origin.usageOriginInputId).toBe('msg_root_t1')
        expect(reuse.instanceId).toBe('reuse:msg_root_t2:session_child_1')
        expect(reuse.childSessionId).toBe('session_child_1')
        expect(reuse.usageOriginInputId).toBe('msg_root_t2')
        expect(reuse.turnIds).toEqual(['turn-2'])
        expect(reuse.visibleInTurns).toEqual(['turn-2'])
        // usage 区间：3400 → 回合终点 6000；禁止用旧 created_at（1000）起算的 5000。
        expect(reuse.workTimeMs).toBe(2600)
        expect(reuse.workTimeMs).not.toBe(5000)
        expect(plan.edges).toEqual([
            {
                fromTurnId: 'turn-1',
                toTurnId: 'turn-2',
                childSessionId: 'session_child_1',
                instanceId: 'reuse:msg_root_t2:session_child_1'
            }
        ])
    })

    it('跨三回合复用：每个后续回合各一实例，后续实例不改变创建 origin', () => {
        const plan = planUsageInstances({
            turns: [T1, T2, T3],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null },
                { childSessionId: 'session_child_1', turnId: 'turn-3', atMs: 7400 }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        expect(plan.instances.map((instance) => instance.instanceId)).toEqual([
            'session_child_1',
            'reuse:msg_root_t2:session_child_1',
            'reuse:msg_root_t3:session_child_1'
        ])
        expect(plan.instances.map((instance) => instance.usageOriginInputId)).toEqual([
            'msg_root_t1',
            'msg_root_t2',
            'msg_root_t3'
        ])
        // 创建 origin 在所有实例上保持可回溯（origin 实例 = 首回合；后续实例各自带本次使用 origin）。
        expect(plan.instances[0].turnIds).toEqual(['turn-1'])
        expect(plan.instances[1].turnIds).toEqual(['turn-2'])
        expect(plan.instances[2].turnIds).toEqual(['turn-3'])
        // 第三回合 usage 仅有起点（无 usage 终点，回合终点 9000 兜底）。
        expect(plan.instances[2].workTimeMs).toBe(1600)
        expect(plan.edges.map((edge) => `${edge.fromTurnId}->${edge.toTurnId}`)).toEqual([
            'turn-1->turn-2',
            'turn-1->turn-3'
        ])
    })

    it('同回合多次使用同一 child：合并为一个实例（usageCount 计数 + 区间 min/max）', () => {
        const plan = planUsageInstances({
            turns: [T1, T2],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1400 },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 4200, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        expect(plan.instances).toHaveLength(2)
        const reuse = plan.instances[1]
        expect(reuse.usageCount).toBe(2)
        expect(reuse.firstSeenAt).toBe(3400)
        expect(reuse.lastSeenAt).toBe(6000)
        expect(reuse.workTimeMs).toBe(2600)
        expect(plan.edges).toHaveLength(1)
    })

    it('无有效工时：缺终点/缺起点 ⇒ null（不得伪 0）', () => {
        const plan = planUsageInstances({
            turns: [T1, T4_OPEN],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_1', turnId: 'turn-4', atMs: 10400, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        const reuse = plan.instances[1]
        expect(reuse.workTimeMs).toBeNull()
        expect(reuse.workTimeMs).not.toBe(0)

        const noStart = planUsageInstances({
            turns: [T1],
            childSessionId: 'session_child_2',
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_2', turnId: 'turn-1', atMs: null, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_2', originTurnId: 'turn-1' }]
        })
        expect(noStart.instances).toHaveLength(1)
        expect(noStart.instances[0].workTimeMs).toBeNull()
        expect(noStart.instances[0].firstSeenAt).toBeNull()
        expect(noStart.instances[0].lastSeenAt).toBeNull()
    })

    it('稳定排序与去重：乱序输入同输出；重复三元组只产一条', () => {
        const usages = [
            { childSessionId: 'session_child_b', turnId: 'turn-2', atMs: 3600, endedAtMs: null },
            { childSessionId: 'session_child_a', turnId: 'turn-2', atMs: 3400, endedAtMs: null },
            { childSessionId: 'session_child_a', turnId: 'turn-1', atMs: 1000, endedAtMs: 1200 },
            { childSessionId: 'session_child_a', turnId: 'turn-2', atMs: 3400, endedAtMs: null },
            { childSessionId: 'session_child_b', turnId: 'turn-1', atMs: 1100, endedAtMs: 1300 }
        ]
        const children = [
            { childSessionId: 'session_child_a', originTurnId: 'turn-1' },
            { childSessionId: 'session_child_b', originTurnId: 'turn-1' }
        ]

        const forward = planUsageInstances({ turns: [T1, T2], usages, children })
        const reversed = planUsageInstances({ turns: [T1, T2], usages: [...usages].reverse(), children })

        const keys = (plan: UsageInstancePlan): string[] => plan.instances.map((instance) => instance.instanceId)
        expect(keys(forward)).toEqual([
            'session_child_a',
            'session_child_b',
            'reuse:msg_root_t2:session_child_a',
            'reuse:msg_root_t2:session_child_b'
        ])
        expect(keys(reversed)).toEqual(keys(forward))
        // 重复三元组 (msg_root_t2, session_child_a, turn-2) 只产一条。
        expect(forward.instances.filter((instance) => instance.instanceId === 'reuse:msg_root_t2:session_child_a')).toHaveLength(1)
        expect(reversed.instances[2].usageCount).toBe(2)
    })

    it('节点身份 = childSessionId：origin 身份行承载跨回合并集；reuse 行仍逐回合（R15 W2-E1）', () => {
        const plan = planUsageInstances({
            turns: [T1, T2],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        })

        const origin = plan.instances.find((instance) => instance.instanceId === 'session_child_1')
        const reuse = plan.instances.find((instance) => instance.instanceId.startsWith('reuse:'))
        // 身份唯一：origin 身份行 id 恒为真实 childSessionId（一个 child 一个节点）。
        expect(origin?.instanceId).toBe('session_child_1')
        expect(origin?.childSessionId).toBe('session_child_1')
        // R15 W2-E1（C-9）：跨回合 visibleInTurns 并集由**身份行**承载（修复前只有 ['turn-1']）。
        expect(origin?.visibleInTurns).toEqual(['turn-1', 'turn-2'])
        // reuse 行是历史行：仍逐回合；其 id 与节点身份分离（不得冒充节点）。
        expect(reuse?.visibleInTurns).toEqual(['turn-2'])
        expect(origin?.turnIds).toEqual(['turn-1'])
        expect(reuse?.instanceId).not.toBe(reuse?.childSessionId)
        expect(makeReuseInstanceId('msg_root_t2', 'session_child_1')).toBe('reuse:msg_root_t2:session_child_1')

        // 反事实：旧单回合口径必须抛（判据非恒真）。
        expect(mustThrowAssertion(() => expect(origin?.visibleInTurns).toEqual(['turn-1']))).toBe(true)
    })

    it('反事实判据非恒真：错误期望必须 AssertionError；纯函数不改输入', () => {
        const input = {
            turns: [T1, T2],
            usages: [
                { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
                { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null }
            ],
            children: [{ childSessionId: 'session_child_1', originTurnId: 'turn-1' }]
        }
        const snapshot = structuredClone(input)
        const plan = planUsageInstances(input)

        expect(mustThrowAssertion(() => expect(plan.instances).toHaveLength(999))).toBe(true)
        expect(mustThrowAssertion(() => expect(plan.edges).toHaveLength(0))).toBe(true)
        expect(plan.instances).toHaveLength(2)
        expect(plan.edges).toHaveLength(1)
        expect(input).toEqual(snapshot)
        // 第二回合已闭合（T2.endedAtMs=6000）⇒ usage 区间 3400→6000 = 2600，仍非 0。
        expect(plan.instances[1].workTimeMs).toBe(2600)
        expect(mustThrowAssertion(() => expect(plan.instances[1].workTimeMs).toBe(0))).toBe(true)
    })
})

describe('originFallback（G2-FIX / GN-004 r7 P1-2：origin 不可解析不得吞掉复用实例）', () => {
    const usages = [
        { childSessionId: 'session_child_1', turnId: 'turn-1', atMs: 1000, endedAtMs: 1500 },
        { childSessionId: 'session_child_1', turnId: 'turn-2', atMs: 3400, endedAtMs: null }
    ]

    it("默认 'earliest-observed'：旧行为不变（origin = 最早观测回合）", () => {
        const plan = planUsageInstances({ turns: [T1, T2], usages })
        expect(plan.instances.map((instance) => instance.instanceId)).toEqual([
            'session_child_1',
            'reuse:msg_root_t2:session_child_1'
        ])
        expect(plan.instances[0].usageOriginInputId).toBe('msg_root_t1')
        expect(plan.edges).toHaveLength(1)
    })

    it("'unassigned'：创建 origin 不可解析 ⇒ 无 origin 实例/无边，但 reuse 实例仍生成", () => {
        const plan = planUsageInstances({
            turns: [T1, T2],
            usages,
            // 早于首条已加载边界（典型：消息历史分页未加载更早回合）
            children: [{ childSessionId: 'session_child_1', createdAtMs: -5000 }],
            originFallback: 'unassigned'
        })
        expect(plan.instances.filter((instance) => instance.instanceId === 'session_child_1')).toHaveLength(0)
        expect(plan.edges).toHaveLength(0)
        expect(plan.instances.map((instance) => instance.instanceId)).toEqual([
            'reuse:msg_root_t1:session_child_1',
            'reuse:msg_root_t2:session_child_1'
        ])
        expect(plan.instances.every((instance) => instance.childSessionId === 'session_child_1')).toBe(true)
        expect(mustThrowAssertion(() => expect(plan.instances).toHaveLength(0))).toBe(true)
    })
})
