# §B-增补5 草案 · E2 人类输入/点击模拟手法（F16 注入候选 · 2026-10-05）

> **性质**：craft 候选（只起草，未写入手册）。走 spec §11.3 通道：craft 候选报告 → GN-004 → H4 人类批准 → s0401 → 按 rules-8 §5.6 六条追加至 `工艺锚点族/10_机器活测与对账手册.md` **§B-增补5 · 渲染面活测手法（F16 注入）**。
> **归区**：以下条目均归 **§B 实现内通用手法**。
> **来源**：F16 支线 Task 2（E2 · 人类输入/点击模拟，CP2 → 跃迁 L2）执行实证。
> **证据根**：`test_reports/f16_live/`（脚本）+ `test_reports/f16_live/e2_i7_diffs/`（I7 快照）。

---

### E2-1 · 人类路径复现脚本清单（可重放入口 · J2 资产）

- **作用域标签**：`[实现内通用]`（凡「人类要人肉点界面」的活测；会话/委派域 UI 路径）
- **内容**：四条人类路径各有独立可重放脚本（重跑即复现），基座 = `e2_human_input.py`：

  | 路径 | 脚本 | 关键锚点（2026-10-05 源码勘察） |
  |---|---|---|
  | 委派区点击 → 子视图 | `e2_replay_delegation_click.py` | 侧栏 tab 按钮文本「会话」→ 委派条目 `[data-delegation-role]`（三连点击）→ 子视图特征 `只读视图` 徽章 |
  | 子视图进入·返回 + 死按钮 | `e2_replay_subview_enter_return.py` | 死按钮 = `[data-delegation-role] [title="返回主会话"]`（scope 限定，防 D-1 撞锚）；工作返回 = 含「只读视图」容器内 `[title="返回主会话"]`（两者同 title 必须按容器区分） |
  | 委派组/块展开折叠 | `e2_replay_expand_collapse.py` | 组 `[data-gov-block="delegation-group"] .ant-collapse-header`；块 `[data-gov-block="delegated-block"] .ant-collapse-header`；展开态 = `.ant-collapse-item-active` 计数 |
  | 终止（主输入暂停） | `e2_replay_stop_button.py` | 运行中暂停钮 = `svg.lucide-circle-pause` 的最近 `button` 祖先（InputbarCore `isLoading` 分支） |

  状态读数：活动会话 = `window.store.getState().runtime.chat.activeSessionIdMap[agentId]`；cherry 行 id ↔ 核 id 映射 = `agents.db sessions.agent_session_id`。
- **证据**：`e2_i7_diffs/e2_replay_{delegation_click,subview_enter_return,expand_collapse,stop_button}.json`（6 绿 + 1 预期红）；`e2_results.json` 覆盖矩阵。
- **日期**：2026-10-05
- **失效条件**：会话/委派组件重构致锚点（`data-delegation-role` / `data-gov-block` / i18n 文本「会话」「只读视图」「返回主会话」）变更 ⇒ 按新锚点重定；「返回主会话」死按钮经 F18 删除/修复后，E2-2 死按钮条目转为历史案例。

### E2-2 · 死按钮类「点击无效应」的红证手法——捕获监听证明点击到达 + 状态原地对照

- **作用域标签**：`[实现内通用]`（凡须证「某 UI 控件为死功能」的红证采集）
- **内容**：死按钮的红证难点 = 点击后**无变化正是缺陷本体**，但「无变化」也同时是 I7 器械假红（点击根本没发生）的形态。手法：**点击前先给目标挂捕获阶段 click 监听**（`el.addEventListener('click', …, true)` 记入 `window.__e2_clicks`），点击后读标记——**监听见 click ⇒ 观测动作发生性成立**，此时「activeSessionId 不变 + 特征视图无迁移 + diff 空」才可判**产品红（死功能）**；监听不见 click ⇒ 只能判「当前不可判定」。本工程实证：委派区「返回主会话」（Sessions.tsx:334-336 `setActiveSessionId(parent_session_id)` 与现值同值 ⇒ no-op）按此手法留红证——`clicks_seen=[{tag:'dead_back',t:872919.8}]` 且 `activeSessionId` 前后同为 `session_1791118518465_sdseqj234`。
- **证据**：`e2_i7_diffs/e2_replay_subview_enter_return.json` 检查A。
- **日期**：2026-10-05
- **失效条件**：被测按钮修复/删除后本条转为手法范式记录；React 事件委托层级变更致捕获监听收不到时须改以 `data-*` 标记或状态探针等价证明。

### E2-3 · Onboarding 屏障处置（全新 userData）——**未实测标注**（本实例复用默认 userData）

- **作用域标签**：`[实现内通用]`（渲染面活测 + 全新 userData 实例）
- **内容（整理自既有资产，未实测）**：`test_reports/lib/onboarding.py` 三件套——`probe_onboarding`（只读置标态自检）/ `ONBOARD_JS`（`localStorage.setItem('onboarding-completed','true')` + 200ms 后 reload）/ `ensure_onboarded`（置标 + reload 后重等 store，幂等直通已置标实例）。机制与判据全文见手册 §二「渲染面活测首启屏障——Onboarding 整树替换」条。**本 E2 实例复用默认 userData（`flag=true` 已置标），屏障未触发，处置路径未实测**——标注「未实测（本实例复用默认 userData）」；凡另起全新 userData 的渲染面活测必须先过 `ensure_onboarded`（CDP 9333 硬编码单点，多开会冲突，**禁止为测屏障另起实例**）。
- **证据**：`test_reports/lib/onboarding.py`（公共库，逐字等价于 `e51b_run_arm.py` 原件）；本实例置标态探针记录 `e2_recon_20261005_025136.json`（`flag:true`）。
- **日期**：2026-10-05（整理）；手法原件 2026-10-02/03（e51b 谱系）
- **失效条件**：同手册 §二屏障条（产品侧提供跳过开关或存储 key/判定逻辑变更）。

### E2-4 · 发送→终止类链路必须先过「核侧持久化」前置——v1 假绿实录（C-2-1 注入类强化）

- **作用域标签**：`[实现内通用]`（凡「发消息后再对该回合做动作」的活测链路：终止/编辑/重生成/委派观察）
- **内容**：发送消息后的后续动作（如点暂停）**必须以核侧持久化为前置闸门**——v1 在发送后 ~2s 内点暂停，UI 暂停钮出现→消失、脚本 3.8s 报绿；复核发现 needle 核侧命中 0、msg_count 不变：**abort 先于核持久化，被观测的回合从未存在**，整案为器械假绿（v1 判「当前不可判定」取代）。v2 修正：轮询核 `/session/{id}/message` 直至 needle 命中（user 消息持久化）**后才允许点击暂停** → 真绿（UI 停止 + 核侧流式 5s 双采样定格）。教训归入 C-2-1 注入类自检的强化实例：**「UI 显示在跑」不等于「核侧存在该回合」**。
- **证据**：`e2_i7_diffs/e2_replay_stop_button.json`（v2 证据 + `v1_superseded` 字段）；v1 运行日志（03:01:45，3.8s 假绿）。
- **日期**：2026-10-05
- **失效条件**：发送链路改为同步持久化（UI 仅在核侧落账后才显示在跑）时本前置可由产品语义等价承载。

### E2-5 · CDP Input 域真实输入管线（坐标点击 / mouseWheel）与 JS 派发手法并存——按断言语义选型

- **作用域标签**：`[实现内通用]`（E2 基座；对「真实输入事件链」有语义要求的活测）
- **内容**：基座 `e2_human_input.py` 双轨——①JS 派发轨（手册 §二 既有：三连点击 / 原生 value setter+input+Enter / 元素 scrollTop+scroll 事件）；②CDP `Input` 域轨（`Input.dispatchMouseEvent` mousePressed/Released 坐标点击、mouseWheel 滚动）。两轨均已实证绿：CDP 坐标点击委派条目 → 子视图进入；mouseWheel → 消息流容器 scrollTop 1767→2067；JS 滚动 → +120。**选型纪律**：凡验收含「真实 UI 事件链」语义的用 CDP Input 轨；仅断言状态迁移的用 JS 派发轨（低成本）。**滚动目标陷阱**：对 `scrollHeight==clientHeight` 的不可滚动容器，「滚动不移动」是环境态非产品红——先发现真可滚动容器（`scrollHeight>clientHeight+50 && clientHeight>150`），无目标 ⇒ 当前不可判定（首跑曾误判红，v2 修正）。
- **证据**：`e2_i7_diffs/e2_base_selftest.json`（A/B/C 三绿）；首跑误判记录同文件历史。
- **日期**：2026-10-05
- **失效条件**：CDP Input 域在 Electron 渲染端的可用性变化；页面布局致可滚动容器判定阈值失效（按实测重标定）。

### E2-6 · CDP 单点文件锁协议（并行 subagent 共享 9333 观测面）

- **作用域标签**：`[实现内通用]`（多 subagent 并行活测共享 CDP 单点时）
- **内容**：`test_reports/f16_live/cdp_run.lock` 文件锁——交互型 run 前创建（owner/pid/ts/预计时长）；锁新鲜（<10min）→ 等 15s 重试，最长 10min；锁陈旧（≥10min）可破并记录；run 毕删锁。基座 `cdp_lock` 上下文管理器承载。**实证**：03:03:45 破 E3 并行 subagent 遗留陈旧锁（`e3_onscreen(i8ablation)`，age 601s）——协议按设计工作。
- **证据**：`e2_human_input.py`（`cdp_lock` 实现）；运行日志（lock acquire/break/release 行）。
- **日期**：2026-10-05
- **失效条件**：CDP 端口环境变量化（多实例各自持有观测面）后锁需求消失；或编排框架原生提供互斥。

---

> **草案完**。以上 6 条按 rules-8 §5.6 体例起草（追加为主 / 逐条带元信息〔作用域标签+证据+日期〕 / 标失效条件 / 不承载状态）；待 GN-004 审查 + 人类批准后注入手册 §B-增补5。
