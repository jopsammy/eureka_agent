# R17-A · W2 续接 — 同回合中途停止 pilot（root-stop）报告

> 叶：W2。四锚：`.trae/specs/r17-dtotal-under-300/`。Lead 裁决：先试「同回合中途停止」。
> 纪律：G0（叶）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值。
> M4/TSL：单线执行 → **不适用**（未碰他支线/共享面）。
> 证据根：`test_reports/r17/tree/stop_pilot/**`。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| 假设「≥10 且 root busy 时中途停止」机械可达 | **是（1 次实证）** | `stop-root-03`：DOM `node_count=10 / label_count=3`、`root_busy=true`、`busy_n=3`（gate 命中） |
| 取得 1 个 `t_ui` valid 样本 | **UNDECIDABLE** | gate 命中那次因器械缺陷（root 解析错）自检不成立；修复后 4 次 KPI 尝试均未再命中 gate |
| 产品红/绿 | **不判** | 无有效样本；器械自检/观测未成立 → 不得报产品红/绿 |

**一句话**：假设在 live 上「差一步」被证实（一次 10/3/busy gate），但当前产品约束下该窗口极窄且模型产出不稳定；未取得 `t_ui` 样本，故 `UNDECIDABLE`。

---

## 1. 停止语义（UI 证据，先于测量）

| 语义 | 控件 | 证据 |
|---|---|---|
| **root-stop** | 输入栏 pause（`svg.lucide-circle-pause` → `abortAgentSession`，stop-all） | 集群根节点**无 terminate 动作**：`ROOT_TERM_JS` 查询 root 的 `[data-cluster-action="terminate"]` 计数；产品测试明示「根节点 = 主会话自身，无终止」（`R4CardJump.r4.test.tsx:243`） |
| **child-stop** | 集群节点 terminate 动作（`[data-cluster-action="terminate"]` → `terminateNode(id,'subtree')`）；消息区 `data-stop-child` 同源 | `AgentChat.tsx:969-995`（`terminateNode(... 'subtree')`） |

⇒ 若 KPI 的「点击停止」指**节点终止**，它只对子节点成立（root 不可终止）；root 级「停止」= 输入栏 pause（仅 root 流式时可点）。两条语义不同，须在 R17 判定口径中择一固定。

---

## 2. 尝试矩阵（每号独立，不 retry 同号）

| 号 | 模式 | 结果 | 关键观测 |
|---|---|---|---|
| root-01 | root-stop | `UNDECIDABLE invalid(root_idle_before_gate)` | DOM 8/3，root busy 至末；**D-T2**：kernel→cherry 映射歧义（重复行）→ db 查询 0 |
| root-02 | root-stop | 同上 | DOM 5/2；映射仍歧义 |
| **root-03** | root-stop | `UNDECIDABLE observer_not_established` | **gate 命中：DOM 10/3、root busy、busy_n=3**；但 `root_cherry` 被解析成游离行 → OBS hits=0（**D-T2**），未执行停止 |
| root-04 | root-stop | `invalid(root_idle_before_gate)` | DOM 9/3 后 root idle（差 1 个节点） |
| root-05 | root-stop | 同上 | 未成树（1 节点） |
| root-06 | root-stop | 适配器 `STALL` | 等待 UI 预热期间无 heartbeat（**D-T4**，已加心跳） |
| root-07 | root-stop | `invalid(root_idle_before_gate)` | DOM 8/3 |
| root-08 | root-stop | `UNDECIDABLE root_not_resolved` | DOM 根 12s 内未就绪 |
| child-01 | child-stop | `invalid(root_idle_before_gate)` | DOM 8/3 |
| child-02 | child-stop | `UNDECIDABLE child_terminate_affordance_missing` | 早触发（2 节点）+ 未先选中节点（**D-T2**，已修） |
| child-03 | child-stop | `invalid(root_idle_before_gate)` | 未成树（1 节点） |

**gate 命中率**：1 / 8 次可评估尝试（root-03）；该次为 pre-fix 器械期。

---

## 3. 器械缺陷与修复（测试侧，非产品红）

| # | 缺陷 | 归因 | 修复 |
|---|---|---|---|
| D-T2-a | kernel→cherry 映射在隔离核重建 root 时出现**重复行**，误选游离 cherry | agents.db 同 `agent_session_id` 多行；`kernel_to_cherry_map` 覆盖式取值 | 改以 **DOM depth-0 节点**为权威 root，agents.db 结构解析仅作兜底 |
| D-T2-b | 面板未随登记刷新，DOM 计数落后于 registry | 登记批 flush 后无重渲染事件 | 当 agents.db ≥10 而 DOM <10 时，真实 UI **关→开**面板刷新 |
| D-T2-c | child-stop 动作按钮在**选中前**不存在 | 产品按行选择渲染动作 | 先点击节点再查询/点击动作 |
| D-T4 | UI 预热期间 >30s 无 heartbeat → 适配器 STALL | 预热（agents/madoka）无进度输出 | 5s 周期 heartbeat（`_heartbeat_loop`） |

---

## 4. 为何仍未取得 `t_ui`（结构性 + 概率性）

1. **上限恰为 10**：root 只能发 ~3 个 `task`（`TOOL_ROUND_LIMIT`），每 child 2 grandchild ⇒ 1+3+6=10；模型常只发 2 个 child ⇒ 7–8，直接达不到 gate。
2. **窗口窄**：第 10 个节点在最后一个 child 的第二个 grandchild 创建瞬间出现；root 仅在该 child 返回前的 `ping` 余量内保持 busy（实测 25–30s，但模型少发时窗口不存在）。
3. **登记/渲染滞后**：DOM 计数在 8→10 之间跳动；root 往往先转 idle（root-04/07 均 9→idle）。
4. **root 停止仅 pause**：root 一旦 idle，pause 控件消失，`root-stop` 不可执行（child-stop 仍可，但无 ≥10 树）。

---

## 5. W3 可直接复用的 pilot 配方（7 对）

```powershell
# 前置：offset 70 领用 + provision clean + start（同 W2 主报告 §5）
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\stop_pilot_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-stop-a01 `
  --script-arg --out-dir --script-arg test_reports/r17/tree/stop_pilot/w3-a01 `
  --script-arg --mode --script-arg root-stop --script-arg --leaf-ping-n --script-arg 30 `
  --case-timeout-s 115 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/tree/stop_pilot/f40_w3-a01
# 每对换新号（≤3 次/对；root_idle_before_gate = invalid，不计分母）
```

**轮询条件（脚本内已实现，短周期单发 0.4s）**：
- `node_count = [data-cluster-node],[data-cluster-render-node]` 去重计数；`label_count = [data-label]`（需全屏）。
- `root_busy = kernel_map_status()[root_kernel] == 'busy'`。
- `agents.db` ≥10 而 DOM <10 → 关→开面板刷新后再判。
- **停止时机**：`tree_gate_ok(node≥10,label>1) ∧ root_busy` → 立即 root-stop（composer pause）或 child-stop（选中 busy 子节点→terminate→confirm）。

**断言（脚本输出 `stop_pilot.json`）**：
- `t_stop`（点击 epoch，`performance.timeOrigin+now()`）与 `t_ui`（`MutationObserver` 终态 flip，`data-cluster-state/terminated`）均非 null。
- `D_total = t_ui − t_stop`；`terminal.count == 1`；`dom_flip.root == true`。
- 器械自检：`observer_root_hits>0`、`terminal_ingress>0`、`commit_seq` 有值或 `null+reason`、PID/端口 owner 一致。
- `root_idle_before_gate` ⇒ `UNDECIDABLE(invalid)`，不报产品红/绿。

**推荐**：若 W3 要稳定 7 对，需先接受「~1/3 gate 命中率」（每对预算 2–3 次尝试），或由 W1/产品侧放宽 tool-round 上限（BLOCKED 写面，需裁决）。

---

## 6. 时间墙 / 资源 / 清理

- 单案 ≤115s、整轮 120s、step/stall 30s；实测单次 26–78s（含 invalid 提前退出）。
- 资源：avail ≥9.6GB；探针 RSS <60MB。
- 清理：仅自起 PID 树 `taskkill /PID /T /F`；**5243/9403/23403/8781/23342 全 FREE**；`residue=[]`、`verdict=PASS`；共享 23336(10508)/8770(23188) 全程未启动/未重启（只读 attach，PID 与此前一致）。
- 未改产品 / `public/` / 核 / 桥 / 主进程 / `current-note.md`；未 retry 同号；invalid 不计分母。
