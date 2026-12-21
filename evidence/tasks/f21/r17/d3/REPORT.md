# F21 R17 · lane D3 报告 —— 发送入口 5.5s 未细分段的日志级定位

- **任务**：R17 D3「发送入口 5.5s 未细分段（5494ms）的日志级定位」
- **模式**：纯只读取证（未启动任何 dev/核/桥；未改任何代码；未插桩）
- **执行时间**：2026-10-11
- **主样本**：R16 n4 探针 —— cherry `session_1791722020344_z5mc9sst8` / 核 `ses_ed5062709ffevaOnVtc3HlDa8t`，t0（按下 Enter）= `1791722378787` = 本地 **20:39:38.787**
- **一句话结论**：5494ms 中 **5094ms（92.7%）** = **`captureBaseline`（首发送会话基线快照：BFS 2000 文件全量指纹 + ≤256KB 文本内容快照写盘 18.5MB）**——它在 `sendKernelPrompt` 之前被同步 `await`（`EurekaAgentService.runInvocation` L986←L989）；剩余 324ms = round 快照 + 桥转发 + 核落库（≈ n3 轻载口径）。**瓶颈不在网络/桥/核，而在 cherry 主进程发送前置 hook 的同步 IO。**

---

## 一、时间线重建（主样本，全毫秒；本地时间 = 核日志 UTC + 8h）

| # | 本地时刻 | 相对 t0 | 事件 | 证据（源:行号/字段） |
|---|----------|---------|------|----------------------|
| 0 | 20:39:38.787 | 0 | 探针按下 Enter | R16 n4 报告 t0（本 lane 未重复验证） |
| 1 | ~39.177 | +390ms | 乐观渲染出现 | R16 n4 报告（乐观渲染 +390ms） |
| 2 | 39.510 | +723ms | **核会话创建** `message=created` | 核日志 `opencode.log` L524529 `time.created=1791722379510` |
| 3 | 39.538 | +751ms | 桥→核 `POST /session` 200 OK | `bridge.log` L14502 `HTTP Request: POST http://127.0.0.1:4096/session "HTTP/1.1 200 OK"` |
| 4 | 39.560 | +773ms | cherry→桥 `POST /api/session` 200 | `bridge.log` L14503 |
| 5 | 39.586 | +799ms | `Kernel mirror session registered`（zjwwtbui0） | cherry 57 日志 L4982（id 前缀 epoch 1791722379586） |
| 6 | ~39.6x | ~+820ms | captureBaseline 写盘开始（快照目录首笔写入） | `.snap` 目录实体 mtime 20:39:39（磁盘取证） |
| 7 | **44.680** | **+5893ms** | **captureBaseline 完成（清单写完）** | baseline json `capturedAt: 2026-10-11T12:39:44.680Z` + cherry 57 日志 L5000 `session baseline captured`（fileCount 2000, snapshotBytes 18,524,620） |
| 8 | ~44.68–45.0 | — | `captureRoundSnapshot`（dirtyCount=2, capturedCount=0）+ `sendKernelPrompt` 发起 | cherry 57 日志 L5001 |
| 9 | **45.004** | **+6217ms** | **核 user msg 落库** | DB `message.time_created=1791722385004`（msg_12af9ee6c001Och80Hlg2MhrMe） |
| 10 | 45.028 | +6241ms | 核 `loop step=0`（开始处理 prompt） | 核日志 L524530 |
| 11 | 45.048 | +6261ms | 核 `prompt_async` 转发完成（204） | `bridge.log` L14515 |
| 12 | 45.109 | +6322ms | cherry→桥 `POST .../prompt` 200（发送调用返回） | `bridge.log` L14517 |
| 13 | ~45.233 | +6446ms | DOM 核 id 替换 | R16 n4 报告（+6446ms） |

**t0 校验（双源逐位一致）**：`t0+723ms = 1791722379510 ≡ 核 time.created`；`t0+6217ms = 1791722385004 ≡ DB user msg time_created` —— 探针观测与核/DB 真值毫秒级互证。

### 5494ms 未细分段的最终三段切分（会话创建 39.510 → 落库 45.004 = 5494ms）

| 段 | 区间 | 时长 | 占比 | 内容 | 依据 |
|----|------|------|------|------|------|
| A | 39.510 → 39.586 | 76ms | 1.4% | 会话创建收尾 + 镜像登记 | 事件 2→5 |
| **B** | 39.586 → 44.680 | **5094ms** | **92.7%** | **`captureBaseline`（全量基线捕获：枚举 + 指纹 + 18.5MB 快照写盘 + 清单写盘）** | 事件 5→7 + baselines 实体 |
| C | 44.680 → 45.004 | 324ms | 5.9% | `captureRoundSnapshot` + `sendKernelPrompt` + 桥转发 + 核建 user msg | 事件 7→9 |
| — | 合计 | **5494ms** | 100% | | 三段加总 = 76+5094+324 = 5494 ✓ |

### 代码级归属（为什么 5.1s 阻滞在发送链上）

`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`：
- L984-990：`// 首指令——顺序前置（await 在 sendKernelPrompt 之前，首改动不漏计）` → **L986 `await runBeforeFirstPrompt(...)` → L989 `await this.sendKernelPrompt(...)` → L990 log `Eureka prompt submitted`**。
- `sessionBaseline.ts` L600-630：`runBeforeFirstPrompt` 依序 await 注册的 handler；`idePanelBaselineWiring` 注册内容 = `captureBaseline`（幂等：首轮落清单）+ `captureRoundSnapshot`（每轮）。
- `captureBaseline`（L247-324）：BFS 枚举 ≤2000 文件（`BASELINE_MAX_FILES` L63）→ 逐文件 stat + ≤2MB 读 + MD5 → **≤256KB 文本逐文件写内容快照到磁盘**（L277-294，预算 32MB）→ 清单 JSON 写盘（L316）。
- 实体佐证：`baselines/session_1791722020344_z5mc9sst8.snap/` = **1858 文件 / 18,527,474 B**；`.json` 清单 = 385,586 B（mtime 20:39:44）。

> 口径：本 lane 主攻 39.510→45.004 段。t0→39.510 的 723ms（渲染层→主进程→桥→核建会话）已由 R16 n4 细分，不重复。

---

## 二、对照样本（4 个独立会话 + 2 个二次发送）

数据源：cherry 56/57 日志 + 各会话 baseline json `capturedAt` + 核 DB。**模式高度一致**：

| 样本 | 会话创建（日志，秒级/ms） | baseline 完成（capturedAt，毫秒） | user msg 落库（DB） | 创建→baseline | baseline→落库 |
|------|--------------------------|-----------------------------------|---------------------|---------------|----------------|
| 19:58 `ses_ed52c4467…` | 19:58:01（秒级） | 19:58:04.710 | 19:58:04.861 | ≈3.6s | 151ms |
| 19:59 `ses_ed52b366b…` | 19:59:10（秒级） | 19:59:14.716 | 19:59:14.958 | ≈4.6s | 242ms |
| 20:03 `ses_ed52757d…` | 20:03:24（秒级） | 20:03:28.373 | 20:03:28.587 | ≈4.2s | 214ms |
| 20:15 `ses_ed51c916…` | 20:15:10（秒级） | 20:15:14.089 | 20:15:14.335 | ≈4.0s | 246ms |
| 20:39 探针（毫秒精确） | 20:39:39.510 | 20:39:44.680 | 20:39:45.004 | 5.170s | 324ms |

- 全部 5 个样本：**首发送延迟 ≈ captureBaseline 耗时（3.6–5.2s）+ 尾链 150–330ms**；尾链与 n3 轻载对照（经桥 POST 169–342ms）逐项吻合。
- 各样本 `session baseline captured` 日志与 `Eureka prompt submitted` 日志均在同一/相邻秒（先 baseline 后 submit，串行结构），baseline json 均 ≈18.5MB/2000 文件（截断）——**与工作区体量绑定，与具体会话无关**。

**二次发送（对照）**：
- 20:16:51（ejmekp6mf 第二轮，健康期）：round 快照 + prompt + 落库（20:16:51.306）**同秒完成**——已有 baseline 时幂等跳过全量捕获，仅轮快照增量。
- 20:04:34（eolef1yub 第二轮，**桥不健康期**）：round captured 20:04:31 → prompt 20:04:34（+3s）——该时段 guardian `detect_occupied_no_health`（20:04:08/18）+ 主进程 `TimeoutError / fetch failed / failing closed` 群发；+3s 精确归属**当前不可判定**（桥不健康或治理链超时介入），**不影响主结论**（主结论基于 4 个健康样本 + 探针样本）。

---

## 三、盲区清单（钉不到的部分）

| # | 盲区 | 原因 | 可否旁证夹逼 |
|---|------|------|--------------|
| 1 | 渲染层 Enter → 主进程 IPC 到达时刻 | 渲染层无毫秒日志；主进程首行为秒级 `Creating streaming message` | R16 n4 探针 +390ms 乐观渲染可部分桥接 |
| 2 | `runInvocation` / `runBeforeFirstPrompt` 进入时刻 | 无日志（首锚点 = mirror registered 39.586；.snap mtime 39 秒级） | captureBaseline 起点误差 ≤~0.2s（P99 影响 <4%） |
| 3 | **captureBaseline 内部粒度**（枚举 / 指纹 / 快照写盘 / 清单写盘 各自耗时） | 无中间日志 | 总量已钉（5094ms）；内部分割需插桩 |
| 4 | captureRoundSnapshot 起止（主样本） | 仅完成日志（44 秒）；与 baseline 完成同秒，毫秒边界未知 | 段 C 总量 324ms 已钉 |
| 5 | **cherry 主进程日志仅秒级时间戳**（JSON `timestamp` 无 ms） | 日志框架分辨率缺陷（最大盲区源） | 少数字段含 epoch ms（会话 id 前缀 / F20-MIRROR-DIAG `t` 字段）可补 |
| 6 | 桥「请求到达时刻」 | `u0_http_bridge.py` 判读：`time.perf_counter` 仅用于 SSE 帧延迟（L524-535）与 SSE client check（L2225-2230）；无 HTTP 入口计时 / 无 `add_middleware`；uvicorn access log 仅完成时刻 | 两端夹逼：send 发起（44.68 后）→桥完成 45.109，段 ≤429ms |
| 7 | 核：prompt 到达 → loop start | 无中间日志（loop 为第一条，45.028） | 落库 45.004→loop 45.028 = 24ms，已极细 |
| 8 | DB「落库完成」vs `time_created` | time_created 为创建时刻语义，commit 完成时刻不可分离 | 语义近似足够（与桥完成 45.109 差 <105ms） |

---

## 四、插桩设计预案（只设计，不动手；若人类批准另批执行）

**目的**：把盲区 2/3/4 细分（captureBaseline 内部四段），验证「mirror registered → captureBaseline 开始」之间的 gap。

**点位（全部只加日志行，不改逻辑/签名/await 顺序）**：

| 文件 | 位置 | 打点 |
|------|------|------|
| `sessionBaseline.ts` | `captureBaseline` L247 入口 / L304 枚举循环出口 / L305 sort 后 / L315 清单写前 / L316 后 | 各记 `Date.now()`，出口处聚合一行 debug：`{total, enum, fingerprint, snapWrite, manifestWrite, fileCount}` |
| `sessionBaseline.ts` | `captureRoundSnapshot` L345 入口 / L390 出口 | 同上聚合一行 |
| `EurekaAgentService.ts` | L898 `runInvocation` 入口 / L986 前 / L986 后 / L989 后 | 记 `beforeHookMs`, `sendPromptMs`（L990 已有 prompt submitted） |

**形式与生产不扰**：`logger.debug` 级（生产 info 档不输出）+ 可选 env 开关 `EUREKA_PERF_TRACE=1`；一次性聚合打印（每函数 1 行，防日志洪水）；无子进程、无窗口问题。备选（更大侵入，不建议先行）：`process.hrtime.bigint()` 独立 dev 文件——先做 logger 版即可满足细分。

**复跑配方**：任一「打开新会话 + 发送一条消息」动作（如 R16 n4 探针：CDP 打开新会话 → 原生 setter 注入文本 + Enter）；抓 cherry 日志 60s 窗口（`scan_d3.py` 模式改关键词）；与 baselines json `capturedAt`、桥日志、核日志、DB 四方对照。**预期可细分结果**：enum（BFS readdir） vs fingerprint（stat+read+MD5） vs snapWrite（18.5MB 写盘） vs manifestWrite；据此决定修复方向（异步化 / 延后 / 增量 / 降噪）——**属 R17 后续批决策**。

**插桩的红先证要求**：新日志文本先在**旧日志**空扫验证 0（红）→ 新跑后命中 >0（绿）；再对「enum/fingerprint/snapWrite 三段耗时排序」做反事实断言（红）→ 正向断言（绿）。

---

## 五、器械自检 + 红先证

### 5.1 器械自检（观测动作发生性，全部只读）

| 项 | 结果 |
|----|------|
| cherry 57 窗口扫描 | hits=554（kept 500，截断登记）|
| bridge_tr / bridge_big 窗口扫描 | 各 hits=50（两文件为同一日志流副本，差异仅为中文编码 mojibake，见 `diff_bridge_files.txt`）|
| 核日志窗口扫描（UTC 12:39:3x/4x） | hits=39 |
| 核日志探针会话扫描 | hits=17 |
| cherry 会话 id 扫描（56/57） | 57: hits=631；56: hits=0（构造性：会话注册在 57）|
| baselines 实体 | `.snap` 1858 文件 / 18,527,474 B；`.json` 385,586 B；capturedAt 与日志同刻 |
| 双源时间互证 | 核 `time.created=1791722379510 ≡ t0+723ms`；DB `time_created=1791722385004 ≡ t0+6217ms`（逐位一致）|

### 5.2 红先证（判据能红，`red_first_proof.txt` 全文留存）

| 编号 | 判据 | 结果 |
|------|------|------|
| RED-1 | 不存在会话 id 查 DB message | rows=0 ✓ |
| RED-2 | 不存在关键词扫 cherry57 | hits=0 ✓ |
| RED-3 | 不存在 UTC 窗口扫核日志 | hits=0 ✓ |
| GREEN-1 | 真实会话 id 查 DB | rows=5 ✓ |
| GREEN-2 | 真实关键词扫 cherry57 | hits=2 ✓ |
| GREEN-3 | 真实 UTC 窗口扫核日志 | hits=7 ✓ |

复算命令：`python db_query.py` / `python db_query2.py` / `python scan_d3.py small|kernel|ids|kernelids|bridgebig` / `python red_first_proof.py`（全部只读，脚本存于本目录）。

---

## 六、证据索引

**本目录（`D:\eureka_agent\test_reports\f21\r17\d3\`）**：
- `REPORT.md`（本报告）
- `cherry57_win_2039.txt` / `cherry57_ids.txt` / `cherry56_ids.txt`
- `bridge_tr_win_2039.txt` / `bridge_big_win_2039.txt` / `diff_bridge_files.txt`
- `kernel_win_2039.txt` / `kernel_probe_ses.txt`
- `red_first_proof.txt`（红先证输出）
- 脚本（复算用，只读）：`scan_d3.py` / `db_query.py` / `db_query2.py` / `red_first_proof.py`

**外部源（只读引用）**：
- cherry 主进程日志：`C:\Users\jopsa\AppData\Roaming\CherryStudioDev\logs\app.2026-10-11.56.log` / `.57.log`
- 桥日志：`D:\eureka_agent\test_reports\bridge_stderr.log`（mojibake 副本）+ `D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log`（UTF-8 正本，657MB）
- 核日志：`C:\Users\jopsa\.local\share\opencode\log\opencode.log`（L524523-L524561 为探针窗口）
- 核 DB：`C:\Users\jopsa\.local\share\opencode\opencode-dev.db`（ro）
- baseline 实体：`C:\Users\jopsa\AppData\Roaming\CherryStudioDev\ide_panel\baselines\session_1791722020344_z5mc9sst8.{json,snap}`
- 代码锚点：`cherry-studio-v1.9\src\main\services\idepanel\sessionBaseline.ts` L247-324 / L345-392 / L600-630；`cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts` L883 / L898 / L984-990 / L1211

---

## 七、残余与边界声明

1. 本 lane **只定位不修复**；修复方向（baseline 异步化 / 延后 / 增量 / 降噪 2000 文件窗口）属 R17 后续批，待人类裁决。
2. 对照样本「会话创建」为秒级日志口径（除探针），对应「创建→baseline」列有 ±1s 级不确定度；探针样本全毫秒精确。
3. 20:04 二次发送 +3s 特例（桥不健康期）登记为旁注，未展开归因。
4. 全程未启动任何服务、未改任何代码、未插桩；单次耗时段落均 <5min；脚本仅读且带 deadline。
