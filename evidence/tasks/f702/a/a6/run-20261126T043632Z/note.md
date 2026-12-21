# A6 / G15 · note（三段交接）

> run = `test_reports/f702/a/a6/run-20261126T043632Z/`。叶：A6（G15）。持 `T-event`+`T-http`。
> 本 note 为叶内交接，供面-B 收编入父 note；**未改父锚点 / current-note**（子代理只读）。

## (1) 工程过程

1. P0 取证：枚举 exec SSE 错误路径（E1–E8，见 `p0/forensics.md`）+ 改前行为（`p0/forensics.json`：EOF 前无 error 帧、断连误标 SHARD_DOWN、200 流内写第二个 HTTP 状态行）。
2. RED（`p1/red_first.json`）：9/9 defect 成立（RED_CONFIRMED）。
3. 落码：`event_port._get` 传输错 `SHARD_DOWN→NOT_READY`；`http_api` 新增 `_sse_error_payload` / `_emit_sse_error_frame` + 读面连接中断归类 + `_serve_sse` 外层显式 error 帧（`+66/−0` 与 `+5/−1`，见 `p4/a6.diff`）。
4. P2 修正两处（诚实保留首轮 FAIL `p3/`）：10053 被 CPython 实例化为 `ConnectionAbortedError` → 读面披 NOT_READY；live 网关按需硬关复用连接。
5. GREEN（`p3b/green.json`）：39/39 checks PASS。
6. 回归：A1 green（`p4/a1_regression`）、C4b green（`p4/c4b_regression`）PASS。
7. live：真 `WriteGateway` 进程 kill → 真 error 帧（`p4/live/live.json`）PASS；全栈核+桥 m6-b `BLOCKED`（理由见 verdict §七）。

## (2) 交接状态

- **A6 机制级：`已闭合（待独立复核）`**。m1/m2/m3/m4/m5 = `PASS`；m6 = `BLOCKED`（全栈配置）+ live 子证 `PASS`。
- 写面：仅 `session/http_api.py`、`session/event_port.py`；`u0_http_bridge.py`/`execution.py`/`public/**` 未触碰（sha256 见 `p4/`）。
- 令牌：`T-event` `A1→A2→A6`、`T-http` `A1→C4b→A6` 均在本叶持有后释放（无跨叶并发写同业）。

## (3) 最终结果

- 交付：错误码正确性（断连≠SHARD_DOWN）+ EOF 前显式 `event: error` 帧（含稳定 code + 可读 message）+ 正常流无误报；契约零变更（复用既有码/字段名，易失帧不入 durable 信封）。
- 证据：`p0/` `p1/` `p3b/` `p4/`（`verdict.md` / `a6.diff` / `sha256_before|after.json` / 各 f40 adapter summary）。
- 逐项通过清单：m1–m5 PASS；m6 见上。残余：m6-b 全栈 live（BLOCKED）、独立复核、`event:error` 帧名的契约边界告知。
