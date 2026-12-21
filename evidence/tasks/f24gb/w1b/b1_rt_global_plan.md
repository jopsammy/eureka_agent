# W1-B 叶 L2 · f24 器械修复：B1-01 / B1-02 / RT-01 / GLOBAL-01 计划

> 归属：`f24-golden-baseline` / W1-B（f24 器械修复组，叶 L2）。
> 性质：**静态分析 + 计划**。本文件不跑测试、不起 dev、不碰 23333 / 共享核 4096 / 桥 8770、不改产品码 / `public/` / `current-note` / rules；不产生任何产品 PASS/FAIL verdict。
> 写面：仅本文件 `test_reports/f24gb/w1b/b1_rt_global_plan.md`。
> 读取输入（只读）：`ledger/b1_brief.md`、`ledger/rt2_brief.md`、`ledger/semantic_map.delta.md`、`test_reports/f24gb/channelB/registry/**`、`test_reports/f24gb/redteam/registry/{oracles.md,coverage_map.json}`、`decision_reconciliation/{volume_02_alignment.md,S5_REPLAN_v2.md}`、f24 四锚与 GN-004 T1 记录（按需）。`cases.json` 未逐条展开；其 oracle 字段为判据正文（`oracles.md:4`），本文件只引用索引与摘要。
> 前置事实：`mapping_verified=false`（`b1_brief.md:72`、`point_registry.json` 的 `mapping_verified`），18 孤立路径全部 `exemption` 且 `review=pending R-05 / GN-004`（`isolated_paths.json:6-8`），65/136 静态对账 `diff.ok=true`（`mapping_recheck_20261107.json:66-83`）。

---

## A. B1-01 `mapping_verified` 五类证据计划

### A.0 总口径（先钉死）

| 项 | 结论 | 依据 |
|---|---|---|
| 当前值 | **`mapping_verified=false`** | `b1_brief.md:72`；`point_registry.json` 字段 |
| 当前只能证明什么 | **转录一致**：136 点 id 集、逐点路径集、逐点/逐路径历史态、65 路径集、47 引用 + 18 孤立、源哈希 pin 均与 f24 源文一致 | `mapping_recheck_20261107.json:613-622`、`:66-83` |
| 当前不能证明什么 | §4.2 构造规则的**语义有效性**未独立复核；18 孤立未裁决；无消费方 schema/双通过；无独立 GN-004/R-05 审查记录 | `mapping_recheck_20261107.json:623-628` |
| 翻转条件 | 五类证据齐 + 重跑 + 复审，再以**受审阅的 append-only 台账记录**翻转 | `mapping_recheck_20261107.json:636-642` |
| 关键边界 | **置 true 只是「映射资格」≠「136/136 已执行」**；136 的状态仍是 15 executed（历史基线）+ 13 partial + 108 unexecuted | `b1_brief.md:55`、`:100`；`volume_02_alignment.md:209` |

> 结论：**五类证据未齐前，`mapping_verified` 保持 false；不得以「转录已验证」冒充「构造已复核」**（`mapping_recheck_20261107.json:623-628`；`volume_02_alignment.md:207`）。

### A.1 (a) R-05 / GN-004 对 §4.2 规则 + §4.5 表独立审查

| 维度 | 内容 |
|---|---|
| 当前状态 | **未执行**。无独立 GN-004/R-05 审查记录（含 `task_id` + verdict）；S-A2 是复核叶，不是独立审查者（`mapping_recheck_20261107.json:627`、`:629-631`） |
| 缺什么 | ① 对 `selfcheck_audit.md §4.2` 五条构造规则逐条审查（为何 caseN/CS/D/OB 映射到给定路径）；② 对 `§4.5` 136 行逐 id 表逐行核对；③ 审查记录（审查者 `subagent_type=GN-004`、`task_id`、结论、HARD/SOFT 计数） |
| 验收判据 | 结论 `PASS` 或 `CAUTION-PASS`，**无 HARD**；覆盖 §4.2 与 §4.5 两块；不许限读、不许只审节选；记录逐字落盘 |
| owner | GB-B1 lead 发起；R-05 reviewer / GN-004 独立执行（不可由 B1 自扮） |
| 证据落点 | 建议 `test_reports/f24gb/channelB/registry/review/r05_gn004_s42_s45_<UTC>.md`（新建，append-only；不得改写 f24 源文） |
| 是否触发 GN-004 | **是**（硬触发；B1-01 的核心独立核验项） |

### A.2 (b) 18 孤立路径逐条裁决

| 维度 | 内容 |
|---|---|
| 当前状态 | 18/18 仍为 `exemption`，`review=pending R-05 / GN-004`（`isolated_paths.json:6-8`、各条 `review` 字段）；分类只是 **PROPOSAL**（`mapping_recheck_20261107.json:607`） |
| 缺什么 | 每条一条裁决记录：`extension_mapping`（扩展进 136 内既有覆盖点）或 `exemption`（批准豁免：owner + 到期/复评条件 + 理由）；18 条不得留空、不得整组打包 |
| 验收判据 | 18/18 均有裁决；`extension_mapping` 必带目标点（必须已在 136）+ 目标路径（必须已在 65）+ append-only 台账 id；`exemption` 必带 owner + expiry/复评触发；`referenced ∩ isolated = ∅` 在裁决后仍成立或按批准结果重算且自洽 |
| owner | GB-B1 lead + R-05/GN-004；3 条真实孤立分别并入 f39 owner / f21 bridge infra owner（见 B.2） |
| 证据落点 | 建议 `test_reports/f24gb/channelB/registry/isolated_adjudication_<UTC>.json`（18 条逐条；只增不改） |
| 是否触发 GN-004 | **是**（与 (a) 同一审查包或独立复审包；3 条真实孤立另需各自 owner 确认） |

### A.3 (c) 消费方 JSON Schema + 双通过

| 维度 | 内容 |
|---|---|
| 当前状态 | **不存在**。注册表 JSON（`path_registry.json` / `point_registry.json` / `isolated_paths.json`）无消费方 schema，无「合法载荷双通过 + 非法载荷双拒绝」证据（`mapping_recheck_20261107.json:626`、`:632`） |
| 缺什么 | ① 三份注册表的消费方 JSON Schema（字段、枚举、必填、计数约束）；② 双通过测试：合法样例被接受、非法样例（未知枚举 / 缺必填 / 136↔65 引用断裂 / 重复 id）被拒绝；③ 测试结果落盘 |
| 验收判据 | 合法载荷双通过（生产侧与消费侧均接受）；非法载荷双拒绝（两侧均拒绝且给出可行动错误）；schema 版本化（版本号 + 变更说明）；不得只在单侧通过 |
| owner | GB-B1 lead（schema）+ GB-B2 / 下游消费方（消费侧双跑）；机械测试由 B1 出 |
| 证据落点 | 建议 `test_reports/f24gb/channelB/registry/schema/` + `test_reports/f24gb/channelB/registry/schema/dual_pass_<UTC>/` |
| 是否触发 GN-004 | 不单独触发；作为 (a) 审查包内的机械证据提交（若 schema 被升格为公共契约则改走 s0601，本波不涉及） |

> 注：注册表 JSON 不是 `public/` 公共契约，权威落点在本证据域；`public/` 变更须走 s0601，本计划不碰（`AGENTS.md §4.5`）。

### A.4 (d) 审计源哈希 pin

| 维度 | 内容 |
|---|---|
| 当前状态 | **部分完成**。`mapping_recheck_20261107.json` 已 pin 6 个哈希：`semantic_map.md=5D26E63D…C4B0A`、`selfcheck_audit.md=36AC251B…AE6F`、`runbook.md=E696ADA5…1C03`、以及三份注册表哈希（`mapping_recheck_20261107.json:9-36`） |
| 缺什么 | ① 注册表文件自身未携带审计源哈希（仅在 recheck JSON 中）；② 无「重算哈希 == pin 值」的断言与失配处置（失配应 `BLOCKED`，不得继续）；③ 无过期/新鲜度口径（源文变更后的复评触发） |
| 验收判据 | 每个审计源在注册表/recheck 内有 pin；重算一致；失配即 `BLOCKED` 并登记；pin 记录带日期与算法（SHA-256）；f24 主表哈希仍为 `5D26E63D…C4B0A` |
| owner | GB-B1 lead |
| 证据落点 | `test_reports/f24gb/channelB/registry/`（recheck/audit 输出内嵌 pin 与断言结果） |
| 是否触发 GN-004 | 否（机械证据）；并入 (a) 包供审查 |

### A.5 (e) 重跑复核 + F40 证据

| 维度 | 内容 |
|---|---|
| 当前状态 | `audit_points.py` 已有 F40 适配器 PASS（静态审计，`b1_brief.md:142-145`）；**`audit_mapping_recheck.py` 的 F40 适配器证据在本轮读取范围内未确认**（其 JSON 只给复跑命令，`mapping_recheck_20261107.json:655-658`；`missing_evidence` 明确仍需正式 F40 证据，`:634`） |
| 缺什么 | ① 经 `test_reports/_harness/test_entry_adapter.py` 正式跑 `audit_mapping_recheck.py`；② 证据契约：run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）+ `selfcheck/red_first/defects`；③ (a)-(d) 补齐后的**再次重跑**与 diff 结果 |
| 验收判据 | 适配器 `exit 0`；`diff.ok=true`；`can_set_true_on_current_evidence` 由 false 转为有据的 true（仅在五类齐后）；六值/时间墙证据齐；任何失败按 `FAIL/BLOCKED/UNDECIDABLE` 如实登记 |
| owner | GB-B1 lead（执行）；独立复核由 (a) 的 GN-004 覆盖 |
| 证据落点 | 建议 `test_reports/f24gb/channelB/registry/adapter_run_<UTC>_mapping_recheck/`（run 级 + case 级） |
| 是否触发 GN-004 | **是**（最终翻转前复审；GN-004 复核重跑证据与 (a)-(d) 的闭环） |

### A.6 五类证据汇总矩阵

| 类 | 当前 | 缺口 | owner | 证据落点 | GN-004 |
|---|---|---|---|---|---|
| (a) §4.2/§4.5 独立审查 | 未执行 | 审查记录 + task_id + verdict | GB-B1 + R-05/GN-004 | `registry/review/r05_gn004_s42_s45_<UTC>.md` | 是 |
| (b) 18 孤立逐条裁决 | 18/18 pending | 18 条裁决记录 | GB-B1 + R-05/GN-004 | `registry/isolated_adjudication_<UTC>.json` | 是 |
| (c) 消费方 schema + 双通过 | 不存在 | schema + 双通过测试 | GB-B1 + GB-B2/消费方 | `registry/schema/**` | 并入 (a) |
| (d) 审计源哈希 pin | 部分（仅 recheck JSON） | 注册表内 pin + 失配断言 | GB-B1 | `registry/**` | 并入 (a) |
| (e) 重跑 + F40 证据 | audit_points PASS；mapping_recheck 未确认 | 适配器证据 + 补齐后重跑 | GB-B1 | `registry/adapter_run_<UTC>_mapping_recheck/` | 是 |

> **A 段结论**：`mapping_verified` 仍为 **false**。五类证据齐备并复审通过后，才允许以受审阅 append-only 台账记录翻转；**翻转 ≠ 136/136 已执行**。

---

## B. B1-02 受控 append-only 扩展计划

### B.1 15 条映射漏：字段与验收

来源：`mapping_recheck_20261107.json:94-607`（逐条 `items`）与 `semantic_map.delta.md:348-371`（18 条候选映射表）；15 条清单见 `mapping_recheck_20261107.json:600-606`（`映射漏:15`）。

**从源提取每条所需字段**（缺一不得提交扩展）：

| 字段 | 来源 | 用途 |
|---|---|---|
| `path_id` | `mapping_recheck_20261107.json` items / `semantic_map.delta.md:350-369` | 扩展对象路径（必须已在 65） |
| `group` | 同上 | 分组对账（B-01..B-05） |
| `proposed_class=映射漏` | `mapping_recheck_20261107.json:94-101`（rubric） | 分类资格 |
| `basis` | items | 语义映射理由（构造规则的语义依据） |
| `candidate_points[]` | items / delta 表 | 目标覆盖点（必须全部已在 136） |
| `candidate_points_all_in_136` | items | 必须为 true |
| `existing_paths_of_candidates` | items | 证明扩展只增路径多样性、不改点覆盖 |
| `point_coverage_impact` | items（当前均 `none`） | 点侧覆盖不降的判据 |
| `owner` / `next_step` / `review` / `disposition_unchanged` / `action_taken` | items | 责任与处置留痕（当前 `pending`、`none`） |
| 追加字段：`extension_id` / `approval_ref`（R-05/GN-004 task_id）/ `appended_at` / `base_sha256`（semantic_map pin）/ `supersedes=none` | 本计划新增 | append-only 可追溯与防漂移 |

**15 条路径**（`mapping_recheck_20261107.json` items；`semantic_map.delta.md:352-369`）：
`B01-G09`、`B02-V10`、`B02-V11`、`B02-V12`、`B02-V13`、`B02-V14`、`B03-D08`、`B03-D09`、`B03-D11`、`B04-F03`、`B04-F15`、`B04-F16`、`B05-E08`、`B05-E10`、`B05-E14`。
候选点（示例，全部已在 136）：`B01-G09→CS-19-a/CS-19-b/CS-12/CS-17`（归属不唯一，需 R-05 裁定）；`B02-V10→CS-02/CS-17`；`B02-V11→CS-05/CS-06`；`B02-V12→CS-10`；`B02-V13→CS-09/CS-11/CS-08`；`B02-V14→CS-02/CS-18`；`B03-D08→CS-14/CS-02`；`B03-D09→CS-12/CS-13`；`B03-D11→CS-14/CS-15`；`B04-F03→CS-06/CS-08`；`B04-F15→CS-17/CS-15`；`B04-F16→CS-18/CS-19-a`；`B05-E08→CS-15/CS-17`；`B05-E10→CS-01`；`B05-E14→CS-13/CS-15`（详见 `mapping_recheck_20261107.json` 各 item）。

**验收判据**：
1. 15/15 每条都有 append-only 台账行（`extension_id` + `approval_ref` + `appended_at` + `base_sha256`）。
2. 目标点全部 ∈ 136；目标路径全部 ∈ 65；不得新增/删除路径或覆盖点。
3. 每条 `point_coverage_impact=none` 经复算；点侧覆盖不降（每点仍 ≥1 路径；直方图只允许增加）。
4. 136↔65 复算仍自洽：若 15 条全部被接受，预期 `referenced=62`（47+15）、`isolated=3`、`paths=65`、`points=136`；若部分接受，按实际接受数重算且必须有对应 `isolated` 记录。
5. 重跑 `audit_mapping_recheck.py` 且 `diff.ok=true`；无 `unknown_path_refs` / `path_set_mismatches` / `isolated_flag_vs_unreferenced_mismatch`（`mapping_recheck_20261107.json:66-83`）。
6. 未获 R-05/GN-004 批准的条目保持 `exemption + pending`，不得提前改状态。

**owner**：GB-B1 lead + R-05/GN-004（`mapping_recheck_20261107.json:134` 等各条 owner）。
**证据落点**：建议 `test_reports/f24gb/channelB/registry/append_only_extensions_<UTC>.jsonl` + 重跑适配器证据目录；`semantic_map.delta.md` 的追加段（若需）只 append，不覆写 §一~§十三。

### B.2 3 条真实孤立：保留 136 外，归 delta/RT

| 路径 | 分类依据 | 去向 | owner | 验收 |
|---|---|---|---|---|
| `B04-F01` | 停止语义 L1 级联（状态机迁移/持久化）不在 f24 136 语义边界；对应 S5 新语义 delta `S5-F39-01/02/04`（`mapping_recheck_20261107.json:356-381`；`semantic_map.delta.md:361`） | 保留 136 外；归 f39 delta 覆盖复核（GB-M2/RT2） | GB-B1 + GB-M2(delta)/f39 owner | 有 delta 登记 id + 覆盖复核证据；不映射进 136 |
| `B04-F12` | 桥 `/healthz` `bridgeCounters` backlog 饱和/客户端分型/反事实 = 基建容量面，不在 136 行为类；相邻 `RT-S5-11`（`mapping_recheck_20261107.json:411-437`；`semantic_map.delta.md:363`） | 保留路径级基建面；容量/多开攻击面归 RT | f21/bridge infra owner + GB-RT lead | 有 RT 登记（邻近 RT-S5-11）+ 路径级证据计划；不入 136 |
| `B04-F13` | 桥生命周期受控场景（red/green/ablate_lock/ablate_restart…），安全边界待核（是否操作共享桥）（`mapping_recheck_20261107.json:439-465`；`semantic_map.delta.md:364`） | 先读头确认共享桥归属；若共享 → `restricted`，仅 SI / 协同授权执行；不入 136 | f21/bridge infra owner + GB-RT lead | 归属判定记录 + restricted/SI 授权记录 + 生命周期 RT 登记；不得单方操作共享桥 |

> 口径：三条**不扩展进 136**；其存在使 `isolated` 从 18 降到 3（在 15 条全部接受后）。若 15 条未全部接受，`isolated` 相应回升，仍须逐条有裁决记录。

### B.3 口径红线

1. **不得静默改 136↔65**：任何扩展只能 append；不得删点、删路径、改点 id、改路径 id、改历史执行态（`mapping_recheck_20261107.json:649-654`）。
2. **append-only 后 136↔65 仍自洽**：`paths=65`、`points=136` 不变；`referenced + isolated = 65`；`referenced ∩ isolated = ∅`；每点 ≥1 路径；每路径 ∈ runbook。
3. **点侧覆盖不降**：扩展只增加「点→路径」边，不减少；`point_side_coverage.path_count_histogram` 只允许增加（`mapping_recheck_20261107.json:84-93`）。
4. **状态值不动**：136 的 `executed/partial/unexecuted` 是历史基线，扩展不得改其值（`b1_brief.md:55`）。
5. **批准前置**：15 条与 3 条均须 R-05/GN-004 批准；未批准保持 `exemption + pending`（`mapping_recheck_20261107.json:607`）。

---

## C. RT-01 器械窗口 / 外部 oracle 修复计划（不跑）

### C.1 51U 构成（以 `rt2_brief.md §十` 为准）

| 来源 | 数量 | 明细 | 依据 |
|---|---:|---|---|
| RT-S5 | **14** | RT-S5-01..13（13）+ RT-S5-14（模式伪造重跑后 `UNDECIDABLE`） | `rt2_brief.md:242-245`、`:251-262` |
| RT-F13 | **29** | B6 17 + B7 12；含 C38–C44、C45、C46、C48–C55、X1–X8、DEPTH6/LONG50/STORM-LOAD/LEDGER-BURST | `rt2_brief.md:211-240`；`coverage_map.json:16-22`、`:50-59` |
| RT-F38 | **8** | `RT-U-05/14/15/17/18/19/20` + `A-GIT-01..11`（`machine_judgeable=false`） | `rt2_brief.md:247-249`；`oracles.md:91-98` |
| **合计** | **51** | 0 FAIL；0 BLOCKED；0 STALL/TIMEOUT（第三窗口终态） | `rt2_brief.md:251-262` |

> **红线**：`0 FAIL` 不等于「全好」；51U 转 PASS 必须**逐案 oracle**（`rt2_brief.md:276-277`；`volume_02_alignment.md:196-198`）。

### C.2 器械窗口类型与缺口映射

| 窗口类型 | 主要案 | 缺口性质 | 依据 |
|---|---|---|---|
| 开面板 / IDE 面板 | C38-REF-PULL、C39-LINE-REF、C40-CHAT-JUMP、C44-VISUAL-SEP | 需已开面板 + DOM/像素锚点 | `rt2_brief.md:215-224` |
| live coding / 增量写 | C41-LIVE-TRACE | 需 live coding 窗口 + 文件增量 | `rt2_brief.md:220` |
| 真实 EC-7 ask / 治理派发 | C42-EC7-WORKBENCH、C43-FOUR-GOV、X1-GOVDELEG、X2-DUALPENDING | 需真实 ask 路由 / 四族派发 / 双 ask | `rt2_brief.md:221-222`、`:238-240`；`oracles.md:116-119` |
| 嵌套 / 深度 | X4-NESTED-RECALL、X5-CHILD-TODO-DENY、DEPTH6、X7-MULTIROOT-LOCK、X8-LONGCHECKPOINTS | 需 6 级嵌套 / 子会话查询 API / 多 root / 长会话检查点 | `rt2_brief.md:233`、`:238-240`；`oracles.md:117-121` |
| 长会话 | LONG50、B7-X8 | 需 50 轮窗口（>5min 未授权） | `rt2_brief.md:234`；`oracles.md:125` |
| 风暴 / 账本突发 | STORM-LOAD、LEDGER-BURST | 需有界事件风暴 / 账本突发写窗口 | `rt2_brief.md:235-236`；`oracles.md:126-127` |
| 自有重启 / 杀自有 PID | C46-RESTART-REBUILD、C50-KILLOFF、C49-MULTIWINDOW | 需自有实例重启/第二窗口；只杀自有 PID | `rt2_brief.md:224-227`；`oracles.md:107`、`:109-110` |
| 私有桥 SI | C51-KILLBRIDGE | 需私有桥 SI 面；共享桥禁杀 | `rt2_brief.md:228`；`oracles.md:111` |
| CDP 注入 harness | RT-U-05-live-injection、RT-U-14-live-out-of-band | live CDP 注入 harness 未接线 | `oracles.md:91-92`；`rt2_brief.md:249` |
| git 子进程窗口 | RT-U-15-git-hardening、A-GIT-01..11 | 需受控 git 子进程/仓库窗口 | `oracles.md:93-94` |
| 550k / RTO-SA | RT-U-17-true-o1、RT-U-18-550k-memory、RT-U-19-disaster-reachability、RT-U-20-rto-sa-forgery | 550k 基准未授权；需 owned restart / RTO-SA harness | `oracles.md:95-98` |

### C.3 外部 oracle 三阶段（19 核心 → 29 红队 → B live）

来源：`S5_REPLAN_v2.md:114`（W5-L8「f38 external oracle + RTO/SA」：`19 核心→29 红队→B live`）。

| 阶段 | 范围 | 通过的硬条件 | 未接线的判定 |
|---|---|---|---|
| 1. 19 核心 | f38 核心确定性/库级 oracle | 逐案 oracle 机判字段齐、执行级证据 | **未接线 = `UNDECIDABLE`**，不得判 PASS |
| 2. 29 红队 | RT-F13 29 案（B6 17 + B7 12） | 每案 oracle 逐条满足；器械窗口真实发生 + 自检/红先证成立 | 同上 |
| 3. B live | 通道 B / RT-S5 14 + RT-F38 8 的 live 面 | 提示词注入驱动端到端行为链；逐环机判 | 同上 |

判据语义（强制）：外部 oracle 未接线 / live 端口不可达 / 器械自检不成立 ⇒ `UNDECIDABLE`，不得判 PASS（`semantic_map.delta.md:99`，`S5-F38-02`；`oracles.md:16-22`）。

### C.4 51U 转 PASS 的逐案要求

1. **逐案 oracle**：每案须满足其 `oracle` 字段（判据正文 = `cases.json` 的 `oracle`；索引摘要 = `oracles.md:44-143`）。
2. **器械自检**：DOM 锚点命中数 >0；reload 类 `timeOrigin` 变 + `nav_type=reload`；注入类核侧可检索；进程类 owner 一致；锚点命中 0 不得报渲染缺陷（`AGENTS.md §4.13` 器械自检纪律）。
3. **红先证**：RED = 反事实断言触发 `AssertionError`；GREEN = 正向断言通过；`pair_ok=true`；两跑同时成立（`AGENTS.md §4.13`；`rt2_brief.md:59`、`:66`）。
4. **证据契约**：run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`（`checklist.md:13`）。
5. **禁止**：以「0 FAIL」「攻击没成功」「产品没崩」判绿；以 `BLOCKED/UNDECIDABLE` 写 PASS（`oracles.md:14`；`rt2_brief.md:276-277`）。

### C.5 跨线协同：使用 `M4-ringofamphoreus`（别名「翁法罗斯之环」）

| 项 | 内容 |
|---|---|
| 调用条件 | RT-01 若涉及跨直线/跨支线协同，使用 `M4-ringofamphoreus`（别名「翁法罗斯之环」）（`volume_02_alignment.md:190-193`、`:215`） |
| 本波边界 | **本波不造 skill**；`M4-ringofamphoreus` 另立 **X-M4** 独立工作流（`S5_REPLAN_v2.md:184-196`）。本节只写**调用/协同计划**，不产出 skill 本体、不跑 60 组召回实验 |
| 依赖 | X-M4 落 skill → RT-01 跨线时调用 → RT-01 优质样本回灌 → skill 增强；互为输入、必须串接（`S5_REPLAN_v2.md:195`；`volume_02_alignment.md:272`） |
| 协同纪律 | 涉共享面/跨线冲突按 `cross-branch-coordination`（协同锚点 → 逐级请示 → 冻结-协商-共识/呈人类）；不得单方强推（`AGENTS.md §4.15`） |
| 验收 | 跨线共识记录 + 独立拓扑修复 + 复测证据；skill 回灌留痕（`S5_REPLAN_v2.md:125`，W6-G2） |

> **RT-01 作为优质反馈样本回灌增强 skill**：人类原意是把 RT-01 当样本，对 skill 行为做反馈/增强/更新（`volume_02_alignment.md:190`、`:193`）。该动作**依赖 X-M4 已落 skill**；未落盘前只登记「样本候选」，不得声称 skill 已增强。

### C.6 W6 可执行清单 + 前置门 + owner

| W6 项 | 内容 | 前置门 | owner | 证据落点 | 回退 |
|---|---|---|---|---|---|
| W6-G1 | GB2 live：A1-04 重跑、A1-03 两 shard、B2-06 11 案、B2-07 A2、**RT-01 复跑**、B2-04 700s | preflight（实例归属/端口三源/agent API/madoka/路由/provider/输入口/资源）；avail≥6144MB；RSS<1GB；SI 私有面就绪 | GB leads | `test_reports/f24gb/{channelA,channelB,redteam}/**` + F40 适配器证据 | V-GB-2 处置前 |
| W6-G2 | B2-05 真实跨线实践（X-M4 与 RT-01 共用） | X-M4 skill 已落（或可用初版）；跨线代表 + 石心十人协同窗口 | GL-M4 + GB-RT2 | 跨线共识 + 复测 + skill 回灌留痕 | 无 skill |
| W6-G3 | M2/F1/F2 + v4 HARD-5 处置 | M2 定稿复核；GB-F1/GB-F2 冻结记录；V-GB-2 逐条 | GB-M / 主线程 | `test_reports/f24gb/freeze/**` + `semantic_map.delta.md §十三` | 现行基线 |
| W6-G4 | V-GB-1 / V-GB-3 收口 | V-GB-2 逐条处置完成 + 证据补齐 + 人类批准 | GB + 人类 | 冻结资格 / 有限放行记录 | V-GB-2 处置前 |

> 前置门（每案）：preflight 全项 PASS、资源门、SI/私有面（若涉共享桥/多开）、代码级时间墙（step 30s / case 120s / whole 300s / stall 30s）、`finally` 精确清理（`AGENTS.md §4.13/§4.16`；`b1_brief.md:149-150`）。
> 所有正式执行必须经 `test_reports/_harness/test_entry_adapter.py`（唯一测试入口，`AGENTS.md §4.13 F40`）；未接线/未授权一律 `UNDECIDABLE`，不得写 PASS。

---

## D. GLOBAL-01 链尾收口计划

### D.1 逐项现状与缺口

| 项 | 当前状态 | 缺口 | owner | 证据落点 | 复跑窗口 |
|---|---|---|---|---|---|
| **A2 live（B2-07）** | **未执行**（`volume_02_alignment.md:178-187`） | 启动 A2 live（L3–L5/SI）；六值证据；未执行不得写 PASS | f24-golden-baseline / GB-A2 lead | 建议 `test_reports/f24gb/channelA/a2_live/<UTC>/`（待 GB-A2 owner 确认最终落点）；F40 适配器证据 | 资源窗 + preflight 通过后（W6-G1） |
| **M2** | 静态对账已落：`semantic_map.delta.md §十三`、`M2-RECON-01`（`:415`）；但 **M2 定稿待复核、V-GB-2 未裁**（`:415`） | 复核/定稿；V-GB-2 逐条 | GB-M lead | `test_reports/f24gb/m2/**` + `semantic_map.delta.md §十三` | 静态复核窗（W6-G3） |
| **F1（GB-F1）** | **未开始**（`tasks.md:67` 状态「未开始」） | R-GB 冻结记录 / 环境指纹 / 退化说明；依赖 A2/B2/RT2 + M1/M2 + R-00 | GB-F lead | `test_reports/f24gb/freeze/R-GB.json`、`environment.txt`、`degradation.md`（`topology.md:134`） | A2/RT 收口后（W6-G3） |
| **F2（GB-F2）** | **未开始**（`tasks.md:68` 状态「未开始」） | 冻结快照 + residual.md（18 项残值）；依赖 F1 + M2 | GB-F lead | `test_reports/f24gb/freeze/R-GB-snapshot/**`、`residual.md`（`topology.md:135`） | F1 完成后（W6-G3） |
| **v4 T1-R4 HARD-5 处置** | **静态已修净**：v5 修正后 GN-004 T1-R5 = 警示放行（HARD=0 / SOFT_BLOCK=0）（`gn004_t1_r5.md:5`；`gn004_t1_r4_fix.md`；`checklist.md:283`） | 但 **V-GB-2 未逐条裁决**；GLOBAL-01 验收仍未闭合（不得以已修净代替 V-GB-2） | GB leads + 主线程 | `ledger/gn004_t1_r4_fix.md`、`ledger/gn004_t1_r5.md` + V-GB-2 记录 | V-GB-2 裁决窗（W6-G3/G4） |

> 注：GLOBAL-01 在 `volume_02_alignment.md:239` 把「M2/F1/F2 未做、v4 HARD-5 未处置」列为前置；按当前证据，M2 静态段已落但未定稿、HARD-5 静态已修净但 V-GB-2 未裁。**计划以「仍未闭合」为准，不把静态进展写成闭合**。

### D.2 链（不提前收口）

```
V-GB-2（逐条处置）
  → A2 live（B2-07）+ RT-01 收口
  → M2 定稿 + GB-F1 + GB-F2
  → V-GB-1（延后冻结门：重评触发 = V-GB-2 逐条完成 + 证据补齐 + 人类批准）
  → V-GB-3（可用 ≠ 永久冻结 ≠ 基线完成）
```

依据：`volume_02_alignment.md:237`（GLOBAL-01 链）、`:244-264`（V-GB-1/V-GB-3）、`:341`（GLOBAL-01 链尾节点）；`S5_REPLAN_v2.md:120-127`（W6 顺序：GB2 → A2/RT2 → M2/F1/F2 → V-GB-1/3）。

### D.3 阻塞标记（明确）

> **基线可信阻塞**：在 **A2 live（B2-07）+ M2 定稿 + GB-F1 + GB-F2 + v4 T1-R4 HARD-5 的 V-GB-2 处置**完成前，**GLOBAL-01 不闭合**，并**阻塞 GB3 收口 / 分发基线「可信」宣称**（`volume_02_alignment.md:241`；`DECISION_ALIGNMENT.md:88`）。
>
> 但 GLOBAL-01 **不阻塞 S5_REPLAN 其余条目的编排**（`volume_02_alignment.md:241`）。GLOBAL-01 为**链尾节点**，**不提前收口**（`volume_02_alignment.md:341`）。
>
> `V-GB-3` 的「可用」放行 **不等于** 基线可信/收口完成（`volume_02_alignment.md:294`、`:262`）。

### D.4 每项复跑窗口与证据契约

1. **A2 live**：资源窗 + preflight（实例归属 / 端口三源 / agent API / madoka 真实 UI 开关 / 路由 / provider / 输入口 / avail≥6144MB）→ F40 适配器 → 六值证据；未执行即 `UNDECIDABLE`（`volume_02_alignment.md:185`）。
2. **RT-01 复跑**：W6-G1；按 C.4 逐案 oracle；0 FAIL 不作 PASS 依据（`S5_REPLAN_v2.md:124`；`rt2_brief.md:276-277`）。
3. **M2**：静态复核 + `audit_m2_delta.py`（`semantic_map.delta.md:417-426`）；定稿待复核，不得以静态通过代替 V-GB-2。
4. **F1/F2**：按 `topology.md:134-135` 的落点与字段；F1 依赖 A2/B2/RT2 + M1/M2 + R-00；F2 依赖 F1 + M2；残值 18 项逐条，不得写绿（`checklist.md:47-48`、`:65`）。
5. **V-GB-1**：重评触发 = V-GB-2 逐条处置完成 + 证据补齐 + 人类批准；延后 ≠ 拒绝 ≠ 冻结（`volume_02_alignment.md:250-253`）。
6. **V-GB-3**：仅批准「可用」；永久冻结另行，且不凌驾 GLOBAL-01（`volume_02_alignment.md:261-264`）。

---

## 声明

声明：本文件不宣称任何闭合，未跑 live/dev，`mapping_verified` 保持 false，未把 FAIL/UNDECIDABLE 改 PASS。本文件仅为静态分析与计划；所有路径/行号引用以所列文件为准，未在读取范围内的证据不冒充已核实。
