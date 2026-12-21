# f30 品牌与表现层统一 · 定形面（spec.md）——Eureka Agent

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：本文件是支线 f30 的**四锚「定形面」**（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md），另有 `note.md` 承载长程接力。
> **定位**：承载 f30 的**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、GN-004。**组织方案落 topology.md，批次/台账落 tasks.md，不混入本文件。**
> **spec 层级**：**中层语义级支线 spec（一条「整体方案」）**（依 `03_S5规划优质实践记录.md §七.2`）——主题=**品牌与表现层统一**，内部下探至**工作包级/逐次委派级**（§六 落地深化标准），非上层波次复述。
> **生命周期**：基线（少变）；变更走 append 区。
> **上游**：`.trae/specs/s5-finalization/`（四锚，尤其 topology §一/§三 f30 行、§6.3 文件所有权图）。**与 S5 上游四锚一致是本 spec 的硬约束。**
> **依据**：`人类S5前备忘笔记.md` 点 4/10/12/13/14/15；`02_S5_Spec方法论建设总纲.md`（§4.6/§4.7/§4.8）；`03_S5规划优质实践记录.md`（§六/§七）；`AGENTS.md`（§4.2 参考资产边界 / §4.13 双通道 / §4.15 多开纪律）；源材料 `cherry-studio-v1.9/package.json`、`electron-builder.yml`、`build/icons/*`、`src/main/services/AppUpdater.ts`、`src/renderer/src/i18n/locales/*`、`src/renderer/src/assets/styles/animation.css`。
> **修订记录 v1（2026-10-15）**：初版——工作包级拓扑（品牌段 B1–B6 + 视觉收敛段 V1–V3）。
> **修订记录 v2（2026-10-15）**：GN-004 T1 首轮=阻断（HARD），就地修正 F1–F6：F1（B1 不写 i18n，产出1/产出4 载体归属校正 + 授权来源 F4 注一笔）；F2/F3/F5/F6 见 checklist.md / tasks.md / topology.md 对应修订。
> **修订记录 v3（2026-10-15）**：GN-004 v2 复审=警示放行（F1 HARD 已真修复），就地修正残留 3 SOFT 覆盖漏 + 观察项：N1（B1 写面/扫描纳入 `packages/shared/**`）；N2（C-T 范围纳入 `i18n/translate/*.json`）；N3（窗口标题载体校正为 `src/renderer/index.html <title>`）；N4/O1/O2（补记其它进程身份串 + 措辞 + B2 工作包级闭合信号注明）；N5（写面 vs `AGENTS.md §4.2` 张力记入重开条件/待人类裁决）。
> **修订记录 v4（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（上游 s5 topology f30 行 §一/§三、文件所有权图 §6.3、回退 §十；点级矩阵 §三 / 冲突图 §4.1 / 独立集 §五 / 调度 §六 / 重开 §十三）；**本节号同步含他锚引用**（同批改 tasks/checklist/note 三锚）。
> **修订记录 v5（2026-10-17，R0 启动与裁决批）**：§十 补 GN-004 T2（裁决批材料审查 = 警示放行，`ses_eb66d93afffeBzIM4Jz3a64Sxk`，观察 O1~O6）；§十一 (2) 同步 R0 启动状态（D1/D2 完成）；(3) 尾节号校正（⑦→§⑤）。仅改本支线目录。
> **修订记录 v6（2026-10-17，[V] 裁决落实）**：§五 N5 补裁决结果（**U9 已授权**，按 §五 写面清单；§4.2 登记走 s5 P4 链路）；§十一 (2) 同步（V5/V5c 已裁、U9 授权、R1 解冻）。仅改本支线目录。
> **修订记录 v7（2026-10-21，H1 终裁与品牌资产归档批）**：H1 人类终裁 = f30 批准闭合；新增产出 8（品牌资产归档模块 `modules/模块11_品牌资产/`，24 项资产 + README/LEGAL/MANIFEST/AGENTS）；U15 推荐包落实（⑥/⑧ 保留、⑦ 声明落盘、⑨ 另批、⑩ i18n 排序修复、⑪ 转 f26 W2）；残余 = ⑨ / ⑪ / V1–V3 未启动。仅改 f30 锚点 + 品牌模块 + translate 排序。

---

## 〇、Why

S5 收尾的价值判据之一（S5 spec §一）要求「产品身份为 **Eureka Agent** 而非 cherry」。当前表现层是 cherry-studio-v1.9 基底：应用名、描述、作者、homepage、appId、可执行名、协议 scheme、窗口/托盘、logo/图标族、i18n 文案与反馈链接、自动更新源、以及 cherry 自带「智能体」侧边栏，**均仍指向 cherry**。同时，多处后做/旧做的视觉动效（呼吸三点对齐、点色）未统一（备忘点 10）。f30 的使命是**把表现层的身份与观感收敛为 Eureka Agent，并做全局视觉一致**。

本支线覆盖备忘点：**4（切「智能体」侧边栏）/ 10（全局视觉一致）/ 12（logo）/ 13（铲自动更新源）/ 14（应用身份）/ 15（logo/反馈/ui 说明置换）**。

## 一、目的与价值

- **总目的**：使 eureka 产品的**应用身份 = 「Eureka Agent」**，无 cherry 品牌/更新/冗余入口残留；**全局视觉（动效/配色/对齐）一致**。
- **价值判据**：
  1. 用户启动应用看到的**名称/logo/图标/窗口标题/关于页/欢迎页**均为 Eureka Agent，无 cherry 字样（白名单除外）。
  2. **无任何自动更新源**（不指向 cherry 的发布源，也不自行联网检查更新）——「暂时关闭，没有自动更新源」（备忘 13）。
  3. cherry 自带「智能体」侧边栏**已按判定处理**（切除/统一），eureka 会话入口完整无冗余。
  4. **全局视觉一致**：呼吸/动效对齐基准统一、点色统一、UI 支线产出与既有观感统一——经**人类整体决策**（备忘 10）。

## 二、不变量（基线，少变）

| # | 不变量 |
|---|---|
| I1 | **回退锚点 = cherry 原样**（S5 topology §十 f30 行）：本支线任一工作包失败，回退到该工作包改动前的 cherry 呈现状态，不得半成品合流。 |
| I2 | **不改 `public/`、`.trae/rules/`、`AGENTS.md`、`modules/`**（f30 写面 = cherry 表现层 + 品牌资源 + 根级构建配置，见 §五）。**H1 终裁例外（2026-10-21）**：授权新建 `modules/模块11_品牌资产/` 作为品牌资产唯一归档点（纯资产，不触其他模块）。 |
| I3 | **不碰 cherry spawn 路径**：禁止触碰 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `run()`（L950 起）（AGENTS.md §4.2）。 |
| I4 | **产品身份终值为「Eureka Agent」**（承接 S5 spec §三 C6）；身份字符串替换需**全谱清点**（禁用「零引用即可」推断，同 S5 反面教训）。 |
| I5 | **视觉一致以人类整体决策为准**（备忘 10）——LLM 不得自行拍板观感；[V] 门先于落地。 |
| I6 | **双通道闸门**：本支线测试计划必含通道 A（过饱和机械化）+ 通道 B（MDLT/UI 级机测），全绿才进人类活测（AGENTS.md §4.10/§4.13）。 |
| I7 | **多开并行纪律**：涉及 cherry dev 实例的验证须遵 AGENTS.md §4.15（offset 领用 + 资源护栏 + 通道协同）；跨支线共享 cherry 渲染层写面须占位避让。 |
| I8 | **视觉收敛段必须晚于全部 UI 支线**（f25/f26/f27/f28/f29 落地后）——本支线内部「品牌段 → 视觉收敛段」两阶段，收敛段是**跨 UI 支线的兜底统一**(S5 topology §6.3)。 |

### 2.1 f30 级 [V] 价值判断节点（双重闸门：GN-004 独立审查 + 人类裁决，rules-0 §四-5）

> 本组 [V] 为**支线内部新登记**（除 V5 承接上游），须在开工前呈人类裁决登记。

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| **V5** | 品牌身份定稿（应用名 + logo） | 品牌段落地前（W1） | 承接 S5 spec §2.2 V5；覆盖工作包 **B1/B2** |
| **V5b** | 视觉一致基线定稿 | 视觉收敛段落地前 | 备忘 10「让我整体决策一下」；覆盖工作包 **V1** |
| **V5c** | 「智能体」侧边栏切除判定 | B6 落地前 | 备忘 4「判断下…是不是已可完整切掉」——架构/形态取舍 |

> ⚠️ **subagent 上下文提示**：本报文撰写时处于支线 spec 上下文；[V] 闸门（GN-004 拉起 + AskUserQuestion）**必须由主线程执行**（rules-0 §四-8.0）。[V] 节点属越级 / 人类裁决点：执行者可在自身委派范围内自行发起 GN-004 审查；越级闭合须返回闸门包 → 上级裁决，不得越级自行宣称闭合。

## 三、闭合判据（支线总门条件）

> **判据与工作包同构**：每条支线判据至少映射一个工作包；每个工作包至少承载一条判据（**例外：B2 为 V5 前置、不承载独立支线判据，其裁决并入 V5 记录**）（详见 checklist.md §一 双向覆盖）。逐工作包的独立闭合信号见 topology.md §三 第六列与 checklist.md §二。

| # | 支线级闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| **C-B** | **应用身份 = 「Eureka Agent」**：全工程身份字符串（应用名/描述/作者/homepage/appId/可执行名/协议/窗口标题/托盘）无 cherry 指向（白名单除外）——**覆盖含 `packages/shared/config/constant.ts::APP_NAME` + 主进程身份串（crashReporter/commandLine/AppUserModelId/协议名）；窗口标题载体 = `src/renderer/index.html <title>`（另 miniWindow/selection 窗）** | B1 | 静态断言（grep 白名单扫描，含 `packages/shared/**`）+ 启动观察 |
| **C-BR** | **品牌资源无 cherry 残留**：图标族（16–1024/ico/icns/png）、logo、托盘图标、欢迎/关于页品牌图均已置换为 eureka | B3（依赖 B2） | 资源哈希/视觉对照 + 启动观察 |
| **C-U** | **自动更新源铲净**：无外部更新源指向，无更新检查网络请求，无更新入口/弹窗 | B4 | 静态断言 + 启动/网络观测 |
| **C-T** | **cherry 品牌文案/链接/反馈清理闭合**：i18n 三主 locale（zh-cn/en-us/zh-tw）+ **`i18n/translate/*.json`（9 语言机翻）** + 组件硬编码中的 cherry 文案/反馈链接/UI 说明清理，清理清单逐项闭合 | B5 | 残留扫描清单（脚本 grep + 白名单）+ i18n 校验 |
| **C-S** | **「智能体」侧边栏已按判定处理**：冗余入口消失，eureka 会话入口完整 | B6 | 判定记录（V5c）+ 启动观察/DOM |
| **C-V** | **全局视觉一致**：动效对齐基准统一、点色统一、UI 支线产出与既有观感统一——经人类整体决策 | V1/V2/V3 | 视觉基线（V5b）+ reload 观测（computed style/截图）+ 人类观感坐签⑤ |
| **C-EV** | 双通道全绿 + 逐工作包证据齐 + 无未归因项 | 全部 | `test_reports/f30/` + checklist.md |

> **注**：f30 由上游 **C1 泛化承载 + C6 专属**（S5 spec §三）。本 spec 将其细化为上表 7 条，作为 f30 的 T2/T3 测量口径。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | S5 上游四锚（f30 行 / §6.3 所有权图 / §十回退） | `s5-finalization/` | 稳定 | 阻断 |
| 2 | cherry-studio-v1.9 表现层现状 | 参考资产 | 稳定 | 阻断 |
| 3 | 备忘点 4/10/12/13/14/15 | 人类 | 稳定 | 阻断 |
| 4 | **UI 支线落地输入**（f25/f26/f27/f28/f29 的渲染层产出） | 各 UI 支线 | 视觉收敛段启动时稳定 | 收敛段顺延（品牌段不受阻） |
| 5 | 人类品牌/视觉裁决（V5/V5b/V5c） | 人类 | 稳定 | 阻断对应工作包落地 |
| 6 | cherry dev 实例 + offset 领用登记 | `test_reports/instances/OFFSET_REGISTRY.md` | 稳定 | 通道 B 降级（登记理由） |

## 五、输出契约（我产出什么）

**写面边界（f30 可写）**：`cherry-studio-v1.9/` 表现层（`package.json`、`electron-builder.yml` 品牌/更新区、`build/**` 品牌资源、`src/renderer/src/**` 品牌文案/视觉、`src/renderer/src/i18n/locales/**`、`src/renderer/src/i18n/translate/**`、`src/main/services/AppUpdater.ts`、`src/renderer/src/config/env.ts`、`src/renderer/index.html`、`src/main/index.ts`（身份串区）、`src/main/services/ProtocolClient.ts`、`packages/shared/config/constant.ts`）+ `test_reports/f30/` 证据 + `modules/模块11_品牌资产/`（H1 终裁授权，仅品牌资产归档）。
**禁写**：`public/`、`.trae/rules/`、`AGENTS.md`、`modules/`（H1 例外：`modules/模块11_品牌资产/`）、`cherry .../CodeToolsService.ts::run()`（I2/I3）。

> **授权来源（F4）**：上述写面扩张至 **cherry 本体**（`package.json`/`electron-builder.yml`/`src/renderer/**`），**超出 `AGENTS.md §4.2` 枚举清单**（cherry 零改动例外）；其扩张**授权来源 = S5 `topology.md §三` f30 行 + 备忘 12/13/14/15**。

> **归属校正（F1）**：产出 1（品牌身份落地，B1）载体**不含 i18n**（身份串落 `package.json`/`electron-builder.yml`/`env.ts`/窗口标题）；产出 4（cherry 文案/链接/反馈清理，B5）载体**含 i18n**（`i18n/locales/*` + 组件硬编码）。i18n 写面归属 **B4/B5/B6**，B1 不占 i18n 令牌（与 topology §三/§4.1/§五/§六 一致）。

> **写面校正（N1/N3/N4，v3）**：产出 1（身份落地）载体**增补** `packages/shared/config/constant.ts::APP_NAME`（被 `AppUpdater.ts`/`AnalyticsService.ts` 消费）与**主进程身份串**（`src/main/index.ts` crashReporter/commandLine/AppUserModelId、`src/main/services/ProtocolClient.ts` 协议名）；窗口标题载体**校正**为 `src/renderer/index.html <title>`（另 miniWindow/selection 窗）；**均不含 i18n**。
> **写面校正（N2，v3）**：产出 4（文案清理）载体**增补** `src/renderer/src/i18n/translate/*.json`（9 语言**社区机翻**，运行时经 `i18n/index.ts` 加载、含 cherry 文案）——**纳入 C-T 清理范围**（非「仅 3 主 locale」；机翻以主 locale 为真相源同步）。
> **写面 vs `AGENTS.md §4.2` 张力（N5，v3）**：上述写面扩张至 cherry 本体，与该节「本体零改动」存在张力——**记入重开条件（topology §十三 / checklist §五），待人类裁决授权范围，未裁决前 B 段不落地；`AGENTS.md` 不动**。
> **N5 裁决结果（2026-10-17）**：**U9 已授权**（按本表 §五 写面清单）——B 段解冻；`AGENTS.md §4.2` 登记走 s5 P4 增补条文③链路（本 spec 不直写 `AGENTS.md`）。

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | 品牌身份落地 | 终端用户 / S5 总门 | C-B | cherry `package.json`/`electron-builder.yml`/`env.ts`/`packages/shared/config/constant.ts`/主进程身份串（`src/main/index.ts`、`ProtocolClient.ts`）/`src/renderer/index.html <title>`（**不含 i18n**）|
| 2 | eureka logo 体系 + 品牌资源置换 | 终端用户 / S5 总门 | C-BR | `build/icons/*`、`icon.*`、`logo.png`、`tray_*`、渲染层品牌图 |
| 3 | 自动更新源铲除 | 终端用户 | C-U | `AppUpdater.ts`、`electron-builder.yml` publish 区、更新入口 |
| 4 | cherry 文案/链接/反馈清理 | 终端用户 | C-T | i18n 三主 locale + `i18n/translate/*.json`（9 语言机翻） + 组件硬编码 |
| 5 | 「智能体」侧边栏处理 | 终端用户 | C-S | 渲染层 nav/route/pages/i18n |
| 6 | 全局视觉一致收口 | 终端用户 / S5 总门 | C-V | `assets/styles/animation.css` + 渲染层使用处 |
| 7 | 本支线四锚 + note + 证据 | 人类 / GN-004 / 接续者 | 四锚齐 + 双通道 | `.trae/specs/f30-brand-presentation/` + `test_reports/f30/` |
| 8 | 品牌资产归档模块 | 后续消费方 / 人类 | 资产齐全 + MANIFEST 校验 | `modules/模块11_品牌资产/`（f30 B2 final + B3 tray；H1 终裁授权） |

## 六、阶段结构（内部两阶段）

```mermaid
flowchart TD
  B["品牌段（W1，与 f27 同波，占位避让）<br/>B1 身份 · B2 logo · B3 资源 · B4 更新 · B5 文案 · B6 侧边栏"]
  UI["全部 UI 支线落地<br/>f25 / f26 / f27 / f28 / f29"]
  V["视觉收敛段（全部 UI 支线之后）<br/>V1 基线 · V2 动效统一 · V3 兜底收敛"]
  B --> UI --> V
```

- **品牌段**：可独立于 UI 支线启动（写面为品牌资源/根级配置/i18n），与 W1 的 f27 共享 cherry 渲染层需占位避让。
- **视觉收敛段**：**必须晚于全部 UI 支线**（f25–f29），是跨支线渲染层兜底（S5 topology §6.3「f30 收敛段兜底」）。

## 七、[V] 节点（双重闸门）

见 §2.1（V5/V5b/V5c）。**每个 [V] 到达时必须**：① 主线程拉起 GN-004 独立审查；② 独立于 GN-004 结果拉起 AskUserQuestion 人类裁决（[V] 不因 GN-004 通过而免于人类裁决）。

## 八、验收

- **H1 终裁（2026-10-21）**：f30 按人类终裁闭合；品牌段 B1–B6 + R0–R5 证据在案；品牌资产归档模块已落；残余 ⑨/⑪/V1–V3 见 note.md §⑤。
- **阶段门槛**：C-B / C-BR / C-U / C-T / C-S / C-V / C-EV 全满足。（H1 终裁口径：C-V 的 V1–V3 未启动，随终裁归档；不再作为本次闭合阻断。）
- **人类闭合审查（观感坐签⑤，S5 checklist §2.1）**：品牌观感——身份/logo/ui/视觉一致，人类整体决策（备忘 10）。
- **双通道测试**：见 tasks.md §三 / checklist.md §四。f30 为**表现层/品牌类**，通道 B 以 **UI 级机械化操作与断言手法**（启动观察 / screenshot / DOM / computed style / 网络观测）单独收口，**理由**：f30 不驱动 agent 行为链（不涉行为系统），对齐 AGENTS.md §4.13「纯 UI 形态类验证才允许以 UI 手法单独收口」。
- **失败回退锚点**：cherry 原样（逐工作包回退点见 topology.md §十）。

## 九、风险与降级

| 风险 | 缓解 |
|---|---|
| 身份字符串清点不全（漏改描述/作者/homepage/协议/scheme） | 全谱清点清单 + 脚本 grep 白名单扫描（C-B）；红先证证明扫描能红 |
| logo 设计依赖人类审美，易返工 | V5 先定稿再置换（B2→B3）；置换保留可回退 |
| 自动更新铲除不彻底（残留 publish/检查路径） | 静态断言 + 启动网络观测；红灯先证 |
| 视觉收敛段与 UI 支线争用渲染层 | 收敛段严格排到 UI 支线之后（I8）；跨支线占位避让（§4.15 协同） |
| 「智能体」侧边栏语义误判（误删 eureka 入口） | V5c 人类裁决先于 B6 落地；B6 前刺探 |
| 与 f27 同波争用 AgentNavbar | 占位避让 / 错峰（topology.md §六 调度） |

## 十、GN-004 审查记录

- T1（支线 spec 组织审查）：**T1 已执行 = 警示放行**（记录见 `note.md「审查记录（T1）」`）——首轮曾 = 阻断（HARD，F1 冲突图与点级矩阵互斥）→ **已就地修正 F1–F6（v2）**；**v2 复审 = 警示放行**（残留 3 SOFT 覆盖漏 N1–N3 + 观察 N4/N5）→ **已就地修正 N1–N5（v3）**。
- T2（关键检查点）：**裁决批材料审查（W1，2026-10-17）= 警示放行**（`ses_eb66d93afffeBzIM4Jz3a64Sxk`；观察 O1~O6，无 `[SOFT_BLOCK]`）——[V] 双闸门之闸门①（V5/V5c/U9 呈裁材料）。
- T3（交付前）：**未在本批执行**——H1 人类终裁（2026-10-21）直接批准 f30 闭合；残余 ⑨/⑪/V1–V3 见 note.md §⑤。

## 十一、交接状态（三段）

- (0) **H1 终裁（2026-10-21）：已闭合。** 品牌资产归档 `modules/模块11_品牌资产/`；U15 ⑥~⑪ 已落实；残余 = ⑨ 另批 / ⑪ f26 W2 / V1–V3 未启动。
- (1) 工程过程：读 S5 上游四锚 + 教训 §六/§七 + 方法论 §4.6/4.7/4.8 + 备忘 4/10/12/13/14/15 + 源材料（package.json/electron-builder.yml/build/icons/AppUpdater/i18n/animation.css）→ 从交付物反推工作包 → 六列矩阵 → 冲突图 → 最大独立集 → 调度 → 逐工作包 brief → 四锚+note 落盘。
- (2) 交接状态：**H1 前状态（历史，未闭合）**——四锚 + note 已落盘；**GN-004 T1 已执行 = 警示放行**（首轮曾阻断 → F1–F6 已就地修正 v2；v2 复审 → N1–N5 已就地修正 v3）；**R0 已完成（2026-10-17）：D1 刺探（V5c 候选）→ `test_reports/f30/b6_sidebar/`、D2 扫描脚本 → `test_reports/f30/b5_copy/`**；**V5/V5c 已裁决（2026-10-17）：V5 = 应用名「Eureka Agent」批准 + logo 先候选后二次裁决；V5c = A 全切（含硬前置）；U9 = 授权（§五 清单）；V5b 待视觉收敛段**；工作包 B1–B6 / V1–V3 未开始（**R1 解冻**）。
- (3) 最终结果：产出 9 工作包（品牌段 B1–B6 + 视觉收敛段 V1–V3）、冲突图/独立集/调度设计、逐工作包委派 brief、双通道测试计划；本支线判据 7 条（C-B/C-BR/C-U/C-T/C-S/C-V/C-EV）。**H1 终裁后：品牌段 B1–B6 + R0–R5 闭合；品牌资产归档模块落地；残余见 note.md §⑤。**
