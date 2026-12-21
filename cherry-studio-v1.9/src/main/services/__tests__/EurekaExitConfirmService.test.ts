import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import zhCn from '../../../renderer/src/i18n/locales/zh-cn.json'
import type { EurekaExitConfirmOptions } from '../EurekaExitConfirmService'
import {
  applyEurekaExitChoice,
  buildExitConfirmOptions,
  closeOptions,
  confirmEurekaExit,
  trayQuitOptions
} from '../EurekaExitConfirmService'

const t = (key: string): string => {
  let current: unknown = zhCn
  for (const part of key.split('.')) {
    current = (current as Record<string, unknown> | undefined)?.[part]
    if (current === undefined) return key
  }
  return typeof current === 'string' ? current : key
}

describe('FC3 EurekaExitConfirmService 统一三选项', () => {
  it('固定顺序 hide/quit/cancel，文案来自 eureka.exit.confirm.*', () => {
    const options = buildExitConfirmOptions(t)

    expect(options.choices.map((option) => option.choice)).toEqual(['hide', 'quit', 'cancel'])
    expect(options.buttons).toEqual([
      zhCn.eureka.exit.confirm.hide,
      zhCn.eureka.exit.confirm.quit,
      zhCn.eureka.exit.confirm.cancel
    ])
    expect(options.buttons).not.toContain('eureka.exit.confirm.hide')
    expect(options.title).toBe(zhCn.eureka.exit.confirm.title)
    expect(options.message).toBe(zhCn.eureka.exit.confirm.message)
    expect(options.defaultId).toBe(0)
    expect(options.cancelId).toBe(2)
  })

  it('X 关闭与托盘退出共用同一构造器，文案完全一致', () => {
    const close = closeOptions(t)
    const tray = trayQuitOptions(t)

    expect(close.buttons).toEqual(tray.buttons)
    expect(close).toEqual(tray)
  })

  it('confirmEurekaExit 将按钮索引映射为选择枚举', async () => {
    const show = vi.fn(async (_options: EurekaExitConfirmOptions) => 1)

    await expect(confirmEurekaExit(t, show)).resolves.toBe('quit')
    expect(show).toHaveBeenCalledTimes(1)
    const firstOptions = show.mock.calls[0][0]
    expect(firstOptions.buttons).toEqual(closeOptions(t).buttons)
  })

  it('WindowService eureka close 分支引用统一确认服务', async () => {
    const actualFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const source = actualFs.readFileSync(
      path.resolve(process.cwd(), 'src/main/services/WindowService.ts'),
      'utf-8'
    )

    expect(source).toContain("from './EurekaExitConfirmService'")
    expect(source).toContain('confirmEurekaExit(')
    expect(source).toContain('isMadokaEnabled()')
    // f48 W4.1：close 的 confirm→hide/quit 路由收敛到统一 `routeEurekaWindowClose`
    // （bootstrap，纯逻辑可夹具复算）；WindowService 委托它，不再本地 apply。
    expect(source).toContain('routeEurekaWindowClose(')
    expect(source).toContain('eurekaWindowRegistry.hideAll(')
  })
})

describe('FC9 取消无副作用', () => {
  it('cancel 不触发 hide/quit 处理器', async () => {
    const hide = vi.fn()
    const quit = vi.fn()

    await applyEurekaExitChoice('cancel', { hide, quit })

    expect(hide).not.toHaveBeenCalled()
    expect(quit).not.toHaveBeenCalled()
  })

  it('hide 只触发 hide，quit 只触发 quit', async () => {
    const hide = vi.fn()
    const quit = vi.fn()

    await applyEurekaExitChoice('hide', { hide, quit })
    expect(hide).toHaveBeenCalledTimes(1)
    expect(quit).not.toHaveBeenCalled()

    hide.mockClear()
    await applyEurekaExitChoice('quit', { hide, quit })
    expect(quit).toHaveBeenCalledTimes(1)
    expect(hide).not.toHaveBeenCalled()
  })

  it('确认框 cancelId 映射为 cancel', async () => {
    const show = vi.fn(async () => buildExitConfirmOptions(t).cancelId)

    await expect(confirmEurekaExit(t, show)).resolves.toBe('cancel')
  })
})
