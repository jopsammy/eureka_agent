/**
 * f30 B6 D5b · Madoka 开关纯逻辑单测（通道 A）。
 *
 * 覆盖（人类实施指令 §通道 A-(b) 最低集）：
 * - phase 机决策：idle→（engage|disengage）；过渡相位锁定（engaging/arriving/leaving/searching/to-chatbox/error）
 * - 单击翻转与落位决策（decideToggle 两向）
 * - 路由守卫两向（OFF 态 /agents → 重定向；ON 态放行）
 * - 视觉推导（静息由 value、过渡由 phase）
 * - 启动落位一次性（shouldBootLand）
 *
 * 纯函数模块（madokaCore）零 React/零 store 运行时依赖——jsdom 项目可跑（§4.8 仅组件渲染走 browser）。
 */
import { describe, expect, it } from 'vitest'

import { decideToggle, deriveVisual, resolveGuardRedirect, shouldBootLand, MADOKA_TRANSITION_PHASES } from '../madokaCore'
import type { MadokaPhase } from '../madokaCore'

describe('madokaCore · 视觉推导 deriveVisual', () => {
  it('静息态由 value 决定（false→chatbox / true→eureka）', () => {
    expect(deriveVisual(false, 'idle')).toBe('chatbox')
    expect(deriveVisual(true, 'idle')).toBe('eureka')
  })

  it('过渡态由 phase 决定（value 不遮蔽——状态展示器与过渡形分离）', () => {
    const phases: MadokaPhase[] = ['engaging', 'arriving', 'leaving', 'searching', 'to-chatbox', 'error']
    for (const p of phases) {
      expect(deriveVisual(false, p)).toBe(p)
      expect(deriveVisual(true, p)).toBe(p)
    }
  })

  it('过渡相位清单冻结（6 项；新增相位须同步本断言）', () => {
    expect([...MADOKA_TRANSITION_PHASES].sort()).toEqual(
      ['arriving', 'engaging', 'leaving', 'searching', 'to-chatbox', 'error'].sort()
    )
  })
})

describe('madokaCore · 单击决策 decideToggle', () => {
  it('idle 态：OFF→engage、ON→disengage（两向）', () => {
    expect(decideToggle(false, 'idle')).toBe('engage')
    expect(decideToggle(true, 'idle')).toBe('disengage')
  })

  it('过渡相位一律 locked（防双击/防翻转竞态；含 error 回弹期）', () => {
    for (const p of [...MADOKA_TRANSITION_PHASES]) {
      expect(decideToggle(false, p)).toBe('locked')
      expect(decideToggle(true, p)).toBe('locked')
    }
  })
})

describe('madokaCore · 路由守卫两向 resolveGuardRedirect', () => {
  it('OFF：/agents（含子路径）→ 重定向 /', () => {
    expect(resolveGuardRedirect(false, '/agents')).toBe('/')
    expect(resolveGuardRedirect(false, '/agents/x')).toBe('/')
  })

  it('OFF：其它路径不动作', () => {
    expect(resolveGuardRedirect(false, '/')).toBe(null)
    expect(resolveGuardRedirect(false, '/settings/display')).toBe(null)
    expect(resolveGuardRedirect(false, '/store')).toBe(null)
  })

  it('ON：放行（不重定向）', () => {
    expect(resolveGuardRedirect(true, '/agents')).toBe(null)
    expect(resolveGuardRedirect(true, '/agents/session')).toBe(null)
  })
})

describe('madokaCore · 启动落位 shouldBootLand（一次性）', () => {
  it('持久 ON + 停首页 + 未处理 → 落位工作区', () => {
    expect(shouldBootLand(true, '/', false)).toBe(true)
  })

  it('已处理 / 非首页 / OFF → 不落位', () => {
    expect(shouldBootLand(true, '/', true)).toBe(false)
    expect(shouldBootLand(true, '/agents', false)).toBe(false)
    expect(shouldBootLand(false, '/', false)).toBe(false)
  })
})
