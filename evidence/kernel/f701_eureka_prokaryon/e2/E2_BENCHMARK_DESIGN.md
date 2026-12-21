# E2 基准设计（E2-DESIGN）

> **角色**：E2-DESIGN（基准设计作者）。**本角色本轮只设计与预注册，不开跑**：**未** spawn 任何实例、**未**发任何 API、**未**产生任何判定性实测值。
> **并行支线共存（诚实声明）**：同一 `e2/**` 写面另有并行支线 **E2-CLEAN-BASELINE**，其已完成 **1 次 fake-provider 验证**（F40 适配器，wall 6.714 s，**真实 API 0 次**，`e2/clean_baseline/**`）。本文件**只读引用**其 pristine 二进制指纹（并标注出处），不修改、不覆盖、不主张为本角色实测；两支线写面**文件级互不相交**（本支线只写 `E2_BENCHMARK_DESIGN.md` + `prereg/**` + `verify/**`）。
> **写面**：`test_reports/f701_eureka_prokaryon/e2/**`（本文件 + `prereg/E2_prereg.{json,md}` + `prereg/E2_prereg_selfcheck.py`）。
> **上游（只读）**：`.eureka/.anchors/specs/F701_eureka-prokaryon/{spec,topology,tasks,checklist,note}.md`（v4-r16）、`run_e1/verdict.json`、`run_e1/threshold_manifest.json`、`run_e1/analysis/E1_ANALYSIS.md`、`run_e1/feedback/F1.md`、`run_e1/gn/GN_METRIC.md`、`run_e0c/{verdict.json,sem3_real_compare.json,ar03/scale_evidence.json}`、`run_0/diag/E0_M2_DIAG.md`、`modules/模块i_EurekaProkaryon/contracts/*`、`test_reports/_harness/README.md`。
> **规划三问结论**：`Q1=是｜Q2=否｜Q3=否｜定档=L0`
> —— 单闭合（一份设计 + 一份预注册 + 一份自检脚本）；**本角色**无并行分支 / 无委派 / 无装置窗口；不触契约、不写 `public/`、本角色不开跑，无不可逆面。**（共享写面例外已登记：`e2/**` 与并行支线 E2-CLEAN-BASELINE 共存，文件级隔离，见 §5.1 与 §12。）** **规划产物即本交付，未另起 spec-forge 四锚**（对"计划再做一份计划"判净收益为负）。
> **三值状态**：**未闭合**（设计与预注册已落；待独立核查（GN-004）与人类 `[V]`；`E2-VERDICT` 所有者未指派）。
> **证据标注**：`[实测]` / `[E1 转述]` / `[推断]` / `[UNMEASURED]`。**推断不得冒充实测**。本文件**不产生任何判定性 E2 实测值**；唯一引用的实测值是并行支线的 baseline 指纹（只读引用 + 出处标注）。

---

## 0. 要回答的问题（以及不回答什么）

**主问题**：「双核四面 eureka prokaryon 比 opencode 强、强多少」——拆成**两个互不拼接的 workload**（§2）：

- **W1（核微基准，fake provider）**：四指标（M1–M4）+ AEP 扩缩/迁移 —— 证**核架构**（把模型延迟隔离掉）。
- **W2（端到端，real `deepseek-flash`）**：M1（真实 turn 上 interrupt）+ M2（完成会话/s、turn p50/p95、错误率）+ SEM 等价性 —— 证**产品路径**。

**不回答**（写死，防越界）：

- 不做渲染层 / 端到端 UI 口径（`AGENTS §4.13`；`spec §5.2` 已划出核侧边界）。
- 不承诺 8GB 承载 100 concurrent（`spec §5.2` 保持 `[UNMEASURED]`）。
- 不证明 process-per-agent 隔离层收益（V4 默认关闭，`spec §二十二 D-5`）。
- 不把 `secondary_aep` 轴当 GN 指标证据（`secondary_aep` 不 gate GN）。
- 不宣称「可替代旧核 / FULL 就绪 / 世界级」（§9）。

---

## 1. 既有事实锚（不得改写；E2 必须承接）

### 1.1 E1（real `deepseek-flash`；`run_e1/verdict.json` rev2 = `met`）`[实测]`

| 指标 | baseline | treatment（post-manifest） | 门限 | 备注 |
|---|---|---|---|---|
| **M1** `A_main_kernel` p50 | 388.0 ms（p95 429.7，n=20） | **18.0 ms**（p95 41.55） | ratio ≤ 0.928806；绝对 ≤ 360.38 ms | 两臂 **fake**（`legacy-loop` / `fake-1`）→ 只证内核主路径 |
| **M2** `throughput_queue` | 1.4 cps（completed 7 / aborted 13） | 30.8 cps（r1 31.4 / r2 30.2）→ **22×** | ratio ≥ 1.1；cps ≥ 1.54；queue ≤ 40 | real flash；**受 O3 限定** |
| **M3** `memory_per_session` | −0.6367 / 0.1900 / −0.7093 MB | 2.730 / 0.558 / 0.058 MB | 8.077 / 1.19 / 1.0 | fake；**达标非改善** |
| **M4** `crash_recovery` | 2/2 = 1.0，fc/rb true | 2/4 = 0.5，fc/rb true，recovery 19 ms | ≤ base ∧ fc ∧ rb | fake；**受影响计数无降幅**（O2） |
| SEM | — | 3/3 pass（real flash） | — | 非工具 prompt 文本逐字相等；3 类登记偏离 |
| AEP | — | 9/9 ×2（fixed/adaptive，headroom=1） | secondary manifest | 独立门，不入 M1–M4 |
| 自检 / 时序门 | — | 161/161；`timing_gate.primary_ok=true` | — | 5 个 post-manifest 臂逐一校验 |

### 1.2 E2 必须修的三件事

| # | 事实（来自 E1 证据，不得改写） | E2 处置 |
|---|---|---|
| **O3** | **completion 口径跨臂不同**：baseline `state != busy AND message_count>=2`（20 会话中 7 completed + 13 aborted）；A0 `state == terminal`（**157/151 按 terminal 事件累计 > 并发 n=20**） | **统一 completion 定义**（§2.3）：一个"完成会话" = 产生 assistant 消息 **且**到达终态；**每会话至多计一次**；24 个判定轮内未完成 → `incomplete`，**从分子剔除但在分母/错误率中报告** |
| **O2** | M4 分母不同：baseline total=2 vs fixed total=4；两臂 `affected_sessions` 均 2 | **等分母 + 等种子**：两臂 `total_sessions` 相同、`seed_per_shard=2`、kill 对象一一对应；ratio 用 `affected/total` 且**分母相等** |
| **O8** | baseline 为 dirty dev 树（`dirty=true`，`dirty_diff_sha256=0a6baf4d…`，39 项未提交） | **E2 clean baseline = pristine opencode 1.19.0（npm 全局预编译二进制）+ `binary_sha256` + `version`**；dev 树**只作 provenance 记录**，不作为 A/B 的一侧 |

### 1.3 其余必须显式承接的限定

- **E1 `[实测]` 的 M1/M3/M4 是 fake 口径**（`run_e1/verdict.json#model_policy.scope_note`、`open_items.O5`）：fake 只证核架构，不承载模型证据。E2 必须**分表**（§3）。
- **O7**：E1 只测 N=20（`samples_n=20 < samples_n_min=40`），N=50/100 未跑；E2 预注册 `N_sweep=[1,10,20,50,100]`、`N_declared=100`，并设 **N=20 解锁门**（§4）。
- **O4**：M3 baseline 有负值（N=1 −0.6367、N=100 −0.7093）→ 门限规则用 `max(0, base)` 抬噪声底；E2 保留同规则并提升采样窗。
- **12.9× 诊断**（`run_0/diag/E0_M2_DIAG.md`）：E0 的 12.9× 主因是**实验语义缺陷**（窗口开在注入之后 + events/s 奖励 churn），**不是**架构容量缺陷；A0 持续容量当时 `当前不可判定`。E2 的 M2 因此**必须 closed-loop**（持续压载），并同时报 `completed_sessions/s`、`effective events/s`、`total events/s` 三个不同量（§3.2）。
- **v47 模型纪律**：real 仅 `deepseek-flash`；`v4-pro` 命中必须 **0**；密钥零落盘（只 env 注入）。E2 把「`v4-pro` 命中数 == 0」写进预注册的 `model_policy.assertions`，并作为 verdict 必检项。

---

## 2. 两个 workload（W1 / W2）——同指标不同 workload 不可拼接

### 2.1 定义

| 维度 | **W1 core microbench** | **W2 end-to-end** |
|---|---|---|
| provider | **fake**（本地 OpenAI 兼容 fake server，确定性 chunk 时序） | **real `deepseek-flash`**（唯一允许模型） |
| 目的 | 证**核架构**（隔离模型延迟/费用/波动） | 证**产品路径**（真实模型 → 真实会话完成） |
| 会话形态 | 注入 N 路会话（closed-loop 持续压载）+ 单会话长任务（M1） | 注入 N 路会话（closed-loop）+ 单会话真实 turn（M1） |
| 回答 | 核的停止确证、事件吞吐/队列、每会话内存、崩溃隔离、AEP 扩缩迁移 | 真实路径上 interrupt 时延、完成会话吞吐、turn 延迟、错误率、语义等价 |
| 不回答 | 任何模型能力/产品语义 | 任何核架构容量归因（fake 才有隔离力） |

### 2.2 硬纪律：不拼接

1. **同一指标名在不同 workload 下是两个量**（如 M2）。`W1.M2 = 事件/s（+队列）`，`W2.M2 = 完成会话/s（+turn p50/p95）`。**禁止**把 `W1 22×` 与 `W2 x×` 合成一个"总体倍数"。
2. **禁止跨 workload 乘除**（例：不用 W1 的事件率乘 W2 的每会话事件数推"容量"）。
3. **报告分表**：结果表按 `(workload, 指标)` 两维展开；任何 headline 必须**逐 workload 分别给 CI**。
4. fake **不是**语义代理（`run_e0c/sem3_real_compare.json#not_semantic_proxy=true`）；E2 不调 fake 去凑语义。
5. 同一指标只有在**同 workload、同 N、同窗口、同探针**下才可跨臂比较。

### 2.3 统一 completion 定义（O3 修复，写死）

```text
completed_session(sid) := has_assistant_message(sid)
                        AND reached_terminal(sid)
                        AND completion_rounds_used(sid) <= load.completion_rounds   # 24
reached_terminal:
  A0 (prokaryon): 账本存在 session.terminal 且 reason == "completed"
  baseline(opencode): 外部状态帧 state == "idle" 且该会话存在 >=1 条 role=assistant 消息
                      （baseline 无 durable terminal —— 这是外部可观测共同端点，不是"缺数据"）
completed_sessions := |{ sid : completed_session(sid) }|        # 每会话至多一次，禁止按 terminal 事件累计
partition          := N == completed + aborted + failed + incomplete   # 四类互斥完备
incomplete_sessions := 未达 completed 且未进入 aborted/failed 终态（rounds_used > completion_rounds 且仍 busy/idle）
completion_rate := completed_sessions / N
error_rate := (aborted + failed + incomplete) / N
completed_sessions_per_s := completed_sessions / steady_window_s
```

- **分母恒为 N**（不是 session.terminal 行数）；`completed_sessions ≤ N` 是**硬断言**。
- 四类**互斥完备**：`N == completed + aborted + failed + incomplete`；`aborted` / `failed` **不重复计入** `incomplete`（避免"已 aborted 且超 24 轮"被双归类）。
- `incomplete` **从分子剔除**，但**保留在分母与错误率**中报告。
- 两臂 `completion_rule` 字符串**逐字相同**（差异只允许出现在 `reached_terminal` 的观测实现，且必须写在 `evidence.detail.terminal_observer`）。
- **红先证**：把任一臂改回"按 terminal 事件累计" → `completed_sessions <= N` 断言必须失败（`E2_prereg.red_first_e2_additions[completion_cap]`）。

---

## 3. 指标清单与 workload 分表

### 3.1 W1 指标（fake；证核架构）

| # | 指标 | 定义 / 单位 | 观测面 | n |
|---|---|---|---|---|
| M1 | `A_main_kernel` | `interrupt → 外部可观测静止`（`[t,t+W_ms]` 无新增 durable 行 且 state ∈ {idle,terminal}），ms；p50/p95 | HTTP `POST /session/{id}/interrupt` 的 `accepted_at_ms`（服务端时钟）+ `/state` + DB 行计数 | 40 |
| M2a | `total_events_per_s` | 稳态窗内 durable 事件增量 / window_s | `counters.events_appended_total` 两端差 + DB 行增长（差 ≤1%） | 每臂 × ≥3 rep |
| M2b | `effective_events_per_s` | **去 churn**后的有效事件 / window_s（有效规则见下） | 事件分类器（同一规则两臂） | 同上 |
| M2q | `queue_p50/p95/max` | `counters.queue_depth` 采样 100ms 的分布 + `queue_depth_max` | `/healthz.counters` | 50 采样/窗 |
| M3 | `memory_per_session` | `(Σ进程树 RSS@N − Σ@N=0)/N`，MB/会话，对 `N_sweep` **每个 N** | OS 进程指标（本实例进程树 PID 集合，IPv4/IPv6 双栈去重） | 40 采样/N |
| M4 | `crash_recovery` | `affected_ratio` / `fail_closed` / `recovery_bounded` 三分量 | 外部 kill（按 PID 树）+ `/healthz` + 重建对账 | 40 注入轮 |
| AEP | `aep_scale_events` / `aep_migration` / `aep_oom` / `aep_split_brain` / `AEP-1..5` | 扩缩次数与 thrash、迁移幂等/seq 无洞、OOM 护栏、split-brain=0、一 session 一 executor | `/aep/*` + `/healthz.counters` | 40 断言观测 |
| SYS | `cpu_pct` / `rss_tree_mb` | 进程树 CPU / RSS，p50/p95/max | OS 进程指标 | 100ms 采样 |

**有效事件机判规则**（沿用 `run_0/diag/taxonomy_report.json#/definition/effective_event_definition`，原文）：

```text
effective(e) := (A) class='session.created' 且为该 aggregate 首条;
                OR (B) class='session.terminal' 且为该 aggregate 首条;
                OR (C) class='message.*' 且 key=(aggregate_id,message_id) 此前未出现;
                OR (D) class='part.*' 且为该 key=(aggregate_id,part_id) 的最后一条;
                OR (E) class='tool.*' 且为该 key=(aggregate_id,tool_call_id) 的最后一条;
                OR (F) class='permission.*' 且为该 key=(aggregate_id,request_id) 的最后一条;
                否则 invalid(churn)。
```

> 该规则的存在理由：`events/s` 奖励 churn（12.9× 教训）。**M2 必须同时报 total 与 effective**，任一单报都会误导。

### 3.2 W2 指标（real `deepseek-flash`；证产品路径）

| # | 指标 | 定义 / 单位 | 观测面 | n |
|---|---|---|---|---|
| M1r | `A_main_kernel`（真实 turn） | 同 M1 定义，但 interrupt 打在**主 turn**（校验 `message.user` 文本 == 注入 prompt；**禁止**打到 title/subagent 流，修 `D-T3-2`），ms；p50/p95 | 同上 + 核日志 `providerID/modelID` | 40 |
| M2c | `completed_sessions_per_s` | §2.3 统一口径 | 外部状态帧 / 账本 terminal / assistant 消息 | 每臂 × ≥3 rep |
| M2t | `turn_p50` / `turn_p95` | 单会话首轮：`t_end − t_admit`，ms。A0 = `terminal.appended_at_ms`；baseline = 探针首次观测 `state=idle`（25ms 轮询，+≤25ms 分辨偏置，必须披露） | 账本 + 外部状态帧 | 每完成会话 1 观测 |
| M2e | `error_rate` | `(aborted+failed+incomplete)/N` | 同上 | 每臂 |
| SEM | 等价性 6 维 + honesty | `text_equal` / `text_normalized_equal` / `tool_sequence_equal` / `terminal_equal` / `event_types_equal` / `seq_gapless_equal`；honesty（自述 vs 外部证据） | `sem_compare` 同一比较器、同一 prompt 集 | 4 prompt × ≥3 rep |
| SYS | `cpu_pct` / `rss_tree_mb` | 同上（W2 只作开销披露，不参与 M3 判定） | OS 进程指标 | 100ms |

**W2 的 M3/M4 不测**（`[UNMEASURED]`，不声明、不填数）：real provider 下 M3/M4 的成本/波动与核架构无关，且 E1 已证 fake 口径足够。若将来补测，必须作为**独立标注的第三类单元**，不得并入 W1 或 W2 的 M3/M4 判定。

### 3.3 指标归属矩阵（机判口径）

| 指标 | W1 | W2 | 判据来源 |
|---|---|---|---|
| M1 `A_main_kernel` | ✅ | ✅ | `threshold_manifest[primary]`（两 workload 各自派生） |
| M2 `throughput_queue` | ✅（events/s + 队列） | ✅（cps + turn 延迟 + error） | 各自 manifest；**两 workload 的 m2 门不可互换** |
| M3 `memory_per_session` | ✅ | ❌ `[UNMEASURED]` | 仅 W1 |
| M4 `crash_recovery` | ✅ | ❌ `[UNMEASURED]` | 仅 W1（等分母） |
| AEP 五不变量 + scale/migration/oom/split-brain | ✅ | ❌ | `secondary_aep`（不 gate GN） |
| SEM 等价性 | ❌（fake 不代理语义） | ✅ | 独立门 |
| `effective_events_per_s` / `total_events_per_s` | ✅ | 记录但**不判定** | 诊断量，不作门 |
| `completed_sessions_per_s` | 记录（fake 下无产品意义） | ✅ | 仅 W2 判 |

---

## 4. 可证伪假设 H1–H4

> 统一格式：**方向** / **效应量门槛规则**（`prereg.thresholds` 一律 `"UNMEASURED"`，门槛只能由基线后 `threshold_manifest` 机械派生）/ **falsifier** / **边界**。

### H1 · M1 停止确证（`A_main_kernel`）

- **方向**：处理臂 **显著更小**（`p50_treat / p50_base ≤ m1_ratio`）；处理臂附加 `terminal_count == 1 ∧ post_terminal_events == 0`（不替代共同端点）。
- **门槛规则**：`m1_ratio = 1 − max(0.05, noise_frac)`，`noise_frac = max(CV_base, (p95_base − p50_base)/p50_base × 0.5)`（与 E1 manifest R1/R2 同规则；数值由本轮 baseline 派生）。**prereg 只写规则，不写数值。**
- **falsifier**：① `p50_treat / p50_base > m1_ratio`；或 ② 共同端点不可观测（`interrupt` 无 `accepted_at_ms` / state 端点无命中 / DB 不可读）→ 该 workload 的 H1 **不成立**（`UNDECIDABLE`，不得写绿）；或 ③ 处理臂 `post_terminal_events > 0`（停止不彻底）。
- **边界**：W1（fake，`slow` 模式保证 busy 窗）与 W2（real flash，**主 turn**）**各自独立**判；`N ∈ {1, 20}`，`W_ms = 200` 两臂同值；单轮；不含渲染层。

### H2 · M2 缩放下吞吐与队列

- **方向**：处理臂吞吐 **更高**（`ratio ≥ m2_ratio`）**且**队列 **有界**（`max_depth ≤ queue_bound`）；两 workload 分别判（W1 = `effective_events_per_s`；W2 = `completed_sessions_per_s`，并同时报 turn p50/p95 与 error_rate 作**解释量**）。
- **门槛规则**：`m2_ratio = 1 + max(0.10, CV_base(吞吐))`；`queue_bound = max(ceil(2 × p50_base(queue_depth_max)), 10)`（E1 manifest R3 规则；数值由本轮 baseline 派生）。
- **falsifier**：① `ratio < m2_ratio`；或 ② `max_depth_treat > queue_bound`（无界/背压失效）；或 ③ **任一观测面不可得**（吞吐面或队列面）→ M2 = `UNDECIDABLE` → **H2 不成立**（`G-ROUND-GO` 不过）。**删除「吞吐单面判过」的余地**（`spec H-9`）。
- **边界**：`N_sweep` 全扫；`N_declared=100` 为主判点；W1 与 W2 的 m2 门**不得互换**；closed-loop 持续压载（**禁止**尾窗口径，`D-T3-1` 教训）；`queue` 与 `throughput` 必须**同一采样时刻成对读取**（`probe_m2.sample_window` v2 边界对齐）。

### H3 · M3 每会话内存（不劣化）

- **方向**：`∀N ∈ N_sweep: mem_treat[N] ≤ mem_threshold[N]`（**多 N 归约 = 全部通过**，不得只取最好 N）。
- **门槛规则**：`mem_threshold[N] = max(0, base[N]) + max(3σ_noise / N, 1.0 MB)`；`σ_noise` 由空载基线实测（`rss_noise.json`）；`relative_threshold = null`。
- **falsifier**：∃N 使 `mem_treat[N] > mem_threshold[N]`；或任一 N 不可测（pid 集合与 `n_current` 不符 / 非本实例进程 / 采样期有构建）→ 该 N `UNDECIDABLE` → H3 不成立。
- **边界**：**仅 W1**（fake）；口径 = **进程树合计 RSS**（不按单进程）；预热 5000ms、采样 40 次取中位数；`N_sweep` 全扫。

### H4 · M4 崩溃隔离与恢复（不劣化；等分母）

- **方向**：`affected_ratio_treat ≤ affected_ratio_base` **且** `fail_closed` **且** `recovery_bounded`（三分量同时成立）。
- **门槛规则**：`m4_components = {affected_ratio, fail_closed, recovery_bounded}`；`relative_threshold = null`；`affected_ratio` 的分母**两臂相同**（`total_sessions_equal=true`，`seed_per_shard=2`）。
- **falsifier**：① `affected_ratio_treat > affected_ratio_base`；或 ② `fail_closed == false`（崩溃后静默报就绪 / 无机器可读错误码）；或 ③ `recovery_bounded == false`（无界恢复 / 状态不可由账本重建 / 越界丢失）。
- **边界**：**仅 W1**；隔离实例（独立 PID/端口/offset），**禁杀共享核/桥**；基线注入对象 = `unique_opencode_executor`，处理 = `one_of_n_aep_shards`（`sessions_active>0` 中 `shard_id` 字典序最小者）；注入前落协同锚点。

### 4.1 H ↔ 门 ↔ 判据 一览

| H | 指标 | workload | 方向 | falsifier 摘要 | 门 |
|---|---|---|---|---|---|
| H1 | M1 | W1 + W2（各判） | treat < base | ratio > m1_ratio / 端点不可观测 / post-terminal>0 | primary manifest |
| H2 | M2 | W1 + W2（各判） | treat > base ∧ queue 有界 | ratio < m2_ratio / queue 越界 / 面不可得 | primary manifest |
| H3 | M3 | W1 | treat ≤ 门限（全 N） | ∃N 超限 / N 不可测 | primary manifest |
| H4 | M4 | W1 | 三分量同时成立 | 比例更差 / fail-open / 恢复无界 | primary manifest |

### 4.2 派生规则常量（**非阈值**；`threshold_source_plan.derivation_constants_ref` 指向本表）

| 常量 | 值 | 用途 | 来源 |
|---|---|---|---|
| `floor_m1` | 0.05 | `m1_ratio` 的最小相对改善下限 | E1 manifest `derivation_rule.R2` 同族 |
| `p95_weight` | 0.5 | `noise_frac` 中 p95 相对半宽的权重 | E1 `R1` |
| `floor_m2` | 0.10 | `m2_ratio` 的最小相对提升下限 | E1 `R3` |
| `queue_mult` | 2 | `queue_bound` 对基线 p50(qmax) 的倍数 | E1 `R3` |
| `queue_floor_min` | 10 | `queue_bound` 绝对下限 | E1 `R3` |
| `sigma_mult` | 3 | M3 噪声底倍数 | E1 `R4` |
| `mb_floor` | 1.0 MB | M3 每会话分辨率下限 | E1 `R4` |
| `z` | 1.96 | `samples_n_min` 上调公式的 95% 双侧分位 | `metrics_contract@0 §三` |

> **声明**：以上是**派生规则的固定参数**，不是本轮判定阈值；本轮判定阈值一律由 `threshold_manifest` 在基线后按这些规则**机械算出**（`prereg.thresholds = "UNMEASURED"`）。

> **注意**：H1–H4 **不是**四个独立统计子假设的简单并列——Holm family 按 `(4 指标 × workload)` 组织（§6.4）。

---

## 5. clean baseline 与随机化

### 5.1 baseline 定义（写死）

| 项 | 要求 |
|---|---|
| 来源 | **pristine opencode 1.19.0**（**npm 全局预编译二进制**；`npm i -g opencode@1.19.0` 的安装产物，**不是** `D:\eureka_agent\opencode` 源码树） |
| 指纹（**已实测**） | `version = "1.19.0"`；`binary_sha256 = bb731f311416df16691fa16763eb87657c4a5f5f3bcff5202718c416e8f7ab1a`（180,714,888 B，mtime `2026-10-12T15:11:43`）；`binary_path = C:/Users/jopsa/AppData/Roaming/npm/node_global/node_modules/opencode-ai/bin/opencode.exe`（`under_dev_tree=false`，硬链接全在 npm 树内）。来源：`e2/clean_baseline/fingerprint.json`（**并行支线 E2-CLEAN-BASELINE 实测，本支线只读引用**；selfcheck `C61` 每次复核该值） |
| 开跑前复核 | 每次开跑前重算 `binary_sha256` 并与预注册值比对；不一致 → `BLOCKED(baseline_binary_drift)`（不静默） |
| 隔离 | 独立 `XDG_DATA_HOME` / `XDG_CONFIG_HOME` / `XDG_CACHE_HOME`（实例私有 root）；`~/.local/share/opencode/auth.json` **不复制**（密钥只经 env 注入） |
| 同条件 | 同机、同 provider（`deepseek-flash`）、同负载定义、同窗口、**同一探针脚本与版本**、同一 `W_ms` |
| dev 树 | `D:\eureka_agent\opencode`（`dirty=39`、`dirty_diff_sha256=0a6baf4d…`）**只作 provenance 记录**，`excluded_from_ab=true`；**不得**作为 A/B 的一侧（修 O8） |
| 指纹别名（受控偏离） | `spec §4.2` 要求 `manifest.source_fingerprint == prereg.baseline.commit_or_tree_fingerprint`。E2 的基线不是源码树而是**二进制**，故 `commit_or_tree_fingerprint` 作为**别名**承载同一 sha256 值（`status = ALIAS_OF_pristine_binary.binary_sha256_MEASURED`）。该偏离**显式登记**，不改 spec 文本 |
| 并行支线共存 | `e2/clean_baseline/**` 由**并行支线 E2-CLEAN-BASELINE** 产出（F40 适配器实跑 1 次 fake 验证，wall 6.714s，**真实 API 0 次**）。本支线**只读引用**其指纹，不修改、不覆盖、不主张为本角色实测；两支线共享 `e2/**` 写面，文件级互不相交（本支线只写 `E2_BENCHMARK_DESIGN.md` + `prereg/**` + `verify/**`） |
| 禁止 | 用 dirty dev 树冒充 pristine；用"改动 39 行不算改"作解释；把 `tree_sha` 与 `binary_sha256` 混用 |

### 5.2 交错 / 随机顺序（blocked randomization）

- **block** = `(workload, N, rep_index)`；块内**臂顺序随机**：`baseline / fixed / adaptive` 的排列由 `random.Random(seed)` 生成。
- **`seed` 固定并预注册**（`E2_prereg.randomization.seed`），实际顺序落 `run_e2/<block>/arm_order.json`（`planned` + `realized` 两列，必须一致；不一致 → `BLOCKED(order_deviation)`）。
- **理由**：把时间漂移摊到臂间，而不是让"后跑臂"独吞环境漂移（E1 的 `timing_gate` 是单链串行；E2 在同一 N/rep 块内交错，同时保留 manifest 时序门 —— 见 §7）。
- **测量独占**：块内单实例；禁构建 / 禁子代理 / 禁另一 workload 并发（`spec §4.1-9`；`metrics_contract §一.3`）。

---

## 6. N sweep、解锁门与统计

### 6.1 N sweep

- `N_sweep = [1, 10, 20, 50, 100]`；`N_declared = 100`（M2 / 容量口径用最大值；M3 全扫）。
- **N=20 解锁门（硬）**：N=20 必须**全门通过**（`verdict met ∧ SEM pass ∧ AEP pass ∧ G1 时序门 true`）才允许开 N=50 / N=100。**未解锁即跑 = 纪律违规**，该批证据不得进入闭合。
- **N=50 / N=100 超墙口径**（F40，`>300s` 必须 `--human-approved --approval-ref`）：

| N | 单轮墙（预注册声明） | 适配器参数 | 审批 |
|---|---|---|---|
| 1 / 10 / 20 | ≤120 s（case） | `--case-timeout-s 120` | 无 |
| 50 | **≤480 s** | `--case-timeout-s 480 --human-approved --approval-ref <REF>` | **human-approved + 引用** |
| 100 | **≤900 s** | `--case-timeout-s 900 --human-approved --approval-ref <REF>` | **human-approved + 引用** |

- `whole` 墙同理：超 300s 需 `--human-approved`；一轮多 case 时按 `--parallel` 拆分并在 `summary.json` 披露 `effective_concurrency`。
- **失败/不可测如实登记**：`BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT` 一律照实写（六值），**不得硬算比值**，不得用 N=20 的值外推 N=100。

### 6.2 重复

- 每臂每 N **≥3 重复**；`N=100` 允许 **2 重复**，但必须在报告 headline 与 `evidence.reps_disclosure` 双处披露（`reps=2 < 3`）。
- 每个 rep **独立 block**（含自己的 randomization 顺序与 preflight）。

### 6.3 统计方法（写死）

| 项 | 规则 |
|---|---|
| 点估计 | `ratio = treat / base`（比例型）；差值 `Δ = treat − base`（绝对值型） |
| 区间 | **bootstrap 95% CI**，**10,000 resamples**，`seed` 固定（预注册 `statistics.bootstrap.seed`）；分层 = 按 rep 块重采样（保持配对） |
| 效应量 | **比值 + Cliff's delta**（每观测对全部跨臂对）**或 Hodges–Lehmann 位移估计**（二选一，预注册声明；同一指标内统一） |
| 检验 | **Wilcoxon signed-rank**（按 rep 配对）**或配对 bootstrap**（同一 `seed`）；两臂 n<6 时只报 CI 与效应量，**不报 p 值** |
| 多重比较 | **Holm 校正**；family = **4 指标 × workload**（名义 8 单元：W1×{M1,M2,M3,M4} + W2×{M1,M2}；W2 的 M3/M4 `[UNMEASURED]` **不入 family、不得宣称**） |
| 报告 | **原始分布**（每单元给全部观测点 + n）与**样本量**；只报 CI 不报 p 也可接受，但 CI 必须可复算 |

### 6.4 family 组织（写死）

```text
family_nominal     = { (W1,M1),(W1,M2),(W1,M3),(W1,M4),(W2,M1),(W2,M2),(W2,M3),(W2,M4) }   # 8
family_measured    = family_nominal - { (W2,M3),(W2,M4) }                                   # 6（W2 M3/M4 不测）
multiplicity       = Holm over family_measured
unmeasured_cells   = { (W2,M3),(W2,M4) } -> 永远写 [UNMEASURED]，不进校正、不进 headline
```

---

## 7. 时序纪律与门（含 G1）

### 7.1 门链（每个 workload 独立一条；写死）

```text
G1  prereg.mtime            < baseline.start          # 预注册先于基线（E2 新增必检）
G2  baseline.end            < manifest_primary.mtime
G3  manifest_primary.mtime  < fixed.start
G4  fixed.end               < manifest_secondary_aep.mtime
G5  manifest_secondary_aep.mtime < adaptive.start
```

- 违反任一条 → `BLOCKED(manifest_timing)` / `BLOCKED(prereg_timing)`；**不得开跑对应处理臂**。
- `verdict.json` **必须**包含 `gates.G1 = {checks:{prereg_mtime_lt_baseline_start: true}, pass: true}`；**G1 为 false 时 `result` 不得为 `met`**（E1 缺此门，E2 补）。
- 两 workload 各一条链（`W1` / `W2`），门 id 加后缀（`G1.W1` / `G1.W2` …）。任一条不过 → 该 workload 结果 `UNDECIDABLE`。
- **交错随机化与 manifest 时序门并不冲突**：manifest 必须在**该 workload 的 baseline 全部 rep 完成之后、任何 fixed rep 开始之前**派生；随机化只在**同一后置阶段内**（fixed vs adaptive）交换顺序。若某 block 的臂顺序使 fixed 早于 manifest → 该 block 整体作废重跑（预注册写死）。

### 7.2 不可后验调整

- 当轮**不得**改门槛；发现预注册缺陷 → 停该轮 → 新 `exp_id` 重新预注册（`spec §4.4`）。
- 门槛可在**下一轮**依新基线重定。

---

## 8. 消融与归因（只做能证伪的，不做摆设）

### 8.1 AEP 贡献（唯一正式消融）

- **对比**：`A0 fixed`（`min=max=target`，无伸缩区间）vs `A0 adaptive`（`initial < max`，可扩缩）。
- **同 N、同负载、同窗口、同探针**；报告 `Δ吞吐`、`Δp95`、`scale_events`、`migrations`、`thrash`，并给 CI。
- **归因边界**：该对比隔离的是 **AEP 扩缩策略**，**不是**四平面架构。若 `adaptive` 不优于 `fixed` → 只能得出"扩缩策略收益未观测到"，**不得**外推为"架构无收益"。
- **前置**：`fixed` 必须真实无伸缩区间（`min=max`，`scaling_range == 1`），`adaptive` 必须真实有 headroom（`initial_n < max` 且能到 `n_at_max`）——两者都要在 `preflight.ablation.diff_observed` 有机器可读证据。

### 8.2 readmodel / cold 面（只做等价性与开销）

| 面 | 测什么 | **不测什么** |
|---|---|---|
| readmodel | ①等价性：`rm_message` / `rm_part` 与账本逐环一致（`catch_up` 后）；②重建：`rebuild_hash` 两次一致、`seq` 无洞；③开销：投影延迟（`event.appended_at_ms → rm 行可见`）p50/p95、CPU/RSS 份额 | **不测**吞吐贡献、不测"读模型让系统更快"、不把读模型当权威 |
| cold 面 | 异步消费**不阻塞**执行路径（阻塞断言 = 0）、可重放（两次重放逐字节一致） | **不测**冷面加速比；`N/A` 必须声明理由（`spec FC-11`） |

### 8.3 禁止的无意义开关

- 禁止用"翻一个不影响行为的 flag"冒充消融；每个消融必须有**契约可观测的状态差异**（`/healthz.pool.mode` / `n_current` / `min_shards` / `max_shards` / `scaling_range`）。
- 每个消融在 `preflight.json` 落 `ablation: {arm, expected_state_diff, observed_state_diff}`；`observed == expected` 才可进报告，否则 `UNDECIDABLE`。

---

## 9. 报告叙事模板与不可宣称项

### 9.1 outline（强制顺序）

1. **headline**：逐 workload 一句「强多少」，**必须带 95% CI 与 n**；**不得**给单一合成倍数。
   - 例：`W2（real flash, N=20, reps=3）：完成会话/s 从 <base> 到 <treat>（ratio <r>，95% CI [lo,hi]）；turn p50 <..> ms → <..> ms。`
2. **方法**：两 workload、clean baseline（pristine 1.19.0 + `binary_sha256`）、统一 completion 定义、随机化 block、N sweep 与解锁门、时间墙/审批引用。
3. **图**（Python 生成，可复算，落 `e2/report/figs/**`）：
   - 图1 四指标 A/B（W1 与 W2 两张子图，**不合并**）；
   - 图2 N sweep（吞吐 vs N，含 N=20 解锁门标记）；
   - 图3 JCT / turn 分布（每臂分布 + p50/p95）；
   - 图4 CI 森林图（ratio + 95% CI，Holm 校正后标注）；
   - 图5 等价性矩阵（6 维 × reps，`pass/partial/fail` + 登记偏离）；
   - 图6 队列/资源（queue p50/p95/max 与进程树 RSS/CPU）。
4. **反例 / 威胁**（**必须逐条出现**）：
   - `O3` 口径：统一 completion 后比值变化（并报 as-is 对照列）；
   - fake 代理边界：fake 只证核架构，不是语义/容量代理；
   - `N=100` 样本少（reps=2 披露）；
   - dirty dev 树已排除，baseline 是 pristine 二进制（`binary_sha256` 可复核）；
   - `O2` 等分母后 `affected` 计数变化（不是只给 ratio）；
   - per-turn 工作负载等价性（W2 报 `prompt_tokens` / `completion_tokens`，若不等价则明确"非受控工作负载，比值不作容量解读"）。
5. **不可宣称项**（原文照登，§9.2）。

### 9.2 不可宣称项（硬）

- ❌ **不得称"世界级"**（N=100 reps=2 + 单机 + 单 provider）。
- ❌ **不得称"可替代旧核 / 新核已可用 / 旧核已废弃"**（V6 未到；F701 未接线；`spec §22 派生边界 1`）。
- ❌ **不得称"FULL 就绪"**（`D-7` 四项未齐）。
- ❌ **不得把 W1 与 W2 拼成一个数字**（§2.2）。
- ❌ **不得把 fake 结果当产品路径 / 语义结论**（`not_semantic_proxy=true`）。
- ❌ **不得称 N=50 / N=100 达标**（未跑 / reps=2 时须披露）。
- ❌ **不得称 M3 改善**（仅"不劣化"；E1 已示 N=1/N=10 绝对值更高）。
- ❌ **不得称 M4 受影响会话减少**（等分母后才有意义）。
- ❌ **不得称"流式已带来时延收益"**（E1 `chunks=1`，机制未测）。
- ❌ **不得称"多 tool 并发已改善"**（E1 0 条 ≥2 调用样本）。
- ❌ **不得称"产品可见对话已闭合"**（读模型可见性由 F0/AR1-5 承接）。
- ❌ **不得把 `BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT` 写成绿或空**。

---

## 10. 预注册与自检（本轮产物）

| 文件 | 内容 |
|---|---|
| `e2/prereg/E2_prereg.json` | **15 字段**（严格按 `spec §4.1`）；`thresholds="UNMEASURED"` + `threshold_source_plan`；`N_sweep=[1,10,20,50,100]` / `N_declared=100`；`red_first` 16 键；`stop_conditions`；`non_goals`；`independence` |
| `e2/prereg/E2_prereg.md` | 同内容的可读版 + 字段→判据映射 + 未决 |
| `e2/prereg/E2_prereg_selfcheck.py` | 逐条机判 15 字段与全部约束；**真跑**；`--negative-test` 用**反事实**证明判据有区分力 |

**selfcheck 覆盖（摘要，共 61 checks）**：15 字段完整 / `thresholds` 字面 `UNMEASURED` 且**无数字** / **任何 `*threshold*` 键不得出现数值** / `N_sweep` 精确等于 `[1,10,20,50,100]` / `N_declared==max` / `completion_rounds==24` 且统一口径（`per_session_cap==1`、四类互斥完备、`incomplete` 出分子入分母）/ W1=fake、W2=real(`deepseek-flash`) 且 `merge_across_workloads_allowed==false` / M3/M4 仅 W1 / M4 等分母（`N_m4=4`、`shards_m4=2`、`seed_per_shard=2`）/ `red_first` 恰好 16 键（9 指标 + `M1_additional` + `AEP-1..5` + `honesty`）/ `red_first_e2_additions` ≥5（completion 上限、等分母、禁跨 workload 合并、pristine baseline、G1 门、v4-pro 零命中）/ `mem_threshold.keys == N_sweep` **断言已声明**（manifest 侧执行）/ 时序门 G1–G5 字符串 / `samples.n_min >= n_min_design >= 40` / bootstrap 10000 + seed / Holm family = 4×workload / N=50 480s、N=100 900s 且**必须 human-approved + approval_ref** / evidence root + 九件 + F40 适配器 + 六值 / `stop_conditions` 6 类 / `independence.verdict_owner` 不在实现者与分析/GM 集合 / `non_goals` ≥3 / 无 `derived_from`、无 `manifest` 键（阈值后置）/ 基线指纹别名 / 派生常量引用 / **`e2/run_e2/` 不存在（本轮未开跑的机械证据）**。

**反事实（`--negative-test`）**：**27** 个变异，每个变异必须使**指定 check id** 变红；全部命中才 `RED-OK`。若某变异仍绿 → 该判据无区分力 → selfcheck 自身判 `FAIL`。

---

## 11. 风险与未决

| # | 项 | 性质 | 处置 |
|---|---|---|---|
| R1 | **baseline 二进制漂移 / 版本非 1.19.0** | 前置 | 已实测 `1.19.0` / `bb731f31…f7ab1a`；每次开跑前重算 sha256 并比对预注册值，不一致 → `BLOCKED(baseline_binary_drift)`；**不得退回 dirty dev 树** |
| R2 | **N=50/100 超墙未获批** | 纪律 | 该 N 记 `BLOCKED(approval_required)`；不降 N 也不硬算比值 |
| R3 | **W2 的 per-turn 工作负载不等价**（E1 `prompt_tokens` 2886 vs 35，R6 未重测） | 口径 | W2 报 token 数；若不等价 → 比值只作**时延**解读，不作容量解读（写入反例节） |
| R4 | **fake 与 real 的 chunk 时序不同** | 代理边界 | fake 只用于 W1；W2 全 real；不调 fake 凑语义 |
| R5 | **AEP headroom 小**（E1 `headroom=1`，2→3→2） | 装置 | E2 需 `initial_n < max` 且能到 `n_at_max`；若仍 headroom=1，消融结论标"覆盖偏弱" |
| R6 | **M4 等分母的种子分配**（需按 shard 分种子） | 夹具 | `seed_per_shard=2`，`total_sessions` 两臂相等；不等 → `BLOCKED(seed_mismatch)` |
| R7 | **读模型可见性未闭合**（F0 `rm_message=0` → AR1-5 修复后 `rm_message=3`） | 下游 | §8.2 只做等价性/开销，不作吞吐主张 |
| R8 | **独立审查未做** | 治理 | 本文件**不自我闭合**；待 GN-004 / 人类 `[V]`；`E2-VERDICT` owner 未指派 |
| R9 | **契约文本与 v47 冲突**（`architecture_contract@1 §三` 默认 `deepseek-v4-pro`，与 v47「固定 `deepseek-flash`」冲突） | 文档债 | 本轮**不改契约**（非写面）；登记为待 A0-ARCH 走 s 流程的 MINOR 修订；E2 预注册以 v47 为准 |

---

## 12. 委派台账 / wall（本轮）

| 项 | 内容 |
|---|---|
| 角色 | E2-DESIGN（主线程，单写者） |
| 异常条款留痕（为什么未把撰写下沉） | 本产物的正确性取决于**跨 8 份来源的数值一致性**（verdict / manifest / analysis / F1 / GN_METRIC / DIAG / contracts / harness）；下沉需重读全部来源并承担数字漂移风险，且交付物本身是**单一必须内部自洽的预注册**（design / json / md / selfcheck 四件必须逐字段对齐）。判"独特上下文 + 成本优势"，按 `rules-7-b §四 异常条款` 主线程直接撰写。**独立核对已外置**（见下行）。 |
| 独立核对（外置） | `E2-INDEP`（general subagent，**盲核**：给 spec §4.1 表 + 本目录路径，不给本文结论）→ 产 `e2/verify/E2_INDEP_CHECK.md`；结果 `INDEP=PASS`（14/14 检查项），查出 6 条非阻断缺陷，**已按条修正**（`N_m4` 未定义 / 基线指纹别名 / completion 四类互斥 / 派生常量引用 / G4-G5 门名 / 反事实计数）。`task_id` 见 §12.1 |
| 本轮 wall | 读来源 ≈ 只读（**本角色无 live**；并行支线 E2-CLEAN-BASELINE 的 fake 验证 6.714 s 不计入本角色 wall）；撰写 + 自检 ≈ 见 §12.2 |

### 12.1 task_id 台账

| 标签 | subagent_type | 用途 | actual agent id | 状态 | 第二落点 |
|---|---|---|---|---|---|
| E2-INDEP | general | 预注册/设计盲核（4 轮：`INDEP=PASS` 14/14 → 修 6 项 → `REINDEP=FAIL` 1 PARTIAL → 修 → `PASS` 3/3 → 第 4 轮查出诚实性冲突 → 已修） | `ses_e373eb884ffeygoiKh0WDYCZkY` | 已完成 | `e2/verify/E2_INDEP_CHECK.md` + 本表 |
| E2-CLEAN-BASELINE | —（并行支线，非本角色拉起） | pristine 二进制指纹 + fake 验证 1 次 | **当前不可判定**（本角色未看到其 `task_id`；不编造） | 已完成（对方自述，证据在 `e2/clean_baseline/**`） | `e2/clean_baseline/{CLEAN_BASELINE.md,fingerprint.json}` |

### 12.2 wall 记录（实测）

| 段 | 实测 | 墙 | 结论 |
|---|---|---|---|
| selfcheck 正常跑（61 checks） | **0.098 s** | 60 s（代码级 watchdog） | 未超 |
| selfcheck `--negative-test`（27 变异） | **0.132 s** | 60 s | 未超 |
| E2-INDEP 盲核（首轮 + 复核 4 轮） | 单轮均 ≤ 6 min 契约内 | 6 min / 60 s 单步 | 未超 |

**自检结果**：`total=61 pass=61 fail=0`，`RESULT=PASS`；`NEGATIVE: 27/27 RED-OK`，`RESULT=PASS (every judgement can fail => discriminating)`。
**独立核对结果**：首轮 `INDEP=PASS`（14/14，6 条非阻断缺陷）→ 修正 → 第二轮 `REINDEP=FAIL`（1 PARTIAL：变异数口径）→ 修正 → 第三轮 `REINDEP=PASS`（3/3 FIXED，无回归）→ 第四轮 `REINDEP=FAIL`（诚实性冲突：头部宣称与本面并存支线的实跑不符）→ 修正 → **第五轮 `REINDEP=PASS`（2/2，无阻断项）**。

---

## 13. 与 `spec.md` 的映射（可回链）

| spec 条款 | 本文落点 |
|---|---|
| §4.1 15 字段 | §10 + `E2_prereg.json`（逐字段） |
| §4.2 阈值 manifest / 时序门 | §7（G1–G5）+ `threshold_source_plan` |
| §5.1 M1–M4 定义 | §3、§4（H1–H4） |
| §5.2 诚实边界 | §1.3、§9.2 |
| §5.5 判定式 | §4（H1–H4 门槛规则）+ `go_no_go.verdict_formulas` |
| §7.2 AEP 五不变量 | §3.1、§8.1 |
| §10.2 禁区 14 项 | §5.1（pristine）、§7（时序）、§8.3（禁摆设消融）、§9.2 |
| FC-13 / FC-28 | §10（prereg 15 字段 / verdict 独立 owner） |
| FC-26 / FC-27 | §3.1、§8.1 |
| `AGENTS §4.13 v46` / §4.16 | §6.1（墙 + 审批 + 六值）、§10（selfcheck 自带 watchdog） |
