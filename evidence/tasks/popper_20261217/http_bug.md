# Eureka Prokaryon HTTP 大响应截断缺陷确认（叶 A · 只读对抗验证）

- 日期：2026-12-17
- 对象：live 内核 `http://127.0.0.1:23336`（`GET` 只读探测；未重启/终止进程；未 POST；未修改任何产品代码）
- 方法：`popper-sword` + `popper-sword-coding`（先红归因锚 / 先红后绿纪律）
- 探测脚本（临时）：`C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\`
  - `probe_http.py`（sizes / compare / raw，单次脚本 deadline 60s、max_requests 50、timeout 5–10s）
  - `probe_endpoints.py`（端点样量）
  - `extra_probe.py`（HTTP/1.0 raw + keepalive 复测）
  - 原始 JSON：`sizes.json` / `compare.json` / `raw.json` / `endpoints.json`
- 探测计数：合计 **48 次 GET**（串行、无并发、无 POST；含 healthz/所有对照）；每次脚本均有代码级 deadline 与请求上限。

---

## 一、结论

**已证实（确定性缺陷，非慢读/弃连/探针自身问题）**：

Eureka Prokaryon 内核 HTTP 服务存在如下确定性缺陷：

> 当请求携带 `Connection: close`（或 HTTP/1.0 等使 `BaseHTTPRequestHandler.close_connection=True` 的请求）且 JSON 响应体 **严格大于 65536 字节（`_WIRE_CHUNK_BYTES = 64*1024`）** 时，服务端发送完整 `200 OK` 响应头与完整 `Content-Length` 后，**在写出 body 第一个字节之前就抛 `ConnectionResetError("connection closed mid-response")`**；`_send_json` 捕获该异常并静默返回，最终健康的客户端收到 **0 字节 body**，客户端表现为 `http.client.IncompleteRead(0 bytes read, N more expected)`。

边界：
- `total <= 65536`：即使 `Connection: close` 也正常返回完整 body（走 `_write_body_bounded` 的直接写分支）。
- `total > 65536` + `Connection: close`：确定性失败（0 字节 body）。
- `total > 65536` + HTTP/1.1 keep-alive（无 `Connection: close`）：正常返回完整 body。
- HTTP/1.0（无 `Connection` 头，默认 close）：同样失败（raw socket 实测）。

---

## 二、根因定位（file:line）

### 2.1 产品代码位置

- `modules/模块i_EurekaProkaryon/session/http_api.py:1346-1347`
  - `_Handler.protocol_version = "HTTP/1.1"`
- `modules/模块i_EurekaProkaryon/session/http_api.py:900`
  - `_WIRE_CHUNK_BYTES = 64 * 1024`（即 65536；无 env 覆盖）
- `modules/模块i_EurekaProkaryon/session/http_api.py:1403-1418` `_write_body_bounded`
  - `1409-1412`：`if total <= _WIRE_CHUNK_BYTES: self.wfile.write(raw); self.wfile.flush(); return`
  - `1413-1418`：`> 64KiB` 进入分块循环：
    - `1415-1416`：**`if self.close_connection: raise ConnectionResetError("connection closed mid-response")`**
    - `1417`：`self.wfile.write(view[offset:offset + _WIRE_CHUNK_BYTES])`
- `modules/模块i_EurekaProkaryon/session/http_api.py:1420-1442` `_send_json`
  - `1428-1431`：先 `send_response(status)` + `Content-Length: len(raw)` + `end_headers()`
  - `1432`：再调用 `_write_body_bounded(raw)`
  - `1433-1436`：`except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError): self.close_connection = True; return`
    - 内部 `1416` 抛出的 `ConnectionResetError` 正被这里吞掉；不重试、不记录、不向客户端发错误状态（头已发 200）。

`GET /session`、`GET /session/{id}/message` 等都经 `_dispatch` 调用 `_send_json`：
- `http_api.py:1783-1821`（`GET /session`）
- `http_api.py:1777-1782`（`GET /session/{id}/message`）
- `http_api.py:1732-1740`（`GET /session/status`）

### 2.2 Python 标准库语义（`close_connection` 是什么）

Python 3.13.5（`D:\miniconda3\Lib\http\server.py`，`BaseHTTPRequestHandler.parse_request` 起于 267 行）：

- `server.py:280`：默认 `self.close_connection = True`
- `server.py:314`：HTTP/1.1+ 且服务端 `protocol_version >= HTTP/1.1` → 置 `False`
- `server.py:362-367`：
  ```python
  conntype = self.headers.get('Connection', "")
  if conntype.lower() == 'close':
      self.close_connection = True
  elif (conntype.lower() == 'keep-alive' and
        self.protocol_version >= "HTTP/1.1"):
      self.close_connection = False
  ```

**`self.close_connection` 的语义是「本次响应写完后是否关闭 TCP 连接」的连接管理标志，不是「客户端已经断开」的探针。** 对 HTTP/1.1 `Connection: close` / HTTP/1.0 请求，它在 `parse_request` 阶段就已被置为 `True`，此时客户端连接完全健康、正在等待响应。

Python `urllib.request` 默认显式加 `Connection: close`（`D:\miniconda3\Lib\urllib\request.py:1304`：`headers["Connection"] = "close"`），因此所有 urllib 调用方都会触发该分支（见影响面）。

### 2.3 实现者意图与「为何是缺陷而非有意设计」

- 代码注释明确说明意图：`http_api.py:883-897` 与 `1404-1407` 记录 **2026-12-12 有界写事故**：大响应 + 慢读/弃连客户端使 `wfile.write` 无界阻塞、handler 线程耗尽；修法是把大响应拆成 64KiB 分块，并配合写超时（`_write_timeout_s` / `connection.settimeout`）约束慢客户端。
- 由此推断 `1415-1416` 的检查本意是「客户端若已断开则停止继续写」。但用 `close_connection` 当断连判据是语义误用：
  - 健康客户端带 `Connection: close` 时 `close_connection` 天然为 `True`；
  - 真正断连应通过写操作异常（`BrokenPipeError`/`ConnectionResetError`/`socket.timeout`/`OSError`）或实际 socket 探测（本类已有 `_Handler._connection_gone`，`http_api.py:2726-2741`）判断，而不是请求解析标志。
- 有意设计不可能表现为：「`Connection: close` 的小响应正常、超过 64KiB 立刻 0 字节；`keep-alive` 无论多大均正常；`Content-Length` 声明完整但 body 0 字节且无错误日志」。这是**回归性缺陷**，非预期协议行为。

---

## 三、实测复现（红）与阈值边界

### 3.1 复现命令

```powershell
python "C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\probe_http.py" --mode sizes --deadline 60 --timeout 5 --out "...\sizes.json"
python "C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\probe_http.py" --mode compare --deadline 60 --timeout 5 --limits 150,151,152,153,200 --out "...\compare.json"
python "C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\probe_http.py" --mode raw --deadline 60 --timeout 5 --limits 151,152 --out "...\raw.json"
python "C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\probe_endpoints.py" --deadline 60 --timeout 10 --out "...\endpoints.json"
python "C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\extra_probe.py"
```

### 3.2 阈值尺寸扫描（keep-alive 路径，原始输出摘要）

`GET /session?limit=N`（响应 JSON 的体积随当前会话状态有轻微漂移，以下为第一轮扫描实测）：

| limit N | Content-Length（字节） | > 65536？ |
|---:|---:|:---:|
| 1 | 792 | 否 |
| 100 | 45471 | 否 |
| 150 | 64950 | 否 |
| 151 | 65342 | 否 |
| **152** | **65733** | **是** |
| 153 | 66125 | 是 |
| 156 | 67298 | 是 |
| 162 | 69646 | 是 |
| 175 | 74731 | 是 |
| 200 | 84361 | 是 |

原始阈值行：

```json
{"kind":"threshold","first_over_65536_limit":152,"prev_limit":151,"prev_cl":65342,"first_over_cl":65733,"delta_cl":391}
```

- 二分定位结果（当轮快照）：`limit=151 → 65342 B`（≤65536），`limit=152 → 65733 B`（>65536）。
- 注意：`limit` 边界随会话状态字节数动态略有漂移（第二轮 151=65424、152=65816），但 **代码阈值恒定 65536 字节**；关键是响应体跨过 65536 即触发。

### 3.3 `Connection: close` vs keep-alive 对照（第二轮实测）

原始关键输出（`compare.json`）：

| limit | 响应体实测 CL | urllib（默认 Connection: close） | http.client 显式 close | keep-alive / 默认（绿对照） |
|---:|---:|---|---|---|
| 150 | 65025 / 65035 | ✅ 200，读到 65025 B | ✅ 200，读到 65025 B | ✅ 重测 200，读到 65035 B（见备注） |
| 151 | 65424 | ✅ 200，读到 65424 B | ✅ 200，读到 65424 B | ✅ 200，读到 65424 B |
| **152** | **65816** | ❌ **`IncompleteRead(0 bytes read, 65816 more expected)`** | ❌ **`IncompleteRead(0 bytes read, 65816 more expected)`** | ✅ 200，读到 65816 B |
| 153 | 66207 | ❌ `IncompleteRead(0 bytes read, 66207 more expected)` | ❌ 同上 | ✅ 200，读到 66207 B |
| 200 | 84457 | ❌ `IncompleteRead(0 bytes read, 84457 more expected)` | ❌ 同上 | ✅ 200，读到 84457 B |

- 同 URL 的 keep-alive 与默认 HTTP/1.1 对照均为 200 且 `body_len == Content-Length`。
- `urllib.request.build_opener(ProxyHandler({})).open`（f34/guard 的 no-proxy opener 形态）在 `limit=200` 同样报 `IncompleteRead(0 bytes read, 84457 more expected)`，排除代理因素。
- 备注：第二轮 `limit=150` keep-alive 首次在 5s 超时（一次性瞬态；随后默认头与重测 keep-alive 均 200 完整读完，150 仍低于阈值），不用于红判定；151/152/153/200 的 keep-alive 绿对照均正常。
- 失败均快速返回（毫秒级），不是 timeout：如 152 urllib 失败耗时约 320–624ms，远小于 5s 超时。

### 3.4 原始 socket 证据（排除 urllib 客户端自身）与 HTTP/1.0

`raw.json` / `extra_probe.py` 原始输出：

```json
{"kind":"raw_socket","label":"raw_close_limit_152","path":"/session?limit=152","conn_header":"close","raw_total_bytes":173,"raw_header_text":"HTTP/1.1 200 OK\r\nServer: EurekaProkaryonExec/0.1 Python/3.13.5\r\nDate: ...\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: 65816","raw_body_bytes":0,"raw_content_length":65816,"elapsed_ms":138.17}
{"kind":"raw_socket","label":"raw_close_limit_1","path":"/session?limit=1","conn_header":"close","raw_total_bytes":718,"raw_header_text":"HTTP/1.1 200 OK\r\n...Content-Length: 547","raw_body_bytes":547,"raw_content_length":547,"elapsed_ms":21.76}
{"kind":"raw_socket","label":"raw_http10_limit_152","path":"/session?limit=152","conn_header":null,"request_line":"GET /session?limit=152 HTTP/1.0","raw_total_bytes":173,"raw_header_text":"HTTP/1.1 200 OK\r\n...Content-Length: 65816","raw_body_bytes":0,"elapsed_ms":304.38}
{"kind":"httpclient","label":"keepalive_limit_150_recheck","status":200,"content_length_header":"65035","body_len":65035,"ok_read":true}
```

结论：握手/请求由独立 raw socket 发出，服务端确实只回了 **头（173 字节，含 CRLFCRLF）+ 0 字节 body**；HTTP/1.0 同样 0 body；`limit=1`（小包）close 模式正常读到 547 B。

### 3.5 其他端点实测样量（`endpoints.json`）

| 路径 | keep-alive 响应 CL / 实读 | urllib close 结果 |
|---|---:|---|
| `/session/ses_aswe4zb4czbqbeiztraiezuu/message?after_seq=-1&limit=200` | 1,832,041 B / 完整 | 200 头后 `IncompleteRead(0 bytes read, 1832041 more expected)` |
| `/session/status`（无参数全表） | 56,844 B / 完整 | 200 完整读到 56,844 B（当前 <64KiB，按当前规模安全） |
| `/session/status?busy_only=1` | 467 B / 完整 | 200 完整 |
| `/session/ses_aswe4zb4czbqbeiztraiezuu/state` | 1,609 B / 完整 | 200 完整 |
| `/session/ses_aswe4zb4czbqbeiztraiezuu` | 1,645 B / 完整 | 200 完整 |
| `/session`（默认 limit=50） | 25,697 B / 完整 | 200 完整 |

---

## 四、影响面

### 4.1 会返回 >64KiB 的内核端点

| 端点 | 代码路径 | 实测 / 判断 |
|---|---|---|
| `GET /session?limit=N`（含 cursor 分页） | `http_api.py:1783-1821`；`execution.py:8008-8042`（`limit` 允许 1..200） | **已证实会超**：当前 `limit≥152` 跨 65536；`limit=200` 实测 84,457 B；`limit=150` 65,025 B。默认 `limit=50` 约 25.7KB（当前安全），但调用方显式 `limit=200` 会失败。 |
| `GET /session/{id}/message?after_seq=-1&limit=200` | `http_api.py:1777-1782`；`execution.py:8093-8124` | **已证实会超**：指定会话实测 1,832,041 B；默认 limit=50 仍可能超（取决于历史消息长度）。 |
| `GET /session/status`（无 limit/busy_only 时） | `http_api.py:1732-1740`；`_opencode_session_status` 631-670 | 当前实测 56,844 B，**当前未超**；但默认返回全量状态、随会话数增长。`kernel_guardian.py:1054-1057` 注释明确记录“1422 会话 ~74KB 触发 IncompleteRead”，故存在规模性超 64KiB 风险；`busy_only=1` 实测 467 B 安全。 |
| `GET /session/{id}/state` / `GET /session/{id}` | `http_api.py:1754-1776`；`execution.py:1345-1407` | 当前实测 1,609 / 1,645 B，**当前安全**；固定 schema 字段，未观测到 >64KiB（若 metadata 极大理论上可增长，未证实）。 |
| `GET /api/mcp/artifact/<id>` | `http_api.py:2300-2310` | 直接 `wfile.write(raw)`，**未走 `_write_body_bounded`**；不受本 `close_connection` 误判影响，但属于另一个无分块/无写超时的原始写路径（见同源隐患）。 |
| SSE `/event`、`/api/event` | `http_api.py:2573-2685` | 流式直写帧，不走 `_send_json` / 64KiB 分块逻辑；非本缺陷路径。 |
| 小端点：`/healthz`（2,640 B）、`/session/status?busy_only=1`、小 `/settings` 等 | — | 低于 64KiB，当前不触发（`Connection: close` 也不会触发）。 |

### 4.2 会发 `Connection: close` 的客户端 / 仓内核调用方

**根因事实**：Python `urllib.request` 默认在发送请求时强制加 `Connection: close`（`D:\miniconda3\Lib\urllib\request.py:1304`）。因此以下仓内 urllib 调用方在获取大响应时都会命中：

| 文件:line | 调用形态 / 端点 | 影响 |
|---|---|---|
| `modules/模块0_核适配层/f34_hang_guard.py:828`（opener）、`868-882`（Request + `self._opener.open`） | 通用 `KernelClient.request`；`917-923` 捕获 `IncompleteRead` 并重试/抛 `KernelUnavailable` | **重点命中**：`list_sessions` (`965-997`) 初次 `GET /session`（默认 limit=50，当前约 25.7KB 安全）→ 有 `next_cursor` 时再请求 `GET /session?limit=200&cursor=...`（`979-981`）→ 当前 84KB，urllib close 必失败 → `invalid prokaryon page` / `GET /session: timed out` 一类 inventory 失败。`messages` (`1011-1018`) 的 `/session/{id}/message` 实测 1.83MB，也必失败。`status` (`956-963`) 已用 `busy_only=1`（467B，暂时安全）。 |
| `modules/模块i_EurekaProkaryon/wire/u0_client.py:129-133` | 通用 `urllib.request.urlopen`；`messages` (`191-203`) / `list_sessions` (`195-202`) 可传大 `limit` | 客户端库层面同样受影响；若调用 `messages(..., limit=200)` 或大 `list_sessions(limit=200)` 必现。 |
| `modules/模块0_核适配层/u0_kernel_adapter.py:384-392, 461-467, 685-687` | `urlopen` GET `/api/health`、`/healthz` | 当前响应小（2–3KB）安全；同机制，未来若变大也会命中。 |
| `modules/模块0_核适配层/kernel_guardian.py:1003-1013`、`1024-1030`、`1059-1065` | urllib no-proxy opener GET `/api/health`、`/session/status?busy_only=1` | 当前为小响应（busy_only=1），安全；`1054-1057` 注释记录了此前全量 `/session/status` ~74KB 触发 `IncompleteRead` 并因此改为 busy_only。 |
| `modules/模块0_核适配层/u0_http_bridge.py:4598-4605` | no-proxy opener GET `<kernel>/healthz`，仅 `read(65536)` | 当前健康响应 2.6KB，安全；该处实际是桥侧探活，不是大响应捕获者。 |
| `modules/模块i_EurekaProkaryon/session/router.py:4671-4673` | `http.client.HTTPConnection` + 显式 `Connection: close` GET `/healthz`（shard 租约聚合） | 当前 `/healthz` 小，安全；演示「显式 close」同类客户端。 |
| 任意 HTTP/1.0 客户端 / 显式 `Connection: close` 的 curl/http.client/其它脚本 | 任意 >64KiB JSON 端点 | 全部命中。 |

（`f34_hang_guard` 的 `opener` 与 `urllib.request.urlopen` 同属 `AbstractHTTPHandler.do_open`，都会设置 `Connection: close`；本报告 live 也已用 `urllib.request.build_opener(ProxyHandler({})).open` 复现。）

### 4.3 既有测试是否覆盖：盲区

**`modules/模块i_EurekaProkaryon/session/test_http_bounded_write.py` 未覆盖 `Connection: close` + >64KiB 的完整响应，属于测试盲区**：

- `test_http_bounded_write.py:30`：`_PAYLOAD_STRING = "x" * (2*1024*1024)`（2MB，确实 >64KiB）。
- `69-77`：`_open_slow_client` 发送 `GET /session/s1/message HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n`，**不带 `Connection: close`** → `parse_request` 后 `close_connection=False`；因此 `_write_body_bounded` 的分块循环正常执行，测试不会命中 `1415-1416` 的误判分支。
- `117-145`（R1）只断言 handler 线程数有界；`149-175`（R2）只断言慢读/弃连后线程在写超时窗口内回收。两者都不读取/校验完整响应体，也不测试 `Connection: close` 或 HTTP/1.0 的完整 body 交付。
- 因此该套件能全绿而缺陷存在；缺一条「同 URL/同大 body，`Connection: close` 客户端必须读到完整 `Content-Length` body」的回归用例。

---

## 五、回归引入点（git 只读判断）

执行的只读命令与结果：

```powershell
git rev-parse --is-inside-work-tree   # true
git rev-list --all --count            # 0
git log --all --oneline -5            # 无任何提交（当前分支 main 无 commits）
git log --oneline -5 -- modules/模块i_EurekaProkaryon/session/http_api.py  # fatal: branch 'main' does not have any commits yet
git log -S "_write_body_bounded" --oneline -- modules/模块i_EurekaProkaryon/session/http_api.py  # 同上
```

**结论：git 回归引入点 = 当前不可判定**（仓库当前无任何 commit，全部文件为 untracked；git 历史不覆盖 `http_api.py`）。

旁证（非 git 证明，仅作线索，明确标注推断）：
- `http_api.py:883-897`、`1404-1407` 注释把 `_write_body_bounded` / 有界写归因于 **2026-12-12 事故修复**。
- 冻结快照 `phaseC/F_frozen/modules/模块i_EurekaProkaryon/session/http_api.py` 与 `modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/src/session/http_api.py` 中未检出 `_write_body_bounded` / `_WIRE_CHUNK_BYTES`（`grep` 仅命中当前 `modules/.../session/http_api.py`），说明该函数不是早期基线已有，而是在 2026-12-11 冻结快照之后加入；结合注释可推测引入于 2026-12-12 有界写修复，但**无法从 git 证实具体 commit/作者/时间**。

---

## 六、同源隐患与修复方向（仅分析，不改码）

### 6.1 其他写响应路径检查

| 路径 | 位置 | 是否有同型 `close_connection` 误判 |
|---|---|---|
| `_send_empty` | `http_api.py:1444-1449` | **否**：直接 `send_response` + `Content-Length: 0` + `flush`，无 `close_connection` 预判；空体不受影响。 |
| `_send_sse_saturated` | `http_api.py:1472-1495` | **否**：小 JSON 直接 `wfile.write`，只在写异常时把 `close_connection=True`；没有循环预判。 |
| `_emit_sse_error_frame` | `http_api.py:1451-1470` | **否**：小错误帧直写，`except OSError` 静默返回；无 close 预判。 |
| `_serve_sse` | `http_api.py:2573-2685` | **否**：流式 `wfile.write(frame)`，不经过 `_write_body_bounded`；不使用 `if self.close_connection: raise` 的分块逻辑。 |
| `_handle_mcp_artifact` | `http_api.py:2300-2310` | **非同一误判，但另有同源写隐患**：对大 artifact 直接 `self.wfile.write(raw)`，既未分块也未在该分支设置写超时（写超时仅 `_send_json` 设置）；慢读/大 artifact 有阻塞风险。不是本次 `close_connection` 截断，但属于 2026-12-12 有界写未覆盖的旁路。 |
| `mcp_hub.py` 自带 server `_send_json` / `_send_bytes` | `mcp_hub.py:1012-1048` | **否**（另一 server）：直接写，不复用 `_write_body_bounded`，无 close 预判；仅 `except` 时置 close_connection。 |
| 其它 `wfile.write(frame)`（SSE 心跳/帧） | `http_api.py:2611,2663,2684` | 流式 SSE 路径，无该预判。 |

### 6.2 正确修法方向（分析，不实施）

1. **不要用 `self.close_connection` 判断 mid-response 断连**。该字段是「响应后关闭连接」标志；从 `_write_body_bounded` 的分块循环移除 `if self.close_connection: raise ...` 检查，让健康 `Connection: close` 请求正常写完 body 后，由 `BaseHTTPRequestHandler` 在响应结束后统一关闭连接。
2. 真正断连/慢读保护继续依赖既有的：
   - `_send_json` 前的 `self.connection.settimeout(self._write_timeout_s())`（`1423-1426`）；
   - 循环内的 `wfile.write` 抛出的 `BrokenPipeError` / `ConnectionResetError` / `socket.timeout` / `OSError`；
   - 如需主动探测，可复用 `_Handler._connection_gone(self.connection)`（`2726-2741`）或等价实现，但需注意其语义（select+MSG_PEEK）与 HTTP/1.1 半关闭配置，不能在正常 close 客户端上误判。
3. 保留 64KiB 分块 + 写超时（解决 2026-12-12 慢读阻塞事故的承重部分），仅删除错误的前置 `close_connection` 判定。
4. 失败可观测性：`_send_json` 当前在已发 200/Content-Length 后捕获写异常仅置 `close_connection=True` 无日志；建议至少记录一次性写失败计数/日志，避免静默截断只表现为客户端 `IncompleteRead`（这属于后续可观测性改进，非本缺陷唯一根因）。
5. 回归测试（入库方向）：构造真 socket 服务，`Connection: close` + body >64KiB（以及 HTTP/1.0），断言客户端读到完整 `Content-Length` body；同时保留 keep-alive 绿对照和慢读/弃连超时用例（`test_http_bounded_write.py` 现有 R1/R2）。先用当前代码跑出 RED（0 字节）再修后 GREEN。

---

## 七、红归因锚三件套

```yaml
red_attribution_anchor:
  defect_stack:
    - "live 客户端异常原文：IncompleteRead(0 bytes read, 65816 more expected)（GET /session?limit=152, urllib 默认 Connection: close；另 limit=153: 0/66207，limit=200: 0/84457，message limit=200: 0/1832041）"
    - "产品代码栈（按执行顺序）：http_api.py:1346-1347 protocol_version=HTTP/1.1；http_api.py:1409-1412 直接写分支因 65816>65536 不进入；http_api.py:1414-1416 首轮分块检查 self.close_connection（已由 stdlib parse_request 置 True）→ raise ConnectionResetError('connection closed mid-response')；http_api.py:1428-1431 此前已发送 200 + Content-Length；http_api.py:1433-1436 except (...) 吞掉异常并 return；http_api.py:1783-1821 为 GET /session 调用路径"
    - "stdlib 语义证据：D:/miniconda3/Lib/http/server.py:280,314,362-367（Connection: close → close_connection=True）；D:/miniconda3/Lib/urllib/request.py:1304（urllib 默认 headers['Connection']='close'）"
  log_line:
    - "历史系统侧日志（同型真实发生）：test_reports/archive/kernel_guardian_events.log.5.20261213T123918.164424200:2 → {\"ts\":\"2026-12-12 12:58:44,028\",\"event\":\"kernel_slow_unobservable\",\"port\":23336,\"reason\":\"status_unobservable:IncompleteRead: IncompleteRead(0 bytes read, 72475 more expected)\",\"deepHealth\":\"unknown\",\"policy\":\"slow_is_not_dead\"}（同文件多行 0 bytes read + 72–73KB expected）"
    - "本轮 live 探针日志（原始输出文件）：C:/Users/jopsa/AppData/Local/Temp/opencode/popper_http/compare.json（seq 9/10/13/14/17/18... IncompleteRead 0/N）；raw.json（173 bytes total, raw_body_bytes=0）；endpoints.json（1,832,041 more expected）"
  state_snapshot:
    - "请求：GET /session?limit=152 HTTP/1.1 + Host + Connection: close（raw socket，独立于 urllib）"
    - "响应：HTTP/1.1 200 OK；Content-Type: application/json; charset=utf-8；Content-Length: 65816；raw_total_bytes=173；raw_body_bytes=0"
    - "对照同一 URL/大小：keep-alive 与默认头 → 200，body_len=65816（完整）；对照同一 close 客户端 limit=1（小包 CL=547）→ body_len=547（完整）；对照同 close 客户端 limit=151（CL=65424 ≤65536）→ body_len=65424（完整）"
  attribution_argument:
    - "唯一分叉变量是 (1) 请求头 Connection: close/HTTP1.0 使 close_connection=True 与 (2) body 长度 >65536 使其进入分块循环；两者同时成立时在写 body 前触发 http_api.py:1415-1416 的 raise，并被 1433-1436 吞掉；三件套（live 异常 + 产品 file:line/stdlib 语义 + raw 状态快照与对照）共同排除客户端库、代理、慢读超时与网络偶发因素。"
```

### 归因二次验证（换视角自问）

- **会不会是 urllib 默认行为本身写坏了？** stdlib `urllib.request.AbstractHTTPHandler.do_open` 确实默认发送 `Connection: close`（`request.py:1304`），这是合法 HTTP/1.1 客户端行为；服务端契约应返回完整响应后关闭连接。且独立 raw socket（手工 `Connection: close`）与 `http.client` 显式 close 均复现 0 body；keep-alive 同 URL 完整返回 → 不是 urllib 客户端 bug，而是服务端对合法 close 请求的处理缺陷。
- **会不会是连接复用问题？** 每个探针请求均独立连接（http.client 每次新建、urllib 每次新建、raw socket 独立），无连接复用；失败仍在首包即现。
- **会不会是代理/环境问题？** 127.0.0.1 直连；`urllib.request.build_opener(ProxyHandler({})).open` 同样失败（200，0/84457），排除系统代理。
- **会不会是慢读/超时？** 失败响应耗时 100–600ms，远小于 timeout；异常类型是 `IncompleteRead` 而非 timeout；同一时刻 keep-alive 与默认头在 150–500ms 内完整读完。唯一一次 `limit=150` keep-alive 5s 超时为孤立瞬态，后续重测与同轮默认头正常，且 150 不是红样本。
- **会不会是 64KiB 阈值之外的动态响应大小漂移导致？** 两轮实测的普通响应 body 大小有几十字节漂移，但跨阈值样本（151/152、152/153）在 close/keep-alive 的对照中稳定复现；且 raw 0 body 与代码 `total > _WIRE_CHUNK_BYTES` 分支严格对应。
- **结论**：红归因完整；不是探针自身写坏。

---

## 八、遗留 / 当前不可判定项

1. **git 回归引入 commit/时间：当前不可判定**——仓库 `main` 无任何 commit（`git rev-list --all --count = 0`），无法用 git 历史证明引入点。仅能采信代码注释（2026-12-12 有界写事故修复）+ 冻结快照不含该函数的旁证，推测 2026-12-12 引入；具体 commit 不可考。
2. **`/session/status` 未来规模下的精确跨阈值会话数**：当前 live 响应 56,844 B（未超），历史注释称 1422 会话约 74KB；本轮未用多会话压测复现 `/session/status` 超 64KiB，仅确认其无默认上限、随会话数增长的结构性风险。
3. **`/session/{id}/state` 在极端 metadata 下是否可 >64KiB**：当前实测 1.6KB，未构造大 metadata 会话（只读约束下不创建会话），故仅标记当前未超、未证实存在超限样本。
4. **历史归档日志与当前代码的因果精确对应**：`test_reports/archive/...:2` 为 2026-12-12 的 `IncompleteRead(0 bytes read, 72475 more expected)`，与本次代码路径高度一致，但日志未记录 `Connection: close` 请求头与具体端点响应大小；作为同型系统侧旁证，不作为 git 引入点的证明。

---

## 九、只读合规声明

- 未修改 `modules/`、`cherry-studio-v1.9/`、`public/` 下任何文件；未重启/终止任何进程；未发送任何 POST；未干扰运行会话。
- 仅写入允许的临时脚本/JSON（`C:\Users\jopsa\AppData\Local\Temp\opencode\popper_http\**`）与本报告 `test_reports/popper_20261217/http_bug.md`。
- 对 live 内核全部为串行 `GET` 探测，总计 48 次（≤60 上限），每个脚本均带代码级 deadline、单请求 timeout 与 max_requests。
