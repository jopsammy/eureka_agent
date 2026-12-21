# Tasks —— F18 委派区呈现

> 支线内部任务明细。依赖：`→`；并行：`[P]`；价值判断：`[V]`。机械活测 API：`d:/eureka_agent/deepseekapi.md`。
> 进度/交接写 [note.md](file:///d:/eureka_agent/.trae/specs/f18-delegation-area-presentation/note.md)（本目录，唯一进度源）。
> **依赖前置门 F16**：渲染类判据须经 F16 复核（未就绪标「当前不可判定」）。
> **分组**：**A 组 = 非 F16 依赖部分（DOM/纯函数，可先做）**；**B 组 = F16 就绪后二次深化**。
> **文件级串行**：`Sessions.tsx` 相关子任务不得真并行（规则 §四-4）。

---

## 〇、启动前置

- [ ] **Task 0: 支线启动确认** `[V]`
  - [ ] SubTask 0.1: 人类 [V] 批准本支线 spec 三件套 + note（主控 `converge-s45-render-alignment` 下）
  - [ ] SubTask 0.2: 登记台账首行 + 回填主控 §三

---

## A 组 —— 非 F16 依赖部分（DOM / 纯函数，可先做）

> 本组判据 J1-DOM / J2a / J2b / J3-DOM / J4a / J4b / J4c 均**不依赖 F16**，可机测先行闭合（CP-F18-1 / CP-F18-2）。

### 车道 S（`Sessions.tsx` 占用，串行；文件级约束）

- [x] **Task A1（E2）: 「返回主会话」死按钮判定与清理** `[P]`（仅 `Sessions.tsx` 局部 + 只读 reducer）
  - [x] SubTask A1.1: 确认死功能 —— 按钮 `Sessions.tsx:405-414` → `onOpenParent` `:334-336` → `setActiveSessionId(parent_session_id)`；`store/runtime.ts:209-212` 直接赋值、无同值守卫；`AgentChat.tsx:268-271` effect 依赖未变 ⇒ no-op（J2a）
  - [x] SubTask A1.2: 红先证 —— 修前保留 J2a（绿：证实 no-op）+ J2b（红：点击后 navPath 不变）
  - [x] SubTask A1.3: ~~`[V]` 人类裁决（**二选一**，触发双重闸门）~~ **人类已裁（2026-10-05）= 删除**死按钮（改接 `popNavPath` 被否；留痕 = `.trae/documents/20261005_模块0_F18支线启动与三裁决.md`）
  - [x] SubTask A1.4: 按裁决执行 + J2b 转绿（DOM 无 `DelegatedParentJump` 或 点击后 navPath 收缩为 `[root]`）
  - [x] SubTask A1.5: `pnpm test:renderer` 相关用例（`Sessions.test.tsx`）绿

- [x] **Task A2（E1）: 委派区「吞行」修复（DOM 级）** `→ A1`（同文件 `Sessions.tsx`）+ `[P-B]` 消息流侧可并行
  - [x] SubTask A2.1: 定位末行被吞根因（`DelegatedList{max-height:30vh;overflow-y:auto}` `Sessions.tsx:474-481`；分节 `flex-shrink:0` `:457-463`）——机制假设标注「未验证」
  - [x] SubTask A2.2 `[P-B]`: 消息流侧收敛可见（`DelegationGroup.tsx:96-108`）——保留 I5「运行中不收起」，仅使收敛态**可展开查看**
  - [x] SubTask A2.3: 高度/滚动/分节收缩策略修正（保证末行可见或可滚动到达）
  - [x] SubTask A2.4: 红先证 —— N=1/4/8 三档跑 J1-DOM（`Sessions.test.tsx` 骨架注入 N 条），修前 N=8 红、修后绿
  - [x] SubTask A2.5: 消息流侧断言收敛 8 条仍可展开（修前红 → 绿）

- [x] **Task A3（E3）: 并行 subagent 三源一致（DOM 级）** `→ A2`（改左栏渲染面，须待布局定格）
  - [x] SubTask A3.1: 三源并列（左栏 `useChildSessions.ts` / `SessionService.ts:531-546` 严格等值；消息流 `useDelegatedSubagentBlocks.ts:19-38` 不去重；状态条 `AgentChat.tsx:537-564`）+ 渲染面（`Sessions.tsx:310-346`、`:358-418`；`Blocks/index.tsx:197-224`）
  - [x] SubTask A3.2 `[P-C]`: 数据源侧口径统一（`useChildSessions.ts` / `useDelegatedSubagentBlocks.ts`；`SessionService.ts` 只读定位）——以 `childSessionId` 为接口边界，不越权改 F19 状态表
  - [x] SubTask A3.3: 定义「委派区 ↔ 状态条」一致性判据（同集合、无缺行、无重复）
  - [x] SubTask A3.4: 红先证 —— 构造深层子会话使左栏漏行，N=4/8 跑 J3-DOM（`S_left === S_bar`），修前红 → 绿

### 并行车道 P

- [x] **Task A4（E4 纯函数层）: 聚合能力接线（纯函数 / 单测层）** `[P-A]`（`subagentBatch.ts` + 单测，不碰 `Sessions.tsx`）
  - [x] SubTask A4.1: 接线既有聚合（`subagentBatch.ts:62-66 batchKeyOf`、`:75-100 groupDelegationsIntoBatches`、`:108-134 aggregateDelegationBatches({windowLimit})`）
  - [x] SubTask A4.2: 阈值/归类维度显式可配（J4c）——**人类已裁（2026-10-05）：默认归类轴 = role 单轴、`windowLimit` 默认值 = 6**；classify 可注入保持可配
  - [x] SubTask A4.3: 扩展 `subagentBatch.test.ts`（omitted 显式 / 阈值可配 / 回归既有 sectionDelegations）——红先证

- [x] **Task A5（E4 UI 层）: 按类型归类收纳 UI 接线** `→ A4, A2`（`DelegationGroup.tsx` 与 A2 同文件；`Sessions.tsx:12` import 收口与 A3 同文件）
  - [x] SubTask A5.1: UI 接线折叠分组（替换当前仅平铺 `sectionDelegations` @ `DelegationGroup.tsx:2` / `Sessions.tsx:12`）
  - [x] SubTask A5.2: 超阈值（默认 6）按 `role`（人类已裁单轴）归类折叠 + 组头点击可展开（J4a）
  - [x] SubTask A5.3: `omittedCount` 显式呈现（不静默丢，展开可见被省略条目）（J4b）
  - [x] SubTask A5.4: 红先证 —— 修前平铺无折叠/无 omitted 红 → 绿；回归既有分节行为

### A 组收口

- [x] **Task A6: CP-F18-1 / CP-F18-2 收口** `→ A1~A5`
  - [x] SubTask A6.1: J1-DOM(三档)、J2a+J2b、J3-DOM、J4a/J4b/J4c 全绿对账
  - [x] SubTask A6.2: 运行 `pnpm test:renderer` + `pnpm typecheck:web`，记录证据到 note
  - [x] SubTask A6.3: 支线内 checkpoint 状态更新（CP-F18-2 达成）；渲染类项标「当前不可判定」待 F16

---

## B 组 —— F16 就绪后二次深化（前置门）

> **触发**：F16 宣告就绪（送显帧真值 / 人类输入点击模拟 / 渲染成功探针 / 机测可信度判据 任一可用）。触发后按 spec §一 二次规划协议**重写** J1~J4 的 `[F16]` 部分。

- [x] **Task B1: 二次规划与深化** `→ F16`（2026-10-05 闭合：判据表落 note §四 + 主控 §三回填）
  - [x] SubTask B1.1: 依 F16 产出**重写** J1-人类 / J2c / J3-人类 / J4d 判据（DOM 级 → 送显帧真值/点击模拟断言）
  - [x] SubTask B1.2: 重写复现脚本（DOM 探针 → F16 观测面脚本）
  - [x] SubTask B1.3: 重评 checkpoint（§五）与串并行（§四）
  - [x] SubTask B1.4: 结论落 note.md + 回填主控 §三

- [x] **Task B2: F16 复核闭环（CP-F18-3）** `→ B1`（**2026-10-05 闭合**：R1~R3 + A7 修复支线 + J3 帧证；四判据 J1/J2c/J3/J4d 全绿；J1 红→归因 = `AgentSidePanel.tsx:30` 公式定高 558 vs 可用 508 恒裁 50px → 修复 → 复测全链；过程详 → 归档 11 §T7；变更档 `20261005_模块0_F18B2活测复核与J1几何红.md` + `20261005_模块0_F18A7侧栏50px恒裁修复.md`）
  - [x] SubTask B2.1: 提交 E1~E4 渲染类判据至 F16 复核（送显帧真值 + 点击模拟 + 渲染探针）
  - [x] SubTask B2.2: F16 未就绪/未过项一律标「当前不可判定」（不得机测顶替闭合）——R1~R3 全程执行（红/不可判定如实登记，未顶替）
  - [x] SubTask B2.3: 判据升格（机测绿 → 人类视角复核绿）——A7 修复后四判据活测绿
  - [x] SubTask A7（追加）: 侧栏 50px 恒裁修复（`ses_ef49e7cadffeW4abj3zuADiNLL`；通道 A 红绿 + 回归 + tsgo 0 错 + 通道 B 三案绿 + J3 帧证 10/10）

- [x] **Task B3: 交付闭合（CP-F18-4）** `→ B2` `[V]`（**2026-10-05 闭合**：GN-004 `ses_ef485e644ffeMYrDxCCLXwsG5M` 警示放行 → 人类终审 [V] 批准闭合 + craft 11 条全批入册；残留 2 观察项登记：J3 动态态取样 / 共享实例时点快照）
  - [x] SubTask B3.1: J1~J4 全量判据逐条对账（GN-004 报告 §3 A 项）
  - [x] SubTask B3.2: GN-004 独立审查（主线程拉起 ses_ef485e644ffeMYrDxCCLXwsG5M = 警示放行）
  - [x] SubTask B3.3: 人类终审 `[V]` + note 更新 + 主控登记（2026-10-05 批准闭合 + craft 11 条全批）

---

## Task Dependencies

- Task A1（E2）`[P]` 无前置（改动最小，车道 S 首项）。
- Task A4（E4 纯函数）`[P]` 无前置（文件与车道 S 不相交，可与 A1 并行）。
- Task A2（E1）`→ A1`（同 `Sessions.tsx`）；其中 SubTask A2.2 `[P-B]` 独立文件可并行。
- Task A3（E3）`→ A2`（同 `Sessions.tsx` 渲染面）；其中 SubTask A3.2 `[P-C]` 独立 hook 文件可并行。
- Task A5（E4 UI）`→ A4, A2`。
- Task A6 `→ A1~A5`。
- Task B1 `→ F16`（前置门）；Task B2 `→ B1`；Task B3 `→ B2`。

## subagent 执行台账（rules-0 §四-11，8 字段）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| A1（E2 死按钮） | [P] | general | 死按钮删除（人类已裁）+ no-op 判定 + J2b 绿 | ses_ef59b3befffeGWfs5yeWxu7Ifk | `note.md` | 本支线启动点 | 已完成（批1；RED/GREEN 两跑 + 7/7 绿；变更档 `20261005_模块0_F18A1删除返回主会话死按钮.md`；过程详 → 归档 11 §T1） |
| A2（E1 吞行） | [P-B] | general | 吞行修复 + J1-DOM 三档绿 | ses_ef58eab9cffelC3xoLinIL6Mz3（含配额中断续接） | `note.md` | A1 完成点 | 已完成（批2；修复 = `flex-shrink:0→1`+`min-height:0` 收口；J1-DOM 三档+混合+展开全绿；回归 7/7；变更档 `20261005_模块0_F18A2委派区吞行修复.md`；过程详 → 归档 11 §T2） |
| A3（E3 三源一致） | [P-C] | general | 三源归一口径 + J3-DOM 绿 | A3.2 = ses_ef58e1edcffe0OQtcs5PEVgyYU；A3 主 = ses_ef5638b4affewx6F93whR6nuGy | `note.md` | A2 完成点 | 已完成（批3；数据源切 `useDelegatedSessions` + `data-delegation-key` 锚；判据 `S_bar ⊆ S_left`+无重复；RED 8/8 → GREEN 8/8 + 回归 24/24；变更档 `20261005_模块0_F18A3渲染面三源一致接线.md`；过程详 → 归档 11 §T3） |
| A4（E4 纯函数） | [P-A] | general | 聚合接线 + `subagentBatch.test.ts` 扩展（阈值 6/role 轴） | ses_ef59ac808ffeudIVTOiezjrKNL | `note.md` | 本支线启动点 | 已完成（批1；`collapseDelegationSections` + 8 新用例 17/17 绿 + 回归绿；变更档 `20261005_模块0_F18A4委派聚合纯函数接线.md`；过程详 → 归档 11 §T4） |
| A5（E4 UI） | — | general | 折叠收纳 UI + J4a/J4b 绿 | ses_ef554eeeeffe82kT37HbA12YTi | `note.md` | A4/A2 完成点 | 已完成（批4；节级折叠提示行 + OmittedBadge 双面 + i18n ×4；RED 4+2 → GREEN 5/5+4/4 + 回归 39/39；变更档 `20261005_模块0_F18A5归类收纳UI接线.md`；过程详 → 归档 11 §T5） |
| A6（A 组收口） | — | 主线程（非subagent） | CP-F18-1/2 对账 + 测试证据 | 主线程（非subagent） | `note.md` + `f18_a6_*` | CP-F18-1 | 已完成（合并终跑 76/76 + typecheck 0 错；CP-F18-1/2 达成；过程详 → 归档 11 §T6） |
| B1（二次规划） | — | 主线程（非subagent） | 重写判据/脚本/checkpoint | 主线程（非subagent） | `note.md` §四 + 主控 §三 | A6 完成点 | 已完成 |
| B2（F16 复核） | — | general | 渲染类判据复核结论（F16 观测面）+ A7 修复 | R1=缺失（前任会话网络中断，task_id 未回传）；R2/R3=`ses_ef4d61d62ffeL274TSy6p53iO7`；A7+J3尾=`ses_ef49e7cadffeW4abj3zuADiNLL` | `note.md` + `test_reports/f18_b2*`/`f18_b2c_*` + 变更档 ×2 | B1 完成点 | 已完成（CP-F18-3 达成） |
| A7（追加修复） | B2 | general | `AgentSidePanel.tsx:30` 恒裁修复 + 通道 A/B 证 | `ses_ef49e7cadffeW4abj3zuADiNLL` | 变更档 `20261005_模块0_F18A7侧栏50px恒裁修复.md` + `AgentSidePanel.f18a7.test.tsx` | CP-F18-2 | 已完成 |
| B3（交付闭合） | — | GN-004 | 交付前审查结论 + 人类终审 | `ses_ef485e644ffeMYrDxCCLXwsG5M`（警示放行，2026-10-05） | `note.md` §六 + GN-004 报告（本会话留痕） | CP-F18-3 | 已完成（人类终审 [V] 批准闭合，2026-10-05） |

> 说明：`actual agent id` 一列**禁止填状态描述**，须填该 subagent 被拉起后的真实标识符（opencode = task 工具返回的 `task_id`，形如 `ses_...`）；未启动保持「待回填」。B 组在 F16 就绪前不启动（前置门）——**F16 已于 2026-10-05 闭合 ⇒ 前置门就绪，B 组随本轮执行**。`subagent_type` 标签 2026-10-05 已按 opencode 口径更正（原 `parallel-sub-agent`/`general_purpose_task` 残留 → `general`，沿 F16 GN-004 观察项②同口径）。
