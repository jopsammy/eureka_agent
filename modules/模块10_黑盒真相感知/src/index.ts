/**
 * 模块10_黑盒真相感知——库出口（f9 P2：shared/ 真相台账投影与纯函数；
 * collector/ 探针编排与 ui/ 生命链/演出/面板/导出属后续批次 T4/T5/T6/T7）。
 *
 * 消费形态（融合稿 §3.1）：cherry 经 vite alias 消费 dist；
 * 改 src/ 后必须 pnpm build 重建 dist（模块8 no-op 教训，tasks.md §四 纪律 12）。
 */
export * from './shared/types'
export * from './shared/probesRegistry'
export * from './shared/states'
export * from './shared/compress'
export * from './shared/chainGeometry'
export * from './shared/cadence'
export * from './shared/spatialOrder'
export * from './shared/visualDomain'
export * from './shared/eventPolicy'
export * from './shared/lexicon'
export * from './shared/verdictCopy'
export * from './collector'
export * from './ui'
