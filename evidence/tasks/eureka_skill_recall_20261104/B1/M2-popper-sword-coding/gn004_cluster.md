# M2-popper-sword-coding — GN-004 聚集性专项审查记录

## 用例集
- 31 例 = 16 trigger + 15 not
- 分布：all short 11 / medium 16 / long 4；trigger = short 4 / medium 9 / long 3；not = short 7 / medium 7 / long 1
- 领域键 24（GN-004 S6：部分 domain 与 category 同义，独立领域数 < 24 但仍 ≥6）
- 见 `cases.json` / `cases.md`

## GN-004 审查
- task_id: `ses_e4dbb9bdcffebT7kLm3b8BOED5`
- 结论：**警示放行（无 HARD）**
- SOFT 摘要：
  - S1 T07（mock 镜像）是 description 支撑最弱的 trigger；若基线失败应先补 description 的 mock/镜像词，不得改 not。
  - S2 T16（幂等/对账）、T14（状态机非法迁移）字面距离较远；失败时先判 description 覆盖不足。
  - S3 三组近义 trigger（T01/T02、T03/T15、T05/T09）占 6/16，独立场景约 13。
  - S4 not 侧同词汇硬负例仅覆盖「权限/超时」，缺「契约/mock/重启」近邻。
  - S5 T04/T05/T11/T15 贴近 body 原词（T11 近是 body 窗口化断言复述）。
  - S6 域标签膨胀；S7 缺「单一 bug 取证/骑缝」not、long-not 偏薄；S8 缺 red-before-green trigger。
- 依 SPEC §5：SOFT 记录后放行，进入基线评测。
- 残余风险：T07/T16/T14 的 description 覆盖可能不足（预期基线可能失败），届时按 S1/S2 优先修 description，不改用例期望。
