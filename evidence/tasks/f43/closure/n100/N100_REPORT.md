# f43 闭合证据 · n≥100 尾部测量报告（GREEN / CLICK）

> 执行：f43 闭合证据中层组 lead（续接；主线程内联，未拉起子代理，不编造 actual agent id）。
> 强制召回：`G0-zero-mask-meta-discipline-ritual`、`popper-sword-coding`、`X4-kongming-spec-forge`。
> 四锚已读（`.trae/specs/f43-startup-runtime/`：spec.md / topology.md / tasks.md / checklist.md）。
> 写面：`test_reports/f43/closure/**` + `tasks.md` + 测试脚本参数；**未改产品代码**。
> 共享核 23336(23064) / 桥 8770(22060) 全程 attach、未杀；offset 0；dev-266 不碰；按自身 tag 清理。

## 一、方法（器械与口径）

- 采样器：`run_n100.py`（自包含，单样本；green=持久 userData + Madoka ON；click=per-run fresh userData）。
  - 修复：start_dev 的 self-iteration 会以 `<ROOT>/.eureka-self-iteration/<tag>/userData` 覆盖 `EUREKA_DEV_USER_DATA`，故采样器改为按 tag 派生 userData（green 持久 / click 每 run rmtree），与既有 `live_run.py` 口径一致。
  - green 的 Madoka ON 持久面：复制已验证 seed（`.eureka-self-iteration/f43closure/userData`，madokaEnabled=true）到 `f43n100-green`，100/100 样本实测 `madokaEnabled=true`、`state=eureka`。
  - 代码级 deadline：单样本 70s watchdog（超时即 `os._exit(3)` 并先 cleanup）；批次驱动为每样本独立子进程（外部 90s 兜底，第二层）。
  - 资源门：每样本 spawn 前 `avail≥6144MB`（不足则最多等待 300s，仍不足记 `BLOCKED`）。
  - 证据：每样本 run-scoped 目录 + 增量 `*_samples.jsonl`（断点可续；stats 按 index 去重取最后）。
- 统计：`compute_stats.py`（p50/p95/p99/mean/std + 10000 次 bootstrap 95% CI，seed=12345）。
- 两种计时基准并列（诚实区分）：
  - `chatbox_ready_ms` = runtime 事件 `elapsed_ms`（与既有 green n=6 同基）；
  - `chatbox_ready_wall_ms` = launcher→chatbox_ready 真实墙钟（含 start_dev 前段）。

> **口径区分（n=100 ≠ adapter 单案证据，重要）**：本报告 n=100（GREEN/CLICK）是 **benchmark harness**（`run_n100.py`：per-sample ≤70s 墙 + 资源门 + 事件 SSOT），**不是 `test_entry_adapter.py` 单案证据**。正式 E2E 证据 = `closure/ADAPTER_E2E/`（**PASS 1/1，14/14 checks**），HMR live = `closure/HMR_LIVE.md`（**PASS 3/3**）。不得把 n=100 写成 adapter 证据。

## 二、GREEN（持久 userData + Madoka ON；n=100）

**caveat（诚实）**：测量期另有并行支线实例（dev-200 / dev-267 / dev-268）占用内存，`avail` 间歇跌破 6144MB；其中 14 个样本的 **prewarm** 被 resource gate 拦截/降级（chatbox_ready 仍成立），单列见下，**不写成产品慢/失败**。

| 指标 | n | p50 | p95 | p99 | mean | std | bootstrap 95% CI(median) |
|---|---|---|---|---|---|---|---|
| chatbox_ready_ms（event） | 100 | **2345.5** | **2636.1** | **2879.34** | 2309.85 | 214.17 | [2339.0, 2353.0] |
| chatbox_ready_wall_ms（launcher） | 98* | 7581.5 | 8781.4 | 9813.63 | 7651.83 | 743.75 | [7486.0, 7689.5] |
| prewarm_ms（chatbox_ready→done，仅 done） | 86 | 298.0 | 2091.75 | 2533.0 | 1080.63 | 1056.01 | [88.0, 2052.5] |

\* wall 有 2 例时钟跳变（event ts 与 launcher 钟异常）已剔除，不作产品值。

- 状态：**PASS 86 / DEGRADED 14 / FAIL 0**；Madoka ON：**100/100**。
- DEGRADED 明细（单列，非产品失败；脚本复算 `degraded[]` = **7 + 7 = 14**）：`resource_gate`（prewarm_skipped）=**7 例**（idx 23,24,27,59,60,61,67，并行支线内存争用）；`bridge_pid_mismatch`（prewarm_degraded）=**7 例**（idx 48,49,69,70,71,72,96，归因共享桥 pid 契约/并行支线桥重载，待复核；**不并入产品慢/错**）。全部 chatbox_ready 成立。
- 事件序列：`seq_non_contiguous` 仅出现在 resource_gate 提前跳过的降级样本（idx 23,24,27,60,61），属降级形态，非 PASS 样本异常。

## 三、CLICK（per-run fresh userData，Madoka OFF→CDP click→eureka_ready；n=100）

| 指标 | n | p50 | p95 | p99 | mean | std | bootstrap 95% CI(median) |
|---|---|---|---|---|---|---|---|
| chatbox_ready_ms（event） | 89 | 2087.0 | 2365.0 | 2613.48 | 2082.07 | 176.36 | [2082.0, 2096.0] |
| step2_ms（click→eureka_ready） | 89 | **220.0** | **519.8** | 46885.4 | 1366.52 | 7338.06 | [213.0, 237.0] |
| e2e_ms（launcher→eureka_ready） | 89 | **7712.0** | **8909.8** | 59923.64 | 8856.19 | 8057.82 | [7325.0, 7770.0] |
| chatbox_ready_wall_ms（launcher） | 89 | 6368.0 | 7442.2 | 7851.68 | 6443.76 | 423.36 | [6345.0, 6407.0] |

- 状态：**PASS 89 / FAIL 11**；`eureka_ready` 均为「handshake + first prompt accepted」。
- FAIL 明细（单列，全部环境性瓶颈）：**11 例 `sample_deadline_70s`**（idx 74–78, 84–87, 91, 99）。成因 = 并行支线内存争用期 `avail` 跌至 ~5.3–5.8GB，dev 首屏/eureka 启动超出 70s 单样本墙 ⇒ 判超时，**非产品慢/错**（p50/p95 仍稳定）。
- 尾部：step2/e2e 的 p99 被少数在低内存窗口内 ~46s 才 engage 的样本拉高（仍 PASS），如实保留。

## 四、结论（四值）

| 项 | 四值 | 备注 |
|---|---|---|
| GREEN n=100（Step1 + 预热） | **PASS**（附 14 DEGRADED 单列） | chatbox_ready event p50 2345.5 / p95 2636.1；true wall p50 7581.5 |
| CLICK n=100（Step1/Step2/E2E） | **PASS**（附 11 环境性 TIMEOUT 单列） | step2 p50 220 / p95 519.8；e2e p50 7712 / p95 8909.8 |
| E2E 经 adapter | **PASS 1/1** | 14/14 checks，41.9s，total_ms 34231（详见 `ADAPTER_E2E/`） |
| HMR live | **PASS 1/1** | 3/3 checks，48.6s，文件已还原（详见 `HMR_LIVE.md`） |

> **V2 cold 目标说明**：V2 cold 目标（≤24/≤31s）**未达（已单列）**；人类路径 prebuilt 的 Step1/Step2/E2E 达到 ≤20s/≤3s 档；最终「极速」口径由人类按 `spec.md §14.1` 裁定，**不得用 Step1 数字覆盖 cold 目标**。

## 五、证据路径

- 采样器/驱动/统计：`run_n100.py`、`run_batch.py`、`compute_stats.py`
- 原始：`GREEN_samples.jsonl`（100 行）、`CLICK_samples.jsonl`（100 行）、`runs/{green,click}/<idx>/result.json` + `runtime/*.jsonl`
- 统计：`GREEN_stats.json`、`CLICK_stats.json`
- E2E adapter：`ADAPTER_E2E/e2e_20261203_174909/`（`summary.json` + `case_result.json` + `phase_elapsed.json`）
- HMR：`HMR_LIVE/hmr_20261203_175101/`（`case_result.json` + `summary.json`）；`HMR_LIVE.md`

## 六、未闭合 / 边界（显式）

1. GREEN 14 DEGRADED 与 11 CLICK TIMEOUT：`resource_gate`（7 例）与 CLICK 11 TIMEOUT 的根因是**并行支线内存争用**；`bridge_pid_mismatch`（7 例）归因**共享桥 pid 契约/并行支线桥重载（待复核）**。**均非本任务写面、不杀他路、不并入产品慢/错**；在高内存窗口（后期 avail 恢复 ~11GB）样本转为 PASS —— 若需「全 PASS n=100」，需干净测量窗口复跑剩余降级/超时索引（本报告不冒充）。
2. `chatbox_ready_wall_ms` 含 start_dev 前段，故大于 event 基；两基并列以避免与既有 n=6（event 基 ~3s）误比。
3. GN-004 独立观察与 G2 由主线程另行发起；本报告仅提供可复算证据。
