# LAND-GN004 · 只读取证叶 A：WP-02 / WP-05（GL_A）完整读取与证据提取

- 角色：GN-004 独立审查（LAND-GN004）下的只读取证叶 A
- 日期：2026-11-16
- 性质：**只读取证**。未修改任何产品/契约/测试/组包/四锚文件；未运行任何测试/探针/dev/live；未启动或杀进程；未 pip；未弹窗。
- 唯一写入：本文件 `test_reports/f37/drift/anchor-discovery/gn004/LAND/extract/A_WP02_WP05.md`
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf 参考），结论外置（本文件 + 上层复核）。
- 采信纪律：不采信任何二手摘要；下列所有结论均基于打开原文读取（md 全文 / json 解析原文 / 命令行原样 stdout）。

---

## 0. 读面清单（已读 / 未读 / 不存在）

### 0.1 WP-02 已读（路径 + 字节）

| 字节 | 路径（相对 `landing/GL_A/WP02/`） |
|---:|---|
| 12830 | `GROUP_CONTRACT.md`（全文 152 行） |
| 6864 | `CLOSEOUT.md`（全文 93 行） |
| 23261 | `evidence/RESULTS.md`（全文 324 行） |
| 66113 | `evidence/RESULTS.json`（结构化解析：rounds / cases / key_numbers / preflight_refusals） |
| 43658 | `evidence/RAW_EXTRACT.json`（结构化解析：8 个 case 的 adapter/probe/time_wall 字段） |
| 26897 | `verify/VERIFY_REPORT.md`（全文 282 行） |
| 1979 | `leaves/L2/smoke_result.json`（全文） |
| 1846 | `evidence/runs/20261114_wp02_A/summary.json` |
| 1234 | `evidence/runs/20261114_wp02_A2/summary.json` |
| 2386 | `evidence/runs/20261114_wp02_A_preflight_blocked/summary.json` |
| 1218 | `evidence/runs/20261114_wp02_B1/summary.json` |
| 1222 | `evidence/runs/20261114_wp02_B2/summary.json` |
| 1182 / 1187 / 1179 / 1182 / 1182 / 1191 / 1182 / 1187 / 1182 / 1189 / 1186 / 1182 / 1184 | `verify/runs/` 下 13 个 `*/summary.json`（`173700Z_baseline`、`173800Z_reverse`、`173900Z_delta`、`174000Z_red204`、`174100Z_crash`、`174200Z_crash_unconfirmed`、`174300Z_baseline_final`、`174400Z_longpath`、`174500Z_baseline_v2`、`174600Z_reverse_v2`、`174700Z_smallframe`、`174800Z_contract`(FAIL)、`174900Z_contract_v2`） |
| — | `verify/runs/{baseline_v2/baseline_1e4, reverse_v2/reverse_segment_1e4, delta/delta_100, crash/crash_recovery, crash_unconfirmed/crash_unconfirmed_buffer, baseline/baseline_1e4, baseline_final/baseline_1e4}/stdout.log`（原样 JSON 行） |

> 注：`verify/runs/` 实际有 **14** 个含 `summary.json` 的目录（上表列 13 个 + `20261113T174800Z_contract` 已计入；核对计数为 13 个 PASS + 1 个 FAIL = 14 个目录）。见 §2.4-C6。

### 0.2 WP-05 已读（路径 + 字节）

| 字节 | 路径（相对 `landing/GL_A/WP05/`） |
|---:|---|
| 7667 | `GROUP_CONTRACT.md`（118 行） |
| 6022 | `GROUP_CONTRACT_STRICT.md`（56 行） |
| 8126 | `GROUP_CONTRACT_EXT_8STATE.md`（99 行） |
| 7106 | `RESULTS.md`（127 行） |
| 13639 | `STRICT_RESULTS.md`（125 行） |
| 3627 | `RESULTS_EXT_8STATE.md`（40 行） |
| 2948 | `SPEC_ALIGNMENT_EXT_8STATE.md`（25 行） |
| 6183 | `CLOSEOUT.md`（86 行） |
| 21549 | `ledger.json`（全文解析） |
| 16584 | `verify/VERIFY_REPORT.md`（232 行） |
| 9981 | `verify_strict/VERIFY_STRICT.md`（99 行） |
| 11052 | `verify_strict/core_result.json`（40 checks + metrics 解析） |
| 273 | `verify_strict/capture_1e4_result.json` |
| 1185 / 1178 / 1189 | `verify/runs/20261115T142648Z_WP05/{f38,independent,redteam}/summary.json` |
| 1341 / 1183 | `verify_strict/runs/{p2_core_f40,p2_f38_f40}/summary.json` |
| 1191 / 1185 | `verify_strict/runs/{core_f40,f38_f40}/summary.json` |
| 1342 / 1327 / 1336 / 1346 / 1808 / 1329 / 1334 / 1183 / 1642 / 1343 | `strict_evidence_20261116{,_b1,_b1_final,_b1_independent,_b1_independent_final,_o1,_o1_final,_o1_independent,_o1_independent_final,_p2}/summary.json` |
| 468 / 1154 / 879 | `strict_evidence_20261116_b1_independent_final/{b1_capture_1e4_facts.json,b1_f38_facts.json,b1_unit_facts.json}` |
| 469 / 1154 / 795 | `strict_evidence_20261116_o1_independent_final/{o1_capture_1e4_facts.json,o1_f38_facts.json,o1_unit46_facts.json}` |
| 10540 | `strict_evidence_20261116_o1_independent_final/INDEPENDENT_O1_REPORT_FINAL.md` |
| 5438 | `strict_evidence_20261116_b1_independent_final/VERIFY_B1_INDEPENDENT_FINAL.md` |
| 6815 | `strict_evidence_20261116_o1_independent/INDEPENDENT_O1_REPORT.md`（未逐行通读；仅与 FINAL 对照其存在与被 R5 引用） |
| 1184 | `evidence/summary.json`（根 summary，仅 1 case） |
| — | `strict_evidence_20261116_{b1_final,o1_final}/…/result.json`（4 个 result.json 解析）、`o1_final/o1_f38/stdout.log`、`b1_final/b1_f38/stdout.log`、`o1_independent_final/o1_probe/stdout.log`、`probes/o1_independent/probe_observations.json`（25484）存在性 |

### 0.3 WP05_R5 已读（`gn004/WP05_R5/`）

| 字节 | 路径 |
|---:|---|
| 15702 | `GN004_WP05_R5_REVIEW.md`（140 行） |
| 2192 | `audit_r5.json` |
| 159 | `capture_1e4_observations.json` |
| 28902 | `probe_observations.json`（86 checks / 4 red-first / instrument / summary 解析） |
| 1182 / 1183 / 1177 / 1176 | `evidence/summary.json`、`evidence_capture/summary.json`、`evidence_f38/summary.json`、`evidence_unit/summary.json` |
| 2562 / 2653 / 5228 / 2767 | `evidence*/…/result.json`（4 个） |
| — | 4 个 `orphans.json`（均 `orphans=[]`）、4 个 `time_wall.json`（含 `stall_s=90`，见 §4-D6） |

### 0.4 未读到 / 不存在 / 被截断

| 项 | 结论 |
|---|---|
| `WP02/leaves/L1/**` 的 md/json | **不存在**。L1 目录仅 3 个 `.py`（`ablation_check.py` 4162 / `measure_1e4.py` 8190 / `smoke_storage.py` 8107），**无任何 md / result / summary json** ⇒ L1 的「1e3 smoke：durable 明显快于 legacy」自检声明在本目录**无落盘数值证据**（当前不可判定） |
| `WP02/leaves/L2/**` 的 md | **不存在**（仅 `smoke_reverse.py` 17772 + `smoke_result.json` 1979） |
| `WP02` 探针源码（`probes/**`）、`verify/probe_independent.py` | 未读（非 md/json，且本轮为证据提取） |
| `WP05` 探针源码（`probes/**` 5 文件）、`impl/wp05/**`（含 `probe_wp05_8state.py`、`verify/VERIFY_EXT_WP05_8STATE.md`、`artifacts/*.json`） | **未读**。多个组包结论引用这些路径（如 `GROUP_CONTRACT.md:117`），其内容本轮**未独立核对** |
| `WP05_R5/probe_capture_1e4_r5.py`、`probe_gn004_wp05_r5.py` | 未读（.py） |
| 产品源码 `cui/core/freshness.py`、`runtime.py`、`cui/adapters/sqlite/storage.py` | **未读**（只读证据面；代码事实只能引用各报告 file:line，未由本轮复核） |
| `.trae/specs/f37-anchor-discovery/**` 四锚、`.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`、`20261113_模块14_WP02_CUI持久核.md` | **未读**（不在本叶必读范围；各报告对其引用未由本轮复核） |
| 人类 `[V]` 裁决记录 | **未在本读面内发现任何裁决载体**（WP-02 CLOSEOUT 声称「人类裁决」；见 §4-D7，当前不可判定） |
| 编码损坏 | 多处 JSON/md 的 Windows 路径中出现乱码（例：`audit_r5.json` 的 `modules/模块14_崔判官系�?`；`ledger.json` 多处）。属**文件内容本身**的编码问题，非本轮读取错误；影响路径可复用性，不影响已列数值 |

---

## 1. 组包判据原文

### 1.1 WP-02（`GROUP_CONTRACT.md`，frozen 2026-11-13）

- 性质与闭合归属：`GROUP_CONTRACT.md:5`「性质：**组级基线与叶契约**；不产生 PASS；闭合归 F40 证据 + 独立核验 + GN-004。」
- 组目标/验收（`:12-16`）原文：
  - `:12` 「WAL + `synchronous=NORMAL` + 批 500 + 缓存 seq/offset（GAP-P1/P4）。」
  - `:13` 「reverse 256KB 分段 + 清单 + 流式 undo（GAP-P2）。」
  - `:14` 「`CUI_DURABLE_MODE=legacy` feature flag 回退。」
  - `:15` 「验收：1e4 baseline ≤30s、Δ100 ≤50ms、无 `CUI-E-204`、读回 N/N、崩溃恢复（真 kill/重启，不丢已确认写、不产生静默 FRESH）。」
  - `:16` 「证据九件套（F40）；红先证 + 归因锚 + 器械自检。」
- 叶闭合判据（`:78-83`）：L1「1e3 smoke：durable 较 legacy 明显加速；seq/offset/幂等/truncate 契约不破；`CUI_DURABLE_MODE=legacy` 行为等同旧」；L2「1e4 reverse 分段帧 ≤256KB、清单段数/记录数正确、重开恢复 N/N；旧单帧格式不破」；L3「五 case…每判据 RED+GREEN + 器械自检」；L4「独立复跑 + 代码事实核对 + 四值结论」。
- 失败回退（`:111`）：「崩溃恢复失败 | 保留现场；回 W2 检查点；**不得把 BLOCKED 写成 PASS**」。
- 判定与去向（`:150-152`）原文：「**机制面**：…**已实现并经 L4 独立核验（代码事实 + 独立复跑）**。」「**验收面**：`Δ100 ≤50ms` 字面口径 **红**（322–532ms）；`Δ100` storage 口径 30–38ms（≤50ms）。**维度未裁决前不得宣告 WP-02 已验收 / 闭合**。」
- **`can_close` 字段**：WP-02 组包**无** `can_close` 字段；闭合口径 = `§4` 叶判据 + `§10` 判定 + 人类 `[V]`（`:5`、`:151`）。

### 1.2 WP-05 基础契约（`GROUP_CONTRACT.md`）

- `:4`「性质：**组级基线与叶契约**；不产生 PASS；闭合归 F40 证据 + L4 独立核验 + GN-004 + 人类。」
- 判据（`:17-25`）：C-AD-4 四值无静默 FRESH；C-AD-11 watcher-only 永不 FRESH / 停机窗口 STALE-DEGRADED；1e4「`expected=observed=10000`、`capture_ratio=1.0`」；overflow「`count==0` 仅 TRUE+零字节计 overflow」；目录分类；预算「每片 ≤20k files / 64MiB / 15–20s」；回归「f38 四文件 `103 passed + 37 subtests`；测试不改」；红先证；时间墙「case ≤120s、whole ≤300s（本次取 120s）、stall 30s、RSS<1GB、avail≥6144MB」。
- 残差（`:107-113`）：「四值不等同于 … 完整 8 态机（`INITIALIZING/REBUILDING/QUARANTINED/DRAINING` 与 40 迁移）——归 WP-08/LIFE-02」。

### 1.3 WP-05 8 态扩展契约（`GROUP_CONTRACT_EXT_8STATE.md`）

- `:14` 8 态 = 56 有序对 = 40 合法 + 16 非法；`:16-25` 逐 from 列表；`:27` 16 条非法逐条列出。
- `:62` 「**唯一写入口**：所有状态写入必须经 `transition(current,target,evidence)` 查表；`classify` 只算候选、不赋值。表外目标…**保持当前态 + 记 `blocked_transitions` 审计**，不得写状态。」
- `:66` 「**恢复必须走迁移**：`STALE→FRESH`、`STALE→DEGRADED`、`QUARANTINED→*` 非白名单方向一律 blocked；恢复路径为 `STALE/QUARANTINED → REBUILDING → FRESH`…不得用 `on_reconcile` 直接洗白。」
- 验收（`:79-86`）：C-AD-9 56 对全表驱动 / 40 合法全过 / 16 非法全 blocked / 表外 blocked；C-AD-8 Homura 停摆 DEGRADED；C-AD-12 D1–D8 状态层；1e4 10000/10000；f38 103/37；红先证；时间墙「>30s 持 heavy_case_lock」。

### 1.4 WP-05 strict 硬化契约（`GROUP_CONTRACT_STRICT.md`）

- `:7` 「**target 精确匹配**：只接受 `STATES` 原字符串…旧 `strip().upper()` 行为**作废**」
- `:8` 「**所有 `QUARANTINED` 出口（`REBUILDING` / `INITIALIZING` / `DRAINING`）**：必须 `evidence` 为 Mapping 且 `authorized_by` 为非空字符串…**授权成功时**清除 `_quarantine_flag` 与 `_integrity`，并按目标置 `op_in_progress`…未授权时不得清任何隔离标记。」
- `:9` 「**落态/分类一致性前提（O-1）**：`state == classify() == target` 适用于 **armed / 正常 attach** 的 tracker。未 attach（`armed=false`）时 `classify()` 按契约优先级返回 `UNKNOWN`…**B-1 授权出口仍必须落态且清标记**。」
- `:10` 「**DEGRADED → FRESH**：必须 `evidence` 为 Mapping 且五项成立…`source_kind` 存在且非 watcher、`read_only` 存在且为 false、`blind_spots` 存在且为空…**缺任一 → blocked**」
- `:17-20` `on_repair`：「**前置：仅 `QUARANTINED` 可修复**…**授权有效时先 `transition(REBUILDING, merged)` 落态**，只有 `result == REBUILDING` 才清…**不得先清标记再选候选**，transition 被 blocked 时所有标记不变。不得直接写 `_state`。」
- `:29` 「`drain` **拒绝**：`signal("drain", ...)` 抛 `CuiError("CUI-E-100", …)`，不改变状态。」
- **`can_close` 原文**：`:55-56`「独立核验 **PASS 40/40**…**`can_close=false`：仍待 GN-004 + 人类 `[V]`。**

---

## 2. 数值表（逐项 + 出处 + 三处核对 + 冲突）

### 2.1 WP-02 实测数值

| # | 项 | 数值 | 出处（文件:行 / 字段） |
|---|---|---|---|
| 1 | 1e4 baseline（L3） | **13.1499s**（ingest 2.9016 + checkpoint 10.2484） | `evidence/RESULTS.md:56`；`RESULTS.json` `key_numbers.baseline_1e4`；`runs/20261114_wp02_A/summary.json` case `baseline_1e4` PASS wall 32.545 |
| 2 | 1e4 baseline（L4） | **14.3813s**（2.5568 + 11.8245） | `verify/VERIFY_REPORT.md:29`、`:127`；`verify/runs/20261113T174500Z_baseline_v2/…/stdout.log` `elapsed_s=14.3813` |
| 3 | baseline 其余两跑 | 17.4624s；另一跑 37.6s | `verify/runs/20261113T174300Z_baseline_final/…/stdout.log`（17.4624）；`verify/runs/20261113T173700Z_baseline/…/stdout.log`（37.6） |
| 4 | baseline journal | rows 10012 / events 10000 / max frame 360,738B | `RESULTS.md:65`；`RESULTS.json.key_numbers.baseline_1e4.max_stored_frame_bytes=360738` |
| 5 | reverse 分段（L3） | 9 段；payload `[261945×8, 145241]`；max 261,945B | `RESULTS.md:66`、`:73`；`RESULTS.json.key_numbers.reverse_segment_1e4` |
| 6 | reverse 分段（L4） | 9 段；`[261797×8, 166425]`；max 261,797B；stored frame 361,982B | `VERIFY_REPORT.md:32`、`:129`；`reverse_v2/…/stdout.log` |
| 7 | Δ100 字面 F（L3 A 轮） | **387.0162ms**（min 335.1692 / max 435.8543） | `RESULTS.md:57`、`:100-102`；`RESULTS.json.key_numbers.delta_100.measured_ms` |
| 8 | Δ100 字面 F（L3 A2） | **322.5397ms**（min 304.7147 / max 353.2597） | `RESULTS.md:144-145`；`RESULTS.json.key_numbers.delta_persistence_and_full.f_total_ms.median` |
| 9 | Δ100 字面 F（L4） | **531.6346ms**（ingest 41.8478 + checkpoint 489.7868） | `VERIFY_REPORT.md:34`、`:137`；`verify/runs/20261113T173900Z_delta/…/stdout.log` `F.f_total_ms=531.6346` |
| 10 | Δ100 storage P（L3 A2） | **30.0732ms**（ingest 29.4151 + fsync 0.6986） | `RESULTS.md:142-143`；同上 `p_total_ms.median=30.0732` |
| 11 | Δ100 storage P（L4） | **38.0473ms**（36.9304 + 1.1169） | `VERIFY_REPORT.md:34`、`:137`；`delta/…/stdout.log` `P.p_total_ms=38.0473` |
| 12 | 无 204 | durable 全程 0 次；RED=memory N=4000 `CUI-E-204` | `RESULTS.md:58`、`:167-174`；`VERIFY_REPORT.md:30`、`:175` |
| 13 | 读回 N/N | journal/tree/reverse/api = 10000/10000/10000/10000；`state=ready`、`last_seq=1` | `RESULTS.md:59`；`VERIFY_REPORT.md:31` |
| 14 | 崩溃恢复（L3，真 kill） | confirmed 1000；events/reverse/tree 1000；pid **35768**；`integrity_check=ok` | `RESULTS.md:60`、`:82-88`；`RESULTS.json.key_numbers.crash_green` |
| 15 | 崩溃恢复（L4） | confirmed 1000；pid **31996**；root `bb2a3964…ec69f2`；`integrity_check=ok` | `VERIFY_REPORT.md:33`、`:139`；`crash/…/stdout.log` |
| 16 | 未确认缓冲（L4 对抗） | accepted 100 → kill 后 events 0、`last_seq=0`、`not_ready=true` | `VERIFY_REPORT.md:36`、`:141`；`crash_unconfirmed/…/stdout.log` |
| 17 | B1 legacy memory N=4000 | `CUI-E-204`；elapsed 3.494s；失败后 reverse 帧 0 | `RESULTS.md:167-174`；`RESULTS.json.key_numbers.legacy_red_204` |
| 18 | B2 legacy sqlite N=4000 | elapsed **96.843s**；max frame **1,164,705B**；per_event 24.211ms；`delta100_ablation_est_ms=2421.07` | `RESULTS.md:176-183`；`RESULTS.json.key_numbers.legacy_red_time.part_b` |
| 19 | 长路径清单（L4） | 11 段；max payload 261,233；frame 496,933；清单 164,072B；`paths` 截断至 128；N=2000 | `VERIFY_REPORT.md:131`、`:22` |
| 20 | smallframe（L4） | N=50；`single_frame=true`、`segment_count=0`；恢复 50/50 | `VERIFY_REPORT.md:133` |
| 21 | storage contract（L4） | durable commits 0→0→1；legacy 0→3→4；`dedup`/`CUI-E-230`/`CUI-E-303`/truncate 5→4→5/`CUI-E-400` | `VERIFY_REPORT.md:135` |
| 22 | L2 自测（`leaves/L2/smoke_result.json`） | checkpoint 9.962s；**12 段**；max payload 261,833；manifest 32,561B；恢复 10000 | `leaves/L2/smoke_result.json`（`cases[0]`） |

**三处核对（summary / result / 报告）结论**

- A/A2/B1/B2 四轮：`evidence/runs/*/summary.json` 的 `counts / wall_actual_total / cases[].status` 与 `evidence/RESULTS.md:15-19`、`:39-46` **逐项一致**（A：PASS4/FAIL1，wall 83.762；A2：PASS1，35.797；B1 4.25；B2 97.577）。
- L4 各轮：`verify/runs/*/summary.json` 的 counts 与 `VERIFY_REPORT.md:109-120` **一致**（含 `174800Z_contract` 的 FAIL 1，报告 `:123` 已作为 D-T2 测试缺陷留存）。
- 报告数值与 case `result.json`/`stdout.log` 的核对：baseline_v2 14.3813 ✓、delta F 531.6346 / P 38.0473 ✓、crash pid 31996 ✓、crash_unconfirmed 0 ✓、reverse 9 段 261797 ✓、longpath 164,072 ✓。

### 2.2 WP-02 数值冲突（逐条）

| 编号 | 冲突 | 事实 | 判定 |
|---|---|---|---|
| **C1** | L3 `delta_100` 标 `measured_basis="median_of_repeats"`、`measured_ms=387.0162` | 6 样本 `[383.5963, 335.1692, 342.8524, 387.0162, 403.0444, 435.8543]`（`RESULTS.md:101`）**按其列序复算中位数 = (383.5963+387.0162)/2 = 385.30625ms**，而非 387.0162（387.0162 恰为第 4 个样本值） | **统计口径瑕疵（不影响 F>50ms 结论）**；`measured_ingest_only_ms=33.3871` 同样等于第 4 样本，按 6 样本复算的 ingest 中位数应为 (33.3871+33.8833)/2 = 33.6352ms |
| **C2** | `VERIFY_REPORT.md:29` 称「另有 13.37/17.46 两次同判据通过」 | 现有 `verify/runs` 三次 baseline 的 `elapsed_s` 为 **37.6 / 17.4624 / 14.3813**；**无 13.37** | **13.37 来源当前不可判定**（可能为被覆盖/未落盘的 run）；17.46 可对上 `174300Z_baseline_final` |
| **C3** | 重开 `manifest_status` | L3 `RESULTS.md:69` / `RAW_EXTRACT.json`：`manifest_status="partial"`、`not_ready=true`；L4 `baseline_v2/…/stdout.log`：`manifest_status="complete"`、`not_ready=false` | **同一产品两处语义相反**；两份报告都未把此差异列为对照项（`VERIFY_REPORT.md:161-177` 对照表未列）。当前不可判定何者代表当前产品行为 |
| **C4** | baseline 时间离散 | 13.1499（L3）/ 14.3813 / 17.4624 / 37.6（L4 三次） | 非矛盾，属**负载敏感**（`VERIFY_REPORT.md:165` 已注「另两跑 13.37s、17.46s ⇒ 负载敏感」，但 13.37 无出处，见 C2）；全部 ≤30s |
| **C5** | L2 自测 12 段 vs 最终 9 段 | `smoke_result.json`：12 段、max 261,833、checkpoint 9.962s；最终：9 段、max 261,945/261,797 | **不同 run / 不同载荷**（L2 脚本 `SEGMENT_LIMIT=262_144`，`smoke_reverse.py:46`），但该 12 段所用记录规模/参数未落盘 ⇒ **差异成因当前不可判定**（不作为产品冲突） |
| **C6** | 目录计数 | `VERIFY_REPORT.md:260` 写「13 个 run 目录，九件套」 | 实际 `verify/runs` 有 **14** 个含 `summary.json` 的目录（13 PASS + 1 FAIL D-T2） | **报告笔误**，不影响数值 |
| **C7** | L3 vs L4 段 payload 不同 | 261,945（L3）vs 261,797（L4）；帧 360,738 vs 361,982 | `VERIFY_REPORT.md:167-168` 已列差异；归因 = 两探针 change 载荷/before 镜像不同（`:177`）；**非矛盾** |

### 2.3 WP-05 实测数值

| # | 项 | 数值 | 出处 |
|---|---|---|---|
| 1 | 状态机表 | 8 态 / 56 对 / 40 合法 / 16 非法 / rows 56；`lifecycle-8state-1.0.0` | `ledger.json.state_machine`；`verify_strict/core_result.json.metrics.table`；`VERIFY_STRICT.md:32`；`RESULTS_EXT_8STATE.md:12` |
| 2 | 1e4 捕获 | expected=observed=10000、ratio=1.0、add=10000 | `RESULTS.md:47-54`；`ledger.strict.capture_1e4`；`verify_strict/capture_1e4_result.json`；`b1_capture_1e4_facts.json`；`o1_capture_1e4_facts.json`；R5 `capture_1e4_observations.json` |
| 3 | 1e5 tracker | 100000 / ratio 1.0 / 0.298–0.470s | `RESULTS.md:94-96`（0.470）；`VERIFY_REPORT.md:117-125`（0.298） |
| 4 | f38 四文件 | **103 passed + 37 subtests** | `RESULTS.md:108-111`；`VERIFY_REPORT.md:184`；`STRICT_RESULTS.md:32`、`:79`、`:112`；`b1_f38_facts.json`、`o1_f38_facts.json`；R5 `r5_f38` |
| 5 | strict 单测 | 29 passed（P2）→ 40 passed（B-1）→ **46 passed**（O-1） | `STRICT_RESULTS.md:31`、`:78`、`:111`；`b1_unit_facts.json`（40 passed in 0.16s）；`o1_unit46_facts.json`（46 passed in 0.17s）；R5 `r5_unit` 46 passed |
| 6 | 独立核验 check 数 | 40/40（P2）→ 26/26（B-1）→ **67**（O-1）→ 86（R5） | `VERIFY_STRICT.md:93`；`PROBE_B1…:20`（26）；`INDEPENDENT_O1_REPORT_FINAL.md:13`（67）；`audit_r5.json`（86） |
| 7 | 四值矩阵（L4） | 13 行全对；overflow 后仅 reconcile 仍 STALE | `VERIFY_REPORT.md:130-143` |
| 8 | 目录分类 | `{add:4, modify:2, delete:2, rename:1}`；issues 2 类；dir_events 1；observed 11 | `RESULTS.md:73-76`；`VERIFY_REPORT.md:147-149` |
| 9 | 对账预算 | 100000 files / 200MiB → 5 片；`max_slice_files=20000`、`max_slice_bytes=41943040`、slice 20s | `RESULTS.md:80-83`；`VERIFY_REPORT.md:154-156` |
| 10 | 红先证数 | 实现叶 8 项；L4 8 类；strict 5–6 类；O-1 6 类；R5 4 条 | `RESULTS.md:100-104`；`VERIFY_REPORT.md:167-178`；`STRICT_RESULTS.md:34`；`VERIFY_STRICT.md:59-68`；`R5:83` |
| 11 | 产品指纹 | **sha256 `505a1e8a…116525` / size 55647**；测试 `23029191…b144c` / 29630 | `ledger.code_fingerprint`；`STRICT_RESULTS.md:5`；`R5:39-40`；`audit_r5.json.product/tests` |
| 12 | 测试定义计数 | `^def test_` = 46 | `R5:41`；`audit_r5.json.tests.def_test_count=46` |
| 13 | F40 轮次 | P2 `20261116T041859Z_5344`（PASS2）；B-1 local `…044951Z_7876`（PASS2）、final `…050029Z_22668`（PASS2）、indep `…045823Z_10120`（PASS2）、indep final `…050555Z_7732`（PASS5）；O-1 local `…052551Z_24384`（PASS2）、final `…053435Z_5764`（PASS2）、indep `…053237Z_23748`（PASS1）、indep final `…053729Z_20680`（PASS4）；R5 `…055253Z_11552` + `…055306Z_23144` + `…055315Z_25560` + `…055342Z_18996` | 各 `summary.json`；`STRICT_RESULTS.md:54-57`、`:78-90`、`:111-123`；`ledger.f40_runs` |
| 14 | 首个 strict 轮 | `20261116T040144Z_18548`，PASS2，whole 17.549s | `strict_evidence_20261116/summary.json`；`STRICT_RESULTS.md:54-57` |
| 15 | WP-05 L4 首轮 | `20261115T142648Z_WP05`：indep PASS 2.075s（95 断言）/ f38 PASS 11.882s / redteam PASS 1.564s | `verify/runs/…/summary.json`；`VERIFY_REPORT.md:30-36` |
| 16 | 实现叶首轮 | `wp05_freshness_contract` PASS 3.098s；`f38_regression` PASS 18.254s | `evidence/wp05_freshness_contract/result.json`；`evidence/summary.json`（仅含 f38）；`RESULTS.md:36-37` |
| 17 | 资源 | avail 最低 7,460MB（WP02 L4）/ 10,516.5MB（WP05 strict）；child RSS ≤ 92.2MB（WP05）/ 162MB（WP02 L4）/ 194.1MB 峰值 | `VERIFY_REPORT.md:122`；`WP05` 各 summary `preflight.avail_mb`；`WP05 VERIFY_REPORT.md:36` |

**三处核对结论**：WP-05 关键计数（8/56/40/16、10000/10000/1.0、103/37、unit 29→40→46）在 **summary / result / 报告 / ledger** 四处**一致**。差异仅在阶段推进（29→40→46；40/40→26/26→67→86）与时序（各 run_id 与时间对得上）。

### 2.4 WP-05 数值/口径冲突（逐条）

| 编号 | 冲突 | 事实 | 判定 |
|---|---|---|---|
| **D1** | 独立核验指纹与最终产品不一致 | `VERIFY_STRICT.md:3`、`:11` 与 `core_result.json.metrics.product_sha256` 均为 **`3b483347…a0763b` / 53325**（P2 阶段）；`ledger.strict.product_sha256` 与 `STRICT_RESULTS.md:5` 为 **`505a1e8a…116525` / 55647**（O-1 最终） | 前者为**历史阶段**（`VERIFY_STRICT.md:97-99` §10 自述第一轮）；但 `ledger.strict.independent_report` 仍指向该历史报告（见 §4-D1） |
| **D2** | B-1 证据的产品指纹早于 O-1 | `VERIFY_B1_INDEPENDENT_FINAL.md:5`、`b1_independent_observations.json.selfcheck` = **`1ae7419e…13ca28` / 55069**（B-1 后/O-1 前） | 阶段顺序正确（`STRICT_RESULTS.md:5` 已列三阶段 sha）；但 **B-1 全部证据未在最终 sha 505a 上重跑**（仅 O-1 子集 4 case 在 505a 上重跑） |
| **D3** | 产品 sha 在同名 `strict` 语境下并列两个值 | `ledger.evidence_code_skew.freshness_sha256 = 8d441911…`（扩展阶段）与 `ledger.code_fingerprint.sha256 = 505a1e8a…` 并存，仅靠 `fixed:true` 区分 | 非矛盾但**易误读**（无 `superseded_by` 字段） |
| **D4** | GL-A 证据复用他 WP 探针 | `strict_evidence_20261116_{b1_final,o1_final}/…f38/result.json` 的 `script` = `landing/GL_A/**WP09**/probes/wp09_f38_regression.py`；stdout `case="wp09_f38_regression"`。capture 用 `impl/wp05/probe_wp05_8state.py` | **跨 WP 探针复用**（非缺陷，但 WP-05 证据的归属/独立性需读者注意）；capture case 用 `impl/wp05` 亦非 landing 面自建 |
| **D5** | GL-A capture 无计数器输出 | `o1_final/o1_capture_1e4/stdout.log` 仅 `phase_mode/overall_status`；`b1_final/b1_capture_1e4/stdout.log` 同；且两目录**无 `*_facts.json`**（仅独立叶目录有） | R5 O-R5-3 已登记；GL-A 侧 `10000/10000` 属**间接证据**（依赖探针内部 artifact，未随证据盘落） |
| **D6** | stall 墙 90s 偏离契约 30s | `strict_evidence_20261116_b1_independent_final/summary.json` 与 `o1_independent_final/summary.json` 的 `args_effective.stall_s = 90.0`；`gn004/WP05_R5/evidence*/time_wall.json` 亦 `stall_s=90.0` | 与 `GROUP_CONTRACT.md:25`「stall 30s」及 `§4.13` 默认 30s **不一致**；未见审批引用或说明（adapter `approval_ref=""`）。**本项为未登记偏离** |
| **D7** | WP-05 根 evidence summary 只含 1 case | `WP05/evidence/summary.json`：run `20261115T140833Z_25684`，cases=[`f38_regression`]，counts PASS 1；而 `RESULTS.md:34-37` 表列 2 case（`wp05_freshness_contract` run `20261115T140827Z_32620` + f38） | 两次独立 adapter 调用；`wp05_freshness_contract/result.json` 存在且 PASS。**非假声明，但根 summary 不覆盖首 case** |
| **D8** | 1e4 runtime vs tracker 口径混用 | `RESULTS.md:45-54` 为 runtime 捕获（elapsed 1.841）；`VERIFY_REPORT.md:104-116` 独立 case 的 `state=UNKNOWN`（无 event_source），`elapsed 1.096`；R5 只复 tracker 级 | 各叶一致标注；R5 `:116` 明示 runtime 级未复跑 |
| **D9** | 8 态扩展结果的 D1–D8 | `RESULTS_EXT_8STATE.md:14` 报「PASS 8/8」，证据 `impl/wp05/verify/cad12.json` | 该证据**不在 landing 面**、本轮未读 ⇒ **未独立验证**（当前不可判定于本叶） |

---

## 3. 状态词核查（PASS / FAIL / BLOCKED / UNDECIDABLE / PARTIAL / CAUTION-PASS）

### 3.1 出现位置与所指范围

| 状态词 | 位置 | 指什么范围 |
|---|---|---|
| **PASS** | WP-02 `evidence/runs/*/summary.json` 与 `RESULTS.md:39-46` | **适配器/探针执行成功**（exit 0）。其中 `crash_red`、`legacy_red_204`、`legacy_red_time` 的 PASS **= RED 已建立，非产品绿**，三处均有标注：`RESULTS.md:43`、`:45-46`、`:48`「A 轮不是全绿」、`:165` 标题、`RESULTS.json.meta.note` |
| **PASS** | WP-02 `verify/runs/*/summary.json` | L4 每 case 执行成功（含 `red204`/`delta` 的「仅报数 / RED 已建立」）——`VERIFY_REPORT.md:116-117` |
| **PASS** | WP-05 所有 `summary.json` / `STRICT_RESULTS.md` | 探针执行成功 + 判据通过（f38/unit/1e4/表驱动/红先证） |
| **FAIL** | WP-02 `delta_100`（`RESULTS.md:40`、`RESULTS.json.cases.delta_100.adapter.status="FAIL"`） | **产品红（Δ100 字面口径 387ms > 50ms）**——`RESULTS.md:98-113`；同维度 A2 复核 322.54ms、L4 531.63ms 亦红 |
| **FAIL** | WP-02 `verify/runs/20261113T174800Z_contract`（PASS0/FAIL1） | **测试器械自缺陷 D-T2**（探针误用 `CasPut.idempotent`，实为 `dedup`）——`VERIFY_REPORT.md:123`；**非产品红** |
| **BLOCKED** | WP-02 `runs/20261114_wp02_A_preflight_blocked/summary.json`（BLOCKED 5、exit 2、未 spawn） | 审批门拒绝（whole 300s > 120s 未带 `--approved-overrun`）；`RESULTS.md:28-33` 原样保留 |
| **UNDECIDABLE** | WP-02 L4 的两项 | `VERIFY_REPORT.md:26-27` 的 `cui/api.py` 零改动 / `public/**` 零改动 = **当前不可判定**（无 git 基线）；`:39` 明示「本报告**无 BLOCKED**」 |
| **PARTIAL** | WP-02 L3 baseline `manifest_status=partial` | **manifest 覆盖率语义**（`RESULTS.md:69`、`:261-262` 记 PRE-F4 既有语义，不作缺陷）；**不是 case 状态** |
| **CAUTION-PASS** | `GN004_WP05_R5_REVIEW.md:108`、`audit_r5.json.conclusion.overall` | **GN-004 R5 窄复审（仅 O-1）**：HARD 0 / SOFT_BLOCK 0 / 4 观察项；`can_close_wp05=false`（`:112`） |
| **当前不可判定** | WP-05 无（全部 PASS）；WP-02 L4 两项、WP-02 L2 12 段成因、WP-02 13.37 来源 | 见 §2.2 / §6 |

### 3.2 是否把 BLOCKED / UNDECIDABLE 写成 PASS（逐条查）

**结论：未发现。**

- WP-02：BLOCKED 轮以 `BLOCKED:5` 原样留存（`RESULTS.md:28-33`、`A_preflight_blocked/summary.json`）；`A` 轮明确「PASS 4 / FAIL 1」且 `:48`「不得写「A 绿」」。L4 两项标 `当前不可判定` 而非 PASS（`VERIFY_REPORT.md:26-27`）。
- WP-05：全读面 `BLOCKED=0 / UNDECIDABLE=0`（各 summary `counts`），无 BLOCKED 事件；不存在把 BLOCKED 改写成 PASS 的痕迹。
- **须防的误读（非文件缺陷）**：
  1. WP-02 `adapter.status=PASS` 的 `crash_red`/`legacy_red_*` 若脱离 `RESULTS.md` 上下文，会被误读为产品绿——文件已自行标注，但 `RESULTS.json` 的 `cases.*.adapter.status` 字段本身**不含**「非产品绿」标记（标记在 `meta.note` 与 `probe_status=RED_ESTABLISHED`）。
  2. WP-05 `CLOSEOUT.md:6`「GN-004 R5 = **CAUTION-PASS**（HARD=0 / SOFT_BLOCK=0）」若脱离「R5 仅窄审 O-1」上下文，会被误读为 WP-05 整体通过——同一句已写 `can_close_wp05=false`，`R5:112` 亦明示，**但该标签仅覆盖 O-1 范围**。

---

## 4. ledger / RESULTS / CLOSEOUT / verify 一致性矛盾（标明过期文件）

### 4.1 WP-02

| 编号 | 矛盾 | 证据 | 过期方 |
|---|---|---|---|
| **W2-1** | CLOSEOUT 头部称「持久化口径**闭合**（机制面 + L4 独立核验 + **人类裁决**）」，同文件 §0/§6 仍写「须呈 GN-004/人类裁决」 | `CLOSEOUT.md:4`（2026-11-16 同步）vs `:12`「口径维度与 R1（…）须呈 GN-004/人类裁决」、`:80-81`「进入正式实现前，须先由主线程/GN-004/人类裁决 Δ100 口径与 R1」 | **§0/§6 正文为过期句**（`:83` 仅对「不得宣称闭合」加了限定，未改 §0/§6 原句） |
| **W2-2** | 「人类裁决」无载体验证 | `CLOSEOUT.md:4`、`:83`；`GROUP_CONTRACT.md:151` 原文要求「维度未裁决前不得宣告…闭合」 | **当前不可判定**：本读面无裁决文件/记录 |
| **W2-3** | CLOSEOUT 表值 vs RESULTS/L4 均一致，但 `Δ100` 状态词并存「红」与「转 WP-09」 | `CLOSEOUT.md:4`「端到端 Δ100 字面红**转 WP-09**」vs `:47` 表 `❌ 红`、`RESULTS.md:317` R-1「未闭合（产品红，字面口径）」 | **去向前瞻 vs 现状红**，非数值矛盾；`RESULTS.md`/`GROUP_CONTRACT` 为冻结时点版，CLOSEOUT 为最新口径 |
| **W2-4** | `RESULTS.md` 与 L4 对 `manifest_status` 相反（C3） | 见 §2.2-C3 | **两者皆未过期**，但需裁决以哪份为准 |
| **W2-5** | L3 中位数标称（C1） | 见 §2.2-C1 | **`RESULTS.md:57`/`:102`、`RESULTS.json.key_numbers.delta_100.measured_ms/measured_basis` 标注有误**（结论仍红） |
| **W2-6** | L4「13.37」无出处（C2） | `VERIFY_REPORT.md:29`、`:165` | **该数字**过期/来源不明；`VERIFY_REPORT` 其余数值可对上 run |
| **W2-7** | 组契约 §9 写「GAP-P1/P2 机制面已解」，与 §10「未裁决前不得宣告闭合」并存 | `GROUP_CONTRACT.md:128-129` vs `:151` | 不矛盾（前者限机制面）；**`CLOSEOUT:4` 的「闭合」范围须按此理解为「持久化口径」** |
| **W2-8** | L1 交付无落盘数值 | `GROUP_CONTRACT.md:117` L1「已交付（存储面）；L4 独立核验 0.1–0.4 已证」 vs `leaves/L1/` 无 md/json | **L1 自检证据缺盘**（非矛盾，证据面缺口） |

### 4.2 WP-05

| 编号 | 矛盾 | 证据 | 过期方 |
|---|---|---|---|
| **W5-1** | ledger 把「O-1 final PASS」的 `independent_report` 指向 **P2 阶段**的 `verify_strict/VERIFY_STRICT.md`（产品 sha `3b483347`，早两阶段） | `ledger.json.strict.independent_status="PASS (O-1 final)"` + `strict.independent_report="landing/GL_A/WP05/verify_strict/VERIFY_STRICT.md"`；该文件 `:3` 自述 sha `3b483347`、`:97-99` 自述第一轮历史 | **ledger 的该指针过期**；R5 `:27` 亦注明 VERIFY_STRICT 为历史 sha |
| **W5-2** | `ledger.final_verification.independent.p2` 列出三条已被 strict/B-1 修掉的项，与 `ledger.strict.mechanisms` 相反 | `ledger.final_verification.independent.p2 = ["authorized_by not enforced inside transition","signal drain close alias","target strip/upper lenient"]`；`ledger.strict.mechanisms` 明写三出口强制 `authorized_by`、`drain` 拒绝、target 精确 | **`final_verification.independent.p2` 过期**（属扩展阶段 P2 项） |
| **W5-3** | `RESULTS_EXT_8STATE.md:38` 残差「I-10 `authorized_by` 未在 `transition()` 强制（P2…）；`signal("drain")` 仍兼容 close」 | 同文件 vs `GROUP_CONTRACT_STRICT.md:8/29`、`STRICT_RESULTS.md:22-23` | **`RESULTS_EXT_8STATE.md` §4 过期**（已被 strict 取代） |
| **W5-4** | `SPEC_ALIGNMENT_EXT_8STATE.md:25`「`signal("drain")` remains the legacy close/UNKNOWN alias」 | 与 `GROUP_CONTRACT_STRICT.md:29`（`drain` 抛 `CUI-E-100`）相反 | **该文件 §Semantic deltas 过期** |
| **W5-5** | `RESULTS_EXT_8STATE.md:25`「无 evidence 的表驱动仍按白名单（C-AD-9）」 | 与 `GROUP_CONTRACT_STRICT.md:10`「无 evidence、缺任一 key → blocked」相反 | **过期**（strict 已收紧） |
| **W5-6** | `STRICT_RESULTS.md:49` 残差称「`impl/wp05/probe_wp05_8state.py` … 需由 Leaf-2/Leaf-3 按严格契约更新后复跑」 | 后续 `STRICT_RESULTS.md:54-57`、`:78-90`、`:111-123` 已完成复跑并 PASS | **§4 该条已被后续 §5–§10 事实超越**（未标注 superseded，读者易误判为仍开放） |
| **W5-7** | `CLOSEOUT.md:50` 的 R-4 行「旧表述引文：未开始（superseded）」与 §5B「R-4 已闭合于实现+独立核验层」 | `:50` 与 `:84` | 已显式标注旧表述引文，**非矛盾** |
| **W5-8** | `CLOSEOUT.md:80` 变更档文件名乱码「`.trae/documents/20261115_??14_WP05_??????.md`」 | 同文件；`RESULTS.md:5`、`RESULTS_EXT_8STATE.md:5` 给出正确名 `20261115_模块14_WP05_八态迁移扩展.md` | **CLOSEOUT 该行乱码**（不影响判定） |
| **W5-9** | `RESULTS.md:28-30` 自述 `status()/_health_view()` 行号标签互换 | `RESULTS.md:30` 已加更正；`VERIFY_REPORT.md:85` 复核 | 已自更正，**非矛盾** |
| **W5-10** | `verify_strict/VERIFY_STRICT.md` 的 40/40 是 P2 产物，而 `STRICT_RESULTS.md:65` 把「PASS 40/40」与 `can_close=false` 并列 | `STRICT_RESULTS.md:65`、`:75-76`？见 `:65`「独立核验（`verify_strict/VERIFY_STRICT.md`…）：**PASS 40/40**」 | 前者为**P2 阶段结论**，被 §7–§10 的 B-1/O-1 结论覆盖；文件未标 superseded（仅 R5 交代）⇒ **读者须自行按阶段读** |
| **W5-11** | R5 `O-R5-1` 指出 `INDEPENDENT_O1_REPORT_FINAL.md` §5/§8 相对 ledger 陈旧 | `R5:98`；但本轮读取该 FINAL 报告 §5（`:65-67`）仍列「顶层 status 仍为 `o1_fixed_independent_verified_pending_gl_a_f40_gn004_human`」「两个 `f40_runs` 共用 `case_id="wp05_o1_final"`」；而本轮 `ledger.json` 顶层 `status="r5_caution_pass_pending_human"`、`f40_runs` case_id 已为 `wp05_o1_final_gl_a` / `wp05_o1_independent_final` | **`INDEPENDENT_O1_REPORT_FINAL.md` §5 已过期**（R5 已登记，未修改） |
| **W5-12** | `R5:99` O-R5-2：`checklist.md:39/40/43` C-AD-8/9/12 仍标「未测」，而 `tasks.md:60` 与组包声明覆盖 | R5 原文；本轮未读四锚（不在范围） | **四锚 checklist 过期**（沿袭项，未清） |

### 4.3 跨 WP（WP-02 ↔ WP-05）

| 编号 | 事实 | 判定 |
|---|---|---|
| **X1** | WP-05 `GROUP_CONTRACT.md:7`「人类裁决：**WP-02 持久化口径已闭合**；WP-03 未闭合不阻断 WP-05」 | WP-02 侧 `CLOSEOUT:4` 同口径，但无裁决载体（W2-2）⇒ **WP-05 组包的这条前置同样「当前不可判定」于本读面** |
| **X2** | WP-05 依赖「WP-02 冻结持久化接口已可用」；WP-02 `CLOSEOUT:77-81` 为「条件下放行，不得当作已验收输入」 | 两份表述一致（均未宣称 WP-02 整体闭合）；**无冲突** |

---

## 5. 残差清单（原文照录）

### 5.1 WP-02（`GROUP_CONTRACT.md:124-146`）

**已解决（仅指机制面）**：

- `:128` 「GAP-P1（FULL + 逐对象 commit）：durable 1e4 baseline **13.15s（L3）/ 14.38s（L4）**，≤30s；legacy 消融 4000 = 96.8s（>30s）作反事实。」
- `:129` 「GAP-P2（反向 Δ 单帧 >1MB → `CUI-E-204`）：durable 1e4 reverse **9 段**（max payload 261,945B / L4 261,797B），无 204，读回 N/N；legacy memory 4000 必抛 204（RED）。」

**未闭合 / 裁决点（不得写成已完成）**：

- `:135` 「**G-Δ100-F** | Δ100 字面（100 change ingest + **checkpoint**）≤50ms：L3 **387.0ms**、L4 **531.6ms**（带 before 镜像）→ 红 | **未闭合（产品红，字面口径）** | 主线程 / GN-004 / 人类裁决口径；不静默换维度」
- `:136` 「**G-Δ100-P** | Δ100 storage 口径（100 change ingest + `journal.fsync()`）：L3 **30.07ms**、L4 **38.05ms** → ≤50ms | 已测（补充证据，非字面 GREEN） | 与 `gap-plan §3` 原型 `apply_delta` 同维；是否采信由裁决方定」
- `:137` 「**R1** | sqlite `append_journal` 无 1MB 帧守卫；legacy sqlite 可落 1,164,705B 单帧而不抛 204 | 事实登记（WP-02 前即存在；非回归） | L1/后续批补守卫，或契约显式登记 sqlite 例外」
- `:138` 「**R2** | Δ100 F 对 change 是否带 `before` 敏感（322.5 vs 531.6ms） | 口径风险 | 随 G-Δ100-F 一并裁决」
- `:139` 「**R3** | L3 `crash_green` 上界 `n+100` 无标定依据 | 测试窗口（D-T1） | L4 用 `==n` 独立通过；后续收紧」
- `:140` 「**R4** | 段帧不驻留仅对 `Journal._records` 成立；`replay_journal(0)` 仍瞬时物化全部段行 | 内存残差 | WP-06/08 流式 replay；1e5 未评估」
- `:141` 「**R5** | 单条记录 >256KB 时该段可 >segment_bytes（Windows 路径上限下不可达） | 边界未测 | 超长路径策略批」
- `:142` 「**R6** | `Journal.recover` 的 truncate 修复在 durable 下未显式 fsync | 低风险观察 | 后续批（幂等，不丢已提交）」
- `:143` 「**R7** | `modules/模块0_核适配层/u0_anchor_d2.py`（mtime 落窗） | 非 WP-02 写面：文件头自述 **WP-04**，属 GL-B 并行 W2 | GL-B 对账」
- `:144` 「GAP-A1 | memory 后端 1GB 交叉点 ≈2.15e6 | 不在 WP-02（memory 未改） | WP-03/06」
- `:145` 「GAP-A2 | 注入段全扫 O(N) | 不在 WP-02 | WP-03」
- `:146` 「崩溃窗口 | checkpoint 发布与 reverse 持久之间的窗口沿用旧行为 | 未扩大、未宣称原子 | 记录」

`CLOSEOUT.md:64-73` 同集（并注 `:83`「R1–R6 残差保留」）。

`evidence/RESULTS.md:313-321`（L3 侧）：R-1 `delta_100` FAIL 未闭合；R-2 口径歧义；R-3 sqlite 无 1MB 帧守卫；R-4 Δ100 legacy 同口径实测；R-5 独立核验/GN-004/人类 `[V]` 未开始。

### 5.2 WP-05

**基础契约** `GROUP_CONTRACT.md:107-113`：

- 四值 ≠ 完整 8 态机（`INITIALIZING/REBUILDING/QUARANTINED/DRAINING` 与 40 迁移）——归 WP-08/LIFE-02。
- `rdcw_watcher.py` 产品化（OVERLAPPED/IOCP）不在本叶。
- `persistent` 推断对 `opencode/eurekaagent/scripted` 视为持久 replay 源；真实运行期仍须调用方显式声明。
- 未跑 1e6 / dev / live。

**扩展契约** `GROUP_CONTRACT_EXT_8STATE.md:97-99`：真实 source/shards 声明归调用方；D1–D8 真实隔离/重建/恢复归 WP-08；旧 L4 四值证据保留为历史。

**strict 结果** `STRICT_RESULTS.md:46-50`、`:74-77`（单测 29 / f38 / 1e4 留待 Leaf-2/3）、`:118`（未跑 1e4/1e6/dev/live）、`:125`（`can_close_wp05=false`；R5/GN-004 + 人类 `[V]` 仍待）。

**CLOSEOUT** `:45-53`：R-1 L4 已完成；R-2 GN-004 R5=CAUTION-PASS；R-3 人类 `[V]` 待做；R-4 8 态（已实现+独立核验，superseded 旧表述）；R-5 `rdcw_watcher` 产品化未开始；R-6 运行期 source/persistent/shards 调用方责任；R-7 1e6/dev/live 未跑。

**verify_strict** `:72-79`：①1e6/dev/live 未跑；②`on_repair` 仅 QUARANTINED（预期收紧）；③台账侧写入由实现/GL-A 登记；④`__pycache__` 字节码缓存刷新（产品 sha 不变）；⑤`on_repair` 无 `_integrity` 前置；⑥实现叶 1e4 stdout 不打印计数。

**GN-004 R5 观察项** `R5:96-101`（O-R5-1…4）：
- O-R5-1：`INDEPENDENT_O1_REPORT_FINAL.md` §5/§8 对 ledger 陈旧（status / 重复 case_id）——**本轮复核：仍陈旧**（见 W5-11）。
- O-R5-2：`checklist.md:39/40/43` C-AD-8/9/12 仍「未测」与 tasks 声明冲突。
- O-R5-3：GL-A `o1_capture_1e4/stdout.log` 不打印 `expected/observed/ratio`。
- O-R5-4：探针内 `rss_mb()=-1.0`，RSS 断言未生效（资源门由 adapter 承担）。

---

## 6. 未独立验证项（本叶未做，不得视为已证实）

1. **未重跑任何测试/探针**（含 1e4、f38、unit、表驱动、红先证）；全部数值为**读取落盘证据**，非本叶复得。
2. **未读产品源码**（`freshness.py` / `runtime.py` / `storage.py` / `journal.py`）；所有 `file:line` 代码事实均为**转引**各报告，未在源码核对。
3. **未重算 sha256 / size / mtime**；`505a1e8a…`、`23029191…`、`3b483347…`、`1ae7419e…`、`8d441911…` 均为读值转引。
4. **未验证人类 `[V]` 裁决**：WP-02 CLOSEOUT「持久化口径已闭合（人类裁决）」在本读面**无裁决载体** ⇒ 当前不可判定（W2-2）。
5. **未读四锚**（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）与两份变更档；故「判据是否与上游一致」「checklist C-AD-8/9/12 是否仍标未测」（R5 O-R5-2）仅能转引。
6. **未读 `impl/wp05/**`**（扩展探针、`artifacts/*.json`、`VERIFY_EXT_WP05_8STATE.md`、`cad12.json`、`table.json`）⇒ C-AD-12 的 8/8、D1–D8 状态层结论**未被本叶独立核对**（D9）。
7. **未读 WP-02 探针源码**（`probes/**`、`verify/probe_independent.py`）⇒ 判据是否恒真（红先证质量）只能依报告的 `red_*`/`machinery` 字段转述。
8. **未能解释项**：WP-02 L3 vs L4 `manifest_status` 相反（C3）；`13.37s` 来源（C2）；L2 12 段成因（C5）；`12 段 → 9 段` 参数差异未落盘。
9. **未验证 WP-05 的 1e6 / dev / live、真实 attach 前/close 后 integrity 注入、D1–D8 真实恢复**（按文件自述均未做）。
10. **未验证 `_integrity` 与状态共存于非隔离态**（`VERIFY_STRICT.md:78` 自述，其覆盖由 12/12 快照断言支撑，本叶未复核）。
11. **未验证「WP-05 证据所用探针属于 WP-09」对独立性的实质影响**（D4）：仅记录归属事实，是否构成证据面缺陷由审查方裁决。
12. **未验证 stall=90s 是否获准**（D6）：三处证据出现 90s，`approval_ref` 为空，未见授权说明；**当前不可判定其为违规还是适配器参数**。

---

## 7. 一句话结论（供上层，不构成闭合）

- WP-02：机制面数值在 L3/L4/证据三处**大体自洽**（baseline ≤30s、无 204、读回 N/N、崩溃 0 丢失、reverse 9 段），但存在 **C1 中位数标注错误、C2 13.37 无出处、C3 manifest_status 相反** 三处数值瑕疵；**验收面 Δ100 字面红（387/322/531ms）为真**，`can_close` 无字段、闭合口径仍为「未裁决前不得宣告».
- WP-05：8/56/40/16、1e4 10000/10000/1.0、f38 103/37、unit 46、独立 67 checks 在 summary/result/报告/ledger 四处**一致**；`can_close_wp05=false` 一致；但 **D1（ledger 独立报告指针指向过期 P2 文档）、D2（B-1 证据在旧 sha）、D5（GL-A capture 无计数落盘）、D6（stall 90s 未登记）、W5-2/3/4/5（多处过期残差/语义）** 需上层裁决；GN-004 R5 仅为 **O-1 范围的 CAUTION-PASS**，不等于 WP-05 通过。
