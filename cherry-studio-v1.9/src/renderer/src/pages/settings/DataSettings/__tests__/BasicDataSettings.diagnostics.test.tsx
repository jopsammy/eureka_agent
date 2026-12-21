/**
 * 1.0.0-c · BasicDataSettings 诊断导出按钮（jsdom renderer 项目）。
 *
 * 钉住：按钮存在、点击调用 window.api.eurekaDiagnostics.export、成功 toast 含路径并 reveal、
 * 失败/无 API 降级不崩、loading 防重复点击；三语 diagnostics locale 键齐备。
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const runtime = vi.hoisted(() => ({
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastInfo: vi.fn(),
  diagExport: vi.fn(),
  diagReveal: vi.fn(),
  hasDiagnosticsApi: true
}))

vi.mock('react-i18next', async () => {
  const zhCN = (await import('@renderer/i18n/locales/zh-cn.json')).default as Record<string, unknown>
  const lookup = (key: string): string => {
    const value = key.split('.').reduce<unknown>((acc, part) => {
      if (acc && typeof acc === 'object') return (acc as Record<string, unknown>)[part]
      return undefined
    }, zhCN)
    return typeof value === 'string' ? value : key
  }
  return { useTranslation: () => ({ t: lookup }) }
})

vi.mock('@renderer/components/Layout', async () => {
  const React = await import('react')
  return {
    HStack: ({ children, className }: { children?: React.ReactNode; className?: string }) =>
      React.createElement('div', { className }, children)
  }
})
vi.mock('@renderer/context/ThemeProvider', () => ({ useTheme: () => ({ theme: 'light' }) }))
vi.mock('@renderer/hooks/useKnowledgeFiles', () => ({
  useKnowledgeFiles: () => ({ size: 0, removeAllFiles: vi.fn() })
}))
vi.mock('@renderer/hooks/useTimer', () => ({
  useTimer: () => ({
    setTimeoutTimer: (_key: string, cb: () => void, _timeout?: number) => {
      cb()
      return () => {}
    },
    setIntervalTimer: () => () => {},
    clearTimeoutTimer: vi.fn(),
    clearIntervalTimer: vi.fn(),
    clearAllTimers: vi.fn()
  })
}))
vi.mock('@renderer/components/Popups/BackupPopup', () => ({ default: { show: vi.fn() } }))
vi.mock('@renderer/components/Popups/LanTransferPopup', () => ({ default: { show: vi.fn() } }))
vi.mock('@renderer/components/Popups/RestorePopup', () => ({ default: { show: vi.fn() } }))
vi.mock('@renderer/services/BackupService', () => ({ reset: vi.fn() }))
vi.mock('@renderer/store', () => ({
  default: { getState: () => ({ settings: { skipBackupFile: false } }) },
  useAppDispatch: () => vi.fn()
}))
vi.mock('@renderer/store/settings', () => ({
  setSkipBackupFile: (value: boolean) => ({ type: 'settings/setSkipBackupFile', payload: value })
}))
vi.mock('@renderer/utils', () => ({ formatFileSize: (size: number) => `${size}B` }))
vi.mock('@shared/config/constant', () => ({ occupiedDirs: [] }))

import BasicDataSettings from '../BasicDataSettings'

const PATH = 'C:/Users/tester/Downloads/Eureka-Diagnostics-20261219-120000.zip'

const originalApi = (window as unknown as { api?: unknown }).api
const originalToast = (window as unknown as { toast?: unknown }).toast

function installWindow(overrides: { diagnostics?: unknown; missingDiagnostics?: boolean } = {}) {
  const api: Record<string, unknown> = {
    getAppInfo: vi.fn().mockResolvedValue({
      appDataPath: 'C:/Users/tester/AppData/Roaming/EurekaAgent',
      logsPath: 'C:/Users/tester/AppData/Roaming/EurekaAgent/logs',
      installPath: 'C:/Program Files/Eureka'
    }),
    getCacheSize: vi.fn().mockResolvedValue('0'),
    getDataPathFromArgs: vi.fn().mockResolvedValue(''),
    openPath: vi.fn().mockResolvedValue(''),
    select: vi.fn(),
    isPathInside: vi.fn(),
    hasWritePermission: vi.fn(),
    isNotEmptyDir: vi.fn(),
    setAppDataPath: vi.fn(),
    relaunchApp: vi.fn(),
    setStopQuitApp: vi.fn(),
    flushAppData: vi.fn(),
    copy: vi.fn(),
    clearCache: vi.fn(),
    trace: { cleanLocalData: vi.fn() }
  }
  if (!overrides.missingDiagnostics) {
    api.eurekaDiagnostics = overrides.diagnostics ?? { export: runtime.diagExport, reveal: runtime.diagReveal }
  }
  ;(window as unknown as { api?: unknown }).api = api
  ;(window as unknown as { toast?: unknown }).toast = {
    success: runtime.toastSuccess,
    error: runtime.toastError,
    info: runtime.toastInfo,
    warning: vi.fn(),
    loading: vi.fn()
  }
}

beforeEach(() => {
  runtime.toastSuccess.mockReset()
  runtime.toastError.mockReset()
  runtime.toastInfo.mockReset()
  runtime.diagExport.mockReset()
  runtime.diagReveal.mockReset()
  installWindow()
})

afterEach(() => {
  ;(window as unknown as { api?: unknown }).api = originalApi
  ;(window as unknown as { toast?: unknown }).toast = originalToast
})

describe('BasicDataSettings · 诊断导出', () => {
  it('按钮存在；点击成功 → toast 含路径 + reveal + 恢复可用', async () => {
    runtime.diagExport.mockResolvedValue({ path: PATH, files: ['diagnostic-summary.json'], errors: [] })
    runtime.diagReveal.mockResolvedValue(true)
    render(<BasicDataSettings />)

    const button = await screen.findByTestId('eureka-diagnostics-export')
    expect(button).toBeInTheDocument()
    expect(button.textContent).toBe('导出诊断包')
    fireEvent.click(button)

    await waitFor(() => expect(runtime.diagExport).toHaveBeenCalledTimes(1))
    await waitFor(() => expect(runtime.diagReveal).toHaveBeenCalledWith(PATH))
    expect(runtime.toastSuccess).toHaveBeenCalledTimes(1)
    const payload = runtime.toastSuccess.mock.calls[0][0] as Record<string, unknown>
    expect(payload.title).toBe('诊断包已导出')
    expect(payload.description).toBe(PATH)
    expect(typeof payload.onClick).toBe('function')
    await waitFor(() =>
      expect((screen.getByTestId('eureka-diagnostics-export') as HTMLButtonElement).disabled).toBe(false)
    )
  })

  it('loading 防重复点击：导出未返回前多次点击只调用一次', async () => {
    let resolveExport!: (value: unknown) => void
    runtime.diagExport.mockReturnValue(
      new Promise((resolve) => {
        resolveExport = resolve
      })
    )
    render(<BasicDataSettings />)
    const button = await screen.findByTestId('eureka-diagnostics-export')
    fireEvent.click(button)
    fireEvent.click(button)
    fireEvent.click(button)
    expect(runtime.diagExport).toHaveBeenCalledTimes(1)
    expect((button as HTMLButtonElement).disabled).toBe(true)

    resolveExport({ path: PATH, files: [], errors: [] })
    await waitFor(() => expect(runtime.toastSuccess).toHaveBeenCalledTimes(1))
    await waitFor(() =>
      expect((screen.getByTestId('eureka-diagnostics-export') as HTMLButtonElement).disabled).toBe(false)
    )
  })

  it('导出返回空 path → 错误 toast 含 errors[0]，不 reveal、不假装成功', async () => {
    runtime.diagExport.mockResolvedValue({ path: '', files: [], errors: ['export failed: disk full'] })
    render(<BasicDataSettings />)
    fireEvent.click(await screen.findByTestId('eureka-diagnostics-export'))
    await waitFor(() => expect(runtime.toastError).toHaveBeenCalledTimes(1))
    const payload = runtime.toastError.mock.calls[0][0] as Record<string, unknown>
    expect(payload.title).toBe('导出诊断包失败')
    expect(payload.description).toBe('export failed: disk full')
    expect(runtime.toastSuccess).not.toHaveBeenCalled()
    expect(runtime.diagReveal).not.toHaveBeenCalled()
  })

  it('export 抛错 → 错误 toast 含错误信息且按钮恢复', async () => {
    runtime.diagExport.mockRejectedValue(new Error('IPC exploded'))
    render(<BasicDataSettings />)
    fireEvent.click(await screen.findByTestId('eureka-diagnostics-export'))
    await waitFor(() => expect(runtime.toastError).toHaveBeenCalledTimes(1))
    const payload = runtime.toastError.mock.calls[0][0] as Record<string, unknown>
    expect(payload.description).toBe('IPC exploded')
    await waitFor(() =>
      expect((screen.getByTestId('eureka-diagnostics-export') as HTMLButtonElement).disabled).toBe(false)
    )
  })

  it('无 eurekaDiagnostics API（旧 preload）→ 错误 toast 不崩', async () => {
    installWindow({ missingDiagnostics: true })
    render(<BasicDataSettings />)
    fireEvent.click(await screen.findByTestId('eureka-diagnostics-export'))
    await waitFor(() => expect(runtime.toastError).toHaveBeenCalledTimes(1))
    expect(runtime.toastError.mock.calls[0][0]).toBe('当前版本不支持导出诊断包')
  })
})

describe('三语 diagnostics locale 键齐备（仅新增键）', () => {
  it.each(['zh-cn', 'en-us', 'zh-tw'])('%s 含 prewarm 与 settings diagnostics 文案', async (locale) => {
    const root = (await import(`@renderer/i18n/locales/${locale}.json`)).default as Record<string, any>
    const prewarm = root.eureka?.prewarm?.diagnostics
    for (const key of ['button', 'exporting', 'failed', 'success', 'unavailable']) {
      expect(typeof prewarm?.[key]).toBe('string')
      expect(prewarm?.[key].length).toBeGreaterThan(0)
    }
    const settings = root.settings?.data?.diagnostics
    for (const key of ['button', 'exporting', 'failed', 'help', 'success', 'title', 'unavailable']) {
      expect(typeof settings?.[key]).toBe('string')
      expect(settings?.[key].length).toBeGreaterThan(0)
    }
  })
})
