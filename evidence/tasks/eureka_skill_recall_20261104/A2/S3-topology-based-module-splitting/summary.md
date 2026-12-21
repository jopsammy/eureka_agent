# S3-topology-based-module-splitting 召回测试 summary

## 用例
- 31 例 = 16 trigger + 15 not。
- 领域：全 13 类 / trigger 6 类；长度桶：全 short/medium/long 齐，trigger short 2 / medium 12 / long 2（short<=20 / medium 21-80 / long>=81）。
- 用例文件：`cases.json` / `cases.md`。

## GN-004 聚集性专项审查
- task_id：`ses_e4dc2101effeRsxt1uOTVmhVUd`
- 结论：3 轮审查（HARD → HARD → **SOFT，无 HARD**，准予评测）。
- 记录：`gn004_cluster.md`。

## 基线评测（当前 description）
- 轮次 v1：trigger **14/16**（t03/t16 未触发）、not **15/15**。
- 判定：两条失败属**用例缺陷**（t03/t16 缺“方案+契约已具备”前置；GN-004 SOFT S-2/S-5 已预警），按 SPEC §2 修正用例并留痕；非描述缺陷。
- 修正后 v2：trigger **16/16**、not **15/15**（`baseline_results.json`；v1 保留 `baseline_results_v1.json`）。
- 是否改 description：**否**（基线全过后无需改）。

## 最终
- 终跑：trigger **16/16**、not **15/15**、failed `[]`（`final_results.json`，与 v2 同一轮）。
- 改前/改后 desc_sha256：`54bd0c81d3697120afbb65f0e4c0d580a7bb2d999b12ed253fed22ee3a321965`（未变）
- body_sha256：`671f9a6193ece40bd3dc9dba3cccf014e9353429a3e7ab7a5e478c3038fc6d2c`（未变）
- desc_len：229。

## 证据
`test_reports/eureka_skill_recall_20261104/A2/S3-topology-based-module-splitting/`（cases / gn004_cluster / baseline_* / final_* / adapter_*）。

## 残余与风险
- GN-004 SOFT 未处理：t10 仍含 DAG 一词（已按实体更正记录）；trigger 领域数恰好 6；部分 trigger 与 description 首句字面重合；t16 现为补前置后的组织开发诉求（非纯语义探针）。
- 评测器同时喂 skill 名称 + description，存在名称字面泄漏（评测器层固有，非本叶可改）。
- 单 skill 独立判定口径；未引入竞争 skill 做歧义对照。
