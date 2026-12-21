/**
 * 黑盒面板版式常量（f9 T6）——融合稿 §6.2 二维三角色版式 + §6.4 版式规格的
 * 可执行形态。数值的唯一权威是融合稿冻结值；本文件是唯一常量落点，
 * BlackboxPanel.tsx 只消费本文件，不散写像素数字（判据④机械断言的对象）。
 *
 * 四条版式不变量（§6.2，panelLayout.test.ts 逐条机械断言）：
 * 1. 左主列宽 / 面板宽 ∈ [0.58, 0.66]（448/720 ≈ 0.622）；
 * 2. C 区高 ≥ 左主列高 × 0.72（307 ≥ 394×0.72 = 283.68，实值比 0.779）——主导性保证；
 * 3. 底横带高 / 面板高 ∈ [0.10, 0.15]（56/480 ≈ 0.117）；
 * 4. 三级标题亮度严格递减：左主列（#E8E4D0，α=1.0）> 右侧栏（α=.55）> 底横带（α=.40）。
 */

// ---------- 像素网格（§6.4 冻结值） ----------
export const PANEL_LAYOUT = {
  /** 面板宽（FULL 可切全窗——§6.1；宽度是为 2D 版式留的） */
  widthPx: 720,
  /** 面板高 */
  heightPx: 480,
  /** 顶栏高（BLACK BOX / uptime / 待裁决计数 / [FULL] [✕]） */
  topbarPx: 30,
  /** 底横带高（TIMELINE + [EXPORT]；时间轴天然横向，全宽才给得出刻度分辨率） */
  bottomPx: 56,
  /** 主体高 = 480 − 30 − 56 = 394 */
  mainPx: 394,
  /** 左主列宽（动态与行动：C · EVENT FLOW 主导 + E · GATE/HUMAN 薄带） */
  leftColPx: 448,
  /** 右侧栏宽（状态与读数：A → B → D 扫读比对） */
  rightColPx: 272,
  /** C 区高（唯一「会动」的区域，主导面积给它——视觉重心 = 系统真实活跃度） */
  areaCPx: 307,
  /** E 区高（紧贴 C 下方：要不要出手总由流里的东西触发；1–2 行天然薄带） */
  areaEPx: 87,
  /** FULL 模式右侧栏固定宽（左主列吃满伸缩，C 区可见行数随高度增加） */
  fullRightColPx: 300,
  /** 底横带内：柱条行高 / 刻度行高（§6.4：条 34px + 刻度行 10px + 留白） */
  timelineBarsPx: 34,
  timelineScalePx: 10,
  /** 行高（等宽 11px → C 区可见 ≈14 行） */
  rowHeightPx: 19,
  /** BRG 语义注记行两行高（2026-12-16 方案 A / 复核收紧 28→26：
   *  首行 lineHeight 13px + 次行 12px = 25px，容器 26px；其余行仍 rowHeightPx） */
  brgRowPx: 26,
  /** 右侧栏 A/B/D 区块内边距（2026-12-16 live 复核修复：纵向 6→5，为单行标题后
   *  A 区链线末行留出真实余量；横向保持 8，272px 内宽仍 256px） */
  rightColPadYPx: 5,
  rightColPadXPx: 8,
  /** 右侧栏 A/B/D 区标题单行高（显式 height/lineHeight 18px；含 marginBottom 4 → 占 22px） */
  rightColTitlePx: 18,
  rightColTitleMarginBottomPx: 4,
  /** D 区模块网格单行高（显式 lineHeight 18px；行间 gap 4 → 3 行 = 3×18 + 2×4 = 62px） */
  dGridRowPx: 18,
  dGridRowGapPx: 4,
  /** C 区左 gutter 竖脊宽（结构元素，白名单 frame 类） + 事件刻度宽 */
  gutterPx: 1,
  eventTickPx: 2
} as const

/** 三级标题色（§6.4：层级靠面积/亮度/静动对比三件事，不靠字号堆砌） */
export const TITLE_COLORS = {
  /** 左主列标题 = 强调色（最亮） */
  left: '#E8E4D0',
  /** 右侧栏标题 = 次文本亮度 */
  right: 'rgba(200,194,165,.55)',
  /** 底横带标题 = 最暗 */
  bottom: 'rgba(200,194,165,.40)'
} as const

/** 右侧栏纵向配比（§6.2：A ≈ 46% · B ≈ 29% · D ≈ 25% 栏高；组件 flex 权重。
 *  2026-12-16 live 复核（07_live_verification.md）：flex 权重分配的是「扣除 padding 后的
 *  内容份额」（content-box：外层 = padOuter + (392 − 3×padOuter) × share）。
 *  46/29/25 + padY 5 → A 176.52 / B 114.98 / D 100.50，按实际 CSS 均满足 ≥2px 余量。 */
export const RIGHT_COL_FLEX = { A: 46, B: 29, D: 25 } as const

/**
 * 右侧栏纵向预算（静态断言输入——按 2026-12-16 live 实测 + 组件显式 CSS 值手算）。
 * 实测基线（07_live_verification.md §4）：A/B/D 之和 =392（main 394 − 2 条 1px 分隔线），
 * content-box 下 flex 份额只分内容区，padding 另加（旧 6px 时 A=12+(392−36)×46%=175.76
 * 与实测 175.8 吻合）；旧 AreaTitle 两行实测 35.2px + margin 4 =39.2px，是裁切根因。
 * 修复后真实 CSS：title 单行显式 height/lineHeight 18 + marginBottom 4 = 22px；
 * A/B/D padding '5px 8px'（padOuter 10）；A 行 = 5×rowHeight(19)+brgRow(26)+链线行(19)=140；
 * B 行 = 4×rowHeight(19)=76；D 网格 = 3×18 + 2×row-gap 4 = 62。
 */
export const RIGHT_COL_BUDGET = {
  /** 右栏 A/B/D 间 2 条 1px 分隔线（flex:'none'） */
  separatorsPx: 2,
  /** 单区上下 padding 合计（rightColPadYPx × 2） */
  areaPadOuterPx: PANEL_LAYOUT.rightColPadYPx * 2,
  /** 单行标题占高（height/lineHeight 18 + marginBottom 4） */
  titleBlockPx: PANEL_LAYOUT.rightColTitlePx + PANEL_LAYOUT.rightColTitleMarginBottomPx,
  /** A 区非 BRG 成员行数（APP/KRL/RND/WCH/DEV） */
  aNormalRows: 5,
  /** A 区链线末行数（1 行 × rowHeightPx） */
  aChainRows: 1,
  /** BRG 两行内部行高合计：首行 13 + 次行 12（≤ brgRowPx） */
  brgLinesPx: 25,
  /** B 区最少完整会话行（4 行 × 19px） */
  bMinRows: 4,
  /** D 区 13 格网格最少行数（256px 内宽实测 5+3+5=3 行） */
  dMinGridRows: 3,
  /** 要求最小可见余量（≥2px，防字体/缩放差异致裁切） */
  minSlackPx: 2
} as const

/**
 * 右侧栏 A/B/D 实得外高（px，content-box：padding 不计入 flex 份额，先扣 3×padOuter）。
 * 验证：padOuter=10、free=392−30=362 → A=10+362×46%=176.52，B=114.98，D=100.50。
 */
export function rightColAreaHeightsPx(layout = PANEL_LAYOUT, flex = RIGHT_COL_FLEX): { A: number; B: number; D: number } {
  const free = layout.mainPx - RIGHT_COL_BUDGET.separatorsPx - 3 * RIGHT_COL_BUDGET.areaPadOuterPx
  const total = flex.A + flex.B + flex.D
  const outer = (w: number): number => RIGHT_COL_BUDGET.areaPadOuterPx + (free * w) / total
  return { A: outer(flex.A), B: outer(flex.B), D: outer(flex.D) }
}

/** 标题亮度数值投影（不变量 4 的机械断言输入；与 TITLE_COLORS 一一对应） */
export const TITLE_BRIGHTNESS = { left: 1.0, right: 0.55, bottom: 0.4 } as const

/** 区内分隔线 / 面板描边（§6.4；结构元素白名单 separator/frame 类） */
export const PANEL_SEPARATOR = 'rgba(200,194,165,.10)' as const

/** TIMELINE 柱数与桶宽（§6.3：30 柱，1 柱 = 10s，覆盖 5 分钟） */
export const TIMELINE_BUCKETS = 30 as const
export const TIMELINE_BUCKET_MS = 10_000 as const
export const TIMELINE_WINDOW_MS = TIMELINE_BUCKETS * TIMELINE_BUCKET_MS

/** EVENT FLOW 流速测量窗口（§6.4：真实流速须标窗口——「@10s 窗」） */
export const FLOW_RATE_WINDOW_MS = 10_000 as const
