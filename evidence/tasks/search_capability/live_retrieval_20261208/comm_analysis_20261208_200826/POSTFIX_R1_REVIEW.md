# §10.3 R1 修复 + R2 澄清 · 独立核对（comm_analysis_20261208_200826）

> **性质**：只读复核（不改代码、不改 §一–§10.2 原文，仅追加 §10.3）。**不自闭合**。
> **源证据**：`r1_fix_20261208/`（A 线 README + red_first.log + red_first_probe.py）；`verify_r1_20261208_195436/`（V5 独立复核：probe_output_utf8.log / pytest_*.log / red_probe_independent.log）；变更档 `20261208_模块i_文件发现WPD_WFTS.md` §「R1 同族残余」（:399-426）。
> **本复核**：直读原始 probe 输出与 pytest 汇总行重算关键字段，非只看转述。

## 1. R1 根因与修复（变更档 :399-421 + A 线 README :3-21）

- **根因**：`_apply_claim(path_complete=True, has_more=True, has_witness=True)` 旧实现 → `scan_incomplete=false` / `next_action=trust` / `message="找到匹配（扫描完整）。"`。`scan_incomplete` 未并入 `has_more/truncated` → fresh manifest 分页被误当「完整」并劝 trust（分支不一致）。
- **修复**：`scan_incomplete = (not path_complete) or (not content_complete) or bool(has_more) or bool(truncated) or state==INCOMPLETE`；`FOUND && scan_incomplete` → `continue`（有 has_more/resume）否则 `narrow`（**只要 has_more/truncated 绝不 trust**）；`ABSENT complete` → trust；`INCOMPLETE` → continue/narrow。`_claim_message` 增 `truncated` 参数区分「分页/截断」vs「扫描不完整」vs「完整无匹配」。

## 2. V5 独立 probe 实测（probe_output_utf8.log，逐 tag）

| tag | state | scan_incomplete | next_action | 判定 |
|---|---|---|---|---|
| 1a paged(has_more+truncated) | FOUND | **true** | **continue** | ✓ 不再 trust |
| 1b truncated_no_more | FOUND | true | **narrow** | ✓ |
| 1c FOUND_partial_no_more | FOUND | true | narrow | ✓ |
| 1d ABSENT_complete | ABSENT | **false** | **trust** | ✓ 合法 |
| 1e INCOMPLETE_zero | INCOMPLETE | true | narrow | ✓ +message |
| 2a _run_glob fresh manifest page1 | FOUND | true | continue | ✓ |
| 2b charclass `[!A]` page1 | FOUND | true | continue | ✓ |
| 2c charclass `[AR]` page1 | FOUND | true | continue | ✓ |

→ fresh manifest + pagination 分支「FOUND 却 trust」已消除。

## 3. 数字（V5 独立复核，直读 pytest 汇总行）

- 新测试 `test_search_claim_completeness.py`：**9 passed**（`pytest_completeness.log`）。
- V5 搜索集：**170 passed in 17.74s**（`pytest_search_set.log`）〔A 线 README 记其自跑 162；V5 取更广集=170〕。
- 全量 session（wall270）：**1214 passed, 1 skipped in 219.43s**（`pytest_session_full_wall270.log`）。
- **方法学前提**：`pytest_session_full.log` / `full2.log` 仅 452B、止于 29%、无 summary 行 → 默认 **120s 整轮墙**下中断（疑 exit 98）；**须 `EUREKA_TEST_WHOLE_WALL_S=270`** 才能跑完 1214（属方法学前提，非产品失败）。
- 红先证（`red_probe_independent.log`）：注入 legacy `_apply_claim` 后 `paged` 与 `truncated_no_more` 两例 **RED**（next_action=trust/scan_incomplete=false/「扫描完整」），其余 3 例 GREEN → 证明判据非恒真、可红。

## 4. R2 澄清（grep regex 语义）

- `grep {会议,纪要}` 是 **Python regex** 语义：`{` 为字面/非法量词 → 当 pattern 使用即 0 命中 → `ABSENT/trust`（`5a`）——**语义正确，不是假 ABSENT**。
- `a{2,3}` 为合法量词，未被误判为不支持：`5b` 走正常完整搜索 → ABSENT（无匹配）而非 error。✓
- 修复仅**在 grep 工具描述加一行提示**（`NOTE (regex, not glob) … for alternatives use (a|b)`），**不改行为**。

## 5. 残余（如实）

- 共享栈仍是 **R1 前代码**（代码修复后**未擅自重启**共享核/桥，需跨线协调后重启方可生效于运行栈）。
- `list/summary` 的 manifest 快路无显式 `has_more`（本轮按 `_apply_claim` 统一，需保证调用前字段就位）。
- 变更档 `related_files` 已补（含 `test_search_claim_completeness.py`，本复核读 :5-12 确认）。
- `public/` 零改动仅能靠写面交叉印证（无 git 基线可 diff）。

## 6. 复算
```
python -c 读 verify_r1_20261208_195436/probe_output_utf8.log（BOM-aware）
python -c 读 pytest_search_set.log / pytest_session_full_wall270.log 汇总行
```
