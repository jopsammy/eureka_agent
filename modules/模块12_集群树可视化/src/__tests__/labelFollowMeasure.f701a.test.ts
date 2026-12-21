/**
 * F701-a · P5 B_render 收口叶 B：标签跟手度量（label_layout）批量化 · 红先证 + 回归。
 *
 * 背景：child-stop live 分解（test_reports/f701a/p5_b_render/diag6-20261121T224910）显示
 * `label_layout` 单次 layout effect ≈115~125ms，是 `evt`（事实事件）与 facts commit 之前的主耗时。
 * 旧实现对每个 `[data-label]` 逐个 `getBoundingClientRect()` 后**立即**写
 * `element.dataset.followError`（读→写→读→写交错），在复杂 SVG 面板上形成 N 次强制回流。
 *
 * 本文件钉住三件事（可判定部分）：
 * 1. 数值口径不变：`followErrorOf` = `max(|Δx|,|Δy|)`，`Math.round(error*100)/100` 的字符串；
 * 2. 批量契约：`measureLabelFollowError` 的全部布局读发生在任何写之前，且值未变化时不写；
 * 3. 时序契约：度量从 commit 内 `useLayoutEffect` 改为 `useEffect` + **双 rAF**（post-paint）——
 *    同步（帧前）读仍是初始值 `"0"`，两帧后写入（证明不是恒真，也证明不是单帧）。
 *
 * 红先证（两跑制）：
 * - RED 臂（`naiveMeasure` = 旧「逐元素读后写」逐字复刻）：判据必须为假 + 读-写交错计数非 0；
 * - GREEN 臂（`measureLabelFollowError`）：同一判据为真 + 交错计数 0。
 * 计数口径见各 case 注释（读次数 = 1 + N，N = `[data-label]` 个数）。
 *
 * 纪律：jsdom 无真实布局 ⇒ 本文件只钉「度量管线行为」（读/写次序、写-跳过、数值口径），
 * 不宣称任何真实帧耗时结论；真实耗时由 lead 以 MDLT live 复核。
 */
import { act, createElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { layoutClusterIso } from '../domain/clusterIso'
import { buildClusterTree } from '../domain/clusterTree'
import { ClusterLabelLayer, followErrorOf, measureLabelFollowError } from '../view/LabelLayer'

type Rect = {
  left: number
  top: number
  width: number
  height: number
}

const rectOf = (left: number, top: number, width = 24, height = 14): DOMRect =>
  ({
    left,
    top,
    width,
    height,
    right: left + width,
    bottom: top + height,
    x: left,
    y: top,
    toJSON: () => ({})
  }) as DOMRect

const kebab = (prop: string): string => prop.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)
const camel = (attr: string): string => attr.replace(/-([a-z])/g, (_, c: string) => c.toUpperCase())

type Event = { kind: 'read' | 'write'; target: string }

/**
 * 探测器：① `getBoundingClientRect` 计数/排序；② `dataset` 写入拦截（同时反射为真实 data-* 属性）。
 * 读-写交错以「一次读发生时，此前是否已有写」判定（= 强制回流代理口径）。
 */
const probeDataset = (element: HTMLElement, target: string, events: Event[]): void => {
  const store: Record<string, string> = {}
  for (const attr of Array.from(element.attributes)) {
    if (attr.name.startsWith('data-')) store[camel(attr.name.slice('data-'.length))] = attr.value
  }
  const proxy = new Proxy(store, {
    get: (t, prop) => (typeof prop === 'string' ? t[prop] : undefined),
    set: (t, prop, value) => {
      if (typeof prop !== 'string') return true
      events.push({ kind: 'write', target })
      t[prop] = String(value)
      element.setAttribute(`data-${kebab(prop)}`, String(value))
      return true
    }
  })
  Object.defineProperty(element, 'dataset', { configurable: true, get: () => proxy })
}

const probeRect = (element: HTMLElement, target: string, events: Event[]): void => {
  // 分配自有属性以遮蔽原型方法（仅本测试元素生效）。
  ;(element as unknown as { getBoundingClientRect: () => DOMRect }).getBoundingClientRect = () => {
    events.push({ kind: 'read', target })
    return rects.get(`rect:${target}`) ?? rectOf(0, 0)
  }
}

/** 由用例填充：`rect:<target>` → 该元素 rect。 */
const rects = new Map<string, DOMRect>()

interface Scene {
  overlay: HTMLDivElement
  labels: HTMLDivElement[]
  events: Event[]
}

const LABEL_COUNT = 8
const ORIGIN = { left: 100, top: 50 }
const EXPECTED_X = [10, 20, 30, 40, 50, 60, 70, 80]
const EXPECTED_Y = [5, 10, 15, 20, 25, 30, 35, 40]
/** 与 `EXPECTED_*` 的偏移（只动 x，使 error = |dx|）；索引 5 偏移为 0 ⇒ 期望值不变化（跳过写）。 */
const DX = [0.5, -1.25, 2, -3.333, 5.5, 0, 12.5, 7.75]
const EXPECTED_ERROR = ['0.5', '1.25', '2', '3.33', '5.5', '0', '12.5', '7.75']

const buildScene = (): Scene => {
  rects.clear()
  const overlay = document.createElement('div')
  overlay.setAttribute('data-label-layer', 'true')
  rects.set('rect:overlay', rectOf(ORIGIN.left, ORIGIN.top, 800, 600))
  const events: Event[] = []
  probeRect(overlay, 'overlay', events)
  const labels: HTMLDivElement[] = []
  for (let i = 0; i < LABEL_COUNT; i += 1) {
    const label = document.createElement('div')
    label.setAttribute('data-label', `node_${i}`)
    label.setAttribute('data-follow-x', String(EXPECTED_X[i]))
    label.setAttribute('data-follow-y', String(EXPECTED_Y[i]))
    label.setAttribute('data-follow-error', '0')
    rects.set(
      `rect:label_${i}`,
      rectOf(ORIGIN.left + EXPECTED_X[i] + DX[i], ORIGIN.top + EXPECTED_Y[i])
    )
    probeRect(label, `label_${i}`, events)
    probeDataset(label, `label_${i}`, events)
    overlay.appendChild(label)
    labels.push(label)
  }
  return { overlay, labels, events }
}

/** 旧实现逐字复刻（消融 / 反事实臂）：逐元素「读 rect → 立即写 dataset」。 */
const naiveMeasure = (overlay: HTMLElement | null): void => {
  if (!overlay) return
  const origin = overlay.getBoundingClientRect()
  overlay.querySelectorAll<HTMLElement>('[data-label]').forEach((element) => {
    const rect = element.getBoundingClientRect()
    const actualX = rect.left - origin.left
    const actualY = rect.top - origin.top
    const expectedX = Number(element.dataset.followX ?? 0)
    const expectedY = Number(element.dataset.followY ?? 0)
    const error = Math.max(Math.abs(actualX - expectedX), Math.abs(actualY - expectedY))
    element.dataset.followError = String(Math.round(error * 100) / 100)
  })
}

const reads = (events: Event[]): number => events.filter((event) => event.kind === 'read').length
const writes = (events: Event[]): number => events.filter((event) => event.kind === 'write').length
const firstWriteIndex = (events: Event[]): number => events.findIndex((event) => event.kind === 'write')
/** 读到写交错计数：一次读之前已发生过写 ⇒ 该次读为强制回流代理。 */
const readsAfterWrite = (events: Event[]): number => {
  let seenWrite = false
  let count = 0
  for (const event of events) {
    if (event.kind === 'write') seenWrite = true
    else if (seenWrite) count += 1
  }
  return count
}
const allReadsBeforeWrites = (events: Event[]): boolean => {
  const firstWrite = firstWriteIndex(events)
  if (firstWrite < 0) return true
  return events.slice(firstWrite).every((event) => event.kind === 'write')
}

describe('followErrorOf：数值口径与旧实现逐字一致', () => {
  it('正常差值（x/y 取较大者）', () => {
    expect(followErrorOf(10, 20, 13, 22)).toBe('3')
    expect(followErrorOf(10, 20, 11, 26)).toBe('6')
  })

  it('负差取绝对值', () => {
    expect(followErrorOf(10, 20, 7.5, 20)).toBe('2.5')
    expect(followErrorOf(0, 0, -4, -1)).toBe('4')
  })

  it('两位小数取整（0.005→0.01 / 0.004→0）', () => {
    expect(followErrorOf(0, 0, 0.005, 0)).toBe('0.01')
    expect(followErrorOf(0, 0, 0.004, 0)).toBe('0')
    expect(followErrorOf(0, 0, 3.333, 0)).toBe('3.33')
  })

  it('异常值：非有限输入沿用旧行为（不静默改写为合法数值）', () => {
    expect(followErrorOf(NaN, 0, 1, 1)).toBe('NaN')
    expect(followErrorOf(0, 0, Infinity, 0)).toBe('Infinity')
  })
})

describe('measureLabelFollowError：批量「先读后写」契约（N=8）', () => {
  it('8 个 data-follow-error 全部正确，且值未变化者不写', () => {
    const { overlay, labels, events } = buildScene()
    const measured = measureLabelFollowError(overlay)

    expect(measured).toBe(LABEL_COUNT)
    expect(labels.map((label) => label.getAttribute('data-follow-error'))).toEqual(EXPECTED_ERROR)
    // 第 6 个（EXPECTED_ERROR[5]='0'）与初始值相同 ⇒ 不写；其余 7 个写。
    expect(writes(events)).toBe(LABEL_COUNT - 1)
  })

  it('全部布局读先于任何写（读→写两段式）', () => {
    const { overlay, events } = buildScene()
    measureLabelFollowError(overlay)

    expect(allReadsBeforeWrites(events)).toBe(true)
    expect(readsAfterWrite(events)).toBe(0)
  })

  it('布局读次数 = 1 + N（overlay 1 次 + 每标签 1 次）', () => {
    const { overlay, events } = buildScene()
    measureLabelFollowError(overlay)
    expect(reads(events)).toBe(1 + LABEL_COUNT)
  })

  it('幂等：同值二次度量不产生任何写', () => {
    const { overlay, events } = buildScene()
    measureLabelFollowError(overlay)
    const afterFirst = writes(events)
    measureLabelFollowError(overlay)
    expect(writes(events)).toBe(afterFirst)
  })

  it('缺省 data-follow-x|y 按 0 处理（与旧实现一致）；null overlay 返回 0', () => {
    const overlay = document.createElement('div')
    const events: Event[] = []
    probeRect(overlay, 'overlay', events)
    rects.set('rect:overlay', rectOf(0, 0))
    const label = document.createElement('div')
    label.setAttribute('data-label', 'no_expectation')
    rects.set('rect:label_0', rectOf(3, 4))
    probeRect(label, 'label_0', events)
    probeDataset(label, 'label_0', events)
    overlay.appendChild(label)

    expect(measureLabelFollowError(overlay)).toBe(1)
    expect(label.getAttribute('data-follow-error')).toBe('4')
    expect(measureLabelFollowError(null)).toBe(0)
  })
})

describe('红先证（反事实臂）：旧「逐元素读后写」实现必须违反同判据', () => {
  it('RED：旧实现读-写交错、无条件写（判据非恒真）', () => {
    const { overlay, labels, events } = buildScene()
    naiveMeasure(overlay)

    // 结果等价（批量化的前提：只改读/写次序，不改数值）。
    expect(labels.map((label) => label.getAttribute('data-follow-error'))).toEqual(EXPECTED_ERROR)
    // 但判据在旧实现上为假：
    expect(allReadsBeforeWrites(events)).toBe(false)
    expect(readsAfterWrite(events)).toBe(LABEL_COUNT - 1)
    expect(writes(events)).toBe(LABEL_COUNT)
    // 布局读次数与批量臂相同（旧实现每元素也只读一次 ⇒ GBCR 计数不是两臂的区分量）。
    expect(reads(events)).toBe(1 + LABEL_COUNT)
  })

  it('GREEN：批量臂同场景下「读先于写 + 无交错 + 跳过同值写」成立', () => {
    const { overlay, events } = buildScene()
    measureLabelFollowError(overlay)

    expect(allReadsBeforeWrites(events)).toBe(true)
    expect(readsAfterWrite(events)).toBe(0)
    expect(writes(events)).toBe(LABEL_COUNT - 1)
    expect(reads(events)).toBe(1 + LABEL_COUNT)
  })
})

// ============ 时序契约：post-paint（useEffect + 双 rAF）而非 commit 内 ============
// 观测面：真实 `ClusterLabelLayer` 渲染后的 `[data-label][data-follow-error]` 属性值；
// 参照通道：改前行为快照 = 「commit 内 useLayoutEffect」会在同步渲染返回时即写入非 `"0"` 值。
// 触发：结构性 = 单个渲染 + 精确推进 1 / 2 个 rAF（不 sleep；jsdom rAF 回调 FIFO）。

const NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'child_a', parentId: 'root', displayName: '子会话 A' },
  { id: 'child_b', parentId: 'root', displayName: '子会话 B' }
]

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

/** 推进一个帧回调（jsdom rAF 回调按注册顺序 FIFO：先注册的双 rAF 先跑）。 */
const flushOneFrame = (): Promise<void> => new Promise((resolve) => requestAnimationFrame(() => resolve()))

/** 挂载真实 `ClusterLabelLayer`（全屏 ⇒ 分支根为强制成员），返回标签元素。 */
const renderLabelLayer = (): HTMLDivElement[] => {
  const vm = buildClusterTree({ rootId: 'root', nodes: NODES, stateOf: () => 'running' })
  const iso = layoutClusterIso(vm, { baseL: 26 })
  // jsdom 无真实布局：把点平移到视口中心附近，使 placement 可落位（只改几何，不改语义）。
  const points = new Map(iso.nodes.map((point) => [point.id, { ...point, x: point.x + 512, y: point.y + 384 }]))
  act(() =>
    root.render(
      createElement(ClusterLabelLayer, {
        vm,
        points,
        camera: { k: 1, tx: 0, ty: 0 },
        fullscreen: true,
        selectedId: null,
        hoverId: null,
        reduced: false,
        onActivate: () => undefined
      })
    )
  )
  return Array.from(container.querySelectorAll<HTMLDivElement>('[data-label]'))
}

describe('follow-measure 时序：post-paint（双 rAF）而非 commit 内', () => {
  it('同步（帧前）仍为初始值 "0"；flush 两帧后写入实测误差', async () => {
    const labels = renderLabelLayer()
    // 器械自检：确实渲染出标签（否则「帧前未写」是空真）。
    expect(labels.length).toBeGreaterThan(0)
    expect(labels.every((label) => label.getAttribute('data-follow-error') === '0')).toBe(true)

    await act(async () => {
      await flushOneFrame()
      await flushOneFrame()
    })

    const after = labels.map((label) => label.getAttribute('data-follow-error'))
    // 值域不变：写入的是合法数值字符串，且至少一个真实变化（非恒真）。
    expect(after.every((value) => value !== null && Number.isFinite(Number(value)))).toBe(true)
    expect(after.some((value) => value !== '0')).toBe(true)
  })

  it('仅推进一帧不写（双 rAF：第二帧才测量），第二帧后写入', async () => {
    const labels = renderLabelLayer()
    expect(labels.length).toBeGreaterThan(0)

    await act(async () => {
      await flushOneFrame()
    })
    expect(labels.every((label) => label.getAttribute('data-follow-error') === '0')).toBe(true)

    await act(async () => {
      await flushOneFrame()
    })
    expect(labels.some((label) => label.getAttribute('data-follow-error') !== '0')).toBe(true)
  })
})
