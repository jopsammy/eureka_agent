# Checklist —— F18 委派区呈现

> 勾选纪律：**[F16]** 标注项未过 F16 复核前**不得勾选**（标「当前不可判定」）；机测绿**不顶替**闭合。
> 机械活测 API：`d:/eureka_agent/deepseekapi.md`。测试命令：`pnpm test:renderer` / `pnpm typecheck:web`。

---

## 〇、启动与依赖前置

- [x] `[V]` 人类批准本支线 spec 三件套 + note（2026-10-05；开工指令同日下达）
- [x] 依赖 F16 声明已写入 spec 首部；二次规划协议（触发条件 + 待补清单 TBD-1~TBD-5）在位
- [x] 台账首行（8 字段）已登记；`actual agent id` 待回填占位正确（A1~A5 均已回填真实 ses_）

---

## 一、委派区「吞行」修复（E1）

- [x] 根因定位：`DelegatedList{max-height:30vh;overflow-y:auto}` @ `Sessions.tsx:474-481`；分节 `flex-shrink:0` @ `Sessions.tsx:457-463`；消息流收敛收起 @ `DelegationGroup.tsx:96-108`——**实证更正（A2）**：H1 机制成立但生产几何不可达（触发裁剪需视口 <~166px）；H2/H3 不成立；消息流侧 H4 = 既有能力（展开可用），判据改「既有能力确认 + 回归钉定」
- [x] 红先证：紧张几何（壳 200）下 N=8 末条不可达 **红**（`expected 301 to be less than or equal to 202`；`f18_a2_red.txt`）
- [x] **J1-DOM（不依赖 F16）**：N=1 每条可见或可滚动到达（无误报）
- [x] **J1-DOM（不依赖 F16）**：N=4 每条可见或可滚动到达
- [x] **J1-DOM（不依赖 F16）**：N=8 每条可见或可滚动到达（真实几何修前即绿 + 紧张几何修后绿〔`flex-shrink:0→1`+`min-height:0`〕）
- [x] 消息流收敛态仍可展开查看（I5「运行中不收起」未被破坏；修前即绿，钉定为回归资产 18/18）
- [x] `[F16]` 送显帧真值确认「末行人类可见/可滚到」（**B2-A7 绿 2026-10-05**：A7 修复侧栏 50px 恒裁（`AgentSidePanel.tsx:30`）后真 wheel 至底末条 bottom 560 ≤ vh 602、fold 行 562-588 全可见，trusted wheel 位移在案；修复前红 = 末条裁 8px + fold 不可见；证据 `f18_b2c_a7_green.json` / `f18_b2c_j1_wheel.json` / `f18_b2c_geom.json`；过程详 → 归档 11 §C1）

## 二、「返回主会话」死按钮清理（E2）

- [x] 死功能确认：按钮 `Sessions.tsx:405-414` → `onOpenParent` `:334-336` → `setActiveSessionId(parent_session_id)`；`store/runtime.ts:209-212` 无同值守卫；`AgentChat.tsx:268-271` effect 依赖未变
- [x] **J2a（不依赖 F16）**：点击「返回」后 `activeSessionId`/`navPath` 不变（修前绿实证 no-op：dispatch payload.sessionId === 当前 activeSessionId 同值写入）
- [x] ~~`[V]` 人类裁决~~ **人类已裁（2026-10-05）= 删除按钮**
- [x] **J2b（不依赖 F16）**：DOM 无 `DelegatedParentJump`（红→绿：修前 2 个按钮在 DOM 红 → 修后 7/7 绿）
- [x] `[F16]` 人类点击模拟确认「点了真的回去了」（**B2-A7 绿 2026-10-05**：trusted 进子视图 readonlyBadge=1 → BackButton 返回 → active 保持主会话（`f18_b2c_j2c.json`）；真实 dev 无 `DelegatedParentJump` 残留复核 deadBackInList=0；首跑一次 FAIL 判别 = 并行支线状态漂移偶发，与本修复无关；过程详 → 归档 11 §C2）

## 三、并行 subagent 一致显示（E3）

- [x] 三源并列核对：左栏 `useChildSessions.ts` / `SessionService.ts:531-546`（严格等值）；消息流 `useDelegatedSubagentBlocks.ts:19-38`（不去重）；状态条 `AgentChat.tsx:537-564`；渲染面 `Sessions.tsx:310-346`/`:358-418`、`Blocks/index.tsx:197-224`
- [x] 一致性判据定义——**口径定标（A3 实证）**：状态条 = running-only（全收敛后消失，`AgentChat.tsx:112-114`/`:510`）⇒ 严格相等在有已收敛条目时天然不成立，判据取 **`S_bar ⊆ S_left` + 无缺行 + 无重复**（键空间 = `childSessionId ?? ref:<ref>` ≡ batchKeyOf）
- [x] 红先证：深层孙辈委派（block 面有、DB 直接子无）→ 修前 `S_left=[]` vs `S_bar=["child-a","grandchild-1"]` **红**（`f18_a3_red2.txt` 8/8 红）
- [x] **J3-DOM（不依赖 F16）**：N=4 时 `S_bar ⊆ S_left`、无缺行、无重复
- [x] **J3-DOM（不依赖 F16）**：N=8 时 `S_bar ⊆ S_left`、无重复渲染（双源同 id 单行 + 同 ref 异 id 多路并列各自成项）
- [x] 未越权改 F19 状态表（接口边界 = `childSessionId`；`SessionService.ts` 零改动）；未误删「消息流不去重」的有意设计
- [x] `[F16]` 送显帧真值确认「委派区与状态条人类视一致」（**B2 绿 2026-10-05**：R1 DOM 机判 ×3（S_left 9 条无重复 / S_bar=0 全收敛合法退化已登记 / deadBackInList=0）+ 帧级合成（`f18_b2_j3_frame.json`+`.jpg`：同帧 10/10 断言 PASS，末条 560≤602、fold 562-588 可见、帧/DOM 条目数对照 9=9）；过程详 → 归档 11 §C3）

## 四、按类型归类收纳（E4）

- [x] 已接线既有聚合（`collapseDelegationSections` @ `subagentBatch.ts` + `DEFAULT_DELEGATION_WINDOW_LIMIT=6`；A4 纯函数层 17/17）
- [x] **J4a（不依赖 F16）**：超阈值（默认 6，人类已裁）按 `role`（人类已裁单轴）归类折叠 + 组头/提示行点击可展开（左栏 `data-delegation-fold-key` + 消息流组头直达全部）
- [x] **J4b（不依赖 F16）**：`omittedCount` 显式呈现（「还有 X 条已收纳」双面在 DOM；展开后被省略条目可见）
- [x] **J4c（不依赖 F16）**：阈值/归类维度可配（`delegationWindowLimit`/`windowLimit` prop 通路 + `classify` 注入；limit=3 ⇒ visible 3 + omitted 5 可复算）
- [x] 红先证：修前平铺无折叠/无 omitted **红**（`f18_a5_red_sessions.txt` 4 failed / `f18_a5_red_group.txt` 2 failed）→ 接线后绿（5/5 + 4/4）
- [x] 回归：既有 `sectionDelegations` 分节行为 + `subagentBatch.test.ts` 不破（17/17 + 四档合跑 39/39）
- [x] `[F16]` 渲染成功探针 + 点击模拟确认收纳人类可感知/可操作（**B2-A7 绿 2026-10-05**：isTrusted=true 当场证 + 展开 9→12 + omitted 徽标在场（`f18_b2c_j4d_trust.json`）；fold 行修复后 562-588 可见可点；R1 DOM 迁移证 14/15 兜底；过程详 → 归档 11 §C4）

## 五、串并行与 checkpoint

- [x] 车道 S（`Sessions.tsx`）串行执行：`A1(E2) → A2(E1) → A3(E3) → A5(import 收口)`
- [x] 并行组文件不相交：`[P-A] subagentBatch.ts` ∥ `[P-B] DelegationGroup.tsx` ∥ `[P-C] hooks`；并行上限已解锁（rules-0 §四-4 2026-10-05），文件级串行不变
- [x] **CP-F18-1**（非 F16 依赖部分机测闭合）**达成（2026-10-05）**——J1-DOM(三档)/J2a+J2b/J4a/J4b/J4c 全绿 + `subagentBatch.test.ts` 回归绿
- [x] **CP-F18-2**（N=1/4/8 每条可见 + 三源一致 + 收纳可展开）**达成（2026-10-05）**——J3-DOM（`S_bar ⊆ S_left`+无重复）全绿；A6 合并终跑 **renderer-browser 59/59（7 档）+ renderer jsdom 17/17 = 76/76 绿**（`f18_a6_combined.txt` / `f18_a6_subagentbatch.txt`）+ typecheck 本支线 0 错误（唯一 1 错 = F21 支线并行中间态 `idePanelHost.ts`，消融归因 `f18_a5_typecheck*.txt`）
- [x] **CP-F18-3** [F16]（人类视角复核闭环）**达成（2026-10-05）**——J1 绿（A7 修复后真 wheel 至底末条 560≤602 + fold 可见）/ J2c 绿（trusted 返回链）/ J3 绿（DOM ×3 + 帧级合成）/ J4d 绿（trusted 当场证）；含 A7 修复支线（`AgentSidePanel.tsx:30` 公式定高恒裁 50px → `100%`；过程详 → 归档 11 §C5）
- [x] **CP-F18-4**（GN-004 + 人类终审）**达成（2026-10-05）**——GN-004 `ses_ef485e644ffeMYrDxCCLXwsG5M` 警示放行（无 SOFT_BLOCK；观察项 6 已修正）；**人类终审 [V] 批准闭合**（同裁：craft 11 条全批入册）；残留 2 条登记为观察项（J3 动态态取样〔人类活测顺带复核〕/ 共享实例时点快照）（过程详 → 归档 11 §C5）

## 六、B 组二次深化（F16 就绪后）

- [x] 二次规划触发条件满足（F16 2026-10-05 闭合）
- [x] J1-人类 / J2c / J3-人类 / J4d 判据已按 F16 产出**重写**（note §四 判据表）
- [x] 复现脚本已重写（DOM 探针 → F16 观测面脚本：playwright 真实输入主轨 + 送显帧真值 + CDP cdp_lock 持锁纪律）
- [x] checkpoint 与串并行已重评（B2 单 subagent 结构性串行；B3 主线程 GN-004）
- [x] 结论落 note.md + 回填主控 §三

## 七、红线（任一违反即不合规）——**全项零违反（GN-004 C 项核对 + 人类终审 2026-10-05）**

- [x] **红线**：未改 `public/**`（GN-004 全目录 mtime 核对：最新 2026-10-03〔F16 期〕，10-05 零改动）
- [x] **红线**：未改 `opencode/**` 内核基线（GN-004 限深扫描零命中；九档零 opencode 记录）
- [x] **红线**：渲染类判据未经 F16 复核不得勾选闭合（四判据全经 F16 观测面：真 wheel/trusted 点击/帧级）
- [x] **红线**：未以机测结论单独顶替人类视角判断（B3 人类终审 [V] 独立裁闭合）
- [x] **红线**：`actual agent id` 未用状态描述替代真实标识符（tasks.md 台账全 ses_id 实录；R1 前任 = 缺失如实登记）
- [x] **红线**：未闭合项已显式标记（残留 2 观察项 + J3 动态态取样登记在案，非静默）
