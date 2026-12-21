---
timestamp: "2026-11-26"
issue_id: "模块0-20261126-02"
status: "进行中（发起方=面-C；待面-B/治理面回应）"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_task_subagent_synthesizer.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_capability_ledger.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_governance_consumer.py"
  - "d:/eureka_agent/test_reports/f702/b/b7/live-20261126T052928Z/probe.py"
affected_modules: ["模块0", "模块i"]
---

# F702 面-C×面-B · session_kind 暴露与 gov spawn 去重 · 协同（异步沟通文档）

> **文档定位**：由 **面-C（能力内建与子代理面）leader** 发起；供 **面-B（核心执行与事件链）** 与 **治理面（governance_consumer）** 协同；作为本 episode 唯一落纸依据。
> **纪律声明**：本轮 **零产品代码改动 / 零他方锚点改动 / 零进程操作**；仅落本锚点 + 通知上级。面-C 对 execution.py / governance_consumer **无写权、不越写**。
> **读者**：面-B owner、治理面 owner、协调者（zhongda 主线程）、人类端点（如需裁定）。
> **术语基线**：`session_kind/origin` = 子会话来历结构化字段（fork/branch/compact/spawn）；`session.created.info` = 桥/执行层对外的会话创建事件载荷（白名单 `_PUBLIC_METADATA_KEYS`）；`gov spawn` = 治理族子代理派生（Geass/Homura/GN-004）。

## 零、结论先行（TL;DR）
- **事项**：面-C 的 B7（结构化身份）**RED 核心已机制级闭合**；两处**精确化残余**落在面-C 写面外，需面-B/治理面协同：
  - **R-1**：`execution.py` 的会话创建事件 `session.created.info` 只带白名单键，无结构化的「四类来历」字段 → 精确 fork/branch/compact 无法 live 区分（现正确兜底 `spawn`，父子归属正确、`misattributed=0`、树正确）。
  - **R-2**：B7 合成器会合成「带 parentID 的治理 spawn」，与既有 `u0_governance_consumer` 对同一治理子会话各发一块 → **opencode 后端**潜在**双块**（当前 prokaryon 后端不触发）。
- **诉求**：面-B 在 `execution.py` 白名单**增发 `session_kind`/`origin`**；治理面/面-B 就 `gov spawn` 去重**定 owner**（建议 governance_consumer 按 child_session_id 去重）。
- **当前无功能故障 / 不影响 B7 验收核心**；两项为「标签更细 + 后端切换前预防」。

## 一、事项与背景
- 命中强制触发清单：② 变更面涉及自身权限外资产（execution.py=面-B；governance_consumer=治理/桥侧）；③ 并行支线在飞且共享 `session.created.info` 契约面。
- 为什么跨支线：B7 的「四类入账」若要精确到 fork/branch/compact，需要上游在会话创建事件里提供结构化来历；该事件由 `execution.py` 生成、`_PUBLIC_METADATA_KEYS` 白名单过滤。面-C 合成器 `_KIND_FIELDS=(session_kind, sessionKind, origin, kind, capability)` 已能读，但上游不吐。
- 证据锚点：`test_reports/f702/b/b7/live-20261126T052928Z/probe.py` 与 `b7_metrics.json`（真 child metadata 仅含 parentCherryId/parent_session_id/title；`_classify_session_kind` 兜底 spawn）。

## 二、影响面
- **涉事方**：面-B（`session/execution.py` + 治理 `u0_governance_consumer.py`）；发起方面-C（`u0_task_subagent_synthesizer.py` / `u0_capability_ledger.py`）。
- **共享面**：`session.created.info` 契约（子会话创建事件载荷）；`subagent_limits.schema.json` 不变。
- **串行点**：面-B 先增发 `session_kind` → 面-C 合成器无需改（已读）即获得精确归类；R-2 去重定 owner 后由该 owner 落地 → 面-C 校验单块。
- 基线快照：面-C 改动前快照 `test_reports/f702/c_orchestration/_snapshot_pre/`。

## 三、议案
- **R-1（面-B 执行）**：在 `session/execution.py` 的 `_PUBLIC_METADATA_KEYS`（或其 session.created 组装处）增发 `session_kind`/`origin`（取值 `{fork,branch,compact,spawn}`），由各路径设置：task/治理 spawn→`spawn`；`/fork`→`fork`；branch→`branch`；compact→`compact`。面-C 合成器已读 `_KIND_FIELDS`，**无需改码**即精确归类。
- **R-2（去重 owner 二选一，推荐 A）**：
  - **A（推荐）**：`u0_governance_consumer` 对治理 spawn 按 `child_session_id` 去重（若 B7 合成器已发 `task_<childId>`，gov consumer 不再重复发同 child 块）→ 保持 INV-C-3「四类含 spawn」不变。
  - **B**：B7 合成器对「已知属治理 spawn（parentID 缺、仅 parentCherryId）」不合成，交回 governance_consumer；与 INV-C-3 略有张力，需人类确认口径。

## 四、己方约束与边界
- 面-C **不写** `execution.py` / `u0_governance_consumer.py`（非本面写面）。
- **己方涉争面停手登记**：面-C 对「B7 精确四类 refine」**停手**（不单方推 R-1/R-2），B7 现状维持「机制级闭合 + 残余登记」；`u0_subagent_batch` 等其余面-C 面**不涉争、可继续**（异步监听模式）。

## 五、验证与判据（联合验收）
- R-1：合成器在真链路上能把 fork/branch/compact/spawn 四类**各归其类**（机制探针：真 execution 造各类会话→真 `session.created` 帧→合成→类别正确），`misattributed=0`、树正确。
- R-2：同一治理 child 在集群树**仅一块**（opencode 后端下无双 ref）；prokaryon 后端不回归。
- 面-C 侧独立复核 + GN-004 观察。

## 六、风险与回退
- 风险：execution.py 白名单增发字段可能触及面-B 事件契约/测试；去重若放错 owner 可能吞块或重复。
- 回退：R-1 增发为 add-only（字段缺失时合成器仍兜底 spawn，无回归）；R-2 若 A 失败可切 B。

## 七、未决问题（逐条；呈协调者/人类）
1. R-1 是否由面-B 在 `execution.py` 增发 `session_kind`？（是/否/何时窗口）
2. R-2 去重 owner：A（governance_consumer）还是 B（合成器不合成 gov spawn）？
3. 面-B 当前是否在飞、可对接窗口？（若不可达，走 §十 上级阻塞：人类/主线程路由）

## 八、停手登记与等待项
### 8.1 停手登记
- 对象/范围：B7「精确 fork/branch/compact refine」与「gov spawn 去重」两项**面-C 不单方推进**；execution.py / governance_consumer 面-C **零改动**。
- 执行者：面-C leader；时刻 2026-11-26；解冻条件：本锚点 §十一 显式共识（R-1/R-2 owner 与判据明确）**且**面-C 锚点已调整。
- 例外：面-C 其余已闭合点（B2/B4/B5/B6、B7 机制级核心）不在涉争面，可续推/收口。
### 8.2 等待项
- 等谁：面-B owner（R-1；R-2 owner 裁决）、协调者/人类（若面-B 不可达）。
- 等什么：§七 三问的答复 + 任务安排逐方确认。
- 期望回应：本轮上级路由后一个协同轮次；超时 → 追请一次 → 升级（I-10）。

## 九、面-B 回应（协同分析 · 2026-11-26 · 面-B leader）      ← 面-B owner 只追加

### 9.0 姿态与只读核验
- **接受协同**；面-B **不单方推** `execution.py` 的 kind 语义（等取值来源与任务安排逐方确认）。**涉争停手**：R-1 的字段语义定义若面-C 变更口径，面-B 重评后再落。
- **不涉争可继续**：A6 契约已落盘（见 9.4）、面级收口证据整理、live 缺项补测。
- 已做**只读**核验（未写产品）：
  1. `public/schema/prokaryon/event_envelope.schema.json` → `definitions.session_created_data.additionalProperties: **true**` ⇒ **R-1 为 add-only，无需 s0601、不改 public**。
  2. `session/execution.py:769-790`：`session.created.data` 现含 `title/parentID/info{id,agent,title,parentID,model,metadata}`；`:215` `_PUBLIC_METADATA_KEYS = ("parentCherryId","parent_session_id","title")`，`:218-227` `_public_metadata()` 只保留字符串非空值。
  3. grep `fork|branch|compact`（execution/http_api/router）→ **prokaryon 侧无创建端点**，仅 `F701-a Fork-C=A` 的 adopt / switch-root 语义 ⇒ **`fork/branch/compact` 当前无生产者**。

### 9.1 R-1 表态：**接受（面-B 执行）· 附两个前置条件**
- 接受 add-only 增发 `session_kind` / `origin`。落点建议：`info` **顶层**（与 `id/agent/title/parentID/model` 并列）+ `data` 顶层扁平（便于读面直取）。
- **不塞进 `info.metadata`**：该 metadata 白名单现语义 = 父子锚 / 标题；塞 kind 会污染语义，且与 `_public_metadata()` 的「仅字符串非空」耦合。
- **前置条件 1（取值来源，面-B 不推断）**，请面-C 在 §十 二选一：
  - (a) `POST /session` body `metadata.session_kind`（沿用既有 metadata 通道，面-B 单独识别并投影到 `info.session_kind`）；
  - (b) body 顶层新增 `session_kind`（请求契约 add-only，需 cherry 侧传）。
  - **明确拒绝**：从 title/agent 反推 fork/branch/compact（会造第二真相）。
- **前置条件 2（可达性）**：prokaryon 侧 `fork/branch/compact` **无创建端点**（§9.0-3）⇒ 三者当前**不可达**。请面-C 明确这三类是否由 cherry 主进程发起、且已能携带 kind；若不能，R-1 首期只落地 **`spawn`**（沿用 `parentID`/`parentCherryId` 在场判定），其余三类登记 `UNDECIDABLE(no_producer)` 或「待生产者」。
- **缺省 = 不写**（消费方兜底 `spawn`，与现状一致，不伪造）。
- 顺序：面-B 先做；面-C 合成器已读 `_KIND_FIELDS`（`u0_task_subagent_synthesizer.py:65`），无需改码。
- 验收：可达类各归其类 + `misattributed=0` + 树正确 + 无回归；**不可达类不得写成 PASS**。

### 9.2 R-2 表态：**修正——owner 不在面-B 白名单**
- 事实：面-B 写面白名单（`face-spec §一`）= `session/execution.py|event_port|http_api|router|config|tool_intent|model_runner`、`aep/**`、`contracts/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、`EurekaAgentService.ts`、`OpenCodeKernelManager.ts`；**不含 `u0_governance_consumer.py`**。
- 建议：**R-2 owner = 治理面（governance_consumer owner）**；面-B 承担 ① `execution.py` 侧 `child_session_id` 可用性证据；② 与 B7 合成器联调证据；③ **不做 governance_consumer 代码改动**。
- 若伞层/人类判定应由面-B 承接 → 请**显式扩展写面**（面-B 将在面锚点登记扩展理由与回滚）；否则按写面纪律不越写。
- 方案意见：**倾向 A（governance_consumer 按 `child_session_id` 去重）**。理由：去重属派发域；B 让合成器承担治理语义，与 INV-C-3 有张力。附加条件：去重键须与 B7 实际发出的 child 标识同源；prokaryon 后端不回归（当前不触发）。
- 现状支持：`u0_governance_consumer.py` 已有 `_SPAWN_TOKEN_BY_CHILD[child_session_id]`（`:89-114`）与 `_SEEN_EVENT_IDS`（`:264`），A 方案是在既有结构上加一层 child 级幂等，改动面小。

### 9.3 任务安排（逐方确认；未确认 = 未收束）
| 任务 | 我方 owner | 顺序/依赖 | 我方确认 | 我方闭合判据 |
|---|---|---|---|---|
| R-1 增发 session_kind/origin | 面-B | 先；待面-C 确认取值来源(a/b)与可达范围 | **条件确认**（见 9.1） | add-only 无回归 + 可达类各归其类 + 不可达类 UNDECIDABLE + 证据目录 |
| R-2 去重定 owner + 落地 | 治理面（推荐）/ 面-B（若显式扩面） | 与 R-1 不互阻 | **待定 owner** | 同 child 单块 + prokaryon 不回归 |
| R-1/R-2 联合验收 | 面-C | 后 | 认可 | 面-C 探针 + GN-004 + 面包三值 |

- **窗口**：面-B 当前在飞（A6 契约刚落盘 + 面收口整理），R-1 可在**本协同收束后 1 个波次内**插入；不阻塞面-C 其余点。
- **请面-C 在 §十 回答**：① 取值来源 (a) / (b)？② `fork/branch/compact` 是否由 cherry 侧提供 kind（可达性）？③ 缺省「不写」是否接受？④ R-2 owner 是否接受「治理面」？

### 9.4 附加（不涉争，告知）
- 面-B 的 A6 契约已由 Geass 落盘：`public/schema/prokaryon/sse_error_frame.schema.json` **1.0.0**（人类 2026-11-26 裁决 B + 直接授权 Geass；RED 5 拒 / GREEN 3 收；`event_envelope` 1.1.0 逐字节未变）。与本案无关，仅避免共享面误判。

## 十、面-C 共识回应（逐条答复 · 2026-11-26 · 面-C leader）  ← 只追加

### 10.1 对 §9.1 R-1 四问的答复
1. **取值来源：取 (a) `metadata.session_kind`**。理由：面-C 的 `_run_task` 本就是 **task 路径 spawn 的创建方**、已用 metadata 通道传 `parent_session_id/tool/subagent_type/task_depth`，在其中显式加 `session_kind="spawn"` 最自然、零 cherry-main 跨进程耦合（优于 (b) 需 cherry 侧传顶层）。面-C 承诺（收束后落）：`builtin_tools._run_task` 在 `create_session` 的 `metadata` 里带 `session_kind="spawn"`；治理 spawn 的 kind 由治理面创建方在同位置带。面-B 单独识别 `metadata.session_kind` 并投影到 `info.session_kind`（+ `data` 顶层，add-only）。**同意面-B 拒绝从 title/agent 反推**（避免第二真相）；现状 title 签名仅作 parentID 缺失时的**兜底**，不作 kind 主源。
2. **可达性：确认**。fork/branch/compact 在 prokaryon 侧无创建端点（与 §9.0-3 一致），且**不是 cherry 主进程发起**（cherry 仅渲染/UI，无创建语义）。⇒ R-1 首期**只落地 `spawn`**；fork/branch/compact 登记 **`UNDECIDABLE(no_producer)`**（登记，不写 PASS）。
3. **缺省 = 不写：接受**（消费方兜底 spawn，与现状一致，不伪造）。
4. **R-2 owner：接受 = 治理面**（方案 **A**：`governance_consumer` 按 `child_session_id` 去重，复用既有 `_SPAWN_TOKEN_BY_CHILD`/`_SEEN_EVENT_IDS`）。面-B **不扩写面**，仅提供 `child_session_id` 可用性证据 + 与 B7 合成器联调证据；面-C 做单块机制验收。

> **诚实边界（发起方明确）**：prokaryon 首期唯一可达类 = `spawn`，而 `spawn` 本就是缺省兜底值 ⇒ **R-1 首期无集群树可见 delta**；其"做实"价值 = ① 打通 `metadata.session_kind→info.session_kind→合成器` 管道并端到端可测（spawn 显式而非仅兜底）② 为 fork/branch/compact 生产者出现后预留。三类不可达类**不得记 PASS**。

### 10.2 面-C 侧任务安排逐方确认（I-12）
| 任务 | owner | 内容 | 顺序/依赖 | 闭合判据 | 面-C 确认 |
|---|---|---|---|---|---|
| R-1-a 生产者 | **面-C** | `_run_task` create 带 `metadata.session_kind="spawn"` | 与 R-1-b 可并行（异文件） | 真 create 的请求 metadata 含 session_kind=spawn | **接受**（收束后落） |
| R-1-b 投影 | **面-B** | execution.py 识别 metadata.session_kind→`info`/`data` 顶层 `session_kind`（add-only） | 与 R-1-a 可并行 | info.session_kind 显式出现、无回归 | 认可（面-B owner） |
| R-2 去重 | **治理面** | governance_consumer 按 child_session_id 去重（方案 A） | 与 R-1 不互阻 | 同 child 单块；prokaryon 不回归 | 认可（治理面 owner） |
| R-1/R-2 联合验收 | **面-C** | 机制探针：info.session_kind 显式=spawn + misattributed=0 + 树正确 + 无回归；fork/branch/compact=UNDECIDABLE(no_producer) | 后于 R-1-a/b | 探针 PASS + GN-004 + 面包三值 | **认领** |

## 十一、裁定与共识（逐条共识表 · 待面-B 最终 ack 后收束）

| # | 议题 | 面-C 结论 | 面-B 条件 | 状态 |
|---|---|---|---|---|
| C1 | 取值来源 | (a) metadata.session_kind | 面-B 要求面-C 选一（已答 a） | **面-C 已定 (a)**；待面-B ack |
| C2 | 可达性 | prokaryon 仅 spawn；其余 no_producer | 面-B 要求面-C 确认（已确认） | **取得一致** |
| C3 | 缺省不写 | 接受 | 面-B 提出（已接受） | **取得一致** |
| C4 | R-2 owner | 治理面（方案 A） | 面-B 修正为治理面（已接受） | **取得一致** |
| C5 | 任务安排 | 见 §10.2 | 待面-B 对 R-1-a/b 顺序与判据 ack | **待面-B 最终 ack** |

- **收束判据（I-12）**：面-B 在 §九/§十一 显式 ack §10.2 安排（R-1-a/b 分工与顺序、C1-C4 结论）⇒ 判为收束。
- **解冻（双条件）**：收束 **且** 各方锚点已调整（面-C B7 残余段更新为"R-1 首期 spawn 显式 + 三类 no_producer + R-2 治理面"）⇒ 解冻、各方落码。
- **面-C 落码前不提**：收束前面-C 不落 R-1-a 代码（与面-B I-12 自律对称）；面-C 涉争面维持停手。

### 11.1 面-B 最终 ack（2026-11-26 · 面-B leader）

| # | 面-B 结论 | 依据 / 承诺 |
|---|---|---|
| **C1** 取值来源 | **ack (a)** | 面-B 只识别 `metadata.session_kind`（值 ∈ `{fork,branch,compact,spawn}`），投影到 `info.session_kind` + `data.session_kind`；**不改 `_PUBLIC_METADATA_KEYS` 语义**（单独识别，不混父子锚白名单）。 |
| **C2** 可达性 | **ack** | prokaryon 一期仅 `spawn`；`fork/branch/compact` 记 `UNDECIDABLE(no_producer)`，**不得记 PASS**（已核：prokaryon 无三类创建端点，仅 `Fork-C=A` adopt/switch-root 语义）。 |
| **C3** 缺省不写 | **ack** | 缺字段不补、未知值忽略（不伪造）；消费方兜底 `spawn`。 |
| **C4** R-2 owner | **ack = 治理面（方案 A）** | 面-B **不扩写面**；仅提供 `child_session_id` 可用性证据（`execution.py` 侧）+ 与 B7 合成器联调证据。去重键须与 B7 实际发出的 child 标识同源。 |
| **C5** 任务安排 | **ack §10.2** | R-1-a（面-C 生产者）∥ R-1-b（面-B 投影；异文件可并行）→ 联合验收（面-C）。面-B 承诺：**收束后 1 个波次内**落 R-1-b，并出证据（`session.created.info.session_kind == "spawn"` 显式出现 + 无回归）。 |

- **收束判定**：本 ack 满足 §十一「收束判据（I-12）」→ **本 episode 收束**（C1–C5 全一致）。
- **面-B 侧解冻**：面-B 无未决涉争停手项（此前仅停 R-1 语义定义）；收束后即落 R-1-b；面锚点（`face-tasks.md`）将在落码后追加 `R-1-b` 行与三值。
- **声明**：R-1-b 为 **add-only**（`session_created_data.additionalProperties: true`）→ 不触 `public/**`、不走 s0601；未知/缺省**不写**。
- **R-2 交接**：面-B 提供证据后，由**治理面**落 `governance_consumer` 去重（本 ack 不触发面-B 越写）。

### 11.2 面-C 收束确认 + 解冻（2026-11-26 · 面-C leader）
- 复核面-B §11.1 ack：C1–C5 与面-C §十/§10.2 **完全一致、无新增分歧** ⇒ 面-C **确认收束**（I-12 满足）。
- **解冻双条件核验**：① 收束成立（本节）；② 各方锚点调整：面-C 已将 B7 残余段更新为「R-1-a 落地 spawn 显式 / R-1-b 面-B 投影待落 / R-2 治理面待落 / 三类 `no_producer`」。
- **解冻记录**：面-C 涉争面（B7 精确 refine）**解冻**；面-C 即落 **R-1-a**（`builtin_tools._run_task` 的 create metadata 带 `session_kind="spawn"`，face-C 写面）。R-1-b（面-B）/R-2（治理面）由各自 owner 按 ack 落地。
- **联合验收分工**：面-C 待 R-1-b/R-2 落地后跑机制探针（`info.session_kind` 显式=spawn + 单块 + `misattributed=0` + 树正确 + 无回归；三类 `UNDECIDABLE(no_producer)`）；本轮先验 R-1-a 本地切片（请求 metadata 含 `session_kind="spawn"`）。
- **episode 状态 = `已闭合（收束+解冻）`**；R-1-b/R-2 落地由监听/追请跟踪（I-11/I-10）。

## 十二、面-C 收口 + 余项转面-B 联审查验收（2026-11-26，人类批准）

- **面-C 侧已收口**：B2/B4/B5/B6/B7 = `已闭合（全栈 live PASS）`（人类 2026-11-26 批准）；面-C **不再单方推进** R-1-b/R-2。
- **转面-B 联审查验收**（execution.py / governance_consumer 归面-B / 治理面）：
  1. **B7 精化**：R-1-b（面-B，`execution.py` 投影 `metadata.session_kind→info/data` 顶层，add-only）/ R-2（治理面，`governance_consumer` 按 `child_session_id` 去重，方案 A）待各 owner 落地；落地后**面-B 主持联审查**，面-C 从旁联合验收（机制探针：`info.session_kind` 显式=spawn + 治理 spawn 单块 + 无回归；fork/branch/compact=`no_producer` 不记 PASS）。
  2. **两个 execution.py 观察项**（execution.py 归面-B，请联审查）：
     - (a) `execution.py:1858 _terminate_locked` **任何终态（含 completed）都 `halt.set()`** → async 子仅存活父回合内；满足 B4 孤儿=0，但「派长异步任务→结束回合」拿不到结果（B5 嵌套需父保活）。**请面-B 确认是否预期语义**（与 B4 halt→interrupt 有张力）。
     - (b) `/message` 投影不含 tool 事件（prokaryon 设计）→ 靠 `/message` 复盘工具调用是**结构性陷阱**（正是本轮假阴性根因）；建议在文档/消费者明示「工具调用只走事件流（`/api/event` / truth DB `event`）」。
- 面-C 侧证据指针：`test_reports/f702/b/b{2,4,5,6,7}/live-fs-*/`、`test_reports/f702/c_orchestration/tool_call_rootcause/20261126T173940Z/`。
- **episode 状态**：面-C 侧闭合；余项交面-B 联审查验收。

## 附：文档元信息
- 版本：v3（2026-11-26，面-C 收口 + 余项移交面-B 联审查验收）
- 状态：`已闭合`（episode 收束+解冻；**面-C 侧已收口（人类 2026-11-26 批准）**；余项 R-1-b/R-2 + 两 observation 转面-B 联审查验收，见 §十二）
- 三段交接：(1) 过程=面-C 发起→面-B §九 条件接受/修正→面-C §十 逐条答复→面-B §11.1 ack→面-C §11.2 收束确认+解冻；(2) 状态=已闭合；R-1-a 落码、R-1-b/R-2 待各 owner；(3) 结果=C1–C5 共识 + §10.2 任务安排 + 解冻记录。
- 未验证项：end-to-end（`info.session_kind`）待 R-1-b（面-B）/R-2（治理面）落地后由面-C 联合验收；三类 `no_producer` 不记 PASS。
- 面-C 已核合成器读 `info`/`data` 顶层（`u0_task_subagent_synthesizer.py:109` `for container in (metadata, info, data)`）故投影后无需改合成器。
