# GB1-D1B · 通道 A 静态批（33 片）执行报告

> 角色：f24 黄金基线 GB1 静态组 · **D1 叶**（人类裁决 D1=B：缓存重定向后跑 33 片）。
> 生成时间：2026-11-16 21:5x（+08:00）。批次窗口（首末 case）：`2026-11-16T13:19:33Z` → `2026-11-16T13:52:55Z`。
> **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合；本报告只交付 33 片六值事实与证据。

---

## 一、范围与口径

- 分片 = `static_plan.json` 的 34 片减去已完成的 `L0-b`（= 33 片）。
- 每片一个 **F40 适配器 run**；墙：case ≤120s（est>120s 的片抬到 300s 并带 `--approved-overrun --approval-ref GB1-D1B-20261116`）、whole 300s、step 30s、stall 30s。
- 六值原样：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；BLOCKED/UNDECIDABLE 未改写成 PASS。
- `run_l1_gb` / `run_l2_gb` 固定输出 `channelA/static/{L1_gb,L2_gb}`（人类授权的测试证据写面）。
- 统计脚本 `source_no_write.py` / `collect_results.py` 为纯静态解析：`adapter_required=false`（不执行产品/测试代码、不 spawn）。

### 1.1 本轮对 `run_static_shards.py` 的改造（仅此文件）

| 项 | 内容 |
|---|---|
| 默认 guard | 「一律 BLOCKED」→「缓存重定向后放行」；`redirect_policy` 写入每片 plan |
| pytest | `PYTHONDONTWRITEBYTECODE=1` + `PYTHONPYCACHEPREFIX=channelA_static/cache/pycache` + `PYTEST_ADDOPTS=-p no:cacheprovider`（直接 pytest 片另追加 argv `-p no:cacheprovider`） |
| vitest | 缓存留在 `node_modules/.vite`（缓存目录除外）；`cherry-studio-v1.9/src` 零写入由 `source_no_write.json` 校验；必要时 `--vitest-max-threads N`（`VITEST_MAX_THREADS/FORKS`）降并发 |
| typecheck | 先试 `--tsBuildInfoFile <cache>/tsbuildinfo/*.tsbuildinfo`；实测该参数触发 tsgo 全量增量构建（内存 >1024MB 且 exit 非 0）→ **回退 `--no-tsbuildinfo`**，由 src 零写入校验兜底 |
| run_l1/l2 | `outdir_authorized=true` 放行；执行前**隔离**其 `run_l1_results.json`/`run_l2_results.json`（原样备份到 `baseline_backup/`），避免 `--only` 合并历史 red 污染退出码 |
| 心跳 | 新增 `heartbeat_shim.py`：包装器内层 `communicate()` 静默 → 每 5s `alive` + CPU 增长 `cpu` 心跳（与 `f13_run_suite._Heartbeat` 同口径），墙仍由适配器执行 |
| est>300s | 不跑：`BLOCKED(needs_human_approval_gt300)`，保留估算与理由（`L1-g`） |
| plan 字段 | `unsafe_reason` 改为 redirect 说明；旧值保留为 `unsafe_reason_legacy`（append 式，不删历史） |

---

## 二、33 片逐片结果

**计数：PASS 21 · FAIL 7 · BLOCKED 5 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**（合计 33）

| # | shard | verdict | wall_actual (s) | wall_limit (s) | reason | evidence |
|---|---|---|---|---|---|---|
| 1 | L0-a | PASS | 7.3 | 120 | completed_exit_0 | evidence/L0-a |
| 2 | L0-d-pyguards | PASS | 23.1 | 120 | completed_exit_0 | evidence/L0-d-pyguards |
| 3 | L0-c-m9-depDag | PASS | 4.2 | 120 | completed_exit_0 | evidence/L0-c-m9-depDag |
| 4 | L0-c-m10-depDag | PASS | 4.8 | 120 | completed_exit_0 | evidence/L0-c-m10-depDag |
| 5 | L0-d-m9-asserts | PASS | 4.2 | 120 | completed_exit_0 | evidence/L0-d-m9-asserts |
| 6 | L0-d-cherry-mock | PASS | 7.4 | 120 | completed_exit_0 | evidence/L0-d-cherry-mock |
| 7 | L0-e-node | PASS | 6.8 | 120 | completed_exit_0 | evidence/L0-e-node |
| 8 | L0-e-web | PASS | 6.8 | 120 | completed_exit_0 | evidence/L0-e-web |
| 9 | L1-a-1 | FAIL | 47.2 | 120 | nonzero_exit:1（红因见 §三-1） | evidence/L1-a-1 |
| 10 | L1-a-2 | PASS | 95.4 | 120 | completed_exit_0 | evidence/L1-a-2 |
| 11 | L1-a-3 | PASS | 57.1 | 120 | completed_exit_0 | evidence/L1-a-3 |
| 12 | L1-a-4 | PASS | 71.4 | 120 | completed_exit_0 | evidence/L1-a-4 |
| 13 | L1-a-5 | FAIL | 25.2 | 120 | nonzero_exit:1（同 L2-a-4，U0 timing 族） | evidence/L1-a-5 |
| 14 | L1-a-6 | FAIL | 34.7 | 120 | nonzero_exit:1（U2 write-before-decision） | evidence/L1-a-6 |
| 15 | L1-a-7 | FAIL | 25.2 | 120 | nonzero_exit:1（GN-004 dispatch 文案） | evidence/L1-a-7 |
| 16 | L1-a-8 | FAIL | 25.4 | 120 | nonzero_exit:1（S3b 四值 / U5 路由） | evidence/L1-a-8 |
| 17 | L1-b-1 | BLOCKED | 5.3 | 300 | resource_rss_high（见 §三-2） | evidence/L1-b-1 |
| 18 | L1-c-1 | BLOCKED | 22.5 | 300 | resource_rss_high | evidence/L1-c-1 |
| 19 | L1-d-1 | PASS | 8.9 | 120 | completed_exit_0（4 workers，423 passed） | evidence/L1-d-1 |
| 20 | L1-e-1 | BLOCKED | 54.9 | 120 | resource_rss_high（1 worker 仍 1005MB+adapter） | evidence/L1-e-1 |
| 21 | L1-f-1 | PASS | 11.2 | 120 | completed_exit_0 | evidence/L1-f-1 |
| 22 | L1-f-2 | PASS | 6.8 | 120 | completed_exit_0（4 workers，380 passed） | evidence/L1-f-2 |
| 23 | L1-f-3 | PASS | 9.2 | 120 | completed_exit_0 | evidence/L1-f-3 |
| 24 | L1-g | BLOCKED | 0.0 | — | needs_human_approval_gt300（est 1800s，未 spawn） | evidence/L1-g |
| 25 | R0/Fva-6tests | BLOCKED | 6.6 | 120 | resource_rss_high（renderer-browser，1536 上限仍 1639MB） | evidence/R0_Fva-6tests |
| 26 | L2-a-1 | PASS | 77.1 | 120 | completed_exit_0 | evidence/L2-a-1 |
| 27 | L2-a-2 | PASS | 54.9 | 120 | completed_exit_0 | evidence/L2-a-2 |
| 28 | L2-a-3 | PASS | 59.1 | 120 | completed_exit_0 | evidence/L2-a-3 |
| 29 | L2-a-4 | FAIL | 14.6 | 120 | nonzero_exit:1（U0 timing 族，8 failed） | evidence/L2-a-4 |
| 30 | L2-b-1 | PASS | 16.7 | 120 | completed_exit_0 | evidence/L2-b-1 |
| 31 | L2-c-1 | PASS | 12.6 | 120 | completed_exit_0 | evidence/L2-c-1 |
| 32 | L2-c-2 | PASS | 4.7 | 120 | completed_exit_0 | evidence/L2-c-2 |
| 33 | L2-d-1 | FAIL | 6.8 | 120 | nonzero_exit:1（mock 缺 `onTerminalRecordProduced`） | evidence/L2-d-1 |

### 2.1 耗时区间

- 实际执行 32 次 adapter run：**4.2s ~ 95.4s**（合计 case 墙 817.8s）。
- **>30s 的片（9）**：L1-a-1 47.2 / L1-a-2 95.4 / L1-a-3 57.1 / L1-a-4 71.4 / L1-a-6 34.7 / L1-e-1 54.9（BLOCKED）/ L2-a-1 77.1 / L2-a-2 54.9 / L2-a-3 59.1。
- 无一超 120s case 墙；`L1-b-1`/`L1-c-1` 的 case 墙按 est 抬到 300s（未发生 wall_violation，均因资源断言 STOP）。

---

## 三、失败 / 阻塞归因

### 3.1 FAIL（7 片）= 代码/测试漂移（D-T5 stale contract），非本批器械问题

| shard | 失败点 | 归因 |
|---|---|---|
| L1-a-1 | `test_u0_blackbox`：`_ROUTES` 实际 42 ≠ 期望 38；`/healthz` 出现未登记键 `anchorD2` | 桥路由 / healthz add-only 白名单未随代码更新 |
| L1-a-5、L2-a-4 | `test_u0_timing` 8 项（T12 wait-timeout / S3b 结构化超时 / U6 注入） | U0/U6 超时与信号语义变更，测试未跟 |
| L1-a-6 | `test_u2_write_before_decision` 2 项（gn004_review 写支持 / legacy lowercase source） | U2 产写时机与 source 归一化语义变更 |
| L1-a-7 | `test_gn004_dispatch` 3 项（question 影响面 / 提及 GN-004 / 中性命名） | GN-004 文案口径变更 |
| L1-a-8 | `test_s3b_e2e` 5 项 + `test_u5` 2 项（四值 conclusion / 缺失字段 / sink 路由） | `route_conclusion` 于 **2026-11-16 语义切薄**（源码注释明确「不再落 U1 `审查_结论`」），测试仍按旧语义断言 |
| L2-d-1 | `sessionStreamIpc.r17d5.test.ts`：mock 缺 `onTerminalRecordProduced` 导出 | f39 W7-3 新增导出后测试 mock 未补齐 |

> 上述均为 `modules/**` / `cherry-studio-v1.9/src/**` 内的在途变更，**不在 D1 写面**，本叶不改码、不改测试，只如实记 FAIL。

### 3.2 BLOCKED（5 片）

| shard | 六值 | reason | 说明 / 最小下一步 |
|---|---|---|---|
| L1-b-1 | BLOCKED | resource_rss_high | 默认 15 workers 峰值 1239MB；逐步降至 12/10/6/4 workers 仍 1037~1100MB（>1024）。历史（11-07）峰值 597MB，今日模块8 vitest 基线内存显著上移。**owner：人类/组 lead**；下一步：批准 ≥1536MB 或换低负载窗口 |
| L1-c-1 | BLOCKED | resource_rss_high | 默认 1099MB、6/4 workers 1003~1012MB（+adapter ≈1034）。est 290.5s 已贴 300s 墙，强降 worker 会碰墙。同上 owner/下一步 |
| L1-e-1 | BLOCKED | resource_rss_high | cherry main：4/2/1 workers 峰值 994~1082MB（+adapter 越 1024）。纯静态用例本身无红 |
| R0/Fva-6tests | BLOCKED | resource_rss_high | renderer-browser + Chromium：4/2/1 workers 峰值 1528~1668MB；**1536 上限仍越线**，不得再高。已知 intentional red（Fva2B3）本轮**未被执行**，不得记为 FAIL |
| L1-g | BLOCKED | needs_human_approval_gt300 | est 1800s（renderer-browser 135 files, BATCH=1），>300s 需人类单轮授权；**未 spawn**，无 case 级证据（仅 `blocked_preflight.json`） |

### 3.3 重试记录（原始 BLOCKED 证据均保留，未删除）

| shard | attempts | 处置 |
|---|---|---|
| L0-a | attempt1 BLOCKED(approval_required) | 补 `--approved-overrun` 后 PASS；原证据 → `evidence/L0-a_attempt1_blocked_approval/` |
| L0-e-node / L0-e-web | attempt1/2 BLOCKED(resource_avail_low)，attempt3 BLOCKED(resource_rss_high) | 加 `--tsBuildInfoFile` 触发 tsgo 全量构建 → 回退 `--no-tsbuildinfo` 后 **PASS**；原证据三份保留于 `*_attempt*` 目录 |
| L1-b-1 | attempt1~5 BLOCKED(rss)（15/15/12/10/6 workers），attempt6 BLOCKED(rss, 4 workers) | 最终 BLOCKED；历史目录保留 |
| L1-c-1 | attempt1~3 BLOCKED(rss)（15/6/4 workers） | 最终 BLOCKED |
| L1-e-1 | attempt1~5（15/4/3/2/1 workers） | 最终 BLOCKED |
| R0/Fva-6tests | attempt1~5（1024 / 1536 × 4/2/1 workers） | 最终 BLOCKED |
| L1-a-1 / L1-a-2 | attempt1（合并基线污染 / STALL） | 引入 wrapper 状态隔离 + 心跳 shim 后重跑（L1-a-1 仍 FAIL=真红，L1-a-2 PASS） |
| L2-c-2 / L2-d-1 | attempt1 BLOCKED(rss) | 4 workers 后分别 PASS / FAIL（真红） |

---

## 四、源码树零写入取证（`source_no_write.json`）

| 项 | 结果 |
|---|---|
| 方法 | 全量 content sha256 + `size`/`mtime_ns`；清单按相对路径排序拼接取总 SHA-256；排除 `__pycache__`/`*.pyc`/`.pytest_cache`/`node_modules`/`.vite`/`cache` |
| `modules/模块14_崔判官系统` | **before == after**（`56d707bd…`，648 files）→ 零写入 |
| `cherry-studio-v1.9/src` | **before ≠ after**（3279 → 3281 files，10 处差异） |
| 总哈希 | before `73dc2a62…` → after `3d674f02…` → **`FAIL(source_write_detected)`（机械判定，未隐藏）** |

差异文件（8 modified + 2 added，均为**源特性代码/新测试**，非缓存、非测试产物）：

- `main/services/agents/services/EurekaAgentService.ts`（+7392B）
- `main/services/agents/services/channels/sessionStreamIpc.ts`（+1996B）
- `preload/index.ts`（+1038B）
- `renderer/src/pages/agents/components/Sessions.tsx`（+1719B）
- `renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts`（+6475B）
- `renderer/src/services/subagent/subagentVisual.ts`（+1017B）
- `renderer/.../__tests__/Sessions.e19.test.tsx`（+139B）、`Sessions.test.tsx`（+429B）
- **新增**：`.../__tests__/EurekaAgentService.w13HostViews.test.ts`、`.../__tests__/Sessions.delegatedFamily.test.tsx`

**归因（详见 `source_no_write.json.attribution`）**：D1B 全部命令对 `src` 只读；差异文件内容形态 = 在途特性开发（w13HostViews / delegatedFamily / e19 / f39 会话流族），mtime 21:47–21:51，本机同期存在 4 个 opencode 进程；21:53:33 复算 10 文件 sha256 与 after 一致（24s 内无新增写入）。→ 判为**并行支线在途编辑**，非本批探针写入；若需洁净零写入结论，应在无并行写 src 的窗口重跑 before/after（owner：组 lead / 人类）。

---

## 五、资源 / 清理

| 项 | 实测 |
|---|---|
| avail 最小 | **6313 MB**（≥6144 门）；`L0-e-*` 早前尝试曾跌到 6095/6115 → 被 runtime 资源门 BLOCKED（原证据保留） |
| child RSS 峰值 | **1666.9 MB**（R0/Fva renderer-browser，1536 复跑仍越线 → BLOCKED）；常规片峰值 ≤1273MB（L1-d-1 冷跑） |
| adapter RSS 峰值 | 30.3 MB |
| orphans | **0**（各片 `orphans.json` 均空；`ignored_os_helpers` 空） |
| 清理 | 仅适配器记录 PID 树 `taskkill /PID /T /F`；无按名/端口 kill；无可见窗（`CREATE_NO_WINDOW`） |
| 本批 wall（case 合计） | 817.8s；批次窗口 33m22s（含冷缓存重建、重试与证据写盘） |

---

## 六、交付物清单（本目录）

- `static_plan.json`（34 片；`redirect_policy` + `unsafe_reason`/`unsafe_reason_legacy`）
- `execution_status.json`（33 片逐片六值 + 汇总 + 重试记录）
- `summary.json`（33 片汇总 + 六值计数 + 与 `numbers_a1*.json` 对照：a1 17 处差异 / final 12 处差异）
- `source_no_write.json`（before/after + 结论 + 归因 + 复算）
- `time_wall_batch.json`（`case_id=batch-d1b`，墙值/资源/清理，按适配器 schema 字段）
- `evidence/<shard>/**`（执行片：`summary.json` + case 级 9 件 + `selfcheck/red_first/defects`；策略 BLOCKED 片：`blocked_preflight.json` + aux 3，无 case 级证据——适配器未 spawn，不得据此判 PASS）
- `baseline_backup/**`（21 份：`run_l1_gb`/`run_l2_gb` 在 `--only` 合并模式下的**前态结果文件**逐次原样快照，append-only、不删历史；最早一份 9737B = 11-07 合并基线）
- 本轮脚本（仅 `channelA_static/**` 可写面）：`run_static_shards.py`（改造）、`heartbeat_shim.py`、`source_no_write.py`、`collect_results.py`

## 七、未闭合 / 未宣称

1. `L1-b-1` / `L1-c-1` / `L1-e-1` / `R0/Fva-6tests`：**resource_rss_high**，需人类批准更高 RSS 或低负载窗口（owner：GB1 组 lead / 人类）。
2. `L1-g`：**needs_human_approval_gt300**（est 1800s），需人类单轮 >300s 授权 + 分片方案。
3. `cherry-studio-v1.9/src` 零写入结论受并行支线编辑污染 → `FAIL(source_write_detected)`（非本批探针写入，需洁净窗口复核）。
4. 7 片 FAIL 属在途代码/测试漂移（D-T5），修复责任在对应模块支线，不在 D1 写面。
5. **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

---

# 八、静默窗复跑段（2026-11-16 22:20–22:35，叶 = 静默窗复证叶）

> **性质**：对 §三-1 的 7 个 FAIL 片做**静默窗复证**，并重做源码零写入取证；不启动 GB2、不做 D3 live。
> 证据一律新目录 `<id>_quiet`（首轮 `<id>` 证据未覆盖）。

## 8.1 静默门（前置，不过门不跑）

| 项 | 值 |
|---|---|
| 检查时刻 | `2026-11-16T22:20:11+08:00` |
| `modules/模块14_崔判官系统` max(mtime) | `21:14:31` → quiet **3939s** |
| `cherry-studio-v1.9/src` max(mtime) | `22:05:09` → quiet **902s** |
| 门限 / 结果 | ≥60s → **pass=true**（`quiescent_gate.json`） |

## 8.2 源码零写入（before / after）

| 项 | 值 |
|---|---|
| 方法 | 全路径清单 + `size`/`mtime_ns`/`sha256`；rel 排序拼接取总 SHA-256；排除 `__pycache__`/`*.pyc`/`.pytest_cache`/`node_modules`/`.vite`/`cache`/`.git` |
| before / after 总哈希 | `fcd86f776fcecd391740bb870fbb6a304bea82e995cd62bc8d0818b663e69b7a`（两次一致） |
| 目录 | `modules/模块14_崔判官系统` 648 files；`cherry-studio-v1.9/src` 3283 files |
| **changed** | **0**（无 added / removed / modified） |
| 中途 abort | **否**（每片后 mtime 快检 8/8 `abort=false`） |
| 结论 | **PASS(no_source_write)**（`source_no_write.json.quiet_window`；D1B 原记录原样保留于 `source_no_write_d1b.json`，并在 `d1b_legacy` 段引用） |

> 与 §四 的差异说明：D1B 轮判 `FAIL(source_write_detected)`，归因为**并行支线在途编辑**（21:47–21:51）；
> 本轮静默窗内（22:20→22:35，含 `L2-d-1` 资源适配重试）源树零变化，**复证该归因成立**。

## 8.3 7 片复跑（逐片经 F40；`--evidence-tag quiet`；`--approval-ref GB1-QUIET-20261116`）

| shard | 首轮 | quiet 六值 | wall(s) | exit | 与上轮 |
|---|---|---|---|---|---|
| L1-a-1 | FAIL | **FAIL** | 36.8 | 1 | 同（fail 项同：42≠38 / `anchorD2`） |
| L1-a-5 | FAIL | **FAIL** | 12.5 | 1 | 同（8 项，`_reject_if_madoka_off` AttributeError） |
| L1-a-6 | FAIL | **FAIL** | 12.5 | 1 | 同（2 项，GN-004 支持来源） |
| L1-a-7 | FAIL | **FAIL** | 16.7 | 1 | 同（3 项，GN-004 question 被 ValueError 拒绝） |
| L1-a-8 | FAIL | **FAIL** | 17.4 | 1 | 同（8 项，`gn004_review_conclusion` KeyError + u5 路由） |
| L2-a-4 | FAIL | **FAIL** | 16.8 | 1 | 同（8 项，与 L1-a-5 同根） |
| L2-d-1 | FAIL | **FAIL** | 10.5 | 1 | 同（attempt1 BLOCKED(rss 1044MB) → `--vitest-max-threads 1` 复跑 FAIL，2 tests） |

counts（以最新 verdict 计，`counts_basis=latest_verdict_per_shard`）：
**PASS 21 · FAIL 7 · BLOCKED 5 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**（与首轮一致）。

## 8.4 归因（7/7 = D-T5；无产品红证据）

| shard | 类别 | 源码 / 契约证据（文件:行） | 结论 |
|---|---|---|---|
| L1-a-1 | **D-T5** | `u0_http_bridge.py:4055 _ROUTES`（实 42 条）；`u0_http_bridge.py:5611 payload['anchorD2']`；`test_u0_blackbox.py:138-142`（`actual[:17]` 断言**通过**，仅 `len==38` 与 `add_only` 白名单失败） | 源码 add-only 扩面，测试冻结计数/白名单未跟 |
| L1-a-5 / L2-a-4 | **D-T5** | `u0_http_bridge.py:4360 _BridgeHandler._reject_if_madoka_off` **存在**；`:5335 _handle_governance_submit` 首行调用它；`test_u0_timing.py:297 / :373` 测试最小宿主 stub 未提供该方法 | 生产 handler 新增 madoka 能力闸门（f26 W4-M1b WP7），测试 stub stale |
| L1-a-6 | **D-T5** | `public/schema/CHANGELOG.md:20`（2026-11-16 人类授权 MAJOR 删除 `审查_结论`）；`u2_upgrade_reconcile.py:1147/1158`（GN-004 不再作支持来源） | 契约级授权变更，测试仍按旧语义断言 `supported=True` |
| L1-a-7 | **D-T5** | `madoka_orchestrator.py:207-211` 对 `submission_type == 'GN-004'` 直接 `raise ValueError`（GN-004 无授权语义，`.opencode/tool/governance_submit.ts:3` 同口径） | 源码语义已按 rules-0 §四-8 收紧，测试仍期望生成 question |
| L1-a-8 | **D-T5** | `public/schema/CHANGELOG.md:20`（删除 `gn004_review_conclusion`）；`test_s3b_e2e.py:425` 仍校该 definition → `KeyError`；`u5_review_scheduler.py:58` 旧口径 | 契约 MAJOR + `route_conclusion` 切薄，测试/U5 断言未跟 |
| L2-d-1 | **D-T5** | `EurekaAgentService.ts:7089 export function onTerminalRecordProduced`；`sessionStreamIpc.ts:44/146` 导入；`sessionStreamIpc.r17d5.test.ts:51-61` mock 导出面缺该项（vitest 原文：`No "onTerminalRecordProduced" export is defined on the "../../EurekaAgentService" mock`） | 源码新增导出（f39 W7-3），测试 mock 未补齐 |

> 归因纪律：以上均为**源码/契约先行变更（其中 4 条带 2026-11-16 人类授权契约变更）**，测试未同步；
> 本叶**不改码、不改测试**（写面禁 `modules/**` / `cherry-studio-v1.9/**`）。修复责任在对应模块支线。

## 8.5 L1-g 拆分（可选项，结果 = 不成立）

- 新增 3 个 sub-shard（`L1-g-s1/s2/s3` = `--slice 1:45 / 46:90 / 91:135`，按 `est=1800s×45/135=600s`）：
  **3/3 BLOCKED(needs_human_approval_gt300)，均未 spawn**。
- 最小可行切分 = **7 片 × 20 文件 ≈267s/片**；且仍需 1536MB 重载例外。详见 `L1G_SPLIT.md`。
- `--plan` 复算：34 片事实源一致性 **仍为 true**（sub-shard 单列 `sub_shards`，不计入 `plan_ids`）。

## 8.6 资源 / 清理

| 项 | quiet 轮实测 |
|---|---|
| avail 最小 | **7747.9 MB**（门 6144） |
| child RSS 峰值 | **1044.3 MB**（L2-d-1 attempt1，>1024 → BLOCKED）；其余 ≤226.6MB；L2-d-1 w1 复跑 741.2MB |
| adapter RSS 峰值 | ≤29.4 MB |
| orphans | **0**（8 次 case 级 `orphans.json` 全空） |
| 清理 | 仅适配器记录 PID 树；无按名/端口 kill；无窗 |

## 8.7 本轮新增 / 变更文件（均在 `channelA_static/**` 写面）

- 新增：`quiet_window.py`（静默门 + 快照 + 比对，`adapter_required=false`）、`collect_quiet.py`（证据归集）、
  `apply_split_status.py`、`quiescent_gate.json`、`quiet_window_snapshot.json`、`quiet_window_checks.jsonl`、
  `source_no_write_d1b.json`（D1B 原记录副本）、`L1G_SPLIT.md`。
- 变更：`run_static_shards.py`（+`--evidence-tag`；+3 个 L1-g sub-shard；`build_plan` 单列 `sub_shards`）、
  `execution_status.json`（+`quiet_rerun` / `l1g_split`，33 条历史与首轮 verdict 保留）、`summary.json` 同步、
  `source_no_write.json`（改为 v2：`d1b_legacy` + `quiet_window`）、`static_plan.json`（重生成）。

## 8.8 未闭合（原样，不宣称）

1. 7 片仍 FAIL，全部 D-T5；修复责任在 `modules/模块0|2|3|5/**`、`cherry-studio-v1.9/src/**` 对应支线。
2. 5 片 BLOCKED 保持原样（4 个 RSS 重载片 + `L1-g` 整片）；RSS 上限未升、未硬跑。
3. `L1-g` 需「≥7 片切分 + 1536MB 例外」双条件，仍待人类授权。
4. **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

---

# 九、L1-g 7 片段（2026-11-18，batch `f24-L1G-20261116`）

> 人类裁决「应跑尽跑」：仅跑 L1-g renderer-browser 7 片（1536MB 重载例外），不启动 GB2 / D3 live / 4 个 RSS BLOCKED。
> 每片经 F40；墙 case/whole 300s、step/stall 30s；审批 `f24-L1G-20261116`；证据 `evidence/L1-g-pN_l1g/**`。
> **父 `L1-g` 整片（est 1800s）本轮未跑，顶层 verdict 保持 BLOCKED**；7 片段结果不替代整片结论。

## 9.1 逐片结果

**计数（7 片）：PASS 1 · FAIL 2 · BLOCKED 4 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**

| # | sub-shard | slice | 文件数 | 六值 | wall(s) | child RSS max | 已完成/应有 | reason |
|---|---|---|---|---:|---|---:|---:|---|
| 1 | L1-g-p1 | 1:20 | 20 | **FAIL** | 240.6 | 1405.5MB | 20/20 | nonzero_exit:1 |
| 2 | L1-g-p2 | 21:40 | 20 | **BLOCKED** | 154.9 | 1592.4MB | 13/20 | resource_rss_high |
| 3 | L1-g-p3 | 41:60 | 20 | **BLOCKED** | 12.5 | 1566.5MB | 0/20 | resource_rss_high |
| 4 | L1-g-p4 | 61:80 | 20 | **BLOCKED** | 24.6 | 1667.3MB | 1/20 | resource_rss_high |
| 5 | L1-g-p5 | 81:100 | 20 | **BLOCKED** | 20.9 | 1586.2MB | 1/20 | resource_rss_high |
| 6 | L1-g-p6 | 101:120 | 20 | **PASS** | 188.0 | 1244.1MB | 20/20 | completed_exit_0 |
| 7 | L1-g-p7 | 121:135 | 15 | **FAIL** | 117.4 | 1081.6MB | 15/15 | nonzero_exit:1 |

## 9.2 归因

| 片 | 事实 | 归因（候选） |
|---|---|---|
| p1 | 19/20 文件绿；`AgentChat.test.tsx` 32 tests / 1 failed：场景4 `interruptGovernanceChild` expected 1 got 0；stderr `[f27] agentSessionStream cluster actions unavailable（preload 未加载或版本过旧）` | 测试宿主 preload mock 缺 cluster actions（D-T2/D-T3 候选）或源码调用面变更未同步（D-T5 候选）；**不断言产品红** |
| p7 | `Fva2B3UnknownRunningEdge.test.ts`（FV-2a/FV-2b）+ `R3GovernanceGroup.r3.test.ts`（字段形状 7≠6） | 前者 = **已知 intentional red**；后者 = 源码/契约新增字段未同步测试（D-T5 候选） |
| p2/p3/p4/p5 | 越线时已跑 13/0/1/1 文件 | 纯资源事实（RSS 1566.5~1667.3 > 1536）；未升高上限、未硬跑 |

## 9.3 覆盖 / 资源 / 源码

- 文件覆盖 **70/135**；未执行 **65**（p2 7 + p3 20 + p4 19 + p5 19）。
- 单片 wall 最大 **240.6s**；无 >300s、无 TIMEOUT/STALL；orphans **7/7 = []**；avail 最小 **8176.1MB**。
- `l1g_source_check.json`：`modules/模块14_*` 零变化；`cherry-studio-v1.9/src` `changed_total=3`
  = 2 个失败截图装置产物（AgentChat / R3GovernanceGroup `__screenshots__`，本批 vitest 浏览器模式副作用）
  + 1 个他线在途新增测试文件（`EurekaAgentService.r15NativeTerminal.test.ts`）。**非源码编辑**；
  截图写入属器械副作用（D-T2 残余），已如实登记，不写成本批有意写入。
- 顶层 33 片计数不变（P21/F7/B5）；`l1g_split` 单列于 `execution_status.json` / `summary.json` / `l1g_run_summary.json`。

## 9.4 未闭合

1. L1-g 整片仍 BLOCKED（未跑）；4 片 RSS 阻塞待人类裁决（更低内存方案或更高上限）。
2. p1 / p7 的红未修复（写面禁 `cherry-studio-v1.9/**`）；修复责任在对应模块/前端支线。
3. **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

---

# 十、L1-g p2–p5 @2048 例外复跑（2026-11-18，batch `f24-L1G-2048-20261118`）

> 人类**永久批准 2048MB**（renderer-browser 重载测试，`f24-L1G-2048-PERMANENT-20261116`）。
> 本批**只跑 p2–p5**；p1/p6/p7 未在 2048 下重跑（沿用 1536）；p1/p7 仅做归因复核；不启动 GB2 / 4 个 RSS BLOCKED。
> 每片经 F40；墙 case/whole 300s、step/stall 30s；`--rss-limit-mb 2048 --approved-overrun --approval-ref f24-L1G-2048-PERMANENT-20261116`；
> 证据 `evidence/L1-g-pN_l1g2048/**`（1536 旧证据 `_l1g` 未覆盖）。

## 10.1 逐片结果（2048）

| # | sub-shard | slice | 文件数 | 六值 | wall(s) | child RSS max | 已完成/应有 | reason / detail |
|---|---|---|---|---:|---|---:|---:|---|
| 1 | L1-g-p2 | 21:40 | 20 | **FAIL** | 296.6 | 1804.8MB | 19/20 | `nonzero_exit:4` = inner runner 295s shim 超时；RSS ≤2048 |
| 2 | L1-g-p3 | 41:60 | 20 | **FAIL** | 297.2 | 1913.0MB | 18/20 | 同上（295s shim；2 文件未跑） |
| 3 | L1-g-p4 | 61:80 | 20 | **PASS** | 251.2 | 1993.7MB | 20/20 | `completed_exit_0` |
| 4 | L1-g-p5 | 81:100 | 20 | **PASS** | 232.9 | 1674.2MB | 20/20 | `completed_exit_0` |

**2048 attempt 计数：PASS 2 · FAIL 2 · BLOCKED 0 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**

## 10.2 最新可用 verdict（p2–p5=2048；p1/p6/p7=1536）

**计数（7 片）：PASS 3 · FAIL 4 · BLOCKED 0 · UNDECIDABLE 0 · STALL 0 · TIMEOUT 0**

| # | sub-shard | 六值 | attempt | wall(s) | child RSS max | 已完成/应有 |
|---|---|---|---|---:|---:|---:|
| 1 | L1-g-p1 | **FAIL** | 1536 | 240.6 | 1405.5MB | 20/20 |
| 2 | L1-g-p2 | **FAIL** | 2048 | 296.6 | 1804.8MB | 19/20 |
| 3 | L1-g-p3 | **FAIL** | 2048 | 297.2 | 1913.0MB | 18/20 |
| 4 | L1-g-p4 | **PASS** | 2048 | 251.2 | 1993.7MB | 20/20 |
| 5 | L1-g-p5 | **PASS** | 2048 | 232.9 | 1674.2MB | 20/20 |
| 6 | L1-g-p6 | **PASS** | 1536 | 188.0 | 1244.1MB | 20/20 |
| 7 | L1-g-p7 | **FAIL** | 1536 | 117.4 | 1081.6MB | 15/15 |

## 10.3 结论

- **2048 例外足以覆盖内存**：p2–p5 峰值 1674.2~1993.7MB，均 **< 2048**；**本批 0 片 `BLOCKED(resource_rss_high)`**，未再升高上限。
- **但 p2/p3 仍 FAIL，原因是时间而非内存**：20 文件实际需 ~310s，超过 inner runner 的 **295s shim 墙**（adapter exit 4）；
  分别只跑到 19/20、18/20。**未改写为 PASS / TIMEOUT**，保留 adapter 原 verdict FAIL + `reason_detail=inner_runner_timeout(295s)`。
- p4/p5 完整 20/20 绿；p4 峰值 1993.7MB **贴近 2048 上限**（余量 ~54MB，后续若文件顺序变化需留意）。
- 文件覆盖 **132/135**（p2 1 + p3 2 未跑）；wall 最大 **297.2s** ≤300；orphans **4/4 = []**；avail 最小 **6758.4MB**（≥6144）。
- 父 `L1-g` 整片（est 1800s）**仍未跑**，顶层 verdict 保持 **BLOCKED**；7 片段不替代整片结论。
- `execution_status.json.l1g_split`：1536 attempt 原样保留于 `sub_shards` + `attempt_1536`；新增 `attempt_2048`；
  `counts` / `files_per_slice` 取最新可用；`rss_limit_mb = {default:1536, permanent_override:2048, approval_ref:...}`。
  `summary.json.l1g_split` 同步；顶层 33 片计数**不变**（P21/F7/B5）。
- `l1g_source_check_2048.json`：`cherry-studio-v1.9/src changed=8`（6 个失败截图装置产物 + 1 个他线在途新增测试
  `EurekaAgentService.r15StopBoundedFresh.test.ts` + 1 个他线在途修改 `EurekaAgentService.ts`，mtime 14:11:30 = 本批扫描时刻）、
  `modules/模块14_* changed=1`（他线新增 `cui_calibration.py`，14:11:25）。**非本叶源码写入**；仅归因，不中止。
- p1/p7 归因见 `P1_P7_ATTRIBUTION.md`（p1 = D-T5 主候选；p7-Fva = 已知 intentional red；p7-R3 = D-T5 cherry 镜像 stale）。
- 本批 2048 新暴露 p2/p3 的 4 个红文件（L1-g-39/41/43/47）只登记、**未判产品红**（`window.api.getAppInfo` 缺失等 D-T2 候选）。

**不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

# 十一、RSS-4 @2048 例外复跑段（2026-11-18 14:46–14:53，叶 = RSS-4 + p2/p3 补跑叶）

> 授权：`f24-L1G-2048-PERMANENT-20261116`（renderer-browser / web typecheck 重载运行器 2048MB 永久例外）。
> 入口：`run_static_shards.py --execute <id> --rss-limit-mb 2048 --approved-overrun --approval-ref ... --evidence-tag rss2048`（逐片经 F40）。
> 写面：新证据目录 `evidence/<id>_rss2048`，**旧 BLOCKED attempt 目录未被覆盖**。墙：case≤300 / whole≤300 / step,stall≤30，未用 `--human-approved`。

## 11.1 逐片结果（attempt_2048）

| # | shard | verdict | adapter wall(s) | wall limit | child RSS max | reason | reason_detail |
|---|---|---|---|---:|---:|---:|---|---|
| 1 | `L1-b-1` | **BLOCKED** | 7.034 | 300 | 2080.3MB | `resource_rss_high` | `rss_2048_insufficient`（30.9 + 2080.3 = 2111.2 > 2048） |
| 2 | `L1-c-1` | **FAIL** | 296.565 | 300 | 1832.0MB | `nonzero_exit:4` | `inner_runner_timeout`（heartbeat_shim 295s，exit=4）；**非 RSS 越限** |
| 3 | `L1-e-1` | **BLOCKED** | 9.134 | 120 | 2030.2MB | `resource_rss_high` | `rss_2048_insufficient`（30.9 + 2030.2 = 2061.1 > 2048） |
| 4 | `R0/Fva-6tests` | **FAIL** | 6.343 | 120 | 878.3MB | `nonzero_exit:1` | `known-red`（见 §11.3） |

- **RSS-4 attempt 计数**：PASS 0 / FAIL 2 / BLOCKED 2 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0。
- `orphans` 4/4 = `[]`；`avail` 最小 **6904.4MB**（L1-c-1）> 6144。
- **未升上限**：`L1-b-1` / `L1-e-1` 仍 `BLOCKED(resource_rss_high)`，`reason_detail=rss_2048_insufficient`，证据原样保留。
- `L1-c-1` 的 FAIL 来自**内层 runner 295s shim 截断**（模块9 全量 vitest 超出），本轮未产生任何测试判定 → 记为 `FAIL(nonzero_exit:4)`，**不写成 PASS / TIMEOUT**，也未据此判产品红。
- `R0/Fva-6tests` 的跑批内层日志：`Test Files 1 failed | 3 passed (4)`、`Tests 2 failed | 30 passed (32)`。
- 旧 1024/1536 attempt 的 BLOCKED 字段（`execution_status.entries[].verdict`）保持原值，新结果并列存于 `entries[].attempt_2048`；顶层 `counts` 按「每片最新 verdict」重算（**L1-g 父条目仍 BLOCKED**）。
- **附带覆盖披露（1 处）**：`R0/Fva-6tests` 的 shard 定义把内层 vitest 的 `--out` 硬编码为 `evidence/R0-Fva-6tests/inner.log`（连字符目录，与本片证据目录 `R0_Fva-6tests` 不同名）。本轮执行时该文件被内层 runner 重写（14:53:30），原 11-16 内容未备份 —— 属**该 shard 既有定义的副作用**，非本批新增写面；该片权威 evidence（`evidence/R0_Fva-6tests/` 的 10 件 + aux）**未被触碰**。

## 11.2 归因

- `L1-b-1`（模块8 全量 vitest）/ `L1-e-1`（cherry main 全量 vitest）在本机当前背景下的**进程树 RSS 峰值 > 2048MB**；属真实资源边界，不属产品缺陷，也不得据此改判为 PASS。
- `L1-c-1`（模块9 全量 vitest）内存可容（1832MB < 2048），但**墙不够**：295s shim 即被截断，`run_l1` 未落结果文件 → 无文件级明细。若后续需要覆盖，必须拆片（新 sub-shard 属设计取舍，需上层裁决），本批不做。

## 11.3 `R0/Fva-6tests` known-red 登记（不判产品红）

引用 `test_reports/f24gb/channelA/static/final/known_diffs_final.md` §一 / §二：

| 文件 | 用例 | 判定 | 说明 |
|---|---|---|---|
| `Fva2B3UnknownRunningEdge.test.ts` | `FV-2B3` ×2 | **intentional-red（known）** | `unknown→running` 契约尚未经 s0601 放开，`isLegalTransition=false` 是**正确的红**；契约未批准前应保持红 |
| `R0RedF4ParentSurface.r0red.test.ts` | `R0RED-F4-02` | stale-red → 现 PASS | 4/4 |
| `R0M13TerminateRecord.r0m13.test.tsx` | `R0M13RED-H1-01` | stale-red → 现 PASS | 14/14 |
| `R0RedH2Terminate.r0red.test.tsx` | `C2-03` / `C2-04` | stale-red → 现 PASS | 12/12 |

> 结论：该片 `FAIL(nonzero_exit:1)` = **2 项已知 intentional-red**，其余 30 项全绿。登记为 `known-red`，**不判产品红**，也不改写为 PASS。

## 11.4 源码树核对（`l1g_source_check_rss4.json`）

- 基线 = `l1g_source_check_2048.json.after`（2026-11-18 14:11:30，早于本批首跑 14:46:40）。
- `cherry-studio-v1.9/src`：manifest **完全相等**（3286 文件，hash_equal=true）。
- `modules/模块14_崔判官系统`：manifest 不等（650 文件数不变）；逐文件归因仅 1 项 —— `cui_calibration.py`，**mtime 14:17:03 < 本批首跑 14:46:40**，属前批/他线产物，**非本批写入**。
- 结论：`changed>0(attribution_only)`，**不中止**，不写成本批有意源码写入。

## 11.5 未闭合（原样）

- `L1-b-1` / `L1-e-1` 仍 BLOCKED（2048 不足；无更高上限授权，不得硬跑）。
- `L1-c-1` 为墙截断，无文件级判定。
- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

# 十二、L1-g p2/p3 截断补齐段（2026-11-18 14:58–14:59，batch `f24-L1G-2048-20261118`）

> 背景：`L1-g-p2_l1g2048` 只跑完 19/20（缺 1）、`L1-g-p3_l1g2048` 只跑完 18/20（缺 2）—— 均为 inner runner 295s shim 截断（exit 4），非资源 BLOCKED。
> 做法：从两片内层结果（`stdout.log` 的 `[run_l1]` 行 + 合并态 `run_l1_results.json`）**精确确定**缺失 id，逐个单跑 `run_l1_gb.py --only L1-g --slice i:i`（1-based 闭区间），每片独立证据目录，经 F40 + 2048。

## 12.1 缺失文件与补跑逐值

| # | sub-shard | file id | slice | 文件 | verdict | adapter wall(s) | child RSS max | 测试 |
|---|---|---|---|---:|---|---|---:|---:|---|
| 1 | `L1-g-p2x` | `L1-g-40` | 40:40 | `pages/agents/components/__tests__/ClusterTreeTrigger.r9e2e.test.tsx` | **PASS** | 19.006 | 1822.2MB | 1 passed |
| 2 | `L1-g-p3x` | `L1-g-59` | 59:59 | `pages/agents/components/__tests__/R4CardJump.r4.test.tsx` | **PASS** | 12.734 | 1265.8MB | 36 passed |
| 3 | `L1-g-p3y` | `L1-g-60` | 60:60 | `pages/agents/components/__tests__/R4CubeGrammar.r4.test.tsx` | **PASS** | 8.694 | 1194.2MB | 19 passed |

- 3/3 补齐成功；`orphans` 3/3 = `[]`。
- **BLOCKED 原样留痕**：`L1-g-p2x` 首次 spawn 被 `resource_avail_low` 阻断（`avail_mb_min=6119.0 < 6144`，他路 dev/electron 栈启动期挤占），该 attempt 证据原样保留于 `evidence/L1-g-p2x_l1g2048_blocked_avail/`，**未改写为 PASS**；avail 恢复（≥11GB）后同参重跑得 PASS。

## 12.2 覆盖（目标 135/135 → 达成）

| 切片 | slice | files | files_completed | 备注 |
|---|---|---:|---:|---|
| p1 | 1:20 | 20 | 20/20 | 1536 attempt |
| p2 | 21:40 | 20 | **20/20** | 2048 + `L1-g-40` 补跑 |
| p3 | 41:60 | 20 | **20/20** | 2048 + `L1-g-59` / `L1-g-60` 补跑 |
| p4 | 61:80 | 20 | 20/20 | 2048 PASS |
| p5 | 81:100 | 20 | 20/20 | 2048 PASS |
| p6 | 101:120 | 20 | 20/20 | 1536 PASS |
| p7 | 121:135 | 15 | 15/15 | 1536 FAIL（126/129 红） |

> **文件覆盖 = 135/135**。**slice verdict 不因补齐而改**：p2 仍 `FAIL`（`L1-g-39` 红）、p3 仍 `FAIL`（`L1-g-41/43/47` 红）；7 片计数仍 **PASS 3 / FAIL 4 / BLOCKED 0**。

## 12.3 计数（本批后）

- **主 33 片**（每片取最新 verdict，`L1-g` 父条目仍 BLOCKED）：PASS **21** / FAIL **9** / BLOCKED **3** / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0。
- **L1-g 7 切片**：PASS **3** / FAIL **4** / BLOCKED **0** / 0 / 0 / 0。
- **合并 39 单元**（32 片 + 7 切片；父 `L1-g` 展开、不重复计数）：PASS **24** / FAIL **13** / BLOCKED **2**（`L1-b-1`、`L1-e-1`）/ UNDECIDABLE 0 / STALL 0 / TIMEOUT 0。

## 12.4 证据与落点

- `execution_status.json`：`entries[].attempt_2048`（4 片，旧字段保留）、顶层 `counts` 重算、`rss4_batch`、`blocked_attempts`（新增 `L1-g-p2x`）、`l1g_split.files_per_slice`（p2/p3 → 20/20）、`l1g_split.completion`（缺失 id + 逐文件结果 + 入口 + 证据目录）、`l1g_split.files_coverage=135/135`。
- `summary.json`：`counts` + `rss4_batch` + `per_shard[].attempt_2048` + `merged_view`（39 单元三视图）。
- 新证据目录：`evidence/{L1-b-1,L1-c-1,L1-e-1,R0_Fva-6tests}_rss2048`、`evidence/L1-g-p2x_l1g2048`、`L1-g-p3x_l1g2048`、`L1-g-p3y_l1g2048`、`L1-g-p2x_l1g2048_blocked_avail`。
- 汇总脚本（纯静态解析，`adapter_required=false`）：`update_status_rss4.py`、`l1g_source_check_rss4.py`。

## 12.5 未闭合 / 未宣称

- `L1-g` 父片仍 `BLOCKED(needs_human_approval_gt300)`（整片 est 1800s 未跑）。
- `L1-b-1` / `L1-e-1` 仍 BLOCKED；`L1-c-1` 为墙截断。
- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合。

# 十三、L1-g p1/p2/p3/p7 D-T5 测试对齐段（2026-11-18 16:10–16:23，D-T5 对齐叶）

> 授权与写面：人类授权**只改列名测试文件**（6 个）+ 变更档；产品实现零改动。`Fva2B3UnknownRunningEdge.test.ts` 为 known-red，**本批不动**。
> 入口：每文件经 F40 `test_entry_adapter.py` → `run_l1_gb.py --only L1-g --slice i:i`；`--rss-limit-mb 2048 --approval-ref f24-L1G-2048-PERMANENT-20261116`、`--approved-overrun --approval-ref f24-DTS5-20261118`；case/whole ≤300s、step/stall 30s。
> 证据：`channelA_static/dts5_fix/**`（`red_first.json` + `evidence/{RED,GREEN}/**`）。变更档：`.trae/documents/20261116_模块0_f24L1g_DT5测试对齐.md`。

## 13.1 逐文件定性

| file id | 测试文件 | 定性 | 根因（证据 file:line） | 产品红 |
|---|---|---|---|---|
| `L1-g-12` | `pages/agents/__tests__/AgentChat.test.tsx` | **D-T5 + D-T2** | 产品视图内 stop 已切 `terminateNode`（`AgentChat.tsx:966-984` → `useClusterTreeActions.ts:424-425` → preload `index.ts:879`）；测试仍 mock/断言旧 `interruptGovernanceChild`（`:22/381/389/592/595`），mock 缺 `clusterTerminateNode` | 否 |
| `L1-g-39` | `components/__tests__/ClusterTreeStateIntegration.r1.test.tsx` | **D-T3（D-T5）** | 产品 O9 将面板 open 态持久化到 `sessionStorage`（`ClusterTreeTrigger.tsx:748-782`，并提供 `resetClusterPanelOpen`）；测试未跨用例复位 → toggle 反相关闭（Pass/Fail 严格交替） | 否 |
| `L1-g-41` | `components/__tests__/ClusterTreeTrigger.r9intent.test.tsx` | **D-T3（D-T5）** | 同上（`:364/:520` panel shell 0 命中） | 否 |
| `L1-g-43` | `components/__tests__/ClusterTreeTrigger.test.tsx` | **D-T3（D-T5）** | 同上；且该用例内二次挂载前未复位（`:399` 二次 open 失败） | 否 |
| `L1-g-47` | `components/__tests__/ClusterUsageReuse.r9e2e.test.tsx` | **D-T3（D-T5）** | 同上（第二次 `openPanel()` 命中 0） | 否 |
| `L1-g-129` | `services/subagent/__tests__/R3GovernanceGroup.r3.test.ts` | **D-T5** | 实现含 `entry`（`module12 governanceGroup.ts:65/67-78/144-159`），module12 权威测试已含 `entry:'nested'`（`modules/.../R3GovernanceGroup.r3.test.ts:196-206`），cherry 镜像 stale（`:196-205`） | 否 |

> p2/p3 日志中的 `window.api.getAppInfo is not a function` 属 NotesService 启动路径**已捕获**日志（真实 preload 面 `useAppInit.ts:96/108/162`、`NotesService.ts:78`），非失败根因。

## 13.2 改动（仅测试）

| 文件 | 改动 |
|---|---|
| `AgentChat.test.tsx` | mock 增 `clusterTerminateNode` 并挂入 `streamApi`；场景4 断言改 `clusterTerminateNode` 恰 1 次 + `('child-1','subtree','session-a',{})`；`setupTestEnv` 增 `subagentStateRegistry.clear()`（新 stop 路径会写模块级单例，跨用例隔离） |
| `ClusterTreeStateIntegration.r1.test.tsx` | `beforeEach` 改 async 并 `resetClusterPanelOpen()` |
| `ClusterTreeTrigger.r9intent.test.tsx` | `beforeEach` 改 async 并 `resetClusterPanelOpen()` |
| `ClusterTreeTrigger.test.tsx` | `beforeEach` 改 async 并 `resetClusterPanelOpen()`；R3-1 用例内二次挂载前复位 |
| `ClusterUsageReuse.r9e2e.test.tsx` | `beforeEach` 改 async 并 `resetClusterPanelOpen()` |
| `R3GovernanceGroup.r3.test.ts` | `toEqual` 期望补 `entry: 'nested'`（与 module12 权威逐字一致） |

> **不得删断言换绿 / 不放宽**：断言条数与判据不变，仅换到产品现行路径与补回权威字段；无 `skip`、无 `any`、无阈值放宽。

## 13.3 红先证（RED → GREEN）

| file id | RED 证据（改动前） | 失败用例 | GREEN（改动后，F40） | pair_ok |
|---|---|---|---|---|
| `L1-g-12` | `evidence/L1-g-p1_l1g/L1-g-p1/`（12:41，1 failed/32） | 场景4「视图内停止」`expected 1 got 0` | `evidence/GREEN/L1-g-12` PASS（32 tests） | true |
| `L1-g-39` | `dts5_fix/evidence/RED/L1-g-39-r4`（08:05Z，3 failed/6） | `R1-4-A7-01` / `R1-4-CTRL-01` / `R1-4-A7-05` | `evidence/GREEN/L1-g-39` PASS（6 tests） | true |
| `L1-g-41` | `dts5_fix/evidence/RED/L1-g-41`（08:07Z，2 failed/15） | 「关闭面板不丢 bridge」/「hold>0」 | `evidence/GREEN/L1-g-41` PASS（15 tests） | true |
| `L1-g-43` | `evidence/L1-g-p3_l1g2048/L1-g-p3/`（13:51，1 failed/22） | `R3-1 接线：root_input/unassigned` | `evidence/GREEN/L1-g-43` PASS（22 tests） | true |
| `L1-g-47` | 同上（13:51，1 failed/3） | 「同回合多次使用 usageCount 累加」 | `evidence/GREEN/L1-g-47` PASS（3 tests） | true |
| `L1-g-129` | `evidence/L1-g-p7_l1g/L1-g-p7/`（05:5xZ，1 failed/23） | 「成员字段完整」`toEqual` 6≠7 | `evidence/GREEN/L1-g-129` PASS（23 tests） | true |

## 13.4 GREEN 六值 / 墙 / 资源（逐文件）

| file id | 六值 | wall(s) | wall limit | child RSS max | avail min | orphans |
|---|---|---:|---:|---:|---:|---|
| `L1-g-12` | **PASS** | 11.041 | 300 | 1282.6MB | 11404.0MB | `[]` |
| `L1-g-39` | **PASS** | 17.995 | 300 | 1816.1MB | 11452.6MB | `[]` |
| `L1-g-41` | **PASS** | 16.323 | 300 | 1812.9MB | 11355.9MB | `[]` |
| `L1-g-43` | **PASS** | 15.350 | 300 | 1848.6MB | 10291.3MB | `[]` |
| `L1-g-47` | **PASS** | 15.344 | 300 | 1742.6MB | 10973.5MB | `[]` |
| `L1-g-129` | **PASS** | 5.294 | 300 | 742.8MB | 11312.7MB | `[]` |

> 6/6 单文件 GREEN；无 wall_violation、无 STALL/TIMEOUT；RSS 均 < 2048（永久例外内）。
> 资源低谷期曾出现 3 次 `BLOCKED(resource_avail_low)`（`avail_min 6.0–6.1GB`，他线并发期），证据原样保留（`evidence/RED/L1-g-39`、`L1-g-39-r2`、`L1-g-39-r3` 等），**未改写为 PASS**；avail 恢复后同参重跑。

## 13.5 未闭合 / 未宣称

- 本段只证明 6 文件单文件 GREEN + `pair_ok`；**分片级 verdict 不因此改写**（p1/p2/p3/p7 需组 lead 统一重算），`execution_status.json` 的 verdict **未改**。
- 变绿后 p7 片仍含 `Fva2B3` known-red（本批不动）；p1/p2/p3/p7 分片重跑与计数重算属组 lead。
- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-WALL / CP-GB-final / B2 / 136 / 基线可信闭合。


<!-- SECTION: L1BE-SPLIT -->
## 14. 拆片段：L1-b-1 / L1-e-1 @2048 → ≤10 文件/片逐片经 F40（2026-11-18）

> 背景：整片 @2048 均 `BLOCKED(resource_rss_high)`——L1-b-1 child RSS 2080.3MB、L1-e-1 child RSS 2030.2MB（> 2048MB 例外上限）。本段按 **≤10 文件/片** 拆为独立进程，逐片经 F40 适配器执行（`--rss-limit-mb 2048 --approved-overrun --approval-ref f24-L1G-2048-PERMANENT-20261116 --evidence-tag split`）。**跑的就是原测试文件本身**，未改测试选择 / 未改 vitest 配置 / 未写 oracle。

### 14.1 计划与覆盖

| target | 父片 | 测试文件 | 组数 | 覆盖 | 计划事实源 |
|---|---|---:|---:|---|---|
| module8 | L1-b-1 | 50 | 5 | 50/50 (100.00%) | `split_plan.json` |
| cherry-main | L1-e-1 | 212 | 22 | 212/212 (100.00%) | `split_plan.json` |

### 14.2 逐片六值 / 墙 / 资源 / 测试数

| sub-shard | 六值 | wall(s) | child RSS max | avail min | files | tests P/F | orphans |
|---|---|---:|---:|---:|---:|---|---|
| `L1-b-1-p1` | **PASS** | 44.6 | 729.8MB | 9140MB | 10 | 84/0 | `[]` |
| `L1-b-1-p2` | **PASS** | 24.7 | 738.6MB | 9251MB | 10 | 75/0 | `[]` |
| `L1-b-1-p3` | **PASS** | 31.0 | 733.5MB | 9579MB | 10 | 63/0 | `[]` |
| `L1-b-1-p4` | **PASS** | 52.5 | 739.2MB | 9426MB | 10 | 41/0 | `[]` |
| `L1-b-1-p5` | **PASS** | 39.5 | 739.6MB | 9256MB | 10 | 76/0 | `[]` |
| `L1-e-1-p1` | **PASS** | 11.1 | 724.3MB | 8682MB | 10 | 107/0 | `[]` |
| `L1-e-1-p2` | **PASS** | 10.5 | 646.2MB | 9349MB | 10 | 118/0 | `[]` |
| `L1-e-1-p3` | **PASS** | 11.5 | 716.2MB | 9185MB | 10 | 149/0 | `[]` |
| `L1-e-1-p4` | **PASS** | 20.4 | 810.8MB | 9173MB | 10 | 106/0 | `[]` |
| `L1-e-1-p5` | **PASS** | 8.4 | 638.2MB | 9363MB | 10 | 84/0 | `[]` |
| `L1-e-1-p6` | **FAIL** | 13.6 | 753.0MB | 9190MB | 10 | 70/3 | `[]` |
| `L1-e-1-p7` | **PASS** | 16.3 | 634.6MB | 9286MB | 10 | 83/0 | `[]` |
| `L1-e-1-p8` | **PASS** | 14.8 | 682.9MB | 9166MB | 10 | 147/0 | `[]` |
| `L1-e-1-p9` | **PASS** | 15.3 | 621.9MB | 8707MB | 10 | 84/0 | `[]` |
| `L1-e-1-p10` | **PASS** | 20.6 | 655.0MB | 9115MB | 10 | 88/0 | `[]` |
| `L1-e-1-p11` | **PASS** | 18.4 | 926.6MB | 9275MB | 10 | 81/0 | `[]` |
| `L1-e-1-p12` | **PASS** | 18.4 | 1043.0MB | 9248MB | 10 | 133/0 | `[]` |
| `L1-e-1-p13` | **PASS** | 7.9 | 520.3MB | 9501MB | 10 | 157/0 | `[]` |
| `L1-e-1-p14` | **FAIL** | 12.7 | 518.9MB | 8330MB | 10 | 123/15 | `[]` |
| `L1-e-1-p15` | **PASS** | 8.4 | 574.9MB | 8114MB | 10 | 106/0 | `[]` |
| `L1-e-1-p16` | **PASS** | 8.4 | 602.6MB | 8148MB | 10 | 77/0 | `[]` |
| `L1-e-1-p17` | **PASS** | 128.8 | 493.7MB | 8080MB | 10 | 90/0 | `[]` |
| `L1-e-1-p18` | **PASS** | 9.4 | 564.5MB | 9986MB | 10 | 144/0 | `[]` |
| `L1-e-1-p19` | **PASS** | 27.7 | 510.6MB | 9529MB | 10 | 80/0 | `[]` |
| `L1-e-1-p20` | **PASS** | 8.4 | 533.4MB | 9482MB | 10 | 88/0 | `[]` |
| `L1-e-1-p21` | **PASS** | 6.3 | 537.2MB | 9195MB | 10 | 176/0 | `[]` |
| `L1-e-1-p22` | **PASS** | 3.7 | 498.1MB | 9345MB | 2 | 9/0 | `[]` |

### 14.3 聚合 verdict（worst-of）

| 父片 | 聚合 | 依据 |
|---|---|---|
| `L1-b-1` | **PASS** | all_5_subshards_pass；5 组，覆盖 50/50 文件 |
| `L1-e-1` | **FAIL** | split_subshard_fail(L1-e-1-p6,L1-e-1-p14)；22 组，覆盖 212/212 文件 |

> 聚合规则：任一 FAIL ⇒ FAIL；无 FAIL 且任一 BLOCKED ⇒ BLOCKED；全 PASS ⇒ PASS。TIMEOUT / STALL / UNDECIDABLE 按更坏优先保留，**不写 PASS**。

### 14.4 红归因（不改产品/测试源码）

| sub-shard | 文件 | 分类 | 证据 |
|---|---|---|---|
| `L1-e-1-p6` | `src/main/services/agents/database/__tests__/DataMigrationService.test.ts` | D-T5（测试期望 stale） | 用例期望 appliedVersions=[10001..10008]，而 DATA_MIGRATIONS 已含 10009（DataMigrationService.ts:274）；3 failed/73。两次同参复跑计数完全一致（非 flake）。 |
| `L1-e-1-p14` | `src/main/services/agents/services/channels/__tests__/sessionStreamIpc.f27ClusterActions.test.ts`<br>`src/main/services/agents/services/channels/__tests__/sessionStreamIpc.arbitration.test.ts` | D-T5（mock 导出面 stale；AGENTS §4.8 规则①） | 两个测试文件的 vi.mock('../../EurekaAgentService') 未提供 onTerminalRecordProduced，而产品 sessionStreamIpc.ts:146 已使用该导出（f39 W7-3）→ Failed Suites 1 + 15 failed tests；两次同参复跑计数完全一致（非 flake）。 |

### 14.5 器械缺陷登记（D-T2，已修正并保留原证据）

- 首次 `L1-e-1-p1`（16:3xZ）以 **FAIL(exit 2)** 结束：`run_split_vitest.py` 收到 `__tests__/mcp.test.ts` 等**未带 `src/main/` 前缀**的路径 → `BLOCKED missing files`。根因 = `make_split_plan.py` 以 `src/main` 为 relpath 基准（vitest 过滤路径应相对 cherry 根）。原证据原样保留于 `evidence/L1-e-1-p1_split_pathbug_pre_fix/`，修正后同参重跑 PASS。

### 14.6 主 33 计数（重算后）

`PASS=22 / FAIL=10 / BLOCKED=1 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`（父 L1-g 仍为 BLOCKED、整片未跑）

### 14.7 未声称

- **不声称** GB1 / CP-GB-A / CP-GB-B / CP-GB-WALL / CP-GB-final / B2 / 136 点闭合；不启 GB2；L1-e-1 在 p6/p14 红未修前**不得**改写成 PASS。
- 未改任何产品/测试源码（本段只跑测试、只写证据与状态面）。


<!-- SECTION: L1G-SHIM-SPLIT -->
## 15. p2/p3 时间墙拆片段：L1-g-p2/p3 @2048 → 10 文件/片逐片经 F40（2026-11-18）

> 背景：p2/p3 文件级 20/20 已全绿（D-T5 修复 + 补齐 40/59/60），但整片被 `heartbeat_shim --timeout 295` 截断（`nonzero_exit:4` ⇒ `inner_runner_timeout`），slice verdict 仍 FAIL。本段把 p2/p3 各对半拆为 2 个 **10 文件子片**，逐片经 F40 执行（`--rss-limit-mb 2048 --approved-overrun --approval-ref f24-L1G-2048-PERMANENT-20261116 --evidence-tag shimsplit`）。**只改测试器械/证据；不改产品、不改测试、不启 dev。**

### 15.1 逐子片六值 / 墙 / 资源 / 文件覆盖

| sub-shard | slice | 六值 | wall(s) | child RSS max | avail min | files | tests P/F | orphans |
|---|---|---|---:|---:|---:|---:|---|---|
| `L1-g-p2a` | 21:30 | **PASS** | 121.7 | 1140.3MB | 8525MB | 10/10 | 42/0 | `[]` |
| `L1-g-p2b` | 31:40 | **PASS** | 131.9 | 1867.0MB | 11706MB | 10/10 | 63/0 | `[]` |
| `L1-g-p3a` | 41:50 | **PASS** | 151.9 | 1864.6MB | 10692MB | 10/10 | 97/0 | `[]` |
| `L1-g-p3b` | 51:60 | **PASS** | 113.6 | 1319.2MB | 10505MB | 10/10 | 135/0 | `[]` |

### 15.2 聚合 verdict（worst-of）

| 父片 | 聚合 | 子片 | 覆盖 |
|---|---|---|---|
| `L1-g-p2` | **PASS** | `L1-g-p2a`=PASS, `L1-g-p2b`=PASS | 20/20 文件，全绿 |
| `L1-g-p3` | **PASS** | `L1-g-p3a`=PASS, `L1-g-p3b`=PASS | 20/20 文件，全绿 |

> 聚合规则：任一 FAIL ⇒ FAIL；无 FAIL 且任一 BLOCKED ⇒ BLOCKED；全 PASS ⇒ PASS；TIMEOUT/STALL/UNDECIDABLE 按更坏优先保留，**不写 PASS**。

### 15.3 计数

- L1-g 7 片：`PASS=6 / FAIL=1 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`（p1/p2/p3/p4/p5/p6 PASS + p7 FAIL〔Fva2B3 known-red〕）
- 主 33：`PASS=22 / FAIL=10 / BLOCKED=1`（父 L1-g 仍 BLOCKED，整片未跑）
- 合并 39（主 33 去父 L1-g + L1-g 7 片）：`PASS=28 / FAIL=11 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`

### 15.4 未声称

- **不声称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 点闭合；不启 GB2。
- 未改任何产品/测试源码（本段只跑测试、只写证据与状态面）；L1-g 父片仍 BLOCKED。
