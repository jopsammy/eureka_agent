# F702 A6 / G15 · P0 取证（改前错误路径枚举 + 改前行为）

> run = `test_reports/f702/a/a6/run-20261126T043632Z/`
> 装置：真实 `http_api._serve_sse` + `ExecutionApp` + `make_server`（127.0.0.1 临时端口）；
> 真实 `event_port.GatewayEventPort`（keep-alive 池）；经 `test_entry_adapter.py` 执行。
> 原始：`p0/forensics.json`、`p0/f40/`（adapter summary）。RED：`p1/red_first.json`（RED_CONFIRMED 9/9）。

## 一、错误路径枚举（改前，代码级）

| # | 层 | 触发 | 改前错误码 / 行为 |
|---|---|---|---|
| E1 | `event_port._get`（read plane） | 上游不可达 / 断连 / `WinError 10048`·`10053` / `OSError` | **`EUREKA_SHARD_DOWN`（误标）** —— 实测 closed_port / 10048 / 10053 全落此码 |
| E2 | `event_port._get` | 网关 HTTP≥400 且 body.code 为 `EUREKA_*` | 原样码（如真分片下线 `EUREKA_SHARD_DOWN`）—— 正确，保留 |
| E3 | `event_port._get` | 网关 HTTP≥400 无 `EUREKA_` 码 | `EUREKA_NOT_READY` —— 正确 |
| E4 | `http_api._serve_sse` loop | 瞬态读错（E1/E3/OSError 含 10048） | A1 有界重试（budget 默认 20）；**超预算后 re-raise** |
| E5 | `http_api._serve_sse` loop | 语义错误（`EUREKA_SEQ_GAP` / `EUREKA_BAD_REQUEST` / `PortCapabilityMissing`） | 非瞬态 → 立即 re-raise |
| E6 | `http_api._serve_sse` loop | 上游读面 `BrokenPipe/Reset/Aborted`（含 10053） | `_is_transient_read_error` 判 False → re-raise |
| E7 | `http_api._serve_sse` 外层 | E4/E5/E6 冒出（200 头已发） | 仅捕获 `BrokenPipe/Reset/Aborted`（当 client-gone 吞掉）与 `socket.timeout`；`ExecutionError/OSError/其它` **无人接住 → 冒到 `_dispatch` → `_send_json` 在已提交的 200 body 里写第二个 `HTTP/1.1` 状态行 + JSON 体**（“错误塞进 200 流”），随后断连，**EOF 前无 `event: error` 帧** |
| E8 | 头发出前 | `service.exists` 假 / `_assert_replay_window` 空洞 / C4b 饱和 | 正规 HTTP 错（404 / `EUREKA_SEQ_GAP` / 503+Retry-After）—— 不在 200 流内，正确 |

## 二、改前行为证据（forensics.json）

- 帧：`disconnect / wsa_10048 / wsa_10053 / shard_down / semantic_gap / disconnect_live` 全部 `error_frame_present=false`（EOF 前无 `event: error`）。
- 垃圾响应：`disconnect / wsa_10048 / shard_down / semantic_gap` 的 200 body 内出现 **第二个 `HTTP/1.1` 状态行**（`second_status_line=1`）→ 错误伪装/塞进 200 流。
- 码：`closed_port / wsa_10048 / wsa_10053` 的 `_get` 全部抛 **`EUREKA_SHARD_DOWN`**（断连误标）；`gateway_shard_down` 也是 `EUREKA_SHARD_DOWN`（真分片下线，正确）。
- 正常流 / 瞬态恢复流：无 error 帧（改前也不误报，但故障时也无显式声明）。

## 三、RED（改前反事实，p1/red_first.json）

9/9 defect 成立（RED_CONFIRMED）：6 个故障流 EOF 前无 error 帧 + 3 个断连/10048/10053 误标 SHARD_DOWN。
