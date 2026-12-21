/**
 * 模块17 #8 · 会话双态（生命周期 × 传输标签）——**轻量入口**。
 *
 * 目的：让 cherry eureka 会话面（AgentSessionMessages / useSessionStatusView）在**不引入**
 * `@eureka/cluster-tree` 重 barrel（Canvas / lucide 图标等无关依赖）的前提下消费双态视图，
 * 避免污染既有测试的 lucide-react 局部 mock 面。
 *
 * 仅导出纯领域投影 + 纯展示组件；不重新导出任何集群树视图。
 */
export * from './domain/sessionStatusView'
export { SessionStatusStrip } from './view/SessionStatusStrip'
export type { SessionStatusStripProps } from './view/SessionStatusStrip'
