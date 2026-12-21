# BP · V3 裁决落账（v3_record）

> **性质**：裁决**落账**（decision → 落点 → 影响 → 回滚）。落账执行：F701-a BP lead。
> **裁决主体**：人类（2026-11-15，全部 A）。
> **与 `v3/decision_record.md` 的关系**：那份是**同批落账的更早副本**（含 V2=A 的表述）；本文件为**当前权威口径**（V2 = `awaiting_human`），差异见 §三，**不静默改既有产物**。
> **边界**：本轮**不写产品码**、**public 零写入**；BP-1 仍 `未证明`（独立复核未回）。

## 一、八项裁决逐条落账

| # | 决策 | 裁决 | 落点（本支线产物） | 影响 | 回滚 |
|---|---|---|---|---|---|
| **1** | list / children | **直连核**（桥不建树） | `mapping/mapping_table.json` → `INV-10`；`consumers/update_plan.md` → C-07b `保持`；`write_surface_proposal_v2.md` → 无 children 代理 | BP 无树构建工作；`VC-BP-*` 不覆盖树 | 重开 V3（不在 BP 内私建代理） |
| **2** | AEP 暴露 | **不暴露** | `write_surface_proposal_v2.md` → 无 `/aep/*` | 无新增管理面 | 不注册即回到现状 |
| **3** | `/healthz` | **只读**（不改写） | `write_surface_proposal_v2.md` → `_handle_healthz` 零改动 | 观测面不变 | 无需回滚 |
| **4** | `fencing_token` | **允许 `null + reason=not_projected`** | `mapping_table.json` → `TV-15` / `SS-13` 备注；`blockers` 的 B-4 | `/state` 判据读作"字段存在、值可 null"；不把 null 当未实现 | F701 补 readmodel 列后去掉 null+reason |
| **5** | permission / question | **501 fail-closed** | `mapping_table.json` → `BR-08` / `BR-09`；`consumers/update_plan.md` → C-09/C-10 `保持`；写面提案 → **两组 handler 零改动** | 不变更能力 | 新核实现 reply → s0601 + V3 重开 |
| **6** | 原生路由 | `/api/session/{id}/state`、`/api/session/active`、`/api/event`、`message?after_seq` | `write_surface_proposal_v2.md §一`（逐文件/区段）；`consumers/update_plan.md §v2-3`（字段清单） | 旧面（`/api/session/status`、message 默认形状）**冻结不动**；新面 additive | 不注册新路由 |
| **7** | SSE 形态 | **TX 顶层对象**（无 `{data}` 包裹）+ 桥只加 `id:`/`event:` 帧头 | `mapping_table.json` → TE 行的 native target 均为顶层键；`golden/native/*` 通过 TX 校验器 | `confirmed_at` 只能取 TX `confirmed_at`（`appended_at_ms` 不存在） | native 组件异常 → 切 compat |
| **8** | 语义默认 | **默认 `compat`；`native` opt-in** | `mapping_table.json.flags` → `default_semantics=compat`、`native_opt_in_flag=EUREKA_BRIDGE_SEMANTICS`；`INV-9` | 旧消费者零改动（见消费者计划） | 删除开关即回默认 compat |
| **V2** | 终止事务契约 | **`awaiting_human`**（未冻结） | `mapping_table.json.source_contracts.public_landing = NOT_LANDED` | **契约未冻结**；BP-2..8 产品码 `BLOCKED(gate)` | 保留草案；不得实现先跑 |

> 裁决 6/7 的"落点"分工：**路由清单在写面提案**（表不含路由表），**字段映射在映射表**——两者是互补而非重复。

## 二、落点覆盖核对（每项都能一跳可达）

| 决策 | 映射表 | 消费者计划 | 写面提案 v2 | 其他 |
|---|---|---|---|---|
| 1 children | INV-10 | C-07b | 无 children 路由 | — |
| 2 AEP | —（无字段） | — | 无 `/aep/*` | — |
| 3 healthz | — | — | 零改动 | — |
| 4 fencing null | TV-15 / SS-13 | — | B-4 | golden `native_no_terminal`（值为 null） |
| 5 perm/question | BR-08/09 | C-09/C-10 | 零改动 | 代码事实 `u0_kernel_adapter.py:1253/1320/1352` |
| 6 routes | （路由不在表） | §v2-3 字段清单 | §一 P-2 | — |
| 7 SSE 顶层 | TE 27 行 native=顶层键 | C-01 | P-2 `_handle_sse`/`id:` 保留 | golden native |
| 8 默认 compat | flags + INV-9 | 全表（旧面不改） | 开关单点 | B-7（开关尚不存在） |

## 三、与既有产物的**不一致清单**（只登记，不静默改）

| id | 不一致 | 证据 | 建议处置（须 PL/后续批确认） |
|---|---|---|---|
| **I-1** | `mapping_table.json.status` 与生成的 `mapping_table.md` 均写 **"V2 人类已批准（2026-11-15）"**；**现行权威口径 = `awaiting_human`** | `mapping_table.json.status`；PL 本轮口径 | **不得由本叶改表**；建议下一批用生成器 PATCH `status` 为 `V2=awaiting_human · public 未落盘`，并在 §变更区留痕 |
| **I-2** | `mapping_table.json.blockers` 只有 **B-1..B-4**；`v3/decision_record.md §八` 有 **B-1..B-7** | 两处 JSON/MD | 建议把 B-5（`status=none` 需 `scope.targets>=1`）、B-6（children 端点未证）、B-7（开关不存在）补进表（PATCH） |
| **I-3** | 映射表**不含路由清单**（D4 落在写面提案） | 表结构 | 非缺陷；已在 §二 交叉引用登记；若 VERIFY 要求"单一文件含全部 V3 落点"，可另加 `routes` 段落 |
| **I-4** | `flags.native_opt_in_flag` 记的是**应有开关名**，但代码中**不存在**该 env（B-7） | `grep EUREKA_BRIDGE_SEMANTICS modules/模块0_核适配层/*.py` → 0 | 建议表加 `flag_present:false`，避免被读成"已实现" |
| **I-5** | `v3/decision_record.md`（早副本）写 **"V2 = A 已批"**；与现行 `awaiting_human` 冲突 | 两文件对照 | 以本文件 §一 V2 行为准；早副本保留为历史，不覆盖（append-only），在 §变更区标注 |
| **I-6** | 映射表**类型占位**：internal 38 行 `type="any"`；TE `payload` 写 `object|null`，而 schema 允许任意 JSON 类型（`array|boolean|number|object|string`） | PL verifier 辅助产物 `bp/verify/field_diff.json` → `placeholder_any=38`、`schema_broader_than_spec=1` | 下一批 PATCH：internal 填精确类型；`payload` 类型对齐 schema（或改 `any`） |
| **I-7** | **nullable 标志与 schema 不符（TE 3 项）**：`executor_shard_id` 表=False/schema=True；`causation_id` 表=True/schema=False；`correlation_id` 表=True/schema=False | 同上 → `nullable_mismatch=3`（consumer 面） | 下一批 PATCH 三处；**不得**据此改 golden（golden 由 TX 校验器验过） |
| **I-8** | 处置词表**多用 `additive`**（BR-03/BR-05），而 BP `spec §3.1` 七值无 `additive` | 同上 → `disposition_used_not_in_spec=["additive"]` | 两种合法收敛：① PL 批准把 `additive` 纳入词表（改 spec）；② 表内改用 `preserve/derive` 并备注 additive 语义。**须 PL 裁**，不静默改 |
| **I-9** | PL 分派的独立复核 **case = `BLOCKED`**：`whole_timeout_s=300 > 120` 且未带 `--approved-overrun` | `bp/verify/run_20261115/summary.json`（`counts.BLOCKED=1`，`exit_code=2`） | 复核**未完成** ⇒ BP-1 只能 `未证明`；复跑需 `--approved-overrun --approval-ref` 或降 `whole≤120` |

> **纪律句**：以上差异**不在本轮静默修改**（避免出现"表随者改"的假一致）。修复走下一批生成器 PATCH + 复核。
> **关于 `field_diff.json`**：它由 PL 复核叶的辅助脚本产生（`verify/build_field_diff.py`），**不是**复核结论（复核 case 被 BLOCKED）；本文件只把它当**只读差异线索**引用。

## 四、映射表已正确反映的项（核对通过）

| 项 | 证据 |
|---|---|
| D2 `fencing_token` 可 null+reason | `TV-15` / `SS-13` 备注含 `not_projected` |
| D1 children 直连 | `INV-10` = "children/list 直连核；桥不建第二树路径" |
| D3 501 | `BR-08`/`BR-09` 备注 "新核 501 fail-closed（不合成）" |
| D4.1 / D5 默认 compat | `flags.default_semantics=compat`、`INV-9` |
| 单一真相 | `flags.second_write_path=false`、`second_db_or_truth=false`、`INV-5` |
| `idle` 不蕴含 terminal | `INV-2`、`BR-04` 备注 |
| `accepted≠confirmed` | `INV-3`、TE-17/TE-20、TV-13 备注 |
| C-1（`idle_confirm`） | `INV-4` + 红先证 `RF-4` |

## 五、三值

| 对象 | 值 |
|---|---|
| V3 落账 | `已证明`（八项 + V2 均有落点/影响/回滚） |
| 落点一致性 | **`未闭合`**（I-1..I-9 待 PATCH / 待裁；不静默改） |
| BP-1 | `未证明`（独立复核 case `BLOCKED`，见 I-9；public 未落盘） |
| BP 实现 | `未开始`（`BLOCKED(gate)`） |

> **边界句**：**BP 未实现、未闭合；public 零写入；F701-a 未闭合；R14 未跑。**

---

## 六、PATCH 后状态更新（2026-11-15 第三批，append-only）

| 项 | 原 §三 状态 | 现状态 |
|---|---|---|
| I-1 status | 待 PATCH | **已 PATCH**（`V2=awaiting_human`） |
| I-2 blockers | 待 PATCH | **已 PATCH**（B-1..B-7） |
| I-4 开关 | 待 PATCH | **已 PATCH**（`flag_present=false` + note） |
| I-6 类型占位 | 待 PATCH | **已 PATCH**（说明 + `type_placeholders`） |
| I-7 可空性 | 待 PATCH | **已 PATCH**（executor T / causation F / correlation F；`conflict=E-9`） |
| I-3 路由不在表 | 保持 | **保持**（交叉引用） |
| I-5 早副本冲突 | 保持 | **保持**（历史；以本文件为准） |
| I-8 `additive` | 待裁 | **已裁**：纳第 8 值（**D-4**），落 `mapping_table` 词表 |
| I-9 独立复核 | BLOCKED | **仍开放**：PL 复核 2 未回 PASS |

- 明细与复算：`mapping/PATCH_20261115.md`。
- 重跑：`BP1-GOLDEN-R3` / `BP1-REDFIRST-R3` 均 `PASS`（120/120/30/30，九件套齐）。
- **BP-1 仍 `未证明`**（I-9 + public 未落盘）；**BP 未实现**。
