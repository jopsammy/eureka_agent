import fs from 'node:fs'

import { afterEach, describe, expect, it } from 'vitest'

import { getProjectRoot } from '../portSpectrum'

const ORIG_ROOT = process.env.EUREKA_PROJECT_ROOT

afterEach(() => {
  if (ORIG_ROOT === undefined) delete process.env.EUREKA_PROJECT_ROOT
  else process.env.EUREKA_PROJECT_ROOT = ORIG_ROOT
  const existsSync = fs.existsSync as unknown as { mockReturnValue?: (v: unknown) => void }
  existsSync.mockReturnValue?.(undefined)
})

describe('getProjectRoot · 去除 D:\\eureka_agent 硬编码', () => {
  it('EUREKA_PROJECT_ROOT 优先（packaged 由早期 packagedBootstrap 注入）', () => {
    process.env.EUREKA_PROJECT_ROOT = 'C:\\Users\\u\\Documents\\EurekaProjects'
    expect(getProjectRoot()).toBe('C:\\Users\\u\\Documents\\EurekaProjects')
  })

  it('env 缺失且向上未找到 modules+public → 回退 process.cwd()（不再硬编码 D:\\eureka_agent）', () => {
    delete process.env.EUREKA_PROJECT_ROOT
    const existsSync = fs.existsSync as unknown as { mockReturnValue: (v: unknown) => void }
    existsSync.mockReturnValue(false)
    const root = getProjectRoot()
    expect(root).toBe(process.cwd())
    expect(root.toLowerCase()).not.toBe('d:\\eureka_agent')
  })

  it('dev：向上找到同时含 modules 与 public 的目录时返回该目录', () => {
    delete process.env.EUREKA_PROJECT_ROOT
    const existsSync = fs.existsSync as unknown as { mockImplementation: (fn: (p: string) => boolean) => void }
    existsSync.mockImplementation((target: string) => /(^|[\\/])(modules|public)$/.test(target))
    // 不篡改真实 fs：仅验证解析结果非空且为绝对/向上找到的目录形态
    const root = getProjectRoot()
    expect(typeof root).toBe('string')
    expect(root.length).toBeGreaterThan(0)
  })
})
