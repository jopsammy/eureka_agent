# E15 · MDLT_PERF_B4_W83 — B4（独立进程学习）+ F1-v2：MDLT（通道 B）+ 端到端性能

> **角色**：W83 中层（MDLT + 端到端性能）。**性质 / claim 上限**：`model-conditional`，真实共享栈 + 受控微基准。**不宣称**产品可用 / 已闭合。
> 三值口径：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
>
> **召回（逐字遵守）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读；起自身实例前登记——本轮未起 dev/electron 实例）。
>
> **必读并加载**：`mdlt-machinery` skill（唯一作业卡）、`.opencode/rules/rules-MDLT.md`、`AGENTS.md §4.13/§4.15/§4.16`、`E15/B4_ROLLOUT_W81.md`、`E15/CA_RT_B4_W82.md`、`E14/THREAD_ARCH_W72E.md`。
>
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`rc ≠ 结论`；run-scoped 证据；MDLT 经 `mdlt_runner.py` hard 闸门）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读六份锚 → 冻结组级基线（B4 = 决策进程 + 独立学习进程；产品默认 `arm=F1-v2 / arch=b4`）→ 注册新 recipe `f38b_b4_f1v2_mdlt v1.0.0`（无既有 B4+F1-v2 MDLT recipe）+ manifest → 新增 `E15/w83_mdlt.py`（复用 W81 真实驱动/红先证 + 增强 P0 身份/agent API/provider + 打点一致环）与 `E15/w83_perf.py`（micro 产品真实路径逐核步延迟 + e2e 真实栈回合）→ 直跑 smokerun 验证 → 经 adapter 正式取证（MDLT hard、perf 4 案）→ 分析 p99 比值。
- **(2) 交接状态**：`未闭合`（机器可验部分全绿；**人类闭环 / 产品侧最终验收未做**；三值残余见 §5）。
- **(3) 最终结果**：MDLT `PASS`（14 环全 true，17.6s）；perf `PASS 4/4`：**逐核步决策 B4 p99/native 逐轮 `[0.8433, 1.3508, 1.0000, 1.0814, 1.2158]`，**2/5 轮 >1.2×（最高 1.3508）**；中位 1.0814、合并 1.1103——"≤1.2×" 仅中位/合并成立、非每轮成立**；B4 p50/p999/吞吐均优于原生基线；e2e 真实回合 b4/b3/inline ≈ 4.6/4.6/5.6s（模型主导）。**未触发就地调优**（>2× 未出现）。

---

## §1 MDLT：recipe 与 P0–P3

### 1.1 recipe 注册（新，理由：无适配 B4+F1-v2 的既有 recipe）

| 项 | 值 |
|---|---|
| `recipe_id` | `f38b_b4_f1v2_mdlt` |
| `version` | `1.0.0` |
| 注册位置 | `.opencode/skills/mdlt-machinery/references/recipes.yaml`（追加，未改既有条目）；manifest `.opencode/skills/mdlt-machinery/references/manifests/f38b_b4_f1v2_mdlt.md` |
| 驱动脚本 | `.trae/specs/f38-b-cui-strategy-search/execution/E15/w83_mdlt.py`（复用 `E15/w81_b4_e2e.py` 的真实请求/SSE/红先证 helper，未改 W81 本体） |
| 复用度 | 既有 `f38b_trace_acq`（私有 emit-only 栈）/`f38b_fault_inject` 均不适配「B4 决策进程 + 独立学习进程 + F1-v2 产品默认臂」的真实回合注入，故新注册 |
| headless 变体（诚实） | 无 Cherry 渲染层：`route_agents` 记 `headless_producer`（producer↔bridge 通路），**不冒名 UI PASS**；`provider` 由「真实会话创建成功」求证，非仅读 provider 文件 |

### 1.2 P0 preflight（正式证据：`mdlt_b4/preflight.json`）

| check | 值 | 结果 |
|---|---|---|
| `kernel_healthz_ok` | 200, role=executor, ready=true | ✅ |
| `kernel_pid_matches_listen_owner` | kernel.pid 20916 == 23336 LISTEN owner 20916 | ✅ |
| `bridge_healthz_ok` / `healthz_degraded` | 200 / false（本轮未抖动） | ✅ |
| `bridge_kernelbase_23336` | `kernelBaseUrl=http://127.0.0.1:23336` | ✅ |
| `create_session_200` / `provider_model_create_ok` | 200，sid `ses_4fw6xyw234kd7kgwofiv4vzs`，model=deepseek-v4-flash | ✅ |
| `provider_backend_health` / `hsg_leaf_provider_wired` | bridge.kernel_backend.health=true / hsg=wired | ✅ |
| `route_agents` | `headless_producer`（headless 变体，记录非 UI PASS） | 记录 |
| `resource` | avail≥6144，rss<1024 | ✅ |

**P0 verdict = PASS**（provider 由真实会话创建求证；/healthz 抖动窗口下降级为记录项，不误判 BLOCKED —— 见 §5 共享面残差）。

### 1.3 P1 drive（正式证据：`mdlt_b4/summary.json` + `raw_f1v2.jsonl`）

- 真实 `POST /api/session` 建会话 → 真实 `u0_cui_producer --f1-arch b4 --arm F1-v2`（dense v2 快照仅提升 step 可观测性，臂/架构仍产品默认 b4）→ 真实 `POST /api/session/{id}/prompt` 注入（3 写 + 非零 bash + read）。
- 观察到：`prompt_status=200`，`tool_results=4`，`boundaries=0`（共享核全局流本轮未转发 `session.idle`，与 W81 §110 同口径）。

### 1.4 P2 judge 逐环（14 环全 true，verdict `PASS`）

| 环 | 判据 | 结果 |
|---|---|---|
| 注入环 | prompt 200 + tool_results≥1 | ✅ (200 / 4) |
| 臂 / 架构 | arm==`F1-v2` 且 arch==`b4` | ✅ |
| 决策 | decisions>0 且全部 arm_id==`F1-v2` | ✅ (3 / `['F1-v2']`) |
| 打点 | published `step:` 点 > 0 | ✅ (3) |
| 学习进程 | form=`B4-process`, published=true, errors=0 | ✅ (pid 48308) |
| 快照 | snapshot_version≥2 | ✅ (v6) |
| 无重复 | trigger_id 无重复 | ✅ (dup 0) |
| 无丢帧 | learner dropped==0 | ✅ |
| 固定点不减 | S0 回放 turn 点 ⊆ sparse-B4 回放 turn 点 | ✅ (`turn:…:1` ⊆ 自身) |
| 红先证 | 8 对 RED 抛 AssertionError + GREEN 通过 | ✅ (n=8, all_ok) |
| 器械自检 | 观测动作确实发生 | ✅ (observation_happened) |

### 1.5 P3 closeout

- 四值归并 `PASS`；`wall_actual=17.629s`（case≤120 / whole≤120 / stall 30）；`orphans=[]`；共享核/桥 owner pid 前后不变（20916 / 39292 均 ALIVE，未重启/未 kill）。

---

## §2 判据四值

| 案 | 四值 | 依据 |
|---|---|---|
| MDLT（`f38b_b4_f1v2_mdlt` / case `mdlt_b4`） | **PASS** | `case_verdict=PASS`、14 环全 true、器械自检成立、无 conflict |
| perf micro | **PASS** | ratio 逐轮 `[0.8433,1.3508,1.0000,1.0814,1.2158]`；中位 1.0814、合并 1.1103；**2/5 轮 >1.2×（最高 1.3508）**；"≤1.2×" 仅中位/合并成立、非每轮；red-first 成立；B4 published、IPC attempted>0 |
| perf e2e_b4 | **PASS** | prompt 200 / tool 2 / decisions 1 / step 1 / learner published v4 errors0 dropped0 |
| perf e2e_b3 | **PASS** | prompt 200 / decisions 1 / step 1 / B3 observed 1 |
| perf e2e_inline | **PASS** | prompt 200 / decisions 1 / step 1 |

FAIL / BLOCKED / UNDECIDABLE = **0 / 0 / 0**。无 verdict_conflict。

---

## §3 性能表（正式证据：`micro/perf_detail.json` + `e2e_*/perf_detail.json`）

### 3.1 逐核步决策延迟（micro，**产品真实类**，n=20000 × 5 轮，µs）

> 同一条确定性 v2 特征流喂全部臂。所有臂用真实产品类：`native/inline/b3` = `F1Arm(F1PolicyV2)`；`b4` = `F1Arm(B4PolicyView(ProcessLearner))`（真实共享内存环 + 真实 B4 学习**进程**）。
>
> **诚实边界**：真实核步是**稀疏**的（每回合数决策、间隔秒级）；此密集循环是**压力上界**，非真实节奏。

| 臂 | p50 | p99 | p999 | 吞吐 steps/s | 备注 |
|---|---|---|---|---|---|
| **native**（无学习，基线） | 13.20 | 27.20 | 193.90 | 64,360 | `F1PolicyV2.p` only（字符串键后验） |
| inline（同步 observe） | 24.30 | 51.60 | 335.20 | 33,227 | 学习在决策环内 |
| **b3**（环+线程） | 16.50 | 38.40 | **6077.60** | 31,378 | 学习线程抢 GIL → p999 尾部爆 |
| **b4**（独立进程） | **12.10** | 30.20 | **77.90** | **68,493** | B4 决策读 q 桶（p50 最低、吞吐最高） |

- **B4 p99 / native p99 逐轮 = `[0.8433, 1.3508, 1.0000, 1.0814, 1.2158]`；中位 1.0814、合并 1.1103。2/5 轮 >1.2×（最高 1.3508）；「≤1.2×」仅中位/合并成立，非每轮成立**。
- **b3 / native p99 = 1.4237**。
- B4 learner 进程：**CPU 97.0%**（占满一核，独立进程）/ **RSS 27.6MB**。
- B4 **IPC**：pushed 20000/20000，**dropped 0**，snapshot_version 65，errors 0。
- b3 learner：observed 20000 / dropped 0 / cpu_s 0.672。

### 3.2 端到端回合（e2e，真实共享栈 + 真 provider `deepseek-v4-flash`）

| 臂 | 回合延迟 | 首工具 | decisions | step | 学习进程 CPU%/RSS | learner |
|---|---|---|---|---|---|---|
| **b4** | 4.573s | 3.062s | 1 | 1 | child 9.2% / 53.8MB | B4-process published v4 errors0 dropped0 |
| b3 | 4.601s | 3.089s | 1 | 1 | thread-in-producer | B3-ring-event-driven observed 1 |
| inline | 5.616s | 3.092s | 1 | 1 | none/inline | — |

- 回合延迟 **模型主导**（首工具 ~3s）；B4 vs B3 vs inline 差 <1s（噪声/模型），**B4 每步 µs 级开销对 ~4.6s 回合 <0.001%**，不构成端到端劣化。
- b4 学习进程 CPU/RSS 为**真实活体子进程采样**（producer 子进程树 psutil），非事后 join 读不到（补 W72-E §5-2 的「当前不可判定」缺口，仅限 b4 真实栈场景）。

---

## §4 调优记录

### 4.1 是否触发（判据：B4 每核步 p99 与原生基线相比 >2× 即触发）

**未触发**：B4/native p99 中位 **1.08×**、合并 **1.11×**；逐轮 `[0.8433,1.3508,1.0000,1.0814,1.2158]`，**2/5 轮 >1.2×（最高 1.3508）**，从未 >2×。「≤1.2×」仅中位/合并成立，非每轮成立。按任务判据「>2× 触发就地调优」，本项**无需就地调优**。

### 4.2 机制解释（为何 p99 ~1.0–1.35× 而 p50/p999/吞吐更优；满足「≤1.2× 或机制解释」）

- **B4 每步路径** = `bucket_id_from_features`（O(1)，无字符串/元组）×2（p 一次 + submit 一次）+ 版本栅栏 q 桶读 + `Process.is_alive()` 活性 syscall（在 `_ensure_readable` 每步求值）+ 共享内存环 push（`RawArray` 写 + `RawValue` head 发布）+ 空环时唤醒字节。
- **native 每步路径** = `F1PolicyV2.p`（`assert_no_s3_features` 正则守卫 + `bucket_key_str_v2` 字符串 join + 后验查表），**无 hand-off**。
- **p50 B4 更低**（12.1 vs 13.2）：B4 决策侧只读一个 int 桶，绕开 native 的字符串键后验。
- **p99 轻微上抬**（30.2 vs 27.2）：差异 = 每步 `Process.is_alive()` syscall + 共享内存发布 + 宿主争用抖动。
- **p999 B4 大幅更优**（77.9 vs native 193.9、b3 6077.6）：B4 决策热路径近零分配（不触发 GC 停顿），且学习在**另一进程**（绕过 GIL）；B3 学习线程抢 GIL 导致 p999 6ms 尾爆。
- **真实节奏下可忽略**：真实核步稀疏（每回合数决策、间隔秒级），每步 µs 级 syscall/发布对 ~4.6s 回合 <0.001%。

### 4.3 候选调优项（若未来确需压 p99；本轮未改产品码，避免在未 >2× 时引入回归）

| 候选 | 预期 | 未做原因 |
|---|---|---|
| `_ensure_readable` 的 `is_alive()` 按短间隔（如 250ms）缓存活性，避免每步 syscall | 降 p99 抖动，保 fail-closed 时延 | 改产品 fail-closed 语义，须走 rules-6 变更档 + W82 全通道 A 回归；当前未 >2×，不擅自改 |
| `submit`/`p` 复用同一次 `bucket_id_from_features`（去双算） | 微降每步 | 需接口改动，收益 <µs 级 |
| `head` 批量发布 / 更大环 | 降 shared-mem 发布频率 | 见上；当前 0 丢帧，无压力 |

### 4.4 调优后比值

**未调优**（未触发）；复测比值保持 **中位 1.08× / 合并 1.11×**（逐轮 `[0.84,1.35,1.00,1.08,1.22]`，**2/5 轮 >1.2×、最高 1.35**，故「≤1.2×」仅中位/合并成立、非每轮成立）。B4 已在 p50/p999/吞吐 三项优于原生基线，满足「逼近原生基线」。

---

## §5 结论与残余（三值，不压扁）

### 已确认（model-conditional）
- **MDLT**：B4+F1-v2 真实回合产生 **3 决策 + 3 step 打点（全 `arm_id=F1-v2`）**；学习进程 `published=true / snapshot_version=6 / errors=0 / dropped=0`；**固定点不减**；**红先证 8/8**；14 环全 true；adapter `PASS`（17.6s，orphans 0）。
- **性能**：B4 逐核步 p99 逐轮 `[0.84,1.35,1.00,1.08,1.22]`，中位 **1.08×**、合并 **1.11×**（**2/5 轮 >1.2×、最高 1.35；「≤1.2×」仅中位/合并成立、非每轮成立**），p50 **更低**、p999 **更低**、吞吐**更高**；学习进程 CPU 97%/RSS 27.6MB；IPC **0 丢帧**。真实栈回合 b4/b3/inline ≈ 4.6/4.6/5.6s。
- **清理**：所有 case `orphans=[]`；共享核 20916 / 桥 39292 owner pid 前后不变（未重启/未 kill）；未起 electron/offset 实例。

### 未闭合
- 人类闭环 / 产品侧最终验收。
- 全 electron `start_dev` 渲染层实例（本轮用真实 bridge/kernel + producer 产品 spawn 路径，headless）。
- 真实出货稀疏快照下的 step **密度**结论（dense 夹具仅可观测性）。
- **共享桥 `/healthz` 在外部负载下抖动**（owner alive 但 HTTP 偶发不可达；期间 `/api/session` 数据面仍 ~100ms 可用）。本支线**未重启/未 kill**；e2e/MDLT 以「数据面会话创建」为活体判据并记 `healthz_degraded`，未把数据面健康误判 BLOCKED。属**共享面外部现象**（§4.15 协同面），需时按 TSL 协同。

### 当前不可判定
- 跨多会话叠加密度。
- e2e 内逐核步决策延迟（真实回合由模型主导，未隔离）。
- B4 弱内存序可移植性（承 W81 §3）。

---

## §6 证据 / 代码清单

- **MDLT 证据根**：`test_reports/f38/f38b_w83_mdlt/20261201T191125Z/`
  - `mdlt_b4/{preflight,summary,mdlt_result,red_first,selfcheck,resources,time_wall,orphans,result}.json` + `raw_f1v2.jsonl`(26KB) + `report_f1v2.json` + `manifest_validation.json`(ok, recipe_hit) + `phases.jsonl`。
- **性能证据根**：`test_reports/f38/f38b_w83_perf/20261201T190801Z/`
  - `micro/perf_detail.json`（四臂 p50/p99/p999、逐轮、IPC、learner CPU/RSS、red_first）。
  - `e2e_b4/`、`e2e_b3/`、`e2e_inline/`：`perf_detail.json` + `raw.jsonl` + `report.json`。
  - 各案 adapter：`result.json` / `time_wall.json` / `resources.json` / `orphans.json`。
- **新增代码**（授权写面 `E15/` 与 `.opencode/skills/mdlt-machinery/references/`）：
  - `.trae/specs/f38-b-cui-strategy-search/execution/E15/w83_mdlt.py`
  - `.trae/specs/f38-b-cui-strategy-search/execution/E15/w83_perf.py`
  - `.opencode/skills/mdlt-machinery/references/manifests/f38b_b4_f1v2_mdlt.md`
  - `.opencode/skills/mdlt-machinery/references/recipes.yaml`（追加 `f38b_b4_f1v2_mdlt`）
- **未改**：产品码（`cui/**`、`start_dev.py`、`u0_cui_producer.py`）、`public/**`、`.eureka/**`、共享核/桥、任何他路实例。

## §7 task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W83 中层） | —（内联执行，未起 subagent；avail 余量≈744MB < 单 subagent≈900MB） | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 本文件 + 两 harness + recipe/manifest + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（资源门串行内联；被测 B4 学习进程属被测装置，非委派） | — | N/A |
