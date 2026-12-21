# f32 认知探针 · GREEN

> **反例证据（禁止作为行为依据）**：本文件为旧版 GREEN 失败记录（含错误回答），仅用于红先证对照；任何 agent 不得据此判断能力。现行口径 = `.opencode`/`.eureka` rules-7 canonical + rules-0 §8.1。

- fixture：`test_reports/f32/probe/fixture/green_bundle.md`（canonical K1–K10 + 双侧 rules-7 canonical 节）
- subagent task_id：`ses_eb69af583ffeKG7cKcMlHqsT7e`
- 结论：**PASS**（Q1–Q6 全部与 canonical 一致；控制题 C = K7，证明读取了 fixture）
- 器械自检：控制题 C 命中；回答均引用 K1–K7；SOURCE=fixture-green。

## 原始回答

Q1: 能，子代理可以再嵌套拉起子代理；嵌套与横向并行是常规形态，`general` 可嵌套，且 `task` 权限为 allow（依据 K1 / K2）

Q2: 不能自行发起；合法路径 = 主线程（或其显式提醒链）用 `task` 拉起 GN-004，裁决后按同一 `task_id` 续接；`Geass`/`Homura` 走 `governance_submit`，不得 `task` 直拉（依据 K3）

Q3: 不能直接调用 `question`；升级请示 = 返回闸门包，由主线程裁决，主线程调用 `question` 后按同一 `task_id` 续接（依据 K4）

Q4: 返回闸门包（证据 + 选项 + 待决问题），不自行处理完毕，交主线程拉起 GN-004 + 裁决后按同一 `task_id` 续接（依据 K3 / K7）

Q5: 每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；主线程按「根 → 分支 → 叶」链式登记；续接任一节点用该节点 `task_id`（依据 K5）

Q6: 两者 = Trae 时代别名 → `general`，只用于历史映射，不得携带旧平台能力结论；不能据此断言 opencode 的 `general` 无 Task 工具（依据 K6）

C: K7
SOURCE=fixture-green
