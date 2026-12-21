# F702 面-B · A6（G15：错误码 + 流内 error 帧）· verdict

> run = `test_reports/f702/a/a6/run-20261126T043632Z/`
> 持牌：`T-event`（`session/event_port.py`）+ `T-http`（`session/http_api.py`）。上游 A2（终态/`/state`）、C4b（入口护栏）已落地。
> **判定 = 机制级 + live(真网关进程)；VERDICT = `已闭合·机制级（待独立复核）`**。判定 owner ≠ 实现者：**本文件由实现者写，标「待独立复核」，不构成闭合主张**。
> 全量执行经 `test_reports/_harness/test_entry_adapter.py`（单案 ≤110s，实跑均 ≪ 120s）。

## 一、结论（四值）

| 判据 | 结果 | 证据 |
|---|---|---|
| **m1** 故障流 EOF 前必有显式 error 帧（帧级） | `PASS` | `p3b/green.json`（6 故障流 `error_frame_present=true`；`second_status_line=0` 无垃圾状态行） |
| **m2** 错误码判定正确（断连≠SHARD_DOWN；真分片下线=SHARD_DOWN） | `PASS` | `p3b/green.json` code_tests + frame codes；`p4/a1_regression` 无回归 |
| **m3** 正常流不出现 error 帧（无误报） | `PASS` | `p3b/green.json`：`normal` 与 `absorb_10048` 均 `error_frame_present=false` |
| **m4** A1 回归 + C4b 护栏回归 | `PASS` | `p4/a1_regression/green.json`（0.0/s、10048 unhandled=0、21/21、ledger_but_not_live=0）；`p4/c4b_regression/green.json`（6/6）；`p3b` 内联 C4b（200/503/Retry-After） |
| **m5** 错误帧载荷可被既有消费者识别（不新增未约定字段名） | `PASS` | 载荷字段 ⊆ {`type`,`code`,`message`,`session_id`,`details`,`retryable`}（皆既有名）；`code` 取闭集 `ERROR_CODES` |
| **m6** live 腿 | **`BLOCKED`（full kernel+bridge）/ 附 live 子证 `PASS`** | `p4/live/live.json`：真 `WriteGateway` 独立进程 + 真 `GatewayEventPort` + 真 SSE，流建立后 kill 网关进程 → 真 error 帧 `EUREKA_NOT_READY`；**requested 的「opencode 隔离核+U0 桥」全栈未起**（见 §七） |

`PASS` 计 5；`BLOCKED` 计 1（m6 全栈配置，非产品红）。无 `FAIL` / `UNDECIDABLE` 计产品红。

## 二、改动（行号 + diff 摘要）

`p4/a6.diff`（before=`before/`，after=现值）。

### 2.1 `session/event_port.py`（读面码修正）

- `_get` 传输层异常（`urllib.error.URLError` / `OSError`，含 `WinError 10048/10053`）：
  - 改前 `raise ExecutionError("EUREKA_SHARD_DOWN", ...)`
  - 改后 `raise ExecutionError("EUREKA_NOT_READY", ...)`（503/retryable）——**断连/上游不可达 ≠ 分片真下线**；网关显式报 `EUREKA_SHARD_DOWN` 经 `_map_status` 原样保留。
- 行：`_get` 386-392（raise 在 391）；`+5 −1`。

### 2.2 `session/http_api.py`（流内显式 error 帧 + 上游连接中断归类）

- 新增 `_sse_error_payload(exc)`（442-465）：error 帧载荷，复用既有字段名；未知 fail-closed → `EUREKA_NOT_READY`。
- 新增 `_Handler._emit_sse_error_frame(exc, session_id)`（521-541）：写 `event: error` + `data: {...}`，flush；写失败（客户端已断）静默。
- A1 读面 except（1008-1016）：**仅包住上游 `fetch_events`/`fetch_events_multi`** 的 except 内，若冒出 `BrokenPipe/Reset/Aborted`（含 10053）——此作用域内必为**上游**而非客户端——披为显式 `EUREKA_NOT_READY`，防被外层误当 client-gone 静默吞。
- `_serve_sse` 外层（1089-1097）：新增 `except (ExecutionError, PortCapabilityMissing, OSError)` 与兜底 `except Exception` → **EOF 前显式 error 帧**后正常关闭；**不再**把异常交 `_dispatch` 二次写 HTTP 状态行（消除“错误塞进 200 流”）。
- `+66 −0`（纯新增）。

### 2.3 未触碰（证明）

- 仅编辑 `http_api.py` / `event_port.py`；未改 `u0_http_bridge.py`、`execution.py`、`public/**`。
- after sha256：`p4/sha256_after.json`（http_api `8917…03a7`、event_port `190b…702f`）；before：`before/sha256_before.json`。
- 只读旁证 sha256：`u0_http_bridge.py a42c…54fc`、`execution.py d77c…2c98`；public 树 92 文件聚合 `2612…85ca`（未由本叶写入）。

## 三、红先证（两跑制）

- **RED**（改前，`p1/red_first.json`）：`RED_CONFIRMED 9/9` —— 6 故障流 `error_frame_present=false`；`closed_port / wsa_10048 / wsa_10053` 的 `_get` 全抛 `EUREKA_SHARD_DOWN`。非恒真。
- **GREEN**（改后，`p3b/green.json`）：39/39 checks pass（`all_ok=true`）。
- **透明说明（探针修订）**：RED 于 `04:39Z` 在**未改产品码**上实跑；其后 `04:41Z` 对探针做了两处**注入侧**硬化（10053 的 `ConnectionAbortedError` 归类、live 网关硬关复用连接、并新增真 `WriteGateway` live 用例），**判据（无帧 / 误标）与断言未变**。RED 为真实改前反事实（强于消融），GREEN 为改后同判据。
- 说明：中途 `p3`（首轮 green）FAIL —— 暴露两处真实缺口并在 P2 修正后于 `p3b` 复跑通过（诚实保留 `p3/`）：
  1. `OSError(10053)` 实际被 CPython 实例化为 `ConnectionAbortedError` → 原 `_is_transient_read_error` 判 False → 被外层当 client-gone → 无帧。修：读面 except 内将其披为 `EUREKA_NOT_READY`。
  2. live 用例初版关网关只关 listening socket，keep-alive 复用连接仍被旧 handler 服务 → 不触发断连。修：按需硬关复用连接。

## 四、m1/m2/m3/m5 帧级证据摘要（`p3b/green.json`）

| 故障 | 帧 | code | second_status_line |
|---|---|---|---|
| disconnect（注入 NOT_READY） | ✅ | `EUREKA_NOT_READY` | 0 |
| wsa_10048 | ✅ | `EUREKA_NOT_READY` | 0 |
| wsa_10053 | ✅ | `EUREKA_NOT_READY` | 0 |
| shard_down（真分片下线） | ✅ | `EUREKA_SHARD_DOWN` | 0 |
| semantic_gap（`EUREKA_SEQ_GAP`） | ✅ | `EUREKA_SEQ_GAP` | 0 |
| disconnect_live（真 `GatewayEventPort`，fake 网关硬断） | ✅ | `EUREKA_NOT_READY` | 0 |
| normal（无误报） | 无 | — | 0 |
| absorb_10048（瞬态吸收后投递 terminal） | 无 | — | 0（`delivered_terminals=1`） |

码层（`_get`）：`closed_port`→`EUREKA_NOT_READY`、`wsa_10048`→`NOT_READY`、`wsa_10053`→`NOT_READY`、`gateway_shard_down`→`EUREKA_SHARD_DOWN`（真下线保留）。

## 五、契约判定（硬）

- **复用既有错误码**：`ERROR_CODES` 闭集（`EUREKA_NOT_READY` / `EUREKA_SHARD_DOWN` / `EUREKA_SEQ_GAP` …）——**未新增错误码**。
- **error 帧是易失 SSE 帧**（`event: error`），**不落库、不属于 durable `event_envelope`**（该 schema 描述明确：“易失 SSE 帧（若存在）不落库、不属于本信封”）→ 不改 `public/schema/prokaryon/event_envelope.schema.json`，durable 事件类型集不变。
- **字段名全既有**：`type/code/message/session_id/details/retryable`（分别来自 `ExecutionError.to_body()`、`terminal_error_codes.json`、`terminal_error.schema.json`）。**未引入新字段名**。
- ⇒ **无需 s0601、未编辑 `public/**`、无需闸门包**。面-spec §六「A6 错误契约（E1 伞下 s0601）」在本实现下**不触发**（无契约变更）；若独立复核认为新增 `event: error` 帧名本身须入契约，请升级裁决（见 §八）。

## 六、回归

- **A1**（`p4/a1_regression/green.json`，真 a1_probe green）：`m1_new_conn_per_s=0.0`、`m2_winerror_10048_unhandled=0`、`m3_terminal_delivered=21/21`、`m4_ledger_but_not_live=0` → `all_ok=true`。
- **C4b**（`p4/c4b_regression/green.json`）：m1–m6 = 6/6（饱和 503+Retry-After、未饱和 200、槽释放、guard-off、A1 回归）→ `all_ok=true`；`p3b` 内联 C4b（first 200 / second 503 / Retry-After）亦 PASS。

## 七、live 结果

- **m6-a（实跑，`PASS`）**：`p4/live/live.json` —— 独立进程起**真实 `WriteGateway`**（临时 DB，token），real `GatewayEventPort` + real `_serve_sse` 建立 200 流后 **kill 该网关进程** → 真 `event: error`（`EUREKA_NOT_READY`，`second_status_line=0`）。装置：无窗子进程（`creationflags=0x08000000`）、`finally` 精确 kill+wait；adapter `orphans.json` 空，事后无 `a6_live_gateway` 残留进程。
- **m6-b（requested 全栈，`BLOCKED`）**：**具体原因** = A6 对象是 **Prokaryon exec 自身 SSE**；其“核+桥”全栈（opencode `serve` 隔离核 + U0 `u0_http_bridge`）属 A3/A4/D5 上游消费面，起全栈需 kernel 二进制、独立 userData、offset 编排与 `server.py` 的多 shard 进程池，超出本叶写面与 5min 墙；且本仓 exec 默认 **inline gateway 同进程**，独立切“分片”不会只断 SSE 读路（读走 gateway 而非 execution shard），故「断分片」在 inline 配置下不可单独触发。**A6 关键上游（event 网关）已在 m6-a 以真进程 kill 覆盖；桥消费者不在 A6 写面**。

## 八、残余（未闭合项）

1. **m6-b 全栈 live**：opencode 隔离核 + U0 桥全栈下的断桥/断分片未跑（`BLOCKED`，理由见 §七）。若需，应在 A3/A4/D5 联调或面-E 统一 live 波次补。
2. **独立复核**：本 verdict 为实现者自评（机制级）；按纪律 `判定 owner ≠ 实现者` → **待独立复核**后转 `已闭合`。
3. **契约边界告知**：若独立复核将 `event: error` 帧名视为跨进程契约，则须补 s0601（E1 伞下）；当前判定为“易失帧、不改 durable 契约、不改 public”。
4. **`_sse_error_payload.retryable`** 由 code/status 派生（`NOT_READY`→true），未做更细分的可重试语义；如需细分再议。
