# R17-A · W2 — 真实代表树与器械（叶交付报告）

> 叶：W2（真实代表树 + 器械）。拉起方 = R17-A group lead。
> 四锚：`.trae/specs/r17-dtotal-under-300/`（spec/topology/tasks/checklist）。
> 纪律：G0 → popper-sword → popper-sword-coding；先布探针后判定；红先证；四值。
> M4/TSL：本节点为单线 live 执行，跨线协同 **不适用**（未涉他支线资产/共享面重启）。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| 器械（r17 harness）成立 | **PASS** | `test_reports/r17/_harness/**` 就绪；`--start` readiness 8/8；preflight PASS |
| 真实代表树 ≥1 | **PASS** | `node_count=11`、`label_count=3`、双侧一致、器械自检 PASS（样本见 §2） |
| 树样本含 `t_ui`（D_total 可测） | **BLOCKED** | 产品硬约束导致「≥10 树」与「可终止 busy child」互斥（§4） |

**一句话**：真实代表树已用「新 root + 现场多级子代理」建成并双侧实证；但**同一树上无法取得 `t_ui` 样本**——根在建成 10 节点时已耗尽 `task` 工具轮次预算，且注入新提示会开新回合（渲染集切换），故终止样本为 `UNDECIDABLE`。**不写 PASS。**

---

## 1. 器械与实例（本轮冻结）

| 项 | 值 |
|---|---|
| offset | **70**（vite 5243 / cdp 9403 / api 23403 / api+1 23404） |
| 专用桥 | **8781** → kernel 23342 |
| 隔离核 | **23342**（per-arm kernel-data，truth DB 独立） |
| 实例 tag | `dev-70` |
| 证据根 | `test_reports/r17/**` |
| 共享面 | 23336 / 8770 / 23333 / 4096 **只读 attach，未启动/未重启** |

器械文件：`run_r17.py`（编排）、`probe_r17.py`（MDLT 探针）、`build_tree_r17.py`（树生成/校验）、`build_and_sample_r17.py`（建树→立即采样链）、`kernel_launcher_r17.py`、`launch_dev70_r17.py`、`provision_arm_r17.py`、`shared_infra_r17.py`、`c3_metrics_r17.py`、`r17_analysis.py`、`redfirst_r17.py`、`selftest_r17.py`。

---

## 2. 代表树样本（valid）

| 字段 | 值 |
|---|---|
| 样本文件 | `test_reports/r17/tree/w2_tree_sample.json` |
| 原始证据 | `test_reports/r17/tree/w2-tree-08/tree_result.json` + `tree/f40_w2-tree-08/**` |
| root | cherry `session_1795081058841_evyzzt6z8` / kernel `ses_3t3ljn6jyvdj2seuzqpvx6kd` |
| 树型 | root + **3 depth-1** + **7 depth-2**（含 1 个 child 生成 3 个 G），depth=2 |
| `node_count` | **11** |
| `label_count` | **3** |
| `layout_hash` | `85fa61c953c06ca7`（node ids 排序 + label 数，sha256 前 16） |
| 双侧实证 | `agents.db` 子树 11 行；kernel `/session` 命中同批 `agent_session_id`，matched=10/10（root 行当时 kernel 字段尚未回填），consistent=true |
| 器械自检 | injection(nonce∈root kernel)=true、dom(node>0)=true、process(pid alive+owner)=true → PASS |
| 红先证 | `tree_gate_ok` 反事实断言 `AssertionError` + 正向通过，pair_ok=true |

第二个 PASS 样本（同红旗）：`w2-tree-06`（node=10 / label=3），`w2-18`/`w2-20` 各产出 10 节点树（DB 双侧可查）。

---

## 3. 树真实性双侧证据（可复算）

```powershell
# agents.db 子树（root 递归）
python -c "import sqlite3;c=sqlite3.connect('file:test_reports/r17/arms/clean/userData/Data/agents.db?mode=ro',uri=True);print(list(c.execute(\"WITH RECURSIVE t(id,parent,kid) AS (SELECT id,parent_session_id,agent_session_id FROM sessions WHERE id='session_1795081058841_evyzzt6z8' UNION ALL SELECT s.id,s.parent_session_id,s.agent_session_id FROM sessions s JOIN t ON s.parent_session_id=t.id) SELECT id,parent,kid FROM t\")))"

# 隔离核会话
python -c "import urllib.request,json;print(len(json.load(urllib.request.urlopen('http://127.0.0.1:23342/session'))))"
```

结论：**树由该隔离核在 live 现场创建**（root `session.created` → 连续 `tool.call(name=task)` → 子会话 `session.created`），非 R16.6 fixture 投影。

---

## 4. 为何 `t_ui` 样本 BLOCKED（关键发现，全部有事件级证据）

| # | 约束/事实 | 证据 |
|---|---|---|
| **P-1** | **嵌套深度上限 = 2**（root→child→grandchild 允许；great-grandchild 被拒） | child 会话 `session.terminal reason=failed`，其汇报原文：「G1、G2 都因嵌套深度上限（上限为 2）…」 |
| **P-2** | **每会话 `task` 工具轮次有上限（约 3 次）** | root 连续 3 个 `tool.call` 后 `session.terminal error_code=TOOL_ROUND_LIMIT`（seq 15） |
| **P-3** | 由 P-1+P-2，单回合最大树 = **1 + 3 + 6 = 10**（恰为验收下限） | `w2-tree-06/08`、`w2-20` 实测 10–11 |
| **P-4** | 集群树按**回合**渲染；对既有 root 注入提示 = **新回合**，渲染集切换 | `[data-scene-btn="current"]`；gate 前 10 节点，注入后当前场景坍为 2 |
| **P-5** | `agents.db` 登记存在**批 flush 滞后（实测 ~60s）** | kernel 子会话 10:11:53 创建，agents.db 行 10:12:53 批量出现 |
| **P-6** | 既有 root 已达 P-2 上限 → 注入后**无法再委派新 child**（测量用的 busy child 生成失败） | `fresh_children_of` 55s 无 fresh busy child；root 已 `TOOL_ROUND_LIMIT` |

⇒ 「≥10 节点树」必须在**一个回合内**用尽 root 的 3 次 task 预算建成；此后 root **无剩余工具预算**再委派被测 child；若改用新回合，渲染集切换使 ≥10 的树不再是当前回合。二者互斥，`t_ui` 在本产品约束下不可得。

**这是给 lead 的闸门包（需人类/架构裁决，非 W2 可自行修）**，候选：
1. 放宽 `subagent_depth` / `task` 工具轮次上限（产品/核配置，属 BLOCKED 写面）；
2. 提供「对**既有（idle）节点**点击停止」的 KPI 路径（产品语义变更）；
3. 把 KPI 采样定义为「root 停止」而非「子节点停止」；
4. 接受 W3 在**新回合**内测（但该回合树 <10，违反 R17-7）。

---

## 5. W3 回放配方（命令级）

详见 `test_reports/r17/_harness/README.md` §4。最小序列：

```powershell
# 0) 领用 offset 70（append 登记）后：
python test_reports\r17\_harness\run_r17.py --claim
python test_reports\r17\_harness\run_r17.py --arm clean --provision
python test_reports\r17\_harness\run_r17.py --arm clean --start
# readiness/ownership/preflight = PASS

# 1) 建真实树（新 root + 现场多级子代理），F40 唯一入口
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\build_tree_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-tree `
  --script-arg --out-dir --script-arg test_reports/r17/tree/w3-tree `
  --case-timeout-s 115 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/tree/f40_w3-tree --json-out test_reports/r17/tree/f40_w3-tree/summary.json

# 2) 树校验：tree_result.json → verdict=PASS、node_count≥10、label_count>1、dual_side.consistent=true

# 3) 采样（会因 P-4/P-6 BLOCKED，见 §4）：
$env:F34_KERNEL_BACKEND='prokaryon'; $env:F34_KERNEL_BASE='http://127.0.0.1:23342'
$env:F34_KERNEL_DB='D:\eureka_agent\test_reports\r17\arms\clean\kernel-data\truth_eureka.db'
$env:R155F_AGENTS_DB='D:\eureka_agent\test_reports\r17\arms\clean\userData\Data\agents.db'
$env:R9_CDP_PORT='9403'; $env:R9_VITE_PORT='5243'
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\probe_r17.py `
  --script-arg --tier --script-arg single --script-arg --samples --script-arg 1 `
  --script-arg --out-subdir --script-arg w3-sample `
  --script-arg --root-mode --script-arg existing --script-arg --root-session-id --script-arg <root cherry> `
  --script-arg --cluster-fullscreen --script-arg on --script-arg --anchor-budget-s --script-arg 12 `
  --script-arg --observer --script-arg off `
  --case-timeout-s 118 --whole-timeout-s 120 --evidence-dir ... --json-out ...

# 4) 清理（按自起 PID 树）
python test_reports\r17\_harness\run_r17.py --arm clean --stop
```

**生成树的提示词要点**（`build_tree_r17.build_tree_prompt`）：root 顺序发 3 个 `task(general)`，每个子代理顺序发 2 个 `task(general)`= `ping -n 1` 叶子；**一次只发一个 tool call**（产品单轮只执行一个）；**不要嵌套第 3 层**（P-1）；**不要超过 3 次 task**（P-2）。

---

## 6. 时间墙 / 资源 / 清理

- 单案 ≤120s / 批 ≤300s / step ≤30s / stall ≤30s 全部代码级 + 适配器双层。
- 实测：建树典型 45–105s（含 P-5 登记滞后）；采样 6–60s（视失败类别）。
- 资源：avail ≥10.6GB；探针 RSS < 60MB；实例 ≤ 上限。
- 清理：仅 `taskkill /PID <自起> /T /F`；端口 5243/9403/23403/8781/23342 复核 FREE；共享面 owner 不变；`orphans=[]`。

---

## 7. 残差 / 风险

| # | 项 | 状态 |
|---|---|---|
| R-1 | 树规模受 P-1/P-2 限制，**上限恰好 10**，无余量；模型有时只发 2 个 child → 7–8 节点 | 需 ≥10 时多试（每轮上限 3 次 task） |
| R-2 | `agents.db` 批 flush ~60s → 建树观察需等满墙（95–105s） | W3 需按此预算 |
| R-3 | `t_ui` 结构性不可得（§4） | **BLOCKED，待裁决** |
| R-4 | 高会话数下 renderer CDP 会无响应（本轮曾出现，已重启自有实例恢复） | 建议每个测量窗口前 provision clean |
| R-5 | `w2-tree-08` 的 agents.db 已被后续 provision 清空；样本以 `tree_result.json` + `w2_tree_sample.json` 为准（含 db 行快照） | 已固化 |

---

## 8. 写面声明

- 只写 `test_reports/r17/**` 与 `test_reports/instances/OFFSET_REGISTRY.md`（claim/release 行）。
- 未改产品代码 / `public/**` / 核 / 桥 / 主进程 / `current-note.md`；未重启共享核/桥。
- G2 = N/A（执行线程；主线程 closeout）。

---

## 9. 续接（Lead 裁决：同回合中途停止 pilot）

- 新增器械：`test_reports/r17/_harness/stop_pilot_r17.py`（root-stop / child-stop 两臂）。
- 结论：`UNDECIDABLE`（未取得 `t_ui` 样本）；假设「≥10 ∧ root busy」机械可达 **1 次实证**（`stop-root-03`：10/3、busy_n=3），该次因器械 root 解析缺陷自检不成立；修复后 4 次 KPI 尝试未再命中 gate。
- 停止语义（UI 证据）：**根节点无 terminate**（root==主会话）⇒ root-stop 只能走输入栏 pause（stop-all）；child-stop 走集群 terminate 动作。
- 详情与 W3 配方：`test_reports/r17/tree/stop_pilot/STOP_PILOT_REPORT.md`。
