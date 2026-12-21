# P2 · FV-2 `unknown→running` 契约补齐——s0601 补丁草案（p2_fv2_contract_patch_draft.md）

> **锚位**：f24 包圆攻坚批 · 契约缺口 **P2**（[close_gap_ledger.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/close_gap_ledger.md) §五 P2 / §一 A-CG-10）。
> **定位**：s0601 补丁**草案**——只描述「改什么、改成什么、谁受影响、怎么同步、怎么回退」；**不含任何 `public/` 写入动作**（写入只能经治理通道 Geass；上交动作留主线程）。
> **触发依据**：2026-10-13 人类口径「保持红 = 活账，待 s0601 专项」（[F20 主档](file:///d:/eureka_agent/.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md) §五-2）→ 2026-10-18 人类裁定「立 s0601 补契约」。
> **状态**：草案已完成（2026-10-19）——**实施批 = 未开始**（阻断于人类批准）；FV-2 测试 = **保持红**（活账，实施批翻转）。
> **配套件**：[`p2_fv2_patch_fragment.json`](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_patch_fragment.json)（可直接并入 schema 的片段）；[`.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md`](file:///d:/eureka_agent/.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md) §五（草案收录与指针）。

---

## 〇、摘要

给 `subagent_state.schema.json` 转移表**追加**一条 `unknown→running` 合法边（add-only，`1.0.0 → 1.1.0` MINOR）；**三镜像同批同步**（渲染 `subagentState.ts` / 主进程 `channels/subagentState.ts` / U0 `u0_subagent_state.py`）+ 渲染/U0 的 `driveTo` 终态守卫白名单扩 `running`；FV-2a/2b 双红转绿；既有终态不可逆语义、状态枚举、派生投影**零变化**。

---

## 一、现状条文定位（正本 + 三镜像 + 测试）

### 1.1 正本（唯一真相源；本草案只读引用，未改动）

**文件**：`public/schema/subagent/subagent_state.schema.json`（`@version 1.0.0`，SB0① 2026-10-01 首冻）。

| 位置（行/JSON 路径） | 原文引用（2026-10-19 实读） |
|---|---|
| L43-60 `properties.transitions.default` | 合法转移表数组（11 条；「default 即权威转移表（冻结值）」，表外转移 = 非法，fail-loud） |
| **L58 `transitions.default[10]`（缺口所在）** | `{ "from": ["unknown"], "to": ["succeeded", "failed", "cancelled"], "note": "unknown 为唯一可逆终态；获新证据允许重新结算。" }` — **`to` 集不含 `running`** |
| L5 `description` | 「…任意非终态→unknown（证据不足时显式结算；不得默认成 succeeded/failed）；**unknown 为唯一可逆终态（获新证据时允许重新结算为 succeeded/failed/cancelled）**；succeeded/failed/cancelled 终态不可逆。…」+ `@version 1.0.0（2026-10-01 SB0① 首轮冻结）` |
| L6 `$comment` | 「@version 1.0.0（2026-10-01 SB0① f14 子会话契约首冻）。consumers：…」 |
| L33 / L77 | 「其中 unknown 为唯一可逆终态」/「unknown = 证据不足时的显式终态（一等值，非缺省兜底），且为唯一可逆终态」 |

### 1.2 三镜像定位（漂移守护对象）

| 镜像 | 文件 | 位置 / 原文 |
|---|---|---|
| 渲染层 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | **L77-93 `TRANSITIONS`**（L92 = `{ from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'], note: '…' }`）；L117-131 `isLegalTransition`；**L464-488 `driveTo`**（L467-474 终态守卫：`unknown && to ∈ {succeeded, failed, cancelled}` 才放行，否则 `return cur` 静默 no-op）；L504-508 `ingestMadokaStatus`；L510-524 `reopenMadokaStatus`（F20 批4 绕行原语，注释自陈「契约未授权」） |
| 主进程 | `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts` | **L57-69 `TRANSITIONS`**（L68 = `{ from: ['unknown'], to: ['succeeded', 'failed', 'cancelled'] }`）；L137-160 `isLegalPath`；L166-178 `assertChildLifecycleLegal`（运行期消费方 = `ChildSessionCoordinator.ts:115`） |
| U0 桥侧 | `modules/模块0_核适配层/u0_subagent_state.py` | **L83-95 `TRANSITIONS`**（L94 = `{"from": ["unknown"], "to": ["succeeded", "failed", "cancelled"]}`）；L118-140 `is_legal_transition`；**L357-374 `drive_to`**（L362-366 同款终态守卫） |

### 1.3 活账与证据

- **FV-2 测试（有意红）**：`cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts`——FV-2a `isLegalTransition('unknown','running')` 实际 `false`（期望 true）；FV-2b `ingestMadokaStatus('running')` 自 unknown 出发后记录仍 `unknown`（期望 running）。双红证据：`test_reports/f24/channelA/L1/L1-g-79.txt`（RC=1，2 failed）。
- 台账：[close_gap_ledger.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/close_gap_ledger.md) §一 A-CG-10（c 类·contract gate）、§五 P2。
- 根因链：[F20 主档](file:///d:/eureka_agent/.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md) §三 P0-B3（契约无该边 ⇒ 权威 running 注入静默 no-op ⇒ 委派区行投影恒 false）；[批4 渲染层修复批](file:///d:/eureka_agent/.trae/documents/20261013_模块8_F20批4渲染层修复批.md) §二.5（当时以 `reopenMadokaStatus` 绕行，契约级根修待 s0601；FV-2 保持红 = 活账）。

---

## 二、提议补丁（精确）

### 2.1 补丁 A（主体，add-only）：转移表追加一条

`properties.transitions.default` **末位追加**（现 L58 条目之后、L59 `]` 之前；L58 行尾补逗号）：

```json
{ "from": ["unknown"], "to": ["running"], "note": "未知态获新权威运行证据（内核 busy / Madoka running / 桥反查 running）时允许回运行态；succeeded/failed/cancelled 终态不可逆语义不变。" }
```

- 语义：**仅** `unknown` 源、**仅** `running` 目标；不改任何既有条目；不新增状态值（`states` 9 值冻结不变）；不引入 `failureKind`（目标非 failed）。
- 与既有条目分工：L58（unknown→succeeded/failed/cancelled）继续承载「终态重结算」；新条承载「获权威运行证据**回运行**」——两者并存、语义互不覆盖。

### 2.2 补丁 B（文本一致性，随批）：description / $comment 同步

| # | find（现状） | replace（补丁后） |
|---|---|---|
| B-1 | `@version 1.0.0（2026-10-01 SB0① 首轮冻结）`（description，L5） | `@version 1.1.0（2026-10-19 s0601 MINOR：补 unknown→running 回运行边；首冻 1.0.0 = 2026-10-01 SB0①）` |
| B-2 | `unknown 为唯一可逆终态（获新证据时允许重新结算为 succeeded/failed/cancelled）`（description，L5） | `unknown 为唯一可逆终态（获新证据时允许重新结算为 succeeded/failed/cancelled；获新权威运行证据时允许回运行为 running）` |
| B-3 | `@version 1.0.0（2026-10-01 SB0① f14 子会话契约首冻）`（`$comment`，L6） | `@version 1.1.0（2026-10-19 s0601 MINOR：补 unknown→running 回运行边；首冻 1.0.0 = 2026-10-01 SB0① f14 子会话契约首冻）` |

> L33 / L77 的「唯一可逆终态」表述**不改**——unknown 仍为唯一有出边的终态（可逆性定义不被本补丁改变），仅 L5 括号需补全枚举目标。版本日期以实际批准/写入日为准可微调。

### 2.3 补丁 C：CHANGELOG 四要素条目（`public/schema/subagent/CHANGELOG.md` 追加）

```md
| `subagent_state.schema.json` | **1.0.0 → 1.1.0（MINOR）** | 转移表追加 `unknown→running` 回运行边（add-only；未知态获新权威运行证据〔内核 busy / Madoka running / 桥反查 running〕时允许回运行态）；description/`$comment` 版本与 unknown 语义括号同步（重结算 + 回运行）。 | FV-2 契约缺口活账（F20 批4 B3 断点；2026-10-13 口径「保持红待 s0601」→ 2026-10-18 人类裁定「立 s0601 补契约」）：权威 running 注入在 unknown 态被静默 no-op，委派区行投影恒 false。语义自洽：「未判定」获新权威证据应可回运行态（F20 主档 §五 刀1③）。 | 三镜像同批同步（渲染 subagentState.ts / 主进程 channels/subagentState.ts / U0 u0_subagent_state.py）+ 渲染/U0 `driveTo` 终态守卫白名单扩 running；历史负向断言两处翻转（`subagentState.test.ts:119` / `test_u0_subagent_state.py:126`）；FV-2 双红转绿；终态不可逆语义零变化（仅 unknown 源、仅 running 目标）；无状态枚举/字段/其他边变更。 |
```

### 2.4 镜像同步（同批必做，否则漂移守护红）

| # | 文件 | 改动 |
|---|---|---|
| D-1 | 渲染 `subagentState.ts` | `TRANSITIONS` L92 后追加 `{ from: ['unknown'], to: ['running'], note: '（与契约同文）' },` |
| D-2 | 渲染 `subagentState.ts` | `driveTo` 守卫（L468-473）白名单扩 `'running'`：`if (cur.state === 'unknown' && (to === 'running' \|\| to === 'succeeded' \|\| to === 'failed' \|\| to === 'cancelled'))`；L467 注释同步（「允许重结算…，或回运行为 running」）。**备选（二选一）**：守卫改契约驱动 `cur.state === 'unknown' && isLegalTransition(cur.state, to)`——语义等价、去局部白名单，但改为「表驱动」范式改动；**推荐主案 = 白名单扩一项（最小 diff、易审）** |
| E-1 | 主进程 `channels/subagentState.ts` | `TRANSITIONS` L68 后追加 `{ from: ['unknown'], to: ['running'] },`（该镜像无 note 风格）。**无 driveTo**；`isLegalPath('unknown','running')` 自动变 true —— `assertChildLifecycleLegal('unknown','running')` 由 throw 变 pass；运行期 `ChildSessionCoordinator.transition` 自身 L112 `isTerminal`（含 unknown）先挡，**主侧无行为变化**（仅防伪守卫面收窄） |
| F-1 | U0 `u0_subagent_state.py` | `TRANSITIONS` L94 后追加 `{"from": ["unknown"], "to": ["running"]},` |
| F-2 | U0 `u0_subagent_state.py` | `drive_to` 守卫（L362-366）：`to in ("running", "succeeded", "failed", "cancelled")` |

> 渲染与 U0 的 `driveTo` 守卫**必须改**：只加表边不改守卫，`FV-2b` 仍红（守卫在表查询之前静默 return）；主进程无 driveTo 等价物，故只改表。

### 2.5 测试同步

| # | 测试 | 改动 | 性质 |
|---|---|---|---|
| G-1 | 渲染 `subagentState.test.ts` L115-120 | L119 `expect(isLegalTransition('unknown','running')).toBe(false)` → `toBe(true)`；标题改「unknown 为唯一可逆终态（unknown→succeeded/failed/cancelled/**running** 合法）」；建议同块补 `assertLegalTransition('unknown','running')` 不抛 | **必改**（旧负断言） |
| G-2 | U0 `test_u0_subagent_state.py` L121-126 | L126 `assertFalse(...)` → `assertTrue(...)`；方法名可改 `test_l3_unknown_revive_and_resettle` | **必改**（旧负断言） |
| H | `Fva2B3UnknownRunningEdge.test.ts` | **预期转绿**（不改也绿）；但其头部/用例标题「预期红」「转移表无该边」已过时 → 改判为「契约 1.1.0 边在场回归（原 B4-0 证伪资产转正）」；对照锚（unknown→succeeded 自检）保留——判据非恒真纪律不动 | 建议改（注释级） |
| I | 主测试 `subagentState.main.test.ts` | 建议在 `V3.4-主-b` 补 `expect(isLegalPath('unknown','running')).toBe(true)`（新边正例） | 可选加固 |

### 2.6 版本与分级

- **MINOR（`1.0.0 → 1.1.0`）**——依据 rules-3 §六：新增合法转移 = 扩大输入接受空间；无删除、无类型变更、无必填反转、无既有边语义修改（add-only）。
- 兼容性方向：此前 `unknown→running` 为 fail-loud 非法输入，补丁后合法 —— 属**有意放宽**（FV-2 就是要求它合法），非破坏性变更。

---

## 三、影响面

### 3.1 影响分级

| 级别 | 项 |
|---|---|
| **必须立即同步**（漏则红/分叉） | 三镜像表（D-1/E-1/F-1）+ 渲染/U0 守卫（D-2/F-2）+ 两处旧负断言（G-1/G-2）；drift 守护（渲染 L73-78 / 主 L61-65 / U0 D2 L59-69）以集合比较钉死，任一面漏同步即三处红 |
| **转绿**（活账销账） | FV-2a/2b（`L1-g-79.txt` 双红 → 双绿）；f24 台账 A-CG-10 / §五 P2；F20 残余①（「契约 unknown→running 边，待 s0601」）随之销账 |
| **可延后（不阻断转绿）** | ① 源码注释清理（渲染 `reopenMadokaStatus` L510-517、`subagentCallbacks.ts` L526-527/L612、`AgentChat.tsx` L498-499/L566、`useRunningDelegatedSessions.ts` L78-81 中「边未授权/活账」表述过时）；② 调用面简化（reopen 绕行 → 直 ingest，见 3.2）；③ 主测试正例 I |

### 3.2 消费方清单（grep 只读扫查，2026-10-19）

**谓词/表消费方**（全仓穷举）：

| 消费方 | 位置 | 关系 |
|---|---|---|
| 渲染本体 | `subagentState.ts` L117/L121/L381 | `isLegalTransition` / `TRANSITIONS`（含 `shortestTransitionPath`） |
| U0 本体 | `u0_subagent_state.py` L118/L126/L292 | 同上（Python） |
| 主本体 | `channels/subagentState.ts` L137-160 | `isLegalPath`（BFS 可达性） |
| 主运行期 | `ChildSessionCoordinator.ts:115` | `assertChildLifecycleLegal`（唯一产线调用点；自身 L112 unknown 锁先挡） |
| 测试 | 渲染 `subagentState.test.ts` L94-119/L509；`Fva2B3`；主 `subagentState.main.test.ts` L61-65/L166-168；U0 `test_u0_subagent_state.py` L59-69/L121-126 | 见 §2.5 |
| 无关同名域 | `modules/模块3_控制面闸门/submission_store.py` L24 `_TRANSITIONS` | **提交事务表**，与子会话状态机无关（勿混） |

**`ingestMadokaStatus` 写面调用点（渲染）**：`AgentChat.tsx` :501 / :530 / :561 / :585（另 reopen :568）、`subagentCallbacks.ts` :647（另 reopen :550）、`useRunningDelegatedSessions.ts` :86（另 reopen :83）。

行为差分（补丁后）：
- `:561`（非重开分支 running/blocked 证据 ingest）：unknown 记录由「no-op」变「直接回 running」——但同分支 `:567` 对 `capturedStatus===UNKNOWN` 本就走 `:568` reopen ⇒ **结果等价**（reopen 保留时差异被遮蔽）。
- 其余 ingest 站点：命中对象为「非 unknown 记录」或「终态（unknown→终态既有边）」⇒ 不受新边影响。
- reopen 三站点（:550/:568/:83）：`remove→requested→spawning→running` 属契约图内合法路径，补丁后**继续成立**；可留待专项批简化（**本批不动**，避免行为漂移）。

**读面（投影）——受益面，零代码改动**：`projectSubagentState` / `runningSubagentIds` / `subscribeSubagentState`（`subagentState.ts` L597-605）及其消费方 `useRunningDelegatedSessions`（委派区运行集合）、`RunningPulse`、`clusterTree.ts`（L32/L101/L114-116 展示桶与 stats）——unknown 行获权威 running 后**首次可回 isRunning 桶**（原 reopen 已能达成，补丁后为契约级正当路径）。

**其他核对结果（不受影响）**：
- 主进程 T-03（`EurekaAgentService.ts` L3335-3357）：`mapMadokaStatus` 消费但**仅 succeeded/failed 沉降**——新边（→running）不入此路径。
- `EurekaAgentService.terminalFrame.test.ts` L187-204：只读 `terminalStates`/`failureKinds`——不变。
- `public/interface_stub/U0_kernel_adapter.pyi` L28-30：列 9 值词表，无转移表——不改。
- f27 `clusterTree`/`draft_subagent_cluster_actions.schema.json` L97：词表引用级——无结构影响（unknown 桶计数随 revive 自然变化）。
- 根级 `dummy`（AgentChat 旧拷贝残件，untracked、非构建源）：观察项，另案清理。

### 3.3 不变量核对（补丁后保持）

`states` 9 值冻结不变 ✅｜`baseStates`/`terminalStates`/`failureKinds` 不变 ✅｜`derivedProjections`（isRunning/isTerminal/isBlocked）不变 ✅｜既有 11 条转移边逐一原样 ✅｜「unknown = 唯一可逆终态（唯一有出边的终态）」成立 ✅｜succeeded/failed/cancelled 出边零 ✅。

---

## 四、s0601 要素

### 4.1 差异摘要

转移表 `unknown` 行：`→ {succeeded, failed, cancelled}` **+ 追加独立条目 `→ running`**；description/$comment 版本与语义括号同步；CHANGELOG 追加 1.1.0 四要素。消费侧：三镜像同批 + 渲染/U0 守卫白名单扩一项 + 两处旧负断言翻转 + FV-2 转绿。

### 4.2 影响面分级

**MINOR（add-only）**；影响半径 = 子会话状态机域（渲染/主进程/U0 三面 + 测试），无跨模块业务阻断，无 Mock/规则模板/模块拆分波及（`subagent_spec` 刻意不复制状态枚举，无双源）。

### 4.3 阻断项

1. **契约变更未获人类批准前，全部实施动作阻断**（含 `public/` 写入与镜像跟进）；「保持红 = 活账」状态维持（FV-2 继续红是**预期**，不是缺陷）。
2. `public/` 写入只能经治理通道（Geass，治理上交 contract 类）——**不得直接编辑**；本草案与片段均不含写入动作。
3. 三镜像不同批同步 = 漂移守护红（预判）——同步顺序（4.4）为强制。
4. 本批**不含**调用面行为重构（reopen 保留）——若实施方拟同批简化调用面，须另行登记并补通道 B（见 §六）。

### 4.4 同步顺序

1. 人类 s0601 裁决（批准/驳回/改方案）；
2. 治理通道写入 schema（补丁 A）+ description/$comment（补丁 B）+ CHANGELOG（补丁 C）——同一上交事务；
3. **同批**三镜像（D-1/E-1/F-1）与守卫（D-2/F-2）；
4. 测试同步（G-1/G-2，H/I）→ 复跑；
5. 证据落盘 + 台账回填（f24 `close_gap_ledger.md` P2/A-CG-10 → 已绿；F20 残余① 销账）。

### 4.5 回退锚点

- **本工作区无 git 提交史**（`git log` 空、全仓 untracked）→ 回退一律**文件级 SHA256 快照 + 原文拷贝**，不存在版本回退路径。
- 现状指纹（2026-10-19 实测，供实施批改前快照比对；实施前须重算）：

| 文件 | SHA256（当前） |
|---|---|
| 渲染 `subagentState.ts` | `143C653723D1C51BDF48BE544F08A32DFA6727790E6D3748FAA82D87382316A3` |
| 主 `channels/subagentState.ts` | `DAF99ABE69DDA20A38EF1AC9CAB155A34CABBF7E9903EC55F9907618995F8508` |
| U0 `u0_subagent_state.py` | `E19155C4E914012458C82F7BB318961A88BB8519008E4FB3709D3768BEC9D632` |
| `Fva2B3UnknownRunningEdge.test.ts` | `12205E3FCFBF6DB8AB8006F1BFD30404C92CFDFCF9D8A83B888C4D9710E29990` |
| 渲染 `subagentState.test.ts` | `B5CC1671707B3BB855A1B45F035CC45E3D28A593715DA72D392C5668BC62093B` |
| 主 `subagentState.main.test.ts` | `0A354E88400206028EAD59F5549061D6AD023379D34086F7C28D4CD06330433A` |
| U0 `test_u0_subagent_state.py` | `72B59F414DCF33AA9F62EC425A0AAA0471F5CF7AB8E8C90254BBD855039D3E9F` |
| `subagent_state.schema.json`（public/） | 草案期不触 public 的 bash——实施批经授权方法（Geass/read 基准）计算快照 |

- **回退单元 = 「契约 + 三镜像 + 测试」整组同进退**：只回契约映射会撞漂移守护红，不允许部分回退。

### 4.6 重审节点

| # | 节点 | 内容 |
|---|---|---|
| N1 | 人类 s0601 裁决 | 批准 / 驳回 / 改方案（含 §五 边界决策项确认） |
| N2 | GN-004 独立审查 | 契约变更审查（diff + 影响面 + 回退一致性） |
| N3 | 复跑证据审查 | FV-2 双绿 + 三 drift 守护绿 + G-1/G-2 绿 + 回归零新增红（通道 A） |
| N4 | （建议）通道 B 回归复跑 | F20 批4 真栈 unknown×running 场景零劣化（复用既有探针） |
| N5 | 台账销账 | f24 P2 / A-CG-10 → 已绿；F20 残余① 销账；变更档 status → 已完成 |

---

## 五、风险与反例

### 5.1 主风险：把「权威 running 注入」误判为合法而掩盖真 UNKNOWN？（逐场景）

**要点**：本补丁只改**转移表合法性**，**不改证据资格门**——「谁有资格注入 running」的判定（`ok===true`、内核 busy 真值、`mapMadokaStatus` 词表内、15s 冷却、coverable=UNKNOWN、权威源门控）**必须原地保持**。边合法 ≠ 资格放宽。

| 反例场景 | 补丁后行为 | 判定 |
|---|---|---|
| ① 过期 running 证据迟到，记录**已终态** | 守卫仅 `unknown` 源可回 —— `succeeded/failed/cancelled → running` 仍非法（表无出边 + 守卫 return cur）⇒ **终态不可穿透** | ✅ 不掩盖（不可逆语义保持） |
| ② 记录仍 `unknown` + 陈旧/错误的 running 证据 | 回 running → 非终态；30min 卫生扫账强制回 unknown 兜底；后续终态证据照常覆盖 | ✅ 有界（与现行 reopen 语义等价——本补丁只是把已运行的绕行合法化） |
| ③ 桥超时/降级返回伪 running | 资格门要求 `ok===true ∧ 词表内`；超时 = 不 ingest（fail-soft 跳过）——**不因补丁放宽** | ✅ 维持原防线 |
| ④ revive-flap（unknown↔running 反复） | 冷却 15s + entries 变更触发面 + 扫账界；量级有界，且比「栖息 unknown」更接近真值 | ✅ 可接受 |
| ⑤ 真 UNKNOWN（证据不足）被洗成 running 且永不复位 | 不可能的路径：running 为非终态，T1 卫生（30min 无新证据）强制 unknown；且权威 running 的正当性来源 = 内核 busy 真值 | ✅ 兜底在场 |

**残余（显式登记）**：状态机是**表**，无法在契约层校验证据来源——若注入方本身故障（错误地把非权威信号当 running 注入），表会把错误转移**合法化**执行。该残余的防线在**调用面资格门与探针**（现状已具备），本补丁不新增也不削弱；实施批**禁止**借「边已合法」为由收敛/豁免任何资格门。

### 5.2 次风险：面间分叉

三镜像漏同步 → 漂移守护红 + 三面判定分叉（IV4 违背）。同步顺序已锁（§4.4 步 3）；主侧额外核对：`ChildSessionCoordinator` L112 unknown 锁不动，主侧无运行期行为变化。

### 5.3 显式边界（本补丁**不含**）

- `unknown→blocked` / `unknown→settling` / `unknown→其余基态`：**不补**（无证据面需求；最小变更；未来如需另走 s0601）。
- 终态（succeeded/failed/cancelled）出边：**不补**（不可逆语义）。
- 状态枚举、字段、派生投影：零变更。

### 5.4 语义稀释评估

补丁后「unknown 可逆」语义扩为「**重结算（终态）+ 回运行（running）**」——description 同步后无自相矛盾；unknown 仍是唯一有出边的终态（「唯一可逆终态」成立）。

---

## 六、验证计划（双通道）

- **通道 A（必须）**：FV-2a/2b 转绿；渲染/主/U0 三 drift 守护绿；G-1/G-2 翻转绿；回归套件零新增红（渲染 subagent 组 + main 组 + U0 `test_u0_subagent_state.py`）；`tsgo` 0。
- **通道 B（回归复跑）**：复用 F20 批4 真栈探针（`w_falsify2` / `w_childdeleg4`）重跑 unknown×running 场景，验证「权威 running ⇒ 委派区行回运行桶」零劣化。若实施批保持调用面不动（reopen 保留），运行期行为等价（§3.2）→ 通道 B 以**回归复跑**形式执行并登记理由；若同批简化调用面，则通道 B 升级为**行为重验**（判据需红先证）。触发路径/判据复用既有资产；单跑 ≤5min；器械自检先行。

---

## 七、三段交接（本草案）

### (1) 工程过程

`read` 实读正本（read 工具，未触 public 的 bash）+ 三镜像 + 两测试 + 两 drift 守护测试 + 活账证据（`L1-g-79.txt`）→ `grep` 只读扫查全仓消费方（`isLegalTransition`/`TRANSITIONS`/`ingestMadokaStatus`/`reopenMadokaStatus`/`subagent_state.schema.json` 引用/`唯一可逆终态`/`is_legal_transition`）→ 通读 F20 主档/批4 变更档/close_gap_ledger → 计算七文件现状 SHA256（非 public 的 bash）→ 产出本草案 + patch fragment + 变更档扩充。

### (2) 交接状态（三值）

| 对象 | 状态 |
|---|---|
| P2 草案产出（本文件 + fragment + 变更档 §五） | **已闭合**（2026-10-19） |
| 契约变更实施批 | **未开始**——阻断于 N1 人类 s0601 裁决（§4.3 阻断项） |
| FV-2 测试 | **保持红**（活账；实施批按 §4.4 翻转） |

### (3) 最终结果

- 产出物：本文件；[`p2_fv2_patch_fragment.json`](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/p2_fv2_patch_fragment.json)；[变更档 §五](file:///d:/eureka_agent/.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md)。
- 校验方法：fragment JSON 可解析；本文件 §一行号引用可对照实读（schema L58 / 渲染 L92/L468-473 / 主 L68 / U0 L94/L362-366）；两个旧负断言定位可 grep 命中。
- 未闭合项：N1~N5（§4.6）；可选加固 I；注释清理与调用面简化（§3.1 可延后项）。

---

## 八、不确定项与观察

1. **守卫修法二选一**：白名单扩 `running`（推荐主案，最小 diff）vs 契约驱动 `isLegalTransition(cur.state, to)`（范式更净但改动面不同）——不影响本草案其余部分，留 GN-004/实施方定。
2. **Fva2B3 转绿后的属性重定位**：不改文件也绿（仅标题/注释过时）；建议改判为「边在场回归」。若坚持不动历史证伪资产，须在台账登记「资产语义过时」。
3. **调用面简化（去 reopen 绕行）**：建议留专项批（需通道 B 行为重验）；本批不动。
4. **`dummy` 根级残件**：观察项（非本批影响面）。
5. **schema 快照（public/）**：草案期不计算（bash 触 public 被治理拦截）；实施批补改前 SHA256。

---

## 附录 A：s0401 写前闸门记录（本三件产物，2026-10-19）

- **场景归类**：工程交接锚点（`.trae/specs/**/ledger/` + `.trae/documents/` 变更档）。
- **判定**：**ALLOWED**——无核心资产触达（未写 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、入口文件）；非跨模块破坏性动作（3 个文件，增量/追加式写入）。
- **格式核对**：变更档 frontmatter 五字段齐备（`status` 保持「分析中」）；ledger 文件名/内容对齐 f24 既有惯例；原文保真（变更档原四章不删改，仅追加）。
- **回退**：本源为新建/增量文件，改前快照 = 三文件均不存在或原文可读回（变更档追加前全文在本会话已读）。

*文件：`p2_fv2_contract_patch_draft.md`｜产出：f24 包圆攻坚批 P2（2026-10-19）｜状态：草案已闭合；实施待 N1 人类 s0601 裁决*
