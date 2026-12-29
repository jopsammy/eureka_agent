/**
 * 2026-12-29：GUI 拉起 TUI 的模型绑定透传（renderer 侧）。
 * 见 main 侧 EurekaTuiLauncher.model.test.ts 的根因说明。
 */
import { describe, expect, it } from 'vitest'

import { launchTui, resolveTuiSpawnPayload } from '@renderer/pages/agents/components/eurekaTuiLaunch'

describe('TUI 模型绑定透传 · resolveTuiSpawnPayload', () => {
  it('workspaceRoot + model → 都带上；仅 model 也带', () => {
    expect(resolveTuiSpawnPayload(' /repo ', 'opencode-go:deepseek-v4.1-flash')).toEqual({
      workspaceRoot: '/repo',
      model: 'opencode-go:deepseek-v4.1-flash'
    })
    expect(resolveTuiSpawnPayload(undefined, 'deepseek:deepseek-flash')).toEqual({
      model: 'deepseek:deepseek-flash'
    })
  })

  it('空 / 单段 model → 不传 model；两者皆空 → undefined', () => {
    expect(resolveTuiSpawnPayload('', 'deepseek-flash')).toBeUndefined()
    expect(resolveTuiSpawnPayload('', '')).toBeUndefined()
    expect(resolveTuiSpawnPayload('/repo', 'deepseek-flash')).toEqual({ workspaceRoot: '/repo' })
  })
})

describe('TUI 模型绑定透传 · launchTui 传参', () => {
  it('opts.model 传给 api.spawn', async () => {
    const calls: unknown[] = []
    const api = {
      spawn: async (p?: unknown) => {
        calls.push(p)
        return { success: true, data: { pid: 1 } }
      }
    }
    await launchTui(api as any, undefined, { workspaceRoot: '/repo', model: 'opencode-go:deepseek-v4.1-flash' })
    expect(calls[0]).toEqual({ workspaceRoot: '/repo', model: 'opencode-go:deepseek-v4.1-flash' })
  })

  it('无 opts → api.spawn() 无参', async () => {
    const calls: unknown[] = []
    const api = {
      spawn: async (p?: unknown) => {
        calls.push(p)
        return { success: true, data: { pid: 1 } }
      }
    }
    await launchTui(api as any, undefined)
    expect(calls[0]).toBeUndefined()
  })
})
