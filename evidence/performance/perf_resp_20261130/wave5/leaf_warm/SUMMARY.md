# Wave-5 GUI 思考首现延迟 — 暖/冷真机测量（leaf_warm）

- 测量叶（只读）：CDP 真机，未改任何产品代码 / 未重启、未 kill 任何进程。
- 运行栈：vite 5173 / CDP 9333 / api 23334 / 共享核 23336 / 桥 8770；页面 `http://127.0.0.1:5173/#/agents`。
- 真实 provider：`deepseek-flash`（密钥未打印、未落盘）。
- 时间基准：`t0 = 点击发送瞬间` 的页面 `performance.now()`；DOM 指标按“每个新 assistant 消息（发送前未标记的节点）”作用域取值；SSE 用 fetch-tee 解析 `data:` 流。

## 一、测量方法（提交可靠性）

- 空闲门：`[aria-label="发送"]` 存在 且 无 `[aria-label="停止"]` 且 textarea 为空，且连续 0.55s 稳定。
- 填文：CDP `Input.insertText`（真实输入管线）+ 原生 setter 兜底；填后轮询 `发送` 的 `aria-disabled` 至 false（最长 10s）——修复了“终态丢失后 composer 被判定仍在生成”导致的点击被吞（`send_locked`）。
- 提交确认：点击 `发送` 后 textarea 被清空即判定已提交；失败回退 `Enter(CDP)` → `Enter(JS)`。
- 单轮失败：清空输入、等待解锁，同提示词最多重试 3 次；仍失败则如实记为 `provider_error` / `submit_failed`，不伪造。
- 代码级时限：单轮 `max_s=18~22s`，整轮 `deadline=285~290s`；资源门 `avail>=6144MB`。本轮 `avail` 全程 6.7~13.7GB。

## 二、cold 复核（新建会话，n=3）—— 证据 `cold.json`

| # | first_think(ms) | sse reasoning-start(ms) | sse text-start(ms) | 答案DOM(ms) | 增量 reasoning/text 块 |
|---|---|---|---|---|---|
| 1 | 716 | 653 | 1003 | 1208 | 9 / 9 |
| 2 | 923 | 669 | 1412 | 1758 | 8 / 8 |
| 3 | 1044 | 639 | 2418 | 2656 | 9 / 9 |

统计（n=3，3/3 提交成功、0 失败）：
- first_think: p50=923, p95=1044, min=716, max=1044
- sse reasoning-start: p50=653, p95=669, min=639, max=669
- sse text-start: p50=1412, p95=2418, min=1003, max=2418
- 结论：3/3 first_think **显著早于** text_start（差 287 / 489 / 1374 ms）；思考容器首现均在 reasoning-start 后约 60~400ms。

## 三、warm 测量（同一会话，n=10 有效轮）—— 证据 `warm_n10_same_session.json`

同一会话连续发送，收集到 **10 个有效暖轮**（另 6 轮 `fetch failed` provider_error、1 轮 no_content；提交失败 0）。

| idx | first_think | reasoning-start | text-start | 答案DOM | reasoning/text 增量块 |
|---|---|---|---|---|---|
| warm-4 | 3616 | 3562 | 5502 | 5894 | 8 / 8 |
| warm-5 | 1656 | 1562 | 2215 | 2818 | 9 / 7 |
| warm-6 | 3390 | 3307 | 5018 | 5201 | 9 / 9 |
| warm-7 | (未捕获) | 3732 | 3926 | 4534 | 14 / 18 |
| warm-8 | N/A(无推理) | - | 1178 | 1315 | 0 / 18 |
| warm-9 | 3343 | 3268 | 4024 | 4179 | 8 / 8 |
| warm-13 | 709 | 445 | 2140 | 2323 | 12 / 11 |
| warm-14 | N/A(无推理) | - | 3115 | 3408 | 0 / 18 |
| warm-15 | N/A(无推理) | - | 3359 | 3885 | 0 / 24 |
| warm-16 | (未捕获) | 9463 | 9950 | 12624 | 24 / 36 |

字段级统计（同一会话）：
- first_think（n=5，其余 3 轮无 reasoning、2 轮容器被批处理未捕获）: p50=3343, p95=3616, min=709, max=3616
- sse reasoning-start（n=7）: p50=3307, p95=9463, min=445, max=9463
- sse text-start（n=10）: p50=3359, p95=9950, min=1178, max=9950
- 增量性：reasoning-delta 8~24 块、text-delta 7~36 块；DOM 侧思考/答案文本分步增长。
- 5 个被捕获的 first_think 全部 **早于** text_start（差值 559~1886ms）；first_think 相对 reasoning-start 的渲染滞后约 54~264ms。

补充：另有一次连续纯净窗（4 轮全成功，`warm_clean_window.json`），延迟更一致、波动更小，佐证修复在暖态同样生效：
- first_think(n=4): p50=1548, min=1491, max=1618；reasoning-start p50=1477；text-start p50=2356；
- 4/4 均 first_think < text_start（早 763~1076ms），渲染滞后 40~112ms。

## 四、增量性结论（PASS）

SSE 层 reasoning / text 均以多块 `*-delta` 连续推进（非整段一次性）；DOM 思考文本与答案 markdown 长度分步增长。思考块在流式态可见（`first_think_visible_all=true`），符合修复意图。

## 五、三值结论

| 项 | 结果 | 说明 |
|---|---|---|
| cold n>=3 且 first_think 显著早于 text_start | **PASS** | n=3，3/3，p50 923 vs 1412 |
| warm 同一会话有效轮 n>=10 | **PASS** | 同一会话收集 10 个有效暖轮（提交失败 0） |
| warm “连续”≥10 轮 | **BLOCKED** | 共享核/桥 `fetch failed` 周期性波 + 终态事件偶发丢失；最长连续 6 轮（warm-4..9）；末次复跑 13/18 provider_error |
| 增量性（思考/答案分块推进） | **PASS** | SSE delta 块 8~36；DOM 分步增长 |
| 提交可靠性（每轮真正提交） | **PASS** | 末两次 run 提交失败 0；方法见 §一 |

说明：`BLOCKED` 仅指“连续 10 轮”这一形态受共享基础设施瞬时故障阻断，非产品红绿；`first_think 显著早于 text_start` 在所有成功捕获的冷/暖轮均成立。

## 六、失败轮与根因（如实记录）

- 早期 warm 大量 `submitted=false`：会话已进入子任务/脏态且 composer 残留输入，`ensure_idle` 不成立；刷新渲染层并新建干净会话后恢复。
- `send_locked`：回合终态（terminal 事件）偶发丢失，app 误判“仍在生成”、发送图标 `aria-disabled=true`；加入“填文后等待解锁（最长10s）”后提交失败归零。
- `provider_error`（`fetch failed` / `stream_processing_failed`）：共享桥终态投递不稳（桥 `/healthz` 计数 `terminalPumpGaveUp=2`、`terminalNativeUnavailable=90`、`sseWriteFailures=6`），周期性成波出现；最后复跑 13/18 失败。此为共享面问题，测量叶未重启/未干预。
- 环境事实：开始测量时 Electron 主窗处于**最小化**，rAF 仅 ~2/s 导致 DOM 渲染严重批处理、首现被推迟；恢复窗口（`ShowWindow(SW_RESTORE)`，非杀进程）后 rAF≈120/s，测量恢复代表性。

## 七、证据文件（均在 `wave5/leaf_warm/`）

- `cold.json` —— cold n=3 原始证据（权威）。
- `warm_n10_same_session.json` —— warm 同一会话 n=10 原始证据（权威）。
- `warm_clean_window.json` —— warm 连续纯净窗 n=4（佐证，延迟更稳）。
- `warm_runA_prefix_t0_DEPRECATED.json` —— 早期 t0 取点有偏（含负值），**不作为结论依据**。
- `_probe_warm.py` —— 本次测量探针（只读；t0=点击、限时限试、真实输入填文、SSE tee）。
- 其余 `_diag_* / _inspect_* / _shot_*` 为诊断过程留证。

## 八、边界与待独立复核

- 本叶只做测量：未改产品代码 / 未改契约 / 未重启共享核桥 / 未写 current-note。
- 测量数据与结论由本叶自建脚本产出，属自建指标；**请独立方按上述证据 JSON 盲复算 p50/p95/first_think<text_start 与增量块数**。
