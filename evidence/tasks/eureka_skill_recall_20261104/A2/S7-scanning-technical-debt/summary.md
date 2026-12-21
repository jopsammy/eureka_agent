# S7-scanning-technical-debt 召回测试 summary

## 用例
- 31 例 = 16 trigger + 15 not。
- 领域：全 13 类 / trigger 10 类；长度桶：trigger short 5 / medium 9 / long 2；not short 11 / medium 3 / long 1（short<=20 / medium 21-80 / long>=81）。
- 用例文件：`cases.json` / `cases.md`。

## GN-004 聚集性专项审查
- task_id：`ses_e4db48550ffe7ZDUyqCJEwUVn0`
- 结论：2 轮审查（HARD → **SOFT，无 HARD**，准予评测）。
- 记录：`gn004_cluster.md`。

## 基线评测（原 description）
- trigger **16/16**、not **14/15**；失败 n05（“帮我布置多证据源做闭合判定…”因描述“交付前健康检查/统一体检”过宽而误触发 2/5）。
- 判定：**描述边界过宽**（未限定“技术债体检”，与多证据闭合/交付签收重叠）；另对 t11/t16 用例措辞做小幅修正（债务信号/维护担忧锚定）。

## 候选与写回
- 候选 v1（第 1 轮）：收窄为“技术债体检统一入口”，显式排除多证据源闭合判定、交付签收、测试执行。
- 候选 v1 结果：**16/16 + 15/15**（`cand_v1_results.json`）。
- 写回：仅替换 `.eureka/skills/S7-scanning-technical-debt/SKILL.md` frontmatter `description:` 一行；body_sha256 断言不变。

## 最终
- 终跑：trigger **16/16**、not **15/15**、failed `[]`（`final_results.json`）。
- 改前 desc_sha256：`2d0e0f9ae941d0e959a5483cf8c21ba8714ead3bb90a2b0885a63b9508b7d72d`
- 改后 desc_sha256：`ed85e8464859791ca2ddfbff1afd642a035f4b063889e376d39c1271bf9a06a8`
- body_sha256：`5137c2f3ead4423157baa5ae633af5a68eb068119464465eef1edceedc38d053`（未变）
- desc_len：165 → 208。

## 证据
`test_reports/eureka_skill_recall_20261104/A2/S7-scanning-technical-debt/`（cases / gn004_cluster / baseline_* / cand_v1* / final_* / adapter_*）。

## 残余与风险
- GN-004 SOFT 未处理：t02/t12 交付前摸底骨架收敛；t16 无债词边界（改后锚定“越改越乱/埋雷”）；t09/t10 共享“不动文件+要证据”；伪触发负例对 description 债类词覆盖仍偏薄；t07/t04 领域标签语义松散；分级类句式 4/16。
- 评测器名称泄漏与单 skill 独立判定口径的固有风险。
