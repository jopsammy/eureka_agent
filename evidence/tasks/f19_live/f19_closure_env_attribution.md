# F19 闭合登记环境归属调查报告 —— bridge 8770 活动归属（「今日重启 5 次」核验）

> **任务**：F19 闭合登记核验期间只读观测到的 bridge 8770 活动归属调查（人类指定 · 只读取证类）。
> **调查员**：主线程委派 subagent（task 会话 `ses_eeafcea61ffekvi7VGZUW9EIZW`，created 14:18:06）。
> **调查窗口**：2026-10-07 14:18~14:35（本地 +08:00）。
> **纪律执行**：全程只读。零进程操作（未 start/stop/kill/restart 任何进程；进程/端口查询仅 `Get-CimInstance Win32_Process` / 只读 SQLite `mode=ro` / 只读文件与日志）；未触碰 `public/**`、`opencode/**`、`cherry-studio-v1.9/**`、`.trae/specs/**` 的写；除本报告外零写入。
>
> **skill 调用声明**：本调查已显式调用 skill 工具 `popper-sword-coding`（O5 先例）。**适用性声明**：本任务对端 = bridge 进程重启行为的「实际触发者」——其证据分散于共享日志/账本/DB，且存在「声明（GN-004 观测）↔ 磁盘实证」的核对需求，属该 skill「复核 / 审查场景：被声明对象不构成对端、对端是作出声明的那一方」的域；本调查采用其**假设先行 + 证据勘察（file:line/日志行/DB 行）+ 发现可归因锚（红归因三件套思想）+ 器械自检（观测动作发生性）**。**域适配声明**：本任务为「历史痕迹取证」而非「活体故障注入」，六步骨架中「注入设计」退化为**鉴别性判据设计**（下述 §六 的区分力检验），不执行任何注入动作（只读红线所限）；已在结论中标注该退化。

> **结论（先行一句话）**：归属 = **② 其他支线动作**——**F19 零因果**。
> ① 引用的 5 个时点里，**06:09:59 / 06:19:44 / 06:28:58 根本不是 8770 桥**，而是 **F17 R4「d」臂测试桥（端口 8776，sidecar=`test_reports/f17_r4/d/bridge_sidecar.json`）**，由 **F17 R5 B6 对抗验证会话（`ses_eee5ae215ffe0yH82C59PoqElA`）** 逐 run 拉起的编排性重启（`d_d_launch.py runT3/T4/T5`，每次拉起后 ≤4 秒桥启动）；
> ② **13:21:00 的 8770 桥启动 = F20 主控会话（`ses_eee72c49affeC15IV0QnNp87NG`）的应急恢复动作**（`launch_bridge_detached.py`，指向当时 dev KernelManager 的 4097 口）；
> ③ **13:57:11 的 8770 桥重启 = 共享桥守护（SharedBridgeSupervisor）重拉**——直接触发者 = **同一 F20 主控会话 13:57:00.776 主动执行 `Stop-Process -Id 18604 -Force`**（决策原文：「杀掉我方错配桥，让守护按共享语义自动重起（指向 4096）」），守护于 13:57:11 按 `reason='watch'` 重拉。
> 另：8770 桥今日实际还有 **03:47:05 / 03:53:31** 两次启动，同为 F20 主控的 `launch_bridge_detached.py`（03:46~03:53 其 detached 栈恢复期）。**8770 全天 4 次启动全为 F20 栈恢复/重指向动作；「5 次」是把共享账本中混装的 F17 桥事件误算给了 8770。**

---

## 一、先更正前提：「今日重启 5 次」的观测来源与实例混淆

### 1.1 「5 次」= 共享 events.jsonl 的尾部 5 条 P4-3 事件（尾采样偏差）

- P4-3「进程重启：治理内存态四态已显式失效」事件的**发出组件 = 桥进程自身**（`modules/模块0_核适配层/u0_governance_consumer.py:1364` 与 `:1378`——每次桥启动即发一条，落共享 `modules/模块1_治理事件日志/data/events.jsonl`）。
- 今日该账本中 P4-3 事件共 35+ 条（全部为各实例桥启动：f17_r3/f17_r4\d/f17_r5/dev-default/self-iteration…）。**核验时点的最近 5 条恰好是**：06:09:59.811 / 06:19:44.375 / 06:28:58.639 / 13:21:00.444 / 13:57:11.659（`events.jsonl:2454-2458`）。GN-004 观测的「5 次」= 这 5 条（**推断为尾采样**，与其观测文本逐秒吻合）。
- 该账本为**跨实例共享**（各实例桥均注入同一 U1 路径），事件**不含实例标识**——因此「5 次都属于 8770 桥」的归类不成立。以下用 bridge.log 启动行（含 sidecar 路径 + 端口，天然可鉴别实例）逐条还原。

### 1.2 5 个时点的真实归属（bridge.log 磁盘实证）

| # | 时点 | 真实实例 | 端口 | 启动行（bridge.log:行号） |
|---|------|---------|------|---------------------------|
| 1 | 06:09:59.719 | **F17 R4「d」臂测试桥**（sidecar=`test_reports\f17_r4\d\bridge_sidecar.json`） | **8776** | 4886342-4886350 |
| 2 | 06:19:44.297 | 同上 | 8776 | 4886522-4886530 |
| 3 | 06:28:58.564 | 同上 | 8776 | 4886701-4886709 |
| 4 | 13:21:00.370 | **dev-default 桥（8770）**，sidecar=`modules\模块0_核适配层\data\logs\bridge_instance.json`，**上游 kernel=http://localhost:4097** | 8770 | 4888183-4888191 |
| 5 | 13:57:11.579 | **dev-default 桥（8770）**，上游 kernel=`http://127.0.0.1:4096` | 8770 | 4898449-4898457 |

> 鉴别器（区分力声明）：启动行的 `桥实例归属件已落盘` 路径 + `bridgePort` + `-> u0_kernel_adapter -> <kernel>` 三元组可直接区分实例。若 06:xx 三行显示的 sidecar 是 modules 路径且端口 8770，则「F17 归属」结论即刻翻转为假——实际显示 `f17_r4\d` + 8776，故归属成立（§六 器械自检）。

---

## 二、逐时点触发者（全部指向其他支线；含直接命令证据）

### 2.1 06:09:59 / 06:19:44 / 06:28:58 —— F17 R5 B6 会话的「d」臂 run 编排

- 触发会话：`ses_eee5ae215ffe0yH82C59PoqElA`（标题「F17 R5 B6 对抗验证」，main DB）。
- 直接命令（DB part，逐字）：
  - `06:09:55` `bash: python "D:\eureka_agent\test_reports\f17_r4\d\d_d_launch.py" runT3 YR6A; Start-Sleep -Seconds 40; ...` → 4 秒后桥 8776 启动（06:09:59.719）。
  - `06:19:40` 同会话 `bash: python "...\d_d_launch.py" runT4 YR6A; Start-Sleep -Seconds 500; ...` → 4 秒后桥启动（06:19:44.297）。
  - `06:28:54` 同会话 `bash: python "...\d_d_launch.py" runT5 YR6A; Start-Sleep -Seconds 500; ...` → 4 秒后桥启动（06:28:58.564）。
- 性质：**测试臂编排性重启**（每个 run = 重拉 d 臂实例栈，含其独立桥 8776）；桥先死于「SSE 断流重连 3 次耗尽」形态（bridge.log 各行前驱行：06:04:56.897 / 06:14:40.630 / 06:24:19.133 均为 `SSE 桥接流终止（断流重连 3 次耗尽）`），随后被下一 run 重拉。**与 8770、与 F19 均无任何关系。**

### 2.2 13:21:00 —— F20 主控会话的应急恢复（8770 指向 4097）

- 触发会话：`ses_eee72c49affeC15IV0QnNp87NG`（标题「继续F20任务闭合与subagent调度」）。
- 直接命令链（DB part 逐字）：
  - `13:20:54.612` TEXT：「核已在 **4097**（dev 的 KernelManager free-scan 定口；4096 为他人历史占用所致）。桥须指向 4097。更新桥启动器并重启 + 验证：」
  - `13:20:55.094` `edit C:\Users\jopsa\AppData\Local\Temp\opencode\launch_bridge_detached.py`：注入 `env["EUREKA_KERNEL_BASE_URL"] = "http://localhost:4097"`。
  - `13:20:56.221` `bash: ... python C:\Users\jopsa\AppData\Local\Temp\opencode\launch_bridge_detached.py; ...` → 输出逐字：「`bridge launched pid 18604` / `8770 LISTEN owner=18604` / `bridge HTTP 200`」。
- 背景（同会话文本）：时间跳变后发现「我方桥已死」，核由 dev KernelManager 起在 4097（4096 被他人历史占用）；此举为恢复其栈的桥链路。**13:21:00.370 的 bridge.log 启动行与此命令输出逐字吻合。**

### 2.3 13:57:11 —— F20 主控「杀错配桥 → 守护重拉」（同一会话，两段证据）

- `13:56:57.323` TEXT（决策原文）：「核 4096 已由新 dev 拉起；**start_dev.py（PID 26740）在跑 = 桥守护在位**。我方桥指向已死的 4097——处置：**杀掉我方错配桥，让守护按共享语义自动重起（指向 4096）**：」
- `13:57:00.776` `bash`（命令原文节选）：`"=== kill our mispointed bridge 18604 ==="; Stop-Process -Id 18604 -Force -ErrorAction SilentlyContinue; "killed"; Start-Sleep -Seconds 14; ...` → 输出逐字：「`killed` / `8770 owner=3160 (python) start=13:57:11` / `HTTP 200`」。
- 磁盘实证对齐：
  - 旧桥（pid 18604）**最后一行日志 = 13:57:03.402**（`bridge.log:4898448`，`GET /api/governance/checkpoint?ref=health_check 200`——即 kill 命令内的 pre-kill 探测），**无任何 shutdown/退栈行 ⇒ 硬杀形态**（与其为 `Stop-Process -Force` 一致）。
  - 共享守护事件（`test_reports/bridge_guardian_events.log` 今日 5 行）：`13:57:10.809 sidecar_stale_cleared(sidecar_pid=18604)` → `13:57:11.133 respawn(generation=1, pid=3160, reason="watch")` → `13:57:11.703 respawn_ok` → `13:57:11.705 sidecar_ok`。
  - 该事件序列与 `bridge_guardian.py` 的 `SharedBridgeSupervisor._restart_once(reason='watch')`（`:579-647`）完全同构（无 `dead` 事件 ⇒ 非进程内 BridgeGuardian，而是跨实例共享守护）；`poll_once`（`:703-712`）在端口空闲 + healthz 失败时触发 `_restart_once`。
  - 新桥启动行 = `bridge.log:4898449-4898457`（13:57:11.579，上游 127.0.0.1:4096），父进程 = `start_dev.py`(PID 26740)（`Get-CimInstance` 只读实证：`PID 3160 ParentProcessId=26740`）。
- **结论：13:57:11 的重启不是崩溃自愈，而是「人为（会话）杀桥 → 共享守护按共享语义重拉」的确定性链路。**

### 2.4 补全：8770 桥今日完整启动史（另有 03:47 / 03:53 两次，同为 F20）

- `03:47:05.914`（`bridge.log:4869639-4869647`）与 `03:53:31.008`（`bridge.log:4871957-4871965`）两次 8770 启动：F20 主控会话同窗口命令 —— `03:46:12` `bash: python C:\...\launch_dev_detached.py`（其 detached dev 拉起）；`03:47:04` 与 `03:53:23` 两次 `bash: python C:\...\launch_bridge_detached.py; ...`（桥拉起/重拉）。窗口内该会话另在做 `repair_submission_ledger.py` 账本修复（W3b 双写竞态修复批）。
- 因此 **8770 桥今日实际启动 4 次：03:47:05 / 03:53:31 / 13:21:00 / 13:57:11——全部为 F20 栈恢复/重指向动作**；所谓「5 次」中无一次属于 F19。

---

## 三、F19 因果性排查（逐项否证）

| # | 检验项 | 结论 | 证据 |
|---|--------|------|------|
| 1 | F19 写面是否含 bridge/start_dev/守护链路？ | **否** | F19 spec 写面（`spec.md:11` frontmatter + §八 L494）= `cherry-studio-v1.9/src/renderer/src/**` + `cherry-studio-v1.9/src/main/services/agents/**`。bridge 启动链路 = 根级 `start_dev.py` / `bridge_guardian.py` / `modules/模块0_核适配层/u0_http_bridge.py`，均不在写面。 |
| 2 | F19 变更档是否实际改过 module0 文件？ | **否** | `20261006_模块0_F19R3b能力穿透放开.md` 的 related_files 列了 `u0_governance_consumer.py` / `u0_subagent_signal.py`，但**文档自身 §1.3/§2.2 声明 P2c「只出设计报告，不实现」**；磁盘 mtime 实证：`u0_governance_consumer.py` = 2026-10-01 17:02:28、`u0_subagent_signal.py` = 2026-10-01 10:41:14（**均早于 F19 各批**，未改）。 |
| 3 | 13:50~14:05「零进程操作纯文档批」是否可信？ | **是** | 主线程会话 `ses_eee73e697ffe3apgPcu1BU2Vya` 该窗 DB parts 全为 read/edit/bash（文档列举与读取）；无进程操作命令。GN-004 自身扫描（14:02:49 留痕输出）：「红线面基本干净（public/ 43 文件零 10-07 改动；rules/ 零触碰；**cherry/src 与 modules 无源代码改动**）」。 |
| 4 | 13:57 重启是否由 F19 核验（GN-004）造成？ | **否** | GN-004 会话 `ses_eeb0f52ddffeAb6uEgfTOcS7ZD` **创建于 13:57:59**，晚于 13:57:11 重启；其全部工具调用为 glob/bash/read/python 文件取证（无进程操作、无 HTTP 写）。 |
| 5 | 13:57 重启是否由主线程会话造成？ | **否** | 主线程会话 13:56:30~13:57:08 为 spec/README/文档读取与日期查询（DB parts 逐条）；无 kill/restart。 |
| 6 | P4-3 事件是否 F19 引入的新机制？ | **否** | 该事件为 bridge 既有启动行为（`u0_governance_consumer.py:1364,:1378`），历史可回溯至 2026-09-04（`bridge_20260904_r1r5.bak.log:5793`）。 |

---

## 四、14:03~14:06 的持续请求方（GN-004 观测复核）

- **实测（bridge.log 13:10~14:20 窗口逐分钟统计）**：14:03~14:06 每分钟请求 = healthz 209/188/187/203（200 为主，零散 500 为客户端中止噪声，见下）、`/api/session/status` 43/40/40/48、`/api/governance/child/*/status` 44/37/41/57——**全部为只读轮询（GET，200）**，无任何写路径、504/502 洪峰。
- **请求方构成（可从常驻态推定到「服务/实例类」粒度）**：
  1. **共享桥守护 1Hz × 每个在跑的 start_dev**：`SharedBridgeSupervisor.run → poll_once`（`bridge_guardian.py:714-726`，`SHARED_POLL_INTERVAL_S=1.0` 每轮 healthz）。当前在跑两套共享栈（dev-default 26740、dev-100 28348）⇒ ≈2~3 次/秒 healthz 与实测 3.3 次/秒吻合。
  2. **常驻 dev 实例（agents 页面）对 `/api/session/status` 与 `/api/governance/child/*/status` 的周期轮询**（委派状态/子会话状态呈现；dev-default 与 dev-100 共用 8770 共享桥）。
  3. **blackbox 面板/探针**：`POST /api/blackbox/units/touch` 与 `units/pending/ledger-tail`（13:57 前后高峰，其后稀疏）。
- **性质**：共享桥被多实例持续只读轮询属**正常共享形态**；GN-004 观测到的「连续 200」= 正常服务态，非异常轰击。
- **14:04:57 的 `detect_occupied_no_health` WARN（守护事件）与散点 healthz 500 的成因**：均为**客户端中止**形态——`桥接处理异常 GET /healthz: ConnectionAbortedError: [WinError 10053]`（服务端在应答前客户端已断，uvicorn 记 500；`test_reports/bridge_stderr.log` 多次逐字可见，如 13:57:39/14:05:03/14:20:31）。诱因 = 高频短超时探针在负载下的正常中止，**非桥故障、非 F19**；守护按协议保守跳过（`poll_once` 命中 `port_listening + healthz fail` → `detect_occupied_no_health`，不动作），无重拉。

---

## 五、性质判定（编排性 vs 崩溃自愈）汇总

| 时点 | 实例 | 类型 | 判定 |
|------|------|------|------|
| 06:09:59 / 06:19:44 / 06:28:58 | f17_r4\d（8776） | F17 run 编排重拉（前驱为 SSE 断流耗尽形态） | **编排性**（测试臂） |
| 03:47:05 / 03:53:31 | dev-default（8770） | F20 detached 栈恢复（launch_bridge_detached.py） | **编排性**（会话动作） |
| 13:21:00 | dev-default（8770） | F20 应急恢复（指向 4097） | **编排性**（会话动作） |
| 13:57:11 | dev-default（8770） | F20 主动杀桥（13:57:00.776）→ **共享守护重拉**（13:57:11） | **编排性（人为触发）+ 守护按协议自愈重拉**；非崩溃自愈 |

- **无证据显示任何一次是「崩溃自愈」**：8770 旧桥 18604 的死亡为硬杀（无退栈/无 traceback、`Stop-Process` 命令在案）；F17 三次为 run 周期重拉；03:47/03:53 为显式 launcher 拉起。
- **F19 批 bug：无。** 无任何 F19 命令、无 F19 写面文件参与、无 F19 会话在触发链上。

---

## 六、器械自检（观测动作发生性）与区分力检验

- **观测动作确实发生**：上述每个时点均有磁盘级证据（bridge.log 行 + sidecar 路径 + DB part 原文 + 守护事件）；文件读取均非空（bridge.log 4,919,737 行、守护事件 436 行、两 DB 可查）。
- **区分力（非恒真）**：
  - 实例鉴别器 = 启动行的 sidecar 路径/端口三元组——若 06:xx 三行是 `modules\...bridge_instance.json`+8770 而非 `f17_r4\d`+8776，本报告第二条结论翻转为假；
  - kill 链路鉴别器 = F20 命令输出「`8770 owner=3160 (python) start=13:57:11`」与守护事件 `respawn(pid=3160, reason=watch)`、bridge.log 新启动行（上游 4096）三重一致——若三者时间/pid 不一致，该归属翻转；
  - 时间对齐：`d_d_launch.py runT3/T4/T5`（DB）→ 桥启动（bridge.log）逐次 +4 秒，若时序错位则归属翻转。
- **反事实注意**：共享 events.jsonl 无法区分实例，仅凭其尾部 5 条无法得出「哪座桥」——本报告结论依赖 bridge.log 的实例标识行与 DB 命令原文，不依赖该账本本身。

---

## 七、对 F19 证据有效性的影响评估与风险提示

| 项 | 判定 | 理由 |
|----|------|------|
| F19 闭合登记核验（GN-004）证据受影响？ | **不受影响** | 重启链路与 F19 会话/写面零交集；GN-004 的调查对象为文档锚点原文与哈希链（文件级），桥活动不改变其证据；其报告自身已如实登记「runtime 文件批窗内更新」观察项。 |
| 「bridge 8770 被持续请求」影响 F19 判定？ | **不受影响** | 只读轮询（§四）；F19 的证据面为渲染/委派 DOM 与文档哈希，不依赖桥静默假设。 |
| 未来涉桥断言的风险 | **提示** | ① 8770 桥为**共享桥**且被多实例轮询/重启（本报告为其今日 4 次启动记谱），任何「bridge.log/instance.json 前后唯一哈希/静默窗口」类断言**不可用**；② **本调查进行中（14:25:19-14:25:30）F17 R5 B6 会话（`ses_eee5ae215...`）正在编辑 `modules/模块0_核适配层/u0_http_bridge.py`**（改后 sha256=`A552A358F337E033E059B79AA181E560ACF6C3EE5BE8FD72F00B7EB7A8A9FE17`，其后 `py_compile` + `pytest test_u0_http_bridge.py` 在跑）——**属并发支线改动，非本任务面**，任何后续对桥源的引用请以改后口径为准；③ F21 的实例拉起（`EurekaInstanceLauncher`，13:57:05 dev-100 / 13:57:52 self-iteration，父进程=Cherry 主进程 23196）与本次重启无因果（`--no-kill`、桥口不在其清场面、且 13:57 重拉发生的直接原因已锁定为 F20 杀桥），但属同窗环境活动，登记备查。 |
| F19 证据中「跨批红 F17·F20」关联 | **已具象化** | 本次实证给出了「F20 栈恢复动桥」与「F17 测试臂拉桥」两条具体机制，可作为 F19 note 中跨批红条目的环境侧注脚。 |

---

## 八、未独立验证项 / 残留（如实登记）

1. **14:03~14:06 逐请求级客户端身份未下钻**：access log 无 UA 字段，只能到「服务/实例类」粒度（守护 1Hz + 常驻实例轮询 + blackbox）；未做实例侧请求日志比对（低价值、需动实例侧观测）。
2. **03:47 之前的旧 8770 桥死亡原因未重建**：bridge.log 在 06:36:15→13:21:00 为全静默段（其间含 F20 所述「我方桥已死」），其死亡时点/方式（疑似随其宿主 detached 栈收歇）无磁盘直接证据；在本次调查焦点（5 时点）之外，登记为残留。
3. **13:57 杀桥的「命令完整回显」**：DB part 中该 bash 的 output 逐字含「killed / 8770 owner=3160 (python) start=13:57:11」，但 `Stop-Process` 命令行在工具输出中截断前仅展示一次（已含 `Stop-Process -Id 18604 -Force`），无更细的 Windows 事件日志级证据（只读红线内未取）。
4. **GN-004「5 次」的原始出处判断为尾采样（推断）**：未在其会话 parts 中逐条定位「为何取这 5 条」的原文（其审查正文已由主线程掌握）；本报告的实例分解不依赖该推断。
5. **F17 会话 `d_d_launch.py` 的 06:09:55 命令所在 part** 已逐字取得（runT3），三次 run 均有 DB 原文；「桥先死于 SSE 断流耗尽」形态的因果（run 收尾杀核→桥 SSE 副作用）未展开（属 F17 面）。

---

## 九、登记文本（可直接粘贴进锚点 / note / 呈报）

> **F19 闭合登记环境归属调查（2026-10-07）**：bridge 8770「今日重启 5 次」经磁盘实证更正为**实例混淆**——06:09:59 / 06:19:44 / 06:28:58 三次为 **F17 R4「d」臂测试桥（8776，sidecar `test_reports/f17_r4/d/`）**，由 F17 R5 B6 会话（`ses_eee5ae215…`）`d_d_launch.py runT3/T4/T5` 编排重拉；13:21:00 与 13:57:11 两次为 **dev-default 8770 桥**，均由 **F20 主控会话（`ses_eee72c49…`）** 动作触发（13:21=应急恢复指向 4097；13:57=主动 `Stop-Process -Id 18604` 杀错配桥后共享守护 `reason=watch` 重拉指向 4096）；8770 另有 03:47:05 / 03:53:31 两次启动（同为 F20 `launch_bridge_detached.py`）。**归属 = 其他支线动作（F17 测试臂 / F20 栈恢复），F19 零因果**；性质 = 编排性重启 + 守护按协议重拉，**非崩溃自愈、非 F19 bug**；14:03~14:06 持续请求 = 守护 1Hz + 常驻实例只读轮询（全 200），非异常。风险提示：8770 为共享桥，涉桥断言不可用静默/唯一哈希假设；调查期间 F17 于 14:25 编辑 `u0_http_bridge.py`（并发改动登记）。报告：`test_reports/f19_live/f19_closure_env_attribution.md`。

---

## 附：复算命令与材料索引（只读）

- 守护事件：`Get-Content test_reports/bridge_guardian_events.log | Select-String '2026-10-07'`（今日 5 行）。
- 桥启动/死亡行：`python`（切片读 `modules/模块0_核适配层/data/logs/bridge.log`，勿全量载入；今日关键行号：4886342/4886522/4886701/4888183/4898448/4898449）。
- 触发命令原文（DB `mode=ro`）：
  - main DB parts，`ses_eee72c49affeC15IV0QnNp87NG`：13:20:54.612 / 13:20:55.094 / 13:20:56.221；13:56:57.323 / 13:57:00.776。
  - main DB parts，`ses_eee5ae215ffe0yH82C59PoqElA`：06:09:55 / 06:19:40 / 06:28:54。
  - main DB parts，`ses_eee72c49…`：03:46:12 / 03:47:04 / 03:53:23。
- 进程/端口（只读、双栈全 owner 去重）：`Get-CimInstance Win32_Process`（本报告引用的 PID：3160=桥、26740=start_dev、23196=dev electron、8412=kernel 4096）。
- 桥源并发改动核对：`Get-FileHash modules/模块0_核适配层/u0_http_bridge.py -Algorithm SHA256` → `A552A358…`（2026-10-07 14:25:30，F17 R5 B6 会话改）。
