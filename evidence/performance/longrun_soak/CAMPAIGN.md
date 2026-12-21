# Eureka 超长期运行稳定性 / 鲁棒性 / 泄漏 / 性能保持 · 过饱和红队 & soak 战役

- 断面：2026-12-05
- 角色：中层语义层 / group lead（集群根只做全局调度、资源门与最终验收）
- 性质：组级战役契约。**不宣称全局闭合**；最终验收归主线程 / 人类。
- 人类授权：2026-12-05「必须测试……主动优先完成测试」；>5min 单轮 soak 授权 `approval_ref=human-20261205-longrun-soak`。
- 三值口径：已闭合 / 未闭合 / 当前不可判定；判定值 PASS / FAIL / BLOCKED / UNDECIDABLE。

## 0. 组级契约（冻结）

| 项 | 内容 |
|---|---|
| 交付物 | `CAMPAIGN.md`（本文件）、`WAVE1_REPORT.md`、逐叶 run-scoped 证据目录、缺陷变更档、复算探针 |
| 消费者 | 主线程（全局验收）、独立 verifier（复算）、后续 Wave 2 / 修复支线 |
| 验收 | ①每叶有独立证据目录与可复算命令；②泄漏判据用斜率/单调性而非单点；③修复有 RED→GREEN；④隔离实例按自有 PID 精确清理，孤儿=0；⑤共享栈零触碰 |
| 基线 | 共享栈只读（核 23336 pid 37500、桥 8770 pid 38020、HSG 8779 pid 39180、Cherry 38252）；不重启、不杀、不写共享运行期 DB |
| 失败回退 | 叶失败→回到本文件检查点，重派或中层接管；单叶崩溃不影响他叶 |
| 写面 | 只写 `test_reports/longrun_soak/**` 与 `.trae/documents/**`；隔离 DB 一律副本 |
| 资源门 | avail≥6144MB；单进程 RSS>1GB 或 avail 跌破→停手落 partial 上报 |

## 1. 战场范围矩阵（前端→后端，入口→治理）

| 层 | 模块/文件 | 观测对象 |
|---|---|---|
| L1 核 HTTP/SSE | `session/http_api.py`(1425) `router.py`(2347) `execution.py`(3243) `event_port.py`(438) `server.py` | status/list/healthz 延迟、SSE 订阅生命周期、lease/guardian、F34 |
| L2 核投影/事件 | `readmodel/{projector(1237),query(295),readonly}.py` `event/{store,outbox,lease,gateway,port}.py` `cold/*` | `catch_up()` 全扫、outbox 增长、watermark、轮转 |
| L3 核 AEP/执行 | `aep/{pool(1186),shard_worker(144),autoscaler(408),job_object,controller}.py` `provider_runner_pool.py`(327) `model_runner.py`(762) `local_model_sidecar.py`(55) | shard 池、autoscaler thrash、HTTP 连接、线程、上下文增长 |
| L4 桥 | `u0_http_bridge.py`(10071) `u0_bridge_standalone.py`(1337) `u0_kernel_adapter.py`(4654) `u0_capacity_params.py`(120) `b7_{protocol,worker,readmodel,shared_guard}.py` `u0_governance_consumer.py` | worker/conn/SSE 池、`_ReadCoalescer`、B7 锁、healthz、blackbox、HSG signal、reanchor |
| L5 辅助/守护 | `u0_aux_guardian.py` `u0_hsg_standalone.py` `u0_cui_{standalone,producer}.py` `u0_parent_watchdog.py` `guardian_config.py` `f34_eureka_guard*.py` `kernel_guardian.py` `u0_log_rotation.py` | 重启循环、孤儿、日志轮转、data 增长 |
| L6 治理/投影 | U1 `模块1/data/events.jsonl`；U2 状态投影；U3 submission；U5p subagent；GN-004/Geass/Homura child sessions；session mirror；delegation backfill | 事件增长、awaiting_human 堆积、子会话泄漏、投影增长 |
| L7 Cherry 主/渲染 | `EurekaAgentService.ts`(10510) `EurekaRuntimeManager.ts`(1366) `KernelRuntimeProvider.ts`(544) `BridgeProcessManager.ts`(360) `EurekaAuxServices/EurekaBackendHealthService/EurekaModeControlService.ts`；模块8 IDE / 模块10 黑盒 / 模块12 集群树；renderer stores/message list/DOM | 定时器/监听器/AbortController、mirror reconcile、backfill、stop retry、turn convergence、DOM/RSS、listener |
| L8 资源/持久 | 日志、SQLite WAL/checkpoint、DB 大小、outbox/rm_*、FD/句柄、线程、连接、无界 Map/Set/Queue | 单调增长判据 |

## 2. 过饱和红队假设（H1–H42，含种子 H1–H30 + 扩展 H31–H42）

> 每条映射：模块 / 风险 / 可能性 / 对应叶。风险 R=资源泄漏, P=性能退化, S=稳定性/假死, C=正确性/一致性, D=持久面膨胀, X=安全。

| ID | 假设 | 模块 | 风险 | 可能 | 叶 |
|---|---|---|---|---|---|
| H1 | `/session/status` 随会话/消息增长退化 | L1/L2/L4 | P | 高 | L-B,L-P |
| H2 | `catch_up()` 全事件扫描 O(event)，10k/100k/1M 下 status/list/health 退化 | L2 | P | 高 | L-P |
| H3 | 桥 SSE 刷新/断网/重连风暴后 `_active_sse_sinks`/槽/线程不回收 | L4 | R | 高 | L-B,L-F |
| H4 | 核 `/event` 每会话流泄漏：会话终态后订阅/replay/terminal cache 不释放 | L1 | R | 高 | L-B,L-A(核) |
| H5 | `EurekaAgentService` 每回合定时器/监听器/AbortController 不清理 | L7 | R | 高 | Wave2 L-R（Wave1 静态审计 L-S） |
| H6 | B7 多实例 shard.lock 争用、status stale、crash-loop、tick/outbox 增长 | L4/L5 | S/D | 中 | L-A,L-F |
| H7 | AEP shard 崩溃/迁移/autoscaler thrash、job object 孤儿、sessions_active 漂移 | L3 | S/R | 中 | L-F,L-B |
| H8 | provider runner pool / model runner HTTP 连接/线程/会话/缓存不释放 | L3 | R | 中 | L-B,L-P |
| H9 | 桥 worker/conn/SSE 池慢端点、coalescer follower、治理/黑盒长期占用 | L4 | R/S | 高 | L-B,L-F |
| H10 | HSG/CUI 守护重启循环、孤儿、data/cui 增长、parent watchdog 失效 | L5 | S/D | 中 | L-A |
| H11 | F34 guard/time wall 重启、共享锁、15min 窗口、豁免记录增长 | L5/L6 | S/D | 中 | L-A |
| H12 | 渲染层消息列表/DOM/集群树/黑盒/Monaco/xterm 内存增长、listener 泄漏 | L7 | R | 高 | Wave2 L-R |
| H13 | SQLite WAL/checkpoint 增长、读写锁、只读连接、磁盘水位 | L8 | D/S | 高 | L-B,L-P |
| H14 | 日志/证据面 bridge.log/kernel.log/HSG/CUI/B7/events.jsonl/blackbox 无界 | L5/L8 | D | 高 | L-A,L-B |
| H15 | 定时器/重试 reanchor/mirror/backfill/stop retry/turn convergence/probe 退避累积 | L4/L7 | R | 高 | L-S,Wave2 L-R |
| H16 | 子代理/child session spawn/close 泄漏、mirror、B7、submission、cluster tree 节点增长 | L6 | R/D | 中 | L-B |
| H17 | 空闲态 SSE idle poll/heartbeat/轮询 CPU wakeup、长 idle 后恢复失败 | L1/L4 | P/S | 高 | L-B |
| H18 | 故障注入 kill shard/slow provider/SSE 断/DB 锁/桥重启/HSG 杀/磁盘慢 | 全 | S | 高 | L-F |
| H19 | 长对话 100+ 回合上下文增长、prompt assembly、历史消息、渲染内存 | L1/L3/L7 | P/R | 高 | L-B,Wave2 L-R |
| H20 | 多会话并发 N×轮询×子代理×治理，桥/核容量/队列/超时 | L1/L4 | S | 高 | L-B |
| H21 | 同错误高频重试，日志/计数器/内存增长 | 全 | D/R | 中 | L-F,L-A |
| H22 | 跨日 lease/tick/watermark/序号回绕或漂移 | L2/L4 | C | 中 | L-P |
| H23 | FD/句柄/端口/连接单调增长 | 全 | R | 高 | L-B,L-A |
| H24 | SSE replay/outbox 重放/B7 去重集合增长 | L2/L4 | R | 中 | L-B,L-P |
| H25 | submission/awaiting_human 堆积、GN-004 子会话、decision projection 增长 | L6 | D/R | 中 | L-A,L-B |
| H26 | 两隔离实例共享/不共享 B7/HSG/CUI/DB 的行为 | L4/L5 | C/S | 中 | L-A |
| H27 | packaged vs dev 路径静态审计（不执行安装包） | L7 | C | 中 | L-S |
| H28 | 前端长时间后 reload/断线重连/会话恢复/消息回填 | L7 | S | 高 | Wave2 L-R |
| H29 | avail 下降/RSS 超限/F34 降级/provider 失败后的恢复 | 全 | S | 中 | L-F |
| H30 | 本地回环 provider 鉴权/路径穿越/日志泄漏 secret（只读审计） | 全 | X | 低 | L-S |
| **H31** | `threading.Thread`(179 处) 中有线程未 join/daemon 误配，长跑线程单调增长 | L1-L5 | R | 高 | L-S,L-B |
| **H32** | 桥 `_ReadCoalescer` 在慢 follower 下队列/等待表无界增长 | L4 | R | 中 | L-B,L-F |
| **H33** | `asyncio.create_task`(5 处) 未持有引用被 GC 或异常静默吞没 | L1/L4 | S | 中 | L-S |
| **H34** | `local_model_sidecar`/`model_runner` 本地 sidecar 子进程退出后不回收、僵尸累积 | L3 | R/S | 中 | L-B,L-A |
| **H35** | F34 时间墙/豁免在超长会话下计时器漂移或提前触发 | L5 | S | 中 | L-A,L-B |
| **H36** | 桥/db SQLite 只读连接未按时关闭（WAL 被持有不 checkpoint） | L4/L8 | D/R | 中 | L-P |
| **H37** | `event/outbox` 与 `rm_*` 冷热迁移在百万事件后 lag 单调增长 | L2 | P/D | 中 | L-P |
| **H38** | 多会话并行子代理时 delegation backfill 重复/漏登记导致 mirror 漂移 | L6/L7 | C | 中 | L-B,Wave2 L-R |
| **H39** | 桥 healthz/blackbox 探针在长空闲后缓存失效触发同步探核（回归 R-2） | L4 | P/S | 中 | L-B |
| **H40** | 日志轮转在多进程同写同一文件时竞争/丢行/尺寸失控 | L5/L8 | D | 中 | L-A |
| **H41** | 会话终态后 terminal txn / replay 缓存与 event store 行在内存镜像中不释放 | L1/L2 | R | 中 | L-B,L-P |
| **H42** | 桥→核重连（reanchor）在核重启后旧 SSE/连接不清理形成双订阅 | L4 | R/S | 中 | L-F |

## 3. 波次 / 并行 / 资源

- 当前 avail≈13134MB（远高于 6144 门）。
- **Wave 1a（本批并行 3 叶 + 最多 2 后端栈）**：
  - `L-S` 静态泄漏审计（只读，无栈，最轻）
  - `L-B` 后端 soak（隔离 `session/server.py`+`u0_http_bridge.py`，stub provider，自有端口）
  - `L-P` 投影/性能增长（隔离开关核 + DB 副本，注入 10k/100k/1M 事件）
- **Wave 1b（1a 首检查点后并行 2 叶）**：
  - `L-A` 辅助/守护/B7 长跑（HSG/CUI/B7/guardian 独立进程）
  - `L-F` 故障注入（自有隔离栈 + 故障序列）
- **Wave 2（Wave1 报告后）**：`L-R` 前端/渲染层长跑（隔离 dev 全栈 offset，~2.6GB）+ 与修复并行。
- 资源纪律：单叶 spawn 前自检 avail；每叶代码级 watchdog；>5min 记录 `approval_ref=human-20261205-longrun-soak`；单次测试 ≤5min 段 + checkpoint（soak 分段执行，每段 ≤5min，段间落盘续跑）。
- 端口：隔离实例按 `test_reports/instances/OFFSET_REGISTRY.md` 领用/释放；避开 23336/8770/8779/4901，优先选 26xxx/27xxx 空闲段（领用前 bind 实测）。

## 4. 测量 schema（每 5s 采样，run-scoped JSONL）

```
{
  "ts": "ISO8601", "run_id": "...", "phase": "P0|P1|P2|P3",
  "avail_mb": int, "proc": [{"pid":int,"name":str,"rss_mb":float,"threads":int,"handles":int,"cpu_pct":float}],
  "kernel": {"healthz_ms":float,"event_lag":int,"queue":int,"lease":int,"shards":int,"sessions":int},
  "bridge": {"healthz_ms":float,"workerBusy":int,"queueDepth":int,"sse":int,"coalesce":int,"accepted":int,"rejected":int},
  "latency": {"status_ms":float,"list_ms":float,"active_ms":float},
  "db": {"truth_bytes":int,"truth_wal_bytes":int,"cold_bytes":int,"cold_wal_bytes":int},
  "logs": {"bridge_log_bytes":int,"kernel_log_bytes":int,"events_jsonl_bytes":int},
  "sse_conns": int, "b7": {"status":str,"lock_pid":int}, "hsg": "up|down", "cui": "up|down"
}
```

## 5. 验收判据（泄漏/退化）

1. 暖机后（前 2 个采样窗丢弃）RSS 斜率 ≈0 或 <5%/小时；线程 / FD / 句柄不单调增长。
2. DB / WAL 大小不无界增长（WAL 有 checkpoint 回落）。
3. 延迟 p50/p95 不随轮次单调恶化（末窗 p95 ≤ 首窗 p95 × 1.5 视为保持，超出需归因）。
4. 故障后恢复且无孤儿进程/端口残留；共享栈 owner 前后不变。
5. 每叶报结论须附「观测动作确实发生」器械自检（PID/端口/计数/DOM/timeOrigin）。
6. 修复须 RED（反事实失败）→ GREEN（正向通过）两跑成立。

## 6. 修复台账（每缺陷一行，追加）

| # | 模块 | file:line | 根因 | 修复 | 测试(RED→GREEN) | 证据 | 残差 | 回退开关 |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — | — |

## 7. 回退点

- R0：本战役开始前共享栈状态（已记录 pid/端口/修复文件 mtime）。
- R1：每叶首个 checkpoint（未改代码前基线采样）。
- R2：每个修复前的文件快照 + 回退开关。
- R3：Wave 1 报告后的整合基线（供 Wave 2 / verifier）。

## 8. 叶 task_id 台账（逐字回填）

| 叶 | 角色 | task_id | 状态 | 证据目录 |
|---|---|---|---|---|
| L-S | 叶 | `ses_dbdb92414ffeoWXAUAKtf6ZLCv` | 已闭合（叶内，38 finding，0 改码） | `wave1/L-S/` |
| L-B | 叶 | `ses_dbdb197ccffe3r7a3sPjfb4J0n` | 已闭合（叶内；8/9 PASS，1 FAIL=外部 start_dev --replace 替换共享桥，非产品缺陷） | `wave1/L-B/` |
| L-P | 叶 | `ses_dbdb162b0ffeyQRmLPbyhWhtNL` | 已闭合（叶内 measured；D1/D2/D3 已定位，未改码） | `wave1/L-P/` |
| L-FixP | 叶 | `ses_dbd8a7743ffeLKpx9HiO39rGXb` | 已闭合（D2/D3 applied，RED→GREEN 成立，pytest 全绿） | `wave1/L-FixP/` |
| L-A | 叶 | `ses_dbd7c887cffe1PtWUixiI3Hors` | 已闭合（7/7 PASS，无产品缺陷） | `wave1/L-A/` |
| L-F | 叶 | `ses_dbd47fa80ffeN5yF23FcPmJlSo` | 已闭合（6/7 PASS，1 UNDECIDABLE=磁盘慢，无产品缺陷） | `wave1/L-F/` |
| L-R | 叶 | （拉起后逐字回填） | Wave2 待启动 | `wave2/L-R/` |

### 8.1 外部事件登记（2026-12-05）
- 02:54:19 外部 `start_dev.py --replace --foreground`（pid 3004，parent 18376）拉起独立 dev 栈，其 `u0_bridge_standalone`(36964) 于 02:54:31 替换共享桥 8770（owner 38020→27576）。核 23336(37500)/HSG 8779(39180) 未变；kernel/bridge healthz 均 200。归因：**外部跨线动作，非本战役**；L-B 的「共享栈零触碰 FAIL」为此外部事件所致。按 §4.15 N-A 登记，本战役不重启共享面、不干预外部栈。
