# f26 · 模式与启闭体系 —— 执行面（tasks.md）

> **锚位**：本文件是 S5 支线 **f26（模式与启闭体系）** 的**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md）。
> **定位**：承载 f26 的**逐次委派台账 / 批次·[P]组 / 三值状态 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only，不污染既有闭合）。
> **修订记录 v1（2026-10-15）**：初版——逐次委派一行台账（WP0~WP8）+ 双通道测试计划。
> **修订记录 v2（2026-10-15，跨单元一致性就地修正）**：**G2**——§五 madoka 串行令牌 `f26 → f28 → f29` 校正为 **`f26 → f28`**（**f29 无 madoka 写面，不占该共享面**）；**G3**——GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v3（2026-10-16）· v5 语义重构（madoka 抽象对齐）**：WP6 → 「启闭（madoka 层）拨动」、WP7 → 「madoka 构成清单化与显隐门控」；§二 台账、§三 双通道（四组合层级化 + madoka 构成清单）同步。**WP 数/波次/回退点不变**；仅改本支线五档，未触 core。
> **修订记录 v4（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F-D** §二 台账 GN-004 T1 行回填「**v5 复审 2026-10-16 = 警示放行**」。
> **修订记录 v5（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（调度 §六 / 回退 §十）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **修订记录 v6（2026-11-01）· 指挥模式档位增补（人类裁决）**：档位轴两档→三档。① §〇 波次 B3 增 WP9；② §一 批次 B3 宽 4→5；③ §二 台账新增 WP9 + WP1/WP4/WP5/WP8 内容调整；④ §三 双通道增指挥档用例（WP1/WP3/WP5/WP8 + WP9）；⑤ §四 回退 WP9；⑥ §五 依赖。**WP 数 9→10；变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。
> **修订记录 v7（2026-11-01）· W0-CONTRACT P1 落锚（GN-004 T1 准入前置）**：**P1-5** ① §二 WP4 台账「新建文件」→「**扩展** `EurekaToggle`（f30 载波）+ 新建通用过渡 hook」、预期产物同步；② §二 WP6 写面/产物 → `MadokaSwitch`/`useMadokaMode`/`useEurekaEngage` + 挂点 `Sidebar:74`/`TabContainer:240`（`EurekaQuickStartButton` = 垫片）；③ §四 WP4/WP6 回退 → 「两态 `EurekaToggle` 现状 / `MadokaSwitch` 现状」；**P1-6** §〇「支线波次 ∈ W2」→「执行车道 = W1-MODE（上游 v9）；W2 仅收口坐签」。**波次/WP 数/依赖/判据均不变。** 坐标依据 = `test_reports/f26/w0/f26_w0_gap_audit.md` D1–D7。
> **修订记录 v8（2026-11-01）· P1 复核补丁（GN-004 T1 第三轮 P1-5 未闭项）**：§二 台账 **WP4 失败回退点**「回退原生 `Switch`」→「回退两态 `EurekaToggle` 现状（f30 B6 D5b 载体）」、**WP6** 「回退一键启动按钮现状」→「回退 `MadokaSwitch` 现状（两态启闭）」，与 §四 回退表逐字一致（消除 §二↔§四 自相矛盾、回退指向非存在物）。**其余列与判据不变。**

---

## 〇、任务总览

**执行模型**：受人类指挥的主线程按**支线内波次**（topology §五）委派各工作包；每 WP = 一次委派（一行台账）。WP 内如需再拆，由该 WP 执行时自设子锚（递归同构，台账以子行为记录）。

- **波次**：B1{WP0,WP4} → B2{WP1,WP6} → B3{WP2,WP3,WP5,WP7,WP9} → B4{WP8}。
- **支线车道**：**执行车道 = 上游 v9 `W1-MODE`（M 车道：`V3+s0601 → WP1 → WP2 → f28 WP1`）**；上游 `W2` 仅承载「收口坐签（CP2/坐签①）」。依赖 f23 落点；装置 s0601；门 V3。
- 状态标记三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（对齐 rules-5 §二）。**勾选≠闭合——闭合在 checklist 证据面。**

---

## 一、批次与 [P] 组

| 批 | [P]组 | 工作包 | 依赖 | 门 |
|---|---|---|---|---|
| B1 | B1-组 | WP0, WP4 | — | WP0 含 [V] V3 |
| B2 | B2-组 | WP1, WP6 | WP0→WP1；WP4→WP6 | — |
| B3 | B3-组 | WP2, WP3, WP5, WP7, **WP9** | WP1→{WP2,WP3,WP9}；WP4→WP5；WP6→WP7 | WP2 持 `模块3` 令牌；WP3↔WP9 段栈区段隔离 |
| B4 | — | WP8 | {WP2,WP3,WP5,WP7,WP9} | — |

**注**：宽度=开发并行度；活测因 §4.16 单一重栈而串行合并（topology §六）。

---

## 二、逐次委派台账（`rules-0 §四-11`）

> **字段不可删减**。`actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；**禁止填状态描述**。主线程内联执行注明"主线程（非 subagent）"。降级时记录降级路径并保持可追溯。
> **2026-11-03 收口更正**：本表**状态列 / actual agent id / 第二落点以 §七 为准**（本表保留执行期快照，不覆写）；**`wp8_rollback/` 目录不存在（GN-004 实测）→ 该落点已废**，C8 回退证据改指 `wp5_mode_ui/rollback_drill.json`。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| WP0 | B1-组 | `parallel-sub-agent` | 契约冻结核查（U7 `.pyi`+schema 可用性、字段对位 + `self_compaction_gate` 缺口 + **指挥档 s0601 扩展** + 第二轴差异）+ [V] V3 | 只读 U7 `.pyi`/schema + U3 现状；禁写 public/；**[V] V3 由主线程拉起，subagent 不自拉** | 核查结论 + 字段对位表（含 `self_compaction_gate` 缺口 + 第二轴差异登记）；V3 裁决记录 | 待回填（启动后填入真实拉起ID） | `.trae/specs/f26-mode-switch-system/note.md` | 契约照现状冻结（不改） | 待启动 |
| WP1 | B2-组 | `parallel-sub-agent` | U7 编译核心（模块7 实装 + 契约测试，**含指挥档**） | `U7_mode_configurator.pyi`+schema+单测范式；禁跨模块 import；**三档语义表** | `modules/模块7_档位配置器/{u7_mode_configurator.py,test_u7.py,__init__.py}` + pytest 输出 | `ses_e6958aa3effePAbV2xtT5BRwl2` | `test_reports/f26/wp1_contract/` | 模块7 保持空（不启用档位） | 进行中（叶交付：23 passed + 12 subtests，红先证 9/9；组级未闭合） |
| WP2 | B3-组 | `parallel-sub-agent` | 档位注入治理运行时（U7→U3，**含指挥档 allow + EC-7 开**） | U3 求值链 + 编译产物结构；持 `模块3` 令牌 | `模块3` 档位策略应用点 + 活测证据 | 主线程（非 subagent） | `test_reports/f26/wp2_governance/` | 回退 U3 现行为（透传档） | 进行中（叶交付：20 passed/2 skipped；模块3 回归 353 passed；通道 B 未做） |
| WP3 | B3-组 | `parallel-sub-agent` | 自压缩暴露接线 + 压缩点纪律 | `self_compaction_gate` 契约 + 段栈落点（待刺探）；禁触核 | 提示词段 + U0 暴露过滤 hook + f28 接口契约 | `ses_e695842d0ffeR62zy5BPGz9OWh`（段栈部分） | `test_reports/f26/wp3_compaction/` | 不暴露 compact（现状） | 进行中（段 + fail-closed 准入 + UI 可见面已落；SI 私面：默认档 403 / 指挥 200+exposed=true / 回切贤者 403；C4 UI live 待消息 fixture） |
| WP4 | B1-组 | `parallel-sub-agent` | 拨动开关共享机制（组件+过渡控制器，**支持三态分段**） | **扩展**既有 `EurekaToggle.tsx`（f30 B6 D5b 载波，现仅两态）+ **新建** `useToggleTransition.ts`；复用约束（IO 单一，三态=状态位扩展）；renderer-browser 单测范式 | `EurekaToggle.tsx`（扩展）+ `hooks/useToggleTransition.ts`（新）+ `madokaCore.ts`（**收编或声明单向依赖**，禁两套编排）+ 单测 | `ses_e695873b4ffeffl8VUkIhJ4BAV` | `test_reports/f26/wp4_toggle/` | 回退**两态 `EurekaToggle` 现状**（f30 B6 D5b 载体） | 进行中（叶交付：新增 25 passed + 两态回归 17 passed；组级未闭合） |
| WP5 | B3-组 | `parallel-sub-agent` | 贤者·指挥·疯狂拨动前端接线（**三档**） | 复用 WP4 toggle（实现级，三态）+ 接线 WP2 "应用档位"入口（接口级）；i18n 只增 key；三档顺序 = 贤者\|指挥\|疯狂 | `permissionModeTool.tsx`/`AgentModal.tsx`/`config/agent.ts`/i18n + 活测证据 | `ses_e68538004ffetdR2IaJAmTTnBw` | `test_reports/f26/wp5_mode_ui/` | 回退权限模式下拉现状 | 已完成（叶）：19+3 passed；桥新码下三档 200 + UI/回读一致（wp8_matrix/channel_b_wp5_wp8_bridge_new.json） |
| WP6 | B2-组 | `parallel-sub-agent` | 启闭（madoka 层）拨动 | 复用 WP4 toggle；**产出 madoka 层单一状态源**；bringup 挂点（f9）+ 会话上下文保持（f14）；**写面 = `MadokaSwitch.tsx`/`useMadokaMode.ts`/`useEurekaEngage.ts`；挂点 = `Sidebar.tsx:74`/`TabContainer.tsx:240`（只读避让）** | `MadokaSwitch.tsx`/`useMadokaMode.ts`/`useEurekaEngage.ts` + 活测证据（`EurekaQuickStartButton` = 退役垫片，不作产物） | `ses_e685357b8ffeBZamvY1gd7t1ti` | `test_reports/f26/wp6_toggle/` | 回退 **`MadokaSwitch` 现状**（两态启闭） | 进行中（**挂点已核**：Sidebar:74 + TabContainer:292 均由 f30 挂载，本车道未改他人区段；offset25 通道 B：eureka→chatbox→eureka 相位链绿 + 落位 /agents；3 mount 断言绿） |
| WP7 | B3-组 | `parallel-sub-agent` | madoka 构成清单化与显隐门控 | 消费 WP6 启闭状态（**madoka 层单一源**，§〇.3）；清单↔门控点双向覆盖 | **madoka 构成清单（spec §〇.2）** + 逐项门控（四门控层）+ 活测证据 | `ses_e685357b8ffeBZamvY1gd7t1ti` | `test_reports/f26/wp7_capability/` | 不做显隐（现状全显） | 进行中（11 passed；total 43 / covered 13 / open 30；无 live） |
| WP8 | — | `parallel-sub-agent` | 体系一致性收口 + 双通道端到端 | 汇聚 WP2/3/5/7/9 证据；禁对未闭合前置做断言 | **六组合**矩阵证据 + 双通道报告 + 回退演练 | 待回填（见 §七） | `test_reports/f26/wp8_matrix/`（**`wp8_rollback/` 不存在，已废**） | 不做收口（保留逐 WP 现状） | 待启动（见 §七：未闭合） |
| WP9 | B3-组 | `parallel-sub-agent` | 指挥模式行为纪律（提示词段 + 拓扑/波次/汇报/决策集中） | 消费 WP1 指挥档语义；复用 `rules-7 §十一`（只读）；段栈区段隔离（单文件时串行于 WP3）；禁触核 | 指挥模式行为纪律提示词段 + 机械断言证据 | `ses_e695842d0ffeR62zy5BPGz9OWh` | `test_reports/f26/wp9_command/` | 不加行为纪律段（退回两档语义） | 进行中（段 + 六锚点断言已交付；注入活测未做） |
| GN-004 T1（本支线） | — | `GN-004` | f26 四锚 + note 组织审查 | 独立读取四锚+对照物清单（checklist §五） | 审查结论 | 缺失（主线程直接拉起，未回填真实 ID） | 本目录 | — | 已执行=警示放行（2026-10-15；**v5 复审 2026-10-16 亦 = 警示放行**） |
| GN-004 T2/T3 | — | `GN-004` | 检查点/交付前审查 | 独立读取锚点原文 | 审查结论 | 待回填 | 本目录 | — | 待启动 |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（如内联执行/`general_purpose_task`）并保持台账可追溯。
**[V] 拉起责任**：WP0 台账中的 `[V] V3` **不由 WP0 subagent 自拉**——WP0 subagent 产出核查结论后，由**主线程**拉起 GN-004 独立审查 + AskUserQuestion 人类裁决（rules-0 §四-5/§四-8）。

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：本支线测试计划**必须同时含通道 A + 通道 B**；两通道全绿才进人类活测。**缺通道 B 设计 = 计划不完整。**
> **机测纪律（红线）**：① **器械自检**（观测动作发生性断言：reload/DOM/注入/进程 四类）；② **红先证**（两跑制：RED=反事实断言期望 `AssertionError` + GREEN=正向断言）。

### 3.1 通道 A（过饱和机械化）

| WP | 通道 A 用例 | 落点 |
|---|---|---|
| WP1 | 契约测试：`load_preset`/`compile_to_u3_strategy` 签名匹配 `.pyi`；**三档**编译产物字段值（常规/指挥/狂奔）；`self_compaction_gate` 真值表（签名以 WP0 补口后 `.pyi` 为准）；异常分支 | `test_reports/f26/wp1_contract/` |
| WP2 | 档位策略应用单测：常规→ask / **指挥→allow+EC-7 开** / 狂奔→allow+EC-7 关；`review_court_active` 恒真 | `test_reports/f26/wp2_governance/` |
| WP3 | 暴露过滤单测：贤者档清单∌compact / **指挥档与疯狂档清单∋compact**（stub）；提示词段机械断言 | `test_reports/f26/wp3_compaction/` |
| WP4 | 组件单测（renderer-browser）：**两态与三态**+过渡中态+回滚；静态断言无第二套拨动 | `test_reports/f26/wp4_toggle/` |
| WP5 | 前端单测：**三档**拨动→档位映射；显示态=持久态；失败回滚 | `test_reports/f26/wp5_mode_ui/` |
| WP6 | 前端单测：拨动→形态映射；上下文保持（会话 id 一致） | `test_reports/f26/wp6_toggle/` |
| WP7 | 静态断言：清单项与门控点双向覆盖（无遗漏/多余） | `test_reports/f26/wp7_capability/` |
| WP9 | 提示词段机械断言：委派逐项攻坚 / 关键节点拓扑复核 / 中层语义层与波次调优 / 设计分叉请示 / 关键节点总体汇报 / 决策点集中化；三档行为映射矩阵 | `test_reports/f26/wp9_command/` |
| WP8 | **六组合**（外层启闭 × 内层三档，层级化）矩阵断言 + 幂等断言 + 契约指纹 | `test_reports/f26/wp8_matrix/`（**`wp8_rollback/` 不存在，已废**）；回退证据见 `wp5_mode_ui/rollback_drill.json` |

### 3.2 通道 B（MDLT 机械活测：提示词注入 → 端到端行为链 → 逐环机判）

| WP | 触发路径 | 机判判据（禁开放描述） | 已知陷阱规避 |
|---|---|---|---|
| WP2 | 切档位（贤者↔指挥↔疯狂）后注入一条会触发裁决的提示词 | U3 默认裁决值（ask/allow）；EC-7 事件有无（**指挥档应有 EC-7、疯狂档应无**）；GN-004 调度口在岗（事件/日志存在） | reload 后 `timeOrigin` 变；核日志/事件落账核对 |
| WP3 | 指挥档/疯狂档下注入"在关键节点自压缩"意图提示词 | 指挥档、疯狂档 compact 工具在核侧可检索/可调用；贤者档不可达 | 注入内容核侧可检索（器械自检） |
| WP5 | CDP 点档位拨动 + 注入提示词 | UI 态与 U3 策略一致；拨动后下一轮生效 | DOM 锚点命中数>0；禁连读文本 |
| WP6 | CDP 点启闭拨动（关→开） | 关=原生 chatbox（madoka 不发生，eureka 独有 DOM 不命中）；开=启动演出 + 满血（madoka 层生效）；消息序列连续 | 主进程 bundle 不热加载（改主进程须重启）；点击链面 toggle |
| WP7 | CDP 遍历 madoka 构成清单项（spec §〇.2）在 chat 形态下 | 每项不可达（DOM 不命中）；切回 eureka 恢复 | 器械假红（selector 永不匹配）先做红先证 |
| WP9 | 指挥档下注入"多子任务逐项攻坚 + 波次推进"意图提示词 | 波次结束/关键节点处出现拓扑复核与总体汇报；**设计分叉处触发 question**；**普通推进处不额外 question**；中层语义层/波次调度有可观测痕迹 | 注入内容核侧可检索（器械自检）；先做红先证（判据非恒真）；≤5min/轮 |
| WP8 | **六组合**切换 + 端到端 | 六组合一致；上下文保持；回退演练 | 单实例串行；≤5min/轮 |

**证据落点**：`test_reports/f26/<wp>_*/`（各 WP 自带）+ `test_reports/f26/wp8_matrix/`（收口汇聚）。

---

## 四、失败回退锚点

> 支线级 = 回退"透传档"现状（U7 未启用）。逐 WP 回退见 topology §十。

| WP | 回退点 |
|---|---|
| WP0 | 契约照现状冻结 |
| WP1 | 模块7 保持空 |
| WP2 | U3 现行为（默认 ask） |
| WP3 | 不暴露 compact |
| WP4 | 回退**两态 `EurekaToggle` 现状**（f30 B6 D5b 载体） |
| WP5 | 权限模式下拉现状 |
| WP6 | 回退 **`MadokaSwitch` 现状**（两态启闭） |
| WP7 | 现状全显 |
| WP8 | 保留逐 WP 现状 |
| WP9 | 不加指挥模式行为纪律段（退回两档语义） |

---

## 五、Task Dependencies（工作包依赖）

- WP0 → WP1 → {WP2, WP3, WP9}
- WP4 → {WP5, WP6}；WP6 → WP7
- {WP2, WP3, WP5, WP7, WP9} → WP8
- **跨支线**：f23 → f26（全前置）；f26(WP2) 持 `modules/模块3` 令牌 → **f28**（**f29 无 madoka 写面，不占**）；f26(WP0) 先行冻结 U7 → f28 顺延；WP6 依赖 f9-blackbox（已闭合）。

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。执行中暴露的机制问题（对齐 S5 备忘点 16）经此机制入场。

---

## 七、收口截面与台账状态回填（2026-11-03 · append-only）

> 本节**只回填 §二 台账状态列与收口三值**，不改变任务包内容、WP 数、波次、依赖边、回退点。**冲突时以 `test_reports/f26/closeout_package.md` 为准。**

| 阶段标签 | actual agent id（已见） | 收口三值 | 证据 / 说明 |
|---|---|---|---|
| WP0 | `ses_e698a89ddffeB19982hePo5cQd`（Geass） | **已闭合（附 Q9）** | V3 签发 + 38 项自校验；**附 Q9：两条 V3 治理快照 awaiting_human 待人类裁决关闭**；checklist §二“未走 s0601”复选框为规划期口径，实际已走 s0601 |
| WP1 | `ses_e6958aa3effePAbV2xtT5BRwl2` | **已闭合** | 23 passed + 12 subtests、红先证 9/9 |
| WP2 | 主线程（非 subagent） | **未闭合** | 通道 A 绿；C3 在岗未取证；`auto_continue` 零消费方 |
| WP3 | `ses_e695842d0ffeR62zy5BPGz9OWh` + `ses_e6788b29dffeOSrIcZ2B9DaS9Q` | **已闭合** | 段 + hook + C4 口径 A（待 Q12 追认）；段仅库级（无生产装配方）；旧 SUMMARY 仍写“WP3 级 C4 未闭合” |
| WP4 | `ses_e695873b4ffeffl8VUkIhJ4BAV` | **叶交付已产出 / 组级未闭合** | 25+17 passed + 静态；SUMMARY 自述“未闭合”、R7 组件渲染未测 |
| WP5 | `ses_e68538004ffetdR2IaJAmTTnBw` | **已闭合** | live 三档 POST 200 + UI/回读一致 + 回滚；旧 SUMMARY §八 为 11-02 旧态 |
| WP6 | `ses_e685357b8ffeBZamvY1gd7t1ti` | **已闭合（UI/路由面）** | 相位集合 + 挂点 + 3 mount 断言；能力面见 WP7/C5，未闭合 |
| WP7 | `ses_e685357b8ffeBZamvY1gd7t1ti` | **未闭合** | 43 / covered 13 / gated 7 / exempt 6 / **open 30**；无 chat 态遍历 |
| WP8 | 主线程（非 subagent；GL-UI 组证据 `ses_e6195de06ffeizky7JXQk1lYkz`） | **未闭合** | 6/6 observed；无聚合报告/幂等断言/整体回退；`wp8_rollback/` 不存在 |
| WP9 | `ses_e695842d0ffeR62zy5BPGz9OWh` | **未闭合** | 段断言绿；注入活测 + 三档矩阵缺 |
| GN-004 T1 | 缺失（主线程直接拉起，未回填真实 ID） | **已执行 = 警示放行 ×2** | 2026-10-15 / v5 复审 2026-10-16 |
| GN-004 T3（收口准备） | 首轮 `ses_e5e4e9bb6ffeavmeCms8LXx0cV` / 复审 `ses_e5e449450ffescmjI30QaLJ057` / 三轮 `ses_e5e38ced1ffeDPTjtwtz0tHBRT` | **首轮 = 阻断 → 复审/三轮 = 警示放行（CAUTION-PASS）** | P0 已修正；P1-1~P1-10 全 PASS；无正式 SOFT_BLOCK，1 项条件性 SB-A 候选 = C4 口径来源（Q12）；回执 = `test_reports/f26/gn004_closeout_result.md` |
| 本收口准备叶 | 主线程（非 subagent） | **已完成（包 + 锚点回填）** | `test_reports/f26/closeout_package.md` |

**收口结论**：f26 整体 **未闭合 / 不可整支签收**；已闭合判据 = C1/C6 无条件 + C4 条件闭合（3/9）；已闭合 WP = WP0/1/3/5/6（5/10，WP4 仅叶级）。下一断面 = 人类裁 Q1–Q15 → 追加批 → GN-004 复审 → 坐签①。

## 八、MDLT 补齐批（2026-11-04 · append-only）

> 执行者 = 主线程（非 subagent；无新 task_id）。证据 = `test_reports/f26/w1/mdlt_20261103/`。
> 装置 = offset 25 / dev-25；共享核 4096(17984) / 桥 8770(14112) 未重启；按 PID 精确清理（`cleanup.json`）。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-MDLT-B | 主线程（非 subagent） | C3/C2-chat/C5/C9 提示词注入 + 逐环机判 + 红先证 + 器械自检 | `mdlt_20261103/{README,c3_gn004_madness,c2_c5_chat,c9b_command,red_first_selfcheck}.json` | 主线程 | `checklist §十四` / `note §二十一` | 已完成（C3 已闭合；C2-chat 已闭合；C5 未闭合；C9 当前不可判定） |

## 九、「做干净」叶（2026-11-04 · append-only）

> 执行者 = 主线程（非 subagent；无新 task_id）。证据 = `test_reports/f26/w1/clean_20261103/`。
> 装置 = offset 26 / dev-26；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未启动；按 PID 精确清理（`cleanup.json.verdict=PASS`）。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-CLEAN | 主线程（非 subagent） | C5 入口可见性定位 + C9 装配点定位 + C2 六组合/幂等复核 + 红先证/自检 | `clean_20261103/{README,gate_package,probe_c5_c9_c2,probe_chat_entries,summary,cleanup}` | 主线程 | `checklist §十五` / `note §二十二` / `spec §十六` / `topology v10` | 已完成（C2 已闭合；C5/C9 未闭合，返回闸门包，代码改动 0） |

**接续**：C5 → f25 区段令牌 + 最小补丁；C9 → 人类批准 cherry 单行写面 → 方案 B；两者均机器侧，不进入人类活测。C2 无新增人类动作。

## 十、C5 收口：f25 入口 madoka 门控（2026-11-04 · append-only）

> 执行者 = f25 UI 区段叶（主线程，非 subagent；无新 task_id）。变更档 = `.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-C5-GATE | 主线程（非 subagent） | `TabContainer.tsx` 入口区段 madoka 门控 + 字节备份/diff/哈希 + MDLT chat/eureka 对照 + 红先证 + 器械自检 + f26 三档回归 | `c5_f25_entry_gate_20261104/{diff_vs_pre.patch,c5_gate_mdlt,red_first_selfcheck,vitest_tiers,cleanup}` | 主线程 | `checklist §十六` / `note §二十三` / f25 四锚 | **已完成（C5 已闭合；chat 0/0、eureka 1/1）** |

**结果**：C5 已从「未闭合（闸门包）」→ **已闭合**；§九 f26-CLEAN 行保留为修复前历史。C9 不受影响（仍待写面裁决）。


### f26 C9 装配接线批（2026-11-04）

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-C9-WIRE | 主线程（非 subagent） | 模块0 sink + bridge 档位端点接线 + cherry prompt 单行 + 空 seed + 通道 A/B + 红先证/自检 + 三档/C3 回归 | `test_reports/f26/w1/c9_prompt_wire_20261104/**` | 主线程 | `checklist §十六` / `note §二十四` / f26 spec §十七 / topology v11 | **已完成（C9 已闭合（机器面））** |

**结果**：C9 已从「未闭合（闸门包）」→ **已闭合（机器面）**。指挥档 prompt 3619 含纪律段；贤者/疯狂 2917 不含；真实 eureka 回合完成；共享面 owner 不变。**残余**：共享桥 8770 仍旧进程（禁止重启），生产生效需协同窗口受控重启；登记至 `test_reports/s5_human_live_registry.md`。


## 十一、MDLT v2 生产复跑：C3 / C9 / C2-chat（2026-11-04 · append-only）

| 项 | 值 |
|---|---|
| 执行窗 | dev-36（offset 36；5209/9369/23369）；共享核 4096(25096) / **共享桥 8770(23416 新码)**；人类 Cherry 23333(26436) 未触 |
| 前置门 | `preflight.json` PASS |
| C3 | **PASS**：真 `governance_submit` → `dispatch_started(GN-004)` → `execution_succeeded`；child stop；132.5s（DUT >120s 登记） |
| C9 | **PASS**：三档 UI↔桥一致；command 3619 含纪律段；sage/madness 2917 不含；真实 command 回合 nonce 入核；恢复 sage clean |
| C2 chat | **BLOCKED**（chat_provider_401）：治理子句 PASS（u1/kernel/submission delta=0），但 chatbox provider 401 使 `no_error` 不可满足 |
| 红先证 / 自检 | 6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true |
| 证据 | `test_reports/mdlt_v2_20261104/f25f26_rerun/{c3_gn004_madness.json,c9_v2.json,c2_chat_v2.json,redfirst_selfcheck_v2.json}` |
| 未闭合 | C2 全句 provider 前置（需人类/归属方裁决）；f26 整体三值不代签 |


## 十二、疯狂档追加提示词批（2026-11-07 · append-only）

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-MADNESS-PROMPT | 主线程（非 subagent） | 疯狂档派生纪律段 + 指挥/疯狂显式调用 G0 + 四位置 skill 点名锚定 + 段栈/sink 单测（含红先证） | `test_reports/f26/prompt_segments_20261107/**` + 变更档 | 主线程 | `note §二十六` / f26 spec §十七 / current-note / ANCHORSHISTORY | **机器面已完成；live 未闭合** |

**结果**：疯狂档从「仅压缩纪律（且生产写空段）」→ **指挥档关闭人类干涉版**（非空纪律段，禁止 question/对齐、未闭合不得终止/暂停）。**残余**：真实 dev prompt 注入与疯狂档行为级 live 判据未跑（需协同窗口重启/启实例）。

**追加（2026-11-07 · 人类裁决）**：G0 skill 四位置补「主线程派遣义务」段（主线程最大义务 = 委派；直接业务动作 = 违反角色纪律；唯一例外 = 脚本脚手架只读查询 / 审计）。由 general 叶执行，主线程只做只读审计与 G2。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-G0-ROLE-DELEGATE | general | G0 四位置补「主线程派遣义务」+ 变更档/锚点追加 | 四位置 SKILL.md 同文 + 锚点追加 | `ses_e4d1a4789ffeDeieVCbJWljD5k` | `note §二十六` / 变更档 §六 / ANCHORSHISTORY | **已完成（主线程只读复核：4×sha256 全等 `84A02468…1B9C`）** |

**GO 复审修复（2026-11-07）**：人类 Q1 裁决「疯狂档 = 治理权委托，非治理关闭」——疯狂段补治理权委托边界（资源自主处置不骚扰人类 / 契约变更自主决定视作预授权留痕 / public 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关人类裁决）；Q2 裁定 rules-7-b 无矛盾、不改；同步修 rules-7-b §三 引用、G2 / task_id 角色义务豁免、点名锚定防叶漂移。已完成并复跑 GREEN/RED。

**GN-004 第二轮复审修复（2026-11-07）**：N-1..N-9 已按复审意见修正——refs 双口径（单动作/单文件小改限定只读/审计/纯胶水，业务攻坚派叶）、public/ 边界（契约变更不含 public/）、疯狂档一级事故例外登记、G0 哈希订正为 `84A02468…1B9C`、证据订正为 `segments_r5` / `sink_r4` / `segments_red_r4` / `sink_red_r4`、red 侧 `F26_RED_FIRST=1` env 说明。task_id 见变更档 §七。
- **终态（2026-11-07）**：四位置 SKILL.md `84A02468…1B9C` + references `2C16E0E0…A5DFF`；GO-FIX2 = `ses_e4ce753deffe2QUKV4CfUM2ipp`；终态证据 `segments_r5` / `sink_r4` / `segments_red_r4` / `sink_red_r4`。
- **结构归位（2026-11-07 · 人类指令）**：派遣义务已移入 `references/main-thread.md` §七，SKILL 仅留指针；四位置 SKILL.md / references 逐字节一致；GREEN = `segments_r5`（20P+7S）/ `sink_r4`（7P+3S），RED = `segments_red_r4`（7/7）/ `sink_red_r4`（3/3）。

**疯狂档 contract 关闭人类裁决（Geass 预授权；2026-11-07 · append-only）**：

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-MADNESS-GEASS-PREAUTH | general | 疯狂档 contract 免人类裁决（Geass 预授权）——机制由前一叶落地，本叶只做测试/变更档/锚点/复跑（不改机制代码，除 docstring 措辞） | GREEN/RED 证据 + 变更档 + f26 锚点 | `ses_e4cc898bbffexOouXAFGa3J37y`（机制叶 = `ses_e4cca6eccffePH0DMEhwcjk16h`） | `test_reports/f26/madness_geass_preauth_20261107/**` / `.trae/documents/20261107_模块0_疯狂档Geass预授权机制.md` | **通道 A 已完成；live 未闭合** |

**结果**：`is_human_review_required` / `validate_submission` 档位感知；疯狂档 contract 自动批准并派发 Geass（不投递人类请示卡、**U1 `source=规则引擎`（契约允许枚举）+ rationale 前缀 `【疯狂档预授权】`、事务账本 `actor=madness_preauthorized`**）；指挥档仍 `awaiting_human`；默认 `None` 向后兼容。GREEN = `e22_green`（16P+1S）/ `u0_green`（59P）/ `madoka_regression`（22P）；RED = `e22_red`（1F=AssertionError，判据非恒真）。**残余**：真实 dev live 未跑（需协同窗口）。

**F1 修复（2026-11-07 · GN-004 复审 SOFT_BLOCK）**：原映射 `madness_preauthorized → 疯狂档预授权` 不在 U1 `_VALID_DECISION_SOURCES` / public schema 枚举内 → `record_human_decision` 抛 `ValueError` → `ledger_record_ok=False`、U1 无该裁决事件（假闭合）。已改 `_decision_source_for_actor`：非 human 一律 `规则引擎`；疯狂档自动批准 rationale 加前缀 `【疯狂档预授权】`。不改 `public/`、不扩展枚举。补测试：`ledger_record_ok=True` + U1 replay source/rationale 断言 + 映射断言 + fail-closed/常规档断言。新证据 = `test_reports/f26/madness_geass_preauth_20261107/{u0_green_f1(62P),e22_green_f1(PASS),e22_red_f1(1F=AssertionError)}`。**残余（待人类裁定）**：F3 档位切换鉴权/留痕未实现；F4 真实 dev live 未跑。

**GN-004 F1 复审（`ses_e4cbe8497ffex9GDgknqcv55td`）= 警示放行、无 [SOFT_BLOCK]**：F1 已闭合（U1 `source=规则引擎` + rationale 前缀 + `ledger_record_ok=True` 可 replay；事务 `actor=madness_preauthorized` 可区分；三层枚举一致）；低级别 O-1（F1 专属 RED）/ O-2（red env cmd 留痕）/ O-3（非 anchor replay 读回）登记残余。**委派台账**：机制叶 `ses_e4cca6eccffePH0DMEhwcjk16h` / 测试叶 `ses_e4cc898bbffexOouXAFGa3J37y` / F1 修复叶 `ses_e4cc18491ffew0uUHkBiQtuOMt` / GN-004 复审 `ses_e4cbe8497ffex9GDgknqcv55td`。

## 十三、F3-A：UI 唯一模式通道（2026-11-07 · append-only）

> 人类选定 F3-A：UI 拨动 = 唯一模式调整通道；机器级令牌；不弹窗、不做人类令牌授权；每次切换（含逆向）写最简审计。
> 变更档 / 测试计划 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`；闸门包 = `test_reports/f26/f3_ui_only_20261107/gate_package.md`。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-F3A-BRIDGE | `general` | 桥侧机器令牌门（403）+ append-only 审计 + sidecar `modeControlTokenPath` + 通道 A 单测 + 测试计划；不启 dev | `u0_mode_control.py` / `u0_http_bridge.py` / `test_u0_mode_control.py` / `test_reports/f26/f3_ui_only_20261107/**` / 变更档 | `ses_e4c8ec6fdffeYCAZ4BKeZhataT` | `note.md §二十七` / 本表 / `checklist.md §十八` | **通道 A 已闭合（机器面）；UI IPC = 闸门包；MDLT 未执行** |

**结果**：F40 适配器 2/2 PASS（GREEN 10 passed + 2 skipped；RED 2/2 AssertionError）；回归 37 passed/5 skipped + blackbox 17 passed。**闸门包**：cherry main/preload 未列名（不写）、`.eureka/config` 写权待授权、旧 UI fetch 与共享桥重启须与 UI IPC 叶同批。**本轮未启 dev、未重启共享核/桥、未改 `public/`、未 git 提交。**

## 十四、F3-A 第二叶：UI IPC 落地（2026-11-08 · append-only）

> 人类批准逐文件 cherry 写面 + `.eureka/config/mode_switch.jsonl` 审计落点（本批单次，不泛化）。本轮不启 dev；不重启共享桥。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-F3A-UI-IPC | `general` | 渲染层只走 IPC → 主进程读机器令牌 → `X-Eureka-Mode-Token` POST 桥；失败回滚；不启 dev | `IpcChannel` 常量 / `EurekaModeControlService.ts` / `ApiServerService` 接线 / `preload/index.ts` / `config/agent.ts` / 单测 / `channel_a_ui/**` / 变更档 + f26 锚点 | `ses_e4c855006ffekJH5OfOkv3CP8c` | `note.md §二十八` / 本表 / `checklist.md §十九` | **通道 A 已闭合（机器面）；MDLT 待后续叶** |

**结果**：`applyTierViaBridge` 保留函数名/签名、内部改走 `window.api.eurekaApplyTier`，删除直接 fetch；主进程 `applyTierThroughBridge` 每次重读令牌（sidecar `modeControlTokenPath` → 工程根推导），令牌不回传/不打日志；失败抛错交由 `useToggleTransition.onCommit` 回滚。F40 适配器 GREEN PASS（main 14P/1S、renderer 17P/1S）+ RED PASS（AssertionError 2/2）；typecheck node/web 均 exit 0。**写面说明**：`src/shared/IpcChannel.ts` 实际位于 `packages/shared/IpcChannel.ts`（`@shared` 别名），已按实际位置最小写入并登记。**未启 dev、未重启共享桥、未改 `public/`、未 git 提交。**

## 十五、F3-A 修复叶：MDLT 两缺陷 P0/P1（2026-11-08 · append-only）

> MDLT 命中两个真实缺陷；本叶只修 `u0_mode_control.py`（令牌 ACL 时序 + 错误语义）与 `.opencode/tool/governance_submit.ts`（按实例桥址寻址）+ 测试/锚点；**本轮不启 dev**（MDLT 由后续叶重跑）。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-F3A-P0P1-FIX | `general` | P0 令牌先 replace 后限权 + 持久化失败 fail-closed；P1 桥址解析（EUREKA_BRIDGE_BASE_URL/PORT，回退 8770）；通道 A GREEN/RED | `u0_mode_control.py` / `governance_submit.ts` / `test_u0_mode_control.py` / `channel_a_fix/**` / 变更档 + f26 锚点 | `ses_e4c6b8b9effeQO1Vmqkge07KUg` | `note.md §二十九` / 本表 / `checklist.md §二十` | **通道 A 已闭合（机器面）；MDLT 待重跑** |

## 十六、F3-A MDLT 三轮（2026-11-08 · append-only）

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| f26-F3A-MDLT-R1 | general | SI 实例 MDLT；命中 P0 令牌 ACL 时序 + P1 硬编码 8770 | `ses_e4c7cf318ffeSnolrONDqkXH9y` | `mdlt/REPORT.md` | BLOCKED（真红） |
| f26-F3A-MDLT-R2 | general | P0/P1 修复后重跑；命中 `IpcChannel.js` 陈旧 | `ses_e4c6649a3ffeGxr0oroib4qbxP` | `mdlt_r2/REPORT.md` | B1 红；B2/B3/B4 绿 |
| f26-F3A-MDLT-R3 | general | 修 `IpcChannel.js` + UI 路径重跑 B1–B4 | `ses_e4c578846ffeorJsPD9t0ZrreZ` | `mdlt_r3/REPORT.md` | **B1/B2/B3/B4 全 PASS** |

**R3 结果**：B1 UI sage→command→madness→sage + 默认审计 `.eureka/config/mode_switch.jsonl` 3 行；B2 UI 进 madness + anchor 自动批准（Homura、U1 规则引擎 + 【疯狂档预授权】）；B3 UI 切回 sage 人类裁决卡；B4 无/错令牌 403。**残余**：contract 写 public live 未测（无授权）；共享桥 8770 未重启（旧进程）。

**结果**：P0 `_persist_token` = 先 `os.replace` 后 `_restrict_permissions(target)`（删除 tmp 限权；replace 失败清理 tmp 抛 OSError）；`ensure_token` 记 ERROR 后抛、不缓存；`verify_token` 捕获 Exception → False（403 不 500）。P1 `resolveGovernanceBridgeBase(env)` 纯函数 + `${bridgeBase}/api/governance/submit`。F40 适配器 5/5 PASS：GREEN `test_u0_mode_control.py` 14P/3S；P0 RED 1 failed AssertionError；P1 GREEN 5/5 等值 + 源码无 8770 直连；P1 RED AssertionError；回归 routes+sink+mode_runtime+e22 = 37P/5S。证据 `test_reports/f26/f3_ui_only_20261107/channel_a_fix/adapter_run/**`（run `20261107T012103Z_33884`）。**未启 dev、未重启共享桥、未改 `public/`、未 git 提交。**

## 十七、W2-C 静态实施/材料（2026-11-08 · append-only）

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W2-C** | 主线程内联（未拉叶） | Q1 s0601 包 + Q2/Q8 C5 全能力 + WP7 30 owner + Q5a/Q5b 品牌 + Q13 provider + Q14 接线 + Q6/Q7/Q9–Q12/Q15 | —（单线程，无 task_id） | `ledger/w2c_static_brief.md` + `ledger/s0601_q1_semantic_separation.md` + `ledger/w2c_brand_inventory.md` | **静态材料已落 / 未闭合** |

- **产出**：三份 ledger + `.trae/documents/20261108_模块0_f26空目录删除与W2C静态包.md`；四锚/note append。
- **未做 / 待办**：Q1 s0601 未提交（Geass/人类）；WP7 30 未实现；品牌可感知残留 10 实例未清（需 cherry token）；Q13 重测待前置；Q14 未实现/未跑；Q9 待人类 Cherry；坐签①未发生。
- **边界**：未跑 live/测试、未写 public/current-note/DECISION_SHEET、未 git 提交、未起 dev。

### W2-C2（2026-11-08 · append-only）

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W2-C2** | 主线程内联（未拉独立 subagent） | Q5a 可感知品牌残留核验 + H2 旧名统一 | —（内联，无 task_id） | `ledger/w2c2_i18n_cleanup.md` + `.trae/documents/20261108_模块0_f26W2C2品牌i18n清理.md` | **H2 已完成 / 残留登记未清（授权外）** |

- **H2**：三语 `eureka.f25.planEntry.inject` 已改 `X4-kongming-spec-forge`（授权内）。
- **10 残留**：10/10 核验登记，0/10 修改（`agent.cherryClaw.warning.bypassPermissions` ×3 / `ovms.description` ×3 / `settings.display.custom.css.cherrycss` ×3 / `pages/code/index.ts:39`），token T1–T4 已出。
- **边界**：未跑 live；未写 public/current-note/DECISION_SHEET；未改 `CodeToolsService.run()`/claudecode；未 git 提交。

### W2-C3（2026-11-08 · append-only）

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W2-C3** | `general`（本叶） | f26-Q5a 可感知品牌残留 10/10 清理（T1–T4，三语同步） | 拉起方回填（子代理不自报） | `ledger/w2c3_brand_cleanup.md` + `.trae/documents/20261108_模块0_f26W2C3品牌可感知清理.md` | **10/10 已清零（静态）** |

- **改动**：`agent.cherryClaw.warning.bypassPermissions` ×3 / `ovms.description` ×3（仅文案中性化，路径功能未动）/ `settings.display.custom.css.cherrycss` ×3 / `pages/code/index.ts:39` label → `Built-in Code Tool`。
- **校验**：三语 `json.load` OK；值级品牌残留三语全 0；`check-i18n.ts` RC0；`tsgo typecheck:web` 唯一错误 = f35 `soundscape/__tests__/adapters.test.ts`（无关）。
- **保留**：`CherryIN`/`CherryAI` 外部真名；`.cherrystudio` 功能路径；键名/DB/日志/注释。
- **边界**：只改可感知值；未跑 live；未写 public/current-note/DECISION_SHEET；未改 `CodeToolsService.run()`/claudecode/23333；未 git 提交。
- **协同**：使用 TK-1；与 W4-P4 文件集不重叠，若同刻由主线程确认串行。

## 十八、W4-M1 madoka 实现（2026-11-08 · append-only）

> 完整 = `ledger/w4m1_impl_brief.md`；**不跑 live、不改 public/current-note、不写 cherry**。

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W4-M1-LEAD** | 主线程内联 | WP1 状态机（模块3 单写）+ WP2/6/7/9（U0 门控/桥端点/auto_continue）+ U3/编排消费 | 主线程（非 subagent） | `ledger/w4m1_impl_brief.md` + 本表 | **静态代码面已落 / 未闭合** |
| **W4-M1-L-A** | `general` | Q1 U7 编译面（模块7 两字段 + 访问器 + 测试） | `ses_e48a5e0f5ffe1FWVyWfHzAQ5UV` | `test_reports/f26/w4m1/wp1_u7*` | **叶交付（静态 PASS）** |
| **W4-M1-L-B** | `general` | Q1 prompt 段 + public U7 patch（不改 public） | `ses_e48a5c74cffedZQgqZ0orClypD` | `test_reports/f26/w4m1/q1_prompt*` + `ledger/patches/public_u7_semantic_separation.patch.md` | **叶交付（静态 PASS）** |

- **证据**：`test_reports/f26/w4m1/{wp1_wp3_green,wp1_wp3_red,wp1_u7,q1_prompt,u0_green,u0_red,u0_regression,u0_routes}`（F40；GREEN PASS / RED 预期 FAIL）。
- **未落**：U7 s0601/public patch；cherry 30 项能力门控；Q14 live/通道 B/红队；C5 全能力；R1–R9 见 brief §九。
- **边界**：未跑 live/起 dev；未写 public/current-note/DECISION_SHEET/cherry；未 git 提交。

## 十九、F3-A A–M 剩余收口（2026-11-08 · append-only）

> 说明：请求编号为 §十七，但 §十七 已被 W2-C 占用（append-only 不覆写），故顺延为 §十九。证据根 = `test_reports/f26/f3_ui_only_20261107/closeout_final/**`。本叶不改业务代码，**唯一代码变更** = token tmp sweep 的 legacy-ACL 回退（人类授权例外）。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| f26-F3A-BRIDGE | `general` | 桥侧令牌门 403 + append-only 审计 + sidecar `modeControlTokenPath` + 通道 A 单测 | `u0_mode_control.py` / `u0_http_bridge.py` / `test_u0_mode_control.py` / `channel_a/**` | `ses_e4c8ec6fdffeYCAZ4BKeZhataT` | note §二十七 / 本表 / checklist §十八 | 已闭合（机器面） |
| f26-F3A-UI-IPC | `general` | 渲染层只走 IPC + 主进程读令牌注入 header | `EurekaModeControlService.ts` / `preload/index.ts` / `config/agent.ts` / `channel_a_ui/**` | `ses_e4c855006ffekJH5OfOkv3CP8c` | note §二十八 / 本表 / checklist §十九 | 已闭合（机器面） |
| f26-F3A-P0P1-FIX | `general` | P0 先 replace 后限权 + 持久化失败 fail-closed；P1 桥址按实例解析 | `u0_mode_control.py` / `governance_submit.ts` / `channel_a_fix/**` | `ses_e4c6b8b9effeQO1Vmqkge07KUg` | note §二十九 / 本表 / checklist §二十 | 已闭合（机器面） |
| f26-F3A-MDLT-R3 | `general` | SI-20000 MDLT B1–B4 + C + contract live | `mdlt_r3/REPORT.md` / `mdlt_r3/evidence/**` | `ses_e4c578846ffeorJsPD9t0ZrreZ` | note §三十一 / 本表 / checklist §二十一 | B1–B4/C/contract PASS |
| f26-F3A-A–M-CLOSEOUT | `general`（本叶前一轮） | A–M 收口复跑 | `channel_a*/`、`mdlt_r3/evidence/closeout_*` | 当前不可判定（本轮未落盘；拉起方回填） | note §三十一 / checklist §二十一 | 机器面 + 受控 live 已闭合；8770 复跑于收口末轮 |
| f26-F3A-CLOSEOUT-FINAL | `general`（本叶） | token tmp 清理 + contract SHA 复算 + 8770 只读/负面复核 + 锚点同步 + GN-004 direct | `closeout_final/{token_tmp_cleanup.json,contract_rollback_verify.json,8770_verify/**}` + `GN004_final.md` | 当前不可判定（子代理无法读取自身 task_id；拉起方回填） | 本表 / note §三十一 / checklist §二十一 | 已交付（GN-004 警示放行；G2 待主线程） |
| f26-F3A-GN004-FINAL | `GN-004` | closeout_final + 剩余项独立终审 | `closeout_final/GN004_final.md` | `ses_e48360c30ffemgaLyvr5wj7aeG` | note §三十一 / checklist §二十一 | 完成（**警示放行**，非通过/非阻断） |

**本轮结果（2026-11-08）**：
- **token tmp（含真实 FAIL 留痕）**：`bridge_mode_token.tmp.26112` 已删除（原 43B，ACL 旧 `(R)`）。`ensure_token` 启动 sweep 已存在但无法清 legacy `(R)` tmp：`adapter_probes2`（04:51）= **FAIL**，`stderr` 明确 `stale token tmp cleanup failed (...tmp.26112, type=PermissionError)`；02:29 新桥启动日志亦记同一 WARN。**修复后复跑**（非首跑绿）：补 `_sweep_stale_temp_tokens` 回退「unlink 失败 → `_restrict_permissions` → 再 unlink 一次」+ 新测试 `test_sweep_retries_after_restrict_on_permission_error`；`adapter_probes3` PASS（0.734s，实际经 sweep 删除真实文件）+ `adapter_token_tmp_tests3` rc0（Ran 37 tests / skipped=5，2.121s）。证据 = `closeout_final/token_tmp_cleanup.json`（含 `history` 字段）+ `adapter_probes2`（RED）+ `adapter_probes3` / `adapter_token_tmp_tests3`（GREEN）。**诚实边界**：ensure_token 调用点已有静态断言；深链端到端 legacy-ACL 仅通过同一 `_sweep_stale_temp_tokens`（其调用者）观测，未另造 `ensure_token()` 专属 legacy ACL 复现（试造时因临时目录 FILE_DELETE_CHILD 允许删除而不可复现，已撤回该测试）。
- **contract 回滚 SHA 复算**：当前 `public/config_template/` = `186b40f380b8e2cd86ef472a8b126ca786cd64a18583b2d94ea67e70ee88d0a0`（7 文件）、`_f3a_contract_live_probe.json` 不存在；mid = `df75441de0bbea8bb051afbcec67c2e286915fc9791420ac3842480a3ed2e5fc`（8 文件）、post = pre 同 SHA。证据 = `closeout_final/contract_rollback_verify.json`（PASS）。
- **8770 令牌门复核**：GET 200（常规档/sage）；无令牌 403；错令牌 403；模式与审计（44→44）不变；sidecar pid 12960、`modeControlTokenPath` 存在；令牌文件存在且 ACL `(R,W,D)`；**未发送正确令牌**。证据 = `closeout_final/8770_verify/**`（F40 PASS）。
- **8770 重启**：精确 PID `11180→12960`（kill 02:29:28、healthz ready、cherry/kernel owner 未动）。残余 = `/healthz.b7` 02:29 快照 failed（旧 worker 7460 已死），**当前 running（pid 27128，integrity ok；lag 随采样波动，终检 153.7s；persistentInconsistencies=13）**；非本轮引入。
- **GN-004 direct 终审**：`ses_e48360c30ffemgaLyvr5wj7aeG` = **警示放行**（全文 `closeout_final/GN004_final.md`）；SOFT_BLOCK 已按 note §31 / checklist §21 更正（token tmp FAIL 留痕、A–M 逐项口径、回归 37P/5S、dev-45/47 registry 口径、G2 待主线程）。**不得写成通过。**
- **边界**：未启 dev、未再次重启 8770、未触碰 f24gb hung pid 18952、未写 current-note（主线程 G2）。

## 二十、W4-M1b WP7 剩余 30 项门控（2026-11-08 · append-only）

> 完整 = `ledger/w4m1b_wp7_brief.md`。**不跑 live、不改 public/current-note、不碰 CodeToolsService.run()/claudecode/23333。**

| 阶段标签 | subagent_type | 任务包内容 | 实际 agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W4-M1b-WP7** | 主线程内联（未拉叶） | 30 项逐项分类 + bridge 面运行期门控 + kernel 投影原语 + renderer empty-model 门控 + F40 双跑 | 主线程（非 subagent） | `ledger/w4m1b_wp7_brief.md` | **代码级静态面已落 / 未闭合** |

- **证据**：`test_reports/f26/w4m1b/{wp7_backend_green,wp7_backend_red,wp7_backend_regression,wp7_renderer_green,wp7_renderer_red}`（F40）；GREEN PASS / RED 预期 FAIL；回归 `137 passed, 5 skipped, 15 subtests`。
- **未落**：余 23 项依赖 cherry 主进程/核配置写面（§4.2.1 未列名）+ 共享核跨实例裁决；通道 B/live 未跑。
- **测试变更**：`test_u0_compaction_gate.py::test_bridge_summarize_uses_gate` 由 `is_compaction_exposed` 收紧为 `compaction_available`（仍证含 `self_compaction_gate`）；不放宽、红先证成立。
- **边界**：未启 dev；未写 `public/current-note/DECISION_SHEET`；未改未列名 cherry 文件；未改 `opencode/`；未 git 提交。

---

## 二十一、F3-A final2 收口更正（2026-11-08 · append-only）

> 原文保留：§十九（F3-A A–M 剩余收口）与 §二十（W4-M1b WP7）原文不改；本段为 final2 更正，证据根 `test_reports/f26/f3_ui_only_20261107/closeout_final/**`。本叶不改业务代码。

| 项 | final2 结果 | 证据 |
|---|---|---|
| 8770 最终 pid | 原文保留 `11180→12960` 与 05:11 的 `9636`；**本次 `9636→24132`**，start `06:27:21 > 06:01:09`（加载 06:01 码）；sidecar 24132；审计 44；verify PASS | `closeout_final/8770_restart_final2.json`、`8770_restart_final2/{pre,post}_state.json`、`8770_verify_final2/**` |
| E 回滚 | **已补测**：8P/2S，pytest 0.86s / adapter 2.602s；2F-red；1 条 test-only coroutine warning 登记 | `closeout_final/e_rollback_final/**` |
| preflight | **部分/UNDECIDABLE**（`three_source_complete=false`，main config_port 未暴露；owner 16492≠pid 27360；stale=true） | `closeout_final/preflight_three_source_run2/**` |
| GN-004_final2 | **警示放行**（无 SOFT_BLOCK）；残余：human Cherry UI live / b7 `persistentInconsistencies=13` / 生产 8770 正向令牌路径 UNDECIDABLE / 写面测试文件已补列 / 9636 代码时点（已随重启消解） | 本段 + `closeout_final/8770_verify/**` |
| B1 首跑 | FAIL 登记 **D-T4 flake**（DOM/HTTP 读回滞后一步，重试 PASS） | `mdlt_b1_retry` |

- **三值**：8770 final2 重启+令牌门 = PASS；E 回滚 = 已补测；preflight = UNDECIDABLE；GN-004_final2 = 警示放行；F3-A 整体未闭合。
- **边界**：未启 dev；未触碰 f24gb；未写 current-note（主线程 G2）；8770 重启为共享面受控重启（人类本批授权），无 guardian 在场 → 本叶同命令分离启动，已如实登记。

## 二十二、W4-M1c C5 剩余 23 项门控（2026-11-08 · append-only）

> 完整 = `ledger/w4m1c_c5_brief.md`。**不跑 live、不改 public/current-note、不碰 CodeToolsService.run()/claudecode/23333。**

| 阶段标签 | subagent_type | 任务包内容 | 实际 agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **W4-M1c-C5** | 主线程内联（未拉叶） | 23 项分类 + 主进程门控读取面 + 启闭同步 IPC + 路由/invoke/spawn/SI 核投影门控 + cherry 写面 N 组扩张 + F40 双跑 | 主线程（非 subagent） | `ledger/w4m1c_c5_brief.md` | **代码级静态门控已落 / 未闭合** |

- **证据**：`test_reports/f26/w4m1c/{unit_green_r1536,unit_red_r1536,spawn_regression_r1536,modecontrol_regression_r1536,renderer_regression_r1536}`（GREEN PASS / RED 预期 FAIL）；`typecheck_node_r1536` / `sessionmsg_regression_r1536` = **BLOCKED(resource, >1536)**，不得再高。
- **未落**：C5 live 逐项遍历（通道 B）；共享/baseline 核配置（#3/5/6/7/8/17/18/19/20）跨实例前置（BLOCKED）；启闭同步 best-effort 残余。
- **写面**：`cherry-write-surface.md` **N 组逐文件列名**（新增 `madokaActivity.ts` + 测试 + 8 处区段）；未改未列名 cherry 文件。
- **边界**：未启 dev；未写 `public/current-note/DECISION_SHEET`；未改 `opencode/`；未 git 提交。

## 二十三、SD-02 人类裁决 A 落账（2026-11-08 · append-only）

> 落账叶（SD-02-A）。**裁决** = 人类 2026-11-08 对 SD-02 二次裁决卷 = **A（功能关闭即可）**；**收窄后语义 = 行为/直投关闭，核内部配置残余接受**。**写面** = 本 tasks append + `note.md` / `checklist.md` / `ledger/w5_c5_live_brief.md` / SD-02 卷头 / `DECISION_ALIGNMENT.md §六/§九` / `second_decision/00_README_zero_R.md` / 新档 `sd02_a_resolution.md`；**未写** `current-note.md`（G2/Homura）/ `DECISION_SHEET` / 产品码 / `public/`。

| 阶段标签 | subagent_type | 任务包内容 | 实际 agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **SD-02-A** | general（落账叶；主线程拉起） | 把二次裁决 A 写回 f26 材料：SD-02 卷头 + W5-C5 brief 9 项状态 + note/tasks/checklist + DECISION_ALIGNMENT + 00_README + 影响面档 | 见 `task_id_ledger`（由拉起方回填） | `ledger/w5_c5_live_brief.md` / `decision_reconciliation/sd02_a_resolution.md` | **已落账 / C5 未闭合** |

- **C5 产品语义（落账）**：**行为/直投关闭**——eureka 路由拒绝 + `/agents` 重定向 + 主进程 `MadokaInactiveError` 直投拒绝 + UI 特有面全 0 + 事件轨迹无 eureka（23/23 eureka 可达；chatbox 行为层 10/10）。
- **9 项状态回写**：`#3/5/6/7/8/17/18/19/20` 由 **BLOCKED（共享核跨实例）** → **`ACCEPTED-RESIDUAL（人类 A）`**；共享核 `/config` 残留 = 人类接受架构残余，不改共享核；**不宣称核内部彻底关闭**。
- **不自动闭合**：**C5 不因此自动闭合**（f26 整体仍需 C3 / C9 / 契约 / 签收等门项）。
- **边界**：证据测量原文（`test_reports/f26/w5_c5/matrix.*`）保持 BLOCKED 不变，仅状态口径回写；本叶未启 dev、未跑 live、未改产品码/public/current-note/DECISION_SHEET。

## 二十四、F26-CLOSE 收口叶（静态；2026-11-08 · append-only）

> **四锚已读**（2026-11-08，逐份原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 6 份 ledger + `decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,sd02_a_resolution}.md`。
> **产物** = `ledger/f26_close_package.md` + `test_reports/f26/f26_close_20261108/README.md`。**本波静态；不启 dev、不跑 live；未改产品码/public/current-note/DECISION_SHEET。**

| 阶段标签 | subagent_type | 任务包内容 | 实际 agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| **F26-CLOSE** | 主线程内联（未拉叶） | C1/C3/C5/C9 现状-证据-缺口表 + 契约/装配静态核对 + 签收材料清单 + 精确复跑草案 | 主线程（非 subagent） | `ledger/f26_close_package.md` / `test_reports/f26/f26_close_20261108/**` | **静态材料已落 / 未闭合** |

- **C1** = **未闭合（静态一致 / 待 1.2.0 后复跑）**：`.pyi` 1.2.0 / schema 1.2.0 / presets 1.1.0 与实现字段·签名·枚举·归一静态一致；最后一次 green（`w4m1/wp1_u7`，2026-11-08 02:54+08）早于 1.2.0 落盘（09:06）。
- **C3** = **未闭合（证据成立、未签收）**：11-04 full 链（`execution_succeeded`）+ 11-08 dispatch 链；代码 `review_court_active is not True → 报错`（正交于档位）。残余：11-08 案未等 `execution_succeeded`；11-08 桥 pid 12960 早于 W4-M1。
- **C5** = **未闭合（证据成立、未签收；SD-02 A）**：eureka 23/23 / chatbox 行为层 10/10 / 直投拒绝 / 普通 chat 可用 / 回切同会话历史仍在；9 项核配置 `ACCEPTED-RESIDUAL（人类 A）`（不宣称核内部彻底关闭）。
- **C9** = **未闭合（提示词/行为证据成立；编译产物待复跑）**：六锚点 + Q1 + G0；command/chat 真注入证据在案；编译产物侧随 C1 复跑。
- **令牌/BLOCKED/设计分叉**：TK-1/2/3 **未占用**、无冲突；**无 BLOCKED**；**无新增设计分叉**。
- **仍需最小集**（本波不执行）：A1 C1 契约 F40 复跑；A2 C3 under-current-bridge；A3 C5 上下文/演出补证；C7 聚合 / C8 整体回退 / 新鲜 T3 / G2。
- **非声明**：不宣称 C1–C9 / f26 / 坐签① 闭合。

## 二十五、F26-LIVE 收口叶（A1/A2/A3 live/复跑；2026-11-08 · append-only）

> **四锚已读（2026-11-08 逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；另读 `ledger/{f26_close_package,w5_c5_live_brief,w4m1c_c5_brief,w5l1_live_brief,w5l1b_live_brief}.md`、`decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,sd02_a_resolution}.md`。**写面** = 本表 + note/checklist append + `ledger/f26_live_close_brief.md` + `test_reports/f26/f26_close_20261108/**` + `OFFSET_REGISTRY`；**未写** `public/`、`current-note`、`DECISION_SHEET`、产品码。装置 = offset 45 / dev-45；共享核 4096(29888) / 桥 8770(24132) / 人类 Cherry 23333(16492) 只读，未重启。

| 阶段标签 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| **F26-LIVE-CLOSE** | `general`（本叶；主线程拉起） | A1 C1 契约复跑（F40 GREEN+RED）；A2 C3 under-current-bridge（等待扩到 `execution_succeeded`）；A3 C5 上下文/演出补证；精确清理 dev-45 | `ledger/f26_live_close_brief.md` + `test_reports/f26/f26_close_20261108/**` | **由拉起方从 task 工具结果回填（本叶不自证）** | 本表 / `note §三十五` / `checklist §三十一` | **已完成（A1 PASS；A2 拆分观测终态成立；A3 PASS；C1/C3/C5/C9 证据成立、未签收）** |

- **A1**：F40 GREEN **PASS**（`34 passed, 1 skipped, 15 subtests`，2.09s）；RED **FAIL（预期红，1 failed AssertionError）**。`.pyi` 1.2.0 / schema 1.2.0 / presets 1.1.0 与实现一致 → **C1 契约复跑 PASS**。
- **A2**：主案（单案，扩等终态）**UNDECIDABLE**（dispatch GN-004 + execution_started 已观测，`execution_succeeded` 未在 120s case 墙内；GN-004 DUT ≈2m40s）；同一 submission 的 terminal watch **PASS**（`execution_succeeded` + child GN-004 结论）。**不把单案 UNDECIDABLE 改写成 PASS。**
- **A3**：run1 = D-T3 器械失败（参照 topic 属 code-agent 注册会话）；run2（真实 UI 选中 eureka agent + agents.db→kernel 映射 + 0.15s 相位采样）= **PASS**（同一 kernel session `ses_e4c0bdbfdffeuyjCAsP2EZdz52`；message/part 单调；相位链 `searching→to-chatbox→idle` / `engaging→arriving→idle`；红先证 4/4；器械自检全绿）。
- **清理**：`cleanup_dev45.py` = **PASS**；5218/9378/23378 全 closed；共享面 owner 前后不变；offset 45 已释放。
- **三值**：**C1 / C3 / C5 / C9 = 证据成立、未签收**；不宣称 C1–C9 / f26 / 坐签① 闭合。**无新增设计分叉、无 BLOCKED**（A2 单案 = UNDECIDABLE 已如实登记）。
- **签收仍缺**：C7 聚合、C8 整体回退、新鲜 T3、G2、C5 演出视觉（A3 仅相位机判）；A2 单案口径需人类裁定 DUT 豁免或接受拆分观测。
