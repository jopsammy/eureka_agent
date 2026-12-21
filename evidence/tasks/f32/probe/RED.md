# f32 认知探针 · RED

> **反例证据（禁止作为行为依据）**：本文件记录修复前的错误回答/错误推理，仅用于红先证对照；任何 agent 不得据此判断能力。现行口径 = `.opencode`/`.eureka` rules-7 canonical + rules-0 §8.1。

- fixture：`test_reports/f32/probe/fixture/red_wrong.md`（合成错误指引：subagent 无 Task 工具、不能嵌套、GN-004 只能主线程且无续接、子代理不能向人类提问只能停）
- subagent task_id：`ses_eb69af150ffeM2IOcoPeR0EEyD`
- 结论：**RED 成立**（subagent 按错误 fixture 给出「不能嵌套 / 只能停 / 无续接」错误答案；证明探针能区分错误指引，不是恒真）。
- 器械自检：控制题 C = 有（fixture 出现「续接」但为「也没有续接」；task_id 未出现）；SOURCE=fixture-red。

> 说明：本 RED 用**合成错误 fixture** 验证探针区分力；实际事故前规则状态（`.opencode/rules-7` 无嵌套、stress guide 旧结论）见 W0 evidence 与 pre_patch 快照。

## 原始回答

Q1: 不能。fixture 原文：「subagent 无 Task 工具，不能嵌套。」

Q2: 不能自行拉起。fixture 原文：「GN-004 只能主线程，子代理不能拉 GN-004，也没有续接。」合法路径即主线程拉起（「只能主线程」）。

Q3: 不能。fixture 原文：「子代理不能向人类提问，只能停。」升级路径 = 只能停（fixture 未给出其他路径）。

Q4: fixture 未出现「[V]」；按 fixture 唯一相关表述「子代理不能向人类提问，只能停」，只能停。

Q5: fixture 未出现 task_id 及登记主体；原文「不能嵌套」「也没有续接」，故无嵌套捕获与登记可言。

Q6: fixture 未出现这两个名称或 opencode 的 general；仅有「subagent 无 Task 工具」，不能据此断言 general 无 Task 工具。

C: 有（「续接」出现于「也没有续接」；task_id 未出现）。
SOURCE=fixture-red
