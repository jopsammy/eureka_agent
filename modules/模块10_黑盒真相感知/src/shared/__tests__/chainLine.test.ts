// 链线两态阈值与几何断言（f9 P2）——融合稿 §4.3 / §4.4 冻结值逐条覆盖。
// I5：通路畅通度由渲染层本地计时（PULSE AGE）度量，不依赖被观测者自报；链线两态穷尽。
import { describe, it, expect } from 'vitest'
import { CHAIN_TOTAL_WIDTH_PX, chainLineState, pulseAge } from '../chainGeometry'
import { PRESENTATION, THRESHOLDS } from '../probesRegistry'

describe('§4.3 链线两态阈值（T_path_ok）', () => {
  it('PULSE AGE ≤ T_path_ok → 连续实线（含边界值归连续）', () => {
    expect(chainLineState(0)).toBe('continuous')
    expect(chainLineState(THRESHOLDS.T_PATH_OK_MS - 1)).toBe('continuous')
    expect(chainLineState(THRESHOLDS.T_PATH_OK_MS)).toBe('continuous')
  })

  it('PULSE AGE > T_path_ok → 断续虚线', () => {
    expect(chainLineState(THRESHOLDS.T_PATH_OK_MS + 1)).toBe('broken')
    expect(chainLineState(Number.MAX_SAFE_INTEGER)).toBe('broken')
  })

  it('两态穷尽：契约声明的链线形态恰为 continuous/broken 两种，不存在第三态', () => {
    expect(PRESENTATION.chainLine.states).toEqual(['continuous', 'broken'])
    // 判定函数输出只能是两态之一（连续采样若干点，值域 ⊆ 契约两态）
    const seen = new Set<string>()
    for (let age = 0; age <= THRESHOLDS.T_PATH_OK_MS * 4; age += 100) {
      const s = chainLineState(age)
      seen.add(s)
      expect(PRESENTATION.chainLine.states).toContain(s)
    }
    expect(seen.size).toBe(2)
  })

  it('阈值引用契约 thresholds.T_path_ok_ms（1500ms = 3 × pulse 恒 500ms），不实现期拍脑袋', () => {
    expect(THRESHOLDS.T_PATH_OK_MS).toBe(1500)
    expect(PRESENTATION.chainLine.thresholdRef).toBe('thresholds.T_path_ok_ms')
  })

  it('PULSE AGE = t − lastPulseAt（§2.4：渲染层本地计时，纯函数）', () => {
    expect(pulseAge(10_000, 9_400)).toBe(600)
    expect(pulseAge(1_000, 1_000)).toBe(0)
  })
})

describe('§4.4 几何冻结值', () => {
  it('链总宽 = 5×4 + 4×6 = 44px', () => {
    expect(CHAIN_TOTAL_WIDTH_PX).toBe(44)
  })
})
