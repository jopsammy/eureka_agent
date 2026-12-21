# S5-multi-evidence-closure 召回测试 summary

## 用例
- 31 例 = 16 trigger + 15 not。
- 领域：全 16 类 / trigger 8 类（delivery4 / frontend4 / governance3 / docs1 / planning1 / qa1 / testing1 / control1）。
- 长度桶：trigger short 4 / medium 10 / long 2；not short 10 / medium 4 / long 1（short<=20 / medium 21-80 / long>=81）。
- 用例文件：`cases.json` / `cases.md`。

## GN-004 聚集性专项审查
- task_id：`ses_e4dbcd155ffeGHiPJ89QFDim9Q`
- 结论：3 轮审查（HARD → HARD → **SOFT，无 HARD**，可直接评测）。
- 记录：`gn004_cluster.md`。

## 基线评测（原 description）
- trigger **16/16**、not **10/15**；失败 n01/n02/n08/n09/n10（故障注入/对抗验证/技术债/模块拆分/迁移被误触发）。
- 判定：**描述边界过宽**（泛化“制定规划”、未排除故障注入/对抗验证/技术债/模块拆分/迁移），非用例错标为主；另将 t04 任务化（用例缺陷修正）。

## 候选与写回
- 候选 v1（≤6 轮内第 1 轮）：收窄为“交付/闭合/防假闭合 + 证据源布局 + 前端三重闸门”，显式排除纯代码修改/单次测试执行/故障注入/对抗验证/技术债扫描/模块拆分/形态迁移。
- 候选 v1 结果：**16/16 + 15/15**（`cand_v1_results.json`）。
- 写回：仅替换 `.eureka/skills/S5-multi-evidence-closure/SKILL.md` frontmatter `description:` 一行；body_sha256 断言不变。

## 最终
- 终跑：trigger **16/16**、not **15/15**、failed `[]`（`final_results.json`）。
- 改前 desc_sha256：`be91b8893b873d8e77324a3a397a87307276c1e91de1280d09b9f20f3a271d71`
- 改后 desc_sha256：`7d6e47268400204a8396eeebe76852319a24d9f40d9f1e12fa40a2d5cffb3b39`
- body_sha256：`fe232ce5d408fbfb811e82ecc4b0798629f01f2cfebad7c982bce330c145fe1f`（未变）
- desc_len：354 → 315。

## 证据
`test_reports/eureka_skill_recall_20261104/A2/S5-multi-evidence-closure/`（cases / gn004_cluster / baseline_* / cand_v1* / final_* / adapter_*）。

## 残余与风险
- GN-004 SOFT 未处理：n04 改 CI lint 后“闸门”token 失去 not 配对；t10/t12 共享“只跑了单测”前提；前端测试链占比偏高；四槽位/不适用登记未单列；t15 为唯一原词直判 trigger。
- 描述较长（315 字），仍含部分原词；但 not 侧已注入同词异义负例，评测已不可仅靠 token 判定。
- 评测器名称泄漏与单 skill 独立判定口径的固有风险。
