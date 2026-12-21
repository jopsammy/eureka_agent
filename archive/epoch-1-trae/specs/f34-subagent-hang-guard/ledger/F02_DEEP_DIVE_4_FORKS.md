# F02-DEEP4-FORKS · 终止链「真分叉」独立卷（本轮不自行裁）

> **身份**：F02-EXTREME（极端优化组 lead）｜2026-11-09｜dev-45（offset 45）。
> **性质**：**只摊平「选项→证据→后果→所需流程」，不做裁决、不落产品码**。凡涉契约/共享面/核侧的改动，按 AGENTS §4.11 / §4.5 与 rules-5 呈裁。
> **前置事实（本轮 live 实测）**：post-O1 `A_pre` p50 已降至 24.7ms；`A_stop` p50 325ms（占 D_abort 89.2%）；`D_proj` 非 reload p50 576–1076ms。**软件枚举侧已无显著余量**，下列分叉即为「继续压真实链」的唯一剩余杠杆。

---

## F-1 · O2：先发 abort，再枚举 affected（停止前枚举后置/并行）

- **现状**：`terminateClusterNode` 顺序为「冻结 descendantPairs / target 映射 / busy 快照 / 子树枚举 → `stopGovernanceChild`」（`EAS:6363-6457`）。当前 `A_pre` 已仅 24.7ms（O1 后），**故 O2 的绝对收益已很小**（≤25ms），其价值主要在「大子树 / 高负载时枚举抖动」的尾部（pre-N A_pre p99 226.6ms、max 280.4ms）。
- **为什么是分叉**：先 abort 会使「停止后森林重写」早于 affected 快照 → `TerminalRecord.affected` / `affectedRuns` 变 **best-effort**。该字段是 **f39 契约可见**（`public/schema/subagent/...`），不是渲染层私面。
- **选项**：
  - (a) 维持现状（枚举先行，affected 精确）——零风险，收益≈0。
  - (b) 并行化「枚举」与「abort 发送」但 abort 生效点仍等枚举完成——仅省 IPC/DB 之间的空档，语义不变，收益小。
  - (c) 真正后置（abort 先发，affected 降级为 best-effort）——须 **s0601 + affected 回归 + 人类裁决**。
- **建议**：鉴于 A_pre 已 25ms，**不建议**为 ≤25ms 冒 affected 语义风险；若未来大子树成为问题，优先做「会话树增量索引」（主进程维护 parentID→children 镜像），而非降级 affected。

## F-2 · O3：削减 cherry 级联确认（核已递归取消）

- **现状**：核 `cancel` 递归取消整棵会话树（`run-state.ts` → 子 `Scope.close`），cherry `runSessionCascade` 仍对每个子发 `interruptKernelSessionById` + `pollKernelSessionIdle`（`EAS:7347-7440`）。post-N `A_cascade`：parent 102ms / deep 134ms / chain 45ms（已因 N5 走 push mirror 而降低）。
- **为什么是分叉**：削减确认会改变 `record.affected` / `outcomes` 的**确证精度**（unknown vs cancelled）。若只做「确认通道换 push」（本轮 N5，已做）则语义不变；若要「跳过确认直接按核已递归取消认定」，则改契约。
- **选项**：(a) 保持逐子确认（现状，N5 已优化轮询通道）；(b) 以「核级递归取消事件」为唯一确证源（需核事件面支持 + 契约变更）；(c) 对已知 kernel-only 后代跳过重复 interrupt（幂等，仍需确认）。
- **建议**：N5 已拿到低风险部分（−37.5ms parent）；进一步削减须 s0601 + affected 回归，**呈裁**。

## F-3 · O5：核 `tool settle` 250ms（**本轮最大剩余杠杆**）

- **现状**：`opencode/packages/opencode/src/session/processor.ts:582` 中止时对每个工具 `done` 施加 `Effect.timeout("250 millis")`。live `A_stop` p50 325ms ≈ 桥 RTT(~40) + 250ms settle + 回包尾。
- **为什么是分叉**：改核属**核基线零改动红线**（AGENTS §4.2），且缩短 settle 可能丢失工具结果 / 改变 abort transcript 语义。**不是渲染层/主进程可单方改**。
- **选项**：(a) 保持 250ms（正确性优先）；(b) 按档位/工具类型分级 settle（如幂等只读工具更快、写入类保持）——需核测试 + 真核探针 + 人类裁决；(c) 改为「异步 settle + 先回 abort 响应」——会让 UI 早于真实停，**违反 T-13**，否决。
- **建议**：**这是「点击→真实终态」从 ~350ms 继续下探的唯一实质杠杆**；须走核侧变更流程。本轮仅取证、不改。

## F-4 · 跨进程「terminating」态（预终止升格）

- **现状**：O8 预终止 overlay 是**渲染层私面**（`preTerminationOverlay.ts`：不写 `data-state=cancelled`、不写 terminalFacts、不进 f27/f39 契约）。
- **为什么是分叉**：若要让主进程/DB/record 也显示「terminating」，即新增一个跨进程契约状态，涉 f27/f39 契约 MINOR（s0601）。
- **选项**：(a) 保持渲染层私面（现状，人类可感 <100ms 已够）；(b) 升格为跨进程 canonical 状态（多端一致，但契约成本高）。
- **建议**：默认 (a)；仅当多端（含主进程审计面）必须一致时再议 (b)。

## F-5 · `confirmedAt` 语义 / 从 abort 响应抢先发终态帧

- **现状**：`confirmedAt` 在协调器**确证**时落戳（`EAS:5591-5593`），历史恒早于核 `message.completed`（`D_record` 恒负 ≈ −324ms）。快速终态帧在确证后才发（`A_confirm` p50 62ms）。
- **为什么是分叉**：把 `confirmedAt` 改到请求时刻、或在 abort 响应到达即发 `cancelled`，会让 UI 早于真实停 → **违反 T-13「unknown≠已停」**，且改 `idle_confirm` 证据语义（契约）。
- **建议**：**否决**「抢先终态」；`confirmedAt` 语义如需调整，须 s0601 + 全消费者回归 + 人类裁决。

---

## 汇总：本轮已做 vs 呈裁

| 项 | 本轮状态 | 所需流程 |
|---|---|---|
| O1（子树 BFS） | 已实现 + **live 实测确认**（A_pre −97.8%） | 无 |
| O8 预终止 overlay | 继承已实现，渲染层私面 | 无（跨进程升格才需） |
| O9 面板 open 持久化 | 继承已实现 | 无 |
| **N5（O4 完成：mirror 轮询）** | **本轮已实现 + live**（parent A_cascade −37.5ms） | 无 |
| N2（活动路径 children BFS） | **审计后撤回**（大子树回归风险） | 先做大小分档/层并行 + 单测 |
| O2 / O3 | 未实施 | **s0601 + 人类** |
| O5（核 settle 250ms） | 未实施（仅取证） | **核侧变更 + 人类** |
| 跨进程 terminating / confirmedAt / 抢先帧 | 未实施（否决抢先帧） | **s0601 + 人类** |

> 本卷不选、不签收。任何一项被人类批准后，按 `rules-7-a` 闸门包回路与 s0601 流程执行；本轮不据此宣称 f34 完全闭合。
