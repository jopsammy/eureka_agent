---
timestamp: "2026-10-30 00:00:00"
issue_id: "模块0-20261030-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/.anchors/"
  - "d:/eureka_agent/modules/模块1_治理事件日志/data/events.jsonl"
  - "d:/eureka_agent/modules/模块0_核适配层/data/b7/readmodel.sqlite"
  - "d:/eureka_agent/modules/模块0_核适配层/data/b7/result.json"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_governance_consumer.py"
  - "d:/eureka_agent/modules/模块0_核适配层/b7_readmodel.py"
  - "d:/eureka_agent/modules/模块0_核适配层/b7_protocol.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_state_projection.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/u2_upgrade_reconcile.py"
  - "d:/eureka_agent/modules/模块3_控制面闸门/u3_control_plane_gate.py"
  - "d:/eureka_agent/modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md"
  - "d:/eureka_agent/public/schema/"
  - "d:/eureka_agent/.trae/specs/f37-b7-reconcile-overhaul/"
affected_modules: ["模块0", "模块1", "模块2", "模块3", "模块6"]
---

# Homura-s-gun System：锚点记账为什么在长程实践中反复失效（系统诊断与架构）

> **本轮性质：只读诊断 + 架构提案。未改产品代码、未跑真实回合、未重启/杀共享进程、未写 `.anchors` 与共享 `b7`。不宣称任何闭合。** 结论待 GN-004 与人类裁决。
>
> **文档定位**：本文不替代 `.trae/documents/20261030_模块0_F37卡滞根因诊断.md`（下称「卡滞档」），而是**把该档的 RC-1~RC-5 重新归位为下游表征**，回答上一层的「为什么这些缺陷可以被允许长期共存」。

---

## 〇、三段交接

### (1) 工程过程

1. 组长独立复算主线程给的 8 项量化证据（脚本：`%TEMP%/opencode/b7_recompute.py`，只读），**发现并更正 3 处口径偏差**（见 §二.1）。
2. 并行拉起 4 个 leaf（`general`），分别覆盖本体/证据/范围/治理四个面，逐字记录 `task_id`（§十三）。
3. 读 f37 四锚（spec §三/§五/§六/§七、tasks §十三/§十五）、Homura_prompt、卡滞档，与 leaf 证据交叉质证。
4. 形成：5 条本质根因 + 三层判定 + 9 域架构方案 + 5 波拓扑 + 5 条推翻条件。

### (2) 交接状态

- **状态 = 未闭合 / 当前不可判定**（诊断结论成立，但「架构方案是否采纳」属人类裁决，且 §六 方案的实现可行性未经 GN-004、未做原型）。
- 已闭合的只有**测量本身**：数字可复算、命令可重放。
- 未闭合项：86 锚点逐字段全量比对（status vs handover_status）、`_settle_pending_anchors` 幽灵锚点、GN-004→U1 的真实写入点、跨 shard 的 support_mask 是否同样恒 0。

### (3) 最终结果

| 产物 | 路径 | 性质 |
|---|---|---|
| 本诊断与架构 | `.trae/documents/20261030_模块0_Homura-s-gun_系统诊断与架构.md` | 诊断正本（待裁决） |
| L1 本体/生命周期 | `.trae/documents/f37-homura-s-gun/leaf-L1.md` | 证据附录 |
| L2 真相/证据模型 | `.trae/documents/f37-homura-s-gun/leaf-L2.md` | 证据附录 |
| L3 范围/身份/规模 | `.trae/documents/f37-homura-s-gun/leaf-L3.md` | 证据附录 |
| L4 治理/契约/消费面 | `.trae/documents/f37-homura-s-gun/leaf-L4.md` | 证据附录 |

---

## 一、一句话结论

**锚点记账不是「坏了」，而是「从来没有被设计成一件可被证伪的事」**：它有写入路径、有投影器、有对账器、有 gauge，唯独没有**本体、证据协议与范围谓词**。于是系统只能测量「它跑了多少趟」，无法测量「它说对了几件事」；而所有被观测到的缺陷（SSE 停推、假就绪、tick 丢、watermark 回退、自指注记）都是这个测量缺口的下游表现。

---

## 二、独立复算：证据基线（含 3 处口径更正）

### 2.1 复算结果

| 项 | 主线程口径 | 本轮复算 | 判定 |
|---|---|---|---|
| `.anchors/*.json` | 86 | **86** | 一致 |
| 锚点字段 | （未列） | **仅 5 个**：`id/status/evidence_ref/handover_sections/updated_at` | 新证据 |
| `status` 分布 | （未列） | **已闭合 4 / 未闭合 8 / 当前不可判定 74** | 一致（与 result.gauge 互证） |
| 账本行数 / 字节 | 10,158 / — | **10,158 / 5,062,364 B**（末行有 `\n`） | 一致 |
| unique ref | 961 | **960 非空 + 1 个空串 = 961** | 一致（口径澄清） |
| 事件类型 | （未列） | **只有 3 种**：`状态_标注` 7,805 / `permission_裁决` 2,295 / `审查_结论` 58 | **关键新证据** |
| source 分布 | （未列） | 系统自动 9,182 / 规则引擎 539 / 人工裁决 379 / GN-004 58 | 新证据 |
| `.anchors` ∩ 账本 | 20 | **20（按 raw id 匹配）；按文件名匹配 = 0** | **口径更正①** |
| 无事件锚点 | 66 | **66**（86−20） | 一致 |
| 无锚点 ref | 940 | **940**（960−20） | 一致 |
| `per_*` | 「大量」 | **205 个 unique / 515 行 / 3.4% 字节** | 量化 |
| `状态_标注` 总数 | 「6,486 行」 | **7,805 行**；其中 12 条锚点子集 ≈6,480 行，**另有 995 条 ref 为空** | **口径更正②** |
| `状态_标注` source | 全 `系统自动` | **7,805/7,805 全为 `系统自动`** | 一致（范围更广） |
| `【锚点域】` 标记 | （隐含存在） | **全账本出现 0 次** | **口径更正③（决定性）** |
| `ref_fold` / support_mask | 960 / 全 0 | **960 / 960 全 0** | 一致 |
| `gn004_argmax` / `anchor_hash` | NULL / 20 非空 | **0 非空 / 20 非空** | 一致 |
| `reconcile` / `annotation_span` | 20 / 12 | **20 / 12**（有一列 `open`） | 一致 |
| result gauge | 86/0/0/12/74 | **86 / supported 0 / contradicted 0 / unverified 12 / noClaim 74** | 一致 |
| `consistent=true` / `has_governance_record=true` | 全 false | **0 / 0（86 条全 false）** | 一致 |
| meta 水位 | 10142 / 5,056,812 | **一致；落后 16 行 / 5,552 B** | 一致 |
| 锚点 `content_fingerprint` | 「大量相同 69fcde9f」 | **62/86 = `69fcde9f…`；21/86 `evidence_ref` 为空** | 一致（补量化） |

### 2.2 三处更正的意义

- **更正①（按文件名交集 = 0）**：账本里的锚点引用用的是**含冒号的 raw id**（如 `S3a:Case6:步1`），而磁盘文件名是 `:`→`_` 的 sanitize 结果。⇒ **B7 只能靠 raw id 命中 20 个；靠文件名一个也命中不了**。这解释了 `anchor_hash` 恰好 20 非空，也说明「锚点扫描」与「账本记账」从未共享过主键。
- **更正②（7,805 vs 6,486）**：6,486 只是 12 条锚点的子集；**另有 995 条 `状态_标注` 的 ref 为空**——它们连"关于谁"都不知道，却照样落账。这说明注记通道**连主键完整性都不检查**。
- **更正③（`【锚点域】` = 0）**：这是整份诊断的**阿基米德点**。B7 的「支撑」判定依赖一个自由文本标记，而该标记在 10,158 条事件中**从未出现过一次**。⇒ `support_mask ≡ 0` 不是计算 bug，是**证据通道从未接通**。

---

## 三、本质根因（5 条，每条带跨层证据链）

> 判据：每条必须能回答「为什么系统允许这些缺陷长期共存」，且证据必须跨至少两层（数据 / 代码 / 契约 / 治理）。

### RC-A｜锚点没有本体：只有 5 字段覆盖式快照，无法表达身份、世代与撤销

- **数据层**：86 个文件字段只有 `id/status/evidence_ref/handover_sections/updated_at`；**无 scope / generation / supersedes / authority / created_at**；**62/86 共享同一 `content_fingerprint = 69fcde9f…`**（占位模板批量复制），21/86 `evidence_ref` 为空。
- **代码层**：写入是 `open(path,"w")` 覆盖（`u0_governance_consumer.py:698`），不读旧状态、无 CAS、无 generation、无 tombstone；delete 对 Homura 放行（`a3_declaration.py:146`）。
- **契约层**：`public/schema/` 20 个文件**无 Anchor 本体 schema**；顶层 `{id,status,evidence_ref,handover_sections,updated_at}` 无契约，`status` 与 `handover_sections.handover_status` **双份可漂移**（L4）。
- **后果**：同一 id 可以被无声覆盖；「重开 / 纠正 / 撤销 / 世代」在数据层不可表达 ⇒ 孤儿（66）、幽灵（940）、同义锚点并存（`T16:4d:probe-…-r2` vs `…-r2-20260905`，无 supersedes）全都**不可判定**，而不是"待修"。
- **判定**：`[设计缺失]`（契约层从未设计）+ `[产品缺陷]`（覆盖写）+ `[数据债]`（62 个模板件）。

### RC-B｜证据协议不存在：「支撑」被定义为一个从未被写入的自由文本标记

- **数据层**：`【锚点域】` 在 10,158 条事件中出现 **0 次**；账本**只有 3 种事件类型**，没有 `锚点_创建/锚点_证据/锚点_状态迁移` 任何一种。
- **代码层**：marker 唯一生产分支在 `u0_governance_consumer.py:1792-1821`（仅 anchor 类上交批准时写），而主写锚点路径 `:632-700` 不生产 marker；`b7_readmodel.py:598-600,703-705` 逐事件计算 mask 逻辑本身是对的，但**输入里永远没有证据位**。
- **投影层**：`ref_fold` 960 行 `support_mask` 全 0 ⇒ `evidence_state` 全 UNVERIFIED/NO_CLAIM ⇒ `consistent` 86/86 全 false ⇒ `supportedCount` 恒 0。
- **反证强度**：这是**单点决定性证据**。任何"再修一次代码"的方案都无法改变它，因为没有生产者。
- **判定**：`[产品缺陷]`（生产未接入）+ `[设计缺失]`（证据不是一等公民，是文本彩蛋）。

### RC-C｜观测与事实混同：B7 把自己上一趟的注记读回来当作新观测（自指回环）

- **精确链**（L2 复算，`S2:probe`）：回合边界 `u0_governance_consumer.py:2697` → `reconcile_all` → `read_anchor_states` → `u2_upgrade_reconcile.py:402` `reconcile_anchors` → `_replay_events` 读回上一趟自注记（`:264-296`）→ `_projected_status` 恒「当前不可判定」（`:319-331`，因 `_extract_gn004_conclusion` **无条件 `return None`**，`:316`）→ `_governance_record_supports` 过滤 `系统自动`（`:348-356`）⇒ False → `_log_human_intervention` 追加一条（`:363-399`）→ 下一趟重复。
- **规模**：12 × 538–542 ≈ **6,480 行**，占账本 **64.1%**；首条 seq 320 / 2026-08-21，末条 seq 10101 / 2026-10-28（B7 自己写的那条 seq 10131 / 2026-10-29）。
- **机制本质**：读模型把「账本」当成了「世界」。账本里既有**事实**（permission 裁决、审查结论），也有**关于事实的判断**（B7 注记）；B7 不区分二者，于是自己的判断成了下一轮判断的输入。**没有任何幂等键、状态变化条件或自指排除**。
- **判定**：`[产品缺陷]` + `[设计缺失]`（缺 origin/自指隔离）+ `[数据债]`（6,480 行）。

### RC-D｜范围与身份混同：两套键空间共用一个 `checkpoint_ref` 字段

- **数据层**：960 个 ref 里 **940 个没有锚点文件**；205 个是 `per_*`；394 个是 `submission`；其余是 `sub_*`/probe/sandbox。86 个锚点里 **66 个在账本中零事件**。
- **代码层**：`per_*` 来自内核 permission 的 `data.id`（`sse_mapper.py:235`），U3 落账时**直接塞进 `checkpoint_ref`**（`u3_control_plane_gate.py:154-156`）。于是 permission request id 在语义上"成为"了一个 checkpoint。
- **契约层**：`governance_event_log.schema.json` 的 `checkpoint_ref` 无 `ref_kind`、无命名空间约束。
- **后果**：任何"覆盖率"指标都无意义（分母是两套 universe 的并集）；B7 无法回答"我该管谁"；`supported/(supported+unverified)` 这种诚实指标根本算不出来。**这不是漏登记，是主键语义重载。**
- **判定**：`[设计缺失]`（无 scope 谓词）+ `[产品缺陷]`（U3 语义越界）。

### RC-E｜权责与强制分离：规则、闸门、提示词都在，但没有一个执行点能阻断违规

- **规则层**：`Homura_prompt.md` 明确要求「写前分级闸门」「三值」「B5 校验失败禁止写入」「写入即事件流支撑」「禁止写入/删除」。
- **代码层反例**：
  - B5 校验失败**只 `log_handover_incomplete` 后继续写**（`u0_governance_consumer.py:682-687`，无 return）；
  - `homura_mode=="direct"` 时 **U0 代码直写** `.anchors`（`:990-993`），Homura 只是名义写者；
  - 非 direct 时把**预构造 payload 原样**交给 Homura（`:703-727`），Homura 无决策权；
  - A3 deny 只约束核内 agent 工具调用（`a3_declaration.py:94-95`），**对桥进程 `open()` 无效**。
- **治理层**：分级闸门 T2 靠 **ref 字符串子串**命中（`u2_upgrade_reconcile.py:1158-1167,1200-1213`：`agents.md/public//整体闭合/阶段级/支线级/mvp`），改名即降级；tier 无 schema 承载。
- **后果**：「唯一写者」「不校验不写」「事件流支撑」全部是**宣言**，不是不变量。
- **判定**：`[产品缺陷]`（log-and-continue / direct 直写）+ `[设计缺失]`（强制点不是可判定的协议而是字符串匹配）。

### 3.1 为什么这些缺陷可以长期共存（直接回答人类的问题）

因为它们**没有一个共同的失败面**：

1. **结构上**，锚点没有本体 ⇒ 违规无法被表达为"非法迁移"，只能被表达为"文件内容变了"。
2. **证据上**，没有证据协议 ⇒ 0 条支撑与 10,000 条支撑在数据结构上**长得一模一样**，都是 `support_mask=0`。
3. **可观测上**，healthz / gauge 报的是**吞吐**（lagMs、queueDepth、annotationsEmitted、watermark）而不是**真实性**（evidence coverage、unbacked ratio）。一个 support=0 的系统在性能面板上可以显示为"健康"。
4. **治理上**，唯一的独立审查（GN-004）已按 G1-C 从对账语义中切出，且其 58 条 `审查_结论` 与 86 个锚点**交集 = 0**（L2/卡滞档）。
5. **激励上**，缺陷以「CPU 100% / 13 分钟一趟 / 卡滞」的形式出现 ⇒ 所有注意力被引向**性能**（f37 的 LDR、worker 隔离、去重），而性能修复按 spec §1.5 自己的话说是"修得越快，正反馈越快"。

**一句话：系统度量的是「它有多忙」，不是「它说对了没有」；所以它可以在 70 天里（2026-08-21→2026-10-29）持续产出 0 条证据而没有任何一处变红。**

---

## 四、对「无架构性」假设的判定

人类给的三个候选：**(a) 意图存在但未落地/未强制**、**(b) 从未被设计**、**(c) 设计存在但选错真相模型**。

**判定：三层同时成立，且 (c) 是结构性根因，(a)(b) 是它的后果。** 单一选项都不足以描述。

| 层 | 结论 | 决定性证据 | 若只采纳这一层会怎样 |
|---|---|---|---|
| **契约/本体层** | **(b) 从未被设计** | `public/schema/` 无 Anchor 本体；无证据事件、无 scope、无生命周期/ resolution；`U2_state_projection.pyi` 缺生产实际依赖的 `produce_write_before_decision`/`validate_handover_sections` | 会把问题误判为"实现没跟上契约"，于是继续在没有契约的情况下打补丁 |
| **执行/强制层** | **(a) 意图存在但未落地/未强制** | Homura_prompt 三闸门 vs `log_handover_incomplete` 后继续写（`:682-687`）；"唯一写者" vs U0 direct 直写（`:990-993`） | 会把问题误判为"再加一条 if 就好"，而字符串匹配式强制（T2）注定被改名绕过 |
| **真相模型层** | **(c) 设计存在但选错** | 把**声明**（`.anchors` 文件）当**事实**；把**自由文本标记**当证据（`【锚点域】` 全账本 0 次）；把**每趟采样**当观测（自指回环 6,480 行） | —— 这一层不解决，前两层修好了也只会在更快的循环里重复同样的错误 |

**对人类核心怀疑的正式回应**：

> 「SSE 停推、假就绪、tick 丢、watermark 回退」**确实是表面表征**——但把它们归因为"扫描/记账系统缺少架构性设计"只对了一半。更准确的说法是：**这个系统缺少的不是"扫描架构"，而是"记账的定义"**。它一直在扫描文件、一直在写账本，只是从来没有定义过"什么算一条证据""一条证据支持哪个声明""哪些 ref 属于被管的范围""同一件事重复说算不算数"。所以它不是"扫描器设计得不好"，而是**扫描器在扫一个没有语义的对象**。

---

## 五、架构方案（9 域）

> 原则：**先定义"什么算事实"，再定义"怎么高效地算出事实"。** 任何性能设计都不得先于本体与证据协议。

### 5.1 本体契约：Anchor 实体

```text
Anchor {
  anchor_id:        "anc_<ULID>"           // 稳定身份，永不变
  display_ref:      "S2:probe"             // 人类可读标签，可变、可重命名
  scope:            Scope                  // 见 5.4
  subject:          {kind: task|checkpoint|case|session, id}
  generation:       int                    // 每次修正 +1；同 generation 不可变
  supersedes:       anchor_id | null
  status:           declared|active|closed|reopened|superseded|archived|quarantined
  claim:            {kind, asserted_status, asserted_at, asserted_by, basis_key}
  evidence:         [EvidenceRef]          // 可为空 ⇒ 必须是显式 unbacked
  authority:        {kind: human|gn004|rule_engine|system, actor_id, decided_at}
  content_fingerprint: sha256(canonical(claim + handover_sections))   // 不是 md5(自由文本)
  created_at / updated_at / closed_at
  schema_version:   "anchor/1"
}
```

**不变量**：
- 同 `(anchor_id, generation)` **不可变**；修正 = 新 generation（append-only 世代链）。
- 身份与标签分离：`anchor_id` 永不用作文件名；磁盘路径 = `content_digest` 前缀分桶（哈希寻址），**不再做 `:`→`_` 的 sanitize 映射**（当前 65/86 文件名≠id 的根因）。
- `content_fingerprint` 必须覆盖 claim 与 handover 的规范化 JSON，**不得**用 `md5(rationale|decision)`（当前 `u2_state_projection.py:283-285`）。

**状态机（含非法迁移）**：

| 迁移 | 允许 | 触发事件 |
|---|---|---|
| (∅)→declared | ✅ | `anchor.created` |
| declared→active | ✅ | `anchor.activated` |
| active→closed | ✅ 仅当 `evidence` 非空 | `anchor.closed` |
| closed→reopened | ✅ 新 generation | `anchor.reopened` |
| any→superseded | ✅ 必须给 `supersedes` 目标 | `anchor.superseded` |
| any→archived | ✅ 仅 scope=historical 或人工 | `anchor.archived` |
| any→quarantined | ✅ 无证据/完整性失败 | `anchor.quarantined` |
| **closed→closed（重复写）** | ❌ | —— |
| **任意→删除（无 tombstone）** | ❌ | —— |
| **archived→active（无 reopened 事件）** | ❌ | —— |

### 5.2 真相模型：事实 / 声明 / 投影 / 缓存 四级

| 级 | 载体 | 权威性 | 可写者 | 可重建 |
|---|---|---|---|---|
| **L0 事实** | `events.jsonl`（append-only，**typed**） | **唯一权威** | U1 单写者（桥轻提交器） | 否（不可重建） |
| **L1 声明** | `.anchors`（世代链） | **claim，不是 fact** | 仅事务化写入器（见 5.3） | 否（但是声明，不是真相） |
| **L2 投影** | U2 纯函数 `project(L0, L1, policy)` | 派生 | 无人（纯求值） | **是** |
| **L3 缓存** | `b7/readmodel.sqlite` | 可弃 | 仅 B7 worker | **是（删库重建）** |

**一致性定义（必须写进契约）**：

```text
SUPPORTED   := ∃e ∈ L0: e.type∈EVIDENCE_TYPES ∧ e.authority∈{human,gn004,rule_engine}
                ∧ e.anchor_id==a.id ∧ e.witness==a.content_fingerprint ∧ e.generation==a.generation
CONTRADICTED:= ∃e ∈ 上述集合, e.verdict ≠ a.claim.asserted_status ∧ e.seq = max(seq 匹配集)
UNVERIFIED  := a.claim 存在 ∧ 上述集合为空
NO_CLAIM    := a.claim 不存在
coverage    := supported / (supported + unverified)     // 必须与计数一同暴露
```

**关键纪律**：
- **声明永远不是事实**。`status="已闭合"` 只回答"谁在何时断言了闭合"，不回答"闭合发生了"。
- 投影**不得**因"没有结论"而返回常量（当前 `_extract_gn004_conclusion` 无条件 `return None` 是反模式）：无结论 = `NO_CLAIM`，不是 `当前不可判定`。
- 缓存**不得**成为证据来源（当前 `anchor_hash` 参与 20 条判定，需改为只做加速、命中即回源校验）。

### 5.3 证据协议：claim / evidence / witness / 事务

**证据事件（typed，进入 L0）**：

```json
{"event_type":"锚点_证据","anchor_id":"anc_01H...","generation":3,
 "witness":"sha256:...","claim_status":"已闭合","verdict":"support|contradict",
 "authority":"human|gn004|rule_engine","actor_id":"...","evidence_refs":[...],
 "basis_key":"sha256(anchor_id|generation|witness|verdict)","origin":"human|gn004|u0|b7"}
```

**写入事务**（锚点写入的唯一合法路径）：

```text
BEGIN
  append(claim_event)                  // 声明事件
  append(evidence_event)  ∨  mark unbacked=true   // 同事务，或显式无证据
  write_anchor(new_generation)         // 文件写入落在此之后
COMMIT
```

**B7 只认**：① typed event；② `authority` 白名单；③ `witness == 当前 content_fingerprint`；④ `basis_key` 幂等（同 basis 只计一次，latest-wins）；⑤ `origin != "b7"`（自指排除）。
**B7 永不认**：自由文本标记（`【锚点域】` 在协议 v2 中删除）、`状态_标注`、`source=系统自动`、自己的注记、无 anchor_id 的事件。

**无证据锚点**：不参与 `consistent` 计算，标 `quarantined` 或 `legacy_unbacked`，**只进 coverage 分母并显式展示**；不再每趟追加账本注记。

### 5.4 范围模型：scope 谓词与 ref 分类

**Scope**：

```text
Scope = {project, line, phase, environment: prod|sandbox|historical, owner_module}
in_scope(a) := a.scope.project == current.project
             ∧ a.scope.environment == "prod"
             ∧ a.scope.line == current.line
             ∧ a.status ∉ {archived}
```

**ref 分类（可机判，B7 只按此纳入）**：

| ref_kind | 判据 | B7 处理 |
|---|---|---|
| `anchor` | 存在锚点文件且 `anchor_id` 合法 | **纳入** |
| `permission` | `^per_` | **排除**，计 `excluded.permission` |
| `submission` | `^submission[:/_]` 或 `submission_id` 存在 | 排除，计 `excluded.submission` |
| `probe` | `scope.environment=sandbox` 或 `itest-*`/`*-probe-*`/`sub_*` | 排除，计 `excluded.probe` |
| `other` | 其余 | 排除，计 `excluded.other` |
| 无 ref / `""` | —— | 拒绝落账（当前 995 条空 ref 是缺口） |

**正例 5**：`S2:probe`（prod anchor）、`S3a:Case6:步1`、`F24:CG:C1:B03-D08-…`、`T16:4d:…-r2`、`B7:…`（若 environment=prod）。
**反例 5**：`per_1`、`per_fe0a880f…`、`submission:xxx`、`itest-restart-*`、`f13b5-…-sandbox`。
**纪律**：排除 ≠ 丢弃。所有 excluded 必须有计数与可审计清单；`checkpoint_ref` 增加 **`ref_kind`** 语义（由前缀 + 锚点存在性推导，**不改 8 字段**，见 5.8）。

### 5.5 解决生命周期（inconsistency）

```text
open → acknowledged → resolved
  ↘ superseded ↗
  ↘ archived
```

| 状态 | 迁移事件 | 条件 |
|---|---|---|
| open | `inconsistency.opened` | `evidence_state` 首次变为 UNVERIFIED/CONTRADICTED |
| acknowledged | `inconsistency.acknowledged` | 人类/治理代理认领（带 actor） |
| resolved | `inconsistency.resolved` | 出现 witness 匹配的新证据，或 claim 被修正 |
| superseded | `inconsistency.superseded` | 锚点新 generation 取代旧声明 |
| archived | `inconsistency.archived` | scope=historical 或人类裁决 |

**硬约束**：
- **每个 `basis_key` 至多一条 `open`**；重复观测只更新 `count_observed`，**不追加账本事件**。
- 状态迁移事件**必须带 `basis_key`**，且 `origin=b7` 的事件参与自指排除。
- **禁止每趟追加**：注记发射条件 = `evidence_state` 或 `claim generation` 变化，而非"跑了一趟"。
- 12 条历史：冻结为 `legacy_open`（只读，`superseded_by="protocol/2"`），不再新增。

### 5.6 存储 / 索引 / 水位 / 快照隔离 / 压实

| 项 | 方案 |
|---|---|
| **水位** | 以 **`(ledger_id, last_seq)`** 为准；`committed_bytes` 降级为辅助校验（当前 bytes 水位在"截断-再增长/原地重写"下会 seek 错位且**不能自愈**，L3） |
| **读稳定快照** | 读前记 `(last_seq, file_size, head_hash)`，读完校验未变则接受，否则重读；append-only + 行定界下按 seq 过滤 |
| **增量 fold** | per-ref fold 以 seq 为界；对外 `replay_fold(ref)`（CH-1 已裁） |
| **索引** | `ref_fold` 加 `last_seq`；`anchor` 表存 `anchor_id+generation`；`annotation_span` 存 `basis_key` |
| **span 归档** | closed span 定期移入 `annotation_span_archive`（只读）；活跃表只留 open + 近 90 天 |
| **压实** | 事件分段 32MB / 90 天；归档不删；历史注记（6,480 行）**只读折叠为 12 个 span**，不回写 |
| **规模上限** | 活跃锚点 ≤1k 全扫；>1k 走目录通知 + 分片；excluded ref 永不进入热路径 |
| **锁** | 分片锁带 `pid + start_time + 进程身份`，**不只认 PID**；陈旧接管用 `O_EXCL` 原子创建（当前 `atomic_write_json` 非独占） |
| **flush** | **先写盘成功再清 pending**（当前 `b7_protocol.py:547-562` 顺序反了） |

### 5.7 故障语义（fail-closed 矩阵）

| 故障 | 当前行为 | 目标语义 |
|---|---|---|
| SSE 悬挂 | 只重连不 kick | 主动 kick + 标 `stall`；**永不输出 SUPPORTED** |
| 分叉（双 worker） | 锁只认 PID，可能双活 | 分片锁 + generation CAS；第二实例退出并告警 |
| 假就绪 | idle worker 恒报 `running` | 状态机区分 `live`/`idle`/`running`/`degraded`/`failed`；`running` 必须有 `tickAgeMs` 佐证 |
| fail-open | integrity 失败仍可能推进 | **integrity≠ok ⇒ 不推进 watermark、不输出一致**（watermark 取 max，不回退；失败 trip 不写 `{0,0}`） |
| 假绿 | gauge 只报吞吐 | **healthz 四元**：`liveness` / `progress`（tickAge、lastTripAge）/ `lag`（lagSeq）/ `evidenceCoverage`（supported、unbacked、excluded） |

**healthz 必须能回答四个不同问题**，当前只回答了"进程在不在"和"慢不慢"。
**告警红线**：`evidenceCoverage == null 或 = 0 且 anchorCount > 0` 持续 N 分钟 ⇒ **必须变红**（这条规则本身就能阻止 70 天的静默失效）。

### 5.8 契约落位（public / internal）

| 内容 | 落位 | 路径 | 版本 |
|---|---|---|---|
| Anchor 本体 | **public** | `public/schema/anchor.schema.json` | 1.0.0 |
| 证据事件 | **public** | `public/schema/anchor_evidence.schema.json` | 1.0.0 |
| Scope 谓词 | **public** | `public/schema/anchor_scope.schema.json` | 1.0.0 |
| 解决生命周期 | **public** | `public/schema/inconsistency.schema.json` | 1.0.0 |
| `ref_kind` 枚举 | **public**（作为上述文件的 `$defs`，**不改 8 字段**） | 同上 | 1.0.0 |
| `U2_state_projection.pyi` 补函数 | **public** | `public/interface_stub/U2_state_projection.pyi`（add-only） | 1.0.0→1.1.0 |
| `U1` `replay_fold/watermark` | **public**（CH-1 已裁） | 同上 | 1.0.0→1.1.0 |
| manifest / tick / outbox / readmodel schema | **internal** | `b7/` 内部 | 自有版本 |
| span / trips | **internal** | 同上 | 自有版本 |

**兼容策略**：全部 **add-only**；`governance_event_log.schema.json` 的 8 字段**不动**（f37 spec §6.1 硬约束）。`ref_kind` 不新增字段，由**前缀 + 锚点存在性**推导——这也是为什么 §5.4 的分类规则必须写死并可机判。
**流程**：全部走 **s0601 MINOR**，由 Geass 写 `public/`，人类批准；执行者只产出草案 + rubric + 契约测试。

### 5.9 迁移方案（不重写账本、不删历史）

| 存量 | 数量 | 处理 | 不得做 |
|---|---|---|---|
| **孤儿锚点**（有文件无事件） | 66 | 一次性分类：`content_fingerprint==69fcde9f` ⇒ `legacy_placeholder`；其余 ⇒ `legacy_unbacked`；全部进 `quarantined`，**不进 consistent** | 不删文件；不伪造证据事件 |
| **12 条永久 span** | 12 | 冻结为 `legacy_open`（`superseded_by="protocol/2"`），只读；保留 `persistentInconsistencies=12` 可见 | 不回写、不删、不 suppress |
| **历史注记** | 6,480（全部 `状态_标注` 7,805） | 离线审计生成只读 report；折叠为 12 个只读 span | 不重写账本；不解释为"已解决" |
| **非锚点 ref** | 940（per 205 / submission 394 / 其他 341） | 一次性分类打标，进 `excluded.*`；`per_*` 停止写入 `checkpoint_ref`（U3 改造） | 不删事件；不改历史 ref |
| **20 个有事件锚点** | 20 | 证据回溯：哪些 `permission_裁决`/`审查_结论` 可作 witness；不足的标 unbacked | 不把"有事件"当成"有证据" |
| **995 条空 ref 注记** | 995 | 标 `orphan_annotation`，只读；写侧新增"空 ref 拒绝落账" | 不删 |

**迁移顺序**：分类（只读）→ 打标（新增只读侧车，不改账本）→ 新协议并行（双写不双读）→ 切换（单读）→ 归档。**全程账本 append-only。**

---

## 六、整体拓补计划

> 纪律：单命令 ≤120s；单测 ≤5min；不弹窗（py `creationflags=0x08000000` / node `windowsHide`）；不碰共享 bridge/worker/核；不写 `.anchors`/共享 `b7`；无界循环禁止。**本计划不含日历承诺**（依 f37 spec §十 口径）。

### 6.1 拓扑（组级语义层 + 写面互斥）

```text
GL-0 组级语义层（group lead，子代理承载）
  持有：本文件（诊断/架构正本）+ Anchor/Evidence 契约草案 + 迁移分类口径 + 收敛判据
  │
  ├─ Wave 1 契约面（三叶并行，文件互斥，不写 public）
  │    C1 Anchor 本体 schema      → public/schema/anchor.schema.json（草案）
  │    C2 Evidence 协议 schema     → anchor_evidence.schema.json（草案）
  │    C3 Scope + Resolution       → anchor_scope / inconsistency（草案）
  │    闸门：契约 rubric 全绿 + GN-004 → 人类 → s0601（Geass 写）
  │
  ├─ Wave 2 生产者面（三叶并行，模块互斥）
  │    P1 U0 写入事务（B5 强制 return + direct 直写收口 + evidence 同事务）
  │    P2 U3 checkpoint_ref 去语义化（per_* 出局，写入侧拒绝空 ref）
  │    P3 U2 纯求值契约化（补 .pyi 两个函数，去掉常量 None）
  │    闸门：写面互斥检查 + 单测 + GN-004
  │
  ├─ Wave 3 消费者面（三叶并行）
  │    D1 B7 只认 typed evidence + origin=b7 排除
  │    D2 水位改 seq + 稳定快照
  │    D3 healthz 四元 + span 生命周期
  │    闸门：差分（fold vs replay）+ 故障注入 + 红先证
  │
  ├─ Wave 4 迁移/数据债（只读为主，可并行）
  │    M1 86 锚点分类   M2 940 ref 分类   M3 12 span 冻结   M4 离线审计报告
  │    闸门：分类结果可复算 + 抽样人工复核（人类门）
  │
  └─ Wave 5 集成与验证（串行收口）
       差分 / 崩溃注入 / 并发 / 性能 / SI 私面
       闸门：GN-004 T3 + 人类签收；**SI 不替代共享面**
```

### 6.2 每波闭合判据（可机判）

| 波 | 闭合判据 |
|---|---|
| W1 | 4 个 schema 文件存在 + 契约测试（合法/非法各 N 例双通过）+ rubric 全绿 + GN-004 + 人类批准 + s0601 记录 |
| W2 | 「B5 失败必不写」有红先证（构造失败 → 断言文件未变）+「direct 直写」静态 grep 归零 + `.pyi` 签名与实现一致 |
| W3 | 第二趟 `append=0`；`origin=b7` 事件被排除（注入自注记 → 断言不计入 mask）；水位不回退（截断注入 → 断言 degraded 而非 0/0）；healthz 四元齐全 |
| W4 | 86+940 分类总数守恒（86+940+空ref=账本可解释）；分类结果二次复算一致 |
| W5 | 差分全等（fold == replay，随机前缀 ≥50）；故障矩阵全绿；无 100% 单核；`evidenceCoverage` 可见 |

### 6.3 组级语义层与写面互斥

- **GL-0 必须由子代理承载**（主线程不兼任）：因为 W1–W5 共享"Anchor 契约"这一组级产物，且多波共享 `.trae/documents/f37-homura-s-gun/` 写面（rules-7 §十一 第 1 条正类）。
- **写面互斥表**：W1 只写 `public/schema/*.schema.json` 草案区；W2 三叶分别写 `u0_governance_consumer.py` / `u3_control_plane_gate.py` / `u2_state_projection.py`（互不重叠）；W3 三叶分别写 `b7_readmodel.py` / `b7_protocol.py` / `u0_http_bridge.py`（互不重叠）；W4 只写 `test_reports/` 与只读侧车。
- **串行点**：W1→W2（契约先行）、W2→W3（生产者先于消费者）、W3→W5（集成）。
- **可并行点**：W1 内部三叶、W2 内部三叶、W3 内部三叶、W4 四叶、W6 验证多叶。

### 6.4 风险与回退

| 风险 | 缓解 |
|---|---|
| 新契约与 8 字段冲突 | `ref_kind` 由推导而非新增字段；全 add-only |
| 迁移改坏存量判定 | 双写不双读 + 只读侧车 + 账本 append-only |
| `evidenceCoverage=0` 触发大量告警 | 首期只告警不阻断；`quarantine` 显式化避免噪声 |
| 性能回退 | LDR 已就位；新协议只增加 O(A) 全扫 |
| 共享面冲突 | 一律 SI 私面；共享窗口按 `cross-branch-coordination` |

---

## 七、必须人类裁决的点（≤6）

1. **写权归属**：承认 U0 直写（把 Homura 降为可选），还是收口为 Homura/事务写入器唯一写？——这是"谁有权宣告事实"的不可逆分叉（AGENTS §4.11）。
2. **`status` 枚举扩展**：是否接受 `quarantined`/`archived` 进入正式状态机（牵动 CLOSURE_STATUSES 校验点、U6 自由串、cherry 硬编码 `'已闭合'`）。
3. **证据的"足够性"口径**：`permission_裁决` 能否作为锚点证据？`审查_结论` 能否？——这决定 20 个有事件锚点里有多少能"转正"。
4. **12 条的最终定位**：维持 G2-A（gauge + span + UNVERIFIED，不再追求消除），还是在协议 v2 下重新裁决为"可解决"？
5. **6,480 行历史注记**：确认"只读折叠、永不回写"（当前方案），还是允许一次性标记（不可逆）。
6. **是否接受 `evidenceCoverage` 作为红线告警**（会在迁移期频繁变红，需人类认可这是"诚实"而非"噪声"）。

---

## 八、反证清单

### 8.1 三个最强反驳

**反驳 A：「其实有架构，只是没强制」**
- 支持证据：Homura_prompt 有三级闸门/三值/七字段/事件流支撑；`stage_seam_contract.schema.json:139-272` 定义了 `handover_sections`；rules-5 有三段交接与闭合校验清单。
- 反驳证据：**契约层完全缺席**——`public/schema/` 无 Anchor 本体、无证据事件、无 scope、无生命周期；`U2_state_projection.pyi` 缺生产实际依赖的两个函数。"有提示词"≠"有架构"；提示词是不可执行文本，且已被 `log-and-continue` 证伪。
- **判定：部分成立，不足以推翻 RC-A/RC-E。** 它准确描述了执行层（(a)），但把"契约缺失"误当"执行不力"。

**反驳 B：「锚点就该是独立真相源，文件即事实」**
- 支持证据：`spec §6.1` 把 `.anchors` 与 `L` 并列为重建输入（I6：所有派生可由 `L + A` 重建）。
- 反驳证据：**62/86 共享同一 `content_fingerprint`**；21/86 `evidence_ref` 为空；写入是 `open(w)` 覆盖、无 generation/CAS；`b7_readmodel.py:889` 要求 `ref==stem` 而 65/86 不满足 ⇒ 多数锚点每轮重算且**无稳定身份**。若文件即事实，则"事实"是可被任意覆盖、可批量复制、无世代的。
- **判定：证伪。** `.anchors` 是**声明**（claim），不是真相源；真相源只能是 L0 事件流。

**反驳 C：「12 条就是设计内的永久不一致（G2-A 已裁），不是缺陷」**
- 支持证据：f37 spec §7.2 明确 G2-A：`gauge + span + UNVERIFIED`，`persistentInconsistencies=12` 可见，不追求消除。
- 反驳证据：G2-A 只规定了**呈现方式**，其前提"锚点态 ≠ 常数投影 + 源 C 无肯定裁决"中的**"常数投影"本身是代码缺陷**——`_extract_gn004_conclusion` 无条件 `return None`（`u2_upgrade_reconcile.py:316`），而账本已有 58 条 `审查_结论`（只是交集 0）。⇒ 12 条是"设计内呈现 + 实现内缺陷"的混合，**不能用来证明根因不存在**。且 6,480 行注记来自 G2-A 之前的 per-trip 采样，G2-A 只能**止增**，不能溯因。
- **判定：仅在呈现层成立，不构成对根因的反驳。**

### 8.2 本结论的推翻条件（falsifiers）

出现以下任一证据，本文的对应结论必须重估：

1. 账本中**存在任意一条**含 `【锚点域】` 的事件 ⇒ RC-B「证据通道从未接通」被推翻（当前计数 = 0）。
2. `public/schema/` 或 `public/interface_stub/` 中**已存在** Anchor 本体/证据事件/scope/生命周期契约 ⇒ §四「契约层从未设计」被推翻（当前 20 文件无）。
3. 62 个相同 `content_fingerprint` 的锚点在 handover 正文上**实质不同** ⇒ RC-A「模板复制」需弱化为「hash 计算口径不足」（当前只验了指纹，未逐字段比对）。
4. 其他 shard / 他机上的 `support_mask` **非 0** ⇒ RC-B 需限定为「本 shard 结构性恒 0」而非全局。
5. 12 条注记在证据态变化时**确有停止**（count 非单调增）⇒ RC-C「无收敛条件」被推翻（当前 538–543 单调增）。
6. `Homura_prompt` 之外存在**另一个强制写入闸门**（非字符串匹配、能 return 阻断）⇒ RC-E「无一执行点能阻断」被推翻。

---

## 九、与既有文档的关系

- **本文件 vs 卡滞档**：卡滞档的 RC-1~RC-5 是**下游表征**（本文 §三 RC-C/RC-E 已吸收其证据）；本文回答"为什么它们能共存"。
- **本文件 vs f37 spec**：f37 的 LDR 是**性能/拓扑层**的正确修复，但 spec §1.5 自己承认"性能修复若不改证据模型，修得越快正反馈越快"。本文补的正是**证据模型层**；不推翻 f37，而是指出 f37 之后仍缺的一层。
- **本文件 vs rules-5**：rules-5 的七类锚点**不含 `.anchors`**（灰区），这是体系级缺口，需在 AC 版本递进中处理（本次不擅改 rules）。

---

## 十、修订记录（append-only）

- v1（2026-10-30）：首版。四叶并行（L1–L4）+ 组长独立复算（含 3 处口径更正）+ 5 条根因 + 三层判定 + 9 域架构 + 5 波拓扑 + 3 反驳 + 6 推翻条件。**未改代码、未跑 live、未宣称闭合。**
