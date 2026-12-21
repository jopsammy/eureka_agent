/**
 * 2026-12-04 · 降级态不得冻结 eureka 进入（jsdom `renderer` project，纯逻辑/静态）。
 *
 * 人类指令：未配置任何标准 provider 时「不应该禁止我启动 eureka」——入口必须可点。
 * 本文件钉死：
 * - `isEnterLocked(phase, degraded, enabled)` 仅由相位锁定，降级态返回 false；
 * - `canAccessWorkspace(enabled, degraded)` 仅由 enabled 决定，降级态不阻止 /agents；
 * - 组件源码不得回退为 `degraded && !enabled` / `enabled && !degraded` 的冻结表达式。
 *
 * 红先证：每个正断言后附反事实断言（期望相反值必须抛错）。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { canAccessWorkspace, isEnterLocked } from '../madokaCore'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const SWITCH_SRC = 'src/renderer/src/components/Eureka/MadokaSwitch.tsx'
const RUNTIME_SRC = 'src/renderer/src/components/Eureka/MadokaRuntime.tsx'

describe('降级态入口判据 · isEnterLocked', () => {
  it('degraded=true 且 enabled=false、phase=idle → 不冻结进入', () => {
    expect(isEnterLocked('idle', true, false)).toBe(false)
    // 红先证：反事实（冻结进入）必须抛错
    expect(() => expect(isEnterLocked('idle', true, false)).toBe(true)).toThrow()
  })

  it('过渡相位仍锁定（防双击），与 degraded 无关', () => {
    for (const p of ['engaging', 'arriving', 'leaving', 'searching', 'to-chatbox', 'error'] as const) {
      expect(isEnterLocked(p, true, false)).toBe(true)
      expect(isEnterLocked(p, false, false)).toBe(true)
    }
    // 红先证：反事实（过渡期不锁）必须抛错
    expect(() => expect(isEnterLocked('engaging', true, false)).toBe(false)).toThrow()
  })
})

describe('降级态工作区可达判据 · canAccessWorkspace', () => {
  it('enabled=true 时即使 degraded=true 也可进入 /agents', () => {
    expect(canAccessWorkspace(true, true)).toBe(true)
    // 红先证：反事实（降级阻止进入）必须抛错
    expect(() => expect(canAccessWorkspace(true, true)).toBe(false)).toThrow()
  })

  it('enabled=false（chatbox）时不可达（守卫语义不变）', () => {
    expect(canAccessWorkspace(false, true)).toBe(false)
    expect(canAccessWorkspace(false, false)).toBe(false)
    // 红先证：反事实（chatbox 可达）必须抛错
    expect(() => expect(canAccessWorkspace(false, true)).toBe(true)).toThrow()
  })
})

describe('组件源码 · 不得回退降级冻结表达式（静态）', () => {
  it('MadokaSwitch 使用 isEnterLocked，且不再含 degraded && !enabled', () => {
    const src = read(SWITCH_SRC)
    expect(src).toContain('isEnterLocked(')
    expect(src).not.toContain('degraded && !enabled')
    // 降级提示锚/标题保留
    expect(src).toContain('data-madoka-degraded')
    expect(src).toContain('eureka.localFallback.degradedNotice')
  })

  it('MadokaRuntime 使用 canAccessWorkspace，且不再含 enabled && !degraded', () => {
    const src = read(RUNTIME_SRC)
    expect(src).toContain('canAccessWorkspace(')
    expect(src).not.toContain('enabled && !degraded')
    // 红先证：反事实（仍保留冻结表达式）必须抛错
    expect(() => expect(src).not.toContain('canAccessWorkspace(')).toThrow()
  })
})
