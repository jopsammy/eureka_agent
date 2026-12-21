# .eureka 锚点落点映射表（人类第 20 条 · 呈审稿）

> **人类口径（原文保真）**：「按我理解，.anchors就是承载着主要的锚点内容。那这些显然是包括spec、note、各种documents等。……按我列应该是**除了全局级的、根目录级的、实现工艺锚点这几种外，大凡是锚点都应该收纳到这里**（.anchors）。」
> **本表范围**：`.eureka/` 体系（eureka 产品形态）的落点设计。开发侧（`.trae/` 现行体系）是否跟随重排 → 待决③。

## 一、收纳原则

**`.eureka/.anchors/` = 锚点主收纳**；例外仅三类：

| # | 例外 | 定义 | 落点 |
|---|---|---|---|
| ① | **全局级** | 工程/体系入口与历史中枢 | `.eureka/README.md`、`.eureka/HISTORY.md`（已立） |
| ② | **根级** | 根级规则载体 | `.eureka/rules/`（已立） |
| ③ | **实现工艺锚点族** | 描述性工艺知识（rules-8 类） | 待决②（候选 `.eureka/craft/`；与 rules-8 §5.1「族收纳点唯一」相容） |

## 二、映射（现状 → 目标）

| 锚点类型 | 现状落点 | 目标落点（.eureka 形态） | 依据 |
|---|---|---|---|
| 任务级四件套（spec/topology/tasks/checklist）+ note（同族） | 开发侧 `.trae/specs/<task>/`；eureka 侧无 | **`.eureka/.anchors/specs/<task>/`**（四件套+note 同目录） | rules-5 四件套+note 同族同目录 |
| 变更留痕（逐变更文档） | 开发侧 `.trae/documents/`；eureka 侧无 | **`.eureka/.anchors/documents/`** | rules-6 留痕本旨 |
| 运行时状态锚点（治理状态——Homura 写域） | 开发侧 工程根 `.anchors/` | **`.eureka/.anchors/state/`**（或 `.eureka/.anchors/` 直属）→ 待决① | Homura 唯一写域原则 |
| 锚点草稿区 | `.anchor-drafts/`（随正式区相对） | **`.eureka/.anchors/.anchor-drafts/`** | rules-2 草稿区机制 |
| 全局级（入口/历史中枢） | 工程根 `README.md`/`AGENTS.md`/`current-note.md` | `.eureka/README.md`、`.eureka/HISTORY.md`（**已立**；current-note 类归全局级例外） | 例外① |
| 根级规则 | 开发侧 `.trae/rules/` | `.eureka/rules/`（**已立**） | 例外② |
| 实现工艺锚点族 | `.trae/documents/工艺锚点族/` | 待决②（`.eureka/craft/` 候选） | 例外③、rules-8 §5.1 |
| 二级锚点（留痕性存在） | `ANCHORSHISTORY.md` | `.eureka/HISTORY.md`（**已立**——合流） | 历史中枢归置 |

## 三、目标结构预览

```
.eureka/
├── README.md                  # 全局级（入口）         ①
├── HISTORY.md                 # 全局级（历史中枢/二级） ①
├── rules/                     # 根级规则               ②
├── skills/                    # 能力件（非锚点本体）
├── agents/                    # 治理三族
├── archive/                   # 归档（历史原样）
├── .anchors/                  # ★ 锚点主收纳
│   ├── specs/<task>/          # 四件套 + note
│   ├── documents/             # 变更留痕
│   ├── state/                 # 运行时状态锚点（Homura 写域）——待决①
│   └── .anchor-drafts/        # 草稿区
└── craft/                     # 实现工艺锚点族——待决②
```

## 四、待决项（呈审）

| # | 议题 | 候选 |
|---|---|---|
| ① | 运行时状态锚点落点 | A. `.eureka/.anchors/state/`（分区）｜B. `.eureka/.anchors/` 直属｜C. 维持工程根 `.anchors/`（开发侧统一） |
| ② | 实现工艺锚点族 eureka 侧落点 | A. `.eureka/craft/`｜B. `.eureka/.anchors/craft/`（并入主收纳）｜C. 维持开发侧（eureka 侧暂不设） |
| ③ | 开发侧（.trae 现行体系）是否跟随重排 | A. 不跟（开发侧现行体系运转中；重排列为独立迁移批另议）｜B. 跟随重排（大迁移） |

## 五、执行记录

- 2026-10-16：映射表落稿（呈审）。
- 2026-10-16：**裁决**——①= A（`.eureka/.anchors/state/` 分区）；②= 细则「工艺锚点也是锚点，收纳到锚点文件夹内、与状态锚点**分开新文件夹**、**分类命名不固定**；引导 rules 与 agent 在状态机/锚点/全局锚点/冻结锚点上路由」；③= A（开发侧不跟，独立迁移批另议）。
- 2026-10-16：**落地完成**——`.eureka/.anchors/` 结构建立（specs/documents/state/craft/.anchor-drafts + README 路由声明）；rules 引用径改（rules-0×8 / rules-5×3 / rules-6×7，含无尾斜杠变体）；rules-7 §四 落位具体化；rules-8 §5.1 craft 条款；rules-5 §一「落点与路由」四类归位条款；HISTORY 登记。Homura prompt 写域指针（`.anchors/**`）保持抽象形态（生产接入现行=. 工程根 .anchors；eureka 形态映射由 rules 承载——同文双落点不动，避免破坏已验运行行为）。
