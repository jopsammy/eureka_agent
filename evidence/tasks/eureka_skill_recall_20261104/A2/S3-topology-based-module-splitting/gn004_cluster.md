# S3-topology-based-module-splitting 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=16, short=12
- 长度桶（trigger）: long=2, medium=11, short=3
- 长度桶（not）: long=1, medium=5, short=9
- 领域（全）: ai=1, algorithms=1, architecture=3, backend=7, chat=1, data=1, devops=3, docs=2, frontend=2, governance=3, maintenance=1, planning=4, refactor=2
- 领域（trigger）: architecture=2, backend=5, devops=1, frontend=2, planning=4, refactor=2
- 领域数: 全=13 trigger=6

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| t01 | trigger | core | backend | 16 | short | 方案和契约都定了，这活儿怎么分？ |
| t02 | trigger | core | planning | 90 | long | 我们三个小组下周要同时开工同一个系统，我担心他们改到同一块代码上互相覆盖，能不能先把地盘划清楚，再排一个谁先谁后的顺序，万一某组做不下去也知道退回哪里，还要说清共享的公共部分归谁？ |
| t03 | trigger | core | frontend | 33 | medium | 两个团队准备并行开发，帮我先把边界和共享面切开，别让他们互相污染。 |
| t04 | trigger | core | backend | 33 | medium | 接口契约已经冻结了，接下来按什么顺序推进最稳？哪些部分可以同时做？ |
| t05 | trigger | core | architecture | 43 | medium | 方案和契约都定了，这个单体要模块化，先别写代码，告诉我怎么切成几块、块和块的依赖方向。 |
| t06 | trigger | near_boundary | refactor | 26 | medium | 方案和契约都定了，这套代码太耦合，怎么拆开并行推进？ |
| t07 | trigger | core | devops | 44 | medium | monorepo 要拆包，包之间不能互相 import 内部实现，帮我排依赖和开发次序。 |
| t08 | trigger | core | planning | 83 | long | 方案和契约都在手上了，但一想到要几拨人一起动手就头大：谁和谁能同时干、谁必须等谁、共享的公共部分怎么切出来、某条线卡住了往哪退，最好分步骤讲清楚，我拿去过一遍再开工。 |
| t09 | trigger | near_boundary | planning | 43 | medium | 规划链还没走，方案和契约我自己整理好了，现在需要把工作拆成能并行的几组，给个依赖顺序。 |
| t10 | trigger | core | backend | 45 | medium | 方案和契约都定了，模块之间依赖顺序不清，直接开工肯定返工，先帮我排一个 DAG 和并行组。 |
| t11 | trigger | near_boundary | backend | 18 | short | 接口存根定好了，怎么分组开发不打架？ |
| t12 | trigger | core | frontend | 37 | medium | 前端要按模块拆给几个人同时做，帮我把边界、依赖和串行点定下来，别只给目录。 |
| t13 | trigger | core | architecture | 33 | medium | 微服务改造前先回答：哪些服务能并行、哪些有前置依赖、失败回退到哪。 |
| t14 | trigger | core | planning | 31 | medium | 把这三条线划成互不触碰的组，共享的部分单独拎出来，能同时开吗？ |
| t15 | trigger | near_boundary | refactor | 29 | medium | 方案和契约有了，但模块间已经出现循环依赖，拆不下去怎么办？ |
| t16 | trigger | core | backend | 16 | short | 这活儿一个人做不动了，怎么安排？ |
| n01 | not | small_edit | backend | 13 | short | 把这个函数拆成两个小函数。 |
| n02 | not | query | devops | 29 | medium | 分析一下这个 lockfile 里的依赖树有没有高危版本。 |
| n03 | not | small_edit | backend | 14 | short | 把这个 for 循环并行化。 |
| n04 | not | other_skill | architecture | 17 | short | 把这两个模块的代码合并进一个文件。 |
| n05 | not | near_boundary | governance | 19 | short | 契约还没定稿，先帮我把模块大概分一下。 |
| n06 | not | near_boundary | governance | 25 | medium | spec 四件套已经装配完了，我只需要补接口歧义。 |
| n07 | not | chat | chat | 8 | short | 今天天气怎么样？ |
| n08 | not | query | algorithms | 15 | short | 解释一下快速排序的时间复杂度。 |
| n09 | not | other_skill | maintenance | 10 | short | 扫描项目里的技术债。 |
| n10 | not | other_skill | governance | 18 | short | 契约改了，帮我识别影响面并阻断下游。 |
| n11 | not | other_skill | devops | 36 | medium | 把 .trae 的 skills 迁移到 .opencode 适配副本。 |
| n12 | not | small_edit | docs | 18 | short | 把 README 的二级标题改一下。 |
| n13 | not | other_skill | data | 21 | medium | 生成一个用户表的 JSON Schema。 |
| n14 | not | other_skill | ai | 23 | medium | 从零写一个 skill 的 SKILL.md。 |
| n15 | not | docs | docs | 84 | long | 上周我把这套系统的背景、几拨人怎么配合、接口怎么定、哪些先做哪些后做、出问题往哪退都写成了一份材料，你帮我看看这份材料里有没有前后矛盾或者遗漏的地方，顺便润色一下措辞。 |

## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（共 3 轮：初审判 HARD，二审判 HARD，三审 SOFT 放行）。
- GN-004 task_id：ses_e4dc2101effeRsxt1uOTVmhVUd
- 最终结论：SOFT（无 HARD），准予进入基线评测。
- 三审消除项：
  - 同模板换词 -> 改为意图/自然叙述/产物导向混合，31 例无重复 task。
  - 伪触发/边界负例 -> 6 条同词异义伪触发 + 契约未稳/已过装配链/循环依赖边界 + 1 条长负例。
  - 长度桶 -> trigger short 3 / medium 11 / long 2；not short 9 / medium 5 / long 1；阈值 short<=20 / medium 21-80 / long>=81，len/bucket 31/31 自洽。
- 遗留 SOFT（记录放行）：
  - S-1 t10 仍含 DAG 一词（提交记录曾称已去除，以实体为准更正记录；单案词法捷径不构成词法可判性过高）。
  - S-2 trigger 领域数=6（恰好贴 SPEC 下限）。
  - S-3 若干 trigger 以“方案和契约都定了”起句，与 description 首句字面重合偏高。
  - S-4 t10（真 trigger）与 n15（长负例）是最紧张力对，失败时须先判用例缺陷/描述缺陷。
  - S-5 t16 为最弱 trigger（纯语义召回），失败优先判用例缺陷。
  - S-6/S-7 反差负例与阈值边界计数口径记录。

后审修订留痕：GN-004 通过（SOFT）后，按其 S-2/S-5 建议对 t03/t16 补前置（方案和契约都定了）——属用例缺陷修正（非描述缺陷）。基线 v1 = trigger 14/16（t03/t16）、not 15/15；修正后 v2 = 16/16、15/15。v1 证据保留 baseline_results_v1.json / baseline_ckpt_v1.jsonl。描述未改。
