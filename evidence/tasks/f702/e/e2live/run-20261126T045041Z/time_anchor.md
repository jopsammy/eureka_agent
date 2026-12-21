# E2 补测叶 — 时间锚定义（live 首可见）

> 证据根：`test_reports/f702/e/e2live/run-20261126T045041Z/`
> 时钟域：**客户端进程 `time.monotonic()`**（同一进程采集 submit / accept / 帧接收），与核 `appended_at_ms`
> （epoch 毫秒，来自 truth DB）分开，**不混算跨域差值**；涉及 TTFT 归一化时只用**时长**（`ttft_ms`，域无关）。

## 一、客户端锚点（本进程 monotonic）

| 锚 | 定义 | 含义 |
|---|---|---|
| `t_submit` | 发 `POST /api/session/:id/prompt` **前瞬间** | 「prompt 受理」起点 |
| `t_accept` | 该 POST **返回**瞬间 | 服务端已受理 |
| `t_first_text` | 首个 `session.next.text.started` **或** `session.next.text.delta` 帧被客户端**收到**（仅认 `data.sessionID == 本会话 id` 的帧） | 首可见文本 |
| `t_ended` | 首个 `session.next.text.ended` 帧被客户端收到 | 终态文本 |

派生：
- **锚 A（任务书字面）= `t_first_text − t_submit`**：prompt 受理 → 首个文本帧被客户端收到。**含 provider TTFT**。
- **锚 B = `t_first_text − t_accept`**：受理返回 → 首个文本帧。

## 二、核真相锚点（truth DB `event` 表；epoch ms，同源内部一致）

| 量 | 取法 |
|---|---|
| `user_appended_ms` | `message.user` 行 `appended_at_ms` |
| `ttft_ms` | `message.assistant.data.ttft_ms`（模型首 token 时长，域无关） |
| `first_durable_appended_ms` | 首条 `part.text*`（`part.text.started` / `part.text.delta` / `part.text`）行 `appended_at_ms` |

派生：
- **锚 C（prereg 指标，核侧）= `first_durable − (user_appended + ttft_ms)`**：TTFT → 首 durable 文本（核内）。
- **锚 D = `first_durable − user_appended`**：prompt 受理 → 首 durable 文本（核内，含 TTFT）。
- **锚 C′（bridge-visible，prereg 的「bridge-visible」口径落点）= 锚 A − `ttft_ms`**：TTFT → 首个文本帧**被客户端收到**（含桥 A3 映射 + 合并泵 + 网络）。

## 三、e2live 的采集修正（必读，影响判读）

1. **SSE 读取用原始 socket + 自管缓冲**：桥空档心跳间隔默认 15s（`EUREKA_BRIDGE_SSE_CLIENT_CHECK_INTERVAL_MS`），
   `http.client` 的 5s 读超时会在长 TTFT 空档触发并破坏缓冲读、提前收尾；原始 `recv` 短超时可安全重试且及时响应 deadline。
2. **按会话过滤**：桥对 `/api/event?session_id=` 的**原始 durable 透传**存在跨会话帧泄漏（实证：新会话 SSE 会收到前序会话 `part.text` 帧）；
   `session.next.text.*` 映射帧携带 `data.sessionID`，本叶**只认本会话 id** 的映射帧作首可见锚；durable 计数**一律以 truth DB 按 sid** 为准。
   （注：该泄漏是桥的既有行为，属残余观察，不属产品改动范围；本叶以过滤规避，不影响结论。）

## 四、为何 424.5ms 阈值落在锚 C′（而非锚 A）

- 锚 A 含 provider **TTFT/预填充**——本环境 eureka system prompt 使 `prompt_tokens≈1736`，TTFT p50 ≈ 3.2–3.4s，
  任何 LLM 的 TTFT 都远超 424.5ms，故 424.5ms **不可能是**含 TTFT 的绝对时延。
- E2 `prereg.json` 明确度量为 **「first-token(TTFT) → first durable/bridge-visible text」**；本叶据此：
  **主判 = 锚 C′（client, TTFT-normalized）**；**次判 = 锚 C（kernel durable）**；**锚 A（字面）单列报告并归因**。
