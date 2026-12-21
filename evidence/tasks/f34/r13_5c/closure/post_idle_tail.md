# post_idle case20 tail / 4 tail cases — 直接分解（R13.5c closure）

> 证据：`r13_5/raw/b_new_p13/p13_b_new_p13_{7,13,18,20}.{jsonl,frame_delta.log}` +
> `task_bash/p13/arms/bridge_logs/bridge.log`。纯离线再读，无新 live。

## 1. 结果总表

| case | A_main | A_main_kernel | post_idle | 分类 | 分解 |
|---|---:|---:|---:|---|---|
| p13_7 | 1368.4 | 14.2 | **1235.8** | `mirror_max_age_1200_fallback` | 1200 + 35.8 |
| p13_13 | 1360.8 | 27.2 | **1176.8** | `mirror_max_age_1200_fallback` | 1200 − 23.2 |
| p13_18 | 1284.2 | 34.0 | **1173.0** | `mirror_max_age_1200_fallback` | 1200 − 27.0 |
| p13_20 | 855.8 | 25.5 | **766.5** | `sse_kernel_eof_reconnect` | 579.5 + 185 + 2 |

`post_idle = stop_end − (stop_start + A_main_kernel)`；`stop_start/stop_end` 取 `F02R9 A stage`。

## 2. case20（766.5 ms）逐段分解

| 段 | ms | 占 post_idle | 证据 |
|---|---:|---:|---|
| kernel idle（估） → SSE reconnect | **579.5** | **75.6%** | kernel idle（估）`1794555467967.5` = `stop_start + A_main_kernel`；`GET /event` `15:37:48,547` = `1794555468547` |
| reconnect → child idle event | **185.0** | **24.1%** | child `ses_zkqxkqz63z42aaopcvjceslh` `evt idle` `1794555468732` |
| child idle → stop_end | **2.0** | **0.3%** | `F02R9 A stage stop_end` `1794555468734` |

**根因（直接证据）**：
- 桥日志 `2026-11-13 15:37:47,514 [INFO] SSE 断流（kernel_eof），1.00 后重连 1/3`；
- 重连 `GET /event` 实际 `15:37:48,547`（断流后 **1033 ms**，即 1.00 s backoff + 33 ms）；
- 断流发生在 stop_start（`47.942`）之前 428 ms，所以停止链一开始就处在 **SSE 断流窗口**；
- mirror `fast` 探针在 `47.970→48.625` 持续 `result=true`，`ageMs` 从 29 线性涨到 684（`probe_age_max=793`）；
- 重连后事件批在 `48.650–48.687` 处理约 40 个其它会话，本 child 的 `evt idle` 在 **48.732**（批尾）；
- `48.734` probe `result=false`，`48.735` frame emit。
- **1200 ms fallback 未触发**：`ageMs` 最大 793 < 1200，事件在 fallback 前到达。

## 3. 3/4 fallback 案例（case7/13/18）

- `post_idle` = 1235.8 / 1176.8 / 1173.0 ms，`probe_age_max` = 1198 / 1201 / 1203 ms。
- 三例在停止窗口内**没有** SSE 断流/重连（最近的 SSE 断流均在 stop_end 之后），mirror `fast` 探针一直读到 busy 直到 1200 ms max-age fallback。
- 残差 vs 1200：+35.8 / −23.2 / −27.0 ms（fallback tick/收尾）。
- 三例 child idle event 未在窗口内出现（case18 的 `evt idle` = `1794555331955`，即 **stop_start 后 2398 ms / stop_end 后 1191 ms**，与收口无关）。

## 4. 结论

- case20 的 766.5 ms **不是** 1200 ms fallback，而是 **SSE `kernel_eof` 断流 + 1.00 s 重连 backoff + 重连批处理**；主项是「等待重连」（75.6%）。
- case7/13/18 是 **1200 ms fallback**（机制已解释；为何三例没有 idle 事件/状态，因未捕获对应 SSE 日志 → `UNDECIDABLE`）。
- 归属：**companion（bridge SSE / mirror）**，非核。
- 最小下一步：为 fallback 三例补 per-case SSE 日志（断流/重连/事件投递），即可把「为何无 idle」也钉死；case20 已钉死。
