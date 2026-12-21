# F · 场景 P0（scenarios）与 MDLT 最小注入 — 只读取证

- 角色：LAND-GN004 只读取证叶 F（只读；未改文件、未跑测试/探针/dev/live、未启停进程、未 pip、未弹窗）
- 取证时刻：2026-11-16（本机）；只读取证
- 写入面（唯一）：`test_reports/f37/drift/anchor-discovery/gn004/LAND/extract/F_SCENARIOS_MDLT.md`
- 本文件只陈述事实与可复核路径；**不构成产品红/绿判定，也不构成闭合声明**。

## 0. 复算结论（先给计数）

| 口径 | PASS | FAIL | UNDECIDABLE | BLOCKED | 合计 |
|---|---:|---:|---:|---:|---:|
| **当前逐案（distinct）** | **20** | **0** | **1（A-B07）** | **0** | **21** |
| 全部执行记录（含被取代旧红） | 24 | 2 | 2 | 0 | 28 |

- 当前逐案计数可从 `scenarios/evidence/RUNNER_ROLLUP.json:12-15` 直接复算：
  `"counts_current_per_case": {"PASS": 20, "UNDECIDABLE": 1}`；FAIL/BLOCKED 键缺省 = 0。
- 全部执行次数可从同文件 `:7-11` 复算：`PASS 24 / UNDECIDABLE 2 / FAIL 2` = 28。
- `current_per_case` 共 21 个 distinct key（`:16-483`），与 RUN_REPORT `:39` 的「21 个 distinct」一致。
- 注意口径差异：`A/SCENARIOS.md:56` 写「P0 = 20」是 **A 面设计文档的 P0 案数**；实际执行 21 个 distinct = A 面 15 + B 面 6（B-COL-02/03、B-MW-01、B-HOM-01、B-REC-01、B-RET-02），两者不是同一计数。

---

## 1. 场景 P0：逐案当前状态

来源：`scenarios/evidence/RUNNER_ROLLUP.json` 的 `current_per_case`（同案多次执行按 mtime 后者覆盖，见 `scripts/aggregate_runner.py:65-74`）。`RUN_REPORT.md:14-37` 同表。

| 案 | 当前 verdict | 当前证据目录（相对 `scenarios/evidence/`） | reason / 关键观测 |
|---|---|---|---|
| A-F01 | PASS | `runner_f40/run1_f_p_c_s/01_probe_a_f_recovery_scn.py` | ROOT 1B 篡改 → `CUI-E-213`；写回自愈（RUN_REPORT:16） |
| A-F02 | PASS | `runner_f40/run1_f_p_c_s/02_...` | digest 不一致/registry 缺失组合 fail-closed；写回自愈（:17） |
| A-F03 | PASS | `runner_f40/run1_f_p_c_s/03_...` | 删 content blob → `verify.ok=false` + `missing_content`；`CUI-E-202`（:18） |
| A-F06 | PASS | `runner_f40/run1_f_p_c_s/04_...` | ghost root → 非 ready / 显式错误（:19） |
| A-F07 | PASS | `runner_f40/run1_f_p_c_s/05_...` | 删 registry → 从 journal 恢复 head（:20） |
| A-F09 | PASS | `runner_f40/run1_f_p_c_s/06_...` | registry+journal 双丢 → 显式非静默 seq=0（:21） |
| A-P01 | PASS | `runner_f40/run1_f_p_c_s/07_...` | partial → `not_ready`+`CUI-E-900`；无 checkpoint → `CUI-E-901`（:22） |
| A-P04 | PASS | `runner_f40/run1_f_p_c_s/08_...` | 五值互不同形；`items==0 ∧ partial` 不确认空（:23） |
| A-C01 | PASS | `runner_f40/run1_f_p_c_s/09_...` | 40/40、41/41、RED 21、CONTROL 41（:24） |
| **A-C02** | **PASS（复跑）** | `rerun_20261116/verify_all/01_...`（mtime 最新；`ac02/01_...` 同为 PASS，`runner_f40/run1_f_p_c_s/10_...` 为旧 FAIL） | 第二写者只读 + `CUI-E-216`；`lock_status().result.reason="lock_held_in_process"`（:25） |
| A-S01 | PASS | `runner_f40/run1_f_p_c_s/11_...` | `count==0` 静默丢识别为 RED；显式 overflow+rebaseline GREEN（:26） |
| A-S04 | PASS | `runner_f40/run1_f_p_c_s/12_...` | 停机 50 变更 → lag 50（miss20/extra10/stale20）；rebaseline 后 lag=0（:27） |
| A-B01 | PASS | `runner_f40/run2_b_r/01_...` | `oversize_blind`+`DEGRADED`+`bytes_read=4096`；blind=2 非确认空（:28） |
| **A-B07** | **UNDECIDABLE** | `runner_f40/run2_b_r/02_...` | `bridge_disconnect_not_runnable_headless`（:29） |
| A-R02 | PASS | `runner_f40/run2_b_r/03_...` | preempt p95 0.649ms、slice max 26.5ms、ratio 0.983、RSS 102.0MB（:30） |
| B-COL-02 | PASS | `runner_f40/run3_b_1e5/01_...`（1e5；`run3_b/01_...` 为 1e4 同 PASS） | 半片 cancelled + reader not_ready；同代 resume `rows=unique=100000, dup=0`（:31-32） |
| B-COL-03 | PASS | `runner_f40/run3_b/02_...` | 五值互不同形；半片/超时/确认空三对照（:33） |
| **B-HOM-01** | **PASS（复跑）** | `rerun_20261116/verify_all/03_...`（`hom01/01_...` 同 PASS；`runner_f40/run3_b/04_...` 为旧 UNDECIDABLE） | `DEGRADED`+missed=4；动态 `closure_preflight` pending→`REJECTED`（:35） |
| B-MW-01 | PASS | `runner_f40/run3_b/03_...` | 顺序两实例 40/41；RED 21；CONTROL 41；busy `IDX-E-BUSY`/`CUI-E-206`（:34） |
| **B-REC-01** | **PASS（复跑）** | `rerun_20261116/verify_all/02_...`（`rec01/01_...` 同 PASS；`runner_f40/run3_b/05_...` 为旧 FAIL） | `BUDGET_EXHAUSTED`+partial+paused；resume 278/300（:36） |
| B-RET-02 | PASS | `runner_f40/run3_b/06_...` | RED 链深 13；GREEN max≤3；旧 reader v1–v4 可读（:37） |

### 1.1 A-B07 的 reason 原文与「为何不可判定」

- 案卷原值：`.../run2_b_r/02_probe_a_boundary_res_scn.py/scenario_result.json:5-6`
  `"verdict": "UNDECIDABLE"`、`"reason": "bridge_disconnect_not_runnable_headless"`。
- 6 个 subcheck 中 3 项未过（同文件 `:59-81`；rollup `:54-58`）：
  `last_cui_seq_watermark_present`（observed `last_cui_seq_hits: []`）、`bridge_freshness_state_present`（observed `[]`）、`replay_api_present`（observed `[]`）。
- 已确认「桥接线存在」：108 文件扫描，`observe_kernel_event×6 / _get_anchor_d2×4 / set_wired×3 / anchorD2×8 / /api/event×8`（`scenario_result.json:168-192`、`machinery.json:2-33`）；进程内 D2 消费 `file.written → claimed`、`events_seen=1/ingested=1/rows=1`（`:36-58`）。
- 归因原文：`attribution.json:8-10` `"no last_cui_seq watermark / replay / freshness surface on the D2 bridge wire"`。
- 结论原文：`scenario_result.json:386` `"a real SSE disconnect cannot be induced without dev/live, so the disconnect/FRESH/catch-up criteria stay UNDECIDABLE."`；`RUN_REPORT.md:90` `「结论：UNDECIDABLE(bridge_disconnect_not_runnable_headless)；真实断连需 dev/live，按禁令未跑。」`
- 待裁决：`RUN_REPORT.md:91` 「桥 owner 提供水位/回放/freshness 面后，在 dev offset 实例补测断连追平；或人类批准以静态+进程内证据收窄」。

### 1.2 历史 24/2/2 与旧红被复跑取代的原文

- `RUN_REPORT.md:40`：`「全部执行记录（28 条：首轮 22 + 单案复跑 3 + 三案合批复验 3）：PASS 24 / FAIL 2（历史 A-C02、B-REC-01，已被复跑取代）/ UNDECIDABLE 2（A-B07、历史 B-HOM-01，后者已被复跑取代）。」`
- 旧红/旧 undecidable 记录仍在 rollup `executions` 中保留、未被删除：
  - A-C02 旧 FAIL：`RUNNER_ROLLUP.json:556-577`（`contract_violated:lock_status_exposes_holder`，`runner_f40/run1_f_p_c_s/10_...`）
  - B-REC-01 旧 FAIL：`:1022-1043`（`contract_violated:budget_exhausted_cursor_contract`，`run3_b/05_...`）
  - B-HOM-01 旧 UNDECIDABLE：`:932-953`（`product_no_closure_preflight_gate`，`run3_b/04_...`）
- `RUN_REPORT.md:83`：`「当前剩余产品红：无（A-C02 / B-REC-01 已关闭）。」`

---

## 2. 九件套完整性

- 九件套定义（判据逻辑）：`scripts/aggregate_runner.py:12-13`
  `NINE = ("result.json","time_wall.json","preflight.json","cmd.json","stdout.log","stderr.log","progress.txt","resources.json","orphans.json")`；`EXTRA = ("scenario_result.json","redfirst.json","machinery.json","attribution.json")`（`:14`）。
- rollup 对 28 条执行逐条给 `evidence_all_present`，**全为 `true`、`missing_evidence` 全为 `[]`**（如 `RUNNER_ROLLUP.json:28-29`、`:50-51`、`:339-340`、`:363-364` 等）。
- 逐案目录抽验：
  - `runner_f40/run2_b_r/02_probe_a_boundary_res_scn.py/` 目录实含 14 项：attribution / cmd / machinery / orphans / preflight / progress.txt / redfirst / resources / result / scenario_preflight / scenario_result / stderr / stdout / time_wall（目录列举已核）。
  - `runner_f40/run3_b/02_probe_b_col_mw_scn.py/` 同为 14 项（已核）。
  - MDLT：`mdlt/RUN_20261116T092540Z/adapter_mdlt2/01_mdlt_min_inject_dev58.py/` 含 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans（`evidence/adapter_mdlt2_summary.json` 与目录一致）。
- `orphans` 是否为空：抽验 `.../run2_b_r/02_.../orphans.json:1-11` = `"orphans": []`、`kill_method: null`；`mdlt/.../adapter_mdlt2/.../orphans.json:1-11` 同为 `[]`。全量 grep：`scenarios/evidence/**/orphans.json` 共 54 个文件命中 `"orphans":`，**全部为 `"orphans": []`**（含 rollup 内 28 条 + 26 个额外 `f40_*` 单案目录）。
- `wall_violation`：grep `scenarios/evidence/**/result.json` 的 `"wall_violation": false` 命中 54 个文件，**未发现 `true`**；rollup 内 28 条亦全 `false`（如 `:26`、`:48`）。
- 缺证据案：**未发现**（rollup `missing_evidence` 全空；抽验目录齐九件套）。
- 额外事实（不影响九件套结论）：`scenarios/evidence/` 下另有 26 个 `f40_*` 单案目录（f40_probe_a_f01、f40_B_REC_01、f40_ab_ab07b 等），**不在 rollup 的两个 root（runner_f40 / rerun_20261116）内**，故不计入「28 条执行记录」；其 result.json 亦均 `wall_violation=false`、orphans 均空。

---

## 3. 红先证（RED/GREEN 两跑）

- 结构性判据：`aggregate_runner.py:59-60` 统计 `redfirst_non_tautological` / `redfirst_total`；rollup 28 条执行中 **两者逐条相等**（如 A-B01 4/4 `:33-34`、A-C01 1/1 `:81-82`、A-R02 4/4 `:301-302`、B-REC-01 4/4 `:455-456`、B-HOM-01 3/3 `:411-412`），即「非恒真」全成立。
- 具体案例（带数值/原文）：
  1. **A-C02（复跑 PASS）**：`rerun_20261116/ac02/.../redfirst.json:1-23`
     - RED：`"red": "AssertionError: counterfactual: second writer must not write successfully"`（断言「第二写者写成功」→ 期望 AssertionError）
     - GREEN：`"green_assertion": "explicit busy/lock code returned"`；实测 `ingest` 码 `CUI-E-216`（`scenario_result.json:159`），5/5 subcheck 通过（`:240`）。
  2. **B-REC-01（复跑 PASS）**：`rerun_20261116/rec01/.../scenario_result.json:240-261`
     - RED：`"counterfactual: a tiny round budget must not complete as if unbudgeted"` → 断言 `budget_exhausted is False` 期望 AssertionError
     - GREEN：`BUDGET_EXHAUSTED + partial + paused`；实测 `round_wall_s=0.05`（`:567`）、预算内处理 **22** 条（`:313-318`）、重跑 **278/300**（`:195-215`）。
  3. **B-COL-02（1e5）**：`runner_f40/run3_b_1e5/01_.../redfirst.json:9,20`
     - RED：`"assert half status == ok (expected AssertionError)"`、`"assert rows != unique (expected AssertionError)"`
     - GREEN：`rows=100000 / unique=100000`（`scenario_result.json:64-75`）、`resume_no_duplicates` observed `0`（`:77-83`）。
  4. **A-B07（UNDECIDABLE）** 也有 2/2 红先证：`.../redfirst.json:2-23`（`bridge_wiring_scan_discriminates`、`last_cui_seq_scan_discriminates`，均 `non_tautological: true`；RED 原文 `"AssertionError: counterfactual: ..."`）。注意其 GREEN 侧为「扫描判据可区分」，不是产品绿判据。
- 覆盖：每案至少 1 条 RED + 1 条 GREEN 存在（rollup `redfirst_total ≥ 1` 全案成立）。

---

## 4. 器械自检：区分「观测动作发生」与「产品红绿」

至少 4 处原文明确区分：

1. `mdlt/READINESS.md:7`：`「**本结论不是产品红/绿**：未发生任何注入动作 ⇒ 按四值判据只能是 BLOCKED，不得写成 FAIL/PASS。」`；`READINESS.md:44` 再次声明「注入动作根本没有发生」。
2. `mdlt/RUN_20261116T092540Z/RESULT.md:40`（attempt1）：`「页面 target 关闭 → 判 UNDECIDABLE（UI 观测未发生），非产品红。」`；`RESULT.md:5` 同口径「第 1 次运行 … 判 UNDECIDABLE」。
3. `scenarios/RUN_REPORT.md:29`：A-B07 的 UNDECIDABLE 基于「桥接线存在…但无水位/replay/freshness 面；真实断连需 dev/live → 不可判定」，而非报产品红。
4. `scenarios/B/SCENARIOS.md:47-48`：`「观测类案在报结论前先交器械自检… 任一自检不成立 → UNDECIDABLE，不得报产品红/绿。」`
- 器械自检具体断言在场：A-B07 `machinery.json` 4 项全 `passed:true`（`scan_executed` 108 文件、`module_dirs_resolved`、`bridge_wiring_static`、`d2_live_consumer_observed`）；A-C02 `scenario_result.json:129-155` 4 项 machinery 全 true；MDLT `mdlt_min_result.json:216-229` 12 个 checks 全 true。

---

## 5. MDLT 最小注入（`mdlt/RUN_20261116T092540Z`）

### 5.1 注入与逐环事实

| 项 | 实测值 | 出处 |
|---|---|---|
| 注入文本 | `MDLT-MIN-173225 只回复 OK，不要使用任何工具。`（`value_len=32`） | `evidence/mdlt_min_result.json:5,243-248` |
| session id | `ses_e1c4c84a7ffeqpslt3t3LpdYFO`（eureka，`pre_existing=false`，`created_after_inject=true`） | `:149-165` |
| 模型 id | `deepseek-v4-flash` | `:166-173`、独立复算 `independent_verdict.json:13` |
| provider | `Cherry-deepseek` | 同上 |
| finish reason | `finish: "stop"`，`error: null` | `:169-181` |
| assistant 文本 | `OK` | `:174` |
| 桥计数 | `sseWriteFrames 1194→1218（+24）`、`accepted 1725→1731（+6）`、`sseWriteFailures=0`、`kernelChannel=up` | `:183-200` |
| UI 命中 | `needle_hits=1`、`assistant_hits=1`、`assistant_tail_present=true`、`error_banner=null` | `:201-208` |
| 登记行 | `session_1794821549123_6ha2t0vlw` ← `agent_session_id=ses_e1c4c84a7ffeqpslt3t3LpdYFO`，`source=user` | `:209-214` |
| 适配器墙 | `status=PASS`、`wall_actual=38.256s`、`wall_limit=120s`、`wall_violation=false`、`orphans=[]` | `adapter_mdlt2/01_mdlt_min_inject_dev58.py/result.json:9-17,341` |

### 5.2 attempt1 的 UNDECIDABLE 原因

- `RESULT.md:36-41`：第 1 次 session `ses_e1c4ee528ffeRi1hvcSl3MTzyS`，needle `MDLT-MIN-172949`；内核侧已完成 `OK`/`finish=stop`，但 UI 环 `"Page.evaluate: Target page, context or browser has been closed"`；根因「dev-58 于 17:30:29 被重启（co-tenant，非本 run 发起）→ 页面 target 关闭 → 判 UNDECIDABLE（UI 观测未发生），非产品红」。
- 适配器摘要：`evidence/adapter_mdlt1_summary.json:33-37` `status=FAIL / exit_code=4 / nonzero_exit:4`（adapter 映射，非案卷终态）。
- 独立复算确认：`independent_verdict.json:36-45`——「第1次运行脚本因页面被外部关闭报 UNDECIDABLE（adapter 记 FAIL nonzero_exit:4）；但内核侧事务实际已完成」。

### 5.3 人类豁免范围（WAIVER）原文

- `WAIVER.md:5`：`「授权原文要点：**「本轮 MDLT 允许使用 `deepseek-v4-flash`（仅本轮；v47 `deepseek-flash` 仍是标准；书面豁免）」」`
- `WAIVER.md:6`：`「适用范围：**仅 `mdlt/RUN_20261116T092540Z` 这一次 MDLT 注入**；不外推到其它 run / 其它支线 / 产品行为结论。」`
- `WAIVER.md:7`：`「标准不变：**v47（AGENTS §4.13）仍要求真实 provider 模型 ID = `deepseek-flash`**；本轮属一次性豁免，不得作为后续轮次默认口径。」`
- `WAIVER.md:10`：进入本轮时 eureka agent 已绑定 `deepseek:deepseek-v4-flash`，**本轮未做任何模型选择或 DB/config 写入**。
- `WAIVER.md:12-16` 边界：不覆盖产品/契约修改、不覆盖共享核 4096 / 桥 8770 启停替换、不覆盖 dev-58 归属、不覆盖未来轮次。

### 5.4 独立复算结论（是否纠错 needle）

- `independent_verdict.json:6-9`：请求 needle `MDLT-MIN-173232` **未找到**；内核 DB `LIKE '%MDLT-MIN-%'` 仅命中 `172949 / 173225`；**实际被测 needle = `MDLT-MIN-173225`**。`:94`：「任务书所写 needle 173232 在内核不存在，属复核请求笔误，需以 173225 为准。」
- 独立判定：`independent_verdict.json:93` `"my_verdict": "PASS"`；`:94` 列出复现链（新建 eureka 会话、user 文本含 needle、assistant OK/finish=stop/error=null、model/provider、Cherry 登记行 `agent_session_id` 精确对应、桥健康可读、经 `test_entry_adapter` 且墙/资源/orphans 合规）。
- 反事实（判据非恒真）：`:86-92` 伪造 needle `MDLT-NONEXIST-BOGUS-999999` → `part_count=0`；真实 `MDLT-MIN-%` → 2 行。
- 单源/不可复算项已显式登记：`:72-85`（DOM textarea、foreign guard、DOM-level readback、实例重启时序、历史 DOM 命中、redfirst_ok、历史桥差值）；`:81-85` 三项 `not_recomputable`。
- 独立复算发现的其他出入（`:95-99`）：结果 JSON `cherry name='未命名'` vs DB `'未命名: 子任务 1'`；DB `agent_id=cherry-assistant-default`（结果 JSON 未体现）；part 计数差异已解释为一致。

---

## 6. MDLT 是否满足「v47 模型 ID = `deepseek-flash`」

**事实陈述：不满足 v47 字面标准；本轮依赖一次性人类豁免。**

- v47 要求：`AGENTS.md §4.13`（v47）「真实 provider 模型 ID 固定 `deepseek-flash`；**不得自行改用 `deepseek-v4-pro` 或其他模型**」。
- 实际模型：`deepseek-v4-flash`（provider `Cherry-deepseek`）——`mdlt_min_result.json:166-173`、`independent_verdict.json:13-14`。
- 二者**冲突**，且运行方自己已登记冲突：
  - `mdlt/READINESS.md:32`：「**AGENTS §4.13 v47 规定…固定 `deepseek-flash`，配置面不存在该名称** ⇒ 见 §4-风险 R1」；`:79`「请上级明确：`deepseek-v4-flash` 是否为 v47 `deepseek-flash` 的现名对应；未明确前不注入」。
  - `readiness.json:117-121`：`models=["deepseek-v4-flash","deepseek-v4-pro"]`、`"model_id_discipline_conflict": true`。
- 豁免主张：`WAIVER.md:5-9` 声称人类书面豁免仅本轮；`RESULT.md:7` 标注「人类书面豁免，仅本轮；v47 标准仍为 `deepseek-flash`」。
- **未独立验证项**：本叶在只读范围内**无法核验人类书面指令原文**，只能确认 `WAIVER.md` 与 `RESULT.md` 一致地记录了该主张；豁免主张本身不是本叶可复算对象。
- 另：`RUN_20261116T092540Z` 的 `evidence/independent/...` 备注中还出现 `deepseek-v4-pro` 仅作为配置可选项（`readiness.json:117`），未见实际使用。

---

## 7. `public/schema/anchor/**` 只读契约清单

目录实有 13 个文件（只列名，未评价）：

| # | 文件 |
|---|---|
| 1 | `anchor.schema.json` |
| 2 | `anchor_header.schema.json` |
| 3 | `anchor_adapter.interface.json` |
| 4 | `anchor_evidence.schema.json` |
| 5 | `anchor_scope.schema.json` |
| 6 | `anchor_record.schema.json` |
| 7 | `change_record.schema.json` |
| 8 | `injection_segment.schema.json` |
| 9 | `pending_candidate.schema.json` |
| 10 | `shard_manifest.schema.json` |
| 11 | `inconsistency.schema.json` |
| 12 | `signal.schema.json` |
| 13 | `CHANGELOG.md` |

`CHANGELOG.md` 版本行（只读引用）：

- `CHANGELOG.md:6`：`## 2026-11-13 —— f37 WP-01：anchor 族新增五类发现层契约 1.0.0（1B/2A/3A/4A，经 s0601，**人类批准**）`
  - 五文件均 **1.0.0（新增）**：`change_record`（`:14`）、`anchor_record`（`:15`）、`injection_segment`（`:16`）、`pending_candidate`（`:17`）、`shard_manifest`（`:18`）。
  - `:20`：既有 7 文件（`anchor.schema.json`、`anchor_header.schema.json`、`anchor_adapter.interface.json`、`anchor_evidence.schema.json`、`anchor_scope.schema.json`、`inconsistency.schema.json`、`signal.schema.json`）「结构与 `$id` 零改动」，本批只新增五文件。
- `CHANGELOG.md:26`：`## 2026-11-12 —— f37 漂移修复 WP6：anchor-header/v1 首发 + adapter input_kind MINOR + anchor/v1 标注 deprecated`
  - `anchor_header.schema.json` **1.0.0（新增）**（`:33`）
  - `anchor_adapter.interface.json` **1.0.0 → 1.1.0（MINOR）**（`:34`，新增 `input_kind="markdown_anchor_header_block"`，既有七值保留）
  - `anchor.schema.json` **1.0.0（结构不变；仅 PATCH 级注释标注 deprecated）**（`:35`）
- 备注：`CHANGELOG.md:40` 自记「`public/schema/CHANGELOG.md` 的全局索引行本批**未写**…由后续授权批次补登索引行」。

---

## 8. 状态词核查

- **BLOCKED/UNDECIDABLE 未被写成 PASS**（本读面内）：
  - A-B07 全程 `UNDECIDABLE`（`scenario_result.json:5-6`、`RUN_REPORT.md:29,39,90`）。
  - 历史 B-HOM-01 `UNDECIDABLE` 明确标注「已被复跑取代」（`RUN_REPORT.md:40`），并保留旧记录（rollup `:932-953`）。
  - READINESS（更早的 readiness 检查）为 `BLOCKED(no_dev_instance)`，明确「不是 FAIL/PASS/UNDECIDABLE」（`READINESS.md:7,91`；`readiness.json:3-5`）。
- **「最小 MDLT」未被写成「通道 B 全量通过」**：
  - grep `mdlt/**` 未见「通道 B / 全量通过」类表述；`RESULT.md:5` 结论限定为「**PASS（第 2 次运行）**」的单次注入。
  - `scenarios/RUN_REPORT.md:96`：`「dev/live/MDLT：…本批未跑。」`
  - 交叉读证（LAND 面，`land/verify/LAND_VERIFY_UPDATE.md`）：`:17` `「通道 B 整体仍非全量（仅 MDLT 最小注入 PASS）」`；`:53` `「仅 MDLT 最小注入 PASS；WP-04/06 的专属 MDLT、B-UI-01..05 全 UI 组、真实断连（A-B07）仍未跑；其余 WP 通道 B 仍 `BLOCKED`」`。
- **状态词的相邻风险（事实提示，不作判定）**：
  1. 适配器 `result.json` 对 A-B07 与历史 B-HOM-01 记 `status: "FAIL"`（`nonzero_exit:4`），而案卷终态为 `UNDECIDABLE`；该映射已在 `RUN_REPORT.md:8,111` 说明（「适配器把 exit 2/4 统一记为 FAIL，属其内部映射，不改变案卷终态」）。若只读 adapter 层会误读。
  2. A-B07 的 subcheck 名为 `last_cui_seq_watermark_present`，扫描命中 0；但独立复算读到的桥 `/healthz` 含 `b7.watermark.{last_seq:0, committed_bytes:0}` 且 `b7.state=degraded, integrity=failed`（`evidence/independent/recompute_raw.json` 内 healthz body，行 372）。二者是**字段命名/语义面**差异（扫描找 `last_cui_seq` 符号，healthz 暴露 `b7.watermark`），「完全没有水位面」的表述需按字段口径收窄；本叶未做进一步判定。
  3. `runner_f40/run3_b_1e5/01_.../scenario_result.json:3` 的 `title` 仍写 `(1e4)`，但实测 `rows=100000`（1e5）。属标题标签残留，不影响 verdict 与证据。

---

## 9. 读面清单 / 未读到项 / 未独立验证项

### 9.1 实际打开（原文）

- `scenarios/RUN_REPORT.md`（全 130 行）
- `scenarios/evidence/RUNNER_ROLLUP.json`（全 1112 行）
- `scenarios/A/SCENARIOS.md`（全 639 行）
- `scenarios/B/SCENARIOS.md`（全 505 行）
- `scenarios/scripts/aggregate_runner.py`（全 92 行）
- `scenarios/evidence/runner_f40/{run1_f_p_c_s,run2_b_r,run3_b,run3_b_1e5}/summary.json`（4/4 全）
- `scenarios/evidence/rerun_20261116/{ac02,rec01,hom01,verify_all}/summary.json`（4/4 全）
- `runner_f40/run2_b_r/02_probe_a_boundary_res_scn.py/` 的 `scenario_result.json` / `redfirst.json` / `orphans.json` / `result.json` / `time_wall.json` / `machinery.json` / `attribution.json`（全）
- `rerun_20261116/ac02/01_.../scenario_result.json` + `redfirst.json`（全）
- `rerun_20261116/rec01/01_.../scenario_result.json`（1-360 行）+ 关键行 grep（`round_wall_s` 等）+ 尾部判据 grep
- `rerun_20261116/hom01/01_.../scenario_result.json`（1-140 行）+ 尾部判据 grep
- `runner_f40/run3_b_1e5/01_.../scenario_result.json`（1-100 行）+ redfirst/duplicate 判据 grep
- `mdlt/RUN_20261116T092540Z/{RESULT.md,WAIVER.md}`（全）、`evidence/mdlt_min_result.json`（全 267 行）
- `mdlt/.../evidence/independent/independent_verdict.json`（全 104 行）、`recompute_raw.json`（关键段 grep + healthz body 行）
- `mdlt/.../evidence/{adapter_mdlt1_summary.json,adapter_mdlt2_summary.json}`（全）、`adapter_mdlt2/01_.../result.json`（全 342 行）
- `mdlt/.../adapter_mdlt2/01_.../orphans.json`
- `test_reports/f37/drift/anchor-discovery/mdlt/{READINESS.md,readiness.json}`（全）
- `public/schema/anchor/CHANGELOG.md`（全 40 行）+ 目录文件列举（13 项）
- 交叉只读：`land/verify/LAND_VERIFY_UPDATE.md`（grep 命中 2 处）

### 9.2 未读到 / 只做目录或 grep（未逐行）

- `scenarios/evidence/runner_f40/**/{stdout.log,stderr.log,progress.txt,cmd.json,preflight.json,resources.json,scenario_preflight.json}`：未逐案逐文件打开（九件套存在性取 rollup `evidence_all_present` + 目录列举 + 抽样）。
- `scenarios/evidence/rerun_20261116/**` 的 stdout/stderr/progress/cmd/preflight/resources：未逐行读。
- `scenarios/evidence/cases/**` 逐案镜像、`B/evidence/**`：未读。
- 26 个 `evidence/f40_*` 单案目录：只用 grep 核了 orphans 与 wall_violation，未读案卷正文。
- `mdlt/.../evidence/independent/recompute_raw.json` 全文（大文件）：只读关键段与 grep，未逐行。
- `mdlt/.../adapter_recon{,2,3}/**`、`adapter_mdlt/**`（attempt1 全证据）：只读 summary（attempt1）与 mdlt2 全证据；recon 三批未读。
- `mdlt/.../{mdlt_min_inject_dev58.py,recon_new_session.py,_schema_probe*.py,_patch2.py,_check_session.py}` 探针源码：未读（只经结果与证据间接核对）。
- `scenarios/{A,B}/scripts/**` 各探针实现：未读（判据逻辑只读 `aggregate_runner.py`）。
- `public/schema/anchor/*.json` 12 个 schema 正文：未打开（只列名 + 读 CHANGELOG；按要求「只读核对不评价」）。

### 9.3 未独立验证项（本叶无法在只读范围坐实）

1. **人类豁免原文**：`WAIVER.md` 声称人类书面对话授权，本叶未见该对话原文，无法独立验证；只能确认 run 内文件间的自洽记录。
2. **历史 DOM / 桥差值**：MDLT 的 `ui_anchor_nonzero`、`event_ok(+24/+6)` 属过去态，独立复算方亦列为 `single_source`/`not_recomputable`（`independent_verdict.json:72-85`）。
3. **A-B07 的真实断连行为**：未在 dev/live 诱出（禁令），故「断连期间不得 FRESH / 水位追平」仍是未验证命题，不是产品绿或红。
4. **B-REC-01 / B-HOM-01 / B-COL-02 的完整字段集**：本叶只读了前 100-360 行 + 尾部判据，未逐 subcheck 复核全部 observed 值（verdict 与 `all_subchecks_passed=true` 已核）。
5. **桥 `b7.watermark` 与 A-B07「无水位」的口径关系**：本叶只做事实并列，未做归因裁决。
6. **场景脚本 oracle 本身**（`scenarios/A|B/scripts/*.py`）未审：无法排除 oracle 缺陷（D-T1）以外的判据设计问题。

---

## 10. 附：关键路径速查

- 汇总：`scenarios/evidence/RUNNER_ROLLUP.json`
- 场景报告：`scenarios/RUN_REPORT.md`
- 设计（非证据）：`scenarios/A/SCENARIOS.md`、`scenarios/B/SCENARIOS.md`
- 复跑：`scenarios/evidence/rerun_20261116/{ac02,rec01,hom01,verify_all}/`
- MDLT：`mdlt/RUN_20261116T092540Z/{RESULT.md,WAIVER.md,evidence/**,adapter_mdlt2/**}`
- MDLT readiness（前置）：`test_reports/f37/drift/anchor-discovery/mdlt/{READINESS.md,readiness.json}`
- 契约：`public/schema/anchor/`（13 文件；版本见 `CHANGELOG.md`）
