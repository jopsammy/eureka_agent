# B2-0 协同窗口记录

- 时间：2026-10-21T18:43:02+08:00
- 人类裁决（2026-10-21）：隔壁 W1 已批准闭合；当前不存在任何阻碍；C-1/C-2 直接做。
- 涉争面：**不触碰共享核 4096 / 桥 8770 / guard**；旧路径 RED 使用独立 offset=40、独立核口 4124。
- 目的：重建 pre-W3「核为实例子进程」拓扑，停实例树 → 断言核 owner 消失（B2-0 核心 RED）。
- 回滚：脚本 finally 恢复 OpenCodeKernelManager.ts 与全局 opencode 配置；单 PID 树清理；单次 ≤5min。


## W4-P3｜C-f36-1 共享 4096 覆盖窗口（2026-11-08）

- 执行叶：**W4-P3（f36 W6 共享核/桥协同窗口 live 叶）**。
- 起始：2026-11-08 08:2x（以 baseline.json.ts 为准）；预计 ≤12min（单轮各 ≤5min）。
- 涉争面：
  - **共享核 4096 段（4096/4097/4098）**：**只读 attach 观测**；**不启停/不杀/不占用/不换 exe**。
  - **共享桥 8770**：**只观测，不重启/不替换/不停止**。
  - **人类 Cherry 23333**：不触。
  - **本叶自有 offset-45 实例（vite 5218 / cdp 9378 / api 23378）**：可启停（仅本实例树）。
- 动作清单（顺序）：baseline 快照 → 起 dev-45（attach 共享核/桥，独立 userData）→ preflight → W6 覆盖取证（租约/端口/身份/会话面/桥路由/无崩溃）→ **C-f36-1 GREEN：停本实例，断言 4096/8770/23333 owner 逐字不变** → final 复原对账 → 释放 offset 45。
- 复原承诺：停本实例树 + 释放 offset 45；窗口结束时 **owners(4096)/owners(8770)/owners(23333) 与窗口起始逐字一致**；若任一变化 → 立即停手上报，不静默离场。
- 中止条件：若判定需重启/替换共享核 4096 或桥 8770 → **BLOCKED(TK-6)**，不单方执行。
- 范围说明：本窗**不执行** W6 破坏性动作（不停 guard / 不杀共享核 / 不占 4096/4097/4098 / 不换 exe）；C-f36-1 的 RED 旧路径不可重建，沿用 pre/A-12_red.json 历史 RED 引用；本轮仅补 **GREEN 侧共享 4096 覆盖**。

- 收尾（2026-11-08 08:29）：dev-45 已按本实例 launcher 31612 PID 树精确停止；三口 5218/9378/23378 FREE；**owners(4096)=9892 / owners(8770)=24132 / owners(23333)=16492 与窗口起始逐字一致**；lease leaseId/generation 不变；f36 未闭合（本窗仅补 C-f36-1 GREEN 共享 4096 覆盖，RED 旧路径仍为历史引用、不在此重跑）。


## W6-R｜R1~R8 破坏性 R 轮受控窗口（2026-11-08，D-PL-4 授权）

- 执行叶：**F36-R（f36 W6 破坏性 R 轮执行叶）**。
- 授权：**人类 D-PL-4 受控窗口授权**（本轮人类指令，2026-11-08）；本条目为**先写后做**窗口记录。
- 起始：2026-11-08T08:41:19+08:00（以 R0_baseline.json 落盘时刻为准）。
- 涉争面：
  - **共享核 4096 段（4096/4097/4098）+ 共享 guard 9812**：**允许破坏性动作**——停/起 guard、单杀核、dummy 非核进程占 4096/4097、起第二 guard、起第二本工程核（4097）。
  - **共享桥 8770（owner 24132）**：**只观测，不重启/不替换/不停止**。
  - **人类 Cherry 23333（owner 16492）**：**不触**。
  - **offset 实例**：本轮**不启任何 dev 实例**（R0b / B-04 不在 R1~R8 范围）；不领 offset。
- 动作清单（顺序）：R0 基线 → R1 canonical 优先 → R4 陈旧租约回收（单杀 lease.pid）→ R5 `ours_unhealthy` 真机（suspend → 阈值 3 reclaim）→ R6 回退 4097 + guard 重启收养 + R2 同态消费方复核 → R3 4098 回退 → R7 第二 guard + A-19d 有效 lease 下二核 ≤120s anomaly → R8 复原对账。
- 复原承诺：每轮脚本 `finally` 恢复 **canonical 4096 ready**；窗口结束时 `owners(4096)` 恰 1（本工程核）、`owners(8770)=24132` 与窗口起始逐字一致、`owners(23333)=16492` 不变、4097/4098 FREE、lease `actualPort=4096`/`state=ready`、桥 `kernelChannel=up`；若任一不成立 → 立即停手上报，不静默离场。
- 中止条件：桥 owner 变化 / 23333 变化 / 4096 无法恢复 / 出现第二核不可回收 → **BLOCKED**，停手并上报；不按名杀、不树杀共享面。
- 本轮**不宣称 f36 闭合 / W6 完成 / CP6 / C-f36-1 闭合**；证据落 `test_reports/f36/w6_r/**` + `ledger/w6_r_live_brief.md`。

- 收尾（2026-11-08T08:52:03+08:00）：
  - **R1 PASS / R2 PASS / R3 PASS / R4 PASS / R5b PASS（R5 目标 `ours_unhealthy` 阈值 3 分支）/ R6 PASS / R7 PASS（有效运行）/ R8 PASS**；R5a（保持 guard 存活 + suspend）为 **UNDECIDABLE（未命中 `ours_unhealthy_confirm`；running 路径实际为 `probe_miss×3 → respawn`）**，作为行为发现登记，不计入 R5 目标通过路径。R7 前两次因 `--foreground` 参数错误作废，有效证据 = 最后一次（second guard rc=3 / anomaly 40.95s）。
  - **共享面复原**：`owners(4096)=[29888]`（canonical 4096；窗口起始为 9892，因授权 R 轮 guard/核重启而变更，属预期）、`owners(8770)=[24132]` **与窗口起始逐字一致**、`owners(23333)=[16492]` **与窗口起始逐字一致**、`owners(4097)=[]` / `owners(4098)=[]`；lease `state=ready`/`actualPort=4096`/`canonicalPort=4096`/`fallback.used=false`/`guardPid=28840`/`pid=29888`；桥 `/healthz` 200 / `kernelChannel=up` / `kernelBaseUrl=http://127.0.0.1:4096`。
  - **清理**：无 dummy 残留、无第二核、无第二 guard；`guard_processes` = 1（28840）；`avail≈13341MB`；guard anomaly 残留于 seq 38（约 08:52:0x）清零。
  - **三值**：R1~R8 本轮证据已落盘；**f36 / W6 / CP6 / C-f36-1 均未闭合**（GN-004 独立审查 / 人类 final / 锚点回写未做）；`C-f36-6/7/8/10` 仅补 W6 合规窗口新证据，不得据此单独宣称闭合。
  - 回退：删除 `test_reports/f36/w6_r/**` + 本条目 + `ledger/w6_r_live_brief.md`；共享面已复原，无需运行回退。
