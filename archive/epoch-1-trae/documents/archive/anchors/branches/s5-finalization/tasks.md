# S5 收尾阶段 · 执行面（tasks.md）——Eureka Agent

> **锚位**：本文件是 S5 规划**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md）。
> **定位**：承载 S5 的**批次 / [P]组 / 三值状态 / 台账 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only，不污染既有闭合）。
> **修订记录 v2（2026-10-15）**：按「整体方案」重划支线 24→9；波次 6→4（W0–W3）。
> **修订记录 v3（2026-10-15）· 整体跨单元一致性就地修正**：**F4** §一 Task P4 增补两条待增补条文（`.eureka/` 写路径登记 + `cherry-studio-v1.9/` 本体定向授权写面；**不实际改 AGENTS.md**）；**F3** §五 madoka 串行令牌 `f26→f28→f29` → **`f26→f28`**。
> **修订记录 v1（2026-10-14）**：初版——规划期任务 + 波次执行任务 + subagent 台账 + 双通道测试计划。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（波次 §6.1 / 点级矩阵 §三 / 失败回退 §十）；**本节号同步含他锚引用**（同批改 spec/checklist 两锚）。
> **修订记录 v5（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F-B** §三 双通道测试计划 f26 行「正交组合矩阵」→「**层级化组合矩阵（外层 madoka×内层档位）**」。
> **修订记录 v6（2026-10-17，W1 波次启动与首轮回填）**：§二 W1 四行推进「进行中」（B0/R0 首批完成）；§四 W1 台账行回填（按叶直派，9 叶真实 `task_id` 见 `.trae/documents/20261017_模块0_S5W1波次启动.md` §3.1，核 DB 验证 9/9）；W1 裁决门（f30 V5/V5c/U9、f27 IPC 落位）已呈人类。仅改本目录。

> **2026-11-04 状态对齐（本批）**：S5 阶段 E · W1 进行中——W0 f23 闭合；W1 主线条件闭合（f24 条件 / f31 审计 / f30 / f33）；W1-β 未闭合；活跃 f25/f26/f27/f28/f29/f34/f37/f38。**唯一权威现状 = `current-note.md` §七字段（首屏）**；本锚技术/判据正文不变，仅状态对齐。
---

## 〇、任务总览

**两阶段**：
- **阶段 P（规划期）**：产出 9 个 F 支线四锚 spec + 各支线活测清单 + 根目录活测总索引 + `AGENTS.md` 增补。**这是本规划变更的直接交付**（对应 spec.md §五 产出 2/3/5）。
- **阶段 E（执行期）**：按波次推进 9 支线的实现（对应 spec.md §五 产出 4）。

> 状态标记三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（对齐 rules-5 §二）。
> **执行模型（人类裁决㉓，修订）**：S5 由**人类指挥单一主线**，**主线按波次委派执行**（9 支线及其内部并行/嵌套委派）。本文件的**波次/台账 = 主线实际排程与委派记录**。每支线 spec 仍须**自包含**（供主线委派时传递）。〔原文保真〕原表述："S5 **非纯主线程调度全套**——由**人类逐条 F 支线各自拉起 agent** 调度并行；波次/台账 = 依赖与产物指示"——已作废。

---

## 一、阶段 P：规划期任务

- [ ] **Task P1：产出 9 个 F 支线完整四锚 spec**（每条=一个「整体方案」，独立完整、自洽、充分规划）
  - 每条支线产出：`spec.md`（定形面）/ `topology.md`（结构面）/ `tasks.md`（执行面）/ `checklist.md`（证据面）/ `note.md`
  - [P]组说明：**按支线并行**——f23~f31 各由 `parallel-sub-agent` 独立产出（无共享写面）
  - 依赖：本规划四锚批准后启动（f23 为基座，先行；其余依赖 f23）
  - 闭合判据：9×5 档落盘 + 各自 GN-004 T1 通过
- [ ] **Task P2：各支线活测清单**（随 P1 各支线 spec 一并产出）
  - 每条支线一份「测什么 / 怎么测 / 观察什么」，复用 `test_reports/` 探针资产
- [ ] **Task P3：根目录活测总索引**（主线程承载）
  - 汇聚 9 支线活测清单入口 + 人类终审坐签流程
- [ ] **Task P4：`AGENTS.md` 增补**（人类裁决⑦；本条按跨单元一致性修正增补两条待增补条文）
  - 增补条文①：从 S5 起，锚点更新须包含 `topology.md`
  - 增补条文②（**待增补**）：**`.eureka/` 写路径登记**——f25（规划体系四锚/skill）与 f29（运行时配置 init/迁移/开关）大量写入 `.eureka/**`，需在 AGENTS.md 登记 `.eureka/**` 为 S5 自建可写路径（现行 §4.1 自建资产白名单未含 `.eureka/`）
  - 增补条文③（**待增补**）：**`cherry-studio-v1.9/` 本体的定向授权写面**——f30（品牌与表现层统一：`package.json`/`electron-builder.yml`/`build/**`/i18n/`AppUpdater.ts`/渲染层）需对 cherry 基底本体写入，而现行 **AGENTS.md §4.2 记为"本体零改动"**；须在 §4.2 登记该授权定向写面（与 S1 定向改造并列、注明范围与留痕）
  - 🔴 核心资产写（根级 `AGENTS.md`）→ 走 s0401 写前闸门 + 人类确认
  - 说明：本条**仅登记待增补条文任务，本规划不实际修改 `AGENTS.md`**
- [ ] **Task P5：锚点同步**（I7 双向同步）
  - 同步 `README.md` §一 S5 行（现存指向不存在的 `specs/S5_可裁_spec.md`、状态"未开始"→ 改为 `s5-finalization` 规划中）；同步 `current-note.md` 七字段下一步（S5 立项）
  - 🔴 核心资产写 → s0401 闸门 + 人类确认

---

## 二、阶段 E：执行期任务（4 波次 W0–W3）——**历史（已被 §七 / topology §十五 supersede）**

> ⚠️ **2026-11-01 起本节仅作历史回溯，不再作为执行依据**；现行批次/台账见 §七，现行波次见 `topology.md §十五`。本节 checkbox 不再更新。
>
> 波次与依赖见 [topology.md §6.1](file:///d:/eureka_agent/.trae/specs/s5-finalization/topology.md)。每支线的五列（写面/装置/依赖/上下文/闭合判据）见 topology §三。

### W0 基座（串行关键路径）
- [ ] **Task W0-f23**：AC 范式全谱融汇迁移（唯一碰 `.trae/rules`+`.opencode/rules`+`.opencode/skills` 者；内部：rules/skill/prompt+格式 三路并行委派 + 深度嵌套）
  - 依赖：无；回退点：`保留双本/现行 29 skill/现行 prompt·格式`

### W1
> **W1 已启动（2026-10-17，主线指挥、直派叶）**：B0/R0 首批 9 叶完成并回填；裁决门（f30 V5/V5c/U9、f27 IPC 落位）呈人类。详见 `.trae/documents/20261017_模块0_S5W1波次启动.md`。
- [ ] Task W1-f24 [P]：全局双通道测试套装 + 语义映射表（**进行中**：B0 三叶完成 2026-10-17）　依赖 f23（**先建回归基线**）
- [ ] Task W1-f27 [P]：agent 集群树（**进行中**：B0 契约冻结 + B1/IS1 两叶完成 2026-10-17；IS2 待 IPC 落位裁决）　依赖 F18/F19/F20（闭合）
  - **2026-11-03 r8 live 复测（append-only）**：`test_reports/f27/w1/live_r8_20261103/`（offset 25 / dev-25；共享核 4096 + 桥 8770 attach 只读未重启）。**三值**：① 同帧（ghost→real，同现=0 / 空窗=0 帧、8.3/8.2ms ≤16.7ms / 替换 commit 同批增删 / `same-frame` 标记）= **已闭合**（r4/r5 两跑）；② 相位单调 + 单源（`idle→preparing→working→idle`；panel=chip 0/678 mismatch；`deriveRootPhase` 单调用点）= **已闭合**（t1/t2 两回合）；③ reload⇒working = **未闭合（红）**：自检过（timeOrigin 变 + navType=reload），但 post-reload `working` 为 stale 假阳性（窗口起点晚于核回合结束 **+5401.4ms**），且 reload 中断在飞回合（`bash`/`task` tool `interrupted`，trial1/3）⇒ 「reload 时回合仍在跑」前提不可构造。**红先证**：54 判据两跑，52 产品成立 + 2 产品红（均在 reload），判据缺陷 0。**资源**：avail 最低 11288MB；单 case ≤89.5s；dev 精确 PID 清理 PASS（5198/9358/23358 FREE，共享 owner 不变）。**未写产品代码 / public / cherry / git**。README + FINAL_ANALYSIS + RED_FIRST + FRAME_TABLES 同目录。
  - **2026-11-03 r9-fix（人类裁：收窄 reload 判据 + 修假 working）**：`test_reports/f27/w1/reload_fix_20261103/`。**根因**（实证，纠正 r8 的 busy-replay 归因）：`messageThunk.ts:1979` 历史快照拉取无条件 `setTopicLoading(true)` → `useClusterRootTurnActive.ts:37-38` → `ClusterTreeTrigger.tsx:822/907-912` → `rootPhase.ts:93-96`（r8 分支 `turnStartAtMs===null + rootTurnActive ⇒ working`）。**修复**（f27 自有模块，最小改动）：`deriveGeneratingForPhase` 收紧为 `runningChildren>0 || pendingIntents>0 || (rootTurnActive && turnStartAtMs !== null)`。**三值**：reload 假 working = **已闭合**（a/b 两跑 12s 窗 working=0/0；loading 帧 14/13 全落 idle；核 `/session/status={}`、b 跑尾 assistant `MessageAbortedError`；跨版本红先证 修前 11 帧/983.6ms vs 修后 0/0）；同帧 = **回归不回退**（coexist=0 / hole_frames=0 / empty_commits=0 / 同批替换；`hole_ms=50.1/16.8ms` 负载敏感项如实登记）；相位 = **回归不回退**（t1/t2 `idle→preparing→working→idle`，panel=chip 0 mismatch）。**通道 A**：module12 259/259 + tsc 0；cherry r9phase 7/7 + r9intent 15 / r9e2e 1 / ClusterTreeTrigger.test 22 / ClusterRootTurnActive 3。**闸门包**：根因层 `messageThunk.ts:1979` 拆分（G1）非 f27 写面，待授权；cherry 测试 `ClusterTreeTrigger.r9phase.test.tsx` 为列名外写（已在证据 README §6.1 登记）。**资源**：avail 起 13324MB / 运行 10526–10627MB；单 case <120s；dev 精确 PID 清理 PASS（共享 4096/8770/23333 owner 不变）。
  - **2026-11-03 收口准备 + GN-004 复审（append-only）**：`test_reports/f27/closeout_package.md`；GN-004 `ses_e5e5de775ffeUS6PZTbnwJ1Dsk` = **警示放行（CAUTION-PASS）**，无 SOFT_BLOCK。**三值**：**CP-V-Design = 条件性可闭合（未闭合）**（材料层 + ①②③ + live 已出证；待 Gate D 口径确认 + GN-004 落账 + ①′ 处置；G1/G2/G3 不在本门闭合面）；**CP-V-Value = 未闭合（前置未满足）**（B7 0/5 + V2a/V2b/V3/V4 未执行 + 人类 [V] 未取得）；**CP1~CP4 = 当前不可判定**（待重签；CP1 的 s0601 已由 cluster IPC 1.1.0 实落）；**CP5/CP6 = 未闭合**；**R9-1~R9-5 / F6 V10.3 = 未闭合**。**f27 支线 = 未闭合、不可终签**。**闸门包 A~H**：A G1/G2/G3 授权；B B7→R9 协同；C CP1~CP4 重签；D 同帧口径；E CP5/CP6；F cherry 列名外写追认；G 共享核 4096 两次失效定性；H R9 残余（含 R9-4 P0）。**未改产品 / public / cherry / git；未起 dev；未碰共享核 / 桥**。
- [ ] Task W1-f30 [P]：品牌与表现层统一（**[V] V5 品牌身份定稿门**；视觉一致段随 UI 支线收口）（**进行中**：R0 两叶完成 2026-10-17；R1 待 V5/V5c 裁决）　依赖 —
- [ ] Task W1-f31 [P]：架构审计与清理（**进行中**：B0 两叶完成 2026-10-17）　依赖 f23

### W2
- [ ] Task W2-f25：eureka 产品侧规划体系（**[V] V4 语义冻结门**）　依赖 f23　　**状态（2026-11-03）：K6 条件加载已落码（`words.md §6.1` 单段 + A 投影同段，A=B hash `4ED2DC3B…32DDA`；GN-004 复审警示放行；共享核 4096 新会话生效已验）；残余 = runtime 触发机械未落 + 通道 B 未执行 → V4 仍 `未闭合`**　**状态（2026-11-04）：K6 充分测试完成——35 窗口样本（真 GN-004 9 + 新/旧复刻各 13）正/负/强负全符合（正例 full_load 3/3+5/5+5/5；强负例基线实读且不加载 3/3/3）；但新/旧 L151 对照 **差异 0**，编辑因果 `当前不可判定`；证据 = `test_reports/f25/k6_full_test_20261103/README.md` + `checklist §十六` + `note §二十五`；K6 整体仍 `未闭合`（runtime + 通道 B + 消融残余）**
- [ ] Task W2-f26：模式与启闭体系（**[V] V3 契约冻结门**）　依赖 f23　**状态（2026-11-03 收口准备 rev.3）：f26 整体 = 未闭合、不可整支签收**——已闭合判据 C1/C6 无条件 + C4 条件闭合（口径 A 待 Q12 追认）（3/9）；C2/C5/C8/C9 未闭合（部分/拆条）；C3/C7 未闭合；WP 已闭合 5/10（WP4 仅叶级产出）；CP0/CP1 闭合（CP1 附 Q9：两条 V3 治理快照 `awaiting_human` 待人类裁决关闭），CP2 未闭合（就位），CP3~CP6 未闭合。**关键口径**：C3 `review_court_active=true` 为恒真回显、不作在岗证据；C5 的 chat 态能力面未成立（WP7 30/43 open），相位为集合、上下文未证序列连续；live 波次 C1 是“列表 schema 前置”，不是 f26-C1。证据/闸门包 = `test_reports/f26/closeout_package.md`（Q1–Q15）；GN-004 首轮 = 阻断（`ses_e5e4e9bb6ffeavmeCms8LXx0cV`）→ 复审/三轮 = 警示放行 / CAUTION-PASS（`ses_e5e449450ffescmjI30QaLJ057` / `ses_e5e38ced1ffeDPTjtwtz0tHBRT`），P0/P1 已处置
- [ ] Task W2-f28：能力融汇（**触核 → [V] V2 按支线授权门**）　依赖 f23（madoka 令牌在 f26 之后）
  - **2026-11-03 收口预审 rev.2（append-only）**：`test_reports/f28/closeout_package.md`（rev.2）+ `public_fingerprint_snapshot_20261103.json`。**f28 整体 `未闭合`、不可签收 `[V]f28-1`**；**无一条判据整条「已闭合」**：C3 = **未闭合（部分达成）**（真机 revert/unrevert/fork/title 200；compact 无 200 + `providerID/modelID` 缺口；生产 handler 裸转发未消费 capability bridge/keys；账本未落），C5 = **未闭合（三面呈现成立）**（数据链/agents/home 注入式成立；项集合一致性、reload 持久化、f29 对账缺），C1/C2/C4/C6/C8 = 未闭合，C7 public 半项 = 当前不可判定。**GN-004**：首轮 `阻断` → rev.2 `警示放行`（`task_id = ses_e5e5d6337ffed6elt5cQizdkcV`；可呈人类裁决，**不可签收**）。**闸门包 Q1–Q7 + 总体 A/B/C 待人类裁决**。**未起 dev；未碰共享核/桥/Cherry；未改 `public/`/cherry/`opencode/`/`modules/`；未 git。**

### W3 收口
- [ ] Task W3-f29：运行时配置体系（**触核 → [V] V2 门**）　依赖 f23、f25（madoka 令牌在 f28 之后）

---

## 三、双通道测试计划（回应 GN-004；`AGENTS.md §4.10/§4.13`）

> **原则**：任何支线的测试计划**必须同时含通道 A + 通道 B**；两通道全绿才进人类活测。**缺通道 B 设计 = 计划不完整。**

| 支线组 | 通道 A（过饱和机械化） | 通道 B（MDLT 机械活测：提示词注入 → 端到端行为链 → 逐环机判） | 台账/证据落点 |
|---|---|---|---|
| f23（AC范式全谱融汇迁移） | 一致性断言（rules/skill/prompt/格式 逐条对照）+ 静态断言 | 注入"接任务→三问结论一行"验证钩子生效 | `test_reports/f23/` |
| f24（全局测试套装） | 映射表覆盖断言 + 通道A 套装全跑 | 抽取黄金路径跑全局 MDLT 套件 | `test_reports/f24/` |
| f25（规划体系） | skill 加载/四锚模板/仪器静态断言 | 按钮注入"规划态指令"→ 产出四锚 → GN-004 拉起 | `test_reports/f25/` |
| f26（模式与启闭） | U7 契约测试 + 层级化组合矩阵（外层 madoka×内层档位） + 编排幂等 | 拨动开关 → 同会话退化/满血 → 上下文保持；狂奔下 GN-004 在岗 | `test_reports/f26/` |
| f27（集群树） | 树构建纯函数单测 + 性能基准（跟手帧率） | 注入多 subagent 委派 → 点开树 → 点进 → 终止 + 留言 | `test_reports/f27/` |
| f28（能力融汇） | 回滚/压缩/分叉契约 + 幂等断言 | 提示词驱动一次回滚/压缩/分叉 → 三处（机制/桥/渲染）一致 | `test_reports/f28/` |
| f29（运行时配置） | 探测/迁移/热加载/命名 静态 + 契约 | 工程根触发 `.eureka` init → 迁移多选；改 AGENTS/skill 后下一轮生效 | `test_reports/f29/` |
| f30（品牌与表现层） | 无 cherry 残留字符串静态断言 + i18n 校验 | 启动观察应用名/logo/更新源/观感一致 | `test_reports/f30/` |
| f31（架构审计） | 落位对账 + 无用功能引用扫描 | **通道 B 判定"不适用"＋理由**（静态审计，无提示词驱动行为链） | `test_reports/f31/` |

**红线纪律**：每案先做**器械自检**（观测动作发生性断言）+ **红先证**（两跑制）；不得以"UI 点选通过"代替行为系统活测（`AGENTS.md §4.13`）。

---

## 四、subagent 执行台账（`rules-0 §四-11`）

> 字段不可删减。`actual agent id` 未启动时保持"待回填（启动后填入真实拉起ID）"；禁止填状态描述。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| P1 规划期（9 支线四锚） | 支线并行 ×9 | `parallel-sub-agent` | 9×5 档（spec/topology/tasks/checklist/note） | 待回填（启动后填入真实拉起ID） | `.trae/specs/f2N-*/` | 本规划四锚（s5-finalization） | 待启动 |
| P2 活测清单 | 随 P1 | `parallel-sub-agent` | 9 份活测清单 | 待回填 | `.trae/specs/f2N-*/` | 本规划四锚 | 待启动 |
| P3 根目录活测总索引 | — | **主线程（非subagent）** | 根级活测总索引文档 | 主线程（非subagent） | 根级 | 本规划四锚 | 待启动 |
| P4 AGENTS.md 增补 | — | **主线程（非subagent）** | AGENTS.md topology.md 提醒条文 | 主线程（非subagent） | 根级 `AGENTS.md` | 现行 AGENTS.md | 待启动 |
| P5 锚点同步 | — | **主线程（非subagent）** | README/current-note 同步 | 主线程（非subagent） | 根级/current-note | 现行锚点 | 待启动 |
| W0-f23 | — | `general_purpose_task` | AC 范式全谱融汇迁移（rules/skill/prompt+格式） | 待回填 | `test_reports/f23/` | 双本/现行 29 skill | 待启动 |
| W1-f24/f27/f30/f31 | W1 组 | `parallel-sub-agent` | 各支线产物 | 按叶直派（9 叶真实 ID 见 `20261017_模块0_S5W1波次启动.md` §3.1；核 DB 验证 9/9） | `test_reports/f2N/` | 各支线回退点（topology §十） | 进行中（B0/R0 首批完成 2026-10-17） |
| W2-f25/f26/f28 | W2 组 | `parallel-sub-agent` | 各支线产物 | 待回填 | `test_reports/f2N/` | 各支线回退点 | 待启动（V3/V4/V2 门） |
| W3-f29 | — | `general_purpose_task` | 运行时配置体系 | 待回填 | `test_reports/f29/` | f14 E62 现状 | 待启动（V2 门） |
| GN-004 T1（本规划） | — | `GN-004` | 组织审查结论 | 缺失（主线程直接拉起 GN-004，未回填真实拉起 ID） | 本目录 | — | 已执行=警示放行（四审，无 HARD；见 checklist CP0） |
| GN-004 T2/T3（各波次/交付前） | — | `GN-004` | 检查点/交付前审查 | 待回填 | 本目录 | — | 待启动 |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径并保持台账可追溯。

> **别名映射（P2-10）**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`（rules-7-a K6）。本节 §四 历史行保留原文；**§七 起新增台账一律用 `general`**。

---

## 五、Task Dependencies（任务依赖）

- P2/P3/P4 依赖 P1（或与之并行，P3 主线程可先行）
- **W0-f23（AC 范式全谱融汇迁移）是 f24/f25/f26/f28/f29/f31 的前置**（f27 依赖已闭合支线；f30 独立）
- W1-f24（测试基线）应先于各支线落地验证
- f23 → f25 → f29；f23 → {f24,f26,f28,f31}；F18/F19/F20 → f27
- madoka 串行令牌：f26 → f28（f29 无 madoka 写面，不占该共享面）
- f30 视觉收敛段：依赖全部 UI 支线（f25/f26/f27/f28/f29）
- 分支级三段交接由各支线 `spec.md §交接状态` + `note.md` 承载（规划期以依赖+接口代偿）

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。备忘点 16（S5 压测暴露的机制问题）即通过本机制：见一个立一个新追加批支线。

---

## 七、S5 拓扑调优执行批（2026-11-01 人类裁决 D1=A / D2=A / D3=A / D4=A / D5=A / D6=A）

> 权威波次 = `topology.md §十五`；本节只落执行批次、台账与门。原 §二 W0–W3 保留为历史。

### 7.1 批次表

| 批次 | [P]组 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|---|
| **W0-GOV** | 串行 | P4 条文②③（`.eureka/**` 写白名单 + cherry 定向授权）+ s0401 闸门 + 人类确认 | 人类确认 | 授权条文 + 闸门记录 |
| **W0-CONTRACT** | 串行 | V3（f26 三档 s0601 MINOR）+ V4（f25 四锚格式 + `.eureka/` 六对标物目录约定）+ V2（f28/f29 核授权两 scope）决策包；**f26 v6 T1 复审** | 人类批量#1 | 决策包 + s0601 材料 + T1 复审结论 |
| **W0-INFRA** | 并行 | f27 CP-V 送 GN-004；f34 R2-4 离线；f36 W7 文书 + GN-004 T3 | CP-V = GN-004 + 人类 [V]（双闸门） | `test_reports/f27|f34|f36/` |
| **W0-PLAN** | 并行 | f25 A 批（P1/P2/P3/T1/C1/H1）；f26 WP0 准备 + WP4/WP6 gap audit；**f28 WP0 + WP2/3/4 早启（非核、不等 f26）**；f29 WP3 + E1/E6/E9/E10 设计 | 无（`.eureka`/设计；W0-GOV 放行后） | 各支线 `test_reports/f2N/` |
| **W0-F37** | 并行 | H-14b 分类（只读）；CH-HSG-2 草案；G-3 prompt 漂移登记 | 无 | `test_reports/f37/hsg/h14/b/**` |
| **W1-MODE** | M 车道 | f26 **WP4→WP1→WP2→WP3/5/6/7/9** → f28 **WP1**（madoka token）；f28 WP2/3/4 已在 W0 早启、继续 → WP5/6/7 | V3 签发；madoka token | 各支线证据 |
| **W1-PLAN** | P 车道 | f25 A/B/C/D 波 WP → f29 独立面（E1/E6/E9/E10 已早启）；f25 骨架后 f29 E2/E3/E5/E7/E8 | V4 签发；V2（触核段） | 各支线证据 |
| **W1-INFRA** | 侧车道 | f27 R9 V1→V4（B7 桥稳定证据后）；f34 T2/T3 同窗；f36 W6 另窗 | B7 稳定门 / 协同窗口 | R9 证据 + f34/f36 收口 |
| **W1-F37** | 侧车道 | H-14c/d/e（文档/校验/快照，非 cherry） | H-14b；CH-HSG-2 | `test_reports/f37/hsg/h14/**` |
| **W2-GATE** | 串行 | f26① / f25② / f27+f28③ / f29④ / f37 H-14f/W6；CP-V/CP5/CP6；**f26 WP8 六组合双通道**；G-3 对账闭合；f24 残余处置；f34/f36 三值登记 | 各支线达判据 | 坐签记录 + 残余登记 |
| **W3-TOTAL** | 串行 | **F37-SYS 软门检查点（W3 第一项）** → f24 残余处置（关闭或人类显式接受）→ f24-β → S5 GN-004 T3 → V6 | 全部前序；CH-HSG-2 先于 f24-β 或声明写路径未变 | 最终基线 + T3 |

### 7.2 执行台账（本批新增）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| R1 W1-β 侦察 | 侦察 | `general` | W1-β 残余盘点 | `ses_e6be27272ffe1NUdGK0kKOxywd` | `test_reports/s5_topology/r1_w1b_state.md` | — | 已完成 |
| R2 W2/W3 侦察 | 侦察 | `general` | W2/W3 就绪度 | `ses_e6be261c2ffeiLDCNTiYIql7fw` | `test_reports/s5_topology/r2_w2w3_state.md` | — | 已完成 |
| R3 F37 侦察 | 侦察 | `general` | F37 现状与剩余量 | `ses_e6be25108ffe8kzrnJGG2pVAue` | `test_reports/s5_topology/r3_f37_state.md` | — | 已完成 |
| R4 独立拓扑 | 侦察 | `general` | 替代拓扑方案 | `ses_e6be23d47ffe8p8Owyo8wNIQzL` | `test_reports/s5_topology/r4_alt_topologies.md` | — | 已完成 |
| GL-S5-GOV | W0 | `general` | P4 条文②③ + s0401 授权包 | `ses_e6b6643c4ffeIWoJq0rt1YCoPT` | `.trae/documents/20261101_模块0_W0_GOV_P4授权包.md` | 现行 AGENTS §4.1/4.2 | 已完成（批#1 全 A；P4 已落） |
| GL-S5-CONTRACT | W0 | `general` | V3/V4/V2 决策包 + f26 v6 T1 复审 | `ses_e6b6633d5ffesTYq22TI42F9HC` | `.trae/documents/20261101_模块0_W0_CONTRACT_V3V4V2决策包.md` | 现行契约 | 已完成（批#1 全 A；V3 未签发） |
| GL-S5-PLAN | W0 | `general` | f25/f29 设计批 | `ses_e6b6626cfffetWmgTP0zdCF33V` | `test_reports/f25/w0/`、`test_reports/f29/w0/` | 各支线回退点 | 已完成（设计层） |
| GL-S5-MODE | W0 | `general` | f26/f28 准备批 | `ses_e6b6619dfffeWf62JLSBaZUxSc` | `test_reports/f26/w0/`、`test_reports/f28/w0/` | 各支线回退点 | 已完成（非核准备） |
| GL-S5-INFRA | W0 | `general` | f27/f34/f36 收尾批 | `ses_e6b660e65ffeyukypuYocunNCf` | `test_reports/f27/w0/`、`f34/w0/`、`f36/w0/` | 各支线回退点 | 已完成（f27/f36 仍阻塞） |
| GL-S5-F37 | W0 | `general` | H-14b + CH 草案 | `ses_e6b6600cdffeLA6k2AVOcHin2k` | `test_reports/f37/hsg/h14/b/` | f37 topology §九 | 已完成（草案层） |
| GL-S5-W1-PLAN | W1 | `general` | f25 `.eureka` + f29 非核执行 | `ses_e697a148affexNWLzAaVbRK8Wc` | `test_reports/f25/w1/`、`f29/w1/` | 各支线回退点 | 已完成（W1-PLAN 首批；f25 P1/P2/P3/T1/H1/FC12 闭合，C1/H3/通道B 未闭合；f29 WP1/3/6 未闭合） |
| GL-S5-W1-MODE | W1 | `general` | f26/f28 执行（WP4 先行） | `ses_e697a2b98ffeBMqTP1Ng20uuZv` | `test_reports/f26/w1/`、`f28/w1/` | 各支线回退点 | 已完成（W1-MODE 首批；f26 WP1/2/4/5/6/7 通道A 绿，WP3/WP9 部分；f28 WP1/2/5/6/7 部分；C2/C3/C4/C5/C7 未闭合） |
| GL-S5-W1-INFRA | W1 | `general` | f34 条件式 + 集成前置 | `ses_e6979ef7fffedBMH2vjUJARSta` | `test_reports/{f27,f34,f36}/w1/` | 各支线回退点 | 已完成（离线批；f27 CP-V 拆分落锚、f34 live 前置、f36 T3 追认；均未闭合） |
| GL-S5-W1-F37 | W1 | `general` | 44 文档 + CH 签收材料 | `ses_e697a024cffeiC6m06O371mFzE` | `test_reports/f37/hsg/h14/{c,d,e}/` | f37 topology §九 | 已完成（H-14c 闭合；H-14d 机械面闭合/语义待裁；H-14e 机器面闭合）；**2026-11-03 双 CH 落位完成**（CH-HSG-2 6 契约 + CH-HSG-1 1.1.0 落 public；manifest gen 232；H-14 44/44 public 口径 PASS）；**同日旧扁平 1.0.0 已清理**（双源隐患消除；post 复验全绿） |
| **F37 双 CH 落位 P2（Geass）** | W1 | `Geass` | `public/schema/anchor/` 6 文件 + CHANGELOG（CH-HSG-2） | `ses_e614f54eaffeFUus3tp1wW9gcI` | `test_reports/f37/hsg/landing/run_20261103/` | 删 6 文件 + 撤 CHANGELOG（ch2 ROLLBACK） | 已完成（6/6 byte-identical；validate PASS） |
| **F37 双 CH 落位 P3（Geass）** | W1 | `Geass` | `public/schema/governance_event_log/` 1.1.0 + CHANGELOG（CH-HSG-1） | `ses_e614be695ffe9XoNHpLBG810qE` | `test_reports/f37/hsg/landing/run_20261103/` | 删 schema 目录 + 撤 CHANGELOG（ch1 ROLLBACK） | 已完成（sha 1b9dfcdf；4/4+7/7；ledger 10338/10338） |
| **F37 旧扁平契约清理（Geass）** | W1 | `Geass` | 删除 `public/schema/governance_event_log.schema.json`（1.0.0）+ CHANGELOG 移除条目 | `ses_e60bb0ff9ffeZIVl4vJ9SUAZ6v` | `test_reports/f37/hsg/landing/flat_removal_20261103/` | 证据副本 `test_reports/f21/r10/w10_2/red_env/public/schema/governance_event_log.schema.json`（sha256 `8492736f…`）复原 + 撤 CHANGELOG 条目 | 已完成（旧文件不存在；CHANGELOG 纯追加；manifest/B7/U1 strict/H-14 post 复验全绿） |
| GL-S5-GATE | W3 | `general` | **F37-SYS 软门 → f24-β → T3** | 待回填 | `test_reports/f24/beta/` | 现行基线 | 待启动 |
| Geass（V3 契约） | W1 | `Geass` | V3 A/B/C/D 四文件落地 + 自校验 | `ses_e698a89ddffeB19982hePo5cQd` | `test_reports/f26/wp0_contract/**` | 改前字节快照 | 已完成（schema/pyi/CHANGELOG 1.1.0 + presets.json 1.0.0；自校验 38 项 PASS） |
| 集成叶（cherry token） | W1 | `general` | 现状审计 + 哈希留痕 + alias/AgentNavbar 单写合并 | `ses_e6979e20fffeICbMthgJTdNtax` | `test_reports/s5_topology/cherry_token/` | 现行构建配置 | 已完成（审计/基线/合并协议闭合；零代码改动；typecheck 仅剩既有 2+1 错误） |
| **f29 WP2 三案复跑 + CP2/CP4** | W1（f29 车道） | `general`（本执行叶由上层拉起） | ①case-2 复跑 38/38；②case-1/3 回归；③CP2 WP2/FC2 GN-004；④CP4 GN-004 | `ses_e6195c5acffeQESaWPrhJ56iiw`；CP2 GN-004 = `ses_e60bc958bffeXHD54vBV8BnTy5` | `test_reports/f29/w2/case2_rerun_20261103/`、`test_reports/f29/cp2_{review_package,gn004_result}.md`、`test_reports/f29/cp4_gn004_result.md` | dev-22 已清理；共享面未重启 | 三案 38/38；**WP2/FC2 = `已闭合`（人类 2026-11-03 签收）**；CP2 = `未闭合`（WP7/WP8 未启动）；CP4 = `未闭合`（**B-1 已随 WP2/FC2 签收消除**；唯一门 = B-2 人类收口 + 已登记 W 项）；f29 = `未闭合` |

> **f29 行状态补充（2026-11-03）**：WP2 三案（case-1/2/3）真实回合均 **38/38 PASS**，case-2 的 B8「选择面即写面」生效（无未登记 `topology.md/checklist.md/settings.json`）；器械自检与红先证齐备。CP4 GN-004 独立审查（`ses_e6181a8f5ffetEfXBQ87oCp3Ox`）= **A1–A12 通过 / CP4 不得收口**（阻断 B-1 WP5→WP2 依赖口径、B-2 人类收口未发生）；全文与处置 → `test_reports/f29/cp4_gn004_result.md`。**本行不改变 f29/CP4 三值。**

> **f29 CP2（WP2/FC2）补充（2026-11-03）**：CP2 送审包 = `test_reports/f29/cp2_review_package.md`；GN-004 实拉 `task_id = ses_e60bc958bffeXHD54vBV8BnTy5`，结论 = **A1–A12 全通过 / CAUTION-PASS / 无阻断**，**WP2/FC2 建议 `已闭合`（待人类签收）**；**CP2 保持 `未闭合`**（WP7/WP8 未启动）；CP4 保持 `未闭合`（B-1 的 WP2 前置可随签收消除，B-2/W-1~W-5 仍待人类）；f29 仍 `未闭合`。全文 → `test_reports/f29/cp2_gn004_result.md`；f29 锚点更正 → `checklist §二十四` / `note §二十二` / `tasks v18`。**本叶不代签。**

> **f29 CP4 收口准备补充（2026-11-03）**：人类已签收 **WP2/FC2 = `已闭合`**（H-1=A；H-3=A 为对齐 `cp2_gn004_result.md §5` 的**推论标注**）→ **CP4 B-1 消除**（`{WP2,WP4}→WP5` 前置**事后满足**，不重划）。更新包 = `test_reports/f29/cp4_final_package.md`（旧包原样保留）；W-1 台账更正 / W-5 时点更正 / W-2~W-4 已登记边界（W-4 = 未补五态读回）。GN-004 复核：`test_reports/f29/cp4_final_gn004_result.md`（首轮 `ses_e5e6fb201ffeembpdpRu3fIxy5` + 次轮 `ses_e5e683733ffeU3zqH4xIRcqKqP`）= **CAUTION-PASS**（首轮 SB-B 已修；次轮无 SB-B，残留 W-a~W-d 已修）；B-1 已消除、A1–A12 不回归 → 修正后仅剩 B-2。签收材料 = `test_reports/f29/cp4_signoff_sheet.md`；**CP4 仍 `未闭合`，本叶不代签**。f29 锚点 → `checklist §二十五` / `note §二十三` / `tasks v19`。

| **GL-UI（f26+f28 组）** | W1（UI 活测组） | `general` | f26 live 前置 + C3/C4/C5 + f28 C3/C4/C5 | `ses_e6195de06ffeizky7JXQk1lYkz` | `test_reports/f26/w1/ui_live_20261103/`、`test_reports/f28/w1/ui_live_20261103/` | dev-25 已清理；共享面未重启 | 已完成（**live 波次 C1 = 列表 schema 前置已解除**；f26 **C4 条件闭合（口径 A 待 Q12 追认）**、**C5 仅 UI 相位面成立（能力面未成立）**、**C3 = 字段级未闭合**；f26-C1 另见 `wp1_contract/`。f28 C4-a/C4-d 闭合，C4-b/C4-c 产品红=cherry id 前缀（后续 f28 修复叶已闭合），C5-a/b 数据源不可达） |
| **f34 T3 严格复跑** | W1（f34 车道） | `general` | T3-1 逐层计量 + T3-2 delivered/零裸父 + T3-4 回归 | `ses_e6195d1b9ffeVK6H3XT3vyEv5D` | `test_reports/f34/w1/t3_strict_20261103/` | 未改 cherry；共享面未重启 | 已完成（T3-1 离线判据闭合；live 样本 layer1=0 未闭合；T3-2 成立；T3-4 绿） |
| **f28 id 归一修复** | W1（f28 修复叶） | `general` | revert/fork id 归一 + 复测 + f26 回归 | `ses_e61793fc7ffezJaCZLMrI18MoV` | `test_reports/f28/w1/ui_fix_20261103/` | 改前字节备份 + `cherry pre/post` 哈希 | 已完成（C4-b/C4-c 闭合，桥 200；C5 待写面裁决） |
| **f34 逐层 live 样本** | W1（f34 live 叶） | `general` | 构造 layer0/layer1 均挂起样本 + 严格 T3-1 复算 | `ses_e617931b5ffeZR2WxVVbBbS68X` | `test_reports/f34/w1/t3_live_layered_20261103/` | 共享面未重启；guard 精确停 | 已完成（T3-1 严格闭合 A/C 双读法；T3-2 闭合；T3-4 回归绿） |
| **f25 K6 条件加载落码** | W1（f25 叶） | `general` | words.md §6.1 单段 + 投影同步 + GN-004 + 新会话验证 | `ses_e60bed207ffe5dfz3XU5ds6UQs` | `test_reports/f25/w1/t2_*`、`20261103_模块0_f25_K6条件加载落码.md` | 改前 SHA `25005545…` | 已完成（落码面闭合；K6 整体仍含 runtime/通道B 残余；V4 未闭合） |
| **f29 CP2 收口审查** | W1（f29 叶） | `general` | CP2 送审包 + GN-004（真拉 `ses_e60bc958bffeXHD54vBV8BnTy5`） | `ses_e60bec6c3ffeguePtPDJjQrPIN` | `test_reports/f29/cp2_review_package.md`、`cp2_gn004_result.md` | 不起 dev；共享面未动 | 已完成（GN-004 警示放行；WP2/FC2 建议闭合待人类签收；CP2 因 WP7/WP8 未开始仍未闭合） |
| **F37 扁平 1.0.0 删除** | W1（F37 叶） | `general` | Geass 删除旧扁平 + CHANGELOG + 复验 | `ses_e60beba87ffeLmZR8CmyW01cVD` | `test_reports/f37/hsg/landing/flat_removal_20261103/` | Geass `ses_e60bb0ff9ffeZIVl4vJ9SUAZ6v` | 已完成（2010 双源消除；manifest/B7/U1/H-14 全绿；222 tests passed） |
| **f28 C5 接线** | W1（f28 叶） | `general` | Topics 数据链/呈现链（home） | `ses_e60b545b5ffed4q2cBAnpfxA18` | `test_reports/f28/w1/c5_wire_20261103/` | dev-25 已清理；共享面未动 | 已完成（home 面闭合；agents 页最后一跳需 `SessionItem.tsx` 授权） |
| **f34 T3-4 同样本 record** | W1（f34 叶） | `general` | main-action 路径逐层样本 + M13 归因 record | `ses_e60b5378fffeXLrIQTGoU4QfzP` | `test_reports/f34/w1/t3_record_20261103/` | dev-26 已清理；guard 31364 精确停 | 已完成（T3-4 闭合、mismatch=false、四路同帧；T3-1/T3-2 同样本成立） |
| **f27 r8 live 复测** | W1（f27 叶） | `general` | 同帧/相位/reload 三项 live | `ses_e609d4abfffeIRGxyxPLTXTXyW` | `test_reports/f27/w1/live_r8_20261103/` | dev-25 已清理；共享面未动 | 已完成（同帧/相位闭合；reload⇒working 产品红：reload 中断在飞回合 + 0.9s 假 working，待人类裁语义） |
| **f27 reload 假 working 修复** | W1（f27 叶） | `general` | rootPhase 收紧 + 判据收窄 + live | `ses_e60857efbffek4ptpSneSvy6QI` | `test_reports/f27/w1/reload_fix_20261103/` | dev-25 已清理；根因层 G1/G2 闸门包 | 已完成（reload 闭合：557/494 帧全 idle、fake=0；同帧/相位回归绿） |
| **f28 C5 agents 徽标** | W1（f28 叶） | `general` | SessionItem 徽标接线 + live | `ses_e5e728e8effeVPHR7d9Rztb4cU` | `test_reports/f28/w1/c5_agents_20261103/` | dev-25 已清理；共享面未动 | 已完成（C5 三面闭合：数据链/home/agents；revert→fork 两态、仅活动行） |
| **f29 CP4 收口准备** | W1（f29 叶） | `general` | B-1 消除 + W 项处置 + GN-004 复核 + 签收单 | `ses_e5e7282d8ffePIGOc1kbM9ktXt` | `test_reports/f29/cp4_signoff_sheet.md`、`cp4_final_gn004_result.md` | 不起 dev；共享面未动 | 已完成（仅剩 B-2 人类签收；W-2/W-3/W-4 已登记） |
| **f28 收口预审** | W1（f28 叶） | `general` | C1–C8 三值 + GN-004 + 闸门包 | `ses_e5e612110ffeSi6aIU4vm50H1Y` | `test_reports/f28/closeout_package.md` | GN-004 首轮阻断已修（rev.2 警示放行） | 已完成（f28 不可签收；Q1–Q7 待裁） |
| **f27 收口预审** | W1（f27 叶） | `general` | CP-V-Design/Value + GN-004 + 闸门包 | `ses_e5e6118f2fferZB2dOf8NKntAx` | `test_reports/f27/closeout_package.md` | GN-004 警示放行 | 已完成（f27 不可签收；A–H 待裁） |
| **f34 收口预审** | W1（f34 叶） | `general` | T1–T8/C-f34 三值 + GN-004 + 闸门包 | `ses_e5e520ae9ffesQAWzaROQEqFmP` | `test_reports/f34/closeout_package.md` | GN-004 首轮阻断已修（警示放行） | 已完成（T2+T3 子集可签；支线总闭合未达） |
| **f26 收口预审** | W1（f26 叶） | `general` | C1–C9/WP0–9/CP0–6 三值 + GN-004 + 闸门包 | `ses_e5e5204a2ffeFnmh8olM1LZ9m7` | `test_reports/f26/closeout_package.md` | GN-004 三轮（最终警示放行） | 已完成（f26 不可整支签收；Q1–Q15 待裁） |
| **元纪律 §十二 + 仪式 skill** | W1（组级） | `general` | rules-7-a/b（两份活性，无索引，四位置）+ G0-meta-discipline-ritual + 角色责任 + 3 refs（四位置）+ 证伪 + GN-004 | `ses_e5c6e3229ffeyfvd3wdrd5CeXS` | `.trae/documents/meta-discipline-ritual_20261104/`（目录名历史保留） | 改前快照 + s0401 | 已完成（改名/清理；结构事件；拓扑前提；结构拆分；2026-11-04 删除索引 + a/b AC 范式 + skill 角色责任/两条动作门，四位置同步，第 9 轮警示放行；运行时召回待人类活测） |
| **f28 C4-b/C4-c 修复叶** | W1（f28 车道；承接 GL-UI 回执） | `general`（本叶由上层拉起，task_id 由拉起方捕获回填） | 渲染层 message id 归一（`round_`→`msg`）+ live 复测 + 红先证 | 由拉起方从 `task` 结果捕获回填（本叶不自报） | `test_reports/f28/w1/ui_fix_20261103/`、`.trae/documents/20261103_模块8_f28回滚分叉id归一修复.md` | `pre/useMessageOperations.ts` 覆盖回滚 | 已完成（**C4-b/C4-c 本次复测闭合**：revert/fork 桥 200 + `msg*`；C4-d 门控保持；C5-a/C5-b 未闭合不变） |
| **f28 C5 接线叶** | W1（f28 车道；承接 C5 写面裁决） | `general`（本叶由上层拉起，task_id 由拉起方捕获回填） | Topics 状态数据链（useTopicState + metadata 投影 + Tabs/TopicsTab 透传）+ 双通道 | 由拉起方从 `task` 结果捕获回填（本叶不自报） | `test_reports/f28/w1/c5_wire_20261103/`、`.trae/documents/20261103_模块8_f28Topics状态数据链接线.md` | `pre/` 覆盖回滚 | 已完成（C5 数据链/呈现链闭合；agents 页 anchor=0 结构阻塞，需授权 `SessionItem.tsx`） |
| f28 clean2（2026-11-04） | S5 W1 | **C3 机器面达成**（生产桥消费全量路由表 + 12 能力覆盖 + 真机 200/403）；**C6 fork 子项达成**（真实 UI 头取证 + 同 key 同 child + 旧桥两 child 红先证）；**C8 本支线通道 B/回退达成**（渲染面 MDLT + 回退演练修正 verdict=true）；C1/C2/C4/C5/C6 残余/C7 未闭合；**f28 不可签收**。证据 `test_reports/f28/w1/clean2_20261103/`；待人类 Q1–Q6 / GN-004 T3。 |
| **f34 T3 live 逐层样本** | W1（f34 车道） | `general` | 构造 depth2 target + layer1 双挂起的真实核样本；逐层计数 + T3-2 + T3-4 回归 | 由拉起方从 `task` 结果捕获回填（本叶不自报） | `test_reports/f34/w1/t3_live_layered_20261103/` | 未改 cherry/public；共享核 4096 未重启；未碰 Cherry 23333 | 已完成：T3-1 strict `[0,1]` 每层 meets_min=true（layer0=2 / layer1=4；layer1 terminated_sessions=2）；T3-2 delivered 3/3、fallback=0；T3-4 回归全绿（新样本 kernel-direct 无 attribution record ⇒ evaluable=false，不冒充绿） |
| **f34 收口准备 + GN-004** | W1（f34 车道） | 主线程内联（非 subagent） | 三值汇总 + 收口包 + GN-004 首轮/复审 + 四锚 append | 由拉起方捕获回填（本叶不自报） | `test_reports/f34/closeout_package.md`、`gn004_closeout_result.md`、`closeout_gate_package.md` | 未起 dev / 未碰共享面 / 未改产品代码 | 已完成（**首轮 GN-004 = 阻断** → 修正 P0-1/P1-1~P1-9 → 复审见回执）：**W1 同窗仅 T2 + T3-1/T3-2/T3-4 可条件签收**；**T1/T8 移出同窗（历史旧证据）**；**C-f34-3/C-f34-4 未达成、CP-f34-2/final 未闭合 ⇒ f34 支线总闭合不成立**；T3-5 待人类裁（N6/N7/N13）；C-f34-5 由四锚 append 闭合 |

> **2026-11-01 W1 派发中断登记**：W1-PLAN / W1-F37 / W1-INFRA / 集成叶 4 个 task（以及随后单发的 f25）派发时全部返回 `Task cancelled`（网络中断），**无 `task_id`、无结果**；W1-MODE 未派发（V3 未签发）。续接时重新派发，**不复用不存在的 `task_id`**；**按 `topology §15.2/§15.4` 原并行宽度执行，网络事件不降并发、不串行化、不缩减车道。**

> **2026-11-03 GL-S5-W1-MODE UI ?????dev-25 / offset 25 ? lane?f26+f28 ???**?
> - f26?**C1 ???**??? schema ???? + eureka ?????/ **C3 ??????**??? `review_court_active=true`?/ **C4 ???**?sage ?? compact?command?madness ???sage `summarize=403`?/ **C5 ???**?leave `leaving?searching?to-chatbox?idle`?enter `engaging?arriving?idle`???? UI???????????????? 500???/???? + `error` ?? 0.9s?
> - f28?**C4-a/C4-d ???**????? + ??????**C4-b/C4-c ????????**??UI ?? revert/fork ? `round_msg_*`???? `msg*`???? 502?????? `msg_*` ? 200????????? id ????**C5-a/C5-b ???**??agents ?? Topics ??`data-eureka-topic-state` ? 0?`Tabs/index.tsx` ?? `getSessionState`??
> - ???`test_reports/f26/w1/ui_live_20261103/` + `test_reports/f28/w1/ui_live_20261103/`???? RED=5 AssertionError / GREEN judge 11 PASS + product red 3??? `dev25_r8_cleanup.json`????/? owner ????
> - fixture ??????????agents.db `updated_at` ????ISO?dev-25 `proxyMode: system?none`????? 127.0.0.1:7890 ??????? fetch ?????

> **f28 C4-b/C4-c 修复回执（2026-11-03，修复叶）**：根因 = 渲染层回合键 `round_msg_*` 直传核（核要求 `msg*`）→ 桥 502。修复 = `useMessageOperations.ts` 新增 `toKernelMessageId()` 并在 `revert`/`fork` 回调归一（UI state / 展示 id 不变；`MessageMenubar.tsx` 未改）。live（dev-25 / offset 25；共享核 4096 + 桥 8770 attach 未重启）：revert/fork 均 **200**，请求体 `msg_*` 且命中核消息集；fresh sage 菜单 `[revert,fork]` + summarize **403**（C4-d 保持）；f26 三档抽验未破坏。两跑：RED 6 AssertionError / GREEN 21/21 PASS。证据 → `test_reports/f28/w1/ui_fix_20261103/`（README/`f28_fix_live.json`/`sage_gating.json`/`check_fix.py`/`diff.patch`/`dev25_cleanup.json`）。**C5-a/C5-b（Topics）仍未闭合**：`Tabs/index.tsx:123-128` 未传 `getSessionState`、`TopicsTab.tsx:1-18` 未透传、`Topics.tsx:72-82/612/679-684` 输入恒 undefined；写面不在 H 组，保持未闭合。

### 7.3 门与红线

- **人类批量#1**：V3 + V4 + V2 一次批；未签发前，W1 不启动对应车道。
- **F37-SYS 软门**：**W8 机器收口门前段**（f24-β 与 S5 T3 之前；**仍在人类活测前**）机判检查点（§十七 波次；原文保真 = 「W3 第一项」）；判据见 `checklist.md` CP6b（44 文档 = 30 closure + 13 evidence + 1 deferred；coverage ≥43/44 且每 family ≥1；须含反事实红先证）。红/不可判 ⇒ C7/C8 显式登记残余，不压 V6。
- **C2b 顺序**：`CH-HSG-2` 若晚于 f24-β 落地，f24-β 冻结自动失效并须复跑；或 CH-HSG-2 先于 f24-β。二者不得静默并存。
- **f24-β 边界（已裁 A，从严；D9/D11）**：f24-β 的“S5 全部支线”**已裁 = A（从严，含 f33–f37，只锁范围不触发）**（2026-11-07；见 §7.21）；**只锁范围**，不得据此触发 f24-β；不得静默缩窄。**〔原文保真·已 supersede〕** 原口径：「待 D9/D11：须在触发前由人类显式裁定；未裁定前按“含 f33–f37 的 S5 相关支线”从严理解」。
- **cherry token**：alias/AgentNavbar 由集成叶单写；f27/f37 只交片段；后到覆盖即视为违规。
- **live**：单实例、单窗口、≤5min/案；共享核/桥不动或协同重启。
- **不设“最小可交付”中间态**：各支线按完整闭合判据推进。
- **人类批#1（2026-11-01）**：**全 A 已批准**（P4 全批，含 C13 回溯登记 / C14 纳入本批；V3-1~10；V4-1~4；V2-1~5；附加 A/B）。P4 已落 `AGENTS.md`（SHA256 `67232CA6D0BD6071464D92B1974940A2C970E2AADFDFD9CDBF4F5F291A317F22`）；**V3 首次连接失败、重试已受理（`awaiting_human`，`s5-v3-f26-three-tier-20261101-r2`）、未签发**；**W1-PLAN / W1-F37 / W1-INFRA / 集成叶 + f25 派发因网络中断全部取消（无 task_id/无结果）；〔历史口径 2026-11-01，原文保留〕W1-MODE 未启动。网络中断不改变拓扑；续接按 `§15.2/§15.4` 原并行宽度重派，不降并发。**
- **P4-③ 待补列（2026-11-01）**：f26 WP6 写面 `R/components/Eureka/MadokaSwitch.tsx` + `R/hooks/useMadokaMode.ts` **未在 C 组列名**；补列前 WP6 不得写；W1-MODE 先做 WP4 等 C 组列名文件。**已由批#2 补列（含 `useEurekaEngage.ts`）；`madokaCore.ts` / `Sidebar.tsx` 仍不授权。**

### 7.4 嵌套叶 task_id 登记（W1 首批，2026-11-01；链式登记）

> 由各 group lead 回填、主线程逐字抄录（rules-7-a §七 K5）。续接任一节点用该节点 `task_id`。

| 车道 | 叶 | subagent_type | actual agent id | 产物落点 |
|---|---|---|---|---|
| W1-MODE | f26 WP1 | `general` | `ses_e6958aa3effePAbV2xtT5BRwl2` | `test_reports/f26/wp1_contract/` |
| W1-MODE | f26 WP3+WP9 | `general` | `ses_e695842d0ffeR62zy5BPGz9OWh` | `test_reports/f26/wp3_compaction/`、`wp9_command/` |
| W1-MODE | f26 WP4 | `general` | `ses_e695873b4ffeffl8VUkIhJ4BAV` | `test_reports/f26/wp4_toggle/` |
| W1-MODE | f26 WP5 | `general` | `ses_e68538004ffetdR2IaJAmTTnBw` | `test_reports/f26/wp5_mode_ui/` |
| W1-MODE | f26 WP6+WP7 | `general` | `ses_e685357b8ffeBZamvY1gd7t1ti` | `test_reports/f26/wp6_toggle/`、`wp7_capability/` |
| W1-MODE | f28 WP2+WP3 | `general` | `ses_e6788b29dffeOSrIcZ2B9DaS9Q` | `test_reports/f28/` |
| W1-PLAN | f25 A 批 | `general` | `ses_e696148dcffe8VX0Bq6uthCdJS` | `test_reports/f25/w1/` |
| W1-PLAN | f25 B 批 | `general` | `ses_e677d1747ffeLkKQAsJbUv75ps` | `test_reports/f25/w1/` |
| W1-PLAN | f29 WP1 | `general` | `ses_e6961220dffeBeMn1fhHSiqJAE` | `test_reports/f29/w1/` |
| W1-PLAN | f29 WP3+WP6 | `general` | `ses_e696101e7ffesJ5EOs4mDeZEmk` | `test_reports/f29/w1/` |
| W1-F37 | H-14c g1 | `general` | `ses_e68cbc554ffeNcvhbG3Jg1XG32` | `test_reports/f37/hsg/h14/c/g1/` |
| W1-F37 | H-14c g2 | `general` | `ses_e68cbb478ffeaRBgUsUSDRH2rd` | `.../c/g2/` |
| W1-F37 | H-14c g3 | `general` | `ses_e68cba404ffexuM6rKONjKFwtZ` | `.../c/g3/` |
| W1-F37 | H-14c g4 | `general` | `ses_e68cb938affeh69pLDXBRnJf1Y` | `.../c/g4/` |
| W1-F37 | H-14d d1 | `general` | `ses_e6838c0c8ffeV3NEoPB5owmNkz` | `.../d/d1/` |
| W1-F37 | H-14d d2 | `general` | `ses_e68389e49ffevszogKN6A4i4T7` | `.../d/d2/` |
| W1-F37 | H-14e builder | `general` | `ses_e6722807effeyx1qVu9mRXccdQ` | `.../e/sample/` |
| W1-F37 | H-14e verifier | `general` | `ses_e66cc8808ffemHLQxIpyXHZgXa` | `.../e/verify/` |
| W1-INFRA | f27 CP-V 拆分 | `general` | `ses_e696608f2ffeNs8F4OHebbMn1O` | `test_reports/f27/w1/` |
| W1-INFRA | f34 live 前置 | `general` | `ses_e6965c9bcffer6ZJmnr0ndYrFh` | `test_reports/f34/w1/` |
| W1-INFRA | f36 T3 追认 | `general` | `ses_e6965881bffe2HRG47fyk12zJr` | `test_reports/f36/w1/` |
| W1-INFRA | f27 叶内 GN-004 | `GN-004` | `ses_e68d29ee2ffeYjgQ09LCcxAcMD` | `test_reports/f27/w1/`（阻断，已修正待复审） |

> **主线程直派**：Geass V3 契约写入（`ses_e698a89ddffeB19982hePo5cQd`，治理代理，非 general）；f26 WP2 / f28 WP1/WP5-7 由 MODE lead 内联执行。

### 7.5 W1 第二~六轮嵌套叶登记（2026-11-02~03；链式登记，逐字）

> 仅登记新拉起节点；续接用对应 `task_id`。

| 车道 | 轮次 | 节点 | task_id |
|---|---|---|---|
| PLAN | R2 | f29 WP1 / f29 WP6 / f25 H3 / f25 离线 / f29 WP2+WP5 | `ses_e63d31696ffe029uRiNbCiiywh` / `ses_e63d303f3ffeOAIQ7prEFCi1cN` / `ses_e63c26a02ffegegRRe3JAdVhHZ` / `ses_e63c2540fffeHsx3SP0Rqk1wq4` / `ses_e63c24171ffeDaJqtmjzYkhax5` |
| MODE | R2 | f28 WP3 / f28 WP4 | `ses_e63ce12edffeurGEbEclQUHe2n` / `ses_e63cdff17ffeSbEki1LAt9gug8` |
| MODE | R3 | GN-004 设计档 | `ses_e634dbfb2ffehMB3Unjq5tAvTb` |
| PLAN | R3 | f25 离线批 | `ses_e63353ed2ffeHCDqsT1ZlnAP3v` |
| INFRA | R2 | f27 落裁 / f27 Design 补齐 / 修正 / GN-004 一 / GN-004 二 / f34+f36 窗口 | `ses_e63d2d787ffe3SDtXNFaHIfneg` / `ses_e63c3b485ffewfVKAQak4Jiv1T` / `ses_e63905e2cffeesGO6oGIyXK6cF` / `ses_e639e2c2effeZIEbD6VxoJSoju` / `ses_e6373a71fffenL9y0Iq8HMfOc6` / `ses_e63d2aed8ffeUc2GdsIt44RyCK` |
| INFRA | R3 | f27 r3 实现 / f34 窗口 / r3 复审 / r3b 修正 / r3b 复审 | `ses_e634b9515ffegmh4lrETGrLQhF` / `ses_e634abd0effe092bCM52TxoP71` / `ses_e6324fa5cffe5A63rQt3Oo0jzk` / `ses_e63184aa9ffelnKETkLEv6hBD8` / `ses_e6308b75fffev6qene3dSOti2N` |
| PLAN | R4 | V2b+WP4 / f25 T2+T3 / WP2 脚本 | `ses_e62ff0ff1ffe3KRsu2BSiX0xjM` / `ses_e62fefa59ffenuKj4GN3AQvNnJ` / `ses_e62fee757ffejCSPpu3yNU5way` |
| INFRA | R4 | f27 r4 实现 / f34 T3-5 调查 / r4 复审 / r4b 修正 / r4b 复审 | `ses_e62ff9eb9ffecD26Haw2sCo5xq` / `ses_e62ff7665ffe26dxbcw9IJSHgy` / `ses_e62f4246dffe3644p2Mt4Gkh7c` / `ses_e62edc7b1ffeWEAsI2vqYjJPz0` / `ses_e62e590e5ffeTr8dLDn0J2y7T5` |
| PLAN | R5 | WP4 启动侧+通道B / WP2 首跑 / WP2 复跑 | `ses_e62defb1cffem9qGi0Iw7CXqW0` / `ses_e62deea0cffe95BxaJGjOIlq48` / `ses_e62ca2873ffedU1acg76k8wOXm` |
| INFRA | R5 | f27 live / f34 T2/T3 重试 / f27 live 复审 / f34 T2 复审 | `ses_e62df69ddffeNDr1WRI7tdqV8E` / `ses_e62cc7bf3ffe0kVLXqHYP2pdkl` / `ses_e62cc5e00ffetm5pbO0chWBm1M` / `ses_e62a5bb8cffeEAA3cVceI1HU5p` |
| PLAN | R6 | f25 续项 / WP2 case-1 复跑 | `ses_e628f72fdffe492AISX9Hglqlo` / `ses_e6284ff8effe1ZPJ6mP7ClPPXO` |
| INFRA | R6 | f27 r5 产品修 / f34 三项修复 / f34 live / f27 r5 复审 | `ses_e6290ff06ffeZlClT3C9hRuK0m` / `ses_e6290ddc1ffekGx3gEAVyzYGr7` / `ses_e627d5c47ffeRs7rqbY2pyxFOo` / `ses_e627d3c0bffe0Z69aNHhrEFBG4` |
| PLAN | R7 | WP4 消费侧 / f25 续项 / WP2 三案 | `ses_e6267313dffe0z8rjh0LaY9dGa` / `ses_e626722b0ffe9fKkQ5Q8DHndxG` / `ses_e62671439ffeCIjy1iDCriaezg` |
| INFRA | R7 | f27 r6 实现 / f34 映射修复 / live 合窗 / f27 r6 复审 / f34 复审 | `ses_e6267192affedWPSkE11ot8PVV` / `ses_e6266fe4effe775fd16q3MNBNC` / `ses_e623ebd13ffeZrsEKMjZ6SmxHZ` / `ses_e622ae21affevs3NbtiOwSZVBC` / `ses_e622ac977ffeu3XxtSxCCLynZb` |
| F37 | R7 | CH-HSG-1 迁移 GN-004 三审 | `ses_e62667d4bffegZxrClFa8QQ2e5` |
| PLAN | R8 | D-WP2-9+器械 / D-WP4-1 / f25 续项 | `ses_e6216c5c0ffe5XzSL5BXTBo0WR` / `ses_e6216b403ffeTpz09ItB7vXhQq` / `ses_e6216a6efffeHJBGVEHcUYQ3qP` |
| INFRA | R8 | f27 r7 实现 / f34 归因收口 / live 合窗 / f34 复审 / f27 r7 复审 | `ses_e6216f66fffebPR66Bujrhwe6Z` / `ses_e6216cfedffeEoZ8uU46T8RfDw` / `ses_e61f5e425ffeBEuNLGM6iKj4H2` / `ses_e61d78869ffe7MhRRi5rm15nPK` / `ses_e61d76c4effepumx3uPsljRIVp` |
| INFRA | R9 | f34 T3 严格口径（T3-1 逐层每层 ≥2 证据 + T3-2 delivered/零裸父消息/禁 fallback + T3-4 回归） | 由拉起方从 `task` 结果捕获回填（本叶不自报）；证据 `test_reports/f34/w1/t3_strict_20261103/` |
| INFRA | R9b | f34 T3 live 逐层样本（真实核 depth2 target + layer1 双挂起；guard kernel-direct；逐层计数/两跑/自检/回归） | 由拉起方从 `task` 结果捕获回填（本叶不自报）；证据 `test_reports/f34/w1/t3_live_layered_20261103/` |





### 7.6 2026-11-04 f34「做干净」叶（append-only）

| 车道 | 轮次 | 节点 | task_id | 证据 / 结果 |
|---|---|---|---|---|
| INFRA | R10 | f34 做干净叶：C-f34-4 case0 + C-f34-3 双通道 + T3-5 terminal_events + 机制表 | **由拉起方从 `task` 结果捕获回填**（本叶不自报） | `test_reports/f34/w1/clean_20261103/`（SUMMARY / three_valued_clean / red_first_clean / T3 / CASE0 / CASE0FG2 / ROOTGATE / cleanup）+ `test_reports/f34/mechanism_table.md` |

- **三值**：C-f34-4 **已闭合**；T3-5（guard subtree 样本）**已闭合**；C-f34-3 **未达成**（root-auto 严格级终止+起搏真实样本当前不可判定）；root-auto **当前不可判定（fake 不代）**。
- **通道 A**：pytest 90 passed；主行动 vitest 22；终止回归 68；`typecheck:node` 仅既有基线。
- **通道 B**：T3 97.8s（T3-0/1/2/4/5 + 8/8 自检）；case0 57.4s + 87.3s；根策略门 38.6s（`root_strict_pending` in-flight exempt）。
- **资源/清理**：live 最低 11081MB（≥6144）；offset 26 精确 PID 清理 PASS；共享核 4096(30864)/桥 8770(25880)/人类 Cherry 23333(3620) owner 前后不变。

### 7.7 2026-11-04 f26 MDLT 补齐叶（append-only）

| 车道 | 轮次 | 节点 | task_id | 证据 / 结果 |
|---|---|---|---|---|
| MODE | W1 | f26 MDLT 补齐（C3/C2-chat/C5/C9 提示词注入 + 逐环机判 + 红先证 + 器械自检） | 主线程（非 subagent） | `test_reports/f26/w1/mdlt_20261103/`（README / c3_gn004_madness / c2_c5_chat / c9b_command / red_first_selfcheck / cleanup） |

- **三值**：**C3 已闭合**（GN-004 派发 + `execution_succeeded` 结论=通过）；**C2 chat 子句已闭合（行为面）**；**C5 未闭合**（chat 态规划入口仍可见）；**C9 当前不可判定**（WP9 段未装配，`collect_segments` 无生产调用方）。
- **装置/资源**：offset 25；共享核 4096(17984)/桥 8770(14112) 未重启；avail 最低 10.55GB（>6144）；按 PID 精确清理（5198/9358/23358 closed）。

### 7.8 2026-11-04 f37 MDLT 补齐叶（append-only）

| 车道 | 轮次 | 节点 | task_id | 证据 / 结果 |
|---|---|---|---|---|
| F37 | W1 | H-13d live + C-HSG-16 live（真实产品回合 / 真实注册与信号链 / 零上下文子代理） | 主线程（非 subagent） | `test_reports/f37/hsg/mdlt_20261103/`（README / h13d_live / chsg16_live / s4_zero_context_subagent / red_first_selfcheck / cleanup） |

- **三值**：**H-13d live = 已闭合（机器面）**（sent=1、turns=1、核侧 nonce+assistant+read、archive 86、五视图、受保护面不变）；**C-HSG-16 S1/S2/S3/S4 = 已闭合**（真实注册 92/86/62-12-12/74-8-4；四边界 push；非 OK 卡 meaning/action；zero-context `general` 子代理「补齐 f37/b7::closure」）；**C-HSG-16 S5 产品自动接线 = 当前不可判定（产品缺口，0 生产调用方）**。
- **红先证/自检**：10/10 RED + 10/10 GREEN；`selfcheck.ok=true`（注入回读 / DOM 86+五视图 / 核侧检索 / 端口 owner / 受保护面）。
- **装置/资源**：offset 25（5198/9358/23358）；共享核 4096(25096)/桥 8770(14112) attach 只读、未重启；人类 Cherry 23333 未启动；avail 最高 12.71GB / 最低 10.64GB（≥6144）；按 PID 精确清理 PASS。
- **剩余**：H-13d 只剩人类座签；C-HSG-16 判据子项机器面已绿，但产品自动接线属机器缺口（非人类活测）；H-14f / C-HSG-6 / C-HSG-12 / F37 最终闭合仍未发生。

### 7.9 2026-11-04 f25 UI 区段叶：f26 C5 收口（append-only）

| 车道 | 轮次 | 节点 | task_id | 证据 / 结果 |
|---|---|---|---|---|
| MODE | W1 | f26 C5：chat 态隐藏 f25 规划/对齐入口（`TabContainer.tsx` madoka 门控）+ MDLT 双态对照 + 红先证/自检 + f26 三档回归 | 主线程（非 subagent；无新 task_id） | `test_reports/f26/w1/c5_f25_entry_gate_20261104/`（`diff_vs_pre.patch` / `c5_gate_mdlt.json` / `red_first_selfcheck.json` / `vitest_tiers.txt` / `cleanup.json`） |

- **三值**：**f26 C5 = 已闭合**——chat 态（`madoka=chatbox`）`[data-f25-plan-entry]`/`[data-f25-align-entry]` total/visible = **0/0/0/0**（reload 后仍 0/0）；eureka 态保持 **1/1** 且规划入口点击可注入（`kongming-spec-forge`）。§7.7 的「C5 未闭合」为修复前历史。
- **红先证/自检**：同一判据两跑（RED 喂改前基线 visible=1/1 → `AssertionError: planTotal=1`；GREEN 喂本次 0/0 → 通过）；reload / DOM / 注入三类自检全绿。
- **回归**：f26 三档 `useToggleTransition` / `permissionModeTool.tier` / `madokaSwitch.wp6` = 3 files / 28 tests passed。
- **装置/资源**：offset 25（dev-25）；共享核 4096(25096)/桥 8770(14112) 未重启；人类 Cherry 23333 未触；avail 14.11GB 起 / 14.13GB 稳态；dev-25 树 RSS 2252MB；探针 31.8s（≤5min）；按 PID 精确清理 PASS（三口 closed、共享 owner 前后不变）。
- **边界**：仅改 `TabContainer.tsx` 入口渲染区段；未改 `public/`、未 git 提交；C9 不受影响（仍待写面裁决）。


### 7.10 2026-11-04 f26 C9 指挥档纪律段装配接线（append-only）

| 车道 | 轮次 | 节点 | task_id | 证据 / 结果 |
|---|---|---|---|---|
| MODE | W1 | f26 C9：模块0 段 sink + bridge 档位端点写段/reload + cherry prompt 单行 `{file:active.md}`（人类 2026-11-03 单行授权） | 主线程（非 subagent） | `test_reports/f26/w1/c9_prompt_wire_20261104/`（diff.patch / three_tier_prompt / prompt_command+sage / red_first_selfcheck / ui_command_round / ui_tier_regression / c3_gn004_spotcheck / cleanup） |

- **三值**：**C9 = 已闭合（机器面）**——指挥档核 `agent.eureka.prompt` 3619 字符含纪律段；贤者/疯狂 2917 不含；真实 eureka 回合 `C9-CMD-1793740-OK`；f26 三档 UI 回归全 ok；C3 GN-004 抽验 dispatch + 结论警示放行。
- **红先证/自检**：live RED 2/2 + GREEN 2/2；sink==collect / config 含 `{file:}` / 源含 token / prompt 非空 / 恢复 clean / owner 不变 → `ok=true`。
- **残余**：共享桥 8770（PID 14112）旧进程、禁止重启 → 生产档位切换自动写段需协同窗口受控重启（登记 s5_human_live_registry）；dev-26 无 syncable provider 的 ensureReady reload 缺口为既有行为（授权外）。
- **边界**：共享核 4096(25096)/桥 8770(14112)/人类 Cherry 23333(26436) owner 不变；未 git 提交、未改 `public/`；dev-26 与私有桥 28770 已按 PID 精确清理。


### 7.11 2026-11-04 f37 B7 五项活测推进（append-only）

- **人类 2026-11-03 决定**：「推 f27 的 B7（f37 五项）」。
- **结果**：B7 技术面 **5/5 真实绿样本**（私面隔离窗口：真实核 4096 + 真实模型回合 + 0 SSE 客户端）；**共享 8770 单窗口 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **f27 CP-V-Value 前置 = 未满足（严格共享单窗口口径）**；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- **证据** = `test_reports/f37/b7/run_20261104/`（README / SUMMARY / items/B7-*.json / selftest / runs / GATE_PACKAGE）；变更档 = `.trae/documents/20261104_模块0_f37B7五项活测推进.md`。
- **边界**：未改产品代码 / `public/` / cherry / git；未重启共享 4096(25096)/8770(14112)/人类 23333(26436)；私面桥 28772（bridge 32560 / worker 30348）已按 PID 精确清理；运行期 avail 最低 13419MB。

### 7.12 2026-11-04 近期委派 task_id 回填（拉起方写入）

| 车道 | task_id | 结果摘要 |
|---|---|---|
| 双通道审计 + 人类活测总表 | `ses_e5dcd2cdaffeOK3gzjbSB2y6CK` | f26 未做 MDLT；f37 MDLT 未通过；f29 仅 CP4 人类签收 |
| f34 做干净 + 机制表 | `ses_e5dcd0178ffePHFMr0z2hY0kg8` | C-f34-4/T3-5 闭合；C-f34-3 root-auto 不可判定；机制表产出 |
| f25 K6 充分测试 | `ses_e5da3835dffeey1JjDkpFn6QSn` | 正/负/强负窗口化全绿；消融无区分度；K6 整体未闭 |
| f26 MDLT | `ses_e5da370f2ffekRNmNWor0J6uYU` | C3/C2 闭；C5 未闭；C9 段未装配 |
| f28 做干净（第一轮） | `ses_e5da361c3ffehaEqKYO5qMzKsG` | compact 200 + fork 去重 + 账本最小落地；f28 未闭 |
| f25 K6 通道 B | `ses_e5d3a655cffeeKakXi493bFVyh` | 真实 dev 正例 3/3 加载、负例 3/3 不加载 |
| f28 续做干净 | `ses_e5d3a7390ffecEL70ogo7EcMML` | 生产桥路由表消费 + UI 头取证 + 通道 B 渲染面；仍不可签收 |
| f37 MDLT | `ses_e5d5f1ac2ffez0XoMYvztahLnK` | H-13d live 闭；C-HSG-16 S1–S4 闭、S5 产品接线 0 调用方 |
| f26 做干净（C5/C9） | `ses_e5d5f0729ffe0pIxcNayWIQK9q` | C2 闭；C5/C9 定位到写面闸门 |
| f25 隐藏 chat 态规划入口 | `ses_e5cf45de5ffezkS2e1929sg4fy` | C5 闭：chat 态 0/0、eureka 态 1/1 |
| f26 C9 装配接线 | `ses_e5ce01333ffeFdr4euMRXecfwf` | C9 机器面闭；生产生效待桥重启 |
| f25 runtime 自动触发 | `ses_e5ce0054bffe8KyRbse36KQRHq` | 实现面闭（通道 A 19 + 半 live）；完整 MDLT 待桥重启 |
| f27 B7 五项 | `ses_e5cdffa79ffepzd8of3L2ezFwv` | 私面 5/5 绿；共享单窗口 3/5 + 2 不可判定 |

### 7.13 2026-11-04 共享面口径更正与状态对齐（主线程）

- **口径更正（重要）**：共享桥 **8770 已于 2026-11-04 05:27 受控重启**，当前 **PID 6824**（新代码已加载）；此前各段「8770=14112 未重启」为当时事实，之后以本节为准。核 4096 lease **PID 25096** / guardian **3316**；人类 Cherry 23333 在场（未触碰）。
- **账本修复**：重启时发现 `submission_events.jsonl` 仅 1 个 submission 乱序（`k6b-pos-K6B-POS-1793732613-1` 迟到 seq6），已隔离到 `data/quarantine/duplicate_20261104_052846.jsonl` + 整文件备份，桥启动正常；变更档 `.trae/documents/20261104_模块3_提交账本乱序修复与桥重启.md`。
- **支线快照**：f25 K6 落码/行为/通道 B 已绿、runtime 实现面绿，剩部署复跑；f26 C2/C3/C5/C9 已绿，剩坐签与 WP7 用户面；f27 同帧/相位/reload 闭、B7 私面 5/5、CP-V-Value 未满足；f28 C3/C6/C8 机器面推进但仍不可签收；f29 CP4 仅 B-2 人类签收；f34 C-f34-4/T3-5 闭、root-auto 不可判定；f37 H-13d 闭、C-HSG-16 S5 待接线、星座 UI 待查。
- **机器侧剩余（下一步）**：f37 S5 模块0+cherry 接线与星座 UI；f28 全量补干净；f34 红队 root-auto；f25/f26/f28 生产复跑（桥已新码）；f27 B7 共享窗口；f29/f37 人类座签。
- **人类集中活测表**：`test_reports/s5_human_live_registry.md`（最新更正见其 §十）。

### 7.14 2026-11-04 MDLT v2 全量强化 + 机器面收口批（append-only）

> 人类裁决：①MDLT「全量强化」（前向 v2 + 既有绿证回审 + AGENTS §4.13 语义上提）；②f38「A 确定性闭环」；③「全量推进；内存资源已允许」。共享桥 8770 于 17:10 受控重启为**新码 PID 32816**（kernelChannel up / B7 running）；核 4096=25096；人类 Cherry 23333=26436 未触。

| 车道 | 节点 | actual agent id | 结果摘要 / 证据 |
|---|---|---|---|
| MDLT | 绿证回审（37 案，只读） | `ses_e5ac41823ffenXQ380UxlGpZyp` | 5 维持绿 / 11 需重跑 / 4 降级 / 1 BLOCKED / 16 不适用；`test_reports/mdlt_v2_20261104/**` + `.trae/documents/20261104_模块0_MDLT绿证回审.md` |
| f38 | A 确定性闭环 | `ses_e5ac4083effeJIb8TZDxsQ59bY` | 208 tests / 抗灾 5/5 / 红队 45-0-8 / GN-004 CAUTION-PASS（`ses_e5ab6a9d3ffe6laUHnfiuJTpR7`）；550k/三平台 native/live sidecar = `[未实测]/UNDECIDABLE` |
| f37 | S5 产品接线 + 星座 UI 查证 | `ses_e5ac3f79bffeH9B8uxIlwBE90b`（子叶 `ses_e5abf50a6ffeR1UxvGaQxA7Fo7`） | 模块0 `u0_hsg_signal` 四边界 + 12/12 pytest；生产调用方 1；星座 UI = 部分；cherry 未写（闸门包） |
| f28 | 全量补干净（组级，6 叶） | `ses_e5ac3e724ffeq62tmyrZ2fJFxh`（叶 `ses_e5abf5783ffe…` / `ses_e5abf2d2affe…` / `ses_e5abef935ffe…` / `ses_e5aad5e20ffe…` / `ses_e5aad35c4ffe…` / `ses_e5a9519f8ffe…`；GN-004 T3 `ses_e5a8363f2ffe…`） | C1 设计面 / C4 收窄 / C5-1 / C5-3 / C6 新码 28770 闭合；仍不可签收 |
| f34 | root-auto 红队受控样本 | `ses_e5a552310ffe1LuDyOgD7SNC7c` | root strict PASS（受控 provider 边界；`treeSilence=10152ms`；起搏 delivered/HTTP 200；恢复文本）；C-f34-3 仍余 Cherry 主行动；证据 `test_reports/f34/w1/redteam_20261104/` |
| f28 | 残余 live（C2/C3/C5-2/C6） | `ses_e5a55213affeYYAiob07m8b2YZ` | C3 PASS / C6 PASS / C2 语义未加载（后由 8770 新码补）/ C5-2 BLOCKED(resource) |
| f37 | HSG 四边界 live + H-13d v2 | `ses_e5a318d06ffehMFl8jQqOTaC8n` | 四边界各触发 1 次（start/resume/pre_closure/pre_high_risk）；H-13d v2 PASS；星座 UI 部分；证据 `test_reports/f37/hsg/live_20261104/` |
| f25/f26 | 生产复跑 v2 | `ses_e5a318bb1ffeYPGiN5QzADaZpk` | f25 K6B 正/负 PASS、H3 PASS(345.4s DUT 待追认)；f26 C3/C9/C2 治理子句 PASS，C2 chat 401 BLOCKED；证据 `test_reports/mdlt_v2_20261104/f25f26_rerun/` |
| f28 | C2 生产消费 + C5-2 | `ses_e5a19db0bffeAF5FRohuAFg9Ja` | C2 生产只读消费（`GET /api/capability/semantics` 200；8770 新码 32816 已验）；C5-2 reload PASS；C6/C3 回归 PASS |
| f34 | Cherry 主行动 TerminalRecord | `ses_e5a19d9c0ffeqUP86zMOu2rmiq` | 样本 B（guard 作用域根）PASS 四路同帧；eureka root + main-action record 结构阻断（403 / 无 Cherry parent）；C-f34-3 未闭合 |
| f27/f37 | B7 共享单窗口 | `ses_e59f57563ffe67AfQ3oPInCzZo` | 五项 5/5 PASS（B7-1/2/3/4/5）；CP-V-Value 机器前置满足；证据 `test_reports/f37/b7/run_20261104_shared2/` |

- **账户修复**：f38 叶 GN-004 产生重复 `sequence=6`（`recovery_required` + `execution_succeeded`），桥启动 `SubmissionStoreError`；已隔离 `event_id=6380fdb1…` 到 `data/quarantine/duplicate_f38_r4_20261104_162558.jsonl` + 整文件备份，store 复验 `store_ok`，桥恢复。
- **当前三值**：f34 C-f34-3 / CP-f34-2/final = 未闭合；f27 CP-V-Value = 机器前置满足、人类 [V] 未取；f28 = 未闭合不可签收；f37 = 未闭合（UI/人类门）；f38 = A 口径机器可闭合、人类 [V] 未取；f25/f26 人类 Q/V4 未取。
- **写面**：未写 `public/`、`opencode/`、`useTopic.ts`、`Sessions.tsx`；未 git 提交。

### 7.15 2026-11-04 f34 根会话特殊语义 + F28/F38 撤销语义推演（append-only）

> 人类授权：f34 = 以「特殊处理」建设 eureka 根会话语义（根是一等会话；自指问题单独处理；技术选择自主）。F28/F38 = 先做专项推演，再识别意图分叉。

| 项 | 结果 / 证据 |
|---|---|
| **f34 根语义实现** | 新增 `RootTerminalRecord`（`scope=root` / `parentSessionId=null` / `actor=guard` / `cause=arbitrated`）+ guard-only 专用门（不动 M13 / 不弱化 §5.5 / 不伪造父 task part）；真实 eureka 根 live 三路同帧 PASS（`trm_0d031c04-f735-4104-992c-24610bdf90b1`；父 task part=N/A；起搏 delivered/200；恢复 `F34-CM-RECOVERED`）；证据 `test_reports/f34/w1/root_semantics_20261104/**`；契约包 `.../contract_package/root_terminal_record.schema.json`（MINOR 1.1.0→1.2.0，待 Geass） |
| **f34 三值** | root main-action record 技术面 = PASS；C-f34-3 / CP-f34-2 / CP-f34-final = 未闭合（待 GN-004 + 人类终签；T1/T8 未在本批重跑） |
| **F28/F38 推演** | `.trae/documents/20261104_模块0_F28F38撤销语义专项推演.md` + `test_reports/f28/f38_undo_design_20261104/SUMMARY.md`；核心 = 撤销是检查点 DAG 上的语义回退+前向补偿+显式残留+认知投影（append-only）；F38 底座 / F28 能力语义 / URSL 统一层；9 项意图分叉 F1–F9 待裁；T1–T18 技术裁决有自然答案 |
| **未闭合** | f34 契约（Geass）/ GN-004 / 人类终签；URSL 未实现；F28 C8 i18n 与回退、I4 契约按推演路线待裁/待接 |

- **边界**：f34 叶仅写 cherry 授权区段 + 模块0 guard + 测试/证据；未写 `public/`（契约交 Geass）；未重启共享核/桥；未碰人类 Cherry；未 git。

### 7.16 2026-11-04 F1–F9 意图裁决回灌 + f34 契约提交（append-only）

> 人类裁决（2026-11-04）：F1/F6 全档+默认上一回合+一等动作；F2/F7 **不阻断**（原理不可覆盖 → `OUT_OF_SCOPE` 不承诺；其余原理可覆盖 → 必须承诺到位）；F3/F4 产物+决策、混合分叉；F5/F8/F9 按 F38 承诺意图对齐。f34 = 批准 RootTerminalRecord 1.2.0 + 三路同帧 N/A + 推进 C-f34-3 终签。

| 项 | 结果 |
|---|---|
| 意图回灌落点 | `.trae/documents/20261104_模块0_F28F38撤销语义专项推演.md §十一`（F1–F9 现行意图权威 + URSL 不变量增补） |
| f34 契约提交 | `governance_submit` `f34-root-terminal-record-1.2.0-20261104` → `awaiting_human`；target `public/schema/subagent/root_terminal_record.schema.json`；semver `1.1.0->1.2.0`；content_hash `3b170162…706a0` |
| 自然技术裁决（不需人类） | append-only journal / CAS / checkpoint DAG / 幂等键 / tombstone→grace→sweep / 补偿优先 / expected_post_image 守卫 / coverage 三值 / residue ledger / UndoReceipt / branch-on-undo / 契约不自动撤销 / 锚点只追加更正 / 禁止僵尸重放 / receipt 不 GC / 压缩重展开 / 重做一等（T1–T18） |
| 未闭合 | f34 契约待人类批准+Geass+GN-004+终签；URSL 未实现；f28 C8 i18n/回退、I4 契约按推演路线 P1–P4 待接 |

### 7.17 2026-11-04 f34 契约落位 + URSL P0 规划（append-only）

| 项 | 结果 / 证据 |
|---|---|
| **f34 契约落位** | Geass 落位 `public/schema/subagent/root_terminal_record.schema.json`（sha256 `0121136c…8d8b75`）+ `subagent_cluster_actions` 1.1.0→1.2.0（`49e3545a…00589`）+ CHANGELOG；校验 34/34 `all_ok=true`；M13 逐字未变；回滚包 `test_reports/f34/w1/root_semantics_20261104/geass_landing_20261104/` |
| **治理账本** | `f34-root-terminal-record-1.2.0-20261104` 仍 `awaiting_human`、缺 `human_approved` 事件；本次写入依据 = 人类 chat 显式批准；待治理面核对补记（不重写契约） |
| **f34 三值** | root main-action record 技术面 PASS；C-f34-3 / CP-f34-2 / CP-f34-final = 未闭合（待 typecheck 预存在项人类接受 + 终签；pytest 91 passed） |
| **URSL P0** | 四锚 + note 落 `.trae/specs/ursl-undo-semantics/`；GN-004 R17 = 警示放行（无 HARD/SOFT_BLOCK，17 轮）；`V-URSL-1`（语义契约冻结）/ `V-URSL-3`（传输架构）/ H-1~H-6 待人类裁；G2 待主线程 |
| **URSL 首波建议** | W1 6 并发：P1a-1 G1 / P1a-2 G2+G4+G5 / P1a-3 G7 / P1a-5 G10 / P2a-1 编译器 / P4.1 契约模板；P1a-4 在 P1a-1 后串行；P3.1 i18n 旁路 |
| **未闭合** | f34 终签；URSL P1–P5 全部未开工；V-URSL-1/3、H-1~H-6 待裁 |

### 7.18 2026-11-04 URSL 双语义裁决 + P0 修复 + 单写锁（append-only）

> 人类裁决：双语义路线 A；P0-4 = 立即重构；Recovery = CUI 命令 + agent LLM 自主判断；坏分支 = git 式分级；Recovery×Undo 默认阻塞 + 高优先级 undo 抢占；RTO/SA 按 F38 FC27。

| 项 | 结果 / 证据 |
|---|---|
| **P0-1~P0-7** | P2a 空选区/空结果/out_of_scope 只追加；F38 旧 checkpoint/restore/残留/keep-set 全修；`test_reports/ursl/p0_repair_20261104/**` |
| **P0-4 单编译器** | 删除 F38 `api.undo` 语义编译；P2a `orchestrator.py` 编译 → F38 执行 Plan；F38 不 import 模块3 |
| **单写锁** | `cui/lock.py` per-worktree lease + op.started/finished；默认阻塞 + `--priority=preempt`；跨进程 3/3 无 seq gap；`test_reports/ursl/lock_20261104/**` |
| **Recovery/Undo 竞态** | 无「必须真并发」的合理反例；默认阻塞正确；`test_reports/ursl/race_20261104/**` |
| **P4.1 契约扩展** | BlockedOutcome / RecoveryIntent / RecoveryReceipt / retention / priority；20/20 正例 + 45/45 反例 + 红先证；`test_reports/ursl/p4_1_contracts_20261104/**` |
| **f27 module12 类型** | record 错误 19→0；module12 tsc 0 / 259 tests；cherry 测试 `clusterActionsContract.test.ts:516` 仍窄（未列名，闸门包） |
| **测试** | F38 264 + 模块3 499 + 合并 763 passed；红先证/自检齐 |
| **GN-004 T2-R5** | **警示放行（无 SOFT_BLOCK；无 P0/P1）**；P0-1/P0-2/P1-1/P1-2 全部关闭；模块3 521 + F38 273 + lock 42 + validator 正 25/25/反 45/45 + red_first 7/7；证据 `test_reports/ursl/t2r5_repair_20261104/**` |
| **未闭合** | URSL 整体 `未闭合`；P2b/P3/P5 `未开始`；V-URSL-2/3 未裁；F38 FC27 RTO/SA 未实测；取消同 key noop / verify 升格 / A-GAP-2 登记 |

### 7.19 2026-11-05 URSL V-URSL-2/3 + P2b + P3.1 + f27（append-only）

> 人类裁决：V-URSL-2 = A（10 schema 全部落 public）；V-URSL-3 = C（混合传输）；P3.1 = A（授权 D1 canonical i18n）；f27 = A（授权测试类型修复）。

| 项 | 结果 / 证据 |
|---|---|
| **V-URSL-2 A** | Geass 落 `public/schema/undo/**` 10 schema + CHANGELOG；正 25/25、反 45/45、M13/f34 未变；证据 `public/schema/undo/**`、`test_reports/ursl/p4_1_contracts_20261104/**` |
| **V-URSL-3 C** | `undo_semantics/transport.py`：in-process + HTTP/IPC loopback；统一 `ExecutionRequest/Result`；只搬 Plan/Receipt；证据 `test_reports/ursl/p2b_20261105/leaf_v2_transport/**` |
| **P2b** | redo/compact/fork/terminal/revert 双腿；定向 52 passed；模块3 561 + F38 286；证据 `test_reports/ursl/p2b_20261105/**` |
| **P3.1 D1** | `scripts/{check-i18n.ts,sort.ts}` canonicalizer；3 locale 一次性规范化值零变更；`i18n:check` 真绿；证据 `test_reports/f28/w1/c7c8_20261104/i18n_canonical_projection_20261105.md` |
| **f27 测试类型** | `projectM4` → `TerminalRecordLike \| null`；record 错误 0；证据 `test_reports/f27/root_record_typecheck/**` |
| **GN-004 T2** | **警示放行（无 SOFT_BLOCK）**；条件性 P1 = `_plan_paths` raw-plan 回落 artifact / RecoveryPlan legs 校验未强制；P2 = HTTP/IPC 无鉴权、IPC 错误帧文本丢失、redo 无 F38 E2E、i18n writer 未对齐、证据计数偏差 |
| **未闭合** | URSL 整体；P2c/P3.2/P5 未开工；条件性 P1 待修；V-URSL-3 鉴权/真实宿主待补 |

### 7.20 2026-11-07 拓扑优化（append-only；不改 §7.1–§7.19）

> **权威**：`topology.md §十六` + `note.md` + `ledger/topology_opt_proposal.md`。**不改变 C1–C12 / V1–V6 / CP0–CP6b / 各支线判据**；不宣称闭合；不启动 GB2 冻结/收口与 f24-β。
> **调度要点**：四分类（可立即并行 / 等依赖 / 等人类 / 不可并行）；当前 A≈8434MB → `N_live_new=0`、`N_static=2` + 1 已有 dev；按 §十六 公式加宽；同刻一窗口一分支；共享核/桥只读；F40 唯一入口。
> **待人类**：H1 = V3/V4/Q 包/V-URSL-1/f38 V1/f39-V1/V2/f35 D1–D5/2G；H2 = V-GB-2 逐条/V-GB-1/3/签收/f34 N6/N7/N13/T3-5/f27 CP-V/f29 CP4 B-2/f36 C-f36-1/D9/D11/f31 P1 67。**A 类不回塞**。

**委派台账（八字段；actual id 未启动一律待回填，禁填状态描述）**

| 阶段标签 | [P]组 | subagent_type | 任务包 | 预期产物 | 第二落点 | 组级包/owner | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| S-A1 | 静态 | `general` | B2 静态解锁（19 通道准备/7 per-script/9 local-output/G2 selector/长窗/缺失探针） | 可执行包 | `test_reports/f24gb/channelB/**` | GB-B lead | f24 B-00 | 单步≤30s/整轮≤5min/stall 30s/avail≥6144/RSS<1GB/finally | 待回填（启动后填入真实 task_id） | 未启动 |
| S-A2 | 静态 | `general` | B1 映射复核（136↔65/18 孤立/`mapping_verified`） | 复核报告 | `channelB/registry/**` | GB-B lead | f24 `semantic_map.md` | 同上 | 待回填 | 未启动 |
| S-A3 | 静态 | `general` | A1 残余卷宗→V-GB-2 | 逐条卷宗 | `channelA/**`+`ledger/**` | GB-A lead | `retry/final/**` | 同上 | 待回填 | 未启动 |
| S-A4 | 静态 | `general` | M2 delta 对账 | 定稿草稿 | `semantic_map.delta.md` | GB-M lead | M1 | 同上 | 待回填 | 未启动 |
| S-B1..S-B4 | 静态 | `general`×4 | f37 H-14f/f34/f40/f36 收口准备 | 包/方案/申请 | 各支线目录 | 各支线 owner | 各自上一步 | 同上 | 待回填 | 未启动 |
| S-C1..S-C4 | 静态 | `general`×4 | f25/f26/f28/f29 离线包 | 裁决/设计/计划 | 各支线目录 | 各支线 owner | 各自 W1 产物 | 同上 | 待回填 | 未启动 |
| S-D1..S-D3 | 静态 | `general`×3 | f38/f39（含 W1 实现包）/URSL 离线 | 计划/修复/设计 | 各支线目录 | 各支线 owner | 各自证据 | 同上 | 待回填 | 未启动 |
| S-E1/S-E2 | 静态 | `general`×2 | F37-SYS/f24-β/V-GB/T3 预读；协同锚点/令牌表 | 软门包/备忘 | `s5-finalization/ledger/**` | 主线程/GL-S5-GATE | 只读证据 | 同上 | 待回填 | 未启动 |
| L-1..L-15 | live | `general`（窗口 lead） | B2/RT2/A2/f39/f26/f25/f29/f27/f34/f28/f37/f38/URSL/typecheck/f24-β | 逐案 10+3 证据 | `test_reports/**` | 每窗口 lead | 上一 preflight PASS 静态面 | 单步≤30s/单案≤120s/整轮≤5min/stall 30s/资源/finally | 待回填 | 未启动 |
| H1/H2/H3 | 人类 | 主线程（非 subagent） | 人类裁决包 | 裁决留痕 | `current-note.md`（G2 主线程） | 主线程 | — | —（非测试） | 主线程（非 subagent） | 未开始 |
| G2 | closeout | 主线程（非 subagent） | current-note 七字段 | 七字段 | `current-note.md` | 主线程 | 未同步即未闭合 | —（非测试） | 主线程（非 subagent） | 未开始 |

**C1–C12 ↔ 车道/工作包 ↔ 证据映射（摘要）**

| 判据 | 主车道/工作包 | 证据落点 |
|---|---|---|
| C1 | S-B/S-C/S-D + L-4..L-13 + 各支线闭合 | 各支线 `checklist.md` + `test_reports/f2N/**` |
| C2 | S-A + L-1/L-2/L-3 + L-15 | `test_reports/f24gb/**` |
| C2b | S-E（f24-β 备忘）+ L-15 + H2 | `test_reports/f24/beta/**` |
| C3 | f23（只读） | f23 ledger |
| C4 | S-C1 + L-6 | `test_reports/f25/**` |
| C5 | S-C2 + L-5 | `test_reports/f26/**` |
| C6 | f30（只读） | f30 证据 |
| C7 | S-E1 + L-11 + H2 签收 + 根活测索引 | 文档 + 坐签 |
| C8 | S-E1 + T3 + H2 | 审查记录 |
| C9 | L-8 + H2 f27 CP-V | `test_reports/f27/**` |
| C10 | S-C3 + L-10 | `test_reports/f28/**` |
| C11 | S-C4 + L-7 | `test_reports/f29/**` |
| C12 | f31（只读）+ H2 P1 67 | `test_reports/f31/**` |
| G2 | 主线程 closeout | `current-note.md` 七字段 |

### 7.21 2026-11-07 裁决落账（S5_REPLAN_v2；append-only；不改 §7.1–§7.20）

> **性质**：W0 裁决落账叶（owner 执行）把 118 裁决 + S-DR `S5_REPLAN_v2` 落到 S5 四锚/note 的**文本落锚**。**只重排调度/终门语义，不改变 C1–C12 / V1–V6 / CP0–CP6b / 各支线判据**；**不宣称任何闭合**；未跑 live / 未起 dev / 未写 `current-note.md` / 未改 `public/**` / 产品码 / rules / 根 `AGENTS.md`。
> **权威输入**：`ledger/human_review/DECISION_SHEET.md`（118）+ `ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,topology_proposal}.md` + `topology.md §十七`。
> **与旧文关系**：本节 append；`topology.md §十七` supersede §15.2 W3 终门顺序与 §十六 车道/窗口排程（仅冲突处）；§16.3 公式 / §16.5 停止接手 / §4.15/§4.16 资源门继续有效。

**一、终门顺序（V6 后置）**

```
F37-SYS 软门（CP6b）→ f24-β（C2b）→ GN-004 T3 → 人类活测（C7/H 清单）
  → 新问题回归 →（若改动被测面）f24-β 增量复跑/再冻结（零劣化）
  → V6 总冻结（黄金基线 = 含人类活测后新问题）→ G2（Homura）
```

- 原「活测前 V6」作废（**不保留该语义**）；V6 判据 = 人类活测无问题 + 新问题回归闭合后整体一次性冻结。

**二、工作流骨架（W0–W10 + X-M4 / X-F35；详细表见 `S5_REPLAN_v2.md §二`）**

| 编号 | 工作流 | 形态 | 前置 | 产物 |
|---|---|---|---|---|
| W0 | 裁决落账（V6 后置、D9/D11=A、V3 文本、F37-6 双列、D-10 勘误、H-5、2G、f38 D-04、F35 四锚、Q1 双语义） | owner 执行；非 S-DR | 本节落锚 | 五锚文本一致 |
| W1-A | f25 语义冻结与拓扑修正（V4 12 点 + V4-11 Homura） | 静态 | W0 | f25 冻结记录；C4 前置 |
| W1-B | f24 器械修复（A1-05/06、B2-01/02/03、RT-01、B1-01/02、F40-01、GLOBAL-01 静态段） | 静态 | W0 | 器械修复 + 证据准备 |
| W2-C | f26 契约/语义分离 + 品牌清点（Q1 s0601、Q2/Q8、Q5a/b、Q6、Q7a/b、Q10–Q15） | 静态 | W1-A | U7/U1/U3/prompt；品牌清点 |
| W2-D | f38 全范围重规划 + 记录召回（D-01..D-15） | 静态 | W1-B | 全范围批次；原文/记录；勘误 |
| W3-F | f35 四锚 + pytheory + 设计（D1–D5 设计面） | 静态 | W2-C | 四锚齐；核实报告 |
| W3-G | f31 P1 67 调查 | 静态 | W2-D | 分类 + 处置 |
| W3-H | f37/f40 文档/口径批（F37-6/7/8、H-5/H-8、D-10 勘误、V3/D9/D11/V6 diff 包） | 静态 | W2-D | 口径 diff 包 |
| W3-I | 测量/验证设计（T3-5/N6/N13；2G/A1-02 GN-004 验证；f34 CP-f34-2） | 静态 | W3-F | 测量设计 |
| W4-M1 | f26 madoka（WP1→WP2→WP3/5/6/7/9） | 实现；串行令牌 | s0601 批准 | madoka 实现 |
| W4-M2 | f28 madoka 令牌 + 非核能力（WP1→WP5/WP7；Q3/Q5/Q6/Q7） | 实现 | W4-M1 | token + 能力 |
| W4-P1 | f25 C4 + f29 WP7/8/9 | 实现 | W1-A | C4/f29 |
| W4-P2 | f39 W1 实现 | 实现 | V1/V2 终态 | W1 终止语义 |
| W4-P3 | f36 W6 | 实现；协同窗口 | W2-C | W6 合规 |
| W4-P4 | f35 B2 实现（X-F35 实现段） | 实现 | W3-F | 17 音 + settings |
| W5 | Live 首窗（f26/f25/f28/f29/f34/f39/f36/f38/f27/URSL） | 1 live 窗口 | W4 对应 | 六值 live 证据 |
| W6 | 基线收口（GB2 → A2/RT2 → M2/F1/F2 → V-GB-1/3） | 1 live + 2 静态 | W5 | 基线收口 |
| W7 | 支线终闭（f37/f39/f36/f38/F40/f29/f27/f25/f26） | 1 live + 静态 | W6 | 终闭材料 |
| W8 | 机器收口门（F37-SYS → f24-β → T3） | 串行 | W7 | 软门/再冻结/T3 |
| W9 | 人类活测-only（H 清单） | 人类 | W8 | `[V]`/听感/坐签 |
| W10 | 新问题回归 → V6 → G2 | 串行 | W9 | V6 + G2 |
| X-M4 | `M4-ringofamphoreus`（B2-05；别名「翁法罗斯之环」） | 贯穿独立工作流 | W2 | skill + 60 实验 + 真实跨线 |
| X-F35 | F35 音景支线（四锚 + pytheory + 实现 + 逐音审批） | 贯穿独立支线 | W3 | 四锚 + 17 音 + 审批 |

**三、第一波（立即执行）**

- **W1-A（f25 语义冻结与拓扑修正）∥ W1-B（f24 器械修复批）**，**2 静态叶，0 新 live，0 新 dev**。
- 当前 `N_static=2`（A≈8434MB）⇒ 并行 W1-A ∥ W1-B；若只剩 1 静态槽：**W1-A 先**（f25 解锁 f29 与 C4）。
- **不新起 dev**；已有 dev-45 若 f39 不用则按 5218/9378/23378 端口 owner 精确释放。**不要先开 47/48 多窗口；不要跑 live；不要写 `current-note`。**

**四、波次 / 宽度（摘要；公式沿用 §16.3）**

| 波次 | 内容 | 宽度 |
|---|---|---|
| W1 | W1-A ∥ W1-B | 2 静态 |
| W2 | W2-C ∥ W2-D（∥ X-M4 若宽 3） | 2–3 静态 |
| W3 | W3-F ∥ W3-G ∥ W3-H ∥ W3-I（排队） | 2–3 静态 |
| W4 | W4-M1（串行）∥ W4-P1/P2/P3/P4 | 2–3 + 1 已有 dev |
| W5 | Live 首窗 | 1 live |
| W6 | 基线收口 | 1 live + 2 静态 |
| W7 | 支线终闭 | 1 live + 静态 |
| W8 | 机器门 | 1 串行 |
| W9 | 人类活测 | 人类 |
| W10 | 回归 → V6 → G2 | 1 串行 |

**五、贯穿式独立工作流（摘要）**

- **X-M4**：独立工作流（不并入普通 B2）；父中层主持 → 下级中层（权威支线代表）→ 石心十人跨线协同 → 共识 → 独立拓扑修复 → 复测；显式调用 `skill-creator-6-1`，description 末标「别名：翁法罗斯之环」；60 组发散召回实验；与 RT-01 串接互灌。
- **X-F35**：补四锚 + pytheory 核实 + 默认 100% 全开 + 设置可调可持久 + 17 项全做 + OS 静音 + chatbox 仅「输出完成/异常」两音 + 人类逐音独立审批；不在 C1–C12；W3-F → W4-P4 → W9。

**六、R = 0 / 条件升级（不阻塞开工）**

- **R = 0**：无「必须人类二次裁决才能开工」的设计分叉；`second_decision/00_README_zero_R.md` 为零-R 说明。
- **条件升级 13 簇（不阻塞开工；满足条件才升 R）**：2G↔A1-02；D-01/D-04；D-05；D-06；D-09；D-10；F37-6；f26-Q1；f26-Q13；T3-5/N6/N13；f28-Q6/Q7；f35-D1；f31 P1 67。详见 `DECISION_ALIGNMENT.md §六`。
- 升级卷只做「充分展开 + 选项与代价 + 推荐」，不改变已完成的对齐动作；不得用「可能升级」为由停手。

**七、D9/D11 三处一致（本文 §7.3 / spec §三 C2b / spec §七.1）**

- D9/D11 = **A（从严，含 f33–f37，只锁范围不触发）**；`f24-β` 触发三项（S5 全支线闭合 + 分发前 + 主线程激活）未满足前不得触发。

> **不宣称**：本节不宣称任何支线/基线/S5 闭合、不宣称 V6/T3/CP6 已通过、不宣称任何产品 PASS；接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。
