# 叶 T · 独立验证 + 双通道 证据索引（2026-12-08 终止按钮幂等修复）

> 方案源：`.trae/documents/20261208_模块0_终止按钮幂等修复方案.md`（第七章实施契约 + 第四章测试矩阵）。
> 本目录为**验证叶 T** 的 run-scoped 证据汇总；不修改产品代码，只写测试文件 + MDLT recipe/manifest。

## 1. 独立复跑（P/R 既有测试，真实输出）

| 对象 | 直接 vitest | 经适配器 | 结果 |
|---|---|---|---|
| 叶 P `EurekaAgentService.stopDoubleClick.test.ts`（main） | 4 passed | `adapter_existing*` → PASS | **PASS** |
| 叶 R `sendPauseToggle.test.ts` | 1 passed | `adapter_Rsplit_*` → PASS | **PASS** |
| 叶 R `stopIdempotent.test.ts` | 1 passed | `adapter_Rsplit_*` → PASS | **PASS** |
| 叶 R `runActiveDerivation.remount.test.ts` | 1 passed | `adapter_Rsplit_*` → PASS | **PASS** |
| 叶 R `runActiveDerivation.snapshot.test.ts` | 1 passed | `adapter_Rsplit_*` → **BLOCKED(resource_rss_high, child 2288MB>2048)** | **PASS（直接）/适配器 BLOCKED** |

## 2. 对抗新增测试（叶 T 新增，红先证）

主进程：`src/main/services/agents/services/__tests__/`
- `EurekaAgentService.stopIdempotent.adversarial.green.test.ts` → E1a / E2 / E5②（**PASS**，`adapter_final_*`）
- `EurekaAgentService.stopIdempotent.adversarial.e1bug.test.ts` → E1b（**RED=缺陷在场**，`adapter_final_*` FAIL）

渲染：`src/renderer/src/pages/agents/hooks/__tests__/`
- `stopRunActive.adversarial.green.test.ts` → E3 / E4a/b/c / E5① / E5③（**PASS**，`adapter_final_*`）
- `stopRunActive.adversarial.e5d-bug.test.ts` → E5④（**RED=缺陷在场**，`adapter_final_*` FAIL；对照臂 PASS）

## 3. 四值结论（硬判据）

| 案 | 判据 | 四值 |
|---|---|---|
| E1a 新 run 不折叠（有 idle 观测） | run2 产独立 record（frameId/stopKey 均异） | **PASS** |
| **E1b 新 run 不折叠（2s 窗内无 idle 观测）** | run2 必须产独立 record | **FAIL**（run2 折叠回 run1：`frameId=b1`, `stopKey=...:1`） |
| E2 双路径并发（A abortK + B IPC） | root record 恰 1 | **PASS**（distinct frame=1） |
| E5② 二次 stop 不短路 | 第二次仍发起根 interrupt 且返回收敛结果 | **PASS** |
| E3 历史快照不误显 | loading=true 无 intent/authority ⇒ buttonVisible=false | **PASS** |
| E4 重挂载恢复 | authority/probe running ⇒ 恢复 + 补种 intent | **PASS** |
| E5① 连点 2 次 | 有效动作=1、不 flip 回 send、stopping 恰一次 | **PASS** |
| E5③ send→pause→stopping→send | 三态成立 | **PASS** |
| **E5④ 旧 run 终态不影响新 run** | 旧 run terminal（runId 可区分）不得清新 run intent | **FAIL**（监听忽略 `detail.runId`，旧终态无条件清 intent） |

## 4. 关键缺陷（供 group lead 定夺，均不在本叶修复）

### D1（硬，症状②级）E1b：新 run 在 2s 空闲窗内被折叠
- 复现最小序列（main 单测）：`finalizeHumanGlobalStop(run1)` → 直接 `finalizeHumanGlobalStop(run2, 新 busy)`（中间无 idle 观测）⇒ 第二次返回 run1 record（`rec2.frameId=b1`、`stopKey=global-stop:root:run:root:<t>:1`）。
- 根因：`resolveRootStopKey`（`EurekaAgentService.ts:8216`）仅当 `hasRecord && idleConfirmed` 才推进 epoch；`markRootStopIdle` 只在「no-op 停止」(`:8507`) 或 `computeSubtreeActivity(bindRunIds:true)` 非活动观测(`:7513`) 触发。若 2s 轮询未落在空闲窗，`idleConfirmed` 恒 false，`currentRunId` 固定 run1 ⇒ run2 折叠。
- 后果：run2 的**根 interrupt 仍会触发**（`interruptKernelSessionById` 在 record 去重之前，`:8536`），故「内核停不下来」不成立；但 run2 的**记录 run 身份错误**（返回 run1 record），违反 I9 新 incarnation；renderer 若按 record runId 做 run-gate，run2 停止键/终态收敛可能滞后至 authority 轮询（≤2s）。
- 证据：`adapter_final_*/T_E1b_red/`。

### D2（症状④）E5④：旧 run 终态无条件清新 run 意图
- `useTopicRunActive.ts:163-177` 与 `AgentSessionMessages.tsx:422-439` 的 `eureka:cluster-terminal/session-terminal` 监听仅校验 `id`+`state`，**忽略 `detail.runId`**（该字段实际由 `useClusterTreeActions.ts:501` 派发）。一条旧 run 的迟到终态会清除新 run 的 runIntent ⇒ 新 run 停止键被误收。
- 与冻结契约 §7.2「run 匹配终态 fact（runGate.decideV2FactRunGate）」不一致；runIntent store 亦不携带 runId。
- 证据：`adapter_final_*/T_E5d_red/`。

### D3（回归）R 改 `canAbort` 破坏既有测试 9 例
- `AgentSessionInputbar.r17j1.test.tsx`：**5 failed**；`AgentSessionInputbar.d4canAbort.test.tsx`：**4 failed / 2 passed**。
- 直接原因：R 新增 `useTopicRunActive` 传递性 import `useSubagentStopIntent`，既有测试对 `@renderer/store/subagentStopIntent` 的 mock 未补该导出 ⇒ `No "useSubagentStopIntent" export is defined ...`（AGENTS §4.8 行为差异 1，导出面完整性）；另 `canAbort` 语义由 `loading && streamingAskIds` 改为 `runActive`，旧契约测试未同步。
- 证据：`d4canAbort.out.txt` / `r17j1.out.txt`。

## 5. 通道 B（MDLT）

- 注册（人类授权写面）：`recipes.yaml` += `ui_stop_idempotent_double` v0.0.0、`ui_stop_button_toggle` v0.0.0；manifests += 两同名 `.md`。hard gate 结构校验均 **ok=true**（`channelB_gate_*/summary.json.manifest_validations`）。
- P0 前置：`channelB_P0/preflight.json` = **BLOCKED(no_live_dev_ui)**（cdp 9333 free / vite 5173 free；仅核 23336 healthz=200）。UI MDLT 无法注入。
- 四值：**BLOCKED**（非 FAIL，非 PASS）。执行入口：`mdlt_runner.py --recipe ui_stop_idempotent_double|ui_stop_button_toggle`（hard）。

## 6. 资源口径（适配器）

- avail 全程 >9.8GB（≥6144 通过）。
- 渲染 jsdom 全量 store 导入峰值 child≈2.02–2.29GB；vitest runner 需 `--rss-limit-mb 2048`（§4.16 纯逻辑 renderer U-3=A/U-5=A 例外）。去掉 `@renderer/store` 全量导入的瘦身测试 child≈1.21GB。
- 单案 ≤120s、整轮 ≤120/300s，全部满足；适配器无窗 spawn（CREATE_NO_WINDOW）。

---

# 第二轮复验（P/R 修复后，叶 T 独立复跑）2026-12-08

统一证据：`verify_fix_20261208_135435/`（适配器 6 case 全 PASS，exit_code=0，total_wall=53.5s，rss-limit 2048）。

| Case | 覆盖 | 适配器四值 |
|---|---|---|
| T_P_stopDoubleClick | P 原测（含「并发连点折 1」+「D1 run2 独立 record」） | PASS |
| T_main_green | 叶 T E1a / E2 / E5② | PASS |
| T_E1b_fixed | 原 RED（无 idle 观测新 run 折叠）→ 现绿 | PASS |
| T_renderer_green | 叶 T E3 / E4 / E5① / E5③ | PASS |
| T_E5d_fixed | 原 RED（旧 run 终态清新 run）→ 现绿（含异 id 对照） | PASS |
| T_D3_r17j1_d4 | r17j1(6) + d4canAbort(6) 回归 | PASS |

## D1（E1b 新 run 不折叠）→ PASS
- P 改动：`finalizeHumanGlobalStopInner` 用 `computeSubtreeActivity(bindRunIds:true)`；stopKey 优先 `activity.runningRuns[root].runId`；`currentRootStopEpoch` 去掉首停钉死。
- 独立确认：run1 stop → 无 idle → run2 stop ⇒ record2（frameId/idempotencyKey 均 ≠ run1）；同 run **并发**连点（Promise.all）⇒ 1 record。
- **残余（trade-off，供 group lead 判）**：run 身份来自 incarnation（每次 finalize 结束 incarnation ⇒ 下一停新 seq），故**顺序**（非并发、超出 inflight 窗）重复点击同一仍在跑的 run 会产独立 record（即 E1b 语义）。无 idle 观测时无法区分「同 run 顺序重复点击」与「新 run」，P 选择优先 D1 正确性。断言/判据未放宽。

## D2（E5④ run-match 清 intent）→ PASS
- P/R 改动：`runIntent.ts` 新增 `terminalMatchesRun(detail, currentRunId, currentRunStart)`；`useTopicRunActive`(:167-190)/`AgentSessionMessages`(:423-444) 两处 terminal 监听改用该门 + `currentRunIdOf`。
- 独立确认：`detail.runId=run-OLD` 且当前 run 不同 ⇒ intent 保留；当前 run 匹配 ⇒ 清；异 id 对照不影响。
- 残余：`detail.runId` 缺失且 `currentRunIdOf` 不可判定 ⇒ 回退按 id 清（fail-soft，`runActiveDerivation.runMatch.test.ts` 已登记）。

## D3（回归）→ PASS（断言意图未放宽）
- `r17j1` 6/6、`d4canAbort` 6/6（适配器 2 文件 12 tests PASS）。
- 审查：断言仍含 idle⇒false(A4-F3)、running⇒true(A4-F2)、历史快照不误显(J1-6/A4-F2)、委派不参与活动位(J1-1)、D3 守卫不清 loading(A4-F5)，且带 red-first `expect(red).toBeInstanceOf(Error)` 反事实锚。R 仅补 `useSubagentStopIntent` mock 导出（§4.8 行为差异 1）与 canAbort→runActive 契约迁移，未删/放宽断言。

## 回归面
- P 原测 5/5（含新增 D1 案）；f39W2Pure + rootTerminal + r15StopFresh = 3 文件/35 tests PASS；R 4 原测 + runMatch 新测 = 5 文件/6 tests PASS。无新红。

## 通道 B
- P0 仍 `BLOCKED(no_live_dev_ui)`（cdp 9333 / vite 5173 free；核 23336 healthz=200）。证据 `channelB_P0/preflight_verify.json`。recipe 注册不变（两 recipe hard gate 均 ok=true）。

---

# 第三轮复验（R §7.2-bis authority not-running 误清修复 + snapshot 降 RSS）2026-12-08

统一证据：`r3_renderer_20261208_143427/`（适配器 10 case 全 PASS，exit 0，wall 53.3s）+ `r3_main_20261208_143533/`（6 case 全 PASS，exit 0，wall 23.0s）。
注意：本机 vitest **多 filter / 全路径 filter 会退化为跑全 renderer 套件**（超时），故每 case 用**单 basename filter** 单独跑（复现稳定）。

## 1. 启动窗（症状③）四值
| 案 | 判据 | 四值 |
|---|---|---|
| R_new1 slow-start | authority 连续3轮 `{active:true,running:[],unknown:false}`+assistant=pending ⇒ intent 保持/按钮可见 | **PASS** (`runActiveDerivation.startWindow` 3/3) |
| R_new2 mark→assistant 窗 | mark 后无 assistant、authority not-running 3轮（age<grace 10s）⇒ intent 保持 | **PASS** |
| R_new3 自然完成 | assistant→success + not-running 2轮（seenActive 后）⇒ 清 intent/按钮消失 | **PASS** |
| **ADV1 隔离 `active:true`**（叶 T 新增） | grace 过期+无 assistant+seenActive=false，仅 active=true 保 intent；转 inactive 2轮清 | **PASS**（证明 R_new1 真用 active 正证据，非蒙混） |
| **ADV2 守卫互不吞**（叶 T 新增） | active∧assistant∧intent 5轮不清；翻 inactive+success **第1轮不清**（证计数被归零）、第2轮清 | **PASS** |
| **ADV3 隔离 `hasActiveAssistant`**（叶 T 新增） | active=false+running=[]+grace过期，仅 assistant=processing 保 intent；success 后2轮清 | **PASS** |

- 新增对抗文件（只写测试）：`src/renderer/src/pages/agents/hooks/__tests__/stopRunActive.adversarial.startWindowIsolation.test.ts`（ADV1/2/3，1 file/3 tests PASS）。

## 2. snapshot 资源（适配器）
- `T_snapshot` adapter_status **PASS**（counts BLOCKED=0）；`child_rss_mb_max=1292.2MB <2048`，`adapter_rss_mb_max=32.4MB`，`avail_mb_min=13665.8`。R 已改轻量 mock `@renderer/store`（不再全量导入，原峰值 2288MB→1292MB）。未抬墙（2048/6144）。

## 3. 回归面（单 filter 各案）
- renderer 10 case 全 PASS：startWindow / advIsolation / snapshot / r17j1 / d4canAbort / runMatch / e5d / sendPauseToggle / remount / stopIdempotent。
- main 6 case 全 PASS：P stopDoubleClick / main_green / e1bug / f39W2Pure / rootTerminal / r15StopFresh。
- **断言未放宽**：r17j1 保留 idle⇒false(L317)/running⇒true(L340)/快照不误显(L391)/委派不参与，带 red-first `toBeInstanceOf(Error)`(L327/400)；d4canAbort A4-F3 idle⇒false(L617)+正例(L619)+red(L621)、A4-F2 running、A4-F4/F5 loading 守卫均在。

## 4. D1/D2/D3 不回退
- D1：`EurekaAgentService.stopDoubleClick` PASS；`adversarial.e1bug`（原 RED）PASS。
- D2：`runDerivation.runMatch` + `stopRunActive.adversarial.e5d` PASS。
- D3：r17j1 6/6 + d4canAbort 6/6 PASS。

## 5. 通道 B
- P0 仍 `BLOCKED(no_live_dev_ui)`（cdp 9333/vite 5173 free，核 23336 healthz=200）。证据 `channelB_P0/preflight_r3.json`。

## 6. 四症状终判（本三轮验证范围内）
- ① 连点幂等：并发折叠 1 record（P 测）+ 连点门控 1 次动作（E5①）→ **PASS（机测）**
- ② 偶发不可终止：根 interrupt 在 record 去重前必触发（E5②/P 测）→ **PASS（机测）**；真机端到端待 MDLT
- ③ 输入后按钮不出现：启动窗 activity.active/pending/grace 三守卫保 intent（R_new1/2/3+ADV1/2/3）→ **PASS（单元）**；真 DOM 待 MDLT
- ④ 终止/运行态幂等：D1 新 run 独立 record + D2 旧终态不清新 run → **PASS（单元）**
> 真机 UI（DOM 图标 flip / 真实核 session.terminal 恰1）仍属通道 B，未取证。

---

# 第四轮复验（R §7.2-ter 移除子树 activity.active 保根 intent + R_new4）2026-12-08

证据：`r4_renderer_20261208_144801/`（10 case PASS，exit0，wall 49.3s）+ `r4_main_20261208_144857/`（5 case PASS，exit0，wall 19.1s）。

## 1. 源码确认（activityActive 守卫已移除）
- `useTopicRunActive.ts` 中 `activity.active` **仅出现在注释**（L23 文档 / L190「不再读」），逻辑层无任何使用。
- 轮询 tick：`running = runningSessionIds.includes(root)`；`setAuthoritativeRunning(running)`（仅由 root running 置真）；
  保 intent 仅 `running` / `hasActiveAssistant`(B) / grace+!seenActive(D)；清除 = intent ∧ ¬assistant ∧ 连续 2 轮 root not-running。**无子树 active 守卫** ⇒ PASS。

## 2. R_new4 / ADV1 / R_new1-3 四值
| 案 | 判据 | 四值 |
|---|---|---|
| R_new1 | active:true+running:[]+assistant=pending 3 轮 ⇒ 保 intent（由 B 承担，非 active） | PASS |
| R_new2 | mark 后无 assistant、not-running 3 轮（<grace）⇒ 保 | PASS |
| R_new3 | processing→success + 2 轮 ⇒ 清 | PASS |
| **R_new4** | `{active:true,running:['child']}`+根 assistant=success(seenActive) ⇒ 2 轮清 intent/runActive=false | **PASS**（断言要求「清除」，红先证：保留旧守卫必 FAIL） |
| **ADV1（§7.2-ter 修订）** | 子树 active=true + grace 过期 + 无 assistant ⇒ **不得**保根 intent，2 轮必清 | **PASS**（R 改为更严格「必清」，非放宽） |
| ADV2 | assistant∧intent 5 轮不清；翻 success 第1轮不清、第2轮清（计数归零） | PASS |
| ADV3 | active=false+running=[]+grace过期，仅 assistant=processing 保 | PASS |
| **ADV4（叶 T 新增·item5）** | `runningSessionIds=['child']`+子树 active+根 grace 过期无 assistant ⇒ 根 intent 清/runActive=false/authoritativeRunning=false（后代不保根） | **PASS** |

startWindow 4/4（`T_startWindow`）、advIsolation 4/4（`T_advIsolation`）。
ADV1 修改方向审查：R 将 ADV1 从「active 保 intent」改为「active 也必清」——**更严格**，非放宽；ADV2/3 保留。

## 3. snapshot 适配器
`T_snapshot` adapter_status **PASS**，counts BLOCKED=0；`child_rss_mb_max=1214.6MB <2048`、adapter 32.4MB、avail_min 13506.9。未抬墙。

## 4. 回归面（单 filter 各案）
renderer 10/10 PASS（startWindow/advIsolation/snapshot/r17j1/d4canAbort/runMatch/e5d/sendPauseToggle/remount/stopIdempotent）；main 5/5 PASS（stopDoubleClick/e1bug/f39W2Pure/rootTerminal/r15StopFresh）。
断言未放宽：r17j1 red 锚 2 处、d4canAbort red 锚 4 处均在；idle⇒false/running⇒true/快照不误显/委派不参与保留。

## 5. D1/D2/D3 不回退
D1 `stopDoubleClick`+`e1bug` PASS；D2 `runMatch`+`e5d` PASS；D3 `r17j1`6 +`d4canAbort`6 PASS。

## 6. 通道 B
P0 `BLOCKED(no_live_dev_ui)`（cdp 9333 / vite 5173 free；核 23336 本轮 URLError——较上轮新增核 down）。证据 `channelB_P0/preflight_r4.json`。

## 7. 四症状终判（机测范围）
① 连点幂等 PASS；② 根 interrupt 必触发 PASS；③ 启动窗按钮保持（B/D 守卫）PASS + **根回合结束仅后代活跃 ⇒ 停止键收回（R_new4/ADV4）PASS**；④ D1/D2 PASS。
残余：真机 UI（DOM flip / 真实核 session.terminal==1）待通道 B；D1 顺序重复点击 trade-off；核 23336 本轮 down（共享面，非本支线）。

---

# 第五轮 · 通道 B（MDLT）正式执行尝试 2026-12-08（人类批准 dev-default）

## 结果：**BLOCKED(no_live_dev_ui)**（P0 未过，未注入）
- 14:57 复核时旧 dev-default（vite5173/cdp9333/api23334/kernel23336 pid28368/bridge8770 pid21992）曾在线（/health、kernel/bridge healthz 200）。
- 15:03:55 由**他方**（非本叶）relaunch dev-default：新 electron main **pid 5220**（api 23333、8075），`--remote-debugging-port=none`；**vite 5173、CDP 9333 均未监听**（prebuilt 模式，无 UI debug 面）；共享 kernel 23336 → pid 29048、bridge 8770 → pid 29032（被替换）；`runtime_ports.json` 被改写为 `{api:23333}`。
- 15:08 复核：CDP 9333 false、vite 5173 false；`/v1/agents`=**403**（缓存 key 与实例不符）；kernel/bridge 200。
- 本叶**未重启/未杀死/未清场**任何进程，仅只读探针；prewarm 仅在 9333 可达时对空页 target 生效（本次 9333 已不可达，未触及 UI）。
- 判定：无 CDP/UI debug 面 ⇒ 无法真实注入 ⇒ **BLOCKED(no_live_dev_ui)**；P1/P2 未执行（P0 门禁），未伪造 PASS。

## 证据（run-scoped）
- `mdlt/P0/preflight_blocked.json`：六项 check 明细（cdp/vite/api/kernel/bridge/electron rdp/8075）。
- `mdlt/P0_adapter_20261208_150838/`：首次适配器（该版脚本 rc=0 误记 PASS(rc)，已废弃不作为结论）。
- `mdlt/P0_blocked_20261208_150904/`：最终适配器跑（非 PASS，rc 非零；product verdict=BLOCKED，以 preflight JSON 为准，B-106）；manifest `ui_stop_idempotent_double` hard gate 校验 ok=true。

## 解除 BLOCKED 所需（交 group lead / 人类）
1. 需一个 **CDP 启用 + vite dev 面**的 dev-default（即 14:50 那种 `--remote-debugging-port=9333` + vite 5173 的实例）；当前 prebuilt 实例无 CDP，本叶不得重启，需他方/人类协调拉起或授权。
2. 若允许本叶自行 `start_dev` 拉起 CDP 实例（属“重启/起实例”，当前授权为“只使用不重启”，故未做）⇒ 需显式授权。
3. apiKey 取运行实例当前 `config.apiKey`（缓存 key 403 不可用）；P0 agent_api 需 200。
