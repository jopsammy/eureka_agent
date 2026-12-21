# f24 B2 静态重扫报告（S5 残余机器面 lane · 2026-11-10）

> **角色**：S5 残余机器面 lane 的「f24 B2 静态重扫」叶。**只做静态证据，未跑 live、未启 dev、未连 CDP、未触碰共享核 4096 / 桥 8770 / 人类 Cherry 23333。**
> **写面**：仅 `test_reports/f24gb/static_rescan_20261110/**`。未写四锚/ledger、`current-note.md`、`public/`、`.anchors/`、rules、产品码、F701 / F34 任何路径。未覆写权威 `chains/**`。
> **状态声明**：**B2 / GB1 / 136 / 基线可信 — 均未闭合**；`mapping_verified=false`。本报告是**派生视图**，不是闭合声明，也不把任何 `BLOCKED / UNDECIDABLE / TIMEOUT` 写成 `PASS`。

**四锚已读: spec.md / topology.md / tasks.md / checklist.md（路径 `D:\eureka_agent\.trae\specs\f24-golden-baseline\`，日期 2026-11-10，全文）**；`note.md` 同读。
同读输入：`ledger/{b2_brief,b2_run_20261108_brief,f24_shard_static_brief,f24_shardlive_brief,f24_d10_review_brief,f05_d10_brief}.md`；`test_reports/f24gb/channelB/live/chains/{path_status,point_chains,counts,long_shards,shared_surface_plan,missing_probes}.json`；`test_reports/f24gb/w6_shardlive/**`（`case_verdicts.json`、`counts_recompute*.json` 等）；`test_reports/f24gb/GB1_STATIC_SUMMARY.md`。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 65 触发路径（最新派生） | **PASS 32 / FAIL 1 / UNDECIDABLE 16 / BLOCKED 14 / — 2；TIMEOUT 0 / STALL 0** |
| 136 覆盖点（最新派生） | 覆盖口径 **PASS 71 / FAIL 2 / UNDECIDABLE 28 / BLOCKED 35**；严格口径 **PASS 51 / FAIL 2 / UNDECIDABLE 43 / BLOCKED 40** |
| 非 PASS 条目 | 路径 **33**（32 条六值非 PASS + 1 条 FAIL 已含；其中 `—` 2 条未执行）；点覆盖口径 **65**、严格口径 **85** |
| 类别计数（路径） | 见 §三（`fixture_onboarding` 6 / `shared_surface_restricted` 5 / `no_binary_oracle` 4 / `fixture_legal_domain` 2 / `fixture_model_unbound` 2 / `decompose_manifest` 2 / `not_executed` 2 / 其余 10 类各 1–1） |
| **B03-D10** | 权威链最终裁定 **FAIL（产品红）**，静态复核证据链成立；**本轮不跑 live**（F701 测量窗口优先），登记「需 live / 排期不跑」。链值**不翻绿**（F05-D10 修复已落但未 live 生效，见 §五） |
| live-needed | **32 条**（含 D10）；按窗口/资源分 9 组，见 §六 |
| static-doable（本轮即可推进的静态工作） | **13 条**（fixture_prepare / 二元 oracle 设计 / case-id 统一 / 专属夹具） |
| needs-human | **14 条**（合法域授权、SI 私面、聚合 oracle、长窗授权、D10 桥重启协同、永久 UND 接受等） |
| 校验 | `paths_after`、baseline 覆盖/严格复算、shardlive 覆盖/严格复算、`w6_shardlive/counts_recompute.json` 互校 — **8/8 validations = true** |
| 脚本墙 | 单脚本硬上限 **110s**；实测脚本内 wall **0.04–0.06s**、外部 Stopwatch **0.19–0.23s**；RSS 22.8MB、avail ≈18.8–19.0GB（以 `static_wall.json` 最近一次为准）；无子进程、无 orphan、finally 落 `static_wall.json` |

---

## 一、计数口径与权威源（为什么不是 chains 的 17/3/7/4/23/11）

**权威源选择**：`ledger/b2_run_20261108_brief.md §5.1`（W6-G1k 的**显式路径清单重派生**）+ `F24-SHARDLIVE` 的 11 条 delta（`w6_shardlive/counts_recompute.json`，已被 `F24-D10 复核` 确认无变化）。
**不采用** `chains/counts.json` / `path_status.json` 的 `six_value`：二者生成于 **2026-11-07（L-1d）**，`point_chains.six_value` 亦被 `b2_run_20261108_brief §5.2` 明确标注为 **D-T1 陈旧工件**（与自身 `six_reason` 不一致、未随后续轮次重算）。本报告采用最新权威源并把陈旧链值作为**对照列**保留（`APPENDIX_PATHS.md` 的 `chains six_value`）。

**重算方法**（可复算，见 `static_rescan.py`）：
1. 路径：`baseline = b2_run §5.1 的 32 PASS / 7 UND / 24 BLOCKED / 2 —`；施加 `DELTA`（`B04-F12→PASS`、`B03-D10→FAIL`、`B04-F01..F06→UND`、`B05-E12/E13/E15→UND`）→ **32/1/16/14/2**。
2. 点：`point_chains.json` 的 136 行 `path_ids` 映射；`coverage = 任一映射路径 PASS 且无 FAIL`；`strict = presence-order worst (FAIL > TIMEOUT > STALL > UNDECIDABLE > BLOCKED > —)`。
3. **基线自校验**：用 baseline 复算必须命中 b2_run 的 `覆盖 73/19/44`、`严格 53/31/52` → **命中**；施加 delta 后必须命中 shardlive 的 `覆盖 71/2/28/35`、`严格 51/2/43/40` → **命中**；再与 `w6_shardlive/counts_recompute.json` 逐字段比对 → **一致**。

**与最新 brief 对账**：

| 来源 | 路径 65（PASS/FAIL/UND/BLOCKED/TIMEOUT/STALL/—） | 点覆盖 | 点严格 |
|---|---|---|---|
| `chains/counts.json`（2026-11-07 L-1d，陈旧） | 17 / 3 / 7 / 23 / 4 / 0 / 11 | 52 / 8 / 21 / 47（+—8，口径不同） | — |
| `path_status.json`（同日，陈旧） | 17 / 3 / 7 / 23 / 4 / 0 / 11 | — | — |
| `b2_run_20261108_brief §5.1/5.2`（W6-G1k） | 32 / 0 / 7 / 24 / 0 / 0 / 2 | 73 / 0 / 19 / 44 | 53 / 0 / 31 / 52 |
| `f24_shardlive_brief`（2026-11-08） | 32 / 1 / 16 / 14 / 0 / 0 / 2 | 71 / 2 / 28 / 35 | 51 / 2 / 43 / 40 |
| `f24_d10_review_brief`（2026-11-08） | 同上（确认无变化） | 同上 | 同上 |
| **本次重扫（派生）** | **32 / 1 / 16 / 14 / 0 / 0 / 2** | **71 / 2 / 28 / 35** | **51 / 2 / 43 / 40** |

**采用理由**：chains 的 `six_value` 是 **L-1d 断面**，此后 W6-G1a..k 有 28 条路径判定被真实 live 重跑改写（含 4 条 TIMEOUT 全部解除：D02→UND、D10→FAIL、E04→PASS、B05-E06→PASS）。直接采用 chains 值会**低估已完成执行面并把已真实消除项继续计为 TIMEOUT**；采用最新权威源并以 baseline 复算自证，可避免「凭 brief 抄数」。**旧值未删除**：全部差异在 §二逐条列出，权威 chains 未被改写。

---

## 二、与陈旧 chains 的 28 条差异（全部保留、逐条归因）

| 类别 | 条数 | id |
|---|---:|---|
| TIMEOUT → PASS | 2 | `B05-E04`（D-T1 assistant-only marker + D-T3 act 合并）、`B05-E06`（G1g oracle 修复；**弱绿 caveat 见 §七**） |
| TIMEOUT → FAIL | 1 | `B03-D10`（真 oracle `LIVE1/LIVE3=false`；D-T4 caveat 已由 D10 复核证伪为 **D-T2 误读**） |
| TIMEOUT → UNDECIDABLE | 1 | `B03-D02`（观察型、无二元 oracle） |
| FAIL → PASS | 3 | `B02-V02`（合法域 target + 强 oracle，D-T3/D-T1 修复）、`B02-V03`（去 stale SUB_ID，D-T5）、`B02-V06`（C2'/C3' 器械口径修正，D-T1） |
| UNDECIDABLE → PASS | 1 | `B04-F14`（弱 oracle/截断已消解） |
| UNDECIDABLE → BLOCKED | 1 | `B04-F15`（`pathLeaves=0` 前置未满足；从 UND 归为结构阻断更诚实） |
| BLOCKED → PASS | 1 | `B04-F12`（chain counterfactual `all_red=true` + 结构解析） |
| BLOCKED → UNDECIDABLE | 9 | `B04-F01/F02/F03/F04/F05/F06`（onboarding fixture / observation-only）、`B05-E12/E13`（实例模型未绑定 → 注入未建立）、`B05-E15`（设计中恒 UND） |
| `—` → PASS | 8 | `B01-G02/G08/G09`、`B02-V12/V13`、`B03-D08/D09`、`B05-E14` |
| `—` → UNDECIDABLE | 1 | `B03-D06`（onboarding 屏障） |
| **合计** | **28** | 与 §一 的 65 总数自洽 |

> 这 28 条是 **chains 陈旧**，不是本轮新执行。本轮**没有**产生任何新 PASS/FAIL；全部为静态对账与派生。

---

## 三、全部非 PASS 条目（路径 65 口径）

### 3.1 类别计数（路径级，33 条 = 1 FAIL + 16 UND + 14 BLOCKED + 2 未执行）

| 类别 | 条数 | 六值分布 |
|---|---:|---|
| `product_red` | 1 | FAIL 1 |
| `fixture_onboarding` | 6 | UND 6（`B03-D06`、`B04-F01..F05`） |
| `shared_surface_restricted` | 5 | BLOCKED 5（`B04-F08/F10/F11/F13`、`B05-E11`） |
| `no_binary_oracle` | 4 | UND 4（`B01-G07`、`B03-D02`、`B03-D03`、`B04-F06`） |
| `fixture_legal_domain` | 2 | UND 2（`B02-V04/V08`） |
| `fixture_model_unbound` | 2 | UND 2（`B05-E12/E13`） |
| `decompose_manifest` | 2 | BLOCKED 2（`B04-F07/F16`） |
| `not_executed` | 2 | `—` 2（`B02-V11`、`B04-F09`） |
| `resource` | 1 | BLOCKED 1（`B02-V01`） |
| `host_oracle_in_aggregate` | 1 | BLOCKED 1（`B03-D11`） |
| `stale_baseline_port_oracle` | 1 | BLOCKED 1（`B05-E05`） |
| `fixture_path_leaves` | 1 | BLOCKED 1（`B04-F15`） |
| `fixed_session_shared_side_effect` | 1 | BLOCKED 1（`B05-E03`） |
| `non_mdlt_analysis` | 1 | BLOCKED 1（`B05-E07`） |
| `dedicated_stack` | 1 | BLOCKED 1（`B05-E10`） |
| `partial_subpath` | 1 | UND 1（`B03-D07`） |
| `no_binary_oracle_by_design` | 1 | UND 1（`B05-E15`） |
| **TIMEOUT / STALL** | **0 / 0** | 历史 4 条已全部解除（§二） |

### 3.2 逐条清单（消除路径全文 / 证据 / 陈旧链值 → `APPENDIX_PATHS.md`）

`live` = 是否必须 live 才能改判；`static` = 本轮仍可推进的静态工作；`human` = 需人类裁决/授权/协同。

| id | 六值 | 类别 | owner | live | static | human |
|---|---|---|---|---|---|---|
| `B01-G07` | UNDECIDABLE | no_binary_oracle | GB-B lead | Y | Y | - |
| `B02-V01` | BLOCKED | resource | GB-B lead | Y | - | - |
| `B02-V04` | UNDECIDABLE | fixture_legal_domain | GB-B lead / cross-branch | Y | - | Y |
| `B02-V08` | UNDECIDABLE | fixture_legal_domain | GB-B lead / cross-branch | Y | - | Y |
| `B02-V11` | — | not_executed | GB-B lead | Y | - | - |
| `B03-D02` | UNDECIDABLE | no_binary_oracle | GB-B lead | Y | Y | Y |
| `B03-D03` | UNDECIDABLE | no_binary_oracle | GB-B lead | Y | Y | - |
| `B03-D06` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B03-D07` | UNDECIDABLE | partial_subpath | GB-B lead | Y | - | - |
| `B03-D10` | **FAIL** | product_red | 模块0 U0 `_backfill_ownership_publish` + cherry `EurekaAgentService.handleSubagentStart` | Y | - | Y |
| `B03-D11` | BLOCKED | host_oracle_in_aggregate | GB-B lead | Y | - | Y |
| `B04-F01` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B04-F02` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B04-F03` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B04-F04` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B04-F05` | UNDECIDABLE | fixture_onboarding | GB-LIVE lead | Y | Y | - |
| `B04-F06` | UNDECIDABLE | no_binary_oracle | GB-B lead | Y | Y | - |
| `B04-F07` | BLOCKED | decompose_manifest | GB-B lead | Y | - | - |
| `B04-F08` | BLOCKED | shared_surface_restricted | GB-RT lead / 协同 | Y | - | Y |
| `B04-F09` | — | not_executed | GB-B lead / 协同 | Y | - | Y |
| `B04-F10` | BLOCKED | shared_surface_restricted | GB-RT lead / 协同 | Y | - | Y |
| `B04-F11` | BLOCKED | shared_surface_restricted | GB-RT lead / 协同 | Y | - | Y |
| `B04-F13` | BLOCKED | shared_surface_restricted | GB-RT lead / 协同 | Y | - | Y |
| `B04-F15` | BLOCKED | fixture_path_leaves | GB-B lead | Y | Y | - |
| `B04-F16` | BLOCKED | decompose_manifest | GB-B lead | Y | - | - |
| `B05-E03` | BLOCKED | fixed_session_shared_side_effect | GB-B lead | Y | - | - |
| `B05-E05` | BLOCKED | stale_baseline_port_oracle | GB-B lead | Y | - | Y |
| `B05-E07` | BLOCKED | non_mdlt_analysis | GB-B lead | Y | - | - |
| `B05-E10` | BLOCKED | dedicated_stack | GB-B lead | Y | - | Y |
| `B05-E11` | BLOCKED | shared_surface_restricted | GB-RT lead / 协同 | Y | - | Y |
| `B05-E12` | UNDECIDABLE | fixture_model_unbound | GB-LIVE lead | Y | Y | - |
| `B05-E13` | UNDECIDABLE | fixture_model_unbound | GB-LIVE lead | Y | Y | - |
| `B05-E15` | UNDECIDABLE | no_binary_oracle_by_design | GB-B lead / human (V-GB-2) | - | - | Y |

### 3.3 点 136 口径（覆盖 65 条 / 严格 85 条；全 136 行 → `APPENDIX_POINTS.md`）

- **覆盖口径非 PASS = 65**：FAIL 2（`CS-16`、`case30`，均由 `B03-D10` 驱动）、UNDECIDABLE 28、BLOCKED 35。
- **严格口径非 PASS = 85**：FAIL 2、UNDECIDABLE 43、BLOCKED 40（差额 20 条为「有 PASS 路径但仍有非 PASS 路径」的严格劣化点）。
- 点级类别（覆盖口径）：`decompose_manifest` 18、`shared_surface_restricted` 11、`no_binary_oracle` 10、`fixture_onboarding` 7、`fixture_legal_domain` 6、`resource` 4、`product_red` 2、`partial_subpath` 2、`fixture_model_unbound` 2、`fixed_session_shared_side_effect` 2、`no_binary_oracle_by_design` 1 = **65**。
- **点级不给独立 live 判定**：点的六值由映射路径派生；改判必须回到驱动路径按 §六 的窗口执行，不得对点单独声明 PASS。

---

## 四、B03-D10 静态复核（最终裁定 = FAIL / 产品红；本轮不跑 live）

### 4.1 权威最终裁定与证据链（静态复核成立）

| 项 | 值（静态复核） |
|---|---|
| 链值 | **FAIL（产品红）**；路径 FAIL=1、点 FAIL=2（覆盖/严格各 2） |
| 证据文件 | `test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json`（17887 B，SHA-256 `bfc8ec312ce21370a6a82f759b79c9a9903dafb60419570296d40612510fbd36`） |
| 真 oracle | `LIVE1_delegation_dom_entry=false` / `LIVE2_backfill_log_evidence=true` / `LIVE3_db_governance_child_row=false` / `GREEN=false` |
| 完成时点 | `agent_completed=true`，`t_decide=15.8s`、`t_kernel=15.8s`、`t_record=null`、`t_ui=null`；`elapsed_s=113.53`、`poll_s=105`、35 个 poll |
| 观测充分性 | agent 完成后仍保留约 **98s** 观测窗（105s 总窗），DOM `delegatedN=0`、`db_children=[]` 持续为假 ⇒ 非窗口截断 |
| DB 形态 | 主会话 `parent_session_id=null/source=user`；`db_children_for_session=[]`；`db_new_governance_after_live=[]` |
| 根因 | E28 归属补发（`asyncio.create_task`）晚于 turn settle ⇒ 主进程 `DROPPED(settled)` + relay `SKIPPED(active-turn)` ⇒ `handleSubagentStart`/`registerChildSession` 未执行 |
| 红先证 | `w6_d10_review/static/d10_redfirst_f40.json`：`pair_ok=true`；本次**独立重算** oracle block sha16 = **`7c94417801e92dbf`**，与记录值**一致**（块行 354–370） |
| 器械自检 | 注入/进程/消费侧日志/DOM 读取均发生；case wall `114.287s ≤ 120s`；无 P0 |

**静态复核结论**：裁定 = **FAIL（产品红）成立**；上一轮「仍在 reasoning」的 D-T4 caveat 已被 D10 复核证伪为 **D-T2 器械误读**（`lastText` 取 `blocks[0]=thinking`，实际 `blocks=[thinking, main_text]`、`main_text="第一步已完成"`）。本报告**不改变**该链值。

### 4.2 必须同时登记的后续事实：F05-D10 修复已落，但**未 live 生效**

- 最新 brief `ledger/f05_d10_brief.md`（2026-11-09）记录 **F-05 组合修复**：生产侧 `u0_governance_consumer.py` 增 `bus_publish_sync_fn` / `_publish_subagent_event_sync`；消费侧 `EurekaAgentService.ts` 增 `reconcileSubagentStart`（settled 后幂等补登记 + `broadcastSessionsListChanged`）。
- 静态复核（只读文本检索，**未执行产品码**）：上述符号**均已在文件中存在**（`u0_publish_subagent_event_sync=true`、`u0_bus_publish_sync_fn=true`、`cherry_reconcileSubagentStart=true`），且 `test_reports/f24/d10_fix/**` 证据目录存在。
- 修复叶自证：通道 A **2/2 PASS**（pytest 31 + vitest 49，红先证 R-D10 红→绿）；MDLT **v2/v4/v6 3/3 PASS**（oracle `T/T/T`）。
- **但不能据此翻绿 D10**，两条残余是硬阻塞：
  - **R1**：生产侧同步补发**未 live 生效**——共享桥 **8770 未重启**，运行中的桥仍是旧异步路径；
  - **R2**：**post-fix `DROPPED(settled)` 路径的 live PASS 未被捕获**——3/3 均落在 `delivered` 路径；settled-drop 的修复只由通道 A 的确定性红→绿承证。
- 因此：**链值保持 FAIL**；D10 登记为 **「需 live / 排期不跑」**（本轮 **绝不**跑 D10 live，F701 测量窗口优先）。翻绿条件 = 受控重启共享桥 8770（跨支线协同）→ 重跑 settled-drop 路径且 `post-fix DROPPED(settled)=0` → 经 GN-004/人类裁决后**另行**更新权威 chains。本报告不预支该结论。

---

## 五、三张清单

### 5.1 live-needed（32 条，按窗口/资源分组；组内校验 32/32、无重复）

| 组 | 资源门与窗口要求 | ids |
|---|---|---|
| `standard_offset_window` | 独立 offset dev（OFFSET_REGISTRY）、共享核/桥只读、preflight 14/14、avail≥6144MB、RSS<1024MB、case≤120s、whole≤300s、精确 PID 清理 | `B01-G07`、`B02-V04`、`B02-V08`、`B03-D02`、`B03-D03`、`B03-D06`、`B03-D07`、`B04-F01..F07`、`B04-F15`、`B04-F16`、`B05-E03`、`B05-E12`、`B05-E13`（19） |
| `standard_plus_overrun` | 同上 + `--approved-overrun --approval-ref`（单案 >120s 且 <300s） | `B02-V11`（≈270s） |
| `resource_heavy` | 同上但 spawn 前 **avail≥7000MB**（重分片） | `B02-V01` |
| `si_private_surface` | **SI 私面桥 28770 / 核 24096** 配给或跨支线授权；**绝不触碰共享 8770/4096**；证据须注明「替代覆盖，非共享面执行」 | `B04-F08`、`B04-F10`、`B04-F11`、`B04-F13`、`B05-E11` |
| `shared_bridge_restart_coordination` | 协同**受控重启共享桥 8770**（使 F05-D10 同步补发生效）→ 重跑 settled-drop 路径、case≤120s、要求 `post-fix DROPPED(settled)=0` | `B03-D10` |
| `dedicated_stack_or_long_window` | 专用栈/窗口通道（非单案 MDLT）；>5min 须**该轮**人类显式授权；`B05-E05` 还须先解决 stale baseline-port oracle 设计分叉 | `B05-E05`、`B05-E07`、`B05-E10`（40min arm） |
| `aggregate_multi_round` | ≥3 轮 + 聚合 oracle（设计分叉/规格裁决）+ 每轮 135–150s watchdog；单案六值无法表达 | `B03-D11` |
| `dual_instance_safety` | 双实例安全边界显式确认/协同（探针自起 dev）或 SI 私面 | `B04-F09` |
| `no_live_possible`（非 live-needed） | 无 live 可改判；须 V-GB-2 **逐条接受为永久 UNDECIDABLE** | `B05-E15` |

> 资源硬门：`avail≥6144MB`、本进程/子进程 RSS<1024MB、无可见窗、按自有 PID 树精确清理、禁按名/端口模糊杀；单案≤120s、整轮≤300s；正式执行一律经 `test_reports/_harness/test_entry_adapter.py`。

### 5.2 static-doable（13 条；不启 dev / 不跑 live 即可推进）

| id | 静态工作 |
|---|---|
| `B01-G07` | 设计二元 oracle：导出包完整性布尔 + 会话准入布尔 |
| `B03-D02` | 设计专用二元 oracle（替代「仅观测」；或明确改走 700s 授权分支） |
| `B03-D03` | 定义 P1–P4 二元判据 + 面板 read-back 观测契约 |
| `B03-D06`、`B04-F01..F05`（6） | 落地 f24gb-local `fixture_prepare`（advisory onboarding key + 断言 `#/agents`/textarea ready），不 import/改共享 `pw_e2lib` |
| `B04-F06` | 统一 `B04-F06` vs `B05-E06` case-id（D-T2）+ 定义二元 oracle；否则走永久 UND 接受 |
| `B04-F15` | 构造专用提示词夹具，使 `pathLeaves>0` |
| `B05-E12`、`B05-E13` | 落地零 DB 写路径（f24gb fixture 显式 `model=...` 建会话，复刻 D10 已证路径）；实例 userData 写为备选，需授权 |

### 5.3 needs-human（14 条；需裁决 / 授权 / 协同，不得执行者自行放行）

| id | 需人类项 | 类型 |
|---|---|---|
| `B02-V04`、`B02-V08` | 合法域 contract target 夹具需 **`public/` 写授权**（s0601）或等效授权 | 授权 |
| `B03-D02` | 若选 700s 路线 → **该轮**长窗显式授权（否则改设计二元 oracle） | 授权/选择 |
| `B03-D10` | 共享桥 8770 **受控重启协同** + 排期（本轮不跑） | 协同/排期 |
| `B03-D11` | 聚合 oracle vs 排除单案六值 = **规格/设计分叉** | 裁决 |
| `B04-F08`、`B04-F10`、`B04-F11`、`B04-F13`、`B05-E11` | **SI 私面配给**（28770/24096）或跨支线协同授权 | 协同/授权 |
| `B04-F09` | 双实例安全边界确认 | 协同/裁决 |
| `B05-E05` | stale baseline-port oracle **口径更新** + dedicated window | 设计分叉 |
| `B05-E10` | 40min arm 属 **>5min 单轮**，须跑前人类显式授权该轮 | 授权 |
| `B05-E15` | **V-GB-2 逐条**接受永久 UNDECIDABLE（人工处置规程） | 裁决 |

> 未在人类项内的 `B05-E12/E13` 仍有「实例 userData 写」备选，若选该备选则升为授权项；推荐走零 DB 写路径。

---

## 六、可复算命令（本机可直接复跑）

```powershell
# 主入口（纯静态 JSON/文本解析；无 dev/CDP/共享面；脚本内建 110s 硬墙 + 资源门 + finally 清理）
cd D:\eureka_agent\test_reports\f24gb\static_rescan_20261110
$sw=[Diagnostics.Stopwatch]::StartNew(); python -X utf8 static_rescan.py; $sw.Stop(); "WALL=$([math]::Round($sw.Elapsed.TotalSeconds,3))s"

# 单点复核：计数模型是否仍自洽（应为 8/8 true）
python -X utf8 -c "import json;d=json.load(open(r'test_reports/f24gb/static_rescan_20261110/rescan.json',encoding='utf-8'));print(d['counts']['validations'])"

# 单点复核：与 shardlive 的权威重算是否一致
python -X utf8 -c "import json;a=json.load(open(r'test_reports/f24gb/static_rescan_20261110/rescan.json',encoding='utf-8'))['counts'];b=json.load(open(r'test_reports/f24gb/w6_shardlive/counts_recompute.json',encoding='utf-8'));print(a['paths_after']==b['paths_after'], a['points_coverage_after']==b['points_coverage_after'], a['points_strict_after']==b['points_strict_after'])"

# D10 静态证据复核（oracle block sha16 + red-first）
python -X utf8 -c "import json;d=json.load(open(r'test_reports/f24gb/static_rescan_20261110/rescan.json',encoding='utf-8'))['d10_static_recheck'];print(d['oracle_block_sha16_recomputed'],d['oracle_block_sha16_recorded'],d['oracle_block_hash_match'],d.get('red_first_pair_ok'),d['fix_present'])"
```

**脚本墙与合规**：单脚本硬上限 110s（<120s）；每次循环 tick 检查；无无界循环；资源门 `RSS<1024MB / avail≥6144MB` 不满足即 abort；**未 spawn 任何子进程**，故无 orphan；finally 写 `static_wall.json`。本脚本**不执行产品/测试代码**，属「非测试静态证据」，无需 F40 适配器；若后续把任何一步升级为产品/测试代码执行（例如跑 channel A 回归），**必须**改经 `test_reports/_harness/test_entry_adapter.py`。

---

## 七、弱绿证据 caveat（不得当作无条件 PASS）

这些路径在最新权威源计 PASS，但静态复核发现其证据面有口径限定；本报告**保留 PASS 计数以与权威源一致**，同时显式登记限定，供 V-GB-2 与 GN-004 审阅：

| id | caveat |
|---|---|
| `B05-E06` | PASS 继承自 W6-G1g 的 oracle 修复，**W6-G1k 未重跑**；chains 仍记 TIMEOUT；带 env-drift（GB-I5）与 oracle 修复（D-T1）双重 caveat |
| `B03-D09` | 仅 `f19_case1` 执行；case2/3/4 是 stub 未跑 ⇒ PASS 是**子路径级** |
| `B05-E14` | 与 `B03-D09` 共用同一 f19 资产（仅 case1）⇒ 同一子路径限定 |
| `B03-D08` | PASS 依赖 D-T5 器械修复（`TA_SEL` 占位符）；G1k 未独立再验 |
| `B02-V06` | PASS 建立在 C2'/C3' 器械口径修正（D-T1：原「exactly 1 row」恒假）；raw oracle 仍记失败 |
| `B02-V02` / `B02-V03` | chains 记 FAIL（fixture D-T3/D-T5），最新源计 PASS；属**判定口径变化**，不是产品绿证 |
| `B04-F12` | PASS = chain 内 counterfactual + 结构可解析；非全环产品行为 |

---

## 八、阻塞 / 需人类项（本轮）

1. **B03-D10 翻绿被桥重启阻塞**：生产侧同步补发未 live 生效（共享桥 8770 未重启，R1）；settled-drop 路径已修但未 live 捕获（R2）。本轮按指令**不跑 D10 live**（F701 测量窗口优先）。
2. **SI 私面未配给**：5 条共享面路径（F08/F10/F11/F13/E11）保持 BLOCKED；需协同/授权，不得触碰共享 8770/4096。
3. **合法域夹具需 `public/` 写授权**：`B02-V04/V08` 的 contract target 在域外被治理正确拒收；改夹具走授权流程，不得直改 `public/`。
4. **设计分叉未裁**：`B03-D11`（聚合 oracle）、`B05-E05`（stale baseline-port oracle）须规格/人类裁决，执行者不自行改 oracle。
5. **>5min 长窗**：`B05-E10`（40min arm）须**该轮**人类显式授权；`B05-E07` 需专用上游采集通道。
6. **永久不可判定**：`B05-E15` 只能由 V-GB-2 逐条接受，不得以「清单全绿」冒充 PASS。
7. **`mapping_verified=false`**：136↔65 映射仍为审计侧构造；不得宣称 136/136。

---

## 九、三段交接

- **(1) 工程过程**：读四锚 + note + 6 份 brief + chains/w6_shardlive/GB1_STATIC_SUMMARY → 选权威源（b2_run §5.1 + shardlive deltas）→ 复算 65/136（baseline 与 after 双重自校验）→ 逐条静态分类 33 条非 PASS → 静态复核 D10（证据哈希/oracle sha16/红先证/修复存在性）→ 派生三张清单 → 出报告与机器视图。
- **(2) 交接状态**：**B2 / GB1 / 136 / 基线可信 = 未闭合**。交接三值：本轮静态任务**已闭合（证据落盘）**；B2 主体**未闭合**；32 条 live-needed + 1 条永久 UND 仍**当前不可判定**；D10 为**未闭合（产品红）**且修复未 live 生效。
- **(3) 最终结果**：重算计数 **路径 32/1/16/14/2（TIMEOUT/STALL 0/0）**、**点覆盖 71/2/28/35**、**点严格 51/2/43/40**，8/8 校验通过；33 条非 PASS 逐条登记；D10 维持 FAIL 并给出「需 live / 排期不跑」；未覆写权威 chains、未伪造证据、未跑 live。证据：`test_reports/f24gb/static_rescan_20261110/{REPORT.md,rescan.json,counts_recompute.json,APPENDIX_PATHS.md,APPENDIX_POINTS.md,static_wall.json,static_rescan.py}`。
