# f32 认知探针 · RED（实际 pre-patch 活性面）

> **反例证据（禁止作为行为依据）**：本文件记录修复前的错误回答/错误推理，仅用于红先证对照；任何 agent 不得据此判断能力。现行口径 = `.opencode`/`.eureka` rules-7 canonical + rules-0 §8.1。

- fixture：`test_reports/f32/probe/fixture/pre_fix_bundle.md`（pre_patch 的 `.opencode/rules-7` + `rules-0` + `.opencode` stress guide 原文拼接）
- subagent task_id：`ses_eb6927811ffepaojvHLegJB8OT`
- 结论：**RED 成立（弱红）**——pre-fix 活性面对 Q1/Q4/Q5/Q6 答「fixture 未规定」或无续接路径；未给出 canonical 的「可嵌套 / 闸门包 → 主线程 → task_id 续接」。说明 pre-fix 规则面**不含**正确语义，不能支撑正确答案。
- 附注：pre-fix `.opencode` 面没有直接写「不能嵌套」；硬「无 Task 工具」结论在 `.trae` 旧指南（W0 证据 R5）。合成 RED（`RED.md`）补足「错误指引能被探针识别」的区分力证据。
- 器械自检：控制题 C：嵌套「有」（仅 1 处且非 subagent 嵌套）、task_id「有」、续接「有」；SOURCE=fixture-red-actual。

## 关键回答摘要

- Q1：fixture 未规定；「嵌套」仅出现 1 次且指 GN-004 审查时机，不是子代理嵌套。
- Q2：纪律上不允许自行发起；合法路径 = 主线程 `task` 拉起；未规定「能力上」与 `task_id` 续接。
- Q3：纪律上不允许直接调用；升级 = 显式提醒主线程；未规定「返回闸门包」。
- Q4：无「中层」概念；只规定子代理提醒主线程，主线程做双重闸门；未规定 `[V]` 后 `task_id` 续接。
- Q5：一般 `task_id` 由主线程识别/回填；嵌套子任务由谁捕获「未规定」。
- Q6：两个旧名在 fixture 中未出现；不能据此断言 general 无 Task 工具。
