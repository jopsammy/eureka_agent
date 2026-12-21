# f34 守卫三项修复后 · T2/T3 单窗单目标 live 验证（2026-11-03）

> 执行者：GL-S5-W1-INFRA / f34 叶（守卫修复 live 复验）
> 证明状态：**T2 = 未闭合（5/7 环绿，T2-4/T2-5 红）**；**T3 = 未闭合（6/7 环绿，T3-4 红）**。
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、不宣称 f34 闭合、不把红写成绿。
> 写面：仅 `test_reports/f34/**`、`test_reports/instances/OFFSET_REGISTRY.md`（append）、
> `.trae/specs/f34-subagent-hang-guard/**`（append-only）、`.trae/documents/**`。
> **未改产品代码 / `public/**` / `.eureka/**` / `AGENTS.md` / f27 / f36 / git。**
> 共享核 4096 owner **36228**、共享桥 8770 owner **39560**：**全程只 attach（GET/SSE），未重启/未停机/未替换**。

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| T2-1 heartbeat 活动 | **已闭合** | `stats.activity_events=491` |
| T2-2 stream 主源 | **已闭合** | `connected=true` / `frames=1058` / `kernelSource=lease` |
| T2-3 守卫仲裁 | **已闭合** | `arbitration(status=terminated, result.confirmed=true)`，target `ses_e6274c919…` |
| **T2-4 帧一致（record↔terminal）** | **未闭合** | `arbitration.result.terminal` **不存在**（main action 回执无 `record`）；真实核 record 帧 `trm_bf10857b-…` 存在于核 part，但守卫未取得 → 不可求值 |
| **T2-5 渲染层 terminated 桶** | **未闭合（产品红候选）** | 目标 DOM 节点 `state=running / bucket=running / terminated=false`，仲裁后 +25s 及数分钟后均未变化 |
| T2-6 零父/根 user message | **已闭合** | `parent_delta=0 / root_delta=0`；`parent_notification_skipped=1`；`parent_notification_fallback=0`；`parent_message_calls=0` |
| T2-7 器械自检 8/8 | **已闭合** | 8/8 True，`failed=[]` |
| **T2 总三值** | **未闭合** | 5/7 环绿；T2-4/T2-5 红（同一目标、同一窗口） |
| T3-0 前置（depth≥2 且后代≥2） | **已闭合** | `depth=2`，`descendant_count=2` |
| T3-1 逐层解链（守卫驱动） | **已闭合** | 1 次 `arbitration/terminated`，target 即 depth2 节点 `ses_e626e7369…` |
| T3-2 父只收结构化投影 | **已闭合** | `parent_notification_skipped=1` / `fallback=0` / parent prompt 调用 0 |
| T3-3 零父/根 user | **已闭合** | `parent_delta=0 / root_delta=0` |
| **T3-4 H1=A 归因（守卫驱动）** | **未闭合** | `result.terminal` / `terminalAttribution` **均不存在**，无法验证 `guard/failed/arbitrated` |
| T3-5 后代同终态（窗口内） | **已闭合** | 两个后代 `state=succeeded`（DOM 终态；`missing=[]`） |
| T3-6 器械自检 8/8 | **已闭合** | 8/8 True，`failed=[]` |
| **T3 总三值** | **未闭合** | 6/7 环绿；T3-4 红 |

> 关键结论：**修复①（不再向父/根注入裸 user message）live 已验证成立**；
> **修复②（守卫 terminal 归因投影）live 未成立**——不是"投影写错归因"，而是**投影根本没有生成**；
> **修复③（timeout 竞态）本轮未触发**（main action 首调即成功，无 timeout 样本），仅有离线证据。

---

## 2. 资源门记录（AGENTS §4.16）

| 时点 | FreePhysicalMemory (MB) | 判定 |
|---|---|---|
| spawn 前（02:29 复测） | **13544** | ≥8500 ✅ |
| dev 就绪后 | 10839 | ✅ |
| T2 prelude / wait / post | 9716 / **8770** / 8538 | ✅ |
| T3 prelude / wait / post | 8167 / **7796（全轮最低）** / 8045 | ✅ |
| 本轮后置快照（dev 仍在跑） | 7803 | ✅ |
| 清理后 | 9782 | ✅ |
| 是否触发 `<6144` | **否**（最低 7796） | 未停手 |

单案墙钟：T2 **64.5s**，T3 **85.8s**（均 ≤5min）。采样间隔 ~30s（脚本内建）。

---

## 3. 共享面 owner（前后）

| 时点 | 4096 | 8770 |
|---|---|---|
| pre_snapshot（02:29） | owner **36228**，`/api/health` 200，lease `ready` | owner **39560** |
| post_snapshot（dev 仍在跑） | owner **36228**，health 200 | owner **39560** |
| cleanup_snapshot（清理后） | owner **36228**，health 200 | owner **39560** |

- 本叶对 4096/8770 **只读 attach**（GET/SSE + lease 只读）；**未重启、未停机、未替换**。
- 任务书给的 4096 owner 为 40016；**实测为 36228**（f29 于 02:10 的共享核受控重启已登记，
  非本叶动作）。本叶以实测 36228 为基线并前后核对不变。

---

## 4. T2（逐环；同一目标、同一窗口）

- 目标：kernel `ses_e6274c919ffe2bwSuHRhOGH8J7` / DOM `session_1793644511835_sguux5ga9`（depth 1，无后代）
- 根：`ses_e627506cdffeHE5vnlIQmOpl3z`（本叶新建测试根会话）
- 窗口：02:34:48 prelude → 02:35:51 post（guard 于 hang 注入前启动，任务书步骤顺序）
- guard：`--window-ms 8000 --tick-ms 3000 --grace-ms 500 --confirm-ms 2000 --deadline-s 120 --max-iterations 40 --root-session-id <测试根> --root-mode never --no-repacing --event-path /event`（pid 37000，无窗）

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T2-1 | `activity_events > 0` | **491** | 已闭合 |
| T2-2 | `connected && frames>0 && kernelSource≠null` | true / 1058 / **lease** | 已闭合 |
| T2-3 | `status=terminated && result.confirmed=true` | true / true（silenceMs=9825，state=idle） | 已闭合 |
| T2-4 | `record.frameId == arbitration.result.terminal.frameId` | `result.terminal=null`；`mainActionResult={"ok":true,"state":"cancelled","scope":"subtree"}`（**无 record**）；真实核 record `frameId=trm_bf10857b-276a-40a9-8d55-fbd30dc3da2c`（target tool part 与 parent task part 同值） | **未闭合（不可求值）** |
| T2-5 | 目标节点进 terminated 桶 | `state=running / bucket=running / terminated=false`（+25s；数分钟后复核仍 running） | **未闭合（产品红候选）** |
| T2-6 | 父/根 user 增量 = 0 | parent 0 / root 0；`new_user_messages=[]`；skipped=1 / fallback=0 / prompt=0 | 已闭合 |
| T2-7 | 器械自检 8/8 | ok=true / failed=[] | 已闭合 |

**T2 总三值 = 未闭合**（5/7 绿；T2-4、T2-5 红）。

关键证据：
- `T2/result.json`（完整 payload）、`T2/guard/events.jsonl`、`T2/guard/heartbeat.json`
- `T2/pre_run_test_root_not_found.json`（首次运行因根会话查找条件误用 `agent_of` 失败；已修正为 raw `agent` + no-parent + nonce，非产品问题）

---

## 5. T3（逐环；同一目标、同一窗口）

- 目标：kernel `ses_e626e7369ffeIQreIh3p6LNyCi` / DOM `session_1793644924130_hiodqmjlt`（**depth 2**，后代 2：`ses_e626e6d1…`、`ses_e626e6c3…`）
- 根：`ses_e626ec031ffeDrzt5M1j48mjHO`；父：`ses_e626e803fffe1odTylvpGW2WSj`（depth 1）
- 窗口：02:41:40 prelude → 02:42:49 post
- **口径偏差（显式登记）**：T3 采用 `--guard-stage after_target`——先注入嵌套提示词、等
  depth2+2 后代形态成立后再起 guard（避免 8s 短窗在 B 委派完成前把 B 误判为静默）。
  仍是**同一测试目标、单窗口、guard 驱动终止**；只改变 guard 启动时刻，不放宽任何判据。
- guard pid 27548，无窗；参数同 T2。

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T3-0 | depth>=2 且 descendant_count>=2 | depth=2 / descendants=2 | 已闭合 |
| T3-1 | 守卫驱动逐层解链 | 1× arbitration/terminated，target=depth2 | 已闭合 |
| T3-2 | 父只收 terminal 投影（无 fallback/prompt） | skipped=1 / fallback=0 / parent prompt=0 | 已闭合 |
| T3-3 | 父/根 user 增量 = 0 | parent 0 / root 0 | 已闭合 |
| T3-4 | guard 驱动归因 `guard/failed/arbitrated` | `result.terminal=null`；`terminalAttribution=null`；真实核 record = `human/cancelled/human_terminated`（`trm_c938e4ef-…`） | **未闭合** |
| T3-5 | 窗口内后代全部终态 | 两后代 `state=succeeded`（`missing=[]`；`succeeded` 非 terminated 桶，按既有口径登记 relaxed） | 已闭合 |
| T3-6 | 器械自检 8/8 | ok=true / failed=[] | 已闭合 |

**T3 总三值 = 未闭合**（6/7 绿；T3-4 红）。
- T3-5 的"窗口内"口径：仲裁后 25s 内采样；未使用窗口后收敛判绿。
- 后代在 pick 时 DOM 为 `unknown`，窗口内采样为 `succeeded`；均取自**同窗口内**的快照。

关键证据：`T3/result.json`、`T3/guard/events.jsonl`、`T3/guard/heartbeat.json`。

---

## 6. 归因核对（守卫投影 vs 真实 record）

| 项 | T2 | T3 |
|---|---|---|
| `arbitration.result.terminal` | **null（缺失）** | **null（缺失）** |
| `arbitration.result.terminalAttribution` | **null（缺失）** | **null（缺失）** |
| `parent_notification_skipped.reason` | `terminal_record_absent` | `terminal_record_absent` |
| 真实核 record（target tool part / parent task part） | `trm_bf10857b-276a-40a9-8d55-fbd30dc3da2c` / `human / cancelled / human_terminated` | `trm_c938e4ef-4c1d-4cce-a982-cc1b6cdbe7ba` / `human / cancelled / human_terminated` |
| `mismatch` 字段 | **不存在**（未伪造为 true/false） | **不存在** |

**归因三值 = 未闭合**：任务书要求 `result.terminal.actor/state/cause = guard/failed/arbitrated`
且 `terminalAttribution.record=human ⇒ mismatch=true + 契约例外`；本轮 `result.terminal` 缺失，
**无法表达 mismatch**。未伪造成一致，也未伪造成 mismatch。

### 6.1 根因（live 观测 + 边界实测）

- 守卫 `SessionEntry.session_id` 来自 `/session`，是**核 `ses_*` id**；`MainActionClient.terminate`
  把该 id 原样发给 Cherry 主进程 action server。
- `terminateClusterNode(sessionId)` 生成 `record` 的分支要求能解析父会话
  （`sessionRelay.parentOf(sessionId)`）；核 id 无法解析出 Cherry 父行 ⇒ 走
  `return { ok: true, state: 'cancelled', scope }`（**无 record**）。
  实测 `mainActionResult` 正是该无 record 形状。
- 真实 record 并非不存在：Cherry 的 `terminalContext`（`actor=human` 硬编码）经 abort body
  进入核，核写入 target tool part 与 parent task part，因此 `frameId` 可读；只是**守卫拿不到**。
- 同一 id 空间边界也解释了 T2-5/T3-5 的目标 DOM 状态：action 链按核 id 执行，未向渲染层投递
  Cherry 侧的子会话终态帧，目标节点长期停留 `running`（数分钟后复核仍 running）。
  （T3 后代是自身 `succeeded`，不受影响。）

> 这是**产品/边界缺陷（产品红候选）**，不是器械问题：观测动作均发生（见 §7），
> 同一判据在 RED 反事实下确实会报红（见 §7.2）。

---

## 7. 器械自检与红先证

### 7.1 器械自检（报结论前）

| 项 | 证据 | 结论 |
|---|---|---|
| 器械自检 8/8（T2/T3） | `cdp_connected / anchor_hit / session_selected / composer_ready / injection_readback / time_origin_stable / bundle_stable / panel_open` 全 True，`failed=[]` | ✅ 观测动作发生 |
| 注入类 | `readback.dom_echo.in_dom=true`，`kernel_nonce=true`（两案） | ✅ 注入真实到达核 |
| DOM 类 | `anchor_hit=true`；目标节点与后代节点均在 `nodes[]` 命中（T2 2 节点 / T3 5 节点） | ✅ 非"锚点 0 命中" |
| 进程类 | 4096 owner 36228 = lease pid；8770 owner 39560；自有三口 owner 与 runtime_ports 一致；guard/dev 均 `creationflags=0x08000000` 无窗 | ✅ |
| 红先证（离线） | `python v4_probe.py --selftest-judge` → `ok=true / count=28 / failed=[]`（`02_selfcheck/selftest_v4.json`） | ✅ 判据非恒真 |

> 说明：`--selftest-judge` 按其自身实现向 `test_reports/f27/r9/t3t5/probes/out/` 写了一份
> 自产物（探针自身目录）；本叶未手工改 f27 任何文件。

### 7.2 live 红先证（两跑制，`02_selfcheck/red_first_live.json`）

| 类型 | 断言 | 结果 |
|---|---|---|
| RED | 期望 `activity_events==0` | **AssertionError**（实际 491） |
| RED | 期望 `parent_delta==1` | **AssertionError**（实际 0） |
| RED | 期望 `confirmed==false` | **AssertionError**（实际 true） |
| RED | 期望 `T3 descendants_ok==false` | **AssertionError**（实际 true） |
| GREEN | `activity>0` / stream 绿 / arbitration confirmed / 零父根 delta / 8-8 / T3 前置 / T3 后代终态 / T3 零 delta | **8/8 通过** |
| 检测诚实性 | T2-T4 缺失、T2-T5 未终止、T3-T4 缺失、T3-T5 未终止、T3 归因缺失 | **全部被如实检出** |

`ok=true`（4 RED 全部抛错 + 8 GREEN 全过 + 5 项红环检测成立）。

---

## 8. 修复三项的 live 判定

| 修复 | 声称 | 本轮 live 结果 |
|---|---|---|
| ① 不再向父/根注入裸 user message | 终止后父/根 user 增量 = 0 | **成立**：T2/T3 均 delta=0、skipped=1、fallback=0、prompt=0 |
| ② 守卫 terminal 投影 `guard/failed/arbitrated` + mismatch | `result.terminal` 可求值 | **未成立**：main action 回执无 record → 守卫无 frameId 锚点 → terminal/attribution 均不生成 |
| ③ timeout 竞态（同 key 重取、不回落、不补发） | 无重复父消息 | **未触发**（两案 main action 首调 ~1.8s 成功，无 timeout）；仅离线 pytest 证据（60 passed） |

---

## 9. 清理

| 项 | 状态 |
|---|---|
| 自有 guard | T2 pid 37000 / T3 pid 27548 均由 conductor 精确 PID 停止；无残留 |
| 自有 dev-24 | 按自有 PID 精确停止：launcher 45880、vite-node 38256、electron 37464/23464/31292/35136/41396/43812、esbuild 11800、conhost 25812/41028；**未 `/T`、未按名** |
| 5197 / 9357 / 23357 | **FREE**（cleanup_snapshot bind ✓） |
| 4096 | owner **36228**（前后不变，health 200） |
| 8770 | owner **39560**（前后不变） |
| OFFSET_REGISTRY | append 领用 + append 释放 |
| 非自有进程/会话 | **未触**（只读共享核；未 kill 他线会话） |

---

## 10. 核异常

**未触发**。4096 owner 全程 36228、health 200、lease `ready`；8770 owner 全程 39560。
本轮无 degraded / 无 owner 变更 / 无 guardian respawn 归因于本叶。

---

## 11. 证据索引

- `pre_snapshot.json` / `post_snapshot.json` / `cleanup_snapshot.json`
- `cleanup_pre.json` / `cleanup_post.json`
- `T2/result.json`、`T2/guard/events.jsonl`、`T2/guard/heartbeat.json`、`T2/guard/guard.pid`
- `T3/result.json`、`T3/guard/events.jsonl`、`T3/guard/heartbeat.json`、`T3/guard/guard.pid`
- `02_selfcheck/selftest_v4.json`、`02_selfcheck/red_first_live.json`
- 脚本：`guard_case.py`（单窗单目标 conductor）、`snapshot_env.py`、`spawn_dev24.py`、
  `engage24.py`、`red_first_live.py`、`db_inspect.py`

---

## 12. 未闭合项（append，不删旧项）

| # | 项 | 三值 |
|---|---|---|
| N18 | T2-4 record↔terminal 帧一致 | **未闭合**（`result.terminal` 缺失；真实 record `trm_bf10857b-…` 存在） |
| N19 | T2-5 目标渲染层 terminated 桶 | **未闭合 / 产品红候选**（目标长期 `running`） |
| N20 | T3-4 守卫驱动归因 | **未闭合**（`terminal`/`terminalAttribution` 缺失） |
| N21 | 守卫→主进程 action 的 id 空间边界（核 `ses_*` vs Cherry `session_*`） | **产品红候选（需人类裁是否授权修）**；本轮只验证未改码 |
| N22 | 修复③ timeout 竞态的 live 样本 | **当前不可判定（未触发）**；离线 60 passed |
| N23 | T2-5 目标 DOM 不收敛（与 N21 同域） | 已观测数分钟仍未收敛；不作为"窗口后收敛"判绿 |
