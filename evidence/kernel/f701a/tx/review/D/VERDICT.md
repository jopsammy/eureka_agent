# F701-a TX-2 独立复核叶 D · VERDICT

> 角色：独立复核叶 D（只读产品/草案；唯一写面 `test_reports/f701a/tx/review/D/**`）。
> 时间：2026-11-15（UTC 10:00-10:05 区间执行）。
> 声明：**本文件不宣称契约冻结、不宣称 TX-2/TX 闭合、不宣称 F701-a 闭合**；不含 question 调用。
> 方法：popper-sword 骨架 + coding 域适配（对端 = 确定性机制：EventStore/TerminalTxnStore 的放行/拒绝/持久化行为）。
> 观测面：临时 sqlite 真相热面（`event` / `terminal_txn` / `aep_lease`）+ 直连 SQL 独立计数 + 适配器证据。
> 基线（参照通道）：期望终态（不变量）+ 直连 SQL 独立反查 + 变因对照（消融改前/改后）。

## D1 复跑数值

### D1-a TX-2 两跑制（经 F40 唯一入口）

命令：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/tx/tx2/run_tx2_two_run.py ... --case-id TX2-REVIEW-D-01`

| 项 | 观测值 |
|---|---|
| adapter status / exit | **PASS / 0** |
| wall_actual / wall_limit | 4.711s / 120s（`wall_violation=false`） |
| RED | **6/6**（每条均 `AssertionError`，无「no exception（恒真）」） |
| GREEN | **6/6** |
| 脚本内 pytest rc | **0**（`30 passed in 2.12s`：test_terminal_txn.py + test_event.py） |
| 证据文件 | 每 case 12 件齐：适配器 9（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）+ 脚本 3（assertions/red_green/fixture） |

证据：`evidence/tx2_two_run/**`（含 `TX2-REVIEW-D-01/result.json`、`case_out/red_green.json`）。
与实施方 TX2-TWO-RUN-02 数值一致；本次为独立 case id 复跑，非采信原证据。

### D1-b 全量回归

命令（同样经唯一入口，cwd=`modules/模块i_EurekaProkaryon`）：`python -m pytest -q -p no:cacheprovider`

| 项 | 观测值 |
|---|---|
| adapter status / exit | **PASS / 0** |
| passed | **317 passed** |
| pytest 自报耗时 | **54.78s**（模块自带 round wall 55.59s ≤ 120s） |
| wall_actual | 57.447s / 120s（未超墙，无 STALL/TIMEOUT） |

证据：`evidence/full_pytest/FULL-REGRESSION-D-01/{result.json,stdout.log}`。
与「317 passed（55.8s）」声明一致（差异 <1.5s，属正常抖动）。

## D2 独立对抗探针（自建 `probe_d.py`，8 案两跑）

每案：RED = 故意断言错误结论（必须 `AssertionError`）+ GREEN = 正向断言；
器械自检：tempdir 真建库（文件存在且 >0 字节）、`sqlite_master` 含 `event`/`terminal_txn`、
**直连 SQL 计数 == API `terminal_count`**（证明计数确实读 DB）。
终结证据：`evidence/d2_probe_r3/D2-PROBE-D-03`（RED 8/8、GREEN 8/8、0.578s）。

| # | 案 | 结果（关键数值） |
|---|---|---|
| C1 | exactly-once（16 线程并发 commit） | PASS：16/16 返回 `confirmed`、0 错误、0 悬挂、直连 `terminal_count=1` |
| C2 | 幂等 | PASS：同 key 同 payload → 同 txn + `TX_IDEMPOTENT_REPLAY`；同 key 异 payload → `TX_IDEMPOTENCY_MISMATCH`；直连事务行=1 |
| C3 | 旧 token（lease=2, commit=1） | PASS：`TX_FENCED`，事务 `failed`，`terminal_count=0` |
| C4 | 过期租约（active 且 token 匹配） | PASS：`TX_LEASE_EXPIRED`，事务 `failed`，`terminal_count=0` |
| C5 | adopt（先 `store.terminal` 再 commit） | PASS：`adopted=true`、`terminal_event_id` 复用既有事件 id、`terminal_id=term_outside_d`、`terminal_count=1` |
| C6 | 非法转移（abort→commit / fail→commit） | PASS：两者均 `TX_INVALID_TRANSITION`，状态保持 aborted/failed，`terminal_count=0` |
| C7 | 恢复（terminal 已写 + 行 pending） | PASS：首次 `adopted=1`、第二次 `adopted=0` 且 `scanned=0`、状态 confirmed、`terminal_count=1`；无 token 时 `needs_token=1`、状态仍 `terminal_pending`、count=0；给 token 重试 `committed=1`、count=1 |
| C8 | 单一写路径（静态审计） | PASS：写目标集合 = `{"terminal_txn"}`（INSERT L318；UPDATE L380/443/527/574/601/682）；`EventStore.terminal(` 仅 1 处调用点 L472；无直写 `event` 表 SQL（0 命中） |

### C4 语义判定（实施方改动的语义是否正确）

**判定：正确（fail-closed 应保留）。** 依据：
1. 租约过期后无法排除「更高 token 的接管者已存在」，旧 holder 写入会产生双写/分叉；`TX_LEASE_EXPIRED`
   是契约 §二前置条件 1「持有有效 lease」与 §五「失 lease → TX_LEASE_EXPIRED」的直接落地。
2. 失败是**类型化显式错误**（`retryable=true`，契约 consumer_action = 恢复/接管），非静默成功，满足三选一不变量 (b)。
3. 安全代价为零（terminal_count=0），只有活性代价：旧事务进 `failed`，`recover()` 不再扫描（failed 是终态），
   恢复须「重新拿 lease/token + 新事务」。这与契约「旧 holder 不得重试写入」一致；实现里同 key 重放会返回
   failed 事务（`TX_IDEMPOTENT_REPLAY`），因此调用方必须换新 idempotency key——已列为残余风险 R-1。
4. 边界注意：过期判定用本机 wall clock（`int(time.time()*1000)`）与 aep 写入的 `expires_at_ms` 比较；
   `expires_at_ms` 在 DDL 中 NOT NULL，无 NULL 崩溃路径；跨机/时钟漂移属 aep 侧责任，未在 TX-2 内闭合。

### 额外观测 O-1（非本案判据，但为最高风险项）

场景：**terminal 已存在 + 租约已过期** → `commit` 返回 `TX_LEASE_EXPIRED`，事务行 `failed`，而真相面
`terminal_count=1`（`evidence/d2_probe_r3/case_out/d2_assertions.json` → `C4_expired_lease.terminal_exists_expired_lease`）。
- 与契约不冲突：commit 前置条件顺序是「lease → token → quiesce → 无既有 terminal」，fence 先拒属预期；
  `adopt-on-terminal` 只保证在允许进入提交路径时发生。
- 但形成**控制记录与真相面的投影分叉**（txn=failed vs session=terminal），且 `failed` 无恢复出边；
  `terminal_txn.py` 模块 docstring 第 13 行「已有 terminal → adopt」是无条件表述，与实际行为不一致（文档不精确）。
- 影响：消费方若把 `failed` 解释为「未终止」会误判；同 key 重试无法自愈（见 R-1）。**建议**：契约补
  「lease 失效 + terminal 已存在」的优先级/投影口径，并把 docstring 改为「进入提交路径后 adopt」。

## D3 E-1 红归因核验

**结论一句：`a2_red.log` 的 `DID NOT RAISE` 确由「`_assert_lease_active` 缺过期判定」造成——把该函数在内存中
替换为改前逻辑（无 `expires_at_ms` 判定）可原样复现同型 `DID NOT RAISE`，未打补丁时同一条测试通过。**

- 当前实现确有过期判定：`modules/模块i_EurekaProkaryon/event/store.py:788` 函数入口，
  **`:796` `expired = row is not None and int(row["expires_at_ms"]) <= now_ms`**，
  **`:797` `if row is None or state != "active" or actual_token != fencing_token or expired:`**，
  `:798` 映射 `lease_state="expired"`（details 供 `terminal_txn` 区分 `TX_LEASE_EXPIRED` vs `TX_FENCED`）。
- 消融（`probe_d3.py`，仅内存 monkeypatch、finally 还原，**未改任何产品文件**）：
  基线 A-1..A-4 全过；A-2 打「改前逻辑」→ `Failed: DID NOT RAISE EventStoreError`（与 `a2_red.log` 失败型一致）。
- A-1..A-4 **均非恒真**（逐条定向消融后必红）：
  - A-1：fence 门 no-op → `DID NOT RAISE`（红）
  - A-2：移除过期判定 → `DID NOT RAISE`（红，即本次红归因）
  - A-3：`_terminal_row_locked` 恒 None → 迟发 append 返回 200（状态断言红）
  - A-4：注入「静默丢写」→ 成功 16 条但落账 15 行（行数断言红）
- 证据：`evidence/d3_ablation/D3-ABLATION-D-01`（`case_out/d3_ablation.json`，PASS）。

## D4 写面合规

- `git status --porcelain`：**仓库无任何 commit**（`fatal: your current branch 'main' does not have any commits yet`），
  全部路径为 `??`（untracked）→ **git 无法提供变更基线**，diff 法在此仓不可用（方法学限制，如实记录）。
- 第二证据源（mtime + 直连核对）：
  - `modules/模块i_EurekaProkaryon/**` 今日变更 = **仅 4 个源文件**：`event/store.py`、`event/terminal_txn.py`、
    `event/test_event.py`、`event/test_terminal_txn.py` → 全部在 PL 声明写面内。
    `gateway.py`(11-11)/`lease.py`(11-10)/`port.py`(11-12) 今日**未改**，与「最小改动」声明一致。
    （另有 `.pytest_cache/**` 由 pytest 生成，非源文件。）
  - **`public/` 今日 0 文件改动；`.anchors/` 今日 0；`opencode/**` 今日 0**（含 `opencode/packages/protocol/src` 0）→ 无 HARD 触发。
  - `test_reports/f701a/tx/**` 内的改动均落在授权证据域。
- caveat（如实）：TX-2 同一时间窗（17:54-17:58）内，其它并行支线也在写 `.eureka/specs/F701-a/subs/F701-a-BP/*`、
  `modules/模块12/*`、`modules/模块14/*`、`.trae/specs/f37/*`；在无 git 基线的前提下，**文件级作者归属不可机械证明**
  （UN 级），但**受保护面（public/opencode/.anchors）零写入**是可判定事实，且 TX-2 所属模块内变更文件与声明写面逐一对齐。
- **D4 结论：无越界文件、无 HARD；细粒度归属 = 当前不可判定（git 无基线），已登记。**

## 三值

| 项 | 三值 |
|---|---|
| D1 复跑（两跑制 + 全量回归） | **PASS** |
| D2 八案对抗探针 | **PASS**（8/8 RED 命中 + 8/8 GREEN 通过 + 器械自检成立） |
| D3 红归因 + 4 条非恒真 | **PASS** |
| D4 写面合规（受保护面） | **PASS**（细粒度归属 = 当前不可判定，见 caveat） |
| 总体（本叶复核范围） | **PASS**（不含契约冻结/TX 闭合判据） |

## 残余与未闭合项（不得当作已完成）

1. **TX-3 未启动**（scope/cascade 解析器未实现；本实现的 `resolver` 仅返回 `[session_id]` 占位）。
2. **replay 未实现**（无 `TX_REPLAY_GAP` 能力），cascade 执行器/子事务未实现（`cascade_report` 仅透传）。
3. **契约未冻结**：`test_reports/f701a/tx/contract/` 为草案（V2 待批）；本次未做任何冻结/批准动作。
4. **R-1（中）**：lease 过期/失效导致事务 `failed` 后，同 idempotency key 重放返回 failed 事务，无自愈路径；
   须换新 key（契约允许但消费方须知）。`recover()` 不扫描 failed 属设计（终态不可回退），与「可恢复」预期存在张力。
5. **R-2（中）**：O-1 的控制记录/真相面投影分叉（txn=failed ↔ terminal 存在），契约未明确该组合的投影口径。
6. **R-3（低）**：`_ensure_schema` 在 `BEGIN IMMEDIATE` 后调 `executescript`（Python sqlite3 会先隐式 COMMIT），
   DDL 实际在自动提交下执行；因 DDL 幂等 + 单写锁串行，无功能影响，但注释「事务内建表」与实现不符。
7. **R-4（低）**：过期判定依赖本机 wall clock；跨机部署需 aep 统一时钟源（未在本单元验证）。
8. **R-5（低）**：探针首两跑因脚本自身缺陷（`request` 重复实参、`count_after_no_token` 读取时点错误）失败，
   已按 D-T2 记为测试缺陷，**未**误报为产品红；最终有效跑为 D2-PROBE-D-03（前两跑证据保留）。
9. 本复核未覆盖：真实 dev/桥/核链路、并发跨进程、cascade 多目标、UI 呈现。

## 证据索引与可复算

| 物 | 路径 |
|---|---|
| 两跑复跑 | `evidence/tx2_two_run/TX2-REVIEW-D-01/` |
| 全量回归 | `evidence/full_pytest/FULL-REGRESSION-D-01/` |
| D2 探针（有效跑） | `evidence/d2_probe_r3/D2-PROBE-D-03/` + `case_out/d2_assertions.json` |
| D2 探针脚本 | `test_reports/f701a/tx/review/D/probe_d.py`（sha256 `B8DC5093…8CCDF8`） |
| D3 消融 | `evidence/d3_ablation/D3-ABLATION-D-01/` + `case_out/d3_ablation.json`；脚本 `probe_d3.py`（sha256 `176DF1AE…685024`） |
| 被测源码指纹 | store.py `0336FFEB…C4927`；terminal_txn.py `9D2F884D…532A45`；test_event.py `E54E04D3…2E2A4A`；test_terminal_txn.py `3187DDAC…C0F8C4` |
