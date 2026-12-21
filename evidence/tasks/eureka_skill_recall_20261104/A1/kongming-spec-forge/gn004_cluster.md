# GN-004 聚集性专项审查记录 — kongming-spec-forge

> 对象：`test_reports/eureka_skill_recall_20261104/A1/kongming-spec-forge/cases.json`（31 = 16 trigger + 15 not）
> 规格：`_shared/SPEC.md` §5（构造完用例 + 分布矩阵后、基线评测前，由叶独立 task 拉起 GN-004；有 HARD → 修用例并完整重审至无 HARD）。

## 审查轮次与 task_id

| 轮次 | GN-004 task_id | HARD | SOFT | 结论 | 处置 |
|---|---|---:|---:|---|---|
| 第 1 轮 | `ses_e4dc35278ffeAwlouspZ7gnRJl` | 3 | 7 | 有 HARD 需返修 | 修用例（词法陷阱/去模板/补 other-skill 负例） |
| 第 2 轮（完整重审） | `ses_e4dbdf5c4ffe29G4MYgCwvHapz` | 1 | 7 | 有 HARD 需返修 | 重写 t16 去骨架 + 多条 SOFT |
| 第 3 轮（完整重审） | `ses_e4db881c0ffem5Sq9jTgVXVLCO` | 0 | 8 | **警示放行（无 HARD）** | SOFT 记录后放行；进入基线评测 |

## 第 1 轮 HARD（已修）
1. 词法/长度可判：trigger 大量直写「规划/设计/编排」；not 侧缺关键词陷阱；长度与 expected 强相关。
2. 同模板换词：t04/t13、t05/t15、t03/t16 三对句式槽位复用。
3. not 侧 0 条「其他 skill 更典型场景」（SPEC §1 硬要求）。

## 第 2 轮残留 HARD（已修）
- t03/t16 仍共享「三实体 + 共用同一资源 A/B + 谁先/冲突」骨架 → 第 3 轮前重写 t16 为「单台测试机 + 流水线时间窗重叠 → 错峰/排队/失败重跑」。

## 第 3 轮 SOFT（记录后放行）
1. not 缺最易混淆兄弟 skill S3-topology-based-module-splitting 负例（边界模糊，判 SOFT）。
2. 跨来源正例全为「冲突型」，缺「无冲突但需对齐」正例。
3. 描述明列的 L0 排除项中「紧急止血单动作 / 简单计算 / 独立校对 / 字段提取」缺独立 not 例。
4. t16 现依赖间接推断（description 无「共享装置/时间窗」词）。
5. n13 判 not 支撑偏弱（贴近「设计规范」触发词，依赖单文件单闭合 + G2 归属）。
6. short 桶偏 not（7/9），短 trigger 反证偏薄。
7. 领域标签过碎（26 域 / 31 例，21 个单例）。
8. t01/t11、t12/n14 语域相邻（有判据支持，不判同模板）。

## 结论
第 3 轮 **HARD=0 / SOFT=8，警示放行**。允许进入基线评测（基线见 summary.md）。
