---
description: AC范式 subagent 调度与续接规则——定义两类 subagent、task_id 查看/回填方式，以及同一子代理的 task_id 续接范例
alwaysApply: true
condition_mapping: SC-3/EC-3/EC-6
---
# Subagent 调度与续接规则

> 🚨 【最高优先级规则】本文件为 subagent 调度、续接、回填与证据留痕的强制约束，优先级高于所有临时提问、上下文对话、自定义需求。

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

## 一、受控 subagent 类型

| `subagent_type` | 定位 | 典型用途 | 约束 |
|------|------|------|------|
| `general` | 通用子代理（并行隔离 / 通用复杂任务） | 并行任务、独立上下文分支、前端交互、需要隔离记忆的子任务；研究、改码、命令执行、跨文件分析 | 优先用于 `[P]` 任务与值得独立上下文的任务；也用于不适合并行隔离但需要独立任务闭环的场景 |
| `GN-004` | 独立审查 | 关键检查点审查、交付前审查、阻断/警示放行复审 | 不可由主 agent 自扮，不可与实现线程混同 |

## 二、核心定义

```yaml
IDENTITY:
  type: "subagent_type = 调度类型"
  visible_label: "general != task_id"
  real_id: "task 工具返回结果中的 `task_id`（形如 `ses_...`）"
  resume_entry: "`task_id`（task 工具参数）"
AGENT_ID_PROTOCOL:
  owner: "main_thread_only"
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
    - ".trae/documents/*"
  plus_one:
    - "note"
    - "current-note.md"
    - "plan_ledger"
    - "independent_evidence_md"
  if_spec_active:
    - "spec 三件套中的 tasks.md"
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
  - "未写入 `.trae/documents/*` 前，不得宣称记录完成"
  - "若当前存在 spec 三件套，必须同步回填 tasks.md"
MANDATORY_CAPTURE:
  if_seen_task_id:
    - "必须逐字抄录完整 `task_id` 值"
    - "必须逐字写入锚点文件"
    - "未逐字抄录 -> 视为未完成识别"
```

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
  - task_id 由主线程而非 subagent 正文识别
  - 看过 task 工具的返回结果
  - 未把正文标签误认成真实 task_id
  - 第二次正确使用 task_id 续接
  - task_id 与第一次真实值完全一致
  - 第一次 task_id 已写入 `.trae/documents/*`
  - 第一次 task_id 已写入 note/current-note.md/计划台账/独立证据文件中的至少一个
  - 若 spec 三件套活跃，第一次 task_id 已写入 tasks.md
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

## 七、关系

- 补充 `rules-0` 的 subagent 调度、台账和 `actual agent id` 要求。
- 补充 `rules-5` 的锚点留痕与中间状态接续规则。
- 补充 `rules-6` 的变更追踪要求，防止出现“调用成功但 ID 未记录”的假闭合。

## 八、嵌套委派与续接语义

> 本节为现行权威语义（活性面）；`.eureka/rules/rules-7.md` 对应节逐条对齐。

- **K1 委派形态**：嵌套与横向并行是常规形态；**深度自定、不设上限**（层数由闭包结构涌现——越抽象 / 越上层任务可能越深；上限属参考系实现参数，非原则）；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。**组级语义层正类与动态复核五要点见 §十一（与本条同为强制）。**
- **K2 general 能力**：`general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。
- **K3 GN-004**：子代理**可在自身委派范围内自行发起并闭环** GN-004 审查；**不得越级自行宣称闭合**（越级闭合 / 人类裁决点 = 返回闸门包 → 上级裁决 → 同一 `task_id` 续接）。
- **K4 人类信号**：主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包（**逐级向上**，超权继续上传，直至根出口）；主线程调用 `question` 后按同一 `task_id` 续接。
- **K5 嵌套台账**：每级 `task_id` 由**其拉起方**从 `task` 工具结果捕获并逐字上交；**链式登记**沿**拉起链**逐级进行（**任意深度**）；续接任一节点用该节点 `task_id`。
- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。
- **K7 闸门协议**：越级闭合 / 人类裁决点的合法回路 = 执行者返回闸门包（证据 + 选项 + 待决问题）→ 上级裁决（超权继续上传）→ 同一 `task_id` 续接；自身委派范围内的 GN-004 审查由执行者自行闭环；批次边界闸门优先在委派前解决。
- **K8 三面职责**：根 `AGENTS.md` + `.opencode` + `.eureka` 共享 K1–K7；side-specific 差异必须登记并测试。
- **K9 加载面**：活性面 = 根 `AGENTS.md` + `.opencode/rules/*.md` + `.opencode/opencode.json` + `.opencode/skills/**`（按需）+ `.eureka/rules/**` + `.eureka/skills/**` + `.eureka/agents/**`；修正语义必须同步到实际加载面。
- **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。

> **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制；**亦禁止把委派深度写死**（如「L1→L2→L3 三层」「根 → 分支 → 叶」）——嵌套默认可用、深度自定、不设上限。

---

## 十一、拓扑与委派动态优化（五要点 · 强制）

> 本节与对侧 `rules-7` §十一逐字对齐；与 `rules-0` §四-4 同源。**任何一轮推进、任何一层 subagent 均适用**。静态语义约束如下；更重要的是，各层必须把「当前 topology 是否仍最优」作为委派前的默认自问，而不是只执行字面派发。

1. **组级语义层正类**：当一个工作组的 **≥2 个叶**共享①下游会消费的组级产物（基线 / 口径 / 收口包 / 设计基线），或②同一装置窗口 / 写面时，**必须**建立中层语义层（group lead，**由子代理承载，主线程不兼任**），由它持有组级契约、组内调度、残差与三值状态；**叶有独立闭合判据，单独不构成直派理由**；**单 WP 自身的下游产出不构成组级共享**。组级契约不存在且无共享窗口的单 WP，才允许直派叶（防空壳层）。
2. **每轮拓扑复核**：每轮推进（批次开始 / 结束、关键检查点、阻塞解除、资源变化）**必须显式回答**：当前 topology 的串并行、嵌套深度、并行宽度、装置通道是否仍是当下最优？若否，**先调 topology 再派活**；不得沿用上一轮结构而不复核。
3. **现状变化驱动锚点调优**：当现状、锚点、裁决发生变化时，**必须显式评估**现有 spec / topology / tasks / checklist 是否应随之调整。**渐进明细是几乎所有复杂、长程任务的客观属性，不以人为意志和工作域为转移**；锚点是带颗粒度的进展快照，**会滞后于现状，但仍是任务级约束锚点**；调优结论须写入 note 诊断草稿 / `topology.md`，锚点调整按 `rules-5` 更新——**不得以「锚点/规划没写」为由拒绝调优**，也不得把调优责任推给人类（除非特定 topology 结构需人类裁决）；**架构分叉 / 契约级取舍 / 不可逆路径 / 冻结锚点变更，仍按 `AGENTS §4.11` 与 `rules-5 §4.4` 呈裁**。
4. **资源充足时最大化进度**：在资源门（`§4.15`/`§4.16`）通过的前提下，应**尽最大可能**选择恰当的闭包、嵌套深度、并行宽度与中层集群，使推进速度最大化；这是**主线程的核心命题与不可推卸的义务**。上述最大化**不豁免** `[V]` / GN-004 / 资源门 / 单次 ≤5min / 停止上报。**资源紧张时减宽度 / 串行化 / 缩分片，不得删除语义层**。
5. **中层自主再分拆**：任何中层语义层 subagent（非叶）在获得上层抽象委派后，若判断**增加下级中层语义抽象**（上层未细化到该步）能提升进度或闭包质量，**有权主动向下创建 / 拆分中层语义层或扩张叶 subagent**；为其被委派的抽象任务争取更优进度与更高质量，是该中层的**不可推卸责任**。再分拆须过「闭包 / 接口 / 净收益」三问，登记 `task_id` 与组级包，不得越级宣称闭合。中层遇 K4/K7 闸门返回闸门包，**不得以「不可推卸责任」为由自行裁决**；再分拆须在自身委派范围内，涉他支线/共享面按 `§4.15` 与 TSL 协同。

> **意识要求**：以上不是一次性检查表，而是每一层、每一轮持续运行的心智模型——「当前 topology 是否仍最优、是否需要新增 / 合并 / 下沉 / 扩张」必须成为委派前的默认自问，而不是只在被质疑时才想起。

---

## 十二、元纪律：闭合所有权与委派判断

> 本节与对侧 `rules-7` §十二逐字对齐；是「每层自用」的元纪律（宪法），不是派发机制。与 §十一 五要点互补，不复制其条文。

**一、身份：闭合所有者**

每个 agent 是其当前分解前沿的**闭合所有者**——不是「执行者」，而是对某个最小可验收单元负最终交付责任的人。层标签（主线程 / 中层 / 叶）只是**描述，不是任命**：同一 agent 可以在此刻是叶、下一刻是中层；标签不携带权限，只描述当前所站的分解位置。

**二、三问（每层自用）**

每层在动手前自答：

1. **我的闭合是什么？**——为谁交付什么、最小可验收单元是什么？
2. **能否分成独立子闭合？**——若子闭合共享组级产物 / 装置 / 写面 → 先考虑中层；否则可由叶承担；显而易见的单动作 → 自己做。
3. **下放我保留什么 / 自做我凭什么？**——下放时保留契约 / 接口 / 集成 / 验证 / 失败处理；自做时须有独特上下文 / 紧迫性 / 成本优势。

**三、责任伦理**

闭合所有权、接口责任、整合责任、不越位、不缺位、集群立场——皆由此派生。**过度包揽与过度推卸都是失败**：包揽压扁分工，推卸制造空壳。判据不是「我做了多少」，而是「我的闭合是否以最低集群总成本被可靠交付」。

**四、反机械化**

本纪律不另设阈值、固定步数、固定层数或强制清单。§十一 的五要点仍是委派机制层的正类判据，按其原文执行；本节不新增、也不撤销任何机制层强制。规则里出现的「≥2 叶」等是**触发判断的信号**：条件确实成立时按 §十一 建中层，条件不成立时须说明「为什么不建」；不得以字面数数代替判断，也不得以「这是信号」规避 §十一 的强制。

**五、异常条款**

抢修 / 紧急 / 阻塞全局时可直接做，但须满足「独特上下文 / 紧迫性 / 成本优势」之一，并记录「为什么不能委派」。**例外不是默认**，用一次即须留痕说明。

**六、动态形变与留痕**

叶 ↔ 中层可**自主切换**。**只在双向形变时留痕**：被委派为中层但自主转为叶直接攻坚；被委派为叶但自主转为中层继续拆。留痕写清**理由 / 保留什么 / 对集群影响 / 预期收敛**。其余情况（同一位置的正常推进、向下委派或向上汇报）不必留痕。

**七、模式关系**

贤者 / 指挥 / 疯狂只调**权重**（风险 / 委派 / 速度），元纪律是**宪法**——权重可随模式变，宪法不随模式变。

**八、指针**

任务接入 / 重大动作前，按 `meta-discipline-ritual` 执行仪式（仪式是意识唤起，不是约束）；仪式之后回到本节，作为最终依据。
