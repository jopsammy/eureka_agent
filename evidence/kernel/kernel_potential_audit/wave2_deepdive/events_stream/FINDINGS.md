# 第 2 波深挖 · 事件与流式面（events_stream）FINDINGS

> 中层 A 整合产物。两个叶：A1 流式语义（`ses_e1178cf5bffeDyiArNnW9A15U4`）、A2 事件可靠性（`ses_e11787a1fffe2if7NZDPa02Y2a`）。
> 口径：叶独立取证 → 中层独立复核（复算 raw/DB、重点行核对、日志计数）→ 合并判定。**产品代码零改动**（已核 `modules/**` 自 20:00 后无写入）。
> 三值状态：主线 A = **已闭合**；主线 B 机制 = **已闭合**，B 的「必然触发流数」= **当前不可判定（环境相关）**。

---

## 一、结论速览

| 主线 | 一句话结论 | 判定类型 |
|---|---|---|
| A 流式语义 | 新核**已消费 provider 增量流**，但**执行面按契约只投一条全量 `part.text`**，`part.text.delta` 生产不可达；wave1「首token==终态」是**测量口径混同**，不是能力缺失 | **投影策略** + **器械假象** |
| B 事件丢失 | SSE 每 **50ms** 用**新建 TCP 连接**读事件（16.2 新端口/秒/流）→ 本机 ephemeral 端口耗尽 → `connect()` 抛 **10048** → 流断；**事件已落账、未送达** | **能力缺失** + **配置未启用**（无端口预算） |

两条主线交叉：B 的投递丢失之所以「像整个模型没回」，正是因为 A 的增量投影缺失——**任何一段落盘失败都表现为全空白**；改 A 不修 B，但能把「全丢」降级为「部分可见」。

---

## 二、主线 A：流式语义

### A-1 新核有没有消费增量流？——有（可执行证据）

假 SSE server（本地 5 块 / 约 60ms 间隔，零外呼）：

| 路径 | chunks | ttft_ms | latency_ms | text |
|---|---|---|---|---|
| `stream=True` | **5** | **112** | 417 | Hello world! |
| `stream=False`（消融） | 0 | 0 | 257 | Hello world! |

红先证（两跑）：反事实 `chunks == 1` → `AssertionError`（actual=5）；反事实 `ttft == latency` → `AssertionError`。
构造链实测：`__init__` 默认 False、`from_env` 默认 True、`from_provider_contract` 默认 True、`shard_worker.build_runner` 生产路径 True。
证据：`A1_streaming/logs/probe1.json`、`logs/probe1.stdout.log`。

### A-2 在哪一行累积？——runner 内部吞掉

- 累积容器 `content_parts`（`model_runner.py:609`）→ `content_parts.append(piece)`（`:718-721`）→ `"".join(content_parts)`（`:782`）。
- `ModelResponse`（`:110-133`）只暴露 `text / chunks / ttft_ms / latency_ms`，**没有任何 delta 出口**。

### A-3 投影时机：整轮结束才落一条

`execution._run_turn_model`（`:698-750`）→ `_append_assistant`（`:855-916`）：
- `message.assistant`（`:862-884`，data 里带 `chunks/ttft_ms/stream` 元数据）
- **一条全量** `part.text`（`:895-915`），条件是 `if response.text`
- `part.text.delta` 唯一写点 = `:718-731`，位于 `_run_turn_legacy`，仅 `runner=None`（生命周期测试）可达。

真机执行面探针（FakeEventPort，阻塞 300ms runner）：事件序列 `session.created → message.user → session.status → message.assistant → part.text → session.terminal`，`part.text=1 / part.text.delta=0`，`part.text` 时刻 = prompt+303ms（= 模型返回后）。证据 `logs/probe2.json`。

### A-4 契约依据：这是「有意设计」，且契约已与代码漂移

| 依据 | 位置 | 内容 |
|---|---|---|
| 模块架构契约 | `contracts/architecture_contract@1.json:43-57` | `durable_min_set` 7 类（不含 delta）；`forbidden_in_ledger` 明写「逐 token 流式片段（part.text.delta 仅保留给 runner=None 的生命周期测试合成路径，不属生产事件集）」 |
| 同上 | `:59-83` | `provider.protocol: 非流式`、`default_model: deepseek-v4-pro`、`turn_flow: 不逐 token churn` —— **与实现已漂移**（代码默认流式 + `deepseek-flash`） |
| proposed schema | `compat/proposed_schemas/prokaryon/event_envelope.schema.json:41-51,409-449` | enum 保留 `part.text.delta`，但标 `legacy/synthetic`、「非流式文本片段」 |
| 公共契约 | `public/schema/` | **无** prokaryon event envelope（仅有 `terminal_event.schema.json`） |
| 测试钉死 | `session/test_a1_model.py:242-244,262,629-633` | 等号断言「无 delta」 |

⇒ 判定：**「事件契约只允许一条 part」是契约层的有意选择**（不是“契约允许、代码忘了发”）；同时契约字面（非流式 / v4-pro）已落后于实现——改流式必须同批改契约与测试，不能私自发新类型（rules-3 / §4.12 纪律）。

### A-5 旧核的增量来自哪一层

旧核（opencode）在 `message.part.updated` / `message.part.delta` 上逐块发文本，前端按块渲染。wave1 探针 `_is_token`（`rig/probe_cell.py:107-116`）对旧核命中的是 `message.part.delta`，对新核命中的是 `part.text`（终值）——**同一字段跨核语义不同**。

### A-6 定量（独立复算，wave1 数据）

**首 token − 终态差（B3）**

| 核 | n | p50 | p95 | max | gap≈0 计数 |
|---|---|---|---|---|---|
| 旧核 | 21 | **927.4 ms** | 1180.0 | 1410.0 | 0/21 |
| 新核 | 21 | **0.0 ms** | 0.1 | 12.0 | 20/21 |

**若改增量，理论上首 token 可提前量 = `latency_ms − ttft_ms`（truth.db，169 条 assistant）**

| 分组 | n | chunks p50/p95/max | ttft p50/p95/max | latency p50/p95/max | 可提前量 p50/p95/max |
|---|---|---|---|---|---|
| `tool_intent=False`（短回复） | 75 | **1/1/1** | 778/1053.5/1206 | 778/1053.5/1207 | **0 / 12.3 / 28** |
| `tool_intent=True`（工具轮） | 94 | 76/335.8/395 | 1873.5/3353.4/4498 | 2657/4494.5/5469 | **424.5 / 1906.6 / 2248** |
| 全部 | 169 | 11/296.4/395 | 899/3146/4498 | 946/4279.8/5469 | 68 / 1538.8 / 2248 |

> **反直觉但关键**：短回复（`chunks=1`）改增量收益 ≈ 0 —— 用 B3「OK」做流式 A/B 必然得出「改了没效果」。收益面在工具轮/长回复。

### A-7 要对齐需改哪几个点

| # | 位置 | 改动 | 契约 |
|---|---|---|---|
| 1 | `model_runner.ModelRunner._chat_stream` | 增 `delta_sink` 回调（主循环内触发以保序），additive | 无 |
| 2 | `execution._run_turn_model` / `_append_assistant` | 先把 `message.assistant`（或建 part 归属）落地 → `port.append(part.text.delta)`；需 batching | 无 |
| 3 | `contracts/architecture_contract@1.json:43-57,77-83` | delta 移入生产集 + 修「非流式」表述 | 模块契约变更档 |
| 4 | `compat/proposed_schemas/prokaryon/event_envelope.schema.json` | 去 legacy 标注 | 若升公共契约 → **s0601 MINOR** |
| 5 | `u0_http_bridge.py:2007-2017` | `DELTA_EVENT_TYPES` 纳入新核 delta（或映射成 v1 名） | 桥侧 |
| 6 | `test_a1_model.py:262,629-633` 等 | 必然连带修改 | — |

投影 / 回放**无需改**：`projector.py:774-823` 已支持 delta 累积，`router.py:1003` 已有分支——只需回归。

---

## 三、主线 B：压力下事件丢失

### B-1 `WinError 10048` 的确切发生点：**客户端 connect 的本地源端口**

wave1 `new-kernel.err.log` 栈（行号可核）：

```
ui/server.py:159 do_GET
 → session/http_api.py:473 _dispatch → :758 _serve_sse
 → session/router.py:1055 fetch_events
 → session/event_port.py:331/355 urllib.request.urlopen
 → http/client.py:1003 connect → socket.py:849 sock.connect(sa)
 → OSError [WinError 10048]
```

`10048 = WSAEADDRINUSE` 出现在 `connect()`，在客户端语境下含义是**「无可用本地 ephemeral 源端口」**，不是 bind 冲突、不是 shard worker 故障、不是 gateway 停机（A2 实测断流期间 gateway 仍在服务、12 条里仍有 1 条正常拉取）。随后 `http_api.py:490 _send_json` 写已断开的 SSE → `ConnectionAbortedError 10053`。

复算计数：`10048 ×36`、`EUREKA_SHARD_DOWN ×12`、`10053 ×11`。

### B-2 关键分叉：**没写** 还是 **没送达**？——没送达

| 格 | 探针观测 | DB 对账 | 判定 |
|---|---|---|---|
| B3 | 53 尝试 / 21 有效 / 32 `no_first_token_or_terminal` | 32 invalid 中 **31 个** `message.assistant + part.text + session.terminal` 三件齐全；1 个真实 `model_network_error`（terminal 已落，无正文） | **没送达** |
| B8 | 53 尝试 / 9 有效 / 44 `no_terminal` | 44 中 **35 个**三件齐全（terminal 在 +3.7~8.6s 已落账）；**3 个**仅 terminal；**6 个**配对失败 | **35/44 没送达**；6 个 **UNDECIDABLE** |
| 全局 | — | `message.user : session.terminal = 160 : 160`（100% 配对） | 写入链未丢 |

⇒ **明确否定「事件没写」**；故障在投影通道（SSE）投递。A2 的 B8 时序对齐用「行 ts − session.created ≈ 17.6~19.8s」窄带（B8 每轮约 17.5s），对不上者一律 UNDECIDABLE，未猜。证据 `A2_eventloss/logs/_b3_recon.txt`、`_b8_alignment2.json`（35/3/6）。

### B-3 端口 × 连接生命周期：机制与公式

| 量 | 实测值 | 来源 |
|---|---|---|
| 本机 TCP 动态端口范围 | **1024–15000（13977）**，排除 662 → 可用 **13315** | `netsh int ipv4 show dynamicport tcp`（**非系统默认 49152–65535**） |
| TIME_WAIT | **120.1s**（`TcpTimedWaitDelay` 未设 = 默认 120） | 进程内实测 `ports.json` |
| 有效端口上限 | **≈12330** | 首次 10048 时的去重本地端口数 |
| 单流连接率 | **r = 16.22 新端口/秒** | 1 条 idle SSE 7.58s 内 123 个去重端口 |
| 整机可持续连接率 | **C = N_eff/T ≈ 102.7/s** | — |
| 可持续 SSE 流数 | **M\* = C/r ≈ 6.33**（第 7 条越界） | — |
| 全局订阅放大 | S=50 → **220.92/s（13.6×）**，1.49s 断 | `run_globalfan50/result.json` |

`t* = N_free / (M × 16.22)`：M=6→127s、M=7→109s、M=12→63s、M=14→54s。
**因此「N=50 空会话 + 45 次 run」的放大路径有两条**：① 每次 attempt 开一条 per-session SSE（S 条并存 ≈ 每 tick S 次连接）；② 若存在全局订阅，单条流每 tick 就产生 S 次连接（13.6× 实测）。空会话本身不产端口，**但会让全局订阅者的每 tick 连接数按 S 增长**。

### B-4 归属：产品缺陷为主，容量参数为放大器，采样器械非主因

| 源 | 贡献 | 依据 |
|---|---|---|
| **产品设计**（每轮 fetch 新建连接、50ms 轮询） | 机制上 **100%**（必要且主要原因） | 16.22/s 单流实测 + 代码栈 |
| **容量参数**（无出站端口预算/SSE 流上限；端口范围被改小；生产常态 10–14 条流已 1.6–2.2× 超载） | 主要**放大器** | 生产快照：ESTABLISHED→23336 = 10/10/13；TW→gateway 5s +897 |
| **wave1 探针**（`--num-shards 3`） | **≈6.7%–9%** | 单会话只有一次 fetch，shard 数不放大连接数；但并存 attempt 数放大总流数 |

**可复现最小条件**：`M≥7 条 per-session 空闲 SSE` × 每 0.05s 一次 `fetch_events` × 本机动态端口 13977 / TIME_WAIT 120s → `t*=12330/(16.22·M)` 秒触发；池被他人占用时按剩余端口同比例提前（本机实测 1 条流 7.4s 即触发）。

### B-5 环境混淆（必须登记）

- 本机动态端口范围是 **1024–15000**（非默认），可用端口比默认少 ~40%；且 wave1 期间**生产共享实例（pid 9712@23336 + bridge）已长期持 10–14 条 SSE** → 端口池长期贴顶。
- 后果：A2 的 **live 基线「1 条流不出现 10048」这一原始 RED 前提在当前机器上不成立**（实测 1 条流 7.42s 即断）。A2 如实登记并改用可区分判据（1 流基线 vs 12 流饱和 vs 50 会话全局扇出）完成先红后证，**未把 BLOCKED/前提不成立写成产品绿**。
- 因此 `M*≈6.33` 是**清空假设下的下界估计**；「必然触发的流数」= **当前不可判定（环境相关）**。机制本身（连接率、公式、10048 点、写而未达）已闭合。

### B-6 修复面（判定与风险，不改码）

| 优先级 | 位置 | 改动 | 契约 |
|---|---|---|---|
| P0 护栏 | `http_api._serve_sse` 入口 | SSE 流数上限 = `floor(N_eff/(T·r)) − 余量`，超限 `503 + Retry-After` | 无 |
| P0 根治 | `event_port.GatewayEventPort._get` | 复用 `http.client.HTTPConnection` keep-alive（或同进程直读），端口消耗→~0 | 无（帧形不变） |
| P1 | `http_api._serve_sse` 循环 | 订阅唤醒/长轮询替代 50ms 忙轮询 | 需重钉不丢帧 + seq 连续 + Last-Event-ID |
| P1 | `router.fetch_events_multi` | 单次批量查询/服务端合并，消除 O(S) 扇出 | 无 |
| P2 | `event_port._get` + 错误码 | 拆读写语义 + 新码 `EUREKA_EVENT_READ_UNAVAILABLE`；流内发显式 error 帧 | **s0601 MINOR** |
| P2 | `u0_capacity_params.py` | 增「出站 ephemeral 端口预算 → SSE 流上限」 | 无 |

---

## 四、残差 / 未判定

1. 前端（Cherry renderer / 模块8）能否渲染增量文本 —— 未做端到端注入取证（属桥/渲染叶）。
2. 增量上线后的真实收益是否等于 `ttft` 理论值 —— 投影→SSE→前端每帧延迟未实测。
3. 桥对 `part.text.delta` 的落点决策（映射 / 加入丢帧集 / 直通） —— 需桥 owner 裁决；A-11 仅静态定位。
4. B8 有 6/44 无法与 DB 聚合配对 —— UNDECIDABLE，未猜。
5. wave1 当时共享实例的 SSE 订阅条数不可回溯 —— 用当前生产快照代替。
6. 「必然触发流数 M\*」依赖同机其他实例占用 —— 环境相关，当前不可判定（清空假设下 ≈6.33）。

---

## 五、证据索引

```
wave2_deepdive/events_stream/
  FINDINGS.md / findings.json / cleanup.json
  A1_streaming/  EVIDENCE.md · findings_A1.json · cleanup.json
                 probe1_fake_sse.py / probe2_turn_events.py / probe3_projector_delta.py / probe4_truthdb_quant.py
                 logs/{probe1..4}.json · logs/rerun_*.stdout.log
  A2_eventloss/  EVIDENCE.md · findings_A2.json · ports.json · cleanup.json
                 probes/probe_a2_eventloss.py
                 logs/run_baseline{,2}/ · logs/run_saturate/ · logs/run_globalfan50/
                 logs/adapter_*/（F40 九件证据）· logs/_b3_recon.txt · logs/_b8_alignment2.json
                 logs/_urllib_conn_proof.txt · logs/prod_shared_snapshot.json · logs/_log_scan.txt
```

关键复算命令（只读、可复现）：

```powershell
# B3 两核 gap
python -c "..."            # 见 A1_streaming/probe4_truthdb_quant.py 内 gaps()
# 逐会话对账
python A2_eventloss/probes/probe_a2_eventloss.py --mode reconcile   # 或直接读 logs/_b3_recon.txt
# wave1 错误计数
Select-String -Path wave1_baseline\logs\new-kernel.err.log -Pattern "10048" -AllMatches
```
