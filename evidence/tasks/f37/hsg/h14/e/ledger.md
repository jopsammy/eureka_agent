# H-14e · 子代理调度台账（rules-7）

| # | 描述 | `subagent_type` | `actual_agent_id`（逐字） | 来源 | 写面 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | H-14e builder：真实快照 + 样张 + 截图 + DOM 断言 | `general` | `ses_e6722807effeyx1qVu9mRXccdQ` | `task` 工具返回 `<task id=...>` | `e/**`（除 verify/checkpoint） | `e/REPORT.md` + `e/checkpoint/CP-F37-SYS.md §三` | 已完成 |
| 2 | H-14e verifier：独立重算 + DOM 探针 + 两项红先证 + CP 机器输入 | `general` | `ses_e66cc8808ffemHLQxIpyXHZgXa` | 同上 | `e/verify/**` + `e/checkpoint/**` | `e/checkpoint/{machine_inputs.json,REPORT.md}` + `e/checkpoint/CP-F37-SYS.md` | 已完成 |

## 备注

- builder → verifier **串行**（数据依赖：verifier 必须核验 builder 产物），非并行。
- verifier 未修改 builder 产物（`e/REPORT.md §七` 哈希对照相等）。
- 无失败重拉（retry_count = 0），无 `previous_id`。
- CP 判词由 lead 落（`e/checkpoint/CP-F37-SYS.md`），非子代理，避免执行者自任裁判。

## 收尾清理（lead，2026-11-02 07:20）

- verifier 的 headless Edge 把 7 个 --user-data-dir 配置文件目录遗留在了 e/verify/tmp/ 下（h14-rf-* / h14e-verify-* / h14redx-*，含 Default/ 即浏览器配置）。
- lead 已**精确删除**这 7 个配置目录（按目录名 + Default/ 存在双条件），保留 	mp/ 内 9 个证据文件（snapshot_mutated.json、legacy_probe.html、dom_independent.html、diff.txt、探索脚本）。
- 红线自查：删除仅发生在 	est_reports/f37/hsg/h14/e/verify/tmp/（本车道写面），未触碰 public/、.trae/rules/ 或他支线。
