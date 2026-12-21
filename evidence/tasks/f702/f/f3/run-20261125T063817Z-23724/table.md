# F3 · S0 对照表（Madoka OFF 基线）

> 判据：F3 只作对照、**不判缺陷**（`face-checklist.md` FC6-F3；`topology.md §二 F3`）。本表仅为后续 ON 态 / F4 Baseline（面-E）提供对照基线。
> 运行 `run-20261125T063817Z-23724` · 装置 offset 68 / `EUREKA_ISOLATION=full` · 模型 `deepseek-flash` · 提示词集指纹 `eb1303d7…f3710`（N=6）· 状态：**Madoka OFF（chatbox，revision=1）**。

## 一、逐样本（单位 ms；n=6）

| 样本 | session | 文本可见 | 首字时延 | 完成时延 | 内核 latency_ms | 桥开销(首字−内核) | chunks | 回复首句 |
|---|---|---|---|---|---|---|---|---|
| p1 | ses_tbogx66… | 是 | 1334.6 | 1334.6 | 1248 | 86.6 | 6 | 1+1 等于 2。 |
| p2 | ses_lw4wej… | 是 | 992.1 | 992.0 | 936 | 56.1 | 24 | 二分查找是… |
| p3 | ses_3od6gc… | 是 | 1048.7 | 1048.7 | 1000 | 48.7 | 7 | 你好，今天也要加油哦！ |
| p4 | ses_fq57b2… | 是 | 1019.6 | 1019.6 | 964 | 55.6 | 14 | 1. 数组 / 2. 链表 / 3. 栈 |
| p5 | ses_wzztzu… | 是 | 1174.9 | 1174.9 | 1124 | 50.9 | 28 | HTTP 明文，HTTPS… |
| p6 | ses_pvslz2… | 是 | 1913.0 | 1913.0 | 1802 | 111.0 | 32 | 因为太阳光… |

## 二、汇总（OFF 基线）

| 指标 | 值 |
|---|---|
| N_plan / N_run | 6 / 6 |
| 文本可见率 | **1.0**（6/6） |
| 首字时延 p50 / p95 | **1111.8 / 1768.4** ms |
| 完成时延 p50 / p95 | **1111.8 / 1768.4** ms |
| 内核 latency_ms 范围 | 936 – 1802 |
| 桥层开销（首字−内核）范围 | 48.7 – 111.0 |

> 说明：短问答下文本在一次 flush 内到齐，故「首字≈完成」；`n=6` 时 p95 计算值≈max，仅作粗基线，不作统计显著性结论。

## 三、方法（可复算）

- 采样层 = **bridge SSE `GET /api/event?session_id=<sid>`**：`type=part.text` 且 `data.text` 非空 = 文本可见（首条）；`type=session.idle` 且 `sessionID` 匹配 = 完成。发送 = `POST /api/session/:sid/prompt`（`agent=eureka`，Madoka OFF）。
- 时间戳：同进程 `time.monotonic()`，`首字/完成 = 事件到达 − 发送前一刻`；逐样本原始 SSE 帧落 `samples/<id>_sse.jsonl`（含 `mono` 与完整 payload），可复算。
- 原始器：`f3_probe.py`；逐样本记录 `probe.json`；发现性前置 `f3_discover.py` / `f3_sse_probe.py`。

## 四、口径限制（诚实边界）

1. **测量层 = 桥 API + SSE**，非 live Cherry DOM/CDP（`topology §二 F3` 原列 SI live Cherry/CDP）。原因：OFF 态 UI eureka 路由不可达（能力快照 7/43），本轮以桥 API 驱动内核采集文本可见/时延；此为**方法口径说明**，与 prereg 记录的 SSE 路径一致，但 UI-DOM 可见性未采。
2. **仅 OFF 一侧**；ON 侧对照不在 F3 本叶范围（F3 只作 S0 基线）。
3. 无缺陷判定：本表不评价时延好坏，仅记录可比基线。
