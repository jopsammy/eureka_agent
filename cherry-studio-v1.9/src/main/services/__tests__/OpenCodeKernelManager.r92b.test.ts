/**
 * F21 R9-2β F8 — 自迭代核 plugin 依赖预置（通道 A · main project）。
 *
 * 变更档：20261007_模块0_桥过载与实例可用性修复.md（F8）。
 * 机制（勘察定谳）：核启动 config.ts 对配置目录后台 Npm.install
 * `@opencode-ai/plugin@<核版本>`；npm.ts install 幂等短路 = node_modules 存在
 * **且** package-lock root dependencies 键集覆盖声明依赖（checkDirty，只比名）。
 * 自迭代 XDG_CONFIG_HOME 全新空目录 → reify 拉 registry 不存在的 dev 版 → 失败。
 * 预置 = 仓内 vendored 副本 + 声明文件 → checkDirty 命中 → 跳过 reify（离线确定性）。
 *
 * 红先证：presnap 上 preseedKernelPluginDeps 方法不存在 ⇒ 全部用例 RED
 * （red_main_ocm.txt）；修复后 GREEN。
 * 纪律：node:child_process 整 mock（不真拉进程，同 u4b 测试先例）。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const cpMock = vi.hoisted(() => ({
  execSync: vi.fn(),
  execFileSync: vi.fn(),
  spawn: vi.fn()
}))

vi.mock('node:child_process', () => ({
  execSync: cpMock.execSync,
  execFileSync: cpMock.execFileSync,
  spawn: cpMock.spawn,
  default: { execSync: cpMock.execSync, execFileSync: cpMock.execFileSync, spawn: cpMock.spawn }
}))

// 解除 tests/main.setup.ts 对 node:fs / node:os 的全局 mock（缺 tmpdir/mkdtempSync/
// rmSync/cpSync）——本用例需真实临时目录与真实目录复制（同 bridgeRuntimeParams.f1 先例）。
vi.mock('node:fs', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:fs')>()
  return { ...actual, default: actual }
})
vi.mock('node:os', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:os')>()
  return { ...actual, default: actual }
})

import { OpenCodeKernelManager } from '../OpenCodeKernelManager'

const prevXdg = process.env.XDG_CONFIG_HOME
let tmpConfigHome = ''

beforeEach(() => {
  tmpConfigHome = fs.mkdtempSync(path.join(os.tmpdir(), 'r92b-ocm-'))
  process.env.XDG_CONFIG_HOME = tmpConfigHome
})

afterEach(() => {
  if (prevXdg === undefined) delete process.env.XDG_CONFIG_HOME
  else process.env.XDG_CONFIG_HOME = prevXdg
  fs.rmSync(tmpConfigHome, { recursive: true, force: true })
  vi.restoreAllMocks()
})

function configDir(): string {
  return path.join(tmpConfigHome, 'opencode')
}

describe('F21 R9-2β F8：核 plugin 依赖预置（vendored 离线 + checkDirty 短路）', () => {
  it('空配置目录 → 预置 vendored plugin + package.json/lock 声明（checkDirty 可短路）', () => {
    const mgr = new OpenCodeKernelManager()
    ;(mgr as unknown as { preseedKernelPluginDeps: () => void }).preseedKernelPluginDeps()
    const pluginPkg = path.join(configDir(), 'node_modules', '@opencode-ai', 'plugin', 'package.json')
    expect(fs.existsSync(pluginPkg), 'vendored plugin 须就位').toBe(true)
    const pkg = JSON.parse(fs.readFileSync(path.join(configDir(), 'package.json'), 'utf8')) as {
      dependencies: Record<string, string>
    }
    expect(Object.keys(pkg.dependencies)).toContain('@opencode-ai/plugin')
    const lock = JSON.parse(fs.readFileSync(path.join(configDir(), 'package-lock.json'), 'utf8')) as {
      packages: Record<string, { dependencies?: Record<string, string> }>
    }
    // checkDirty 判据：声明依赖名 ⊆ lock root dependencies 键集
    expect(Object.keys(lock.packages[''].dependencies ?? {})).toContain('@opencode-ai/plugin')
  })

  it('幂等：已预置目录二次调用零改动', () => {
    const mgr = new OpenCodeKernelManager()
    ;(mgr as unknown as { preseedKernelPluginDeps: () => void }).preseedKernelPluginDeps()
    const lockPath = path.join(configDir(), 'package-lock.json')
    const before = fs.readFileSync(lockPath, 'utf8')
    ;(mgr as unknown as { preseedKernelPluginDeps: () => void }).preseedKernelPluginDeps()
    expect(fs.readFileSync(lockPath, 'utf8')).toBe(before)
  })

  it('fail-loud：目标不可写（路径被文件占位）→ throw（不得静默留待 prompt 期 UnknownError）', () => {
    // ESM 下 vi.spyOn(fs, 'cpSync') 不可行（namespace 不可配置）——改用结构性
    // 故障注入：把目标目录父链占位为文件，mkdirSync 必然失败（真实 fs 路径错误）。
    fs.mkdirSync(path.join(tmpConfigHome, 'opencode'), { recursive: true })
    fs.writeFileSync(path.join(tmpConfigHome, 'opencode', 'node_modules'), 'occupier')
    const mgr = new OpenCodeKernelManager()
    expect(() =>
      (mgr as unknown as { preseedKernelPluginDeps: () => void }).preseedKernelPluginDeps()
    ).toThrowError(/fail-loud/)
  })
})
