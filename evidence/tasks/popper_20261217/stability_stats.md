# Q2 内核卡顿/不稳定的统计学判别（叶 B · 只读取证）

- **分析时点**：2026-12-17 20:06:00（日志快照截断；live GET 探测 20:06:47）
- **对象**：dev-default 栈，Prokaryon router `http://127.0.0.1:23336`（PID 25968）/ shard worker PID 16852，桥 `http://127.0.0.1:8770`（PID 43916）
- **边界**：只读；未改代码/未重启/未终止任何进程/未 POST 到内核或桥；sqlite `mode=ro`；live GET 共 6 次（顺序、无并发）；未读取或修改他人报告
- **结论口径**：以下只针对 2026-12-17 15:30–20:06 样本；`bridge.log` 实际从 16:02:53 开始（左截断），历史连续 CPU/磁盘采样不存在

## 一、Q2 直接回答

**内核确实存在偶发的 HTTP 卡顿/不稳定，但不是「整核死掉」，也不能主要归因于上游 LLM API；任务性质解释了事件静默，不能解释 HTTP 超时。**

- **内核侧真实慢/卡顿**：13 个直接证据 episode（K1–K13，总计 239.3 s，占 15:30–20:06 窗口 16,560 s 的 **1.45%**），另有 3 个「cold 写盘慢 + health 空窗」的 probable episode（P1–P3，26.6 s）；集中在 `/session/status`（29 条 8s 超时日志、16 个不同完成时刻）、`/session` 清点（f34 guard 10 次 timeout）、`/api/health` 5s 探针失败（4 个 burst）以及内核 cold/event 写入轮次 0.8–4.6s 阻塞 + 2 次 `database is locked`。表现为**端点/持久化路径间歇变慢**，并非所有 HTTP 同时无响应（例：19:50:20 health 200 时 `/session/status` 仍 8s 超时；19:23:26 `/session/.../message` 200 后 health 仍失败）。
- **上游 LLM API**：486 条带数据的 `message.assistant` **全部 HTTP 200（486/486）**，无非 200/失败/重试错误记录；长总延迟由超大 completion/reasoning token 驱动（最大 76,104 completion / 76,036 reasoning tokens，latency 833.9s）；TTFT p95 4.94s、p99 12.09s、max 22.19s，仅 6/486 >10s。13 个内核慢 episode 中 **8/13 当时没有任何活跃 LLM 调用**，且 5 个有 LLM 重叠的窗口未见对应 LLM 错误。**不是上游 LLM API 不稳定造成的主因。**
- **任务性质**：根/中层长时间 `suspend_kind=task` 等待 task 子代理（root 最大 gap 3931.3s / 4788.2s / 7321.8s 全被 task suspend 覆盖；mid 最大 gap 3901.7s 等同样被覆盖）；N5 有 93 次 bash、其中 23 次 >20s，bash 总时长 4015.1s，`suspend_kind=io` 总时长 4059s，top 事件 gap 240–313s **100% 被 io suspend 覆盖**。事件静默因此是「看起来像卡死」的主因。**但 N5 io 覆盖了 11/13 内核慢 episode、占 episode 总时长 80.7%**：任务活动与卡顿高度时间重合，HTTP 并非在静默期始终正常。
- **观测/桥侧伪影**：health 成功间隔不等于内核连续不可用时间（5s probe timeout + 5s negative cache TTL）；bridge 在 `/api/session/status` 上有限流背压（`BRIDGE_SESSION_STATUS_OVERLOADED`，503），19:54–19:56 的 Cherry `kernel busy status unreachable` 有 5 次对应 bridge 快速 503 而内核 `/session/status` 在 0.1–0.6s 内返回 200；因此**「10–20s health 空窗」和「Cherry busy status unreachable」均不能单独当作内核宕机证据**。但 f34 guard/guardian 独立超时与 cold 轮次阻塞证明内核侧确有真实慢，不能全部归为伪影。
- **来源粗分**：内核端点/持久化路径真实慢是已证实的一手来源；桥侧 503 背压/观测空窗放大为二等来源；上游 LLM API 失败不是来源（0/486 非 200）；任务活动是强时间相关背景/负载条件（13/13 episode 与某类任务活动重叠，11/13 与 N5 io 重叠）。

## 二、基线与样本量

| 项 | 数值 / 口径 |
|---|---|
| 主窗口 | 15:30:00–20:06:00（16,560s）；bridge 日志子窗口 16:02:53–20:06（约 4.05h） |
| 桥→内核 HTTP 响应行 | 34,433 条（`HTTP Request:` 行，含所有路径） |
| /api/health 成功 burst | 2,519 组（0.5s 内合并） |
| health 成功间隔底噪 | n=2,518：p50 **5.673s**，p90 6.378s，p95 **6.573s**，p99 **9.013s**，max 23.20s |
| 观测空窗阈值 | 列健康间隔 >7.5s 共 **39** 个；它们只是「观测候选」，不直接等于内核不可用；下方按 K/P/B/O 归类 |
| DB 事件（窗口内） | 44,908 行；`rm_session` 全库 383 行；15:19 起新建 14 个会话（活跃根/中层/N5 = 3） |
| 助手消息 | 486 条带完整 data + 7 条 data 为空占位（15:33:08、15:39:23、15:54:30、15:56:19、17:06:49、17:34:08、19:42:22）；有数据者 486/486 HTTP 200 |
| 工具配对 | 755 对；bash 389（p50 0.67s，p90 15.79s，p95 90.66s，p99 266.21s，max 313.4s）；task 10 对（max 4788.3s） |
| Cherry 关键告警 | `kernel busy status unreachable` 19 次、`recovered` 19 次；`turn watchdog fired` 178 次（其中 173 次伴随 `tree-active`）；`kernel slow/unobservable` 4 次（全部 reason=`tree-wait-max`，16:32/17:32/18:32/19:32） |
| f34 guard | `GET /session timed out` 10 次；`resource_guard_stop` 3 次（窗口内，17:55–17:57）；`invalid prokaryon page` 为长期分页问题（当日 256+，不用于卡顿判定） |
| Guardian | `kernel_slow_unobservable` 6 次（19:03:08、19:23:35、19:24:27、19:41:14、19:43:50、19:58:23）+ `half_dead` 1 次（19:43:50，`event_append_lag_ms_exceeded`） |
| 内核 cold 写盘 | `[cold] event=round elapsed_ms>=800` 共 **22** 轮（max 4573.0ms）；`[cold] event=error` 2 次（19:10:07、19:58:23，均 `OperationalError('database is locked')`） |
| bridge 503 背压 | `/api/session/status|active` 503 共 223 行、38 个 cluster（17:57:37–20:00:24；19:45 后 22 个 cluster） |
| live 快照（20:06:47） | bridge `/healthz` 36.3ms；kernel `/healthz` 7.7ms；`/api/health` 7.4–22.5ms；`/session/status?busy_only=1` **738.7ms**；bridge counters：`sessionStatusRejected=210`、`sessionStatusTimeouts=44`、`sessionStatusCapacity=4`、`sessionStatusBusy=0` |

> 低层基线依据：`u0_kernel_adapter.py:228-230`（health TTL=5s、probe timeout=5s）、`:1325-1342`（失败/成功缓存）；`u0_http_bridge.py:8822-8859`（status 专用并发准入，超限快速 503）、`:9020-9052`（status 8s 有界超时 + 总 concurrent=4 + 单飞合流）。因此一个失败探针可能让「成功→下次成功」间隔增加约 5–10s；这不是 10s 连续无响应的证明。

## 三、假设判定（逐条）

| 假设 | 判定 | 关键数字与证据 |
|---|---|---|
| **H1 内核自身卡顿** | **证实（存在性）；「无活跃 LLM/工具时也出现」独立性子句不可判定** | 13 个直接证据 K episode（239.3s）；桥 `/session/status` 8s 超时 29 行/16 个完成时刻、health probe 失败 4 burst、guardian 6 slow + 1 half_dead、f34 10 次 timeout；cold 22 轮 ≥0.8s（max 4.573s）+ 2 次 `database is locked`。核心「真实 >5s/8s HTTP 慢」成立。**但 0/13 个 episode 处于「无任何活跃 tool/io/LLM」**（13/13 有某类活动；8/13 无 LLM 活跃），所以「与任务工具无必然关系」无法由本样本证明。 |
| **H2 观测伪影/桥侧** | **证伪（核心，「内核并未真正长时间无响应」不成立）；伪影机制部分证实** | 5s TTL+5s timeout 确实制造 10s 级空窗；39 个 health 空窗中 16:28:14–16:30:08 的 11 个连续约 10s 级空窗（其中 8 个 10.00–10.02s）所有请求均 200、无错误、期间 0 个 DB 事件（但有 3arfwf 一个 636.7s 长 LLM 调用覆盖），属观测/轮询节律而非内核宕机；19:54–19:56 的 5 次 Cherry 告警对应 bridge 503 背压而 kernel `/session/status` 200。**但**独立 f34/guardian 超时、bridge 8s 超时与 cold 阻塞共同证实内核确有真实 >8s 慢；不能整体归为伪影。 |
| **H3 上游 LLM API 不稳定** | **证伪** | 486/486 HTTP 200，0 非 200；latency 与生成量强相关（completion<500 的 p50=5.16s，2k–10k p50=58.5s，≥10k p50=147.3s）；TTFT 仅 6/486 >10s（max 22.19s），且这些 TTFT 异常时刻不落在 K episode 中；8/13 K episode 无活跃 LLM。长延迟主要是推理/输出 token 体量，不是 API 报错/重试。 |
| **H4 任务性质** | **整体合取证伪：子句①（事件静默=长 bash/挂起）证实；子句②（静默期 HTTP 全正常）证伪；子句③（卡顿窗由任务活动期解释）时间上证实** | 事件静默解释强：root 3931.3s/4788.2s/7321.8s 三个主 gap 100% task-suspend；mid 659.3s/3901.7s/431.7s 等 100% 覆盖；N5 93 bash、23 次 >20s、bash 总时长 4015.1s、io suspend 4059s、top gap 240–313s 全被 io 覆盖；watchdog 173 次说明 tree-active。但 11/13 K episode 落在 N5 io 静默窗内，静默期 HTTP 并不总是正常；13/13 与任务活动重叠、0/13 无活动。 |
| **H5 机器资源竞争** | **不可判定（有部分佐证，但无连续历史资源采样，不能证明因果/排除内核代码缺陷）** | 有历史低内存时点：f34 resource_guard 17:55:17 avail **3425MB**、17:56:39 **5051MB**、17:57:54 **5808MB**（<6144MB 门，邻近 17:57/17:59 窗）；N5 20 次 fetch 解析结果 `read_this_run` 合计 **47.75GB**、单轮 free 最大下降 4.57GB（末次 free_gb_after=72.96GB），伴随 2 次 SQLite locked 与 cold 1–4.6s。但窗口内无连续 CPU/磁盘/内存采样；20:06 快照 avail 11.7GB、CPU load 13%、3 栈 ready 不能反推历史；无法排除内核对 DB/cold 路径的锁/调度实现问题。 |

## 四、内核侧慢/不可达窗口清单

### 4.1 直接证据 episode（K1–K13）

活动列为该 episode 时间窗内与 N5 对应区间/工具的**实际重叠时长**（非整段归因）。`io` = N5 `session.status` 的 `suspend_kind=io`（长 bash）；`LLM` = `message.assistant` 的 `[created_at_ms-latency_ms, created_at_ms]` 近似活跃区间；`task_susp` = 根/中层的 `suspend_kind=task`。

| 编号 | 起止 | 时长 | 直接证据（来源通道） | 任务活动重叠 |
|---|---|---:|---|---|
| K1 | 17:59:40–17:59:45 | 5.0s | f34 `GET /session: timed out` ×2；cold 轮 3856ms@17:59:35 | LLM 5.0s；N5 尚未创建 |
| K2 | 19:02:50–19:03:15 | 25.0s | bridge `/session/status` 8s timeout ×4（19:03:02）；health probe fail ×3（19:03:08，GET 门槛）；guardian shallow timeout（19:03:08）；f34 timeout ×2（19:03:10/15）；Cherry busy unreachable；cold 4573ms@19:03:15 | N5 bash 131.4s → io 21.9s/25s；LLM 2.6s |
| K3 | 19:09:47–19:10:20 | 33.4s | Cherry busy unreachable ×2；bridge status timeout ×2（19:10:15）；health fail ×3（19:10:20）；cold 2327ms@19:10:07 + `database is locked` | N5 bash 157.3s → io 20.6s/33.4s；LLM 0 |
| K4 | 19:23:17–19:23:42 | 25.0s | Cherry busy unreachable；bridge status timeout ×2（19:23:26）；health fail ×3（19:23:31）；guardian shallow timeout（19:23:35）；f34 timeout ×2（19:23:37/42）；cold 2049ms@19:23:07 | N5 bash 93.1s → io 25.0s/25s；LLM 0 |
| K5 | 19:23:58–19:24:50 | 52.0s | Cherry busy unreachable；bridge status timeout ×6（19:24:09/18/40，含 19:24:18 单飞 leader 等待超时）；guardian status_us timeout（19:24:27）；f34 timeout ×2（19:24:42/50）；cold 1313ms@19:24:46 | N5 bash 93.1/251.5s → io 44.1s/52s；LLM 6.1s |
| K6 | 19:40:58–19:41:14 | 16.0s | Cherry busy unreachable；bridge status timeout ×3（19:41:09）；guardian shallow timeout（19:41:14） | N5 bash 313.4s → io 16.0s/16s；LLM 0 |
| K7 | 19:41:57–19:42:10 | 13.1s | bridge status timeout ×4（19:42:05）；Cherry busy unreachable；health fail ×3（19:42:10） | N5 bash 313.4s → io 12.9s/13.1s；LLM 0 |
| K8 | 19:43:42–19:43:50 | 8.0s | Cherry busy unreachable；guardian `half_dead event_append_lag_ms_exceeded` + `kernel_slow_unobservable`（19:43:50）；邻近 health 空窗 19:43:43→53（10.0s） | N5 bash 36.7s → io 8.0s/8s；LLM 0 |
| K9 | 19:50:12–19:50:23 | 11.6s | Cherry busy unreachable；bridge status timeout ×3（19:50:23）；期间 19:50:20 kernel `/api/health` 200 | N5 bash 266.2s → io 11.6s/11.6s；LLM 0 |
| K10 | 19:52:42–19:52:59 | 17.0s | Cherry busy unreachable；f34 timeout ×2（19:52:53/59）；cold 2649ms@19:52:49 | N5 io 9.8s/17s；LLM 6.4s |
| K11 | 19:57:29–19:57:41 | 12.2s | Cherry busy unreachable；bridge status timeout ×2（19:57:41）；cold 2998ms@19:57:46 | N5 io 12.2s/12.2s；LLM 0 |
| K12 | 19:58:13–19:58:23 | 10.0s | Cherry busy unreachable；guardian status_us timeout（19:58:23）；cold 1099/859/2148ms 连续 + `database is locked`@19:58:23 | N5 io 0；LLM 10.0s；task_susp 10s |
| K13 | 19:59:59–20:00:09 | 11.0s | Cherry busy unreachable；bridge status timeout ×3（20:00:09） | N5 io 11.0s/11s；LLM 0 |

**K1–K13 汇总**：总时长 **239.3s**（1.45% 窗口）；N5 io 覆盖 193.2s（**80.7%**）；任意工具/io 覆盖 194.6s（81.3%）；LLM 覆盖 30.1s（12.6%）；根/中层 task_susp 覆盖 234.3s（97.9%）。**8/13 无活跃 LLM；0/13 无任何活跃 tool/io/LLM。** 11/13 与 N5 io 重叠。

### 4.2 Probable 内核慢（cold 写盘阻塞 + health 空窗，无直接 8s timeout）

| 编号 | 起止 | 时长 | 证据 | 备注 |
|---|---|---:|---|---|
| P1 | 16:46:43–16:46:52 | 8.68s | health 空窗 8.68s；cold 轮 989/2376/3900ms（16:46:44–47） | gap 内 DB 仍有 22 条事件（p4b5oz），事件面未全停 |
| P2 | 17:13:43–17:13:51 | 8.03s | health 空窗 8.03s；cold 轮 3801ms（17:13:47） | gap 内 42 条事件（f6ijmg/p4b5oz） |
| P3 | 19:36:16–19:36:26 | 9.92s | health 空窗 9.92s；cold 轮 4008ms（19:36:18）；bridge `/healthz` 构建 1064ms（19:36:22）；bridge 503 cluster 19:36:19–27 | gap 内 18 条 N5 事件；无 status 8s timeout 或 Cherry busy 记录 |

### 4.3 观测空窗 / 桥侧伪影（不作为内核慢证据）

- **16:28:14–16:30:08**：11 个连续约 10s 级 health 成功空窗（其中 8 个 10.00–10.02s，另 12.40/13.16s 各一、7.60s 一个）；每次所有 kernel 请求均 200、无 ERROR/超时；期间 16:28:17–16:30:07 **DB 零事件**，同时 N7/N8 侧 3arfwf 有一个 636.7s 长 LLM 调用（16:19:49–16:30:26）；更像轮询节律/长 LLM 期间前端轮询放缓，不是内核连续无响应。
- **16:24:46–16:24:55**：8.69s health 空窗，但 gap 内 DB 追加 80 条事件；无内核错误，单探针/轮询空窗不足以判慢。
- **17:53:46–17:53:54（8.00s）、19:46:53–19:47:01（7.59s）**：仅有 health 空窗，无直接超时/guardian/f34/cold 对齐证据。
- **17:57:29–17:57:42**：Cherry busy unreachable 17:57:35 + bridge 503 17:57:37.912；kernel status 200 在 17:57:38.656；健康空窗 7.88s；归为弱/B（桥背压 + 单探针）。
- **19:54:29–19:56:57（E12–E15）**：Cherry `busy status unreachable` ×5（19:54:37、19:55:07、19:55:47、19:56:07、19:56:50），对应 bridge 快速 503；kernel `/session/status` 在 0.1–0.6s 内 200；**5/19 条 Cherry 告警为桥侧过载，不是内核慢**。
- **bridge 503 放大**：整个窗口 223 条 status/active 503、38 cluster；`sessionStatusRejected` 在 20:06 快照为 210；`/healthz` 构建慢 6 次（544–1064ms）；19:24:18 单飞 follower `只读合流等待超时（8.0s，领导者在途未归）`是桥侧并发放大，但当时也确有 K5 内核 8s 超时。
- **健康空窗与真实超时的时长关系**：20s 空窗（如 19:02:52→19:03:13 20.61s）实际直接证据是 `/session/status` 8s 超时 + health 5s 探针失败 + 负缓存，不能把 20.61s 全写成内核无响应；反过来，8s 超时本身足以证明真实慢。

### 4.4 完整 health 空窗 >7.5s 分类（39 条）

代码：`K`=K1–K13（含直接证据）；`P`=P1–P3 probable；`B`=桥侧 503/弱；`O`=仅观测空窗/未证实。分类依据见 4.1–4.3 与脚本 `list_gaps.py` / `bridge_503clusters.py`。

| 起止 | 时长 | 类 | 起止 | 时长 | 类 |
|---|---:|---|---|---:|---|
| 16:24:46→16:24:54 | 8.69s | O | 19:23:41→19:23:51 | 10.05s | K |
| 16:28:14→16:28:27 | 13.16s | O | 19:23:56→19:24:08 | 11.97s | K |
| 16:28:27→16:28:37 | 10.00s | O | 19:24:29→19:24:40 | 10.87s | K |
| 16:28:37→16:28:47 | 10.00s | O | 19:36:16→19:36:26 | 9.92s | P |
| 16:28:47→16:28:57 | 10.00s | O | 19:40:56→19:41:14 | 18.04s | K |
| 16:28:57→16:29:07 | 10.01s | O | 19:41:53→19:42:16 | 23.20s | K |
| 16:29:07→16:29:17 | 10.01s | O | 19:43:43→19:43:53 | 10.00s | K |
| 16:29:17→16:29:25 | 7.60s | O | 19:46:53→19:47:01 | 7.59s | O |
| 16:29:25→16:29:37 | 12.40s | O | 19:50:12→19:50:20 | 8.26s | K |
| 16:29:37→16:29:47 | 10.02s | O | 19:52:46→19:52:54 | 8.04s | K |
| 16:29:47→16:29:57 | 10.01s | O | 19:54:07→19:54:14 | 7.63s | O/B |
| 16:29:57→16:30:07 | 10.02s | O | 19:56:46→19:57:00 | 13.79s | B |
| 16:46:43→16:46:52 | 8.68s | P | 19:57:05→19:57:13 | 8.15s | B |
| 17:13:43→17:13:51 | 8.03s | P | 19:57:31→19:57:42 | 10.69s | K |
| 17:53:46→17:53:54 | 8.00s | O | 19:57:42→19:57:51 | 8.95s | K |
| 17:57:29→17:57:37 | 7.88s | B/O | 19:58:12→19:58:23 | 11.08s | K |
| 19:02:52→19:03:13 | 20.61s | K | 19:59:26→19:59:37 | 11.33s | B |
| 19:09:46→19:09:55 | 8.97s | K | 20:00:00→20:00:10 | 9.62s | K |
| 19:10:06→19:10:25 | 19.03s | K | 20:00:10→20:00:19 | 9.01s | B |
| 19:23:16→19:23:36 | 20.01s | K | | | |

## 五、上游 LLM API 统计（排除 H3）

样本：`rm_message role=assistant`、15:30–20:06，486 条带 data（7 条空 data 占位另列，不当作 200 或失败）。

| 指标 | n | p50 | p90 | p95 | p99 | max |
|---|---:|---:|---:|---:|---:|---:|
| http_status=200 | 486/486（100%） | — | — | — | — | — |
| latency_ms | 486 | 8,614 | 76,158 | 109,715 | 490,587 | 833,914 |
| ttft_ms | 486 | 3,025 | 4,231 | 4,943 | 12,093 | 22,189 |

- **非 200 / 错误**：0；模型字段全部 `deepseek-v4.1-flash`。
- **TTFT >10s**：6/486（1.23%）：15:54:06(10,976ms)、16:40:11(14,746ms)、16:42:50(12,093ms)、16:42:59(22,189ms)、17:43:02(17,183ms)、18:00:20(18,219ms)；这些时刻均不在 K episode 内（18:00:20 紧随 K1 但非同一窗口）。
- **latency 由输出量驱动**：

| completion_tokens 桶 | n | latency p50 | p95 | max |
|---|---:|---:|---:|---:|
| <500 | 214 | 5,160ms | 9,848ms | 24,014ms |
| 500–2k | 146 | 11,406ms | 22,509ms | 40,472ms |
| 2k–10k | 106 | 58,464ms | 110,392ms | 130,853ms |
| ≥10k | 20 | 147,289ms | 700,814ms | 833,914ms |

- 最长 5 条 latency 490.6s–833.9s，对应 completion 42k–76k tokens、reasoning 36k–76k tokens；不是 HTTP 错误重试。
- **残余不确定性**：只能在消息边界观测到最终 200；provider 内部若发生不可见重试/缓冲不在本证据内；7 条空 data 占位原因未定位（不纳入统计）。

## 六、任务/事件静默统计（H4 的正反两面）

### 6.1 事件静默被任务挂起解释

| 会话 | 关键状态/区间 | 事件 gap 与覆盖 |
|---|---|---|
| root `ses_k2wqv...` | busy/suspended task（15:30:52–16:36:23 3931.3s；16:39:51–17:59:39 4788.2s；18:03:58–20:06 7321.8s） | 三个最大 gap 分别 3931.3s / 4788.2s / 7321.8s，**100% 被 task suspend 覆盖**；最后事件 18:03:58 |
| mid `ses_q5amf...` | busy/suspended task（15:32:08–15:43:07 659.3s；16:42:35–17:47:37 3901.7s；17:50:18–17:57:30 431.7s；18:04:54–20:06 7265.1s） | 最大 gap 3901.7s / 659.3s / 431.7s 等均 100% task suspend 覆盖；另有 15:44:43–16:39:51（3307.6s）无事件且无 suspend 事件；该段无内核超时/f34/guardian 证据，结合根 task 时间线更可能是等待父级的无消息阶段；最后事件 18:04:54 |
| N5 `ses_aswe4...` | 18:04:54 起 busy；`suspend_kind=io` 总 4059s；93 次 bash（23 次 >20s，bash 总 4015.1s） | top gap 313.1s(19:36:57–19:42:10)、288.9s(19:52:52–19:57:41)、276.6s、265.8s、251.4s、250.9s、250.8s、242.5s **全部 100% 被 io suspend 覆盖**；最后事件 20:04:36 |

- Cherry `Eureka turn watchdog fired` 178 次，其中 173 次为 `parent turn waiting on active subagents (tree-active)`（不 fail-close）；4 次 `kernel slow/unobservable -> unknown` 的 reason 都是 `tree-wait-max`（16:32/17:32/18:32/19:32），是**等待上限判定**而非内核 HTTP 超时。
- N5 `fetch_models.py` 20 次结果解析：`read_this_run` 合计 **47.75GB**，`elapsed_s` 合计 3338.4s；单次 free_gb_before→after 最大下降 4.57GB，末次 free_gb_after=72.96GB；stopped 分布 finished 10 / deadline 8 / http_error 1 / pending 1。这是重度本地磁盘/网络 I/O 背景。
- 因此「根/中层长时间无事件」「N5 240–313s 无事件」绝大多数是 task/io 挂起与长 bash 的正常形态，不应误判为内核卡死。

### 6.2 反面：静默期 HTTP 并非始终正常

- 11/13 K episode 落在 N5 io 静默窗内（占 K 总时长 80.7%）；K4/K6/K8/K13 窗口内 0 条 DB 事件，K7 仅 2 条状态事件，K5 的 18 条主要是流式 reasoning delta；这些窗口同时有 bridge/guardian/f34 的直接超时证据 → 「静默」与「HTTP 卡顿」**同时发生**，不能把静默本身当作内核正常。
- 13/13 K episode 都与某类活跃任务/LLM 重叠；0/13 出现「无任何 tool/io/LLM」的窗口 → 本样本无法证明内核卡顿独立于任务负载而存在（见 H1 子句）。

## 七、内核持久化/cold 与独立通道证据

- `kernel_stdout.log` 无行时间戳；用 `[cold] cursor=N` 映射到 truth DB `event.rowid=N` 的 `appended_at_ms` 近似定时（±下一轮事件）：
  - cold ≥800ms 轮次共 22 次，最大 **4573.0ms**；时间点：16:46:44/45/47、16:48:51、17:12:07、17:13:47、17:54:25、17:59:35、19:03:15、19:10:07、19:21:45、19:23:07、19:24:46、19:36:18、19:52:49、19:57:46、19:58:23/25/27/35/37、20:03:51。
  - 其中约 17/22 与 K/P 窗口相距 ≤15s（16:48、17:12、17:54、19:21、20:03 为孤立慢轮）；2 次错误均为 `OperationalError('database is locked')`（19:10:07、19:58:23）。
- 独立 guardian：`kernel_slow_unobservable` 6 次（19:03:08 shallow timeout; 19:23:35 shallow; 19:24:27 status timeout; 19:41:14 shallow; 19:43:50 half_dead; 19:58:23 status timeout），策略均为 `slow_is_not_dead`（未杀核）；`half_dead` 原因 `event_append_lag_ms_exceeded`。
- 独立 f34 guard：窗口内 10 次 `/session timed out`（17:59:40/45、19:03:10/15、19:23:37/42、19:24:42/50、19:52:53/59）；其 `invalid prokaryon page` 是当天长期分页缺陷，不能作为慢证据，但其超时事件与 bridge 超时相互独立（不同 PID、不同 HTTP client）。
- 端点差异证据：19:23:26 `/session/root/message` 200 紧接在 `/session/status` 8s 超时之后；19:50:20 `/api/health` 200 发生在 `/session/status` 8s 超时之前；19:24:40 后 `/session/{id}/state` 与 health 200 很快恢复，而 19:24:46 cold 轮仍 1313ms。说明内核不是「全端点同时死」，而是部分聚合/持久化路径间歇阻塞。
- **归因边界**：证据支持「内核 HTTP 慢与内核 cold/DB 写入阻塞强时间相关」；但未做受控复现/消融，不能写成已证明的代码级根因。

## 八、机器资源证据（H5）

### 8.1 历史时点（仅有的历史可用值）

f34 guard `resource_guard_stop`（当日全部 6 次）：
- 00:27:50 avail 4998MB；00:38:42 avail 4053MB；00:42:45 avail 3810MB；
- **17:55:17 avail 3425MB；17:56:39 avail 5051MB；17:57:54 avail 5808MB**（后三次在分析窗口内，均低于 6144MB 硬门，紧邻 17:57/17:59 卡顿）。
无连续时间序列的 CPU/磁盘 await/系统 avail 采样；无法还原 19:02、19:10、19:23、19:41、19:43、19:50、19:58 等窗口的机器资源曲线。

### 8.2 当前快照（20:05–20:06，仅作现状，不冒充历史）

- 系统：FreePhysicalMemory **11704.2MB** / 28356.9MB；CPU LoadPercentage **13%**；D: free 66.53GB（used 586.34GB）。
- 进程：kernel router PID 25968 CPU **11298.6s** / run 17263s（≈0.65 core 均值）RSS 79.6MB；shard 16852 CPU 1087.5s RSS 44.4MB；bridge 43916 CPU 1174.8s RSS 150.2MB；b7 worker 21612 CPU 117.7s RSS 15.1MB；ComfyUI 44200 自 18:08:44 起 CPU 12s RSS 16.1MB。
- 实例状态：dev-default / dev-100 / dev-200 的 `start_dev_state.json` 均 `status=ready`（3 套栈并跑实锤）；另有 `start_dev.py --no-kill --foreground` 等进程。
- 结论：资源竞争**有明确时点证据**（17:55–17:57 低 avail、ComfyUI 18:08 起、N5 大文件下载/拼接写盘（解析末次 free_gb_after=72.96GB）、3 栈并行、SQLite locked），但缺少贯穿全部卡顿窗的历史资源采样；不能证明全部卡顿均来自机器资源，也不能排除内核事件写入/DB 锁的实现问题。因此 **H5 不可判定**。

## 九、结论与残余不确定性

1. **回答 Q2**：内核侧存在真实、偶发、端点/持久化相关的 HTTP 卡顿/不稳定（13 confirmed + 3 probable，约 1.45%–1.6% 时间）；主要不是上游 LLM API（0/486 非 200，长延迟由 token 体量解释）；事件静默主要由 task/io 挂起与长 bash 解释；桥侧 5s TTL+timeout 与 503 背压会放大「不可达」观感，但不能解释全部真实超时。
2. **任务活动关系**：13/13 K episode 与某类活跃任务/LLM 重叠，11/13 与 N5 io 重叠；但没有「无任何活跃 tool/io/LLM」的反例窗口，故「内核卡顿独立于任务活动」在本样本中不可判定，不能写成已证实。
3. **小样本**：K 仅 13 个、P 仅 3 个；时间窗约 4.6h；bridge 日志缺 15:18–16:02（左截断）；20:06 后仍在运行/复发（live 快照 counters 已比 19:45 增加），统计不覆盖截断后。
4. **统计口径**：health 空窗 = 观测面空窗，不是内核不可用时长；实际单请求慢的硬下界来自 8s/5s 超时日志与 f34/guardian；cold 轮次时间为 cursor→DB 时间近似（±事件间隔），仅做时间对齐用。
5. **未闭合**：7 条空 data 助手占位未定位；provider 内部重试不可见；历史连续资源采样缺失；cold/DB 阻塞与 HTTP handler 之间的代码级因果尚未受控验证；19:54–19:56 桥侧 503 与内核健康的完整因果链需另查 bridge 并发上限/客户端重试时序。

## 十、复算脚本与中间产物

目录：`C:\Users\jopsa\AppData\Local\Temp\opencode\popper_stats\`

| 脚本/产物 | 用途 |
|---|---|
| `analyze_all.py` → `analyze_all_out.txt`、`episodes.csv` | 主分析：bridge 全量 HTTP 行、health 空窗、DB events/tools/assistant/suspend、K/P 活动重叠、cold slow 对齐（cutoff 20:06） |
| `llm_stats.py` → `llm_stats_out.txt`、`assistant_msgs.csv` | 上游 LLM HTTP status/latency/TTFT/token 分桶统计 |
| `event_silence.py` → `event_silence_out.txt` | 各会话事件 gap、suspend 覆盖、N5 bash/io 汇总 |
| `list_gaps.py` | 输出 39 条 health 空窗 >7.5s 与 21 条 any-response 空窗 |
| `bridge_503clusters.py` | bridge status/active 503 cluster 与 kernel 200 邻近对照（注意该脚本当前未按 20:06 截断，运行时会包含之后行） |
| `cold_slow.py` / `map_cold.py` | cold 轮 elapsed≥800ms / error 与 DB cursor 时间映射 |
| `n5_io_stats.py` | N5 fetch_models 20 次结果解析（47.75GB / 3338.4s） |
| `live_probes.py` | 20:06:47 只读 GET 探针（bridge `/healthz`、kernel `/healthz`、`/api/health`、`/session/status?busy_only=1`） |
| 中间 CSV | `bridge_kernel_reqs.csv`（桥→内核全部请求）、`tool_pairs.csv`、`f34_today_events.csv`、`cherry_msg_hits.csv` |

核心 SQL 口径（均可只读重跑）：`rm_session` 当日会话；`event` 按 `appended_at_ms` 取窗口；`rm_message role='assistant'` 读 `data` 的 `http_status/latency_ms/ttft_ms/usage`；`tool.call/tool.result` 按 `(aggregate_id, tool_call_id)` 配对；`session.status` 顺序构造 `suspend_kind` 区间；bridge 日志按 `HTTP Request: GET http://127.0.0.1:23336...` 解析完成时间。

## 附录：只读探测清单

- sqlite：仅 `file:...truth_eureka.db?mode=ro` 只读连接，无写/VACUUM。
- 大文件：`bridge_stderr.log` 逐行流式扫描（只聚合今日行）；`truth_eureka.db` 按时间索引查询；未整读进内存。
- live GET（20:06:47）：`GET http://127.0.0.1:8770/healthz`、`GET http://127.0.0.1:23336/healthz`、`GET http://127.0.0.1:23336/api/health` ×3、`GET http://127.0.0.1:23336/session/status?busy_only=1`，共 6 次，顺序执行，无 POST/无并发。
- 未修改产品代码、未重启/终止任何进程、未打扰 N5 会话。
