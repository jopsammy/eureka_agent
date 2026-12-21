/**
 * f26 WP4 · 三态拨动纯逻辑单测（通道 A）。
 *
 * 覆盖：
 * - 三档顺序固定（贤者 | 指挥 | 疯狂）
 * - `nextTier` 环形推进（两向）
 * - `tierIndex` 下标
 * - `isLocked`（含 error / switching 锁定；可注入相位集合）
 * - `deriveTierVisual`（idle → 状态位；过渡 → 相位）
 * - `rollbackTarget`（环形归一；空序列抛错）
 *
 * 静态断言（源码级）：
 * 1. `EurekaToggle.tsx` 仍从 `./madokaCore` 导入 `deriveVisual`（madokaCore 只读单向依赖）
 * 2. `madokaCore.ts` 未出现三态实现（nextTier / round-robin / switching …）
 * 3. 全仓（components + hooks）无第二个 *Toggle* 三态开关实现；THREE_STATE_PHASES 只有一处 export
 * 4. 两态回归静态面：MadokaSwitch 仍以 boolean + phase + onActivate 消费同一组件
 *
 * 纯函数模块（useToggleTransition）零 store 依赖——jsdom 项目可跑（§4.8：仅组件渲染走 browser）。
 */
import { readdirSync,readFileSync } from 'node:fs'
import { join } from 'node:path'

import {
  deriveTierVisual,
  isLocked,
  nextTier,
  rollbackTarget,
  THREE_STATE_PHASES,
  TIER_ORDER,
  tierIndex,
  TWO_STATE_PHASES} from '@renderer/hooks/useToggleTransition'
import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

function walk(dir: string, acc: string[] = []): string[] {
  for (const entry of readdirSync(join(root, dir), { withFileTypes: true })) {
    if (entry.name === '__tests__' || entry.name === 'node_modules' || entry.name === '__mocks__') continue
    const rel = `${dir}/${entry.name}`
    if (entry.isDirectory()) walk(rel, acc)
    else acc.push(rel)
  }
  return acc
}

describe('f26 WP4 · 四档顺序与下标', () => {
  it('四档顺序固定：贤者 | 指挥 | 指挥·议会 | 疯狂', () => {
    // 红先证：曾以反事实顺序断言证明本判据可红（见 red_first.txt）
    expect(TIER_ORDER).toEqual(['sage', 'command', 'council', 'madness'])
  })

  it('tierIndex 与序位一致', () => {
    expect(tierIndex('sage')).toBe(0)
    expect(tierIndex('command')).toBe(1)
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(tierIndex('council')).toBe(2)
    expect(tierIndex('madness')).toBe(3)
  })
})

describe('f26 WP4 · nextTier 环形推进', () => {
  it('前进（direction=1）：贤者→指挥→指挥·议会→疯狂→贤者', () => {
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(nextTier('sage', 1)).toBe('command')
    expect(nextTier('command', 1)).toBe('council')
    expect(nextTier('council', 1)).toBe('madness')
    expect(nextTier('madness', 1)).toBe('sage')
  })

  it('后退（direction=-1）：贤者→疯狂→指挥·议会→指挥→贤者', () => {
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(nextTier('sage', -1)).toBe('madness')
    expect(nextTier('madness', -1)).toBe('council')
    expect(nextTier('council', -1)).toBe('command')
    expect(nextTier('command', -1)).toBe('sage')
  })

  it('四档齐全且无重复（环形闭合）', () => {
    const seen = new Set(TIER_ORDER)
    expect(seen.size).toBe(4)
    expect(nextTier(nextTier(nextTier(nextTier('sage', 1), 1), 1), 1)).toBe('sage')
    expect(nextTier(nextTier(nextTier(nextTier('sage', -1), -1), -1), -1)).toBe('sage')
  })
})

describe('f26 WP4 · isLocked 过渡锁定（防双击）', () => {
  it('两态过渡相位一律锁定', () => {
    for (const p of TWO_STATE_PHASES) expect(isLocked(p)).toBe(true)
  })

  it('三态过渡相位一律锁定（含 switching / error）', () => {
    for (const p of THREE_STATE_PHASES) expect(isLocked(p)).toBe(true)
    expect(isLocked('error')).toBe(true)
    expect(isLocked('switching')).toBe(true)
  })

  it('idle 不锁定', () => {
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(isLocked('idle')).toBe(false)
  })

  it('相位集合可注入（按 spec 收缩）', () => {
    expect(isLocked('engaging', THREE_STATE_PHASES)).toBe(false)
    expect(isLocked('switching', THREE_STATE_PHASES)).toBe(true)
    expect(isLocked('switching', TWO_STATE_PHASES)).toBe(false)
  })
})

describe('f26 WP4 · deriveTierVisual', () => {
  it('idle → 状态位本身（四档 + 两态）', () => {
    expect(deriveTierVisual('sage', 'idle')).toBe('sage')
    expect(deriveTierVisual('command', 'idle')).toBe('command')
    expect(deriveTierVisual('council', 'idle')).toBe('council')
    expect(deriveTierVisual('madness', 'idle')).toBe('madness')
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(deriveTierVisual('eureka', 'idle')).toBe('eureka')
  })

  it('过渡 → 相位名（状态位不遮蔽）', () => {
    expect(deriveTierVisual('sage', 'switching')).toBe('switching')
    expect(deriveTierVisual('madness', 'error')).toBe('error')
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(deriveTierVisual('sage', 'switching')).toBe('switching')
  })
})

describe('f26 WP4 · rollbackTarget 失败回滚', () => {
  it('按下标取前档（环形归一）', () => {
    // 红先证：曾以反事实断言证明本判据可红（见 red_first.txt）
    expect(rollbackTarget(TIER_ORDER, 0)).toBe('sage')
    expect(rollbackTarget(TIER_ORDER, 1)).toBe('command')
    expect(rollbackTarget(TIER_ORDER, 2)).toBe('council')
    expect(rollbackTarget(TIER_ORDER, 3)).toBe('madness')
  })

  it('越界下标环形归一（+4 → 同档；-1 → 末档）', () => {
    expect(rollbackTarget(TIER_ORDER, 4)).toBe('sage')
    expect(rollbackTarget(TIER_ORDER, -1)).toBe('madness')
  })

  it('空序列抛错（无前档可回）', () => {
    expect(() => rollbackTarget([], 0)).toThrow()
  })
})

describe('f26 WP4 · 静态断言（单一实现 / madokaCore 只读）', () => {
  it('EurekaToggle 仍从 ./madokaCore 导入 deriveVisual（单向依赖）', () => {
    const src = read('src/renderer/src/components/Eureka/EurekaToggle.tsx')
    expect(src).toContain("from './madokaCore'")
    expect(src).toMatch(/import\s*\{\s*deriveVisual\s*\}\s*from\s*'\.\/madokaCore'/)
    expect(src).toContain('deriveTierVisual')
    expect(src).toContain('data-eureka-tier')
    // 2026-12-08 第四档：council 档视觉锚（与指挥区分）
    expect(src).toContain("data-eureka-tier='council'")
  })

  it('madokaCore 未出现三态实现（保持只读，不反向侵入）', () => {
    const core = read('src/renderer/src/components/Eureka/madokaCore.ts').toLowerCase()
    for (const token of ['nexttier', 'tierindex', 'tier_order', 'rollbacktarget', 'round-robin', 'switching', 'three_state']) {
      expect(core).not.toContain(token)
    }
  })

  it('全仓无第二个 *Toggle* 三态开关实现（允许 EurekaToggle / MadokaSwitch）', () => {
    const componentFiles = walk('src/renderer/src/components')
    const files = [...componentFiles, ...walk('src/renderer/src/hooks')]
    // 开关实现只在 components 下；useToggleTransition 是控制器（状态机），不是第二套开关组件
    const toggleFiles = componentFiles
      .filter((p) => /\/[^/]*toggle[^/]*\.(ts|tsx)$/i.test(p))
      .map((p) => p.split('/').pop())
    expect(toggleFiles.sort()).toEqual(['EurekaToggle.tsx'])

    const declared = files.filter((p) => /export\s+const\s+THREE_STATE_PHASES/.test(read(p)))
    expect(declared).toEqual(['src/renderer/src/hooks/useToggleTransition.ts'])
  })

  it('两态回归静态面：MadokaSwitch 仍以 boolean + phase + onActivate 消费同一组件', () => {
    const sw = read('src/renderer/src/components/Eureka/MadokaSwitch.tsx')
    expect(sw).toContain('<EurekaToggle')
    expect(sw).toContain('value={enabled}')
    expect(sw).toContain('phase={phase}')
    expect(sw).toContain('onActivate={toggle}')
    expect(sw).toContain('data-madoka-state={enabled ? \'eureka\' : \'chatbox\'}')
    expect(sw).toContain('data-madoka-phase={phase}')
  })
})
