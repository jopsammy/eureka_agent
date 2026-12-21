# Cases: S1-merging-schemes

- total: 31  (trigger=16, not=15)
- ratio: 16/15

## Distribution Matrix

### by expected x len_bucket

| expected | short | medium | long | total |
|---|---|---|---|---|
| trigger | 3 | 11 | 2 | 16 |
| not | 6 | 8 | 1 | 15 |
| **total** | 9 | 19 | 3 | 31 |

### domains (30)

| domain | trigger | not | total |
|---|---|---|---|
| agent-rules | 0 | 1 | 1 |
| cluster | 1 | 0 | 1 |
| conflict | 1 | 0 | 1 |
| conflict-block | 1 | 0 | 1 |
| consensus | 1 | 0 | 1 |
| contract | 1 | 0 | 1 |
| contract-adapt | 0 | 1 | 1 |
| contract-freeze | 1 | 0 | 1 |
| convergence | 1 | 0 | 1 |
| decision | 1 | 1 | 2 |
| decision-record | 0 | 1 | 1 |
| doc-format | 0 | 1 | 1 |
| doc-merge | 0 | 1 | 1 |
| execution | 0 | 1 | 1 |
| exploration | 1 | 0 | 1 |
| legal-merge | 0 | 1 | 1 |
| lifestyle | 0 | 1 | 1 |
| mock | 0 | 1 | 1 |
| orchestration | 1 | 0 | 1 |
| partial-merge | 1 | 0 | 1 |
| requirements | 0 | 1 | 1 |
| review | 1 | 0 | 1 |
| review-single | 0 | 1 | 1 |
| risk-conflict | 1 | 0 | 1 |
| scheme-gen | 0 | 1 | 1 |
| stakeholder | 1 | 0 | 1 |
| testing | 0 | 1 | 1 |
| theory | 0 | 1 | 1 |
| tradeoff | 1 | 0 | 1 |
| weighing | 1 | 0 | 1 |

### by category

| category | expected | count |
|---|---|---|
| keyword_trap | not | 3 |
| casual_chat | not | 1 |
| cluster_tsl | trigger | 1 |
| compare_only | not | 1 |
| conflict_adjudicate | trigger | 1 |
| consensus | trigger | 1 |
| converge | trigger | 1 |
| converge_after_explore | trigger | 1 |
| converge_short | trigger | 1 |
| downstream_needs_one | trigger | 1 |
| execution_orchestration | trigger | 1 |
| final_selection | trigger | 1 |
| finalize_contract | trigger | 1 |
| hard_block | trigger | 1 |
| hard_block_long | trigger | 1 |
| other_skill_agentsmd | not | 1 |
| other_skill_contract | not | 1 |
| other_skill_generate | not | 1 |
| other_skill_mock | not | 1 |
| other_skill_s0 | not | 1 |
| partial_merge | trigger | 1 |
| pure_query | not | 1 |
| single_command | not | 1 |
| single_scheme_execute | not | 1 |
| single_scheme_review | not | 1 |
| stakeholder_consensus | trigger | 1 |
| tradeoff_selection | trigger | 1 |
| weighing | trigger | 1 |
| write_adr | not | 1 |

## Case List

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| s1m-t01 | trigger | final_selection | decision | 53 | medium | 三套方案都评审过了，各有各的道理，现在要定一套进契约冻结，帮我逐条比较后融合定稿，并写清保留和放弃的理由。 |
| s1m-t02 | trigger | tradeoff_selection | tradeoff | 48 | medium | A 偏性能、B 偏成本、C 偏可维护，单独看都不错，帮我逐条取舍后定一套，并说明为什么最终选它。 |
| s1m-t03 | trigger | conflict_adjudicate | conflict | 49 | medium | 两套方案在数据模型上根本冲突，一个要强一致一个要最终一致，帮我判断能不能融合，不行就退回重新分叉。 |
| s1m-t04 | trigger | converge | convergence | 40 | medium | 几套候选的对比表在这，性能、成本、风险都列了，帮我收束成一个能往下走的最终方案。 |
| s1m-t05 | trigger | downstream_needs_one | contract | 36 | medium | 要开始拆模块了，得先定方案，把这几个候选合并成一份能作为拆分输入的定稿。 |
| s1m-t06 | trigger | consensus | consensus | 40 | medium | 几个团队各自支持不同方案，谁也说服不了谁，帮我做共识分析、定最终方向并说明取舍。 |
| s1m-t07 | trigger | weighing | weighing | 31 | medium | 这几种做法各有优劣，帮我权衡后选一个并写清为什么放弃另外几个。 |
| s1m-t08 | trigger | converge_after_explore | exploration | 36 | medium | 想法发散完了，现在该收一收，把可行的几条合到一条路上，形成可执行的方案。 |
| s1m-t09 | trigger | hard_block | conflict-block | 20 | short | 两派意见完全相反，是本质冲突还是能折中？ |
| s1m-t10 | trigger | finalize_contract | contract-freeze | 34 | medium | 契约冻结前必须定方案，把这几个候选收束成唯一定稿，否则下游没法开工。 |
| s1m-t11 | trigger | cluster_tsl | cluster | 32 | medium | 集群里两条支线各推一套，帮我在集群语境下收束定方向并出冲突清单。 |
| s1m-t12 | trigger | partial_merge | partial-merge | 38 | medium | 这几套只有部分可取，帮我把各自好的部分合起来形成最终方案，去掉不合适的设计。 |
| s1m-t13 | trigger | converge_short | review | 15 | short | 这几条都能用，帮我拍板走哪条。 |
| s1m-t14 | trigger | stakeholder_consensus | stakeholder | 106 | long | 产品倾向 A、工程倾向 B、运维倾向 C，三套都能跑通但各有代价：A 上线快但维护贵，B 稳但工期长，C 灵活但学习成本高。现在要在下周拍板前把共识分析、逐条取舍和风险都做完，输出一份能直接进契约冻结的最终方案。 |
| s1m-t15 | trigger | execution_orchestration | orchestration | 29 | short | 几个实现方向都能跑，但差异说不清，下周要定一个进执行编排。 |
| s1m-t16 | trigger | hard_block_long | risk-conflict | 114 | long | 两套方案在权限模型和部署形态上互相排斥：一套要求细粒度属主授权、必须上多租户，另一套要求扁平角色、坚持单租户部署，强行合并会引入不可接受的安全和运维风险。帮我判断这是不是本质冲突、是否应该硬阻断并退回重新分叉，同时给出冲突清单。 |
| s1m-n01 | not | other_skill_generate | scheme-gen | 32 | medium | 需求已经定了，帮我出三套候选实现，先不选，我要先看看有哪些做法。 |
| s1m-n02 | not | other_skill_s0 | requirements | 24 | short | 需求还很模糊，先帮我把需求和边界理清楚再谈方案。 |
| s1m-n03 | not | single_scheme_execute | execution | 35 | medium | 就按已经定下来的这个方案做，先写数据层再写接口层，不用再比较其他做法。 |
| s1m-n04 | not | single_scheme_review | review-single | 38 | medium | 这个方案帮我看下有没有漏洞、边界情况漏没漏、风险大不大，给点具体的改进意见。 |
| s1m-n05 | not | casual_chat | lifestyle | 9 | short | 周末去哪玩比较好？ |
| s1m-n06 | not | pure_query | theory | 15 | short | 什么是架构决策记录（ADR）？ |
| s1m-n07 | not | single_command | testing | 7 | short | 把测试跑一遍。 |
| s1m-n08 | not | other_skill_agentsmd | agent-rules | 42 | medium | 给这个模块生成一份 AGENTS.md 规则文件，写清可写范围、禁止依赖和命名约束。 |
| s1m-n09 | not | other_skill_mock | mock | 33 | medium | 真实接口还没好，先按契约生成一套稳定的 Mock 给前端并行开发。 |
| s1m-n10 | not | other_skill_contract | contract-adapt | 108 | long | 契约里的字段刚改完，把下游模块里所有用到这个字段的调用点照着新签名适配一遍，缺参数的补默认值，类型不匹配的放宽到新类型，改完把现有单元测试和集成测试都跑一遍确认没漏改，碰到拿不准的就参照同仓库里已经改好的其他模块做。 |
| s1m-n11 | not | keyword_trap | doc-merge | 30 | medium | 帮我把这几套方案的文档合并成一个 PDF，按章节顺序拼起来。 |
| s1m-n12 | not | keyword_trap | doc-format | 28 | short | 把这几个候选方案的标题格式统一成三级结构，方便放进模板。 |
| s1m-n13 | not | compare_only | decision | 24 | short | 帮我做个候选对比表，先不拍板，我要拿去开会讨论。 |
| s1m-n14 | not | write_adr | decision-record | 36 | medium | 这个方案已经定了，帮我写一份 ADR 记录决策背景、取舍理由和后续影响。 |
| s1m-n15 | not | keyword_trap | legal-merge | 65 | medium | 把两份合同合并成一份，条款冲突的地方先标出来给我确认，数字、日期和违约条款一个字都不要改，合并完再通读一遍看有没有漏页或前后矛盾。 |
