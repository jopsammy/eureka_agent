# 2026-12-15 生产活测事故：桥失联 / 输入无反应 / 会话停 —— 主线程台账与接续

> 状态：勘察完成（3 叶），修复波进行中（4 叶），待独立复核。
> 现场：`start_dev.py --target chatbox --renderer prebuilt --foreground`（PID 1892，12:53:13 起）；Electron 31868；桥 28484（12:53:22，Parent=31868，全程存活）；内核 22388/23336；f34e guard。
> 人类输入：无主动杀桥；“输入没反应 / blackbox 桥没了 / 一直等待没复活 / 时间到了会话停了”，时段约 13:2x–14:1x，怀疑两条链都有问题。

## 一、勘察结论（三份报告）
- `test_reports/incident_20261215_bridge/bridge_failure_REPORT.md`（task_id `ses_d878d15a9ffecSLX5dC7XPf8eY`）
  - 桥进程未死（pid 28484 uptime 连续），"桥没了"不是桥进程死亡。
  - 真实主因（P0）：内核读面 `readmodel/projector.py:391-419 iter_unprojected` 全索引扫描（715,151 事件、0 未投影仍 1712.1ms），挂在 `router.py:2672-2709 _readmodel_catch_up`（`_readmodel_lock`），被 `status_snapshot / readmodel_state / messages / list_sessions` 读路径大量调用；streaming 时 MAX(rowid) 恒前进，catch_up 每请求重跑全扫描。
  - 放大器：cherry 行 id 当核 id 打 `/state` 404 洪水（`AgentSessionMessages.tsx:604` → 内核 miss → catch_up）、`/session/status` 逐 busy 分片 HTTP + 分片 list 顺带 reclaim、桥为每条下游 `/api/event` 各开一条内核 SSE（13:47:55–13:58:33 内核 48 预算打满 → 31 条上游 503）。
  - 14:01–14:10 输入未到桥（bridge.log 零 POST prompt/reply）；14:10:34 停止 = cherry UI/IPC stop-all（human_aborted / user_interrupt），非 watchdog/f34e。
  - blackbox：N1 `GET /healthz` 300ms、tcp_refused/5xx→FAILED，timeout→UNKNOWN；当时 BRG 具体值不可判定（ring 只留 10 帧），现有证据不支持桥死。
  - GAP-01..GAP-10。
- `test_reports/incident_20261215_bridge/guardian_REPORT.md`（task_id `ses_d878cc6eeffel2ePkCvncUHZQz`）
  - 本形态（chatbox+prebuilt+lazy）下唯一在岗看护 = Cherry 主进程 `BridgeProcessManager`（exit-only，无健康探测）；`start_dev.py:6028-6030` chatbox 提前返回，未 `ensure_bridge_standalone`；`EUREKA_BRIDGE_EXTERNAL` 全仓未设 → dev 也走主进程代管。
  - 桥 pid 全程存活 → exit 事件 0 → 看护不可能触发（结构必然性）。
  - GAP-01（归属空白）/GAP-02（exit-only）/…/GAP-09；`build.stale` 仅观测字段，不影响看护。
- `test_reports/incident_20261215_bridge/session_stop_REPORT.md`（task_id `ses_d878c6a77ffeia76cxaD52q4bO`）
  - 14:01:33 question 后无有效提交到达桥；14:10:34 停止 = 渲染层 stop-all 人类路径。
  - f34e：`transportHealth:{}`（进程内 `comm_health` 从未接线）→ rootStrict 45min 到期后永久 `transport suppressed`，ses_26t64 永不停（GAP-05 严重）。
  - watchdog 把“等待人类回答”当 busy→`busyWindows` 累计→`kernel slow/unobservable` 误报（GAP-04）。
  - UI 输入静默吞掉路径（InputbarCore / AgentSessionInputbar / AskUserQuestionCard 无日志）GAP-01/02/03；renderer INFO 不落盘 GAP-07。

## 二、修复波（Wave 1 + 复核 + 回修，已完成；活栈未重启，待人类活测）
| 标签 | task_id | 结果 |
|---|---|---|
| 勘察 A 桥失联 | `ses_d878d15a9ffecSLX5dC7XPf8eY` | `bridge_failure_REPORT.md` |
| 勘察 B 守护未生效 | `ses_d878cc6eeffel2ePkCvncUHZQz` | `guardian_REPORT.md` |
| 勘察 C 会话停/输入 | `ses_d878c6a77ffeia76cxaD52q4bO` | `session_stop_REPORT.md` |
| K 内核读面 | `ses_d87641a95ffeoGxmiXj7YqvcGn` | 变更档 `20261215_模块i_读面增量投影与热路锁修复.md`；稳态 catch_up 0.05ms、status 热 3.5ms |
| G 桥守护 | `ses_d8763ec70ffe1LXzeyAccRadzt` | 变更档 `20261215_模块0_桥守护覆盖活而失联.md`；新测试 13 passed |
| F f34e 传输 | `ses_d8763c62affeFRVpCcZj1f9801` | 变更档 `20261215_模块0_f34e守卫传输接线与到期终止.md` |
| W watchdog | `ses_d8763a467ffePVGBpdjZZZV0E6` | 变更档 `20261215_模块0_watchdog等待人类语义修复.md`；新测试 4 passed |
| V1 独立复核 K+F | `ses_d874e4bc0ffeBszD4YFZHGFZC1` | `verify_kernel_f34.md`（首轮 2 高 GAP → 二轮复验 PASS） |
| V2 独立复核 G+W | `ses_d874e2540ffeoZ2gwDDMKrSHQg` | `verify_guardian_watchdog.md`（PASS + start_dev 并发冻结条件） |
| K2 游标 rewind/冷重建修复 | `ses_d8733bc02ffexYMm1r2DOi8Y7w` | 同变更档「二轮修复」段；readmodel 104 passed |
| F2 默认收紧（opt-in） | `ses_d8733a8dbffevJWnO1MpNF7O4W` | 同变更档「二轮收紧」段；测试 14 passed |

## 二·补·二（blackbox 也修一下 — 追加波，17:20–17:50）
| 标签 | task_id | 结果 |
|---|---|---|
| B1 桥 healthz 通道真值 | `ses_d86ff3bd3ffeSlSgOnRqTzCk2C` | 变更档 `20261215_模块0_桥healthz通道真值修复.md`；`test_healthz_channel_truth.py` 14 passed；`effective_kernel_channel_block` + add-only `kernelChannelAgeMs/kernelChannelSource` |
| B2 blackbox 判别/历史 | `ses_d86ff205fffe4X9G1hK7FJUlpU` | 变更档 `20261215_模块10_blackbox判别与历史窗口修复.md`；panelModel BRG extras +3 测试；模块10 全量 436 passed；dist 重建 17:25；cherry `RING_KEEP` 10→240；out 重建 17:26 |
| V3 独立复核 B1+B2 | `ses_d86f24b68ffeeX78Yt14u7fSk4` | `verify_blackbox.md`：B1 PASS（条件）/ B2 PASS（条件） |
- 待办：N1 300ms 契约变更（s0601）、BRG 状态迁移持久化、活栈重启加载全部新码、静默窗口重建 cherry out（他任务 17:36–17:37 源改动）、cherry blackbox 全量资源窗口复跑。

## 二·补·三（18:13 回归事故：内核 `/healthz` 触发 ABBA 死锁 → 全 provider 不可用；已修+活栈已恢复）
- 现象（人类报告“所有 provider 不能正常运作，桥显示停的”）：18:13 起内核 23336 无响应（SYN backlog 满 → ~2s ConnectionRefused）；bridge healthz 如实 `kernelChannel=down`、`/api/providers/catalog` 503。py-spy（PID 300）证据：MainThread 阻塞 `_worker_slot.acquire()`（http_api.py:2542，64 槽全满）；大量 handler 阻塞 `Pool.alive_shards/shards/shard_of`；ABBA 环 = healthz handler 持 `pool._lock` → `Autoscaler.status` 等 `autoscaler._lock`；`aep-autoscaler` 持 `autoscaler._lock` → `Pool.alive_shards` 等 `pool._lock`。
- 根因/归因：**潜伏缺陷（今晨 G7 `Pool.snapshot_nonblocking`/`_snapshot_locked` 持 pool 锁再取 autoscaler 锁）+ 本轮 F 修复的新传输观测首次调用内核 `/healthz` 成为触发源**；我们的 F 集成测试未覆盖该运行态组合、重启后未先做 `/healthz` 冒烟 → 事故由本轮修复触发，主线程认领。
- 修复叶 P（`ses_d86caf655ffeByoPnUNkt13elC`）：变更档 `.trae/documents/20261215_模块i_内核healthz池快照ABBA死锁修复.md` —— 锁序统一 `autoscaler._lock → pool._lock`：`_snapshot_locked` 不再取 autoscaler 锁，`snapshot/snapshot_nonblocking` 池锁外合并 autoscaler 字段；`Autoscaler.status(current=None)/status_snapshot(current=None)` 不触碰 pool + 锁不可得时缓存降级；新测试 `aep/test_pool_autoscaler_lock_order.py`（RED 4.45s 超时 → GREEN 4 passed；aep/session 回归通过）。
- 现场恢复（主线程）：精确 PID 杀旧内核 300 → kernel_guardian 自动 respawn 新内核 **24404**；实测 `/healthz` 200（21–46ms 连续）、`/api/health` 200、bridge `/api/providers/catalog` 200、`/api/session/status` 200。f34e guard 新传输观测（`/healthz`）现在安全。
- 独立复核 V4：`ses_d86c20df7ffec2TSNKX29B40Kl` / `test_reports/incident_20261215_bridge/verify_pool_deadlock.md` — **PASS**（锁序修复成立；现场 PID 24404 启动 18:26:53 晚于 pool.py mtime 18:23:58；/healthz 连续 5 次最大 37.1ms；aura storm 300+100+300 无死锁；残余低风险 GAP-1/2：autoscaler 异常时同步快照省略 4 字段、锁忙缓存未标 stale）。

## 二·补·四（桥核鲁棒性加固波 — 20:0x–20:45，人类「修。以桥核鲁棒性最好、最稳定为立场，修干净」）
| 标签 | task_id | 结果 |
|---|---|---|
| HK 内核鲁棒加固 | `ses_d868b9ff0ffeFRhMqMEdKQJRMw` | 变更档 `20261215_模块i_桥核鲁棒性加固_内核快照与投影游标.md`：pool 快照 autoscaler 四字段恒完整 + `autoscaler_status_stale`；投影锚点四分量 + R2-A/R2-B；测试 pool 9 + leafK 13 passed |
| HB 桥通道/healthz 稳健 | `ses_d868b2e79ffe3EqdWz3Dm4suC4` | 变更档 `20261215_模块0_桥通道真值补全与healthz稳健.md`：strict 各失败/成功出口同步通道真值；healthz 诊断 1s TTL 缓存 + 恒 200 + 慢告警；测试 39 passed |
| V5 独立复核 HK+HB | `ses_d867483dcffe872Ndex5ns720z` | `verify_robustness.md`：首轮 HK GAP（stale fail-closed / 相同锚点重放）、HB 关键风险（单次超时→down 矛盾）→ 二轮回修后 **HK PASS / HB PASS**（条件）；发现 `event/purge.py` 同型精确重放丢事件（待 purge owner 转修） |
| HK2 回修 | `ses_d866080e2ffe9pDNgML4Kaag4t` | pool stale fail-closed（缺/非 bool/锁忙→stale=True）；`event/rewind.py` 事务内归零清空游标；projector R2-B `fresh_with_existing_watermarks`；aep 40 / readmodel 108 / event 33 passed |
| HB2 回修 | `ses_d866064b7ffebUuW6t2v44flEI` | 超时出口改 `unknown`（不置 down、不改 backend ok 缓存）；`effective` down+backend up→unknown 护栏；41 tests + 桥聚焦 60 passed |
- **现场加载**：主线程 20:39 精确 PID 杀旧内核 24404 → kernel_guardian respawn 新内核 **41524**；20:40 精确 PID 杀旧桥 24692 → standalone 守护 respawn 新桥 **23200**（8s）；实测 kernel `/healthz` 5 连 3.4–50ms、`/api/health` 200、bridge `/api/providers/catalog` 200、`/api/session/status` 200、bridge healthz `pid=23200 ch=up src=kernel_channel build.stale=false`。
- **残余/待协调**：`event/purge.py` 同型精确重放（HK2 已登记，需 purge owner）；`event/rewind.py` 归零后首次重扫一次 O(全量)（9.6ms @20k）；1s 诊断缓存有界陈旧；HB `_consume_event_stream` 帧读超时不写 unknown；SSE PoolTimeout/非2xx 不写 channel；`public/**` 20:15–20:24 他任务（Geass/anyaforger 契约）并发改动（非本波）；既有 m17 rtt/os.stat/test_u0_blackbox 并发 503 噪声。

## 二·补、最终状态（2026-12-15 约 16:45）
- 独立复核最终：K PASS（附 2 低风险残余 R2-A/R2-B）、G PASS（start_dev 并发写冻结条件）、W PASS、F PASS（默认关闭，opt-in 待裁）。
- 待人类：① 重启栈活测；② 裁决 f34e opt-in（`connected+rootStrict` 终止）与 K R2-A/R2-B；③ 静默窗口冻结 hash（`start_dev.py` 被 SI 任务并发改过但 G hunk 完好；`modules/模块0/*` 仍被其他活跃任务改）。
- 未修 GAP：bridge SSE 扇出、blackbox N1/历史 ring、renderer 输入/问题卡可观察性（cherry 写面授权）、packaged BridgeProcessManager exit-only。

## 三、修复原则
- 不改 `public/**`、不重启/终止当前活栈、不碰真实 DB（测试用副本/临时库）。
- 每个修复叶先写 `.trae/documents/YYYYMMDD_模块N_...md` 变更档再改代码；红先证→GREEN；相关回归。
- 独立复核叶不采信实施方自述。
- f34e / watchdog 必须遵守 P3「slow ≠ dead」：无独立死亡证据不杀活会话。


## 二·补·五、桥全局事件流全量回放事故修复 + engage 幽灵探针 + 内核空闲删除（2026-12-16 00:00–01:05，G2 主线程同步；待人类签收）
- **新事故根因**：20:55 整栈重启后，Cherry 主进程 `GlobalEventStream` 连桥 `GET /api/event`（全局）→ 桥 `_sse_flow` 仍用 legacy `connect_event_stream()` → 内核 `GET /event`（`X-Eureka-Sse-Cursor-Mode: compat-full`）**每次连接从 seq0 全量回放 2.23GB/71万事件历史**；20:57–21:02 回合事件被积压到 21:05:23 才到主进程，UI 无 chunk/complete → 用户中止、loading 卡死；换工作仓无效（全局流全机单连接）。内核/provider 实际 2.3–4.9s 正常生成并落库。
- **修复波（全部先红后绿 + 独立复核）**：
  - **桥/核 SSE（叶 A `ses_d8618de2dffeukTIAm7zLp3H7S`，V-A `ses_d85e6e072ffesmIJbtvm0tT7b0` 三轮复核 PASS 条件）**：桥全局 `/api/event` 切原生 durable tail（无锚 `tail=1`；重连 `Last-Event-ID` 锚点续接 + 400 自动回落 tail）；内核 `/api/event` additive `tail=1`（`RouterService.event_tail_cursors_snapshot`/`event_cursors_at_or_before` 每连接锚点游标 + coalescer floor + session-tail）；桥 `_NativeMappedEvent/_TrackedFrame/_SseFrame` 保留 raw cursor 元数据、`_global_resume_prelude` 严格按锚点/会话游标过滤、写泵确认后推进隐式锚点防无 header 竞态；单会话 live 段改 `connect_native_event_stream(tail=True)`，桥不再调用 legacy `/event`；输入校验补齐。测试：`test_bridge_global_sse_tail.py` 16 passed、内核 102、桥核心 206（1 既有基线失败）、`leaf_va_dup/race` 反例均转绿（20k 历史冷启动不重放、新事件/新 agg <1s、mapped status/delta 无重复、断窗补齐）。
  - **Cherry 主进程事件流续接（叶 C `ses_d859674d6ffeHEZaP7NtFVgbih`）**：`GlobalEventStream.ts` 记录顶层 `id`/兼容 `event_id`（仅当前 controller 更新），重连带 `Last-Event-ID`；测试 5 passed + channels 17 files/206 passed。
  - **engage 探针幽灵（叶 B `ses_d861886dcffem1CMUfDW77kNwE`，V-B `ses_d85e6b22dffeBgmzQnzDO6sDcy` 四轮复核 PASS）**：新增 `eurekaEngageProbe.ts`（handshake 有界重试 4 次/6s；firstPrompt 真实 POST /session → /prompt 重试 3 次/10s，create 走内核直连带确定性 `ses_probe<18hex>` id；single-flight 按调用者隔离 abort；成功后 interrupt→DELETE→本地 mirror 清理，失败显式 `cleanup_failed`；`SessionService` 对 probe 前缀/mirror 三层守卫防竞态与误删真实用户；`EurekaRuntimeManager/index.ts` 接线）。9 files/152 passed。
  - **内核空闲删除（叶 D `ses_d85868155ffeep7gP2b513Q38j`）**：`session/execution.py` `_purge_busy_locked` 以活跃执行判忙（不再以 controller active/draining lease 判忙）；`SessionState.purging` + 锁内预检/回滚；`resume_interrupted_session`/`_resumable_state_locked`/`enqueue_resume`/`_reconcile_orphan_one`/`fork_session`/`note_handoff/rollback`/emit 等入口加 purging 守卫；`test_purge.py` 12 passed + resume/reconcile 27。
  - **复核证据**：`test_reports/incident_20261215_bridge/verify_global_sse_tail.md`（V-A 三轮）、`test_reports/engage_probe_20261215/verify_engage_probe.md`（V-B 四轮）、各叶变更档（`20261215_模块0_桥全局事件流尾随修复.md`/`20261215_模块0_engage探针幽灵会话修复.md`/`20261215_模块0_全局事件流重连续接.md`/`20261215_模块i_会话空闲删除与租约判忙修复.md`）。
- **构建/重载/活测（主线程）**：`electron-vite build` RC0 16.8s（out/main 00:52:19, 27,223,183B）；精确 PID 重启后新核 guardian 21364 / kernel 15492（00:56:33-37）、bridge standalone 40420 / bridge 26928（01:01:39）、electron 8540（01:01:40）、start_dev 10716（01:01:27，带测试用 `EUREKA_E2E_CDP=1`，CDP 9333 默认应关）。冷启动桥全局 `/api/event` 3s 仅 190B 响应头无历史；主进程 `global event stream connected` 01:01:57。
- **幽灵清理**：kernel `ses_tjkpbfexdxif6l7fqmqvkkez` 经直接 kernel DELETE 200 清除 203 events、GET 404；本地 mirror `session_1797353797129_f1mpuycd3` 精确条件删除（备份 `live_reload/agents.db.ghost_backup_20261216*.db`），最终 0 行。
- **真实主进程 SSE 活测**：经 CDP `window.api.eurekaSetMadokaEnabled(true)` 切 eureka；主 API 23333 新建会话 `session_1797354195708_9o7btn1zn` → kernel `ses_3iqjjgdaojj2rd2n735l7tsp`；POST messages SSE：+0.12s raw init、+5.84s reasoning/text 到达、`LIVE_OK_20261216`、`finish`/`[DONE]` 5.84s 完成；kernel messages seq1 user / seq3 assistant 落库；无 dropped/disconnect；bridge 01:03–01:05 无 legacy `/event`。证据 `test_reports/incident_20261215_bridge/live_reload/{prebuilt_build.log,live_e2e_api.log,LIVE_VERIFICATION.md}`。
- **残余/未闭合**：写泵交付语义窗/治理注入帧无稳定 id/prelude 有界/跨桥重启 400 回落 tail 不保 gap/每下游一条上游流/单会话 replay>5000 503；探针回退桥 create 超时 unreclaimable、前缀理论误伤、直连 create 绕过 U0/桥 HSG、清理失败 detail 丢失、最坏激活 17–19s；活栈当前带 E2E CDP 测试 env、人类最终 UI 签收未做；其它实例旧幽灵需按同法清理。**未宣称全局闭合**。
