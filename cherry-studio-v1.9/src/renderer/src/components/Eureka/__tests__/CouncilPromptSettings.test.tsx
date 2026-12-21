/**
 * CouncilPromptSettings —— 议会提示词编辑面板纯逻辑 + 静态锚单测（2026-12-08 模块7）。
 *
 * 说明：渲染组件挂载测试归 renderer-browser（§4.8）；本文件只测**纯逻辑**（IPC wiring 折叠）
 * 与**静态机判锚/边界**，在 jsdom project 运行，不渲染 React 树。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import {
  resolveCouncilPromptEditableText,
  runCouncilPromptLoad,
  runCouncilPromptReset,
  runCouncilPromptSave,
  type CouncilPromptIpc,
  type EurekaCouncilPromptSnapshot
} from '@renderer/components/Eureka/CouncilPromptSettings'
import { describe, expect, it, vi } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const SNAPSHOT: EurekaCouncilPromptSnapshot = {
  effective: 'EFF',
  default: 'DEF',
  override: '',
  is_default: true
}

function makeIpc(overrides: Partial<CouncilPromptIpc> = {}): CouncilPromptIpc {
  return {
    get: vi.fn(async () => SNAPSHOT),
    put: vi.fn(async () => ({ ...SNAPSHOT, override: 'NEW', effective: 'NEW', is_default: false })),
    reset: vi.fn(async () => ({ ...SNAPSHOT, override: '', is_default: true })),
    ...overrides
  }
}

describe('2026-12-08 · resolveCouncilPromptEditableText（覆盖优先）', () => {
  it('null → 空串', () => {
    expect(resolveCouncilPromptEditableText(null)).toBe('')
  })

  it('覆盖非空 → 覆盖文本', () => {
    expect(
      resolveCouncilPromptEditableText({ ...SNAPSHOT, override: 'OVR', effective: 'EFF' })
    ).toBe('OVR')
  })

  it('覆盖为空/空白 → effective', () => {
    expect(
      resolveCouncilPromptEditableText({ ...SNAPSHOT, override: '   ', effective: 'EFF' })
    ).toBe('EFF')
  })
})

describe('2026-12-08 · runCouncilPrompt*（IPC 折叠，错误态不假绿）', () => {
  it('load 成功 → ok(snapshot)，调用 get 一次', async () => {
    const ipc = makeIpc()
    const outcome = await runCouncilPromptLoad(ipc)
    expect(outcome.status).toBe('ok')
    if (outcome.status === 'ok') expect(outcome.snapshot).toEqual(SNAPSHOT)
    expect(ipc.get).toHaveBeenCalledTimes(1)
  })

  it('load 失败 → error（不抛、不假绿）', async () => {
    const ipc = makeIpc({
      get: vi.fn(async () => {
        throw new Error('bridge down')
      })
    })
    const outcome = await runCouncilPromptLoad(ipc)
    expect(outcome.status).toBe('error')
    if (outcome.status === 'error') expect(outcome.error).toBe('bridge down')
  })

  it('save → 调 put(text)，成功返回新快照', async () => {
    const ipc = makeIpc()
    const outcome = await runCouncilPromptSave(ipc, 'hello')
    expect(ipc.put).toHaveBeenCalledWith('hello')
    expect(outcome.status).toBe('ok')
    if (outcome.status === 'ok') expect(outcome.snapshot.override).toBe('NEW')
  })

  it('save 失败 → error', async () => {
    const ipc = makeIpc({
      put: vi.fn(async () => {
        throw new Error('HTTP 403')
      })
    })
    const outcome = await runCouncilPromptSave(ipc, 'x')
    expect(outcome.status).toBe('error')
    if (outcome.status === 'error') expect(outcome.error).toBe('HTTP 403')
  })

  it('reset → 调 reset()，成功回退 is_default', async () => {
    const ipc = makeIpc()
    const outcome = await runCouncilPromptReset(ipc)
    expect(ipc.reset).toHaveBeenCalledTimes(1)
    expect(outcome.status).toBe('ok')
    if (outcome.status === 'ok') expect(outcome.snapshot.is_default).toBe(true)
  })

  it('reset 失败 → error', async () => {
    const ipc = makeIpc({
      reset: vi.fn(async () => {
        throw new Error('HTTP 500')
      })
    })
    const outcome = await runCouncilPromptReset(ipc)
    expect(outcome.status).toBe('error')
  })
})

describe('2026-12-08 · CouncilPromptSettings 静态机判锚与边界', () => {
  const src = read('src/renderer/src/components/Eureka/CouncilPromptSettings.tsx')

  it('含全部机判锚', () => {
    for (const anchor of [
      'data-eureka-council-prompt-root',
      'data-eureka-council-prompt-textarea',
      'data-eureka-council-prompt-save',
      'data-eureka-council-prompt-reset',
      'data-eureka-council-prompt-status',
      'data-eureka-council-prompt-is-default'
    ]) {
      expect(src).toContain(anchor)
    }
  })

  it('只经 IPC 读写（不直接 fetch / 不持令牌）', () => {
    expect(src).not.toContain('X-Eureka-Mode-Token')
    expect(src).not.toMatch(/\bfetch\s*\(/)
    expect(src).toContain('window')
    expect(src).toContain('eurekaCouncilPrompt')
  })

  it('EurekaConfigSettings 已挂载 CouncilPromptSettings', () => {
    const host = read('src/renderer/src/pages/settings/EurekaConfigSettings.tsx')
    expect(host).toContain("from '@renderer/components/Eureka/CouncilPromptSettings'")
    expect(host).toContain('<CouncilPromptSettings />')
  })
})
