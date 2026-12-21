# 11 · Homura 提示词与机械头重设计（宏观设计 / 独立审查）

> **性质**：宏观设计 / 独立审查 / 取证。**未改任何 prompt、schema、44 篇文档、UI、core/validator/producer、`public/`、`.eureka/` 四锚**；未启停 dev/核/桥；未跑 live/1e6。唯一写面 = 本文件。
> **日期**：2026-11-18　**角色**：lelouch/Zero 权威支线下的独立宏观设计叶。
> **读法**：`[事实]` 均带 `文件:行` 或当前快照统计；`[推断]` / `[设计判断]` 是建议，不作闭合依据。本文可以推翻 VSCI / 现有机械头设计，但必须给证据与代价。

---

## 0. 结论速览

| # | 问题 | 结论 | 关键依据 |
|---|---|---|---|
| 1 | Homura 提示词是否存在元污染？ | **是，且是结构性的**：规则解释、塔层语言、两个无关业务域、重复规则本压过了“怎么写机械头”。 | §2；prompt 多处 |
| 2 | VSCI 是否过时？ | **作为人类语义合同过时；作为内部 fold 代数未过时**。V 把“声明自称”冒充“已验证”，I/C 是机器包装项，不应与 S 并列展示。 | §3；`core/state_vector.py` |
| 3 | 机械头应服务三方？ | 用**三层合同**：机械头只存“可机判的最小声明 + 显式关系”；人类投影由 UI 计算；push 只读 fold 卡，不读叙事。 | §4 |
| 4 | 关系缺失？ | 当前 **anchor↔anchor 语义关系 = 0**；`supersedes` 44/44 为 self（no-op），`refines` 只有 cluster→scope，`evidences` 是来源不是对象关系。 | §1.4；`real_snapshot.json` |
| 5 | 关系模型？ | **显式、有向、可验证的 6 类边**写入可选 `relations[]`；派生边（part_of / at_time / cluster）不写入；UI 只在焦点态画 1 跳。 | §5 |
| 6 | 先改 UI 还是先改契约？ | **先改 UI 的人类语义与空关系态，再上 v2 可选 `relations`**；44 篇全量改名是 V3 的高代价选项，不是最小路径。 | §8 |

**一句话**：Homura 现在被写成“规则执行者 + 校验器说明书”，而不是“锚点正式化者”；机械头把内部 lattice 的字段当成了人类合同，却没有一条 anchor↔anchor 关系。VNext 应把 **关系** 变成一等公民，把 **VSCI 降为内部投影**，把 **prompt 收回业务边界**。

---

## 1. 事实基线

### 1.1 Homura prompt 三份同文 / hash / 结构

| 路径 | SHA-256 | 字节 | 行 |
|---|---|---|---|
| `.opencode/agents/Homura/prompt.md` | `BD7ADEA897E1B0F8F8C930093C62D6FD726D194F12F002BAEA2D21106008CB29` | 23,381 | 344 |
| `.eureka/agents/Homura/prompt.md` | 同上 | 23,381 | 344 |
| `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` | 同上 | 23,381 | 344 |

`[事实]` 三份逐字节相同（SHA-256 一致），LF、无 CRLF。配置 `modules/模块2_状态投影引擎/agent_config/Homura/Homura_config.json:1-125` 给 Homura `write ** allow` 但 deny `public/**` / `modules/**`，工具表仍含 Trae 时代名（`SearchReplace` / `SearchCodebase` / `RunCommand`，`:114-124`）。

`[事实]` prompt 的结构（按标题）：
- 角色定位（`:6-18`）→ 职责边界（`:20-33`）→ 锚点净化（`:35-46`）→ 锚点可读性（`:48-57`）→ 工程仓自我认知 AGENTS.md（`:59-77`）→ 状态写入流程（`:79-137`）→ 判定依据（`:139-144`）→ 行为准则（`:146-151`）→ 现行锚点体系与机械头操作卡（`:153-344`）。

### 1.2 机械头：14 必填 + 额外字段禁令

`[事实]` `public/schema/anchor/anchor_header.schema.json`：
- 文档级 3 必填：`schema` / `scope` / `claims`（`:8-12`）；`additionalProperties:false`（`:6-7`）。
- claim 级 **恰好 14 必填**：`id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`（`:191-206`）。
- `additionalProperties:false`（`:188-190`），notary 派生字段（`basis_key / content_hash / created_at / updated_at / closed_at`）不能进块。
- **没有 `relations` 字段**：顶层 properties 只有 `schema/scope/claims`（`:13-33`），claim properties 只有上述 14 项（`:207-302`）；唯一关系性字段是 `supersedes`（`:248-260`）。
- `subject.kind` 五值：`checkpoint/task/document/artifact/other`（`:50-57`）；`claim_type` 六值：`closure/evidence/coverage/counter/craft/custom`（`:219-228`）。

`[事实]` prompt 的机械头操作卡也写“每个 claim 恰好 14 字段”（`:207-208`），并给出完整 closed / open 两个 JSON 模板（`:174-239`）。但同一 prompt 的“状态写入流程”又写“三段交接（v2 锚点 schema，**16 必填字段**）”（`:112-126`）——这是把 **`.anchors/state` 运行态旧 schema（16 项）** 与 **文档级 `anchor-header/v1`（14 项）** 混在同一节，属于事实层面的双 schema 冲突。

`[事实]` 44 篇 h14 文档（`test_reports/f37/hsg/h14/documents/*.md`）全部为 `anchor-header/v1`；44/44 单 claim；`claim_type` = 30 closure / 14 evidence；`status` = 32 closed / 11 declared / 1 unverified；`authority` = 35 human / 8 gn004 / 1 none；`generation` = 42×3 / 2×4；`evidence` 每条 4 或 5 项；`valid_until` 44/44 只有 `dependency`；`provenance` 44/44 `declared`。

### 1.3 VSCI 的来源与消费者

| 层 | 事实 | 位置 |
|---|---|---|
| 定义 | `State(scope) = (I,V,C,S)`，I=intact/tampered/unknown；V=valid/suspect/invalid/unknown；C=complete/incomplete/unknown；S=settled/open/conflict/unknown | `.trae/specs/f37-homura-s-gun/spec.md:154-161` |
| 实现 | 有限链 + join；`V` 由 `asserted_status` token 映射；`S` 由 `status` 映射；`C` 由 6 个完整性字段缺失数；`I` 由 `status=tampered` | `core/state_vector.py:52-75, 222-275` |
| 聚合 | cluster 状态由 `StateVectorFolder.from_leaves` 计算；critical 谓词另算 | `core/state_vector.py:338-362`；`core/fold.py:367-402, 316-364` |
| 人类映射 | UI 把 `V` 标为“验证”，非 valid 标“未验证”；`I/C` 标“完整性/完备性”；`S` 标“闭合” | `ui/src/constellation.js:276-303, 1448-1451`；`ui/src/real_model.js:251-291` |
| push | cluster condition 由 `critical_reasons` + `(I,V,C,S)` 决定；`meaning/action` 模板按 condition 填充 | `signal_api/templates.py:22-79, 85-125`；`signal_api/push.py:194-221` |

`[关键事实]` `V` 的唯一输入是 `asserted_status` 的 token 白名单（`core/state_vector.py:69-71, 249-261`）：
- `supported|valid|ok|closed|已闭合|通过` → `valid`
- `suspect|unverified|pending` → `suspect(1)`
- `invalid|refuted|rejected|failed|failed_` → `invalid(1)`

也就是说，**V 不是验证结果，而是“声明文本自称属于哪一类”的分类结果**。authority 是另一个字段，I/C 是包装检查；VSCI 的四个分量并不回答同一个层次的问题。

### 1.4 当前关系数据统计（`real_snapshot.json`，`generated_at=2026-11-18T11:49:09Z`）

`[事实]` 顶层：`scope=f37/homura-s-gun`；`members=44`；`clusters=2`；`root=sha256:874ec35b…`；`counts.claims=44`；`state_counts.S={settled:32, open:11, unknown:1, conflict:0}`；`state_counts.V={valid:32, suspect:12}`；`I={intact:43, unknown:1}`；`C={complete:44}`；`counts.claim_type={closure:30, evidence:14}`；`counts.families={state:36, craft:5, structural:3}`；`counts.authority={human:35, gn004:8, none:1}`。

| 视图 | 节点 | 边 | 边类型 | 语义判断 |
|---|---|---|---|---|
| `constellation` | 46（44 anchor + 2 cluster） | 44 | `part_of` 44 | anchor→cluster 容器归属；不是对象关系 |
| `task` | 47（44 anchor + 2 cluster + 1 scope） | 46 | `part_of` 44 + `refines` 2 | `refines` 仅 `cluster→scope`（`ui/snapshot` 中 `views.task`），不是 anchor↔anchor |
| `evidence` | 101（44 anchor + 2 cluster + 55 evidence） | 228 | `evidences` 184 + `part_of` 44 | 来源引用；55 个来源节点；3 个来源被 44 个 anchor 共用 |
| `time` | 46 | 87 | `part_of` 44 + `at_time` 43 | `at_time` 是按 `asserted_at` 排出的线性链，不是语义关系 |
| `responsibility` | 50（44 anchor + 2 cluster + 4 owner） | 95 | `owned_by` 51 + `part_of` 44 | `owner` = `authority.kind:actor`，是授权者不是责任归属 |

`[事实]` 184 条来源引用去重后 55 个来源；度数分布是 **52 个来源各 1 条 + 3 个来源各 44 条**：
- `test_reports/f37/hsg/h14/a/inventory.json`（44）
- `test_reports/f37/hsg/h14/b/classification.json`（44）
- `test_reports/f37/drift/migration/MIGRATION_RECORD.json`（44）

`[事实]` 44/44 claim 的 `supersedes` 都等于自身 `id`；validator 的 L-06 在解析 `supersedes` 时**排除 self**（`validators/anchor_validate.py:1774-1778`），因此这些 self 指向落入“外部 target 不在本批、不判定”的 note（`:1791-1801`；`validators/README.md:104-106`）。**`supersedes=self` 不是关系，是 no-op / 语义噪声。**

`[事实]` 44 个 `subject.id` 两两不同，没有同一 subject 的多 claim（closure 与 evidence 集合不相交）；因此“同主体派生关系”在当前语料也是 0。

`[事实]` spec 曾要求 task 锚点带 `relations`（`part_of / evidence / supersedes` 如存在，`.trae/specs/f37-homura-s-gun/spec.md:548`），并定义了语义关系图类型 `part_of/depends_on/evidences/refines/supersedes/conflicts_with/applies_to/owned_by`（`:180`）、`refines` 渐进明细（`:184`）。**但 `anchor-header/v1` 没有 `relations` 字段**；spec 的要求没有落进机械头契约。

### 1.5 push 逻辑现状

`[事实]` push 是 **cluster 级**，不是 anchor 级：
- 边界：`session_start / session_resume / pre_closure / pre_high_risk`（`views/common.py:29`）。
- 入口：`push(boundary, leaves|constellation, card=None, delta=(), budget=8, ...)`（`signal_api/push.py:274-364`）。
- 构建：没有 card 时先 `fold_constellation`，再 `build_card`（`:288-293`）；每行一个 cluster，格式 `[severity] key | anchors=N | I=… V=… C=… S=… | meaning | action`（`:214-221`）。
- 预算/不静默截断：默认 8；critical 超预算仍保留并写 `over_expected/over_reason`（`:15-17, 323-331`）；OK 时只有一行 `OK`（`:239-243`）；`validate_push_card` 保证非 OK 项有 `meaning/action`、critical 不被静默丢弃（`:224-271`）。
- 模板：`condition → meaning/action` 固定表（`signal_api/templates.py:22-79`）；condition 优先级中 authority 先于状态（`:85-125`）。
- 实际接线：`ui/live_snapshot.py:578-583` 会调用 `push_api`；但**当前 V2a 页面使用的 `ui/real_snapshot.py` 不生成 `push`**（`build_snapshot` 返回 `:509-539` 无 `push` 键），`ui/src/constellation.js` 只读 `/api/summary`（`:34, 375-395`），不渲染 push。旧的 `ui/react/src/dom.js:64-90` 有 `renderPush`，但不在当前 vanilla 页面链路。

`[事实]` push 不含任何 anchor↔anchor 关系；它只汇总 cluster 的 `critical_reasons` 与 VSCI 状态。

---

## 2. 元污染审查

> 判据：这段文字是否帮助 Homura 完成“读文档 → 写/修正机械头 → 校验 → 提交”的业务？如果它主要在解释规则层级、治理权力、其他业务域，或复述代码/校验器实现，就是元污染。**必要的元纪律**（身份隔离、写权边界、三值闭合、写后校验）保留，但压到一行并放到正确位置。

| # | 位置 | 问题语句（摘） | 为什么是元污染 | 影响 | 建议改法 | 判定 |
|---|---|---|---|---|---|---|
| M1 | prompt `:12-16` | “状态写入权是最高权力……篡改或选择性提交状态 = 行使未被授权的认知权力” | 塔层/权力哲学语言；不告诉模型怎么写，只告诉它“这很重要” | 模型把注意力花在自我正当化/过度解释，甚至因“最高权力”而不敢写 | 压成一句：“每次写入必须有事件流支撑；禁止无声覆盖或选择性提交。” | 业务噪声（底层约束必要） |
| M2 | prompt `:18` | “本代理经治理上交通道被拉起……不得经 task 直拉” | 派发机制事实，不是写机械头的业务 | 与具体工具面耦合；工具面变化后 prompt 失真 | 移到 agent 配置/派发说明；prompt 只留“你是被派发的正式化者” | 必要元纪律，位置错误 |
| M3 | prompt `:29-33` | “写前闸门全景（本域与他域）……本域不是全系统唯一闸门——各域闸门各守其面” | 规则关于规则的边界辩护；在 prompt 内解决 jurisdiction 争议 | 模型花推理在“我该不该管 public/AGENTS.md”，而不是 header 字段 | 换成一张 3 行写面表（可写/只读/禁写）；jurisdiction 细节放规则正本 | 业务噪声 |
| M4 | prompt `:35-46` | “锚点净化：提醒职责与执行前提……显式提醒上级线程……由主线程判断是否独立召回一个独立 Homura” | 整个“锚点净化”是另一个业务域，且含层级/召回语言 | 角色稀释；Homura 可能把“净化”当主任务，或反过来对当前任务分心 | 整节移出；需要时由独立 skill/独立派发触发 | 业务噪声（无关域） |
| M5 | prompt `:59-77` | “工程仓自我认知（AGENTS.md）……写入权维持人类……未裁前生成件落位维持现行工具生成路径” | 另一个业务域（AGENTS.md 生成/稽核），且含未决的写权协商 | prompt 变成多业务规则合集；模型难以判断“现在到底做哪件” | 整节移出到 `G2-homura-agentsmd-forge` 的触发说明；prompt 只留一行“AGENTS.md 任务另按点名 skill” | 业务噪声（无关域） |
| M6 | prompt `:84-106` | T0/T1/T2 分级、`allow/escalate/deny`、“若工具面不提供接口则按同一分级判据自行判定” | 在 prompt 里内嵌了一套 U2 写前判定引擎；与 `produce_write_before_decision` 双源 | 代码与 prompt 漂移；模型可能自创 tier 或把“声明级”当“记录级” | 只留：“先调用 `produce_write_before_decision`；不可用则 `escalate`，不得自行降级。” | 业务噪声（重复规则引擎） |
| M7 | prompt `:110-126` | “三段交接（v2 锚点 schema，**16 必填字段**）” | 把运行态旧 schema（16 项）与文档级 header（14 项）混写；同一 prompt 后文又说 14 项 | 模型可能写 16 项旧 schema 进 header（多字段 → AH-SCHEMA），或拒写合法 14 项 | 明确分节：“运行态 `.anchors/state`（旧 16 项，仅运行态）” vs “文档级 `anchor-header`（14 项 + 可选 relations）”；字段表二选一，不并列 | **结构缺陷（最高优先级）** |
| M8 | prompt `:139-144` | “S2 阶段以 U2 投影器……你**不自行做语义审查**（GN-004 语义审查属 S3b 范围）” | 阶段标签（S2/S3b）是历史路线图语言；且与后文 I12“Homura 必须审、修正、正式化”冲突 | 模型可能以“S2 不做语义审查”为由不正式化，或以“S3b 才审查”拒绝判断 | 删掉 S2/S3b；改成“结构合法性由 anchor_validate；语义充分性由 GN-004/人类独立观察，不替代你的正式化责任” | 业务噪声（过时阶段语言） |
| M9 | prompt `:153-157` | “现行锚点体系与机械头操作卡（2026-11-16）……craft 是分类，不是状态” | 日期戳 + “现行”把 prompt 变成 changelog；`craft` 的 UI 分类语义被写进业务规则 | 日期一过就“现行”失真；craft 规则与 rules-8 的“非状态”表述打架 | 改成 `prompt_version` + 指向 spec/schema 的链接；craft 只留“family 是展示分类，不改变 claim 语义” | 业务噪声（版本化方式错误） |
| M10 | prompt `:174-239` | 两个完整 JSON 模板（closed/open）+ 假 hash + 假时间 | 模板是 de facto 规范；复制风险高；占大量 token | 模型容易把示例的“已闭合/human”当默认值；假 hash 可能被复制成占位 | 保留一个最小骨架（去掉假 hash，用 `<sha256:…>` 占位并注明必须实算）+ 一个“反例”；完整模板移到 schema 文档 | 业务噪声（示例膨胀） |
| M11 | prompt `:244-254` | “V/S/I/C 映射（逐字来自 core/state_vector.py）” | 把代码实现抄进 prompt；读者是“写 header 的人”，不是“改 fold 的人” | 代码一改 prompt 就漂移；模型可能按旧表写 token | 只保留“`asserted_status` / `status` 只能写哪些 exact token”的白名单；映射表移到代码文档/README | 业务噪声（代码转写） |
| M12 | prompt `:256-265` | “修正 = 新 generation + `supersedes=<旧 claim id>`”；“`craft` 手册……`status=closed/已闭合`” | 写法纪律与真实语料冲突（44/44 是 self）；craft 的闭合语义含混 | 模型按 prompt 写“旧 id”，但找不到旧 id；或把 craft 当可闭合 closure | 明确：“`supersedes` 只在存在真实前代 claim 时写；self 无效；无前代写 null”；craft 只写“描述性、非闭合权威” | 业务噪声（规则与语料不一致） |
| M13 | prompt `:281-320` | f37 11 条硬规则几乎逐字复述 spec §6.4 | 第二套规则正本；spec 一改 prompt 就分叉 | 双源；模型在两套措辞间猜测；维护者要改两处 | 删掉全文，只留“必须满足 spec §6.4 的 11 条；写后必须 anchor_validate”；需要时链接 | 业务噪声（重复规则本） |
| M14 | prompt `:322-333` | AH-POS 五条、`AH-POSITION/AH-MULTI/AH-DUAL/AH-RETIRED` 细节 | 校验器实现细节，不是写作者的决策信息（写作者只需“块在顶部、唯一”） | prompt 变长；模型把 validator 的内部规则当业务规则 | 保留两句：“唯一 header 块、位于文档最顶部；写后跑 anchor_validate”；AH 细则留 validator README | 业务噪声（实现细节） |
| M15 | prompt `:335-344` | “与既有 `.anchors` 运行态职责的并列关系……两者在同一代理身上并列，互不覆盖” | 元段落：解释“本节与上节的关系” | 无业务信息；增加阅读负担 | 删除；用一张“两个载体、两种 schema、各自触发”的表替代 | 业务噪声（元解释） |
| M16 | 缺失（`:153-344` 全节） | 没有任何一句定义“人类在星座 UI 应看到什么”“push 上下文应包含什么”“anchor↔anchor 关系怎么写” | 结构性遗漏：prompt 只优化机器合规，不优化人类信息目标 | 机械头继续按 validator 字段写，星座无法表达对象关系；push 与 header 脱节 | 新增三小节：人类投影合同、关系录入规则、push 上下文合同（见 §6） | **结构缺陷（遗漏）** |

### 2.1 必要的元纪律（保留，压到一行）

| 必要项 | 保留形式 |
|---|---|
| 无知之幕 / 身份隔离 | 一句：“不预知执行者身份；只按职能与提交物判断。” |
| 写权边界 | 一句：“只写 `.anchors/state` 与指定 header；`public/**`、`modules/**` 只读。” |
| 三值闭合、禁二值 | 一句：“闭合只能写 已闭合/未闭合/当前不可判定；不得降级为二值。” |
| 无支撑不写闭合 | 一句：“闭合声明必须有 human/gn004 支撑；无支撑写未闭合或 escalate。” |
| 写后校验 | 一句：“写后必须跑 `anchor_validate`；`block` 级即回滚/隔离。” |
| 禁止占位 / 无声覆盖 | 一句：“禁止占位锚点、批量生成、无见证闭合；修正必须新 generation。” |

### 2.2 元污染最严重的三处

1. **`:84-106` + `:139-144`**：prompt 内嵌 T0/T1/T2 判定引擎与 S2/S3b 阶段语言，直接与 U2 接口和当前职责冲突——模型会把“规则层级判断”当主任务。
2. **`:35-77`**：锚点净化 + AGENTS.md 两个完整无关业务域，占 prompt 近 1/4，稀释“写机械头”角色。
3. **`:244-254` + `:281-333`**：VSCI 代码转写 + 11 条硬规则 + AH-POS 五条，把 prompt 变成第二本规则/代码说明书；真正的业务（关系、人类投影、push）反而缺失。

---

## 3. VSCI 诊断

### 3.1 逐维判断

| 分量 | 人类价值 | 机器价值 | 过时点 | 结论 |
|---|---|---|---|---|
| **I**（intact/tampered） | 只在 `tampered` 时有价值（“可能被篡改”）；平时是噪声 | 高：完整性/篡改检测；参与 critical | 被当作与 S 并列的“进展维度”，但它回答的是“文件是否被动过” | **降级为完整性徽标/技术细节**；不作为人类主状态 |
| **V**（valid/suspect/invalid） | 中：人想知道“这条声明站得住吗”；但当前标签“验证 有效/未验证”制造了“已独立验证”的错觉 | 高：折叠/严重度/推送条件 | 输入只是 `asserted_status` 的自由文本 token；**V 不是验证，是“自称分类”** | **拆成“声明状态（Asserted）”与“授权/支撑（Standing）”**；人类标签不得叫“验证” |
| **C**（complete/incomplete） | 低：只在缺字段时有用 | 高：notary 包装检查 | 被当作与 S 并列的人类维度；实际上“字段齐不齐”不是进展 | **降级为技术细节**；不进入首屏 |
| **S**（settled/open/conflict） | 高：真正的“做到哪了” | 高：fold/状态分组/推送 | 无明显过时 | **保留为人类主维度（Progress）** |

### 3.2 为什么“过时”是准确的

`[设计判断]` VSCI 不是从人类信息需求推导出来的，而是从 **notary 的 bounded lattice** 推导出来的：
- 它需要可 join、可交换、可幂等（`core/state_vector.py:1-32`）；
- 因此它把“完整性、声明强度、字段齐全、生命周期”压成四个有限链；
- 这四个链对机器折叠很好，但**不是同一个语义层次**：I/C 是 provenance/integrity，V 是 assertion classification，S 是 progress。
- 人类看到 `I=完好 V=有效 C=完整 S=已闭合` 时，会误以为“四个独立验证都通过了”；实际只有 S 是“进展”，V 是“文本自称”，I/C 是“包装”。

所以：**VSCI 作为内部 fold 代数保留；作为人类/机械头的语义合同应被替换。** 这不是“给 VSCI 打补丁”，而是把“机器聚合模型”和“人类投影模型”分开。

### 3.3 替代模型

| 模型 | 五/四问 | 字段映射 | 工程代价 | 信息收益 | 评价 |
|---|---|---|---|---|---|
| **A. IRPSG（推荐）** | **Identity / Relation / Progress / Standing / Grounds** | Identity=`id+subject+claim_type+generation`；Relation=`relations[]+supersedes`；Progress=`status/S`；Standing=`authority+valid_until+asserted_status`；Grounds=`evidence+sources+body_hash` | 中：新增可选 `relations`；UI 重排标签；VSCI 仍内部计算 | 高：直接回答“这是什么/跟谁有关/做到哪/谁认账/凭什么” | **推荐作为人类投影合同** |
| **B. 5Q 最小模型** | What / Where / How far / On what / Who | 同上，但 Relation 只保留 `supersedes/depends_on/refines` 三型 | 低：不新增复杂词表 | 中：能连线，但表达能力弱 | 适合 V2b-min |
| **C. Claim/Support/Challenge/Status** | 声明 / 支撑 / 反证 / 状态 | `claim_type` + `counter` + `evidence` + `S` | 高：需要重定义 claim 语义与 critical | 中：治理/对抗强，任务进展弱 | 适合治理面，不适合星座主视图 |
| **D. VSCI 内部 + Narrative 投影（混合）** | 机器继续 VSCI；人类只看 Progress/Standing/Grounds 三个叙事面 | 不改 header；UI 重算 | 低：纯 UI | 中：改善标签，但仍无 anchor↔anchor 关系 | **V2a 过渡方案** |

**结论（混合）**：内部保留 VSCI（fold / critical / push 不变）；人类投影改用 **IRPSG**；机械头 vNext 只新增 **Relation**（可选 `relations[]`），不把 VSCI 字段写进 header，也不把 header 变成叙事文档。

---

## 4. 机械头 vNext 方案

### 4.1 版本与兼容策略

| 项 | 方案 | 理由 |
|---|---|---|
| 版本 | `anchor-header/v2`（新文件；v1 冻结） | 新增可选字段 = MINOR；不破坏 v1 archive |
| 提取器 | 接受 v1/v2；v2 的 `relations` 归一为内部 `relations` | 双版本窗口 |
| 校验器 | v2 用新 schema；v1 原样；L-01..L-08 规则号不变 | 不重写规则语义 |
| producer / UI | 双读 v1/v2；无 `relations` 时显示“0 条关系” | 旧快照仍可渲染 |
| 44 篇旧文档 | **保持 v1，不强制迁移** | 避免 44 篇字节变更 → content_hash/Merkle root/oracle/audit 全重置 |
| notary | v2 文档按新字节算 `content_hash`；旧文档不变 | 只影响新文档 |

### 4.2 字段表

| 层 | 字段 | 必填 | 说明 |
|---|---|---|---|
| 文档 | `schema` | 是 | `anchor-header/v2` |
| 文档 | `scope` | 是 | 同 v1 |
| 文档 | `claims` | 是 | 1..N；默认 1 文档 1 claim |
| claim | `id` | 是 | 稳定身份；关系 target 用它 |
| claim | `subject` | 是 | `{kind,id}`；人类标签主要取 `subject.id` |
| claim | `claim_type` | 是 | 保留六值；`evidence` 机械值不变（人类显示“支撑”） |
| claim | `asserted_status` | 是 | exact token 白名单；人类显示“声明状态” |
| claim | `asserted_by` / `asserted_at` | 是 | 谁在何时说 |
| claim | `generation` / `supersedes` | 是 | `supersedes` 只在真实前代时写；self 无效；无前代 null |
| claim | `status` | 是 | 生命周期；S 的来源 |
| claim | `body_hash` | 是 | 正文剔除 header 后实算 |
| claim | `evidence` | 是 | 人类显示“来源”；保留机械名以避免全量改名 |
| claim | `authority` | 是 | human/gn004/rule_engine/system_auto/none |
| claim | `valid_until` | 是 | seq/time/dependency 至少一项 |
| claim | `provenance` | 是 | declared/structured/heuristic/llm |
| claim | **`relations`** | **否** | 可选数组，`maxItems:8`；缺省 = 无关系 |

### 4.3 关系记录格式

```json
"relations": [
  {
    "type": "depends_on",
    "target": "h14.task.converge-s3a-runtime",
    "target_generation": 3,
    "note": "本任务的闭合依赖该断面的验收"
  }
]
```

- `type`：六值枚举（见 §5）。
- `target`：**claim id**（不是文档路径、不是 subject.id、不是 scope）。
- `target_generation`：可选；缺省表示“解析到当前活跃代次”；无法解析时 UI 画虚线并标“未解析”。
- `note`：可选，≤200 字；**不进入首屏**，只在卷宗“关系”行展开。
- 禁止：关系里放 hash、时间戳、confidence、权重、来源列表；这些由 claim 级字段承担。

### 4.4 人类投影合同（不写进 header）

| 人类问题 | 投影 | 来源字段 | 不显示 |
|---|---|---|---|
| 这是什么？ | 节点标签 = `subject.id`；副标签 = claim_type 人类名 | `subject.id` / `claim_type` | `anchor_id`、内部 id |
| 跟谁有关？ | 焦点态 1 跳关系线 + 卷宗“关系 N 条” | `relations[]` / `supersedes` | 全局全量边、`part_of`、`at_time` |
| 做到哪？ | 三态轨道：已闭合 / 未闭合 / 不可判定 | `status` / `S` | `I/C/V` 不作为主状态 |
| 谁认账？ | 授权徽标：人类 / GN-004 / 未授权 | `authority.kind` | V 的“验证”标签 |
| 凭什么？ | 卷宗“来源 N 条” + 文档路径 | `evidence` / `body_hash` | “已验证”措辞 |

### 4.5 push 上下文合同

- push 继续只读 **cluster fold card**（`signal_api/push.py:274-364`），不读 header 原文、不读关系图。
- 预算 8；critical 保留；OK 一行；非 OK 每行必须有 `meaning/action`。
- **不把关系边塞进 push**；最多在 V3 增加一条“依赖未闭合”提示（需要依赖遍历，且只对 critical closure）。
- 人类投影的“关系”只在 UI 焦点态出现，不进 push。

### 4.6 明确不做

- 不新增 `summary` / `narrative` / `display_text` 等自由文本字段（会变成第二套正文；schema 的 `additionalProperties:false` 也禁止）。
- 不把 `I/V/C/S` 写进 header（它们是派生值）。
- 不存派生边：`part_of`（cluster/scope）、`at_time`、`cluster membership` 不写入。
- 不存 `shares_source` / `same_subject` 作为 anchor↔anchor 关系（前者是来源 hub，后者当前为 0）。
- 不在关系上加 hash / confidence / weight。
- v2 不做 `evidence→sources`、`claim_type evidence→support` 的全量改名（见 §8）。
- 不用 `supersedes=self` 表示“无前代”；无前代写 `null`。

---

## 5. 锚点关系模型

### 5.1 关系类型清单

| 类型 | 语义 | 方向（source → target） | 基数 | 来源 | 可由现有数据推导？ | 写入机械头 | UI 连线编码 |
|---|---|---|---|---|---|---|---|
| `supersedes` | 新代次取代旧声明 | 新 → 旧 | 1:1（合并可 1:N，≤4） | 显式；现有 `supersedes` 字段 | 部分：`supersedes` 字段可读，但 44/44 self 是 no-op | 保留 `supersedes`；复杂合并用 `relations` type=supersedes | 灰色实线，箭头指向被取代者；仅焦点 |
| `refines` | 细化/下钻（子比父更具体） | 子 → 父 | N:1 | 显式 | 否 | `relations[]` | 细灰线；仅焦点 |
| `depends_on` | 本声明依赖目标声明成立 | 依赖方 → 被依赖方 | N:M（DAG） | 显式 | 否 | `relations[]` | 实线箭头；仅焦点；全局只给计数 |
| `supports` | 本声明为目标提供支撑 | 支撑方 → 被支撑方 | N:M | 显式 | 否 | `relations[]` | 点线；仅焦点 |
| `contradicts` | 本声明与目标冲突/反证 | 反证方 → 被反证方（存储有向，渲染无向红虚线） | N:M | 显式 | 否 | `relations[]` | 红色虚线；critical 时可在总览提示，但不进 push 全文 |
| `implements` | 实现/落地目标（任务→契约/设计） | 实现方 → 被实现方 | N:M | 显式 | 否 | `relations[]` | 双线；仅焦点 |

### 5.2 明确不记录（派生 / 弱关系）

| 关系 | 为什么不做 |
|---|---|
| `part_of`（anchor→cluster / anchor→scope） | 由 `scope + claim_type` 折叠派生；写入会重复且漂移 |
| `at_time`（previous→next） | 由 `asserted_at` 排序派生；不是语义关系 |
| `cluster → scope` 的 `refines` | 现有 task view 的展示边，不是 anchor 关系 |
| `shares_source` | 184 条来源中 132 条来自 3 个共享 hub；画成 anchor 关系就是毛线球。来源关系留在 evidence view |
| `same_subject` | 当前 44 个 subject 两两不同；未来若有，可作为 UI 徽标“同一对象另有声明”，不写入关系 |
| `owned_by` | `authority.kind:actor` 是授权者，不是对象关系；只在责任视图 |

### 5.3 方向与基数的约定

- **所有关系 source = 当前 claim，target = 另一个 claim id**；方向固定，不提供反向字段。
- `supersedes`：新→旧；`refines`：子→父；`depends_on/supports/contradicts/implements`：主动方→被动方。
- `depends_on` / `refines` / `supports` 在 claim 图内应保持 DAG（`depends_on` 环 = 设计错误；validator 只做结构检查，环检测放 producer/lint，标 `warn`）。
- 每 claim `relations` ≤8；超过 8 说明关系未被提炼，先合并/上卷。
- target 无法解析：保留原文 + UI 虚线“未解析”；不得自动猜测或按 subject 前缀匹配。

### 5.4 写入机械头的方式

- `relations` 是 claim 级可选数组；**只有作者能写**（Homura 正式化，执行者可提案）。
- 不把关系写进正文叙事；正文可以解释“为什么”，但机器只读 `relations[]`。
- 不把关系写进 `evidence`；`evidence` 是“凭什么”，`relations` 是“跟谁有关”。
- 关系不改变 `body_hash` 语义（header 整体剔除）；但改关系会改 header 字节 → 新文档的 `content_hash` 会变；旧文档若只读不改则不变。

### 5.5 UI 连线编码（不要求图例）

- **全局**：不画 anchor↔anchor 线；只在卷宗/统计显示“关系 N 条（依赖 x / 支撑 y / 取代 z）”。
- **焦点**：只画选中节点的 1 跳关系，最多 8 条；方向用箭头；`contradicts` 红色虚线；`depends_on` 实线；`supports` 点线；`refines` 细灰线；`implements` 双线。
- **零关系**：焦点态显示“本批尚无对象关系（0 条）”，不画假边。
- **不画**：`part_of`、`at_time`、`shares_source`、`owned_by`（全局）。
- **噪声控制**：关系线只在焦点出现；全局不画；push 不放；不做传递闭包渲染；关系端点只显示 `subject.id`，不显示 id/hash。

---

## 6. Homura prompt 改写建议

### 6.1 建议结构（≤90 行正文，规则细节全部外链）

| 节 | 内容 | 行数预算 |
|---|---|---|
| 1. 角色与写权 | 一句话角色；只写 `.anchors/state` + 指定 header；`public/modules` 只读；无知之幕一句 | 5 |
| 2. 输入 | 读正文、四锚、current-note、证据、authority、relations 提案；不预知执行者身份 | 5 |
| 3. 机械头合同 | `anchor-header/v2` 的 14+relations 字段；exact token 白名单；指向 schema/spec/validator（不复制全文） | 20 |
| 4. 人类投影合同 | IRPSG 五问；UI 将显示什么；header 不写叙事/展示文案 | 10 |
| 5. 关系录入 | 六类关系、方向、基数、≤8、不写派生边、不猜、未解析要标 | 15 |
| 6. 写入时机 | 新声明 / 修正 / 载体迁移 / 正文修改；body_hash 回填；generation/supersedes | 15 |
| 7. 写后自检 | `anchor_validate`；block → 回滚/隔离；不 log-and-continue | 5 |
| 8. 不做什么 | 无占位 / 无批量 / 无 fake authority / 无 self-supersedes / 不写派生边 / 不写自由文本 | 8 |
| 9. 引用 | spec §6.4、`anchor_header.schema.json`、validator README、UI 合同 | 7 |

### 6.2 必须删除

- `:12-16` 权力哲学（压成一句）。
- `:18` 拉起路径（移到配置）。
- `:29-33` 写前闸门全景（换 3 行写面表）。
- `:35-46` 锚点净化整节。
- `:59-77` AGENTS.md 整节（保留一行触发说明）。
- `:84-106` T0/T1/T2 判定引擎（只留“调接口 / 不可用则 escalate”）。
- `:110-126` 16 必填与 14 必填的混写（拆成两个载体）。
- `:139-144` S2/S3b 阶段语言。
- `:153-157` 日期戳“现行”。
- `:174-239` 两个完整 JSON 模板（保留一个骨架 + 一个反例）。
- `:244-254` VSCI 代码转写（保留 token 白名单）。
- `:281-333` 11 条硬规则 + AH-POS 五条全文（保留指针）。
- `:335-344` “并列关系”元段落。

### 6.3 必须新增

1. **人类投影合同**（IRPSG 五问 + “header 不写展示文案”）。
2. **关系录入规则**（六类、方向、≤8、不写派生边、不猜、未解析虚线）。
3. **push 上下文合同**（只读 fold card、预算 8、critical 保留、OK 一行、不放关系）。
4. **两个载体的明确分界**（`.anchors/state` 运行态旧 schema vs 文档级 `anchor-header/v2`）。
5. **supersedes 的真实语义**（无前代 null；self 无效；当前 44/44 self 是待清理数据，不是范例）。
6. **“V 不是验证”的人类措辞**（V=声明状态；authority=授权；evidence=来源）。

### 6.4 短示例（建议放入 prompt，≤18 行）

```json
{
  "schema": "anchor-header/v2",
  "scope": "f37/homura-s-gun",
  "claims": [{
    "id": "h14.task.example",
    "subject": {"kind": "task", "id": "example"},
    "claim_type": "closure",
    "asserted_status": "未闭合",
    "asserted_by": {"kind": "subagent", "actor": "executor"},
    "asserted_at": "2026-11-18T00:00:00Z",
    "generation": 1,
    "supersedes": null,
    "status": "declared",
    "body_hash": "sha256:<实算>",
    "evidence": [{"kind": "report", "ref": "test_reports/...", "hash": "sha256:<实算>"}],
    "authority": {"kind": "none", "actor": "none", "decided_at": "2026-11-18T00:00:00Z"},
    "valid_until": {"dependency": "sha256:<依赖>"},
    "provenance": "declared",
    "relations": [
      {"type": "depends_on", "target": "h14.task.upstream", "target_generation": 2}
    ]
  }]
}
```

**反例（必须显式说明）**：
- `supersedes = 自身 id` → 无效，不是“无前代”；无前代写 `null`。
- `relations` target 写文档路径 / subject.id → 无效；必须是 claim id。
- `relations` 写 `part_of` / `at_time` / `shares_source` → 无效；这些是派生/弱关系。

### 6.5 与 UI / contract 的边界

- prompt **不定义** DOM、颜色、轨道半径、标签布局；只定义语义不变量（Progress/Standing/Grounds/Relation 方向）。
- UI 需要新字段时，走模块13 的契约/投影变更；不要把 UI 需求写成 prompt 规则。
- header 不是 UI 文档：人类叙事在正文，机器声明在 header；两者不要互相复制。
- push 不是 header 的摘要：push 读 fold card；header 读文档；两者只在“同一 claim 的语义”上一致。

---

## 7. Gate / 未决

| Gate | 问题 | 选项 | 当前状态 / 为什么不能直接迁移 |
|---|---|---|---|
| **G1** | 星座到底要不要 anchor↔anchor 线？ | A 要（本报告方案）；B 只保留 cluster/轨道，不画对象线 | 若选 B，则 `relations` 可完全不做；若选 A，必须先接受“当前 0 条真实关系”的空态。**需人类裁决。** |
| **G2** | 关系词表多大？ | A 六类（本文）；B 三类（supersedes/depends_on/refines）；C 更多（加 verifies/derived_from） | 词表越大，作者负担与 UI 噪声越高；当前无语料可验证。**建议 A，但先 pilot 3 篇。** |
| **G3** | 44 篇是否回填关系？ | A 不回填，只新文档写；B 人工 curated 回填；C 自动推断 | 自动推断会伪造关系；当前 0 同主体、0 真实 supersedes；回填需人类/作者提供真实依赖。**不能直接自动迁移。** |
| **G4** | `supersedes=self` 怎么处理？ | A 视为数据缺陷，改 null（需改 44 篇 → 基线重置）；B 保留但 validator 标 note；C 作为“无前代”兼容 | 44/44 self 是事实；validator 已把它当外部 target note，不是闭合错误。**改 null 会触发 44 篇字节变更；需人类裁决。** |
| **G5** | 是否全量改名 `evidence→sources`、`claim_type evidence→support`？ | A v2 只加 relations，不改名；B v3 全量改名；C 只改 UI 文案 | 全量改名会改 44 篇字节 → content_hash/Merkle root/oracle/state44 全部重钉；且仓内无独立审计生成器（`05_v2_design.md:636-659`）。**不建议在 V2b 做。** |
| **G6** | 人类标签“验证”改成什么？ | A 声明状态；B 可信度；C 保留“验证”但加副标“仅声明” | 当前 `V` 被 UI 标为“验证/未验证”（`constellation.js:284-288, 1450-1451`），会误导。**建议 A；纯 UI 文案，不需契约变更。** |
| **G7** | 关系由谁写？ | A 作者/执行者提案 + Homura 正式化；B Homura 自行推断；C 人类手写 | I12 要求 Homura 最终责任，但“关系真相”通常只有作者知道；B 会诱导编造。**建议 A。** |
| **G8** | 是否接受“旧文档 v1 / 新文档 v2”长期双轨？ | A 接受（最小代价）；B 全量迁移；C 不升 v2 | 双轨的代价是 validator/producer/UI 双读；全量迁移的代价是基线重置。**建议 A，先跑一个版本窗口。** |
| **G9** | push 是否要带关系？ | A 不带（本文）；B 只带“依赖未闭合”一条提示 | 当前 push 是 cluster 级且未接入 V2a 页面；带关系会扩大范围。**建议 A；B 留 V3。** |

**为什么当前不能直接迁移（汇总）**：
1. `anchor-header/v1` 没有 `relations` 字段；加字段 = 新 schema + s0601。
2. 当前 44 篇没有真实 anchor↔anchor 关系；`supersedes` 44/44 self 是 no-op；`refines` 只有 cluster→scope；`evidences` 是来源，且 3 个 hub 各连 44 个 anchor。
3. 任何对 44 篇 header 的改写都会改字节 → `content_hash` 44/44 变 → Merkle root 变 → `oracle_frozen.json` 必须重钉、`state44.json` 必须由独立源重生成；仓内没有独立审计生成器（`05_v2_design.md:636-659`）。
4. VSCI 仍被 `state_vector` / `fold` / `critical` / `push` / UI 分组消费；不能直接“删掉 VSCI”。
5. UI 当前没有关系渲染槽位（`constellation.js` 只有 focus source 辐条，`:1060-1128`）；先加契约不会自动产生人类价值。

---

## 8. 对 V2b / V3 的建议

### 8.1 先改 UI 还是先改契约？

**先改 UI（V2a 收尾），再上契约 v2（只加 `relations`）；44 篇全量改名放 V3，且默认不做。**

理由：
- UI 是当前人类价值的唯一出口；先把“验证”错觉、`I/C` 技术细节、关系空态修好，才能判断“关系是否真的有用”。
- 契约改动如果先做，44 篇基线重置的代价已经发生，但人类界面仍看不到关系（因为数据里没有关系）。
- `relations` 是**可选字段**，可以先在 3 篇新文档试点；不需要动 44 篇。
- `evidence→sources` / `claim_type→support` 是全量改名，信息收益低、基线代价最高；应作为 V3 的独立决策，而不是 V2b 的默认动作。

### 8.2 最小可行路径（建议顺序）

1. **V2a 收尾（UI only）**：
   - `V` 人类标签从“验证”改为“声明状态”；“未验证”改为“未声明/未授权”（按 authority 区分）。
   - `I/C` 移入“技术细节”，首屏只留 `S`（Progress）。
   - 卷宗加“关系 0 条（本批尚无对象关系）”，不画假线。
   - 若 `member.relations` 存在，焦点态画 1 跳；否则空态。
2. **prompt 改写（无契约变更）**：按 §6 结构重写；删除无关域与重复规则；加入关系/人类投影/push 合同。
3. **v2 schema（MINOR）**：新增 `anchor-header/v2`，只加可选 `relations[]`；v1 冻结。
4. **双读链路**：extractor / validator / producer / UI 接受 v1+v2；旧 44 篇不动。
5. **pilot 3 篇**：选 3 个有真实依赖关系的 task，手写 `relations`，验证 UI 连线、Lint、push 不受影响。
6. **人类裁决 G1/G2/G3**：是否回填、词表大小、是否画全局线；再决定 V3 全量迁移。

### 8.3 成本判断

| 路径 | 工程代价 | 信息收益 | 建议 |
|---|---|---|---|
| UI 标签 + 空态 + 关系槽 | 低（模块13 UI） | 中高：消除“验证”错觉，关系可接 | **先做** |
| prompt 改写 | 低（文本） | 高：角色回归业务 | **先做** |
| v2 可选 `relations` | 中（schema/extractor/validator/producer/UI 双读） | 高：星座终有对象关系 | **做** |
| 44 篇回填关系 | 高（语义判断 + 基线重置） | 取决于 curated 质量 | **等 G3** |
| 全量改名 evidence→sources / support | **最高**（44 篇字节 + root + oracle + audit；无独立审计生成器） | 低（人类文案已可映射） | **V3，默认不做** |

---

## 9. 交接（三段）

- **(1) 工程过程**：读 Homura 三份 prompt（hash 一致）→ 读 `anchor_header.schema.json` / `anchor.schema.json` → 读 `core/{api,commitment,state_vector,fold,snapshot}.py`、`extractors/header_declared.py`、`validators/anchor_validate.py` 关键段、`signal_api/{push,templates,service}.py`、`views/*`、`ui/{real_snapshot,constellation,real_model}.py/js` → 统计 44 篇 h14 header 与 `real_snapshot.json` 的 5 视图边/来源/关系 → 读 `05_v2_design.md`、`spec.md` §4.3/§15.3/§6.4。
- **(2) 交接状态**：**设计报告已交付（本文件）**；未改任何产品代码/prompt/schema/44 篇/UI/`public/`/`.eureka/` 四锚；未启停 dev/核/桥；未跑 live/1e6。**V2b 未闭合**（G1/G2/G3/G4/G5/G8 未决）。
- **(3) 最终结果**：结论 = 混合路线（VSCI 内部保留、人类投影改 IRPSG、机械头 v2 只加可选 `relations`）；关系模型 = 六类显式有向边 + 派生边不写入 + UI 焦点 1 跳；最大工程代价 = 44 篇全量改名/回填导致的 notary 基线重置；建议先 UI 后契约。

---

## 10. 证据边界与限制

- 本文的“当前关系数据”来自 `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`（`generated_at=2026-11-18T11:49:09Z`）；快照重生成后计数会变，结论（“没有 anchor↔anchor 语义边”）按当前 44 篇语料成立。
- 44 篇 header 统计为本地解析结果：44/44 `anchor-header/v1`、44/44 `supersedes=self`、184 条来源/55 唯一、3 个来源各 44 度、0 同 subject 多 claim。
- 未运行 `anchor_validate`、未跑 producer、未做红先证；本文是设计审查，不是闭合证据。
- 未读取 `.anchors/**` 运行态文件（只读边界内未展开）；VSCI 的“运行态旧 schema 16 项”依据 prompt 自身的描述（`:110-126`），其具体定义以运行时代码/旧 schema 为准。
