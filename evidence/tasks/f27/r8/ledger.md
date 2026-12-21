# f27 R8 子代理台账（rules-7 §11 / rules-0 §四-11）

> task_id 必须逐字来自 task 工具返回结果；禁止填状态描述。第二落点 = 该叶证据/结论落盘路径。

| 阶段标签 | [P]组 | subagent_type | description | 预期产物 | actual agent id (task_id) | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| R8-G | — | 主线程（非 subagent） | group lead 组级契约/harness/集成 | docs + harness + closure | —（group lead 本体） | `test_reports/f27/r8/` | harness v1 + GROUP_CONTRACT / group lead | — | 进行中 |
| R8-E1 | P1 | general | speed 独立测量 | `SPEED_R8.md` + `*.json` | `ses_e8c23f61effe6lFG85yUAGoucX` | `test_reports/f27/r8/speed/` | harness v1 / group lead | G3 自检失败 | 已完成（live 已测；T2/T3 不可判定） |
| R8-E2 | P1 | general | subtree 终止完整 | 修复 + 测试 + live JSON | `ses_e8c23d952ffewS6GAGzmBiKzbF` | `test_reports/f27/r8/e2/` | GROUP_CONTRACT §1/§2 / group lead | E2.1 复现失败→当前不可判定 | 代码+单测完成；post-fix live 待重启（续接同一 task_id） |
| R8-E3 | P1 | general | 汇报来源/解析 | 修复 + 测试 + live JSON | `ses_e8c23b86cffezWCsyj8Hcy43il` | `test_reports/f27/r8/e3/` | GROUP_CONTRACT §3 / group lead | E3.1 复现失败→当前不可判定 | 已完成（live 10/10；module12 108 + browser 97） |
| R8-E4 | P1 | general | 重激活 run 维度 | 修复 + 测试 + live JSON | `ses_e8c239875ffe0dOxSlKNAlbeeA` | `test_reports/f27/r8/e4/` | GROUP_CONTRACT §1/§2 / group lead | E4.4 复现失败→当前不可判定 | 代码+单测+reload 完成；flow live 待执行（续接同一 task_id） |
| R8-GN004 | — | GN-004 | 组内独立审查 | 审查结论 | 待回填 | `test_reports/f27/r8/` | — | — | 未开始 |
