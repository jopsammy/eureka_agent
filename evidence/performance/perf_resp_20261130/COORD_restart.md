# COORD_restart — 共享核重启协同通告（2026-12-01）

> 发起：group lead（核+桥响应延迟调优）。执行前先落此通告。
> 目的：把**已隔离验证通过**的持久化改动（`kernel_guardian.py` `ProkaryonBackendStrategy.prepare_env` 增 `EUREKA_DELTA_SINK=1`）落到共享栈。guardian 是长驻进程，已在启动时 import 旧模块；**必须重启 guardian 才能加载新代码 → 重唤起带 `EUREKA_DELTA_SINK=1` 的核**。

## 影响面（共享资源）
- **共享核**：端口 23336（prokaryon）。当前 guardian pid `14020`，kernel pid `36944`（旧代码，delta OFF；活体 shard env `EUREKA_DELTA_SINK=None` 已核）。
- **共享桥**：端口 8770（pid 39292 http / 40180 / 39100 standalone）。**不重启桥**；桥会在核短暂下线期自动重连（kernelChannel down→up）。
- dev 5173 / Cherry：不动。
- 影响：`/api/session/*` 在守护进程重启 + 核 health ready 期间（秒级）短暂不可用；活动会话面重置属共享核重启的已知语义。**其他支线若有正在跑的共享核活测，请避让**（本通告即协同锚点）。

## 执行方式
```
D:\miniconda3\python.exe -m 模块0_核适配层.u0_kernel_standalone --restart \
  --port 23336 --backend prokaryon \
  --truth-db D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db \
  --provider-contract D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json \
  --model-ref Cherry-deepseek/deepseek-v4-flash
```
（cwd=D:\eureka_agent, PYTHONPATH=D:\eureka_agent\modules）

## 回滚（单步）
- 撤销：删除 `modules\模块0_核适配层\kernel_guardian.py` `ProkaryonBackendStrategy.prepare_env` 中 `"EUREKA_DELTA_SINK": "1",` 一行 → 再次 `u0_kernel_standalone --restart`（或注入 `EUREKA_DELTA_SINK=0`）即回到 delta OFF 旧行为。

## 孤儿进程说明（重要）
- 机器现存 **158 个历史孤儿 `aep.shard_worker`**（非本组、非本次；**严禁按名杀**）。
- 共享核重启按 `u0_kernel_standalone` 的**精确单 PID**停核（D10=B，不树杀）。旧核 `36944` 的子 shard 可能遗留为孤儿；本组在重启前后**只清理由旧核 PID 树精确识别的自身子 PID**（记录快照，非按名）。

## 重启后自检（全绿方可宣称落地）
1. `/api/health` `ok=true & ready=true`。
2. 新核的子 shard env `EUREKA_DELTA_SINK=1`（只读 PEB 核）。
3. 共享核长答探针出现 `part.text.started/delta`（或 `part.reasoning.started/delta`）且首可见 ≈ TTFT ≪ total。
4. 桥 8770 kernelChannel 恢复 up。

## 状态（已完成 · 2026-12-01）
- [x] 已写通告
- [x] 已重启（经 3 次迭代；根因见下）
- [x] 自检 1–4 通过：health ok+ready；活体核 env `EUREKA_DELTA_SINK=1`+`DEEPSEEK_API_KEY`+`EUREKA_PROVIDER_CONTRACT` 齐；共享核/桥长答出现 `part.reasoning.started/delta`+`part.text.started/delta/ended`，首可见≈TTFT（kernel 811/1058ms、bridge 851/869ms；OFF 时 3956/4406ms≈total）；bridge kernelChannel up。
- 回滚点：删除 `kernel_guardian.py` prepare_env 的 `EUREKA_DELTA_SINK=1` + 回退 `_spawn_and_bind` 的 `prepare_env` 合并段 → 重启。

## 重启时间线 / 两次踩坑（重要留痕）
1. guardian 34940：仅 Leaf-1 的 `prepare_env` 改动 → **不生效**（`_spawn_and_bind` 只调 `sanitize_kernel_env`，prepare_env 是死代码）→ delta 未开 + prokaryon model env 缺 → model 失败。
2. guardian 46876：修 `_spawn_and_bind` 合并 prepare_env → delta/contract 注入生效，但 launcher env **缺 `DEEPSEEK_API_KEY`**（runner 只从 env 读）→ `model_credential_missing`。
3. guardian **37420**：launcher 注入 `DEEPSEEK_API_KEY`（从 opencode.json 读，不打印）→ **全绿**（delta ON + model 可用）。
- 当前：guardian 37420；活体核 pid 波动（16488→31548，guardian health 抖动，pre-existing）；核 env 恒齐。bridge 39292 未重启、kernelChannel up。
- 注：guardian 的 `_spawn_and_bind` 合并 `prepare_env` 亦修复了 prokaryon model env 的惰性未接线（不止 delta）。

## Wave-2 重启（2026-12-01 · 激活 P1a-5 缓存 + P1a-6 knobs + delta flush）
> 发起：group lead（wave-2）。目的：加载 Leaf-C 对 `kernel_guardian.py prepare_env` 的 env 注入（`EUREKA_SSE_POLL_MS=20` / `EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS=20` / `EUREKA_ROUTER_GLOBAL_REFRESH_MS=20` / `EUREKA_ROUTER_DISCOVERY_INTERVAL_S=0.15` / **`EUREKA_DELTA_FLUSH_MS=20`**）+ 已改就绪的 P1a-5 装配缓存（`prompt_assembly.py`）。guardian 长驻、旧代码已 import ⇒ 必须重启 guardian。
- **重启前快照**：guardian pid 37420（record ready / canonicalPort 23336）；活体核 pid 漂移（25556）；桥 guard 40180 / 桥 39292；8779 pid 22780。key 来源 `~\.config\opencode\opencode.json` provider Cherry-deepseek.options.apiKey（len35，经 launcher os.environ 继承，不打印）。
- **执行**：`test_reports/perf_resp_20261130/wave2/_lead_restart_kernel.py`（读 key→os.environ→`u0_kernel_standalone.main([--restart --port 23336 --backend prokaryon --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash])`）。
- **桥重启**（P1a-7 coalesce=10）：`u0_bridge_standalone --stop` → `--port 8770 --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`（`run_guard` setdefault `EUREKA_BRIDGE_COALESCE_FLUSH_MS=10`）。
- **回滚（单步）**：删 `kernel_guardian.py prepare_env` 的 5 行新增（4 knobs + flush）→ 重启 guardian；删 `u0_bridge_standalone:1376` setdefault → 桥 `--stop` 后原参数重启。
- **影响面**：共享核 `/api/session/*` 秒级不可用 + 活动会话面重置（已知语义）；桥 kernelChannel down→up 自动重连；dev/Cherry 5173 未起不受影响。他路共享核活测请避让（本通告=协同锚点）。
- **重启后自检**：①`/api/health` ok&ready；②活体核 env 含 5 个新键 + DELTA_SINK=1 + KEY；③长答 delta 交付 p50 较 RED（~150ms）下降；④prompt_tokens≈47k（rules+skills 仍加载）；⑤P0 回归（tool/long 回合 terminate/token/stream/toolcard）。
- **状态（已完成 · 2026-12-01）**：guardian 37420/核 25556 → guardian **8352**（`{"launched": true, "reason": "ready"}`）；活体核 env 实测 5 键全在 + DELTA_SINK=1 + KEY（len35）；`/api/health` 200 ok&ready；post-restart 长答 4/4 completed + n_delta=18/轮 + prompt_tokens=47127、工具回合 completed + tool.call/result=1。**桥 39292 本波未重启**（coalesce=10 仅下次桥重启生效）。**残留（非本波引入）**：共享核 pre-existing idle-flap（`event_append_lag_ms`=空闲时长 >30s→respawn；guardian 事件日志自 2026-11-21 起 1492 次）——out-of-scope，建议单独立项。回滚 = 删 `prepare_env` 5 行新增 + `u0_kernel_standalone --restart`。
- **最终态（2026-12-01 收尾）**：初次重启 guardian 8352（ready）→ 运行期遇 pre-existing idle-flap（`event_append_lag_ms`=空闲时长 >30s→half_dead→respawn 链）在**空闲超 30s 后**churn 至 `degraded(lease_pid_dead)` 卡死 → lead 二次 `--restart`（stop_flow 清 lease）恢复：guardian **49128** → 活体核 **11224**（health ok&ready / env 5 键齐 / DELTA_SINK=1 / KEY）；桥 39292 未动。注：**全新未服务过的核 `event_append_lag_ms=None` 不会 flap**；仅「服务过 turn 后空闲 >30s」才触发——pre-existing（自 2026-11-21），需他路使用时保持活跃或后续单独立项修 idle-flap 语义（本次不改 guardian health 逻辑，属 out-of-scope，呈后续裁决）。avail≈6.7GB（>6144 门）；shard_worker 历史孤儿 ~193（pre-existing，未按名清）。

## Wave-3 恢复重启（2026-12-01 · GUI+TUI 验证波）
> 发起：group lead（wave-3）。**触发**：Wave-3 GUI 真机验证期间 + 验证后空闲，pre-existing idle-flap（`event_append_lag_ms`>30s→half_dead）致 guardian 49128 churn 至 `degraded(lease_pid_dead)`，核 23336 **连接拒绝（down）**、桥 8770 `kernelChannel=down`（桥 39292 存活）。dev-122（vite 5295 / cdp 9455 / api 23455）随核 down 亦重启（electron pid→7624）。**此为恢复服务的重启，非引入新改动**（guardian health 语义未改，属 out-of-scope 另案）。
- **影响面**：共享核 23336 `/api/session/*` 秒级不可用 + 活动会话面重置（已知语义）；桥 8770 自动重连（down→up）；dev/Cherry 5173 未起不受影响；他路共享核活测请避让（本通告=协同锚点）。
- **执行**：`test_reports/perf_resp_20261130/wave2/_lead_restart_kernel.py`（读 key→os.environ→`u0_kernel_standalone --restart --port 23336 --backend prokaryon --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash --wait-ready 50`；key 不打印）。**只停 guardian 49128 单 PID（不树杀/不按名）**；wave3 新增的 shard/核按精确 PID 清理。
- **回滚**：本重启无改动可回滚；如需再恢复，重复上述 `--restart`。
- **重启后自检**：①`/api/health` ok&ready；②活体核 env 含 DELTA_SINK=1 + 5 knobs + KEY（只读 PEB）；③长答出现 part.reasoning/text started/delta；④桥 kernelChannel up。
- **状态（已完成 · 2026-12-01）**：`--restart` 经 wave2 `_lead_restart_kernel.py` 执行成功——旧 guardian 49128 停止（guardKilled），旧核 44052 停止（kernelKilled），lease 清除；新 guardian **47508**（record state=ready, canonicalPort=23336）→ 活体核 **11788**。自检：`/api/health` ok&ready、`event_append_lag_ms=None`（fresh，暂不 flap）；活体核 env 实测 `EUREKA_DELTA_SINK=1` + `EUREKA_DELTA_FLUSH_MS=20` + SSE/ROUTER 4 knobs(20/20/20/0.15) + `F701_MODEL_STREAM=1` + KEY(len35) + contract/model-ref 齐；桥 39292 `kernelChannel=up`。**guardian health 语义未改（idle-flap 属 out-of-scope 另案）**。

## idle-flap 语义修复落地（2026-12-01）
> 发起：idle-flap 修复分支（部署叶 B）。目的：把**单测 RED→GREEN 已通过**的 `ProkaryonBackendStrategy.write_plane_ok` 语义修复落到共享栈。guardian 长驻、旧代码已 import ⇒ 必须 `--restart` 才能加载新 `write_plane_ok`。

- **修复内容（不改 public/ 契约，仅 guardian 健康语义）**：`write_plane_ok` 原「`event_append_lag_ms>30000` 即判 half_dead」→ 改为「lag>30000 **且** `counters.queue_depth>0` 才判 half_dead（真实在途写积压）；`queue_depth==0`（空闲无在途写）不判；`queue_depth` 缺失保守判 False；`truth_db_writable` 检查保留」。根因：`event_append_lag_ms = now-last_append_at_ms`（gateway.py:281-285）是**空闲时长**而非写 backlog，空闲越久它越大——旧逻辑把「内核空闲」误判为「写平面卡死」而 respawn（idle-flap）。
- **当前 bug 正在 churn（证据·`test_reports\kernel_guardian_events.log`）**：`19:02:50 half_dead(event_append_lag_ms_exceeded)→respawn`；`19:32:57 half_dead(reason=event_append_lag_ms_exceeded)`→`19:33:08 spawn_gate_denied availMB:6019<6144`→`19:33:13 spawn_gate_denied availMB:6125<6144`→`19:33:21 respawn_ok pid:9408`（第 3 次 avail 回升才 spawn）。核 23336 在 gate-denied 窗口短暂 down（`lease_pid_dead`），他路活测受影响。
- **影响面（共享资源）**：共享核 23336（prokaryon）`/api/session/*` 秒级不可用 + 活动会话面重置（已知语义）；**共享桥 8770 不重启**，核短暂下线期 kernelChannel down→up 自动重连；dev 5173 / Cherry 不动。**他路共享核活测请避让（本通告=协同锚点）**。
- **执行方式**：`test_reports\perf_resp_20261130\wave2\_lead_restart_kernel.py`（读 key→os.environ，不打印；`u0_kernel_standalone --restart --port 23336 --backend prokaryon --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash --wait-ready 50`）。**只按精确单 PID 停旧 guardian/核（不树杀/不按名）**；spawn 门 MIN_SPAWN_AVAIL_MB=6144，avail 瞬时<门时会 gate-denied→按退避重试（本次允许 ≤90s 有界轮询等 ready）。
- **回滚（单步）**：还原 `modules\模块0_核适配层\kernel_guardian.py` 的 `ProkaryonBackendStrategy.write_plane_ok`（恢复旧「lag>max 即 half_dead」语义）+ 再 `u0_kernel_standalone --restart` 即回到旧行为。
- **重启前快照**：guardian 47508（record ready/canonicalPort 23336）；活体核 9408（fresh，`event_append_lag_ms=null`/`events_appended_since_start=0`，未服务 turn 暂不 flap）；avail≈6.4-6.5GB（>6144）；events log 6919 行。
### 结果（部署叶 B · 2026-12-01 19:47–19:51）
- **部署成功**：旧 guardian 47508 / 旧核 9408 经 `stop_flow` 精确单 PID 停止（guardKilled/kernelKilled=true, leaseRemoved=true）；新 guardian **21100**（record ready/canonicalPort 23336）→ 首轮 `POST /session` 前活体核 **22964**（第一次 healthz 即 ok&ready，**0 次 gate-denied**，avail 恰在门上方）。
- **新进程确认**：guardian 21100 start=19:46:44（旧 47508 DEAD）；核 22964 start=19:46:46、ppid=21100（旧 9408 DEAD）——均为新进程，加载已修复的 kernel_guardian.py。
- **活体 GREEN = FAIL（关键）**：`POST /session`（201，session.created 落账，events_appended_total 11001→11002）→ lag 序列 26→10047→20057→30065→40074ms 单调增长；guardian 在 lag>30000 时判 `half_dead(reason=event_append_lag_ms_exceeded)`（19:48:39/44/49 miss 1/2/3）→`respawn`（19:48:49）→ 核 **22964→39160**（`respawn_ok pid:39160`）。**60s 窗口内 3× half_dead + 3× probe_miss + 1× respawn，pid 不稳定 ⇒ idle-flap 未修复。**
- **根因（推断·高置信，代码+实证一致）**：`queue_depth` 恒为 1（7 采样全 1，含 baseline/空闲）。机制：executor `healthz()`（execution.py:2936/2960）经 `GatewayEventPort.counters()`（event_port.py:343-345，**无缓存**）发 `GET /internal/counters`；write-gateway `_serve`（event/gateway.py:528）对该读请求本身 `counters.enter()`，故读到的 `depth` 恒含「本次读取请求」⇒ **永远 ≥1，不可能为 0**。修复把 half_dead gate 设为 `depth>0` ⇒ 读路径上恒成立 ⇒ 行为等同旧码。leafA 单测用静态 `body depth=0`，未覆盖真实读路径自诱导 depth=1，故单测 GREEN ≠ 活体。
- **服务现状**：guardian 21100 存活；活体核 **39160**（fresh，lag=null，暂不 flap）；`/healthz` ok&ready。**无回归**（depth 恒≥1 ⇒ 部署后行为与旧码一致，既不更坏也未修复）。
- **回滚点（单步）**：还原 `modules\模块0_核适配层\kernel_guardian.py` 的 `ProkaryonBackendStrategy.write_plane_ok`（恢复旧「lag>max 即 half_dead」）+ `u0_kernel_standalone --restart`。（因当前部署不改变行为，回滚非必需。）
- **残余 / 后续（交验证叶/修复叶裁决）**：①idle-flap 仍活跃（本修复活体无效）；②建议方向：修 `counters()` 读路径（本地/缓存 depth 或 gateway 在 `enter` 前采样）或修 healthz 聚合口径（排除自诱导），而非在 `write_plane_ok` 侧加 depth gate；③smoke 会话 `ses_vosbix2oa6eok4zzprbuendd`（旧核 22964 面，已随 respawn 重置）；④avail 在门附近震荡 5898↔6507（本次恰逢门上方，0 gate-denied）；shard_worker 历史孤儿 ~193（未按名清）。
- **证据目录**：`test_reports\perf_resp_20261130\idleflap_fix\leafB\`（`pre_state.json` / `post_state.json` / `restart_wait.json` / `live_green_idle60.json` / `end_state.json` / `_snap.py` / `_wait_ready.py` / `_live_green.py` / `_snap`）

## idle-flap 语义修复落地 · 第2轮（2026-12-01）
> 发起：idle-flap 修复分支（部署叶 B · 第2轮）。第1轮活体 FAIL 根因 = 经 HTTP 读 `counters` 自身 `enter()` 使 `queue_depth` 恒≥1、depth-gate 失效；leafA2 已修 `event/gateway.py`：`_serve` 不再对读请求 enter/exit，`counters.enter()/exit()` 收窄到 `_op_append`/`_op_terminal`（仅事件写在途计）。本轮必须重启 **guardian + kernel 两者**，才能同时加载 **guardian `write_plane_ok` depth-gate（iter1）** 与 **gateway 读不计数（iter2）** 两份新代码。

- **影响面（共享资源）**：共享核 23336（prokaryon）`/api/session/*` 秒级不可用 + 活动会话面重置（已知语义）；**共享桥 8770 不重启**（核短暂下线期 kernelChannel down→up 自动重连）；dev 5173 / Cherry 不动；**他路共享核活测请避让（本通告=协同锚点）**。
- **执行方式**：`test_reports\perf_resp_20261130\wave2\_lead_restart_kernel.py`（读 key→os.environ，不打印；`u0_kernel_standalone --restart --port 23336 --backend prokaryon --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash --wait-ready 50`）。**只按精确单 PID 停旧 guardian/核（不树杀/不按名）**，gate-denied 时 ≤90s 有界重试至 ready。
- **回滚（单步）**：还原 `event/gateway.py _serve` 的 enter/exit 包裹 + 移除 `_op_append/_op_terminal` 内 enter/exit；还原 `kernel_guardian.py ProkaryonBackendStrategy.write_plane_ok` depth-gate（回旧「lag>max 即 half_dead」）；再 `u0_kernel_standalone --restart`。
- **重启前快照**：guardian **21100** / 旧核 **39160**（旧 gateway，idle `queue_depth=1`）；avail≈13.2GB（>6144）；events log 6934 行。
- **结果**：（下方「### 结果（第2轮）」追加）

### 结果（第2轮 · 部署叶 B · 2026-12-01 20:09–20:11）
- **部署成功**：旧 guardian 21100 / 旧核 39160 经 `stop_flow` 精确单 PID 停止（guardKilled/kernelKilled=true, leaseRemoved=true）；新 guardian **42844**（ready/canonicalPort 23336）→ 新核 **20916**（ppid=42844，start 20:09:08；首次 healthz 即 ok&ready，**0 次 gate-denied**；avail≈13GB）。旧 21100/39160 DEAD——均为新进程，同时加载 guardian iter1 + gateway iter2 新代码。
- **idle queue_depth==0（gateway 修复已加载·关键）**：重启后核空闲、未服务 turn 时 `GET :23336/healthz` → `counters.queue_depth=0` 且 `queue_depth_max=0`（修复前恒 1）。落账 1 次后 `queue_depth_max` 变 1（仅事件写在途计，读不计）——语义正确。
- **活体 GREEN = PASS**（`leafB2/live_green_idle60.json`）：`POST /session` 201（session.created 落账，events_appended_total 11002→11003）→ lag 序列 **30→10051→20058→30094→40102→50130→60165ms** 单调过 30s；**全程 queue_depth=0**（7 采样全 0）；60s 窗口内 **0 half_dead / 0 probe_miss / 0 respawn / 0 spawn_gate_denied**（events 差集空）；核 pid **20916 恒定**。
- **结论**：idle-flap 已修复（lag>30s 且 depth=0 不再判 half_dead）；两处修复（guardian depth-gate + gateway 读不计数）同时生效、缺一不可。
- **回滚（单步）**：还原 `event/gateway.py _serve` enter/exit + `_op_append/_op_terminal` 内 enter/exit；还原 `kernel_guardian.py ProkaryonBackendStrategy.write_plane_ok` depth-gate（回旧「lag>max 即 half_dead」）；再 `u0_kernel_standalone --restart`。
- **服务现状**：guardian **42844** / 核 **20916** 存活；lag 持续增长但 depth=0、不再 flap；`/healthz` ok&ready。
- **残余**：smoke 会话 `ses_m6djsbjapvhgscky2uamfvtd`（新建 idle 态，已落 DB）；shard_worker 历史孤儿 ~193（未按名清）；avail≈13GB 充足。
- **证据目录**：`test_reports\perf_resp_20261130\idleflap_fix\leafB2\`（`pre_state2.json` / `post_state2.json` / `restart_wait2.json` / `live_green_idle60.json` / `end_state2.json`）
