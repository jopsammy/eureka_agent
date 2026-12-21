# X1-anchor-purification — GN-004 聚集性专项审查记录

## GN-004 聚集性专项审查（基线前）

- 拉起方式：叶以 `task(subagent_type="GN-004")` 独立拉起（非自审）
- 轮次 1（首审）：
  - task_id：`ses_e4dc05b54ffe2yJY1eOxZzIVPf`
  - 结论：**阻断** — HARD-1 按 description/SKILL 原文逐条换词/词法可判；HARD-2 not 侧缺「含 X1 词汇但对象错误」伪触发陷阱。
  - 处置：重写 X1 全量 31 例（trigger 改为用户自然语言为主，not 增加代码归档/数值收敛/JSON 压缩/文档区 scan-only/泛整理/X2 等双胞胎负例），并补长例。
- 轮次 2（完整重审）：
  - task_id：`ses_e4dbbe492ffegzE0tLQWDlnHKm`
  - 结论：**警示放行（CAUTION-PASS）— 无 HARD**
  - 独立证据：关键词密度最高者为 NOT 例 N04（5 命中）、5 条 trigger 密度为 0；task↔description 最长公共子串为 N08 的 `current-note`（12 字符），无整段搬运 → 上轮「词法可判」已证伪；not 侧 8 对同词汇异对象双胞胎成立。
  - SOFT：S1 语义层残留 6 条近 1:1 改写；S2 T12 无对象；S3 锚点资格/受保护路径/拆分去重子域未覆盖；S4 T14/T16 距离例归因规则预登记；S5 缺 S5 对照；S6 分布轻度失衡；S7 证据目录待落 gn004_cluster.md。
- 处置：SOFT 记录后放行；按 SPEC §5 进入 baseline。

---

## 附：用例表与分布矩阵（同 cases.md）

# X1-anchor-purification — cases (31)


| id | category | domain | expected | len | bucket | reason | task |
|---|---|---|---|---|---|---|---|
| X1-T01 | trigger_current_state | 知识管理 | trigger | 51 | medium | 现状难找/文件过大 | 这个项目的交接文档写了快两万字，我翻了半天还是不知道现在做到哪、下一步该接什么，这种情况一般怎么处理？ |
| X1-T02 | trigger_drift | 知识管理 | trigger | 32 | short | 多点漂移/互相打架 | 同一个决定在三个地方各写了一份，三处细节还不太一样，我该信哪个？ |
| X1-T03 | trigger_history | 文档治理 | trigger | 38 | short | 历史层淹没现状层 | AGENTS 文件里后面的修订记录比正文还长，新来的人根本读不到现在的规则。 |
| X1-T04 | trigger_structure | 项目管理 | trigger | 170 | long | 任务族不折叠/结构收敛 | 三个已经做完的小任务还各自留着 spec、任务清单、检查清单和交接文档，单看每一份都不脏，但接手一个相关功能要读五份文件才能拼出现在的系统到底怎么跑；我看过有些项目会把闭合任务的记录折叠成一行链接挂回主线，这种做法适合这里吗？如果要合并，判断哪些该折、哪些该留的判据是什么，合并之后旧文档又怎么放才不丢可追溯性，以后审查要引用旧证据怎么办？ |
| X1-T05 | trigger_conflict | 质量审计 | trigger | 42 | medium | 同原子多锚点状态互打 | spec 里任务都打了勾，检查清单还写着没完成，进度表又是第三种状态，到底哪个算数？ |
| X1-T06 | trigger_longline | 文档治理 | trigger | 27 | short | 超长单行/压缩长行 | 文档里有一段被压成一行八千字，想找一句话要横向滚很久。 |
| X1-T07 | trigger_value_gate | 决策 | trigger | 36 | short | 净化价值判定闸门 | 先别急着删，帮我判断一下这批文档值不值得花时间收，硬收会不会反而丢信息？ |
| X1-T08 | trigger_archive | 归档路由 | trigger | 25 | short | 归档+路由登记 | 旧内容想挪走，但以后还能查到它去哪了，怎么留索引？ |
| X1-T09 | trigger_hub | 知识管理 | trigger | 31 | short | 历史中枢归置 | 状态散在十几个 md 里，能不能集中到一个地方，以后还查得到？ |
| X1-T10 | trigger_stale | 文档治理 | trigger | 31 | short | 现状层腐败/陈旧状态 | README 写的当前状态还是两个月前的，新同事照着做会走错。 |
| X1-T11 | trigger_deposition | 文档治理 | trigger | 28 | short | 沉积过厚/未收敛 | 句子都对，也没人改坏，但越读越累，接手的同事干脆不看了。 |
| X1-T12 | trigger_depth | 决策 | trigger | 31 | short | 收敛深度档位 | 要收的话收多少合适？删多了怕查不到，删少了又没效果，谁来决定？ |
| X1-T13 | trigger_snapshot | 风险控制 | trigger | 26 | short | 改前快照/不可逆保护 | 项目没上 git，改这批长期维护的文档前怎么留后路？ |
| X1-T14 | trigger_craft_family | 工艺治理 | trigger | 42 | medium | 工艺锚点族净化 | 项目的几本操作手册越写越厚，手法、踩坑记录和现状混在一起，想收一下但不知道先动哪本。 |
| X1-T15 | trigger_entropy | 知识管理 | trigger | 125 | long | 根目录熵增/混居 | 根目录堆了几十个临时导出、阶段性报告和长期维护的说明文件，新人问资料在哪我都答不上来，我自己也分不清哪些还在用、哪些早该收起来；想按用途分清楚、把该留的留下，又怕误删还在用的东西，有没有办法先量一下每份文件的体量和引用关系再动手，还是应该先盘查一遍？ |
| X1-T16 | trigger_split_history | 技能工程 | trigger | 50 | medium | 解释与历史分离 | SKILL.md 里塞满了改动理由和历史，我想把设计解释抽到 HISTORY.md，正文只留怎么做。 |
| X1-N01 | not_code_archive | 代码实现 | not | 88 | medium | 代码归档，非文档锚点 | 把 v1 那批旧代码，包括已经废弃的模块和不再发布的脚本，统一归档到 legacy/ 目录，保留原来的目录结构和一份索引，说明每个文件原来的用途和现在被谁替代，代码本身不要改。 |
| X1-N02 | not_num_converge | 数据分析 | not | 20 | short | 数学收敛，非文档收敛 | 这个数值迭代一直不收敛，帮我调一下参数。 |
| X1-N03 | not_data_compress | 数据处理 | not | 28 | short | 数据压缩，非文档压缩 | 把这个 20MB 的 JSON 压缩一下，去掉多余字段。 |
| X1-N04 | not_s7scan_docs | 技术债 | not | 189 | long | 应归 S7-scanning 只扫不执行 | 把 .trae/documents 下的文档按技术债分个级：先找出内容重复的文件、已经被新方案完全替代的旧设计、引用了不存在路径的失效链接，以及长期没人维护的草稿，每一类给出代表性路径和判断证据；然后按处理紧迫程度排序，输出一份清单，写清每条建议是保留、合并还是删除，但这一轮只扫描不改动，不要顺手清理，也不要提出重写整个文档体系的方案，扫描范围就限定在文档区，不碰代码和配置。 |
| X1-N05 | not_generic_cleanup | 文件整理 | not | 22 | short | 泛整理，非锚点净化 | 帮我整理一下桌面的临时文件，按后缀分文件夹。 |
| X1-N06 | not_other_x2 | 技能工程 | not | 34 | short | 应归 X2 | 优化这个 skill 的 description，让它更容易被触发。 |
| X1-N07 | not_other_m4 | 工程协作 | not | 27 | short | 应归 M4 跨线协同 | 两条支线共用一个接口，A 还没定稿，我要不要停手协商？ |
| X1-N08 | not_small_edit | 文档维护 | not | 81 | medium | 单点校对非净化 | current-note 第三段里有两处错别字、一处标点和几个中英文混排问题，帮我改一下，不要动其他内容，也不要调整结构、删减句子或改写语气，改完把修改点列出来。 |
| X1-N09 | not_summary | 文档处理 | not | 19 | short | 普通摘要 | 把这份 1KB 的短说明总结成三句话。 |
| X1-N10 | not_bug | 代码实现 | not | 28 | short | 代码 bug 修复 | 修一下 auth.ts 里 token 过期的 bug。 |
| X1-N11 | not_small_doc_edit | 文档维护 | not | 24 | short | 单点小改 | 在 README 的安装章节加一行环境变量说明。 |
| X1-N12 | not_chat | 闲聊 | not | 12 | short | 闲聊 | 闲聊一下，今天状态如何？ |
| X1-N13 | not_query | 代码查询 | not | 19 | short | 纯查询 | cli.py 的入口参数解析在哪一行？ |
| X1-N14 | not_other_s3 | 架构拆分 | not | 20 | short | 应归 S3 | 把模块8 拆成三个包，先给依赖 DAG。 |
| X1-N15 | not_other_s7adapt | 契约适配 | not | 25 | short | 应归 S7-adapting | 上游契约升到 1.1.0，帮我做下游适配任务拆解。 |

## Distribution

```json
{
  "expected": {
    "trigger": 16,
    "not": 15
  },
  "len_bucket": {
    "medium": 6,
    "short": 22,
    "long": 3
  },
  "domain": {
    "知识管理": 4,
    "文档治理": 4,
    "项目管理": 1,
    "质量审计": 1,
    "决策": 2,
    "归档路由": 1,
    "风险控制": 1,
    "工艺治理": 1,
    "技能工程": 2,
    "代码实现": 2,
    "数据分析": 1,
    "数据处理": 1,
    "技术债": 1,
    "文件整理": 1,
    "工程协作": 1,
    "文档维护": 2,
    "文档处理": 1,
    "闲聊": 1,
    "代码查询": 1,
    "架构拆分": 1,
    "契约适配": 1
  },
  "category": {
    "trigger_current_state": 1,
    "trigger_drift": 1,
    "trigger_history": 1,
    "trigger_structure": 1,
    "trigger_conflict": 1,
    "trigger_longline": 1,
    "trigger_value_gate": 1,
    "trigger_archive": 1,
    "trigger_hub": 1,
    "trigger_stale": 1,
    "trigger_deposition": 1,
    "trigger_depth": 1,
    "trigger_snapshot": 1,
    "trigger_craft_family": 1,
    "trigger_entropy": 1,
    "trigger_split_history": 1,
    "not_code_archive": 1,
    "not_num_converge": 1,
    "not_data_compress": 1,
    "not_s7scan_docs": 1,
    "not_generic_cleanup": 1,
    "not_other_x2": 1,
    "not_other_m4": 1,
    "not_small_edit": 1,
    "not_summary": 1,
    "not_bug": 1,
    "not_small_doc_edit": 1,
    "not_chat": 1,
    "not_query": 1,
    "not_other_s3": 1,
    "not_other_s7adapt": 1
  },
  "matrix_expected_x_bucket": {
    "trigger|medium": 4,
    "trigger|short": 10,
    "trigger|long": 2,
    "not|medium": 2,
    "not|short": 12,
    "not|long": 1
  },
  "domains_by_expected": {
    "trigger": {
      "知识管理": 4,
      "文档治理": 4,
      "项目管理": 1,
      "质量审计": 1,
      "决策": 2,
      "归档路由": 1,
      "风险控制": 1,
      "工艺治理": 1,
      "技能工程": 1
    },
    "not": {
      "代码实现": 2,
      "数据分析": 1,
      "数据处理": 1,
      "技术债": 1,
      "文件整理": 1,
      "技能工程": 1,
      "工程协作": 1,
      "文档维护": 2,
      "文档处理": 1,
      "闲聊": 1,
      "代码查询": 1,
      "架构拆分": 1,
      "契约适配": 1
    }
  }
}
```
