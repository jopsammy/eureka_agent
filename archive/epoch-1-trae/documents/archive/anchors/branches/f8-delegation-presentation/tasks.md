---
支线任务: f8-delegation-presentation
文档: tasks（批次 / subagent 台账 / 闭合判据）
状态: 规划中
依赖: spec.md §四不变量（I1-I5）、§五方案（规则 1-4）
---

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩场景必须完整保留。

# f8 委派呈现重构 —— 任务分解

## 一、任务清单

| Task | 内容 | 依赖 | 闭合判据（预定义，可复算） |
|---|---|---|---|
| **T1** | 规则 1：折叠判据换源——`ToolBlockGroup` 只收工具/思考，**永不收纳委派**；委派改由委派组承载（本 Task 只做"不进去"这一半） | 无 | ① `groupCompletedExecutionBlocks` 对任意含 SUBAGENT 的输入，输出中 SUBAGENT **不在任何折叠数组内**；② 新增 **I1 顺序无关不变量用例**（尾随/中间/交叉三种排列全通过）；③ 权威 project 全量零失败 |
| **T2** | 规则 2：归属键贯通——委派块携带 `delegationId` + `parentDelegationId`（来源：事件 `childSessionId`/`parentSessionId`），贯穿「事件 → 块 → store → 渲染」 | 无（与 T1 不同文件，可平行） | ① 新建委派块时字段非空（有归属时）／显式 `null`（无归属时**不得丢字段**）；② 单测覆盖"有归属/无归属"两路；③ 权威 project 全量零失败 |
| **T3** | 规则 3：委派组——按归属分组渲染；标题计数 `委派 (N · M 运行中)`；**运行中不收起**（I5）；**全部完成后收成一行摘要**（保 s2-b 语义）；摘要行可展开、可**下钻**进只读详情；详情内委派**递归**同构（I2） | T1、T2 | ① I5：运行态委派在 DOM 可见（非收起）；② I3：主线行数与委派总数**不呈线性**（同级 M 个 → 主线仅 1 行摘要）；③ I2：2 层嵌套可下钻到叶子；④ 权威 project 全量零失败 |
| **T4** | 规则 4：三态（成功/失败/取消）+ **未归属占位**显式可见（I4） | T3 | ① 四态各有可见标记，单测覆盖；② 未归属**不隐藏**（占位呈现） |
| **T5** | 对抗用例资产化：N 层 × M 并行（如 3×3）+ 顺序排列组合 + 三态，入库为**永久回归资产** | T3、T4 | ① 用例覆盖 I1/I2/I3/I4；② 全量零失败；③ 用例带窗口/常量标定注释（若有） |
| **T6** | 规范修订留痕（spec §八）：s2-b A-① 歧义明确化 + T2「尾随延伸」「ToolBlockGroup SUBAGENT 分支」登记为**被取代** | T3 | ① 修订经 s0601 式流程或人类显式确认；② 修订文本写入 s2-b spec（或本支线引用）；③ **不得静默覆盖** |

## 二、批次与 [P] 并行组

| 批次 | [P]组 | 承接 | 说明（并行理由 / 冲突规避） |
|---|---|---|---|
| 批 1 | [P]1 | T1 ∥ T2 | T1 改 `Blocks/index.tsx`、`ToolBlockGroup.tsx`；T2 改 `subagentCallbacks.ts` + types + 事件字段——**不同文件**，可并行 |
| 批 2 | — | T3 | 依赖 T1+T2；改 `Blocks/*` + 疑似新建委派组组件 + `AgentSessionMessages`（与批 1 同文件区，故**串行**） |
| 批 3 | [P]2 | T4 ∥ T5 | T4 改渲染分支与状态标记；T5 新增测试文件——不同文件 |
| 批 4 | — | T6 | 文档层，串行收口 |

> 上限：单批 ≤2（`MAX_PARALLEL_PER_BATCH`）；同文件冲突必须同 subagent 承接。

## 三、subagent 执行台账（rules-0 §四-11）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| 批1-T1 | [P]1 | parallel-sub-agent | 折叠判据换源 + I1 不变量用例 | **缺失**（Task 未返回标识） | 本档 §五 + `20260914_模块8_折叠判据换源.md` | 文件级还原 `Blocks/index.tsx`/`ToolBlockGroup.tsx`（SHA256） | **已完成（待 GN-004）** |
| 批1-T2 | [P]1 | parallel-sub-agent | 归属键贯通 + 双路单测 | **缺失**（同上） | 本档 §五 + `20260914_模块8_委派归属键贯通.md` | 文件级还原 4 文件（SHA256） | **已完成（待 GN-004）** |
| 批2-T3 | — | parallel-sub-agent | 委派组（计数/收起/摘要/下钻/递归） | **缺失**（Task 未返回标识） | 本档 §五 + `20260914_模块8_委派组呈现.md` | 文件级还原 `index.tsx`/`SubagentBlock.tsx`（SHA256 `4CF48822…`/`943032D9…`） | **已完成（GN-004 CAUTION-PASS）** |
| 批3-T4 | [P]2 | parallel-sub-agent | 三态 + 未归属占位 | **缺失**（同上） | 本档 §五 + `20260914_模块8_委派三态显式.md` | 文件级还原 3 TS + 3 i18n（SHA256） | **已完成（待 GN-004 交付前）** |
| 批3-T5 | [P]2 | parallel-sub-agent | N×M 对抗用例资产 | **缺失**（同上） | 本档 §五 + `20260914_模块8_委派对抗用例资产.md` | 删除 2 个新增用例文件即可 | **已完成（待 GN-004 交付前）** |
| 批4-T6 | — | 主线程（非subagent） | 规范修订留痕 | 主线程（非subagent） | s2-b spec + 本档 §五 | — | **已完成** |
| 收口审查 | — | GN-004 | 独立审查（每关键检查点 + 交付前） | 待回填 | note 审查记录区 | — | 待启动 |

## 四、下发给每个 subagent 的硬性纪律（模板）

1. **先写 rules-6 变更文档再改码**（`YYYYMMDD_模块N_变更简述.md`），status 推进并填最终结果；三段交接的"交接状态"用**三值词汇**（已闭合/未闭合/当前不可判定）。
2. **先红后绿 + 红归因锚三件套**（缺陷栈 / 日志行 / 状态前快照）；无红不得进绿。
3. **不得放宽既有断言**；须改按 Guardrail ⑥ 论证必然连带。不得手写镜像 mock。
4. **不得触碰** `public/`、`.trae/rules/`；`EurekaAgentService.ts` 内的临时探针 `probeEvent`（人类裁定保留至复验后）**不得删除**。
5. **测试**：以仓库**权威 project**（`renderer-browser`）为准；**禁止**把 jsdom `renderer`（AGENTS.md §4.8 记载的 React-19 双实例缺陷）数字当闸门证据（批 2 曾因此触发 `[SOFT_BLOCK]`）。
6. **s0402**：闸门 1（单测）必须全绿并给数字；闸门 2（E2E）无条件则如实登记"未跑"。
7. 非 git：改前记录改动文件与关键行原状（SHA256）到变更文档"回退"节。
8. **不重启 dev**（Vite 5173 / 主进程 23334 / CDP 9222 在运行）。

## 五、施工结果回填（批 1，2026-09-14 18:2x）

**T1（折叠判据换源 + I1）—— 技术闭合**
- 改动：`Blocks/index.tsx` L96-97 新增类型谓词 `isDelegationBlock`；**L140-168 核心修复**——折叠成员判据由「连续下标区间」改为「**块类型**」（折叠区间内按 SUBAGENT 切分）；`ToolBlockGroup.tsx` L372-377 仅加「**被取代**」登记注释（行为零变更）。
- I1 用例：**表驱动 7 种排列 × 2 级断言**（+ 真实 Chromium DOM）。先红 = `[tool, subagent, tool, main_text]` 与 `[tool, subagent, tool, subagent, main_text]` **FAIL×2**（`grouped = [blk-tool-d1, blk-subagent, blk-tool-d2] | blk-main: expected true to be false`；DOM `delegated-block` 期望 1 实得 0）→ 转绿 `17 passed`；缩合修复后 `grouped = [[tool], subagent, [tool], main_text]`（SUBAGENT 恒为顶层元素）。
- `ToolBlockGroup` SUBAGENT 分支处置 = **保留 + 标记不再使用**（依据：删则既有"机制锚"用例失效、且误入时仍可渲染符合 I4）。
- 数字：权威 project `renderer-browser` 改前 15 文件/85 passed → 改后 16 文件/105 passed/0 failed；**其中 +1 文件/+6 tests 归并行 T2**，T1 净变化 = 同 15 文件、85 → **99 passed**、零失败。TS 5 条既有噪声不变、改动文件零新增。s0402 闸门 1 绿、闸门 2 未跑（如实）。

**T2（归属键贯通）—— 技术闭合**
- 勘察：链路「事件→透传→分发→建块」骨架**原本已存在**；**唯一断点在建块末端**——`childSessionId` 在无归属输入下为 `undefined`（缺字段语义）而非 `null`，且类型层不允许 `null` ⇒ 下游无法用"字段存在且为 null"判未归属（违反 I4）。
- 决策：**复用**既有 `childSessionId`（≡ `delegationId`）/ `parentSessionId`（≡ `parentDelegationId`），**不新增同义字段**（避免双真相源）。
- 改动：`create.ts` L318-360（新增 `toOwnershipKey` 归一化：非空串→原值；`undefined`/`null`/`''`→`null`）；`newMessage.ts` L170-179（类型放宽为 `string | null`）；`subagentCallbacks.ts` L25-28/L107-108/L140；`vitest.config.ts` L98-99（include +1）；新增 `SubagentOwnershipKeys.test.ts`（6 用例）。
- 红→绿：`4 failed | 2 passed` → `6 passed`；全量 16 文件 **105 passed / 0 failed**；有归属/无归属两路均有断言。
- 未闭合：s0402 闸门 2/3 未跑；"有父无子"是否算归属交 T3 界定。

**⚠️ 并行数字纠缠（已登记）**：T1 与 T2 同批并行，T2 改了 `vitest.config.ts`（include）并新增测试文件，导致全量数字不可直接归因；**T1 报告已自行分离**（净变化 85→99）。GN-004 须核验该分离是否成立。

### 5.1 GN-004 批1 结论（2026-09-14 18:3x）

**CAUTION-PASS，无 `[SOFT_BLOCK]`**。独立复跑 `16 文件 / 105 passed`；**数字分离成立**（独立推算：include 17 条中 1 条文件不存在 ⇒ 实际 16 文件；基线 85 = 99 − I1 结构数 14）；两处消融**真红**（T1 摘判据 → `4 failed`；T2 摘归一化 → `2 failed`，再摘调用点 `?? null` → `4 failed`）并**SHA256 逐字节还原**；未误用 jsdom。
观察项：O-1 note 未同步（已由主线程补写）；**O-2 spec 规则1 字面两义**（人类已裁定：对齐现状收窄，见 spec §五规则1 注）；O-4 `ToolBlockGroup` SUBAGENT 分支**生产不可达**（待 T6 定去留）；O-3/O-5/O-6（低）。

### 5.2 批2（T3）结果 + GN-004 结论（2026-09-14 19:xx）

**T3 技术闭合**：新增 `DelegationGroup.tsx`（计数 `委派 (N · M 运行中)`、运行态默认展开、完成态收一行摘要、条目复用 `SubagentBlock`）；`groupDelegations` 纯函数按**归属**分组（不依赖顺序）；下钻复用既有 `NAVIGATE_SUBAGENT → AgentChat → AgentSessionMessages` 只读管道，未另造详情。红 `8 failed | 17 passed` → 绿 `25 passed`；全量 **105 → 113 passed**；消融承重 + SHA256 还原。
**GN-004 结论：CAUTION-PASS，无 `[SOFT_BLOCK]`**。独立实测：**收敛态行数恒 1**（I3 达标）；**运行态行数 = M+1（线性）** ⇒ 与 checklist M3 字面冲突，**人类裁定：运行态维持展开**，M3 字面已收窄为"只约束收敛态"（见 checklist M3）。另指出：I2 当时为**推断**（非端到端，交 T5）；失败态被收成"已完成"文案（归 T4）；note 未同步（已补）。

### 5.3 批3（T4 ∥ T5）结果（2026-09-14 20:xx）

**T4（三态 + 未归属显式）**：失败徽标置于**组表头**（收起态亦渲染）；摘要三分支（`groupSummary` / `groupSummaryMixed`）；未归属标签 + `data-delegation-unattributed`；新增 `data-delegation-done/failed`。红 `3 failed | 27 passed` → 绿 `30 passed`；全量 **113 → 118 passed**；消融承重；同文件编辑全程串行 + TS/全量/SHA256 三重校验无残留。
**事实结论（登记，未在 UI 伪造区分）**：`MessageBlockStatus` **无 `CANCELED`**，人类中止经桥接落 `execution_failed` ⇒ **取消与失败在数据层不可区分**；三分须先做跨层结构变更（新增取消态 + 契约 + 消费 abort 语义），**属奠基性权衡，待人类裁定**。
**T5（N×M 对抗用例资产）**：新增 2 个用例文件共 **16 条**（15 受控 + 1 **端到端**）：I3 收敛态行数恒 1（2×2/3×3/M=5）、I5 运行态展开、I1 顺序排列扩展、I4 三态/未归属（含**嵌套层 L2 收起态可见失败**）、**I2 端到端逐层真实导航（L1→child-D1→L2→child-E1→L3）**。消融 `ABLATION-TEMP-F8T5` → `16 failed`（承重）；SHA256 校验既有用例文件**未变（断言零放宽）**。全量 **118 → 134 passed / 0 failed**。
**T5 未闭合（如实）**：端到端仅驱动**一条分支**到叶子（其余同级仅断言"下钻入口在场"，逐条驱动会过饱和）；`MessageGroup` 被直接渲染真 `MessageContent`（布局层未真实挂载）；child session 核数据源为替身（真实 HTTP = 红线 R6，交人类活测）。

### 5.5 GN-004 交付前审查结论（2026-09-14 20:xx）—— CAUTION-PASS，无 `[SOFT_BLOCK]`

独立复跑：权威 project **18 文件 / 134 passed / 0 failed**；T4 目标 30 passed、T5 目标 16 passed。两处消融（T4 去 failed 维 → `3 failed`；T5 直通 `groupDelegations` → `16 failed`）**真红**，**SHA256 逐字节还原**；**I4 收起态可见失败**（自建探针 5 场景全通过，含"运行中含失败""全失败"两边界**均未把失败说成已完成**）；**I2 端到端为真**（真组件链路，仅 child session 核数据源为替身，替身未镜像实现）；**T6 修订如实、无静默覆盖**（s2-b 原记录逐段保留）。

**须人类裁定（HIGH O-1）**：T4 把「取消」**合并计入失败**（因渲染层数据面不可区分），而人类此前裁定为"T4 做**独立**标记" ⇒ **存在偏差**，已如实登记；**待裁定**。⚠️ 同时对 T4 的闭合表述**纠偏**：其"取消维"应记为**未闭合**（原三段交接"判据①满足"与此冲突，已在 spec §十 与本节纠正）。
**须修正（已修）**：HIGH O-2（f8 spec frontmatter / §九 / §十 陈旧，已回填）。
**MEDIUM**：O-3（"取消不可区分"须限定为**渲染层**面）；O-4（A-6「运行中含失败」行为正确但**无永久用例**，见 spec §十.5）。
**LOW**：O-5/O-6/O-7/O-8（措辞与留痕粒度）。

### 5.6 f8 交付态（截至 2026-09-14 20:xx）

- 代码与用例资产**已交付**：`renderer-browser` **18 文件 / 134 passed / 0 failed**；I1-I5 不变量全部资产化（含 1 条端到端逐层导航）。
- **未闭合**：端到端活测未复验（含红线 R6）／s0402 闸门 2/3 未跑／**块合并非原子（读-改-写）+ 通用整块 bulkPut 路径理论上可覆盖 `failureReason`**（见 §5.9 与 spec §十.1 残余项）。
- **已闭合**：`ToolBlockGroup` 死码（裁定=删除+退休用例，已执行）；**中止副标已落地**（见 §5.9）。

### 5.10 收口批（三）：块写入字段级幂等改造（2026-09-14 23:4x）

**人类指导原则**：「这个改动应该是另一种意义的**幂等性设计考虑**。批准。最终我的意图就是**处处幂等**。」

**结果**：新增原语 `persistDelegationBlockFields(blockId, fields, fallback?)`（`db.message_blocks.update(id, fields)` 字段级浅合并；**仅 `updated===0 && fallback` 才兜底 `put`**）。两站点改为**只写自有字段**：生产者 `{failureReason}`、自愈收口 `{status, decision}`（`metadata.topicId` 仅兜底 upsert 用）。
- **红→绿**：交错场景 `4 failed | 12 passed` → 两目标文件 `16 passed`；全量权威 project **144 → 150 passed / 0 failed（20 文件）**。
- **幂等断言**：N=3 重复写同值 ⇒ 记录值稳定、记录数不变、**零整块写入**（`put`/`bulkPut` 均 0）。
- **消融**：改回 `get+bulkPut(整块)` → `6 failed`（交错真红 `expected undefined to be 'human_aborted'`）；SHA256 逐字节还原。
- **GN-004（CAUTION-PASS，无 SOFT_BLOCK）**：原语语义与"字段子集不相交"**独立核验成立**（属**原语层消除**、非缩小窗口）；Dexie 桩忠实（`update` 即字段级浅合并）；**断言迁移为等价/强化**（消融时该文件亦转红 ⇒ 承重）；f8 既有 6 个文件哈希零变化；`ABLATION` 0 命中。
- **HIGH 观察项（已收口，见 §5.11）**：**"处处幂等"已按人类判据收口** —— ① `subagentCallbacks.persistSubagentBlock` 与 ② `useSessionMergeMapReconcile` **已改字段级**；③ 普通聊天持久化**经人类裁定排除**（会话自身 id 即唯一所有者，不适用多所有权判据）。

### 5.11 收口批（四）：委派流程内"处处幂等"收口（2026-09-14 23:5x）+ 回 T17 与暂停登记

**人类判据**：「一条记录若有**多个所有者**（多处以不同目的写它），则**必须字段级写**；单一所有者允许整块写。」

**结果（①②已收口）**：
- ① `subagentCallbacks.ts`：新增 `persistSubagentBlockCreated`（**`put` = create**，调用点 placeholder/新建两处）+ `persistSubagentBlockFinished`（**只写 `{status, anchorPath, decision}`**，复用字段级原语）。start 用 `put` 的合理性经 GN-004 独立核验：重复 start 由 `findBlockIdByRef` 拦截、id 为 fresh uuid ⇒ 创建时刻无他人字段可覆盖。
- ② `useSessionMergeMapReconcile.ts`：整块 `bulkPut` → **只写 `metadata`** 的字段级更新，启动 once 语义不变。
- ③ **排除**（人类裁定，不再列为待办/风险）。
- 红→绿：交错与 N=3 幂等均真红（`expected undefined to be 'human_aborted'`、`bulkPut` 被调 3 次）→ 绿；全量权威 project **150 → 155 passed / 0 failed（22 文件）**。
- **GN-004（CAUTION-PASS，无 SOFT_BLOCK）**：字段级独立核验成立（**原语层消除**而非缩小窗口）；替身忠实未镜像实现；消融真红 + **SHA256 逐字节还原**；`SubagentOwnershipKeys.test.ts` 改动判定为**桩面适配（非放宽）**（断言集合本就无 db 写入断言）；`placeholder` 分支"报成功未落盘"事件经 grep + `tsc` 独立复核**确已修复**；③ 未触碰；`ABLATION`=0。

**⚠️ 回 T17 与暂停登记（人类指示）**：f8 收口完成（可视为**有条件闭合**：s0402 闸门 2/3 未跑、端到端活测未复验——沿用既有登记口径）。**现回 T17（场① 案①-1 端到端活测复验）**；**但记录暂停**——**人类拟插入一个新的支线任务并需提前先做**，故 T17 复验暂不启动，等待人类给出新支线任务定义。

### 5.9 收口批（二）：中止副标落地（2026-09-14 23:xx）

**结果**：`SubagentMessageBlock.failureReason?: 'error' | 'human_aborted'` + 生产者 `services/delegationAbort.ts`（严格判据，读不到即不写不显示）+ `SubagentBlock` FAILED 分支副标 + i18n 三语 + 注册 `DelegationAbortBadge.test.tsx`。
- **红→绿**：`1 failed | 4 passed` → 单文件 **10 passed**；全量权威 project **134 → 144 passed / 0 failed（19 文件）**。
- **竞态/持久化**：生产者挂停 IPC 的 `.then`（主进程 `await coordinator.stop` ⇒ 结算恒在其前）；块写入改 `get-latest + merge`。
- **GN-004 独立核验（CAUTION-PASS，无 SOFT_BLOCK）**：抗伪造判据**承重**（放宽判据 → 负例转红"spy 被调用 1 次"）；await 链**逐跳核验成立**（renderer→preload→IPC→main→coordinator）；三处消融真红 + SHA256 逐字节还原；f8 既有 4 个用例文件 mtime 早于本轮窗口 ⇒ 零编辑零放宽；`ABLATION` 全仓 0 命中。
- **残余（MEDIUM，待裁定）**：双侧 `get+merge` **非原子**（文档原表述强于实现保证）；`DexieMessageDataSource.updateMessageAndBlocks:153` / `appendMessage:82` 为整块 `bulkPut`，理论可覆盖该字段。建议改 Dexie 局部 `update(id, {...})` + 措辞收紧为"主序下不抹掉"。

### 5.8 收口批结果（2026-09-14 22:xx）—— 死码清除 + 中止副标

**裁定 1（死码：删除 + 退休用例）—— 已闭合**
- 删除：`ToolBlockGroup.tsx` 的 SUBAGENT 渲染分支（原 L372-386）+ 未使用的 `import SubagentBlock`（原 L22），原位留 3 行终止说明；退休：`ExecutionGroupSubagentVisibility.test.tsx` 的「机制锚：ToolBlockGroup 默认收起语义」用例（原 L204-219）+ 未使用 `import ToolBlockGroup`。
- **先红**（仅摘死分支、不退休用例）：目标文件 `1 failed | 29 passed (30)`（`机制锚…展开表头后出现 → expected 1 to be 0`）；**装回分支** → `30 passed`（双向证实"唯一通过路径 = 该死分支"）。
- 绿：目标 **29 passed**；全量 **134 → 133 passed / 0 failed**（−1 = 退休用例，其余零回归）；TS 零新增；SHA256 三重校验。
- **GN-004 独立核验**：死分支**确为生产不可达**（`index.tsx` 的 `isDelegationBlock` 切分 + `groupSimilarBlocks` 不并入数组 + `ToolBlockGroup` 仅 2 处生产调用点）；**Guardrail ⑥ 必然连带成立**（被测行为已不存在、唯一通过路径、覆盖由 I1 七排列 + T5 承接、其余断言零触碰）⇒ **非放宽**。

**裁定 2（中止副标）—— 未落地，已显式登记（拒绝伪造）**
- 勘察结论：中止语义源存在（`ChildSessionCoordinator.ts` L21-26/L196 `reason: 'error' | 'human_aborted'`）且 `getGovernanceChildLifecycle` **已在 preload 暴露**，但**渲染层零消费者**、`SubagentMessageBlock` **无 `failureReason` 字段** ⇒ **无法在不伪造的前提下落地副标**。
- 技术顾虑经 GN-004 独立证实属实：① 时序竞态（协调器结算晚于 Madoka 驱动的块收口）⇒ 一次性读取可能命中 `stopping/unknown`；② 持久化差异（协调器 `states` 仅内存态 vs 块持久化 Dexie）⇒ 副标会"有时在有时不在"。
- 措辞更正（GN-004 O-3）：应表述为"**无现成消费点 + 无承载字段**"，而非"信号不可得"。

**GN-004 收口审查结论**：**CAUTION-PASS，对本次改动无 `[SOFT_BLOCK]`**；但提出 **HIGH O-1**（审查起始态 ≠ 交付声称的定稿态，含消融脚手架残留）——**归因与是否升级 `[SOFT_BLOCK]` 交人类裁定**；GN-004 已自行还原至定稿态并复跑 133 passed。

### 5.7 T6 规范修订留痕（主线程执行，2026-09-14 20:xx）

已写入 [s2-b spec](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/spec.md) 末尾「f8 支线修订（2026-09-14）」节：明确 A-①「完成后收起为一行」= **委派组自身收成一行摘要（保留可展开）**；登记 T2 的「尾随延伸」与「`ToolBlockGroup` SUBAGENT 分支」**被规则 1 取代**（前者因**并行/嵌套下顺序启发式不可靠**，后者因委派不再进该组）；**不得静默覆盖**。
