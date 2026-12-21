# V2 包：终止事务契约冻结（人类裁决材料 · **TX-1 停在 V2 门**）

> **提交者**：F701-a-TX lead（中层）
> **日期**：2026-11-15
> **状态**：`BLOCKED(governance_unreachable)` —— 人类 **V2 = A 已批准**（逐条落账见 §零）；草案已按裁决更新并通过离线两跑；**但治理服务不可达，`public/` 零写入、契约未冻结**（`GOVERNANCE_SUBMIT_ATTEMPT.md`）。
> **不变量**：本包不宣称 TX/F701-a 闭合；R14 仍外置。

## 零、裁决落账表（决策 → 文件 → 断言 → 状态）

| 决策 | 落点（文件/区段） | 机判断言 | 状态 |
|---|---|---|---|
| **V2 = A**（7 schema + pyi 2.1.0） | `schema/*.schema.json`（7）、`pyi_diff_proposal.md`、`S0601_PACKAGE.md` | schema 自校验 7/7；`G1/G2` | 已落草案；**public 未落**（BLOCKED） |
| **D1 = 256**（set 上限） | `termination_request` set branch `ids.maxItems=256`；`terminal_transaction` set branch `ids/resolved_targets ≤256` | `R12`（257 必红）+ `G21`（256 合法） | ✅ |
| **D2 = best_effort 关闭** | 两处 `cascade.on_missing` enum=`["fail_closed"]` + `x-reserved-values:["best_effort"]` | `R13`（best_effort 必红）+ `G21` | ✅ |
| **D3 = 600000** | `termination_request.deadline_ms.maximum=600000` | `G21`（600000 合法 / 600001 拒） | ✅ |
| **D4 = conflict_scope 可选** | `terminal_error.conflict_scope`（nullable enum，非必填） | `G4`（非法码/情形拒） | ✅ |
| **D5 = all-required + 显式 null** | 五对象全字段 required；nullable 用 `["string","null"]` 等 | `G10`（accepted 事务 10 字段显式 null）+ `x-v2-decisions` | ✅ |
| **D6 = `scope.targets[]` required** | `terminal_view.scope.required += targets`；`uniqueItems:true` | `G4`（r4 dup / r3 内嵌）+ `G17/G18` | ✅ |
| **D7 = 不加新成功码** | `terminal_error` code enum 仍 20；`TX_ACCEPTED ⇒ state=accepted ∧ terminal_ref=null` | `G7`（20/20）+ `R4`（accepted+confirmed 必红） | ✅ |
| **Q3 = B（C-1 锁定）** | `validate_contract.native_confirm_evidence_errors`；`c1_idle_confirm_lock.md`；`fixtures/c1/**` | `R14`（idle_confirm 作 native confirmed 必红）+ `G20` | ✅ |
| **E-1 = A（先修 fence）** | `test_reports/f701a/tx/fence/audit.md` | 审计结论：缺陷在 opencode 基线；新核已显式失败 | 方案已出，**fence 未修** |
| **治理不可达** | `GOVERNANCE_SUBMIT_ATTEMPT.md` | `governance_query` 返回 `Unable to connect…` | `BLOCKED(governance_unreachable)` |

> **口径**：✅ = 裁决已落进草案且有机判证据；**不等于契约已冻结**（冻结需 public 落位 + V2 记录可被治理层读取）。

## 〇·附、请裁决什么（一句话）

批准/修正 `public/schema/terminal/` 1.0.0 新契约族 + `U0_kernel_adapter.pyi` 2.0.0→2.1.0（MINOR），作为 F701-a 终止事务的公共权威；批准后由 Geass 走 s0601 落盘。

## 二、交付内容（草案路径 → 目标公共路径）

| # | 草案（已落盘，证据域） | 目标公共路径 | 版本 |
|---|---|---|---|
| 1 | `test_reports/f701a/tx/contract/schema/termination_request.schema.json` | `public/schema/terminal/termination_request.schema.json` | 1.0.0（新增） |
| 2 | `.../schema/terminal_transaction.schema.json` | `public/schema/terminal/terminal_transaction.schema.json` | 1.0.0（新增） |
| 3 | `.../schema/terminal_event.schema.json` | `public/schema/terminal/terminal_event.schema.json` | 1.0.0（新增） |
| 4 | `.../schema/terminal_view.schema.json` | `public/schema/terminal/terminal_view.schema.json` | 1.0.0（新增） |
| 5 | `.../schema/session_state_view.schema.json` | `public/schema/terminal/session_state_view.schema.json` | 1.0.0（新增） |
| 6 | `.../schema/terminal_error.schema.json` | `public/schema/terminal/terminal_error.schema.json` | 1.0.0（新增） |
| 7 | `.../schema/terminal_error_codes.schema.json` + `.../error_codes.json` | `public/schema/terminal/terminal_error_codes.schema.json` + `terminal_error_codes.json` | 1.0.0（新增） |
| 8 | `.../pyi_diff_proposal.md` | `public/interface_stub/U0_kernel_adapter.pyi`（追加类型/函数，既有符号零改） | 2.0.0 → **2.1.0（MINOR）** |
| 9 | `.../CHANGELOG_entry_proposal.md` | `public/schema/CHANGELOG.md`（追加一条）+ `public/schema/terminal/CHANGELOG.md`（族内） | — |
| 10 | `.../validate_contract.py` | `public/schema/terminal/validate_contract.py`（**规范性语义校验器**：schema + 时间顺序 + 计数/集合不变量） | 1.0.0（新增） |

**配套（非公共契约，随包提交）**：`state_machine.{md,json}`、`oracle/transitions_expected.json`、`examples/**`（10）、`fixtures/invalid/**`（29）+ `fixtures/semantic/**`（4）、`scope_cascade_matrix.md`、`time_semantics.md`、`fencing_lease_write_rights.md`、`consumer_matrix.md`、`schema_version_policy.md`、`alignment_existing_termination_contracts.md`、`tests/tx1_contract_redgreen.py`、`validate_contract.py`。

> **集成约束（必须随 s0601 公告）**：七份 schema 的 `$id` 采用 `urn:eureka:terminal:<kebab>:1.0.0`；`session_state_view.terminal` 以 `$ref` 指向 `urn:eureka:terminal:terminal-view:1.0.0`（单一源，禁手抄）。**裸 `jsonschema.Draft7Validator` 未注入 registry 时会立即抛 `Unresolvable`（实测 0.02s，fail-stop，不发远程请求）**；下游必须用 `validate_contract.validate_payload()`（内置本地 Registry），**禁止吞异常当通过**。

## 三、s0601 变更清单（文件 / 版本 / 影响面 / 回滚）

| 文件 | 动作 | 版本 | 影响面（必须同步） | 回滚 |
|---|---|---|---|---|
| `public/schema/terminal/**`（7 文件） | **新增** | 1.0.0 | U0 适配层（4 新函数）、BP 映射表、IS 最小终态、INT 三方对账、f39 记录 `confirmedAt` 来源（V3） | 删除 7 文件 + 撤销 CHANGELOG 条 |
| `public/interface_stub/U0_kernel_adapter.pyi` | **追加**（不改既有） | 2.0.0→2.1.0 | U0 实现须匹配 4 新函数签名；旧调用零影响 | 还原至 2.0.0（写前 SHA256 快照） |
| `public/schema/CHANGELOG.md` | 追加 | — | 记录 + 回滚锚 | 撤销该条（保留历史） |
| `public/schema/terminal/CHANGELOG.md` | 新增 | 1.0.0 | 族内逐文件影响/测试/回滚 | 随族删除 |

**零改动确认**：`schema/subagent/**`（f39 2.0.0 族）、`schema/ide_panel/**`、`schema/blackbox/**`、`schema/anchor/**`、`schema/undo/**`、`schema/capability/**`、`config_template/**` 不触碰。

## 四、裁决选项（选择题；禁填空）

> **已裁决（2026-11-15 人类）**：**Q1 = A**；**D1=256 / D2=best_effort 关闭 / D3=600000 / D4=conflict_scope 可选 / D5=all-required+显式 null / D6=`scope.targets[]` required / D7=不加新成功码**；**Q3 = B**（V3 前锁 C-1）。本节保留原选项原文（append 留痕），落账见 §零。

**Q1 — 契约整体处置**

| 选项 | 含义 | 影响 |
|---|---|---|
| **A** | 按草案批准（7 文件 1.0.0 + pyi 2.1.0 MINOR） | 最快进入 TX-2；草案已通过离线红先证 |
| **B** | 要求修正（请在 Q2 指出必须改的条目） | 返回 TX-1 修订，V2 重开；TX-2..7 继续等待 |
| **C** | 只批核心三件（`terminal_event`/`terminal_view`/`session_state_view`），其余延后 | 可先解 BP 阻塞；TX-2 写入契约不完整 → 风险：实现先行 |

**建议 A**，理由：契约层小、可离线验证、下游 BP 被 `TX-CP1` 硬门阻塞。

**Q2 — 五项开口（逐项选择；括号内为草案值）**

| # | 开口 | 选项 | 建议 |
|---|---|---|---|
| D1 | `set` 的 `ids` 数量上限（草案：无上限，只在文中提 256） | ① 256 ② 1024 ③ 不设上限（运行期护栏兜底） | ①（与压测并发上限对齐，防隐式大 scope） |
| D2 | `best_effort` 是否 v1 开放（草案：schema 允许、运行期开关默认关） | ① 保持关闭 ② 开放 ③ 从 schema 删除 | ①（T-A6：先精确 scope） |
| D3 | `deadline_ms` 上限（草案：600000） | ① 600000 ② 30000 ③ 由 V2 另定 | ①（有界即可；具体 SLO 归 V4/MB） |
| D4 | `conflict_scope` 字段（草案：可选 enum，用于细化 `TX_CONFLICT_SCOPE`） | ① 保留可选 ② 改为必填 ③ 删除 | ①（纯新增，便于 INT 归因） |
| D5 | "全字段 required + 可空显式 null" 策略 | ① 保留严格 ② 改 optional（省略即 null） | ①（可对账优先；代价=新增字段须升 MINOR） |
| **D6** | **`TerminalView.scope.targets[]`（逐目标状态）设为 required**（相对 TX spec §4.8.4 的 **additive 扩展**） | ① 按草案批准（required）② 改为 optional（仅靠校验器）③ 不引入（回到纯计数） | ①——使「completed ⇒ 全 confirmed」「confirmed ⇒ 无 pending」**可由 schema 直接强制**，消除 4 个反复出现的计数类 HARD；③ 会把 HARD 永久留给语义层 |
| **D7** | 快路径 `accepted→confirmed` 的**成功码** | ① 维持 `TX_ACCEPTED` 仅表示 accepted（已实现；快路径 confirmed 走 `TX_IDEMPOTENT_REPLAY`/读 `/state`）② 新增 `TX_ACCEPTED_CONFIRMED` 专用码 | ①（不加码；独立复核指出"无专用码"是表达缺口，但不是安全缺口） |

**Q3 — 与既有 f39 终止记录的关系（涉 E1/E2，须显式裁）**

| 选项 | 含义 | 影响 |
|---|---|---|
| **A** | 按本包 `alignment_existing_termination_contracts.md` 的层级判定：TX=核真相、f39=产品收据；`confirmedAt` 由核确认驱动 | 需 V3 在 BP 侧落实映射（`idle_confirm` 禁用等） |
| **B** | 由 V3 统一裁（本包只登记，不在 V2 表态） | TX 契约可先冻结，但 BP 实现前必须解决 C-1..C-4 |
| **C** | 要求 TX 适配 f39 字段（如直接输出 `TerminalRecord` 形状） | **反模式**：产品收据字段（actor/evidence/frameId）将污染核契约 → 建议否决 |

**建议 B**（V2 只冻核契约；C-1..C-4 交 V3），但 **C-1（`idle_confirm` 不得作 native confirmed 依据）必须在 V3 前锁定**，否则 L-2 乐观终止风险。

## 五、证据索引（本包自证）

> **对抗审计轮次**（外置独立叶，`review/A/**`、`review/B/**`）：B 轮 1 报 5 HARD（受理/超时当 confirmed、内嵌视图弱化、两套确认标志、payload 第二真相）→ 已修；轮 2 报 3 新 HARD（内嵌 completed、completed 计数不齐、txn 报告不闭合）→ 已修；轮 3 报 4 新 HARD（内嵌 node 双目标、内嵌计数、非 completed 计数放过、report 与 resolved 不对账）→ 以 **$ref 单一源 + `scope.targets[]` + 规范性校验器** 结构性修复（见 D6）。A 轮 1/2 独立复算：状态机 oracle MATCH、错误码 20/20、复跑 PASS。
> **残余**：需要算术/集合比较的部分**不可能由 draft-07 表达**；现行方案 = schema 强制可表达部分 + `validate_contract.py` 规范性执行 + 测试锁定。若 V2 选 D6③，则该项退回"纸面契约"并必须登记为已知残余。

| 主张 | 证据 | 状态 |
|---|---|---|
| 7 schema 合法（Draft-07 meta 校验通过） | `evidence/TX1-E9-03/.../assertions.json`（G1/G2） | 已证明（离线） |
| 11 合法示例全通过 | 同上 G3 | 已证明（离线） |
| 33 非法 fixture 全拒绝 | 同上 G4 | 已证明（离线） |
| 状态机与人工 oracle 25 对一致（合法 6） | 同上 G5/G6 + `oracle/transitions_expected.json` + `review/A/diff.json` | 已证明（离线，双源） |
| 错误码目录 ↔ 信封 20/20 一致 + retryable 绑定 | 同上 G7/G8/G15 | 已证明（离线） |
| 四时间顺序不变量（正反两侧） | 同上 G9 / R5 / R8 / R9 | 已证明（离线） |
| payload 保留名（任意深度）被拒 | 同上 G13 + `invalid_event_payload_second_truth` / `r2_payload_nested_reserved` | 已证明（离线） |
| 确认标志双向 + 内嵌视图单一源 | 同上 G14 + `$ref`（`session_state_view → terminal_view`） | 已证明（离线） |
| 计数/集合不变量 + 规范性校验器一致性 | 同上 G16/G17/G18/G19 + `validate_contract.py` | 已证明（离线，测试 + 独立执行点） |
| `targets[]` 重复 id / 内嵌视图时间倒序 / `$ref` 集成 fail-stop | 同上 G4（r4 dup）+ R/G16（r4 state time order）+ `review/B/recheck4/**` | 已证明（离线；裸 validator 实测 0.02s 抛错） |
| 判据非恒真（红先证） | 同上 R1–R17（17/17 AssertionError） | 已证明 |
| 器械自检成立 | 同上 `instrument_self_check` SC-1..SC-3 | 已证明 |
| **与真实核 `/state` 字段一致** | **无** | **未证明**（依赖 MB-3 桥探针 + TX-2/3 实现） |
| **`TerminalEvent` 真的可 commit 且 exactly-once** | **无** | **未证明**（TX-2） |

> 口径：本 V2 包只主张**契约层离线可验证部分**；任何"核侧行为正确"的结论均不在本包内。

## 六、未决项（显式，不沉默）

> **已收口（2026-11-15 人类 V2=A）**：§六 1–3 原未决项（set 上限 / best_effort / deadline / conflict_scope / pyi 写法）**已裁决并落账**（见 §零）。以下为**仍未闭合**项。

1. **治理通道不可达** ⇒ `public/` 零写入、契约未冻结（`GOVERNANCE_SUBMIT_ATTEMPT.md`）；恢复后由 Geass 落位并复跑。
2. **f39 关系 C-2/C-3/C-4**（V3）：`confirmedAt` 来源、`scope=set` 兼容映射、`K_target` 对账口径；**C-1 已锁**（`c1_idle_confirm_lock.md`）。
3. **E-1 fence 归属**：缺陷在 opencode 基线（`event.ts:291-293`、`:525-532`）、新核已显式失败；**TX-2 走哪条写路径**需 PL/人类裁（`fence/audit.md §八`）。未定前 TX-2 不得开工。
4. **`R_run`（accept 时仍在运行的意图子集）字段缺失** ⇒ 漏停维度只能 `UNDECIDABLE`；候选 `scope_snapshot.running_at_accept[]`（V2 附加裁决或 V3）。
5. **核侧 `/state` 实际字段集**：待 MB-3 桥探针；若与草案不符，TX-1 需 PATCH/MINOR 回调（不得实现先行）。
6. **下游执行点**：BP/IS/INT 是否接受"必须调用 `validate_contract`"这一契约义务（评审项，非文档项）。

## 七、批准后我（TX lead）会做什么

1. 交 PL → 主线程 → 人类 V2 裁决；
2. 批准后：更新 TX `tasks.md`/`checklist.md`（TX-CP1 记录）→ 通知 `BP`（契约冻结可消费）→ 由 Geass 走 s0601 落 `public/`；
3. 落位后复跑离线契约测试（落位文件哈希比对草案），再进 TX-2（W2）。
