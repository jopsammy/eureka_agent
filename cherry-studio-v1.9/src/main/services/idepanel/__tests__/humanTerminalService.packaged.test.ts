/**
 * H3：humanTerminalService 打包态 spawn env 含 bundled 工具 PATH（含 MinGit usr/bin）。
 * 不改 PTY 消毒语义（人类终端原本原样继承 env）。
 */
import { describe, expect, it } from 'vitest'

import {
  HumanTerminalService,
  type PtyLike,
  type PtySpawnOptions
} from '../humanTerminalService'

const RUNTIME_ROOT = 'C:\\bundle'

function fakePty(): PtyLike {
  return {
    pid: 4700,
    onData: () => {},
    onExit: () => {},
    write: () => {},
    resize: () => {},
    kill: () => {}
  }
}

describe('H3 humanTerminalService 打包态 bundled PATH', () => {
  it('packaged：PATH 前置 bundled 工具目录（含 git/usr/bin）+ PYTHONDONTWRITEBYTECODE；输入 env 不被修改', () => {
    const spawns: Array<{ options: PtySpawnOptions }> = []
    const baseEnv: NodeJS.ProcessEnv = {
      PATH: 'C:\\Windows',
      KEEP: 'yes',
      EUREKA_RUNTIME_ROOT: RUNTIME_ROOT,
      EUREKA_IS_PACKAGED: '1'
    }
    const service = new HumanTerminalService({
      spawnPty: (_file, _args, options) => {
        spawns.push({ options })
        return fakePty()
      },
      env: () => baseEnv,
      isPackaged: () => true,
      defaultCwd: () => 'C:/fake-home'
    })

    service.spawn(1, { cols: 80, rows: 24 })
    expect(spawns.length).toBe(1)
    const env = spawns[0].options.env
    const parts = String(env.PATH).split(';')
    expect(parts).toContain('C:\\bundle\\python')
    expect(parts).toContain('C:\\bundle\\node')
    expect(parts).toContain('C:\\bundle\\git\\cmd')
    expect(parts).toContain('C:\\bundle\\git\\usr\\bin')
    expect(parts).toContain('C:\\Windows')
    expect(env.KEEP).toBe('yes')
    expect(env.PYTHONDONTWRITEBYTECODE).toBe('1')
    // 不修改传入/全局 env
    expect(baseEnv.PATH).toBe('C:\\Windows')
  })

  it('dev：env 原样透传（PATH 不变、无 bundled 注入）', () => {
    const spawns: Array<{ options: PtySpawnOptions }> = []
    const baseEnv: NodeJS.ProcessEnv = { PATH: 'C:\\Windows', KEEP: 'yes', EUREKA_RUNTIME_ROOT: RUNTIME_ROOT }
    const service = new HumanTerminalService({
      spawnPty: (_file, _args, options) => {
        spawns.push({ options })
        return fakePty()
      },
      env: () => baseEnv,
      isPackaged: () => false,
      defaultCwd: () => 'C:/fake-home'
    })
    service.spawn(1, { cols: 80, rows: 24 })
    expect(spawns[0].options.env.PATH).toBe('C:\\Windows')
    expect(spawns[0].options.env.PYTHONDONTWRITEBYTECODE).toBeUndefined()
  })
})
