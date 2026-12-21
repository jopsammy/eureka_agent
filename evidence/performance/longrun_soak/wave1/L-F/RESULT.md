# L-F 故障注入结果

> 隔离栈故障注入（非正式 MDLT 证据；叶 L-F 闭合范围）。approval_ref=human-20261205-longrun-soak

- run_id: `lf_20261205_043829`  status: `measured`  elapsed: `74.3s`  deadline_hit: `False`
- 端口: provider=26340 kernel=26341 bridge=26342
- PID: {"driver": 26976, "kernel": 27984, "bridge": 24360, "aux_guardian": 13588}
- kernel_ready=True bridge_ready=True

## 一、逐故障结论

| 故障 | 结论 | 关键数值 |
|---|---|---|
| kill shard | **PASS** | r1_fail_closed=True rebuild=True no_orphan=True killed=20272 new=[28416] stuck=terminal fake_idle=False |
| slow provider | **PASS** | turn_ms=5213.6 provider_last_ms=4004.7 kh_max=25.3 bh_max=26.8 r2=True |
| SSE 断连风暴 | **PASS** | r1 reclaim=True(13.2s) r2 reclaim=True(15.3s) threadsΔ=4 handlesΔ=7 base_busy=0 base_conns=3 |
| DB 锁 | **PASS** | lock_proven=True alive=True structured=True blocked=True write_ok=True recovery=True write=201/2067.7ms |
| 桥重启 / reanchor | **PASS** | conns base=5 c1=3 kill=0 restartbase=2 c2=4 old_cleaned=True no_double=True |
| aux guardian 杀 | **PASS** | ward1=15072 killed=True ward2=32128 respawn_s=2.36 alive=True |
| 磁盘慢（可选） | **UNDECIDABLE** | no safe isolation-level IO slowdown without patching product writes |

## 二、恢复证据 / 泄漏判据

- kill shard: R-1 fail-closed = status 在 shard 不可扫时返回 503（非假 idle）；重建 = autoscaler 拉起新 shard；无孤儿 = 旧 shard PID 消失。
- slow provider: 忙时 kernel/bridge healthz 仍快速且 200（R-2 不同步探核）；轮次在界定内完成。
- SSE 风暴: bridge `sseClientBusy` 回落、线程/句柄增量有界、healthz 200。
- DB 锁: 锁确实持有时第二连接 BEGIN IMMEDIATE 失败；核不崩溃、响结构化、释放后恢复。
- 桥重启: kill 后核侧连接数下降（旧 SSE 清理）；重启后单客户端连接数不翻倍（H42 无双重订阅）。
- aux guardian: ward 被杀后由真实 `u0_aux_guardian.AuxGuardian` respawn，无 crash-loop/exhausted。

## 三、器械自检

- 故障确实注入: kill_shard killed PID=20272；slow_provider provider_last_ms=4004.7；SSE r1={'kernel': {'attempts': 998, 'ok': 998, 'errors': 0}, 'bridge': {'attempts': 295, 'ok': 295, 'errors': 0}, 'reclaim_ok': True, 'reclaim_s': 13.2, 'last': {'t': 13.2, 'sseClientBusy': 0, 'conns': 3, 'bridge_status': 200}} r2={'kernel': {'attempts': 700, 'ok': 700, 'errors': 0}, 'bridge': {'attempts': 231, 'ok': 231, 'errors': 0}, 'reclaim_ok': True, 'reclaim_s': 15.3, 'last': {'t': 15.3, 'sseClientBusy': 0, 'conns': 5, 'bridge_status': 200}}；DB lock_proven=True blocked=True；bridge old_pid=39364 new_pid=24360；aux ward1=15072 ward2=32128
- 恢复观测确实发生: samples.jsonl 覆盖每故障前后 phase；healthz 200 前后样本存在。

## 四、清理与共享栈零触碰

- ports_after_clear: `{"provider": false, "kernel": false, "bridge": false}`
- orphans: `[]`
- shared listeners same: `True`  before={8770: 27576, 8779: 39180, 23336: 37500}  after={8770: 27576, 8779: 39180, 23336: 37500}
- shared health after: `{"kernel": 200, "bridge": 200, "hsg": 404}`
- shared changed files: `[]`
- shared_zero_touch: **PASS**

## 五、缺陷 / 残差

- 缺陷：未发现需就地修复的产品缺陷（F1–F6 全 PASS；F7 未注入 → UNDECIDABLE）。
- **假 idle**：kill_shard 不可扫窗口首个 `/session/status` 返回 503（R-1 fail-closed）=True；滞留 busy 会话事后 state=terminal、status 条目={'type': 'idle'}、fake_idle_suspect=False。
- **双订阅 (H42)**：bridge 重启后单客户端对核 ESTABLISHED=4，重启前=3，kill 后=0；未翻倍（no_double=True）。
- **孤儿**：cleanup.orphans=[]；ports_after_clear={"provider": false, "kernel": false, "bridge": false}；旧 shard PID 已消失=True。（注：shared 核 37500 的 shard-1 属共享栈，已识别且零触碰。）

残差 / 观察（非阻断，未改产品代码）：

- OBS-LF-1 **SSE 陈旧客户端回收有界但非即时**：由 ~15s reaper 窗口回收；round1 reclaim=13.2s、round2 reclaim=15.3s；期间 `sseClientBusy` 可 >0，但无逐轮增长（无泄漏）。
- OBS-LF-2 **/healthz ready 存在有界 stale-ready 窗口**：`ready` 取自 `pool.alive_shards()`（不主动 refresh），shard 死亡需经 status/discovery 路径 `mark_dead` 才转为 not-ready；本 run F1 由 `/session/status` 触发检测。设计级，未改。
- OBS-LF-2b 被 kill shard 上的 busy 会话恢复为 `terminal`，但 `/session/status` 对其返回 `idle`（status 仅 busy/idle 二态，terminal 非 busy）；不构成 busy 漏报，仅语义提示。
- OBS-LF-3 **隔离装置陷阱**：隔离桥必须同时设 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL`，否则回落默认 23336；本 run 已设 prokaryon（bridge 日志 base 指向隔离核）。
- OBS-LF-4 **bridge `/healthz` body 为 `{"data":{...}}` 包裹**：桥计数器在 `data.bridgeCounters`；工具解析需解包（本 harness 已处理）。
- OBS-LF-5 **aux guardian 为隔离泛化实例**：使用真实 `u0_aux_guardian.AuxGuardian` 类 + 隔离路径 + 合成 sleeper ward（非真实 HSG/CUI ward）；未启动真实 HSG/CUI 以免与其共享 8779 锁/sidecar 冲突。respawn/backoff/`restart_exhausted` 为真实代码路径。
- F7 磁盘慢未注入：无安全隔离级 IO 减速点，未改产品写路径。

## 六、复算命令

```powershell
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\longrun_soak\wave1\L-F\faults.py" --run-id <new_id>
```

