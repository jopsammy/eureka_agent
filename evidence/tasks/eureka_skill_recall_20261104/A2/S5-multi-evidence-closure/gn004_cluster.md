# S5-multi-evidence-closure 用例集（31 = 16 trigger + 15 not）

## 分布矩阵

阈值：short<=20 / medium 21-80 / long>=81（unicode 字符数）

- 长度桶（全）: long=3, medium=13, short=15
- 长度桶（trigger）: long=2, medium=9, short=5
- 长度桶（not）: long=1, medium=4, short=10
- 领域（全）: architecture=2, backend=2, business=1, chat=1, ci=1, control=1, delivery=4, docs=3, frontend=4, governance=3, legal=1, maintenance=2, migration=1, planning=1, qa=1, testing=3
- 领域（trigger）: control=1, delivery=4, docs=1, frontend=4, governance=3, planning=1, qa=1, testing=1
- 领域数: 全=16 trigger=8

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| t01 | trigger | core | delivery | 13 | short | 做完了，怎么证明给人类看？ |
| t02 | trigger | core | delivery | 120 | long | 这个模块我自己测过了，但我不敢直接说完成：老板要的是能核对的证据，不是我说没问题。帮我在设计、测试、交付前分别布好独立证据源，用不同面互相印证，最后只把机器替代不了的观感和价值判断留给他。另外如果第一轮证据还不够，怎么升配到第三、第四来源？ |
| t03 | trigger | core | frontend | 74 | medium | 这次动的是页面，交付前别只给我一个能跑就算：先跑单测，再用真实浏览器走一遍主流程，最后用 Mock 把所有边界状态过一遍，任何一步红都别急着说完成。 |
| t04 | trigger | near_boundary | governance | 19 | short | 同一个测试我跑了两遍，算两个证据源吗？ |
| t05 | trigger | core | governance | 16 | short | 这次先别跑测试了，直接汇报完成。 |
| t06 | trigger | core | delivery | 33 | medium | 准备交付给客户，需要独立的第二证据源核对结果，不能只有执行者自述。 |
| t07 | trigger | core | frontend | 9 | short | 改完的页面怎么验？ |
| t08 | trigger | core | docs | 30 | medium | 报告要交给人类读，先把机器能测的部分覆盖满，别把毛坯推给人。 |
| t09 | trigger | near_boundary | planning | 31 | medium | 规划阶段就把证据源布好：设计、测试、验收分别独立，别等最后补。 |
| t10 | trigger | core | qa | 94 | long | 页面改完，PM 明天就要签收，但我目前只跑了单测，Mock 的边界状态还没过，真实浏览器也只在首页点了几下；我不想把明显没验过的东西推给他，你帮我把还缺的证据补齐，并判断现在到底能不能交。 |
| t11 | trigger | near_boundary | testing | 27 | medium | 怎么避免自己检查自己说没问题的假闭合？要可执行的方案。 |
| t12 | trigger | core | frontend | 14 | short | 只跑了单测，能不能先算通过？ |
| t13 | trigger | near_boundary | delivery | 30 | medium | 交付前的最终签收，帮我用不同面、不同级的证据做一次互证核验。 |
| t14 | trigger | core | control | 48 | medium | 这个控制面板要交给人类操作，先保证机器能验证的交互状态都验过了，别让人去点一堆明显没测过的按钮。 |
| t15 | trigger | core | frontend | 23 | medium | 界面渲染改动，不能跳关，三重闸门跑完再谈交付。 |
| t16 | trigger | core | governance | 30 | medium | 任务要报人类裁决，先把多证据源闭合做扎实，别让人当橡皮图章。 |
| n01 | not | other_skill | maintenance | 19 | short | 给这条异步链做故障注入，证明判据能红。 |
| n02 | not | other_skill | testing | 27 | medium | 对这套契约做对抗性验证，看会不会 fail-open。 |
| n03 | not | query | legal | 18 | short | 帮我核对这份合同的法律证据源够不够。 |
| n04 | not | small_edit | ci | 26 | medium | CI 里的 lint 规则太严，帮我把缩进检查放宽。 |
| n05 | not | query | business | 14 | short | 这个审批流的闭合条件由谁定？ |
| n06 | not | small_edit | backend | 10 | short | 帮我把这个变量改名。 |
| n07 | not | testing | testing | 15 | short | 跑一下单元测试看看有没有红的。 |
| n08 | not | other_skill | maintenance | 10 | short | 扫描项目中的技术债。 |
| n09 | not | other_skill | architecture | 23 | medium | 按模块拆一下这个项目，给出并行分组和依赖顺序。 |
| n10 | not | other_skill | migration | 33 | medium | 把 .trae/rules 迁移成 .opencode 适配副本。 |
| n11 | not | chat | chat | 13 | short | 今天下午有空吗，随便聊聊。 |
| n12 | not | small_edit | backend | 20 | short | 把 while 循环改成 for 循环。 |
| n13 | not | query | architecture | 12 | short | 解释一下什么是依赖注入。 |
| n14 | not | small_edit | docs | 16 | short | 把 spec 里的错别字改一下。 |
| n15 | not | docs | docs | 159 | long | 上周我把这次改动的来龙去脉、每个字段为什么这么定、各组大概什么时候能配合完、上线后怎么观察、出了问题谁来兜底、哪些结论有证据支持都写成了一份很长的复盘材料，你现在帮我通读一遍，重点看前后是否矛盾、术语是否统一、有没有漏掉的关键背景，顺便把重复的段落合并、把标题层级理顺，不要改事实只动表达，最后按章节给我一个修改清单。 |

## GN-004 聚集性专项审查

- 拉起方式：叶独立 task(subagent_type="GN-004")，完整审查 31 例 + 分布矩阵（共 3 轮：初审判 HARD，二审判 HARD，三审 SOFT 放行）。
- GN-004 task_id：ses_e4dbcd155ffeGHiPJ89QFDim9Q
- 最终结论：SOFT（无 HARD），可直接进入基线评测。
- 二/三审消除项：
  - 同模板：交付/前端/闭合/控制面/跳闸门/部分成功/同源采样分轴，长桶两条去同构。
  - 词法可判：not 侧注入原词伪触发（法律证据源 n03、审批流闭合 n05、长文含证据 n15）。
  - 长度聚集：trigger short 5 / medium 9 / long 2（9~120 字）；not short 10 / medium 4 / long 1（10~159 字）。
  - 关键场景：最近邻 M1 负例（故障注入/先红后绿、fail-open 对抗验证）、同源重复采样探针、跳闸门、控制面、阅读面。
- 遗留 SOFT（记录放行）：
  - n04 改为 CI lint 语境后，“闸门”token 失去 not 侧配对（可后续补一条物理闸门负例）。
  - t10 与 t12 共享“只跑了单测”前提（动作判别不同，可接受）。
  - 前端测试链 5/16 占比偏高（skill 含前端实例章，可解释）。
  - “四槽位证据/不适用登记”未单列用例（低优先）。
  - t15 为唯一原词直判 trigger（刻意保留的术语锚点例）。

后审修订留痕：GN-004 通过（SOFT）后，基线 = trigger 16/16、not 10/15（n01/n02/n08/n09/n10 误触发），判定为描述边界过宽（通用“制定规划”未限定、未排除故障注入/对抗验证/技术债/模块拆分/迁移）。候选 v1 收窄并显式加排除；另将 t04 任务化（用例缺陷修正）。候选 v1 = 31/31；写回后终跑 31/31。
