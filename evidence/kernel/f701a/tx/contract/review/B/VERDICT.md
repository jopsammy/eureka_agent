# F701-a-TX-1 契约草案 · 对抗审计叶 B · 终局判定（VERDICT）

> 角色：F701-a-TX-1 契约的**对抗性审计叶 B**（找洞，不做美化），由 TX lead 拉起。
> 写面：仅 `test_reports/f701a/tx/contract/review/B/**`。未改草案、未写 `public/`、未写 `.eureka/.anchors/`、未起 dev/核/桥。
> 未调用 `question`；本文件不构成人类裁决点，若有裁决需求以闸门包上返 TX lead。

---

## 一、过程（事实与可复算入口）

1. **读全语义真理**：TX spec `.eureka/.anchors/specs/F701-a/subs/F701-a-TX/spec.md`（§4.2/§4.3/§4.4/§5.1/§5.4/§5.5/§6.4 为主）。
2. **读全草案**：`contract/schema/*.schema.json`（7 文件）+ `consumer_matrix.md` + `alignment_existing_termination_contracts.md` + `pyi_diff_proposal.md` + `tests/tx1_contract_redgreen.py`。
3. **B1 对抗构造**：按 6 个方向构造 19 个载荷（15 洞 + 4 负对照），落 `holes/*.json`。
4. **器械自检 + 红先证**：`holes_check.py`（Draft7Validator；SC-1..SC-4；每案 RED=`assert` 反事实期望必须 `AssertionError`，GREEN=正向断言）。
   - 直跑 bring-up：`instrument_ok=true`，19/19 `red=OK green=OK`。
   - **正式取证经 F40 唯一入口**（`test_reports/_harness/test_entry_adapter.py`），run `20261115T073312Z_6040`，adapter `status=PASS`，证据九件套在
     `review/B/evidence/schema_holes/f701a-tx1-auditB-schema-holes/**`；汇总在 `review/B/evidence/schema_holes/holes_check_summary.json`。
   - ⚠️ **语义澄清**：adapter 的 `PASS` = 「脚本 rc=0 = 洞/对照按预期复现」，**不是产品 PASS，也不是契约冻结证据**。
5. **B2 第二真相审计**：只读 `public/schema/**`（14 个相关对象）、`public/schema/CHANGELOG.md`、`public/interface_stub/U0_kernel_adapter.pyi`（@version 2.0.0），逐项对照草案两份对齐文档与 pyi 提案。
6. **独立复核意识**：本审计本身是「自建判据 + 自建脚本」，已用**负对照**（NC-1..4，schema 必须拒绝）证明判据有区分力；器械自检四项全过。仍未把本审计当产品绿。
7. **外置独立盲复核（第二意见）**：另拉独立子代理（fresh context，只读、未告知本叶结论），
   `subagent_type=general`、`actual_agent_id(task_id)=ses_e21dcf0abffewkvDKxHDp36my6`，自带 `jsonschema 4.25.1` 重算 11 个载荷。
   结果：`accepted` 判定与本叶 **11/11 一致**；支持 5 个 HARD；4 个对照正确拒绝；H-TV-1 / H-REQ-1 判 **ambiguous（倾向不违规）**。
   记录：`review/B/independent_recheck.md`。独立方对 H-ERR-1 提出「快路径无专用成功码」异议，已在 §2.2 与 `schema_holes.md` 如实登记。

复跑命令见 `schema_holes.md §〇`。

---

## 二、状态（三值 + 逐项）

**三值：`FAIL`** —— 发现 **HARD 洞**（允许把未确认当确认 / 允许第二真相 / 允许假完成），且附可复现载荷。

### 2.1 洞的数量与严重度

| 分类 | 数量 | 说明 |
|---|---|---|
| **B1 载荷级洞** | **15**（14 根因组） | 每个 = 一个 `holes/*.json` + `holes_check.py` 复现 |
| ├ **HARD** | **5**（4 根因组） | 见 2.2 |
| ├ SOFT | 10 | 见 `schema_holes.md §1.2` |
| └ INFO（文档级） | 2 | INFO-EV-A、INFO-REQ-A |
| **B2 第二真相审计 findings** | **11** | 漏登记 5 + 判断错误 1 + pyi 5 |
| ├ SOFT | 8 | M1/M2/M3/M6/M7a/M7b/M7c/M7d |
| ├ INFO | 3 | M4/M5/M7e |
| └ HARD | 0 | B2 未新增 HARD（旁路面风险，非 TX 自身第二源） |
| **合计 findings** | **28** | **HARD 5 / SOFT 18 / INFO 5** |

### 2.2 HARD 逐条（一句话 + 载荷路径）

| # | 洞 | 一句话 | 载荷 |
|---|---|---|---|
| H1 | **H-ERR-1**（根因 G-ERR-1） | `TX_ACCEPTED`（受理未终止）却 `state=confirmed` 且带 `terminal_ref` 被接受 → 调用方可把受理当终止（违反 §6.4 / J-TX-3）；**独立复核异议**：快路径无专用成功码，修法可为「禁止 ACCEPTED 带 confirmed」或「新增快路径成功码」，二者择一 | `review/B/holes/error_accepted_but_confirmed.json` |
| H2 | **H-ERR-2**（根因 G-ERR-1） | `TX_STOP_TIMEOUT` 却 `state=confirmed` 被接受 → 超时后可宣称已终止（违反 §4.4，与 H1 同根因） | `review/B/holes/error_stop_timeout_confirmed.json` |
| H3 | **H-SS-1**（根因 G-SS-1） | `SessionStateView` 内嵌 `TerminalView` 弱于独立契约：`status=confirmed + integrity=verified` 但 `confirmed=false` 被接受；按 §6.2 实现的前端会显示「已终止」 | `review/B/holes/state_running_inner_status_confirmed_false.json` |
| H4 | **H-SS-2**（根因 G-SS-2） | `state=stopping` + `terminal.confirmed=true` 却 `terminal_confirmed=false` 被接受 → 同一对象两个确认标志互相矛盾（违反 §4.8.5） | `review/B/holes/state_stopping_terminal_confirmed_flag_mismatch.json` |
| H5 | **H-EV-2**（根因 G-EV-2） | `TerminalEvent.payload` 可携带第二套终止事实（`status/reason/confirmed/terminal_id`）且与顶层矛盾 → 第二真相（违反 §4.8.3） | `review/B/holes/event_payload_second_truth.json` |

> H1/H2 同根因（code↔state 无约束），按根因组计为 1 组；按载荷计为 2 洞。故「HARD 5 载荷 / 4 根因组」。

### 2.3 已正确覆盖（负对照，schema 拒绝）

NC-1 `accepted+terminal_id`、NC-2 `TX_CONFLICT_TERMINAL_CONFIRMED+terminal_ref=null`、NC-3 `node+root_id`、NC-4 `failed+无 error_code` —— **均已被 schema 拒绝**（red/green 成立）。

### 2.4 B2 第二真相审计结论（是否发现漏登记项）

**发现漏登记项：是。**
- **M1**（SOFT）`blackbox/snapshot` 的 `sessionRing.status`（8 态，含 `idle/running/stopping/cancelled`）+ `stateTimeline`（kernel/coordinator/lifecycle）未登记 → 与 TX `/state` 词表重叠，可能成为第二 state 源。
- **M2**（SOFT）`blackbox` 的 `T_idle_ms`/ACTIVE-IDLE 阈值装置未登记 → 这是「由 idle 推断终止」的上游基础；C-1 只登记了 `TerminalRecord.evidence.kind=idle_confirm`。
- **M3**（SOFT）`subagent_state.NodeActivity` 的 `terminal/completed/idle` 标签未登记为 UI 可见的「已终止」语言（run 终态 ≠ session TX terminal）。
- **M4/M5**（INFO）`ide_panel TerminalStreamEvent` 命名碰撞；`root_terminal_record` 复用 `TerminalEvidence` 未在 C-1 点名。
- **M6**（SOFT，判断错误）C-4 对账公式 **不成立**：迟到后代（合法）会被判越界；`resolved \ cancelled` 是常态却被要求归因；未钉 `ses_*` / `session_*` id 空间。修正公式见 `second_truth_audit.md §2.2`。
- **M7**（SOFT×4 + INFO×1，pyi）：既有签名**确无改动**、MINOR 判定成立；但 `interrupt_session` docstring 不足以防「受理当终止」、`fetch_terminal` 返回 pending 视图会误导、`request_termination` 文档与「可返回 confirmed 回放」冲突、`replay_session_events` 类型过窄（只 terminal 事件）。详见 `second_truth_audit.md §三`。

### 2.5 未闭合 / 不可判定

- **未闭合**：上述 28 条 findings 全部未修复（本叶只报不改）。
- **当前不可判定**：无。所有 B1 洞均有可复现载荷与判定输出；B2 均为只读事实核对。
- **不越权**：契约冻结、HARD 修复方案取舍、C-4 公式裁决均属 TX lead / V2 / PL 权限，本叶不代裁。

---

## 三、结果（交付物 + 明确声明）

### 3.1 交付物清单（写入文件）

```
test_reports/f701a/tx/contract/review/B/
├── VERDICT.md                                  # 本文件
├── schema_holes.md                             # B1：洞清单 + 逐条证据 + 修法
├── second_truth_audit.md                       # B2：第二真相全景 + 漏项 + 公式/pyi 审计
├── independent_recheck.md                      # 外置独立盲复核（第二意见，task_id 已登记）
├── holes_check.py                              # 可复跑复现器（器械自检 + 红先证两跑制）
├── holes/                                      # 19 个载荷（15 洞 + 4 负对照）
│   ├── event_completed_confirmed_before_commit.json
│   ├── event_payload_second_truth.json
│   ├── view_pending_verified.json
│   ├── view_confirmed_before_terminal.json
│   ├── view_completed_with_failed_scope.json
│   ├── state_running_inner_status_confirmed_false.json
│   ├── state_stopping_terminal_confirmed_flag_mismatch.json
│   ├── txn_aborted_fastpath.json
│   ├── txn_confirmed_time_order.json
│   ├── txn_scopesnapshot_node_with_ids.json
│   ├── txn_aborted_stop_timeout_cause.json
│   ├── request_subtree_report_only.json
│   ├── error_accepted_but_confirmed.json
│   ├── error_stop_timeout_confirmed.json
│   ├── error_fenced_retryable_false.json
│   ├── nc_txn_accepted_with_terminal_id.json
│   ├── nc_error_conflict_terminal_ref_null.json
│   ├── nc_request_node_with_root.json
│   └── nc_event_failed_no_error.json
└── evidence/schema_holes/                       # F40 九件套 + 汇总（run 20261115T073312Z_6040）
    ├── summary.json
    ├── holes_check_summary.json
    ├── adapter.log
    └── f701a-tx1-auditB-schema-holes/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log|txt
```

### 3.2 结论与阻塞建议

- **§三值：`FAIL`**（发现 5 个 HARD 载荷洞 / 4 个 HARD 根因组）。
- **阻塞建议**：H1（受理当终止）、H3（内嵌视图假终止）、H4（两套确认标志）、H5（payload 第二真相）任一都直接命中 J-TX-1/J-TX-3 与 IA-5。
  建议 **TX-1 草案在 HARD 洞修复并复跑 `holes_check.py` 全绿（洞消失→RED 不再命中，改由「spec 违法载荷必须被拒」的正向用例锁定）之前，不进入 V2 冻结**。
  该建议的采纳权属 TX lead / PL / 人类 `[V]`，本叶不代裁。
- **重要澄清**：现有 `TX1-CONTRACT-OFFLINE` 全绿与本审计 `FAIL` **不矛盾**——前者验「草案自定约束」，后者验「草案对 spec 语义的覆盖缺口」，oracle 不同。

### 3.3 声明

- **我未宣称 TX-1 契约冻结。**
- **我未宣称 TX 闭合，也未宣称 F701-a 闭合。**
- 本审计的 adapter `PASS` 仅表示「洞/对照按预期复现（脚本 rc=0）」，**不是产品 PASS、不构成契约冻结或闭合证据**。
- 若需人类裁决（是否接受某 HARD 的修法取舍、C-4 公式修订、pyi 语义收紧），由 TX lead 汇总为闸门包上返，本叶不直接 `question`。

---

# 复核轮（R1/R2/R3 · 2026-11-15 · 草案已按上轮 HARD 修复）

> 触发：TX lead 声明「TX-1 契约已按 HARD 洞修复，请复核」。本叶**未采信修复清单**，以只读复跑为准。
> 语义反转：原 15 洞载荷现应被**拒绝**；负对照仍应拒绝；10 合法示例仍应通过。
> 证据：`holes_check.py` 经 F40 唯一入口 → `review/B/evidence/recheck/**`（run `20261115T075105Z_4344`，
> adapter `status=FAIL`，因本轮回检出新 HARD；逐条原文在 `recheck_summary.json`）。器械自检 SC-1..SC-5 全过。

## 复核轮 1) 15 洞逐条状态

| 结果 | 数量 | 说明 |
|---|---|---|
| **FIXED（schema 拒绝且拒点正确）** | **12** | H-EV-2 / H-SS-1 / H-SS-2 / H-ERR-1 / H-ERR-2 / H-TV-1 / H-TV-3 / H-TX-1 / H-TX-3 / H-TX-4 / H-REQ-1 / H-ERR-3 |
| **FIXED_SEMANTIC（schema 仍接受，由声明的不变量/语义层拒绝）** | **3** | H-EV-1 / H-TV-2 / H-TX-2（`x-order-invariants` + 独立语义复算；H-TX-2 依赖 G16，txn schema 无该注解） |
| STILL-OPEN | **0** | — |
| FIXED_COLLATERAL（拒在错误关键字） | **0** | 未发现误伤 |
| 负对照 REGRESSED | **0**（4/4 CONTROL-OK） | NC-1..4 仍被拒 |
| 合法示例误伤 | **0**（10/10 通过，含内嵌 TerminalView 结构正例） | — |

- **原始 5 个 HARD 载荷：5/5 已被拒 → 原始 HARD 清零。**
- 逐条拒绝证据（`absolute_path`/`message` 或语义见证）见 `schema_holes.md`「复核轮」表。

## 复核轮 2) 新发现洞（8 个：HARD 3 / SOFT 5）

| 洞 | 严重度 | 一句话 | 载荷 |
|---|---|---|---|
| **R2-6** | **HARD** | `session_state_view` 内嵌 TerminalView **未继承** `reason=completed ⇒ failed=0/missing=0/complete=true`；`state=terminal` + `completed` + `scope.failed=1` 仍 accepted → 假完成（内嵌副本与独立契约仍不等价） | `recheck/r2_state_terminal_embedded_completed_with_failed.json` |
| **R2-7** | **HARD** | 独立 TerminalView：`completed` + `targets_total=2` + `confirmed=1` + `failed=0` + `missing=0` + `complete=true` 仍 accepted → 1 个目标未归因却报 completed（漏停/假完成）；缺计数对账 | `recheck/r2_view_completed_short_count.json` |
| R2-1a | SOFT | `payload` 嵌套 `extra.confirmed` 可绕过 `propertyNames`（嵌套而非顶层第二真相） | `recheck/r2_payload_nested_second_truth.json` |
| R2-1b | SOFT | 保留名清单漏 `terminal_at/seq/forced/lease_id/fencing_token`，可携替代终止事实 | `recheck/r2_payload_alt_terminal_facts.json` |
| R2-3a | SOFT | `node` 的 `resolved_targets` 多元素可接受（schema 无法钉 `len==1`） | `recheck/r2_txn_node_multi_targets.json` |
| R2-3b | SOFT | `set` 携带 `tree_version≠null`（set 不解析树，应为 null） | `recheck/r2_txn_set_with_tree_version.json` |
| R2-3c | SOFT | `set` 的 `resolved_targets ≠ ids`（目标集扩张，无等值约束） | `recheck/r2_txn_set_targets_not_equal_ids.json` |
| R2-8 | **HARD** | `confirmed` 事务 `cascade_report` 计数不齐（`targets_total=2` 但 `confirmed` 仅 1）仍 accepted；同根因变体：`confirmed` + `cascade_report=null` 亦被接受（§5.2 漏停/§5.3 部分报告） | `recheck/r2_txn_confirmed_short_cascade_report.json` |

- 合法探针（未误伤）：R2-2a/2b/2c（stopping/running+failed、idle+none）、R2-5（subtree+none+report_only 显式弱模式）= **4/4 LEGAL-OK**。
- R2-4 守卫：`TX_ACCEPTED+confirmed` 仍被拒（GUARD-OK）；但暴露「快路径已确认无专用成功码」的**表达缺口（SOFT）**。
- `retryable` 20 码双向绑定：**20/20** 通过。
- **HARD 未整体清零**（原始清零，但新增 3 个 HARD）。
- **外置独立盲复核（第二意见）**：`task_id=ses_e21d1d98effeDIN0X8VChkHPph`（fresh context、只读、未告知本叶结论）。
  独立方判定：R2-6/R2-7/R2-8 **均 accepted 且 spec violation = HARD**；R2-1a 为 SOFT；并独立复现「同一内嵌 terminal 对象用独立 `terminal_view` 被拒、用内嵌 def 被接受」的不对称。
  记录：`review/B/independent_recheck.md`「复核轮」段。其结论与本叶一致（本叶在收到第二意见后把 R2-8 由 SOFT 升为 HARD）。

## 复核轮 3) 三值

- **`FAIL`** —— 原始 HARD 已清零，但**新发现 3 个 HARD**（R2-6 / R2-7 / R2-8），按本叶定义 `PASS` 不成立。
- 判定依据：R2-7 = `completed` 且有未归因目标（§5.2 漏停 / §5.3 部分报告）；R2-6 = 内嵌副本未继承 completed 规则，与独立契约不等价（§4.8.4/§4.8.5 一致性，独立复核已实测「独立契约拒绝/内嵌接受」）；R2-8 = durable 事务 `confirmed` 但 cascade_report 漏目标或为 null（§5.2/§5.3）。
- **不表示**「修复无效」：12/15 schema 层 FIXED + 3/15 语义层 FIXED，原始 5 HARD 全部关闭；剩余为修复未覆盖的内嵌副本与计数维度。

## 复核轮 4) 修复建议（供 TX lead / V2 裁，本叶不代裁）

1. **R2-6**：把独立 `terminal_view` 的 **completed 规则**（以及 compat⇒integrity、failed/aborted 引用约束）**同步进 `session_state_view.definitions.terminal_view`**；
   更稳的做法是构建期从同一源生成内嵌定义，并加「同一探测载荷分别喂独立/内嵌，判定必须一致」的等价测试。
2. **R2-7 / R2-8**：加计数对账（schema 能做的部分：`reason=completed ⇒ confirmed == targets_total` 需 `$data`，draft-07 不行；
   可退而求其次加 `x-count-invariant` + 语义断言；或运行期断言）。至少 `cascade_report` 与 `scope_summary` 应满足
   `len(confirmed)+len(failed)+len(missing) == targets_total`。
3. **R2-1a/1b**：`payload` 第二真相防护升级为「顶层保留名 + 递归/白名单」；至少把 `terminal_at/seq/forced/lease_id/fencing_token` 补进保留名，
   并明确「`payload` 仅供非语义扩展，消费方不得递归解释」。
4. **R2-3a/3b/3c**：`scope_snapshot` 增加语义断言：`node ⇒ len(resolved_targets)==1`；`set ⇒ tree_version=null ∧ set(ids)==set(resolved_targets)`；`subtree ⇒ resolved_targets[0]==root_id`。
5. **R2-4**：保持禁止 `TX_ACCEPTED+confirmed`，或新增专用成功码；并把「快路径 confirmed 经 `/state` 读」写进 pyi docstring（消除 M7c 矛盾）。
6. **H-TX-2**：给 `terminal_transaction` 增 `x-order-invariants`（与 event/view 一致），避免只靠 G16 外部断言。

## 复核轮 5) C-4 对账公式（R3）

- 已给**可直接替换**的整段：`review/B/recheck/c4_formula_proposal.md`。
- 一句话要点：**越界 = `K \ (R ∪ L)`；漏停 = `R_run \ (K ∪ F ∪ M)`；`R\K` 属常态不判 FAIL；全部先归一到 `ses_*`；
  `R_run`（accept 时仍在运行的意图子集）当前缺失 ⇒ 漏停维度应判 `UNDECIDABLE`，不得用 `resolved\cancelled` 代替。**

## 复核轮 6) 声明与文件

- **我未宣称 TX-1 冻结，未宣称 TX / F701-a 闭合。**
- adapter 的 `FAIL` 是本轮回检结论（新增 HARD），不是产品回归绿/红；`PASS` 也从不表示冻结。
- 复核轮新增/更新文件：
  ```
  review/B/holes_check.py                      # 已更新为复核轮（R1/R2 + retryable + 器械自检 SC-5）
  review/B/schema_holes.md                     # 追加「复核轮」表（上轮原文保留）
  review/B/VERDICT.md                          # 本段（上轮原文保留）
  review/B/recheck/c4_formula_proposal.md      # R3 可直接替换段
  review/B/recheck/r2_*.json                   # 13 个 R2 探针载荷
  review/B/evidence/recheck/**                 # F40 九件套 + recheck_summary.json（run 20261115T075105Z_4344）
  ```

---

# 第三轮（2026-11-15 · 复核轮 3 个 HARD 修复后）

> 触发：TX lead 声明 R2-6/R2-7/R2-8/R2-1a/R2-3a/R2-3b 已修。本叶**未采信修复清单**，只读复跑。
> 本叶复跑：`f701a-tx1-auditB-recheck3`（run `20261115T075849Z_24540`，adapter `status=FAIL`）。
> 草案测试独立复跑：`f701a-tx1-contract-recheck3`（run `20261115T075855Z_22708`，adapter `status=PASS`，RED 11/11 + GREEN 18/18）。
> 器械自检 SC-1..SC-6 全过；`retryable` 20/20。

## 第三轮 1) 指定 8 项逐项状态

| 项 | 状态 | 说明 |
|---|---|---|
| **R2-6** | **FIXED（schema）** | 内嵌 `reason=completed` 规则生效，原载荷被 state schema 拒绝 |
| **R2-7** | **FIXED_SEMANTIC（载荷） / 类 STILL-OPEN** | 原载荷被 `view_numbers_ok` 拒绝；但语义锁只在测试、无运行期强制点，且不覆盖内嵌/非 completed → 类未关（R3-3/R3-4） |
| **R2-8** | **FIXED_SEMANTIC（载荷） / 类 STILL-OPEN** | 原载荷被 `txn_numbers_ok` 拒绝；但不与 `resolved_targets` 对账 → 类未关（R3-5） |
| **R2-1a** | **FIXED（schema）** | 递归 `non_semantic` 拒绝任意深度保留名 |
| **R2-3a** | **FIXED（schema）** | node `resolved_targets.maxItems=1` |
| **R2-3b** | **FIXED（schema）** | set `tree_version: null` |
| （R2-3c） | FIXED_SEMANTIC（载荷） | set targets==ids 由语义锁拒绝；同受强制点风险 |
| （R2-2a/b/c、R2-5、R2-4） | LEGAL-OK / GUARD-OK | 合法探针无误伤；guard 仍拒 |

## 第三轮 2) 新发现洞（4 HARD + 1 SOFT）

| 洞 | 严重度 | 一句话 | 载荷 |
|---|---|---|---|
| **R3-2** | **HARD** | 内嵌 TerminalView 缺 `kind=node ⇒ targets_total=1`：state=terminal + node + 2 目标 accepted（同一 inner 用独立 view 被拒） | `recheck3/r3_state_terminal_embedded_node_two_targets.json` |
| **R3-3** | **HARD** | 内嵌 `completed` + `confirmed<targets_total` accepted；数值锁从不作用于 state 内嵌 terminal | `recheck3/r3_state_terminal_embedded_completed_short_count.json` |
| **R3-4** | **HARD** | standalone view `confirmed+interrupted` + `c<total` + `f=m=0` accepted；`scope_numbers_ok` 的 `<=` 结构性放过 | `recheck3/r3_view_confirmed_interrupted_short_count.json` |
| **R3-5** | **HARD** | `confirmed+all_in_scope` + `cascade_report.targets_total=0`（`resolved_targets` 有 2）accepted；不与 `resolved_targets` 对账 | `recheck3/r3_txn_confirmed_zero_target_report.json` |
| R3-A | SOFT | `x-numeric` 注解 `complete == (failed==0 && missing==0)` 与合法 `stopping_state_view`（pending, complete=false, failed/missing=0）冲突，且未被草案锁实现 | `examples/stopping_state_view.json`（证据在 `recheck3_summary.json.x_numeric_annotation_check`） |

## 第三轮 3) 合法示例 / 误伤

- 草案 10 示例：**10/10 通过**。
- R3 合法正例：**3/3 通过**（递归 payload 嵌套数组/对象/数字/布尔/null；node+completed+confirmed=1；subtree+completed+confirmed==total）。
- **无误伤。**

## 第三轮 4) 语义锁判定（用户指定）

**不足，不构成硬闸门。** `x-numeric-invariants` 只是注解（jsonschema 零执行）；唯一的算术/集合锁在测试脚本的 `scope_numbers_ok`/`txn_numbers_ok`，**无 schema/运行期执行点**，且：① 不覆盖 `session_state_view` 内嵌 terminal；② `scope_numbers_ok` 用 `<=` 且等式仅 completed；③ `txn_numbers_ok` 不与 `resolved_targets` 对账；④ 一条注解与合法 pending 示例冲突。
**下游会漏**：只按 JSON Schema 校验的 BP/IS 接受 R3-3/R3-4；只按 txn schema 校验的 INT/审计接受 R3-5。

## 第三轮 5) 三值

- **`FAIL`** —— 原始 HARD 5/5 已关、R2-6/1a/3a/3b 已关，但 **R2-7/R2-8 类未关（语义锁不足）**，且**新发现 4 个 HARD**（R3-2..R3-5）。按定义 `PASS` 不成立。
- 补充：草案自有测试 PASS（RED 11/GREEN 18）与本审计 FAIL **不矛盾**——前者只覆盖其声明的语义用例，后者覆盖其未声明的内嵌/非 completed/报告对账维度。

## 第三轮 6) 声明与文件

- **我未宣称 TX-1 冻结，未宣称 TX / F701-a 闭合。**
- adapter 的 `FAIL` 是本轮回检结论，不是产品红/绿；`PASS` 也从不表示冻结。
- 第三轮新增/更新文件：
  ```
  review/B/holes_check.py                      # 已更新为第三轮（原15+R2复检+R3+语义锁复算+注解自洽）
  review/B/schema_holes.md                     # 追加「复核轮 2 / 第三轮」表（前两轮原文保留）
  review/B/VERDICT.md                          # 本段（前两轮原文保留）
  review/B/independent_recheck.md              # 追加第三轮独立盲复核
  review/B/recheck3/r3_*.json                  # 7 个第三轮探针（4 洞 + 3 合法正例）
  review/B/evidence/recheck3/**                # 本叶 F40 九件套（run 20261115T075849Z_24540）
  review/B/evidence/recheck3-draft/**          # 草案测试独立复跑（run 20261115T075855Z_22708）
  ```

---

# 第四轮（2026-11-15 · 结构性修复：内嵌 `$ref` + `scope.targets[]` + 规范校验器）

> 触发：TX lead 声明 R3-2/R3-3/R3-4/R3-5 已做结构性修复。本叶未采信清单，只读复跑。
> 本叶复跑：`f701a-tx1-auditB-recheck4`（run `20261115T081941Z_6556`，adapter `status=FAIL`）。
> 草案测试独立复跑：`f701a-tx1-contract-recheck4`（run `20261115T081325Z_12180`，`status=PASS`，RED 11/11 + GREEN 19/19）。
> 本叶脚本**始终用本地 Registry**；`validate_contract.py` 的关键判定均**实际执行 CLI**。器械自检 SC-1..SC-6 全过。

## 第四轮 1) 11 根因 HARD（12 载荷）状态计数

| 结果 | 数量 | 备注 |
|---|---|---|
| **FIXED（schema 拒）** | **10** | H-EV-2 / H-SS-1 / H-SS-2 / H-ERR-1 / H-ERR-2 / R2-6 / R2-7 / R3-2 / R3-3 / R3-4 |
| **FIXED_SEMANTIC（validator CLI 拒）** | **2** | R2-8 / R3-5（CLI `rc=1 ok=false`） |
| STILL-OPEN | **0** | — |
| **根因合计** | **11/11 关闭** | H-ERR-1/2 同根因；12 载荷全关 |

- 依赖 `validate_contract.py` 的 R2-8/R3-5 已**实际执行 CLI** 证明拦截（非只信任代码）。
- 合法侧 CLI：`parent_state_view`（state）/`confirmed_transaction`（txn）均 `rc=0 ok=true`。

## 第四轮 2) 新发现 HARD（3）

| 洞 | 一句话 | 载荷/文件 |
|---|---|---|
| **R4-A** | `scope.targets[]` 无 id 唯一性：两条同 id confirmed + `targets_total=2` + `completed` → **schema 接受且 validator CLI ok=true**，可掩盖缺失目标（假完成） | `recheck4/r4_view_duplicate_target_ids.json` |
| **R4-C** | `state=terminal` 内嵌 `confirmed_at<terminal_at` → **schema 接受且 validator CLI ok=true**（`time_order_errors` 对 state 直接 `return []`），仍报 `integrity=verified` | `recheck4/r4_state_terminal_time_order.json` |
| **R4-E** | `session_state_view` 的 `terminal` 用**绝对 https `$ref`**；裸 `Draft7Validator` 无 registry → **远程抓取并挂起**（8s 子进程 timeout；早前 >120s），可被吞成 fail-open | `schema/session_state_view.schema.json` |

- 新 SOFT 2：R4-B（targets 全 confirmed 但计数 0：schema 放行、validator 拒绝 → D6 边界）、R4-F（view targets vs txn resolved_targets 两形状、无跨对象对账；view 无 id 唯一性）。
- 遗留 SOFT 1：R3-A（`x-numeric` 的 `complete==...` 注解仍与合法 pending 示例冲突且未实现）。

## 第四轮 3) 1a 结论（单独明确）

- **裸 `Draft7Validator(session_state_view)`（无 registry）= 挂起/远程抓取**（8s timeout；早前 >120s 未返回）。**不是抛异常，也不是静默放行。**
- 本身是 **fail-stop/DoS**，不是 fail-open；但两条 fail-open 通道：① 调用方把 timeout/异常吞成 pass；② URL 可达时拉外部 schema。
- 判定：**外部依赖型 HARD（集成）**；必须用 `validate_contract.validate_payload`（本地 Registry），或改内联/相对 `$ref` 消除远程抓取。

## 第四轮 4) 合法示例 / 误伤

- 草案 10 示例：**10/10 schema + validate_payload 双通过**。
- 第四轮合法正例：`r4_view_interrupted_all_confirmed_legal.json` 通过。
- 负对照 4/4 拒绝；retryable 20/20。**无误伤。**

## 第四轮 5) 三值

- **`FAIL`** —— 11 根因 HARD 全部关闭，但**新发现 3 个 HARD**（R4-A/R4-C/R4-E）；按定义 `PASS` 不成立。
- 草案测试 PASS（RED 11/19）与本审计 FAIL 不矛盾：前者未覆盖 targets id 唯一性、state 时序、裸 `$ref` 集成。

## 第四轮 6) 声明与文件

- **我未宣称 TX-1 冻结，未宣称 TX / F701-a 闭合。**
- adapter `FAIL` 是本轮回检结论，不是产品红/绿；`PASS` 也从不表示冻结。
- 第四轮新增/更新文件：
  ```
  review/B/holes_check.py                      # 第四轮（Registry + HARD11 + R4 + CLI 实执行 + 裸 $ref 探测）
  review/B/schema_holes.md                     # 追加「复核轮 3 / 第四轮」表（前三轮原文保留）
  review/B/VERDICT.md                          # 本段（前三轮原文保留）
  review/B/independent_recheck.md              # 追加第四轮独立盲复核
  review/B/recheck4/r4_*.json                  # 12 个第四轮载荷（HARD 忠实复现 + R4 探针 + 合法正例）
  review/B/evidence/recheck4/**                # 本叶 F40 九件套（run 20261115T081941Z_6556）
  review/B/evidence/recheck4-draft/**          # 草案测试独立复跑（run 20261115T081325Z_12180）
  ```

---

# 第五轮 / 终态（2026-11-15 · R4-A/R4-C/R4-E/R3-A 修复后）

> 触发：TX lead 声明第四轮 3 个 HARD 已修。本叶未采信清单，只读复跑。
> 本叶复跑：`f701a-tx1-auditB-recheck5`（run `20261115T082459Z_24808`，adapter `status=PASS`）。
> 草案测试独立复跑：`f701a-tx1-contract-recheck5`（run `20261115T082507Z_15008`，`status=PASS`，RED 11/11 + GREEN 19/19，invalid fixture 29）。
> 器械自检 SC-1..SC-6 全过；合法示例 10/10 schema+validator；负对照 4/4；retryable 20/20；CLI 9/9。

## 第五轮 1) 15 根因 HARD（16 载荷）状态计数

| 结果 | 数量 | 项 |
|---|---|---|
| **FIXED（schema）** | **12** | H-EV-2 / H-SS-1 / H-SS-2 / H-ERR-1 / H-ERR-2 / R2-6 / R2-7 / R3-2 / R3-3 / R3-4 / R4-A1（同 id 同 status→uniqueItems）/ R4-E（URN 裸 $ref fail-stop） |
| **FIXED_SEMANTIC（validator CLI）** | **4** | R2-8 / R3-5 / R4-A2（同 id 不同 status→id 唯一性）/ R4-C（state 内嵌时间序） |
| STILL-OPEN | **0** | — |
| **根因合计** | **15/15 关闭** | 16 载荷（R4-A 两变体） |

## 第五轮 2) R4-A / R4-C / R4-E / R3-A

| 项 | 状态 | 证据 |
|---|---|---|
| **R4-A**（targets 重复 id） | **FIXED** | 同 id 同 status：schema `uniqueItems` 拒（CLI `rc=1`）；同 id 不同 status：schema 放行、validator `ids not unique` 拒（CLI `rc=1`）。两形态均拦。 |
| **R4-C**（内嵌时间倒序） | **FIXED_SEMANTIC** | schema 接受；`validate_contract` 递归 `time_order_errors("state")` → CLI `--kind state` `rc=1`。 |
| **R4-E**（`$ref` 外部依赖） | **FIXED** | 见下方两条结论。 |
| **R3-A**（注解冲突） | **STILL-OPEN（SOFT）** | 原 pending 冲突已消除；但新注解 `status=confirmed ⇒ complete == (failed==0 ∧ missing==0)` 未被执行，且被 `r5_view_confirmed_failed_complete_legal.json`（CLI 接受）违反。见下方分歧登记。 |

### R4-E 两句话结论（用户指定）

1. **无 registry 时行为**：`Draft7Validator(session_state_view)` 对 `urn:eureka:terminal:terminal-view:1.0.0` 抛 `_WrappedReferencingError: Unresolvable`（本叶 0.0009s；独立方 37ms），**快速 fail-stop，不挂起**；jsonschema 会调用一次 `urlopen("urn:...")`，但 `urn:` 无 handler、本地立即失败，**无实际网络 I/O**。
2. **是否可能 fail-open**：默认**不会**（抛错）；但两条通道仍可能：① 调用方把异常/超时吞成 pass；② 下游自建「同 URN 但内容宽松」的 registry——本叶实测该 registry 会**静默放过**连真实 schema 都拒绝的载荷。故仍需消费纪律（必须用 `validate_contract` 的 7 资源 registry）。

## 第五轮 3) 新洞搜（本轮改动）

| 项 | 结果 | 判定 |
|---|---|---|
| a1 同 id 同 status | schema `uniqueItems` 拒 + CLI 拒 | 无缺口 |
| a2 同 id 不同 status | schema 接受；CLI 拒（id 唯一性） | **SOFT**（仅 schema 的下游会放过） |
| b 空/错误 registry | 空 → 抛 `Unresolvable`；同 URN 错内容 → 静默放过 | **SOFT（配置）** |
| c `status=none` + 非空时间 | schema 拒 + CLI 拒 | 无缺口 |
| R3-A 注解 | schema+CLI 接受一个违反自载注解的载荷 | **STILL-OPEN（SOFT）** |

## 第五轮 4) 合法示例 / 误伤

- 草案 **10/10 示例 schema + validate_payload 双通过**；负对照 4/4；retryable 20/20。**无误伤。**

## 第五轮 5) 终态三值

- **`PASS`** —— 15 根因 HARD 全部关闭、无新 HARD（按本叶定义）、合法示例无误伤。
- 残余 **SOFT 4**：R3-A（注解未执行/语义混同）、R5-a2（schema-only id 去重缺口）、错误 registry（配置性 fail-open）、R4-F（view/txn 双形状无跨对象对账）。
- **分歧登记（如实）**：独立复核方把 R3-A 载荷判 **HARD**（schema+CLI 均放过一个违反 schema 自载不变量的载荷）。本叶按 HARD 定义判 **SOFT**（该载荷在 `targets[].status=failed`/`failed=1` 明示失败，不是把未确认当确认）。若团队采用「声明即约束」的更严口径，则唯一阻塞项为 R3-A。

## 第五轮 6) 声明与文件

- **我未宣称 TX-1 冻结，未宣称 TX / F701-a 闭合。**
- adapter `PASS` 仅表示本轮回检的 15 根因 HARD 全关、无新 HARD、示例无误伤；不表示契约冻结/闭合。
- 第五轮新增/更新文件：
  ```
  review/B/holes_check.py                      # 第五轮（15 HARD + R5 探针 + URN 探测 + 错误 registry + CLI）
  review/B/schema_holes.md                     # 追加「复核轮 4 / 第五轮（终态）」（前四轮原文保留）
  review/B/VERDICT.md                          # 本段（前四轮原文保留）
  review/B/independent_recheck.md              # 追加第五轮独立盲复核
  review/B/recheck5/r5_*.json                  # 3 个第五轮载荷（dup-id 变体、none+times、R3-A 合法正例）
  review/B/evidence/recheck5/**                # 本叶 F40 九件套（run 20261115T082459Z_24808）
  review/B/evidence/recheck5-draft/**          # 草案测试独立复跑（run 20261115T082507Z_15008）
  ```




