# GN-004 聚集性专项审查记录 — S0-requirement-closure-structuring

> 对象：`A1/S0-requirement-closure-structuring/cases.json`（31 = 16 trigger + 15 not）
> 规格：`_shared/SPEC.md` §5。

## 审查轮次与 task_id

| 轮次 | GN-004 task_id | HARD | SOFT | 结论 | 处置 |
|---|---|---:|---:|---|---|
| 第 1 轮 | `ses_e4da3d2cbffe0c24TtheKZ423A` | 2 | 3 | 有 HARD 需返修 | 改隐式推进 trigger + 补集群升级层 |
| 第 2 轮（完整重审） | `ses_e4d9e0635ffekLUNbdFj1eEJzt` | 0 | 5 | **警示放行（无 HARD）** | 进入基线评测 |

## 第 1 轮 HARD（已修）
1. **HARD-1**：16/16 trigger 均为「模糊现状 + 先+澄清动词」的显式求助，短语级可判；题面复用 description 词汇；且未测「用户要求直接推进/排期但需求散点」的核心动机。→ 改 t04/t09/t14 为隐式推进（要求直接开工/排期/都排进迭代，缺口暗含）；t06 改入口闭合门；调整 t03/t05/t08 措辞降低术语复用。
2. **HARD-2**：集群升级层覆盖缺失（人类入口/跨簇委派/漂移/闭合门几乎 0）。→ t06 改入口闭合门、t15 改跨簇委派转述漂移；n10 改为「简报已闭合→S3 模块拆分」负例。

## 第 2 轮 SOFT（记录后放行）
1. t15 直搬「跨簇委派/漂移/未决项」jargon，词法可判风险（应保留事实差 200ms vs「尽量低」）。
2. implicit_proceed 组（t04/t09/t14）句法略近模板。
3. long trigger 仅 t03/t05，且同为「说不清/没人说得清→定下来」句式。
4. trigger 无 <20 字样本，short 桶偏 not；但有 n08/n09/n14/n15 词法陷阱缓解。
5. n05 reason 归因需修正（AGENTS.md 生成属 s0301/S3，非 G2）。

## 结论
第 2 轮 **HARD=0 / SOFT=5，警示放行**，进入基线评测。
