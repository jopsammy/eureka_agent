# f26 · 模式与启闭体系 —— 结构面（topology.md）

> **锚位**：本文件是 S5 支线 **f26（模式与启闭体系）** 的**四锚点之「结构面」**（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md）。
> **定位**：承载 f26 的**工作图 / 工作包级点级矩阵 / 冲突图 / 最大独立集 / 委派树 / 调度设计 / 逐工作包 brief / 回退 / 证据落点**。读者 = 调度者、GN-004。**技术设计不混入本文件**（技术设计见各 WP 执行时的实现文档）。
> **层级**：**工作包级**（点 = 最小可独立闭合交付单元）。**拆点从交付物反推**，不按工作流正推（方法论 §4.6）。
> **生命周期**：滚动；变更走 append 区（§十四），不覆写已闭合结论。
> **上游一致性**：与 `.trae/specs/s5-finalization/topology.md` 一致——**f26 执行车道 = 上游 v9 `W1-MODE`（M 车道，`§15.2`/`§15.4`）；上游 `W2` 仅「收口坐签」**；回退锚点=透传档现状、装置=s0601、[V]=V3、写面与文件所有权图 §6.3 对齐。
> **修订记录 v1（2026-10-15）**：初版——9 工作包（WP0~WP8）+ 工作包级冲突图/独立集/调度/逐包 brief。
> **修订记录 v3（2026-10-15）· 跨单元一致性就地修正**：**F6** §八 接口表 f23 行补登记「消费 f23 P-04 段栈装配契约」；**F3** §4.3/§六 madoka 串行令牌校正为 `f26 → f28`（**f29 无 madoka 写面，不占该共享面**）。
> **修订记录 v4（2026-10-16）· 写法归一（结构统一 v-next）**：按 `.trae/specs/s5-finalization/_统一写法规范.md` §一 重排为 15 节——补「〇 支线定位」；§一 增/校准 **mermaid 委派拓扑图**（实线=严格依赖、虚线=接口依赖）；术语按规范 §三 统一；「独立闭合判据」按规范 §四 EARS 化。**语义不变**：WP 划分（9）/判据数值/独立集（2+2+4+1）/冲突边逐条一致。
> **修订记录 v5（2026-10-16）· v5 语义重构（madoka 抽象对齐）**：§〇 增 madoka 抽象层段；WP6 → 「启闭（madoka 层）拨动」、WP7 → 「madoka 构成显隐门控」；§三/§七/§十二 同步。**外壳（15 节 + mermaid）与 WP 数/判据/独立集不变**；详见 §十四 v5 条目。
> **修订记录 v6（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F1** §〇/§十二/§十四 madoka 定义补「的」（逐字一致）；**F-C** §十四 v4 回退点改述为「**依 append 区 v4 / v5 条目重建**」（原快照 `_snapshots/f26_topology.pre-struct-unify.md` 已按人类指示删除）；**F6** §七「各工作包为叶」→「**各工作包为单点工作包**」。
> **修订记录 v7（2026-11-01）· 指挥模式档位增补（人类裁决）**：档位轴两档→**三档**（贤者/指挥/疯狂）。① §〇 三档定位；② §一 10 WP + mermaid（新增 **WP9 指挥模式行为纪律**）；③ §二 D10；④ §三 WP9 行 + WP1/WP4/WP5 判据/写面调整；⑤ §四 新增 `WP1→WP9` 严格依赖边 + `WP3↔WP9` 段栈区段占位避让；⑥ §五 独立集 **B3 宽 4→5**（2+2+5+1=10）；⑦ §七/§八 WP9 brief；⑧ §十 WP9 回退；⑨ §十四 v7。**变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。
> **修订记录 v8（2026-11-01）· W0-CONTRACT P1 落锚（GN-004 T1 准入前置）**：**P1-5** 写面与回退基线对齐实况——① §三 WP4 写面「新建 `EurekaToggle`」→「**已存在（f30 B6 D5b 载波）→ 扩展** + 新建通用过渡 hook」；② §三 WP6 写面「`EurekaQuickStartButton` 改造 + `AgentNavbar` 挂点」→ 「**`MadokaSwitch`（主体）+ `Sidebar.tsx:74`/`TabContainer.tsx:240` 挂点**；`EurekaQuickStartButton` = 退役垫片」；③ §八 WP4/WP6 brief 同步；④ §十 WP4/WP6 回退点 → 「**两态 `EurekaToggle` 现状 / `MadokaSwitch` 现状**」（原「原生 `Switch`」「一键启动按钮」实况已不存在）；**P1-7** §4.4 共享写面表补 `modules/模块7`（WP1↔WP9 同目录）+ 上游 §15.3 U0 桥令牌补 f26 WP3 区段（diff 呈主线程）；**P1-6** 头部「属 S5 W2」→「执行车道 = W1-MODE（上游 v9）；W2 仅收口坐签」。**语义不变**：WP 数（10）/判据数值/独立集（2+2+5+1）/冲突边结论均不变。
> **修订记录 v9（2026-11-01）· P1 复核补丁（GN-004 T1 第三轮）**：① **SOFT-4** §八 WP4「按需抽 `madokaCore`」→「**必须收编或声明单向依赖**（二选一留痕，禁止两套过渡编排）+ 静态断言覆盖 `EurekaToggle`/`useToggleTransition`/`madokaCore`/`useMadokaMode` 四处」；② **SOFT-1** §十二 cherry 现态加注「2026-10-15 读源记录，部分已被 v8 实况取代」（`EurekaQuickStartButton` = 垫片、真实挂点 = Sidebar:74/TabContainer:240）；③ **观察-2** §十 增「回退层级」：先 WP6 后 WP4（`MadokaSwitch` 消费 `EurekaToggle`），WP9 为**组合回退**（须同批撤 WP1+WP5+WP9）；④ **观察-4** §五 B3 独立性依据改「挂点文件（`Sidebar`/`TabContainer`）」；⑤ **观察-1** §八 WP1 三档命名改契约键全称 + 简写声明。**独立集/边结论/判据数值不变。**

---

## 〇、支线定位（一个「整体方案」）

**一句话主题**：模式与启闭体系——**贤者/指挥/疯狂三档** + eureka/chat **启闭** + **自压缩纪律** + **指挥模式行为纪律**，共用同一套**拨动开关机制**与 **U7 档位语义**。

**madoka 抽象层（v5 语义对齐，2026-10-16；v7 扩三档）**：madoka = 「罩着 eureka 的一切」的抽象层 = **eureka 相对 chatbox 的差异总和**；本支线的**「启闭」= madoka 层开关（外层）**，**「档位（贤者/指挥/疯狂）」= madoka 治理子部分（内层，仅 eureka 态下有意义）**。现有 `madoka_compiler`/`madoka_orchestrator` = madoka 的治理子部分（**仅一部分**）。**构成清单（五组）见 spec §〇.2；开关架构（单一状态源 + 四门控层：渲染层 / cherry 主进程 / 核配置 / U0 桥）见 spec §〇.3。** 故本单元 = **madoka 层开关 + 层内档位 + 自压缩纪律** 的整体方案。

**为何本单元不可再拆（上层不再下拆支线）**：档位、启闭、自压缩三面**须融汇贯通**——同一拨动机制被**内层档位（WP5）**与**外层启闭（WP6）**两处复用（I7 禁第二套实现），档位语义经 U7 契约统一编译为 U3 策略（WP1→WP2）。若拆为多条支线，必然出现「拨动机制两套实现」「档位语义双源漂移」，违反「一个**整体方案** = 一条支线」原则。故 f26 **内部只做工作包级并行委派（扁平）**，不再上拆支线。

**单元级回退**：透传档现状（U7 未启用，见 §十）。

---

## 一、工作图总览（含委派拓扑图）

- **根（本支线）**：f26「模式与启闭体系」——**一个「整体方案」**（档位 + 启闭 + 自压缩共用拨动开关机制与 U7 档位语义，须融汇贯通）。
- **工作包（WP）**：**10 个（WP0~WP9）**，每个 = 最小可独立闭合交付单元。
- **中层**：本支线**不设独立中层**（扁平即成立——工作包间簇结构弱、接口窄；若后续某 WP 内出现密集子交互，由该 WP 执行时自设子锚，递归同构）。

**委派拓扑图**（**实线 = 严格依赖边；虚线 = 接口依赖边**；调度边不入图，见 §六）：

```mermaid
flowchart TD
  R["f26 root（模式与启闭体系）= 一个整体方案"]
  WP0["WP0 契约冻结核查 [V]V3"]
  WP1["WP1 U7 编译核心"]
  WP2["WP2 档位注入治理运行时"]
  WP3["WP3 自压缩暴露+纪律"]
  WP4["WP4 拨动开关共享机制"]
  WP5["WP5 贤者·指挥·疯狂拨动前端"]
  WP6["WP6 启闭（madoka 层）拨动"]
  WP7["WP7 madoka 构成显隐门控"]
  WP8["WP8 一致性收口+双通道"]
  WP9["WP9 指挥模式行为纪律"]
  R --> WP0
  WP0 --> WP1
  R --> WP4
  WP1 --> WP2
  WP1 --> WP3
  WP1 --> WP9
  WP4 --> WP5
  WP4 --> WP6
  WP6 --> WP7
  WP2 --> WP8
  WP3 --> WP8
  WP5 --> WP8
  WP7 --> WP8
  WP9 --> WP8
  WP2 -.-> WP5
```

**工作包清单（文本对应图）**：WP0 契约冻结核查（[V]V3 门，含指挥档 s0601）· WP1 U7 编译核心（含指挥档）· WP2 档位注入治理运行时 · WP3 自压缩暴露+纪律 · WP4 拨动开关共享机制（三态）· WP5 贤者·指挥·疯狂拨动前端 · WP6 启闭（madoka 层）拨动 · WP7 madoka 构成显隐门控 · WP8 一致性收口+双通道（六组合）· WP9 指挥模式行为纪律。

**三层角色**：根=主控会话（受人类指挥）；工作包（WP）=委派单元；WP 内如需再拆，由该 WP 执行时自定子锚（递归同构）。

---

## 二、从交付物反推拆点（§4.6 四步）

> 方法论 §4.6 拆点四步。**列交付物 → 闭合检验 → 粒度双界 → 冲突面标注**。

### 2.1 交付物清单（来自 spec.md §五 输出契约 + 六稿 §7.6 U7 + 备忘点 1/3）

| # | 交付物 | 候选点 |
|---|---|---|
| D1 | U7 契约可用性核验结论（可用/需 s0601） | WP0 |
| D2 | U7 档位配置器实现（`load_preset`/`compile_to_u3_strategy`/`self_compaction_gate`，**含指挥档**）+ 契约测试 | WP1 |
| D3 | 档位策略注入治理运行时（U7→U3 生效，**含指挥档 allow + EC-7 开**） | WP2 |
| D4 | 自压缩暴露接线（**指挥/疯狂暴露**/贤者不暴露）+ 压缩点纪律提示词 | WP3 |
| D5 | 拨动开关共享组件 + 过渡控制器（**支持三态分段**） | WP4 |
| D6 | 贤者·指挥·疯狂拨动前端（置换 permissionModeTool/AgentModal） | WP5 |
| D7 | 启闭（madoka 层）拨动（拨动 + 启动演出 + 上下文保持） | WP6 |
| D8 | madoka 构成清单（= eureka 相对 chatbox 差异全清单，spec §〇.2）+ 逐项显隐门控（四门控层） | WP7 |
| D9 | 六组合一致性 + 双通道端到端 + 证据落点 | WP8 |
| D10 | 指挥模式行为纪律段（委派逐项攻坚 / 关键节点拓扑复核 / 中层语义层与波次调优 / 设计分叉请示 / 关键节点总体汇报 / 决策点集中化） | WP9 |

### 2.2 闭合检验（写不出独立闭合判据者不是点）

- D1~D10 均能写出「独立闭合判据」——见 §三 末列。**无碎片点**。
- 粒度双界（E1）：每 WP 的产出是「可独立判定的最小语义单元」（如「拨动机制单测绿 + 静态断言无第二套实现」合格）；单 WP 体量在单上下文可稳定完成（[L_min, S]）。**无「一行代码」级碎片，无「整支线」级过粗。**

### 2.3 冲突面标注

逐点五列（写面/装置/依赖/验证批次/上下文）→ 见 §三。

---

## 三、点级矩阵（工作包级 · 六列）

> 六列：写面〔文件/函数/区段〕· 装置 · 依赖 · 验证批次 · 上下文 · **独立闭合判据**。**无"待定"**。

| WP | 写面（文件/区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **WP0** 契约冻结核查（[V] V3） | 只读 `public/interface_stub/U7_mode_configurator.pyi`、`public/config_template/governance_mode_preset.schema.json`；写本支线目录（核查记录） | 无 | — | 批0（静态核对） | 可隔离 | 当核对 U7 契约（`.pyi` + `governance_mode_preset.schema.json`），应产出核查结论并落盘（可用 / 需 s0601）；当结论为「需变更」，应走 s0601 + [V] V3，当结论为「无需变更」，应登记冻结核准（版本确认）；当未走 s0601，**U7 契约文件指纹应不变**，以便按改前快照复算；字段对位表应纳入 **`self_compaction_gate` 缺口**（现行 `.pyi` 未定义 → 预期 s0601 MINOR 补口 → [V] V3 冻结）；**应纳入指挥档扩展（`modes` 增「指挥档」+ `defaults.active_mode` 枚举增项 → s0601 MINOR → [V] V3）**；应**登记轴差异**（U7 第二轴=行动/工作台 vs f26「启闭」=madoka 层开关；启闭=§〇.1/§〇.3，非 U7 preset、未写入 U7 schema） |
| **WP1** U7 编译核心 | `modules/模块7_档位配置器/u7_mode_configurator.py`（`load_preset`/`compile_to_u3_strategy`/`self_compaction_gate`/档位语义表）、`test_u7.py`、`__init__.py` | 无（pytest） | WP0 | 批1 | 可隔离（brief 含 .pyi + schema + 单测范式） | 当运行契约测试，套件应全绿：`load_preset`/`compile_to_u3_strategy` 签名应匹配 `.pyi`（`self_compaction_gate` 现行 `.pyi` 未定义，签名以 WP0 补口后 `.pyi` 为准）；当装常规档，编译应产出 `{default_reply:"ask",ec7_enabled:true}`；当装狂奔档，编译应产出 `{default_reply:"allow",ec7_enabled:false}`；**当装指挥档，编译应产出 `{default_reply:"allow",ec7_enabled:true}` 且 `auto_continue=true`、`review_court_active=true`**；`self_compaction_gate(常规档)` 应返回 `false`、`(指挥档)` 应返回 `true`、`(狂奔档)` 应返回 `true`；当触发 `PresetNotFoundError`/`PresetCompileError`，分支应可复现 |
| **WP2** 档位注入治理运行时 | `modules/模块3_控制面闸门/u3_control_plane_gate.py`（档位策略应用点）、`madoka_orchestrator.py`（EC-7 门随 `ec7_enabled`） | 共享核/桥（活测） | WP1 | 批2 | 可隔离（brief 含 U3 求值链 + 编译产物结构） | 当装常规档，U3 默认裁决应为 `ask`；**当装指挥档，默认应为 `allow` 且 EC-7 仍开启（仍可产生 EC-7 挂起）**；当装狂奔档，默认应为 `allow` 且不再产生 EC-7 挂起；**指挥/狂奔档下 `review_court_active` 均应为 `true` 且在岗可观测**（GN-004 调度口不因档位关闭） |
| **WP3** 自压缩暴露 + 纪律 | 执行者提示词段（装配段栈，落点待刺探，候选：`modules/模块0` 段库 / cherry `EurekaAgentService` / 核 agent prompt）；`modules/模块0_核适配层/`（compact 暴露过滤 hook）；与 f28 接口 | 共享核（注入活测） | WP1（消费 `self_compaction_gate`）；接口依赖 f28（compact 能力） | 批3 | 可隔离 | 当以 stub compact 工具验证，贤者档暴露清单应**不含** compact、**指挥档与疯狂档应含** compact；当机械断言压缩点纪律提示词段，应检出"关键节点/批准冻结后/批收口后"锚点；`self_compaction_gate` 接口契约（签名+语义）应钉死并留痕 |
| **WP4** 拨动开关共享机制 | cherry `src/renderer/src/components/Eureka/EurekaToggle.tsx`（**已存在——f30 B6 D5b 载波，本 WP 为「扩展」而非新建**）、`src/renderer/src/hooks/useToggleTransition.ts`（**新建**：通用过渡控制器，相位集合可注入）、`src/renderer/src/components/Eureka/madokaCore.ts`（若抽通用 `deriveVisual`/`decideToggle`） | 无（renderer-browser 单测） | — | 批4 | 可隔离 | 当渲染拨动组件，应呈现**两态与三态两种形态** + 过渡中态（loading/禁用）+ 失败回滚；当静态断言实现，**同一组件应被三档（贤者/指挥/疯狂）与 eureka/chat 两处复用**（三态=同一组件状态位扩展，**无第二套实现**）；当运行单测，套件应全绿 |
| **WP5** 贤者·指挥·疯狂拨动前端 | `pages/home/Inputbar/tools/permissionModeTool.tsx`（置换为**三档**拨动）、`components/Popups/agent/AgentModal.tsx`（`soul_enabled`→档位）、`config/agent.ts`、i18n（新增 key） | 无 / CDP 活测 | WP4（复用 toggle，**实现级严格依赖**）；WP2（接线"应用档位"入口，**接口级，非实现级**） | 批5 | 可隔离 | 当 UI 拨动**三档中任一档**，应触发档位切换 → U3 策略生效（不改代码）；UI 显示态应与持久化档位一致；当切换失败，应回滚到前档；`permissionModeCards` 旧模式下拉应被**三档**拨动置换（无残留旧交互） |
| **WP6** 启闭（madoka 层）拨动 | `components/Eureka/MadokaSwitch.tsx`（**主体：已存在，扩展适配**）、`hooks/useMadokaMode.ts`（相位/展开/离场编排）、`hooks/useEurekaEngage.ts`（engage 链）、**挂点 = `components/app/Sidebar.tsx:74`（rail）+ `components/Tab/TabContainer.tsx:240`（tab）**；`EurekaQuickStartButton.tsx` = re-export 垫片（**不再作写面**） | CDP 活测 + blackbox bringup | WP4（复用 toggle） | 批6 | 可隔离 | 当拨到 eureka 侧，应触发启动演出 + eureka 满血（madoka 层生效）；当拨回 chat 侧，应回到原生 chatbox（madoka 不发生）；**同一会话消息序列切换前后应连续**（上下文保持）；当启动演出失败，应可降级（记未闭合不阻断） |
| **WP7** madoka 构成显隐门控 | 四门控层（渲染层 / cherry 主进程 / 核配置 / U0 桥）；**spec §〇.2 构成清单锚点** | CDP 活测 | WP6（消费启闭状态） | 批7 | 可隔离 | 当关(chat)，madoka 构成清单（spec §〇.2）内每一项应不可达；当开(eureka)，应恢复；清单应与门控点**双向覆盖**一致（无遗漏/无多余，逐项可复算） |
| **WP8** 体系一致性收口 + 双通道 | `test_reports/f26/**`（证据）、本支线目录（锚点回填 + 活测清单） | CDP + 共享核/桥 | WP2、WP3、WP5、WP7、**WP9** | 批8（端到端） | 可隔离 | 当切换**六组合**（三档×启闭），应不改代码可切且互相一致（chat 形态下治理档位不生效且不报错）；当运行通道 A，应全绿，运行通道 B MDLT，应全绿；证据应落 `test_reports/f26/`；当演练回退点，应通过 |
| **WP9** 指挥模式行为纪律 | 执行者提示词段栈（**区段所有权隔离**：指挥模式行为纪律段；落点同 WP3 待刺探）、`modules/模块7_档位配置器/`（档位语义表增指挥档 description）、（可选）f25 规划体系接口 | 共享核（注入活测） | WP1（消费指挥档 preset / `self_compaction_gate`）；f23（P-04 段栈装配契约）；接口依赖 f25（规划体系，未就绪则降级） | 批9 | 可隔离 | 当机械断言指挥模式提示词段，应检出：①委派逐项攻坚；②关键节点（波次结束/人类新意图/裁决/遇到新局面/变更）拓扑复核；③中层语义层调优与拓扑波次调度；④设计意图分叉请示；⑤关键节点总体汇报；⑥决策点集中化（集中≠沉默跳过）；当注入指挥档提示词，agent 应在设计分叉处触发 question 而在普通推进处不触发；三档行为映射矩阵应无歧义 |

**逐点核对**：10 WP 全部六列填满，无"待定"；每 WP 有独立闭合判据（§三末列）。**判据↔WP 双向覆盖见 checklist §一。**

---

## 四、冲突图（工作包级 · 边型四分类）

> 边分类规则（方法论 §4.6）：共享写面→严格依赖 / 调度边；共享装置→**调度边**；严格依赖（K ∉ Fold）→ **严格依赖边**；非严格→并行边 + 风险标注；无关系→并行边。

### 4.1 严格依赖边（K ∉ Fold）

| 边 | 依据 | 若并行，坏在哪（B2 自检） |
|---|---|---|
| WP0 → WP1 | 契约核查是实装基准；WP1 须"对着冻结契约"实装 | 契约未核先实装→实装漂移到错误契约，返工 |
| WP1 → WP2 | WP2 消费 WP1 `load_preset`/`compile_to_u3_strategy` 产物 | 并行→WP2 需重复实现档位语义（双源漂移） |
| WP1 → WP3 | WP3 消费 WP1 `self_compaction_gate` | 并行→WP3 需重复实现门控语义（双源漂移） |
| WP1 → WP9 | WP9 消费 WP1 指挥档 preset 语义 / `self_compaction_gate` | 并行→WP9 需重复实现指挥档语义（双源漂移） |
| WP4 → WP5 | WP5 复用 WP4 拨动组件/控制器（I7） | 并行→WP5 自造拨动，违反 I7（第二套实现） |
| WP4 → WP6 | WP6 复用 WP4 拨动组件/控制器（I7） | 同上 |
| WP6 → WP7 | WP7 门控消费 WP6 启闭状态 | 并行→WP7 需重复实现启闭状态源 |
| {WP2,WP3,WP5,WP7,WP9} → WP8 | 收口=全部前置达判据后做体系一致性/端到端 | 并行→收口对未闭合的前置做一致性断言=假闭合 |

### 4.2 接口依赖边（并行边 + 风险）

| 边 | 依据 | 风险 |
|---|---|---|
| WP2 -.→ WP5 | WP5 仅接线 WP2 的"应用档位"入口（**接口级，非实现级**） | 接口漂移（入口签名未冻结） |

> 注：WP2→WP5 已入 §一 mermaid 虚线（接口依赖）；实现级依赖唯一走 WP4→WP5（§4.1），故 WP2↔WP5 在 §4.4 仍为并行（**非伪并行**）。

### 4.3 调度边（共享装置 · 非必然串行）

| 装置 | 涉及 WP | 调度设计 |
|---|---|---|
| 共享核 / 桥（活测） | WP2, WP3, WP6, WP7, WP8, **WP9** | §4.15 offset 领用（`EUREKA_SPECTRUM_OFFSET`）+ 资源护栏（§4.16 单一重栈、spawn 门、≤5min）+ 验证批次合并 |
| dev 实例（CDP） | WP5, WP6, WP7, WP8, **WP9** | 单支线单一重栈（§4.16）；批次内活测串行，开发委派可并行 |

### 4.4 共享写面边（严格依赖或占位避让）

| 共享写面 | 涉及 WP | 边型 | 处理 |
|---|---|---|---|
| `modules/模块3`（U3/madoka） | WP2（本支线独占）；**跨支线** f28（**f29 无 madoka 写面，不占该共享面**） | 跨支线严格依赖边 | **f26 先持令牌**（f26→f28）；f28/f29 触核错峰 |
| cherry `i18n`（zh-cn/en-us 等） | WP5, WP7 | 调度边 | 占位避让（各写各 namespace/key，禁行级覆盖）|
| `modules/模块7`（U7 档位配置器） | **WP1（独占写面：`u7_mode_configurator.py`/`test_u7.py`/`__init__.py`）**、**WP9（同目录追加：档位语义表 `description` 字段 + `DISPLAY_TO_PRESET` 映射常量）** | **支线内共享写面（严格依赖 + 区段所有权）** | WP9 严格依赖 WP1（§4.1 `WP1→WP9`）；**WP9 只增 `description` 文案与 `DISPLAY_TO_PRESET` 常量，不改 WP1 的编译/门控语义**；同一文件时 WP9 串行于 WP1 之后（同 `modules/模块3` 令牌口径） |
| cherry `AgentNavbar.tsx` / `Sidebar.tsx` / `TabContainer.tsx`（挂点） | WP6（挂载）、WP7（门控显示） | 严格依赖边 + 文件级避让 | WP6 先行（WP6→WP7 已在 4.1）；**只读避让为主**（挂点已由 f30 B6 D5b 落在 Sidebar/TabContainer）；跨支线 f27/f29/f37 占位避让 |
| 提示词段栈 / U0 桥 | WP3、**WP9**（本支线，**段栈区段所有权隔离**：WP3 压缩点纪律段 / WP9 指挥模式行为纪律段）；**跨支线** f28（能力融汇 U0 桥） | 跨支线调度边 + 支线内区段避让 | 占位避让（U0 同文件区段所有权隔离，见上游 topology §5.1/§十二）；**若段栈落点为单文件且无法区段隔离，WP9 串行于 WP3 之后** |
| `public/` 契约（U7/schema） | WP0（只读）；**跨支线** f28 | 调度边 | 逐项 s0601；**f26 先行冻结 U7，f28 顺延**（上游 §七） |

### 4.5 并行边（无关系）

| 对 | 依据 |
|---|---|
| WP4 ↔ WP1 | cherry 前端组件 vs 模块7 Python；写面不相交、无依赖 |
| WP2 ↔ WP5 | 模块3 vs cherry 输入栏；写面不相交。WP5 仅消费 WP2 **预定义接口**（"应用档位"入口，**接口级**）；实现级依赖唯一走 WP4→WP5（§4.1），故此处保持并行（**非伪并行**） |
| WP3 ↔ WP6 | 提示词/U0 vs cherry 拨动；写面不相交（跨支线 U0 占位避让） |
| WP9 ↔ WP4/WP5/WP6/WP7 | 提示词段 vs cherry 前端；写面不相交（WP9 仅提示词段 + 档位语义表；与 WP3 的段栈冲突已在 §4.4 区段隔离/必要时串行） |

**边型核对**：所有严格依赖边均答出"若并行坏在哪"（B2）；共享装置均有调度（C1）；无"减路回避"。

---

## 五、最大独立集（MIS）+ 波次 / 宽度声明

> 独立集取最大（B4）：同批两两无冲突（写面不相交 + 无严格依赖 + 装置可共存或已调度）。宽度=工程参数（§4.16/上游 §5.2）。

| 批 | 工作包 | 宽度 | 独立性依据 |
|---|---|---|---|
| **B1** | WP0, WP4 | 2 | WP0 只读 public/ 契约 + 写本支线目录；WP4 写 cherry 组件/hook；写面不相交、无依赖 |
| **B2** | WP1, WP6 | 2 | WP1 依 WP0；WP6 依 WP4；写面 模块7 vs cherry 不相交 |
| **B3** | WP2, WP3, WP5, WP7, **WP9** | 5 | WP2 依 WP1；WP3 依 WP1；WP5 依 WP4；WP7 依 WP6；**WP9 依 WP1**——依赖均已满足；写面两两不相交（`i18n` 占位避让、**挂点文件（`Sidebar`/`TabContainer`）由 WP6→WP7 严格依赖边已消解**、**WP3↔WP9 段栈区段所有权隔离**） |
| **B4** | WP8 | 1 | 依 {WP2,WP3,WP5,WP7,WP9} 全达判据 |

**分配核对**：B1(2)+B2(2)+B3(5)+B4(1) = **10 ✅**（= 工作包总数）。
**注**：B3 宽 5——WP5/WP7/WP9 开发可并行，**活测因单一实例串行**（§4.16）；此宽度是开发并行度，不是并发实例数。**若段栈落点为单文件无法区段隔离，WP3→WP9 在批内串行（宽度降为 4），不影响独立集语义**。

---

## 六、调度设计

| 共享面/装置 | 调度设计 |
|---|---|
| `modules/模块3` 令牌 | **f26 → f28** 串行令牌（上游 §七；**f29 无 madoka 写面，不占该共享面**）；f26 内 WP2 独占，不与 f28 并写 |
| 共享核 / 桥（活测） | §4.15 offset 领用 + §4.16 资源护栏；跨线重载/清场先协同通告（`cross-branch-coordination`）|
| dev 实例（CDP） | §4.16 单一重栈；WP5/6/7 活测合并入批（C2）|
| cherry 渲染层争用 | 文件所有权图 + 占位避让（`i18n` namespace 分离）；f30 收敛段兜底 |
| `public/` 契约 | 逐项 s0601；f26 先行冻结 U7，f28 顺延 |
| 提示词段/U0 桥 | 与 f28 占位避让（同文件区段隔离）；**支线内 WP3（压缩点纪律段）/ WP9（指挥模式行为纪律段）区段所有权隔离，单文件时 WP9 串行于 WP3 后** |

---

## 七、委派结构与深度

> 委派树：`根 f26 → 工作包 WP0..WP9`（**扁平，不设中层**）。每工作包 brief 含**边界/接口/判据/禁区/前置**（委派就绪三准绳：任务干净 / 上下文独立 / 闭合判据明确）。

- **深度 = 1（不建中层）**：f26 规模（10 工作包；工作包间簇结构弱、接口窄）不足以让中层净收益 > 开销，故**不建空壳层**（F1/F4）。
- **深度不在上层固定**：若某 WP 内出现密集子交互，由该 WP 执行时**自设子锚（递归同构）**，上层不预固定（裁决㉔）。
- **准入（建层资格）**：各工作包为单点工作包（干净 / 上下文可隔离 / 闭合判据明确）；f26 内中层**净收益为负**→ 不建。
- **逐工作包委派就绪 brief**：见 §八。

---

## 八、逐工作包委派就绪 brief（+ 回退点 + 证据落点）

> 每个工作包可直接交付执行 agent 开工（委派就绪三准绳：任务干净 / 上下文可隔离 / 闭合判据明确）。brief 五要素 = **边界 / 接口 / 判据 / 禁区 / 前置**；回退点见 §十，证据落点见本节末表。

### WP0 · 契约冻结核查（[V] V3 门）
- **边界**：只读 U7 `.pyi` + `governance_mode_preset.schema.json`；只写本支线目录核查记录。**不写 public/**。
- **接口**：产出=核查结论（可用/需 s0601）+ 字段对位表（`permission_default`/`auto_continue`/`review_court_active`/`ec7_enabled` ↔ U3 现有能力）；字段对位表须纳入 **`self_compaction_gate` 缺口**（现行 `.pyi` 未定义 → 预期 s0601 MINOR 补口 → [V] V3 冻结）；**须纳入指挥档扩展**（`modes` 增「指挥档」+ `defaults.active_mode` 枚举增项 → s0601 MINOR → [V] V3）；并**登记轴差异**（U7 第二轴=行动/工作台 vs f26「启闭」= **madoka 层开关**；启闭=§〇.1/§〇.3，**非 U7 preset**、未写入 U7 schema）。
- **判据**：见 §三 WP0 行。
- **禁区**：不得直接编辑 public/ 契约；不得绕过 [V] V3。**[V] V3 由主线程拉起（GN-004 独立审查 + AskUserQuestion 人类裁决）；subagent 不自拉 [V]**——遇 [V] 须显式提醒主线程（rules-0 §四-5/§四-8）。
- **前置**：上游契约已存（S4.5 冻结）。

### WP1 · U7 编译核心
- **边界**：只写 `modules/模块7_档位配置器/`。
- **接口**：`load_preset(preset_name)->RulesetPreset`、`compile_to_u3_strategy(preset)->U3Strategy`、`self_compaction_gate(mode_name)->bool`；前两者严格匹配 `.pyi`，`self_compaction_gate` 现行 `.pyi` 未定义（签名以 WP0 补口后 `.pyi` 为准）；**档位语义表须含三档**（`常规档`/`指挥档`/`狂奔档`；行文简写「常规/指挥/狂奔」≡ 契约键去「档」，仅简写），指挥档 = `{permission_default:allow, ec7_enabled:true, auto_continue:true, review_court_active:true}`。
- **判据**：见 §三 WP1 行。
- **禁区**：不跨模块 import；不硬编码档位以外的配置；不写 public/。

### WP2 · 档位注入治理运行时
- **边界**：只写 `modules/模块3_控制面闸门/`（令牌内）；不改 U0/U1/U6。
- **接口**：消费 U7 `compile_to_u3_strategy` 产物；暴露"应用档位"入口（供前端/启动调用）。
- **判据**：见 §三 WP2 行。
- **禁区**：不新增治理逻辑（S3 缺口不补，L3 上报）；不削弱 GN-004 审查庭；不跨模块 import。

### WP3 · 自压缩暴露 + 纪律
- **边界**：提示词段栈 + `modules/模块0_核适配层/`（暴露过滤 hook）；**不触核**。
- **接口**：与 f28 的 `self_compaction_gate` 契约（签名+语义）；compact 暴露过滤点（hook）。
- **判据**：见 §三 WP3 行。
- **禁区**：贤者档不得暴露 compact（I5）；不改核；与 f28 U0 桥占位避让。

### WP4 · 拨动开关共享机制
- **边界**：**扩展** 既有 `components/Eureka/EurekaToggle.tsx`（f30 B6 D5b 载波：现仅 `value:boolean` 两态 + `phase` 驱动视觉）+ **新建** `hooks/useToggleTransition.ts`（通用过渡控制器，相位集合可注入；两态/三态共用）。**既有过渡编排（`madokaCore.deriveVisual`/`decideToggle` + `useMadokaMode`）必须「收编或声明为单向依赖」——二选一并留痕，不得并存两套编排**；静态断言须覆盖 `EurekaToggle`/`useToggleTransition`/`madokaCore`/`useMadokaMode` 四处。**禁止复制第三份开关**。
- **接口**：`<EurekaToggle value onTransition onChange />`（**两态与三态两种形态** + 过渡中态 + 回滚；三态=同一组件的状态位扩展）；供 WP5（三态）/WP6（两态）复用。
- **判据**：见 §三 WP4 行。
- **禁区**：不得实现第二套拨动（I7）；不改既有第三方 Switch。

### WP5 · 贤者·指挥·疯狂拨动前端
- **边界**：`pages/home/Inputbar/tools/permissionModeTool.tsx`、`components/Popups/agent/AgentModal.tsx`、`config/agent.ts`、i18n。
- **接口**：复用 WP4 `<EurekaToggle>`（三态形态）；接线 WP2 的"应用档位"入口；**三档顺序 = 贤者 | 指挥 | 疯狂**。
- **判据**：见 §三 WP5 行。
- **禁区**：`i18n` 只增 key 不覆盖；旧 `permissionModeCards` 下拉须置换干净。

### WP6 · 启闭（madoka 层）拨动
- **边界**：`components/Eureka/MadokaSwitch.tsx`（主体）、`hooks/useMadokaMode.ts`、`hooks/useEurekaEngage.ts`；**挂点 = `components/app/Sidebar.tsx`（rail）/ `components/Tab/TabContainer.tsx`（tab）——只读避让，非本 WP 主力写面**；`EurekaQuickStartButton.tsx` 为退役垫片（保留不改）。
- **接口**：复用 WP4 `<EurekaToggle>`；**启闭 = madoka 层开关（§〇.1），产出 madoka 层「开/关」单一状态源**（供 WP7 消费；现为 `settings.madokaEnabled` + `runtime.madoka.phase`）；启动演出走 f9-blackbox bringup 挂载点；会话上下文保持经 f14 会话层。
- **判据**：见 §三 WP6 行。
- **禁区**：不得丢失会话上下文（I6）；不得改为逐子部分各自开关（须**单一状态源**，§〇.3）；**不得破坏 `data-madoka-switch`/`-state`/`-phase` 机判锚**（f30/f26 活测依赖）；挂点文件与 f27/f29/f37 占位避让。

### WP7 · madoka 构成显隐门控
- **边界**：四门控层（渲染层 / cherry 主进程 / 核配置 / U0 桥）上的 madoka 构成门控点；**spec §〇.2 构成清单锚点**。
- **接口**：消费 WP6 启闭状态（**madoka 层单一状态源**，§〇.3）。
- **判据**：见 §三 WP7 行。
- **禁区**：清单须穷尽（**清单↔门控点双向覆盖**，无遗漏/无多余）；与 f30 视觉收敛对齐。

### WP8 · 体系一致性收口 + 双通道
- **边界**：只写 `test_reports/f26/` + 本支线目录锚点。
- **接口**：汇聚 WP2/3/5/7/9 证据；**六组合矩阵**（三档×启闭）。
- **判据**：见 §三 WP8 行。
- **禁区**：不对未闭合前置做一致性断言（假闭合）。

### WP9 · 指挥模式行为纪律
- **边界**：执行者提示词段栈（**指挥模式行为纪律段**，区段所有权隔离）；`modules/模块7_档位配置器/`（档位语义表指挥档 description）；（可选）f25 规划体系接口。**不触核**。
- **接口**：消费 WP1 指挥档 preset / `self_compaction_gate`；复用 `rules-7 §十一` 拓扑五要点语义（只读）；若 f25 已落地则接其波次/中层语义层接口，否则纯提示词段。
- **判据**：见 §三 WP9 行。
- **禁区**：不得把「自主执行」写成「无提呈」（I12）；不得把「决策集中」写成「沉默跳过」（I13）；与 WP3 段栈区段隔离（单文件时串行）。

**逐 WP 证据落点**：

| 内容 | 落点 |
|---|---|
| WP1 契约测试 | `test_reports/f26/wp1_contract/` |
| WP2 档位注入活测 | `test_reports/f26/wp2_governance/` |
| WP3 自压缩门控+纪律 | `test_reports/f26/wp3_compaction/` |
| WP4 拨动组件单测 | `test_reports/f26/wp4_toggle/` |
| WP5 档位拨动活测 | `test_reports/f26/wp5_mode_ui/` |
| WP6 启闭拨动活测 | `test_reports/f26/wp6_toggle/` |
| WP7 madoka 构成门控活测 | `test_reports/f26/wp7_capability/` |
| WP8 六组合一致性 + 双通道 | `test_reports/f26/wp8_matrix/`（**`wp8_rollback/` 不存在，已废**）；回退证据见 `wp5_mode_ui/rollback_drill.json` |
| WP9 指挥模式行为纪律 | `test_reports/f26/wp9_command/` |
| 锚点/活测清单 | `.trae/specs/f26-mode-switch-system/` |

**双落点**：台账（tasks.md §四）+ 本节证据路径；活测清单另落本支线目录（供根级总索引汇聚）。

---

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| f23（W0）→ f26 | — | 收敛后 AC 全谱（rules/skills/prompt/格式）；**消费 f23 P-04 段栈装配契约**（WP3 段栈落点） | rules/skills 写面（只读） |
| f25 → f26 | 指挥模式行为纪律段（若消费 f25 规划体系） | 规划入口按钮；**波次/中层语义层/决策集中语义**（WP9） | cherry `MadokaSwitch` 邻域 / `TabContainer`（**原 `EurekaQuickStartButton` 已退役为垫片，2026-11-01 更正**）；`rules-7 §十一`（只读语义源） |
| **f28 → f26** | `self_compaction_gate` 契约 | compact 能力（核→桥→渲染） | `public/`（governance_mode_preset）s0601；`modules/模块3` 令牌；U0 桥 |
| f27 → f26 | — | — | cherry `AgentNavbar`（占位避让；**非 f26 真实挂点**） |
| f29 → f26 | — | — | cherry `MadokaSwitch`、`Sidebar`/`TabContainer`（**原 `EurekaQuickStartButton`/`AgentNavbar` 已非真实挂点，2026-11-01 更正**）；核（错峰） |
| f30 → f26 | 视觉收敛输入 | — | cherry 全局视觉（收敛段兜底） |
| f26 → 用户 | 档位×启闭可切 + 自压缩纪律 + 指挥行为纪律 | — | — |

---

## 十、失败回退锚点

> **支线级回退 = "透传档"现状（U7 未启用）**（对齐上游 topology §九 f26 行）。

| WP | 回退锚点 |
|---|---|
| WP0 | 契约照现状冻结（不改） |
| WP1 | `modules/模块7_档位配置器/` 保持空（`.gitkeep`），档位不启用 |
| WP2 | 回退 U3 现行为（无档位策略，默认 `ask`），透传 |
| WP3 | 回退不暴露 compact（现状） |
| WP4 | 回退**两态 `EurekaToggle` 现状**（f30 B6 D5b 载体；三态扩展撤除，两态照常） |
| WP5 | 回退 `permissionModeTool` 现状（权限模式下拉） |
| WP6 | 回退 **`MadokaSwitch` 现状**（两态启闭；不扩三态档位联动） |
| WP7 | 不做能力显隐（现状全显） |
| WP8 | 不做收口（保留逐 WP 现状） |
| WP9 | 不加指挥模式行为纪律段（退回仅两档语义；指挥档不可用） |

> **回退层级（2026-11-01 P1 补）**：`MadokaSwitch` 消费 `EurekaToggle`，故 **WP4 与 WP6 回退为层级关系**（不互斥、不冗余）：**回退序 = 先 WP6 后 WP4**；WP4 回退（撤三态扩展）须保持 `MadokaSwitch` 两态兼容（§八 WP4 禁区已约束）。**WP9 回退为组合回退**（WP1 已编译指挥档 / WP5 已提供三档 UI 时，单点撤提示词段不足以"退回两档"，须同批撤 WP1+WP5+WP9）。

---

## 十一、树级自检 A–F

- **A 结构完整**：A1 判据↔WP 双向覆盖（f26-C1~C9 ↔ WP0~WP9，见 checklist §一）✅；A2 六列填满无"待定"✅；A3 边标型+依据 ✅。
- **B 并行合理性**：B1 每批两两无冲突（逐对复算：B3 的 `i18n` 占位避让、`AgentNavbar` 由严格依赖边消解、**WP3↔WP9 段栈区段隔离**）✅；B2 严格依赖边均答"坏在哪"✅；B3 逐点扫无"未归因严格依赖"✅；B4 独立集取最大（B3=5，无无冲突点被拆批）✅。
- **C 调度**：C1 共享面/装置均有调度（令牌/offset/占位避让/段栈区段隔离）✅；C2 验证批次合并（WP5/6/7/9 活测合并入批）✅。
- **D 可复算**：D1 矩阵→冲突图→独立集重算一致 ✅；D2 假设清单（§十二，已验证 vs 推断）✅。
- **E 风险**：E1 逐 WP 回退点 ✅；E2 重开条件 ✅。
- **F 树级**：F1 无中层准入需求（扁平成立，不建空壳层）✅；F2 接口表完整 ✅；F3 工作包=单点工作包（三准绳：干净/上下文可隔离/判据明确）✅；F4 无空壳层/无自利并案 ✅；F5 深度=1（无凑层级）✅；F6 跨簇共享面有调度 ✅。
- **通过标准**：A–F 全过 + 无"未归因" → 可提交 GN-004 T1。

---

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证**（读源确认）：
- U7 契约存在：`public/interface_stub/U7_mode_configurator.pyi`（v1.0.0，定义 `RulesetPreset`/`U3Strategy`/`load_preset`/`compile_to_u3_strategy`）+ `public/config_template/governance_mode_preset.schema.json`（v1.0.0，两档：常规档/狂奔档）。**指挥档为人类 2026-11-01 裁决新增第三档，现 schema 尚未包含，须 s0601 MINOR 扩展 `modes` + `defaults.active_mode` 枚举**（WP0/[V] V3）。
- `modules/模块7_档位配置器/` **当前为空**（仅 `.gitkeep`）——U7 未实装。
- `modules/模块3_控制面闸门/` 已有 `madoka_compiler.py`（声明→核 permission ruleset）、`madoka_orchestrator.py`（治理上交编排）、`u3_control_plane_gate.py`——**均为 madoka 的治理子部分（非 madoka 全部）**（v5 语义对齐）。
- madoka 抽象层语义（人类澄清 v5，`03_S5规划优质实践记录.md §九`）：**madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**；`madoka_compiler`/`madoka_orchestrator` = 治理子部分；启闭 = madoka 层开关；档位 = 治理子部分（内层）。
- cherry 现态（**2026-10-15 读源记录；部分已被后续实况取代，见 §三 WP4/WP6 与 §十四 v8**）：`permissionModeTool.tsx`（输入栏权限模式 QuickPanel，四模式）、`SoulModeSetting.tsx`/`AgentModal.tsx`（`soul_enabled` 开关，联动 `bypassPermissions`）、`EurekaQuickStartButton.tsx`（**当时为**顶部"Eureka Agent"小火箭按钮、非拨动；**现为 re-export 垫片**）、`AgentNavbar.tsx`（**当时为**顶栏挂点；**现无 MadokaSwitch 挂载，实际挂点 = `Sidebar.tsx:74` / `TabContainer.tsx:240`**）。
- opencode 核具备 compact 路由（`POST /api/session/:sessionID/compact`，v2 spec：显式手动压缩为 deferred 但 route 存在）。
- 治理族配置落点：`模块3/agent_config/Geass`、`模块2/agent_config/Homura`、`模块5/agent_config/GN-004`。

**推断**（待刺探，不用于合并/拆分）：
- `permission_default`/`auto_continue`/`review_court_active` 在现行 U3/U6 是否有对位实现（**S3 缺口风险**——WP0 刺探确认）。
- 执行者提示词段栈的权威落点（`modules/模块0` 段库 / cherry `EurekaAgentService` / 核 agent prompt）。
- madoka 构成清单（= eureka 相对 chatbox 差异全清单）的完整枚举（WP7 刺探+确认；spec §〇.2 为代表项，执行期补全 file:line）。
- f28 compact 能力就绪时序（WP3 接口依赖）。

---

## 十三、重开条件

（同 spec.md §十一，为本文件权威副本。）

| 触发 | 动作 |
|---|---|
| 人类对支线拆分/整体性裁决变化 | 重算本支线拓扑与波次 |
| U7 契约需变更（V3 → s0601） | 重评 WP1/WP2 与各 WP 接口 |
| 依赖误判暴露（f28 compact 未就绪） | 重评 WP3 与 B3 |
| cherry 文件所有权与实况不符 | 重评冲突图与 B3 宽度 |
| 外部漂移（核 compact API 变更） | 只改 U0 边界 + 重评 WP3 |
| `modules/模块3` 令牌被 f28 抢占 | 重评 WP2 时序 |

---

## 十四、变更区（append-only）

> 变更须留三样：**变更日志 / 影响面 / 回退点**（先写后改）。不覆写已闭合结论。

- **v2（2026-10-15）· 修正记录（触发：GN-004 T1 警示放行，无 HARD）**
  - **变更日志**：① **F2**——§三 WP5 依赖列明确 "WP2（接线"应用档位"入口，**接口级，非实现级**）"，与 §4.1（实现级仅 WP4→WP5）、§4.4（WP2↔WP5 并行）统一；② **F5a**——§三 WP0 判据 + §七 WP0 brief 新增"第二轴差异登记"（U7 第二轴=行动/工作台 vs f26 第二轴=启闭；启闭=cherry 运行态，归 S5 层/f30）；③ **F5b**——§三 WP0/WP1 判据 + §七 WP0/WP1 brief 纳入 `self_compaction_gate` 缺口（现行 `.pyi` 未定义 → s0601 MINOR 补口 → [V] V3 冻结）；④ **流程**——§七 WP0 brief 禁区补 "[V] V3 由主线程拉起、subagent 不自拉"。
  - **影响面**：仅本支线结构面；WP 数/波次/独立集不变（9 = 2+2+4+1）；无新增/删除 WP，无新增严格依赖边。
  - **回退点**：回退本节 v2 条目即恢复 v1 措辞（WP0/WP1/WP5 判据与依赖语义回退；并行边不变）。

- **v3（2026-10-15）· 跨单元一致性就地修正（GN-004 整体 = 警示放行）**
  - **变更日志**：① **F6**——§八 接口表 f23 行补登记「**消费 f23 P-04 段栈装配契约**」（WP3 段栈落点）；② **F3**——§4.3 共享写面边 + §六 调度设计的 madoka 串行令牌校正为 **`f26 → f28`**（**f29 无 madoka 写面，不占该共享面**）。
  - **影响面**：§4.3 / §六 / §八；同步 `spec.md` §四 输入6 / §七 接口表。**WP 数（9）、波次、独立集不变**。
  - **回退点**：回退本 v3 条目即恢复 v2 措辞（令牌序列与接口登记回退；结构不变）。

- **v4（2026-10-16）· 写法归一（结构统一 v-next）**
  - **变更日志**：按 `.trae/specs/s5-finalization/_统一写法规范.md` §五 执行**外壳归一（仅结构/图/术语/规约句式）**——① 补「〇 支线定位」节（提炼自原 §一 根描述，无新语义）；② §一 **校准 mermaid 委派拓扑图**（新增虚线接口依赖边 `WP2 -.-> WP5`、根节点标签补「= 一个整体方案」；实线=严格依赖、虚线=接口依赖）；③ 节号重排为统一 15 节（原 §七 拆为 §七 委派结构与深度 + §八 brief；原 §八→§九、原 §九→§十、原 §十 证据落点并入 §八）；④ 术语统一（「叶」→「工作包」、「严格依赖（串行边）」→「严格依赖」，拆出 §4.2 接口依赖边）；⑤ 「独立闭合判据」列按规范 §四 **EARS 化**（数值/文件名照抄）。
  - **影响面**：仅本支线结构面外壳；**语义不变**——WP 数（9）、判据数值、冲突边、独立集（B1 2 + B2 2 + B3 4 + B4 1）逐条不变；无新增/删除 WP。
  - **回退点**：回退本 v4 条目即恢复 v3 外壳（节序与措辞回退；语义本就不变）；**重建依据 = 依本 §十四 append 区 v4 / v5 条目重建**（原改前快照 `_snapshots/f26_topology.pre-struct-unify.md` 已按人类指示删除）。

- **v5（2026-10-16）· v5 语义重构（madoka 抽象对齐）**
  - **变更日志**：采纳人类澄清（`03_S5规划优质实践记录.md §九`）——**madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**；现有 `madoka_compiler`/`madoka_orchestrator` = madoka 的**治理子部分**。① §〇 增 madoka 抽象层段（定义 + 层级模型：外层 madoka / 内层档位）；② §一 mermaid + 工作包清单 → **WP6「启闭（madoka 层）拨动」、WP7「madoka 构成显隐门控」**；③ §二 D7/D8 同步；④ §三 WP6/WP7 判据 + 写面（WP7 由「cherry 渲染层」改为「四门控层 + spec §〇.2 构成清单锚点」）同步；⑤ §七 WP0 轴差异登记 + WP6/WP7 brief 同步（WP6 产出 madoka 层**单一状态源**）；⑥ §十二 假设清单增 madoka 抽象层语义 + 构成清单枚举。
  - **影响面**：仅本支线结构面的**语义内容**；**WP 数（9）、判据数值、冲突边、独立集（B1 2 + B2 2 + B3 4 + B4 1）逐条不变**；外壳（15 节 + mermaid）不变。
  - **回退点**：回退本 v5 条目即恢复 v4 措辞（WP6/WP7 命名、§〇 madoka 段、判据/假设回退；结构不变）。

- **v7（2026-11-01）· 指挥模式档位增补（人类裁决）**
  - **变更日志**：在贤者与疯狂之间新增第三档「指挥档」——① §〇 三档定位（贤者/指挥/疯狂）；② §一 10 WP（新增 **WP9 指挥模式行为纪律**）+ mermaid（`WP1 → WP9`、`WP9 → WP8`）+ 工作包清单；③ §二 D2/D3/D4/D5/D6/D9 调整 + 新增 **D10**；④ §三 WP9 行 + WP1（指挥档编译）/WP4（三态）/WP5（三档 UI）/WP8（六组合）判据调整；⑤ §四 新增 `WP1 → WP9` 严格依赖边、`WP3↔WP9` 段栈区段占位避让、WP9 并行边；⑥ §五 独立集 **B3 宽 4→5**（2+2+5+1=10）；⑦ §六 段栈调度；⑧ §七 10 工作包；⑨ §八 WP9 brief + WP1/WP4/WP5/WP8 brief 调整 + 证据落点 WP9；⑩ §九 接口表 f25 行；⑪ §十 WP9 回退；⑫ §十一 自检 A1/B1/B4 更新；⑬ §十二 假设清单指挥档 s0601。
  - **影响面**：本支线结构面（新增 1 WP、1 严格依赖边、1 段栈避让边）；**WP 数 9→10；独立集 2+2+4+1 → 2+2+5+1**；判据新增 f26-C9；`public/` 契约需 s0601 MINOR（指挥档）。
  - **回退点**：回退本 v7 条目即恢复 v6 结构（删除 WP9、WP 数回 9、独立集回 2+2+4+1、删 f26-C9 与指挥档判据/字段）；**变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。

- **v8（2026-11-03）· 收口截面（append-only；结构不变）**
  - **变更日志**：① §九 接口表 f25/f27/f29 的旧挂点表述更正（`EurekaQuickStartButton` = 退役垫片；真实挂点 = `Sidebar:74` / `TabContainer:240`；`AgentNavbar` 仅占位避让）；② 追加收口三值（不改结构）。
  - **影响面**：**仅状态与旧挂点措辞**；WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点**均不变**。
  - **收口三值**：C1/C6 无条件已闭合，C4 条件闭合（口径 A 待 Q12）；C2/C5/C8/C9 未闭合（部分/拆条）；C3/C7 未闭合。WP0/1/3/5/6 已闭合；WP4 叶级已产出/组级未闭合；WP2/7/8/9 未闭合。CP0 已闭合；CP1 已闭合（附 Q9）；CP2 未闭合（就位）；CP3~CP6 未闭合。
  - **结论**：f26 整体 **未闭合、不可整支签收**；**无结构变更**；唯一判据面 = `test_reports/f26/closeout_package.md`（Q1–Q15）。GN-004：首轮阻断 → 复审 CAUTION-PASS。
  - **回退点**：回退本 v8 条目即恢复 v7 措辞与旧挂点表述（结构本就不变）。

- **v9（2026-11-04）· MDLT 补齐批（append-only；结构不变）**
  - **变更日志**：C3/C2-chat/C5/C9 以真实 dev 提示词注入补齐（证据 `test_reports/f26/w1/mdlt_20261103/`）；C9 结构根因 = `collect_segments` 无生产调用方（WP9 段未装配）。
  - **影响面**：仅证据与状态；WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点均不变。
  - **三值增补**：C3 **已闭合**；C2 chat 子句 **已闭合（行为面）**；C5 **未闭合**（规划入口残留）；C9 **当前不可判定**（段未装配）。
  - **回退点**：回退本 v9 条目即恢复 v8 三值（证据文件不删，仅撤回状态引用）。

- **v10（2026-11-04）·「做干净」叶（append-only；结构不变）**
  - **变更日志**：C5 / C9 只读定位 + 写面判定 + 最小补丁返回闸门包；C2 按六组合/幂等/chat 行为复核闭合。证据 = `test_reports/f26/w1/clean_20261103/`。
  - **拓扑结论**：**C5 写面 = §4.2.1 G 组 f25（`TabContainer.tsx:293-311`）**；**C9 装配点 = cherry 主进程 `OpenCodeKernelManager.ts:362-441`（不在任何授权写面）**。二者均需跨线令牌/授权 + 协同通告；本叶不实施。
  - **三值增补**：C2 **已闭合**；C5 **未闭合（闸门包）**；C9 **未闭合（闸门包）**。
  - **影响面**：仅状态与跨线需求登记；WP 数（10）、波次、独立集、冲突边、判据数值、回退点均不变。
  - **回退点**：回退本 v10 条目即恢复 v9 三值（证据文件不删，仅撤回状态引用）。


- **v11（2026-11-04）· C9 装配接线（append-only；结构不变）**
  - **变更日志**：人类授权 cherry `OpenCodeKernelManager.ts:362-441` 最小单行 + 模块0 sink。落点 = 模块0 `u0_prompt_segment_sink` + `_handle_apply_mode` 写段/reload + eureka prompt 追加 `{file:...active.md}` + 空 seed。
  - **拓扑结论**：C9 装配点由「未授权写面」转为「人类单行授权 + 模块0 可写面」；共享核 4096 只做 light reload（不重启），共享桥 8770 不重启（私有桥 28770 承担新码验证）。
  - **三值增补**：C9 **已闭合（机器面）**；C5 已闭合不变；C2 已闭合不变。
  - **残余**：共享桥 8770 旧进程 → 生产生效需协同重启；dev-26 无 syncable provider 的 reload 既有缺口未改（授权外）。


> v12（2026-11-04）· **MDLT v2 生产复跑（不改拓扑结构）**：dev-36 单实例串行执行 C3 / C9 / C2-chat；无新增分支 / 工作包 / 调度边；共享桥 8770 已为新码（pid 23416），本轮直接验证生产桥而非私有桥 28770。仅新增证据落点 `test_reports/mdlt_v2_20261104/f25f26_rerun/`。状态登记 `tasks §十一` / `checklist §十七` / `note §二十五` / `spec §十八`。**原文保真，以上为追加。**

- **v13（2026-11-08）· F3-A A–M 收口（append-only；结构不变）**
  - **变更日志**：C 重启档位持久化/回放；D 令牌轮换 ACL (R,W,D) + WARNING/ERROR；E 段写/reload 纳入回滚事务；F UI gate 始终 IPC + 启动回读；G B2 oracle 本 submission 化；H live 反事实红先证（B1/B3/B4/C）；I green2 D-T2 登记；J adapter 四值 UNDECIDABLE 独立 exit 4 / typecheck 经适配器 / agentTier 纯逻辑 jsdom 例外；K cleanup 侧车删除 + external_change_detected + 审计可选 instance；L 文档。证据 = `test_reports/f26/f3_ui_only_20261107/{channel_a*,mdlt_r3}`。
  - **拓扑结论**：F3-A 写面新增 `cherry-write-surface.md` L 组（逐文件，单次/本批）；SI-20000 承担 MDLT。**（原文保留）「共享桥 8770 未重启（dev-47/dev-48 在飞，未获协同窗口 → 闸门包）」**；**更正（2026-11-08 收口，GN-004 复核后）**：04:52 时 **dev-47（f24gb W6-G1d2）04:43 领用 / 04:55 释放（残留 vite 24232 / electron 11140）、dev-45（f34 W5-L5c）04:46 领用**（逐行读 `OFFSET_REGISTRY.md`，不得用「dev-45 唯一」概括）；8770 已精确 PID 受控重启 `11180→12960`（02:29:28，早于上述 claim；`closeout_final/8770_restart.json`），历史闸门包 = `mdlt_r3/8770_coordination.md`。
  - **三值增补**：A–M 机器面 + 受控 contract live = 已闭合（PASS）；共享桥 8770 生产生效 = **已闭合**（重启 + `closeout_final/8770_verify/**` PASS）。
  - **影响面**：WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点均不变。
  - **回退点**：回退本 v13 条目即恢复 v12 状态引用（证据文件不删；代码回退见变更档 §八逐项）。

- **v14（2026-11-08）· W2-C 静态材料（append-only；拓扑结构不变）**
  - **变更日志**：Q1 s0601 包（U7/U1/U3/prompt 四表面）；Q2/Q8 C5 全能力文本 + WP7 30 项 owner 表；Q5a/Q5b 品牌清点 + 载波只读校验；Q13 provider 证据/重测前置；Q14 auto_continue 接线/双通道/红队设计；Q6 空目录删除；Q7a/Q9/Q10/Q11/Q12/Q15 登记。
  - **拓扑结论**：无新增 WP/波次/调度边；W2-C 单线程静态（未拉叶），不占 live 窗。
  - **三值增补**：Q5b 静态 PASS；Q12 C4 条件闭合（引用=Q12 裁决）；其余材料项未闭合；Q1 public 未改。
  - **影响面**：WP 数/波次/独立集/冲突边/判据数值均不变。
  - **回退点**：回退本 v14 即恢复 v13；材料只增不改实体。

- **v15（2026-11-08）· W4-M1 madoka 实现（append-only；拓扑结构不变）**
  - **变更日志**：落 `模块3/madoka_state.py`（启闭单一状态源 + 43 能力门）、`模块0/u0_madoka_gate.py`（U0 门控消费）、桥 `GET/POST /api/madoka/state`；Q1 U3/编排/prompt 代码落地；Q14 `_maybe_auto_continue` 接线；U7 public 仅出 patch。
  - **拓扑结论**：无新增 WP/波次/调度边；W4-M1 执行车道 = 主线程（模块3 单写）+ 2 叶（模块7 / prompt+patch）；cherry 30 项门控仍 open（TK-1 被 W2-C2 占）。
  - **三值增补**：WP1/2/3/5/7/9 静态代码面已落；WP6 仅后端面；R1–R9 未闭合/BLOCKED 见 `ledger/w4m1_impl_brief.md §九`。
  - **影响面**：WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点均不变；**无 public 改动**。
  - **回退点**：回退本 v15 即恢复 v14；代码回退 = 删新增文件 + 撤回三处消费点（见 brief §七）。

- **v16（2026-11-08）· W4-M1b WP7 剩余 30 项门控（append-only；拓扑结构不变）**
  - **变更日志**：落 bridge 面门控收敛点 `模块0/u0_madoka_capability_gate.py` + `u0_http_bridge` 接线（checkpoint/submit/blackbox/hsg/段写/压缩组合门）；kernel chatbox 投影原语 `madoka_compiler`（`--chatbox-apply`，不自动挂共享核）；renderer `config/agent.ts` + `AgentModal` 门控（empty-model-exemption）。
  - **拓扑结论**：无新增 WP/波次/调度边；W4-M1b 单线程（主线程内联，未拉叶）；cherry 写面仅动用 C 组列名文件（`config/agent.ts` / `AgentModal.tsx`）+ 同目录测试；其余 23 项门控点在未列名 cherry 文件 → 依赖 token。
  - **三值增补**：`已实现（静态）` 7 项（桥/渲染运行期）；`已实现未接` 2；`实现原语·接线依赖 token` 10；`依赖 token` 11–12；`依赖 public` / `依赖核源码` = 0；**C5 仍未闭合**。
  - **影响面**：WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点均不变；**无 public 改动**。
   - **回退点**：回退本 v16 即恢复 v15；代码回退 = 删 `u0_madoka_capability_gate.py` + 撤回 `u0_http_bridge`/`madoka_compiler`/`config/agent.ts`/`AgentModal.tsx` 的 W4-M1b 区段（见 brief §二）。

- **v17（2026-11-08）· W4-M1c C5 剩余 23 项门控（append-only；拓扑结构不变）**
   - **变更日志**：主进程门控读取面 `madokaActivity.ts`；启闭同步（`useMadokaMode` → IPC `eureka:set-madoka-enabled` → `EurekaModeControlService` → `POST /api/madoka/state`）；路由门控（`SessionMessageService`）+ invoke 门控（`EurekaAgentService`）+ spawn 门控（`EurekaInstanceLauncher`）+ SI chatbox 投影（`OpenCodeKernelManager`）；cherry 写面 N 组逐文件扩张。
   - **拓扑结论**：无新增 WP/波次/调度边；W4-M1c 单线程（主线程内联，未拉叶）；共享/baseline 核配置不剥离（§4.15 跨实例安全），其 eureka 面不可达由路由层保证。
   - **三值增补**：23 项 = 门控已落 4 + SI 投影 9 + 结构 1 + 传递 5 + 豁免 4；**C5 仍未闭合**（live 逐项遍历 + 共享核实例隔离前置）。
   - **影响面**：WP 数（10）、波次（2+2+5+1）、独立集、冲突边、判据数值、回退点均不变；**无 public 改动**。
   - **回退点**：回退本 v17 即恢复 v16；代码回退 = 删 `madokaActivity.ts` + 撤回各文件 N 组区段（见 `w4m1c_c5_brief.md §二`）。

