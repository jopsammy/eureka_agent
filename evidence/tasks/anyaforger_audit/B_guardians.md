# B_guardians.md — 运行时旧防呆 / 判死 / 切呆 / 起搏执行器只读勘察（叶 B）

> 勘察日期：2026-12-15（Asia/Shanghai，18:30–18:50 读面快照）。
> 约束：只读勘察；仅写本报告；未改任何源码、契约、规则、配置；未启动/停止/重启任何进程；未跑测试（测试结论仅引用代码/变更档，不代表本轮复跑）。
> 强制召回：本叶已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch 别名）并按 `references/leaf.md` 执行。

---

## ① 一页结论

**一句话**：当前运行时不是「一个判死源」，而是至少 8 组并行判据在各自计时、各自选 oracle、各自使用状态词：执行面 lease 心跳/顺延/reclaim + 安全阀 V1/V2/V3、`kernel_guardian`、`f34_eureka_guard`（继承 `f34_hang_guard`）、`bridge_guardian` 的 `SharedBridgeSupervisor` / 栈内 `BridgeGuardian`、Cherry `BridgeProcessManager`、Cherry `EurekaAgentService` TURN_WATCHDOG、黑盒 probes（观察判定，不杀）、以及辅助 HSG/CUI 守护（范围外残留）。**模块17 的 `axes_shadow` 默认关闭且未被任何守护消费；`comm_health` 是进程内全局注册表，不是跨进程统一健康权威。**

**截至勘察时真实在跑（只读进程/文件证据）**：

- `kernel_guardian`：pid **24600**，父 4324，命令行 `--port 23336 --backend prokaryon`；其子核 `session/server.py` pid **24404**（127.0.0.1:23336）。lease `kernel_instance.json` `state=ready`、`generation=2`、`guardPid=24600`、`pid=24404`；`kernel_standalone_guard.json` `state=ready`、`seq=427`、`heartbeatAtMs=1797331502356`（约 18:45:02）。
- `u0_bridge_standalone`：pid **41564**，父 40132，`--port 8770`；其子桥 `u0_http_bridge` pid **24692**（父 41564）；`bridge_instance.json` `ready=true`、`pid=24692`、`bridgePort=8770`、`kernelBaseUrl=http://127.0.0.1:23336`、`spectrumOffset=0`、`instanceTag=dev-default`；`bridge_standalone_guard.json` `pid=41564`。
- `f34_eureka_guard_standalone`：pid **43644**，父 31652，`--hold-run --window-ms 900000 --tick-ms 5000 --root-mode strict --max-root-attempts 42 --canonical-port 23336 --kernel-protocol prokaryon`；`f34/f34e/heartbeat.json` `state=running`、`seq=196`、`transportWired=true`、`transportHealth={"f34_to_kernel":"normal"}`、`state` 统计 ticks 204。
- Cherry 侧存在 6 个 electron 进程（17:58–17:59 启动）；但其 `EUREKA_BRIDGE_EXTERNAL` 运行期环境未直接读取（见 ⑤ 不确定项）。
- `bridge_guardian.py` 的 `SharedBridgeSupervisor`（shared 独立桥）与 `BridgeGuardian`（dedicated/legacy 栈内桥）两套看护逻辑都在代码里且都有接线入口；Cherry `BridgeProcessManager` 仍保留 packaged 有界重启。

**12-15 修复批的生效判断（代码 + 活进程 + 变更档一致）**：

- f34e 传输观测已真实接线：`main()` 构 guard 后 `wire_kernel_transport()`（`f34_eureka_guard.py:2684`），心跳 `transportWired=true` 与 `f34_to_kernel=normal` 实测吻合；`transport_terminate_retired` 默认 **True**（`:195`）；`transport_root_strict_connected_terminate` 默认 **False**（`:204`，opt-in 需人类修订 P3/G-1 A 契约）。
- 桥守护「owned-but-hung」已实现（`bridge_guardian.py:1145-1188`），chatbox 分支已在 spawn electron 前 ensure 独立桥并注入 `EUREKA_BRIDGE_EXTERNAL=1`（`start_dev.py:6935-7007,7038`）。
- `/healthz` 核通道真值：`mark_kernel_channel_up()` 每秒节流刷新 `checkedAtMs`（`u0_kernel_adapter.py:837-850`），读侧 `effective_kernel_channel_block()` 60s 陈旧/后端 down 护栏（`u0_http_bridge.py:4436-4476,10071-10085`）。
- 模块i 读面与死亡语义根治：readpath 默认只观察（`execution.py:330-332,7367-7377`），但列表首屏仍触发 reclaim sweep（`:7394,7453`），见 ③-C6。

**最重要结论（供主线程优先决策）**：

1. **f34e 默认已是「观察者不杀」**（传输波动/rootStrict 到期只抑制 + EC-6/L2 升级 + awaiting_human）；只有独立死亡证据（或未来人类启用的 opt-in）才进入 terminate。这与旧 f34_hang_guard 的「hung → terminate」语义已有根本变化，但旧 terminate 代码与开关仍活着（③-C9）。
2. **桥守护仍是「health miss 即杀自有桥」**：`SharedBridgeSupervisor.poll_once()` miss_threshold=2（poll 5s）且端口仍监听 + owned/sidecar 身份匹配 → 终止自有桥并 `_restart_once('owned_hung')`（`bridge_guardian.py:1145-1188`）；这与内核/执行面「slow/unknown ≠ dead」原则不同轴（③-C2）。
3. **阈值与词表未收敛**：lease defer_max 120s < V1 no-progress 300s < f34 window 900s / rootStrict 2700s；同一「stale/silent」在 `execution`/`comm_health`/`f34`/`blackbox`/UI 各有词（③-C1/C8）；`axes_shadow` 默认关闭且不进入任何守护（④）。
4. **comm_health 不是跨进程单一权威**：它是每进程 `_DEFAULT_REGISTRY`（`comm_health.py:718`）；f34e 进程只接 `f34_to_kernel`，kernel_guardian 只报 `guardian_to_kernel`，桥 `/healthz` 的 `bridge_to_kernel` 是从顶层 `kernelChannel` 注入/覆盖；`cherry_to_bridge`/`sse` 在生产路径未找到真实采样器（③-C7）。
5. **新发现的小矛盾**：`execution.py` 的 `_start_lease_heartbeat` docstring 仍写「EUREKA_FENCING_STALE ⇒ 不 re-acquire 自愈」（`:3894-3898`），但 `_maybe_renew_locked` 已改为 stale 时重取所有权（`:3524-3533`）；`lease_defer_max_s` 120s 到期后 `_reclaim_eligible` 允许回收写 `interrupted(resumable)`（`:6712-6726,6801-6808`），与 `_renew_defer` 注释「越界转 unknown，仍不写终态：真死由安全阀收口」（`:3849-3857`）不同（③-C3/C4）。

---

## ② 执行器矩阵表

> 说明：「Oracle」列标出该执行器判据的来源；「模块17？」明确是否消费 `axes_shadow`/`StateEnvelope`（截至本轮均为否）。「是否已生效」结合活进程/心跳/代码入口判断，不等于产品验收。

| # | 执行器（入口） | 判据 / 阈值（file:line） | 故障域 | Oracle 来源 | 动作 | 开关默认 | 测试文件 / 最近修复点 | 是否已生效 |
|---|---|---|---|---|---|---|---|---|
| 1 | 执行面 lease 心跳 / stall-aware 顺延 / reclaim（`execution.py` + `event/lease.py` + `session/config.py`） | `lease_ttl_ms=30000`、`LEASE_RENEW_MARGIN_MS=5000`（`:334-338`）、心跳 interval `= min(ttl/3000, margin/2000)`（`:400-410`，默认 2.5s）；同窗口重试 `MAX_ATTEMPTS=5`、backoff `(0.2,0.4,0.8,0.8)`（`:340-347`）；失败分类 `stale`（`EUREKA_FENCING_STALE`）/`stall`/`other`（`:363-397`）；`lease_defer_max_s=120`（`config.py:146-149`，safety 默认值 `execution.py:374`）；reclaim 扫描上限 256（`:307-308`）；reclaim 资格：`state==busy` 且（lease 缺失或 `expires_at_ms <= now`），且 fenced 未超 `defer_max`（`:6702-6726`） | 会话执行持久化 / 租约 DB / 写面 fencing | `aep_lease` 行 + `EventStore` 连接（`event/lease.py:1-21,54-70,73-241`）；`controller` 上报 lease/rtt/失败（`execution.py:3486-3565`） | 先 `renew`（token+1）；stale 时 `acquire` 重取所有权（`:3524-3533,3543-3565`）；失败重试耗尽进入 `_renew_defer`（标 `lease_fenced`/`lease_deferred_since_mono`，`:3849-3884`）；reclaim：acquire 接管 + `request_terminal(reason="interrupted",resumable=True)` + `enqueue_resume` + 内存置 terminal（`:6762-6858`）；lease `drain` active→draining 且拒写（`event/lease.py:19-21,184-217`） | `aep_control=True`、`lease_ttl_ms=30000`、`lease_defer_max_s=120`、`EUREKA_RECLAIM_ON_READ` 默认关（`:330-332,1839`）；`EUREKA_AUTO_RESUME_INTERRUPTED` 默认 True（`:314-323`） | `session/test_anyaforger_lease_stall_robustness.py`、`test_f701a_lease_hardening.py`、`test_f701a_lease_heartbeat.py`、`test_f701a_lease_renew_retry.py`、`test_r15_e12_lease_reclaim.py`、`test_phase0_reclaim_lock_decoupling.py`、`test_redteam_20261215_*.py`；最近：2026-12-11 stall-aware（`execution.py:349-376`）、12-15 读面/死亡根治 | 代码在跑（核 pid 24404 有活跃 lease），但 stall-aware 分支是否在活栈触发未直接观测 |
| 2 | 执行面安全阀 V1/V2/V3（`execution.py` 看护线程） | V1 无进展 `safety_progress_timeout_s=300`（`config.py:163-168`）；V2 单 run 墙钟 `safety_run_wall_clock_s=7200`（`:169-170`）；V3 `safety_rss_limit_mb=4096` / `safety_avail_floor_mb=1024`（`:171-173`）；采样周期 `safety_check_interval_s=5`（`:175`）；V1/V2 扣 suspend 等待（`execution.py:3980-4072`）；门：`sess.last_progress_mono`/`activity_epoch`（`:1170-1193,4010-4065`） | 单 run 执行进度 / 资源 | 内存 `SessionState` 的 `last_progress_mono`/`activity_epoch` + 资源探针（`execution.py:3980-4084`） | `_trip` → cancel/halt → `_ensure_turn_terminal`；V1/V2 → `interrupted(resumable=True)` + `enqueue_resume`（`:4115-4142,4182-4186`）；V3 → `failed`（带 `safety_error_code`，`:4117,4187-4190`） | 常量默认开启；注释「F34 15min 守卫为主，核 V1 为兜底」（`config.py:164-168`）与数值关系见 ③-C5 | 相关：`test_stall_suspend_state_machine.py`、`test_run_revival.py`、`test_shard_recover_revive.py`、`test_redteam_20261215_*`；2026-12-09 批③ V1 1200→300；2026-12-11 read/death 批接线 | 代码在跑；活栈是否触发 V1/V2 未直接观测 |
| 3 | F34-E 根/子挂起守卫（`f34_eureka_guard.py`，基类 `f34_hang_guard.py`；启动 `f34_eureka_guard_standalone.py`） | 基类：`window_ms=900000`（15min）、`tick_ms=5000`、`grace_ms=30000`、`confirm_ms=5000`、`stale_factor=3`、`root_strict_windows=3`（根严格 45min）、`max_root_attempts=42`、探针 timeout 2s、SSE read timeout 45s（`f34_hang_guard.py:114-142,337-411`；根判定 `:2896-2967`）；f34e：pacing retry 7×1s（`f34_eureka_guard.py:684-703`），transport observe log 60s / escalate 300s（`:205-208`） | 根/子会话无响应仲裁、根起搏、传输波动观察 | 核 HTTP：`/session/status`、`/session` inventory、`/session/<id>/children|message|terminate`、`/permission`、`/question`、`/api/event`（`f34_hang_guard.py:9-38,950-1058`）；f34e 另读进程内 `comm_health.transport_health_view()`（`:1897-1915`） | 默认：`transport_terminate_retired=True` → 无独立死亡证据时仅 `observe_escalate`（`awaitingHumanDecision=true`、`humanDecisionState=awaiting_human_arbitration`），不写 terminal、不 terminate（`f34_eureka_guard.py:195,2016-2210,2224-2230`）；有独立死亡证据（注入 provider / `f34_to_kernel==disconnected_confirmed`，`:1993-2014`）才走 terminate：优先 Cherry 主进程 action（幂等 key），降级核 `/session/:id/terminate`（`:2251-2370`）；opt-in `rootStrict+connected` 才允许 terminate（`:1932-1953,2227-2229`）；`terminate_session` 仍保留旧 basemethod（`f34_hang_guard.py:3164`） | 独立 guard 由 `start_dev` 默认 ensure（`start_dev.py:3102-3131,6357-6368`）；`--no-f34-guard` 可关；`--require-f34-guard` 才 fatal；`transport_terminate_retired=True`；`transport_root_strict_connected_terminate=False`（默认关闭，opt-in 待人类契约裁决） | `test_f34_eureka_guard.py`、`test_f34e_transport_wiring_and_root_strict.py`、`test_f34_transport_retire.py`、`test_f34_pacing_reconnect.py`、`test_f34_guard_supervisor.py`、`test_f34_guard_resilience.py`、`test_f34_hang_guard_logic.py`、`test_f34_hang_guard_integration.py`；最近：`20261215_模块0_f34e守卫传输接线与到期终止.md`（一轮接线 + 二轮 opt-in 收紧） | **已生效且活进程运行中**（pid 43644；heartbeat `transportWired=true`, `f34_to_kernel=normal`, state running）。默认不因传输波动/静默终止；rootStrict 仅升级/等待 |
| 4 | 桥独立守护 `u0_bridge_standalone` → `SharedBridgeSupervisor`（`bridge_guardian.py` + `u0_bridge_standalone.py`） | `SharedBridgeSupervisor`：poll `5.0s`、miss_threshold `2`（`guardian_config.py:57-61`；`bridge_guardian.py:681-692`）、healthz timeout 5s、端口探测 2s、probe_window 15s、quiesce_threshold 5、backoff 1→30s、稳定 300s 清零（`:61-69,681-717`）；owned-hung 身份 = `_owned_bridge` 存在 + alive + `sidecar.pid == owned pid`（`:854-869`） | 共享桥进程（外部编排托管，独立于实例树） | `GET /healthz`（<500 判活）+ TCP 端口监听 + sidecar 对账 + 跨进程文件锁（`:379-397,705-717,986-1076`）；不消费 `axes_shadow` | 正常：健康则清零；连续 miss 达 2：若 strict owned 且端口仍监听 → `owned_hung_detected` → 精确 `terminate()` 自有桥 → 清同 pid stale sidecar → `_restart_once('owned_hung')`（`:1145-1188,999-1076`）；若外来占口/身份不符 → `skipped_occupied` 永不杀（`:1180-1187`）；另 `attach` 收养健康桥并启动守护线程（`:1105-1120`）；`launch_detached` 仅在无 guard 时拉起（`u0_bridge_standalone.py:517-630`） | shared 默认由 `start_dev` ensure standalone + attach-only，失败 fail-loud（`start_dev.py:6135-6147`）；`--legacy-bridge-guard` 回退旧栈内共享守护（`:6131-6132,6178-6204`）；`EUREKA_BRIDGE_GUARDIAN=0` 可人工禁用栈内 BridgeGuardian（`bridge_guardian.py:610`） | `tests/test_bridge_guardian.py`、`tests/test_bridge_guardian_owned_hung.py`、`test_bridge_guardian_config.py`、`test_u0_bridge_standalone*.py`；最近：`20261215_模块0_桥守护覆盖活而失联.md` | **已生效**（guard pid 41564 存活；子桥 24692 存活；sidecar ready；`bridge_standalone_guard.json` fresh） |
| 5 | 栈内 `BridgeGuardian`（dedicated / legacy / 旧行为） | `POLL_INTERVAL_S=0.5`；miss_threshold 取 `guardian_config` 默认 2（`bridge_guardian.py:66-68,432-434`）；health probe 默认 **None**（不启用周期健康探测）除非传 `health_poll_interval_s`（`:493-522`）；quiesce 5、backoff 1→30s、稳定 300s（`:61-69,614-668`）；`EUREKA_BRIDGE_GUARDIAN=0` 禁用（`:610`） | dedicated/自迭代实例自有桥 | 子进程 `poll()` 退出/错误 + spawn 探活窗口 `/healthz`（A5 端口活≠健康）+ sidecar 对账（`:524-668`） | 子进程退出 → 归因锚（stderr 尾 200 行 + bridge.log 尾 100 行）→ 有界 respawn；连续失败达 quiesce 熔断；周期健康探测仅在显式注入时生效 → owned-hung 终止/respawn | start_dev dedicated 路径主动传 `health_poll_interval_s=SHARED_POLL_INTERVAL_S`、`miss_threshold=SHARED_MISS_THRESHOLD`（`start_dev.py:6333-6337`），故 dedicated 已开健康探测；legacy shared 路径走 `SharedBridgeSupervisor`（`:6201-6204`） | 同 `bridge_guardian.py` 套件；`test_u0_bridge_standalone_detach.py` 等；2026-12-15 同文档加周期健康探测 | 代码路径在；当前默认 shared 不启用栈内，仅 fallback/dedicated 时生效 |
| 6 | Cherry `BridgeProcessManager`（`cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts`） | `BRIDGE_READY_TIMEOUT_MS=30s`、poll 250ms（`:37-39`）；重启预算 `BACKOFF=[1,2,4,8]s`、`MAX=5`、窗口 1h、稳定 60s 重置（`:54-59`）；无健康探测，仅子进程 exit/error（`:413-465`） | packaged 主进程代管桥（及 dev 未设 external 时的旧路径） | 子进程退出码 + sidecar 就绪（`bridgeSidecarReady` / `waitReady` 检查 sidecar pid 匹配，`:234-248,489-526`） | spawn 桥（`-m 模块0_核适配层.u0_http_bridge`），退出后按预算/退避重启；预算耗尽报错停止；`EUREKA_BRIDGE_EXTERNAL=1` → 不代管、不重启（`:229-248,413-421`）；`app.isPackaged && !lazyRuntimeEnabled` 才 ensureReadyAndWait（`index.ts:513-530`） | dev 由 start_dev/chatbox ensure 独立桥守护 + `EUREKA_BRIDGE_EXTERNAL=1`；packaged 默认走本管理器；chatbox ensure 失败 → 不设 external 保持旧行为（降级） | `BridgeProcessManager.test.ts`、`BridgeProcessManager.redteam.wave4b.test.ts`、`BridgeProcessManager.stderrLevel.test.ts`、`BridgeRuntimeProvider.test.ts` | packaged 路径有效；当前 dev 活栈是否 external 未直接读 env（见 ⑤） |
| 7 | `kernel_guardian`（共享核唯一看护 + lease 唯一写方） | `miss_threshold=3`（单点 `guardian_config.py:50-56`；env `EUREKA_KERNEL_MISS_THRESHOLD` 可覆盖 `kernel_guardian.py:128,324-326`）、`poll_interval_s=5`、探针窗口 30s（每 attempt 1s、间隔 .75s、最终确认 2×3s，`:135-142`）、`max_attempts=42`、慢重试延迟 300s、健康 600s 清零（`:117-126`）、`SECOND_KERNEL_SCAN_EVERY=12`（`:126,3052-3092`）；`OURS_UNHEALTHY_CONFIRM_THRESHOLD=3`（`:129-130`） | 共享核进程 / 写平面 / lease / 二核异常 | 核 `GET /api/health` + 深健康 `GET /session/status?busy_only=1`（`:1042-1069,2170-2191`）+ `comm_health` 同进程快照（`guardian_to_kernel`、`bridge_to_kernel`，`:2180-2189`）+ lease/PID/netstat 归属（`:2222-2237,3052-3092`） | running：pid 活 + 浅探 + 深探 + comm healthy → ready；慢/unknown/`half_dead`/浅探不可达但进程活 → 只 `_escalate_slow` / 保持 running，**不累计 miss、不 respawn**（`:3193-3249`）；仅 pid 死（独立 death 证据）或 comm 未接线 legacy 路径累计 miss 达 3 → `_respawn`（精确旧 PID / 端口归属检查 / 防二核，`:2997-3048,3250-3265`）；重启/首启成功触发启动孤儿对账 POST（`:2150-2168,2782`）；quiesce 有界重试，10 分钟健康重置 | 生产默认 `backend=prokaryon`、`_comm_enabled` 在非注入态为 True（`:1830-1834`）；`--require-kernel` 决定是否 fatal；`DEFAULT_MISS_THRESHOLD` env 可覆盖 | `test_u0_kernel_guardian.py`、`test_u0_kernel_guardian_p3_deep_health.py`、`test_kernel_guardian_prokaryon.py`、`test_mod17_guardian_no_kill.py`、`test_hsg_cui_guardian_integration.py`（相关）；`20261215_模块i_核读面与死亡语义根治批.md` | **已生效并运行**（pid 24600；lease ready gen2；核 pid 24404；guard seq 427） |
| 8 | `comm_health` + 桥 `/healthz` 核通道真值（`comm_health.py`、`u0_http_bridge.py`、`u0_kernel_adapter.py`） | comm 四态阈值：`SLOW_RTT_MS=3000`、`SLOW_WRITE_BLOCK_MS=1000`、`RATE_WINDOW_MS=10000`、`HEALTHY_SUCCESS_RATE=0.8`、`UNKNOWN_AFTER_MS=5000`、`DEAD_REFUSAL_THRESHOLD=3`（`comm_health.py:149-157`）；TransportHealth 四值映射（`:184-250`）；kernelChannel 读侧 `KERNEL_CHANNEL_STALE_MS=60000`、up 刷新节流 1s（`u0_http_bridge.py:4436-4476`；`u0_kernel_adapter.py:834-850`） | 跨进程通道健康观测（五通道）与 `/healthz` 读面一致性 | `comm_health` 进程内注册表（`_DEFAULT_REGISTRY`，`comm_health.py:718`）；f34_to_kernel sampler（f34e 进程内）；guardian_to_kernel（kernel_guardian 进程内）；bridge_to_kernel（桥 `/healthz` 从顶层 kernelChannel 注入/覆盖）；`/healthz.kernelChannel` 有效值（`effective_kernel_channel_block`） | 只读观察（`comm_healthz_block` 纯缓存读不探测，`u0_http_bridge.py:4380-4433`）；不直接杀/不写终态；`/healthz` 恒 200；`kernelChannel` 取值域 up/down/unknown | `/healthz` read guard 默认开；comm 块 add-only；`transport_health_view()` 纯缓存 | `test_comm_health.py`、`test_comm_health_transport.py`、`test_healthz_channel_truth.py`、`test_m17_comm_healthz_block.py`、`test_u0_blackbox.py`；最近：`20261215_模块0_桥healthz通道真值修复.md` | 代码/桥活（bridge 24692），`/healthz` 未本轮实抓；读路径与测试已落 |
| 9 | 黑盒 probes（`modules/模块10_黑盒真相感知` + cherry `src/main/services/blackbox/index.ts`） | 契约 `probes.registry.json@1.4.0`（`public/schema/blackbox/probes.registry.json:2`）：`T_idle_ms=10000`（`:5`）；verdictRuleSet：`tcp_refused`/`http_5xx`→`FAILED`（`:13-17`）；超时/self-failure/field_missing/not_instrumented→`UNKNOWN`（`verdict.ts:1-13,57-79`）；主进程 ring 每 30s 落盘，保留 240 份（`cherry.../blackbox/index.ts:424-459`）；面板 BRG stale 阈值 60s（`panelModel.ts:214-248`） | 观测/诊断面（非关键路径） | 13 个探针（N1–N7、KRL-HEALTH、WCH-HEARTBEAT、BRG-HIST/ABORT-ERRSEM、HSG-HEALTH、CUI-PRODUCER；`probes.registry.json:24-36`）+ HTTP/TCP/internal 执行器（`blackbox/index.ts:98-166`）；**不消费 axes_shadow**；README/AGENTS 红线：黑盒必须是真相、不得进关键路径 | 只观察：产出五态/FAILED 判定、链帧、ring 快照；不终止/不重启agent/不写会话终态；`registerBlackboxRuntime` 幂等且失败只 log 不抛（`blackbox/index.ts:489-513`） | 主进程装配默认调用（`index.ts:490`）；探针 enabledWhen 按 `implemented===true` / `always` / `mode==='dev'`；`T_idle` 等来自契约 | `modules/模块10` vitest：`registry.contract.test.ts`、`verdictCopy.test.ts`、`panelModel.test.ts` 等；`__tests__/bridgeRuntimeParams.*`；最近：`20261215_模块10_blackbox判别与历史窗口修复.md` | 代码/契约在；bridge、blackbox 活栈存在，但本轮未抓取黑盒快照 |
| 10 | Cherry `EurekaAgentService` TURN_WATCHDOG（主进程回合看门狗，范围外但属于旧判死执行器） | idle 90s、重试 3、busy 重试 6×5s、busyWindows 上限 20、树等待硬顶 1h、unknown 上限 30min、升级最小间隔 60s（`EurekaAgentService.ts:131-174`）；`stalled` 无租约证据 → 不 abort，只 `waitThroughUnknown`（`:2737-2774`）；`busy-max`/`unreachable`/`tree-wait-max` 也改为升级+继续等（`:2672-2685,2804-2834`）；`reclaimed` + 核 idle + 无活跃后代三重证据才 `failCloseWithAbort`（`:2751-2762`）；`failed` 终态仍 fail-close（`:2722-2735`） | Cherry 主进程 turn 结束判定 / 失败关闭 | 核 `/state`/turn reconcile（`reconcileTurnState`）+ `probeKernelTreeActivity` + `kernelQuestionRelay` + `detail.leaseReclaimed`（`:2715,2737-2774`）；不走 axes_shadow | `failCloseWithAbort` → `interruptKernelSession` + `settleReject`（`:2538-2563`）；`stalled`/`busy`/`unreachable`/`tree` 仅升级人类信号 + 等待；`failed` 仍失败关闭 | 常量 env 可覆盖（`EUREKA_TURN_WATCHDOG_*`）；代码常驻 | 测试：`EurekaAgentService.m17StalledNoDeath.test.ts`、`EurekaAgentService.p3SlowIsUnknown.test.ts`、`EurekaAgentService.w5WatchdogTreeExempt.test.ts`、`EurekaAgentService.watchdogAwaitingHuman.test.ts`、`EurekaAgentService.phase0WatchdogReclaim.test.ts` 等；最近：2026-12-12 G-2-A 失效关闭退役、2026-12-15 GAP-04 清理 | 代码在；本轮未直读当前 Cherry 运行态日志 |
| 11 | 辅助 HSG/CUI 守护（**范围外残留**，`guardian_config.py` + `u0_aux_guardian.py` 等） | `miss_threshold=3`、`poll_interval_s=5`、backoff `(1,2,4,8)`、`max_restarts_per_window=5`、窗口 3600s、稳定 60s、startup grace 20s；CUI 另有 `status_stale_s=60`（`guardian_config.py:106-127`） | HSG 星轨 / CUI producer 辅助进程 | 宿主健康/状态文件/端口（本轮未深入源码） | 判死重启（本轮未深入验证动作细节） | 共享模式各 1 份；full 按实例派生（`guardian_config.py:573-665`） | `test_u0_aux_guardian.py`、`test_hsg_cui_guardian_integration.py`、`test_u0_hsg_standalone.py`、`test_u0_cui_standalone.py`（未本轮执行） | 未核查活进程；**纳入后续独立勘察** |

---

## ③ 矛盾 / 冗余 / 失效点

> 按「影响面 × 确定性」排列；均给出 file:line。

### C1 多判死源时间尺度互相不一致（真矛盾）

| 判死/升级源 | 触发时间（默认） | 证据 |
|---|---|---|
| execution lease TTL 到期 | 30s（心跳 margin 5s，心跳 2.5s，同窗口重试 5 次约 +2.2s） | `execution.py:334-347,400-410`；`event/lease.py:35` |
| execution stall 顺延上限 | 120s（随后 unknown/允许 reclaim） | `execution.py:374,3849-3884,6712-6726`；`config.py:149` |
| execution V1 无进展 | 300s（2026-12-09 由 1200s 下调） | `config.py:163-168`；`execution.py:4010-4071` |
| kernel_guardian 浅/深探针窗口 | 30s 窗口（每 attempt 1s × 多次 + 最终确认 2×3s）；miss_threshold=3 × poll 5s | `kernel_guardian.py:135-142,3181-3265`；`guardian_config.py:50-56` |
| bridge standalone owned-hung | miss_threshold=2 × poll 5s ≈ 10s（healthz timeout 5s） | `bridge_guardian.py:681-692,1145-1188`；`guardian_config.py:57-61` |
| f34 hang 子会话窗口 | 900s（15min）；根严格 3 窗 = 2700s（45min） | `f34_hang_guard.py:114-124,366-368,2896-2967`；`f34/f34e/heartbeat.json` windowMs 900000 |
| Cherry TURN_WATCHDOG idle | 90s（busy 窗口 20 次；unknown 30min） | `EurekaAgentService.ts:131-174` |

影响：同一会话/进程卡顿可能在 30s → 120s → 300s → 900s 不同时刻被不同层分别判成「租约过期 / 无进展 / 慢 / 挂起」，且动作语义不同（重取/回收 interrupted / 升级 / 终止）。尤其：**bridge 约 10s 就杀自有桥，而 kernel 与 f34 在同一时段只升级不杀**。这是「同一故障域两套判死哲学」（③-C2）。

### C2 桥守护仍以「health miss ×2」杀自有桥，与「slow/unknown ≠ dead」原则冲突（设计矛盾）

- `SharedBridgeSupervisor.poll_once()`：`health_fn()` 连续失败达 `miss_threshold`（默认 2）后，若端口仍监听且严格 owned 身份成立，直接 `_terminate_owned_hung_proc(proc)` → `_restart_once('owned_hung')`（`bridge_guardian.py:1145-1188`）；`BridgeGuardian.probe_health_once()` 同样在连续 miss 达阈值且进程存活时返回 `_OWNED_HUNG`，终止 owned 桥（`:472-522`）。
- 对照：模块17 目标 `A1 unknown≠dead`、`G-1 A` 仅独立死亡证据才清理（`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md:69-101,225-234`）；`kernel_guardian` 在 comm 接线时对 `half_dead`/深健康失败/浅探不可达都只 `_escalate_slow`、不累计 miss（`kernel_guardian.py:3193-3249`）；f34e 默认完全不因传输证据终止（`f34_eureka_guard.py:2224-2230`）。
- 注：桥守护有严格 owned 身份 + sidecar pid 匹配（不杀外来桥），且日志标注 P3「单次 miss 不动作」；但「连续 health 失败」仍是可观测性证据，不是进程死亡证据。**桥域与核/会话域的判死纪律不一致。**

### C3 已退役语义仍在文档/代码里活着（失效点 / 假退役）

1. **execution stale 自愈口径反转**：`_start_lease_heartbeat` docstring 仍写「终态失败（EUREKA_FENCING_STALE = 租约真过期 / token 不符 / 非 active）⇒ fail-closed ... **不 re-acquire 自愈**」（`execution.py:3894-3898`）；实际 `_maybe_renew_locked` 在 stale 时调用 `_reacquire_lease_locked` 重取所有权并 `_note_lease_recovered(via="reacquire")`（`:3524-3533,3543-3579`）。同一行为两套说明。
2. **f34 旧 `terminate` 机制仍在**：配置注释写「传输触发 terminate 完全退役」（`f34_eureka_guard.py:191-195`），但 `f34_hang_guard.py:23-24,3164` 仍保留 `POST /session/:id/terminate` 基类实现、`f34_eureka_guard.terminate_session` 仍完整走 main action + 核降级路径（`:2212-2370`），且 `transport_terminate_retired=False` 可恢复旧行为。默认安全，但「退役」是闸门而非删除。
3. **Cherry stalled fail-close 退役但 `failCloseWithAbort` 活着**：注释说 stalled 永不 abort（`EurekaAgentService.ts:2741-2749,2764-2773`），但函数本体仍在（`:2543-2563`），并继续被 `failed`（`:2722-2735`）与 `reclaimed` 三重证据分支（`:2753-2762`）调用。若把「退役」读成「不再存在」会误判。
4. **黑盒 ring 注释滞后**：`startBlackboxRing` 注释说「保留 10 份」（`cherry.../blackbox/index.ts:509`），常量已 `RING_KEEP = 240`（`:431`，同文件 426-430 注释解释 240）；仅注释漂移，非行为缺陷，但验证时容易误读。
5. **f34e `FALLBACK_RETIRED_CONDITION`**：声明 pending 条件 `M2/M3_landed_and_parent_prompt_fallback_removed`（`f34_eureka_guard.py:127,1552`）仍存在；本轮未验证对应条件是否已满足（见 ⑤）。

### C4 stall-aware 顺延 vs reclaim 终态写入的口径矛盾（行为面）

- `_renew_defer`：`defer_max` 未到 → 标 `lease_fenced` + `lease_fenced` / `lease_deferring`，返回 deferred；越界 → 标 `lease_unknown`，注释明确「仍**不**写终态：真死由独立死亡证据或安全阀 V1/V2 收口」（`execution.py:3849-3857`）。
- 但 `_reclaim_eligible` 在 `lease_fenced` 且顺延未越 `defer_max` 时不回收；**一旦越界（>120s）或 `lease_fenced` 被清除/未置位**，只要 lease `expires_at_ms <= now` 或 lease 缺失，就允许 `reclaim_expired_leases` 接管并 `request_terminal(reason="interrupted", resumable=True)`（`:6712-6726,6801-6808`）——这是**写终态**（虽可续），时间点早于 V1 300s 与 f34 900s/2700s。二者对「越界后谁收口」表述不一致。
- 另：`_reclaim_locked` 在 append 失败时 fail-closed 不改内存态（`:6809-6817`），但一旦成功立即 `cancel/halt` + terminal + `enqueue_resume`（`:6828-6858`），会与同窗口内正在恢复的 heartbeat 竞争（`reclaim_inflight` 仅防 reclaim 之间，不防与 renew 竞争；实际靠锁与代际复核，`version`/token）。这是需要红队验证的竞态边界（未本轮验证）。

### C5 阈值注释与数值方向相反（文档/配置矛盾）

- `config.py:164-168` 注释：「F34 15min 守卫仍为主，核 V1 为兜底；V2（run 活跃墙钟）扣全部 suspend」；但默认 `safety_progress_timeout_s=300`（5min）< f34 `window_ms=900000`（15min），且 f34e 默认不 terminate（`:2224-2230`）。对活跃但无新输出的 run，数值上 **V1（300s）先触发**，f34 只观察/升级。所谓「主/兜底」与实际时间序相反。
- `config.py:152-154` 说 `max_tool_rounds` / `max_model_calls` 默认 None（不受固定上限），与 V1/V2 墙钟阀并存；并非矛盾，但「轮次限制取消后安全阀成为唯一硬截断」需在运行手册中明确。

### C6 读路径「只观察」不统一（行为面矛盾）

- `state(session_id)`：默认 `_reclaim_on_read=False` → 不回收，仅 `sess.frame()`（`execution.py:330-332,7367-7377`）。
- `list_sessions()`（`GET /session?...`）在 `cursor is None` 时仍调用 `reclaim_expired_leases(max_sessions=256)`（`:7391-7395`）；`list_sessions_start()` 同样在 `cursor is None` 时 sweep（`:7452-7453`）。
- `list_sessions_no_reclaim()` 存在（`:7397-7406`），但只由 `http_api.py:1632-1639` 在 `reclaim=0` 时调用；`router.py:2480` 用 `reclaim=0` 做 busy discovery；而常规 `GET /session` 首屏是有副作用读（可能把 busy 过期会话写 `interrupted(resumable)` + 并入 resume 队列）。「读只观察」只在单会话 `state()` 成立，列表首屏不成立。
- 另外 `list_sessions_no_reclaim` 的 docstring 明确说 Leaf K（2026-12-15）为避免 `/session/status` 逐 busy 会话 lease 读取而加（`:7400-7405`），说明这是已知但仅局部收敛的读侧副作用。

### C7 `comm_health` 不是跨进程权威；五通道仅部分真实接线（架构级矛盾）

- `comm_health` 注册表是模块级进程内全局 `_DEFAULT_REGISTRY`（`comm_health.py:718-775`）；`transport_health_view()` 只读当前进程缓存（`:773-775`）。各进程各自注册：
  - f34e 进程：`wire_kernel_transport()` 把 `f34_to_kernel` 接到自己的 sampler（`f34_eureka_guard.py:1850-1873,2684`）；只读自己进程的 `transport_health_view()`（`:1897-1915`）。
  - kernel_guardian 进程：只报 `guardian_to_kernel`（`kernel_guardian.py:2080-2147`）；深健康读自己进程快照里的 `guardian_to_kernel` 与 `bridge_to_kernel`（`:2180-2189`）。
  - u0_http_bridge 进程：`comm_healthz_block()` 调 `comm_health.healthz_block()`（自己进程的注册表，通常空），然后由 `_fill` **无条件注入/覆盖** `bridge_to_kernel`，映射 `{"up":"healthy","down":"slow","unknown":"unknown"}`（`u0_http_bridge.py:4397-4410`）。
  - 生产代码中未找到 `cherry_to_bridge` 与 `sse` 的真实采样器注册（`grep register_sampler|wire_samplers` 仅见测试/桩与 f34e 接线；规范通道定义见 `comm_health.py:172-180`）。
- 后果：`/healthz.comm` 看到的「五通道」其实是各进程/桥临时拼装的子集；`bridge_to_kernel` 的 down 被映射成 `slow`（`:4402`），于是顶层 `kernelChannel="down"` 与 `comm.channels.bridge_to_kernel.state="slow"` 同载荷不同词；且 `_fill` 可能覆盖真实采样（若未来接入真实 `bridge_to_kernel` sampler）。
- 另：`comm_health` 的四态词与 `f34_eureka_guard` 的 `transportState`（connected / disconnected_suspected / disconnected_confirmed / unobservable / unwired）及 `execution` 的 liveness（active/suspended/stalled）不是同一词表；只有 `TransportHealth` 映射有确定性断言（`comm_health.py:221-250`），其余映射散落在各消费者。

### C8 三套/多套状态词汇并存，模块17 词汇仅影子/桩

- `execution.SessionState`：`state idle/busy/terminal` + `liveness_state active/suspended/stalled` + `last_status_reason lease_fenced/lease_unknown/lease_expired` + `fencing_token`（`execution.py:1191-1275`）；`state_axes_shadow` 另派生 `alive/unknown/dead`、`active/closed`、`attached/isolated/superseded`、`healthy/degraded/stalled/unknown`、`complete/partial/unavailable`（`state_axes_shadow.py:47-67`）。
- `comm_health`：`healthy/slow/unknown/dead` → `TransportHealth normal/reconnecting/abnormal/disconnected_confirmed`（`comm_health.py:160-178,192-219`）。
- `module17/state_envelope.py`：`liveness/lifecycle/isolation/observer/coverage/progress/last_action/reason_code` + 双轴 `TransportHealth` / `SessionLifecycle`（`state_envelope.py:56-67,127-156`）；但只有纯映射函数/桩，未实现传输（文件头 `:1-9`），目录仅 `state_envelope.py` + `test_state_envelope_stub.py`。
- `f34_hang_guard`：`/session/status` type + `idle/busy` + `arbitrable` + `rootStrictMet`/`root_strict_not_met`（`f34_hang_guard.py:9-27,2896-2967`）。
- `blackbox`：`FiveState`（`ACTIVE/IDLE/...`）+ `probes.registry.json@1.4.0` 的 `verdictRuleSet`（`verdict.ts:1-13,57-79`）；`u0_http_bridge` 的 `kernelChannel up/down/unknown`（`u0_http_bridge.py:10071-10085`）。
- **同一语义「卡住/静默」**至少可用 6 种词表达；跨层没有统一 reducer/映射表在运行期强制（`20261213_模块17_三套状态词汇映射基线.md` 是文档基线，不是运行时强制点）。

### C9 f34e 的「独立死亡证据」与 opt-in 造成默认「永不 terminate」——与「f34 是唯一根起搏/仲裁执行者」的旧文案不一致

- 默认 `transport_terminate_retired=True`（`f34_eureka_guard.py:195`）→ `terminate_session` 入口首先判 `if not death_reason`：若 `_can_terminate_on_root_strict` 为 False（默认 `transport_root_strict_connected_terminate=False`，`:204,1940-1943`），直接 `_observe_transport_fluctuation` 返回（`:2224-2230`）。
- 但 f34 的 `_independent_death_evidence()` 生产路径只读 `comm_health.transport_health_view().get("f34_to_kernel") == "disconnected_confirmed"`（`:1993-2014`）；`f34_to_kernel` 的真实 sampler 在 f34e 进程内（`:774-885`），其 `SampleResult` 只有在连接拒绝 + `peer_alive=False`（lease pid 独立确认不存在）才会被 `comm_health` 判 dead（`comm_health.py:321-331`；`f34_eureka_guard.py:759-885` 注释）。也就是说，在核进程仍活、仅 HTTP/传输慢或卡时，f34e 永远只升级，不会 terminate；只有核进程真死（且 sampler 观测到连续拒绝 + lease pid 死）才可能进入 terminate。
- 这与旧 F34-D 设计「hung 静默窗口到期 → POST terminate」是两套语义；旧语义只在 `transport_terminate_retired=False`（非默认）或外部注入 `death_evidence_provider` 时恢复。**运行手册若仍按旧文案理解会误判「f34 为什么不杀」。**

### C10 桥/核看护阈值定义「单点」不彻底（配置冗余）

- `guardian_config.py` 声称阈值单点定义（`:1-17,50-67`），但 `bridge_guardian.py` 模块级 `POLL_INTERVAL_S=0.5`（`:68`）与 `SHARED_POLL_INTERVAL_S=_gc.GUARDIAN_THRESHOLDS["bridge"]["poll_interval_s"]`（5.0s，`:681`）并存；`BridgeGuardian` 默认 `poll_interval_s=POLL_INTERVAL_S`（`:429`）而非配置单点；`SHARED_MISS_THRESHOLD` 取配置（`:688`），`BridgeGuardian` 的 `miss_threshold` 也在构造器缺省取配置（`:432-434`）。`start_dev` dedicated 分支显式传 `SHARED_POLL_INTERVAL_S=5.0` 作为 `health_poll_interval_s`（`:6333-6336`），形成「0.5s 轮询 + 5s 探活」的混合参数；legacy 路径仍 0.5s poll。注释「单点」与实际不成立。
- `u0_http_bridge.py:4436` 的 `KERNEL_CHANNEL_STALE_MS=60000` 与 `panelModel.ts:220` 的 `BRG_CHANNEL_STALE_MS=60000` 双份常量（无共享 schema/生成源）；改一处会漂移。
- `kernel_guardian.py` 同时保留 `OURS_UNHEALTHY_CONFIRM_THRESHOLD=3`（`:129-130`）与 `miss_threshold`（默认 3，env 可覆盖，`guardian_config.py:50-56`）两套确认概念；实际判定路径用 `_consec_miss >= miss_threshold`（`:3264`），前者只在 `_ours_unhealthy_counts` 相关路径使用（`:1895-1897,2385`）——需确认是否旧路径残留。

### C11 `start_dev` 形态分支覆盖差异：chatbox 不 ensure 核/f34，仅 ensure 桥

- `start_dev.py:6034-6036`：`target == chatbox` 在进入全栈启动前直接 `return _startup_chatbox(...)`；因此 main 路径里的 `ensure_kernel_guardian`（`:6084,6099`）和 `_wire_hang_guard`（`:6357`）均不会执行；`_startup_chatbox` 只调 `_ensure_chatbox_bridge_standalone`（`:7038`）。活栈 f34/kernel 进程存在是因为当前跑的是其他 target/既有进程，不是 chatbox 分支 ensure 的结果。
- 影响：chatbox 目标下若核/桥未由外部事先拉起，无 kernel guardian、无 f34；桥 ensure 失败会 WARN 降级并可能回落到 Cherry `BridgeProcessManager`（packaged 路径或旧行为），形成看护覆盖空窗（见 `20261215_模块0_桥守护覆盖活而失联.md:21-36`）。

### C12 辅助 HSG/CUI 守护与主看护并列但未纳入本轮统一规则

- `guardian_config.py:106-127` 定义 `AUX_GUARDIAN_THRESHOLDS`（miss 3 / poll 5s / 5 restarts per 1h / backoff 1,2,4,8s / stable 60s / startup grace 20s；CUI `status_stale_s=60`）；`u0_aux_guardian.py` 等独立守护存在。其「miss_threshold=3 → 判死重启」与 bridge/kernel/f34/execution 术语/阈值不一致，且不在本次 1-6 范围深读；属于「旧执行器」残留盘点盲区。

### C13 blackbox「判别」与运行执行器 oracle 无共享

- blackbox verdict 用 `probes.registry.json` 的契约 observation→verdict（`verdict.ts:4-13,57-79`），而执行器使用各自 HTTP/SSE/进程/lease 判据；两者没有共享 `StateEnvelope`/`axes_shadow`，也无共用的「存活/未知/死亡」定义（blackbox 五态含 `FAILED`/`UNKNOWN` 等）。黑盒是观测正确性工具，不应被当作运行期防呆执行器；但当前 `/healthz`、`/healthz.comm`、`/healthz.f34_guard` 与黑盒探针 KRL-HEALTH/WCH-HEARTBEAT 等存在部分重叠观测，值可能因采样时点/来源不同而互相不一致（如 `kernelChannel` vs `comm.bridge_to_kernel`，见 C7）。

---

## ④ 与模块17目标架构的差距

> 目标依据：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`（双轴状态机、断→判→接→续、控制权分层、重启纪律）；`.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md`（事件账本唯一真相 + 单一 reducer + 四正交轴）；`.trae/documents/20261212_模块17_G2A传输证据failclose退役.md`（cherry G-2-A）。

| 目标（模块17） | 当前实况 | 差距 / 证据 |
|---|---|---|
| **单一健康权威**：`comm_health` 五通道 → `TransportHealth` 四值，作为每通道唯一健康源 | `comm_health` 是每进程 `_DEFAULT_REGISTRY`（`comm_health.py:718-775`）；f34e / kernel_guardian / 桥各自进程内注册；`bridge_to_kernel` 由桥 `/healthz` 注入并覆盖；`sse`/`cherry_to_bridge` 无生产采样器 | **无跨进程聚合视图**；五通道未全接线；`/healthz.comm` 只是各进程子集拼装（③-C7） |
| **A1 `unknown≠dead`**：不可观测仅 `abnormal`，永不 `disconnected_confirmed`；`disconnected_confirmed` 只由独立死亡证据 | `comm_health._compute_state` 已按此实现（`:317-365`）；f34e 默认不杀；kernel_guardian 慢/未知不重启（`:3193-3249`）；Cherry stalled 不再 abort（`EurekaAgentService.ts:2737-2774`） | **桥守护是例外**：health miss ×2 → terminate owned 桥（`bridge_guardian.py:1145-1188`）；需明确桥域是否允许「可逆重启」例外或改为独立死亡证据 |
| **B1 `transport-never-terminal`**：传输事件永不写 run 终态，终态仅由 run 显式事件产生 | `execution` 的 V1/V2/lease reclaim 写 `interrupted(resumable)` 但归因为「进度/租约」而非传输；Cherry stalled 不写终态；f34e 默认不写终态 | **仍有非 run 事件写终态的路径**：`reclaim_expired_leases` 写 `session.terminal(interrupted)`（`:6654-6858`），V1/V2 写 `interrupted`（`:4115-4142`）；是否都属于「run 显式终态」在架构文档中未逐条对齐（文档 §三 P2 允许「服务端写显式可续中断」，但需以「服务端」边界为准） |
| **观察者不杀 / 控制权分层**：kernel_guardian（仅确死重启）、f34e（观察+根起搏，仅确死清理）、bridge（重连/观测）、cherry（重连/升级，不 fail-close） | kernel_guardian 基本符合；f34e 默认符合（但旧 terminate 代码/flag 仍在）；cherry 基本符合（stalled/busy/unreachable 不杀，reclaimed 三重证据才 abort） | 桥守护仍 miss 即杀（见上）；f34e opt-in 待人类裁决（G-1/GAP-05 二轮）；`comm_health` 未统一；旧机制未物理删除（只 flag 退役） |
| **四正交轴 + 事件账本唯一真相 + 单一 reducer** | `axes_shadow` 是 Phase1 **默认关闭** shadow（`state_axes_shadow.py:70-76`；`execution.py:1259-1263` 仅 `EUREKA_STATE_AXES_SHADOW` 开启时写入 frame）；`module17/state_envelope.py` 是纯映射桩（`:1-9`）；核/读模型/池/内存状态仍多写面（`20261213_...reducer设计.md:13-24`） | **未达到**：没有统一 reducer 在运行期驱动，四轴/三轴仅影子；`StateEnvelope` 无真实传输/消费者；`module17` 目录仅 `state_envelope.py` + test |
| **`StateEnvelope` 作为父 agent 机器可判定信封** | 仅 `state_envelope.py:127-156,309-412` 纯派生函数 + 单测 `test_state_envelope_stub.py` | **未接线**：未发现任何运行时代码消费 `StateEnvelope`/`state_envelope.py`；`axes_shadow` 默认关闭且未被 guardians 读取 |
| **探针/观测不与被观测通道重合（A2）** | `/healthz.comm` 纯缓存读（`u0_http_bridge.py:4380-4384`）；`comm_health.collect_once` 旁路采样（`comm_health.py:373-419`） | 部分满足；但各进程采样器自带 HTTP 探针（f34e 1s timeout、kernel_guardian 7×1s）与业务请求共享内核/网络，非隔离观测面；`/healthz` 读侧护栏不探测（好） |
| **UI 双轴（生命周期徽标 + 传输标签）** | `panelModel.ts` 已显示 `kernelChannel`/`checked`/stale（`:214-248`）；blackbox 链/启动面存在；`module17` 双轴 schema 草案在文档（`20261212_...:320-359`），G-3 未决 | 未逐屏审计；当前 UI 读取的是 `/healthz` 字段与 blackbox 五态，不是 `StateEnvelope` 双轴；两套更新时间/阈值可能漂移 |
| **单一阈值/单点定义** | `guardian_config.py` 集中了 kernel/bridge/aux/f34 落点与主要阈值（`:50-127,180-212`）；但 `execution` 阈值在 `session/config.py` + `execution.py`，`f34` 在 `f34_hang_guard.py`，Cherry 在 TS 常量，comm 在 `comm_health.py`，blackbox 在契约 | 跨层无统一阈值表；同一「stale」有 60s（backend/UI）、5s×3（comm unknown）、15min/45min（f34）、90s（Cherry）等至少 4 种量级 |

**总体判断**：模块17 的「双轴 + 单一健康权威 + 观察者不杀 + 四轴 reducer」目标目前只落地了**局部原则**（comm_health 四态映射、kernel_guardian slow≠dead、f34e 默认传输退役、cherry stalled 退役、StateEnvelope 纯映射桩），**尚未形成运行期统一架构**；当前仍是「旧执行器各自加闸门/各自打补丁」的过渡态。G-1（f34 opt-in）、G-2（cherry G-2-A 已落 A 方向）、G-3（双轴 schema 落位）中，G-1 与 G-3 仍待人类裁决（文档 `20261212_...:351-361`；锚点 `2026-12-15_生产活测事故桥失联根因与修复批` 记「裁决 f34e opt-in 与 K R2-A/R2-B」未闭合）。

---

## ⑤ 不确定项 / 未覆盖边界

1. **未复跑任何测试**：本轮为只读勘察，未执行 `test_entry_adapter.py` / pytest / vitest；矩阵「测试文件 / 最近修复」来自代码存在性与变更档/锚点记录，不等于当前全绿。
2. **未验证当前活栈是否加载了最新构建**：活进程 17:58–18:28 启动，核 lease generation=2、guard seq 427、f34e heartbeat seq 196；代码中 12-15 修复均已在工作区读到，但 Cherry main/renderer 是否已 reload 新构建（`cherry-studio-v1.9/out`）未逐文件核对（锚点状态称「人类重启活测未发生、未闭合」）。
3. **Cherry 当前进程的 `EUREKA_BRIDGE_EXTERNAL` 环境未直接读取**：只确认 6 个 electron 进程存在；因此不能断言当前 dev 栈一定由 `u0_bridge_standalone` 托管而非 `BridgeProcessManager`（从 6 个 electron 的父/启动时刻与桥 41564→24692 的结构看更像 start_dev+独立守护，但未读 `/proc`/env）。
4. **f34e 独立死亡证据在真实运行中的可达性未实测**：默认终止需要 `f34_to_kernel == disconnected_confirmed`（来自 sampler refusal + lease pid 死亡）或外部注入 provider；本轮只读代码，未构造真实核死亡/拒绝场景，未验证 `peer_alive=False` 路径在 Windows 连接拒绝下的实际命中率。
5. **f34 `FALLBACK_RETIRED_CONDITION` 是否满足**：常量 `M2/M3_landed_and_parent_prompt_fallback_removed`（`f34_eureka_guard.py:127,1552`）对应父 prompt fallback 是否已彻底移除，本轮未逐条验证 `parent_fallback_enabled` 相关分支与历史 M2/M3 落地证据。
6. **f34 `rootRepacing` 细节未深读**：本轮确认 f34e 保留 root pacing/repacing 配置与事件字段（`f34_eureka_guard.py:186-189,686-703`，heartbeat 有 `rootRepacingAttempts/Pending`），但未逐行审计 repacing 注入路径（bridge prompt vs kernel）与「不重投副作用」保证；该项属于起搏执行器，建议另一叶/后续补读。
7. **`f34_guard_supervisor.py` 内部**：本轮只确认 kernel_guardian 每 poll 调 `self.f34_supervisor.tick(...)`（`kernel_guardian.py:3126-3141`）且 supervisor 文件存在；未展开其崩溃退避/重启配额/判死细节（属于 f34 外层守护，可能存在与 f34 standalone `watch` 的另一套预算，需补读）。
8. **`u0_aux_guardian.py` / HSG / CUI 守护**：只在 `guardian_config.py:106-127` 读到阈值单点，未深入源码与当前进程；矩阵列为范围外残留，不代表已验收。
9. **CUI/HSG 与 start_dev `_startup_chatbox` 的 `_ensure_chatbox_hsg`**：`start_dev.py:6873-6901` 有后台 HSG 托管（异常仅 WARN）；本轮未展开其重启阈值与 f34/内核的交互。
10. **读路径 reclaim 的并发竞态**：`_reclaim_eligible` 锁外网络窗口 + `_reclaim_locked` 锁外 `acquire`/`request_terminal` 的设计文档声称有 `version`/`reclaim_inflight` 双检（`execution.py:6737-6760,6823-6827`），但本轮只读，未构造“reclaim 与 heartbeat 同窗口恢复/续租”的实时红队场景；`tests/...test_phase0_reclaim_lock_decoupling.py` 存在但不等于本轮已跑。
11. **状态机词汇映射基线文档**：`20261213_模块17_三套状态词汇映射基线.md` 只作参照，未逐表逐行比对当前代码最新漂移；报告中 C8 的词汇并列来自代码实读，映射完整性仍需独立评审。
12. **时间/行号漂移**：`start_dev.py`、`u0_http_bridge.py`、`kernel_guardian.py` 等文件在本日仍有并发编辑（锚点事件记「并发写冻结待静默窗口」），本报告行号以 18:30–18:50 读面为准，后续合流后需复核行号。

---

## 附：关键证据索引（file:line）

- 执行面 lease/顺延/reclaim/安全阀：`modules/模块i_EurekaProkaryon/session/execution.py:304-410,1063-1131,1839,3159-3210,3486-3579,3764-3919,3980-4159,6654-6858,7367-7453`；`event/lease.py:1-21,35,73-241`；`session/config.py:145-175`。
- f34e / f34 基类：`modules/模块0_核适配层/f34_eureka_guard.py:113-216,684-885,1830-2014,2016-2370,2665-2705`；`f34_hang_guard.py:1-45,114-142,337-411,2896-2967,3164`；`f34_eureka_guard_standalone.py:53-93,699-740,784`。
- 桥守护：`bridge_guardian.py:33-74,401-522,524-668,678-717,792-887,999-1201`；`modules/模块0_核适配层/u0_bridge_standalone.py:9-38,85-108,517-630`；`start_dev.py:6131-6204,6333-6337,6935-7007,7038`；`cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts:37-59,229-248,413-465,489-548`；`cherry-studio-v1.9/src/main/index.ts:513-530`。
- kernel guardian / config：`modules/模块0_核适配层/kernel_guardian.py:107-142,1826-1838,2040-2217,2979-3092,3126-3267`；`guardian_config.py:50-67,106-127,180-212,573-665`。
- healthz / comm / channel truth：`modules/模块0_核适配层/comm_health.py:149-180,184-250,317-365,373-419,589-600,668-775`；`u0_http_bridge.py:4380-4476,10050-10137`；`u0_kernel_adapter.py:816-850,1081-1095,1185-1217`；`modules/模块10_黑盒真相感知/src/ui/panelModel.ts:214-248`。
- 黑盒：`public/schema/blackbox/probes.registry.json:2,5,13-17,24-36`；`modules/模块10_黑盒真相感知/src/collector/verdict.ts:1-13,57-79`；`cherry-studio-v1.9/src/main/services/blackbox/index.ts:98-166,424-459,489-510`。
- Cherry watchdog / 黑盒相邻：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:131-174,2538-2563,2631-2675,2705-2837`。
- 模块17 目标与现状：`modules/模块17_anyaforger-system/state_envelope.py:1-48,56-67,127-156,309-412`；`modules/模块i_EurekaProkaryon/session/state_axes_shadow.py:40,47-67,70-76,83-117,186-282`；`modules/模块i_EurekaProkaryon/session/execution.py:1258-1263`；`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md:30-37,56-60,69-137,225-234,351-361`；`.trae/documents/20261213_模块17_会话状态机四轴reducer设计.md:22-33,59-70`。
- 12-15 修复变更档：`.trae/documents/20261215_模块0_f34e守卫传输接线与到期终止.md`、`20261215_模块0_桥守护覆盖活而失联.md`、`20261215_模块0_桥healthz通道真值修复.md`、`20261215_模块i_核读面与死亡语义根治批.md`、`20261215_模块10_blackbox判别与历史窗口修复.md`；锚点状态文件 `2026-12-15_生产活测事故桥失联根因与修复批.json`（未闭合、待人类裁决）。
- 活进程/状态快照（本轮只读）：pid 24600（kernel_guardian）、24404（prokaryon kernel:23336）、41564（u0_bridge_standalone）、24692（u0_http_bridge:8770）、43644（f34e guard）；`modules/模块0_核适配层/data/logs/kernel_instance.json`；`bridge_instance.json`；`test_reports/kernel_standalone_guard.json`；`test_reports/bridge_standalone_guard.json`；`test_reports/f34/f34e/heartbeat.json`。
