# f39 · W7-2 · W1 残余 live brief（T9 / S3 / S5 / S4 / T10 store）

> **身份**：W7-2（f39 W1 残余 live 叶）· 2026-11-08
> **性质**：offset-45 隔离实例真实注入 + 真实终止的机器活测（MDLT v2）+ 逐环机判；**不写产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules**；**不重启/替换共享核 4096、共享桥 8770、人类 Cherry 23333**。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 相关原文 + `note.md`（只读）——由本叶接手时按任务声明与静态抽查核对（S4 判据取自 `spec.md:285`；T9/T10/S3/S5 判据取自 checklist/note 与既有 closure ledger）。
> **必读件**：`ledger/{s_d3_package,s_d3b_w1_brief,s_d3c_brief,w1_closure_ledger}.md`、F40 `README.md`、`f35/ledger/debug_renderer_crash.md`（渲染崩溃已修）。
> **结论口径**：**f39 未闭合、W1 未闭合、V1/V2 治理账本未签收、GN-004 / 人类 [V] 未取得**。本 brief 只报告本轮正式 live 证据与残余。

---

## 〇、环境 / 前置 / 实例

| 项 | 值 |
|---|---|
| 实例 | `dev-45`（浅隔离，offset 45；`EUREKA_SPECTRUM_OFFSET=45`） |
| 端口 | vite 5218 / cdp 9378 / api 23378；领用前 127.0.0.1 三口 FREE |
| 共享面（只读 attach，前后不变） | 核 4096 pid=9892 / 桥 8770 pid=9636 / 人类 Cherry 23333 pid=16492 |
| 启动 | `start_dev.py --no-kill`，launcher pid=13248；端口全就绪（launch.json） |
| 渲染崩溃 | **0 次** `Renderer process crashed`；**0 次** `Redux store to be ready`（全程扫描 launcher log） |
| 规则/模型 | kernel cfg `Cherry-deepseek/deepseek-flash`（apiKey present）；renderer provider deepseek + key + model=deepseek-flash |
| 资源 | avail ≥ 9753MB（≥6144）；实例树 RSS ≈ 2276MB |
| 预检 | `preflight_w72.py` → **PASS**（实例归属/端口三源/owner/agent API/kernel health/eureka/route/provider/input/0 crash） |

F40 运行门（所有正式执行）：`case=120s / whole=300s / step=30s / stall=30s` + `--approved-overrun --approval-ref W72-20261108`（whole=300s 审批）；单轮均 ≤120s，未超 5min。证据根 = `test_reports/f39/w7_2/**`。

---

## 一、逐项六值（适配器）+ 四值（产品）

> **口径**：适配器六值 = 脚本进程退出（exit 0→PASS，非 0→FAIL；适配器内部 UNDECIDABLE 才记 UNDECIDABLE）。**脚本层四值**另记于 `case_*.json`；exit 3 = 观测动作未建立/实现缺失 ⇒ **产品值 UNDECIDABLE，不是产品红**。

| 项 | 脚本四值 | 适配器六值 | wall | 证据 |
|---|---|---|---|---|
| 预检 | PASS | **PASS** | 3.177s | `evidence/preflight_run2/**`；`preflight.json` |
| **T9**（depth≥2 节点 / 后代终态帧 / 同帧 ≤200ms） | **PASS** | **PASS** | 31.431s | `evidence/t9_r3/**`；`case_tree_t9.json` |
| **S3/S5**（root record 投递 renderer） | **FAIL**（核停止 PASS / record 投递 FAIL / UI 残留 FAIL） | **FAIL** | 33.058s | `evidence/s3_r2/**`；`case_tree_s3.json` |
| **S4**（子会话视图停止） | **UNDECIDABLE**（子会话视图未由集群节点点击进入） | **FAIL(exit 3)** | 15.716s | `evidence/s4/**`；`case_s4.json` |
| **T10**（`terminalRecordStore` 落盘） | **UNDECIDABLE**（store 未实现/无查询 API） | **FAIL(exit 3)** | 1.075s | `evidence/t10_store/**`；`case_t10_store.json` |
| N7（后代「已终止」终态帧，随 T9 一并验证） | **PASS** | （并入 T9） | — | 同上 T9 |

> 说明：S4 / T10 store 的适配器 `FAIL` 是 exit≠0 的机械映射；对应脚本四值为 **UNDECIDABLE**（观测未建立 / 实现缺失），**不得据此判产品红/绿**。

---

## 二、T9（同帧 / depth≥2 / 后代终态帧）详证 — PASS

真实注入 A→B→C（C = `ping -n 150`），在真实集群面板对中间节点 B 执行 UI 终止，MutationObserver 以 `performance.now()` 记事件时刻：

| 判据 | 值 | 结果 |
|---|---|---|
| `N7_depth2_node_rendered` | DOM depth 值 = `["0","1","2"]`，leaf depth=2 | true |
| `T9_leaf_terminated_observed` | leaf `data-state=cancelled` 于 348899.9ms | true |
| `T9_receipt_observed` | ReceiptDrawer `[data-terminal-record]` 于 348900.0ms | true |
| `T9_delta_le_200ms` | **Δ = 0.10ms**（≤200ms） | true |
| `T9_frame_ids_present` | receipt frameId=`trm_b244bc13-237e-4b20-a348-8e585514f2dd`；renderer terminalFacts frameId 同值 | true |
| `T9_frame_equal` | record.frameId == terminal frame frameId | **true** |
| `N7_descendant_terminal_frame` | 后代 C 的 terminal fact `state=cancelled`（localStorage `eureka:cluster-terminal-facts:<root>`） | true |

树（真实）：root `ses_e47f29015...` / B `ses_e47f281d0...` / C `ses_e47f27b4d...`；cherry `session_1794089250878... / ...256003... / ...256205...`。根 A 为 `ping -n 120` 持续 run，终止 B 后 C 立即终止（`kernel_post` C=null）。**红先证**：delta>200 与 frame 不等两种反事实均判 false（`red_first` 记录于 case）。

> 器械自检：节点命中 3（depth 0/1/2）、target/leaf 节点均渲染、panel open、observer 安装成功。首两轮（`t9` / `t9_r2`）因「面板绑定到 stale 会话 / DOM 节点未渲染」为器械缺陷（D-T2/D-T3），**不是产品红**；r3 修正为「关闭旧面板→真实绑定当前会话→等 DOM 节点就绪」后通过。

---

## 三、S3 / S5（输入栏全局停止 + root human record 投递 renderer）详证 — FAIL

真实注入 A→B→C（A 自身 `ping -n 120`，C `ping -n 150`），在 **root 繁忙**时点击真实输入栏停止控件：

| 判据 | 值 | 结果 |
|---|---|---|
| `S3_root_run_stopped` | A: busy→null（95ms 内） | true |
| `S3_descendant_run_stopped` | C: busy→null | true |
| `S3_sessions_retained` | A/C 会话行仍在（agents.db 只读核对） | true |
| `S5_root_record_delivered_to_renderer` | 停止后新增 `[data-terminal-record]` = **0**；root 终止事实不在 localStorage facts | **false** |
| `S9_no_running_residue` | 15s 收敛窗后 DOM 仍有 1 个 `running` 节点（C `session_1794089328932...`），而核侧 C 已 null | **false** |

**归因（静态 + 运行期一致）**：

- `finalizeHumanGlobalStop`（`EurekaAgentService.ts:6589-6708`）在 root 停止时**生产** root human record 并 `rootTerminalRecords.set(frameId, record)`（`:6693`），但**无 preload / IPC 把它投递给 renderer**（`getRootTerminalRecord` 仅测试/诊断导出；`sessionStreamIpc.ts:380-401` 只回 `{success: aborted}`，fire-and-forget）。
- 因此 renderer 收不到 root record，且后代 C 未收到可桥接的终态事实（facts 为空）⇒ 节点保持 `running`（S9 残留是该投递缺口的**症状**，非独立新缺陷）。
- **判读**：核停止 / 会话保留 **PASS**；**root record 投递 = FAIL（未实现）**；这不是测试观测不足，而是产品投递通道缺失（与 S-D3c 静态结论一致）。

> 器械自检：节点命中 3、stop 控件存在且非禁用、stop 后核状态 `settle` 记录（A/B/C 均 null）。**红先证**：root_busy / record_absent / running_residue 三种反事实均判 false。

---

## 四、S4（子会话视图内停止）— UNDECIDABLE

- 依 `spec.md:285`：S4 = 子会话视图内停止；非 root ⇒ 应产 `TerminalRecord(scope=subtree)`。
- 本轮尝试：真实建树后，**真实点击集群树子节点 B**（期望 I4 `NAVIGATE_SUBAGENT` → 子会话只读视图）。
- 观测：点击后 **未进入子会话视图**（textarea 数 3→3 不变、面板仍开、输入栏 stop 仍是 root 的）；`child_view_entered=false`。
- 静态旁证：子会话只读视图 `readOnly` 隐藏输入框（`AgentSessionMessages.tsx:142,150-155`）；`agentSessionStream.abort(sessionId)` 的三处调用点（`AgentSessionInputbar.tsx:408`、`AgentSessionMessages.tsx:416,537`）均为「当前视图会话」的停止回调；非根在 `EurekaAgentService.ts:6655` 直接 `return null`（cascade 已做、**不产 subtree record**）。
- 判读：**当前不可判定**（真实子会话视图停止动作未建立）；同时保留静态嫌疑（spec 要求非 root 产 subtree record，当前实现不产）。**不判红/绿**。

---

## 五、T10（`terminalRecordStore` 落盘）— UNDECIDABLE（实现缺失）

| 检查 | 结果 |
|---|---|
| 静态 grep `terminalRecordStore`（`cherry-studio-v1.9/src`、`modules/`） | **0 命中** |
| 运行期 preload 面 `window.api.agentSessionStream` 方法枚举 | 20 个方法，**无** `terminalRecordStore` / `get` / `list` / `getByFrameId` / `recordHistory` |
| `store_api_present` | **false**（`store_api_candidates=[]`） |
| 现存 renderer 级存储 | `localStorage` `eureka:cluster-terminal-facts:<root>`（跨多根共 91 条 fact；每 child 仅保存当前有效 fact + 内存历史 8 条），**不是** spec 的 run 级 `terminalRecordStore` |

判读：spec 要求「`terminalRecordStore.get/list` 可查旧 record、同 `(sessionId,runId)` 不被覆盖」——**存储与查询 API 未落地** ⇒ **当前不可判定**（不得伪造 PASS）。红先证：store_api_absent 反事实判 false。

> 旧 record 查询属 W5-R / WP8-R 外部依赖；本叶只做运行期观测与外部依赖归位，不新增、不冒充。

---

## 六、残余（本叶不改、不宣称闭合）

1. **S3/S5**：root human record 投递 renderer 通道缺失（W2/W3）→ 需产品实现 + live 复跑。
2. **S4**：子会话视图停止的**真实 UI 入口**未建立（集群节点点击未进入子会话视图）；且非根 stop 不产 `TerminalRecord(scope=subtree)`（与 spec S4 静态不一致，疑需产品修改）。
3. **T10**：`terminalRecordStore`（get/list/getByFrameId + retention）未实现（W5-R/WP8-R）。
4. **T9**：本叶 PASS 依赖 renderer terminalFacts 的 frameId（`localStorage`）+ receipt `data-frame-id` 同值 + MutationObserver Δ；若后续投影/帧代码变更需同窗口复跑。
5. **治理**：V1/V2 治理账本仍 `awaiting_human`；GN-004 + 人类 [V]、G2 归主线程/人类；本叶不代签。

---

## 七、清理 / 资源 / wall

| 项 | 值 |
|---|---|
| 清理 | `cleanup_dev45.py`：按自起 launcher 13248 `/T /F` + 本实例端口 owner 精确终止（未按名/端口模糊杀） |
| 实例三口 | 5218 / 9378 / 23378 → **FREE**（post `instance_ports_free=true`） |
| 共享面 | 4096(9892) / 8770(9636) / 23333(16492) owner **前后不变** |
| 残留进程 | 无 `out-offset-45` 的 electron/node/vite 残留 |
| 测试会话 | 清理后仅按 nonce 精确 abort 本叶 1 个遗留 busy 叶会话（`cleanup_sessions.py`），`busy_after=[]` |
| 资源 | 清理后 avail ≈ 12335MB |
| 本叶 wall | 约 2026-11-08 06:01–06:13（启动+预检+4 案+清理） |
| 单案 wall | preflight 3.18s / T9 31.43s / S3 33.06s / T10 1.08s / S4 15.72s；**均 ≤120s** |
| offset 登记 | `test_reports/instances/OFFSET_REGISTRY.md` 领用 06:01 / 释放 06:11 |

---

## 八、声明

**本 brief 不宣称 f39 / W1 / S5 闭合。** 本轮新增：T9（含 N7 后代终态帧）F40 PASS；S3/S5 核停止 PASS 但 root record 投递 FAIL；S4 与 T10 store = UNDECIDABLE（观测未建立 / 实现缺失）。V1/V2 治理终态、GN-004、人类 [V]、G2 仍归主线程 / 人类。
