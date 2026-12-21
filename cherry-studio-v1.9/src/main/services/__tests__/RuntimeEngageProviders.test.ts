/**
 * f43 P5 · activation / governance provider 通道 A 单测（注入式；不启真实桥/核）。
 *
 * 红先证目标：
 * - governance handshake 失败 / firstPrompt 拒绝 → **不得** ok（不假 ready）；
 * - governance 双真 → ok 且 handshake/firstPromptAccepted 显式为 true（manager 硬化放行）；
 * - activation 无 eureka agent → degraded；有 agentId → ok 回填 handles.agentId。
 */
import { describe, expect, it } from 'vitest'

import type { StepContext } from '../EurekaRuntimeManager'
import {
  createActivationRuntimeProvider,
  createGovernanceRuntimeProvider,
  EurekaRuntimeManager
} from '../EurekaRuntimeManager'
import type { EurekaRuntimeManagerDeps, RuntimeProviders } from '../EurekaRuntimeManager'

function ctx(overrides: Partial<StepContext> = {}): StepContext {
  return {
    operationId: 'op-p5',
    trigger: 'click',
    priority: 'foreground',
    appInstanceId: 'app-p5',
    configFingerprint: 'fp-p5',
    signal: new AbortController().signal,
    handles: {},
    ...overrides
  }
}

describe('activation provider', () => {
  it('有 eureka agent → ok 并回填 agentId', async () => {
    const provider = createActivationRuntimeProvider({
      awaitReady: async () => {},
      resolveAgent: async () => ({ agentId: 'agent-eureka-1' })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handles?.agentId).toBe('agent-eureka-1')
  })

  it('无 eureka agent → degraded（不 ready）', async () => {
    const provider = createActivationRuntimeProvider({
      resolveAgent: async () => ({ detail: 'no eureka agent' })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('degraded')
    expect(outcome.errorCode).toBe('no_eureka_agent')
  })

  it('延后服务失败 → failed', async () => {
    const provider = createActivationRuntimeProvider({
      awaitReady: async () => {
        throw new Error('deferred boom')
      },
      resolveAgent: async () => ({ agentId: 'x' })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('failed')
    expect(outcome.errorCode).toBe('deferred_services_failed')
  })
})

describe('governance provider', () => {
  it('handshake + firstPrompt 双真 → ok 且显式 flags', async () => {
    const provider = createGovernanceRuntimeProvider({
      handshake: async () => ({ ok: true }),
      firstPrompt: async () => ({ accepted: true, detail: 'session s1 prompt HTTP 200' })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('ok')
    expect(outcome.handshake).toBe(true)
    expect(outcome.firstPromptAccepted).toBe(true)
  })

  it('handshake 失败 → degraded，不触 firstPrompt', async () => {
    let firstPromptCalls = 0
    const provider = createGovernanceRuntimeProvider({
      handshake: async () => ({ ok: false, detail: 'madoka not enabled' }),
      firstPrompt: async () => {
        firstPromptCalls += 1
        return { accepted: true }
      }
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('degraded')
    expect(outcome.errorCode).toBe('governance_handshake_failed')
    expect(firstPromptCalls).toBe(0)
  })

  it('firstPrompt 拒绝 → degraded（不得 ok）', async () => {
    const provider = createGovernanceRuntimeProvider({
      handshake: async () => ({ ok: true }),
      firstPrompt: async () => ({ accepted: false, detail: 'create session HTTP 503' })
    })
    const outcome = await provider.ensure(ctx())
    expect(outcome.status).toBe('degraded')
    expect(outcome.errorCode).toBe('first_prompt_rejected')
  })
})

describe('governance provider 接入 manager（ready 硬化）', () => {
  function providersWith(governance: RuntimeProviders['governance']): RuntimeProviders {
    const ok = (id: string) => ({
      id,
      ensure: async () => ({ status: 'ok' as const })
    })
    return {
      kernel: { ...ok('kernel'), kind: 'kernel' },
      bridge: { ...ok('bridge'), kind: 'bridge' },
      api: ok('api'),
      models: ok('models'),
      agent: ok('agent'),
      activation: createActivationRuntimeProvider({ resolveAgent: async () => ({ agentId: 'a1' }) }),
      governance
    }
  }

  function manager(gov: RuntimeProviders['governance']) {
    const deps: EurekaRuntimeManagerDeps = {
      providers: providersWith(gov),
      env: () => ({ EUREKA_LAZY_RUNTIME: '1', EUREKA_TARGET: 'full' }),
      getAvailableMemoryMb: () => 16_384,
      eventSink: { emit: () => {} },
      now: () => 1_000,
      generateRunId: () => 'run-p5'
    }
    return new EurekaRuntimeManager(deps)
  }

  const opts = {
    trigger: 'click' as const,
    requestId: 'req-p5',
    appInstanceId: 'app-p5',
    configFingerprint: 'fp-p5'
  }

  it('governance 双真 → ready', async () => {
    const handle = await manager(
      createGovernanceRuntimeProvider({
        handshake: async () => ({ ok: true }),
        firstPrompt: async () => ({ accepted: true })
      })
    ).ensureEurekaRuntime(opts)
    expect(handle.state).toBe('ready')
    expect(handle.handles.agentId).toBe('a1')
  })

  it('governance firstPrompt 拒绝 → 非 ready（degraded/failed）', async () => {
    const handle = await manager(
      createGovernanceRuntimeProvider({
        handshake: async () => ({ ok: true }),
        firstPrompt: async () => ({ accepted: false, detail: 'nope' })
      })
    ).ensureEurekaRuntime(opts)
    expect(handle.state).not.toBe('ready')
  })
})
