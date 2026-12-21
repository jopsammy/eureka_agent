# INT-W16 · 人类批准输入（V2 run gate / D2 覆盖点 / completed 映射）

- 叶：`INT-W16-INPUT`（**设计/owner 输入**；只写 `test_reports/**`）
- 日期：2026-11-16
- 波次：W16
- 写面：**仅** `test_reports/f701a/integration/int_w16_20261116/**`
- 输入基线（只读）：
  - `test_reports/f701a/integration/int_w15_20261116/INT_V2_RUN_GATE_DESIGN.md`
  - `test_reports/f701a/integration/int_w15_20261116/INT_COMPLETED_OWNER_DECISION.md`
  - `test_reports/f701a/integration/int_w15_20261116/int_matrix_w15.json`
  - `test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json`
  - `test_reports/f701a/integration/int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md`
  - W14/W15 引用的代码原文与本轮独立复核（见 §二）

> **未自闭合声明**：本文是**批准输入**，不是批准、不是实现、不是测试证据。文中所有项状态均为 `awaiting_human`（或 `awaiting_owner`，指非人类的技术承接）。本文不宣称 INT / F701-a / FC5 / R14 闭合，不宣称 run gate 已落地，不宣称任何项已获批准。未跑 live、未跑通道 A/B、未做红先证。

> 规划三问结论：Q1=否｜Q2=是｜Q3=是｜定档=L2
> （Q1=否：批准链跨契约 owner / 生产端 / 渲染层 / 产品语义多方，不是单闭合；Q2=是：多选项、多 owner、共享写面；Q3=是：`public/` 契约与用户可见语义，属不可逆/高成本面。）

---

## 一、结论先行（供人类裁决的三行）

1. **V2 run 维度不能在不改契约的前提下闭合**：`public/schema/terminal/{terminal_view,session_state_view}.schema.json` 均 `additionalProperties: false` 且 required 无任何 run 字段；生产端无法"额外带一个字段"通过校验（见 §二 E1/E2/E9）。⇒ **I-1 = NEEDS_HUMAN_APPROVAL（s0601 MINOR）**。
2. **D2 覆盖点可以改，但不是本叶能改**：`useClusterTerminalFacts.ts:453-456` 的裸合并落在 cherry `K 组` f39 写面清单内（f39 单次授权语境），模块12 domain 侧新增门函数另属模块12 owner。⇒ **I-2 = NEEDS_HUMAN_APPROVAL（owner 承接 + 写面归属）**。
3. **completed 映射默认 B（继续 withheld）**；选 A 才需产品语义 + UI owner + 人类 `[V]`。⇒ **I-3 = awaiting_human（默认 B 可零变更维持）**。

---

## 二、证据基线（本轮独立复核，非转录）

| # | 命题 | 证据（file:line） | 复核结论 |
|---|---|---|---|
| E1 | 两份 V2 契约**无** `run_id` / `run_started_at` / `runId` | `public/schema/terminal/terminal_view.schema.json:20-43`（required 22 项）、`:44-257`（properties）、`session_state_view.schema.json:8-27`、`:28-139`；`grep run_id\|run_started\|runId\|runStartedAt` 于 `public/schema/terminal/` = **0 命中** | 确认 |
| E2 | 契约已**冻结为 1.0.0 并落盘**（不是草案） | `public/schema/terminal/CHANGELOG.md:1-11`（"1.0.0，已落盘…2026-11-16 经 s0601 item 10…人类 V2 批准"）；`$id` 均为 `urn:eureka:terminal:*:1.0.0` | 确认（**同时暴露 E2b 漂移**） |
| E2b | 契约 `description` 仍写"草案（V2 待批，未冻结）"，与 CHANGELOG 落盘事实冲突 | `terminal_view.schema.json:5`、`session_state_view.schema.json:5` vs `CHANGELOG.md:1-6` | **文档漂移（D-T5 类）**，不是产品 bug；见 I-0 |
| E3 | V2 fact 构造时显式 `runStartedAt: null` / `runId: null` | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts:74-91`（`:87-88`） | 确认 |
| E4 | 最终投影 V2 fact **无条件覆盖** f39 fact，无 run 有效性门 | 同文件 `:449-456`（`return { ...baseFacts, ...v2Facts }`） | 确认 |
| E5 | f39 run 门存在且值域只含终止（cancelled/failed） | `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts:17`（值域）、`:90-107`（`isTerminalFactActiveForRun`，`:100` runId 优先、`:101-106` 时间门、`:104-105` fail-closed） | 确认 |
| E6 | 模块12 域层入参/出参无 run 字段；`completed` 显式 withheld | `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts:33-42`（入参）、`:44-52`（出参）、`:14-17` + `:117-124`（completed → `fact_withheld`） | 确认 |
| E7 | `fencing_token` **不能**当 run 标识：同 holder 再 acquire / renew 即 token +1（同一 run 内也会轮换） | `modules/模块i_EurekaProkaryon/event/lease.py:73-120`（`:96-110` 同 holder 续租 token+1；`:111-116` 新租 token+1）、`:122-139`（renew ⇒ new = old+1，旧 token 立即失效）；`session/execution.py:399-426`（每次 prompt 前 `_ensure_lease_locked`；`_maybe_renew_locked` 轮换 token） | 确认（**否决"fencing 冒充 run"路径**） |
| E8 | 会话事件日志有**单调 seq 全序**，终止事件 seq 与普通事件 seq 同域 | 桥投影与测试：`test_reports/f701a/...`→ 实码 `modules/模块0_核适配层/test_u0_bridge_terminal_projection.py:11,17`（terminal_seq==seq 不变量）、`:590`（view.terminal.seq）、`:688-696`（terminal 之后仍有 part 事件 seq=6）；`lease.py` 见 E7 | 确认（**支持 I-1 选项 1C：用 seq 做 run 归属**） |
| E9 | 契约 `additionalProperties: false` ⇒ 不能"旁路夹带"新字段 | `terminal_view.schema.json:7`、`session_state_view.schema.json:7`、`session_state_view.schema.json:53-91`（`active_executor` 也是 `additionalProperties:false`） | 确认（**否决"无需 s0601"的字段夹带**） |
| E10 | D2 覆盖点位于 cherry 受控写面清单（f39 K 组） | `.trae/specs/s5-finalization/cherry-write-surface.md:30`（K 组列名含 `R/hooks/useClusterTerminalFacts.ts`、`R/services/subagent/terminalFacts.ts`；"2026-11-05 人类授权"、f39 语境） | 确认（**路径已列名，但授权语境是 f39，需承接**） |
| E11 | 既有测试无 run 维度用例 | W15 记录 `useClusterTerminalFacts.v2key.test.ts` fixture `runStartedAt: null, runId: null`、H14-S1..S7 无 run 用例（W15 §2.4 引用） | 采信 W15 静态枚举；本轮未重跑测试 |

> 纪律：E11 标"采信 W15"而非"本轮验证"；其余 E1-E10 均本轮以只读工具复核。

---

## 三、最小变更清单（供人类批准）

> 记法：`NEEDS_HUMAN_APPROVAL` = 必须人类裁决后才可动；`awaiting_owner` = 技术承接（非人类裁决），但仍需 owner 明确同意；`HOLD` = 默认不动。

### I-0｜基线校正：契约描述与 CHANGELOG 口径对齐（doc-only）

| 项 | 内容 |
|---|---|
| 要批什么 | 是否授权把两份 schema 的 `description` 中"草案（V2 待批，未冻结）"改为"1.0.0，已落盘（2026-11-16，人类 V2 批准）" |
| 为什么必须 | E2b：批准输入若按"草案"理解，会把 s0601 语义搞错（改造已冻结 1.0.0 ≠ 修草案）；漂移会让后续裁决建立在错误状态上 |
| 选项 | **0A 校正（推荐）**：仅改 `description` 文本，不动任何 schema 语义/版本 / **0B 不校正**：在 W16 文档内显式标注漂移，由 owner 后续统一处理 |
| 不批准时默认 | 0B（本文已显式标注漂移；不静默） |
| 影响面 | `public/schema/terminal/{terminal_view,session_state_view}.schema.json` 两个 `description` 字符串；**无字段/约束/版本变化**；仍属 `public/` 写，须走 s0601 或经人类逐项授权（不能由本叶改） |
| owner 链 | 提案 = TX-1 契约 owner；执行 = Geass（`public/` 唯一写者）；裁决 = 人类 |
| 验收 | 两份文件 `description` 与 `CHANGELOG.md:1-6` 一致；`validate_contract.py` 全量 fixture 复跑无损；sha256 变更留痕 |
| 回退 | 还原 `description` 字符串即可（零语义风险） |
| 状态 | **awaiting_human**（低风险；可并入 I-1 的 s0601 批次一起处理） |

### I-1｜V2 run 字段是否进契约（s0601 MINOR）— 核心项

| 项 | 内容 |
|---|---|
| 要批什么 | 是否给 V2 终止读模型补一个**run 归属**字段，使 `fact.runId` 与当前 run 可做权威比较；以及采用哪种字段语义 |
| 为什么必须（证据） | E1：契约无任何 run 字段；E9：`additionalProperties:false` 使生产端无法夹带；E3：消费侧只能写 null；⇒ 权威同 run 判定**在当前契约下不可得**（W15 §2.6 的 `UNDECIDABLE` 为真） |
| 选项 1A `run_id` | 新增可选 `run_id: string`（终止读模型 + `/state`）。**优点**：与 f39 `TerminalFact.runId` 同名同义，门可直接等价比较；**代价**：需生产端定义**核侧权威 run 边界**（prompt 起始→终止归属），且 f39 现有 runId 是 renderer 合成（f39 spec §2.0.1，合成格式 `run:<sessionId>:<startedAtMs>:<seq>`），跨源格式/seq 源必须冻结，否则"等价比较"仍是伪等价 |
| 选项 1B `run_started_at` | 新增可选 `run_started_at: timestamp`。**优点**：生产端实现最省（记录 run 起点）；**代价**：只能做时间门，**重叠 run 不可判**（W15 §4.3 反例），且需跨时钟容差标定（`tolMs` 现无实测） |
| 选项 1C `run_start_seq`（**本轮推荐**） | 新增可选 `run_start_seq: integer`（= 本 run 首个 user prompt 在**会话事件日志**中的 seq）。**优点**：与既有 `terminal_view.seq` 同为会话内单调全序（E8），比较 `terminal.seq < run_start_seq ⇒ 旧 run`，**无跨时钟问题、且对重叠 run 正确**；**代价**：生产端需在 prompt 受理时记录/回传该 seq（桥/核侧已有事件 seq 机制，E8），并需定义"无 prompt 的历史/兼容会话"缺省语义（建议 null ⇒ 退时间门/unknown） |
| 选项 1D 不加 | 维持 1.0.0；门降级为 `/state` 结构性证据 + 时间启发式（见 §四 可闭合子集） |
| 不批准时默认 | **1D**：不新增字段；只允许实施 §四 的**子集门**；重叠 run / 迟到旧 fact 保持 `UNDECIDABLE` 残余并显式登记（不得写成 PASS） |
| 影响面（任一新增选项） | ① `public/schema/terminal/terminal_view.schema.json`（可选字段 + `required` 不变，**1.0.0 → 1.1.0 MINOR**，向后兼容）；② `session_state_view.schema.json` 同步（若字段落 `/state` 而非内嵌 terminal，二选一，不得双写）；③ 生产端（桥/核适配）填充；④ `validate_contract.py` 的不变量/夹具；⑤ `public/schema/terminal/CHANGELOG.md` + 根 `CHANGELOG.md`；⑥ 消费侧（模块12 域类型 + cherry hook）读取；⑦ 契约投影测试（合法带字段通过 / 非法类型拒绝） |
| owner 链 | **propose** = TX-1（V2 契约 owner，`test_reports/f701a/tx/contract/`）+ **桥/生产端 owner**（模块0 `u0_http_bridge` / Prokaryon 事件端口；1C 必须由其确认 seq 语义与可得性）**联合提案**；**approve** = 人类（s0601，`public/` 变更；GN-004 独立观察可作输入、非闸门）；**execute** = Geass（`public/` 唯一写者）；**consume** = 模块12 host owner + cherry host owner（只读新增） |
| 验收判据 | ① 契约套件：带字段合法载荷通过、错类型/越界拒绝（新增 2 类 fixture）；② 生产端：真实/受控载荷字段恒在（或按语义显式 null），至少覆盖 `completed/interrupted/failed` 三 reason；③ 消费门：P3（顺序重派）红→绿；P10（重叠 run 有 run 标识）可判 stale；④ 三方对账：`terminal.seq` / `run_start_seq` / 事件流原文一致（通道 B 或离线原文）；⑤ 全量回归：`validate_contract.py` 既有 11 合法 + 33 非法 fixture 不回归 |
| 回退 | 字段设计为可选；回退 = 删除字段并回 1.0.0（消费侧必须容忍缺失，否则算设计违约）；发布前保留 1.0.0 fixture 回归集 |
| 状态 | **NEEDS_HUMAN_APPROVAL**（s0601 MINOR） |

> 1C 的注意：`terminal_view.seq` 是 `integer|null`（`terminal_view.schema.json:120-126`）。若生产端允许 null，则比较必须显式落 `unknown`，不得把 null 当 0（否则 fail-open）。

### I-2｜D2 覆盖点是否允许改（`useClusterTerminalFacts` 合并处）

| 项 | 内容 |
|---|---|
| 要批什么 | 是否允许在 V2 fact → 最终投影的覆盖点引入 run 有效性门；门逻辑放哪一层 |
| 为什么必须 | E4：当前是裸合并；E10：文件在 f39 写面清单内但授权语境为 f39；模块12 域层是另一 owner 面。**INT 叶无写权** |
| 选项 2A（推荐） | 门纯函数落模块12 `src/domain/`（与 `terminalViewFact.ts` 同域、零 I/O；W15 §4.4 建议），cherry hook `:453-456` 改为门控合并（仅 `active-run` 覆盖）。**影响面**：模块12 domain 新文件 + `index.ts` 导出；cherry hook 合并点 + 测试。**优点**：单一纯函数可纯测、oracle 明确；**代价**：跨两个 owner 面 |
| 选项 2B | 门逻辑内联在 cherry hook（不动模块12）。**优点**：单 owner；**代价**：与模块12 域层各一份逻辑（漂移风险），纯函数测试被 React hook 包裹难纯测 |
| 选项 2C | 不改（维持裸合并）。登记 D2 为已知缺陷 |
| 不批准时默认 | **2C**：不实施门；P3 类缺陷持续存在（旧 run fact 压制新 run）。**注意**：这不是"安全默认"，而是**已知缺陷延续**——必须显式登记，不得写成残余可接受 |
| owner 链 | ① `cherry-studio-v1.9/.../useClusterTerminalFacts.ts` / `terminalFacts.ts` 属 cherry **K 组 f39 写面**（`cherry-write-surface.md:30`），需 **f39 owner 承接**（或人类新的单次列名授权）；② 模块12 `src/domain/**` 需 **模块12 host owner**；③ INT 只出设计/判据，不写码 |
| 影响面 | 模块12 公共导出面（新增纯函数，向后兼容）；cherry hook 返回形状**不变**（`ClusterTerminalFacts`），只改"哪些 V2 fact 可进投影"；既有 f39 路径不动（V2 为空时行为完全不变，`:454` 早返回） |
| 验收判据 | ① P3 红先证：**当前实现**跑 P3 得 FAIL（有区分力，非符号缺失）；② 加门后 P3 PASS；③ P1/P2/P5/P6/P8/P9/P12 全表；④ P4/P11 标 `UNDECIDABLE`、不得写 PASS；⑤ 回归：f39 `terminalFacts` 既有用例 + hook 既有用例 + 模块12 domain 用例全绿，数字记录；⑥ 触发：run 证据变化必须引起重算（现状 shared 模式不订阅 facts 变化，`useClusterTerminalFacts.ts:244-247`、store 桶变通知 W15 §4.4-4）——**该修复属本项范围**，否则门会滞后 |
| 回退 | 合并点改回裸合并（单行 diff）；门函数保留但不调用（或整文件回滚）；模块12 新导出删除 |
| 状态 | **NEEDS_HUMAN_APPROVAL**（owner 承接 / 写面归属；非契约） |

### I-3｜completed 映射 A/B（默认 B）

| 项 | 内容 |
|---|---|
| 要批什么 | 本波次是否把 V2 `reason=completed` 映射为 UI「完成」 |
| 现状（证据） | E6：模块12 显式 `fact_withheld:reason:completed`（`:14-17`、`:117-124`）；f39 值域只有 `cancelled|failed`（E5 `:17`）；"完成"已由 `deriveNodeActivity(runState='succeeded')` 派生（f39 spec §2.0.3） |
| 选项 A | 映射 → 需扩值域/文案/6 处消费面 + 双源仲裁；**高影响、语义增值有限**（W15 §三-A 全文） |
| 选项 B | 继续 withheld（**默认**）：零变更、单一真相源；代价 = 放弃一个已确认 V2 信号 |
| 不批准时默认 | **B**（维持现状；不需任何批准即可继续） |
| 批准 A 时附加要求 | 先给消费者行为矩阵 + 双源仲裁定义 + 回滚；优先**独立 completion 通道**（不扩终止事实值域）；人类 `[V]`（可见语义变化） |
| owner 链 | INT owner（范围）→ 产品 owner（语义）→ UI owner（模块12 host + cherry host，实现）→ 人类 `[V]` |
| 验收（若 A） | 6 处消费面行为矩阵逐条机判；`runState=succeeded` 与 completed fact 不冲突（仲裁可复算）；导出/归档样例；A/B 对照 |
| 回退（若 A） | 值域扩展向后兼容（旧持久 fact 无 completed 时行为不变） |
| 状态 | **awaiting_human（默认 B 即当前事实；不阻塞其它项）** |

### I-4｜极性 A / A′（门语义，实施前置）

| 项 | 内容 |
|---|---|
| 要批什么 | `unknown` / `no-run` 时"是否覆盖当前投影"的极性 |
| 选项 A | 仅 `active-run` 可覆盖；`unknown/no-run` 一律 withheld（任务口径）。**风险**：若 terminal 会话立即离开 `/active`，已终止会话会回落为"运行中"（假运行）。该风险依赖 **S4**（`/active` terminal 消失时序），S4 = `UNDECIDABLE`（W14 矩阵 `:75-82`；W15 §五） |
| 选项 A′（**本轮推荐默认**） | `unknown` 仅在"存在当前 run 正证据"时 withheld，否则沿用 legacy 展示（等价 B 的窄化版）。**优点**：**不依赖未观测的 S4**，仍能修 P3（P3 有正证据：`endedAt < runStart` ⇒ stale）；**残余**：重叠 run 仍可能被旧 fact 压制（P11） |
| 为什么不直接采 A | A 的正确性依赖一条**尚未观测**的时序假设（S4）。在 S4 未观测前实施 A = 把未验证假设写进产品行为（违反 popper-sword：无证据不立项） |
| 不批准时默认 | **A′**（可实施、可回退；P3/P5/P6 可闭环，P10/P11 保持 UNDECIDABLE） |
| 若人类选 A | 必须先完成 S4 通道 B 观测并记录原文；S4 证明"terminal 立即离开 /active"则**禁止 A**，改用 A′ |
| owner 链 | INT owner（判据）+ UI owner（可见行为后果）+ 人类 `[V]`（可见语义） |
| 验收 | A′：P3 红→绿 + "无任何 run 证据的历史 fact"行为与现状一致（回归对照）；A：追加 S4 证据 + "terminal 会话不出现假运行"的机判 |
| 回退 | 极性为单点常量/分支；回退即切换分支 + 回归 |
| 状态 | **awaiting_human**（默认 A′，无需等待 S4） |

### I-5｜前置观测/标定（不构成"批准"，但构成"能否判定"）

| 缺口 | 影响 | 需要谁 | 当前状态 |
|---|---|---|---|
| S4 `/active` terminal 保留时序 | 决定 A 是否可行；影响"假运行"风险 | 通道 B（MDLT）owner | `UNDECIDABLE`（无 live 样本） |
| 跨时钟容差 `tolMs` | 时间门边界误判 | INT owner 测量 + f39/UI owner 采用 | `UNDECIDABLE`（无实测；未标定前只允许 `tolMs=0` + 边界标 `UNDECIDABLE`） |
| run 证据 → 重渲染 | 门滞后一帧/一轮 | cherry hooks owner | 设计缺口（可修，已并入 I-2 验收⑥） |

> 这三项**不阻塞 I-4 的 A′ 默认**；但会阻塞 A、以及任何"声称时间门 sound"的表述。

---

## 四、"无需 s0601 也能闭合"的边界（证据化结论）

**结论：可以闭合一个子集，但不能闭合 run 门的权威目标。**

### 4.1 可闭合子集（不依赖契约变更，仅依赖 I-2 写权 + I-4 极性）

| 用例 | 判据来源 | 是否需要 s0601 |
|---|---|---|
| P3 顺序重派（旧 run fact 不压制新 run） | f39 run 起点证据（`currentRunStartOf`）+ `endedAt < runStart` ⇒ stale | 否 |
| P5 观测到 `running/stopping` | `/state` 契约不变量：非 terminal 态强制 `terminal.confirmed=false`（`session_state_view.schema.json:225-259`） | 否 |
| P6 同轮复确认 | `state='terminal' ∧ terminal.terminal_id === F.terminalId`（`session_state_view.schema.json:164-199`） | 否 |
| P8 已 superseded | `fact.supersededAt`（E5 `:96`） | 否 |
| P12 同 key 新 terminal_id | 既有 `mergeV2Facts` 覆盖语义（E3 邻域 `:139-152`） | 否 |

### 4.2 不可闭合（有证据的阻断）

| 用例 | 为什么必须 s0601 |
|---|---|
| P1/P10 runId 等价 / 不等 | `F.runId` 永远 null（E3），契约无字段（E1），无法夹带（E9）；侧门 `fencing_token` 不成立（E7 token 同一 run 内轮换） |
| P11 重叠 run（无 run 标识） | 时间门对重叠 run 非充分（W15 §4.3 反例），任何"`endedAt >= runStart` ⇒ active"都是启发式，不能称 sound |
| 迟到旧 fact（旧 run 终止事件在新 run 开始后才达） | 需 fact 自带 run 归属；ingest 时 stamp 当前 run = 伪造证据（W15 §4.4-5），必须由生产端在终止事实里携带 |
| `completed` 作为事实源 | 属产品语义（I-3），不是契约可解 |

### 4.3 明确的否决项（防"看起来能绕过"）

- **否决**：用 `fencing_token` 当 run 键（E7：同 holder acquire/renew 即 +1，同一 run 内多次轮换）。
- **否决**：在 payload 里塞 `run_id` 但不改 schema（E9：`additionalProperties:false`）。
- **否决**：在 ingest 时把当前 run 起点 stamp 进旧 fact（伪造归属）。
- **否决**：把 `/state.last_event_seq` 直接当 run 标识（它只能证明"终止后仍有事件"，不能证明"新 run 开始"）。

> 也就是说：**I-1 不批准 ⇒ run gate 只能停在 §4.1 子集**；任何把子集写成"run 门已闭合"的表述都不成立。

---

## 五、未自闭合声明与边界

1. 本文**不写** s0601 提案正文、不写 `.eureka/specs/**`、不改 `public/**`、不改任何产品代码、不改 `current-note.md`。
2. 本文**未跑** live / 通道 A / 通道 B / 红先证；所有判据为设计判据，**不得当证据**。
3. 本文**未更新** W15 设计文档：为避免跨波次写面冲突，W15 `INT_V2_RUN_GATE_DESIGN.md` 保持原状（其 §八 `DESIGN_ONLY` / `未实现` 声明仍有效）；本文件是其"待批准"段的**替代落点**，**不是批准结果**。
4. 所有项状态为 `awaiting_human` / `awaiting_owner`；**没有任何一项被本文批准**。
5. 本文未捕获本叶 `task_id`（未在自身返回中看到）→ `当前不可判定`，由拉起方捕获并登记（不伪造）。
6. 已知资料缺口：E11 依赖 W15 静态枚举（本轮未重跑测试）；S4 / `tolMs` 无实测；W16 未做消费者行为矩阵（I-3 选 A 时需补）。

---

## 六、复算（只读）

```powershell
# 1) 契约无 run 字段（期望 0 命中）——public/ 读取请用 Read/Grep 工具（本叶 shell 对 public/** 为 deny）
#    Grep pattern: run_id|run_started|runId|runStartedAt   path: public/schema/terminal

# 2) V2 fact run 维度为 null + 覆盖点无门
Select-String -Path cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\useClusterTerminalFacts.ts `
  -Pattern 'runStartedAt: null|runId: null|\.\.\.baseFacts, \.\.\.v2Facts'

# 3) f39 门存在（值域 + runId 优先 + fail-closed）
Select-String -Path cherry-studio-v1.9\src\renderer\src\services\subagent\terminalFacts.ts `
  -Pattern "TerminalFactState|isTerminalFactActiveForRun|currentRunId === factRunId|fail-closed"

# 4) fencing_token 不是 run 键（同 run 内轮换）
Select-String -Path modules\模块i_EurekaProkaryon\event\lease.py -Pattern 'new_token = .*\+ 1|同 holder 重复 acquire'
Select-String -Path modules\模块i_EurekaProkaryon\session\execution.py -Pattern '_maybe_renew_locked|_ensure_lease_locked'

# 5) 契约已落盘 1.0.0（修正"草案"理解）—— public/ 用 Read 工具读
#    public/schema/terminal/CHANGELOG.md:1-11

# 6) D2 文件在 cherry 受控写面清单（K 组）
Select-String -Path .trae\specs\s5-finalization\cherry-write-surface.md -Pattern 'useClusterTerminalFacts'
```

---

## 七、待人工回填（owner / 人类）

| 项 | 回复落点（建议） | 状态 |
|---|---|---|
| I-0 描述校正 | 本目录 `OWNER_DECISIONS_W16.md`（由 owner/主线程写） | awaiting_human |
| I-1 契约字段（1A/1B/1C/1D） | 同上 + TX-1 s0601 草案 | NEEDS_HUMAN_APPROVAL |
| I-2 D2 写权承接（2A/2B/2C） | 同上 + f39 owner / 模块12 owner 签认 | NEEDS_HUMAN_APPROVAL |
| I-3 completed（A/B） | 同上（默认 B 生效） | awaiting_human |
| I-4 极性（A/A′） | 同上（默认 A′） | awaiting_human |
| I-5 S4 / tolMs | 通道 B 报告 + 标定记录 | UNDECIDABLE |
