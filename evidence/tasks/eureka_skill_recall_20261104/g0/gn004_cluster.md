# G0 用例聚集性专项审查（GN-004）

- 审查对象：`G0-zero-mask-meta-discipline-ritual` 召回用例集 31 条（16 should-trigger + 15 should-not；每例 5 次判定）。
- 审查时点：构造完 31 用例 + 分布矩阵后、评测前。
- GN-004 `task_id`：`ses_e4dc386adffe8raslVimxpBnDg`
- 结论：**警示放行（CAUTION-PASS）**；**无 HARD**；1 项 SOFT_BLOCK + 4 项 SOFT + 3 项观察。
- 依据：无 HARD 不触发「修用例并完整重审至无 HARD」；SOFT 记录后放行（并在本叶做了低风险响应式修订，见下）。

## 分布矩阵（审查时）

- 总数 31 = trigger 16 + not 15
- len_bucket：medium 17 / short 10 / long 4（审查时）
- domain：11 类（团队协作、数据分析、质量控制、运维/监控、研究、软件工程、项目管理、闲聊/查询、数学/计算、语言/文档、设计）
- 别名：t01=lelouch、t02=suzaku、t03=Zero（各 ≥1，要求各 5/5）
- category：31 个不同名称

## GN-004 判定摘要

| 编号 | 级别 | 内容 |
|---|---|---|
| SOFT-1 | SOFT_BLOCK（SB-B） | 审查时 description 无别名实体、且仅余 11 字符，别名轴被指「归因错误」；建议删别名轴或落独立 desc 变体 + 补别名负例 |
| SOFT-2 | SOFT | 词法可判性偏高：9/16 trigger 含 description 原词；15/15 not 为排除条款逐字实例；7/15 not 题面自带「不用核对/别做分析」 |
| SOFT-3 | SOFT | 同模板/嵌套：t03/t05/t09/t10/t16 同模板；t06⊂t14⊂t15；t04≈t15 |
| SOFT-4 | SOFT | 0/16 自主触发（题面直接给出元动作）；long trigger 仅 2/16 |
| SOFT-5 | SOFT | 域级样本量不足（质量控制 1、设计 1、团队协作 2；软件工程 7/31） |
| O-1 | 观察 | 长度桶阈值未定义/一致性弱 |
| O-2 | 观察 | 严格 5/5 对单次 flake 零容忍，建议记录 5 次分布 |
| O-3 | 观察 | n13 属条款外推 |

## 本叶对 SOFT 的响应（低风险修订）

- **SOFT-1 前提已消解**：本叶按 TASK A 将 description 裁剪至 1007 字符后追加别名 `lelouch/suzaku/Zero`（raw line 1022 ≤1024），别名轴获得实体依据；t01–t03 终跑均 5/5。未补别名负例（保留为残余风险）。
- **SOFT-2 部分响应**：删除 n03/n07/n10/n12 题面的显式否定语（「不用复核/别做分析/不用核对」等）；n13 替换为近邻干扰 not（单条报错日志）。
- **SOFT-3 部分响应**：t12 改写为含「可并行/分工」的真实角色规模场景（非纯换词）。
- **SOFT-4/5 未响应**：未新增「用户不提元动作」的自主触发用例；域级结论仍只报总体。列为本叶残余。

## 残余（如实登记）

- 别名负例缺失：description 含 `Zero`，理论上存在「见 Zero 就触发」的 fail-open 风险；本集 15 条 not 未覆盖含 Zero/lelouch/suzaku 的非元任务。
- 自主触发能力未测：31 例 trigger 均由题面给出触发条件或元动作。
- 域级样本量不足：只支持总体指标，不支持域级结论。

## 完整用例表

见同目录 `cases.md` / `cases.json`（31 条，字段 id/category/domain/task/expected/reason/len/len_bucket）。
