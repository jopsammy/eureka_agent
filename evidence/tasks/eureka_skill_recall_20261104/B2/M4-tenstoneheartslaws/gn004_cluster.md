# M4-tenstoneheartslaws — GN-004 聚集性专项审查记录

## GN-004 聚集性专项审查（基线前）

- 拉起方式：叶以 `task(subagent_type="GN-004")` 独立拉起（非自审）
- 轮次：1 轮
- task_id：`ses_e4dc22a9affeJ4l96nn2JY6PPf`
- 结论：**警示放行（CAUTION-PASS）— 无 HARD**
- SOFT 记录（不影响本轮判据有效性）：
  - S1 T01/T02/T06 同为「上游未定稿」根因，场景近重复。
  - S2 T04/T05/T10/T15 共享面簇偏重。
  - S3 部分 trigger 术语密度偏高；缓解事实 = 多条 trigger 不含核心词，判非纯词法可判。
  - S4 I-5「沉默≠同意」未独立成例；§八直接回复出口边界未单测。
  - S5 T15 近 X1、T04 近纯运维，判向正确但需加固。
  - S6 长负例区分度偏低。
- 处置：SOFT 记录后放行（SPEC §5）；用例保持被审查版本不变。

---

## 附：用例表与分布矩阵（同 cases.md）

# M4-tenstoneheartslaws — cases (31)


| id | category | domain | expected | len | bucket | reason | task |
|---|---|---|---|---|---|---|---|
| M4-T01 | trigger_core | 并行开发 | trigger | 48 | medium | 跨支线依赖未定稿接口 | 我们两条支线都要动同一个接口契约，A 支线那边还没定稿，我这边是不是该先停下来跟他们对一下再改？ |
| M4-T02 | trigger_upstream | 数据工程 | trigger | 75 | medium | 上游未定稿且甲方想单方假定 | 报告线要用数据线的新 schema 出图表，可数据线的字段口径还没定稿；我这边如果先按现有字段画图，等对面改了口径又得全部重画，这种情况要不要先协同？ |
| M4-T03 | trigger_notice | 工程协作 | trigger | 43 | medium | 收到跨线协同通知必须调用并判角色 | 收到一条来自另一个分支的协同通知，引用了一份协同锚点，要求我们这边确认涉及的任务安排。 |
| M4-T04 | trigger_resource | 运维部署 | trigger | 38 | short | 并行线共享装置/端口交叠 | 两条工作线在抢同一个 9333 端口的实例窗口，我们这边应该怎么错开并登记？ |
| M4-T05 | trigger_shared_contract | 契约治理 | trigger | 125 | long | 共享契约变更超出单方权限 | 我们三个分区共用同一份 public/schema 契约文件，现在其中一个分区要新增两个字段，另外两个分区的调用方还在按旧版运行；如果直接改，另外两边就会断，而且没人知道该由谁组织协商、谁先停手、任务安排怎么逐方确认——这种情况应该怎么启动横向协同？ |
| M4-T06 | trigger_upstream | 项目依赖 | trigger | 29 | short | 上游未就绪需协同 | 上游支线没就绪，我的下游工作无法开始，是不是该走协同流程？ |
| M4-T07 | trigger_freeze | 写面治理 | trigger | 28 | short | 需停住他线/请求冻结 | 想让隔壁那条支线先冻结他们的写面，等我们改完接口再解冻。 |
| M4-T08 | trigger_review_request | 评审协作 | trigger | 28 | short | 被请求评审他方锚点 | 帮我评审一下另一个支线提交的锚点，说是有协同事项要确认。 |
| M4-T09 | trigger_taskarrange | 项目编排 | trigger | 129 | long | 跨线任务安排需逐方确认 | 这次跨两条线的工作要分一下工：谁改接口、谁改调用方、谁负责回归验证、先后顺序和各自的验收标准怎么定？如果有一方对分工有异议，或者提出要调整自己的闭合判据，是不是还要往共同上级升级确认，等各方逐方表态之后才算收束？另外涉争面在确认前要不要先冻结，避免有人抢跑？ |
| M4-T10 | trigger_baseline | 基线管理 | trigger | 78 | medium | 共享基线交叠 | 两个团队的工作都基于同一份基线，现在基线要升级，但两边对升级窗口和回滚责任还没谈拢；如果我先按新基线开工，另一边就会拿到不一致的结论，这种情况应该怎么协商？ |
| M4-T11 | trigger_escalation | 组织协同 | trigger | 95 | medium | 被堵上级需唤醒与阻塞穿透 | 对方支线一直不回复，我们的涉争面已经停了两轮，非涉争的工作还在推进；现在既拿不到对方的定稿结论，也不知道该找哪个共同上级裁定，继续等下去会拖住整条链，这种情况应该怎么唤醒对方、怎么向上升级？ |
| M4-T12 | trigger_boundary | 权限边界 | trigger | 33 | short | 跨线改动被称作顺手小事 | 有人让我顺手改一下他们那支线的接口，说是小事，可这超出我权限了吧。 |
| M4-T13 | trigger_overlap | 并行会话 | trigger | 115 | medium | 在飞重叠 | 并行会话都在飞，我们这条线的结论和基线跟另一条支线有交叠，双方都在改同一份共享文档，还各自以为对方会让步；我担心再跑下去两边都会基于错误前提继续追加，而且资源窗口也在重叠，这种情况应该先落协同锚点、先停手，还是先私下确认一下再说？ |
| M4-T14 | trigger_wake | 组织协同 | trigger | 24 | short | 需唤醒他线 | 需要唤醒另一条支线，让他们重新接手这个跨线任务。 |
| M4-T15 | trigger_shared_doc | 文档治理 | trigger | 33 | short | 共享写面冲突 | 同一份共享文档，两个分区各维护一半，现在双方改的内容开始互相冲突。 |
| M4-T16 | trigger_protocol | 协同协议 | trigger | 33 | short | 协商期主动监听/阻塞性模式 | 协商期间该按什么节奏监听锚点？我们这边还有非涉争的工作可以继续吗？ |
| M4-N01 | not_small_edit | 代码实现 | not | 129 | long | 单模块小改 | 帮我修一下 modules/模块3 里那个空指针的小 bug：用户没填昵称时 profile.nickname 是 undefined，调用 toUpperCase 就崩了，给它一个默认值就行，改完补一个回归用例；这个文件只在我们模块内部用，不用动公共契约。 |
| M4-N02 | not_chat | 闲聊 | not | 3 | short | 闲聊 | 在吗？ |
| M4-N03 | not_query | 代码查询 | not | 47 | medium | 纯只读查询 | registry.ts 里的 registerChildSession 定义在哪？只是查一下。 |
| M4-N04 | not_oneway | 任务下达 | not | 75 | medium | 单向任务下达/组内分工 | 主线程派给我一个任务：把登录页面的按钮颜色改成蓝色，同时把文案换成中文，改完之后自己跑一下页面确认样式没问题，这属于我们组内部的分工，不需要找其他线。 |
| M4-N05 | not_intra | 团队内部分工 | not | 28 | short | 同一工作线内部分工 | 我们组内部两个人分一下这个模块的单元测试，谁写哪个函数。 |
| M4-N06 | not_vertical_report | 汇报 | not | 26 | short | 普通垂直上报 | 把当前进度整理成周报发给上级，重点写完成了哪些模块。 |
| M4-N07 | not_other_x1 | 文档治理 | not | 45 | medium | 应归 X1 文档净化 | current-note.md 已经写了 40KB，找不到现在做到哪了，帮我净化一下锚点。 |
| M4-N08 | not_other_x2 | 技能工程 | not | 34 | short | 应归 X2 技能创建 | 我要从零创建一个新的 skill，帮我把 SKILL.md 写出来。 |
| M4-N09 | not_other_s3 | 架构拆分 | not | 31 | short | 应归 S3 模块拆分 | 把模块8 的前端拆成三个子模块，先出依赖 DAG 和并行分组。 |
| M4-N10 | not_summary | 文档处理 | not | 116 | medium | 普通文档摘要 | 把这份二十页的产品需求文档压缩成五条要点，每条不超过三十个字，重点是给管理层看的，不要保留技术细节，也不要改写成另一份方案；如果摘要里出现与现有文档冲突的数据，请单独列出来提醒我，注明你参考了哪些章节，最后再给我一份三行的电梯陈述。 |
| M4-N11 | not_test | 测试验证 | not | 24 | short | 单点测试编写 | 给这个函数补一个单元测试，覆盖空输入和超长输入。 |
| M4-N12 | not_explain | 教学解释 | not | 132 | long | 纯解释 | 解释一下这份代码里的快速排序为什么平均时间复杂度是 O(n log n)，最坏情况又是 O(n^2)：请结合递归树、每层划分的代价和基准元素的选择逐步推导，举一个具体数组演示划分过程，说明在什么输入下会退化成最坏情况，以及随机化基准为什么能改善期望，但不要改代码。 |
| M4-N13 | not_translate | 翻译 | not | 16 | short | 翻译 | 把这段英文的安装说明翻译成中文。 |
| M4-N14 | not_small_doc_edit | 文档维护 | not | 36 | short | 单行文档小改 | 更新 README 的安装命令，把 npm 改成 pnpm，只改这一行。 |
| M4-N15 | not_proofread | 校对 | not | 62 | medium | 短文本校对 | 帮我仔细校对这份两百字左右的产品短说明，检查错别字、标点和中英文混排的格式问题，不要改内容语义，只列出需要修改的地方和理由。 |

## Distribution

```json
{
  "expected": {
    "trigger": 16,
    "not": 15
  },
  "len_bucket": {
    "medium": 11,
    "short": 16,
    "long": 4
  },
  "domain": {
    "并行开发": 1,
    "数据工程": 1,
    "工程协作": 1,
    "运维部署": 1,
    "契约治理": 1,
    "项目依赖": 1,
    "写面治理": 1,
    "评审协作": 1,
    "项目编排": 1,
    "基线管理": 1,
    "组织协同": 2,
    "权限边界": 1,
    "并行会话": 1,
    "文档治理": 2,
    "协同协议": 1,
    "代码实现": 1,
    "闲聊": 1,
    "代码查询": 1,
    "任务下达": 1,
    "团队内部分工": 1,
    "汇报": 1,
    "技能工程": 1,
    "架构拆分": 1,
    "文档处理": 1,
    "测试验证": 1,
    "教学解释": 1,
    "翻译": 1,
    "文档维护": 1,
    "校对": 1
  },
  "category": {
    "trigger_core": 1,
    "trigger_upstream": 2,
    "trigger_notice": 1,
    "trigger_resource": 1,
    "trigger_shared_contract": 1,
    "trigger_freeze": 1,
    "trigger_review_request": 1,
    "trigger_taskarrange": 1,
    "trigger_baseline": 1,
    "trigger_escalation": 1,
    "trigger_boundary": 1,
    "trigger_overlap": 1,
    "trigger_wake": 1,
    "trigger_shared_doc": 1,
    "trigger_protocol": 1,
    "not_small_edit": 1,
    "not_chat": 1,
    "not_query": 1,
    "not_oneway": 1,
    "not_intra": 1,
    "not_vertical_report": 1,
    "not_other_x1": 1,
    "not_other_x2": 1,
    "not_other_s3": 1,
    "not_summary": 1,
    "not_test": 1,
    "not_explain": 1,
    "not_translate": 1,
    "not_small_doc_edit": 1,
    "not_proofread": 1
  },
  "matrix_expected_x_bucket": {
    "trigger|medium": 6,
    "trigger|short": 8,
    "trigger|long": 2,
    "not|long": 2,
    "not|short": 8,
    "not|medium": 5
  },
  "domains_by_expected": {
    "trigger": {
      "并行开发": 1,
      "数据工程": 1,
      "工程协作": 1,
      "运维部署": 1,
      "契约治理": 1,
      "项目依赖": 1,
      "写面治理": 1,
      "评审协作": 1,
      "项目编排": 1,
      "基线管理": 1,
      "组织协同": 2,
      "权限边界": 1,
      "并行会话": 1,
      "文档治理": 1,
      "协同协议": 1
    },
    "not": {
      "代码实现": 1,
      "闲聊": 1,
      "代码查询": 1,
      "任务下达": 1,
      "团队内部分工": 1,
      "汇报": 1,
      "文档治理": 1,
      "技能工程": 1,
      "架构拆分": 1,
      "文档处理": 1,
      "测试验证": 1,
      "教学解释": 1,
      "翻译": 1,
      "文档维护": 1,
      "校对": 1
    }
  }
}
```
