# GN-004 独立审查（R2）· WP-09（pack on + 1e4 median）

> 角色：GN-004 独立审查（无知之幕）；只读产品/契约；只写 `test_reports/f37/drift/anchor-discovery/gn004/WP09_R2/**`。
> 日期：2026-11-16。
> 审查对象判定：**WP-09 交付与证据全集**（非 eureka spec 规划产物本身；`tasks.md`/`note.md` 仅作基线读）⇒ 按 AGENTS §6.1 O1 口径**不加载** `G3-gn004-eurekaspec-review`。
> 强制召回块（逐字保留，向下传递）：本节点已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch/Zero），按「多来源 + 自建产物结论须外置独立核对」过门；外置核对以**独立复跑 + 代码事实 + 文件时间线**承担；下游委派同样须逐字携带该召回块。

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W3 · WP-09（GL-A 主持），Δ100 端到端 tree/checkpoint 优化；判据：1e4 Δ100（100 change ingest + 1 checkpoint，6 轮中位）≤50ms。
- 本轮交付（pack on 收口）：
  - `landing/GL_A/WP09/{ledger.json, CLOSEOUT_FINAL_20261115.md, RESULTS_FINAL_20261115.md, OB_CLOSEOUT_20261115.md, GROUP_CONTRACT.md, WP09_PACK_ON_VERIFY.md}`
  - 历史/前轮（同目录，保留）：`{RESULTS.md, CLOSEOUT.md, RESULTS_FOLLOWUP_20261115.md}`
  - 独立核验：`verify/VERIFY_REPORT_FINAL_PACK.md` + `verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`（九件套）
  - 变更档：`.trae/documents/20261113_模块14_WP09_Delta100优化.md`
  - 基线锚点：`.trae/specs/f37-anchor-discovery/{tasks.md, note.md, checklist.md}`
  - 产品（只读）：`cui/root/tree.py`、`cui/root/nodes.py`、`cui/cbor.py`、`cui/core/checkpoint.py`
  - 相邻（只读，用于残差归属）：`landing/GL_C/WP08/{WP08_GC_RETENTION_FS.md, GL_C_WP08_CLOSEOUT.md}`

## 2. 读取实体（独立读取，非执行者摘要）

**文档（全文读）**
- `WP09/ledger.json`（299 行）
- `WP09/CLOSEOUT_FINAL_20261115.md`（81 行）、`WP09/RESULTS_FINAL_20261115.md`（50 行）
- `WP09/OB_CLOSEOUT_20261115.md`（104 行）、`WP09/WP09_PACK_ON_VERIFY.md`（127 行）
- `WP09/GROUP_CONTRACT.md`（250 行）、`WP09/RESULTS.md`（72 行）、`WP09/CLOSEOUT.md`（85 行）、`WP09/RESULTS_FOLLOWUP_20261115.md`（110 行）
- `WP09/verify/VERIFY_REPORT_FINAL_PACK.md`（201 行）
- `WP09/evidence/RESULTS.md`（首 80 行，L3 历史轮）＋`WP09/leaves/L3/WP09_L3_PROBES.md`（全文）
- `.trae/documents/20261113_模块14_WP09_Delta100优化.md`（204 行）
- `.trae/specs/f37-anchor-discovery/tasks.md`（225 行，全文）、`note.md` §13（L288–328）、`checklist.md` §0–§1（判定映射表全文）
- `landing/GL_C/WP08/WP08_GC_RETENTION_FS.md`（59 行）、`GL_C_WP08_CLOSEOUT.md`（94 行）
- `gn004/WP09/GN004_REVIEW.md`（R1，138 行）

**运行信号（逐条读原文 JSON/log，并独立复算中位）**
- `verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/{A_pack_delta_v2, B_n1e5, C_contracts, D_regression, E_pack_repeat}/**`：`summary.json`、各 case `result.json`/`stdout.log`/`cmd.json`
- `evidence/runs/20261115_wp09_pack_default/delta_f_pack_default/stdout.log`（GL-A 单跑）
- `evidence/followup_20261115/component_ab.json`
- **本叶独立复跑（3 个 case，见 §3.2）**：`gn004/WP09_R2/runs/20261116T_r2_{pack_default, v3_control, pack_default_r2}/**`（九件套齐全）
- 代码/取证：`tree.py` L88–177、L440–509、L1860–1919；`nodes.py`/`cbor.py` MD5；`git status/ls-files`（模块14 全树 `??`、0 tracked）；文件 mtime 链；`heavy_case_lock status`（held=false）

## 3. 核心证据（每项标注条件编号）

### 3.1 历史数值复核：**逐样本吻合，无篡改**（HC-1 / EC-3）

本叶用 `statistics.median` 对每个 run 的 `rounds_detail[*].total_ms` 重算（脚本见 §7 落点）：

| run（测量时快照） | 6 样本(ms) | 重算中位 | 文档声称 | >50 样本数 |
|---|---|---|---|---|
| A pack_default | 59.9064 / 52.8073 / 39.1846 / 40.0656 / 39.7455 / 50.3669 | **45.2163** | 45.22 ✅ | **3/6**（非 2/6） |
| E r2 | 34.8027 / 34.0205 / 34.1030 / 31.8742 / 35.5525 / 36.4050 | **34.4528** | 34.45 ✅ | 0/6 |
| E r3 | 37.5110 / 39.9221 / 41.0503 / 34.0359 / 55.5712 / 39.6177 | **39.7699** | 39.77 ✅ | 1/6 |
| GL-A 单跑 | 38.2822 / 33.7411 / 37.1612 / 34.0026 / 36.5744 / 57.4427 | **36.8678** | 36.87 ✅ | 1/6 |
| v3（`NODE_PACK=0`） | 60.5166 / 42.4560 / 42.3676 / 48.0631 / 45.1233 / 50.7671 | **46.5932** | 46.59 ✅ | 2/6 |
| legacy（`COMPACT=0`） | 171.8504 / 112.4036 / 112.0628 | **112.4036** | 112.40 ✅ | 3/3（RED 成立） |
| 1e5 轻量 | 88.7679 / 55.4187 / 61.2802 | **61.2802** | 61.28 ✅ | 3/3（非目标） |

→ 四个头部中位 36.87/45.22/34.45/39.77 ≤50 成立；oracle 亦独立核对：`probe_independent_pack_default.py` 的 `THRESHOLD_MS=50.0`、`ROUNDS=6`、`checks["f_median_le_50ms"] = median_ms <= THRESHOLD_MS`（L75/76、L499 区段），**未放宽、非恒真**（legacy 112.4 可红）。**该历史声明成立**。

### 3.2 【新发现 · 判据级】PASS 声明在**当前产品代码**上不成立（SB-B）

`tree.py` 在本轮证据之后被改动：**mtime `2026-11-16 08:34:09`、129 998 B**；WP-09 测量所用快照为 **`2026-11-15 22:30:31`、119 442 B**（`evidence/followup_20261115/after/tree.py` 与当前 diff = **+330 / −66 行**；`nodes.py`/`cbor.py` MD5 与所测版本**逐字节相同**）。即：**变的是 pack 路径所在的 `tree.py`**。

本叶以**同一 oracle、同一探针、经 F40 唯一入口 + `heavy_case_lock`** 在**当前代码**上独立复跑（case 120s / whole 120s，无越权审批；preflight avail 10 856MB；child RSS ≤272MB；`orphans=[]`；锁已释放）：

| 本叶 run | 6 样本(ms) | 中位 | >50 | checkpoint(ms) | ingest(ms) | baseline | 四值 |
|---|---|---|---|---|---|---|---|
| `pack_default` #1 | 87.910 / 75.043 / 72.846 / 71.745 / 70.344 / 93.169 | **73.9445** | **6/6** | 51.416–68.311（中位 53.62） | 18.57–24.86（中位 20.48） | 4.2151s | **FAIL（产品红）** |
| `pack_default` #2 | 76.367 / 74.996 / 76.012 / 77.081 / 72.377 / 80.679 | **76.1895** | **6/6** | 52.396–57.896（中位 54.97） | 18.42–22.78（中位 21.45） | 4.0443s | **FAIL（产品红）** |
| `v3` 对照（`NODE_PACK=0`） | 74.430 / 57.381 / 50.820 / 56.418 / 55.029 / 53.986 | **55.7237** | 6/6 | 中位 34.05 | 中位 ~20.4 | 3.9792s | 功能 GREEN（同判据亦红） |

**归因（差中差，排除"机器变慢"）**：

| 量 | 测量时 | 当前 | 位移 |
|---|---|---|---|
| pack 中位 | 45.2163 | 73.9445 / 76.1895 | **+28.7 ~ +31.0 ms** |
| v3 中位（同机对照） | 46.5932 | 55.7235 | +9.1 ms（负载/机器基线漂移） |
| pack − v3 差 | **−1.38 ms**（pack 略优于 v3） | **+18.2 / +20.5 ms**（pack 反超） | **符号翻转** |
| ingest 中位 | 20.52 | 20.48 / 21.45 | −0.04 ~ +0.93 ms（基本不变） |
| checkpoint 中位 | 25.57 | 53.62 / 54.97 | **+28.0 ~ +29.4 ms** |

→ 恶化**全部落在 checkpoint 段且仅落在 pack 路径**（ingest 未变、v3 ctrl 仅 +9ms 级）。**代码级对应**：当前 `apply` 每产 pack 的 checkpoint 都调用 `_pack_chain_depth(old_head)`（`tree.py:1876–1877`），该函数对链上**每一个 pack** 做 `_get_node_bytes` + `cbor.loads`（`tree.py:468–490`，无 pack 级解码缓存）；基线 pack 含 **12 583 个节点**，每次 apply 都会走到它。**该调用在测量版本中不存在**。
> 归因粒度声明：此为**证据链级归因**（差中差 + 代码时间线 + 调用点存在性）；`_encode_pack_bytes` 手工拼接同样属本轮新代码，**精确权重未 profile**（见 §5）。

**结论**：`ledger.target_met_1e4 = true` / `verdict = PASS_USER_MEDIAN_LE_50` 是**对已被改动代码的声明**；在交付态代码上**实测为红**（两次独立，6/6 样本 >50）。→ 与"测试输出与闭合声明矛盾"同构 = **SOFT_BLOCK SB-B**。

### 3.3 人类裁决与 pack on（HC-1 / SC-1 / EC-3）

- 裁决留痕：`note.md:320,323,324`（"WP-09 1e4 用 median ≤50ms（当前 PASS）；max/p95 不作门"、"WP-09 pack on + WP-08 retention"）、`tasks.md §2.7:149 / §2.8:155`、`ledger.user_verdict`、`pack_default_decision{decision:on, product_change_this_round:false}`。→ **留痕一致**。
- 代码事实独立核对：`_node_pack_enabled()` `raw is None → return True`（`tree.py:117-119`），`pack_enabled = compact and vector and node_pack`（`tree.py:1546/1707`），与"默认 on"一致；`CUI_TREE_NODE_PACK=0` 回退可用（v3 对照本次实测：`packs=0`、`fmt3`、`written 304`、`restart_ok`）。
- **限制**：裁决本身只有**锚点记录**，本叶无法独立验证人类原话（见 §5）。方向层面未见漂移（格式/几何优化 + pack on 均经授权；全部文档明确"不宣称闭合"）。

### 3.4 OB-2…OB-6 逐项处置核实（对照 R1 观察项）

| R1 项 | R1 要求 | 本轮实际 | 判定 |
|---|---|---|---|
| **OB-1** 判据口径（median vs max/p95） | 人类裁决 | `note.md:320`/`tasks.md:149` 记录：**median ≤50 为门、max/p95 仅记录不作门** | **已闭合**（裁决留痕；前提见 §3.2 已被代码变更推翻） |
| **OB-2** pack 默认 on/off | 人类裁决 + 明确 retention 承接 | 裁 **on**；`retention_owner=WP-08`；代码默认 on（独立核对）；本轮产品零改动（`product_changed_this_round=false`，与 mtime 一致） | **已闭合**（实体：裁决锚点 + `tree.py:117-119`） |
| **OB-3** sqlite GC blob hash | 归 WP-08，修后补跑真实 sweep | WP-08 已修（`WP08_GC_RETENTION_FS.md §1`：RED→GREEN）；**本叶复跑实测 `gc.aborted=false`、`tombstoned=606`、`verify_after_ok=true`** | **已闭合（落在 WP-08）**；但 **WP-09 文档未同步**（仍写"恒 `CUI-E-226`/未修"） |
| **OB-4** `tasks.md §3.2` 台账回填 | 补 WP-09 行 `actual_agent_id`/状态 | **未做**：`tasks.md:191` 仍为 `待回填（启动后）` / `未开始`，而同一文件 `tasks.md:64` 已写"pack on…1e4 median PASS" | **未闭合（且为 R1 明示的闭合前置）** |
| **OB-5** 表述（L4 独立 vs GL-A 混列） | 头部口径统一 | WP-09 主文档已分列（`RESULTS_FINAL:13` 等）；**但** `tasks.md:64/133` 仍以 `36.87/45.22/34.45/39.77` 并列无标注；**且** `2/6 (59.91, 52.81)` 计数错误（实为 **3/6**，漏 `50.3669`） | **部分闭合**（主文档 ✅ / 锚点与计数 ❌） |
| **OB-6** git baseline 注 | 明示无机械 diff baseline | `ledger.git_baseline` + 文档已写；本叶复核 `git status → ??`、`git ls-files → 0` | **已闭合** |

补充（HC-3 状态传递）：
- **retention 归属已落地但 WP-09 台账未回写**：代码含 `_pack_max_chain()`（默认 **8**）、`_pack_compaction_enabled()`（默认 on）、`compact_packs`（`tree.py:126–156, 468–600, 1876–1885`）；WP-08 证据 `WP08_GC_RETENTION_FS.md §2`（1e4 链深 max 8 / compact 13→1）。而 `ledger.residuals[0]` 与 `RESULTS_FINAL:38` 仍写"prev 链随 checkpoint 增长、retention 后续/归 WP-08"→ **残差已过时**（方向偏保守，非假闭合并）。
- **`note.md:326` / `tasks.md:161` 记 "pack chain max3"，代码默认 `_DEFAULT_PACK_MAX_CHAIN = 8`**（3 是 WP-08 测试用 env 值）→ 锚点与代码不一致（WP-08 侧文档问题，非 WP-09 独有）。

### 3.5 结构与工程合理性（P3 / EC-2 / SC-2）

- **结构/回归在测量版本上真绿**：本次复跑仍全绿（`pack_format_4` / `packed_not_in_cas`(0) / `restart`(10 000, verify 12 583) / `proof_ok` / `prev_chain_ok` / `control_arm_green→tamper_red` / `missing_pack_red` / `missing_packed_node_red` / `rollback_self_contained`）——**红只红在时延判据**，不是崩溃/结构错。
- **但工程面出现"性能回归被藏进默认路径"的模式**：把"冷启 O(chain)"的已知残差实现为**每次 apply 的 O(chain) 全量解码**（`_pack_chain_depth`），使默认路径变慢而现有回归网（f38 / tree / vector / canonical）**不测 Δ100**，因此无人发现。→ **判据与回归网不对齐**（HC-1 / SC-2）：WP-09 的唯一性能门没有进入 WP-08 的回归清单。
- **审查节点落位**：性能门放在 W3 收口时一次性评审，而 `tree.py` 在 W6（WP-08）仍被修改 ⇒ 修正窗口在验收之后才打开（P3 典型形态）。

### 3.6 三值状态（逐检查点）

| 检查点 | 三值 | 依据 |
|---|---|---|
| pack 默认 on（裁决 + 代码） | **已闭合** | 裁决留痕 + `tree.py:117-119` + 回退可用 |
| 1e4 Δ100 ≤50ms（**测量时快照** 22:30） | **已闭合** | 4 个独立中位 34.45–45.22，逐样本复算吻合 |
| 1e4 Δ100 ≤50ms（**当前交付态代码**） | **未闭合（实测红）** | 73.94 / 76.19ms，6/6 >50；v3 ctrl 55.72 |
| legacy `COMPACT=0` RED | **已闭合** | 112.40 > 50 |
| 1e5 61.28（非目标） | **已闭合（记录）** | 61.2802，3/3 >50 |
| pack 结构 / restart / 篡改 / 回退自包含 | **已闭合** | 本次复跑 structural 全 true |
| crash / baseline / 读回 / f38 / redteam（历史轮） | **已闭合（R1 已核）** | 本次未复跑（§5） |
| GC 无损（真实 sqlite） | **已闭合（转 WP-08 后）** | 本次复跑 `aborted=false`；`swept=0`（无可清扫？未深究） |
| retention / compaction | **已闭合（WP-08）**，WP-09 台账未回写 | 代码 + `WP08_GC_RETENTION_FS §2` |
| `tasks.md §3.2` 台账回填 | **未闭合** | `tasks.md:191` |
| `checklist.md` WP-09 闭合信号行 | **未闭合（结构缺口）** | checklist 全表无 WP-09/Δ100 行（C-AD-7 属 WP-06 resume） |
| `can_close_wp09=false` | **正确** | ledger:12；GN-004/人类 `[V]` 均未闭 |

### 3.7 假闭合 / SOFT_BLOCK 判定

- **任务级假闭合：否**——全部收口文档明确"不是已闭合"、`can_close_wp09=false`，未见把 BLOCKED 当 PASS（`A_pack_delta` 的 preflight BLOCKED 已如实披露并另跑 `_v2`）。
- **判据级矛盾：是**——`target_met_1e4=true` / `PASS_USER_MEDIAN_LE_50` 在交付态代码上被实测推翻（§3.2）⇒ **SB-B 成立**。
- SB-A（方向漂移）否；SB-C（批量模板化确认）否。

## 4. 结论等级

**警示放行（CAUTION-PASS）**，附 **SOFT_BLOCK：SB-B（PASS 声明与实测输出矛盾）**。

- 对"**文档/台账包**"：可交主线程（证据链真实、数字未被篡改、残差与未闭合项大体诚实）。
- 对"**WP-09 闭合 / 以 PASS 形态交人类 `[V]`**"：**阻断**——必须先在**冻结的交付态代码**上重测通过；当前实测为红。
- `can_close_wp09` **应保持 `false`**（本审查即为 GN-004 门，人类 `[V]` 亦未给）。

## 5. 未独立验证项（不得伪装已证伪）

1. **人类裁决原话**（median ≤50 为门、pack on、retention 归 WP-08）：仅有 `note.md`/`tasks.md`/`ledger` 记录，**无 question/裁决回执可核** → "裁决存在"基于执行者留痕，未独立验证。
2. **`runtime.py`/`storage.py`/`checkpoint.py` 的具体改动内容**：模块14 全树 git 未跟踪、无 before/after 快照 → 无法 diff；仅由行为（f38/crash/baseline 历史绿）间接支持。
3. **f38 / redteam / crash / canonical parity / tree·vector 契约**：本次未复跑（只跑 3 个性能 case），采信历史 L4 与 WP-08 记录（`103/37`、`14/45`、`55/16`）。
4. **回归归因的精确权重**：`_pack_chain_depth`（每次 apply 全链 pack 解码）为最可能主因，但**未 profile 拆分**；`_encode_pack_bytes` 手写拼接的占比未知。
5. **本机负载对绝对值的贡献**：v3 对照显示当前机器较测量时慢约 9ms（pack 中位 45→74，差 29ms）；剩余 ~20ms 归因于代码而非负载，但"绝对中位在当前机器=74ms"不等于"在测量时机器上也是 74ms"——两侧均未在同一窗口复跑旧版本（旧版本已不可复现：`tree.py` 无快照回滚点是 `after/` 快照，可作对照但需另立脚本）。
6. **1e6 / dev / live**：未跑（按用户裁决不跑 1e6）。
7. **`gc.swept=0`** 是否意味着"dead 未回收"：未深究（属 WP-08）。

## 6. 后续动作

1. **〔阻断闭合〕重测**：在**冻结的交付态代码**（当前 `tree.py` 129 998 B / `2026-11-16 08:34`）上重跑 1e4 Δ100（6 轮中位，F40 + heavy lock），并**同时**跑 v3 对照以做差中差。**未通过前 `target_met_1e4` 不得保持 `true`、不得交人类 `[V]`**。→ 责任：GL-A（证据）+ WP-08（性能修复）。
2. **〔性能修复，建议优先级最高〕**：消除 checkpoint 热路径上的 O(chain) pack 解码（`tree.py:1876-1877` → `_pack_chain_depth`）；可行方向：**在 root 上持久化 chain depth**（写入时 +1、compaction 时清零）或缓存"已解码 pack"的 `prev` 指针，避免每次 `cbor.loads` 整包。修复后须给出差中差（pack vs v3）回落至 ≤0ms 的证据。
3. **〔OB-4 必改〕**：回填 `tasks.md §3.2` 的 WP-09 行（逐字 `actual_agent_id`：L1 `ses_e297c783dffe4cORmnwN9ofk9E`、L2 续优化 `ses_e2080c289ffekfVKMJkSleYlDM`、L3 `ses_e297c23cdffeLgU3c0bPKfpbux`、L4 V3 `ses_e21475b0affeft6P2Q0VSasZ2w`、L4 PACK `ses_e21298e31ffeP8g9gC9gDU0Hp4`、L4 PACK FINAL `ses_e2061a777ffeKjXEjpEQ7hy4E8`、GL-A `ses_e2a4c9f89ffeS4EFuhR8gGecXY`），状态改为"未闭合（待重测）/ 已交付证据"。
4. **〔披露修正〕**：A 轮 `samples_over_50_run_A` 应为 **`3/6 (59.9064, 52.8073, 50.3669)`**（现为 2/6），`OB_CLOSEOUT §4` / `VERIFY_REPORT_FINAL_PACK §2.2` / `ledger` 同步。
5. **〔残差同步〕**：`ledger.residuals` / `RESULTS_FINAL` 的"retention 后续""GC 恒 E-226"改为"WP-08 已交付（chain max 8 / compaction 默认 on；E-226 已修）"，并注明默认值是 **8**（非 note/tasks 的 3）。
6. **〔锚点结构〕**：`checklist.md` 补 WP-09 行（判据 = 1e4 Δ100 6 轮中位 ≤50；独立证据 = `verify/runs/**` + 本叶复跑；复算 = median 复算命令），否则"证据面"缺该判据（P4 残留）。
7. **〔变更档〕**：`.trae/documents/20261113_模块14_WP09_Delta100优化.md` 未同步 pack-on 裁决与 median 口径，且 §5.7 仍留"字面目标达成（临界 PASS）"，`status` 仍 `修复中` → 补"裁决 + 口径 + 重测状态"，保留旧文引文。
8. **〔送达人类〕**：SB-B 必须由主线程经 `question` 送达（呈现：本审查 §3.2 表 + 两次复跑证据 + 差中差），人类裁定"重测优先 / 接受口径变更 / 其他"；**本审查不代裁**。

## 7. 写面自证 / task_id

- 本叶**只写**：`test_reports/f37/drift/anchor-discovery/gn004/WP09_R2/{GN004_REVIEW_R2.md, MEASUREMENTS_R2.json, runs/**}`。
- 复跑装置经**唯一入口** `test_reports/_harness/test_entry_adapter.py` + `heavy_case_lock.py run --owner GN004-WP09-R2`；3 个 case 均 `case=120s / whole=120s`（无越权墙）、`no_window`、`PIPE` 未用、`orphans=[]`、`held=false`（锁已释放）；附带写入 `test_reports/_harness/heavy_case_last_run.json` 与 `.heavy_case.lock`（装置自身状态文件，无法规避）。
- 复算脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\gn004_wp09_r2_medians.py`（仅内存读取，不属工程写面）。
- 未写：`cui/**`（只读）、`public/**`、`tests/**`、`.trae/specs/**`、`current-note.md`、`landing/GL_A/WP09/**`、`.eureka/**`、`.anchors/**`。
- **本叶 `task_id`**：由**拉起方**从 `task` 工具返回结果逐字捕获（本叶不自报 ID；不自填 `subagent_type`）。

---

### 证据一跳
- 本叶复跑：`gn004/WP09_R2/runs/20261116T_r2_pack_default/`、`..._r2_v3_control/`、`..._r2_pack_default_r2/`
- 历史 L4：`landing/GL_A/WP09/verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/**`
- 代码事实：`modules/模块14_崔判官系统/cui/root/tree.py:{117-119,126-156,468-490,1876-1885}`
- WP-08 交付：`landing/GL_C/WP08/WP08_GC_RETENTION_FS.md §1/§2`
- 台账缺口：`.trae/specs/f37-anchor-discovery/tasks.md:64` vs `:191`
