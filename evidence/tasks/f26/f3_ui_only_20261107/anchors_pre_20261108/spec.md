# f26 · 模式与启闭体系 —— 定形面（spec.md）

> **锚位**：本文件是 S5 支线 **f26（模式与启闭体系）** 的**四锚点之「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md）。另有 `note.md`（跨断面接力）。
> **spec 层级**：**中层语义级**（f26 = 一个「整体方案」，见 `03_S5规划优质实践记录.md §七`）。落地产出按**工作包级**展开（结构面 topology.md）。
> **读者**：验证者、GN-004、人类。**技术设计与组织方案分别落 topology.md / tasks.md，不混入本文件。**
> **生命周期**：**基线（少变）**。
> **上游（必读，已冻结）**：`.trae/specs/s5-finalization/`（spec.md / topology.md / tasks.md / checklist.md）。**本支线须与上游四锚一致**——尤其 topology §一/§三 f26 行、§6.1 波次、§6.3 文件所有权图、§十 回退。
> **依据**：`人类S5前备忘笔记.md` 点 1（疯狂/贤者拨动 + 自压缩暴露 + 压缩点纪律）、点 3（eureka·chat 启闭拨动）；六稿 §2.2/§4.2/§7.6/§八（U7 档位配置器）；`public/interface_stub/U7_mode_configurator.pyi`、`public/config_template/governance_mode_preset.schema.json`。
> **效力来源**：S5 人类裁决 ⑤（疯狂=U7 狂奔档，治理权委托，GN-004 在岗）、⑳（自压缩=贤者不暴露手动工具 / 疯狂暴露）、⑧（核零改动松动=按支线一次性授权）；**v5 人类澄清（madoka 抽象层对齐，2026-10-16）**。**注（订正 F-A）**：原列「④（两线正交）」有误——**S5 裁决④ = 产品侧 spec 体系 vs 开发 spec 纪律「两线正交」，与模式无关**；本支线原以「两线正交」自述模式关系（**非** S5 裁决④），**v5 语义对齐后改述为层级模型**：外层 madoka / 内层档位，见 §〇.1。
> **修订记录 v1（2026-10-15）**：初版——工作包级落地深化，对齐 S5 四锚 v4（9 支）。
> **修订记录 v2（2026-10-15）· 跨单元一致性就地修正**：**F6** §四 输入6 与 §七 接口表 f23 行补登记「消费 f23 P-04 段栈装配契约」（WP3 段栈落点）；同步 topology §九。
> **修订记录 v3（2026-10-16）· v5 语义重构（madoka 抽象对齐）**：采纳人类澄清——**madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**；现有 `madoka_compiler`/`madoka_orchestrator` = madoka 的**治理子部分**（仅一部分）。① §〇 增 madoka 抽象层定义（〇.1）+ 构成清单（〇.2，五组）+ 开关架构（〇.3）；② **层级模型替换原「正交」表述**（外层 madoka / 内层档位）；③ 「启闭」= madoka 层开关；④ §一/§二/§四/§五/§六/§十 同步。**仅改本支线五档，未触 core**（依据 `03_S5规划优质实践记录.md §九`）。
> **修订记录 v4（2026-10-16）· 残留口径修正（整体 GN-004 收尾）**：**F-A** §效力来源 ④ 订正（S5 裁决④ = 产品/开发两线正交，与模式无关；本支线原以「两线正交」自述，**非** S5 裁决④）；**F-D** §十二 回填 **T1（v5）= 警示放行（2026-10-16）**；**F1** madoka 定义补「的」（§修订记录 v3 逐字一致）。
> **修订记录 v5（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（上游 s5 topology f26 行 §一/§三、波次 §6.1、文件所有权图 §6.3、回退 §十；接口 §九）；**本节号同步含他锚引用**（同批改 tasks/checklist/note 三锚）。
> **修订记录 v6（2026-11-01）· 指挥模式档位增补（人类裁决）**：在贤者与疯狂之间新增**第三档「指挥档」**——专注委派 subagent 逐项攻坚、持续维护串并行拓扑并关键节点复核、自主执行但保留设计分叉请示、关键节点总体汇报、决策点集中化。① 档位轴由两档扩为**三档**（贤者/指挥/疯狂）；② I5 改为「贤者不暴露 / 指挥、疯狂暴露自压缩」；③ I7 拨动机制扩展为**三态**（仍单一机制）；④ 新增 **I12（指挥模式语义）**、**I13（指挥模式行为纪律）**；⑤ 新增闭合判据 **f26-C9** 与工作包 **WP9（指挥模式行为纪律）**，WP 数 9→10、波次 2+2+5+1；⑥ 契约路径 = 新增 `指挥档` 走 **s0601 MINOR**（`modes` + `defaults.active_mode` 枚举）→ WP0 契约核查 + [V] V3 冻结；⑦ WP4 两态→三态、WP5 三档 UI、WP1 增指挥档编译。**变更文档** = `.trae/documents/20261101_模块7_指挥模式档位增补.md`。
> **修订记录 v7（2026-11-01）· W0-CONTRACT P1 落锚（GN-004 T1 准入前置）**：① **P1-3a** §三 C9 补「补口前不得作为判据」豁免句 + 「自压缩暴露」回指 **C4/WP3**（解重）+ 证据落点补 `wp1_contract/`，并预置 V3-5=B 的断言对象替代句；② **P1-4** 命名统一——§三 C1「三内置档（常规/指挥/狂奔）」→「`常规档`=贤者 / `指挥档`=指挥 / `狂奔档`=疯狂」，§四 输入2 增「档位命名映射（唯一）+ 映射落点 `modules/模块7`」；③ **P1-5** §〇.2 ① UI 清单与 §四 输入4 对齐实况（`MadokaSwitch`/`EurekaToggle`/`madokaCore`/`useMadokaMode`；`EurekaQuickStartButton` = 退役垫片；挂点 `Sidebar`/`TabContainer`）+ 回退基线「两态 `EurekaToggle` / `MadokaSwitch` 现状」；④ **P1-6** §六 波次「支线级 W2」→「执行车道 = W1-MODE（上游 v9）；W2 仅收口坐签」。**判据数值/I 条款/WP 数/波次结构均不变。**
> **修订记录 v8（2026-11-01）· P1 复核补丁（GN-004 T1 第三轮：P0=0 / P1=2 / SOFT×6 / 观察×5）**：① **P1 修**：`tasks` 台账 WP4/WP6 回退列同步（原「原生 Switch / 一键启动按钮」→「两态 `EurekaToggle` / `MadokaSwitch` 现状」，消除 §二↔§四 自相矛盾）；② **SOFT-3** C1 真值源分支（补 V3-8=B 降级句）+ 输入2 映射落点分支（补 V3-10=B 反向句），消 C1/C9 双分支不对称；③ **SOFT-2** §七 接口表 f25/f29 行共享面由退役垫片改指 `MadokaSwitch`/`Sidebar`/`TabContainer`；④ **观察-3** §十三 三段交接 (3) 补 v7。**未改不变量/判据/红线。**

---

## 〇、定位、术语与 madoka 抽象层

**f26 定位（Why）**：f26 是 S5 收尾的「模式与启闭」一体化支线。备忘点 1 与点 3 表面上是两件事（治理档位、eureka 启闭），但在机制上**共用同一套「拨动开关」机制 + 同一套 U7 档位语义**——它们必须作为一个「整体方案」融汇贯通地设计：拨动开关是同一组件/同一过渡控制器；档位语义由 U7 统一承载；自压缩的暴露门随档位联动；**启闭开关决定 madoka 层是否生效，档位仅在该层内生效**（chat 形态下档位不生效）。

**若不作为整体方案**（例如把"治理档位"与"eureka 启闭"拆成两条支线），会出现两个独立开关语义打架、同一拨动交互两处重复实现、档位在 chat 形态下误生效等局部最优解——这正是人类教训三（`03_S5规划优质实践记录.md §七`）所禁止的拆分。

### 〇.1 madoka 抽象层（术语 · 人类澄清 v5，2026-10-16）

> **核心语义（人类原话）**：「我的目标就是 **madoka 就是这个 eureka 启闭的抽象**。所有机械化的机制、运作逻辑、UI，乃至治理 agent，都是在 madoka 这个抽象层上；或者说**所有"罩着"eureka 的抽象就是 madoka**。当初工程过程中掩盖了这一点。所以反过来，治理层派发**只是 madoka 的一部分**而已。……**eureka agent 和常规 chatbox 之间的差异，那些部分都是抽象称之为 madoka**。」

- **madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**。凡「eureka agent 与常规 chatbox 之间」的差异部分，皆属 madoka。
- 现有 `madoka_compiler` / `madoka_orchestrator`（权限规则编译 + 治理上交派发，位于 `modules/模块3_控制面闸门/`）= madoka 的**治理子部分**（**仅一部分，非全部**）。
- **层级模型（替换原「正交」表述）**：
  - **外层 = madoka**：eureka 态 vs 常规 chatbox 态——由「**启闭开关**」控制 madoka 层是否生效。
  - **内层 = 档位（贤者 / 指挥 / 疯狂）**：**仅在 madoka（eureka）态下有意义**；档位 = madoka 的**治理子部分**。三档按「人类介入程度」递减排列：贤者（全程问我）→ 指挥（自主执行 + 设计分叉请示）→ 疯狂（无提呈直冲闭合）。
  - 关系：**先有 madoka 层（启闭），层内才有档位（贤者/指挥/疯狂）**；chat 态下 madoka 层不发生，档位不生效（不报错）。
- **「启闭」= madoka 抽象层的开关**：**开** = madoka 层生效（满血 eureka + 启动演出）；**关** = madoka 不发生（纯 chatbox，eureka 独有的子部分不可达）。
- **「一键」的语义 = madoka 层开/关**；工程上 = 把各子部分**统一归属 madoka 抽象并受同一开关控制**——**差距 = 归属整理（命名/分层整理），不是重造**。（教训：工程实现曾把 madoka 窄化"只管权限/治理的模块"，从而造出"启闭无法一处（madoka 管不了）"的**假象**；见 `03_S5规划优质实践记录.md §九`。）

### 〇.2 madoka 构成清单（= eureka 相对 chatbox 的差异全清单）

> 本清单 = madoka 的**子部分枚举**，即 eureka 相对常规 chatbox 的**差异全清单**（来源：本仓调研；下表为**代表性项**，**执行期补全 file:line**）。

| 组 | 子部分（代表性项） |
|---|---|
| **① UI（渲染层）** | **`MadokaSwitch`（启闭拨动主体）+ `EurekaToggle`（开关视觉件）+ `madokaCore`/`useMadokaMode`（状态与相位）**——`EurekaQuickStartButton` 已退役为 re-export 垫片（f30 B6 D5b，2026-10-18 人类裁决） / `/agents` 路由 + 侧栏图标 / **挂点 = `components/app/Sidebar.tsx`（rail）+ `components/Tab/TabContainer.tsx`（tab）**（`pages/agents/AgentNavbar.tsx` 无 MadokaSwitch 挂载） / 黑盒链 + 演出 / IDE 协同面板 IdePanelDock / 治理呈现组件族（U6 卡 · 裁决中心 · 等待横幅 · 委派区）/ 输入栏 `pages/home/Inputbar/tools/permissionModeTool` / SoulModeSetting / AgentModal 的 eureka 选项 / 实例徽标 · 多开 · 自迭代 |
| **② 能力/通路** | agent 类型 `eureka` 及其流式路由 / EurekaAgentService（U0 桥访核）/ 核内 `agent.eureka` 注册 / 治理三族（Geass/Homura/GN-004）注册 / madoka 权限编译（受保护路径 deny）/ 治理上交编排 / U0 桥 + 看护 / U1~U6 / A3 边界 / IDE 能力 / 黑盒能力 / 多实例 |
| **③ 提示词** | eureka 系统提示词 / Homura · GN-004 · Geass prompt / 自压缩压缩点纪律段（WP3）/ **指挥模式行为纪律段（WP9）** |
| **④ 上下文/会话行为** | cwd 锚定工程根 / 空 model 豁免 / `topicPosition='left'` / U6 信号 part / 核镜像会话登记 / 桥看门狗 / 子会话委派森林 |
| **⑤ 其它** | 启动演出 bringup / dev-only 入口 |

- **完整性判据 = 清单 ↔ 门控点双向覆盖**：清单每项必须有门控点、每个门控点必须能回指清单项（**无遗漏 / 无多余**）。该判据由 **WP7** 承载（见 §六 / f26-C5）。

### 〇.3 开关架构（madoka 层的工程落点）

- **单一状态源**：madoka 层「开/关」为**唯一状态源**；各子部分**受该状态源控制**（不各自造开关）。
- **门控层分布 = 渲染层 / cherry 主进程 / 核配置 / U0 桥**——**此四层即 madoka 抽象在工程上的落点**（非"madoka 管不了"）；各子部分按所属层接受同一状态源的门控。

## 一、目的与价值

- **总目的**：把「**外层启闭（madoka 层 eureka/chat 开关）× 内层档位（贤者/指挥/疯狂）**」沉淀为一组**不改代码即可切换**的**层级配置**（madoka 层开关 + 层内档位，见 §〇.1），并把「自压缩」显式化为**指挥/疯狂档工具 + 压缩点纪律**，从而兑现 S5 的「可裁」价值。
- **人类可感价值**（六稿 §7.6 + 指挥模式增补）：
  - 「贤者档全程问我；指挥档我自主推进、只在设计分叉与关键节点找你；疯狂档我把裁决权预先委托给规则——一键拨动切换。」
  - 「不拨到 eureka 这边就是原生 chatbox；一拨过去就是 eureka 满血（启动演出），拨回来还保留上下文。」
- **价值判据**：用户可在**不改一行代码**的前提下于「启闭（madoka 层开关：eureka/chat）× 档位（贤者/指挥/疯狂，仅 eureka 态下）」间切换；**指挥档自主执行且保留设计分叉请示、关键节点总体汇报、决策点集中**；**狂奔（疯狂）档下 GN-004 审查庭在岗**；**指挥/疯狂档暴露自压缩工具并带压缩点纪律，贤者档不暴露**。

## 二、不变量（基线，少变）

| # | 不变量 | 来源 |
|---|---|---|
| I1 | **疯狂（狂奔）≠ 治理关闭**：= 治理权委托。狂奔档下 GN-004 审查庭**必须仍在岗**（`review_court_active: true`），裁决路由器以规则形态做收敛性检查防空转。 | S5 I4 / 裁决⑤ / 六稿 §7.6 |
| I2 | **`public/` 契约保护**：任何对 `public/interface_stub/U7_mode_configurator.pyi`、`public/config_template/governance_mode_preset.schema.json` 的删除/修改/覆盖/移动，**必须先走 s0601**，不得直接编辑。**不存在"零引用即可删除"的例外。** | rules-0 §四-10 / S5 I2 / AGENTS §3.2 |
| I3 | **不改代码可切**：启闭（外层 madoka 层开关）× 档位（内层，仅 eureka 态）**六组合**的切换**不得**依赖重新编译/改源码；仅切配置/状态即可生效。 | 六稿 §7.6 验收 / 2026-11-01 三档裁决 |
| I4 | **可插拔**：透传档（U7 未启用）行为与「不挂中间层」一致（无损插拔）。回退=回退"透传档"现状。 | S5 I5 / topology §十 |
| I5 | **自压缩门控**：自压缩工具**在指挥档、疯狂档暴露**；贤者档**不暴露**（不多不少）。 | 裁决⑳ / 备忘点 1 / 2026-11-01 指挥模式裁决 |
| I6 | **启闭上下文保持**：eureka↔chat 切换**保持同一会话上下文**（消息序列连续），仅切换 madoka 层的生效与否（剥夺/恢复 madoka 各子部分，见 §〇.2）。 | 备忘点 3 |
| I7 | **拨动开关机制单一**：内层档位（贤者/指挥/疯狂，**三态分段**）与外层启闭（madoka 层 eureka/chat，两态）两处拨动**复用同一组件与同一过渡控制器**（不重复实现；三态是同一组件的状态位扩展，不是第二套实现）。 | 备忘点 1/3 融汇贯通要求 / 2026-11-01 指挥模式裁决 |
| I8 | **核 `opencode/` 零改动**（默认）；如需触核，仅限 U0 边界内且走**按支线一次性授权 + [V]** + 变更留痕。**f26 设计上不触核**（如需触核即重评）。 | S5 I1 / 裁决⑧ |
| I9 | **双通道闸门**：本支线测试计划必须同时含**通道 A（过饱和机械化）**与**通道 B（MDLT 机械活测）**，全绿才进人类活测。 | S5 I6 / AGENTS §4.10/4.13 |
| I10 | **锚点纪律**：从 S5 起锚点更新须包含 `topology.md`；本支线 Task 闭合/回退后立即更新 `note.md` 七字段交接。 | S5 I7 |
| I11 | **治理三族权限边界不回退**：档位切换不得削弱 Geass/Homura/GN-004 的权限边界（尤其 GN-004 无知之幕）。 | S5 I3 |
| I12 | **指挥模式语义**：指挥档 = **自主执行**（`permission_default=allow` + `auto_continue=true`）**且保留人类交互与 question**（`ec7_enabled=true`）；**设计意图分叉必须请示人类**充分对齐，除此之外尽量减少交互、无需额外请示；**GN-004 审查庭在岗**（`review_court_active=true`）。 | 2026-11-01 人类裁决 |
| I13 | **指挥模式行为纪律**：指挥档须承载——① 委派 subagent 逐项攻坚；② 持续维护串并行拓扑，并在关键节点（波次结束 / 人类新意图 / 裁决 / 遇到新局面 / 变更等显著状态变化）**主动复核并优化拓扑**（进度最大化立场，复用 `rules-7 §十一` 五要点语义）；③ 大任务框架下主动调优**中层语义层**与**拓扑波次**；④ 汇报 = **关键节点总体汇报**；⑤ 提呈裁决（尤其波次之间）主动撰写**说明文档**（情况/背景）；⑥ **决策点集中化**（保护人类认知带宽，避免决策时机过分分散）——但**集中 ≠ 沉默跳过**，未裁决项必须显式登记。 | 2026-11-01 人类裁决 / `rules-7 §十一` |

## 二.1、[V] 价值判断节点（双重闸门：GN-004 独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 备注 |
|---|---|---|---|
| **V3** | **U7 契约（`U7_mode_configurator.pyi` + `governance_mode_preset.schema.json`）冻结** | WP0（契约冻结核查）判定后、WP1 实装前 | 对齐 S5 级 V3。**已知需变更：新增「指挥档」→ `modes` + `defaults.active_mode` 枚举扩展，走 s0601 MINOR**（人类 2026-11-01 裁决）。核查后走 s0601 → 冻结；若核查发现其他缺口一并登记。 |
| **[V]f26-1** | **模式体验坐签**（madoka 层开关 × 层内档位 × 自压缩一体） | 本支线 WP8 收口后 | 对齐 S5 checklist §二.1「坐签① 模式体验」。人类终审=W2 收口后。 |

> `[V]` 节点不因 GN-004 通过而免于人类裁决（rules-0 §四-5）。
>
> **[V] 拉起责任**：`[V]`（V3 / [V]f26-1）**由主线程拉起**（GN-004 独立审查 + AskUserQuestion 人类裁决）。**subagent 不得自行拉起 [V]**——若在 subagent 上下文遇到 [V]，须显式提醒主线程（rules-0 §四-5/§四-8）。

## 三、闭合判据（f26 支线级 · 待人类/GN-004 最终定稿）

> 每条须挂独立证据（见 checklist.md）。判据与工作包**同构**（每条至少映射一个工作包，每个工作包至少承载一条判据）。
> **主线判据 = S5-C5**：「档位（贤者/指挥/疯狂）× 启闭不改代码可切；狂奔下 GN-004 在岗」——本支线内拆为 f26-C2/C3；指挥模式另立 f26-C9。

| # | 闭合判据 | 证据形态 | 承载工作包 |
|---|---|---|---|
| **f26-C1** | **U7 档位编译核心**：`load_preset` / `compile_to_u3_strategy` 行为与 `.pyi` 签名一致；**三内置档（`常规档`=贤者 / `指挥档`=指挥 / `狂奔档`=疯狂；契约键即 `mode_name`，命名映射唯一落点 = `modules/模块7`）**编译产物字段值正确；字段值真值源 = `public/config_template/governance_mode_preset.presets.json`（**V3-8=A 时**）；**若 V3-8=B（不新增真值源文件）则本项降级为「与 V3 冻结表人工复核」，登记为弱判据、不得称机判**；异常分支可复现；契约测试全绿。**`self_compaction_gate` 现行 `.pyi` 未定义**——其签名/语义以 **WP0 字段对位表 → s0601 MINOR 补口 → [V] V3 冻结**后的 `.pyi` 为唯一依据；补口前不得以"与 `.pyi` 签名一致"作为其判据。 | `test_reports/f26/wp1_contract/`（pytest 输出） | WP0, WP1 |
| **f26-C2** | **档位×启闭不改代码可切**：六组合（贤者/指挥/疯狂 × eureka/chat）均可不改代码切换；切换幂等；chat 形态下治理档位不生效且不报错。 | `test_reports/f26/wp8_matrix/`（6 组合矩阵证据） | WP2, WP5, WP6, WP8 |
| **f26-C3** | **狂奔下 GN-004 在岗**：狂奔（疯狂）档下 `review_court_active=true` 且在岗可观测（GN-004 调度口/收敛检查不被档位关闭）；EC-7 关闭不改动审查庭在岗。 | `test_reports/f26/wp2_governance/`（活测 + 事件/日志） | WP2 |
| **f26-C4** | **自压缩门控 + 压缩点纪律**：贤者档工具暴露清单**不含** compact；**指挥档与疯狂档均含** compact；压缩点纪律提示词段就位且可机械断言。 | `test_reports/f26/wp3_compaction/`（暴露清单断言 + 提示词断言） | WP3 |
| **f26-C5** | **eureka·chat 启闭**：关(chat)=原生 chatbox（eureka 独有能力面不可达）；开(eureka)=启动演出 + eureka 满血；**切换上下文保持**。 | `test_reports/f26/wp6_toggle/`（CDP 活测 + DOM 断言） | WP6, WP7 |
| **f26-C6** | **拨动机制单一**：两处拨动复用同一组件/过渡控制器（静态断言：无第二套拨动实现）。 | `test_reports/f26/wp4_toggle/`（组件单测 + 静态引用断言） | WP4 |
| **f26-C7** | **双通道全绿**：通道 A（过饱和机械化）+ 通道 B（MDLT 端到端逐环机判）全绿，证据落盘。 | `test_reports/f26/`（两通道报告） | WP8（各 WP 自带子集） |
| **f26-C8** | **回退可执行 + 契约零未授权改动**：回退"透传档"现状演练通过；`public/` 下 U7 契约文件在未走 s0601 时逐字节未变（指纹核对）。 | `test_reports/f26/wp8_rollback/`（回退演练 + 指纹） | WP0, WP8 |
| **f26-C9** | **指挥档语义与行为纪律**：指挥档编译产物 = `{default_reply:"allow", ec7_enabled:true}` 且 `auto_continue=true`、`review_court_active=true`；指挥模式提示词段就位且可机械断言——含委派逐项攻坚、关键节点拓扑复核、中层语义层/波次调优、设计分叉请示、关键节点总体汇报、决策点集中化；三档行为映射无歧义。**解重与豁免**：①「自压缩暴露」由 **f26-C4（WP3）承载**，本判据不重复计分；② `auto_continue`/`review_court_active` 的承载字段以 **s0601 补口后的 `.pyi` 为唯一依据——补口前不得以"编译产物含该二字段"作为本判据的判定依据**（对齐 f26-C1 补口豁免口径）；③ 若 V3-5 裁决为「不补 `.pyi` 字段」，则本判据断言对象改为「preset 字段 ∪ 编译产物」。 | `test_reports/f26/wp9_command/`（提示词段断言 + 三档映射矩阵）+ `test_reports/f26/wp1_contract/`（编译产物断言） | WP1, WP9 |

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | U7 接口存根 `U7_mode_configurator.pyi`（v1.0.0） | `public/interface_stub/` | 稳定（冻结） | 阻断 WP1；须先走 s0601 |
| 2 | 档位配置契约 `governance_mode_preset.schema.json`（v1.0.0；**新增指挥档需 s0601 MINOR 扩 `modes` + `defaults.active_mode`**）。**档位命名映射（唯一）**：`常规档`=贤者 / `指挥档`=指挥 / `狂奔档`=疯狂；契约键 = `mode_name` = `load_preset` 入参；映射表落点 = `modules/模块7_档位配置器/`（`DISPLAY_TO_PRESET` 单点，**V3-10=A 时**；若 V3-10=B 则改为 i18n 单点并删除模块7 侧，两处不得并存），i18n 只存显示文案 | `public/config_template/` | 稳定（冻结；指挥档待 s0601） | 阻断 WP1；须先走 s0601 |
| 3 | 现行治理运行时（U3 控制面闸门 + madoka 编译/编排 = madoka 的治理子部分；U6 EC-7 信号出口） | `modules/模块3`、`modules/模块6` | 稳定 | 阻断 WP2；回退透传档 |
| 4 | 现行 cherry 渲染层（agent session 输入栏 / AgentModal / **`MadokaSwitch` + `EurekaToggle` + `madokaCore` + `useMadokaMode`**；`EurekaQuickStartButton` = 退役垫片 / `Sidebar`·`TabContainer` 挂点） | `cherry-studio-v1.9/src/renderer/` | 稳定 | 阻断 WP4~WP7；回退各自现状（WP4 = 两态 `EurekaToggle`；WP6 = `MadokaSwitch` 现状） |
| 5 | blackbox 启动演出（bringup）挂载点 | f9-blackbox（已闭合） | 稳定 | WP6 降级：以占位演出/无演出切换（记未闭合） |
| 6 | 收敛后的 AC 全谱（rules/skills/prompt/格式）；**含消费 f23 P-04 段栈装配契约**（WP3 压缩点纪律段/段栈落点由此消费） | f23（W0 基座） | 稳定（f23 后） | 阻断（本支线依赖 f23 落点） |
| 7 | 核 compact 能力（opencode v2 `POST /api/session/:id/compact`） | opencode 核经 U0 | 稳定 | WP3 以 stub compact 工具验证门控（不阻断） |
| 8 | 委派拓扑五要点语义 + 规划体系（波次/中层语义层/决策集中） | `rules-7 §十一`（只读）、f25-eureka-planning-system（若已落地） | 稳定 / f25 视落地态 | WP9 降级：拓扑纪律以 `rules-7 §十一` 文本为准，规划体系未就绪则不接 f25 接口（记未闭合） |

> **[轴差异登记 · F5a]** U7 契约（`.pyi` 头部 / AGENTS §5.2 / S5 spec §一）定义的**第二轴 = 表现形态（行动/工作台）**，而 f26 的**外层 = 启闭（madoka 层开关：eureka/chat）**——**两者不同轴**。`governance_mode_preset.schema.json` 的 `modes` 仅定义**第一轴档位** `{常规档, 狂奔档}`（**指挥档待 s0601 增补**），**不含启闭**。故：**启闭 = madoka 抽象层的开关**（§〇.1；同一会话上下文下切换 madoka 层生效与否，见 I6），**非 U7 preset**、未写入 U7 schema；其**门控层分布 = 渲染层 / cherry 主进程 / 核配置 / U0 桥**（§〇.3）。f26 与 U7 的对应仅限第一轴：**档位轴（贤者/指挥/疯狂）↔ U7 第一轴（常规/指挥/狂奔）**；U7 第二轴（行动/工作台）不在本支线落地。

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | f26 四锚 + note | 人类/GN-004/接续者 | 本目录五档齐 + GN-004 T1 通过 | `.trae/specs/f26-mode-switch-system/` |
| 2 | U7 档位配置器实现 | 治理运行时、eureka 产品 | f26-C1 | `modules/模块7_档位配置器/` |
| 3 | 档位策略注入 | U3/U6 | f26-C2/C3 | `modules/模块3_控制面闸门/`（令牌内） |
| 4 | 自压缩门控 + 压缩点纪律 | 执行者 prompt / U0 桥 / f28 接口 | f26-C4 | 提示词段库 + `modules/模块0_核适配层/`（hook） |
| 5 | 拨动开关机制（共享组件/控制器，**支持三态**） | 贤者/指挥/疯狂 + eureka/chat 两处 | f26-C6 | cherry `components/Eureka/` + `hooks/` |
| 6 | 档位拨动前端 + 启闭拨动前端 | 终端用户 | f26-C2/C5 | cherry 渲染层 |
| 7 | madoka 构成清单（= eureka 独有能力面全清单，子部分枚举见 §〇.2） | 门控 + f30 视觉收敛 | f26-C5 | §〇.2 清单锚点 + cherry 渲染层 |
| 8 | f26 活测清单 + 双通道证据 | 人类（终审坐签） | f26-C7 | `test_reports/f26/` |
| 9 | **指挥模式行为纪律段**（委派逐项攻坚 / 关键节点拓扑复核 / 中层语义层与波次调优 / 设计分叉请示 / 关键节点总体汇报 / 决策点集中化） | 执行者 prompt / f25（若消费） | f26-C9 | 提示词段库 + `test_reports/f26/wp9_command/` |

## 六、分支总览与内部工作包

> 完整**工作包级**点级矩阵（六列）/ 从交付物反推 / 冲突图 / 最大独立集 / 调度设计 / 逐工作包委派 brief / 回退点 / 证据落点 → **见 [topology.md](file:///d:/eureka_agent/.trae/specs/f26-mode-switch-system/topology.md)**。本文件不复述。

**本支线 = 一个「整体方案」**（档位 + 启闭 + 自压缩 + 指挥行为纪律共用拨动开关机制与 U7 档位语义，须融汇贯通），内部拆 **10 个工作包**（WP0~WP9）：

| WP | 名称 | 一句话 |
|---|---|---|
| WP0 | 契约冻结核查（[V] V3 门） | 核查 U7 `.pyi` + schema 是否足以支撑；**含指挥档 s0601 扩展** |
| WP1 | U7 档位编译核心 | 模块7 实装 `load_preset`/`compile_to_u3_strategy`/`self_compaction_gate`（**含指挥档**） |
| WP2 | 档位策略注入治理运行时 | U7→U3 接线（持 `modules/模块3` 串行令牌；**含指挥档 allow + EC-7 开**） |
| WP3 | 自压缩暴露接线 + 压缩点纪律 | **指挥/疯狂暴露** / 贤者不暴露 + 纪律提示词 + f28 接口 |
| WP4 | 拨动开关共享机制 | 前端 toggle 组件 + 过渡控制器（IO 单一；**支持三态分段**） |
| WP5 | 贤者·指挥·疯狂拨动前端接线 | 置换 permissionModeTool / AgentModal 为**三档**拨动 |
| WP6 | 启闭（madoka 层开关）拨动 | 拨动 + 启动演出 + 上下文保持 |
| WP7 | madoka 构成显隐门控 | 构成清单枚举（§〇.2）+ 逐项门控（四门控层，§〇.3）|
| WP8 | 体系一致性收口与双通道端到端 | **六组合**一致性 + 双通道 + 证据落点 |
| WP9 | **指挥模式行为纪律** | 委派逐项攻坚 + 关键节点拓扑复核 + 中层语义层/波次调优 + 设计分叉请示 + 关键节点汇报 + 决策点集中化 |

**波次（支线内，详见 topology §五）**：B1{WP0,WP4} → B2{WP1,WP6} → B3{WP2,WP3,WP5,WP7,WP9} → B4{WP8}。**执行车道 = 上游 v9 `W1-MODE`（M 车道；`V3+s0601 → WP1 → WP2 → f28 WP1`）**；上游 `W2` 仅承载「收口坐签（CP2/坐签①）」，非本支线执行车道（依赖上游 f23 落点）。

## 七、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面（冲突面） |
|---|---|---|---|
| 上游 S5 总规划 | f26 四锚 + note | 支线拆分/波次/回退 | `.trae/specs/` |
| **f23**（W0 基座）→ f26 | — | 收敛后的 AC 全谱（rules/skills/prompt/格式）；**消费 f23 P-04 段栈装配契约**（WP3 段栈落点） | rules/skills 写面（f23 独占，本支线只读） |
| **f25** → f26 | 指挥模式行为纪律段（若消费 f25 规划体系） | 规划入口按钮（TabContainer 等，避免文件撞）；**波次/中层语义层/决策集中语义**（WP9） | cherry `MadokaSwitch` 邻域（**原 `EurekaQuickStartButton` 已退役为垫片，2026-11-01 更正**）/ `TabContainer`；`rules-7 §十一`（只读语义源） |
| **f28**（能力融汇）→ f26 | `self_compaction_gate` 接口契约 | compact 能力（核→桥→渲染） | `public/` 契约（governance_mode_preset）逐项 s0601；`modules/模块3` 串行令牌（f26 先）；U0 桥 |
| **f27**（集群树）→ f26 | — | — | cherry `AgentNavbar`（占位避让） |
| **f29**（运行时配置）→ f26 | — | — | cherry `MadokaSwitch`、`Sidebar`/`TabContainer`（**原 `EurekaQuickStartButton`/`AgentNavbar` 已非真实挂点，2026-11-01 更正**）；核（f29 错峰） |
| **f30**（品牌/表现层）→ f26 | 视觉收敛输入 | — | cherry 全局视觉（f30 收敛段兜底） |
| **f26** → 终端用户 | 档位×启闭可切 + 自压缩纪律 + 指挥行为纪律 | — | — |

## 八、红线（不可越界）

1. **不改 `public/`**：U7 `.pyi` / `governance_mode_preset.schema.json` 的变更**只能走 s0601**（冻结→共识→解冻），不得直接编辑；未走 s0601 时须逐字节不变（指纹核对）。
2. **不触核 `opencode/`**：本支线经 U0 边界消费核 compact 能力；如需改核，视为重评触发（走 §十一 重开条件 + [V]）。
3. **不新增治理逻辑**：U7 是**配置化封装**——狂奔档所需能力若 S3 没有，**那是 S3 缺口，不在 S5 补**（六稿 §7.6）。
4. **缓刹不得削 GN-004**：狂奔档的 EC-7 关闭不得关闭审查庭（I1）。
5. **不改 `.trae/rules/`、根级 `AGENTS.md`**：本支线只规划落盘；拨动开关规则语义如需入 rules/AGENTS，属 f23/f25 范畴，本支线只提接口。
6. **不重复实现拨动机制**：两处拨动必须复用同一组件/控制器（I7）；三态档位是同一组件的状态位扩展，**出现第二套拨动实现即判不合规**。
7. **指挥档不得绕过设计分叉请示**：指挥模式「自主执行」不等于「无提呈」——**设计意图分叉必须请示人类**（I12）；「决策点集中化」不等于「沉默跳过」，未裁决项必须显式登记（I13）。
8. **指挥档不得削 GN-004**：与疯狂档同——指挥档 `review_court_active` 必须为 true（I12）。

## 九、验收

- **支线门槛**：f26-C1~C9 全满足（§三）。
- **人类活测**：档位×启闭**六组合**不改代码切换 + 自压缩在指挥/疯狂暴露、贤者隐藏 + 狂奔下 GN-004 在岗 + **指挥档自主执行/设计分叉请示/关键节点汇报/决策集中**（**机械化仅为前置闸门，人类活测为终审**）。坐签见 checklist §二。
- **失败回退锚点**：**回退"透传档"现状（U7 未启用）**（逐 WP 回退见 topology §十）。
- **测试计划**：必须双通道（见 tasks.md §三 / checklist §三）。

## 十、风险与降级

| 风险 | 缓解 |
|---|---|
| U7 `permission_default`/`auto_continue`/`review_court_active` 等字段在现行 U3 无对位实现（S3 缺口） | 先刺探确认对位；确认缺口即 L3 上报（不越 S5 补）；必要时降级为"档位仅影响已有 EC-7 门 + 默认裁决" |
| 疯狂档 EC-7 关闭被误读为治理关闭 | I1 硬约束 + f26-C3 独立证据（审查庭在岗可观测） |
| 启闭拨动导致会话分叉（上下文丢失） | f26-C5 上下文保持判据 + 与 f14 会话层抽象对齐 |
| cherry 渲染层多支线文件争用 | 上游 topology §6.3 文件所有权图 + 占位避让；f30 收敛段兜底 |
| 触核的风险（compact 暴露） | 设计上不触核；只经 U0 边界；如需触核即重评 |
| f26「启闭（madoka 层开关）」被误当作 U7 第二轴（行动/工作台）实现 | §四 显式登记轴差异；启闭 = madoka 层开关（§〇.1/§〇.3），非 U7 preset、不写入 U7 schema；WP0 判据核查 |
| 指挥档「自主执行」被误用为绕过设计分叉请示 | I12 硬约束 + f26-C9 提示词段断言（设计分叉请示）+ 人类活测 |
| 指挥档「决策点集中」被误读为「沉默跳过/隐瞒未决」 | I13 硬约束：集中 ≠ 不请示；未裁决项显式登记 + f26-C9 断言 |
| 三态 UI 破坏 I7（出现第二套拨动） | WP4 同一过渡控制器仅扩展状态位 + 静态断言无第二套实现 |
| 指挥档与贤者/疯狂语义边界模糊 | f26-C9 三档映射矩阵（权限/EC-7/续跑/审查庭/自压缩/行为纪律逐列）+ 人类活测坐签 |
| 指挥档 s0601 契约变更被跳过 | WP0 强制 s0601 MINOR + [V] V3；未走时 `public/` 指纹不变（f26-C8） |
| 仪式膨胀 | 工作包数控制在 10；测试按 WP 自带 + 收口合并，不每点跑全量 |

## 十一、重开条件

| 触发 | 动作 |
|---|---|
| 人类对支线拆分/整体性裁决变化 | 重算拓扑与波次（本支线内部重排） |
| U7 契约需变更（V3 判定 s0601） | 重评 WP1/WP2 与其余 WP 的接口 |
| 依赖误判暴露（如 f28 compact 接口未就绪） | 重评 WP3 与 B3 批次 |
| cherry 文件所有权与实况不符 | 重评 topology 冲突图与 B3 宽度 |
| 外部漂移（核 compact API 变更） | 只改 U0 边界 + 重评 WP3 |
| `modules/模块3` 串行令牌被 f28 抢占 | 重评 WP2 时序（令牌先到先得） |
| 指挥档 s0601 被拒或需扩更多字段 | 重评 WP0/WP1/WP9 与 f26-C9；指挥档语义可能降级为「提示词层 + 现有两档复用」并记未闭合 |
| f25 规划体系未就绪（WP9 接口依赖） | WP9 降级为纯提示词段（不接 f25），拓扑纪律以 `rules-7 §十一` 文本为准；记未闭合 |

## 十二、GN-004 审查记录

- T1（本 spec 计划审查）：**T1 已执行 = 警示放行（无 HARD）**（主线程拉起，2026-10-15；记录见 `note.md §三「审查记录（T1）」`）——F2/F5a/F5b + [V] 拉起责任（流程）SOFT 已按 note §九 v2 修正就地处理。
- T1（v5 复审，2026-10-16）：**已执行 = 警示放行（无 HARD）**——v5 语义重构（madoka 抽象对齐）后就地复审；对照物 = 本支线五档（v5）；记录见 note §三。
- T2（关键检查点审查）：[执行中逐次填充]
- T3（本支线交付前审查）：**2026-11-03 首轮 = 阻断（BLOCKED）**——收口包含 4 处过 claim / 2 处检查点与锚点冲突 / 1 项回填声明未成立；`task_id = ses_e5e4e9bb6ffeavmeCms8LXx0cV`。已按 P0-1~P0-6 修正收口包与四锚；**复审（2026-11-03）= 警示放行（CAUTION-PASS）**，`task_id = ses_e5e449450ffescmjI30QaLJ057`；无正式 SOFT_BLOCK，1 项条件性 SB-A 候选 = C4 口径来源（Q12）；P1-1~P1-10 已按 rev.3 处置。详见 `test_reports/f26/closeout_package.md §八`。

## 十三、交接状态（三段结构）

> **历史快照（规划期）**：本节为 v7 前口径；**现行三值以 §十四 为准**，不得据本节判“全部未开始”。

- (1) **工程过程**：S5 总规划 v4（9 支）→ 支线 f26 立项 → 读上游四锚 + 方法论 §4.6/§4.7/§4.8 + 08 教训 §六/§七 → 刺探源材料（备忘点 1/3、U7 契约、模块3 madoka、cherry 渲染）→ 产出本四锚 + note → **v5 语义重构（madoka 抽象对齐，2026-10-16）**：重定义 madoka 抽象层（§〇.1）+ 构成清单（§〇.2）+ 开关架构（§〇.3），层级模型替换「正交」，启闭=madoka 层开关（同步本支线五档）→ **v6 指挥模式档位增补（2026-11-01，人类裁决）**：新增第三档「指挥档」+ I12/I13 + f26-C9 + WP9（10 WP，波次 2+2+5+1）+ s0601 契约路径；同步五档。
- (2) **交接状态**：**未闭合**（规划期；WP0~WP9 全部「未开始」；下一断面 = WP0 契约冻结核查（**含指挥档 s0601**）+ [V] V3 门）。三值标记：`未闭合`。
- (3) **最终结果**：规划期产出五档（本目录 5 文件）；**v6 指挥模式档位增补已落**（2026-11-01）→ **v7 P1 落锚已闭**（C9 豁免/解重、命名统一、WP4/WP6 写面与回退对齐实况、车道归属 W1-MODE；2026-11-01 人类授权就地执行）；实现产物为零；验证结论待执行期填充。

## 十四、收口截面（2026-11-03 · append-only）

> **性质**：执行期收口准备截面；不改判据数值、I 条款、WP 数/波次/独立集。**唯一判据面 = `test_reports/f26/closeout_package.md`**（本节为摘要，冲突时以收口包 + 证据原文为准）。

- **判据三值**：`已闭合` = **C1 / C6**；**C4 = 条件闭合（口径 A 待 Q12 追认）**；`未闭合（拆条/部分）` = **C2**（切换/幂等成立；chat 态档位不生效子句当前不可判定）、**C5**（UI 相位面成立；eureka 独有能力面不可达未成立，承载 WP7）、**C8 / C9**（部分）；`未闭合` = **C3**（`review_court_active` 为恒真回显，不构成在岗证据）、**C7**（双通道未全绿）。
- **工作包三值**：`已闭合` = **WP0 / WP1 / WP3 / WP5 / WP6**；**WP4 = 叶交付已产出 / 组级未闭合**；`未闭合` = **WP2 / WP7 / WP8 / WP9**。
- **检查点**：**CP0 = 已闭合**；**CP1 = 已闭合（附条件 Q9：两条 V3 治理快照 awaiting_human 待撤销）**；**CP2 = 未闭合（就位；WP4 组级未闭合）**；**CP3~CP6 = 未闭合**。
- **C4 口径（“人类裁 A”待 Q12 追认）**：桥能力面 + UI 可见面；模型工具形态 = N/A（核未向模型暴露 compact 工具；v2 HTTP 路由存在，桥映射 summarize）。**缺口**：madness UI 菜单未直接观测；压缩点纪律段仅库级就位（`collect_segments` 无生产调用方）；**设计档原写“人类口径待裁”**。
- **C5 证据措辞**：相位链为**集合**（`f26_live.py` 用 `sorted(set(...))`，JSON 不证明时间顺序）；上下文为“会话/消息仍在”（`sessions=1/msgs=2`），**未证明序列连续**。
- **契约指纹**：f26 自有 3 文件与 `wp0_contract/post_sha256.json` 逐字节一致；`public/schema/CHANGELOG.md` 已由 **f37 CH-HSG-1/CH-HSG-2/旧扁平删除**授权追加（57344B / `E692FD99…`），**非 f26 未授权改动**。`wp8_rollback/` 不存在，整体回退未做。
- **GN-004**：首轮（2026-11-03）= **阻断**（`ses_e5e4e9bb6ffeavmeCms8LXx0cV`）；复审（2026-11-03）= **警示放行 / CAUTION-PASS**（`ses_e5e449450ffescmjI30QaLJ057`；无正式 SOFT_BLOCK，1 项条件性 SB-A 候选 = C4 口径来源未证）；第三轮 P1 验证（2026-11-03）= **CAUTION-PASS**（`ses_e5e38ced1ffeDPTjtwtz0tHBRT`；P1-1~P1-10 全 PASS）。P1-1~P1-10 已按 rev.3 处置；回执 = `test_reports/f26/gn004_closeout_result.md`。
- **结论**：**f26 支线整体未闭合，不可整支呈人类签收 / 坐签①**；可呈人类 = 已闭合子面确认（C1/C6 无条件；C4 条件）+ 闸门包 Q1–Q15 + 残余三值登记。
- **下一断面**：人类裁 Q1–Q15 → 按裁追加批（C3 live / WP7 范围 / WP9 注入 / C7 聚合 / C8 回退 / 品牌残留归属 / C2 chat / auto_continue / V3 快照）→ GN-004 复审 → 坐签①。

## 十五、MDLT 补齐批（2026-11-04 · append-only）

> 人类 2026-11-03 明确：f26 未做严格 MDLT。本批以真实 dev（offset 25）+ 真实提示词注入补齐；证据 = `test_reports/f26/w1/mdlt_20261103/`（README + JSON + 红先证/自检 + 清理）。
- **C3 = 已闭合**：狂奔档（bridge `狂奔档 active=true`）下注入 GN-004 提示词 → `governance_submit` → `dispatch_started(agent=GN-004, child=ses_e5d9f72c6ffexWQQnlVs8oHLVe)` → `execution_succeeded` 结论=`通过`；U1 4 条落账。**不再以 `review_court_active` 恒真字段作在岗证据。**
- **C2 chat 子句 = 已闭合（行为面）**：chatbox 注入回合 `u1_delta=0 / kernel_delta=0 / 无 error`；桥全局 `active=true` 仅配置回显，不进入 chat 路径。
- **C5 = 未闭合**：`governance_submit` 不可达 + secret 未泄露，但 chat 态 `[data-f25-plan-entry]` 仍可见=1 → 能力面未完全不可达（WP7 待补）。
- **C9 = 当前不可判定（结构根因）**：指挥档真实回合 `task` 委派 2 次、`question` 0 次；核侧检索“指挥模式行为纪律”命中 0 → `collect_segments` 无生产调用方，WP9 段未装配，行为不可归因。
- **本批不代签**：C2 整体、C5、C9 的最终三值由主线程/GN-004 复核；C7 聚合口径不变。

## 十六、「做干净」叶（2026-11-04 · append-only）

> **证据** = `test_reports/f26/w1/clean_20261103/{README.md,gate_package.md,probe_c5_c9_c2.json,probe_chat_entries.json,summary.json,cleanup.json}`。装置 = offset 26 / dev-26（vite 5199 / cdp 9359 / api 23359）；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未启动；按 PID 精确清理 PASS。

- **C2 = 已闭合**：六组合 `matrix 6/6` + `verdict=green` + negative control 有区分力；`f26_live.json` 三档 UI↔桥回读逐档一致；`test_u7_mode_runtime.py` **10 passed/1 skipped**（含 `test_repeated_apply_is_idempotent`）；MDLT chat 回合 `u1_delta=0 / kernel_session_delta=0 / kernel_message_delta=0 / 无 error`。**边界**：chat/* 桥 `active=true` = 配置回显，不进入 chatbox 路径。
- **C5 = 未闭合（闸门包）**：chat 态 `[data-f25-plan-entry]=1` / `[data-f25-align-entry]=1`（`madokaEnabled=false`、`modeTool=0`、URL `#/`）；渲染点 = `TabContainer.tsx` **L293–L311**，属 **§4.2.1 G 组 f25**，f26 无写权。最小补丁 = `{madokaEnabled && (<两个入口/>)}`；需 f25 区段令牌 + 协同通告。见 `gate_package.md §一`。
- **C9 = 未闭合（闸门包）**：段库可用（`collect_segments("指挥档")`=703 / 常规=0 / 狂奔+compaction=299），**生产调用方 0**；核 `agent.eureka.prompt` 2915 字符**不含纪律段**。唯一装配点 = `cherry/src/main/services/OpenCodeKernelManager.ts` **L362–L441（prompt L379）**，**不在 §4.2.1 任何写面**。推荐方案 B（模块0 sink + bridge apply-mode 写段/reload + cherry 单行 `{file:}` 追加）；需人类批准该单行写面。见 `gate_package.md §二`。
- **本叶改代码 = 零**：仅写 `test_reports/f26/w1/clean_20261103/**` + 本锚点状态段 + `current-note.md` + 人类活测表 H-02 增量 + offset 登记。

## 十七、C5 收口：f25 入口 madoka 门控（2026-11-04 · append-only）

> **证据** = `test_reports/f26/w1/c5_f25_entry_gate_20261104/{diff_vs_pre.patch,c5_gate_mdlt.json,red_first_selfcheck.json,vitest_tiers.txt,cleanup.json}`。变更档 = `.trae/documents/20261104_模块0_f26C5规划入口madoka门控.md`。装置 = offset 25 / dev-25；共享核 4096(25096) / 桥 8770(14112) 未重启；人类 Cherry 23333 未触。

- **C5 = 已闭合**：`TabContainer.tsx` 入口渲染区段由无条件改为 `madokaEnabled` 门控（仅改该区段；新增 selector + 条件包裹）。chat 态 `plan/align` total/visible = **0/0/0/0**（reload 后仍 0/0）；eureka 态保持 **1/1**，规划入口点击可注入（`kongming-spec-forge`）。改前 SHA256 `C5A76533…A57B3` → 改后 `004B4A82…40D50`。
- **回归**：f25 H2 入口可点击（注入不自动发送）；f26 三档 `useToggleTransition` / `permissionModeTool.tier` / `madokaSwitch.wp6` = **28 tests passed**（通道 A），eureka 态 mode tool 在场。
- **红先证/自检**：两跑制全绿（RED 喂改前基线 → AssertionError；GREEN 喂本次 → 通过）；reload/DOM/注入三类器械自检全绿。
- **边界**：仅 `TabContainer.tsx` 一处改动；未触 `MadokaSwitch`、未改 `public/`、未 git 提交；§十六 C5 行保留为修复前历史。C9 仍待写面裁决。


## §十七 C9 指挥档纪律段装配接线（2026-11-04，人类单行授权）

- **做到哪了**：人类 2026-11-03 授权 `OpenCodeKernelManager.ts:362-441` 最小单行（prompt 末尾追加 `{file:...active.md}`）+ 模块0 sink。已落：新增 `u0_prompt_segment_sink.py`（原子写/空段/seed）；`u0_http_bridge.py::_handle_apply_mode` 写段并 `reload_config_light`；cherry prompt 追加单行；空 seed 入仓。
- **为什么**：C9 结构根因是段库无生产调用方；只在模块0 加库函数是第二个假闭合，必须把段接到 eureka 真实系统提示装配链。
- **结果（三值）**：**C9 = 已闭合（机器面）**。指挥档 `agent.eureka.prompt` 3619 字符含「指挥模式行为纪律」「委派逐项攻坚」；贤者/疯狂档 2917 字符不含；真实 eureka 回合（assistant `C9-CMD-1793740-OK`）在指挥档下完成。
- **证据** = `test_reports/f26/w1/c9_prompt_wire_20261104/`（`diff.patch` / `three_tier_prompt.json` / `red_first_selfcheck.json` / `ui_command_round.json` / `ui_tier_regression.json` / `c3_gn004_spotcheck.json` / `prompt_evidence.json` / `cleanup*`）。变更档 = `.trae/documents/20261104_模块0_f26C9指挥档纪律段装配接线.md`。
- **残余/注意**：共享桥 8770（PID 14112）仍为旧进程（本任务禁止重启）——新 sink 仅在私有桥 28770（新码）验证；生产 8770 需协同窗口受控重启后档位切换才会自动写段。dev-26 无 syncable provider 时 ensureReady 不因 prompt 变更自动 reload（既有行为，不在授权范围）；该缺口由档位端点 reload 覆盖。共享核 4096(25096)/桥 8770(14112)/人类 Cherry 23333(26436) owner 全程不变；未 git 提交、未改 `public/`。


## §十八、MDLT v2 生产复跑：C3 / C9 / C2-chat（2026-11-04 · append-only）

- **背景**：`test_reports/mdlt_v2_20261104/retro_audit.md` 将 f26 C3 / C9 / C2-chat 列为「需重跑」（缺完整前置门 / 全局 watchdog / 四值）。
- **执行**：dev-36（offset 36；5209 / 9369 / 23369）；共享核 4096(25096) + 共享桥 **8770(23416，新码)** attach 只读；人类 Cherry 23333(26436) 未触；preflight **PASS**。
- **结论**：

| 案件 | 四值 | 关键机判 |
|---|---|---|
| C3 狂奔档 GN-004 | **PASS** | UI `data-eureka-tier=madness` + 桥 `狂奔档 active=true`；真实 `governance_submit`；`dispatch_started.agent=GN-004`（child `ses_e5a21490bffeQZpk5rcazhd77u`）+ **execution_succeeded**；child stop；132.5s（DUT >120s 登记） |
| C9 指挥档 | **PASS** | 三档 UI↔桥一致；command prompt 3619 含 `指挥模式行为纪律`/`委派逐项攻坚`；sage/madness 2917 不含；真实 command 回合 nonce 入核；恢复 sage clean |
| C2 chat 子句 | **BLOCKED**（chat_provider_401） | chat 回合真实发生；`u1_delta=0` / kernel session+message delta=0 / 无 submission；但 chatbox 默认助手 provider 401（fresh dev-36 userData 无 Cherry key），`no_error` 不可满足 |

- **前置门**：`test_reports/mdlt_v2_20261104/f25f26_rerun/preflight.json` PASS。
- **红先证 / 自检**：6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true。
- **不代签**：C2 全句是否以「治理子句成立 + provider BLOCKED」闭合、C7 聚合、f26 整体三值由主线程 / GN-004 复核。

## 十九、F3-A（UI 唯一模式通道）索引（2026-11-08 · append-only）

> 变更档 / 测试计划 = `.trae/documents/20261108_模块0_F3UI唯一模式通道与测试计划.md`（含 §八 A–M 收口）；四锚证据面 = `checklist.md §十八~§二十一`；闸门包 = `test_reports/f26/f3_ui_only_20261107/gate_package.md`。

- **F3-A 定位**：UI 拨动 = 唯一模式调整通道；机器令牌；不弹窗；每次切换（含逆向）写最简审计。桥侧令牌门 + append-only 审计；主进程读令牌经 IPC 应用；渲染层不持令牌、不直接 fetch 模式端点。
- **A–M 收口（机器面 + 受控 live）**：C 重启持久化/回放、D 令牌轮换 ACL、E 段写纳入回滚、F UI gate、G B2 oracle 本 submission 化、H live 反事实、I green2 D-T2 登记、J adapter 四值/typecheck/agentTier、K cleanup/审计 instance、L 文档；证据 = `test_reports/f26/f3_ui_only_20261107/mdlt_r3/**` + `channel_a*/adapter_*`。
- **残余（闸门包；2026-11-08 收口更正）**：旧表述「共享桥 8770 未重启（dev-47/dev-48 在飞，未获协同窗口）」已更正——dev-47/48 registry 行在 04:52 时并非全 FREE：**dev-47（f24gb W6-G1d2）04:43 领用 / 04:55 释放（残留 vite 24232 / electron 11140）、dev-45（f34 W5-L5c）04:46 领用**；`5678` 属 dev-47 残留监听，不属 dev-45；人类 Cherry 23333 在跑。8770 **已精确 PID 受控重启 `11180→12960`**（`closeout_final/8770_restart.json`，02:29:28，早于上述 claim），只读+负面复核 PASS（`closeout_final/8770_verify/**`）；闸门包历史 = `mdlt_r3/8770_coordination.md`。
- **public live 单次授权**：仅 `public/config_template/_f3a_contract_live_probe.json`，测试后删除；pre/post SHA = `186b40f3…d0a0`（7 文件），mid SHA = `df75441d…2e5fc`（8 文件、仅 +探针）；收口独立复算 = `closeout_final/contract_rollback_verify.json`。

## 二十、W2-C 静态实施/材料（2026-11-08 · append-only）

> 完整 = `ledger/w2c_static_brief.md`；Q1 包 = `ledger/s0601_q1_semantic_separation.md`；品牌清点 = `ledger/w2c_brand_inventory.md`。

- **Q1 四表面语义分离**：s0601 MINOR 包已备（U7 schema 1.1.0→1.2.0 / pyi 1.1.0→1.2.0 / presets 1.0.0→1.1.0 加 `decision_source`+`human_approval_required`；U1 方案 A 沿用 `source=规则引擎`+`【疯狂档预授权】`；U3 增字段/访问器并由编排消费；prompt 增「预授权≠人类批准」）。**public 零改动，待 Geass/人类。**
- **Q2/Q8 C5**：全能力文本替换草案已给（关 eureka=关 Madoka=一切 eureka 特有面关掉；UI/机制/核能力），判据按 WP7 43 项逐项双向覆盖；**不得只做可见面**。WP7 30 项逐项 owner 表已落 brief §二。
- **Q5a/Q5b**：可感知品牌残留 10 实例/4 类（未清，阻塞签收）；代码面 best-effort 登记；载波名/接口字面只读校验零差异（静态 PASS）。
- **Q6**：`f26-s-cluster-generalization` 空目录已删除（留痕 `.trae/documents/20261108_模块0_f26空目录删除与W2C静态包.md`）。
- **Q7a/Q10**：Q7a 共同意图命中 Q10（整体优先/分段仅当更利进度）→ 沿用不另立。
- **Q9/V3**：2 快照仍 `awaiting_human`，人类 Cherry 操作，实体字节不变。
- **Q13**：根 deepseek key 存在（40/72 字符，已 redact）；MDLT preflight 只判 kernel provider，未判/未配 chatbox provider → 401；重测前置已给。
- **Q14**：`auto_continue` 无运行时消费方；本支线接线设计 + 双通道/红队已给（未实现/未跑）。
- **Q15**：live current-note 已净化（101 行），`536-542` 段不存在 → 不臆造，登记「无可重写段」。
- **状态**：本波静态，不宣称任何闭合；未跑 live、未写 public/current-note/DECISION_SHEET。

## 二十一、W4-M1 madoka 实现（2026-11-08 · append-only）

> 完整 = `ledger/w4m1_impl_brief.md`；Q1 public patch = `ledger/patches/public_u7_semantic_separation.patch.md`；叶 task_id = `ses_e48a5e0f5ffe1FWVyWfHzAQ5UV`（模块7）/ `ses_e48a5c74cffedZQgqZ0orClypD`（prompt+patch）。**本波不跑 live、不改 public/current-note、不写 cherry。**

- **WP1 启闭状态机**：新增 `模块3/madoka_state.py`（单一状态源 / 幂等 / 审计 / 上下文保持 / chat 态档位不生效 / 43 项能力门） + `模块0/u0_madoka_gate.py` + 桥 `GET/POST /api/madoka/state`。
- **WP2 自压缩/上下文**：`compaction_available` 组合 madoka 门（chat 恒 False）；`context_preserved` 供启闭连续性断言。
- **WP3/5/9 Q1 四表面**：U7 仅出 patch（schema/pyi/presets 1.2.0/1.2.0/1.1.0）；U1 方案 A（`【疯狂档预授权】` 常量化，不改 schema）；U3 视图/编排消费 `decision_source` / `human_approval_required`；prompt 两段加「人类批准 / 预授权（≠人类批准）」。
- **WP6 UI 能力面**：桥 43 项能力快照 + U0 后端门控（治理/压缩/续跑/审查庭）；**cherry 主进程/核/渲染 30 项仍 open（无写权）→ C5 不成立**。
- **WP7 auto_continue（Q14）**：`u0_governance_consumer._maybe_auto_continue` 直接接线（仅 `execution_succeeded`；单 submission 1 次 / 会话 ≤3 / chat 0；不绕过 EC-7）。
- **证据**：`test_reports/f26/w4m1/{wp1_wp3_green,wp1_wp3_red,wp1_u7,q1_prompt,u0_green,u0_red,u0_regression,u0_routes}`（F40；GREEN PASS，RED 预期 FAIL）。
- **状态**：代码级静态实现；**未宣称 Q1/Q14/C1–C9/f26 闭合**；残余 R1–R9 见 brief §九。

## 二十二、W4-M1b WP7 剩余 30 项门控（2026-11-08 · append-only）

> 完整 = `ledger/w4m1b_wp7_brief.md`。**本波不跑 live、不改 public/current-note、不碰 CodeToolsService.run()/claudecode/23333。**

- **30 项分类**：`已实现（静态）` = `bridge-checkpoint-prompt` / `self-compaction-discipline` / `command-mode-discipline` / `empty-model-exemption` + 桥面承载 `u0-bridge-spawn`（桥面）/`blackbox-capability`（桥面）/`u6-signal-gateway`（桥面）；`已实现未接` = `kernel-ensureready` / `bridge-watchdog`；`实现原语·接线依赖 token` = kernel 配置 10 项（`kernel-agent-config` / 三族 registration+prompt / `madoka-permission-compile` / `eureka-system-prompt`）；`依赖 token` = 余 11–12 项（cherry 主进程未列名写面）；`依赖 public` = **0**；`依赖核源码` = **0**。
- **新增**：`模块0/u0_madoka_capability_gate.py`（bridge 面门控收敛点）；`模块3/madoka_compiler.chatbox_projection` / `apply_chatbox_config` + `--chatbox-apply`（**不自动挂 production-apply**，防共享核跨实例剥离）。
- **接线**：`u0_http_bridge` checkpoint/submit/blackbox×4/hsg×2 → chat 503 `madoka_inactive`；`summarize` 改 `_madoka_gate.compaction_available`（外层×档位组合门）；apply_mode/set_madoka_state/replay 的 active 段按 `segment_mode_for_write`（chat 写空段）；`config/agent.ts` `resolveAgentTypeOptions`/`isAgentModelOptional` + `AgentModal` 门控。
- **证据**：`test_reports/f26/w4m1b/{wp7_backend_green,wp7_backend_red,wp7_backend_regression,wp7_renderer_green,wp7_renderer_red}`（F40；GREEN PASS / RED 预期 FAIL；回归 137 passed）。
- **状态**：代码级静态实现；**C5 仍未闭合**（余 23 项依赖主进程/核配置写面 + live 逐项遍历）；**未宣称 C5/C1–C9/f26 闭合/坐签①**。

## 二十三、W4-M1c C5 剩余 23 项门控（2026-11-08 · append-only）

> 完整 = `ledger/w4m1c_c5_brief.md`；变更档 = `.trae/documents/20261108_模块0_f26W4M1c_C5剩余门控实现.md`；cherry 写面扩张 = `s5-finalization/cherry-write-surface.md` N 组。**本波不跑 live、不改 public/current-note、不碰 CodeToolsService.run()/claudecode/23333。**

- **23 项处理**：门控已落 4（`eureka-agent-routing` 路由 / `eureka-agent-service` invoke / `multi-instance` / `self-iteration-instance` spawn）；SI 核投影 9（`kernel-agent-config` / 三族 registration+prompt / `madoka-permission-compile` / `eureka-system-prompt`，共享 = BLOCKED 跨实例）；结构门控 1（`kernel-ensureready`）；传递门控 5（`ide-capability` / `delegation-forest` / `u6-signal-part` / `kernel-mirror-session` / `dev-only-entry`）；设计豁免 4（`a3-boundary` 全局安全 / `cwd-anchor` 共享 cwd / `topic-position-left` 布局默认 / `bridge-watchdog` 共享桥）。
- **新增门控读取面**：`cherry/src/main/services/madokaActivity.ts`（per-instance 内存覆盖（UI 切换即写）> env > 显式 per-instance 状态文件 > 默认 true；**默认不读工程级共享状态文件**，避免多实例互相污染）。
- **启闭 UI↔后端同步**（补 R6）：`useMadokaMode` → IPC `eureka:set-madoka-enabled` → `EurekaModeControlService`（读令牌）→ `POST /api/madoka/state`。
- **共享核安全**：`OpenCodeKernelManager` 仅在**自迭代实例**（per-instance 配置）剥离 `agent.eureka` + 三族并跳过 `--production-apply`；共享/baseline 全局配置不动（§4.15）。
- **证据**：`test_reports/f26/w4m1c/{unit_green_r1536,unit_red_r1536,spawn_regression_r1536,modecontrol_regression_r1536,renderer_regression_r1536}`（F40；GREEN PASS / RED 预期 FAIL）；`typecheck_node_r1536` / `sessionmsg_regression_r1536` = **BLOCKED(resource)**（>1536，不得再高）。
- **状态**：代码级静态门控；**C5 未闭合**（live 逐项遍历 + 共享核实例隔离前置）；**未宣称 C5/C1–C9/f26 闭合/坐签①**。

