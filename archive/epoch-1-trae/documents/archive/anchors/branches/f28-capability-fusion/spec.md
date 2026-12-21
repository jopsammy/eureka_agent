# f28 · 能力融汇 —— 定形面（spec.md）

> **锚位**：本文件是 S5 支线 **f28（能力融汇）** 的**四锚点之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md）。另有 `note.md`（跨断面接力）。
> **spec 层级**：**中层语义级**（f28 = 一个「整体方案」，见 `03_S5规划优质实践记录.md §七`）。落地产出按**工作包级**展开（结构面 topology.md）。
> **读者**：验证者、GN-004、人类。**技术设计与组织方案分别落 topology.md / tasks.md，不混入本文件。**
> **生命周期**：**基线（少变）**。
> **上游（必读，已冻结）**：`.trae/specs/s5-finalization/`（spec.md / topology.md / tasks.md / checklist.md）。**本支线须与上游四锚一致**——尤其 topology §一/§三 f28 行、§四 冲突图、§6.3 文件所有权图、§六 调度、§十 回退。
> **依据**：`人类S5前备忘笔记.md` 点 17（核回滚/压缩/分叉 + cherry chatbox·会话栏能力 → 机制/桥/渲染；幂等架构原则；「合理地融汇贯通，而不是一根筋地搬过来」）；`03_S5规划优质实践记录.md` §六（落地深化）/§七（整体方案与 spec 层级）；`02_S5_Spec方法论建设总纲.md` §4.6/§4.7/§4.8。
> **效力来源**：S5 人类裁决 ①（S5 覆盖备忘点全部）、⑧（核零改动松动=按支线一次性授权 + [V]）、⑲（eureka/chat=同会话+上下文保留，与 f26 边界）、㉔（委派深度支线自定）、㉖（支线=整体方案）。
> **修订记录 v1（2026-10-15）**：初版——工作包级落地深化，对齐 S5 四锚 v4（9 支）。
> **修订记录 v2（2026-10-15）· 跨单元一致性就地修正**：**F6** §五 输入5 与 §七 接口表 f23 行补登记「消费 f23 P-04 段栈装配契约」；**F3** I7/§五/§七/§八/§九 madoka 串行令牌校正为 `f26 → f28`（f29 无 madoka 写面，不占）。详见 `topology.md §十四` 变更区。
> **修订记录 v3（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（上游 s5 topology f28 行 §一/§三、冲突图 §四、文件所有权图 §6.3、调度 §六、装置 §6.2、回退 §十）；**本节号同步含他锚引用**（同批改 tasks/checklist/note 三锚）。

---

## 〇、Why

f28 是 S5 收尾的「能力融汇」支线。备忘点 17 要的不是「把核的按钮抄一遍」，而是一次**从用户意图对齐出发的融汇贯通**：

- **核侧已有**：`opencode` / `opencode` 桌面版具备**回滚对话（revert/unrevert）**、**压缩对话（compact/summarize）**、**分叉（fork）**，以及会话标题（title/update）、消息删除/编辑（deleteMessage/deletePart/updatePart）等原语（`opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts` + `opencode/packages/core/src/session/{revert,compaction}.ts`）。
- **cherry 原生 chatbox 已有**：删除聊天、修改输入/输出、重生成、导出（图片/md/word/notion/yuque…）、多选、分支（new-branch）、翻译、保存等（`pages/home/Messages/MessageMenubar.tsx`）。
- **cherry 原生会话栏已有**：编辑话题名、导出、重新生成话题名、固定、清除消息等（`pages/home/Tabs/components/Topics.tsx`）。
- **eureka 侧现状**：**这些能力在 eureka 会话上「现在是没有的」**（备忘点 17 原文）——它们散落在核与 cherry 两处原生实现里，未被融汇进 eureka 的**机制（madoka）/ 桥（U0）/ 渲染（cherry）**三层。

**为什么必须是一个「整体方案」**：同一项用户能力（如「回滚到某条消息」）要**同时**在三处立起——机制层定义其在 eureka 语义下的边界与幂等键、桥层把它经核路由暴露为稳定端点、渲染层把它摆进用户能自然触发的位置。若把机制/桥/渲染拆成三条支线，会出现：三处各自理解能力语义（双源漂移）、幂等键不一致（重复触发产生重复副作用）、UI 与端点形状对不齐——正是人类教训三（`§七`）禁止的「局部最优解 / 割裂融汇贯通」。故 **f28 = 一条支线**，内部再拆工作包与并行委派。

**幂等是硬内核**（备忘点 17 原文「注意幂等架构的原则」）：能力在**重复触发**下必须收敛到同一状态（重复 revert 到同一 messageID、重复 compact、重复 fork 不产生分叉堆积）；且**机制/桥/渲染三处的幂等键必须同源**——这是本支线的闭合判据核心。

## 一、目的与价值

- **总目的**：把核能力（回滚/压缩/分叉）与 cherry 能力（chatbox 菜单 / 会话栏）**融汇贯通**到 eureka 的**机制 / 桥 / 渲染**三处，且**幂等**——即「同一套能力，三处一致，重复即收敛」。
- **人类可感价值**：
  - 「我能在 eureka 会话里像用原生 chatbox 一样回滚、压缩、分叉、改话题名，但它们是 eureka 的能力、走 eureka 的机制与桥。」
  - 「我重复点同一个按钮，不会产生两份会话 / 两次回滚 / 两条分叉。」
- **价值判据**：核回滚/压缩/分叉 + cherry chatbox/会话栏能力**在机制·桥·渲染贯通**；**幂等**；融汇是**用户意图对齐**的设计（不是两套按钮并列）。

## 二、不变量（基线，少变）

| # | 不变量 | 来源 |
|---|---|---|
| I1 | **核 `opencode/` 默认零改动**：S5 起允许**授权定向改核**——**按支线一次性授权**（f28 范围内自决 + 变更留痕 + 回归，超范围再请示）＋ **[V] V2**。f28 **设计上优先经 U0 桥消费核既有路由**；**仅当贯通确需改动核**时，才在授权内定向改动并登记 `[V] V2`。 | S5 I1 / 裁决⑧ |
| I2 | **幂等架构**：同一能力**重复触发必须幂等**（收敛到同一状态，不产生重复副作用）；**幂等键在机制/桥/渲染三处同源**（由 WP0 冻结的能力矩阵钉死）。 | 备忘点 17 / 本支线核心 |
| I3 | **`public/` 契约保护**：任何对 `public/` 下文件的删除/修改/覆盖/移动**必须先走 s0601**，不得直接编辑；**不存在「零引用即可删除」的例外**。未走 s0601 时相关契约文件须逐字节不变（指纹核对）。 | rules-0 §四-10 / S5 I2 |
| I4 | **唯一碰核 = U0 桥**：核调用一律经 `modules/模块0_核适配层`（`u0_kernel_adapter` + `u0_http_bridge`）暴露的同构端点；其余层不得直连核。**模块间不直接 import 实现**（只经 public/ 契约或核 API 形状）。 | AGENTS §5.2 / rules-4 |
| I5 | **三处同源（融汇贯通）**：机制/桥/渲染对能力语义、端点形状、幂等键**取自同一套能力矩阵**（WP0 产出并冻结）；**禁止两套平行实现**（如渲染层自造一套回滚逻辑绕过桥）。 | 教训三 §7.1 / 备忘点 17 |
| I6 | **不改代码可切/上下文保持**：能力融汇**不改变** eureka↔chat 切换的上下文保持语义（与 f26 边界一致，裁决⑲）；回滚/分叉在 eureka 会话内不改动会话主权归属。 | 裁决⑲ / f26 I6 |
| I7 | **与 f26 串行令牌自洽**：`modules/模块3`（madoka/U3）写面遵循**串行令牌 `f26 → f28`**（**f29 无 madoka 写面，不占该共享面**）；f28 在令牌内写，不与 f26 并写。**compact 能力**须与 f26 的「自压缩暴露门控」接口保持一致（f26 消费本支线的 compact 贯通）。 | 上游 topology §六 / f26 接口表 |
| I8 | **与 f29 触核错峰**：`opencode/` 核改动与 f29 **错峰**（f28 先或经协同）；核改动后须回归。`modules/模块0` U0 桥与 f29 同文件区段的**所有权隔离**（占位避让）。 | 上游 topology §六 / §6.2 |
| I9 | **双通道闸门**：本支线测试计划必须同时含**通道 A（过饱和机械化）**与**通道 B（MDLT 机械活测）**，全绿才进人类活测。 | S5 I6 / AGENTS §4.10/4.13 |
| I10 | **锚点纪律**：从 S5 起锚点更新须包含 `topology.md`；本支线 Task 闭合/回退后立即更新 `note.md` 七字段交接。 | S5 I7 |
| I11 | **回退可执行**：回退锚点 = **cherry/核原生能力（未融汇）**——即撤销融汇后，界面回到「原生 chatbox / 核原生按钮」现状，能力不失能（可插拔）。 | 上游 topology §十 |

## 二.1、[V] 价值判断节点（双重闸门：GN-004 独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 备注 |
|---|---|---|---|
| **V2** | **核 `opencode/` 定向改核授权（按支线一次性）** | **WP0 判定「贯通需改核」后、WP6（触核实施）前** | 对齐 S5 级 V2。若 WP0 判定「经 U0 桥消费核既有路由即可、无需改核」→ V2 记为**「不适用（设计不触核）」**并留痕；若判定「需改核」→ 拉 V2（清单 + 范围 + 回归）后放行 WP6。 |
| **[V]f28-1** | **能力融汇体验坐签**（回滚/压缩/分叉 + chatbox/会话栏融汇 + 幂等） | 本支线 WP7 收口后 | 对齐 S5 checklist §二.1「坐签③ 集群+能力体验」——**与 f27（集群树）合并为一次人类坐签**。人类终审=W2 收口后。 |

> `[V]` 节点不因 GN-004 通过而免于人类裁决（rules-0 §四-5）。

## 三、闭合判据（f28 支线级 · 待人类/GN-004 最终定稿）

> 每条须挂独立证据（见 checklist.md）。判据与工作包**同构**（每条至少映射一个工作包，每个工作包至少承载一条判据）。
> **主线判据 = S5-C10**：「核回滚/压缩/分叉 + cherry chatbox/会话栏能力在机制/桥/渲染贯通」——本支线内拆为 f28-C2/C3/C4/C5/C6。

| # | 闭合判据 | 证据形态 | 承载工作包 |
|---|---|---|---|
| **f28-C1** | **能力矩阵与融汇设计**：核能力（回滚/压缩/分叉 + title/delete/edit）× cherry 能力（chatbox 菜单 + 会话栏）矩阵**穷尽**（无遗漏/无多余）；每项能力有**机制/桥/渲染三处落点** + **用户意图对齐设计**（摆在哪、怎么显示、触发什么）；**触核判定**与**契约判定**落盘。 | `test_reports/f28/wp0_design/`（能力矩阵 + 设计稿 + 判定记录） | WP0 |
| **f28-C2** | **机制层能力语义与幂等**：`modules/模块3` 侧，回滚/压缩/分叉在 eureka 语义下的能力语义与幂等策略落地；单测全绿；**重复触发幂等**（同输入→同状态，无重复副作用）；语义与 WP0 矩阵一致（无第二套定义）。 | `test_reports/f28/wp1_mechanism/`（pytest：语义单测 + 幂等两跑） | WP1 |
| **f28-C3** | **桥层核能力贯通**：核 `revert/unrevert/compact(或 summarize)/fork(/title/delete/edit)` → U0 桥端点**同构**适配；契约测试全绿（映射正确 + 异常映射 + **幂等**）；桥形状与核一致（TS 侧消费逻辑无需改动）。 | `test_reports/f28/wp2_bridge/`（pytest：端点契约 + 幂等 + 异常映射） | WP2 |
| **f28-C4** | **渲染层 chatbox 融汇**：eureka 会话的 chatbox 菜单能力（回滚/编辑/删除/导出/多选/分支/重生成）与能力矩阵一致（无遗漏/无多余）；**每项触发接线到桥端点接口**（接口层断言）；呈现符合 WP0 的用户意图对齐设计。 | `test_reports/f28/wp3_chatbox/`（renderer 单测 + 接线契约断言 + CDP 活测） | WP3 |
| **f28-C5** | **渲染层会话栏融汇**：会话栏能力（编辑话题名/导出/重新生成话题名/固定/清除）与能力矩阵一致；**回滚/分叉态**在会话栏呈现；**与会话命名链**（f29 主导）占位避让自洽（无撞面）。 | `test_reports/f28/wp4_topics/`（renderer 单测 + CDP 活测） | WP4 |
| **f28-C6** | **跨层幂等贯通 + 三处一致性**：同一能力在**机制/桥/渲染**三处**幂等键同源**；重复触发（含跨层重复）**幂等**；三处语义一致（无第二套实现）。 | `test_reports/f28/wp5_idempotency/`（幂等矩阵 + 跨层一致性断言） | WP5 |
| **f28-C7** | **触核可控（条件）+ 契约零未授权改动**：若触核=**授权范围内** + 变更留痕（`.trae/documents/`）+ 回归通过；若判定不触核=记「不适用」并留痕。`public/` 契约在未走 s0601 时**逐字节未变**（指纹核对）。 | `test_reports/f28/wp6_kernel/`（授权记录 + 回归 + 指纹） | WP0, WP6 |
| **f28-C8** | **双通道全绿 + 回退可执行**：通道 A（过饱和机械化）+ 通道 B（MDLT 端到端逐环机判）全绿，证据落盘；**回退 cherry/核原生能力（未融汇）**演练通过（能力不失能）。 | `test_reports/f28/wp7_closure/`、`wp7_rollback/`（两通道报告 + 回退演练） | WP7 |

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 核会话能力路由（revert/unrevert/compact/summarize/fork/title/delete/edit）+ 核 `SessionRevert`/`SessionCompaction` 语义 | `opencode/packages/{opencode,core}` | 稳定（既有） | 阻断 WP2；须 WP0 判定是否需授权改核 |
| 2 | U0 桥（`u0_kernel_adapter` + `u0_http_bridge`，端点映射 + 异常映射 + SSE 透传） | `modules/模块0_核适配层` | 稳定 | 阻断 WP2；回退核原生直连（过渡态） |
| 3 | madoka 机制层（`madoka_compiler.py` / `madoka_orchestrator.py` / `u3_control_plane_gate.py`） | `modules/模块3_控制面闸门` | 稳定 | 阻断 WP1；**串行令牌：f26 → f28（f29 无 madoka 写面，不占）** |
| 4 | cherry 渲染层（`MessageMenubar.tsx`、`Topics.tsx`、`useMessageOperations.ts`、`useTopic.ts`、i18n） | `cherry-studio-v1.9/src/renderer/src` | 稳定 | 阻断 WP3/WP4；回退各自现状 |
| 5 | 收敛后的 AC 全谱（rules/skills/prompt/格式）；**含消费 f23 P-04 段栈装配契约**（U0 桥/渲染段汇入治理 prompt 段栈） | f23（W0 基座） | 稳定（f23 后） | 阻断（本支线依赖 f23 落点） |
| 6 | f26「模式与启闭」的 compact 暴露门控接口（`self_compaction_gate`） | f26 | 稳定（f26 后） | WP2 compact 侧以核原生路由先贯通；接口在 f26 到位后对齐 |
| 7 | f29「运行时配置」的会话命名链 | f29 | 稳定（f29 后） | WP4 会话栏命名项占位避让；命名链未就位则记未闭合不阻断 |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | f28 四锚 + note | 人类/GN-004/接续者 | 本目录五档齐 + GN-004 T1 通过 | `.trae/specs/f28-capability-fusion/` |
| 2 | **能力矩阵与融汇设计**（核×cherry×三处落点×幂等键；触核/契约判定） | 全部下游 WP、f26/f29 | f28-C1 | 本支线目录 + `test_reports/f28/wp0_design/` |
| 3 | 机制层能力语义与幂等策略 | 桥层、渲染层 | f28-C2 | `modules/模块3_控制面闸门/`（令牌内） |
| 4 | 桥层核能力端点（revert/unrevert/compact/fork…） | 渲染层、f26（compact） | f28-C3 | `modules/模块0_核适配层/` |
| 5 | 渲染层 chatbox 菜单融汇 | 终端用户 | f28-C4 | cherry `pages/home/Messages/` |
| 6 | 渲染层会话栏融汇 | 终端用户 | f28-C5 | cherry `pages/home/Tabs/` |
| 7 | 跨层幂等贯通证据 | 验证者、GN-004 | f28-C6 | `test_reports/f28/wp5_idempotency/` |
| 8 | 核定向改动（条件） | 核 | f28-C7 | `opencode/`（授权范围内）+ 留痕 |
| 9 | f28 活测清单 + 双通道证据 | 人类（终审坐签） | f28-C8 | `test_reports/f28/` |

## 六、分支总览与内部工作包

> 完整**工作包级**点级矩阵（六列）/ 从交付物反推 / 冲突图 / 最大独立集 / 调度设计 / 逐工作包委派 brief / 回退点 / 证据落点 → **见 [topology.md](file:///d:/eureka_agent/.trae/specs/f28-capability-fusion/topology.md)**。本文件不复述。

**本支线 = 一个「整体方案」**（核能力 + cherry 能力须融汇贯通到机制/桥/渲染三层、幂等键同源），内部拆 **8 个工作包**（WP0~WP7）：

| WP | 名称 | 一句话 |
|---|---|---|
| WP0 | 能力盘点与融汇设计（[V] V2 判定门） | 核×cherry 能力矩阵 + 三处落点 + 用户意图对齐设计 + 触核/契约判定 |
| WP1 | 机制层：能力语义与幂等策略（madoka） | 回滚/压缩/分叉的 eureka 语义与幂等键（令牌内） |
| WP2 | 桥层：核能力路由适配（U0） | 核路由 → 桥端点同构适配 + 幂等封装 + 异常映射 |
| WP3 | 渲染层：chatbox 消息菜单融汇 | eureka 会话消息菜单能力融汇（回滚/编辑/删除/导出/多选/分支/重生成） |
| WP4 | 渲染层：会话栏融汇 | eureka 会话栏能力融汇（编辑话题名/导出/重新生成话题名/固定/清除 + 回滚/分叉态呈现） |
| WP5 | 跨层幂等贯通 + 三处一致性 | 幂等键同源 + 重复触发幂等 + 三处无第二套实现 |
| WP6 | 触核定向改动 + 留痕 + 回归（条件性） | 仅 WP0 判定需触核时启动；授权内改核 + 留痕 + 回归 |
| WP7 | 收口 + 双通道 + 回退演练 + 证据 | 三处贯通一致性 + 双通道全绿 + 回退 cherry/核原生能力 |

**波次（支线内，详见 topology §五）**：B1{WP0} → B2{WP1,WP2,WP3,WP4} → B3{WP5,(WP6 条件)} → B4{WP7}（支出级 W2，依赖上游 f23；`模块3` 令牌在 f26 之后）。

## 七、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面（冲突面） |
|---|---|---|---|
| 上游 S5 总规划 | f28 四锚 + note | 支线拆分/波次/回退 | `.trae/specs/` |
| **f23**（W0 基座）→ f28 | — | 收敛后的 AC 全谱（rules/skills/prompt/格式）；**消费 f23 P-04 段栈装配契约** | rules/skills 写面（只读） |
| **f26**（模式/启闭）→ f28 | compact 能力贯通接口 | `self_compaction_gate`（自压缩门控）、`modules/模块3` 令牌（f26 先） | `modules/模块3`（串行令牌 f26→f28；f29 无 madoka 写面不占）；U0 桥；`public/` 契约（U7/governance_mode_preset，f26 先冻结、f28 顺延） |
| **f28 → f26** | compact 能力（核→桥→渲染） | — | 同上（f26 消费本支线 compact 贯通） |
| **f29**（运行时配置）→ f28 | — | 会话命名链（占位避让） | `modules/模块0`（U0 桥区段隔离）；`opencode/` 核（**错峰**）；cherry 命名链（f29 主导） |
| **f25 / f27 / f30** → f28 | — | — | cherry 渲染层（`i18n`（仅）邻域占位避让；f30 视觉收敛段兜底） |
| **f28 → 终端用户** | 能力三处贯通 + 幂等 | — | — |

## 八、红线（不可越界）

1. **不改 `public/`**：任何 `public/` 变更**只能走 s0601**（冻结→共识→解冻），不得直接编辑；未走 s0601 时相关契约文件须逐字节不变（指纹核对）。
2. **不违规触核**：核 `opencode/` 默认零改动；**仅当 WP0 判定贯通需改核**且经 **[V] V2** 授权后，方可在授权范围内定向改动 + 留痕 + 回归；超范围即重评（走 §十一 重开条件）。
3. **不造第二套实现**：机制/桥/渲染对同一能力**必须同源**（I5）；出现两套平行实现（如渲染层自造回滚绕过桥）即判不合规。
4. **不违背幂等**：任何能力**重复触发**必须收敛（I2）；产生重复副作用（重复分叉/重复回滚/重复压缩入库）即判不合规。
5. **不跨模块 import 实现**：模块间只经 public/ 契约或核 API 形状交互（I4）；`模块3` 不得直接 import `模块0` 实现，反之亦然。
6. **不改 `.trae/rules/`、根级 `AGENTS.md`**：本支线只规划落盘；若能力融汇的规则语义需入 rules/AGENTS，属 f23/f25 范畴，本支线只提接口。
7. **不夺 f26 共享面**：`modules/模块3` 令牌按 `f26 → f28` 串行（不抢；**f29 无 madoka 写面，不占该共享面**）；`opencode/` 与 f29 错峰；U0 桥与 f29 区段占位避让（I7/I8）。

## 九、验收

- **支线门槛**：f28-C1~C8 全满足（§三）。
- **人类活测**：在 eureka 会话内实际回滚/压缩/分叉 + chatbox/会话栏能力融汇可用 + **重复触发幂等**（**机械化仅为前置闸门，人类活测为终审**）。坐签见 checklist §二（**与 f27 合并为「集群+能力」一次坐签**）。
- **失败回退锚点**：**回退 cherry/核原生能力（未融汇）**（逐 WP 回退见 topology §十）。
- **测试计划**：必须双通道（见 tasks.md §三 / checklist §四）。

## 十、风险与降级

| 风险 | 缓解 |
|---|---|
| 融汇沦为「一根筋搬过来」（两套按钮并列，非意图对齐） | WP0 强制产出**用户意图对齐设计**（每能力「摆在哪/怎么显示/触发什么」）；GN-004 专问「是否两套平行」 |
| 幂等键在机制/桥/渲染三处漂移 | **WP0 冻结能力矩阵（含幂等键）为唯一真相源**；f28-C6 跨层幂等断言 |
| 触核改动推翻「零改动」 | I1 硬约束；WP0 优先「经 U0 桥消费核既有路由」；仅确需时走 [V] V2 + 留痕 + 回归 |
| `modules/模块3` 令牌被 f26 抢占 | I7 串行令牌（f26→f28）；WP1 等令牌；重开条件登记 |
| `opencode/` 与 f29 撞面 | I8 错峰 + 协同通告（`cross-branch-coordination`）|
| cherry 渲染层多支线文件争用 | 上游 §6.3 文件所有权图 + 占位避让；f30 收敛段兜底 |
| 与 f29 会话命名链撞面 | WP4 命名项占位避让；命名链由 f29 主导，本支线只做呈现接线 |
| 仪式膨胀 | 工作包控制在 8；测试按 WP 自带 + 收口合并，不每点跑全量 |
| 触发《EC-7 工具前置检查》/ 破坏性写 | 本支线按 s0401 写前闸门；`public/` 变更不经 s0601 = 阻断 |

## 十一、重开条件

| 触发 | 动作 |
|---|---|
| 人类对支线拆分/整体性裁决变化 | 重算本支线拓扑与波次 |
| WP0 判定触核范围变化（需/不需 → 范围变） | 重评 WP6 与 [V] V2；同步 f29 错峰 |
| WP0 判定契约需求（是否需 s0601 新/改契约） | 若需要→追加批（契约变更，走 s0601）；重评 WP1/WP2 接口 |
| 依赖误判暴露（f26 compact 接口未就绪 / f29 命名链未就位） | 重评 WP2/WP4 与波次 |
| cherry 文件所有权与实况不符 | 重评冲突图与 B2 宽度 |
| 外部漂移（核 revert/compact/fork API 变更） | 只改 U0 桥边界 + 重评 WP2 |
| 幂等键定义在机制/桥/渲染漂移 | 重评 WP5 与 f28-C6；回 WP0 重冻矩阵 |

## 十二、GN-004 审查记录

- T1（本 spec 计划审查）：**T1 已执行 = 警示放行（无 HARD / 无 `[SOFT_BLOCK]`）**（主线程拉起，2026-10-15；记录见 `note.md §三「审查记录（T1）」`）；SOFT 2 项（F1 坐签序号、F2 WP3↔WP4 i18n 独立性）+ 观察 3 项（F3/F4/F5）已于 **v2 就地修正闭合**（见 `note.md §九`）。
- T2（关键检查点审查）：**已执行（2026-11-03）** = 首轮 **阻断** → rev.2 **警示放行**（`task_id = ses_e5e5d6337ffed6elt5cQizdkcV`；GN-004 复审确认「本闸门包可呈人类裁决，但 f28 不可签收」；详见 `test_reports/f28/closeout_package.md §八`）。
- T3（本支线交付前审查）：**已执行（2026-11-04 批次级）** = 首轮 **阻断**（`task_id = ses_e5a8363f2ffetpbVh88sqy8H1W`；H1/H2 + S1–S11）→ 整改（§十七/§十八）→ **第二轮见 §十九**。**T3 批次审查 ≠ f28 签收**；f28 仍不可签收（T3 最终 `通过` 须待全部判据闭合 + 人类 `[V]`）。〔原文保真（更正前）〕「T3（本支线交付前审查）：**未达条件**——f28 无一条判据整条「已闭合」；T3 待全部判据闭合后另行执行。」

## 十三、交接状态（三段结构）

- (1) **工程过程**：S5 总规划 v4（9 支）→ 支线 f28 立项 → 读上游四锚 + 教训 §六/§七 + 方法论 §4.6/§4.7/§4.8 → 刺探源材料（备忘点 17、核 session 路由 + SessionRevert/SessionCompaction、U0 桥、madoka、cherry MessageMenubar/Topics）→ 产出本四锚 + note → 收口预审 rev.2（GN-004 阻断→警示放行）→ **2026-11-04 做干净批（C3 compact 200 / C6 fork 去重 / C8 回退+双通道+i18n）**。
- (2) **交接状态**：**未闭合**（2026-11-04 做干净批后）：C3 compact 已 200、C6 重复 fork 已去重、C8 回退清单+沙箱演练+双通道聚合已补、i18n f28 自身红已清零；**C1/C2/C4/C5/C7 仍有残余，f28 仍不可签收**。三值标记：`未闭合`。
- (3) **最终结果**：收口预审 rev.2 + 做干净批证据（`test_reports/f28/w1/clean_20261103/`）；GN-004 首轮阻断 → rev.2 警示放行；**f28 不可呈人类签收**，残余见 `clean_20261103/README.md §四/§五`。


## 十四、clean2 交接更新（2026-11-04）

- **(1) 工程过程**：承接 `clean_20261103`（C3 compact/账本、C6 fork 去重、C8 回退/双通道）→ 生产桥 9 个 handler 改为经 `_build_capability_request` 消费 `u0_session_capability_bridge.CAPABILITY_ROUTES`（唯一构造点；12 矩阵/9 handler/11 有核路径/10 唯一 method+path）→ 路由覆盖表 + 生产码桥真机 200/403 矩阵 → dev-26 真实 UI fork 头取证（Fetch 捕获 + 同 key 同 child + 旧桥两 child 红先证）→ 渲染面 MDLT（提示词注入 → UI → 桥/核/账本）→ 回退演练修正（上一轮假绿）→ C7 复算。
- **(2) 交接状态**：**未闭合**。C3 机器面达成（待 GN-004 T3）；C6 仅 fork 子项达成（限新码桥测试面；部署面 8770 仍旧码）（账本失效边/跨层其余能力残余）；C8 通道 B 渲染面达成；回退判据未达成（全局全绿受他车道 i18n 红阻断）；C1/C2/C4/C5/C7 残余不变。三值：`未闭合`。
- **(3) 最终结果**：证据 = `test_reports/f28/w1/clean2_20261103/README.md` + `gate_package.md`；改动仅模块0 两文件 + 两测试文件；未改 `public/`/`opencode/`/cherry/`modules3`；共享核 4096(25096)/共享桥 8770(14112) 未重启；dev-26 与 28770 已按 PID 清理。

## 十五、C1 叶 · WP0 正式收口（2026-11-04，append-only）

- **判据**：f28-C1 **已闭合（设计面）**；WP0 **已闭合（设计面）**。口径：C1 只判「矩阵 + 三处落点 + 意图对齐 + 触核/契约判定」；实现面由 C2–C6 各自判据承担，**C1 闭合 ≠ f28 闭合**。
- **证据落点**：`test_reports/f28/wp0_design/`（README / capability_matrix_frozen / intent_alignment_frozen / contract_decision.json / kernel_touch_decision.json / check_matrix_exhaustive.py / matrix_exhaustive.json / pytest_or_run.txt / red_first.txt）。
- **等价认定**：按人类 2026-11-03 Q1-A 与批次变更档 L-C1，`test_reports/f28/w0/` 认定为 `wp0_design/` **等价证据**（不重跑盘点、原件只读）；冻结时对 w0 的 5 项纠偏见 `wp0_design/README.md §三`。
- **机判结论**：核 in-scope 10 唯一 method+path（11 有核路径条目）/ 矩阵行 12 / `CAPABILITIES` 12 / `CAPABILITY_ROUTES` 12；`session.ts` 28 路由 = in 10 + out 18（无未分类）；cherry chatbox 12 按钮 + 24 下拉 key、会话栏 27 key 全分类（未知 0）。红先证 `F28_WP0_RED=extra|missing` 均 AssertionError + rc=1；GREEN 两跑 rc=0。
- **判定**：**不触核**（`[V] V2` = 不适用（设计不触核）；`session.ts` sha256 `e7cd3f89…47c75`，22734 B，与 wp6 判定一致）；**不需新增/修改 `public/` 契约**（未写 public/）；条件闸门 **G-C1-1**（C3 的 I4 跨模块 import 若改走 public 契约 → s0601）登记待裁。
- **残余（不掩盖）**：R1 `regenerate` 路由字面哨兵 → C3；R2 `unrevert` 无 UI 触发点 → C5；R3 `part.delete` 保留 cherry 原生（设计登记）；R4 I4 → C3/人类或 Geass；R5 核全树无 pre-f28 基线（C7 弱闭合口径不变）。
- **边界**：只写 `wp0_design/` + 四锚 append-only；未写 `public/`/`opencode/`/`modules/`/cherry；未起 dev；未碰共享核 4096 / 桥 8770；未 git；未调用 question。

## 十六、全量补干净批 · 组级收口（2026-11-04，append-only）

> **历史声明**：§十三–§十五 为历史断面（clean/clean2 时点），**现行状态以本节及 §十七–§十九 为准**。
> **人类裁决**：f28 不签收，**全部补干净（无基线如实登记）**。批次变更档 = `.trae/documents/20261104_模块0_f28全量补干净.md`。
> **口径**：本批把可机判项补到可复核；**环境/跨车道/部署面残余如实登记，不假闭合**。

### 16.1 逐项三值（本批后）

| 判据 | 三值 | 依据 / 残余 |
|---|---|---|
| **C1** 能力矩阵与融汇设计 | **已闭合（设计面）** | `wp0_design/`（矩阵穷尽机判 GREEN + 红先证；意图对齐 frozen；契约/触核判定落盘） |
| **C2** 机制层能力语义与幂等 | **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）** | `模块3/capability_semantics.py` 12/12 + 26 passed/2 skipped + 红先证；C6 live 覆盖 revert/compact/fork；按 GN-004 S2 不再记「已闭合」 |
| **C3** 桥层核能力贯通 | **未闭合（compact 200 已观测；MDLT v2 正式 BLOCKED(resource)；架构残余待裁）** | 8770 附带观测 compact 200 true / fork 同 key 同 child；**正式四值 = BLOCKED(resource)**（avail 5347.5<6144，需合法资源窗复跑才能升格）；残余：`map_error` 仅测试消费、I4 模块0→模块3 import（G-C1-1） |
| **C4** 渲染层 chatbox 融汇 | **已闭合（rev.2 收窄口径；人类 2026-11-04 任务指令授权）** | 新增 `{revert,compact,fork}` 接桥 + 原生 9 项零回归；C4-e 归 f29 登记；授权原文已落 `c45_20261104/README.md` / `f29_reconcile.md`（非执行者自裁） |
| **C5** 渲染层会话栏融汇 | **未闭合（2/3）** | 项集合机判闭合（**唯一源 = `capability_matrix_frozen.md` C5 表：9 行 / in 5 / out(native) 4**）；f29 对账闭合；**reload 真机 = BLOCKED(resource)**（实现+单测达成，待资源窗复跑） |
| **C6** 跨层幂等贯通 | **未闭合（新码 28770 live PASS；8770 部署面仍旧码；PROD 正式 BLOCKED(resource)）** | tombstone/存活校验 + compact 内容边界键：私有桥 28770 live PASS（19.6s）；8770 PID 23848 早于改动 → 部署面仍旧行为；PROD 正式四值 = BLOCKED(resource)，同 key 同 child 为附带观测；O3（id 序列边界盲区）+ 跨进程 in-flight 残余 |
| **C7** 触核可控 + 契约零未授权 | **当前不可判定（public 半项；登记义务已闭合）** | 无 git commit / 无 pre-f28 基线；当前 46 文件聚合 `CACF58…7830` 与 11-03 逐文件一致；窗口冲突已登记；**不声称零未授权改动** |
| **C8** 双通道全绿 + 回退可执行 | **未闭合（i18n 他车道红 + typecheck 基线）** | 回退 = **沙箱最低口径达成（无 live 冒烟；待人类确认是否接受）**；双通道四层已聚合；`message.subagent` 键序红属 f8 遗留（补丁未应用）；typecheck web 2 + node 1 既有基线（f28 零错误） |

### 16.2 生产复跑（8770 新码）

- 前置门：8770 owner 23848 / 4096 owner 25096 / 23333 仅观测；端口三源一致；桥 `/healthz` 200、核 `/api/health` 200；档位 常规→指挥→恢复；资源 avail 5.1–5.35GB **< 6144MB → 正式四值 = BLOCKED(resource)**（GN-004 S4 修正；`PASS_WITH_NOTE` 已撤销）。
- **C3（附带观测，不计入 PASS）**：`POST /api/session/:sid/summarize` 无 body → **200 `{"data": true}`**；核 compaction 0→1。
- **C6（附带观测，不计入 PASS）**：同 `X-Eureka-Idempotency-Key` 两次 fork → 同一 child（逐字 `ses_e5a8e2e71ffe3N1m7ryWW19aYE`）；账本 fork 行 1；红先证反事实断言 `AssertionError`。
- 清理：child+父会话 DELETE 200，核侧 404；owner 前后不变。
- **升格条件**：`free ≥6144MB`（目标 8192MB）窗口 + 同一探针（≤120s）复跑全部前置 PASS，才可把附带观测升格为 MDLT PASS。

### 16.3 闸门包（待人类/Geass）

- **G-C6-1（部署窗）**：8770 需受控重启才能加载 C6 tombstone/compact 边界键；本批未重启（人类约束），部署面残余。
- **G-C8-1（i18n 他车道）**：A 授权 f28 机械排序 `message.subagent`（零值变更，补丁在 `c7c8_20261104/message_subagent_sort.patch`，未应用）/ B 转 f8·W1-β / C 登记残余。
- **G-C1-1 / I4**：模块0→模块3 import：A 人类/Geass 例外 / B 改 public 契约或注入式（s0601）/ C 维持未闭合。
- **G-C5-1（资源窗）**：C5-2 reload MDLT 需 avail ≥6144MB 窗口复跑（当前 BLOCKED，非产品红）。

### 16.4 最终口径

- **f28 整体仍未闭合、不可签收**；本批闭合 C1（设计面）/ C4（收窄，人类授权）/ C5-1 / C5-3；C2 为「机制侧达成、运行时随 C6 部署面」；C3/C5-2/C6/C7/C8 的残余与闸门包见 §16.1/§16.3。
- GN-004 T3 首轮 = **阻断**（H1/H2 + S1–S11），整改见 §十七/§十八；第二轮结论见 §十九。

## 十七、C1 叶追补 · GN-004 T3 H1/H2 整改（2026-11-04，append-only）

- **触发**：GN-004 T3 判 **阻断**，HARD 两项落在 C1 矩阵基线。
- **H1（C5 矩阵源）**：**C5 项集合以 `test_reports/f28/wp0_design/capability_matrix_frozen.md §四-2` 为唯一真相源**（I5）；spec C5 原文所列 5 项（编辑话题名 / 导出 / 重新生成话题名 / 固定 / 清除）按冻结矩阵 **`f28_wiring`** 分类判：`in` = rename、export（矩阵归口）、session.delete、revert/fork 状态呈现；`out(native)` = auto-rename、pin、clear、topic-prompt（保留 cherry 原生、不接桥）。`w0` 旧矩阵与 `c45_20261104/item_sets.json` 的旧口径在此处**以冻结矩阵为准**，不是三套口径。
- **H2（compact 键）**：冻结矩阵改为 C6 实际公式 `cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>`（空内容 `content-0-empty`）；w0 `mid/session` 旧公式已被 C6 实现与 live 证据取代（2026-11-04）。机判 ↔ `u0_http_bridge.py:385-413,3601-3606`。
- **O3 残余（如实登记）**：边界基于消息 id 序列；编辑既有 part / 切换 provider-model 不改变键，可能回放旧响应；本批无资源窗重跑 live，保留为残余，**不写成已解决**。
- **状态**：C1 / WP0 仍 **已闭合（设计面）**；H1/H2 属基线修正，不新增判据。f28 整体仍未闭合、不可签收。
- **证据**：`wp0_design/capability_matrix_frozen.md §四-2/§五/§六`、`intent_alignment_frozen.md §三`、`matrix_exhaustive.json`、`red_first.txt`。

## 十八、GN-004 T3 首轮阻断 · 处置登记（2026-11-04，append-only）

> GN-004 = `ses_e5a8363f2ffetpbVh88sqy8H1W`（真实拉起，只读审查）。首轮结论 = **阻断**（H1/H2 + SOFT S1–S11 + 观察 O1–O8）。

| # | 级别 | 发现 | 处置 |
|---|---|---|---|
| H1 | HARD | C5-1 用 w0 旧矩阵，与冻结矩阵/spec 三套口径 | **已修**：冻结矩阵 C5 表为唯一源（9 行 / in 5 / out(native) 4）+ `f28_wiring`；C45 机判改解析冻结矩阵；spec C5 原文 5 项逐项分类；红先证 |
| H2 | HARD | C1 冻结 compact 键与 C6 实现漂移 | **已修**：冻结矩阵改实际 `content-<count>-<sha1(idSeq)[:16]>`；机判 ↔ `_fetch_compact_boundary_targets`；w0 旧公式标取代；红先证 |
| S1 | SOFT | C4 收窄授权链未留痕 | **已登记**：人类 2026-11-04 任务指令「C4 按 rev.2 口径收窄并机判」原文落 `c45/README` + `f29_reconcile` |
| S2 | SOFT | C2 三值证据面/锚点面不一致 | **已统一**：C2 = 未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）；`dual_channel` 同步 |
| S3 | SOFT | rules-6 变更档状态/结果未回填 | **已修**：变更档 status=已完成、步骤勾选、最终结果与残余回填 |
| S4 | SOFT | PROD 用非四值 `PASS_WITH_NOTE` + 资源门未过 | **已改判**：正式 = `BLOCKED(resource)`；200/同 child = 附带观测；`deadline_s=120`；升格条件已写 |
| S5 | SOFT | C45 资源轮询 240s > 120s | 已登记为流程偏差；BLOCKED 判定正确；后续复跑拆 ≤120s |
| S6 | SOFT | C45 RED 脚本 rc=0 | **已修**：RED `VERDICT=FAIL` → rc=1；GREEN → rc=0；两跑断言 |
| S7 | SOFT | C8 回退自定最低口径 | **已改**：沙箱最低口径达成（无 live 冒烟；待人类确认）；C8 整体未闭合 |
| S8 | SOFT | 锚点过期/不一致 | **已修/登记**：spec §16、checklist §23、note §25、topology v8、tasks §八、current-note 首屏 C6 限定 |
| S9 | SOFT | 模块0/模块3 `CREATIVE_CAPABILITIES` 同名双定义 | **已修**：模块0 改名 `LEDGER_CREATIVE_CAPABILITIES` + 差异断言 |
| S10 | SOFT | f26→f28 令牌缺 f26 ack/TSL | **已登记**：人类 2026-11-04 任务指令「释放 f26→f28 的 madoka 令牌（f26 机器面已闭）」为授权依据；f26 人类未闭合项不占 `modules/模块3` 写面；如需 f26 后续写面按 TSL 协同 |
| S11 | SOFT | 台账落点不全 | **已修**：本档 + note §25 + tasks §八 列 6 叶 `task_id`；补 clean2 GN-004 id |

**观察项**：O1（两跑独立秒）已复跑；O2（矩阵脚本同步断言）已加；O3（compact 边界 id 序列盲区）**保留残余**；O4–O8 登记（不影响本轮结论）。

## 十九、GN-004 T3 第二轮（2026-11-04，append-only）

> **结论：警示放行（CAUTION-PASS）；HARD=0；`[SOFT_BLOCK]` 无；f28 不可签收。**
> 同一 `task_id = ses_e5a8363f2ffetpbVh88sqy8H1W`（续接，真实复审）。

- **H1/H2 已真修**：H1 冻结矩阵为 C5 唯一源（C45 机判解析冻结矩阵、9 行 / in 5 / out(native) 4、RED rc=1）；H2 compact `content-<count>-<sha1(idSeq)[:16]>` 与实现绑定（`compact_key_matches_implementation=true`、`compact-old` RED）；O3 如实保留。
- **SOFT 处置**：S2（C2 三值）与 S4（current-note 生产复跑口径）已在复审后同步修正；S1 待人类终审确认 C4 收窄指令；S10 f26 ack/TSL 以人类指令为依据（后续写面再走 TSL）；S11 已列全 6 叶 task_id；O2（12 能力表仍为脚本常量）/ C8 drill 时序 / PROD `preflight.four_value` / H2 `compact-code` RED 覆盖 / C2 语义模块无生产消费者 / C5-3 无 f29 owner ack / C8 回退最低口径待人类确认 —— **登记为残余，不影响本轮 `警示放行`，但阻断最终签收**。
- **f28 签收条件**：C2/C3/C5-2/C6/C7/C8 残余全部闭合或人类裁 + 人类 `[V]`。

## 二十、残余 live 收口批 · 8770 新码（2026-11-04，append-only）

> **前置**：共享桥 8770 于 16:26 受控重启为**新码 PID 23416**（kernelChannel up）；共享核 4096=25096；人类 Cherry 23333=26436（仅观测）。
> **口径**：本批只重跑残余 live；不重启共享面、不签收。证据 = `test_reports/f28/w1/residual_live_20261104/`。

### 20.1 逐项三值（本批后）

| 判据 | 三值 | 依据 / 残余 |
|---|---|---|
| **C3** 桥层 compact 生产贯通 | **已闭合（生产面；架构残余 G-C1-1）** | 前置门 PASS；`POST /api/session/:sid/summarize` 无 body → **200 `{"data": true}`**；核 compaction `0→1`；case 23.9s ≤120s；残余：`map_error` 仅测试消费、模块0→模块3 import（G-C1-1） |
| **C6** 跨层幂等（新码 8770 生产面） | **已闭合（本叶 scope；O3 / 跨进程残余）** | 同 key ×2 → 同 child；桥删 child → 同 key 新 child（tombstone）；核直删 → 同 key 新 child（liveness）；revert ×2 同 target；compact 同边界 ×2 回放、计数 `1→1→1`；compact 键 = `content-2-…`（非 `:session`）；残余：O3（编辑既有 part 不改 compact 边界）与跨进程 in-flight 未覆盖 |
| **C2** 机制层语义 + 运行时承接 | **未闭合（机制侧达成；语义模块无生产消费者）** | `capability_semantics` 12/12 + validate PASS + 红先证；**8770 实际加载 `capability_keys` + C6 新码，未加载 `capability_semantics`（production_hits=[]）** |
| **C5-2** reload 持久化 | **BLOCKED(resource)** | offset 34 前置门除资源外全 PASS；`free 4543.6MB < 6144` → 未注入、未 fork/revert/reload；实现 + 单测（40 passed + RED）已达成 |
| **C8** 双通道 + i18n/typecheck | **未闭合** | i18n 唯一红 = `message.subagent`（他车道）；typecheck web 2 + node 1 既有基线；C5-2 BLOCKED → 不能称双通道全绿 |

### 20.2 任务前提更正（如实登记）

任务书称 8770「已加载 f28 `capability_semantics`」。核实结果：8770 加载的是 `模块3.capability_keys`（经 `u0_capability_ledger`）与 C6 新码；`capability_semantics` **无生产消费者**（静态扫描只有测试命中）。故该表述不成立；C2 语义仍为机制侧资产。

### 20.3 闸门包（交组级 / 人类）

- **G-C2-1**：语义生产消费者缺口（A 接受机制侧口径 / B 增只读消费点 / C 维持未闭合）。
- **G-C5-1**：C5-2 需 `free ≥6144MB`（目标 8192）窗口；当前 BLOCKED(resource)，非产品红。
- **G-C8-1**：i18n `message.subagent`（A 授权机械排序 / B 转 f8·W1-β / C 登记残余）。
- **G-C1-1 / I4**：模块0→模块3 import（A 例外 / B public 契约或注入式 / C 维持未闭合）。

**结论：C3 / C6 转为生产面已闭合；C2 / C5-2 / C8 仍残余；f28 整体仍未闭合、不可签收。**

---

## 补充：C2 生产消费 + C5-2 reload 复跑（2026-11-04，append-only）

- **f28-C2（机制层能力语义与幂等）**：在既有「`modules/模块3` 语义 12/12 + `validate_semantics` PASS + 红先证」之上，补**最小生产只读消费者**：桥（`modules/模块0_核适配层/u0_http_bridge.py`）生产导入即语义校验（fail-closed）+ `GET /api/capability/semantics` 只读投影。通道 A 8 passed/1 skipped（RED 1 failed）；运行时新生产进程 200/12 项、8770 旧码 404 负对照、篡改源 AssertionError。⇒ **C2 已闭合（本叶 scope）**；**8770 进程生效待协同重启窗口**（G-C2-8770-1）。
- **f28-C5-2（reload 持久化）**：offset 34 真实 UI fork/revert × reload 两轮，徽标与 UI 投影缓存保留；四值 **PASS**（43.6s；前置门全 PASS）。
- **f28-C6 / C3**：8770 生产面回归 **PASS**（compact 0→1；同 key 同 child；tombstone/liveness；revert 同 target；compact 内容边界回放）。
- **未闭合**：C8 i18n/typecheck 他车道红（未改判）；C2 8770 生效窗口；I4 跨模块只读 import 残余（G-C2-I4-1）。**f28 整体仍未闭合、不可签收。**
- **证据**：`test_reports/f28/w2/c2_c5_20261104/README.md`。

---

## 补充：URSL P2c 一等撤销 UI 接线（2026-11-05，append-only）

- **范围**：f28 H 组 UI 写面（`MessageMenubar.tsx` / `useMessageOperations.ts` / `messageMenubar.*` i18n）；只发 `UndoIntent`/`RecoveryIntent` 并呈现后端收据，不在渲染层编译 τ/R/D(R)、不重算 verdict、不自己回滚（UM-3/UM-4）。
- **入口**：消息 more-menu 新增撤销子菜单（turn 默认 / action / checkpoint / selection + preempt 变体）、重做（上一收据 `redo`）、恢复安全点；动作前经 `Modal.confirm` 确认；`data-eureka-undo*` / `data-eureka-recovery*` 为机判锚。
- **收据面板**：呈现 `UndoReceipt`/`RecoveryReceipt` 的 verdict/status/coverage/cancelled/preempted/applied/conflict/skipped/residuals/out_of_scope/undecidable/target/quarantine/rto/sa；`OUT_OF_SCOPE` 非空必渲染独立区块（不得伪装 complete）；`BlockedOutcome` 为独立终态面板。
- **测试**：browser-mode 10 passed；红先证 RED 4 failed / GREEN 10 passed；器械自检 PASS；证据 `test_reports/ursl/p2c_ui_20261105/**`。
- **残余/闸门**：桥缺 `POST /api/session/:sid/undo|recovery` 端点；`vitest.config.ts` browser include 未登记新测试；**f28 整体仍未闭合、不可签收**。

---

## 补充：W4-M2 · Q3/Q5/Q6/Q7 + madoka 令牌消费（2026-11-08，append-only）

- **人类裁决**：Q3=B（生产 `map_error` 消费 + 用户可见错误语义化，保留内部错误码）；Q5=B（缓存回收 + home 路径）；Q6=B（内容哈希 + provider-model 入 compact 键 + 锁 + 旧账本迁移）；Q7=投资补证（C7 授权台账 + C8 typecheck/smoke，不伪造）。
- **实现**：
  - **Q3**：`u0_http_bridge._capability_error_payload` 消费 `map_error`（语义 `message` + `internal.{name,message,status,code}`），`_forward_capability` 错误语义化。
  - **Q5**：`useTopicState.ts` 版本化缓存 `{v,state,ts,scope}` + `reclaimTopicStateCache`（malformed/TTL/已删除 home 回收）+ `useTopicState` 订阅 assistants 自动回收；`useMessageOperations.ts` 写 scope。
  - **Q6**：compact 键 `content-v2-<count>-<sha1(id+parts)[:16]>-<provider>_<model|nomodel>`（修 O3 part-edit / 换模型盲区）；`u0_capability_ledger.interprocess_key_lock`（目录锁 + stale + 有界等待降级）；`migrate_legacy_compact_keys`（旧键 append-only tombstone，启动执行）。
  - **madoka 令牌消费**：`_forward_capability` 前置消费 f26 `is_madoka_enabled`；chat 态 503 `madoka_inactive`（带 capability）。TK-2 已轮到 f28；本批不写 f26 madoka 写面。
  - **Q7**：`test_reports/f28/w4m2/c7_public_authorization_ledger.md`（授权链映射骨架；sha256 待 Geass）+ `import_smoke2` PASS + typecheck BLOCKED(resource)。
- **三值（不宣称闭合）**：C3/C5/C6/madoka = 代码+静态 GREEN（live 未跑）；C7 = 补证骨架（仍当前不可判定）；C8 = smoke PASS / typecheck BLOCKED(resource)。
- **残余**：live（C3/C5/C6/madoka）；Q6 键格式变更 → 旧 C6 live 证据作废需重跑；跨进程锁超时降级；旧账本迁移=失效（非保留回放）；8770 部署面未生效（TK-6）；C8 typecheck BLOCKED；C7 逐文件 sha256 待 Geass/人类。
- **边界**：未写 `public/` / `current-note` / `opencode/` / f26 madoka 写面；未重启共享核/桥；未 git；未调用 question。**f28 整体仍未闭合、不可签收。**



---

## 二十一、8770 部署窗（F-03=A）· W4-M2/head 生产生效（2026-11-09，append-only）

> 执行 = F03-DEPLOY。brief = `ledger/f03_deploy_brief.md`；证据 = `test_reports/f28/f03_deploy/**`。**不签收 f28。**

- **前置实测修正（过期口径）**：8770 自 11-09 00:17 由他线「从 DOWN 拉起」后**已运行 W4-M2**（Q3 语义载荷行为可证）；「8770 仍旧码 / W4-M2 未生效」不再成立。head 增量（00:18:21）仅 **F05-D10（f24，人类 F-05=D）**。
- **账本迁移口径修正**：coord 卷「4 条旧键 tombstone」为**原始行数**；**活跃旧格式 compact 键 = 0** ⇒ `migrate()` 两跑 `[]`、账本行数不变。**DF-1 不可逆损失 = 0**。
- **本窗动作**：00:51 精确 PID 重启桥（14904→**7544**；排除 kernel 21340 / guardian 13600）→ 加载 **current head = W4-M2 + F05-D10**。
- **F40 验证 PASS**（`f03_deploy/f40_verify`，1.565s）：healthz/kernelChannel up；semantics 200/12/1.0.0/1.1.0；Q3 语义载荷齐；Q6 活跃旧键 0 + 迁移幂等；madoka eureka；多 UI SSE 3×200；lease ready/4096；4096..4115 仅 21340；kernel health 200；23333 absent；head markers 全在。**Q6 live compact = UNDECIDABLE**（常规档位 `compaction_not_exposed`，未切档）。
- **共享面**：核 4096(21340) **未重启**、前后不变；23333 前后无监听、未触碰。
- **三值**：**C3 部署面 = 8770 已服务 Q3（生产）**；**C6 部署面 = 新码已加载 + 迁移幂等（compact live 未证）**；**C2 semantics 200/12 已在 8770**；C5/C7/C8 本窗未改判。**f28 整体仍未闭合、不可签收。**
- **残余**：Q6-live（档位）、DF-2（无 pre-W4M2/pre-F05D10 原始字节基线；补救=head 字节快照 + 反向改码配方）、F05-D10 live（f24）、23333 真人 UI attach、madoka chat 503 UI（f26）。
