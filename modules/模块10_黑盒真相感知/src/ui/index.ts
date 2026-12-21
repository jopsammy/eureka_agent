/**
 * ui/ —— 生命链 / 启动演出 / 黑盒面板 / 导出面。
 *
 * f9 T5 落地：生命链（BlackboxChain + chainModel）+ 启动演出（BlackboxBringup +
 * bringupModel）+ 组合装配（BlackboxCorner）+ 反假死②呈现降级（ChainModel.degraded）。
 * f9 T6 落地：黑盒面板（BlackboxPanel + panelModel + panelLayout 版式常量 +
 * visibilityGate 租约制 tier③ 闸门协调——spec §八 T5-3 协调结论）。
 * 反假死①（backgroundThrottling=false）不实现——须单独 [V]（融合稿 §十二 #14）。
 * 导出面（T7）已落 cherry services/blackbox/export.ts（主进程侧）。
 *
 * 形态纪律：
 * - 观测域元素一律携带 data-blackbox="chain|bringup|panel"（shared/visualDomain.ts）；
 * - 链面零周期定时器（无 setInterval/rAF 常驻；§九渲染层常驻成本行）——脉冲缺席检测
 *   用一次性 deadline（arm/disarm，触发即解除武装），定时器本体经注入传入；
 * - 呈现词表一律经 shared/compress.ts 三面映射，不得另起词表（I4）；
 * - 视觉元素逐项过融合稿 §7.2 禁止项清单（无周期动画/无第三态链线/无评分仪表等）。
 */
export * from './chainModel'
export * from './bringupModel'
export * from './panelModel'
export * from './panelLayout'
export * from './visibilityGate'
export * from './rendererReporter'
export * from './clusterTreeProbe'
export * from './BlackboxChain'
export * from './BlackboxBringup'
export * from './BlackboxCorner'
export * from './BlackboxPanel'
export * from './BlackboxGuard'
