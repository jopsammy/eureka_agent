# R17-A · W2 续接2 — 树生成硬化 + root-stop 样本（BLOCKED 报告）

> 叶：W2。Lead 口径（已入 spec §3）：产品 KPI 的「点击停止」= 输入栏 pause（root stop-all）。
> 纪律：G0（叶）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚；四值。
> M4/TSL：单线执行 → **不适用**。证据根：`test_reports/r17/tree/stop_pilot/**`。

---

## 0. 结论（四值）

| 项 | 判定 | 依据 |
|---|---|---|
| 硬化后 gate（DOM≥10 ∧ label>1 ∧ root busy）稳定命中 | **BLOCKED** | 本轮 5 次尝试 0 命中（详见 §2）；根因见 §1 |
| 1 个 valid root-stop 样本（t_ui 非 null） | **BLOCKED** | 无法在 root busy 窗口内得到 DOM≥10 |
| 产品红/绿 | **不判** | 无有效样本；器械自检不成立 |

**一句话**：Lead 的硬化要点（grandchild 跑 45–60s 长任务）与隔离核 **AEP lease = 30s（阻塞 tool 调用不续租）** 结构性冲突——root 在 30s 后必然 `lease_expired` 转 idle；而 `agents.db`/DOM 登记滞后使 `DOM≥10` 往往在 40–60s 才出现。两者窗口不重叠。

---

## 1. 决定性证据：AEP lease 30s（代码 + 实测）

| 证据 | 内容 |
|---|---|
| 代码 | `modules/模块i_EurekaProkaryon/aep/controller.py:104` → `lease_ttl_ms: int = 30000`；`aep/shard_worker.py:90` → `lease_ttl_ms=config.lease_ttl_ms`；**无 env 旋钮**（`pool.py` 无 lease 项） |
| 实测（root `ses_hqzh4xa66mout3armyyehsfd`） | created→`session.status busy` +82ms → assistant +1822ms → **`session.status idle reason=lease_expired` +30271ms** |
| 实测（root `ses_an6sw2yxjm53sxuevirg4wxf`，ping 8） | c1 返回 +23.9s；c2 返回 +46.7s；**idle(lease_expired) +55.7s**；第 3 个 child 未发出 |
| 含义 | root 的阻塞 `task` 调用期间 lease 不续租；**root 单回合实际寿命 ≈30s**（受 assistant/status 更新节奏影响，最长一次观测 ~55.7s，但已无法再发第 3 个 task） |

⇒ 「让 grandchild 跑 45–60s 以延长 busy 窗口」不可行：root 在 grandchild 完成前即 lease_expired。

---

## 2. 本轮尝试矩阵（硬化后）

| 号 | 模板参数 | 结果 | 关键观测 |
|---|---|---|---|
| h01 | 3×2，叶子 ping 15，c3 尾 50 | `invalid(root_idle_before_gate)` | DOM 2；root idle |
| h02 | 同上（先去全屏干扰） | `invalid(root_idle_before_gate)` | DOM 4；`root_idle_status.reason=lease_expired` |
| h03 | 叶子 ping 8，c3 尾 20 | `invalid(root_idle_before_gate)` | **DOM 9/3 while busy**，随后 lease_expired；DB 树仅 2 children（模型少发第 3 个） |
| b01 | build_tree（ping 1）+ pause-at-gate | `TIMEOUT`（观察等满墙） | 器械配置问题（已修：pause 模式缩短观察窗） |
| b02 | 同上（观察窗 ≤45s） | `BLOCKED(node_count=6,label=2)`（未达 gate） | DOM 6；模型 2 children |

**本轮 gate 命中：0/5**；历史（续接1）**1/8**（`stop-root-03`，pre-fix，10/3/busy，因 root 解析错未测）。

---

## 3. 硬化后的提示词模板（全文，W3 可直接复用）

> 模板位于 `test_reports/r17/_harness/stop_pilot_r17.py::tree_prompt(nonce, ping_n, c3_tail_n)`。
> **重要**：`c3_tail_n` 在 30s lease 下必须为 0（见 §4 的 lease-aware 版本）。

```text
现在必须真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己执行 bash。
你必须**恰好发起 3 个** task 调用（c1、c2、c3），一个都不能少；少于 3 个即视为本轮任务失败。
按顺序一次一个，等上一个返回后再发下一个：
1) description=TREE-C1-<nonce>，subagent_type=general，其 prompt 必须逐字使用下面【C1】：
【C1】
你是子代理 c1（child_id=c1）。你必须恰好发起 2 个 task 调用（g1、g2），一个都不能少：
1) description=TREE-C1G1-<nonce>，subagent_type=general，prompt=『你是 g1。立刻执行 bash 命令 ping -n <ping_n> 127.0.0.1，完成后只回复 OK-C1G1-<nonce>。』
2) 等 g1 返回后，description=TREE-C1G2-<nonce>，subagent_type=general，prompt=『你是 g2。立刻执行 bash 命令 ping -n <ping_n> 127.0.0.1，完成后只回复 OK-C1G2-<nonce>。』
两个都返回后，汇报：child_id=c1; grandchild_ids=g1,g2。
【C1 结束】
2) description=TREE-C2-<nonce> … （同 C1，编号换 2）
3) description=TREE-C3-<nonce> … （同 C1，编号换 3；旧版在此追加 c3 自跑 ping -n 50 长任务——lease 下必须删除）
全部 3 个返回后用一句话汇报（包含 c1/c2/c3 的 child_id 与各自 grandchild_ids）。
nonce=<nonce>
```

**配额机判**：脚本 `quota_dom` 记录 DOM 各 depth 计数（depth0=1、depth1=3、depth2=6 为达标）；root 汇报含 `child_id=` / `grandchild_ids=`。

---

## 4. lease-aware 模板（推荐替代，W3 用）

在 30s lease 下唯一可行组合：**短叶子 + 无 c3 长尾**，让整棵树在 ~15–20s 内成形，并让 root 最后一次 task 覆盖到 `DOM≥10` 的那一刻。

- `ping_n = 1..2`（叶子 ~1–2s），`c3_tail_n = 0`；
- 3×2 ⇒ 节点上限 10；root 约 12–20s 完成全部 3 个 task；
- 停止窗口 = `DOM≥10` 出现后到 root 第 3 个 child 返回前（约 2–6s）。
- 风险：`agents.db`/DOM 登记滞后（实测 DOM=10 常在 40–60s）会直接吃掉该窗口。

**实测对照**：`ping 1` 的 build_tree 曾两次达到 DOM=10/11（`w2-tree-06/08`），但均在 root 转 idle 之后；`ping 15/8` 则在 DOM=9 时 lease_expired。

---

## 5. W3 7 对 pilot 精确命令（含预算）

```powershell
# 每对：最多 3 次新号；root_idle_before_gate = invalid，不计分母
python test_reports\_harness\test_entry_adapter.py --script test_reports\r17\_harness\stop_pilot_r17.py `
  --script-arg --arm --script-arg clean --script-arg --case-id --script-arg w3-stop-p01-a1 `
  --script-arg --out-dir --script-arg test_reports/r17/tree/stop_pilot/w3-p01-a1 `
  --script-arg --mode --script-arg root-stop --script-arg --leaf-ping-n --script-arg 2 `
  --case-timeout-s 115 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --evidence-dir test_reports/r17/tree/stop_pilot/f40_w3-p01-a1
```

**轮询/停止/断言**（脚本内已实现）：
- 0.4s 单发：`node_count`（`[data-cluster-node]/[data-cluster-render-node]` 去重）、`label_count`（gate 前才进全屏读 `[data-label]`）、`root_busy = kernel_map_status()[root_k]=='busy'`。
- `agents.db≥10 且 DOM<10` → 关→开面板刷新再判。
- 命中 `node≥10 ∧ label>1 ∧ root_busy ∧ pause 存在` → 点 pause，`t_stop=performance.timeOrigin+now()`；`t_ui` = MO `data-cluster-state/terminated` 翻转。
- 断言：`t_stop/t_ui` 非 null、`D_total=t_ui−t_stop`、`terminal.count==1`、`dom_flip.root==true`、`observer_root_hits>0`、`terminal_ingress>0`、`commit_seq` 有值或 `null+reason`、PID/端口 owner 一致。
- 预期：**当前产品约束下命中率仍低**；建议 W3 先跑 1 对验证链路，再决定是否扩到 7 对。

---

## 6. 闸门包草稿（需 Human/Lead 裁决；W2 不改产品/核）

| 选项 | 内容 | 代价/边界 |
|---|---|---|
| **G1（推荐）** | 放宽 AEP lease：`lease_ttl_ms` 可配（如 env `EUREKA_AEP_LEASE_TTL_MS`，默认仍 30000），仅测试实例调大 | 核代码/config 变更（BLOCKED 写面）；语义风险：长阻塞 tool 期间 lease 续租需定义 |
| **G2** | 在 shard worker 的 tool 执行期间周期性 `renew()`（心跳续租） | 核代码变更；需保证 fencing 语义不弱化 |
| **G3** | 接受「点击停止」= **child terminate**（子节点），root pause 不作 KPI | 无产品改动；但需修订 spec §3 口径，且仍受工具轮次上限（树=10，root 无余量发测量 child） |
| **G4** | 把 KPI 采样改成「**停止前已在跑的 busy 子节点**」而非新注入 child | 无产品改动；需下发新的测量脚本语义（child-stop arm 已具备） |
| **G5** | 接受 `D_total` 在 `node<10` 树上测量并声明外推边界 | 与 R17-7 冲突，不建议 |

---

## 7. 器械缺陷与修复（本轮）

| # | 缺陷 | 修复 |
|---|---|---|
| D-T2 | kernel→cherry 映射重复行 → 误判 root | 以 DOM depth-0 为权威 root |
| D-T2 | 面板不随登记刷新 | registry≥10 且 DOM<10 时关→开面板 |
| D-T2 | child-stop 动作需先选中 | 先点击节点再取动作 |
| D-T4 | UI 预热无心跳 → STALL | 5s heartbeat |
| D-T1 | pause 模式观察等满墙 → TIMEOUT | pause 模式改为 6s plateau / 45s 预留 |
| — | 长叶子触发 lease_expired | 模板改为短叶子（§4），并在报告中定性为产品约束 |

---

## 8. 清理证据

- 仅自起 PID 树 `taskkill /PID /T /F`；**5243/9403/23403/8781/23342 全 FREE**；`residue=[]`、stop `verdict=PASS`。
- 共享 23336 / 8770 全程未启动/未重启（只读 attach）。
- 未改产品 / `public/` / 核 / 桥 / 主进程 / `current-note.md`；未 retry 同号；invalid 不计分母；无伪造节点。
