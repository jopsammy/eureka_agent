# L-SEM：回滚语义 / 纪律 / 治理兼容性研究

> 角色：L-SEM 叶（语义与纪律）。纯只读研究 + 方案设计；不改产品代码、不启停实例、不写 `public/`/`.trae/rules/`/`AGENTS.md`。
> 上游输入（已读，不重复推导）：`AGENTS.md` §〇 / §五 5.3 / 5.4 / §4.10 / §4.13 / §4.14；`rules-0`（13 条件、GN-004、[V] 双闸门）；`rules-5`（三段交接）；`.trae/documents/20261102_模块0_快照锁的一阶原理与复杂度评估.md` §四（P1/P2/P3）；`opencode/packages/opencode/src/snapshot/index.ts`（restore/revert/patch）。
> 证据等级标注：**[实证]** = 本次只读采样/源码直读；**[文档]** = 现行规则或论文口径；**[推断]** = 由前两者推出，未直接实测。
> 本文只给语义方案与治理兼容性判断，不做最终取舍（取舍归 GL-RB）。

---

## 0. 一句话结论

**回滚的语义单位不是 "LLM step"，而是「可验证断面（checkpoint）」——已记录且已被接受/已落账的最小单位（submission 终态、subagent task 返回、GN-004 审查点）。** step 只是执行细节，不承载"接受"这一语义动作；把回滚单位提到断面，既可复用既有账本（U1 / submission ledger / .anchors），又把快照频率降约 **12–14 倍**。[文档 + 实证]

---

## 1. Q1：语义单位应是 step 还是 submission/accept 边界

### 1.1 论证：step 级回滚在长程实践里对应什么

| 层级 | 它是什么 | 是否承载"可验证/可追责" |
|---|---|---|
| LLM step（AI SDK `step-start`→`step-finish`） | 模型一次生成 + 一批工具调用的批次 | **否**。没有任何接受动作、没有判据、没有证据链 |
| tool call | 单个副作用动作 | 部分（有 action/resource，但无"这次改动整体是否成立"） |
| **submission 终态 / task 返回 / GN-004 审查点** | **提交→验证→接受的断面** | **是**。有 decision、evidence、closure_status |

论文命题「**检查点是离散断面间唯一连续载体**」在此处的工程含义是：断面之间的"连续"靠的不是逐步录影，而是**每次断面的可复现记录**。step 是断面内部的过程；回滚一个 step，等于回滚一段**从未被接受、也没有判据定义其"正确状态"**的中间态——这在语义上不是"回滚"，是"丢弃草稿"。[文档]

AC 范式把合法性建立在 提交→验证→接受 骨架（`rules-0` §四-2 可验证证据链、`rules-5` §二 三段交接、13 条件）。**被接受之前不存在"合法状态"，因此也不存在"回到某个合法状态"的操作。** [文档]

### 1.2 现有原语证实了这一点（源码直读）

- `restore(snapshot)`：`read-tree <tree>` + `checkout-index -a -f` → **整工作区覆盖**（`snapshot/index.ts:382-406`）。对"多 agent 同一份代码"而言，它会把**其他 agent 已接受但未提交的改动一并抹掉**。[实证]
- `revert(patches)`：按 `patch.files` 逐文件 `checkout <hash> -- <file>`，只触碰该 patch 的文件集（`:408-505`）。**只有 revert 这一形态与"撤销某个断面的效果"语义匹配**，restore 匹配的是"回到某个时刻的整体世界"。[实证]
- 每步确有 3 次 git 快照操作：`create` 预捕获 1 次 `track`（`processor.ts:111`）、`step-start` 可能再 `track`（`:434`）、`step-finish` 再 `track` + `patch`（`:445/467`）。k=3 与 §五 1.1 一致。[实证]

### 1.3 频率降低估算

采样：`submission_events.jsonl` 中 353 条 `dispatch_started` 带 `child_session_id`，取 120 条能在核 DB 命中者统计 `step-start` 数（61 条属历史库/已清理，未命中）。[实证，样本偏差见 §7]

| 指标 | 值 |
|---|---|
| submission 内 step 数 中位数 | **4** |
| 均值 | **4.54** |
| p75 / p90 / max | 5 / 9 / 22 |
| 按 agent：GN-004 / Geass / Homura 中位 | 4 / 3.5~4 / 3~4 |

⇒ 现状：每 submission ≈ 3 × 4（中位）= **12 次**快照操作（均值 ≈ 13.6 次）。
⇒ 断面级：每 submission **1 次**。
⇒ **降低 12×（中位）/ 13.6×（均值）**。[实证]

> 诚实边界：这只覆盖**治理型 submission**（Geass/Homura/GN-004）。业务 general 叶的写操作不走 submission，其断面应以 **task 工具返回**为界；步数估计相同量级但未采样。[推断]

---

## 2. Q2：沙箱 / overlay（“每任务一沙箱 + 接受时合并”）评估

| 维度 | 判断 | 依据 |
|---|---|---|
| ① 与"多 agent 在同一份代码上协作" | **正面冲突**。每任务独立 worktree ⇒ A 看不到 B 的改动，"同一份代码"这一产品前提消失；跨叶依赖（A 消费 B 的产出）退化为显式合并协议 | [文档] `AGENTS.md` §〇 + 快照档 §四 P3 判定 |
| ② 合并冲突成本 | **中等**。本工程写面高度集中：`public/**`（Geass）、`.anchors/**`（Homura）、`.trae/documents/**`、`test_reports/**`；`modules/**` 多叶并行才产生真冲突。集中写面 ⇒ 冲突概率低但**后果重**（契约文件冲突） | [实证] 三族配置 + submission 目标路径分布 |
| ③ **治理可见性（关键风险）** | **治理会看不见副作用**。Geass 的 deny 语义建立在"对真实工作区路径的求值"上（`public/**` deny/allow）；沙箱内写的是副本，真实 `public/` 零变化 ⇒ **治理从"环境约束"退化为"合并时过滤器"**——正是 §〇 明确否定的范式。GN-004 例外：它本就只写 `sandbox/**`（配置实证），"审查拟议区"反而是正确形态 | [文档+实证] `AGENTS.md` §〇；`GN-004_config.json` write=仅 `sandbox/**` |
| ④ 磁盘成本 | **全量 worktree 不可行**：本仓 ~556K 文件 / 23.8GB，N 个任务 = N 份全量。仅当使用硬链接/写时复制才可能，且 Windows 无原生 overlayfs（机制评估归 L-ALGO） | [文档] 快照档 §5.2 自述规模；[推断] 副本成本线性 |

**语义结论**：沙箱不是"隔离越好越好"，它的合法性只有一个来源——**沙箱 = 尚未被接受的草稿区**，与 accept 边界严格绑定；写入真实工作区必须发生在 accept 之后。把沙箱当日默认写面 = 把治理降级为过滤器。[文档 + 推断]

---

## 3. Q3：挂到既有锚点体系（断面 id ↔ 文件集 反向索引）

### 3.1 映射定义

> **回滚 = 撤销某个已记录断面的执行效果** = 取该断面的 `changed_files[]`，将每个文件恢复到该断面前驱断面的内容 hash（file-level `revert`），并落一条新的撤销断面（append-only，不改历史）。

### 3.2 现有账本是否够用（逐项实证）

| 账本 | 有什么 | 缺什么 | 结论 |
|---|---|---|---|
| `submission_events.jsonl`（589 submission / 2820 事件） | `accepted`（submission_type/target/initiator）、`dispatch_started.baseline{target,exists,md5}`、`execution_succeeded.evidence[path:,md5:]`、`human_approved/rejected`、`recovery_required` | **无 `changed_files[]`**：353 条 dispatch 中仅 170 条有 baseline、其中仅 **13 条有 md5（3.7%）**；`evidence` 最多 2 条（171 条 1 条 / 36 条 2 条） | **不足**，只能覆盖"单目标文件"，无法表达多文件写面 |
| U1 `events.jsonl`（10166 事件） | `permission_裁决` 2297 条（allow 750 / deny 159 / ask 9），`rationale` 内含 `action=… resource=…`；**1413 条事件 `checkpoint_ref` 形如 `submission:<id>`** | 写事件的 `checkpoint_ref` 多为 `per_…`（未绑定会话/断面）；`allow` 的 resource 是字符串而非结构化字段 | **可做审计与归因，不足以直接做索引**；但 `submission:<id>` 这一约定是现成的挂点 |
| 核 sqlite `permission` 表 | `action/resource/time_created` | **无 session_id**（表结构实证）→ 无法按断面聚合 | 不能单独充当反向索引 |
| `.anchors/*.json`（86 份） | 三段交接、`closure_criteria.file_exists`、`fallback_points` | 多为占位（样本 `b8_d1_step6` 的 `file_exists` 指向自身 JSON） | **是状态锚点，不是文件集索引** |
| GN-004 审查点 | 审查结论 / review record | 不携带被审产出的文件清单 | 需与 submission 的 `changed_files[]` 关联 |

### 3.3 最小语义补丁（不写代码，只定契约形状）

1. 断面终态新增 **`changed_files[]`**（path + before_hash + after_hash），由执行器在 accept 时提交，U4 校验其与 `execution_succeeded.evidence` 一致。
2. `checkpoint_ref = submission:<id>` 已有约定（1413 条实证），直接作为反向索引主键；业务叶用 `task:<task_id>`。
3. 回滚动作本身也是一条断面（`rollback_of:<id>`），**append-only**，满足 `rules-5` 三段交接与 U1 留痕脊梁要求。
4. **禁止用 `restore` 做断面回滚**（全工作区覆盖会撤销他者已接受断面），只允许 `revert` 语义的按文件恢复。

---

## 4. Q4：纪律替代机制——让回滚成为低频兜底

### 4.1 判据（按 agent 类型分级，而非按任务重要性）

> **若一个 agent 的权限表使其"不可能对真实工作区产生文件副作用"，则它无物可回滚 ⇒ 不需要写快照。**

| 类型 | 实例 | 写权限（配置实证） | 是否需要快照 |
|---|---|---|---|
| 纯只读型 | GN-004、分析/评审/勘察叶 | GN-004：write 仅 `sandbox/**`，`public/**`/`.anchors/**` 全 deny | **不需要**（无真实工作区副作用） |
| 单点状态写入型 | Homura | write 默认 allow 但 `public/**`、`modules/**`、`sandbox/public/**` deny；实际 dispatch 全部为 anchor 类型 | **只需单文件锚点快照**（或直接靠 `.anchors` 版本） |
| 受保护写面型 | Geass | write 仅 `public/**` + `sandbox/public/**`；其余 deny | **需要**（但写面小、路径已知，成本可控） |
| 开放写面型 | general 业务叶 | 可写非保护路径 | **需要**（唯一真正需要断面回滚的群体） |

### 4.2 占比（按 submission 派发实证）

| 派发目标 | 次数 | 占比 | 证据 |
|---|---|---|---|
| GN-004（纯只读） | 180（115 advisory + 47 GN-004 + 18 gn004） | **52.2%** | [实证] `submission_events.jsonl` dispatch 聚合 |
| Homura（仅 `.anchors`） | 23 | 6.7% | [实证] 同上 |
| Geass（仅 `public/**`） | 149 | 43.2% | [实证] 同上 |
| 合计 | 345 | 100% | — |

⇒ **≥52% 的治理型 subagent 可完全关闭快照；再加 6.7% 只需单文件快照。治理侧快照量可降约 52–59%。** [实证]

> 业务 general 叶的只读占比**当前不可判定**（核 DB 采样多为短会话/空会话，无法区分"只读勘察"与"编排"）。[推断/不可判定]

### 4.3 纪律替代的边界

纪律（受保护路径 + 沙箱 + 只读工具集）能**减少写者**，但**不能定义撤销单位**。所以：
- 关闭快照是**成本优化**，不是回滚语义的替代品；
- 回滚仍必须挂在断面上，只是触发频率从"每步"降到"每次接受失败/人类要求撤销"。

---

## 5. 三个语义级方案

### 方案 A：Submission-Boundary Rollback（断面回滚）

- **语义单位**：submission 终态（accepted → execution_succeeded 的断面）；业务叶用 task 返回。
- **回滚触发者**：人类（[V] / L3 question）或上级 agent 的闸门包；GN-004 复核后执行，**不允许自动静默回滚**。
- **与 AC/三族兼容**：直接落在 提交→验证→接受 骨架上；Geass 校验 `changed_files[]` 契约、Homura 落撤销锚点、GN-004 复核撤销是否只影响该断面；[V] 双闸门天然适配。
- **失效模式**：未登记的副作用（bash 直写、绕过 submission 的写）不可回滚；需"写面白名单 + 受保护路径"兜底。
- **第一性理由**：只有被接受的状态才是合法状态；撤销一个断面的效果，才是"回到上一个合法状态"。step 级回滚没有合法状态可回到。

### 方案 B：Sandbox-Accept（沙箱—接受）

- **语义单位**：任务 = 一个 sandbox scope；回滚 = 丢弃 scope（O(1)）。
- **回滚触发者**：任务拉起方；"接受"= submission accept 合并到真实工作区。
- **与 AC/三族兼容**：与 GN-004 既有形态一致（只写 `sandbox/**`）；但 **Geass/Homura 必须在 accept 后才对真实工作区生效**，否则治理退化为合并过滤器（与 §〇 冲突）。
- **失效模式**：多 agent 同文件冲突；跨 scope 依赖（A 需 B 产出）需显式协议；全量 worktree 磁盘不可行；治理观测对象变成副本。
- **第一性理由**：回滚是"接受"的逆操作；先验成立**仅当**沙箱是该任务唯一写者且合并是唯一出口。

### 方案 C：Anchor-Indexed Undo（锚点索引撤销）

- **语义单位**：checkpoint（`.anchors` / submission / task 返回）→ `changed_files[]` 反向索引。
- **回滚触发者**：Homura（状态面）/ 人类；撤销本身也写一条锚点。
- **与 AC/三族兼容**：复用 U1 `checkpoint_ref=submission:<id>`（1413 条实证）与 `rules-5` 三段交接；回滚记录进 `fallback_points`，天然可审计。
- **失效模式**：索引不完整（md5 覆盖 3.7%、evidence ≤2 条）→ 必须先补 `changed_files[]`；连续断面需 last-writer 链，否则恢复到"前驱值"会覆盖后续合法修改。
- **第一性理由**：检查点是离散断面间唯一连续载体；撤销断面 = 把该断面的写集恢复到其前驱断面的记录值——这是唯一不依赖"录影"的可复算路径。

---

## 6. 明确反对项（常规 IT 直觉在 eureka 语境下是错的）

| 直觉 | 反证（一句） | 等级 |
|---|---|---|
| "每步快照 = 安全" | 每步快照保护的是**未被接受**的状态，且本工程 `restore` 是全工作区覆盖——回滚一步会连带撤销他人已接受的断面，比不回滚更不安全。 | [实证+文档] |
| "回滚越细越好" | 回滚粒度**不能细于可验证粒度**；比断面更细的回滚单位没有判据定义"正确状态"，只能靠猜测。 | [文档] |
| "沙箱越隔离越好" | 治理是**环境约束**（§〇）；完全隔离的沙箱让 Geass/Homura 只观测副本，治理退化为合并时过滤器——正是 §〇 否定的模式。 | [文档] |
| "快照 = 备份，多多益善" | 快照只覆盖 track 到的工作区且**失败静默**（`snapshot/index.ts:156-159 / 341-344`），不是备份；失败时产生空 hash 还会破坏去重。 | [实证] |
| "回滚应自动化以提速" | 回滚是不可逆操作（L3），自动化会绕过 [V] 双闸门与 EC-7 选择题；只能由人类或闸门包触发。 | [文档] |

---

## 7. 与三族 / 13 条件的冲突点清单

| # | 冲突点 | 性质 | 处置方向 |
|---|---|---|---|
| C1 | `restore` 全工作区覆盖 vs 多 agent 同一工作区 | **硬冲突** | 断面回滚只用 file-level `revert`，禁用 `restore` |
| C2 | step 级快照 vs 提交-验证-接受骨架 | **语义冲突** | 单位提升到断面 |
| C3 | 沙箱写面 vs "治理是环境约束不是过滤器"（§〇） | **范式冲突** | 沙箱仅作"未接受草稿区"，accept 才落真实工作区 |
| C4 | `submission_events` 无 `changed_files[]` vs 反向索引 | **缺口** | 断面终态补 `changed_files[]`（U4 校验） |
| C5 | 核 `permission` 表无 session_id | **缺口** | 索引以 U1 `checkpoint_ref` 为主键，不以 permission 表为主键 |
| C6 | 回滚自动化 vs [V] 双闸门 / EC-7 L3 | **纪律冲突** | 回滚必须走 question 选择题，不得静默 |
| C7 | GN-004 只写 `sandbox/**` vs 沙箱方案 | **兼容** | 既有形态即可复用 |
| C8 | Homura 写面被判为"仅锚点" vs 配置上 write 默认 allow | **口径风险** | 需以"实际写面白名单"而非"默认 allow"判快照必要性 |

---

## 8. 当前不可判定（不得当作已知）

1. **业务 general 叶的只读/写者占比**——无精确采样；本文 52.2% 只覆盖治理型 dispatch。[推断/不可判定]
2. **submission 内 step 分布的完整性**——120 条样本中 61 条子会话不在当前核 DB（历史/清理），中位数只代表近期治理派发。[实证有偏]
3. **沙箱磁盘成本**——Windows 无原生 overlayfs，硬链接/CoW 可行性属 L-ALGO 范围，本文只做语义判断。[不可判定]
4. **多 agent 同文件的 last-writer 归属**——连续断面恢复次序未实证。[不可判定]
5. **`read-only 型可关闭快照` 的产品实现位置**（核配置 / U0 / 治理面）——属方案取舍，归 GL-RB。[不可判定]

---

## 9. 给 GL-RB 的语义侧建议（非取舍）

1. 语义单位定为**断面**，并明确"断面 = submission 终态 ∪ task 返回 ∪ GN-004 审查点"三源合一。
2. 反向索引先补 `changed_files[]`，再谈回滚；否则任何"回滚"都只能是整树回退（危险）。
3. 只读型（GN-004 / 分析评审叶）**默认关闭快照**——这是成本上最大的单点收益（≥52%），且无回滚语义损失。
4. 沙箱若采用，必须写死"accept 前真实工作区零副作用"这一条，否则与 §〇 冲突，需人类裁决。
