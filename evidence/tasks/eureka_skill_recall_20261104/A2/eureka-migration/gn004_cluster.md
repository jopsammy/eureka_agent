# eureka-migration 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=14, short=14
- 长度桶（trigger）: long=2, medium=10, short=4
- 长度桶（not）: long=1, medium=4, short=10
- 领域（全）: ai=1, architecture=1, backend=1, chat=1, data=2, devops=7, docs=4, governance=3, maintenance=1, platform=4, release=2, scripting=1, tools=3
- 领域（trigger）: data=1, devops=3, docs=2, governance=1, platform=4, release=2, tools=3
- 领域数: 全=13 trigger=7

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| t01 | trigger | core | tools | 19 | short | 把 trae 形态迁成 eureka？ |
| t02 | trigger | core | release | 147 | long | 工程根现在三套形态并存：.trae 里有原始 skills 和 specs，.opencode 里有开发侧适配件，我们要把开发侧的 rules、skills、agents、specs、config、documents 六类逐项迁到 .eureka 产品侧，产出源到目标的对账清单，并做机械校验。 |
| t03 | trigger | core | platform | 45 | medium | 开发侧和产品侧现在两套目录并存，我要按六类对标物逐项对账，看看哪些还没迁、哪些已经不一致。 |
| t04 | trigger | core | devops | 16 | short | 源侧又动了，只补差异，最小改动。 |
| t05 | trigger | core | data | 52 | medium | agents 和 config 还留在 trae 那边，帮我把这两类搬到 eureka，并给我一份对账。 |
| t06 | trigger | near_boundary | tools | 38 | medium | 这套 skill 要变成 eureka 的目录结构，但源目录一个字都不能改。 |
| t07 | trigger | core | platform | 45 | medium | 工程根里 .trae 和 .eureka 并存，我想把前者逐类转成后者，先告诉我怎么起手。 |
| t08 | trigger | core | devops | 19 | short | skills 怎么迁到 eureka？ |
| t09 | trigger | core | docs | 55 | medium | specs 和 documents 这两类还没进 eureka，迁移时要求机械校验，最后不能有源侧工具名残留。 |
| t10 | trigger | core | release | 13 | short | 六类对标物都迁，未知即停。 |
| t11 | trigger | near_boundary | platform | 32 | medium | 把 trae 的形态转成 eureka 的形态，前提是源侧只读。 |
| t12 | trigger | core | tools | 37 | medium | 源侧的 skills 又加了几个，帮我做差异对照后只同步新增和变化的部分。 |
| t13 | trigger | near_boundary | governance | 35 | medium | 把开发侧的 rules 拿到 .eureka 侧做只读对照，不改正本。 |
| t14 | trigger | core | docs | 45 | medium | 这次 .opencode 到 .eureka 的迁移，我需要一份能复核的源到目标对账清单。 |
| t15 | trigger | near_boundary | platform | 39 | medium | 只迁 agents 和 config 这两个分项，别顺手把没选中的也生成出来。 |
| t16 | trigger | core | devops | 90 | long | 请按六对标物映射表把开发侧形态逐项转成 eureka 形态：先定范围和模式，再逐项转换、产出对账清单、做零残留机械校验，遇到无法映射的必须停下请示，不能猜，最后交一份可复核的报告。 |
| n01 | not | other_skill | ai | 14 | short | 从零创建一个新 skill。 |
| n02 | not | other_skill | governance | 17 | short | 改写一条 rules 的正本内容。 |
| n03 | not | other_skill | devops | 19 | short | 把这个文件从 A 目录拷到 B 目录。 |
| n04 | not | other_skill | data | 24 | medium | 改一下 public/schema 的契约字段。 |
| n05 | not | other_skill | architecture | 9 | short | 把项目按模块拆分。 |
| n06 | not | other_skill | maintenance | 7 | short | 扫一下技术债。 |
| n07 | not | query | devops | 54 | medium | 帮我解释一下 .trae、.opencode 和 .eureka 三个目录各自是干什么的，有什么区别和联系。 |
| n08 | not | chat | chat | 10 | short | 今天好累，聊聊天吧。 |
| n09 | not | small_edit | docs | 20 | short | 修正 SKILL.md 里的一个错别字。 |
| n10 | not | small_edit | backend | 9 | short | 给函数加一个参数。 |
| n11 | not | other_skill | devops | 15 | short | 把 .trae 整个目录删掉。 |
| n12 | not | near_boundary | devops | 44 | medium | 把 .trae 的 skill 目录和规则迁成 .opencode 适配副本，源侧只读。 |
| n13 | not | other_skill | scripting | 26 | medium | 写个脚本扫描 .trae 目录下有多少 md 文件。 |
| n14 | not | other_skill | governance | 12 | short | 契约变更后做影响面适配。 |
| n15 | not | docs | docs | 99 | long | 我写了一份关于 .trae、.opencode、.eureka 三套目录各自职责的说明文档，里面讲了每类文件放在哪、互相怎么对应，你帮我通读一遍，看看有没有概念混淆或者前后不一致的地方，再润色一下。 |

## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（1 轮）。
- GN-004 task_id：ses_e4db29ed3ffeDrTwP2TbGHnhpx
- 最终结论：SOFT（警示放行，无 HARD），可进入基线评测。
- 结构合规（实测）：16 trigger + 15 not；领域全 13 / trigger 7（≥6）；trigger 桶 short 5 / medium 9 / long 2；not 桶 short 10 / medium 4 / long 1；len/bucket 31/31 自洽；md↔json 零偏差；无错标。
- 遗留 SOFT（记录放行）：
  - t01/t11 近同模板（相似度 0.667，t11 冗余“源只读”）。
  - t04 早期版本无指代弱信号（后按用例缺陷补参照物）。
  - 长桶 t02/t16 同为六类全流程（相似度低但意图接近）。
  - t05/t15 同用 agents+config 分项（后 t15 保留选择面语义）。
  - 缺“同词异义”伪触发（n12 为同义异目标边界负例）。
  - 缺“禁区拒绝”场景（B2：public/、.eureka/rules、.anchors、archive）。
  - n11 破坏性操作类别标注粒度小瑕。

后审修订留痕：GN-004 通过（SOFT）后，基线 = trigger 14/16（t12 增量同步/t13 rules 只读对照未被描述覆盖）、not 15/15，判定为描述缺口。候选 v1 补入「按分项增量同步」「rules 只做只读对照」；另对 t13 用例补目标锚点（.eureka 侧）。候选 v1 = 31/31；写回后终跑 31/31。
