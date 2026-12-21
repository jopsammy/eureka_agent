# S7-adapting-contract-changes 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=12, short=16
- 长度桶（trigger）: long=2, medium=11, short=3
- 长度桶（not）: long=1, medium=1, short=13
- 领域（全）: architecture=2, backend=5, chat=1, config=2, data=5, delivery=1, devops=1, docs=2, frontend=1, governance=7, maintenance=1, release=2, team=1
- 领域（trigger）: backend=4, config=2, data=3, governance=4, release=2, team=1
- 领域数: 全=13 trigger=6

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| t01 | trigger | core | data | 16 | short | schema 改了，谁会被影响？ |
| t02 | trigger | core | governance | 103 | long | 我们昨天真的把公共契约改掉了，不是讨论：字段类型从字符串换成了对象。现在下游还有两个组按旧边界在写，我得先知道谁被污染、哪些资产必须一起改、哪些分支得立刻停手，然后才是按什么顺序恢复推进，以及出问题退回哪。 |
| t03 | trigger | core | backend | 52 | medium | 下游有个组还在用旧的接口签名，得先把受影响的 Mock、测试入口和模块圈出来，不然他们会继续按旧边界写。 |
| t04 | trigger | core | config | 33 | medium | 配置里新加的必填字段让几个下游都要动，我该先找谁、按什么顺序通知？ |
| t05 | trigger | core | release | 29 | medium | 版本号跳了，我需要一张表：谁先改、谁必须停、出问题退回哪。 |
| t06 | trigger | core | team | 27 | medium | 老接口要下线、新接口上线，依赖它的几个组怎么排队迁移？ |
| t07 | trigger | core | data | 16 | short | 共享契约变了，怎么收住下游漂移？ |
| t08 | trigger | core | backend | 39 | medium | 不是讨论稿，线上跑的契约真的变了；现在得把要一起改的东西和必须停手的线列出来。 |
| t09 | trigger | core | config | 41 | medium | public/config_template 默认值改了，做变更适配和影响面识别。 |
| t10 | trigger | core | governance | 84 | long | 这次契约变更牵涉到三家外部依赖方，他们各自按自己的节奏改，我怕最后合不拢。帮我定一个统一的同步顺序和验收口径：谁先发版、谁后发版、中间用什么信号确认对方已经切到新契约。 |
| t11 | trigger | core | backend | 33 | medium | 接口契约已经改完生效，我要一份能照着做的修复顺序，别只给差异说明。 |
| t12 | trigger | near_boundary | governance | 33 | medium | 契约一改，下游不能装作没事继续写；先判断哪些被污染、哪些必须同步。 |
| t13 | trigger | core | data | 36 | medium | 字段类型从字符串换成了对象，哪些地方还在按老类型处理？帮我排个修改顺序。 |
| t14 | trigger | core | backend | 30 | medium | 改完契约发现下游不兼容，先摸清影响面，再决定哪些实现得先停。 |
| t15 | trigger | near_boundary | governance | 16 | short | 公共契约更新了，怎么做适配编排？ |
| t16 | trigger | core | release | 40 | medium | 升级完成之后，我需要影响面清单、阻断条件、回退锚点和接续顺序这四样，缺一不算完。 |
| n01 | not | near_boundary | governance | 17 | short | 我们讨论一下要不要改契约，还没定。 |
| n02 | not | other_skill | governance | 20 | short | 帮我从零冻结一版新契约，之前没有旧版本。 |
| n03 | not | query | governance | 12 | short | 解释一下什么是契约变更。 |
| n04 | not | small_edit | backend | 8 | short | 帮我取个变量名。 |
| n05 | not | other_skill | maintenance | 8 | short | 扫描一下技术债。 |
| n06 | not | other_skill | devops | 22 | medium | 把 .trae 迁移到 .opencode。 |
| n07 | not | other_skill | architecture | 15 | short | 把项目按模块拆分并给并行分组。 |
| n08 | not | query | architecture | 17 | short | REST 和 RPC 有什么区别？ |
| n09 | not | small_edit | docs | 17 | short | 修个 typo 在 README。 |
| n10 | not | other_skill | delivery | 14 | short | 交付前帮我整理多证据源闭合。 |
| n11 | not | chat | chat | 13 | short | 今天心情不好，陪我聊会儿。 |
| n12 | not | small_edit | data | 18 | short | 写个 Python 脚本读 CSV。 |
| n13 | not | other_skill | data | 16 | short | 生成一个用户表的数据库索引方案。 |
| n14 | not | small_edit | frontend | 10 | short | 把组件样式改成圆角。 |
| n15 | not | docs | docs | 87 | long | 我整理了一份契约变更的背景材料，里面写了旧字段、新字段、受影响的下游、以及各个组大概什么时候能改完，你帮我把这份材料通读一遍，看看有没有表述不清或者自相矛盾的地方，顺便润色。 |

## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（1 轮）。
- GN-004 task_id：ses_e4db679c2ffe3ThSdCisBvDcuf
- 最终结论：SOFT（警示放行，无 HARD），可继续进入基线评测。
- 结构合规（实测）：16 trigger + 15 not；领域全 13 / trigger 6（≥6）；trigger 桶 short 3 / medium 11 / long 2；not 桶 short 13 / medium 1 / long 1；len/bucket 31/31 自洽；md↔json 零偏差；无错标。
- 遗留 SOFT（记录放行）：
  - S1 短 trigger 三例同为 16 字、同骨架（可后续错开句法）。
  - S2 约 6/16 trigger 与 description 近逐字回声（判别力偏虚高）。
  - S3 not 侧含词负例偏少（4/15）；其余为结构性无词负例。
  - S4 53–80 长度段空档、极端长度仅边缘代表。
  - S5 t05/t12 前提表述略含糊。
  - S6 “变更请求类”场景按 description 限定未收录，属范围裁量，已登记。
  - S7 n15 category 与 domain 同名；n06 reason 未点明竞争 skill。

后审修订留痕：GN-004 通过（SOFT）后，基线 = trigger 16/16、not 14/15（n06 把纯目录搬运误判为契约变更）。按用例缺陷修正 n06（明示纯目录搬运、不涉接口/schema）后 = 16/16、15/15。描述未改。
