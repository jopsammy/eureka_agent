# F701-a P0 只读诊断（dev-53 / dev-56 冻结）· 2026-11-15

> 角色：F701-a P0 只读诊断叶（fresh），向 F701-a-PL 汇报。
> 边界：**本轮未起任何 live 实例；未改产品 / 契约 / public / 共享面；未按名杀进程。**
> 写面：仅本目录。所有结论三值；推断标 `[推断]`。
> 复算：本目录 `*.py` 全部只读（日志 / sqlite `mode=ro`）。

## 0. 一句话

`Kernel mirror session registered` 的 7,238 条**不是自激无限循环**，而是**每次冷启动把共享核的整段历史（8,429 个 kernel session）全量镜像进新实例 DB**的**有界突发**（gap heal 300 条 + reconcile 120s 预算）。dev-54/55 同样跑完 8.4k/8.2k 突发却未冻结 ⇒ **突发本身不足以解释冻结**；冻结时真实差异仍是 `当前不可判定`，但有两条**新的、未被此前假设覆盖**的静态线索：① 冻结前最后一笔写 = `D:\eureka_agent\.eureka\sessions.index.jsonl`（33.2MB / 85,788 行，跨实例共享、同步 append）；② 20:06:43 之后进程 10 分钟**零日志 / 零 DB 写 / 零索引写**却 95.3% CPU。

## 1. 时间线（原始行号 / 时间戳）

### dev-56（offset 56，`test_reports/f701a/is/n_slo/dev/dev56_stdout.log`，43,787 行）

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 20:04:33 | 启动横幅；端口谱 5229/9389/23389；核 4096 共享复用 | `dev56_stdout.log:1-11` |
| 20:04:43.396 | `kernel mirror registration started {reconcileDelayMs:20000, maxAttempts:10, retryCapMs:180000}` | `:68-71` |
| 20:05:01.063 | 首条 `Kernel mirror session registered`（gap heal 段） | `:340` |
| 20:05:04.310 | `kernel mirror gap heal done {listed:8429, created:300, skippedKnown:0, skippedExisting:0, failed:0, truncated:true}` | `:2140-2147` |
| 20:05:04.371 | `delegation presentation backfill done {listed:8429, backfilled:0, skippedNoParent:4847}` | `:2149-2152` |
| 20:05:04 → 20:06:43 | reconcile 段持续登记 | `:2153-43783` |
| 20:06:43.043 | **最后一条** `Kernel mirror session registered` | `:43783`（块首）/ `:43787` 尾 `}` |
| 20:06:43.047 | 实例 `agents.db` 最后一行 `created_at` | `agents.db` `sessions.updated_at/max` |
| 20:06:43 | `sessions.index.jsonl` 最后写入 | 文件 mtime |
| 20:05:06 | 实例自身文件日志 `app.2026-11-15.log` 最后一行（此后仅 stdout 继续） | `dev-56/userData/logs/app.2026-11-15.log` 尾 |
| ~20:14 | 预检复测：TCP 三端口 open，`/json/version` 与 `/` **15s 超时** | `is/n_slo/live/_smoke.json`（status=BLOCKED(preflight_gate), cdp/api ok=false） |
| ~20:16 | `electron.exe` PID 14836 **CPU 95.3% / RSS 707MB**（psutil 1.2s 采样） | `is/n_slo/IS6_STATUS_v3.md:15` |
| 20:17 | `dev_down_56.py` CLEANUP PASS | `IS6_STATUS_v3.md:16` |

### 注册速率（按分钟桶，`mirror_log_analysis.json`）

| 实例 | 首条 | 末条 | 总数 | 每分钟 | 平均 |
|---|---|---|---|---|---|
| dev-56 | 20:05:01 | 20:06:43 | **7,238** | 20:05=4,866 / 20:06=2,372 | ≈71/s（峰值 99/s，末段 45–55/s） |
| dev-53 | 19:02:36 | 19:04:13 | **6,522** | 19:02=1,838 / 19:03=4,128 / 19:04=556 | ≈67/s |
| dev-54（对照） | 19:17:16 | 19:27:06 | 16,204 | 19:17=3224 / 19:18=3658 / 19:19=1047 / 19:22=50 / 19:23=4945 / 19:24=2980 / 19:27=300 | 两轮 sweep + 尾段 |
| dev-55（对照） | 19:45:37 | 19:55:24 | 16,246 | 19:45=1910 / 19:46=4252 / 19:47=2005 / 19:48=49 / 19:49=4860 / 19:50=2909 / 19:55=261 | 同上 |

> **事实更正（重要）**：note §15.2 / `IS6_STATUS_v3.md:13` 记「日志止于 **10 条** registered」**与日志不符**——实际 7,238 条（dev-53 6,522 条）。「10 条」应是把相邻 5 行一条块（cherryId/kernelSessionId/source/parentCherryId/`}`）误读。分诊请以本表为准。

## 2. 注册是否自激 —— **否（已证实，反证充分）**

| 断言 | 判定 | 证据 |
|---|---|---|
| 登记会创建 kernel session | **否** | dev-56 抽样 300 个 `agent_session_id` → `opencode-dev.db` **300/300 命中**，`time_created` ∈ 2026-11-12 19:23 → 11-13 15:18，**窗口内 0 个新建**（`kernel_id_provenance.py`）；核 session 总数 8,429 不变 |
| `registerKernelMirrorSession` 建 cherry `sessions` 行 | **是** | `SessionService.ts:1153` insert；`:1227` 打 `registered` 日志 |
| 该 insert 再触发注册（GES tap → 再登记） | **否** | 触发源是 `session.created/updated`（`EurekaAgentService.ts:8227`），登记只写 cherry `sessions` + 索引，不向核发 `POST /session`；`kernelMirrorRegisteredIds`/`inflight` 去抖（`:7890`） |
| 有空隙自愈循环 | **否，有界** | gap heal：`maxRegistrations=300`（`:8074-8078`，日志 `created:300 truncated:true`）、600s 心跳（`:8268-8277`）；reconcile：**120s 总预算**（`:8778-8781`）+ 单飞（`:8045`）+ 20s 延迟单发（`:8263`） |
| 循环边（自激） | **无** | `listKernelSessionsFromKernel`（`:8869-8922`）只读核 `/api/session` 分页；列表不因登记而增长（见上表第 1 行） |

**为什么每个 id 都不同**：它们就是核历史里**互不相同的真实会话**（delegation / user / governance 全史），不是每轮新生成的。`source` 分布 dev-56：delegation 4,656 / user 2,248 / governance 334；`parentCherryId` 恒 null（镜像行父锚点解析失败，属已知「待自愈」形态，`SessionService.ts:1094-1106`）。

**但发现一条真实的写放大缺陷（非自激，仍属缺陷）**：

- dev-55 日志出现**第二轮** reconcile：`reconcile done {listed:8429, registered:7818, skipped:0, failed:3, truncated:true}`（`dev55_stdout.log:96686-96692`），即**同一批 kernel session 被再次插入**——P0-2 查重（`SessionService.ts:1031-1040`）**未命中**（`skipped:0`）。
- 独立旁证：共享索引 `sessions.index.jsonl` 中 `instanceTag="dev-55"` 的行 = **16,247**（= 16,246 registered + 1），而该实例 DB 现存仅 8,168 行。索引是 add-only 且未还原 ⇒ **当时确实发生了约 7.8k 条重复映射写入**。现存活库看不到重复，是因为该库在 19:48:42 被备份、随后被还原（`agents_db_backup_dev-55.meta.json`：`created_at 11:48:42Z`, `sessions_total 8168`；现库 `created_at` 上限 19:47:41.809）。
- 3 次 `register failed`（`:86902/:94911/:96584`）为 libsql `insert into "sessions"` 失败（不是唯一冲突路径）。

## 3. 数据面（只读计数 / 分桶）

| 项 | dev-56 | dev-53 | dev-55（对照） | 说明 |
|---|---|---|---|---|
| 实例 `agents.db` 行数 | **7,240** | **6,523** | 8,168 | 全部 `agent_type='eureka'`；各含 1 条 `agent_session_id=''` 的根行 |
| 创建时间跨度 | 20:04:54→20:06:43（109s） | 19:02:30→19:04:13（103s） | 19:45:31→19:47:41（130s） | 与注册窗口同界 |
| distinct kernel id | 7,239 | 6,522 | 8,167 | dev-56/53 **1:1 无重复** |
| `source` 分布 | delegation 4,656 / user 2,250 / governance 334 | delegation 4,372 / user 1,862 / governance 288 | delegation 4,792 / user 2,839 / governance 537 | |
| 核 `opencode-dev.db` session 总数 | **8,429**（跨度 2026-08-14 → 11-13） | 同 | 同 | 窗口内**零新建** |
| `opencode.db`（另一 runtime，31.4GB） | 2,921 sessions | — | — | 与 dev 核无关；样本 id 在其中 0/3 命中（排除混淆） |
| 共享索引 `D:\eureka_agent\.eureka\sessions.index.jsonl` | **33,196,038 B / 85,788 行**，mtime 20:06:43 | 20,233(dev-45)/16,247(dev-55)/16,205(dev-54)/8,430(dev-52)/7,654(dev-49)/**7,239(dev-56)**/**6,523(dev-53)**/2,110(dev-51) | 同 | `workspace_key` 单一 `d:/eureka_agent`；**跨实例共享、add-only、无界增长** |

## 4. 对照差异 + H1–H4 排序（证据强度，不给结论式断言）

| 维度 | dev-53/56（冻结） | dev-54/55（未冻结） | 差异 |
|---|---|---|---|
| 注册总量/速率 | 6.5k/7.2k，≈67–71/s | 16.2k，≈52/s（两轮） | 冻结实例反而**更少**（被截断在 120s 预算前 ~20s） |
| 是否跑完 reconcile | **否**（无 `reconcile done`） | 是（`budget reached … processed 7929/8167, listed 8429`） | 冻结实例在预算到期前 ~20s 即停 |
| 核历史规模 | 8,429 | 8,429 | 相同 |
| 实例 DB 行数 | 7,240 / 6,523 | 8,168 | 冻结实例更少 |
| 共享索引 | 同一文件，20:06:43 最后写 | 同一文件 | 相同（同仓同 key） |
| IS 开关 | `__eureka_is_*` 默认 OFF；`isProbeBump` 无门控（I-B） | 同仓同构建（MB 也在跑 IS 改动后的工作树） | **无差异**（H2 反证方向） |
| 桥 | 8770 健康；20:05:35/20:08:42 有客户端 `Request timed out`；20:09 ConnectionReset | 同桥 | 无冻结核/桥故障证据 |
| 冻结后行为 | 20:06:43 起零日志/零 DB 写/零索引写，至 20:16 仍 95.3% CPU | 持续有日志与采样至 20:00+ | **核心差异：冻结实例进入「静默 CPU 自旋」** |

**排序（强度）**：

1. **H1「mirror 注册自旋」= 部分成立 / 部分被证伪（强）**：突发成立且量级巨大（每次冷启动 8.4k 全量镜像）；「自激 / 无限循环」**被证伪**（无核侧新建、有 300 + 120s 双上限）。
2. **H3「实例 DB ~10 行触发」= 被证伪（强）**：实例 DB 行数是**结果**（7,240），且未冻结实例行数更多（8,168）。
3. **H2「与本支线 IS 改动相关」= 无正证据（弱；不能排除）**：同工作树、同构建的 MB 实例跑同样突发未冻结；开关默认 OFF。仍缺 stash 对照。
4. **H4「共享核/桥交互」= 仅对「量级」成立（中）**：核历史 8,429 条是流量源；桥未见故障（只有客户端侧 timeout）。桥 counters 快照只有 17:11（`ops/restore_20261115/health_8770.txt`），**冻结窗口内无 counters 证据**。

**新增候选（本轮静态发现，均未证实为冻结直接因）**：

- **H6 共享索引写放大**：每次登记同步 `appendFileSync` 到**跨实例共享**的 33.2MB/85,788 行文件（`workspaceSessionIndex.ts:118-131`），首触按 key 全量 `readFileSync` + 逐行 `JSON.parse`（`:79-115`）。实测该文件折叠一次 ≈ **0.495s**（`measure_index_fold.py`：read 0.073s + split 0.035s + parse 0.387s，Python；Node 同量级）。**单次不致命**，但它是「登记 × 全仓共享单文件」的耦合点，且已因重复登记膨胀到 85,788 行（10× 核历史）。强度：**中**（代码+文件证据确凿；因果未证）。
- **H7 静默 CPU 自旋**：20:06:43 之后 10 分钟**零 I/O** 却 95.3% CPU ⇒ 主线程在纯 CPU/GC 或同步长循环里，不在「等 I/O」。强度：**强（现象）**，成因**不可判定**（缺 CPU profile / inspector stack）。

## 5. 静态可确认性判定

**`部分可确认`**。

- **可静态确认（唯一充分证据）**：
  1. 注册量 = 冷启动全量镜像 8,429（gap heal 300 + reconcile 预算内），**非自激**；核侧零新建。
  2. dev-55 存在**重复映射写入**（日志 `registered:7818, skipped:0` + 索引 16,247 行）。
  3. HTTP「假就绪」= 根 `/` 静态 200 可用、而依赖 Redux 的端点超时（`Timeout waiting for Redux store to be ready`）——**且该错误在未冻结的 dev-55 上同一时刻也出现** ⇒ 它**不是**冻结的判别特征，只是「renderer 未就绪」的通用态。
  4. 冻结实例进入「零 I/O + 高 CPU」静默自旋（20:06:43→≥20:16）。
- **被排除**：H3（DB 行数因果）、「kernel session 被自激创建」、「10 条 registered」。
- **保留 / 不可判定**：95.3% CPU 的具体循环（无 profile / inspector 栈）；H2；H4 的窗口内 counters；日志在 20:06:43 停止的**机制**（进程 wedge？写路径阻塞？——文件日志 20:05:06 就停、stdout 到 20:06:43 停，两条通道不同步，指向**主线程被占/写路径受阻**之一，静态无法二选一）。

## 6. 最小 live 证伪方案（**未执行**；≤3 案；每案 ≤120s，须经 F40 唯一入口适配器）

> 前提统一：单实例、独立 offset（建议 57/58/59）、`--no-kill` 起、只写 `test_reports/f701a/p0/live/**`、`EUREKA_KERNEL_MIRROR_*` 环境变量可调，**不动产品**。

- **E1 · 预算/上限剥离（判 H1 是否必要）**
  - 前提：单实例 offset 57；`EUREKA_KERNEL_MIRROR_RECONCILE_BUDGET_MS=0`、`EUREKA_KERNEL_MIRROR_HEAL_INTERVAL_MS=0`（关 heal）。
  - 观测：`reconcile done` 是否出现；首条→末条 registered 时长；进程 CPU/RSS 逐 5s 采样；`listSessions` 响应时延。
  - 成功判据（= H1 充分）：连续 ≥10 分钟无 wedge 且 registered ≥ 8429。失败判据（= H1 不足）：≤180s 出现「零日志 + CPU≥80%」。
  - 排除逻辑：若放开上限仍不冻结 ⇒ 「量级」不是必要因，转向 H6/H7。
- **E2 · 共享索引隔离（判 H6）**
  - 前提：单实例 offset 58；把 `<workspace>/.eureka/sessions.index.jsonl` **只读快照 + 临时改名**（**需人类显式授权改该文件路径**；或改 `workspace_key` 派生以绕开——但需产品写面，禁用）。**若不获授权则本方案降级为只读 profile**。
  - 观测：登记速率、首触 0.5s 阻塞是否复现、CPU 波形。
  - 成功判据：去掉共享文件后登记速率显著上升 / 无静默自旋。
- **E3 · CPU profile 定位（判 H7，最优先）**
  - 前提：单实例 offset 59，带 `--js-flags=--cpu-prof`（或 CDP `Profiler.start` 于 main 进程不可用时改 renderer 侧对照）。
  - 观测：20:06:43 类时点的 main 线程栈/热函数。
  - 成功判据：拿到 ≥1 个与 mirror/index/listSessions 相关的热栈。失败 ⇒ `UNDECIDABLE(no_main_profiler)`。

**一次定向复现的最小命令草案（不执行）**

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/p0/live/e3_boot_profile.py \
  --case 120s --whole 300s --evidence-dir test_reports/f701a/p0/live/E3/ \
  -- --no-kill --offset 59 --log test_reports/f701a/p0/live/E3/dev59_stdout.log
```

（E3 脚本本身尚未编写；本叶不写 live 装置。）

## 7. 止损（≤60s，只按自有 PID 树）

1. 预检门已内置：起实例前记录 `launcher_pid` + `runtime_ports_dev-N.json.pid` + 端口 owner（5229+N/9389+N/23389+N 三源一致）——已在 `dev56_boot.json` 有先例。
2. 探针侧 30s 心跳：若 `stdout.log` 行数 10s 无增长 **且** `GET :23389/health` 5s 超时 ⇒ 立即判定 `STALL`。
3. 止损动作：`taskkill /PID <launcher_pid> /T /F` + 逐个 `taskkill /PID <ports owner PID> /T /F`（仅本实例登记 PID），随后 `Get-NetTCPConnection` 复核三端口 closed；**禁按名/端口模糊杀**。
4. 记录 partial 证据（stdout/log/DB 行数/索引行数增量），不重试、不上报产品红绿。

## 8. 复算命令 / 产物

| 产物 | 用途 |
|---|---|
| `analyze_mirror_logs.py` → `mirror_log_analysis.json` | 计数/分桶/unique id |
| `analyze_blocks.py` → `mirror_blocks_analysis.json` | 块还原、模板、每秒桶 |
| `kernel_id_provenance.py` | 300 id → 核 DB 溯源（0 新建） |
| `two_db_probe.py` / `kernel_session_timeline.py` | 两个 DB 区分与时间线 |
| `dup_mapping_check.py` / `dev55_reconcile_summaries.py` | 重复映射证据 |
| `measure_index_fold.py` | 索引折叠成本 0.495s |
| `timeline_nonblock_dev53.txt` / `_dev56.txt` | 非登记行时间线 |
