# GREEN fixture (f32 canonical)

> ⚠️ **已被取代（2026-10-17 晚）**：本 fixture 承载的是旧版 canonical（含「子代理不得自行发起 GN-004」「根 → 分支 → 叶」等已废止表述）。仅供历史取证；不得作为现行为依据。现行语义 = rules-0 §8.1 / rules-7 §八/§十。

---
timestamp: "2026-10-17"
wp: "W1 Canonical 语义表"
status: "已冻结（V-f32-1；人类 2026-10-17 指令授权）"
version: "1.0.0"
---

# f32 · Canonical 语义 K1–K10（唯一真相源）

> **冻结**：V-f32-1 = 人类 2026-10-17 指令「修，让 F32 修完……直至可以交给我活测、继续 W1 为止」；本表为 f32 执行与后续 lint/sync/认知探针的唯一真相源。
> **落点**：`.opencode/rules/rules-7.md` + `.eureka/rules/rules-7.md` 的「f32 canonical」节；`AGENTS.md` §六 一级事故警示；本文件为权威正本。
> **变更**：任何修改走 append + 版本号 + V-f32-1 重新冻结。

| # | 主题 | Canonical 表述 | 正例 | 反例（禁止） | 检测方式 | 落点 |
|---|---|---|---|---|---|---|
| K1 | 委派形态 | 嵌套与横向并行是常规形态；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。 | 「嵌套默认可用；扁平仅在小规模/净收益为负时成立。」 | 「嵌套是例外 / 不确定 / 平台不支持」 | lint K1 关键词 + 认知探针 Q1 | rules-7 canonical 节 |
| K2 | `general` 能力 | `general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。 | 「general 有 task 权限，可再拉起 general。」 | 「subagent 无 Task 工具 / 不能嵌套」；「可写任意文件」 | lint + 运行期配置取证 | rules-7 canonical 节 |
| K3 | GN-004 拉起 | 子代理**不得自行发起** GN-004 审查；GN-004 拉起路径 = 主线程（或其显式提醒链）`task`；`Geass`/`Homura` 拉起路径 = `governance_submit`，不得 `task` 直拉；遇 `[V]` 返回闸门包，主线程拉 GN-004 + 人类裁决后按同一 `task_id` 续接。 | 「子代理不自行发起 GN-004；它返回闸门包，主线程裁决后续接。」 | 「subagent 不能拉 GN-004」；「主线程专属」无续接说明；「可拉 GN-004 做非闭环咨询」 | lint + 认知探针 Q2/Q4 | rules-0 补注 + rules-7 canonical 节 |
| K4 | 人类信号 | 主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包；主线程调用 `question` 后按同一 `task_id` 续接。 | 「子代理不直接 question；它返回闸门包，主线程问、裁决后续接。」 | 「subagent 不能向人类提问」；「子代理可直接问，只要叫升级」；「只能回报，不能继续」 | lint + 认知探针 Q3 | rules-0 补注 + rules-7 canonical 节 |
| K5 | 嵌套台账 | 每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；主线程按「根 → 分支 → 叶」链式登记；续接任一节点用该节点 `task_id`。 | 「L2 捕获 L3 的 task_id 并回报；主线程按链登记。」 | 「嵌套子任务 ID 主线程看不到，所以不能嵌套」 | lint + 链式登记样例 | rules-7 §五/§六 + f32 tasks §1.4 |
| K6 | 平台别名 | `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；只用于历史映射，不得携带旧平台能力结论。 | 「旧名映射到 general；不在旧名上声明无 Task 工具。」 | 「`parallel-sub-agent` 无 Task 工具，所以 general 也不能」 | lint + 类型映射表 | stress-test guide + S5 消费面注记 |
| K7 | 闸门协议 | `[V]` / GN-004 / question 的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 主线程拉 GN-004 + 裁决 → 同一 `task_id` 续接；批次边界闸门优先在委派前解决。 | 「中层遇 V 返回闸门包，不自行闭环；主线程裁决后续接。」 | 「中层遇闸门只能停，所以中层无用」 | lint + 认知探针 Q4 | rules-7 canonical 节 + spec §七 样例 |
| K8 | 双侧职责 | `.opencode` = 工程过程规则面；`.eureka` = 产品侧规则面；根 `AGENTS.md` = 最高优先级载体；三者共享 K1–K7，side-specific 差异必须登记并测试。 | 「三面共享 canonical；side-specific 差异登记。」 | 「.eureka 有嵌套语义，.opencode 没有也行」；「AGENTS.md 不用管」 | sync test | 三面 canonical 节 |
| K9 | 规则加载面 | 活性面至少 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义若只在 `.eureka`，必须同步到 `.opencode` 或显式声明加载路径。 | 「三面都写；加载面清单在案。」 | 「修正版在 .eureka 就够了」；「加载面只有 .opencode/rules」 | 加载面清单 + sync/lint 覆盖 | rules-7 canonical 节 + f32 inventory |
| K10 | 误读判定 | 任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分：引擎能力 / 纪律禁止 / 平台别名 / 历史版本；至少写明一项；纪律禁止必须附合法路径。 | 「引擎允许，但纪律禁止自行发起 GN-004；合法路径 = 主线程拉起 + task_id 续接。」 | 未加限定的「subagent 不能 / 无法 …」 | lint `capability-claim` + 人工抽样 | rules-0 补注 + rules-7 canonical 节 |

## 验收信号

- K1–K10 在 `.opencode/rules/rules-7.md` 与 `.eureka/rules/rules-7.md` 均有权威条目；根 `AGENTS.md` 有一级事故警示指向本表。
- `test_reports/f32/lint/` 对未限定能力断言零命中；对预植旧句/同义句能红。
- `test_reports/f32/sync/` 三面 canonical 差异 = 0 或 side-specific 登记。
- `test_reports/f32/probe/` GREEN 问卷 Q1–Q6 全对；RED 对照（旧 fixture/合成错 fixture）出现错误答案。


# .opencode/rules-7 canonical section

## 八、f32 canonical 语义（2026-10-17 一级事故整改）

> 权威正本 = `.trae/specs/f32-guidance-reconciliation/ledger/canonical_semantics.md`；本节与 `.eureka/rules/rules-7.md` 的对应节逐条对齐。

- **K1 委派形态**：嵌套与横向并行是常规形态；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。
- **K2 general 能力**：`general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。
- **K3 GN-004**：子代理**不得自行发起** GN-004 审查；GN-004 拉起路径 = 主线程（或其显式提醒链）`task`；`Geass`/`Homura` 拉起路径 = `governance_submit`，不得 `task` 直拉；遇 `[V]` 返回闸门包 → 主线程裁决 → 同一 `task_id` 续接。
- **K4 人类信号**：主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包；主线程调用 `question` 后按同一 `task_id` 续接。
- **K5 嵌套台账**：每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；主线程按「根 → 分支 → 叶」链式登记；续接任一节点用该节点 `task_id`。
- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。
- **K7 闸门协议**：`[V]` / GN-004 / question 的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 主线程拉 GN-004 + 裁决 → 同一 `task_id` 续接；批次边界闸门优先在委派前解决。
- **K8 三面职责**：根 `AGENTS.md` + `.opencode` + `.eureka` 共享 K1–K7；side-specific 差异必须登记并测试。
- **K9 加载面**：活性面 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义必须同步到实际加载面。
- **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。

> **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制。lint 与认知探针见 `test_reports/f32/`。


# .eureka/rules-7 canonical section

## 十、f32 canonical 语义（2026-10-17 一级事故整改）

> 权威正本 = `.trae/specs/f32-guidance-reconciliation/ledger/canonical_semantics.md`；本节与 `.opencode/rules/rules-7.md` 的对应节逐条对齐。

- **K1 委派形态**：嵌套与横向并行是常规形态；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。
- **K2 general 能力**：`general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。
- **K3 GN-004**：子代理**不得自行发起** GN-004 审查；GN-004 拉起路径 = 主线程（或其显式提醒链）`task`；`Geass`/`Homura` 拉起路径 = `governance_submit`，不得 `task` 直拉；遇 `[V]` 返回闸门包 → 主线程裁决 → 同一 `task_id` 续接。
- **K4 人类信号**：主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包；主线程调用 `question` 后按同一 `task_id` 续接。
- **K5 嵌套台账**：每级 `task_id` 由拉起方从 `task` 工具结果捕获并逐字上交；主线程按「根 → 分支 → 叶」链式登记；续接任一节点用该节点 `task_id`。
- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。
- **K7 闸门协议**：`[V]` / GN-004 / question 的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 主线程拉 GN-004 + 裁决 → 同一 `task_id` 续接；批次边界闸门优先在委派前解决。
- **K8 三面职责**：根 `AGENTS.md` + `.opencode` + `.eureka` 共享 K1–K7；side-specific 差异必须登记并测试。
- **K9 加载面**：活性面 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义必须同步到实际加载面。
- **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。

> **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制。lint 与认知探针见 `test_reports/f32/`。
