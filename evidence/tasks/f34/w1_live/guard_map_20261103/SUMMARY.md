# f34 · W1 · live 合窗验证（offset 24）· f34 映射复验 + T2/T3

> 执行者：GL-S5-W1-INFRA / live 合窗验证叶
> 日期：2026-11-03（资源窗口 03:36–03:52）
> 实例：**一个 dev 实例（offset 24）内顺序跑 f34 → f27**；vite 5197 / cdp 9357 / api **23357**（`runtime_ports_dev-24.json` 权威）
> 共享面：核 4096 owner **36228** / 桥 8770 owner **39560**——**只 attach，未重启/未停机/未替换**
> 三值口径：`已闭合` / `未闭合` / `当前不可判定`；不放宽判据、未观测不判绿
> 写面：`test_reports/f34/**`、`test_reports/f27/**`、`OFFSET_REGISTRY.md`（append）；未改产品代码 / `public/**` / `.eureka/**` / `AGENTS.md` / git

---

## 1. 结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **映射生效** | **已闭合** | `main_action_attempt.actorSessionId` = `session_1793648321882_whoohv275`；`mappedSessionId` = `session_1793648355791_wz46nbeaa`（T2）；T3 同为 `session_*`；`mappingSource` = dev-24 `agents.db`；`main_action_mapping_missing` = 0 |
| **T2 总** | **未闭合（6/7）** | T2-1/2/3/4/6/7 绿；**T2-5 红**（目标 DOM 仍 `running` / `terminated=false`） |
| **T3 总** | **已闭合（7/7）** | T3-0/1/2/3/4/5/6 全绿；T3-4 = `guard/failed/arbitrated`，`mismatch=true`（如实） |
| 共享面 | 全程 OK | 4096 owner 36228（health 200）/ 8770 owner 39560，前后不变 |
| 核异常 | 未触发 | 无 degraded / 无 owner 变化 / 无 guardian respawn 归因于本叶 |

> **口径说明（T2-4）**：`arbitration.result.terminal.frameId` = `trm_667898bf-191c-44f2-aec4-1cd4e9fe237c`；同一真实 terminate record 位于 `arbitration.result.mainActionResult.record`（以及 `main_action_ok.record`），frameId **完全相同**；`arbitration.result.record` 顶层键**不存在**（投影形状差异，不是帧不一致）。判 T2-4 = 已闭合（帧一致），并在证据中保留该形状差异。

---

## 2. 资源门（AGENTS §4.16）

| 时点 | FreePhysicalMemory (MB) | 判定 |
|---|---|---|
| spawn 前（03:36 复测） | **11960** | ✅ ≥8500 |
| dev 就绪（03:37） | 9461 | ✅ |
| T2 prelude / wait / post | 10012 / 9499 / 9220 | ✅ |
| T3 prelude / wait / post | 8893 / **8518（全轮最低）** / 9065 | ✅ |
| f27 phase（turn1 / turn2） | 9310→9074 / 9054→**8647** | ✅ |
| f27 swap（no-seam / seam） | 9061→9433 / 8957→9117 | ✅ |
| 清理后 | **11879** | ✅ |
| 是否触发 `<6144` 停手 | **否**（最低 8518MB） | 未停手 |

- 单案墙钟：T2 **76.6s**，T3 **78.6s**；f27 phase **10.3s / 7.9s**，swap **91.4s / 91.5s**（均 <5min）
- 运行中每 ~30s 采样（T2/T3 conductor 内建 `pick-target` / `wait-arbitration` 采样；f27 pre/post 采样）
- 装置无窗：`creationflags=0x08000000`；`node.exe` 经 Python `subprocess`

---

## 3. 共享面 owner（前后）

| 时点 | 4096 | 8770 |
|---|---|---|
| pre_spawn（03:36） | owner **36228**，`/api/health` 200 `{"healthy":true}` | owner **39560** |
| post_ready（03:37） | owner **36228** | owner **39560** |
| post_live（03:51） | owner **36228**，health 200 | owner **39560** |
| post_cleanup（03:52） | owner **36228**，health 200 | owner **39560** |

- 本叶对 4096/8770 **只读 attach**（GET/SSE/lease）；**未重启、未停机、未替换**。
- `23333`（人类 Cherry）owner 38440 全程未触。

---

## 4. 映射验证（先验项）

| 字段 | T2 | T3 | 判定 |
|---|---|---|---|
| `main_action_attempt.sessionId` | `ses_e623a16a5ffeyvU69Xj3njlIFT`（核身份键） | `ses_e62387284ffe5dHFg83POWThDR` | 事件面保留核 id（身份） |
| `main_action_attempt.mappedSessionId` | **`session_1793648355791_wz46nbeaa`** | **`session_1793648463274_97q6172kx`** | ✅ Cherry id |
| `main_action_attempt.actorSessionId` | **`session_1793648321882_whoohv275`** | **`session_1793648458901_oke4ylqro`** | ✅ Cherry id |
| `mappingSource` | `...\instances\dev-24\userData\Data\agents.db` | 同 | ✅ 显式 `--agents-db` + `--no-agents-db-auto` |
| `main_action_mapping_missing` | 0 | 0 | ✅ |
| `mainActionResult.record.targetSessionId` | **`session_...wz46nbeaa`** | **`session_...97q6172kx`** | ✅ 实际动作使用映射 id |
| `main_action_ok.actorSessionId`（事件面） | `ses_e623a8c3fffeVAp07dTqOQOCQI` | `ses_e623883b1ffe6tUwKSqgcSIl7h` | ⚠ 事件面回退核 id（**仅事件字段**，不影响实际调用） |

**判定**：映射**已生效**——实际 `terminateClusterNode` 调用使用 `mappedSessionId` / `actorSessionId`（均为 `session_*`），record 的 target/parent 也是 Cherry id。
**透明登记**：`main_action_attempt.sessionId` 顶层仍为核 `ses_*`（守卫以核 id 标识目标）；若按任务书**字面**要求「sessionId 也必须是 session_*」，则该字面项不满足，但实际调用 ID 已是 Cherry id（`mappedSessionId`）。`main_action_ok.actorSessionId` 亦回退核 id——事件面不一致，建议守卫后续统一（本叶不改产品代码）。

---

## 5. T2（单目标 / 单窗口 / 禁两段拼接）

- 目标：kernel `ses_e623a16a5ffeyvU69Xj3njlIFT` / DOM `session_1793648355791_wz46nbeaa`（depth 1，无后代）
- 根：`ses_e623a8c3fffeVAp07dTqOQOCQI`（本叶新建测试根）；守卫 `--root-session-id` 该根
- 窗口：03:38:40 prelude → 03:39:56 post；guard pid 5336（无窗，`--window-ms 8000 --tick-ms 3000 --grace-ms 500 --confirm-ms 2000 --deadline-s 120 --max-iterations 40 --root-mode never --no-repacing --agents-db <dev-24 db> --no-agents-db-auto`）
- 提示词：委派 1 个全新子代理执行 `time.sleep(300)`；单窗口内由**守卫**终止（无 UI 终止）

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T2-1 | `activity_events > 0` | **3555** | 已闭合 |
| T2-2 | stream 已连接 + frames>0 + kernelSource | true / **7184** / **lease** | 已闭合 |
| T2-3 | `status=terminated && confirmed=true` | terminated / true / state=idle / silenceMs=9271 | 已闭合 |
| T2-4 | record.frameId == terminal.frameId | terminal=`trm_667898bf-191c-44f2-aec4-1cd4e9fe237c`；record（`mainActionResult.record`）=**同值**；核真实 record（target part `prt_19dc5f58f001…` / parent part `prt_19dc5df140013…`）=**同值**；`arbitration.result.record` 顶层键缺失（形状） | 已闭合（口径见 §1） |
| **T2-5** | 目标渲染层 terminated | `state=running / bucket=running / terminated=false`；+25s 仍 running | **未闭合（产品红候选）** |
| T2-6 | 父/根 user delta = 0 | parent 0 / root 0；`new_user_messages=[]`；skipped=1（reason=`terminal_record_present`）/ fallback=0 / parent_message_calls=0 | 已闭合 |
| T2-7 | 器械自检 8/8 | 8/8 True（cdp_connected / anchor_hit / session_selected / composer_ready / injection_readback / time_origin_stable / bundle_stable / panel_open），`failed=[]` | 已闭合 |

**T2 总三值 = 未闭合（6/7；T2-5 红）**。

---

## 6. T3（guard 驱动，depth≥2、后代≥2；`--guard-stage after_target`）

- 目标：kernel `ses_e62387284ffe5dHFg83POWThDR` / DOM `session_1793648463274_97q6172kx`（**depth 2**）
- 后代 2：kernel `ses_e62386c75…` / `ses_e62386d7…`；DOM `session_...64581_x80jgzl9n` / `session_...64847_qg8s0r5fa`
- 根：`ses_e6238ab8cffenb2EM0TknrJjRK`；父：`ses_e623883b1ffe6tUwKSqgcSIl7h`（depth 1）
- 口径：先注入嵌套提示词，等 depth2+2 后代形态成立后再起 guard（`--guard-stage after_target`）——**同一目标、单窗口、guard 驱动终止**；只改 guard 启动时刻，不放宽判据。guard pid 36188（无窗）

| 环 | 判据 | 实测 | 三值 |
|---|---|---|---|
| T3-0 | depth≥2 且 descendant_count≥2 | depth=2 / descendants=2 | 已闭合 |
| T3-1 | 守卫驱动逐层解链 | 1× `arbitration/terminated`，target=depth2 | 已闭合 |
| T3-2 | 父只收结构化 terminal 投影（无 fallback/prompt） | skipped=1（reason=`terminal_record_present`）/ fallback=0 / parent_message_calls=0 | 已闭合 |
| T3-3 | 父/根 user 增量 = 0 | parent 0 / root 0 | 已闭合 |
| T3-4 | 归因 `guard/failed/arbitrated` | terminal actor/state/cause = **guard/failed/arbitrated**；`terminalAttribution.record` = human/cancelled/human_terminated；`mismatch=true`；`source=guard_projection` | 已闭合 |
| T3-5 | 窗口内后代全部终态 | 两后代 `state=succeeded`，`missing=[]`（`succeeded` 属 completed bucket，按既有口径登记） | 已闭合 |
| T3-6 | 器械自检 8/8 | 8/8 True，`failed=[]` | 已闭合 |

**T3 总三值 = 已闭合（7/7）**。
**透明登记**：T3 目标自身 DOM 仍 `running / terminated=false`（与 T2-5 同源渲染层缺口）；T3 环集不要求目标 DOM 终止，故不据此改判 T3 总三值，但该缺口作为跨案产品红候选保留。

---

## 7. 归因核对（守卫投影 vs 真实 record）

| 项 | T2 | T3 |
|---|---|---|
| `result.terminal` | `trm_667898bf-…` / guard/failed/arbitrated | `trm_df652025-…` / guard/failed/arbitrated |
| `result.terminalAttribution.record` | human/cancelled/human_terminated（同 frameId） | human/cancelled/human_terminated（同 frameId） |
| `mismatch` | **true**（如实，不伪造一致） | **true** |
| 真实核 record（target part / parent task part） | 同 frameId | 同 frameId |
| `parent_notification_skipped.reason` | `terminal_record_present` | `terminal_record_present` |

**结论**：守卫投影与真实 record **仍有 mismatch**——这是设计预期（守卫归因 `guard/failed/arbitrated`，核 record 归因 `human/cancelled/human_terminated`），且守卫**如实标注 mismatch=true**；帧锚点（frameId）一致。相较上一轮（`terminal`/`terminalAttribution` 缺失、reason=`terminal_record_absent`），本轮**投影已生成**。

---

## 8. 器械自检与红先证

- **器械自检**：T2/T3 均 8/8；注入 readback 在 DOM 与核两侧命中；锚点命中（T2/T3）、目标/后代节点均在 `nodes[]`；CDP/timeOrigin/bundle 稳定。
- **红先证（两跑制）**：`02_selfcheck/red_first_live.json`
  - RED 8/8 全部 `AssertionError`（activity==0 / parent_delta==1 / confirmed==false / mapping actor 为 `ses_*` / record≠terminal / T3 归因为 human / T3 后代非终态 / T3 depth<2）
  - GREEN 14/14 通过（含 mapping、frame 一致、零父/根 delta、8/8、T3 前置/归因/后代终态）
  - `ok=true`；红环检测：T2-5 未终止被如实检出；T2-4 帧一致独立复算为真；T3 归因/后代绿检测成立。

---

## 9. f27（同一 dev 实例）→ 详见 `test_reports/f27/w1/live/r6/SUMMARY.md`

- 同帧替换：seam 标定下 ghost 可见 37 帧 → 替换 commit（`swapFrame=783`，ghost=1 + 真实节点 + `same-frame` / `gap-frames=0` / `gap-ms=0`）→ 下一 commit `ghost=0`；无 97 帧空窗；`data-r9-swap-ghost` 全程 0。**无 seam 时 ghost 窗口 = 0 帧**（同一提示词，ghost 不可见；真实节点直接出现且无 swap 标记）——如实另报。
- 相位：**未观测到 `preparing`**（两次纯文本回合均为 `idle → working → idle`，`data-r9-root-phase-evidence=assistantText`）→ **未闭合（红）**。

---

## 10. 清理

| 项 | 状态 |
|---|---|
| 自有 guard | T2 pid 5336 / T3 pid 36188 由 conductor 精确 PID 停止；清理时 `alive=false` |
| 自有 dev-24 | launcher 34556 子树 + 端口 owner 精确 PID 逐一 `terminate`（未 `/T`、未按名）：vite 37532 / electron 13544+22540/27424/30288/40244/40880 / esbuild 41576 / conhost 42452/11960；launcher 34556 在子进程退出后**自退** |
| 5197 / 9357 / 23357 | **FREE**（cleanup `listening` 全 false） |
| 4096 | owner **36228**（前后不变，health 200） |
| 8770 | owner **39560**（前后不变） |
| OFFSET_REGISTRY | append 领用 + append 释放 |
| 非自有进程/会话 | **未触**（只读共享核；未 kill 他线会话） |

`cleanup.json` verdict = **PASS**（shared_kernel_4096_unchanged=true / shared_bridge_8770_unchanged=true）。

---

## 11. 核异常 / 闸门

- **未触发核异常**：4096 owner 全程 36228、health 200、lease `ready`；8770 owner 全程 39560；无 degraded / respawn 归因于本叶。
- **未命中闸门**：未写产品代码 / `public/**` / `.eureka/**` / `AGENTS.md` / git；未重启/停止共享面。

---

## 12. 证据索引

- `pre_snapshot.json` / `post_ready_snapshot.json` / `post_snapshot.json` / `cleanup_snapshot.json` / `cleanup.json`
- `T2/result.json`、`T2/guard/{events.jsonl,heartbeat.json,guard.pid}`；`T3/result.json`、`T3/guard/{events.jsonl,heartbeat.json,guard.pid}`
- `guard/t2/**`、`guard/t3/**`（guard 目录副本）
- `02_selfcheck/red_first_live.json`
- 脚本：`guard_case.py`（单窗单目标 conductor，patched 显式 `--agents-db` + 30s avail 采样）、`red_first_live.py`、`snapshot_env.py`、`spawn_dev24.py`、`cleanup_dev24.py`、`dom_probe.py`、`db_inspect.py`
- 产品模块哈希（本窗）：`f34_eureka_guard.py` `117349CA…C6213BB`；`f34_session_mapping.py` `206ED28A…B8886BF0`

---

## 13. 未闭合项（append，不删旧项）

| # | 项 | 三值 |
|---|---|---|
| N24 | T2-5 目标渲染层 terminated | **未闭合 / 产品红候选**（+25s 仍 running；与 N19/N23 同域） |
| N25 | `arbitration.result.record` 顶层键缺失（record 仅在 `mainActionResult.record` / `main_action_ok.record`） | **观察项**（帧一致已证；建议守卫事件面补齐） |
| N26 | `main_action_attempt.sessionId` / `main_action_ok.actorSessionId` 事件面仍为核 id | **观察项**（实际调用已用映射 id；事件面不一致） |
| N27 | f27 相位缺 `preparing`（两次纯文本回合） | **未闭合（红）**（详见 f27 SUMMARY） |
| N28 | f27 无 seam 时 ghost 窗口 = 0 帧（同帧替换不可见） | **观察项**（seam 标定下同帧合同成立） |
