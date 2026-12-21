# L4 叶报告：权责／契约／消费面——为什么这些缺陷能长期共存

> 组：Homura-s-gun System 架构诊断组 · 叶 L4
> 性质：**只读诊断**（未改产品代码／未跑 live／未写 `.anchors/` 与共享 `b7/`／未重启进程）
> 结论状态：**未闭合**（本报告不宣称闭合，不充当 GN-004 结论）
> 时间：2026-10-30

---

## 0. 摘要（判定先行）

| # | 判定 | 标签 |
|---|---|---|
| A | 锚点写入的「三值／七字段／三段交接／事件流支撑」在**生产路径上是形式合规、语义空转**：B5 校验失败**只落账不阻断**（`_write_checkpoint_anchor`），16 字段由代码**占位推导**生成，`closure_criteria.file_exists` 指向锚点自身（自证循环） | 产品缺陷 + 数据债 |
| B | 「写入权唯一归属 Homura」在**代码层不成立**：`_write_checkpoint_anchor` 由 U0 桥进程**确定性直写** `.anchors/*.json`，Homura 只是可选路径（`homura_mode == "direct"` 时根本不拉起 Homura） | 产品缺陷（权责空位） |
| C | 分级闸门 T0/T1/T2 的 **T2 判定靠 ref 字符串子串关键词**（`agents.md/public//整体闭合/阶段级/支线级/mvp`），改名即降级；无 schema 承载 tier | 设计缺失（可绕过） |
| D | 三条治理断言在 schema 里**没有落点**：锚点本体（`{id,status,evidence_ref,handover_sections,updated_at}`）无 public schema；tier／写入方向（align/diverge）／支撑事件 id 均无字段 | 契约缺口 |
| E | B7 的「支撑」语义锚在**自由文本子串 `【锚点域】`** 上，且该标记在**全部生产代码中零产出**（仅 `b7_readmodel.py` 定义 + 测试构造）→ 生产 `supportedCount` 结构性恒 0、reconcile 一律走 human_intervention 分支 | 产品缺陷（第二证据源失效风险） |
| F | 消费面把 `closure_status` 当**装饰字段**：cherry 主进程对 **deny** 事件写 `closure_status:'已闭合'`（`EurekaAgentService.ts:2271`），违反三值语义 | 产品缺陷（语义污染） |
| G | 13 条件 / rules-5 的「可验证证据链」「三段交接」「闭合校验清单」在锚点文件这一载体上**未被强制执行**（无强制写入校验器；只有 prompt 自律 + 事后只读校验） | 设计缺失 |
| H | 必须有 human gate 的四类：状态语义扩展（新增枚举）、支撑语义改变、权责转移、`.anchors` 生命周期/删除语义 —— 理由见 §6 | — |

---

## 1. Homura 提示词原文要求 vs 代码执行

### 1.1 原文要求（`modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`）

- **唯一写者**：L8-10「你是系统的**状态管理者**：唯一被授权写入锚点目录（`.anchors/`）状态的治理代理」；L22-24「状态变迁写入权唯一归属你，换任何其他代理去改锚点文件都会被资源边界声明层拦截（deny）」。
- **事件流支撑（写前判定）**：L15-16「每一次写入都必须有事件流支撑（写入前判定），必须可追溯……状态标注必须诚实（三值闭合，禁止降级为二值）」；L88-91 分级闸门（T0/T1/T2 + 解离 deny + `escalate` 不得写入）。
- **三值**：L111-113「写入的闭合状态只能取三值之一：`已闭合` / `未闭合` / `当前不可判定`……禁止降级为二值」。
- **七字段**：L114-115「做到哪里 / 为什么 / 已闭合 / 未闭合 / 当前不可判定 / 下一步 / 失败回退点」。
- **三段交接 16 字段**：L116-130「写入必须按冻结的锚点 schema（contract_version=2.0.0）完整填写，**任何字段缺失即交接不完整（B5 校验拦下），禁止写入**」；L129-130「字段缺失……拒绝写入 + 输出需补项清单，**不得以部分字段放行**」。
- **留痕**：L134-135「状态写入后，对应治理事件经 U2 落账链路进入事件流，保持锚点文件与事件流可三方对账（B7）」。

### 1.2 代码实际（执行了没有？在哪一层可绕过？）

| 要求 | 落地位置 | 实际行为 | 判定 |
|---|---|---|---|
| 写前判定调用 | `modules/模块0_核适配层/u0_governance_consumer.py:647-676` | 调 `produce_write_before_decision`；仅 `exit=="allow"` 才写；异常时对「已闭合」保守拒绝（L651-660） | ✅ 有（但见 §3-C 可绕过） |
| B5 16 字段强制 | 同上 `:682-687` | `validate_handover_sections(handover)` 结果 **`if not valid: log_handover_incomplete(...)` → 仍然继续写**（L686-699 无 return） | ❌ **只告警不阻断**，与 L116-130「禁止写入」直接冲突 |
| 16 字段内容真实 | `modules/模块2_状态投影引擎/u2_state_projection.py:265-311` | `_build_handover` 用**占位串**填满 16 字段以「保证 B5 校验通过」（docstring L268-270 自述）；`content_fingerprint = md5(rationale\|decision)`（L283-285）；`closed_items=["{ref} 已投影"]`、`excluded_alternatives=["…无记录排除方案（B1 推导占位）"]` | ❌ **形式合规、语义空转**（数据债） |
| 闭合判据实体验证力 | `u2_state_projection.py:304-308` | `closure_criteria.file_exists=[f".anchors/{ref}.json"]` —— **判据就是锚点自己**；`tests_passed=[]`、`review_records=[]` 恒空 | ❌ 自证循环，无独立可核验性（违反 rules-0 §四-2「可验证证据链」） |
| 唯一写者 | `u0_governance_consumer.py:990-993` | `if _STATE["homura_mode"] == "direct": _write_checkpoint_anchor(gov_event); return` —— **U0 代码直接写**，不经 Homura，只受路径级 deny 约束 | ❌ 权责空位：真正的「状态写入」是确定性代码，Homura 是可选外壳 |

**是否存在强制的写入校验器？** 否。存在两个校验器，但都不是写入前的强制闸门：

1. `validate_handover_sections`（`u2_closure_validation.py:238-307`）——**纯格式校验**：required + 非空 + 类型 + 三值枚举 + 可选 `strict_schema`（默认 `False`，L240）。它不校验内容真实性、不校验支撑事件、不校验 ref 是否符合 tier。
2. 事后校验 `_validate_execution_effect`（`u0_governance_consumer.py:1021-1050`）——只对 **submission 路径**生效（`strict_schema=True` 校验 handover），且是「写完再比对 MD5 + 读回」，属**事后取证**，不阻止错误锚点落盘；direct 路径完全不经过它。

**可绕过的层级（自上而下）**：
- 层 1（最彻底）：`homura_mode == "direct"` 走代码直写，Homura 提示词整体不参与；
- 层 2：非 direct 时，`_homura_write_prompt`（`u0_governance_consumer.py:703-727`）把**预构造好的 payload JSON 原样交给 Homura 写**——Homura 无输入决策权（prompt 已固定 `closure_status`，L721 甚至写明「不得自改」），其「自律判定」被空转；
- 层 3：即便 Homura 自由写入，B5 失败只落账不阻断（§1.2 表第 2 行）；
- 层 4：非 Homura 主体写 `.anchors/**` 被 `a3_declaration.py:94-95` deny（`*` 兜底 deny），这是**唯一真实生效的物理闸门**——即：防越权靠路径 deny，不靠写入校验。

---

## 2. 权责边界：谁写 `.anchors` / 谁写 readmodel / 谁读 / 谁裁决

| 主体 | 可写面（契约/配置） | 实际写入行为 | 证据 |
|---|---|---|---|
| **Homura** | `.anchors/**` allow；`public/**`/`modules/**` 只读；AGENTS.md 类生成/稽核（根级写权仍人类） | 名义唯一写者；实际仅在被 U0 `_spawn_homura` 拉起时写**给定 payload** | `a3_declaration.py:94`；`Homura_prompt.md:22-24,69-78`；`u0_governance_consumer.py:846-993` |
| **U0 核适配层（代码）** | `.anchors/**` **deny**（作为 agent 身份 eureka/general/explore）；但作为**进程**用 open() 直写 | **实际写 `.anchors/*.json` 的主体**（`_write_checkpoint_anchor`） | `u0_governance_consumer.py:632-700`；`madoka_compiler.py:97-100` |
| **Geass** | `public/**` allow；`.anchors/**` deny；不写 modules | 只写契约，**不产锚点**；契约变更不经锚点记录 | `Geass_prompt.md:17-24`；`a3_declaration.py:93-95` |
| **GN-004** | `sandbox/**` 写；`public/**`/`.anchors/**` 写+run+delete 全 deny | 只出结论（`archived` 于会话），**不写锚点、不写状态**；结论是否落 U1 由拉起方负责 | `GN-004_config.json:12-77` |
| **U1 账本** | append-only；写入前须契约校验（`U1_governance_ledger.pyi:34-40`） | 唯一事件流真相源；**不校验 anchor 专属语义**（schema 无 tier/anchor_ref） | `public/schema/governance_event_log.schema.json:9-56` |
| **U2 投影** | 只读不干预（`U2_state_projection.pyi:3`） | 写**readmodel 内存视图**（`_checkpoints`）与写前判定；不写文件 | `u2_state_projection.py:239-262`；`u2_upgrade_reconcile.py:1288` |
| **U3 闸门** | 唯一执行干预口（reply 通道） | 只做 permission 裁决；不写锚点/状态 | `a3_declaration.py`；`u3_control_plane_gate.py:269` |
| **U6 网关** | 只投递信号 + 落 U1 | `governance_status` 载荷是**自由字符串** `{status, detail}`，无锚点枚举约束 | `U6_human_signal_gateway.pyi:88` |
| **B7 worker（模块0）** | 唯一写 **readmodel（sqlite）**；明确声明不写 `.anchors`/U1/public | `b7_readmodel.py` 扫描 `.anchors/*.json` → reconcile 表 | `b7_worker.py:7,401-470`；`b7_readmodel.py:815-905` |
| **cherry 主进程（表现层）** | 直写 U1 `events.jsonl`（`appendGovernanceEvent`） | **在核之外另写一条 U1 通道**（permission_裁决） | `EurekaAgentService.ts:2255-2283` |

### 越权 / 空位清单

1. **越权（实质）**：U0 桥进程以 `open()` 直写 `.anchors`，绕开 Homura 的「唯一写者」声明与 A3 的 agent 面 deny。A3 只约束**核内 agent 工具调用**，对桥进程文件 IO 无效——「声明层 deny」在此路径上是**语义空转**。
2. **空位（裁决）**：「谁裁决锚点是否可写」被拆成两处且口径不同——U2 `produce_write_before_decision`（读 U1 账本事实）与 Homura prompt 的分级判据（L88-110，prompt 自律）。当 U2 接口不可用时，prompt 声明「按同一分级判据自行判定」（L89-91）——**同一规则两套执行者，无一致性机械保障**。
3. **空位（归属）**：`.anchors` 的**删除/覆盖/生命周期**只有路径 deny（`a3_declaration.py:139-146` 给 Homura delete allow），**没有 schema、没有 resolution 概念、没有 tombstone**。删除即物理消失，B7 无法区分「从未有过」与「被删」。
4. **双写通道**：cherry 主进程与 Python U1 各自 append `events.jsonl`，字段口径由两套代码手工对齐（`EurekaAgentService.ts:2251` 注释自述「8 必含字段对齐」），无契约测试钉死。
5. **GN-004 结论→U1 的写入责任空位**：`GN-004_config.json` 只给 sandbox 写权，无 U1 写权；`审查_结论` 事件实际由谁 append、在何处，本叶未见生产落点（`u2_upgrade_reconcile.py:1320-1322` 仍写「GN-004 未立起……S3b 接入后自动纳入」）。**该条为「当前不可判定」**（未取证到生产生产者）。

---

## 3. 契约缺口

### 3.1 `public/schema/` 目录实况（glob 全量，20 文件）

```
subagent/{subagent_tree,subagent_state,subagent_spec,subagent_signal,subagent_cluster_actions}.schema.json
stage_seam_contract.schema.json            # 唯一承载锚点 16 字段的载体（definitions.handover_sections）
sanguo_demo.schema.json / sandbox_cosmology_test.schema.json / governance_selftest.schema.json
kernel/kernel_sidecar.schema.json
ide_panel/{types,ipc,host_protocol,frames}.schema.json
blackbox/{snapshot,probes,probes.registry,ipc,frames}.schema.json
governance_event_log.schema.json
```

**缺失（比对任务要求）**：

| 应有 | 现状 | 最接近的现有 schema | 判定 |
|---|---|---|---|
| **Anchor 本体 schema**（`.anchors/*.json` 顶层结构） | **不存在**。物理落盘形状 `{id,status,evidence_ref,handover_sections,updated_at}`（`u0_governance_consumer.py:688-694`）无任何 schema 约束；`status` 与 `handover_sections.handover_status` **双份存储、可漂移** | `stage_seam_contract.schema.json#/definitions/handover_sections`（**只覆盖内层**，L139-272） | 契约缺口 |
| **证据事件 schema**（锚点支撑事件的专属形状） | 不存在；复用 `governance_event_log` | `governance_event_log.schema.json`（8 字段，通用） | 设计缺失 |
| **scope schema**（锚点作用域：支线/阶段/任务级、层级归属） | 不存在；作用域仅体现为 ref 字符串子串（`u2_upgrade_reconcile.py:1158-1167`） | 无 | 设计缺失 |
| **生命周期 / resolution schema**（建立→刷新→解离→归档/撤销；resolution 原因） | 不存在；解离只是 deny 一个写操作（`u2_upgrade_reconcile.py:1389-1391`），无事件类型、无 record | 无（`governance_event_log` 五类事件枚举 L22 无「锚点_解离/锚点_归档」） | 契约缺口 |

### 3.2 与锚点相关的字段缺失（file:line）

- `public/schema/governance_event_log.schema.json:20-56`：`event_type` 仅 5 类（L22），无锚点域的 `锚点_写入/锚点_解离/锚点_归档`；`checkpoint_ref` 为**自由字符串**（L25-28）无格式/作用域约束；**无 `tier`、无 `anchor_ref` 指纹、无 `submission_id`、无 `parent_checkpoint`**。`source` 四值（L37-41）中「系统自动」可写 `已闭合`（L42-46）——三值语义与「事实来源」未分离。
- `public/schema/stage_seam_contract.schema.json:139-159`：`handover_sections` 必填 16 字段齐备，但 **`closure_criteria` 只约束「三子字段存在」**（L237-259），不约束其**可核验性**（空数组合法 → `tests_passed: []`、`review_records: []` 通过校验）。`content_fingerprint` 描述要求 MD5（L184-187），但不约束「指纹必须覆盖真实产出物」——生产实现指纹算的是 `md5(rationale|decision)`（`u2_state_projection.py:283-285`），**契约文字与实现语义不符**。
- `public/schema/stage_seam_contract.schema.json:41-75`：`cross_section_query_result` 每项仅 `{id,status,evidence_ref,handover_sections}`，**无 tier、无 scope、无 resolution、无 consistency**。B7 的 `consistent=anchor_status==projected_status`（`b7_readmodel.py:1020`）在缝接契约里**没有字段**。
- `public/interface_stub/U1_governance_ledger.pyi:9-19`：`GovernanceEvent` 与 schema 逐字段镜像（8 字段），同样无锚点域字段；`append` 声明「写入前须通过数据契约校验」（L34-40）——校验的是 8 字段通用 schema，**无法拦锚点语义缺陷**。
- `public/interface_stub/U2_state_projection.pyi:64-89`：接口面只有 `register_projector / query_current_cross_section / rebuild_history`。而生产写入路径实际依赖 `produce_write_before_decision`（`u0_governance_consumer.py:647`）、`validate_handover_sections`（`:682`）、`log_handover_incomplete`（`:686`）、`StateProjectionProjector._build_handover`（`:681`）——**全部不在冻结存根内**，属「实现先行、契约滞后」（`public/` 只读真相源被旁路）。

---

## 4. AC 13 条件 / rules-5 对照：违反与未落地

| 条文 | 要求 | 现状证据 | 判定 |
|---|---|---|---|
| rules-0 §四-2「可验证证据链」（`rules-0.md:58-60`） | 「不能只有执行者的『已完成』自述；每个 Task 闭合时必须有对应实体产物……不凭状态变更声称闭合」 | 锚点 `evidence_ref` = 触发事件的 id（`u0_governance_consumer.py:691`）；`closure_criteria.file_exists` 指向锚点自身（`u2_state_projection.py:305`）；`tests_passed/review_records` 恒空 | **违反**（自证链） |
| rules-0 §四-3「锚点文档三段交接」（`rules-0.md:62`） | 过程 / 状态 / 结果三段显式 | 结构齐备但内容为事件字段 + 占位（`u2_state_projection.py:286-311`） | **形式落地、实质未落地** |
| rules-0 §一-1「锚点文件双向同步」（`rules-0.md:12`） | 执行前必读、执行后必写（含 current-note） | `.anchors` 由 U0 直写；`current-note.md` 的更新无任何机械校验，仅规则自律 | 未落地（无闸门） |
| rules-5 §二 三段交接 + 三值（`rules-5.md:29-42`） | (2) 交接状态须三值，不得二值 | 双份 status 存储；TS 侧对 deny 写 `已闭合`（`EurekaAgentService.ts:2271`） | **违反**（语义污染） |
| rules-5 §2.4「连续 2 检查点不可判定 → 升级」（`rules-5.md:42-58`） | 双检查点后必须向人类报告 | Homura prompt L154-155 声明「触发升级信号（B8）」，代码侧 B8 判定存在（`u2_upgrade_reconcile.py` b8 段）但**本叶未取证到「计数落盘 + 触发 question」的完整链路** | **当前不可判定** |
| rules-5 §4.3 锚点闭合校验清单（`rules-5.md:118-127`） | 交付前逐项确认（三件套信号、note 终态、documents 结果、三段交接、未闭合项） | 无任何脚本/闸门执行该清单；`.anchors` 不在清单覆盖范围（清单针对 spec/note/documents） | 未落地（清单存在但无执行者） |
| rules-5 §一 七类锚点（`rules-5.md:9-20`） | 七类锚点各有其位 | `.anchors/*.json` 属「状态锚点」物理载体，但**不在七类清单内**（清单为 README/report/AGENTS/spec/note/documents/三层契约）——`public/schema` 无其本体 schema，形成「有文件、无类别、无契约」的第四类灰区 | **设计缺失** |
| rules-0 §四-5 `[V]` 双重闸门 | 价值节点须 GN-004 + 人类裁决 | 锚点写入的 T2 要求「人类裁决」支撑（`u2_upgrade_reconcile.py:1373-1382`），但支撑来自**账本历史事件**，非当次 `[V]` 流程；且 T2 命中靠字符串 | 部分落地 / 可绕过 |

---

## 5. 消费面：各消费什么字段 / 语义变更会破什么

| 消费面 | 消费字段（file:line） | 语义变更爆炸半径 |
|---|---|---|
| **`.anchors` 直读（B7 读侧）** | `b7_readmodel.py:815-905` `scan_anchors()` → `{ref: status}`；`get_anchor()` L919-925；`anchor_hash` L952 | 新增第 4 状态值 → `mask_for_status`（L238-243）三状态位布局（`source_index*3+status_index`）**位宽假设失效**，support_mask 全表语义错位 |
| **B7 reconcile / consistent** | `b7_readmodel.py:970-1050`（`consistent=anchor_status==projected_status`，L1020；`human_intervention = not consistent and not has_governance_record`，L1022） | 改 `consistent` 语义 ⇒ UI 门控/对账结论全部改判；新增 `quarantine` 若不算「三值之一」⇒ `CLOSURE_STATUSES` 校验抛错（`u2_upgrade_reconcile.py:458-461`） |
| **healthz / b7 status** | `b7_protocol.py:126,664`（`supportedCount`）；必填校验 L712-713 | `supportedCount` 恒 0（§0-E）已是隐性缺陷；若改成「计数含 quarantine」则消费方（面板/看板）无版本协商 |
| **U2 投影断面** | `u2_state_projection.py:318-320` `current_cross_section`；`u2_annotation_span.py:9,294-301,362-372`（basis_key 含 `anchor_status`） | `basis_key` 是 **span 幂等键**（`b7:`+sha256(ref,anchor_status,mask…)）——状态枚举一变，历史 span 全部失配、memo 全废 |
| **U3 / A3 边界** | `a3_declaration.py:93-146`；`madoka_compiler.py:93-104` | 若新增锚点生命周期（归档）需要新写路径，必须同步 a3 + madoka + cherry `OpenCodeKernelManager.ts:442-521` 三处，否则 deny/allow 分叉 |
| **U6 治理状态信号** | `U6_human_signal_gateway.pyi:88` `governance_status → {status: str, detail: str}` | 无枚举约束 ⇒ 新增状态的 UI 呈现**不受契约保护**，渲染层可能静默显示为未知/空 |
| **IDE 面板** | `模块8_IDE协同面/src/idePanelStore.ts:56`、`activityProbe.ts:34`（`source:'anchor_doc'`）；`public/schema/ide_panel/ipc.schema.json`（ChatRefJump 两来源） | 只消费「跳转到锚点文档」这一动作，**不消费锚点状态**；状态语义变化对它零影响，但反向：若要让面板展示「未闭合/隔离」，当前契约无承载字段 |
| **集群树** | `模块12_集群树可视化/src/view/types.ts:80` `anchorPath?: string \| null`；`src/view/intentGhosts.ts:404` `anchorOf`（节点锚定路径解析） | 仅作**路径挂载点**；若锚点改为「ref→多文件/分片」或归档移动，`anchorPath` 与 `anchorOf` 的解析失败路径会变成悬空跳转（无一致性字段） |
| **cherry 主进程 U1 写入** | `EurekaAgentService.ts:2263-2276`（`closure_status:'已闭合'` 硬编码于 deny 事件） | 任一消费方按 `closure_status` 统计闭合数 ⇒ **deny 被计为闭合**；B7 因额外要求 `decision=allow`+`【锚点域】` 暂未误计（偶然防护，非设计） |

**若新增 `quarantine` 状态 / 改变 `consistent` 语义，会破的清单（按修复成本排序）**：① `b7_readmodel` support_mask 位布局与 DB 列（需迁移）；② `u2_annotation_span` basis_key（历史 span 失配）；③ `governance_event_log` + `stage_seam_contract` 两处 enum（strict_schema 消费者全红）；④ U2/U1 `.pyi` 的 `Literal` 三值（类型层红）；⑤ `CLOSURE_STATUSES` 校验点（`u2_upgrade_reconcile.py:1340`、`u2_annotation_span.py:486`）；⑥ UI 词表（U6 `governance_status.status` 自由串、集群树 anchorPath 无状态）；⑦ cherry 主进程硬编码 `'已闭合'`。

---

## 6. 必须是 human gate（不可自动裁决）的事项

| # | 事项 | 判定理由 |
|---|---|---|
| H1 | **状态枚举扩展**（新增 `quarantine` / `archived` / `resolution` 第四值） | 三值是「离散断面」理论的编码前提（AGENTS §〇 理论锚链；rules-5 §二）；扩枚举 = 改「什么算闭合」的定义，属不可逆语义变更，波及 §5 全部消费面。自动裁决会以「加个字段」的名义重定义闭合。 |
| H2 | **支撑语义的定义**（什么事件算「同源支撑」；`【锚点域】` 这类自由文本标记的存废） | 支撑语义 = 「谁有权宣告事实」。当前 T2「只认人类裁决」（`u2_upgrade_reconcile.py:1358-1366`），若由代码自行放宽到「规则引擎」，等于让自动批准洗白关键级闭合（该文件注释已明确禁止）。 |
| H3 | **写权归属变更**（是否承认 U0 直写为合法写者，或强制收口到 Homura） | 这是状态-权力二分本身（Homura prompt L12-16）。当前实况是代码直写，与声明冲突；「修正声明」或「修正实现」两条路都是架构分叉（AGENTS §4.11 奠基性权衡）。 |
| H4 | **锚点生命周期 / 删除 / 归档语义**（能否撤销已闭合事实、如何留 tombstone） | 直接对应「无支撑撤销账本已闭合事实 → deny」（`u2_upgrade_reconcile.py:1389-1391`）。删除语义若自动放行，等于给了无声抹除历史的通道；rules-5 §4.3 与 AGENTS §4.3 均要求可回溯。 |
| H5 | **`closure_criteria` 的「可核验性」口径**（是否允许空 tests_passed / 自指 file_exists） | 放宽即让「可验证证据链」（rules-0 §四-2）失效，属验收底线变更，必须人类裁定，不得由实现侧以「当前无法自动核验」为由默认放行。 |

---

## 7. 补充发现（本叶直接取证）

- **E 的取证细节**：`【锚点域】`（`b7_readmodel.py:44` `_ANCHOR_DOMAIN_MARKER`）经全仓扫描（modules 下 `.py/.ts/.md`），命中仅 `b7_readmodel.py:44,221` 与 `test_b7_readmodel.py:63,383`。**无任何生产生产者写入该标记** ⇒ `support_bit_index` 恒 `None` ⇒ `supportedCount` 结构性恒 0、`has_governance_record` 恒 False、reconcile 结论一律倾向 `human_intervention`。§4.14 的「第二证据源」在支撑维度上**当前是空转的**（对本条不宣称产品红：也可能历史账本有旧标记，本叶未查历史数据）。
- **B5 校验的 strict 分歧**：direct 路径用默认 `strict_schema=False`（`u0_governance_consumer.py:684`），submission 路径用 `strict_schema=True`（`:1045`）——同一锚点两种校验强度，契约一致性缺口（装置/设计缺失）。
- **`updated_at` 不在任何 schema 内**（`u0_governance_consumer.py:693` 写入），且是顶层唯一时间戳；锚点无 `created_at`/版本号 ⇒ 无法判断「这是第几次写入」，与「写入即留痕（B7 可三方对账）」不完全匹配。

---

## 8. 本报告不覆盖 / 当前不可判定

1. `_settle_pending_anchors` 的历史支线补救路径（`u0_governance_consumer.py:246-266`）是否会造成「幽灵锚点」，未取证。
2. `审查_结论` 事件的生产写入点（GN-004 结论→U1）未取证到生产者。
3. rules-5 §2.4 的「双检查点升级」是否有计数落盘与 question 触发，未取证。
4. 真实 `.anchors/` 存量数据的字段分布（本叶按只读纪律未列目录、未读内容），故「存量数据债规模」为当前不可判定。

**不得以本报告径行判定任何 task 闭合。**
