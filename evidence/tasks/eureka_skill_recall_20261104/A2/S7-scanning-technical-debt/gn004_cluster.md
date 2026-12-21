# S7-scanning-technical-debt 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=11, short=17
- 长度桶（trigger）: long=2, medium=8, short=6
- 长度桶（not）: long=1, medium=3, short=11
- 领域（全）: architecture=2, backend=5, chat=1, data=2, delivery=3, devops=2, docs=4, governance=2, maintenance=4, refactor=2, release=1, testing=2, tooling=1
- 领域（trigger）: backend=2, data=1, delivery=2, devops=1, docs=2, governance=1, maintenance=3, refactor=2, release=1, testing=1
- 领域数: 全=13 trigger=10

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| t01 | trigger | core | maintenance | 15 | short | 项目太乱了，帮我扫一遍技术债。 |
| t02 | trigger | core | delivery | 53 | medium | 明天要交付了，我想先花半小时把项目里该扔的东西看清楚：废弃的入口、注释掉的旧实现、还有那些早就不用的文档。 |
| t03 | trigger | core | refactor | 42 | medium | 这次重构之前，我想知道哪些历史草稿和失效测试入口会拖后腿，别改到一半才发现踩了旧债。 |
| t04 | trigger | core | devops | 16 | short | 重复代码和乱目录，按风险排个级。 |
| t05 | trigger | core | maintenance | 97 | long | 这个仓库陪我们迭代了大半年，现在已经说不清哪些文件还有人用：可能有没人引用的模块、重复的工具函数、注释掉的旧实现，还有过期文档。帮我做一次体检，按严重程度排出来，哪些必须马上治理、哪些可以排队。 |
| t06 | trigger | core | release | 39 | medium | 阶段要收束了，从维护角度看一遍：有没有规则和代码对不上、有没有早该下线的代码。 |
| t07 | trigger | core | data | 16 | short | 哪些模块没人引用？哪些函数重复？ |
| t08 | trigger | core | docs | 28 | medium | 注释掉的死代码、过期文档，这些大概有多少？分个轻重缓急。 |
| t09 | trigger | core | backend | 88 | long | 先只看模块7这一个子系统：把已经没人引用的入口、重复的工具函数、注释掉的旧实现逐层列清楚，每一条给出文件路径和判断依据，先不要下治理结论，也不许动任何文件，我要先确认清单可信。 |
| t10 | trigger | core | maintenance | 45 | medium | 先别动任何文件，我想在清理之前看到一份带证据的债务报告：每项在哪、影响什么、建议怎么处理。 |
| t11 | trigger | core | testing | 17 | short | 测试入口失效了，顺手查查废弃实现。 |
| t12 | trigger | core | delivery | 26 | medium | 交付之前想摸个底：重复、失效、漂移这些大概什么情况。 |
| t13 | trigger | core | governance | 14 | short | 规则和代码对不上了，查一下。 |
| t14 | trigger | core | docs | 28 | medium | 把历史草稿目录和生成物目录扫一遍，给我一份要治理的清单。 |
| t15 | trigger | core | refactor | 30 | medium | 重构前先弄清技术债的底数，按严重程度排个序，再说治理从哪进。 |
| t16 | trigger | near_boundary | backend | 13 | short | 最近总觉得项目哪里不对劲。 |
| n01 | not | query | maintenance | 12 | short | 解释一下什么是技术债务。 |
| n02 | not | small_edit | backend | 12 | short | 把变量名改成更有意义的。 |
| n03 | not | other_skill | governance | 14 | short | 契约改了，做适配影响面分析。 |
| n04 | not | other_skill | architecture | 11 | short | 按模块拆分并排并行组。 |
| n05 | not | other_skill | delivery | 11 | short | 交付前做多证据源闭合。 |
| n06 | not | chat | chat | 7 | short | 今天天气不错。 |
| n07 | not | other_skill | devops | 31 | medium | 把 .trae 的 skills 迁移到 .opencode。 |
| n08 | not | small_edit | backend | 17 | short | 把那个没人引用的配置文件直接删掉。 |
| n09 | not | small_edit | data | 49 | medium | 我有一批 Excel 表要合并，字段名每个文件都不太一样，帮我写个脚本统一读进来再导出成 CSV。 |
| n10 | not | small_edit | backend | 28 | medium | 这个函数现在用递归写，数据一大就爆栈，帮我改成迭代版本。 |
| n11 | not | query | tooling | 12 | short | 推荐几个代码格式化工具。 |
| n12 | not | small_edit | docs | 15 | short | 给 README 加一节介绍。 |
| n13 | not | testing | testing | 16 | short | 跑一下 lint 看有没有报错。 |
| n14 | not | query | architecture | 9 | short | 这个架构设计好吗？ |
| n15 | not | docs | docs | 89 | long | 我把项目最近半年的迭代记录、哪些文件反反复复改过、哪些工具函数好像到处都在用都记在一份笔记里了，你帮我通读这份笔记，看看有没有前后矛盾或者遗漏的地方，再帮我整理成条理清楚的段落。 |

## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（2 轮：初审判 HARD，二审判 SOFT 放行）。
- GN-004 task_id：ses_e4db48550ffe7ZDUyqCJEwUVn0
- 最终结论：SOFT（无 HARD），可记录后放行进入基线评测。
- 二审消除项：
  - HARD-1 t05/t09 同模板且垄断 long trigger -> t09 改为“限定模块7子系统深扫+证据粒度+不下结论”的不同骨架（88 字，domain=backend）。
  - not 侧短桶 87% -> 扩 n09/n10 为中长负例（not: short 11 / medium 3 / long 1）。
  - t16 改为无显式债词的维护担忧型边界 trigger。
- 遗留 SOFT（记录放行）：
  - S1 t02/t12 交付前摸底骨架收敛。
  - S2 t16 无债词边界可能被读作性能/体验问题（若基线失败须先判用例/描述缺陷）。
  - S3 t09/t10 共享“不动文件+要证据”（结论去向不同）。
  - S4 伪触发负例对 description 债类词覆盖偏薄（3/15）。
  - S5 t07=domain data、t04=devops 标签语义松散。
  - S6 分级类句式 4/16。
  - S7 not 短桶 73%（已改善，观测级）。

后审修订留痕：GN-004 通过（SOFT）后，基线 = trigger 16/16、not 14/15（n05 多证据闭合因描述“交付前健康检查/统一体检”过宽而误触发），判定为描述边界过宽。候选 v1 收窄为「技术债体检」并排除多证据闭合/签收/测试执行；另对 t11/t16 用例措辞修正。候选 v1 = 31/31；写回后终跑 31/31。
