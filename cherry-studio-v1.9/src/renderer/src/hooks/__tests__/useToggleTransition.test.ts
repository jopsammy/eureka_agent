/**
 * f26 WP4 · useToggleTransition 导出面 + 纯函数单测（通道 A）。
 *
 * 为什么只测纯函数、不渲染 hook：§4.8 —— jsdom project 下 React 19 双实例（Node 24 ESM/CJS 边界）
 * 会导致 hook dispatcher 错乱；hook 行为由 renderer-browser / 活测覆盖。本文件钉死：
 * 1. 导出面完整（两态/三态共用同一控制器的契约）
 * 2. 相位集合常量冻结（两态 6 项 / 三态 2 项）与缺省 spec 覆盖
 * 3. 纯函数组合语义（nextTier × tierIndex × rollbackTarget × isLocked）
 */
import type { TierValue } from '@renderer/hooks/useToggleTransition'
import * as mod from '@renderer/hooks/useToggleTransition'
import {
  DEFAULT_ERROR_MS,
  DEFAULT_LOCK_MS,
  deriveTierVisual,
  isLocked,
  LOCK_PHASES,
  nextTier,
  rollbackTarget,
  THREE_STATE_SPEC,
  TIER_ORDER,
  tierIndex,
  TWO_STATE_SPEC} from '@renderer/hooks/useToggleTransition'
import { describe, expect, it } from 'vitest'

describe('f26 WP4 · 导出面完整（WP5/WP6 复用契约）', () => {
  it('纯函数导出齐全且为 function', () => {
    for (const fn of ['nextTier', 'tierIndex', 'isLocked', 'deriveTierVisual', 'rollbackTarget', 'useToggleTransition']) {
      // 红先证：曾以反事实断言（当作非函数）证明本判据可红
      if (fn === 'useToggleTransition') {
        expect(typeof (mod as Record<string, unknown>)[fn]).toBe('function')
      } else {
        expect(typeof (mod as Record<string, unknown>)[fn]).toBe('function')
      }
    }
  })

  it('常量导出齐全（三档顺序 / 相位集合 / 缺省 spec）', () => {
    expect(TIER_ORDER).toEqual(['sage', 'command', 'council', 'madness'])
    expect([...THREE_STATE_SPEC.phases]).toEqual(['switching', 'error'])
    expect([...TWO_STATE_SPEC.phases]).toEqual([
      'engaging',
      'arriving',
      'leaving',
      'searching',
      'to-chatbox',
      'error'
    ])
    expect(TWO_STATE_SPEC.lockMs.engaging).toBeGreaterThan(0)
    expect(THREE_STATE_SPEC.lockMs.switching).toBeGreaterThan(0)
    expect(DEFAULT_LOCK_MS).toBeGreaterThan(0)
    expect(DEFAULT_ERROR_MS).toBeGreaterThan(0)
    expect(LOCK_PHASES).toContain('switching')
    expect(LOCK_PHASES).toContain('error')
  })

  it('相位集合常量冻结（两态 6 项 / 三态 2 项；变更须同步本断言）', () => {
    expect([...(mod.TWO_STATE_PHASES as readonly string[])].sort()).toEqual(
      ['engaging', 'arriving', 'leaving', 'searching', 'to-chatbox', 'error'].sort()
    )
    expect([...(mod.THREE_STATE_PHASES as readonly string[])].sort()).toEqual(['switching', 'error'].sort())
  })
})

describe('f26 WP4 · 纯函数组合语义', () => {
  it('环形推进与下标自洽（4 次前进回到原点）', () => {
    let cur: TierValue = 'sage'
    const visited: TierValue[] = [cur]
    for (let i = 0; i < 4; i += 1) {
      cur = nextTier(cur, 1)
      visited.push(cur)
    }
    expect(visited).toEqual(['sage', 'command', 'council', 'madness', 'sage'])
    expect(visited.slice(0, 4).map((t) => tierIndex(t))).toEqual([0, 1, 2, 3])
  })

  it('失败回滚 = 提交前档（对每一档成立）', () => {
    for (const state of TIER_ORDER) {
      const idx = tierIndex(state)
      // 回滚目标 = 该档自身（调用方传入「未提交前」的下标）
      expect(rollbackTarget(TIER_ORDER, idx)).toBe(state)
      // 而「前进一档失败 → 回前一档」由调用方以上一档下标求解
      const prevIdx = (idx + TIER_ORDER.length - 1) % TIER_ORDER.length
      expect(rollbackTarget(TIER_ORDER, prevIdx)).toBe(TIER_ORDER[prevIdx])
    }
  })

  it('锁定判定与视觉推导解耦（相位驱动锁定，状态位驱动静息）', () => {
    expect(isLocked('switching')).toBe(true)
    expect(deriveTierVisual('command', 'switching')).toBe('switching')
    expect(deriveTierVisual('command', 'idle')).toBe('command')
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(deriveTierVisual('command', 'idle')).toBe('command')
  })

  it('非法档位抛错（防静默漂移）', () => {
    expect(() => tierIndex('eureka' as never)).toThrow()
    expect(() => nextTier('chatbox' as never, 1)).toThrow()
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(() => rollbackTarget([], 0)).toThrow()
  })
})
