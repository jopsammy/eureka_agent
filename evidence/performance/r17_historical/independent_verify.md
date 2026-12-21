# R17-HISTORICAL 独立核验（执行叶 · 只读 · 不采信中层结论）

- 核验角色：执行叶（独立核验 / 盲复算）。边界：只读；不运行 live 测试；不改产品/脚本/证据文件；本文件为唯一写出物。
- 核验对象：R17-HISTORICAL 中层声称「R13 历史 child-stop 流程恢复」活测被阻。
- 召回（本节点记录）：lelouch=G0-zero-mask-meta-discipline-ritual（叶角色，不自闭合）；TSL=cross-branch-coordination（纯只读，无共享写面/无跨线协商）；M4-ringofamphoreus（未进入跨线主持节点）。
- 载入卡片：G0 / mdlt-machinery（P0–P3·recipe_id+version·四值·run-scoped）/ popper-sword → popper-sword-coding（先布探针后判定·红归因锚三件套）。
- 时间：2026-11-21（核验时刻）；被测 run：`20261121T080226Z_39240`。

---

## 0. 探针纠偏记录（必读，防污染结论）

首次用 `Select-String` 单行正则扫 `"confirm":{...ok:true}` 与 `"terminateModalOpen":true` 得 **零命中**。该候选**已撤回**——原因是探针缺陷：证据 JSON 为**多行 pretty-print**，`Select-String` **逐行匹配**，跨行对象永不命中。
改用 UTF-8 / `json.loads` 结构化遍历后，同一批样本中出现 **7 条 `confirm.ok=true`**（见 §3）。按 popper-sword Guardrail「探测模式不得产出结论」：首次零命中只作异常候选，不作结论。

---

## 1. 代码级四步流程核对（`stop_pilot_r17.py` child-stop 分支）

文件：`D:\eureka_agent\test_reports\r17\_harness\stop_pilot_r17.py`（761 行）

| 步骤 | 是否存在 | file:line | 关键原文 |
|---|---|---|---|
| (a) 目标节点点击（cluster node click） | **存在** | `stop_pilot_r17.py:619-621` | `# select the node first: the row action affordance renders on selection` → `document.querySelector('[data-cluster-node="%s"],[data-cluster-render-node="%s"]'); if(e)e.click();` |
| (b) terminate 动作点击 (`data-cluster-action="terminate"`) | **存在** | `stop_pilot_r17.py:630-633` | `document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="%s"]'); ... x.click(); return {ok:true,t_action:t}` |
| (c) 确认弹窗等待 (`terminateModalOpen`) | **存在** | `stop_pilot_r17.py:635-643` | `for _ in range(25): modal = await cdp.eval(L.UI_STATE_JS...) ; if modal.get("terminateModalOpen"): break`；未开则 `rec.update(verdict="UNDECIDABLE", reason="terminate_modal_not_open")`（`:641-643`） |
| (d) confirm 点击（`CONFIRM` / `data-terminate-confirm`） | **存在** | `stop_pilot_r17.py:644-648` | `confirm = await cdp.eval(P.CONFIRM, timeout=6)`；`if not (confirm or {}).get("ok"): ... reason="confirm_click_failed"`；`rec["t_stop"] = confirm.get("decide")`（`:649`） |

选择器/字段定义链（证明 (c)(d) 不是空名）：

- `CONFIRM` 定义：`probe_r17.py:1223` — `document.querySelector('[data-terminate-confirm="true"]') || document.querySelector('[data-terminate-entry="true"]')`；无按钮返回 `{ok:false,reason:'no_confirm'}`。
- `terminateModalOpen` 定义：`f02deep_common_r17.py:678`（`UI_STATE_JS` 起始于 `:633`）— `terminateModalOpen: !!modal`。
- child-stop 臂的 gate 判据：`stop_pilot_r17.py:480-483` — `want = bool(root_busy and busy_n >= 1 and (node_count or 0) >= 4)`，即 **node>=4**（非 KPI 臂的 >=10）。

**注意（非四步缺陷，但影响可复现）**：同文件 `:169-184` 五个 prompt builder 全为 `R17 W13 SOURCE-RESTORED-STUB`（`:170,178,180,182,184` 抛 `RuntimeError`）。四步分支本身完整；该 stub 属 prompt 构造层缺陷（见 §8 残差 1）。

---

## 2. 实跑证据核对（`hist-smoke-001`）

### 2.1 主证据：`...\measure\cases\hist-smoke-001\timing_decomp.json`

| 字段 | 原文/值 | 含义 |
|---|---|---|
| `mode` | `"child-stop"` | 确为 child-stop 臂 |
| `verdict` / `reason` | `"UNDECIDABLE"` / `"t_main_missing:t_click_missing"` | 外层判值 |
| `inner_verdict` / `inner_reason` | `"UNDECIDABLE"` / `"invalid(root_idle_before_gate)"` | 内层 stop_pilot 判值 |
| `kernel_session_count_at_gate` | `3` | 核侧会话数（第二证据源） |
| `gate` | `{"node_count": null, "label_count": null, "root_busy": false, "busy_n": null, "reached": false}` | **gate 未达** |
| `t_click` / `t_main` / `t_ui` | `null` / `null` / `null` | 四步时序全缺 |
| `inner.D_total` | `null` | D_total 未产生 |
| 顶层 `D_total` | **字段不存在**（`"D_total" in d == False`） | 无该指标 |
| `D_commit` | `285.8`（`commit_mark.valid=true`, `commit_seq=1`） | **仅为 D_commit，不得当 D_total** |
| `D_DOM` | `{"D_DOM": null, "null_reason": "t_ui_missing", "t_ui": null}` | DOM 段不可得 |
| `product_kpi.valid` | `false`；`t_ui_root=null` | 产品 KPI 无效 |
| `inner.polls` / `inner.gate_stable_polls` | `96` / `0` | 轮询 96 次，稳定窗口 0 |
| `inner.poll_trace_summary` | `max_node=3, max_label=1, max_busy_n=3, busy_polls=93, polls_with_node_ge_10=0, polls_with_label_ge_2=0` | 节点峰值 3 |
| `inner.root_idle_status` | `{"status": "idle", "reason": "lease_expired"}` | root 空闲原因 |
| `inner.last_poll` | `{"node_count":3,"label_count":1,"root_busy":false,"busy_n":0,"db_nodes":0}` | 收尾态 |
| `leases_at_gate` | `{"polls":39,"rows_n":0,"max_ttl_ms":null,"ttl_gt_30000":null,"samples":[]}` | 探针自身 lease 指标（与 root`lease_expired` 非同物，见 §8 残差 3） |
| `wall_actual_s` | `47.654` | 单案耗时 |

**四步是否真的发生？** **没有。** 判据链：`gate.reached=false` + `node_count=null` + 无 `child_stop_target` / 无 `confirm` / 无 `action` 字段 + `t_click/t_ui` 均 null + `inner_reason=invalid(root_idle_before_gate)`。代码 `:559-562` 在 gate 前 root 变 idle 即早返回，**未进入 `:595` 之后的 child-stop 四步块**。

补充：`inner.inject.ok=true`、`before.value_len=4204`、`inner.tree_prompt_style="longwindow"` —— 注入确实发生，但树未长到 4 节点。

### 2.2 F40 适配器 summary：`...\measure\cases\f40_hist-smoke-001\summary.json`

| 字段 | 值 | 判读 |
|---|---|---|
| `cases[0].status` / `exit_code` | `"FAIL"` / `1` | **进程返回码级** |
| `cases[0].reason` | `"nonzero_exit:1"` | 进程非零退出 |
| `cases[0].adapter_status` / `case_verdict` | `"FAIL"` / `null` | 适配器状态，**case_verdict 为空** |
| `mdlt_gate` / `manifest` | `"off"` / `null` | 未按正式 MDLT 闸门执行 |

**口径**：`adapter_status=FAIL` 是**过程态/退出码**，`case_verdict=null` —— 按 rules-MDLT「适配器不是 oracle，rc 不得当四值」，**不得**把该 FAIL 读成产品 FAIL。

---

## 3. 先例核对：历史 child-stop 是否曾活跑成功

扫描口径：`test_reports/r17` + `test_reports/r17_clean3`，UTF-8 `json.loads` 结构化遍历，排除 `userData/Cache/leveldb/blob_storage/GPUCache`；筛 `mode=="child-stop"`。

| 指标 | 结果 |
|---|---|
| child-stop 样本总数 | **28** |
| `confirm.ok == true` | **7** |
| 持久化字段 `terminateModalOpen == true` | **0**（stop_pilot 路径不落该字段，见下注） |
| 判值 `PASS` | **4** |

命中 `confirm.ok=true` 的样本（文件 + D_total / gate）：

| 文件（相对 `test_reports/`） | verdict | reason | gate.node | confirm.ok | D_total |
|---|---|---|---|---|---|
| `r17/arms/instrument/child_c0d/timing_decomp.json` | PASS | `timing_decomposed;sp_oracle_scope_defect(root)_target_terminal=1` | 4 | true | 445.5 |
| `r17/arms/instrument/child_c2/timing_decomp.json` | PASS | `timing_decomposed` | 4 | true | 556.3 |
| `r17/paired/w3-a02-child/child_stop.json` | PASS | `same_round_stop_measured` | — | true | 436.2 |
| `r17/paired/w3-a07-child/child_stop.json` | PASS | `same_round_stop_measured` | — | true | 390.3 |
| `r17/arms/instrument/child_c0b/timing_decomp.json` | UNDECIDABLE | `t_main_missing:no_main_terminal_timestamp_for_target` | 4 | true | — |
| `r17/arms/instrument/child_c2b/timing_decomp.json` | UNDECIDABLE | 同上 | 4 | true | — |
| `r17/paired/w3-e08-auxc0/aux_stop.json` | UNDECIDABLE | `no_terminal_dom_flip_observed` | — | true | — |

**结论：存在活跑成功证据。** 至少 4 个 child-stop 样本 `PASS` 且产出 `D_total`（390.3 / 436.2 / 445.5 / 556.3 ms）；7 个样本记录了 `confirm.ok=true`，其中 instrument 样本 `gate.node_count=4`，证明「节点点击→terminate→modal→confirm」四步链真实执行过。

**关于 `terminateModalOpen`**：无任何样本**持久化** `terminateModalOpen=true` 字段——这不是「modal 没开」，而是 stop_pilot 路径不落该字段（代码 `:635-643` 只在 modal 未开时早返回）。`confirm.ok=true` 成立即**反证** modal-open 门已通过（否则 `:641-643` 已早退，到不了 `:644`）。因此：断言「modal 曾打开」有间接证据；断言「modal 从未打开」无证据。

---

## 4. recipe 核对

- `D:\eureka_agent\test_reports\r17_clean3\GATE.json:9-12`：`recipe_id="r17_dtotal_root_stop"`, `version="1.0.0"`, `recipe_registry_status="UNREGISTERED (absent from .../recipes.yaml; only gov_skill_visibility / render_correctness_three_layer / eureka_toggle_live / parallel_pairing_full are registered)"`, `formal_evidence_status="BLOCKED(recipe_unregistered)"`。
- `D:\eureka_agent\.opencode\skills\mdlt-machinery\references\recipes.yaml:6-72`：注册项仅 4 条——`gov_skill_visibility`(:6)、`render_correctness_three_layer`(:23)、`eureka_toggle_live`(:41)、`parallel_pairing_full`(:56)。**无任何 `r17_dtotal_*` / `stop` 类 recipe**。

**结论：未注册。** 依 rules-MDLT §四「未知 recipe_id 一律拒绝 / 无法充当正式 MDLT 证据」，本次不构成正式注册配方证据；GATE.json 自述亦为 `BLOCKED(recipe_unregistered)`。

---

## 5. 根因核对：「root ~30s lease_expired 变 idle，DOM node 未达 child-stop gate(node>=4)」

**证据成立，且是直接原因。**

- 门限：`stop_pilot_r17.py:483` → child-stop gate = `root_busy and busy_n>=1 and node_count>=4`。
- 时序（`inner.poll_trace` 尾部）：
  - `t_s=30.0` `node=3 busy=true busy_n=1`
  - `t_s=30.7` `node=3 busy=true`
  - `t_s=31.0` `node=3 busy=false busy_n=0` ← root 转 idle
  - `t_s=32.0` `node=3 busy=false`
- 峰值：`inner.poll_trace_summary.max_node=3`、`max_busy_n=3`；`kernel_session_count_at_gate=3`（第二证据源一致 <4）。
- 早退：`stop_pilot_r17.py:559-562` → `root_idle_status={"status":"idle","reason":"lease_expired"}`，`verdict=UNDECIDABLE, reason=invalid(root_idle_before_gate)`。

**性质判定：器械 / 前置条件问题，不是产品 FAIL。** 被测四步路径从未进入（无 terminate 点击、无 modal、无 confirm），`node=3` 未达控制臂 gate；按 rules-MDLT，`BLOCKED`（前缀不满足、未进入被测路径）或记录器自报的 `UNDECIDABLE` 均合法，**但都不是产品红/绿**。
（旁注：`lease_expired` 本身可能是 kernel lease 配置/产品侧行为，值得另行立案观察；本次它只造成「控制臂前置不成立」，不足以判产品 FAIL。）

---

## 6. 独立四值判断（三列）

| 列 | 问题 | 独立四值 | 依据（可回链） |
|---|---|---|---|
| **(A)** | 代码级四步流程是否存在 | **PASS** | `stop_pilot_r17.py:619-621`(节点点击) / `:630-633`(terminate 点击) / `:635-643`(modal 等待) / `:644-648`(CONFIRM 点击)；选择器 `probe_r17.py:1223`、`f02deep_common_r17.py:678`。四步齐备且定义可解析。 |
| **(B)** | 活测是否跑到四步 | **BLOCKED**（未进入四步路径） | `hist-smoke-001/timing_decomp.json`：`gate.reached=false`、`node_count=null`、无 `child_stop_target`/`confirm`/`action`、`t_click=t_ui=inner.D_total=null`、`inner_reason=invalid(root_idle_before_gate)`。记录器自报 `UNDECIDABLE`；按 rules-MDLT「BLOCKED=前置/未进入被测路径」独立判 **BLOCKED**，两者均非 PASS，差异见 §7。 |
| **(C)** | n>=21 与 D_total 是否可判 | **BLOCKED**（不可判为产品结论） | n>=21：`r17_clean3/GATE.json:31` `"NOT MET -> BLOCKED(gate_hit_rate) : 1 valid / 15 attempted = 6.7%"`；本次 hist 有效样本 0。D_total：`GATE.json:32` 观察值 `1098.3ms` 明确 `n=1<21`、`NOT extrapolated to a product verdict`；hist `inner.D_total=null`（`D_commit=285.8` 非 D_total）。且 recipe 未注册（§4）→ 正式证据 BLOCKED。 |

---

## 7. 与「中层结论」一致性

| 中层结论点 | 本核验 | 判定 |
|---|---|---|
| 「R13 历史 child-stop 流程恢复」活测被阻 | 本次 `hist-smoke-001` 确实未达四步、未产出 D_total | **一致（仅限此次 rerun）** |
| 隐含「child-stop 四步流程缺失/不可跑」 | 代码四步齐备（A=PASS），历史 4 样本 PASS、7 样本 confirm.ok=true | **不一致** |
| 「blocking defect = instrument_prompt_literal_corrupt」（GATE.json:38-50） | stub 属实（`stop_pilot_r17.py:169-184`）；但 hist 实际经 `timing_decomp_r17.py:72-73` monkeypatch `w16_v2` 绕过，未命中 stub | **部分一致**：stub 真实存在，但不是本次 hist 的直接失败机制；且不影响四步代码存在性 |
| 原因「root 30s lease_expired 变 idle，node<4」 | 与 poll_trace / root_idle_status 完全吻合 | **一致** |

**总结**：在「本次 rerun 未达四步」上一致；在「流程是否缺失 / 是否曾成功」上**不一致**——流程存在且历史活跑成功过，本次失败是**树未长大 + root lease 化 idle** 的器械/前置问题。

---

## 8. 残差与矛盾（全部显式，不藏）

1. **stub 与实跑矛盾（已归因）**：`stop_pilot_r17.py` 五个 prompt builder 全 stub（`:169-184`），但 `hist` 证据 `tree_prompt_style="longwindow"` 且注入成功 4204 字符。归因：`timing_decomp_r17.py:72-73` 将 `SP.tree_prompt_longwindow = w16_v2_prompt.tree_prompt_longwindow_v2`（intact）后调用 `:269 SP.run(ns)`，故**未命中 stub**。推论：默认 `R17_TREE_PROMPT=sequential` 会命中 `:184` stub 直接 `RuntimeError`；只有 longwindow(+v2 补丁) 可达。此与 GATE.json「v1 long-window prompt 丢失」自述相容：**产物是 instrument 缺陷，不是 child-stop 代码缺失**。
2. **GATE.json 的 D_total 不可挪用**：`r17_clean3/GATE.json:62-82` 的 `D_total=1098.3ms` 来自 **root-stop** 合法样本 `cl3b-002-c2`（n=1），**非 child-stop**；本报告 §3 的 child-stop D_total（390–556ms）才是 child-stop 口径。两者不可混批。
3. **两个「lease」不同物**：`inner.root_idle_status.reason="lease_expired"` 来自核 `session.status` 事件（`stop_pilot_r17.py:157-166 root_last_status_reason`）；`leases_at_gate.rows_n=0` 是探针自身 lease 指标。不得以 `rows_n=0` 否定 `lease_expired`，反之亦然。
4. **F40 `adapter_status=FAIL` 非产品红**：`f40_hist-smoke-001/summary.json:54-59` 为 `nonzero_exit:1` + `case_verdict=null`，属过程态；且 `mdlt_gate="off"`、`manifest=null`，本身不构成正式证据。
5. **modal 字段缺位**：28 个 child-stop 样本中 **0** 个持久化 `terminateModalOpen=true`；`confirm.ok=true`（7 个）仅给出**间接** modal-open 证据。若需直接证据，须补落 `modal_open` 字段（当前 stop_pilot 分支 `:635-643` 只在未开时早退，不落 true）。
6. **先例样本判值并非全绿**：7 个 `confirm.ok=true` 中 3 个为 `UNDECIDABLE`（`t_main_missing` / `no_terminal_dom_flip`），说明「四步跑通」≠「KPI 可判」。本次核验只主张前者（B 列），不主张后者（C 列）。

---

## 9. 证据索引（绝对路径）

- 代码：`D:\eureka_agent\test_reports\r17\_harness\stop_pilot_r17.py`（:157-166, :169-184, :480-483, :548-562, :595-649）
- 选择器：`...\r17\_harness\probe_r17.py:1190,1223`；`...\r17\_harness\f02deep_common_r17.py:633,678`
- 实际执行脚本：`...\r17\_harness\timing_decomp_r17.py`（:58-73, :234, :269, :339-344, :387-392, :462, :471-472）
- 实跑：`D:\eureka_agent\test_reports\r17_historical\measure\cases\hist-smoke-001\timing_decomp.json`
- 适配器：`D:\eureka_agent\test_reports\r17_historical\measure\cases\f40_hist-smoke-001\summary.json`
- 先例：`...\r17\arms\instrument\child_c0d|child_c2|child_c0b|child_c2b\timing_decomp.json`；`...\r17\paired\w3-a02-child|w3-a07-child|w3-e08-auxc0\*.json`
- recipe：`D:\eureka_agent\test_reports\r17_clean3\GATE.json`；`D:\eureka_agent\.opencode\skills\mdlt-machinery\references\recipes.yaml`

---

**本文件为只读核验产物；不含任何产品判定授权，不替代人类裁决。**
