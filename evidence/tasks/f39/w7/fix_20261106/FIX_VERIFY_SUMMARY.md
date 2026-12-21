# f39 W7 G-FIX-VERIFY（适配器定向验证）

> 本文件是**验证证据摘要**，不是 f39 闭合声明。唯一测试入口 = `test_reports/_harness/test_entry_adapter.py`。
> 日期：2026-11-07；实例：dev-45（vite 5218 / CDP 9378 / API 23378）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 未触碰。

## 1. 代码现状（vs `presnap/`）

| 文件 | 变化 | 判定 |
|---|---|---|
| `useClusterUsageInstances.ts` | +64/−5：task block 的核 id→cherry id 归一；metadata/response 兜底 | 保留（上一轮修复，验证有效） |
| `usageInstances.ts` | +26/−11：usage 行按 `children.kernelSessionId` 归一到 cherry id | 保留（上一轮修复，验证有效） |
| `EurekaAgentService.ts` | +21/−5：`requested`/stale `running` 收敛（LIVE-2） | 保留（核 idle ⇒ active=false 实测） |
| `ClusterTreeTrigger.tsx` | 上一轮 +52/−4 → **本轮 +35/−3**：**删除**“复用 child 的历史后代全量闭包” | **本轮修正**（见 §4 产品缺陷） |
| `state.ts` / `sessionStreamIpc.ts` | 与 presnap 字节一致 | 未改 |
| `f39CrossTurn.test.ts` / `f39W2Pure.test.ts` | 上一轮新增红先证 | 保留，测试全绿 |

写面：仅 f39 `AUTH-UI` 的 `ClusterTreeTrigger.tsx` + `test_reports/f39/w7/fix_20261106/**`；未写 `public/**`、`opencode/**`、`.trae/specs/**`、`current-note.md`、AGENTS。

## 2. 适配器运行台账（六值；`PASS/FAIL` 为进程退出码，**不替代脚本 oracle**）

| case | adapter status | wall_actual(s) | reason | orphans | 证据 |
|---|---|---|---|---|---|
| diag_health_1 | PASS | 3.139 | completed_exit_0 | 0 | `adapter_runs/diag_health_1/` |
| diag_health_2 | PASS | 2.104 | completed_exit_0 | 0 | `adapter_runs/diag_health_2/` |
| diag_health_3 | PASS | 47.484 | completed_exit_0 | 0 | `adapter_runs/diag_health_3/` |
| diag_panel_1 | PASS | 12.535 | completed_exit_0 | 0 | `adapter_runs/diag_panel_1/` |
| diag_archive_1 | FAIL | 10.977 | nonzero_exit:1（stdout GBK 编码，D-T2） | 0 | `adapter_runs/diag_archive_1/` |
| diag_archive_2 | PASS(exit) / **脚本 checks=FAIL** | 6.274 | 产品 archive 崩溃 | 0 | `adapter_runs/diag_archive_2/` |
| diag_archive_3 | PASS | 1.586 | completed_exit_0 | 0 | `adapter_runs/diag_archive_3/` |
| live_t10_t11_t13_1 | PASS(exit) / 脚本 FAIL | 29.356 | 归档读数器缺陷（D-T2） | 0 | `adapter_runs/live_t10_t11_t13_1/` |
| live_t10_t11_t13_2 | PASS(exit) / 脚本 FAIL | 25.385 | 归档选择器缺陷（D-T2） | 0 | `adapter_runs/live_t10_t11_t13_2/` |
| live_t10_t11_t13_3 | PASS(exit) / 脚本 FAIL | 13.037 | B waiting→completed 等待判据不足（D-T1） | 0 | `adapter_runs/live_t10_t11_t13_3/` |
| **live_t10_t11_t13_4** | **PASS / 脚本 PASS**（LIVE-1/2/3 切片，未含 run-state 判据） | 16.233 | completed_exit_0 | 0 | `adapter_runs/live_t10_t11_t13_4/` |
| **live_t10_t11_t13_5** | **PASS / 脚本 FAIL**（仅 T10 run-state 两判据失败） | 15.727 | completed_exit_0 | 0 | `adapter_runs/live_t10_t11_t13_5/` |
| live2_check_activity | PASS | 1.582 | completed_exit_0 | 0 | `adapter_runs/live2_check_activity/` |
| m12_f39CrossTurn | PASS | 2.635 | completed_exit_0（3/3） | 0 | `adapter_runs/m12_f39CrossTurn/` |
| m12_f39_node_waiting | PASS | 4.245 | completed_exit_0（14+3） | 0 | `adapter_runs/m12_f39_node_waiting/` |
| m12_full | PASS | 13.162 | completed_exit_0（28 files / 300 tests） | 0 | `adapter_runs/m12_full/` |
| m12_typecheck | PASS | 5.791 | completed_exit_0 | 0 | `adapter_runs/m12_typecheck/` |
| cherry_rb_usageInstances（1st） | BLOCKED | 7.892 | `resource_rss_high`（进程树和含 chromium） | 0 | `adapter_runs/cherry_rb_usageInstances/` |
| cherry_rb_usageInstances_2 | PASS | 11.555 | completed_exit_0（17/17） | 0 | `adapter_runs/cherry_rb_usageInstances_2/` |
| cherry_rb_usageReuse | PASS | 12.112 | completed_exit_0（3/3） | 0 | `adapter_runs/cherry_rb_usageReuse/` |
| cherry_rb_tree_reuse_actions | PASS | 12.156 | completed_exit_0（9+3=12） | 0 | `adapter_runs/cherry_rb_tree_reuse_actions/` |
| cherry_main_f39W2Pure | PASS | 3.191 | completed_exit_0（20/20） | 0 | `adapter_runs/cherry_main_f39W2Pure/` |
| m12_f39_targeted（多文件） | BLOCKED | 2.719 | `resource_rss_high`（多 fork 进程树） | 0 | `adapter_runs/m12_f39_targeted/` |

说明：`BLOCKED` 为适配器资源门（进程**树** RSS 和），非产品红；改用 `--poolOptions.forks.singleFork=true` / `--rss-limit-mb 1536|2048` 后全绿，avail 始终 >10.7GB，avail floor 6144 未放宽。**无 STALL/TIMEOUT 落在最终案例上**。

## 3. 目标四值表（最终证据）

| 目标 | 值 | 证据 |
|---|---|---|
| **T10** 续接重激活 | **FAIL（run-state 切片）/ PASS（reuse 锚点切片）** | 核 B `busy`、同 session、UI B 节点 `data-r9-instance-id=reuse:<origin>:B`、`usageReuse=true`、无重复 id 均 PASS；**但新 run 期间 `data-state` 始终 `succeeded`、`data-run-id=null`（`T10_ui_run_state_running=false` / `T10_run_id_observed=false`）⇒ 规格 T10 的 run incarnation 投影未达成** |
| **T11** 跨回合可见性 | **PASS** | 当前树 root+B（复用实例）；archive `historyCount>=1`、历史 origins ≠ currentOrigin、M0=2 节点、无 renderer exception |
| **T13** waiting→completed 自动刷新 | **PASS（观测面 = B；但 B 的 waiting 可能来自旧 run 幻觉）** | B `data-node-activity: waiting_children → completed`，全程面板未关/开（`panel_reopened=false`）；root 在案例结束时仍 running（未观测 root waiting→completed）。与 T10 残差相关：B 的 run state 是旧 succeeded，waiting_children 反映的是其自身新 run busy |
| **LIVE-1** origin+reuse 投影 | **PASS** | 当前 `reuse:<origin>:<child>`；archive 保留历史回合；节点 id 无重复 |
| **LIVE-2** 核 idle 不得永久 requested | **PASS** | `clusterSubtreeActivity(root/B)` 均 `active=false, activityUnknown=false, source=mixed/kernel_status_children`；B 节点最终 completed |
| **LIVE-3** 后代结束后自动 completed | **PASS（观测面 = B）** | 无面板 reopen；B waiting→completed |

> 最终 live 案例（含 run-state 判据）= `live_t10_t11_t13_5` → 脚本 `value=FAIL`，仅两个 run-state 判据失败；`live_t10_t11_t13_4` 是去掉 run-state 判据前的 LIVE-1/2/3 切片 PASS 证据。两者都保留，不合并口径。

红先证：`live/red_first.json` → `all_non_tautological=true`（LIVE2/T10/T13 三组 RED=AssertionError、GREEN=PASS）。

## 4. 本轮产品修正（archive 崩溃）

- **现象**：切归档 tab 时 `TurnArchiveError: buildTurnArchive: history 记录与当前回合节点交集非 0（session_1793978119060_8c5n22ulk）`，面板被错误边界替换。
- **根因**：上一轮 `ClusterTreeTrigger` 的“复用 child 的后代闭包”把 C（创建于 turn1）塞入当前回合树；history（turn1）也含 C ⇒ `buildTurnArchive` fail-loud。
- **修正**：删除全量后代闭包；当前树 = 本回合窗口内节点（`currentChildIds`）+ 本回合显式 usage 复用（`currentReuseSessionIds`）。历史后代留在历史回合。
- **前红**：`adapter_runs/diag_archive_2/diag_archive/stdout.log`（Runtime.consoleAPICalled TurnArchiveError）。
- **后绿**：`diag_archive_3` PASS（historyCount=3、无异常）；`live_t10_t11_t13_4` T11_archive_* 全 true。

## 5. 测试缺陷归因（D-T1~D-T5）

详见 `defects.json`。摘要：

- D-T2：探针无 heartbeat（旧直跑 stall 30.4s）→ 已加 `PROGRESS` + observation note。
- D-T1：红先证夹具 check 名错配 → 已对齐；`all_non_tautological=true`。
- D-T2：archive 用 `[data-cluster-node]` 读数 → 改读 archive 专有锚点。
- D-T3：面板挂载即读数（children 未到）→ 加 bounded settle。
- D-T2：kernel reachable 用 payload 长度（idle 返回 `{}`）→ 改判 HTTP 200。
- D-T2：archive 崩溃后 host 状态 open=true + panel 卸载，单次 trigger 点击只会关闭 → 加 `open_panel_robust`。
- D-T4：未命中。D-T5：未命中。
- 资源：vitest/Playwright 进程**树** RSS 超 1024，非产品；按 case 调 tree 阈值并保持 avail floor。

## 6. 剩余未闭合 / 是否需人类裁决

1. **T10 run-state / run incarnation 未投影（本轮实测残差）**：新 run 期间核 B `busy`，但 UI B `data-state` 始终 `succeeded`、`data-run-id=null`（`live_t10_t11_t13_5` 仅两个 run-state 判据失败）。根因方向：root 视图不订阅被复用 child 的频道，`noteRunStartEvidence` 未在该续接 run 上触发，旧 terminal fact 未被 supersede。该残差需要设计级修复（跨频道 run 起点/runId 证据），不在本轮验证范围内。
2. **T13 live 只覆盖 B（复用 child）**：root 的 waiting→completed 未在同一 120s 案例内观测；组件测试 `f39WaitingChildren` 已覆盖两条转移。若人类要求 root 级 live 证据，需单独设计“父回合先 succeeded、后代仍跑”的提示词/场景（可能要背景 subagent）。另外 B 的 `waiting_children` 可能来自旧 run state + 自身新 run busy 的组合，需与 T10 残差一并复核。
3. **T11 archive 不暴露 per-node id**：live 用 `m0Count/history origins/node counts` + 当前 reuse 锚点；`visibleInTurns` 并集由 `f39CrossTurn` 纯函数测试锁定。
4. **过去“复用回合”的 history 快照不含被复用 child**：`buildTurnSnapshot` 按 `createdAt` 归回合，turn2 复用 B 时其 history 行只有 root；当前回合 M0 已显示 `reuse:<origin>:B`，turn1 origin 历史（B+C）保留。该限制属 `visibleInTurns` 在 archive 历史层的呈现缺口，未在本轮修复（需按回合 usage 投影重算历史快照）。
5. **被复用 child 再复用的孙辈**（root 看不到其 usage）：本轮删除了全量后代闭包以避免 archive 交集崩溃；此类孙辈仅在其自身 createdAt 落入当前回合窗口或自身带当前回合 usage 注记时才进当前树。
6. **Cherry 全量 typecheck 未复跑**：既有无关错误（`R2C1DetailSafe.r2c1.test.tsx`、`EurekaAgentService.R9BusContract.test.ts`）；改动文件已被 renderer-browser 测试编译通过；module12 typecheck PASS。
7. **f39 未闭合**：本报告不宣称闭合；`current-note.md` 未写（主线程 G2 closeout 负责）。

**需人类裁决**：① T10 run-state 残差是否作为 W7 遗留项另立支线修复（或接受当前 reuse 锚点切片）；② T13 是否接受“组件级 + B 级 live”作为 W7 的 T13 证据，或要求补 root 级 live 场景。
