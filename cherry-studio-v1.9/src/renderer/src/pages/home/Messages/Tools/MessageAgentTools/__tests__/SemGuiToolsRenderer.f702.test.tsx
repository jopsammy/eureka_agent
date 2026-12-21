/**
 * S1-GUI 补测叶 · GUI-107 SkillTool / GUI-109 UnknownToolRenderer（renderer-browser 真 Chromium）。
 *
 * 两个渲染器返回 antd Collapse item（label + children）。**关键**：它们内部调用 useTranslation，
 * 必须在组件渲染体内调用（不得当纯函数直调，否则 Invalid hook call）。故用 Harness 组件在 render
 * 期调用，再交给 Collapse 真渲染。
 *
 * 断言钉消费方语义：
 * - SkillTool：skill 名进 header；args 区块渲染参数；output 字符串进输出区。
 * - UnknownToolRenderer：mcp__ 前缀规范为 `server:tool`；MCP CallToolResult 文本抽取渲染；
 *   无 input/output 时展示 noData 兜底。
 *
 * 红先证（反事实）：把断言指向不存在的 skill 名/文本 → 渲染树零命中必败，证明断言有区分力。
 */
import { cleanup, render, screen } from '@testing-library/react'
import { Collapse } from 'antd'
import i18n from 'i18next'
import { afterEach, beforeAll, describe, expect, it } from 'vitest'

import { SkillTool } from '../SkillTool'
import { UnknownToolRenderer } from '../UnknownToolRenderer'

beforeAll(async () => {
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

afterEach(() => cleanup())

type Item = ReturnType<typeof SkillTool> | ReturnType<typeof UnknownToolRenderer>

function ItemHarness({ factory }: { factory: () => Item }) {
  const item = factory()
  return <Collapse items={[item as any]} defaultActiveKey={[String((item as any).key)]} />
}

const renderSkill = (props: Parameters<typeof SkillTool>[0]) =>
  render(<ItemHarness factory={() => SkillTool(props)} />)
const renderUnknown = (props: Parameters<typeof UnknownToolRenderer>[0]) =>
  render(<ItemHarness factory={() => UnknownToolRenderer(props)} />)

describe('GUI-107 SkillTool 技能调用卡', () => {
  it('header 含 skill 名；args 与 output 透传到展开区', () => {
    renderSkill({
      input: { skill: 'mdlt-machinery', args: '--recipe demo' },
      output: 'skill-output-line'
    })
    expect(screen.getAllByText(/mdlt-machinery/).length).toBeGreaterThan(0)
    expect(screen.getByText('--recipe demo')).toBeTruthy()
    expect(screen.getByText('skill-output-line')).toBeTruthy()
  })

  it('无 input/args/output 时仍产出一条 Collapse item 且不抛', () => {
    renderSkill({})
    expect(document.body.textContent).toContain('message.tools.labels.skill')
  })
})

describe('GUI-109 UnknownToolRenderer 未知工具兜底', () => {
  it('mcp__ 工具名规范为 server:tool，并抽取 MCP 文本输出', () => {
    renderUnknown({
      toolName: 'mcp__fs__read_file',
      input: { path: '/tmp/x' },
      output: { content: [{ type: 'text', text: 'hello-mcp' }] }
    })
    expect(screen.getAllByText(/fs:read_file/).length).toBeGreaterThan(0)
    expect(screen.getByText('hello-mcp')).toBeTruthy()
    expect(screen.getByText('/tmp/x')).toBeTruthy()
  })

  it('普通未知工具名原样展示', () => {
    renderUnknown({ toolName: 'weird_tool', input: { a: 1 }, output: 'ok' })
    expect(screen.getAllByText(/weird_tool/).length).toBeGreaterThan(0)
  })

  it('无 input 且无 output 时展示 noData 兜底', () => {
    renderUnknown({ toolName: 'empty_tool' })
    expect(document.body.textContent).toContain('message.tools.noData')
  })
})
