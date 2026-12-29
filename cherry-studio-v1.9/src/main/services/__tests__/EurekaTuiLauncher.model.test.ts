/**
 * 2026-12-29：GUI 拉起 TUI 的模型绑定透传（修「GUI 点新建 TUI 后无论发什么都回合失败」）。
 *
 * 根因：TUI 新建会话默认用写死的 `deepseek/deepseek-flash`（bridge/client.rs DEFAULT_MODEL /
 * DEFAULT_PROVIDER），本机只配了别的 provider key 时 → 核终态
 * `terminal_error_code=model_credential_missing` → TUI 显示「回合失败（model_credential_missing）」。
 * GUI 自己的聊天能成，是因为它用 session.model（`provider:modelId`）绑定了正确 provider。
 *
 * 修法：GUI 点「新建 TUI」时把当前会话的 model 绑定经 payload 传进 main，main 注入
 * `EUREKA_TUI_PROVIDER` / `EUREKA_TUI_MODEL`（TUI 已读这两个 env 覆盖默认）。
 *
 * 判据：
 * - buildTuiSpawnEnv 第 4 参 model：`provider:modelId` → 注入两键；空/单段/空白 → 不注入；
 * - 消毒清单含两键（父 env 串染防护），注入在消毒之后；
 * - spawn({ model }) → pty env 含两键；spawn() 无参不含；
 * - IPC handler 透传 `{ model }`。
 */
import { ipcMain } from 'electron'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildTuiSpawnEnv,
  EUREKA_TUI_CHANNELS,
  EurekaTuiLauncher,
  TUI_SANITIZE_ENV_KEYS,
  type TuiPty,
  type TuiPtySpawnOptions
} from '../EurekaTuiLauncher'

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

function fakePty(pid = 4800): TuiPty {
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

describe('TUI 模型绑定透传 · buildTuiSpawnEnv', () => {
  it('消毒清单含 EUREKA_TUI_MODEL / EUREKA_TUI_PROVIDER', () => {
    expect(TUI_SANITIZE_ENV_KEYS).toContain('EUREKA_TUI_MODEL')
    expect(TUI_SANITIZE_ENV_KEYS).toContain('EUREKA_TUI_PROVIDER')
  })

  it('`provider:modelId` → 注入 EUREKA_TUI_PROVIDER / EUREKA_TUI_MODEL', () => {
    const env = buildTuiSpawnEnv({}, null, undefined, 'opencode-go:deepseek-v4.1-flash')
    expect(env.EUREKA_TUI_PROVIDER).toBe('opencode-go')
    expect(env.EUREKA_TUI_MODEL).toBe('deepseek-v4.1-flash')
  })

  it('modelId 里带冒号（取第一个冒号切分，剩余保留在 model）', () => {
    const env = buildTuiSpawnEnv({}, null, undefined, 'acme:org/model:v2')
    expect(env.EUREKA_TUI_PROVIDER).toBe('acme')
    expect(env.EUREKA_TUI_MODEL).toBe('org/model:v2')
  })

  it('无 / 空白 / 单段（无冒号）/ 空段 → 不注入', () => {
    for (const m of [undefined, null, '', '   ', 'deepseek-flash', ':', 'opencode-go:', ':deepseek-flash']) {
      const env = buildTuiSpawnEnv({}, null, undefined, m as string | null | undefined)
      expect(env.EUREKA_TUI_MODEL, String(m)).toBeUndefined()
      expect(env.EUREKA_TUI_PROVIDER, String(m)).toBeUndefined()
    }
  })

  it('父 env 已有的两键被消毒（不串染）；仅显式参数可注入', () => {
    const leaked = buildTuiSpawnEnv({ EUREKA_TUI_MODEL: 'leak', EUREKA_TUI_PROVIDER: 'leak' }, null)
    expect(leaked.EUREKA_TUI_MODEL).toBeUndefined()
    expect(leaked.EUREKA_TUI_PROVIDER).toBeUndefined()
  })
})

describe('TUI 模型绑定透传 · spawn / IPC', () => {
  it('spawn({ model }) → PTY env 含两键', () => {
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    try {
      launcher.spawn({ model: 'opencode-go:deepseek-v4.1-flash' })
    } finally {
      launcher.kill()
    }
    expect(captured.value).not.toBeNull()
    expect(captured.value!.env.EUREKA_TUI_PROVIDER).toBe('opencode-go')
    expect(captured.value!.env.EUREKA_TUI_MODEL).toBe('deepseek-v4.1-flash')
  })

  it('spawn() 无参 → 不含两键（父 env 残留也被消毒）', () => {
    process.env.EUREKA_TUI_MODEL = 'leak'
    process.env.EUREKA_TUI_PROVIDER = 'leak'
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    try {
      launcher.spawn()
    } finally {
      launcher.kill()
      delete process.env.EUREKA_TUI_MODEL
      delete process.env.EUREKA_TUI_PROVIDER
    }
    expect(captured.value!.env.EUREKA_TUI_MODEL).toBeUndefined()
    expect(captured.value!.env.EUREKA_TUI_PROVIDER).toBeUndefined()
  })

  it('IPC handler 透传 { model }', () => {
    vi.mocked(ipcMain.handle).mockClear()
    const captured = { value: null as TuiPtySpawnOptions | null }
    const launcher = makeLauncher(captured)
    launcher.registerIpcHandlers()
    const call = vi
      .mocked(ipcMain.handle)
      .mock.calls.find(([ch]) => ch === EUREKA_TUI_CHANNELS.spawn) as unknown as
      | [string, (...a: unknown[]) => unknown]
      | undefined
    const h = call?.[1]
    expect(h).toBeTypeOf('function')
    try {
      const res = h!(undefined, { model: 'opencode-go:deepseek-v4.1-flash' }) as { success: boolean }
      expect(res.success).toBe(true)
      expect(captured.value!.env.EUREKA_TUI_PROVIDER).toBe('opencode-go')
      expect(captured.value!.env.EUREKA_TUI_MODEL).toBe('deepseek-v4.1-flash')
    } finally {
      launcher.kill()
    }
  })
})
