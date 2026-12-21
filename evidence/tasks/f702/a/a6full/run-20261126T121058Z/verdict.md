# F702-A6 / G15 · R-13 全栈 live · verdict

> run = `D:\eureka_agent\test_reports\f702\a\a6full\run-20261126T121058Z`
> 装置：隔离 prokaryon 核（固定 3 真进程分片）+ **外部真实 WriteGateway 进程** + 真实 U0 桥 + 真 HTTP SSE 客户端。

## 结论（四值）

VERDICT = `PASS`

| 断言 | 结果 | 说明 |
|---|---|---|
| A1_explicit_error_frame_schema_valid | `PASS` | EOF 前显式 event:error 帧 + 6 字段 schema 合法 |
| A2_code_correct | `PASS` | 断连=NOT_READY(≠SHARD_DOWN) 且 真分片下线=SHARD_DOWN |
| A3_no_protocol_pollution | `PASS` | 200 body 内无第二个 HTTP/1.1 状态行 |
| A4_normal_stream_no_error_frame | `PASS` | 正常流（真 turn）不出现 error 帧 |

## 故障 A（断连 / kill 外部网关 → NOT_READY error 帧）

- connected=True status_line='HTTP/1.1 200 OK' error_frame_count=1 second_status_line=0
- code=EUREKA_NOT_READY code_is_NOT_READY=True code_is_not_SHARD_DOWN=True schema_valid=True

帧原文：
```
event: error
data: {"type":"error","code":"EUREKA_NOT_READY","message":"写通道不可达（不得静默降级）: timed out","session_id":"ses_wyca5xw7h2pxqt4dxvbncvj5","details":{"path":"/internal/event/query"},"retryable":true}
```

## 故障 B（真分片下线 → SHARD_DOWN）

- session_shard=shard-2 kill_pid=16412 prompt_status=409 prompt_code=EUREKA_SHARD_DOWN
- shards_before=['shard-1', 'shard-2', 'shard-3'] pool_after={"mode": "fixed", "n_current": 2, "n_target": 3, "min_shards": 3, "max_shards": 3, "initial_n": 3, "headroom": 0, "cooldown_ms": 5000, "high_watermark": 0.75, "low_watermark": 0.25, "thrash_total": 0, "target_sessions_per_shard": 16, "declared_n": null, "derived_from_n": false, "capacity": 32, "plac

## 控制（正常流无 error 帧）

- connected=True error_frame_count=0 terminal_frames=1 prompt_status=202

## 桥全栈连线（真 HTTP）

- bridge /api/session/{A}/state status=200 ok=True

## 受控条件与观察（诚实披露）

- 装置将 `EUREKA_WRITE_TIMEOUT_S=2`、`EUREKA_SSE_READ_ERROR_BUDGET=1` 设为受控条件：上游网关进程被杀后，exec 读面复用的 keep-alive 连接在下一次 fetch 会被「已死对端」阻塞到 socket 读超时（默认 10s×池内 2 次重试）；这是读超时的**时延**属性，不改变「EOF 前必发显式 error 帧」的语义（帧由产品代码 `_serve_sse` 外层 except 发出）。
- 实测：网关 kill → error 帧在约 ~4.6 秒后到达（= 读超时 + 有界重试窗），随后正常关闭。

## 清理

- {"gateway_pid": 24024, "kernel_pid": 23076, "bridge_launcher_pid": 22952, "bridge_stop": {"rc": 0, "head": "{\"stopped\": true, \"guardPath\": \"D:\\\\eureka_agent\\\\test_reports\\\\f702\\\\a\\\\a6full\\\\run-20261126T121058Z\\\\bridge_guard.json\", \"guardPid\": 22952, \"guardKilled\": true, \"bridgePid\": 30876, \"bridgeKilled\": true, \"pidfileRemoved\": true, \"b7WorkerPid\": null, \"b7WorkerKilled\": false}\n"}, "kernel_kill": "taskkill:/PID:/T:/F:23076", "gateway_kill": "taskkill:/PID:/T:/F:24024", "ports_free": {"kernel": true, "bridge": true}, "avail_after_mb": 12903}
