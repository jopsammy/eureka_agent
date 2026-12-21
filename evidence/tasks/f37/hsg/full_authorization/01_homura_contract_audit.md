# Homura Contract Audit

> **性质**：只读契约 / 提示词审计与设计建议。审计叶按用户指定的 G0-zero-mask-meta-discipline-ritual / Zero / lelouch 召回块执行。
>
> **日期**：2026-11-19
>
> **写面**：仅本报告。未改 prompt、schema、core、validator、producer、UI、Cherry、`public/`、`.eureka/`、`.anchors/`、四锚、`current-note.md`；未启 dev/live/核/桥；未跑测试。
>
> **结论性质**：带 `[事实]` 的内容来自当前文件或可复算静态统计；`[推断]` 是审计解释；`[建议]` 是尚未实现的设计。本文不宣称闭合。

## 0. 交接

### (1) 工程过程

1. 已读取 `.trae/specs/f37-homura-s-gun/` 与 `.trae/specs/f37-anchor-discovery/` 两组 `spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md` 全文，并读取根 `current-note.md`。
2. 已逐段读取三份 Homura prompt、模块13 core/extractor/validator/signal/views/UI、公开 anchor schema、H-14 44 篇文档与当前快照。
3. 已静态复算三份 prompt 的 SHA-256/字节/行数、H-14 文档 header 统计、当前 `real_snapshot.json` 字节/行数/视图边统计，并扫描 push/pending/formalization 相关调用方。

### (2) 交接状态

**未闭合**：本报告完成事实基线与方案审计；未实现 v2、未改 44 篇、未提交公共契约、未生成独立审计器。

### (3) 最终结果

- 三份 prompt 当前逐字节一致，但存在结构性元污染和 14/16 字段混写。
- VSCI 的内部 fold 代数应保留；作为人类语义合同应降级，改用 IRPSG 投影。
- 最小机械头 v2 只新增可选 `relations[]`，v1 保持冻结，默认不改 44 篇。
- push 保持 cluster fold card；关系与人类叙事不进入 push。

## 1. 现行事实基线

### 1.1 三份 Homura prompt

#### 事实

三份文件逐字节一致，均为 UTF-8/LF 文本：

| 文件 | SHA-256 | 字节 | 行 |
|---|---|---:|---:|
| `.opencode/agents/Homura/prompt.md` | `BD7ADEA897E1B0F8F8C930093C62D6FD726D194F12F002BAEA2D21106008CB29` | 23,381 | 344 |
| `.eureka/agents/Homura/prompt.md` | 同上 | 23,381 | 344 |
| `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` | 同上 | 23,381 | 344 |

对照证据也登记在 `test_reports/f37/hsg/constellation_design/11_homura_header_redesign.md:26-37`。

标题/职责结构为：

| 段落 | 行 | 当前内容 |
|---|---:|---|
| 角色定位 / 写权 | 6-18 | Homura 是 `.anchors/**` 状态写入者；治理上交通道 |
| 职责边界 | 20-33 | `.anchors` 可写，`public/modules` 只读，跨域闸门说明 |
| 锚点净化 | 35-46 | 另一个业务域的提醒与 skill 召回 |
| 可读性裁定 | 48-57 | 人机双向可读 / 机读优先 |
| AGENTS.md 自我认知 | 59-77 | 规则载体生成/稽核域 |
| 状态写入流程 | 79-137 | T0/T1/T2、三值、七字段、16 项运行态交接 |
| 判定依据 / 行为准则 | 139-151 | S2/S3b 阶段语言、U2 语义审查边界 |
| 机械头操作卡 | 153-280 | 14 字段模板、VSCI 映射、写法纪律 |
| 11 条硬规则 | 281-320 | `spec §6.4` 的大段复述 |
| AH-POS | 322-333 | validator 位置码和细节 |
| 两载体并列解释 | 335-344 | `.anchors` 运行态与 header 的关系说明 |

#### 关键事实

- `modules/模块2.../Homura_prompt.md:112-126` 称运行态交接为“16 必填字段”；同一 prompt 的机械头规则在 `:207-208`、`:301-304` 又明确文档级 header 为 14 字段。两者没有清晰的载体边界。
- 机械头 14 字段由 `public/schema/anchor/anchor_header.schema.json:188-205` 的 `definitions.claim.required` 固定：
  `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`。
- 当前 header schema 顶层只有 `schema / scope / claims`，claim `additionalProperties=false`，且没有 `relations`：`public/schema/anchor/anchor_header.schema.json:6-33,188-305`。
- 当前 prompt 将 11 条硬规则、AH-POS、VSCI 映射和 validator 细节直接复制到提示词；它不是事实缺失，而是权威来源重复。

### 1.2 VSCI 消费链

#### 事实链

```text
anchor-header claim
  -> header_declared.extract_declared
  -> AnchorLeaf
  -> StateVectorFolder.from_leaves
  -> fold_constellation / Cluster critical predicate
  -> signal_api templates + push
  -> views / real_snapshot.json / UI
```

对应代码：

| 层 | 事实与位置 |
|---|---|
| 值域 | `core/api.py:23-30` 定义 `I_VALUES/V_VALUES/C_VALUES/S_VALUES`、authority 顺序和六类 `CLAIM_TYPES` |
| Leaf | `core/api.py:33-60`；`AnchorLeaf` 携带 `claim_type`、`asserted_status`、`status`、`evidence`、`authority`、`valid_until` |
| I | `core/state_vector.py:239-247`：由 `status` 是否 `tampered` 映射完整性 |
| V | `core/state_vector.py:249-261`：只根据 `asserted_status` token 白名单映射；不是独立验证结果 |
| C | `core/state_vector.py:222-236,263-275`：依据 `body_hash/content_hash/asserted_at/evidence/authority/valid_until` 是否缺失 |
| S | `core/state_vector.py:266-273`：依据 `status` 生命周期映射 settled/open/unknown |
| Fold | `core/fold.py:291-364,367-402`：authority/critical predicate 与 cluster 状态；`core/fold.py:521-543` 组装星座 |
| Push | `signal_api/push.py:274-364`：fold card → boundary card；`templates.py:22-79,85-125` 固定 meaning/action |
| Pull/views | `signal_api/pull.py:47-93` → `views.registry.build_view`；图模型支持 `GraphEdge`，但当前边来自投影而非 header relations：`views/model.py:72-90` |
| 当前产品注入 | `modules/模块0_核适配层/u0_hsg_signal.py:168-226,988-1009,1012-1057`；四边界 push 后将非 OK card 注入下一 prompt |

#### [推断]

`V` 的机器用途仍有价值，因为它参与 fold 严重度和 critical predicate；但把它在人类界面写成“验证有效/未验证”会把 `asserted_status` 的自我声明误读为独立验证。

### 1.3 push 现状与缺口

| 项 | 当前事实 |
|---|---|
| 库级 push | `SignalService` 是内存 facade，文件头明确“not wired into product runtime and writes nothing to disk”：`signal_api/service.py:1-6`；边界入口在 `:68-92` |
| 当前产品接线 | U0 直接加载 `signal_api.push.push`：`u0_hsg_signal.py:109-126`；`push_boundary` 在 `:168-226`；prompt 注入在 `:988-1009` |
| header 注入 | U0 的 `header_context` 优先 D2，D2 不可用时显式 degraded，不静默回退：`u0_hsg_signal.py:708-736,770-866`；header 文本只含 scope/id/asserted_status/authority/body hash 短值/path：`u0_hsg_signal.py:536-577,693-705` |
| D2 pending | D2 复用模块13 capture，产生 `PendingCandidate`，不写 `.anchors`，Homura 是唯一正式化者：`u0_anchor_d2.py:16-25,537-621`；幂等键不含 path：`:520-528` |
| live snapshot | `ui/live_snapshot.py:9-12,66-73` 会调用 push；但当前 H-14 真实 producer `ui/real_snapshot.py:443-539` 输出没有 `push` 字段 |
| 当前 `real_snapshot` | `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json:1-102` 只有 `counts/state/clusters/root/members/views/provenance`，不含 `push`、`relations` 或关系边投影 |

因此存在两条已实现但不同的观测面：legacy/archive live producer 有 push；H-14 header producer 有 views，但没有 push。不能把其中一条的字段假设写成另一条已经存在。

### 1.4 当前关系缺口

#### [事实]

- 当前公开 header schema 没有 `relations`：`public/schema/anchor/anchor_header.schema.json:188-305`。
- 44 篇 H-14 文档静态复算：44 文档 / 44 claims / 44 `anchor-header/v1` / 每文档 1 claim / `relations` 0。
- 44 个 `supersedes` 全部等于当前 claim 自身 id；这不是有效对象关系，而是 no-op 数据：`test_reports/f37/hsg/constellation_design/11_homura_header_redesign.md:81-90` 与当前文档 header 逐篇复算一致。
- 当前 real snapshot 的边统计：`modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json:70-102` 及其 `views`：
  - constellation：44 `part_of`；
  - task：44 `part_of` + 2 `refines`（cluster → scope）；
  - evidence：184 `evidences` + 44 `part_of`，这是 claim → 来源，不是 anchor ↔ anchor；
  - time：43 `at_time`，按时间排序派生；
  - responsibility：51 `owned_by` + 44 `part_of`，当前 owner 是 authority 投影。
- 没有可供当前 UI 绘制的 anchor ↔ anchor 语义边。现有 `GraphEdge` 只是投影承载结构，不会自动产生关系。

### 1.5 当前 44 文档与快照统计

#### H-14 文档静态复算

| 指标 | 当前值 |
|---|---:|
| 文档 / claims | 44 / 44 |
| 44 文档总字节 | 325,229 |
| schema | `anchor-header/v1` = 44 |
| 每文档 claim 数 | 1 = 44 |
| `claim_type` | closure 30 / evidence 14 |
| `status` | closed 32 / declared 11 / unverified 1 |
| authority | human 35 / gn004 8 / none 1 |
| generation | 3 = 42 / 4 = 2 |
| supersedes | self 44 / null 0 / other 0 |
| evidence | 184 条；file 52 / report 132 |
| relations | 0 |

分类层另有一个重要口径：`test_reports/f37/hsg/h14/b/classification.json:12-21` 的 `documents` 是 closure 30 / evidence 13 / deferred 1；deferred 文档的机械 `claim_type` 仍为 evidence，所以当前 real snapshot 的 `claim_type` 为 evidence 14，不能误读为文档类别 evidence 14。

#### 当前 `real_snapshot.json`

| 指标 | 当前值 |
|---|---:|
| SHA-256 | `59872cbc365eef687446eccf3ac1281b3f931b7f225430ceb53274687938fd3b` |
| 字节 / 行 | 678,389 / 16,366 |
| generated_at | `2026-11-18T11:49:09Z` |
| root | `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8` |
| documents / claims | 44 / 44 |
| settled/open/unknown/conflict | 32 / 11 / 1 / 0 |
| V valid/suspect | 32 / 12 |
| I intact/unknown | 43 / 1 |
| C complete | 44 |
| family | state 36 / craft 5 / structural 3 |
| authority | human 35 / gn004 8 / none 1 |
| evidence 引用 / 去重来源 | 184 / 55 |

这是当前快照的事实基线；重生成后字节、行数和 root 会变化，不能把它们写成永久契约值。

## 2. 元污染逐段审计

判据：是否直接帮助 Homura 完成“读取声明 → 正式化/修正机械头 → 写后校验 → 返回结果”。必要的身份隔离、写权、三值和校验保留；其他内容外链或删除。

| # | 位置 | 类型 | 当前问题 | 处理建议 |
|---:|---|---|---|---|
| M1 | prompt `:12-16` | 必要元纪律 + 权力哲学 | “最高权力/认知权力”解释重要性，不提供写法，容易让模型自我正当化 | **保留但压成一句**：每次写入须有事实支撑、可追溯、不得无声覆盖 |
| M2 | `:18` | 重复派发元规则 | `governance_submit` / 不得 task 直拉是调度面事实 | **外链到 agent config/治理规则**；prompt 只保留“你是正式化者” |
| M3 | `:29-33` | 规则边界元话语 | 讨论本域/他域闸门，而不是机械头业务 | **改为三行写面表**：`.anchors/state`/指定 header 可写；`public/modules` 只读；契约变更走 Geass |
| M4 | `:35-46` | 无关业务域 | 锚点净化、独立 Homura 召回属于净化 skill/调度，不是正式化 | **整节移除**；仅在外部派发触发 |
| M5 | `:59-77` | 无关业务域 | AGENTS.md 生成/稽核与 header 正式化是两个任务 | **整节移除**；保留一行“AGENTS.md 任务按 G2 skill”即可 |
| M6 | `:84-106` | 重复规则正本 | T0/T1/T2、allow/escalate/deny 在 prompt 内复制 U2 写前判定引擎 | **删除细节**；只留“先调用正式接口；接口不可用则 escalate，不自行降级” |
| M7 | `:110-126` | schema 混写 | 运行态 `.anchors` 16 项与文档级 header 14 项放在同一流程 | **最高优先级修正**：分成两个载体小节，禁止把 16 项写入 header |
| M8 | `:139-144` | 过时阶段语言 | S2/S3b 是旧路线图，且与“Homura 必须正式化”职责产生歧义 | **删除 S2/S3b**；改为“结构由 validator；语义充分性由 GN-004/人类独立观察” |
| M9 | `:153-157` | 版本/代码转写 | “现行”“2026-11-16”会随日期失真；把 UI 分类 craft 混入角色说明 | **改为稳定版本指针**；family 只作为投影分类 |
| M10 | `:174-239` | schema/示例膨胀 | 两个完整 JSON 模板带假 hash/时间，模型可能复制示例值 | **保留一个最小骨架 + 一个反例**；完整字段由 schema 读取 |
| M11 | `:244-254` | 代码转写 | 把 `state_vector.py` 的完整映射复制到 prompt，代码变更会造成双源漂移 | **只留 exact token 白名单与指针**；VSCI 映射留代码 |
| M12 | `:256-265` | 规则/语义混写 | `supersedes=self` 未被禁止，craft 又被写成可闭合状态，和现状 44/44 self 冲突 | **明确 self 无效、无前代写 null；craft 是分类，不是闭合权威** |
| M13 | `:281-320` | 重复规则正本 | f37 11 条硬规则逐字复述 spec §6.4 | **删除全文**；保留“必须满足 spec §6.4，写后跑 validator”的引用 |
| M14 | `:322-333` | 代码/validator 转写 | AH-POS、AH-DUAL、AH-RETIRED 码是 validator 实现细节 | **压成两句**：唯一 header、文档顶部、写后 validator；细码留 validator README |
| M15 | `:335-344` | 元解释 | 解释两个载体“并列不覆盖”，但没有清晰载体表 | **删除段落**；用“运行态 16 项 / 文档 header 14+可选关系”表替代 |
| M16 | 现有 prompt 全文缺失 | 业务缺口 | 没有人类 IRPSG 投影、关系录入合同、push 合同 | **新增三小节**；这是缺失，不是继续堆规则 |

### 2.1 最严重的三处

1. **`84-106` + `139-144`**：把写前判定引擎和旧阶段语言塞进角色 prompt，模型会优先解释规则层级而不是处理声明。
2. **`35-77`**：锚点净化与 AGENTS.md 两个无关域约占四分之一 prompt，稀释正式化职责。
3. **`110-126` + `244-333`**：16/14 schema 混写、VSCI 代码转写、11 条规则和 AH-POS 重复正本叠加，造成真正的 header 业务（关系/人类投影/push）反而没有位置。

## 3. VSCI 结论与 IRPSG 投影

### 3.1 必答结论

**是：VSCI 作为人类语义合同已经过时。**

**否：VSCI 作为内部折叠代数没有过时，不能直接删除。**

理由：`S` 回答“做到哪/是否 settled”，`V` 实际只读 `asserted_status` 自称 token，`I` 是篡改/完整性，`C` 是字段完整性。四个分量可作为有限格 join，但不是同一层次的人类问题。把它们并列显示成“验证/完整性/完备性/闭合”会暗示四项独立验证已完成。

### 3.2 内部保留与人类降级

| 内部维度 | 继续保留 | 人类投影处理 |
|---|---|---|
| I | `StateVector`、critical、fold/push 继续使用 | 仅在异常/篡改时作为告警；不作为主进度 |
| V | 继续参与 fold 严重度和关键簇 | 改称“声明状态/声明强度”，禁止文案叫“已验证” |
| C | 继续做字段完整性和 fail-closed | 隐藏在技术/诊断面；缺失时只显示“声明不完整”这一可行动结果 |
| S | 继续作为生命周期与 fold 主分量 | 直接投影为人类主状态：已闭合 / 未闭合 / 当前不可判定；冲突单独标关键缺口 |

### 3.3 IRPSG 人类投影合同

IRPSG = **Identity / Relation / Progress / Standing / Grounds**。它是 UI/摘要的投影合同，不写回 header，不替代内部 VSCI。

| 人类问题 | IRPSG 字段 | 当前字段来源 | 人类默认显示 |
|---|---|---|---|
| 这是什么？ | Identity | `id`、`subject`、`claim_type`、`generation`、`document_ref` | subject id + 简短类型名 |
| 跟谁有关？ | Relation | v2 `relations[]`；真实前代用 `supersedes` | 焦点态最多 1 跳；无关系明确显示 0 条 |
| 做到哪？ | Progress | `status` / 内部 `S` | 已闭合 / 未闭合 / 当前不可判定 |
| 谁认账？ | Standing | `authority.kind`、`authority.actor`、`authority.decided_at`；`asserted_status` 只作声明态 | **默认不单列授权/校验字段**；只有门控影响动作时显示中性行动提示“当前不能把该声明作为闭合根据”，不显示谁批准/何时批准 |
| 凭什么？ | Grounds | `evidence[]`、正文、`body_hash`（机器） | 来源 N 条 + 文档入口；不把“有引用”写成“已验证” |

用户不想看的授权/校验信息不应从契约和治理判定中删除：它们仍是机器判定的输入。处理方式是**对 UI 隐藏字段、对执行面保留约束**：首屏/统计/卷宗不显示 raw actor、授权时间、校验状态、I/V/C、oracle、audit、sha256、root；Standing 不作为独立 UI 栏目，只有确实阻断当前动作时，显示不含授权流水的中性行动提示。push 继续使用固定模板，不把关系边、正文叙事或授权流水塞入信号卡。

## 4. 机械头 v2 最小方案

### 4.1 兼容原则

1. `anchor-header/v1` 原文件和 schema 冻结，不直接加字段；新增 `anchor-header/v2` schema/判别值。
2. extractor、validator、producer、UI 双读 v1/v2；v2 才允许写 `relations`。
3. v1 文档继续作为只读历史；旧文档没有关系时按 `relations=[]` 投影。
4. 内部 `AnchorLeaf.evidence` 暂不改名；v2 的 relations 作为独立投影字段，不混进 evidence。

### 4.2 `relations[]` 最小字段

建议 claim 级可选字段，`maxItems=8`，`additionalProperties=false`：

```json
"relations": [
  {
    "type": "depends_on",
    "target": "h14.task.upstream",
    "target_generation": 2,
    "unresolved": false
  }
]
```

- `type`：`supersedes | refines | depends_on | supports | contradicts | implements`。
- **方向**：固定为“当前 claim（source）→ `target` claim id”；不允许反向字段，不按 subject/path 猜目标。
- `target`：稳定 claim id，不是文档路径、subject id 或 scope。
- `target_generation`：可选；指定代次时精确指向，否则解析当前活跃代次。
- `unresolved`：可选布尔；目标暂不在当前索引/读集时置 `true`，不得替换或猜测 target。
- 现有 `supersedes` 仍是世代修正的权威字段；投影时可由它派生一条 `supersedes` 边，避免与 `relations[]` 重复记录。只有一个新声明需要多目标/显式关系时，才在 `relations[]` 记录非重复边。
- 关系说明不进 header；正文可解释原因，机器只读关系数组。
- 不写派生关系：`part_of`、`at_time`、cluster membership、`shares_source`、`owned_by` 不属于 v2 关系数组。

当前 `real_snapshot` 生产链的 `make_leaf` 将 `claim` 置为空映射：`ui/real_snapshot.py:247-267`。因此即使 schema 先落，若不改 producer/投影，relations 会被读入后丢失。这是实现缺口，不是当前已实现能力。

### 4.3 是否改名 `evidence` / `claim_type`

**v2 不改机械名。**

- `evidence[]` 的人类显示名可以是“来源”，UI 用 `sourcesOf(member) = member.sources ?? member.evidence ?? []` 兼容读取。
- `claim_type=evidence` 的人类显示名可以是“支撑”；内部枚举、`core/api.py:29`、`fold.py:291-313`、adapter/validator 和旧 schema 保持 `evidence`。
- 全量改为 `sources` / `support` 会触及 44 篇 header 字节、`content_hash`、Merkle root、oracle pin、独立 `state44.json`、validator、adapter、fold、views、producer、U0 等，信息收益低于成本。
- 需要全量改名时，另立 v3/独立 MAJOR 路线；不能把 UI 文案映射伪装成机械迁移完成。

### 4.4 默认不改 44 篇的理由与迁移窗口

当前 44 篇没有真实对象关系，且 44/44 `supersedes=self` 是 no-op。自动回填会制造关系，改写 header 又会使 raw bytes、producer `content_hash`、Merkle root、oracle 与独立审计行全部漂移。`real_snapshot.py` 的 oracle 机制要求 pinned oracle 与独立 audit 同时一致：`ui/real_snapshot.py:543-561,958-967`。

建议窗口：

1. **窗口 0：** v1 只读 + v2 只读解析；不改 44 篇，先补双读和关系空态。
2. **窗口 1：** 新建 3 个带真实关系的 v2 文档，关系由原作者/上游提交提案，Homura 正式化；不从路径、标题或时间自动推断。
3. **窗口 2：** 独立审计生成器能从 v1/v2 文档独立生成 `state44` 类逐文档行、hash、状态、关系审计后，才评估迁移旧文档。
4. **窗口 3：** 若人类明确接受全量迁移，先快照/备份，再整批迁移；任一校验失败整批回滚，不做半批。

首批关系 fixture（**候选，不是现状事实；写入前仍需对应文档作者确认**）：

| fixture | 建议关系 | 说明 |
|---|---|---|
| `h14.task.f37-homura-s-gun` → `h14.task.f37-b7-reconcile-overhaul` | `refines` 或 `supersedes` 二选一 | f37 文档明确有 predecessor 关系，但“细化”还是“取代”不能由文件名自动决定 |
| `h14.task.converge-s45-unified` → `h14.task.s3b-independent-review` | `supersedes` | H-14 inventory 明确记录残余被 S4.5 吸收；应由 owner 确认“吸收”是否等于取代 |
| `h14.task.s5-finalization` → `h14.task.f37-homura-s-gun` | `depends_on` | 仅作为关系链 pilot 候选；必须以 S5 当前拓扑/owner 的显式依据确认，不得根据时间顺序推断 |

三例均是 **pilot 候选而非已成立关系**；前两例须原 task owner 确认关系类型及 target generation，第三例须 S5 当前 topology owner 确认依赖语义后才能写。

## 5. Homura 新 prompt 结构草案（不重写全文）

目标正文控制在 **约 86 行，≤100 行**；所有规则细节外链到 schema/spec/validator，不在三份 prompt 复制。

| section | 行数预算 | 内容 |
|---|---:|---|
| 1. 角色与写面 | 6 | 正式化者；无知之幕；`.anchors/state` 与指定 header 可写；`public/modules` 只读 |
| 2. 输入与责任分界 | 6 | 正文、header、D2 pending、authority、关系提案；发现 ≠ 正式化；不猜语义 |
| 3. 两种载体 | 8 | 运行态 `.anchors/state` 的旧 16 项流程 vs 文档 `anchor-header/v1/v2` 的 14 项 + 可选 relations；明确不混写 |
| 4. 机械头合同 | 18 | exact 14 字段指向 schema；v1/v2 双读；`body_hash`/notary 派生字段/`supersedes=null` 规则；不复制完整模板 |
| 5. IRPSG 人类投影 | 10 | Identity/Relation/Progress/Standing/Grounds；I/C/V 不作为人类主进度；不把 V 称为验证 |
| 6. 关系录入 | 14 | 六类边、方向、target claim id、代次、max 8、unresolved；不写派生边/自由叙事/来源列表 |
| 7. push 合同 | 6 | 只读 fold card；critical 保留；meaning/action；关系与人类叙事不进入 push |
| 8. 写后校验 | 8 | 写入/修正/迁移时序；`anchor_validate`；block 回滚/隔离；事件留痕 |
| 9. 禁止项与引用 | 10 | 无占位、无批量伪造、无 fake authority、无 self-supersedes；指向 `spec §6.4`、schema、validator README、IRPSG/UI 合同 |

必须删除/外链的当前段：`:35-46`、`:59-77`、`:84-106` 的实现细节、`:139-144`、`:174-239` 大模板、`:244-254` VSCI 代码表、`:281-333` 11 条/AH-POS 全文、`:335-344` 元解释。`12-16`、`18`、`29-33` 只保留压缩后的职责/写面句。

## 6. Prokaryon / Homura / 模块13 数据流

| 阶段 | 责任者 | 数据 | 当前/建议边界 |
|---|---|---|---|
| 发现 D1/D2/D3 | Prokaryon/U0/HTM1 | `ChangeRecord`、header capture、`AnchorRecord` 候选 | D2 只读复用模块13 capture；不写 `.anchors`；`PendingCandidate.closure_relevant=null` |
| pending | U0 `u0_anchor_d2.py` | `PendingCandidate` JSONL、幂等键、TTL、`state=pending` | 只候选；不产生 closure；`u0_anchor_d2.py:584-605` 明确 append-only、never formalizes |
| 正式化 | Homura | 14 字段 header + 可选 relations；必要 authority/正文/证据 | Homura 审、修正、写入；关系只能来自作者/提案和可追溯依据，不由模型凭标题推断 |
| 事实账本 | U1 | append-only 治理/状态事件 | 只存事实事件和审计引用；不把 relations 或人类文案塞进 push |
| 状态投影 | U2 | 事件 + header → 投影状态/写前判定 | `I/V/C/S` 是派生代数；IRPSG 是面向人类的另一投影，不反写 VSCI |
| 模块13 core | H-07/H-08 | `AnchorLeaf`、commitment、state vector、Merkle、fold | fold 继续只做确定性聚类/状态；关系不改变 `I/V/C/S`，只供 view graph 的焦点边 |
| views/pull | 模块13 H-09 | `GraphNode/GraphEdge/ProofRef` | `part_of/evidences/at_time/owned_by` 继续派生；v2 relations 仅新增真实对象边，焦点态最多 1 跳 |
| push | 模块13 H-09 + U0 | cluster card、meaning/action、boundary | 只消费 fold card；预算/critical/OK 语义保持；不带 relations、正文、授权流水 |
| agent prompt | U0 prompt splice | header segment + push card + user text | 当前 `prepare_prompt` 顺序为 header → card → user：`u0_hsg_signal.py:965-1009`；未来只改变 header segment 的可机字段，不把 IRPSG 长叙事注入每轮 |
| UI | `real_snapshot.py` / views / Cherry | v1/v2 双读快照、IRPSG 人类投影 | 当前 real producer 的 `make_leaf` 丢弃 `claim` payload；若要关系可见，先修投影链，再做 UI，不靠 UI 猜边 |

#### 当前接线边界

- **[事实]** `u0_anchor_d2.py` 的 D2 只解析并 append `PendingCandidate`；模块头和 `PendingStore` 明确不写 `.anchors`、不正式化：`u0_anchor_d2.py:16-25,537-621`。
- **[事实]** 本次静态扫描未发现 D2 pending 队列直接调用 `governance_submit(anchor)` 或 Homura 的正式化执行器。U0 的 `on_governance_submit` 目前将 submission 映射成 `pre_closure` / `pre_high_risk` push 边界：`u0_hsg_signal.py:1012-1028`；`hsg_signal.pushed` 是信号事件，不等于锚点写入事实事件：`:218-225`。
- **[事实]** U0 `header_context` 能从 D2 rows 或显式 cold fallback 生成有限 header 文本，但该文本不是正式化事务：`u0_hsg_signal.py:708-736,770-915`。
- **[设计目标，非当前接线事实]** 目标闭环为：发现 → pending → 人类/治理裁决 → Homura 正式化 header + U1 同事务留痕 → U2 纯投影 → 模块13 提取/commitment/fold → push card → UI views。F37 spec 的“写锚点与证据事件同事务”是契约要求，不代表本次已证明生产链已连通：`.trae/specs/f37-homura-s-gun/spec.md:300-318`。
- **最大实现缺口之一**：pending 到 Homura 正式化的调度/回执，以及 header 写入与 U1 事实事件的事务闭环，需要单独查明/实现；不可用现有“观察治理提交并 push”替代。

### 6.1 关系与 push 的边界

- relations 是 claim → claim 的结构关系，进入 header/投影 graph；
- `evidence[]` 是来源引用，进入 Grounds/来源视图；
- `I/V/C/S` 是内部 fold 代数；
- push 是行动前的 cluster 级压缩信号；
- 人类 IRPSG 是 UI/卷宗投影；
- 五者不能互相越权替代。

## 7. s0601 / Geass / public 正式路由与 gate

### 7.1 必须走正式路由的变更

| 变更 | 路由 | 版本/影响 |
|---|---|---|
| 新增 `anchor-header/v2`、`relations[]` schema | **s0601 → 人类裁决 → Geass 写 `public/` → CHANGELOG** | v1 保持不动；若另立 `schema=anchor-header/v2` / 新 `$id`，按新格式版本 MAJOR 评估；若只在原 v1 schema 增可选字段才是 MINOR，但不满足“v1 冻结”口径。本建议选并行 v2 文件 |
| 修改 v1 required/enum 或把 `evidence` 改 `sources`、`evidence` type 改 `support` | **s0601 → Geass/public** | MAJOR 风险；需下游适配，不允许直接改 v1 |
| `AnchorRecord`/`PendingCandidate` 持久化新增 relations 字段 | **s0601 → Geass/public** | 若只在 header 读取而不落索引，v2 最小路线可不改这两个 schema；若落盘，新增可选字段也必须登记 |
| signal/push 载荷增加关系或 IRPSG narrative | **s0601 → Geass/public** | 本方案明确不做，因此当前不改 `signal.schema.json` |
| 新 Cherry ↔ iframe/IDE 关系协议字段 | **s0601 → Geass/public** | 跨进程 payload 属 `public/schema`；本方案沿用现有 `hsg:*`，不扩大 host 协议 |
| 44 篇 header 迁移 / 全量改名 | 非 public，但需 Homura 写权、改前快照、独立审计、整批回滚、人类 gate | 会改文档 bytes、content hash、root、oracle、state44 |

### 7.2 不重复询问但必须登记的 gate

全面授权不取消契约保护。以下作为本报告的 gate 登记，不在本节点重复向人类提问：

1. **载体边界 gate**：运行态 16 项与文档 header 14 项彻底分离。
2. **关系 gate**：六类关系、固定方向、target claim id、max 8、未解析标记；禁止自动推断。
3. **迁移 gate**：v1 只读/v2 新写；默认不改 44 篇。
4. **改名 gate**：v2 保留机械 `evidence`/`claim_type=evidence`，只做 UI 人话映射；全量改名另批。
5. **独立性 gate**：没有独立审计生成器前，不得把 v2 迁移或新 root 写成闭合证据。
6. **三 prompt 同步 gate**：未来 prompt 实施必须同步 `.opencode`、`.eureka`、模块2 三个副本，并做 hash/字节/行数对账。

## 8. 迁移建议与最大阻塞

### 8.1 推荐顺序

1. 先按第 5 节收缩 prompt，删除元污染；此步骤不改 public、不改 44 文档。
2. UI 先做 IRPSG 人话投影和“关系 0 条”诚实空态，保留 v1 字段双读；不要以 UI 映射宣称机械迁移完成。
3. 新增 v2 schema/validator/extractor/producer 双读，走 s0601/Geass/public；不把关系注入 push。
4. 用 3 个有作者确认的关系 fixture 做 v2 验证，独立核对 relation target、方向、未解析、max 8、旧 v1 读回不变。
5. 建立独立审计生成器后，再评估旧文档的 curated 迁移；自动推断关系、自动改 `supersedes=self` 均禁止。

### 8.2 独立审计生成器缺口

当前 producer 的 selfcheck 读取 pinned oracle 与独立 `state44.json`，但仓内没有与 producer 解耦、能从 v1/v2 文档重新生成该独立审计行的生成器。现有 `test_reports/f37/anchor_audit/full44/state44.json` 是产物，不是可审计的独立生成链。缺口依据：`ui/real_snapshot.py:543-561,958-967`；既有审计设计也把“仓内无独立审计生成器”列为硬阻塞：`test_reports/f37/hsg/constellation_design/11_homura_header_redesign.md:410-415`。

最小生成器应：

- 独立解析 v1/v2 header，不 import producer 的 `build_snapshot`；
- 逐文档输出 `document_bytes_sha256/body_hash/generation/status/authority/relations`；
- 独立重算状态计数、claim type、关系 target 解析和 unresolved；
- 与 producer 快照做双向差异，输出明确的 `PASS/FAIL/UNDECIDABLE`，不写 public，不自动 pin；
- 在任何 44 篇迁移前生成改前/改后两套审计证据。

### 8.3 当前最大阻塞

**最大阻塞不是 prompt 长度，而是“关系 v2 一旦落地，谁能独立生成并验证新的文档/关系/root/oracle 基线”尚未形成。** 在独立审计生成器、v2 双读契约和 3 个真实关系 fixture 之前，直接改 44 篇或全量改名会把可追溯基线变成自证闭环。

## 9. 审计结论摘要

- **元污染最严重 3 处**：`Homura_prompt.md:84-106 + 139-144` 的重复写前引擎/阶段语言；`:35-77` 的净化与 AGENTS.md 无关域；`:110-126 + 244-333` 的 16/14 混写、VSCI 代码转写、11 条/AH-POS 重复正本。
- **VSCI**：作为人类语义合同 **是过时**；作为内部 fold/push 代数 **否，不应删除**。人类改看 IRPSG。
- **v2 最小改动**：新增可选 claim-level `relations[]`，最多 8 条，六类有向关系，target 必须 claim id，保留 unresolved；v1 冻结、44 篇默认不改、v1/v2 双读。
- **当前未实现**：v2 schema/relations、prompt 收缩、关系投影、独立审计生成器均未落地；本文不宣称闭合。
