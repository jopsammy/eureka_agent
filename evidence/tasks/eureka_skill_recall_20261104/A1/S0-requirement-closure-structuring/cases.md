# Cases: S0-requirement-closure-structuring

- total: 31  (trigger=16, not=15)
- ratio: 16/15

## Distribution Matrix

### by expected x len_bucket

| expected | short | medium | long | total |
|---|---|---|---|---|
| trigger | 2 | 12 | 2 | 16 |
| not | 8 | 5 | 2 | 15 |
| **total** | 10 | 17 | 4 | 31 |

### domains (31)

| domain | trigger | not | total |
|---|---|---|---|
| agent-rules | 0 | 1 | 1 |
| alignment | 1 | 0 | 1 |
| architecture-query | 0 | 1 | 1 |
| clear-req | 0 | 1 | 1 |
| client-comms | 1 | 0 | 1 |
| cluster | 1 | 0 | 1 |
| code-edit | 0 | 1 | 1 |
| code-exec | 0 | 1 | 1 |
| contract-adapt | 0 | 1 | 1 |
| doc-format | 0 | 1 | 1 |
| ideation | 1 | 0 | 1 |
| language | 0 | 1 | 1 |
| lifestyle | 0 | 1 | 1 |
| migration | 1 | 0 | 1 |
| mock | 0 | 1 | 1 |
| outsourcing | 1 | 0 | 1 |
| prioritization | 1 | 0 | 1 |
| product | 1 | 0 | 1 |
| refactor | 1 | 0 | 1 |
| reliability | 1 | 0 | 1 |
| reporting | 1 | 0 | 1 |
| reporting-summary | 0 | 1 | 1 |
| requirements-conflict | 1 | 0 | 1 |
| scheme-gen | 0 | 1 | 1 |
| scheme-merge | 0 | 1 | 1 |
| scope | 1 | 0 | 1 |
| security | 1 | 0 | 1 |
| stakeholder | 1 | 0 | 1 |
| team-dispatch | 1 | 0 | 1 |
| testing | 0 | 1 | 1 |
| topology-split | 0 | 1 | 1 |

### by category

| category | expected | count |
|---|---|---|
| implicit_proceed | trigger | 3 |
| ambiguous_scope | trigger | 1 |
| casual_chat | not | 1 |
| clear_execution | not | 1 |
| clear_requirement | not | 1 |
| closed_structuring | not | 1 |
| cluster_drift | trigger | 1 |
| conflicting_asks | trigger | 1 |
| entry_closure_gate | trigger | 1 |
| hidden_gaps | trigger | 1 |
| incomplete_brief | trigger | 1 |
| keyword_trap | not | 1 |
| missing_success | trigger | 1 |
| other_skill_agentsmd | not | 1 |
| other_skill_contract | not | 1 |
| other_skill_merge | not | 1 |
| other_skill_mock | not | 1 |
| other_skill_s3 | not | 1 |
| other_skill_schemes | not | 1 |
| pure_query | not | 1 |
| requirements_conflict | trigger | 1 |
| single_command | not | 1 |
| single_file_edit | not | 1 |
| stakeholder_gap | trigger | 1 |
| translation | not | 1 |
| unclear_acceptance | trigger | 1 |
| vague_intent | trigger | 1 |
| vague_request | trigger | 1 |
| vague_user_story | trigger | 1 |

## Case List

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| s0-t01 | trigger | vague_request | product | 39 | medium | 客户说想要一个更好用的搜索，但没说清楚要搜什么、怎么算好，先帮我把需求理清楚。 |
| s0-t02 | trigger | conflicting_asks | stakeholder | 41 | medium | 老板要快，客户要全，预算又紧，这个新功能的真实需求和优先级到底是什么，先帮我理清。 |
| s0-t03 | trigger | ambiguous_scope | scope | 107 | long | 我们要给运营做一个数据看板，但范围一直说不清，先明确到底要展示哪些指标、给谁看、刷新频率多高、和现有报表什么关系、做到什么程度算完成，把目标和怎么算验收通过定下来，并把这些指标的口径和数据来源也一并写清，再谈实现。 |
| s0-t04 | trigger | implicit_proceed | migration | 46 | medium | 我们想下个迭代就给系统加多租户，你直接排期开做吧，不过隔离到什么程度、老数据怎么迁还没人定。 |
| s0-t05 | trigger | hidden_gaps | reliability | 106 | long | 这个季度想提升系统稳定性，但具体提升到什么程度、用什么指标衡量、哪些系统算在内、哪些历史包袱先不管，团队里没人说得清，先把需求拆明白，把目标、范围和验收口径都定下来，别急着上方案，否则做出来也没法判断算不算达标。 |
| s0-t06 | trigger | entry_closure_gate | team-dispatch | 54 | medium | 领导把这个任务丢给我，目标和硬性限制都写全了，但还有几个关键未决项没列，让我先判断能不能往下面几个组派下去。 |
| s0-t07 | trigger | vague_intent | ideation | 44 | medium | 我有个想法，想让 App 更个性化，但还只是个模糊的念头，先帮我把真正想要的东西问清楚。 |
| s0-t08 | trigger | requirements_conflict | requirements-conflict | 47 | medium | 既要离线可用又要秒级实时同步，实时口径和离线冲突怎么裁决还没定，先帮我把真实约束和冲突理出来。 |
| s0-t09 | trigger | implicit_proceed | refactor | 44 | medium | 这个重构越聊越大，你直接按现在说的动手吧，但我心里也没底核心到底做哪些、哪些不该算进来。 |
| s0-t10 | trigger | stakeholder_gap | alignment | 41 | medium | 产品、运营、开发对这次改版的理解各不相同，先统一成一份能对齐的需求，再讨论怎么做。 |
| s0-t11 | trigger | missing_success | reporting | 29 | short | 自动化报表做到什么程度算成功没人说清，先把成功标准列出来。 |
| s0-t12 | trigger | unclear_acceptance | outsourcing | 37 | medium | 外包团队要接手这个模块，需求还没写清验收口径，先整理成可验收的结构化需求。 |
| s0-t13 | trigger | incomplete_brief | client-comms | 92 | medium | 这是客户发来的一封写得很含糊的邮件，想让我评估能不能做，先从中把真实需求、隐含前提和没写出来的缺口提炼出来，再判断哪些需要回去确认，哪些可以直接基于现有信息推进，别一上来就报价或排期。 |
| s0-t14 | trigger | implicit_proceed | prioritization | 49 | medium | 资源就这么点，你先把性能优化和功能扩展都排进这个迭代，但我还没想清楚哪些其实必须先做、哪些可以砍。 |
| s0-t15 | trigger | cluster_drift | cluster | 71 | medium | 把跨簇委派的简报往下一层转时，原本的验收标准是订单延迟低于 200 毫秒，转述完变成“延迟尽量低”，先把这处漂移和漏掉的未决项对齐再继续分派。 |
| s0-t16 | trigger | vague_user_story | security | 25 | short | 用户只说要“更安全”，具体要求和合规标准都不清楚。 |
| s0-n01 | not | clear_execution | code-exec | 28 | short | 把这个函数的返回值从数组改成对象，并同步更新所有调用方。 |
| s0-n02 | not | casual_chat | lifestyle | 16 | short | 今天开会好累，推荐个放松的办法。 |
| s0-n03 | not | pure_query | architecture-query | 9 | short | 什么是多租户架构？ |
| s0-n04 | not | clear_requirement | clear-req | 65 | medium | 需求已经很明确：给登录页加一个忘记密码链接，点击后跳到重置页，重置页复用现有的短信验证流程，不需要再额外加确认弹窗，按这个做就行。 |
| s0-n05 | not | other_skill_agentsmd | agent-rules | 37 | medium | 给这个模块生成一份 AGENTS.md 规则文件，写清可写范围和禁止依赖。 |
| s0-n06 | not | other_skill_schemes | scheme-gen | 108 | long | 需求已经写清楚并且冻结了，目标、范围、验收标准都齐备，现在帮我出三套实现方案，从性能、成本和维护性三个维度做对比，最后给个推荐，顺便把每套方案的落地风险和大致工期也标出来，再说明各自适用的场景，方便我拿去和团队评审。 |
| s0-n07 | not | other_skill_merge | scheme-merge | 16 | short | 把这几套候选方案合并成一份定稿。 |
| s0-n08 | not | other_skill_mock | mock | 30 | medium | 真实接口还没好，先生成一套稳定的 Mock 给前端并行开发。 |
| s0-n09 | not | other_skill_contract | contract-adapt | 114 | long | 契约里的字段刚改完，把下游所有模块的调用点照着新签名适配一遍，缺参数的补默认值，类型不匹配的放宽类型，改完把现有单测和集成测试都跑一遍确认没漏，碰到拿不准的就参照同仓库里已经改好的其他模块做，改完把变更点和风险一并记进变更记录。 |
| s0-n10 | not | other_skill_s3 | topology-split | 44 | medium | 分支简报已经闭合、需求也定死了，直接按依赖把系统拆成模块、排出 DAG 和并行分组就行。 |
| s0-n11 | not | single_command | testing | 12 | short | 跑一下测试看看有没有挂。 |
| s0-n12 | not | single_file_edit | code-edit | 11 | short | 把变量 a 改成 b。 |
| s0-n13 | not | translation | language | 17 | short | 把这句话翻译成英文：今天天气很好。 |
| s0-n14 | not | keyword_trap | doc-format | 28 | short | 需求文档的标题层级有点乱，帮我把标题格式统一成三级结构。 |
| s0-n15 | not | closed_structuring | reporting-summary | 32 | medium | 需求已经很清楚了，帮我把它整理成一张结构化摘要表，方便贴进周报。 |
