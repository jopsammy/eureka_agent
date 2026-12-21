/**
 * f45 · P11 —— 输入栏「自定义代理」纯逻辑 / 纯组件验收（jsdom renderer project；
 * AGENTS §4.8 U-3=A 例外：不挂载真实 InputbarCore / 不依赖浏览器）。
 *
 * 覆盖：
 *  1. list 成功 → primary/all 出现、subagent/hidden 过滤；空态 / 错误可见；
 *  2. 选 agent → bind({sessionId, agent}) + badge 出现；再点已选项 → bind eureka + badge 消失；
 *  3. running=true → 按钮 disabled、弹层不开、bindAgent 直接拒绝（V3 冻结，不调 IPC）；
 *  4. busy 409 → 错误码 EUREKA_SESSION_CONFLICT 可见，不假成功；
 *  5. 切会话：A 绑定 → B 显示 eureka（不泄漏）→ 回 A 恢复 A；
 *  6. 失败 envelope（success:false）→ 展示错误，不假成功。
 *
 * 真实 Chromium / MDLT 端到端归 B6（f45_gui_inputbar_agent）。
 */
import { act, cleanup, fireEvent, render, renderHook, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import type { FC } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import zhCn from '@renderer/i18n/locales/zh-cn.json'
import {
  __resetCustomAgentBindingStore,
  getBoundAgent,
  useEurekaAgents,
  useSessionCustomAgent
} from '@renderer/hooks/agents/useEurekaAgents'

import { CustomAgentControl, useCustomAgentPicker } from '../CustomAgentPicker'

const q = (container: HTMLElement, selector: string): HTMLElement | null =>
  container.querySelector(selector) as HTMLElement | null

const success = <T,>(data: T, status = 200): { success: true; status: number; data: T } => ({
  success: true,
  status,
  data
})

const failure = (
  status: number,
  message: string,
  code = 'agent_request_failed'
): { success: false; status: number; error: { code: string; message: string } } => ({
  success: false,
  status,
  error: { code, message }
})

const record = (id: string, mode: string) => ({
  id,
  description: `${id} desc`,
  mode,
  model: null,
  variant: null,
  permission: {},
  eureka: { lock_model: false, lock_variant: false, restrict_tools: false, allowed_tools: [] },
  file: `/tmp/${id}.md`,
  extra: {}
})

const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: zhCn } },
    interpolation: { escapeValue: false }
  })
})

let list: ReturnType<typeof vi.fn>
let bind: ReturnType<typeof vi.fn>

const defaultListData = () => ({
  agents: [record('agent-p', 'primary'), record('agent-s', 'subagent'), record('agent-a', 'all')],
  errors: []
})

beforeEach(() => {
  __resetCustomAgentBindingStore()
  list = vi.fn(async () => success(defaultListData()))
  bind = vi.fn(async () => success({ agent: 'eureka' }))
  vi.stubGlobal('api', { eurekaAgents: { list, bind } })
})

afterEach(() => {
  cleanup()
  __resetCustomAgentBindingStore()
  vi.clearAllMocks()
  vi.unstubAllGlobals()
})

/** 把 hook 结果直接接到控件（badge 默认包含，便于断言）。 */
const Harness: FC<{ sessionId: string | null; running?: boolean }> = ({ sessionId, running = false }) => {
  const controller = useSessionCustomAgent(sessionId, running)
  const state = useCustomAgentPicker(controller)
  return <CustomAgentControl controller={controller} state={state} />
}

const ui = (sessionId: string | null, running = false) => (
  <I18nextProvider i18n={i18nInstance}>
    <Harness sessionId={sessionId} running={running} />
  </I18nextProvider>
)

const renderHarness = (sessionId: string | null, running = false) => render(ui(sessionId, running))

const openPicker = async (container: HTMLElement): Promise<void> => {
  await waitFor(() => expect(q(container, '[data-f45-agent-button]')).not.toBeNull())
  fireEvent.click(q(container, '[data-f45-agent-button]') as HTMLElement)
  await waitFor(() => expect(q(container, '[data-f45-agent-picker]')).not.toBeNull())
}

describe('1. 列表过滤 / 空态 / 错误（V8）', () => {
  it('primary/all 出现，subagent/hidden 过滤', async () => {
    list.mockResolvedValueOnce(success({ agents: [...defaultListData().agents, record('agent-h', 'hidden')], errors: [] }))
    const { result } = renderHook(() => useEurekaAgents())
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.agents.map((a) => a.id)).toEqual(['agent-p', 'agent-a'])
    expect(result.current.error).toBeNull()
  })

  it('空清单 → 弹层空态可见', async () => {
    list.mockResolvedValue(success({ agents: [], errors: [] }))
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-picker-empty]')).not.toBeNull())
    expect(q(container, '[data-f45-agent-picker-empty]')?.textContent).toContain(zhCn.settings.eureka.agents.inputbar.empty)
  })

  it('list 失败 → 弹层错误可见，不渲染选项', async () => {
    list.mockResolvedValue(failure(503, '桥不可达'))
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-picker-error]')).not.toBeNull())
    expect(q(container, '[data-f45-agent-picker-error]')?.textContent).toContain('桥不可达')
    expect(container.querySelectorAll('[data-f45-agent-option]').length).toBe(0)
  })
})

describe('2. 选 = bind + badge；再点已选项 = unbind', () => {
  it('选中 agent → bind({sessionId,agent}) 且 badge 出现；再点同一项 → bind eureka 且 badge 消失', async () => {
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())

    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)
    await waitFor(() => expect(bind).toHaveBeenCalledWith({ sessionId: 's1', agent: 'agent-p' }))
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')?.textContent).toBe('agent-p'))
    // 成功后弹层收起
    expect(q(container, '[data-f45-agent-picker]')).toBeNull()

    // 再次打开 → 点当前已选项 = 解绑（等价选 Eureka 默认）
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())
    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)
    await waitFor(() => expect(bind).toHaveBeenLastCalledWith({ sessionId: 's1', agent: 'eureka' }))
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')).toBeNull())
  })

  it('显式「Eureka（默认）」项也解绑', async () => {
    bind.mockResolvedValue(success({ agent: 'agent-p' }))
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())
    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')?.textContent).toBe('agent-p'))

    await openPicker(container)
    fireEvent.click(q(container, '[data-f45-agent-unbind]') as HTMLElement)
    await waitFor(() => expect(bind).toHaveBeenLastCalledWith({ sessionId: 's1', agent: 'eureka' }))
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')).toBeNull())
  })
})

describe('3. running 冻结（V3）', () => {
  it('按钮 disabled + data-f45-agent-disabled；点击不开弹层、不 bind', async () => {
    const { container } = renderHarness('s1', true)
    await waitFor(() => expect(q(container, '[data-f45-agent-button]')).not.toBeNull())
    const button = q(container, '[data-f45-agent-button]') as HTMLButtonElement
    expect(button.disabled).toBe(true)
    expect(button.getAttribute('data-f45-agent-disabled')).toBe('true')
    expect(button.getAttribute('aria-disabled')).toBe('true')

    fireEvent.click(button)
    expect(q(container, '[data-f45-agent-picker]')).toBeNull()
    expect(bind).not.toHaveBeenCalled()
  })

  it('bindAgent 在 running=true 时直接拒绝且不调 IPC', async () => {
    const { result } = renderHook(() => useSessionCustomAgent('s1', true))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.canChange).toBe(false)

    let res: Awaited<ReturnType<typeof result.current.bindAgent>> | undefined
    await act(async () => {
      res = await result.current.bindAgent('agent-p')
    })
    expect(res?.ok).toBe(false)
    expect(res?.error?.code).toBe('session_busy')
    expect(bind).not.toHaveBeenCalled()
  })
})

describe('4. busy 409 → EUREKA_SESSION_CONFLICT（不假成功）', () => {
  it('hook 归一错误码并透传 message', async () => {
    bind.mockResolvedValueOnce(failure(409, 'session busy', 'agent_conflict'))
    const { result } = renderHook(() => useSessionCustomAgent('s1', false))
    await waitFor(() => expect(result.current.loading).toBe(false))

    let res: Awaited<ReturnType<typeof result.current.bindAgent>> | undefined
    await act(async () => {
      res = await result.current.bindAgent('agent-p')
    })
    expect(res).toEqual({ ok: false, error: { code: 'EUREKA_SESSION_CONFLICT', message: 'session busy' } })
    expect(result.current.boundAgentId).toBe('eureka')
  })

  it('组件可见错误码，badge 不出现', async () => {
    bind.mockResolvedValue(failure(409, 'session busy', 'agent_conflict'))
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())
    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)

    await waitFor(() =>
      expect(q(container, '[data-f45-agent-error]')?.getAttribute('data-f45-agent-error-code')).toBe(
        'EUREKA_SESSION_CONFLICT'
      )
    )
    expect(q(container, '[data-f45-agent-error]')?.textContent).toContain('EUREKA_SESSION_CONFLICT')
    expect(q(container, '[data-f45-agent-badge]')).toBeNull()
  })
})

describe('5. 切会话不泄漏（store 语义）', () => {
  it('A 绑定 → B 显示 eureka → 回 A 恢复 A', async () => {
    const { container, rerender } = renderHarness('A')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())
    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')?.textContent).toBe('agent-p'))
    expect(getBoundAgent('A')).toBe('agent-p')

    rerender(ui('B'))
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')).toBeNull())
    expect(getBoundAgent('B')).toBe('eureka')

    rerender(ui('A'))
    await waitFor(() => expect(q(container, '[data-f45-agent-badge]')?.textContent).toBe('agent-p'))
  })
})

describe('6. 失败 envelope（success:false）不假成功', () => {
  it('bind 失败 → 展示错误信息与错误码，badge 不出现', async () => {
    bind.mockResolvedValue(failure(400, '非法 agent 定义', 'agent_invalid'))
    const { container } = renderHarness('s1')
    await openPicker(container)
    await waitFor(() => expect(q(container, '[data-f45-agent-option="agent-p"]')).not.toBeNull())
    fireEvent.click(q(container, '[data-f45-agent-option="agent-p"]') as HTMLElement)

    await waitFor(() => expect(q(container, '[data-f45-agent-error]')?.textContent).toContain('非法 agent 定义'))
    expect(q(container, '[data-f45-agent-error]')?.getAttribute('data-f45-agent-error-code')).toBe('agent_invalid')
    expect(q(container, '[data-f45-agent-badge]')).toBeNull()
    expect(getBoundAgent('s1')).toBe('eureka')
  })
})
