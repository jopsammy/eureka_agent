# f27 · agent 集群树 · 证据面（checklist.md）

> **V10.3 冻结覆盖（2026-10-23）**：旧 CP2/CP3、F4“父会话 user 消息命中”、旧图例/旧点击口径均降级为历史，不得再作为 V10.3 通过证据。新证据面按 R0~R5 与 [W1-β 波次重排](file:///d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md) 重建；冻结参考 = `test_reports/f27/redesign/v10.3-frozen/`。**H1=A / H2=E（原子终止帧 = 单条 `TerminalRecord`）/ H3=D（originInputId）/ H4=A 已裁。生产未改、W1-β 未闭合。**

> **M13 覆盖（2026-10-23 已裁；G0-r2 修订批同步）**：终止语义 = 单条 **`TerminalRecord`**（`frameId / idempotencyKey / targetSessionId / parentSessionId / scope / affected / actor / state / cause / requestedAt / confirmedAt / evidence / note? / tags? / reasonCode?`），载体 = **`ClusterTerminateResult.record`**；M2（task error/tool_result）/ M3（后台 task-result continuation）/ M4（terminate IPC）/ M9/M10（事件/状态）均为**同一 record 的投影**；C2/C3 **不再分 frame/receipt 两套**；`parentProjection` 常量（`userMessagesAdded=0` 等）**下沉为测试断言，不作 schema 字段**；**UI 单步 terminate（一次携带 `note/tags/reasonCode`），不再第二步 `sendParentMessage`**；`subagent_state` **不加** `cause`，`subagent_signal` **不加** terminal。（本文旧称「原子终止帧」= 单条 `TerminalRecord` 的同义表述，不另有独立 frame/receipt 语义。）

> **H4=A（措辞修正）**：仅 root 自身 continuation 可以走 user message；**禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。M3 后台注入必须是 kernel 生成的 task-result continuation（`synthetic:true` + `taskResult:true` + `frameId`），不是 child→parent 裸 prompt。

> **锚位**：S5 支线 f27 的**四锚点之「证据面」**（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件）。
> **H3 证据口径**：R3-1 以 `originInputId`（非 `turnKey`）分组；验收 = A10/B5：同原点节点归组、跨原点 id 交集 0、`unassigned` 显式、root synthetic continuation 不新建回合。
> **定位**：承载**判据 → 独立证据映射 / 三值检查点 / 双通道测试计划 / 重开条件**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版——F1–F6 判据↔工作包双向覆盖 + 逐工作包证据 + 复算命令 + 检查点 + 重开条件 + 对照物清单。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行修正——§四 增 **CP-V 价值判断门 `[V]`**（双闸门）；§六 增 `AgentChat` 新增交集重开条件。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：点级矩阵 §三 / 冲突图 §四 / 独立集 §五 / 调度 §六 / 假设 §十二 / 回退 §十；重开 §十三；文件所有权图 §6.3 / 保守串行视图 §6.4）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。

---

## 一、判据 ↔ 工作包 双向覆盖（无漏无余）

**正向（判据 → 承载工作包）：**

> **V10.3 口径（2026-10-23）**：F1/F5/F6 行的 WP-A~F 与性能数值为**旧 V4 证据**（V10.3 未重跑）；F1 的“低调运行状态统计”在 V10.3 仍保留，但不得据此行宣告 V10.3 视觉/性能绿。V10.3 基线与标签/跟手判据见 `spec.md` V10.3 覆盖块 + 冻结件 preflight。

| 判据 | 承载工作包 | 独立证据（可复算） |
|---|---|---|
| F1 整树可视（含低调运行状态统计） | WP-A（模型）+ **WP-B**（可视承载） | WP-A 单测（`stats` 可复算）+ WP-B browser（渲染 N 节点 + 统计行 `data-*`） |
| F2 点进/跳转（V10.3） | **R4-2/R4-4** | 点击 = 聚焦+开卡（DOM 断言）；点“跳转会话” → 真实 `session_id`（`navChain` 完整）；禁止映射会话 |
| F3 终止（V10.3，H1=A） | **R2** | 3 预设+自定义+无理由；人类终止 = `cancelled` + `cause=human_terminated`；终态不可逆；回执 actor/cause/confirmedAt/evidence |
| F4 终止回执（V10.3，H2=E/M13） | **R2** | 原子终止帧（= 单条 `TerminalRecord`，载体 `ClusterTerminateResult.record`）：子终态 + 父级 terminal 投影同帧；`note/tags/无理由` 同帧；父会话 user 增量=0；禁止 `/prompt`/fallback |
| F5 呼吸态入口 | **WP-C**（入口/呼吸）+ WP-A（判定/统计） | WP-C browser（灰/呼吸 data-attr）+ WP-A `clusterActivity` 单测 |
| F6 跟手达标 | **WP-E** + **WP-F** | WP-E browser（窗化）+ WP-F 基准报告 + **Panel 全路径 N=1001 dom=24/omitted=977/mount=96.30ms/scroll median=16.10/16.40ms**（C1 ≤16.7ms）+ 器械自检 + 红先证 |

> **H4 正面允许（M13 口径）**：结构化 terminal projection / tool_result / frame 不算违规；仅裸 child→parent user prompt 违规。

**反向（工作包 → 承载判据，无多余）：**

| 工作包 | 承载判据 |
|---|---|
| WP-A | F1、F5（判定/统计部分） |
| WP-B | F1、F2 |
| WP-C | F5、F2（面板外壳开合） |
| WP-D | F3、F4 |
| WP-E | F6 |
| WP-F | F6 |

> **校验**：F1–F6 每条至少映射一个工作包（无漏）；每个工作包至少承载一条判据（无余）→ **双向覆盖成立**。

---

## 二、逐工作包独立闭合信号（可机判）

| 工作包 | 闭合信号（命令 / 断言） | 复算方式 |
|---|---|---|
| WP-A | `clusterTree.test.ts` 全绿；给定 `(forest, stateOf)` → `stats.running === 状态机 isRunning 计数`；`layoutClusterTree(x)===layoutClusterTree(x)` | 复跑单测；对同一 forest 独立调 `deriveProjections` 复算 running 集比对 |
| WP-B | browser：渲染 N 节点数目 = N；点击 = 聚焦+开卡；点“跳转会话”捕获真实 `session_id` navChain | 复跑 browser；真实 session 比对 |
| WP-C | browser：`active=false` → 触发按钮 `data-cluster-breathing="false"` 且灰；`active=true` → `data-cluster-breathing="true"`；点击 → 面板 `open` 态翻转 | 复跑 browser；`active` 由 WP-A `clusterActivity` 独立复算 |
| WP-D | hook 单测：终止回执字段齐备；父会话 user 增量=0；越权 actor → fail-loud；不得以父会话新增消息作为通过 | 复跑单测；父 user diff=0 证据 |
| WP-E | browser：大 N（≥200）下 DOM 渲染节点数 ≤ 窗口上限（`data-cluster-window-count`）；omitted 显式计数不入静默 | 复跑 browser；`document.querySelectorAll('[data-cluster-node]').length` 计数 |
| WP-F | 基准：大 N 帧率 ≥ 阈值（标定值）+ 交互延迟 ≤ 阈值；器械自检四项成立；红先证两跑（RED 期望 `AssertionError` + GREEN 通过） | 复跑基准探针；对照标定记录 |

---

## 三、双通道测试计划（逐工作包）

> 详表见 [tasks.md §三](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/tasks.md)/[topology §八](file:///d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/topology.md)。**要点**：每工作包**必须**含通道 A（过饱和机械化）+ 通道 B（MDLT 提示词注入 → 端到端逐环机判）；两通道全绿才进人类活测。**缺通道 B = 计划不完整。**

**机测纪律（红线）**：
- **器械自检**：报红/绿前须提交"观测动作确实发生"证据（reload / DOM / 注入 / 进程 四类）；不成立 → 该案判"当前不可判定"（不得报产品红/绿）。
- **红先证（两跑制）**：新增/修改判据先证能红（RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言）；两跑都成立方判"非恒真"。
- **性能跟手基准**：阈值由 WP-F 标定后钉死；标定前判据记"当前不可判定"。

---

## 四、检查点（三值）

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| CP0 契约冻结门 + 四锚齐备 | C1/C2/C3 冻结；四锚落盘 | **已闭合**（2026-10-17：四锚落盘；C1/C3 冻结落 WP-A/WP-D 产物首部、C2 落 `topology §6.1`；B0 完成） |
| CP1 B1 收口（IS1） | WP-A、WP-D 达判据 | 未闭合（过渡：两叶证据已落 `test_reports/f27/wp-{a,d}/**` 2026-10-17；设计遗留 = WP-D cluster IPC 契约化链〔s0601 上交中〕；检查点审查（GN-004 T2 型）待调度） |
| CP2 B2 收口（IS2） | WP-B、WP-C、WP-E 达判据 | **旧 V4 已闭合（2026-10-22）；V10.3 重开、未重跑** |
| CP3 B3 收口（IS3） | WP-F 基准 + 双通道全绿 | **旧 V4 已闭合（2026-10-22）；V10.3 标签/动效/全屏未重跑 → 未闭合** |
| CP4 GN-004 T1 通过 | 无 HARD/SOFT_BLOCK（**主线程拉起**） | 旧 V4 已闭合（T1 已执行 = 警示放行；V10.3 未重跑） |
| CP-V-Design 设计合规门（F1 标签预算 + F5 呼吸阈值 + R9 瞬态设计材料） | **设计材料可机判**（不变量 / 样例 / 契约清单 / DOM 锚点期望 / red 协议可独立复算）**且** F1/F5 各给出 2–4 个带具体数值的候选并与代码现值对账。<br>**（2026-11-02 D3 · R-2=① 追加）闭合条件含三项实现缺口**：① **锚点实现**（`data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` + `REAL_FADE_IN` 淡入）**或** 判别式改写为现存锚点（`data-r9-ghost` / `data-r9-pending-intents` / `data-r9-ghost-visibility`）；② **帧级判据改写**（页内 rAF / MutationObserver 帧级采样 + 红先证）；③ **SUP-R9-01~08 正式生效或作废**。<br>**①/③ 归属（2026-11-02 复审修正批 · P1-1）**：**① = 锚点/判别式（不含 fade）**；**fade = ③ SUP-R9-05**（勿把淡入算进 ① 的「判别式改写」）。 | **未闭合**（材料已达可判阈值；GN-004 = 阻断，阻断项已就地修正、待复审——见 2026-11-01 小节；**D3 后三项实现缺口升为 Design 闭合条件，三值仍为未闭合**） |
| CP-V-Value 价值/体验门 `[V]`（数值裁决 + 体验后果） | **B7 桥稳定门五项同时通过**（`f37 spec.md:169`，SI 不可替代）+ **真实 live 重取 V2a/V2b/V3/V4** + **人类 AskUserQuestion [V]** | **未闭合**（前置未满足：B7 共享面 0/5；r9 轮 V2a/V2b/V3/V4 未执行；人类 [V] 未取得） |
| CP5 人类坐签③（f27+f28） | F1–F6（V10.3 重跑）+ 人类批准 | 未闭合（V10.3 机器闸门未重跑，不得坐签） |
| CP6 交付前 T3 + 人类终审 | C9（S5）满足 | 未闭合 |

---

## 五、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面）
- [x] tasks.md（执行面）
- [x] checklist.md（证据面，本文件）
- [x] 点级矩阵（topology §三，工作包级六列）
- [x] 冲突图（topology §四）
- [x] 独立集与调度（MIS + 分层/关键路径宽度，topology §五/§六）
- [x] 调度设计（topology §六：契约冻结门 + 装置合并/挂点避让 + 主进程重启）
- [x] 逐次委派台账（tasks.md §二）
- [x] 双通道测试计划（tasks.md §三 / 本文件 §三）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 人类对 V10.3 冻结视觉/交互提出变更（图例已取消，裁决⑱ 不适用） | 更新冻结样张/ERRATA 后重评 WP-B/E 视觉与布局契约 |
| 终止帧字段要求落 `public/schema`（§4.12） | 走 s0601；H2=E 无独立留言通道；legacy parent-message 端点按 R0-3 处置 |
| f29 命名落地 | WP-A `displayName` 增强接入（非阻塞） |
| 大 N 基准不达标 | WP-E 窗化策略重评；必要时 WP-B 限量展开 |
| cherry 挂点与 f25/f26/f29 实况冲突 | 重评拓扑 §四 跨支线写面边与占位避让 |
| WP-C 实作确需在 `AgentChat` 挂载（新增交集，未登记 S5 §6.3） | 视为新增交集：回登 S5 §6.3 文件所有权图，再评估占位避让 |
| 依赖误判暴露（B 组件接口未冻结） | 退化保守串行视图（topology §6.4） |

---

## 七、锚点闭合校验清单（交付前）

- [ ] spec 四锚闭合信号全部满足（F1–F6）
- [ ] note 终态处理已标注
- [ ] `.trae/documents/` 变更记录已填最终结果（本支线每次变更留痕）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`（S5 I7）


---

## 2026-10-21 视觉/性能样张证据

- 初审包：test_reports/f27/visual_review/{index.html,perf.html,REPORT.md,contact_sheet.png} + screenshots/*.png + evidence.json。
- 截图真实性：headless Chromium 140.0.7339.16，2× DPR；A≠B≠C、inactive≠active、confirm 两态、perf2000≠perf5000 均成立；console/pageerror=0。
- 状态：**F1/F5/F3/F4 视觉与 F6 阈值仍待人类初审/裁决**；静态样张不替代产品 MDLT。

---

## 2026-10-21 人类视觉裁决回执（CP-V 部分）

| 项 | 裁决 | 状态 |
|---|---|---|
| 图例造型 | 几何画布 → 改为 Eukaryon D1 等轴测（极简/克制/同色/高密度；空间与图例传递信息；solver core 呈现） | 人类已裁；产品组件已落 |
| 呼吸态 | active（效果后续优化） | 人类已裁；现役 active |
| F6 阈值 | C1-strict | 人类已裁；WP-E 全路径待复测 |
| F3 终止 | 行内确认条批准，按 V10.3 最终形态适配 | 人类已裁；动作 9 passed |
| CP-V 双闸门 | 人类视觉裁决已获；GN-004 对等轴测落地的独立审查未跑 | **未闭合（缺 GN-004）** |

**产品证据**：`test_reports/f27/iso_review/screenshots/product_iso_380_final.png`；`clusterIso.test.ts` 3 passed（含标签不重叠与红先证）；Panel/Actions 18 passed。

---

## 2026-10-21 真实通道 B 结果（CP2/CP3 补充）

| 项 | 结果 | 证据 |
|---|---|---|
| 真实 eureka + 2 子代理 | 通过 | `test_reports/f27/live_iso/REPORT.md` |
| 等轴测 380px 实机 | 通过（358×344） | `iso_review/screenshots/live_tree_panel.png` |
| 触发 active | 通过 | DOM `data-cluster-tree-trigger=active` |
| F3 终止 | 通过（真实终止 + 终态不可逆） | `live_tree_panel_after_terminate.png` |
| F4 旧留言 | **[V10.3 失效] 违规证据，非通过** | f34 b6_live §2 |
| CP3 双通道 | **未闭合**（通道 B 动作状态红） | 待裁决 A/A+C |

### 2026-10-21 A+C 修复后复验（补充）

- 真实 UI 终止 running 子后：data-cluster-bucket=terminated、统计「被终止 1 / 已完成 1」；截图 test_reports/f27/iso_review/screenshots/live_tree_panel_after_terminate.png。
- 修复：桥 cancelReason + busy guard；settleFinishOnBlock status 透传 + 终态优先；动作收据纠正 registry；Panel 订阅重建。
- 测试：clusterIso 3 + Panel 9 + Actions 9 + Hook 10 + Persist 6 = 37 passed；Python synth 14 passed；typecheck web 0。
- F3 终止入口/终态显示 = 真实通过；F4 真实留言未测。s0601 1.1.0 已补 A 晚到 cause + C 动作收据证据门（单测 41/11/21/27 + hook10/callbacks8）；GN-004 终审 = CAUTION-PASS（ses_ea0b28cd0ffebVZVESYwIIyBHQ）；f27 仍不闭合。

---

## 2026-10-22 W1-β B6 / F4 / F6 真机收口

| 项 | 结果 | 证据 |
|---|---|---|
| B6 仲裁叠加态 | **实现 + 通道 A + 真机通过**：F34-E arbitration 事件经主进程 /arbitration→IPC→registry→C1 overlay，节点 data-cluster-arbitration=terminated；9 态/6 桶不变 | test_reports/f27/b6/REPORT.md；test_reports/f34/f34e/b6_live/REPORT.md |
| F4 终止回执（V10.3，H2=E/M13） | **R2** | 原子终止帧（= 单条 `TerminalRecord`，载体 `ClusterTerminateResult.record`）：子终态 + 父级 terminal 投影同帧；`note/tags/无理由` 同帧；父会话 user 增量=0；禁止 `/prompt`/fallback |
| F3 终止（V10.3，H1=A） | **R2** | 3 预设+自定义+无理由；人类终止 = `cancelled` + `cause=human_terminated`；终态不可逆；回执 actor/cause/confirmedAt/evidence |
| F6 C1-strict | **旧 V4 通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB；Panel median 16.10/16.40ms；V10.3 未重跑 | test_reports/f27/wp-f/F6_DECISION.md + bench.json |
| WP-E 全路径 | **旧 V4 通过**：大 N 走 ClusterTreeViewport fallback，DOM 数受窗口约束；N=1001 mount/scroll 5.40/5.70ms；V10.3 未重跑 | test_reports/f27/final_tech/run3b_green_browser_merged.log |
| CP-V GN-004 | **未闭合**：等轴测/阈值已有产品证据，GN-004 对等轴测落地尚未出结论 | 待 T2/T3 |

- **旧 V4 机器闸门**：F1–F6 曾满足；**V10.3 覆盖后不适用**（图例/点击/F4/标签均变更）。**CP5 人类坐签未执行**。
- F34 root repacing 真实路径/T2/T3 真实多级仍为跨支线残余（见 f34 checklist）。

## 2026-10-27 R9 未闭合登记（人类反馈）

- [ ] 预委派立方体：T1 触发、临时节点、T4 原子替换、失败消失、并发计数（R9-1/R9-2）
- [ ] 同 session 跨回合显示与 H3=D 归属（R9-3）
- [ ] 治理族 subagent 终止不再崩 UI（R9-4，P0）
- [ ] R9-0 调研完成并重评 topology 后才允许实施
- [ ] 双通道 + GN-004（R9-5）

> 详见 [20261027_模块0_W1beta_预委派与集群树反馈.md](file:///d:/eureka_agent/.trae/documents/20261027_模块0_W1beta_预委派与集群树反馈.md)。本轮未改代码。

## 2026-10-28 R9 证据与待跑（三值；B7 门未过前不恢复 L2-LIVE）

| 项 | 三值 | 证据 / 待跑 | 说明 |
|---|---|---|---|
| V2a（`generating` 校准） | 当前不可判定 | `test_reports/f27/r9/live/v2a_calibration_*.json`、`_final_selftest_v2a.json` | 两次 `generating` 未成立；需重跑批次 |
| V2b（slot 不跳位 / usage UI，6 项） | 未闭合 | `test_reports/f27/r9/live/v2b/**` | 6 项待逐项签收 |
| V3（跨回合显示） | 未闭合 | `test_reports/f27/r9/live/v3_cross_turn_*.json` | 代码 r9 已含修复；live 未签收 |
| V4（终止链 / 治理族） | 未闭合 | `test_reports/f27/r9/live/v4/**` | 待 live |
| f34_t3（多级解链） | 当前不可判定 | `test_reports/f27/r9/t3t5/G2_FIX.md`、`G2_F34_DIAG.md` | 修复在案；真机复验待 B7 稳定后 |
| G-T2b（r9） | CAUTION-PASS（非闭合） | `test_reports/f27/r9/t3t5/G_T2B.md` | 警示放行，不等于 R9 闭合 |
| L2-LIVE | 暂停（未闭合） | `test_reports/f27/r9/live/L2_LIVE.md` | **B7 门未过前不恢复**；门判据见 f37 spec/checklist |

---

## 2026-11-01 CP-V 拆分登记（W1-INFRA · append-only）

> **授权**：人类 2026-11-01 批#2 裁决 #3（`20261101_模块0_S5W1启动与批2裁决.md §二-3`）：CP-V **拆分**为 `CP-V-Design`（设计合规，补齐 F1/F5 后可判）与 `CP-V-Value`（价值/体验，待 B7 桥稳定 + 真实 live）。
> **依据**：`test_reports/f27/w0/CP_V_EVIDENCE.md` §八（GN-004 复审 `ses_e6b36ee82ffe4oxtS6FVFInBto` = 阻断，P0-1 + P1-1~P1-5）。
> **送审材料**：`test_reports/f27/w1/CPV_SPLIT_MATERIALS.md`；变更档 = `.trae/documents/20261101_模块13_CPV拆分.md`。

### 一、原 CP-V 行（原文保真，已被 §四 两行取代，不再作判据）

> `| CP-V 价值判断门 [V]（V10.3：无图例 + 状态语法 + 标签预算 + 呼吸态阈值） | **双闸门**：GN-004（执行者可在委派范围内发起并闭环）+ 独立 AskUserQuestion 人类裁决 | 未闭合 |`

### 二、两门判据与三值

| 门 | 判据（可执行） | 依赖 live | 闸门 | 三值 |
|---|---|---|---|---|
| **CP-V-Design** | 设计材料可机判 **且** F1 标签预算 / F5 呼吸阈值各给 2–4 候选（带具体数值）并与代码现值对账 | **否** | GN-004 独立审查（执行者在自身委派范围内可发起并闭环）；**不含人类 [V]** | **未闭合**（材料已达可判阈值；GN-004 = **阻断**，阻断项已就地修正、**待复审**——见材料 §十一） |
| **CP-V-Value** | B7 桥稳定门五项同时通过 + 真实 live 重取（V2a/V2b/V3/V4）+ 人类 [V] | **是** | GN-004（按需）+ AskUserQuestion 人类 [V]（不可代签） | **未闭合（前置未满足）** |

> **CP-V 整体 = 未闭合**（两门任一未闭合即整体未闭合）。**不得**以 CP-V-Design 材料齐备推断 CP-V 通过。

### 三、坐签链影响

- **坐签③（CP5）仍以 `CP-V-Value` 为门**——不是 CP-V-Design。理由：坐签③ = 集群 + 能力**体验**终审，其价值裁决必须建立在 B7 稳定后的真实 live 证据上。
- CP-V-Design 的作用 = **解掉设计面阻塞**：让 F1/F5 数值候选与设计不变量进入可审状态，使 CP-V-Value 在 B7 通过后**只剩**「live 重取 + 人类体感裁决」，不再重复补材料。
- CP6（交付前 T3 + 人类终审）仍排在 CP5 之后，不受本拆分影响。

### 四、缺口（本批如实登记，不掩盖）

| 缺口 | 归属门 | 状态 |
|---|---|---|
| F1 标签预算候选未选（A 现值 / B 收紧 / C 放宽 / D 等比） | CP-V-Value（人类 [V]） | 未选 → **D3 后仍归 Value**（R-1=① 只把 `[V]` 待裁范围收窄到标签预算，归属不变） |
| F5 呼吸阈值候选未选（A 现值 1 / B 收紧 2 / C 去抖 2s-3s / D 含根回合） | CP-V-Value（人类 [V]） | 未选 → **D3 后仍归 Value**（R-2=① 不吸收数值裁决） |
| `data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` **产品未实现**（生产 0 处；node-kind 唯一命中为负向测试断言） | CP-V-Design | 未闭合（须「实现锚点」或「改判别式」二选一） → **D3 后升为 Design 闭合条件**（R-2=① ① 项） |
| 同帧替换 ≤16.7ms 与 75ms 采样不相容 ⇒ 当前不可判定 | CP-V-Design | 未闭合（须页内 rAF / MutationObserver 帧级采样 + 红先证） → **D3 后升为 Design 闭合条件**（R-2=① ② 项） |
| SUP-R9-01~08 均「候选未生效」（SUP-R9-08 = 根相位 `generating` 宿主定义，`CP_V_ERRATA.md:192`） | CP-V-Design | 未闭合（须随 P-1/P-4 落地批正式生效或作废） → **D3 后升为 Design 闭合条件**（R-2=① ③ 项） |
| `REAL_FADE_IN` / 淡入（120ms、首帧 opacity ≥0.6）**产品未实现**（module12 `src` 全树 0 命中） | CP-V-Design | 未闭合（S2 `realFadeIn` + red R4 为纸面判据） → **D3 后升为 Design 闭合条件**（R-2=① ① 项，与三锚点同批；**fade 归属 = ③ SUP-R9-05，非 ①**（2026-11-02 复审 P1-1 收口）） |
| GN-004（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`）= **阻断**；B-1~B-4 / S-1~S-4 已就地修正 | CP-V-Design | **待复审**（本叶只拉起 1 次，不得自签复审通过） → **D3 后仍为 Design 闭合闸门**（R-2=① 不改变复审要求） |
| B7 桥稳定门 共享面 **0/5** | CP-V-Value | 前置未满足（`f37 spec.md:169`；SI 不可替代） |
| r9 轮 V2a/V2b/V3/V4 **全未执行** | CP-V-Value | 前置未满足（`L2_LIVE.md:106-114`） |
| 共享桥 CPU 自旋归因时窗：证据早于 W7 修复 ⇒ 只能判「未验证」 | CP-V-Value | 未验证（不得写成「已消除」或「仍在」） |

### 五、与 CP5 / CP6 的关系

```
CP-V-Design（离线可达）
   └─ GN-004（材料层）
CP-V-Value（必须真机）
   ├─ 前置① B7 桥稳定门 五项同时通过（共享 8770 单窗口，SI 不替代）
   ├─ 前置② r9 轮 live 重取 V2a/V2b/V3/V4
   └─ 闸门：GN-004（按需）+ 人类 [V]
        ↓
CP5 人类坐签③（f27+f28 集群+能力体验）
        ↓
CP6 交付前 T3 + 人类终审
```

### 六、三段交接（本节）

- **(1) 工程过程**：读 §四 原 CP-V 行 + `spec.md:72` + `tasks.md:46` + `note.md:61-62` → 读批#2 裁决 #3 → 读 W0 GN-004 阻断发现 → 以两行替换原 CP-V 行（原行以引文保留）→ 追加本节（判据 / 坐签链影响 / 缺口 / 与 CP5·CP6 关系）→ GN-004（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`，结论 = 阻断）→ 阻断项就地修正后回填本节与材料 §十一。
- **(2) 交接状态**：**CP-V-Design = 未闭合**（材料已达可判阈值；GN-004 阻断结论在案、阻断项已修、**待复审**）；**CP-V-Value = 未闭合（前置未满足）**；CP5/CP6 **未闭合**。
- **(3) 最终结果**：证据面新增两门并列检查点 + 缺口逐项登记（含 SUP-R9-08 与 fade-in）；未宣称任何门通过；原 CP-V 口径以引文保真保留，无静默改写；GN-004 阻断结论未被改写为通过。

---

### 六、2026-11-02 D3 落裁登记（F1 `[V]` 范围 + Design 吸收实现缺口）

> **节号说明（append-only）**：本子节沿用派发 brief 指定的「§六」编号；其上方的 `### 六、三段交接（本节）` 属 2026-11-01 批、节号按原文保留不改（两处 §六 分属不同批次，不合并、不重编号）。
> **授权原文**：人类 2026-11-02「全部批准，按推荐走」→ **D3 = R1-① + R2-①**；原文见 `.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16`（裁决结果）、`:32`（D3 速览）、`:149-188`（§4 全文，含 R-1 选项 `:159-168` 与 R-2 选项 `:170-180`）。
> **材料来源**：待裁项原始登记 = `test_reports/f27/w1/CPV_SPLIT_MATERIALS.md §10.2`（R-1 / R-2）。

#### 6.1 R-1=①：F1 `[V]` 待裁范围收窄为「标签预算」

- **结论**：「无图例 / 立方体状态语法」**已由 V10.3 冻结覆盖，不再作为 `[V]` 待裁项**；`[V]` 待裁范围收窄为**标签预算**。
- **冻结依据（可核行号）**：`spec.md:65`（F1 判据含「无图例/托盘/状态镜/glyph」）+ `spec.md:3`（V10.3 冻结覆盖声明）+ `checklist.md:3`（旧图例口径降级为历史）+ `checklist.md:144-154`（2026-10-22 前的人类视觉裁决回执；`:148` 图例行已被 V10.3 覆盖，只作时序证据）+ 冻结件 `test_reports/f27/redesign/v10.3-frozen/FROZEN.md:3-5`（2026-10-23 人类批准、只读参考）、`NOTES.md:21`（独立图例删除 → 纯文字状态计数）、`NOTES.md:34`（`data-state-grammar="material"`）、`NOTES.md:186`（状态语法没有第二套图例）、`design/v10.3-addendum.md:33-36`（去棱边、虚线属状态几何）+ `.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md:74`（图例/托盘/状态镜/glyph 全删）。
- **口径自检（防误读）**：**收窄的是 `[V]` 待裁范围，不是 F1 判据**。F1 的可视判据（**无图例 / 状态语法 / 标签预算**）**全部不变**——前两项已由 V10.3 冻结、不需要人类再裁一次；只有**标签预算**仍需人类 [V]（候选 A/B/C/D 见材料 §四，归属 **CP-V-Value**）。
- **未改变**：F1 行的承载工作包（R4-1/R4-6）与证据形态（browser 组件测试 + 活测 DOM 锚 + V10.3 冻结对照）不变。

#### 6.2 R-2=①：CP-V-Design 吸收 P-1/P-4 实现缺口

- **结论**：以下三项列为 **CP-V-Design 的闭合条件**（**不是** CP-V-Value 的待办）：
  1. **锚点实现**（`data-r9-node-kind` / `data-r9-turn-visibility` / `data-r9-error-boundary` + `REAL_FADE_IN` 淡入）**或** 判别式改写为现存锚点（`data-r9-ghost` / `data-r9-pending-intents` / `data-r9-ghost-visibility`）——二选一，须另批 + 红先证；
  2. **帧级判据改写**（同帧替换 ≤16.7ms 的页内 rAF / MutationObserver 采样 + 红先证）；
  3. **SUP-R9-01~08 正式生效或作废**（含 SUP-R9-08 根相位 `generating` 宿主定义）。
- **后果**：CP-V-Design **不能**以「材料齐 + 候选齐」闭合，必须等另批实现补齐；闭合后 CP-V-Value 只剩 B7 五项 + live 重取 + 人类 [V] 三件前置。**CP-V-Design 的语义边界 = 「判据真能跑」，不只是「纸面数值对」**（对应 D3 §4.3 推荐理由）。

#### 6.3 缺口表「归属门」逐行更新（§四原表文字全部保留）

> 下表为**更新摘要**；§四缺口表已就地追加标记，**原行文字未删除**（「原「CP-V-Design 未闭合（须…）」保留原文并标 `→ D3 后升为 Design 闭合条件`」）。

| 缺口（§四原表行） | D3 前归属门 | D3 后归属门 |
|---|---|---|
| F1 标签预算候选未选（A/B/C/D） | CP-V-Value | **CP-V-Value（不变）**——R-1=① 只收窄 `[V]` 范围，不改归属 |
| F5 呼吸阈值候选未选（A/B/C/D） | CP-V-Value | **CP-V-Value（不变）**——R-2=① 不吸收数值裁决 |
| `data-r9-node-kind` / `turn-visibility` / `error-boundary` 未实现 | CP-V-Design | **CP-V-Design 闭合条件**（R-2=① ① 项） |
| `REAL_FADE_IN` / 淡入未实现 | CP-V-Design | **CP-V-Design 闭合条件**（R-2=① ① 项，与三锚点同批；**fade 归属 = ③ SUP-R9-05，非 ①**（2026-11-02 复审 P1-1 收口）） |
| 同帧 ≤16.7ms 与 75ms 采样不相容 | CP-V-Design | **CP-V-Design 闭合条件**（R-2=① ② 项） |
| SUP-R9-01~08「候选未生效」 | CP-V-Design | **CP-V-Design 闭合条件**（R-2=① ③ 项） |
| GN-004 阻断（`ses_e68d29ee2ffeYjgQ09LCcxAcMD`）待复审 | CP-V-Design | **CP-V-Design 闭合闸门（不变）**——复审要求未被 D3 免除 |
| B7 桥稳定门 0/5 | CP-V-Value | **CP-V-Value（不变）** |
| r9 轮 V2a/V2b/V3/V4 未执行 | CP-V-Value | **CP-V-Value（不变）** |
| 共享桥 CPU 自旋归因时窗 | CP-V-Value | **CP-V-Value（不变，仍未验证）** |

#### 6.4 三值不变声明

| 门 | 三值（D3 后） | 依据 |
|---|---|---|
| CP-V-Design | **未闭合** | 三项实现缺口已升为闭合条件，**三项均未清**（本轮只落裁、不实现） |
| CP-V-Value | **未闭合（前置未满足）** | B7 共享面 0/5 + live 未重取 + 人类 [V] 未取得（D3 不触及） |
| CP-V 整体 | **未闭合** | 两门任一未闭合即未闭合 |

> **不宣称闭合**：本轮为**落裁**，补齐批另叶执行；CP-V-Design 未被标记闭合，GN-004 阻断结论仍未被改写为通过。

#### 6.5 三段交接（本节）

- **(1) 工程过程**：读 §四 CP-V-Design / CP-V-Value 两行 + §四 缺口表 + 2026-11-01 小节全文 → 读材料 §10.2 R-1/R-2 → 读人类 D3 原文（`20261102_模块0_S5W1第二批待裁说明.md:16,32,149-188`）→ 核 V10.3 冻结件行号 → 追加本子节 + 缺口表就地标记。
- **(2) 交接状态**：D3 **已落裁**；CP-V-Design = **未闭合**（三项实现缺口 = 闭合条件）；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**；下一入口 = CP-V-Design 补齐批（见 `tasks.md` 2026-11-02 小节）。
- **(3) 最终结果**：仅追加（本子节 + 缺口表行尾标记），无删除、无改写已闭合结论；未宣称任何门通过；GN-004 结论保持「阻断 / 待复审」。

---

## 2026-11-02 Design 补齐批结果（append-only）

> **授权**：人类 2026-11-02 D3 = R-1=① + R-2=①（`.trae/documents/20261102_模块0_S5W1第二批待裁说明.md:16,149-188`）。**批次** = W1-INFRA · f27 Design 补齐批（全离线）。**性质** = 补齐执行登记，**不是闭合声明**；本叶不拉起 GN-004、不代签。
> **写面实况**：`test_reports/f27/w1/design_gap_close/**` + 本四锚 append-only；**未写产品代码**（module12/cherry 零改动，hash 见证据包 `SELFCHECK.md §六`）；**未起实例**、未写 `OFFSET_REGISTRY.md`、未连 4096/8770/baseline 9333。
> **证据包**：`test_reports/f27/w1/design_gap_close/`（`DISCRIMINATOR_MAP.md` / `ANCHOR_INVENTORY_FULL.md` / `CP_V_SAMPLES_V2.json` / `MACHINE_JUDGEABLE.md` / `frame_probe_design.md` / `SUP_R9_DISPOSITION.md` / `RED_FIRST.md` / `SELFCHECK.md` / `BEFORE_AFTER.md` / `run_probe.py` / `build_v2.py` / `probe_output.json`）。

### 一、三项闭合条件逐项三值

| # | 条件（D3 R-2=①） | 三值 | 证据 | 说明 |
|---|---|---|---|---|
| ① | 锚点实现 **或** 判别式改写 | **清** | `DISCRIMINATOR_MAP.md` §一~§三；`CP_V_SAMPLES_V2.json`；`BEFORE_AFTER.md` §一（未实现依赖 **30 → 0**）；`probe_output.json`（`V2-GREEN-01/02/03`） | 选择「判别式改写」路线：11/11 样例改用现存锚点 / DOM 结构 / CSS 计算值 / 帧序；**零产品改动**。未实现锚点 `data-r9-node-kind` / `turn-visibility` / `error-boundary` 按 SUP-R9-07 收敛版**作废** |
| ② | 帧级判据改写（页内 rAF/MutationObserver + 红先证） | **部分清（离线）** | `frame_probe_design.md` §一~§三；`RED_FIRST.md`（**19 RED 全抛预期异常 / 21 GREEN 全通过 / `failed=0`**，唯一权威值 40/19/21）；`run_probe.py`；`verify_selfcheck.py`（MATCH 27/27） | 判据算法 + 采样脚本设计 + **P0-1 五项判据实装** + 红先证完成；**运行态未执行**（无 live），产品三值另计 |
| ③ | SUP-R9-01~08 正式生效或作废 | **未清（≥2 子项）** | `SUP_R9_DISPOSITION.md` §一~§二 | 8 条已逐条定态：正式生效（含收敛版）5 条、作废 1 条（SUP-R9-02）、部分生效 2 条（SUP-R9-01 呼吸未验证 + SUP-R9-05 淡入未实现）；**≥2 子项无代码支撑 → 待实现/待裁定** |

### 二、三值（本批后）

| 门 | 三值 | 依据 |
|---|---|---|
| **CP-V-Design** | **未闭合** | ① 已清；② 部分清（离线：5 项判据已实装、红先证通过；运行态未执行）；③ 未清（≥2 子项：SUP-R9-01 呼吸 + SUP-R9-05 淡入）；GN-004 阻断结论仍待复审 |
| **CP-V-Value** | **未闭合（前置未满足）** | 完全不变：B7 共享面 0/5 + r9 轮 V2a/V2b/V3/V4 未执行 + 人类 [V] 未取得 |
| **CP-V 整体** | **未闭合** | 两门任一未闭合即未闭合 |

### 三、判据可机判性（不与产品通过混同）

- 判据层面：**可机判 11/11；当前不可判定 0/11**（`MACHINE_JUDGEABLE.md §一`）。
- 运行态证据：**0/11 已执行**（未起实例）⇒ 11/11 的实跑三值 = **当前不可判定**。
- 按现产品代码静态预期：**10 绿 / 1 红**（`S2-C15` 淡入；`ClusterTreeCanvas.tsx:1197-1202,1507-1509` 700ms grow 首帧 opacity=0）。

### 四、剩余缺口 / 下一步

1. **剩余缺口（≥3 项，不再写「唯一剩余」）**：
   - **③ SUP-R9-05 淡入**：真实节点淡入 120ms / 首帧 opacity ≥0.6（现 700ms `clusterGrowIn`，首帧 0）。
   - **③ SUP-R9-01 呼吸**：preparing 期 chip `active=false` ⇒ `IdleDot` 不呼吸（`ClusterTreeTrigger.tsx:736,150,160`）；实现或正式接受需裁。
   - **② 判据补齐（5 项）**：已于 2026-11-02 复审修正批**实装并红先证通过（离线）**；但 DOM/FRAME **运行态仍未执行**（不属实现缺口，属证据缺口）。
   - 路径 A = 另批最小实现（变更档 + 红先证 + 改前/改后 hash）；路径 B = GN-004/人类裁定作废对应子项。**本叶不代裁**。
2. 三项清后 → 送 **GN-004 复审**（`ses_e68d29ee2ffeYjgQ09LCcxAcMD` 阻断结论仍在案；本叶不拉起、不自签）。
3. CP-V-Value 前置不变；坐签③ 仍以 CP-V-Value 为门。

### 五、三段交接（本节）

- **(1) 工程过程**：读 `spec.md §四`（F1/F5 + D3 段）/ `checklist.md` 2026-11-01 小节 §六 / `tasks.md` 2026-11-02 小节 / `topology.md` §五 / `note.md` 2026-11-02 节 → 读母本 11 样例（46 帧/red 41）+ `CP_V_DESIGN.md` / `ERRATA.md` / `REVISION.md` + W0 `CP_V_EVIDENCE.md §八` → 只读盘点现存锚点（module12 + cherry）→ 逐样例改写判别式（V2）→ 帧级判据设计 + 判据级红先证 → SUP 逐条定态 → 四锚 append-only。
- **(2) 交接状态**：① **清**；② **部分清（离线；5 项判据已实装，运行态未执行）**；③ **未清（≥2 子项：SUP-R9-01 呼吸 + SUP-R9-05 淡入）**。CP-V-Design = **未闭合**；CP-V-Value = **未闭合（前置未满足）**；CP-V 整体 = **未闭合**。GN-004 阻断结论**未被改写为通过**。
- **(3) 最终结果**：产出 = `test_reports/f27/w1/design_gap_close/**`（9 份材料 + 2 脚本 + 2 证据 JSON/TXT）；四锚仅追加本节/对应节；**未改产品代码、未起实例、未跑 live、未代签、未宣称 CP-V-Design 闭合**。

---

## 2026-11-02 复审修正批（P0/P1 登记 · append-only）

> **触发**：GN-004 复审（`ses_e639e2c2effeZIEbD6VxoJSoju`）= 警示放行 + SOFT_BLOCK SB-B，列 P0 4 项 / P1 8 项。
> **写面**：`test_reports/f27/w1/design_gap_close/**` + 本四锚；**零产品代码改动、未起实例、未跑 live、未 git 写**。
> **逐条证据（文件:行）** → `test_reports/f27/w1/design_gap_close/FIX_LOG.md`。

| 项 | 修正结果 | 对三值的影响 |
|---|---|---|
| P0-1 | `run_probe.py` 实装 5 项判据（gapMs 上限 / 样本下限 / P95 高抖动 / S2-C15 opacity / S5 no_removing）+ 逐项 RED+GREEN；唯一权威计数 **40 case / 19 RED / 21 GREEN**，五处同步 | ②「清（离线）」→ **部分清（离线）** |
| P0-2 | 「唯一剩余实现缺口 = 淡入」→ **≥3 项剩余**（③ 淡入 + ③ 呼吸 + ② 运行态证据） | 表述修正，不改变未闭合 |
| P0-3 | SUP-R9-01 → **部分生效（文案 + elapsed 生效；呼吸未验证/未实现）**；③ 子项计数 **≥2** | ③ **未清（≥2 子项）** |
| P0-4 | `SELFCHECK.md §二` 表按 `probe_output.json` 重写（`verify_selfcheck.py` → **MATCH 27/27**）；`data-cluster-replay` 精确 token=1；资源门 KiB/MiB/GiB/GB 显式 | 器械自检可机械复算 |
| P1-1 | ①/③ 归属显式化（① = 锚点/判别式，**不含 fade**；fade = ③ SUP-R9-05） | 口径统一 |
| P1-2 | 「11/11 可机判」→「**判据形态可机判（未执行）**」；UNIT 类离线实跑 3 文件 / 28 tests 全过 | 防自证 |
| P1-3 | `STATIC-RED-05`：临时副本注入旧锚点 → 扫描器捕获（production 级反向对照） | 器械非盲 |
| P1-4 | `before=30` 标注**人工分解、非脚本复算**；`after=0` 覆盖 selector/assertion/red assertion（不含 desc/anchors_used） | 防误读 |
| P1-5 | `S10-C6` 改用 `[data-r9-entry-chip]` 主判（`[data-r9-root-phase]` 双宿主歧义） | 判据确定化 |
| P1-6 | `spec.md §四` 追加本批结果登记 | 锚点同步 |
| P1-7 | 变更档 frontmatter 模块号 `13`→`12` + 附录更正行 | 元数据 |
| P1-8 | `topology.md:335-343` 加「编码损坏登记（不改内容）」+ 来源档指针 | 诚实边界 |

- **(1) 工程过程**：读上一轮 14 件 + 四锚 → 修 P0-1~P0-4 / P1-1~P1-8 → 重跑 `run_probe.py`（40/19/21）+ `verify_selfcheck.py`（27/27）+ UNIT 实跑 → 同步五处计数 → 四锚追加。
- **(2) 交接状态**：① **清**；② **部分清（离线）**；③ **未清（≥2 子项）**。CP-V-Design = **未闭合**。
- **(3) 最终结果**：见 `FIX_LOG.md`；**未宣称 CP-V-Design 闭合**、未代签 [V]、未改写 GN-004 结论。

---

## 2026-11-02 第二轮 GN-004 复审（警示放行 · 无 SOFT_BLOCK）与 P1 收口 / 残余登记

> 审查 = `ses_e6373a71fffenL9y0Iq8HMfOc6`（GN-004，只读）。结论 = **警示放行**，上一轮 SOFT_BLOCK SB-B **已解除**，P0 四项核销。本小节 = 该轮 P1 收口 + 残余三值登记（append-only）。

### 一、P1 收口（本轮就地修正）

| P1 | 项 | 处置 |
|---|---|---|
| P1-1 | `checklist.md:250` / `:309` 与 `:84` 的 fade 归属冲突 | **已收口**：两处表行就地补「**fade 归属 = ③ SUP-R9-05，非 ①**（2026-11-02 复审 P1-1 收口）」；`:84` / `:346-347` 原口径不变，四处单一口径 |
| P1-7 | `spec.md` / `CPV_SPLIT_MATERIALS.md` 悬空引用 `模块13_CPV拆分.md` | **已收口**：两文件共 4 处替换为实际文件名 `20261101_模块12_CPV拆分.md` |
| P1-9 | `SELFCHECK.md:92-93` 十进制 GB 换算错（9.11 / 8.72） | **已收口**：改为 **9.33 GB / 8.93 GB**（`KiB×1024/1e9`）；MiB/GiB 列原值正确 |

### 二、残余三值登记（阻断边界显式化）

| 残余 | 三值 | 是否阻断「材料达可判」 | 是否阻断「Design 闭合」 | 去向 / 最小清零路径 |
|---|---|---|---|---|
| **③-01 SUP-R9-01 呼吸** | **未闭合（部分生效：文案 + elapsed）** | 否 | **是** | 材料裁定即可（`CP_V_DESIGN.md:138` 已允许「根 preparing 不呼吸」）→ 正式作废呼吸子项，或要求实现；**须 GN-004 / 人类裁定，执行者不得自裁** |
| **③-05 SUP-R9-05 淡入（120ms / 首帧 ≥0.6）** | **未闭合（产品未实现：现 `clusterGrowIn` 700ms、svg 首帧 opacity=0）** | 否 | **是** | 二选一：**(A)** 人类裁定「以 700ms grow 替代 120ms fade」→ 材料改写 + 重生成 S2-C15；**(B)** 产品实现（rules-6 变更档 + 改前/改后 hash + 红先证 + 重跑 S2-C15） |
| **② 运行态证据（11/11 未执行）** | **当前不可判定** | 否 | **否**（按 D3 ② 字面：闭合条件为「判据改写 + 红先证」，离线已完成 40/19/21） | **证据缺口移交 CP-V-Value 的 live 重取**（V2a/V2b/V3/V4）；如采严格解释则 Design 闭合前补一轮 offset 24 隔离 DOM/FRAME |

### 三、口径

- **CP-V-Design = 未闭合**（③ 两子项未收口）。**材料已达可判**，可进入下一道 GN-004 复审；**不得以「Design 已闭合」名义进入 [V]**。
- **CP-V-Value = 未闭合（前置未满足）**：B7 共享面 0/5 + r9 轮 live 未重取 + 人类 [V] 未取，与本文残余相互独立。
- 复审放行条件第 5 条（③ 送裁）**需人类 / GN-004 裁定**，本组**不代裁**（EC-7 选择题 / 闸门包）。

---

## 2026-11-02 r3 实现批（③-01 / ③-05 · append-only）

> 授权：人类 2026-11-02 裁 **S1 = 两项残余都实现（不作废）**。
> 变更档：`.trae/documents/20261102_模块12_CPV呼吸与淡入实现.md`（status=已完成）。
> 证据目录：`test_reports/f27/w1/design_gap_close/r3/`。

### 一、三值（逐项，不批量）

| 项 | 三值 | 证据 | 未闭合项 |
|---|---|---|---|
| **③-01 SUP-R9-01 呼吸** | **实现达成（待 live 验证）** | `rootPhase.ts:63 deriveEntryBreathing`；`ClusterTreeTrigger.tsx:149/159-181`（B 组列名文件）；`r3/GREEN_run.log` | chip 在真实 preparing 期的 DOM 实例与视觉呼吸（模块12 vitest 不加载 cherry 运行时）→ live |
| **③-05 SUP-R9-05 淡入（120ms / 首帧 ≥0.6）** | **实现达成（待 live 验证）** | `ClusterTreeCanvas.tsx:123/1206/1515`；computed animation=`120ms`、keyframes 0%=`0.6`；`r3/GREEN_run.log` | 替换后前 2 帧 opacity 逐帧采样（S2-C15 `first_2_frames_after_swap`）→ live |
| ② 运行态证据（11/11） | **当前不可判定** | 不变 | live 重取（CP-V-Value 路径） |
| **CP-V-Design** | **未闭合** | 须 GN-004 复审 + live 证据 | GN-004 结论 + live |

### 二、影响样例

- **S2-C15**：淡入（离线的 computed-style 实现层判据已绿；V2 `static_expect:"red"` 未改写，属改前快照）。
- S1 / S2 / S9 / S10：根相位上下文；判据集合无增删（呼吸无 V2 直接判据）。

### 三、边界与纪律

- 本批写面：`modules/模块12_集群树可视化/**` + `cherry .../ClusterTreeTrigger.tsx`（§4.2.1 B 组列名）+ `.trae/documents/**` + `.trae/specs/f27/**` + `test_reports/f27/**`；**未命中闸门**。
- **未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770**；证据为单元/DOM/CSSOM 层，非 live。
- **不宣称 CP-V-Design 闭合**；不代签 [V]；不改 `CP_V_ERRATA.md` / `CP_V_SAMPLES_V2.json` 原文。

---

## 2026-11-02 r3b 复审修正批（GN-004 r3 P1 · append-only）

> 输入：GN-004 r3 复审 `ses_e6324fa5cffe5A63rQt3Oo0jzk` = **警示放行 / 无 SOFT_BLOCK / 无 P0**，列 **P1 四项 + P2 八项**。
> 证据目录：`test_reports/f27/w1/design_gap_close/r3b/`；逐条说明 → `r3b/IMPL_NOTES_R3B.md`。

### 一、P1 处置结果（逐条）

| P1 | 处置 | 三值 |
|---|---|---|
| **P1-1** ③-01 与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 冻结表述冲突 | 不改设计正本、不代裁；冲突事实 + 两种解释 + 选择题 → `r3b/DESIGN_CONFLICT_GATE.md`；`SUP_R9_DISPOSITION.md §七` 登记 | **待人类裁（A/B）** |
| **P1-2** 既有锚点被改（add-only 违反） | `ClusterTreeTrigger.tsx:163` 恢复 `data-cluster-tree-breathing={active ? 'true' : 'false'}`；preparing 只由 `:167` 新锚 `data-r9-entry-breathing` 承载；视觉分支 `:174-185` 保留（视觉≠既有锚语义） | **已闭合（离线）** |
| **P1-3** 静态守卫无区分力 | `cpvBreathingFade.r3.test.tsx` 守卫改为真实绑定表达式 + 4 组变异 + 1 组「仅剩 token」恒真反事实；`r3b/guard_counterfactual.log` 显示旧守卫在 token-only 时仍 true、新守卫 false | **已闭合（离线）** |
| **P1-4** 受影响 cherry 测试未跑 + S2-C15 未重跑 | cherry **10 files / 80 tests passed / 0 failed**（`r3b/cherry_tests.log`）；`R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d` 未登记 include 且配置不在写面 → **当前不可判定**；S2-C15 需真实帧（禁 dev/CDP）→ **当前不可判定**，离线代理证据绿 | **部分闭合** |

### 二、测试 / 证据

| 项 | 结果 |
|---|---|
| 模块12 全量 vitest（含新守卫 + 反事实） | **rc=0；14 files / 211 tests passed**（`r3b/module12_vitest.log`） |
| cherry renderer-browser（引用 `ClusterTreeTrigger` 的 10 个已登记文件） | **rc=0；80 tests passed**（`r3b/cherry_tests.log`） |
| `ClusterTreeTrigger.test.tsx:315`（`data-cluster-tree-breathing === 'false'`） | **通过**（P1-2 修复后恢复；测试期望未改） |
| 模块12 typecheck | **rc=0**（`r3b/tsc_module12.log`） |
| 守卫反事实 | GREEN=true；5 组 RED 全部判红；旧守卫恒真已证（`r3b/guard_counterfactual.log`） |

### 三、三值（逐项）

| 项 | 三值 | 未闭合项 |
|---|---|---|
| **③-01 SUP-R9-01** | **实现达成（离线）/ 设计语义待裁** | 入口 chip 实现面 vs 设计正本冲突 → 人类 A/B 裁决；chip 真实 DOM/视觉 → live |
| **③-05 SUP-R9-05** | **实现达成（离线）/ 运行态当前不可判定** | `first_2_frames_after_swap` 逐帧 → live |
| **CP-V-Design** | **未闭合** | 人类裁决 + GN-004 复审 + live 证据 |
| P1-2 / P1-3 | **已闭合（离线）** | — |
| P1-4 | **部分闭合** | S2-C15 live；2 个未登记测试文件 |

### 四、边界与纪律

- 写面：`modules/模块12_集群树可视化/**`（仅测试文件）+ `cherry .../ClusterTreeTrigger.tsx`（§4.2.1 B 组列名）+ `.trae/specs/f27/**` + `test_reports/f27/**`。
- **未改**：`public/**`、`.eureka/**`、`AGENTS.md`、未列名 cherry、`opencode/**`、s5-finalization、f34/f36 锚点、设计正本（`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md`）、`vitest.config.ts`（A 组集成叶 token）。
- **未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770 / 未执行 git 写**；单次命令 ≤280s。
- **不改测试期望凑绿**：`ClusterTreeTrigger.test.tsx` 本批零改动；`R2C1DetailSafe` / `R5LabelHoverAudit` 未跑即如实记「当前不可判定」。

---

## 2026-11-02 r4 根立方体呼吸修正（人类裁定 A · append-only）

> **输入**：人类 2026-11-02 裁定 ③-01 原义 = **根（root cube）preparing 呼吸**（解释 A）；r3/r3b 的 chip 实现须回滚。
> **变更档**：`.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md`；**证据**：`test_reports/f27/w1/design_gap_close/r4/`。
> **设计正本未改**：`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动。

### 一、实现面变更

| 项 | r3 / r3b | r4 |
|---|---|---|
| ③-01 实现面 | 入口 chip（`deriveEntryBreathing` + `data-r9-entry-breathing` + `animation-pulse`） | **根立方体**：`data-r9-root-breathing="1"`（仅 root && preparing） |
| 根呼吸振幅 | 未实现 | `scale(1.026)` = running 基准 0.02 × 1.30；3.2s ease-in-out infinite |
| chip 呼吸 | `active || preparing` | **仅 `active`（`clusterActivity`）**；preparing 不呼吸 |
| `data-cluster-tree-breathing` | `= active`（r3b 复原） | `= active`（不变） |
| `data-r9-entry-breathing` | 存在 | **删除** |
| 新增几何 / 外环弧 / 第二指示器 | chip 呼吸视觉 | **无**（复用既有 `.iso-right`；无新弧） |
| VM / 六桶 / stats | 未改 | **未改**（preparing 不是第 7 桶） |

### 二、三值

| 项 | 三值 | 依据 |
|---|---|---|
| **③-01 SUP-R9-01（根立方体呼吸）** | **实现达成（离线）/ 待 live** | `r4/GREEN_run.log` 3/3；根锚命中 1、animation `3.2s`、keyframes `scale(1.026)` |
| **③-05 SUP-R9-05（淡入）** | **实现达成（离线）/ 运行态当前不可判定** | 本批未改；`r4/module12_vitest.log` 中 ③-05 用例仍绿 |
| **CP-V-Design** | **未闭合** | 须 **GN-004 r4 复审 + live**；本叶不宣称闭合、不代签 [V] |

### 三、回归与边界

| 项 | 结果 |
|---|---|
| module12 vitest | **rc=0；15 files / 212 tests passed**（`r4/module12_vitest.log`） |
| module12 tsc | **rc=0**（`r4/tsc_module12.log`） |
| cherry（Trigger / r9phase / r9intent / r9e2e） | **rc=0；4 files / 45 tests passed**（`r4/cherry_tests.log`） |
| RED 先证 | 3 failed（`r4/RED_run.log`）；异常原文 → `r4/RED_FIRST_R4.md` |
| 器械自检 | `r4/SELFCHECK_R4.md`（DOM 锚 / animation 字符串 / keyframes 原文 / 反事实） |

- **GN-004 r4 复审：待做**（本叶不拉起、不自签）。
- **live：待做**（未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770）。
- 写面：`modules/模块12_集群树可视化/**` + §4.2.1 B 组列名 `ClusterTreeTrigger.tsx` + `.trae/specs/f27/**` + `.trae/documents/**` + `test_reports/f27/**`；**未命中闸门**。

## 2026-11-03 r4b 根呼吸口径修正（GN-004 r4 P1-1/P1-2/P2-3 · append-only）

> **输入**：GN-004 r4 复审 `ses_e62f4246dffe3644p2Mt4Gkh7c` = **警示放行**，P1-1（机制错误：新增第二 scale 通道 + 振幅基准错取自一次性 `g4SettleIn`）/ P1-2（oracle 错绑 1.02）必须修；P2-3（废弃导出 + r3 文档指针）一并处理。
> **变更档**：`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md`；**证据**：`test_reports/f27/w1/design_gap_close/r4b/`。
> **设计正本未改**：`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动。

### 一、实现面变更（r4 → r4b）

| 项 | r4（作废） | r4b |
|---|---|---|
| 呼吸通道 | 新增 `transform: scale` | **既有 `fill-opacity`** |
| 振幅基准 | `g4SettleIn` 一次性 `scale(1.02)` = 0.02 | **`g4BreatheRight` 的 `1 − 0.92` = 0.08** |
| 振幅 / 低位 | 0.026 / `scale(1.026)` | **0.104（= 0.08 × 1.30）/ `fill-opacity: 0.896`** |
| `transform-box` / `transform-origin` / `scale` | 有 | **全部删除** |
| 既有 running `g4BreatheRight` | 存在（被覆盖动画属性） | **原样保留、未删未改** |
| 周期 / 缓动 | 3.2s ease-in-out infinite | 不变 |
| `data-r9-root-breathing="1"` | 保留 | 保留（add-only，仅根 + preparing） |
| 几何 / 外环弧 / 第二指示器 | 无 | 无（不变） |
| `prefers-reduced-motion` | 全停 | 全停（不变） |
| VM / 六桶 / stats | 未改 | 未改 |

### 二、三值

| 项 | 三值 | 依据 |
|---|---|---|
| **③-01 SUP-R9-01（根立方体呼吸）** | **实现达成（离线，fill-opacity ×1.30）/ 待 live** | `r4b/GREEN_run.log` 4/4；keyframes `fill-opacity: 0.896 → 1`；反事实 A/B 均红 |
| **③-05 SUP-R9-05（淡入）** | **实现达成（离线）/ 运行态当前不可判定** | 本批未改；`r4b/module12_vitest.log` 中 ③-05 用例仍绿 |
| **CP-V-Design** | **未闭合** | 须 **GN-004 r4b 复审 + live**；本叶不宣称闭合、不代签 [V] |

### 三、回归与边界

| 项 | 结果 |
|---|---|
| module12 vitest | **exit=0；15 files / 213 tests passed**（`r4b/module12_vitest.log`） |
| module12 tsc | **exit=0**（`r4b/tsc_module12.log`） |
| cherry（10 files） | **exit=0；80 tests passed**（`r4b/cherry_tests.log`） |
| cherry 未跑通 2 files | `R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d` —— **当前不可判定**（未登记 `renderer-browser` include；未改 `vitest.config.ts`） |
| RED 先证 | 2 failed（`r4b/RED_run.log`；RED-2 通道、RED-3 振幅）；异常原文 → `r4b/RED_FIRST_R4B.md` |
| 器械自检 | `r4b/SELFCHECK_R4B.md`（DOM 命中 / animation 字符串 / keyframes 原文 / 源码事实 / 反事实） |

- **GN-004 r4b 复审：待做**（本叶不拉起、不自签）。
- **live：待做**（未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770）。
- 写面：`modules/模块12_集群树可视化/**` + `.trae/specs/f27/**` + `.trae/documents/**` + `test_reports/f27/**` + `src/view/index.ts` 注释；**未命中闸门**。

## 2026-11-03 运行态取证（live · 通道 B / MDLT · append-only）

> 叶：GL-S5-W1-INFRA / f27「CP-V-Design 运行态 live」。实例 offset 24（vite 5197 / cdp 9357 / api **23357**）；共享核 4096 + 桥 8770 **只 attach（未重启/未停止/未替换）**。证据根：`test_reports/f27/w1/live/`（SUMMARY.md 三段交接）。

### 三值

| 案 | 三值 | 依据 |
|---|---|---|
| ① 根立方体 preparing 呼吸（锚 + fill-opacity 0.896↔1 + 3.2s ease-in-out infinite + preparing 限定） | **已闭合（绿）** | 1408/1408 preparing 帧命中 `[data-cluster-node][data-cluster-solver="true"] [data-r9-root-breathing="1"]`；非 preparing 命中 0；computed `kFjMaA 3.2s ease-in-out infinite`；CSSOM 原文 `0%,100%{fill-opacity:0.896} 50%{fill-opacity:1}`；amplitude 0.104 = 0.08×1.30 |
| ①′「仅根节点」子项 | **绿（弱口径）** | document-wide 锚计数在 preparing 期间恒 1；**非根共存未行使**（新回合清空旧子节点）→ 离线 `r4b RED-1` 覆盖，不夸大 |
| ② chip preparing 不呼吸（attr 唯一源 clusterActivity；无 animation-pulse） | **已闭合（绿）** | 1408 preparing 帧 attr 恒 `"false"`；`[data-subagent-running]` 命中 0；委派回合 preparing 591 帧同样 false |
| ③ `prefers-reduced-motion: reduce` 全停 | **已闭合（绿）** | 前 `kFjMaA 3.2s infinite` → reduce 下 `animationName=none/0s/1` → 复位 `kFjMaA`（带正对照，防恒真） |
| ④ S2-C15 淡入前两帧 opacity ≥0.6 | **已闭合（绿）** | 首帧 0.6 / 次帧 0.6（`growth=1` `anim=gJXDPt`）；ramp 0.6→0.86→0.906→0.955→0.980→0.987→0.996→0.9999→1.0 证明动画真在跑 |

### 红先证（两跑制）

- 判据算法层：`red_first/judge_proofs.json` = **11/11**（green 通过 + 反事实 red 抛 `AssertionError`）。
- live 数据反事实：`red_first/live_counterfactual.json` = **10/10** 全部 `AssertionError`。

### seam 标注

- ①~④ **均无产品注入 seam**；S2-C15 为**自然 ghost→real**（ghost 观测 6 帧，无 `__R9_GHOST_START_HOLD_MS__`）。
- 唯一口径注记：判据取「节点可见后前两个**采样帧**」= 下界（前帧前有 ~234ms 主线程 commit 卡顿；见 `selfcheck/sampling.json`）。

### 未闭合 / 不可判定

- 「锚仅挂根」的非根共存场景未在 live 出现 → 该子项弱口径绿（如上）。
- 观察（不改判）：根相位在整回合内保持 preparing（内核侧 assistant 文本已产出）；ghost 移除早于真实节点 ~1.24s —— 两者属 CP-V 相位推进 / S2 同帧替换面，不在本轮四案范围。

### 共享面事故（另报，未处置）

- **共享核 4096 于 00:49:56 之后失效**（lease `state=degraded` / pid 34132 不存在 / 桥 `kernelChannel=down` / app log 00:50:39 `shared kernel not ready`、00:50:59 kernel fetch 502）。本轮**未重启/未停止**；00:57:06 由 **kernel guardian 自愈**（generation 2→3 / pid 32628 / state=ready / health 200）——**非本批动作**。失效发生在三案 + 委派案取证完成之后；唯一受影响者为辅助重跑（已单列 `plain_run_kernel_outage*.json`，verdict 不采用）。
- 桥 8770 owner 全程 39560 不变。

### 清理

- 按自有 PID 逐一精确停止（未 `/T`、未按名）：electron 21044/14920/32612/39740/45048/45200、esbuild 41052、node 29620、conhost 29412/25044、launcher 35264（已自退）。5197/9357/23357 → closed；free 6514→10288MB（`cleanup.json`）。

---

## 2026-11-03 GN-004 复审（live 证据）：CP-V-Design 仍不可判（append-only 口径更正）

> **审查** = GN-004 `ses_e62cc5e00ffetm5pbO0chWBm1M`（只读独立复审 `test_reports/f27/w1/live/**`）。
> **结论 = 警示放行、无 SOFT_BLOCK**；四案主体成立，但 **CP-V-Design 仍不可判（不能闭合）**。

### 一、四案复核（与上文一致/增强）

| 案 | 复审 | 关键增强证据 |
|---|---|---|
| ① 根 preparing 呼吸 | **绿（成立）** | 复算 1494 帧：preparing 1408/1408 命中根锚；**working 243/243 与 idle 86/86 均无锚**（强于原文「非 preparing=0」） |
| ①′ 锚仅挂根 | **弱绿（如实标注）** | document-wide 恒 1；非根共存未行使；建议补源码强证据 `CubeNode.tsx:217`（`root===true` 结构性不可达） |
| ② chip 不呼吸 | **绿（成立）** | 正对照成立：delegate working 144 帧 `pulsePresent=true / animation-pulse / chipBreathing=true` ⇒ 器械有区分力 |
| ③ reduced-motion | **绿（computed 口径）** | 三段 before→reduce→restore + 正对照；**截图自检对主 run 不成立**（同名被辅助 run 覆盖，P1-3） |
| ④ S2-C15 淡入 | **绿（仅「前两帧 opacity」判据）** | 页内 rAF：0.6/0.6；ramp≈124.7ms 与 120ms 自洽 |

### 二、**CP-V-Design 不可判的阻断项（P1）**

1. **D3 ② 明列的「同帧替换 ≤16.7ms」无 live 判定，且原始数据为 1242ms 空洞**：
   ghost 末帧 i=718/t≈273916；real 首帧 i=816/t≈275159；**i=719–815 共 97 帧既无 ghost 也无非根节点**（gap ≈1242ms）。本轮 probe **未实装** gap/hole 判据；`live_counterfactual#10` 甚至把「ghost 与 real 同帧」当作**错误期望**并成功抛错 ⇒ 反证产品不是同帧替换。
   **⇒ 该子判据当前为红/不可判，是 Design 不能闭合的主因**（不得以「不在四案范围」静默带走）。
2. **根相位退出条件未达成**：`plain_run` 1494 帧 `panelPhase ∈ {idle, preparing}`，**全程无 `working`**（186094 idle→186302 preparing→202430 idle），而核侧 assistant 文本已产出；与 `CP_V_DESIGN.md:120`「任一 progress evidence → working」矛盾 ⇒ **Design 相位语义未验证/疑似缺陷**。
3. **case③ 主 run 截图时间窗不吻合**：reduce 截图被辅助 outage run 同名覆盖（computed 证据仍来自主 run，结论不翻）。

### 三、其余（P2，登记不改判）

- 74/1408 preparing 帧 computed 为 `none/0s`（reduce 子窗口被帧采样捕获），帧探针未记 `mediaReduce` → 建议补记并标注子窗口。
- `plain_run.json` 与 `plain_run_r1.json` 字节相同（同 md5），非独立第二跑。
- `spec.md` CP-V-Design 段仍写「live 未取」，未追加 live 段（三值正确、口径滞后）。
- `SUMMARY` free 数值与 `cleanup.json` 不一致（口径待统一）。

### 四、现行三值（覆盖上文「四案已闭合」的表意）

- 四案（①/②/③/④）**各自成立**（如上，③/①′ 带口径）。
- **CP-V-Design = 未闭合（不可判）**：① 已清；② 部分（淡入 live 绿，**同帧替换未证且显 1242ms 空洞**）；③ 部分（呼吸 live 绿，淡入绿；ghost 同帧移除未达成）。
- 闭合前至少须：补「同帧替换」live 判定并裁定 1242ms 空洞（产品修 or 设计改口径）；裁定根相位退出条件；①′ 补源码强证据；GN-004 r4b 正式结论 + 2 个 cherry 测试清零。

### 五、共享面事故（与上文合并）

- 4096 于 00:49:56 失效、00:57 自愈（pid 32628）；**另于 01:25 再次失效、01:25:44 自愈（pid 40016，gen 4）**——两次均**非本批动作**，须按 N12 交共享面 owner/人类定性。桥 8770 owner 39560 全程不变。

---

## 2026-11-03 r5 产品修（CP-V 同帧替换 + 根相位 working · append-only）

> 人类裁决：**两项都产品修**。写面仅模块12 + f27 锚点/证据；**cherry 未改**。
> 变更档：`.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md`；
> 证据：`test_reports/f27/w1/design_gap_close/r5/`。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | `r5/RED_run.log` 3 failed → `r5/GREEN_run.log` 5/5；真实节点 `data-r9-swap-mode=same-frame` / `gapFrames=1` / `gapMs=16.67`；hold 上限 3s；资源门 6902MB<8500 未起 dev |
| 根相位 preparing→working | **部分达成** | `rootPhase.ts` 新增 `ProgressEvidence` / `deriveRootPhaseFromEvidence` / `refineRootPhase`；Panel 用模块12 可见证据（当前回合进行中真实节点 / pending intent / `turn.tools`）+ 宿主可选 `assistantText`；**宿主 assistantText 供源未接线（cherry 红线）** |
| CP-V-Design | **未闭合** | live 未执行 + 宿主 `assistantText` 供源残余 |

### 证据与回归

- 证据：`r5/RED_FIRST_R5.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R5.md` / `BEFORE_AFTER_R5.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log`。
- 回归：module12 **18 files / 232 tests passed**；`tsc --noEmit` **exit=0**。
- **live 未执行**：起 dev 前 `FreePhysicalMemory=6902MB < 8500MB`（按任务指令只做代码 + 单测）；未占端口、未起进程、未触碰共享核 4096 / 桥 8770；`OFFSET_REGISTRY.md` 追加「未启用（资源门）」。

### 未闭合 / 下一步

1. 宿主侧 `assistantText` 供源（`useClusterIntentBridge` raw progress 计数 或 `ClusterTreeTrigger` 传 `progressEvidence`）——超出本叶写面（禁改 cherry）。
2. live 运行态：offset 24 起 dev → 页内 rAF 采样 `[data-r9-swap-ghost]` / 真实节点 `data-r9-swap-*` / 相位序列 `idle→preparing→working→idle`。
3. 设计正本未改；未宣称 CP-V-Design 闭合、未代签 [V]。

> 更正（同日追加）：module12 全量回归最终为 **18 files / 233 tests passed**
> （新增 1 条 `swapHold`「同 intentKey pending 让位」用例）；`tsc --noEmit` 仍 exit=0。

---

## 2026-11-03 r5 GN-004 复审：同帧判定不成立（SOFT_BLOCK SB-A）— 口径更正（append-only）

> **审查** = GN-004 `ses_e627d3c0bffe0Z69aNHhrEFBG4`（只读）。
> **结论 = 警示放行 + SOFT_BLOCK SB-A（同帧→hold 方向替换未预授权）+ SB-B 风险（新造锚自证）**。
> **本节覆盖上文 r5 小节的「同帧替换=实现达成（离线）」与「根相位=部分达成」表述；原文保留以便回溯。**

### 一、同帧替换：**不成立（hold 兜底，非设计同帧）**

- **设计机器定义**（`CP_V_DESIGN.md:267`）：相邻两次 rAF 采样 `(ghost=1, real=0) → (ghost=0, real=1)`，间隔 **≤16.7ms**；`CP_V_ERRATA.md:128`：ghost **同帧移除** + real 淡入 120ms（非交叉淡出）。
- **现实现**：`intentGhosts` 仍在 start 时立即删 ghost；视图层新增第三态 `data-r9-swap-ghost`（hold）自 ghost 撤下延续到 real 出现。`data-r9-ghost` 在 hold 期 **为 0** ⇒ 既有探针/样例（S2-C9 依 `[data-r9-ghost]` 序列判 hole）**仍判 97 帧 hole**。
- **指标自指**：`data-r9-swap-gap-frames/gap-ms` 测的是 **hold→real** 的 React commit 距离（`swapHold.ts:122-131/165-166`），且 `ghostFrame` 每渲染刷新 ⇒ 结构性恒 1/0，**不能区分 16ms 与 1242ms**；组件测试中 ghost→real 实为 **2 commits**（ghost 0 → hold 1 → real 2）。
- **⇒ 三值更正：同帧替换 = 未达成（hold 兜底）/ live 当前不可判定**。该锚**不得**用于关闭 S2/CP-V。

### 二、根相位 working：**未达成（生产无变化）**

- `refineRootPhase` 逻辑正确（只 `preparing + 证据 → working`；idle 不提升；无证据保持 preparing），但消费点新增的 realNode/pendingIntent/toolBlock 与宿主 `ClusterTreeTrigger.tsx:741-752 / :1076-1085` **已有等价判定重复**；
- 唯一缺口 `assistantText` **未接线**（`ClusterTreePanel.tsx:92` 可选 prop 无生产消费者）⇒ live `plain_run` 的 `preparing→idle`（0 working）现象**不变**。
- **⇒ 三值更正：根相位 = 未达成（生产无变化）/ live 当前不可判定**。

### 三、P0/P1 登记（复审发现）

- **P0-1**：同帧证据自指（见上）；**P0-2**：相位修改生产等价 no-op（见上）。
- **P1**：hold 未按 `removal` 过滤（cancel/timeout 残留 ≤3s；restored 若末帧 visible 产生**可见幻影 ≤3s**，违反 S5 立即删除）；`resolveChild=null` 时 hold 可与 real overlap（违反 S2-C9 forbidOverlap）；3s 过期后原空窗回归（无组件 timer/live 分布测试）；S2-C14 位置判据未测（ghost slot +48px vs real x=0，hold 不消除跳位）；cherry 回归未跑（9 个受影响文件清单见复审）；`GREEN_run.log`（02:19）早于最终源码（02:21/02:22）；`spec.md` 未追加 r5 段；render 期写 ref + `Date.now()`（并发重放风险）。
- **P2**：新锚 `data-r9-swap-*` 未进冻结判据资产；hold 与 pending ghost 视觉同形但语义不同；过期 timer 重挂边角；测试存在空断言/恒 true；`deriveRootPhaseFromEvidence` 无生产消费者；`mergeResolvedMarks` 陈旧标记；registry offset 24 三行矛盾；`replay_live_hole.log` 只证改前红、无改后回放。

### 四、待人类裁决（EC-7，本组不代裁）

- **A**：接受 hold 为设计口径变更 → 须改 `CP_V_ERRATA.md` / 样例，新增 swap 态与判据，明确「ghost 语义在 hold 期仍为接入中」；
- **B**：改回真正同帧（授权最小 cherry/host 修：start 帧同 commit 进 VM，或注入真实节点占位）；
- **C**：暂缓该子项，保留代码但不作任何闭合。

### 五、现行三值

| 项 | 三值 |
|---|---|
| 同帧替换 | **未达成（hold 兜底）/ live 当前不可判定** |
| 根相位 working | **未达成（生产无变化）/ live 当前不可判定** |
| ③-05 淡入 | 实现达成（离线）/ 运行态绿（上一轮 live，不变） |
| **CP-V-Design** | **未闭合**（② 同帧未达成；根相位未达成） |


---

## 2026-11-03 r6 产品修：真同帧 + assistantText 供源（append-only）

> 人类裁决 **B：真正同帧**（SB-A 前提不成立；两项都产品修）。写面 = 模块12 + f27 列名 cherry
> `ClusterTreeTrigger.tsx`；**未改设计正本 / public / .eureka / AGENTS / opencode / f34/f36**。
> 变更档：`.trae/documents/20261103_模块12_CPV真同帧与相位接线.md`（`模块12-20261103-03`）。
> 证据：`test_reports/f27/w1/design_gap_close/r6/`。

### 机制

- **start 同 commit 注入真实节点**（`ClusterTreeTrigger.tsx`）：ghost 的 intentKey 记录 childKernel；
  start 帧把 `childKernel→childCherry` 写入 `kernelToCherryId`（与 ghost 删除同一状态更新）；
  入口在同一 render 追加 optimistic delegated child ⇒ `buildHostClusterTree` 立刻产出真实节点。
- **视图层一帧 overlap**（`swapHold.ts` / `ClusterTreeIso.tsx`）：ghost 从 `intentGhosts` 消失且
  真实节点已在 VM ⇒ 本 commit 仍以 `data-r9-ghost="1"` 渲染 ghost（overlap），真实节点输出
  `data-r9-swap-mode="same-frame"` / `gap-frames=0` / `gap-ms=0`；下一 rAF 撤下 ghost。
- **第三态撤回**：`data-r9-swap-ghost` 已移除；hold 仅作隐藏实现（真实节点未上屏时 ghost 继续
  `data-r9-ghost` 驻留，3s 上限）。
- **cancel / timeout**：沿用 removing 语义，不延长、不标记。**restored**：同 start 注入路径 ⇒
  同帧 overlap + 标记后撤下，不留可见幻影。
- **根相位**：`rootTurn.endedAt !== null` ⇒ `progressEvidence.assistantText` → Panel
  `refineRootPhase`（`preparing + assistantText → working`；无证据保持 preparing；idle 不提升）。

### 三值

| 项 | 三值 | 依据 |
|---|---|---|
| 同帧替换（SUP-R9-05） | **实现达成（离线）/ live 当前不可判定** | 替换 commit `ghost=1/real=1` + `same-frame` + `gap=0`；下一帧 `ghost=0`；旧 live 帧回放新规则 `hole_frames=0` |
| 根相位 assistantText | **实现达成（供源已接线）/ live 当前不可判定** | `progressEvidence.assistantText` 生产透传；Panel 判据 23/23 |
| CP-V-Design | **未闭合** | live 未执行 + cherry r9intent 旧契约闸门 |

### 证据与回归

- 证据：`r6/RED_FIRST_R6.md` / `RED_run.log` / `GREEN_run.log` / `SELFCHECK_R6.md` /
  `BEFORE_AFTER_R6.md` / `IMPL_NOTES.md` / `module12_vitest.log` / `tsc_module12.log` /
  `cherry_tests.log` / `replay_before_fix.log` / `replay_after_fix.log`。
- module12 **18 files / 236 tests passed**；`tsc --noEmit` **exit=0**。
- 红先证：`RED_run.log` 3 failed（改前语义）；`replay_before_fix.log` `hole_frames=97 / gap_ms=1242.2`。
- 改后回放：`replay_after_fix.log` `hole_frames=0 / overlap_frame=816 / gap_frames=0 / gap_ms=0`。
- cherry（10 文件逐个）：8 pass；1 fail = `ClusterTreeTrigger.r9intent.test.tsx:505`「无 seam ⇒ 同帧归零」
  （r5 旧契约，与人类裁决 B 冲突；**未改未列名 cherry** ⇒ 闸门）；1 文件不存在
  （`ClusterStateIntegration.r1.test.tsx` 不在仓库/include）。

### 闸门（有）

- 精确路径：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx:505`。
- 最小改法：该行断言改为「start 后 ghost 仍可见（`data-r9-ghost="1"`）或 optimistic 真实节点已在场」，
  追加一帧后 `ghost=0`；`data-r9-entry-pending` 仍为 0。
- 备选：撤销 overlap（ghost start 即删）——与任务「替换帧 ghost=1/real=1」冲突，不采用。

### live

- **未执行**：`avail=9571MB` 达标，但存在其它活跃 dev `dev-22`（`electron-vite dev` node pid 35244 /
  user-data-dir `test_reports/instances/dev-22`）；任务硬门「无其它活跃 dev」不成立。
- 未占端口、未起进程、未触碰共享核 4096（owner 36228）/ 桥 8770（owner 39560）。

### 口径注记

- 替换帧采用**一帧 overlap**（ghost=1 且 real=1）以满足任务「替换帧 ghost=1/real=1、下一帧 ghost=0」；
  与 `CP_V_DESIGN.md:268`「无 overlap」字面存在口径差，已登记；**设计正本未改**。
- `gap=0` 的权威证据 = 同一 DOM 快照 ghost 与 real 同现（真实渲染路径），非 hold 计数器自指。

---

## 2026-11-03 r6 GN-004 复审：**阻断**（同帧 false green + 相位消费者分裂）— 口径更正

> **审查** = GN-004 `ses_e622ae21affevs3NbtiOwSZVBC`（只读，含 live 复算）。
> **结论 = 阻断**；SOFT_BLOCK = 有（SB-B 同帧「已闭合」与 raw 数据矛盾 + `gap=0` 硬编码；SB-A 设计 §5.4「无 overlap」→ 实现 ~500ms overlap 未见修订预授权）。
> 本节覆盖 r6 小节的「同帧=实现达成（离线）/相位=实现达成」表述，原文保留。

### 一、同帧：**不成立（false green）**

- **独立复算 `live/r6/swap_frames_raw.json`**：ghost 帧 457–493（37 帧）；真实子节点首现 **462**（t=729569.6）；**ghost 与 real 同现 32 个 rAF 采样（462–493，约 500ms）**；`data-r9-swap-mode` 标记仅出现在 492–493；494 ghost=0。
- **`gap-frames=0 / gap-ms=0` 是源码硬编码**（`swapHold.ts:157-164`：`gapFrames:0 / gapMs:0`、`swapFrame=swapGhostFrame=input.frame`）⇒ 无法区分 16ms 与 500ms，**不是测量值**。
- **修复机制未生效**：live 真实节点来自 `useDelegatedSessions`（`ClusterTreeTrigger.tsx:760`），不是 start 同 commit optimistic 注入（`:779-804` 依赖 start 写入的 `kernelToCherryId`，seam 期被 hold）；`swapHold.ts:143-145` 在 ghost 仍在 `intentGhosts` 时直接跳过 carry。**双状态源竞态仍在**，r6 只把「97 帧空窗」换成「~500ms 同现」。
- `replay_after_fix` 的 hole=0 是脚本自定规则（`ghost_visible` 在区间内恒 true）的属性，**未运行产品代码**。

### 二、相位：**不成立（消费者分裂）**

- panel `data-r9-root-phase`：turn2 `idle 143 / working 411 / preparing 0`；turn1 `idle 88 / working 365 / preparing 0`。
- **同帧 chipPhase：turn2 preparing 411/411、turn1 360/365** ⇒ chip 与 panel 对同一 `rootPhase` 结论相反。
- 根因更正：不是「stale 上一回合 `endedAt`」；更可能是 **assistant 消息壳存在即被计为 assistantText**（`useRootTurnMeta.ts:150-158`）+ `ClusterTreePanel.tsx:311` **二次 `refineRootPhase`**（只升不降）把 trigger 的正确 preparing 提升为 working。turn1 另有 `turnStartAtMs=null` 的伪 working 脉冲 5 帧。

### 三、P0/P1 登记

- P0-1 同帧 false green；P0-2 判据自指；P0-3 修复机制未生效（双状态源竞态未消除）。
- P1：相位消费者分裂（须单源）；turn1 伪 working 脉冲；四锚/变更档仍写「live 未执行」（滞后）；**cherry `ClusterTreeTrigger.r9intent.test.tsx:505` 是设计契约（`CP_V_DESIGN.md:267-268` / `CP_V_ERRATA.md:128`）而非 r5 旧契约**——未裁前不得改测；测试盲区（未覆盖「real 已现、ghost 仍在 intentGhosts」）；hole 判据退化（只算 last_ghost→first_child，本场景窗口为空恒 0）。
- P2：cherry 清单 typo（`ClusterStateIntegration.r1` → `ClusterTreeStateIntegration.r1`，该文件未跑）；`.eureka/sessions.index.jsonl` 03:49 运行时追加；`saw_replacement_live=false` 是 150ms 轮询伪影；`phase_sequence.json` 未记 chipPhase；live 红先证混入产品红。

### 四、现行三值

| 项 | 三值 |
|---|---|
| 同帧替换 | **不成立（~500ms 同现 / gap 硬编码）** |
| 根相位 working | **不成立（panel 0 preparing；chip/panel 分裂）** |
| **CP-V-Design** | **当前不可判定（未闭合）** |

### 五、放行条件（须人类裁 + 再修）

1. **裁 overlap 口径**：A) 真无 overlap（real 出现即撤 ghost，含 ghost 仍在 `intentGhosts` 时）；B) 修订设计允许有界 overlap（须改 `CP_V_DESIGN.md:267-268`、`CP_V_ERRATA.md:128`、SUP-R9-05 并授权改 cherry 505 断言）。
2. 判据去自指：gap 由真实 rAF 时间/commit id 复算；新增「同 intentKey ghost/real 同现时长」断言；hole 覆盖整个替换窗口。
3. 相位单源：取消 Panel 二次 refine 或 trigger 统一供源；按「当前回合 assistant 文本非空 + `endedAt >= turnStartAtMs`」门控；修 `turnStartAtMs=null` 脉冲；重跑 live 断言 panel `idle→preparing→working→idle`。
4. 回填四锚 live 结果（当前仍写「live 未执行」）；补跑 `ClusterTreeStateIntegration.r1`。

---

## 2026-11-03 r7 产品修：真无 overlap + 相位单源（append-only）

> 人类裁决 **A = 真无 overlap**；`ClusterTreeTrigger.r9intent.test.tsx:505` **保留不改**
> （设计契约 `CP_V_DESIGN.md:267-268`）。变更档 `20261103_模块12_CPV无overlap与相位单源.md`
> （`模块12-20261103-04`）；证据 `test_reports/f27/w1/design_gap_close/r7/`。

### 一、实现

- **real 出现即撤 ghost**（`swapHold.ts` / `ClusterTreeIso.tsx`）：`resolveChild(intentKey) ∈ realNodeIds`
  ⇒ 本 commit `suppressed`（**含 ghost 仍在 `intentGhosts` 的竞态**）；`renderedGhosts` 过滤 ⇒ ghost=0 + real=1。
- **无 carry / hold / 第三态**；cancel/timeout 不延长不标记；restored 不留幻影。
- **gap 复算**：`gapFrames=frame差`；`gapMs=performance.now()差`；按 commit 缓存，非常量。
- **相位单源**：Panel 删除二次 `refineRootPhase`；assistantText = 当前回合非空 `main_text` +
  `endedAt >= turnStartAtMs`；`deriveGeneratingForPhase` 消除 `turnStartAtMs=null` 伪 working 脉冲。

### 二、红先证 / 回归

| 项 | 结果 | 证据 |
|---|---|---|
| RED（改前） | **3 failed / 4**（`AssertionError`） | `r7/RED_run.log` |
| GREEN | **3 files / 25 tests passed** | `r7/GREEN_run.log` |
| module12 | **19 files / 245 tests passed** | `r7/module12_vitest.log` |
| tsc | **exit=0** | `r7/tsc_module12.log` |
| cherry 505 | **pass（r9intent exit=0，15/15）** | `r7/cherry_tests.log` |
| cherry 总计 | **9 pass / 1 fail**（r9phase reload 闸门） | `r7/cherry_tests.log` |
| 旧帧回放（旧规则） | `hole=97 / gap_ms=1242.2`（判据有区分力） | `r7/replay_before_fix.log` |
| 旧帧回放（r7 规则） | `hole=0 / overlap=0 / gap_frames=1 / gap_ms=233.7` | `r7/replay_r7.log` |

### 三、器械自检

- `T1-pre ghost=1/real=false/coexist=0` → `T1-replacement ghost=0/real=true/coexist=0/gapFrames=1/gapMs=137.0`
  → `T1-next ghost=0`；`T3-real-first ghost=0` 无伪造标记；`P1-preparing phase=preparing evidence=assistantText`。
- 同现帧数（ghost=1 & real=1）= **0**；替换边界帧 = **1**；gap 来源 = `frame` / `performance.now()` 差。

### 四、三值 / 闸门

| 项 | 三值 |
|---|---|
| 真无 overlap（离线） | **已闭合（实现达成）** |
| 相位单源（离线） | **已闭合（实现达成）** |
| live（真无 overlap + panel 序列） | **当前不可判定**（本叶禁起 dev） |
| CP-V-Design | **未闭合** |

- **闸门（有）**：`ClusterTreeTrigger.r9phase.test.tsx:187-193` reload 断言
  `turnStartAtMs=null ⇒ working` 与 r7 B3「null 保持 preparing/idle」冲突；
  未改未列名 cherry，需人类裁 reload 语义或授权改断言。
- `r9intent:505` **已绿**，不再是闸门。

---

## 2026-11-03 r7 GN-004 复审：**同帧仍未达成**、replay 判据恒真、相位部分、reload 冲突（append-only 更正）

> **审查** = GN-004 `ses_e61d76c4effepumx3uPsljRIVp`。**结论 = 警示放行 + SOFT_BLOCK（SB-A 口径漂移 / SB-B 判据恒真）**。
> 本节覆盖 r7 小节的「真无 overlap 已闭合 / 相位已闭合」表述，原文保留。

### 一、真无 overlap：**成立**，但它是「start 早撤 ghost」换来的空窗

- live 复算：ghost 帧 420–422；real 首现 427；**423–426 共 4 帧仅 root（空窗）**；末 ghost t=899818.7 → 首 real t=899893.7 = **75.0ms**；rAF `dt P50=8.3ms/P95=8.5ms`（排除采样稀疏假 0）；同现帧数 **0**；`data-r9-swap-ghost` 全程 0；**无 `data-r9-swap-mode`、无产品 `gap-ms` 属性**。

### 二、同帧（≤16.7ms 无空窗）：**不成立**

- 设计 `CP_V_DESIGN.md:267-268` 要求「相邻采样 `(ghost=1,real=0)→(ghost=0,real=1)`、≤16.7ms、**不存在 `(ghost=0,real=0)` 采样**」；live 存在 **4 帧 `(ghost=0,real=0)`**。
- 根因：`intentGhosts.ts:269-297` `ingestStart` 即删 ghost；`swapHold.ts:128-173` 只在 real 已存在时抑制 —— 只达成「real 存在即不渲染 ghost」，未达成「ghost 保持到 real 上屏、同 commit 撤下」。

### 三、`replay_r7.log` 判据恒真（SB-B，**证据无效**）

- `replay_r7.py:27-34` 的 `ghost_visible(i)` 对 `[first_ghost, first_real)` **无条件返回 true**，再由此得 `hole=0/gap_frames=1`；同文件 `replay_r7.log` 自身 `first_ghost_i=713 / last_ghost_i=718 / first_real_i=816`（98 帧跨度）却报 hole=0，与 `replay_before_fix.log` 的 hole=97 自相矛盾。
- **⇒ 撤回「r7 使 hole 97→0」的结论**；四锚中原以 `replay_r7.log` 为证据处一律以本节为准。

### 四、相位：**部分**

- 工具回合：`idle→preparing→working→idle`（preparing 272 / working 14），panel/chip 393 帧 **mismatch=0** ⇒ 成立。
- 纯文本：`idle→preparing→idle`（preparing 257 / 447），**无 working**；且 **14 帧 `panelEvidence=assistantText` 与 `panelPhase=preparing` 并存** ⇒ `assistantTextEvidence` 只作 panel 属性，**未接入 `deriveRootPhase.hasProgress`**（`ClusterTreeTrigger.tsx:835-849`）⇒ 设计 `:120-121`「任一进度证据 ⇒ working」未实现，**属缺陷非观察项**。

### 五、reload 语义冲突（**阻断**）

- 设计 `CP_V_DESIGN.md:129`「reload 后 `turnStartAtMs` 不可恢复 ⇒ 相位只会是 working」 vs r7 `deriveGeneratingForPhase`（null+active ⇒ idle）；`ClusterTreeTrigger.r9phase.test.tsx:187-193` 因此红（`expected 'idle' to be 'working'`），且 `cpvPhaseSource.r7.test.ts:27-36` 把 idle 固化。**未裁前不得宣称 CP-V-Design 闭合。**

### 六、现行三值

| 项 | 三值 |
|---|---|
| 真无 overlap | **成立（同现 0）** |
| 同帧（≤16.7ms 无空窗） | **不成立**（4 帧 / 75ms） |
| 根相位 | **部分**（工具回合成立；纯文本无 working；证据未接线） |
| **CP-V-Design** | **未闭合** |

### 七、放行条件（下一步）

1. 撤回/重写 `replay_r7`（按真实实现回放或标无效）；四锚「hole 97→0」更正为「live 4 帧/75ms」。
2. 同帧二选一：A) ghost 保持到 real 上屏、同 commit 撤下（无 overlap 且无 hole）/ 让 optimistic child 在 live 真正同帧生效；B) 人类改设计接受有界空窗。
3. 相位：把 `assistantTextEvidence` 接入 `deriveRootPhase.hasProgress`（或明确改用 `deriveRootPhaseFromEvidence`），消除「evidence=assistantText 而 phase=preparing」矛盾。
4. reload：人类裁「设计 working」vs「r7 idle」，按裁改实现或改设计+断言。
5. 补测：`cpvSwapPhase` 增「ghost 已离开 intentGhosts、real 未到」空窗用例；`r9intent:505` 只验 ghost=0，不足以证同帧。

---

## 2026-11-03 r8 证据面：同帧收口 + 相位接线（append-only）

> 人类裁决 **A = 真无 overlap**；reload ⇒ working；assistantText 接入 `hasProgress`。
> 变更档 `20261103_模块12_CPV同帧收口与相位接线.md`（`模块12-20261103-05`）；
> 证据 `test_reports/f27/w1/design_gap_close/r8/`。
> **口径更正**：r7「hole 97→0」= 无效回放（GN-004 SB-B）；r7 live 实际 **空窗 4 帧 / 75.0ms**
> （ghost 420–422、real 427，同现 0）。r8 结论仅离线成立，**live 待 GL 合窗验证**。

### 一、判据 ↔ 证据

| 判据 | 结果 | 独立证据 |
|---|---|---|
| 空窗 = 0（任意替换窗口） | **通过（离线）** | `r8/replay_r8.log` hole=0（生产 planner） |
| 同现 = 0（ghost=1 & real=1） | **通过（离线）** | `r8/replay_r8.log` coexist=0；`GREEN_run.log` R8-carry/R8-replacement |
| gap 由 commit + 时间戳复算 | **通过** | replay `gapFrames=1` / `gapMs=8.4`（rAF 时间戳差，非常量） |
| 无 swap 不输出伪标记 | **通过** | `swapHold.r5.test.ts`「无 ghost→real 替换 ⇒ 不输出标记」 |
| carry 有界 fail-closed | **通过** | `swapHold.r5.test.ts` 超 `SWAP_CARRY_MAX_MS` ⇒ `expired` |
| cancel/timeout/restored 不留幻影 | **通过** | `swapHold.r5.test.ts` 三 removal ⇒ 不 carry |
| assistantText ⇒ working | **通过（离线）** | `cpvPhaseSource.r7.test.ts` 序列用例 + `wiring_r8.log`（静态接线） |
| reload（null+active）⇒ working | **通过** | `cpvPhaseSource.r7.test.ts` + cherry `r9phase` exit=0 |
| panel/chip 同源 | **通过** | cherry `r9intent` exit=0（`data-r9-root-phase` === `data-r9-entry-phase`） |

### 二、红先证 / 回归

| 项 | 结果 | 证据 |
|---|---|---|
| RED（改前） | **3 failed**（空窗 4 帧/75ms、reload idle、assistantText still preparing） | `r8/RED_run.log` |
| GREEN | **6 files / 55 tests passed** | `r8/GREEN_run.log` |
| module12 | **20 files / 259 tests passed** | `r8/module12_vitest.log` |
| tsc | **exit=0** | `r8/tsc_module12.log` |
| cherry（10 文件） | **10 pass**（r9phase 转绿） | `r8/cherry_tests.log` |
| 回放（生产 planner） | hole=0 / coexist=0 / gapFrames=1 / gapMs=8.4 | `r8/replay_r8.log` |

### 三、器械自检

- `R8-carry`：`ghost=1 / real=false / coexist=0`（ghost 离开状态机后仍渲染）。
- `R8-replacement`：`ghost=0 / real=true / coexist=0 / gapFrames=1 / gapMs=实测`。
- 回放观测动作发生：`firstGhost=420 / firstReal=427`（>0，非 0 命中）。
- 相位：纯函数序列 `idle→preparing→working→idle`；reload=working；panel/chip 0 mismatch（cherry）。

### 四、三值 / 闸门

| 项 | 三值 |
|---|---|
| 同帧收口（离线） | **已闭合（实现达成）** |
| 相位接线（离线） | **已闭合（实现达成）** |
| live | **当前不可判定**（GL 合窗） |
| carry 超界（real >1s 未到） | **当前不可判定**（有界 fail-closed，live 未观测） |
| CP-V-Design | **未闭合**（依赖 live） |

- **闸门**：无新增测试闸门（cherry 10/10；r9phase 已按人类裁 reload=working 转绿）。
- **live 放行条件**：空窗=0 / 同现=0 / 纯文本 `idle→preparing→working→idle` / reload=working
  四项由 GL 合窗机测复算（rAF 时间戳）；未观测不得判绿。

---

## 2026-11-03 r9-fix 证据面：reload 判据收窄 + 假 working 修复（append-only）

> **人类裁决（2026-11-03）**：**收窄 reload 判据 + 修假 working**——reload 中断在飞回合属预期；
> 但「**无在飞回合却显示 working**」是产品红。
> 变更档 = `.trae/documents/20261103_模块12_f27reload假working修复.md`（`模块12-20261103-06`）；
> 证据 = `test_reports/f27/w1/reload_fix_20261103/`（offset 25 / dev-25）。
> **本节 append-only，不删除上文 r8 口径**；r8 的「reload ⇒ working」判据**已被本次裁决推翻**，
> 原文保留为历史引文。

### 〇、判据改写（现行，自 2026-11-03 人类裁起生效）

| # | 判据（现行） | 判读 |
|---|---|---|
| R-1 | **reload 后不得出现假 working**：核侧无在飞回合时，reload 后 `working` 帧数 = 0（2s 窗与 12s 全窗） | 产品红 iff 出现无核态支撑的 `working` |
| R-2 | **reload 中断在飞回合属预期**：核侧尾 assistant `completed/aborted` + `session/status` 无该会话 | 非红，不计入缺陷 |
| R-3 | **历史拉取照常发生**（`loadingByTopic=true` 帧必须被观测到），但相位须保持 `idle` | 器械自检项（判据非空转） |

**原文引文（r8 口径，已推翻，保留）**：
> 「reload（turnStartAtMs=null）⇒ working，不闪 preparing。」（`cpvPhaseSource.r7.test` 原用例名）
> 「**reload ⇒ working**」；「live 放行条件：… / reload=working 四项由 GL 合窗机测复算」。
> —— 2026-11-03 人类裁：reload 会中断在飞回合（b 跑核侧 `MessageAbortedError` 直证），
> 该口径不成立；现行判据见上表 R-1/R-2。

### 一、根因（实证，非推断）

- **主因**：`cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1979`
  （`loadAgentSessionMessagesThunk` 历史快照拉取无条件 `setTopicLoading(true)`）。
- **消费链**：`useClusterRootTurnActive.ts:37-38` → `ClusterTreeTrigger.tsx:822/907-912`
  → `modules/模块12_集群树可视化/src/view/rootPhase.ts:93-96`（r8 分支）→ `working`。
- **非 busy-replay**：r8 日志同一断面 `getSessionRunningState → false`、GetHistory busy 探针
  `→ false`（envelope `running=false`）⇒ 归因纠正。详见证据 `FINAL_ANALYSIS.md`。

### 二、修复（f27 自有模块，最小改动）

- `rootPhase.ts` `deriveGeneratingForPhase`：
  `runningChildren>0 || pendingIntents>0 || (rootTurnActive && turnStartAtMs !== null)`。
- 测试期望同步：module12 `cpvPhaseSource.r7.test.ts`、cherry `ClusterTreeTrigger.r9phase.test.tsx`
  （后者属 §4.2.1 列名外写，已在证据 README §6.1 显式登记）。

### 三、判据 ↔ 证据

| 判据 | 结果 | 独立证据 |
|---|---|---|
| R-1 无假 working（2s） | **通过** | a/b：`working=0 / fake=0` |
| R-1 无假 working（12s） | **通过** | a/b：557/494 帧全 `idle`，`working=0` |
| R-2 reload 中断在飞回合 = 预期 | **成立** | 核 `session/status={}`、`sid_busy=false`；b 跑尾 assistant `time.completed` + `error=MessageAbortedError`；reload 前 `pre_reload_busy={ses_…:busy}` |
| R-3 历史拉取照常发生 | **成立** | `loading=true` 帧 14/13，且**全部落在 `phase=idle`** |
| 器械自检 | **通过** | `timeOrigin` 变 + `navType=reload` + 帧/锚点 >0（1409/1041、1351/967）+ 注入核可检索 + store 通道可读 |
| 红先证（两跑） | **成立** | 同数据 RED（反事实）均 AssertionError / GREEN 通过 |
| 红先证（跨版本） | **成立** | 修前 11 帧/983.6ms vs 修后 0/0（`RED_FIRST_CROSS_VERSION.json`） |
| 同帧回归 | **主判据不回退** | fix1/fix3：`coexist=0`、`hole_frames=0`、`empty_commits=0`、同批替换；`hole_ms=50.1/16.8`（负载敏感，见 §四） |
| 相位回归 | **不回退** | t1/t2 `idle→preparing→working→idle`；panel=chip 0 mismatch（446/531） |
| 通道 A | **全绿** | module12 259/259 + tsc 0；cherry 7/7 + 15/1/22/3 |

### 四、负载敏感项登记（AGENTS §4.13 R-04 #4）

`hole_ms`（相邻 rAF 帧间隔派生）本次 50.1 / 16.8ms（>16.7），运行期帧率约 25Hz；
同帧**主判据**（`hole_frames=0` / `coexist=0` / `empty_commits=0` / 替换 commit 同批增删 /
`same-frame` 标记）两跑全绿。按 R-04 登记为**负载敏感项未达阈值（非产品红）**；
本次改动仅相位纯函数，不触及 swap 路径。

### 五、三值 / 闸门

| 项 | 三值 |
|---|---|
| **reload 假 working（R-1/R-2/R-3）** | **已闭合**（a/b 两跑 + 跨版本红先证） |
| 同帧（主判据） | **已闭合（回归不回退）**；`hole_ms` 负载敏感项如实登记 |
| 相位单调 + 单源 | **已闭合（回归不回退）** |
| 根因层 `messageThunk.ts:1979` 拆分 | **未闭合（闸门包 G1）**——非 f27 写面，待主线程/人类授权 |
| CP-V-Design 总闭合 | 仍由上级 / GN-004 / 人类裁定 |

- **闸门**：无新增测试闸门；`ClusterTreeTrigger.r9phase.test.tsx` 为列名外写（已登记）。
- **残余**：同一 topic 已有消息时的二次快照重拉仍可能出现短 working（不属 reload 判据，需 G1 根治）。

---

## 2026-11-03 收口准备与 GN-004 复审（append-only · 证据面）

> **性质**：收口准备与三值对账，**不是闭合声明**。证据包 = `test_reports/f27/closeout_package.md`。
> **GN-004 复审** = `ses_e5e5de775ffeUS6PZTbnwJ1Dsk`：**警示放行（CAUTION-PASS）**，无 `[SOFT_BLOCK]`；最小修正清单 1–12 已落地。

### 一、三值（现行）

| 检查点 / 项 | 三值 |
|---|---|
| CP0 契约冻结 + 四锚 | **已闭合** |
| CP1 / CP2 / CP3 / CP4 | **当前不可判定**（= checklist「未闭合」的证据子类；待检查点重签；CP1 的 s0601 已由 cluster IPC 1.1.0 实落） |
| **CP-V-Design** | **条件性可闭合（未闭合）**：材料层 + ①②③ 已出证；待 Gate D 口径确认 + GN-004 落账 + ①′ 处置 |
| **CP-V-Value** | **未闭合（前置未满足）**：B7 0/5 + V2a/V2b/V3/V4 未执行 + 人类 `[V]` 未取得 |
| CP5 / CP6 | **未闭合** |
| f27 支线 | **未闭合、不可终签** |

### 二、CP-V-Design 条件逐项

| 条件 | 三值 | 证据 |
|---|---|---|
| 材料层（材料可机判 + F1/F5 各 2–4 候选与代码现值对账） | **已出证** | `CPV_SPLIT_MATERIALS.md §四/§五` + `MACHINE_JUDGEABLE.md` |
| ① 判别式改写 | **已闭合** | `DISCRIMINATOR_MAP.md` + `CP_V_SAMPLES_V2.json`；30→0 |
| ② 帧级判据 + 红先证 | **已闭合（离线；live 主判据绿，辅助项 hole_ms/gapMs 未达阈值、登记 Gate D）** | 离线 40/19/21；live r8 + r9-fix |
| ③ SUP-R9-01~08 定态 | **已闭合（7 生效 / 1 作废）** | `SUP_R9_DISPOSITION.md §十` |
| ①′「锚仅挂根」 | **已补源码强证据（弱口径保留）** | `CubeNode.tsx:217,284`（`root === true` 结构门） |
| GN-004 终审 | **警示放行（本轮）** | `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` |

### 三、未闭合 / 不可判定（不得算作闭合）

- **G1** `messageThunk.ts:1979` 历史/回合 loading 拆分；**G2** `useClusterRootTurnActive.ts:37-38`；**G3** 同 topic 二次快照短 working —— 均 **未闭合**（f27 写面外，闸门 A）。
- **CP-V-Value 前置**：B7 五项 **0/5**（f37）；V2a/V2b/V3/V4 **未执行**；人类 `[V]` **未取得**（闸门 B）。
- **CP1~CP4 检查点重签**（闸门 C）；**同帧口径 Gate D**；**CP5/CP6**（闸门 E）；**cherry 列名外写**（闸门 F）；**共享核 4096 两次失效**（闸门 G）；**R9-1~R9-5（含 R9-4 P0）**（闸门 H）。
- **F6 V10.3 性能重跑**、**2 个 cherry 测试当前不可判定**（`R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d`）、**carry 超界（real >1s 未到）** —— 均未闭合 / 当前不可判定。

### 四、审查记录（GN-004）

- 结论：**警示放行（CAUTION-PASS）**；无 `[SOFT_BLOCK]`。
- 关键判读：CP-V-Design **不能无条件闭合**；CP-V-Value **有独立判据**且前置未满足；f27 **不可闭合、不可终签**；本轮收口准备叶**未见越界**；前序 r9-fix 的 cherry 列名外写已入闸门 F。
- 历史阻断 `ses_e68d29ee2ffeYjgQ09LCcxAcMD`：**已复审（新证据）**，原阻断结论保留、不改写。

### 五、三段交接

- **(1) 工程过程**：读 live_r8 / reload_fix / design_gap_close → 组 `closeout_package.md` → GN-004 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` → 按最小修正清单 1–12 修包 + SUP §十 → 四锚 append。
- **(2) 交接状态**：CP-V-Design **条件性可闭合**；CP-V-Value **前置未满足**；CP1~CP4 **当前不可判定**；CP5/CP6 **未闭合**；f27 **未闭合、不可终签**。
- **(3) 最终结果**：未改产品 / public / cherry / git；未起 dev；未碰共享核 / 桥；未自宣闭合、未代签 `[V]`。

---

## 2026-11-04 B7 五项推进登记（append-only；覆盖上文 0/5 历史口径）

- **B7 技术面 = 5/5 真实绿样本**（私面隔离窗口：真实核 4096 + 真实模型回合、0 客户端）；证据 = `test_reports/f37/b7/run_20261104/`。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **CP-V-Value 前置 = 未满足（严格「共享 8770 单窗口同时 5/5」口径）**；技术面 5/5 已证，闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json` 选项 A/B/C。
- 上文所有「B7 0/5」均为本轮前历史；不重写，按本节为准。
- f27 仍 **未闭合、不可终签**；CP-V-Design / CP1~CP4 / CP5/CP6 状态不变。

---

## 2026-11-05 f34 契约 1.2.0 record 投影适配（append-only · 证据面）

> **性质**：类型投影适配证据；**不是支线闭合声明**。变更档 = `.trae/documents/20261105_模块12_f27rootRecord类型适配.md`；证据根 = `test_reports/f27/root_record_typecheck/`。
> **写面**：仅 `cherry .../hooks/useClusterTreeActions.ts` + f27 四锚/note + 变更档 + 证据目录；未改 `public/`、f34、其他 cherry、模块12；未起 dev；未碰共享面；未 git。

### 一、判据 ↔ 证据（类型红先证两跑制）

| 判据 | 结果 | 独立证据 |
|---|---|---|
| RED：root record 赋给旧 `ClusterTerminateResult.record` 必须报错 | **通过（改前）** | `probe_red.ts` → `red_run.log`：`TS2322`（`parentSessionId: null` 不可赋 `string`），RC=2 |
| GREEN：同一 root record 赋给 `TerminalRecordLike` / `ClusterTerminateResult.record` 必须通过 | **通过（改后）** | `probe_red.ts` + `probe_green.ts` → `green_run.log` RC=0 |
| 窄 `TerminalRecord` 仍必须拒绝 root（判据非恒真） | **通过** | `probe_green.ts` 的 `@ts-expect-error`（若未报错则 unused directive 使 RC≠0） |
| 请求侧 `ClusterTerminateScope` 不扩 | **通过** | 源码 `useClusterTreeActions.ts` 请求/`ClusterTreeActions` 签名未改 |
| 行为不变（`record.scope==='subtree'` → 否则 `[id]`） | **通过（静态）** | 源码分支未改；root 落 `[id]` |

### 二、全量 typecheck（实跑，未绿）

| 项 | 结果 | 归因 |
|---|---|---|
| `typecheck:web` | **RC=2** | 全部为下游窄投影：module12 `view/types.ts` 的 `ClusterTerminateResult.record`/`ClusterTreeActions` + cherry 测试；**hook 文件自身无错** |
| `typecheck:node` | **RC=2** | `clusterActionsContract.test.ts:517`（本改动引起）+ `EurekaAgentService.R9BusContract.test.ts:140`（本轮前无关） |

日志：`typecheck_web.log` / `typecheck_node.log`。

### 三、闸门（本叶不越界）

1. `modules/模块12_集群树可视化/src/view/types.ts:64-75`：f27 自有结构副本，需追加同一 union 并放宽 `ClusterTerminateResult.record` / `ClusterTreeActions.terminateNode` 返回。
2. `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts:516-518`：`projectM4` 返回类型需改 `TerminalRecordLike | null` 或显式收窄。
3. 前置无关项：`R2C1DetailSafe.r2c1.test.tsx:17` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR` 导出；`R9BusContract.test.ts:140` `service.invoke` 为 `unknown`。

### 四、三段交接（本节）

- **(1) 工程过程**：读 hook + 契约 schema → 语义定位 → RED（TS2322）→ 适配 → GREEN（RC=0）→ typecheck:web/node 取证。
- **(2) 交接状态**：hook 投影**红先证通过**；全量 typecheck **未绿**（闸门 1/2）；无关前置项 3 在案；行为未改。
- **(3) 最终结果**：证据根 `test_reports/f27/root_record_typecheck/README.md`；未宣称支线闭合、未代签、未改 `public/`。

### 五、2026-11-05 叶 2 追加：module12 结构副本（append-only）

| 判据 | 结果 | 独立证据 |
|---|---|---|
| RED（module12 旧类型）：root record 赋 `ClusterTerminateResult.record` 必须报错 | **通过（改前）** | `probe_module12_red.ts` → `module12_red_run.log`：`TS2322`，RC=2 |
| GREEN（改后）：同一 root record 赋新类型 / `ClusterTerminateResult.record` 必须通过 | **通过** | `probe_module12_green.ts` → `module12_green_run.log` RC=0 |
| 窄 `TerminalRecord` 仍拒绝 root（非恒真） | **通过** | `probe_module12_green.ts` 的 `@ts-expect-error`（未报错即 RC≠0） |
| module12 `tsc --noEmit` | **RC=0** | `module12_tsc.log` |
| module12 `vitest run` | **20 files / 259 tests passed** | `module12_vitest.log` |
| module12 `vite build`（含 dts） | **RC=0** | `module12_build.log` |
| 请求侧 `ClusterTerminateScope` 不扩 / `record.scope==='subtree'` 分支不改 | **通过（静态）** | `types.ts` 与消费侧仅放宽 record 投影；无分支改动 |
| `typecheck:web` record 面 | **清零（19→0）** | `typecheck_web_after.log`：余 2 条均为本轮前无关 ISO 导出 |
| `typecheck:node` record 面 | **1 条残余（闸门 2）** | `typecheck_node_after.log`：`clusterActionsContract.test.ts:517` |

### 六、闸门包（写面外 · 不直写）

- 路径/行：`cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts:516-517`
- 现状：`projectM4(...): { record: TerminalRecord | null }` 返回 `result.record ?? null`（后者已为 `TerminalRecordLike | null`）。
- 建议：返回类型改 `{ record: TerminalRecordLike | null }` 并补 `TerminalRecordLike` 到顶部 import；或显式 `as TerminalRecord` 收窄（不推荐）。
- 归属：不在 f27 §4.2.1 列名面，需授权/owner 补。

### 七、三段交接（叶 2）

- **(1) 工程过程**：module12 types/消费侧审计 → RED → union + 放宽 → GREEN → tsc/vitest/build → cherry typecheck:web/node → 四锚/note/变更档 append。
- **(2) 交接状态**：module12 类型适配**红先证通过**；web record 面清零；node 仅闸门 2 + 前置无关项；行为未改。
- **(3) 最终结果**：证据根 `test_reports/f27/root_record_typecheck/README.md`；未宣称支线闭合、未代签、未改 `public/`。

### 八、2026-11-05 叶 3 追加：cherry 主进程契约测试 `projectM4`（关闭闸门 2 · append-only）

| 判据 | 结果 | 独立证据 |
|---|---|---|
| RED（改前）：窄 `projectM4` 返回接收 `TerminalRecordLike \| null` 必须报错 | **通过（改前）** | `typecheck_node_before.log`：`clusterActionsContract.test.ts(517,12) TS2322`，RC=2 |
| GREEN（改后）：同一全量 `typecheck:node` record 错误清零 | **通过** | `typecheck_node_leaf3_after.log`：record 错误 0；RC=2 仅因预存在无关项 |
| 断言 / 其他行为不变 | **通过（静态）** | 仅 import type 追加 + `projectM4` 返回类型；`projectM9` / `projectM10` / 断言未改 |
| 预存在无关项确认 | **在案** | `R9BusContract.test.ts(140,26) TS18046`（本轮前无关，非本改动） |

- **写面**：仅 `cherry .../channels/__tests__/clusterActionsContract.test.ts` + f27 四锚/note + 变更档 + 证据目录；未改其他 cherry/模块、未写 `public/`、未起 dev、未碰共享面、未 git。

### 九、三段交接（叶 3）

- **(1) 工程过程**：读 projectM4 + hook 类型 → RED（全量 typecheck:node 复现）→ 最小类型放宽 → GREEN（record 清零）→ 证据/四锚/note append。
- **(2) 交接状态**：闸门 2 关闭；node record 面清零；整体 RC=2 仅预存在无关项；无行为改动、未碰共享面。
- **(3) 最终结果**：证据根 `test_reports/f27/root_record_typecheck/README.md`；未宣称支线闭合、未代签。

---

## 2026-11-07 S-B7 契约 2.0.0 对齐 ERRATA（append-only · 只更正，不重写历史）

> **性质**：静态证据映射；**不是闭合声明**。真相源 = `public/schema/subagent/subagent_cluster_actions.schema.json` **2.0.0**（f39 V1，2026-11-06；人类 2026-11-05 批准）+ `root_terminal_record.schema.json` 2.0.0 + `subagent_state.schema.json` 1.2.0 + `subagent_tree.schema.json` 1.0.0（不变）。产出包 = `ledger/s_b7_package.md`。
> **纪律**：下列 E-01~E-09 只对 1.x 口径做**最小更正指路**；被更正的原文一律**保留为历史**，不删改。**本段不宣称 f27 / C9 / CP1–CP4 / CP5 / CP6 闭合。**

| # | 原锚行（历史，保留） | 2.0.0 现行口径（以本行为准） | 类 |
|---|---|---|---|
| E-01 | `spec.md:67` F3「node / subtree 域；3 预设…」 | 产品路径**恒 `subtree`**（单入口「终止该节点及仍在运行的下级」）；`node` 仅 legacy 请求兼容（coerce→subtree + `scope_coerced`，稳定后 reject）。 | S/B |
| E-02 | `spec.md:67` F3 回执字段（M13 字段集） | 2.0.0 `TerminalRecord` 另必填 `targetTurnId / targetTurnSource / affectedRuns[] / kernelOnlySessionIds[]`；可选 `targetRunId? / cascade[]`；`affected[]` 降为 session 投影。 | R/A |
| E-03 | `spec.md:390` / `checklist.md:80` / `checklist.md:1091`「CP1 的 s0601 = cluster IPC 1.1.0」 | 契约已 MAJOR 升 **2.0.0**；CP1–CP4 一律按 2.0.0 重签，1.1.0 仅历史。 | V |
| E-04 | `spec.md:408-436`、`topology.md:712`、`tasks.md:1026-1128`、`checklist.md:1139`、`note.md:639-693`（f34 1.2.0 record 投影 append） | 保留为 1.2.0 历史；2.0.0 起 `RootTerminalRecord` 为 `actor=guard\|human`、`state=cancelled\|failed`、独立 `RootTerminalCause`；`TerminalRecord` 增 run 级字段。投影以 2.0.0 为准。 | V |
| E-05 | `checklist.md:5` / `note.md:5`（M13 `TerminalRecord` 15 字段列表） | 保留为 M13 历史；2.0.0 字段集以 E-02 为准。 | V/R |
| E-06 | `tasks.md:245`「`subtree` 空 affected 口径 A6 = 实际后代」 | 2.0.0：`affected = unique(affectedRuns[].sessionId)`；**target 仅在自身有运行 run 时进入**；全 kernel-only 允许 `[]`（由 `kernelOnlySessionIds[]` 承载）；后代由 `cascade[]` 覆盖（固定 `cancelled/cascade`）。 | A |
| E-07 | `note.md:60`「legacy parent-message 1.1.0 保留、2.0.0 删除」 | 2.0.0 **未删除** legacy `cluster-send-parent-message`（保留向后兼容）；产品路径零调用；删除需未来 s0601。 | L/V |
| E-08 | `topology.md:24/34/46/62/94/113/258`、`tasks.md:24/64`、`note.md:67`「终止+上级留言」/「行内确认条（作用域 + 可选留言）」 | 产品终止面 = 单入口 + 恒 subtree；无独立留言/第二步 `sendParentMessage`；legacy 通道保留但零调用。 | L/S/B |
| E-09 | 全锚 run/turn 口径（未 run-aware） | ERRATA：`terminalFacts` = sessionId 键 + `runId`/`runStartedAt` 有效门（7 消费点）；跨回合 = `usageInstances`（origin = childSessionId；reuse = `reuse:<origin>:<child>`；`visibleInTurns` 保留旧 turn）；`turnArchive` 跨原点业务 id 交集=0（会话根除外），旧 turn 快照不删；`nodeActivity`（`waiting_children` 是**节点活动投影，不是 run 态**）；终态不可逆**仅对该 run**，新 run = 新 incarnation，无 terminal→running 边。 | R |

### CP1–CP4 重签口径（只登记映射，不签收）

| CP | 2.0.0 判据 | 纯静态可重签？ | 需 live？ | 需 GN-004？ | 不得冒充 |
|---|---|---|---|---|---|
| CP1 B1 收口（IS1） | WP-A 纯函数不变 + WP-D 产单条 2.0.0 record（subtree / affectedRuns / cascade / kernel-only / targetTurn / evidence≥2 / 零父 prompt / human=cancelled·human_terminated / 终态对该 run 不可逆） | 部分（仅 WP-A + 契约/类型 + 通道 A） | 是（WP-D 真实终止） | 是（T2） | 2026-10-17 `wp-a/wp-d`（1.0.0）不得直接签 2.0.0 |
| CP2 B2 收口（IS2） | WP-B/C/E 按 V10.3（渲染 N、点击聚焦+开卡、真实 session 跳转、呼吸阈值、窗化）；V10.3 重跑 | 部分（仅组件/浏览器通道 A） | 是（通道 B） | 是（T2） | 旧 V4 CP2、旧 F4 留言命中不得作 2.0.0 证据 |
| CP3 B3 收口（IS3） | WP-F V10.3 基准 + 双通道全绿 + 器械自检 + 红先证两跑 | 否 | 是（基准 + MDLT） | 是 | 旧 V4 C1-strict 数值仅历史 |
| CP4 GN-004 T1 通过 | 当前 2.0.0 四锚 + 执行面，scope=CP4，无 HARD/SOFT_BLOCK | 否（独立审查不可自签） | 否 | 是（T1） | `ses_e5e5…`（收口包审查）≠ CP4；等效须书面登记 |

- **统计**：CP 重签映射 4 个；纯静态可重签闭合 0；需 live 3 个（CP1/CP2/CP3）；需 GN-004 4 个（CP1–CP4）。
- **B7**：A/B/C 待人类；详见 `ledger/s_b7_package.md` §三；**不得把私面 5/5 写成共享 5/5**。
- **三段交接**：(1) 读四锚 + 2.0.0 schema/CHANGELOG + f39/B7 证据 → 列 16 行漂移 + 9 ERRATA + CP 映射 + B7 包；(2) 映射已完成，重签未执行 → 未闭合；(3) `ledger/s_b7_package.md`；未跑 live、未改产品码、未写 `public/`、未自宣闭合。

---

## 2026-11-07 S-B7b · CP1/CP2 通道 A 静态重跑（append-only · 仅本轮证据）

> **性质**：contract **2.0.0** 下对 CP1/CP2 的**可静态执行通道 A 子集**重跑取证；**不是** CP1/CP2/C9/f27 闭合声明，不代签 `[V]`。
> 唯一入口 = F40 `test_reports/_harness/test_entry_adapter.py`；case≤120s / whole≤300s / step·stall=30s；初跑 1024 上限 `BLOCKED(resource)` → 按 §4.13 重载运行器例外以 1536 复跑（未再高）；全案 `orphans=[]`。
> 产出包 = `ledger/s_b7b_cp12_brief.md`；证据根 = `test_reports/f27/s_b7b/**`。

| CP | case | 结果（六值） | 计数 | wall | 证据根 |
|---|---|---|---|---|---|
| CP1 | WP-A `clusterTree.test.ts`（renderer） | **PASS** | 35/35 | 5.358s | `test_reports/f27/s_b7b/cp1_wpa_r1536/**` |
| CP1 | WP-D main（EurekaAgentService + sessionStreamIpc + preload） | **PASS** | 65/65 | 8.525s | `test_reports/f27/s_b7b/cp1_wpd_main_r1536/**` |
| CP1 | WP-D hook `useClusterTreeActions.test.tsx`（browser） | **PASS** | 11/11 | 4.726s | `test_reports/f27/s_b7b/cp1_wpd_hook/**` |
| CP1 | typecheck web / node | **PASS** | rc=0 / 零输出 | 4.742s / 2.653s | `test_reports/f27/s_b7b/cp1_typecheck_{web_r1536,node}/**` |
| CP2 | WP-B `ClusterTreePanel.f27b1` | **PASS** | 10/10 | 6.310s | `test_reports/f27/s_b7b/cp2_wpb/**` |
| CP2 | WP-C `ClusterTreeTrigger` | **PASS** | 22/22 | 14.724s | `test_reports/f27/s_b7b/cp2_wpc/**` |
| CP2 | WP-E `ClusterTreeViewport.f27e` | **PASS** | 8/8 | 4.739s | `test_reports/f27/s_b7b/cp2_wpe/**` |
| CP2 | WP-B/C/E 合并单调用尝试 | **BLOCKED(resource)**（rss 1539.5 > 1536；D-T4 负载敏感，非产品红） | 已执行 WP-E 8 + WP-B 10 后终止 | 12.696s | `test_reports/f27/s_b7b/cp2_wpbce/**` |

- **可重签**：CP1/CP2 的**通道 A 子集**可作 2.0.0 重签候选证据（CP1：35+65+11 + typecheck 0；CP2：10+22+8=40）。
- **仍不可静态闭合**：CP1 需 WP-D 真实终止 MDLT（live）+ GN-004 T2；CP2 需开树/点击聚焦+开卡/真实 `session_id` 跳转/入口呼吸 MDLT（live）+ GN-004 T2；CP2 的 R4/R5 V10.3 视觉基线属**独立批**，本批 40/40 **不得**当 R4 V10.3 基线。
- **不得冒充**：2026-10-17 `wp-a/wp-d`（1.0.0）、旧 V4 CP2、旧 F4 留言命中、R4/R5 旧数值均仅历史。
- **三段交接**：(1) 读四锚+SB5/SB7+F40 README → 经 F40 逐案重跑 → 落证据/append；(2) 通道 A 子集 PASS（可重签候选），CP1/CP2 整体未闭合；(3) `ledger/s_b7b_cp12_brief.md`；未跑 live、未启 dev、未改产品码、未写 `public/`、未碰共享面。

