# O-1 独立核验（Leaf-3，indep）· 2026-11-16

> **终版指针**：本文件为初版（仅 O-1 探针）。最终复核 + 独立 1e4/f38/unit46 + ledger/§6.4 核对见 `../strict_evidence_20261116_o1_independent_final/INDEPENDENT_O1_REPORT_FINAL.md`；两版结论一致（PASS），以终版为准。

> 结论来源：自建探针 `probes/o1_independent/o1_probe.py` 对产品 `cui/core/freshness.py` 的实测
> + 契约原文 `GROUP_CONTRACT_STRICT.md` §1/§2。未读取/复用实现叶的断言或辅助函数。
> 产品 sha256 = `505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525`（与契约 §5 记录一致）。

## 1. 判定

- **O-1 缺陷陈述不成立（按契约口径）**：
  - 「未 attach 时 `signal("integrity","corrupt")` → QUARANTINED」→ **实测成立**，属正常隔离落态。
  - 「授权后 `INITIALIZING`/`REBUILDING` 落态但 `classify()==UNKNOWN`」→ **实测成立，但契约 §1.2 O-1 前提条（`GROUP_CONTRACT_STRICT.md:9`）明文规定未 attach（armed=false）时 `classify()` 返回 `UNKNOWN`（`closed/无源/未 armed` 早于 `cold_init`/`rebaseline`，`drain` 例外仍为 `DRAINING`）**。故它是分类语义，不是状态写失败，也不是缺陷。
  - 「旧 `on_repair` 返回 QUARANTINED 却已清 `quarantine_flag/integrity/op`」→ **不可复现**：实测授权修复返回 `REBUILDING` 且仅在 transition 落态后清标记；用 `transition` 探针替身模拟 blocked，验证标记在 transition 调用时刻仍全部在位、blocked 后无任何清标记（§2 bullet 3 顺序要求，`GROUP_CONTRACT_STRICT.md:19`）。

## 2. 六项实测值

1. `FreshnessTracker()` 未 attach：初始 state=UNKNOWN、classify=UNKNOWN、transitions=0、blocked=0。
   `signal("integrity","corrupt")` → **state=QUARANTINED、classify=QUARANTINED、quarantine_flag=False、integrity="corrupt"、op_in_progress="none"**、transitions=1（UNKNOWN→QUARANTINED）。
2. 同态 `on_repair(authorized_by="indep")` → 返回 `REBUILDING`；**state=REBUILDING、classify=UNKNOWN、quarantine_flag=False、integrity=None、op_in_progress="rebaseline"、rebaseline_required=False**。→ 不是「返回隔离态却已清标记」。
3. 未 attach 隔离态，`authorized_by` = None / `""` / `123` / 缺 evidence：四种均 **state=QUARANTINED、classify=QUARANTINED、quarantine_flag=False、integrity="corrupt"、op="none" 全不变**；blocked 落账 reason=`authorized_by_required`（blocked_count 0→1）。
4. 未 attach 隔离态 direct transition（均带 `{"authorized_by":"indep"}`，三者标记均清）：
   - `INITIALIZING`：state=INITIALIZING、classify=UNKNOWN、op=`cold_init`
   - `DRAINING`：state=DRAINING、classify=**DRAINING**、op=`drain`
   - `REBUILDING`：state=REBUILDING、classify=UNKNOWN、op=`rebaseline`
5. 已 attach（persistent+armed）：`on_attach` + `on_reconcile(True,0)` → state=classify=FRESH；`on_integrity("corrupt")` → QUARANTINED；`on_repair(authorized_by="indep")` → **state=classify=REBUILDING**，quarantine_flag=False、integrity=None、op=`rebaseline`。
6. 回归：states=8、all_transitions=56、legal=40、illegal=16；`transition_table()` 56 行（allowed 40 / denied 16）；**40 合法对全部落地成功（seeded 源态 + 授权/完整证据，三条 QUARANTINED 出口同时清标记）**；16 非法对全部 blocked（reason=`illegal`，state 不变）；target 精确匹配额外项：`" FRESH "`/`"fresh"`/`""`/`"DRAIN"`/None 均 `table_out` 且状态不变，同态 exact no-op 不计 blocked。

附加（§2）：非 QUARANTINED（FRESH）调 `on_repair` → blocked `repair_requires_quarantined`、状态不变、无迁移；旧式 `on_repair({"authorized_by":"legacy"})` 成功落地 REBUILDING；旧式空白授权 blocked。

## 3. 契约逐条对照

| 契约原文 | 实测 | 结论 |
|---|---|---|
| `GROUP_CONTRACT_STRICT.md:9` 未 attach 时 classify 按优先级返回 UNKNOWN（drain 例外 DRAINING）；B-1 授权出口仍须落态且清标记 | 未 attach：INITIALIZING/REBUILDING→UNKNOWN、DRAINING→DRAINING；三出口均落态且清标记 | 一致 |
| `:8` QUARANTINED 出口须非空字符串 `authorized_by`；缺失/空/非字符串 → `authorized_by_required`，状态不变并写审计 | 四种未授权形态全部 blocked 且标记不变 | 一致 |
| `:8` 授权成功清 `_quarantine_flag`/`_integrity` 并置目标 op（rebaseline/cold_init/drain） | 三出口实测对应 op 正确 | 一致 |
| `:17` on_repair 仅 QUARANTINED；否则 `repair_requires_quarantined` 不清标记 | FRESH 上调用 blocked 且无迁移 | 一致 |
| `:18` 授权缺失不清隔离标记，blocked 返回当前态 | 四种形态一致 | 一致 |
| `:19` 先 transition(REBUILDING) 落态，仅 result==REBUILDING 才清 stale；blocked 时标记全不变 | transition 替身 blocked：调用时刻标记 `[True,"corrupt","none",True,5,7]`，返回后仍 `[True,"corrupt","none",True,5,7]`、返回 QUARANTINED | 一致 |
| `:11` 同态 exact target 为 no-op；大小写/空白变体 table_out | 实测一致 | 一致 |

未覆盖：§1.3 DEGRADED→FRESH 五字段逐缺项（本轮 6 项未要求，仅用了完整证据落地 40/40）、§2b on_draining 授权/未授权双路（仅经 item4 直接 transition 覆盖 DRAINING 落态）。

## 4. 运行与证据

- 入口：`test_reports/_harness/test_entry_adapter.py`（`--case-timeout-s 120 --whole-timeout-s 120`，无 override/审批）
- run_id：`20261116T053237Z_23748`；counts = `{'PASS':1,'FAIL':0,'BLOCKED':0,'UNDECIDABLE':0,'STALL':0,'TIMEOUT':0}`；exit_code=0；case wall 0.525s / 限 120s；avail 10516.5MB。
- stdout 关键行：`{"verdict": "PASS", "fails": [], "checks": 67, ...}` + 5 行 `OBS itemN_... = {...}`（item1/2/4/5/6 实测量）。
- 器械自检：产品文件存在且 sha256 命中；初始 state/classify 均 UNKNOWN、transitions=0、blocked=0；`signal` 后确实产生 UNKNOWN→QUARANTINED 迁移记录（观测动作真实发生）；attached 态 armed=True/source_kind=persistent 真实生效。
- 红先证（判据非恒真）：`item2_unarmed_classify_is_rebuilding` 的反事实断言（要求 ==REBUILDING）抛 AssertionError，正向断言 ==UNKNOWN 成立；`item6_legal_count_is_41` 反事实抛 AssertionError，正向 40 成立。
- 说明：item6 的 56 对落地检查用探针侧 `_state` 播种源态（仅用于触发 transition 闸门），不是产品写路径；授权/证据与标记清理仍走产品 `transition` 真实路径。

## 5. 写入文件

- `probes/o1_independent/o1_probe.py`
- `probes/o1_independent/probe_observations.json`
- `strict_evidence_20261116_o1_independent/{summary.json,adapter.log,01_o1_probe.py/*}`
- `strict_evidence_20261116_o1_independent/INDEPENDENT_O1_REPORT.md`（本文件）
