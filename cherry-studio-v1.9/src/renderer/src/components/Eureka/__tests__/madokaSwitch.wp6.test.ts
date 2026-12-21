/**
 * f26 WP6 · 启闭拨动可测性 + 断言（通道 A）。
 *
 * 覆盖：
 * - T1 buildEnterPlan 最低呼吸节拍纯函数（起点 / 衰减 / 不为负）
 * - T2 resolveSwitchTitleKey 标题文案 key 选择
 * - T3 MadokaSwitch 机判锚与 EurekaToggle 装配未破坏（静态）
 * - T4 useMadokaMode 上下文保持（leave 不停核、不删会话；落位 /）
 * - T5 单一状态源：madokaEnabled 写入者收敛（静态文本扫描）
 * - T0 红先证：判据非恒真（WP6_RED_FIRST=1 → 反事实失败）
 *
 * 纯逻辑/静态断言，走 renderer（jsdom）project；不渲染组件、不起 dev、不碰网络。
 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it, vi } from 'vitest'

// 切断重链（只测纯逻辑/源码文本；不加载核/桥/model 依赖）
vi.mock('../../../hooks/useEurekaEngage', () => ({
  useEurekaEngage: () => ({ engage: async () => undefined })
}))
vi.mock('../../../hooks/useBlackboxBringupWatch', () => ({
  watchBringupDone: async () => 'fallback'
}))
// W6-C：切断新接线（useEurekaProjectInit → useActiveSession → store/SWR 重链）；
// 本文件只测纯函数/源码文本，不渲染 MadokaSwitch。
vi.mock('../../../hooks/agents/useEurekaProjectInit', () => ({
  useEurekaProjectInit: () => ({
    state: 'idle',
    performance: 'idle',
    root: null,
    probeResult: null,
    initResult: null,
    decision: null,
    open: false,
    error: null,
    forceInit: async () => undefined,
    approveInit: async () => undefined,
    declineInit: async () => undefined,
    close: () => undefined
  })
}))
vi.mock('@renderer/store', () => ({
  useAppDispatch: () => vi.fn(),
  useAppSelector: (selector: (s: unknown) => unknown) =>
    selector({ settings: { madokaEnabled: false }, runtime: { madoka: { phase: 'idle' } } })
}))
vi.mock('@renderer/store/settings', () => ({
  setMadokaEnabled: (payload: boolean) => ({ type: 'settings/setMadokaEnabled', payload })
}))
vi.mock('@renderer/store/runtime', () => ({
  setMadokaPhase: (payload: string) => ({ type: 'runtime/setMadokaPhase', payload })
}))

import { buildEnterPlan, MADOKA_TIMINGS } from '../../../hooks/useMadokaMode'
import { resolveSwitchTitleKey } from '../MadokaSwitch'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')
const RED_FIRST = process.env.WP6_RED_FIRST === '1'

const SWITCH_SRC = 'src/renderer/src/components/Eureka/MadokaSwitch.tsx'
const MODE_SRC = 'src/renderer/src/hooks/useMadokaMode.ts'

describe('T1 · buildEnterPlan（最低呼吸节拍）', () => {
  it('时序常量汇总完整且与基线一致', () => {
    expect(MADOKA_TIMINGS).toEqual({
      ARCS_ENTERED_MS: 900,
      ARRIVE_SETTLE_MS: 1050,
      LEAVE_MS: 520,
      SEARCH_MS: 2540,
      TO_CHATBOX_MS: 700,
      ERROR_SETTLE_MS: 1300,
      MADOKA_MIN_BREATH_MS: 1200
    })
  })

  it('now = startedAt → 弧入完成 + 最低呼吸节拍', () => {
    expect(buildEnterPlan(1000, 1000).minRemainMs).toBe(
      MADOKA_TIMINGS.ARCS_ENTERED_MS + MADOKA_TIMINGS.MADOKA_MIN_BREATH_MS
    )
  })

  it('已耗时 1000ms → 递减；超大耗时 → 0（不为负）', () => {
    expect(buildEnterPlan(0, 1000).minRemainMs).toBe(2100 - 1000)
    expect(buildEnterPlan(0, 5000).minRemainMs).toBe(0)
    expect(buildEnterPlan(0, 10_000_000).minRemainMs).toBe(0)
  })
})

describe('T2 · resolveSwitchTitleKey（文案 key 选择）', () => {
  it('engaging / arriving → 启动中文案', () => {
    expect(resolveSwitchTitleKey('engaging', false)).toBe('eureka.madoka.tooltip.engaging')
    expect(resolveSwitchTitleKey('arriving', true)).toBe('eureka.madoka.tooltip.engaging')
  })

  it('其余相位按启闭态：enabled → eureka，否则 chatbox', () => {
    expect(resolveSwitchTitleKey('idle', true)).toBe('eureka.madoka.tooltip.eureka')
    expect(resolveSwitchTitleKey('idle', false)).toBe('eureka.madoka.tooltip.chatbox')
    expect(resolveSwitchTitleKey('searching', true)).toBe('eureka.madoka.tooltip.eureka')
    expect(resolveSwitchTitleKey('error', false)).toBe('eureka.madoka.tooltip.chatbox')
  })
})

describe('T3 · MadokaSwitch 机判锚 + 装配（静态）', () => {
  const src = read(SWITCH_SRC)

  it('机判锚 data-madoka-switch / -state / -phase 未破坏', () => {
    expect(src).toContain('data-madoka-switch')
    expect(src).toContain('data-madoka-state')
    expect(src).toContain('data-madoka-phase')
  })

  it('仍使用 EurekaToggle（单一拨动组件，不新建第二套）', () => {
    expect(src).toContain('EurekaToggle')
    expect(src).toContain('<EurekaToggle')
  })

  it('标题选择已抽成导出纯函数并复用', () => {
    expect(src).toContain('export function resolveSwitchTitleKey')
    expect(src).toContain('resolveSwitchTitleKey(phase, enabled)')
  })
})

describe('T4 · useMadokaMode 上下文保持（静态）', () => {
  const src = read(MODE_SRC)

  it('leave 不停核 / 不删会话 / 不清消息', () => {
    expect(src).not.toMatch(/deleteSession|removeSession|destroySession|clearMessages/)
  })

  it('leave 保留落位 / 且写回单一状态源', () => {
    expect(src).toContain('setMadokaEnabled(false)')
    expect(src).toContain("navigate('/')")
  })
})

// ---------------------------------------------------------------- T5 单一状态源

const SKIP_DIRS = new Set(['node_modules', 'dist', 'out', 'build', 'coverage', '.git'])

function walk(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    if (SKIP_DIRS.has(name)) continue
    const abs = join(dir, name)
    const st = statSync(abs)
    if (st.isDirectory()) walk(abs, out)
    else if (/\.(ts|tsx)$/.test(name) && !/\.(test|spec)\.(ts|tsx)$/.test(name) && !name.endsWith('.d.ts')) {
      out.push(abs)
    }
  }
  return out
}

describe('T5 · 单一状态源（madokaEnabled 写入者收敛）', () => {
  const rendererSrc = join(root, 'src/renderer/src')
  const files = walk(rendererSrc).filter((abs) => !abs.includes('__tests__'))
  const rel = (abs: string): string => abs.slice(rendererSrc.length + 1).replace(/\\/g, '/')

  const propertyWriters = files.filter((abs) =>
    /\.madokaEnabled\s*=(?!=)/.test(readFileSync(abs, 'utf-8'))
  ).map(rel)
  const setterCallers = files.filter((abs) =>
    /setMadokaEnabled\b\s*[(:,]/.test(readFileSync(abs, 'utf-8'))
  ).map(rel)

  it('属性写入仅限 store/settings.ts（定义/唯一 reducer）与 store/migrate.ts（一次性 backfill）', () => {
    expect(new Set(propertyWriters)).toEqual(new Set(['store/settings.ts', 'store/migrate.ts']))
  })

  it('setMadokaEnabled 仅 store/settings.ts（定义）与 useMadokaMode.ts（运行时唯一写者）引用', () => {
    expect(new Set(setterCallers)).toEqual(new Set(['store/settings.ts', 'hooks/useMadokaMode.ts']))
  })

  it('运行期写者唯一：除 store 定义/迁移外只有 useMadokaMode.ts（无第二布尔源）', () => {
    const runtimeWriters = setterCallers.filter((p) => !p.startsWith('store/'))
    expect(runtimeWriters).toEqual(['hooks/useMadokaMode.ts'])
  })
})

describe('T0 · 红先证（判据非恒真）', () => {
  it('RED=反事实失败；GREEN=正向通过', () => {
    const plan = buildEnterPlan(0, 0).minRemainMs
    expect(plan).toBe(RED_FIRST ? -1 : MADOKA_TIMINGS.ARCS_ENTERED_MS + MADOKA_TIMINGS.MADOKA_MIN_BREATH_MS)
  })
})
