# LAND-GN004 · f37 Homura's Gun 落地全包最终独立审查

- 日期：2026-11-16（快照时点 19:18–19:35 +08:00）
- 角色：GN-004 最终审查（LAND-GN004）；只读；不跑重活
- 审查对象：`test_reports/f37/drift/anchor-discovery/land/**`、`landing/GL_A|GL_B|GL_C/**`、`scenarios/**`、根 `mdlt/RUN_20261116T092540Z/**`、四锚 `.trae/specs/f37-anchor-discovery/{spec,topology,tasks,checklist,note}.md`、`public/schema/anchor/**`（只读）
- 边界：只读产品 / 契约 / 组包 / 四锚；只写 `test_reports/f37/drift/anchor-discovery/gn004/LAND/**`。**未跑 1e6 / dev / live / F40；未重启核/桥；未 pip；未弹窗；未杀进程。** 本报告不复制/不复跑既有数字，只做原文、证据文件、指纹、静态符号与一致性核对。
- 元纪律：已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch / Zero）；结论已外置为 6 个只读取证叶（task_id 见 §10），本人只做独立交叉核对与收口。
- 仪器：审查对象含四锚（spec/topology/tasks/checklist/note）规划产物，按宪法 §6.1 / O1 **加载了 `G3-gn004-eurekuspec-review`**；但本轮主对象是「落地包 + 交付前状态」，故 G3 的 SP/PR 只做**与本次审查点相关的投影**（附录 A），不重开规划 T1 判定。

---

## 0. 结论先行

### 0.1 结论等级：**警示放行（CAUTION-PASS）**

**可交人类 `[V]` 作「落地包审查 / 裁决」；不可作为「全包已闭合」或「当前代码全部 PASS」交付。**

- **无已确认的 HARD 假闭合**：WP-03 GN-004 round 7 = PASS；WP-05 R5 / WP-06 / WP-07 R4 / WP-08 R2 / WP-09 R3 = CAUTION-PASS（HARD=0 / SOFT_BLOCK=0）；`BLOCKED` / `UNDECIDABLE`（A-B07、通道 B、1e8、C-AD-14 旧口径）**未被改写成 PASS**；F40 `PASS` 在多处明确「脚本墙内 exit 0 ≠ 产品 PASS」。
- **1 项 SOFT_BLOCK（信号送达人类）**：**C-AD-14 由「四项同时成立」改判为「产品 I/O 口径 PASS」**。改判仅见于四锚的任务转录（`tasks.md:217`「confirmed」），**无独立可核验的人类裁决载体**；而冻结判据 `spec.md:482`、`checklist.md:45` 的复算方式仍是「四项同时成立」，测量文档自身亦写 `UNDECIDABLE(scope)` 且「不得以单组数字宣称稳定达标」（`C_AD_14_MEASURED_PRODUCT.md:58,72`）。按冻结判据，CPU-spin 2.06–2.64（另有 3.84）> 2.0，**不满足**。
- **2 项证据时效缺口（D-T5 / 来源漂移，须重跑或书面接受）**：
  1. **WP-04 桥接线**：动态证据绑定 `u0_http_bridge.py = 15C12BD5…`（17:43，327,036B）；**审查时点磁盘为 `15EA17B3…`（18:58，345,769B）**，晚于全部证据（最后 18:19），期间还有 18:53 的 `68ED78E2…` 中间态。静态接线符号仍在位；**「当前版本 PASS」不成立 → 当前不可判定**。
  2. **P0 20/0/1 是「逐案最新」复合快照**：`RUNNER_ROLLUP.generated_at = 2026-11-16T08:45:49Z`（16:45:49 本地），18/21 案来自 16:29 前后 `runner_f40`、3 案来自 16:42–16:45 `rerun_20261116`；而 `cui/core/runtime.py` 于 **16:58:52** 变更。18:21–18:27 的 BLK-9 重跑只覆盖 B-HOM 4 案（已按当前指纹 `3CC29712…` 全绿）。**其余 19 案未在 16:58 后的 runtime 上重跑**。
- **文档同步未完成（BLK-6 剩余面在四锚侧）**：`checklist §1` 与 `§11` 双轨并存；`tasks §3.2` 台账未回填 WP-03/06/07/08 与 LAND 行；`note` 七字段首屏停在 14:20 快照；`spec/topology` 仍写「人类 [V] 未给、落地全部未开始」且 **WP-09 在 spec/topology 零命中**。

### 0.2 一句话给人类

**包可以进 `[V]`，但不是「已闭合」；请把 C-AD-14 改口径、WP-04 当前桥版本、P0 复合快照、WP-06 API 级接线、四锚状态同步这 5 件事当作显式接受项（§6），其余残差照包内登记保留。**

---

## 1. 审查对象与读取实体

### 1.1 审查对象（全包）

| 域 | 对象 |
|---|---|
| 汇总核验 | `land/verify/{LAND_VERIFY_REPORT.md,LAND_VERIFY_UPDATE.md}` + `{LAND_VERIFY_SUMMARY.json,LAND_VERIFY_UPDATE.json}` |
| 组包 | `landing/GL_A/{WP02,WP05,WP06,WP09}`、`landing/GL_B/{WP03,WP04}`、`landing/GL_C/{WP07,WP08}`（GROUP_CONTRACT / ledger / RESULTS / CLOSEOUT / verify / 新证据） |
| 新证据 | WP-04 BLK-8；WP-06 PRODUCTION；WP-08 `P0_THREE_RED` / `B_HOM_01_WIRING` / `BLK9_FINAL_GREEN` / `C_AD_14_*` / GC / G-7；WP-05 R5；WP-07 C-AD-19；WP-09 R3 |
| 场景 | `scenarios/{RUN_REPORT.md,evidence/RUNNER_ROLLUP.json}`、`scenarios/evidence/rerun_20261116/**`、`scenarios/evidence/runner_f40/**`、`scenarios/scripts/aggregate_runner.py` |
| MDLT | `mdlt/RUN_20261116T092540Z/**`（RESULT / WAIVER / evidence / independent） |
| 四锚 | `.trae/specs/f37-anchor-discovery/{spec.md,topology.md,tasks.md,checklist.md,note.md}` |
| 契约 | `public/schema/anchor/**`（只读盘点 + CHANGELOG） |

### 1.2 读取实体（实际读过；不含「已读全部」的笼统表述）

**汇总**：`LAND_VERIFY_REPORT.md`（1–171 全文）、`LAND_VERIFY_UPDATE.md`（1–167 全文）、两份 JSON 的 verdict 段。

**组包（逐份全文/关键段）**：
- WP-02：`GROUP_CONTRACT.md`、`CLOSEOUT.md:1-18`、`evidence/RESULTS.md`、`RESULTS.json` 关键字段、`verify/VERIFY_REPORT.md`。
- WP-03：`RESULTS.md:1-30`、`GL_B_WP03_CLOSEOUT.md:1-30`、`stage2_evidence.md`、`gate_stage2_quiet2_runs.json`、`perf_1e6*.json`、`mmr_5000.json`、`f701_visible.json`。
- WP-04：`GL_B_WP04_WIRE_CONTRACT.md`、`GL_B_WP04_WIRE_CLOSEOUT.md`、`WIRE_RESULTS_BLK8.md`、`ledger.json:16,50-52,145-156,194,232`、`wire/BLK8_RERUN_REPORT.md`（全文）、`wire/R1_FIX_REPORT.md`、`wire/verify/VERIFY_WP04_WIRE.md`（关键段）、`verify/artifacts_blk8_leaf2/{recompute.json,r1_recheck.json}`。
- WP-05：`STRICT_RESULTS.md`、`GROUP_CONTRACT_STRICT.md`、`ledger.json:262-263,355,480`、`verify_strict/VERIFY_STRICT.md`。
- WP-06：`PRODUCTION_RESULTS.md:1-60`、`GROUP_CONTRACT_PRODUCTION.md`、`GL_A_WP06_GROUP_CONTRACT.md`、`GL_A_WP06_STATUS.md`、`production/evidence_20261116/**/summary.json`。
- WP-07：`RESULTS.md`、`ledger.json:6-15,44-49`、`C_AD_19_REGISTRATION.md`、`C_AD_19_RESULT.md`、`impl/verify/results/{busy,idem,twowriter,scale1e4}.json`、`impl/verify/independent_result.json` 键。
- WP-08：`RESULTS.md`（全文）、`GL_C_WP08_CLOSEOUT.md`、`P0_THREE_RED.md`、`B_HOM_01_WIRING.md`（全文）、`BLK9_FINAL_GREEN.md`（全文）、`C_AD_14_MEASURED_PRODUCT.md`（全文）、`C_AD_14_METRIC_ALIGNMENT.md`、`WP08_GC_RETENTION_FS.md`、`ledger.json:58,97-134,147-198`、`impl/g7_f2/G7_RESULT.json`、`impl/p0/rerun/LEAF_R_REPORT.md`、`rerun_verify/VERIFY_BLK9.md`。
- WP-09：`CLOSEOUT_FINAL_20261115.md`、`RESULTS_FINAL_20261115.md`、`OB_CLOSEOUT_20261115.md`、`WP09_R3_MECH_VERIFY.md`、`verify/VERIFY_REPORT_FINAL_PACK.md`、`rerun_20261116/RERUN_R3_REPORT.md`、`rerun_20261116/run2/pack_default_r3/result.json`、`ledger.json:6-86`。

**四锚**：`checklist.md`（§1:21–55、§7:120–128、§9:206–251、§11:254–267）、`tasks.md`（§2.18–§2.24:209–248、§3.2:278–291、§5:307–324、§7:326–339）、`note.md`（§2:51–69、§13:290–349、§14:353–358）、`spec.md`（:1–8、:480–492）、`topology.md`（:484–491、:16/32–43/67–69）。

**产品侧（只读静态）**：`u0_http_bridge.py`（:550–639、:5240–5279、:6920–6954；全文件 SHA256/大小/mtime；AST parse）；`u0_anchor_d2.py`、`u0_hsg_signal.py`（SHA256）；`cui/core/runtime.py`、`cui/compat.py`、`cui/root/tree.py`、`cui/root/nodes.py`（SHA256/mtime；`read_sharded_entries`/`start_sharded_baseline` 符号与调用点；AST parse）；`u0_anchor_index.py`（MMR 实现）。

**场景/MDLT**：`RUNNER_ROLLUP.json`（21 案逐案 verdict/run_family/generated_at）、`rerun_20261116/{ac02,rec01,hom01,verify_all}/**/scenario_preflight.json`、`mdlt/RESULT.md`（全文）、`WAIVER.md`（全文）、`independent_verdict.json` 段、`mdlt/READINESS.md`。

**契约**：`public/schema/anchor/**` 目录 13 文件、`CHANGELOG.md:1–25`。

### 1.3 快照指纹（审查时点）

| 文件 | SHA256 | 大小 | mtime |
|---|---|---|---|
| `u0_http_bridge.py` | `15EA17B38C9E8361CAF149BC281A22B72E3470F520A96CA5257FD3ED4F16D0CC` | 345,769 | 2026-11-16 18:58:14 |
| `u0_anchor_d2.py` | `58ED069BE520797FC2FE2ADAFB5010011BB049DCBD4E7EC4A4473B8FEA936DAE` | 43,208 | 2026-11-16 14:34:27 |
| `u0_hsg_signal.py` | `25AFFF4DB1FF803A82E8F43E7E2DA351AD08CD50C3041B1B7E8069AEAE6E2589` | 40,551 | 2026-11-16 14:33:34 |
| `cui/core/runtime.py` | `3CC29712BCE38DF9EFDAA7C4E20EC967E8E04BCA5498BCDD6972DEECF7A8AF07` | 109,910 | 2026-11-16 16:58:52 |
| `cui/compat.py` | `80EFC429A6CF0D4EF8F49C86D32512AC0BD8A8584B7DCB6788694FCFC43EB6A0` | 25,367 | 2026-11-16 16:59:52 |
| `cui/root/tree.py` | `AF767FF7BB5643D56B1905CD924EA65FEAC397B4756FC0A54E915ABB61DD70E3` | 133,748 | 2026-11-16 09:48:28 |
| `cui/root/nodes.py` | `326876322CE018612050157908D371D8C0E5B2DD5DDB72DB3582C09A9481EB41` | 49,381 | 2026-11-15 22:11:50 |

> 审查期间观察到**并发改动**：`u0_http_bridge.py` 在 18:53（`68ED78E2…`，345,724B）与 18:58（`15EA17B3…`，345,769B）连续变化；四锚在 18:45 有一轮同步（`checklist/tasks/note`）。本报告以 19:18–19:35 快照为准；README 级「当前版本」结论若在此后变动，需重新对账。

---

## 2. 全包状态（GN-004 独立判定）

> 判定口径：**已闭合 / 未闭合 / 当前不可判定**；「判据 PASS」不等于「任务闭合」，也不等于「当前代码 PASS」。

| WP / 项 | 包内判定（原文） | GN-004 独立判定 | 关键证据 / 说明 |
|---|---|---|---|
| **WP-02** | 持久化口径闭合；端到端 Δ100 红转 WP-09 | **已闭合（仅持久化口径）**；端到端 = 未闭合（归 WP-09） | `CLOSEOUT.md:4` 现行口径 + 旧引文；1e4 13.15s；Δ100 storage 30–38ms；字面 F 322–532ms 红。**无 ledger.json**。 |
| **WP-03** | Stage 2 闭合（Δ≤8.0 让步）；Stage 1 5ms 历史 FAIL | **已闭合（Stage 2）；Stage 1 历史 FAIL** | `CLOSEOUT.md:13-15`；D1 207.211 / D2 289.98 / per-shard 25.992 / cold 48.801 / G-9 0.0%；median 5.831 / run-max 7.312。`RESULTS.md:5` 仍写「未闭合（2 项硬指标红）」= 陈旧头。 |
| **WP-04** | 通道 A PASS（消费函数体级）；通道 B BLOCKED；整体未闭合 | **未闭合**；**桥接线：静态在位、当前版本动态未覆盖 → 当前不可判定** | `BLK8_RERUN_REPORT.md:15` 绑定 `15C12BD5`（17:43）；当前 `15EA17B3`（18:58）。静态：`_get_anchor_d2:573`、`_consume_governance_event:596`、`d2.observe_kernel_event:614`、`_governance_consumer_loop:619`、`set_wired(True):6937`、`anchorD2:5261`。 |
| **WP-05** | R5 CAUTION-PASS；O-1 PASS；`can_close_wp05=false` | **未闭合（待人类 [V]）** | strict 40/40、B-1 26/26、O-1 67 checks、1e4 10000/10000、f38 103/37。`ledger.json:262-263,480` `can_close_wp05=false`。 |
| **WP-06** | 生产接线 PASS；整体未闭合 | **未闭合**；**「生产接线」= runtime API 入口（in-repo 真实调用方 = 0）** | `read_sharded_entries` 仅定义于 `runtime.py:2427`；`modules/**` 无调用点。`GROUP_CONTRACT_PRODUCTION.md:5` 明写 HTM1 源码不在本仓；`PRODUCTION_RESULTS.md:179` 明写「HTM1 真实调用方止于出口」。证据 run 15:02–15:03，早于 runtime 16:58。**无 ledger.json**。 |
| **WP-07** | C-AD-19 PASS（判据）；R4 CAUTION-PASS；整体未闭合 | **未闭合（判据 PASS）** | GREEN 40 / seed 41 / RED 21 / CONTROL 41 / busy；root 与 replay 逐字一致；`ledger.json:44` 历史「已闭合」+ `:45` `verdict_current` NOT closed 并列。 |
| **WP-08** | P0 20/0/1；C-AD-14 PASS(product I/O)；GC/pack/fs PASS；C-AD-16 4/8；整体未闭合 | **未闭合**；**P0 = 复合快照**；**C-AD-14 = 条件性（见 §3-F2）** | `RUNNER_ROLLUP` 16:45:49Z；18/21 案 runner_f40 + 3 案 rerun；runtime 16:58 后仅 B-HOM 4 案重跑（18:24，当前指纹）。G-7 证据真实（`G7_RESULT.json` 含消融/RED/GREEN/CUI-E-213）；`root_pointer.stale=null`。 |
| **WP-09** | 1e4 5/5 ≤50；`can_close_wp09=false` | **未闭合**；**不在 spec/topology 基线内（超 F-7 节点）** | 5/5 medians 38.95/43.64/43.50/41.41/49.60；rerun 47.5483（1/6 >50，max 51.8917）；V3/cache-off 非产品门；1e5 61.28 非目标。spec/topology `WP-09` 命中 **0**。 |
| **C-AD-19** | PASS（判据；GN-004 R4 CAUTION-PASS；待 [V]） | **四锚一致（判据 PASS）**；任务未闭合 | `spec.md:487` / `topology.md:487,503` / `tasks.md:62,186,191` / `checklist.md:49`；数值 40/41/21/41/busy 四锚一致；不承诺真实并发多写者、R4 均载。 |
| **C-AD-14** | PASS（product I/O；CPU-spin 残差） | **条件性：按冻结判据不满足；按未核验的改口径为 PASS → 当前不可判定** | 见 §3-F2。 |
| **场景 P0** | 20 PASS / 0 FAIL / 1 UNDECIDABLE（A-B07） | **事实成立（rollup 快照）**；**非单一代码快照 21 案** | `RUNNER_ROLLUP.json` counts；`generated_at=08:45:49Z`；A-B07 reason `bridge_disconnect_not_runnable_headless`；九件套齐、orphans=0、wall_violation=false。 |
| **MDLT** | 最小 MDLT PASS（第 2 次运行） | **PASS（当次运行范围）** | `RESULT.md:5,25-34`：`ses_e1c4c84a7ffeqpslt3t3LpdYFO`；`deepseek-v4-flash` / `Cherry-deepseek` / finish=stop；桥 +24 SSE / +6 accepted；attempt1 UNDECIDABLE 如实保留。 |
| **BLK-9** | PASS（当前码 f38 单一全绿） | **已闭合（证据层面）** | `BLK9_FINAL_GREEN.md:12-13,29-33`：指纹 `3CC29712…`/`80EFC429…` 前后一致；103/37 两跑；`test_a_rto` PASS（p50 456.8–463.7，max 554/575，D-T4 薄余量保留）。 |
| **通道 B 全局** | 最小 MDLT PASS；全 UI 后置 | **部分（最小注入 PASS；全 UI 组未跑）** | `tasks.md:338`、`checklist.md:163`；B-UI-01..05 未跑；WP-04/06 专属 MDLT 未跑。 |
| **1e6 / 1e8** | WP-03 1e6；06/08/09 未跑；1e8 不可达 | **诚实边界** | 未写「1e6 全覆盖」；1e8 未写实测。 |

---

## 3. 关键发现（条件映射）

### F1｜现行产物与证据快照不一致（HC-1 / SC-3 / EC-3；D-T5 来源漂移）

**事实**：
1. **WP-04 桥**：`BLK8_RERUN_REPORT.md:15` 与 `ledger.json:50` 绑定 `u0_http_bridge.py = 15C12BD5…`（17:43:24，327,036B）；动态证据最后时点 18:19。审查时点文件 = `15EA17B3…`（18:58:14，345,769B），且中间出现 `68ED78E2…`（18:53，345,724B）。**无任何动态证据覆盖当前 hash。**
2. **WP-06**：证据 `f40_canonical_20261116T070232Z` 时间 15:02–15:03；`runtime.py` mtime 16:58:52。**证据不覆盖当前 runtime。**
3. **P0**：`RUNNER_ROLLUP` 16:45:49；18/21 案来自 16:29 前后、3 案来自 16:42–16:45；runtime 16:58:52 之后仅 B-HOM 4 案重跑（18:24）。**「20/0/1」是逐案最新复合，不是单一代码快照的 21 案重跑。**
4. **MDLT**：17:32–17:33 运行；桥 17:43 又变、18:53/18:58 再变。MDLT 的桥计数与 UI 观测属**当次运行**，不覆盖当前桥。

**判定**：这不是作者写作时造假——写作时（BLK-8 18:15、note §14 18:45）绑定值仍与磁盘一致；是**审查窗口内的并发改动导致「当前版本」语义失效**。因此：
- 「WP-04 桥接线 PASS」「WP-06 生产接线 PASS」「P0 20/0/1」「MDLT PASS」在**其快照内**成立；
- 在**当前代码**上，前两项为 **`当前不可判定`**，P0 为 **部分覆盖**，MDLT 为 **当次行为 PASS、当前桥未重验**。

**风险**：`tasks.md:332,334`、`note.md:340,356` 把这些 PASS 写成无版本限定的「当前」结论；人类签收时会把「旧快照 PASS」读成「现在也 PASS」。

### F2｜C-AD-14 口径改判缺独立凭证（SC-1 / SC-3 / EC-6 / EC-7）→ **SOFT_BLOCK**

**事实**：
- 冻结判据：`spec.md:482`、`checklist.md:45`「四项同时成立（preempt p95≤50ms、注入 ratio≤2.0、slice≤20s、RSS<1GB）」，复算方式「四项同时成立才可声明」。
- 测量文档：`C_AD_14_MEASURED_PRODUCT.md:57-58` 明写「ratio 是否 ≤2.0 取决于 during 工作负载定义；在固定口径（含暖机）前，不得以单组数字宣称稳定达标」；`:72` `UNDECIDABLE(scope)`。
- 实测：I/O 口径 ratio 0.93–1.07（PASS 面）；CPU-spin 2.06–2.64（另 3.84）> 2.0（不满足面）。
- 改判载体：仅 `tasks.md:217`「C-AD-14 during = 产品 I/O（confirmed）」与 `note.md:333`「用户裁决（2026-11-15）」；**无 governance submission / 裁决回执 / 独立锚点**。`checklist.md:45` 同一行仍保留「四项同时成立才可声明」的复算方式，形成**字面自相矛盾**。
- `checklist.md:262`、`C_AD_14_MEASURED_PRODUCT` 以外的四锚行（`tasks.md:160,168`、`note.md:321,322,341,347`）仍是旧口径 `UNDECIDABLE` / 「during 待裁」/ provisional。

**判定**：按冻结判据，C-AD-14 **不满足**；按声称的人类裁决，可记 PASS(product I/O)。**审查侧无法独立确认该裁决**，故该 PASS 的证据链在本审查中不闭合 → **SOFT_BLOCK（送人类确认口径与范围）**，不得写成「无条件四项同时成立」。

### F3｜WP-06「生产接线」是 API 级，不是端到端生产链（HC-1 / EC-3）

**事实**：`read_sharded_entries(` 在 `modules/**` **只出现定义处** `cui/core/runtime.py:2427`，无任何调用点（全仓 grep）；调用者只在 `landing/GL_A/WP06/probes/**` 与 `production/smoke_sharding.py`。包内已如实标注：`GROUP_CONTRACT_PRODUCTION.md:5`「HTM1 源码未改（硬边界）」；`PRODUCTION_RESULTS.md:179`「HTM1 真实调用方止于出口」；`GL_A_WP06_STATUS.md:43`「WP-06 专属 MDLT 未跑；全局最小 MDLT 不等价」。

**判定**：「runtime→sharding 的 production reader 路径」= 已闭合（API 级）；「真实生产消费者端到端」= **未闭合**。`tasks.md:334` 的「生产接线 PASS」丢失了范围限定，应改为「API 入口 PASS；真实调用方未接」。

### F4｜四锚与组包状态级矛盾（HC-3 / SC-3 / EC-3）

| # | 矛盾 | 证据 |
|---|---|---|
| F4-1 | 人类 `[V]`：spec/checklist 写「未给、不启动落地」；tasks/note 写「已给（2026-11-13）」 | `spec.md:3`、`checklist.md:124,186,197` vs `tasks.md:312`、`note.md:292` |
| F4-2 | 落地段：topology 写「全部未开始」；tasks §7 写 8 个 WP 已落地 | `topology.md:5,63,357,363` vs `tasks.md:57-64,326-339` |
| F4-3 | 通道 B：checklist §3/§7 写 `BLOCKED(no_dev_live_boundary)`；tasks/note 写「最小 MDLT PASS」 | `checklist.md:89,163`、`tasks.md:317` vs `tasks.md:338`、`note.md:338` |
| F4-4 | WP-09 不在基线：spec/topology 零命中；tasks/checklist 有节点 | `spec.md` 0 命中、`topology.md` 0 命中；`tasks.md` 33 命中 |
| F4-5 | checklist §1 vs §11 双轨：C-AD-1..13/16/17/18 §1「未测」、§11 PASS/PARTIAL；表头「§1 为 PRE 基线」不成立（§1 含全部 C-AD 行） | `checklist.md:32-50` vs `:254-267` |
| F4-6 | checklist §1 注「C-AD-6 产品实现尚未落地」；但产品 `u0_anchor_index.py:30` 已有 `IncrementalMMR`（2026-11-15），§11 已 PASS | `checklist.md:52` vs `u0_anchor_index.py:30`、`mmr_5000.json` |
| F4-7 | `tasks §3.2` 标题「落地段（未启动）」；WP-03/06/07/08 task_id 未回填；GL lead / LAND-VERIFY / LAND-GN004 仍「未开始/待回填」 | `tasks.md:278-290` |
| F4-8 | `note` 首屏七字段停在 14:20 快照（「人类 [V] 未给、落地未开始」）；表头指向 §13，最新为 §14 | `note.md:53,57-60,353` |
| F4-9 | `tasks §7` WP-03 残余写「1e5 61.28」——61.28 实为 WP-09 的 1e5 Δ | `tasks.md:331` vs `WP09/CLOSEOUT_FINAL_20261115.md:13` |
| F4-10 | `tasks R-4`「public/schema 契约 未开始」与同表 `R-2`「五类已落位」互斥 | `tasks.md:313 vs :315` |
| F4-11 | spec 残留表仍写 G-7「未注入验证」、F-2「未消费」；WP-08 已注入并消费 | `tasks.md:321` vs `G7_RESULT.json`、`RESULTS.md:55-63` |

**判定**：四锚可作**设计/判据基线**，**不可作落地现状真相源**。BLK-6 的「组包侧」已大体同步（见 F5），**剩余面在四锚侧**。

### F5｜BLK-6 组包侧同步已发生（更正 LAND-VERIFY 的过期指控）

**事实**：
- WP-02 CLOSEOUT 顶部有「现行口径（2026-11-16 同步）」+「旧表述引文（保留为历史）」（`CLOSEOUT.md:4-5`）。
- WP-04 ledger `sha256=58ED069B…` + `sha256_prior=A8F3ADD3…`；R-V6 = `closed_candidate_channel_A`；`write_surface_note` 解释旧矛盾（`ledger.json:153-155,194,232`）。
- WP-08 ledger `c_ad_14=PASS(product_io)` + prior、`fs_retirement=done` + prior、`did_not_write` 已剔除本轮实际写入（`ledger.json:132-134,186-192`）。
- WP-05 ledger `independent_report=verify_strict/VERIFY_STRICT.md`（`ledger.json:355`）。
- WP-07 ledger `status`/`verdict_current` 已更新（`ledger.json:6-7,44-45`）。

**判定**：`LAND_VERIFY_REPORT.md:49/118-121` 与 `LAND_VERIFY_UPDATE.md:79-81` 中「WP-02/WP-04/WP-08 未回填」的指控**已过期**（它们把「保留的旧引文」读成「未回填」）。引用这两份汇总时须以组包现文为准。**这不改变 BLK-6 仍在（四锚侧）**。

### F6｜证据与记录缺口（EC-3）

| # | 缺口 | 证据 |
|---|---|---|
| F6-1 | WP-02、WP-06 **无 `ledger.json`**（rules-7-a §四 台账） | 目录清点；WP-06 task_id 仅散见 `PRODUCTION_RESULTS.md:193` |
| F6-2 | `tasks §3.2` 未回填 WP-03/06/07/08 task_id 与 LAND 行 | `tasks.md:283-290` |
| F6-3 | WP-03 `RESULTS.md:5` 仍「未闭合（2 项硬指标红）」 | 与 `CLOSEOUT.md:13` 的 Stage 2 闭合冲突 |
| F6-4 | WP-03 cold 值三处不同：CLOSEOUT 49.72 / artifact 48.801 / 另一跑 48.77/49.43 | `gate_stage2_quiet2_runs.json:39,97,155` |
| F6-5 | WP-09 rerun 6 样本 1/6 >50，仅 checklist §9.3 记录；`tasks §7`/`note §14` 未记 | `checklist.md:247` vs `tasks.md:337`、`note.md:357` |
| F6-6 | `land/verify` 写 `public/schema/anchor/**` 12 文件；实际 13（缺 `anchor.schema.json`，已 deprecated） | 目录清点 |
| F6-7 | WP-02 内部数值小差：387.0ms 标「6 轮中位」按列序复算 385.306；L4「另跑 13.37s」在 verify/runs 未见 | `CLOSEOUT.md` 表 vs `verify/runs/**` |

### F7｜MDLT / 人类裁决的可核验性（EC-6 / EC-7）

- MDLT 模型 = `deepseek-v4-flash`，与 v47「真实 provider 模型 ID = `deepseek-flash`」冲突；`WAIVER.md:5` 称「人类书面对话指令」授权仅本轮。**WAIVER 是转录，非独立回执**；`RESULT.md:33` 的红先证明确「v47 标准模型断言失败」以证明非标准。
- 场景 A-B07 = `UNDECIDABLE(bridge_disconnect_not_runnable_headless)`：如实保留，未写成 PASS。
- 11-13 `[V]`、11-15 `during=产品 I/O`、11-15 MDLT 豁免：三项均为**转录型人类裁决**，无独立载体。审查侧只能记「未见独立回执」。

### F8｜无假 PASS 核查结论

- **BLOCKED / UNDECIDABLE 未被写成 PASS**：A-B07、通道 B、1e8、WP-04 整体、WP-05/06/07/08/09 `can_close=false` 均保留原状（`checklist.md:163`、`tasks.md:317`、各 ledger `can_close`）。
- **F40 PASS 未被写成产品 PASS**：`BLK8_RERUN_REPORT.md:101`、`PRODUCTION_RESULTS.md:5`、`BLK9_FINAL_GREEN.md:5` 均有「不判产品 PASS/闭合」声明。
- **旧门未被写成达标**：Stage 1 5ms 明确「历史 FAIL」；旧 200MB 门保留历史；旧 `BLOCKED(load_window)` 明确「不得读成 PASS」（`GL_B_WP03_CLOSEOUT.md:26`）。
- **唯一「PASS 与证据链不闭合」= C-AD-14**（F2，SOFT_BLOCK）；其余 PASS 均有实体证据文件，但部分**证据快照 ≠ 当前产物**（F1）。

---

## 4. 文档同步核对（checklist §11 / tasks §7 / note §14 vs 组包）

| 项 | checklist §11 | tasks §7 | note §14 | 组包现文 | 一致？ |
|---|---|---|---|---|---|
| WP-02 | 未列 WP 粒度 | 持久化口径闭合 | 未列 | CLOSEOUT「持久化口径闭合；Δ 转 WP-09」 | ✅（粒度不同） |
| WP-03 | 未列 | Stage 2 闭合；**1e5 61.28** | 未列 | Stage 2 闭合；1e5 mixed 4.781ms | ⚠️ 61.28 误挂（属 WP-09） |
| WP-04 | C-AD-1..7 PASS 含 WP-04 | BLK-8 PASS（消费函数体级） | BLK-8 当前 bridge 15C12BD5 | 通道 A PASS / 通道 B BLOCKED；绑定 15C12BD5 | ⚠️ 未写「当前 hash 已变」；未写通道 B |
| WP-05 | C-AD-8/9/11/12 PASS | R5 CAUTION-PASS；O-1 PASS | 未列 | R5 CAUTION-PASS；`can_close=false` | ✅ |
| WP-06 | C-AD-7 PASS | 生产接线 PASS | 未列 | API 级接线；HTM1 调用方不在本仓；无专属 MDLT/1e6 | ⚠️ 范围丢失 |
| WP-07 | C-AD-15/19 PASS | C-AD-19 PASS；R4 | 未列 | 同；不承诺真实多写者 | ✅ |
| WP-08 | C-AD-14/16/17/18 | P0 20/0/1；MDLT PASS | P0 20/0/1；8态/G-7/GC/R4 | 同 + C-AD-14 product I/O + 4/8 + stale=null | ⚠️ 未写「P0 复合快照」；未写 C-AD-14 CPU-spin |
| WP-09 | §9.3 有；§11 未列 | 1e4 5/5 ≤50 | 0.40/1e5 | 5/5；rerun 1/6 >50；`can_close=false` | ⚠️ 1/6 只在 checklist §9.3 |
| 通道 B | §3/§7 `BLOCKED` | 最小 MDLT PASS | 全 UI 后置 | 最小 MDLT PASS；全 UI 未跑 | ⚠️ §3 与 §7 两口径并存 |
| 人类 [V] | §11 无行 | §5 R-1「已给 2026-11-13」；§7 待 [V] | §14 未提 | — | ❌ 四锚内部不一致 |
| 台账 | — | §3.2 `未启动`；LAND 行未开始 | — | 组包已有 task_id | ❌ 未回填 |

**结论**：**headline 值大体一致，限定词与台账不一致**。`note §14` 的 4 条 bullet 漏掉 C-AD-13 PARTIAL、C-AD-14 CPU-spin、C-AD-15 单写者限缩、C-AD-16/17 PARTIAL、WP-04 GAP-D1/D2、WP-05 待 [V]、WP-06 无专属 MDLT/1e6、WP-09 1/6 >50、通道 B 全 UI 未跑。**这些漏项会直接改变人类对「接受到什么程度」的判断。**

---

## 5. 残余清单（原样保留，不得写成「已解决」）

### 5.1 Blockers / 条件性阻断

| ID | 项 | 状态 |
|---|---|---|
| BLK-1 | C-AD-14 during 定义 | 已由（未独立核验的）人类裁决降级为「产品 I/O」；**CPU-spin 2.06–2.64（3.84）>2.0 残差保留**；最终 `[V]` 须显式接受 |
| BLK-2 | WP-04 整体未闭合 | R-WP04-V6 = 通道 A 闭合候选；通道 B BLOCKED；GAP-D1/D2；U1 stub/SSE 静态；**当前桥 hash 未覆盖** |
| BLK-3 | WP-08 整体未闭合 | C-AD-16 4/8；G-7 stale=null；GC keep-roots；R4；PACK-PREV-LIVE / TOMBSTONE-NS / COMPACT-BUDGET；O-2/O-4/O-8/O-10/O-11/O-12 |
| BLK-4 | WP-05/06/07/09 `can_close=false` | WP-06 生产接线为 API 级；WP-07 不承诺真实多写者；WP-09 0.40ms 余量 |
| BLK-5 | 通道 B 非全量 | 最小 MDLT PASS；B-UI-01..05、WP-04/06 专属 MDLT 未跑 |
| BLK-6 | 状态/台账漂移 | **组包侧已同步；四锚侧仍在**（F4 全表） |
| BLK-7 | WP-02 仅持久化口径闭合 | Δ100 字面红转 WP-09；WP-09 自身 1/6 >50 |
| BLK-8 | WP-04 桥指纹 provenance | 旧漂移（C056AE61→15C12BD5）已重跑；**新漂移（15C12BD5→68ED78E2→15EA17B3）未覆盖** |
| BLK-9 | WP-08 B-HOM F40 曾 9P/1F | **已闭合**：18:24 当前指纹 103/37 两跑全绿；D-T4 薄余量保留 |

### 5.2 残差（按域）

- **WP-02**：R1 sqlite append 无 1MB 帧守卫；R2 Δ100 F 对 before 镜像敏感；R3 crash 上界未标定；R4 `replay_journal(0)` 瞬时物化；R5 >256KB 未测；R6 durable truncate 未显式 fsync；R7 GAP-D1/D2。
- **WP-03**：COMPACT（墓碑 2,510 无 compaction）；LOAD（争用窗 8.300/8.864 >8.0）；OPEN-13/15/16；D-T1/D-T2/D-T4；R4 router↔shard 非原子；R3 `supersedes` 未持久化；R8 无 scope range 退化；GN-004 round 7 原始审查文件不在本证据树（仅引用）。
- **WP-04**：GAP-D1；GAP-D2；F8-G1（>4KB 无逐条 visibility）；R-WP04-V3/V4/V5；U1 `feed_kernel_event` 打桩；SSE→队列→线程仅静态；`D2-E-PATH` 仅静态；**当前 hash 未动态复跑**。
- **WP-05**：O-R5-1 独立报告相对 ledger 陈旧；O-R5-2 checklist C-AD-8/9/12 未测；O-R5-3 capture stdout 缺 expected/observed/ratio；O-R5-4 探针 RSS 断言未生效；`signal("drain")` 兼容语义变更；1e6/dev/live 未跑。
- **WP-06**：O-5 零片 manifest 边界；O-6 half-shard 术后构造；O-7 历史一次未加锁 37.5s；O-8 无 git 机械 diff；O-9 无专属 MDLT/1e6；O-1 锚点未传播；HTM1 真实调用方止于出口；**无 ledger.json**。
- **WP-07**：R4 跨片 2PC；C-AD-19-NO-MW；CAD19-LEGACY；CAD19-EVID；O-R4-1..3 文本；1e6 未跑。
- **WP-08**：C-AD-14 CPU-spin；C-AD-16 4/8；G-7 stale=null；GC-KEEP-ROOTS；PACK-PREV-LIVE；TOMBSTONE-NS；COMPACT-BUDGET；R4；O-2 reconcile_walk 无生产触发；O-4 slice/RSS 1e4 结构性绿；O-8 GC keep-roots 需人类接受；O-10「read-only」注释不准确；O-11 旧 reader v2 非真实历史产物；O-12 `CUI_TREE_PACK_COMPACT` 默认 ON；B-HOM F40 D-T4。
- **WP-09**：V3-SCOPE（56.9–71.1 非产品门）；COMPACT-O(N)（537/801ms，median 门不覆盖）；MARGIN（最差 49.60，0.40ms；rerun 1/6 >50）；1e5 61.28 非目标；O-5 f38/crash 未独立重跑；**不在 spec/topology**。
- **全局**：1e8 本机不可达（诚实标注）；WP-06/08/09 未跑 1e6（WP-03 已跑）；旧 5ms/200MB 保留历史；F40 PASS ≠ 产品 PASS；MDLT `deepseek-v4-flash` 仅本轮豁免；全 UI 组未跑。

---

## 6. 最终 `[V]` 需明确接受的项（1–10）

> 建议以选择题形式逐项裁决；不建议「一揽子接受」。

1. **C-AD-14 口径**：确认或否认 2026-11-15「during = 产品 I/O」裁决。(A) 确认，并显式接受 CPU-spin 2.06–2.64（及 3.84）>2.0 为残差、C-AD-14 记 PASS(product I/O)；(B) 不确认 → 回退 `UNDECIDABLE(scope)`（按冻结判据不满足），WP-08 不闭合；(C) 要求 CPU-bound 下 ratio≤2.0 才闭合。**这是唯一 SOFT_BLOCK，必须单独裁。**
2. **WP-04 桥接线现行版本**：(A) 接受「静态接线在当前 `15EA17B3` 在位、动态证据仅覆盖 `15C12BD5`」，并在 `[V]` 记录重跑欠账；(B) 要求先在 `15EA17B3` 上重跑 BLK-8（4 案 + HSG 12）再判。**另需说明** 18:53/18:58 的 BP-2/BP-3 改动归属（同文件跨线写入是否有令牌/协同）。
3. **WP-06「生产接线」范围**：(A) 接受「runtime API 入口 + HTM1 调用方不在本仓」为生产接线，1e6/专属 MDLT 记残差；(B) 要求接真实 HTM1 调用方或补 1e6 后再判。
4. **规模与 P0 快照**：(A) 接受 1e4/1e5 为本轮规模、1e6 记残差、1e8 不可达；接受「P0 20/0/1 = 逐案最新复合、B-HOM 已按当前码重验」；(B) 要求在 16:58 后的 runtime 上重跑全部 21 案。
5. **WP-08 C-AD-16 / G-7**：(A) 接受 4/8 producer 的 PARTIAL；接受「非 ready（degraded + `CUI-E-213`）」即满足 C-AD-18，`root_pointer.stale=null` 记残差；(B) 要求 8 态全 producer / 显式 `stale` 字段。
6. **GC keep-roots / R4**：(A) 接受新 retention 语义（未保留旧 root 可失 blob）与 R4 跨片 2PC 为残差；(B) 要求保留旧 root 兼容期 / 修 R4 后再判。
7. **WP-09**：(A) 接受 1e4 median≤50 + 0.40ms 余量 + 1/6 样本 >50（median 判据）；接受 WP-09 为 F-7 之外新增节点（spec/topology 未载）；1e5 61.28 非目标；(B) 要求 max/p95 或更大余量 / 先入拓扑再判。
8. **通道 B / MDLT**：(A) 接受「最小 MDLT PASS + 全 UI 组（B-UI-01..05）与 WP-04/06 专属 MDLT 后置」；确认 `deepseek-v4-flash` 本轮豁免仅本轮有效；(B) 要求全 UI 组与专属 MDLT 后再 `[V]`。
9. **文档同步（BLK-6）**：(A) 要求 `[V]` 前先完成纯文档同步（不改判据/数字）：checklist §1/§11 合并或加替换标记；tasks §3.2 回填 + LAND 行；note 七字段首屏；spec/topology 的 [V]/落地段状态；WP-09 入拓扑或显式声明超范围；tasks §7 的 61.28 归属；tasks §7/note §14 补 1/6 >50；(B) 接受当前口径并在 `[V]` 记录「已知漂移」。
10. **全局与 G2**：确认「未过 G2 / `current-note` 未同步」下不得宣称全局闭合；由主线程在 `[V]` 后执行 G2 closeout；把 A-B07 与全部 `BLOCKED`/`UNDECIDABLE` 原样带入交付记录。

---

## 7. 未独立验证项（不得伪装为已证伪）

1. **未复跑任何测试**：1e4/1e5/103/37/40/40/42/42/20/0/1 等数值均为**读取证据文件与报告**，未重跑；F40 六值未复算。
2. **未独立验证人类裁决**：11-13 `[V]`、11-15 `during=产品 I/O`、11-15 MDLT 豁免、`[V]` 议程本身——均为四锚/WAIVER 转录，无 governance 回执 / 独立锚点；本审查只能标「未见独立载体」。
3. **未验证 `task_id` 真实性**：仅核对 `ses_…` 字符串在台账/报告中的逐字一致性与落点存在；无法证明会话归属。
4. **未验证桥/核运行态行为**：未启 dev / 未注入 / 未连 CDP；当前桥 `15EA17B3` 只做静态读取 + AST 解析，**未做动态行为验证**。
5. **未验证 1e6/1e8**：未跑；1e8 仅接受「本机不可达」的诚实标注。
6. **未验证 cross-branch 写入授权**：18:53/18:58 的 bridge 改动与 BP-2/BP-3 段归属，未查令牌/协同记录（`OFFSET_REGISTRY`/协同锚点未读）。
7. **未验证 WP-02/WP-03 的内部数值小差**（387.0 vs 385.3、L4 13.37s、cold 49.72 vs 48.801）：仅记录，不判定产品影响。
8. **G3 仪器**：加载并做相关投影（附录 A），但**未重开 T1 规划判定**，SP-06 假设清单等未逐条全评。

---

## 8. 后续动作（给主张者 / 主线程）

**必须（送人类前或 `[V]` 同时）：**
1. 对 **C-AD-14** 拍单一裁决（§6-1），并在 `checklist.md:45` 增加一句「产品 I/O 口径 vs 冻结四项同时成立的替代关系」，消除字面自相矛盾。
2. 对 **WP-04 当前桥**做二选一：重跑 BLK-8（推荐，成本低：4 案 + HSG ≈ 45s 墙内）或在 `[V]` 明写「动态证据仅覆盖 15C12BD5」。
3. 对 **WP-06** 把「生产接线 PASS」改为「API 入口 PASS；HTM1 调用方未接」；若人类要端到端，需接真实调用方。
4. **BLK-6 纯文档同步**（不改判据/数字）：checklist §1/§11、tasks §3.2 + §7、note 首屏 + §14、spec/topology 的 [V]/落地段、WP-09 入拓扑、61.28 归属、1/6 >50。

**建议：**
5. 补 WP-02 / WP-06 的 `ledger.json`（含 task_id 与 second location），或在 `[V]` 明写豁免。
6. 把 `land/verify` 的「12 文件」更正为 13（含 `anchor.schema.json`），并标注 `anchor.schema` 已 deprecated。
7. 把 BLK-9 的 D-T4 薄余量（p50 456.8–463.7，max 554/575）写入 `[V]` 残差，不写成「全绿无风险」。

---

## 9. 附录 A：G3 仪器投影（SP/PR 与本次审查点相关部分）

> 说明：本对象是**落地包 + 交付前状态**，不是新规划。以下仅记录与「四锚可用性 / 证据链 / 三值 / [V]」相关的投影；**不重开 T1 规划判定**。

| 判据 | 本次投影 | 分级 |
|---|---|---|
| SP-01 判据↔节点 | 四锚 C-AD 表与 WP 节点大体可映射；**WP-09 无 spec/topology 节点** | SOFT |
| SP-02 粒度 | WP-02..08 可独立判定；WP-09 为新增节点 | 观察 |
| SP-03 三向映射 | 因 WP-09 缺位，spec/topology/tasks 三向不一致 | SOFT |
| SP-04 断面恢复 | note 三段形式完整；**七字段首屏与 §3.2 台账滞后** | SOFT |
| SP-05 判据→独立证据 | 多数有实体证据；**C-AD-14 证据链依赖未核验改口径**；C-AD-1/6 证据存在但四锚未挂指针 | SOFT（C-AD-14 升 SOFT_BLOCK） |
| SP-06 假设清单 | 四锚只有零散「假设」表述，未见完整「已验证 vs 推断」表 | 观察（本次未重评） |
| SP-07 三值 / [V] | 三值使用存在但混入 PASS/PARTIAL；[V] 仅转录 | SOFT |
| SP-08 共享面调度 | 共享核/桥/offset 有纪律；**同一 bridge 文件在 WP-04 闭合后被其他功能改动**，未见本次协同记录 | SOFT |
| SP-09 治理密度 | 本审查密度足够覆盖落地包与四锚一致性 | 观察 |

| 探针 | 输入 | 结果 | 红先证 |
|---|---|---|---|
| PR-01 抽样重入 | 抽查 WP-04 BLK8、WP-06 PRODUCTION、WP-08 P0/BLK9、WP-09 rerun、MDLT | 均能定位到实体证据；**WP-04/P0 存在「证据≠当前产物」** | 不适用（只读取证） |
| PR-03 拓扑复算 | 四锚 §10/§4 与 tasks §7 | WP-09 缺位、[V]/落地段状态相反 | 不适用 |
| PR-06 对照物完整性 | 四锚 + note + 变更记录 | 四锚/note 在案；点级矩阵/冲突图在 topology；**假设清单不完整** | 不适用 |

---

## 10. 写面 / task_id

### 10.1 实际写过路径（仅此）

- `test_reports/f37/drift/anchor-discovery/gn004/LAND/LAND_GN004_FINAL_REVIEW.md`（本文件）
- `test_reports/f37/drift/anchor-discovery/gn004/LAND/LAND_GN004_FINAL_REVIEW.json`（机读摘要）
- `test_reports/f37/drift/anchor-discovery/gn004/LAND/extract/{A_WP02_WP05.md,B_WP03_WP04.md,C_WP06_WP07.md,D_WP08_WP09.md,E_FOUR_ANCHORS.md,F_SCENARIOS_MDLT.md}`（取证叶子件）

**未写**：`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、`current-note.md`、根 `AGENTS.md`、产品代码 / 测试 / 组包 / 场景 / mdlt 证据。

### 10.2 task_id（取证叶；由本审查作为拉起方捕获）

| 叶 | subagent_type | task_id | 交付 |
|---|---|---|---|
| A | general | `ses_e1c04d018ffeZ0uLpiu7B1b9x6` | WP-02/05 提取 |
| B | general | `ses_e1c04b427ffeHNFJaMzOKfyKin` | WP-03/04 + BLK-8 提取 |
| C | general | `ses_e1c049b5dffeCpb57aPYI3a2sX` | WP-06/07 提取 |
| D | general | `ses_e1bf98aeeffepl2qPgy0yc8mXN` | WP-08/09 提取 |
| E | general | `ses_e1bf974efffe1Z0fPB7mY4ewRt` | 四锚全文核验 |
| F | general | `ses_e1bf95c45ffeYvaybeaONnGvx7` | 场景/MDLT 提取 |

> 本审查会话自身的 `task_id` 由**拉起方**从 `task` 工具返回结果捕获；本叶无法自报。上述 6 个 ID 为本叶可见的子叶真实返回。

---

## 11. 三条可复算断言（供后续审查者复核）

1. `u0_http_bridge.py` 当前 SHA256 = `15EA17B3…`（18:58:14），而 `BLK8_RERUN_REPORT.md:15` / `WP04/ledger.json:50` = `15C12BD5…`（17:43:24）→ **不相等**。
2. `RUNNER_ROLLUP.json.generated_at` = `2026-11-16T08:45:49+00:00`；`cui/core/runtime.py` mtime = `2026-11-16 16:58:52`（本地）→ **rollup 早于 runtime 13 分 3 秒**。
3. `checklist.md:45` 同一行同时含「四项同时成立才可声明」与「PASS（product I/O；CPU-spin 2.06–2.64 残差）」→ **字面冲突**，需人类裁决替代关系。
