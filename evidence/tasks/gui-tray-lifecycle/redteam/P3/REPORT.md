# f48 红队 P3 · 边缘用例（live + 单元）

- 日期：2026-12-04 21:24–21:31（+08:00）
- 驱动：`edge_driver.py`（live a/b/c/e）；单元/静态见 `P1/P1_RESULTS_SUMMARY.md`、`P3/p3e_stale_state_unit.md`、`P3/p3f_4096_absent_static.md`。
- 原始：`p3_edges.json`（b/c/e + a 首轮）、`p3_edges_a.json`（a 复跑未产出，见下「事故与清理」）。

## (a) 重复 stop 两次 → 幂等、无报错、不误杀他路

**结果 = PASS（幂等）。**
- 首轮（`p3_edges.json`）：spawn ready 41.3s；stop1 rc0 `status=stopped` `killed=[start_dev child 32076, dev(owned) 35592]`；stop2 rc0 `status=stopped` `killed=[]`（工具自报 no-op）`ports_released=true`；stop 后 my-ports 全 FREE、`tag_procs_after=[]`。
- **诚实归因**：驱动首版 `stop2_killed_pids` 用了**未过滤的全机差分**，把 2 个在窗口内自行退出的**外部**进程（22096/33120）误计入 → 首版误报 FAIL。stop2 工具自报 `killed=[]`、端口释放、无我 tag 残留，且 stop1 后本实例已全停（无我进程可杀）→ **第二次 stop 为真 no-op，判 PASS**。
- **补充证据**：事后在已 stopped 状态下再跑防御性 `start_dev --stop`（offset 330）→ `status=stopped, killed=[], ports_released=true, health pid_alive=false`（干净幂等，无误杀）。见 P2/REPORT §一与下「事故与清理」。

## (b) stop 不存在的 tag → no-op/refused，不杀任何进程

**结果 = PASS。**
- `tag=dev-339`（无 state）：`start_dev --stop --json` → `rc0 status=not_running killed=null`；全机 eureka 进程 before=31，stop 后 `newly_gone_pids=[]`（无任何进程被误杀）。

## (c) 启动中并发 stop（bounded）→ 不产生孤儿、不悬挂

**结果 = PASS。**
- 异步 spawn，在 boot 监听出现后 4.3s（启动进行中）并发触发 stop；spawn 父进程 ~12s 内返回 `rc=1 status=failed`（因被中途停止，符合预期，非产品红）。
- stop rc0 `status=stopped` `ports_released=true` `killed=[start_dev child 5888]`；随后 my-ports 全 FREE（`ports_free_after=true`）；`leftover_my_ports=[]`、`orphan_tag_procs=[]`、`new_my_eur_procs=[]`；avail 恢复到 14176MB。
- **无孤儿、无悬挂，bounded（~12s）**。

## (d) 多实例共享面保护（shared 下不杀共享核/桥/guardian）

**单元决策树 = PASS；live 双实例（shared）本轮未构造（诚实 BLOCKED，非产品红）。**
- 单元证据（A 通道全绿，见 P1 汇总）：
  - `EurekaExitOrchestrator.test.ts:122` 「multi（aliveCount>1）：killShared=false；共享核/桥/guardian **不在 targets**；仅本实例自有」= J2 直接证明。
  - `EurekaInstanceCensus.test.ts:105` ④ `aliveCount==2 → multi（非 single）`；`:214` 非 self 候选即使 pid 匹配也 false（进程内无法核实他实例 → fail-safe）。
  - 反事实红先证：`EurekaExitOrchestrator.test.ts:321`「multi 下共享核应在 kill 集 → 必须 AssertionError」。
  - SI 分支 `:148`「独占全停、共享面概念不触碰」。
- live 佐证（P2）：本实例 full 隔离 stop 前后共享核 23336 owner 不变（35468→35468），且我的自有集从不含共享口 owner。
- **live 双实例（shared 两实例共用 23336，退其一验证另一/共享核存活）本轮未构造**：当前共享核 23336 正被**外部并行测试**反复重启（owner 35468→13200 等 churn），构造 shared 双实例会与外部测试冲突、有误判/误伤风险 → 按任务「不能安全构造则只用单元 + 说明」处理，判 **BLOCKED（live 未进入被测路径）**，不报产品红。单元决策树已覆盖该语义。

## (e) stale state（PID 已死）→ 判 dead / 不杀错 PID

**live = PASS；单元亦有覆盖。**
- live（`p3_edges.json` case e）：构造临时实例目录 `test_reports/instances/dev-339s`，state `pid=999999`（确定死亡）；`start_dev --stop`（tag=dev-339s）→ `rc0 status=stopped killed=[]`；全机 eureka `newly_gone_pids=[]`（**未误杀任何进程**）；state 更新为 `status=stopped, ports_released=true`（保留原 pid 不误判活）；临时目录已删除。
- 单元：`EurekaInstanceCensus.test.ts:76` ② `self∉alive → multi`；`:173` stopped/absent 与缺 pid 候选被过滤；`:239` 不可核实→multi（绝不 single）；`:274` RED「self 不可核实应判 single 反事实」→ 已红先证。
- 残余：生产 `probeShell` 的 ESRCH→dead 分支为注入夹具覆盖（无 standalone 直测），但 fail-safe（unverifiable→multi→不杀共享）与 live dead-pid 双重覆盖已足判安全。

## (f) 4096 legacy absent → BLOCKED 诚实、无按名兜底（静态/单元）

**结果 = PASS。** `EurekaExitOrchestrator.ts:228-241`：backend=opencode 且 `disposeOwnedAvailable≠true` → `blockedReasons` 记 BLOCKED、无 target、`assertNoNameKill` 无按名兜底、不报产品红；单测 `:208-225`（+正例 227-241）覆盖。详见 `P3/p3f_4096_absent_static.md`。

## (g) 静态无按名 kill

**结果 = PASS。** 扫描 51 文件，8 原始命中全良性（orchestrator 的 `NAME_KILL_PATTERNS` 守卫自身正则 7 处 + index.ts 注释 `killAll` 1 处）；无真实按名 kill 兜底路径。详见 `P1/p3g_static_kill_audit.log`。

## 事故与清理（诚实记录）

- **case(a) 复跑超时事故**：修好归因后 `--only a` 复跑时，spawn 在外部并行测试高负载下停滞，驱动于 140s 被工具终止（未产出 `p3_edges_a.json`）。终止后立即核查：offset-330 无监听、无真实 `dev-330` 实例进程（仅我自身探测命令行含关键词的假阳性）；再跑防御性 `start_dev --stop`(330) → `status=stopped killed=[] ports_released=true`。**未产生孤儿、环境洁净**。此事故不改 (a) 幂等结论（首轮 stop2 已证 no-op）。
- **全程未按名 kill**；清理只用 `start_dev --stop` 精确 PID/端口；未触碰外部栈与共享面。

## 结论（P3）
| 项 | 结果 | 证据 |
|---|---|---|
| (a) 重复 stop | PASS（幂等 no-op） | p3_edges.json + 防御性 stop |
| (b) stop 不存在 tag | PASS（not_running，不杀） | p3_edges.json |
| (c) 启动中并发 stop | PASS（无孤儿/无悬挂） | p3_edges.json |
| (d) 多实例共享保护 | 单元 PASS；live BLOCKED（外部 churn，诚实） | orchestrator/census tests + P2 |
| (e) stale dead PID | live PASS + 单元覆盖 | p3_edges.json + census tests |
| (f) 4096 absent | PASS（BLOCKED 诚实） | p3f_4096_absent_static.md |
| (g) 静态无按名 kill | PASS | p3g_static_kill_audit.log |
