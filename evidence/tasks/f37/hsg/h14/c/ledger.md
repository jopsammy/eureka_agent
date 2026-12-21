# H-14c · 子代理调度台账（rules-7）

> 只记录本 task（H-14c）拉起的子代理。`task_id` 由拉起方（GL-S5-W1-F37）从 `task` 工具结果逐字捕获。

| # | 描述 | `subagent_type` | `actual_agent_id`（逐字） | 来源 | 写面 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | H-14c g1 文档生成（12 篇） | `general` | `ses_e68cbc554ffeNcvhbG3Jg1XG32` | `task` 工具返回 `<task id=...>` | `documents/`(g1 12) + `c/g1/**` | `c/REPORT.md §六` + `c/g1/REPORT.md` | 已完成 |
| 2 | H-14c g2 文档生成（12 篇） | `general` | `ses_e68cbb478ffeaRBgUsUSDRH2rd` | 同上 | `documents/`(g2 12) + `c/g2/**` | `c/REPORT.md §六` + `c/g2/REPORT.md` | 已完成 |
| 3 | H-14c g3 文档生成（8 篇） | `general` | `ses_e68cba404ffexuM6rKONjKFwtZ` | 同上 | `documents/`(g3 8) + `c/g3/**` | `c/REPORT.md §六` + `c/g3/REPORT.md` | 已完成 |
| 4 | H-14c g4 文档生成（12 篇） | `general` | `ses_e68cb938affeh69pLDXBRnJf1Y` | 同上 | `documents/`(g4 12) + `c/g4/**` | `c/REPORT.md §六` + `c/g4/REPORT.md` | 已完成 |

## 备注

- 4 叶并行、写面互斥（按 H-14a 原分组 g1/g2/g3/g4 = 12/12/8/12）；g3 的 4 个空目录不生成文档。
- 每叶均产出 `gen_result.json` / `h01.json` / `h02.json` / `selfcheck.json` / `red_first.json` / `REPORT.md`。
- 叶不持有自身 `task_id`，未编造 ID；本表由 lead 回填。
- 未发生失败重拉（retry_count = 0），无 `previous_id`。
