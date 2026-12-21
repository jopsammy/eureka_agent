/**
 * F21 R9-2β F7 — gateState 探测超时重标定（通道 A · main project）。
 *
 * 变更档：20261007_模块0_桥过载与实例可用性修复.md（F7）。
 * 标定：共享桥过载期实测最差代理延迟 2406ms（R9-2α inv §H4）×1.46 余量 ⇒ 3500ms；
 * 仍 < fetch 侧 GOVERNANCE_HTTP_TIMEOUT_MS=5000（race 保持有效约束面）。
 * 红先证：presnap 上常量 = 1000 ⇒ 本断言 RED（red_main_gateState.txt）；修复后 GREEN。
 * 禁用缓存替代：busy 腿特权操作防 fail-open（H4 定谳，inv P0-3 明确）。
 */
import { describe, expect, it } from 'vitest'

import { GATE_QUERY_TIMEOUT_MS } from '../gateState'

describe('F21 R9-2β F7：kernel-busy 探测超时重标定（1s → 3500ms）', () => {
  it('GATE_QUERY_TIMEOUT_MS = 3500（实测最差 2406ms ×1.46；< fetch 侧 5000ms）', () => {
    expect(GATE_QUERY_TIMEOUT_MS).toBe(3500)
  })

  it('重标定后仍小于 fetch 侧 GOVERNANCE_HTTP_TIMEOUT_MS 缺省（race 非死代码）', () => {
    // EurekaAgentService 缺省 5000ms（env 可覆盖）；race 截断面必须 < fetch 截断面，
    // 否则超时语义由 fetch 承载、race 常量失效。缺省形态钉死。
    const fetchSide = Number(process.env.EUREKA_GOVERNANCE_HTTP_TIMEOUT_MS ?? 5000)
    expect(GATE_QUERY_TIMEOUT_MS).toBeLessThan(fetchSide)
  })
})
