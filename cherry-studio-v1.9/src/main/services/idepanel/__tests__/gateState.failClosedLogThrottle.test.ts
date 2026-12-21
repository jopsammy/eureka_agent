/**
 * wave-2A R3（2026-12-10）：gateState fail-closed 日志状态边沿红先证 + 回归。
 *
 * 病灶：`governance child status unreachable, failing closed` 每轮 10s 轮询都 warn
 *   （~2.8 千行）。fail-closed 行为（特权编辑无证据→保守锁）是既有决策，必须保留；
 *   仅把「持续不可达每轮重打」降为**状态边沿记一次**（原因变化或由可达→不可达时 warn，
 *   持续同因不可达 debug），回到 available 时记一次 info。
 *
 * 红先证：修复前连续 3 次不可达 → warn 3 次（RED）；修复后 warn 1 次（GREEN）。
 * 行为不变：三次求值均 `available:false`。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { loggerService } from '@logger'

import { createSessionRegistryGateSource } from '../gateState'
import type { SessionRegistryGateDeps } from '../gateState'

type GateRows = Awaited<ReturnType<SessionRegistryGateDeps['loadGateSessions']>>

const rows: GateRows = [
  {
    id: 'cherry-child-0',
    name: 'GN-004',
    agent_session_id: 'kernel-child-0',
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  },
  {
    id: 'cherry-child-1',
    name: 'Homura',
    agent_session_id: 'kernel-child-1',
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }
]

function buildDeps(queryChildStatus: SessionRegistryGateDeps['queryChildStatus']): SessionRegistryGateDeps {
  return {
    loadGateSessions: () => Promise.resolve(rows),
    listActiveKernelSessions: () => [],
    queryChildStatus
  }
}

const messagesOf = (calls: unknown[][]): string[] => calls.map((c) => String(c[0]))

afterEach(() => {
  vi.restoreAllMocks()
})

describe('wave-2A R3 · gateState fail-closed 日志状态边沿', () => {
  it('连续 3 次不可达：warn 仅记一次（边沿），三次均 fail-closed', async () => {
    const warnSpy = vi.spyOn(loggerService, 'warn')
    const debugSpy = vi.spyOn(loggerService, 'debug')

    const src = createSessionRegistryGateSource(
      buildDeps(() => Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE', message: 'down' } }))
    )

    const s1 = await src()
    const s2 = await src()
    const s3 = await src()

    // 行为不变：三次均 fail-closed。
    expect(s1.available, '第 1 次仍 fail-closed').toBe(false)
    expect(s2.available, '第 2 次仍 fail-closed').toBe(false)
    expect(s3.available, '第 3 次仍 fail-closed').toBe(false)

    const warnHits = messagesOf(warnSpy.mock.calls).filter((m) => m.includes('governance child status unreachable'))
    expect(warnHits.length, '持续不可达只在边沿记一次 warn（修复前为 3）').toBe(1)
    const debugHits = messagesOf(debugSpy.mock.calls).filter((m) => m.includes('governance child status unreachable'))
    expect(debugHits.length, '后续持续不可达降为 debug').toBeGreaterThanOrEqual(2)
  })

  it('由不可达恢复到可达：记一次 info 并复位边沿（下次不可达再 warn）', async () => {
    const warnSpy = vi.spyOn(loggerService, 'warn')
    const infoSpy = vi.spyOn(loggerService, 'info')

    let unreachable = true
    const query: SessionRegistryGateDeps['queryChildStatus'] = () =>
      unreachable
        ? Promise.resolve({ ok: false, error: { code: 'KERNEL_UNREACHABLE', message: 'down' } })
        : Promise.resolve({ ok: true, status: 'running' })
    const src = createSessionRegistryGateSource(buildDeps(query), { statusTtlMs: 0 })

    await src() // 边沿 → warn
    unreachable = false
    const recovered = await src() // 恢复 → info + 复位
    expect(recovered.available, '恢复后 available').toBe(true)
    expect(
      messagesOf(infoSpy.mock.calls).some((m) => m.includes('governance gate status recovered')),
      '恢复时记一次 info'
    ).toBe(true)

    unreachable = true
    await src() // 再次边沿 → warn
    const warnHits = messagesOf(warnSpy.mock.calls).filter((m) => m.includes('governance child status unreachable'))
    expect(warnHits.length, '恢复后再次不可达重新 warn（边沿复位）').toBe(2)
  })
})
