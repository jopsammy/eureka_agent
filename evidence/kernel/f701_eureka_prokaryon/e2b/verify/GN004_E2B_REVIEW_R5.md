# GN-004 复审 R5 — F701 / E2b P1 + D-T2 修复与 N=50/100 like-for-like 复测

> 审查对象：**仅本轮新增证据与修复**（P1 容量/就绪 + D-T2 探针 + `e2b/scale_lfl3/**` 复测）。
> **未修改任何证据**；`e2b_selfcheck.py`、`e2b_p1_dt2_redproof.py`、`e2b_lfl_redproof.py` 以只读方式运行，redproof 的临时副本已恢复（sha256 unchanged）。
> 本审查**不批准 V6、不宣称 FULL 完成**；V6 仍需 Cherry 挂载（本轮未做）与人类裁决。

---

## 1. 审查对象

- 阶段：T2/T3 型关键检查点 + 交付前独立核验（F701 · E2b Round 5）。
- 修复对象：
  - `aep/pool.py`（fixed 容量由声明 N 派生 + wait_ready + place 容量等待）
  - `aep/shard_worker.py`（serve → healthz 2xx → ready）
  - `aep/controller.py`（Placement 委托 pool.place）
  - `session/http_keepalive.py`（新）+ `session/router.py`（复用连接；仅进程死/healthz 失败才 mark_dead）
  - `session/http_api.py`（声称 listen backlog 5→128）
  - `session/server.py`（build_runtime 等全部分片可服务）
  - `event/port.py`（写通道线程本地 keep-alive + ≤3 次重连）
  - `arms/arm_env.py`（开窗前 pool.wait_ready(30s)；declared N）
  - `metrics/probe_lib.py` / `metrics/loop_lib.py`（线程本地 keep-alive、失效重连、瞬态计数、`EUREKA_PROBE_NO_REUSE=1`）
- 复测证据：`e2b/scale_lfl3/**`（8 个 canonical 单元 + 5 个 process step + 4 个 N=20 smoke）。
- 对照/红先证：`full/fix_p1/**`、`full/fix_dt2/redfirst_keepalive.json`、`full/regress/capacity/{runs,evidence}/**`。
- 报告/统计：`e2b/report/{E2B_REPORT.md,E2B_GATES.md,E2B_CORRECTIONS.md,CHARTS_NOTES.md,make_e2b_charts.py,e2b_selfcheck.py,e2b_lfl_redproof.py,e2b_p1_dt2_redproof.py}`；`e2b/stats/{e2b_stats.json,e2b_stats.py}`。
- 声明边界：N=50/100 为容量点；比值只作下界；无扩展性/世界级/替代旧核/FULL；v4-pro 0；**不批准 V6**。

---

## 2. 读取实体（独立读取，非摘要）

**代码（只读）**
- `modules/模块i_EurekaProkaryon/aep/pool.py`：L132-253（PoolConfig/derive）、L356-465（init/spawn）、L474-594（ready/wait_ready）、L713-745（place）、L872-906（healthz.pool snapshot）。
- `modules/模块i_EurekaProkaryon/aep/shard_worker.py`：L60-138。
- `modules/模块i_EurekaProkaryon/aep/controller.py`：L88-123。
- `modules/模块i_EurekaProkaryon/session/http_keepalive.py`：L1-94。
- `modules/模块i_EurekaProkaryon/session/router.py`：L117-166、L199-238、L514-580。
- `modules/模块i_EurekaProkaryon/session/http_api.py`：L360-374；并核对 Python stdlib `socketserver.TCPServer.__init__` / `server_activate`（`listen()` 在构造期调用）。
- `modules/模块i_EurekaProkaryon/session/server.py`：L46-98。
- `modules/模块i_EurekaProkaryon/event/port.py`：L212-394。
- `test_reports/f701_eureka_prokaryon/arms/arm_env.py`：L413-498。
- `test_reports/f701_eureka_prokaryon/metrics/probe_lib.py`：L340-607；`metrics/test_keepalive.py`（standalone 5 组）。
- `modules/模块i_EurekaProkaryon/aep/test_capacity.py`：L192-371（8 个 test 函数）；`aep/test_aep.py`：18 个 test 函数。
- `modules/模块i_EurekaProkaryon/.pytest_cache/v/cache/nodeids`：239 个 node ID（含 `aep/test_capacity.py` 8、`aep/test_aep.py` 18）；`lastfailed` = `{}`（mtime 2026-11-12 06:23:26，晚于 P1_CHANGE 05:55）。

**证据（只读）**
- `e2b/scale_lfl3/{w1_n50_base,w1_n50_fixed_d,w1_n100_base,w1_n100_fixed_d,w2_n50_base,w2_n50_fixed,w2_n100_base,w2_n100_fixed}/`：`M2LOOP.*.json`、`shard_capacity.json`、`case_meta.json`、`arm_state.json`、`cleanup.json`、`case/*/{cmd,time_wall,preflight,result,stdout,stderr,orphans}.json|log`。
- `e2b/scale_lfl3/{w1_n50_fixed,w1_n50_fixed_b,w1_n50_fixed_c,w1_n100_fixed_c,n20_w1_base,n20_w1_fixed,n20_w2_base,n20_w2_fixed}/`：同上（process step / smoke）。
- `full/fix_p1/{P1_CHANGE.md,after_counts.json,evidence_b3f,b4f,b3v2,b4v3}/`。
- `full/fix_dt2/redfirst_keepalive.json`。
- `full/regress/capacity/evidence/{B3/b3_r1,B4/b4_r1}/stdout.log`；`full/regress/capacity/summary.json`；`full/regress/capacity/runs/{b3_r1,b4_r1}/M2LOOP.fixed.json`。
- `e2b/report/E2B_REPORT.md` §3.4/§3.6/§7/§8/claims trace；`E2B_GATES.md` G9/G9a/G9b；`E2B_CORRECTIONS.md`；`CHARTS_NOTES.md`；`make_e2b_charts.py` fig8/fig11/fig12。
- `e2b/stats/e2b_stats.json → metrics.P1_DT2_FIX_LFL`；`e2b/stats/e2b_stats.py` L1095-1372。
- `e2b/verify/GN004_E2B_REVIEW_R4.md` / `GN004_E2B_VERDICT_R4.json`（前轮基线）。
- 运行信号：独立只读 Python 审计脚本逐格复算 cps/turns/errors/shards/pids/ports/cmd/time_wall；`e2b_selfcheck.py` 398/398；`e2b_p1_dt2_redproof.py` 2/2；`e2b_lfl_redproof.py` 4/4。

> 本审查未运行 `aep/test_aep.py` / `aep/test_capacity.py` / `metrics/test_keepalive.py` 的正式 pytest（按 F40 唯一入口纪律），以 pytest cache + 源码 + 已有证据交叉核对；记为未独立验证项。

---

## 3. 核心证据（逐项对照 13 条件）

### Q1 修复真实性 —— fixed 容量/就绪为真；**listen backlog 子修复不生效（SOFT-R5-1）**

- **fixed 派生真实**：`pool.py` L241-252：`fixed` 且 `declared_n` 非空时 `pinned = max(min_shards, ceil(N / target_sessions_per_shard) + 1)`，随后 `min=max=target=pinned`，`derived_from_n=True`；`target_sessions_per_shard` 仍为 16（L137/L220-221）。`arm_env.py` L472-498 从 `run_dir/shard_capacity.json` 读 declared N（`EUREKA_N` 可覆写），构造 `PoolConfig(mode="fixed", min_shards=1, max_shards=max(2,n_shards), target=16, declared_n=N)`，开窗前 `pool.wait_ready(30s)`。⇒ `[HC-1][SC-2]`。
- **真实分片，非假 shard**：8 个 canonical fixed 单元 `arm_state.pids.shards` / `ports.shards` 分别为 5/5、8/8、5/5、8/8；`cleanup.json` 记录每个 PID 的 `psutil.terminate`、`alive_after=false`、端口释放；`orphans.json` 为空。⇒ `[EC-3][EC-1]`。
- **三处一致（两处可证、第三处未落盘）**：`shard_capacity.json`（5/80、8/128）与 `arm_state.pids.shards`（5/8）一致；`case_meta.shard_capacity` 同值；**`/healthz.pool` 快照未在证据中落盘**。`e2b_stats.py` L1297 的 `derived_from_n` 是 `cap.n_shards == expected` 的推导，不是读取该次运行的 `/healthz.pool.derived_from_n`；`aep/test_capacity.py` L225-228 有该字段的断言，证明代码路径存在，但不证明本次 lfl3 运行的三处快照。⇒ 第三处记为未独立验证（OBS-R5-a）。
- **P1 自身 b3_final/b4_final 的 nominal 5/8 vs actual 4/7**：`fix_p1/runs/b3_final/shard_capacity.json` 记 5，`arm_state.pids.shards` 4；b4 记 8，实际 7。`P1_CHANGE.md` §四-3 已明确「`shard_capacity.json` 仍按夹具名义值 `ceil(N/16)+1` 记录；实际分片数以 `arm_state.pids.shards`（本任务 4/7）为准」。这不是假 shard，而是 S1「no headroom」步骤的名义记录差异；已披露（OBS-R5-b）。
- **baseline 的 shards 列为投影值**：pristine baseline 单执行器，`arm_state.pids.shards` 为空，`shard_capacity` 5/8 为公式投影；继承 R4 OBS-a，非假 shard（OBS-R5-e）。
- **`+1 headroom` 未放宽 target**：`shard_capacity.json` 的 `target_sessions_per_shard` 全部为 16；`place()` L724 容量仍取 `target_sessions_per_shard`，无空闲槽时按 `place_wait_ms` 有界等待，超时仍 409 `EUREKA_SHARD_DOWN`（L736-743）；`test_capacity.py` L303-326 覆盖。⇒ `[HC-1][SC-2]`。
- **`shard_worker` 先 serve 再 healthz 再 ready**：L110-126；`_health_ok` 2xx 才打印 `ready`，10s 不通过打印 `not_ready` 并退出 3（L114-123）。⇒ `[HC-1][EC-3]`。
- **router 不再单次传输失败永久判死**：`router.py` L133-138 只有 `pool.shard_serviceable()`（进程存活 + `/healthz`）失败才 `mark_dead`；`_sync` L162-166 回传 `mark_state`；`_recover` L546-555 终态归还；`_note_terminal_events` L403-417 覆盖 SSE/回放路径。⇒ `[EC-3][EC-1]`。
- **写通道 keep-alive + 有界重连**：`event/port.py` L216-276 `_KeepAliveMixin`，线程本地连接、失败丢弃、`attempts=3`、延迟 0.05/0.15/0.4s、耗尽置 `transient_exhausted=True`；`_post` L387-394 映射 `EUREKA_NOT_READY`。⇒ `[EC-2][EC-3]`。
- **探针 keep-alive**：`probe_lib.py` L393-488 线程本地 `_pooled_conn` / `_drop_key`；L509 `Connection: keep-alive`；L514-547 瞬态重试 + `transient_exhausted`；`EUREKA_PROBE_NO_REUSE=1` 关闭复用。⇒ `[EC-3]`。
- **SOFT-R5-1（listen backlog 5→128 不生效）**：`http_api.py` L362 先执行 `ThreadingHTTPServer((host, port), handler)`；stdlib `TCPServer.__init__` 在构造期调用 `server_activate()` → `socket.listen(self.request_queue_size)`（默认 5）；L366 再设 `server.request_queue_size = 128` **已经太晚**，不会改变已建立的 listen backlog。因此报告中「listen backlog 5→128」（`E2B_REPORT.md` L334；`P1_CHANGE.md` §二-6）是**代码级不成立的子修复**。它不推翻 0/0/0（其他修复足以解释），但**不得作为贡献因子引用**；需按「构造前设置 `request_queue_size`」或 `bind_and_activate=False` 后 set + `server_bind/server_activate` 修复并复测。⇒ `[EC-3][SC-3][EC-6]`。

### Q2 0/0/0 是否由原始 evidence 支撑 —— 是（原始 errors 逐格复算）

独立解析 8 个 canonical `M2LOOP.*.json` 的 `evidence.detail.errors`：

| 单元 | provider | status | turns | cps | errors | 分类 |
|---|---|---|---|---:|---:|---|---|
| `w1_n50_base` | fake | PASS | 16 | 0.355556 | 0 | — |
| `w1_n50_fixed_d` | fake | PASS | 2517 | 55.933333 | 0 | — |
| `w1_n100_base` | fake | PASS | 1 | 0.022222 | 0 | — |
| `w1_n100_fixed_d` | fake | PASS | 2222 | 49.377778 | 4 | 4×`EUREKA_SESSION_TERMINAL`（business） |
| `w2_n50_base` | real | PASS | 13 | 0.288889 | 0 | — |
| `w2_n50_fixed` | real | PASS | 2122 | 47.155556 | 0 | — |
| `w2_n100_base` | real | PASS | 2 | 0.044444 | 0 | — |
| `w2_n100_fixed` | real | PASS | 2032 | 45.155556 | 0 | — |

- **0/0/0 是原始 `errors` 的 0/0/0**：fixed 单元没有 409 `EUREKA_SHARD_DOWN`、没有 503 `EUREKA_NOT_READY`、没有 `WinError 10048`；`w1_n100_fixed_d` 的 4 条全部是 `prompt:…:status=409:code=EUREKA_SESSION_TERMINAL`，是业务层终态拒绝，不是容量 409（与 `turns_failed=4` 一致）。⇒ `[EC-3][SC-3]`。
- **修复前计数回源**：独立扫描 `full/regress/capacity/evidence/B3/b3_r1/stdout.log` 得 409=315、503=151、10048=135；B4 得 409=18、503=321、10048=220；`summary.json` 的 errors-list 10048=45/73（200 行封顶）；`M2LOOP.detail.turns_failed=204/189`。与报告 L345-346、stats `before.N{50,100}` 逐项一致。⇒ `[EC-3]`。
- **`e2b_stats.py` 的复算路径**：`_p1_count_stdout` 从 stdout 计 409/503/10048；`_p1_err_counts` 从 `detail.errors` 分类，先分 `EUREKA_SHARD_DOWN`，再分 `EUREKA_SESSION_TERMINAL`，`all_zero` 只要求 409/503/10048/other 为 0（business terminal 不计入容量 0/0/0）；`before` 的 `turns_failed/turns/cps` 来自 `summary.json` 的行。⇒ 0/0/0 非声明值，而是原始证据复算值（`[HC-1][EC-3]`）。
- **自检/红先证独立运行**：
  - `e2b_selfcheck.py` → **398 checks, 0 failed**（含 P1 before/after、fix_chain、derived/headroom、D-T2 red/green、HTML refs、v4-pro scan）。
  - `e2b_p1_dt2_redproof.py` → **2/2 RED + restored GREEN**（R1 将 after N=50 409 改 315 → selfcheck exit 1；R2 将 headroom 改 0 → exit 1；恢复 sha256 unchanged）。
  - `e2b_lfl_redproof.py` → **4/4 RED + restored GREEN**（cps +10% / baseline tf 0→312 / blocking 0→200 / Tier A W2N100 cps 9.067→40 均红）。
  ⇒ `[EC-3][HC-1]`。

### Q3 AEP-1..5 / 18 例 —— 测试文件与 pytest cache 支持；**e2b AEP 18/18 是旧结果**

- `aep/test_aep.py` 有 18 个 test 函数，其中 6 个直接覆盖 AEP-1..5（AEP-2 有 2 个），其余 12 个覆盖 adaptive/scale/guard；`aep/test_capacity.py` 有 8 个 test 函数。`pytest_cache/v/cache/nodeids` 共 **239** 个 node ID，含 `test_aep.py` 18、`test_capacity.py` 8；`lastfailed={}`，mtime 2026-11-12 06:23:26（晚于 P1_CHANGE 05:55）。这**支持**「239 passed / 18 例在修复后一次运行无失败」，但不是本审查重跑；记为未独立验证（OBS-R5-c）。
- **e2b AEP 18/18（9 fixed + 9 adaptive）** 的来源是 `e2b/treatment_v2/aep_{fixed,adaptive}/AEP.*.json`（修复前/旧轮），报告 L402 措辞为「unchanged」，G9 把它列为不变量检查；**它不是本轮 post-fix fresh run**。若把 e2b 18/18 当作「非复用旧结果」，不成立；若指 `test_aep.py` 18 个单测，cache 支持但未重跑。⇒ `[HC-3][SC-3]`。

### Q4 D-T2 修复真伪 —— 真修复，不是只归类

- **实现**：`probe_lib.py` 的 `HttpClient` 在 reuse 模式下使用线程本地连接；`_pooled_conn` 命中 `reuse_hits`，`_new_conn` 计数 `connections`；失败 `_drop_key` 并 `reconnects`；`_transient_kind` 沿 `reason/__cause__` 找 10048/10061；`request()` 按 `RETRY_BACKOFFS_S` 有界重试，耗尽置 `transient_exhausted=true`。`EUREKA_PROBE_NO_REUSE=1` 使 `reuse=False`，每请求新建 TCP。⇒ `[EC-3][EC-2]`。
- **红先证**：`full/fix_dt2/redfirst_keepalive.json`：no-reuse 100 请求 → 100 连接、0 reuse（RED 判据失败）；reuse 100 请求 → 8 连接、92 reuse、0 10048（GREEN）；abrupt close 40/40 成功、39 重连；注入 10048 3/3 成功、2 次瞬态重试、0 产品失败；10048 永不恢复 → 抛错并带 `transient_exhausted=true`（4 attempts）；SSE 1 事件 + 心跳 + post-SSE 可读。`red_ok=true/green_ok=true`。⇒ `[EC-3][HC-1]`。
- **实测连接/请求比**（不是只改标签）：`w1_n50_fixed_d` 51 conn / 8505 req（reuse 8454）；`w1_n100_fixed_d` 201 / 7299（reuse 7198，reconnects 100，`transient_exhausted=0`）；`w2_n50_fixed` 51 / 13411；`w2_n100_fixed` 102 / 9331。⇒ 复用真实发生，D-T2 器械修复成立（`[EC-3]`）。
- **`metrics/test_keepalive.py` 的「5」是 standalone 5 组，不是 pytest 5 例**：该文件没有 `test_` 函数，pytest cache 239 不包含它；`e2b_selfcheck.py` 也不把它当 pytest。报告 L402/G9 的「239 passed (incl. … test_keepalive 5)」措辞不精确（OBS-R5-d）；但 `redfirst_keepalive.json` 的 5 组证据本身成立。

### Q5 like-for-like —— 8 格 cmd 逐格同参；baseline 如实崩塌；**abort 披露用了旧树数值（SOFT-R5-2）**

- **cmd.json 逐格核对**（correct offset parse）：8 格全部 `--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000`，`--metric M2LOOP`；同 N 对内 provider 一致（W1=fake、W2=real）；`--n-shards` 缺省（auto），`--offset` baseline 49 / fixed 50；`arm` baseline/fixed。⇒ `[HC-3][SC-2]`。
- **baseline collapsed 如实**：cps 0.355556 / 0.022222 / 0.288889 / 0.044444（全部 <1.0）；W1 N=100 1 turn、W2 N=100 2 turns（≤5，`baseline_floor=true`）；报告 L406 明确「0.02–0.36 cps、N=100 1–2 turns；任何 cps ratio 是 denominator-flagged lower bound」。⇒ `[SC-1][EC-3]`。
- **比值只作下界**：报告 §3.6 未给出 55.93/0.36 之类的「新比值」作为结论；G9a/G9b 仍是历史 `scale_lfl` 的 `NO EXCEED CONCLUSION`；§3.6 reading rule L406-407 明确「N=50/100 是容量点，不是曲线」。⇒ `[SC-1][EC-6]`。
- **W1 fake 模型 ID 不同**：baseline `f701-fake/fake-1`，fixed `legacy-loop`；两者都是确定性 fake，不是真实模型对比；与 R4 相同。属观察项（OBS-R5-h）。
- **`warmup_ready_all=false`**：8 格全部 false（1s warmup）；报告 L191 已说明「每个容量点是 warm system 的下界」；§3.6 未重复该 caveat，但未把它写成已就绪（OBS-R5-f）。
- **SOFT-R5-2（baseline abort 披露旧值）**：当前 lfl3 四个 baseline 的 `outcomes.aborted` 是 **86 / 200 / 88 / 199**（W1 N=50 / W1 N=100 / W2 N=50 / W2 N=100），`completed` 16/1/13/2。报告 L548 写的是 **88 / 192 / 94 / 97**——这正是上一轮 `e2b/scale_lfl` 的旧值；§3.6 表（L359-366）只列 baseline `tf=0`，未列当前 aborted。定性结论（baseline collapse 同时由 throughput 与 abort 驱动）仍成立，但精确数字与当前判定树不一致，且未标明「scale_lfl 历史」。⇒ `[EC-3][SC-3][EC-6]`。

### Q6 修复链诚实性 —— S1→S4 残差迁移如实记录，未合并成「一次修好」

独立复算 process steps：

| 步骤 | 单元 | 409 | 503 | 10048 | tf | cps | 实际 pids |
|---|---|---:|---:|---:|---:|---:|---:|
| S1 derived（no headroom） | `w1_n50_fixed` | 45 | 0 | 0 | 45 | 37.266667 | 4 |
| S2 wait_ready | `w1_n50_fixed_b` | 36 | 0 | 0 | 36 | 41.688889 | 4 |
| S3 +1 headroom（N=50） | `w1_n50_fixed_c` | 0 | 0 | 0 | 0 | 49.155556 | 5 |
| S3 +1 headroom（N=100，event 未修） | `w1_n100_fixed_c` | 0 | 196 | 0 | 315 | 45.755556 | 8 |
| S4 event keep-alive | `w1_n100_fixed_d` | 0 | 0 | 0 | 4 | 49.377778 | 8 |

- 与报告 L372-376、stats `fix_chain` 逐项一致；S1 还带 3 条 probe `TimeoutError`（`transient_exhausted=true`，不计入 409）；S3 N=100 的 `tf=315` 大于 200 行封顶的 residual 列表（196 503 + 4 business），是 errors-list 封顶口径而非矛盾；报告 L379 的「No single step explains the whole drop」属实。⇒ `[HC-2][HC-3][SC-3]`。
- S1/S2 的 `shard_capacity` 名义 5 vs 实际 pids 4，P1_CHANGE §四-3 已披露；不是把 4 伪装成 5。⇒ `[EC-3]`。
- 未出现「一次修好」的合并叙事；S1→S4 每步只移除一层。⇒ `[HC-2]`。

### Q7 宣称边界 —— 无扩展性/世界级/替代旧核/FULL；v4-pro 0

- 报告 §8（L479-487）逐条 explicit Not claimed：world-class/SOTA、replace old core、FULL-spec、cross-workload composite、N=50/100 extensibility、unbounded speedup、adaptive perf、W1 semantic。
- `E2B_GATES.md` G9 状态为 `CAPACITY_FIXED_VERIFIED`，不是 `PASS`；G9a/G9b 为 `NO EXCEED CONCLUSION`（历史 round-2）。
- `e2b_selfcheck.py` 的 `no v4-pro model id` 检查通过；报告/HTML/GATES 无 v4-pro 正例；W2 真实 provider 为 `deepseek-flash` / `deepseek/deepseek-flash`。`prereg`/`verdict` 中的 v4-pro 字样是禁用策略/检查串，不是使用记录。
- `e2b/scale_lfl3` 的 `case_meta.provider_model`：W1 fake 是 `f701-fake/fake-1`/`legacy-loop`，W2 是 `deepseek/deepseek-flash`/`deepseek-flash`；未出现 v4-pro。⇒ `[SC-1][EC-6]`。

### Q8 时间墙/审批 —— 全部在案，实际最大 71.732s

- 8 个 canonical `time_wall.json`：`case_timeout_s=480`、`human_approved=true`、`approval_ref=E2b-human-preauthorized-20261111`、`wall_violation=false`；实际 57.937 / 59.69 / 61.042 / 62.157 / 67.991 / 70.49 / 70.536 / 71.732s，最大 **71.732s**（≤~78s）。
- P1 fix 的 b3_final/b4_final：`case_timeout_s=120`、`approved_overrun=true`、`human_approved=false`、`approval_ref=F701-P1-owner-20261112`、`wall_violation=false`；实际 60.986 / 62.049s；b3_v2/b4_v3 58.366 / 61.0s。
- 未见 >5min 或未审批超墙；`orphans=[]`、清理精确 PID。⇒ `[EC-3][EC-1]`。

---

## 4. 结论等级

**警示放行 / CAUTION-PASS**（无 HARD；2 项 SOFT + 若干观察项）。

### SOFT

1. **SOFT-R5-1 — `session/http_api.py` 的 listen backlog 5→128 不生效（代码级）**
   - 条件：`[EC-3][SC-3][EC-6]`。
   - 事实：`http_api.py` L362 构造 `ThreadingHTTPServer`（stdlib 在构造期 `server_activate()` → `socket.listen(request_queue_size=5)`），L366 才设 `server.request_queue_size=128`；设置晚于 `listen()`，有效 backlog 仍为 5。报告 L334 / P1_CHANGE §二-6 的「5→128」不成立。
   - 影响：不影响 0/0/0 的实测（keep-alive + wait_ready + 容量派生足以解释），但这是一个**被声称却未生效的修复**；不得作为贡献因子引用，也不能宣称「已避免 N 并发突发被内核拒连」。
   - 建议：构造前设置 `request_queue_size`（子类化或在 `bind_and_activate=False` 下 set 后再 `server_bind/server_activate`），加一个 backlog 探针/测试，或撤回该声明并复测。

2. **SOFT-R5-2 — baseline abort 披露用旧树数值，当前 lfl3 未披露**
   - 条件：`[EC-3][SC-3][EC-6]`。
   - 事实：`E2B_REPORT.md` L548 写 `outcomes.aborted = 88/192/94/97`（`e2b/scale_lfl` 旧值）；当前 judged `e2b/scale_lfl3` 的四个 baseline 是 **86/200/88/199**（completed 16/1/13/2）。§3.6 表只列 baseline `tf=0`，未列当前 aborted，也未标明 L548 是历史 `scale_lfl`。
   - 影响：定性结论（baseline collapse 同时由 throughput 与 abort 驱动）不变；精确数字与当前证据不一致，读者可能引用错误计数。不影响 0/0/0 与 lower-bound 口径。
   - 建议：把 L548 更新为 86/200/88/199，或明确它是 `scale_lfl` 历史值并在 §3.6 增列 lfl3 aborted。

### 观察项（无对应阻断）

- **OBS-R5-a**：`/healthz.pool` 快照未落盘；`shard_capacity` 与 `arm_state` 两处一致（5/8、80/128），第三处 `derived_from_n` 由 `e2b_stats.py` L1297 的 `n_shards == expected` 推导，不是该次运行的 healthz 取值；`test_capacity.py` L225-228 证明代码路径存在。建议每 run 落 `/healthz.pool` 快照。
- **OBS-R5-b**：`full/fix_p1/runs/{b3_final,b4_final}` 的 `shard_capacity.json` 是 nominal 5/8，实际 `arm_state.pids.shards` 4/7；P1_CHANGE §四-3 已披露，这是 S1 no-headroom 的名义记录差异。
- **OBS-R5-c**：`aep/test_aep.py` 18 与 `aep/test_capacity.py` 8 的 pytest cache（239 node IDs、`lastfailed={}`、mtime 06:23）支持「修复后一次运行无失败」，但本审查未重跑；e2b AEP 18/18（9+9）来自 `treatment_v2`，报告标为「unchanged」，不是 post-fix fresh run。
- **OBS-R5-d**：`metrics/test_keepalive.py` 是 standalone 脚本（5 组），不是 pytest 模块；239 node IDs 不包含它。报告 L402/G9 的「239 passed (incl. test_keepalive 5)」措辞不精确；D-T2 证据仍由 `redfirst_keepalive.json` 支撑。
- **OBS-R5-e**：baseline 的 `shard_capacity` 5/8 是公式投影，`arm_state.pids.shards` 为空（pristine 单执行器）；不是假 shard。
- **OBS-R5-f**：8 格 `warmup_ready_all=false`（1s warmup）；报告 L191 已把 N=50/100 描述为 warm system 下界；§3.6 未重复该句，但未把它写成已就绪。
- **OBS-R5-g**：S3 N=100 的 `tf=315` 大于 200 行封顶的 residual（196 503 + 4 business）；是 errors-list 封顶口径，不是矛盾；报告可补一句。
- **OBS-R5-h**：W1 fake 模型 ID baseline `f701-fake/fake-1` / fixed `legacy-loop` 不同；两者都是确定性 fake，不是真实模型对比；与 R4 相同。
- **OBS-R5-i**：`w1_n100_fixed_d` 有 100 次 `http_reconnects`，但 7198/7299 reuse、`transient_exhausted=0`、errors 0；不影响 D-T2 结论，可作为连接失效重连的观测。

### 前轮项处置（resolved / partial）

- **SOFT-R4-1（fig8 跨 N 连线）**：**已解决**——`make_e2b_charts.py` fig8 L587-588/610/626/629 已改为纯 marker（`"o"`/`"s"`/`"^"`），fig8 标注 PRE-FIX，fig12 用 marker；`CHARTS_NOTES.md` L2「fig2/fig8 取消跨 N 连线」现在与几何一致。
- **SOFT-R4-2（baseline aborted 未披露）**：**部分解决**——L548 已增补 aborted 披露，但用的是 `scale_lfl` 旧值；当前 lfl3 的 86/200/88/199 仍未披露 → 残留 SOFT-R5-2。
- **R4 OBS-a（baseline shard 投影）**：仍在，建议脚注（OBS-R5-e）。
- **R4 OBS-c（report/stats mtime）**：本审查不依赖 mtime 证明消费顺序；数值已独立复算。仍建议报告生成顺序在最终 stats 之后（D-T5 风险）。
- **R4 OBS-d/e**：本轮不涉及（Tier B/scale_events 不在 §3.6 判定面）。

---

## 5. 未独立验证项

- `aep/test_aep.py` 18 / `aep/test_capacity.py` 8 未由本审查重跑；仅以 pytest cache 239 node IDs + `lastfailed={}` + 源码交叉核对；不能替代一次经 F40 适配器的正式复跑。
- `metrics/test_keepalive.py` 5 组未由本审查重跑；`redfirst_keepalive.json` 与源码已核对，但它是 standalone 脚本，不是 pytest 5 例。
- 该次 lfl3 运行的 `/healthz.pool` 快照未落盘；`derived_from_n=true` 是由代码路径 + `shard_capacity.n_shards == expected` 推得，不是原始运行字段。
- e2b AEP 18/18 invariant 来自 `treatment_v2`（旧轮），不是本轮 fresh run；`aep/test_aep.py` 的 18 个单测是另一层证据，cache 支持但未重跑。
- PNG 像素未逐像素目视；fig8/fig11/fig12 的几何由 `make_e2b_charts.py` 源码判定（fig8 已无连线；fig11 修复链阶梯；fig12 marker）。
- provider 侧日志不可得；W2 real `deepseek-flash` 的限流/网络与本地 socket 的完全分离未独立验证；本审查只核对可观测错误构成。
- `E2B_REPORT.html` / `E2B_REPORT_CN.html` 未逐句人工核对；`e2b_selfcheck.py` 已检查图引用与 v4-pro 串。
- N=20 smoke 是 5s 窗口、明确排除在 E2b 判定外；本审查未重跑，只核对 64.2/30.2 的 M2LOOP 值。
- `e2b_selfcheck.py` / `e2b_p1_dt2_redproof.py` / `e2b_lfl_redproof.py` 由本审查只读运行；redproof 的临时副本已恢复，`e2b_stats.json` sha256 unchanged。未修改任何证据文件。

---

## 6. 后续动作

- **需修正（不阻断证据主体）**：
  1. 修复 `http_api.make_server` 的 backlog 设置时机（构造前 set，或 `bind_and_activate=False` 后 set 再 bind/activate），或撤回「5→128」声明；若该子修复被作为 G9 贡献因子，需复测。**SOFT-R5-1**。
  2. 将 `E2B_REPORT.md` L548 的 baseline aborted 改为 lfl3 的 **86/200/88/199**，或明确标注它是 `scale_lfl` 历史值，并在 §3.6 补当前值。**SOFT-R5-2**。
  3. 建议：每 run 落 `/healthz.pool`（declared_n/derived_from_n/capacity）快照；把 `metrics/test_keepalive.py` 的 5 组标为 standalone script cases，不混入 pytest 239；把 e2b AEP 18/18 的来源（`treatment_v2`, unchanged）与 `aep/test_aep.py` 18 单测区分；S3 N=100 的 `tf=315` 与 200 行封顶 residual 加一句。
- **可继续**：0/0/0 有原始 `errors` 与 pre-fix stdout 支撑；D-T2 为真修复（实际连接/请求比与 red-first）；修复链 S1→S4 残差迁移如实；8 格 cmd 同参；baseline collapse 与 lower-bound 口径成立；真实 shard/PID/清理；时间墙在案；宣称边界无越界；v4-pro 0。
- **需人类裁定**：本审查结论用于 **V6**，但**不批准 V6、不宣称 FULL**；V6 仍需 Cherry 挂载（本轮未做）与人类签收。SOFT-R5-1/2 必须在人类引用前知悉；若人类要求「所有声称的代码修复都必须真实生效」，SOFT-R5-1 应先修后复测。
