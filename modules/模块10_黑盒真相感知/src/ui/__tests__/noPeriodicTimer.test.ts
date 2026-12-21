/**
 * 链面零周期定时器 + 观测域视觉边界静态断言（f9 T5 判据⑤ + 第三域登记纪律）。
 *
 * 判据⑤口径（tasks.md）：无 setInterval / requestAnimationFrame 常驻调用。
 * 工程形态：一切刷新由帧到达/截止事件/visibilitychange 驱动；脉冲缺席检测用
 * 一次性 deadline（arm/disarm，触发即解除武装）——非周期、非常驻；模块10 ui/ 源码
 * 零 setTimeout 直调（真实定时器经 DeadlineScheduler 注入，绑定在 cherry 侧）。
 *
 * 观测域：ui/ 源文件不得出现 gov-block / data-gov-block / 治理琥珀金 #d4a017；
 * 组件根须携带合法 data-blackbox="chain|bringup" 标记（visualDomain.ts）。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

import { BLACKBOX_DOMAINS, GOV_AMBER, visualDomainViolation } from '../../shared/visualDomain'

const UI_ROOT = path.resolve(__dirname, '..')
const SRC_ROOT = path.resolve(__dirname, '..', '..')
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..', '..', '..')
const CHERRY_HOST = path.join(REPO_ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'blackboxHost.ts')

// O-G3-2 收紧（2026-09-19，T8 人类裁决）：口径由「调用形态」改为「标识符出现即违规」——
// 合法代码面（ui/ + blackboxHost.ts）永不需要这两个标识符（一次性 deadline 经 scheduler.arm
// 注入，名字不同），故出现即违规；别名间接调用（const f = setInterval; f(...)）同步被封。
// 已知残余面（登记不收窄）：字符串拼接 + 动态取值（'set'+'Interval'）属对抗形态，超出防误加定位。
const PERIODIC_RE = /\b(?:setInterval|requestAnimationFrame)\b/

/** 非注释行扫描（与 depDag.assert.test.ts 同口径：注释行放行） */
export function scanPeriodic(content: string): Array<{ line: number; text: string }> {
  const hits: Array<{ line: number; text: string }> = []
  content.split(/\r?\n/).forEach((text, i) => {
    const trimmed = text.trim()
    if (trimmed.startsWith('//') || trimmed.startsWith('*')) return
    if (PERIODIC_RE.test(text)) hits.push({ line: i + 1, text: trimmed })
  })
  return hits
}

function listUiSources(dir: string): string[] {
  const out: string[] = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name === '__tests__') continue
      out.push(...listUiSources(full))
    } else if (/\.tsx?$/.test(entry.name)) {
      out.push(full)
    }
  }
  return out
}

describe('判据⑤：链面零周期定时器（静态断言）', () => {
  it('模块10 全部 src 源文件（ui/collector/shared）零 setInterval / requestAnimationFrame（OBS-R19-1 扩面：扫描面由 ui/ 扩至全 src）', () => {
    const files = listUiSources(SRC_ROOT)
    expect(files.length).toBeGreaterThanOrEqual(12) // ui 组件×4+模型 + collector + shared 全量（断言非空转）
    const hits = files.flatMap((f) => scanPeriodic(fs.readFileSync(f, 'utf8')).map((h) => ({ file: f, ...h })))
    expect(hits).toEqual([])
  })

  it('cherry blackboxHost.ts 同口径零命中（渲染层挂点）', () => {
    expect(fs.existsSync(CHERRY_HOST)).toBe(true)
    expect(scanPeriodic(fs.readFileSync(CHERRY_HOST, 'utf8'))).toEqual([])
  })

  it('负 fixture 自证：含周期定时器调用的样例串必须命中（断言非虚设）', () => {
    const evil = ['const t = setInterval(() => tick(), 500)', 'requestAnimationFrame(loop)'].join('\n')
    expect(scanPeriodic(evil)).toHaveLength(2)
    // O-G3-2：别名间接调用同样必中（标识符出现即违规）
    const alias = ['const f = setInterval', 'f(() => tick(), 500)'].join('\n')
    expect(scanPeriodic(alias).length).toBeGreaterThanOrEqual(1)
    // 一次性 deadline 不在禁止面（判据⑤口径 = setInterval/rAF 常驻）
    const ok = ['const disarm = scheduler.arm(deadlineMs, onDeadline)'].join('\n')
    expect(scanPeriodic(ok)).toEqual([])
  })
})

describe('观测域视觉边界（第三域登记）', () => {
  it('ui/ 源文件零治理域标记与琥珀金；组件根携带合法 data-blackbox 标记', () => {
    const files = listUiSources(UI_ROOT).filter((f) => f.endsWith('.tsx'))
    expect(files.length).toBeGreaterThanOrEqual(2) // BlackboxChain.tsx / BlackboxBringup.tsx
    const seen = new Set<string>()
    for (const f of files) {
      const content = fs.readFileSync(f, 'utf8')
      const violations = visualDomainViolation({
        classes: content.includes('gov-block') ? ['gov-block'] : [],
        colors: content.toLowerCase().includes(GOV_AMBER) ? [GOV_AMBER] : []
      })
      expect(violations).toEqual([])
      for (const m of content.matchAll(/data-blackbox="(chain|bringup|panel)"/g)) seen.add(m[1])
    }
    // 本批落地两个观测域面：链 + 启动演出
    expect(seen.has('chain')).toBe(true)
    expect(seen.has('bringup')).toBe(true)
    for (const v of seen) expect(BLACKBOX_DOMAINS).toContain(v)
  })
})
