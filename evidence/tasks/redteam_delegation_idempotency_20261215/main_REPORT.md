# 主进程红队验证报告：委派条状态幂等一致性（人类感知 = 真实状态）

- 日期：2026-12-15
- 角色：主进程红队验证叶（只读生产代码；仅新增 2 个红队测试文件与本报告）
- 剧本档：`.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md`
- 变更档：`.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`
- 参照报告：`test_reports/delegation_bar_20261215/verify_report.md`
- 写面登记：`.trae/specs/s5-finalization/cherry-write-surface.md` BB 行
- 新增测试文件（仅以下 2 个 + 本报告）：
  - `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.stateIdempotency.redteam.test.ts`
  - `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts`

> 红队结论：**非全绿（存在 8 个 GAP，9 条红灯用例）**。主进程常规幂等路径（resumed 同 run 去重、fresh/restore 区分、task truth 核 `/state` 优先、终态帧同 run 幂等、mapMadokaStatus 双镜像、单飞/负缓存、多子隔离、coordinator 重复终态/并发 start/attach/stop）均守住；但发现 **run 重放误开新 run、restore 并发探针超限/乱序复活/终态墓碑复位、治理态与核 `/state` 无仲裁、fresh-spawn runId 丢失、coordinator 合成早投影提前 settle** 等真值对齐缺口。GAP 红灯用例保留在测试文件中（不删、不弱化），供后续加固波转 GREEN。

---

## 一、统计

| 项 | 结果 |
|---|---|
| 新增红队测试文件 | 2（仅新增；生产代码/既有测试零修改） |
| 红队测试数 | **48**（EurekaAgentService 38 + ChildSessionCoordinator 10） |
| 通过 / 失败 | **39 passed / 9 failed**（9 条失败**全部**为 GAP 红灯用例） |
| 剧本主进程面 ID 判定（R-C01..C15、R-E01..E12、R-F01..F08 主进程部分，共 35 ID） | **PASS 21 / GAP 10 / BLOCKED 4** |
| GAP 去重 ID | **8**（GAP-M01..M08；其中 M08 含 canonical/legacy 两条红灯用例） |
| 新增发散场景（超出原 ID 逐条描述、由红队主动追加的攻击面） | 约 **15** 项（见 §三-2：同 run_id 旧 busy 重放、并发 restore 探针上限、restore 探针乱序复活、restore 终态墓碑复位、canonical/legacy 合成早投影、fresh-spawn run_id 透传、治理态↔核 `/state` 双向矛盾、空白/缺失 runId 回退、20x 重复订阅计数、coordinator 并发 start/attach/stop、跨 child 隔离、部分 /state 失败软化、50 子规模、重复 restore restored 帧计数、非恒真反事实等） |
| 参考既有套件（R-C15 不弱化核对） | **5 files / 66 tests passed / 0 failed**（delegationRunResume 14、taskTruthKernelState 8、terminalFrame 20、ChildSessionCoordinator 11、subagentState.main 13） |

### 命令与输出

红队 2 文件（最终跑）：

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=<tmp>/main_final.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.stateIdempotency.redteam.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts
```

结果：**48 total / 39 passed / 9 failed / 2 files**（EXIT_CODE=1；9 failed 均为 §四 GAP 用例）。
（`--reporter=basic` 同命令亦已跑通同一失败集；JSON 输出文件为避免落盘越界已移至 `C:\Users\jopsa\AppData\Local\Temp\opencode\redteam_main_20261215\`。）

既有参照 5 文件（R-C15）：

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=<tmp>/main_ref.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.delegationRunResume.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.taskTruthKernelState.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.test.ts `
  src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts
```

结果：**5 files / 66 passed / 0 failed**（EXIT_CODE=0）。

约束遵守：未启停实例、未碰真实 DB、未改 `vitest.config.ts` / `public/**` / preload / `IpcChannel*` / `current-note`；未修改任何生产代码或既有测试；仅新增上述 2 测试文件 + 本报告（`main_*.json` 证据文件已移至临时目录）。

---

## 二、剧本表（主进程面，35 ID）

| ID | 判定 | 证据（测试用例 / 断言） | 备注 |
|---|---|---|---|
| R-C01 | **GAP**（含 M01） | `R-C01 publishChildRunResumed：同 (epoch,runId) 重复 5 次仅首帧…` PASS；`R-C01/F02 伪造/脏 resumed 输入…` PASS；`R-C01 新 run_id 的 busy 在终态后必须放行…` PASS；`R-C01/GAP 重放安全：终态后迟到的旧 run busy（同 run_id）…` **RED** | 同 (epoch,runId) 去重、空/空白 runId 回退与跨 child 独立守住；**GAP-M01**：终态后旧 run 的同 `run_id` busy 重放仍 bump epoch 并重发 resumed |
| R-C02 | **PASS** | `R-C02 首次 fresh spawn 的 busy 不发 resumed…`；`R-C02 非 fresh（restore/既有 child）无 latch 时 busy 必发 resumed…` | fresh 首 busy 不误发；restore 无 latch 必发；重复 busy/retry 去重；同 runId 探针重复去重（跨源缺 runId 见残余 R-M1） |
| R-C03 | **GAP**（含 M02/M04） | `R-C03 重复 restore（同子同 run）…` PASS；`R-C03 部分失败软化…` PASS；`R-C03 顺序…` PASS；`R-C03/R-F06 并发重复 restore 探针 >3` **RED**；`R-E04/GAP restore 对已终态子重复调用…` **RED**（见 R-E04） | restored 帧按设计逐次重发（渲染层吸收）；同 runId resumed 不重复；部分失败软化；顺序 restored 先于 resumed。**GAP-M02** 并发 restore 探针 6>3；**GAP-M04** 终态子 restore 复活 |
| R-C04 | **PASS** | `R-C04 单飞：同 child 并发查询…`；`R-C04 负缓存…bypassNegativeCache…` | 并发共享同一在途链（治理/`/state` 各 1 次）；KERNEL_UNREACHABLE 45s 负缓存零放大；bypass 强制新鲜；结果 deepEqual |
| R-C05 | **PASS** | `R-C05 父 task part 与核 /state 矛盾…`；`R-C05 /state idle 回退旧链…`；`R-C05 terminal_confirmed 但原因无法归类…`；`R-C05 跨源优先级（F08）…` | 核 `/state` terminal 压过 busy/parent；running 压过旧 coordinator succeeded；idle 回退父 part；不可归类→unknown（不洗成 succeeded）；terminal_confirmed=false 的 state=terminal 不伪造终态 |
| R-C06 | **GAP**（含 M08） | `R-C06 重复 terminal-bearing session.idle / session.terminal…` PASS；`R-C06 普通 session.idle（无 terminal 载荷）…interrupted 不误成功` PASS；`ChildSessionCoordinator.idempotency.redteam` 10 PASS（重复终态/冲突终态/并发 start/attach/stop/新 run/快照）；`R-C06/E01 GAP 合成早投影 canonical…` **RED**；`…legacy…` **RED** | 真终态重复幂等、普通 idle 不完成、interrupted 不成功守住；**GAP-M08** coordinator 未排除 H2 合成早投影（canonical status idle / legacy idle）→ 提前不可逆 succeeded |
| R-C07 | **GAP**（含 M07） | `R-C07 emitChildTerminalFrame：同 run natural/stop/cascade 仅首帧…runId 有则带、无则不臆造` PASS；`R-F03 伪造 terminal 帧跨 child 隔离…` PASS；`R-C07/GAP 跨源身份缺口：fresh spawn 首 busy run_id 未进 terminal 帧` **RED** | 同 run 跨源幂等、跨 run 放行、显式/跟踪 runId 透传、无线索不留造假键、跨 child latch 独立守住。**GAP-M07** fresh 分支 busy 的 `run_id` 未写入 currentRunId → 后续无 run_id 的 terminal 帧缺 runId |
| R-C08 | **PASS** | `R-C08 mapSubagentFinish：重复调用 deepEqual、缺字段不造假、runId/run_id 透传…` | 缺字段不产出伪造键；runId/run_id、correction/cause 条件透传；重复调用 deepEqual 无副作用；未知/控制事件 null |
| R-C09 | **PASS** | `R-C09 mapMadokaStatus 双镜像逐字一致（主进程 vs 渲染侧纯函数模块）…` | 动态导入渲染侧纯函数模块，26 个 token（含大小写/空/undefined/null/词表外）逐字 deepEqual；语义锚点钉定 + 反事实断言 |
| R-C10 | **GAP**（M05/M06） | `R-C10/E07 GAP 治理态与核 /state 矛盾：governance=executing 而核 /state terminal confirmed` **RED**；`R-C10/E07 GAP 反向矛盾：governance=execution_failed 而核 /state running` **RED** | 治理端点非 `ok:false` 分支直接回传治理 status，不查核 `/state`（`stateHits=0`）；双向矛盾均未仲裁 |
| R-C11 | **GAP**（M03） | `R-C11/E11 GAP restore 探针乱序：terminal 已到后迟到 /state running 探针不得复活 running` **RED**；restore 顺序/并发用例其余 PASS | terminal 帧已发后，迟到 `/state running` 探针经 `publishChildRunResumedForRunning` 先 bump epoch 再发 resumed → 终态后复活 running |
| R-C12 | **PASS** | `R-C12/R-F06 重复 registerChildRelay/startChildStreamBridge/registerForkedChild…`（20x 重复订阅恰 1）；coordinator `并发 start/attach…`、`并发 attach 于 idle…`、`并发 stop 幂等…`、`attach 于终态墓碑…` | 重复订阅/建桥/注册不叠加、不双发；start 并发 typed BUSY、attach 幂等同 runId、stop 并发单 interrupt；fork parent/forest 幂等 |
| R-C13 | **PASS** | `R-C13 runIdOfKernelEvent：run_id 优先 / run_start_seq → rsN / 均缺 → epoch-N 回退且跨 run 不碰撞` | run_id 优先、rsN、空白 trim 回退、epoch-N 新 run 变化；跨源回退 vs rsN 双帧见残余 R-M1 |
| R-C14 | **PASS** | `R-C14 多子并发交错…`；`R-E09 帧风暴…`；`R-F05 规模 N=50…` | 3 子并发交错各恰 1 resumed+1 terminal 无串扰；20x 帧风暴无放大；50 子 restore 探针 ≤3 且 50 resumed |
| R-C15 | **PASS** | 既有 5 参照套件 **66/66 passed**；仅新增 2 红队测试文件 | 既有行为未被红队破坏；未改既有测试/生产代码 |
| R-E01 | **PASS** | `R-E01/E02 复活链路…`；coordinator `重复终态事件…`；`R-E06?` 见下 | 终态重复无副作用、新 run resumed/终态正确、coordinator 终态单调 |
| R-E02 | **PASS** | `R-E01/E02 复活链路…`；coordinator `终态后重开新 run…` | 新 run generation 递增、旧事件不串新 run |
| R-E03 | **PASS**(主进程面) | R-C01 同 (epoch,runId) 重复 5 次仅首帧；`R-C01 新 run_id…` PASS | 主进程侧 resumed 去重守住；ADV-1 渲染侧同 runId supersede 归 renderer 报告 |
| R-E04 | **GAP**（M04） | `R-E04 重启模拟（新模块实例无 latch/无内存 fact）…` PASS；`R-E04/GAP restore 对已终态子重复调用…` **RED** | 新实例 restore 补发恰一次、terminal 子不补发；**GAP-M04** 同实例对已终态子重复 restore 复活 coordinator running + 僵尸订阅 |
| R-E05 | **BLOCKED** | localStorage 旧 fact/run-start 残余属渲染层 | 主进程无 localStorage 面；渲染层红队覆盖 |
| R-E06 | **BLOCKED**(渲染 UX) | 主进程 `mapMadokaStatus` 中间态映射由 R-C09 钉定；UI 中间态切换显示属渲染层 | blocked/submitted/decision_approved/recovery_required 渲染投影不在主进程测试范围 |
| R-E07 | **GAP**（M05/M06） | 同 R-C10 两条 GAP 红灯 | 治理态与核态交叉无主进程仲裁 |
| R-E08 | **PASS**(主进程面) | R-C14 多子隔离；`R-C12` fork/relay 登记 | 多子/代际登记与路由在会话面不串扰；孙辈 bar 集合属渲染层 |
| R-E09 | **PASS** | `R-E09 帧风暴…` | 同事件 x20 最终状态=一次投递，无帧放大 |
| R-E10 | **PASS** | `R-E10 畸形事件：terminal 无 reason 不假成功发帧…` | 无 reason terminal 不发 natural 帧且 coordinator failed；大写/缺 status 不误报 resumed；缺 sessionID 不崩 |
| R-E11 | **GAP**（M03） | 同 R-C11 restore 探针乱序 GAP；并发单飞等 PASS | restore 与 terminal 竞态顺序相关，终态后会被迟到 running 探针改写为 resumed |
| R-E12 | **BLOCKED** | 隐藏/折叠 UX 偏好 + 真值变化属渲染层 | 主进程仅提供真值源；UX 偏好不改主进程状态 |
| R-F01 | **PASS**(主进程面) | `R-F07 幂等快照 deepEqual + 反事实…`；`R-C09` 反事实断言；失败 GAP 用例本身证明 oracle 可红 | 主进程 oracle 非恒真；渲染层显示 oracle 归 renderer 报告 |
| R-F02 | **PASS** | `R-C01/F02 伪造/脏 resumed 输入…` | 空 child/parent 拒绝零帧；空白/空 runId 回退 epoch 且重复幂等；跨 child/跨 parent 不串扰 |
| R-F03 | **PASS** | `R-F03 伪造 terminal 帧跨 child 隔离…`；`R-C08` 脏 finish 字段处理 | 不误杀他人、无崩溃、空 child/无路由拒绝；cause 数组/correction 字符串不透传 |
| R-F04 | **BLOCKED** | sessionStorage/localStorage 存储投毒属渲染层 | 主进程无存储投毒面 |
| R-F05 | **PASS** | `R-F05 规模 N=50…` | 50 子 restore：并发 ≤3、50 resumed、50 restored，有界 |
| R-F06 | **PASS** | `R-C12 / R-F06 重复 register…`；coordinator `R-F06 重复 registerListener / 生命周期监听注销…`；`并发 stop 幂等` | 订阅不叠加、注销无残留、interrupt 单发；并发 restore 探针有界缺口记 GAP-M02（R-C03） |
| R-F07 | **PASS** | `R-F07 幂等快照 deepEqual + 反事实…`；`R-C09`；`mapSubagentFinish` 重复 deepEqual；coordinator `R-F07` | 同输入重复结果逐字段相等；反事实不同输入可区分（非恒真） |
| R-F08 | **GAP**（M05/M06） | `R-C05 跨源优先级（F08）…` PASS（task 链）；R-C10 双向治理/核矛盾 **RED** | task 子会话多源优先级（核 `/state` > coordinator > busy > parent）守住；治理子会话分支未纳入核 `/state` 仲裁 |

---

## 三、新增发散场景（红队主动追加）

1. **同 run_id 旧 busy 重放**（R-C01/GAP）：终态后重复 old-run busy，验证是否误开新 run（→ GAP-M01）。
2. **并发 restore 调用探针并发上限**（R-C03/GAP）：两次 restore 并发 6 子 → 在途 6 > 3（→ GAP-M02）。
3. **restore 探针与 terminal 乱序竞态**（R-C11/GAP）：延迟 `/state` 响应晚于 `session.terminal` → 终态后 resumed（→ GAP-M03）。
4. **restore 对已终态子重复调用**（R-E04/GAP）：协调器终态墓碑被 `attach→beginRun` 复位 running（→ GAP-M04）。
5. **治理 status 与核 `/state` 双向矛盾**（R-C10/GAP ×2）：governance running vs kernel terminal；governance terminal vs kernel running（→ M05/M06）。
6. **合成早投影 canonical status idle / legacy idle**（R-C06/GAP ×2）：协调器提前 settle succeeded（→ M08）。
7. **fresh-spawn busy run_id 透传**（R-C07/GAP）：busy 携带 run_id 但 terminal 帧缺 runId（→ M07）。
8. **空白 / 缺失 runId 回退**（R-C13 PASS）：`'   '` trim 后回退 run_start_seq；两者皆缺 epoch-N 跨 run 变化。
9. **20x 重复订阅 / 建桥 / fork 登记**（R-C12/F06 PASS）：GES subscribe / coordinator registerListener 计数恒 1。
10. **并发 start/attach/stop 幂等**（coordinator PASS）：typed BUSY / 同 runId / 单 interrupt。
11. **跨 child / 跨 parent 伪造帧隔离**（R-C14/F02/F03 PASS）。
12. **部分 /state 失败软化**（R-C03 PASS）：503 与网络异常子不阻塞其余 resumed，restored 全量。
13. **50 子规模 restore**（R-F05 PASS）：并发 ≤3、全部 resumed。
14. **重复 restore restored 帧计数**（R-C03 PASS with note）：主进程逐次重发、渲染层吸收；resumed 仅首帧。
15. **非恒真反事实**（R-C09/R-F07 PASS）：对合法/非法、不同核态输入断言可区分，防 oracle 恒真。

---

## 四、GAP 汇总（8 个 GAP ID / 9 条红灯用例，用例保留待加固转绿）

| ID | 严重度 | 剧本 ID | 位置（file:line） | 最小复现 | 影响 | 建议 |
|---|---|---|---|---|---|---|
| **GAP-M01** | 中 | R-C01 | `EurekaAgentService.ts:4813-4843`（busy/retry 分支 latch/bump），`5153-5188`（去重键 `epoch\0runId`） | 非 fresh child：`busy(run_id=rs1)` → `terminal completed(run_id=rs1)` → 再投同 `busy(run_id=rs1)`；resumed 帧由 1 变 2（同 runId 再次广播）（测试：`R-C01/GAP 重放安全…`） | 旧 run 迟到/重复 busy 重放会被当作新 run 重发 resumed，人类感知在完成后重新显示 running（假运行） | busy 事件带 `run_id` 时与该 child 最近终态/当前 run identity 比对；相同 runId 且已有终态 latch 视为旧帧重放，不 bump/不 publish；或对显式 runId 跨 epoch 保持去重一致，仅新 runId 才开新 run |
| **GAP-M02** | 低 | R-C03 / R-F06 | `EurekaAgentService.ts:12159-12181`（`RESTORE_STATE_PROBE_CONCURRENCY=3` + `runRestoreStateProbes` 每次调用私有 worker）、`12292-12299` 调用点 | 同会话 6 子、两次 `restoreDelegationBlocksForView` 并发（视图重入/双挂载）；观测 `/state` 最大在途 6 > 3（测试：`R-C03/R-F06 GAP 并发重复 restore…`） | 高频重入/并发调用时 `/state` 探针并发放大（有界但超设计上限），多子多会话下加剧桥压力 | 跨调用共享探针信号量/队列（模块级 `runRestoreStateProbes` 限流到 3），或对同 `cherrySessionId` 的 restore 做单飞/合并 |
| **GAP-M03** | 中高 | R-C11 / E11 | `EurekaAgentService.ts:12187-12204`（`probeRestoredChildRunningResumed`）→ `5194-5216`（`publishChildRunResumedForRunning` bump epoch） | restore 发出延迟 `/state` 探针；探针返回前 `session.terminal completed` 已发终态帧；随后 `/state running` 响应到达 → 终态之后仍发一帧 resumed（测试：`R-C11/E11 GAP restore 探针乱序…`） | 乱序下终态子会话被旧探针重新标 running（UI 复活假运行），直到下一轮对账/自愈才清，且可能反向覆盖事实 | 探针记录发起/观测时刻与 runId/seq；发布前检查该 child 是否已有更新的 terminal 证据（或 terminal latch/epoch 已变化即丢弃旧探针结果）；不要仅凭探针 bump epoch，按 seq/runId 仲裁新旧 |
| **GAP-M04** | 中高 | R-E04 / C03 | `EurekaAgentService.ts:12277-12278`（restore 无条件 registerChildRelay + startChildStreamBridge）；`5221-5244`；`ChildSessionCoordinator.ts:232-263`（attach→beginRun 删除终态墓碑并订阅） | 子会话自然终态后 coordinator=succeeded、订阅 cleanup；再次 restoreDelegationBlocksForView（`/state idle`）→ coordinator 状态被改成 running 且重新建立订阅（测试：`R-E04/GAP restore 对已终态子重复调用…`） | 终态子重复 restore（视图重开）复活协调器 running 并留僵尸订阅，与核真值（idle/终态）矛盾，且可影响 task truth 回退链与资源 | restore 仅在核 `/state` running（或明确新 run 证据）时 reattach；或 coordinator 提供显式 `reattachForNewRun` 选项，restore 只做 idempotent attach 不改 terminal tombstone |
| **GAP-M05** | 高 | R-C10 / E07 / F08 | `EurekaAgentService.ts:5717-5754`（`queryGovernanceChildStatusChain`：仅 `data.ok===false` 分支调用 `settleTaskChildFromKernelTruth`，`5731-5736`） | 治理端点返回 `{ok:true,status:'executing'}`，核 `/state` 为 `terminal_confirmed=true, reason=completed`；`getGovernanceChildStatus` 返回 `{ok:true,status:'executing'}` 且 `stateHits=0`（测试：`R-C10/E07 GAP 治理态与核 /state 矛盾…`） | 主进程权威对账与核运行真相源矛盾：UI 映射 executing→running 可长期显示运行中而核已终态；治理端点滞后场景直接触发 | 治理分支（`data.ok!==false` 且 status 已知）也以核 `/state` 四轴仲裁：`terminal_confirmed` → 终态；`running/lifecycle=running` → running；明确优先级与 run 身份/seq；保留治理终态证据但不让矛盾状态长期驻留 |
| **GAP-M06** | 高 | R-C10 / E07 / F08 | 同 M05 `EurekaAgentService.ts:5717-5754` | 治理端点返回 `{ok:true,status:'execution_failed'}`，核 `/state` 为 `running`；主进程直接回传 `execution_failed` 且 `stateHits=0`（测试：`R-C10/E07 GAP 反向矛盾…`） | 反向漂移：核仍在运行但主进程回传统态，渲染层据此清除委派运行条/结算块，人类看不到正在运行的子会话（感知-真值对齐缺口） | 同 M05：治理终态与核 `/state running` 矛盾时按核运行真相仲裁（或带时间/seq 证据的显式仲裁并输出可判定标记） |
| **GAP-M07** | 低 | R-C07 / C13 | `EurekaAgentService.ts:4813-4843`（fresh spawn busy 分支不调用 `setChildCurrentRunId`）；`5169`（仅 publish/resumed 内设置）；`8327-8335`（terminal 帧 runId 回退） | `markChildFreshSpawn(child)` → `session.status busy` 携带 `data.run_id='rs_f1'`（按 GAP-2 不重发 resumed）→ `session.terminal completed`（事件无 run_id）；终态帧缺 `runId`（测试：`R-C07/GAP 跨源身份缺口…`） | 已知 run 身份在 fresh-spawn 路径丢失，终态帧无 runId，削弱渲染层按 run 过滤旧 finish/terminal 与 run 边界判据 | 在 child relay 观测到任意 busy/retry/created/terminal 事件时统一 `setChildCurrentRunId(child, runIdOfKernelEvent(event))`（即使不 publish resumed） |
| **GAP-M08** | 中 | R-C06 / E01 | `EurekaAgentService.ts:4444-4467`（`terminalLifecycleEventOf` + `isSubagentTurnComplete`；`4462-4464` canonical status idle；`455-...` 无）；对照 `3515-3544`（`isTurnComplete:3522-3527` 排除 `canonical:true`/`legacy:true` 合成早投影） | coordinator `start(child)` 后投 `{type:'session.status',canonical:true,status:'idle',state:'terminal'}` → 立即 succeeded；或投 `{type:'session.idle',legacy:true,source_type:'session.terminal',terminal_reason:'completed'}` → 立即 succeeded（两条红灯测试：`…canonical…` / `…legacy…`） | H2/B5-G20 根因（合成早投影先于 durable 文本/真实终态到达）在协调器侧回归：提前不可逆 settle succeeded，若真实终态是 interrupted/failed 则永久谎报成功并提前发 complete 关流 | `isSubagentTurnComplete` / `isSubagentTurnFailed` / `terminalLifecycleEventOf` 同步排除 `session.idle legacy===true` 与 `session.status canonical===true`（与 Service `isTurnComplete` 同口径）；仅 durable 终态（session.terminal / 非合成 idle）驱动协调器 settle |

---

## 五、残余限制

1. **渲染层专属面不在本报告**：R-E05（localStorage 旧 fact/run-start 残留）、R-E06（治理中间态→UI 显示切换）、R-E12（隐藏/折叠偏好与真值变化组合）、R-F04（sessionStorage/localStorage 投毒）标记 `BLOCKED(渲染层)`，由 renderer 报告覆盖；R-E03（ADV-1 渲染侧同 runId supersede）/R-E08（孙辈 bar/代际 UI）/R-F01（渲染显示 oracle）的渲染侧行为同样归 renderer 报告。
2. **残余 R-M1（跨源 runId 回退不一致，未判 GAP）**：restore child 首次 `busy` 无 `run_id` 走 `epoch-N` 回退发布 resumed，随后 `/state` 探针带 `run_start_seq` → `rsN`，因 `(epoch,runId)` 键不同会再发一帧 resumed（测试 `R-C02 非 fresh…` 已锁定当前行为并注明）。同一 run 的跨源身份未统一；建议与 M01 一并加固（显式 runId 优先、回退身份不跨源覆盖）。
3. **`session.status`（非 canonical）`status=idle` 的协调器完成语义**：历史兼容口径（b5g20Settle 测试显式保留 Service `isTurnComplete` 对非 canonical status idle→true）。本报告按「普通 `session.idle` 无 terminal 载荷不误完成」执行 R-C06，并将 canonical/legacy 合成早投影单列为 GAP-M08，未把非 canonical status idle 判为 GAP。
4. **治理分支 mitigation 未测**：渲染层 `probeCanonicalTerminalIngest` 可能在 UI 侧部分缓解 GAP-M05/M06，但本报告限于主进程面，未启动真实栈验证；主进程 `getGovernanceChildStatus` 本身仍返回矛盾状态。
5. **全部为模块级 in-memory 测试**：fetch/bus/sessionService 经 mock 注入；未启停实例、未碰真实 DB/核/桥、未跑 MDLT 活测；结论限于主进程逻辑/契约层。
6. **未跑全量 main 套件 / typecheck**：按指令只跑 2 个红队文件 + 5 个必要参照文件（均记录于 §一）；JSON 证据文件移至临时目录，工作区仅新增 2 测试文件 + 本报告（未触碰 BB 行白名单外文件）。

---

## 六、后续加固建议优先级（供加固波）

1. **先修 GAP-M05/M06**（治理态↔核 `/state` 双向仲裁）：直接关系人类感知 running/终态真值，风险最高。
2. **再修 GAP-M03/M04**（restore 探针乱序复活 + 终态墓碑复位）：同属重启/恢复链路的核心幂等破口。
3. **修 GAP-M08**（coordinator 合成早投影排除）：与已验证的 H2/B5-G20 turn listener 修复对齐，防不可逆假成功。
4. **修 GAP-M01 + M07 + R-M1**（run 身份统一）：同 run_id 旧事件不重开新 run、fresh spawn 跟踪 runId、跨源身份归一。
5. **修 GAP-M02**（跨调用探针并发限流）并补绿灯后全量回归。

---

## 七、加固结果（2026-12-15 加固批执行叶回填）

> 加固批变更档：`.trae/documents/20261215_模块8_委派条状态幂等加固批.md`（模块8-20261215-03）。
> 本批修改生产文件仅：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（`ChildSessionCoordinator.ts` / `subagentState.ts` 无需修改）。
> 红队 2 测试文件与既有测试判据**未改动、未弱化**；GAP 红灯全部转绿，无 `RECLASSIFIED`。

### 7.1 加固结果表（M-ID：修复位置 / 转绿测试 / 状态 / 备注）

| M-ID | 修复位置（file:line，加固后） | 转绿测试（原红灯用例） | 状态 | 备注 |
|---|---|---|---|---|
| **M01** | `EurekaAgentService.ts:4832-4878`（session.created / busy 分支：run 身份 latch 去重 `duplicateLatchedRun`；旧 run 同 `run_id` 不 bump/不 publish） | `R-C01/GAP 重放安全：终态后迟到的旧 run busy（同 run_id）不得开启新 run 重发 resumed` | **已修复 / GREEN** | 同 run_id 旧 busy 重放不重开；新 run_id busy 仍放行（`R-C01 新 run_id…` PASS）；无 run_id 的旧 busy 仍按现有 fallback 行为（残余 R-M1 未纳入本批） |
| **M02** | `EurekaAgentService.ts:12208-12246`（模块级 `restoreStateProbeActive` + 等待队列；`runRestoreStateProbes` 逐任务全局取槽/释放） | `R-C03 / R-F06 GAP 并发重复 restore：/state 探针全局并发上限被击穿（>3）` | **已修复 / GREEN** | 跨 restore 调用全局在途 ≤3；失败软化与 restored 帧顺序/发射时点不变；单调用 50 子并发 ≤3 仍 PASS |
| **M03** | `EurekaAgentService.ts:4680-4688, 4891-4892`（per-child terminal 观测序号）+ `12253-12282`（probe 启动快照序号，响应前比对；期间有 terminal 观测即丢弃迟到 running） | `R-C11 / R-E11 GAP restore 探针乱序：terminal 已到后迟到 /state running 探针不得复活 running` | **已修复 / GREEN** | 任意 terminal 观测（含非 natural-settle 的 interrupted/failed）均计序号，不依赖帧 latch；仅在探针在途期间变化才丢弃（探针启动前既有 terminal 不误伤） |
| **M04** | `EurekaAgentService.ts:12353-12364`（restore 对协调器已终态子跳过同步 `startChildStreamBridge`）+ `12267-12274`（探针确认 `/state running` 真新 run 时再补建桥 + resumed） | `R-E04 / GAP restore 对已终态子重复调用：startChildStreamBridge→attach→beginRun 把协调器终态墓碑复位为 running` | **已修复 / GREEN** | 终态子重复 restore（`/state idle`）保持 coordinator succeeded 且 `isSubscribed=false`；`/state running` 的新 run 恢复路径仍可 reattach；协调器 `attach` 语义未改（红队 coordinator 用例保持 PASS） |
| **M05** | `EurekaAgentService.ts:5758-5802`（`queryGovernanceChildStatusChain` 治理 status 词表已知时调 `settleTaskChildFromKernelState(kernelSessionId)`，核终态优先） | `R-C10 / E07 GAP 治理态与核 /state 矛盾：governance=executing 而核 /state 已 terminal confirmed` | **已修复 / GREEN** | 复用 task 链同口径 `mapKernelTaskTerminalReason`/lifecycle；`/state` 失败/idle 回退治理结果；单飞/负缓存/超时语义不变；词表外 status（如 `execution_running`）保持透传零额外仲裁 |
| **M06** | 同 M05（`EurekaAgentService.ts:5796-5802` 核 running 优先于治理旧终态） | `R-C10 / E07 GAP 反向矛盾：governance=execution_failed（终态）而核 /state running（不得误清正在运行子会话）` | **已修复 / GREEN** | 治理终态与核 running 冲突时返回 `{ok:true,status:'running'}`；既有 `execution_succeeded` 测试仍保持原 status（其 router /state 不可达 → 回退治理结果） |
| **M07** | `EurekaAgentService.ts:4863-4866`（busy/retry 上可得 `eventRunId` 统一写入 `childCurrentRunId`，含 fresh-spawn 分支不 publish 时）+ terminal 帧回退 `:8377` | `R-C07/GAP 跨源身份缺口：fresh spawn 首 busy 携带的 run_id 未进入 terminal 帧（fresh 分支不跟踪 currentRunId）` | **已修复 / GREEN** | run_id/run_start_seq 可得即记录；terminal 帧仍“有则带、无则不臆造”（R-C07 既有 PASS 断言保持） |
| **M08** | `EurekaAgentService.ts:4444-4476`（`isSyntheticTerminalProjection` 排除 `session.idle legacy===true` 与 `session.status canonical===true`；`terminalLifecycleEventOf` 与 `isSubagentTurnComplete` 同步对齐 Service `isTurnComplete`） | `R-C06 / E01 GAP 合成早投影 canonical session.status idle…` + `…legacy session.idle…`（2 条） | **已修复 / GREEN（2 条转绿）** | 普通 `session.idle`（无 terminal 载荷）仍不完成；非 canonical `session.status idle` 历史兼容保持；真实 durable `session.terminal` / terminal-bearing 非合成 idle 仍正常 settle |

### 7.2 验证命令与结果（修复后）

红队 2 文件（目标 0 failed）：

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=C:/Users/jopsa/AppData/Local/Temp/opencode/redteam_main_20261215/fix_run1.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.stateIdempotency.redteam.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts
```

结果：**48 total / 48 passed / 0 failed**（2 files；EurekaAgentService 38/38 + ChildSessionCoordinator 10/10；EXIT_CODE=0）。

BA 行主进程回归（14 套件）：

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=C:/Users/jopsa/AppData/Local/Temp/opencode/redteam_main_20261215/reg_required14.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.delegationRunResume.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.taskTruthKernelState.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.test.ts `
  src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.f19e2.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.w13HostViews.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.f19r4.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.f20b3.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.f20b3nest.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.subagentRestoredReplay.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.delegationBackfill.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.w14IdMap.test.ts `
  src/main/services/agents/services/__tests__/EurekaAgentService.f20b4m.test.ts
```

结果：**14 files / 150 tests passed / 0 failed**（EXIT_CODE=0）。

附加治理/终态相关套件（r15bc、r1AbsentUnknown、c13ShortCircuit、actorGate、e3IdSpace、b5g20Settle、r15NativeTerminal）与 14 套件合并批跑：224 tests / 223 passed；唯一失败为 `c13ShortCircuit > P-3` 计时断言（并行负载下 elapsed 169ms < 150ms 阈值），**隔离复跑该文件 13/13 passed，EXIT_CODE=0**（非本批语义回归，属计时敏感用例并发噪声）。

### 7.3 加固残余 / 风险

1. **残余 R-M1 仍在**（未纳入 M01..M08）：restore 后 busy 无 `run_id`（走 `epoch-N` 回退）再与 `/state` 探针的 `rsN` 会按不同 `(epoch,runId)` 键发两帧；红队测试 `R-C02 非 fresh…` 仍按当前行为断言通过（未弱化未改动）。后续可统一跨源 run 身份（显式 runId 优先/回退身份不跨源覆盖）。
2. **M08 语义边界**：canonical `session.status`（含 `state=terminal` 的早投影）现一律不由协调器 settle；协调器终态依赖 durable `session.terminal` / 非合成 terminal-bearing `session.idle`（及既有 `isTurnComplete` 的 step.ended/failed 路径）。若存在仅发 canonical status 而不发 durable 终止事件的旧路径，协调器将不再由此 settle（由 T-03 治理反查/`settleFromEvidence`/终态帧兜底）；既有 21 个相关套件与 `r15NativeTerminal` 回归全绿。
3. **M05/M06 性能面**：治理 status 命中 `mapMadokaStatus` 词表时新增一次 `/state` 反查（单飞内串行；失败软化回退治理结果）；既有 `execution_running`（词表外）不仲裁零额外请求。未启用跨调用缓存，重复查询会重复取 `/state`（按单飞/负缓存既有语义）。
4. **验证边界**：仍为模块级 in-memory mock 测试；未启停实例、未碰真实 DB/核/桥、未跑全量 main/typecheck/活测；JSON 证据在临时目录 `C:/Users/jopsa/AppData/Local/Temp/opencode/redteam_main_20261215/`。
5. **写面**：仅修改 `EurekaAgentService.ts` 生产文件与本报告；未改 renderer/桥/`public/**`/preload/`IpcChannel*`/`vitest.config.ts`/`current-note`/既有测试/红队测试断言。

---

## 八、加固续：独立验证残余 ADV-3 / ADV-4 收口（2026-12-15 续）

> 依据：`test_reports/redteam_delegation_idempotency_20261215/verify_hardening_REPORT.md` §四 ADV-3 / ADV-4。
> 本续接仅修改 `EurekaAgentService.ts` 生产代码 + 追加红队测试（未改弱既有断言）。

### 8.1 ADV 收口表

| ADV | 修复位置（file:line，续接后） | 新增红先证测试（追加于 `EurekaAgentService.stateIdempotency.redteam.test.ts`） | RED（修复前） | GREEN（修复后） | 状态 |
|---|---|---|---|---|---|
| **ADV-3**（restore-running 新 runId 后迟到旧 busy 覆写 `childCurrentRunId`） | `EurekaAgentService.ts:4853-4882`：`opensNewRun` 判定后，`eventRunId` 仅在确认新 run / 无既有跟踪 / 同 run 重复时写入 `childCurrentRunId`；迟到旧 run（`eventRunId !== trackedRunId` 且非新 run）不覆写、不 bump/publish | `ADV-3 红先证：restore-running 新 runId 后迟到旧 run busy 不得覆写 childCurrentRunId；terminal 帧仍带新 runId` | `expected 'rs1' to be 'rs2'`（FAIL） | PASS（currentRunId 保持 `rs2`；后续无 runId terminal 帧带 `rs2`） | **已修复 / GREEN** |
| **ADV-4**（stop-confirmed / cascade 终态帧不递增 terminal 观测序号，迟到 running 探针复活 resumed） | `EurekaAgentService.ts:8336-8347`：`emitChildTerminalFrame` 入口（非空 child 校验后、开关/latch 判定前）统一 `sessionRelay.noteChildTerminalObserved(childSessionId)`；覆盖 stop-confirmed / cascade / natural / 幂等抑制 false / 无路由 / 开关 off | `ADV-4 红先证（stop-confirmed）…` + `ADV-4 红先证（cascade-complete）…` + `ADV-4 补充：幂等抑制的重复终态帧（返回 false）同样递增 terminal 观测序号…` | stop-confirmed FAIL（resumed 1 帧≠0）；cascade FAIL（resumed 1 帧≠0）；幂等补充 FAIL（seq 0 未增） | 三条均 PASS（迟到 `/state running` 探针被 `observationSeqAtStart` 比对丢弃，0 resumed；重复终态帧 false 也递增 seq） | **已修复 / GREEN** |

> 说明：`observationSeqAtStart` 校验（`EurekaAgentService.ts:12266,12273`）沿用 M03 修复，无需改动；ADV-4 统一入口令 stop/cascade 终态帧同样令在途探针失效。自然终态经 relay 的 `noteChildTerminalObserved`（`:4892`）与 `emitChildTerminalFrame` 入口各计数一次（单调序号，只用于失效判定，重复递增无害）。

### 8.2 红先证 RED → GREEN 证据（同命令、同一测试集）

命令：

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=C:/Users/jopsa/AppData/Local/Temp/opencode/redteam_main_20261215/fix_adv_{red,green}.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.stateIdempotency.redteam.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts
```

| 跑次 | 结果 | 分文件 |
|---|---|---|
| RED（修复前，`fix_adv_red.json`） | **52 total / 48 passed / 4 failed**（4 条均为新增 ADV 用例） | EurekaAgentService 42（4 failed）/ ChildSessionCoordinator 10（0 failed） |
| GREEN（修复后，`fix_adv_green.json`） | **52 total / 52 passed / 0 failed**（EXIT_CODE=0） | EurekaAgentService 42（0 failed）/ ChildSessionCoordinator 10（0 failed） |

RED 失败原文摘要（归因锚）：
- ADV-3：`AssertionError: 迟到旧 run busy(rs1) 不得覆写当前 run 身份 rs2: expected 'rs1' to be 'rs2'`
- ADV-4 stop-confirmed：`AssertionError: stop-confirmed 终态帧后迟到 /state running 探针不得发 resumed: expected [ { channel: 'cherry_main', …(1) } ] to have a length of +0 but got 1`
- ADV-4 cascade：`AssertionError: cascade 终态帧后迟到 /state running 探针不得发 resumed: expected [ { channel: 'cherry_main', …(1) } ] to have a length of +0 but got 1`
- ADV-4 幂等补充：`AssertionError: expected 0 to be greater than 0`

### 8.3 回归（修复后）

- 主进程 BA 14 套件回归（`delegationRunResume`、`taskTruthKernelState`、`terminalFrame`、`ChildSessionCoordinator.test`、`subagentState.main.test`、`f19e2`、`w13HostViews`、`f19r4`、`f20b3`、`f20b3nest`、`subagentRestoredReplay`、`delegationBackfill`、`w14IdMap`、`f20b4m`）：**14 files / 150 tests passed / 0 failed**（`reg_adv14.json`，EXIT_CODE=0）。
- 附加相关回归（`r15NativeTerminal` 4、`b5g20Settle` 13、`c13ShortCircuit` 13）：**3 files / 30 tests passed / 0 failed**（`reg_adv_extra.json`，EXIT_CODE=0）。
- 红队 2 文件合计由 48 → **52**（新增 4 条 ADV 红先证用例：ADV-3 ×1、ADV-4 stop/cascade ×2、ADV-4 幂等抑制序号 ×1）；既有红队/既有测试判据未修改、未弱化。

### 8.4 ADV 续接残余 / 风险

1. **残余 R-M1 仍在**（与本续接不冲突）：busy 无 `run_id` 走 `epoch-N` 回退后再遇到显式 `rsN` 仍按不同 runId 键（ADV-3 修复采取保守策略：同 epoch 已 running 时不把 fallback 身份改写为显式新 id，除非确认新 run/无跟踪/同 runId），`R-C02 非 fresh…` 原行为断言保持。
2. **ADV-4 只统一经 `emitChildTerminalFrame` 的终态帧与 relay kernel terminal 路径**；若有旁路直接写块/registry 而不发终态帧也不经 relay terminal 事件，则不在本序号保护内（当前主进程终态帧发射已单点收敛于 `emitChildTerminalFrame`，stop/cascade/natural 均经此入口；开关 off 也计数）。
3. **验证边界**：仍为模块级 in-memory mock 测试；未启停实例/未碰真实 DB/核/桥/未跑全量 main/typecheck/活测；JSON 证据在临时目录 `C:/Users/jopsa/AppData/Local/Temp/opencode/redteam_main_20261215/`。
4. **写面**：仅修改 `EurekaAgentService.ts`（ADV-3/ADV-4 两处）与本报告 + 追加红队测试文件；未触碰 renderer/桥/受保护面/既有测试断言。
