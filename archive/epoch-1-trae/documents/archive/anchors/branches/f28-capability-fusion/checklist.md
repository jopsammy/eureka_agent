# f28 · 能力融汇 —— 证据面（checklist.md）

> **锚位**：本文件是 S5 支线 **f28（能力融汇）** 的**四锚点之「证据面」**（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐工作包证据 / 三值检查点 / 双通道测试计划 / 重开条件 / 对照物清单**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版——f28-C1~C8 证据映射 + 逐 WP 证据 + 复算命令 + 检查点 + 重开条件。
> **修订记录 v2（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：回退 §十）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。

---

## 一、闭合判据 ↔ 工作包双向覆盖（无漏无余）

### 1.1 判据 → 工作包（无漏）

| 判据 | 承载工作包 | 独立证据（可复算） |
|---|---|---|
| **f28-C1** 能力矩阵与融汇设计 | WP0 | `test_reports/f28/wp0_design/`（矩阵穷尽断言 + 三处落点表 + 幂等键 + 判定记录） |
| **f28-C2** 机制层能力语义与幂等 | WP1 | `test_reports/f28/wp1_mechanism/`（pytest：语义单测 + 幂等两跑） |
| **f28-C3** 桥层核能力贯通 | WP2 | `test_reports/f28/wp2_bridge/`（pytest：端点契约 + 幂等 + 异常映射） |
| **f28-C4** 渲染层 chatbox 融汇 | WP3 | `test_reports/f28/wp3_chatbox/`（renderer 单测 + 接线契约断言 + CDP 活测） |
| **f28-C5** 渲染层会话栏融汇 | WP4 | `test_reports/f28/wp4_topics/`（renderer 单测 + CDP 活测） |
| **f28-C6** 跨层幂等贯通 + 三处一致性 | WP5 | `test_reports/f28/wp5_idempotency/`（幂等矩阵 + 跨层一致性断言） |
| **f28-C7** 触核可控（条件）+ 契约零未授权改动 | WP0, WP6 | `test_reports/f28/wp6_kernel/`（授权记录 + 回归 + 指纹） |
| **f28-C8** 双通道全绿 + 回退可执行 | WP7 | `test_reports/f28/wp7_closure/`、`wp7_rollback/`（两通道报告 + 回退演练） |

### 1.2 工作包 → 判据（无余）

| 工作包 | 承载判据 |
|---|---|
| WP0 | f28-C1, f28-C7（契约零未授权改动/触核判定） |
| WP1 | f28-C2 |
| WP2 | f28-C3 |
| WP3 | f28-C4 |
| WP4 | f28-C5 |
| WP5 | f28-C6 |
| WP6 | f28-C7（触核可控） |
| WP7 | f28-C8 |

**核对结论**：每条判据至少映射一个 WP（无漏）；每个 WP 至少承载一条判据（无余）。

---

## 二、逐工作包闭合证据

> 每 WP 的闭合信号 = 该行全部勾选 + 证据存在性可复算。

| WP | 闭合信号 | 独立证据 | 复算命令/方式 |
|---|---|---|---|
| **WP0** | [ ] 能力矩阵穷尽（核×cherry 无漏无余）[ ] 每能力三处落点齐 [ ] 幂等键落定 [ ] 用户意图对齐设计成稿 [ ] 触核判定落盘（不触核/需触核→[V] V2）[ ] 契约判定落盘 | 矩阵 + 设计稿 + 判定记录（本支线目录 + `test_reports/f28/wp0_design/`）| 逐项对照 `session.ts` 路由声明 + `MessageMenubar`/`Topics` 菜单项；核/桥/cherry 指纹核对（`Get-FileHash`）；矩阵↔源双向清单比对 |
| **WP1** | [ ] 回滚/压缩/分叉语义落地 [ ] 幂等键落地 [ ] 幂等两跑成立 [ ] 语义与矩阵一致（无第二套）[ ] pytest 全绿 | `test_reports/f28/wp1_mechanism/` | python subprocess 调 pytest 跑 `模块3` 新测试文件（绕安全层）；幂等两跑留档 |
| **WP2** | [ ] 核路由→桥端点映射正确 [ ] 异常映射 [ ] 幂等（重复请求幂等）[ ] 形状兼容（`{"data":...}`/200 空 body）[ ] 契约测试全绿 | `test_reports/f28/wp2_bridge/` | python subprocess 调 pytest 跑 `模块0` 新测试文件；端点形状对照核路由声明 |
| **WP3** | [ ] 菜单项集合=矩阵子集（无漏无余）[ ] 每项触发→桥端点接口（mock 断言）[ ] 设计一致 [ ] i18n 只增 key（`messageMenubar.*` 区段）[ ] 单测绿 | `test_reports/f28/wp3_chatbox/` | `vitest run`（renderer-browser，经 subprocess）；CDP 活测 |
| **WP4** | [ ] 会话栏项集合=矩阵子集 [ ] 回滚/分叉态呈现 [ ] 与 f29 命名链占位避让（无撞面）[ ] i18n 只增 key（`topics.*` 区段）[ ] 单测绿 | `test_reports/f28/wp4_topics/` | `vitest run`（renderer-browser）；CDP 活测；命名链避让断言 |
| **WP5** | [ ] 幂等键同源（三处取同一矩阵键）[ ] 跨层重复触发幂等 [ ] 静态断言无第二套实现 [ ] 三处语义一致 | `test_reports/f28/wp5_idempotency/` | 幂等矩阵脚本 + 静态引用断言（`Grep` 无第二套回滚/压缩/分叉实现） |
| **WP6** | [ ] （若需触核）授权范围内改动 + 留痕 + 回归通过 ；[ ] （若不触核）记「不适用」+ 留痕 + 核文件指纹不变 | `test_reports/f28/wp6_kernel/` + `.trae/documents/` | 授权清单对照实际 diff；`Get-FileHash` 核文件（不触核时逐字节不变）；回归报告 |
| **WP7** | [ ] 三处贯通一致 [ ] 通道A全绿 [ ] 通道B全绿 [ ] 回退演练通过（能力不失能）[ ] 证据落盘 | `test_reports/f28/wp7_closure/`、`wp7_rollback/` | 一致性脚本 + 双通道报告 + 回退演练记录 |

---

## 三、三值检查点

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| CP0 四锚齐备 + GN-004 T1（本支线） | 无 HARD/SOFT_BLOCK | 已闭合（T1 已执行 = 警示放行） |
| CP1 能力盘点与融汇设计（[V] V2 判定门） | WP0 达判据 + V2 判定记录 | 未闭合 |
| CP2 机制层 + 桥层就位 | WP1、WP2 达判据 | 未闭合 |
| CP3 渲染层融汇 | WP3、WP4 达判据 | 未闭合 |
| CP4 跨层幂等贯通（+ 触核收口） | WP5（+WP6）达判据 | 未闭合 |
| CP5 收口一致性 + 双通道 + 回退 | WP7 达判据 + f28-C8 | 未闭合 |
| CP6 交付前 T3 + 人类坐签 | f28-C1~C8 满足 | 未闭合 |

> **2026-11-03 收口预审更新（rev.2，以 §十九 为准）**：CP0 已闭合（T1）；**CP1 / CP2 / CP3 / CP4 / CP5 / CP6 均 `未闭合`**。其中 CP2 = WP2 部分达成（真机四能力 200）+ WP1 未闭合；CP3 = WP4 三面呈现成立但判据整体未闭合 + WP3 未闭合。**f28 无一条判据可判整条「已闭合」**。

**人类坐签（对齐 S5 checklist §二.1「坐签③ 集群+能力体验」）**：**与 f27（集群树）合并为一次坐签**；时机 = W2 收口后（本支线 WP7 后）。

---

## 四、双通道测试计划（纪律）

> 详表见 tasks.md §三。**要点**：必须同时含通道 A + 通道 B；**缺通道 B = 计划不完整**。

**机测纪律（红线）**：
- **器械自检**：报红/绿前须提交「观测动作确实发生」证据（reload/DOM/注入/进程 四类）；不成立 → 判「当前不可判定」。
- **红先证（两跑制）**：新增/修改判据先证能红（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）；两跑都成立方判「非恒真」。

| 通道 | 覆盖 | 判据 |
|---|---|---|
| A（过饱和机械化） | 各 WP 单测/契约/静态断言/幂等两跑 | 每边界契约最低层钉一次 |
| B（MDLT 机械活测） | 提示词注入 → 端到端 → 逐环机判 | 见 tasks.md §3.2 |

---

## 五、T1 对照物清单（GN-004 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面）
- [x] tasks.md（执行面）
- [x] checklist.md（证据面，本文件）
- [x] 点级矩阵（topology §三）
- [x] 冲突图（topology §四）
- [x] 调度设计（topology §六）
- [x] 逐次委派台账（tasks.md §二）
- [x] 双通道测试计划（tasks.md §三 / 本文件 §四）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十 / tasks.md §四）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案（规划期）。**

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 人类对支线拆分/整体性裁决变化 | 重算本支线拓扑与波次 |
| WP0 判定触核范围变化 | 重评 WP6 与 [V] V2；同步 f29 错峰 |
| WP0 判定契约需求（是否需 s0601） | 若需要→追加批；重评 WP1/WP2 接口 |
| 依赖误判暴露（f26 compact 接口未就绪 / f29 命名链未就位） | 重评 WP2/WP4 与波次 |
| cherry 文件所有权与实况不符 | 重评冲突图与 B2 宽度 |
| 外部漂移（核 revert/compact/fork API 变更） | 只改 U0 桥边界 + 重评 WP2 |
| 幂等键定义在机制/桥/渲染漂移 | 重评 WP5 与 f28-C6；回 WP0 重冻矩阵 |

---

## 七、锚点闭合校验清单（交付前）

- [ ] 四锚闭合信号全部满足
- [ ] note 终态处理已标注
- [ ] `.trae/documents/` 变更记录已填最终结果（执行期产生）
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 从 S5 起锚点更新含 `topology.md`（S5-I7）

---

## 八、W1-MODE 通道 A 证据（2026-11-01）

> 结论：**未闭合**。机制层 + 桥层成立；渲染层阻塞于写面；通道 B 未执行。

| 判据 | 证据落点 | 结果（三值） |
|---|---|---|
| f28-C1 | `test_reports/f28/w0/` | 部分：设计基线在案；WP0 未正式收口 |
| f28-C2 | `test_reports/f28/wp1_mechanism/` | 部分：键派生 + 幂等纯函数绿；能力语义未落模块3 运行时 |
| f28-C3 | `test_reports/f28/wp2_bridge/` | 部分：12 路由形状 + 异常映射绿；未接 `u0_http_bridge` handler |
| f28-C4 | — | 阻塞（渲染层写面未授权） |
| f28-C5 | — | 阻塞（渲染层写面未授权） |
| f28-C6 | `test_reports/f28/wp5_idempotency/` | 未闭合：机制↔桥同源绿；渲染层缺位 |
| f28-C7 | `test_reports/f28/wp6_kernel/kernel_decision.json` | 已完成（不触核 + 指纹留痕） |
| f28-C8 | `test_reports/f28/wp7_closure/` | 未闭合（无通道 B / 无回退演练） |

---

## 九、W1-MODE 第二批（2026-11-02）

| 判据 | 证据 | 结果（三值） |
|---|---|---|
| f28-C3 | `wp2_bridge/` + `test_u0_bridge_f26_f28_routes.py` | 部分：handler 已接桥源码（35 路由，冻结 17 不动）；共享桥未重启 → 真机 404 |
| f28-C4 | `wp3_chatbox/`（16 passed） | 部分：菜单 3 项 + 锚 + 桥接线；live 未取证（无消息 fixture） |
| f28-C5 | `wp4_topics/`（6 passed） | 部分：呈现锚 + i18n；数据源未就绪（徽标默认不显示）；`useTopic.ts` 零改动 |
| f28-C6 | `wp5_idempotency/` | 未闭合：机制↔桥同源绿；渲染层实际调用链未端到端 |
| f28-C8 | `wp7_closure/` | 未闭合（通道 B 未完成） |

---

## 十、SI 私面补证（2026-11-02）

| 判据 | 证据 | 结果（三值） |
|---|---|---|
| f28-C3 路由挂载 | `test_reports/f28/wp2_bridge/si_route_hit.json` | 部分：revert/fork/unrevert/title 均 502（桥已转发，SI 核未就绪），非 404 |
| f28-C2/C6 | `wp1_mechanism/`、`wp5_idempotency/` | 未变：机制↔桥同源；渲染层端到端仍缺 |
| 说明 | `si_cleanup.json` | SI 私面替代覆盖，非共享面执行 |

---

## 十一、共享桥新码端到端（2026-11-02 晚）

| 判据 | 证据 | 结果 |
|---|---|---|
| f28-C3 端到端 | `wp3_chatbox/f28_c3_real_messages.json` | **绿**：create 200 / title 200 / revert 200 / fork 200（child `ses_e62fa2428ffe61snFXPe6rKj9o`）/ unrevert 200；message 投影 200 |
| f28-C4/C5 CDP | `wp3_chatbox/f28_cdp_anchors.json` | **未判定**：UI 会话列表无条目（reload 后列表未加载），`data-eureka-capability`=0、`data-eureka-topic-state`=0 → 当前不可判定（非产品红） |
| 桥前置 | `f26/w1/bridge_restart.json` | 新桥 39560 激活新路由 |

---

## 十二、UI fixture 诊断（2026-11-02 晚）

| 项 | 证据 | 结果 |
|---|---|---|
| 会话列表 | `wp3_chatbox/f28_ui_fixture.json` | 列表**有 15 项**（此前 `open=false` 为探针误判） |
| 消息/menubar | `wp3_chatbox/dom_diag.json` | `暂无委派` + **「Eureka Agent 未绑定模型」** → 无法发消息，`caps=0/states=0` |
| 归因 | 同上 | **环境前置缺失（模型未绑定）**，非 f28 产品红、非器械假红（选择器/列表已命中） |
| 红先证 | `f28_ui_fixture.json`（`bogus`/反事实） | 判据非恒真 |

---

## 十八、C5 接线叶（2026-11-03）

| 判据 | 证据 | 结果 |
|---|---|---|
| C5 数据链（桥 → 渲染层） | `test_reports/f28/w1/c5_wire_20261103/c5_live.json` | **已闭合**：UI revert/fork 桥 200；`metadata.eurekaTopicState` 实测 `revert`/`fork` |
| C5 呈现链（Topics → anchor） | `c5_home_revert_badge.png` / `c5_home_fork_badge.png` | **已闭合（home 挂载面）**：anchor=1，两态 `revert`→`fork` |
| C5 agents 页 anchor | `c5_live.json#agents_structural` | **未闭合（结构阻塞）**：`.sessions-tab=true` / `.topics-tab=false` / anchor=0；`SessionItem.tsx` 不在 H 组授权面 → **已由 §十八-2 闭合（2026-11-03）** |
| 红先证 / 器械自检 | `check_c5.py red|green`、`red_first_live_RED.txt`、`green_live.txt` | RED 5 AssertionError / GREEN 20/20 PASS |
| f26 三档回归 | `c5_live.json#tiers_observed` | `command/madness/sage` 均观测，未回退 |

> 变更档 = `.trae/documents/20261103_模块8_f28Topics状态数据链接线.md`；C5 三值 = **未闭合（结构性阻塞）**，最后一跳需授权 `SessionItem.tsx`（建议选项 A：单文件 ~10 行，数据链已就绪）。

---

## 十八-2、C5 最后一跳：agents 页会话行徽标（2026-11-03）

| 判据 | 证据 | 结果 |
|---|---|---|
| C5 agents 页 anchor（真实 UI revert） | `test_reports/f28/w1/c5_agents_20261103/c5_agents_live.json#after_revert` + `c5_agents_revert.png` | **已闭合**：命中 **1**，值 `revert`，文案非空；仅活动会话行 |
| C5 agents 页 anchor（真实 UI fork） | 同上 `#after_fork` + `c5_agents_fork.png` | **已闭合**：命中 **1**，值 `fork` |
| 数据链（沿用） | `#after_revert.topicMeta` / `#after_fork.topicMeta` | **已闭合**：`metadata.eurekaTopicState` 实测两态；桥 revert/fork 均 200 |
| 回归 home 两态 | `#home_revert` / `#home_fork` | **未回退**：`revert` → `fork` 仍可见 |
| 回归 无状态会话行布局 | `inactive_geo(pre)==inactive_geo(final)` | **未变化**：15 行几何一致（34×190），除活动行外 badge=0 |
| 回归 f26 三档 | `#tiers_observed` | **未回退**：`command/madness/sage` |
| 红先证（两跑） | `check_c5_agents.py red|green`、`red_first_RED.txt`、`green.txt` | RED 6 AssertionError（rc=0）/ GREEN 25/25 PASS（rc=0） |
| 器械自检 | `#self_check` | `page_is_agents` / `sessions_root` / `rows=15` / `badge_hits=1` / needle 三面 / `ui_round_id` 全 true |
| 通道 A | `typecheck:web` | 仅 2 条既有测试文件错误；本次改动零错误 |

> 变更档 = `.trae/documents/20261103_模块8_f28agents会话行Topics徽标.md`；改动面 = `R/pages/agents/components/SessionItem.tsx` 单文件（徽标渲染区段，`F78FF30C…` → `F53A0391…`）。**C5 三面（数据链 / home 呈现 / agents 呈现）全部已闭合**；f28 支线整体闭合仍由上级/GN-004/人类裁定。

---

## 十九、收口预审 rev.2（2026-11-03）

> **权威证据**：`test_reports/f28/closeout_package.md`（rev.2）+ `public_fingerprint_snapshot_20261103.json`。
> **GN-004**：首轮 `阻断` → rev.2 `警示放行`（`task_id = ses_e5e5d6337ffed6elt5cQizdkcV`，resume 复审；可呈人类裁决，**不可签收**）。
> **重要口径**：C5 三面成立 ≠ C5 判据整体闭合 ≠ f28 闭合；**f28 目前无一条判据整条「已闭合」**。

| 判据 | 三值（rev.2） | 说明 |
|---|---|---|
| C1 能力矩阵与融汇设计 | **未闭合** | `w0/` 设计基线在案；WP0 未正式收口、矩阵穷尽无机判、契约判定未冻结 |
| C2 机制层能力语义与幂等 | **未闭合** | 键派生纯函数绿；能力语义未落、运行时幂等未测；键派生生产无消费者 |
| C3 桥层核能力贯通 | **未闭合（部分达成）** | 真机 revert/unrevert/fork/title 200；**compact 无 200 + 需 providerID/modelID**；生产 handler 裸转发未消费 capability bridge/keys；账本未落 |
| C4 渲染层 chatbox 融汇 | **未闭合** | C4-a/b/c/d 成立；C4-e 为口径问题（归 f29）；原生项接桥判据未对齐 |
| C5 渲染层会话栏融汇 | **未闭合（三面呈现成立）** | 数据链/agents/home 注入式呈现成立；项集合一致性、reload 持久化、f29 对账缺 |
| C6 跨层幂等贯通 + 三处一致性 | **未闭合** | 渲染层不传幂等键；桥层无持久化账本；**「同源」仅为测试契约，生产无消费者**；重复 fork 未去重 |
| C7 触核可控 + 契约零未授权改动 | **当前不可判定** | 触核判定 + `session.ts` 单文件哈希（弱）；public 无改前基线（窗口内有他车道 mtime 变动） |
| C8 双通道全绿 + 回退可执行 | **未闭合** | 无回退演练；回退清单不完整（缺渲染层 7 文件 + i18n）；无双通道聚合；**i18n 键序为 f28 自身通道 A 红** |

**WP 三值**：WP0 未闭合 / WP1 未闭合 / WP2 未闭合（部分达成）/ WP3 未闭合 / WP4 未闭合（三面呈现成立）/ WP5 未闭合 / WP6 当前不可判定（全树指纹无基线）/ WP7 未闭合。

**闸门包**：Q1（C1）/ Q2（C2）/ Q3（C3）/ Q4（C4）/ Q5（C5）/ Q6（C6，明示价值损失）/ Q7（C7+C8）；总体 A 分阶段 / B 收窄并逐项写明价值损失 / C 维持现状。**均待人类裁决。**

**本叶未做**：未起 dev、未碰共享核/桥/Cherry、未改 `public/`/cherry/`opencode/`/`modules/`、未 git；未修 i18n 键序（受不改 cherry 约束）。

---

## 二十、做干净批（2026-11-04）

> 权威入口：`test_reports/f28/w1/clean_20261103/README.md`。**f28 整体仍未闭合、不可签收。**

| 判据/项 | 三值（本轮后） | 证据 |
|---|---|---|
| C3 compact | **达成（compact 子项）** | 私有桥→共享核 `summarize` 无 body **200 true**（`channel_b_live.json`） |
| C3 桥层账本 | **最小落地** | `u0_capability_ledger.py`；`capability_ledger.jsonl` 3 行 |
| C6 重复 fork | **已去重** | 同 key 两次 → 同 child `ses_e5d903311ffe...`；旧桥两 child（红先证） |
| C6 渲染层传键 | **已改（静态）** | `useMessageOperations.ts`：`X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key` |
| C8 i18n f28 自身红 | **已清零** | `i18n_order_compare.txt`：f28 未排序 3→0；剩余 `message.subagent` 为他车道 |
| C8 回退清单 | **已补全** | `rollback_manifest.md`（渲染 7 + i18n 3 + 模块） |
| C8 回退演练 | **已执行（沙箱）** | `rollback_drill.json` verdict=true；6 pre 文件逐字节一致；桥 py_compile OK |
| C8 双通道聚合 | **已补** | `README.md §三`（机制→桥→渲染→核） |
| C7 public | **当前不可判定（强化）** | 聚合 `CACF58…7830` 与 11-03 快照逐文件一致；仍无 pre-f28 baseline |
| C7 触核 | **弱闭合（强化）** | `opencode/**` 6123 文件自 11-01 零修改（newest 10-24） |
| C1/C2/C4/C5 | **未闭合** | 残余清单见 `README.md §四`；C2 令牌未释放 |

**事故登记**：共享核 4096 于 01:22:19 由 guardian respawn（17984→25096），本叶未执行 kill/restart，负载间接触发（`README.md §六`）。

**本叶边界**：只改 H 组 + f28 自有模块；未改 `public/`/`opencode/`/`messageThunk.ts`/`useTopic.ts`/`Sessions.tsx`；未重启共享桥；dev-26 按 PID 精确清理。


---

## 二十一、clean2 复核（2026-11-04）

> 权威入口：`test_reports/f28/w1/clean2_20261103/README.md` / `gate_package.md`。**f28 整体仍未闭合、不可签收。**

| 判据 | 三值（本轮后） | 说明 |
|---|---|---|
| C1 能力矩阵与融汇设计 | **未闭合** | 残余同 rev.2（WP0 正式收口 / 矩阵穷尽机判 / 意图对齐冻结） |
| C2 机制层能力语义与幂等 | **未闭合** | `模块3` 令牌未释放；能力语义/运行时幂等未落 |
| C3 桥层核能力贯通 | **未闭合（机器面达成，待 GN-004 T3）** | 9 handler 消费 `CAPABILITY_ROUTES`；12 矩阵 / 9 handler / 11 有核路径 / 10 唯一 method+path；真机 200/403；待 GN-004 T3 |
| C4 渲染层 chatbox 融汇 | **未闭合** | C4-e 归 f29；判据范围口径待裁 |
| C5 渲染层会话栏融汇 | **未闭合** | 三面呈现成立；项集合/reload/f29 对账缺 |
| C6 跨层幂等贯通 | **未闭合（fork 子项达成，限新码桥测试面；部署面 8770 仍旧码）** | 真实 UI 头取证 + 同 key 同 child + 旧桥两 child 红先证；账本失效边/跨层其余能力残余 |
| C7 触核可控 + 契约零未授权 | **当前不可判定（public 半项）** | public 与 11-03 快照一致；无 pre-f28 基线；git 无 commit |
| C8 双通道 + 回退 | **未闭合（通道 B 渲染面达成；回退判据未达成）** | 渲染面 MDLT 达成；回退演练修正（drill verdict=true，但 **回退判据未达成**）；他车道 i18n 红阻断全局全绿 |

**红先证 / 自检**：路由表 RED 3 AssertionError；旧桥两 child（`same_child=false`，两 child `kernel GET` 均 200）；MDLT 自检 textarea/ DOM / 核 needle / menubar / 捕获请求 / 账本行全成立。

| C3 架构残余 | **待人类/Geass** | `模块0 → 模块3` 直接 import（I4/红线 5）；`map_error` 仅测试消费 |

**偏差登记**：`test_f28_capability_ledger.py` 断言更新未做改前快照（仅测试断言，非生产）；上一轮 `rollback_drill.py` 的 `routes_removed` 假绿已在 `rollback_drill2.py` 修正。

---

## 二十二、C1 叶 · WP0 正式收口（2026-11-04，append-only）

> 权威证据：`test_reports/f28/wp0_design/README.md`。**C1 闭合 = 设计面闭合；f28 整体仍未闭合、不可签收。**

| 项 | 三值 | 独立证据 |
|---|---|---|
| f28-C1 能力矩阵与融汇设计 | **已闭合（设计面）** | `capability_matrix_frozen.md` + `intent_alignment_frozen.md` + `matrix_exhaustive.json` |
| WP0 | **已闭合（设计面）** | 同上 + `contract_decision.json` + `kernel_touch_decision.json` |
| 矩阵穷尽机判 | **绿** | `check_matrix_exhaustive.py`（GREEN 两跑 `pytest_or_run.txt`） |
| 红先证 | **非恒真** | `red_first.txt`：`F28_WP0_RED=extra` / `=missing` 均 AssertionError + rc=1 |
| 触核判定 | **不触核** | `kernel_touch_decision.json`（V2=不适用；session.ts sha256 `e7cd3f89…47c75`） |
| 契约判定 | **无需 public 变更** | `contract_decision.json`（条件闸门 G-C1-1 待裁，未写 public/） |

**机判计数**：核 in-scope 10 唯一 method+path（11 有核路径条目）/ 矩阵行 12 / `CAPABILITIES` 12 / `CAPABILITY_ROUTES` 12 / `session.ts` 28 路由（out 18）/ chatbox 12 按钮 + 24 下拉 key / 会话栏 27 key / eureka 锚点 `{revert,compact,fork}`。

**等价证据认定**：人类 2026-11-03 Q1-A + 批次 L-C1 → `test_reports/f28/w0/` 认定为 `wp0_design/` 等价证据（不重跑、原件只读）；冻结纠偏 5 项见 `wp0_design/README.md §三`。

**残余（归后续，不掩盖）**：R1 `regenerate` 路由字面哨兵 → C3；R2 `unrevert` UI 触发点 → C5；R3 `part.delete` 保留原生（设计登记）；R4 I4 跨模块 import → C3/人类或 Geass（G-C1-1）；R5 核全树无 pre-f28 基线（C7 弱闭合不变）。

**本叶边界**：只写 `wp0_design/` + 四锚 append-only；未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享核/桥；未 git；未调用 question。

---

## 二十三、全量补干净批（2026-11-04，append-only）

> **历史声明**：本节取代 §三 CP 表与 §十九/§二十一的历史状态；§三/§十九/§二十一 保留原文供回溯。
> 权威入口：`test_reports/f28/w1/clean2_20261103/`（前序）+ 本批六叶证据目录；批次变更档 = `.trae/documents/20261104_模块0_f28全量补干净.md`。
> **f28 整体仍未闭合、不可签收**；本表如实登记达成/残余。

| 判据 | 三值（本批后） | 独立证据（可复算） |
|---|---|---|
| C1 | **已闭合（设计面）** | `test_reports/f28/wp0_design/{README,capability_matrix_frozen,intent_alignment_frozen,contract_decision.json,kernel_touch_decision.json,matrix_exhaustive.json,red_first.txt}` |
| C2 | **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）** | `modules/模块3_控制面闸门/capability_semantics.py` + `test_capability_semantics.py`；`test_reports/f28/wp1_mechanism/{README,pytest_green.txt,pytest_red_first.txt,runtime_idempotency_link.md}` |
| C3 | **未闭合（compact 200 已观测；MDLT v2 正式 BLOCKED(resource)；架构残余）** | `test_reports/f28/w1/prod_8770_20261104/{c3_compact.json,preflight.json,run_summary.json}`；正式四值 = BLOCKED(resource)；残余 `map_error` test-only + I4（G-C1-1） |
| C4 | **已闭合（rev.2 收窄；人类 2026-11-04 任务指令授权）** | `test_reports/f28/w1/c45_20261104/{c4_narrowed.json,check_c4.py,red_first.txt,README.md}`；授权原文见 README / `f29_reconcile.md §五` |
| C5 | **未闭合（2/3）** | 项集合 `c45_20261104/item_sets.json`（源 = 冻结矩阵）；f29 `f29_reconcile.md`；reload `mdlt_live.json` = **BLOCKED(resource)** |
| C6 | **未闭合（新码 28770 live PASS；8770 部署面仍旧码；PROD 正式 BLOCKED(resource)）** | `test_reports/f28/wp5_idempotency/{live_28770.json,pytest_green.txt,pytest_red_first.txt,README.md}` + `prod_8770_20261104/c6_fork_same_key.json`；部署差异见 spec §16.3 G-C6-1 |
| C7 | **当前不可判定（public 半项；登记义务闭合）** | `test_reports/f28/w1/c7c8_20261104/{c7_no_baseline.json,public_aggregate.txt,c7_window_conflicts.md,git_evidence.txt}` |
| C8 | **未闭合（i18n 他车道 + typecheck 基线）** | `c7c8_20261104/{i18n_check_rerun.txt,i18n_attribution.md,message_subagent_sort.patch,typecheck_web_rerun.txt,typecheck_node_rerun.txt,dual_channel.md,rollback_drill_20261104.json,rollback_status.json}` |

**红先证两跑（本批）**：
- C1：`F28_WP0_RED=extra|missing` → AssertionError + rc=1；GREEN rc=0。
- C2：`F28_SEMANTICS_RED=1` → 2 failed（AssertionError）；GREEN 26 passed / 2 skipped。
- C6：`F28_CLEAN_RED=1` / `F28_WP5_RED_FIRST=1` / `F28_ROUTE_RED=1` → 7 failed（期望 AssertionError）；GREEN 63 passed / 8 skipped / 67 subtests；live 反事实 `c1 != c2` → AssertionError。
- C45：项集合 RED 两反事实（遗漏 pin / 注入 ghost-item）均失败；GREEN PASS。
- C78：回退 drill 反事实「pre 代码存在 `invalidate_session`」→ AssertionError；新 C6 测试在 pre 上真失败（5 failed/12 passed、10 failed/8 passed）。

**生产复跑四值（GN-004 S4 修正后）**：正式 = **BLOCKED(resource)**（avail 5347.5 < 6144）；**C3 附带观测** = compact 200 true；**C6 附带观测** = 同 key 同 child（逐字 `ses_e5a8e2e71ffe3N1m7ryWW19aYE`）；器械自检全 PASS；清理 PASS。附带观测不计入 MDLT v2 PASS；升格需 `free ≥6144MB` 窗口 + 同一探针（≤120s）复跑。

**已知偏差登记**：
1. C5-2 MDLT 资源轮询 240s 超过 MDLT v2「单案 ≤120s」口径（执行叶为等资源窗超时；已登记为流程偏差，不据此判产品红）。
2. C6 私有桥 live 21s；8770 部署面仍旧码（未重启，人类约束）。
3. C7 opencode 文件计数口径（本批 8113 vs clean2 6123）未统一文档化，已登记。
4. C45 单测沿用 `--project renderer`（jsdom）先例；renderer-browser include 在 A 组 token 文件（不可写），已登记。

**本批边界**：未写 `public/`；未改 `opencode/` / `useTopic.ts` / `Sessions.tsx`；未重启共享核 4096 / 桥 8770；未 git；dev-32 已按 PID 精确清理；共享 owner 前后不变（4096=25096 / 8770=23848 / 23333=26436）。

---

## 二十四、C1 叶追补 · GN-004 T3 H1/H2 整改（2026-11-04，append-only）

> 权威证据：`test_reports/f28/wp0_design/README.md §九-2`。**C1/WP0 仍为「已闭合（设计面）」；f28 整体未闭合。**

| 项 | 三值 | 独立证据 |
|---|---|---|
| H1 C5 矩阵源冲突 | **已修** | `capability_matrix_frozen.md §四-2`（spec C5 原文 5 项 + `f28_wiring`：in 5 / out(native) 4）；`intent_alignment_frozen.md §三` |
| H2 compact 键漂移 | **已修** | `capability_matrix_frozen.md §二/§五` → `content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`；`u0_http_bridge.py:385-413,3601-3606` |
| O3 残余 | **未解决（如实登记）** | 编辑既有 part / 切换 provider-model 不改消息 id 序列 → 同键回放；本批无资源窗重跑 live |
| 机判（H1+H2） | **绿** | `matrix_exhaustive.json` 新增 `c5_matrix_source_of_truth` / `compact_key_matches_implementation` |
| 红先证 | **非恒真** | `red_first.txt`：`c5-missing` / `c5-extra` / `compact-old` 均 AssertionError + rc=1；GREEN 复跑 rc=0 |

**计数**：C5 冻结表 9 行（spec 5 + 证据 4）；`f28_wiring=in` 5 / `out(native)` 4；compact 公式与实现一致。

**边界**：只改 `wp0_design/` + 四锚 append-only；未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享面；未 git；未调用 question。

## 残余 live 收口批（2026-11-04，append-only）

| 判据 | 三值 | 证据 |
|---|---|---|
| C3 compact 生产面 | **已闭合（生产面；架构残余 G-C1-1）** | `residual_live_20261104/c3_compact.json`：无 body → 200 `{"data":true}`；compaction `0→1`；23.9s；残余 `map_error` test-only + I4 |
| C6 跨层幂等（8770 新码） | **已闭合（本叶 scope；O3 / 跨进程残余）** | `c6_fork_tombstone.json`：同 key 同 child；桥删/核删后同 key 均新 child；revert ×2 同 target；compact ×2 回放计数不变；内容边界键；O3 / 跨进程 in-flight 未覆盖 |
| C2 机制语义 + 运行时 | **未闭合（机制侧达成；无生产消费者）** | `c2_semantics_check.json`：12/12 + validate + RED；`production_hits=[]`（8770 未加载语义模块） |
| C5-2 reload 持久化 | **BLOCKED(resource)** | `mdlt_c52.json`：前置门端口/eureka/路由/provider/输入 PASS，资源 free 4543.6MB < 6144 → 未注入；实现+单测 40 passed + RED（C45） |
| C8 i18n | **未闭合（他车道）** | `i18n_check_rerun.txt` exit 1；唯一红 `message.subagent` 三语言各 1 处；f28 键 parent_sorted |
| C8 typecheck | **未闭合（既有基线）** | `typecheck_web_rerun.txt` 2 条（R2C1DetailSafe 测试）；`typecheck_node_rerun.txt` 1 条（R9BusContract 测试）；f28 零错误 |
| C8 双通道 | **未闭合** | C3/C6 PASS；C5-2 BLOCKED；i18n/typecheck 未全绿 |

**红先证**：C2 语义 RED 2 failed / rc=1；C6 单元 RED 7 failed / rc=1；C5-2 观测动作未发生 → 不报红/绿。
**边界**：只写 `residual_live_20261104/` + 四锚 append-only；未写 `public/`/`opencode/`/`cherry`/`modules` 生产源码；未重启共享面；dev-34 已按 PID 精确清理。
**结论**：C3/C6 生产面闭合；C2/C5-2/C8 残余；f28 不可签收。

---

## 补充：C2 生产消费 + C5-2 reload 实证（2026-11-04，append-only）

> 范围：C2/C3/C5-2/C6。**f28 整体未闭合、不可签收。**

### C2（机制语义 → 生产只读消费者）

- [x] 生产导入即消费：`u0_http_bridge` 导入链加载 `模块3_控制面闸门.capability_semantics` 并执行 `validate_semantics()`（fail-closed）。
- [x] 只读投影：`capability_semantics_projection()` 每次重新校验当前投影源；`GET /api/capability/semantics` 返回 12 项 / `semanticVersion=1.1.0` / 唯一 `keySource`。
- [x] 通道 A：新增测试 8 passed / 1 skipped；RED 1 failed；既有桥/路由/语义回归 55 passed；`test_u0_http_bridge.py` 71 passed。
- [x] 运行时证据（`c2_consumer_live.json`）：A 新进程导入消费（12/1.1.0/route_present）；B 新生产实例 HTTP 200/12（owner=自身 PID）；C 8770 旧码 404 负对照；D 篡改源 → `AssertionError`。
- [ ] **8770 生效**：运行中 PID 23416 为改码前进程 → **待协同重启窗口**（G-C2-8770-1），本项不勾选。
- [ ] I4 残余：新增 `模块0 → 模块3` 只读 import 与既有 G-C1-1 同类 → 待人类/组级裁（G-C2-I4-1）。

### C5-2（reload 持久化，四值 PASS）

- [x] 前置门：端口三源一致 / agent API / eureka / 路由 / provider / 输入口 / 资源（free 6528.6MB，RSS 36.4MB）全 PASS。
- [x] 真实回合：textarea 注入 42 字符 + Enter；DOM needle 与核消息 needle 双命中。
- [x] fork：`[data-eureka-topic-state]=fork` + localStorage（实测键 `eureka:topic-state:agent-session:<topic>`）= `fork`；Fetch 实捕 `POST 8770/api/session/<sid>/fork` 且带幂等头。
- [x] reload(fork)：`timeOrigin` 变 + `navType=reload`；徽标与 localStorage 保留。
- [x] revert：徽标 `revert` + localStorage `revert`；reload 后保留（同上器械自检）。
- [x] 清理：unrevert / localStorage 清除 / 核侧 `F28C52-*` 会话删除（leftover=0）/ dev-34 精确清理 / 共享 owner 不变。
- [x] 单案 43.6s（≤120s）、总 43.6s（≤300s）。

### C3 / C6 回归（8770 生产面）

- [x] C3：`summarize` 无 body → 200 `{"data":true}`；compaction `0→1 / 0→1`；20.7s。
- [x] C6：同 key 同 child；桥删 → 新 child（tombstone）；核删 → 新 child（liveness）；revert 同 target；compact 同内容边界回放 `1→1→1`；canonical 键无旧 `:session`；1.4s。
- [x] 清理 PASS、owner 不变。

### C8

- [ ] i18n/typecheck 他车道红未在本叶修复 → 未改判，不称双通道全绿。

---

## 补充：URSL P2c 一等撤销 UI 证据（2026-11-05，append-only）

> 范围：f28 H 组 UI 呈现面（C4/C5 回填）。**f28 整体未闭合、不可签收。**

- [x] 入口：撤销子菜单覆盖 action/turn/checkpoint/selection（默认 turn）+ preempt 变体；重做与恢复安全点入口可达。
- [x] 收据面板：`UndoReceipt`/`RecoveryReceipt` 字段呈现；`OUT_OF_SCOPE` 非空渲染独立区块且计数可见；`BlockedOutcome` 独立终态面板。
- [x] 接线：`useUrslUndoActions` 仅构造 `UndoIntent`/`RecoveryIntent` 并 POST 到桥路径；无渲染层语义编译/回滚。
- [x] browser-mode：10 passed；红先证 RED 4 failed / GREEN 10 passed；器械自检 PASS；`public/schema/undo` 指纹清单在盘。
- [ ] 桥端点 `POST /api/session/:sid/undo|recovery` 不存在 → 运行时 BLOCKED（闸门包 G-P2C-1）。
- [ ] `vitest.config.ts` browser include 未登记新测试 → 闸门包 G-P2C-2。
- [ ] live MDLT 未执行（无桥端点为前置 BLOCKED，不报假绿）。
- **证据**：`test_reports/ursl/p2c_ui_20261105/{SUMMARY.md,green.txt,red_output.txt,red_first.json,self_check.json}`。

---

## 二十五、W4-M2 · Q3/Q5/Q6/Q7 + madoka 令牌消费（2026-11-08，append-only）

> 范围：C3（Q3）/ C5（Q5）/ C6（Q6）/ C7+C8（Q7）+ madoka 令牌消费。**f28 整体仍未闭合、不可签收。**
> 人类裁决：Q3=B / Q5=B / Q6=B / Q7=投资补证。brief = `ledger/w4m2_impl_brief.md`；变更档 = `.trae/documents/20261108_模块0_f28W4M2_Q3Q5Q6Q7实现.md`。
> 本批**不跑 live**；全部静态证据经 F40 唯一入口。

| 判据 | 三值（本批后） | 独立证据（可复算） |
|---|---|---|
| **C3 / Q3** 生产 `map_error` 消费 | **代码+静态 GREEN（live 未跑）** | `test_reports/f28/w4m2/py_green`（18P/4S）；`py_red`（3F 预期）；语义载荷 + internal code |
| **C5 / Q5** 缓存回收 + home 路径 | **代码+静态 GREEN（live 未跑）** | `c5_green2`（20P）；`c5_red2`（1F 预期）；`c5_ops_green`（16P） |
| **C6 / Q6** 内容哈希 + provider-model 键 + 锁 + 旧账本迁移 | **代码+静态 GREEN（live 未跑；旧 live 证据作废）** | `py_green` + `py_regress`（58P/5S/35 sub） |
| madoka 令牌消费（f26 门控） | **代码+静态 GREEN** | `py_green` madoka 3 用例（chat 态 503 `madoka_inactive`） |
| **C7** public 授权台账 | **补证骨架；C7 仍当前不可判定** | `w4m2/c7_public_authorization_ledger.md`（sha256 待 Geass） |
| **C8** typecheck/smoke | **smoke PASS；typecheck BLOCKED(resource)** | `import_smoke2` PASS（8 checks）；`typecheck_web` 1722.4MB / `typecheck_node` ≈1559MB BLOCKED |

**红先证（两跑制）**：Python `F28_W4M2_RED_FIRST=1` → 3 failed / 19 passed（rc=1）；cherry `F28_W4M2_C5_RED=1` → 1 failed（rc=1）。GREEN 分别 18P/4S、20P。

**残余（不掩盖）**：C3/C5/C6/madoka live 未跑；Q6 键格式变更 → 旧 C6 live 证据作废、需重跑；跨进程锁超时降级；旧账本迁移=失效（非保留回放）；8770 部署面未生效（TK-6 协同）；C8 typecheck BLOCKED；C7 逐文件 sha256 待 Geass/人类。

**本批边界**：未写 `public/` / `current-note` / `opencode/` / f26 madoka 写面；未重启共享核/桥；未 git；未调用 question。



---

## F03-DEPLOY · 部署窗证据闸门（F-03=A，2026-11-09，append-only）

- [x] 静默窗（0 客户端/无 dev/无 electron/相关支线 RELEASED）—— `f03_deploy/pre_deploy/preflight.json`
- [x] 精确 PID 停止桥树、排除 kernel/guardian —— `f03_deploy/restart/restart_result.json`
- [x] 核 4096 owner 前后 21340、23333 前后 absent —— `f03_deploy/verify/verify_result.json`
- [x] F40 PASS（healthz/semantics/Q3/Q6 迁移幂等/madoka/多 UI SSE/lease/单核）—— `f03_deploy/f40_verify/**`
- [x] DF-1：活跃旧键 0、迁移 `[]`、账本不增 —— `verify_result.json.checks.q6_*`
- [x] 回滚就绪：代码文件 snapshot==head（all_code_match=True）—— `f03_deploy/rollback/rollback_readiness.json`
- [ ] Q6 live compact（8770 生产面）—— **UNDECIDABLE**（常规档位 `compaction_not_exposed`；未切档）
- [ ] DF-2 原始字节基线 —— **残余（不可得）**，补救=head 字节快照 + 反向改码配方
- [ ] F05-D10 live —— 超本叶（f24）
- **结论：部署面达成；f28 仍未闭合、不可签收（本闸门不解 C5/C7/C8）。**
