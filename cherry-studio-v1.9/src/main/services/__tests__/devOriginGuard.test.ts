/**
 * F21 R9-6 —— devOriginGuard 真值表（通道 A · main project）。
 *
 * 红先证（popper-sword-coding · 变因对照两跑）：
 *  - RED：对旧行为等价实现（includes 'localhost:517' / '127.0.0.1:517'）——实例口
 *    5273/5373/25173 失配 + includes 假阳性（51730 / localhost.evil.com 形态）；
 *  - GREEN：端口谱驱动实现（port_spectrum.json base + resolvePort env/offset + 族内
 *    runtime_ports*.json 枚举口）全绿。
 * 两跑输出：test_reports/f21/r9/console/red_r96.txt / green_r96.txt。
 *
 * 器械自检：用例先断言 collectSpectrumDevPorts 观测面（端口集合确实被采集），
 * 再断言判定——防"采集空集 → 全 external → 假绿"的恒真形态。
 */
import path from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { collectSpectrumDevPorts, decideWillNavigate } from '../devOriginGuard'

const ENV_KEYS = [
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_VITE_PORT',
  'EUREKA_INSTANCE_TAG',
  'EUREKA_PROJECT_ROOT'
] as const

/** 族内实例登记（拟真 test_reports/runtime_ports*.json 全族）。 */
const FAMILY: Record<string, number> = {
  'dev-default': 5173,
  'dev-100': 5273,
  'dev-200': 5373,
  'dev-400': 5573,
  'self-iteration-20000': 25173
}

function familyFs() {
  const names = Object.keys(FAMILY).map((t) =>
    t === 'dev-default' ? 'runtime_ports.json' : `runtime_ports_${t}.json`
  )
  return {
    readDir: (_dir: string) => names.slice(),
    readFile: (file: string): string | null => {
      const base = path.basename(file)
      const tag = base === 'runtime_ports.json' ? 'dev-default' : base.replace(/^runtime_ports_/, '').replace(/\.json$/, '')
      const vite = FAMILY[tag]
      return vite ? JSON.stringify({ instanceTag: tag, ports: { vite } }) : null
    }
  }
}

const EMPTY_FS = {
  readDir: (_dir: string) => [] as string[],
  readFile: (_f: string): string | null => null
}

let savedEnv: Record<string, string | undefined>

beforeEach(() => {
  savedEnv = {}
  for (const k of ENV_KEYS) {
    savedEnv[k] = process.env[k]
    delete process.env[k]
  }
})

afterEach(() => {
  for (const k of ENV_KEYS) {
    if (savedEnv[k] === undefined) delete process.env[k]
    else process.env[k] = savedEnv[k]
  }
})

describe('F21 R9-6 端口谱族守卫（devOriginGuard）', () => {
  it('族口真值表：5173/5273/5373/25173 全放行（谱 + 族登记文件驱动）', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    // 器械自检：观测面（采集确实发生，且覆盖整族）
    for (const port of [5173, 5273, 5373, 5573, 25173]) {
      expect(ports).toContain(port)
    }
    for (const host of ['127.0.0.1', 'localhost']) {
      for (const port of [5173, 5273, 5373, 25173]) {
        expect(decideWillNavigate(`http://${host}:${port}/#/agents`, ports)).toBe('allow')
      }
    }
  })

  it('env 驱动：EUREKA_VITE_PORT=5273（无族文件）亦放行', () => {
    process.env.EUREKA_VITE_PORT = '5273'
    const ports = collectSpectrumDevPorts(EMPTY_FS)
    expect(ports).toContain(5273)
    expect(decideWillNavigate('http://127.0.0.1:5273/#/agents', ports)).toBe('allow')
  })

  it('offset 驱动：EUREKA_SPECTRUM_OFFSET=100 → 5273；=200 → 5373', () => {
    process.env.EUREKA_SPECTRUM_OFFSET = '100'
    const p100 = collectSpectrumDevPorts(EMPTY_FS)
    expect(p100).toContain(5273)
    expect(decideWillNavigate('http://127.0.0.1:5273/x', p100)).toBe('allow')
    process.env.EUREKA_SPECTRUM_OFFSET = '200'
    const p200 = collectSpectrumDevPorts(EMPTY_FS)
    expect(p200).toContain(5373)
    expect(decideWillNavigate('http://127.0.0.1:5373/x', p200)).toBe('allow')
  })

  it('自迭代驱动：EUREKA_SELF_ITERATION=1 → 25173', () => {
    process.env.EUREKA_SELF_ITERATION = '1'
    const ports = collectSpectrumDevPorts(EMPTY_FS)
    expect(ports).toContain(25173)
    expect(decideWillNavigate('http://127.0.0.1:25173/x', ports)).toBe('allow')
  })

  it('外部 https → external（交 WindowService 原外部逻辑 openExternal）', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    expect(decideWillNavigate('https://example.com/docs', ports)).toBe('external')
  })

  it('非族本地口 → external', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    expect(decideWillNavigate('http://127.0.0.1:9999/x', ports)).toBe('external')
  })

  it('前缀假阳性防回坠（旧 includes 形态一律 external）', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    for (const bad of [
      'http://127.0.0.1:51730/',
      'http://localhost:5174/',
      'http://localhost.evil.com:5273/',
      'http://evil.com/?next=http://127.0.0.1:5173',
      'https://evil.example/#http://127.0.0.1:5273'
    ]) {
      expect(decideWillNavigate(bad, ports)).toBe('external')
    }
  })

  it('非 http / 畸形串不放行', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    expect(decideWillNavigate('file:///D:/eureka_agent/README.md', ports)).toBe('external')
    expect(decideWillNavigate('not a url', ports)).toBe('external')
    expect(decideWillNavigate('', ports)).toBe('external')
  })

  it('IPv6 回环同族口放行', () => {
    const ports = collectSpectrumDevPorts(familyFs())
    expect(decideWillNavigate('http://[::1]:5273/#/agents', ports)).toBe('allow')
  })
})
