---
timestamp: "2026-10-17"
wp: "W0 事故取证与证据冻结"
status: "已闭合"
evidence_face: "opencode.db（只读）+ 规则/规格文件行号"
---

# f32 · W0 事故证据冻结

> **用途**：固定 W1 事故的会话、文件、行号与状态，供 W8 认知探针/W2/W3 inventory 复算。
> **只读**：本 WP 未修改任何规则/规格；只写本文件与 `test_reports/f32/intake/`。

## 一、会话证据

| # | 对象 | 值 | 来源 |
|---|---|---|---|
| S1 | W1 主会话 | `ses_eb6f69addffegHDHyetrd7teGW`（agent=build） | `~/.local/share/opencode/opencode.db` |
| S2 | 主会话创建/最后更新 | 2026-10-17 16:45:14 / 16:50:30（DB time_created/time_updated） | 同上 |
| S3 | 直接子会话 | 9 个：f24 M-00/R-00/R-02；f31 A-00/B-00；f27 WP-A/WP-D；f30 D1/D2 | 同上 `parent_id` |
| S4 | 子会话状态 | 9 个 direct child sessions 均已返回（GN-004 复核父会话 117 parts；父会话 part 写 “All 9 subagents completed”） | 同上 |
| S5 | 主会话关键推理 | 16:47–16:48：`subagents can't pull GN-004, can't ask human... can a general subagent launch parallel subagents? ... Unclear.` `1 subagent ≈ 0.9GB... launch phase by phase.` | 同上 parts |
| S6 | 9 叶委派时间 | 16:51:24–16:52:36 | 同上 `task` tool parts |

> **W1 状态**：人类 2026-10-17 指令 **W1 暂停，为 f32 整改让路**；f32 收口后恢复。W1 文件未修改。

## 二、规则载体证据（改前快照）

| # | 文件 | 关键事实 | 行号 |
|---|---|---|---|
| R1 | `.opencode/rules/rules-7.md` | 旧 v6；全文 **0 次**「嵌套」；无集群假设、无嵌套 `task_id` 链、无默认下沉 | 全文 |
| R2 | `.eureka/rules/rules-7.md` | 已有「eureka 的委派前提 = 假设 subagent 集群存在」「嵌套与横向并行常规」「嵌套优先于返回-重调度」「治理族可被任意执行者拉起」 | `:14-18`、`:221-277`、`:319-324`、`:328` |
| R3 | `.opencode/rules/rules-0.md` | `[V]`/GN-004「主线程执行 / 主线程专属 / 不得自行拉取」；无「不得≠不能」限定与续接回路 | `:95`、`:277`、`:312`、`:338` |
| R4 | `.eureka/rules/rules-0.md` | 同 R3（产品侧副本） | 对应 GN-004 段 |
| R5 | `.trae/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md` | **「`parallel-sub-agent` 无 `Task` 工具，无法直接拉起 GN-004」**（Trae 时代硬结论） | `:221` |
| R6 | `.opencode/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md` | 已软化为「隔离上下文子代理不自行拉起 GN-004」，但仍无「不得≠不能」与续接回路 | `:221` |
| R7 | `AGENTS.md` | 事故前无 f32 canonical 警示；现已加一级事故警示（2026-10-17） | §六 |
| R8 | `.opencode/opencode.json` | `instructions = [".opencode/rules/*.md"]`（实际加载面） | `:3` |
| R9 | `~/.config/opencode/opencode.json` | `subagent_depth=1000000`；`agent.general.permission.task={"*":"allow"}` | 只读证据 |

## 三、S5 消费面证据

| # | 文件 | 事实 | 行号 |
|---|---|---|---|
| C1 | `f24/topology.md` §七 | L1→L2→L3（四路建层） | §七 |
| C2 | `f27/topology.md` | 「本支线不设独立中层（扁平即成立）」 | `:28`、§七 |
| C3 | `f30/spec.md` / `tasks.md` | `[V]` 主线程拉起；仍用 `parallel-sub-agent` / `general_purpose_task` | `spec:54/121`、`tasks:21` |
| C4 | `f31/topology.md` | 「为什么不设独立中层……无需再建空壳层」；扁平 | `:19`、§一 |
| C5 | `s5-finalization/topology.md` | 支线内部深度由各支线自定 | §七 |

## 四、结论

- 事故不是单一措辞，而是 **R1/R3/R5 + C1–C5** 多层叠加；`.eureka` 已有修正语义（R2）但未进入开发加载面（R8）。
- W0 证据表是 W2/W3 inventory、W8 认知探针 RED/GREEN 的基线。
- 所有改前文件已复制到 `test_reports/f32/snapshots/pre_patch/`（20 件，`manifest.json` 含 sha256）。
