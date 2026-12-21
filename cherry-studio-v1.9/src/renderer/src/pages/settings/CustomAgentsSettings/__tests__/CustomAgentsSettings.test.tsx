/**
 * f45 P10 · 自定义代理设置页组件测试（renderer jsdom project；AGENTS §4.8 U-3=A 纯逻辑例外）。
 *
 * 数据层真实：mock `window.api.eurekaAgents`（list/get/create/update/remove/tools）；
 * i18n 用真实 zh-cn 资源（禁止裸 key 上屏）。断言只看消费方语义（data-* 锚 + 文本 + 调用载荷）。
 *
 * 覆盖：list/空态/loading；新建 create 载荷 + markdown frontmatter round-trip；编辑先 get 拉全文再
 * update；删除确认 remove；lock_model/restrict_tools 联动；模型/工具下拉来自 catalog；API 失败可见。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { parse as parseYaml } from 'yaml'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'

import AgentEditorDrawer from '../AgentEditorDrawer'
import { buildVariantOptionsForModel, customAgentToMarkdown } from '../hooks'
import CustomAgentsSettings from '../index'
import {
  type AgentCatalog,
  type CustomAgent,
  createEmptyCustomAgent,
  type EurekaAgentRecord,
  type ProviderCatalogEntry
} from '../types'

vi.mock('@renderer/hooks/useProvider', () => ({
  useProviders: () => ({
    providers: [
      {
        id: 'deepseek',
        name: 'DeepSeek',
        models: [{ id: 'deepseek-flash', name: 'DeepSeek Flash' }]
      }
    ]
  })
}))

const q = (container: HTMLElement, selector: string): HTMLElement | null =>
  container.querySelector(selector) as HTMLElement | null

const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: zhCn } },
    interpolation: { escapeValue: false }
  })
})

const record = (overrides: Partial<EurekaAgentRecord> = {}): EurekaAgentRecord => ({
  id: 'demo-agent',
  description: 'demo description',
  mode: 'primary',
  model: null,
  variant: null,
  prompt: 'FULL PROMPT BODY',
  permission: {},
  eureka: { lock_model: false, lock_variant: false, restrict_tools: false, allowed_tools: [] },
  file: '/tmp/demo-agent.md',
  extra: {},
  ...overrides
})

const DEEPSEEK_PROVIDER: ProviderCatalogEntry = {
  models: ['deepseek-flash'],
  variants: ['low', 'medium', 'high', 'xhigh', 'max'],
  default_variant: null,
  unknown_variant_policy: 'fallback'
}

const defaultCatalog = (): AgentCatalog => ({
  modelOptions: [{ value: 'deepseek/deepseek-flash', label: 'deepseek-flash (deepseek)' }],
  toolOptions: [
    { value: 'read', label: 'read' },
    { value: 'write', label: 'write' }
  ],
  variantOptions: buildVariantOptionsForModel({}, ''),
  providers: { deepseek: DEEPSEEK_PROVIDER },
  loading: false,
  error: null,
  catalogError: null
})

const draftAgent = (): CustomAgent => ({
  ...createEmptyCustomAgent(),
  id: 'demo-agent',
  description: 'demo description',
  mode: 'subagent'
})

let list: ReturnType<typeof vi.fn>
let get: ReturnType<typeof vi.fn>
let create: ReturnType<typeof vi.fn>
let update: ReturnType<typeof vi.fn>
let remove: ReturnType<typeof vi.fn>
let tools: ReturnType<typeof vi.fn>
let catalog: ReturnType<typeof vi.fn>

const success = <T,>(data: T, status = 200): { success: true; status: number; data: T } => ({
  success: true,
  status,
  data
})
const failure = (status: number, message: string): { success: false; status: number; error: { code: string; message: string } } => ({
  success: false,
  status,
  error: { code: 'agent_request_failed', message }
})

beforeEach(() => {
  // 列表摘要无 prompt（真实核行为）；编辑时须经 get(id) 拉全文。
  list = vi.fn(async () => success({ agents: [record({ prompt: undefined })], errors: [] }))
  get = vi.fn(async () => success(record()))
  create = vi.fn(async () => success(record({ id: 'created' }), 201))
  update = vi.fn(async () => success(record()))
  remove = vi.fn(async () => success(null, 204))
  tools = vi.fn(async () =>
    success({
      tools: [
        { name: 'read', description: 'read tool' },
        { name: 'write', description: 'write tool' }
      ]
    })
  )
  catalog = vi.fn(async () => success({ providers: { deepseek: DEEPSEEK_PROVIDER } }))
  vi.stubGlobal('api', { eurekaAgents: { list, get, create, update, remove, tools, catalog } })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const renderPage = () =>
  render(
    <I18nextProvider i18n={i18nInstance}>
      <CustomAgentsSettings />
    </I18nextProvider>
  )

const renderDrawer = (
  options: {
    agent?: CustomAgent | null
    catalog?: AgentCatalog
    error?: string | null
    onSave?: (agent: CustomAgent) => Promise<void>
    onDelete?: (id: string) => Promise<boolean>
    onClose?: () => void
  } = {}
) => {
  const onSave = options.onSave ?? vi.fn(async () => {})
  const onDelete = options.onDelete ?? vi.fn(async () => true)
  const onClose = options.onClose ?? vi.fn()
  const { container } = render(
    <I18nextProvider i18n={i18nInstance}>
      <AgentEditorDrawer
        open
        agent={options.agent ?? null}
        catalog={options.catalog ?? defaultCatalog()}
        error={options.error ?? null}
        onClose={onClose}
        onSave={onSave}
        onDelete={onDelete}
      />
    </I18nextProvider>
  )
  return { container, onSave, onDelete, onClose }
}

describe('页面 · 清单 / 空态 / loading / 无裸 key', () => {
  it('list 返回记录 → 渲染行且页面无裸 i18n key', async () => {
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    expect(container.querySelector('[data-f45-agent-id="demo-agent"]')?.textContent).toBe('demo-agent')
    expect(container.textContent ?? '').toContain(zhCn.settings.eureka.agents.title)
    expect(container.textContent ?? '').not.toContain('settings.eureka.agents.')

    // 红先证：空态锚不应存在
    expect(() => expect(q(container, '[data-f45-agent-empty]')).not.toBeNull()).toThrow()
  })

  it('list 为空 → 展示空态', async () => {
    list.mockResolvedValueOnce(success({ agents: [], errors: [] }))
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-empty]')).not.toBeNull())
    expect(q(container, '[data-f45-agent-empty]')?.textContent).toContain(zhCn.settings.eureka.agents.empty)
  })

  it('list 未返回时展示 loading', () => {
    list.mockReturnValueOnce(new Promise(() => {}))
    tools.mockReturnValueOnce(new Promise(() => {}))
    const { container } = renderPage()
    expect(q(container, '[data-f45-agents-loading]')).not.toBeNull()
  })
})

describe('页面 · 新建保存（create 载荷 + markdown round-trip）', () => {
  it('新建填表保存 → create({id,content})，frontmatter 可 round-trip', async () => {
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-action="new"]') as HTMLElement)
    expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull()

    fireEvent.change(q(container, '[data-f45-field="id"]') as HTMLElement, { target: { value: 'my-agent' } })
    fireEvent.change(q(container, '[data-f45-field="description"]') as HTMLElement, {
      target: { value: 'my description' }
    })
    fireEvent.change(q(container, '[data-f45-field="prompt"]') as HTMLElement, {
      target: { value: 'You are a helper.' }
    })
    fireEvent.click(q(container, '[data-f45-field="lock_model"]') as HTMLElement)
    fireEvent.change(q(container, '[data-f45-field="model"]') as HTMLElement, {
      target: { value: 'deepseek/deepseek-flash' }
    })
    fireEvent.change(q(container, '[data-f45-field="variant"]') as HTMLElement, { target: { value: 'high' } })

    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(create).toHaveBeenCalledTimes(1))
    const payload = create.mock.calls[0][0] as { id: string; content: string }
    expect(payload.id).toBe('my-agent')
    expect(update).not.toHaveBeenCalled()

    const frontmatter = parseYaml(payload.content.split('---')[1]) as {
      description: string
      mode: string
      model?: string
      variant?: string
      eureka: { lock_model: boolean; lock_variant: boolean; restrict_tools: boolean; allowed_tools: string[] }
    }
    expect(frontmatter.description).toBe('my description')
    expect(frontmatter.mode).toBe('primary')
    expect(frontmatter.model).toBe('deepseek/deepseek-flash')
    expect(frontmatter.variant).toBe('high')
    expect(frontmatter.eureka.lock_model).toBe(true)
    expect(frontmatter.eureka.lock_variant).toBe(true)
    expect(frontmatter.eureka.allowed_tools).toEqual([])
    expect(payload.content).toContain('You are a helper.')

    // 红先证：content 不应包含 id 进 frontmatter
    expect(() => expect(payload.content.split('---')[1]).toContain('my-agent')).toThrow()
  })
})

describe('页面 · 编辑保存（先 get 全文再 update）', () => {
  it('点击编辑先 get(id) 拉全文，保存走 update 且保留 prompt', async () => {
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-agent-edit="demo-agent"]') as HTMLElement)
    await waitFor(() => expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull())
    expect(get).toHaveBeenCalledWith('demo-agent')
    const prompt = q(container, '[data-f45-field="prompt"]') as HTMLTextAreaElement
    expect(prompt.value).toBe('FULL PROMPT BODY')

    fireEvent.change(q(container, '[data-f45-field="description"]') as HTMLElement, {
      target: { value: 'edited description' }
    })
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(update).toHaveBeenCalledTimes(1))
    const payload = update.mock.calls[0][0] as { id: string; content: string }
    expect(payload.id).toBe('demo-agent')
    expect(payload.content).toContain('FULL PROMPT BODY')
    expect(payload.content).toContain('edited description')
    expect(create).not.toHaveBeenCalled()
  })
})

describe('页面 · 删除确认 → remove', () => {
  it('确认删除触发 remove(id) 并关闭抽屉', async () => {
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-agent-edit="demo-agent"]') as HTMLElement)
    await waitFor(() => expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-action="delete-open"]') as HTMLElement)
    expect(q(container, '[data-f45-delete-confirm="open"]')).not.toBeNull()
    fireEvent.click(q(container, '[data-f45-action="delete-confirm"]') as HTMLElement)

    await waitFor(() => expect(remove).toHaveBeenCalledWith('demo-agent'))
    await waitFor(() => expect(q(container, '[data-f45-agent-drawer]')).toBeNull())
  })
})

describe('F1 · get 失败不打开抽屉（防摘要覆盖）', () => {
  it('get 失败 → 仅显示错误，不打开抽屉', async () => {
    get.mockResolvedValueOnce(failure(404, 'agent 不存在'))
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-agent-edit="demo-agent"]') as HTMLElement)

    await waitFor(() => expect(q(container, '[data-f45-agents-error]')).not.toBeNull())
    expect(q(container, '[data-f45-agents-error]')?.textContent).toContain('agent 不存在')
    expect(q(container, '[data-f45-agent-drawer]')).toBeNull()
    expect(q(container, '[data-f45-field="prompt"]')).toBeNull()
  })
})

describe('F2 · 未管理 frontmatter 保留', () => {
  it('temperature/top_p/steps/hidden/color/permission/extra 编辑保存后不变', async () => {
    const summary = record({
      prompt: undefined,
      description: 'orig desc',
      temperature: 0.3,
      top_p: 0.9,
      steps: 12,
      hidden: true,
      color: 'red',
      permission: { edit: 'ask', bash: 'deny' },
      extra: { custom_key: 'keep-me' }
    })
    list.mockResolvedValueOnce(success({ agents: [summary], errors: [] }))
    get.mockResolvedValueOnce(success({ ...summary, prompt: 'BODY' }))

    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-agent-edit="demo-agent"]') as HTMLElement)
    await waitFor(() => expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull())

    fireEvent.change(q(container, '[data-f45-field="description"]') as HTMLElement, {
      target: { value: 'edited desc' }
    })
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(update).toHaveBeenCalledTimes(1))
    const payload = update.mock.calls[0][0] as { id: string; content: string }
    const fm = parseYaml(payload.content.split('---')[1]) as Record<string, unknown>

    expect(fm.description).toBe('edited desc')
    expect(fm.temperature).toBe(0.3)
    expect(fm.top_p).toBe(0.9)
    expect(fm.steps).toBe(12)
    expect(fm.hidden).toBe(true)
    expect(fm.color).toBe('red')
    expect(fm.permission).toEqual({ edit: 'ask', bash: 'deny' })
    expect(fm.custom_key).toBe('keep-me')
    // 受管 / 非 frontmatter 字段不得泄漏进 frontmatter
    expect(fm.id).toBeUndefined()
    expect(fm.file).toBeUndefined()
    expect(fm.prompt).toBeUndefined()
    expect(payload.content).toContain('BODY')
  })
})

describe('F5 · id 前置校验', () => {
  it('空白 id 保存 → 不发 create/update IPC，显示本地错误', async () => {
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-action="new"]') as HTMLElement)
    fireEvent.change(q(container, '[data-f45-field="id"]') as HTMLElement, { target: { value: '   ' } })
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(q(container, '[data-f45-drawer-error]')).not.toBeNull())
    expect(q(container, '[data-f45-drawer-error]')?.textContent).toContain(
      zhCn.settings.eureka.agents.idRequired
    )
    expect(create).not.toHaveBeenCalled()
    expect(update).not.toHaveBeenCalled()
    expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull()
  })
})

describe('抽屉 · lock_model / restrict_tools 联动', () => {
  it('lock_model 关→模型/档位禁用，开→可用', () => {
    const { container } = renderDrawer({ agent: draftAgent() })
    const lock = q(container, '[data-f45-field="lock_model"]') as HTMLInputElement
    const model = q(container, '[data-f45-field="model"]') as HTMLSelectElement
    const variant = q(container, '[data-f45-field="variant"]') as HTMLSelectElement

    expect(lock.checked).toBe(false)
    expect(model.disabled).toBe(true)
    expect(variant.disabled).toBe(true)

    fireEvent.click(lock)
    expect(model.disabled).toBe(false)
    expect(variant.disabled).toBe(false)
  })

  it('restrict_tools 关→无多选，开→catalog 工具多选出现', () => {
    const { container } = renderDrawer({ agent: draftAgent() })
    const restrict = q(container, '[data-f45-field="restrict_tools"]') as HTMLInputElement
    expect(q(container, '[data-f45-tools-multiselect]')).toBeNull()

    fireEvent.click(restrict)
    expect(q(container, '[data-f45-tools-multiselect]')).not.toBeNull()
    expect(container.querySelectorAll('[data-f45-tool-option]').length).toBe(2)
    expect(q(container, '[data-f45-tool-option="read"]')).not.toBeNull()
  })

  it('模型/档位选项来自 catalog（variant 按 model 派生）', () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash' }
    const { container } = renderDrawer({ agent })
    const model = q(container, '[data-f45-field="model"]') as HTMLSelectElement
    const values = Array.from(model.options).map((option) => option.value)
    expect(values).toContain('deepseek/deepseek-flash')

    const variant = q(container, '[data-f45-field="variant"]') as HTMLSelectElement
    const variantValues = Array.from(variant.options).map((option) => option.value)
    expect(variantValues).toEqual(['', 'low', 'medium', 'high', 'xhigh', 'max'])
  })
})

const PLAIN_PROVIDER: ProviderCatalogEntry = {
  models: ['plain-model'],
  variants: [],
  default_variant: null,
  unknown_variant_policy: 'fallback'
}

const catalogWithTwoModels = (): AgentCatalog => ({
  ...defaultCatalog(),
  modelOptions: [
    { value: 'deepseek/deepseek-flash', label: 'deepseek-flash (deepseek)' },
    { value: 'plain/plain-model', label: 'plain-model (plain)' }
  ],
  providers: { deepseek: DEEPSEEK_PROVIDER, plain: PLAIN_PROVIDER }
})

describe('抽屉 · variant 按 model 派生与合法性', () => {
  it('切换 model → variant 选项随之派生（无 variants 只剩空串）', () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash' }
    const { container } = renderDrawer({ agent, catalog: catalogWithTwoModels() })
    const model = q(container, '[data-f45-field="model"]') as HTMLSelectElement
    const variant = q(container, '[data-f45-field="variant"]') as HTMLSelectElement

    expect(Array.from(variant.options).map((option) => option.value)).toEqual([
      '',
      'low',
      'medium',
      'high',
      'xhigh',
      'max'
    ])

    fireEvent.change(model, { target: { value: 'plain/plain-model' } })
    expect(Array.from(variant.options).map((option) => option.value)).toEqual([''])
  })

  it('无 variants 的 model → 只给 provider 默认（空串）', () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'plain/plain-model' }
    const { container } = renderDrawer({ agent, catalog: catalogWithTwoModels() })
    const variant = q(container, '[data-f45-field="variant"]') as HTMLSelectElement
    expect(Array.from(variant.options).map((option) => option.value)).toEqual([''])
  })

  it('旧非法 variant 不在选项内 → 阻止保存并显示错误', async () => {
    const noMaxCatalog: AgentCatalog = {
      ...defaultCatalog(),
      providers: { deepseek: { ...DEEPSEEK_PROVIDER, variants: ['low', 'high'] } }
    }
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash', variant: 'max' }
    const onSave = vi.fn(async () => {})
    const { container } = renderDrawer({ agent, catalog: noMaxCatalog, onSave })

    expect(q(container, '[data-f45-variant-invalid]')).not.toBeNull()
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(q(container, '[data-f45-drawer-error]')).not.toBeNull())
    expect(q(container, '[data-f45-drawer-error]')?.textContent).toContain(
      zhCn.settings.eureka.agents.hints.variantInvalidSave
    )
    expect(onSave).not.toHaveBeenCalled()
  })

  it('「修复为默认」→ variant 置空，随后可保存', async () => {
    const noMaxCatalog: AgentCatalog = {
      ...defaultCatalog(),
      providers: { deepseek: { ...DEEPSEEK_PROVIDER, variants: ['low', 'high'] } }
    }
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash', variant: 'max' }
    const onSave = vi.fn(async (_agent: CustomAgent) => {})
    const { container } = renderDrawer({ agent, catalog: noMaxCatalog, onSave })

    fireEvent.click(q(container, '[data-f45-action="variant-fix-default"]') as HTMLElement)
    expect(q(container, '[data-f45-variant-invalid]')).toBeNull()

    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)
    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    expect(onSave.mock.calls[0][0].variant).toBe('')
  })
})

describe('抽屉 · 锁变体保存语义（lock_variant 仅在 lock_model 且有 variant 时写出）', () => {
  it("lock_model=true + variant='' → eureka.lock_variant=false 且无 variant 行", () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash', variant: '' }
    const md = customAgentToMarkdown(agent)
    const fm = parseYaml(md.split('---')[1]) as {
      variant?: string
      eureka: { lock_model: boolean; lock_variant: boolean }
    }
    expect(fm.eureka.lock_model).toBe(true)
    expect(fm.eureka.lock_variant).toBe(false)
    expect(fm.variant).toBeUndefined()
    // 红先证：不得写出空 variant 行（parse 后 variant 键不存在）
    expect(() => expect(fm.variant).toBeDefined()).toThrow()
  })

  it("lock_model=true + variant='max' → eureka.lock_variant=true 且 variant: max", () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash', variant: 'max' }
    const md = customAgentToMarkdown(agent)
    const fm = parseYaml(md.split('---')[1]) as {
      variant?: string
      eureka: { lock_model: boolean; lock_variant: boolean }
    }
    expect(fm.eureka.lock_variant).toBe(true)
    expect(fm.variant).toBe('max')
  })

  it('锁模型 + 空 variant → 显示提示且允许保存', async () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'deepseek/deepseek-flash', variant: '' }
    const onSave = vi.fn(async (_agent: CustomAgent) => {})
    const { container } = renderDrawer({ agent, onSave })

    expect(q(container, '[data-f45-variant-notselected-hint]')).not.toBeNull()
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    expect(onSave.mock.calls[0][0].variant).toBe('')
  })

  it('无 variants 的 model → 显示「无可用 variant」提示', () => {
    const agent: CustomAgent = { ...draftAgent(), lock_model: true, model: 'plain/plain-model', variant: '' }
    const { container } = renderDrawer({ agent, catalog: catalogWithTwoModels() })
    expect(q(container, '[data-f45-variant-unavailable-hint]')).not.toBeNull()
    expect(q(container, '[data-f45-variant-notselected-hint]')).toBeNull()
  })
})

describe('抽屉 · 删除确认', () => {
  it('编辑态可打开/取消删除确认且抽屉仍开', () => {
    const { container } = renderDrawer({ agent: draftAgent() })
    expect(q(container, '[data-f45-delete-confirm]')).toBeNull()

    fireEvent.click(q(container, '[data-f45-action="delete-open"]') as HTMLElement)
    expect(q(container, '[data-f45-delete-confirm]')).not.toBeNull()

    fireEvent.click(q(container, '[data-f45-action="delete-cancel"]') as HTMLElement)
    expect(q(container, '[data-f45-delete-confirm]')).toBeNull()
    expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull()
  })

  it('确认删除触发 onDelete(id) 并关闭', async () => {
    const onDelete = vi.fn(async () => true)
    const onClose = vi.fn()
    const { container } = renderDrawer({ agent: draftAgent(), onDelete, onClose })

    fireEvent.click(q(container, '[data-f45-action="delete-open"]') as HTMLElement)
    fireEvent.click(q(container, '[data-f45-action="delete-confirm"]') as HTMLElement)

    await waitFor(() => expect(onDelete).toHaveBeenCalledWith('demo-agent'))
    await waitFor(() => expect(onClose).toHaveBeenCalled())
  })
})

describe('失败 fail-loud（不假绿）', () => {
  it('list 失败 → 展示错误，不渲染行', async () => {
    list.mockResolvedValueOnce(failure(503, '桥不可达'))
    const { container } = renderPage()

    await waitFor(() => expect(q(container, '[data-f45-agents-error]')).not.toBeNull())
    expect(q(container, '[data-f45-agents-error]')?.textContent).toContain('桥不可达')
    expect(container.querySelectorAll('[data-f45-agent-row]').length).toBe(0)
  })

  it('tools 失败 → catalog 错误可见，工具多选为空并提示', async () => {
    tools.mockResolvedValueOnce(failure(503, '工具服务不可用'))
    const { container } = renderPage()

    await waitFor(() => expect(q(container, '[data-f45-catalog-error]')).not.toBeNull())
    expect(q(container, '[data-f45-catalog-error]')?.textContent).toContain('工具服务不可用')

    fireEvent.click(q(container, '[data-f45-action="new"]') as HTMLElement)
    fireEvent.click(q(container, '[data-f45-field="restrict_tools"]') as HTMLElement)
    expect(container.querySelectorAll('[data-f45-tool-option]').length).toBe(0)
    expect(q(container, '[data-f45-tools-error]')).not.toBeNull()
  })

  it('provider catalog 加载失败 → 展示 catalog 错误（fail-loud）', async () => {
    catalog.mockResolvedValueOnce(failure(503, 'catalog 服务不可用'))
    const { container } = renderPage()

    await waitFor(() => expect(q(container, '[data-f45-provider-catalog-error]')).not.toBeNull())
    expect(q(container, '[data-f45-provider-catalog-error]')?.textContent).toContain('catalog 服务不可用')
  })

  it('create 失败 → 抽屉报错且保持打开', async () => {
    create.mockResolvedValueOnce(failure(400, '非法 md'))
    const { container } = renderPage()
    await waitFor(() => expect(q(container, '[data-f45-agent-row="demo-agent"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-action="new"]') as HTMLElement)
    fireEvent.change(q(container, '[data-f45-field="id"]') as HTMLElement, { target: { value: 'bad-agent' } })
    fireEvent.click(q(container, '[data-f45-action="save"]') as HTMLElement)

    await waitFor(() => expect(q(container, '[data-f45-drawer-error]')).not.toBeNull())
    expect(q(container, '[data-f45-drawer-error]')?.textContent).toContain('非法 md')
    expect(q(container, '[data-f45-agent-drawer="open"]')).not.toBeNull()
  })
})
