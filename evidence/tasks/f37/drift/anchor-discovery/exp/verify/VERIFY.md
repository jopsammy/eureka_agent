# D-Verify · 独立核验报告（f37 anchor-discovery / GL-EXP）

> 角色：独立核验叶 D-Verify（只读复核，不采信叶自述，不做产品红/绿裁决）
> 生成时间：2026-11-12T21:13:25+08:00
> 器械：`run_verify.py`（`Deadline(108.0)`，经 F40 唯一入口适配器运行）
> 本报告只给 match/mismatch/GAP 与原始材料；**不宣称整体闭合**。

---

## 1. 适配器最终状态

| 项 | 值 |
|---|---|
| run_id | `20261112T131316Z_5380` |
| 适配器 case 状态 | **PASS**（`completed_exit_0`） |
| exit_code | **0** |
| wall_actual | **9.339 s**（wall_limit 120 s，`wall_violation=false`，`natural_exit`） |
| whole_wall | 300 s（`--approved-overrun`，approval_ref 已记录） |
| 资源 | avail_before 6502.5 MB / avail_min 6434.1 MB（floor 6144）；child RSS max 39.3 MB；`blocked_reason=null` |
| 实验自述 | `status=PASS`，`selfcheck_all_passed=true`，`redfirst_all_non_tautological=true` |
| 临时目录 | `f37_dverify_*` 已 finally 清理（复查无残留） |

> 说明：适配器 PASS 是**进程级**语义；本叶的核验结论见 §2（11 PASS / 0 MISMATCH / 1 GAP）。

---

## 2. 逐条 match / mismatch 表

| 区域 | 核验对象 | 判定 | 依据摘要 |
|---|---|---|---|
| A | E1 原始数据 | **PASS** | 4 件证据齐；sc 2/2、rf 1/1 逐条重算与声明一致；无 error stage；wall/exit 与 time_wall/case_result 一致 |
| A | E2 原始数据 | **GAP** | 叶 `result.json` 结论 `BLOCKED` 正确且 `delta_numbers=null`；但适配器 `summary.json`/`runs/e2/result.json` case 状态=`PASS`（进程级）→ **汇总层易被误读** |
| A | E3 原始数据 | **PASS** | sc 9/9、rf 2/2 全真；无 error stage；wall/exit 一致 |
| A | E4 原始数据 | **PASS** | sc 3/3、rf 2/2 全真；red_first 的 `growth_ratio` 与 stage 值逐字一致（4.7441） |
| A | E5 原始数据 | **PASS** | sc 4/4、rf 2/2 全真；`writes` 无越界路径；无 error stage |
| B | E1 独立复跑 | **match** | 方向一致（probe 不比 full 快，1.21×/1.26×）；绝对耗时偏差 0.698×/0.806×（≤3×） |
| C | E4 独立复跑 | **match** | O(n²) 方向一致（ratio 4.0052 vs 4.7441，偏差 0.844×）；MMR/legacy 数字偏差 0.687–1.048×；MMR root 与旧 Merkle root **全串逐字相等**（n=500/1000） |
| D | E2 BLOCKED 复核 | **match** | 独立复现 `CreateFileW(\\.\D:, 0x80000000, share=7, OPEN_EXISTING=3)` → invalid + **WinError 5**；`fsutil` 旁证元数据可读，不推翻完整读被拒 |
| E | E1 1e5 外推 | **match** | 重算 16.142 / 15.545 / 0.382 s，与声明偏差 1.000× |
| E | E3 1e6 存储外推 | **match** | 312.033 B/row × 1e6 = 312,033,000 B vs 声明 312,033,280 B（Δ280 B；1.000×） |
| E | E4 5000 外推 | **match** | ln 幂律重算 exponent **2.098**、intercept **-12.4785**、5000 → **219.258 s**，逐字一致（`measured=false`） |
| E | E5 1e5/1e6 外推 | **match**（assumption=**partial**） | 全量 24.886 / 248.855 s 算术自洽；delta 各行与表一致；但 **delta=1 外推值比自身实测中位小 2.11×**（见 §4-G2） |

**合计：11 PASS / 0 MISMATCH / 1 GAP**（12 个核验项）。

---

## 3. 独立复跑原始数字 vs 叶声称数字

### 3.1 E1（自建语料，独立实现；repeat=3, warmup=1）

| 指标 | 本叶实测 | E1 声称（n=1e3） | 偏差倍数 |
|---|---|---|---|
| `enum_full_parse` n=200 | 0.016357 s（81.785 µs/文件） | — | — |
| `enum_header_probe` n=200 | 0.019792 s（98.959 µs/文件） | — | — |
| `enum_full_parse` n=1000 | **0.077591 s**（77.591 µs/文件） | **0.111150 s**（111.150 µs/文件） | **0.698×** |
| `enum_header_probe` n=1000 | **0.097390 s**（97.390 µs/文件） | **0.120829 s**（120.829 µs/文件） | **0.806×** |
| probe/full 比 | **1.2552**（n=1000）／1.210（n=200） | **1.0871**（n=1e3） | 方向一致 |
| 命中数 | 100/100（n=200）、500/500（n=1000） | 50/50、500/500、5000/5000 | 一致 |
| magic 最小偏移 | **84 B**（>64 B 前提成立） | 构造保证 >64 B | 一致 |

**方向判读**：2KB 小文件上 header-probe **相对 full 无加速、反而略慢**（多一次 open/read 系统调用）。E1 结论方向成立；量级偏差 <1.5×。

### 3.2 E4（独立 MMR peaks 合并 + 独立调用旧 `MerkleDAG`）

| 指标 | 本叶实测 | E4 声称 | 偏差倍数 |
|---|---|---|---|
| MMR build n=500 | 0.005985 s（11.970 µs/append） | 0.006072 s（12.144 µs） | 0.986× / 0.986× |
| MMR build n=1000 | **0.012456 s**（12.456 µs） | **0.011889 s**（11.889 µs） | **1.048×** |
| MMR build n=5000 | **0.057510 s**（11.502 µs） | **0.058807 s**（11.761 µs） | **0.978×** |
| 旧 Merkle n=100 | 0.058615 s | 0.060880 s | 0.963× |
| 旧 Merkle n=500 | 1.340351 s | 1.647161 s | 0.814× |
| 旧 Merkle n=1000 | **5.368404 s** | **7.814276 s** | **0.687×** |
| 500→1000 增长比（O(n²) 应≈4） | **4.0052** | **4.7441** | 0.844×（两者均落在 3–6，O(n²) 成立） |
| MMR root = 旧 Merkle root | n=500 `sha256:3d46e23286ff…`；n=1000 `sha256:11986c78eb6c…` | E4 只验到 n=257（全等） | **全串逐字相等（核验扩展到 n=1000）** |
| 篡改一字节根变化 | leaf-hash 篡改 `sha256:7082b28e2…`≠原；content_hash 篡改 `sha256:83a483794…`≠原 | orig `sha256:58e428e56` → tampered `sha256:e4924c563` | 方向一致（红侧成立） |

**判读**：旧 Merkle 的 O(n²) 与 MMR 的 O(1) 摊还（≈11.5–12.5 µs/append，n=500→5000 基本持平）均被独立复现；MMR 与 RFC6962 旧实现的根等价性在 n=500/1000 全串成立。

### 3.3 E2（独立复核）

| 项 | 本叶实测 | E2 声称 |
|---|---|---|
| `CreateFileW(\\.\D:, 0x80000000, 7, OPEN_EXISTING)` | `invalid_handle=true`，`get_last_error()=**5**` | `create_ok=false`, `winerror=5` |
| `CreateFileW(\\.\D:, 0x0, 7, OPEN_EXISTING)`（诊断） | 句柄有效，`winerror=0` | `zero_access_create_ok=true` |
| `fsutil usn queryjournal D:`（非提权，旁证） | rc=0，日志 ID `0x01d9f89690c9218f`、NextUsn `0x00000003e1105108` 等元数据可读 | 诊断 `FSCTL_QUERY_USN_JOURNAL failed WinError=1`（zero-access 句柄） |

**判定：match（BLOCKED(WinError 5) 成立）。** 元数据可读（fsutil / zero-access query）**不推翻**「GENERIC_READ 完整卷读被拒」——二者观测的是不同权限面。

> 附注：本叶 zero-access 句柄未复跑 `FSCTL_QUERY_USN_JOURNAL`，故 E2 诊断中 `WinError=1` 一项本叶**未独立复核**（属诊断项，非证据项）。

### 3.4 外推复核（全部 `measured=false`）

| 外推 | 重算 | 叶声明 | 偏差 | 假设判读 |
|---|---|---|---|---|
| E1 1e5（full/probe/enum） | 16.142 / 15.545 / 0.382 s | 同 | 1.000× | 线性 per-file 成立（open/read 主导），未漏 log N；`assumption_ok=true` |
| E3 1e6 存储 | 312,033,000 B（297.6 MiB） | 312,033,280 B | 1.000× | B/row 1e4→1e5 已收敛（312.115→312.033）；页级常数项可能上抬，量级稳健；`assumption_ok=true` |
| E4 5000（旧 Merkle） | exponent 2.098、intercept −12.4785（ln）、219.258 s | 同 | 1.000× | O(n²) 有结构依据；exponent>2 含分配/缓存放大；**219 s 已超 120 s 单案墙 ⇒ 实测不可行**；`assumption_ok=true` |
| E5 1e5/1e6 full | 24.886 / 248.855 s | 24.886 / 248.86 s | 1.000× | 线性成立；1e6 全量 ≈248.9 s（≈4.15 min，贴近 5 min 上限） |
| E5 1e5/1e6 delta(1/10/100) | 0.000248 / 0.002477 / 0.024769 s | 同 | 1.000× | **partial**：delta=10/100 与实测吻合；delta=1 外推 0.000248 s vs 实测 0.000524 s（**0.473×，外推偏小 2.11×**，未计固定开/解析开销）；MMR 叶更新 O(log N) 未计入（叶已自标） |

---

## 4. 不实 / 夸饰 / 缺口清单

- **G1（GAP，报告层）E2 状态语义混层**：`exp/e2/result.json` 正确写 `BLOCKED`，但 F40 适配器 `summary.json` 与 `runs/e2/result.json` 的 case 状态是 `PASS`（`completed_exit_0`，进程级）。
  - 不是伪造：叶的结论文件与 stdout 都写 `BLOCKED`；
  - 风险：只看 `summary.json` 的下游会把 E2 当 PASS 计入。建议 GL-EXP 汇总时**以 `exp/eN/result.json.status` 为结论源**，并注明适配器状态为进程级。
- **G2（子判据不自洽）E5 delta=1 外推口径**：外推表用归一化 `per_delta_file_us=247.69`（隐含取自 delta=10 档），而实测 delta=1 中位为 524 µs；导致 1e4/delta=1 的「full/delta 比」表中为 506.63×，但用自身实测中位应为 ≈234.6×（即**叶自身 deltas 表里的 234.636**）。两处数字并存且未交叉说明。全量/量级结论不受影响，但 delta=1 的 10^5 级比值被放大约 2.11×。
- **G3（一致性/可追溯，轻微）**：`exp/e4/result.json` 缺 `deadline_s`、`tmp_cleaned` 字段（E1/E3/E5 均有）；E4 脚本用 `Deadline(110.0)`，其余叶用 `108.0`（都 < 120 s case 墙，不构成违规）。建议统一元数据字段。
- **G4（冗余，无影响）**：`exp/e1/result.json` 把 `stages.*.value` 又镜像成顶层 `measurements` / `per_file` / `extrapolation` / `redfirst_value`，同一数字两份副本（值一致，本次核验已互证）。
- **G5（覆盖边界，非缺陷）**：E3（SQLite 分档）与 E5（delta 实测）本次**未独立重跑**（题设只要求至少 E1/E4 复跑）；对二者只做了「自述布尔重算 + 内部一致性 + 外推算术」，其性能数字属**未独立复现**。
- **O1（结构观察，供 GL-EXP 参考，非 E4 判据）**：旧 `core/merkle.py` 的 `leaf_payload` 只含 `(content_hash, generation, scope, status)`，**`body_hash` 不入叶载荷**；本叶实测「仅改 body_hash → leaf_payload_bytes 不变 → root 不变」。E4 的「改一字节根变化」结论在 leaf-hash / content_hash 面成立；若上游把 body_hash 当内容承诺，这条结构事实需另行登记。

---

## 5. 本叶器械自检与红先证（逐条布尔）

### 5.1 selfcheck

| 项 | 布尔 | 证据 |
|---|---|---|
| `B_e1_observation_happened` | **true** | 语料 200/1000 文件数与预期相符；full_hits=probe_hits=expected_header（100/100、500/500）；`min_magic_offset_bytes=84>64` |
| `C_e4_observation_happened` | **true** | MMR internal_size = 500/1000/5000；legacy n=100/500/1000 全部 `measured=true`；两串 root 均 71 字符 `sha256:` 前缀且全串相等 |
| `A_files_read` | **true** | 5 个实验的 result.json / summary.json / time_wall.json / case result.json 全部读到并解析 |

### 5.2 红先证（两跑制）

| 项 | red_ok | green_ok | non_tautological | 反事实 / 正向 |
|---|---|---|---|---|
| `e1_probe_not_2x_faster` | **true** | **true** | **true** | 反事实「所有 probe/full ≤ 0.5（probe 快一倍）」→ AssertionError（实测 1.210 / 1.2552）；正向「0.5 ≤ probe/full ≤ 3.0」通过 |
| `e4_tamper_changes_root` | **true** | **true** | **true** | 反事实「篡改后 root == 原 root」→ AssertionError；正向「leaf-hash 篡改 ≠ 原 且 content_hash 篡改 ≠ 原」通过 |

`selfcheck_all_passed=true`；`redfirst_all_non_tautological=true`。

---

## 6. 实际写入路径清单（全部在冻结写面内）

```
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\run_verify.py
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\result.json
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\VERIFY.md
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\runs\adapter.log
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\runs\summary.json
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\runs\verify\{cmd.json, orphans.json, preflight.json, progress.txt, resources.json, result.json, stderr.log, stdout.log, time_wall.json}
D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp\verify\__pycache__\run_verify.cpython-313.pyc   （py_compile 副产物）
```

临时目录：`C:\Users\jopsa\AppData\Local\Temp\f37_dverify_*`（运行期创建，finally 删除，复查零残留）。
未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、其它 `exp/eN/**`（只读）。

---

## 7. 核验总判定

**11 PASS / 0 MISMATCH / 1 GAP。**

- 五个实验的原始数据自洽、自述布尔可重算且全部为真；无 TIMEOUT/BLOCKED/UNDECIDABLE 被写成 PASS/空/0 的**结论级**伪造；
- E1 与 E4 的关键数字经独立实现复跑，方向一致、量级偏差均在 3× 内；MMR↔旧 Merkle 根在 n=1000 全串相等；
- E2 的 `BLOCKED(WinError 5)` 独立复现成立；
- 四项外推算术全部自洽，其中 E5 的 delta=1 外推口径不自洽（G2，`assumption_ok=partial`）；
- 唯一 GAP 为**报告层状态语义混层**（G1），叶自身结论文件无误。

本叶**不宣称整体闭合**；是否以本核验作为 GL-EXP 的收口证据，由中层裁决。
