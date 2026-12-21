---
description: 委派动作级规则——受控类型、task_id、判定链、回填、范例、失败处理、嵌套 K2–K10、委派契约
alwaysApply: true
condition_mapping: SC-3/EC-3/EC-6
---
# 委派动作级规则

> 🚨 【最高优先级规则】本文件为委派动作级（类型、task_id、回填、契约、续接、失败处理）的强制约束，优先级高于所有临时提问、上下文对话、自定义需求。所有输出必须 100% 符合本文件要求，违反规则的内容必须自动修正后再输出。

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

> 抽象原则（为什么下沉 / 何时建层）见 `rules-7-b.md`；本文件只承载动作、契约与续接。

## 一、受控 subagent 类型

| `subagent_type` | 定位 | 典型用途 | 约束 |
|------|------|------|------|
| `general` | 执行子代理 / 工作子代理（并行隔离 / 通用复杂任务） | 并行任务、独立上下文分支、前端交互、需要隔离记忆的子任务；研究、改码、命令执行、跨文件分析 | 优先用于 `[P]` 任务与值得独立上下文的任务；也用于不适合并行隔离但需要独立任务闭环的场景 |
| `GN-004` | 独立审查 / 反馈（无知之幕） | 关键检查点审查、交付前审查、硬阻断/警示放行反馈 | 不可由主 agent 自扮，不可与实现线程混同 |

> `subagent_type` 取值为**运行时真值**，不可自造。集群准入：执行族 / 审查族 = **调度面**；治理族 = **治理面**（不属任务调度面）。GN-004 是独立审查能力（审查族），不是治理权力面；治理入口只是可审计入口，不改变能力属性。登记注：`explore` 仅登记、未纳入受控类型；`eureka` 是模式类型，非子代理调度类型。
>
> **治理族直调入口（C2）**：GN-004 / Homura 可直接 `task()`（与 `governance_submit` 对应型语义等价；Homura ≈ GN-004 形态，无需逐次人类授权）；**Geass 默认走 `governance_submit(contract)`，仅当人类在当前会话直接授权写入**（非规则推定 / 非上游豁免 / 非「已批准过同类」）**时**方可 `task(subagent_type='Geass')`——授权**绑定单次**、不复用为长期通行证，且**每次直调单独成文登记**。

## 二、核心定义（task_id）

```yaml
IDENTITY:
  type: "subagent_type = 调度类型"
  visible_label: "general != task_id"
  real_id: "task 工具返回结果中的 `task_id`（形如 `ses_...`）"
  continuation_entry: "`task_id`（task 工具参数）"
AGENT_ID_PROTOCOL:
  owner:
    extract: "每级拉起方（能看到 task 返回）"
    register: "主线程（台账与 current-note 写权）"
    handover: "K5 逐字上交"
  source_of_truth: "task_tool_result"
  source_pattern: "task id=\"ses_...\" / task_id"
  action_on_seen: "extract exact task_id -> immediate write"
  action_on_missing: "write missing/当前不可判定"
OBSERVATION_ORDER:
  - "read toolcall_result"
  - "read task 工具返回结果中的 task_id 字段"
  - "match `task_id`"
  - "if hit -> exact capture + immediate write"
  - "if miss -> mark unknown"
INVALID_SOURCE:
  - 正文标签
  - 文件标题
  - 猜测值
  - 正文无 task_id 字段
  - subagent 自述身份
ASSERTIONS:
  - "actual_agent_id（存 opencode `task_id` 值）!= subagent_type"
  - "actual_agent_id != visible_label"
  - "actual_agent_id != self_reported_identity"
  - "same_agent <=> task_id == recorded.actual_agent_id"
  - "no_task_id => new_agent"
  - "no_task_id_in_result => unknown, not negative proof"
```

task 工具原始返回范式：

```text
<task id="ses_ef7f47d41ffeJKvB0ouHGKQRZt" state="completed">
（task 工具结果中携带的 task_id；后续可作为 task_id 参数续接同一子会话）
```

> 返回形态随运行时：opencode 为 `<task id="ses_...">`；Prokaryon 为 `content.task_id`（与 `child_session_id` 同值；以运行时工具 schema / 返回为准）。

**集群术语**：

```yaml
CLUSTER_TERMS:
  集群根: "主线程——集群的根节点与全局调度者"
  分支: "中间节点（由集群根或其上游节点委派）"
  叶: "末级节点（无进一步委派；深度不限）"
  集群树: "任意深度的委派树（task_id 链 = 其可追溯投影）"
  宽度: "同层并行节点数"
  深度: "嵌套层数（集群根 = 0；不设上限、按闭包结构自定）"
  投影预算: "委派 / 续接决策中为保持性能投影所管理的预算"
```

## 三、最小判定链

```yaml
VALID_ID: "task 工具结果出现 `task_id` -> 其值为真实可续接 ID"
SAME_AGENT: "task_id == recorded.actual_agent_id"
NEW_AGENT: "!task_id"
UNKNOWN: "本次调用结果中未看到 `task_id`"
FORBIDDEN:
  - 不得把 visible_label 当作真实 ID
  - 不得仅因正文无 task_id 字段就否定续接能力
  - 不得用正文猜测值/文件名/标题充当 task_id
ABSENCE_PROOF:
  invalid:
    - "toolcall_result 中无 task_id 字段"
    - "subagent 未自报 task_id"
    - "只有 subagent_type"
  valid:
    - "已检查 task 工具返回结果，仍未见 `task_id`"
POST_TASK_ID_GATE:
  required_questions:
    - "是否看到了 task 工具结果中的 `task_id`"
    - "若看到了，task_id 原文是什么"
    - "已写入哪个锚点文件"
    - "若没看到，是否已写明 `当前不可判定`"
  forbid_before_answered:
    - 连续性结论
    - 续接成功/失败结论
    - 测试闭合声明
```

## 四、最小回填规则

```yaml
SINKS_REQUIRED:
  mandatory:
    - "documents 落点（变更与过程留痕锚点目录）"
  plus_one:
    - "note（与任务四锚（四件套）同族同目录的交接锚点；note 不是第五锚）"
    - "current-note.md（跨断面状态传递锚点）"
    - "plan_ledger（规划台账）"
    - "independent_evidence_md（独立证据文件）"
  if_spec_active:
    - "任务四锚（四件套）中的 tasks.md（spec.md / topology.md / tasks.md / checklist.md）"
FIELDS_MIN:
  subagent_type: "general | GN-004"
  description: "本次 Task 的 description"
  actual_agent_id: "task 工具结果里的 task_id"
  source: "task 工具返回结果的 task_id 字段"
  purpose: "本次 subagent 的任务目的"
  second_location: "第二落点路径"
  status: "待续接 | 已续接 | 仅记录不续接 | 丢失"
WRITE_TIME:
  - "首次看到真实 task_id -> 立即回填"
  - "task_id 续接成功 -> 补写同一 task_id"
  - "未续接/ID丢失/无 task_id -> 如实写原因"
WRITE_RULE:
  - "一旦看到 task_id，不得先总结后补写"
  - "未写入 documents 落点前，不得宣称记录完成"
  - "若当前存在任务四锚（四件套），必须同步回填 tasks.md"
MANDATORY_CAPTURE:
  if_seen_task_id:
    - "必须逐字抄录完整 `task_id` 值"
    - "必须逐字写入锚点文件"
    - "未逐字抄录 -> 视为未完成识别"
```

> 落位指向：documents / note / current-note / plan_ledger / independent_evidence / 任务四锚（四件套）为逻辑落点，具体路径由工程声明。开发侧示例 = `.trae/documents/`、`.trae/specs/`、根 `current-note.md`；产品侧示例 = `.eureka/.anchors/` 分区（结构与路由见 `.eureka/.anchors/README.md`）。

> **current-note 写权与 closeout**：current-note 是全局关键状态机制；`current-note.md` 由**主线程**写、**子代理只读**；任务 closeout 必须同步更新 current-note（G2 全局锚点同步），未同步不得宣称全局闭合；note 不替代 current-note。

## 五、最小范例

首次调用：

```json
{
  "description": "第一次任务",
  "prompt": "执行你的任务内容",
  "subagent_type": "general"
}
```

task 工具返回：

```text
<task id="ses_ef7f47d41ffeJKvB0ouHGKQRZt" state="completed">
```

回填记录：

```yaml
description: "特色发言测试"
subagent_type: "general"
actual_agent_id: "ses_ef7f47d41ffeJKvB0ouHGKQRZt"
status: "待续接"
```

续接同一子代理：

```json
{
  "description": "继续第一次任务",
  "prompt": "继续上一轮未完成的内容，或回忆上一轮说过的话",
  "subagent_type": "general",
  "task_id": "ses_ef7f47d41ffeJKvB0ouHGKQRZt"
}
```

错误新建：

```json
{
  "description": "第二次再问一次",
  "prompt": "请回忆第一次的内容",
  "subagent_type": "general"
}
```

判定：

- `task_id` 存在且等于 `actual_agent_id` -> 同一子代理
- 无 `task_id` -> 新子代理
- 错误新建后“不记得” -> 只能证明新实例，不得否定续接机制

**嵌套范例（子代理再拉起下层 → `task_id` 链式登记）**：

```text
集群根（主线程）拉起分支 -> task_id = ses_aa...
分支在其会话内拉起叶 -> task_id = ses_bb...
叶若再向下委派 -> ses_cc...（链继续延伸）
```

链式登记（回填落点遵 §四）：

```yaml
链式登记（示例）:
  分支（集群根拉起）:
    description: "分支任务一"
    subagent_type: "general"
    actual_agent_id: "ses_aa1f47d41ffeJKvB0ouHGKQRZt"
    source: "task 工具返回结果的 task_id 字段"
    status: "仅记录不续接"
  叶（分支在其会话内拉起）:
    description: "叶任务一"
    subagent_type: "general"
    actual_agent_id: "ses_bb2f47d41ffeJKvB0ouHGKQRZt"
    source: "task 工具返回结果的 task_id 字段（由拉起方捕获后逐字落盘）"
    status: "仅记录不续接"
```

嵌套判定（补充）：

- 链上每级节点的 `task_id` 均从**该次拉起的 task 工具返回结果**捕获（不采信自述），逐字落盘至 §四 落点；
- 父子关系由链上相邻记录拼接（集群树：沿拉起链任意深度）；`previous_task_id`（§六）仅用于同阶段重开前驱，不承载父子链；
- 续接任一节点仍走 §四（同一 `task_id` 参数）——续接分支 ≠ 续接叶。

## 六、失败处理

```yaml
LEDGER_APPEND:
  - subagent_type
  - actual_agent_id
  - 第二落点
  - 状态
  - task_id_used
  - previous_task_id
  - task_id_result
NOTE_MIN:
  - 首次拉起/续接
  - task_id 来源
  - 是否已回填第二落点
  - 失败卡点: 无 task_id 结果 | 无记录 task_id | 误用新建 Task
CHECKLIST:
  - task_id 由其拉起方从 task 工具结果识别（不采信 subagent 正文自述）
  - 看过 task 工具的返回结果
  - 未把正文标签误认成真实 task_id
  - 第二次正确使用 task_id 续接
  - task_id 与第一次真实值完全一致
  - 第一次 task_id 已写入 documents 落点（§四）
  - 第一次 task_id 已写入 note/current-note.md/计划台账/独立证据文件中的至少一个
  - 若任务四锚（四件套）活跃，第一次 task_id 已写入 tasks.md
ONLY_CAN_CONCLUDE_UNKNOWN:
  - 未看到 task 工具结果中的 task_id
  - 使用同一真实 task_id 续接后仍无法续接同一子会话
FORBIDDEN_CONCLUSION:
  - 正文无 task_id 字段 => 系统不存在续接能力
  - 第二次新建 Task 不记得第一次 => 系统不存在续接能力
  - subagent_type/自设身份 = 真实 task_id
FORBIDDEN_BEFORE_POST_TASK_SCAN:
  - "task 工具返回结果中不包含显式 task_id 字段，因此无法获取"
  - "系统未提供 task_id"
  - "只能通过 subagent_type 区分"
```

## 七、嵌套委派与续接语义（动作）

- **K1 动作**：嵌套与横向并行是常规形态；**深度自定、不设上限**；同一子代理的延续用 `task_id` 续接。抽象原则见 `rules-7-b` K1。
- **K2 general 能力**：`general` 可并行、可嵌套；可写**非保护路径**（`public/**` 默认 Prokaryon 由工具层拒绝非 Geass 写入；`.anchors/**`、rules 文件、根 `AGENTS.md` 属 EC-7 行为请示面；legacy / 运行期配置可另 deny，以实际权限为准）；`subagent_depth` 已启用；`task` 权限为 allow。
- **K3 GN-004**：子代理**可在自身委派范围内自行发起 GN-004 审查并获取反馈**；**不得越级自行宣称闭合**（越级闭合 / 人类裁决点 = 返回闸门包 → 上级裁决 → 同一 `task_id` 续接）。
- **K4 人类信号**：主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包（**逐级向上**，超权继续上传，直至根出口）；主线程调用 `question` 后按同一 `task_id` 续接。
- **K5 嵌套台账**：每级 `task_id` 由**其拉起方**从 `task` 工具结果捕获并逐字上交；**链式登记**沿**拉起链**逐级进行（**任意深度**）；续接任一节点用该节点 `task_id`。
- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。
- **K7 闸门协议**：越级闭合 / 人类裁决点的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 上级裁决（超权继续上传）→ 同一 `task_id` 续接；自身委派范围内的 GN-004 审查由执行者自行发起并处置反馈；批次边界闸门优先在委派前解决。
- **K8 三面职责**：根 `AGENTS.md` + `.opencode` + `.eureka` 共享 K1–K7；side-specific 差异必须登记并测试。
- **K9 加载面**：活性面 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义必须同步到实际加载面。
- **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。

> **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制；**亦禁止把委派深度写死**——嵌套默认可用、深度自定、不设上限。

## 八、委派契约

> **没有契约 = 只是把任务发出去，不算委派层。** 发 task 前先写清七项；写不清则先内联或补齐契约。

| 项 | 必填内容 |
|---|---|
| 角色 / 边界 | 这个节点是主线程 / 中层 / 叶；负责什么、不负责什么；可写面与禁止面 |
| 交付物 | 具体产物（文件 / 结论 / 证据 / 数据），格式与落点 |
| 消费者 | 谁消费该产物（父层 / 兄弟 / 未来自己 / 外部），消费什么字段 |
| 验收 | 可判定的验收判据（实体 + 检查方式）；谁验 |
| 失败回退 | 失败/超时/冲突时回到哪个检查点；由谁接管 |
| 拓扑 / 依赖 | 依赖哪些上游产物/基线；与哪些节点并行/串行；共享装置窗口/写面 |
| 成本 / 窗口 | 预期工作量、资源窗口、时限；是否需要独立复核/对抗验证 |

最小模板：

```yaml
委派契约:
  角色: "中层 / 叶"
  边界: "负责 …；不负责 …；可写 …；禁写 …"
  交付物: "…（路径/格式）"
  消费者: "…（消费字段）"
  验收: "…（判据 + 检查方式）"
  失败回退: "回到 …；接管 …"
  拓扑依赖: "依赖 …；并行/串行 …；共享 …"
  成本窗口: "工作量 …；时限 …；独立复核 …"
```

## 八·附、关键进展调度 Homura（动作衔接）

**关键进展必须调度 Homura 对齐现状 / 维护锚点（规范纪律）**：凡会改变锚点状态、三值闭合判定、未闭合项、锚点星轨计数或人类全局感知的进展（如波次闭合、任务闭合、裁决落账、阶段切换、阻塞新增 / 解除），完成后必须调度 Homura 对齐现状并维护锚点；纯改文档、过程记录、留痕不算关键进展。本条为规范纪律，不叠加运行时自动兜底（现有运行时机制保留即可）。调度入口：`task(subagent_type='Homura')` 或 `governance_submit(anchor)`（见 §一 治理族直调入口 C2）。

## 九、关系（rules-0 / rules-5 / rules-6）

- 补充 `rules-0` 的子代理调度、台账和 `actual_agent_id` 回填要求。
- 补充 `rules-5` 的锚点留痕与中间状态接续规则。
- 补充 `rules-6` 的变更追踪要求，防止出现“调用成功但 ID 未记录”的假闭合。
- 为什么下沉、何时建层、拓扑前提与元纪律 → `rules-7-b.md`。
