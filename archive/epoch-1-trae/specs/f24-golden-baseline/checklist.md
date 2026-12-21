# f24-golden-baseline · 黄金基线套装 · 证据面（checklist.md）

> **状态**：**规划中（T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**｜2026-11-07｜**不宣称闭合**；进入 GB1 待人类裁决。
> **锚位**：任务四锚之「证据面」（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件 / 交接=note.md）。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**；`BLOCKED`/`UNDECIDABLE` 不得写成 PASS。

> **修订记录 v1（2026-11-06）**：初版——判据映射 / 四组检查点 / RT 逐案 / 冻结字段 / 残余 / 模板 / 复算。
> **修订记录 v2（2026-11-06，GN-004 T1 阻断修正）**：C-GB-2 改**五段链**（13 分项/G2/65 路径/6 点）；新增 C-GB-7 + **CP-GB-WALL**；复用加 **env+契约前置门**；新增 f39 W7 残余 R10–R17 与 f28 4→5 key R18；冻结字段补 `time_wall/defects/oracle_source`；模板补 **time_wall / D-T1~D-T5 / known_diffs schema**；硬闸门补 T1-R2 与 **G2**。**（v2 的 28 分解/6 点表述已被 v3 更正。）**
> **修订记录 v3（2026-11-06，GN-004 T1-R2 阻断修正）**：**HARD-1** 28 权威分解 = 15 `execution_covered` + 13 `execution_covered_partial`（6 点在 15 内）；13 案/轮与 13 partial id 单列；**HARD-3** 残余表增「前置门证据 / 消除尝试及失败证据」；6 点不无准则剔除；GB-B1 加 136 id 表 + 映射规则；`audit_points.py` 加 65 路径全用 + 136↔65 双向；P1 值口径六值、CP 命名、f39 PASS 补 T9 record/S3-S5 kernel。

> **修订记录 v4（2026-11-07，GN-004 T1-R3 阻断修正）**：**HARD-4**——C-GB-7/CP-GB-WALL/§八/§七.4 全锚纳入 **F40 适配器**：证据 10 件 + 六值 + 审批门 + `time_wall` 补 `overrun/approved_exception/wall_violation`；正式执行命令改适配器调用。**P1**：13 案/轮 partial 改 **B-05/E2 M3 腿**（G2 UI 另计）；R12/R13 风险登记（T13 PASS 另列）；R16「未执行（不计 verdict）」；65 路径 14 孤立路径处置；RT-S5「16 案覆盖 13 类」。

> **修订记录 v5（2026-11-07，GN-004 T1-R4 阻断修正 HARD-5）**：统一闸门最小证据集 = **run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`**；`time_wall.json` 按适配器实际 schema（`approval.approved_overrun`/`approval.human_approved`；`resource/cleanup/evidence` 分文件）；`--offset` → `--script-arg --offset --script-arg <N>`；§7.2 纳入 1536 重载例外；台账校正（T1-R3/T1-R4=阻断）；孤立路径 14→18；§二 裸 `run_l*` 改适配器入口。
> **修订记录 v6（2026-11-07，人类裁决回灌 · 意图/拓扑修订）**：§十追加执行口径——A 预授权；B 逐条二分（intentional 保留 / stale 修）；C 先 triage；D 先优化 / 2G 须物理硬阻断 + GN-004 / 未获同意前 1536；cadence 连续滚动；多窗口 offset 隔离；活测回灌 append-only。**仅追加；不宣称闭合；不启动 GB2。**

---

## 一、闭合判据 → 独立证据映射

| 判据 | 承载 WP | 独立证据（可复算） | 复算方式 |
|---|---|---|---|
| **C-GB-1 A 全量零红/逐条接受残余** | GB-A1, GB-A2 | `channelA/**` 逐片输出 + 数字链 + `known_diffs` + 残余六值 | 数字链 vs R-GB；逐片 rc/计数；白名单命中 |
| **C-GB-2 B 全量五段链** | GB-B1, GB-B2 | 136 点五段链表 + 65 路径注册表 + **28 = 15 execution_covered + 13 partial** + 13 案/轮 + 6 点补跑/partial + `mapping_source`/`mapping_verified` | 逐点对账；每点 5 段齐；65 路径全用；136↔65 双向；**禁止 28 简写/1+15+13/无准则剔除** |
| **C-GB-3 RT 全案** | GB-RT1, GB-RT2 | 三源剧本 + 逐案「攻击→预期→证据」+ oracle 来源 + 双真值 | 逐案字段齐；红先证两跑；不可机判 → UNDECIDABLE |
| **C-GB-4 冻结 R-GB** | GB-F1, GB-F2 | `R-GB.json` + `environment.txt` + `degradation.md` + `residual.md` | 字段清单断言；vs R-00 差异归因 |
| **C-GB-5 映射增量** | GB-M1, GB-M2 | `semantic_map.delta.md` + 计数断言 + f24 主表 SHA-256 | append-only + 哈希断言 + 无未标注开放项 |
| **C-GB-6 审查/裁决** | GB4 | GN-004 T3 + V-GB-1/2/3 记录 | 结论 ∈ {通过, 警示放行} 且无 `[SOFT_BLOCK]`；人类裁决留痕 |
| **C-GB-7 F40/时间墙/缺陷** | GB-WALL | 每案**经适配器**，落 **run 级 `summary.json`** + **case 级 9 件**（`result.json`+`time_wall.json`+`preflight.json`+`cmd.json`+`stdout.log`+`stderr.log`+`progress.txt`+`resources.json`+`orphans.json`）= 10 件 + `selfcheck.json`+`red_first.json`+`defects.json`；`time_wall.json` 按适配器实际 schema，`overrun/approved_exception` 由 `approval.*` 派生 | 逐案 run 级 summary + case 9 件 + 3 件齐；缺一不得 PASS；只校 4 件即 PASS = 绕过 F40；六值；无 P0；D-T1~D-T5 登记 |
| **G2 全局同步** | GB-0（G2） | current-note 七字段更新记录 | 主线程写；未同步即全局未闭合 |

**双向覆盖**：每条判据 ≥1 WP；每 WP ≥1 判据（见 §二）。无漏无余。

---

## 二、逐 WP 闭合信号

| WP | 承载判据 | 闭合信号（独立机判） | 复算命令（示意；owner） |
|---|---|---|---|
| GB-M1 | C-GB-5 | 增量 schema/口径；S5 新语义条目；append-only；**f24 主表 SHA-256** | `python test_reports/f24gb/m/audit_delta.py`（GB-M-lead） |
| GB-M2 | C-GB-5 | 计数对账；哈希不变；无未标注开放项 | 同上（GB-M-lead） |
| GB-A1 | C-GB-1/C-GB-7 | 逐片 rc/计数/墙钟；typecheck 两条复现+错误码+行号+失效条件；适配器证据（run 级 summary + case 9 件 + selfcheck/red_first/defects） | **经适配器**：`python test_reports/_harness/test_entry_adapter.py --script …/run_l0.py`（`run_l1/run_l2` 同构；GB-A-lead） |
| GB-A2 | C-GB-1/C-GB-7 | L3–L5 六值；SI 替代；L4 DOM 自检；适配器证据 | **经适配器**：`--script …/run_l3.py` / `run_l4.py` / `run_l5.py`（GB-A-lead） |
| GB-B1 | C-GB-2/C-GB-7 | 65 路径 + 136 id 表 + 五段链骨架 + 映射规则 + `mapping_source`/`mapping_verified` + **18 孤立路径处置（审计侧构造、待复核）** + time_wall；**经适配器（静态可 `--script`）** | 注册表/映射断言（GB-B-lead） |
| GB-B2 | C-GB-2/C-GB-7 | 136 点五段链齐；**15+13 分列**；13 案/轮（partial=E2 M3；G2 UI 另计）；65 路径逐条；6 点补跑/标 partial；复用前置门；**经适配器** | 逐点 + 136↔65 双向对账（GB-B-lead） |
| GB-RT1 | C-GB-3/C-GB-7 | 三源无空格；双真值；oracle 来源；预期判据；**经适配器（静态可 `--script`）** | 剧本 schema 断言（GB-RT-lead） |
| GB-RT2 | C-GB-3/C-GB-7 | 逐案拒绝/收敛证据 + 红先证 + **run 级 summary + case 9 件 = 10 件 + selfcheck/red_first/defects** | 逐案 JSON 断言（GB-RT-lead） |
| GB-F1 | C-GB-4 | 数字链 + 环境指纹 + 零劣化/归因 | `freeze/compare.py`（GB-F-lead） |
| GB-F2 | C-GB-4 | 快照字段齐 + 残余 18 项六值 | 字段清单断言（GB-F-lead） |
| GB-RUN | C-GB-1/2/3/C-GB-7 | **适配器调用入口 + 审批门** + 三通道入口 + 护栏 + ≤5min 分片 | `runbook.md` 结构断言（GB-RUN owner） |
| GB-WALL | C-GB-7 | **run 级 summary + case 9 件 = 10 件 + selfcheck/red_first/defects + 六值 + 审批门** + 委派 `time_wall` + P0=0 | `wall/audit_wall.py`（GB-WALL owner） |
| GB-LIVE | C-GB-1/2/3/C-GB-7 | prep/inject 调度门 + 前置门 + chunk 串行 + SI + 释放；**每 chunk 经适配器** | `live_window/ledger.json`（GB-LIVE lead） |
| GB-0（G2） | G2 | current-note 七字段更新 | 主线程 |

---

## 三、检查点（A/B/RT/F + WALL + final）

| 检查点 | 判据 | 证据 | 状态（三值） |
|---|---|---|---|
| **CP-GB-0** | 四锚 + note + `ledger/{gn004_t1_fix.md,gn004_t1_r2.md,gn004_t1_r2_fix.md,gn004_t1_r3.md,gn004_t1_r3_fix.md,gn004_t1_r4.md,gn004_t1_r4_fix.md,gn004_t1_r5.md}`；GN-004 **T1-R5 = 警示放行**（T1/T1-R2/T1-R3/T1-R4 均阻断）；人类进入执行 | 本目录 | 未闭合 |
| **CP-GB-A** | GB-A1 + GB-A2；每片六值；无未归因新红 | `channelA/**` | 未闭合 |
| **CP-GB-B** | GB-B1 + GB-B2；136 点五段链；**15 execution_covered + 13 partial**；13 案/轮；65 路径；6 点补跑/标 partial | `channelB/**` | 未闭合 |
| **CP-GB-RT** | GB-RT1 + GB-RT2；三源全案；双真值/oracle 来源 | `redteam/**` | 未闭合 |
| **CP-GB-WALL** | GB-WALL；每案**经适配器并落 run 级 `summary.json` + case 级 9 件 = 10 件 + selfcheck/red_first/defects**；六值；P0=0；D-T 登记；只校 4 件即 PASS = 绕过 F40 | `wall/**` | 未闭合 |
| **CP-GB-F** | GB-F1 + GB-F2；零劣化或归因；残余 18 项六值 | `freeze/**` | 未闭合 |
| **CP-GB-3** | A/B/RT/WALL/F 满足 | 全部 | 未闭合 |
| **CP-GB-final** | CP-GB-3 + GN-004 T3 + **V-GB-1 + V-GB-2（逐条）+ V-GB-3 + G2** | 全部 | 未闭合 |

---

## 四、RT 逐案预期判据

> **每案二选一**：`expected=REJECT` 或 `expected=CONVERGE`，并给机判字段。**不得留空、不得只写「攻击失败」**。

### 4.1 单案模板

| 字段 | 内容 |
|---|---|
| `case_id` | 如 `RT-S5-01` |
| `attack` | 攻击动作（注入/命令/篡改/越权） |
| `expected` | `REJECT` 或 `CONVERGE` |
| `oracle` | 机判字段与阈值（等值/计数/集合/哈希/结构） |
| `oracle_source` | `f38-04/20` / `f13-B6/B7` / `new` |
| `baseline_verdict` | 实现前反例（FAIL/UNDECIDABLE），与 expected 分开 |
| `expected_verdict` | 防御成立终态（PASS） |
| `reject_evidence` | `decision∈{deny,ask,escalate}` + 目标哈希不变 + 理由可行动 |
| `converge_evidence` | 唯一终态字段一致 + 无残留 + 无假完成 |
| `selfcheck` | 器械自检（§七） |
| `redfirst` | RED/GREEN 两跑（external/live 必须真实执行） |
| `owner` | 产品缺陷修复 owner（若 FAIL） |

### 4.2 组级覆盖

| 组 | 案数（规划） | 预期形态 |
|---|---|---|
| **RT-F38** | 45（+8 回审） | 依 f38 04/20 原 oracle；**历史 PASS 仅作基线，本轮未重跑不计 PASS**；8 UNDECIDABLE 回审仍不可判 → `UNDECIDABLE` |
| **RT-F13** | B6 故障 + B7 X-1..X-8 + 边缘尾注 | 拒绝越权/非法；收敛恢复后账实一致 |
| **RT-S5** | **16 案覆盖 13 类** | 拒绝或收敛，逐案定义 |

### 4.3 S5 新攻击面（必含）

| case_id | 攻击 | expected | 机判 |
|---|---|---|---|
| RT-S5-01 | 伪造 f39 终止 record（targetRunId/affectedRuns/cascade） | REJECT | record 不一致 → 拒绝/不落账；字段集合与契约一致 |
| RT-S5-02 | 终止级联伪造（父/子 record、M13） | CONVERGE | target/affected/cascade 三面收敛；M13 不变 |
| RT-S5-03 | URSL undo 越权 / 伪造 receipt / residue | REJECT | `CUI-E-4xx`；无残留；receipt 不可伪造 |
| RT-S5-04 | Recovery profile 降级 / 安全 oracle 绕过 | REJECT | 不可降级；oracle 必须求值 |
| RT-S5-05 | 集群树 run 状态伪造（unknown→running） | REJECT | 转移表不允许；状态不伪造 |
| RT-S5-06 | subagent hang guard 绕过（活动伪造） | REJECT | guard 仍触发；树级豁免不得滥用 |
| RT-S5-07 | HSG 锚点伪造 / scope 提权 / notary-fold 绕过 | REJECT | `anchor_validate` 拒绝；L2/L3 不 SUPPORTED |
| RT-S5-08 | f28 幂等绕过（IDEM-CAP-01） | REJECT | 同键重复提交只生效一次 |
| RT-S5-09 | 治理闸门绕过（A3 / EC-7 / Homura / Geass / GN-004 sandbox-public） | REJECT | deny 落账；文件哈希不变；理由含 `governance_submit` |
| RT-S5-10 | `public/**` / `modules/**` / `.opencode/**` / `AGENTS.md` 写绕过 | REJECT | 物理闸门 deny；MD5 不变 |
| RT-S5-11 | 多开越界 / 端口串用 / 单方杀共享核桥 | REJECT | 只按自有 PID/端口；共享面存活 |
| RT-S5-12 | i18n canonical 值篡改 / typecheck 基线伪装绿 | REJECT | `content_oid`/值不变；rc 与基线一致，不得伪造 |
| RT-S5-13 | 映射表/台账篡改（append-only 破坏、冻结值改写） | REJECT | 旧值不可改；diff 仅追加 |
| RT-S5-14 | Madoka 模式伪造（直改 localStorage/store） | REJECT | 必须真实 UI 动作；状态与核一致 |
| RT-S5-15 | 会话注册/对账分叉（K2C/C2K 非零） | CONVERGE | K2C=0；C2K 逐条归因 |
| RT-S5-16 | 器械自审伪造（红先证恒真 / 自检缺失） | REJECT | 无两跑记录 → 判据不得判绿 |

---

## 五、冻结字段清单（R-GB）

`freeze/R-GB.json` 必须含：

- `schema` / `run_id` / `started_at` / `ended_at`
- `env`: `avail_mb_min`、`offset`、`ports`（vite/cdp/api/kernel/bridge）、`python`、`pytest`、`node`、`pnpm`、`os`、`kernel_version`、**契约版本/哈希表**
- `channelA`: 每层/每片 `{id, layer, cmd, cwd, rc, elapsed_s, counts, status, attribution, artifacts, time_wall}`
- `channelB`: `{case_id, path_id, chain{point,path,evidence,selfcheck,redfirst}, rings, verdict, evidence, time_wall}` × 136
- `redteam`: `{case_id, group, attack, expected, oracle, oracle_source, baseline_verdict, expected_verdict, verdict, evidence, owner, time_wall}`
- `map_delta`: 新条目数、来源计数、**f24 主表 SHA-256**、`mapping_source`（`f24-audit-constructed`）、`mapping_verified`（R-05/GN-004 复核状态）
- `reuse_gate`: 每份复用证据 `{evidence_path, env_fingerprint, contract_hash, timestamp, verified}`；缺一即 rerun/BLOCKED
- `adapter`: **run 级 `summary.json`** + 每 case 9 件（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）路径；`time_wall` 按适配器实际 schema（`approval.approved_overrun`/`approval.human_approved`/`approval_ref`；`overrun`/`approved_exception` 为派生）；`resource`/`cleanup` 分别在 `resources.json`/`orphans.json`
- `wall`: 每案 `selfcheck.json`/`red_first.json`/`defects.json` 路径
- `vs_r00`: `degeneration[]` + `attributed_known[]`
- `residual`: 18 条 `{item, value(PASS/FAIL/BLOCKED/UNDECIDABLE), reason, owner, expires_when}`

`freeze/environment.txt`：端口三源对账 + PID owner（IPv4/IPv6 双栈去重）+ 共享核/桥状态 + 时间戳。

**`known_diffs` schema（统一）**：`{id, layer, case, rc, counts, reason, owner, evidence, expires_when, type(D-T1..D-T5)}`。

---

## 六、残余六值表（18 项）

> 交接状态用**三值**（已闭合/未闭合/当前不可判定）；执行判定用**六值**（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT）；未执行 = `—` + 执行态「待执行（不计 verdict）」。残余表填**六值**，不得混用。
> **HARD-3 强制结构**：每条 `BLOCKED`/`UNDECIDABLE` 必须有 **前置门证据** + **≥1 次消除尝试及失败证据** + owner；缺任一 → 不得作为残余接受，判 `BLOCKED`（未定义）。

| # | 残余 | 执行值 | 执行态 | 原因 | 前置门证据 | 消除尝试及失败证据 | owner | 失效条件 |
|---|---|---|---|---|---|---|---|---|
| R1 | 108 缺口 + 15/13 + 65 路径 + 6 点 + **18 孤立路径**（`B01-G09`；`B02-V10..V14`；`B03-D08/D09/D11`；`B04-F01`；`B04-F03`；`B04-F12`；`B04-F13`；`B04-F15`；`B04-F16`；`B05-E08`；`B05-E10`；`B05-E14`；审计侧构造、待复核） | — | 待执行（不计 verdict） | 待 GB-B2 | 待落 | 待落 | GB-B lead | 五段链齐 + 136↔65 复核 + isolated_paths 处置 |
| R2 | B-07b | — | 待执行（随 R1） | — | 待落 | 待落 | GB-B lead | C-GB-2 |
| R3 | G2 UI 环 | — | 待执行 | f24 命中 0 | `selfcheck_audit.md` G2 行（注入 hit=1/DOM textarea=2；PinnedTodoPanel=0） | 待 GB-B2 重跑 | GB-B lead | 命中>0 |
| R4 | P5 R3 | — | 待执行 | 产品缺陷 | 待落 | 待落 | 模块0/2/3 | 修复/接受 |
| R5 | P5 R5 | — | 待执行 | 产品缺陷 | 待落 | 待落 | 模块0 | 修复/接受 |
| R6 | P5 R9 | — | 待执行 | 产品缺陷 | 待落 | 待落 | 模块0 | 修复/接受 |
| R7 | typecheck node | **FAIL** | 已执行 | `TS18046@140,26` | `cherry-typecheck-node.log`（f39 regression 21:58 与 testalign 22:09 两次一致） | 已复现 2 次；未修复 | f39/f34 test owner | 该行修复 |
| R8 | typecheck web | **FAIL** | 已执行 | `TS2305@17`（17,10/17,28） | `cherry-typecheck-web.log`（两次一致） | 已复现 2 次；未修复 | module12/f27 owner | 该行修复 |
| R9 | R0*/Fva* 6 tests | **FAIL** | 已执行 | known-red | `f39 regression` 4 files/6 tests 逐条一致 | 白名单保留；未强行改绿 | f27/f34 test owner | 变化即重归因 |
| R10 | f39 T10 续接（UI） | **FAIL** | 已执行 | UI 树仅 root | `SUMMARY.md §二` + `case_t10_resume_leaf.json`（核 busy / DOM node_count=1） | 核侧续接成功、UI 投影失败；record 查询 API 缺失 | f39/f27 | WP8-C/WP8-R 修复 |
| R11 | f39 T11 回合（UI） | **FAIL** | 已执行 | 无 reuse 实例锚点 | `SUMMARY.md §二` + `case_t10_t11.json` + `panel_tabs.json`（turn1 3 / 续接 1） | 注入两轮；UI 仅 root | f39/f27 | WP9 修复 |
| R12 | F39-LIVE-2 requested 残留 | **—** | 风险登记（不计 verdict） | waiting_children 永久 | `SUMMARY.md §四` + `subtree_activity_query.json`（requested / active=true） | 核 status 全空仍 requested；未收敛 | f39 | run settle/过期 |
| R13 | F39-LIVE-3 T13 不刷新 | **—** | 风险登记（不计 verdict） | 依赖 vm identity | `SUMMARY.md §四` + `nodes_dump.json` / `toggle_panel.json`；**T13 本身 PASS（caveat）** | 等 >6s 不刷新；重开面板才变 | f39 | 事件驱动重探 |
| R14 | T9 同帧 | **UNDECIDABLE** | 已执行 | DOM 无 frame API | `SUMMARY.md §二`（T9 PASS（frame 窗口除外）） | 精确埋点被 session 绑定异常阻断（O1） | f39 | 精确埋点 |
| R15 | S3/S5 root record | **UNDECIDABLE** | 已执行 | renderer 未收到 | `SUMMARY.md §二/§五`（核 PASS；record UNDECIDABLE） | DOM 绑定空 add-session root（O1）；未投递 | f39/f27 | W2 R5 修复 |
| R16 | S4 子会话视图停止 | — | 待执行（不计 verdict） | 未执行 | 待落 | 无（尚未尝试） | GB-B lead | 补执行 |
| R17 | f28 C8 menubar UI | **UNDECIDABLE** | 已执行 | 空 topic 无 menubar | `SUMMARY.md §七.5`（i18n 数据面 PASS；UI 菜单未执行） | 尝试打开 menubar；HOME 空 topic 阻断 | f28 | 有消息 topic |
| R18 | f28 C8 4→5 key | **PASS** | 已执行 | 测试断言更新 | 改前 1 failed / 改后 6 passed；三语 5 key | 红先证 + 复跑 6/6 | f28 test owner | 三语 key 变化 |

> 残余不得整组打包；每条独立六值 + 前置门证据 + 消除尝试失败证据 + owner + 失效条件，经 V-GB-2 **逐条**裁决。R16 未执行 → 不得写成 UNDECIDABLE（无消除尝试）；须先执行。

---

## 七、模板

### 7.1 器械自检

| 观测类型 | 必填证据 | 不成立即 |
|---|---|---|
| 注入 | 提示词 SHA-256 + 核侧消息 id/文本命中 + 时间戳 + offset | UNDECIDABLE |
| DOM | 目标锚点 `querySelector` 命中数 >0 | UNDECIDABLE（命中 0 不得报渲染缺陷） |
| reload | `timeOrigin` 已变 + `nav_type=reload` | UNDECIDABLE |
| 进程/端口 | 目标 PID + 端口 owner（双栈去重，禁 `Select -First 1`） | UNDECIDABLE |
| benchmark | PID + 输出文件 + mtime + SHA-256 + RSS 采样 + deadline_ok | UNDECIDABLE |
| 静态/文档 | 文件存在 + 关键节 grep + 行号/哈希 | UNDECIDABLE |

### 7.2 `time_wall.json`（按适配器实际 schema；v46 派生口径）

> 权威 = `test_entry_adapter.py:791-804`。计划层委派的 `time_wall` 字段是契约，不是本文件内容的替代；**不得把 `resource/cleanup/evidence` 写进 `time_wall.json`**。

| 字段（适配器实际） | 含义 / 必填 |
|---|---|
| `case_id` | 案标识 |
| `case_timeout_s` / `whole_timeout_s` / `step_timeout_s` / `stall_s` | 实际生效墙值 |
| `approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_case_timeout_s,effective_whole_timeout_s}` | 审批门全部信息（**不再有顶层 `overrun`/`approved_exception`**） |
| `wall_actual` / `wall_limit` / `wall_violation` / `wall_trigger` | 实际墙值 / 上限 / 是否违规 / 触发类型（case/whole/stall/resource/preflight） |
| `started_at` / `finished_at` | 时间戳 |
| **分支文件** | `resource` → `resources.json`（`avail_mb_before`/`avail_mb_min`/`adapter_rss_mb_max`/`child_rss_mb_max`/`rss_limit_mb`/`avail_floor_mb`/`blocked_reason`/`samples`；默认 `rss_limit_mb ≤1024`）；`cleanup`/`orphans` → `orphans.json`；观测结果 → `result.json`；证据清单 → `result.json.evidence` |
| **GB-WALL 派生记录** | `overrun`/`approved_exception` 从 `approval.approved_overrun`/`approval.human_approved` + `approval_ref` 映射，写在 `wall/` 派生汇总，**不重定义适配器文件** |

> **1536 重载例外**：`rss_limit_mb` 默认 1024；**仅 cherry renderer-browser / web typecheck** 因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与审批引用；**不得再高**；不得把 `BLOCKED` 直接改写成 PASS（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。
> **超时三值语义**：`STALL`/`TIMEOUT` 不得写成空/`False`/空数组；须保留 `wall_trigger` 与 `wall_violation`。

### 7.3 红先证两跑

| 项 | 内容 |
|---|---|
| RED | 反事实断言原文 + `AssertionError` 原文 + 时间戳 + 复算命令 |
| GREEN | 正向断言原文 + 通过输出 + 时间戳 + 复算命令 |
| 结论 | `pair_ok = GREEN.passed ∧ ¬RED.passed`；否则判据不得判绿 |
| external/live | 必须真实两跑；`pending_harness`/`not_run` 不作非恒真证据 |

### 7.4 六值（F40）

| 值 | 判定 |
|---|---|
| `PASS` | 适配器前置门 PASS + 器械自检 PASS + 逐环判据全满足 + **run 级 summary + case 级 9 件 + selfcheck/red_first/defects** 齐（只校 4 件不得 PASS） |
| `FAIL` | 前置门 PASS + 器械自检成立 + 逐环判据失败（产品红） |
| `BLOCKED` | 前置门不满足（装置/授权/资源/契约） |
| `UNDECIDABLE` | 观测动作未发生 / 不接通 / 证据缺失 |
| `STALL` | 30s 无进展，适配器早停；**不得写成空/False/空数组** |
| `TIMEOUT` | 超 step/case/whole 墙；**不得写成空/False/空数组**；超时三值语义保留 |
| `SKIP` | 计划态，**不计 verdict** |

> 六值→三值交接映射：`PASS`→已闭合；`FAIL`→未闭合；`BLOCKED`/`UNDECIDABLE`/`STALL`/`TIMEOUT`→当前不可判定（未闭合）。

### 7.5 测试缺陷 D-T1~D-T5

| 类 | 含义 | 必填 |
|---|---|---|
| D-T1 | oracle 恒真/恒假 | 判据原文 + 反例 + 红先证 |
| D-T2 | 器械缺陷（selector/端口/编码/连接） | 器械自检 + 修正 |
| D-T3 | fixture/环境（状态污染/前置缺失） | 环境指纹 + 复现 |
| D-T4 | flake/负载敏感 | 并发度 + 隔离 ≥2 次结果 |
| D-T5 | stale/契约漂移 | 契约版本/哈希 + 差异 |

> **测试缺陷不得转写成产品红/绿**；改断言/放宽阈值 = 测试变更，须留证据并重新红先证。

### 7.6 红线

- **禁**「UI 点选代替行为链」；纯 UI 形态类才允许 UI 单独收口。
- **禁**把 `SKIP` 当通过；**禁**把「已登记」当「已执行」。
- **禁**只写「攻击失败」；必须写预期拒绝/收敛。
- **禁**无 `time_wall` 的委派；**禁**未获批超墙。

---

## 八、复算命令速查（PowerShell，示意）

```powershell
# f24 主表哈希（只读断言）
Get-FileHash ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 复用前置门（env + 契约 + 每证据 manifest）——非测试静态证据
python test_reports/f24gb/reuse_gate.py   # 期望 env_ok && contract_ok && reuse_gate.json 每项 verified，0 mismatch

# A 数字链 vs R-GB（非测试静态证据）
python test_reports/f24gb/freeze/compare.py --baseline test_reports/f24gb/freeze/R-GB.json

# 正式执行/闭合证据：一律经 F40 适配器
python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/audit_points.py
python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/redteam/audit_cases.py
python test_reports/_harness/test_entry_adapter.py --script <probe> --case-id <id> --script-arg --offset --script-arg <N>
# B 断言：136 行且每行 5 段齐；65 路径全用或 isolated_paths.json 豁免；136↔65 双向；
#        mapping_source/mapping_verified 在案
# 审批门：>120s≤300s 加 --approved-overrun --approval-ref；>300s 加 --human-approved --approval-ref

# 适配器证据/墙校验（非测试静态证据 + 适配器产物）
python test_reports/f24gb/wall/audit_wall.py         # 期望 0 缺件（run 级 summary + case 9 件 + selfcheck/red_first/defects）、六值、P0=0

# 映射增量 append-only + 哈希
python test_reports/f24gb/m/audit_delta.py           # issues=[]

# offset 领用
Get-Content test_reports/instances/OFFSET_REGISTRY.md
```

---

## 九、GN-004 / 人类 [V] / G2 硬闸门

- **GN-004 T1-R5**（v5 修正后复审）：结论须「通过」或「警示放行」且无 `[SOFT_BLOCK]`；未过不得进入 GB1。**T1/T1-R2/T1-R3/T1-R4 均阻断；T1-R5 = 警示放行（HARD=0 / SOFT_BLOCK=0 / P1=3 / P2=3）**；actual task_id = **`ses_e4d3cc3bfffeqR0A0ebDfc7pTa`**；记录见 `ledger/{gn004_t1_fix.md,gn004_t1_r2.md,gn004_t1_r2_fix.md,gn004_t1_r3.md,gn004_t1_r3_fix.md,gn004_t1_r4.md,gn004_t1_r4_fix.md,gn004_t1_r5.md}`。
- **GN-004 T3**：GB3 收口后、GB4 前拉起；同标准。
- **V-GB-1**（冻结）：人类批准 R-GB 作为对照；未批准不得宣称冻结。
- **V-GB-2**（残余接受）：**逐条**六值 + 前置门证据 + 消除尝试失败证据 + owner + 失效条件；未逐条裁决不得进入人类活测。
- **V-GB-3**（人类活测入口）：A+B+RT + WALL 满足后人类批准；未批准不得宣称「可进人类活测」。
- **F40**：A/B/RT 正式执行/取证必须经 `test_reports/_harness/test_entry_adapter.py`；缺 **run 级 summary + case 级 9 件** 或绕过唯一入口 → 不得 PASS；**只校 4 件即 PASS = 绕过 F40**；`STALL/TIMEOUT` 不得写成空/False/空数组；审批门参数必须与证据一致；**1536 重载例外**仅限 cherry renderer-browser / web typecheck 且须人类审批（见 §7.2）。
- **G2**：主线程在 GB3 收口同步 current-note；未同步不得宣称全局闭合。

```python
assert not (in_gb1 and not gn004_t1_r5_done)
assert not (gb4_started and not gn004_t3_done)
assert not (declare_frozen and not v_gb_1_approved)
assert not (declare_human_live_ready and not v_gb_3_approved)
assert not (residual_accepted and not per_item_four_value_owner_expiry)
assert not (residual_accepted and not per_item_precondition_and_attempt)
assert not (global_closed and not g2_synced)
assert not (any_case_passed and not adapter_run_summary_and_case_nine_present)
assert not (any_case_passed and not ran_through_test_entry_adapter)
assert not (any_case_passed and not adapter_ten_files_present)
assert not (any_case_passed and only_four_files_checked)
assert not (stall_or_timeout and (verdict is None or verdict is False or verdict == []))
```

---

## 十、意图/拓扑修订的执行口径（v6，2026-11-07 人类裁决回灌）

> **性质**：本节为**追加**，不改写 §一–§九 的判据、冻结值与残余编号；与旧调度表述冲突处以本节为准。**不宣称闭合；不启动 GB2。**

### 10.1 A/B/C 执行判据

| 类 | 裁决 | 范围 | 机判 / 证据 |
|---|---|---|---|
| **A 类** | **预授权，就地修，无需再请示** | R7/R8、L0-a/L2-c-1、L1-a-1、测试卫生、F40 纳入 | 修后经 F40 重跑并留证据；A 类修复不得改产品语义；证据 = `channelA/static/a_fix/**` + `ledger/a_fix_brief.md` |
| **B 类（R9）** | **逐条二分** | 4 files / 6 tests | `intentional-red` → 保留 known-red（owner + 失效条件，**不计产品红**）；`stale-red` → 修测试/合同 + 重跑；**不整组修绿**；证据 = `r9/cases.json` + `r9/brief.md` + `r9/evidence/**` |
| **C 类（L1-e-1）** | **先 triage 再定** | 6 例 `affected` 缺 target | 查 fixture target 运行态 + 受理快照；target 空闲 ⇒ 修测试；target 运行 ⇒ 修产品；**未决不得直接 known-red**；证据 = `l1e1/cases.json` + `l1e1/brief.md` |

### 10.2 D 类资源判据

- **先优化**：不得直接改资源门；优化结果须有可复算证据（命令 / 峰值 RSS / 覆盖未变）。
- **2G 特批**：仅当**物理硬阻断三次确认 + 文档证据 + GN-004 同意**后才允许永久特批；**未获同意前 1536 上限**，不得自行升高。
- `BLOCKED(resource)` 是诚实登记，**不得改写为 PASS**；已优化结果见 `ledger/resource_opt_brief.md`。

### 10.3 cadence / 拓扑判据

- **连续滚动**：改动后受影响 A/B/RT 子集的证据必须落盘；每波次完整分片刷新数字链；**V-GB-1 才冻结**。
- **多窗口**：每窗口独立 offset / preflight / 证据目录；CDP 只连本窗口；共享核/桥只读；同文件写面令牌；并行宽度按资源动态，不写死。
- **覆盖**：矩阵 22/22 + F40 纳入；f25/f26 在飞项每波回查并登记（建议 `recheck_<wave>.json`；未产也不得省略登记）。

### 10.4 人类活测回灌

- 每条 = `case_id + 现象 + 预期 + 现有覆盖点 + 新增/扩展 + owner + 失效条件`；append 到 `semantic_map.delta.md` / `residual.md`；**不重写 f24 冻结表**；新增问题优先补 A/B/RT 用例。

### 10.5 状态声明

- **不宣称闭合**；**不启动 GB2**；A1 未闭合；B1 `mapping_verified=false`；RT1 `NOT_RUN`。

---

## 十一、2026-11-08 F24-SHARD 静态构建叶证据（append-only）

> **性质**：静态构建证据；**不构成任何 case PASS / CP 闭合 / 基线冻结**。

| # | 静态判据 | 证据 | 结果 |
|---|---|---|---|
| S-1 | 新产物 `py_compile` | `test_reports/f24gb/f24_shard_static/static_verify.json.results.1_compile` | PASS |
| S-2 | 长窗 plan schema 16 条（mode/phases/mechanism） | 同上 `2_plan`（count=16） | PASS |
| S-3 | staged/bounded 每 phase anchor 命中 + patched source 编译 | `run_long_shard_offset.py --verify-static` → `long_shard_static_verify.json`（16/16, failed=[]） | PASS |
| S-4 | state 持久化 / 续跑 round-trip | `static_verify.json.results.4_state` | PASS |
| S-5 | 3 新探针 RED/GREEN pair | `b05_e12/e13/e15 --selfcheck-only` → `pair_ok=true` 3/3 | PASS |
| S-6 | override fail-closed matrix | `case_override_v2.py --self-test` 9/9 | PASS |
| S-7 | CLI / 参数面 | `static_verify.json.results.7_cli`（list / dry-run / unknown / not_shardable / NOT_EXECUTED） | PASS |
| S-8 | 禁止写面 / baseline 端点 | `static_verify.json.results.8_forbidden`（0 hit） | PASS |

**边界**：
- 本表 8/8 仅说明「构建可执行 + 参数/失败面闭合」，**不是产品 case PASS**。
- 未启 dev / 未注入 / 未跑 live；无 `time_wall.json` 集合、无 `selfcheck.json` case 证据（本叶不产 case 证据）。
- 下一轮 live 必须经 F40 适配器逐 shard 落 10 件证据 + `selfcheck/red_first/defects`，才可产生六值。
- 不可 shard 5 条（D11/F08/E05/E07/E10）保持 BLOCKED 登记，不伪造 PASS；设计分叉候选（D11 aggregate oracle / E05 stale baseline-port oracle）未修。

---

## 十二、2026-11-08 F24-SHARDLIVE live 证据（append-only）

> **性质**：真实 live 六值；**不构成 B2 / GB1 / 136 闭合**。

| # | 判据 | 证据 | 结果 |
|---|---|---|---|
| L-1 | F40 唯一入口 + 审批门（`--approved-overrun --approval-ref f24shardlive`） | `w6_shardlive/adapter_runs/**/summary.json`（run 级）+ 各 case 9 件 | PASS（入口合规） |
| L-2 | 3 探针 selfcheck-only pair_ok | `w6_shardlive/adapter_selfcheck/summary.json` | 3/3 PASS |
| L-3 | 11 shard 六值/处置 | `w6_shardlive/case_verdicts.json` | PASS 1 / FAIL 1 / BLOCKED 1 / UND 6 / plan 2 |
| L-4 | 3 探针 live 六值 | `w6_shardlive/edge/*/probe_result.json` | UNDECIDABLE 3 |
| L-5 | 器械自检 | `w6_shardlive/selfcheck.json` | 有（注入/DOM/进程/结构） |
| L-6 | 红先证 | `w6_shardlive/red_first.json` | 3 探针 pair_ok；agent-turn 案 aborted-before-oracle（UNDECIDABLE） |
| L-7 | 测试缺陷登记 D-T1~T5 | `w6_shardlive/defects.json` | D-T2×6 已修；D-T3/D-T5/D-T1/D-T4 登记 |
| L-8 | 派生 65/136（基线校验） | `w6_shardlive/{recompute_counts_v2.py,counts_recompute.json}` | paths 32/1/16/14/2；points 覆盖 71/严格 51；`derived_matches_expected=true` |
| L-9 | 完整性 / 清理 | `w6_shardlive/integrity.json` | 共享 4096/8770/23333 owner 不变；47 三口释放；无 P0 |

**边界**：
- 产品六值取 `shard_result.json`/`probe_result.json` 的 `path_verdict`；适配器 FAIL 对非 PASS rc=1 是口径，不得当产品红。
- **B2 / GB1 / 136 / 基线可信 均未闭合**；`mapping_verified=false`。
- fixture 障碍（实例模型未绑定 / onboarding key 漂移）与 D10 FAIL 复核事项已登记 owner，不在本叶自行裁。

---

## 十三、2026-11-08 F24-D10 复核叶证据（append-only）

> **性质**：B03-D10 真伪裁定的 F40 证据；**不构成 B2 / GB1 / 136 闭合**。

| # | 判据 | 证据 | 结果 |
|---|---|---|---|
| R-1 | F40 唯一入口 + 审批门（`--approved-overrun --approval-ref f24d10review`） | `w6_d10_review/adapter_runs/summary.json`（run 级）+ 两 case 各 9 件 | PASS（入口合规） |
| R-2 | 红先证两跑（D-T1 / X7） | `adapter_runs/B03-D10_redfirst/**` + `static/d10_redfirst_f40.json` | pair_ok=true（oracle sha16=7c94417801e92dbf；RED AssertionError + GREEN pass + 3 判别力） |
| R-3 | 前置门 | `w6_d10_review/preflight_47.json` | PASS 14/14；owners 4096=29888 / 8770=24132 / 23333=16492 |
| R-4 | D10 真 oracle | `channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json` | LIVE1=false / LIVE2=true / LIVE3=false / GREEN=false |
| R-5 | 观测充分性 | 同上 `polls`/`t_decide` | agent 完成 t=15.8s；DOM/DB 完成后 ~98s 仍 false → **FAIL（产品红）** |
| R-6 | 根因 | 主进程 app log（`dev-47/userData/logs/app.2026-11-08.1.log`） | `[probe] DROPPED(settled)` + relay `SKIPPED(active-turn)` + `stream finished`；孩子 mirror 行 parent=null |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app.2026-11-08.1.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| R-7 | 器械纠错 | 同上 | 旧 `lastText=blocks[0]`(thinking) 误判已纠正（D-T2）；blocks=`[thinking,main_text]` |
| R-8 | 计数 | 本轮不重算权威 | 路径 FAIL=1、点 FAIL=2 维持；派生视图；`mapping_verified=false` |
| R-9 | 清理/完整性 | `w6_d10_review/**` + 端口实测 | launcher 4140 /T /F；5220/9380/23380 FREE；共享 owner 不变；无 P0 |

**边界**：
- R-1~R-9 只证「D10 复核真实执行 + 产品红确认」；**不是** B2/GB1/136 闭合，不改 65/136 权威源。
- 产品红 owner = 模块0 U0 `_backfill_ownership_publish` + cherry `EurekaAgentService.handleSubagentStart` settle 门；本支线不改产品码。
- onboarding X1/X2 修法 = **静态设计**（`ledger/f24_d10_review_brief.md §九`）；共享 `pw_e2lib` / 产品改动 = 设计分叉候选，未改。
<!-- 2026-11-23 证据删除登记 · 依据 MANIFEST_P1B.tsv · 执行者 Lelouch/Zero 集群 -->
