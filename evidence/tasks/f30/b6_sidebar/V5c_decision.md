# f30 V5c 裁决记录（「智能体」侧边栏切除判定）

> **裁决人**：人类（2026-10-17，W1 裁决批）；**记录**：主线程。
> **依据**：f30 spec §2.1 V5c / §三 C-S；D1 刺探报告（`test_reports/f30/b6_sidebar/README.md` §四 候选 A/B/C）；裁决批材料经 GN-004 T2 独立审查 = 警示放行（`ses_eb66d93afffeBzIM4Jz3a64Sxk`）。
> **落点**：本文件（f30 tasks.md §三「V5c → `test_reports/f30/b6_sidebar/V5c_decision.md`」指定）。

## 一、裁决结果

1. **主选项 = A 全切（含硬前置）**——用户可见「智能体」独立入口全移除，统一 eureka 单一入口：
   - 移除面：左栏 `agents` 图标 + 顶栏 `agents` tab + 页内「智能体」tab（D1 §3.2-A 影响面清单）。
   - **硬前置（同批落地，不拆）**：
     a. 补左模式 eureka 入口（现火箭按钮仅顶栏模式存在——`TabContainer.tsx:286` 唯一挂载）；
     b. 处置 agent 管理面去向（新建/切换/设置）。
   - **落位**：B6 批次；D5 拟拆 **D5a**（方案/明细产出 → 呈简裁）→ **D5b**（全切实施）。
2. **附带范围 = 一并裁撤（先出明细再裁）**——cherry 出厂残留功能（code-agent 管理面 / TasksSettings 跳转 / NavigateTool 引用）先产明细清单 → 逐项裁撤（归 B6 后段或清理批）。

## 二、后续动作

- D5 重构登记 → f30 tasks v8；R1 启动（D3 / D4 / D5a）。
- C-S 验收口径按 A 全切执行：冗余入口消失 + eureka 入口完整（**含左模式**）。
- D10（B6-i18n）在 D5b 后按 i18n 令牌序执行（`agent.sidebar_title` / `common.agent_one` 文案面）。

## 三、裁决回执（2026-10-18）

- **人类答复（逐字）**：
  - 「我感觉好像对齐了我意图，但又没有对齐我意图。很多机制部分问题不大，但是我感觉不是一回事。你说的三个入口等问题，都是对的。而且我意图也是修掉这些问题。问题是，我的想象中做法，应该是有一个简洁和显著的能"拨动"的按钮。拨到这边，就是正常的原始的cherry chatbox；拨到另外一边就是满血eureka状态。它即是开关，而是状态二元展示器。我并没有感觉你全局的方案有对齐我的意图，有微妙的偏差」
  - Q1/Q2/Q3：「应该理解我上一问回应的内容，融汇贯通来设计会话栏呈现。这是一个硬前置，但这不应该是一个我裁决的问题，而是结合了我的意图之后，明确顺延推演出来的一个方案」/「同上一问。前提已经发生变化」
  - Q4：「这个我没看懂。是不是cherry残留的agent内容？还是什么东西？如果是cherry残留而不是我们的机制，我们没用上的该切就切干净。不要留」
- **重定向说明**：
  1. **核心意图 = 「拨动开关 / 状态二元展示器」**（= Madoka 层启闭，AGENTS §5.4）——**会话栏呈现须由该意图融汇贯通、顺延推演**；Q1/Q2/Q3 式逐题呈裁就此取消（「前提已经发生变化」）；
  2. **三个入口清理仍然成立**（人类确认「都是对的」）——全部**被开关设计收纳**（不是否决，是并入整体方案）；
  3. **Q4 三项先核性质、再定切/留**：cherry 残留且未用 → 切干净；仍是机制 → 保留待议。
- **本轮产物指针**（全部落 `test_reports/f30/b6_sidebar/`）：
  - `D5a_r2_plan.md`（§0 意图对齐声明 / §1 开关设计 / §2 会话栏推演〔三入口收纳 + 火箭归宿 + AgentRow〕/ §3 机制模型 / §4 关闭态设计 / §5 开启态 / §6 清理面保留对照 / §7 Q4 性质核实 / §8 跨支线交叠 / §9 风险与 D5b 拆分 / §10 自我审查表）
  - `D5a_brief_r2.md`（**整体确认呈裁页**：①批准整体方案 ②修正后批准 ③需重大调整；不再拆细题）；`toggle_design/`（01 两态 · 02 左模式 · 03 顶栏模式 · 04 会话栏 · 05 两世界图，共 5 SVG）
  - 台账：f30 `tasks.md` **D5a-r2** 行（resume `ses_eb5fc3b50ffelWU2WXF2Muiqam`）
- **Q4 结论摘要**：① AgentModal 二型选择 = **保留（在用机制**：code-agent 首启自动建 + 同核链路）；② 任务日志跳会话 = **保留功能、接线开关**（`enterEureka()`）；③ NavigateTool `/agents` = **切干净**（显示层 + 主进程白名单；后者为主进程写面扩张登记项）。
- **后续**：人类**整体确认** → D5b（α 开关基座 → β 清理面 → γ 会话栏/管理面 → δ 验收）；跨支线登记（f26 载波对齐与挂点差异、f29/f25 跨波）与写面扩张授权随批准一并落。

## 四、批准回执与实施指令（2026-10-18）

- **人类答复（逐字）**：「我想了一下。整体方案批准。但icon方面我有个新想法。我们现在的logo不是由圆矩形和圆形，变换组合出来一个"E"的形象吗？能不能做一个动效。在chatbox的时候就没问题按原计划。但一旦进入中间过渡形态，就有那个"E"的矩形在，然后那个圆就不在，然后有三个"弧线"（作为找信号的意象），然后完事后，最后那个小圆从右向左飞进那个E内恰好就形成我们的logo。就是chatbox就是云的聊天的icon没问题。从chatbox转eureka，就是先有个E，然后有信号呼吸，同时blackbox有个动效，然后完事了，blackbox演出完毕，那个小圆同时也飞进那个E里，形成完整的logo。反过来，从eureka转到chatbox，就是先那个小圆从logo内从左向右飞走，然后又三个信号弧呼吸出现，完事后又流畅地变成chatbox和聊天云。也就是，火箭不要了，直接从logo开始动手」
- **重定向与决议**：
  1. **整体方案 = 批准**（两世界模型 / 开关一等公民 / 三入口收纳 / AgentRow / 关闭态口径等全案通过）；
  2. **开关视觉主体改为「logo 动态变换」**（chatbox=聊天云 / eureka=完整 logo；前向 = 云退→E 出现（圆不在）→三弧呼吸+blackbox 演出→圆右→左飞入；反向对称；**火箭弃用**）；
  3. **G-BB 联动政策 = G-A**（DOM 观测 `[data-blackbox="bringup"]` + 无演出兜底节拍；**零模块10 改动**；「每次 engage 重放」留 f26 W2 登记）；
  4. **交互 = 单击翻转+落位**（r2「拨向某侧」语义随滑块形态退役）；
  5. **U13/写面落账**：f26 挂点以「全局左上区」为准（f30 侧已记录；f26 侧登记归主线程）；主进程写面扩张（`assistant.ts` 白名单）已授权并执行；Q4 三项按核实结论执行完毕；i18n 新 key `eureka.madoka.*` 与 D9/D10 避让。
- **实施（D5b α→β→γ→δ）= 已完成**：
  - 通道 A：红基线（`channelA_red_run1.txt`）→ 绿 **26/26**（迁移 '210' 4 用例 / madokaCore 10 用例 / 静态断言 7 条）+ typecheck node/web **RC0** + 回归 `AgentSidePanel.f18a7` 2/2、`AgentPage.f21r8f2` 6/6；
  - 通道 B（offset 30 幽灵口失败 → **offset 31**）：器械自检（owner 对账+锚命中）→ J1~J6 全绿（含 **真实点开关 engage 实况**：engaging→idle、落位 `#/agents`、AgentRow、U6=on）+ 反向 eureka→chatbox 全序列留证（`reverse_live_check.json`）；已按本树清场、OFFSET_REGISTRY 领用+释放双行。
- **产物/证据指针**：`test_reports/f30/b6_sidebar/` → `D5b_animation_spec.md` · `blackbox_survey.md` · `animation_demo/index.html` · `D5b_anim_brief.md` · `d5b/**`（progress / pre_change / 各组证据）；台账 → f30 `tasks.md` **D5b-anim / D5b-impl** 行（resume `ses_eb5fc3b50ffelWU2WXF2Muiqam`）。
- **开放项**：① 动效实机观感与微调（人类预览 demo / 实机；「同会话二次 engage → 兜底节拍」参数一处可调）；② G-B（每次 engage 重放）留 f26 W2；③ 「首演对齐 vs 兜底」时间窗在采样粒度下不可区分（细粒度证据留后续）；④ D5b 交付验收（GN-004 + 人类）归主线程。

## 五、动效观感通过回执与收尾批登记（2026-10-18/19）

- **人类答复（逐字）**：D5b 动效观感 =「**通过**」。
- **收尾批执行摘要**（2026-10-18/19；详情见 f30 锚点与各证据目录）：
  1. **B4（D7 + 追加批）= 已完成**：`UPDATES_DISABLED` 单点门控（`AppUpdater.ts:24`：构造器早退 + 四入口门控）；`electron-builder.yml` publish 块移除；`dev-app-update.yml` 中性化；三处 `UpdateAppButton` 挂载移除；**About 页更新区移除**（追加批；`AppUpdater.test.ts` 重写为新语义 **25/25** + **四格判别矩阵红证 7/7**——未弱化）。通道 A 红（15→）绿 **17/17**；typecheck node/web RC0。通道 B（合并 dev 批）：连接表全 loopback、触发用例 `update check skipped` + **零新连接**、About 无更新入口——**red-green-ok**。
  2. **i18n 令牌链（D8→D9→D10）= 已完成**：scan 红基线 **436 → 收口 244**（−192 = i18n 160 + 组件 32；白名单 57 不变）；translate 9 件 **219 ops** 同步；`agent.sidebar_title` →「**Eureka**」/ `common.agent_one` →「**Eureka Agent**」；244 残余逐项归类入 `b5_copy/d9/residual_inventory.md`。`i18n:check` 历史失败前后同因（分账在案）。
  3. **通道 B（波 2 合并 dev 批，offset 32；领用前 bind 实测）**：四域 **red-green-ok**——B4 网络 / D9 DOM 文本（六面 0 命中）/ D10 命名面（tabs=[首页, Eureka]，全页无「智能体」）/ 回归（开关默认 chatbox、无冗余入口）；B3 视觉子项 = 环境不可判定（如上节）。
  4. **微修批**：托盘 tooltip → 'Eureka Agent'；`cherry-text-logo.svg` → `eureka-text-logo.svg`（+import 同步）；断言红绿 + typecheck 双 RC0。
- **GN-004 观察项处置（O1~O5）**：O1/O2/O3 → `D5b_animation_spec.md` **就地改注 + §9 改注登记**（反向 **3.76s** 实装口径；**顺播为准**声明 + 理由；载体收敛 `useMadokaMode`+`madokaCore`、`--sp` 仅 demo、f26 对账登记）；O4/O5 → 原文未随批传递（检索未得），`note.md` 已落延伸备忘并**待主线程补传校勘**。
- **后续**：D5b/收尾批交付验收（GN-004 T3 + 人类）归主线程；残余（U12 族批 / 提供商品牌面〔CherryIN·CherryAI〕/ 死键 13 项 / `resources/**` 面外项 / i18n:check 历史失败）见 f30 `note.md` §⑤（U14/U15）。
