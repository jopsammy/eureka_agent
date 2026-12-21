# Cases: S1-generating-multiple-schemes

- total: 31  (trigger=16, not=15)
- ratio: 16/15

## Distribution Matrix

### by expected x len_bucket

| expected | short | medium | long | total |
|---|---|---|---|---|
| trigger | 4 | 10 | 2 | 16 |
| not | 10 | 4 | 1 | 15 |
| **total** | 14 | 14 | 3 | 31 |

### domains (29)

| domain | trigger | not | total |
|---|---|---|---|
| agent-rules | 0 | 1 | 1 |
| algorithm | 1 | 0 | 1 |
| architecture | 1 | 0 | 1 |
| auth | 1 | 0 | 1 |
| build-buy | 1 | 0 | 1 |
| caching | 1 | 0 | 1 |
| code | 0 | 1 | 1 |
| contract-adapt | 0 | 1 | 1 |
| decision | 2 | 0 | 2 |
| deployment | 1 | 0 | 1 |
| doc-format | 0 | 2 | 2 |
| execution | 0 | 1 | 1 |
| feature-design | 1 | 0 | 1 |
| ideation | 1 | 0 | 1 |
| lifestyle | 0 | 1 | 1 |
| messaging | 1 | 0 | 1 |
| migration | 1 | 0 | 1 |
| mock | 0 | 1 | 1 |
| product-direction | 1 | 0 | 1 |
| qa | 0 | 1 | 1 |
| requirements | 0 | 1 | 1 |
| roadmap | 1 | 0 | 1 |
| sales-ops | 0 | 1 | 1 |
| scheme-merge | 0 | 1 | 1 |
| state-mgmt | 0 | 1 | 1 |
| theory | 0 | 1 | 1 |
| tradeoff | 1 | 0 | 1 |
| ux | 1 | 0 | 1 |
| verification | 0 | 1 | 1 |

### by category

| category | expected | count |
|---|---|---|
| execution_multi | not | 3 |
| keyword_trap | not | 3 |
| approach_decided | not | 1 |
| avoid_premature | trigger | 1 |
| build_vs_buy | trigger | 1 |
| casual_chat | not | 1 |
| deployment_options | trigger | 1 |
| execution | not | 1 |
| exploration_band | trigger | 1 |
| intent_storm | trigger | 1 |
| long_exploration | trigger | 1 |
| migration_options | trigger | 1 |
| multiple_approaches | trigger | 1 |
| one_scheme_before_deadline | trigger | 1 |
| other_skill_agentsmd | not | 1 |
| other_skill_contract | not | 1 |
| other_skill_merge | not | 1 |
| other_skill_mock | not | 1 |
| other_skill_s0 | not | 1 |
| post_s0_path | trigger | 1 |
| pure_query | not | 1 |
| review_decided | trigger | 1 |
| route_comparison | trigger | 1 |
| selection_eval | trigger | 1 |
| self_check_premature | trigger | 1 |
| tradeoff_explore | trigger | 1 |
| two_way_choice | trigger | 1 |

## Case List

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| s1g-t01 | trigger | route_comparison | architecture | 108 | long | 要在单体继续演进还是拆微服务之间做选择，帮我出几套倾向明显不同的方案再对比，每套都要说明改造成本、上线风险、团队负担和后续演进空间，另外把每套方案在现有团队规模下的落地步骤和时间预估也列出来，方便我们开会时逐条讨论。 |
| s1g-t02 | trigger | exploration_band | feature-design | 28 | short | 这个新功能，帮我按保守、平衡、激进三种取向各出一套方案。 |
| s1g-t03 | trigger | avoid_premature | caching | 37 | medium | 我一开始就想用 Redis 做缓存，但你先别急着定，多给几个思路看看再选。 |
| s1g-t04 | trigger | multiple_approaches | auth | 42 | medium | 这个权限系统在 RBAC、ABAC、ReBAC 之间还没定，帮我一条条写出来看差别。 |
| s1g-t05 | trigger | selection_eval | messaging | 43 | medium | 消息队列选型，Kafka、RabbitMQ、Pulsar 都评估一下，各自给一套方案。 |
| s1g-t06 | trigger | post_s0_path | product-direction | 37 | medium | 目标和范围已经确认了，但落地走哪条路还没定，先给我几条能走的技术路再决定。 |
| s1g-t07 | trigger | tradeoff_explore | tradeoff | 35 | medium | 加缓存有本地缓存、分布式缓存、CDN 几种思路，各给一套看看怎么取舍。 |
| s1g-t08 | trigger | one_scheme_before_deadline | decision | 26 | short | 下周就要拍板，但手上只有一份方案，先帮我把备选补足。 |
| s1g-t09 | trigger | self_check_premature | decision | 36 | medium | 团队都想直接上方案 A，但我担心还没看过别的可能，先多给几个真实的思路。 |
| s1g-t10 | trigger | intent_storm | ideation | 11 | short | 先发散几个方向的想法。 |
| s1g-t11 | trigger | migration_options | migration | 33 | medium | 老系统迁移，停机、灰度、双写都可以考虑，三种做法都摊开看看差在哪。 |
| s1g-t12 | trigger | two_way_choice | algorithm | 31 | medium | A 和 B 我拿不准，你先别只给一个答案，两个方向都帮我展开。 |
| s1g-t13 | trigger | review_decided | ux | 38 | medium | 方案已经定下来了，上线前帮我从风险角度再审一遍，看看有没有更稳妥的替代走法。 |
| s1g-t14 | trigger | build_vs_buy | build-buy | 23 | short | 这块是自研还是买现成，两条路都论证一下再决定。 |
| s1g-t15 | trigger | deployment_options | deployment | 38 | medium | 部署方式还没定，单机、容器、Serverless 三条你都展开讲讲，我再挑。 |
| s1g-t16 | trigger | long_exploration | roadmap | 114 | long | 这个平台未来三年的技术路线，帮我从稳定性、成本和演进速度几个取向各出一套候选方案，不要只给一条，我想看看不同取向下的取舍差在哪，以及各自在什么条件下最划算，最好每套都给出关键假设、主要风险，以及在什么信号出现时应该切换到另一套。 |
| s1g-n01 | not | approach_decided | state-mgmt | 24 | short | 就用现有的 Redux，按文档把状态管理接进去。 |
| s1g-n02 | not | other_skill_s0 | requirements | 22 | short | 需求还很模糊，先帮我把需求理清楚再谈怎么做。 |
| s1g-n03 | not | other_skill_merge | scheme-merge | 57 | medium | 几套方案都看过了，帮我合并成一份定稿，逐条写清保留什么、放弃什么、为什么这么取舍，并说明不同方案各自适用什么场景。 |
| s1g-n04 | not | execution | execution | 111 | long | 方案定了，就按方案 B 开始写代码，先把数据层做完再写接口层，写完跑一遍现有单元测试和集成测试，确认没有回归再提交，遇到方案里没写清的细节就按现有代码风格补，不用再另出方案，如果有依赖库版本不一致就先统一到方案里写的版本。 |
| s1g-n05 | not | execution_multi | code | 27 | short | 这几个服务各写一套部署脚本，按现有模板复制改一下就行。 |
| s1g-n06 | not | casual_chat | lifestyle | 9 | short | 今天午餐吃什么好？ |
| s1g-n07 | not | pure_query | theory | 11 | short | 什么是 CAP 定理？ |
| s1g-n08 | not | execution_multi | qa | 24 | short | 这几个 bug 各写一个复现脚本，别动业务代码。 |
| s1g-n09 | not | execution_multi | sales-ops | 21 | short | 给这三种机型各出一份报价单，按去年模板填。 |
| s1g-n10 | not | other_skill_agentsmd | agent-rules | 25 | short | 给这个模块生成一份 AGENTS.md 规则文件。 |
| s1g-n11 | not | other_skill_mock | mock | 30 | medium | 真实接口还没好，先生成一套稳定的 Mock 给前端并行开发。 |
| s1g-n12 | not | other_skill_contract | contract-adapt | 21 | short | 契约改了字段，把下游模块的调用点适配一遍。 |
| s1g-n13 | not | keyword_trap | doc-format | 27 | short | 这份方案文档的排版有点乱，帮我统一一下标题和段落格式。 |
| s1g-n14 | not | keyword_trap | verification | 41 | medium | 帮我比较一下 v1.2 和 v1.3 的 release notes 有什么不同。 |
| s1g-n15 | not | keyword_trap | doc-format | 31 | medium | 这三套方案的差异我已经列好了，帮我按不同维度整理成一页对照表。 |
