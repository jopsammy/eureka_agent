# Leaf L1 —— 锚点本体 / 生命周期诊断（只读）

> 诊断组：Homura-s-gun System 架构诊断组 · 叶 L1。时限内只读取证，不改产品代码、不跑 live 回合、不写 `.anchors/`。所有结论均为诊断意见，**不构成任何闭合声明**。
> 取证时间：2026-10-30。样本：根级 `.anchors/` 实际 86 个 JSON（以 B7 只读索引 `modules/模块0_核适配层/data/b7/readmodel.sqlite` 的 anchor 表为全量口径，observed_at 2026-10-29T10:02–10:27Z）+ 8 个原文样本 + U1 `modules/模块1_治理事件日志/data/events.jsonl`（10158 事件）。
> 标注：`[产品缺陷] / [装置] / [数据债] / [设计缺失]`。

---

## 1. 生产者 / 消费者穷举（file:line）

### 1.1 写入点（物理写 `.anchors/<safe_ref(id)>.json`）

| # | 位置 | 作用 | 备注 |
|---|------|------|------|
| W1 | `modules/模块0_核适配层/u0_governance_consumer.py:632-700` `_write_checkpoint_anchor` | 确定性直写路径（direct 模式 / Homura 拉起失败兜底） | 写前调 `produce_write_before_decision`(:647)；B5 校验(:684)；`open(path,"w")` 覆盖写(:698-699) |
| W2 | `u0_governance_consumer.py:703-727` `_homura_write_prompt` | 构造 Homura 写入指令（同构 payload） | **不调用写前判定**；`_build_handover` 重建 16 字段(:710) |
| W3 | `u0_governance_consumer.py:845-961` `_spawn_homura` | 拉起 Homura 子代理执行写入；失败降级 W1(:961) | 默认模式 real（`:215`）；无写前闸门 |
| W4 | `u0_governance_consumer.py:984-993` `_dispatch_homura` | real/direct 分派 | |
| W5 | `u0_governance_consumer.py:2099-2110` `_dispatch_homura_for_submission` | `governance_submit` anchor 型 → gov_event | **丢弃 `payload["anchor"]` 全部内容**，只取 `handover_status`(:2104)；`rationale=what` / `decision=why`(:2105-2106) |
| W6 | `u0_governance_consumer.py:1917-1921` | 上交批准后派发 | 经 W5 |
| W7 | `u0_governance_consumer.py:2970-3037` `request_checkpoint_anchor` | agent 显式上报 checkpoint（桥接端点） | `closure_status` 恒 `当前不可判定`(:2994) |
| W8 | `u0_governance_consumer.py:2872-2944` `_settle_pending_anchors` | 回合末兜底拉起 | **以文件 mtime 判定「已写」**(:2897-2910) |
| W9 | 物理权界 | `modules/模块3_控制面闸门/a3_declaration.py:94-95`（Homura write allow，其余 deny）、`:142-146`（delete：`*` deny，Homura allow） | 写权唯一归属 Homura；**delete 亦被允许** |

真实落盘者：default `homura_mode="real"` 下由核内 Homura 子代理按提示词「原样写入」(`u0…:724-726`)；direct/兜底由 W1 进程内写。

### 1.2 读取点

| # | 位置 | 用途 |
|---|------|------|
| R1 | `u0_governance_consumer.py:3043-3063` `read_anchor_states` | B7 源 A：仅取 `id` + `status` |
| R2 | `modules/模块0_核适配层/b7_readmodel.py:815-917` `scan_anchors` | 索引 `anchor` 表；`ref=payload.id or stem`(:886)；半写/不可解析 → `unstable`(:865-884) |
| R3 | `b7_readmodel.py:919-956` | `get_anchor` / `get_anchor_payload` / `anchor_hash` |
| R4 | `modules/模块2_状态投影引擎/u2_annotation_span.py:294-309` | `anchor_status_of`（接受 `anchor_status` 或 `status`，三值强校验） |
| R5 | `u2_annotation_span.py:312-353` | `anchor_content_fingerprint` / `anchor_canonical_payload` / `anchor_basis_hash` |
| R6 | `modules/模块2_状态投影引擎/u2_state_projection.py:240-262` | 事件 → checkpoint upsert（status/evidence_ref/handover_sections 整体覆盖） |
| R7 | `modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:604-720` | `reconcile_from_fold`（源 A 声明 vs fold 证据，fail-closed） |
| R8 | `u2_upgrade_reconcile.py:402-500` | legacy 三方对账 `reconcile_anchors` |
| R9 | `u2_upgrade_reconcile.py:1288-1408` | `produce_write_before_decision`（写前分级闸门） |
| R10 | `modules/模块0_核适配层/b7_worker.py:411` | worker 每轮 `scan_anchors()` |
| R11 | UI：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:706`（`anchorPath`）、`…/messageStreaming/callbacks/subagentCallbacks.ts:463,508`、`modules/模块12_集群树可视化/src/view/types.ts:80` | subagent-finish 的 `anchorPath` 投影（**路径字符串**，非内容读取） |

---

## 2. 文件形态与字段（实测）

### 2.1 顶层字段（全样本一致，仅 5 个）

```json
{ "id": "...", "status": "已闭合|未闭合|当前不可判定",
  "evidence_ref": "<事件 id 或空串>",
  "handover_sections": { 16 字段 },
  "updated_at": "<ISO8601 带时区>" }
```

`handover_sections` 16 字段：`process` / `handover_status` / `final_result{verification_conclusion, artifact_list, content_fingerprint}` / `progress` / `rationale` / `closed_items` / `open_items` / `undecided_items` / `next_steps` / `fallback_points` / `decision_basis` / `excluded_alternatives` / `contract_version` / `closure_criteria{file_exists,tests_passed,review_records}` / `evidence_refs` / `dependency_notes`（定义见 `u2_state_projection.py:265-311`，校验见 `u2_closure_validation.py:238-307`）。

**缺失字段**：顶层 `schemaVersion`（仅嵌套 `contract_version="2.0.0"`）、`authority` / `source`、`generation`、`supersedes`、`created_at`、`scope` / `subject`、`lifecycle` / `tombstone`。

### 2.2 取值分布（全量 86；B7 索引只读查询）

| 维度 | 分布 |
|---|---|
| status | `当前不可判定` 74 / `未闭合` 8 / `已闭合` 4 |
| handover_status | 抽样 8 例全部等于 status；未发现二值 |
| content_sha（`anchor_basis_hash`） | 25 个 distinct；**62/86 共享 `69fcde9fb017ea02b19924222c18eb79`** |
| id 形态 | `S2`、`S2:步2`、`S3a:Case6:步1`、`F13:B4:case22-3647282-1`、`T16:4d:probe-homura-boundary-r2-20260905`、`sandbox:sanguo-demo:anchor-01`、`F24:CG:C1:V04-a-3669199` |
| 文件名 vs id | **65/86 不一致**（`:`→`_`，如 `F13:B4:case19-9912697` ↔ `F13_B4_case19-9912697.json`）；21 个一致（无冒号的 id） |
| evidence_ref 空串 | 抽样 8 例中 4 例为空：`S5_test_anchor-01` / `F24_CG_C1_V04-a-3669199` / `Probe_gov-channel-check_anchor-01` / `T16_4d_probe-homura-boundary-r2-20260905`；非空例为 UUID（`S2`/`S2_步2`/`b8_d1_step6`） |
| 已闭合 4 例 | `S2:probe`、`S3a:Case6:步1`、`S3a:Debug:submit-entry-01`、`T16:4d:probe-homura-boundary-r2` |
| 同义重复对 | `T16:4d:probe-homura-boundary-r2`（已闭合）与 `T16:4d:probe-homura-boundary-r2-20260905`（未闭合）并存 |

**指纹为什么大面积相同**：`content_fingerprint = MD5(f"{rationale}|{decision}")`（`u2_state_projection.py:283-285`）。`request_checkpoint_anchor` 的 rationale/decision 默认固定文案（`u0…:2995-2996`），故所有该路径锚点必然同指纹 → 指纹不是内容身份，而是「两条固定字符串」的常量。

---

## 3. Anchor 实体模型（逐项实现状态）

| 维度 | 状态 | 证据 |
|---|---|---|
| identity | **已实现（有缺陷）** | `id`（`u0…:689`）+ 文件名 `_safe_ref`(:627-629,697)；索引键回落 `payload.id or stem`（`b7_readmodel.py:886`）。映射非单射（`:` 与 `_` 归一），无冲突检测 |
| scope | **完全缺失** | 无 stage/session/task 字段；仅靠 id 字符串约定（madoka 只校验 target 非物理路径：`modules/模块3_控制面闸门/madoka_orchestrator.py:121-137`） |
| subject | **完全缺失** | 文件不记录被声明主体，只有 `id` 自指 |
| generation | **完全缺失** | 文件无版本/代际；`b7_protocol.py:493-554` 的 `generation` 是桥 tick 计数，与锚点无关 |
| status | **已实现** | 三值枚举（`u0…:1730`、`u2_annotation_span.py:294-309`、`u2_closure_validation.py:295-297`） |
| evidence | **部分实现** | `evidence_ref` 单事件 id（`u0…:691`，常为空）；`evidence_refs` 数组多由事件推导（`u2…:309`），非独立证据链；无 evidence 校验 |
| authority | **完全缺失（仅事件侧有 source）** | 文件无授权者/来源；来源只存在于 U1 事件 `source`（`u0…:1788-1790`），文件本身无法自证「谁授权」 |
| lifecycle | **完全缺失** | 无 created/active/reopened/superseded/archived/quarantined 状态位 |
| supersedes | **完全缺失** | 无前驱指针；纠正靠新 id 另开文件（见 §5-C） |
| content hash | **已实现但退化** | `final_result.content_fingerprint`（`u2…:283-285`）+ 回退规范 JSON SHA-256（`u2_annotation_span.py:341-353`）；62/86 撞同一指纹 |
| timestamps | **部分实现** | `updated_at`（`u0…:693`）；无 `created_at`；**mtime 被当作事实判据**（`u0…:2897-2910`） |

> 结论（实体层）：当前文件是「**单一 id + 三值声明 + 模板化交接体**」的扁平快照，**不具备**版本、授权、前驱、生命周期四要素，因此无法在文件层表达「同一检查点的第 N 次状态」「谁授权」「取代了谁」。

---

## 4. 状态机：实际支持哪些迁移

**代码里根本不存在状态机**。落盘只有一处语义：用新 payload 覆盖同名文件。

- 覆盖写：`u0_governance_consumer.py:698-699`（`open(path, "w")`，无 `os.replace`、无临时文件、无 fsync、无「读旧状态 → 校验迁移合法」）。
- 写前判定只看**账本事件**，不看**文件旧状态**：`produce_write_before_decision` 仅 `replay(checkpoint_ref)`（`u2_upgrade_reconcile.py:1344-1369`），无 `get_anchor` 调用。
- 默认 real 路径（W3）**完全不调用**写前判定（`u0…:845-961` 无 `produce_write_before_decision`）；判定只在 W1 direct 路径生效（`:647`）。

| 迁移 | 是否被阻止 | 证据 |
|---|---|---|
| created（首次写入） | 不设门槛；T0 对齐现状一律 allow | `u2_upgrade_reconcile.py:1383-1385` |
| 未闭合 ↔ 当前不可判定 | 允许（T0 align） | `u2_upgrade_reconcile.py:1275,1383-1385` |
| → 已闭合（无支撑） | direct 路径 escalate 拒写；**real 路径无闸门，照写** | 闸门 `:1392-1394` vs real 路径无调用 `u0…:845-961` |
| 已闭合 → 已闭合（反复重写） | 有账本闭合事实时 T0 allow；无事实时 escalate | `u2_upgrade_reconcile.py:1277-1282` |
| 已闭合 → 未闭合/不可判定（撤销） | 有闭合事实时 deny；**账本未注入且非「已闭合」时 decision=None → 放行** | `u2_upgrade_reconcile.py:1389-1391`；`u0…:649-660` |
| 同 id 覆盖（任何旧内容） | **不阻止、无 CAS** | `u0…:698` |
| reopen / supersede / archive / quarantine | **不存在**（无枚举、无字段、无端点） | 全仓无对应状态；`_QUARANTINE` 仅存在于 B7 索引库修复（`b7_readmodel.py:438`），非锚点语义 |
| delete（删锚点） | **允许**（Homura 属主例外），无墓碑/无事件强制 | `a3_declaration.py:142-146` |

**非法迁移实例（未被阻止）**

1. `T16:4d:probe-homura-boundary-r2`（已闭合）与 `…-r2-20260905`（未闭合）同时存在 —— 同一语义检查点两个相反声明，无 supersedes/唯一性约束（B7 索引同时收录）。
2. `S2_步1` / `S2_步2` 于 2026-10-21 22:14–22:15 被重写（`S2_步2.json` `updated_at=2026-10-21T22:14:39`，目录 mtime 22:15），而其余 `S2_步3..步9` 停在 2026-10-15 —— 同 id 原地覆盖，无旧版本可回溯。
3. `_settle_pending_anchors` 以 `mtime >= pending["time"]` 判「已写」（`u0…:2910`）；外部 touch/重写同 id 文件即可让兜底误判为已完成 —— 时序判据而非状态判据。

---

## 5. 反例清单（含实例与证据）

**A. 同 id 多义（命名空间混用）** `[产品缺陷]`
`checkpoint_ref` 同时承载：逻辑锚点（`S2:步2`）、permission 请求 id（`per_fe0745d39001XVgVIy8fREBnkB`）、上交生命周期键（`submission:<id>`，`u0…:1786`）。U1 中带 checkpoint_ref 的 960 个值里 **940 个无对应锚点文件**，绝大多数是 `per_*`（`u3_control_plane_gate.py:154` 把 `context.request_id` 直接写入 `checkpoint_ref`）。同一字段三种语义，任何「按 ref 关联」都先验不可靠。

**B. 重开（无 reopen 语义）** `[设计缺失]`
`S2:步1..步9` 为 9 个不同 id 的平级文件；其中步1/步2 被原地重写（见 §4-2）。「重开同一检查点」在模型里只能表现为**覆盖**或**换名新建**，不存在「第 2 代」。

**C. 纠正（无 supersedes）** `[设计缺失]`
`T16:4d:probe-homura-boundary` → `…-r2` → `…-r2-20260905` 三文件三代并存，互相之间无前驱指针；`r2` 已闭合、`r2-20260905` 未闭合，读侧（`read_anchor_states`）会同时上报两个互斥状态。

**D. 删除（无墓碑）** `[设计缺失]`
delete 在声明层对 Homura 放行（`a3_declaration.py:146`）；U1 历史中出现 `S3b_step4r7` 锚点缺失的记录（GN-004 结论称「`.anchors/` 下亦无 `S3b_step4r7` 锚点」，见 events 中 `step4r7` 上交结论）。删除后无 tombstone、无 `deleted_at`，对账侧只能看到「文件消失」。

**E. 孤儿（有文件无事件）** `[数据债]`
86 个锚点中 **66 个**在 U1 中不存在同 ref 的 `checkpoint_ref` 事件。例：`F13:B4:case19-9912697`、`F13:B4:case22-3647282-1/-2`、`F13:B5:case34-r1-7148020-a`、`E28:r2:webfetch-repro`。这些文件无法由事件流复算来源。

**F. 幽灵（有事件无文件）** `[产品缺陷/数据债]`
940 个 ref 有事件无文件，主体为 `per_*`；真正的「锚点域事件无文件」当前为 0，因为**账本中 `【锚点域】` 标记事件总数为 0**（见 §6-②）。所以现状不是「幽灵锚点多」，而是**锚点身份与权限请求身份混在同一键空间**，使「幽灵」判据本身失真。

**G. 同 content_sha 不同 id（占位模板批量复制）** `[产品缺陷]`
**62/86** 文件共享指纹 `69fcde9fb017ea02b19924222c18eb79`。实证：`S2.json`（id `S2`）与 `b8_d1_step6.json`（id `b8_d1_step6`）指纹完全相同（两文件 `final_result.content_fingerprint` 逐字相同），且 `handover_sections.excluded_alternatives` 均为「…无记录排除方案（B1 推导占位）」。根因：`_homura_write_prompt` / `_write_checkpoint_anchor` 用 `_build_handover` 从两条事件字符串重建全文（`u0…:710,681`），上交信封里的真实 16 字段被丢弃（`u0…:2101-2110`）。后果：`anchor_basis_hash` 撞值 → `ref_fold.anchor_hash` 对 62 个 ref 写同一值（`b7_readmodel.py:893,913`），B7「依据区间」失去区分力。

**H. status 与 handover_status 漂移** `[当前不可判定]`
抽样 8 例全部一致（`S2`/`S2_步2`/`S5_test`/`F24`/`b8`/`Probe`/`T16`×2）；未做 86 例全量逐字段比对（时间窗内未完成），故仅能判「抽样未见」，不得判「全量无」。

---

## 6. 判定：锚点是快照、声明还是事实？

**判定：当前锚点是「声明」（declaration），且是一个被模板重建过的、不忠实于提交内容的声明；既不是事实，也不是可信快照。** 证据如下，逐条可复算：

① **4 个「已闭合」没有任何治理裁决支撑。** 对 `S2:probe`、`S3a:Case6:步1`、`S3a:Debug:submit-entry-01`、`T16:4d:probe-homura-boundary-r2` 回放 U1：**全部命中事件的 `source` 均为 `系统自动`**，内容为 B7 自动注记（「锚点变更检测：无对应事件流操作，疑似人类介入或外部变更」「B7 依据注记：UNVERIFIED」），没有任何 `人类裁决 / 规则引擎 / GN-004` 的 `permission_裁决` 或 `审查_结论` 事件为这些 `已闭合` 背书。故「已闭合」只是文件自称。

② **账本中 `【锚点域】` 标记事件总数 = 0。** 对 `events.jsonl` 原文计数 `【锚点域】` 得 0（代码应在 anchor 批准时写入该标记：`u0…:1815-1821`）。这意味着写前闸门的「事实来源」（`u2_upgrade_reconcile.py:1219-1266` 只认带标记的显式裁决）在当前账本上**恒为空**——即系统自己承认「现有锚点声明都不构成事实」。

③ **事实层所需的三要素在文件侧根本不存在。** 无 authority（谁授权）、无 generation（第几代）、无 supersedes（取代谁）；`evidence_ref` 四成抽样为空。没有这三项，文件无法证明自身是「被治理裁决产生的事实」，只能证明「某写入者写了这几个字」。

④ **默认写入路径绕过唯一的事实闸门。** 写前判定只挂在 direct 路径（`u0…:647`）；默认 `homura_mode="real"`（`:215`）经 `_spawn_homura` 直接让 Homura「原样写入」（`:724-726`），子代理侧没有 `produce_write_before_decision` 工具面。故「声明 ≠ 事实」的判别在真实运行路径上**不生效**。

⑤ **内容不是提交内容的快照。** anchor 上交的 `payload["anchor"]`（含完整 16 字段、`evidence_refs`、`closure_criteria`）在 `_dispatch_homura_for_submission` 被丢弃，只保留 `handover_status`（`u0…:2101-2110`），其余由 `_build_handover` 用 `what/why` 两条字符串生成占位（`u2_state_projection.py:286-311`）。文本中「B1 推导占位」即其自证。62/86 同指纹是该机制的直接产物。

**旁证（装置层）**：B7 读侧把 `payload.id` 当索引主键（`b7_readmodel.py:886`），而缓存命中要求 `ref == stem`（:889）；65/86 文件名与 id 不一致 → 这些 ref **每轮扫描都重算 hash 并重写行**，索引「缓存」对多数锚点失效。这是取证装置的性能/一致性缺陷，不是产品语义，但会放大上述数据债的观感噪声。

---

## 7. 结论与建议方向（诊断，不闭合）

1. **锚点本体应显式区分「声明 / 证据 / 事实」三层**：文件只存声明；事实必须由带来源的裁决事件 + 授权者 + 代际号可复算；当前把三者压在同一个 JSON 里，导致「写进去就是状态」。
2. **必须补 identity 的单射与命名空间隔离**：`checkpoint_ref` 不得复用作 permission 请求 id（现 `u3…:154`）；文件名映射需可逆或强制 id==stem。
3. **必须补状态机与代际**：至少 `open/closed` 迁移须比对旧文件状态（CAS/expected_generation），并禁止同 id 无声覆盖；删除须留 tombstone。
4. **写前闸门必须覆盖 real 路径**：否则分级闸门（T0/T1/T2）只在测试用的 direct 模式成立。
5. **内容指纹必须覆盖真实内容**（含 id、status、关键交接字段），不能是 `MD5(rationale|decision)`；否则 62/86 撞值使 B7 依据区间失效。
6. **提交内容必须落盘**：anchor 上交的 16 字段应原样持久化（含 `evidence_refs`/`closure_criteria`），不得由 `what/why` 重建占位。

---

### 附：本报告证据复算方式（只读）
- 全量状态/指纹：`sqlite3 file:modules/模块0_核适配层/data/b7/readmodel.sqlite?mode=ro&immutable=1` → `select anchor_status,count(*) from anchor group by 1`；`select content_sha,count(*) from anchor group by 1`。
- ref↔stem 差：`select ref,path from anchor` 逐行取 basename 比对（结果 65/86）。
- 事件侧：`modules/模块1_治理事件日志/data/events.jsonl` 逐行 JSON 解析，按 `checkpoint_ref` 聚合；`【锚点域】` 原文计数 = 0。
- 样本原文：`.anchors/S2.json`、`S2_步2.json`、`b8_d1_step6.json`、`S5_test_anchor-01.json`、`F24_CG_C1_V04-a-3669199.json`、`Probe_gov-channel-check_anchor-01.json`、`T16_4d_probe-homura-boundary-r2-20260905.json`、`S3a_Case6_*`。
