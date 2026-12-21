/**
 * 版式四条不变量机械断言（f9 T6 判据④；融合稿 §6.2 唯一权威）。
 *
 * 断言对象 = panelLayout.ts 常量（组件只消费常量，不散写数字——本文件末条
 * 静态断言钉死 BlackboxPanel.tsx 的消费关系与观测域标记）。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

import {
  PANEL_LAYOUT,
  RIGHT_COL_BUDGET,
  RIGHT_COL_FLEX,
  TITLE_BRIGHTNESS,
  TIMELINE_BUCKETS,
  rightColAreaHeightsPx
} from '../panelLayout'

describe('判据④：§6.2 版式四条不变量（可机械断言）', () => {
  it('不变量 1：左主列宽 / 面板宽 ∈ [0.58, 0.66]（实值 448/720 ≈ 0.622）', () => {
    const r = PANEL_LAYOUT.leftColPx / PANEL_LAYOUT.widthPx
    expect(r).toBeGreaterThanOrEqual(0.58)
    expect(r).toBeLessThanOrEqual(0.66)
    expect(r).toBeCloseTo(0.622, 3)
  })

  it('不变量 2：C 区高 ≥ 左主列高 × 0.72（主导性保证：会动的区域占左列七成以上）', () => {
    expect(PANEL_LAYOUT.areaCPx).toBeGreaterThanOrEqual(PANEL_LAYOUT.mainPx * 0.72)
    // 左主列高度预算自洽：C + E = 主体高（394）
    expect(PANEL_LAYOUT.areaCPx + PANEL_LAYOUT.areaEPx).toBe(PANEL_LAYOUT.mainPx)
  })

  it('不变量 3：底横带高 / 面板高 ∈ [0.10, 0.15]（实值 56/480 ≈ 0.117）', () => {
    const r = PANEL_LAYOUT.bottomPx / PANEL_LAYOUT.heightPx
    expect(r).toBeGreaterThanOrEqual(0.1)
    expect(r).toBeLessThanOrEqual(0.15)
  })

  it('不变量 4：三级标题亮度严格递减（左主列 > 右侧栏 > 底横带）', () => {
    expect(TITLE_BRIGHTNESS.left).toBeGreaterThan(TITLE_BRIGHTNESS.right)
    expect(TITLE_BRIGHTNESS.right).toBeGreaterThan(TITLE_BRIGHTNESS.bottom)
  })

  it('像素网格自洽（§6.4）：main = 480−30−56；left+right = 720；TIMELINE 30 桶', () => {
    expect(PANEL_LAYOUT.mainPx).toBe(PANEL_LAYOUT.heightPx - PANEL_LAYOUT.topbarPx - PANEL_LAYOUT.bottomPx)
    expect(PANEL_LAYOUT.leftColPx + PANEL_LAYOUT.rightColPx).toBe(PANEL_LAYOUT.widthPx)
    expect(TIMELINE_BUCKETS).toBe(30)
    // 右侧栏配比（§6.2）：A46/B29/D25 合计 100 份
    expect(RIGHT_COL_FLEX.A + RIGHT_COL_FLEX.B + RIGHT_COL_FLEX.D).toBe(100)
  })
})

describe('纵向布局预算（2026-12-16 live 复核返修：按实测 CSS / content-box 分配 / D row-gap 重算）', () => {
  // 按 live 实测（07_live_verification.md §4b）+ 组件显式 CSS 值手算：
  //   content-box：外层 = padOuter + (392 − 3×padOuter) × share；
  //   padOuter = rightColPadYPx×2 = 10；free = 394−2−30 = 362。
  //   A = 10 + 362×46% = 176.52；B = 114.98；D = 100.50（旧 padY=6 公式给 175.76/115.24/101.00，
  //   与 live 实测 175.8/115.2/101.0 吻合，证明公式与真实盒模型一致）。
  //   title 单行显式 18 + marginBottom 4 = 22（旧实测两行 35.2 + margin 4 = 39.2 → 裁切根因）。
  //   A 必需 = 10 + 22 + 5×19 + 26 + 19 = 172；B = 10 + 22 + 4×19 = 108；
  //   D = 10 + 22 + 3×18 + 2×4(row-gap) = 94（13 格实测 3 行）。
  const requiredA =
    RIGHT_COL_BUDGET.areaPadOuterPx +
    RIGHT_COL_BUDGET.titleBlockPx +
    RIGHT_COL_BUDGET.aNormalRows * PANEL_LAYOUT.rowHeightPx +
    PANEL_LAYOUT.brgRowPx +
    RIGHT_COL_BUDGET.aChainRows * PANEL_LAYOUT.rowHeightPx
  const requiredB =
    RIGHT_COL_BUDGET.areaPadOuterPx + RIGHT_COL_BUDGET.titleBlockPx + RIGHT_COL_BUDGET.bMinRows * PANEL_LAYOUT.rowHeightPx
  const requiredD =
    RIGHT_COL_BUDGET.areaPadOuterPx +
    RIGHT_COL_BUDGET.titleBlockPx +
    RIGHT_COL_BUDGET.dMinGridRows * PANEL_LAYOUT.dGridRowPx +
    (RIGHT_COL_BUDGET.dMinGridRows - 1) * PANEL_LAYOUT.dGridRowGapPx

  it('单行 title 假设：height/lineHeight 18（18–20 目标）+ marginBottom 4 → titleBlock 22（旧实测 39.2 为反例）', () => {
    expect(PANEL_LAYOUT.rightColTitlePx).toBeGreaterThanOrEqual(18)
    expect(PANEL_LAYOUT.rightColTitlePx).toBeLessThanOrEqual(20)
    expect(PANEL_LAYOUT.rightColTitleMarginBottomPx).toBe(4)
    expect(RIGHT_COL_BUDGET.titleBlockPx).toBe(22)
    // 反例（live 实测旧两行标题 35.2 + margin 4 = 39.2）在旧布局下会超：
    const oldTitleTwoLine = 35.2 + 4
    expect(oldTitleTwoLine).toBeGreaterThan(RIGHT_COL_BUDGET.titleBlockPx)
  })

  it('手算基线：A 必需 172 / B 108 / D 94；实得 A 176.52 / B 114.98 / D 100.50（余量 4.52/6.98/6.50）', () => {
    expect(requiredA).toBe(172)
    expect(requiredB).toBe(108)
    expect(requiredD).toBe(94)
    const h = rightColAreaHeightsPx()
    expect(h.A).toBeCloseTo(176.52, 2)
    expect(h.B).toBeCloseTo(114.98, 2)
    expect(h.D).toBeCloseTo(100.5, 2)
    expect(RIGHT_COL_BUDGET.areaPadOuterPx).toBe(10)
  })

  it('A 区：实得 ≥ 6 成员行（含 BRG 两行 26）+ 链线末行 + 单行标题 + 最小余量 ≥2px', () => {
    const h = rightColAreaHeightsPx()
    expect(PANEL_LAYOUT.brgRowPx).toBeGreaterThanOrEqual(RIGHT_COL_BUDGET.brgLinesPx) // 13+12=25 ≤ 26
    expect(h.A - requiredA).toBeGreaterThanOrEqual(RIGHT_COL_BUDGET.minSlackPx)
    expect(h.A - requiredA).toBeCloseTo(4.52, 2)
  })

  it('B 区：实得 ≥ 4 完整 19px 会话行 + 单行标题 + 最小余量 ≥2px', () => {
    const h = rightColAreaHeightsPx()
    expect(h.B - requiredB).toBeGreaterThanOrEqual(RIGHT_COL_BUDGET.minSlackPx)
    expect(h.B - requiredB).toBeCloseTo(6.98, 2)
  })

  it('D 区：实得 ≥ 3 网格行（行高 18 + 2×row-gap 4）+ 单行标题 + 最小余量 ≥2px', () => {
    const h = rightColAreaHeightsPx()
    expect(h.D - requiredD).toBeGreaterThanOrEqual(RIGHT_COL_BUDGET.minSlackPx)
    expect(h.D - requiredD).toBeCloseTo(6.5, 2)
  })

  it('组件真实样式与预算常量咬合：单行标题 CSS、右栏 padding、D row-gap/lineHeight、BRG 两行', () => {
    const src = fs.readFileSync(path.resolve(__dirname, '..', 'BlackboxPanel.tsx'), 'utf8')
    // BRG 两行：13+12=25 ≤ brgRowPx 26
    expect(src).toContain('height: L.brgRowPx')
    expect(src).toContain("height: 13, lineHeight: '13px'")
    expect(src).toContain("lineHeight: '12px'")
    expect(RIGHT_COL_BUDGET.brgLinesPx).toBe(13 + 12)
    expect(PANEL_LAYOUT.brgRowPx).toBeGreaterThanOrEqual(RIGHT_COL_BUDGET.brgLinesPx)
    // 单行标题：显式 height/lineHeight 常量 + nowrap + 省略 + 右栏 compact
    expect(src).toContain('height: PANEL_LAYOUT.rightColTitlePx')
    expect(src).toContain('lineHeight: `${PANEL_LAYOUT.rightColTitlePx}px`')
    expect(src).toContain('marginBottom: PANEL_LAYOUT.rightColTitleMarginBottomPx')
    expect(src).toContain("whiteSpace: 'nowrap'")
    expect(src).toContain("textOverflow: 'ellipsis'")
    expect(src).toContain('compact')
    // 右栏 A/B/D padding 消费常量（padY 5 / padX 8）
    expect(src).toContain('padding: `${L.rightColPadYPx}px ${L.rightColPadXPx}px`')
    // D 网格显式行高 18 + row-gap 4 消费常量（与 requiredD 同源）
    expect(src).toContain('gap: `${L.dGridRowGapPx}px 10px`, lineHeight: `${L.dGridRowPx}px`')
    expect(PANEL_LAYOUT.dGridRowPx).toBe(18)
    expect(PANEL_LAYOUT.dGridRowGapPx).toBe(4)
  })
})

describe('判据④配套静态断言：组件消费常量 + 观测域标记', () => {
  const PANEL_TSX = path.resolve(__dirname, '..', 'BlackboxPanel.tsx')

  it('BlackboxPanel.tsx 消费 PANEL_LAYOUT/TITLE_COLORS 常量（不散写 720/480/448 像素数字）', () => {
    const src = fs.readFileSync(PANEL_TSX, 'utf8')
    expect(src).toContain("from './panelLayout'")
    expect(src).toContain('PANEL_LAYOUT')
    expect(src).toContain('TITLE_COLORS')
    expect(src).toContain('RIGHT_COL_FLEX')
    // 面板骨架像素不得散写（宽度/高度/列宽/区高只允许经常量）
    for (const raw of ['width: 720', 'height: 480', 'width: 448', 'width: 272', 'height: 394', 'height: 307', 'height: 87']) {
      expect(src).not.toContain(raw)
    }
  })

  it('观测域标记：组件根携带 data-blackbox="panel"（第三域登记；visualDomain 断言面）', () => {
    const src = fs.readFileSync(PANEL_TSX, 'utf8')
    expect(src).toContain('data-blackbox="panel"')
    // 顶栏拖拽区纪律（§4.4）：显式脱离 app-region
    expect(src).toContain("WebkitAppRegion: 'no-drag'")
  })

  it('§7.2 禁止项嗅探：面板源码无周期动画/装饰性元素关键词', () => {
    const src = fs.readFileSync(PANEL_TSX, 'utf8')
    for (const banned of ['@keyframes', 'animation:', 'setInterval', 'requestAnimationFrame']) {
      expect(src).not.toContain(banned)
    }
    // CSS transition 只允许显隐翻转（§一 动效 #2 ≤120ms 由链面承担；面板零 transition）
    expect(src).not.toContain('transition')
  })
})
