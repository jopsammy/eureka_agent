# LEAF-M · C-AD-14 补测报告（preempt latency / slice budget / ratio；只测量）

- 日期：2026-11-16
- 角色：**GL-C / C-AD-14 补测叶（Leaf-M）**，叶；**只做测量**，不改门/产品、不判 PASS/FAIL、不宣称闭合
- `implementation = reference_loop (L4 mechanics; NOT wired product)`
- 语料：`open_index(0)` → `MemoryIndex`（cache_limit 100_000），upsert **10,000** 行（`seg000..seg099`，每组 100 行），schema 逐行 `validate=True`；corpus bytes = 5,370,000（`len(path)+512` per row）；构建 ~0.93–0.96 s
- 本报告不含任何 PASS/FAIL 判定；数字交 GL-C 写最终 md + 另一叶独立核验。

---

## 0. 定义引用（原文口径，未采信摘要）

- **四锚 C-AD-14**：`.trae/specs/f37-anchor-discovery/checklist.md:45` / `spec.md:482` / `topology.md:501`：
  `preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB`（**四项同时成立才可声明**）。
- **preempt**（`lifecycle-plan.md:491-492`、`L4_reconcile-multi.md:136-137/207/214`）：
  从**抢占触发**到**停在抢占点**的让路延迟；抢占点 = **每 64 files / 4 MiB / 1 s，三者先到**；门 `p95≤50ms`、次级 `max≤200ms`。
- **ratio**（`L4:209/214`、`lifecycle-plan.md:40/494`）：`injection_p95_during / injection_p95_idle`，门 `≤2.0`。
- **slice**（`L4:116-122/210/214`、`lifecycle-plan.md:479-485`）：后台对账**单片**预算 files `≤20,000`/片、bytes `≤64 MiB`/片、time 软 15s/**硬 20s**；**任一先到即 slice 结束**；门量 `slice_wall≤20s`。
- **RSS**：`<1GB`（`L4:135/214`）。
- **方向**：均为 `≤`（`C_AD_14_METRIC_ALIGNMENT.md` §1 已确认「`≥` 转述与原文不符」）；本探针**不改任何阈值**。

---

## 1. 参考循环实现说明（非产品接线）

产品**尚无** reconcile/preempt 循环接线。探针在**参考循环**上测量 L4 机制，代码见 `probe_cad14.py`：

- `reference_loop(items, work_rounds, event, check_files=64, check_bytes=4MiB, check_s=1.0)`：
  逐文件做受控轻工作（LCG 整数运算，`work_rounds` 由校准定到整轮 ~0.2s），累积 files/bytes；
  满足「每 64 files / 累计 4 MiB / 距上次检查 1 s」任一 → 检查 `threading.Event`；置位则记 `t_stop` 停止。
- 触发线程：`time.sleep` + 尾部 spin，按给定延迟 `perf_counter` 记 `t_trigger` 后 `event.set()`。
- `run_slices(...)`：逐文件处理后在**每文件边界**检查 files/bytes/wall 三预算，任一先到即结束当前 slice；游标续跑直到语料耗尽。
- 时间墙：脚本内 code-level wall（95 s）+ stall（30 s）+ `finally` 停止保镖线程；外层由 F40 适配器执行 120 s/300 s 墙。
- 无子进程、无窗口、无 PIPE；时间全部 `time.perf_counter()`。

**必须如实标注的边界**：`work_rounds`（M1/M2 gate：172）是校准出的**每文件合成轻工作**，不是真实 D2 探针成本；本探针测的是**机制语义（抢占点粒度、预算截断）**，不是产品吞吐。

---

## 2. M1 · preempt latency（参考循环 + 真抢占点）

- 20 轮独立循环 + 独立 Event；触发延迟从 `Uniform(5ms, 50ms)` 抽样（实测 min/max = **11.752 / 49.649 ms**，均落在请求区间内）。
- **器械自检（全通过）**：轮数=20；`event_set_in_run=20/20`（两系列）；`t_trigger < t_stop` 全部成立；每轮 `iters>0`（green 640–3072，red 10000）；样本数=20。

| 系列 | 抢占点粒度 | p50 (ms) | p95 (ms) | max (ms) | n |
|---|---|---:|---:|---:|---:|
| GREEN | 每 64 files / 4 MiB / 1 s | **0.8970** | **1.4982** | **1.7289** | 20 |
| RED（红先证对照） | 仅 slice 结束检查 | **154.5500** | **178.3953** | **191.9114** | 20 |

- **RED 说明**：同一 `work_rounds`、同一延迟序列，仅把检查粒度改为「只在循环末尾检查」→ 延迟≈循环剩余时长（~178ms p95），与 GREEN 相差 **>100×**，证明判据**非恒真、有区分力**。
- 门值（引用，不判定）：p95 `≤50ms`、max `≤200ms`。其余判定交 GL-C/独立核验。

---

## 3. M2 · slice budget（预算语义，不是单次调用墙）

| 场景 | slices_total | 首片 wall (ms) | 首片 files | 首片 bytes | 触发维度 |
|---|---:|---:|---:|---:|---|
| **gate_run**（files≤20000 / bytes≤64MiB / wall≤20s） | 1 | **208.3472** | **10000** | **5,370,000** | 无（语料耗尽，`reached_end=true`） |
| **sensitivity**（files 上限=1000；**gate 配置未改**） | 10 | 19.1879 | 1000 | 537,000 | `files` |

- gate_run 整轮 `round_wall_s = 0.2084`；单片远低于 20s 硬墙与 64 MiB 字节预算（语料 bytes 5.37MB）。
- sensitivity 为首片 1000 files × 10 片，展示**预算截断 → 多片**；明确标 `sensitivity (gate config unchanged)`。

**RED（两条对照，均证明预算判据有区分力）**：

1. **file budget**：合成放大到 **25,000** items →
   - 预算 ON（files≤20000）：首片 `slice_files=20000`，`slices_total=2`；
   - 预算 OFF（整轮一个 slice）：首片 `slice_files=25000`，`slices_total=1`；
   - `budget_off slice_files > 20,000` → 判据可区分。
2. **wall budget（机制演示，非 20s 门值）**：慢化循环（`work_rounds=577`，整轮 ~0.542s），demo 墙 `0.15s` →
   - 墙 ON：`slices_total=4`，首片 `slice_wall=150.03ms` / `files=2785`；
   - 墙 OFF：1 片 `slice_wall=542.01ms` / `files=10000`；
   - 结论：墙预算机制能截断；**demo 墙值 0.15s 不代表门值，门仍为 20s**。

**器械自检**：每片 `files>0`、`bytes>0`、`wall≥0`、`files_total=语料行数`；gate 与 sensitivity 的 `slice_caps` 已落盘；`budget_hit` 与 `reached_end` 逐片记录。

---

## 4. M3 · ratio（during/idle，双报 proxy/real）

- 后台：参考对账循环线程持续运行 **2.254 s**（`work_rounds=172/8=21`）；heavy 对照 **2.484 s**。
- 每 workload 25 样本，四 workload 轮转采样；`real = u0_injection_formatter.build_segment(..., max_items=500, validate=False)`；`real_validate_true_ok=true`（另用 `validate=True` 在 bounded 上验过一次真实 schema，通过）。
- bounded ids=100；full ids=10,000。

| workload | 标签 | idle p95 (ms) | during p95 (ms) | ratio | RED no-bg ratio | RED heavy ratio |
|---|---|---:|---:|---:|---:|---:|
| proxy_bounded（`range_query(scope='seg005')`） | **PROXY** | 0.1319 | 0.1832 | **1.3889** | 1.1001 | 1.8499 |
| proxy_full（`range_query()`） | **PROXY** | 5.2207 | 5.8030 | **1.1115** | 0.9085 | 1.2328 |
| real_bounded（`build_segment`, ids=100） | **REAL** | 0.4223 | 0.4156 | **0.9841** | 0.9751 | 1.0028 |
| real_full（`build_segment`, ids=10000） | **REAL** | 13.9782 | 29.8382 | **2.1346** | 1.0259 | 2.1725 |

- **复跑（第 2 次独立 M3，未挑选、两次都报）**：proxy_bounded=1.2004、proxy_full=1.2836、real_bounded=1.4997、real_full=**2.2404**；RED no-bg/heavy (real_full)=0.9552/2.0963。
- 读法（只描述，不判定）：bounded 段 ratio 在 ~1 附近；**full 段 `real` ratio 两跑稳定在 2.13–2.24**，`proxy` full 1.11–1.28——**proxy 与 real 不可互相替代**（与对齐文档 I-4 一致）。`real_bounded` 第 2 跑 1.50 属小绝对值噪声（0.38–0.57ms 量级）。
- **RED 说明**：no-bg 对照 ratio≈1（0.96–1.03）；heavy 对照 ratio 2.10–2.17 → ratio 可变化、判据**非恒真**。

---

## 5. RSS

| 场景 | 值 |
|---|---:|
| RSS case（build + proxy_full + real_full + gate slice 后） | **48.184 MB** |
| M1 进程峰值 | 44.594 MB |
| M3 进程峰值 | 48.180 MB |
| RSS before workloads（RSS case） | 44.895 MB |

`psutil` 可用（7.2.2），非降级读数。门值引用 `<1GB`（不判定）。

---

## 6. 四项同一口径表（供 GL-C 写入最终 md）

见 `FOUR_METRIC_TABLE.md`（与 `results.json` 同源）。摘要：

| 项 | 值 | RED |
|---|---|---|
| preempt p50/p95/max | 0.897 / 1.498 / 1.729 ms（n=20） | end-only：154.55 / 178.40 / 191.91 ms |
| slice gate wall/files/bytes | 208.35 ms / 10000 / 5,370,000（1 片，round 0.2084s） | file budget on=20000 vs off=25000 |
| slice sensitivity wall/files/bytes | 19.19 ms / 1000 / 537,000（10 片，file-capped） | wall demo on=150.03ms vs off=542.01ms |
| ratio proxy_bounded | 1.3889（PROXY） | no-bg 1.1001 / heavy 1.8499 |
| ratio proxy_full | 1.1115（PROXY） | no-bg 0.9085 / heavy 1.2328 |
| ratio real_bounded | 0.9841（REAL） | no-bg 0.9751 / heavy 1.0028 |
| ratio real_full | 2.1346（REAL） | no-bg 1.0259 / heavy 2.1725 |
| RSS | 48.184 MB | psutil=True |

---

## 7. UNDECIDABLE

- 本次**无** `UNDECIDABLE`：`results.json.undecidable = []`；real 路径 `validate=True` 可用（`real_validate_true_ok=true`）。
- 若按更严口径要求「ratio 必须用产品真实注入链路」——本探针 real 已用真实 `InjectionSegment` builder，但**对账后台仍是参考循环**，故整体 implementation 标签固定为 `reference_loop (NOT wired product)`；这不是 `UNDECIDABLE`，但**不能当产品已具备该循环**。

---

## 8. F40 六值（唯一入口）/ 证据路径

- 入口：`python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py --script <abs>\probe_cad14.py --script-arg=--case --script-arg=<M1|M2|M3|RSS> ... --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_CAD14_MEASURE"`
- **主轮 `run_20261116`**（M1/M2/M3/RSS 四 case）：`counts = {PASS:4, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`；各 case wall 6.213 / 4.654 / 7.241 / 1.570 s。
- **M3 复跑 `run_20261116_m3rep`**：`counts = {PASS:1,...}`，`exit_code=0`，wall 7.250 s。
- **MERGE `merge_20261116`**：`counts = {PASS:1,...}`，`exit_code=0`，wall 0.534 s。
- 证据根：`D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\preempt_slice\evidence_f40\{run_20261116, run_20261116_m3rep, merge_20261116}\`（每 case 含 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`）。
- 未使用 >30s 重活锁：四 case 均 <8s（无 1e6/1e7、无 >30s 磁盘重活），不触发全局重活锁；未跑 dev/live、未重启核/桥。

> 注：F40 `PASS` 仅表示「探针在墙内自然结束、exit 0」；**不代表 C-AD-14 四项判定**。

---

## 9. 实际写过的路径

仅写本叶授权写面 `test_reports\f37\drift\anchor-discovery\impl\wp08\preempt_slice\`：

- `probe_cad14.py`（探针）
- `results_M1.json` / `results_M2.json` / `results_M3.json` / `results_RSS.json`
- `results_M3_run1.json` / `results_M3_run2.json`（ratio 复跑，两次均保留）
- `results.json`（合并四指标）
- `FOUR_METRIC_TABLE.md`
- `LEAF_M_REPORT.md`（本文件）
- `evidence_f40\run_20261116\**`、`evidence_f40\run_20261116_m3rep\**`、`evidence_f40\merge_20261116\**`
- `__pycache__\`（py_compile 副产物）

未写：产品代码、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`、`storage.py`、`u0_anchor_index.py`。

---

## 10. 残留与失效条件

1. **参考循环 ≠ 产品接线**：preempt/slice 数字只证明 L4 机制语义与预算/抢占判据可区分，**不得暗示产品已具备该循环**。
2. **Python GIL 口径**：ratio 的 during 分子来自纯 Python 参考循环与 Python 注入路径争 GIL；`proxy` vs `real` 粒度敏感（full real 2.13–2.24 vs full proxy 1.11–1.28），bounded 段接近 1；**三档不能互相替代**。
3. **合成 work_rounds**：M1/M2 的每文件成本为校准 LCG 工作（rounds=172，整轮 ~0.175s），不是真实 D2 探针成本；抢占延迟绝对值随成本线性变化，机制判据（粒度/预算）不受影响。
4. **语料为合成 1e4 行**（body_hash 由 path 派生，无真实文件）；1e6/真实文件语料未跑。
5. **sensitivity/wall demo 非门值**：files=1000 是演示用；wall demo 0.15s 仅演示机制，门仍 20s。
6. **失效条件**：`u0_anchor_index.MemoryIndex` / `u0_injection_formatter.build_segment` 读面或 schema 变化、或产品接入真实 reconcile 循环后，本报告的 `implementation=reference_loop` 口径需重测。
7. 本叶**不宣称闭合**；交另一叶独立核验 + GL-C 汇总。
