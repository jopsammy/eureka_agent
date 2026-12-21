/**
 * F02 只读取证（P5 renderer 收口叶 F）：NodeDetailCard 渲染入口 mark + 紧急提交重渲染基线。
 *
 * 判据：
 * - 默认 OFF ⇒ 不写 `__f02m`；开启后仅当「终态样本目标 == 本卡节点」才写
 *   `detail_render`（按 selectedSessionId / 节点 id 归键），first-write-wins；
 * - `detail` 更新时，**当前旧行为** = 紧急提交内卡片立即重渲染（+1）；
 *   未来分流目标（紧急提交 0 次、延迟 flush 后 +1）在当前实现下必然为红——
 *   本测试以反事实断言记录该红基线（未实施分流，遵守「证据支持才做」）。
 *
 * 纪律：只写 globalThis.__f02m；不连 CDP、不启停栈。
 */
import { act, Profiler, type ReactElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { buildClusterTree } from '../domain/clusterTree'
import type { ClusterChildDetail } from '../view/types'
import { NodeDetailCard } from '../view/NodeDetailCard'

type F02Globals = {
  __eureka_f02_instrument?: unknown
  __f02TermId?: unknown
  __f02m?: Record<string, Record<string, number>>
}

const g = globalThis as unknown as F02Globals

let container: HTMLDivElement
let root: Root

beforeEach(() => {
  ;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
  delete g.__f02m
  delete g.__f02TermId
  delete g.__eureka_f02_instrument
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
})

afterEach(() => {
  act(() => root.unmount())
  container.remove()
  document.body.innerHTML = ''
  delete g.__f02m
  delete g.__f02TermId
  delete g.__eureka_f02_instrument
})

const render = (element: ReactElement): void => {
  act(() => {
    root.render(element)
  })
}

const q = (selector: string): HTMLElement | null => document.querySelector(selector) as HTMLElement | null

const vm = buildClusterTree({
  rootId: 'root',
  nodes: [
    { id: 'root', parentId: null, displayName: '主会话' },
    { id: 'child-1', parentId: 'root', displayName: '子任务' }
  ],
  stateOf: () => 'succeeded'
})

const detail = (over: Partial<ClusterChildDetail> = {}): ClusterChildDetail => ({
  status: 'ready',
  task: '执行任务',
  report: '最终汇报',
  tools: 3,
  elapsedMs: 7000,
  startedAt: '2026-11-22T00:00:00.000Z',
  endedAt: '2026-11-22T00:00:07.000Z',
  source: 'message',
  error: null,
  lastTool: null,
  ...over
})

const card = (childDetail: ClusterChildDetail): ReactElement => (
  <NodeDetailCard
    node={vm.nodes['child-1']}
    vm={vm}
    childDetail={childDetail}
    onClose={() => undefined}
  />
)

describe('F02 detail_render（默认 OFF；仅终态目标卡统计）', () => {
  it('instrument OFF ⇒ 不写 __f02m（默认不生效）', () => {
    render(card(detail()))
    expect(g.__f02m).toBeUndefined()
  })

  it('instrument ON 但未进入终态样本 ⇒ 预开卡不写 detail_render（避免把挂载误判为 flip 窗口内）', () => {
    g.__eureka_f02_instrument = true
    render(card(detail()))
    expect(g.__f02m?.detail_render).toBeUndefined()
  })

  it('instrument ON + 终态目标 == 本卡节点 ⇒ detail_render 按节点 id 归键且 first-write-wins', () => {
    g.__eureka_f02_instrument = true
    g.__f02TermId = 'child-1'

    render(card(detail({ tools: 3 })))
    const first = g.__f02m?.detail_render?.['child-1']
    expect(typeof first, '自检：detail_render 已写入且为数字 epoch ms').toBe('number')
    expect(first as number).toBeGreaterThan(0)

    render(card(detail({ tools: 7 })))
    expect(g.__f02m?.detail_render?.['child-1'], '同 stage+id 只记首次').toBe(first)

    // 红先证（反事实）：若第二次渲染覆盖首次时间，本断言必抛
    expect(() => expect(g.__f02m?.detail_render?.['child-1']).not.toBe(first)).toThrow()
  })

  it('instrument ON + 终态目标是别的节点 ⇒ 本卡不写 detail_render（不冒领）', () => {
    g.__eureka_f02_instrument = true
    g.__f02TermId = 'other-node'

    render(card(detail()))
    expect(g.__f02m?.detail_render).toBeUndefined()
  })
})

describe('F02 紧急提交重渲染基线（未实施分流）', () => {
  it('detail 更新 ⇒ 当前旧行为在紧急提交内直接重渲染卡片（+1）；分流目标 0 为红', () => {
    let updates = 0
    const view = (childDetail: ClusterChildDetail): ReactElement => (
      <Profiler
        id="detail-card"
        onRender={(_id, phase) => {
          if (phase === 'update') updates += 1
        }}>
        {card(childDetail)}
      </Profiler>
    )

    render(view(detail({ tools: 3 })))
    expect(updates, 'mount 不计 update').toBe(0)

    render(view(detail({ tools: 7 })))
    expect(updates, '当前旧行为：detail 更新在紧急提交内 +1 次卡片提交').toBe(1)
    expect(q('[data-card-field="tools"]')?.textContent, '最终一致：卡片显示终态 detail').toBe('7')

    // 红先证：分流目标（紧急提交内 0 次重渲染）在当前实现下必抛——记录未实施分流的红基线。
    expect(() => expect(updates, '分流目标尚未实施').toBe(0)).toThrow()
  })
})
