# Debug Session: subagent-lifecycle（已闭合归档）

> **归档注记（2026-09-04 锚点优化）**：本文件自工程根目录移入。原 [OPEN] 状态已不反映现状——其覆盖的问题域（子会话加载/SSE 实时流/运行态/停止闭环）已经 08-30~08-31 多轮活测归因（F-A~F-Q 族，见 20260830_模块0_子会话零输出与停止假阴性归因.md）与 S4.5 原子批 T2-T11 系统性闭合。假设 A-E 的处置：A/B/C 由方案C「走同一管道」+ 传输层单一订阅重构覆盖；D 由 x8 停止全停修复覆盖；E 由 F-A id 错配修复覆盖。归档保真，原文如下。

- **Status**: [OPEN]（原始记录时点；实际已闭合，见上注）
- **Issue**: 子会话加载、SSE 实时流、运行态提示与停止命令无法构成可观察闭环。
- **Debug Server**: Pending
- **Log File**: .dbg/trae-debug-log-subagent-lifecycle.ndjson

## Reproduction Steps
1. 发送 ④r7 第一条 gn004 权限探针。
2. 在委派区打开运行中的 gn004 子会话。
3. 观察加载、增量显示、主会话运行态和两个停止入口。

## Hypotheses & Verification
| ID | Hypothesis | Likelihood | Effort | Evidence |
|----|------------|------------|--------|----------|
| A | 首次快照拉取与 SSE 建连发生阻塞或竞态，loading 无法收口。 | High | Low | Pending |
| B | 核 SSE 事件不满足主进程的 sessionID 过滤，导致全部增量被丢弃。 | High | Low | Pending |
| C | 子会话流/轮询在离开与重入时未释放，造成桥接 worker 或请求排队。 | High | Low | Pending |
| D | 主会话运行态未聚合活跃子会话，导致呼吸动效及停止控件提前消失。 | Medium | Medium | Pending |
| E | 停止 IPC 未命中活跃核子会话或核端未确认停止，两个入口均无效。 | Medium | Low | Pending |

## Log Evidence
Pending runtime instrumentation.

## Verification Conclusion
Pending.
