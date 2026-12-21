# E2 · H-T-M-1（A1 写路径自注册 + A4 有界基线 + ≤4KB 头探针 + SQLite/MMR/roaring）findings

- 角色：叶 E2（H-T-M-1 最小模型），单闭合交付；不宣称整体（exp3 三方对比）闭合。
- 日期：2026-11-13
- 写面：`exp3/adapters/htm1.py`、`exp3/e2_htm1/**`、`exp3/tmp/**`；共享基线 `exp3/_harness/{common3,corpus3,runner3}.py` **只读未改**。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。v1 运行 approval-ref = `exp3-plan.md#5 (GL-CUI frozen: case<=120s whole<=300s)`；**v2 重跑 approval-ref = `GL-CUI exp3 E2 rerun`**，均 `--approved-overrun`。

---

# v2（fixture 修复后，2026-11-13）—— 正式数字

## v2-0. 为什么必须重跑（D-T3 fixture 顺序缺陷）

- 旧 runner3 在 `build_baseline()` **之前**调用 `corpus3.make_changes()`：稳态实例的基线已经包含变更（adds 已在、deletes 已消失、modifies 已改），随后 `apply_changes()` 只是**幂等重放**——`anchor_map` 在 apply 之前就已经正确，事件驱动系统的"真实增量发现"被掩盖。
- 因此 **v1 的 steady/processed/recall 不能作为 H-T-M-1 的增量证据**，仅保留作留痕（`*_v1_fixture_defect.json`、`runs/v1_*/**`）。v1 的具体失效面：
  1. `after_change` 正确性在 apply 前已成立（无法证明 apply 真的把状态从"变更前"推进到"变更后"）；
  2. delete 语义未被真实执行（行在基线里本就不存在，DELETE 是 no-op）；
  3. add 语义变成"重读已存在文件"；
  4. MMR root 不变（重放相同 leaf hash / 新增叶子早已在基线里）；
  5. 结构上稳态实例的 `baseline_entries` 会等于"变更后锚点数"（anchors+adds−deletes），而非 `corpus.anchors`。
- 修复后顺序：**干净基线 → 盘面变更 → 计时 `apply_changes`**；runner 并把 `baseline_info` / `apply_info` 透传到 metrics。本叶新增两条**顺序自检**（见 v2-4）。

## v2-1. 四值

| size | 承担 case（v2） | 四值 | system_verdict |
|---|---|---|---|
| 100 | `runs/size100` | **PASS** | MEETS（3 Δ × 3 repeat） |
| 1000 | `runs/size1000` | **PASS** | MEETS |
| 10000 | `runs/size10000`（d1/d10/d100 三 case，合并） | **PASS** | MEETS |

无 BLOCKED / UNDECIDABLE / STALL / TIMEOUT；9/9 运行 `status=PASS`、`system_verdict=MEETS`。

## v2-2. 新数字（median，3 repeat；Δ = 实际生效变更数）

### size=100（100 文件 / 60 锚点）

| 请求 Δ | **实际 Δ** | baseline_s | steady_s | processed | storage B | RSS base/steady MB | qa med/p95 | qp med |
|---|---|---|---|---|---|---|---|---|
| 1 | 1（modify） | 0.0755 | **0.0049** | 1 | 32,768 | 26.65 / 27.11 | 56/135 µs | 42 µs |
| 10 | 10（6m+2a+2d） | 0.0563 | 0.0125 | 10 | 32,768 | 27.49 / 27.37 | 62/148 µs | 54 µs |
| 100 | **60**（36m+12a+12d；被锚点数 clamp） | 0.0572 | 0.0262 | 60 | 32,768 | 27.89 / 27.96 | 58/180 µs | 63 µs |

### size=1000（1000 文件 / 513 锚点）

| 请求 Δ | **实际 Δ** | baseline_s | steady_s | processed | storage B | RSS base/steady MB | qa med/p95 | qp med |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.4814 | **0.0061** | 1 | 196,608 | 28.03 / 29.63 | 55/91 µs | 52 µs |
| 10 | 10 | 0.3774 | 0.0136 | 10 | 196,608 | 29.48 / 29.88 | 56/116 µs | 53 µs |
| 100 | 100 | 0.3557 | 0.0517 | 100 | 200,704 | 29.95 / 29.73 | 64/94 µs | 67 µs |

### size=10000（10000 文件 / 5013 锚点）

| 请求 Δ | **实际 Δ** | baseline_s | steady_s | processed | storage B | RSS base/steady MB | qa med/p95 | qp med |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 3.9904 | **0.0045** | 1 | 1,818,624 | 41.06 / 51.45 | 33/60 µs | 32 µs |
| 10 | 10 | 3.3723 | 0.0094 | 10 | 1,818,624 | 41.63 / 51.30 | 40/61 µs | 36 µs |
| 100 | 100 | 3.0627 | 0.0491 | 100 | 1,822,720 | 41.51 / 51.37 | 50/76 µs | 57 µs |

- **Δ=1 仍是 ~5 ms 量级**：4.9 / 6.1 / 4.5 ms（三个 size）——与 v1（5.5/5.1/4.7）同量级；修复没有改变"单条变更成本"，只让大 Δ 的真实工作暴露出来。
- **Δ=100 全量真实执行**：N=1000/10000 均 processed=100；N=100 因锚点仅 60 被 clamp 到 60（`corpus3.make_changes` 的 `min(k, len(anchor_paths))`），本表标"实际 Δ=60"。
- Δ=100 稳态成本 26 / 52 / 49 ms（v1：28 / 34 / 32 ms）——v2 更高正是因为在干净基线上真正做了 add/delete（含 MMR 追加/墓碑与位图更新）。
- 正确性：`missing=0 extra=0 path_mismatch=0 recall=1.0 precision=1.0`，9/9（期望锚点 60 / 513 / 5013）。
- baseline 单文件：100→755 µs（含首调）、1000→355–481 µs、10000→306–399 µs。
- 存储：328 B/文件（100）→196–201 B（1000）→182 B（10000）；查询随 N 基本持平（33–67 µs 中位，p95 ≤180 µs）。

## v2-3. 旧新对比（同口径 median）

| size | 指标 | v1（fixture 缺陷） | v2（修复后） | 判读 |
|---|---|---|---|---|
| 100 | steady Δ1 / Δ100 | 5.5 / 27.6 ms | 4.9 / 26.2 ms | Δ1 同量级；Δ100 基本持平（小 N） |
| 1000 | steady Δ1 / Δ100 | 5.1 / 33.5 ms | 6.1 / 51.7 ms | **Δ100 +54%**：真实 add/delete 生效 |
| 10000 | steady Δ1 / Δ100 | 4.7 / 32.2 ms | 4.5 / 49.1 ms | **Δ100 +52%**：同上 |
| 10000 | processed Δ1/Δ10/Δ100 | 1 / 10 / 100 | 1 / 10 / 100 | 计数不变（`len(changes)`），但语义由"重放"变"真实应用" |
| 100 / 1000 / 10000 | recall / precision | 1.0 / 1.0 | 1.0 / 1.0 | 均满——v1 的满分是"基线已含变更"造成的假通过 |
| 1000 | baseline_s | 0.264–0.333 | 0.356–0.481 | 系统负载波动（见 I/O 噪声）；非算法变化 |
| 全 size | MMR root 变化 | 重放同 hash → 不变 | **每 Δ 都变**（Δ1 也变） | 顺序自检的关键差异（见 v2-4） |

> v1 的 recall/precision 满值不可用作"增量正确性"证据；v2 中它才是"从干净基线出发、由 Δ 推进到期望映射"的结果。

## v2-4. 新增自检（顺序 + Δ 真实性）

runner 修复后透传 `metrics.baseline_info` / `metrics.apply_info`；本叶在其上新增两条顺序自检（`run_case.py` → `e2_extra.per_delta[].selfcheck`）：

| 自检 | 判据 | 证据（v2） |
|---|---|---|
| `baseline_entries_eq_corpus` | 稳态实例的 `baseline_info.entries == corpus.stats.anchors` ⇒ 基线建在**干净**语料上 | 60/60、513/513、5013/5013，全 True |
| `order_adds_absent_at_baseline` | 每条 add 的 anchor_id/path 在基线快照中**不存在**（`adds_absent_at_baseline == add_changes` 且 `adds_present_at_baseline == []`） | 100: 0/0、2/2、12/12；1000: 0/0、2/2、20/20；10000: 0/0、2/2、20/20 |
| `mmr_changed_by_delta` | `apply_info.mmr_root != apply_info.order_check.mmr_root_before`（Δ 真的动了索引） | 9/9 True；例：N=10000 基线 `73990bdd…` → Δ1 `63b3eaf4…`、Δ10 `0b88f2ab…`、Δ100 `ba1c7d89…` |
| `processed_equals_effective_changes` | `processed_files` 三次 repeat 均 == `sum(change_ops)` | 9/9 True（1/10/60 · 1/10/100 · 1/10/100） |

> 上述三条顺序判据在 v1 装置上**会红**（基线含变更 ⇒ `baseline_info.entries` 偏大、add 的 anchor 已存在、MMR root 重放不变）。这是逻辑反事实判断：v1 结果文件生成时 runner 尚未透传 `baseline_info/apply_info`，无法在旧产物上复算，故此处仅作判据设计说明，不宣称实测。

## v2-5. 红先证（全部重跑）

| 判据 | 红侧（必须 AssertionError） | 绿侧 | v2 结果（9/9） |
|---|---|---|---|
| `delta_processed_is_one_not_N` | Δ=1 时 `processed == N` | `processed == 1` | True/True/True |
| `dropped_delta_detected` | 只喂 `changes[:-1]` 后 `missing == 0` | `missing > 0`（实测 `['AD-RED-MISS-B']`） | True/True/True |
| `probe_4kb_blindspot` | `late_seen == True` | `early_seen and not late_seen` | True/True/True |
| `expected_map_non_tautological` | 删一个期望项后断言相等 | 期望非空 | True/True/True |

## v2-6. 器械自检与资源

- F40：全部 `wall_trigger=natural_exit`、`wall_violation=false`；wall = 5.3 s（100）/ 25.4 s（1000）/ 76.0 + 69.4 + 66.6 s（10000，case 墙 120 s；整轮 212.1 s ≤300 s）。
- `avail_mb_min` 9.0–9.8 GB（下限 6 GB）；child RSS 峰值 35.4 / 37.5 / 58.9 MB（限 1 GB）；`orphans=[]`（三 size）。
- runner selfcheck `baseline_ran` / `delta_correctness_oracle` 9/9 True；`entry_matches_corpus_all` 9/9 True。

## v2-7. 复跑命令（F40）

```powershell
$rc="D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp3\e2_htm1\run_case.py"
$base="D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp3\e2_htm1"
# 100 / 1000：单 case 三 Δ
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script $rc --script-arg --size --script-arg 1000 `
  --script-arg --deltas --script-arg 1,10,100 --script-arg --repeat --script-arg 3 `
  --script-arg --deadline --script-arg 105 --case-timeout-s 120 --whole-timeout-s 300 `
  --approved-overrun --approval-ref "GL-CUI exp3 E2 rerun" --evidence-dir "$base\runs\size1000"
# 10000：3 case（d1/d10/d100）→ merge_results.py 汇总
```

---

# v1（fixture 顺序缺陷，**作废留痕**）——以下数字不再作为交付依据

> v1 产物已复制为 `result_*_v1_fixture_defect.json`、证据目录 `runs/v1_size{100,1000,10000}/**`；正文保留便于新旧对比与缺陷影响评估。

## 0. 结论（四值）

| size | 承担 case | 四值 | system_verdict | 说明 |
|---|---|---|---|---|
| 100 | `runs/size100` | **PASS** | MEETS | 3 delta × 3 repeat 全绿 |
| 1000 | `runs/size1000` | **PASS** | MEETS | 同上 |
| 10000 | `runs/size10000`（3 case：d1/d10/d100） | **PASS** | MEETS | 每 case ≤71.3s，合并为 `result_10000.json` |

- 9 个 (size,delta) 运行全部 `status=PASS`、`system_verdict=MEETS`；无 BLOCKED / UNDECIDABLE / STALL / TIMEOUT。
- 正确性（`after_change` 与 `baseline` 两组）：`missing=0 extra=0 path_mismatch=0 recall=1.0 precision=1.0`，全 9 例成立（期望锚点数 = 60 / 513 / 5013）。

## 1. 逐 size 关键数字（median，3 repeat）

### size=100（语料 100 文件 / 60 锚点；probe 命中 60，全文解析 60，读 367,225 B）

| Δ | baseline_s | steady_s | processed | storage B | RSS base/steady MB | query_anchor med/p95 | query_path med |
|---|---|---|---|---|---|---|---|
| 1 | 0.0566 | 0.0055 | 1 | 32,768 | 25.79 / 26.31 | 59 µs / 105 µs | 49 µs |
| 10 | 0.0536 | 0.0080 | 10 | 32,768 | 26.41 / 26.44 | 45 µs / 74 µs | 56 µs |
| 100 | 0.0667 | 0.0276 | **60**（见 §5-②） | 32,768 | 27.15 / 26.88 | 66 µs / 239 µs | 69 µs |

### size=1000（1000 文件 / 513 锚点；probe 命中 513，全文解析 513，读 3,989,409 B）

| Δ | baseline_s | steady_s | processed | storage B | RSS base/steady MB | query_anchor med/p95 | query_path med |
|---|---|---|---|---|---|---|---|
| 1 | 0.3124 | 0.0051 | 1 | 196,608 | 27.43 / 28.72 | 54 µs / 90 µs | 61 µs |
| 10 | 0.2635 | 0.0086 | 10 | 196,608 | 28.68 / 29.02 | 44 µs / 114 µs | 48 µs |
| 100 | 0.3334 | 0.0335 | 100 | 196,608 | 29.82 / 29.29 | 41 µs / 66 µs | 44 µs |

### size=10000（10000 文件 / 5013 锚点；probe 命中 5013，全文解析 5013，读 40,329,726 B ≈ 4.03 KB/文件）

| Δ | baseline_s | steady_s | processed | storage B | RSS base/steady MB | query_anchor med/p95 | query_path med |
|---|---|---|---|---|---|---|---|
| 1 | 2.9696 | 0.0047 | 1 | 1,818,624 | 40.60 / 50.22 | 51 µs / 104 µs | 58 µs |
| 10 | 3.1660 | 0.0085 | 10 | 1,818,624 | 40.37 / 50.62 | 40 µs / 93 µs | 37 µs |
| 100 | 3.0899 | 0.0322 | 100 | 1,818,624 | 40.52 / 50.31 | 32 µs / 56 µs | 41 µs |

- baseline 单文件成本：100→566 µs（含首调固定开销）、1000→312 µs、10000→297 µs（≈ 线性、无超线性）。
- storage：328 B/文件（N=100，含 4KB 页分配）→ 197 B（1000）→ 182 B（10000）。
- 查询随 N 基本持平（41~66 µs，p95 ≤239 µs）：SQLite `anchor_id` 索引 + 主键点查，符合 O(1) 预期；p95 长尾为 OS 页缓存抖动。

## 2. Δ 与 N 解耦证据

- 同一 N=10000 下：`processed_files` = 1 / 10 / 100 严格等于**生效变更数**（`change_ops` 求和），与 N（10000 文件 / 5013 锚点）无关。
- 时间解耦：N=10000、Δ=1 → steady 4.7 ms vs baseline 2970 ms = **632×**；理论 `N/Δ = 10000`。
- 增量斜率：steady 4.7 ms（Δ1）→ 8.5 ms（Δ10）→ 32.2 ms（Δ100），即 0.85 / 0.32 ms/变更（批量提交摊薄）；**无 N 项增长**。
- 结构证据：`apply_changes` 代码路径不调用 `os.walk` / 全库 stat（仅对 change 内的 path 做一次同句柄读）；runner 的 `processed_files` 样本三次 repeat 分别恒为 1/10/100（`samples.processed_files`）。
- 机器判据（`run_case.py` 追加的 `e2_extra`）：`processed_equals_effective_changes_all = true`（3 size 全成立）；`entry_matches_corpus_all = true`（60/513/5013）。

## 3. ≤4KB 头探针：适用范围与盲区（判据）

- **实现**：单次 `open('rb')`，先读 4096 B；`b"```anchor-header"` 命中才继续读剩余字节并解析 claim id；非命中文件不继续读（有界 I/O），`body_hash = sha256(前 4KB)`、`hash_kind='probe'`；命中文件读全文，`body_hash = sha256(去 header 后正文)`、`hash_kind='body'`。
- **生效范围（实测）**：N=10000 时 5013 命中 → 5013 次 JSON 解析；4987 个非锚点文件只读 4KB、零解析。探针省的是 **JSON 解析与全文读取**，不省 `os.stat` 与 4KB 读。
- **主语料无盲区**：`corpus3.build` 的 header 一律前置（`_header(...) + body`），所以主语料所有锚点 header 均在文件头 ≤4KB 内——**主语料未埋盲区**，判据 = `corpus3._header` 拼装顺序 + probe 命中率 5013/5013（锚点数）。故主结果不含探针漏检。
- **盲区判据（红先证 c）**：另建 2 文件小语料，`early.md` header 在偏移 0、`late.md` 前置 5000 B 填充 → `early_seen=true, late_seen=false, probe_hits=1` → 4KB 之后的 header 确实探不到，**该盲区真实存在**（三 size 各证一次）。
- **附带盲区（设计取舍，需在报告标注）**：非锚点文件的 `body_hash` 只覆盖前 4KB；其后内容漂移不被 hash 感知，仅靠 `mtime_ns/size`。对"无 claim 的普通文件"这是有界 I/O 的代价，不是正确性缺陷（锚点文件走全文 body hash）。

## 4. 红先证（每案两跑制，`common3.expect_assertion_error` 取证）

| 判据 | 红侧（必须 AssertionError） | 绿侧 | 结果（3 size × 3 Δ 全同） |
|---|---|---|---|
| `delta_processed_is_one_not_N` | Δ=1 时 `processed == N` | `processed == 1` | red_ok=True / green_ok=True / non_tautological=True |
| `dropped_delta_detected` | 只喂 `changes[:-1]` 后 `missing == 0` | `missing > 0`（实测 `missing=['AD-RED-MISS-B']`） | True / True / True |
| `probe_4kb_blindspot` | `late_seen == True` | `early_seen and not late_seen` | True / True / True |
| `expected_map_non_tautological`（runner 通用） | 删一个期望项后断言相等 | 期望本身非空 | True / True / True |

- 红先证 (a) 的 Δ=1 用「对既有锚点文件发一条 modify change（内容不变，只读）」构造，证明的是**处理计数只随 Δ**，不依赖落盘内容真的变化。
- 红先证 (b) 用**独立 mini 语料**（28 文件，copy2）而非全量副本：基线后再写入 `AD-RED-MISS-A/B`，只喂 A → `missing=[B]`，证明"漏一个 Δ"可被判据抓住；该 mini 语料使红先证在 3 size 上均为亚秒级，不占 case 墙。
- 全部红/绿成对成立 ⇒ 判据非恒真、非恒假。

## 5. 器械自检

1. **观测动作发生性**：`runs/*/…/time_wall.json` 全为 `wall_trigger=natural_exit`、`wall_violation=false`，`wall_actual` 4.7 / 22.1 / 71.3 / 65.5 / 56.6 s（case 墙 120 s，整轮 193.4 s ≤300 s）——被测进程确实跑完而非空转。
2. **锚点命中数 > 0**：每 size 的 `baseline_entries` = 60 / 513 / 5013，与 `corpus.stats.anchors` 一致（`entry_matches_corpus_all=true`），不存在"命中 0 却报绿"。
3. **探针自检**：`probe_hits = full_parses = 锚点数`（60/513/5013），且盲区演示 `probe_hits=1`（2 文件中仅 early）——探针的命中/不命中两侧都有观测证据。
4. **runner 自带 selfcheck**：`baseline_ran=true`、`delta_correctness_oracle=true`（9/9）。
5. **资源/清理**：`resources.json` child RSS 峰值 34.4 / 36.8 / 57.7 MB（限 1 GB）；`avail_mb_min` 16.1 / 16.4 / 13.5 GB（下限 6 GB）；`orphans.json` 三 size 均 `orphans: []`。
6. **器械自检失败即不可判定**：本次未出现"动作未发生"或"命中 0"情形；无 `UNDECIDABLE` 判决。

## 6. I/O 噪声

- baseline 三次 repeat 的离散度：N=10000 d1 `[3.209, 2.935, 2.970]`（约 ±5%）、d10 `[3.132, 3.166, 3.554]`、d100 `[3.090, 2.987, 3.207]`——受 page cache 与 Windows Defender 文件扫描影响，量级稳定、尾部 ±10%。
- N=100 的 baseline（0.0566 s）含 SQLite 建表/首调固定开销，与 N=1000（0.312 s）不可直接做单文件线性比（100 档只做量级参考）。
- steady 为亚 10 ms 量级时相对抖动大（N=10000 Δ=1：`[6.7, 4.7, 4.3]` ms，约 ±25%），绝对噪声 ~2 ms；**只用于"与 N 解耦"的量级判据**（vs baseline 2970 ms，差 3 个数量级），不用于精细排序。
- steady 计时按计划**不含**写文件与 harness 的快照复刻；harness 侧 `_snapshot_corpus`（10k 文件 copytree）实测约 8–11 s/次，是 case 墙的主要成本（见 §7），与被测 Δ 路径无关。

## 7. 调度与共享基线观察（供 GL 裁决，非本叶可改）

1. **10k 需拆 case**：单 case（3 Δ × 3 repeat）在 N=10000 时，因 runner3 每个 steady repeat 都 `copytree` 全语料（9 次 ≈ 90 s）+ 每 delta 重建语料，触发内部 `Deadline(108 s)` → `os._exit(3)`（开发期一次，证据目录被随后的拆分运行覆盖；progress 摘录：baseline 3×≈2.2–2.9 s、Δ1 steady 各 ~13 s）。**结论：这是测试装置成本，不是 H-T-M-1 增量路径变慢**（Δ 路径本身 4.7 ms）。
   - 处置：按计划 §5「case ≤120s」拆成 3 个 F40 case（每 Δ 一个），`merge_results.py` 汇总为 `result_10000.json`；语料与变更 seed 确定性，拆分只改调度粒度不改语义。
2. **`corpus3.make_changes` 的 K 上限**：`min(k, len(anchor_paths))`——N=100 时锚点只有 60，故请求 Δ=100 实际生效 60（`change_ops` 求和 = 60）。本叶按"processed = len(changes)"口径判定（`processed_equals_effective_changes`），并在此显式标注，**未改共享基线**；若 GL 要求"请求 Δ=100 必然 100 变更"，需在 corpus3 侧补非锚点文档池或调高 N。
3. **`runner3.main` 不清理 `exp3/tmp`**：`base` 语料（`tmp/htm1/corpus_{size}`）与 `manifest.json` 会残留（各 repeat 的 data/run 目录已删）。属卫生项，不影响结果；共享基线只读，未改。
4. 其它：`runner3` 非合并路径输出无顶层 `status`（`result_100.json/result_1000.json` 仅有 `results`）；已由 `run_case.py` 的 `e2_extra` 与 `summarize.py` 补读，不改 runner。
5. 共享基线中**未发现阻断性 bug**（`common3/corpus3/runner3` 行为与 spec、docstring 一致）。

## 8. 复跑命令（F40 唯一入口）

```powershell
$rc = "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp3\e2_htm1\run_case.py"
$base = "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp3\e2_htm1"
# size=100 / 1000：单 case 三 Δ
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script $rc --script-arg --size --script-arg 1000 `
  --script-arg --deltas --script-arg 1,10,100 --script-arg --repeat --script-arg 3 `
  --script-arg --deadline --script-arg 105 `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "exp3-plan.md#5 (GL-CUI frozen: case<=120s whole<=300s)" `
  --evidence-dir "$base\runs\size1000"
# size=10000：3 个 case（d1 / d10 / d100），分别 --out result_10000_d*.json
# 合并：
python "$base\merge_results.py" --size 10000 --inputs `
  "$base\result_10000_d1.json" "$base\result_10000_d10.json" "$base\result_10000_d100.json"
```

## 9. 交付物与证据

| 类别 | 路径 |
|---|---|
| adapter | `exp3/adapters/htm1.py` |
| case 入口 | `exp3/e2_htm1/run_case.py` |
| 汇总/诊断 | `exp3/e2_htm1/merge_results.py`、`exp3/e2_htm1/summarize.py` |
| v2 结果（正式） | `exp3/e2_htm1/result_100.json`、`result_1000.json`、`result_10000.json`（+ 拆分输入 `result_10000_d{1,10,100}.json`） |
| v1 结果（作废留痕） | `result_{100,1000,10000}_v1_fixture_defect.json`、`result_10000_d{1,10,100}_v1_fixture_defect.json` |
| v2 F40 证据 | `runs/size100/**`、`runs/size1000/**`、`runs/size10000/{01,02,03}_run_case.py/**`（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| v1 F40 证据（留痕） | `runs/v1_size100/**`、`runs/v1_size1000/**`、`runs/v1_size10000/**` |
| 开发期烟测（已被正式运行取代） | `runs/smoke100/**`、`runs/smoke100b/**` |

## 10. 未闭合项（留给 GL）

- task_id：本叶未在自己的上下文中看到 task 工具返回的 `task_id`，不自造；由 GL 从其 task 结果逐字捕获回填 `exp3-plan.md §8`。
- 若要"请求 Δ=100 在 N=100 上也生效 100 变更"，需 GL 决定是否调整共享 `corpus3`（本叶未改）。
- 跨系统归一化对比（vs 原系统 / CUI）与本报告数字的合并口径由 GL/E5 统一。
- 原系统（E1）与 CUI（E3）若仍使用旧 runner 跑过，其数字同受 D-T3 影响，需同批回审（不在本叶写面）。
