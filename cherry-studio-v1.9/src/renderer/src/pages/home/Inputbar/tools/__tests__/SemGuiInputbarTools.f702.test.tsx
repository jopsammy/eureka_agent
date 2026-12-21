/**
 * S1-GUI 补测叶 · GUI-078 slash 命令菜单 / GUI-079 输入栏工具族（renderer-browser）。
 *
 * 断言钉消费方语义：
 * - GUI-078：slash_commands 工具 rootMenu 在有命令时产出一级菜单；点开后面板列出命令；
 *   选中命令 -> onTextChange 注入命令文本；无命令时根菜单为空。
 * - GUI-079：工具族注册表加载后含附件/资源/MCP/思考/新话题等代表工具，且每个定义结构合法
 *   （key + 可渲染 render/label）；slash_commands 仅 Session scope 可见（Chat scope 不出现）。
 */
import { describe, expect, it, vi } from 'vitest'

import { getAllTools, getTool, getToolsForScope } from '..'
import { TopicType } from '../../types'

const t = ((key: string, fallback?: string) => fallback ?? key) as any

function makeContext(commands: Array<{ command: string; description?: string }>) {
  const captured: { updater?: (prev: string) => string } = {}
  const onTextChange = vi.fn((updater: (prev: string) => string) => {
    captured.updater = updater
  })
  const controller = { close: vi.fn(), open: vi.fn(), isOpen: false } as any
  const context = {
    scope: TopicType.Session,
    assistant: {} as any,
    model: {} as any,
    session: { slashCommands: commands },
    state: {},
    actions: { onTextChange },
    quickPanel: { registerRootMenu: vi.fn(() => () => {}), registerTrigger: vi.fn(() => () => {}) },
    quickPanelController: controller,
    t
  } as any
  return { context, onTextChange, controller, captured }
}

const tick = () => new Promise((r) => setTimeout(r, 5))

describe('GUI-078 slash command menu', () => {
  it('with commands: rootMenu yields one parent item; selecting a command injects text', async () => {
    const slash = getTool('slash_commands')!
    expect(slash).toBeTruthy()
    const { context, controller, captured } = makeContext([
      { command: '/clear', description: 'Clear' },
      { command: '/compact' }
    ])

    const items = slash.quickPanel!.rootMenu!.createMenuItems(context)
    expect(items.length).toBe(1)
    expect(items[0].isMenu).toBe(true)

    items[0].action!(context, items[0] as any)
    expect(controller.close).toHaveBeenCalled()
    await tick()
    expect(controller.open).toHaveBeenCalledTimes(1)
    const panelArg = controller.open.mock.calls[0][0]
    expect(panelArg.list.map((l: any) => l.label)).toEqual(['/clear', '/compact'])

    panelArg.list[0].action()
    expect(captured.updater).toBeTypeOf('function')
    expect(captured.updater!('').trim()).toBe('/clear')
  })

  it('without commands: rootMenu yields no item', () => {
    const slash = getTool('slash_commands')!
    const { context } = makeContext([])
    expect(slash.quickPanel!.rootMenu!.createMenuItems(context)).toEqual([])
  })

  it('trigger handler: with commands opens panel listing them', () => {
    const slash = getTool('slash_commands')!
    const { context, controller } = makeContext([{ command: '/help' }])
    const handler = slash.quickPanel!.triggers![0].createHandler(context)
    handler()
    expect(controller.open).toHaveBeenCalledTimes(1)
    expect(controller.open.mock.calls[0][0].list.map((l: any) => l.label)).toEqual(['/help'])
  })
})

describe('GUI-079 inputbar tool family registry contract', () => {
  const FAMILY = [
    'attachment', // attachment
    'resource_panel', // resource
    'mcp_tools', // MCP tools
    'thinking', // thinking
    'new_topic', // new topic
    'slash_commands'
  ]

  it('representative tools registered with valid definition shape', () => {
    const tools = getAllTools()
    const keys = tools.map((x) => x.key)
    for (const key of FAMILY) {
      expect(keys).toContain(key)
      const def = getTool(key)!
      expect(def.key).toBe(key)
      expect(def.render === null || typeof def.render === 'function').toBe(true)
      expect(def.label === undefined || typeof def.label === 'string' || typeof def.label === 'function').toBe(true)
    }
  })

  it('slash_commands visible only in Session scope; absent in Chat scope', () => {
    const model = { id: 'deepseek-flash', name: 'DeepSeek', provider: 'deepseek' } as any
    const assistant = { id: 'a1', name: 'agent', model, settings: {} } as any
    const ctx = { assistant, model }
    const sessionKeys = getToolsForScope(TopicType.Session, ctx).map((x) => x.key)
    const chatKeys = getToolsForScope(TopicType.Chat, ctx).map((x) => x.key)
    expect(sessionKeys).toContain('slash_commands')
    expect(chatKeys).not.toContain('slash_commands')
  })
})
