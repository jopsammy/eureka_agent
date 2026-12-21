/**
 * 2026-12-17 BK：GUI 初始工程仓传递（main 侧）— 通道 A 单测。
 *
 * 判据：
 * - buildTuiSpawnEnv 第三参 workspaceRoot：trim 后非空 → 注入 `EUREKA_TUI_WORKSPACE_ROOT`；无/空白不注入；
 * - 父 env 已有 `EUREKA_TUI_WORKSPACE_ROOT` 被消毒（串染防护），且消毒在注入之前（注入不被抹掉）；
 * - spawn({ workspaceRoot }) 传给 pty spawn 的 env 含该键；spawn() 无参不含；
 * - IPC handler 兼容无 payload 与 `{ workspaceRoot }`。
 */
import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildTuiSpawnEnv,
  EUREKA_TUI_CHANNELS,
  EurekaTuiLauncher,
  TUI_SANITIZE_ENV_KEYS,
  type EurekaTuiControlEnv,
  type TuiPty,
  type TuiPtySpawnOptions
} from '../EurekaTuiLauncher'

const ORIGINAL_WORKSPACE_ROOT = process.env.EUREKA_TUI_WORKSPACE_ROOT

afterEach(() => {
  if (ORIGINAL_WORKSPACE_ROOT === undefined) delete process.env.EUREKA_TUI_WORKSPACE_ROOT
  else process.env.EUREKA_TUI_WORKSPACE_ROOT = ORIGINAL_WORKSPACE_ROOT
})

function fakeWindow(id = 1000) {
  return {
    isDestroyed: () => false,
    focus: () => {},
    close: () => {},
    destroy: () => {},
    on: () => {},
    webContents: { id, on: () => {}, send: () => {}, isDestroyed: () => false }
  }
}

function fakePty(pid = 4700): TuiPty {
  return { pid, onData: () => {}, onExit: () => {}, write: () => {}, resize: () => {}, kill: () => {} }
}

function makeLauncher(captured: { value: TuiPtySpawnOptions | null }) {
  let winId = 1000
  return new EurekaTuiLauncher({
    spawnPty: (_file, _args, options) => {
      captured.value = options
      return fakePty()
    },
    createWindow: () => fakeWindow(winId++) as any,
    projectRoot: () => 'C:/proj',
    resolveBridgeUrl: () => 'http://127.0.0.1:8770',
    binaryExists: () => true,
    isPackaged: () => false,
    userDataPath: () => 'C:/userData'
  })
}

describe('BK · buildTuiSpawnEnv 初始工程仓注入与消毒', () => {
  it('消毒清单含 EUREKA_TUI_WORKSPACE_ROOT', () => {
    expect(TUI_SANITIZE_ENV_KEYS).toContain('EUREKA_TUI_WORKSPACE_ROOT')
  })

  it('workspaceRoot trim 后非空 → 注入（值为 trim 后路径）', () => {
    const env = buildTuiSpawnEnv({}, null, '  D:/repo-a  ')
    expect(env.EUREKA_TUI_WORKSPACE_ROOT).toBe('D:/repo-a')
  })

  it('无 workspaceRoot / 空白 → 不注入', () => {
    expect(buildTuiSpawnEnv({}, null).EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()
    expect(buildTuiSpawnEnv({}, null, undefined).EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()
    expect(buildTuiSpawnEnv({}, null, '   ').EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()
  })

  it('父 env 已有 EUREKA_TUI_WORKSPACE_ROOT 被消毒（不串染）；仅显式参数可注入', () => {
    const leaked = buildTuiSpawnEnv({ EUREKA_TUI_WORKSPACE_ROOT: 'C:/leak' }, null)
    expect(leaked.EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()

    const control: EurekaTuiControlEnv = { baseUrl: 'http://127.0.0.1:6000', token: 'tok', instanceTag: 'dev-1' }
    const explicit = buildTuiSpawnEnv({ EUREKA_TUI_WORKSPACE_ROOT: 'C:/leak' }, control, 'D:/repo-b')
    // 注入在消毒之后：参数值覆盖父 env 残留，不被消毒抹掉。
    expect(explicit.EUREKA_TUI_WORKSPACE_ROOT).toBe('D:/repo-b')
    expect(explicit.EUREKA_CONTROL_BASE_URL).toBe('http://127.0.0.1:6000')
  })
})

describe('BK · spawn 传参 → PTY env', () => {
  it('spawn({ workspaceRoot }) → PTY env 含 EUREKA_TUI_WORKSPACE_ROOT', () => {
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    try {
      launcher.spawn({ workspaceRoot: 'D:/repo-c' })
    } finally {
      launcher.kill()
    }
    expect(captured.value).not.toBeNull()
    expect(captured.value!.env.EUREKA_TUI_WORKSPACE_ROOT).toBe('D:/repo-c')
  })

  it('spawn() 无参 → PTY env 不含该键（父 env 残留也被消毒）', () => {
    process.env.EUREKA_TUI_WORKSPACE_ROOT = 'C:/leak'
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    try {
      launcher.spawn()
    } finally {
      launcher.kill()
    }
    expect(captured.value).not.toBeNull()
    expect(captured.value!.env.EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()
  })
})

describe('BK · IPC handler 透传可选 payload', () => {
  beforeEach(() => {
    vi.mocked(ipcMain.handle).mockClear()
  })

  const handlerOf = () => {
    const call = vi
      .mocked(ipcMain.handle)
      .mock.calls.find(([ch]) => ch === EUREKA_TUI_CHANNELS.spawn) as unknown as
      | [string, (...a: unknown[]) => unknown]
      | undefined
    return call?.[1]
  }

  it('无 payload 兼容：成功信封且 env 不含该键', () => {
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    launcher.registerIpcHandlers()
    const h = handlerOf()
    expect(h).toBeTypeOf('function')
    try {
      const res = h!(undefined, undefined) as { success: boolean; data?: { pid: number } }
      expect(res.success).toBe(true)
      expect(captured.value!.env.EUREKA_TUI_WORKSPACE_ROOT).toBeUndefined()
    } finally {
      launcher.kill()
    }
  })

  it('{ workspaceRoot } → 透传到 spawn 注入 env', () => {
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    launcher.registerIpcHandlers()
    const h = handlerOf()
    try {
      const res = h!(undefined, { workspaceRoot: 'D:/repo-d' }) as { success: boolean; data?: { pid: number } }
      expect(res.success).toBe(true)
      expect(captured.value!.env.EUREKA_TUI_WORKSPACE_ROOT).toBe('D:/repo-d')
    } finally {
      launcher.kill()
    }
  })
})
