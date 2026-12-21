# f39 V2 核授权登记（不落 public）

> 登记时间：2026-11-06
> 登记人：Geass（契约管理者）
> 依据：人类 2026-11-05 chat 显式批准（与 V1 同批）；治理账本 submission = `f39-v2-kernel-affected-ids-20261105`（`submission_type=advisory`，status = `awaiting_human`，见 `governance_query` 快照）。

## 一、V2 是什么（与 V1 的边界）

V2 = **对 opencode 基线的两处定向改核授权**，不是 public 契约变更：

1. `abort/terminate` 响应返回实际取消的 `affectedSessionIds`（目标 + 被级联取消的运行中后代；目标空闲时正确排除）。
2. `cancelBackgroundJobs` 沿 session parent 树闭包递归（中间 job 已完成仍能找到孙），返回 `cancelledJobIds` / `cancelledSessionIds` / `unresolvedSessionIds`。

配套（由 W1/W2 实现面承接）：U0 adapter/bridge 透传、cherry `interrupt` 返回对象、SDK `generate`。

**与 public 契约的关系**：
- 契约侧只定义 **`KernelAbortResponse` 形状**（`success` / `affectedSessionIds` / `accepted?` / `targetSessionId?` / `confirmedAt?`），已随 V1 落入 `public/schema/subagent/subagent_cluster_actions.schema.json#/definitions/KernelAbortResponse`。
- **核代码本身不在 `public/`**（`public/` 只承载契约）；V2 的核实现、U0 透传、cherry/SDK 适配属实现面，按 `rules-6` 变更档与核授权留痕推进，**不得以 V2 为名写 `public/` 其他文件**。
- V2 的 `affectedSessionIds` 语义是 V1 `TerminalRecord.affectedRuns[]` / `kernelOnlySessionIds[]` 的**核侧权威来源**；V1 契约不复制核实现，只钉形状与语义边界。

## 二、为什么不在本批写 public

1. **授权类型不同**：V2 是 `advisory`（核授权 + 方向裁决），不是 `contract`（契约变更）。写 public 的前置是 contract 型 s0601 + 人类裁决；V2 无 public 写入对象。
2. **无契约差异**：V1 已把核 abort 响应的**契约形状**（`KernelAbortResponse`）纳入 cluster 契约；V2 只裁“核按此形状返回 + 递归修复”的实现授权，不新增/修改 public 契约。
3. **避免越界**：`opencode/**` 为零改动基线，核定向修改须单独核授权留痕；Geass 写权仅覆盖 `public/**`，不覆盖核代码。
4. **可追溯**：V2 的实现将在 W1/W2 由核授权批 + `rules-6` 变更档承载；本文件保留授权依据与不落 public 的判定，供后续审计。

## 三、V2 证据与后续落点

| 项 | 引用 |
|---|---|
| 核设计 | `.trae/specs/f39-unified-termination/w0/W0-K1_kernel_design.md` |
| 契约草案总览 | `.trae/specs/f39-unified-termination/w0/CONTRACT_DRAFT.md` |
| spec | `.trae/specs/f39-unified-termination/spec.md`（§5.3 / V2 裁决） |
| abort truthiness 验证 | `test_reports/f39/w0/check_abort_truthiness.json` |
| 语义不变量 | `test_reports/f39/w0/check_semantic_invariants.json` |
| 分析档 | `.trae/documents/20261105_模块0_全局终止语义分析.md` |
| 治理账本 | `f39-v2-kernel-affected-ids-20261105`（`governance_query`：awaiting_human） |

**后续约束**：
- V2 实现开始前须完成核授权留痕（K-* 逐项）与 `rules-6` 变更档；
- 核返回值必须与 `KernelAbortResponse` 契约形状一致；不一致时先改契约（s0601）再改核，不得双源漂移；
- V2 不自动使 f39 闭合；f39 闭合仍按 V1 契约落位 + W1/W2 实现 + 双通道测试 + GN-004/人类裁决。
