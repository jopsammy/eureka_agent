# 独立盲复核（第二意见）· B1 载荷判定

> 目的：满足「自写脚本/证据须外置独立复核」；复核方为**独立子代理**（fresh context），
> 只给文件路径与 schema/spec 位置，**未告知本叶结论**，只读、不写文件、不起 dev/核/桥。
>
> - `subagent_type`: `general`
> - `actual_agent_id (task_id)`: `ses_e21dcf0abffewkvDKxHDp36my6`
> - 复核方式：自带 Python + `jsonschema 4.25.1`，`Draft7Validator(..., format_checker=FormatChecker())` 逐项求值；
>   并自行阅读 spec 原文判定语义。
> - 状态：`已复核（第二意见）`；不构成契约冻结/闭合声明。

## 复核结论（原文要点）

| # | 载荷 → schema | 独立判定 accepted | 独立判定 spec_violation |
|---|---|---|---|
| 1 | `event_payload_second_truth` → event | true（errors=0） | **true** |
| 2 | `state_running_inner_status_confirmed_false` → state | true | **true** |
| 3 | `state_stopping_terminal_confirmed_flag_mismatch` → state | true | **true** |
| 4 | `error_accepted_but_confirmed` → error | true | **true（带异议，见下）** |
| 5 | `error_stop_timeout_confirmed` → error | true | **true** |
| 6 | `view_pending_verified` → view | true | **ambiguous**（倾向不构成违规） |
| 7 | `request_subtree_report_only` → request | true | **ambiguous** |
| 8 | `nc_txn_accepted_with_terminal_id` → txn | false | 对照正确拒绝 |
| 9 | `nc_error_conflict_terminal_ref_null` → error | false | 对照正确拒绝 |
| 10 | `nc_request_node_with_root` → request | false | 对照正确拒绝 |
| 11 | `nc_event_failed_no_error` → event | false | 对照正确拒绝 |

计数（独立方）：**5 项「接受但违规」**（#1-#5）；**2 项 ambiguous**（#6/#7）；**4 项对照正确拒绝**。

## 与本叶结论的差异（如实登记）

- 本叶把 `view_pending_verified`（H-TV-1）与 `request_subtree_report_only`（H-REQ-1）记为 **SOFT**；
  独立方判为 **ambiguous（倾向不违规）**。→ 分档差异不影响 HARD 结论；H-TV-1 / H-REQ-1 应保持 SOFT/待 V2 澄清，**不应**被当作硬违规。
- 独立方对 `error_accepted_but_confirmed` 提出**有效异议**：
  - 反方读法：§4.2 允许 `accepted→confirmed` 原子快路径，而错误码目录**没有**为「快路径已确认」提供专用成功码；
    `TX_ACCEPTED` 是唯一 202 成功码。若按此读，`state=confirmed` 可能是合理承载，问题降级为「§6.4 文案『未终止』不精确」。
  - 本叶裁定：**仍记为 HARD**，但修法有二选一——
    (a) 禁止 `TX_ACCEPTED` 携带 `state=confirmed`/`terminal_ref`（推荐，最保守）；
    (b) 新增专用成功码承载「快路径已确认」（如 `TX_CONFIRMED`），并把它纳入 code→state 约束表。
    无论 (a)/(b)，当前 schema **缺少 code→state 约束**这一事实成立；只是修复路径不同。
  - 附带确认：`TX_STOP_TIMEOUT + confirmed`（H-ERR-2）**无此歧义**——§4.4 明文禁止，仍为确定 HARD。

## 独立方最不确定项

- #4（`TX_ACCEPTED+confirmed`）的「快路径承载」读法；次不确定 #7（subtree 的 `on_late_child` 是「默认」还是「必须」）。
  → 已在本叶 `schema_holes.md` 与 `second_truth_audit.md` 中按「语义灰区/二选一修法」如实登记，不强行升格。

## 器械与红先证

- 独立方使用 `FormatChecker()` 与无 checker 两种方式，结果一致；其 `accepted` 判定与本叶 `holes_check.py` 的 `observed` **11/11 一致**。
- 本叶 `holes_check.py` 的 SC-1..SC-4 器械自检与 RED/GREEN 两跑制见 `evidence/schema_holes/holes_check_summary.json`。

> 结论：第二意见**支持** 5 个 HARD 载荷洞（其中 H-ERR-1 的修法有二选一），支持 4 个对照正确拒绝；
> 对 2 个 SOFT 的违规性保留（ambiguous）。**不改变 `FAIL` 三值**，但要求把 H-TV-1 / H-REQ-1 的「灰区」属性写清。

---

# 复核轮独立盲复核（第二意见 · 修复后）

> 目的：修复后新发现的 HARD 直接决定 `PASS/FAIL`，故对 R2-6/R2-7/R2-8/R2-1a 再做一次独立盲复核。
> - `subagent_type`: `general`
> - `actual_agent_id (task_id)`: `ses_e21d1d98effeDIN0X8VChkHPph`
> - 方式：fresh context、只读、未告知本叶结论；自带 `jsonschema 4.25.1` + 自读 spec。
> - 状态：`已复核（第二意见）`；不构成契约冻结/闭合声明。

## 独立方结论（原文要点）

| 项 | accepted | spec_violation | 独立判级 |
|---|---|---|---|
| A = `r2_state_terminal_embedded_completed_with_failed` → `session_state_view` | **true** | **true** | **HARD** |
| A 对照：抽出 `terminal` → 独立 `terminal_view` | **false（REJECTED）** | — | 证明「内嵌 < 独立」不对称 |
| B = `r2_view_completed_short_count` → `terminal_view` | **true** | **true** | **HARD** |
| C = `r2_txn_confirmed_short_cascade_report` → `terminal_transaction` | **true** | **true** | **HARD** |
| D = `r2_payload_nested_second_truth` → `terminal_event` | **true** | **true** | **SOFT** |

- 独立方器械自检：A 的内嵌 `terminal` 用独立契约 REJECTED（`scope/failed` 期望 0）；变造 B `failed=1` 同样 REJECTED → 校验器非恒真。
- 独立方计数：**4/4 均为「schema 接受但 spec 违规」：3 HARD（A/B/C）+ 1 SOFT（D）**。
- 独立方对 C 的理由：`children_first` 下父 terminal 必须在所有子目标 confirmed 后提交；confirmed 仅 `ses_root`、`ses_child_a` 无结论，且 `cascade_report` 空 failed/missing = 隐藏未归因目标（§5.2 漏停 / §5.3）。
- 独立方对 D 的保留：按 §4.8.3「不得」可判 HARD，但当前无深合并消费者面，取 SOFT。

## 与本叶复核轮结论的差异（如实登记）

- 本叶初判 R2-8 为 SOFT；独立方判 **HARD**。本叶采纳第二意见，已把 R2-8 升为 **HARD**（durable 事务自证 confirmed 却漏目标 / 可 null report）。
- 其余（R2-6 HARD、R2-7 HARD、R2-1a SOFT）与本叶一致。
- 复核轮最终：**新 HARD 3（R2-6/R2-7/R2-8）**；新 SOFT 5（R2-1a/1b、R2-3a/3b/3c）；原始 HARD 5/5 清零；三值仍 **`FAIL`**。

> 结论：第二意见**支持**复核轮 FAIL 判定；本叶不因「原始 HARD 已清零」而改判 PASS。

---

# 第三轮独立盲复核（第二意见 · 复核轮 3 HARD 修复后）

> - `subagent_type`: `general`
> - `actual_agent_id (task_id)`: `ses_e21c85676ffeMR2fIPGuMfrRYp`
> - 方式：fresh context、只读、未告知本叶结论；自带 `jsonschema Draft7` + 自读 spec + 自读草案测试的语义锁实现。
> - 状态：`已复核（第二意见）`；不构成契约冻结/闭合声明。

## 独立方结论（原文要点）

| 项 | accepted | spec_violation | 独立判级 |
|---|---|---|---|
| A = `r3_state_terminal_embedded_node_two_targets` → state | **true** | **true** | **HARD** |
| A 对照：抽出 `terminal` → 独立 `terminal_view` | **false（REJECTED：targets_total/confirmed 期望 1）** | — | 证明内嵌≠独立 |
| B = `r3_state_terminal_embedded_completed_short_count` → state | **true** | **true** | **HARD** |
| B：`view_numbers_ok(inner)` 若被应用 | **会拒绝（False）** | — | 但草案拒绝侧从不覆盖 state 内嵌 |
| C = `r3_view_confirmed_interrupted_short_count` → view | **true** | **true** | **HARD** |
| C：草案 `scope_numbers_ok` | **不放行拒绝（True）** | — | `<=` + 仅 completed 等式 → 结构性放过 |
| D = `r3_txn_confirmed_zero_target_report` → txn | **true** | **true** | **HARD** |
| D：草案 `txn_numbers_ok` | **不放行拒绝（True）** | — | 不与 `resolved_targets` 对账 |
| E = 注解 `complete == (failed==0 && missing==0)` vs 合法 `stopping_state_view` | — | **true（注解层）** | **SOFT** |

- 独立方对 E：`stopping_state_view`（pending, complete=false, failed=missing=0）使等式为 False → **注解与合法示例冲突**；建议改为单向量 `complete ⇒ failed==0 ∧ missing==0` 并补 pending 例外。
- 独立方对 F（语义锁是否足够）：**不足**——`x-numeric-invariants` 零执行；锁只在测试；拒绝侧仅 `view`/`txn`、不覆盖 state 内嵌；`<=` 放过漏停；无运行期消费者。
- 独立方计数：**A–D 4/4 均为「schema 接受但 spec 违规」**（A 仅在被内嵌时接受；B/C/D 两处均接受）。

## 与本叶结论的差异

- 无实质差异：本叶把 A–D 记为 R3-2..R3-5 四个 HARD；E 记为 R3-A SOFT；F 判「不足」。
- 本叶据此把 **R2-7/R2-8 标为「载荷 FIXED_SEMANTIC / 类 STILL-OPEN」**（语义锁不足以作硬闸门），与独立方 F 结论一致。

> 结论：第三轮第二意见**支持**本叶 `FAIL`；**不得**因「草案测试 PASS」或「原 HARD 已关」改判 PASS。

---

# 第四轮独立盲复核（第二意见 · 结构性修复后）

> - `subagent_type`: `general`
> - `actual_agent_id (task_id)`: `ses_e21bb117cffeg6QkwS4czJ1ydH`
> - 方式：fresh context、只读、未告知本叶结论；自带 `jsonschema 4.25.1` + 实跑 `validate_contract.py` CLI；裸 `$ref` 探测用 8s 子进程 timeout。
> - 状态：`已复核（第二意见）`；不构成契约冻结/闭合声明。

## 独立方结论（原文要点）

| 项 | schema 接受 | validator_ok | spec 违规 | 独立判级 |
|---|---|---|---|---|
| A = `r4_view_duplicate_target_ids` | 是 | **是（ok=true）** | 是（§5.2 目标集/唯一性 + §5.3 完整性） | **HARD** |
| B = `r4_view_targets_confirmed_counts_zero` | 是 | **否（ok=false）** | 是（§5.3 计数须与 targets 一致） | 无缺陷（validator 正确拒绝） |
| C = `r4_state_terminal_time_order` | 是 | **是（ok=true）** | 是（§5.4 时序；应 corrupt+TX_VERIFY_FAILED+unavailable） | **HARD** |
| D = `r4_view_interrupted_all_confirmed_legal` | 是 | 是 | 否 | 合法正例 |

- **C 红归因（独立方）**：同一内嵌 terminal 以 `kind=view` 复跑 → `time order violated`；以 `kind=state` 复跑 → `[]`。唯一差别是 kind 分派 → 缺陷在 state 分支不校验时序（`TIME_KEYS` 无 state，`if kind=="state": return []`）。
- **E 裸 `$ref`**：子进程 8s **TIMEOUT（挂起/远程抓取）**，不是异常、不是静默放行；对照组（仅内部 `#/definitions` 的 terminal_view）秒回 True。两条 fail-open 通道：吞超时/异常、或 URL 可达时拉外部 schema。独立方判 **HARD（外部依赖）**。
- **F 双形状**：view `targets[]`（无 id 唯一性）vs txn `resolved_targets`（`uniqueItems:true`）——同一目标集两种形状、约束不对称，且**无跨对象对账**。独立方判 **HARD**。

## 本叶采纳与差异（如实登记）

- **A（重复 id）**：采纳 **HARD**（本叶 `holes_check.py` 与 CLI 均复现 ok=true）。
- **B（计数 0）**：采纳「**validator 正确拒绝、仅 schema 放行**」→ 本叶记 **SOFT/D6 边界**（不是新 HARD；有强制校验器时 fail-closed）。
- **C（state 时序）**：采纳 **HARD**（本叶同样实测 CLI ok=true；§5.4 应判 corrupt+unavailable）。
- **E（外部 `$ref`）**：采纳 **HARD（集成）**；但精确表述为「**挂起/远程抓取（fail-stop），默认可被配置成 fail-open**」，而非「静默放行」。
- **F（双形状）**：本叶保留 **SOFT**（意图 vs 结果本可两形；真正的缺陷是缺跨对象对账 + view 侧无 id 唯一性，后者已由 A 以 HARD 记）。理由：单文档校验器按 kind 工作，跨对象对账属 INT 职责；把它升为 HARD 会与 A 重复计缺陷。

> 结论：第四轮第二意见**支持**本叶 `FAIL`；新增 HARD 至少为 **R4-A / R4-C / R4-E** 三项。**不得**以「草案测试 PASS」「11 根因 HARD 已关」改判 PASS。

---

# 第五轮独立盲复核（第二意见 · 终态）

> - `subagent_type`: `general`
> - `actual_agent_id (task_id)`: `ses_e21b037dbffeUzCldrccJnzKZO`
> - 方式：fresh context、只读、未告知本叶结论；实跑 schema + `validate_contract.py` CLI；URN 裸 `$ref` 用 8s 子进程 + 网络 monkeypatch。
> - 状态：`已复核（第二意见）`；不构成契约冻结/闭合声明。

## 独立方结论（原文要点）

| 项 | schema | CLI | spec 违规 | 独立判级 |
|---|---|---|---|---|
| A 同 id 同 status | 否（`uniqueItems`） | 否 | 是 | 无缺口 |
| B 同 id 不同 status | **是** | **否**（`ids not unique`） | 是 | **SOFT**（仅 schema 放过） |
| C state 内嵌时间倒序 | **是** | **否**（`time order violated`） | 是 | **SOFT**（仅 schema 放过） |
| D `status=none` + 非空时间 | 否 | 否 | 是 | 无缺口 |
| E `confirmed + failed=1 + complete=true` | **是** | **是（ok:true）** | **是**（违反 schema 自载 `x-numeric-invariant`；注解无任何执行点） | **HARD**（独立方口径） |

- **F（URN）**：裸 `Draft7Validator` → 抛 `_WrappedReferencingError: Unresolvable`（独立方 37ms），不挂起；但**确实发生一次 `urlopen("urn:…")` 调用**（remote-retrieve 警告路径），因 `urn:` 无 handler 本地立即失败、无实际 socket/HTTP。空 `Registry()` → 抛错、零网络。**同 URN 内容 `{"type":"object"}` 的 registry → 静默放过**（连真实 schema 拒绝的载荷也放行）。
- **G**：合法示例 **10/10 CLI PASS**。
- 独立方附注：`VERDICT.md` 第四轮 R4-A 记「schema 接受且 CLI ok=true」已过时——当前 `targets.uniqueItems` 已使 A 在 schema 层拒绝；真正绕过形态是 B（同 id 不同 status）。

## 与本叶终态结论的差异（如实登记）

- **A/D**：一致，无缺口。
- **B/C**：一致，判 **SOFT**（validator 能拦；仅 schema 的下游会漏）。
- **E / R3-A**：独立方判 **HARD**（「声明即约束：schema 自载不变量未被任何执行点执行，且被 CLI 接受的载荷违反」）；本叶判 **SOFT**（该载荷 `targets[].status=failed` / `failed=1` 明示失败，不构成「未确认当确认 / 第二真相 / 假完成」；属注解与 validator 语义不一致）。
  - 本叶终态按自身 HARD 定义给 **PASS**（15 根因 HARD 全关、无新 HARD、示例无误伤），并把该分歧显式登记：**若团队采用独立方的更严口径，唯一阻塞项是 R3-A**。
- **F**：一致——裸/空 registry 抛错（fail-stop），但 `urlopen` 调用会发生（无实际网络 I/O）；宽松 registry 静默放过（SOFT 配置风险）。

> 结论：独立方支持「15 根因 HARD 已关、示例无误伤」；对 R3-A 的 HARD/SOFT 定级与本叶不同。本叶不因独立方口径而改判，但保留分歧，供 TX lead / V2 裁决。




