# W6 P2 真实产品链路验证报告

> 支线：`f37-b7-reconcile-overhaul` · 工作组：W6 · 阶段：**P2（真实链路，只读/临时副本）**
> 时间：2026-10-29（本机） · 证据根：`test_reports/f37/w6/**`
> 纪律：未启 dev / 未碰 4096 / 8770 / baseline；未改产品代码、`public/`、`.anchors`、f37 四锚；
> 所有产品调用都在 temp 副本上执行；每脚本 deadline ≤5 min、无可见窗。
> **本报告不宣称 B7 闭合、不宣称通道 A 全绿**：43 条中 **40 绿 / 1 红 / 2 未执行**。
> 复跑更新（2026-10-29，W3 完整性门落地后）：A-L5-02 **红→绿**；A-L10-03 **仅装置就绪→绿（哈希+mtime 窗口）**；
> A-L0-04 仍红（**实现已落地 / 契约未提交**）；A-L4-03 / A-L8-03 留 W7。

## 1. 执行清单（全部实际执行）

| # | 用例 | 命令 | 结果 |
|---|---|---|---|
| 1 | 真实单趟/第二趟 | `python test_reports/f37/w6/live_once/run_real_once.py` | 绿 |
| 2 | 真实差分 10k（真实账本+真实锚点） | `.../diff/run_diff_real.py --case 10k_real` | 绿 |
| 3 | 真实差分 100k（support-rich 合成） | `.../diff/run_diff_real.py --case 100k` | 绿 |
| 4 | 真实差分 1M | `.../diff/run_diff_real.py --case 1m` | 绿 |
| 5 | 性能 | `.../perf/run_perf_real.py` | 绿 |
| 6 | 崩溃 6 点 | `.../crash/run_crash_real.py` | 6/6 绿 |
| 7 | 故障 8 类 + 端到端 | `.../fault/run_fault_real.py` | 8/8 绿 + **1 红**（`bit_flip-e2e`） |
| 8 | 并发 3 案 | `.../concurrency/run_conc_real.py` | 3/3 绿 |
| 9 | 回归 | `.../regression/run_regression_real.py` | **899 passed / 0 failed / 0 error** |
| 10 | 稳态/幂等/重建/热路径 | `.../live_once/run_stability.py` | 绿 |
| 11 | 历史 span 只读构建 | `.../live_once/run_history_spans.py` | 绿（12 open / 6,486 行） |
| 12 | 解除事件 | `.../live_once/run_closure_event.py` | 绿 |
| 13 | L0 契约 | `.../contract/run_contract_real.py` | 绿 + **1 红**（`ch1-stub`） |
| 14 | 汇总 | `.../redgreen/check_redgreen.py` | 59 条证据形状全通过 |
| 15 | **复跑：故障端到端** | `.../fault/run_fault_real.py`（W3 完整性门后） | **9/9 绿**（`bit_flip-e2e` 红→绿） |
| 16 | **复跑：契约 + 写面** | `.../contract/run_contract_real.py`、`run_write_surface.py` | 契约绿；CH-1 红（实现已落地/契约未提交）；写面绿（哈希+mtime） |
| 17 | **复跑：定向测试** | `pytest .../test_b7_worker.py .../test_b7_bridge_integration.py -q` | **33 passed**（17.4 s） |

## 2. 真实数据单趟 / 第二趟（P2-①）

- 运行时快照：真实账本 **10,123 行 / 5,047,579 B**（`sha256 e0a2315…`；live 在批次期间仍在增长：
  10,107 → 10,119 → 10,123，故以快照为准）。
- 首趟：outbox **12**；`wall 1115 ms`、进程内 `durMs 328`；gauge
  `persistent=12 / supported=0 / unverified=12 / noClaim=74 / contradicted=0 / anchorCount=86`。
- 第二趟：outbox **12**；`delta=0`；`trip.emitted=0`；`wall 770 ms`、`durMs 153`；gauge 同上。
- 发射项全部为 `UNVERIFIED`；74 条 `NO_CLAIM` **零发射**。
- 账本副本指纹前后一致（worker 只读）；真实账本**既有字节前缀**未被改（允许 live 追加）；
  真实 `.anchors` 87 个文件既有内容未被改；无残留 `shard.lock`。
- 行为探针：把 1 个 `NO_CLAIM` 锚点改为「未闭合」→ 下一趟 **恰好 +1** 条开放证据（13）。

> **关键事实**：真实账本 **0 条**「【锚点域】+ 肯定裁决」事件 ⇒ 86 个锚点的 9-bit 证据掩码**全为 0**。
> 因此 12 条 = `UNVERIFIED`、74 条 = `NO_CLAIM` 是**数据事实**，不是判定缺陷；四值上半部
> （SUPPORTED / CONTRADICTED）只能由 support-rich 合成语料覆盖。

## 3. 真实差分（P2-②）

| 规模 | 数据 | 组数 | fold vs 全量 replay | W4 vs 独立 oracle | 四值分布 |
|---|---|---|---|---|---|
| 10k_real | 真实账本副本 + 真实 86 锚点 | 50（随机整行前缀） | 0 差异 | 0 差异 | UNVERIFIED 26 / NO_CLAIM 24（mask 全 0） |
| 100k | support-rich 合成 | 50（12 前缀 + 38 全量） | 0 差异 | 0 差异 | SUPPORTED 5 / CONTRADICTED 13 / UNVERIFIED 15 / NO_CLAIM 17 |
| 1M | support-rich 合成 | **5**（偏差已登记） | 0 差异 | 0 差异 | SUPPORTED 1 / UNVERIFIED 2 / NO_CLAIM 2 |

- 比对字段：`last_seq / support_mask / event_count`（fold vs replay）+
  W4 五字段 + `evidence_state / reason_code`（vs 独立 oracle，未调用 `assess_evidence`）。
- **1M 偏差**：50 组会超 5 min 硬上限（每组 1M 冷建 + 全量重扫 ≈ 17 s），故 5 组；
  且 **未使用 `full_replay`**：其 `list(iter_ledger_records())` 会物化 100 万条记录，
  首轮尝试已触发 `avail=6084MB < 6144MB` 资源护栏（已停手，见 §10-1）。
  替换为 harness **流式 oracle**（单遍、O(1) 内存、位规则独立实现）。
- 红先证：① 丢 support bit → W4 结论翻转被判据抓住；② 改 1 字节
  （`permission_` → `qermission_`，JSON 仍合法）→ mask 必须丢位；已对 100k 执行。

## 4. 性能（P2-③；负载敏感，本机当次）

| 指标 | 10k | 100k | 1M | 目标 | 结论 |
|---|---|---|---|---|---|
| 冷建（min of 2–3） | **0.115 s** | **1.037 s**（样本 1.44/1.04/1.06） | **8.725 s**（样本 10.60/8.72） | 0.09 / 0.85 / 8.4 s ±50% | 达标（10k +28%，100k +22%，1M +4%） |
| `replay_fold` p50/p95/p99 | 0.012 / **0.052** / 0.094 ms | 0.015 / **0.018** / 0.059 | 0.013 / **0.078** / 0.090 | p95 < 50 / 150 / 300 ms | 达标（余量 >900×） |
| worker 单趟（进程内） | **0.274 s** | — | — | < 2 s | 达标 |
| 100 submit → 趟数 | **2**（coalesced 98） | — | — | ≤ 2 趟 | 达标 |
| 0 客户端 worker CPU | **0.0%**（样本 0.0 / 0.4，各 6 s） | — | — | < 1% | 达标 |
| 1M 冷建 RSS | — | — | **53 MB** | < 500 MB | 达标 |

- 真实账本 10k 冷建（观测口径，非目标）：0.135–0.229 s（959 个 ref + 5.05 MB，负载敏感）。
- 机器背景：批次期间可用内存 7.3–10.1 GB，另有游戏/两个 opencode 实例在跑，故做了 min-of-N 复跑。

## 5. 崩溃 / 故障 / 并发（P2-④）

**崩溃（真实 worker 进程强杀 / 侧车损坏，6/6 绿）**

| 点 | 观测 | 结果 |
|---|---|---|
| kill_before_trip | 启动后 0.4 s 强杀（未处理 tick），恢复趟仍出 12 条 | 绿 |
| kill_during_evaluate | test hook 加长求值到 1.5 s，0.9 s 强杀，恢复后 12 条不重复 | 绿 |
| stale_shard_lock | 死 PID（999999）遗留锁，worker 接管并完成 | 绿 |
| db_truncated | `readmodel.sqlite` 截到 1/3，重建后仍 12 条 | 绿 |
| outbox_partial_line | outbox 尾部半行，恢复后 12 条合法行、无重复 | 绿 |
| same_generation_idle | 同 generation 重跑：**多记 1 条 trip，但 outbox 不增长** | 绿（见 §10-3） |

**故障（8/8 绿 + 1 红）**

| 故障 | 结果 |
|---|---|
| 撕裂尾 | 水位只到 `committed_bytes < file_size`、fold 正常 | 绿 |
| 位翻转 | W1 manifest 段哈希检出（`ok=False` + 错误明细） | 绿 |
| **位翻转端到端（复跑后）** | 账本改 1 字节（JSON 合法）→ manifest `ok=False` → worker `integrity=failed`（`tail_sha_mismatch`）、**outbox 0**、result 空快照（supported=0）；对照：完整侧车 `integrity=ok`、outbox 12 | **绿（原红，见 §10-2）** |
| schema 漂移 | 非法枚举行不改变 supported/contradicted | 绿 |
| 坏行（非 JSON） | fail-closed（抛错或跳过，不贡献证据） | 绿 |
| 锚点半写 | `unstable` 命中、无 payload、对账范围 86→85 | 绿 |
| DB 损坏 | `recovered=True` + 重建，outbox 不重复 | 绿 |
| 账本替换 | 身份不符 → 水位重建到新账本行数 | 绿 |
| 时钟回拨 | 水位按字节（= 文件大小），last_seq 单调 | 绿 |

**并发（3/3 绿）**

| 案 | 观测 | 结果 |
|---|---|---|
| 双 worker | 抢同一分片锁：**1 个 rc=0、1 个 rc=4（EXIT_SHARD）**，无孤儿 | 绿 |
| 读中写 | worker 运行中追加 300 行：不崩溃、`committed_bytes` 落在行边界、新 tick 收敛到最后完整行、outbox 12 无重复 | 绿 |
| outbox 溢出 | `BACKLOG_LIMIT=0` → `state=degraded`，仍 12 条完整键 | 绿 |

## 6. 回归（P2-⑤）

| 片 | 命令 | 结果 |
|---|---|---|
| U1 | `pytest modules/模块1_治理事件日志/test_u1*.py -q` | 39 passed |
| U2 + W4 | `pytest modules/模块2_状态投影引擎 -q` | 222 passed |
| W2 + W3A | `pytest .../test_b7_readmodel.py test_b7_protocol.py test_b7_worker.py -q` | 83 passed |
| 桥 | `pytest modules/模块0_核适配层 -k u0_ -q` | 555 passed + 40 subtests |

**合计 899 passed / 0 failed / 0 error**（合计墙钟 ≈182 s，单片均 ≤5 min）。
产品文件 sha256 前后一致（W6 本批零产品写面）⇒ 不存在「本批新增失败」；
任何失败都会被逐条列在 `regression_real.json` 的 `metrics.failures`（本次为空）。

## 7. 附加用例（P2 覆盖补齐）

| 用例 | 观测 | 结果 |
|---|---|---|
| A-L1-03 basis 稳定 | 只改锚点 mtime（内容不变）→ basis 全一致、append=0 | 绿 |
| A-L7-04 12 条 gauge 持久 | 两趟 gauge 逐字段一致、账本不反复增长 | 绿 |
| A-L7-02 / A-L2-03 删 DB 重建 | 86 ref 的结论 + basis 身份逐字段一致、未新增注记 | 绿 |
| A-L9-02 热路径不扫账本 | 把账本改名后 `replay_fold` 仍返回同 mask | 绿 |
| A-L7-03 历史 span | **12 个 open 区间 / count_ledger 合计 6,486 行**；账本零改写 | 绿 |
| A-L3-04 解除事件 | 12 → 13（+1 开放）→ 14（+1 解除，decision=`B7 依据解除`），span `open=0`，gauge 回到 12/74 | 绿 |
| A-L0-01/02/03/05 契约 | 8 字段双通过/6 类非法双拒绝；manifest 守恒 + 改 1 字节检出；status 协议块字段齐全；SQLite 表/WAL/未知 major 拒绝 | 绿 |

## 8. 通道 A 矩阵（43 条，复跑后）

**绿 40 条**：A-L0-01/02/03/05、A-L1-01/02/03/04、A-L2-01/02/03、A-L3-01/02/03/04、
A-L4-01/02、A-L5-01/02/03/04/05/06/07/08、A-L6-01/02/03、A-L7-01/02/03/04、
A-L8-01/02/04、A-L9-01/02、A-L10-01/02/03。

### 8.1 A-L5-02：红 → 绿（W3 完整性门）

| 项 | 内容 |
|---|---|
| 修复点 | `b7_worker._integrity_gate(ledger)`：侧车存在且校验失败 → `integrity=failed`，**fail-closed**（不发射、result 空快照）；侧车缺失 → `off`（允许对账，但不声称「有证据一致」）；缓存键 = (ledger size/mtime_ns, manifest size/mtime_ns) |
| 复跑证据 | `fault/evidence/real_bit_flip_e2e.json`（`status=绿`） |
| 实测 | 篡改 1 字节（JSON 合法，`permission_`→`qermission_`）→ manifest `ok=False` → worker `integrity=failed`、`error=integrity_failed: tail_sha_mismatch`、**outbox 0**、gauge `supportedCount=0`；对照（完整侧车）`integrity=ok`、outbox **12** |
| 红先证 | 反向断言「篡改后 integrity=ok」「篡改后 outbox>0」均失败（`red_ok=true`）——门未接时会红 |

### 8.2 A-L0-04：仍红（实现已落地 / 契约未提交）

| 项 | 内容 |
|---|---|
| 实现面 | **已落地**：`U1.replay_fold` / `U1.watermark` 均可调用（`impl_landed=true`）；`ReadModel.replay_fold/watermark` 亦在 |
| 契约面 | **未提交**：`public/interface_stub/U1_governance_ledger.pyi` 仍 `@version 1.0.0`，无 `replay_fold` / `watermark`（`contract_landed=false`） |
| 结论 | A-L0-04 判的是**存根签名**，故**不转绿**；待 CH-1 的 s0601 提交后复跑。**不做伪绿。** |
| 证据 | `contract/evidence/ch1_stub.json`（`status=红`，红先证成立） |

### 8.3 A-L10-03：装置就绪 → 绿（哈希 + mtime 窗口证据）

| 项 | 内容 |
|---|---|
| 批次起点 | `2026-10-29T03:19:15`（`test_reports/f37/w6/` 树内最早产物） |
| `public/**` | 48 个文件；**最新 mtime `2026-10-24T12:28:36`**（早于批次起点）；树摘要已记录 |
| `.anchors/**` | 87 个文件；**最新 mtime `2026-10-21T22:18:47`**（早于批次起点）；树摘要已记录 |
| 前后哈希对 | `public/schema/governance_event_log.schema.json` 与 `public/interface_stub/U1_governance_ledger.pyi` 的 P2 期 sha256 与当前**一致** |
| 限制（如实说明） | 本仓无 VCS 基线；mtime 可被伪造，故只证明「本批窗口内未写入」，不宣称版本级不可否认；两棵树全量 sha256 已存为**结束快照**供后续批次做真前后比对 |
| 证据 | `contract/evidence/write_surface.json`（`status=绿`，反事实「伪造 mtime≥批次起点」必失败） |

### 8.4 未执行 2 条（留 W7）

| 用例 | 原因 |
|---|---|
| A-L4-03 回滚 legacy | 需要桥 / `EUREKA_B7_ENGINE=legacy` 运行面 → W7 单窗口（本批不启桥） |
| A-L8-03 桥 healthz p99 | 需要桥在 worker 满载下采样 → W7 单窗口 |

## 9. 红先证汇总（缺口即缺口）

- **每个已执行用例都带 `red_first`（两跑制）**，形式二选一：
  ① 反事实断言（故意断言错的期望）；② 对**结果/产物副本定点篡改**后跑同一判据（更强）。
- 全部 `red_ok=true` 且 `green_ok` 与产品结论一致——**没有一条判据是恒真的**。
- **缺口（明确登记，不以「大部分绿」放行）**：
  1. `A-L0-04`：判据有效、**契约未提交** → 红（不是缺口，是未闭合项）；
  2. `A-L4-03` / `A-L8-03` **无红先证**（未执行）→ **缺口**，W7 之前不得被引用为绿；
  3. 已修复项 `A-L5-02` 的红先证保留（反向断言「integrity=ok」「outbox>0」仍失败），
     证明判据在门接入前后都非恒真。

## 10. 发现与未闭合项（不沉默）

1. **1M `full_replay` 内存不可控**：`list(iter_ledger_records())` 物化 100 万条记录，
   首次 1M 差分尝试触发 `avail=6084MB < 6144MB` 护栏（已停手上报，未继续叠加负载）。
   影响：1M 差分只能用流式 oracle；`full_replay` 在 1M 属**已知边界**（W2 `F9-b` 同类）。
2. **完整性基线已接入输出层**（A-L5-02 **已闭合**）：W3 在 `b7_worker` 增加
   `_integrity_gate`（manifest 缺失 → `off`；校验失败 → `failed` + fail-closed）。复跑实测：
   篡改 1 字节 → `integrity=failed`、`outbox=0`、`supported=0`；正常侧车 → `ok` + 12 条。
   残留边界：`off` 态（未启用/无侧车）允许对账但**不得声称「有证据一致」**——由 W5 展示层
   与文档口径约束，本次未改。
3. **跨进程 generation 不持久**：新 `--once` 进程的 `last_generation` 从 0 起 ⇒ 同
   generation 会**多跑一趟**（观测：trip 1→2）。outbox 因 basis 幂等不增长（判据已钉这一点），
   但 CPU 成本略增；建议把 `last_generation` 落到侧车。
4. **CH-1 实现已落地、契约未提交**（A-L0-04 仍红）：`U1.replay_fold` / `U1.watermark`
   已可调用，但 `public/interface_stub/U1_governance_ledger.pyi` 仍是 `@version 1.0.0` 且无这两个
   签名 → **s0601 待提交**。契约面绿之前不得把 A-L0-04 记绿（本批复跑维持红）。
5. **真实数据无证据位**：真实账本 0 条【锚点域】肯定裁决 ⇒ `supported=0` 是数据事实；
   四值上半部仅由合成语料覆盖。若要真实覆盖 SUPPORTED，需要真实治理动作产生锚点域裁决。
6. **性能数字负载敏感**：100k 冷建样本 1.44/1.04/1.06 s、1M 10.60/8.72 s，波动接近 ±50% 边界；
   1M 差分 5 组（非 50 组）——均为已登记偏差，不得外推为稳定指标。
7. **未闭合的 3 条通道 A 用例**：A-L0-04（红，契约未提交）、A-L4-03 / A-L8-03（未执行，留 W7）。
   A-L10-03 已由「仅装置就绪」升级为**有哈希证据**（见 §8.3），限制已写明。

## 11. 边界声明

- 本报告**不宣称** B7 闭合、通道 A 全绿、C-f37-8 达成、R9 任何结论。
- 所有产品调用均在 temp 副本；真实账本 / `.anchors` 只做读取与前后指纹比对。
- 未启 dev / 共享桥 / baseline；未改产品代码 / `public/` / `.anchors` / f37 四锚。
- 单次脚本均 ≤5 min（最长 182 s，回归四片），全部带 deadline；无有界循环外溢；
  1M 相关执行均在 `ResourceGuard`（RSS 1 GB / avail 6144 MB）内，一次触发即停。
