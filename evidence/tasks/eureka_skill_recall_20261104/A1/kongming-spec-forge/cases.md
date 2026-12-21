# Cases: kongming-spec-forge

- total: 31  (trigger=16, not=15)
- ratio: 16/15

## Distribution Matrix

### by expected x len_bucket

| expected | short | medium | long | total |
|---|---|---|---|---|
| trigger | 2 | 11 | 3 | 16 |
| not | 7 | 6 | 2 | 15 |
| **total** | 9 | 17 | 5 | 31 |

### domains (26)

| domain | trigger | not | total |
|---|---|---|---|
| agent-rules | 0 | 1 | 1 |
| api | 0 | 1 | 1 |
| api-design | 1 | 0 | 1 |
| architecture | 2 | 0 | 2 |
| code-edit | 0 | 2 | 2 |
| config | 0 | 1 | 1 |
| contract-adaptation | 0 | 1 | 1 |
| coordination | 1 | 0 | 1 |
| data-format | 0 | 1 | 1 |
| data-ops | 2 | 0 | 2 |
| decision | 0 | 1 | 1 |
| devops | 0 | 2 | 2 |
| docs | 0 | 1 | 1 |
| engineering-process | 1 | 0 | 1 |
| feature-dev | 1 | 0 | 1 |
| frontend | 0 | 1 | 1 |
| incident-response | 1 | 0 | 1 |
| knowledge-management | 1 | 0 | 1 |
| language | 0 | 1 | 1 |
| legacy-migration | 1 | 0 | 1 |
| lifestyle | 0 | 1 | 1 |
| open-source-integration | 1 | 0 | 1 |
| ops-coordination | 1 | 0 | 1 |
| program-management | 1 | 0 | 1 |
| project-planning | 1 | 0 | 1 |
| standards | 1 | 1 | 2 |

### by category

| category | expected | count |
|---|---|---|
| cross_source_alignment | trigger | 2 |
| irreversible | trigger | 2 |
| keyword_trap | not | 2 |
| multi_checkpoint | trigger | 2 |
| process_design | trigger | 2 |
| bulk_translation | not | 1 |
| casual_chat | not | 1 |
| coordination | trigger | 1 |
| cross_section_reentry | trigger | 1 |
| cross_source_conflict | trigger | 1 |
| delegation | trigger | 1 |
| few_field_rename | not | 1 |
| format_conversion | not | 1 |
| high_cost_reversible | trigger | 1 |
| hotfix | not | 1 |
| mechanical_copy | not | 1 |
| multi_branch | trigger | 1 |
| other_skill_adapt | not | 1 |
| other_skill_agentsmd | not | 1 |
| other_skill_merge | not | 1 |
| pure_query | not | 1 |
| shared_device_window | trigger | 1 |
| shared_write_surface | trigger | 1 |
| single_action | not | 1 |
| single_file_edit | not | 1 |
| translation | not | 1 |

## Case List

| id | expected | category | domain | len | bucket | task |
|---|---|---|---|---|---|---|
| ksf-t01 | trigger | multi_checkpoint | legacy-migration | 76 | medium | 把整个鉴权模块从 Python 2 迁到 Python 3，涉及 40 多个文件、三个服务，一步改完风险太大，要分批落地，每一批都能退回上一个可用状态。 |
| ksf-t02 | trigger | cross_source_alignment | api-design | 54 | medium | 新的微服务 API 契约要同时满足前端、后端、数据三方，而三方现在的字段口径互相冲突，需要拉齐后再各自开发。 |
| ksf-t03 | trigger | shared_write_surface | feature-dev | 111 | long | 渲染层、主进程、桥接层要一起改，多个子任务同时进行，还共用同一份配置 schema 和同一个公共类型文件，谁动哪块、冲突了如何退回、各段验收标准都得事先定清楚，否则并行做完很可能对不上，各段各自可回退的边界也要一并划出来。 |
| ksf-t04 | trigger | process_design | engineering-process | 37 | medium | 梳理公司级发布治理制度：谁能批准线上变更、例外如何申请、出现争议由谁仲裁。 |
| ksf-t05 | trigger | multi_checkpoint | project-planning | 34 | medium | 未来三周的数据重构切成四个里程碑，每到一个里程碑都要有可验收的产物。 |
| ksf-t06 | trigger | irreversible | data-ops | 35 | medium | 要对线上用户表做结构性破坏变更，动手前必须把回退方案和风险面评估清楚。 |
| ksf-t07 | trigger | delegation | program-management | 62 | medium | 一个跨三端的大改要拆成若干工程子项目，分给不同小组，并定义清楚各组之间的接口、交付顺序和联调节点，避免各自做完才发现接不上。 |
| ksf-t08 | trigger | cross_source_alignment | open-source-integration | 29 | short | 三个开源项目要合到一个平台，先弄清接口边界和会打架的地方。 |
| ksf-t09 | trigger | cross_source_conflict | knowledge-management | 46 | medium | 同一批业务规则在 Excel、旧文档和代码里写法不一致，需要定出以哪个来源为准以及如何统一。 |
| ksf-t10 | trigger | process_design | standards | 38 | medium | 三个团队共用的服务命名和目录现在各搞一套，需要定一套统一规范并划清由谁维护。 |
| ksf-t11 | trigger | irreversible | incident-response | 41 | medium | 生产订单的间歇性故障横跨五个服务，修复要分灰度批次逐步放量，并保留随时回退的能力。 |
| ksf-t12 | trigger | multi_branch | architecture | 23 | short | 三个消息队列候选并行评估，再定选型和迁移步骤。 |
| ksf-t13 | trigger | high_cost_reversible | data-ops | 43 | medium | 一次涉及千万行数据的历史回填，耗时很长但可以重跑，需要安排分批、限流、校验和中断续跑。 |
| ksf-t14 | trigger | coordination | ops-coordination | 116 | long | 组织一次跨部门数据迁移演练，运维、DBA、业务方都要参与，需要提前编排好各团队的时间窗口、依赖顺序、成功与失败判据，以及一旦中途出错由谁负责回退到哪个已知安全点，还要确定演练脚本由谁维护、观测指标由谁汇总、异常时按什么顺序通知到人。 |
| ksf-t15 | trigger | cross_section_reentry | architecture | 109 | long | 这个底层改造预计做两周，中途会换人接手，需要让每一个步骤都能独立交接、断点续做，并且任何时刻停下来都处在一个可验证的状态，而不是卡在一半没人能接；交接文档要写清当前进度、已知风险与下一步入口，接手的人照着就能继续推进。 |
| ksf-t16 | trigger | shared_device_window | coordination | 68 | medium | 自动化测试的机器只有一台，几套流水线的时间窗会重叠，需要决定错峰顺序、排队等待规则，以及某套跑失败后如何只重跑失败的那一套而不影响别人。 |
| ksf-n01 | not | single_action | devops | 27 | short | 运行一下 npm run build 看看有没有报错。 |
| ksf-n02 | not | single_file_edit | code-edit | 21 | short | 把这个函数里的变量 from 改成 to。 |
| ksf-n03 | not | hotfix | code-edit | 14 | short | 这行代码少了个分号，加回去。 |
| ksf-n04 | not | casual_chat | lifestyle | 18 | short | 最近工作好累啊，有什么放松的建议吗？ |
| ksf-n05 | not | pure_query | frontend | 44 | medium | React 的 useEffect 和 useLayoutEffect 到底有什么区别？ |
| ksf-n06 | not | translation | language | 17 | short | 把这句话翻译成英文：今天天气很好。 |
| ksf-n07 | not | format_conversion | data-format | 18 | short | 把这个 CSV 文件转成 JSON。 |
| ksf-n08 | not | mechanical_copy | config | 29 | short | 把同一份配置复制到十个环境目录，顺便删掉里面旧的备份文件。 |
| ksf-n09 | not | bulk_translation | docs | 101 | long | 把这份两百页的产品手册全文翻译成日文，术语统一沿用去年那份术语表，专有名词不要自行发挥，格式尽量保持和原文一致，译文要读起来自然，术语表里没有的词按上下文直译，整本翻完通读一遍后直接放到约定的输出目录。 |
| ksf-n10 | not | few_field_rename | api | 51 | medium | 把 API 响应里的 user_name 字段改名为 username，前后端各改一处，留意先后顺序。 |
| ksf-n11 | not | keyword_trap | standards | 50 | medium | 按现有的命名规范把这个文件重命名一下：user_helper.py 改成 user_util.py。 |
| ksf-n12 | not | keyword_trap | devops | 36 | medium | 这两个测试脚本并行跑，哪个先挂就回退到上一个 commit 再看看日志。 |
| ksf-n13 | not | other_skill_agentsmd | agent-rules | 38 | medium | 给这个模块生成一份 AGENTS.md 规则文件，写清楚可写范围和禁止依赖。 |
| ksf-n14 | not | other_skill_merge | decision | 32 | medium | 把手上这几份候选方案合并成一份定稿，逐条写清保留什么、放弃什么。 |
| ksf-n15 | not | other_skill_adapt | contract-adaptation | 115 | long | 契约里的字段刚改完，把下游模块里所有用到这个字段的调用点照着新签名改一遍，缺参数的地方补上默认值，类型不匹配的把窄类型放宽到新类型，改完把现有单元测试和集成测试都跑一遍确认没有漏改，碰到拿不准的就照着同仓库里已经改好的其他模块抄。 |
