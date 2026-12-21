/**
 * f43 A+ · PrewarmIndicator 组件（真 React 渲染；该文件同时被 renderer 项目收集）。
 *
 * 断言只看消费方语义：机判锚（data-prewarm*）、逐字文案、五步、0ms「瞬间」、
 * 可忽略（degraded/failed）与不可忽略（blocked）、eureka 模式让位。
 * 几何用注入的 testAnchor 绕开 jsdom 无布局（真实位置由 B2 活测 getBoundingClientRect 钉）。
 *
 * 红先证：正断言后附反事实断言（期望相反值必须抛错）。
 */
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import i18n from 'i18next'
import type { ComponentProps } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const holders = vi.hoisted(() => ({
  runtime: { handle: null as unknown, receivedAt: 0, stale: false, failedCount: 0 },
  madoka: { enabled: false, phase: 'idle' }
}))

vi.mock('@renderer/hooks/useRuntimeStatus', () => ({
  useRuntimeStatus: () => holders.runtime
}))

vi.mock('@renderer/store', () => ({
  useAppSelector: (selector: (s: unknown) => unknown) =>
    selector({
      settings: { madokaEnabled: holders.madoka.enabled },
      runtime: { madoka: { phase: holders.madoka.phase } }
    }),
  useAppDispatch: () => (action: unknown) => action
}))

import PrewarmIndicator from '../PrewarmIndicator'
import { LAMP_TIMING } from '../prewarmLamp'

const i18nInstance = i18n.createInstance()

const resources = {
  'zh-CN': {
    translation: {
      eureka: {
        prewarm: {
          prewarming: { title: '预热核心', subtitle: '核心机械通讯构筑' },
          prewarmed: { title: '预热完成', subtitle: 'Madoka就绪，Eureka Prokaryon就绪' },
          degraded: { title: '受限就绪', subtitle: '预热完成，但部分能力受限' },
          diagnostics: {
            button: '导出诊断包',
            exporting: '正在导出…',
            failed: '诊断导出失败',
            success: '诊断包已生成',
            unavailable: '当前版本不支持诊断导出'
          },
          failed: { title: '预热未完成', subtitle: '聊天不受影响，构筑受限' },
          blocked: { title: '预热受阻', subtitle: '启动受限，聊天不受影响' },
          steps: { kernel: '内核', bridge: '桥接', api: '接口', models: '模型', agent: '智能体' },
          human: {
            degraded: '部分能力暂时受限，可以继续聊天',
            failed: '预热没有完成，可以再试一次',
            blocked: '启动条件暂不满足，稍后可重试'
          },
          aria: {
            prewarming: 'eureka 预热状态：正在预热',
            prewarmed: 'eureka 预热状态：已完成',
            degraded: 'eureka 预热状态：部分能力受限',
            failed: 'eureka 预热状态：预热未完成',
            blocked: 'eureka 预热状态：预热受阻'
          },
          warning: {
            title: '内存偏紧',
            resource_tight: '系统内存偏紧，可继续启动，但规模化推进可能受限'
          },
          ignore: '忽略'
        }
      }
    }
  }
}

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources,
    interpolation: { escapeValue: false }
  })
})

const originalApi = (window as unknown as { api?: unknown }).api

beforeEach(() => {
  holders.runtime = { handle: null, receivedAt: 0, stale: false, failedCount: 0 }
  holders.madoka = { enabled: false, phase: 'idle' }
})

afterEach(() => {
  // RTL auto-cleanup is disabled by default in some setups; be explicit.
  document.body.innerHTML = ''
  ;(window as unknown as { api?: unknown }).api = originalApi
})

function setWindowApi(api: unknown) {
  ;(window as unknown as { api?: unknown }).api = api
}

function makeDiagnosticsApi(overrides: Partial<{ export: () => Promise<unknown>; reveal: (p: string) => Promise<boolean> }> = {}) {
  const exportFn = overrides.export ?? vi.fn().mockResolvedValue({ path: '/downloads/Eureka-Diagnostics-20261219-120000.zip', files: [] })
  const revealFn = overrides.reveal ?? vi.fn().mockResolvedValue(true)
  setWindowApi({ eurekaDiagnostics: { export: exportFn, reveal: revealFn } })
  return { exportFn, revealFn }
}

function withHandle(handle: Record<string, unknown>) {
  holders.runtime = { handle, receivedAt: Date.now(), stale: false, failedCount: 0 }
}

function renderIndicator(props?: Partial<ComponentProps<typeof PrewarmIndicator>>) {
  return render(
    <I18nextProvider i18n={i18nInstance}>
      <PrewarmIndicator testAnchor={{ top: 120, left: 300 }} {...props} />
    </I18nextProvider>
  )
}

describe('prewarming · 单点 + hover 五步', () => {
  it('显示黄点；点击展开「预热核心」与真实五步、0ms「瞬间」', () => {
    withHandle({
      operationId: 'op-1',
      state: 'prewarming',
      steps: {
        kernel: { status: 'ok', durationMs: 7300 },
        bridge: { status: 'ok', durationMs: 0 },
        api: { status: 'running' },
        models: { status: 'pending' },
        agent: { status: 'pending' }
      }
    })
    const { container } = renderIndicator()
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root?.getAttribute('data-prewarm')).toBe('prewarming')

    const hit = container.querySelector('button')
    expect(hit).not.toBeNull()
    fireEvent.click(hit as HTMLButtonElement)

    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText('预热核心')).toBeInTheDocument()
    expect(within(dialog).getByText('核心机械通讯构筑')).toBeInTheDocument()
    for (const name of ['内核', '桥接', '接口', '模型', '智能体']) {
      expect(within(dialog).getByText(name)).toBeInTheDocument()
    }
    expect(within(dialog).getByText('7.3 秒')).toBeInTheDocument()
    expect(within(dialog).getByText('瞬间')).toBeInTheDocument()

    // 红先证：反事实（应为 blocked）必须抛错
    expect(() => expect(root?.getAttribute('data-prewarm')).toBe('blocked')).toThrow()
  })

  it('五步固定顺序（DOM 顺序 kernel→bridge→api→models→agent）', () => {
    withHandle({
      operationId: 'op-1',
      state: 'prewarming',
      steps: { kernel: { status: 'ok', durationMs: 10 } }
    })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const rows = Array.from(container.querySelectorAll('[data-prewarm-step]')).map((el) =>
      el.getAttribute('data-prewarm-step')
    )
    expect(rows).toEqual(['kernel', 'bridge', 'api', 'models', 'agent'])
  })
})

describe('G1 · 挂载即终态不补绿', () => {
  it('挂载即 prewarmed → 不渲染（零 DOM 痕迹）', () => {
    withHandle({ operationId: 'op-1', state: 'prewarmed', steps: {} })
    const { container } = renderIndicator()
    expect(container.querySelector('[data-prewarm-indicator]')).toBeNull()
    // 红先证：反事实（仍渲染）必须抛错
    expect(() => expect(container.querySelector('[data-prewarm-indicator]')).not.toBeNull()).toThrow()
  })
})

describe('blocked · 红常亮不可忽略', () => {
  it('blocked → 红点；hover 无「忽略」按钮', () => {
    withHandle({ operationId: 'op-1', state: 'blocked', error: { code: 'resource_gate' } })
    const { container } = renderIndicator()
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root?.getAttribute('data-prewarm')).toBe('blocked')
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    expect(within(screen.getByRole('dialog')).getByText('预热受阻')).toBeInTheDocument()
    expect(screen.queryByText('忽略')).toBeNull()
  })
})

describe('resource_tight · warning 显式提醒（2026-12-19）', () => {
  it('无 warning 不出现警告区；有 warning 时 popover 显示警告区与原文', () => {
    withHandle({
      operationId: 'op-1',
      state: 'prewarming',
      steps: { kernel: { status: 'ok', durationMs: 10 } }
    })
    const { container, rerender } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    expect(container.querySelector('[data-prewarm-warning]')).toBeNull()

    withHandle({
      operationId: 'op-1',
      state: 'prewarmed',
      steps: { kernel: { status: 'ok', durationMs: 10 } },
      warning: {
        code: 'resource_tight',
        message: '系统内存偏紧，可继续启动，但规模化推进可能受限（可用内存 4096MB < 6144MB）',
        availableMemoryMb: 4096,
        totalMemoryMb: 8192,
        warnBelowMb: 6144,
        blockBelowMb: 3072
      }
    })
    rerender(
      <I18nextProvider i18n={i18nInstance}>
        <PrewarmIndicator testAnchor={{ top: 120, left: 300 }} />
      </I18nextProvider>
    )
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root?.getAttribute('data-prewarm')).toBe('prewarmed')
    const warning = container.querySelector('[data-prewarm-warning="1"]')
    expect(warning).not.toBeNull()
    expect(warning?.textContent).toContain('内存偏紧')
    expect(warning?.textContent).toContain('系统内存偏紧，可继续启动，但规模化推进可能受限')
    // 红先证：反事实（无警告区）必须抛错
    expect(() => expect(warning).toBeNull()).toThrow()
  })

  it('warning 无 message 时回退 i18n 文案', () => {
    withHandle({
      operationId: 'op-1',
      state: 'prewarming',
      steps: {},
      warning: { code: 'resource_tight' }
    })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const warning = container.querySelector('[data-prewarm-warning="1"]')
    expect(warning?.textContent).toContain('系统内存偏紧，可继续启动，但规模化推进可能受限')
  })
})

describe('degraded / failed · 可忽略，failed 是橙红 tone', () => {
  it('degraded 可忽略；tone=failed + 「预热未完成」（不再伪装黄色呼吸）', () => {
    withHandle({ operationId: 'op-1', state: 'degraded', steps: {} })
    const { container } = renderIndicator()
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root?.getAttribute('data-prewarm')).toBe('degraded')
    expect(root?.getAttribute('data-prewarm-tone')).toBe('failed')
    // 红先证：反事实（仍为 normal）必须抛错
    expect(() => expect(root?.getAttribute('data-prewarm-tone')).toBe('normal')).toThrow()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText('预热未完成')).toBeInTheDocument()
    expect(within(dialog).queryByText('受限就绪')).toBeNull()
    expect(screen.getByText('忽略')).toBeInTheDocument()
    fireEvent.click(screen.getByText('忽略'))
    expect(container.querySelector('[data-prewarm-indicator]')).toBeNull()
  })

  it('failed → data-prewarm-tone=failed + 「预热未完成」+ 错误码展示', () => {
    withHandle({
      operationId: 'op-1',
      state: 'failed',
      steps: {},
      error: { code: 'modules_root_missing', message: 'bundled modules root unresolved' }
    })
    const { container } = renderIndicator()
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root?.getAttribute('data-prewarm-tone')).toBe('failed')
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText('预热未完成')).toBeInTheDocument()
    expect(within(dialog).getByText('聊天不受影响，构筑受限')).toBeInTheDocument()
    const failure = container.querySelector('[data-prewarm-error-code="modules_root_missing"]')
    expect(failure).not.toBeNull()
    expect(failure?.textContent).toContain('bundled modules root unresolved')
  })
})

describe('1.0.0-c · 诊断导出（非成功态 popover）', () => {
  it('degraded：点击导出 → loading 防重 → 展示路径并 reveal；忽略按钮保持', async () => {
    let resolveExport!: (value: unknown) => void
    const pending = new Promise((resolve) => {
      resolveExport = resolve
    })
    const exportFn = vi.fn().mockReturnValue(pending)
    const revealFn = vi.fn().mockResolvedValue(true)
    setWindowApi({ eurekaDiagnostics: { export: exportFn, reveal: revealFn } })
    withHandle({ operationId: 'op-1', state: 'degraded', steps: {} })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)

    const exportButton = container.querySelector('[data-prewarm-diagnostics-export="1"]') as HTMLButtonElement
    expect(exportButton).not.toBeNull()
    expect(exportButton.textContent).toBe('导出诊断包')
    fireEvent.click(exportButton)
    // 同步第二击被 loading ref 拦住（真实防重复，不是仅靠 disabled 渲染）
    fireEvent.click(exportButton)
    expect(exportFn).toHaveBeenCalledTimes(1)
    expect(exportButton.disabled).toBe(true)
    expect(container.querySelector('[data-prewarm-diagnostics-state="loading"]')).not.toBeNull()
    expect(screen.getByText('忽略')).toBeInTheDocument()

    const path = '/downloads/Eureka-Diagnostics-20261219-120000.zip'
    resolveExport({ path, files: ['diagnostic-summary.json'], errors: ['missing log: logs/app.log'] })
    await waitFor(() => {
      expect(container.querySelector('[data-prewarm-diagnostics-state="success"]')).not.toBeNull()
    })
    expect(revealFn).toHaveBeenCalledWith(path)
    const pathButton = container.querySelector('[data-prewarm-diagnostics-path="1"]')
    expect(pathButton?.textContent).toBe(path)
    fireEvent.click(pathButton as HTMLElement)
    await waitFor(() => expect(revealFn).toHaveBeenCalledTimes(2))
  })

  it('导出返回空 path → 显示失败文案（errors[0]），不展示成功路径', async () => {
    makeDiagnosticsApi({
      export: vi.fn().mockResolvedValue({ path: '', files: [], errors: ['export failed: disk full'] })
    })
    withHandle({ operationId: 'op-1', state: 'degraded', steps: {} })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    fireEvent.click(container.querySelector('[data-prewarm-diagnostics-export="1"]') as HTMLButtonElement)
    await waitFor(() => {
      const error = container.querySelector('[data-prewarm-diagnostics-error="1"]')
      expect(error?.textContent).toBe('export failed: disk full')
    })
    expect(container.querySelector('[data-prewarm-diagnostics-path="1"]')).toBeNull()
    expect(container.querySelector('[data-prewarm-diagnostics-state="error"]')).not.toBeNull()
  })

  it('export 抛错 → 显示错误文案且按钮恢复可用', async () => {
    const exportFn = vi.fn().mockRejectedValue(new Error('IPC unavailable'))
    makeDiagnosticsApi({ export: exportFn })
    withHandle({ operationId: 'op-1', state: 'blocked', steps: {} })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const button = container.querySelector('[data-prewarm-diagnostics-export="1"]') as HTMLButtonElement
    expect(button).not.toBeNull()
    expect(screen.queryByText('忽略')).toBeNull()
    fireEvent.click(button)
    await waitFor(() => {
      expect(container.querySelector('[data-prewarm-diagnostics-error="1"]')?.textContent).toBe('IPC unavailable')
    })
    expect(button.disabled).toBe(false)
  })

  it('无 window.api.eurekaDiagnostics → 降级提示不崩', () => {
    setWindowApi({})
    withHandle({ operationId: 'op-1', state: 'degraded', steps: {} })
    const { container } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    const button = container.querySelector('[data-prewarm-diagnostics-export="1"]')
    expect(button).not.toBeNull()
    fireEvent.click(button as HTMLElement)
    expect(container.querySelector('[data-prewarm-diagnostics-error="1"]')?.textContent).toBe('当前版本不支持诊断导出')
  })

  it('prewarmed 成功态不渲染诊断导出按钮（仅非成功态）', () => {
    makeDiagnosticsApi()
    withHandle({ operationId: 'op-1', state: 'prewarming', steps: {} })
    const { container, rerender } = renderIndicator()
    fireEvent.click(container.querySelector('button') as HTMLButtonElement)
    // prewarming 同样提供导出入口（任意非成功状态）
    expect(container.querySelector('[data-prewarm-diagnostics-export="1"]')).not.toBeNull()

    withHandle({ operationId: 'op-1', state: 'prewarmed', steps: {} })
    rerender(
      <I18nextProvider i18n={i18nInstance}>
        <PrewarmIndicator testAnchor={{ top: 120, left: 300 }} />
      </I18nextProvider>
    )
    expect(container.querySelector('[data-prewarm-indicator]')).not.toBeNull()
    expect(container.querySelector('[data-prewarm-diagnostics-export="1"]')).toBeNull()
  })
})

describe('G3 · eureka 模式让位', () => {
  it('madokaEnabled=true → 不渲染预热灯', () => {
    holders.madoka = { enabled: true, phase: 'idle' }
    withHandle({ operationId: 'op-1', state: 'prewarming', steps: {} })
    const { container } = renderIndicator()
    expect(container.querySelector('[data-prewarm-indicator]')).toBeNull()
  })
})

describe('f43 收尾 · 视口右下角（不再依赖对话流锚点）', () => {
  it('不传 testAnchor 且 DOM 无 #inputbar 时仍渲染', () => {
    // 红先证：旧实现 anchor=null 时命中 `!anchor` → return null，故此断言在旧码必 FAIL。
    expect(document.getElementById('inputbar')).toBeNull()
    withHandle({ operationId: 'op-1', state: 'prewarming', steps: {} })
    const { container } = render(
      <I18nextProvider i18n={i18nInstance}>
        <PrewarmIndicator />
      </I18nextProvider>
    )
    const root = container.querySelector('[data-prewarm-indicator="on"]')
    expect(root).not.toBeNull()
    expect(root?.getAttribute('data-prewarm')).toBe('prewarming')
    // 红先证：反事实（无渲染）必须抛错
    expect(() => expect(root).toBeNull()).toThrow()
  })

  it('LAMP_TIMING 平滑节拍：绿切换 160ms / 淡出 420ms', () => {
    // 红先证：旧 LAMP_TIMING 无 GREEN_SWITCH_MS → undefined，第一条断言在旧码必 FAIL。
    expect(LAMP_TIMING.GREEN_SWITCH_MS).toBe(160)
    expect(LAMP_TIMING.FADE_OUT_MS).toBe(420)
    // 反事实：错误值必须抛错
    expect(() => expect(LAMP_TIMING.GREEN_SWITCH_MS).toBe(999)).toThrow()
  })
})
