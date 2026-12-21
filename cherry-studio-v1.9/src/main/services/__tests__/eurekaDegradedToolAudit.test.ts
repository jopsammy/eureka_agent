/**
 * eurekaDegradedToolAudit 单测（F44-A / A2）。
 *
 * 钉死：
 * - `isDegradedModelRef` 正/反（eureka-local: / Cherry-eureka-local:）。
 * - `appendDegradedToolAudit` 经 env 覆盖写临时真实文件：行数 / 字段 / degraded=true / ok 正确。
 * - 写盘失败（append 抛错）→ 不 throw + warn（不阻断工具）。
 * - `resolveDegradedToolAuditPath`：env 覆盖优先；否则 cwd 可推导根 + join。
 *
 * 背景：`tests/main.setup.ts` 全局 mock `node:fs` / `node:path` / `node:os`，
 * 故这里用 `vi.importActual` 取真实模块，并通过 deps 注入到审计模块。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import type * as NodeFs from 'node:fs'
import type * as NodeOs from 'node:os'
import type * as NodePath from 'node:path'

import {
  appendDegradedToolAudit,
  isDegradedModelRef,
  resolveDegradedToolAuditPath,
  type DegradedToolAuditRecord
} from '../eurekaDegradedToolAudit'

const cleanupDirs: string[] = []

afterEach(async () => {
  const fs = await vi.importActual<typeof NodeFs>('node:fs')
  for (const dir of cleanupDirs.splice(0)) {
    try {
      fs.rmSync(dir, { recursive: true, force: true })
    } catch {
      /* ignore */
    }
  }
})

async function realModules() {
  const fs = await vi.importActual<typeof NodeFs>('node:fs')
  const path = await vi.importActual<typeof NodePath>('node:path')
  const os = await vi.importActual<typeof NodeOs>('node:os')
  return { fs, path, os }
}

function baseDeps(
  file: string,
  mods: Awaited<ReturnType<typeof realModules>>,
  logger?: { warn: (message: string, meta?: Record<string, unknown>) => void }
) {
  return {
    env: () => ({ EUREKA_DEGRADED_TOOL_AUDIT_PATH: file }),
    appendFileSync: (target: string, data: string) => mods.fs.appendFileSync(target, data),
    mkdirSync: (dir: string, options?: { recursive?: boolean }) => mods.fs.mkdirSync(dir, options),
    dirname: (target: string) => mods.path.dirname(target),
    ...(logger ? { logger } : {})
  }
}

function record(overrides: Partial<DegradedToolAuditRecord> = {}): DegradedToolAuditRecord {
  return {
    ts: '2026-12-02T00:00:00.000Z',
    sessionId: 'session-1',
    kernelSessionId: 'kernel-1',
    toolCallId: 'call-1',
    toolName: 'read',
    kind: 'called',
    ok: true,
    degraded: true,
    ...overrides
  }
}

describe('isDegradedModelRef', () => {
  it('识别 eureka-local: 与 Cherry-eureka-local: 前缀', () => {
    expect(isDegradedModelRef('eureka-local:qwen2.5-0.5b-instruct-q3_k_m')).toBe(true)
    expect(isDegradedModelRef('Cherry-eureka-local:qwen2.5-0.5b-instruct-q3_k_m')).toBe(true)
  })

  it('非降级 / 空值 → false', () => {
    expect(isDegradedModelRef('openai:gpt-4')).toBe(false)
    expect(isDegradedModelRef('Cherry-openai:gpt-4')).toBe(false)
    expect(isDegradedModelRef('eureka-localx:model')).toBe(false)
    expect(isDegradedModelRef('')).toBe(false)
    expect(isDegradedModelRef(null)).toBe(false)
    expect(isDegradedModelRef(undefined)).toBe(false)
  })
})

describe('appendDegradedToolAudit', () => {
  it('经 env 覆盖写临时 JSONL：行数 / 字段 / degraded=true / ok 正确', async () => {
    const mods = await realModules()
    const dir = mods.fs.mkdtempSync(mods.path.join(mods.os.tmpdir(), 'f44-audit-'))
    cleanupDirs.push(dir)
    const file = mods.path.join(dir, 'degraded_tools.jsonl')
    const deps = baseDeps(file, mods)

    expect(appendDegradedToolAudit(record({ kind: 'called', ok: true }), deps)).toBe(true)
    expect(
      appendDegradedToolAudit(record({ toolCallId: 'call-2', kind: 'failed', ok: false, toolName: 'bash' }), deps)
    ).toBe(true)

    const lines = mods.fs
      .readFileSync(file, 'utf8')
      .split('\n')
      .filter((line) => line.trim().length > 0)
    expect(lines).toHaveLength(2)

    const first = JSON.parse(lines[0])
    expect(first).toMatchObject({
      sessionId: 'session-1',
      kernelSessionId: 'kernel-1',
      toolCallId: 'call-1',
      toolName: 'read',
      kind: 'called',
      ok: true,
      degraded: true
    })
    expect(typeof first.ts).toBe('string')

    const second = JSON.parse(lines[1])
    expect(second).toMatchObject({ toolCallId: 'call-2', toolName: 'bash', kind: 'failed', ok: false, degraded: true })
  })

  it('写盘失败 → 不 throw，返回 false，warn（不阻断工具）', () => {
    const warn = vi.fn()
    const boom = (): never => {
      throw new Error('EACCES: simulated unwritable path')
    }
    const deps = {
      env: () => ({ EUREKA_DEGRADED_TOOL_AUDIT_PATH: '/definitely/unwritable/x.jsonl' }),
      appendFileSync: boom,
      mkdirSync: () => {},
      dirname: () => '/definitely/unwritable',
      logger: { warn }
    }

    expect(() => appendDegradedToolAudit(record(), deps)).not.toThrow()
    expect(
      appendDegradedToolAudit(record(), {
        ...deps,
        // 让 mkdir 也失败，覆盖更早的失败点
        mkdirSync: boom
      })
    ).toBe(false)
    expect(warn).toHaveBeenCalled()
  })
})

describe('resolveDegradedToolAuditPath', () => {
  it('env 覆盖优先', () => {
    const resolved = resolveDegradedToolAuditPath({ env: () => ({ EUREKA_DEGRADED_TOOL_AUDIT_PATH: 'X:/custom/a.jsonl' }) })
    expect(resolved).toBe('X:/custom/a.jsonl')
  })

  it('无 env → cwd 可推导根 + join（不硬编码盘符）', () => {
    const resolved = resolveDegradedToolAuditPath({
      env: () => ({}),
      cwd: () => 'D:/repo-root',
      join: (...parts: string[]) => parts.join('/')
    })
    expect(resolved).toBe('D:/repo-root/runtime/f44/a/audit/degraded_tools.jsonl')
  })
})
