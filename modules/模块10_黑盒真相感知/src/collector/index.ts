/**
 * collector/ —— 探针编排层（f9 T4 落地；融合稿 §2.3、§九）。
 *
 * 形态纪律（拓扑 v4 §二 模块10 行 + 模块级 AGENTS.md §3.2）：
 * - 宿主能力（Electron API / DB / HTTP / TCP 执行体）一律经**依赖注入**传入，
 *   本层不直触 Electron / Node 特有 API；
 * - cherry 主进程侧真身 = cherry-studio-v1.9/src/main/services/blackbox/（T4），
 *   本层只承载探针编排纯逻辑（选针、超时、并发分片、判定、快照/链帧组装、
 *   电平推送签名、有界事件缓冲、隐私摘要收口）。
 */
export * from './types'
export * from './verdict'
export * from './orchestrator'
