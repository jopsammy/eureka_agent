# f48 红队 + 孤儿/泄露验证 · 总裁决（FINAL）

- 组 lead：f48 redteam（中层）；已加载并召回 G0 + mdlt-machinery。
- 日期：2026-12-04 21:13–21:33（+08:00）
- 权威（只读）：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/`（J1–J10 / FC1–FC14 / topology §六 / checklist 红先证）。
- 人类真关注：① 退出语义与意图一致 ② 无孤儿进程 ③ 无内存/CPU/硬件泄露。logo 次要。
- **本文件不越级宣称 f48 全局闭合**；仅给本组二次确认结论 + 残余。

## 一、四块结果

| 块 | 结果 | 关键证据 |
|---|---|---|
| **P1 A 通道（代码级）** | vitest **134 pass / 15 skip / 0 fail**（14 文件）；cargo **459 pass / 1 fail（既有无关 cjk 歧义宽度）/ 1 ignored** | `P1/P1_RESULTS_SUMMARY.md`、`P1/vitest_batch{1,2,3}.log`、`P1/cargo_test.log` |
| **P3 静态/单元** | (g) 无按名 kill PASS（8 命中全为守卫正则/注释）；(f) 4096 absent→BLOCKED 无按名兜底 PASS；(e) stale-state 单元覆盖（self∉alive→multi / dead 过滤） | `P1/p3g_static_kill_audit.log`、`P3/p3f_4096_absent_static.md`、`P3/p3e_stale_state_unit.md` |
| **P2 孤儿/泄露 live（3 轮）** | **孤儿 0/0/0**；端口全释放；共享核 23336 owner 未被本实例 stop 改动；avail 每轮回落恢复 | `P2/p2_cycles.json`、`P2/leak_driver.py`、`P2/REPORT.md` |
| **P3 红队边缘 live** | (a) 重复 stop 幂等 PASS；(b) 不存在 tag no-op PASS；(c) 启动中并发 stop 无孤儿/无悬挂 PASS；(d) 多实例共享保护 单元 PASS / live BLOCKED（外部 churn）；(e) stale dead-PID live PASS | `P3/p3_edges.json`、`P3/REPORT.md` |
| **P4 退出语义** | 三选项 / 隐藏不杀 / 单·SI 全杀 / 多实例不杀共享 / 不可核实失效安全 / 4096 BLOCKED / TUI 二选一——**均满足（单元 + 可得 live）；实机未覆盖项已诚实标注** | `P4/SEMANTICS.md` |

## 二、三个真关注点 —— 直答

### ① 退出语义与人类意图一致？—— **一致（以单元 + 可得的 live 证据支撑）**
- X 关闭与托盘退出共用同一三选项构造器（隐藏/退出/取消，`EurekaExitConfirmService.ts:34/:52/:56`）。
- 隐藏仅隐藏窗口不杀进程；TUI root 二选一（只关当前/彻底关），spawned 仅关当前（`app.rs`）。
- **未实机覆盖（诚实）**：shared-single 全杀 live、multi-shared 双实例 live、4096 live、TUI live `/quit`、X/托盘点选——由单测覆盖，实机因外部共享面被并行测试占用/需 GUI 点选未做。

### ② 无孤儿进程？—— **本实例：无（3/3 轮孤儿=0）**
- 自有 PID / 我 tag / 我端口 owner 全部在 stop 后判定死亡或释放；无残留监听。
- 精确停止路径：`start_dev --stop`（含 `--exclude-pid`、full 隔离 standalone `--stop` kernel/bridge rc0）精确有效。
- **诚实边界**：本实例 idle 未触发 `aep.shard_worker`/`b7_worker`（需 agent 活动），这两类孤儿**本轮未覆盖**；已知 dev-236「lazy-prewarm kernel guardian leak」属另一路径，本轮 kernel guardian 已随 stop 干净退出、未复现。

### ③ 无内存/CPU/硬件泄露？—— **未观测到泄露**
- avail 三轮 11941/14877/14306 → 运行 9806/12928/11757 → 收尾 14878/14392/14557MB：**每轮回落恢复、无单调恶化**，全程 ≥6144MB。
- 自有 RSS 汇总 5432/2469/2764MB（首轮含冷构建峰值，非跨轮累积）；无跨轮单调增长。
- **局限**：CPU/RSS 为单次采样代理（非长时序曲线）；未做长时压测/硬件温度计量。

## 三、环境纪律与诚实事件

- 全程**未按名 kill**；清理只用 `start_dev --stop`（精确 PID/端口/我 tag）；未触碰外部栈与共享面（我的 stop 目标仅 offset-330/339s owned）。
- **外部 churn 事件（提请人类知悉）**：会话期间任务点名的外部栈 **PID 28100 消失**、共享面 owner 变更（23336:35468→13200 等）。证据指向**另一并行测试**在重启 chatbox 栈 / 跑 `pytest modules/模块0_核适配层/test_u0_*` / `u0_reclaim_userdata_archives.py`（这些外部进程出现在我的快照 `new_eureka_survivors` 中），**非我的 stop**（cycle1 共享核 23336 owner 我 stop 前后不变；我的 killed 仅 child/dev/bridge）。
- **case(a) 复跑超时事故**：spawn 在外部高负载下停滞、驱动 140s 被终止；事后核查 offset-330 无监听、无真实 dev-330 实例、防御性 `--stop` = stopped/killed=[] → **未产生孤儿、环境洁净**。

## 四、残余（未闭合项，显式）

1. shared-single 全杀 live、multi-shared 双实例 live、4096 live、TUI live `/quit` 两路、X/托盘点选——**未实机**（单元覆盖 / 需 GUI / 外部占用共享面），不据以宣称实机全绿。
2. aep/b7 worker 孤儿、lazy-prewarm guardian 泄露——**本轮未覆盖**（需 agent 活动 / 另一路径），建议在洁净机 + agent 活动场景追加。
3. 外部并行测试持续 churn 共享面；共享面归属的洁净复验须待其停。

## 五、结论

- **退出语义与人类意图一致**（单元 + 可得 live 支撑，未实机项已标注）；**本实例无孤儿**；**未观测到资源泄露**。
- 无按名 kill、无共享面误杀、4096 缺能力诚实 BLOCKED。
- **不越级宣称 f48 全局闭合**；本组为「二次确认级」验证，结论供主线程/人类裁决。

证据根：`D:\eureka_agent\test_reports\gui-tray-lifecycle\redteam\`（CONTRACT.md / P1 / P2 / P3 / P4 / FINAL.md）。
