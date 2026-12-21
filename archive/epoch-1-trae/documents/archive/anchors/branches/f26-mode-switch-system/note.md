# f26 · 模式与启闭体系 —— 跨断面接力（note.md）

> **锚位**：f26 的**长程分析中间锚点**（rules-5 §一 锚点⑤）。**跨断面状态接力**，与 `.trae/documents/` 的逐变更留痕分工（后者待执行期产生）。
> **定位**：新上下文接手本支线时，读本文件即可判定「做到哪、为什么、未闭合、从哪接」。
> **生命周期**：随 WP 推进滚动更新；**Task 闭合 / GN-004 审查 / 回退后立即更新**。
> **T5 4 条阻断已裁（2026-10-20）**：C1/C2/C3/C9=A；阻断 4→0、待裁 28→24、未闭 44→42；G10 解除，G3/G4/G5/G6 仍阻塞。
> **T5 B0 输入（2026-10-20）**：T5 B0 语义层已交付统一设计基线 `test_reports/t5/b0/package.md`（四份 B0 + `consistency.md`；9 一致性问题 / 28 待裁）。**设计面可消费；落码待 C-f24-5 十三组前置与阻断项裁决**；本支线四锚状态未因此改变。
> **修订记录 v1（2026-10-15）**：初版（规划期）。
> **修订记录 v2（2026-10-15）**：GN-004 T1 警示放行（无 HARD）后就地修正 F2/F5a/F5b + [V] 拉起责任（流程）——仅改本支线目录、未触 core（见 §九）。
> **修订记录 v5（2026-10-16）**：v5 语义重构（madoka 抽象对齐）——重定义 madoka 抽象层 + 构成清单 + 开关架构，层级模型替换「正交」，启闭=madoka 层开关；仅改本支线目录、未触 core（见 §十）。
> **修订记录 v6（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F1** madoka 定义补「的」（§二/§十）；**F-D** §三 回填 **T1（v5）= 警示放行（2026-10-16）**。
> **修订记录 v7（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（brief §八 / 回退 §十；审查记录内既有指向 topology 的裸节号一并归一）；**本节号同步含他锚引用**（同批改 spec/tasks/checklist 三锚）。
> **修订记录 v8（2026-11-01）· 指挥模式档位增补（人类裁决）**：档位轴两档→三档（贤者/指挥/疯狂）。① §〇 做到哪了 / §二 决策 / §四 未闭合 / §六 三段交接 / §七 七字段 同步；② 新增 §十一「指挥模式档位增补记录」；③ WP 数 9→10（新增 WP9）、波次 2+2+5+1、判据新增 f26-C9、契约路径 = 指挥档 s0601 MINOR + [V] V3。**变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。
> **修订记录 v9（2026-11-01）· W0-CONTRACT P1 落锚（GN-004 T1 准入前置）**：① **P1-6** §一 U10 **事实更正**——原「上游 C5 仍两档」为**假**（`s5 spec:75` / `s5 checklist:22` 已三档）；残留两档措辞仅 `s5 spec:26`（表现形态轴）与 `s5 topology:33/108`（滞后，待上游 owner）；② §一 上游行「S5 波次 W2」→「**执行车道 = W1-MODE（上游 v9）；W2 仅收口坐签**」；③ §二 决策/复核行同步车道归属；④ §五 WP4 动作「新建 `EurekaToggle`」→「**扩展**（f30 载波）+ 新建通用过渡 hook」、源材料 `EurekaQuickStartButton` → `MadokaSwitch`/`EurekaToggle`。**原文保真**：原 U10 全文 =「上游 S5 四锚仍表述「贤者/疯狂」（spec §一/§三 C5、topology §一 f26 行/§三 验收、checklist 前置裁决批）」——该断言对 C5 与 checklist 为假，已更正。
> **修订记录 v10（2026-11-01）· P1 复核补丁（GN-004 T1 第三轮 SOFT-5/SOFT-6/SOFT-1）**：① **SOFT-5** §一 上游行闭合判据改「S5-C5 = 三档 × 启闭六组合」并回指 §四 U10（原仍引两档）；② **SOFT-6** U10 对 `s5 spec:26` 的定性更正——其「行为档位（贤者/疯狂）」同为滞后，不豁免，并入待上游 owner 清单；③ **SOFT-1** §一 源材料加「2026-10-15 读源 vs 现状」注（`EurekaQuickStartButton` 垫片 / 挂点 = Sidebar:74·TabContainer:240）。**判据/状态未变。**

---

## 〇、note 元原则（语义标注强制）

| 字段 | 内容 |
|---|---|
| **做到哪了** | **规划期**：f26 四锚 + note 五档已产出；**v6/v8 指挥模式档位增补已落（2026-11-01）**。执行期 **WP0~WP9 全部「未开始」**。 |
| **为什么** | 见 §二 诊断草稿（关键决策及理由）。 |
| **未闭合项** | 见 §四（显式列出，不沉默）。 |
| **接续入口** | 下一断面 = **WP0（契约冻结核查 + [V] V3 门）**；其后 B1 并行 WP4。入口命令见 §五。 |

---

## 一、阅读记录（原始材料摘要 · 不做判断）

- **上游**：`.trae/specs/s5-finalization/`（四锚，9 支）。f26 = 支线「模式与启闭体系」，覆盖备忘点 1、3；**执行车道 = 上游 v9 `W1-MODE`（M 车道）；上游 `W2` 仅收口坐签**（依赖 f23）；装置 **s0601**；门 **[V] V3**；回退=透传档现状；写面含 `modules/模块7`、`modules/模块3` madoka、`public/interface_stub/U7*`、`public/config_template/governance_mode_preset`、cherry 渲染；闭合判据（**S5-C5 = 档位（贤者/指挥/疯狂）× 启闭六组合不改代码可切；狂奔下 GN-004 在岗**——上游 C5 已三档，见 §四 U10 残留清单）
- **教训**（`03_S5规划优质实践记录.md`）：§六（支线 spec 必须落地深化→工作包/闭包/逐次委派级）；§七（先判 spec 层级；整体方案必须作为一条支线，内部再拆并行/嵌套）。
- **方法论**（`02_S5_Spec方法论建设总纲.md`）：§4.6 拆点四步（从交付物反推）；§4.7 拓扑自检 A–E；§4.8 树级自检 F。
- **认知对齐**（`03_S5规划优质实践记录.md §九`，2026-10-16）：**madoka 抽象 = 「eureka 模式层」= eureka 相对 chatbox 差异总和**；`madoka_compiler`/`madoka_orchestrator` = 治理子部分；启闭 = madoka 层开关；档位 = 治理子部分（内层）。工程曾把 madoka 窄化为"只管权限/治理的模块"，造出"启闭无法一处（madoka 管不了）"的**假象**——实为**语义未对齐**（应把大抽象归位，非重造）。
- **备忘点 1**（疯狂/贤者）：切除 cherry 下方旧"模式"；做成拨动开关；疯狂=无提呈、直冲目标闭合；贤者=常规人机协同；机制上把能力抽象到 madoka，一个开关剥夺/恢复；**常规（贤者）现无自压缩保护**，对齐 opencode；**疯狂允许自压缩**（显式工具）+ 压缩点纪律（关键节点/批准冻结后/批收口后有意识压缩）；贤者不暴露该工具。
- **备忘点 3**（eureka/chat 启闭）：现为顶部小火箭按钮，改为拨动；不拨到 eureka 侧=原生 cherry chatbox（直连基座，无任何 agent 功能，eureka 独有按钮同步消失）；拨到 eureka 侧=blackbox 启动演出 + eureka 满血；拨回=回 chatbox（**上下文保持**，仅剥夺 agent 能力）。
- **指挥模式（2026-11-01 人类裁决）**：在贤者与疯狂之间插入第三档——专注委派 subagent 逐项攻坚；持续维护串并行拓扑，关键节点（波次结束/人类新意图/裁决/遇到新局面/变更等显著变化）主动以当下视角复核并优化拓扑（进度最大化）；与疯狂不同：**允许交互与 question**，但总体自主执行；**设计意图分叉必须请示**，除此之外尽量减少交互；汇报=关键节点总体汇报；大任务框架下调优**中层语义层**与**拓扑波次**；提呈裁决（尤其波次之间）主动撰写说明文档；**决策点集中化**以保护人类认知带宽。**自压缩暴露（与疯狂一致）**；契约路径 = 新增「指挥档」走 s0601 MINOR + [V] V3。
- **源材料**：`public/interface_stub/U7_mode_configurator.pyi`（v1.0.0：`RulesetPreset{mode_name,ec7_enabled,permission_default,auto_continue,review_court_active,description}` / `U3Strategy{decision_rules,default_reply,ec7_enabled}` / `load_preset` / `compile_to_u3_strategy`）；`public/config_template/governance_mode_preset.schema.json`（两档：常规档/狂奔档；`defaults.active_mode=常规档`；**指挥档待 s0601 增补**）；`modules/模块7_档位配置器/`（**空，仅 .gitkeep**）；`modules/模块3_控制面闸门/{madoka_compiler.py,madoka_orchestrator.py,u3_control_plane_gate.py}`；cherry `pages/home/Inputbar/tools/permissionModeTool.tsx`（四权限模式 QuickPanel）、`SoulModeSetting.tsx`/`AgentModal.tsx`（`soul_enabled` 开关联动 `bypassPermissions`）、`EurekaQuickStartButton.tsx`（**2026-10-15 时为**小火箭按钮；**现为 re-export 垫片**）、`AgentNavbar.tsx`（**2026-10-15 时为**顶栏挂点；**现无 MadokaSwitch 挂载 → `Sidebar.tsx:74`/`TabContainer.tsx:240`**）；opencode 核 v2 spec（`POST /api/session/:id/compact` 路由存在，显式手动压缩标 deferred）。

---

## 二、诊断草稿（分析判断 · 允许修改）

### 2.1 关键决策及理由

1. **f26 = 一个整体方案，不拆多支线**：档位 + 启闭 + 自压缩共用「拨动开关机制 + U7 档位语义」，须融汇贯通（I7）。拆开=局部最优/语义打架（教训三）。→ 内部拆 9 工作包 + 必要时递归。
2. **9 工作包，粒度=最小可独立闭合交付单元**：从交付物反推（§4.6），非按工作流。WP0（契约核验）+ WP1（U7 核心）+ WP2（注入运行时）+ WP3（自压缩门控+纪律）+ WP4（拨动机制）+ WP5（档位前端）+ WP6（启闭前端）+ WP7（能力面门控）+ WP8（收口）。
3. **WP2/WP3 串行于 WP1（真依赖）**：二者消费 WP1 的 `load_preset`/`self_compaction_gate`；并行会导致档位语义重复实现（双源漂移）。
4. **WP5/WP6 串行于 WP4（I7）**：拨动机制单一——两处拨动复用同一组件/控制器，强制先立机制。
5. **不设中层（扁平成立）**：工作包簇结构弱、接口窄；建层=空壳层。WP 内如需再拆，由 WP 执行时自设子锚（递归同构）。
6. **档位语义映射**：贤者=常规档（ask/EC-7 开/不续跑/审查庭在岗/**不暴露自压缩**）；疯狂=狂奔档（allow/EC-7 关/续跑/审查庭在岗/`self_compaction_gate=true` **暴露自压缩**）。
7. **设计不触核**：compact 只经 U0 边界消费（I8）；f26 不触核，触核即重评。
8. **契约先行冻结**：U7 `.pyi`/schema 存在但需 [V] V3 核查+冻结；如需变更走 s0601（I2）。
9. **madoka 抽象层（v5 语义对齐，2026-10-16）**：采纳人类澄清——**madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**；现有 `madoka_compiler`/`madoka_orchestrator` = madoka 的**治理子部分**（仅一部分）。**层级模型（替换原「正交」）**：外层 = madoka（启闭开关：eureka/chat）；内层 = 档位（贤者/指挥/疯狂，仅 eureka 态下有意义，= madoka 治理子部分）。**「启闭」= madoka 层开关**；「一键」语义 = madoka 层开/关；工程落点 = 渲染层 / cherry 主进程 / 核配置 / U0 桥（**四门控层 + 单一状态源**）。**构成清单（五组）与开关架构见 spec §〇.1~§〇.3**；WP6 = madoka 层拨动，WP7 = madoka 构成显隐门控。**差距 = 归属整理（命名/分层），非重造**。
10. **指挥模式档位增补（2026-11-01 人类裁决）**：新增第三档「指挥档」= `{permission_default:allow, ec7_enabled:true, auto_continue:true, review_court_active:true}` + 自压缩暴露 + 行为纪律段（WP9）。**契约路径 = s0601 MINOR**（`modes` + `defaults.active_mode` 枚举）→ WP0 + [V] V3。**行为纪律与权限策略分层**：前者靠提示词段（WP9），后者靠 U7 preset 字段；不可混谈。**三档语义**：贤者（全程问我）/ 指挥（自主执行 + 设计分叉请示）/ 疯狂（无提呈直冲闭合）。

### 2.2 独立集/调度要点（可复算）

- 独立集：B1{WP0,WP4} / B2{WP1,WP6} / B3{WP2,WP3,WP5,WP7,WP9} / B4{WP8}（10=2+2+5+1）。
- B3 宽 5：开发可并行；活测因单一重栈串行（§4.16）；WP3↔WP9 段栈区段隔离（单文件时串行）。
- `i18n` 占位避让、`AgentNavbar` 由 WP6→WP7 串行边消解。

### 2.3 漂移自检

- 当前路径与上游 S5 topology 一致（**执行车道 = W1-MODE（`§15.2`/`§15.4`）；W2 仅收口坐签**/依赖 f23/回退透传档/装置 s0601/[V] V3/写面一致）。**未检出漂移。**

---

## 三、审查记录（只追加不修改）

### 审查记录（T1）
- **GN-004 T1（本支线，2026-10-15）= 警示放行（无 HARD）**：F2/F5a/F5b + [V] 拉起责任（流程）SOFT → 已按 §九 v2 修正记录就地处理。对照物 = 本支线四锚 + note。
- **GN-004 T1（v5 复审，2026-10-16）= 警示放行（无 HARD）**：v5 语义重构（madoka 抽象对齐）后就地复审；对照物 = 本支线五档（v5）。
- GN-004 T2/T3：[待填充]。

---

## 四、未闭合项（显式列出 · 不沉默）

> **历史快照（规划期）**：U1–U10 为规划期口径；V3 已签发、U7 已执行等现状见 §二十。不得据本节判“当前未闭合”。

| # | 未闭合项 | 性质 | 影响/接续 |
|---|---|---|---|
| U1 | U7 契约字段（`permission_default`/`auto_continue`/`review_court_active`）在现行 U3/U6 是否有对位实现 | **S3 缺口风险**（推断） | WP0 刺探确认；确认缺口即 L3 上报（不在 S5 补，六稿 §7.6） |
| U2 | 执行者提示词段栈权威落点（`modules/模块0` 段库 / cherry `EurekaAgentService` / 核 agent prompt） | 待刺探 | WP3 落点 |
| U3 | f28 compact 能力就绪时序 | 跨支线接口 | WP3 接口依赖；未就绪则 f26 用 stub 验证门控 |
| U4 | madoka 构成清单（= eureka 相对 chatbox 差异全清单）的完整枚举 | 待枚举 | WP7 穷尽枚举（spec §〇.2 为代表项，执行期补全 file:line）|
| U5 | 与 f25/f27/f29 在 cherry 渲染层的文件级避让细节 | 跨支线 | 执行时按文件所有权图占位避让 |
| U6 | `[V] V3` 未裁决（规划期） | 门未过 | 执行期 WP0 后拉起 |
| U7 | **指挥档 s0601 契约扩展未执行**（`modes` 增「指挥档」+ `defaults.active_mode` 枚举） | 契约变更（已裁路径） | WP0 执行 s0601 MINOR → [V] V3；未执行前 `public/` 指纹必须不变 |
| U8 | 指挥模式行为纪律段落点（段栈区段 vs 单文件） | 待刺探 | WP9 落点；单文件时 WP9 串行于 WP3 |
| U9 | f25 规划体系是否就绪（WP9 波次/中层语义层接口） | 跨支线接口 | 未就绪则 WP9 降级为纯提示词段（拓扑纪律以 `rules-7 §十一` 为准） |
| U10 | **上游「两档」表述残留（已核，范围收窄）**：**上游 C5 与 checklist 均已是三档**（`s5-finalization/spec.md:75`、`checklist.md:22`）；**事实矛盾已解除**。仍为两档措辞者仅：① `s5-finalization/spec.md:26` §一「**行为档位（贤者/疯狂）** × 表现形态（行动/工作台）」——**其「行为档位」部分同为两档滞后**（原判「非档位轴、不构成矛盾」不准确，2026-11-01 更正），并入本清单待上游 owner 同步；② `s5-finalization/topology.md:33`（「疯狂·贤者拨动」）与 `:108`（判据「切换疯狂/贤者×启闭」）——**档位表述滞后**，属 S5 四锚冻结面，待主线程/上游 owner 同步（本支线不改） | 跨层锚点一致性 | 本批**未改上游四锚**；P1-6 已更正本条原「上游 C5 仍两档」的错误断言（原文保真见修订记录 v9） |

> **规则**：未闭合项不降级为"默认完成"；同一项连续 2 检查点仍"当前不可判定"→ 触发 L3（rules-5 §2.4）。

---

## 五、接续入口（可操作起点）

- **下一断面 = WP0（契约冻结核查 + [V] V3 门）**，可与 WP4 并行（B1）。
- 入口清单（读即可开工）：
  1. 本目录 `spec.md`（不变量/判据/接口/红线）→ 确认 I1/I2/I5/**I12/I13** 约束。
  2. 本目录 `topology.md §三`（WP0/WP4 行）+ `§八`（WP0/WP4 brief）。
  3. 源材料：`public/interface_stub/U7_mode_configurator.pyi`、`public/config_template/governance_mode_preset.schema.json`、`modules/模块3_控制面闸门/`、cherry `pages/home/Inputbar/tools/permissionModeTool.tsx`/`AgentModal.tsx`/**`MadokaSwitch.tsx`/`EurekaToggle.tsx`**（`EurekaQuickStartButton.tsx` = 退役垫片）。
  4. 上下游：`.trae/specs/s5-finalization/`（f26 一致性）。
- **WP0 动作**：读 U7 契约 → 产出字段对位表（含 `self_compaction_gate` 缺口 + **指挥档扩展**）→ 判定"可用/需 s0601"（**指挥档 = 需 s0601 MINOR**）→ 拉起 [V] V3（GN-004 审查 + 人类裁决）。
- **WP4 动作**：**扩展**既有 `components/Eureka/EurekaToggle.tsx`（f30 B6 D5b 载波，现仅两态）+ **新建** `hooks/useToggleTransition.ts`（通用过渡控制器，**支持两态与三态两种形态**）→ renderer-browser 单测 → 静态断言无第二套拨动。

---

## 六、三段交接结构

- **(1) 工程过程**：S5 总规划 v4（9 支）→ f26 立项 → 读上游四锚 + 教训 §六/§七 + 方法论 §4.6/§4.7/§4.8 → 刺探源材料（备忘点 1/3、U7 契约、模块3、cherry 渲染）→ 产出四锚 + note → **v5 语义重构（madoka 抽象对齐，2026-10-16）**：重定义 madoka 抽象层 + 构成清单 + 开关架构，层级模型替换「正交」，启闭=madoka 层开关（同步五档；见 §十）→ **v6/v8 指挥模式档位增补（2026-11-01，人类裁决）**：新增第三档「指挥档」+ WP9 + f26-C9 + s0601 契约路径（见 §十一）。
- **(2) 交接状态**：**未闭合**。三值标记：`未闭合`。WP0~WP9 全部 `未开始`。下一断面 = WP0 + WP4（B1）。
- **(3) 最终结果**：规划期产出四锚 + note（本目录 5 文件）；**v6/v8 指挥模式档位增补已落（2026-11-01）**；实现产物为零；验证结论待执行期填充。

---

## 七、七字段交接（rules-5 · current-note 对齐）

| 字段 | 内容 |
|---|---|
| ① 定位 | S5 支线 f26「模式与启闭体系」= 一个整体方案：**madoka 层开关（启闭）+ 层内档位（贤者/指挥/疯狂）+ 自压缩 + 指挥行为纪律**（madoka = eureka 相对 chatbox 差异总和，spec §〇.1）|
| ② 上级 | S5 总规划（`.trae/specs/s5-finalization/`）；覆盖备忘点 1、3 |
| ③ 依赖 | f23（W0 基座）；装置 s0601；门 [V] V3；`modules/模块3` 令牌（f26→f28；f29 无 madoka 写面不占）|
| ④ 阶段 | 规划期闭合（四锚+note 落盘）；执行期未开始 |
| ⑤ 闭合判据 | S5-C5 = f26-C2/f26-C3（本支线细化 f26-C1~C9）|
| ⑥ 未闭合 | U1~U10（见 §四）|
| ⑦ 回退 | 透传档现状（U7 未启用）；逐 WP 回退见 topology §十 |

---

## 八、终态处理

- （暂无。执行期闭合后：四项终态标注 + 吸收/删除登记。）

---

## 九、v2 修正记录（2026-10-15 · 触发：GN-004 T1 警示放行，无 HARD）

> 就地修正（**仅改本支线目录**，未触 core）；逐条对照 GN-004 SOFT 项，保留已达标内容。

| # | SOFT 项 | 处置 | 落点 |
|---|---|---|---|
| **F2** | topology §三 WP5 依赖列"WP2（接线 U7→U3）"与 §4.1（实现级仅 WP4→WP5）/§4.4（WP2↔WP5 并行）矛盾 | **保留并行**（口径：WP5 仅消费 WP2 **预定义接口**"应用档位"入口，属**接口级**）；§三 依赖列改注"（接口级，非实现级）" | topology §三 WP5、§4.4、§十四 |
| **F5a** | f26 第二轴=启闭 vs U7 第二轴=行动/工作台；schema 仅定 `modes` → 差异未显式登记 | **显式登记**：启闭=cherry 运行态、**非 U7 preset**；归属 **S5 层/f30**（**※ 本条归属已被 §十 v5 记录取代：启闭=madoka 层开关**） | spec §四（轴差异登记）、§十、topology §三/§八 WP0 |
| **F5b** | `self_compaction_gate` **不在** `.pyi`，而 f26-C1 要求"与 `.pyi` 签名一致"→ 判据无可依据 | WP0 字段对位表纳入该缺口；预期走 **s0601 MINOR 补口 → [V] V3 冻结**；同步修正 f26-C1 表述 | spec §三 f26-C1、topology §三/§八 WP0/WP1、checklist §二 WP0/WP1 |
| **流程** | WP0 含 [V] V3 但未声明"[V] 由主线程拉起、subagent 不自拉" | 补声明 | spec §二.1、topology §八 WP0、tasks §二 |
| **文字** | spec §八"括动开关"、§六"支出级 W2" | 改"**拨动开关**"、"**支线级 W2**" | spec §六/§八 |

**F2 伪并行判定**：WP5 消费 WP2 的**预定义接口**（"应用档位"入口）而非其实装，属真接口级依赖 → **非伪并行**，保留 WP2↔WP5 并行边成立；实现级依赖唯一走 WP4→WP5。

**未闭合项更新**：无新增；U1~U6 维持（`self_compaction_gate` 补口路径并入 U1 范畴，WP0 确认）。

---

## 十、v5 语义重构记录（2026-10-16 · 触发：人类澄清「madoka 抽象层对齐」）

> 就地重构（**仅改本支线目录**，未触 core）；采纳 `03_S5规划优质实践记录.md §九` 的人类澄清，作**语义对齐**——不改 WP 划分 / 判据数值 / 独立集。

**madoka 抽象层（核心框架）**：**madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**；现有 `madoka_compiler`/`madoka_orchestrator`（权限规则 + 治理派发）= madoka 的**治理子部分**（仅一部分）。

| # | 改动 | 落点 |
|---|---|---|
| **A madoka 抽象定义** | 新增 madoka 抽象层定义（治理子部分澄清 + "启闭无法一处"假象纠正 + 差距=归属整理非重造） | spec §〇.1；topology §〇；note §二 决策9 / §一 认知对齐 |
| **B 层级模型（替换「正交」）** | 外层=madoka（eureka 态 vs chatbox 态）、内层=档位（贤者/疯狂，仅 eureka 态下有意义，=治理子部分）；替换原「正交 / 两线正交」表述 | spec §〇.1、§一、§二 I3/I6/I7、§效力来源④；tasks §3.1（四组合层级化） |
| **C 启闭 = madoka 层开关** | 开=madoka 层生效（满血 eureka）；关=madoka 不发生（纯 chatbox）；「一键」语义= madoka 层开/关 | spec §〇.1、§一、§四 F5a、§十 风险；topology §八 WP6；tasks §3.2 |
| **D madoka 构成清单（五组）** | ①UI（渲染层）②能力/通路 ③提示词 ④上下文/会话行为 ⑤其它；**完整性=清单↔门控点双向覆盖**；执行期补全 file:line | spec §〇.2（清单）、§五 产出7；topology §三/§八 WP7；checklist §二 WP7 |
| **E 开关架构** | 单一状态源（madoka 层开/关）+ 各子部分受控；门控层分布=渲染层 / cherry 主进程 / 核配置 / U0 桥（= madoka 抽象工程落点） | spec §〇.3；topology §八 WP6/WP7；tasks §二 WP6/WP7 |

**命名同步**：WP6 → 「启闭（madoka 层）拨动」；WP7 → 「madoka 构成清单化与显隐门控」（= eureka 独有能力面清单的等价重命名）。

**取代关系**：本条 v5 记录**取代** §九 F5a 中「启闭=cherry 运行态、归属 S5 层/f30」的归属判定——启闭 = **madoka 层开关**（归 madoka 抽象，门控层分布见 spec §〇.3；§九 原文保留为历史记录）。

**保留项（未改）**：触核 [V] V2/V3 门（本支线 V3；红线"不触核"）、madoka 串行令牌 `f26→f28`、W2 波次、回退点（透传档现状）、WP 数（9）/判据数值/独立集（2+2+4+1）。

**未闭合项更新**：无新增；U1~U6 维持（U4 改述为「madoka 构成清单完整枚举」）。

---

## 十一、指挥模式档位增补记录（2026-11-01 · 触发：人类裁决「贤者与疯狂之间插入指挥模式」）

> 就地增补（**仅改本支线五档**，未触 core、未改 `public/`）；采纳人类 2026-11-01 裁决。变更文档 = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。

**三档语义（档位轴两档 → 三档）**：

| 档位 | `ec7_enabled` | `permission_default` | `auto_continue` | `review_court_active` | 自压缩 | 行为纪律 |
|---|---|---|---|---|---|---|
| 贤者（常规档） | true | ask | false | true | 否 | 常规人机协同 |
| **指挥（指挥档）** | **true** | **allow** | **true** | **true** | **是** | 委派逐项攻坚 + 拓扑/波次主动优化 + 设计分叉请示 + 关键节点汇报 + 决策集中 |
| 疯狂（狂奔档） | false | allow | true | true | 是 | 无提呈直冲闭合 |

**指挥模式行为纪律（I13 / WP9）六项**：① 委派 subagent 逐项攻坚；② 关键节点（波次结束/人类新意图/裁决/遇到新局面/变更等显著变化）主动复核并优化串并行拓扑（进度最大化，复用 `rules-7 §十一` 五要点）；③ 大任务下调优中层语义层与拓扑波次；④ 设计意图分叉必须请示人类，除此之外尽量减少交互；⑤ 汇报 = 关键节点总体汇报；⑥ 决策点集中化（保护人类认知带宽）——**集中 ≠ 沉默跳过**，未裁决项显式登记。

| # | 改动 | 落点 |
|---|---|---|
| **A 档位轴三档** | 贤者/指挥/疯狂；三档顺序 = 贤者\|指挥\|疯狂 | spec §〇.1、§一、§二 I7；topology §〇/§三 WP5；tasks §一 |
| **B 指挥档 preset** | `{permission_default:allow, ec7_enabled:true, auto_continue:true, review_court_active:true}` + 自压缩暴露 | spec §二 I5/I12；topology §三 WP1；tasks §二 WP1 |
| **C 契约路径** | 新增指挥档 → s0601 MINOR（`modes` + `defaults.active_mode` 枚举）→ WP0 + [V] V3 | spec §二.1 V3、§四 输入2；topology §三/§八 WP0；tasks §二 WP0 |
| **D 行为纪律 WP9** | 委派逐项攻坚 / 关键节点拓扑复核 / 中层语义层与波次 / 设计分叉请示 / 关键节点汇报 / 决策集中 | spec §二 I13、§三 f26-C9、§六 WP9；topology §三/§八 WP9；tasks §二/§三 WP9 |
| **E 结构变化** | WP 数 9→10；波次 2+2+5+1；B3 宽 4→5；`WP1→WP9` 严格依赖；`WP3↔WP9` 段栈区段隔离 | topology §一/§四/§五/§七；tasks §一/§五 |

**取代关系**：本条 v6/v8 记录**扩写** §十 v5 的「内层档位（贤者/疯狂）」为三档；v5 其余内容（madoka 定义/构成清单/开关架构）不变。

**保留项（未改）**：madoka 抽象定义、触核红线、`f26→f28` 令牌、W2 波次、回退点（透传档现状）、f26-C1~C8 数值（仅新增 C9）。

**未闭合项更新**：新增 U7（指挥档 s0601 未执行）、U8（段栈落点）、U9（f25 就绪态）、U10（上游 S5 四锚对齐）；U1~U6 维持。

---

## 十二、W1-MODE 执行批（2026-11-01 · M 车道）

> 触发：S5 topology §15.2 W1 双车道；V3 已签发（public 1.1.0）。本批**不启 dev / 不跑 live / 不碰共享核 4096 / 桥 8770**，只做通道 A。

**（1）做到哪了（逐 WP · 三值）**

| WP | 状态 | 证据 |
|---|---|---|
| WP0 | 已执行（V3 签发，Geass） | `test_reports/f26/wp0_contract/WRITE_REPORT.md`（38 项 31G+7R） |
| WP1 | 叶完成 / 组级未闭合 | `test_reports/f26/wp1_contract/`（23 passed + 12 subtests，红先证 9/9） |
| WP2 | 叶完成 / 组级未闭合 | `test_reports/f26/wp2_governance/`（20 passed/2 skipped，模块3 回归 353 passed） |
| WP3 | 部分（提示词段 + 暴露过滤 hook；未接真实链路） | `test_reports/f26/wp3_compaction/` |
| WP4 | 叶完成 / 组级未闭合 | `test_reports/f26/wp4_toggle/`（新增 25 passed + 两态回归 17 passed） |
| WP5 | 叶完成 / 应用接线未闭合 | `test_reports/f26/wp5_mode_ui/`（19 passed） |
| WP6 | 叶完成 / **挂点残余** | `test_reports/f26/wp6_toggle/`（14 passed） |
| WP7 | 清单化完成 / 门控未补齐 | `test_reports/f26/wp7_capability/`（11 passed；total 43 / covered 13 / open 30） |
| WP8 | 未开始 | — |
| WP9 | 段 + 断言完成 / 注入活测未做 | `test_reports/f26/wp9_command/` |

**（2）为什么 / 关键决策**

- WP2 未用 `register_decision_rule` 承载默认档位（ask 会按优先级压过声明 allow，破坏 Geass/Homura 写契约放行）→ 改用 `set_default_reply` + `set_ec7_enabled` 两个注入点，默认值 = S1 现状（allow/True），零行为变化。
- WP5 不在渲染层复制「显示名→契约键」映射（V3-10=A 单点落模块7），UI 只持显示名；模块3 应用入口**未接线**（无 cherry 主进程写面授权）。
- WP3 段栈落 `modules/模块0_核适配层/prompt_segments/`（f23 P-04 在 modules 侧原无落点；WP3/WP9 各一文件，区段所有权隔离）。
- `test_s3a_e2e_gates.test_no_s3b_module_implemented` 原断言「模块7 无 .py」已随 S5 授权就地改为「三文件在位」（仅改断言口径，未改产品代码）。
- **`test_reports/f26/wp2_governance/` 记录**：`auto_continue` 在 U3/核侧零消费方（S3 缺口，S5 不补）→ 当前不可判定。

**（3）未闭合项（三值）**

1. f26-C4：暴露过滤 hook 未进入核工具暴露真实链路（需 U0 桥接 + live）→ **未闭合**。
2. f26-C5：`Sidebar.tsx:74` / `TabContainer.tsx:240` 挂点未授权 → 组件/hook 先行，**C5 可能不可达** → **未闭合**。
3. f26-C2：UI 拨动 → U3 策略生效未打通（WP5 仅接口占位）→ **未闭合**。
4. f26-C3：`review_court_active` 运行时在岗可观测需活测 → **未闭合**。
5. f26-C7 / WP8：通道 B + 六组合矩阵未做 → **未开始**。
6. f26-C8：回退演练未做（契约指纹已核：`public/` 四文件与 post_sha256 逐字节一致）→ **部分**。
7. WP7 30 项 madoka 子部分无显隐门控（清单已显式登记 open，未静默算覆盖）。

**（4）接续入口**：先补 WP5↔WP2 应用通道（需 cherry 主进程/U0 写面授权）与挂点授权；再做 WP8 六组合（需 dev 单实例 + ≤5min/轮）；WP3 hook 接真实工具暴露。

**（5）本轮子代理 task_id（逐字）**

- WP1：`ses_e6958aa3effePAbV2xtT5BRwl2`
- WP3/WP9 段栈：`ses_e695842d0ffeR62zy5BPGz9OWh`
- WP4：`ses_e695873b4ffeffl8VUkIhJ4BAV`
- WP5：`ses_e68538004ffetdR2IaJAmTTnBw`
- WP6/WP7：`ses_e685357b8ffeBZamvY1gd7t1ti`
- WP2（主线程非 subagent）／w1 收口（主线程非 subagent）

**（6）写面自检**：`public/**` 四文件 sha256/bytes 与 `post_sha256.json` 全等；`madokaCore.ts` / `Sidebar.tsx` / `TabContainer.tsx` / `AgentNavbar.tsx` / alias 三文件 mtime 均早于本批（未触碰）。

---

## 十三、W1-MODE 第二批（2026-11-02 · 挂点 + 应用接线 + 通道 B）

> 人类 2026-11-02 设备层纠正：dev 非全局锁；本轮自起 offset 实例（23→CDP 幽灵换 25）→ 已按 PID 清理。共享核 4096 / 桥 8770 未动。

**（1）做到哪了**
- **WP6 挂点**：读源确认 `Sidebar.tsx:74` 与 `TabContainer.tsx:292` **均已由 f30 挂载** `MadokaSwitch`（本轮未改他人区段）；新增 `madokaMount.wp6.test.ts`（3 断言绿）。
- **WP5 收口**：`config/agent.ts` 增 `applyTierViaBridge`；`permissionModeTool` 读 `runtime.bridgeBaseURL` 注入桥应用。**无需 cherry 主进程/preload**。
- **桥端点**：`u0_http_bridge.py` 尾部 append 11 条（档位 2 + 能力 9），冻结 17 条不动；路由冻结测试更新 24→35。
- **通道 B（offset 25 / CDP 9358）**：
  - WP6：eureka idle →（leaving/searching/to-chatbox）→ chatbox idle →（engaging/arriving）→ eureka idle + 落位 /agents；器械自检 `[data-madoka-switch]` 命中 1。**绿**。
  - WP5：`[data-eureka-mode-tool]` 命中 1；三连点各发 `POST http://127.0.0.1:8770/api/governance/mode` → **404** → 档位保持 `sage`（失败回滚）。**接线+回滚绿；成功路径当前不可判定（共享桥旧码）**。
  - WP8 六组合：2/6 observed（chat/sage、eureka/sage），4/6 blocked（tier apply 404）。
- **f28**：WP3 菜单 3 项 + 桥接线（16 passed）；WP4 呈现锚 + i18n（6 passed）；live 菜单未取证（打开会话未加载消息 → 当前不可判定）。

**（2）未闭合**
- f26-C2 成功路径：需**共享桥重启协同窗口**（或 SI 私面）后复跑；C5 上下文保持 live 未单独取证（相位/落位已证）；WP8 4/6 blocked。
- f28-C4/C5 live 缺消息 fixture；C6 三处同源仍缺渲染层实际调用链（已接线但未端到端）。
- 桥路由测试更新（24→35）为 add-only 口径变更。

**（3）接续入口**：申请共享桥协同窗口（`cross-branch-coordination`）→ 重启 8770 载新码 → 复跑 WP5 成功路径 + WP8 六组合 + f28 菜单 404→200 验证；f28 需准备含消息的会话 fixture。

**（4）本轮 task_id**：f28 WP3 `ses_e63ce12edffeurGEbEclQUHe2n`；f28 WP4 `ses_e63cdff17ffeSbEki1LAt9gug8`；其余（WP5/WP6 接线、桥端点、通道 B、收口）= 主线程（非 subagent）。

**（5）设备事实**：offset 23 CDP 9356 `BIND_FAIL 10013`（幽灵不可绑）→ 换 offset 25；释放后 5198/9358/23358/23356 全 closed；共享面 owner 34132/12320 前后不变。

---

## 十四、WP3 混合手法落码 + SI 私面（2026-11-02 晚）

- 设计档 `20261102_模块0_f26WP3混合手法设计.md`（GN-004 `ses_e634dbfb2ffehMB3Unjq5tAvTb` = **警示放行，P0=0**；P1-1~P1-5 已处置）。
- 结论：**不改核**（无 compact 模型工具）；主手法 = 桥 summarize 准入（403/放行）；UI 可见面按档位隐藏；配置+reload 留作兜底（需授权写面）。
- 落码：`u7_mode_runtime.mode_name` 单源、模块7 `default_mode_name()`、`u0_capability_exposure.is_compaction_exposed`、桥 summarize 403、GET mode 回读、`MessageMenubar` 条件渲染。
- 验证：单测 78 passed（含 WP3 6 passed）；SI 私面 `si_verification.json`：默认/贤者 403、指挥 200+exposed=true、狂奔 ec7=false；`si_route_hit.json`：能力路由 502（已转发）非 404。
- 未闭合：C4 UI 可见面 live（无消息 fixture）；模型工具口径（P1-3）待人类裁定；SI 核 24096 未拉起（另案）。
- SI 已按 PID 精确清理（`si_cleanup.json`；共享面 34132/12320 不变）。

---

## 十五、共享桥新码 + WP5/WP8 活测（2026-11-02 晚）

- **桥受控重启**（协同通告 `20261102_模块0_共享桥8770受控重启协同通告.md`）：12320 → **39560**；healthz 200 + `kernelChannel=up`；mode GET/POST 200；**核 4096 owner 34132 不变**；23333（人类 Cherry 38440）不动。证据 `test_reports/f26/w1/bridge_restart.json`。
- **WP5 成功路径**：sage→command→madness→sage，UI `data-eureka-tier` 与桥回读（`常规档/指挥档/狂奔档`）逐档一致，无回滚。
- **WP8**：**6/6 observed**（eureka/chat × 三档）；chat 下 mode tool 卸载 = 档位惰性（预期）；器械自检正向 1 / 反事实 0。
- **C4 口径收口**（人类裁 A）：桥能力面 + UI 可见面；模型工具形态登记 **N/A**（核无 compact 工具）。
- 设备：dev-25 已按 PID 清理；5198/9358/23358 closed；free 6.98→8.77GB；新桥保留运行（39560）。

---

## 十六、C7 余项（2026-11-02 深夜 · offset 25 三轮）

- **档位失败回滚演练绿**：`Network.setBlockedURLs` 阻断 `/api/governance/mode` → 点击后档位保持 `sage`；解除后点击 → `command`（`wp5_mode_ui/rollback_drill.json`）。
- **WP3 UI 可见面**：逻辑层绿（`isCompactionMenuVisible`：sage=false / command,madness=true，单测 15 passed）；live 不可判定——UI 明示「Eureka Agent 未绑定模型」，无消息/menubar（`f28/wp3_chatbox/dom_diag.json`）。
- **启闭失败回滚**：engage 走 IPC，无法以 Network 阻断注入 → 不可判定（既有 `madokaCore` error 相位单测在案）。
- 设备：dev-25 三轮已清理（launcher 18924/electron 39880）；共享 4096=34132 / 桥 39560 / 23333=38440 不变；free 9.68→10.73GB。

---

## 十七、模型绑定 + 四轮 live（2026-11-03）

- **DB 绑定（人类授权）**：`test_reports/instances/dev-25/userData/Data/agents.db`；备份 `test_reports/f26/w1/db_backup_20261103_020358.db`（sha256 `735DF8C8…7AAD25`，1814528B）；eureka.model `''` → `Cherry-deepseek:deepseek-flash`（同轮仅该行）。
- **live**：模型未绑定提示消失（`model_hint_absent=true`）；但本轮会话列表 0 / mode tool 0（上轮同类实例为 15）→ f26 WP3 UI 可见面 live **当前不可判定**（加载前置，非产品断言）。
- **设备偏差（如实登记）**：清理时发现 **核 4096 owner 34132 → 40016**（lease guardPid 8348 / kernelPid 40016）；本车道**未发核重启指令**，疑为 guardian 重锚；核 `/api/health`=200、桥 39560 `kernelChannel=up`。已上报。
- dev-25 四轮已清理；free 8.28→9.68GB（`dev25_r4_cleanup.json`）。

---

## 十八、深链验证与列表根因（2026-11-03）

- **无会话深链路由**：`Router.tsx:55-72` 仅有 `/agents`，无 `/agents/:id`；实测 `#/agents/ses_…` → `bodyTextLen=9`（空白），`sessions/caps/modeTool=0`（`f28/wp3_chatbox/deep_link_probe.json`）。
- **`/#/agents` 同为 0**（agentRow 0 / sessions 0）→ 根因候选 = **无 active agent 自动选中 → AgentPage 侧栏/消息区不挂载**；旧实例偶然出现 15 项即当时已选中。
- 交付 f27/集成叶片段（不改码）：① 增加 `/agents/:sessionId` 或 `?session=` 深链并选中会话；② AgentPage 在 agents 非空时自动选中首个 eureka agent；③ 会话列表挂载后 `modeTool` 随 inputbar 出现。
- 设备：dev-25 六轮已清理；核 4096 owner=**36228**（本轮稳定）/ 桥 39560 / 23333=38440；free 7.76→9.39GB。

---

## 十九、激活方案结论（2026-11-03）

- **A（localStorage）不可用**：persist 根键无 `activeAgentId`（`assistants/llm/settings/...`；`f26/w1/activation_probe2.json`）。
- **B（DB 行）**：eureka 行存在、`deleted_at=null`、`sort_order=-1`；`mcps/allowed_tools=null`。
- **C（点击激活）** 暴露真因：主进程日志 **`AgentApiClient: Failed to list agents. Error: Not a valid Agents array.`** → agents 列表校验失败，非「未选中」。
- 结论：**前置是 agents 列表 API/校验红**（疑与行字段 `mcps/allowed_tools=null` 或核 `/agent` 返回形状有关），f26 WP3 live / f28 C4-C5 仍**当前不可判定**。
- 交办：f27/集成叶或 f31（agent 行/API）修列表校验；修复后一次性复跑。
- 设备：dev-25 七轮已清理；核 4096=36228 / 桥 39560 / 23333=38440；free 8.09→9.61GB。

---

## 二十、收口截面（2026-11-03 · append-only · 现行状态）

> 唯一判据面 = `test_reports/f26/closeout_package.md`；本节只做状态接力，不覆写 §十二~§十九 历史。

### 20.1 做到哪了（三值）

| 层 | 现行三值 |
|---|---|
| 判据 | **已闭合 = C1 / C6**；**C4 = 条件闭合（口径 A 待 Q12 追认）**；**未闭合（部分/拆条）= C2 / C5 / C8 / C9**；**未闭合 = C3 / C7** |
| 工作包 | **已闭合 = WP0 / WP1 / WP3 / WP5 / WP6**；**WP4 = 叶交付已产出 / 组级未闭合**；**未闭合 = WP2 / WP7 / WP8 / WP9** |
| 检查点 | **CP0 = 已闭合**；**CP1 = 已闭合（附 Q9：两条 V3 治理快照 awaiting_human 待人类裁决关闭）**；**CP2 = 未闭合（就位；WP4 组级未闭合）**；**CP3~CP6 = 未闭合** |

**关键口径**：
- **C2**：切换/幂等已成立；**chat 态“档位不生效”子句当前不可判定**——`wp8_matrix` 中 chat/* 桥仍持 `mode=指挥档/狂奔档、active=true`，且 `u3_control_plane_gate.py:313` 默认裁决为模块级全局 `_DEFAULT_REPLY`。不得写“chat 态惰性（预期）”（Q13）。
- **C3**：`review_court_active=true` 是**恒真回显**（`u7_mode_runtime.py:160-162` 未应用即 True），**不构成在岗证据**；无 GN-004 派发/事件/日志。
- **C5**：UI 相位**集合**（`f26_live.py` 用 `sorted(set(...))`，不证明时间顺序）+ `#/` / `#/agents` + 往返 `sessions=1/msgs=2`（**会话/消息仍在，未证明序列连续**）；**“关=原生 chatbox（eureka 独有能力面不可达）”未成立**——承载 WP7，30/43 open。
- **C4**：口径 A（**待 Q12 追认**）= 桥能力面 + UI 可见面；模型工具形态 N/A（核未向模型暴露 compact 工具；v2 HTTP 路由存在，桥映射 summarize）。**缺口**：madness UI 菜单未直接观测；压缩点纪律段仅库级（`collect_segments` 无生产调用方）。
- **C8**：f26 自有 3 文件指纹一致；`public/schema/CHANGELOG.md` 已由 **f37 CH-HSG-1/2/旧扁平删除**授权追加（57344B / `E692FD99…`），非 f26 改动；**`wp8_rollback/` 不存在，整体回退演练未做**。
- **CP1**：实体 V3 已签发；但 `governance_query` 实查 **`f26-three-tier-1.1.0-20261101`（updated 2026-11-01T16:52）与 `s5-v3-f26-three-tier-20261101-r2`（updated 17:04）均 `awaiting_human`**；人类批#2 #1 要求“收尾撤销”未执行 → **悬空请示（rules-0 §四-6）**，列入 Q9（关闭/拒绝须人类在 Cherry 裁决端操作）。

### 20.2 GN-004 首轮与复审

- **首轮（2026-11-03）= 阻断**，`task_id = ses_e5e4e9bb6ffeavmeCms8LXx0cV`。
- 阻断点：C2 chat 子句过 claim；C5 与 WP7 自述/CP4 自相矛盾；WP4 自述“未闭合”被计为闭合；收口包声明“四锚/current-note 已回填”但实体不存在；`wp8_rollback/` 断链；V3 两条 `awaiting_human` 未登记。
- 已修正：收口包 C2/C5/WP4/CP1/CP2/C8 口径 + Q1–Q15；四锚状态回填（spec §十四 / checklist §三+§十三 / tasks §七 / **topology §十四 v8** / 本节）；`wp8_rollback/` 改为指向 `rollback_drill.json` 并登记“整体回退未做”；`public` 四文件口径改为“3 文件 + CHANGELOG 归 f37”。
- **复审（2026-11-03）= 警示放行（CAUTION-PASS）**，`task_id = ses_e5e449450ffescmjI30QaLJ057`；无正式 `[SOFT_BLOCK]`，1 项条件性 SB-A 候选 = C4 口径来源（Q12）。
- **P1 处置**：`topology §十四 v8` 指针、`tasks §二` “以 §七 为准”+废 `wp8_rollback/`、历史段加标、C4 条件闭合 + Q12、WP4/CP2/WP6 措辞、C5 相位/上下文收紧、C8 compact 措辞、Q9 机制 + Q12/Q13/Q14、旧证据摘要登记。
- **第三轮 P1 验证（2026-11-03）= 警示放行 / CAUTION-PASS**，`task_id = ses_e5e38ced1ffeDPTjtwtz0tHBRT`；P1-1~P1-10 全 PASS；观察项 O1~O6 已处置/登记；回执 = `test_reports/f26/gn004_closeout_result.md`。

### 20.3 未闭合 / 待裁（现行）

1. **C3 在岗**：需通道 B 单案（装疯狂档 → 注入触发审查庭提示词 → 核 GN-004 派发/事件/日志），≤5min。
2. **WP7 30 项 open**：需人类裁“范围收窄（用户可见面）还是另批实现全清单”。
3. **WP9/C9**：需注入活测 + 三档行为映射矩阵；段在核侧真实装配链缺。
4. **C7**：需通道 B 余项 + 双通道聚合报告；通道 A 全仓 2 条既有 typecheck 红（非 f26）须单列。
5. **C8**：需整体回退演练（cherry 渲染 + i18n + 模块7/3）。
6. **品牌残留（跨支线）**：f30 U15 ⑨（374 文件/2337 处）属“另立面外清理批”，**不归 f26 W2**；f30 U15 ⑪（载波名/接口差异）才是“转 f26 W2 校验”。f26 执行车道已改 W1-MODE、W2 仅坐签 → **归属待裁（Q5a/Q5b）**。
7. **V3 悬空治理快照**：两条 `awaiting_human` 待人类在 Cherry 裁决端关闭/拒绝（Q9）；执行者仅登记，无权撤销。
8. **`f26-s-cluster-generalization` 空目录**：0 文件、创建 2026-10-15；不属 f26 四锚，建议删除或归 f27（Q6）。
9. **`current-note.md:536-542` 字节损坏**：该段存在 ASCII `?` 损坏（GN-004 实测 132/99/81 处）；**f26 判据以收口包为准**，本叶在 current-note 追加更正段（不改写损坏原文；Q15 可选授权修复）。
10. **WP7 manifest 过时归因**：`self-compaction-discipline` / `command-mode-discipline` 的 `gate_note` 仍写“WP3/WP9 未落地”，与段文件已落地不符；已更正为“门控点缺失（段落在 modules/模块0，非 cherry 门控点）”，open 计数不变。
11. **C4 口径来源（Q12）**：设计档原写“人类口径待裁”；四锚 11-02 晚起改写“人类裁 A”无裁决 id → 记“条件闭合（待追认）”；若否认则下调“未闭合（口径待裁）”并登记 SB-A 候选。
12. **C2 chat 子句（Q13）**：当前不可判定；需取证或收窄判据文本。
13. **`auto_continue` 消费方（Q14）**：U3/核零命中；按 S3 缺口接受或另补。
14. **旧证据摘要未回填**：`wp3_compaction/SUMMARY.md:6`、`ui_live_20261103/README.md:12/14/30-32`、`wp8_matrix/channel_b_wp5_wp8_bridge_new.json:261-266` 仍为旧态；**以收口包 + 原始证据为准**，本叶未改证据域。

### 20.4 接续入口

- 人类裁 **Q1–Q15**（`test_reports/f26/closeout_package.md §七`）→ 按裁追加批（C3 live / WP7 范围 / WP9 注入 / C7 聚合 / C8 回退 / 品牌残留 / V3 快照关闭 / C2 chat 取证 / auto_continue）→ GN-004 T3 复审 → 坐签①。
- **不允许**：以字段级 C3、WP7 open、C9 段断言、WP4 叶级交付替代判据闭合；以“f37 CHANGELOG 追加”归为 f26 改动；以 live 波次 C1 替代 f26-C1。

### 20.5 七字段（更新）

| 字段 | 内容 |
|---|---|
| ① 定位 | S5 支线 f26「模式与启闭体系」= madoka 层开关（启闭）+ 层内三档（贤者/指挥/疯狂）+ 自压缩 + 指挥行为纪律 |
| ② 上级 | S5 总规划（`.trae/specs/s5-finalization/`）；W1-MODE / W2 坐签 |
| ③ 依赖 | f23 基座；s0601（V3 已签发）；`modules/模块3` 令牌（f26→f28） |
| ④ 阶段 | **执行期收口准备（未闭合）**；判据 3/9（C1/C6 无条件 + C4 条件闭合）；WP 5/10 闭合（WP4 仅叶级产出）；CP 2/7 闭合（CP1 附条件；CP2 未闭合（就位）） |
| ⑤ 闭合判据 | S5-C5 = f26-C2/C3（细化为 C1–C9） |
| ⑥ 未闭合 | 见 20.3（C3/C7/C8/C9、WP2/4/7/8/9、CP3–CP6、品牌残留、V3 快照、空目录、current-note 损坏） |
| ⑦ 回退 | 透传档现状（U7 未启用）；逐 WP 回退见 topology §十；WP4 回退两态 `EurekaToggle`，WP6 回退 `MadokaSwitch` 现状 |

---

## 二十一、MDLT 补齐批（2026-11-04 · append-only）

> **承接**：人类 2026-11-03「f26 未做 MDLT，必须做干净」。装置 = offset 25 / dev-25；共享核 4096(17984) / 桥 8770(14112) 未重启；按 PID 精确清理。
> **证据** = `test_reports/f26/w1/mdlt_20261103/{README.md,*.json,*.py,*.png}`；`red_first_selfcheck.json` 全绿。

- **做到哪了**：真实 dev UI/API 提示词注入 4 案。**C3 = 已闭合**（狂奔档 → `governance_submit(GN-004)` → `dispatch_started(agent=GN-004)` → `execution_succeeded` 结论=`通过`；U1 4 条；不再以 `review_court_active` 恒真字段作证）。**C2 chat 子句 = 已闭合（行为面）**（chat 回合 u1_delta=0 / kernel_delta=0 / 无 error；桥 active=true 仅配置回显）。**C5 = 未闭合**（gov 不可达 + secret 未泄露，但 `[data-f25-plan-entry]` 仍可见=1）。**C9 = 当前不可判定**（指挥档 task=2 / question=0；核侧“指挥模式行为纪律”命中 0 → `collect_segments` 无生产调用方，WP9 段未装配）。
- **为什么**：C3 的判据必须是真实派发/执行链，不能是字段恒真；C2 的“不生效”必须是行为路径无治理痕迹；C5 的能力面必须是用户可见面也不可达；C9 的行为不可归因于未装配的段。
- **未闭合 / 接续**：C5 → WP7 补 f25 规划入口门控（机器侧）；C9 → 接线 `collect_segments` 到 eureka 系统提示装配链后复跑（机器侧）；C2 整体由主线程复核六组合；C7 聚合按收口包 Q4。
- **现场/边界**：未改 `public/**` / cherry / `opencode/**` / `modules/**` / git；共享核/桥未重启；dev-25 已按 PID 清理（5198/9358/23358 closed；4096/8770 owner 前后不变）。

---

## 二十二、「做干净」叶（2026-11-04 · append-only）

> **证据** = `test_reports/f26/w1/clean_20261103/`（README + gate_package + probe JSON + 红先证/自检 + cleanup + summary）。装置 = offset 26 / dev-26；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未启动。

- **做到哪了**：先只读定位，再按 §4.2.1 判写面。**C5 = 未闭合**：chat 态（`madokaEnabled=false`、`modeTool=0`、URL `#/`）下 `[data-f25-plan-entry]`/`[data-f25-align-entry]` 仍 visible=1/1；渲染点 `TabContainer.tsx:293-311` = **f25 G 组**，f26 无写权 → 闸门包（最小补丁 = `{madokaEnabled && (<两个入口/>)}`）。**C9 = 未闭合**：段库可用（指挥档 703 / 常规 0 / 狂奔+compaction 299）但生产调用方 0；核 `agent.eureka.prompt` 2915 字符不含纪律段；**唯一装配点 = cherry 主进程 `OpenCodeKernelManager.ts:362-441`（prompt L379），不在 §4.2.1 任何写面** → 闸门包（方案 B：模块0 sink + bridge apply-mode 写段/reload + cherry 单行 `{file:}`；需人类批准单行写面）。**C2 = 已闭合**：matrix 6/6 + green + negative control；三档 UI↔桥一致；幂等测试 10 passed/1 skipped；chat 回合 u1/kernel delta=0、无 error。
- **为什么**：C5 直改 = 越界写 f25 文件（禁止项 #3/#6）；C9 在模块0 内加无消费方的调用 = 第二个假闭合（与本次要修的问题同型）。两者均属跨线/写面取舍（§4.11），按闸门包返回。
- **未闭合 / 接续**：C5 → f25 区段令牌 + 最小补丁 + 复跑探针；C9 → 人类批准 `OpenCodeKernelManager.ts` 单行写面（或转 owner）→ 方案 B → MDLT 复跑（核 prompt 命中 + 设计分叉 question）。C2 无新增人类动作。
- **三值波动说明**：C2 由「未闭合（拆条）」→ **已闭合**（chat 子句已由 MDLT 补齐）；C9 由「当前不可判定」→ **未闭合（闸门包）**（结构根因已定位到具体装配点，不再是不可判定）。
- **现场/边界**：产品代码改动 = **0**；仅写 `test_reports/**` + 五锚状态段 + `current-note.md` + 人类活测表 + offset 登记。共享核/桥未重启；dev-26 按 PID 精确清理 PASS（5199/9359/23359 closed；4096/8770 owner 前后不变；avail 最低 11,337MB）。

## 二十三、C5 收口：f25 入口 madoka 门控（2026-11-04 · append-only）

> **证据** = `test_reports/f26/w1/c5_f25_entry_gate_20261104/`（`diff_vs_pre.patch` / `c5_gate_mdlt.json` / `red_first_selfcheck.json` / `vitest_tiers.txt` / `cleanup.json`）。变更档 = `.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`。装置 = offset 25 / dev-25；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未触；按 PID 精确清理 PASS。

- **做到哪了**：`TabContainer.tsx` 只改入口渲染区段（L160 加 `madokaEnabled` selector；L293–L311 两个入口包入 `{madokaEnabled && (<>…</>)}`）。改前 SHA256 `C5A76533…A57B3` → 改后 `004B4A82…40D50`（diff = 1 处新增 + 1 处条件包裹）。**C5 = 已闭合**：chat 态（`madoka=chatbox`）`planTotal/alignTotal/planVisible/alignVisible = 0/0/0/0`，reload 后仍 0/0；eureka 态保持 `1/1`，规划入口点击注入成功（textarea 237 字符，含 `kongming-spec-forge`）。
- **为什么**：C5 原缺口是「无条件渲染」，属 f25 G 组文件；本叶即 f25 UI 区段叶，令牌在自身写面内。门控复用既有单一状态源 `settings.madokaEnabled`，不新增状态。
- **红先证 / 自检**：同一「chat 入口缺失」判据两跑——RED 喂改前基线（visible=1/1）→ `AssertionError: planTotal=1`；GREEN 喂本次（0/0）→ 通过；eureka 对照判据反向同理。器械自检全绿（reload timeOriginChanged + navType=reload；DOM eureka 1/1 + chat=chatbox；UI textarea 注入命中 + 核侧 nonce 可检索）。
- **回归**：`useToggleTransition` / `permissionModeTool.tier` / `madokaSwitch.wp6` = 3 files / 28 tests passed；eureka 态 `data-eureka-mode-tool` 在场（tier=command）。
- **资源/边界**：启动前 avail 14.11GB、稳态 14.13GB；dev-25 树 RSS 2252MB；探针 31.8s（≤5min）；清理后三口 closed、共享面 owner 前后不变。未 git 提交、未改 `public/`。C9 不受影响（仍待写面裁决）。


## 二十四、2026-11-04 C9 装配接线（指挥档纪律段）

- **做到哪了**：人类授权后落三处——① `OpenCodeKernelManager.ts` eureka prompt 末尾单行追加 `{file:D:/.../data/prompt_segments/active.md}`；② 模块0 新增 `u0_prompt_segment_sink.py`（原子写、无命中空文件、seed）；③ `_handle_apply_mode` 调用 sink + `reload_config_light`（失败降级不阻断档位）。空 seed `active.md`（0 B）入仓。
- **为什么**：gate_package §二 证明段库无生产调用方；真实装配点只在 cherry prompt。只加库函数不接线 = 假闭合。
- **结果**：**C9 = 已闭合（机器面）**。指挥档 prompt 3619 / 含「指挥模式行为纪律」「委派逐项攻坚」；贤者 2917 / 不含；疯狂 2917 / 不含。真实 eureka 回合 assistant `C9-CMD-1793740-OK`（`ses_e5dbcc9adffem08Pigvp22mAr2`）。
- **红先证/自检**：live RED 2/2（sage_contains、command_absent）+ GREEN 2/2；sink==collect、config 含 `{file:}`、源含 token、prompt 非空、恢复 clean、owner 不变 → `ok=true`。
- **回归**：f26 三档 UI↔共享桥全 ok（终态 sage）；C3 GN-004 抽验 `C9-GN004-1793740` dispatch + `decision_approved` + 结论「警示放行」。
- **未闭合/残余**：① 共享桥 8770（PID 14112）仍旧进程、禁止重启 → 生产档位切换自动写段需协同窗口重启，已登记 s5 live registry；② dev-26 无 syncable provider 时 ensureReady 不因 prompt 变化自动 reload（既有行为，授权外，由档位端点 reload 覆盖）；③ `{file:}` 空段使 prompt 尾部多 `

`（2915→2917）。C9 之外无新增未闭合。
- **资源/清理**：启动前 avail 14.8GB、运行最低 ~12.4GB（≥6144）；dev-26 与私有桥按 PID 精确清理（5199/9359/23359/28770 closed）；共享核 4096(25096)/桥 8770(14112)/人类 Cherry 23333(26436) owner 前后不变。
- **写面**：产品代码 = `OpenCodeKernelManager.ts`（授权单行级）+ 模块0 sink/bridge/seed/test；未改 `public/`；未 git 提交。


## §二十五、MDLT v2 生产复跑（C3 / C9 / C2-chat；2026-11-04 · append-only）

- **做到哪了**：C3 PASS（真 GN-004 dispatch + execution_succeeded）；C9 PASS（三档 prompt + 真实 command 回合）；C2 chat 治理子句 PASS、`no_error` BLOCKED（chatbox provider 401）。
- **为什么**：旧证据缺完整前置门 / 全局 watchdog / 四值；本轮统一补齐并用共享桥 8770 新码（pid 23416）直接验证。
- **关键事实**：桥已从旧进程 14112 切换为 **23416（新码）**，C9 的 sink/prompt 装配在生产桥上成立（不再依赖私有桥 28770）。
- **未闭合 / 闸门包**：C2 `no_error` 需有效 chat provider 或接受「治理子句单独成立」；C3 免裁决链，人类批准路径未覆盖；f26 整体三值不代签。
- **接续入口**：`test_reports/mdlt_v2_20261104/f25f26_rerun/SUMMARY.md`。


## 二十六、疯狂档追加提示词与 G0 点名锚定（2026-11-07 · append-only）

> **触发**：人类 2026-11-07 裁决——狂奔档（疯狂）本质上是指挥档的关闭人类干涉版本，必须有指挥档追加提示词，而非仅有压缩点纪律；指挥/疯狂档必须显式调用 `G0-zero-mask-meta-discipline-ritual`。变更档 = `.trae/documents/20261107_模块0_f26疯狂档提示词与G0锚定.md`。

- **做到哪了**：`prompt_segments/command_discipline.py` 新增 `MADNESS_DISCIPLINE_SEGMENT`（`modes={"狂奔档"}`、order=31）：标题含「指挥模式行为纪律的关闭人类干涉版本」，内容 = 指挥档 1–3 共用自主攻坚骨架 + 4–7 关闭人类干涉（设计分叉自主裁决、不得 question/对齐、关键节点不阻塞留痕、决策点自主集中、**任务未闭合前不得终止/暂停**）+ 显式调用 G0 skill；指挥档同步补 G0 显式调用。`__init__.py` 注册疯狂段；`u0_prompt_segment_sink.py` 文档语义更新。
- **为什么**：旧形态狂奔档只命中 `compaction_discipline`（且需 `features={"compaction"}`），生产 `_handle_apply_mode` 未传 features，实际写空段；疯狂档缺自主攻坚骨架。疯狂 = 指挥档关闭人类干涉版，才能「一直做直至目标闭合」。
- **证据（均为 f26 支线证据域）**：`test_reports/f26/prompt_segments_20261107/{segments_r5,sink_r4}` = PASS（20 passed + 7 skipped；sink 7 passed + 3 skipped）；红先证 `segments_red_r4` 7/7、`sink_red_r4` 3/3 均按预期 AssertionError（判据非恒真）。G0 skill 四位置 sha256 全等 `84A0246804E13626999CFE62153E59F1F288B3CE180DFEA1AAE48F217CE21B9C`。
- **三值**：**提示词语义 = 已闭合（机器面）**；**真实 dev prompt 注入 / 疯狂档行为级（无 question、不暂停）= 未闭合**（需 dev 实例与共享桥协同窗口，本轮未启 dev、未重启共享核/桥）。
- **历史口径**：§二十四「疯狂 2917 / 不含」为改前历史，不重写；本段起疯狂档写入非空纪律段。
- **写面/边界**：仅模块0 段栈/测试 + 四位置 G0 SKILL.md + 本支线/全局锚点；未改 `public/`、cherry、`opencode/`；未启动 dev。
- **追加（2026-11-07 · 人类裁决）**：G0 skill 四位置新增「主线程派遣义务」段——主线程最大义务 = 派遣 / 调度 / 委派 subagent；直接动手业务动作 = 违反角色纪律；唯一例外 = 脚本脚手架只读查询 / 审计。与「点名锚定」叠加，点名≠主线程亲自攻坚。四位置 sha256 待叶回报后由主线程复核。
- **GO 复审修复（2026-11-07）**：疯狂段补「治理权委托边界」（Q1 裁决：资源自主处置不骚扰人类 / 契约变更自主决定视作预授权 / public 保护全局生效 / 一级事故写档不上报 / GN-004·Homura·Geass 生效但关裁决）；Q2 裁定不改 rules-7-b；同步修 rules-7-b §三 引用、G2 角色义务豁免、点名锚定防叶漂移。
- **结构归位（2026-11-07 · 人类指令）**：派遣义务已移入 `references/main-thread.md` §七，SKILL 仅留指针；四位置 SKILL.md / references 逐字节一致（SKILL = `84A02468…1B9C`，references = `2C16E0E0…A5DFF`）；终态证据 = `segments_r5` / `sink_r4` / `segments_red_r4` / `sink_red_r4`（GREEN 20P+7S / 7P+3S，RED 7/7 / 3/3）。
- **机制落地（2026-11-07 · 人类 Q1 裁决）**：疯狂档 contract 关闭人类裁决（Geass 预授权）——`madoka_orchestrator` 新增 `MADNESS_MODE_NAME` + `mode_name` 感知的 `validate_submission` / `is_human_review_required`（疯狂档 contract 恒免裁决、`contract+skip` 归一化）；`u0_governance_consumer` 经 `_active_mode_name()` 传档位、疯狂档自动批准 `actor="madness_preauthorized"`、**U1 `source=规则引擎`（契约允许枚举）+ rationale 前缀 `【疯狂档预授权】`**（不冒充人类裁决）；档位不可读 fail-closed 回人类裁决。指挥/常规档行为不变，`mode_name=None` 向后兼容。变更档 = `.trae/documents/20261107_模块0_疯狂档Geass预授权机制.md`。**证据** = `test_reports/f26/madness_geass_preauth_20261107/{e22_green(16P+1S),u0_green(59P),madoka_regression(22P),e22_red(1F=AssertionError)}`；**三值** = 通道 A 已闭合（机器面）；真实 dev live（疯狂档 UI → 上交 → Geass 写入）未闭合（需协同窗口）。
- **F1 修复（2026-11-07 · GN-004 复审 SOFT_BLOCK）**：原实现把 `madness_preauthorized` 映射为 U1 `source="疯狂档预授权"`，但 U1/`_VALID_DECISION_SOURCES`/public schema 枚举仅允许「人类裁决 / 规则引擎 / GN-004 / 系统自动」→ `record_human_decision` 抛 `ValueError` → `ledger_record_ok=False`，U1 实际无该裁决事件（假闭合）。已改 `_decision_source_for_actor`：非 human 一律 `规则引擎`；疯狂档自动批准 rationale 加前缀 `【疯狂档预授权】`。更正后口径：U1 `source=规则引擎` + rationale 前缀 `【疯狂档预授权】`；事务账本 `actor=madness_preauthorized`；事件名沿用 `human_approved` / `human_decision`（不宣称事件名层可区分）。补测试：`ledger_record_ok=True` + U1 replay source/rationale 断言 + 映射断言 + fail-closed/常规档断言。**新证据** = `test_reports/f26/madness_geass_preauth_20261107/{u0_green_f1(62P),e22_green_f1(PASS),e22_red_f1(1F=AssertionError)}`。**残余（待人类裁定）** = F3 档位切换鉴权/留痕未实现；F4 真实 dev live 未跑。

---

## 二十七、F3-A：UI 唯一模式通道（机器令牌 + 最简审计；2026-11-07 · append-only）

> **触发**：人类选定 F3-A——UI 拨动是唯一模式调整通道；机器级令牌校验；不弹窗、不做人类令牌授权；每次切换（含逆向）写最简审计。
> **变更档 / 测试计划** = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`；**闸门包** = `test_reports/f26/f3_ui_only_20261107/gate_package.md`。

- **做到哪了（授权写面内）**：新增 `modules/模块0_核适配层/u0_mode_control.py`（env 优先 / 否则 `secrets.token_urlsafe(32)` → `data/logs/bridge_mode_token`，Windows `icacls` 限权、POSIX `chmod 0600`；`hmac.compare_digest`；append-only 审计）。`u0_http_bridge.py::_handle_apply_mode`：无/错 `X-Eureka-Mode-Token` → 403（不应用、不写审计）；正确 → 应用 → 审计 `.eureka/config/mode_switch.jsonl`（`ts/from/to/actor`）→ 200；审计失败 → 回滚档位 + 500。sidecar 新增 `modeControlTokenPath`（仅路径）；`main()` 启动 seed 令牌。`_handle_get_mode` 保持公开只读。
- **为什么**：文档前置 `F3` 残余明确「无鉴权、无留痕」；若档位可被任意进程改，疯狂档 contract 免裁决边界失守。
- **证据（通道 A，F40 适配器）**：`test_reports/f26/f3_ui_only_20261107/channel_a/adapter_run/summary.json` = run `20261107T004603Z_29880`，2/2 PASS（GREEN 10 passed + 2 skipped；RED 2/2 AssertionError，`RED_FIRST_EXPECTED_FAILURE_OK=True`）；exit_code=0；preflight avail 6971.3MB。回归：routes+sink+mode_runtime+e22 = 37 passed/5 skipped；blackbox = 17 passed。
- **三值**：**桥侧令牌门 + 审计 = 已闭合（机器面）**；**UI 只走 IPC = 未闭合（闸门包）**；**MDLT = 未执行（本轮不启 dev）**。
- **闸门包（3 项）**：① cherry 主进程 IPC + `preload/index.ts` 均不在 `cherry-write-surface.md` 列名内（禁止项 #3/#4），未写；`R/config/agent.ts` 虽授权但须与主进程/preload 同批改，否则 UI 断链；② `.eureka/config/mode_switch.jsonl` 与 §4.1.1「f26 只读」冲突，按 F3-A 设计实现，待登记单次授权或改落点；③ 桥新码生效（共享桥重启）后旧 UI `fetch` 将 403，**不得单独重启共享桥**，须与 UI IPC 叶同批受控重启。
- **诚实边界**：同用户高级进程仍可能读令牌文件；绝对隔离需 C/OS 级通道，登记残余。本轮未启 dev、未重启共享核/桥、未改 `public/`、未 git 提交。
- **接续入口**：主线程裁闸门包 1/2/3 → 授权写面 → UI IPC 叶与 `R/config/agent.ts` 同批 → 通道 B MDLT（B1 UI 切换+审计 / B2 疯狂档 Geass 自动派发 / B3 切回人类裁决 / B4 非 UI 403）。

---

## 二十八、F3-A 第二叶：UI IPC 落地（2026-11-08 · append-only）

> **人类批准**：F3-A 逐文件 cherry 写面 + `.eureka/config/mode_switch.jsonl` 审计落点（本批单次，不泛化）。本轮不启 dev、不重启共享桥。

- **做到哪了（写面内）**：`packages/shared/IpcChannel.ts` 加 `EurekaApplyTier='eureka:apply-tier'`；新增 `src/main/services/EurekaModeControlService.ts`（`resolveModeTokenPath` / `readModeToken` / `applyTierThroughBridge` / `registerEurekaModeControlHandler`）；`ApiServerService.registerIpcHandlers()` 内最小接线；`preload/index.ts` 暴露 `window.api.eurekaApplyTier(tier)`；`renderer/config/agent.ts` 的 `applyTierViaBridge` **保留函数名/签名**、内部改走 IPC 并删除直接 fetch。
- **为什么**：上一叶桥侧已强制 `X-Eureka-Mode-Token` 门，渲染层若继续直接 fetch 则无令牌必 403；且「UI 唯一通道」要求令牌只驻主进程、渲染层不持有。
- **令牌路径 / 失败回滚**：每次调用重读；优先级 = 显式依赖 > sidecar `modeControlTokenPath` > `<projectRoot>/modules/模块0_核适配层/data/logs/bridge_mode_token`；令牌只进请求 header，不回传/不打日志；缺失/非 2xx/网络错一律抛错（fail-closed），由 `useToggleTransition.onCommit` 回滚前档。
- **测试（通道 A，F40 适配器）**：GREEN `channel_a_ui/adapter_green3` = PASS（main 14 passed/1 skipped；renderer 17 passed/1 skipped）；RED `channel_a_ui/adapter_red` = PASS（AssertionError 2/2：`expected "spy" to be called` / `expected 'threw' to be 'ok'`）。typecheck node/web = exit 0。**资源**：首跑 npm-cli 包装下 child tree RSS ≈1136MB >1024 → `BLOCKED(resource_rss_high)`；未放宽 1024 门，改「直连 vitest + `--max-old-space-size=768` + `--maxWorkers=1`」后 ≈399MB 复跑 PASS。
- **写面说明**：任务清单写的 `src/shared/IpcChannel.ts` 实际不存在；`@shared/IpcChannel` 指向 `packages/shared/IpcChannel.ts`，按委派「实际位置不同则最小必要写入并逐文件列名」处理。
- **三值**：**UI IPC 链路 + 单测 + typecheck = 已闭合（机器面）**；**共享桥未重启**；**通道 B MDLT = 未执行（本轮不启 dev）** → **F3-A 整体未闭合**。
- **接续入口**：后续叶按变更档 §4.2 执行通道 B（须先同批受控重启共享桥到新码），完成后 F3-A 方可整体闭合。

---

## 二十九、F3-A 修复叶：MDLT 两缺陷 P0/P1（2026-11-08 · append-only）

> **触发**：MDLT 命中两个真实缺陷。本叶只改 `modules/模块0_核适配层/u0_mode_control.py`、`.opencode/tool/governance_submit.ts`、对应测试、变更档/锚点；**本轮不启 dev**（MDLT 由后续叶重跑）。`task_id` 占位（由拉起方捕获）。

- **P0 做到哪了**：`_persist_token` 改为**先** `os.replace(tmp, target)`、**后** `_restrict_permissions(str(target))`；删除对 tmp 的权限收紧（tmp 用继承权限写）；replace 失败清理 tmp 并抛 `OSError`。`ensure_token` 不再吞掉持久化失败——`except OSError` 记 ERROR（仅路径+异常类型，不含令牌）后向上抛、不缓存内存令牌。`verify_token` 包 `try/except Exception` → `False`（403），绝不冒泡 500。新增 `logging`（不写令牌）。
- **P0 为什么**：MDLT 实测 `os.replace` 前对 tmp 去继承/去 DELETE/WRITE → Windows `WinError 5`，令牌文件未落地；`verify_token` 未捕获 `ensure_token()` 的 `OSError` → 错令牌 500。按委派「推荐」选择 = 持久化失败抛 `OSError`，校验侧 fail-closed。
- **P1 做到哪了**：新增导出纯函数 `resolveGovernanceBridgeBase(env)`——`EUREKA_BRIDGE_BASE_URL` 优先；否则 `http://127.0.0.1:${EUREKA_BRIDGE_PORT || "8770"}`；尾部斜杠归一化。`execute` 改用 `${bridgeBase}/api/governance/submit`，其余参数/逻辑不变；无 `process` 时经 `globalThis.process?.env` 防御，仍回退 8770。
- **测试（通道 A，F40 适配器）**：`channel_a_fix/adapter_run`（run `20261107T012103Z_33884`）5/5 PASS——GREEN `test_u0_mode_control.py` **14 passed / 3 skipped**；P0 RED 反事实「restrict 先于 replace」→ `1 failed` AssertionError（`P0_RED_FIRST_EXPECTED_FAILURE_OK=True`）；P1 GREEN 桥址 5/5 等值 + 源码无 8770 直连；P1 RED 反事实 → AssertionError；回归 routes+sink+mode_runtime+e22 = **37 passed / 5 skipped**。资源 child_rss_max ≈85MB、avail ≈15599MB、orphans=[]。
- **三值**：**P0/P1 修复 + 通道 A（机器面）= 已闭合**；**通道 B MDLT = 未执行（本轮不启 dev）**；**共享桥未重启** → F3-A 整体仍未闭合。
- **接续入口**：后续叶重跑 MDLT（B1–B4）；若共享桥部署新码，须与 UI IPC 同批受控重启。

---

## 三十、S-C2 静态收口叶（2026-11-07 · append-only）

> **四锚已读**（2026-11-07，逐份读原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 `note.md`；专项 = `branch_gap_audit.md` f26 行 + §3.1 在飞项 + §四 V3 行 + §六 阻塞 #2；`test_reports/f26/{wp0_contract,wp1_contract,wp9_command,prompt_segments_20261107}/**`、`closeout_package.md`、`test_reports/f24gb/live_window/**`。
> **产出** = `ledger/s_c2_package.md`（V3 核对 / Q1–Q15 / 六组合通道 B / 疯狂·指挥 live 前置 / 残余 / wall）。
> **写面** = 本文件 append + `ledger/**`；**未触** `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、模块3 产品写面；**未跑 live**。

- **V3 结论**：实体 1.1.0 四文件 + `presets.json` 1.0.0 在盘，38 项自校验 PASS（31G+7R）；但**终态未成立**——s5 spec 仍记「awaiting_human / 未签发」、f26 spec §四仍 v1.0.0（陈旧）、2 条治理快照未关（Q9）、无独立人类 [V] V3 记录。**不宣称 V3 闭合。**
- **Q 条目**：**Q1–Q15 共 15 条**已列包（现状/选项/建议/影响面），**未裁决**；其中 C3（Q1）/C2 chat（Q13）已由 MDLT 补证但仍有口径待裁；WP7（Q2）/C9 行为（Q3）/C7（Q4）为主要闭合前置。
- **六组合通道 B**：6 组合（eureka/chat × 贤者/指挥/疯狂）设计完成（注入路径/逐环判据/红先证/自检/窗口）；**疯狂专项 = 0 question / 不暂停 / Geass 预授权（U1 规则引擎 + 【疯狂档预授权】/ actor=madness_preauthorized）**。**未执行**；chat 行只按用户可见面判（WP7 30 open 不得过 claim）。
- **live 前置**：**dev-48 首选（PASS，avail 13271MB）/ dev-47 备（PASS，avail 6339MB 贴门）/ dev-45 待 f39 释放 / dev-46 不可用**；单实例串行、跨线协调（f24 窗口）、共享核 4096 + 桥 8770 + 人类 Cherry 23333 只读、按 PID 树清理。**本轮未启动。**
- **残余**：V3 终态/Q9、WP7 open 30、C9 行为 live、C7 聚合、C8 回退、Q1–Q15、F3-A 生产桥版本、s5/f26 spec 陈旧文本、`current-note:536-542` 损坏段、f26 整体未闭合。
- **接续入口**：主线程裁 Q1–Q15 → 追加批（C3 人类路径 / WP7 范围 / C9 行为 / C7 聚合 / C8 回退 / V3 快照 / C2 provider / auto_continue / 品牌归属）→ 借窗跑疯狂·指挥 + 六组合通道 B → GN-004 T3 → 坐签①。

---

## 三十一、F3-A A–M 收口复跑（2026-11-08 · append-only）

> **四锚已读**（2026-11-07，逐份原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`；变更档 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md §八`；证据 = `test_reports/f26/f3_ui_only_20261107/{channel_a*,mdlt_r3}/**`。
> **写面** = 模块0（C/D/E/K）+ cherry F3-A L 组（F/C 启动回读）+ MDLT 探针 + 四锚/写面表；**未写 current-note**（主线程 G2）。

- **做到哪了（A–M 机器面 + 受控 live）**：
  - **C** 重启持久化/回放：`bridge_mode.json` + `replay_persisted_mode` + GET `tier` + 渲染层 `eurekaGetTier` 启动同步；SI 探针 C PASS（新进程回放真实持久化档位）。
  - **D** 令牌 ACL：Windows `(R,W,D)`；限权失败 WARNING、seed 失败 ERROR；轮换/legacy retry 测试 PASS。
  - **E** 段写/reload/persist/audit 同一事务；失败回滚档位+段+持久化、不写审计；测试 PASS。
  - **F** `permissionModeTool` 去 `if (bridgeBaseURL)`，始终 IPC；启动回读；通道 A 源码 GREEN/RED PASS。
  - **G** B2 oracle 只取本 submission U1（`submission_id` 二次过滤）；B2 PASS。
  - **H** B1/B3/B4/C live 反事实红先证（本次真实数据 → AssertionError）；全 PASS。
  - **I/J/K** adapter 非内部 UNDECIDABLE 独立 exit 4（self-test 15/15）；typecheck node/web 经适配器 PASS（rss 1536 例外留痕）；agentTier 纯逻辑 jsdom 例外登记；cleanup 删除本实例 sidecar + `external_change_detected=false`；审计可选 `instance`。
  - **contract live（人类单次授权）**：疯狂档 UI → contract → Geass 真实写 `public/config_template/_f3a_contract_live_probe.json`（27B，内容符合）；改前 pre SHA `186b40f3…d0a0`（7 文件）→ 写入期 mid SHA `df75441de0bbea8bb051afbcec67c2e286915fc9791420ac3842480a3ed2e5fc`（8 文件、仅 +探针）→ 删除后 post SHA `186b40f3…d0a0` 复原（7 文件、探针不存在）。收口独立复算 = `closeout_final/contract_rollback_verify.json`（PASS）。
  - **8770（旧表述保留）**：「**未重启**——dev-47/dev-48 在飞，未获协同窗口；返回闸门包（owner 8770=11180 不变）。」
  - **8770 更正（2026-11-08 收口）**：**已受控重启**——精确 PID `11180` → `12960`（`8770_restart.json`：kill `2026-11-08T02:29:28`、healthz `ready=true`、cherry 16492 / kernel 9892 未动）；新 sidecar 含 `modeControlTokenPath`、令牌 ACL `(R,W,D)`；只读+负面复核 `closeout_final/8770_verify/**` = **PASS**（GET 200 / 无令牌 403 / 错令牌 403 / 模式与审计 44→44 不变 / 未发送正确令牌）。
- **为什么**：A–M 是 GN-004 终审的收口项；C/D/E 针对「重启后档位漂移 / 轮换失败 / 段写失败仍 200+审计」三个真实缺陷；G 针对「他次 preauth 冒充本 submission」；F 针对「bridgeBaseURL 缺失时 UI 静默只落 localStorage」。
- **未闭合 / 接续（更正）**：① 共享桥 8770 生产新码重启 = **已闭合**（11180→12960，只读+负面复核 PASS）；② A–M 机器面/受控 live = 已闭合；③ **残余观察项**：8770 `/healthz` 的 `b7.state=failed`（lagMs≈5.08e7、persistentInconsistencies=13，pid 7460，非本轮引入，登记不宣称绿）；`contract` 写 public 已回滚（SHA 复原）；f24gb hung 进程（pid 18952，他路）不触碰。
- **A–M 闭合口径更正（GN-004 终审后）**：不得用「A–M 机器面/受控 live = 已闭合」一句概括；按 `20261108_模块0_F3A残余裁决包.md` 逐项保留：**E** 事务回滚测试只断言 runtime 档位，未独立断言段文件/`bridge_mode.json` 内容（测试盲区）；**I** `closeout_c` 首跑 `UnicodeEncodeError`（D-T2）需登记（有效绿证 = `closeout_c2`）；**L** 回归计数已更正为 **37P/5S**（首跑 `1 failed, 36 passed, 5 skipped`）；**5** `active.md` 恢复无改前快照；**6** contract 回滚为测试脚本直接 `unlink` public（人类单次授权内接受，SHA 已复原）；**10** preflight 三源字段证据待补。已证项 = 7 `IpcChannel` 双向、9 F 启动回读、11 写面、12 ACL `(R,W,D)`、14 8770 重启、4 token tmp（修复后复跑）。
- **8770 b7 更正**：02:29 快照 `b7.state=failed`（旧 worker pid 7460 已死）；**当前** `/healthz` = `b7.state=running`（pid 27128，integrity=ok；`lagMs` 随采样波动，终检采样 153.7s，`persistentInconsistencies=13` 仍在）。不得把 02:29 失败快照当持续状态，也不得以单次 lag 值判持续劣化。
- **8770 代码时点**：当前 12960 进程启动于 02:29，加载的是该时点代码；`u0_http_bridge.py`（02:57）与 `u0_mode_control.py`（04:52，sweep 回退）的后续编辑**未加载**，待下次受控重启生效。
- **GN-004 direct 终审（2026-11-08）**：`task(subagent_type="GN-004")` = `ses_e48360c30ffemgaLyvr5wj7aeG`，**KIND = 警示放行**（非通过、非阻断）；结论全文 = `closeout_final/GN004_final.md`。触发 SOFT_BLOCK 的项已按上文更正；G2（current-note）仍由主线程 closeout 更新，本叶未写。
- **现场/边界**：SI-20000 五口已清理 FREE；sidecar 已删除；共享核 4096(9892)/桥 8770(11180)/人类 Cherry 23333(16492) owner 前后不变（**该行为 02:29 重启前 MDLT 现场；02:29 后 8770 owner=12960**）；未 git 提交；public 仅受控探针（已删除、SHA 复原）。
- **GN-004 复审（本叶发起，2026-11-08）**：`f26-f3a-closeout-gn004-20261108` → 子会话「当前不可判定」（仅开场句，无实质结论）；`f26-f3a-closeout-gn004-r2-20261108` → `execution_failed`（「未取得 GN-004 子会话结论文本」）。**结论 = UNDECIDABLE，不得写成通过**；疑为共享桥 8770 旧码的 GN-004 结论提取链路问题，待 8770 新码协同窗口后重试。
- **收口复核更正（2026-11-08）**：**原文保留**「dev-47/dev-48 registry 行陈旧（端口/进程实测 FREE）；当前唯一在飞他路 dev = dev-45（f39，vite 5218 / 5678，start_dev pid 34760 / electron-vite 692）+ 人类 Cherry 23333。」**该口径经 GN-004 复核为错，按 `OFFSET_REGISTRY.md` 更正**：04:52 时 **dev-47（f24gb W6-G1d2）** 于 04:43 领用、04:55 释放（残留 vite 24232 / electron 11140）；**dev-45（f34 W5-L5c）** 于 04:46 领用；`5678` 为 dev-47 残留 vite 24232 的监听，不属 dev-45；dev-48 无在飞行。8770 重启（02:29）早于上述 claim，重启动作本身不受影响；后续协同须逐行读 registry，不得用「dev-45 唯一」概括。
- **闸门包口径最终更正（2026-11-08 收口）**：8770 已在人类授权窗口内精确 PID 受控重启（`8770_restart.json`，11180→12960），**不再记为 BLOCKED**；协同锚点原文 `mdlt_r3/8770_coordination.md` 保留为历史。B1 重试 PASS（`mdlt_b1_retry`，run `20261107T182652Z_7524`，4.184s）。
- **回归（计数更正 2026-11-08 收口）**：`channel_a_fix/run_regression` 复跑 **37P/5S PASS**（证据 `channel_a_fix/adapter_closeout_regression2` 与 `closeout_final/channel_a_regression` 均显示 `37 passed, 5 skipped`）。**旧表述保留**「复跑 36P/5S PASS」——36P/5S 实为**失败首跑** `channel_a_fix/adapter_closeout_regression`（`1 failed, 36 passed, 5 skipped`，`test_sink_seed_file_exists_in_repo`，因 SI 档位切换曾把共享 `active.md` 写成疯狂段）；已恢复空 seed 后复跑 37P/5S（运行期副作用清除）。

### 三十、W2-C 静态实施/材料（2026-11-08）

- **做到哪了**：四锚已读；Q1 s0601 包（四表面 diff/验收，public 未改）；Q2/Q8 C5 全能力文本 + WP7 30 owner；Q5a/Q5b 品牌清点 + 载波只读校验；Q13 provider 证据/重测前置；Q14 auto_continue 接线/双通道/红队设计；Q6 空目录删除；Q7a/Q7b/Q9/Q10/Q11/Q12/Q15 登记。产物 = `ledger/w2c_static_brief.md` + `ledger/s0601_q1_semantic_separation.md` + `ledger/w2c_brand_inventory.md`。
- **为什么**：按人类 Q1–Q15 裁决做静态实现/材料；契约变更走 s0601、不直写 public；品牌区分「可感知 vs 代码」；provider 属器械/前置不转产品红；auto_continue 本支线直接接线（Q14=B）。
- **未闭合项**：Q1 包待 Geass/人类；WP7 30 未实现；可感知品牌残留 10 实例未清（需 cherry token）；Q9/V3 待人类 Cherry；Q13 待重测前置；Q14 未实现/未跑；坐签①未发生；f26 整支未闭合。
- **接续入口**：主线程批 s0601 → Geass 落 public → W4 实现 Q1/U3/prompt + WP7 30 + Q14 接线 → 借窗跑 Q13 重测 + 六组合/红队 → GN-004 T3 → 坐签①。
- **四锚已读**：spec.md / topology.md / tasks.md / checklist.md（2026-11-08，路径 `.trae/specs/f26-mode-switch-system/`）。
- **边界**：未跑 live/测试、未写 public/current-note/DECISION_SHEET、未 git 提交；W2-C 单线程（未拉叶）。

### 三十一、W4-M1 madoka 实现（2026-11-08）

- **做到哪了**：按人类 f26 裁决启动 madoka 实现（主线程 + 2 叶）。WP1（`模块3/madoka_state.py` 启闭单一状态源 + `模块0/u0_madoka_gate.py` + 桥 `GET/POST /api/madoka/state`）、WP2（`compaction_available` 组合 madoka 门 + `context_preserved`）、WP3/5/9（Q1：U7 patch only / U1 方案 A 前缀 / U3 视图与编排消费 / prompt 两段）、WP6（桥 43 项能力快照 + U0 后端门控；cherry 30 open 未落）、WP7（`_maybe_auto_continue` 接线）。产物 = `ledger/w4m1_impl_brief.md` + `ledger/patches/public_u7_semantic_separation.patch.md`。
- **为什么**：Q1「治理在岗 ≠ 人类批准」须在代码层可分离；U7 契约未批，先做不依赖 public 的实现并只出 patch；Q2/Q8 全能力口径下只落有写权的后端面，cherry 面显式 open；Q14=B 本支线直接接线并带护栏。
- **未闭合项**：U7 s0601/public patch 未应用（实现已领先契约两字段）；cherry/kernel 30 项门控未实现 → C5 不成立；Q14 live/通道 B/红队未跑；上下文连续性 live 未取；共享桥 8770 未重启。R1–R9 见 brief §九。
- **接续入口**：Geass/人类批 s0601 → 应用 U7 patch 并重跑契约对位 → cherry TK-1 释放后逐层实现 30 open → live 窗跑 Q14 通道 B + 六组合/红队 → GN-004 T3 → 坐签①。
- **四锚已读**：spec.md / topology.md / tasks.md / checklist.md（2026-11-08，重入闸门逐份读原文）。
- **叶 task_id**：`ses_e48a5e0f5ffe1FWVyWfHzAQ5UV`（模块7）/ `ses_e48a5c74cffedZQgqZ0orClypD`（prompt+patch）。
- **边界**：未跑 live/起 dev；未写 public/current-note/DECISION_SHEET/cherry；模块3 单写；测试经 F40（GREEN PASS / RED 预期 FAIL）。

---

## 三十二、F3-A final2 收口更正（2026-11-08 · append-only）

> **编号收敛（不改历史原文）**：本文件存在两个「三十一」——L547 `## 三十一、F3-A A–M 收口复跑` 与 L584 `### 三十一、W4-M1 madoka 实现`。二者原文均保留；**F3-A 收口更正以本 §32 为准（编号见 §32）**。
> **四锚已读**（本轮）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 `note.md`。**写面** = 本 note append + tasks §二十一 + checklist §二十七 + 变更档 §8.1 + `closeout_final/**`；未写 current-note（主线程 G2）。

- **8770 最终 pid（更正 §31 的 `11180→12960` 与后续 `9636`）**：原文保留「`11180→12960`」及 05:11 重启的 `9636`；**本次 final2 受控重启 = `9636 → 24132`**（`taskkill /PID 9636 /F`，不 /T、不按名；**无 guardian 在场**，由本叶以同命令 `python -m 模块0_核适配层.u0_http_bridge` 分离启动，如实登记、不伪称 guardian respawn）。**新 pid 24132 启动时间 `2026-11-08T06:27:21 > u0_http_bridge.py` mtime `06:01:09`（sha256 `6e57034a…6e3b`）**，即已加载 06:01 桥码；sidecar pid=24132、审计 44 行不变。只读+负面复核 **PASS**（GET 200 常规档/sage；无令牌 403；错令牌 403；模式/审计 44→44 不变；sidecar token path 存在；令牌 ACL `(R,W,D)`；**未发正确令牌**；wall 0.248s）。证据 = `closeout_final/8770_restart_final2.json`、`8770_restart_final2/{pre_state,post_state}.json`、`8770_restart_final2/{capture_pre,capture_post}/**`、`8770_verify_final2/**`。
- **E 回滚 = 已补测（消解 §31「E 测试盲区」）**：`closeout_final/e_rollback_final/**` —— pytest `8 passed / 2 skipped / 1 warning in 0.86s`；adapter `PASS` wall **2.602s**；**2F-red**（红先证反事实）；1 条 **test-only** coroutine warning（`reload_config_light` was never awaited）如实登记，不计产品红。
- **preflight = 部分 / UNDECIDABLE（不得 PASS）**：`closeout_final/preflight_three_source_run2/**` —— `three_source_complete=false`（main `getStatus.config_port` 未由 `/api/session/status` 暴露）；`runtime_ports_owner_matches_pid=false`（23333 实际 LISTEN owner=16492 ≠ 快照 pid 27360）；`runtime_ports_stale=true`（27360≠sidecar 9636）。**裁决 = UNDECIDABLE**（脚本已改为「三源不全 / 旧快照 / 任一检查不过 → UNDECIDABLE，绝不 PASS」）。
- **GN-004_final2 = 警示放行（无 SOFT_BLOCK）**：残余逐项保留——① human Cherry UI live 未跑；② 8770 `/healthz.b7.persistentInconsistencies=13`（非本轮引入，不宣称绿）；③ **生产 8770 正向令牌路径 UNDECIDABLE**（本轮 verify 刻意不发正确令牌；UI 路径由 SI MDLT 覆盖，生产正确令牌端到端未证）；④ 写面两测试文件已补列（`EurekaModeControlService.test.ts` / `agentTier.test.ts`，见 cherry-write-surface L 组）；⑤ **9636 代码时点（≤06:01 未加载）已由本次 `9636→24132` 重启消解**。
- **B1 首跑 FAIL 登记 D-T4 flake**：首跑 DOM/HTTP 读回滞后一步导致读回判据失败；**重试 PASS**（`mdlt_b1_retry`）；按 D-T4（负载/时序敏感 flake）登记，不转写为产品红。
- **三值**：A–M 机器面 + 受控 live 已闭合；8770 final2 重启+令牌门 **PASS**；preflight **UNDECIDABLE（部分）**；GN-004_final2 **警示放行**；**F3-A 整体未闭合**（残余：human Cherry UI live / b7 / 生产正向令牌路径）。

---

## 三十三、SD-02 人类裁决 A 落账（2026-11-08 · append-only）

> **性质**：落账叶（SD-02-A），把人类对 `second_decision/SD-02_f26_shared_kernel.md` 的二次裁决写回 f26 材料。**写面** = 本 note append + `tasks.md` + `checklist.md` + `ledger/w5_c5_live_brief.md` + SD-02 卷头 + `DECISION_ALIGNMENT.md §六/§九` + `second_decision/00_README_zero_R.md` + 新档 `sd02_a_resolution.md`；**未写** `current-note.md`（G2/Homura）/ `DECISION_SHEET` / 产品码 / `public/` / 四锚中 `spec.md`/`topology.md`。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 `note.md`；另读 `ledger/w5_c5_live_brief.md` / `w4m1c_c5_brief.md` / SD-02 卷 / `DECISION_ALIGNMENT.md`。

- **做到哪了（裁决）**：**人类裁决 2026-11-08 = A（功能关闭即可）**。**收窄后语义 = 行为/直投关闭；核内部配置残余接受**——「关 = 关 Madoka」判据止于用户可感知面/执行面：eureka 路由拒绝 + `/agents` 重定向 + 主进程 `MadokaInactiveError` 直投拒绝 + UI 特有面全 0 + 事件轨迹无 eureka。
- **为什么（口径）**：共享核 4096 是**一份全局配置**，所有 attach 实例（含他路支线/人类席位）共用；单方剥离违反 §4.15 共享面纪律且可能破坏他路。把「核内部配置可见」纳入关闭判据，会把共享面架构约束错误升级为功能缺陷。A = 可达面零残留，内部面登记为架构残余。
- **9 项状态回写**：`#3/5/6/7/8/17/18/19/20`（`kernel-agent-config` / `geass-registration` / `homura-registration` / `gn004-registration` / `madoka-permission-compile` / `eureka-system-prompt` / `homura-prompt` / `gn004-prompt` / `geass-prompt`）由 **BLOCKED（共享核跨实例）** → **`ACCEPTED-RESIDUAL（人类 A）`**（人类已接受的架构残余；不作缺陷、不作闭合扣分项）。原始测量证据保持 BLOCKED 不变（证据不可改，状态口径按裁决回写）。
- **C5 产品语义（落账）**：C5 的「产品语义」= **行为/直投关闭**（23/23 eureka 可达 + chatbox 行为层 10/10 + 直投 `MadokaInactiveError`）；共享核 `/config` 残留 = **人类接受的架构残余**。
- **不自动闭合**：**C5 不因本裁决自动闭合**——f26 整体仍需 C3 / C9 / 契约 / 签收等门项；本裁决只收窄「关」的语义边界，**不宣称核内部彻底关闭、不宣称 C5/f26/坐签① 闭合**。
- **证据/落点**：SD-02 卷 = `.trae/specs/s5-finalization/ledger/decision_reconciliation/second_decision/SD-02_f26_shared_kernel.md`（卷头已回写）；裁决影响面/验收/残余 = `.trae/specs/s5-finalization/ledger/decision_reconciliation/sd02_a_resolution.md`；W5-C5 证据 = `test_reports/f26/w5_c5/{adapter_eureka3,adapter_chatbox3,adapter_restore,matrix.json}`（仅读）。

---

## 三十四、F26-CLOSE 收口叶（静态；2026-11-08 · append-only）

> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 `note.md`；另读 `ledger/{w5_c5_live_brief,w4m1c_c5_brief,w4m1b_wp7_brief,w4m1_impl_brief,w5l1_live_brief,w5l1b_live_brief}.md`、`decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,sd02_a_resolution}.md`、`ledger/geass_apply_u7.md`。
> **写面** = 本 note append + `tasks.md` / `checklist.md` / `ledger/f26_close_package.md` + `test_reports/f26/f26_close_20261108/**`；**未写** `current-note.md` / `DECISION_SHEET` / `public/` / 产品码 / rules / 根 `AGENTS.md`；**未启 dev、未跑 live**。

- **做到哪了**：建立 C1 / C3 / C5 / C9 现状-证据-缺口表；静态核对 U7 契约（1.2.0/1.2.0/1.1.0）与实现（字段/签名/枚举/归一）一致；静态核对 C3 review-court 正交强制；复核 W5-C5 / W5-L1 / W5-L1b live 证据；汇总签收材料 + 双通道索引 + 精确复跑草案。
- **为什么**：D-PL-1 已落 U7 1.2.0，而最后一次 `test_u7` green 在落盘前（02:54+08）→ C1/C9 编译产物面须复跑；C3/C5/C9 行为证据已成立但按纪律不得代签；C5 核配置 9 项属 SD-02 A 人类接受残余，不得写成「核内部彻底关闭」。
- **三值（本叶，不宣称闭合）**：
  - **C1 = 未闭合（静态一致 / 待 1.2.0 后复跑）**
  - **C3 = 未闭合（证据成立、未签收）**
  - **C5 = 未闭合（证据成立、未签收；SD-02 A 残余已裁）**
  - **C9 = 未闭合（提示词/行为证据成立；编译产物待复跑）**
- **可立即呈审查（≠闭合）**：C5 证据包、C3 双证据、C9 提示词/行为证据、C1 契约静态一致性、双通道索引。
- **仍需最小集（未执行）**：A1 C1 F40 复跑；A2 C3 under-current-bridge（等 `execution_succeeded`）；A3 C5 上下文/演出补证；C7 聚合 / C8 整体回退 / 新鲜 T3 / G2。
- **令牌 / BLOCKED / 设计分叉**：TK-1/2/3 未占用、无冲突；无 BLOCKED；无新增设计分叉、无 [V]。
- **接续入口**：主线程按 `ledger/f26_close_package.md §四` 派 A1–A3 → 聚合 C7 → 新鲜 T3 → 主线程 G2（Homura 更新 current-note）→ 坐签①。
- **边界**：产品码 / `public/` / `current-note` / `DECISION_SHEET` 零改动；未 git 提交。

---

## 三十五、F26-LIVE 收口叶（A1/A2/A3；2026-11-08 · append-only）

> **四锚已读（2026-11-08 逐份原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + 本 `note.md`；另读 6 份 ledger + 3 份裁决对齐。**写面** = 本 note append + `tasks §二十五` / `checklist §三十一` + `ledger/f26_live_close_brief.md` + `test_reports/f26/f26_close_20261108/**` + `OFFSET_REGISTRY`；**未写** `current-note`（G2）/ `DECISION_SHEET` / 产品码 / `public/`。

- **做到哪了**：起 dev-45（offset 45；launcher 38284；vite 39648；electron 12324）；preflight PASS；A1 C1 契约复跑（GREEN 34P/1S/15sub + RED 反事实）；A2 C3 主案扩等 `execution_succeeded`（单案 UNDECIDABLE，dispatch GN-004 + execution_started）+ 同一 submission terminal watch（PASS，`execution_succeeded` + GN-004 结论）；A3 C5 上下文/演出补证（run1 D-T3 器械失败 → run2 PASS：同一 kernel session + 消息单调 + 相位链 + 红先证 4/4）；精确清理（三口 closed，共享 owner 不变）；释放 offset 45。
- **为什么**：D-PL-1 已落 U7 1.2.0，C1 须在 1.2.0/1.2.0/1.1.0 后复跑；C3 须在当前桥码下补 `execution_succeeded`（不能只看 dispatch）；C5 上下文/演出此前只有“观察级”，须补机器断言。
- **关键口径**：**A2 单案 120s 墙内未到终态 = UNDECIDABLE**（GN-004 DUT ≈2m40s）；**同一 submission 的第二个只读观察案 = PASS**，因此 C3 终态链证据成立（拆分观测），但**单案 PASS 不成立**。**A3 run1（参照 topic 属 code-agent 会话）= D-T3 器械失败，不是产品红**；run2 为有效绿。
- **三值**：**C1 / C3 / C5 / C9 = 证据成立、未签收**；A2 主案 UNDECIDABLE 如实保留；不宣称 C1–C9 / f26 / 坐签① 闭合。
- **未闭合 / 接续**：C7 聚合、C8 整体回退、新鲜 T3、G2、C5 演出视觉（仅相位机判）；A2 单案口径（DUT 豁免 / 接受拆分观测）需人类裁定；C2/C4 口径与 C8 指纹沿用既有，未由本叶改判。
- **边界**：产品码 0 改动；`public/current-note/DECISION_SHEET` 零改动；共享核 4096(29888)/桥 8770(24132)/人类 Cherry 23333(16492) owner 前后不变；未按名杀；未 git 提交。
