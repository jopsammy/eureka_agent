# GN-004 独立审查 · WP-05 R2（8 态 / 40 合法 / 16 非法扩展）

> 审查角色：GN-004 独立审查（无知之幕）；只读产品/只写 `gn004/WP05_R2/**`。
> 日期：2026-11-16（本地 UTC+8）。
> 审查对象：WP-05 扩展交付与证据全集（审查对象含 eureka 规划产物之实现面；四锚只作基线读取）。
> 结论等级：**警示放行（CAUTION-PASS）**；无 HARD 阻断、无 SOFT_BLOCK；**1 项前次必改仍未闭合 + 3 项 P2 需人类裁决 + 锚点滞后/残差观察**。
> **不宣称 WP-05 已闭合**；闭合归人类 `[V]`。

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W4/W5 · WP-05（GL-A）「变更源四值 + 8 态/40 迁移/16 非法扩展（C-AD-8/9/12）」。
- 交付：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/{GROUP_CONTRACT.md, GROUP_CONTRACT_EXT_8STATE.md, RESULTS.md, RESULTS_EXT_8STATE.md, CLOSEOUT.md, SPEC_ALIGNMENT_EXT_8STATE.md, ledger.json}`、
  `impl/wp05/{probe_wp05_8state.py, LEAF1_EXT_REPORT.md, LEAF2_EXT_REPORT.md, artifacts/**, evidence/**, verify/**}`。
- 变更档：`.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`（+ 基线 `20261115_模块14_WP05_变更源四值.md`）。
- 产品（只读）：`modules/模块14_崔判官系统/cui/core/freshness.py`（1336 行，sha256 `8d4419…d61e`）、`cui/core/runtime.py`（单点接线）。
- 判据基线：`spec.md §13.3.1-13.3.4 / §13.4 D1-D8 / §13.5 C-AD-8/9/12`、`topology.md §10.3`、`checklist.md C-AD-8/9/12`、`tasks.md §2.5-2.7/§3.2`、`lifecycle-plan.md §2.1-2.3`、前次 `gn004/WP05/GN004_REVIEW.md`。

## 2. 读取实体（独立读取，非执行者摘要）

**文档全文**：`GROUP_CONTRACT_EXT_8STATE.md`(99)、`SPEC_ALIGNMENT_EXT_8STATE.md`(25)、`GROUP_CONTRACT.md`(118)、`RESULTS.md`(127)、`RESULTS_EXT_8STATE.md`(40)、`CLOSEOUT.md`(84)、`ledger.json`(228)；`.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`(49)、基线变更档(167)；前次 `gn004/WP05/GN004_REVIEW.md`(248)。

**四锚原文**：`spec.md §13.3.1-13.3.7 / §13.4 D1-D8 / §13.5`（行 325-499）；`topology.md §10.3`（行 449-462）；`checklist.md` C-AD-8/9/12（行 39/40/43）；`tasks.md` §2.5-2.7（行 127-163）、WP-05 行（行 60）、§3.2 台账（行 184-194）。

**代码事实（只读）**：`freshness.py` 全 1336 行逐段读（`STATES:62`、`LEGAL_TRANSITIONS:66-75`、`ALL_TRANSITIONS:77-79`、`ILLEGAL:85-87`、`transition_table:90-96`、`classify:236-307`、`transition:496-544`、`_record_blocked:546-567`、`_degraded_fresh_evidence_ok:570-595`、`on_homura_stop/resume:1008-1024`、`on_integrity:920-947`、`on_index:949-980`、`on_quarantine/draining/repair:982-1006`、`signal:1106-1157`、`_recompute:1215-1241`）；`runtime.py` freshness 接线（`:41,355-418,732-795,864-865,1004,2346-2347` 只读 grep）。

**运行信号原文**：`impl/wp05/artifacts/{transition_56,cad8,cad12,capture_1e4,f38,redfirst,selfcheck,code_fingerprint,contracts,summary}.json`；`impl/wp05/verify/{table,cad8,cad12,independent,f38,fingerprint}.json + VERIFY_EXT_WP05_8STATE.md(124)`；F40 九件套 `impl/wp05/evidence/run_all_20261116_002815/**`、`run_f38_20261116_002745/**`、`impl/wp05/verify/runs/{core,f38}_20261116/**`；产品指纹 `sha256=8d4419…d61e`（我现场复算一致）、tests 四文件 mtime `2026-11-04`（未改）。

**本审查自建第三证据源**：`gn004/WP05_R2/probe_gn004_wp05_r2.py` → `gn004/WP05_R2/audit.json`（只 import 产品 + stdlib；按 spec 文本硬编码独立复算 + 全 56 对实驱 + P2 语义 + C-AD-8 真实 FRESH 建态）。

## 3. 核心证据（逐项标注条件编号）

### 3.1 8 态 / 40 合法 / 16 非法 / transition 白名单：**已闭合（状态机层）**

| 断言 | 独立核验方式 | 结果 | 条件 |
|---|---|---|---|
| `STATES` 恰 8 且匹配 spec §13.3.1 | 我 import 产品复算 | `INITIALIZING/FRESH/STALE/DEGRADED/UNKNOWN/REBUILDING/QUARANTINED/DRAINING` = 8 ✓ | HC-1 |
| 40 合法（per-from 6/6/4/6/5/6/3/4） | 我按 spec §13.3.2 文本独立硬编码比对 + 全对实驱 | 产品 `LEGAL_TRANSITIONS` == spec；**40/40 落地**（`transitions+1`, blocked 0） | HC-1/EC-3 |
| 16 非法（逐条） | 我按 spec §13.3.3 文本硬编码 `EXPECTED_ILLEGAL` 比对 | 产品 `ILLEGAL_TRANSITIONS` == spec；**16/16 blocked 且状态不变**（`reason=illegal`, `state_reason=transition_blocked`） | HC-1/EC-3 |
| 56 = 8×7，并集无重复 | 复算 | `ALL_TRANSITIONS=56`、`transition_table()` 56 行 / `allowed=40` | HC-1 |
| `transition()` 唯一写入口 / `classify()` 只算候选 | 静态（`self._state =` 仅 `__init__:407` + `transition:525`）+ 同态 no-op 8/8 + 表外 5/5 blocked | 成立（init 为构造非迁移） | SC-3 |
| `transition_56.json` | 读原文 | 56 行（40 landed/16 blocked）+ blocked_rows 16 + table_out + guard 3 mode | EC-3 |
| `STALE→FRESH` 已 blocked、恢复走 REBUILDING | 我实驱 + `contracts.json` | 成立 | C-AD-9 |

### 3.2 C-AD-8 / C-AD-9 / C-AD-12

| 判据 | 结果 | 证据 | 条件 |
|---|---|---|---|
| C-AD-9 | **PASS（状态机层）** | 40/40 落地、16/16 blocked、表外 5/5、同态 8/8；`transition_56.json` + 我独立复核 | HC-1/EC-3 |
| C-AD-8 | **PASS（状态层）／发现半面未独立验证** | 我用真实 FRESH（persistent+armed+shards+reconcile）实跑 `on_homura_stop(5,{candidates:3})` → **DEGRADED**（`homura_down=true`）→ resume → FRESH；`cad8.json` 一致；**但「候选>0 / A2/A3 仍发现」是调用方注入值（探针硬写 3），产品未测量** | C-AD-8 / EC-3 |
| C-AD-12 | **PASS（D1-D8 状态层 8/8）／真实检测=WP-08 残差** | `cad12.json` 8/8（D3/D5 QUARANTINED 直连 FRESH/DEGRADED/STALE/UNKNOWN 全 blocked；D4 UNKNOWN；D6 partial→DEGRADED；D7 overflow→STALE；D8 torn_tail→DEGRADED）；**D1/D3/D5 真实检测（root hash/CAS/sqlite integrity_check）产品未实现，用注入信号代偿** | C-AD-12 / EC-5 |

### 3.3 数值 / 红先证 / 回归

| 项 | 实测（原文核对） | 条件 |
|---|---|---|
| 1e4 捕获 | `10000/10000`、ratio 1.0、`op_counts={"add":10000}`、issues 0（`capture_1e4.json` 与独立 `independent.json` 一致） | HC-1 |
| f38 | `103 passed + 37 subtests`（F40 `run_f38_20261116_002745` PASS 17.092s；独立 f38 PASS 16.073s；tests mtime 2026-11-04 未改） | EC-3 |
| 红先证 18/18 | `artifacts/redfirst.json` count=18，`all_red_ok/all_green_ok/non_tautological=true`（每条 RED 反事实 + GREEN） | EC-3 |
| 独立 13/13 | `verify/independent.json` `redfirst.count=13`，全 true | EC-3 |
| 器械自检 | `table_rows_observed=56, transitions_executed=61>0, blocked_observed=21>0, observed_events=10000, d_cases=8, homura_injection_invoked=1, state_builds=56` 全 true | EC-3 |
| 代码指纹 | `freshness.py` 现场 sha256 `8d4419117dad1fb8d3f95883fbf98e5e9887585f7e1f490a8c3f372c7e39d61e`、size 49363、mtime_ns `1794759612422210000` == 证据 before==after | EC-3 |
| 资源/墙 | 各 F40 case PASS，`orphans=[]`，child RSS ≤133MB<1GB，avail ≥10808MB≥6144MB，wall ≤17.1s≤120s | EC-3 |

### 3.4 P2 语义（我独立实跑确认，非抄自述）

| P2 | 我的独立实测 | 判定 | 条件 |
|---|---|---|---|
| `authorized_by`（I-10） | `QUARANTINED→REBUILDING`（无 evidence/无 authorized_by）**落地 REBUILDING**（`on_repair` 亦可无授权清隔离） | **不可静默接受**：与 spec §13.3.4(4)/I-10「无 authorized_by 迁出拒绝」有张力；状态层未强制，须人类裁决（调用层强制 / 或改为条件合法） | EC-3 / SC-1 |
| `signal("drain")` vs `"draining"` | `"draining"→DRAINING`；`"drain"→UNKNOWN`（close 别名） | 近名陷阱，可接受但须显式登记/建议弃用 | EC-6 |
| target strip/upper | `INITIALIZING` + `"  fresh "` → **FRESH** | 不破 40/40，但宽松；与下条叠加构成「无证据即 FRESH」信任边界 | EC-3 |
| `DEGRADED→FRESH` 无 evidence 豁免 | 无 evidence → **FRESH**；partial evidence → blocked（`degraded_fresh_guard`） | 与 spec §13.3.4(3)「证据不足⇒blocked」张力；须人类确认该豁免为持续口径 | C-AD-9/SC-1 |

> 叠加风险（观察 OP-1，非阻断）：`transition()` 白名单允许 `INITIALIZING/REBUILDING→FRESH`（及 `DEGRADED→FRESH` 无证据）表驱动直落 `FRESH`，故 **`freshness_state==FRESH` 单独不足以作闭合证据**；下游（注入/preflight）不得直接以 `FRESH` 当闭合，须以 `_recompute/classify` 携带 fields 的路径为准。承前次 OB-1「投影 vs 状态权威」。

### 3.5 前次 3 必改是否闭合

| # | 前次必改 | 现状 | 判定 |
|---|---|---|---|
| 1 | 四锚对 WP-05 范围不一致 | `tasks.md` WP-05 行已改为「用户裁决补 8 态/40 迁移（C-AD-8/9/12）；GL-A 补做；待重审」；`topology.md §10.3` 本已要求 8 态/`transition_56`；`SPEC_ALIGNMENT_EXT_8STATE.md` 记只读对齐 | **实质闭合（方向已统一）**；残差：`checklist.md` C-AD-8/9/12 仍「未测」、spec/checklist 未改（写面禁 `.trae/specs/**`），属**锚点滞后**观察 |
| 2 | `tasks.md §3.2` 台账回填 WP-05 `task_id` | **仍未回填**：`tasks.md` 全文无 `ses_e2080d…`、`ses_e2069485…`（基线叶/L4）与 `ses_e20072a9…`、`ses_e1ffc57e…`、`ses_e1ff5530…`（扩展 L1/L2/L3）；仅 `ledger.json` 有 | **未闭合（OPEN）** |
| 3 | evidence-code skew 标注 + 变更档补记 | `freshness.py` 现场 sha == 证据指纹（before==after）；`ledger.json evidence_code_skew.fixed=true`；`RESULTS.md` 已加行号标签更正（`:30`）；扩展变更档已记实际结果 | **实质闭合**；残差：基线变更档未补 22:22 `_PERSISTENT_KINDS` host 名移除条、`GROUP_CONTRACT.md §6` 仍写「opencode/eurekaagent 视为持久 replay 源」（与最终代码不符，文档漂移） |

## 4. 结论等级

**警示放行（CAUTION-PASS）** — 状态机层红线通过：8 态 / 40/16 / `transition()` 白名单 / `transition_56.json` / `classify` 只算候选 / 40 落地 16 blocked / 表外 no-write / 1e4 100% / f38 103/37 / 红先证 18/18 / 独立 13/13，均经**代码原文 + 两套独立证据 + 我自建第三证据源**成立。

**SOFT_BLOCK 判定**：
- SB-A 方向偏离=否（实现与 spec §13.3 一致，且更保守：`STALE→FRESH` 已 blocked）。
- SB-B 假闭合=否（`RESULTS/CLOSEOUT/ledger` 反复声明「不宣称 WP-05 闭合」，残差逐条列出；文件/证据存在且非空；指纹吻合）。
- SB-C 批量模板化=否。
→ **无 SOFT_BLOCK**。

### 4.1 三值状态

| 检查点 | 三值 | 依据 |
|---|---|---|
| C-AD-9（8/40/16/表外/单写入口） | **已闭合（状态机层）** | 代码 + `transition_56.json` + 我独立复算/实驱 |
| C-AD-8（停摆→DEGRADED） | **状态层已闭合；发现半面未独立验证** | `homura_stop→DEGRADED→resume FRESH`（我实跑）；`候选>0` = 调用方注入值 |
| C-AD-12（D1–D8） | **状态层 8/8 已闭合；真实检测/恢复=未闭合（WP-08）** | `cad12.json` + 代码：D1/D3/D5 无真实检测器 |
| 1e4 / f38 / 红先证 / 独立 | **已闭合** | 原文 + tests mtime + 双红先证 |
| `authorized_by`（I-10） | **未闭合（须人类裁决）** | 我实测 QUARANTINED→REBUILDING 无授权落地 |
| 前次必改 #2（tasks.md 台账） | **未闭合** | tasks.md 无 WP-05 task_id |

### 4.2 观察项（须人类知悉；非阻断）

- OP-1 `freshness_state==FRESH` 单独不足以作闭合证据（见 §3.4）。
- OP-2 C-AD-8「候选>0 / A2/A3 仍发现」为调用方注入，产品未测量；完整 C-AD-8 须 WP-08/发现层实测。
- OP-3 C-AD-12 真实检测（root hash/CAS/sqlite integrity_check）未实现，用注入信号代偿；真实恢复归 WP-08。
- OP-4 `checklist.md` C-AD-8/9/12 仍「未测」；虽 WP-05 未闭合，建议 `[V]` 前更新为「状态层 PASS / 真实轮次 WP-08」以免锚点滞后。
- OP-5 `runtime.py` mtime `2026-11-16T00:35Z` 晚于 WP-05 扩展证据（`2026-11-15T16:35Z`），非本扩展改动（`runtime_py_changed=false`），疑并行支线；`freshness.py` 主体 sha 与证据完全一致，故状态机结论不受影响，但 runtime 接线未纳入本轮指纹。
- OP-6 文档漂移：`GROUP_CONTRACT.md §6` 与最终代码（host 名已移除）不符；基线变更档未补 22:22 修改条。

## 5. 未独立验证项（不得伪装已证伪）

- **未复跑** f38 / 1e4 全链（纪律：正式执行须经 F40，不重复制造取证）；改以「F40 九件套原文 + tests mtime + 两套独立证据 + 我自建审计」交叉。故 f38 的 **103/37 与耗时**为原文采信，非我亲跑。
- **C-AD-8 的「候选>0」与 C-AD-12 的真实检测/恢复**：仅有注入证据，真实发现/隔离未跑（`BLOCKED/UNDECIDABLE` 不作绿）。
- `Runtime` 未实例化（避免打开工作区副作用）；`runtime.py` 接线只读 grep，未驱动 `attach→ingest→status` 全链。
- 我自建探针 `audit.json` 的 `note` 字段受控制台码页影响出现乱码（器械瑕疵，不影响行为判据）；`cad8` 首版因我 `build("FRESH")` 走表驱动未设字段而假红为 UNKNOWN，已修正为真实 FRESH 建态后复跑得 DEGRADED——**该假红已撤销，不计入产品红**。
- 未跑 1e6 / dev / live。

## 6. 后续动作

1. **人类 `[V]` 前必须**：
   - a) 闭合前次必改 #2：回填 `tasks.md §3.2` 的 WP-05 `task_id`（基线叶/L4 + 扩展 L1/L2/L3）。
   - b) 裁决 P2：①`authorized_by`/I-10 是否在状态层强制（当前不强制，QUARANTINED 可无授权经 `on_repair→REBUILDING` 迁出）；②`DEGRADED→FRESH` 无 evidence 豁免是否为持续口径；③`signal("drain")` 近名陷阱是否弃用/改名。
   - c) 明确 `freshness_state==FRESH` 不得单独作闭合证据（OP-1 写入消费侧契约）。
2. **建议（非阻断）**：更新 `checklist.md` C-AD-8/9/12 状态与归属；修 `GROUP_CONTRACT.md §6` 漂移；补基线变更档 22:22 修改条；把 C-AD-8 发现半面 / C-AD-12 真实检测承接 WP-08。
3. **可继续**：状态机层不阻断其他 WP 推进；但 **WP-05 不得写入「已闭合」**，直到 a)+b) 完成。

---

### 证据一跳

- 扩展交付：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/**`
- 扩展证据/独立：`test_reports/f37/drift/anchor-discovery/impl/wp05/{artifacts,evidence,verify}/**`
- 本审查第三证据源：`test_reports/f37/drift/anchor-discovery/gn004/WP05_R2/{probe_gn004_wp05_r2.py,audit.json}`
- 代码事实：`modules/模块14_崔判官系统/cui/core/freshness.py:62/66-96/236-307/496-567/570-595/1008-1024/1215-1241`；`runtime.py:41/355-418/732-795/864-865/1004`
- 基线：`.trae/specs/f37-anchor-discovery/{spec.md §13.3-13.5, topology.md §10.3, checklist.md C-AD-8/9/12, tasks.md §2/§3.2}`
- 前次审查：`test_reports/f37/drift/anchor-discovery/gn004/WP05/GN004_REVIEW.md`

### 本审查 task_id（诚实登记）

- 本审查为 GN-004 子会话；按 `rules-7-a §二/§四`，**`task_id` 由拉起方从 `task` 工具结果逐字捕获，本叶不自填**；本叶无法可靠自报自身 `sessionID` → 标注 **当前不可判定（由拉起方捕获）**。
- 被审交付的叶 `task_id`（从 `ledger.json` 原文抄录）：基线叶 `ses_e2080d840ffeV3qVl8oqA3muYM`、L4 `ses_e2069485cffeuWA06GAHM3Lisf`、扩展 L1 `ses_e20072a9bffeC2Tm7y52r3tg6J`、L2 `ses_e1ffc57eaffe4YI5ZUiXnaZazT`、L3 `ses_e1ff5530effejAAq711zyzws1o`。
