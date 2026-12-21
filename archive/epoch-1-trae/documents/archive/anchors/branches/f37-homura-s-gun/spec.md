# f37 · Homura-s-gun System · 锚点契约与信号系统（spec.md）

> **状态：设计对齐 v1 + W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过；**2026-11-01 人类批准 UI 风格并冻结 `samples/frozen_new_standard_v2`**；legacy 86 已文档化为 86 个独立 `anchor/v1` 文档并通过 H-01/H-02；**新增 H-14「真实 `.trae` 任务锚点整体映射」：H-14a 盘点完成 48/48；H-14b/c/d/e/f 未启动**；F37 未最终闭合。**
> **前身**：`.trae/specs/f37-b7-reconcile-overhaul/`（冻结为 predecessor；其 B7/LDR/W1–W7 为历史基线，不再作为活跃计划）。
> **定位**：Eureka 本身即 AC 范式 v7 的工程化实现；本 spec 不另立版本口号，只定义 Eureka 内的锚点契约与信号系统。
> **性质**：规范 + 架构 + 任务/证据锚点。不替代 GN-004 独立审查与人类裁决。

---

## 〇、三段交接

### (1) 工程过程

1. 两轮 Popper's Sword 诊断：第一轮定位 B7 下游表征（SSE/假就绪/tick/watermark/锁）；第二轮升级为锚点记账系统诊断，确认本质是「记账没有定义」。
2. 量化复算：86 锚点 / 960 账本 ref / 20 交集 / 66 零事件 / 62 同指纹 / `support_mask` 960/960 全 0 / `【锚点域】` 0 次 / 12 条永久不一致约 6,480 行。
3. 与人类逐轮讨论裁决：真相模型、信任锚格、Merkle DAG+属性图+范围偏序、声明块、校验夹具、折叠/星座、UI 多视图、Homura 责任。
4. 形成本 spec + topology + tasks + checklist；待 GN-004 与人类审查。

### (2) 交接状态

- **设计对齐 = 已闭合（讨论收敛；GN-004 r4 警示放行，P0=0）**；**H1 四项已裁（A 全部权限 / B 档 C 全量 / C ① / D 先 warn 后 block）**；**W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行；P0=0、P1=0）**；**B7 未闭合；R9 L2-LIVE 继续暂停**。
- **2026-11-01 状态更新**：UI 风格已批准并冻结（`samples/frozen_new_standard_v2`，140/140）；legacy 86 已按新规矩文档化为 86 个独立锚点文档（头部声明 + 唯一 anchor 块），H-01/H-02 86/86，归档副本已落 `.trae/documents/archive/anchors/legacy/`；**新增 H-14 真实 `.trae` 任务锚点整体映射**（48 个 spec task 为一级单位，不把 1,619 个 documents 全量硬塞）。
- 未闭合：W5（T3 待执行/人类签收）；legacy 86 物理封存/U1 tombstone 未执行；`.anchors` 未归档；H-14b/c/d/e/f 未启动；F37 未最终闭合。
- 下一接续点：H-14 盘点与映射 → 真实实践 UI 样张；G-HSG-2 T3；人类签收/活测另定。

### (3) 最终结果（本批）

- 四锚：本文件（定形）/ `topology.md`（结构）/ `tasks.md`（执行）/ `checklist.md`（证据）。
- 无代码、无 live、无迁移、无闭合。

---

## 一、目的与价值（Why）

### 1.1 一句话

> **为长程实践提供一个低复杂度、可验证、可行动的锚点信任信号：让 agent 在一次行动前知道“手上这份状态能不能信”，让人类在一眼之内看到“整个实践的图景”。**

### 1.2 问题（为什么需要它）

长程实践的执行是离散的，断面之间只能靠锚点/记录传递状态。传递必有损，于是会出现四类事故：

1. **假闭合**：agent 声称“做完了”，但没有证据；
2. **过期引用**：新断面仍在用已被取代的结论；
3. **冲突状态**：多条支线对同一检查点给出不同结论；
4. **静默漂移**：没人发现状态已偏，直到返工。

这些事故单看每一步都没错，跨断面才错。锚点信号的价值就是**在漂移累积成事故之前，用低成本让它可见、可打断、可恢复**。

### 1.3 第一性原理

- **检测与诊断分离**：全局检测必须 O(1)/O(log n)；诊断按需拉取。
- **声明与事实分离**：锚点文件是 claim，不是 fact；事实只在 L0 事件流。
- **语义与谓词分离**：谓词只验“见证是否合格”，不判“语义是否为真”。
- **折叠与呈现分离**：内部可复杂；对 agent 的输出必须 O(1) 自描述。
- **有序与流动分离**：权威默认有序；流动性来自能力令牌、回滚纪元、证据依赖失效，而不是改排名。

### 1.4 非目标

- 不是运维 dashboard；不是“证明锚点为真”的法庭。
- 不做全量历史扫描；不做每步注入；不做 ZK（现阶段负收益）。
- 不替代 GN-004/人类裁决；不重写账本历史。
- 不要求所有文档都成为锚点；只对“声明了 claim”的文档负责。

### 1.5 与旧 f37 / B7 的关系

旧 f37 解决了 B7 的性能与拓扑（LDR/增量/worker/SSE 看门/W4 幂等）。本 spec 承认其工程价值，但指出：

> **B7 的 5 项稳定门不足以证明“锚点说对了”；即使全绿，`evidenceCoverage=0` 与自指注记仍可共存。**

B7 降为 Homura-s-gun 的一个**历史组件/legacy 输入**；新的验收以本 spec §十一为准。

---

## 二、不变量（I1–I12）

| # | 不变量 |
|---|---|
| I1 | L0 事件流是唯一事实源；锚点文件是 claim，不是 fact。 |
| I2 | 任何锚点声明必须有稳定 `id`、显式 `scope`、`claim_type`、`asserted_status`、`generation`、`asserted_by`。 |
| I3 | 闭合类声明必须有 `authority ∈ {human, gn004}`；`系统自动` 永不产生 `SUPPORTED`。 |
| I4 | 任何 `SUPPORTED` 必须有 witness 匹配 `content_hash` + 权威白名单 + 时效/范围。 |
| I5 | 禁止自指：B7/校验器不得把自己写的注记当作证据；`origin=b7` 不进入支持集。 |
| I6 | 同一 `(scope, subject, claim_type)` 至多一个活跃 claim；修正必须新 `generation` + `supersedes`。 |
| I7 | 正文编辑不得使锚点无故过期：证据哈希用剔除 anchor 块后的 `body_hash`。 |
| I8 | 无效/无证据锚点只能进 `UNVERIFIED / QUARANTINED`，不得静默当作 OK。 |
| I9 | 信号必须 O(1) 自描述：每个非 OK 项必须有 `meaning` + `action`；不得要求 LLM 猜语义。 |
| I10 | 关键簇（阻断闭合/安全/不可逆）永远保留；热簇超预算必须明说“还有 K 个”，不得静默截断。 |
| I11 | 迁移不重写账本、不删历史；legacy 只读折叠/隔离。 |
| I12 | Homura 对锚点声明的合法性、完整性、正式化负最终责任；agent/subagent 可起草，但不得绕过 Homura。 |
| I13 | **执行者（agent/subagent）不写锚点**；Homura 维护/声明/正式化，GN-004 独立审查；**治理族（Homura/Geass/GN-004）保留完整工具能力**，隔离靠角色与审查，不靠工具白名单。 |

---

## 三、范围与边界

### 3.1 范围内

- 锚点声明契约（文档级 `anchor` 块）与提取适配器（L0/L1/L2/L3）。
- 轻量合法性夹具（`anchor_validate`，批量、必终止）。
- Homura 提示词中的声明义务与直接校验入口。
- 公证/承诺/状态向量/有界格 fold。
- 星座折叠、信号 push/pull API、任务/证据/时间/责任/宝石五视图。
- `modules/模块13_Homura-s-gun锚点契约/`（core/extractors/validators/adapters/views/signal_api/ui）。
- legacy 迁移（86 锚点分类/隔离；`.anchors` 归档）。

### 3.2 范围外

- R9 L2-LIVE 恢复（继续暂停；B7 不代 R9 闭合，R9 不代 B7 闭合）。
- 内核/桥的 B7 性能再优化（旧 f37 已覆盖）。
- 跨组织隐私/ZK；超图；动态社区检测。
- UI 视觉精修（本 spec 只定数据模型与默认交互，视觉可作为后续子支线）。

### 3.3 硬边界

- 不写 `public/`（schema 只出草案，走 s0601 + Geass + 人类）。
- 不写 `.anchors`、共享 `b7`、共享 8770/4096（迁移只读；实际写入需人类授权窗口）。
- 不改内核基线；不改 Cherry 本体。
- **共享面**（4096/8770）不跑真实回合、不重启/杀进程；**通道 B（MDLT）真实注入与 live 渲染仅限 SI 私面或人类授权窗口，单次 ≤5min**；单命令 ≤120s；单测 ≤5min；不弹可见窗。

---

## 四、领域模型

### 4.1 实体

```text
Anchor(anchor_id, display_ref, scope, subject, claim_type,
       generation, supersedes, status,
       claim{asserted_status, asserted_by, asserted_at},
       evidence[EvidenceRef], authority{kind, actor, decided_at},
       valid_until{seq|time|dependency}, provenance,
       body_hash, content_hash, created_at, updated_at, closed_at)
```

- **Anchor** = 稳定身份 + 世代链；`anchor_id` 与 `display_ref` 分离。
- **Claim** = 声明内容；`asserted_by` 是“谁说的”，`asserted_at` 是“何时说的”，`authority` 是“谁认证的”（`authority.decided_at` 为认证时刻，二者分离）。
- **Evidence** = 显式引用（文件/事件/测试/裁决），带 `hash`。
- **Witness** = 可验证的证据绑定（事件 + 权威 + target + 时间）。
- **Scope** = `{project, line, phase, environment, owner}`；`in_scope` 由注册表判定。
- **Generation** = 修正代数；同 `(anchor_id, generation)` 不可变。
- **声明字段（L1，可写，进文档级 anchor 块）**：`id / scope / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`。
- **notary 派生字段（L3，不进声明块）**：`basis_key / content_hash / created_at / updated_at / closed_at / anchor root` 由 notary/投影计算，作者不得手写；`content_hash` 仍用于身份/幂等/世代校验。

### 4.2 真相层级

| 级 | 载体 | 权威性 | 可写者 | 可重建 |
|---|---|---|---|---|
| L0 事实 | `events.jsonl`（typed，append-only） | **唯一权威** | U1 单写者 | 否 |
| L1 声明 | 文档级 `anchor` 块（世代链） | claim，不是 fact | 事务化写入器/Homura 正式化 | 否 |
| L2 投影 | U2 纯函数 `project(L0, L1, policy)` | 派生 | 无人 | 是 |
| L3 缓存 | `b7/readmodel.sqlite` / notary index | 可弃 | notary/worker | 是 |

### 4.3 状态向量

```text
State(scope) = (I, V, C, S)
I ∈ {intact, tampered, unknown}
V ∈ {valid, suspect(k), invalid(k), unknown}
C ∈ {complete, incomplete(k), unknown}
S ∈ {settled, open(k), conflict(k), unknown}
```

- 同一向量服务恢复与闭合；不同消费者取不同阈值，不做两套信号。
- `unknown` 不是 OK；`coverage = supported / (supported + unverified)` 必须可见。

### 4.4 权威：有序但流动

- 默认格：`human > gn004 > rule_engine > system_auto`。
- **能力令牌**：`(actor, capability, scope, evidence_requirement, expiry, delegable, revocable)`；支持委托/撤销/quorum。
- **回滚纪元**：`rollback_epoch` 事件 → 沿证据依赖图反向失效 → 受影响 claim 变 `UNKNOWN`，需重验；**回滚必须产生新 `generation` 且 `supersedes` 指向被回滚者**；权威排名不变。
- **证据依赖失效**：证据变化自动标脏依赖闭包。
- 不采用自由浮动信誉分；不采用纯选项式临时授权。

### 4.5 结构：完整性层 + 语义层 + 管辖层

| 层 | 结构 | 负责 |
|---|---|---|
| 完整性/版本 | Merkle DAG（内容寻址、只追加、分支/合并） | 不可篡改、包含证明、历史 |
| 语义关系 | 类型化属性图（`part_of/depends_on/evidences/refines/supersedes/conflicts_with/applies_to/owned_by`） | 多维关联、渐进明细 |
| 管辖 | 范围偏序（DAG/lattice，不是树） | 跨任务/支线/阶段的归属与优先级 |

- 三层共享同一批内容寻址节点；视图是投影，不是三套数据。
- 渐进明细用 `refines` 边；父状态 roll-up，身份不变。
- 暂不上超图/CRDT 强合并；冲突是一等状态。

### 4.6 生命周期

```text
declared → active → closed → reopened / superseded / archived / quarantined
```

非法迁移：`closed→closed`（重复写）、无 tombstone 删除、`archived→active`（无 reopened 事件）。

---

## 五、声明契约

### 5.1 文档级唯一块（已裁决）

- 每个承载锚点的文档最多一个 fenced ` ```anchor ` JSON 块；块内 `claims[]`。
- 不引入 sidecar / 逐锚点文件；legacy 统一收敛为一份 legacy 文档级块。
- 文档正文是证据/正文；块是机器接口。

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [{
    "id": "f37.b7.c-f37-9",
    "subject": {"kind": "checkpoint", "id": "C-f37-9"},
    "claim_type": "closure",
    "asserted_status": "未闭合",
    "asserted_by": {"kind": "agent", "actor": "eureka"},
    "asserted_at": "2026-10-30T09:40:00+08:00",
    "generation": 1,
    "supersedes": null,
    "status": "declared",
    "body_hash": "sha256:...",
    "evidence": [{"kind": "report", "ref": "test_reports/f37/w7/shared/b7_gate_turn.json", "hash": "sha256:..."}],
    "authority": {"kind": "human", "actor": "jopsa", "decided_at": "2026-10-30T..."},
    "valid_until": {"seq": 10200},
    "provenance": "declared"
  }]
}
```

### 5.2 字段

- 必填：`id / scope / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`。
- `asserted_by` 与 `authority` 分离：前者是断言者（agent/human），后者是认证者（human/gn004/rule_engine）；闭合由后者决定。
- `asserted_at`：断言时刻（ISO-8601 date-time），与 `authority.decided_at`（认证时刻）分离；必填。
- **notary 派生字段不进声明块**：`basis_key / content_hash / created_at / updated_at / closed_at` 由 notary/投影计算；作者写入即 L-01 非法字段。
- `body_hash`：剔除 anchor 块后的正文哈希，作为正文证据；正文编辑不无故使 claim 过期。
- `generation/supersedes`：修正必须新世代；禁止覆盖。
- `valid_until`：seq/时间/依赖哈希；闭合类不得永久有效。
- `provenance ∈ {declared, structured, heuristic, llm}`；后两者只能提案。
- **legacy 归档口径（2026-10-30 裁决）**：legacy 86 强并入 `anchor/v1`，`scope=f37/b7`、`status=archived`、`provenance=structured`、`evidence.kind=file`（`ref=.anchors/...`）、`authority={kind:none,actor:"none",decided_at:<asserted_at>}`；真实 sha256，不得 `pending`；分类桶只留 CSV/JSON，不进声明块。

**哈希语义表（防止四个同族哈希混用）**：

| 名称 | 算在什么对象上 | 剔除什么 | 何时重算 | 用途 |
|---|---|---|---|---|
| `content_hash` | 规范化 claim 字段 | 不含正文、不含时间戳；**不落声明块（notary 派生）** | claim 变化 | 身份/幂等/世代 |
| `body_hash` | 文档正文 | 剔除整个 `anchor` 块 | 正文变化 | 正文证据/避免误判过期 |
| `evidence.hash` | 被引用证据文件/事件 | 无 | 证据变化 | 绑定 witness |
| `witness` | `(evidence, authority, target, time)` 的派生验证结果 | — | 求值时 | 不落盘为独立哈希；可复算 |
| `anchor root` | 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根 | — | 变更路径 | 全局完整性与证明 |

### 5.3 提取（L0–L3）

| 层 | 手段 | 可信度 | 能否直接影响闭合 |
|---|---|---|---|
| L0 | 显式 `anchor` 块 / 立锚点工具 | 最高 | 可以（仍需 authority） |
| L1 | 结构化适配器（表格/JSON/checklist/schema） | 高 | 可以（字段合法 + witness） |
| L2 | 正则/关键词/模式 | 低 | 不可以，只提案 |
| L3 | LLM 读自由文本，输出候选 + span | 中低 | 不可以，须确认 |

**规则**：提取只提案，权威才确认；无 scope/无证据/无权威 → 不影响闭合；覆盖度从闭合判据推导，不从“提取到了什么”推导。

### 5.4 语义不进谓词

- 谓词只检查：见证存在、权威足够、target 匹配、时效/范围合法。
- 语义是否“足够”由 GN-004/人类/规则负责；夹具不做语义裁判。
- claim_type 数量有限（closure/evidence/coverage/counter/craft/custom）；新类型注册适配器 + 谓词表项。

---

## 六、校验夹具（anchor_validate）

### 6.1 定位

**轻量机械合法性脚本**，不是语义裁判；Homura/GN-004 的直接入口；确定性、本地、无网络、无 LLM。

### 6.2 规则（L-01–L-08）

| rule | 检查 |
|---|---|
| L-01 | schema/必填/枚举非法 |
| L-02 | `scope` 缺失或不在注册表 |
| L-03 | 证据不存在 / 哈希不匹配 |
| L-04 | 闭合类 `authority ∉ {human, gn004}`（`rule_engine`/`system_auto` 均不足）。**归档豁免**：仅 `claim_type ∈ {closure, evidence}`、`status=archived` 且 `provenance=structured` 的 legacy 归档 claim，`authority.kind=none` 不触发 L-04（归档不是活跃闭合声明）；**活跃 claim 与 `craft/coverage/counter/custom` 不放宽**。 |
| L-05 | 闭合无 `valid_until` |
| L-06 | `generation` 非单调 / `supersedes` 无效 |
| L-07 | 占位/模板文本（词边界/合法词表；`_` 作 token 分隔符，`TODO_value`/`foo_PLACEHOLDER` 命中；合法精确值如 `legacy_placeholder` 不误报） |
| L-08 | 自指（证据指向 B7 注记/自身）。**归档豁免**：仅 `claim_type ∈ {closure, evidence}`、`status=archived` 且 `provenance=structured` 的 legacy 归档 claim，`evidence.ref` 指向 `.anchors/` 历史文件不算自指；**活跃 claim 与 `craft/coverage/counter/custom` 不放宽**。 |

**归档豁免边界（L-04/L-08，2026-10-30 裁决）**：

- 适用条件必须**同时满足**：`claim_type ∈ {closure, evidence}`（P2-1 门；`craft/coverage/counter/custom` **不享受**豁免）；`status == "archived"`；`provenance == "structured"`；`evidence.kind == "file"` 且 `ref` 指向 `.anchors/` 历史文件；`authority.kind == "none"`。
- 豁免**只影响 L-04 与 L-08**，不改变 L-01/L-02/L-03/L-05/L-06/L-07，也不产生 `SUPPORTED`；归档 claim 永远不得进入活跃集。
- 实现要求（H-02 同口径）：豁免必须是**显式谓词**（`is_archived_legacy(claim)`），不得全局关闭 L-04/L-08；活跃 claim 的任何放宽均视为缺陷。

### 6.3 输出与批量

- 输出：`path / pointer / rule / severity / message / fix`；必须指出错在哪一行/哪个字段。
- 批量：`anchor_validate <path...>` 或工具调用，支持一次 4 条/多文件；纯本地；目标 <100ms/批；硬超时 + 批大小上限；**保证终止**。Homura/GN-004 走**工具通道**，不依赖 Bash。
- 合法/非法 fixture 双通过/双拒绝；非法 fixture 断言精确 `rule + pointer`。

### 6.4 Homura 责任（I12）与 11 条硬规则

- Homura 是锚点声明维护的**最终责任者**：agent/subagent 可起草，Homura 必须审、修正、正式化；其他 AI 没写，Homura 必须补写。**Homura 保留完整工具能力（含 Write/exec/时间查询）**；不以工具白名单限制其 agency。隔离靠“执行者不写锚点 + Homura 维护 + GN-004 独立审查”，不靠削权。
- 写后必须调用 `anchor_validate` 工具/CLI；`block` 级错误 → 回滚/隔离，不得进入活跃集。
- GN-004 使用同一入口做独立复核；语义足够性由 GN-004/人类判断。

**11 条硬规则（原文，固定进 Homura 提示词）**：

1. 每次写锚点必须同时写：文档级 `scope` + claim 必填 14 项 `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`（`provenance=declared`）；`basis_key/content_hash/created_at/updated_at/closed_at` 为 notary 派生，不写。
2. 禁止占位锚点、批量生成、无见证写“已闭合”。
3. 无 `scope` 拒写；无 `evidence` 只能 `unbacked`，不能 `supported`。
4. `系统自动` 永不确认闭合；闭合类至少 GN-004/人类。
5. 禁止把 `状态_标注` 当证据；禁止把自身注记写进它读取的账本。
6. 修正必须新 `generation` + `supersedes`，禁止无声覆盖。
7. `valid_until` 必须写（seq/时间/依赖哈希）；闭合类不得永久有效。
8. 写锚点与证据事件同事务；失败即拒绝，不得 log-and-continue。
9. legacy 锚点只做一次性分类/隔离，不得重新声明成新状态。
10. 声明块必须对信号 API 可见，不得有隐藏状态。
11. 写后必须调用 `anchor_validate` 工具/CLI；不合法即回滚/隔离并报错。

### 6.5 不变量 ↔ 规则 ↔ 责任映射

| 不变量 | 机械规则 | Homura 义务 | GN-004/人类 |
|---|---|---|---|
| I1 L0 唯一权威 | 无（notary 只读 L0） | 不得把锚点当事实 | 审查模型 |
| I2 必填字段 | L-01/L-02/L-06/L-07 | 写入完整字段；拒绝占位 | 抽查 |
| I3 闭合权威 | L-04 | 拒绝不足权威 | 关键闭合裁决 |
| I4 witness 匹配 | L-03/L-05 | 绑定证据/时效 | 语义足够性 |
| I5 无自指 | L-08 | 排除自身注记 | 抽样复核 |
| I6 同键唯一活跃 | L-06 + notary 唯一性检查 | 新世代替代 | 争议裁决 |
| I7 body_hash | H-01 schema/校验 | 剔除块后计算 | 抽查 |
| I8 无证据隔离 | L-03/L-04/L-05 | 隔离/回滚 | 确认隔离 |
| I9 信号可行动 | A-C8/A-C9 | 生成 meaning/action | 零上下文验收 |
| I10 关键簇保留 | A-C7/A-C8 | 不静默截断 | 验收 |
| I11 不删历史 | A-C5 | 只读归档 | 迁移签收 |
| I12 Homura 责任 | A-C3 | 审/修正/补写 | 独立审查 |

> 空白格明示“无机械保证（人工）”；不得把人工项伪装成夹具项。

---

## 七、信号与折叠

### 7.1 星座折叠（已裁决）

- 分类/去重/隔离：**互斥三桶** = 62 占位 + 12 unbacked + 12 legacy_open = 86；**交叉属性（不可相加）** = 66 无记录、20 有事件、8 占位有事件、74 noClaim（即 status=当前不可判定）；`.anchors` 降为 legacy 归档。
- 活动集有界格 fold：`I/V/C/S` join；结合/交换/幂等；增量更新。
- 聚类：确定性 `scope × claim_type`。
- 时间增量：since last ack；冷簇只计数。
- 注意力：热簇详述；关键簇永远保留；超预算明说“还有 K 个”。
- 语义：每行 `meaning + action`。
- 证明：卡上只放根 + `proof_ref`，细节 pull。

### 7.2 当前 86 锚点实测

- 139,401 B / 约 35k–70k tokens（比 `current-note.md` 还大）；
- 62/86 同一占位指纹；66/86 零账本事件；12 条永久不一致约 6,480 行；
- **互斥三桶（唯一可守恒口径）**：`62 legacy_placeholder + 12 legacy_unbacked + 12 legacy_open(8 未闭 + 4 已闭) = 86`。
- **交叉属性（不得与三桶相加）**：`66 零事件 = 54 placeholder-no-event + 12 unbacked`；`20 有事件 = 8 placeholder-with-event + 12 legacy_open`；`74 noClaim（status=当前不可判定）= 54 + 8 + 12(unbacked)`。
- 折叠后示例：`86 anchors; 62 placeholder + 12 unbacked + 12 legacy_open; 0 supported`。

### 7.3 交付（push/pull）

- **push**：会话开始/恢复、闭合前、高风险动作前；热星座卡；无热簇一行 OK。
- **pull**：`anchor_view(kind, scope, depth)`，`kind ∈ {constellation, task, evidence, time, responsibility}`；`depth 0/1/2`。
- **预算**：工程验收期望，不是系统约束，也不进入 LLM 显式约束；实现后实测，不过度卡死/夸张。
- **不猜语义**：每行自描述；未来无 Eureka 语料的模型也能读。

---

## 八、视图与 UI

### 8.1 五视图（同一图的不同投影）

- 宝石星座（默认）：簇=星团，锚点=宝石；颜色=状态，大小=影响，亮度=覆盖，脉冲=变化；
- 任务视图：范围 DAG / roll-up；
- 证据视图：锚点—证据连线，虚线=缺失/过期；
- 时间视图：时间轴 + 回滚纪元；
- 责任视图：owner/authority 分组，冲突高亮。

### 8.2 交互

- 语义缩放：远=簇；中=热锚点/异常轨道；近=单宝石 + 卡片 + 证明。
- 标签：`closure/evidence/craft/todo`、`hot/cold`、`legacy/active`、`human/gn004/rule_engine`。
- 点击下钻；不一次性铺开。

### 8.3 数据模型

节点/边/状态/证明引用/时间戳/owner 必须图就绪；UI 可后做，数据模型现在定。

---

## 九、模块架构

```text
modules/模块13_Homura-s-gun锚点契约/
  core/          # 承诺、Merkle DAG、范围偏序、状态向量、fold
  extractors/    # L0–L3 提取
  adapters/      # 每种锚点类型的 claim/witness/predicate
  validators/    # anchor_validate（8 规则、批量、必终止）
  views/         # 五视图投影
  signal_api/    # push/pull API
  ui/            # 宝石星座 + 四视图
  tests/         # fixture/红先证/性能
```

- 依赖：模块13 可读模块0/1/2/3 的公开接口；不反向依赖；不写共享面。
- public 契约：`anchor/v1` schema、signal schema、adapter 接口、**事件日志 `checkpoint_ref` 空值/`ref_kind`（CH 项）** → 草案 + s0601 + Geass + 人类。
- Homura：模块2 `agent_config/Homura/` 提示词 + **完整工具能力**（Write/exec/时间查询等）+ `anchor_validate` 入口；治理族能力缺失视为建设漂移，由 H-03b 恢复并审计；GN-004 独立审查锚点。
- AC v7：不另立口号；本 spec 即 Eureka 内的工程化定义。

---

## 十、迁移（不重写账本、不删历史）

| 存量 | 处理 |
|---|---|
| `.anchors/*.json`（86） | **互斥三桶**：62 `legacy_placeholder` + 12 `legacy_unbacked` + 12 `legacy_open`（8 未闭 + 4 已闭）= 86；收敛为一份 legacy 文档级块；目录归档，不删。取数源：`legacy_placeholder := handover_sections.final_result.content_fingerprint == 69fcde9f…`（嵌套字段，不是文件 MD5）；`legacy_open := anchor.id ∩ ledger.checkpoint_ref ≠ ∅ 且 unverified`；`legacy_unbacked := 其余零事件锚点` |
| 6,480 行历史注记 | 只读折叠为 12 个 span；不回写 |
| 940 个非锚点 ref | **只读打标** excluded，桶按互斥优先级 `per_* > submission* > probe* > other`：**per 205 / submission 394 / probe 1 / other 340 = 940**；`960 = 940 + 20 锚点 ref`。contains-probe 原始 60，其中 34 已被 `submission*` 吸收、26 落 `other`，不得直接相加。**U3 停止写 `per_*` = 写侧 CH 项**（模块3 owner，并入 CH-HSG-1），不在只读迁移内 |
| 空 `checkpoint_ref` | **仅 `状态_标注` 空 ref = 995**；全表空 ref = 1,032（另 37 `审查_结论`）。空 ref 在 v1.0.0 契约内**合法**；只读标 `orphan_annotation`；**写侧拒绝空 ref = CH 项（s0601 + Geass + 人类）**，未批前不得宣称治愈 |
| 20 个有事件锚点 | 其中 12 = `legacy_open`（8 未闭 + 4 已闭），8 = placeholder-with-event；证据回溯；不足者标 unbacked；不把“有事件”当“有证据” |

**附加口径**：
- 归并键 = 锚点文件内 `id` 字段 ∩ 账本 `checkpoint_ref`；**文件名 ∩ ref = 0**（sanitize `:`→`_`），不得用文件名复算。
- legacy 归档目标 = `.trae/documents/archive/anchors/legacy-86.anchor.md`（一份文档级块）+ `.anchors/` 只读封存；tombstone 事件类型 = `anchor.archived`；恢复 = 重新读归档 + `anchor.reopened` + 新 generation + 回放事件；人类批准分类表。
- 顺序：只读分类 → 只读打标 → 新协议并行（双写不双读）→ 切换（单读）→ 归档。全程 append-only。

---

## 十一、验收判据（C-HSG）

| # | 判据 | 证据 |
|---|---|---|
| C-HSG-1 | 四锚 + 价值意图 + 架构经 GN-004 + 人类批准 | 本目录 + GN 记录 |
| C-HSG-2 | 文档级声明块 schema + 正反 fixture | H-01 证据 |
| C-HSG-3 | 校验器 8 规则、批量、<100ms/批、必终止、精确 pointer | H-02 证据 |
| C-HSG-4 | Homura 11 条硬规则 + 写后强制校验 + 补写责任 + 写面/权限迁移 | H-03a/H-03b 证据 |
| C-HSG-5 | scope 注册表 + 跨 scope 覆盖规则 | H-04 证据 |
| C-HSG-6 | legacy 86 分类守恒 + 人类复核 | H-05 证据 |
| C-HSG-7 | 真相模型：L0 唯一权威；无自指；claim≠fact | H-06/H-07 证据 |
| C-HSG-8 | 星座折叠：O(1) 卡、关键簇保留、无静默截断 | H-08 证据 |
| C-HSG-9 | 信号 push/pull 自描述、四视图 API | H-09 证据 |
| C-HSG-10 | UI 宝石星座 + 四视图 + 语义缩放 | H-10 证据 |
| C-HSG-11 | 通道 A/B + 红先证 + 器械自检 | H-11 证据 |
| C-HSG-12 | GN-004 T3 + 人类签收；迁移/回滚演练 | H-12 证据 |
| C-HSG-13 | 信任锚：能力令牌/回滚纪元/证据依赖失效（回滚=新世代+supersedes） | H-07 证据 |
| C-HSG-14 | 结构：Merkle 包含证明 / 属性图 refines roll-up / 范围偏序 | H-07 证据 |
| C-HSG-15 | 提取 L2/L3 永不产生 `SUPPORTED`；无 scope/证据不影响闭合 | H-06 证据 |
| C-HSG-16 | push 四类边界确实发生；零上下文模型可据卡行动 | H-09 证据 |
| C-HSG-17 | 迁移：940/995/20/6,480 只读归因；写侧 CH 未批前不宣称治愈 | H-05 证据 |
| C-HSG-18 | 模块13 已登记到工程目录拓扑（所有权/依赖/启用） | H-00 证据 |
| C-HSG-19 | 档 A 单 scope 直出卡（H-03b，不依赖 notary/fold） | H-03b 证据 |

---

## 十二、风险与回退

| 风险 | 缓解 |
|---|---|
| 声明块漂移/占位复发 | Homura 硬规则 + 校验器 block + 定期抽检 |
| 校验器自身缺陷致 LLM 死循环 | 纯本地有限检查、硬超时、批上限、fixture 自测、失败即 escalate |
| 折叠隐藏关键簇 | 关键簇永远保留；超预算明说“还有 K 个” |
| 正文编辑误判过期 | `body_hash` 剔除 anchor 块 |
| 多 scope 碎片化 | scope 注册表 + 校验 |
| legacy 迁移误判 | 只读分类 + 人类批准 + 不删历史 |
| 权限/共享面冲突 | 不碰共享面；迁移只在人类窗口；跨线协同按 §4.15 |

回退点：schema 草案前（无产品改动）→ validator 可独立回退 → notary 可删索引重建 → legacy 归档可恢复。

---

## 十三、MVP 收手点与待裁决策

### 13.1 MVP 收手点（人类选一）

- **档 A（最小价值）**：H-00/H-01/H-02/H-03a/H-03b + 文档级声明 + **单 scope 直出卡**（不依赖 notary/fold；直接读当前锚点块）= 价值已交付；Merkle DAG/属性图/折叠/UI 为增强。
- **档 B（推荐）**：档 A + H-04/H-05/H-06 + H-07/H-08 + H-09 push/pull（不含 UI）= 信号可用且迁移完成。
- **档 C（全量）**：H-00~H-12 全量，含 UI 五视图。

**档 → C-HSG 子集（H1 裁 B 的前提）**：

| 档 | 必过判据 |
|---|---|
| A | C-HSG-1/2/3/4/18/19 |
| B | A + C-HSG-5/6/7/8/9/13/14/15/16/17 |
| C | 全部 C-HSG-1~21（含 UI/双通道/收口；20=风格冻结+文档直达，21=H-14 真实实践语料） |

- **全档公共项**：任何档收口前，H-11 通道 A/B 必跑、H-12 必过 GN-004 T3 + 人类签收（C-HSG-11/12 不因档位裁掉）。

- **档 A 直出卡 owner**：H-03b（写后/校验后返回单 scope 直出卡，不依赖 notary/fold；机判见 A-C8-04）。
- H-12 闭合判据 = **所选档对应子集全覆盖**，不是永远“1~19 全覆盖”。

### 13.2 人类裁决（A/B/C/D）

**已裁（2026-10-30）**：A = 治理族全部权限；B = 档 C 全量；C = ① 保持合法空值（只读归因）；D = 先 warn 后 block。

- **A. 治理族工具能力（已裁：全部权限）**：Homura/Geass/GN-004 **保留完整工具能力**（含 Write/exec/时间查询）；若当前 config 缺工具，是建设漂移，由 H-03b 恢复并审计。隔离靠“执行者不写锚点 + Homura 维护 + GN-004 审查”，不靠削权。可讨论的残余风险：Homura 改写正文 → 由写事件/diff/GN-004 审查控制，而非工具白名单。
- **B. MVP 收手点（已裁：档 C 全量）**：H-00~H-12 + UI + 双通道 + 收口；C-HSG-1~21 全量（20/21 为 2026-11-01 追加）。
- **C. `checkpoint_ref` 空值（已裁：①）**：保持 v1.0.0 允许空值，仅只读归因；写侧收紧后延到 CH-HSG-1。
- **D. `evidenceCoverage` 红线（已裁：先 warn 后 block）**：迁移期 warn，稳定后 block；W3 前定阈值。

**W1 P1 清障追加裁决（2026-10-30，人类已裁；不重开）**：

- **P1-5 = A**：声明块增加 `asserted_at`（date-time，断言时刻）；`basis_key / content_hash / created_at / updated_at / closed_at` 为 notary 派生，**不进声明块**；§5.2 必填补齐 `status / supersedes / body_hash / asserted_at`。
- **legacy = B（强并入 anchor/v1）**：legacy 86 改为合法 `anchor/v1` 文档级块；`scope=f37/b7`（**不新增** `f37/b7-legacy`）；移除 claim 级 `scope/legacy/note` 等 schema 外字段；`evidence.kind=file`（`ref=.anchors/...`）；`authority={kind:none,actor:"none",decided_at:<asserted_at>}`；`status=archived`；`asserted_at` 取分类 `taken_at`；`body_hash`/`evidence.hash` 用真实 sha256，不得 `pending`；`valid_until.dependency` 用证据 sha256；分类桶只留 CSV/JSON。
- **L-04/L-08 历史豁免**：仅 `status=archived` 且 `provenance=structured` 的 legacy 归档 claim，`.anchors/` 历史 ref 不算 L-08 自指，`authority.kind=none` 不触发 L-04；**不得放宽活跃 claim**；H-02 同口径实现显式谓词。
- **P1-1**：legacy scope 统一 `f37/b7`，H-04 注册表不新增 scope。
- **P1-4**：L-07 占位 token 改词边界/合法词表，`legacy_placeholder` 不得误报；加正/反 fixture。

### 13.3 非阻塞开放项

- UI 是否独立模块（现定模块13 内含 ui/）。
- 是否引入超图/CRDT 强合并（暂不）。
- 是否未来接入 ZK backend（暂不）。
- `evidenceCoverage` 红线策略：**实现前（W3 前）必须裁**（先 warn 后 block 或直接 block），不再是纯开放项。

---

## 十四、修订记录（append-only）

- **v1（2026-10-30）**：Homura-s-gun System 四锚首版。整合两轮诊断、价值意图、真相模型、声明契约、校验夹具、星座折叠、五视图、模块13、legacy 迁移、验收判据。**未实现、未跑 live、未宣称闭合。**
- **v2（2026-10-30）**：W1 P1 清障裁决落 spec——§4.1 声明字段 vs notary 派生字段；§5.2 必填集补 `asserted_at/status/supersedes/body_hash`；§5.2/§6 增加 legacy archived 口径与 L-04/L-08 归档豁免（显式谓词、活跃 claim 不放宽）；§13.2 登记 P1-5=A / legacy=B / P1-1 / P1-4。**W1 仍未闭合；未宣称 F37 闭合。**
- **v3（2026-11-01）**：UI 风格批准并冻结（`samples/frozen_new_standard_v2`）；legacy 86 文档化为 86 个独立锚点文档；新增 §15 H-14「真实 `.trae` 任务锚点整体映射」；F37 仍未闭合。

---

## 十五、H-14 · 真实 `.trae` 任务锚点整体映射（2026-11-01 人类新增）

### 15.1 目的

让进入实机工程的人类看到**真实的 Eureka 实践案例**，而不是只有 legacy 86 或合成样张，以判断锚点系统与 UI 是否符合意图。

### 15.2 映射单位与边界（先定死）

- **一级单位 = `.trae/specs/<task-slug>/` 的 task 锚点**。当前盘点 **48 个** spec task 目录。
- 每个 task 锚点映射其四锚（spec/topology/tasks/checklist）+ note/ledger 中可用的证据引用；不把 `.trae/documents/**` 的 **1,619 个 md** 全量逐文件硬塞为 claim。
- `documents` 只作为证据/引用，不自动成为 task anchor。
- 规则文件、skills、历史归档不进入 task anchor 集合；如需，另立 corpus，不与 H-14 混合。
- 现状盘点（2026-11-01）：48 spec dirs / 295 spec md / 23 note.md / 1,619 documents md / `.trae` 内现成 fenced `anchor` 块 = 0。

### 15.3 新标准映射

- 每个 task 生成一个独立锚点文档：头部声明 + 唯一 `anchor/v1` 块（单 claim），正文给人类读。
- `claim_type` 只取能由证据支撑的值：任务闭合声明用 `closure`；方法/工艺案例用 `craft`；证据目录用 `evidence`；无法判定的任务不得伪造 closure。
- `status` 只能来自现有四锚/current-note/AGENTS 的显式状态；没有显式依据写 `unknown`/`archived`，不得用“看起来完成了”推定。
- `authority` 只认文档中显式的人类批准或 GN-004 结论；没有则 `none`；不得把“任务已闭合”自动升为 human 权威。
- `family` 至少分：`state`（任务状态/闭合）、`craft`（方法/工艺）、`structural`（契约/架构）、`other`；族与 task 目录只作分类，不改变 claim 语义。
- 每个 task 锚点必须带：`task_slug`、`source_dir`、四锚 refs、`document_ref`、`relations`（part_of / evidence / supersedes 如存在）、`legacy_bucket` 不适用。

### 15.4 子任务

| 子任务 | 内容 | 产出 | 依赖 |
|---|---|---|---|
| H-14a | 48 task 盘点与状态/权威/证据映射 | `test_reports/f37/hsg/h14/inventory.json` + report | 无 |
| H-14b | 任务分类（state/craft/structural/other）与可映射性判定 | `classification.json` + 不可映射清单 | H-14a |
| H-14c | 生成 task 锚点文档（头部声明 + anchor/v1 单 claim） | `documents/<task>.md`（48 或按可映射性） | H-14b |
| H-14d | 独立校验 + 证据引用完整性 + 不伪造状态/权威 | `validation/**` | H-14c |
| H-14e | 真实实践 UI 快照 + 样张（基于 H-14 语料，不用 legacy 86 冒充） | `snapshot.json` + sample | H-14d |
| H-14f | 人类审阅：真实案例是否能判断系统/UI 是否符合意图 | 人类记录 | H-14e |

### 15.5 验收

- H-14a 覆盖 48/48 spec task；每 task 至少四锚存在性/缺失项显式列出。
- H-14c 每条 claim 的 `status/authority` 有文档依据；0 条“无依据 closure”；0 条伪 human/GN-004。
- 文档 1 claim、1 block、真实 body_hash；H-01/H-02 分批 0 violations。
- UI 快照只消费 H-14 真实 task 锚点；legacy 86 不冒充真实实践案例。
- 人类能从一个真实 task 锚点打开四锚/证据并说出“为什么可信/不可信”。

### 15.6 当前状态

**H-14a 盘点完成（2026-11-01）；H-14b/c/d/e/f 未启动。**

- 48/48 task 覆盖；四锚完整 16/48；缺 topology 32、checklist 6、tasks 5、spec 4（4 个空目录）。
- status_raw：已闭合（含条件）27 / 部分待签 3 / 终态处置 3 / 未闭合 10 / 预留未启动 1 / 空目录 4；`unknown=0`。
- authority_raw：human+gn004 22 / human 13 / gn004 8 / none 5。
- mapping_feasibility：closure 30 / evidence 13 / craft 0 / unmappable 5。
- 证据：`test_reports/f37/hsg/h14/a/**`。下一步 H-14b 分类与 H-14c 文档生成；不得先做 UI 再补数据。

---

## 十六、H-14 执行结果与 D4=A 口径（2026-11-02，append-only）

> 本节是 §十五 的执行结果登记与**口径澄清**；不推翻 §十五 的映射单位与边界，不宣称 H-14 / F37 闭合。

### 16.1 口径澄清（人类 D4=A，逐字）

> **「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**

- **终态处置视同 closure（R-1/R-2）**：当 task 的显式状态为「冷藏收纳 / 冻结 / 残余吸收」且**有显式人类批准**时，可作为 `claim_type=closure` 的依据；其 `asserted_status` 仍**逐字保留**原状态文本（不改成「已闭合」）。适用：`converge-s45-render-alignment`、`s3b-independent-review`。
- **authority 文件级依据（R-3）**：`authority.kind` 以**被引用文件**是否含对应权威标记为准；引文行号仅作**摘录坐标**，落在 GN-004 行不否定人类批准（同文件他行）。适用：`s1-activation`。
- **不变量**：44 篇 claim 的 `status` / `authority` / `claim_type` 数值与 closure 计数（30/13/1）**不变**；本口径不产生任何新的 supported/closure。

### 16.2 全局结果

| 项 | 结果 |
|---|---|
| 44 文档（30 closure + 13 evidence + 1 deferred） | 44/44，1 block / 1 claim / 逐文档 `body_hash` |
| H-01 / H-02（draft 夹具） | **0 violations**（as-of `2026-11-02T20:13:46+08:00`，140 次哈希重算） |
| coverage / 伪 SUPPORTED / 伪造 authority | 44/44（每 family ≥1）/ 0 / 0 |
| fold == replay | 口径 A（原始 asserted_status）与 B（显示归一化）**均成立**；44 叶、I6 违规 0 |
| 反事实红先证 | 伪 authority / 无依据 closure / legacy 冒充 / 计数篡改 / 正文变异 / 证据哈希变异 **全部判红**（绿侧原数据通过） |
| 真实快照 | `h14/e/snapshot.json`（source=`h14`）+ 样张 + 7 张 headless 截图；**legacy 86 未冒充** |

### 16.3 证据与入口

- 文档：`test_reports/f37/hsg/h14/documents/*.md`；复算：`h14/d/recheck_after_ruling.json`；CP：`h14/e/checkpoint/CP-F37-SYS.md`；人类审阅包：`h14/f/REVIEW_PACKAGE.md`。
- **边界**：H-01 仍为 draft；CH-HSG-2 未落 `public/`——「0 violations」仅对 draft 成立。H-14f 未审 → H-14 未闭合。

---

## 十七、f37 MDLT 补齐批（2026-11-04，append-only）

> 触发：人类 2026-11-03。证据 = `test_reports/f37/hsg/mdlt_20261103/README.md`。

- **H-13d live = 已闭合（机器面）**：真实产品回合（注入 1 条 → 核侧 user/assistant 落盘 + `read` 工具命中）后，HSG overlay 仍为 `archive 86 / 1 cluster / 87 nodes`、五视图 87/88/173/87/88；受保护面不变。
- **C-HSG-16 live**：真实注册（`.anchors` 92 = 86 legacy + 6 新；三桶 62/12/12；status 74/8/4）→ 四边界 push 在真实输入上各发生 1 次；非 OK 卡（真实锚点内容 + temp active 投影）meaning/action 齐全；零上下文 `general` 子代理输出「补齐 f37/b7::closure」。**S5 产品四边界自动触发 = 当前不可判定（产品未接线：0 个生产调用方）**。
- **不改判据语义**：C-HSG-16 的 A-C8-03 / B-C8-02 仍以「四边界发生 + 零上下文可行动」为准；生产自动接线作为独立缺口登记，不由本批代签。
- **as-of 漂移**：H-13c producer 期望 86、当前 92 → `load_inputs()` fail-closed；H-05 baseline/draft 哈希另有漂移。分发前须按 as-of 复跑。
- **仍未闭合**：S5 产品接线（机器缺口）、H-14f、C-HSG-6、C-HSG-12、F37 最终闭合。

---

## 十八、S5 产品自动接线：模块0 四边界（2026-11-04，append-only）

> 触发：人类 2026-11-03/04 授权「f37 S5 模块0 + cherry 均接线」；cherry 逐文件核对 `AGENTS.md §4.2.1`。本批只写模块0，**未写 cherry**。
> 证据入口：`test_reports/f37/hsg/s5_wiring/`；变更档：`.trae/documents/20261104_模块0_HSG四边界信号接线.md`。

- **实现**：`modules/模块0_核适配层/u0_hsg_signal.py` + `u0_http_bridge.py` 五处接线（create_session / send_prompt / governance_submit / governance consumer loop / 两个只读端点）。
- **四边界近似**：`session_start` = create + `session.created`；`session_resume` = 进程内首次向非本进程创建会话发 prompt；`pre_closure` = `GN-004` 或 `anchor.handover_status=已闭合`；`pre_high_risk` = `contract` 或破坏性 tool 权限询问。精确表见 `s5_wiring/trigger_definition.md`。
- **不改写 f37 语义**：卡片仍由模块13 `signal_api.push` 生成；模块0 不重算 fold/meaning/action，不写 `.anchors`/`public/`。
- **机器证据**：12 项 pytest 全绿；6/6 RED 真抛 + 6/6 GREEN；器械自检 `instrument_ok=true`；真实桥 + mock 核 `session_start` 进入 `/api/hsg/signal/log`；生产调用方扫描仅 `u0_hsg_signal.py`（count=1）。
- **三值**：C-HSG-16 S5 **模块0 面 = 已接线（机器面）**；agent 可见的 `pre_high_risk` 权限事件注入为「下一轮 prompt」近似，非实时；cherry 未写。**F37 仍未最终闭合**。
- **cherry 缺口（闸门包）**：E 组 `HsgEntry.tsx`/`hsgHost.ts`/`AgentContent.tsx` 只读避让；A 组 alias/`AgentNavbar.tsx` 集成叶单写；`src/renderer/src/assets/**` 未列名。UI live loader / 冻结样张落地仍需授权，不在本批。
- **共享桥未重启**：按人类约束不重启 4096/8770；当前共享桥进程仍跑旧码，新接线在下次受控重启后生效。机器证据来自私有桥 + mock 核，不等于共享桥已加载。
- **GN-004 独立审查未跑**（非 [V] 节点；交付前如要求另行拉起）。

---

## 十九、HSG 四边界 live + H-13d v2（2026-11-04，append-only）

> 共享桥 8770 已于 16:26 受控重启为 PID 23416（新码，kernelChannel up）；本叶 offset 37 真实 dev live，不重启共享面、不写 cherry/public/.anchors。
> 证据：`test_reports/f37/hsg/live_20261104/`（SUMMARY.md / hsg_live_v2.json / redfirst_selfcheck.json / ui_check.json / cleanup.json）；变更档：`.trae/documents/20261104_模块0_HSG四边界live验证.md`。

- **四边界 live = 已闭合（机器面）**：真实 dev 产品回合下 `session_start`（真实建会话）/ `session_resume`（既有真实会话首轮 prompt）/ `pre_closure`（GN-004）/ `pre_high_risk`（contract）各 ≥1 次进入 `/api/hsg/signal/log`；`/latest` 卡 meaning/action 齐全；会话 id 均可在核库反查。
- **H-13d v2 = 已闭合（机器面）**：注入 1 → 核 user nonce + assistant + `read probe_input.txt`；archive 86 / 五视图 87/88/173/87/88；本回合受保护面 digest 不变；耗时 13.54s。
- **接线顺序证据**：`pre_closure`/`pre_high_risk` 用最小测试信封，observer 校验前记录，governance 随后 `ok=false` 拒绝（无账本/锚点副作用）。
- **诚实边界**：真实活跃 `anchor/v1`=0，四卡为 OK/nominal 空态；权限 `permission.asked` 路径未自然触发（权限配置默认放行）。
- **星座 UI = 部分**（基础已挂载；冻结风格/live/真实语料未产品化；未写 cherry）。
- **三值**：C-HSG-16 S5 = 已闭合（模块0 机器面，cherry 未写）；F37 仍未最终闭合（H-14f / C-HSG-6 / C-HSG-12 / 人类签收）。

---

## 二十、2026-11-08 W3-H 裁决口径收口（F37-2..F37-8；append-only）

> **性质**：S5 全量裁决对齐批 `W3-H`（f37/F40 文档/口径批）对 f37 侧的**口径定形**。**不宣称任何闭合、不代签人类裁决、不执行封存/live**。逐项细节与证据入口见 `ledger/w3h_f37f40_brief.md`。
> **输入**：`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_04_alignment}.md` + `human_review/DECISION_SHEET.md`（只读）。

### 20.1 F37-2 · 86 id 集（批准口径）

- **86 = `62 legacy_placeholder + 12 legacy_unbacked + 12 legacy_open`**；与 `status 74 当前不可判定 / 8 未闭合 / 4 已闭合` 相容。
- **8 非 legacy 显式排除**（裁决时点 `94 − 86 = 8`），按 `h05/legacy_classification.json.rows[].file` 锁定；as-of 绑定（2026-10-30 或复跑日）。
- **2026-11-08 实测漂移（只读）**：`.anchors` = **99 JSON**（86 legacy + **13** 非 legacy），相对 94 **+5**（新增非 legacy：`F13_B4_case20-a-5663480`、`F13_B4_case22-2398621-1/2`、`F13_B4_case22-6035493-1/2`，mtime 2026-11-07）；**不进封存范围**，窗口前须重绑 as-of。
- **状态**：分类证据具备；**C-HSG-6 人类复核未发生** → 不闭合。

### 20.2 F37-3 · T3 重跑（B；排 W7-1，不伪跑）

- **B = 重跑 T3**；旧 T3（G-HSG-2，2026-10-30，`ses_e734bc5eeffe0V0OkBTnhh4Dk1`）**未覆盖后续证据**（C-HSG-16 live / S5 模块0 接线 / CH-HSG-1/2）。
- **验收绑定**：新 T3（P0/P1/P2）+ 覆盖后续证据 + **真实封存窗口后 H2 人类签收**；不得用旧 T3 代新证据。
- **判定**：T3 本体为 GN-004 静态审查（不需 dev/live），但全量验收绑定 **F37-4 真实窗口 + H2 人类面** ⇒ 本静态叶不可诚实闭合。
- **处置**：**排 W7-1**；本叶**不跑 T3、不伪造审查、不代签 H2**。前置见 `tasks.md §二十二` / `topology.md §十九`。

### 20.3 F37-4 · 封存/回滚窗口（授权；只提案，不真删）

- 授权范围：窗口内对 **legacy 86** 做 `tombstone + 只读 ACL`；**不删 / 不移 / 不覆盖 / 不改字节**。
- 前置：C-HSG-6 人类复核 + 窗口 token `HW-YYYYMMDD-XXXXXX` + U1 单写 + 基线快照一致 + 资源门。
- 回滚：H-12 dry-run 已证字节级恢复（86/86 equal）；generation-2 reopen 故意不通过 H-01（258 violations），真实重入须补证据 + human/gn004 权威。
- **本批只提案，未执行**；未对 `.anchors` 做任何写/删/移。

### 20.4 F37-5 · 根级扁平 contract（接受）

- 接受根级扁平 `public/schema/governance_event_log.schema.json` **1.0.0** 与目录 `governance_event_log/` **1.1.0** 并存登记；**删除需单独 public 授权**（本卷不裁、本叶不做）。

### 20.5 F37-6 · 94 / 86 双列（硬口径）

- **94 = 裁决基线**（F37 决议时点 `.anchors` JSON 总数 = 86 legacy + 8 非 legacy）。
- **实测漂移（2026-11-08 只读）**：当前 `.anchors` = **99 JSON**（86 legacy + 13 非 legacy，+5 漂移）；**94 / 99 均非封存对象**；窗口前须重绑 as-of。
- **86 = 封存对象**（F37-2 已批 legacy id 集）。
- **封存执行对象 = 86**；**不得把 94（或 99）写成封存数**；两口径必须并列。若要把封存对象改为 94/99 → 条件升 R（归档范围不可逆），本叶不触发。

### 20.6 F37-7 · 活跃集窗口 + 活性样例（设计，未执行）

- 目标：造**真实活跃** `anchor/v1` 窗口（非四卡空态），作为活性样例跑一轮系统可靠性检验；**真跑才算证据**，不得用空态/dry-run 替代。
- 写权：`.anchors/**` 归 **Homura**；f37 提供场景/判据。
- 判据（机判）：活跃数 >0 / `anchor_validate` / readback·fold==replay / UI 五视图 / 受保护面无漂移 / 精确清理；每判据须红先证。
- **本批只设计，未造窗、未跑样例**；执行排 W7-1。详见 `topology.md §十九`。

### 20.7 F37-8 · note 确认（已落盘）

- `note.md` 已存在（**本叶追加 §七 前** 10350 B，2026-11-07 10:48；追加后 mtime 2026-11-08）；**补建者 = 2026-11-07 S-E1 静态记账叶**（note 头部原文）；含三段交接 + 五字段；不以 current-note 替代。
- S-B1 包旧描述「note 缺失」按「已过时」处理（以磁盘为准）。

### 20.8 不宣称

本节的「接受 / 授权 / 提案 / 排期」**均不等于闭合**；H-14f / C-HSG-6 / C-HSG-12 / F37 最终签收仍**未发生**。**未跑 live / 未写 `.anchors` / 未改 `public/` / 未写 current-note。**

---

## 二十三、2026-11-19 B1 真相发布与 v2（append-only）

> **本条覆盖旧状态（仅追加）**：§20.8 的「未改 `public/`」只描述 2026-11-08 W3-H 批；2026-11-19 `full_authorization` / `migration_v2` 批已由 Geass 落 public v2 契约并发布 44 篇 v2 header。**H-14f 仍未签、F37 仍未闭合。**
> 角色：lelouch/Zero 支线下的锚点同步 scribe（叶）。本批只写 `.trae/specs/f37-homura-s-gun/**`；未写产品码 / H-14 源 / 契约 / `public/` / `.anchors/**` / `current-note.md`。
> 证据根：`test_reports/f37/hsg/migration_v2/b1/B1_PUBLISH_REPORT.md`（§1/§3/§7/§8/§11）、`test_reports/f37/hsg/migration_v2/b0/B0_REPORT.md`、`test_reports/f37/hsg/full_authorization/{contract_v2,geass_landing,prompt_v2,w1,v2_chain}/`。

### 23.1 v2 上游（登记，非本节执行）

- **契约（Geass 落盘）**：`public/schema/anchor/anchor_header_v2.schema.json` 1.0.0（`a9d2c8e0…`）、`anchor_relations.schema.json` 1.0.0（`a6e73899…`）、`change_record.schema.json` 1.0.0→1.1.0（`source` 新增 `prokaryon_tool`，`5fe0c593…`）；v1 header 字节零改（`70303af2…`）；landed oracle green 60/60 + red-first 60/60（F40 run `20261119T035752Z_29084`）。
- **Homura prompt v2**：三份同文 6,328 B / 89 行 / SHA-256 `bc52c625…6141`（`.opencode/agents/Homura/prompt.md`、`.eureka/agents/Homura/prompt.md`、`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`）；**运行时已确认 v2**（post-restart：Homura 本体报告九节结构；文件 hash 与运行期装载一致）；live/model 联动未证。
- **W1（Prokaryon/HSG 生产接线）**：D2 配对、pending、index、segment、leaf provider、CUI closure provider、身份/501 已接线并有组内测试（F40 绿+红先证）；生产默认 `prokaryon_tool` 开（env 可回退）；**桥已受控重启 → 运行期已加载**（PID 29264；`kernel_backend={backend:prokaryon, base_url:127.0.0.1:23336, source:explicit, strict:true, state:up}`；`/api/hsg/snapshot` 200〔empty but wired〕、`/pending` 200、`/injection/segment` 503〔无 index，非空段〕；`anchorD2.prokaryon_tool.enabled=true`、`hsg.leaf_provider=wired`）；**live/model 三方对账未跑**。

### 23.2 B1 发布事实（44/44）

| 验收项 | 结果 |
|---|---|
| 发布数 | **44/44** 到 `test_reports/f37/hsg/h14/documents/`（header-only，正文不改） |
| `asserted_at` | 44/44 统一 `2026-11-01T19:20:00+08:00`（首代；不再用 2026-11-16 重折时间） |
| `asserted_status` | 44/44 恢复 H-14a 原文（不按词表改写） |
| `generation` / `supersedes` | 44/44 `generation=1` / `supersedes=null` |
| `status` | 2 篇纠正：`f37-homura-s-gun` open→declared；`popper-sword` partial→declared |
| `relations` | 仅 `s3a-power-control` 3 条 `depends_on`（`h14.task.s1-activation` / `s2-b-delegation` / `s2-continuity`）；其余 43 篇显式空（不推断） |
| `valid_until` | 依赖值实际变化 3 篇（`f27` / `f31` / `f37-homura-s-gun`）；f31 owner 未确认已显式登记 |
| 正文 / 指纹 | `body_bytes` / `body_hash` / 源 SHA **44/44 不变**（整文件 SHA 因 header 变化，属预期） |
| validator | `anchor_validate`：files=44 / claims=44 / **violations=0** / hash_recomputations=184 |
| 独立复核 | **PASS，diff=0**（`ses_e0d13aa88ffeJI6B0jG820DjDj`，stdlib-only 脚本不复用生产链路） |
| snapshot counts | closed **30** / declared **13** / unverified **1**；settled 30 / open 13 / unknown 1 / conflict 0 |

### 23.3 root / oracle / selfcheck

- root：`sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8` → **`sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba`**。
- `state.V` = **`unknown` 44**：asserted_status 恢复原文后长句不命中 valid/suspect 词表，这是**原文结果**，不是回归；如需 V 有语义，须另批状态词表/断言规范化，本批不得偷偷回写。
- 独立重算 → `state44` 采用独立结果（preimage `sha256:00a5ce6f…` → after `sha256:5daccfa5…`）。
- oracle 提案 → 独立复核 **APPROVE** → **显式 pin** 到 `3af74ba9…`（pin 记录 `sha256:d1992ce4…57ad`）；旧 pin 保留 immutable preimage。
- `real_snapshot.py --selfcheck`：**PASS**（oracle match / `audit_crosscheck diff=[]` / red-first 9/9 / green）。
- 视图：constellation 46/44 → **46/47**（+3 条 v2 declared relations）；其余视图不变。

### 23.4 未闭合 / 不宣称

1. **H-14f 人类签收未发生** → 不宣称 H-14 / H-14f / F37 闭合；「发布」≠「H-14 闭合」。
2. **B2（`.trae/specs` 迁移）/ B3（legacy 迁移）/ 生产 UI 数据源：未迁、未接**。
3. `probe_v3` FAIL 10/463：全部为发布前旧预期（relation 0→3、status open→declared、文案 stale）→ **D-T5 待重基线，非产品红**。
4. f31 owner 未确认；43 篇 relations 为空属显式口径，不作 curation 推断。
5. 回滚面：`b1/rollback/20261119_pre_publish/`（44 篇完整字节 + `MANIFEST.json` + `real_snapshot.json`/`oracle_frozen.json`/`state44.json` preimage）；回滚不触 `public/` / prompt / Cherry / `.eureka/` / `.anchors/`。本批**未触发回滚**。

## 补正（2026-11-19 post-restart）

> 本 scribe 仅修正陈旧的 W1/prompt 运行期句；B1 已发布事实（44/44、root `3af74ba9…`、counts 30/13/1、`V=unknown` 44、violations=0）未改。
> 旧→新：W1 `UNDECIDABLE(not_loaded)` → **运行期已加载**（桥 PID 29264；`kernel_backend={backend:prokaryon, base_url:127.0.0.1:23336, source:explicit, strict:true, state:up}`；`/api/hsg/snapshot` 200〔empty but wired〕、`/pending` 200、`/injection/segment` 503〔无 index，非空段〕；`anchorD2.prokaryon_tool.enabled=true`、`hsg.leaf_provider=wired`）；prompt 运行期「未验证」 → **v2 已确认**（Homura 本体报告九节结构；三份同文 6,328B/89 行 / hash `bc52c625…6141`）。
> 未改历史段：§十八 `s5_wiring`（2026-11-04 共享核 4096 / 桥 8770 未重启）等旧批次原文保留。
> 残余：W1 live/model 三方对账未跑；H-14f / B2 / B3 / 生产 UI / `probe_v3` 重基线 / f31 owner / `v2_chain` 待裁。
