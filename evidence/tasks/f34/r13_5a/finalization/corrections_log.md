# R13.5a finalize 修正记录（最小编辑 / 旧文保真）

> 2026-11-13 · 只改文档与汇总口径，**不改 raw、不改 R13.5 原报告、不改结论、不为变绿而放宽**。
> 每条均给出「改前原文（逐字）」与「改后」，供回溯。

## F1 · `hypotheses.json` — `unattributed_ms.value: 0.0`

**改前（逐字）：**

```json
 "unattributed_ms": {
  "value": 0.0,
  "basis": "per-sample 8-component reconstruction max abs err 1.0ms (both arms); the 30ms gate is not triggered",
  "caveat": "post_idle_confirm internal mechanism is UNDECIDABLE (location high, mechanism not opened)"
 }
```

**问题：** 与 GN-004 MF6 冲突。8 段和恒等于 `emitted − t_decide`，`recon_abs_err ≡ |emitted − t_frame_emit|`；写 `0.0` 等于把恒等式当因果闭合，而 30ms 门结构性不可触发。`decision.md §6` 与 `report.md §5` 均已更正，唯独本字段未同步。

**改后：** `value: null` + `missing_reason` + `timestamp_partition` + `causal_residual`（= preflight 子腿 59ms 窗口 + post_idle_confirm 机制 → `UNDECIDABLE`）+ `correction_ref` + `superseded_text_verbatim`（上方原文逐字保留）。

**结论影响：** 无（向已成立的 MF6 口径对齐）。

---

## F2 · `contract.md:16` — 预注册旧判据未就地作废

**改前（逐字）：**

```
5. 仍 >30ms 未归属 → `UNDECIDABLE`，不得进 R14。
```

**问题：** 预注册原文必须保留（纪律），但同文件 §5 已宣告该门不可用；缺就地标注会让只读 §1 的人误用。

**改后：**

```
5. 仍 >30ms 未归属 → `UNDECIDABLE`，不得进 R14。（**已作废**：见 §5「原判据不可用」——8 段和是恒等式，该门结构性不可触发；因果残差口径以 §5 为准）
```

**结论影响：** 无。

---

## F3 · `task_ledger.md` — GN-004 行与事实矛盾

**改前（逐字）：**

```
| R13.5a-gn004 | — | `GN-004`（治理面，经 governance_submit） | 独立复核结论 | 见 `summary/gn004.json` | ... | 待回填 |
...
- 唯一的外部独立主体 = **GN-004 治理复核**（经 `governance_submit`，由治理层调度；其 sessionID 回填到 `summary/gn004.json`，不在此伪造）。
```

**问题：** `summary/gn004.json` 明写 channel = task 工具 `subagent_type=GN-004`、`governance_submit unreachable`、verdict = CAUTION-PASS、`task_id = ses_e2aeb4cb2ffeIRqsVDcofUAYn4`。台账却写「经 governance_submit」「待回填」，属事实错标。

**改后：** 行内补真实 `task_id`；channel 更正为 task 工具（governance_submit 不可达）；状态 `待回填` → `已完成（CAUTION-PASS）`；§2 同步更正；追加 finalize 台账（含独立叶 `ses_e2acd344effefjVdQpNo6G7Fpi`）。

**结论影响：** 无（台账事实对齐）。

---

## F4 · `report.md:80` — key 扫描计数

**改前（逐字）：** `（`summary/key_scan.txt`：44 文件 0 命中）`
**改后：** `（`summary/key_scan.txt`：45 文件 0 命中；finalize 独立复扫亦 0 命中）`
**依据：** `summary/key_scan.txt` 第 3 行 `n_files=45`。

---

## F5 · `decision.md §10` — 交付物路径

**改前（逐字）：** `` `report/report.html|md`、`report/R13_5_R13_5a_MERGED.md|html`；R13.5 原报告保留。``
**问题：** `report/report.md` 不存在（report.md 在 `r13_5a/` 根级）。
**改后：** `` `report.md`（根级）、`report/report.html`、`report/R13_5_R13_5a_MERGED.md|html`、`finalization/R13_5_R13_5a_FINAL.md|html`；R13.5 原报告保留。``

---

## F6 · `instrumentation.md` — 乱码文件名

**改前（逐字）：** `` | `preflight_sublег`→`preflight_sublegs.py` | ... ``
**改后：** `` | `preflight_sublegs.py` | ... ``
**说明：** 原串含西里尔字符（`ег`），属编码残留，非产品缺陷。

---

## F7 · `report/R13_5_R13_5a_MERGED.html` — Markdown 泄漏

**改前（逐字，4 处）：** `F701 **PASS**` / `**`A_main_kernel` 是 `A_main` 的子区间**` / `**帧构建+发射仅 1ms**` / `是**指标口径需要更正 + ...**。` / `**先插桩机制**`
**改后：** 全部改为 `<b>` / `<code>` HTML 标签（5 处，含第 133 行一处）。
**说明：** 仅渲染修复，不改文字与数字。

---

## F13 · `.trae/specs/f34-subagent-hang-guard/checklist.md` — 破损路径（append 时发现）

**改前（逐字，原文件已断行）：**

```
- **清理（R13）**：dev-51 精确 PID 清场，
13/cleanup.json verdict=PASS；5224/9384/23384 FREE；...
```

**问题：** 反引号路径被断行切断（应为 `r13/cleanup.json`），锚点内路径不可直接使用。属既有文档损坏，非本轮新引入。

**改后：** `` `r13/cleanup.json` verdict=PASS ``（单行完整路径）。

**结论影响：** 无（路径修复）。

---

## F14 · `summary/summary.json` — canonical 早于生成器（MF10 未落到产物）

**改前（事实）**：`definition_mismatch_proof.amk_driver_population_p50_ms = null`；canonical mtime `21:43:24`，而 `build_summary.py` mtime `21:43:33`（MF10 之后）。
**改后**：用 F40 复跑产物覆盖（该字段 = `6.7`，取自 `pairing_audit.amk_own_population`）。逐键比对：**仅此一字段不同**；sha256 `18A8D399…2DF190` → `787F682B…B9281`；旧文件在临时备份与 `summary/entry_result.json` 历史中可回溯。
**结论影响**：无（该字段未被报告引用；修后与 GN-004 MF10 声明一致）。

---

## F15 · `finalization/independent_check.md:26` — 扫描器自匹配（假阳性）

**改前（原意，非逐字复写）**：该行在列举扫描模式时，把 env-assign 正则前缀**原样**写进了散文（`DEEPSEEK_API_KEY` 紧接等号，其后跟模式串），因此被扫描器当成真实赋值形态命中。为免再次触发自匹配，此处不复写该触发串；原文见 `independent_check.md` 同轮改动前的版本（临时备份/历史可回溯）。
**问题**：该行把 env-assign 正则前缀当散文写出；R1 复跑的全量扫描（82 文件）命中该行（kind=deepseek_env_assign, len=25），**非密钥**。同时暴露首轮复扫（51 文件 / 0 命中）与独立叶写文件**并发**、分母不完整。
**改后**：改为「`DEEPSEEK_API_KEY` 赋值形 / generic `api_key` 赋值形」，并加一句说明；复扫 **0 命中 / NO_SECRET_PATTERN_HIT**。
**结论影响**：无（首轮「45 文件 0 命中」保留为历史结论，但明确标注分母不完整，不得当全量绿证）。

---

## 未修正（有意）

| 项 | 原因 |
|---|---|
| `raw/**` 任何文件（含 `final_ledger_b_new.json` 大小写重复键 R-3） | 原始证据不可改写；在残余中登记 |
| `summary/summary.json` / `summary/gn004.json` | 内容已正确（MF6 口径在 `unattributed_ms.gate_note`），无需改 |
| `redfirst/redfirst.json`（`generated_at: null`） | 生成物字段，不伪造时间；登记 R-2 |
| F40 PASS 证据（早于 MF9 脚本改动） | **已收口**：R-1 复跑轮经适配器重跑（`f40/r13_5a_entry_rerun_r1/`，PASS 1/1、7/7 步、产物在案）；旧证据保留。详见 `FINALIZATION_RECORD.md §5` |
| R13.5 原报告 | 明令不改 |
