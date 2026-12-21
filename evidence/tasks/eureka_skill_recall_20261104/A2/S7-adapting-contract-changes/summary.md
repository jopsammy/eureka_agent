# S7-adapting-contract-changes 召回测试 summary

## 用例
- 31 例 = 16 trigger + 15 not。
- 领域：全 13 类 / trigger 6 类；长度桶：trigger short 3 / medium 11 / long 2；not short 13 / medium 1 / long 1（short<=20 / medium 21-80 / long>=81）。
- 用例文件：`cases.json` / `cases.md`。

## GN-004 聚集性专项审查
- task_id：`ses_e4db679c2ffe3ThSdCisBvDcuf`
- 结论：1 轮审查，**SOFT（警示放行，无 HARD）**。
- 记录：`gn004_cluster.md`。

## 基线评测（当前 description）
- 轮次 v1：trigger **16/16**、not **14/15**；失败 n06（“把 .trae 迁移到 .opencode”被 2/5 误判为契约变更）。
- 判定：**用例缺陷**（n06 未说明“纯目录搬运、不涉接口/schema”），按 SPEC §2 修正并留痕。
- 修正后 v2：trigger **16/16**、not **15/15**（`baseline_results.json`）。
- 是否改 description：**否**（修正用例后全过）。

## 最终
- 终跑：trigger **16/16**、not **15/15**、failed `[]`（`final_results.json`，与 v2 同一轮）。
- 改前/改后 desc_sha256：`91dadd479f3a67e801df9a8a324f9a447558fa18e51cf716578e7668fb82453c`（未变）
- body_sha256：`ee027af0ec0c212e927c4efa713f6b820ff499a8113ecc85dc23af259f93ebcc`（未变）
- desc_len：165。

## 证据
`test_reports/eureka_skill_recall_20261104/A2/S7-adapting-contract-changes/`（cases / gn004_cluster / baseline_* / final_* / adapter_*）。

## 残余与风险
- GN-004 SOFT：短 trigger 句法略同骨架；约 6/16 trigger 与 description 近逐字回声（判别力偏虚高）；not 含词负例偏少；53–80 长度段空档、极端长度仅边缘代表；t05/t12 前提略含糊；n15 category 与 domain 同名。
- 评测器名称泄漏与单 skill 独立判定口径的固有风险。
- 未校验与 G1（首轮冻结）/ S3/S5 的跨 skill 竞争歧义。
