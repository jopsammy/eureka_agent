/**
 * CP-V ③-01 / SUP-R9-01 r4b（2026-11-03 GN-004 r4 复审 P1-1/P1-2 修正）· 红先证 + 回归。
 *
 * 裁定：③-01 原义 = **根立方体 preparing 呼吸**（不是入口 chip）。
 * 口径（设计正本 `CP_V_ERRATA.md:102`「只复用既有 running 呼吸参数」）：
 * - 既有 running 呼吸 = `g4BreatheRight`：`fill-opacity .92 → 1`（振幅 0.08，3.2s ease-in-out infinite）；
 * - preparing = 同一通道、同一周期，**只把振幅 ×1.30** ⇒ 0.08 × 1.30 = 0.104
 *   ⇒ keyframes `0%,100% { fill-opacity: 0.896 }`（= 1 − 0.104）`50% { fill-opacity: 1 }`；
 * - 不得新增 `transform` / `scale` 通道（`g4SettleIn` 的 `scale(1.02)` 是**一次性**沉降，不是呼吸）。
 * - 入口 chip：呼吸仍唯一由 `clusterActivity`（`active`）决定；preparing 不呼吸。
 *
 * 纪律：本文件为 RED→GREEN 判据；RED 侧先于实现运行并留存异常原文。
 * 器械自检：每案报结论前先记录 DOM 锚点命中数 / CSSOM 命中 / animation 字符串原文 / 源码命中。
 */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { act, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree, layoutClusterTree } from '../domain/clusterTree'
import { layoutClusterIso, type ClusterIsoPoint } from '../domain/clusterIso'
import type { RootPhase } from '../view/rootPhase'
import { ClusterTreeCanvas } from '../view/ClusterTreeCanvas'

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'session_child_1', parentId: 'root', displayName: '子会话一' }
]

const buildScene = (): {
  vm: ReturnType<typeof buildClusterTree>
  layout: ReturnType<typeof layoutClusterTree>
  iso: ReturnType<typeof layoutClusterIso>
  points: Map<string, ClusterIsoPoint>
} => {
  const vm = buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => 'running' })
  const iso = layoutClusterIso(vm, { baseL: 26 })
  const layout = layoutClusterTree(vm)
  return { vm, layout, iso, points: new Map(iso.nodes.map((point) => [point.id, point])) }
}

const mustThrowAssertion = (fn: () => void): void => {
  let thrown: unknown = null
  try {
    fn()
  } catch (error) {
    thrown = error
  }
  expect(thrown).not.toBeNull()
  expect((thrown as Error).name).toBe('AssertionError')
}

/** 汇总所有可读 styleSheet 的规则文本（styled-components 注入 <style>）。 */
const allRuleTexts = (): string[] => {
  const texts: string[] = []
  for (const sheet of Array.from(document.styleSheets)) {
    try {
      for (const rule of Array.from(sheet.cssRules)) texts.push(rule.cssText)
    } catch {
      // 跨源/不可读表跳过（jsdom 下不会出现）。
    }
  }
  return texts
}

const keyframesOf = (element: Element): { animation: string; name: string; keyframes: string | null } => {
  const animation = window.getComputedStyle(element).animation
  const name = animation.trim().split(/\s+/)[0] ?? ''
  const keyframes = allRuleTexts().find((text) => text.startsWith(`@keyframes ${name}`)) ?? null
  return { animation, name, keyframes }
}

// ---------------------------------------------------------------------------
// 源码事实绑定（oracle 不硬编码基准，直接从 `g4BreatheRight` 解析）
// ---------------------------------------------------------------------------

const CUBE_NODE_PATH = resolve(process.cwd(), 'src', 'view', 'CubeNode.tsx')

const readCubeSource = (): string => readFileSync(CUBE_NODE_PATH, 'utf8')

const keyframesBody = (source: string, name: string): string | null => {
  const match = new RegExp(`const ${name} = keyframes\`([\\s\\S]*?)\``).exec(source)
  return match ? match[1] : null
}

const fillOpacityValues = (body: string): number[] =>
  Array.from(body.matchAll(/fill-opacity:\s*([0-9.]+)/g)).map((m) => Number(m[1]))

/** running 呼吸基准振幅（源码事实：`g4BreatheRight` 的 1 − 低位值）。 */
const runningBreathAmplitude = (source: string): number => {
  const body = keyframesBody(source, 'g4BreatheRight')
  expect(body, 'g4BreatheRight keyframes 缺失').toBeTruthy()
  const values = fillOpacityValues(body as string)
  expect(values.length, 'g4BreatheRight 未解析出 fill-opacity').toBeGreaterThanOrEqual(2)
  return 1 - Math.min(...values)
}

/** preparing 根呼吸是否「同一 fill-opacity 通道 + 振幅 ×1.30」。 */
const rootBreathIsAmplifiedFillOpacity = (source: string): boolean => {
  const body = keyframesBody(source, 'g4RootBreathe')
  if (!body) return false
  const values = fillOpacityValues(body)
  if (values.length < 2) return false
  if (/transform|scale\(/.test(body)) return false
  const amplitude = 1 - Math.min(...values)
  const expected = runningBreathAmplitude(source) * 1.3
  return Math.abs(amplitude - expected) < 1e-9
}

/** preparing 规则块是否存在，且不含 transform-box / transform-origin / scale。 */
const preparingRule = (source: string): string | null => {
  // 块体不可用 `[^{}]*`：styled-components 模板里 `animation: ${g4RootBreathe} …` 自身含 `{`。
  const match = /&\[data-r9-root-breathing='1'\][\s\S]*?\{\n([\s\S]*?)\n  \}/.exec(source)
  return match ? match[1] : null
}

const preparingRuleIsAnimationOnly = (source: string): boolean => {
  const body = preparingRule(source)
  if (!body) return false
  if (/transform-box|transform-origin|scale\(/.test(body)) return false
  return body.includes('g4RootBreathe') && body.includes('3.2s ease-in-out infinite')
}

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const sceneElement = (rootPhase?: RootPhase): ReactElement => {
  const { vm, layout, iso, points } = buildScene()
  return (
    <ClusterTreeCanvas
      vm={vm}
      layout={layout}
      iso={iso}
      points={points}
      onActivate={() => undefined}
      confirmId={null}
      onRequestConfirm={() => undefined}
      onCloseConfirm={() => undefined}
      rootPhase={rootPhase}
    />
  )
}

const ROOT_BREATHING_SELECTOR = '[data-cluster-node="root"] [data-r9-root-breathing="1"]'

describe('CP-V ③-01 r4b 根立方体 preparing 呼吸（fill-opacity ×1.30）', () => {
  it('RED-1：根 preparing ⇒ 根立方体出现 data-r9-root-breathing="1"；非根 / 非 preparing 不出现', () => {
    render(sceneElement('preparing'))

    // 器械自检：观测动作确实发生（节点锚与根锚命中）。
    const nodeAnchors = container.querySelectorAll('[data-cluster-node]').length
    const rootAnchors = container.querySelectorAll(ROOT_BREATHING_SELECTOR).length
    console.log('[R4B-SELFCHECK-RED1]', JSON.stringify({ nodeAnchors, rootAnchors }))
    expect(nodeAnchors).toBe(2)
    expect(rootAnchors).toBe(1)

    // 非根节点不得出现根呼吸锚。
    expect(
      container.querySelector('[data-cluster-node="session_child_1"] [data-r9-root-breathing]')
    ).toBeNull()

    // 反事实（红先证）：working / idle 不得出现根呼吸锚。
    render(sceneElement('working'))
    expect(container.querySelector(ROOT_BREATHING_SELECTOR)).toBeNull()
    mustThrowAssertion(() =>
      expect(container.querySelector(ROOT_BREATHING_SELECTOR)).not.toBeNull()
    )

    render(sceneElement('idle'))
    expect(container.querySelector(ROOT_BREATHING_SELECTOR)).toBeNull()
    mustThrowAssertion(() =>
      expect(container.querySelector(ROOT_BREATHING_SELECTOR)).not.toBeNull()
    )
  })

  it('RED-2：根 preparing 的 .iso-right 走 fill-opacity 通道（0.896），周期 3.2s，无 transform/scale', () => {
    render(sceneElement('preparing'))

    const rootNode = container.querySelector('[data-cluster-node="root"]')
    const face = rootNode?.querySelector('.iso-right') ?? null
    expect(face).not.toBeNull()

    const { animation, name, keyframes } = keyframesOf(face as Element)
    // 器械自检：CSSOM 解析到的 animation 字符串原文 + keyframes 命中。
    console.log(
      '[R4B-SELFCHECK-RED2]',
      JSON.stringify({
        faceHits: container.querySelectorAll('[data-cluster-node="root"] .iso-right').length,
        styleSheetRuleCount: allRuleTexts().length,
        animation,
        keyframeName: name,
        keyframesHit: keyframes ? 1 : 0,
        keyframes
      })
    )

    expect(faceHitsOk(container.querySelectorAll('[data-cluster-node="root"] .iso-right').length)).toBe(true)
    expect(animation).toContain('3.2s')
    expect(keyframes).toBeTruthy()
    // 通道判定：必须是 fill-opacity，且振幅低位 = 0.896（1 − 0.104）。
    expect(keyframes).toContain('fill-opacity')
    expect(keyframes).toContain('0.896')
    expect(keyframes).not.toMatch(/transform|scale\(/)

    // 反事实：振幅低位写成 0.92（= 未放大）必须判红（判据非恒真）。
    mustThrowAssertion(() => expect(keyframes).toContain('fill-opacity: 0.92'))
  })

  it('RED-3：振幅算式 = running 0.08 × 1.30 = 0.104（1 − 0.104 = 0.896），绑定源码事实', () => {
    const source = readCubeSource()

    // 器械自检：源码命中（读取到真实文件 + 两段 keyframes 均可解析）。
    const runningBody = keyframesBody(source, 'g4BreatheRight')
    const rootBody = keyframesBody(source, 'g4RootBreathe')
    console.log(
      '[R4B-SELFCHECK-RED3]',
      JSON.stringify({
        sourceLength: source.length,
        runningKeyframesHit: runningBody ? 1 : 0,
        rootKeyframesHit: rootBody ? 1 : 0,
        preparingRuleHit: preparingRule(source) ? 1 : 0,
        runningBody,
        rootBody
      })
    )
    expect(source.length).toBeGreaterThan(10000)

    // 基准由源码事实解析（不硬编码 0.08）。
    const base = runningBreathAmplitude(source)
    expect(base).toBeCloseTo(0.08, 6)

    // 算式：0.08 × 1.30 = 0.104；低位 1 − 0.104 = 0.896。
    expect(1 - 0.92).toBeCloseTo(0.08, 6)
    expect((1 - 0.92) * 1.3).toBeCloseTo(0.104, 6)
    expect(1 - (1 - 0.92) * 1.3).toBeCloseTo(0.896, 6)

    // preparing keyframes：同通道 / 无 transform / 振幅 = base × 1.30。
    expect(rootBreathIsAmplifiedFillOpacity(source)).toBe(true)
    // preparing 规则：只挂 animation，无 transform-box / transform-origin / scale。
    expect(preparingRuleIsAnimationOnly(source)).toBe(true)

    // 反事实 A：把 preparing 低位改回 0.92（未放大）⇒ 必须 false。
    // 全量替换：源码内 0.896 在「注释 + keyframes」两处出现，只替首个会漏改关键帧。
    const unamplified = source.split('fill-opacity: 0.896').join('fill-opacity: 0.92')
    expect(unamplified, '变异未命中（未找到 0.896）').not.toBe(source)
    expect(rootBreathIsAmplifiedFillOpacity(unamplified)).toBe(false)
    mustThrowAssertion(() => expect(rootBreathIsAmplifiedFillOpacity(unamplified)).toBe(true))

    // 反事实 B：删掉 preparing 规则 ⇒ 必须 false。
    const withoutRule = source.replace(
      /\/\* R9 r4b[\s\S]*?animation: \$\{g4RootBreathe\}[^}]*\}/,
      ''
    )
    expect(withoutRule, '变异未命中（未找到 preparing 规则块）').not.toBe(source)
    expect(preparingRuleIsAnimationOnly(withoutRule)).toBe(false)
    mustThrowAssertion(() => expect(preparingRuleIsAnimationOnly(withoutRule)).toBe(true))
  })

  it('RED-4：chip 回滚——preparing 不再有入口呼吸锚，呼吸唯一由 active 驱动', () => {
    // vitest root = 模块12 目录；向上两级 = 工程根 D:\eureka_agent。
    const triggerPath = resolve(
      process.cwd(),
      '..',
      '..',
      'cherry-studio-v1.9',
      'src',
      'renderer',
      'src',
      'pages',
      'agents',
      'components',
      'ClusterTreeTrigger.tsx'
    )
    const source = readFileSync(triggerPath, 'utf8')

    // 器械自检：读取到真实文件（非空且含既有锚点）。
    expect(source.length).toBeGreaterThan(1000)
    expect(source).toContain('data-cluster-tree-breathing')

    const chipBreathingOnlyByActive = (text: string): boolean =>
      text.includes("data-cluster-tree-breathing={active ? 'true' : 'false'}") &&
      !text.includes('data-r9-entry-breathing') &&
      !text.includes('deriveEntryBreathing(active')

    expect(chipBreathingOnlyByActive(source)).toBe(true)
    expect(source).toContain('data-r9-entry-chip="1"')
    expect(source).toContain('data-r9-entry-phase={phase ?? \'idle\'}')

    // 反事实：把 r3 的接线 token 注入副本 ⇒ 同一判据必须判红。
    const regressed = source.replace(
      "data-cluster-tree-breathing={active ? 'true' : 'false'}",
      "data-cluster-tree-breathing={active ? 'true' : 'false'} data-r9-entry-breathing={breathing ? 'true' : undefined}"
    )
    expect(regressed, '变异未命中').not.toBe(source)
    expect(chipBreathingOnlyByActive(regressed)).toBe(false)
    mustThrowAssertion(() => expect(chipBreathingOnlyByActive(regressed)).toBe(true))
  })
})

/** 器械自检辅助：根 `.iso-right` 面命中数 > 0（防「锚点 0 命中」被误报成渲染缺陷）。 */
function faceHitsOk(hits: number): boolean {
  return hits > 0
}
