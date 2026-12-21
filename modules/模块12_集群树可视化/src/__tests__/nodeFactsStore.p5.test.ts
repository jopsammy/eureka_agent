/**
 * P5 renderer 收口叶 G：per-node facts store 单元判据（红先证基础层）。
 *
 * 钉住：
 * 1) 写 1 个 id 只通知该 id 订阅者（其他 id 不通知）；
 * 2) 同值写入不通知（值比较，不是引用比较）；
 * 3) 批量 diff：新增 / 变化 / 删除 只通知对应 id，删除后快照为 undefined；
 * 4) `__eureka_p5_node_facts_store === false` ⇒ no-op（不激活、不通知）。
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  __resetNodeFactsStoreForTests,
  getNodeFact,
  getNodeFactsCount,
  isNodeFactsStoreActive,
  setNodeFacts,
  subscribeNodeFacts,
  subscribeNodeFactsAll,
  type NodeFact
} from '../view/nodeFactsStore'

const confirmed = (terminalId = 't_1', terminalState: NodeFact['terminalState'] = 'cancelled'): NodeFact => ({
  confirmed: true,
  terminalId,
  integrity: 'verified',
  source: 'kernel',
  terminalState
})

const g = globalThis as unknown as Record<string, unknown>

beforeEach(() => {
  delete g.__eureka_p5_node_facts_store
  __resetNodeFactsStoreForTests()
})

afterEach(() => {
  delete g.__eureka_p5_node_facts_store
  __resetNodeFactsStoreForTests()
})

describe('nodeFactsStore', () => {
  it('写 1 个 id 只通知该 id 订阅者；同值写入不通知', () => {
    let aCount = 0
    let bCount = 0
    let allCount = 0
    subscribeNodeFacts('a', () => (aCount += 1))
    subscribeNodeFacts('b', () => (bCount += 1))
    subscribeNodeFactsAll(() => (allCount += 1))

    setNodeFacts({ a: confirmed('t_a') })
    expect(isNodeFactsStoreActive()).toBe(true)
    expect(aCount).toBe(1)
    expect(bCount).toBe(0)
    expect(allCount).toBe(1)
    expect(getNodeFact('a')?.terminalId).toBe('t_a')
    expect(getNodeFact('b')).toBeUndefined()

    // 同值（新对象、字段相同）⇒ 不通知
    setNodeFacts({ a: confirmed('t_a') })
    expect(aCount).toBe(1)
    expect(allCount).toBe(1)

    // 值变化 ⇒ 只通知 a
    setNodeFacts({ a: confirmed('t_a2', 'failed') })
    expect(aCount).toBe(2)
    expect(bCount).toBe(0)
    expect(getNodeFact('a')?.terminalState).toBe('failed')
  })

  it('批量 diff：新增 / 变化 / 删除 只通知对应 id；删除后为 undefined', () => {
    const notified: string[] = []
    for (const id of ['a', 'b', 'c']) subscribeNodeFacts(id, () => notified.push(id))

    setNodeFacts({ a: confirmed('t_a'), b: confirmed('t_b') })
    expect(notified.sort()).toEqual(['a', 'b'])
    expect(getNodeFactsCount()).toBe(2)

    notified.length = 0
    // a 变化、b 删除、c 新增
    setNodeFacts({ a: confirmed('t_a2'), c: confirmed('t_c') })
    expect(notified.sort()).toEqual(['a', 'b', 'c'])
    expect(getNodeFact('b')).toBeUndefined()
    expect(getNodeFact('c')?.terminalId).toBe('t_c')
    expect(getNodeFactsCount()).toBe(2)
  })

  it('取消订阅后不再通知', () => {
    let count = 0
    const unsubscribe = subscribeNodeFacts('a', () => (count += 1))
    setNodeFacts({ a: confirmed('t_1') })
    expect(count).toBe(1)
    unsubscribe()
    setNodeFacts({ a: confirmed('t_2') })
    expect(count).toBe(1)
  })

  it('RED 对照：OFF 开关 ⇒ no-op（不激活、不通知、快照为空）', () => {
    g.__eureka_p5_node_facts_store = false
    let count = 0
    subscribeNodeFacts('a', () => (count += 1))
    setNodeFacts({ a: confirmed('t_1') })
    expect(isNodeFactsStoreActive()).toBe(false)
    expect(count).toBe(0)
    expect(getNodeFact('a')).toBeUndefined()
    expect(getNodeFactsCount()).toBe(0)
  })
})
