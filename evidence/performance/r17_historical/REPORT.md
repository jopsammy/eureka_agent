# R17-HISTORICAL · R13 历史 child-stop 流程恢复与历史真实数据

- 时间：2026-11-21（实例 dev-77，offset 77）
- 角色：R17-HISTORICAL 新中层（独立；人类直接派发）
- 纪律召回：G0/lelouch（中层，不自闭合）；mdlt-machinery（P0–P3 · recipe_id/version · 四值 · run-scoped）；popper-sword → popper-sword-coding（先布探针后判定 · 红归因锚三件套）；TSL/cross-branch-coordination（只读观测，无跨线写面争用）
- 结论一句话：**代码级四步流程齐备（PASS）；本次活测因隔离核 agent lease 约 30s 到期（root `lease_expired`）在树 gate 前变 idle，未进入四步（BLOCKED）；历史 child-stop 真实数据 n=4，D_total p50=440.9ms、p95=539.7ms，<300ms 未达成（差距约 +141ms @ p50）；n≥21 未达；正式 MDLT 因 recipe 未注册 BLOCKED。**

---

## 0. 结论速览（四值）

| 维度 | 四值 | 依据 |
|---|---|---|
| 步骤1 代码级四步流程（节点点击→terminate→modal→confirm） | **PASS** | `stop_pilot_r17.py:619-621 / :630-633 / :635-643 / :644-648` |
| 步骤2 本次活测 1 样本是否跑到四步 | **BLOCKED**（未进入被测路径；记录器自报 `UNDECIDABLE`） | `hist-smoke-001`：`gate.reached=false`、`inner_reason=invalid(root_idle_before_gate)` |
| 历史 child-stop 流程是否已活跑成功 | **PASS**（4 个 PASS + 7 个 confirm.ok） | §3 全量扫描 |
| n≥21 valid | **BLOCKED**（历史 n=4；本次新有效样本 0） | §3 |
| D_total p50/p95 | 工程观测值 **440.9 / 539.7 ms**（n=4） | §3 |
| <300ms | **未达成**（min 390.3ms > 300；0/4） | §3 |
| 正式 MDLT 证据 | **BLOCKED(recipe_unregistered)** | §4 |
| **GATE 总判** | **BLOCKED** | 综合 |

> 口径：`<300ms` 判定仅基于历史 child-stop 的 4 个 D_total 样本（工程证据，recipe 未注册 → 非正式 MDLT 证据）；不把 root-stop 的 1098.3ms 混入（不同臂）。

---

## 1. 步骤1：代码级四步流程核对（PASS）

文件：`test_reports/r17/_harness/stop_pilot_r17.py`（child-stop 分支）

| 步骤 | 位置 | 原文要点 |
|---|---|---|
| (a) 目标节点点击 | `:619-621` | `select the node first: the row action affordance renders on selection` → 命中 `data-cluster-node`/`data-cluster-render-node` 后 `e.click()` |
| (b) terminate 点击 | `:630-633` | `[data-cluster-action="terminate"][data-cluster-action-target="<id>"]` → `x.click()`，返回 `t_action` |
| (c) 确认弹窗等待 | `:635-643` | 循环 25 次读 `UI_STATE_JS`，`if modal.get("terminateModalOpen"): break`；未开 → `terminate_modal_not_open` |
| (d) confirm 点击 | `:644-648` | `P.CONFIRM` → `[data-terminate-confirm="true"]`；`confirm.ok` 后 `rec["t_stop"]=confirm.get("decide")` |

选择器定义链：`probe_r17.py:1223`（CONFIRM）、`f02deep_common_r17.py:678`（terminateModalOpen）。
child-stop 的 gate 判据：`stop_pilot_r17.py:480-483` → `root_busy and busy_n>=1 and node_count>=4`（远低于 root-stop KPI 臂的 node>=10）。

**注**：同文件 `:169-184` 五个 prompt builder 为 `R17 W13 SOURCE-RESTORED-STUB`（丢字面量）。但本次经 `timing_decomp_r17.py:72-73` 以 intact 的 `w16_v2_prompt.tree_prompt_longwindow_v2` 接入，未命中 stub；stub 属 prompt 构造层缺陷，不影响四步代码存在性。

---

## 2. 步骤2：本次活测 1 样本（BLOCKED）

- run：`20261121T080226Z_39240`；case `hist-smoke-001`；经 F40 适配器；`--mode child-stop`；`R17_V2=1` / `R17_TREE_PROMPT=longwindow`；offset 77。
- 前置：dev-77 健康（kernel 23349 / bridge 8788 `kernelChannel=up` / vite 5250 / cdp 9410 / api 23410），avail ≈ 10262MB（≥6144）。
- 注入：`inject.ok=true`（textarea 4204 字符发送后清空）；root 解析成功 `session_1795248147558_kkqhlhjhp`。
- 树生长：`busy_n` 峰值 3（t≈8–30s）；DOM `node_count` 仅 1→2→3；`max_label=1`。
- 中断：t≈31.0s root 转 idle，`root_idle_status={"status":"idle","reason":"lease_expired"}`；`gate.reached=false`，`node=3 < 4` → `inner_verdict=UNDECIDABLE`，`inner_reason=invalid(root_idle_before_gate)`。
- 时序：`t_click/t_main/t_ui/D_total` 均 null；`D_commit=285.8ms`（**非 D_total，不得挪用**）。
- F40：`rc=1 / status=FAIL / case_verdict=null` —— **过程/退出码态，非产品四值**；`mdlt_gate=off`。

**判定**：四步路径从未进入（无 terminate 点击、无 modal 确认、无 confirm 点击证据）。按 rules-MDLT「前置不满足、未进入被测路径」= **BLOCKED**；记录器自报 UNDECIDABLE，二者均非 PASS / 非产品 FAIL。

**直接根因（器械/基础设施）**：隔离核运行期 agent lease TTL ≈ 30000ms（`session/config.py:91/138` 默认 30000；`start_kernel_db77.py` 本应注入 `EUREKA_LEASE_TTL_MS=180000`，但该核于 15:52:22 重启后未带长租约）→ root 在 ~31s `lease_expired` → 树未长到 child-stop gate（node≥4）。

---

## 3. 步骤3：历史 child-stop 真实数据（全量扫描）

扫描面：`test_reports/r17`、`r17_clean3`、`r17_rerun`、`r17_rerun3`、`r17_historical`（跳过 userData/Cache/leveldb 等），`json.loads` 结构化；筛 `mode=child-stop`。

| 指标 | 值 |
|---|---|
| child-stop 样本总数 | 29 |
| `confirm.ok=true` | 7 |
| 产出 D_total（PASS） | **4** |
| 持久化 `terminateModalOpen=true` | 0（该分支不落 true 字段；`confirm.ok=true` 即反证 modal 门已过） |

4 个 PASS 样本（一手复核）：

| 文件（相对 `test_reports/`） | D_total | A_main | B_render | gate.node | confirm.ok |
|---|---|---|---|---|---|
| `r17/arms/instrument/child_c0d/timing_decomp.json` | 445.5 | 156.6 | 288.9 | 4 | true |
| `r17/arms/instrument/child_c2/timing_decomp.json` | 556.3 | 168.0 | 388.3 | 4 | true |
| `r17/paired/w3-a02-child/child_stop.json` | 436.2 | — | — | — | true |
| `r17/paired/w3-a07-child/child_stop.json` | 390.3 | — | — | — | true |

另有 3 个 `confirm.ok=true` 但 UNDECIDABLE（`child_c0b`、`child_c2b`：`t_main_missing`；`w3-e08`：`no_terminal_dom_flip`）——四步跑通 ≠ KPI 可判。

**KPI（n=4）**：
- D_total：min 390.3 / **p50 440.9** / **p95 539.7** / max 556.3 ms
- A_main（n=2）：156.6 / 168.0（p50 162.3）
- B_render（n=2）：288.9 / 388.3（p50 338.6，渲染段主导）
- D_commit / D_DOM：该批历史样本未落（null，不伪造 0）
- **<300ms：0/4（未达成；p50 差距 ≈ +140.9ms，min 差距 ≈ +90.3ms）**

**n≥21**：历史仅 4 个有效 D_total；29 个 child-stop 尝试中大量为 `root_idle_before_gate` / `root_not_resolved` / `t_main_missing`。**未达 21**。

---

## 4. recipe 与正式 MDLT

- `stop_pilot/timing_decomp` 的 D_total/stop 类配方 `r17_dtotal_*` **未注册**于 `.opencode/skills/mdlt-machinery/references/recipes.yaml`（仅 4 条：gov_skill_visibility / render_correctness_three_layer / eureka_toggle_live / parallel_pairing_full）。
- 结论：本次及历史 child-stop D_total 均为**工程证据**，**不构成正式注册配方 MDLT 证据**；`r17_clean3/GATE.json` 自述同口径 `BLOCKED(recipe_unregistered)`。

---

## 5. 与 root-stop 的分离

- 本报告**只**用 child-stop 口径。`r17_clean3` 记录的 `D_total=1098.3ms` 来自 **root-stop** 合法样本，**不混入**本 n=4。`root-stop`（输入栏 pause / stop-all）按任务要求不使用。
- C2：历史 4 个样本中 instrument 组 `child_c2`(C2)/`child_c0d`(C0 命名) 等按各自臂记录；本报告不据 C0/C2 拆分外推（样本过少），仅给合并 n=4。

---

## 6. 前置阻塞与解锁路径（gate package）

**本次新跑无法达到 n≥21 的直接阻塞**：隔离核 23349 的运行期 agent lease TTL≈30000ms → root 在树长到 gate 前 `lease_expired`。

解锁所需（**未执行**，属核生命周期动作，需人类授权）：
1. 以 `EUREKA_LEASE_TTL_MS=180000`（另有 `EUREKA_TASK_MAX_DEPTH=3` / `EUREKA_MAX_TOOL_ROUNDS=12` / `EUREKA_MAX_MODEL_CALLS=16`）**重启隔离核 23349**（`test_reports/r17_clean3/_harness/start_kernel_db77.py` 已具备该 env 模板；关键是其 15:52 重启后丢了长租约）。
2. 核恢复后，用 `timing_decomp_r17.py --mode child-stop` + intact v2 注入，按 ≤112s/案、≤300s/轮分批采样，目标 n≥21。
3. 若要正式 MDLT：先由 recipe 单写者注册 `r17_dtotal_child_stop` + manifest。

> 未在此重启隔离核：dev-77 为 R17-CLEAN3 借用的同一栈（OFFSET_REGISTRY「IN USE」），重启属跨 episode 的核生命周期动作，按纪律不单方执行；共享核 23336 / 桥 8770 / HSG 8779 / offset-59 全程未触碰。

---

## 7. 独立核验

- 执行叶（盲复算，只读）：`test_reports/r17_historical/independent_verify.md`
- task_id：`ses_e02dbb239ffehy2KvoGTuzNytg`
- 一致性：本次 rerun 未达四步 = 一致；「流程缺失/不可跑」= **不一致**（代码四步齐备且历史 4 次 PASS）；根因 lease_expired = 一致；stub 真实存在但非本次直因 = 部分一致。

---

## 8. 残差

1. **本次新有效样本 0**（hist-smoke-001 BLOCKED）；n≥21 依赖隔离核 lease 延长后重跑。
2. **n=4 < 21**：历史 child-stop KPI 不足，p50/p95 仅工程参考。
3. **D_commit / D_DOM 在该批历史样本缺失**（null，不伪造）；需重跑时补落。
4. **recipe 未注册**：正式 MDLT 证据需注册后重跑。
5. **lease_expired 本身**：可能涉及核 lease 配置/产品行为，建议另行立案；本次仅据其判「控制臂前置不成立」。
6. **modal 直接字段缺位**：`terminateModalOpen` 不落 true；当前以 `confirm.ok=true` 作间接证据；如需直接证据须补落字段。

---

## 9. 资源与清场

- avail 起始 ≈10262MB（≥6144）；探针 RSS ≈49MB（<1024）；单案 wall 47.65s（≤112s；≤300s 轮）。
- 无孤儿探针进程残留（适配器按自身 PID 树清理）；未重启共享核/桥；offset-59 未触碰。
- 写出面：仅 `test_reports/r17_historical/**` + 对 `test_reports/r17/{REPORT.md,GATE.json}` 的指针追加。
