# O-1 最终独立复核（indep）· 2026-11-16

> 性质：独立叶复核报告（自建探针 + F40 唯一入口 + ledger/契约/变更档对照）。
> **不宣称 WP-05 闭合**；闭合权归 GN-004 + 人类 `[V]`。
> 上一版（`../strict_evidence_20261116_o1_independent/INDEPENDENT_O1_REPORT.md`）保留为历史，以本文件为最终版。

## 0. 结论：**最终 PASS（O-1 范围）**

- 产品 `modules/模块14_崔判官系统/cui/core/freshness.py`：**size 55647、sha256 `505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525`**（本轮实测，与 O-1 合入值一致）。
- 六项复跑全部与契约一致，**0 FAIL**；1e4 / f38 / unit46 独立复跑全绿。
- 上轮指出的 ledger 登记缺口（缺 `20261116T053435Z_5764`、`final_verification.strict_independent` 陈旧）**已补并经本轮只读复核通过**（见 §8）；残余仅 1 个状态标签措辞 + 1 个重复 case_id（非产品缺陷，见 §5/§8）。

## 1. 六项复跑实测（探针 `probes/o1_independent/o1_probe.py`，67 checks / 0 fail）

| # | 观测 | 实测值 |
|---|---|---|
| 1 | 未 attach `signal("integrity","corrupt")` | state=**QUARANTINED**、classify=**QUARANTINED**、quarantine_flag=False、integrity=`corrupt`、op=`none`；迁移 UNKNOWN→QUARANTINED 1 条 |
| 2 | 授权 `on_repair(authorized_by="indep")` | 返回 **REBUILDING**；state=REBUILDING、classify=**UNKNOWN**、quarantine_flag=**False**、integrity=**None**、op=**rebaseline**、rebaseline_required=False |
| 3 | 无/空/非字符串授权 blocked | state/classify 均 **QUARANTINED**、三标记 `False/corrupt/none` **全不变**、reason=`authorized_by_required`（含缺 evidence 共 4 形态） |
| 4 | 未 armed direct 三出口（带授权） | INITIALIZING→classify **UNKNOWN**/op cold_init；REBUILDING→classify **UNKNOWN**/op rebaseline；DRAINING→classify **DRAINING**/op drain；三者标记均清 |
| 5 | armed 路径 | FRESH→QUARANTINED→修复：**state=classify=REBUILDING**、标记清、op=rebaseline、armed=True/persistent |
| 6 | 回归 | states=8、56 对、40 合法 / 16 非法；40 合法对**全部落地**、16 非法对**全部 blocked(`illegal`)**；`" FRESH "`/`"fresh"`/`""`/`"DRAIN"`/None → `table_out` 且状态不变；同态 exact no-op 不计 blocked |

附加（§2）：blocked-transition 顺序见证——`transition` 调用时刻标记仍 `[True,"corrupt","none",True,5,7]`、替身返回 QUARANTINED 后标记仍全部不变（证明「先落态后清」）；非 QUARANTINED 修 blocked `repair_requires_quarantined` 无迁移；旧式 `{"authorized_by":...}` 兼容、空白授权 blocked。
红先证：2 条判据 RED（反事实 AssertionError）+ GREEN 成立（非恒真）。

## 2. F40 独立复跑（本轮 run_id `20261116T053729Z_20680`）

命令：`test_entry_adapter.py`，`--case-timeout-s 120 --whole-timeout-s 120 --stall-s 90`，`cwd=modules/模块14_崔判官系统`，无审批 override。

| case | status | wall | 结果 |
|---|---|---|---|
| o1_probe | PASS | 0.529s | 67 checks / 0 fail |
| o1_capture_1e4 | PASS | 0.523s | **expected=10000 observed=10000 ratio=1.0 add=10000**（GREEN） |
| o1_f38 | PASS | 11.338s | **103 passed + 37 subtests**（四文件：cui_core/cui_root/cui_adapters/cui_anti_disaster，GREEN） |
| o1_unit46 | PASS | 2.580s | **46 passed**（tests/test_cui_freshness_lifecycle.py，GREEN） |

counts = `{PASS:4, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，exit_code=0，whole 15.011s/120s，avail 11354MB，orphans 空。
器械自检：4 case 均 `result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans` 九件齐备；1e4/f38/unit 各自 `observing_output_nonempty + pytest_summary_present + not_timed_out` 成立；未超墙。

## 3. 契约原文对照（`GROUP_CONTRACT_STRICT.md`）

- `:9` **落态/分类一致性前提（O-1）**：`state == classify() == target` 适用于 armed/正常 attach；未 attach 时 `classify()` 返回 `UNKNOWN`（`closed/无源/未 armed` 早于 `cold_init`/`rebaseline`；`drain` 例外 `DRAINING`）；B-1 授权出口仍须落态且清标记。→ **实测逐字一致**（item 2/4/5）。
- `:8` 三出口授权门 + 授权后清 `_quarantine_flag`/`_integrity` + 置目标 op；`:`17-19 `on_repair` 仅 QUARANTINED、缺授权不清标记、先 transition 后清 stale。→ **一致**。
- 原文盘点：`§1.2` 的 armed 前提文本**在盘且可逐字引用**（第 9 行），非事后追述。

## 4. ledger / 变更档核对

| 核对项 | 结果 | 依据 |
|---|---|---|
| 产品 sha/size | **一致** 505a1e8a…116525 / 55647 | ledger `code_fingerprint.sha256`/`.size`、`strict.product_sha256`/`.product_size`；本轮两次 Python 实测一致 |
| unit 46 | **一致**（ledger 声明 46；本轮独立复跑 46 passed） | ledger `strict.unit_tests`、`strict.o1.unit_tests`；本报告 §2 |
| O-1 leaf F40 | **在册** `20261116T052551Z_24384` PASS（o1_unit 46 / o1_f38 103+37，标注 local、非闭合证据） | ledger `f40_runs[case_id=wp05_o1_unit+f38]` |
| O-1 **final** F40（GL-A `20261116T053435Z_5764`） | **已登记**：`strict.f40_run_id`、`f40_runs`（ledger:209-215）、`strict.o1.official_closure_f40`（ledger:406）、`final_verification.strict_f40`；盘上证据 PASS 2/0 | ledger + `strict_evidence_20261116_o1_final/summary.json` |
| O-1 独立 final F40（`20261116T053729Z_20680`） | **已登记**：`f40_runs`（ledger:216-221）、`strict.independent_final_run`（ledger:417/426） | ledger |
| independent task | **在册** `ses_e1d2b54eaffeTtXziV4LP8qJTy`（67 checks；首次 adapter `20261116T053237Z_23748`、final `20261116T053729Z_20680`） | ledger `leaves[WP05_STRICT_O1_INDEP]`、`strict.o1.independent` |
| `can_close=false` | **一致** `can_close_wp05=false` | ledger 顶层 |
| 内部措辞 | `final_verification.strict_independent` = `PASS O-1 final (4 cases), unit 46, f38 103/37`（上轮指出的陈旧措辞已替换为 PASS 记录） | ledger |

变更档 `20261115_模块14_WP05_八态迁移扩展.md` **§6.4 = 第 91–99 行**（O-1 修复与未 attach 前提）、**§6.5 = 第 101–105 行**（最终 F40/独立核验）：`:96` sha/size 与实测一致；**§6.5 `:103-104` 已补** GL-A `5764`（1e4 10000/10000、f38 103/37、2/0）与独立叶 `053729`（4 case PASS、unit 46、67 checks）；`:105` sha/size + `can_close_wp05=false` + 1e6/dev/live 未跑。与 `STRICT_RESULTS.md §10`（L120–125）逐条一致。

## 5. 是否存在 FAIL

- **产品/契约：0 FAIL**（本轮 67+4 case 全绿；契约 §1.2/§2 无不一致项）。
- **账本：登记缺口与陈旧措辞已修复**（本轮只读复核通过）；**残余 2 项非阻断标记问题**（均非产品缺陷、不影响 O-1 判定）：
  1. `ledger.json:251` 顶层 `status` 仍为 `o1_fixed_independent_verified_pending_gl_a_f40_gn004_human`——GL-A F40 已登记（`:406` / `:210`），标签中 `pending_gl_a_f40` 已过期；建议改为 `..._pending_gn004_human`。
  2. `ledger.json:209` 与 `:216` 两个 `f40_runs` 条目共用 `case_id="wp05_o1_final"`（run_id 分别 5764 / 20680）——按 case_id 机器检索会歧义，建议后者改名（如 `wp05_o1_independent_final`）。

## 6. 是否可 R5 窄复审：**可以（输入已预核通过）**

- 依据：O-1 范围三层证据均已就位且可复算——产品指纹（sha/size）、行为判据（67 checks）、独立 F40（4 case PASS）+ GL-A F40（2 case PASS）；契约 §1.2 armed 前提文本在盘；ledger / `STRICT_RESULTS §10` / 变更档 §6.5 三者最终 F40 与 67 checks 记录一致（本轮 §8 只读复核）。
- 建议 R5 窄范围只审：① `strict_evidence_20261116_o1_independent_final/**`（本轮）+ `strict_evidence_20261116_o1_final/**`（GL-A 5764）；② 契约 `:9` + 变更档 §6.5；③ ledger `strict.f40_run_id` / `strict.o1` / `final_verification` 与上述证据的一致性。
- 边界（不得放大为闭合）：1e6/dev/live 未跑；f38/unit46 为**执行**实现叶套件（独立运行，不构成新 oracle）；**WP-05 闭合仍待 GN-004 + 人类 `[V]`**。

## 7. 本轮写入

- `probes/o1_independent/probe_unit_46.py`（新增）；`probes/o1_independent/o1_probe.py`、`probe_observations.json`（复用/复跑）。
- `strict_evidence_20261116_o1_independent_final/{summary.json,adapter.log,INDEPENDENT_O1_REPORT_FINAL.md,o1_capture_1e4_facts.json,o1_f38_facts.json,o1_unit46_facts.json,o1_probe/*,o1_capture_1e4/*,o1_f38/*,o1_unit46/*}`。
- 未改产品/测试/契约/ledger。

## 8. R5 前只读复核（2026-11-16 补；Python UTF-8，只读，未跑产品/1e6/重活）

| 核对 | 实测 |
|---|---|
| ledger JSON 合法性 | `json.loads` **VALID**（20 顶层键，含 `strict` / `o1` 于 `strict.o1` / `f40_runs` / `leaves` / `can_close_wp05`） |
| `strict.f40_run_id` | `20261116T053435Z_5764` |
| `strict.f40_evidence` | `landing/GL_A/WP05/strict_evidence_20261116_o1_final/` |
| `strict.o1` | `status=fixed_f40_verified`；`capture_1e4` = `PASS 10000/10000 ratio 1.0 (F40 20261116T053435Z_5764)`；`official_closure_f40` = `20261116T053435Z_5764`（:406）；`independent` = `{PASS, ses_e1d2b54eaffeTtXziV4LP8qJTy, 053237Z_23748, 67 checks}`；`independent_final_run` = `20261116T053729Z_20680`（:426） |
| `f40_runs` | 含 `wp05_o1_final | 20261116T053435Z_5764 | PASS`（:209-215）与 `wp05_o1_final | 20261116T053729Z_20680 | PASS`（:216-221）；后者 detail 记 4 cases / 1e4 / f38 / unit 46 / O-1 |
| `final_verification.strict_independent` | `PASS O-1 final (4 cases), unit 46, f38 103/37`；`strict_f40` = `{5764, PASS 2, FAIL 0}` |
| 陈旧措辞扫描 | `awaiting` / `awaiting GL-A` 全文 **0 命中**（旧 `awaiting` 已清除）；残余状态标签见 §5 |
| `can_close_wp05` | `false` |
| 任务 ID | `leaves[WP05_STRICT_O1_INDEP].actual_agent_id` = `ses_e1d2b54eaffeTtXziV4LP8qJTy`（与独立核验记录一致） |
| 产品指纹（只读） | size **55647**、sha256 **505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525** |
| `STRICT_RESULTS.md §10` | L120–125：5764（2/0，1e4 10000/10000，f38 103/37）+ 独立叶 053729（4/0，unit 46，67 checks，未 armed 契约前提）→ **与本报告 §1/§2 一致** |
| 变更档 §6.5 | L101–105：5764（1e4/f38/2/0）、053729（4 case、unit 46、67 checks）、sha/size、`can_close_wp05=false`、1e6/dev/live 未跑 → **一致** |

**只读复核结论：PASS**（无产品/契约 FAIL；2 项账本标记问题见 §5，非阻断）。
