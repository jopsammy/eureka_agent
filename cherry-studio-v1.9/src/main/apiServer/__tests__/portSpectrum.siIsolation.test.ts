/**
 * F21 M2 批 —— SI（自迭代）隔离补口回归（通道 A · main project）。
 *
 * 变更档：.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md
 *
 * 判据（popper-sword-coding）：
 * - J1（TS 侧）：`ensureSelfIterationEnv` 注入 `EUREKA_BRIDGE_ANCHORS_DIR = <base>/.anchors`
 *   （目录名带点——核内 Homura 权限「中段 .anchors 通配变体」allow 的兼容键；M1 A-1 收口）。
 * - J4（packaged fixf 补口）：`EUREKA_KERNEL_CONFIG_PATH = <base>/opencode-config/opencode/opencode.json`
 *   （对齐核实际读取 `$XDG_CONFIG_HOME/opencode/opencode.json`；与 start_dev.py:486-488 同形）。
 * - 幂等：已显式设置的 env 不被覆盖（既有语义，防回归）。
 * - 红先证：修复前本套件 RED 跑 = 上述断言必败（证据 test_reports/f21/r10/m2/red_vitest_siIsolation.txt）；
 *   修复后全绿（green_vitest_m2.txt）。
 * - 器械自检：先断言 applied 映射非空（观测动作确实发生，防「恒真判据」）。
 * - 沙箱说明：main.setup.ts 对 node:os / node:fs 全局 mock（无 tmpdir/mkdtempSync），
 *   故本套件用**纯字符串假根**（不做真实目录 IO；ensureSelfIterationEnv 的 mkdirSync 为
 *   替身 vi.fn，不触盘）——零接触运行实例目录。
 */
import fs from 'node:fs'
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ensureSelfIterationEnv } from '../portSpectrum'

const KEYS = [
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_INSTANCE_TAG',
  'EUREKA_PROJECT_ROOT',
  'EUREKA_DEV_USER_DATA',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_BRIDGE_ANCHORS_DIR',
  'EUREKA_LEDGER_PATH',
  'EUREKA_SUBMISSION_LEDGER_PATH',
  'EUREKA_BRIDGE_LOG_DIR',
  'EUREKA_BRIDGE_STDERR_PATH',
  'EUREKA_BRIDGE_GUARDIAN_EVENTS',
  'XDG_DATA_HOME',
  'XDG_CACHE_HOME',
  'XDG_CONFIG_HOME',
  'XDG_STATE_HOME'
] as const

/** 纯字符串假工程根（node:fs/os 在 main.setup.ts 被全局 mock，不做真实 IO）。 */
const TMP_ROOT = 'D:/mock/m2-si-iso'

describe('F21-M2：ensureSelfIterationEnv 隔离补口（anchors 分流 + fixf 对齐）', () => {
  let saved: Record<string, string | undefined>

  beforeEach(() => {
    saved = Object.fromEntries(KEYS.map((k) => [k, process.env[k]]))
    for (const k of KEYS) delete process.env[k]
    process.env.EUREKA_PROJECT_ROOT = TMP_ROOT
    process.env.EUREKA_SELF_ITERATION = '1'
  })

  afterEach(() => {
    for (const k of KEYS) {
      if (saved[k] === undefined) delete process.env[k]
      else process.env[k] = saved[k]
    }
  })

  const baseDir = () => path.join(TMP_ROOT, '.eureka-self-iteration', 'self-iteration-20000')

  it('J1：EUREKA_BRIDGE_ANCHORS_DIR = <base>/.anchors（目录名带点，核 Homura 权限兼容键）', () => {
    const applied = ensureSelfIterationEnv()
    // 器械自检：观测动作确实发生（applied 非空、目标键已赋值）
    expect(Object.keys(applied).length).toBeGreaterThan(0)
    expect(process.env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(path.join(baseDir(), '.anchors'))
    expect(path.basename(process.env.EUREKA_BRIDGE_ANCHORS_DIR!)).toBe('.anchors')
  })

  it('J4：EUREKA_KERNEL_CONFIG_PATH = <base>/opencode-config/opencode/opencode.json（fixf 同形）', () => {
    ensureSelfIterationEnv()
    expect(process.env.EUREKA_KERNEL_CONFIG_PATH).toBe(
      path.join(baseDir(), 'opencode-config', 'opencode', 'opencode.json')
    )
  })

  it('J4 一致性：kernel config 路径位于 XDG_CONFIG_HOME 根之下（双源不漂移）', () => {
    ensureSelfIterationEnv()
    const configHome = process.env.XDG_CONFIG_HOME!
    expect(configHome).toBe(path.join(baseDir(), 'opencode-config'))
    expect(process.env.EUREKA_KERNEL_CONFIG_PATH!.startsWith(configHome)).toBe(true)
  })

  it('幂等：已显式设置的值不被覆盖（start_dev 注入优先语义保持）', () => {
    process.env.EUREKA_KERNEL_CONFIG_PATH = 'D:/keep-me.json'
    process.env.EUREKA_BRIDGE_ANCHORS_DIR = 'D:/keep-me-anchors'
    ensureSelfIterationEnv()
    expect(process.env.EUREKA_KERNEL_CONFIG_PATH).toBe('D:/keep-me.json')
    expect(process.env.EUREKA_BRIDGE_ANCHORS_DIR).toBe('D:/keep-me-anchors')
  })

  it('全量显式预置（packaged SI child env）→ applied 为空且不 mkdir projectRoot/.eureka-self-iteration', () => {
    const preset: Record<string, string> = {
      EUREKA_DEV_USER_DATA: 'C:/child/userData',
      EUREKA_KERNEL_CONFIG_PATH: 'C:/child/eureka/opencode-config/opencode/opencode.json',
      EUREKA_BRIDGE_ANCHORS_DIR: 'C:/child/eureka/anchors',
      XDG_DATA_HOME: 'C:/child/eureka/opencode-data',
      XDG_CACHE_HOME: 'C:/child/eureka/opencode-cache',
      XDG_CONFIG_HOME: 'C:/child/eureka/opencode-config',
      XDG_STATE_HOME: 'C:/child/eureka/opencode-state',
      EUREKA_LEDGER_PATH: 'C:/child/eureka/ledger/events.jsonl',
      EUREKA_SUBMISSION_LEDGER_PATH: 'C:/child/eureka/ledger/submission_events.jsonl',
      EUREKA_BRIDGE_LOG_DIR: 'C:/child/eureka/bridge/logs',
      EUREKA_BRIDGE_STDERR_PATH: 'C:/child/eureka/bridge/logs/bridge_stderr.log',
      EUREKA_BRIDGE_GUARDIAN_EVENTS: 'C:/child/eureka/bridge/bridge_guardian_events.log'
    }
    for (const [key, value] of Object.entries(preset)) process.env[key] = value
    vi.mocked(fs.mkdirSync).mockClear()
    const applied = ensureSelfIterationEnv()
    expect(applied).toEqual({})
    expect(fs.mkdirSync).not.toHaveBeenCalled()
  })

  it('无/部分预置（dev 路径）→ 仍创建 base 目录（既有逻辑保持）', () => {
    vi.mocked(fs.mkdirSync).mockClear()
    const applied = ensureSelfIterationEnv()
    expect(Object.keys(applied).length).toBeGreaterThan(0)
    expect(fs.mkdirSync).toHaveBeenCalledWith(baseDir(), { recursive: true })
  })
})
