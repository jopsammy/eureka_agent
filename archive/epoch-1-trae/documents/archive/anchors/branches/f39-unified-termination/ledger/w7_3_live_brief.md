# f39 · W7-3 · 投递 / recordStore / S4 修复与 live brief

> **身份**：W7-3（f39 W1 S3/S5/T10/S4 修复 + live 叶）· 2026-11-08
> **性质**：offset-45 隔离实例真实注入 + 真实终止的 MDLT v2；仅写 f39 `ledger/`、`.trae/documents/`、`test_reports/f39/w7_3/**`；**未写** `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、rules；**未重启/替换**共享核 4096、共享桥 8770、人类 Cherry 23333。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + `note.md` + `ledger/{w7_2_live_brief,w1_closure_ledger,s_d3c_brief}.md`（2026-11-08，dev-45 窗口内）。
> **结论口径**：**f39 / W1 / S5 未闭合**；V1/V2 治理账本、GN-004、人类 [V]、G2 归主线程/人类。本 brief 只报告本轮修复与正式 live 证据。

---

## 一、结论（六值 + 四值）

| 项 | 脚本四值 | 适配器六值 | wall | 证据 |
|---|---|---|---|---|
| preflight | PASS | **PASS** | 2.67s（r3） | `test_reports/f39/w7_3/evidence/preflight_w73_r3/**`；`preflight.json` |
| **S3/S5**（root human record 投递 + C 后代收敛） | **PASS** | **PASS** | 18.959s | `evidence/s3s5_r2/**`；`case_s3_s5.json` |
| **S4**（子会话视图内停止 + 子树 record） | **PASS** | **PASS** | 18.699s | `evidence/s4_r4/**`；`case_s4.json` |
| **T10 terminalRecordStore**（run 级查询语义） | **PASS（store 子项）** | **PASS** | 23.073s | `evidence/t10store_r2/**`；`case_t10_store.json` |
| 通道 A 主进程子集（rootTerminal + clusterActionsContract） | — | **BLOCKED(resource)** | 3.34s | `evidence/vitest_main_subset_r2/**`（child 1248.4MB > 1024） |
| 通道 A renderer 子集（R0M13 / R2 / AgentChat） | — | **BLOCKED(resource)** | 6.94s | `evidence/vitest_subset/**` |

> **T10 口径**：本轮 PASS 的是 **spec §5.2 P1-3 的 `terminalRecordStore` 查询语义**（get/list/getByFrameId、旧 record 不被覆盖、与 renderer facts 分离）；**T10 整条（同 session 新 run 重激活 + 父消费新 run）未在本轮执行**，不得写 T10 整条 PASS。

---

## 二、S3/S5 详证 — PASS

真实注入 A→B→C（root `ping -n 120`，C `ping -n 150`），root 繁忙时点击真实输入栏停止。

| 判据 | 值 | 结果 |
|---|---|---|
| `S3_root_run_stopped` | A: busy→null（≤813ms） | true |
| `S3_descendant_run_stopped` | C: busy→null | true |
| `S3_sessions_retained` | A/C 会话行仍在（agents.db 只读） | true |
| `S9_no_running_residue` | 停止后 DOM `running` 节点 = 0 | true |
| `S5_root_fact_delivered_to_renderer` | root fact `cancelled` + frameId | true |
| `S5_descendant_fact_delivered_to_renderer` | C fact `cancelled/cascade` + frameId | true |
| `S5_root_record_queryable_via_preload` | `terminalRecordStore.list(root)` 含 root record；`get({C,runId})` / `getByFrameId` 返回同一 `frameId` | true |

证据值：root record `frameId=trm_63412afe-891c-47d5-b108-94d4c58e66c6`，`scope=root`，`targetSessionId=session_1794090850121_grt4jfxo6`，`affected=[C]`，`affectedRuns=[{C,run:...:1,cancelled/cascade}]`；根/C 两条 renderer fact 同 frameId。

**修复**：main 新增 `agent-session-stream:terminal-record` 推送（EurekaAgentService `emitTerminalRecord` → sessionStreamIpc → mainWindow；preload `onTerminalRecord`）；renderer `installTerminalRecordBridge` 投影为 `eureka:cluster-terminal` / `eureka:session-terminal`（复用 run-aware terminalFacts 门）。`finalizeHumanGlobalStop` 增加同 session 在途去重与 abort 前 busy 快照入参，并解析 target kernel id；`terminalRecordStore` 对 target 加 fallback 索引（targetRoundId 可缺省，`list(target)` 仍可见）。

> 首轮 r1 FAIL 的唯一缺项 = `list(root)` 为空（store 未按 target 索引；root record 的 targetRunId 在 IPC 路径缺失），属本轮产品缺口；修复后 r2 PASS，不是测试放水。

---

## 三、S4 详证 — PASS

真实 UI：点击树节点 B → 点击详情卡 `[data-jump-session]` → 子会话视图（`data-nav-mode=subagent` / `data-nav-current=B`）→ 点击 `[data-stop-child]`。

| 判据 | 值 | 结果 |
|---|---|---|
| `S4_child_view_entered` | navMode=subagent / navCurrent=B | true |
| `S4_stop_control_present` | `[data-stop-child]` 可见（target B idle + 后代 C running，activity-scoped） | true |
| `S4_child_run_stopped` | B kernel null | true |
| `S4_descendant_run_stopped` | C kernel null（≤3.9s） | true |
| `S4_sessions_retained` | B/C agents.db 行仍在 | true |
| `S4_subtree_record_produced` | `TerminalRecord(scope=subtree, targetSessionId=B)` 可查，`frameId=trm_2bb0d935-3cd0-4a06-a070-b09231455023`，`affected=[C]` | true |
| `S4_descendant_fact_present` | C fact `cancelled` + frameId | true |
| `S4_no_running_residue` | **N/A**（进入子会话视图后集群面板关闭，DOM 节点 = 0；不得以空 DOM 判绿） | null |

**修复**：W7-2 fixture 只点击节点（V10.3 契约：节点点击只选中/开卡、不导航）→ 改走卡片跳转按钮；产品侧子会话 stop 由 `interruptGovernanceChild` 改为 `clusterTerminateNode(child,'subtree')`（产非根 subtree record、activity-scoped 停后代），并以 `clusterSubtreeActivity` 控制 stop 可见（`data-stop-child` 锚点）。

> r1（旧 fixture）/r2（错误 selector 回退到无关 stop 钮）均为 D-T2/D-T3 测试缺陷，不判产品红；r3/r4 严格 `[data-stop-child]` 后 PASS。

---

## 四、T10 terminalRecordStore 详证 — PASS（store 子项）

真实终止 B（B idle + C running），随后：

| 判据 | 结果 |
|---|---|
| `T10_store_api_present` / `has_get_list_byframe` | true（preload `terminalRecordStore` = `{get,list,getByFrameId}`） |
| `T10_record_created` | true；`frameId=trm_e47a4a23-b031-4ec0-8c0a-3984f64a1e2e`，`scope=subtree`，`affectedRuns=[{C, run:...:1, cancelled/cascade}]` |
| `T10_get_by_run_matches` | `get({sessionId:C,runId:run:...:1})` 返回同 `frameId` |
| `T10_get_by_frame_matches` | `getByFrameId(frameId)` 返回同 record |
| `T10_list_contains_record` | `list(B)` 含该 record（target fallback 索引） |
| `T10_second_terminate_noop` | 二次 `clusterTerminateNode(B,'subtree')` = `already_terminal`，`record` 缺失（no-op） |
| `T10_old_record_not_overwritten` | 二次调用后 `get/list` 的 `frameId`/`confirmedAt`/计数均不变 |
| `T10_renderer_facts_intact` / `T10_fact_for_target_or_descendant` | renderer localStorage facts 仍在且含 C fact（store 与 facts 分层，不破坏现有 facts） |

**实现**：`EurekaAgentService.terminalRecordStore`（append-only，主键 `(sessionId,runId)`，索引 frameId/idempotencyKey，retention 256 + `R-RETENTION-1` 留痕，同 key 不覆盖）+ preload `terminalRecordStore.get/list/getByFrameId` + IPC 只读查询；record 产生时自动写入。

> 残余：同一 session 终止后新 run 重激活（T10 整条）未跑；`targetRunId` 在本轮 root/子树 record 中观测为 `null`（target idle 或 mapping 未解析），符合 spec「可选」，但完整 T10 仍需新 run 样本。

---

## 五、改文件

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `terminalRecordStore`（get/list/getByFrameId、retention、no-overwrite、target fallback 索引）；`onTerminalRecordProduced` / `emitTerminalRecord`；terminate/root/finalize record 接入；`finalizeHumanGlobalStop` 在途去重、`preBusyKernelIds` 入参、target kernel id 解析 |
| `.../channels/sessionStreamIpc.ts` | record 推送通道 `agent-session-stream:terminal-record` + store 查询 IPC；abort 前采集 busy 并传入 finalize |
| `cherry-studio-v1.9/src/preload/index.ts` | `agentSessionStream.onTerminalRecord` + `terminalRecordStore.get/list/getByFrameId` |
| `.../renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | 抽出 `applyTerminalRecordToRenderer`（root/targetRunId/scope/runId）与 `installTerminalRecordBridge`；terminate 路径复用 |
| `.../renderer/src/pages/agents/AgentChat.tsx` | 安装 record bridge；子会话 stop 改 `terminateNode(child,'subtree')`；`clusterSubtreeActivity` 驱动 stop 可见；`StopChildButton` 增加 `data-stop-child` |
| `.trae/documents/20261108_模块0_f39W73投递与recordstore修复.md` | 变更档（元数据 + 四章） |
| `.trae/specs/f39-unified-termination/ledger/w7_3_live_brief.md` | 本 brief |
| `test_reports/f39/w7_3/**` | preflight/launch/cleanup/probes/证据 |

**静态验证**：`pnpm typecheck:node` = EXIT 0；`pnpm typecheck:web` = EXIT 0（直接运行，非 F40；记作静态检查）。

---

## 六、残余 / 未闭合

1. **T10 整条**：只验证 store 查询语义；同 session 新 run 重激活、父消费新 run、`run1 != run2` 未执行。
2. **`targetRunId`**：本轮 root/S4/T10 样本均为 `null`（target idle 或 kernel mapping 未解析）；spec 允许缺省，但 T4 全量对账仍需 running target 样本。
3. **通道 A**：主进程/renderer vitest 子集均 `BLOCKED(resource)`（child 1248.4MB / >1024）；未申 1536，不写 PASS。
4. **S4 residue**：进入子会话视图后集群面板关闭，DOM 残影不可观测 → 判 N/A；终止事实由 kernel + record + fact 三面确认。
5. **治理**：V1/V2 治理终态 `awaiting_human`；GN-004、人类 [V]、G2 未取得；本 brief 不代签。

---

## 七、清理 / 资源 / wall

| 项 | 值 |
|---|---|
| 清理 | `cleanup_sessions.py`：仅按 F39% 测试会话，`busy_after=[]`（checked 63）；`cleanup_dev45.py`：按自起 launcher 39348 PID `/T /F` + 本实例端口 owner 精确终止（未按名/端口模糊杀） |
| 实例三口 | 5218 / 9378 / 23378 → **FREE** |
| 共享面 | 4096(9892) / 8770(24132) / 23333(16492) owner **W7-3 前后一致**（W7-3 preflight 06:31 起即为 24132） |
| 残留进程 | 无 out-offset-45 残留；renderer crash 0；`Redux store to be ready` 0 |
| 资源 | 实例期 avail ≥ 7721MB；适配器 child RSS max 1248.4MB（vitest 子集，BLOCKED）；live 探针 child RSS 远低 |
| offset 登记 | `test_reports/instances/OFFSET_REGISTRY.md` 领用 06:31 / 释放 06:40 |
| 本叶 wall | 约 06:31–06:40（启动 + preflight + 4 案 + 清理）；S3/S5 18.96s、S4 18.70s、T10 23.07s、preflight 2.67s；**均 ≤120s** |

---

## 八、声明

**本 brief 不宣称 f39 / W1 / S5 闭合。** 本轮新增：S3/S5 投递 PASS、S4 PASS、T10 store 子项 PASS；通道 A 子集 BLOCKED(resource)；T10 整条与 targetRunId 运行样本仍为残余。V1/V2 治理终态、GN-004、人类 [V]、G2 仍归主线程 / 人类。
