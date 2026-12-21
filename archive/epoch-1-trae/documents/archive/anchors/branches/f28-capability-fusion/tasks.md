# f28 · 能力融汇 —— 执行面（tasks.md）

> **锚位**：本文件是 S5 支线 **f28（能力融汇）** 的**四锚点之「执行面」**（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md）。
> **定位**：承载 f28 的**逐次委派台账 / 批次·[P]组 / 三值状态 / 回退点 / 双通道测试计划**。读者 = 执行者、主线程。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：**滚动**；新工作走**追加批**（append-only，不污染既有闭合）。
> **修订记录 v1（2026-10-15）**：初版——逐次委派一行台账（WP0~WP7）+ 双通道测试计划。
> **修订记录 v2（2026-10-15，跨单元一致性就地修正）**：**G2**——§〇/§五 madoka 串行令牌 `f26 → f28 → f29` 校正为 **`f26 → f28`**（**f29 无 madoka 写面，不占该共享面**）；**G3**——GN-004 T1 台账行回填为 **已执行 = 警示放行（2026-10-15）**（`actual agent id` = 缺失〔主线程直接拉起，未回填真实 ID〕）。仅改本支线目录，未触 core。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（回退 §十）；**本节号同步含他锚引用**（同批改 spec/checklist/note 三锚）。
> **状态口径 v4（2026-11-03）· 收口预审 rev.2**：§二台账 WP2/WP4/WP5/WP7 与 GN-004 T2/T3 已按 `test_reports/f28/closeout_package.md`（rev.2）同步；GN-004 = 首轮阻断 → rev.2 警示放行（`ses_e5e5d6337ffed6elt5cQizdkcV`）。**f28 整体未闭合、不可签收**；以 rev.2 包为准。
> **状态口径 v5（2026-11-04）· 做干净批**：C3 compact 200、C6 fork 去重、C8 回退清单+沙箱演练+双通道聚合、i18n f28 自身红清零；**f28 整体仍未闭合**（C1/C2/C4/C5/C7 残余）。证据 = `test_reports/f28/w1/clean_20261103/`。
> **状态口径 v6（2026-11-04）· 做干净第二轮（clean2）**：C3 9 handler 消费路由表（12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path + 真机 200/403）；C6 dev-26 真实 UI fork 头取证（同 key 同 child + 旧桥两 child 红先证）；C8 渲染面 MDLT + 回退演练修正；C1/C2/C4/C5/C6 残余/C7 仍未闭合。证据 = `test_reports/f28/w1/clean2_20261103/`。

---

## 〇、任务总览

**执行模型**：受人类指挥的主线程按**支线内波次**（topology §五）委派各工作包；每 WP = 一次委派（一行台账）。WP 内如需再拆，由该 WP 执行时自设子锚（递归同构，台账以子行记录）。

- **波次**：B1{WP0} → B2{WP1,WP2,WP3,WP4} → B3{WP5,(WP6 条件)} → B4{WP7}。
- **支线波次**：f28 ∈ S5 上游 **W2**（依赖 f23；装置 s0601 + ⚠️核授权；门 [V] V2）。
- 状态标记三值：`未开始` / `进行中` / `已完成`（闭合）/ `阻塞` / `当前不可判定`（对齐 rules-5 §二）。**勾选≠闭合——闭合在 checklist 证据面。**
- **`modules/模块3` 串行令牌**：f26 → **f28**（**f29 无 madoka 写面，不占该共享面**）（WP1 须在 f26 WP2 释放令牌后取）。

---

## 一、批次与 [P] 组

| 批 | [P]组 | 工作包 | 依赖 | 门 |
|---|---|---|---|---|
| B1 | B1-组 | WP0 | — | WP0 含 [V] V2 判定门 |
| B2 | B2-组 | WP1, WP2, WP3, WP4 | WP0→{WP1,WP2,WP3,WP4} | WP1 取 `模块3` 令牌（f26 后）|
| B3 | B3-组 | WP5,（WP6 条件）| {WP1,WP2,WP3,WP4}→WP5；{WP1,WP2}→WP6 | WP6 需 [V] V2 授权 |
| B4 | — | WP7 | {WP5,(WP6)} | — |

**注**：宽度=开发并行度；活测因 §4.16 单一重栈而串行合并（topology §六）。WP6 为**条件批**（仅 WP0 判定需触核时入 B3）。

---

## 二、逐次委派台账（`rules-0 §四-11`）

> **字段不可删减**。`actual agent id` 未启动时保持「待回填（启动后填入真实拉起ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。降级时记录降级路径并保持可追溯。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| WP0 | B1-组 | `parallel-sub-agent` | 能力盘点与融汇设计（核×cherry 能力矩阵 + 三处落点 + 幂等键 + 用户意图对齐设计）+ 触核/契约判定 + [V] V2 判定门 | 只读核 session 路由/`SessionRevert`/`SessionCompaction`/U0 桥/madoka/cherry `MessageMenubar`/`Topics`；禁写 public//modules//opencode//cherry；**判定后交主线程拉起 V2，subagent 不自拉** | 能力矩阵 + 融汇设计稿 + 判定记录；[V] V2 记录 | 待回填（启动后填入真实拉起ID） | `.trae/specs/f28-capability-fusion/note.md` | 不产出设计（维持现状未融汇） | 待启动 |
| WP1 | B2-组 | `parallel-sub-agent` | 机制层：能力语义与幂等策略（madoka） | 能力矩阵（含幂等键）+ 机制层现有模块；禁跨模块 import；**持 `模块3` 令牌** | `模块3` 能力语义/幂等模块 + pytest 输出 | 主线程（非 subagent） | `test_reports/f28/wp1_mechanism/` | 不新增机制层语义（现状） | 进行中（键派生 11 passed/1 skipped；红先证成立） |
| WP2 | B2-组 | `parallel-sub-agent` | 桥层：核能力路由适配（U0） | 核路由形状 + 桥端点映射范式 + 异常映射/SSE 透传范式；禁直连核 | `模块0` 桥端点 + 契约测试输出 | `ses_e6788b29dffeOSrIcZ2B9DaS9Q` | `test_reports/f28/wp2_bridge/` | 不新增桥端点（核原生直连现状） | **未闭合（部分达成，2026-11-04 做干净批）**：12 路由形状 + 异常分型；真机 revert/unrevert/fork/title 200；**compact 已 200（私有桥→共享核，模型自动解析）**；**桥层幂等账本最小落地**（`u0_capability_ledger.py`）；生产 handler 已消费账本（fork 去重）；**已消费路由表（9 handler 经 _build_capability_request；regenerate/branch 复用、export 本地；I4 跨模块 import 例外待裁） |
| WP3 | B2-组 | `parallel-sub-agent` | 渲染层：chatbox 消息菜单融汇 | 能力矩阵 + 菜单项设计 + 桥端点接口；`i18n` 只增 key（`messageMenubar.*` 区段，禁跨区段）；renderer-browser 单测范式 | `MessageMenubar.tsx`/`useMessageOperations.ts`/i18n + 单测 + CDP 活测证据 | 待回填 | `test_reports/f28/wp3_chatbox/` | 回退 `MessageMenubar` 现状 | 进行中（16 passed；菜单 3 项 + `data-eureka-capability` 锚 + 桥接线；live 未取证：会话未加载消息 → 当前不可判定） |
| WP4 | B2-组 | `parallel-sub-agent` | 渲染层：会话栏融汇 | 能力矩阵 + 会话栏设计 + 桥端点接口；命名链避让（f29 主导）；`i18n` 只增 key（`topics.*` 区段，禁跨区段） | `Topics.tsx`/`useTopic.ts`/i18n + 单测 + CDP 活测证据 | 待回填 | `test_reports/f28/wp4_topics/` | 回退 `Topics` 现状 | **未闭合（三面呈现成立，2026-11-03 rev.2）**：C5 数据链 / home（注入式）/ agents 呈现成立（`c5_wire_20261103/` + `c5_agents_20261103/`，revert/fork 两态、仅活动行、15 行布局不变）；**判据整体未闭合**：项集合一致性无独立断言、状态为内存 Redux metadata（reload 后预计丢失）、f29 撞面仅以 `useTopic.ts` 零改动为证、未对账 |
| WP5 | B3-组 | `parallel-sub-agent` | 跨层幂等贯通 + 三处一致性 | 汇聚 WP1/2/3/4 证据；幂等键同源断言；禁对未闭合前置断言 | 幂等矩阵 + 三处一致性断言 | 主线程（非 subagent） | `test_reports/f28/wp5_idempotency/` | 不做贯通（保留逐 WP 现状） | **未闭合（2026-11-04 做干净批）**：机制↔桥 8 passed；**生产桥经账本消费 `capability_keys`（fork）**；渲染层 fork 传 `X-Eureka-Request-Id`/`X-Eureka-Idempotency-Key`；**同 key 两次 fork 实测同一 child**（`clean_20261103/channel_b_live.json`）；渲染层 UI 头已取证（dev-26 真实 fork；同 key 同 child）；部署面 8770 仍旧码（测试面经 Fetch 改写至 28770） |
| WP6（条件）| B3-组 | `parallel-sub-agent` | 触核定向改动 + 留痕 + 回归 | 授权范围清单（WP0 判定）+ [V] V2 记录；禁超范围；与 f29 错峰 | `opencode/`（授权内）改动 + `.trae/documents/` 留痕 + 回归 | 主线程（非 subagent） | `test_reports/f28/wp6_kernel/` | 回退核改动（恢复核原状） | 已完成（判定不适用：不触核；session.ts 指纹留痕） |
| WP7 | — | `parallel-sub-agent` | 收口 + 双通道 + 回退演练 + 证据 | 汇聚 WP5（+WP6）证据；禁对未闭合前置断言 | 双通道报告 + 回退演练 + 活测清单 | 主线程（非 subagent） | `test_reports/f28/wp7_closure/`、`wp7_rollback/` | 不做收口（保留逐 WP 现状） | **未闭合（2026-11-04 做干净批）**：双通道聚合 = `clean_20261103/README.md §三`；**回退清单补全（渲染 7 + i18n 3 + 模块）+ 沙箱演练 verdict=true**；**i18n f28 自身键序已清零**（剩余 `message.subagent` 为他车道）；C1/C2/C4/C5/C7 残余未消 |
| GN-004 T1（本支线） | — | `GN-004` | f28 四锚 + note 组织审查 | 独立读取四锚+对照物清单（checklist §五） | 审查结论 | 缺失（主线程直接拉起，未回填真实 ID） | 本目录 | — | 已执行=警示放行（2026-10-15） |
| GN-004 T2/T3 | — | `GN-004` | 检查点/交付前审查 | 独立读取锚点原文 | 审查结论 | `ses_e5e5d6337ffed6elt5cQizdkcV` | 本目录 + `test_reports/f28/closeout_package.md` | — | **已执行（2026-11-03）**：首轮 = **阻断**（C3 假绿 / 同源孤儿 / C5 过 claim / i18n 归因 / 聚合 / 回退清单 / 方向偏离）→ rev.2 = **警示放行**（可呈人类裁决，**f28 不可签收**） |
| f28-clean-20261104 | — | 主线程（非 subagent） | 做干净批：C3 compact / C6 fork 去重 / C8 回退+双通道+i18n / C7 指纹复算 | 人类 2026-11-03「不签收，做干净再说」；只改 H 组 + f28 自有模块 | 私有桥 28770 打共享核 4096；dev-26（共享桥 attach）仅做环境探测 | 主线程（非 subagent） | `test_reports/f28/w1/clean_20261103/` | 不启用账本/不修 compact（回退到 rev.2 未闭合态） | **已完成（本批动作）**：compact 200、fork 同 child、回退沙箱演练 verdict=true、双通道聚合、i18n f28 红清零、C7 fingerprint；**f28 整体仍未闭合** |
| f28-clean2-20261104 | — | 主线程（非 subagent） | 做干净第二轮：C3 9 handler 消费路由表（12/9/11/10）/ C6 UI 头取证 / C8 渲染面 MDLT + 回退复跑 | 人类「做干净再说」；只改模块0 + f28 测试 | 生产码桥 28770 + dev-26（offset 26）；共享面不重启 | 主线程（非 subagent） | `test_reports/f28/w1/clean2_20261103/` | 回退 pre/ 两文件；不启用路由表消费 | **已完成（本批动作）**：C3 机器面达成（覆盖表 + 200/403）；C6 fork 子项达成（真实 UI 头 + 同 child + 红先证）；C8 通道 B 渲染面达成（回退判据未达成；drill 修正假绿）；**f28 整体仍未闭合** |
| f28-c2-20261104 | — | 主线程（非 subagent） | C2 叶：模块3 能力语义 + 运行时幂等机制侧 + 令牌释放登记 | 人类 2026-11-03「f28 不签收，全部补干净」；f26 机器面已闭 → f26→f28 `modules/模块3` 令牌正式释放（2026-11-04） | 只写 `modules/模块3_控制面闸门/`（新增）+ `.trae/specs/f28-capability-fusion/`（append-only）+ `test_reports/f28/wp1_mechanism/`；不碰 public/opencode/cherry/模块0；不起 dev/共享核/桥 | 主线程（非 subagent） | `test_reports/f28/wp1_mechanism/`（README / pytest_green / pytest_red_first / runtime_idempotency_link） | 删除 `capability_semantics.py` + `test_capability_semantics.py`（回到仅键派生） | **已完成（本叶动作）**：12/12 语义 + 分类/键来源一致；机制侧幂等判据 24 passed/2 skipped；红先证 2 AssertionError；令牌释放已登记；运行时 live 归 C6 待回填（首版口径） |
| f28-c2-close-20261104 | — | 主线程（非 subagent） | C2 收口：compact→replay 对齐 C6 + 运行时证据回填 + 三值更新 | C6 叶已产出 `wp5_idempotency/` 运行时证据；人类「C2 收口一致性」指令 | 只写模块3 语义/测试 + f28 四锚 append + `test_reports/f28/wp1_mechanism/`；不写 public/opencode/cherry/模块0；不 git/不起 dev/不碰共享面 | 主线程（非 subagent） | `test_reports/f28/wp1_mechanism/`（README / runtime_idempotency_link 已接 C6） | 将 `compact` 回退为 `convergent` 并撤销 C6 核对测试 | **已完成（C2 收口；历史行）**：`compact=replay` 与 C6 `REPLAYABLE_CAPABILITIES` 一致；revert=convergent 非回放；fork=creative；26 passed/2 skipped；红先证 2 AssertionError；~~C2 = 已闭合（机制侧 + 运行时 live 由 C6 承接）~~ → **GN-004 S2 更正：C2 未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）**（现行见 §八/§十）；8770 部署面仍旧码归 C6 |

**降级规则**：若 `parallel-sub-agent` 不可用，记录降级路径（如内联执行/`general_purpose_task`）并保持台账可追溯。主线程内联执行须注明「主线程（非 subagent）」。

---

## 三、双通道测试计划（`AGENTS.md §4.10/§4.13`）

> **原则**：本支线测试计划**必须同时含通道 A + 通道 B**；两通道全绿才进人类活测。**缺通道 B 设计 = 计划不完整。**
> **机测纪律（红线）**：① **器械自检**（观测动作发生性断言：reload/DOM/注入/进程 四类）；② **红先证**（两跑制：RED=反事实断言期望 `AssertionError` + GREEN=正向断言）。

### 3.1 通道 A（过饱和机械化）

| WP | 通道 A 用例 | 落点 |
|---|---|---|
| WP0 | 能力矩阵穷尽断言（核能力项 ↔ 矩阵行，cherry 能力项 ↔ 矩阵行，双向无漏无余）；幂等键存在性断言 | `test_reports/f28/wp0_design/` |
| WP1 | 能力语义单测：回滚/压缩/分叉语义正确；**幂等两跑**（同输入两次→同状态） | `test_reports/f28/wp1_mechanism/` |
| WP2 | 桥端点契约测试：核路由→端点映射正确；异常映射；**幂等**（重复请求幂等）；形状兼容 | `test_reports/f28/wp2_bridge/` |
| WP3 | renderer 单测：菜单项集合=矩阵子集（无漏无余）；触发→桥端点接口（mock 断言）；`i18n` key 存在 | `test_reports/f28/wp3_chatbox/` |
| WP4 | renderer 单测：会话栏项集合=矩阵子集；回滚/分叉态呈现；触发→桥端点接口 | `test_reports/f28/wp4_topics/` |
| WP5 | 幂等键同源断言（机制/桥/渲染取同一矩阵键）；跨层重复触发幂等；静态断言无第二套实现 | `test_reports/f28/wp5_idempotency/` |
| WP6 | 核改动回归（授权范围内）；核文件指纹（不触核时=逐字节不变） | `test_reports/f28/wp6_kernel/` |
| WP7 | 三处贯通一致性断言 + 契约指纹 + 回退演练 | `test_reports/f28/wp7_closure/`、`wp7_rollback/` |

### 3.2 通道 B（MDLT 机械活测：提示词注入 → 端到端行为链 → 逐环机判）

| WP | 触发路径 | 机判判据（禁开放描述） | 已知陷阱规避 |
|---|---|---|---|
| WP2 | 经桥调用核 revert/compact/fork（stub 或真实核） | 核侧会话状态/消息序列按预期变化；重复调用后状态一致（幂等） | reload 后 `timeOrigin` 变；核日志/事件落账核对 |
| WP3 | CDP 点 menu 项（回滚/分叉/导出…） | 桥端点被调用（接口断言）；DOM 态与设计一致 | 主进程 bundle 不热加载（改主进程须重启）；DOM 锚点命中数>0；禁连读文本 |
| WP4 | CDP 点会话栏项（编辑名/导出/重新生成名…） | 项与矩阵一致；回滚/分叉态可见 | 器械假红（selector 永不匹配）先做红先证；与 f29 命名链避让验证 |
| WP5 | 跨层重复触发（渲染两次点击 / 桥两次请求 / 机制两次调用） | 三处幂等键同源；重复触发后状态收敛（无重复副作用） | 单实例串行；≤5min/轮 |
| WP7 | 端到端：eureka 会话内回滚/压缩/分叉 + chatbox/会话栏 | 三处贯通一致；双通道；回退演练通过 | 单实例串行；≤5min/轮 |

**证据落点**：`test_reports/f28/<wp>_*/`（各 WP 自带）+ `test_reports/f28/wp7_closure/`（收口汇聚）。

---

## 四、失败回退锚点

> 支线级 = **回退 cherry/核原生能力（未融汇）**。逐 WP 回退见 topology §十。

| WP | 回退点 |
|---|---|
| WP0 | 不产出设计（维持未融汇现状） |
| WP1 | 不新增机制层语义 |
| WP2 | 不新增桥端点（核原生直连现状） |
| WP3 | `MessageMenubar` 现状 |
| WP4 | `Topics` 现状 |
| WP5 | 不做贯通 |
| WP6 | 回退核改动（恢复核原状） |
| WP7 | 保留逐 WP 现状 |

---

## 五、Task Dependencies（工作包依赖）

- WP0 → {WP1, WP2, WP3, WP4}
- {WP1, WP2, WP3, WP4} → WP5
- {WP1, WP2} → WP6（条件）
- {WP5, (WP6)} → WP7
- **跨支线**：f23 → f28（全前置）；`模块3` 令牌 f26 → **f28**（**f29 无 madoka 写面，不占**）；U0 桥区段与 f26/f29 占位避让；`opencode/` 与 f29 错峰；compact 能力 f28 → f26（f26 消费）。

---

## 六、追加批（append-only）

> 新工作以**新批次**入场（自带闭合判据/负责人/回退点），不污染既有闭合；追加不覆写。执行中暴露的机制问题（对齐 S5 备忘点 16）经此机制入场。
> **预登记的潜在追加批**：WP0 若判定「需契约变更（s0601）」→ 以追加批入场（契约变更工作包，走 s0601 + [V]）；不污染 B2 既有闭合。

---

## 七、C1 叶执行台账（2026-11-04，append-only）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| f28-c1-wp0-20261104 | — | 主线程（本叶由组级 lead 委派，非主线程内联） | WP0 正式收口：冻结能力矩阵 + 意图对齐 + 契约/触核判定 + 矩阵穷尽真机判（红先证两跑） | `test_reports/f28/wp0_design/`（9 件） | 由拉起方捕获并登记（本叶不自报） | `.trae/specs/f28-capability-fusion/{note,checklist,spec,tasks}.md`（append-only） | 回退为「WP0 未收口」残态（删除 wp0_design 新增，不改 w0/） | **已完成（C1/WP0 设计面已闭合）** |

- **判据映射**：f28-C1；WP0。
- **计数**：核 in-scope 10 / 矩阵行 12 / `CAPABILITIES` 12 / `CAPABILITY_ROUTES` 12。
- **红先证**：`F28_WP0_RED=extra|missing` 均 AssertionError + rc=1；GREEN 两跑 rc=0。
- **残余**：R1 → C3；R2 → C5；R3 设计登记；R4 → C3/人类或 Geass（G-C1-1）；R5 → C7。
- **边界**：未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享核 4096 / 桥 8770；未 git；未调用 question。

---

## 八、全量补干净批台账（2026-11-04，append-only）

> `actual agent id` = 组级 lead 从 task 工具结果捕获的真实 `task_id`（逐字）；叶不自报自身。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| f28-c1-wp0-20261104 | B1 | general | C1：WP0 正式收口 + 矩阵穷尽机判 + 意图对齐冻结 + 契约/触核判定 | `test_reports/f28/wp0_design/` | `ses_e5abf5783ffeMD1XOWSphukR8W` | 四锚 append | 删除 wp0_design 新增 | 已完成（C1 设计面闭合） |
| f28-c2-semantics-20261104 | B2 | general | C2：模块3 能力语义 + 机制幂等 + 令牌释放 | `modules/模块3_控制面闸门/capability_semantics.py` + `wp1_mechanism/` | `ses_e5abf2d2affe7bYeKHOyFA1gpI` | 四锚 append | 回退语义模块新增 | 机制侧完成；运行时随 C6（C2 未闭合） |
| f28-c6-ledger-20261104 | B3 | general | C6：账本失效边 + compact 边界键 + 跨层重复触发幂等（修+红先证） | `modules/模块0_核适配层/` 3 文件 + `wp5_idempotency/` | `ses_e5abef935ffeLq3C5roV0X9ugS` | `wp5_idempotency/` | 回退 pre/ 3 文件 | 新码 live PASS；8770 部署待窗；PROD 正式 BLOCKED(resource) |
| f28-c45-renderer-20261104 | B2 | general | C4/C5：收窄机判 + 项集合 + reload 持久化 + f29 对账 | `c45_20261104/` + H 组 2 文件 | `ses_e5aad5e20ffeWg8UsJRLcgC8RE` | `c45_20261104/` | 回退 pre/ 2 文件 | C4/C5-1/C5-3 闭合；C5-2 BLOCKED(resource) |
| f28-c78-closure-20261104 | B4 | general | C7/C8：无基线登记 + i18n/typecheck/双通道/回退 | `c7c8_20261104/` | `ses_e5aad35c4ffeCidoH4Zkegm696` | `c7c8_20261104/` | 回退补丁（未应用） | C7 登记；C8 残余；回退=沙箱最低口径 |
| f28-prod-8770-20261104 | B5 | general | 生产复跑：8770 C3 compact 200 / C6 同 key 同 child + MDLT v2 前置门 | `prod_8770_20261104/` | `ses_e5a9519f8ffeNfdTljaD8hIedN` | `prod_8770_20261104/` | 不改码；重跑探针 | **正式 BLOCKED(resource)**；200/同 child = 附带观测 |

**续接复用**：C2 二次回收 `ses_e5abf2d2affe7bYeKHOyFA1gpI`（同 task_id，回填 C6 证据）；C78 二次回收 `ses_e5aad35c4ffeCidoH4Zkegm696`（同 task_id，回退重跑）。
**组级主人**：组长（本会话）持有批次收口、四锚整合、GN-004 T3 与闸门包；叶不越级宣称 f28 闭合。

## 九、C1 叶追补台账（GN-004 T3 H1/H2，2026-11-04，append-only）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| f28-c1-t3-fix-20261104 | — | 本叶（组级 lead 续接同叶） | H1：C5 项集合冻结表 + `f28_wiring`；H2：compact 内容边界键对齐 + 机判；O3 登记；重跑 GREEN×2 + RED×5 | `wp0_design/`（同目录更新） | 由拉起方捕获并登记（本叶不自报） | `.trae/specs/f28-capability-fusion/{spec,checklist,note,tasks}.md`（append-only） | 回退 H1/H2 文本与脚本检查（不改 w0/模块/cherry） | **已完成（C1 仍设计面已闭合；O3 为登记残余）** |

- **H1**：`capability_matrix_frozen.md §四-2`（spec C5 5 项 + 证据 4 项；`in` 5 / `out(native)` 4）；冻结矩阵为唯一真相源，w0 旧矩阵冲突处让位。
- **H2**：`cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`；机判 ↔ `u0_http_bridge.py:385-413,3601-3606`。
- **O3**：编辑既有 part / 切换 provider-model 不改消息 id 序列 → 键不变/回放；本批无资源窗重跑 live，登记为残余。
- **红先证**：`c5-missing` / `c5-extra` / `compact-old`（+ 原 `extra`/`missing`）均 AssertionError + rc=1；GREEN 两跑 rc=0。
- **边界**：只写 `wp0_design/` + 四锚 append；未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享面；未 git；未调用 question。

## 十、GN-004 T3 整改续接台账（2026-11-04，append-only）

> 均为**同 `task_id` 续接**（未新建）；`task_id` 由组级 lead 捕获。

| 阶段标签 | subagent_type | 任务包内容 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| f28-c1-t3-fix-20261104 | general | H1/H2 矩阵源与 compact 键整改 + 机判重跑 | `ses_e5abf5783ffeMD1XOWSphukR8W` | `wp0_design/` + 四锚 | 已完成 |
| f28-c6-t3-fix-20261104 | general | S9 常量改名 + O3 残余登记 + 单测重跑 | `ses_e5abef935ffeLq3C5roV0X9ugS` | `wp5_idempotency/` | 已完成 |
| f28-c45-t3-fix-20261104 | general | H1 矩阵源切冻结矩阵 + S6 RED 退出码 + S1 授权留痕 | `ses_e5aad5e20ffeWg8UsJRLcgC8RE` | `c45_20261104/` | 已完成 |
| f28-prod-t3-fix-20261104 | general | S4 正式改判 BLOCKED(resource) + 附带观测 + deadline 120 | `ses_e5a9519f8ffeNfdTljaD8hIedN` | `prod_8770_20261104/` | 已完成 |
| f28-c78-t3-fix-20261104 | general | S2/S7/S4 证据表述对齐 | `ses_e5aad35c4ffeCidoH4Zkegm696` | `c7c8_20261104/` | 已完成 |

**GN-004 记录补充**：clean2 复审 `task_id = ses_e5d1b2d6cffeWZa2rRWbE2Bwp0`（见 `clean2_20261103/README.md §九`）；本批 T3 首轮 `task_id = ses_e5a8363f2ffetpbVh88sqy8H1W`。

## 九、残余 live 收口批（2026-11-04）

| 阶段标签 | subagent_type | 任务描述 | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| f28-residual-live-20261104 | general（本叶；拉起方捕获 ID） | 8770 新码 C3/C6 生产复跑 + C2 语义/消费 + C5-2 reload MDLT + C8 复核 | 由本叶拉起方登记（本叶不自报） | `test_reports/f28/w1/residual_live_20261104/` | 已完成 |

- **C3 / C6**：生产面 PASS（8770 PID 23416 新码；证据见上目录）。
- **C2**：未闭合（机制侧达成；`capability_semantics` 无生产消费者 → 8770 未加载该模块）。
- **C5-2**：BLOCKED(resource)（free 4543.6MB < 6144；未注入）。
- **C8**：i18n `message.subagent` 他车道红；typecheck 既有基线 2 web + 1 node。
- **边界**：未写 `public/`/`opencode/`/`cherry`/`modules` 生产源码；未重启共享核 4096 / 桥 8770；dev-34 精确清理；未 git。
- **变更档**：`.trae/documents/20261104_模块0_f28残余live收口.md`。

---

## 补充：C2 生产消费 + C5-2 reload 复跑（2026-11-04，append-only）

**执行叶**：f28 C2 生产消费 + C5-2 reload（offset 34；未自宣 f28 闭合、未代签收）。

| 阶段标签 | [P]组 | subagent_type | 任务简述 | brief 要点 | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| f28-c2-c52-20261104 | — | general（补干净叶） | C2 生产消费接入 + C5-2 reload 复跑 + C6 回归 | 只写模块0（C2 消费 + 测试）/证据目录/f28 四锚 append；不写 public//opencode//cherry//useTopic.ts//s5 四锚；不重启共享核/桥 | `modules/模块0_核适配层/u0_http_bridge.py` + `test_f28_capability_semantics_consumer.py` + `test_reports/f28/w2/c2_c5_20261104/` | 由拉起方登记（本叶不自报） | 本证据目录 README | 重建能力路由前检查点（C6/C3 已 PASS 基线） | 已完成（本叶 scope） |

**增量状态口径（v7，2026-11-04）**：

- **C2** = **已闭合（本叶 scope）**：桥生产导入即语义校验 + 只读投影端点；通道 A 8 passed/1 skipped + RED 1 failed；运行时新进程 200/12 项、8770 旧码 404 负对照、篡改源 AssertionError。**8770 生效待协同重启窗口**（G-C2-8770-1）。
- **C5-2** = **PASS（四值）**：dev-34 真实 UI fork/revert × reload 两轮持久化；前置门全 PASS；43.6s。
- **C6/C3** = PASS 回归（compact 0→1 / 0→1；同 key 同 child；tombstone/liveness；revert 同 target；compact 内容边界回放）。
- **C8** 未改判（i18n/typecheck 他车道红）；**f28 整体仍未闭合、不可签收**。

**证据**：`test_reports/f28/w2/c2_c5_20261104/README.md`；变更档 `.trae/documents/20261104_模块0_f28C2语义生产消费.md`。

---

## 补充：URSL P2c 一等撤销 UI（2026-11-05，append-only）

| 阶段标签 | [P]组 | subagent_type | 任务简述 | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| P2c-UI | — | 主线程内联（非 subagent；无下级 `task_id`） | 撤销/重做/恢复入口 + 收据面板 + 桥意图传输 | `MessageMenubar.tsx` / `useMessageOperations.ts` / i18n + browser 测试 | 主线程（非 subagent） | `test_reports/ursl/p2c_ui_20261105/` | URSL UI 包 / f28 H 组 | 回退 f28 WP3 现状（revert/compact/fork） | 已完成（本批执行态） |

- **判据**：U3/U4/U7/U8 的 UI 呈现面获得证据（scope 全档入口、OUT_OF_SCOPE 单列渲染、blocked 独立终态、receipt 字段全呈现）；C6 幂等未新增证据。
- **边界**：未写 `public/`、模块0/3/14、`current-note.md`、S5 四锚；未起 dev / 未碰共享核桥 / 未 git。
- **未闭合**：桥端点、`vitest.config.ts` include 登记、live MDLT；f28 整体未闭合、不可签收。

## 十一、W4-M2 · Q3/Q5/Q6/Q7 + madoka（2026-11-08，append-only）

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| f28-w4m2-20261108 | — | 主线程（非 subagent；单线程可闭合，文件写面 lead 自控） | Q3 `map_error` 生产消费 + Q6 compact 键/锁/旧账本迁移 + madoka 门控 + Q5 缓存回收/home + Q7 C7 台账/C8 smoke/typecheck | `u0_http_bridge.py` / `u0_capability_ledger.py` / `useTopicState.ts` / `useMessageOperations.ts` + `test_reports/f28/w4m2/**` | 主线程（非 subagent） | `ledger/w4m2_impl_brief.md` | Q6 回退旧键格式 / Q5 回退缓存函数 / Q3 回退 helper | **代码+静态 GREEN（不宣称闭合）** |

- **人类裁决**：Q3=B / Q5=B / Q6=B / Q7=投资补证。
- **证据**：`test_reports/f28/w4m2/{py_green,py_red,py_regress,c5_green2,c5_red2,c5_ops_green,import_smoke2,typecheck_web,typecheck_node}`（全部经 F40）。
- **未落**：live（C3/C5/C6/madoka）；Q6 键格式变更 → 旧 C6 live 作废需重跑；8770 部署面（TK-6）；C8 typecheck BLOCKED(resource)；C7 逐文件 sha256 待 Geass/人类。
- **边界**：未写 `public/` / `current-note` / `opencode/` / f26 madoka 写面；未重启共享核/桥；未 git；未调用 question。



---

## F03-DEPLOY · 部署窗（F-03=A，2026-11-09，append-only）

- 动作：00:51 精确 PID 重启 8770（14904→7544），加载 current head（W4-M2 + F05-D10）；核 4096(21340) 未重启；23333 未触碰。
- 新事实：W4-M2 在本窗**之前**已由他线 00:17 重启带上生产（Q3 行为可证）；本窗增量 = F05-D10（f24）。
- 账本：**活跃旧键 0**，迁移 `[]`（DF-1 实际无不可逆损失）。
- 验证：F40 PASS（`test_reports/f28/f03_deploy/f40_verify`，1.565s）；Q6 live compact = UNDECIDABLE（常规档位不暴露）。
- 三值：C3 部署面达成；C6 部署面=新码加载+迁移幂等（compact live 未证）；**f28 仍未闭合、不可签收**。
- 证据/brief：`test_reports/f28/f03_deploy/**` / `ledger/f03_deploy_brief.md`。
