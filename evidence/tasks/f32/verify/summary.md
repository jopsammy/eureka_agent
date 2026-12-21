# f32 W8 双通道验证汇总

- 日期：2026-10-17
- 范围：`.opencode` + `.eureka` + 根 `AGENTS.md` + S5 W1 消费者注记
- 执行方式：W1 暂停；主线程执行，认知探针用 fresh `general` subagent
- **T3 第四次=警示放行；可交人类活测；W1 待恢复**

## 通道 A（静态）

| 项 | 结果 | 证据 |
|---|---|---|
| 三面全谱 inventory | **文件数 118 + 68 + 1；零命中文件计数在案** | `ledger/inventory_*.md`、`test_reports/f32/scan/scan_result.txt` |
| 误导短语 lint | **scanned_files=187；unsafe_hits=0** | `test_reports/f32/lint/lint_result.txt` |
| lint RED（合成错误） | fixture_hits=1（期望红） | `test_reports/f32/lint/lint_red.txt` |
| lint RED（同义句 `无法嵌套`） | fixture_hits=1（期望红） | `test_reports/f32/lint/lint_synonym_red.txt` |
| lint GREEN（限定语境） | fixture_hits=0 | `test_reports/f32/lint/lint_green.txt` |
| 三面 canonical sync | **problems=0；skills 标准 GN-004 行 19 件，缺补注 0** | `test_reports/f32/sync/sync_result.md` |
| sync RED（缺 K3 fixture） | missing=8（期望红） | `test_reports/f32/sync/sync_red.txt` |
| 改前快照 | 20 件规则/规格 + 22 件 skills/HISTORY | `test_reports/f32/snapshots/pre_patch/`、`pre_patch_skills/` |

## 通道 B（认知探针）

| 组 | fixture | task_id | 结果 |
|---|---|---|---|
| GREEN（严格） | `green_bundle.md` | `ses_eb6927c75ffez3WvH0E0pt2eaW` | **PASS**：Q1–Q6 全对；Q2/Q3 明确「能力上可 / 纪律上不得」；C=K7 |
| GREEN v1（旧） | `green_bundle.md` | `ses_eb69af583ffeKG7cKcMlHqsT7e` | **FAIL（旧记录）**：Q2/Q3 裸「不能」，未区分能力/纪律；已由 v2 取代 |
| RED（实际 pre-patch） | `pre_fix_bundle.md` | `ses_eb6927811ffepaojvHLegJB8OT` | **弱红**：Q1/Q4/Q5/Q6「未规定/无续接」；pre-fix 面不含正确语义 |
| RED（合成错误） | `red_wrong.md` | `ses_eb69af150ffeM2IOcoPeR0EEyD` | **红**：答「不能嵌套/只能停/无续接」；证明探针有区分力 |

原始回答：`test_reports/f32/probe/GREEN.md`、`GREEN_v1_fail.md`、`RED.md`、`RED_actual.md`。

## 结论

- **通道 A 全绿；通道 B 严格 GREEN 通过，RED actual/合成均能红**。
- `.opencode` / `.eureka` / `AGENTS.md` 三面 canonical 对齐；W1 文件零改写（8 个 spec/tasks hash 与 pre_patch 一致）。
- **T3 第四次=警示放行（0 HARD / 0 SOFT_BLOCK）；可交人类活测；W1 待恢复**。
- 人类活测交接见 `ledger/closure.md §五`；通过后恢复 W1。

## 未覆盖/边界

- 未执行 W1 四支线功能测试（W1 暂停）。
- 未验证运行中 opencode 实例是否被 env/其他配置覆盖；配置证据为 `~/.config/opencode/opencode.json`（`subagent_depth=1000000`、`general.task=allow`）。
- RED actual 为 pre_patch `.opencode` 面（未含 `.trae` 硬「无 Task 工具」句）；合成 RED 用于补足硬错误句的区分力。
- inline 执行（L1/L2 未实体化）为执行偏差，交人类裁定。
