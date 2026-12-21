# E1 原系统方案 · exp3 归一化实验结果（findings）

- 叶：E1（原系统）
- 日期：2026-11-13
- 写面：`exp3/adapters/original.py`、`exp3/e1_original/**`、`exp3/tmp/**`
- 共享基线：`exp3/_harness/{common3,corpus3,runner3}.py`（GL-CUI 冻结 v1，**只读，未改动**）
- 性质：本机归一化实验 + 证据；不宣称产品闭合、不裁决架构方向

---

## 1. 四值状态与结论速览

| size | 实验状态（F40） | system_verdict | coverage | recall | found/expected | processed_files |
|---|---|---|---|---|---|---|
| 100 | **PASS**（Δ=1/10/100 各一案） | **MISSES** | partial | 0.666667（Δ=100 时 0.733333） | 40/60（Δ=100: 44/60） | 65（Δ=100: 69） |
| 1000 | **PASS**（Δ=1/10/100） | **MISSES** | partial | 0.144250 / 0.144250 / 0.142300 | 74/513、74/513、73/513 | 128 / 128 / 128 |
| 10000 | **PASS**（Δ=1/10/100，拆三案） | **MISSES** | partial | 0.014762（三者一致） | 74/5013 | 128 / 128 / 128 |

- `status=PASS` 表示**实验有效性**（基线 + 稳态 + 正确性 oracle 均真实发生）；`system_verdict=MISSES` 表示**被测系统未覆盖全部期望锚点**。两者按计划 §3.10 分离，不混写。
- 无 `BLOCKED`、无 `UNDECIDABLE`、无 `TIMEOUT`、无 `STALL`。
- `selfcheck_all_passed = true`、`redfirst_all_non_tautological = true`（三个 size 全部 9 个 case 一致）。
- `storage_bytes = 0`（基线/稳态两侧均 0）——原系统**无持久索引**，仅为进程内一次性映射。

> **【E1b 对照速览（后补，详见 §10）】** 解除 cap（`max_files=2**31`）后：1e3 的 processed 从 **128 → 650**、steady 从 **0.14s → 1.05s**、recall 从 **0.144 → 0.653**；1e4 的 processed **128 → 6500**、steady **0.18s → 8.68s**、recall **0.0148 → 0.6503**，剩余漏检只剩 scope/depth/suffix 三类（cap 类归零）。**结论：默认 cap=64 的常数成本是「有界盲区」，不是增量机制。** 1e4 完整协议（3Δ×3repeat）结构上超墙，记 `BLOCKED(cost)`；1e4 数字来自单 Δ 单次采样（`n=1`，deadline 118）。

---

## 2. 实现口径（`exp3/adapters/original.py`）

全部复用**真实**模块0函数（只读 import，未改源码）：

- `sys.path.insert(0, r"D:\eureka_agent\modules\模块0_核适配层"); import u0_hsg_signal as H`
- `H.enumerate_scope_documents(scope, registry_path=<corpus>/_scopes.yaml, repo_root=<corpus_root>, max_files=64)`
  → 逐 scope 前缀 `os.walk` + 只收 `.md` + cap=64 + 深度 ≤6（`u0_hsg_signal.py:389-432`）
- `H.capture_declared_docs(scope="s/a", registry_path=..., repo_root=..., documents=paths)`
  → 逐文件全文解析 header（`u0_hsg_signal.py:435-498` → `extractors/header_declared.py`）

口径与取舍：

| 项 | 实现 |
|---|---|
| scope | 对 `s/a` 与 `s/b` **分别枚举后取并集**（对原系统最有利口径；per-scope 各自 cap=64） |
| anchor map | claim id → 相对路径（由 `DeclaredDoc.claims[*]["id"]` 取，路径从绝对路径回推 rel） |
| entries | `build_baseline()` 返回 `entries = 候选数`（本次枚举的文档数，不是 anchor 数） |
| 变更源 | **无**：`apply_changes(changes)` 忽略 `changes`，**全量重扫**；`processed_files = 本次枚举候选数` |
| 冷查询 | `query_anchor(ids)` / `query_path(rel)` **每次查询做一次全量重扫** |
| `PROFILE.query_sample_limit` | **3**（避免冷查询重扫把 1e4 拖爆墙） |
| storage | 0（无持久索引），已在 findings 注明 |

注：`capture_declared_docs` 内部仍有 excluded/archive/retired 豁免逻辑；本语料路径不命中任何豁免（`retired_skipped=0`、`archive_skipped=0`、`capture_errors=0`，见各 case `red_first.evidence.diagnosis.capture_stats`）。

---

## 3. 运行（F40 唯一入口）与证据

所有正式执行均经 `test_reports/_harness/test_entry_adapter.py`，无直跑证据。

| size | 命令要点 | 证据目录 |
|---|---|---|
| 100 | `--script ...\e1_original\run_case.py --script-arg --size --script-arg 100 --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref GL-CUI-exp3-plan-2026-11-13-S5` | `exp3/e1_original/runs/size100/**` |
| 1000 | 同上，size=1000 | `exp3/e1_original/runs/size1000/**` |
| 10000 | 拆三案（`--deltas 1` / `10` / `100`），同一证据根，`--case-id size10000_deltaN`，各 `--out runs/size10000/result_10000_deltaN.json` | `exp3/e1_original/runs/size10000/**` |

- **命令口径差异（上报 GL，非基线 bug）**：任务书给的示例命令只有 `--whole-timeout-s 300`，实测适配器直接 `BLOCKED(approval_required)`（`whole_timeout_s=300.0s>120s requires --approved-overrun`）。实际执行补了 `--approved-overrun --approval-ref ...` 后放行（`time_wall.json` 中 `approval.approved_overrun=true`、`wall_violation=false`）。
- 每个 case 证据齐全：`result.json`、`time_wall.json`、`preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`（0 字节）、`progress.txt`、`resources.json`、`orphans.json`；根目录另有 `summary.json`、`adapter.log`。
- 1e4 三案的实际墙：38.127s / 41.984s / 46.129s（均 < 120s case 墙；whole 88.138s < 300s），`wall_trigger=natural_exit`、`wall_violation=false`。
- 1e4 采用**单 Δ 拆案**而不跳步；`result_10000.json` 由三份真实输出按 delta 顺序**确定性合并**（`merged_from` 字段逐条记录），未重算、未改数。

`run_case.py` 内部固定：`--deltas 1,10,100`、`--repeat 3`、`--deadline 110`（可被显式参数覆盖，1e4 拆案时只覆盖 deltas/out）。`finally` 只清理本叶自己的 `exp3/tmp/original/**`，不触碰他叶 tmp。

---

## 4. 关键数字

### 4.1 时间 / 吞吐（3 次中位数）

| size | Δ | baseline_s | steady_s | processed_files | query_anchor_s(中位/p95) | query_path_s | RSS 峰（基/稳, MB）|
|---|---|---|---|---|---|---|---|
| 100 | 1 | 0.0926 | 0.0763 | 65 | 0.0765 / 0.0906 | 0.0740 | 28.85 / 30.21 |
| 100 | 10 | 0.0671 | 0.0767 | 65 | 0.0691 / 0.0928 | 0.0730 | 30.03 / 30.25 |
| 100 | 100 | 0.0707 | 0.0771 | 69 | 0.0744 / 0.0866 | 0.0796 | 30.46 / 30.46 |
| 1000 | 1 | 0.1278 | 0.1493 | 128 | 0.1385 / 0.1570 | 0.1404 | 29.40 / 32.12 |
| 1000 | 10 | 0.1393 | 0.1392 | 128 | 0.1435 / 0.1960 | 0.1569 | 31.51 / 33.07 |
| 1000 | 100 | 0.1525 | 0.1422 | 128 | 0.1446 / 0.2632 | 0.1359 | 31.88 / 33.26 |
| 10000 | 1 | 0.2078 | 0.1819 | 128 | 0.1744 / 0.2029 | 0.1663 | 33.64 / 45.09 |
| 10000 | 10 | 0.2017 | 0.1771 | 128 | 0.1786 / 0.2356 | 0.1679 | 34.04 / 45.23 |
| 10000 | 100 | 0.1865 | 0.1869 | 128 | 0.1899 / 0.2683 | 0.1977 | 33.50 / 44.88 |

- `baseline_entries`（=候选数）：100 → 65；1000 → 128；10000 → 128。
- per-scope：100 → `s/a=45, s/b=20`（cap 未命中）；1000/10000 → `s/a=64, s/b=64`（**两侧 cap 均命中**）。
- 稳态 `processed_files` 只随候选数走，**与 Δ 无关**（Δ=100 与 Δ=1 同为 128）——这正是"原系统无变更源"的直接量化表现。

### 4.2 正确性（变更后）

| size | Δ | expected | found | missing | extra | path_mismatch | recall | precision |
|---|---|---|---|---|---|---|---|---|
| 100 | 1 | 60 | 40 | 20 | 0 | 0 | 0.666667 | 1.0 |
| 100 | 10 | 60 | 40 | 20 | 0 | 0 | 0.666667 | 1.0 |
| 100 | 100 | 60 | 44 | 16 | 0 | 0 | 0.733333 | 1.0 |
| 1000 | 1 | 513 | 74 | 439 | 0 | 0 | 0.144250 | 1.0 |
| 1000 | 10 | 513 | 74 | 439 | 0 | 0 | 0.144250 | 1.0 |
| 1000 | 100 | 513 | 73 | 440 | 0 | 0 | 0.142300 | 1.0 |
| 10000 | 1 | 5013 | 74 | 4939 | 0 | 0 | 0.014762 | 1.0 |
| 10000 | 10 | 5013 | 74 | 4939 | 0 | 0 | 0.014762 | 1.0 |
| 10000 | 100 | 5013 | 74 | 4939 | 0 | 0 | 0.014762 | 1.0 |

- `precision = 1.0`、`extra = 0`、`path_mismatch = 0`：原系统找到的**全是真锚点**，且路径全对。它的问题是**看不见**，不是**看错**。
- 1e4 的漏检几乎与 Δ 完全解耦：add 的新文件排在 `a_*/*` 之后（文件名排序），全部落在 64 文件 cap 之外；delete 的也基本在窗口外 ⇒ found 恒为 74。

---

## 5. 漏检归因（cap / scope / suffix / depth）

`missing_by_reason` 由 adapter 按**真实缺失路径**分类（分类依据：后缀、深度段、注册前缀、是否 `.md`），落在 `red_first.evidence.diagnosis`，可复算。

| size | missing 合计 | cap_64_truncated | outside_registered_scope | depth_gt_6 | suffix_non_md |
|---|---|---|---|---|---|
| 100 | 20 | 0 | 12 | 5 | 3 |
| 1000 | 439 | 261 | 80 | 50 | 48 |
| 10000 | 4939 | 3186 | 755 | 500 | 498 |

具体样例（真实路径）：

- **cap 截断**（`u0_hsg_signal.py:430` `if len(found) >= limit: return`）：
  `scopes/a/a_000064.md`、`scopes/a/a_000066.md`、…（1000 时从第 64 个 `.md` 起全被丢弃；`s/b` 同）
- **非注册前缀**（只按 registry `allowed_path_prefixes` 枚举，`u0_hsg_signal.py:401-406`）：
  `misc/m_000066.md`、`misc/m_000068.md`、…；含 5 份 F701 型 `misc/f701_00.md..04.md`
- **深度 > 6**（`u0_hsg_signal.py:417-418` 在 `relative.parts >= 6` 处剪枝）：
  `scopes/a/l1/l2/l3/l4/l5/l6/l7/d_000080.md`（实测 l6 目录仍收文件，l7 整层不可见）
- **后缀 ≠ .md**（`u0_hsg_signal.py:422-424` `name.lower().endswith(".md")`）：
  `scopes/a/runtime/r_000090.txt`、`r_000092.txt`、`r_000094.txt`（内容带合法 anchor-header，但永不入候选）

机制要点：四类漏检是**候选集生成阶段**的硬损失，header 解析阶段无误（`capture_errors=0`）。cap 单独在 1e4 就吃掉 3186/4939 ≈ 64.5%。

---

## 6. 红先证（非恒真证据）

`C.expect_assertion_error` 取证；两条判据均 `red_ok=true, green_ok=true, non_tautological=true`。

| 判据 | RED（期望必失败） | GREEN（期望通过） |
|---|---|---|
| (a) `len(anchor_map) == len(expected)` | `AssertionError: len(anchor_map)=40 != len(expected)=60`（100）/ `=74 != 513`（1000）/ `=74 != 5013`（10000） | `assert len(map) < len(expected)` → ok |
| (b) `assert 1.0 == recall` | `AssertionError: recall=0.666667 != 1.0` / `0.14425` / `0.014762` | `assert recall < 1.0` → ok；并附 missing 计数与样例（见 §5） |

另有 runner 通用判据 `expected_map_non_tautological` 三 size 亦为 `red_ok/green_ok = true/true`。
证据位置：各 `result_*.json` → `results[*].red_first.{original_full_match_must_fail, original_recall_lt_one, expected_map_non_tautological}`。

---

## 7. 器械自检

| 自检项 | 证据 | 结论 |
|---|---|---|
| 语料确实建出且期望非空 | `corpus`: 100→`total=100, anchors=60`；1000→`1000/513`；10000→`10000/5013` | 成立 |
| 观测动作确实发生（候选 > 0） | `per_scope_candidates`: 45/20、64/64、64/64；`capture_stats.candidates=65/128/128` | 成立（非 0 命中） |
| 解析链路确实跑通 | `capture_stats`: `scanned == candidates`，`header_docs = 40/74/74`，`claims` 与 found 一致，`capture_errors=0` | 成立 |
| 心跳（非僵死） | 各 `progress.txt` 有 `PROGRESS baseline_done/delta_done`（如 1e4：`delta_done ... processed=128`） | 成立 |
| 进程/资源（F40） | `preflight.json`/`resources.json`：`avail_mb_min` 13672.9~14799.1MB（≥ 6144）；`child_rss_mb_max` ≤ 53.6MB（≪ 1024）；`orphans.json` 无残留 | 成立 |
| 墙（F40） | `time_wall.json`: `wall_violation=false`、`wall_trigger=natural_exit`；run_case 内 `--deadline 110` 未触发 | 成立 |

本实验为**观测类型=进程内计算**，无 DOM/注入类自检项（不适用）。

---

## 8. I/O 噪声与口径说明（GL 需注意）

1. **steady 计时窗口干净**：`runner3` 在 `t0` 之前完成语料快照（`_snapshot_corpus`）、`make_changes`、实例创建与 `build_baseline()`，计时只覆盖 `apply_changes`。因此 1e4 的 steady ≈ 0.18s 是**纯重扫成本**，10k 文件快照（每次 repeat ~9s）不进计时。
2. **baseline 首次样本偏高**：`baseline_s` 第 1 次含模块13 capture 层的**一次性懒加载**（10000：`[0.3143, 0.1804, 0.2078]` → 中位 0.2078）。这是真实首次基线成本；中位数已削弱其影响，但跨系统对比时原系统因此略占"便宜"（其依赖链最短），需要时可按第 2/3 次判读（10000：0.18/0.21）。
3. **`processed_files` 语义**：原系统 = **本次枚举候选数**（65 / 128 / 128），**不是 Δ**（Δ=1/10/100 全为 128）。这是"忽略变更源 → 全量重扫"的真实数字，未用 Δ 充数。
4. **口径修正（重要）**：计划 §1 写"稳态每次全扫（O(N)）"，**实测不成立**——真实函数受 `max_files=64` 与"仅 2 个注册前缀"约束，稳态成本上界是 **O(候选数) ≤ 128**，与 N 无关（0.14s → 0.18s 的抬升只是文件元数据/缓存规模效应，非线性扫描）。也就是说，原系统的"快"来自**永久性地看不见**，而不是"扫得高效"；若放开 cap，成本才会回到 O(N)。这点建议在报告中作为独立结论标注（对原系统更准确的描述：**有界盲区换常数时间**）。
5. **冷查询**：`query_anchor_s ≈ steady_s`（都是重扫），`query_path_s` 同量级。原系统没有可复用的查询结构，查询成本 = 索引成本。
6. **并发环境噪声**：运行期他叶（E2 htm1）同时在 `exp3/tmp` 下建 1e4 语料；本叶 steady/baseline 为秒级以下且墙有 3 倍余量，未观察到异常样本（各 samples 见 `result_*.json`）。本叶 `finally` 只删 `tmp/original`，未触碰他叶目录。

---

## 9. 局限 / 未闭合项（不越级宣称闭合）

1. 本叶只交付**原系统一方**的归一化数据；三方横向对比、图表与外推属 E5，本文件不涉及。
2. `system_verdict=MISSES` 的 `missing_examples` 只保留每类前 4 条（runner 与 adapter 的固定上限）；全量 missing 可由 `manifest.expected` + `anchor_map` 复算，未落全表（避免 1e4 级别 JSON 膨胀）。
3. 1e4 的 `result_10000.json` 是**三份单 Δ 真实输出的确定性合并**（`merged_from` 已记录）；若需单进程一次跑 1,10,100，需 >110s 墙豁免，未申请。
4. 基线共享包**未发现 bug**，未改动。两处**非 bug 的口径事项**已上报：① F40 命令须带 `--approved-overrun --approval-ref` 才允许 whole 300s；② `runner3` 的通用 `expected_map_non_tautological` 是 `expected vs expected-minus-one` 的弱判据，真实系统判据由各 adapter 的 `red_first()` 提供（本叶两条已足够）。
5. 与计划 §1 "O(N)" 表述的偏差见 §8.4，**建议由 GL 决定是改报告口径还是补一个 `max_files=N` 的对照跑**（本叶未擅自加跑）。

---

## 10. E1b 对照：cap 解除（`original_uncapped.py`）vs 默认 cap=64

> 追加段（2026-11-13 同叶续接）。§1–§9 为 E1 原文，未改动。本节回应 §8.4 与 §9.5 的待决项：**已补跑 `max_files=2**31` 对照组**。

### 10.1 实现与协议

- 新增 `exp3/adapters/original_uncapped.py`（**未改** `original.py`）：同两处真实函数（`H.enumerate_scope_documents` / `H.capture_declared_docs`），唯一差异 `max_files = 2**31`；仍保留**仅注册 scope `s/a`/`s/b`、仅 `.md`、深度 ≤6**。
- 其余协议一致：并集口径、`apply_changes` 忽略变更源全量重扫、`processed_files = 枚举数`、冷查询=重扫、`storage_bytes=0`、`expected_coverage="partial"`、`query_sample_limit=3`、`NAME="original_uncapped"`。
- `red_first()` 三条：(a) `recall == 1.0` 必失败→red、`recall < 1.0`→green；(b) `processed_files != enumerated` 必失败→red、`==`→green（原系统无 Δ）；(c) runner 通用 `expected_map_non_tautological`。**全部 `red_ok=green_ok=true`**（9/9 case）。
- 唯一实现增补：`_scan()` 内写 `C.progress("scan_done", ...)` 心跳（见 10.5，1e4 必需，否则 30s 无心跳必 STALL）。

### 10.2 capped vs uncapped 逐项对照（Δ=1/10/100）

| size | Δ | capped base / steady / proc | uncapped base / steady / proc | capped recall | uncapped recall |
|---|---|---|---|---|---|
| 100 | 1 | 0.0926 / 0.0763 / 65 | 0.0999 / 0.1055 / **65** | 0.666667 | **0.666667** |
| 100 | 10 | 0.0671 / 0.0767 / 65 | 0.1188 / 0.1154 / **65** | 0.666667 | **0.666667** |
| 100 | 100 | 0.0707 / 0.0771 / 69 | 0.1208 / 0.1008 / **69** | 0.733333 | **0.733333** |
| 1000 | 1 | 0.1278 / 0.1493 / 128 | 0.7145 / 1.0461 / **650** | 0.144250 | **0.653021** |
| 1000 | 10 | 0.1393 / 0.1392 / 128 | 0.9122 / 0.9701 / **651** | 0.144250 | **0.654971** |
| 1000 | 100 | 0.1525 / 0.1422 / 128 | 1.0508 / 1.0490 / **658** | 0.142300 | **0.668616** |
| 10000 | 1 | 0.2078 / 0.1819 / 128 | 9.2479 / 8.6758 / **6500** | 0.014762 | **0.650309** |

- 100 是**天然对照组**：cap 未命中（45/20 < 64），capped 与 uncapped 的 processed/recall/found **完全相同**（65/65/69；0.666667/0.666667/0.733333）→ 证明差异确实来自 cap，而不是实现差异。
- 1e3：候选 650（s/a=450 + s/b=200），found 335 起步、Δ=100 时 343（新增文件全部可见）；recall 0.653~0.669。
- 1e4：候选 6500（s/a=4500 + s/b=2000），found 3260，recall 0.650309，missing 1753，extra 0，path_mismatch 0，precision 1.0。

### 10.3 三个问题的直接回答

**Q1：cap=64 时 1e4 的 128 processed 是「有界盲区」还是「增量机制」？**
→ **有界盲区**，不是增量机制。判据三条：(a) 128 = 2×64，纯粹是 `max_files` 与两个注册前缀的乘积，与 N、Δ 都无关（1e3 与 1e4 的 processed 都是 128，Δ=1/10/100 也全是 128）；(b) 解除 cap 后同语料 processed 立刻变成 650 / 6500，即 N 的**全部**候选；(c) `processed_files != enumerated` 的反事实断言必失败（red 成立），证明系统内不存在"只处理 Δ"的通道。→ 原系统在 1e4 是**只看了 2% 的文件**（128/6500）却在计时上"很快"。

**Q2：解除 cap 后 steady 是否随 N 增长？**
→ **是，严格随 N 增长（线性）**。uncapped 每十年 ×10 文件：baseline 0.0999 → 0.71~1.05 → 9.2479（≈10×/10×）；steady 0.1055 → 0.97~1.05 → 8.6758（≈10×/10×）；候选数 65 → 650 → 6500（精确 10×）。冷查询同步线性（0.094 → 0.94 → 8.71）。capped 同区间则几乎恒定（0.076→0.14→0.18；0.077→0.14→0.18）——**这就是"常数成本来自盲区"的定量证据**。

**Q3：recall 提升到多少、还漏哪几类？**
→ 1e3：**0.144 → 0.653**（Δ=100 时 0.669）；1e4：**0.0148 → 0.6503**。剩余漏检（1e4 共 1753）：`outside_registered_scope` **755**（misc/ 含 5 份 F701 型）、`depth_gt_6` **500**（`scopes/a/l1..l7`）、`suffix_non_md` **498**（`scopes/a/runtime/*.txt` 带合法 header）；`cap_64_truncated` **归零**。即解除 cap 只消掉「cap」这一类，**scope/depth/suffix 三类结构性盲区不减**（recall 上限 ≈ (N_anchors − 这三类)/N_anchors ≈ 0.65）。

### 10.4 四值与证据

| size | Δ/repeat | status | system_verdict | 证据目录 |
|---|---|---|---|---|
| 100 | 1,10,100 × 3 | **PASS**（1 case） | MISSES | `runs/uncapped_size100/**`（wall 14.743s） |
| 1000 | 1,10,100 × 3 | **PASS**（1 case） | MISSES | `runs/uncapped_size1000/**`（wall 96.950s） |
| 10000 | 1 × 1（补充口径） | **PASS**（1 case，`n=1`） | MISSES | `runs/uncapped_size10000/uncapped_10000_delta1_n1_dl118/**`（wall 106.348s） |
| 10000 | 1,10,100 × 3（**要求协议**） | **BLOCKED(cost)** | — | `runs/uncapped_size10000/01_run_case.py/**`（STALL@30s） |

- **BLOCKED 的证据与算术**：要求协议下 `--deltas 1,10,100 --repeat 3`。实测单次全扫 ≈9.6~10.7s、语料快照 ≈20s、冷查询 6 次重扫 ≈57s ⇒ 单个 repeat ≈ 86.6s、单个 delta（快照建库 ~5.3s + baseline 3×10.7s + 3 个 repeat 260s + red-first ~9.5s）≈ **307s 已单独超过 120s case 墙、也超过 300s whole 墙**，3 个 delta ≈ 920s（≈15min，远超 §4.16 的 5min）。首个 case 在 baseline 三跑后进入首个 repeat 即因 **30s 无心跳**被 F40 判 `STALL`（`time_wall.json: wall_trigger=stall, wall_violation=true, wall_actual=66.072`）——连"一个 delta 都跑不完"。
- **1e4 补充口径（明确标注，不是完整协议）**：`--deltas 1 --repeat 1 --deadline 118`（仍 ≤ 120s case 上限）。首次以 `--deadline 110` 尝试时在 red-first 阶段耗尽 110s（`uncapped_10000_delta1_n1`，rc=3，`wall_actual=110.215`，progress 显示 baseline 10.691s、apply 9.602s、processed=6500 已完成，仅差收尾）。放行 118 后完整出数（106.348s）。
  - **偏差登记**：① `repeat=1`（非 3）⇒ baseline/steady 为**单次采样**、无中位数；② `deadline=118`（非 110）。两者均因 1e4 解除 cap 的结构性成本，**未改 case 墙 120s**，未获 >120s 豁免、未触碰 §4.16 的 >5min。
- 资源：三 size `child_rss_mb_max ≤ 59.3MB`、`avail_mb_min ≥ 11906MB`，`orphans` 无残留。

### 10.5 器械自检 / 红先证（E1b）

- 自检：`capture_stats.candidates == scanned` 且 `header_docs == claims`（100：65/65/40；1000：650/650/335 起；10000：6500/6500/3260），`capture_errors=0`；候选数 65→650→6500 与 corpus manifest 规模一致；`progress.txt` 有 `scan_done` 心跳（1e4 每 ~9.5s 一条）。
- 红先证：`uncapped_recall_lt_one` → red `AssertionError: recall=0.666667/0.653021/0.650309 != 1.0`、green ok；`uncapped_no_incremental_mechanism` → red `AssertionError: processed_files=6500 == enumerated=6500 (k=100)`、green ok；`expected_map_non_tautological` 同 true/true。**均 non_tautological=true**。
- `uncapped_no_incremental_mechanism` 的 `mode` 字段：≤2000 候选（100/1000）为 `dummy_apply`（真跑 `apply_changes(Δ=100)`）；1e4 为 `counters`（复用本次真实扫描计数，避免多一次 9.5s 重扫撞墙）——语义不变，已在 evidence 中显式记录。
- 心跳缺口修复：首次 1e4 尝试因稳态窗口 57s 无 progress 被 STALL（`runs/uncapped_size10000/01_run_case.py/progress.txt` 只到 `baseline_done`）。这说明**大 N 下"测试装置心跳周期必须小于 stall 窗"**，与产品缺陷无关（器械类 D-T2，已修）。
- 心跳修复后 100/1000 已**重跑**（证据覆盖为最新版代码），数字见 10.2。

### 10.6 新增/修改路径

- 新增：`exp3/adapters/original_uncapped.py`
- 修改：`exp3/e1_original/run_case.py`（仅新增可选 `--adapter`，默认仍 `original`，行为不变；cleanup 改为按 adapter 名清理 `tmp/<adapter>`）
- 新增结果：`result_uncapped_{100,1000,10000}.json`
- 新增证据：`runs/uncapped_{size100,size1000,size10000}/**`
- 未改：`original.py`、`_harness/*`、`modules/**`

---

## 11. v2 顺序复核（runner3 D-T3 修复后，size=1000）

> 追加段（2026-11-13，E1 续接）。GL 修正了共享装置的顺序缺陷：原 `make_changes → build_baseline` 会让事件驱动系统在做基线前就看到变更（幂等重放，掩盖真实增量），现改为 **`build_baseline`（干净语料）→ `make_changes` → 计时 `apply_changes`**。本节用修复后的 `runner3.py` 重跑 size=1000，v1 结果保留未覆盖。

### 11.1 数字对照（v1 = 旧顺序，v2 = 修复后）

| system | Δ | v1 base / steady / proc / recall | v2 base / steady / proc / recall | base 变化 | steady 变化 |
|---|---|---|---|---|---|
| original（cap=64） | 1 | 0.1278 / 0.1493 / 128 / 0.144250 | 0.1558 / 0.1449 / 128 / 0.144250 | **+21.8%** | −3.0% |
| original（cap=64） | 10 | 0.1393 / 0.1392 / 128 / 0.144250 | 0.1592 / 0.1361 / 128 / 0.144250 | **+14.3%** | −2.2% |
| original（cap=64） | 100 | 0.1525 / 0.1422 / 128 / 0.142300 | 0.1191 / 0.1242 / 128 / 0.142300 | **−21.9%** | **−12.7%** |
| original_uncapped | 1 | 0.7145 / 1.0461 / 650 / 0.653021 | 0.9094 / 0.9234 / 650 / 0.653021 | **+27.3%** | **−11.7%** |
| original_uncapped | 10 | 0.9122 / 0.9701 / 651 / 0.654971 | 0.6453 / 0.6136 / 651 / 0.654971 | **−29.3%** | **−36.7%** |
| original_uncapped | 100 | 1.0508 / 1.0490 / 658 / 0.668616 | 0.5754 / 0.6400 / 658 / 0.668616 | **−45.2%** | **−39.0%** |

**正确性（关键）**：9 个 case 的 `found / recall / missing / extra / path_mismatch / precision` **逐项完全相同**（capped：74/74/73，0.144250/0.144250/0.142300；uncapped：335/336/343，0.653021/0.654971/0.668616，missing 178/177/170，extra 0，precision 1.0）。`processed_files` 也逐项相同（128；650/651/658）。

### 11.2 原系统是否受 D-T3 顺序缺陷影响？

**结论：语义上不受影响（如预期）。** 依据：原系统无持久索引、无事件/增量状态——`apply_changes` 无论变更发生在 `build_baseline` 之前还是之后，其计时工作都是"重新枚举 + 全量解析"，与变更时序无关；对照数字中正确性/处理数逐项完全相同即直接证据。**修复只对"有增量状态、会对同一变更做幂等重放"的系统（H-T-M-1 / CUI）有意义**；对原系统它只可能改变**缓存/负载的先后**，从而影响时间。

### 11.3 差异 >10% 的归因（不掩盖）

超过 10% 的格子共 10 个（见 11.1 加粗），全部是**时间量**，正确性无一变化。归因如下，且**均可由本装置自身证据复算**：

1. **baseline 段根本不在修复点上，却同样漂移**：baseline 循环读的是**未变更**的基础语料，`make_changes` 顺序与它无关；而 v1↔v2 的 baseline 差异达 **−21.9%~+27.3%**（uncapped 到 −45.2%）。⇒ 该量级的漂移是**装置/环境噪声**，不是顺序修复的结构效应。
2. **同一 run 内部的离散度大于 v1↔v2 的差异**（3 次采样 `(max−min)/median`）：
   - v1 capped baseline 最大 **+61.9%**（0.1266~0.2057）、steady 最大 +32.6%；
   - v2 capped baseline 最大 **+42.4%**、steady 最大 +42.4%；
   - v2 uncapped d1 steady **+49.6%**（0.6043~1.0628）。
   ⇒ ±40% 级抖动是本机 3 采样中位数的固有噪声（文件系统缓存、Defender 扫描、他叶并发）。
3. **整轮墙整体变快，方向一致**：v1 uncapped=1000 整案 96.95s，v2 同案 **70.05s（−27.8%）**；capped 20.96s。所有 delta 同向下降，符合"机器级负载/页缓存状态不同"，而非某一 delta 的结构差异。
4. **绝对量级说明**：capped 的差异绝对值仅 0.018~0.034s（0.12~0.16s 区间），uncapped 为 0.12~0.48s（0.58~1.05s 区间），均未改变量级结论（capped 恒定、uncapped 随 N 增长、recall 只由边界决定）。

### 11.4 四值 / 自检 / 证据

| system | status | system_verdict | selfcheck | red-first | 证据 |
|---|---|---|---|---|---|
| original | **PASS** | MISSES | 全过 | non_tautological | `runs/recheck1000/recheck_capped_1000/**`（wall 20.955s） |
| original_uncapped | **PASS** | MISSES | 全过 | non_tautological | `runs/recheck1000/recheck_uncapped_1000/**`（wall 70.049s） |

- 均经 F40：`--deltas 1,10,100 --repeat 3 --deadline 110`，`--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL-CUI exp3 E1 recheck"`；`wall_trigger=natural_exit`、`wall_violation=false`、无 STALL/TIMEOUT。
- 资源：`avail_mb_min` 13180.0 / 12723.9 MB（≥6144），`child_rss_mb_max` 40.1 / 40.9 MB（≪1024），`orphans` 无残留。
- 自检：`capture_stats` 与 v1 一致（capped 128 候选 / 74 header；uncapped 650 候选 / 335 header，`capture_errors=0`），`baseline_ran` 与 `delta_correctness_oracle` 全过；红先证 `original_*` / `uncapped_*` 均 red+green 成立。
- 新增路径：`result_1000_v2.json`、`result_uncapped_1000_v2.json`、`runs/recheck1000/**`；**未覆盖** v1 的 `result_1000.json` / `result_uncapped_1000.json`。


