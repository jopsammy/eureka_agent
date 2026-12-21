---
支线: F18 — 委派区呈现
文档: spec（三件套之一·计划锚点）
独立 note: 本目录 `note.md`（唯一进度源 + 台账 + 三段交接）
change-id: f18-delegation-area-presentation
创建: 2026-10-05
深化重写: 2026-10-05（据人类「规划了等于没规划」批评深化；含依赖 F16 + 二次规划协议 + 串并行 + checkpoint 跃迁/闭环）
状态: **已闭合（2026-10-05 人类终审 [V]）**——CP-F18-1~4 全达成（J1/J2c/J3/J4d 经 F16 观测面全绿 + GN-004 警示放行）；残余 2 观察项登记（J3 动态态取样 / 共享实例时点快照）。A1~A7 修复叙事已原文保真抽离 → 归档 11。
三项人类裁决（2026-10-05 开工对齐）: **E2 = 删除按钮**（改接 popNavPath 被否）；**E4 默认归类轴 = role 单轴**（双轴被否；classify 可注入保持 J4c 可配）；**E4 `windowLimit` 默认值 = 6**（4/8 被否）。留痕 = `.trae/documents/20261005_模块0_F18支线启动与三裁决.md`
上游主控: `.trae/specs/converge-s45-render-alignment/spec.md`（§二.五 支线定位纪律 / §3.2 F16 闭环 / §3.3 二次规划协议 / §四 串并行）
机械活测 API: `d:/eureka_agent/deepseekapi.md`（`https://api.deepseek.cn/v1/chat/completions`，modelid `deepseek-flash`）
性质: **完整 spec 规划支线**（非降级分支；可与 F17/F19/F20/F21 并行）
---

# F18 — 委派区呈现 —— spec

> **一句话**：修复委派区（左栏委派列表 `Sessions.tsx` + 消息流委派组 `DelegationGroup.tsx`）的呈现缺陷，使其在 **N=1/4/8 并行**下**每条可见、状态一致、可收纳**。
> **性质**：**可并行独立支线**（与 F17/F19/F20/F21 并行）；支线内呈现改动按文件级串并行编排（见 §四）。
> **独立 note**：本支线进度/交接/台账一律写本目录 [note.md](file:///d:/eureka_agent/.trae/specs/f18-delegation-area-presentation/note.md)（唯一进度源）。
> **状态块（2026-10-13 现状）**：**已闭合（2026-10-05 人类终审 [V]）**——CP-F18-1~4 全达成（四判据 J1/J2c/J3/J4d 经 F16 观测面全绿）；GN-004 警示放行（`ses_ef485e644ffeMYrDxCCLXwsG5M`）；残余 2 观察项（J3 动态态取样 / 共享实例时点快照）→ current-note 七字段④ + note。
> **过程指针**：A1~A7 修复叙事（含 B1~B3 复核链）→ 归档 11 §FS1~FS3 / §T1~T7 / §C1~C5。
> **前置与现状**：依赖前置门 F16 **已就绪**（2026-10-05 闭合；渲染类判据已全部取得真值证据，见 §五 CP-F18-3 与 checklist）；非 F16 依赖部分（DOM/纯函数机测）先行闭合；**全支线 2026-10-05 人类终审 [V] 批准闭合**。（原文行 → 归档 11 §FS2）

---

## 〇、元数据

| 项 | 值 |
|---|---|
| 发端 | 人类 2026-10-04 活测反馈：委派区「最后一行被吞」、右侧「返回主会话」按钮永远无效、并行 subagent 消失（状态条却可点进）、需「按类型归类收纳」 |
| 上游依据 | 主控 spec §1.3（F18 四行）、§3.3 二次规划协议、§四 串并行详版；本轮代码只读深挖定位（见 §三，file:line 已核对） |
| 前置 | **F16**（全局前置门）；F16 未就绪时本支线渲染类判据标「当前不可判定」 |
| 写面 | `cherry-studio-v1.9/src/renderer/src/**`（委派呈现相关）；`public/**` 零擅动（参照 `f14-session-abstraction` §九白名单） |
| 测试基建 | vitest：`pnpm test:renderer`（`package.json:55`）；复用 `Sessions.test.tsx`、`subagentBatch.test.ts`、`Sb6PresentationBatch.test.tsx`、`DelegationNxMAdversarial.test.tsx`、`DelegationDrilldownE2E.test.tsx` 骨架 |
| 本文件性质 | 支线详规锚点；进度/台账一律落本目录 note |

---

## 一、依赖 F16 声明 + 二次规划协议（**首部强制**）

> 依据主控 spec §3.3：**F18 显式依赖 F16**，且 F16 就绪后须**依据 F16 产出二次规划与深化**本支线——用送显帧真值 / 人类输入点击模拟 / 渲染成功探针**重写**本支线的渲染类判据、复现脚本、checkpoint 与串并行。

### 1.1 依赖声明

- F18 全部「人类是否看得到」类判据（末行可达性、点击真返回、条目视一致、收纳可感知）**先证不了**，必须等 F16 产出观测面。
- F18 的 **DOM 级/纯函数级**判据不依赖 F16，可先做（见 §三、§四"非 F16 依赖部分"）。

### 1.2 二次规划协议

```yaml
二次规划协议:
  触发条件:
    - F16 宣告「就绪」（送显帧真值 / 人类输入点击模拟 / 渲染成功探针 / 机测可信度判据 任一可用即可部分触发）
    - 或 F16 的对应手法注入工艺锚点（主控 §3.2：落 `工艺锚点族/10_机器活测与对账手册.md` + `rules-8`）后触发
  待补内容清单（现在先证不了，必须等 F16）:
    # 【B1 落定（2026-10-05）】F16 已闭合，TBD-1~TBD-5 全部落定为可执行观测面脚本——重写后判据/脚本/资产/checkpoint 重评见 note.md §四（唯一权威落点）；本清单保留为历史登记。
    - TBD-1: 「N=8 末行人类是否可见/可滚动到达」——需 F16 送显帧真值 + 滚动可达性探针（DOM 断言只是必要条件，非充分）
    - TBD-2: 「点击返回按钮后人类视角是否真返回子视图头部」——需 F16 人类输入点击模拟
    - TBD-3: 「委派区条目与状态条条目人类视一致」——需 F16 送显帧真值（DOM 集合相等 ≠ 人类所见相等）
    - TBD-4: 「按类型归类收纳的人类可感知/可操作」——需 F16 渲染成功探针 + 点击模拟
    - TBD-5: 「机测可信度」——F18 现有 DOM 断言是否覆盖"人类结果变量"，需 F16 机测可信度判据裁定
  二次深化动作:
    - 用 F16 手法重写 J1~J4（§三）中标注「依赖 F16」的判据：从 DOM 级 → 送显帧真值/点击模拟断言
    - 重写复现脚本（DOM 探针 → F16 观测面脚本）
    - 重评 checkpoint（§五）与串并行（§四）
    - 结论落 note.md 并回填主控 §三
  F16 未就绪时的回退口径:
    - J1~J4 渲染类判据一律标「当前不可判定」，**不得以机测绿顶替闭合**
    - 已达成的非 F16 依赖部分照常闭合（DOM/纯函数绿）
```

### 1.3 依赖矩阵（本支线判据级）

| 判据 | 依赖 F16？ | F16 未就绪时 |
|---|---|---|
| J1 末行可达（DOM 可滚动到达） | 部分 | DOM 部分可判定；人类可见部分「当前不可判定」 |
| J2 死按钮判定/改接（no-op 判定 + navPath 收缩） | 否（机测）/ 是（点击真返回） | no-op 判定与 navPath 断言可判；人类点击真返回「当前不可判定」 |
| J3 三源集合一致（机测） | 部分 | DOM 集合一致可判；人类视一致「当前不可判定」 |
| J4 归类收纳接线 + 折叠可展开（机测） | 部分 | DOM 折叠/展开可判；人类可感知「当前不可判定」 |

---

## 二、Why 与定位

- 核态干净，坏在「核态 → 渲染投影/呈现」一公里（主控 §1.2 C2）。F18 承接其中的**呈现侧**四类缺陷。
- 委派区是两个呈现面：**左栏委派列表**（`Sessions.tsx`）与**消息流委派组**（`DelegationGroup.tsx` + `Blocks/index.tsx`）。二者数据源不同（§三 E3），但共同缺陷是"并行/收敛状态下人类看不到应看到的东西"。

---

## 三、E 项深化（每项：根因 file:line · 可独立验证判据 · 红先证路径 · 闭环判据 · 易翻车点 · 探针/复现）

> 标注 **[F16]** 的判据/证据依赖 F16 观测面；未标注者可先做。file:line 系本轮只读核对（**路径已修正**：`AgentChat.tsx` 位于 `pages/agents/`；`SessionService.ts` 位于 `src/main/services/agents/services/`）。

### E1 —— 委派区「吞行」修复

- **根因（file:line，已核对）**：
  - 左栏列表滚动容器：`Sessions.tsx:474-481` `DelegatedList{display:flex;flex-direction:column;gap:2px;max-height:30vh;overflow-y:auto;padding:2px 8px 8px}`；
  - 分节容器：`Sessions.tsx:457-463` `DelegatedSection{display:flex;flex-direction:column;flex-shrink:0;...}`；
  - 渲染：`Sessions.tsx:310-346`（`DelegatedSection > SectionTitle + DelegatedList`，按 `delegationSections` 分节）、条目 `:358-418`；
  - 消息流委派组收敛态整体收起：`DelegationGroup.tsx:96-108`（`allSettled` 跃迁时 `setActiveKey([])` 收成一行）。
  - **未验证（机制假设，待 F16 送显帧真值/滚动探针确认）**：`flex-shrink:0` 使分节不参与收缩，而列表 `max-height:30vh` 上限 + 父容器 `min-h-0` 溢出裁剪，二者叠加致 N=8 时末条落于不可达区/被裁。
- **可独立验证判据**：
  - **J1-DOM（不依赖 F16）**：给定 N=8 子会话，取 `DelegatedList` 元素 L，断言 `L.scrollHeight === L.clientHeight`（全可见）**或**（可滚动）令 `L.scrollTop = L.scrollHeight - L.clientHeight` 后，最后一条 `[data-delegation-role]` 条目 `bottom <= L.getBoundingClientRect().bottom + ε`。
  - **J1-人类 [F16]**：送显帧真值确认末行"人真的看得到/可滚到"。
- **红先证路径**：在 `Sessions.test.tsx` 骨架注入 N=8 子会话 → 修前跑 J1-DOM 应**红**（末条不可达）；修复后**绿**。消息流侧在 `DelegationGroup` 某测试注入全收敛 8 条 → 断言收敛后仍可展开查看（修前红）。
- **闭环判据**：N=1/4/8 三档 J1-DOM 全绿 **且** `[F16]` 人类视角复核绿。
- **易翻车点**：只改 `max-height` 数值而未解 `flex-shrink` 交互；N=1 无滚动时误报；忽略 `padding-bottom:8px` 造成"末条在 padding 内但被裁"；消息流收敛收起属**有意设计**（I5/s2-b），修改须保留"运行中不收起、收敛可查看"，不得把 I5 破坏。

### E2 —— 「返回主会话」死按钮清理

- **根因（file:line，已核对）**：
  - 按钮：`Sessions.tsx:405-414` `DelegatedParentJump`（`CornerLeftUp`，「返回」title=`agent.session.delegated.back`）；
  - 接线：`Sessions.tsx:334-336` `onOpenParent={child.parent_session_id ? () => setActiveSessionId(agentId, child.parent_session_id!) : undefined}`；
  - Reducer：`store/runtime.ts:209-212` `setActiveSessionIdAction` **直接赋值、无同值守卫**（`state.chat.activeSessionIdMap[agentId] = sessionId`）；
  - effect：`AgentChat.tsx:268-271` `setNavPath` 仅在 `activeSessionId` 变化时重置；
  - 真正返回按钮：`AgentChat.tsx:671-673` 子视图头部 `BackButton{onBack}`（`popNavPath`）。
  - **死因**：左栏列表 = `useChildSessions(agentId, activeSessionId)`（`Sessions.tsx:169`，仅当前 activeSessionId 的直接子）⇒ 每条 `parent_session_id === activeSessionId` ⇒ `setActiveSessionId` 赋同值 ⇒ Immer 无变更、effect 依赖未变 ⇒ **no-op**。
- **可独立验证判据**：
  - **J2a no-op 判定（不依赖 F16）**：点击左栏条目「返回」按钮 → 断言 `activeSessionIdMap[agentId]` 不变、`navPath` 不变（store spy / 读 store）。
  - **J2b 修后（不依赖 F16）**：DOM 中不再有 `DelegatedParentJump`（删除方案）**或**点击后 `navPath` 由 ≥2 元素收缩为 `[root]`（改接 `popNavPath` 方案）。
  - **J2c 人类点击真返回 [F16]**：人类输入点击模拟确认"点了真的回去了"。
- **红先证路径**：修前 J2a 断言**绿**（证实 no-op，即"死按钮"成立）；J2b 断言**红**（点击后 navPath 不变）。修复后 J2b **绿**。
- **闭环判据**：~~`[V]` 人类裁决（**删除** or **改接 `popNavPath`**）已落~~ **人类已裁（2026-10-05）= 删除按钮** + J2b 绿（DOM 无 `DelegatedParentJump`）+ `[F16]` J2c 绿（删除后子视图头部返回经点击模拟确认真返回）。
- **易翻车点**：改接 `popNavPath` 需跨组件打通（`Sessions.tsx` → `AgentChat.tsx` 的 `setNavPath`），须确认最小耦合路径；删按钮时 `CornerLeftUp` import 是否他处仍用；不得触 `public/**`（主控 §REMOVED Requirements 已记此项为结构性死功能迁移）。

### E3 —— 并行 subagent 一致显示（三源归一）

- **根因（file:line，已核对）**：三套数据源口径不一。
  - 左栏源：`useChildSessions.ts:11-70` → 主进程 `SessionService.listChildSessions`（`SessionService.ts:531-546`，**严格等值** `eq(sessionsTable.parent_session_id, parentSessionId)` + `orderBy created_at`）⇒ **仅直接子**；
  - 消息流源：`useDelegatedSubagentBlocks.ts:19-38`（遍历当前 topic messages 的 `SUBAGENT` block，**不去重**；同 ref 多次委派逐次展示）；
  - 运行状态条：`AgentChat.tsx:537-564`（`runningDelegated` 逐条 `DelegatedRunningItem`，`data-delegated-running-item`）；
  - 渲染面：`Sessions.tsx:310-346`、`:358-418`；消息流分组 `Blocks/index.tsx:197-224` `groupDelegations`（按 `parentSessionId ?? null` 分组，成员 ≥2 建组）。
  - **不一致机制（假设，待红先证确认）**：左栏"仅直接子"vs 消息流"topic 全部 SUBAGENT 块" ⇒ 深层/旁系子会话在左栏缺失、在消息流出现；状态条来自 block 面（与消息流同源、与左栏异源）。
- **可独立验证判据**：
  - **J3-DOM（不依赖 F16）**：N=4/8 并行时，抽取左栏条目 id 集合 `S_left = {[data-delegation-role] 的 childSessionId}` 与状态条 id 集合 `S_bar = {[data-delegated-running-item]}`，断言 `S_left === S_bar`（同集合、无缺行、无重复）。
  - **J3-人类视一致 [F16]**：送显帧真值确认委派区与状态条"人看到的一致"。
- **红先证路径**：构造某子会话 `parent_session_id` 为**非直接子**（深层）→ 修前 `S_left` 漏该行而 `S_bar` 含之 ⇒ J3-DOM **红**；归一后**绿**。
- **闭环判据**：N=4/8 两档 `S_left === S_bar` + 无重复渲染 + `[F16]` J3-人类视一致绿。
- **易翻车点**：归一为"全集"使左栏膨胀（性能/DOM 数量）；去重键选 `childSessionId`（非 `ref`）；与 F19（委派状态与生命周期）数据面耦合——须以 childSessionId 为接口边界、不越权改 F19 的状态表；不得把"消息流不去重"的有意设计（`useDelegatedSubagentBlocks.ts` 头注）当 bug 误删。

### E4 —— 按类型归类收纳（>N 可展开）

- **根因（file:line，已核对）**：能力**已存在但未接线**。
  - `subagentBatch.ts:62-66 batchKeyOf`（主键 childSessionId，回退 `ref:`）；`:75-100 groupDelegationsIntoBatches`（同父 N 路 → `DelegationBatch[]`，有序去重）；`:108-134 aggregateDelegationBatches({windowLimit})`（`totalCount/activeCount/omittedCount/truncated/byRole/byBatch`）；
  - UI 仅引 `sectionDelegations`：`DelegationGroup.tsx:2`、`Sessions.tsx:12`（`subagentBatch.ts:140-157 sectionDelegations` 按 role 分节）；
  - 既有聚合纯函数已有单测：`subagentBatch.test.ts`（"仅被测试引用、未接线"）。
- **可独立验证判据**（**人类已裁（2026-10-05）：默认归类轴 = role 单轴；`windowLimit` 默认值 = 6**；classify 可注入保持可配）：
  - **J4a 接线（不依赖 F16）**：给定 > 阈值（默认 6）条委派，UI 出现按 `role` **折叠分组**容器，组键经 `data-*` 暴露；点击组头**可展开**全部条目。
  - **J4b 聚合显式（不依赖 F16）**：`aggregateDelegationBatches({windowLimit})` 的 `omittedCount` 在 UI **显式呈现**（不静默丢），展开后可见被省略条目。
  - **J4c 阈值可配（不依赖 F16）**：阈值变化 ⇒ 折叠触发点相应变化（可测）。
  - **J4d 人类可感知 [F16]**：渲染成功探针 + 点击模拟确认收纳"人可感知/可操作"。
- **红先证路径**：修前 UI 仅按 `sectionDelegations` 平铺、无折叠容器、无 omitted ⇒ J4a/J4b **红**；接线后**绿**。
- **闭环判据**：> 阈值归类折叠可展开 + omitted 显式 + 阈值可配 + **回归**（既有 `sectionDelegations` 分组行为与 `subagentBatch.test.ts` 不破）+ `[F16]` J4d 绿。
- **易翻车点**：接线改变既有 role 分节行为（回归）；~~`role × authority` 两轴与既有单 role 分节冲突须显式定标~~ **已定标（2026-10-05 人类裁）= role 单轴**；`windowLimit`（默认 6）与 N=1/4/8 标定须一致；勿重复造纯函数测试（复用 `subagentBatch.test.ts`）。

---

## 四、串并行策略（含"非 F16 依赖部分"与"F16 就绪后二次深化"）

> 主控 §四：人类将**独立启动环境、并行 run 各支线**；支线内须给 `[P]` 组与串行链。**文件级约束**：同一文件的多任务不得真并行（规则 §四-4 同文件冲突按文件级串行）。F18 四 E 项**均不同程度触碰 `Sessions.tsx`**，故支线内真并行度受文件级限制，主要并行红利来自**与其它支线（F17/F19/F20/F21）的文件不相交处**。

### 4.1 文件占用矩阵（决定串并行）

| E 项 | `Sessions.tsx` | `DelegationGroup.tsx` | `subagentBatch.ts` | 其它 |
|---|---|---|---|---|
| E1 | ✔(:457-481,:310-346) | ✔(:96-108) | — | — |
| E2 | ✔(:334-336,:405-414) | — | — | 可能 `AgentChat.tsx`(:671-673 复用) |
| E3 | ✔(:310-346,:358-418) | — | — | `useChildSessions.ts`/`useDelegatedSubagentBlocks.ts`/`SessionService.ts:531-546`/`Blocks/index.tsx:197-224`/`AgentChat.tsx:537-564` |
| E4 | ✔(:12 import) | ✔(:2 import + 收纳渲染) | ✔(:62-134) | — |

### 4.2 编排（支线内）

```
串行车道 S（Sessions.tsx 占用，不可并行）：
   E2(死按钮，改动最小) → E1(吞行，改布局) → E3(三源归一，改渲染面) → E4(Sessions.tsx:12 import 收口)

并行车道 P（与车道 S 文件不相交，可同时跑）：
   [P-A] E4-纯函数层接线：subagentBatch.ts(:62-134) + subagentBatch.test.ts（不碰 Sessions.tsx）
   [P-B] E1-消息流侧：DelegationGroup.tsx(:96-108) 收敛可查看（独立文件）
   [P-C] E3-数据源侧：useChildSessions.ts / useDelegatedSubagentBlocks.ts 口径统一（独立 hook 文件；SessionService.ts:531-546 只读定位）
```

- **[P] 组**：`[P-A] ∥ [P-B] ∥ [P-C]`（三者文件互不相交）；~~同批上限 2（规则 §四-4 `MAX_PARALLEL_PER_BATCH=2`）⇒ 实际每批择 2 组，剩余顺延~~ **并行上限已解锁（rules-0 §四-4，2026-10-05 人类授权）**，文件级串行约束不变。
- **串行链**：车道 S 内部 `E2 → E1 → E3 → E4(import 收口)`；`E3 → E1`（E3 改左栏渲染面，须在 E1 布局定格后）。
- **非 F16 依赖部分（可先做）**：车道 S 全部 + [P-A]/[P-B]/[P-C] 的 **DOM/纯函数** 判据（J1-DOM、J2a/J2b、J3-DOM、J4a/J4b/J4c）。
- **F16 就绪后二次深化**：全支线暂停新判据，按 §一 二次规划协议**重写** J1~J4 的 `[F16]` 部分 + 复现脚本 + checkpoint，落 note 后重启。
- **与其它支线**：`F18 ∥ F17 ∥ F19 ∥ F20 ∥ F21`（文件不相交处全并行）；`Sessions.tsx`/`AgentChat.tsx` 若被 F19/F20 触碰 ⇒ 按文件级串行（人类并发指挥）。

---

## 五、Checkpoint 设计（含跃迁/闭环语义）

| CP | 名称 | 判据 | 跃迁语义（相对前一档的可验证跨越） | 回退 |
|---|---|---|---|---|
| **CP-F18-1** | 非 F16 依赖部分机测闭合 | J1-DOM(三档)、J2a+J2b、J4a/J4b/J4c 全绿；`subagentBatch.test.ts` 回归绿 | 呈现层从「无独立可验证判据」→「有 DOM/纯函数级红绿判据」 | 支线启动点 |
| **CP-F18-2** | 呈现层功能跃迁 | N=4/8 下：J3-DOM 集合一致 + 无缺行 + 无重复 + 收纳可展开；左栏每条可见 | 「缺行/吞行/死按钮」→「完整、一致、可收纳」 | CP-F18-1 |
| **CP-F18-3** | F16 复核闭环 | J1-人类 / J2c / J3-人类 / J4d 全绿（送显帧真值 + 点击模拟 + 渲染探针）；判据升格 | 「机测绿」→「人类视角复核绿」（判据从必要条件升为充分） | 未过 → 对应项标「当前不可判定」，回 CP-F18-2 |
| **CP-F18-4** | 交付闭合 | GN-004 独立审查通过 + 人类终审 | 支线闭合 | CP-F18-3 |

- **跃迁纪律**：每 checkpoint 必须"能力上一个台阶并被固化"（有可验证跨越，非打勾）；CP-F18-3 未过则不得以机测顶替。
- **[V] 节点**：E2 方案二选一（删除/改接）、CP-F18-4 交付批准 —— 触发双重闸门（GN-004 + AskUserQuestion）。

---

## 六、闭环判据 / 失败回退点 / 风险降级

### 6.1 闭环判据（本支线级）

```yaml
F18_闭合:
  - CP-F18-1 全绿（非 F16 依赖部分）
  - CP-F18-2 全绿（N=1/4/8 每条可见 + 三源一致 + 可收纳）
  - CP-F18-3 全绿 [F16]（人类视角复核）
  - CP-F18-4：GN-004 通过 + 人类终审
  - 未闭合项显式登记（不静默）
  - 零 public/** 改动、零内核基线改动
```

### 6.2 失败回退点

| 失败点 | 回退目标 |
|---|---|
| 支线未批准 | 本支线启动点（零改动） |
| 车道 S 某 task 失败 | 该 task 前一个 checkpoint（CP-F18-1 / CP-F18-2） |
| F16 未就绪/未过复核 | 对应渲染类判据标「当前不可判定」；已达成的 DOM/纯函数部分保留 |
| E3 归一引入新不一致 | 回 CP-F18-1（保留 E1/E2 成果） |
| E4 接线破坏既有分节 | 拆分 `sectionDelegations` 与聚合接线，消融回红 |

### 6.3 风险与降级

| 风险 | 缓解 |
|---|---|
| 呈现改动被误判「已修复」而无人类视角复核 | 渲染类判据须经 F16；未就绪标「当前不可判定」（红线） |
| E3 三源归一引入新不一致 | 先红后绿 + 与状态条逐条对账 + GN-004 |
| E4 接线改变既有分组行为 | 红先证 + 阈值/归类维度显式可配 + 消融回红 + 回归 `subagentBatch.test.ts` |
| E2 改接影响其它入口 | 优先「改接 `popNavPath`」；若删须确认零引用（不触 public） |
| F18 与 F19/F20 触碰同文件 | 文件级串行；以 childSessionId 为接口边界 |
| 支线内并行被文件级限制 | 主并行红利放跨支线；车道 S 串行有序 |

---

## 七、边界与写面

- 写面：`cherry-studio-v1.9/src/renderer/src/**`（`pages/agents/components/Sessions.tsx`、`pages/agents/AgentChat.tsx`、`pages/home/Messages/Blocks/DelegationGroup.tsx`、`pages/home/Messages/Blocks/index.tsx`、`services/subagent/subagentBatch.ts`、`hooks/agents/useChildSessions.ts`、`hooks/agents/useDelegatedSubagentBlocks.ts`，及相关测试）。
- `SessionService.ts:531-546` 属**主进程**只读定位对象；若须改动主进程查询口径（E3），须评估对 F19/F20 的影响并登记。
- **`public/**` 零擅动**；本支线默认零契约改动。参照 `f14-session-abstraction` §九白名单。
- 不触内核语义（opencode 基线零改动）。
- **渲染类判据必须经 F16 复核**；F16 未就绪一律「当前不可判定」。

---

## 八、Requirements

### ADDED Requirements

#### Requirement: F18 依赖 F16 并可二次深化
本支线 SHALL 显式声明依赖 F16，并在 F16 就绪后依据其产出二次规划与深化；首次 spec 即须给出「二次规划触发条件 + 待补内容清单」。

##### Scenario: 二次深化被触发
- **WHEN** F16 宣告就绪
- **THEN** F18 触发二次规划，重写 J1~J4 的 `[F16]` 判据/复现脚本/checkpoint 并落 note

#### Requirement: 支线内串并行须显式
本支线 SHALL 给出内部 `[P]` 并行组与串行链，且遵守文件级串行约束。

##### Scenario: 可被独立系统执行
- **WHEN** 某系统按本 spec 执行
- **THEN** 能据 §四定位可并行任务（文件不相交）与串行链（同文件）

#### Requirement: checkpoint 含跃迁语义
本支线 checkpoint SHALL 表达"前一档 → 后一档"的可验证能力跨越，不得只作打勾。

##### Scenario: 跃迁可核验
- **WHEN** 审查 checkpoint
- **THEN** 可见其"跨越"判据与回退目标

### MODIFIED Requirements

#### Requirement: 委派区「返回主会话」按钮（左栏）
**Reason**：结构性死功能（`parent_session_id === activeSessionId` 同值写入 no-op）。**Migration**：~~改用子视图头部 `popNavPath` 返回按钮（`AgentChat.tsx:671-673`），或经人类 [V] 裁决删除~~ **人类已裁（2026-10-05）= 删除 `DelegatedParentJump`**；返回主会话统一走子视图头部 `BackButton`（`AgentChat.tsx:671-673` `popNavPath`）。

---

## 九、验收

- E1~E4 判据（J1~J4）逐条通过；**渲染类经 F16 复核**。
- 本支线验收 = 委派区在 N=1/4/8 下**每条可见、状态一致、可收纳**。
- 总收口 = CP-F18-4（GN-004 + 人类终审）。

---

## 十、交接状态（三段）

- **(1) 工程过程**：立项 → 人类 2026-10-04 活测反馈（F18 四条）→ 代码只读定位 → 深化重写 → A1~A7 实施 + B1~B3 复核链 → **2026-10-05 人类终审 [V] 批准闭合**（逐段沿革 → 归档 11 §FS3）。
- **(2) 交接状态**：**已闭合（2026-10-05 人类终审 [V]）**——CP-F18-1~4 全达成；GN-004 警示放行（`ses_ef485e644ffeMYrDxCCLXwsG5M`；观察项 6 已修正）；残余 2 观察项登记（J3 动态态取样 / 共享实例时点快照）。
- **(3) 最终结果**：产出 = spec 三件套 + note + 各批变更档（A1~A7/B2）+ `test_reports/f18_*` 证据；零 `public/**`、零内核基线改动、零契约改动；委派区在 N=1/4/8 下**每条可见、状态一致、可收纳**（J1~J4 全绿）（原三段沿革全文 → 归档 11 §FS3）。
