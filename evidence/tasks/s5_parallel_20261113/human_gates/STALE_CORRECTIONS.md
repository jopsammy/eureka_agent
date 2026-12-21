# S5-PARALLEL · E4 · Stale 校正清单（上游材料 ↔ 支线原文）

> **性质**：只做差异登记，不改写任何支线原文、不重写历史、不宣称闭合。
> 口径：**append-only 较新记录优先、历史不重写**（URSL S-D2b 已确立的同源规则）；P0 时点快照保留为历史引文。
> 复算日期：2026-11-13。每条均给出 stale 位置与较新证据位置；`verify.json` 记录条数。
> 结论先行：**上游 5 份 dossier 的「已裁 / 待裁」主口径基本正确**；stale 主要集中在**支线四锚顶部、README/checklist 的 P0 快照、`branch_gap_audit`、以及若干证据路径写法**。

## SC-01 · f38：`branch_gap_audit` 仍把「V1 spec 冻结」记为待裁
- stale：`.trae/specs/s5-finalization/ledger/branch_gap_audit.md:68`（表内第 19 行）「**V1 spec 冻结待人类**」。
- 较新事实：**V1 = 已批准（2026-11-03）**；本次待裁 = **V1.1**（D-01..D-15）。
- 证据：`.trae/specs/f38-cui-panguan-system/_contract.md:295-301`（`§12 V1 冻结人类裁决（2026-11-03）`）；`.trae/specs/f38-cui-panguan-system/spec.md:411-419`（`§十五 V1 冻结记录`）；`.trae/specs/f38-cui-panguan-system/note.md:134`。
- 上游 dossier 口径：`f38_v1_550k.md §0` 正确区分 V1 已批 / V1.1 待裁；`ledger/s_d1_package.md:22` 亦已登记该术语冲突。
- 判定：**stale 在支线审计表**，非上游材料。

## SC-02 · f38：四锚顶部 / README / checklist 的「V1 待人类裁决」为 P0 快照
- stale（样例）：`README.md:5,29,70,74`；`checklist.md:83,132`；`note.md:202`；`spec.md:24,349`；`07_GN004_SELFCHECK.md:304,330`；`15_GN004_READINESS.md:193`。
- 较新事实：同一批文件内已有 append 更正（`spec.md:419`「上文所有『V1 待人类裁决』为历史引文；现状 = V1 已批准」）。
- 判定：**P0 时点快照保留**；引用时必须按 `_contract §12` / `spec §十五` 读，不得据顶部行判 V1 未批。

## SC-03 · f38：550k 证据路径在 MANIFEST 中不存在（D-T5 路径漂移）
- stale：上游 `MANIFEST.json` 的 `".trae/specs/f38-cui-panguan-system/_bench/m4_550k.py + raw/m4/550k_build.json"`（按字面解析不存在）。
- 实际路径：`test_reports/investigation/cui_spec_generalization_20261102/_bench/m4_550k.py`；`test_reports/investigation/cui_spec_generalization_20261102/raw/m4/550k_build.json`（均实测存在）。
- 影响：仅证据寻址；不改变「550k 未授权 / 未执行」的事实（dossier §0 正确）。
- 本表 `DECISION_SHEET.md` F38-D6 已改用实际路径。

## SC-04 · f39：V1/V2 已由 D-PL-2 确认终态，旧 ledger 仍写 `awaiting_human`
- stale（时间点快照）：`ledger/w7_2_live_brief.md:118`；`ledger/w7_3_live_brief.md:112`；`ledger/w7_4_live_brief.md:148`；`ledger/s_d3b_w1_brief.md:39,43,67`；`ledger/s_d3_package.md:22,73,88,92,207,238`；`topology.md:238`（H7「待 V1」）。
- 较新事实：**D-PL-2（人类 2026-11-08）= f39 V1/V2 确认终态**；治理账本 `awaiting_human` → 人类确认终态（确认动作归人类，落账叶只记录）。
- 证据：`.trae/specs/f39-unified-termination/note.md:573-591`；`checklist.md:198-205`；`tasks.md:244-257`；`ledger/authorization.md` V2-1/V2-2 段。
- 上游 dossier 口径：`f39.md §0/§3.1` 正确；`note.md:611` 已有事实校正。
- 判定：**旧 ledger 为测量时点快照**；不得据此把 V1/V2 重新列为待裁。

## SC-05 · f39：MANIFEST 证据路径是「合并伪路径」
- stale：`"opencode/packages/opencode/src/session/run-state.ts + session/session.ts"` 不是单一可寻址路径。
- 实际：`opencode/packages/opencode/src/session/run-state.ts` 与 `opencode/packages/opencode/src/session/session.ts` **两者均存在**。
- 判定：**拆分为两条即可**；不影响签发事实。

## SC-06 · URSL：四锚顶部仍写「V-URSL-1 待呈递 / H-1~H-6 待裁 / P1–P5 未开工」
- stale（P0 快照）：`spec.md:8,613`；`topology.md:5,591`；`tasks.md:6,279`；`checklist.md:182,247,257`；`topology.md:577`（V-URSL-1 未批）。
- 较新事实（append-only）：**V-URSL-1 = 已获人类批准（2026-11-04）**；**V-URSL-3 = 已裁 C 混合（2026-11-05）**；**H-1~H-6 = 采用**；P1/P2a/P2b/P2c/P3.2/P4.1 = **执行态完成、未闭合**；P5 仍未开工。
- 证据：`.trae/specs/ursl-undo-semantics/note.md:338-354,625-629,847,882,914`；`spec.md:900-903,976`；`ledger/s_d2b_w0_brief.md:33-36,59`；`ledger/s_d2_package.md:51,89`。
- 上游 dossier 口径：`ursl.md §0` 正确；`ledger/s_d2b_w0_brief.md` 已把 C-01~C-04 归一。
- 判定：**stale 在四锚顶部**；本表 URSL 项按「已裁不重开」编写。

## SC-07 · URSL：MANIFEST 证据路径含 glob 与目录
- stale：`".trae/specs/ursl-undo-semantics/contract/*.schema.json"`、`".../contract/fixtures/**"` 为模式而非单文件。
- 实际：`contract/` 下 schema 10 件 + fixtures 目录（均存在）；`contract/validate_contracts.py` 存在。
- 判定：**模式可展开**；`verify.py` 按 glob 校验。

## SC-08 · f36：`branch_gap_audit` / 批次 brief 的 W6 状态滞后
- stale：`.trae/specs/s5-finalization/ledger/branch_gap_audit.md:39,204`「f36 W6 必须等依赖 / 等协同窗口」；`.trae/specs/f36-kernel-independence/ledger/w4p3_w6_live_brief.md:143`「破坏性 R 轮（R1~R8）未执行」。
- 较新事实：**W6 R1–R8 已于 2026-11-08 在人类 D-PL-4 受控窗口授权下执行**（R1/R2/R3/R4/R5b/R6/R7c/R8 = PASS；R5a = UNDECIDABLE）；**仍不因执行而闭合**。
- 证据：`.trae/specs/f36-kernel-independence/note.md:401`；`ledger/w6_r_live_brief.md:4,56,146,153`；`test_reports/f36/w6_r/R_SUMMARY.json`。
- 判定：`w4p3` 行是**该批次时点**（正确）；`branch_gap_audit` 行已滞后。上游 dossier 口径正确。

## SC-09 · f36：MANIFEST 证据路径使用区间写法
- stale：`"test_reports/f36/w6_r/R0_baseline.json..R8_restore.json"` 不是单一可寻址路径。
- 实际：`R0_baseline.json`、`R1_canonical.json`、`R2_fallback_consumer.json`、`R3_fallback4098.json`、`R4_stale_reclaim.json`、`R5_ours_unhealthy.json`、`R5b_ours_unhealthy_startup.json`、`R6_adopt_fallback.json`、`R7_second_guard_kernel.json`、`R8_restore.json` + `R_SUMMARY.json`（均存在）。
- 判定：**区间可展开**；不影响证据有效性。

## SC-10 · 附：current-note「治理服务不可达」已不成立（可达性变化，非治理状态变化）
- stale：`current-note.md:60`（2026-11-11）「治理服务不可达，V2 落盘暂不能执行」。
- 本次实测：`governance_query` 5/5 返回 `ok=true`（**可达**）；五件状态仍 `awaiting_human`（**未变**）。
- 判定：**可达性状态变化**，须在 `v2_state/REPORT.md` 报告；**不得**据此推断已批准或已落盘。

---

## 校正后仍成立的「未裁 / 未闭合」清单（不因本表而改变）

| 支线 | 仍待裁 | 仍禁止执行 |
|---|---|---|
| f36 | D1–D8 | 共享核停机窗口、R-B04、RED 重做 |
| f29 | D1–D12 | WP8 live / WP7 / WP9 live、写 cherry 主进程 |
| f38 | V1.1 D-01–D-15 | 550k、external oracle live、RTO/SA live |
| f39 | D1–D5 | WP3/WP4/WP5 写 cherry / f34 交错段 |
| URSL | D1–D4 | public PATCH、P2c/P5 live、桥端点变更 |
