/**
 * @deprecated Scheduled for removal in v2.0.0
 * --------------------------------------------------------------------------
 * ⚠️ NOTICE: V2 DATA&UI REFACTORING (by 0xfullex)
 * --------------------------------------------------------------------------
 * STOP: Feature PRs affecting this file are currently BLOCKED.
 * Only critical bug fixes are accepted during this migration phase.
 *
 * This file is being refactored to v2 standards.
 * Any non-critical changes will conflict with the ongoing work.
 *
 * 🔗 Context & Status:
 * - Contribution Hold: https://github.com/CherryHQ/cherry-studio/issues/10954
 * - v2 Refactor PR   : https://github.com/CherryHQ/cherry-studio/pull/10162
 * --------------------------------------------------------------------------
 */
import { loggerService } from '@logger'
import { IpcChannel } from '@shared/IpcChannel'
import { ipcMain } from 'electron'

import { CacheService } from './CacheService'
import { windowService } from './WindowService'

type StoreValue = any

const logger = loggerService.withContext('ReduxService')
const STORE_READY_TIMEOUT = 10000
const PROVIDERS_CACHE_KEY = 'api-server:providers'
const PROVIDER_CACHE_INVALIDATION_ACTIONS = new Set([
  'llm/updateProvider',
  'llm/updateProviders',
  'llm/addProvider',
  'llm/removeProvider',
  'llm/addModel',
  'llm/removeModel'
])

export const invalidateApiServerProvidersCacheForAction = (actionType: string): void => {
  if (PROVIDER_CACHE_INVALIDATION_ACTIONS.has(actionType)) {
    CacheService.remove(PROVIDERS_CACHE_KEY)
  }
}

export class ReduxService {
  private isReady = false
  private resolveReady!: () => void
  private readyPromise = new Promise<void>((r) => (this.resolveReady = r))

  constructor() {
    ipcMain.handle(IpcChannel.ReduxStoreReady, () => {
      this.isReady = true
      this.resolveReady()
    })
  }

  /**
   * T-15B（2026-08-27）：暴露 store-ready 信号，供启动链在 store 就绪后挂
   * 重评估（如 API server 启动决策在 store 未就绪时拿到 fallback 配置的场景）。
   * 与 waitForStoreReady 不同：不带超时、不抛错，已就绪时立即返回。
   */
  async whenReady(): Promise<void> {
    if (this.isReady) return
    await this.readyPromise
  }

  /**
   * 2026-09-20 dev 启动提速（F1）：同步就绪查询——store 未就绪时调用方
   * 应立即走 fallback 而非在 waitForStoreReady 里死等 10s 超时。
   */
  isStoreReady(): boolean {
    return this.isReady
  }

  private async waitForStoreReady(): Promise<void> {
    if (this.isReady) return

    let timer: ReturnType<typeof setTimeout>
    const timeout = new Promise<never>((_, reject) => {
      timer = setTimeout(() => reject(new Error('Timeout waiting for Redux store to be ready')), STORE_READY_TIMEOUT)
    })

    await Promise.race([this.readyPromise, timeout]).finally(() => clearTimeout(timer))
  }

  private async getWebContents(): Promise<Electron.WebContents> {
    await this.waitForStoreReady()

    const mainWindow = windowService.getMainWindow()

    if (!mainWindow) {
      throw new Error('Main window is not available')
    }

    return mainWindow.webContents
  }

  // Select state from renderer process
  async select<T = StoreValue>(selector: string): Promise<T> {
    try {
      const webContents = await this.getWebContents()
      return await webContents.executeJavaScript(`
        (() => {
          const state = window.store.getState();
          return ${selector};
        })()
      `)
    } catch (error) {
      logger.error('Failed to select store value:', error as Error)
      throw error
    }
  }

  // Dispatch action
  async dispatch(action: any): Promise<void> {
    try {
      const webContents = await this.getWebContents()
      await webContents.executeJavaScript(`window.store.dispatch(${JSON.stringify(action)})`)
      if (action?.type && typeof action.type === 'string') {
        invalidateApiServerProvidersCacheForAction(action.type)
      }
    } catch (error) {
      logger.error('Failed to dispatch action:', error as Error)
      throw error
    }
  }

  // Get entire state tree
  async getState(): Promise<any> {
    try {
      const webContents = await this.getWebContents()
      return await webContents.executeJavaScript(`window.store.getState()`)
    } catch (error) {
      logger.error('Failed to get state:', error as Error)
      throw error
    }
  }

  // Batch dispatch actions
  async batch(actions: any[]): Promise<void> {
    for (const action of actions) {
      await this.dispatch(action)
    }
  }
}

export const reduxService = new ReduxService()

/**
 * @example
 * async function example() {
 *   try {
 *     // Select state
 *     const settings = await reduxService.select('state.settings')
 *     logger.log('settings', settings)
 *
 *     // Dispatch action
 *     await reduxService.dispatch({
 *       type: 'settings/updateApiKey',
 *       payload: 'new-api-key'
 *     })
 *
 *     // Batch dispatch actions
 *     await reduxService.batch([
 *       { type: 'action1', payload: 'data1' },
 *       { type: 'action2', payload: 'data2' }
 *     ])
 *   } catch (error) {
 *     logger.error('Error:', error)
 *   }
 * }
 */
