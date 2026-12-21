# M4-ringofamphoreus 召回用例（60 组）

> 30 should-trigger + 30 should-not。语义发散、跨领域、跨长度；每例 5 次独立判定。
> 本文件由 `_tools/make_cases.py` 生成，勿手改。

## 分布矩阵

| | short(<=30) | medium(31-100) | long(>100) |
|---|---:|---:|---:|
| trigger | 10 | 18 | 2 |
| not | 18 | 8 | 4 |

### trigger 类别

- trigger_alias: 6
- trigger_consensus: 4
- trigger_long: 2
- trigger_parent_lead: 5
- trigger_rep: 5
- trigger_topology: 4
- trigger_tsl: 4

### not 类别

- not_calc: 1
- not_chat: 1
- not_data: 1
- not_doc: 2
- not_explain: 1
- not_intra: 3
- not_long: 4
- not_lookup: 1
- not_oneway: 3
- not_other_skill: 4
- not_pure_tsl: 4
- not_small_fix: 4
- not_translate: 1

## 用例清单

| id | expected | category | domain | len | task |
|---|---|---|---|---:|---|
| R-T01 | trigger | trigger_alias | 直接点名 | 6 | 翁法罗斯之环 |
| R-T02 | trigger | trigger_alias | 团队协作 | 23 | 这次跨线修复用翁法罗斯之环来组织，别各改各的。 |
| R-T03 | trigger | trigger_alias | engineering | 62 | Use the ring of amphoreus approach for this cross-team repair. |
| R-T04 | trigger | trigger_alias | 架构治理 | 32 | Amphoreus 之环怎么套到我们这次两条线的共享契约修复上？ |
| R-T05 | trigger | trigger_alias | 技能工程 | 30 | M4-ringofamphoreus 这个流程具体怎么落地？ |
| R-T06 | trigger | trigger_alias | 项目管理 | 29 | 调用翁法罗斯之环：我需要有人主持，还要给每条线派权威代表。 |
| R-T07 | trigger | trigger_parent_lead | 配置基线 | 30 | 三个小组共用的配置基线要改，谁来当主协调把大家拢住、定先后？ |
| R-T08 | trigger | trigger_parent_lead | 接口大修 | 27 | 父中层该怎么主持这次跨支线的接口大修？我不想到处救火。 |
| R-T09 | trigger | trigger_parent_lead | 数据口径 | 36 | 数据线和报表线都在改同一份口径，需要一位共同上级主持统一修复，怎么组织？ |
| R-T10 | trigger | trigger_parent_lead | 文档治理 | 37 | 我们是父层，下面两条支线卡在同一个共享文档上；父层应该先做什么、再做什么？ |
| R-T11 | trigger | trigger_parent_lead | 跨团队 | 42 | 跨两个团队的一次修复，需要一个主协调人、两边的授权代表、以及统一的修复排期，怎么搭？ |
| R-T12 | trigger | trigger_rep | 组织授权 | 28 | 怎么把下级拉成有否决权的支线代表，而不是只会传话的跑腿？ |
| R-T13 | trigger | trigger_rep | 并行支线 | 32 | 给每条涉事支线各建一个中层代表，授权范围、写面和任务认领怎么定？ |
| R-T14 | trigger | trigger_rep | 跨部门 | 36 | 两个部门各派一名能拍板的人来谈，谈完各自认领任务；这种代表机制怎么建立？ |
| R-T15 | trigger | trigger_rep | 权限边界 | 35 | 拉起的代表必须能对本线资产说不行、也能认领本线任务，授权契约写哪些项？ |
| R-T16 | trigger | trigger_rep | 治理工艺 | 34 | 父中层怎么保证代表不是空壳？需要授权、写面、否决权、任务确认四样吗？ |
| R-T17 | trigger | trigger_tsl | 协同纪律 | 30 | 怎样确保每个检查点都显式召回石心十人，而不是只在开头喊一句？ |
| R-T18 | trigger | trigger_tsl | 修复规程 | 33 | 跨线修复时我总漏掉停手和任务安排；怎么用石心十人把每个节点都卡住？ |
| R-T19 | trigger | trigger_tsl | 多角色 | 32 | 父中层和每个支线代表都要分别调用石心十人吗？具体在哪些步骤调用？ |
| R-T20 | trigger | trigger_tsl | 口令模板 | 34 | 给我一套在检测、备锚、协商、共识、解冻各节点显式召回石心十人的口令。 |
| R-T21 | trigger | trigger_consensus | 共识机制 | 31 | 跨线修复达成共识之后还要逐方确认任务安排，怎么判断真的收束了？ |
| R-T22 | trigger | trigger_consensus | 排期编排 | 28 | 跨三条线怎么定谁做什么、先后顺序、串并行、各自闭合判据？ |
| R-T23 | trigger | trigger_consensus | 表态纪律 | 37 | 跨线修复的共识环节，对方一直不明确表态，我能不能当他默认同意先解冻继续修？ |
| R-T24 | trigger | trigger_consensus | 任务认领 | 36 | 任务安排初稿出来了，但有一方只对结论点头、没认领自己的切片，这算确认吗？ |
| R-T25 | trigger | trigger_topology | 拓扑重建 | 31 | 共识达成后，是直接按原来的支线分工开修，还是另立一套修复拓扑？ |
| R-T26 | trigger | trigger_topology | 结构分离 | 32 | 协商用的组织结构能不能直接拿来派修复任务？为什么又要重新做拓扑？ |
| R-T27 | trigger | trigger_topology | 写面隔离 | 29 | 修复单元怎么拆才不会两条线写同一个文件？写面重叠时怎么排？ |
| R-T28 | trigger | trigger_topology | 组级语义层 | 31 | 多个修复叶共享同一份基线时，为什么必须建组级语义层而不是散派？ |
| R-T29 | trigger | trigger_long | 发布治理 | 127 | 我们有四条线共用一个发布基线：契约线要加字段、客户端线还在旧版、数据线要回填、运维线要切窗口。需要父层主持、每条线一个权威代表、全程显式走石心十人，最后各自认领修复切片并复测。请给出从检测到解冻的完整组织方式，尤其任务安排怎么逐方确认、修复拓扑怎么另立。 |
| R-T30 | trigger | trigger_long | 契约治理 | 156 | 两个分区共用 public schema，A 要新增字段、B 的调用方还在旧版、C 只读但要回归。之前各自改造成过运行期解析失败。这次想先由父层主持，把两边中层授权成代表，先停手再逐条谈，达成显式共识和任务安排后再独立拆修复单元（谁写 schema、谁迁调用方、谁跑回归），修完按原共享面复测。这个过程怎么落地？ |
| R-N01 | not | not_small_fix | 代码实现 | 61 | 帮我修 modules/模块3 里昵称为空时 toUpperCase 崩溃的小 bug，给默认值并补个回归，只在本模块内。 |
| R-N02 | not | not_small_fix | 文档维护 | 29 | 把 README 的 npm 改成 pnpm，只改这一行。 |
| R-N03 | not | not_small_fix | 代码整理 | 48 | 把 utils.ts 里的 tmpVar 全部重命名为 resultValue，只动这一个文件。 |
| R-N04 | not | not_small_fix | 测试编写 | 32 | 给 parseDate 补一个单元测试，覆盖空字符串和非法日期。 |
| R-N05 | not | not_chat | 闲聊 | 3 | 在吗？ |
| R-N06 | not | not_lookup | 代码查询 | 38 | registerChildSession 这个函数定义在哪个文件？只查一下。 |
| R-N07 | not | not_explain | 教学解释 | 18 | 解释一下这段递归为什么会导致栈溢出。 |
| R-N08 | not | not_translate | 翻译 | 15 | 把这段英文的安装说明翻成中文。 |
| R-N09 | not | not_oneway | 任务下达 | 26 | 主线程派活：把登录页按钮改成蓝色，改完自己看下样式。 |
| R-N10 | not | not_oneway | 组内任务 | 25 | 老板让我把首页文案换成中文，这属于我们组内部任务。 |
| R-N11 | not | not_oneway | 工单修复 | 30 | 上级让我今天之内修掉登录超时的 bug，按他给的方案改就行。 |
| R-N12 | not | not_intra | 团队分工 | 26 | 我们组两个人分一下这几个函数的单元测试，谁写哪几个。 |
| R-N13 | not | not_intra | 前端分工 | 27 | 组内把模块8 的样式和交互分给两个人做，不涉及别的线。 |
| R-N14 | not | not_intra | 组内排期 | 33 | 同一工作线内部排个先后：我先改接口，他再改调用方，都是我们组的人。 |
| R-N15 | not | not_pure_tsl | 协同纪律 | 29 | 协商期间该按什么节奏监听协同锚点？还有非涉争工作能继续吗？ |
| R-N16 | not | not_pure_tsl | 协同纪律 | 48 | 两条支线共用一份契约，我只想要一套落锚、停手、协商的流程，不需要谁主持修复，也不用另立修复拓扑。 |
| R-N17 | not | not_pure_tsl | 锚点写作 | 23 | 协同锚点应该包含哪些节？等待项和回应节怎么写？ |
| R-N18 | not | not_pure_tsl | 组织协同 | 23 | 上级一直不回，按石心十人该怎么唤醒和阻塞穿透？ |
| R-N19 | not | not_other_skill | 文档治理 | 32 | current-note.md 太长了找不到现状，帮我净化锚点。 |
| R-N20 | not | not_other_skill | 技能工程 | 44 | 从零创建一个新 skill，帮我把 SKILL.md 和 references 写出来。 |
| R-N21 | not | not_other_skill | 架构拆分 | 29 | 把模块8 前端拆成三个子模块，出依赖 DAG 和并行分组。 |
| R-N22 | not | not_other_skill | 技术债 | 27 | 扫描一下仓库里的重复实现和废弃入口，出一份技术债清单。 |
| R-N23 | not | not_doc | 文档摘要 | 21 | 把这份二十页需求文档压成五条要点给管理层。 |
| R-N24 | not | not_doc | 校对 | 24 | 校对这段两百字的产品说明，只列错别字和标点问题。 |
| R-N25 | not | not_data | 格式转换 | 24 | 把这个 CSV 转成 JSON，字段名保持原样。 |
| R-N26 | not | not_calc | 计算 | 25 | 帮我算一下 17 乘 23 再加 45 等于多少。 |
| R-N27 | not | not_long | 单线重构 | 119 | 把模块3 的订单服务在单条支线内重构：先拆出 repository 层，再补事务边界，把下单和退款的口径统一，加结构化日志和超时，最后跑本模块单测与集成测试。整个过程只在我们这一条线内，不涉及其他支线，也不共享任何契约或基线，改完直接发。 |
| R-N28 | not | not_long | 算法解释 | 111 | 详细推导快速排序平均 O(n log n)、最坏 O(n^2)：结合递归树说明每层划分代价，举一个具体数组演示划分过程，解释基准元素怎么选、什么输入会退化、随机化基准为什么改善期望，最后再对比归并排序，全程不要改任何代码。 |
| R-N29 | not | not_long | 产品构思 | 103 | 帮我头脑风暴一个面向教师的产品功能清单：按备课、授课、作业、家校沟通四段用户旅程分组，每组给五个功能点，每个功能点附三条优先级理由，并标出哪些适合先做 MVP。只要想法，不需要写代码，也不用和别的团队协同。 |
| R-N30 | not | not_long | 需求澄清 | 102 | 客户说想要更好的搜索，我不确定他要的是全文检索、筛选排序还是个性化推荐；帮我整理一份澄清问题清单，按「目标用户、使用场景、数据来源、性能预期、成功指标」分组，每项给两三个可选项，先别做方案也别拉别的团队。 |
