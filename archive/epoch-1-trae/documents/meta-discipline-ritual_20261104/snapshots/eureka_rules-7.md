---
description: eureka subagent 集群调度与续接规则——集群假设与性能投影前提、受控类型（执行族/审查族）、task_id 续接、最优宽度深度调度
alwaysApply: true
condition_mapping: HC-3/SC-2/SC-3/EC-3/EC-6
---
# Subagent 集群调度与续接规则

> 🚨 【最高优先级规则】本文件为 subagent 集群调度、委派、续接、回填与证据留痕的强制约束，优先级高于所有临时提问、上下文对话、自定义需求。

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

## 〇、集群假设与性能投影（eureka 前提声明）

> **eureka 的委派前提 = 一开始就假设 subagent 集群存在**——根会话是集群根，局部攻坚默认下沉到子代理，嵌套与横向并行都是常规形态。委派不是例外手段（局部加速器），而是常规调度形态。

前提的三条事实依据：

1. **嵌套可用**：eureka 支持嵌套委派——深度自定、不设上限（运行期配置支持 + 深度嵌套已获裁决）；注意力预算 / 失效隔离为**调度权衡项**（见 §七-2）。
2. **并行不设固定上限**：宽度由「结构机会 × 主线程调度注意力预算 × 失效隔离 × 资源余量」动态决定，下限由资源护栏约束（见 §九 资源护栏接口）。
3. **性能投影可管理**：主线程长时序下性能投影单调累积（P = ∫₀ᵀ c(t) dt；突破最优水位 P_opt 后指令遵循 / 逻辑连贯 / 局部注意力急剧下降）；subagent 短时序 + 重置积分起点 → 回到安全水位。⇒ 委派 = 对「最优性能投影突破风险」的高质量对冲，**不只是并行加速**；压缩等 c(t) 削减不改变积分单调性，分层重置才是根治手段（见 §七-4）。

## 一、受控 subagent 类型（集群准入）

> `subagent_type` 取值为**运行时真值**，不可自造，以本表在册类型为准。集群准入语义：执行族 / 审查族 = **调度面**（集群委派与独立审查）；治理族 = **治理面**——不属任务调度面。

| `subagent_type` | 定位 | 典型用途 | 约束 |
|------|------|------|------|
| `general` | 执行子代理 / 工作子代理（并行隔离 / 通用复杂任务） | 并行任务、独立上下文分支、前端交互、需要隔离记忆的子任务；研究、改码、命令执行、跨文件分析 | **集群默认承载**——凡构成独立闭包单元的局部攻坚默认下沉（§七-1）；优先用于 `[P]` 任务与值得独立上下文的任务；也用于不适合并行隔离但需要独立任务闭环的场景 |
| `GN-004` | 独立审查（无知之幕） | 关键检查点审查、交付前审查、阻断/警示放行复审 | 不可由主 agent 自扮，不可与实现线程混同（拉起路径见 §八） |

**登记注（非受控调度）**：`explore`（内置只读探索型；**暂只登记**，未纳入受控类型）；`eureka`（模式类型——eureka 模式的载体，**非子代理调度类型**）。

## 二、核心定义（task_id 机制 · 集群术语）

```yaml
IDENTITY:
  type: "subagent_type = 调度类型"
  visible_label: "general != task_id"
  real_id: "task 工具返回结果中的 `task_id`（形如 `ses_...`）"
  continuation_entry: "`task_id`（task 工具参数）"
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

**集群术语集（eureka 集群假设配套）**：

```yaml
CLUSTER_TERMS:
  集群根: "主线程——集群的根节点与全局调度者（§七-1）"
  分支: "中间节点（由集群根或其上游节点委派）"
  叶: "末级节点（无进一步委派；深度不限）"
  集群树: "任意深度的委派树（task_id 链 = 其可追溯投影）"
  宽度: "同层并行节点数（同层并发委派数；决策见 §七-2）"
  深度: "嵌套层数（集群根 = 0；不设上限、按闭包结构自定；决策见 §七-3）"
  投影预算: "委派 / 续接决策中为保持性能投影所管理的预算（长时序根会话定期重置积分起点；见 §七-4）"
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
    - "note（与 spec 四件套同族同目录的交接锚点）"
    - "current-note.md（跨断面状态传递锚点）"
    - "plan_ledger（规划台账）"
    - "independent_evidence_md（独立证据文件）"
  if_spec_active:
    - "spec 四件套中的 tasks.md（四件套 = spec / topology / tasks / checklist）"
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
  - "若当前存在 spec 四件套，必须同步回填 tasks.md"
MANDATORY_CAPTURE:
  if_seen_task_id:
    - "必须逐字抄录完整 `task_id` 值"
    - "必须逐字写入锚点文件"
    - "未逐字抄录 -> 视为未完成识别"
```

> **落位指向（锚点集落点 · 开发侧 ↔ 产品侧）**：以上为锚点集逻辑落点（documents / note / current-note / plan_ledger / independent_evidence / spec 四件套）——**落点由工程声明**；本部署现态示例 = 开发侧 documents `.trae/documents/`、spec 四件套与同族 note `.trae/specs/`、`current-note.md` 工程根 ↔ 产品侧 `.eureka/.anchors/` 分区（`specs/<task>/`、`documents/`、`state/`、`craft/`、`.anchor-drafts/`——结构与路由见 `.eureka/.anchors/README.md`）。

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

第一步——集群根（主线程）拉起分支：

```json
{
  "description": "分支任务一",
  "prompt": "执行分支任务一；会话内如需局部攻坚，可再委派下层（嵌套）",
  "subagent_type": "general"
}
```

task 工具返回（分支节点）：

```text
<task id="ses_aa1f47d41ffeJKvB0ouHGKQRZt" state="completed">
```

第二步——分支在其会话内再拉起叶（嵌套委派）：

```json
{
  "description": "叶任务一",
  "prompt": "执行叶级攻坚（承接分支任务一的局部上下文）",
  "subagent_type": "general"
}
```

task 工具返回（叶节点）：

```text
<task id="ses_bb2f47d41ffeJKvB0ouHGKQRZt" state="completed">
```

第三步——叶若再向下委派，链继续延伸（如 `ses_cc...`）；链式登记（回填落点遵 §四）：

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

- 链上每级节点的 `task_id` 均从**该次拉起的 task 工具返回结果**捕获（来源同 §三；不采信自述），逐字落盘至 §四 落点；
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
  - 若 spec 四件套活跃，第一次 task_id 已写入 tasks.md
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

## 七、集群调度委派逻辑（最优宽度与深度 · 性能投影保持）

1. **默认下沉（根执全局）**：主线程 = 集群根 + 全局调度者（只承载全局约束、调度决策与人类信号）；凡构成独立闭包单元的局部攻坚，默认下沉为子代理/子集群（06 §6.1/§6.2：注意力浓缩 + 高质量压缩）；主线程不承载深度推理中间步骤。不下沉须有理由（瞬时单步/纯胶水）。
2. **最优宽度**：按依赖图/独立集求结构宽度，再以「主线程调度注意力预算（06 §6.4 注意力预算约束）+ 失效隔离（回滚波及面）+ 资源余量（工程侧资源护栏）」取最小得**实际宽度**；不设固定并行上限（06 §6.4 注）。
3. **最优深度**：嵌套委派默认可用；深度决策 = 使每个工程点的攻坚发生在「最优上下文性能」的短时序会话中（06 §6.3——重置积分起点）；嵌套优先于「返回-重调度」的钻取模式；每加一层须过「闭包/接口/净收益」三问（防空壳层）。
4. **性能投影保持**：调度目标函数含投影管理——① 长时序根会话定期将深度工作转移给新鲜子会话（重置起点）；② 压缩类手段（上下文压缩/历史重置）属机制层保留手段，不改变积分单调性（06 §6.3）；③ 压缩工具的自暴露与否归模式体系（贤者/疯狂——产品侧落地后此处补接口指针）。
5. **续接优先**：同一子代理的延续用 `task_id` 续接（而非新建）——成本纪律 + 连续性保持（§二~§六 机制保留）。
6. **GN-004 发起纪律**：`GN-004` 可由任何执行者（含子代理 / 嵌套子代理）在自身委派范围内发起审查；不得越级自行宣称闭合（越级闭合归上级或更高层）。

## 八、治理与协同接口

1. **治理族接入（GN-004）**：任意执行者（含子代理 / 嵌套子代理）可在自身委派范围内发起 `GN-004` 审查（独立审查；`rules-0` §四-8）；越级闭合 / 人类裁决点向上返回闸门包。
2. **跨集群/跨支线协同**：多支线/多集群并行且存在共享面冲突时，按 `M4-tenstoneheartslaws`（TSL）纪律执行（协同锚点 → 逐级请示 → 冻结-协商-共识/呈人类）。
3. **集群可观测性要求**：会话命名（凡嵌套会话须可人机双向定位）、集群树（任意深度可视化 + 终止/留言）——本规则只立「可观测性要求」条款；产品侧落点与接口预留归后续波次。

## 九、关系

- 补充 `rules-0` 的 subagent 调度、台账和 `actual_agent_id` 回填要求。**分工边界（防双源）**：`rules-0` 承载**原则层**（subagent 优先原则 / `[P]` 标记 / 委派 batch 语义 / 调度台账〔§四-11〕/ 受保护-未保护上下文矩阵〔§四-12〕）；本文件承载**机制层**（类型体系〔§一〕/ 集群术语〔§二〕/ 宽度与深度决策〔§七〕/ 投影管理〔§七-4〕/ 续接机制〔§三~§六〕）——两文件互引不重复。
- 补充 `rules-5` 的锚点留痕与中间状态接续规则。
- 补充 `rules-6` 的变更追踪要求，防止出现“调用成功但 ID 未记录”的假闭合。
- **资源护栏接口**：并行宽度与 spawn 的资源下限由工程侧资源护栏约束（开发侧现行示例：根 `AGENTS.md` §4.15〔多开并行活测纪律〕/ §4.16〔实验/活测资源护栏〕）；规则侧原则见 `rules-0` §四-4。
- **治理层接口**：协同纪律见 §八；治理机制本体（madoka 派发、资源边界声明、治理上交通道）由治理层代码承载，本文件不重复。
- **集群改造下游接口**：集群调度与规划体系的深度对接（规划链集群行为段、集群树可视化、会话命名纪律）由后续集群改造波次消费本文件 §七/§八 口径；本文件只立要求，不代其设计。

## 十、嵌套委派与续接语义

> 本节为现行权威语义（活性面）；`.opencode/rules/rules-7.md` 对应节逐条对齐。

- **K1 委派形态**：嵌套与横向并行是常规形态；**深度自定、不设上限**（层数由闭包结构涌现——越抽象 / 越上层任务可能越深；上限属参考系实现参数，非原则）；凡构成独立闭包单元的局部攻坚默认下沉；每层过「闭包 / 接口 / 净收益」三问。**组级语义层正类与动态复核五要点见 §十一（与本条同为强制）。**
- **K2 general 能力**：`general` 可并行、可嵌套；可写**非保护路径**（`public/**`、`.anchors/**` 仍 deny，以运行期配置为准）；`subagent_depth` 已启用；`task` 权限为 allow。
- **K3 GN-004**：子代理**可在自身委派范围内自行发起并闭环** GN-004 审查；**不得越级自行宣称闭合**（越级闭合 / 人类裁决点 = 返回闸门包 → 上级裁决 → 同一 `task_id` 续接）。
- **K4 人类信号**：主线程是 `question` / 人类裁决的唯一出口；子代理**不得直接调用 `question`**；升级请示 = 返回闸门包（**逐级向上**，超权继续上传，直至根出口）；主线程调用 `question` 后按同一 `task_id` 续接。
- **K5 嵌套台账**：每级 `task_id` 由**其拉起方**从 `task` 工具结果捕获并逐字上交；登记沿**拉起链**逐级进行（**任意深度**）；续接任一节点用该节点 `task_id`。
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
