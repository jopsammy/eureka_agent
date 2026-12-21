# Leaf-T（只读测量叶）— 核+桥 响应延迟 · 第二波 工具/子代理 往返实测

- 断面时间：2026-12-01 17:12（本机）
- 核：`127.0.0.1:23336`（活体 pid **18652**，`Get-NetTCPConnection` 实测）；桥：`127.0.0.1:8770`（pid **39292**）。
- 模型固定 `deepseek-flash` / provider `Cherry-deepseek`；密钥只从环境/opencode.json 只读，未打印/落盘。
- 只读：未改任何产品代码；未重启/未 kill 共享进程；仅在本目录写探针与证据。
- **声明**：本文件是叶的自建结论（探针/指标均自建），已按元纪律请求独立复核；本叶不宣称整体闭合。

> 源码事实锚（先读后测）：`execution.py:1729-1736` 先对全部 tool_call 落 `tool.call`，`:1739-1758` 才 `dispatch_tool`（bash=`builtin_tools.py::_run_bash` `shell=True`），`:1761-1768` 回填 `tool.result`；`router.py:240-248` `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 默认 0.5s；`builtin_tools.py:1282-1294` task 默认 async 臂（创建+prompt 后立即返回、父在 `execution.py:1764-1765` 的 `_await_async_task` 等 child 终态再回填 tool.result）。

---

## 交付 1：工具调用往返分段表（bash echo hi，n=5）

证据：`run_tools_n5/tools.json`；诊断：`run_diag/delivery_diag.json`、`run_diag/db_vs_api_diag.json`。

### 1.1 服务端 appended_at_ms 归因（相对 t_send，ms）

| 段 | n | mean | p50 | p95 | min | max |
|---|---|---|---|---|---|---|
| turn1 模型 TTFT（首流式 part） | 3 | 654.3 | 749.7 | 810.1 | 396.4 | 816.8 |
| turn1 模型 TTFT（assistant.ttft_ms 字段） | 5 | 647.4 | 719.0 | 802.6 | 378 | 819 |
| turn1 模型完成（t_send→a1.appended，含 reasoning） | 5 | 1481.9 | 1186.7 | 2808.1 | 701.9 | 3154.4 |
| tool.call appended（≈a1） | 5 | 1486.7 | 1188.7 | 2812.7 | 707.9 | 3159.4 |
| **工具执行段 = tool.result − tool.call** | 5 | 61.8 | **51.0** | 84.0 | 49 | 87 |
| turn2 模型（tool.result→a2 完成） | 5 | 738.4 | 688.0 | 943.0 | 566 | 973 |
| turn2 模型 TTFT（首流式 part） | 5 | 742.4 | 691.0 | 946.0 | 569 | 976 |
| **端到端 E2E（t_send→turn2 完成）** | 5 | 2286.9 | 1804.7 | 3716.3 | 1482.9 | 4033.4 |

### 1.2 客户端逐帧投递量化（recv_epoch − appended_at_ms，ms）

| 帧 | n | mean | p50 | p95 | min | max |
|---|---|---|---|---|---|---|
| turn1 message.assistant | 5 | 23.2 | 11.4 | 49.2 | 6.3 | 52.3 |
| tool.call | 5 | 97.6 | 98.1 | 124.2 | 67.0 | 128.3 |
| **tool.result** | 5 | 766.5 | **725.4** | 970.6 | 577.6 | 997.7 |

### 1.3 帧序硬事实（证实 tool.call 早于执行）
- `message.assistant(turn1).appended < tool.call.appended`：**5/5 成立**。
- `tool.call.appended < tool.result.appended`：**5/5 成立**；二者间隔即执行段 = **49–87ms（p50 51）= bash spawn**。
- 结论：`tool.call` 在“执行之前”落账被实测帧序证实（ledger 层）；客户端首见 tool.call 约 +98ms（早于 tool.result 投递，但已晚于 51ms 的服务端执行窗口——因 SSE ≈50ms 轮询 + 投递）。

### 1.4 hotspot 判定
- **shell 执行本身不是热点**：51ms p50。
- **墙钟主导 = 模型生成（固有约束）**：turn1（含 reasoning）p50 1187ms、最高 3154ms；turn2 p50 688ms。
- **但存在一个清晰“投递路径”热点**：`tool.result` 客户端可见延迟 **p50 725ms / p95 971ms**，且该值 ≈ `turn2 模型时长 + ~20ms`（逐轮验证：i0 669.6≈642、i1 862≈823、i2 997.7≈973、i3 725≈688、i4 577.6≈566）→ **工具结果卡只在“下一轮模型答完”时才被一次性投递到客户端**。
- **双通道归因（`diag_db.py`）**：`tool.result` 已在 truth DB 物理可见于 appended+~50ms（`db_first=1771ms ≈ appended`），而 API/SSE 首见在 `~2588ms`；`diag_delivery.py` 的新鲜 GET 也迟迟取不到（与 SSE 同延迟）。⇒ **事件已落库、API 读取在后续回合期间被饥饿**，非写入延迟。
- **未决（超出只读叶）**：具体阻塞根因（哪个锁/线程/端口序列化）未定位；按证据疑为 `router.port.fetch_events → shard gateway GET` 在该会话 turn 执行期间被饿死。留证据供后续面定位。

---

## 交付 2：subagent(task) 往返分段表（n=3，task 触发 3/3）

证据：`run_subagent_n3/subagent.json`。

| 段 | n | mean | p50 | p95 | min | max |
|---|---|---|---|---|---|---|
| 父 turn1（t_send→task 调用 a1） | 3 | — | ~1720 | — | 1639 | 1902 |
| **child_created（t_send→child session.created，DB 真相）** | 3 | 1766.5 | 1729.7 | 1891.2 | 1660.8 | 1909.1 |
| **child 首 token（from child created）** | 3 | 936.7 | 1080.0 | 1213.2 | 502 | 1228 |
| child run（created→terminal） | 3 | 1777.0 | 1822.0 | 2229.7 | 1234 | 2275 |
| child terminal（from send） | 3 | 3543.5 | 3482.8 | 3952.5 | 3143.1 | 4004.7 |
| parent 恢复（child terminal→父 a2） | 3 | 851.7 | 664.0 | 1227.4 | 601 | 1290 |
| **child 可见延迟（DB created→`GET /session` 列表首见）** | 3 | 540.0 | **576.8** | 664.1 | 369.3 | 673.8 |
| task tool.call 投递（client recv−app） | 3 | 1866.6 | 1966.9 | 2297.8 | 1298.2 | 2334.6 |
| task tool.result 投递（client recv−app） | 3 | 736.8 | 656.7 | 1030.5 | 481.6 | 1072.0 |
| 父 turn2 投递 | 3 | 26.0 | 12.3 | 52.5 | 8.8 | 57.0 |

### 2.1 hotspot 判定
- **child 可见延迟 p50 576ms / p95 664ms（369–674ms）≈ `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 默认 0.5s 节流**（`router.py:243-248`）——实测证实约等于该节流上界。该量是“左栏/委派区列表”可见延迟，**不阻塞父回合恢复**（父恢复靠 `_await_async_task` 直接查 child 状态：child terminal→父 a2 p50 664ms = 父 turn2 模型时延）。
- **可下调的证据化建议**：把 `EUREKA_ROUTER_DISCOVERY_INTERVAL_S` 从 0.5 → **0.1–0.2s**，可把列表可见延迟压到 ≈0.1–0.2s（下界受 30ms 轮询 + GET 开销）；代价 = 每 shard `GET /session` 由 ~2/s 升至 ~5–10/s。**净收益建议**：若目标 <0.3s 可见则下调；否则维持 0.5s（属 UI 展示量，非核心链）。
- **同类投递饥饿**：`task` 的 `tool.call` 投递 p50 1967ms（父 turn 忙/等 child 期间，call 卡到接近 child 末态才到客户端），`tool.result(task)` p50 657ms — 与交付 1 的投递饥饿同源。

---

## 交付 3：P0 回归（当前共享栈 23336，端到端）

证据：`run_p0/p0.json`。三值：`tool` / `delegation` / `long` 均 **PASS（4/4 checks）**。

| 场景 | ①终止 | ②token | ③工具卡 | ④流式 | 三值 |
|---|---|---|---|---|---|
| tool（bash） | `completed`（无 error） | usage total 47296/47339，completion 162/2 | bash call(有 arguments)+result(ok,有 content) | 7 个流式 part，首可见 1249ms ≪ 总 2843ms（0.44） | **PASS** |
| delegation（task） | `completed` | total 47318/47396，completion 168/2 | task call(有 input)+result(ok,有输出) | 5 part，首可见 1177ms ≪ 总 3443ms（0.34） | **PASS** |
| long（长答强化流式） | `completed` | total 47504，completion 377 | —（无工具，n/a） | 17 part，首可见 947ms ≪ 总 3027ms（0.31） | **PASS** |

> **口径注**：核原生 `session.terminal.reason ∈ {interrupted, completed, failed}`（`event_port.py:39`）；本探针直连 23336 读核真相，success = `completed`。spec 所述 `run_completed` 属桥/opencode-compat 侧映射名（0 处出现于核源码），未在本叶测量桥侧映射（见未决）。

---

## 未做 / 未决
1. `tool.result` API 读取饥饿的**根因**（锁/线程/序列化点）未定位——本叶只读、只给证据+判定；建议后续面按 `run_diag/*` 复现。
2. 桥 8770 → opencode-compat 的 `session.terminal` reason 映射（`completed`→`run_completed`）未实测（本叶只测核 23336）。
3. 未做跨会话/多并发下的投递饥饿放大验证（单会话串行测量）。
4. `probe_p0.py` 的 delegation 场景 DB `child_sid` 查找窗口（最近 500 条 session.created）未命中（不影响 P0 判定；child 分段已在交付 2 用 `run_subagent_n3` 完成）。
5. 目录内 `leafT_probe.py`/`recon.py`/`_*.py`/`run-smoke/`/`run-tool/` 非本叶本次产出（疑似上一 attempt 残留），**未改动**。

## 证据清单（本叶本次产出）
- 脚本：`probe_tools.py`（交付1）、`probe_subagent.py`（交付2）、`probe_p0.py`（交付3）、`diag_delivery.py`/`diag_db.py`（投递饥饿双通道诊断）、`aggregate.py`（聚合）、`_db_probe.py`/`_q_term.py`（只读 DB 结构/终结 reason）。
- 原始：`run_tools_n5/tools.json`、`run_subagent_n3/subagent.json`、`run_p0/p0.json`、`run_diag/delivery_diag.json`、`run_diag/db_vs_api_diag.json`、`run_smoke_tool/*`、`run_smoke_subagent/*`。
- 所有 run 均在代码级 ≤120s / 单案 deadline 内完成；avail 未低于 6144MB（未触发停手）。

## 已召回
- 本叶已显式加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）并按角色读 `references/leaf.md` 执行；召回块向下随本交付一并声明与传递。本叶自建结论请求独立复核，不自证整体闭合。
