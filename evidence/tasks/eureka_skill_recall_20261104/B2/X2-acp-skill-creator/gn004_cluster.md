# X2-acp-skill-creator — GN-004 聚集性专项审查记录

## GN-004 聚集性专项审查（基线前）

- 拉起方式：叶以 `task(subagent_type="GN-004")` 独立拉起（非自审）
- 轮次 1（首审）：
  - task_id：`ses_e4db76a77ffebOWD5bcYUOM1eq`
  - 结论：**阻断** — HARD-1 T08↔T14 同模板换词（「X 该不该/值得做成技能，还是 Y 就够了」）；另 S-9 T03/T16 近重复、S-4 弱锚点、S-5 缺反证。
  - 处置：重写 T14 为「多技能触发边界拆分」、T16 改为「质量回归抽检」、T07 补「技能」锚点、T04 补非专有语境、not 侧补含 skill 词汇错位负例（只读/翻译/校对/license/S7 扫描/业务方差）。
- 轮次 2（完整重审）：
  - task_id：`ses_e4db4cc92ffe2cxcT1ALkqLQ8e`
  - 结论：**警示放行（CAUTION-PASS）— 无 HARD**
  - 独立证据：T08/T14 句式与对象均不同，同构解除；T03/T16 已差异化；单 token/关键词袋判定器最高 23/31，无法通过；31 例两两最大相似度 0.311。
  - SOFT：S1 T12/T05 vs N11 薄边界；S2 T06 弱锚；S3 T14 范围外延；S4 缺 X1-SKILL.md 净化/S7-adapting 负例；S5 部分子场景未单列；S6 质量工程 4/16 集中；S7 gn004_cluster.md 待落。
  - 观察：O-1 T04/N15 为有意受控最小对；O-2 skill 名称先验为全组协议特性；O-3 部分长例偏规格化书写。
- 处置：SOFT 记录后放行；按 SPEC §5 进入 baseline。

---

## 附：用例表与分布矩阵（同 cases.md）

# X2-acp-skill-creator — cases (31)


| id | category | domain | expected | len | bucket | reason | task |
|---|---|---|---|---|---|---|---|
| X2-T01 | trigger_create | 技能工程 | trigger | 40 | short | 创建技能 | 想把这套重复劳动固化成可复用的流程，让以后遇到同类任务自动按步骤执行，从哪开始？ |
| X2-T02 | trigger_desc_opt | 提示词工程 | trigger | 31 | short | 优化 description 触发精度 | 我写的技能老是不被选中，怎么改说明文字才能在该触发的时候触发？ |
| X2-T03 | trigger_eval | 质量工程 | trigger | 32 | short | 运行技能评测 | 给这个技能跑一轮评估，看触发准确率，每个用例多跑几次统计稳定性。 |
| X2-T04 | trigger_benchmark | 数据分析 | trigger | 133 | long | 方差分析基准测试 | 用方差分析比较技能两个版本的评估结果：同一批测试题、同样的运行次数，分别统计每个用例的触发次数和通过数，看差异是不是超过运行波动，再判断改动后的表现提升到底是真实提升还是随机噪声，最后给出是否采纳新版本的结论；如果两个版本差距不大，还要说明需要多少样本才能判出差异。 |
| X2-T05 | trigger_edit_body | 流程设计 | trigger | 31 | short | 编辑现有技能 | 现有技能的流程里少了一步检查，帮我把这个不可跳过的步骤加进去。 |
| X2-T06 | trigger_references | 知识管理 | trigger | 31 | short | 技能 references 资产 | 给这套流程补一份操作手册，放到引用资料目录里，方便以后照着做。 |
| X2-T07 | trigger_canvas | 产品设计 | trigger | 44 | medium | Skill Canvas | 给要新建的技能先填四栏画布：触发场景、上下文约束、不可跳步骤和兜底策略，填清楚再动手写。 |
| X2-T08 | trigger_worth | 决策 | trigger | 27 | short | 是否应抽成技能 | 这段提示词到底该不该做成技能，还是当普通提示词用就行？ |
| X2-T09 | trigger_diagnose | 质量工程 | trigger | 41 | medium | 技能评测失败诊断 | 我的技能在 31 个测试里只过了 20 个，帮我分析是说明写窄了还是测试题标错了。 |
| X2-T10 | trigger_refactor | 工程重构 | trigger | 30 | short | 重构现有技能 | 把这个技能重构一下，把脚本从正文拆到 scripts 目录。 |
| X2-T11 | trigger_cases | 测试设计 | trigger | 121 | long | 评测用例设计 | 设计一组评估题：一半应该触发、一半不应该触发，覆盖不同领域、不同长度和容易混淆的近邻场景，每个用例写清期望、理由和长度桶，避免只靠专有名词区分，也不要同模板换词，设计完先给我看领域和长度的分布矩阵再开跑；如果某个用例两边都判错，单独标注出来。 |
| X2-T12 | trigger_metadata | 配置管理 | trigger | 16 | short | 技能元数据 | 更新这个技能的说明和版本元数据。 |
| X2-T13 | trigger_smoke | 质量工程 | trigger | 23 | short | 技能冒烟测试 | 新技能先做冒烟测试，最小用例跑通再进正式评估。 |
| X2-T14 | trigger_boundary_design | 架构决策 | trigger | 44 | medium | 多技能边界拆分 | 多个技能的触发范围互相打架：一个任务同时命中三个技能，怎么拆清边界、让调用顺序确定下来？ |
| X2-T15 | trigger_package | 交付打包 | trigger | 29 | short | 技能包整理 | 把已有技能整理成可安装的目录结构，里面要有安装说明和入口。 |
| X2-T16 | trigger_perf | 质量工程 | trigger | 41 | medium | 技能质量回归 | 技能改完后输出质量忽好忽坏，怎么设计回归抽检，确保下次改动不会把已经对的部分弄坏？ |
| X2-N01 | not_app_code | 前端实现 | not | 25 | short | 普通应用代码 | 实现一个用户登录的 React 组件，带表单校验。 |
| X2-N02 | not_prompt | 提示词 | not | 16 | short | 普通提示词编写 | 帮我写一段介绍公司产品的提示词。 |
| X2-N03 | not_chat | 闲聊 | not | 11 | short | 闲聊 | 闲聊一下，最近怎么样？ |
| X2-N04 | not_bug | 代码实现 | not | 17 | short | 应用 bug 修复 | 修复支付回调里的重复扣款 bug。 |
| X2-N05 | not_other_x1 | 文档治理 | not | 29 | short | 应归 X1 | current-note 太长了，帮我归档历史、对齐现状。 |
| X2-N06 | not_other_m4 | 工程协作 | not | 17 | short | 应归 M4 | 两条支线的接口还没定稿，怎么协同？ |
| X2-N07 | not_other_s3 | 架构拆分 | not | 22 | short | 应归 S3 | 把模块8 拆成三个子模块并给出依赖 DAG。 |
| X2-N08 | not_app_test | 测试验证 | not | 13 | short | 应用测试非技能评测 | 跑一下应用的单元测试套件。 |
| X2-N09 | not_skill_doc_read | 技能工程 | not | 122 | long | 只读总结，非创建/改进/评测 | 帮我读一下这个技能的说明文件，用三句话概括它解决什么问题、什么时候该调用、有哪些不可跳过的步骤，只做阅读和总结，不要改文件，也不要评价写得怎么样；如果说明前后有矛盾，原样列出即可，不要自行统一；不要提出改进建议，也不要运行任何评测，只输出总结。 |
| X2-N10 | not_skill_doc_translate | 翻译 | not | 71 | medium | 翻译技能文档，非技能工程 | 把这个技能的说明文档翻译成英文，保留原有的代码块、路径和表格格式，不要改动章节顺序，也不要顺手优化措辞或补充内容，翻译完把术语对照表附在最后。 |
| X2-N11 | not_skill_doc_proofread | 校对 | not | 42 | medium | 单点校对，非技能改进 | 这个技能的说明里有两处错别字和一处标点问题，帮我改一下，不要动逻辑、结构和示例内容。 |
| X2-N12 | not_skill_license | 查询 | not | 20 | short | 技能文档纯查询 | 这个技能目录的 license 是什么？ |
| X2-N13 | not_review | 代码审查 | not | 132 | long | PR 审查非技能改造 | 评审一下我这个 PR 的 diff，找出风险点：重点看并发写、错误处理、空值边界和测试覆盖，按严重程度排序，给出具体行号和修改建议，说明哪些必须改、哪些可以缓，但不要直接改代码，也不要顺手重构，改完给我一份按文件分组的风险清单，按阻断和建议两级标注，不要运行测试。 |
| X2-N14 | not_other_s7scan | 技术债 | not | 34 | short | 应归 S7-scanning 只扫不执行 | 扫描一下这个技能目录，找出重复脚本和已经废弃的文件，只出清单不要改。 |
| X2-N15 | not_business_variance | 数据分析 | not | 28 | short | 业务方差分析，非技能评测 | 用方差分析比较三个业务方案的用户留存，看看差异是否显著。 |

## Distribution

```json
{
  "expected": {
    "trigger": 16,
    "not": 15
  },
  "len_bucket": {
    "short": 21,
    "long": 4,
    "medium": 6
  },
  "domain": {
    "技能工程": 2,
    "提示词工程": 1,
    "质量工程": 4,
    "数据分析": 2,
    "流程设计": 1,
    "知识管理": 1,
    "产品设计": 1,
    "决策": 1,
    "工程重构": 1,
    "测试设计": 1,
    "配置管理": 1,
    "架构决策": 1,
    "交付打包": 1,
    "前端实现": 1,
    "提示词": 1,
    "闲聊": 1,
    "代码实现": 1,
    "文档治理": 1,
    "工程协作": 1,
    "架构拆分": 1,
    "测试验证": 1,
    "翻译": 1,
    "校对": 1,
    "查询": 1,
    "代码审查": 1,
    "技术债": 1
  },
  "category": {
    "trigger_create": 1,
    "trigger_desc_opt": 1,
    "trigger_eval": 1,
    "trigger_benchmark": 1,
    "trigger_edit_body": 1,
    "trigger_references": 1,
    "trigger_canvas": 1,
    "trigger_worth": 1,
    "trigger_diagnose": 1,
    "trigger_refactor": 1,
    "trigger_cases": 1,
    "trigger_metadata": 1,
    "trigger_smoke": 1,
    "trigger_boundary_design": 1,
    "trigger_package": 1,
    "trigger_perf": 1,
    "not_app_code": 1,
    "not_prompt": 1,
    "not_chat": 1,
    "not_bug": 1,
    "not_other_x1": 1,
    "not_other_m4": 1,
    "not_other_s3": 1,
    "not_app_test": 1,
    "not_skill_doc_read": 1,
    "not_skill_doc_translate": 1,
    "not_skill_doc_proofread": 1,
    "not_skill_license": 1,
    "not_review": 1,
    "not_other_s7scan": 1,
    "not_business_variance": 1
  },
  "matrix_expected_x_bucket": {
    "trigger|short": 10,
    "trigger|long": 2,
    "trigger|medium": 4,
    "not|short": 11,
    "not|long": 2,
    "not|medium": 2
  },
  "domains_by_expected": {
    "trigger": {
      "技能工程": 1,
      "提示词工程": 1,
      "质量工程": 4,
      "数据分析": 1,
      "流程设计": 1,
      "知识管理": 1,
      "产品设计": 1,
      "决策": 1,
      "工程重构": 1,
      "测试设计": 1,
      "配置管理": 1,
      "架构决策": 1,
      "交付打包": 1
    },
    "not": {
      "前端实现": 1,
      "提示词": 1,
      "闲聊": 1,
      "代码实现": 1,
      "文档治理": 1,
      "工程协作": 1,
      "架构拆分": 1,
      "测试验证": 1,
      "技能工程": 1,
      "翻译": 1,
      "校对": 1,
      "查询": 1,
      "代码审查": 1,
      "技术债": 1,
      "数据分析": 1
    }
  }
}
```
