/**
 * SI spawn env / start_dev flag isolation contract tests (2026-12-15 multi-open fix).
 *
 * Parent GUI = `start_dev.py --target chatbox --renderer prebuilt --foreground`; its main env
 * carries EUREKA_TARGET=chatbox / EUREKA_RENDERER=prebuilt / EUREKA_MADOKA_ENABLED=0 and the
 * shared-isolation env. Self-iteration spawn must NOT inherit those (target full + renderer dev
 * + full isolation), while regular spawn must KEEP target/renderer/madoka (chatbox prebuilt
 * multi-open non-regression) and clear isolation/guard state.
 */
import path from 'node:path'

import { describe, expect, it, vi } from 'vitest'

import { getProjectRoot } from '../../apiServer/portSpectrum'
import { buildRegularSpawnEnv, buildSelfIterationSpawnEnv } from '../EurekaInstanceLauncher'

const TEST_ROOT = 'D:/eureka_agent'

const PARENT_CHATBOX_ENV: Record<string, string> = {
  EUREKA_TARGET: 'chatbox',
  EUREKA_RENDERER: 'prebuilt',
  EUREKA_MADOKA_ENABLED: '0',
  EUREKA_ISOLATION: 'shared',
  EUREKA_PROKARYON_PORT: '43336',
  EUREKA_HSG_PORT: '28779',
  EUREKA_TRUTH_DB: 'D:/shared/truth.db',
  EUREKA_MADOKA_STATE_PATH: 'D:/parent/madoka.json',
  EUREKA_MADOKA_AUDIT_PATH: 'D:/parent/madoka_events.jsonl',
  EUREKA_KERNEL_LEASE_PATH: 'D:/parent/lease.json',
  EUREKA_KERNEL_STANDALONE_GUARD_PATH: 'D:/parent/kernel_guard.json',
  EUREKA_KERNEL_LOCK_PATH: 'D:/parent/kernel_shared.lock',
  EUREKA_KERNEL_LAUNCH_LOCK_PATH: 'D:/parent/kernel_launch.lock',
  EUREKA_KERNEL_EVENTS_PATH: 'D:/parent/kernel_events.log',
  EUREKA_BRIDGE_STANDALONE_GUARD_PATH: 'D:/parent/bridge_guard.json',
  EUREKA_BRIDGE_STANDALONE_EVENTS: 'D:/parent/bridge_events.log',
  EUREKA_F34_GUARD_PIDFILE_PATH: 'D:/parent/f34.pid',
  EUREKA_F34_GUARD_HEARTBEAT_PATH: 'D:/parent/f34_heartbeat.json',
  EUREKA_F34_GUARD_EVENTS_PATH: 'D:/parent/f34_events.jsonl',
  EUREKA_F34_GUARD_LOG_PATH: 'D:/parent/f34.log',
  EUREKA_F34_GUARD_SHARED_LOCK_PATH: 'D:/parent/f34.lock',
  EUREKA_F34_AGENTS_DB: 'D:/parent/agents.db',
  EUREKA_TIME_WALL_GRANT_PATH: 'D:/parent/grants.json',
  EUREKA_BASH_KILL_AUDIT_PATH: 'D:/parent/bash_kills.jsonl',
  EUREKA_HSG_GUARD_PATH: 'D:/parent/hsg/hsg_guard.json',
  EUREKA_HSG_GUARD_LOCK_PATH: 'D:/parent/hsg/hsg.lock',
  EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH: 'D:/parent/hsg/hsg_launch.lock',
  EUREKA_HSG_GUARD_EVENTS_PATH: 'D:/parent/hsg/hsg_events.log',
  EUREKA_HSG_WARD_STDOUT_PATH: 'D:/parent/hsg/ward_out.log',
  EUREKA_HSG_WARD_STDERR_PATH: 'D:/parent/hsg/ward_err.log',
  EUREKA_HSG_GUARD_STDOUT_PATH: 'D:/parent/hsg/guard_out.log',
  EUREKA_HSG_GUARD_STDERR_PATH: 'D:/parent/hsg/guard_err.log',
  EUREKA_CUI_GUARD_PATH: 'D:/parent/cui/cui_guard.json',
  EUREKA_CUI_GUARD_LOCK_PATH: 'D:/parent/cui/cui.lock',
  EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH: 'D:/parent/cui/cui_launch.lock',
  EUREKA_CUI_GUARD_EVENTS_PATH: 'D:/parent/cui/cui_events.log',
  EUREKA_CUI_WARD_STDOUT_PATH: 'D:/parent/cui/ward_out.log',
  EUREKA_CUI_WARD_STDERR_PATH: 'D:/parent/cui/ward_err.log',
  EUREKA_CUI_GUARD_STDOUT_PATH: 'D:/parent/cui/guard_out.log',
  EUREKA_CUI_GUARD_STDERR_PATH: 'D:/parent/cui/guard_err.log',
  EUREKA_CUI_DATA_DIR: 'D:/parent/cui',
  EUREKA_PROKARYON_LOG_DIR: 'D:/parent/kernel_logs',
  EUREKA_PROKARYON_SIDECAR: 'D:/parent/prokaryon_sidecar.json',
  EUREKA_LOCAL_MODEL_SIDECAR: 'D:/parent/local_model.json',
  EUREKA_PROVIDER_KEYS_PATH: 'D:/parent/provider_keys.json',
  PATH: 'C:/keep'
}

const FULL_ISOLATION_GUARD_KEYS = [
  'EUREKA_TRUTH_DB',
  'EUREKA_MADOKA_STATE_PATH',
  'EUREKA_MADOKA_AUDIT_PATH',
  'EUREKA_KERNEL_LEASE_PATH',
  'EUREKA_KERNEL_STANDALONE_GUARD_PATH',
  'EUREKA_KERNEL_LOCK_PATH',
  'EUREKA_KERNEL_LAUNCH_LOCK_PATH',
  'EUREKA_KERNEL_EVENTS_PATH',
  'EUREKA_BRIDGE_STANDALONE_GUARD_PATH',
  'EUREKA_BRIDGE_STANDALONE_EVENTS',
  'EUREKA_F34_GUARD_PIDFILE_PATH',
  'EUREKA_F34_GUARD_HEARTBEAT_PATH',
  'EUREKA_F34_GUARD_EVENTS_PATH',
  'EUREKA_F34_GUARD_LOG_PATH',
  'EUREKA_F34_GUARD_SHARED_LOCK_PATH',
  'EUREKA_F34_AGENTS_DB',
  'EUREKA_TIME_WALL_GRANT_PATH',
  'EUREKA_BASH_KILL_AUDIT_PATH',
  'EUREKA_HSG_GUARD_PATH',
  'EUREKA_HSG_GUARD_LOCK_PATH',
  'EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH',
  'EUREKA_HSG_GUARD_EVENTS_PATH',
  'EUREKA_HSG_WARD_STDOUT_PATH',
  'EUREKA_HSG_WARD_STDERR_PATH',
  'EUREKA_HSG_GUARD_STDOUT_PATH',
  'EUREKA_HSG_GUARD_STDERR_PATH',
  'EUREKA_CUI_GUARD_PATH',
  'EUREKA_CUI_GUARD_LOCK_PATH',
  'EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH',
  'EUREKA_CUI_GUARD_EVENTS_PATH',
  'EUREKA_CUI_WARD_STDOUT_PATH',
  'EUREKA_CUI_WARD_STDERR_PATH',
  'EUREKA_CUI_GUARD_STDOUT_PATH',
  'EUREKA_CUI_GUARD_STDERR_PATH',
  'EUREKA_CUI_DATA_DIR',
  'EUREKA_PROKARYON_LOG_DIR',
  'EUREKA_PROKARYON_SIDECAR',
  'EUREKA_LOCAL_MODEL_SIDECAR',
  'EUREKA_PROVIDER_KEYS_PATH'
] as const

describe('si-spawn env: parent prebuilt chatbox env must not leak into self-iteration child', () => {
  it('buildSelfIterationSpawnEnv: drops target/renderer/madoka + shared isolation + full-isolation guard keys, forces full', () => {
    const env = buildSelfIterationSpawnEnv(0, TEST_ROOT, { ...PARENT_CHATBOX_ENV })

    for (const k of [
      'EUREKA_TARGET',
      'EUREKA_RENDERER',
      'EUREKA_MADOKA_ENABLED',
      'EUREKA_PROKARYON_PORT',
      'EUREKA_HSG_PORT',
      'EUREKA_TRUTH_DB',
      'EUREKA_MADOKA_STATE_PATH',
      'EUREKA_KERNEL_LEASE_PATH',
      ...FULL_ISOLATION_GUARD_KEYS
    ] as const) {
      expect(env[k], `${k} leaked from parent prebuilt chatbox env into SI child`).toBeUndefined()
    }
    expect(env.EUREKA_ISOLATION).toBe('full')
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.EUREKA_SELF_ITERATION_SUFFIX).toBe('0')
    expect(env.PATH).toBe('C:/keep')
  })
})

describe('regular-spawn env: chatbox prebuilt multi-open non-regression + isolation/guard sanitize', () => {
  it('buildRegularSpawnEnv: keeps target/renderer/madoka flags, clears isolation/guard state, injects offset', () => {
    const env = buildRegularSpawnEnv(100, TEST_ROOT, { ...PARENT_CHATBOX_ENV })

    expect(env.EUREKA_TARGET).toBe('chatbox')
    expect(env.EUREKA_RENDERER).toBe('prebuilt')
    expect(env.EUREKA_MADOKA_ENABLED).toBe('0')

    for (const k of [
      'EUREKA_ISOLATION',
      'EUREKA_PROKARYON_PORT',
      'EUREKA_HSG_PORT',
      'EUREKA_TRUTH_DB',
      'EUREKA_MADOKA_STATE_PATH',
      'EUREKA_MADOKA_AUDIT_PATH',
      'EUREKA_KERNEL_LEASE_PATH',
      ...FULL_ISOLATION_GUARD_KEYS
    ] as const) {
      expect(env[k], `${k} leaked into regular multi-open child`).toBeUndefined()
    }
    expect(env.EUREKA_SPECTRUM_OFFSET).toBe('100')
    expect(env.EUREKA_PROJECT_ROOT).toBe(TEST_ROOT)
    expect(env.PATH).toBe('C:/keep')
  })
})

describe('start_dev.py contract: --self-iteration env self-set in main + forced full isolation', () => {
  const readStartDev = async (): Promise<string> => {
    const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    return realFs.readFileSync(path.join(getProjectRoot(), 'start_dev.py'), 'utf-8')
  }

  const sliceBlock = (src: string, header: string): string => {
    const start = src.indexOf(header)
    expect(start, `block header not found: ${header}`).toBeGreaterThan(-1)
    const rest = src.slice(start + header.length)
    const nextDef = rest.search(/\r?\ndef |\r?\nclass /)
    return header + (nextDef === -1 ? rest : rest.slice(0, nextDef))
  }

  it('main(): sets EUREKA_SELF_ITERATION=1 from --self-iteration before any cmd_status/cmd_stop/cmd_detach/run_foreground', async () => {
    const src = await readStartDev()
    const mainBlock = sliceBlock(src, 'def main():')
    expect(mainBlock).toMatch(/args\.self_iteration|getattr\(args,\s*['"]self_iteration['"]/)
    expect(mainBlock).toMatch(/os\.environ\[['"]EUREKA_SELF_ITERATION['"]\]\s*=\s*['"]1['"]/)
    const envSetAt = mainBlock.search(/os\.environ\[['"]EUREKA_SELF_ITERATION['"]\]\s*=\s*['"]1['"]/)
    for (const call of ['cmd_status(', 'cmd_stop(', 'cmd_detach(', 'run_foreground(']) {
      const at = mainBlock.indexOf(call)
      expect(at, `${call} not found in main`).toBeGreaterThan(-1)
      expect(envSetAt, `EUREKA_SELF_ITERATION self-set must precede ${call}`).toBeLessThan(at)
    }
  })

  it('_startup_and_wait(): resolves self_iteration before isolation and forces isolation=full for SI', async () => {
    const src = await readStartDev()
    const block = sliceBlock(src, 'def _startup_and_wait(')
    const selfIterationAt = block.search(/self_iteration\s*=\s*resolve_self_iteration\(/)
    const isolationAt = block.search(/isolation\s*=\s*resolve_isolation\(/)
    expect(selfIterationAt, 'self_iteration resolution not found').toBeGreaterThan(-1)
    expect(isolationAt, 'isolation resolution not found').toBeGreaterThan(-1)
    expect(selfIterationAt, 'self_iteration must be resolved before isolation').toBeLessThan(isolationAt)
    expect(block).toMatch(/if\s+self_iteration\s+and\s+isolation\s*!=\s*['"]full['"]/)
    expect(block).toMatch(/isolation\s*=\s*['"]full['"]/)
  })
})
