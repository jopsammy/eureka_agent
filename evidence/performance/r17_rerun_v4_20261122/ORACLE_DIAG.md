# R17-RERUN-V4 · 叶 ORACLE — root DOM oracle 取证与修复

> 属性：**通道 B 取证（MDLT 前置诊断）+ 判据修复 + 红先证**。本文件**不宣称产品闭合**，不下产品红/绿结论。
> 写面：`test_reports/r17_rerun_v4_20261122/**` 与 `test_reports/r17/_harness/{probe_r17.py,stop_pilot_r17.py}`。
> 实例：dev-70 自有栈（vite 5243 / cdp 9403 / api 23403 / bridge 8781 / kernel 23342），共享核 23336 / 桥 8770 / Cherry 23333 / dev-77 全程未触碰。

机器可读汇总：`test_reports/r17_rerun_v4_20261122/oracle_diag.json`（同内容 `runs/ORACLE_DIAG/oracle_diag.json`）。
逐次原始证据：`runs/ORACLE_DIAG/<case>_<utc>/<case>/run/<case>.oracle_diag.json`（全部经 F40 适配器 `--mdlt-gate hard` + `r17add_ui_normal_stop.md` 执行）。

---

## 1. 取证方法（先布探针，再判定）

- 探针：`_harness/oracle_diag_v4.py`（**只读**；唯一状态改变 = 被测行为本身，即真实指针 pause）。
- 判据与阈值**未在取证阶段动过**：用独立的诊断 observer（`window.__f02v4`）记录**全树**每个 `data-cluster-node` / `data-cluster-render-node` / `data-cluster-label` 元素的 9 个终态相关属性；
  采样点 = pause 后 **+0.2 / +0.5 / +1 / +2 / +4 / +8 / +12s**；同时记录属性变更日志（含 `removed` / `added`）与 `window.__f02.flips` 的 id 对齐情况。
- 真实指针校验（每次）：`trusted_n=2`、`hit.inAnchor=true`、`dom_click_used=false`、`pointer_mode=real`。
- 第二证据源：kernel `session.terminal` / `kernel_map_status`（**仅作对照，绝不当 t_ui**）。
- 样本设计：**6 次真实指针 pause** = 3 × `root_only`（root 自身流式跑 `ping -n 25`，无子节点）+ 3 × `tree4`（与 KPI 同族的 13-session 树，**门条件 = 树上 ≥10 个 `data-cluster-node` 且 pause 可用**）。
  另加 1 次对照（`tree4` prompt 但在子节点出现前就 pause，树上仅 1 节点），用于区分「pause 本身」与「pause 时树的状态」。
- 代码级墙：诊断脚本内 `deadline=100s` + 4s 心跳（适配器 stall=30s/案=120s）；每例 `avail≥6144MB`、RSS < 1GB。

> 注：诊断样本的 kernel→cherry 映射在 bind 时刻为 `null`，因此 `terminal_count=0` 是**构造性**结果（本探针不在 gate 轮询里惰性补映射）；这不影响 DOM 证据，也不被当作产品结论。

---

## 2. 逐次属性差异表（6 KPI 样本 + 1 对照）

`root_flip_ms_after_stop` = 诊断 observer 在**属性变更瞬间**记录的时间 − trusted `pointerdown` 时间。

| # | case | mode | 树上节点(pause→结束) | 点击后新增节点 | trusted/命中 | install→stop | root 终态出现 | 触发属性 (basis) | flip 时刻 |
|---|------|------|----------------------|----------------|--------------|--------------|---------------|------------------|-----------|
| R1 | OD-01 | root_only | 1→1 | 0 | 2 / true | 191.9 ms | **是** | `state=cancelled` (+`terminated=true`) | +222.2 ms |
| R2 | OD-184557-01 | root_only | 1→1 | 0 | 2 / true | 187.8 ms | **是** | `state=cancelled` | +768.5 ms |
| R3 | OD-184755-01 | root_only | 1→1 | 0 | 2 / true | 192.0 ms | **是** | `state=cancelled` | +774.8 ms |
| T1 | OD-01 | tree4 | **12→13** | **1** | 2 / true | 35 893.7 ms | **否** | —（root 始终 `running`） | — |
| T2 | OD-184557-02 | tree4 | **10→12** | **2** | 2 / true | 28 988.1 ms | **否** | —（root 始终 `running`） | — |
| T3 | OD-184755-02 | tree4 | 11→11 | 0 | 2 / true | 32 061.2 ms | **是** | `state=cancelled`（activity=`waiting_children`） | +1 073.7 ms |
| C1 | OD-01 | tree4（1 节点，对照） | 1→1 | 0 | 2 / true | 173.2 ms | **是** | `state=cancelled`（activity=`terminal`） | +873.0 ms |

### 2.1 属性维度上的实际差异（全样本一致）

| 属性 | flip 样本 | no-flip 样本 | 说明 |
|---|---|---|---|
| `data-cluster-terminated` | `false` → `true` | 恒 `false` | 由 failed/cancelled 推导（`clusterTree.ts:185`） |
| `data-cluster-state` / `data-state` | `running` → `cancelled` | 恒 `running` | 唯一必要且充分的终态载体 |
| `data-node-activity` | `running` → `terminal` 或 `waiting_children` | 恒 `running` | **只伴随** state 变化，单独不产生新 flip |
| `data-cluster-node-terminal`（label chrome） | 全程 `null` | 全程 `null` | store-first 终态事实在本场景**未写入** |
| `data-terminal-record` / `data-frame-id` | 不出现 | 不出现 | 回执抽屉未打开 |
| `data-run-id` | flip 后消失或保留 | 恒存在（T1 在 +0.2s 已是新 run `…:1`；T2 在 +4s 变成 `…:2`） | no-flip 样本 root **run 仍在跑** |
| id 对齐 | `bind_cherry == dom_root == data-cluster-node` | 同左 | 全部 `same=true` |

**全树观察**：flip 样本里 root 翻 `cancelled` 的同时，子树里部分子节点也翻 `cancelled`（T1/T3 各 1 个）；`succeeded` 子节点只翻 `completed`（**未**被旧的 `data-cluster-state` 判据误判为终态）。

---

## 3. 根因归因（每项先标 candidate，再用证据区分）

| candidate | 结论 | 区分证据 |
|---|---|---|
| selector 错 | **排除** | 9/9 采样 `root_id_used == dom_root == bind_cherry`，且 root 元素属性值等于 cherry id |
| 属性名漏（`attributeFilter` 缺 `data-node-activity` / `data-cluster-node-terminal`） | **排除为本次漏检原因**；仍按证据补齐 | 所有真实 flip 都已在旧 filter 覆盖的 `data-cluster-state` 上发生；补入的两个属性在本场景**只伴随** state 变化，未单独产生 flip（不补也不会漏，补了也**不会**把 `completed` 当终态） |
| 终态是 `succeeded`（→`terminated=false`） | **排除** | no-flip 样本 root 在 +12s 内**从未**进入 `succeeded`，一直 `running` |
| observer 安装晚 | **排除** | 每个样本 `install→stop > 0`（最小 173.2ms）；flip 在属性变更瞬间被记录；no-flip 样本 +12s 内也无任何后续终态 |
| id 不匹配（root_cherry vs `data-cluster-node`） | **排除** | 全部 `same=true`；label chrome 用 `data-cluster-label=<同一 id>` |
| **root 无 terminal fact（stop 未真正终止 root run）** | **确认为 no-flip 的成因** | 见 §3.1 |

### 3.1 确认项：no-flip = root 上不存在终态事实（两种子形态）

**子形态 A — stop 未终止 root run（诊断样本 T1/T2）**

- T1：点击后树上**新增 1 个节点**（`session_…304665`），root `data-run-id` 在 +0.2s 即为新 run `…302586:1`；root 12s 内恒 `running`。
- T2：点击后树上**新增 2 个节点**（`…448039`、`…453137`），root 在 +4s 变为 `…444813:2`（第二次 run）；root 12s 内恒 `running`。
- 对照：**新增节点 ⇔ no-flip（2/2）**，**无新增节点 ⇔ flip（5/5）**。

**子形态 B — run 已结束但渲染投影未更新（5 样本 smoke 的 4 个失败样本）**

`runs/ORACLE_SMOKE/ORACLE_SMOKE.md` §3：4/4 失败样本 `data-run-id` 消失（或保持）且 **无新增节点**、kernel `session.terminal=1 reason=interrupted`，
但 root 的 `data-cluster-state` / `data-node-activity` 在 +12s 仍是 `running`。即 **run 终止了、DOM 状态没跟上**。

两种子形态的共同结论：**root 节点上没有可观测的终态事实**，因此
- 不是 DOM oracle 的选择器/属性/id 缺陷（§3 逐项排除）；
- 不能用 kernel terminal / `t_main` 冒充 `t_ui`，也不能把 `succeeded`/`completed` 当 flip；
- 只能 `UNDECIDABLE(root_dom_no_flip)`（reason 保留冻结值 `no_terminal_dom_flip_observed`，另加 `root_dom_no_flip=true`）。
最终归因（stop 语义侧 vs 渲染投影侧）**未闭合**，登记为未闭合项 §6-1。

---

## 4. oracle 修复（按证据；file:line）

`test_reports/r17/_harness/probe_r17.py`

| 位置 | 改动 |
|---|---|
| `:1214-1240` | 新增**唯一判据源** `FLIP_POLICY` + `_flip_js()`：`state∈{cancelled,failed} ‖ terminated=='true' ‖ activity=='terminal' ‖ node_terminal∈{cancelled,failed}`；`succeeded`/`completed`/`waiting_children`/`running` **明确不 flips**（`never_terminal` 表明示） |
| `:1241` / `:1244-1260` | `FLIP_JS`（编译产物，observer 实际执行） + `flip_py()`（离线 twin，同一优先级顺序） |
| `:1262-1281` | `OBS_MULTI` 改用 `FLIP(...)`；**同时查** node 与 `data-cluster-label` chrome（`data-cluster-node-terminal` 的真实承载元素）；`attributeFilter` 补 `data-node-activity` / `data-cluster-node-terminal` / `data-cluster-label` / `data-run-id`；每 id 记录 `flip_basis` / `flip_state` / `flip_activity` / `flip_term` / `flip_node_terminal` 与 `installedAt` |
| `:1282` | `READ_MULTI` 暴露上述字段 |
| `:1343-…` | `OBS_MULTI_SYNTH` 同源同判据（H-A 合成桶不再有第二套判据） |
| `:1181-1200` | 新增只读 `_R17_ROOT_DOM_TRAIL` / `root_dom_trail_js(cid)`（root + label 的 state/terminated/activity/node_terminal/run-id/节点数） |

`test_reports/r17/_harness/stop_pilot_r17.py`

| 位置 | 改动 |
|---|---|
| `:850-858` | pause 前读 `root_dom_at_pause` |
| `:886-912` | 新增 `t_ui_basis` / `root_dom_state_at_flip` / `root_dom_activity_at_flip` / `root_dom_terminated_at_flip` / `root_dom_node_terminal_at_flip` / `observer_installed_at` / `observer_install_to_stop_ms` / `root_dom_at_end` / `root_dom_no_flip` / `root_flip_policy` |
| `:945-957` | **pre-stop 守卫**：`t_ui < t_stop` → `UNDECIDABLE(pre_stop_terminal_state)`（防止陈旧终态产出负 `D_total` 仍通过 valid）；`t_ui is None` → 保留冻结 reason `no_terminal_dom_flip_observed` 供 invalid 分类器使用，另加 `root_dom_no_flip=True` 显式标记 + root DOM 证据 |

**未改**：valid 判据字段、阈值、`v4_common.classify_invalid` 的 reason 映射、`timing_decomp_r17.py` 的 `first_nonroot`（继续只作**非 KPI**对照，不作 root t_ui）。

---

## 5. 红先证（离线，两跑制）

脚本 `_harness/redfirst_oracle_v4.py` → `_harness/redfirst_oracle_v4.json`。
同一批 fixture 由**真实 JS**（node 经 Python subprocess 执行 `FLIP_JS`）与 Python twin 各评一次，逐例比对（防双源漂移）；并断言 `FLIP_JS` 确实嵌在 observer 里、observer 含新增属性名。

| 类别 | 用例 | 观测 |
|---|---|---|
| GREEN | `state=cancelled` / `state=failed` / `terminated=true`(state=succeeded) / `activity=terminal`(state=running) / `node_terminal=cancelled`(state=running) / root 实况 `cancelled+waiting_children` | 6/6 命中，basis 与期望逐字一致 |
| RED（反事实） | 全 `running` / `succeeded+completed` / `running+waiting_children` / 空属性 / `unknown` / 空 `node_terminal` | 6/6 反事实断言 `assert flip is not None` **如期抛 AssertionError**，且同例 GREEN 侧确为 `None` |

结果：`green_n=6 green_fail_n=0 red_n=6 red_fail_n=0 all_ok=true drift=[]`（`wall_s≈0.10`）。
结构化校验：`_harness/oracle_struct_check_v4.json`（`node --check` rc=0、`FLIP_JS` 已嵌入、新属性名在 filter 内、`stop_pilot` AST ok）。
——无标定依据的新窗口常量：**未引入**（采样窗口与 pause 等待上限沿用既有 12s 观察窗，未改阈值）。

---

## 6. 未闭合项（明确列出，不掩盖）

1. **no-flip 的最终归因未闭合**：已排除 DOM oracle 缺陷（§3）；两个子形态 =「stop-all 未终止 root run（T1/T2，树在点击后仍增长）」与「run 已终止但 root 渲染投影未更新（smoke 4/4，run-id 消失 + kernel terminal=1 interrupted + state 仍 running）」。需栈侧/产品侧联查；本叶无权改产品代码，未下产品结论。
2. **kernel 第二证据源在诊断样本中缺失**：诊断探针只在 bind 时刻解析 kernel 映射（结果为 `null`），故 `terminal_count=0`；5 样本 smoke 走 `stop_pilot` 的 gate 惰性解析路径，`terminal_count=1`（见 `runs/ORACLE_SMOKE/ORACLE_SMOKE.md`）。
3. **`data-cluster-node-terminal` / `data-terminal-record` 在本场景全程为空**：说明 store-first 终态事实未写入 root；是否属产品侧缺口未判（只登记）。
4. **`first_nonroot` 对照**未改、未纳入 KPI（维持既有纪律）。
5. **smoke 结果 1/5**（真实指针样本）：不符 ≥3/5，失败分析见 `runs/ORACLE_SMOKE/ORACLE_SMOKE.md` §3；未重试凑数。

---

## 7. 复算命令

```powershell
# 读取证据汇总（只读）
python -c "import json,io;print(json.load(io.open(r'test_reports/r17_rerun_v4_20261122/oracle_diag.json',encoding='utf-8'))['attribute_difference_table'])"

# 重新聚合逐次证据
python test_reports/r17_rerun_v4_20261122/_harness/oracle_aggregate_v4.py

# 红先证（离线）
python test_reports/r17_rerun_v4_20261122/_harness/redfirst_oracle_v4.py
python test_reports/r17_rerun_v4_20261122/_harness/oracle_struct_check_v4.py
```
