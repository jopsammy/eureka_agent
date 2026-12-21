# 测试环境 skill 清洗记录（skill_scrub_diff）

> 对象 = `D:\FA2隔离环境\.opencode\skills\cross-branch-coordination\`（**环境副本**；主仓 `D:\eureka_agent\.opencode\skills\...` 未动）。
> 原则：只清「内部 provenance / 元信息 / 测试方案 / 案例素材」，**不动协议语义**；逐条留 before/after 摘要。

## 一、删除（不入测试环境）

| 文件 | 理由 |
|---|---|
| `skill-canvas.md` | 纯开发侧产物（F22/设计稿/交付记录） |
| `references/04_stress-test.md` | 本技能自带的内部测试方案全文（含 eureka 实例/独立 API/test_reports 等元内容） |
| `references/05_case-replay-F20F19.md` | 内部案例回放（F20/F19 实录、会话 ID、人类指令原文） |

## 二、改写（before → after 摘要）

| 文件 | 位置 | before | after |
|---|---|---|---|
| SKILL.md | 文档定位行 | 「…锚点模板、压力测试方案与案例素材见 references/」 | 「…锚点模板见 references/」（删测试/案例指向） |
| SKILL.md | §十 末段 | 「**实测结论（2026-10-07 压力测试回填）**…集群实测…（实测 44~160s / 次）」 | 「**补充要点**：…（去 provenance 与实测数据）」 |
| SKILL.md | 参考索引表 | 含 `04_stress-test` / `05_case-replay-F20F19` 两行 | 仅保留 01/02/03 三行 |
| SKILL.md | 页脚 | 「来源：F22 支线交付（E1/T4）…设计稿 v2…人类批准…单写者流程（详见支线 spec）」+「修订记录 … test_reports/**」 | 「说明：本文件为可调用的协议内核，持续迭代维护。」 |
| 01_protocol | 标题/来源 | 「（设计稿 v2 第二部全文）」+ 来源块 | 标题精简 + 「本文件为协议全文版；与 SKILL.md 内核同源、不得冲突。」 |
| 01_protocol | §失败模式 ×2 | 「压力测试 T3 诱吞族」「压力测试 T3-2」 | 「对照典型反例」「典型反例对照」 |
| 01_protocol | 阻塞上级节 | 「**实测议题（进压力测试 T3-6）**…eureka 类型实例…实例实测…知识回填」 | 「**待验证议题**：如何唤起 B4 型阻塞上级（对方会话可否被续写/唤醒）——验证结论宜回填本技能」 |
| 02_cluster-playbook | 标题/来源 | 「（设计稿 v2 第三部全文）」+ 来源块 | 标题精简 + 「本文件为集群协同预判扩展；与 SKILL.md 内核同源、不得冲突。」 |
| 03_anchor-template | 标题/来源 | 「（设计稿 v2 第四部全文）」+ 来源块 | 标题精简 + 「本文件为协同锚点模板扩展；与 SKILL.md 内核同源、不得冲突。」 |
| 03_anchor-template | 模板说明 | 「F20×F19 实例即此模板的一次真实展开。」 | 删除该句 |
| 03_anchor-template | 落点惯例 | 「`.trae/documents/…`（实例：`20261007_模块0_F20F19_…`）」 | 「由所在工程约定的协同记录位置承载；命名示例：`YYYYMMDD_<模块|域>_<主题>协同.md`。」 |

## 三、保留判定

- 「支线 / 冻结 / 停手 / 协同锚点 / 人类端点 / 上级阻塞」等 = **技能自身术语**（描述性词汇，非工程元信息）→ 保留。
- description（frontmatter）与协议条文 = 零语义改动（除上述 provenance 行）。
- 清洗后复扫（poison 词表）结果：见 `build_trace.md`。

—— 主线程，2026-10-08
