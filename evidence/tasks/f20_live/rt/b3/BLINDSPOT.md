# F20 批3 双通道盲区闭合对照表（BLINDSPOT）

> 依据：主档 [`20261012_模块0_F20子会话委派态同构缺陷刺探.md`](../../../.trae/documents/20261012_模块0_F20子会话委派态同构缺陷刺探.md) §四（人类指令：明确指出双通道盲区）。
> 本批（Track T）交付 = MDLT 剧本 [`w_childdeleg.py`](w_childdeleg.py) + 本对照表 + 变更档 [`20261012_模块8_F20子会话测试资产批3.md`](../../../.trae/documents/20261012_模块8_F20子会话测试资产批3.md)。
> 闭合责任标注：**〔T〕**=本批资产闭合 · **〔M〕**=Track M（主进程 D-1/D-2/D-3）闭合 · **〔R〕**=Track R（渲染层 D-3/D-4/D-5/D-6）闭合 · **〔T+R〕**=联合闭合。

## 一、逐条映射

### 通道 A（过饱和机械化测试）盲区

| # | 盲区（主档§四原文摘义） | 闭合方式 | 责任 | 闭合判据（机判） | 状态 |
|---|---|---|---|---|---|
| A1 | 判据链覆盖面——task 工具 part 的 state 投影与委派卡状态链从未进断言集 | D-2 单测：`kernelMessagesToPersisted` tool part `pending/running` ⇒ 非终态（`block.status='running'` + `rawMcpToolResponse.status='running'`，兜底分支同构）；本批 w_childdeleg 每采样拍同录 `kernel_task_states`（kernel 真值 task part 状态时间线）供红绿对照归因 | 〔M〕+〔T〕 | M：D-2 测试对 running fixture 断言非终态、对 error/completed 断言不变（红先证：改前实现在 running fixture 上必须红）；T：`rec.samples[*].kernel_task_states` 字段在案 | M 轨落盘后闭合；T 侧字段已闭合 |
| A2 | fixture 终态偏置——夹具全部使用终态（completed），无「运行中 task part + 静默窗」夹具 | D-2 测试新增运行中夹具（pending/running task part + 静默窗形态，H1/H2 类缺陷在受控环境可见）；fixture 要求登记于此：**任何含 task/tool part 的夹具必须带四态变体（pending/running/completed/error），禁止只写终态** | 〔M〕 | M：D-2 fixture 含四态；改前实现在 pending/running 夹具上红（红先证） | M 轨落盘后闭合（fixture 要求已登记） |
| A3 | 子会话视图渲染整体出圈——子会话（委派卡/委派区）组件路径零测试覆盖 | R 轨补子会话组件测试（委派卡状态映射 / 委派区投影）+ D-6 锚；本批 w_childdeleg 从通道 B 侧覆盖「查看父A」场景面 | 〔R〕+〔T〕 | R：子会话组件测试落盘且四态映射有断言；T：w_childdeleg 场景机判可达（Wave 3 实跑证据） | R 轨落盘后闭合；T 侧场景面已闭合 |

### 通道 B（MDLT 机械活测）盲区

| # | 盲区（主档§四原文摘义） | 闭合方式 | 责任 | 闭合判据（机判） | 状态 |
|---|---|---|---|---|---|
| B1 | 断言域收窄——真栈判据只盯主会话信号链，子会话委派卡/委派区不在机判集 | w_childdeleg 判据 1/2：委派卡 `data-delegation-status` ∉ {succeeded,failed,cancelled}（窗内，Wave 3 实证后对齐九态）∧ 委派区 `data-delegation-area-running` ≥ born+1（Wave 3 跑2/3 实证修订：委派区绑主子树全员，旧「==born」口径假红）——判据纯函数 `judge_window_samples` + 红先证三组 fixture（done 卡判红 / area 失配判红 / 无锚判器械不可判定） | 〔T〕 | I8 三组 `criterion_valid=True`（--dry 已实证 3/3 PASS）；Wave 3 实跑窗内违例采样数机判 | **已闭合**（本批） |
| B2 | 场景矩阵缺口——「孙辈静默期查看子会话」从未入矩阵（人类实测恰好命中） | w_childdeleg 场景 = 复刻案发：主会话注入「2 父并行 × 各 3 孙打油诗」→ 孙辈出生后进父A 只读子视图 → 窗（孙辈出生→首输出前，kernel `/message` 首个非空 text part 判定）内采样 | 〔T〕 | 场景三证齐：父A/父B 出生（task part `metadata.sessionId` 身份权威）∧ 3 孙出生 ∧ 只读子视图挂载（`readonlyBadge>0`）；缺任一 ⇒ 当前不可判定不判红绿 | **已闭合**（本批） |
| B3 | 观测锚缺失——委派卡无稳定 DOM 锚，机判不可达（本身即工艺缺口） | D-6 落锚（委派卡 `data-delegation-status` / 委派区 `data-delegation-area-running`）；本批脚本器械自检：锚命中数==0 的拍不下红绿结论、全窗无有效拍 ⇒ 整案「当前不可判定」（承 AGENTS §4.13，防 D-B5-1 器械假红前科） | 〔T+R〕 | R：两锚落盘；T：`judge_window_samples` 对无锚 fixture 判 `instrument_undetermined=True`（fixture 红先证已实证） | R 落锚后闭合；T 侧器械自检已闭合 |

### 元教训（主档§四）

| # | 项 | 处置 | 状态 |
|---|---|---|---|
| E1 | 同构缺陷族「修类不修点」审计缺失（turn 级修了→tool part 级漏了；主会话测了→子会话没测） | craft 候选，主档§四已登记——经 spec §11.3 通道（craft 候选报告 → GN-004 → H4 人类批准 → 追加入册 `10_机器活测与对账手册` §B）；**流程面残余，非本批代码资产可闭合** | 残余（走 §11.3 流程） |

## 二、仍不闭合的残余面（显式登记，不得沉默）

1. **pre-fix 机红依赖 D-6 先落**：脚本机判以 D-6 锚为前提——若 M/R 同批落盘后无 pre-fix 栈窗口，则红侧实证 = ①2026-10-12 21:45 人类观察（主档§二/§六已登记）+ ②判据函数红先证三组 fixture（本批，判据非恒真证明）；机红（修复前真栈跑出违例拍）按机会执行：M/R 落盘间隙若有窗口补跑一次。
2. **孙辈事件不达主会话流**（主档§六附加缺陷②，结构性设计面）：D-4 从写面闭合委派区覆盖（R/M 轨）；w_childdeleg 只观测其用户可见面（area 计数），不判定该结构面。
3. **agents.db `session_messages` 0 行 / mirror 双写者赛跑**（主档§六附加缺陷①③）：登记簿侧缺陷，本批不闭合（已呈人类知悉，D1 核镜像登记真缺陷信号）。
4. **父B 视图对称面**：本批场景只进父A 视图（预算约束）；父B 同构面由「同构纪律」推定 + 场景构造本身使父B 委派真实发生（其孙辈在树中可观测）；如 Wave 3 首跑全绿后需对称实证，可加 `--parent B` 变体（登记为可选扩展，非闭合项）。
5. **R 轨组件单测覆盖清单**：A3 的通道 A 半边闭合以 R 轨交付清单为准，本表只登记不代答。

## 三、闭合计数

- 主档§四 6 条双通道盲区：**本批直接闭合 2 条（B1/B2）+ 联合闭合 1 条（B3，待 R 落锚）+ M 轨闭合 2 条（A1/A2，待 M 落盘）+ R 轨闭合 1 条（A3，待 R 落盘）**
- 残余：元教训 E1（流程面）+ §二 5 条显式登记
- 本批判据红先证：3/3 组 `criterion_valid=True`（2026-10-12 22:24 dry 实证，证据 `w_childdeleg_20261012_222452.json`）
