/**
 * f26 W4-M1b WP7 · `config/agent.ts` madoka 门控纯逻辑单测（jsdom project，不渲染 React）。
 *
 * 覆盖（WP7 empty-model-exemption）：
 * - chat 态（madoka 关闭）不提供 eureka agent 类型；eureka 态提供；
 * - 编辑既有 eureka agent（残值）时仍保留其选项以便显示；
 * - 空 model 豁免只在 eureka 态生效（chat 态一律要求 model）；
 * - 红先证：反事实（chat 态仍出现 eureka）必须失败。
 */
import { isAgentModelOptional, resolveAgentTypeOptions } from '@renderer/config/agent'
import { describe, expect, it } from 'vitest'

const RED_FIRST = process.env.F26_RED_FIRST === '1'

describe('resolveAgentTypeOptions (madoka gate)', () => {
  it('eureka 态提供 eureka agent 类型', () => {
    const values = resolveAgentTypeOptions(true).map((o) => o.value)
    expect(values).toContain('code-agent')
    expect(values).toContain('eureka')
  })

  it('chat 态隐藏 eureka agent 类型（纯 chatbox）', () => {
    const values = resolveAgentTypeOptions(false).map((o) => o.value)
    expect(values).toEqual(['code-agent'])
  })

  it('编辑既有 eureka 残值时仍保留其选项（仅显示，不新造入口）', () => {
    const values = resolveAgentTypeOptions(false, 'eureka').map((o) => o.value)
    expect(values).toContain('eureka')
  })

  it('三档顺序无关：code-agent 恒在首位', () => {
    expect(resolveAgentTypeOptions(true)[0].value).toBe('code-agent')
  })
})

describe('isAgentModelOptional (empty-model-exemption)', () => {
  it('eureka + madoka 开 → 空 model 豁免', () => {
    expect(isAgentModelOptional('eureka', true)).toBe(true)
  })

  it('eureka + chat → 不豁免（要求 model）', () => {
    expect(isAgentModelOptional('eureka', false)).toBe(false)
  })

  it('非 eureka 类型恒不豁免', () => {
    expect(isAgentModelOptional('code-agent', true)).toBe(false)
    expect(isAgentModelOptional('code-agent', false)).toBe(false)
  })

  it('红先证：反事实（chat 态仍出现 eureka / 仍豁免）必须失败', () => {
    if (!RED_FIRST) return
    const values = resolveAgentTypeOptions(false).map((o) => o.value)
    expect(values).toContain('eureka')
  })
})
