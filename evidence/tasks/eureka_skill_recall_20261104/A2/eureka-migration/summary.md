# eureka-migration 召回测试 summary

## 用例
- 31 例 = 16 trigger + 15 not。
- 领域：全 13 类 / trigger 7 类；长度桶：trigger short 4 / medium 10 / long 2；not short 10 / medium 4 / long 1（short<=20 / medium 21-80 / long>=81）。
- 用例文件：`cases.json` / `cases.md`。
- 说明：not 含“迁成 .opencode 适配副本”边界负例（n12）——该目标属上游 trae-to-opencode-migration 域，本 skill 只迁往 `.eureka`；已按 SKILL.md 正文边界判定并在 cases.md 留理由。

## GN-004 聚集性专项审查
- task_id：`ses_e4db29ed3ffeDrTwP2TbGHnhpx`
- 结论：1 轮审查，**SOFT（警示放行，无 HARD）**。
- 记录：`gn004_cluster.md`。

## 基线评测（原 description）
- trigger **14/16**（t12 增量同步、t13 rules 只读对照未触发）、not **15/15**。
- 判定：**描述缺口**（未写“按分项增量同步（差异对照/最小改动）”，未写“rules 只做只读对照”）；另对 t13 用例补“目标 .eureka 侧”锚点（用例缺陷修正）。

## 候选与写回
- 候选 v1（第 1 轮）：补入“按分项增量同步（差异对照、最小改动）”与“rules 只做只读对照，不改正本”。
- 候选 v1 结果：**16/16 + 15/15**（`cand_v1_results.json`）。
- 写回：仅替换 `.eureka/skills/eureka-migration/SKILL.md` frontmatter `description:` 一行；body_sha256 断言不变。

## 最终
- 终跑：trigger **16/16**、not **15/15**、failed `[]`（`final_results.json`）。
- 改前 desc_sha256：`e33a9f68c22fa425bd283c82a841c1c58440407e57c018e2f9d116191ba6c1be`
- 改后 desc_sha256：`343ac736efb11cd705e03e86cc9497271e19a27eba064c929655dce07254c4d4`
- body_sha256：`e34bd6dcf09b476905a195a5f00407e61ab4d7f8e1c851c56687c0aaaed5a1d4`（未变）
- desc_len：210 → 252。

## 证据
`test_reports/eureka_skill_recall_20261104/A2/eureka-migration/`（cases / gn004_cluster / baseline_* / cand_v1* / final_* / adapter_*）。

## 残余与风险
- GN-004 SOFT 未处理：长桶 t02/t16 同为六类全流程；t05/t15 同用 agents+config 分项；缺“同词异义”与“禁区拒绝”场景；n11 破坏性操作类别标注粒度。
- 用户备注要求覆盖“迁移 skill 目录/规则到 opencode 适配副本”：本叶按正文边界将其作为 **not（n12）**，理由为目标 `.opencode` 适配副本属上游 skill 域；若组级要求判 trigger，需组级授权并改写正文边界（未自行扩大边界）。
- 评测器名称泄漏与单 skill 独立判定口径的固有风险。
