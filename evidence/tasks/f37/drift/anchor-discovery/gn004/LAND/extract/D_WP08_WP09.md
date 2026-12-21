# D · 只读取证叶：WP-08（P0 / C-AD-14 / 8 态 / G-7 / GC / BLK-9）与 WP-09（pack 性能 R3）

- 角色：LAND-GN004 / 只读取证叶 D
- 日期：2026-11-16
- 边界：**只读**；未改任何文件（本文件为唯一写入）；未跑测试/探针/dev/live；未启停进程；未 pip；未弹窗。
- 方法：原文逐份读取（`read` / 只读 `grep` / 只读 PowerShell 取 mtime+sha256）；产品文件只做静态核对；关键数字在能复算处用原始样本重算。
- 长路径前缀约定：
  - `WP08/` = `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/`
  - `WP08I/` = `test_reports/f37/drift/anchor-discovery/impl/wp08/`（P0 / pack_depth / pack_fs / wiring / verify2 等实际实现证据根）
  - `WP09/` = `test_reports/f37/drift/anchor-discovery/landing/GL_A/WP09/`
  - `SCN/` = `test_reports/f37/drift/anchor-discovery/scenarios/`

---

## 〇、产品侧只读静态核对（实测 mtime / size / sha256）

| 文件 | size (B) | mtime（本地） | sha256（实测） | 与文档声明 |
|---|---:|---|---|---|
| `modules/模块14_崔判官系统/cui/core/runtime.py` | 109910 | 2026-11-16 16:58:52.501 | `3CC29712BCE38DF9EFDAA7C4E20EC967E8E04BCA5498BCDD6972DEECF7A8AF07` | 与 `BLK9_FINAL_GREEN.md:12` 一致 |
| `modules/模块14_崔判官系统/cui/compat.py` | 25367 | 2026-11-16 16:59:52.784 | `80EFC429A6CF0D4EF8F49C86D32512AC0BD8A8584B7DCB6788694FCFC43EB6A0` | 与 `BLK9_FINAL_GREEN.md:13` 一致 |
| `modules/模块14_崔判官系统/cui/lock.py` | 14235 | 2026-11-16 16:06:15.728 | `8DB831FC7D644E05D656A2DCF84FE90E1C71AC47B6640AAA15364BACB80A1202` | 与 `VERIFY_P0.md:111` 前缀一致 |
| `modules/模块14_崔判官系统/cui/root/tree.py` | 133748 | 2026-11-16 09:48:28.783 | `AF767FF7BB5643D56B1905CD924EA65FEAC397B4756FC0A54E915ABB61DD70E3` | 与 `WP09_R3_MECH_VERIFY.md:131`、`MEASUREMENTS_R3.json:8-9` 一致 |
| `modules/模块14_崔判官系统/cui/root/nodes.py` | 49381 | 2026-11-15 22:11:50.833 | `326876322CE018612050157908D371D8C0E5B2DD5DDB72DB3582C09A9481EB41` | 与 `WP09_R3_MECH_VERIFY.md:132` 一致 |
| `modules/模块14_崔判官系统/cui/core/lock.py` | 949 | 2026-11-05 07:52:28.682 | （未取） | 仅为 `cui.lock` 的惰性 `__getattr__` 转发 shim（本文件 L1-27），**不是** P0 修改的锁实现 |

**接线核对（原文）**：

- `cui/core/runtime.py:1110` `def checkpoint(...)`；函数体第一条语句 `:1119 gate = self.closure_gate()`，随后 `:1120-1125` 不通过抛 `CUI-E-403`，再 `:1126 self._require_ready("checkpoint")` —— 即 **`closure_gate()` 在 `_require_ready`/`write_session` 之前**。
- `runtime.py:452 set_closure_policy` / `:463 closure_gate`（无 policy → `ALLOWED/no_policy`）。
- `cui/compat.py:81 _closure_policy`（pending→`REJECTED`；provider 抛错→`REJECTED/pending_unavailable`；`homura_down`→`PENDING_ARBITRATION`；否则 `ALLOWED`）。
- `cui/compat.py:371 closure_preflight`；`:389-390` 无参时委托 `self._closure_policy()`。
- 任务描述中“`cui\core\` 下 compat.py/lock.py/tree.py”与实仓路径不完全一致：compat/lock 在 `cui/`，tree 在 `cui/root/`；`cui/core/lock.py` 只是 shim。已按实仓路径核对。

---

## 一、WP-08 P0：21 案（20 PASS / 0 FAIL / 1 UNDECIDABLE）

**来源**：`SCN/RUN_REPORT.md:12-40`；机读汇总 `SCN/evidence/RUNNER_ROLLUP.json`（`counts_current_per_case = {"PASS":20,"UNDECIDABLE":1}`，本叶实读）。

| 案 | 当前 verdict | reason / 关键观测（`RUN_REPORT.md`） |
|---|---|---|
| A-F01 | PASS | ROOT 1B 篡改 → attach 显式 `CUI-E-213`；写回自愈（`:16`） |
| A-F02 | PASS | ROOT↔checkpoint digest 不一致 / registry 缺失组合均 fail-closed（`:17`） |
| A-F03 | PASS | 删 content blob → `verify.ok=false` + `missing_content`（`:18`） |
| A-F06 | PASS | ghost root → 非 ready / 显式错误（`:19`） |
| A-F07 | PASS | 删 registry → 从 journal 恢复 head（`:20`） |
| A-F09 | PASS | registry+journal 双丢 → 显式 / 非静默 seq=0（`:21`） |
| A-P01 | PASS | partial → `not_ready` + `CUI-E-900`；无 checkpoint → `CUI-E-901`（`:22`） |
| A-P04 | PASS | 五值互不同形；`items==0 ∧ partial` 不确认空（`:23`） |
| A-C01 | PASS | GREEN_EMPTY 40/40；GREEN_SEED 41/41；RED_OLD 21（`:24`） |
| **A-C02** | **PASS（复跑）** | 第二写者只读 + `CUI-E-216`；`lock_status().result={acquired:false, reason:"lock_held_in_process", holder_pid/instance}`；释放后可写（`:25`） |
| A-S01 | PASS | `count==0` 静默丢被识别为 RED（`:26`） |
| A-S04 | PASS | 停机 50 变更 → lag 50 非 FRESH；rebaseline 后 FRESH（`:27`） |
| A-B01 | PASS | `oversize_blind` + `DEGRADED`、`bytes_read=4096`、blind=2（`:28`） |
| **A-B07** | **UNDECIDABLE** | 桥接线存在；但无 `last_cui_seq` 水位 / replay API / 断连 freshness 面；真实断连需 dev/live（`:29`、`:87-91`） |
| A-R02 | PASS | preempt p95 0.649ms、slice max 26.5ms、ratio real_bounded 0.983、RSS 102.0MB（`:30`） |
| B-COL-02（1e4） | PASS | 半片 cancelled + reader not_ready；同代 resume 10000/dup=0（`:31`） |
| B-COL-02（1e5） | PASS | 同上，100000/dup=0（`:32`） |
| B-COL-03 | PASS | 五值互不同形（`:33`） |
| B-MW-01 | PASS | 顺序两实例 40/41；RED 21；busy `IDX-E-BUSY`/`CUI-E-206`（`:34`） |
| **B-HOM-01** | **PASS（复跑）** | Homura 停摆 `DEGRADED`+missed=4；动态 `closure_preflight` 三态（`:35`） |
| **B-REC-01** | **PASS（复跑）** | `BUDGET_EXHAUSTED`+`coverage=partial`+`paused=true`；cursor fsync；resume 278/300（`:36`） |
| B-RET-02 | PASS | RED 链深 13；GREEN max≤3；compact chain_after=1（`:37`） |

**A-B07 原文 reason（机读）**：`{"case":"A-B07","verdict":"UNDECIDABLE","reason":"bridge_disconnect_not_runnable_headless",...}`（`SCN/evidence/runner_f40/run2_b_r/02_probe_a_boundary_res_scn.py/stdout.log:1`；同文亦见 `f40_ab_ab07b/01.../stdout.log:1`）。子项机读：`last_cui_seq_watermark_present=false`、`bridge_freshness_state_present=false`、`replay_api_present=false`（同目录 `progress.txt:6-8`），而 `bridge_wiring_present=true`、`sse_dispatch_present=true`、`d2_live_event_applied=true`（`:3-5`）。

**A-C02 关键数值/状态（P0 修复轮）**：

- `P0_THREE_RED.md:12`：修复 = `cui/lock.py::_acquire_once` 失败分支落 `self._result`；实测“第二写者 `lock_status()["result"].reason=lock_held_in_process`（跨进程 `lock_held` + 子 pid），holder_pid/instance 可读；`CUI-E-216` 仍拒；释放后可写；1e4 观测 10000”。
- `VERIFY_P0.md:46-51`：探针侧 `lock_status().result` 空（P0 FAIL 唯一失败子项）；独立侧非空、reason 同上；真跨进程子进程 pid 28300 持锁 → `reason=lock_held`；1e4 `10000/10000` 结果非空；释放后 `result.reason=acquired`。
- RED 反事实：`assert result is None` → `AssertionError`（`VERIFY_P0.md:52`）。

**B-REC-01 关键数值/状态**：

- `SCN/RUN_REPORT.md:36`：1e4：`round_wall_s=0.05` 耗尽 → `BUDGET_EXHAUSTED` + `coverage=partial` + `paused=true` + `undecided_ranges[0].from/reason`；cursor `schema="cui.reconcile.cursor/1"`、`state=PAUSED`、`cursor_fsynced=true`；resume 从 `last_key` 续跑 **278** 条（**22+278=300**，无重做），`coverage=complete`、`paused=false`、`undecided_ranges=[]`。
- `P0_THREE_RED.md:13`（GL-C 复跑，1e4 不同语料）：`files=2561/4353`、`BUDGET_EXHAUSTED/partial/paused=True`、cursor 落盘 `cursor_fsynced=True`、`resume_from==last_key`、续跑不重头（**2561+7439** / **4353+5647=10000**）。
- `VERIFY_P0.md:59-69`：独立复算同形态；`resume_from==last_key`；`4353+5647=10000`；RED 三条反事实（耗尽后 complete / 无字段 / 重头）均 `AssertionError`。
- 已知探针缺陷：`probe_b_hom_rec_ret_scn.py:426` 对 `budget_exhausted_cursor_contract` **硬编码 `False`**（`VERIFY_P0.md:68,123`；`P0_THREE_RED.md:28`）——P0 场景仍红，产品面已由 GL-C 探针证明。

**B-HOM-01 关键数值/状态（`closure_preflight` 三态）**：

- `SCN/RUN_REPORT.md:35,80`：pending（`closure_relevant=null`）→ `REJECTED`/`closure_relevant=true`；Homura down → `PENDING_ARBITRATION`/`homura_not_fresh`；无 pending + FRESH → `ALLOWED`/`closure_relevant=false`。
- `B_HOM_01_WIRING.md:22-28`：动态接线后 `checkpoint()` → `closure_gate()` → host policy；Homura down / pending / provider 抛错均 `CUI-E-403`，`details.state` 可观测；raw runtime 无 policy → `ALLOWED/no_policy`。
- `.anchors` 前后 `{exists:False,count:0}`；pending `deepcopy` 前后逐字相等（`B_HOM_01_WIRING.md:30`）。
- 独立核验：`VERIFY_P0.md:16` P0 正则命中 `True/True/False`（行 331/343/350）；`.anchors` 零写、pending 不变。

**F40 状态词（P0 轮）**：`P0_THREE_RED.md:20` 通道 A `PASS 1`、独立 `PASS 5`，`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`VERIFY_P0.md:19` 明确“**PASS 5/5（仅表示脚本在墙内自然退出 0，不是产品判据）**”。

---

## 二、C-AD-14：四项定义 / 两套数值 / 人类裁决出处 / 旧结论

### 2.1 四锚原文（逐字）

- `checklist.md:45`：
  > `| **C-AD-14** | 让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 四指标探针 | 四项同时成立才可声明 | **PASS（product I/O；preempt 0.62–0.69ms/slice 24–27ms/RSS 82–102MB/ratio 0.93–1.07；CPU-spin 2.06–2.64 残差）** |`
- `spec.md:482`：
  > `| **C-AD-14** | 对账让路四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB） | WP-08 | 探针四指标 | PASS/FAIL/UNDECIDABLE |`
- `topology.md:502`：
  > `**C-AD-14**（preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB **四项同时**成立）`

### 2.2 四项指标定义原文（`C_AD_14_METRIC_ALIGNMENT.md:40-43`）

| 指标 | 定义（原文摘录） | 门方向 |
|---|---|---|
| preempt p95 | “从**抢占触发**（注入/prompt 在飞、checkpoint 发布在飞、距人类输入<2s、avail<6144MB 或 RSS>1GB）到对账**停在抢占点**（每 64 files / 4 MiB / 1 s，三者先到）的**让路延迟**；单位 ms。次级：max≤200ms” | ≤50ms |
| 注入 ratio | “`injection_p95_during / injection_p95_idle`：**分子 = 对账期注入 p95**，**分母 = 空闲注入 p95**；单位比值（无量纲）。即「对账把注入拖慢的倍数」” | ≤2.0 |
| slice | “后台对账**单片预算**：files ≤20,000/片、bytes ≤64 MiB/片、time 软墙 15s / **硬墙 20s**；整轮 ≤300s；**任一维度先到即 slice 结束**。门量 = `slice_wall`；单位 s” | ≤20s |
| RSS | “本进程常驻内存；单位 MB/GB” | <1GB |

- 方向更正：`C_AD_14_METRIC_ALIGNMENT.md:30` 明确“四锚与 lifecycle-plan 对 ratio 与 slice **均为 `≤`**，**不是 `≥`**；任务描述中的「ratio≥2.0、slice≥20s」与原文不符；**无需改阈值 / 改方向**”。
- slice 与测试窗分离：`C_AD_14_METRIC_ALIGNMENT.md:45` “`slice≤20s` 是**对账单片的硬墙**；测试执行的时间墙是另一条——「四项指标探针单案 ≤120s」”。

### 2.3 两套数值（产品 I/O vs CPU-spin）

**A. 产品 `reconcile_walk`（`cui/core/runtime.py` + `storage.iter_oids_interruptible`）**

| 指标 | 通道 A（Leaf-3） | 独立（Leaf-4） | 出处 |
|---|---|---|---|
| preempt p50/p95/max (ms) | 0.411 / **0.621** / 0.670 | 0.396 / **0.685** / 0.701 | `C_AD_14_MEASURED_PRODUCT.md:17-18` |
| slice（gate；1e4） | 1 片；files 10000；bytes 20,560,000；wall **27.61ms** | 1 片；10000；20,560,000B；wall **24.50ms** | `:28` |
| ratio real_full | 1.069 | 0.928 / 0.926 | `:41` |
| ratio proxy_full | 0.848 | 1.119 / 1.094 | `:39` |
| ratio real_bounded | 1.040 | 0.893 / 0.981 | `:40` |
| RSS peak | 102.17MB | 82.3MB | `:49` |

- during 定义（产品本轮）：`:34` “本轮 during = **单次在飞产品 walk**（sqlite I/O，释放 GIL）”。
- **CPU-spin 高负载对照**：`:43` “proxy_full 2.944 / real_full 2.930；proxy_full 3.088/3.843；real_full 2.061/2.639”；`:57` “独立核验用 **CPU-spin 对照**复现 `real_full` **2.06–2.64** ⇒ **两组数字不可跨定义互比**；阈值 `≤2.0` 未变。”
- **口径结论**：`:58` “ratio 是否 ≤2.0 **取决于 during 工作负载定义**；在固定口径（含暖机）前，**不得**以单组数字宣称稳定达标。`D-T4`（暖机/负载敏感）。”
- 规模边界：`:72` “**`UNDECIDABLE(scope)`** —— 1e6 / production-scale 的 ratio/slice/RSS 未测；ratio 的 during 定义（I/O vs CPU）未冻结前不得作为稳定门判定。”

**B. 接线前 `reference_loop`（L4 机制，非产品）**（`C_AD_14_MEASUREMENT.md`）

- `:7` “`implementation = reference_loop (L4 mechanics; NOT wired product)` —— 产品尚无接线的 reconcile/preempt 循环; ... **不得**据此宣称产品已具备该循环。”
- `:21-24` preempt GREEN p95 1.498/1.282ms（RED 178.40/136.1651ms，红/绿 ~106×）。
- `:33-35` slice gate 208.35/173.20ms（sensitivity 10 片）；`:44-46` ratio real_full **2.1346 / 2.2404**（**2.13–2.24**）；`:55` RSS 48.184/47.402MB。
- `:73` “产品**无 reconcile/preempt 接线** ⇒「产品 C-AD-14 四项是否成立」= **`UNDECIDABLE(implementation=reference_loop)`**。”
- `:26` “**本文件不作 PASS/FAIL 判定。**”

### 2.4 「during = 产品 I/O」人类裁决出处

**文件内可核到的原始记录（均非 question 回执，而是规格/台账对裁决的转述）**：

| 出处 | 原文 |
|---|---|
| `.trae/specs/f37-anchor-discovery/note.md:333` | “**用户裁决（2026-11-15）**：**C-AD-14 during = 产品 I/O**；**WP-04 桥接线 / WP-06 生产接线 / WP-08 场景压测（两 subagent 发散 + 脚本）/ MDLT 必补**；**端到端才闭合**；最终 = 文档同步 + LAND-GN004 + [V]。” |
| `.trae/specs/f37-anchor-discovery/tasks.md:217` | “**C-AD-14 during = 产品 I/O**（confirmed；CPU-spin 2.06–2.64 残差）。” |
| `WP08/GL_C_WP08_CLOSEOUT.md:10` | “**C-AD-14 = PASS（产品 I/O）**——人类 2026-11-15 裁决 `during = 产品 I/O`；preempt p95 0.62–0.69ms / slice 24.5–27.6ms / RSS 82–102MB / ratio 0.93–1.07；**CPU-spin 2.06–2.64 残差保留**（最终 `[V]` 须显式接受 I/O 口径）。” |
| `WP08/ledger.json:132` | `"c_ad_14": {"status": "PASS(product_io)", "basis": "human ruling 2026-11-15: during = 产品 I/O; ...", "residual": "CPU-spin ratio 2.06-2.64 > 2.0 retained; final [V] must explicitly accept I/O definition"}` |
| `land/verify/LAND_VERIFY_UPDATE.md:20/37/49` | “**C-AD-14 已按人类 2026-11-15 裁决 = `产品 I/O` 记账 PASS**；但 CPU-spin ratio 2.06–2.64 残差保留，最终 `[V]` 需显式接受该口径。” / “**PASS（产品 I/O；人类 2026-11-15 裁决）**” / “BLK-1 **已由人类裁决降级** … 人类 2026-11-15 裁 **`during = 产品 I/O`**” |

**诚实边界**：**未发现独立的人类裁决原文文件或 question 回执**。最接近的首手落盘是 `note.md:333`；其余均为转述。WP09 R3 审查同样记录“人类裁决原话 … 无 question 回执可核”（`gn004/WP09_R3/GN004_REVIEW_R3.md:133`）。

### 2.5 「四项同时成立」旧结论是否仍存在

- **仍在（带“历史/superseded”标注）**：
  - `WP08/WM_CAD14_ROUND.md:32` 表格仍写 `GATE 有界段 ~100 行（保真） … 四项全过 → PASS`；但 `:26` 已标“**〔历史 · superseded〕** 本节为 2026-11-15 代理口径下的条件性记录（O-6）… **不再代表现状**”，并在同段给出产品 I/O 口径。
  - `WP08/C_AD_14_METRIC_ALIGNMENT.md:19/22/25` 仍引用 `checklist.md:45` / `spec.md:482` / `topology.md:501` 的“四项同时成立”原文（作为口径对齐的基线）。
  - `checklist.md:45` 的**判据文本本身**仍是“让路四项同时成立 … 四项同时成立才可声明”（只是状态列已改为 PASS(product I/O)）。
- **仍存在但已明确“条件性/不可无条件绿”**：
  - `WP08/WM_CAD14_ROUND.md:36` “**C-AD-14 = 条件性** … **不得写成无条件绿**”。
  - `WP08/impl/wm/verify/VERIFY_WM.md:93` “**proxy-sensitive / conditional PASS**：`unconditional=false` … 不得在未声明代理粒度的情况下把 C-AD-14 写成无条件绿灯。”
- **与 PASS 相反的现行/历史判定**：
  - `WP08/C_AD_14_MEASURED_PRODUCT.md:72` 仍保留 **`UNDECIDABLE(scope)`**（1e6/生产规模、during 定义未冻结前）。
  - `gn004/WP08_R2/GN004_WP08_R2_REVIEW.md:15/87` “**C-AD-14 只能且应当记为 `UNDECIDABLE(scope)`**：四项「同时成立」不满足”; “四项「同时成立」：**不成立**（ratio 无冻结定义）→ C-AD-14 = `UNDECIDABLE(scope)`。**正确。**”
  - `land/verify/LAND_VERIFY_REPORT.md:36` “**C-AD-14 = UNDECIDABLE(scope / during_def)（provisional）** … 不得写 PASS / FAIL”。
  - `land/verify/LAND_VERIFY_SUMMARY.json:13` `"cad14_status": "UNDECIDABLE(during_def/scope) / provisional"`.

> **判读**：现行口径的分歧点不是数字，而是“during 定义是否已由人类冻结”。WP08/ledger/LAND_VERIFY_UPDATE 采用“人类已裁 I/O → PASS(product I/O)”；GN004 R2 与 LAND_VERIFY 基线采用“定义未冻结 → UNDECIDABLE(scope)”。两者并存，**不得只引一侧**。

---

## 三、C-AD-16：8 态 producer / 无 producer / PARTIAL

**8 态枚举（原文）**：`facts_cad14_cad16.json:4-13` =
`["FRESH","STALE","DEGRADED","UNKNOWN","REBUILDING","INITIALIZING","QUARANTINED","DRAINING"]`；`source_state_enum_count=8`（`:14`）。同 `VERIFY_WP08.md:244`。

| 分类 | 状态 | 原文/证据 |
|---|---|---|
| **有 producer（4）** | `FRESH` / `STALE` / `DEGRADED` / `UNKNOWN` | `VERIFY_WP08.md:244`：“仓库内**字面量 producer** 只见 `FRESH / STALE / DEGRADED / UNKNOWN`（`cui/core/freshness.py L32-37`；d2 产 FRESH/DEGRADED）”。`facts_cad14_cad16.json:15-30` 的 modules 0/14 扫描只列 `FRESH/DEGRADED`（`u0_anchor_d2.py`）；该文件自注“caller-supplied values are pass-through”（`:40`）。 |
| **无 producer（4）** | `REBUILDING` / `INITIALIZING` / `QUARANTINED` / `DRAINING` | `VERIFY_WP08.md:244`：“`REBUILDING / INITIALIZING / QUARANTINED / DRAINING` **未发现内部来源**。”；`facts_cad14_cad16.json:31-38` 的 `unproduced_states` 甚至列 6 个（含 STALE/UNKNOWN，静态扫描口径偏窄）。 |
| **判定** | **PARTIAL / UNDECIDABLE** | `SCN/RUN_REPORT.md` 外：`WP08/RESULTS.md:81` “**PARTIAL / UNDECIDABLE** … 其余 4 态（含 INITIALIZING/DRAINING）无内部来源 → 不硬凑”；`WP08/GL_C_WP08_CLOSEOUT.md:55` “**PARTIAL/UNDECIDABLE**”；`checklist.md:264` “C-AD-16 | PARTIAL（4/8）”。 |

- **healthz 子项**（不同判据）：
  - `probe/results/CAD16.json`：2000 次 `per_call_mean_ms=0.011556`、`per_call_max_ms=0.012852`、`bounded_under_5ms=true`、`still_ready=true`，`status=PASS`（仅 healthz）。
  - `verify/results/CAD16.json`：`per_call_mean_ms_2000_calls=0.012342`；200 vs 2000 文件 median `0.011167 → 0.011424`；`scaling_ratio_10x_data=1.023`；`scope="healthz O(1) sub-item only; 8-state coverage is a separate static audit"`。
- **状态词**：**没有**把 8 态写成 PASS；`LEAF3_REPORT.md:194` “**C-AD-16 不得写 PASS**：healthz 子项 PASS，8 态覆盖子项 PARTIAL”；`VERIFY_WP08.md:28` 同。
- **口径注**：`WP08/impl/probe/LEAF3_REPORT.md:190` 只报 `FRESH/DEGRADED` 为 producer，独立叶发现 `STALE/UNKNOWN`（`VERIFY_WP08.md:94,271`）——**producer 计数有分歧，但 PARTIAL 结论不变**。

---

## 四、G-7 / C-AD-18

### 4.1 `root_pointer.stale` 是否 null

**是 null。原文+机读证据**：

- `WP08/impl/verify/results/G7.json:15-18`：
  ```json
  "green_root_pointer": {
    "rollback": null,
    "stale": null
  },
  ```
  （同文件 `:21 "green_state": "degraded"`、`:12-14 "green_reasons": ["attach_gates_failed"]`、`:10-11 "green_read_root_213": true / code "CUI-E-213"`。）
- `WP08/impl/verify/VERIFY_WP08.md:147`：“**GREEN**（真实 `read_root` 交叉校验） | state = **degraded（非 ready）**；`root_pointer={rollback:null, stale:null}`；`reasons=["attach_gates_failed"]`；直接 `storage.read_root()` → **`CUI-E-213`**”。
- 同文件 `:151-153`：“本场景 journal 头可恢复，`_root_pointer_stale` 保持 `None`；fail-closed 由 `_health_gates_ok` 捕获 `CUI-E-213` → `_degrade("attach_gates_failed")` 实现。**因此 `root_pointer.stale` 字段为 null；显式信号是 `state=degraded + reasons=[attach_gates_failed] + CUI-E-213`。** 若 C-AD-18 的“显式 `stale`”被严格读作“`root_pointer.stale != null`”，本场景**不满足该字面字段**（属口径/实现差异，不是产品静默）”。
- `WP08/RESULTS.md:51`：“C-AD-18 要求「非 ready / 显式 stale」；本轮达成**非 ready**（degraded + CUI-E-213），但 `status().root_pointer.stale` 字段实测 `null`（reason=`attach_gates_failed`）。”
- `WP08/ledger.json:118` `"caveat": "status().root_pointer.stale field is null; ... NOTE 2026-11-16: ... the explicit stale field remains null (non-ready via degraded + CUI-E-213 still holds)."`

### 4.2 C-AD-18 判据原文（`checklist.md:50`）

> `| **C-AD-18** | ROOT↔journal digest 不一致 ⇒ 非 ready / 显式 `stale`；未实现前不得宣称「registry 缺失 + ROOT 篡改」组合 fail-closed | WP-08 注入 case（G-7）+ `root_pointer.stale` + 消融 | 注入 + 观察 + 反事实 | 未测（G-7 未验证） |`

（同 `spec.md:486`；`checklist.md:266` 现行状态列已改为 `PASS（非 ready） | stale=null 残差`。）

### 4.3 达成方式（degraded + `CUI-E-213`）

- 注入：清空 `checkpoints` 表 + 翻转 ROOT 1 字节（`impl/g7_f2/LEAF2_REPORT.md:41-49`；`probe/results/G7.json:5-13` selfcheck 全 true）。
- GREEN：`state=degraded`、`read_root()` 抛 `CUI-E-213`、`reasons=["attach_gates_failed"]`（`impl/verify/results/G7.json:9-18`）。
- RED 消融：旧“仅长度校验”`read_root` 同注入下 `state=ready`，判据必红（`G7_RESULT.json:14-15 "RED_old_behavior_ready": true`）。
- 写回：`ready` + `read_root` 原文（`G7_RESULT.json:20-23`）。
- G-1：老代 ROOT → `ready` + `rollback="older_checkpoint"`（`G7_RESULT.json:23-25`；`VERIFY_WP08.md:149`）。
- registry 非空 + ROOT 篡改：storage 短路，api `_check_root_pointer` 构造期抛 `CUI-E-213`（`VERIFY_WP08.md:155-164`；`G7_RESULT.json:26-28 "pref1_explicit_213": true`）。
- **口径差**：判据是 `非 ready / 显式 stale`（斜杠）；本轮满足“非 ready”，不满足 `stale != null` 字面字段。`checklist.md:266` 记 `PASS（非 ready）` + `stale=null 残差`；`CLOSEOUT.md:51` 记“字面「非 ready / 显式 stale」已满足「非 ready」”。

---

## 五、GC / retention / fs（keep-roots、red→green、`GC_REPRO.json` 真值）

### 5.1 keep-roots 语义（原文）

- `WP08/WP08_GC_RETENTION_FS.md:54`：
  > `| GC-KEEP-ROOTS | keep-roots 语义收紧：未保留的旧 root blob 会被回收（retention 语义） | 主线程/人类知悉 |`
- `WP08/ledger.json:157`：
  > `{"id":"GC-KEEP-ROOTS","severity":"recorded","owner":"main thread / human","detail":"tightened retention: old root blobs not kept are reclaimed; human acceptance pending"}`
- `gn004/WP08_R2/GN004_WP08_R2_REVIEW.md:155`（O-8）：“**GC keep-roots 语义收紧**（行为变化）：只保留 `keep_roots` 可达 blob；未保留的旧 root blob 会被回收，回滚到未保留旧 root 会缺 blob。已登记 GC-KEEP-ROOTS，但属可观察语义变更。” 建议“人类显式确认接受该 retention 语义（非仅「知悉」）”。

### 5.2 red → green 证据

| 阶段 | 原文/机读 |
|---|---|
| RED（pre-fix） | `WP08/impl/wp08/pack_fs/LEAF2_SMOKE_RESULT.json#A.red`：`aborted=true, code=CUI-E-226, reason=hash_mismatch`；`tombstoned=0/swept=0`；dead blob 与旧 root 仍在（`WP08/WP08_GC_RETENTION_FS.md:14`；GN004 R2 `:95` `abort_oid=bd08d43f…`）。 |
| GREEN（post-fix） | 不中止；`tombstoned=2`（dead blob + 旧 root）→ `swept=2`；dead 消失、live 可读、旧 root 消失、`entries=[b,c,d]`、`verify ok`（`WP08/WP08_GC_RETENTION_FS.md:16`）。 |
| live 仍拒 | `sweep(live)` 仍抛 `CUI-E-226`（`:17`；GN004 R2 `:94` `sweep` 仍拒 live `:1043`）。 |
| 独立复现 | `abort_oid` 逐字相同（`gn004/WP08_R2/GN004_WP08_R2_REVIEW.md:96`）。 |

### 5.3 `GC_REPRO.json` 是 RED 还是 GREEN（核对）

**是 GREEN（post-fix 复现），不是 RED。** 机读（`WP08/impl/wp08/pack_fs/GC_REPRO.json`）：

- `:58 "aborted": false`、`:59 "code": null`、`:60 "reason": null`、`:61 "abort_oid": null`；
- `gc_pass1.tombstoned` 恰 2 个 oid（`:63-66`）、`marked_count: 49`（`:68`）；
- `gc_pass2.swept` 同 2 个 oid（`:75-78`）；
- liveness：`live_blob_readable: true`、`dead_blob_present: false`、`old_root1_present: false`、`entries_after_gc: ["b.txt","c.txt","d.txt"]`、`verify_after_gc.ok: true`（`:81-97`）；
- `cas_oids_before_gc: 8` → `after_gc: 6`（`:55,98`）；`old_pack_still_live_via_prev_chain: true`（`:99`）；`ok: true`（`:100`）；`wall_s: 0.15`（`:101`）。

**标签纠错已发生**：`WP08/WP08_GC_RETENTION_FS.md:14` 明确“**注**：`pack_fs/GC_REPRO.json` 为 **post-fix GREEN**（`aborted=false`、`tombstoned=2`、`swept=2`、`ok=true`），**不是 RED 证据**（旧引用已更正，O-5）”。GN004 R2 O-5（`:152`）是这次纠错的来源：旧文把 `GC_REPRO.json` 当 pre-fix RED，实际为 GREEN；真 RED 在 `LEAF2_SMOKE_RESULT.json A.red`。**核对结论：纠错后的现行文本正确；若只看旧引用会误判。**

---

## 六、BLK-9：F40 run4 9/1、专用 f38 批 PASS、D-T4 原文

### 6.1 F40 run4 与专用 f38 批

- `WP08I/p0/wire/evidence_f40_run4/summary.json`：`run_id=20261116T090530Z_34700`；`counts={"PASS":9,"FAIL":1,"BLOCKED":0,"UNDECIDABLE":0,"STALL":0,"TIMEOUT":0}`；`exit_code=1`；`wall_actual_total=36.129s`（`:102-112`）。
- 唯一 FAIL = `01_LEAF_W_SMOKE.py`（即 `reg_f38` 案）：`stdout.log:1` `{"case": "reg_f38", "ok": false, "duration_s": 25.646}`；`result.json` `status=FAIL/exit_code=1/reason=nonzero_exit:1`。
- 专用 f38 批：`WP08I/p0/wire/evidence_f40_reg_f38/summary.json`：`run_id=20261116T090335Z_31304`；`counts={"PASS":1,"FAIL":0,...}`；`exit_code=0`；wall 23.624s。其 case `result.json` `status=PASS`，`LEAF_W_SMOKE_RESULT_reg_f38.json` 内 `103 passed, 37 subtests passed`。
- **run4 失败原因原文**（`WP08I/p0/wire/LEAF_W_REPORT.md:64,89`）：
  > “run4（把 reg_f38 排到首案、冷态起跑）同样只在该时序子项 FAIL（`PASS=9 / FAIL=1`，`wall_actual_total=36.129s`），其余 9 案全 PASS；隔离单案则 `103/37 PASS`。确认是负载敏感 flake，非词元/非产品回归”
  >
  > “`test_a_rto` 因 `full-section RTO p50 within 500ms` 失败（`1 failed, 102 passed, 37 subtests`）。`evidence/cui_anti_disaster/rto.json`（run4）实测：`full_section p50=582.97ms / min=483.06ms / max=712.71ms / mean=588.70ms`，而 `single_path p95=0.508ms`、`applied_counts` 全 100——即**整段回滚延迟整体上移**（非某个断点），是热文件系统 rollback 在机器负载下的时延放大；`closure_gate()` 对 raw runtime（test_a_rto 用 `create_runtime`，未装 policy）只返回常量 `no_policy` dict，开销 O(1)、与 500ms 量级无关。经隔离单案复跑即 `103/37 PASS`；直跑亦 `103/37 PASS`。判为 **D-T4（flake / 负载敏感）**：**不是词元失败、不是产品回归**，不得写成产品红/绿”。
- **D-T4 归因原文（BLK-9 最终轮）**（`WP08/BLK9_FINAL_GREEN.md:36-40`）：
  > “`test_a_rto` 的 full-section **p50 门=500ms**：本轮 p50 **456.8–463.7ms**（通过，但余量 36–43ms，薄）；`max` 偶发 **554.2/575.0ms**（>500，但门是 p50，非 max）。”
  > “结论：**D-T4（负载/页缓存敏感）** 仍登记为残差；本轮未触发 FAIL，**未改 tests、未放宽断言**。若需消除不确定性 → 安静窗隔离多跑（需人类授权）。”
- **单一全绿批次**（BLK-9 关闭依据，`:29-33`）：重跑叶 **103 passed/37 subtests，18.43s，test_a_rto PASS**（RTO full p50 463.7/min —/max 554.2）；独立交叉 `103/37 17.07s PASS`（p50 403.0/max 484.6）；独立叶自跑 **103/37 19.28s PASS**（p50 456.82/min 392.06/max 575.00）。
- **BLK-9 判定原文**（`:49`）：“**BLK-9 可关闭（重跑证据层面）**：当前代码存在**单一全绿 f38 批次（103/37）**（重跑 + 独立各一次），B-HOM 三态动态观测 PASS，指纹一致；`test_a_rto` 的 **D-T4 薄余量**作为已知负载敏感残差保留（非 FAIL）。最终产品红/绿与整体闭合仍归主张者 / GN-004 / 人类。”
- **文档小矛盾**：`WP08/B_HOM_01_WIRING.md:37` 写“F40：实现 **7 PASS/1 FAIL**（上轮 f38 词元红，已由重构消除）”；但 run3/run4 均为 **9 PASS/1 FAIL**，run1/run2 为 7/1（本叶实读 `evidence_f40{,_run2,_run3,_run4}/summary.json`）。即“7/1”指早期轮次，未在该句标明轮次。
- **证据路径污染（D-T5 样式）**：`WP08I/p0/wire/LEAF_W_SMOKE_RESULT_reg_f38.json` 的 mtime = **2026-11-16 18:18:25**，晚于 run4 case（17:05:57）；其内容为 `reg_f38.ok=true`（103/37），而 run4 的 `stdout.log` 为 `ok:false`。说明该**共享结果文件被后续运行覆盖**；不能单独以该文件回溯 run4 当时的失败态（run4 case 自身的 `stdout/result` 与 `progress.txt` 保留失败态）。

---

## 七、WP-09：pack 性能 R3（逐项数值 + 文件行）

### 7.1 5/5 median

- **5 次独立测量（pack on / cache on）**：`38.9494 / 43.6423 / 43.5048 / 41.4107 / 49.6005 ms`，全部 ≤50（`WP09/ledger.json:57-63`、`:376-382`；`WP09/RESULTS_FINAL_20261115.md:55`；`WP09/verify/VERIFY_REPORT_FINAL_PACK.md:19`）。
- 最差 = **49.6005**，**余量 0.40ms**（`WP09/ledger.json:64`、`GN004/WP09_R3/MEASUREMENTS_R3.json:30-31`、`:92`）。
- 重算校验（本叶用原始样本复算）：`49.6005` 的原始 6 样本为 `54.0525, 44.376, 44.9847, 45.1484, 623.6655, 60.9331`，中位 = `(45.1484+54.0525)/2 = 49.60045` → 报告 49.6005，**1/3 命中 >50**（54.0525/623.6655/60.9331）。`MEASUREMENTS_R3.json:89` 明确“pass depends on the lower middle value being round0=54.05 rather than round5=60.93; if r0>60.93 the median would be (45.1484+60.9331)/2=53.04 > 50”。
- 脆弱性原文（`MEASUREMENTS_R3.json:92`）：“channel-A near-gate pass (0.40ms) is warm-up-placement dependent; the 4 independent runs have >=6.36ms margin. Gate is median-of-6 (human ruling), so the pass is criterion-conformant but not a stability proof.”

### 7.2 rerun 6 样本与 1/6 >50

- `WP09/rerun_20261116/run2/pack_default_r3`：6 样本 `[51.8917, 41.5344, 49.2283, 46.8771, 48.2196, 43.3349]`；中位 **47.54835 → 47.5483**；`samples_over_50 = 1/6`（仅 51.8917）；`f_median_le_50ms=true`；`machinery 5/5`（`RERUN_R3_REPORT.md:49-53`；`WP09/verify/VERIFY_REPORT_FINAL_PACK.md` 不涉此轮）。
- 本叶复算：排序后 `41.5344,43.3349,46.8771,48.2196,49.2283,51.8917`，中位 `(46.8771+48.2196)/2 = 47.54835`，与报告一致；>50 仅 1 个。
- 对照 v3：6 样本 `[62.4232, 53.4375, 53.3169, 61.4559, 65.5158, 48.3969]`，中位 **57.4467**，`5/6 >50`（`RERUN_R3_REPORT.md:59-62`）。
- 适配器六值：`run_id=20261116T024855Z_31324`；`PASS=3 / FAIL=1 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；`exit_code=1`；`wall_actual_total=39.847s`（`run2/summary.json:2,60-70`）。四 case：pack_default PASS 11.37s；v3_control **FAIL** 12.397s `nonzero_exit:1`；f38 PASS 13.95s；crash PASS 2.083s（`:30-59`）。
- **状态词**：v3 的 FAIL 被明确标为 **probe 判据 RED（非产品门）**：`RERUN_R3_REPORT.md:42,64,122`；`run2/summary.json` 自身只记 `nonzero_exit:1`。

### 7.3 V3 / cache-off 非产品门

- V3（`CUI_TREE_NODE_PACK=0`）：独立 **56.925ms**、通道 A **71.0707ms**，均 >50；`depth_calls_total=0`（不走本缓存）；`all_le_50=false`（`MEASUREMENTS_R3.json:95-108`；`WP09_PACK_DEPTH_O1.md:30`）。
- ledger 口径：`"delta100_f_v3_fallback_ms": {... "verdict": "NON_PRODUCT_SCOPE_RESIDUAL", ... "scope": "pack off fallback; not the product 50ms gate"}`（`WP09/ledger.json:69-77`）；`RESULTS_FINAL_20261115.md:58` “V3 scope：pack off 56.9–71.1 >50 为 **scope 残差，不纳入产品 50ms 门**；pack on 才是产品路径”。
- cache-off 红先证：独立 **75.2507 / 73.4947**；通道 A **87.5037**；均 >50；`cbor_in_depth_series=[1..6]` 随链深增长（`MEASUREMENTS_R3.json:113-128`；`WP09_PACK_DEPTH_O1.md:31,40`）。
- F40：通道 A `PACK_DEFAULT PASS`；V3/CACHE_OFF 为 probe RED（`WP09_PACK_DEPTH_O1.md:35`；`MEASUREMENTS_R3.json:174-178`：V3_CONTROL FAIL (probe RED exit 1; measurement result, not adapter failure)）。
- 旧值覆盖：ledger 仍留 `"L4": 46.59` 与 `historical_verdict="PASS_FALLBACK_FUNCTIONAL (pre-O1; superseded for scope)"`；`MEASUREMENTS_R3.json:109-111` 明确“current-code V3 56.9-71.1 > 50 vs ledger 46.59 … needs attribution … before citing 46.59 as current”。

### 7.4 compaction 轮

- O(1) 仪器：`compaction_round = {round: 7, rebuild_calls: 1, checkpoint_ms: 801.4722}`（`MEASUREMENTS_R3.json:143`）。
- 测量轮离群：`49.6005` 的 6 样本中含 **623.6655ms**；`WP09_PACK_DEPTH_O1.md:33,47` 记“第 5 轮 compaction 单轮 **537ms**（未进入 median 中间两值）”。
- 归因未证：`GN004/WP09_R3/GN004_REVIEW_R3.md:95` “**“compaction 537ms” 归因未被器械证明** … 537ms 更可能是 **fsync/IO 尖峰或继承的 `CUI_TREE_PACK_MAX_CHAIN<8` 下的 compaction**。报告把它写成“属 compaction O(n)”属**未证因果**。”
- 门盲区：`GN004_REVIEW_R3.md:97` “**50ms 门对 compaction 盲**：默认 max_chain=8 时，每 8 个 checkpoint 有 1 轮 O(n) compaction（o1 实测 801ms；LEAF_F 1e4 冒烟 585ms）。median-of-6 不覆盖该轮。retention 已裁归 WP-08 ⇒ 非 WP-09 阻断，但人类 [V] 应知悉”。
- env 记录缺口：`MEASUREMENTS_R3.json:188-192` “adapter uses env=dict(os.environ) … wrapper only pops CUI_TREE_NODE_PACK / CUI_TREE_PACK_DEPTH_CACHE; CUI_TREE_PACK_MAX_CHAIN / CUI_TREE_PACK_COMPACT not popped and not recorded … 通道 A 的 49.60 可能运行在与独立 harness（显式 pop→默认 8）不同 的 retention 条件下”。

### 7.5 `can_close_wp09` 原文

- `WP09/ledger.json:12`：`"can_close_wp09": false,`
- `WP09/ledger.json:13`：`"closeout_status": "docs_complete_pack_on_r3_mechanical_pending_gn004_human",`
- `GN004/WP09_R3/GN004_REVIEW_R3.md:117`：`| can_close_wp09 | false（正确） | ledger:12 |`
- `GN004/WP09_R3/GN004_REVIEW_R3.md:130`：“对「WP-09 闭合 / 交人类 [V]」：**不得宣称闭合**；`can_close_wp09` **保持 false**。”
- `WP09/WP09_R3_MECH_VERIFY.md:25`：“**可交主线程：是。** 但 **不得宣称 WP-09 闭合**（`can_close_wp09=false`；GN-004 汇总 + 人类 `[V]` 未完成）。”
- `WP09/OB_CLOSEOUT_20261115.md:15`：`can_close_wp09=false` 不变（GN-004 + 人类 `[V]`）。

### 7.6 补充：回归 / 证据完整性

- f38：`103 passed, 37 subtests passed in 12.48s`；`checks={exit_zero:true, passed_103:true, subtests_37:true, no_failed_marker:true}`（`WP09/WP09_R3_MECH_VERIFY.md:68`；`rerun/RERUN_R3_REPORT.md:68-70`）。
- crash：`confirmed=1000, seq=1, root=66c50d…ebab`；reopen `last_seq=1`、`tree_entries=1000`、`state=ready`、`integrity_check=ok`；`journal.event_rows=1000`；`reverse.records_total=1000, digests_ok=true`（`RERUN_R3_REPORT.md:76-78`）。
- `EVIDENCE_MANIFEST.json`：`count=38`、`generated_at=2026-11-16T10:50:28`、`files` 数组 38 项；R3 机械核验复算 **38/38 sha256 全匹配、0 缺失**（`WP09_R3_MECH_VERIFY.md:75`）。
- R3 最终核验：`FAIL：无`；7 项全 PASS（`WP09_R3_MECH_VERIFY.md:10-24`）；剩余 MINOR-09/10 等文本级（`:144-154`）。

---

## 八、状态词核查（BLOCKED / UNDECIDABLE / PARTIAL 是否被写成 PASS；F40 exit0 是否被当产品 PASS）

| # | 检查点 | 结论 | 证据 |
|---|---|---|---|
| 1 | 21 案 P0 的 PASS | **是场景 verdict（headless），不是产品整体闭合**；文档明确“WP-08 整体不闭合” | `SCN/RUN_REPORT.md:39`；`WP08/GL_C_WP08_CLOSEOUT.md:32,64-68`；`WP08/RESULTS.md` 无整体 PASS |
| 2 | A-B07 UNDECIDABLE | **未被写成 PASS**；唯一 UNDECIDABLE，reason 机读 | `RUN_REPORT.md:29,39`；`RUNNER_ROLLUP.json` counts 20/1 |
| 3 | C-AD-16 8 态 PARTIAL | **未被写成 PASS**；healthz 子项单独 PASS | `RESULTS.md:81`；`VERIFY_WP08.md:28`；`checklist.md:264` |
| 4 | G-7 | “非 ready” PASS，但 `stale` 字段 null 已如实标注；**机读 JSON 有轻微标签过度**：`verify/results/G7.json:19 "green_stale_explicit": true` 与同文件 `:15-18 stale: null` 并存 | `VERIFY_WP08.md:153` 已纠正为“stale 字段未置位”；`RESULTS.md:51` 同 |
| 5 | C-AD-14 | **既写 PASS(product I/O) 又写 UNDECIDABLE(scope)/UNDECIDABLE(product_wiring)/UNDECIDABLE(proxy_scope)**；不是单纯的 BLOCKED→PASS，而是“定义依赖型 PASS” | PASS 侧：`checklist.md:45`、`CLOSEOUT.md:10`、`ledger.json:132`；UNDECIDABLE 侧：`C_AD_14_MEASURED_PRODUCT.md:72`、`GN004/WP08_R2/...:15,87`、`LAND_VERIFY_REPORT.md:36`、`note.md:321-322,341,347` |
| 6 | F40 exit0 = 产品 PASS？ | **未被写成产品 PASS**；多处显式“F40 PASS = 脚本墙内 exit 0，不是产品判据” | `VERIFY_P0.md:19`；`GN004/WP08_R2:125`；`BLK9_FINAL_GREEN.md:5`；`WP09/RERUN_R3_REPORT.md:120` |
| 7 | WP-09 run2 `exit_code=1`（1 FAIL） | **未被写成产品整体 PASS**；FAIL 明确归 v3 probe RED（非产品门）；pack 案单独 PASS | `run2/summary.json:60-70`；`RERUN_R3_REPORT.md:42,64,122`；`ledger.json:271` |
| 8 | `tasks.md:63` “MDLT PASS” | **状态词偏强（需打问号）**：LAND_VERIFY 记录通道 B “整体仍非全量（仅 MDLT 最小注入 PASS）”；BLK-5 仅“部分解除” | `tasks.md:63`；`land/verify/LAND_VERIFY_UPDATE.md:17,53` |
| 9 | WP-09 `verdict=PASS_USER_MEDIAN_LE_50` | **判据级 PASS，不是闭合**；`can_close_wp09=false` 同文件 | `WP09/ledger.json:12,15,23-31` |
| 10 | GC `GC_REPRO.json` | **曾把 GREEN 当 RED 引用，现行文本已纠正** | `WP08_GC_RETENTION_FS.md:14`；GN004 R2 O-5 |

---

## 九、一致性矛盾（ledger vs RESULTS vs CLOSEOUT vs verify）

### 9.1 WP-08

| # | 矛盾/漂移 | 原文 |
|---|---|---|
| C1 | `ledger.verdict` 是旧口径，`ledger.verdict_current` 是新口径；机器读 `verdict` 会得到旧结论 | `ledger.json:97` `"verdict": "... C-AD-14/双投影 pending WP-06；fs 退役/8态/g7-stale 待裁"`；`:98` `"verdict_note": "上条 verdict 为旧表述引文 ... 现行见 verdict_current"`；`:99` `verdict_current` = C-AD-14 PASS(product I/O) |
| C2 | `ledger.items.c_ad_14.status = PASS(product_io)` vs `C_AD_14_MEASURED_PRODUCT.md:72 UNDECIDABLE(scope)` vs GN004 R2 `UNDECIDABLE(scope)` | 见 §2.5 |
| C3 | `ledger.write_surface_self_proof.did_not_write` 现已不含 runtime/tree/nodes（已纠正）；但 `did_not_write_note` 自述“旧表述把 runtime.py / checkpoint.py 同列 did_not_write 与 B-HOM/B-REC 实际写面矛盾” | `ledger.json:186-192`；GN004 R2 O-7（读的是旧 129 行版本，`:154`） |
| C4 | `checklist.md` §1 三行仍“未测/未测（G-7 未验证）”，§4/§5 已改为 PASS/PARTIAL/PASS | `checklist.md:45/47/50` vs `:262/264/266`；GN004 R2 O-1 已指出，仍未同步 |
| C5 | `B_HOM_01_WIRING.md:37` “7 PASS/1 FAIL” vs run3/run4 “9 PASS/1 FAIL” | 本叶实读 4 个 `summary.json`；`LEAF_W_REPORT.md:62,64` 明确 9/1 |
| C6 | `LEAF_W_SMOKE_RESULT_reg_f38.json`（mtime 18:18）内容 `ok=true` vs run4 `stdout.log` `ok:false` | 共享证据文件被后跑覆盖（D-T5 样式）；run4 case 自有证据保留 FAIL |
| C7 | `GL_C_WP08_INTEGRATION_ADDENDUM.md` 编码损坏（mojibake），本叶无法干净全文读取 | GN004 R2 O-6 `:153`；本叶实读同样为乱码 |
| C8 | `RESULTS.md` §1/§6 与 `CLOSEOUT.md` §0/§2 保留旧 `BLOCKED(pending_WP06)` / “未改 runtime.py” 文本，但均标注“历史/旧表述引文”并有 2026-11-16 状态更新 | `RESULTS.md:11,79`；`CLOSEOUT.md:13,27-29,54` |

### 9.2 WP-09

| # | 矛盾/漂移 | 原文 |
|---|---|---|
| W1 | `ledger.status` = `r3_caution_pass_pack_on_pending_gn004_human`，而 `CLOSEOUT_FINAL` 头部仍保留旧“1e4 字面目标达成（临界 PASS）/不是已闭合”引文（已声明为旧引文） | `ledger.json:6`；`CLOSEOUT_FINAL_20261115.md:3-6` |
| W2 | 两个 L2 id 并存：`GROUP_CONTRACT.md:199` `ses_e297c561...` vs `ledger.leaves[1]` `ses_e2080...`；ledger 明示“both preserved as-is and NOT merged” | `ledger.json:151,247`；`GROUP_CONTRACT.md:199` |
| W3 | `delta100_f_v3_fallback_ms` 仍留 `L4: 46.59`（历史）与 `current_r3_independent_ms: 56.925` / `channel_a: 71.0707` 并存；`historical_verdict` 已标 superseded | `ledger.json:69-77`；`MEASUREMENTS_R3.json:109-111`；MINOR-02 |
| W4 | `final_results.delta100_f_compact_ms_default_pack.L4_runs = [45.22,34.45,39.77]` 实际是 **pre-O(1)** 历史值（同对象另有 `historical_L4_runs_pre_O1` 同值）；字段名未含 historical | `ledger.json:41-63`；`RESULTS_FINAL_20261115.md:13`；`WP09_PACK_DEPTH_O1.md:29` 的 R3 5/5 才是现行 |
| W5 | `tasks.md:204` WP-09 行仍“待回填（启动后）/未开始”，同文件 `:64` 已写“O(1) 修复完成…GN-004 R3 待审”；`checklist.md` **无 WP-09 行** | GN004 R3 `:87-90`；`TASKS_CHECKLIST_SUGGESTIONS.md:6-18` |
| W6 | 旧 verify 报告 (`VERIFY_REPORT.md` / `VERIFY_REPORT_PACK.md` / `VERIFY_REPORT_V3.md`) 的产品红值（55.4012 / 56.1–71.1 / 73.5896）与 `VERIFY_REPORT_FINAL_PACK.md` 的 45.22/34.45/39.77 并存；旧报告均标“历史/不宣称闭合” | `WP09/verify/VERIFY_REPORT*.md`；`CLOSEOUT_FINAL` 头部与 §10 |
| W7 | `ledger.verdict=PASS_USER_MEDIAN_LE_50` + `target_met_1e4=true` vs `can_close_wp09=false` —— 语义不矛盾（判据 vs 闭合），但机器读取 `verdict` 易误读为产品闭合 | `ledger.json:12,14,15`；GN004 R3 `:130` |
| W8 | `write_surface_self_proof` 列 `cui/root/tree.py`、`nodes.py`，但 `product_changed_this_round=false`；这是“本轮未改、历史轮改”的区分，未写在同一字段 | `ledger.json:341-347,362` |
| W9 | `WP09/verify/VERIFY_REPORT_V3.md` 本叶读取显示 mojibake/乱码（`Get-Content` 默认解码），关键数字仍可辨（73.5896/145.2791/32.0345/103+37）；R3 机械核验用 UTF-8 读取称该档可读（`WP09_R3_MECH_VERIFY.md` 只覆盖旧变更档与 RESULTS/CLOSEOUT，未覆盖 VERIFY_REPORT_V3） | 本叶实读；`WP09_R3_MECH_VERIFY.md:5` 方法声明 |

---

## 十、残差照录（原文要点）

### 10.1 WP-08 残差

| ID | 原文要点 | 出处 |
|---|---|---|
| R4 | `router.db ↔ shard_n.db` 非原子；**不得宣称跨库多写者 root 安全** | `WP08/GL_C_WP08_CLOSEOUT.md:56,68`；`ledger.json:158` |
| WP08-G7-STALE | `root_pointer.stale` 仍 `null`；如需显式字段需 runtime 接线（GL-A 令牌） | `CLOSEOUT.md:51`；`ledger.json:152` |
| WP08-CAD16 | 8 态仅 4 态有 producer；PARTIAL/UNDECIDABLE | `CLOSEOUT.md:55`；`ledger.json:156` |
| GC-KEEP-ROOTS | 未保留旧 root blob 会被回收；**人类接受待定** | `WP08_GC_RETENTION_FS.md:54`；`ledger.json:157` |
| G-1 | ROOT 老代 fallback 仍 ready（`root_pointer.rollback` 可观测） | `CLOSEOUT.md:57`；`ledger.json:159` |
| PACK-PREV-LIVE | pack `prev` 链在 compaction 前整体 live | `WP08_GC_RETENTION_FS.md:55` |
| TOMBSTONE-NS | sqlite `tombstone_ns` monotonic，跨重启非 wall 稳定 | `:56` |
| COMPACT-BUDGET | compaction 成本 O(可达节点)，无单次节点预算开关 | `:57` |
| SCALE | 未跑 1e6 / production-scale | `:58`；`ledger.json:193-196` |
| RATIO-DEF | C-AD-14 ratio 依赖 during 定义 | `:59` |
| CPU-spin | ratio 2.06–2.64 > 2.0 残差；最终 `[V]` 须显式接受 I/O 口径 | `CLOSEOUT.md:10`；`ledger.json:132` |
| P0-REC-PROBE | P0 探针 B-REC-01 子项硬编码 `False`，需场景 owner 更新探针 | `P0_THREE_RED.md:35` |
| P0-HOM-SCAN | P0 B-HOM 仅静态扫描，可“假绿”；动态拒绝由 GL-C 探针覆盖 | `:36` |
| P0-REC-TREE | tree fallback 源 key 无序时续跑可能漏计；本轮 sqlite 有序源不受影响 | `:37` |
| P0-WIN-FSYNC | Windows 目录 fsync `PermissionError` 降级为文件级 fsync；`cursor_fsynced` 仅文件级 | `:38` |
| O-2/O-4/O-8/O-10/O-11/O-12 | `reconcile_walk` 无生产调用者/无触发接线；1e4 结构性绿；GC keep-roots；read-only 注释不准；旧 reader v2 非真实历史；pack compact 默认 ON | GN004 R2 `:149-159`；`landing/GL_C/WP08/GL_C_WP08_CLOSEOUT.md:12` |

### 10.2 WP-09 残差

| ID | 原文要点 | 出处 |
|---|---|---|
| WP09-V3-SCOPE | V3 pack off 56.9–71.1 >50；是否纳入 50ms 预算未裁 | `WP09_PACK_DEPTH_O1.md:53`；`ledger.json:69-77` |
| WP09-COMPACT-O(N) | `_rebuild_pack`/compaction 仍 O(可达节点)（1e4 0.54–0.80s） | `WP09_PACK_DEPTH_O1.md:54` |
| WP09-MARGIN | PACK_DEFAULT 最差 49.60（0.40ms 余量）+ compaction 离群 | `:55`；`MEASUREMENTS_R3.json:92` |
| WP09-STALE-DT2 | 旧 correctness 证据 stale（`all_ok=false`），器械缺陷留痕 | `:56`；`MEASUREMENTS_R3.json:158-162` |
| SCALE | 未跑 1e6 / production-scale | `:57` |
| 1e5 61.28ms | 非 1e4 目标，仅记录 | `RESULTS_FINAL_20261115.md:22`；`ledger.json:124-128` |
| compaction 门盲区 | 50ms gate 不覆盖每 8 checkpoint 的 compaction 轮（0.5–1.7s） | GN004 R3 `:97,150` |
| env 记录缺口 | `CUI_TREE_PACK_MAX_CHAIN` / `CUI_TREE_PACK_COMPACT` 未记录/未归一；537ms 归因未证 | `MEASUREMENTS_R3.json:188-192` |
| 回归二手 | f38 103/37、crash 1000/1000 在 R3 未独立重跑 | `MEASUREMENTS_R3.json:183-186`；GN004 R3 `:99` |
| 台账/checklist | `tasks.md §3.2` 未回填；`checklist.md` 无 WP-09 行；旧档 status 曾未收敛 | GN004 R3 `:87-92`；`TASKS_CHECKLIST_SUGGESTIONS.md` |
| ledger 文本 | `GN-004??WP-09 R3` 分隔符编码残留；GN-004 ID source 非 task 工具结果；`L4: 46.59` 历史值 | `WP09_R3_MECH_VERIFY.md:148-153` |
| git baseline | 模块14 未跟踪，无机械 diff baseline | `OB_CLOSEOUT_20261115.md:71-80`；`ledger.json:276-281` |

---

## 十一、读面清单 / 未读到项 / 未独立验证项

### 11.1 已读（原文）

**WP-08 组包/核验**
- `WP08/{GL_C_WP08_GROUP_CONTRACT.md, GL_C_WP08_INTEGRATION_ADDENDUM.md（mojibake）, GL_C_WP08_WIRING_ADDENDUM.md, GL_C_WP08_CLOSEOUT.md, RESULTS.md, P0_THREE_RED.md, B_HOM_01_WIRING.md, BLK9_FINAL_GREEN.md, C_AD_14_MEASUREMENT.md, C_AD_14_METRIC_ALIGNMENT.md, C_AD_14_MEASURED_PRODUCT.md, WM_CAD14_ROUND.md, WP08_GC_RETENTION_FS.md, WP09_PACK_DEPTH_O1.md, ledger.json}`
- `WP08/impl/probe/LEAF3_REPORT.md`；`impl/probe/results/{G7,CAD16,CRC,F2,OVERSIZE,RENAME,SCALE,facts_cad14_cad16}.json`；`impl/probe/results/WVERIFY.json`（逐字段解析）
- `WP08/impl/verify/VERIFY_WP08.md`；`impl/verify/results/{G7,CAD16,CRC,F2,OVERSIZE,RENAME,SCALE,INVARIANTS}.json`；`impl/verify/results/WVERIFY.json`（逐字段解析）；`impl/verify/independent_result.json`（原文 + 机读失败后按文本摘读）
- `WP08/impl/verify/evidence_f40/{light_20261115T232140,light_20261115T232146,scale_20261115T232242,reg_20261115T232234,invariants_20261115T232441}/summary.json`
- `WP08/impl/wm/LEAF3_REPORT.md`；`impl/wm/verify/VERIFY_WM.md`；`impl/wm/verify/independent_result.json`（grep 关键段）；`impl/wm/verify/evidence_f40/{wm,cad14,cad14_v2,cad14_v3,reg_storage,reg_wp23}/summary.json`
- `WP08/impl/g7_f2/{LEAF2_REPORT.md,G7_RESULT.json,F2_RESULT.json}`
- `WP08/impl/wverify1/LEAF1_REPORT.md`
- `gn004/WP08_R2/GN004_WP08_R2_REVIEW.md`（该目录唯一文件）

**WP-08 P0 / BLK-9 证据**
- `WP08I/p0/verify/VERIFY_P0.md`
- `WP08I/p0/wire/LEAF_W_REPORT.md`；`p0/wire/evidence_f40{,_run2,_run3,_run4,_reg_f38}/summary.json`；`p0/wire/evidence_f40_run4/01_LEAF_W_SMOKE.py/{stdout.log,result.json,progress.txt}`；`LEAF_W_SMOKE_RESULT_reg_f38.json`；`p0/wire/evidence_f40_reg_f38/01_LEAF_W_SMOKE.py/{result.json,stdout.log}`
- `WP08I/pack_fs/GC_REPRO.json`

**WP-09**
- `WP09/{GROUP_CONTRACT.md, CLOSEOUT.md, CLOSEOUT_FINAL_20261115.md, OB_CLOSEOUT_20261115.md, RESULTS.md, RESULTS_FINAL_20261115.md, RESULTS_FOLLOWUP_20261115.md, WP09_R3_MECH_VERIFY.md, WP09_PACK_ON_VERIFY.md, TASKS_CHECKLIST_SUGGESTIONS.md, ledger.json}`
- `WP09/verify/{VERIFY_REPORT.md（关键段）, VERIFY_REPORT_PACK.md（关键段）, VERIFY_REPORT_FINAL_PACK.md, VERIFY_REPORT_V3.md（关键段，含乱码）}`
- `WP09/rerun_20261116/{RERUN_R3_REPORT.md, EVIDENCE_MANIFEST.json, run2/summary.json, run2/pack_default_r3/result.json}`
- `gn004/WP09_R3/{GN004_REVIEW_R3.md, MEASUREMENTS_R3.json}`

**规格/裁决**
- `.trae/specs/f37-anchor-discovery/{checklist.md（C-AD 行）, spec.md（C-AD 行）, topology.md（C-AD 行）, tasks.md（WP-08/WP-09/C-AD 行）, note.md（C-AD-14 裁决段）}`
- `land/verify/{LAND_VERIFY_UPDATE.md, LAND_VERIFY_REPORT.md（关键段）, LAND_VERIFY_SUMMARY.json（关键段）}`
- `scenarios/RUN_REPORT.md`；`scenarios/evidence/RUNNER_ROLLUP.json`（counts）

### 11.2 未读到 / 未读全项

1. `WP08/impl/verify/results/WVERIFY.json`（22KB）**逐字段解析在 PowerShell 失败一次**（`ConvertFrom-Json` 报错），主要字段（status/red/green1/green8/sequential leaf_count）已读到；逐 shard 明细未逐项展开。
2. `WP08/impl/wm/verify/independent_result.json` 仅 grep 关键段（verdict/preempt/ratio/slice/rss/unconditional），未逐 case 全读。
3. `WP09/verify/VERIFY_REPORT.md`、`VERIFY_REPORT_PACK.md`、`VERIFY_REPORT_V3.md` 仅关键段/grep；`VERIFY_REPORT_V3.md` 在本机显示为 mojibake，未以 UTF-8 强制全文复核。
4. `WP09/verify/runs/**` 的原始九件套未逐 case 打开（依赖 `RERUN_R3_REPORT.md`、`summary.json`、`EVIDENCE_MANIFEST.json` 与 GN004 R3 的复算）。
5. `WP09/EVIDENCE_MANIFEST.json` 仅读取结构（count=38、files 数组 38、generated_at），未逐条复算 sha256。
6. `WP08I/p0/{leaf1,leaf2,probe,verify2,rerun,rerun_verify}` 的逐案报告未全读（仅读 P0 汇总 `P0_THREE_RED.md` / `VERIFY_P0.md` / `LEAF_W_REPORT.md` / `BLK9_FINAL_GREEN.md`）。
7. `WP08I/pack_depth/{fix,measure,verify}/*.md` 与 `WP08I/pack_fs/LEAF2_REPORT.md` 未逐份全读（由 GN004 R3 / MEASUREMENTS_R3 / GROUND docs 交叉覆盖）。
8. `gn004/WP09`（R1/R2）与 `gn004/WP08`（R1）未读（不在本叶必读范围）。
9. `.trae/specs/.../checklist.md` 的完整 262+ 行未全文读（仅 C-AD 行与 §4/§5 行）。

### 11.3 未独立验证项（本叶未跑）

1. **未重跑** 任何测试 / 探针 / F40 / 1e4/1e5 / dev / live；所有数字为读取与（能复算的）算术重算，不是新执行。
2. 21 案 P0 的 verdict 未由本叶重跑；仅核对 `RUN_REPORT.md` 与 `RUNNER_ROLLUP.json` 计数。
3. C-AD-14 四指标未重跑；产品 I/O 与 CPU-spin 数值均取自文档/JSON。
4. WP-09 5/5 与 rerun median 本叶已用原始 6 样本复算（47.54835、49.60045），但**未重跑**测量。
5. `EVIDENCE_MANIFEST` 38/38 sha256 未由本叶复算（引 R3 机械核验结论）。
6. 产品文件：本叶**独立实测**了 mtime/size/sha256（见 §〇），但未做行为复跑；`closure_gate` 首行接线为静态读取。
7. 人类裁决原文/回执：**未找到独立原件**；仅见 `note.md:333` 等转述。
8. 1e6 / production-scale：双方均未跑，所有 1e4 结论不可外推。
9. `GL_C_WP08_INTEGRATION_ADDENDUM.md` 编码损坏，**未能全文独立读取**（以 WIRING_ADDENDUM / WM_CAD14_ROUND 替代）。

---

## 十二、本叶结论摘要

1. **WP-08 P0 21 案**：20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07 `bridge_disconnect_not_runnable_headless`）——与 `RUN_REPORT.md` 和 `RUNNER_ROLLUP.json` 一致；A-C02 / B-REC-01 / B-HOM-01 的关键状态与数值均有通道 A + 独立核验原文支撑。
2. **C-AD-14**：四项定义原文清楚（≤ 方向）；产品 I/O 下 ratio 0.93–1.07、preempt 0.62–0.69ms、slice 24.5–27.6ms、RSS 82–102MB；CPU-spin 2.06–2.64（部分文档到 3.84）仍 >2.0。**“during = 产品 I/O”只见转述（`note.md:333` 等），无独立裁决回执**；旧“四项同时成立 → PASS”仍以“历史/条件性”形式存在（`WM_CAD14_ROUND.md:32`，已标 superseded）。
3. **C-AD-16 8 态**：4 个有 producer（FRESH/STALE/DEGRADED/UNKNOWN），4 个无（REBUILDING/INITIALIZING/QUARANTINED/DRAINING）；PARTIAL/UNDECIDABLE，未写 PASS。
4. **G-7**：`root_pointer.stale = null`（机读 `G7.json:15-18`）；以 `state=degraded + reasons=[attach_gates_failed] + CUI-E-213` 达成“非 ready”；未满足 `stale != null` 字面。
5. **GC**：keep-roots 收紧（旧 root 可回收）；`GC_REPRO.json` 是 **GREEN**，真 RED 在 `LEAF2_SMOKE_RESULT.json#A.red`；旧误引已被 O-5 纠正。
6. **BLK-9**：run4 为 9 PASS/1 FAIL（FAIL = `reg_f38` 的 `test_a_rto` RTO p50，D-T4 负载敏感；原文 p50=582.97ms）；专用 f38 批 PASS（103/37）；BLK-9 仅在“重跑证据层面”关闭，薄余量 36–43ms 与偶发 max>500 保留。
7. **WP-09**：5/5 median ≤50（最差 49.6005，余量 0.40ms，暖机位置敏感）；rerun median 47.5483（1/6 >50）；V3 56.925/71.0707（非产品门）；cache-off 红先证；compaction 轮 537ms/801ms 不在 median 门内；`can_close_wp09=false` 原文明确。
8. **状态词**：未见把 F40 exit0 直接写成产品 PASS；主要风险是 C-AD-14 “PASS(product I/O) vs UNDECIDABLE(scope)” 双口径并存，以及 `checklist.md` §1 三行未同步、G-7 JSON `green_stale_explicit=true` 与 `stale=null` 并存的标签过度。
9. **一致性**：WP-08 ledger `verdict` 旧 / `verdict_current` 新；`did_not_write` 已纠正但 note 仍述旧矛盾；WP-09 ledger `L4_runs` 实为 pre-O1 历史、L2 id 双份、`tasks.md`/`checklist.md` 未回填。
