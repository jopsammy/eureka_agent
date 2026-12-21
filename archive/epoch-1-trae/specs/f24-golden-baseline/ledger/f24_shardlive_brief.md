# F24-SHARDLIVE · 执行叶 brief（1 live 窗口 offset 47 · 11 shard + 3 新探针 · 2026-11-08）

> **角色**：f24 F24-SHARDLIVE 执行叶（真实跑六值）。**日期**：2026-11-08。
> **入口**：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；`--approved-overrun --approval-ref f24shardlive`。
> **写面**：`test_reports/f24gb/**` + `.trae/specs/f24-golden-baseline/{ledger,tasks,note,checklist}.md`（append）+ `OFFSET_REGISTRY.md`（append）。
> **未写**：`public/**`、`.anchors/**`、`current-note.md`、`DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae` 证据根、共享核 4096 / 桥 8770 / 人类 Cherry 23333。
> **不宣称**：B2 / GB1 / 136 / 基线可信闭合。**不伪造 PASS。**

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 11 shard 处置 | **11/11 有六值或明确处置**：PASS 1（F12）/ FAIL 1（D10）/ BLOCKED 1（F13）/ UNDECIDABLE 6（F01–F06）/ plan-no-verdict 2（F07 decompose、F16 delegate） |
| 3 新探针 | selfcheck-only **3/3 pair_ok**；live **UNDECIDABLE 3**（E12/E13 注入未建立；E15 设计中恒 UNDECIDABLE） |
| 总六值（14 项） | **PASS 1 / FAIL 1 / BLOCKED 1 / UNDECIDABLE 9 / TIMEOUT 0 / STALL 0 / plan 2** |
| 新消除 | **B04-F12 BLOCKED → PASS**（1 项） |
| 新 FAIL | **B03-D10 PASS → FAIL**（真 oracle：LIVE1/LIVE3 false；带 D-T4 caveat） |
| 器械修复 | **6 项 D-T2 已修**（见 §四）；**2 项 fixture 障碍 D-T3/D-T5 未修**（超写面，登记） |
| 路径 65 派生 | **PASS 32 / FAIL 1 / UNDECIDABLE 16 / BLOCKED 14 / — 2**（baseline 32/0/7/24/2） |
| 点 136 派生 | 覆盖口径 **PASS 71 / FAIL 2 / UNDECIDABLE 28 / BLOCKED 35**；严格口径 **PASS 51 / FAIL 2 / UNDECIDABLE 43 / BLOCKED 40**（baseline 验证 = b2_run 73/0/19/44 与 53/0/31/52，**derived_matches_expected=true**） |
| **B2 / GB1 / 136 闭合** | **均未闭合** |

---

## 一、四锚已读 + 输入

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文）+ `note.md`。
- 同读：`ledger/f24_shard_static_brief.md`（16 长窗逐条 + 3 探针规格 + override + §五批次）、`ledger/b2_run_20261108_brief.md`（W6-G1k 基线 65/136）、`test_reports/f24gb/f24_shard_static/static_verify.json`（8/8）、`test_reports/_harness/README.md`（F40 CLI/证据/审批门/六值）、`run_long_shard_offset.py` 全文、3 新探针源码、`run_case_override.py::_ctx/_patch_modules`、`live_ports.py`、`preflight_offset.py`。
- **决策口径**：「修复器械」为第一等工作流；**器械红不得转产品红**；`FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 不得写成 PASS。

---

## 二、前置门与环境

- offset 47 领用（`OFFSET_REGISTRY.md` append）；领用前 5220/9380/23380 实测 **FREE**；avail ≈14013MB。
- `launch_instance.py --offset 47` → launcher **38448**（10:46:06）；三口 LISTEN（vite 19116 / electron 33764）。
- `preflight_offset.py --offset 47` → **PASS 14/14**（instance_ownership / ports_match_spectrum / ports_owned_live / owner_matches_instance / human_cherry_untouched / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key / avail_floor / probe_rss / instance_rss）。证据 `live_window/preflight_47.json`。
- **共享面**：仅只读 attach。核 4096(pid 29888) / 桥 8770(pid 24132) / 人类 Cherry 23333(pid 16492) **前后 owner 不变**（见 §八）。

---

## 三、逐案执行表（经 F40；真实实跑）

> **适配器 status 与产品六值口径**：runner 对非 PASS 返回 rc=1，故适配器把产品 UNDECIDABLE/FAIL 显示为 `FAIL`。**产品六值一律取 `shard_result.json` / `probe_result.json` 的 `path_verdict`**，不把适配器 FAIL 当产品红。

### 3.1 11 条 shard

| case | mode/phase | 产品六值 | wall(s) | 适配器 | 归因 / 关键结果 | 证据 |
|---|---|---|---:|---|---|---|
| **B04-F12** | chain | **PASS** | 31.5 | PASS | counterfactual `all_red=true` + 两标定报告结构可解析 | `f24_shard_state/B_47/B04_F12/single/shard_result.json` |
| **B03-D10** | staged act/settle | **FAIL** | 82.6 | act PASS / settle FAIL | oracle：**LIVE1_delegation_dom_entry=false / LIVE2_backfill=true / LIVE3_db_governance_child_row=false / GREEN=false**；Agent 在 80s 有界窗内仍在 reasoning（lastText 未到终句）→ **D-T4 caveat**，需 lead 复核是否窗口截断 | `f13_evidence/B_47/cases/f13_t9n_e28_live/live_delegation_dom.json` |
| **B04-F01** | staged act/settle | **UNDECIDABLE** | 2.6 | act PASS / settle FAIL | `prepare()` 前置失败：`onboarding-completed=null`（未注入） | `.../B04_F01/settle/shard_result.json` |
| **B04-F02** | bounded single | **UNDECIDABLE** | 2.6 | FAIL | 同上（fixture） | `.../B04_F02/single/shard_result.json` |
| **B04-F03** | staged act/settle | **UNDECIDABLE** | 2.1 | act PASS / settle FAIL | 同上 | `.../B04_F03/settle/shard_result.json` |
| **B04-F04** | staged act/settle | **UNDECIDABLE** | 2.6 | act PASS / settle FAIL | 同上 | `.../B04_F04/settle/shard_result.json` |
| **B04-F05** | staged act/settle | **UNDECIDABLE** | 2.6 | act PASS / settle FAIL | 同上 | `.../B04_F05/settle/shard_result.json` |
| **B04-F06** | observation single | **UNDECIDABLE** | 60.5 | FAIL(r2) | `observation_only`：60s 被动 SSE watch 产出 2 events；**无二元产品 oracle**（runner 键名 B05-E06，见 §七 D-T2-07） | `.../B05_E06/single/shard_result.json` |
| **B04-F07** | decompose | **—（plan）** | 0 | BLOCKED(mode_requires_manifest) | manifest **11 子案**（逐子案保留原 oracle）；本叶未跑子案 | `w6_shardlive/manifests/B04-F07.json` |
| **B04-F13** | decompose(SI-gated) | **BLOCKED** | 0 | BLOCKED | **si_bridge_not_provisioned**（6 scenario 需 SI 桥≠8770） | `w6_shardlive/manifests/B04-F13.json` |
| **B04-F16** | delegate | **—（plan）** | 0 | BLOCKED(mode_requires_manifest) | d4b_live 经 relay（本叶未跑）；heavy regress = channel A | `w6_shardlive/manifests/B04-F16.json` |

### 3.2 3 条新探针

| case | 阶段 | 产品六值 | wall(s) | 适配器 | 归因 | 证据 |
|---|---|---|---:|---|---|---|
| **B05-E12** | live | **UNDECIDABLE** | 42.6 | FAIL | `observation_not_established: nonce not in kernel`；UI route/textarea/madoka 均 true，但活动会话 **「未绑定模型」→ 发送被阻** | `w6_shardlive/edge/E12/probe_result.json` |
| **B05-E13** | live | **UNDECIDABLE** | 42.4 | FAIL | 同上注入未建立；账本可读（U1 10930 行 / submission 3411 行） | `w6_shardlive/edge/E13/probe_result.json` |
| **B05-E15** | disposition | **UNDECIDABLE** | 0.5 | FAIL | `checklist_incomplete`（空证据目录）；**设计中恒 UNDECIDABLE** | `w6_shardlive/edge/E15/probe_result.json` |

> **selfcheck-only（先跑）**：E12/E13/E15 纯函数 RED/GREEN 经 F40 → **3/3 pair_ok PASS**（`w6_shardlive/adapter_selfcheck/summary.json`）。

---

## 四、器械修复（D-T2；不改 oracle）+ 红先证

| # | 缺陷 | 修法 | 证据（失败→修复） |
|---|---|---|---|
| D-T2-01 | `_f20_patch` `KeyError 'instance_dir'`（`R._ctx` 无此键） | 从 `cherry_db` 反推 instance_dir | `B04-F02_single`（首次 KeyError）→ `_r4` |
| D-T2-02 | `_run_bounded` 用 StringIO，探针 `stdout.reconfigure` 崩 | 改用 `R._Tee`（可 reconfigure） | `B04-F02_single_r2` |
| D-T2-03 | F20 探针连 baseline CDP 9333（`pw_lib.ENDPOINT`/prewarm 默认） | 重绑 `pw_lib.ENDPOINT`+prewarm→9380 | `B04-F02_single_r4`（connected 9380 / picked 5220） |
| D-T2-04 | E12/E13 `LIVE_WINDOW` off-by-one → `ModuleNotFoundError live_ports` | `..`×3 → `..`×2 | `B05-E12_live`（首次）→ `_r2` |
| D-T2-05 | D10 state 含 `set`（`db_gov_child_ids`）→ 非 JSON 序列化 | `_jsonable()` 强转 set/tuple | `B03-D10_act`（首次）→ `_r2` |
| D-T2-06 | D10 `{ev}` 占位未填 → `FileNotFoundError` | `_subs_for_case` 补 `ctx['ev']` | `B03-D10_settle`（首次）→ `_r2` |
| D-T4-01 | E06 观测静默 60s → 适配器 30s `STALL` | 重跑 `--stall-s 90`（不改 oracle） | `B05-E06_single`（STALL）→ `_r2`（自然 60.5s） |

**红先证**：3 探针 selfcheck-only pair_ok 已过；F12 为 chain 内 counterfactual；F01–F05 / E12/E13 live 在 oracle 前即中止（fixture）→ 记 UNDECIDABLE，不判绿。**全程未放宽任何 oracle。**

---

## 五、重新派生计数（65 路径 / 136 点）

> 基线 = `b2_run_20261108_brief.md §5.1`（权威重派生；**不沿用** chains 里陈旧的 `path_status.six_value`）。本叶 deltas 见下；脚本 `w6_shardlive/recompute_counts_v2.py`，输出 `counts_recompute.json`。**基线派生复算 = b2_run 的 73/19/44 与 53/31/52（`derived_matches_expected=true`）。**

### 5.1 路径 65（before → after）

| 六值 | before | after |
|---|---:|---:|
| PASS | 32 | **32** |
| FAIL | 0 | **1** |
| UNDECIDABLE | 7 | **16** |
| BLOCKED | 24 | **14** |
| —（待执行，不计 verdict） | 2 | **2** |
| TIMEOUT / STALL | 0 / 0 | **0 / 0** |
| 合计 | 65 | 65 |

**Deltas**：`B04-F12` BLOCKED→PASS；`B03-D10` PASS→FAIL；`B04-F01..F06`（6）BLOCKED→UNDECIDABLE；`B05-E12/E13/E15`（3）BLOCKED→UNDECIDABLE。**F07/F13/F16 维持 BLOCKED（decompose/delegate/SI-gated）。**

### 5.2 点 136（派生）

| 规则 | PASS | FAIL | UNDECIDABLE | BLOCKED |
|---|---:|---:|---:|---:|
| **覆盖口径**（任一映射路径 PASS 且无 FAIL） before | 73 | 0 | 19 | 44 |
| **覆盖口径** after | **71** | **2** | **28** | **35** |
| **严格口径**（全部映射路径 PASS，否则取最差） before | 53 | 0 | 31 | 52 |
| **严格口径** after | **51** | **2** | **43** | **40** |

- 覆盖 PASS **-2**：D10 的映射点因 FAIL 由 PASS 落 FAIL（按「任一 FAIL 即非 PASS」）。
- 10 条 BLOCKED→UNDECIDABLE 使部分点由 BLOCKED 转 UNDECIDABLE（覆盖口径 BLOCKED 44→35，UND 19→28）。
- **不宣称 136 PASS**；`mapping_verified` 仍 **false**；本表为派生视图，**未覆写权威 chains**。

---

## 六、本轮消除项

| 项 | 之前 | 本轮 | 依据 |
|---|---|---|---|
| **B04-F12** | BLOCKED（长窗） | **PASS** | chain counterfactual all_red + 结构解析；原 oracle 未改 |
| —（净消除 1 项；其余为 BLOCKED→UNDECIDABLE 的真实化，非消除） | | | |

> 净变化：PASS 32→32（+1 F12，−1 D10 FAIL）；FAIL 0→1（D10）；UNDECIDABLE 7→16；BLOCKED 24→14。

---

## 七、残余与设计分叉（不自行裁）

### 7.1 本叶新增/确认的障碍（owner + 消除尝试）

| # | 项 | 性质 | 消除尝试 | owner | 最小下一步 |
|---|---|---|---|---|---|
| X1 | dev-47 **活动会话「未绑定模型」**（agent `model=''`；E12/E13 发送被阻） | D-T3 fixture | 只读查 DOM/localStorage + agents.db（`_inspect_*`） | GB-LIVE lead | 实例模型绑定 / 经真实 UI 选模型；preflight 增「实例 agent 模型」检查 |
| X2 | `onboarding-completed` key 恒 null，`prepare()` 硬拦截（UI 实际可用） | D-T5 stale fixture | 同上（UI 3 textarea、按钮、会话正常） | GB-B lead | 更新 `pw_e2lib.prepare` 口径（app 不再写该 key） |
| X3 | **D10 oracle FAIL**（LIVE1/LIVE3 false，LIVE2 true） | 产品红候选 + D-T4 | 有界 80s 轮询；agent 仍在 reasoning | GB-B lead / f39-f27 | 复核是否窗口截断；若确认 → 产品缺陷（delegation DOM/DB 子），非本叶改 |
| X4 | observation shard 键名 `B05-E06` vs brief 的 `B04-F06` | D-T2 命名 | 已记录（未改 CASES，避免碰撞） | GB-B lead | 统一 case-id |
| X5 | `B04-F07` 11 子案 / `B04-F16` d4b_live 未跑 | 未执行（不计 verdict） | manifest 已生成 | GB-B lead | 按 manifest 逐子案经 F40 |
| X6 | `B04-F13` 需 SI 桥 | BLOCKED | manifest 已列 si_bridge_not_provisioned | GB-RT/协同 | 配给 SI 私面（≠8770） |
| X7 | D10 无内建红先证 | D-T1 | 登记 | GB-B lead | 补红先证后再采信 FAIL |

### 7.2 设计分叉候选（未修，不自行裁）

- **X1/X2 需要写实例 DB 或改共享 `pw_e2lib`** → 超出本叶写面，按纪律**停点登记**，不自行裁。
- **X3 D10 是否产品红**：需 lead 复核窗口/产品定位；本叶只报真 oracle 结果 + D-T4 caveat。
- D11 aggregate oracle / E05 stale baseline-port oracle（f24_shard_static 已登记）**本轮未动**。

---

## 八、资源 / 清理 / 完整性

- **共享面（前后 owner 不变）**：核 4096 = **29888→29888**；桥 8770 = **24132→24132**；人类 Cherry 23333 = **16492→16492**（只读 attach，未启停/替换）。
- **清理**：`taskkill /PID 38448 /T /F`（本叶 launcher 树；vite 19116 / electron 33764 及子进程）→ 5220/9380/23380 **全 FREE**；未按名/端口模糊杀。
- **资源**：avail 12341 → 13942MB；适配器/子进程未触发 `BLOCKED(resource)`（RSS<1024）。
- **墙**：单案最大 **82.595s**（D10 settle）≤120s；whole≤300s；E06 一次 STALL（D-T4 已用 stall=90 消解）；**无 P0**；**未用 700s**。
- **未写面**：repo `.anchors` F23_* = 0；legacy `.trae` 写入 = 0；`public/**`/产品码/共享面未动。
- **环境漂移**：共享核 pid 29888（沿用 W6-G1k 后的现状；本叶未重启）。源 `runtime_ports_dev-47.json` 由本实例重写为 pid 33764。

---

## 九、三段交接

- **(1) 工程过程**：读四锚+输入 → offset 47 领用/launch(38448)/preflight 14/14 → selfcheck-only 3/3 → F12 PASS → E06 UNDECIDABLE（含一次 STALL→stall=90）→ F02 暴露并修 3 项 D-T2 → F01/F03/F04/F05 act+settle（fixture UNDECIDABLE）→ D10 修 2 项 D-T2 后得 FAIL → E12/E13/E15 live（UNDECIDABLE）→ F07/F13/F16 manifest → 派生 65/136（基线校验 true）→ 精确清理/完整性。
- **(2) 交接状态**：**11 shard + 3 探针均有真实六值/明确处置**；路径 PASS 32 / FAIL 1 / UND 16 / BLOCKED 14 / — 2；点覆盖 PASS 71 / 严格 PASS 51（不宣称 136）。**B2 / GB1 / 136 未闭合。**
- **(3) 最终结果**：真实消除 **B04-F12 → PASS** 1 项；D10 → **FAIL（真 oracle，带 D-T4 caveat）**；6 项 D-T2 器械修复（不改 oracle）；**2 项 fixture 障碍（模型未绑定 / onboarding key 漂移）导致 6 个 agent-turn 案 + 2 探针 UNDECIDABLE**，已逐条登记 owner 与消除尝试；无伪造 PASS。

---

## 十、状态声明

**B2 / GB1 / 136 / 基线可信 —— 均未闭合。** 本叶未把任何 `FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；D10 的 FAIL 是原 oracle 的真实结果（LIVE1/LIVE3=false），但带 D-T4（有界窗截断）caveat，是否产品红须 lead 复核；F01–F05 / E12/E13 的 UNDECIDABLE 由实例 fixture（模型未绑定 + onboarding key 漂移）造成，**不是产品红**。共享核 4096 / 桥 8770 / 人类 Cherry 23333 全程只读、owner 不变。
