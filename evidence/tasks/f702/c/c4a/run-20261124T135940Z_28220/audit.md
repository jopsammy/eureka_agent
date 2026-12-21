# C4a 静态审计：u0_capacity_params.py × 容量哲学四优先级

- run: `run-20261124T135940Z_28220`
- 目标文件：`modules/模块0_核适配层/u0_capacity_params.py`（sha256 `BD01A0DA02370B56A69AE3886FF97B19C0CC83BB3B37C75ADD3C4B99534AA004`，9230B）
- 上游判据：`spec.md §十三-10`（V9 已裁 2026-11-24）、`topology.md §三 C4a 行 / §八 C4a brief`、`checklist.md §二 C4a 行`
- 消费者：面-B（C4b 预算）、面-E（F4 前置）；不在本叶写面：`u0_http_bridge.py`、`u0_kernel_adapter.py`、`session/http_api.py`（C4b / R15 E9）
- 阶段：静态审计（改前）——**本文件先于任何产品代码改动**（rules-6「先写文档再改代码」）

## 一、参数清单与消费点（改前基线）

| # | 参数（缺省） | 定义行 | 消费点（生产路径） | 语义 |
|---|---|---|---|---|
| 1 | `BRIDGE_MAX_WORKERS` (24) | L84 | `u0_http_bridge._BoundedThreadingHTTPServer._slot`；per-request 模式按请求持有 | 桥 handler 并发槽 |
| 2 | `BRIDGE_LISTEN_BACKLOG` (128) | L93 | `request_queue_size` → `socket.listen()` | TCP accept 队列深度 |
| 3 | `SSE_MAX_CONNECTIONS` (2×workers=48) | L97-101 | `u0_kernel_adapter` SSE 上游连接池 `max_connections` | 桥→核 SSE 上游池 |
| 4 | `HTTP_MAX_CONNECTIONS` (32) | L105-109 | `u0_kernel_adapter` 普通请求上游池 | 桥→核 HTTP 池 |
| 5 | `SSE_COALESCE_FLUSH_MS` (20) | L119 | `_CoalescingWriter._flush_interval` | SSE 写合并批刷间隔 |
| 6 | `SSE_COALESCE_MAX_SEND_BYTES` (262144) | L122 | `_CoalescingWriter._max_send` | 单次 sendall 切片上限 |
| 7 | `SSE_COALESCE_MAX_BUFFER_BYTES` (4194304) | L125 | `_CoalescingWriter._max_buf` | 泵缓冲硬上限（超限丢新计数） |
| 8 | `SSE_CLIENT_CHECK_THROTTLE_MS` (500) | L128 | `_sse_flow` 客户端断连探测节流 | 断连探测低频化 |
| 9 | `BRIDGE_SSE_CLIENT_MAX` (8) | L141 | `_BoundedThreadingHTTPServer._sse_slot`（SSE 客户端专用 token 池） | SSE 客户端准入上限（P4 墙） |
| 10 | `BRIDGE_SLOT_PARTITION` (True) | L144 | `_slot_partition`；SSE 就绪后移交 worker 槽 | 槽位分离开关 |
| 11 | `BRIDGE_READ_COALESCE_TTL_MS` (500) | L149 | `_ReadCoalescer`（in-flight 合流 + 成功载荷微缓存） | 只读端点合流 TTL |
| 12 | `BRIDGE_HTTP_KEEPALIVE` (True) | L154 | handler `protocol_version` 升级 HTTP/1.1 + per-request 槽 | 连接复用开关 |
| 13 | `BRIDGE_MAX_CONNECTIONS` (128) | L160 | `_conn_slot`（keep-alive per-request 模式的连接准入） | 连接/线程上限 |
| 14 | `BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S` (30.0) | L165 | handler `settimeout` + `mark_keepalive_idle_closed` | 空闲连接回收超时 |

**单点纪律核对**：上列 14 项在 `u0_http_bridge.py` 只做 `= _capacity.X` 投影（L3064-3083），`u0_kernel_adapter.py` 只读 `HTTP_MAX_CONNECTIONS` / `SSE_MAX_CONNECTIONS`（L670/675）；桥/适配层内无同类容量常量的就地定义。

**邻接常量（非容量预算，不纳入本单点）**：`SSE_CLIENT_CHECK_INTERVAL_MS`(15s)、`SSE_SEND_TIMEOUT_S`(15s)、`EUREKA_SSE_DROP_QUEUE_SIZE`(256)、`_KEEPALIVE_MAX_DRAIN_BYTES`(1MiB)、`B7_SSE_FRAME_STALL_S`(30s) 定义在 `u0_http_bridge.py`，语义为存活探测/超时/队列，属单流行为而非容量预算；本叶不改（写面隔离）。

## 二、四优先级映射（改前）

### P1 有效利用（连接复用 / 多路利用 / 用足容量）

| 机制 | 现状 | 缺什么 / 风险 | 判据怎么测 |
|---|---|---|---|
| keep-alive 连接复用 | **已有**：`BRIDGE_HTTP_KEEPALIVE=True` + per-request 槽；`keepaliveRequests` 计数器 add-only | 无（需实测复用率） | 同一连接连续 6 次 GET `/healthz` → `keepaliveRequests>=5` 且 `accepted` 只 +1 |
| 只读微合流 | **已有**：`_ReadCoalescer` TTL 500ms；`/api/session/status`、`/api/session/active`、child/submission 读端点走 `_coalesced_read` | 无 | 4 并发 `/api/session/status` → `readCoalesceLeaders==1` 且 `joined>=1` |
| SSE 写合并泵 | **已有**：`SSE_COALESCE_FLUSH_MS`/`MAX_SEND_BYTES`/`MAX_BUFFER_BYTES` | 无 | 多帧写入 → `sseWriteBatches < sseWriteFrames`（批量）且 `sseWriteDrops` 有界 |
| 用足容量（无建了即弃） | **部分**：SSE 客户端墙 `8` 低于上游 SSE 池 `48`（见 P4） | **缺口**：低墙制造 503 ↔ 重试，非"用足" | 容量 `C` 下 `C` 个 SSE 全部 200；`ledger_but_not_live = sseClientBusy − 实测活在流数 = 0` |
| 端口/流使用率 | 计数器可见：`sseClientBusy/Capacity`、`connectionsBusy/Capacity`、`workerBusy/Capacity` | 无 | 稳态采样上述字段与实测客户端数对账 |

### P2 不机械约束 LLM / 人类

| 判据 | 现状 | 缺什么 / 风险 | 判据怎么测 |
|---|---|---|---|
| 不按 agent 数 / 委派深度设硬上限 | 容量层**无**任何 agent/depth 维度参数（14 项均为连接/流/字节/超时） | 无 | 静态：单点与桥无 `agent`/`depth` 容量常量（grep 断言） |
| 不按实例数设人为硬上限、不阻断硬件内多实例 | **风险**：`BRIDGE_SSE_CLIENT_MAX=8` 是「6 实例 + 2 探针」预算值；每实例 1 条 native SSE ⇒ 该值等价于「实例级 SSE 并发上限 8」，不随硬件/资源余量变化 | **缺口**：以实例预算充当容量墙 | 16 并发 SSE（≥ 硬件内合法多实例数）在改前应被拒 ≥1；改后在容量内应 0 拒 |
| env 可覆盖（配置驱动，不写死） | 已有：全部 `EUREKA_BRIDGE_*` 可覆盖，非法值回退缺省 | 无 | 子进程注入 env 后读值一致 |

### P3 优雅回收

| 机制 | 现状 | 缺什么 / 风险 | 判据怎么测 |
|---|---|---|---|
| 空闲 keep-alive 回收 | **已有**：`BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S=30` + socket timeout → `keepaliveIdleClosed` | 无 | 置 0.4s：空闲后读 EOF，`keepaliveIdleClosed>=1` 且 `connectionsBusy` 回落 0 |
| SSE token / 上游 handle 释放 | **已有**：`_sse_flow` finally 释放 token + `handle.aclose()`；断连探测 | 无 | 关闭 4 条 SSE 后 `sseClientBusy` 回落 0 |
| 泵缓冲有界（防无界内存） | **已有**：`SSE_COALESCE_MAX_BUFFER_BYTES` 硬上限 + `sseWriteDrops` 计数 | 无 | 静态断言上限被 `_CoalescingWriter` 采用（`max(65536, …)`） |
| 无僵尸占用 | 取决于回收 | 无 | 上述两项回落即证 |

### P4 优雅墙（真饱和才 503 + Retry-After；阈值贴近实测容量）

| 维度 | 实测/推导容量 | 现墙 | 结论 |
|---|---|---|---|
| SSE 客户端 token 墙 | 上游 SSE 池 `SSE_MAX_CONNECTIONS = 2×24 = 48`；**每条下游 SSE 客户端各开 1 条上游流**（`_sse_flow` L8011 `connect_event_stream()`），故下游可支撑的并发 SSE = 上游池 48 | **8** | **缺口**：墙 = 预算值（6 实例 + 2 探针），非容量值；15 个「非真饱和」并发即被 503，违反 P4「墙贴近实测容量、不阻碍正常深度并行/多实例」 |
| worker 槽 | 24（HTTP 恒有；SSE 已移出 worker） | accept 阻塞 → backlog | 属背压非 503，符合 P4（不误判为拒绝） |
| 连接准入 | 128（线程栈虚拟内存；RSS KB 级/连接） | `_conn_slot` 阻塞 → backlog | 同上 |
| accept backlog | OS 临时端口范围 / 内核 accept 队列 | 128 | 合理；溢出拒连内核侧不可见（已声明） |
| 503 语义 | `SseClientCapacityExceeded` + `Retry-After: 1`（L7988-8005） | 保留 | 机制正确，仅阈值需对齐容量 |

**P4 红线自检**：不得把 P4 写成「低墙阻断正常并行」。改前 `8` 正是该红线的实例——**这是本次唯一判定的产品缺口**。

## 三、结论（静态审计）

1. **P1 / P3 机制齐备**，需实测取证（复用率、合流、回落）。
2. **P2 / P4 同一根因缺口**：`BRIDGE_SSE_CLIENT_MAX` 缺省 8 是「实例预算」而非「实测容量」，等价于对 SSE 并发（≈ 实例数）的机械上限；上游池为 48 ⇒ 墙应贴近 48。
3. 修复面**仅** `u0_capacity_params.py` 一处缺省值 + 关系式，env 可回退（`EUREKA_BRIDGE_SSE_CLIENT_MAX=8`）；不动 `http_api` / bridge / adapter。
4. 未测项（本叶不宣称）：核侧 SSE 池真实饱和的端到端 503（需隔离核，属面级 ISO-KB 全链）；本叶以桥侧准入路径 + 桥内 `connect_event_stream` 接缝替身取证，并在 `verdict.md` 注明 residual。
