### 结果（第2轮 · 部署叶 B · 2026-12-01 20:09–20:11）
- **部署成功**：旧 guardian 21100 / 旧核 39160 经 `stop_flow` 精确单 PID 停止（guardKilled/kernelKilled=true, leaseRemoved=true）；新 guardian **42844**（ready/canonicalPort 23336）→ 新核 **20916**（ppid=42844，start 20:09:08；首次 healthz 即 ok&ready，**0 次 gate-denied**；avail≈13GB）。旧 21100/39160 DEAD——均为新进程，同时加载 guardian iter1 + gateway iter2 新代码。
- **idle queue_depth==0（gateway 修复已加载·关键）**：重启后核空闲、未服务 turn 时 `GET :23336/healthz` → `counters.queue_depth=0` 且 `queue_depth_max=0`（修复前恒 1）。落账 1 次后 `queue_depth_max` 变 1（仅事件写在途计，读不计）——语义正确。
- **活体 GREEN = PASS**（`leafB2/live_green_idle60.json`）：`POST /session` 201（session.created 落账，events_appended_total 11002→11003）→ lag 序列 **30→10051→20058→30094→40102→50130→60165ms** 单调过 30s；**全程 queue_depth=0**（7 采样全 0）；60s 窗口内 **0 half_dead / 0 probe_miss / 0 respawn / 0 spawn_gate_denied**（events 差集空）；核 pid **20916 恒定**。
- **结论**：idle-flap 已修复（lag>30s 且 depth=0 不再判 half_dead）；两处修复（guardian depth-gate + gateway 读不计数）同时生效、缺一不可。
- **回滚（单步）**：还原 `event/gateway.py _serve` enter/exit + `_op_append/_op_terminal` 内 enter/exit；还原 `kernel_guardian.py ProkaryonBackendStrategy.write_plane_ok` depth-gate（回旧「lag>max 即 half_dead」）；再 `u0_kernel_standalone --restart`。
- **服务现状**：guardian **42844** / 核 **20916** 存活；lag 持续增长但 depth=0、不再 flap；`/healthz` ok&ready。
- **残余**：smoke 会话 `ses_m6djsbjapvhgscky2uamfvtd`（新建 idle 态，已落 DB）；shard_worker 历史孤儿 ~193（未按名清）；avail≈13GB 充足。
- **证据目录**：`test_reports\perf_resp_20261130\idleflap_fix\leafB2\`（`pre_state2.json` / `post_state2.json` / `restart_wait2.json` / `live_green_idle60.json` / `end_state2.json`）
