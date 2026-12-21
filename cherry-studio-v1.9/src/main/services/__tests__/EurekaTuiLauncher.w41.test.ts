/**
 * f48 W4.1（Gap2 / E3·C4 收尾）· EurekaTuiLauncher ↔ EurekaControlEndpoint 同源接线 — 通道 A 单测。
 *
 * 缺口：C4 用 `new EurekaControlEndpoint(...)`，而 launcher 读模块级单例 → TUI 拿不到 descriptor/env。
 * 修复：bootstrap 把实际启动端点注册为 TUI 注入源（`setEurekaControlEnvSource`），launcher 从同一实例
 * 读 base/token/tag/descriptor（同源）。
 *
 * 承载判据：FC10（E3 端点/故障源 → TUI 注入面）。
 * 证据落点：`test_reports/gui-tray-lifecycle/fc10/w4_1/`（RED/GREEN/result/notes）。
 */
import { afterEach, describe, expect, it } from 'vitest'

import { setEurekaControlEnvSource } from '../EurekaLifecycleBootstrap'
import {
  buildTuiSpawnEnv,
  EurekaTuiLauncher,
  TUI_SANITIZE_ENV_KEYS,
  type EurekaTuiControlEnv,
  type TuiPty,
  type TuiPtySpawnOptions
} from '../EurekaTuiLauncher'

const SELF_TAG = 'dev-100'
const BASE = 'http://127.0.0.1:61234'
const TOKEN = 'secret-token-xyz'
const DESCRIPTOR = 'C:/tmp/eureka-control/control-dev-100.json'

function fakeWindow() {
  return {
    isDestroyed: () => false,
    focus: () => {},
    close: () => {},
    destroy: () => {},
    on: () => {},
    webContents: {
      on: () => {},
      send: () => {},
      isDestroyed: () => false
    }
  }
}

function fakePty(pid = 4242): TuiPty {
  return {
    pid,
    onData: () => {},
    onExit: () => {},
    write: () => {},
    resize: () => {},
    kill: () => {}
  }
}

const W41_RED = process.env.EUREKA_F48_W41_RED === '1'

afterEach(() => {
  setEurekaControlEnvSource(null)
})

describe('f48 W4.1 · buildTuiSpawnEnv 注入 descriptor 路径（与 endpoint 同源）', () => {
  it('注入 base/token/tag + descriptor 路径', () => {
    const control: EurekaTuiControlEnv = {
      baseUrl: BASE,
      token: TOKEN,
      instanceTag: SELF_TAG,
      descriptorPath: DESCRIPTOR
    }
    const env = buildTuiSpawnEnv({}, control)
    expect(env.EUREKA_CONTROL_BASE_URL).toBe(BASE)
    expect(env.EUREKA_CONTROL_TOKEN).toBe(TOKEN)
    expect(env.EUREKA_INSTANCE_TAG).toBe(SELF_TAG)
    expect(env.EUREKA_CONTROL_DESCRIPTOR_PATH).toBe(DESCRIPTOR)
  })

  it('control 缺席 → 不注入（不伪造可用端点）', () => {
    const env = buildTuiSpawnEnv({}, null)
    expect(env.EUREKA_CONTROL_BASE_URL).toBeUndefined()
    expect(env.EUREKA_CONTROL_TOKEN).toBeUndefined()
    expect(env.EUREKA_CONTROL_DESCRIPTOR_PATH).toBeUndefined()
  })

  it('descriptor 路径键在消毒清单内（父实例上下文不串染）', () => {
    expect(TUI_SANITIZE_ENV_KEYS).toContain('EUREKA_CONTROL_DESCRIPTOR_PATH')
  })
})

describe('f48 W4.1 · launcher 从注册的同一端点实例取 env（spawn 注入）', () => {
  it('spawn 时 PTY env 含注册端点同源 base/token/tag/descriptor', () => {
    const source = {
      getControlEnv: () => ({ baseUrl: BASE, token: TOKEN, instanceTag: SELF_TAG }),
      getState: () => ({ descriptorPath: DESCRIPTOR })
    }
    setEurekaControlEnvSource(source)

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
      isPackaged: () => false,
      userDataPath: () => 'C:/userData'
    })

    try {
      launcher.spawn()
    } finally {
      launcher.kill()
    }

    expect(captured).not.toBeNull()
    const env = captured!.env
    expect(env.EUREKA_CONTROL_BASE_URL).toBe(BASE)
    expect(env.EUREKA_CONTROL_TOKEN).toBe(TOKEN)
    expect(env.EUREKA_INSTANCE_TAG).toBe(SELF_TAG)
    expect(env.EUREKA_CONTROL_DESCRIPTOR_PATH).toBe(DESCRIPTOR)
  })

  it('未注册源（单例未启动）→ 不注入 control env（诚实：无系统退出路径）', () => {
    setEurekaControlEnvSource(null)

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
      isPackaged: () => false,
      userDataPath: () => 'C:/userData'
    })

    try {
      launcher.spawn()
    } finally {
      launcher.kill()
    }

    expect(captured).not.toBeNull()
    expect(captured!.env.EUREKA_CONTROL_BASE_URL).toBeUndefined()
    expect(captured!.env.EUREKA_CONTROL_TOKEN).toBeUndefined()
  })
})

describe.skipIf(!W41_RED)('f48 W4.1 · RED 反事实（必须失败）', () => {
  it('RED：注册同源端点后仍不注入 control env（反事实）', () => {
    setEurekaControlEnvSource({
      getControlEnv: () => ({ baseUrl: BASE, token: TOKEN, instanceTag: SELF_TAG }),
      getState: () => ({ descriptorPath: DESCRIPTOR })
    })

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
      isPackaged: () => false,
      userDataPath: () => 'C:/userData'
    })

    try {
      launcher.spawn()
    } finally {
      launcher.kill()
    }

    // 反事实断言：注册同源端点后不应注入（正确实现会注入 → 本行必失败）
    expect(captured!.env.EUREKA_CONTROL_BASE_URL).toBeUndefined()
  })
})
