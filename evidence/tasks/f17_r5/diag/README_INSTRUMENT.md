# 器械读法注记（E-R5-1，2026-10-06）

## 结论卡

- **桥 `/api/event` 响应框架 = HTTP/1.0 + 无 `Content-Length` + 无 chunked（body-until-EOF）**。
- **`requests.iter_content` 不能增量读该形态**：`read(amt)` 阻塞至缓冲满/EOF，小帧（`server.connected`/事件帧）永不单独产出 ⇒ **「零帧」为器械假红**。
- **判据**：观测该端点（或任何无长度/无 chunked 流式端点）**必须用增量读器**。
  - ✅ httpx：`iter_bytes()` / `aiter_lines()`
  - ✅ raw socket / undici（fetch body reader）
  - ❌ `requests.iter_content`（恒零帧，不得作判据）
- **阳性对照**：核直连 `/event` 为 `Transfer-Encoding: chunked` ⇒ requests 也可读（5 帧：server.connected+心跳）。**同一探针在两框架下行为分裂**。

## B1 探针资产读法注记（历史证据不重写，以此注记解读）

| 资产 | 读法 | 观测 | 解读 |
|---|---|---|---|
| `probe_event_path.py` | requests（桥 8777） | 0 帧 | 器械假红；不得判为桥缺陷 |
| `probe_event_ownership.py` | requests（桥 8777） | 0 帧 | 同上 |
| `probe_adapter_stream.py` | httpx `aiter`（直调适配器） | 60+ 帧 | 阳性对照（通道正常） |
| `probe_event_location.py` | requests（核直连，chunked） | 28 帧 | 阳性对照（框架差异反证） |

## 标准探针

`diag/sse_probe.py`（新增）：增量读 + 器械自检（零帧时退出码 2 并提示核对帧源）。
复算：`python diag/sse_probe.py --url http://127.0.0.1:8770/api/event --seconds 15`

## 决定性证据

- `diag/l6_trace.log`：写侧 trace（`QUEUE → WFILE write 88B → flush` 全通）。
- `diag/l7_ab.txt`：同桥同刻 A=requests **0 帧** / B=httpx **29 帧**（全回合）。
- `diag/l8_final.py`：共享桥 8770 httpx 0.16s 首帧。
