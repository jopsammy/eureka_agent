# 独立复核叶 D · 对抗性复算报告（verify.md）

- 日期：2026-12-17（复核时段 20:14–20:25，live 栈仍运行）
- 角色：独立复核叶 D（只读对抗复核；先独立取证，后读三份报告对照）
- 方法：popper-sword-coding（对端 = 三份报告的主张方；不采信自述，重算/复测）
- 边界：未改产品代码/文档；未重启/终止进程；未 POST；未写 sqlite（全部 `file:...?mode=ro`）；live GET 共 8 次（≤25），串行、带 timeout；临时脚本仅在 `C:\Users\jopsa\AppData\Local\Temp\opencode\popper_verify\`
- 复核对象：`http_bug.md` / `stability_stats.md` / `known_defects.md`（均未修改）

---

## C1（HTTP bug）——**确认**

### 独立复测（raw socket + http.client，live `127.0.0.1:23336`）
脚本 `popper_verify/probe_http.py`、`probe_httpclient.py`、`final_spot.py`（HTTP/1.1，Host 头，独立连接）：

| 组 | 请求 | 实测 |
|---|---|---|
| 小体 close | `GET /healthz` + `Connection: close` | `HTTP/1.1 200 OK`，body **2638 B**（完整） |
| 大体 close | `GET /session?limit=200` + `Connection: close` | `200 OK`，`Content-Length: 84534`，**body 0 B**（t=0.19s） |
| 大体 keep-alive | `GET /session?limit=200`（无 close） | `200 OK`，`Content-Length: 84534`，**body 84534 B**（完整；连接按 keep-alive 保持） |
| HTTP/1.0 大体 | `GET /session?limit=200 HTTP/1.0` | `200 OK`，`Content-Length: 84534`，**body 0 B** |
| 客户端库症状 | `http.client` 显式 `Connection: close` | `status 200 CL 84534`；`r.read()` → **`IncompleteRead(0 bytes read, 84534 more expected)`** |
| 有界读行为（复核对端报告 claim） | `r.read(amt+1)`（f34 风格，amt=8MB） | 返回 `b''`（len 0），不抛异常 —— 与 known_defects.md 描述一致 |

### 源码定位（独立读取）
- `modules/模块i_EurekaProkaryon/session/http_api.py:1347`：`protocol_version = "HTTP/1.1"`
- `http_api.py:900`：`_WIRE_CHUNK_BYTES = 64 * 1024`
- `http_api.py:1403-1418` `_write_body_bounded`：`total <= 64KiB` 直接写（1409-1412）；否则循环（1414-1418），**offset=0 首轮即先判 `if self.close_connection: raise ConnectionResetError("connection closed mid-response")`（1415-1416）**
- `http_api.py:1420-1442` `_send_json`：先发 `200 + Content-Length + end_headers()`（1428-1431），再 `_write_body_bounded`（1432）；`except (... ConnectionResetError ...)` 吞掉并置 `close_connection=True` 返回（1433-1436）
- 语义：`BaseHTTPRequestHandler` 对合法 `Connection: close` / HTTP/1.0 请求在 `parse_request` 即置 `close_connection=True`，此标志是"响应后关连接"，不是"客户端已断"。因此头已发、body 0 字节。与报告 2.1/2.2 完全一致。

### 与报告对照
确认报告的核心主张、file:line、阈值（`>65536`）、客户端症状、影响路径。响应体大小存在漂移（报告 limit=200 为 84,457/84,561，本轮 84,534），不影响结论。**影响 f34 guard urllib 分页**：独立验证 `f34_hang_guard.py:828` `build_opener(ProxyHandler({}))`、`:868-882` urllib.Request、`:979-983` `limit=200` 翻页且 `is_prokaryon_inventory(page)` 失败 → `SourceUnavailable("/session: invalid prokaryon page")`；本机 Python `urllib.request.AbstractHTTPHandler.do_open` 确有 `headers["Connection"] = "close"`；`test_reports/f34/f34e/events.jsonl` 今日 263 条该 reason（f34 --- 20:13:09 截断），`heartbeat.json` 现值 `inventory.reason=inventory_unavailable, error=/session: invalid prokaryon page`。

裁决：**确认**。

---

## C2（Q2 结论）——**确认**（附少量数值口径注）

### ① 真实偶发慢/超时（多通道互证）——确认
独立脚本 `popper_verify/c2_1.py`、`bridge_cnt.py`、`timeouts.py`、`c2_health.py`：

- 桥 `modules/模块0_核适配层/data/logs/bridge.log(.1–.4)`（当日轮转）：`KernelTimeoutError` 今日 **36 行**（核查时为 36，运行中增长至 40；含 `核 /session/status 读取有界超时（8.0s）`，如 19:03:02、19:24:09/18/40、20:12:06/15）
- Guardian `test_reports/kernel_guardian_events.log`（全文件今日）：`kernel_slow_unobservable` **7** + `half_dead` **1**（19:43:50 `event_append_lag_ms_exceeded`）；**限 15:30–20:06 窗口 = 6 slow + 1 half_dead**（与报告表一致；另 2 条 slow 在 20:12/20:16，窗口外）
- f34 `test_reports/f34/f34e/events.jsonl` 今日：`reason="...GET /session: timed out"` **11** 条，其中 **10 条在 15:30–20:06 窗口**（17:59:40/45、19:03:10/15、19:23:37/42、19:24:42/50、19:52:53/59；第 11 条 20:12:23 窗口外）
- 三通道源自不同进程/客户端，时间互相印证：**成立**。
- 抽查两个 K episode 的多通道证据（与报告一致）：
  - **K2（19:02:50–19:03:15）**：桥 19:03:02 timeout ×4；guardian 19:03:08 `shallow_unreachable:TimeoutError: timed out`；f34 19:03:10/15 各 1 条 timeout；`kernel_stdout.log` `[cold] event=round ... elapsed_ms=4573.0`（最大 cold 轮，报告=4573.0ms）
  - **K5（19:23:58–19:24:50）**：桥 19:24:09(×2)/19:24:18(×2，其中 1 条为"只读合流等待超时")/19:24:40(×3)；guardian 19:24:27 `status_unobservable`；f34 19:24:42/50；cold `elapsed_ms=1313.1`（报告=1313ms）
- cold 轮独立核对：`kernel_stdout.log` 中 `elapsed_ms>=800` 全文件 **34** 条、`event=error` **2** 条（均 `OperationalError('database is locked')`），最大 4573.0ms 与报告吻合；报告窗口内 22 轮（我的 34 为全日未截窗，数量级一致）。

### ② 上游 LLM API —— 确认（非 200 = 0；延迟由 token 量解释）
独立 SQL（`truth_eureka.db` `mode=ro`，`rm_message role='assistant'`）：

- 全日 2026-12-17：assistant **717** 条；带 data **708** 条，`http_status` 分布 **{200: 708}**，**非 200 = 0**；模型全为 `deepseek-v4.1-flash`
- 报告窗口 15:30–20:06：assistant **493** 条 / 带 data **486** 条 / **200: 486**（+7 条空 data）+ **非 200 = 0** —— 与报告 486/486 + 7 占位逐数吻合
- 延迟解释：全日 708 点 `latency_ms` vs `completion_tokens` Pearson **r = 0.982**（vs `total_tokens` 仅 0.168，vs reasoning 0.971，vs ttft −0.032）；completion 分桶 p50：<1k→5,831ms、1–5k→20,430ms、5–20k→85,137ms、≥20k→636,701ms（最大 833.9s 对应 completion 76,104 / total 277,963）。结论「延迟由输出 token 体量驱动、非 HTTP 失败/重试」成立。

### ③ 事件静默主要由 task/io 挂起解释 + 卡顿与 N5 io 高度重合 —— 确认
独立 SQL（`event` 表今日 59,760 条；`session.status` 2,430 条：active 855 / io 842 / task 12 / question 3 / liveness 缺失 718）：

- **root/mid `suspend_kind=task`**：`ses_k2wqv...` task 区间 15:30:52–16:36:23（3,931s）、16:39:51–17:59:39（4,788s）、18:03:58 起至窗口末；`ses_q5amf...` task 15:32:08–15:43:07（659s）、16:42:35–17:47:37（3,902s）、17:50:18–17:57:30（432s）等。与报告 6.1 数字吻合。
- **N5（`ses_aswe4...`）bash/io 覆盖长 gap**：全局 ≥60s 事件 gap 中，晚间 241–313s 的长 gap 全部由该会话 `tool.call bash`（`python scripts/fetch_models.py --fetch --deadline 230..265`，`timeout_s` 280–300）→ `session.status {liveness:suspended, suspend_kind:io}` → `tool.result` 包裹：如 19:36:57→19:42:10（313s）、19:52:52→19:57:41（289s）、18:56:18→19:00:55（277s）、19:24:48→19:28:59（251s）、19:43:57→19:48:08（251s）等。全今日 io suspend 长 episode（≥60s）26 个、task 10 个、question 3 个。
- **卡顿与 io 重合、非"静默期 HTTP 一直正常"**：22 个去重超时/slow 时刻逐点核对 `suspended_at(t)`/事件 ±30s（`db_overlap.py`）：**每个时刻均有 2 个 task-suspend + 1 个 io-suspend 会话在挂起**（如 19:03:02 → io+task×2；19:24:09 → io+task×2；19:41:09 → io+task×2；20:12:06 → io+task×2）；部分时刻 ±30s 内 0 事件却同时有挂起会话（19:24:09、19:41:09）。即静默与超时同时发生，支持"11/13 K episode 落在 N5 io 窗内""静默期 HTTP 并非总正常"。

### ④ 「内核卡顿独立于任务活动」当前不可判定（0 个无活动窗口）—— 确认
- 对全部 22 个去重 timeout/slow 时刻：`suspended_now` 均为 task×2 + io×1（至少 3 个挂起会话）；**无任何时刻处于「无活动」**（`noact=[]`）。未复算报告 13 个 K episode 的精确区间/总时长 239.3s/1.45%，但抽查 6 个时间点（19:03、19:10、19:23–24、19:41–42、19:43、19:58、20:12）均落在 task/io 挂起背景内，"0 个无活动窗口"与"不可判定"成立。

### 与报告对照的差异/注记
- **K5 桥超时行数**：报告 K5 记 "bridge status timeout ×6（19:24:09/18/40，含 19:24:18 单飞 leader 等待超时）"；`bridge.log.1` 对应秒实际有 **7 行** `KernelTimeoutError`（19:24:09×2、19:24:18×2、19:24:40×3），其中 **6 行**是"核 /session/status 读取有界超时（8.0s）"、1 行是"只读合流等待超时"；报告若按后者计 6 则应不含 leader 行，注记"含 leader 等待超时"与 6 的口径自相矛盾（差 1 行，不影响结论）。
- **health 空窗计数**：我用 `bridge.log` `/api/health 200` 时间戳（秒级）得 15:30–20:06 内 >7.5s 空窗 **41** 个（报告 39，cluster 结构一致：16:28–16:30 连续 11 个、16:46/17:13/17:53/17:57、19:02–20:00 密集群）；差异来自秒级解析/0.5s burst 合并口径，数量级与核心结构吻合。
- 报告 486/7 占位、f34 10 次窗口内 timeout、guardian 6 slow + 1 half_dead、cold 最多 4573.0ms / 2 次 locked **全部复算命中**。

裁决：**确认**（K5 行数注记与空窗计数差异为轻微口径问题，不构成推翻）。

---

## C3（Q3 结论）——**确认**

### ① `Connection: close + >64KiB` 截断为新回归、既有记录无 —— 确认
独立 grep（`.trae/documents` + `.trae/specs`，关键词 `_write_body_bounded|close_connection|_WIRE_CHUNK_BYTES|Connection:\s*close`）：
- `.trae/specs`：**0 命中**
- `.trae/documents`：11 行命中，均为无关上下文：`20261011_模块0_R17桥槽位解耦实施.md`（桥 keep-alive / SSE `Connection: close`）、`20261118_模块i_SSE长连与cursor.md`（SSE 写超时）、`20261123_模块0_kernel_10048_稳定化.md`（池探测 close / gateway close 重连）、`20261212_模块0_通信鲁棒性_四点修复设计与拓扑.md`、`20261212_模块i_核HTTP有界与写超时.md`（分块写方案与异常后置 close_connection 正常语义）
- **`_write_body_bounded` 在 `.trae/documents` 与 `.trae/specs` 均 0 命中**；无任何文档记录 `Connection: close`/HTTP1.0 + >64KiB 被截断。git 仓无 commit（`git log` fatal: branch 'main' has no commits），无法 git 追溯；报告已如实标"不可判定"。

### ② 既有已知缺陷盘点确有对应文档，状态与当前代码一致 —— 确认（抽查 6 项）
| 项 | 文档存在性（独立列目录） | 当前代码抽查（独立读源） |
|---|---|---|
| 20261120 `/api/health ≈2.03s` / 桥探针失配 | `20261120_模块0_核健康检查延迟与桥探针失配.md`（274 行）；`20261120_模块0_dev链路全局恢复与启动面缺陷.md`（154 行） | `u0_kernel_adapter.py:229` 注释 `实测 ≈2.03s，1.5s 必超时 → 5.0s`、`:230` probe timeout 5.0；`router.py:4759` 仍同步 `self.port.counters()`；`event_port.py:573-578` `except Exception: return {}`（根因未修=部分，与报告一致） |
| 20261212 有界写事故 | `20261212_模块i_核HTTP有界与写超时.md` 存在 | `http_api.py:898/900` 常量、`1403-1418` `_write_body_bounded`、`1420-1442` `_send_json`（已修原事故，同时是 N-1 现场来源） |
| 20261215 ABBA/读面/桥事故 | `20261215_模块i_内核healthz池快照ABBA死锁修复.md`（195 行）、`20261215_模块i_核读面与死亡语义根治批.md`（147 行）存在 | `aep/pool.py:1291-1294` 注释 `#ABBA 修复：...锁序统一为 autoscaler._lock -> pool._lock`；`:1427-1430` `_merge_autoscaler_status` 锁外补齐（与报告一致） |
| watchdog slow≠dead / 树豁免 / 60min root_pacing | `20261212_模块0_看护守护slow非dead.md`（120 行）、`20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md`（135 行）存在 | `EurekaAgentService.ts:161-162` `TURN_WATCHDOG_TREE_MAX_WAIT_MS = 3_600_000`；`:2650-2667` `waitThroughUnknown`（到点只升级不杀）；`:2680-2721` tree-active 豁免与 `tree-wait-max` 升级续等（与报告一致） |
| `§5.5 执行侧闸门跳过` | `20261001_模块0_越权闸门actor端到端接线.md`、`20261210_模块0_子代理登记竞态与停住修复.md` 存在 | `EurekaAgentService.ts:5932-5949` `auditUnregisteredGateTarget`（60s 聚合 warn）、`:5951-5956` 未登记 target 显式跳过（与报告一致） |
| 停止链仅传输级失败重试 | `20261008_模块0_F20B6治理停重试与cause落盘.md`（121 行）存在 | `EurekaAgentService.ts:7864-7875` `isTransportLevelSendFailure`（排除 TimeoutError/AbortError）；`:7963-7972` 非传输级失败直接返回不重试（与报告一致） |

### ③ 终止链健康闸门 502 → `status unknown / affectedCount 0` 且恢复后不重试，文档无专门记录 —— 确认
- **机制实证（live 日志）**：`app.2026-12-17.log` 19:23:34：
  - `P3 interruptGovernanceChildConfirmed bridge response {"affectedCount":0,"bridgeOk":false,"httpOk":true,"status":"unknown",...}`
  - 紧随 warn：`F20-E1 session-stream interrupt failed {"attempt":1,"error":"Kernel returned HTTP 502 for /api/session/ses_aswe4.../interrupt: KernelConnectionError: kernel backend=prokaryon 显式 base 不健康（http://127.0.0.1:23336/api/health 非 2xx；backend_state=down，fail-closed...）","interrupt_retry_n":0,"interrupt_retry_recovered_n":0,"retryScheduled":false,"transportFailure":false}`
- **代码路径**：`u0_http_bridge.py:11031-11060` `_handle_child_interrupt`：`affected=[]` → `await interrupt_session(...)` 抛异常 → `except` 返回 `{"ok": false, "status": "unknown", "affectedSessionIds": affected(=[])}` → Cherry `affectedCount` = 0（`EurekaAgentService.ts:7924`）；`:7970-7972` 非传输级失败直接返回，不重试；恢复后无补发路径。
- **文档检索**：`.trae` 与 `.eureka` 全文 `affectedCount` **0 命中**；`20261008_模块0_F20B6治理停重试与cause落盘.md:45,52` 只记「仅传输级失败单发重试一次；非传输级失败不重试」，`F20B6:81` 测试覆盖非传输级零重试护栏，但**无健康闸门 502 / affectedCount 0 / 恢复后不重试的专门记录**。既有 `20260829_模块0_停止链路id错配与假闭合实证.md` 记的是另一形态（id 错配 / 假闭合），非此闸门 502 形态。

裁决：**确认**。

---

## 发现的事实性问题/夸大（影响有限）

1. **stability_stats.md K5 桥超时计数**：表内写 "bridge status timeout ×6（19:24:09/18/40，含 19:24:18 单飞 leader 等待超时）"，实读 `bridge.log.1` 为 7 行 `KernelTimeoutError`（6 行"核 /session/status 读取有界超时" + 1 行"只读合流等待超时"）；"×6"与"含 leader 超时"不能同时成立（差 1 行）。
2. **health 空窗数量**：报告 39，我的秒级复算 41（含 17:49:23→31 与 17:53:33→41 两个 8s 边界窗），cluster 结构一致；属口径/精度差，不是结论性错误。
3. **known_defects.md 引用的 `heartbeat.json` 瞬时计数**（`inventory_fetch_failures=89/496 tick、undecidable=496`）对应报告取样时的旧 guard 进程状态；我在复核时段读取的 `heartbeat.json`（asOfMs=1797510048484）已变为 `inventory_fetch_failures=2 / ticks=7 / undecidable=7`。`inventory.reason=inventory_unavailable`、`error="/session: invalid prokaryon page"`、`transportHealth.f34_to_kernel="abnormal"` 均未变；属于运行时点快照，不是错误。
4. **K2–K13 精确 episode 区间与总计 239.3s/1.45%、11/13 io 重叠比**：未逐条独立复算（只抽查 6+ 个时间点与全部 22 个超时时刻的挂起背景），结论方向一致但精确汇总数未独立验证。

## 仍未闭合的不确定项

- 13 个 K/P episode 的边界定义与总时长（依赖报告脚本口径）未独立复现；只确认其组成事件时刻真实且落入 task/io 挂起背景。
- `provider 内部不可见重试`、7 条空 data assistant 占位原因（报告已列为未闭合，我也未定位）。
- cold/DB 写入阻塞与 HTTP handler 慢的代码级因果未受控复现（只读约束下无法做消融），结论仍停在"强时间相关"。
- `_write_body_bounded` 引入的 commit/时间无法证实（git 仓 0 commit）。

（复核脚本与原始输出：`C:\Users\jopsa\AppData\Local\Temp\opencode\popper_verify\`）
