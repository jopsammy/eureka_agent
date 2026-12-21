# S7-scanning-technical-debt 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=13, short=15
- 长度桶（trigger）: long=2, medium=9, short=5
- 长度桶（not）: long=1, medium=4, short=10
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
| t11 | trigger | core | testing | 30 | medium | 测试入口都没人维护、早就失效了，帮我扫一下还有哪些废弃实现。 |
| t12 | trigger | core | delivery | 26 | medium | 交付之前想摸个底：重复、失效、漂移这些大概什么情况。 |
| t13 | trigger | core | governance | 14 | short | 规则和代码对不上了，查一下。 |
| t14 | trigger | core | docs | 28 | medium | 把历史草稿目录和生成物目录扫一遍，给我一份要治理的清单。 |
| t15 | trigger | core | refactor | 30 | medium | 重构前先弄清技术债的底数，按严重程度排个序，再说治理从哪进。 |
| t16 | trigger | near_boundary | backend | 18 | short | 最近项目越改越乱，总觉得哪里埋着雷。 |
| n01 | not | query | maintenance | 12 | short | 解释一下什么是技术债务。 |
| n02 | not | small_edit | backend | 12 | short | 把变量名改成更有意义的。 |
| n03 | not | other_skill | governance | 14 | short | 契约改了，做适配影响面分析。 |
| n04 | not | other_skill | architecture | 11 | short | 按模块拆分并排并行组。 |
| n05 | not | other_skill | delivery | 27 | medium | 帮我布置多证据源做闭合判定，防止自己检查自己说没问题。 |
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
