# GN-004 独立审查报告 —— F20 B6 代码批预审（终验装载前）

> 审查类型：T2 关键检查点审查（四代码批 + 一报告，通道 A 自验绿后的装载前预审）
> 审查时点：2026-10-07（B6-3d 双批收笔后、主线程受控重启装载前）
> 审查者：GN-004（`subagent_type='GN-004'`，无知之幕独立线程）
> 输出协议：六字段（§一~§六）；结论 = **警示放行（CAUTION-PASS，无 [SOFT_BLOCK]）**

---

## 一、审查对象

| # | 批次 | 变更档 | 代码写面 | 批次状态声明 |
|---|---|---|---|---|
| 1 | B6-2b C1 渲染实施 | `20261007_模块8_F20B6C1半终止态与收口.md` | `store/subagentStopIntent.ts`（新 151 行）+ Inputbar/AgentChat/SubagentBlock/DelegationGroup/delegationAbort + 三语 i18n + 2 测试文件 | 已完成（含 §5.2 器械假绿终验更正） |
| 2 | B6-2c C1-3 停链压缩 | `20261007_模块0_F20B6C1停链压缩.md` | `EurekaAgentService.ts`（+106：短路三腿 + 开关 + 重试常量） | 已完成（代码相 + 通道 A） |
| 3 | B6-3d-A 渲染回调守卫 | `20261007_模块8_F20B63d渲染回调修复.md` | `baseCallbacks.ts`（F-1 守卫）+ `subagentCallbacks.ts`（F-3/I-3 re-put 守卫） | 已完成 |
| 4 | B6-3d-B 主进程修复 | `20261007_模块0_F20B63d主进程修复.md` | `EurekaAgentService.ts`（F-5 保守化 + C1-3 并行化/确认尾压缩） | 已完成（代码相 + 通道 A） |
| 5 | B6-4 三态框架报告 | `20261007_模块0_F20三态框架定稿呈裁.md` | 零代码（只读分析 + 呈裁） | 已完成（呈裁点 D-1~D-4 待收口批复） |

---

## 二、读取实体（独立读取，非执行者摘要）

**计划基线**：F20 `spec.md`（含 §5.1 P1' v3 / §十四）、`note.md`（126 行全文）、`tasks.md`（全文含台账）、`checklist.md`（B6 段 + 红线段）。

**五份变更档**：全文逐档读取（见 §一 路径）。

**产品代码（逐处实读）**：
- `cherry-studio-v1.9/src/renderer/src/store/subagentStopIntent.ts`（151 行全文）
- `cherry-studio-v1.9/src/renderer/src/services/delegationAbort.ts`（237 行全文）
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（L130-166 常量区 / L2090-2164 E23+F-5 / L3390-3489 三腿预检 / L3491-3582 stopGovernanceChild 短路分支 / L3680-3799 级联并行化与 kernel 腿）
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/baseCallbacks.ts`（L120-249 onError 区）
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`（586 行全文——含 R4a/R4b/R2 机制对照）
- `SubagentBlock.tsx` / `DelegationGroup.tsx`（锚与计数区 grep 实读）、`AgentSessionInputbar.tsx`（L398-432）、`AgentChat.tsx`（L595-625）、`subagentState.ts`（L211-228）、三语 locales（JSON 实读）

**契约**：`public/schema/subagent/subagent_state.schema.json`（168 行全文实读；本会话对 public/** 的 bash 操作被权限闸门物理拒绝——deny 规则实测生效）。

**git 工作树**：`cherry-studio-v1.9` 仓 + `opencode` 仓 `git status/diff`（含 opencode 八个改动文件的 mtime/内容归属核对）。

**测试证据原始输出**（23 项在盘，抽验 11 项）：`c1t_red_pre.txt` / `c1t_green_post.txt` / `c1_3_red|green|affected|regression|solo|tsgo_node|tsgo_node_negcontrol.*` / `c1_3_d_red|green2|affected|regression|solo.*` / `b6_3d_a/f1_red|f1_green|f3_red|f3_green|newtests_final|surface_regression|renderer_browser_full|tsgo_web.*` / `c1_final_acceptance/SUMMARY.md`（149 行全文）+ `test_reports/f19_live/e3_e1_verify_reg_renderer_full.log`（f18a5 同签名先行证据复核）。

**协同 MD**：`20261007_模块0_F20F19_终止语义与集群事件架构协同.md` §6.2-1/§9.3/§9.6/§9.7/§十/§十一（写者分权表与 R2/R3 修订原文）。

**文件系统时间线**：五档 create/mtime + 九个代码文件 create/mtime（先写后改核验）。

---

## 三、核心证据（逐项，含条件编号）

### 3.1 变更档合规 + 先写后改 [HC-1][HC-3][SC-2]

- **s302 合规**：五档 frontmatter（timestamp/issue_id/status/related_files/affected_modules）齐、四章结构齐（B6-4 为分析呈裁报告，无代码变更，结构随体裁——纪律声明 + 三段交接在档）、结果回填齐、命名 `YYYYMMDD_模块N_*.md` 全合规。issue_id 无冲突（模块8-20261007-01/02、模块0-20261007-02/04/05）。
- **先写后改时间线（create time 核验）**：
  - B6-2b 档 create **02:23:37** → 代码 mtime 02:26:50（新 store）~02:29:49（i18n）✅
  - B6-2c 档 create **03:02:47** → B6-3d-B 档内自证「编辑前目标文件 mtime = 03:06:29」与本批证据时序（red 03:03 → green 03:04）互洽 ✅
  - B6-3d-A 档 create **16:20:26** → baseCallbacks 16:20:50 / subagentCallbacks 16:27:00 ✅
  - B6-3d-B 档 create **16:25:10** → EurekaAgentService 16:32:39 ✅
  - B6-4 报告 15:07:05，零代码触碰（related_files 全为只读引用）✅

### 3.2 写者分权表 [HC-1][EC-2]

权威表 = 协同 MD §9.3 修正1（两线共识采纳，§10.1-1）：

| 写入者 | 允许覆盖 | 禁止覆盖 |
|---|---|---|
| restore/直播帧 | UNKNOWN + legacy | DONE/FAILED/**WRITING** |
| 确证级终态写入者 | WRITING/UNKNOWN/legacy | DONE/FAILED |

**实码核对**：
- 确证级（`delegationAbort.ts:186-215` `writeAbortTerminal`）：`terminalProtected = succeeded|failed|cancelled`（`coerceLegacyState` 将 legacy SUCCESS/ERROR 归入）⇒ 受保护块只落 `failureReason`、不写 `status`；可覆块写 `status+decision(+failureReason)`——**与表逐字一致**（cancelled 亦保护 = 比表更严半档，安全方向）。
- restore 侧（`subagentCallbacks.ts:95-126` `rePutGuardSkips`）：I-3 = 现值 ∈ {DONE,SUCCESS,FAILED,ERROR} ∧ 入参非终态 ⇒ 跳过；F-3 = 现值 WRITING ∧ 入参 UNKNOWN ⇒ 跳过；同态幂等重放（unknown↔unknown / writing↔writing）放行——**与表一致**（「禁 WRITING」实现为「禁把 WRITING 改走」而非「禁触」，同态 put 无降级、有测试用例钉定）。

### 3.3 T-13（unknown 不写 FAILED / unknown ≠ 已停）[HC-1]

- 渲染层：`pollAbortConfirmation`（delegationAbort.ts:132-178）——无证据（`!result.ok || !result.status`）⇒ `continue`；`settle.to === 'unknown'` ⇒ `continue`；轮询耗尽 ⇒ 静默返回不写。✅
- 主进程：短路分支注释明示「T-13 口径不放宽」；unknown 回收腿保留（预检不确定回退面）；kernel 腿 `idle === false ? 'failed' : 'unknown'` 三态保持（EAS:3764）。✅

### 3.4 R2 守卫（发射点单点 + F19 R2 机制相容）[SC-2][EC-2]

- 发射点：短路路径与原两停路径**均经 `childSessionCoordinator.stop(...)` 返回确证**（EAS:3532/3550/3568）——`stopGovernanceChild` 仍为全场景共用确证原语；kernel-only 腿子集不相交过滤 `!registryKernelIds.includes(id)` 实读证实（EAS:3724）——与协同 MD §11.1-2 独立复核同构。B6 批未引入第二终态发射点（C2 帧未实施）。✅
- F19 R2 覆盖机制：`reconcileRestoredTerminal`（subagentCallbacks.ts:310-368）逐行核对**零改动**——coverable = UNKNOWN/SUCCESS/ERROR、只升终态、终态写通 Dexie 全部原样。✅

### 3.5 开关回退完整性（B6-3d-B「红线逐字保留」逐字对照）[EC-1]

- 开关：`STOP_TASK_SHORTCIRCUIT_OFF` 头部短路（EAS:3454）——off/0/false ⇒ 预检整段跳过回原两停。✅
- 三腿判据：B6-2c 版「①kind 门控 ②桥 ok===false ③对账 ok:true」——B6-3d-B 版终式 `bridgeAbsent === true && reconciled !== null && reconciled.ok === true`（EAS:3488），**判定语义逐字保留**；各腿超时/异常弃权值全部取向「不短路 ⇒ 回退原两停」（腿① abstain='unknown'→false；腿② abstain=false；腿③ abstain=null→false）。✅
- 与 B6-2c 版的实际差异仅 = B6-3d-B 档 §2.2/§2.4 明示的变更面（腿②③ Promise.all 并行 + 超时上界 + confirm 节奏参数注入）；治理首停腿保持默认节奏（EAS:3550-3556 无 confirm 参数——开关回退时原两停节奏不变）。✅
- 幂等：协调器在途去重/终态短路未触（`ChildSessionCoordinator.ts` 两批零改动）。✅

### 3.6 public/schema 零触碰 + B6-4 零契约变更声明核验 [EC-2][SC-3]

- 实文核对：`subagent_state.schema.json` v1.0.0——`states` minItems/maxItems **9 冻结**（:11-18）、`failureKinds` 含 `human_aborted`（:35-42）、转移表含 `running/blocked→settling` 与 `settling→终态`（:53-54）、`isRunning` const 含 settling（:124-126）——**B6-4 §1.1/§1.3 全部引用行号与实文吻合**；三态映射（propagating→settling、terminal→failed(human_aborted)/cancelled、action 不占状态机）确为零新增枚举/零新增边/零 s0601 需求。✅
- 结构性佐证：本 GN-004 会话对 `public/**` 的 bash 访问被权限闸门物理拒绝（deny 规则实测生效）——写面零触碰具备结构性保障。✅

### 3.7 opencode/** 零改动（B6 批窗口）[EC-2]

opencode 仓工作树确有改动，逐文件归属核对（mtime + diff 内容）：

| 文件 | mtime | 归属 | B6 窗口（10-07）触碰 |
|---|---|---|---|
| `packages/core/src/tool/edit.ts`/`write.ts` | 2026-08-11 | S1 授权定向修复（AGENTS.md 明载） | 无 ✅ |
| `packages/opencode/src/tool/edit.ts` | 2026-08-16 | 调试插桩残留（`#region debug-point B`，见观察项 O-2） | 无 ✅ |
| `src/tool/task.ts`/`agent/subagent-permissions.ts`/`test/tool/task.test.ts` | 2026-09-25 | D8 裁决批（todowrite deny 移除，注释内载裁决日期 2026-09-24） | 无 ✅ |
| `bun.lock`/`package.json` | 2026-08-07 | 环境安装期 | 无 ✅ |

**判定：B6 四批对 opencode/** 零改动成立**（全部改动早于 B6 窗口 ≥12 天）。工作树残留本身登记为观察项 O-2（非本批因果）。

### 3.8 F19 共域共修（subagentCallbacks.ts）[EC-2][HC-3]

- R4a（`hasRestoredBlockInTopic` :274-288）/ R4b（`convergeDelegationRowsByIdentity` :179-203）/ 确定性键重键（:457-476）**零改动**；本批改动 = `persistSubagentBlockCreated` 写入链前置守卫（:156-169）——幂等去重与确定性键语义不被破坏（守卫读键 = 同一确定性键 `block.id`，put 被跳过时连带跳过 R4b 收敛，方向正确：「未写入不得删他人行」）。✅
- 登记完备性：B6-3d-A 档头「共域文件共修登记（显式）」段（F19 已闭合 2026-10-07 人类终裁 + 无在飞批确认 + 双向登记声明）+ note.md L65 同步登记——**双向留痕在档**。✅

### 3.9 测试证据链（RED/GREEN 两跑真实性 + 数字对账 + tsgo 双侧）[EC-3]

**RED 真实性抽查（5 处原始输出，含要求指定的 3 处）**：
1. `c1t_red_pre.txt`（B6-2b）：真 AssertionError 在场——计数断言 `expected '3' to be '0'` / `expected '1' to be '0'`（组头双计数器/UNKNOWN 口径反事实红锚）。
2. `c1_3_red.log`（B6-2c）：AssertionError ×4 = 档称「4 failed / 4 passed」（T-1/T-2 治理首停实发 + T-7/T-8 无重试红锚）。✅
3. `c1_3_d_red.log`（B6-3d-B）：AssertionError ×7 = 档称「7 failed / 17 passed」。✅
4. `f1_red.log`（B6-3d-A F-1）：`expected 'writing' to be 'error'` ×2 案——反事实期望与守卫方向严格相反（有区分力非恒真）。✅
5. `f3_red.log`（F-3/I-3）：`expected 'writing' to be 'unknown'` / `'done' to be 'writing'` / `'failed' to be 'writing'`——与档称红锚逐字一致。✅

**受面/全量数字对账（ANSI 剥离后逐项复算）**：
- B6-2c：受面 **73/73**（5 文件）✓；全量 **269/270**（1 failed = `SessionMessageService.e1e2abort`——solo 复跑同红在档 + `vi.mock('../EurekaAgentService')` 整体替身因果论证成立）✓。
- B6-3d-B：受面 **89/89**（6 文件）✓；全量 **277/278**（同一基线红）✓；模拟计时（并行 156→0ms / 确认尾 2076ms→150ms）有 `c1_3d_timing_sim.txt` 在档。
- B6-3d-A：受面 **14 文件/111 全绿** ✓；browser 全量 **47 文件/320 用例/316 通过/4 失败** ✓——失败 4 ⊆ C1 终验登记既有基线红（f18a5×3 + IdePanelBatch3 E6；AgentChat TDZ 仍在 Failed Suites；IdePanel#2 本跑转绿 = 净改善）；文件 46→47 增量 = `AgentPage.f21r8f2`（F21-R8 外部批白名单，非本批）——**基线口径一致、零本批新增红**。✓
- **f18a5 既有红先行证据独立复核**：`f19_live/e3_e1_verify_reg_renderer_full.log`（10-05 16:23）实测命中同签名 `to have a length of 8 but got 16` ×6——先于 C1 落码（10-07 02:0x）约 34h，器械假绿归因三件套（先行同签名 + 机制不相交 + 双跑法翻转 `dg_solo.log` vs `dg_solo_barenode.txt`）成立。✓
- **器械假绿更正闭环** [P5]：B6-2d 发现 B6-2b bare-node 跑法假绿 → B6-2b 档 §5.2「〔B6-2d 终验更正〕」段已落（含终验口径 46/314/309/5）——修正回路闭合。✓

**tsgo 双侧**：node EXIT 0（`c1_3_tsgo_node.txt` 16:34）+ **器械负控**（`c1_3_tsgo_node_negcontrol.txt`：注入 TS2322 → exit 2 且错误行命中目标文件 + sha256 恢复前后一致）——观测动作发生性自证成立；web EXIT 0（`b6_3d_a/tsgo_web.txt` 16:32 + `c1_final_acceptance/tsgo_web.txt`）。B6-2d 终验另载 tsgo node 瞬态 EXIT 2 归因链（F21 R8-6 在飞窗口，时序三锚在档，落位后复跑 0）——如实登记。✅

### 3.10 B6-4 报告核验 [SC-1][SC-3][EC-6]

- 零契约变更声明 vs 实文：**一致**（§3.6）。Q1=A 的三依据（语义同构 / `subagentState.ts:219` stopping→settling 映射实读证实 / 备选否决）在码可查。✅
- 数字如实：MB-1 2/3 达标（350/228/44.7ms）不粉饰 + R1 超标 50ms 显式登记 + stopping=1≠3 根因如实 + MB-2 红独立归因不混入呈现框架。✅
- 呈裁形态：D-1~D-4 全部为判断题/选择题 + 推荐项；**无「已终裁」越权表述**（Q1/Q3/Q4「视为定稿」系如实转述人类 10-07 开工指令，D-1/D-2 仍保留终裁确认位于收口批复）。✅

### 3.11 假闭合扫描 [SC-3][HC-1]

- 三值纪律：B6-3 = **红**（如实）/ B6-3b = **当前不可判定**（如实）/ L-3b = **当前不可判定**（checklist 保留未勾 + 注记）——无沉默转绿。✅
- 勾选纪律：checklist B6-2 ①~⑦ 未勾——因 ⑦ 受控重启装载未做，**正确不勾**（under-marking）；无「同分钟批量打勾」形态。✅
- 台账：B6 各批 actual_agent_id 全行真实 `ses_*` 值；C2/B6-5 诚实「待回填」；第二落点/回退点全行齐。✅
- 证据在盘：23 项证据文件实测存在、时间戳与批次窗口吻合（§二清单）。✅

---

## 四、结论等级

## **警示放行（CAUTION-PASS）—— 无 [SOFT_BLOCK]、无阻断项**

- **SB-A（方向显著偏离）**：不成立——四批全部落在 tasks 6.2.0~6.2.4 / B6-3c 修复候选清单内，与协同 MD §4.1/§6.2 修订版逐文件清单对应。
- **SB-B（假闭合证据）**：不成立——所有「已完成」声明均有实体证据链支撑（本审查逐项复算）；两处自我翻案（器械假绿更正、tsgo 瞬态归因）为**诚实登记的加分项**而非缺陷掩盖。
- **SB-C（批量模板化确认）**：不成立——无 [V] 节点人类确认记录在本批范围内（B6-2 的装载授权与口径终稿均有人类 10-07 指令/裁定留痕）。

**观察项（5 条，不阻断，建议随收口批处置）**：

| # | 观察项 | 级别 | 处置建议 |
|---|---|---|---|
| O-1 | tasks.md SubTask 6.2/6.2.0~6.2.7/6.4 复选框滞后于台账与 note 完成记录；「当前未动工」旧句残留（tasks Task 6 头部）——under-marking（非过度标记），但合流对账时易生歧义 | 文档同步 | B6-5 收口时统一勾选/更正（note 为唯一进度源，现状不构成假闭合） |
| O-2 | opencode 工作树残留非 S1 授权面内核改动：`packages/opencode/src/tool/edit.ts` 调试插桩（`#region debug-point B`，2026-08-16，向 127.0.0.1:7777 发 debug 事件）——**先于 F20、非本批因果**，但属未清除的内核工作树残留 | 遗留登记 | 呈主线程登记处置（删除插桩或补授权留痕）；不归本批 |
| O-3 | B6-2b 档自身 tsgo web 证据文件 `c1t_tsgo_web.txt` 为空（2 字节）——该 claim 由 B6-2d 终验 `tsgo_web.txt`（exit=0）覆盖成立，但批内证据链有小瑕疵 | 证据链 | 收口时以 `c1_final_acceptance` 数字为 C1 终验基准（B6-2d §八-5 已提醒） |
| O-4 | B6-3d-B §2.2「两腿均只读无副作用」对腿③措辞欠精确：`settleTaskChildFromKernelTruth` 为幂等对账原语（可结算协调器状态，受自身可信门 + `EUREKA_TASK_CHILD_KERNEL_RECONCILE` 开关约束）；并行化后腿③在腿②否决时亦会执行（B6-2c 串行版不会）。语义安全（正确方向 + 幂等 + 门控），非红线违例 | 措辞 | 随收口批在档内补注一句（残余行为差异显式化） |
| O-5 | 数字链双口径（c1t 45/306 vs 终验 46/314）已由 B6-2d §六全量解释（+InstanceBadge.f21r8 外部批 + 跑法差异）——合流时须按终验口径对账，防误读 | 口径提醒 | 收口对账引用 `c1_final_acceptance/SUMMARY.md` 为基准 |

---

## 五、未独立验证项（仅基于执行者自述，未经独立验证）

1. **通道 B 实机数字**（停链 ≤1.8s、MB-1/MB-2 实测、G1 终判）——各批零进程操作，实机装载与排他终验复跑属主线程受控重启后窗口（本审查定位 = 装载前预审，该项按设计不在验证面）。
2. **e1e2abort 基线红的上游三档登记原文**（R8/F19R2/F19R4 档）未逐档打开——采信本批 solo 复跑日志（两批各自同红）+ `vi.mock` 整体替身因果论证；如需完全闭合可回溯三档。
3. **受面/全量套件逐用例断言内容**未逐条重跑——本审查复算了汇总数字（ANSI 剥离复算）、RED 原始输出真实性（5 处）、tsgo 双侧 + 负控；全部复算命令在档可重放（`run_vitest.py`/`run_tsgo.py`）。
4. **B6-3/B6-3b/B6-3c 探针证据 JSON 逐字节复核**——不在本审查对象（四代码批 + B6-4 报告）内，采信其报告 + note 三值登记。
5. **B6-4 引用的 B6-3 实测数字源头**（`b6_3_rerun_summary.md`）未逐字段复算——报告内三处「如实登记」段与 note 记录口径一致，方向性可信。

---

## 六、后续动作

1. **可继续**：主线程执行 6.2.7 受控重启装载（人类已授权 §10.5）→ F21 收官确认 → 排他终验复跑（G1 终判，探针按当日端口自检）→ B6-5 收口。
2. **收口批顺手项**：O-1 复选框/旧句同步；O-4 档内补注；O-5 口径基准引用。
3. **呈主线程/人类知悉项**：O-2（opencode 工作树调试插桩残留——先于本批、非本批因果，建议独立登记处置）；O-3（批内 tsgo web 证据空文件——由终验覆盖）。
4. 本报告不解除任何门闩：实机终验（通道 B）与 B6-5 收口（GN-004 + 主控 + craft + 呈裁 D-1~D-4）仍按 tasks Task 6.3/6.5 排程执行。

> 可证伪性声明：后续审查者读本报告 §二 读取实体清单 + 相同文件，应能复现 §三 全部判定（复算命令：各批 `*_redfirst.md` 与 `c1_final_acceptance/SUMMARY.md` §七；git 归属：`opencode` 仓 `git diff` + mtime；时间线：文件 create/mtime）。
