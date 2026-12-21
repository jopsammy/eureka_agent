/**
 * H3：TUI 打包态 spawn env 含 bundled 工具 PATH（含 MinGit usr/bin）；H5：cwd 落 <userData>/eureka/tui。
 * 消毒语义保持不变（父实例态键仍被剔除；control env 仍注入）。
 */
import { afterEach, describe, expect, it } from 'vitest'

import {
  EurekaTuiLauncher,
  type TuiPty,
  type TuiPtySpawnOptions
} from '../EurekaTuiLauncher'

const RUNTIME_ROOT = 'C:\\bundle'
const ORIGINAL_RUNTIME_ROOT = process.env.EUREKA_RUNTIME_ROOT
const ORIGINAL_OFFSET = process.env.EUREKA_SPECTRUM_OFFSET
const ORIGINAL_RESOURCES_PATH = (process as unknown as { resourcesPath?: string }).resourcesPath

afterEach(() => {
  if (ORIGINAL_RUNTIME_ROOT === undefined) delete process.env.EUREKA_RUNTIME_ROOT
  else process.env.EUREKA_RUNTIME_ROOT = ORIGINAL_RUNTIME_ROOT
  if (ORIGINAL_OFFSET === undefined) delete process.env.EUREKA_SPECTRUM_OFFSET
  else process.env.EUREKA_SPECTRUM_OFFSET = ORIGINAL_OFFSET
  if (ORIGINAL_RESOURCES_PATH === undefined) {
    delete (process as unknown as { resourcesPath?: string }).resourcesPath
  } else {
    ;(process as unknown as { resourcesPath?: string }).resourcesPath = ORIGINAL_RESOURCES_PATH
  }
})

function fakeWindow() {
  return {
    isDestroyed: () => false,
    focus: () => {},
    close: () => {},
    destroy: () => {},
    on: () => {},
    webContents: { on: () => {}, send: () => {}, isDestroyed: () => false }
  }
}

function fakePty(pid = 4600): TuiPty {
  return { pid, onData: () => {}, onExit: () => {}, write: () => {}, resize: () => {}, kill: () => {} }
}

describe('H3/H5 EurekaTuiLauncher packaged env/cwd', () => {
  it('packaged spawn：PATH 前置 bundled python/node/git/cmd/git/usr/bin + PYTHONDONTWRITEBYTECODE；cwd=<userData>/eureka/tui；消毒与 control 保留', () => {
    process.env.EUREKA_RUNTIME_ROOT = RUNTIME_ROOT
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    ;(process as unknown as { resourcesPath?: string }).resourcesPath = 'C:/app/resources'
    let captured: TuiPtySpawnOptions | null = null
    const launcher = new EurekaTuiLauncher({
      spawnPty: (_file, _args, options) => {
        captured = options
        return fakePty()
      },
      createWindow: () => fakeWindow() as any,
      projectRoot: () => 'C:/proj',
      resolveBridgeUrl: () => 'http://127.0.0.1:8770',
      binaryExists: () => true,
      isPackaged: () => true,
      userDataPath: () => 'C:/UD',
      controlEnv: () => ({ baseUrl: 'http://127.0.0.1:6000', token: 'tok', instanceTag: 'dev-1' })
    })
    try {
      launcher.spawn()
    } finally {
      launcher.kill()
    }
    expect(captured).not.toBeNull()
    const env = captured!.env
    const parts = String(env.PATH).split(';')
    expect(parts).toContain('C:\\bundle\\python')
    expect(parts).toContain('C:\\bundle\\node')
    expect(parts).toContain('C:\\bundle\\git\\cmd')
    expect(parts).toContain('C:\\bundle\\git\\usr\\bin')
    expect(env.PYTHONDONTWRITEBYTECODE).toBe('1')
    // 消毒语义保持：父实例态键被剔除；control 注入保留
    expect(env.EUREKA_SPECTRUM_OFFSET).toBeUndefined()
    expect(env.EUREKA_CONTROL_BASE_URL).toBe('http://127.0.0.1:6000')
    expect(env.EUREKA_CONTROL_TOKEN).toBe('tok')
    // H5：cwd 落 <userData>/eureka/tui，不在 runtimeRoot
    expect(captured!.cwd.replace(/\\/g, '/')).toBe('C:/UD/eureka/tui')
    expect(captured!.cwd).not.toContain(RUNTIME_ROOT)
  })
})
