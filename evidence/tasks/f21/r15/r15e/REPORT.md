# F21 R15 修复批 Lane R15E 证据报告：子会话首击加载优化（E 案）

> 体：lane R15E（渲染层）· 2026-10-11 · 变更档 = `.trae/documents/20261011_模块8_R15E_子会话首击加载优化.md`
> 发端 = F21 R15 立案（`.trae/documents/20261011_模块0_F21十轮问题登记与R15调查汇报.md` §二-E）+ m4 调查（`test_reports/f21/r15/m4/REPORT.md`）。
> 纪律：先变更档后代码（rules-6）；红先证两跑制（§4.13）；node 经 Python subprocess + 无窗 + 单跑 ≤290s（§4.16）；未重启 dev、未杀任何进程、未触 R15F/R15BC 已改文件语义。
> 证据根 = 本目录；改前快照 = `snapshots_before/` + `sha256_before.txt`。

## 一、结论摘要（TL;DR）

1. **A1 加载演出落地**：新组件 `SubagentLoadingIndicator`（呼吸三点 × 文案轮播 2.2s × reduced-motion 降级；锚 `data-subagent-loading` + phrase + motion + role=status）挂 `AgentSessionMessages` 消息区槽；条件 = `readOnly ∧ groupedMessages.length===0 ∧ (topicLoading ∨ kernelReconcilePending) ∧ !unavailable`——子会话冷开（GetHistory 0.37–9.6s 空白窗）全程在泊，首内容可见/拉取落位/unavailable 即撤。
2. **A3 先画本地 + 对账条落地**：本地子集（Redux store topic 投影；磁盘实证 agent 消息无 Dexie 持久层）在核对账在飞窗内持续在场（回归钉死 + 反事实红锚）；新增细条 `data-subagent-syncing`（「已先呈现本地记录，正在与内核对账…」）明示陈旧印象不静默，落位/失败即撤；对账合并语义复用 R15F（createdAt 归并 + keptLocal 去重，回归面锚定）。
3. **A2 预取评估 = 不实现**（详 §五）：预取会向已饱和的共享桥（24 worker 槽）叠加 hover 驱动查询，方向与 R15BC 降洪泛相抵；建议 B1 桥槽位解耦落地并观测余量后复核。
4. **数字链**：红先证 = 预修跑红（collect 红 + 4 断言红）；绿跑 = 10/10；回归 = browser ASM 族 43/44（1 = f19e5 R2C 既有红，与 R15F 基线与修后逐字恒同）+ jsdom 40/40 + 指示器族 8/8；typecheck:web exit=0。

## 二、修复点（file:line，终态）

| # | 文件 | 位置 | 内容 |
|---|------|------|------|
| 1 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SubagentLoadingIndicator.tsx`（新） | 全文件 | 演出组件：`SUBAGENT_LOADING_PHRASES`（4 条；首条「正在唤醒委派代理…」）/ 轮播 2200ms / 锚 `data-subagent-loading`·`-phrase`·`-motion`·`-dot`×3 / `role=status` `aria-live=polite` / reduced-motion 固定首条 + 动画 none |
| 2 | `…/AgentSessionMessages.tsx` | `:78` | 导入 `SubagentLoadingIndicator` |
| 3 | 同上 | `:134` | `SUBAGENT_SYNCING_TEXT`（对账条文案，内联中文 = E19 裁决②口径） |
| 4 | 同上 | `:594` | `kernelReconcilePending` 组件级冷拉取窗标记（state） |
| 5 | 同上 | `:230-241` | 冷分支置位 + **冷分支内层 finally** 收敛（不随 warm 重跑/cleanup 提前清零——E2 实测缺陷修正；卸载 setState no-op） |
| 6 | 同上 | `:705-721` | 判定：`reconcileInFlight` / `showDelegatedLoading` / `showDelegatedSyncing`；`showWorkingIndicator` 前置 `!showDelegatedLoading`（与 R14E 工作态演出互斥；主视图零变化） |
| 7 | 同上 | `:893-896` | 对账细条渲染槽（sticky 顶部，`HistoryUnavailableBanner` 同族） |
| 8 | 同上 | `:907` | 演出渲染槽（`ScrollContainer` 首子位，与 R14E 同位之后） |
| 9 | 同上 | `:978-987` | `DelegatedSyncingStrip` styled（sticky/z-index 2/12px） |
| 10 | `cherry-studio-v1.9/vitest.config.ts` | `:268-271` | browser include 登记两测试文件（测试设施单行追加） |

## 三、红先证（两跑制）

### 3.1 预修红跑（`red_pre_browser_r15e.txt`，rc=1）

- **组件单元（collect 红）**：`Failed to resolve import "../SubagentLoadingIndicator"`（组件不存在——与 R14E 红跑同型）。
- **接线集成（断言红，4 failed / 2 passed）**：
  - E1 `器械自检：演出锚命中 > 0（修前红：锚缺席）: expected null not to be null`；
  - E2 `在飞窗演出在场: expected null not to be null`；
  - E3 `本地先画 ∧ 对账在飞 ⇒ 对账条在场（修前红）: expected null not to be null`；
  - E6 `在飞窗演出在场（器械自检）: expected null not to be null`；
  - 恒等面（E4 warm 零拉取零条 / E5 主视图锚缺席）预修即绿（防过修护栏，非红侧）。

### 3.2 案内反事实红锚（AssertionError 捕获，绿跑日志留痕）

- 组件：A1「锚在场翻转为断言缺席」→ `expected <div …> to be null`；A2「轮播后断言仍停留首条」→ `expected '正在调取分身记忆…' to be '正在唤醒委派代理…'`；A3「降级断言轮播发生」→ `expected '正在唤醒委派代理…' not to be '正在唤醒委派代理…'`。
- 集成：E1 同上型；E3「本地先画判据翻转为断言缺席」→ `expected <div data-msg-id="local-u1"></div> to be null`；E5「缺席翻转为断言在场」→ `expected null not to be null`。

## 四、绿跑与回归数字链

| 跑 | 命令（经 Python subprocess） | 结果 | 日志 |
|---|---|---|---|
| 绿·新套件 | `vitest run --project renderer-browser <两文件>` | **2 files / 10 tests 全绿**（rc 0） | `green_browser_r15e_final.txt`（首跑 `green_browser_r15e.txt` 同数字；E2 曾检出窗标记提前清零缺陷 → 冷分支内层 finally 修正） |
| 回归·browser ASM 族 | filter `AgentSessionMessages`（9 files：f19e4 / f19e5 / f21r14cStick / historyPaging / r14e / r15e / r15f / sb5Idempotency / snapshotLoop） | **43/44 绿**；唯一红 = f19e5 R2C `expected [ 'a-empty', 'u1' ] to include 'a-content'`——**既有红，逐字恒同**（R15F 基线 `baseline_browser_e4_sb5_e5.txt` 与修后 `reg_browser_core.txt` 同签名；根因 = R13D coalesce 合并 id 锚，非本批） | `reg_browser_asmsg.txt` |
| 回归·jsdom（R15F 触碰面） | filters `AgentMessageDataSource.` `turnCoalesce` `AgentSessionMessages.r13d` `AgentSessionMessages.e19Banner` | **8 files / 40 tests 全绿**（rc 0） | `reg_jsdom_ds_coalesce.txt` |
| 回归·指示器族 | filters `AgentWorkingIndicator.r14e` `SubagentLoadingIndicator.r15e` | **2 files / 8 tests 全绿** | `reg_browser_r14e_indicators.txt` |
| 类型 | `tsgo --noEmit -p tsconfig.web.json --composite false` | **exit=0**（首次 2 处 mock 工厂类型错误 → 已修；复跑 0） | `typecheck_web_r15e.txt` |

## 五、A2 预取评估结论（只评估，不实现）

**结论 = 本批不实现；建议 B1（桥槽位解耦）落地并观测桥余量后再复核**。要点：

1. **对饱和桥的影响（关键否决因）**：m4 实证慢根因 = 共享桥 24 worker 槽饱和（busy 24/24、拒连 10061、739 TIME_WAIT、峰值 ~200 conn/s）；预取把「点击驱动」放大为「hover/划过驱动」——列表快速划动会给已饱和的桥叠加成批 history 查询，**加剧饱和窗口**（与 R15BC 负缓存收窄洪泛方向相抵）。
2. **收益有界**：仅在悬停停留 ≥ 全链时长的窗口提前首内容；饱和窗（1.3–13.4s）内预取自身也排队，收益不稳定。
3. **成本/风险**：per-候选 1 次 GetHistory（136–284KB）+ in-flight 去重 + TTL 缓存 + 失效联动（dirty/frameGap）+ 陈旧治理面；预取失败需静默降级。
4. **备选**：C1「打开即订阅 SSE 增量渲染，全量快照仅作后台对账」（m4 §四-C1）同后置 B1。
5. **若未来实施**（建议配方）：仅 hover ≥300ms + 全链单飞去重 + TTL ≤30s + 与 dirty/frameGap 联动失效 + 先测桥余量。**登记为跨批复核项。**

## 六、未闭合项（如实登记）

1. **通道 B（MDLT live）未跑**：本 lane 不占 dev（并行支线在用 + 渲染层 HMR 面判定留收口）；判据预告（冷开 ≤300ms 锚现形/全程在泊/首内容即撤；本地子集冷开细条在泊；unavailable 撤演出留 banner）→ **留合流收口批统一执行**（器械自检 = 锚命中数 >0）。
2. **文案待人类审**：`SUBAGENT_LOADING_PHRASES`（4 条）与 `SUBAGENT_SYNCING_TEXT` 已写入变更档 §2.3 供审；审后改单点常量。
3. **f19e5 R2C 既有红**：本批回归面唯一红，与 R15F 基线/修后逐字恒同（R13D 契约面，另案登记）。
4. **`BreathingDots` 公共原语未抽**（第三份呼吸点复制；m4 §6.2 建议）——登记为后续重构候选（本轮抽取牵动 R14E 已闭合两组件与测试，性价比低于单点复制）。
5. **桥连接风暴来源未归因**（m4 未闭合 #3）与 B1 槽位解耦 = 另一 lane/跨批；本批未触。
6. **COLD1/2 快速桩路径未定因**（m4 未闭合 #1）——与本批演出/对账条共存形态已在 E2 覆盖（桩出现 ⇒ 演出撤 + 细条接棒），但该桩的来源仍未定因（非本批范围）。

## 七、器械自检与纪律

- **器械自检**：E1「核拉取已发生（getHistoryCount==1）」+ 锚命中 >0；E2「首内容已渲染（data-msg-id 命中）」+ 拉取门在飞；E3 本地消息锚命中 + 拉取在飞；组件案每案先断言锚命中数 >0（观测动作发生性）。
- **§4.16**：全部 vitest 跑经 Python subprocess（`run_vitest.py`，creationflags=0x08000000 无窗），单跑 1.6–10.8s（≪290s），零常驻进程、零 dev 操作、零 kill；证据目录为本目录（`snapshots_before/` + 8 个日志 + 本报告 + `final_sha256.txt`）。
- **改前/改后指纹**：`sha256_before.txt`（2 件改前）/ `final_sha256.txt`（5 件改后，含新增 3 件）。

## 八、证据索引（本目录）

| 用途 | 文件 |
|---|---|
| 预修红跑（collect 红 + 4 断言红） | `red_pre_browser_r15e.txt` |
| 后修绿（终态） | `green_browser_r15e_final.txt`（含首跑 `green_browser_r15e.txt`） |
| 回归 browser ASM 族 | `reg_browser_asmsg.txt` |
| 回归 jsdom（DataSource/turnCoalesce/r13d/e19Banner） | `reg_jsdom_ds_coalesce.txt` |
| 回归指示器族 | `reg_browser_r14e_indicators.txt` |
| typecheck | `typecheck_web_r15e.txt` |
| 改前快照/SHA | `snapshots_before/*.before` / `sha256_before.txt` |
| 改后 SHA | `final_sha256.txt` |
| 跑批器 | `run_vitest.py` |
