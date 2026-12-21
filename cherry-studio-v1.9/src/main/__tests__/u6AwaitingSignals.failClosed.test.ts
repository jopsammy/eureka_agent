/**
 * 主进程 fail-closed 红锚（2026-12-10，变更档
 * .trae/documents/20261210_模块0_u6拉取失败误核销修复.md）。
 *
 * 缺陷：AgentSession_GetU6AwaitingSignals 的 catch 曾 `return []`（fail-open）——
 * listUnresolved() 瞬时抛错被伪装成「本轮全部已核销」的空集；渲染层 useU6AwaitingPull
 * 把它当成功空集 dispatch awaitingReconciled，lastSeen diff 把前轮 pending 永久判死
 * （切回原会话不可恢复）。
 *
 * 本文件钉 handler 级契约（不改渲染层判定）：
 * - listUnresolved 抛错 → handler **reject**（不再 resolve []）；渲染层 catch 生效不核销；
 * - listUnresolved 成功（可能为空集）→ handler 原样 resolve 数组（合法真终态核销路径）。
 *
 * 先红后绿：修复前（catch return []）本文件首用例 `rejects` 断言 FAIL；修复后 PASS。
 */
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

// electron-updater 的真实模块在单测环境因 electron.app 缺失而炸；bare 包 mock 生效
//（§4.9），仅用于让 ipc.ts 的 registerIpc 可导入/可运行，与本体断言语义无关。
vi.mock('electron-updater', () => ({
  autoUpdater: {
    autoDownload: false,
    autoInstallOnAppQuit: false,
    forceDevUpdateConfig: false,
    logger: null,
    on: () => {},
    checkForUpdates: vi.fn(),
    quitAndInstall: vi.fn()
  },
  default: {}
}))

import { ipcMain } from 'electron'

import { IpcChannel } from '@shared/IpcChannel'

import { registerIpc } from '../ipc'
import { u6AwaitingSignalRepository } from '../services/agents/database/u6AwaitingSignalRepository'

type Handler = (...args: unknown[]) => unknown

/** 捕获 registerIpc 注册的 handler（electron 已在 main.setup.ts 全局 mock，此处直接接管 handle）。 */
async function captureGetU6Handler(): Promise<Handler> {
  const handles = new Map<string, Handler>()
  const ipc = ipcMain as unknown as { handle: (channel: string, fn: Handler) => void }
  const originalHandle = ipc.handle
  ipc.handle = (channel: string, fn: Handler) => {
    handles.set(channel, fn)
  }

  const mainWindow = {
    isDestroyed: () => false,
    isMaximized: () => false,
    on: vi.fn(),
    once: vi.fn(),
    show: vi.fn(),
    loadURL: vi.fn(),
    setMenu: vi.fn(),
    webContents: {
      send: vi.fn(),
      on: vi.fn(),
      once: vi.fn(),
      executeJavaScript: vi.fn(),
      setWindowOpenHandler: vi.fn(),
      session: {
        setPermissionRequestHandler: vi.fn(),
        setPermissionCheckHandler: vi.fn()
      }
    }
  } as unknown as Parameters<typeof registerIpc>[0]

  const app = {
    getVersion: () => '1.0.0',
    isPackaged: false,
    getAppPath: () => '/mock/app',
    getPath: () => '/mock/userData',
    on: vi.fn(),
    whenReady: () => Promise.resolve(),
    quit: vi.fn()
  } as unknown as Parameters<typeof registerIpc>[1]

  try {
    await registerIpc(mainWindow, app)
  } catch {
    // 注册序列中依赖真实主进程面的后续 handler 可能抛；目标 handler 注册在较早处，
    // 只要其在抛出前已注册即可（下方存在性断言）。不得因此掩盖目标契约。
  } finally {
    ipc.handle = originalHandle
  }

  const handler = handles.get(IpcChannel.AgentSession_GetU6AwaitingSignals)
  if (!handler) throw new Error('AgentSession_GetU6AwaitingSignals handler 未被 registerIpc 注册')
  return handler
}

describe('AgentSession_GetU6AwaitingSignals — 主进程 fail-closed', () => {
  let handler: Handler

  beforeAll(async () => {
    handler = await captureGetU6Handler()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('listUnresolved 抛错 → handler reject（不再返回 []）；渲染层可据此不核销', async () => {
    vi.spyOn(u6AwaitingSignalRepository, 'listUnresolved').mockRejectedValueOnce(new Error('db unavailable'))
    await expect(handler()).rejects.toThrow('db unavailable')
  })

  it('listUnresolved 成功 → handler 原样 resolve 数组（含空集，合法真终态路径）', async () => {
    const signals = [{ signal_id: 'sig-1', signal_type: 'question_card' }] as never
    vi.spyOn(u6AwaitingSignalRepository, 'listUnresolved').mockResolvedValueOnce(signals)
    await expect(handler()).resolves.toBe(signals)
  })

  it('listUnresolved 成功空集 → handler resolve []（与失败 reject 严格区分）', async () => {
    vi.spyOn(u6AwaitingSignalRepository, 'listUnresolved').mockResolvedValueOnce([])
    await expect(handler()).resolves.toEqual([])
  })
})
