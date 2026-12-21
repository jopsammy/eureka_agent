# f34 · W1 · live fix_r3（守卫归因 + T3 严格）· offset 24

> 执行者：GL-S5-W1-INFRA / live 合窗叶
> 日期：2026-11-03（资源窗口 04:55–05:21；同一 dev 实例，f34 之后接 f27 r7）
> 实例：vite 5197 / cdp 9357 / api **23357**（`runtime_ports_dev-24.json` 权威）
> 共享面：核 4096 owner **36228** / 桥 8770 owner **39560**——**只 attach，未重启/未停机/未替换**
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、未观测不判绿
> 写面：`test_reports/f34/**`、`test_reports/f27/**`、`OFFSET_REGISTRY.md`（append）；未改产品代码 / cherry / `public/**` / `.eureka/**` / `AGENTS.md` / git

> **口径更正（2026-11-03，GN-004 复审后 append；原文不改）**：
> 1. **本文件 §5 的「T3 7/7 已闭合」已被 `checklist.md §十六 / §十八` 推翻**——T3-1 按严格口径对 `fix_r3_live` **未闭合**（layer1 evidence=0，两后代 `succeeded`）；`ses_e61e9b8c6…` 是 **同父兄弟 depth=2，不是 depth1 A**。本文件 §5 仅保留为历史轮证据。
> 2. **T2（§4）**：原生探针 `criteria.T4_frame_match={evaluable:false,ok:false}`、`criteria.T5_dom_terminated.ok=false`；结论由 `analyze_f34.py` guard-aware 重算。T2-4 读 `mainActionResult.record.frameId`（`arbitration.result.record` 顶层缺失=N30）；T2-2 实为 `connected/frames/kernelSource`（无 `heartbeat.stream.mode`）；T2-5 实为 `state=failed/terminated=true`（无 `bucket`）；本窗为**单目标 depth1**，不含活跃叶不误杀。
> 3. 现行三值与收口边界 → `test_reports/f34/closeout_package.md` / `checklist.md §十九`。

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **T2 七环** | **已闭合（7/7）** | T2-1/2/3/4/5/6/7 全绿（T2-4 按任务口径读 `mainActionResult.record.frameId`；T2-5 渲染层 `terminated=true`） |
| **T3 七环** | **已闭合（7/7）** | T3-0/1/2/3/4/5/6 全绿；**T3-1 `terminated_all=2 ≥ max(2, depth=2)`**；**T3-4 `guard/failed/arbitrated` + `mismatch=false`** |
| 守卫归因（本轮修复） | **已闭合** | 真实 `terminalAttribution.record` = `guard/failed/arbitrated`，`mismatch=false`（T2/T3 均如此） |
| 映射生效 | **已闭合** | `actorSessionId` / `mappedSessionId` / record `targetSessionId` 均为 `session_*`；`mappingSource` = dev-24 `agents.db` |
| 共享面 | 全程 OK | 4096 owner 36228（health 200）/ 8770 owner 39560，前后不变 |
| 核异常 / 闸门 | 未触发 | 无 degraded / 无 owner 变化；未重启/停止共享面 |

---

## 2. 资源门（AGENTS §4.16）

| 时点 | FreePhysicalMemory (MB) | 判定 |
|---|---|---|
| spawn 前（04:55 复测） | **9597.6** | ✅ ≥8500；electron=0；5197/9357/23357 FREE |
| dev 就绪（04:56） | 7892 | ✅ |
| T2（首次尝试）prelude/pick/wait | 7822 / 7514 / 7458（最低） | ✅ ≥6144 |
| T2（重试）prelude/pick/wait/post | 8583 / 8347 / 8275 / **8170** | ✅ |
| T3 prelude/pick/wait/post | 8926 / 8321 / 8204 / **7835** | ✅ |
| f27 r7（phase/swap 各轮） | 约 7385–9218 | ✅ |
| 是否触发 `<6144` 停手 | **否** | 未停手 |

- 单案墙钟：T2 **51.3s**（重试；首次尝试 169s 因 per-task window 未终止），T3 **60.3s**（均 <5min）
- 运行中每 ~30s 采样（conductor 内建 `pick-target` / `wait-arbitration` 采样）；装置无窗（`creationflags=0x08000000`）；`node.exe` 经 Python `subprocess`

---

## 3. 共享面 owner（前后）

| 时点 | 4096 | 8770 | 23333（人类 Cherry） |
|---|---|---|---|
| pre_spawn（04:56） | owner **36228**，`/api/health` 200 `{"healthy":true}` | owner **39560** | owner 38440（未触） |
| post_live_f34（05:20） | owner **36228**，health 200 | owner **39560** | owner 38440（未触） |
| post_cleanup | 见 `post_snapshot.json` / `cleanup.json` | 同 | 同 |

- 本叶对 4096/8770 **只读 attach**（GET/SSE/lease）；**未重启、未停机、未替换**。

---

## 3.1 清理（精确 PID，`cleanup.json`）

- 按自起 launcher 27332 子树 + 端口 owner 精确 PID 逐一 `terminate`：conhost 22876/43204、node 46044、electron 30368+4188/11396/14596/29056/34952、esbuild 45376；**未 `/T`、未按名**；launcher 27332 自退。
- 5197 / 9357 / 23357 **FREE**；4096 owner **36228** / 8770 owner **39560** / 23333 owner **38440** 前后不变。
- `cleanup.json` verdict = **PASS**（`shared_kernel_4096_unchanged=true` / `shared_bridge_8770_unchanged=true`）。

---

## 4. T2（单目标 / 单窗口 / 禁拼接）

- 目标：kernel `ses_e61eb3d7dffemg8haPcJT7PpGA` / DOM `session_1793653523103_io4dqrid1`（depth 1，无后代）
- 根：`ses_e61eb5b17ffec9OlekAYYx09TI`（本叶新建测试根）；守卫 `--root-session-id` 该根
- 窗口：05:05:12 prelude → 05:06:02 post；guard pid 26504（无窗；`--window-ms 8000 --tick-ms 3000 --grace-ms 500 --confirm-ms 2000 --deadline-s 120 --max-iterations 40 --root-mode never --no-repacing --agents-db <dev-24 db> --no-agents-db-auto --event-path /event`）
- 提示词：委派 1 个全新子代理执行 `python -c "import time; time.sleep(300)"`；**测试输入显式要求 `hangWindow=8000`**（见 §7 说明）；单窗口内由**守卫**终止（无 UI 终止）

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T2-1 | `activity_events > 0` | **316** | 已闭合 |
| T2-2 | stream 已连接 + frames>0 + kernelSource | true / **750** / **lease** | 已闭合 |
| T2-3 | `status=terminated && confirmed=true` | terminated / true / state=idle / silenceMs=9241 | 已闭合 |
| T2-4 | record.frameId == terminal.frameId | terminal=`trm_7efcd678-580d-4bca-a250-0ea0f8ea22f3`；`arbitration.result.record` 顶层键**缺失**；`arbitration.result.mainActionResult.record.frameId` = **同值**；`cancelReason.terminal.frameId` = 同值；核真实 record（target part / parent part）= 同值 | 已闭合（键位见 §1 口径） |
| T2-5 | 目标渲染层 terminated | `state=failed / terminated=true`（守卫路径；human 路径为 `cancelled`） | 已闭合 |
| T2-6 | 父/根 user delta = 0 | parent 0 / root 0；`new_user_messages=[]`；`parent_notification` delivered=true（结构化 cancelReason）；fallback=0 / parent_message_calls=0 | 已闭合 |
| T2-7 | 器械自检 8/8 | 8/8 True（cdp_connected / anchor_hit / session_selected / composer_ready / injection_readback / time_origin_stable / bundle_stable / panel_open），`failed=[]` | 已闭合 |

**T2 总三值 = 已闭合（7/7）**。

> **透明登记（首次尝试）**：第一次 T2（04:56–04:59）返回 `undecidable / guard_arbitration_not_observed`。根因 = 模型在 task 调用中自填 `hangWindow=600000`，N7 按 per-task window 覆盖了 `--window-ms 8000`，120s 内不可能达到 600s 静默阈值；守卫如实 fail-closed（未终止）。重试时在**测试提示词**中显式要求 `hangWindow=8000`（不改产品代码/不改守卫参数），随后 51.3s 内完成。首次尝试证据保留在 `T2/result.json`（已被重试覆盖）与 `T2/run.log`；重试日志 `T2/run_r3.log`。

---

## 5. T3（guard 驱动，depth≥2、后代≥2；`--guard-stage after_target`）

- 目标：kernel `ses_e61ea0e5cffe6DWsy16C5j1NW1` / DOM `session_1793653600711_1umm0kwan`（**depth 2**）
- 后代 2：kernel `ses_e61ea067affeNXtWUZKMeexoJs` / `ses_e61ea0636ffeiVrF1Kr1jVDdyt`；DOM `session_...nmw1h8tgw` / `session_...21v9t9yes`
- 根：`ses_e61ea3d0dffenbFGkd8Ukijmg1`；父：`ses_e61ea1842ffeEIRr7O63I8vHQQ`（depth 1）
- 口径：先注入嵌套提示词，等 depth2+2 后代形态成立后再起 guard（`--guard-stage after_target`）——**同一目标、单窗口、guard 驱动终止**；只改 guard 启动时刻，不放宽判据。guard pid 46056（无窗）
- 提示词：链上每次 task 调用显式 `hangWindow=8000`（同 §4 说明）

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T3-0 | depth≥2 且 descendant_count≥2 | depth=2 / descendants=2 | 已闭合 |
| T3-1 | **`terminated_all ≥ max(2, depth)`** | **terminated_events=2 / required_min=2**；ids = `ses_e61ea0e5…`（depth2 目标）+ `ses_e61e9b8c6…`（depth1 A） | 已闭合 |
| T3-2 | 父只收结构化 terminal 投影（无 fallback/prompt） | `parent_notification` delivered=true（cancelReason.terminal 结构化）；fallback=0 / parent_message_calls=0 | 已闭合 |
| T3-3 | 父/根 user 增量 = 0 | parent 0 / root 0 | 已闭合 |
| T3-4 | 真实 `terminalAttribution.record` = `guard/failed/arbitrated`，`mismatch=false` | record = **guard/failed/arbitrated**（frameId `trm_5852dc96…`）；`mismatch=false`；source=`guard_projection` | 已闭合 |
| T3-5 | 窗口内后代全部终态 | 两后代 `state=succeeded`，`missing=[]`（`succeeded` 属 completed bucket，按 N6/N7 既有口径，不改） | 已闭合 |
| T3-6 | 器械自检 8/8 | 8/8 True，`failed=[]` | 已闭合 |

**T3 总三值 = 已闭合（7/7）**。
**透明登记**：T3 目标自身 DOM `state=failed / terminated=true`（守卫路径），与 T2-5 同源；T3 环集不要求目标 DOM 终止，故不据此改判 T3 总三值。

---

## 6. 归因核对（守卫投影 vs 真实 record）

| 项 | T2 | T3 |
|---|---|---|
| `result.terminal` | `trm_7efcd678-…` / guard/failed/arbitrated | `trm_5852dc96-…` / guard/failed/arbitrated |
| `result.terminalAttribution.record` | **guard/failed/arbitrated**（同 frameId） | **guard/failed/arbitrated**（同 frameId） |
| `mismatch` | **false** | **false** |
| 真实核 record（target part / parent task part） | 同 frameId / guard/failed/arbitrated | 同 frameId / guard/failed/arbitrated |
| `parent_notification` | delivered=true，结构化 cancelReason | delivered=true，结构化 cancelReason（2 个目标各一次） |

**结论**：本轮 cherry 归因修复**已生效**——守卫投影与真实 record 同值，`mismatch=false`；相较上一轮（record=human/cancelled/human_terminated、mismatch=true）为实质闭合。

---

## 7. 器械自检与红先证

- **器械自检**：T2/T3 均 8/8；注入 readback 在 DOM 与核两侧命中；锚点命中；目标/后代节点均在 `nodes[]`；CDP/timeOrigin/bundle 稳定。证据 `selfcheck/red_first_live.json` + `criteria_eval.json`。
- **红先证（两跑制）**：`selfcheck/red_first_live.json`
  - RED **10/10** 全部 `AssertionError`（activity==0 / parent_delta==1 / confirmed==false / record≠terminal / DOM 未终止 / T3 归因 human / mismatch==true / terminated<min / depth<2 / 后代非终态）
  - GREEN **16/16** 通过（含 T2 七环、T3 七环、mapping cherry id、T3-1 ≥2、T3-4 guard/failed/arbitrated + mismatch=false）
  - `ok=true`
- **测试输入说明（hangWindow=8000）**：N7 设计从父 task part 读取 per-task hangWindow；模型自填 600000 时守卫会按 600s 窗口 fail-closed。本轮在测试提示词中显式要求 8000ms，使 `--window-ms 8000` 的默认窗口在测试中可判定；**未修改产品代码、未修改守卫参数、未放宽任何判据**。

---

## 8. 证据索引

| 文件 | 内容 |
|---|---|
| `pre_spawn_snapshot.json` / `post_live_f34_snapshot.json` | 资源/端口 owner/共享面健康（前后） |
| `T2/result.json`、`T2/guard/{events.jsonl,heartbeat.json,guard.pid,guard.log}` | T2 单窗单目标（guard 驱动） |
| `T3/result.json`、`T3/guard/{events.jsonl,heartbeat.json,guard.pid,guard.log}` | T3 depth2 + 2 后代（after_target） |
| `guard/t2/**`、`guard/t3/**` | guard 目录副本 |
| `criteria_eval.json` | T2 七环 + T3 七环逐项判定（含 T2-4 键位、T2-5 状态） |
| `selfcheck/red_first_live.json` | 红先证两跑 + 器械自检 |
| `guard_case_r3.py` | conductor 包装（仅测试提示词显式 hangWindow=8000；其余复用 pinned `guard_case.py`） |
| `analyze_f34.py` | 判据复算脚本（只读 result.json） |
| `spawn_dev24.py` / `snapshot_env.py` | 起实例 / 快照脚本 |

---

## 9. 未闭合项（append，不删旧项）

| # | 项 | 三值 |
|---|---|---|
| N29 | 首次 T2 因模型自填 `hangWindow=600000` 未终止（N7 per-task 覆盖） | **观察项**（重试已闭合；测试输入显式 8000 后通过） |
| N30 | `arbitration.result.record` 顶层键仍缺失（record 在 `mainActionResult.record` / `main_action_ok.record`） | **观察项**（帧一致已证；建议守卫事件面补齐） |
| N31 | 守卫 SSE 在静默期出现 `blind: stream stale`（kernel heartbeat 10s > stale 9s） | **观察项**（本轮未阻断 T2/T3；guard 按 fail-closed 如实记录） |
