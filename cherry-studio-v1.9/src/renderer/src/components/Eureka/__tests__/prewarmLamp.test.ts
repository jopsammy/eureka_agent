/**
 * f43 A+ · 预热呼吸灯纯状态机（jsdom 纯逻辑；U-3=A）。
 *
 * 钉住迁移守卫：G1 绿只认亲眼过渡 / G2 operation 换代会重置 / G3 engaging 让位 /
 * G5 断流不改判 / G6 不适用即隐藏；failed 是 degraded 的 tone（非第六值）。
 *
 * 红先证：PREWARM_LAMP_RED_FIRST=1 → 反事实期望必须失败（判据非恒真）。
 */
import { describe, expect, it } from 'vitest'

import {
  buildLampSteps,
  deriveLampState,
  formatStepDuration,
  INITIAL_LAMP_STATE,
  isPrewarmInapplicable,
  stepIcon,
  type LampState
} from '../prewarmLamp'

const RED_FIRST = process.env.PREWARM_LAMP_RED_FIRST === '1'

function derive(prev: LampState, input: Parameters<typeof deriveLampState>[1]): LampState {
  return deriveLampState(prev, input)
}

describe('G1 · 绿只认本次挂载内亲眼过渡', () => {
  it('prewarming → prewarmed 变绿', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'prewarming', operationId: 'op-1' })
    expect(warming.phase).toBe('prewarming')
    const green = derive(warming, { state: 'prewarmed', operationId: 'op-1' })
    expect(green.phase).toBe('prewarmed')
    expect(green.tone).toBe('normal')
  })

  it('挂载即 prewarmed/ready → idle（不补闪绿）', () => {
    const mounted = derive(INITIAL_LAMP_STATE, { state: 'prewarmed', operationId: 'op-1' })
    expect(mounted.phase).toBe('idle')
    expect(derive(INITIAL_LAMP_STATE, { state: 'ready', operationId: 'op-1' }).phase).toBe('idle')
  })

  it('warming（暖机中）与 prewarming 同为呼吸；随后 prewarmed 变绿（非 X）', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'warming', operationId: 'op-w' })
    expect(warming.phase).toBe('prewarming')
    expect(warming.tone).toBe('normal')
    const green = derive(warming, { state: 'prewarmed', operationId: 'op-w' })
    expect(green.phase).toBe('prewarmed')
  })

  it('红先证（判据非恒真）', () => {
    const mounted = derive(INITIAL_LAMP_STATE, { state: 'prewarmed', operationId: 'op-1' })
    expect(mounted.phase).toBe(RED_FIRST ? 'prewarmed' : 'idle')
  })

  it('红先证（反事实断言必须抛错）', () => {
    const mounted = derive(INITIAL_LAMP_STATE, { state: 'prewarmed', operationId: 'op-1' })
    // If the guard regressed to "mount-terminal turns green", this would NOT throw.
    expect(() => expect(mounted.phase).toBe('prewarmed')).toThrow()
  })
})

describe('G2 · operationId 换代会重置', () => {
  it('旧 op 见过 prewarming，新 op 即终态 → idle', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'prewarming', operationId: 'op-1' })
    const other = derive(warming, { state: 'prewarmed', operationId: 'op-2' })
    expect(other.phase).toBe('idle')
  })

  it('新 op 重新 prewarming → 重新可绿', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'prewarming', operationId: 'op-2' })
    const green = derive(warming, { state: 'prewarmed', operationId: 'op-2' })
    expect(green.phase).toBe('prewarmed')
  })
})

describe('G3/G5 · engaging 让位 / 断流不改判', () => {
  it('engaging → idle（交 landing 演出）', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'prewarming', operationId: 'op-1' })
    expect(derive(warming, { state: 'engaging', operationId: 'op-1' }).phase).toBe('idle')
  })

  it('stale 保持上一相位与颜色（不补绿/不补红）', () => {
    const warming = derive(INITIAL_LAMP_STATE, { state: 'prewarming', operationId: 'op-1' })
    const stale = derive(warming, { stale: true, operationId: 'op-1' })
    expect(stale.phase).toBe('prewarming')

    const red = derive(INITIAL_LAMP_STATE, { state: 'blocked', operationId: 'op-1' })
    expect(derive(red, { stale: true, operationId: 'op-1' }).phase).toBe('blocked')
  })
})

describe('降级 / 失败 tone / blocked / 不适用', () => {
  it('degraded 与 failed 同为橙红 tone=failed（不再伪装 normal 黄色呼吸）', () => {
    const degraded = derive(INITIAL_LAMP_STATE, { state: 'degraded', operationId: 'op-1' })
    expect(degraded.phase).toBe('degraded')
    expect(degraded.tone).toBe('failed')
    expect(degraded.tone).not.toBe('normal')

    const failed = derive(INITIAL_LAMP_STATE, { state: 'failed', operationId: 'op-1' })
    expect(failed.phase).toBe('degraded')
    expect(failed.tone).toBe('failed')
    // 红先证：反事实（仍为 normal）必须抛错
    expect(() => expect(degraded.tone).toBe('normal')).toThrow()
  })

  it('blocked 常亮（不可忽略由组件负责）', () => {
    expect(derive(INITIAL_LAMP_STATE, { state: 'blocked', operationId: 'op-1' }).phase).toBe('blocked')
  })

  it('blocked + lazy_runtime_disabled / EUREKA_PREWARM=0 → idle（不适用非错误）', () => {
    expect(
      derive(INITIAL_LAMP_STATE, {
        state: 'blocked',
        operationId: 'op-1',
        errorCode: 'lazy_runtime_disabled'
      }).phase
    ).toBe('idle')
    expect(
      derive(INITIAL_LAMP_STATE, {
        state: 'blocked',
        operationId: 'op-1',
        errorCode: 'eureka_prewarm_disabled'
      }).phase
    ).toBe('idle')
  })

  it('isPrewarmInapplicable 只识别不适用码', () => {
    expect(isPrewarmInapplicable('lazy_runtime_disabled')).toBe(true)
    expect(isPrewarmInapplicable('resource_gate')).toBe(false)
    expect(isPrewarmInapplicable(null)).toBe(false)
  })
})

describe('五步固定顺序 / 0ms 瞬间 / 图标', () => {
  it('五步顺序稳定 + 缺省 pending', () => {
    const steps = buildLampSteps({
      state: 'prewarming',
      steps: {
        kernel: { status: 'ok', durationMs: 7300 },
        bridge: { status: 'running', durationMs: 0 }
      }
    })
    expect(steps.map((s) => s.name)).toEqual(['kernel', 'bridge', 'api', 'models', 'agent'])
    expect(steps[0].duration).toBe('7.3 秒')
    expect(steps[1].duration).toBe('瞬间')
    expect(steps[2].status).toBe('pending')
    expect(steps[2].duration).toBeNull()
  })

  it('formatStepDuration：0 → 瞬间；null → null；0.1s 语义', () => {
    expect(formatStepDuration(0)).toBe('瞬间')
    expect(formatStepDuration(null)).toBeNull()
    expect(formatStepDuration(100)).toBe('0.1 秒')
  })

  it('stepIcon 覆盖六态', () => {
    expect(stepIcon('ok')).toBe('✓')
    expect(stepIcon('failed')).toBe('×')
    expect(stepIcon('degraded')).toBe('!')
    expect(stepIcon('skipped')).toBe('⤼')
    expect(stepIcon('running')).toBe('◐')
    expect(stepIcon('pending')).toBe('·')
  })
})
