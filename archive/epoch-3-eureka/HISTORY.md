# eureka · HISTORY（历史中枢）

> **定位**：`.eureka/` 体系的历史收录点——凡从主体文件（rules / skills / agents）清扫出的**版本沿革、修订注记、旧名别名、暂名、授权事件**等历史信息，一律迁移至本文件保留。
> **纪律**：主体文件只留干净指引；历史只在需要回溯时读本文件。本文件不承载规则效力、不参与语义召回。

---

## 一、版本沿革（v6 → v7）

- **v6** = trae 特调版（AC 范式在 trae 平台的实现形态；`标题 (v6版)` 标注即此来源）。
- **v7** = eureka 融汇版——本仓 `.eureka/` 即 v7 形态本体（2026-10-16 f23 支线落成）。
- 因此 `.eureka/rules/*.md` 主体内不再出现 "v6版" 字样或 "继承自: AC范式v6 …" 注记；版本沿革收敛于本条。
- （历史注记：f23 迁移期间 rules-7 曾保留"版本标注维持「v6版」（全局升版时机另裁）"修订注记——随 v7 化清扫迁入本条。）

## 二、授权与解锁事件

- **2026-10-05 并行上限解锁**：取消单批/全局并行最大数限制（原 `MAX_PARALLEL_PER_BATCH=2` / `MAX_PARALLEL_GLOBAL=3` 及批断言移除；当时变更档 `20261005_模块0_opencode并行上限解锁.md`）。现行规则直接表述为「不设固定平行上限、由结构机会×注意力预算×失效隔离×资源余量动态决定」（rules-7 §七-2）——不再提及解锁历史。
- **2026-10-08 多开并行活测纪律**（v29）与**实验/活测资源护栏**（v30+）——开发侧根 AGENTS.md §4.15/§4.16 承载。

## 二-补：2026-10-17 一级事故整改（f32）

- **事故**：S5 W1 主会话将「独立性纪律」误读为「能力缺失」，压平委派；根因含 `.opencode/rules-7` 旧本无嵌套语义、`.eureka/rules-7` 修正版未进入开发加载面、Trae 压测指南旧能力结论。（历史分析，不得作为能力判断；现行口径见 `.eureka/rules-7.md` §十 + `.eureka/rules-0.md` §8.1。）
- **整改**：支线 `f32-guidance-reconciliation`（工程侧 `.trae/specs/f32-guidance-reconciliation/`）；`.eureka` 侧 canonical 补注落 `rules-0.md` §8.1 + `rules-7.md` §十；skills 的 GN-004 提醒改为「可在自身委派范围内自行发起并闭环；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接」。
- **对齐**：根 `AGENTS.md` + `.opencode` + `.eureka` 三面 sync；事故档 = `.trae/documents/20261017_模块0_规则载体误导一级事故.md`。
- **状态**：**已闭合（2026-10-18 人类批准「批准F32闭合」）**；W1 已恢复续推。
- **二次更正（2026-10-17 晚，人类指令）**：① **GN-004 方向**——子代理可在自身委派范围内自行发起并闭环审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。② **委派深度语义**——废止「L1→L2→L3 / 根→分支→叶」固定层数模型；**深度自定、不设上限**（层数由闭包结构涌现——越抽象 / 越上层任务可能越深；相对词：拉起方 / 被拉起方 / 上级链 / 自身委派范围 / 越级；准入三问逐层过）。修正面 = `.opencode` / `.eureka` rules 与 skills + 根锚点 + modules 侧提示（`.trae` 遵令未触）。
- **清污批（2026-10-17 晚~10-18，随 f32 闭合）**：① `rules-7` §〇 集群假设——去《AC 技术报告》旧参照系辩护 / 引注 / 边界声明，改直接指引；§七-3 去「平台禁嵌套时代」旧情况句；② 两族（Geass/Homura）治理工艺自 `rules-7` 移除（§一 治理族子节 / §七-6 / §八-1 / §九 / §十 K3 尾句）→ 补入各自提示词（`.eureka/agents/*` + `modules/*/agent_config/*` 双落点「拉起路径」段）；③ 「opencode 工具约定」→「工具约定」（`.opencode` skills 12 处 + `.eureka` skills 5 处标题 + 迁移工具同步 6 处）。

## 三、旧名与别名沿革

- rules-1 检查点类推进秩序：S0 定向闭合→S1 分叉对抗→S2 边界冻结→S3 分解构筑→S4 并行推进→S5 核验→S6 价值闭合交付→S7 演进维护（旧 8 阶段名:"需求分析/多方案对抗/契约冻结/模块化拆分/并行开发/契约校验/合流交付/运维"——旧名别名不再随表保留）。
- 「表C」（rules-1 旧结构句柄）已移除，对应信息以正式条款承载。

## 四、暂名登记

- `kongming-spec-forge`、`gn004-eurekaspec-review`：**f25 暂名**（f25 spec §九 开放项）——定名后全局同步。（f23 对 gn004-eurekaspec-review 为前置引用。）

## 五、清扫记录（自主体文件的迁出登记）

- 2026-10-16（f23 E5/V7a）：rules-0~8 内 `v6版` 标注、`继承自: AC范式v6 §…` 代码注释、解锁注记、修订注记、旧名别名、暂名词、trae 参考系字样等，经清扫迁出/收敛至本文件；主体文件保持干净指引。**口径**：`trae` 字样清扫的对象 = 历史性指称；**`.trae/` 路径引用（开发侧落位指向）为有意保留**（如 rules-5 / rules-7 的开发侧落点示例）——非残留、勿再清（GN-004 T3 观察项 C）。
- 2026-10-16（f23 V7a · rules-1 / rules-2 清扫细化）：
  - **rules-1**：标题「(v6版)」与「修订注记（泛化改造版 · 2026-10-16）」迁出；阶段表「旧：xxx」括注与「coding 域原形态」列迁出（需求分析 / 多方案生成与融合 / 契约冻结 / 模块化拆分+AGENTS 生成 / 并行开发 / 契约测试+合规检查 / 合流交付 / 运维变更）；「表C」改写为正式条款（映射外件）；「（暂名）」括注与「规划体系暂名，定名后同步」注记迁出（名称登记另见 §四）；cross-branch-coordination 改名注记（TSL / 石心十人之律 / tenstoneheartslaws）迁出；「原 S5「契约校验」」「升级后的 s0402」「（原三重闸门）」「（升级形态）」「（更新版）」「原「Skill 目录」列已剔除」等历史句柄清理；表 A 列头「新增涵盖 / 变更」改「涵盖」、单元格变更史措辞（集群泛化 / 升级：三重闸门 → 多证据源 / 维持（残留清除）/ 新增涵盖）中性化为现行表述——实质信息保留。
  - **rules-2**：frontmatter 与标题「v6版」字样清理；「（eureka/AC v7 独有）」→「（eureka 态独有）」；§1.3 锚点区与锚点草稿区段由自证式（此地无银）写法改写为直写引导（写入分工 / 起草 / 提呈与冻结 / 域外指路（Geass）），信息与效力保持。
- 2026-10-17（f23 V7a · rules-5）：① `(v6版)` 标注与 `继承自: AC范式v6 rules-5 §2.4` 代码注释删除；② 「v6『spec 三件套』在 eureka 语境重构为四件套」与「v6 旧约束升级」等沿革/对比句删除（现行表述 = 「任务级锚点（四件套）」构成）；③ 标题与优先级声明「锚点与双文档体系规则」改题「锚点与人机双向可读体系规则」——「双文档」（README / AGENTS.md 二分）被「人机双向可读」精髓取代（§五 重构：可读性谱系〔人机双向可读硬要求 / 机读优先〕+ README 可读性硬要求 + rules-8 关系显式化）；④ §6.1「新增（eureka 态）」版本标记并入正文；⑤ §6.2 旧指称（`s0301-AGENT` / 原 `s401` / 「无『总控调度 Skill』独立载体」）删除，重写为事项→承载调用指引（`geass-contract-forge` / `homura-agentsmd-forge` / `anchor-purification` / rules-8 / GN-004 task 拉起）；⑥ §4.4「闭环纪律（追踪标识 → 端到端链路）」改为无状态裁决表述（对齐 rules-0 §四-6）。
- 2026-10-16（f23 V7a 批 · rules-3 / rules-4 / rules-6 三本清扫）：`v6版` / `v6新增` / `AC范式v6` 字样共 16 处、`继承自: AC范式v6 §…` 注记共 3 条、历史谱系注 2 处（rules-6 §五 问题文档模板源自 v6 期 s302；§八 s0401 源自 v6 期 s401）——逐条迁出登记；三本主体仅留干净指引。
- 2026-10-16（f23 V7a · rules-0 / rules-7 / rules-8 主线清扫）：
  - **rules-0**：`(v6版)` 标注、description 沿革句（"由v5.3个人规则完整增强而来"）、`继承自: AC范式v6 §…` 注释 14 条、2026-10-05 解锁注记迁出；`notify_user` 全量改 `question` 提呈（附文件受审）/无状态裁决（含 §四-7 SIGNAL 表、§四-7.1/7.2、§四-8 闸门与降级、§四-8.0 提呈）；plan 模式残留（"Plan/Spec"→"Spec"、plan 文件/plan.md）清理；§四-10「public 保护」此地无银段重写为「契约变更通道（Geass 唯一）」（直写 + `governance_submit` 调用固化）；§四-6「请示闭环追踪（追踪标识/悬空请示）」改为「请示无状态化与闭合」；§四-4 补入**委派倾向（默认下沉）**（清晰闭包默认委派 + 性能投影对冲，机制指针 rules-7 §〇/§七）。
  - **rules-7**：`(v6版 · 集群调度重构)` 标注与修订注记块迁出；trae 参考系对照句清理（"eureka 委派前提"直写）；解锁注记 ×2 迁出；**治理族拉起表述修正**（§一 表/§七-6/§八-1：可被任意执行者〔含子代理/嵌套子代理〕经治理上交通道拉起；"不得 task 直拉"= 绕过裁决与派发链的违纪路径——非能力限制）。
  - **rules-8**：`（AC 范式下一代规则能力）` 括注、【过渡期声明】【与既有规则的关系】、§一 动机论证段（1.1~1.3 无处安放/装不下/本质论证——report/paper 内容）、§二 过渡期承载话术、§九「与 AC v6 本体的关系」全表迁出；§一 重写为「定义与识别」（定义 + 自查触点 + 判据指针）；结构转为直接引导（定义→判据→效力→施工→路由→晋升→术语→mapping）。
- 2026-10-17（f23 · 第 20 条锚点落点落地）：`.eureka/.anchors/` 主收纳建立（`specs`/`documents`/`state`/`craft`/`.anchor-drafts` 分区 + README 路由声明）；rules 引用径改（rules-0×8、rules-5×3、rules-6×6 的 `.eureka/documents|specs` → `.eureka/.anchors/…`）；rules-7 §四 落位指向具体化；rules-8 §5.1 补 craft 落点（独立分区/分类命名）；rules-5 §一 补「落点与路由」条款（四类归位：状态机/任务·冻结/全局/工艺）。**开发侧不跟**（独立迁移批另议）。
- 2026-10-17（f23 V7c-2 批 · skill 融合归档 + 元污染清扫 + description 重写）：
  - **融合归档（renumber_map §三 不对称项落地）**：`s0201-generating-global-contracts` 残余行为面（生成 Action Flow 1~8 / 三值状态 / 契约一致性结论 / GN-004 提醒与未闭合项清单）改造为 `G1-geass-contract-forge` 新参考卡 `references/生成卡.md`（§E；D3「机制锚定」说明段剔除、引用适配 S2/S3/S7 现名）；`s0301-generating-agent-rules` 残余行为面（模板宏骨架四强制部分 + 规则字段绑定表 / Action Flow / 三值状态与验收记录格式）并入 `G2-homura-agentsmd-forge` 新参考卡 `references/模板宏骨架卡.md`（§E）；两卡均已在 G1/G2 SKILL.md 索引同步登记。**原目录整目录移出活性区（原样保留、不清理——历史原样）**：`archive/skills/s0201-generating-global-contracts/`、`archive/skills/s0301-generating-agent-rules/`。**迁移适配说明**：两件原技能级准入自检字段（`frontmatter 合规` / `description 触发命中` / `首步独立执行`）属原技能形态（点名 instrument 卡无 frontmatter/description 语义），未随迁——原文件归档原样保留可回溯。
  - **M4-tenstoneheartslaws（TSL）元污染清扫**（人类第 27/28 条）：SKILL.md 尾部「来源 + 修订记录」块整块迁出——v1 = 首版（F22 支线 E1 / T4）；v1.1（T11 单写者，2026-10-07）= 识别义务「跨支线」限定（D-1）＋ description 角色枚举补「人类端点」（P1）＋ 破环就地 / 呈裁边界（W-3/B2-W3）＋ §十 唤醒实测回填（W-1/B2-W2）＋ 并发追加编号卫生（P2），依据 = `test_reports/skill_cross_branch/**` 各轮提案与回归证据；「后续修订走单写者流程（详见支线 spec）」句同步迁出；v1.2 / v1.3 完整修订记录已在技能自身 `HISTORY.md` §六（本批未动该册）。「定名」事件行改直书名称（石心十人之律）；正文内版本标（`§五·补，v1.2` / `监听说明（v1.2）` / `监听检测（v1.2 / I-11）` / `（v1.2 增补层）`）归一（只删版本标记、语义不动）；references 01~06「增补层（v1.2，2026-10-08）/（v1.3，2026-10-09）」版本日期标记归一为「（监听）/（任务安排收束）」；`06` 首「来源（人类指令）」句归一为边界句（人类 2026-10-08 指令「补『监听』步骤，否则异步协同停滞」变更记录性来源句——全文见技能自身 `HISTORY.md` §六 v1.2 条目）、尾「修订」句迁出；`skill-canvas.md`「来源 / 制作纪律」行与「交付记录」节迁出（F22 E1〔批 2 / T4〕首版、T5 同期交付、T8/T11 后续、canvas 调用痕迹 = `test_reports/skill_cross_branch/traces/T4_trace.md`）。**保留（经判定属冻结保真机制 / 材料性引用）**：references 各册「来源：设计稿 v2（冻结输入；逐段对照搬入，未增删条款）」及其「设计稿 v2 第X部」谱系、`05` 一手素材引用（`.trae/documents/20261007_…F20F19…md` 等）、`04` 制作流程现场定义。
  - **X1-anchor-purification 元污染清扫**（人类第 28 条）：SKILL.md 首部「版本：当前 v8（2026-10-14）」版本戳归一为纯 HISTORY 路由行（原「当前 v8（2026-10-14）」为 v8 批「执行面零版本痕迹」自述的残余戳记）；§4.1「本技能此前只回答『怎么压』」历史句柄直写化；`skill-canvas.md`「版本：当前 v8」同法归一；`references/write-safety-and-routing.md` §三「此前净化只回答「怎么压」」「本技能此前只有『抽离』，缺『落位与路由』」两处历史句柄直写化。**保留（经判定非元污染）**：`.trae/` 路径引用（体系坐标，V7a 误报保留先例）；「（教训：不同工具口径差 2.3 倍…曾让整张体量对账表失真）」等事故教训（效力性 rationale）；`scripts/` 内 `v7：` 维护注释与 selftest 说明串（维护者面代码注释，不进入 agent 调用路径——随本批报告登记备查）；references 内材料 / 索引 / 命名规范性引用（`<旧名>_v1_<日期>快照.md` 等）。
  - **S5-multi-evidence-closure description 重写**（人类第 34 条）：frontmatter description 由「自说明式」改写为「召回动机式」引导描述——以「当需要交付 / 制定规划（或核验闭合、预防假闭合）时应主动调用本 skill——以多证据源独立闭合方法论……」为主干；354 字符（≤1024 平台硬限）；语义要素（交付人类 / 制定规划 / 核验闭合 / 防假闭合四场景、四阶段证据源布局、独立性分级与升配、机器覆盖最大化 / 人类带宽守恒、前端实例章三重闸门）全保留；frontmatter 其他字段零改动。
  - 快照 = `test_reports/f23/snapshots/V7c2_pre/`（17 件 + `manifest_sha256.txt`）；活性区残留复检（本批对象）：s0201/s0301 已移出 `skills/`；M4/X1 活性文件 `trae` 字样复检 = 0（例外仅 `.trae/` 路径引用与 `purify_scan.py` 的 `_under_trae` 代码标识符——均属 `.trae` 目录语义）。
- 2026-10-17（f23 E5c 批 · 人类审查 7 条响应；方案 = `.trae/specs/f23-ac-paradigm-migration/ledger/human_review_20261017.md`）：
  - **#1 旧编码直书化**：rules-1 表 A（S0/S1 未迁件标「未迁·预留 `S0-*`/`S1-*`〔规划链条目落地归位〕」；s0201/s0301 清理为 G1/G2 提法；S6 行暂名注）；表 B（`kongming-spec-forge`/`eureka-migration` 加「暂名·未落地」）；rules-3 §七 → `G1-geass-contract-forge`；rules-4 §六 → `G2-homura-agentsmd-forge`（顺清旧码 `s304`）；S2/S3/S7×2 内旧码引用清理。
  - **#4 S4 吸收退役**：残余行为面逐项对照归 rules（写前闸门 → rules-0 §四-7.2/§四-10；破坏性动作请示 → §四-7 L3；变更档格式 → rules-6 §五；行为面→承载位对照表落盘 = `A_rules/s4_absorption_map.md`；引用面处置台账 = `A_rules/eureka_s4_refs_disposition.txt`）；无承载项以最小补句落 rules-0 §四-7.2「授权与高危面注」（「授权不替代闸门」明文 + 入口文件高危面）；`skills/S4-safe-file-writing/` 归档 `archive/skills/`（sha256 `34d0a5b46e52a1c98642ea9bea30f02744c6ba3db3318e19f79abb5679089c9d`）；rules-1 表 A 留退役指路。
  - **#2 Homura 删句**：「本代理不承载其方法内容。」删除（前句已表意；身份性否定句有反向固化风险）。
  - **#3 S3 独立调用面**：S3 description/作用区补定位句（未经规划链装配时为独立调用面；已装配以装配件为准）。
  - **#5 元污染**：S5 首部/S2 头部/S7 等迁移批号与日期痕迹直书化（活性声明面清零）。
  - **#6 S5 补 ref**：新增 `references/多证据源布局手法.md`（232 行）+ `references/前端实例章-三重闸门细则.md`（127 行）；外指针双写化（自含 + 本工程实例非绑定）；逐段「参考思路·不得搬运」标注（29 处）。
  - **#7 路径泛化**：S7×2 / G1 / X2 / M4-03 / X1（定位句 + 正本引用）/ rules-5 / rules-7 统一「语义优先 + 本工程现态示例」；保留类 = HISTORY 册 / M4-05 一手素材 / X1 scripts（维护面）。
  - **README 净化（本节承收录）**：`.eureka/README.md` 迁移过程态迁出——原「改造版/维持版」逐本说明与 D1~D4 判定批号、件改动过程与行数（83/126/171 等）、「16 件落位（2 件待后续）」计数、「本批次之外（E4/E5）」安排——**其中 D3「投影保留（不退役）」判定已被 #4 吸收方案取代（失效登记）**；README 重写为干净现状版（结构表 + 13 件活性清单 + 归档/未迁件登记 + 指针）。
  - 快照 = `test_reports/f23/snapshots/E5c_pre/`（`A_rules/` `B_skills_s/` `C_skills_gxm/` `D_readme/`）。
- 2026-10-18（f23 E6 更正批 · 二级对齐事故）：s0101/0102/0103 → `.eureka/skills/` `S0-requirement-closure-structuring` / `S1-generating-multiple-schemes` / `S1-merging-schemes`（通用形态 + 集群升级层「单件双模」）；rules-1 表 A S0/S1 行「未迁·预留」→ 已落位实测件；README 活性 13→16。登记 = f23 `ledger/E6_s0s1_conversion.md`。
- 2026-10-18（f23 E6b 微调批 · 人类复核驱动）：三件集群升级层微调（结构对齐检查 / 维度决策分层 / 分层回抛 + TSL 协同态合流）+ M4 描述补「TSL＝协同纪律的缩写」；双通道全绿 + GN-004 警示放行（F1/O3 修正已落）；**E6/E6b = 人类批准「批准批核」闭合**。登记 = f23 `ledger/E6_s0s1_conversion.md §十` + `.trae/documents/20261018_模块0_E6b升级层微调优化.md`。
- 2026-11-01（f25 W1 A 批 · 规划体系落地）：新增 `skills/kongming-spec-forge/`（SKILL.md + references×4，装配登记留占位待收口）、`skills/gn004-eurekaspec-review/`（SKILL.md 无 description + references/{判据执行卡,探针协议卡}）、`specs/_template/`（spec/topology/tasks/checklist/note 五模板）、`documents/.gitkeep`；rules-1 三问钩子双本落地（`.opencode/rules/rules-1.md` 追加、`.eureka/rules/rules-1.md` 追加 + S0/S6/表 B 三处标记翻转，`eureka-migration` 保持预留）；FC12 判据镜像对账差异清单空（对账器红先证双成立）。**A 批未闭合**（C1 装配正文待 MIS-1 收口、通道 B 无窗口 = 当前不可判定）。证据 = `test_reports/f25/w1/`。
- 2026-11-04（E 系列命名 · 人类指令）：产品侧规划/审查 skill 定名——`kongming-spec-forge` → `E0-kongming-spec-forge`（规划链入口）、`gn004-eurekaspec-review` → `E1-gn004-eurekaspec-review`（T1 审查仪器）。E = eureka 产品侧规划/审查系列；E0/E1 按 pipeline 顺序。同步：目录、`name`、标题、references 自名、`.eureka/README`、`.eureka/rules-1`、`.eureka/agents/GN-004`、`.opencode/rules-1`、`.opencode/agents/GN-004` 的 active 引用。历史 `.eureka/documents/` 旧名保留不重写。E0 正文去除具体审查 skill 点名，改为「递交 GN-004 独立审查（T1；由 GN-004 自行点名其审查仪器）」。
- 2026-11-04（E 系列 → 四系归位 · 收尾 2026-11-07）：`kongming-spec-forge`/`E0-kongming-spec-forge` → `X4-kongming-spec-forge`（X 系 meta/tooling；`X3-*` 保留迁移工具，故用 X4）；`gn004-eurekaspec-review`/`E1-gn004-eurekaspec-review` → `G3-gn004-eurekaspec-review`（G3 = README 预留「规划审查仪器」）。同步 active 引用：目录、`name`、标题、references 自名、`.eureka/README`、`.eureka/rules-1`、`.opencode/rules-1`、`.eureka/agents/GN-004`、`.opencode/agents/GN-004`、`.trae/documents/AC核文件/words.md`（live GN-004 prompt `prompt_ref`）、根 `AGENTS.md` 白名单；E0 去除具体审查 skill 点名（统一「递交 GN-004 / 由 GN-004 自主点名其审查仪器」）。审计：20 skill + 9 rules 全量反例/缺口审计（非全套 Popper's Sword）+ 独立 GN-004 复核；in-scope PASS / 新 HARD=0；clear 修复 = S3 补 GN-004 闭门 + rules-4:54 契约变更路由改治理正途（`governance_submit` contract→Geass / `G1-geass-contract-forge`）；possible 不修（S2→G1、S7→G1、G2 域声明、rules-2 等）。变更档 = `.eureka/documents/20261104_模块0_eureka-skill改名与GN004纪律审计.md`；证据 = `test_reports/eureka_skill_audit_20261104/**`。历史旧名行（本文件上列）保留不重写。
- 2026-11-07（X4 / G3 生产化口径 · 人类指令「四仓全修」）：X4 去除 T1，改为直接点名 `GN-004`；自检深页 `T1自检视图.md` → `自检视图.md`。人类 `[V]` 后新增「点名 Homura 固定锚点」门：草案 `.eureka/specs/<task>/` → 固定 `.eureka/.anchors/specs/<task>/`；固定完成前不得进入执行。四锚定位统一：草案 `.eureka/specs`、固定 `.eureka/.anchors/specs`、状态 `.eureka/.anchors/state`、其他草稿 `.eureka/.anchors/.anchor-drafts`；rules-0/1/2/5、`.anchors/README`、G2、X4、模板、`eureka-migration` 同步。四仓：eureka `.eureka` / `.opencode` / native `.opencode` 的 X4 三副本同步；机械化无 X4/G3 = no-op，rules-1 路径注同步。GN-004 复核 = CAUTION-PASS（HARD=0 / SOFT=8，已就地处理可执行项）；变更档 = `.trae/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md` + `.eureka/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md`；证据 = `test_reports/kongming_homura_anchor_20261107/**`。**人类本轮指令「四仓全修」作为本批 `.eureka/rules-0/2/5`、`.eureka/.anchors/README`、`.eureka/skills/G2`、`_template` 与 native GN-004 prompt 的显式写授权留痕；AGENTS §4.1.1 例外矩阵待主线程补登/裁定。**
- 2026-11-07（更正上条）：AGENTS §4.1.1 例外矩阵已于 2026-11-07 05:54 补登（`.eureka/rules-0/1/2/5`、`.eureka/.anchors/README.md`、`.eureka/skills/G2-homura-agentsmd-forge/**`；单次授权、不泛化）；上条「待主线程补登/裁定」已由本行取代。GN-004 复审最终 CAUTION-PASS（HARD=0 / SOFT=5）。
