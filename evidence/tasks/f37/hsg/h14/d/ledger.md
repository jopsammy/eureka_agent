# H-14d · 子代理调度台账（rules-7）

| # | 描述 | `subagent_type` | `actual_agent_id`（逐字） | 来源 | 写面 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | H-14d d1 独立机械与依据核验 | `general` | `ses_e6838c0c8ffeV3NEoPB5owmNkz` | `task` 工具返回 `<task id=...>` | `d/d1/**` | `d/REPORT.md §八` + `d/d1/REPORT.md` | 已完成 |
| 2 | H-14d d2 对抗红先证 + fold==replay + 抽样 | `general` | `ses_e68389e49ffevszogKN6A4i4T7` | 同上 | `d/d2/**` | `d/REPORT.md §八` + `d/d2/REPORT.md` | 已完成 |

## 备注

- 两叶**并行**、**独立实现**（未 import / 未复制 `h14/c/tools/*`，互不依赖），构成差分实现。
- 两叶均未修改 44 篇文档（mtime 保持生成时刻）；d2 仅在 `d/d2/tmp/` 制造 2 个反事实副本。
- 无失败重拉（retry_count = 0），无 `previous_id`。
- lead 在 d 之后执行了一次**确定性重生成**（外部证据漂移处置），见 `d/REPORT.md §二`；该动作由 lead 执行，非子代理。
