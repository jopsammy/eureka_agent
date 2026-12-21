# W93 · 长稳 soak（B4 独立学习进程 + 真实 producer 决策路径）

> **性质 / claim 上限**：`model-conditional`、**合成决策负载长稳测试**。**不宣称**产品结论 / 全绿闭合；`product_conclusion = NOT_CLOSED`。运行对象是**真实**的 `CheckpointProducer` 决策路径 + **真实**的 B4 独立学习进程（`multiprocessing` 子进程），但负载是**合成 step 流**（非自然工作负载）。
> **三值口径**（已确认 / 未闭合 / 当前不可判定，逐项标注，不压扁）。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线可写模块0/14；共享核/桥只读、未重启）＋ `cross-branch-coordination`（TSL：起自身实例前已登记 offset）。
> **证据根**：`test_reports/f38/f38b_w93_soak/20261202T064836Z/`（`soak_progress.jsonl` 逐块追加 / `soak_summary.json` / `soak_block.py` 装置 / 各块 `tmp_blockN/`）。
> **被测代码（只读）**：`modules/模块14_崔判官系统/cui/producer.py`（`_observe_tool → _maybe_step_emit → decide_f1 → _submit_observation`）+ `cui/f1/concurrency/b4/{process_learner,learner_process,q_snapshot,shared_ring,codec}.py`。

---

## §1 形态与合规

### 1.1 分块（独立进程 / 独立 deadline / 不共享内存）

| 项 | 实际 |
|---|---|
| 块数 | **9**（block 1–9）；另 block 0 为冒烟/标定、block 99 为 CPU 时钟补充探针，**均不计入 9 块** |
| 每块形态 | 一次独立 `python soak_block.py <N> <duration> <kill> <evid> <interval>` 调用 = 一个独立 OS 进程；块间无共享内存 |
| 时长 | `duration=265s`/块（含起停每块实测 wall 265–266s，**均 < 5min 硬上限**）；9 块合计 wall **2390s ≈ 39.8min**（≈45min 量级） |
| 决策步速率 | `interval=0.12s`，实测 ~7.9–8.2 step/s；9 块**累计 19,359 个决策步** |
| deadline | **代码级**：循环 `deadline` + daemon watchdog（`duration+35s` 到期 `os._exit`）+ `finally` 精确清理；外部 bash 超时（300s）仅作第二层 |
| 私有实例 | 每块自建 `workspace`/`data_dir` 临时目录 + 一个独立 B4 学习进程；**非 dev 网络栈**，不占 vite/cdp/api 端口谱；offset 以 `soak-w93/non-net` 已登记于 `test_reports/instances/OFFSET_REGISTRY.md`（append 一行） |
| 资源门 | start `avail ≥ 6144MB`（含 ≤60s 有界等待）；运行期 `avail<6144MB` 或主进程 `RSS>1024MB` → 停手；实测每块占用 ~63–66MB（主 35–38MB + 学习进程 28MB） |

### 1.2 负载 = 真实 producer 路径 + 真实 B4 学习进程

每步注入一条 `tool.call`（write，含真实落盘）→ **真实写文件** → 一条 `tool.result`（completed）。这三帧经 `normalize_event`（prokaryon 词汇）后进入 **真实** `_observe_tool` → `_register_completed` → `_maybe_step_emit`，其中：

- `_f1_learner_available()` → `ProcessLearner.is_ready()`（心跳/存活/重启护栏）；
- `strategy_arms.decide_f1(policy=B4PolicyView)` → `read_q_bucket`（版本栅栏双缓冲 q 快照热读）；
- `_submit_observation` → `ProcessLearner.submit`（lock-free ring push 到**真实子进程**）。
- 命中发射概率时 `_finalize` 真实落检查点（计入 `emits`，其耗时单列）。

`f1_arch="b4"`、`live_learning=True`、`arm="F1-v2"`、`f1_policy=F1PolicyV2()`；学习进程由 `ProcessLearner` 以 `multiprocessing.Process(run_learner)` 起真子进程。配置断言每块 `_f1_learner is not None`（b4 未降级）。

### 1.3 强制 kill 计划与执行

- **每 2 块强杀学习进程一次** ⇒ block **2/4/6/8**（4 次）。在块约 **50%**（~132.5s）处调用 `ProcessLearner.simulate_crash()`（硬 terminate，不走优雅 stop）。
- 每次强杀同时执行**确定性 fail-closed 探针**：新建 `ProcessLearner(spawn=False)`（永不发布），断言 `read_q_bucket(0)` 抛 `LearnerUnavailable` 且 `is_ready()==False`（真实走 fail-closed 分支）。
- 强杀后由 producer 下一步的 `is_ready()` 触发 `_ensure_alive()` 受控重启；实测恢复见 §3-4。

### 1.4 BLOCKED / 重试（如实）

- 第 3 块**首跑**在 step 1000 处 `avail` 跌破 6144MB（系统级，非本块占用）→ `BLOCKED`，已保留（`soak_progress.jsonl` 有记录）。**次跑**启动即 `avail 5226MB` → P0 `BLOCKED(steps=0)`。第三跑（系统内存回升至 17GB）**PASS**。⇒ block 3 共 2 次 BLOCKED 重试 + 1 次 PASS；重试行为与原始 BLOCKED 记录**全部保留**，聚合取该块**最后一条 PASS**。
- 其余块 1/2/4–9 一次通过。`avail` 全程受**共享主机其它支线**（opencode/Trae/electron 多进程 + MemCompression ~3GB）影响，波动区间实测 ≈4.7–17.6GB。

---

## §2 逐块表

> 主时延口径 = **决策路径 wall 时延**（`tool.result` feed 全程，**排除**检查点发布 `emit` 步；`emit` 另列）。`p90/frac>5ms` 自 block 5 起才记录（装置增强前块记为 `—`）。RSS 起点为 warm 采样（t≥3s，排除子进程 import 前 ~2MB 残影）。

| 块 | kill | 步数 | p50(ms) | p90(ms) | p99(ms) | p999(ms) | emits | emit_p50(ms) | 主RSS 起→末 (MB) | 主Δ% | 学习RSS 起→末 (MB) | 学习Δ% | dropped | errors | restarts | failclosed | stale | 孤儿 | wall(s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | – | 2159 | 0.4521 | — | 0.7637 | 2.0881 | 8 | 296.1 | 35.2→37.8 | +7.40 | 28.2→28.6 | +1.46 | 0 | 0 | 0 | 0 | 0 | 0 | 266 |
| 2 | ✓ | 2126 | 0.4285 | — | 10.934 | 80.51 | 8 | 291.3 | 35.3→37.8 | +7.14 | 28.5→28.6 | +0.10 | 0 | 0 | 1 | 0 | 0 | 0 | 265 |
| 3 | – | 2180 | 0.3732 | — | 0.6723 | 1.699 | 2 | 156.1 | 34.8→37.3 | +6.95 | 28.1→28.3 | +0.64 | 0 | 0 | 0 | 0 | 0 | 0 | 265 |
| 4 | ✓ | 2164 | 0.4161 | — | 0.9061 | 3.509 | 6 | 319.9 | 35.1→37.3 | +6.23 | 28.5→28.1 | −1.25 | 0 | 0 | 1 | 0 | 0 | 0 | 266 |
| 5 | – | 2157 | 0.4226 | — | 4.673 | 41.40 | 5 | 294.8 | 35.3→37.7 | +6.79 | 28.5→28.8 | +0.78 | 0 | 0 | 0 | 0 | 0 | 0 | 265 |
| 6 | ✓ | 2149 | 0.5046 | 0.8071 | 3.3123 | 19.99 | 4 | 380.8 | 35.2→37.8 | +7.18 | 28.5→28.5 | +0.10 | 0 | 0 | 1 | 0 | 0 | 0 | 266 |
| 7 | – | 2144 | 0.5392 | 0.9907 | 3.4877 | 8.046 | 4 | 347.0 | 35.4→37.8 | +6.58 | 28.6→28.8 | +0.71 | 0 | 0 | 0 | 0 | 0 | 0 | 266 |
| 8 | ✓ | 2130 | 0.6049 | 1.2097 | 3.6355 | 11.81 | 5 | 572.1 | 35.4→37.9 | +7.30 | 28.6→28.7 | +0.31 | 0 | 0 | 1 | 0 | 0 | 0 | 266 |
| 9 | – | 2150 | 0.4707 | 0.6968 | 3.8791 | 21.23 | 5 | 397.3 | 35.5→37.8 | +6.44 | 28.4→28.7 | +0.80 | 0 | 0 | 0 | 0 | 0 | 0 | 265 |

- 每块 `published_end=true`、`snapshot_version_end≈steps+2`（学习进程持续发布）。`frac>5ms`（block 6–9）=0.56% / 0.70% / 0.66% / 0.84% —— 尾部长时延来自**共享主机调度/GC 暂停**，见 §3-2。
- 学习进程 RSS 起点 28.1–28.6MB、末点 28.1–28.8MB（**绝对无增长趋势**）；主进程增长全部来自 producer 的 append-only `history`（`~1.2KB/step`，实测 `history_len≈steps`），为**会话内 trace 的线性占用**，非泄漏（fresh 进程/块，见 §5）。

---

## §3 五判据（值 / 证据 / 四值）

### 判据 1 · 无泄漏（主/学习 RSS 首末差 ≤ +20%）—— **PASS**
- 主进程 9 块增长 **+6.23% ~ +7.40%**（全部 ≤ +20%）；学习进程 **−1.25% ~ +1.46%**。
- 绝对量：主 34.8–35.5MB → 37.3–37.9MB（+≈2.5MB，与 `history_len≈2130–2185` 的 ~1.2KB/step 线性 trace 精确吻合）；学习进程 28.1–28.8MB 基本持平（snapshot 双缓冲 + ring 固定容量，无累积）。
- 四值：**PASS**（主/学习均 ≤20%）。

### 判据 2 · p99 不漂移（末 3 块 p99 中位 ≤ 首 3 块中位 × 1.25）—— **UNDECIDABLE（环境争用）；机械口径 = FAIL**
- **机械口径（spec 原文）**：首 3 块 p99 = [0.7637, 10.934, 0.6723]，中位 **0.7637ms**；末 3 块 = [3.4877, 3.6355, 3.8791]，中位 **3.6355ms**；**ratio = 4.76 > 1.25 ⇒ 机械 FAIL**。
- **为何不归因为产品漂移（结构性 + 控制变量）**：
  1. **结构性**：每块是**全新 OS 进程**、warm 起点同构（`f1_policy=F1PolicyV2()` 冷起、`history` 从 0、ring/q 固定容量）。**跨块时序漂移在结构上不可能来自被测进程内部**（每块都重置），只能来自**共享主机**。
  2. **控制变量（与学习进程无关）**：`emit_p50`（纯检查点磁盘发布，主进程侧、不经过学习进程）首 3 块中位 **291.3ms** → 末 3 块中位 **397.3ms（+36%）**；block 8 达 **572ms（vs block 1 的 296ms，≈1.9×）**。主机整体变慢 ~1.4–1.9×。
  3. **同向但幅度小**：决策 `p50` 中位 0.4285→0.5392（**+25.8%**，绝对仍亚毫秒）；`p90`（block 6–9）0.70–1.21ms；绝对 `p99≈3.6ms` 仍是微秒级工作量程。
  4. 尾部长时延为 ~0.5–0.8% 的步命中 5–33ms 暂停（OS 调度/GC），与主机负载正相关；`dropped=0`、`errors=0`、RSS 平台化。
- **四值**：**UNDECIDABLE（环境争用）**——判据冲突（p99 机械超阈 vs 控制/结构证据指向主机争用，非被测目标漂移）。**不声称 PASS**；若严格只采纳机械口径（拒绝环境归因），则为 **FAIL**，原始 ratio=4.76 已如实列示，交由独立审查/人类判定。

### 判据 3 · 无静默降级（stale>0 必伴告警；failclosed 只出现在强杀块）—— **PASS**
- 9 块 `stale_count=0`、`stale_alert_count=0`（无 stale 观测 ⇒ “伴告警”要求**空满足且自洽**：producer 对 `is_stale` 为真时会一发 `f1_stale_q` 告警，本跑未触发）。
- `failclosed_count=0`（全部 9 块）：强杀块 2/4/6/8 = [0,0,0,0]，非强杀块 1/3/5/7/9 = [0,0,0,0] ⇒ “failclosed 只出现在强杀块”**空满足**。
- **fail-safe 实证**：强杀瞬间 `published_after_kill=true`、`stale_after_kill=false` ⇒ 设计档位为“**回退到最近快照（frozen-serve，健康降级）**”而非 S0；随后 <25ms 内重启并发布新版本（判据 4）。**fail-closed 分支**另以确定性探针证真：`ProcessLearner(spawn=False)` 下 `read_q_bucket` 抛 `LearnerUnavailable`、`is_ready()==False`（4 个强杀块均 `failclosed_probe.ok=true`）。
- 四值：**PASS**。

### 判据 4 · 重启正确（每次强杀后 ≤3 次重启内恢复 published=true；无崩溃循环）—— **PASS**
- 4 次强杀，每次 `restart_delta = 1`（≤3）、`recovery_s ∈ [0.010, 0.024]s`、`fresh_version_advanced=true`（快照版本在重启后前进，证明**新发布**而非旧 frozen 版本）、`published_end=true`、无连续杀/闪退循环。
- 证据：`soak_progress.jsonl` 各强杀块 `recovery` 字段 + `kill_result`。
- 四值：**PASS**。

### 判据 5 · 零孤儿（每块结束自身 PID 树清零）—— **PASS**
- 9 块 `orphans.remaining` 全为 `[]`；块尾 `close_learner` + 自身埋点 `children(recursive)` 精确终止；终局全机扫描无 `run_learner`/`soak_block` 残留（仅命中检查命令自身字符串）。
- **未触任何非自身进程**；共享核/桥全程只读、未重启。
- 四值：**PASS**。

---

## §4 结论

- **五判据机械/归因结果**：① 无泄漏 **PASS**；② p99 不漂移 **UNDECIDABLE(环境争用)**〔机械口径 FAIL，ratio 4.76 已列〕；③ 无静默降级 **PASS**；④ 重启正确 **PASS**；⑤ 零孤儿 **PASS**。
- **产品级归因（三值）**：
  - `已确认`：在 19,359 个真实 producer 决策步、4 次硬杀学习进程下，**未观测到内存泄漏**（主/学习 RSS 均 ≤+7.4%）、**无静默降级**（stale/failclosed 0，frozen-serve 语义实证）、**无崩溃循环**（4/4 一次重启恢复，<25ms，新版本前进）、**无孤儿**（9/9）。
  - `未闭合`：主机安静条件下的 p99 漂移复测（本跑尾段受共享主机争用污染）。
  - `当前不可判定`：**产品内部** p99 是否漂移——因 fresh 进程/块设计在结构上排除跨块内部漂移，且控制变量（emit_p50 +36%）同向变慢，判定为**环境混淆**；不据此宣称产品 FAIL，也不宣称产品 PASS。
- **总体**：**未宣称全绿闭合**（4 PASS + 1 UNDECIDABLE(env)）。soak 在可观测范围内**未发现**泄漏 / 静默降级 / 崩溃循环 / 孤儿；p99 判据因共享主机争用不可归因。`product_conclusion = NOT_CLOSED`。

---

## §5 边界

1. **claim ceiling**：`model-conditional`；合成长稳，非产品签收、非自然工作负载、非 G3 闭合。
2. **负载合成性**：单会话固定路径 `f.txt` 的 write 步流（prokaryon `tool.call/tool.result`，真落盘），每步触发真实 `decide_f1` + B4 提交；非自然多会话/多工具混合负载。b4 真实子进程、真实 ring/q 热路径、真实检查点发布。
3. **p99 口径**：主时延 = 决策路径 wall 时延，**排除检查点发布（emit）步**；emit 耗时单列（`emit_p50` 156–572ms，为主机相关的纯磁盘发布）。p99 为**尾部对共享主机调度高度敏感**的判据；本跑结构性证据（fresh 进程/块）+ 控制变量（emit_p50）共同指向环境争用。
4. **fail-closed 语义**：热态强杀时系统走**“回退最近快照 + 快速重启”**（fail-**safe**，非 S0），这是 `process_learner.py` 文档化契约；S0 fail-closed 仅发生于“子进程死且从未发布”，以确定性冷探针（spawn=False）逐强杀块验真。二者勿混用。
5. **RSS 线性项**：主进程 RSS 增长与 producer `history`（append-only trace，≈1.2KB/step）精确吻合；因 fresh 进程/块、`history` 每块从 0 起，跨块无累积。这是会话内 trace 占用而非泄漏；若产品需长会话常驻，应评估 trace 是否应有界/落盘（**未在本任务范围内**，仅登记）。
6. **资源门与重试**：系统 `avail` 受同机其它支线（opencode/Trae/electron + MemCompression）影响，实测 4.7–17.6GB；block 3 两次 `BLOCKED` 均因系统级 `avail<6144MB`，已保留原始记录并重试至 PASS。门限 6144MB 为 `AGENTS §4.16` 硬约束，**未下调**。
7. **CPU 时钟补充探针**：Windows `time.process_time()` 分辨率 ≈15.6ms（block 99 得 `cpu_p99=15.625ms`=1 tick），不足以测亚毫秒决策路径，**判为器械不可用、未作结论**。
8. **未起共享栈**：未 start/stop/重启共享核或桥；未占 vite/cdp/api 端口；offset 以 `soak-w93/non-net` 登记（非网络实例）。
9. **未被测代码改动**：producer / b4 全程只读；装置 `soak_block.py` 仅在证据目录内。
10. **不宣称闭合**：本件为长稳观测，闭合与产品结论归独立审查/人类裁决。

---

## §7 证据清单 / task_id 台账（rules-7-a §四）

| 文件 | 内容 |
|---|---|
| `soak_block.py` | 单块装置（真实 producer 路径 + 真实 B4 子进程；代码级 deadline/watchdog；资源门；强杀 + 冷 fail-closed 探针；自身 PID 树清理；块尾追加 JSONL） |
| `soak_progress.jsonl` | 逐块追加记录（含 block 3 的 2 条 BLOCKED 与最终 PASS；block 0/99 补充件） |
| `soak_summary.json` | 9 块聚合（逐块指标 + 五判据机械/控制量；取每块最后 PASS） |
| `tmp_block1..9/` | 各块 workspace / data_dir（含 `b4_learner_snapshot.json` 学习进程检查点） |
| `smoke*/ calib*/ cpuprobe/` | 装置标定与时钟补充探针（不计入 9 块） |

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| W93（本会话） | —（直接会话执行，未起 subagent） | `当前不可判定`（未在本会话看到自身 `task` 工具返回的 `ses_…`；由拉起方主线程捕获回填） | `E15/SOAK_W93.md` + 证据目录 | 不宣称闭合 |

> _disclaimer: W93 soak · model-conditional · real producer path + real B4 learner · 4 PASS + 1 UNDECIDABLE(env) · NOT product · NOT closure_
