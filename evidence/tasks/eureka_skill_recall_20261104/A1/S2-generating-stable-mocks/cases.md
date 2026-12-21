# Cases: S2-generating-stable-mocks

- total: 31  (trigger=16, not=15)
- ratio: 16/15

## Distribution Matrix

### by expected x len_bucket

| expected | short | medium | long | total |
|---|---|---|---|---|
| trigger | 5 | 9 | 2 | 16 |
| not | 8 | 6 | 1 | 15 |
| **total** | 13 | 15 | 3 | 31 |

### domains (29)

| domain | trigger | not | total |
|---|---|---|---|
| agent-rules | 0 | 1 | 1 |
| code-edit | 0 | 1 | 1 |
| contract | 1 | 0 | 1 |
| contract-change | 0 | 1 | 1 |
| contract-design | 0 | 1 | 1 |
| contract-test | 1 | 0 | 1 |
| coordination | 1 | 0 | 1 |
| data | 1 | 0 | 1 |
| debt-scan | 0 | 1 | 1 |
| descriptive | 2 | 0 | 2 |
| fixture-format | 0 | 1 | 1 |
| frontend-backend | 1 | 0 | 1 |
| integration | 1 | 0 | 1 |
| integration-done | 0 | 1 | 1 |
| lifestyle | 0 | 1 | 1 |
| mock-edit | 0 | 1 | 1 |
| mock-query | 0 | 1 | 1 |
| multi-team | 1 | 0 | 1 |
| parallel-pivot | 1 | 0 | 1 |
| pivot | 1 | 0 | 1 |
| scheme-gen | 0 | 1 | 1 |
| scheme-merge | 0 | 1 | 1 |
| shared-consumer | 1 | 0 | 1 |
| switch | 1 | 0 | 1 |
| testing-cmd | 0 | 1 | 1 |
| theory | 0 | 1 | 1 |
| third-party | 2 | 0 | 2 |
| third-party-callback | 1 | 0 | 1 |
| throwaway | 0 | 1 | 1 |

### by category

| category | expected | count |
|---|---|---|
| keyword_trap | not | 3 |
| descriptive_pain | trigger | 2 |
| stub_wording | trigger | 2 |
| avoid_divergence | trigger | 1 |
| avoid_inventing_short | trigger | 1 |
| casual_chat | not | 1 |
| contract_frozen | trigger | 1 |
| contract_test | trigger | 1 |
| impl_not_ready | trigger | 1 |
| impl_ready | not | 1 |
| integration_stub | trigger | 1 |
| no_contract | not | 1 |
| other_skill_agentsmd | not | 1 |
| other_skill_debt | not | 1 |
| other_skill_generate | not | 1 |
| other_skill_merge | not | 1 |
| other_skill_s7_mock_regen | not | 1 |
| parallel_pivot_long | trigger | 1 |
| pre_generated | trigger | 1 |
| pure_query | not | 1 |
| shared_consumer | trigger | 1 |
| single_command | not | 1 |
| single_file_edit | not | 1 |
| stable_pivot_not_temp | trigger | 1 |
| switch_boundary | trigger | 1 |
| temp_fake_data | not | 1 |
| third_party_short | trigger | 1 |

## Case List

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| s2-t01 | trigger | impl_not_ready | frontend-backend | 32 | medium | 后端接口还没写，前端要并行开发，先给一套稳定替身，让前端不用等。 |
| s2-t02 | trigger | contract_frozen | contract | 36 | medium | 契约冻结了，前后端同时开工，后端服务还没好，给前端一套按契约来的假数据。 |
| s2-t03 | trigger | avoid_divergence | multi-team | 39 | medium | 几个小组各自脑补接口返回，字段口径都不一致，帮我统一成一套大家共用的稳定替身。 |
| s2-t04 | trigger | pre_generated | data | 26 | short | 按这份数据契约预生成一批 Mock 数据给下游联调。 |
| s2-t05 | trigger | stable_pivot_not_temp | pivot | 41 | medium | 不要临时造几条假数据糊弄，我要一套上线后能直接换成真接口、不用改调用方的稳定替身。 |
| s2-t06 | trigger | stub_wording | third-party-callback | 32 | medium | 给支付回调做一份仿真服务，按契约固定返回，别让三个小组各写一份。 |
| s2-t07 | trigger | stub_wording | third-party | 32 | medium | 第三方支付沙箱还没给，先按接口契约做个桩，返回结构和真接口一致。 |
| s2-t08 | trigger | descriptive_pain | descriptive | 47 | medium | 后端下周才好，接口文档已经定稿，前端这周就得对着写，三个小组还都等着同一套返回，不能各写各的。 |
| s2-t09 | trigger | descriptive_pain | descriptive | 105 | long | 订单服务还要两周才联调，测试和前端都在等同一套接口行为，现在每个人手搓一份假数据，返回的字段和边界情况都对不上，联调时来回扯皮，帮我按契约统一成一套能共享、能验证的稳定返回，上线时再整体切换过去，不用改调用方。 |
| s2-t10 | trigger | switch_boundary | switch | 42 | medium | 真实接口快上线了，现在这套假数据要能一行切换到真服务、不改调用方，按契约先给我一套。 |
| s2-t11 | trigger | contract_test | contract-test | 29 | short | 契约测试需要一套固定的响应集，真实服务还没好，按契约生成。 |
| s2-t12 | trigger | integration_stub | integration | 26 | short | 集成测试要跑，依赖服务没就绪，按契约来一套稳定返回。 |
| s2-t13 | trigger | shared_consumer | shared-consumer | 31 | medium | 三个消费方都要用同一个上游，真接口没好，出一套共享的稳定替身。 |
| s2-t14 | trigger | third_party_short | third-party | 20 | short | 第三方接口沙箱没给，按契约做个稳定替身。 |
| s2-t15 | trigger | parallel_pivot_long | parallel-pivot | 104 | long | 契约已经冻结并通过校验，但订单、库存两个真实服务至少还要两周才能联调，期间前端、测试、另一个后端小组都要并行推进，不能各自手搓假数据导致口径漂移，帮我基于契约生成一套可替换、可验证的稳定替身作为并行开发支点。 |
| s2-t16 | trigger | avoid_inventing_short | coordination | 20 | short | 别让每个分支各自脑补接口，给一套统一的。 |
| s2-n01 | not | impl_ready | integration-done | 108 | long | 接口已经上线并且在测试环境稳定运行两周了，吞吐和错误率都达标，让前端直接接真实服务联调就行，不用再准备任何假数据，也不用再维护一套同步的返回，之前那套临时的返回可以删掉了，联调中遇到问题直接找后端同事实时看日志定位。 |
| s2-n02 | not | no_contract | contract-design | 46 | medium | 接口契约还没定，字段、错误码、分页方式都还在讨论，先把接口设计清楚并冻结，之后才谈得上别的。 |
| s2-n03 | not | casual_chat | lifestyle | 8 | short | 晚上吃点什么好？ |
| s2-n04 | not | pure_query | theory | 12 | short | 什么是 mock 测试？ |
| s2-n05 | not | single_command | testing-cmd | 6 | short | 跑一下测试。 |
| s2-n06 | not | other_skill_agentsmd | agent-rules | 42 | medium | 给这个模块生成一份 AGENTS.md 规则文件，写清可写范围、禁止依赖和命名约束。 |
| s2-n07 | not | other_skill_s7_mock_regen | contract-change | 31 | medium | 契约变更后，判断哪些现有的 Mock 要重生成、哪些分支要停。 |
| s2-n08 | not | single_file_edit | code-edit | 24 | short | 把变量 retry 改成 retryCount。 |
| s2-n09 | not | other_skill_generate | scheme-gen | 17 | short | 需求定了，帮我出三套实现方案对比。 |
| s2-n10 | not | other_skill_merge | scheme-merge | 19 | short | 几套候选方案都在，帮我合并成一份定稿。 |
| s2-n11 | not | keyword_trap | mock-edit | 52 | medium | 把现有的这个 Mock 类里的字段名统一改一下，加上 createdAt 并把旧字段删掉，别改返回结构。 |
| s2-n12 | not | keyword_trap | mock-query | 36 | medium | 解释一下这套 Mock 框架怎么配置、怎么切换数据源、支持哪些匹配规则。 |
| s2-n13 | not | other_skill_debt | debt-scan | 18 | short | 扫描一下这个项目的技术债，列个清单。 |
| s2-n14 | not | keyword_trap | fixture-format | 41 | medium | 把这个测试文件里已有的假数据整理成一张表格，按字段名和示例值两列排好，方便我核对。 |
| s2-n15 | not | temp_fake_data | throwaway | 24 | short | 随便造几条假数据先把页面填满看看效果，用完就扔。 |
