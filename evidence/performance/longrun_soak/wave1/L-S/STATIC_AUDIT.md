# L-S 静态泄漏/风险审计（Wave 1a）

- 审计叶：L-S（静态泄漏审计，只读）
- 角色：叶（末级）；本文件为叶内闭合产物，不宣称全局闭合
- 生成日期：2026-12-05
- 范围：Prokaryon(session/readmodel/event/aep)、模块0 核适配层、cherry 主进程、模块8/10/12 前端
- 风险类别：**R**=无界容器/内存增长 · **P**=定时器/监听器/进程 spawn · **S**=线程/异步任务生命周期 · **C**=连接/句柄 · **D**=文件追加/轮转 · **X**=重试/退避/水印/时序
- 证据级别：**证据**=代码结构已可直接判定（静态可复算）；**可疑**=结构上存在风险但需探针/运行期确认（未验证清理路径或外部语义）

> **归属叶映射（本叶假设口径，中层可按实际分工重映射）**：
> `L-B`=后端核执行/事件/读模型/AEP(Python) · `L-P`=桥/守护/进程与线程(模块0 Python) · `L-A`=磁盘追加/轮转/归档/句柄 · `L-F`=前端(cherry 主进程+模块8/10/12) · `L-R`=重试/退避/租约/水印/时序

> **重要残差**：任务要求「结合 H1–H42」，但本轮 prompt **未下发生 H1–H42 原文**。因此「新增假设」以**通用风险原型（无界容器/定时器/线程/句柄/追加/重试）之外、本审计实证发现的具体点**为判据，标 `N*`（见 §三）。中层拿到 H1–H42 原文后需做一次去重对账；本表本身不改任何业务代码。

---

## 一、Finding 总表（38 条）

| ID | 模块 | file:line | 类别 | 证据级别 | 可能性 | 机理（一句话） | 建议探针 | 归属叶 | 新增 |
|----|------|-----------|------|----------|--------|----------------|----------|--------|------|
| F01 | Prokaryon/session | `session/builtin_tools.py:1876`（添加）/`:1863`（仅父 halt 时整批 pop） | R | 证据 | 高 | `_INFLIGHT_CHILDREN[parent_sid]` 只在父会话 halt 时 `pop`，正常完成的 async child 的 `child_sid` 永不单独移除 → 长寿命父会话反复 spawn 子代理时集合无界增长；`_INFLIGHT_WATCHERS` 同理 | 单父会话异步 task 连续 spawn N 个短子会话（子正常终止），观测 `len(builtin_tools._INFLIGHT_CHILDREN[parent_sid])` 是否随 N 单调增长、且父未 halt 时不回落 | L-B | N1 |
| F02 | Prokaryon/session | `session/execution.py:1643`（写入）；全文件无 `sess.prompts.pop` | R | 证据 | 高 | 每次 user 消息写入 `sess.prompts[message_id]`，无删除路径 → 单长会话内随消息数无界增长（含每消息 fingerprint+result 副本） | 单会话连续 N 轮 user prompt，采样 `len(sess.prompts)` 与进程 RSS 是否随 N 线性增长 | L-B | N2 |
| F03 | Prokaryon/session | `session/execution.py:1792`（append）/`:981`、`:3728`（rebuild 全量重投影） | R | 证据 | 高 | `sess.messages` 保存整段消息历史；仅在整会话被 `_sessions` LRU 淘汰（max_sessions）时释放 → 单热会话连续长跑内存随历史单调增长；rebuild 时一次性把事件投影为节点列表 | 单会话持续 N 轮后读取 `len(sess.messages)` + RSS；对比 max_sessions 未触发时是否回落 | L-B | N3 |
| F04 | Prokaryon/aep | `aep/controller.py:159`、`:245`（append）；`:111`（定义） | R | 证据 | 中高 | `_released_tokens[session_id]` 每次 release/handoff 追加 token，从不裁剪 → 长会话频繁 release 时无界增长 | 对同一 session 反复 acquire/release N 次，采样 `len(controller._released_tokens[sid])` | L-B | N4 |
| F05 | Prokaryon/aep | `aep/controller.py:257`（写入）；`:110`（定义） | R | 证据 | 中 | `_migrations[(session,from,to,token)]` 每次 handoff 写入，无裁剪 → 跨分片迁移频繁时无界增长 | 反复 handoff 不同 token，采样 `len(controller._migrations)` | L-B | N5 |
| F06 | Prokaryon/aep | `aep/pool.py:1092`（append）；无 trim | R | 证据 | 中 | `_scale_events` 每次扩缩容 append，未见 splice/上限（仅 `scale_events_total` 读 len）→ 自动扩缩容长跑下无界增长 | 触发自动扩缩容 N 次（模拟负载波动），采样 `len(pool._scale_events)` | L-B | N6 |
| F07 | 模块0/桥 | `u0_http_bridge.py:4522`（`_message_cache`）/`:4549`（get 命中过期只返回 None，不删键）/`:4581`（put） | R | 证据 | 高 | message TTL 缓存按 `session_id` 建键，过期只判失效不删键 → 桥进程存续期内不同 session 数越多，dict 键越多，永不回收 | 连续访问 M 个不同 session（各自≤TTL 后失效），采样 `len(u0_http_bridge._message_cache)` 是否随 M 增长 | L-P | N7 |
| F08 | 模块0/桥 | `u0_http_bridge.py:4353`/`:4387`（`_touch_rate_state`）/`:4348`+`:4373`（`_touch_post_last`） | R | 证据 | 中低 | 节流窗 deque 的 `unit_id` 键与 `_touch_post_last[uid]` 从不删除 → 不同 unitId 累积时无界（unitId 基数通常小，故中低） | 上报 N 个不同 unitId 的 touch，采样两 dict 的键数 | L-P | N8 |
| F09 | 模块0/桥 | `u0_http_bridge.py:3786`（defaultdict）/`:9638`（仅订阅时 pop） | R | 证据 | 中低 | 治理待投队列按 session 建键，仅当该 session 有订阅者被消费时 pop；若会话发治理事件却从不订阅 → 键常驻 | 对 N 个 session 各注入治理事件但不订阅，采样 `len(_pending_governance_events)` | L-P | N9 |
| F10 | 模块0/b7 | `b7_readmodel.py:794`（`list(iter_ledger_records(...))`）/`:1205` 同类 | R | 证据 | 中高 | `full_replay` / 相关读取把**整本账本**一次性装进内存做 fold → 账本越大单次内存峰值越高（soak 下账本单调增长） | 构造递增规模 events.jsonl，测 full_replay 的 RSS 峰值随文件行数增长斜率 | L-A | N10 |
| F11 | 模块0/b7 | `b7_worker.py:271`（`_INTEGRITY_CACHE`）/`:299`-`:310` | R | 可疑 | 低 | 按 `ledger_path` 缓存完整性结果，键随不同账本路径累积（正常单账本，低风险）；仅缓存最新一次，不按路径淘汰 | 用 M 个不同 ledger_path 调 `_integrity_gate`，采样 cache 键数 | L-P | N11 |
| F12 | 模块0/b7 | `b7_worker.py:156`-`:159`（`_DryRunLedger.events.append`） | R | 可疑 | 低 | dry-run 账本在内存收集全部事件；若 worker 以长驻 `--run` 模式跑，事件无界（一次性 `--once` 无害） | 以 `--run` 长驻模式注入大量事件，采样 `_DryRunLedger.events` 长度 | L-P | N12 |
| F13 | 模块12 | `模块12_集群树可视化/src/domain/forest.ts:324`、`:332`（`this.audit.push`） | R | 证据 | 中 | SubagentTree 的 control/observe 审计条目只 push 不裁剪 → 长寿命树对象每控制/查阅一次增长一条 | 反复 assertCanControl/Observe N 次，采样 `auditLog().length` | L-F | N13 |
| F14 | 模块10 | `模块10_黑盒真相感知/src/collector/orchestrator.ts:1958`（`lastKnownState.set`） | R | 可疑 | 低 | 按 `coordinator:<id>` 记录最后状态，键随会话累积；未见清理（ring 均有界，此处非 ring） | 注入 M 个不同 session 的状态转移，采样 `lastKnownState.size` | L-F | N14 |
| F15 | 模块8 | `模块8_IDE协同面/src/idePanelStore.ts:722`（`sessionsFirst.set`） | R | 可疑 | 低 | 每新 session_id 记录首见时间，键无淘汰（trace/terminal 去重集已按上限裁剪，此 Map 未） | 批量灌入 M 个新 session 事件，采样 `sessionsFirst.size` | L-F | N15 |
| F16 | cherry/主进程 | `src/main/services/blackbox/index.ts:434`（`setInterval(...)` 无句柄、无 clear） | P | 证据 | 中 | `startBlackboxRing` 的 30s 定时器句柄未保存、无 clearInterval；若被重复调用（重 init/热载/测试多实例）→ 多个 ring 写者并存 | 连续调用 `startBlackboxRing` 两次，观测写入频率是否翻倍 / interval 句柄数 | L-F | N16 |
| F17 | cherry/主进程 | `.../agents/services/EurekaAgentService.ts:9779`（heal）/`:10142`（backfill poll）；变量 `:9176`、`:9858` | P | 可疑 | 中 | 两处模块级 `setInterval` 各自有 stop，但 set 处无「已在跑则跳过」的幂等闸 → 若 start* 被二次调用而中间未 stop，叠加多定时器 | 连续两次调用 startKernelMirrorRegistration/startDelegationPresentationBackfill（不 stop），统计 active interval 数 | L-F | N17 |
| F18 | Prokaryon/session | `session/execution.py:2056`（lease 心跳）、`:2125`（safety 看护）、`:1848`（turn worker）、`:3307`（reap） | S | 证据 | 中 | 每次 turn 生成 lease/safety 线程，interrupt 时再 spawn `reap-` 线程（daemon，靠 stop Event 收束）；高并发/频繁打断时线程创建密集、旧 worker 退出前短暂并存（无 join 上限控制） | 高频 prompt+interrupt 循环 N 次，观测 `threading.active_count()` 峰值与回落、`reap-*` 线程残留 | L-B | N18 |
| F19 | Prokaryon/session | `session/model_runner.py:762`（stream reader 线程）、`:591`（cancel watchdog） | S | 可疑 | 中 | 每次流式调用起 reader 守护线程，主循环 break 后依赖 `response.close()`+daemon 收束；未见 join。高并发流下线程数≈并发流数 | 并发 N 路流式调用，采样 active thread 峰值与结束后回落 | L-B | N19 |
| F20 | 模块0/CUI | `u0_cui_producer.py:370`、`:428`（`while True` 读循环） | S | 可疑 | 中低 | 两处阻塞读循环未在片段内见到统一 stop/超时出口（需确认外层 daemon/stop） | 启停 producer 后观测线程是否退出、连接是否关闭 | L-P | N20 |
| F21 | Prokaryon/session | `session/router.py:1321`（`self._status_sig_conn` 缓存只读连接）；`:1332` 打开 | C | 证据 | 低 | `_status_ledger_signature` 缓存一个只读 sqlite 连接，仅 db_path 变更时替换，shutdown 未见 close → 进程重建/多实例切换可能留句柄（单连接，低） | router 反复切换 db_path / shutdown 场景，统计 sqlite 句柄数 | L-B | N21 |
| F22 | Prokaryon/event | `event/terminal_txn.py:868`（`sqlite3.connect`） | C | 可疑 | 中低 | txn 存储层 connect 是否在 `close()`/`finally` 成对关闭需确认（同类 `store.py:377` 有 close） | 反复创建/销毁 txn 实例，观测句柄计数是否回落 | L-B | N22 |
| F23 | Prokaryon/session | `session/builtin_tools.py:2858`（`_SEARCH_LAST_PROC` 全局 Popen）、`:2866` spawn | C | 可疑 | 中低 | 搜索子进程用单全局 Popen；超时/异常路径若不 terminate+关闭三管道（stdin/stdout/stderr=PIPE）→ 句柄泄漏 | 连续触发多次搜索超时，观测子进程残留与管道句柄数 | L-B | N23 |
| F24 | Prokaryon/event | `event/store.py:16`-`:17`（append-only 声明）、`:371`（WAL） | D | 证据 | 高 | 热事件表 `event` 设计上无 delete/purge，只有 INSERT/SELECT → 热库文件随会话无界增长；轮转依赖 cold 层（cold/rotate.py、service._check_archive_quota）是否接线到运行路径 | 长跑写事件 N 条，测 `event` 表行数/热库文件大小；核验 cold 轮转是否在该栈实际启动 | L-A | N24 |
| F25 | 模块0/b7 | `b7_protocol.py:343`（`append_jsonl`）、`:676`（outbox 追加）；仅 `:845` trips 走轮转 | D | 可疑 | 中 | `outbox.jsonl` 追加未见轮转（trips 已接 `u0_log_rotation`）；若消费侧 `write_jsonl_atomic` 不重写压缩，则文件无界 | 持续产生 outbox 记录，观测 outbox.jsonl 大小是否随生产单调增长 | L-P | N25 |
| F26 | 模块1/U1 | `模块1_治理事件日志/data/events.jsonl`（append-only，本范围未见轮转实现；被 `b7_worker.py:872` 读取） | D | 可疑 | 中高 | U1 账本为追加型留痕脊梁，长跑无界；与 F24（热库）叠加放大磁盘 | 长跑统计 events.jsonl 大小增长速率；核验是否存在轮转/归档接线 | L-A | N26 |
| F27 | 模块0/桥 | `u0_http_bridge.py:1909`（`restartTimes: deque()`）、`:1942`（append） | R | 可疑 | 低 | 桥内部 restart 时间戳 deque 是否按窗口裁剪需确认（同型 BridgeProcessManager 有窗口裁剪先例） | 触发多次 restart，采样 `state["restartTimes"]` 长度 | L-P | N27 |
| F28 | Prokaryon/event | `event/store.py:371`（`PRAGMA journal_mode=WAL`，未显式 checkpoint 策略） | C/D | 可疑 | 中低 | WAL 依赖 sqlite 默认 autocheckpoint；长驻读者（readmodel 只读连接）+ 写者并存时 `-wal` 可能增长，需确认 checkpoint 配置 | 长跑观测 `event.db-wal` 大小；核对 `wal_autocheckpoint`/手动 checkpoint | L-A | N28 |
| F29 | Prokaryon/aep | `aep/autoscaler.py:463`（`_loop` catch-all `continue`） | X | 可疑 | 中低 | `run_once` 若持续抛错，循环以固定 1s 间隔无退避重试 → 错误风暴/日志放大（无指数退避） | 注入 run_once 连续异常，观测 1min 内重试次数与日志量 | L-R | N29 |
| F30 | Prokaryon/session | `event/port.py:250`（attempts=3 退避上限 0.4s，受控） vs `execution.py` lease `_renew_with_backoff`（TTL/interval 派生） | X | 可疑 | 中低 | 租约续约窗口由 TTL/3 派生；若主循环被长 GC/阻塞拖过 margin，续约抖动可能导致租约瞬断触发 reclaim（时序漂移） | 人为注入事件循环阻塞接近 margin，观测 lease.renew 失败/reclaim 事件 | L-R | N30 |
| F31 | 模块12 | `模块12/src/view/intentGhosts.ts:205`-`:207`（三 Map） | R | 可疑 | 低 | ghosts/timeoutAtMs/intentKeyByChild 三 Map，是否随 ghost 到期删除需确认 | 反复注入 intent ghost 并等待超时，采样三 Map size 是否回落 | L-F | N31 |
| F32 | 模块12 | `模块12/src/domain/isDelta.ts:287`-`:288`（`pending.kinds.push`/`pending.ids.push`） | R | 可疑 | 低 | delta 批处理累积器 push；需确认 flush 后有清空（否则单批无界） | 高频连续 delta 不触发 flush，观测 pending.kinds/ids 长度 | L-F | N32 |
| F33 | 模块8 | `模块8/src/monacoLoader.ts:174`（`l1Timer`）、`:284`（`setTimeout`） | P | 可疑 | 低 | 恢复定时器 l1Timer 是否在成功/重复触发时 clear 需确认（模块级单变量，重复 set 会覆盖句柄） | 连续触发 monaco 恢复路径两次，观测定时器是否叠加 | L-F | N33 |
| F34 | 模块0/治理 | `u0_governance_consumer.py:2933`、`:3087`、`:3291`（线程） | S | 可疑 | 中低 | 治理消费者多处起线程（flusher 等），是否 daemon/可 join/异常自清理需逐点确认 | 长跑治理消费者，观测线程数稳定性与异常退出后是否重建 | L-P | N34 |
| F35 | 模块0/f34 | `f34_hang_guard.py:1451`（`_children.setdefault(parent,[]).append`） | R | 可疑 | 低 | 会话子关系映射随注册会话累积；是否在 session 终态时从父列表移除需确认 | 大量子会话创建+终止，采样 `_children` 总条目数 | L-P | N35 |
| F36 | Prokaryon/event | `event/outbox.py:403`（`while True` 投递循环）、`:533`（退避封顶） | X | 参考(受控) | 低 | 后台 publisher 守护线程 + 指数退避封顶（max_backoff_ms），结构受控；列为探针项以防 max_attempts 到达后的死信堆积 | 制造持续投递失败，观测待投行数是否堆积（死信/重试表增长） | L-R | 参考 |
| F37 | cherry/主进程 | `src/main/services/BridgeProcessManager.ts:305`-`:333`（窗口预算+退避重启） | X | 参考(受控) | 低 | 桥重启有窗口预算与退避，过预算 `exhausted`；列为探针项以防预算窗口/稳定复位参数在长跑下误判 | 反复杀桥，确认到预算后停止且能按稳定复位恢复 | L-R | 参考 |
| F38 | 模块0/桥 | `u0_http_bridge.py:11204`（`_AsyncLogWriter` 日志 writer 线程）、`:11191`（`deque(maxlen=8192)`） | P/D | 参考(受控) | 低 | 异步日志 writer 有界 deque+轮转（drop-oldest 计数），结构受控；列入防误报 | 高频日志下确认 `_dropped` 计数上升而 RSS 稳定、bridge.log 轮转 | L-A | 参考 |

---

## 二、已核验为「受控/有成对清理」（防误报清单，不计入 finding）

| 点 | file:line | 结论 |
|----|-----------|------|
| 会话内存池 | `session/execution.py:886`-`:922` | `_sessions` 受 `max_sessions` 约束，超限按 LRU 批量淘汰到低水位；活跃会话不误淘汰 |
| 模块10 各类 ring | `orchestrator.ts:768`、`:840`、`:931`、`:947`-`:952`、`:969`、`:975` | 事件/回合/状态/claims/spawn 采样均显式上限裁剪（EVENT_BUFFER/TURN_RING/STATE_TRANSITION/CLAIMS/SPAWN） |
| 模块8 批窗定时器 | `idePanelStore.ts:815`-`:817`（`if (this.batchTimer) return`）、`:734`、`:807` | 批定时器幂等不叠加；trace/terminal 去重集按上限淘汰；pending 数组 flush 后重置 |
| 模块12 预终止 overlay | `preTerminationOverlay.ts:47`-`:97` | timers Map 与 entries 按 TTL/clear 成对删除 |
| blackbox runtime 定时器 | `blackbox/runtime.ts:46`（幂等 start）、`:112`-`:118`（stop 全清） | pulse/chain/panel 定时器幂等启动、stop 统一 clear |
| 桥异步日志 & 轮转 | `u0_http_bridge.py:11168`-`11241`；`u0_log_rotation.py` 全文；`kernel_guardian.py:1183` | 有界 deque + 轮转 + archive 配额；stdout/stderr 轮转 |
| outbox 退避 | `event/outbox.py:533`-`:536` | `min(backoff*2**n, max_backoff_ms)` 封顶 |
| f34 SSE 重连 | `f34_hang_guard.py:1106`-`:1144` | 重连带指数退避且 `min(max_backoff_s, ...)` 封顶（默认 5s） |
| 桥 ST1 trace 队列 | `u0_http_bridge.py:193`-`:245` | deque 无 maxlen 但有手工 `_ST1_TRACE_QUEUE_CAP=200000` 上限，满即丢新 |
| aux guardian 重启时间 | `u0_aux_guardian.py:723` | `_restart_times` 按窗口裁剪 |

---

## 三、新增假设登记（N1–N35，相对通用原型的实证细化）

- N1–N28 见总表「新增」列（均为具体 file:line 级的实证/可疑点，非泛化条目）。
- 其中相对「通用无界容器/线程/句柄/追加/重试」**原型之外、需要具体代码路径才能发现**的细化假设（≥10 条）：
  N1（在途 child 仅父 halt 清理）、N2（prompts 无 pop）、N4/N5（AEP released_tokens/migrations 无裁剪）、N7（message_cache 过期不删键）、N10（full_replay 全账本入内存）、N13（Forest.audit 无界）、N16（blackbox ring 定时器无句柄）、N17（EurekaAgentService 模块级 interval 无幂等闸）、N24（热事件表 append-only 设计 vs cold 轮转接线待验）、N25（outbox 仅 trips 轮转）、N28（WAL checkpoint 未显式）、N30（lease margin 时序漂移）。
- **H1–H42 原文未下发**：无法逐条声称「新增于 Hxx」；上列以实证细化点为准，中层拿到 H 原文后需去重。

---

## 四、器械自检（审计动作确实发生）

- 生产文件扫描（排除 `test_*`/`__tests__`）计数（详见 `commands.log`）：
  - Prokaryon：102 个文件，`threading.Thread` 43、`while True` 30、`sqlite3.connect` 18、`lru_cache` 3。
  - 模块0：77 个文件，`threading.Thread` 29、`asyncio.create_task` 3、`while True` 33、`sqlite3.connect` 4、`deque()` 13。
  - cherry 主进程：211 个文件，`setInterval` 30、`setTimeout` 131、`addEventListener` 7、`new Map(` 23、`new Set(` 67。
  - 模块10：29 文件（setInterval 2 / setTimeout 4 / Map 2 / Set 9）。
  - 模块12：62 文件（setInterval 1 / setTimeout 17 / Map 13 / Set 18）。
  - 模块8：36 文件（setInterval 1 / setTimeout 9 / Map 1 / Set 25）。
- 任务描述称「threading.Thread 179 处」——本叶**生产文件**计数为 43(Prokaryon)+29(模块0)+…；179 应含测试/全树，本审计以生产路径为准并如实标注差异。
- 已逐一 read 复核的关键片段：`builtin_tools.py:1840-2180`、`execution.py:485-525/880-960/2030-2160/3270-3390`、`aep/controller.py:100-277`、`aep/autoscaler.py:430-469`、`aep/pool.py:1075-1114`、`event/port.py:245-299`、`event/store.py` 头部、`u0_http_bridge.py:190-309/4350-4410/4518-4592/11165-11244`、`b7_readmodel.py:788-809`、`b7_worker.py:140-169/285-311`、`f34_hang_guard.py:1059-1144`、`provider_runner_pool.py:255-299`、`model_runner.py:745-794`、`u0_parent_watchdog.py` 全文、`u0_log_rotation.py` 全文、`local_model_sidecar.py` 全文、`blackbox/runtime.ts:25-145`、`blackbox/index.ts:425-454`、`EurekaBackendHealthService.ts:200-269`、`BridgeProcessManager.ts:250-344`、`EurekaRuntimeManager.ts:609-890`、`EurekaAgentService.ts:9760-9800/10130-10169`、`preTerminationOverlay.ts:30-99`、`forest.ts:315-344`、`idePanelStore.ts:700-829`、`orchestrator.ts` 多处 ring 上限。
- 未使用运行期服务（不起核/桥/HSG/Cherry），纯静态只读。

---

## 五、残差 / 未闭合项

1. **H1–H42 原文缺失**：无法完成与任务给定 H 集的逐条映射（见 §三）。
2. **可疑项（需探针）**：F11/F12/F14/F15/F17/F19/F20/F22/F23/F25/F26/F27/F28/F29/F30/F31/F32/F33/F34/F35 尚未在运行期确认清理路径；其中 F24/F26/F28（磁盘增长）与 F01/F02/F07（内存增长）为 soak 最高优先级候选。
3. **归属叶映射为本叶假设**（见头部）；中层需按实际 L-B/L-P/L-A/L-F/L-R 分工重映射。
4. 未覆盖：模块1 轮转实现本体、模块5/5p、模块3/6/7 运行期（不在本叶指定文件清单内），如需要属后续 Wave 扩展。
5. 本叶仅静态审计，**未做业务代码修改**，不宣称全局闭合 / 不宣称技术全绿。
