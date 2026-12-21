# f23 · E5 人类审查响应方案（35 条逐条处置）

> **日期**：2026-10-16 ｜ 依据 = `human_review_20261016b.md`（35 条原文）
> **总原则**：`.eureka/` 是 eureka 形态本体，v7 目标态——封入上下文文件内只留干净指引；历史一律迁 `.eureka/HISTORY.md`（人类第 1/27 条指定）。
> **状态列**：✅完成 / 🔄进行中 / ⏳待执行 / 💬待讨论（需人类拍板）

## 一、验证结论（4/6/8/17——已实证，含更正）

| # | 验证结果 | 状态 |
|---|---|---|
| 4 | ① 核 question 工具：`multiple`✓ + `custom`✓（默认加"Type your own answer"）；② **核发出的 payload 字段 = `multiple`**，cherry `AskUserQuestionCard` 解析 schema 必填 `multiSelect` → **safeParse 必失败 = 渲染层字段漂移缺陷**（活测实锤，会话 ses_eba4ecf9 证据）；③ 多选 UI：AskUserQuestionCard 有（受②影响）+ **U6QuestionCard 单选 only 无多选无补充位**；④ "最后一问固定'还有没有需要补充'"：核工具描述无此约定（需按协议层补入）；⑤ **eureka 桥接：核原生 question 走 onControlEvent（不转 chunk）**——渲染出口需确认 | ✅（修复方案见 §四） |
| 6 | **治理 subagent 可被任意拉起**（GT1 f23test→Geass `ses_eba52d438ffeeqNAUmAOy3f2hj`✓ / GT2→Homura `ses_eba52a96dffeJJQq6LdmHGgB25`✓ / GT3 GN-004→Homura `ses_eba5285baffeTb160SEbMjsZVp`✓）；**Geass has skill 工具**（GT4 `geass-contract-forge` 加载成功）→ **平台零缺陷，纯描述层问题** | ✅ |
| 8 | **答案**：完整机制在 rules-7 §〇（集群假设/性能投影对冲）+§七（默认下沉/最优宽度深度）——f23 新加入；**rules-0 §四-4 原则层缺"委派倾向"表述**（现行只有 [P]/batch 代码块）→ 补入（V7a 执行） | ✅ |
| 17 | **平台层**：Homura 可被 task 拉起（GT2/GT3 实锤）→ 无 bug；**描述层**：rules-7 §一/§七-6/§八 单边写"行为子代理不得经 task 直拉"——缺"治理上交通道对任意执行者（含子代理）开放"的完整表述 → 描述性缺口，修措辞（V7a 执行） | ✅ |

## 二、元污染清扫（明确指示——V7a 批，执行中）

**统一规则**：`v6版` 字样/`继承自: AC范式v6` 注释/`解锁`/`暂名`/`旧名别名`/`修订注记`/`表C`/`trae` 字样/`plan 模式`残留 → 全清；notify_user → question 提呈（受审），无状态裁决；此处无银段 → 直写引导。历史迁 `.eureka/HISTORY.md`。

| # | 对象 | 动作 | 状态 |
|---|---|---|---|
| 1/2/3/7 | rules-0（v6×17 · notify_user×14 · 继承自×14 · 解锁×2） | 全面 v7 化 + public 段直写 + 委派倾向补 + 请示无状态化 | ✅ |
| 9 | rules-1（v6×2 · 表C×1 · 暂名×2） | 扫净（委派 `ses_eba43b1a1fferVA116AaZEq09p`） | ✅ |
| 10/11 | rules-2（v6×2 + 草稿区此地无银段） | 扫净 + 草稿区改直写引导（委派同上） | ✅ |
| 12 | rules-3（v6×5） | 清（委派 `ses_eba43af21ffek2fp5KJuZrhE6L`） | ✅ |
| 13 | rules-4（v6×3 · 继承自×1） | 清（委派同上） | ✅ |
| 14/15 | rules-5（v6×5 · 继承自×1 + 双文档改造 + §6.2 调用指引） | 清 + "人机双向可读"重述 + rules-8 关系 + §6.2 补全（委派 `ses_eba43ab12ffe8PhiB8NjMJ1Jlh`） | ✅ |
| 16 | rules-6（v6×8 · 继承自×2） | 清（委派同 rules-3/4） | ✅ |
| 17a | rules-7（v6×3 · 解锁×2 · 修订注记） | 清 + 描述缺口修正（治理通道开放表述——GT 实测后精确措辞） | ✅ |
| 18 | rules-8（v6×5 + 动机教育段） | 清 + 结构重写（定义与识别→判据→效力→施工→路由→晋升） | ✅ |
| 19 | 三族描述部分 | 已清（rules-0 §四-10 重写 + V7b 三族 prompt 精炼化） | ✅ |
| 27b/28 | TSL + anchor-purification 元污染 | 全扫（含定名石心十人之律） | ⏳（与 §三-27a/28 联做，V7c） |
| 34 | s0402 description | 重写（多证据源闭合方法论意识引导） | ⏳（V7c） |
| 33/35 | 不退役 skill 归档 | 历史归档（移出活性 skills） | 💬→✅ 决议 |

**讨论决议（2026-10-16·人类问答）**：① 21/23 = **删除七原则节**（V7b）；② 30/31/32/33/35 = **融合后归档**（s0201 残余→geass-contract-forge；s0301 残余→homura-agentsmd-forge；s0203 保留）；③ 29 = **按域重组编号**（阶段工艺系/治理系/方法系/元技能系四系；编码形式略别 v6；留历史留痕+旧体系映射+不对称项）；④ 20 = **采纳框架出映射表**；⑤ 无补充。

**V7a 复检（2026-10-16）**：rules 九本残留 `v6|继承自|notify_user|解锁|暂名|表C|plan模式|双文档` = **0**（`.trae/` 路径引用为误报保留）；HISTORY.md §五 全量登记；快照 `test_reports/f23/snapshots/V7a_pre_*`。

## 三、结构决策（💬 待讨论——呈人类拍板后执行）

| # | 议题 | 我方分析/提议 |
|---|---|---|
| 20 | `.anchors` 锚点落点梳理 | 提议结构：`.anchors/` = 锚点内容本体收纳（除①全局级 [`current-note`/`AGENTS.md`/`README`]②根级规则③实现工艺锚点族 [`.eureka/craft/`?] 外，spec 四件套/note/documents 等全部收纳 `.anchors/` 域下分区）——**待认同后出映射表** |
| 21/23 | Geass/Homura「能力锁七原则」 | **分析**：七原则=原则层口号堆砌（对照 GN-004"六原则"=可执行协议）——不可执行、无落点、v6 移植填充物；**提议**：删除该节，其中有价值者落为具体条款（如"最小表达"融入达到即止） |
| 22 | Homura 写法对齐（可读性分级） | 重写时增加明示：哪些锚点须人机双向可读（note/交接/判决类——供人类建心智模型）、哪些机读优先降人读成本（高频状态/对账类） |
| 24 | Geass/Homura prompt 重写 | 按 GN-004 精髓：角色基底 → 触发/场景表 → 判定协议（条件→动作）→ 输出结构 → 自检；去堆砌 |
| 25 | GN-004 点名 gn004-eurekaspec-review | **查明**：该 skill 为 **f25 暂名产物**（f23 仅前置引用，未落位）；现 §6.1 写法=描述性 → 强化为行为要求（"一旦审查对象是 spec 套件 → 必须先点名加载；不可用则标注并继续"）+ f25 落位本体 |
| 26 | Homura 锚点净化职责 | 写入 Homura prompt：锚点沉重 → 显式提醒上级线程（给依据，不阻断核心任务）；任务=净化 → 必须先点名加载 anchor-purification |
| 27a | TSL 定名 | 「石心十人之律」（tenstoneheartslaws，TSL 同义）——命名落 sklill 与 rules 引用 |
| 29 | skills 整体编号映射 | 提议方案：AC 工艺族按域重组编号（S0-S7 阶段工艺 / 治理点名 instrument / 方法族 popper 等 / 元技能元组）——**出映射表呈审** |
| 30/31/32 | s0201/s0203/s0301 融合意图 | **分析**：① s0201/s0301 现带"投影标注"（D3 保守保留——机制已固化至 Geass/Homura+点名 skill，本件只留"残余行为面"）；② **保留给"非治理 agent"逻辑不成立**（eureka 里契约生成无 Geass 外合法路径）；③ s0203 属构筑域（与 Geass 无关，独立存续合理，其"依赖/回退锚点"与 TSL/集群有交叠）。**提议**：s0201→融合入 geass-contract-forge 后归档；s0301→融合入 homura-agentsmd-forge 后归档；s0203→保留（重编号）；均呈审 |
| 33/35 | 归档机制 | 非活性 skill 移出 `.eureka/skills/`（归档去向：`.eureka/archive/skills/`？呈审） |

## 四、缺陷修复（已授权"就地修复"——V7d 批）

| # | 缺陷 | 修复 | 状态 |
|---|---|---|---|
| 4a | `AskUserQuestionCard`/`types.ts` 字段漂移（multiple vs multiSelect） | **已修**（types.ts 兼容+归一化）——红先证 7 败→解后 17 绿+回归 71 绿+typecheck 0 | ✅ |
| 4b | `U6QuestionCard` 无"补充说明"输入位 | **已修**（补充位接线 `comment`——链路本已支持）；多选能力在通用卡（随 4a 恢复）；U6 裁决卡保持单选（裁决语义） | ✅ |
| 4c | 核原生 question 在桥接不转 chunk → 渲染出口 | 待议（U3 通道设计——呈报入选） | 💬 |
| 17b | rules-7 治理族拉起表述 | **已改**（V7a 主线：GT 实证后完整口径） | ✅ |

## 五、执行批次（**终态**；执行状态权威源 = `tasks.md` V7 台账〔附 task_id〕——本表如与之出入以 tasks.md 为准）

- **V7a**：✅ 已完成（rules 九本清扫 + rules-0/7/8 语义改写；2026-10-16）。
- **V7b**：✅ 已完成（三族 prompt 重写；双落点 MD5 全等；`ses_eba2be441ffe0viuU5oYOQEfHr`）。
- **V7c**：✅ 已完成（编号重组改名 + 融合归档 + M4/X1 清扫 + S5 desc；`ses_eba2bf53cffexCY4RNgGAjJVwT` / `ses_eba19a79fffekZ5fiSfbp7B3e3`）。
- **V7d**：✅ 已完成（question 渲染修复：types 字段兼容 + U6 卡补充位 + 红先证；`ses_eba010817ffeo9hKx93sBFA5ag`）。
- **V7e**（锚点落点 #20）：**结构已建**（`.eureka/.anchors/` 五分区 + README 路由 + rules 落点条款；2026-10-16）；**内容迁移未启动**（各分区目前为骨架〔.gitkeep〕——随实际使用推进，非假闭合）。
- **回滚点说明**（GN-004 T3 观察项 B 修正）：V7a 委派两批有快照（`snapshots/V7a_pre_rules1-2/`、`V7a_pre_rules3-4-6/`）；**主线程改动的 rules-0/5/7/8 无改前快照**——回滚以 `HISTORY.md §五` 记载 + 人工复写为准（该四本改动为单向清扫，旧内容本质为待清元污染）。

## 六、执行记录

- 2026-10-16：方案落盘；`.eureka/HISTORY.md` 建立（历史中枢）。
- 2026-10-16：**V7a rules 九本全部完成**（witness：残留复检 0 + HISTORY 登记 + 快照）。委派三路（rules-1/2 · rules-3/4/6 · rules-5）+ 主线三件（rules-0/7/8）。遗留复核项（委派报告自提，主线裁决）：① rules-1「coding 域原形态」列删除——**接受**（HISTORY §三/§五 可回溯）；② rules-3「从 rules-2 侧吸收」来源句、rules-4「合并禁止操作清单」装配句——保留（信息性/效力同句）；③ rules-5 标题改名连带旧引用——rules-8 §九 已删除（无残留），其他文件无此引用。
- 验证实证（人类 4/6/17 条）：GT 矩阵（治理 subagent 可拉起 ×3 全绿）+ question 协议活测（会话 `ses_eba4ecf9dffeZ2JebcY2wwZoPD` 实锤 `multiple` 字段漂移缺陷）+ rules-7 描述缺口修正落地。
