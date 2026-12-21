# f30 品牌与表现层统一 · 结构面（topology.md）——Eureka Agent

> **委派与审查口径**：本文件中的 `parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → opencode `general`；`general` 可并行、可嵌套（`task` 权限 allow，`subagent_depth` 已启用）；不得据此断言「无 Task 工具」或「不能嵌套」。子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接。

> **锚位**：f30 四锚「结构面」。**定位**：承载 f30 的**工作图 / 工作包级点级矩阵 / 冲突图 / 最大独立集 / 调度设计 / 逐工作包委派 brief**。读者 = 调度者（主线程）、GN-004。**技术设计与批次台账不混入本文件。**
> **层级纪律**：S5 上游是**上层抽象级**（可波次化）；**f30 是中层语义级「整体方案」支线，必须工作包化**（`03_*.md §六/§七`）——不得复述上游波次。
> **修订记录 v1（2026-10-15）**：初版。**依据**：`s5-finalization/topology.md` §一/§四/§5.3/§九；`02_*.md §4.6/4.7/4.8`；`03_*.md §六/§七`；备忘 4/10/12/13/14/15。
> **人类裁决登记（本支线）**：V5 品牌身份定稿（承接 S5）/ V5b 视觉基线定稿（新登记）/ V5c 侧边栏切除判定（新登记）。**均待人类裁决。**
> **统一写法（2026-10-16）**：按 `s5-finalization/_统一写法规范.md` v1 就地归一本文件（15 节结构 / §一 mermaid / 〇 支线定位 / 术语 / EARS）；语义不变，详见 §十四。

---

## 〇、支线定位（一个「整体方案」）

f30 = **一个「整体方案」支线**——**品牌与表现层统一**。**为何不可再拆**：品牌身份（身份串 / logo / 资源 / 更新源 / 文案 / 侧边栏）与视觉观感（基线 / 动效 / 兜底）同处 **cherry 表现层**，对**同一批对象**（品牌面 + 观感面）交叉收口；且两段共享 `build/**`、i18n、`cherry dev 实例` 等写面/装置——**拆成多条支线会导致共享面重复争用**。故本单元是**一条支线**，内部再分**两阶段**（品牌段 Stage B〔W1〕/ 视觉收敛段 Stage V〔全部 UI 支线之后〕，见 §一），**不拆成多条支线**。

---

## 一、工作图总览（含委派拓扑图）

- **根（主线程）**：f30 品牌与表现层统一——一个「整体方案」（闭包单元）。
- **中层（两阶段）**：**品牌段 Stage B（W1）** = B1–B6；**视觉收敛段 Stage V（全部 UI 支线之后）** = V1–V3。
- **工作包（单点交付单元）**：**9 个**（B1–B6 / V1–V3），每个 = 最小可独立闭合交付单元。
- **前置门（人类裁决）**：V5（品牌身份定稿）/ V5b（视觉基线定稿）/ V5c（侧边栏切除判定）——独立于工作包、先行。

```mermaid
flowchart TD
  ROOT["f30 root（品牌与表现层统一）= 一个整体方案"]

  subgraph SB["品牌段 Stage B（W1）"]
    B1["B1 品牌身份落地"]
    B2["B2 logo 设计定稿 ［V］V5"]
    B3["B3 品牌资源置换"]
    B4["B4 自动更新源铲除"]
    B5["B5 cherry 文案清理"]
    B6["B6 侧边栏统一切除 ［V］V5c"]
  end
  subgraph SV["视觉收敛段 Stage V（全部 UI 支线之后）"]
    V1["V1 视觉基线梳理 ［V］V5b"]
    V2["V2 动效一致性统一"]
    V3["V3 兜底收敛"]
  end

  ROOT --> B1
  ROOT --> B2
  ROOT --> B4
  ROOT --> B5
  ROOT --> B6
  B2 --> B3
  ROOT --> V1
  V1 --> V2
  V2 --> V3
  B6 --> V1
```

> **图例**：**实线 = 严格依赖边**（`B2→B3`、`V1→V2`）+ **阶段串行**（品牌段→视觉收敛段，经 `B6→V1` 表示，依据 I8）；**共享写面串行边**（`B1—B4`、`B4—B5`、`B4—B6`、`B5—B6`）与**共享装置调度边**（cherry dev 实例）**不入图**，仅在 §六 承载。`［V］` = 价值判断节点。

**拟委派树清单**（保留原 ASCII 树为清单）：
```
f30（支线=整体方案，闭包单元）
├─ 品牌段（Stage B）—— 主线委派
│   ├─ [P1] B1 ‖ B2 ‖ B6(非i18n)      ← 最大独立集 {B2,B1,B6}
│   ├─ [P2] B3（待B2） ‖ B4(非i18n)   ← 分时 electron-builder.yml
│   ├─ [P3] 令牌序 B4→B5→B6 (i18n 段)
│   └─ [嵌套前序] B5 的脚本子任务=委派 D2（R0→R1）；B6 的刺探子任务=委派 D1（R0）
└─ 视觉收敛段（Stage V，全部 UI 支线之后）
    ├─ V1（V5b 人类门）
    ├─ V2
    └─ V3（兜底；[嵌套] 内嵌「UI 支线交界逐项核对」子任务）
```

### 1.1 内部两阶段（各拆并行委派 + 嵌套）

- **品牌段（Stage B，W1）**：B1–B6。**并行委派**：B1‖B2‖B6（独立集，见 §五）；B3 依赖 B2；B4/B5 受 i18n/electron-builder 令牌串行（见 §六）。
- **视觉收敛段（Stage V，全部 UI 支线之后）**：V1→V2→V3（串行为主，含嵌套：V3 兜底覆盖 V2 与 UI 支线交界）。
- **嵌套**：B5 的嵌套子任务「残留扫描脚本编写」= **独立前序委派 D2（R0→R1 先行备妥，见 tasks §一）**；V3 可内嵌「UI 支线交界清单逐项核对」子任务（各子任务仍为工作包级，不越级到「整个阶段」）。

---

## 二、从交付物反推拆点（§4.6 四步）

> **不从工作流正推**（禁用「身份→logo→清理…」式话题清单）。先从 spec §五 闭合判据出发列**可交付产出**，再闭合检验、粒度双界、标注冲突面。

| 候选交付物（来自 spec §五） | 闭包检验（能否写出独立闭合判据） | 粒度 | → 工作包 |
|---|---|---|---|
| 身份字符串全集落地（名/描述/作者/homepage/appId/可执行名/协议/窗口标题/托盘） | ✅ 静态断言 + 启动观察 | 单上下文可完成 | **B1 品牌身份落地** |
| eureka logo 定稿（矢量源 + 派生规范） | ✅ 人类裁决（V5） | 设计单元 | **B2 logo 设计定稿** |
| 品牌资源置换（icons/ico/icns/png/tray/欢迎/关于） | ✅ 资源对照 + 启动观察 | 依赖 B2 | **B3 品牌资源置换** |
| 自动更新源关闭（无外部指向/无检查/无入口） | ✅ 静态断言 + 网络观测 | 单上下文 | **B4 自动更新源铲除** |
| i18n+组件中 cherry 文案/链接/反馈清理 | ✅ 残留扫描清单 + i18n 校验 | 单上下文 | **B5 cherry 文案清理** |
| 「智能体」侧边栏处理结论 + 落地 | ✅ 判定（V5c）+ DOM 观察 | 单上下文（含刺探） | **B6 侧边栏统一切除** |
| 视觉一致基线（色/距/动效令牌清单） | ✅ 人类整体决策（V5b） | 设计/梳理单元 | **V1 视觉基线梳理** |
| 动效一致性（呼吸三点对齐/点色） | ✅ reload 观测（computed style/截图） | 单上下文 | **V2 动效一致性统一** |
| UI 支线产出与既有观感兜底收口 | ✅ 一致清单闭合 + 人类坐签 | 单上下文（跨支线交界） | **V3 兜底收敛** |

**良构点五标准核对**：9 工作包均 ①有独立闭合判据 ②产出可交付 ③写面单一或明确声明 ④上下文可隔离 ⑤粒度在 [L_min, S] 内。

---

## 三、点级矩阵（工作包级 · 六列）

> 列 = 写面〔文件/函数/区段〕· 装置 · 依赖 · 验证批次 · 上下文 · **独立闭合判据**。

| 工作包 | 写面（文件/区段） | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| **B1 品牌身份落地** | `cherry-studio-v1.9/package.json`（name/description/author/homepage/desktopName）; `electron-builder.yml`（appId/productName/executableName/protocols/win.executableName/linux.desktop/nsis 引用）; `src/renderer/src/config/env.ts::APP_NAME`; **`packages/shared/config/constant.ts::APP_NAME`**; **主进程身份串（`src/main/index.ts` crashReporter companyName/productName + `commandLine` class/name + `setAppUserModelId`；`src/main/services/ProtocolClient.ts` 协议名 `CHERRY_STUDIO_PROTOCOL`/desktop 文件名）**; **窗口标题载体 `src/renderer/index.html <title>`（另 miniWindow/selection 窗）** | — | V5 | VA-1 静态 | 可隔离 | 当对全工程身份字符串做静态断言，全部应等于「Eureka Agent」且无 cherry 指向（白名单除外），以便按白名单逐条复算；当运行 typecheck，应通过 |
| **B2 logo 设计定稿** | `build/brand/`（新增矢量源+派生规范，新增文件） | — | V5（人类） | 无（设计裁决） | 可隔离 | 当人类完成 V5 裁决，应产出「应用名 + logo 定稿获批」记录，以便作为 B3 的逻辑输入复算 |
| **B3 品牌资源置换** | `build/icons/{16,24,32,48,64,128,256,512,1024}.png`; `build/icon.png/.ico/.icns`; `build/logo.png`; `build/tray_icon{,_light,_dark}.png`; 渲染层欢迎页/关于页品牌图 | cherry dev 实例 | B2 | VA-1 静态 + VB-1 视觉 | 可隔离 | 当对照 `build/**` 资源与启动观测，应无 cherry logo 残留（资源对照/视觉），且启动图标/托盘为 eureka |
| **B4 自动更新源铲除** | `src/main/services/AppUpdater.ts`（checkForUpdates/构造器）; `electron-builder.yml`（publish 区）; `ConfigManager` autoUpdate 默认; 更新 UI 入口/文案（i18n，经 i18n 令牌） | cherry dev 实例 + 网络观测 | B1（共享 electron-builder.yml） | VA-1 静态 + VB-2 网络 | 可隔离 | 当启动应用并做网络观测，应无更新检查网络请求、无更新入口，且 `AppUpdater` 默认禁用 |
| **B5 cherry 文案清理** | `src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json`; **`src/renderer/src/i18n/translate/*.json`（9 语言机翻，经 `i18n/index.ts` 加载、含 cherry 文案）**; 渲染层硬编码组件（WelcomePage/ObsidianExportDialog/NewApiPage 等）; 反馈/帮助链接 | 残留扫描脚本 | —（受 i18n 令牌） | VA-1 静态 + VA-1b i18n校验 | 可隔离 | 当运行残留扫描脚本 grep，清单应逐项闭合（依白名单），以便逐项复算 |
| **B6 侧边栏统一切除** | 渲染层 nav/route（`components/app/Navbar*`、home 侧栏）; `pages/**` 入口; i18n `sidebar_title`（经 i18n 令牌） | cherry dev 实例 | 刺探 + V5c | VA-1 静态 + VB-1 DOM | 可隔离 | 当渲染层做 DOM 观测，应有「智能体」冗余入口消失且 eureka 会话入口完整（V5c 判定 + DOM） |
| **V1 视觉基线梳理** | 视觉基线文档（f30 目录内）; theme/color tokens（`assets/styles/*`） | — | V5b（人类）+ UI 支线落地 | 无（人类裁决） | 可隔离 | 当人类完成 V5b 裁决，应产出「视觉一致基线（色/距/动效）获批」记录 |
| **V2 动效一致性统一** | `src/renderer/src/assets/styles/animation.css`（animation-pulse 等）; 使用处（ChatBubble/AgentWorkingIndicator 等呼吸点组件） | cherry dev 实例 | V1 | VA-1 静态 + VB-1 视觉 | 可隔离 | 当 reload 渲染层，呼吸三点应对齐正文左边框且点色一致（computed style/截图） |
| **V3 兜底收敛** | 渲染层跨支线交界处（f25–f29 产出与既有 UI 的不一致点） | cherry dev 实例 | V1/V2 + f25–f29 | VB-1 视觉 + VB-3 全观感 | 可隔离（仅消费 UI 支线产出） | 当收口全部 UI 支线产出，一致清单应闭合，且人类观感坐签⑤在案 |

---

## 四、冲突图（工作包级 · 边型四分类）

### 4.1 支线内冲突边

| 边 | 涉及 | 边型 | 依据 |
|---|---|---|---|
| B1—B4 | B1,B4 | **串行边（共享写面）** | 同写 `electron-builder.yml`（B1 品牌区 / B4 publish 区）——同文件写面，须串行或分时 |
| B4—B5 | B4,B5 | **串行边（共享写面）** | 同写 i18n（更新文案 vs 品牌文案） |
| B4—B6 | B4,B6 | **串行边（共享写面）** | 同写 i18n（更新入口文案 vs `sidebar_title`） |
| B5—B6 | B5,B6 | **串行边（共享写面）** | 同写 i18n + 渲染层 |
| B2—B3 | B2,B3 | **严格依赖（串行）** | B3 置换须以 B2 定稿 logo 为逻辑输入（K ∉ Fold） |
| B1—B6 | B1,B6 | 并行（无冲突） | 写面不相交（根级配置 vs 渲染层 nav） |
| B2—B1/B6 | B2,· | 并行（无冲突） | B2 = 新增设计资源文件，与根级/渲染层写面不相交 |
| B4/B5/B6—B3 | ·,B3 | 并行（无冲突） | build 资源 vs 源码/i18n 不相交 |
| B1–B6 装置 | 全体 | **调度边（共享装置）** | 共享 cherry dev 实例（启动观察）——令牌/错峰（§六） |
| V1—V2 | V1,V2 | 串行边（严格依赖） | V2 落地须以 V1 基线为逻辑输入 |
| V2—V3 | V2,V3 | 串行边（共享写面） | 同写渲染层动效/样式 |
| B段—V段 | 全体 B, 全体 V | **阶段串行边** | I8：视觉收敛段须晚于全部 UI 支线，且晚于品牌段 |

### 4.2 跨支线冲突边（f30 ↔ UI 支线，承接 S5 topology §5.3）

| 边 | 涉及 | 边型 | 依据 |
|---|---|---|---|
| B6—f27 | B6, f27 | **调度边（共享写面）** | 同波 W1，同触 `AgentNavbar`/`pages/agents`（§5.3 争用点）→ 占位避让 |
| B5—f25/f26/f28 | B段, UI 支线 | **波次分离** | i18n 争用：f25/f26/f28 在 W2，f30 品牌段在 W1 → 波次错开 |
| V段—f25–f29 | V段, UI 支线 | **串行边（收敛）** | 收敛段是跨 UI 支线兜底，必须在其后（I8） |
| B3—f26 | B3, f26 | 观察 | f26 若也触图标/渲染层需占位避让（低风险） |

---

## 五、最大独立集（MIS）+ 宽度声明

> 按 §四.1 边分类重算；独立集 = 同一批次两两无冲突（写面不相交＋无严格依赖＋装置可共存或已调度）。

**品牌段（Stage B）**：
- 冲突子图：{B1—B4, B4—B5, B4—B6, B5—B6}；B3 依赖 B2。（B1 不写 i18n，故无 `B1—B5` 边）
- 去掉 B3（须待 B2）后，候选 = {B1,B2,B4,B5,B6}
- **最大独立集 = {B2, B1, B6}**（size 3）：B2—B1 无冲突、B2—B6 无冲突、B1—B6 无冲突。
  - 校验：加入 B4 → B1—B4/B4—B6 冲突；加入 B5 → B5—B6 冲突。故 size 3 为最大。

**视觉收敛段（Stage V）**：{V1,V2,V3} 全串行（V1→V2→V3），**最大独立集 = {V1}**（size 1，其余依序）。

**结论**：品牌段真实并行宽度 = 3（B2/B1/B6），**非「写面自独占⇒全并行」伪并行**（B1–B6 间有真实共享写面：B1/B4 共享 `electron-builder.yml`；B4/B5/B6 共享 i18n）。

---

## 六、调度设计

| 共享面/装置 | 工作包 | 调度设计 |
|---|---|---|
| `electron-builder.yml` | B1, B4 | **分时**：先 B1（品牌区）→ 再 B4（publish 区）；同文件不并发 |
| i18n `locales/*.json` | B4, B5, B6 | **串行令牌（i18n 令牌）**：获令牌者独占 i18n 编辑；未获令牌者先做非 i18n 写面（如 B4 的 `AppUpdater.ts`、B6 的 nav 组件），待令牌再改 i18n（B1 身份串不写 i18n，不占令牌） |
| cherry dev 实例 | B3, B4, B6, V2, V3 | **错峰/令牌**：按 `AGENTS.md §4.15` offset 领用；实例串行启动；证据批合并（一次启动多断言） |
| cherry 渲染层 nav | B6 ↔ f27(W1) | **占位避让**：同波不改同一 nav 文件区段；跨支线协同通告（§4.15） |
| 品牌资源 `build/**` | B3 | B2→B3 串行；B3 独占 build 品牌区 |
| 渲染层动效/样式 | V2, V3 | V1→V2→V3 串行；V 段整体排到 UI 支线后 |

**排程（主线程）**：
1. **Round 0（裁决）**：V5（B1/B2 前置）/ B6 刺探 + V5c。→ 人类门。
2. **Round 1（并行宽度 3）**：`B1 ‖ B2 ‖ B6-非i18n部分`（B6 的 i18n 待令牌）。
3. **Round 2**：`B3（待 B2）‖ B4-非i18n部分`；随后 i18n 令牌依次给 B4→B5→B6。
4. **Round 3**：B5（文案清理；扫描脚本=委派 D2，已于 R0→R1 备妥）→ 收尾 B4/B6 的 i18n。
5. **UI 支线全部落地后** → **Round 4**：V1（V5b 人类门）→ V2 → V3。

---

## 七、委派结构与深度（准入三问 + 深度自定）

> S5 层不固定委派深度，本支线自定；两阶段（Stage B / Stage V）各设「段」组织位，准入三问逐段过。

**树级准入（§4.8 准入三问）**：B/V 段各设「段」组织位——闭包检验=各段有独立闭合判据（品牌段=C-B/C-BR/C-U/C-T/C-S；收敛段=C-V）✅；接口检验=B段→V段的接口窄（渲染层观感输入）✅；净收益=段级调度（i18n 令牌、UI 支线后置）省主线程注意力 ✅。**无空壳层**（段有独立调度/闭合职责，非纯转发）。

**深度**：f30（根）→ 两阶段（Stage B / Stage V）→ 工作包（9），最深 3 层；B5/V3 内部允许按需嵌套子任务（仍为工作包级，不越级到「整个阶段」）。

---

## 八、逐工作包委派就绪 brief（+ 回退点 + 证据落点）

> 每包给出「委派就绪三准绳」（干净任务 / 隔离上下文 / 明确判据）+ 回退点 + 证据落点。**无此 brief 不得委派。**

### B1 品牌身份落地
- **边界**：只改身份字符串，不改 logo 资源（B3）、不改更新逻辑（B4）。**身份串全集含** `packages/shared/config/constant.ts::APP_NAME`、主进程身份串（`src/main/index.ts` crashReporter/commandLine/AppUserModelId、`src/main/services/ProtocolClient.ts` 协议名）、窗口标题载体 `src/renderer/index.html <title>`（另 miniWindow/selection 窗）。
- **接口**：产出=身份字符串全集；依赖=V5（人类）；消费=B3/B4/V3。
- **判据**：C-B（静态断言白名单 + typecheck）。
- **禁区**：不改 `CodeToolsService.ts::run()`；不新建品牌语义；不碰 `public/`。
- **回退点**：cherry 原身份字符串。**证据落点**：`test_reports/f30/b1_identity/`。

### B2 logo 设计定稿
- **边界**：只产设计源文件与派生规范，**不做置换**（置换=B3）。
- **接口**：依赖=V5（人类裁决）；消费=B3。
- **判据**：V5 裁决记录（应用名 + logo 定稿获批）。
- **禁区**：不自行拍板观感（I5）。
- **回退点**：cherry logo。**证据落点**：`test_reports/f30/b2_logo/`（含裁决记录）。

### B3 品牌资源置换
- **边界**：只置换 `build/**` 品牌资源与渲染层品牌图；不改文案（B5）。
- **接口**：依赖=B2；装置=cherry dev。
- **判据**：C-BR（资源对照 + 启动图标/托盘为 eureka）。
- **禁区**：不删构建脚本（before/afterPack 等）。
- **回退点**：cherry 原图标族。**证据落点**：`test_reports/f30/b3_assets/`。

### B4 自动更新源铲除
- **边界**：只关更新（源/检查/入口）；i18n 更新文案经令牌改。
- **接口**：依赖=B1（分时 electron-builder.yml）；装置=cherry dev + 网络观测。
- **判据**：C-U（无检查网络请求 + 无入口 + AppUpdater 默认禁用）。
- **禁区**：不触碰 update 之外的 `ConfigManager` 语义。
- **回退点**：cherry 更新源。**证据落点**：`test_reports/f30/b4_updater/`。

### B5 cherry 文案清理
- **边界**：i18n 三主 locale（zh-cn/en-us/zh-tw）+ `i18n/translate/*.json`（9 语言机翻）+ 组件硬编码的品牌文案/反馈链接/UI 说明；不含结构改造（B6）。
- **接口**：产出=清理清单闭合；受 i18n 令牌。
- **判据**：C-T（残留扫描清单 + i18n 校验）。
- **禁区**：不误删非品牌通用文案（白名单须人审）；不改功能逻辑。
- **回退点**：cherry 原文案。**证据落点**：`test_reports/f30/b5_copy/`。

### B6 侧边栏统一切除
- **边界**：只处理「智能体」冗余侧边栏；确保 eureka 会话入口完整。
- **接口**：依赖=刺探 + V5c；与 f27 占位避让。
- **判据**：C-S（V5c 判定 + DOM 无冗余入口）。
- **禁区**：不得误切 eureka 自身会话/委派入口；`CodeToolsService.ts::run()` 禁区。
- **回退点**：cherry 侧边栏原样。**证据落点**：`test_reports/f30/b6_sidebar/`。

### V1 视觉基线梳理
- **边界**：只产基线（色/距/动效令牌清单）；不改具体组件（V2/V3）。
- **接口**：依赖=V5b（人类）+ UI 支线落地；消费=V2/V3。
- **判据**：V5b 裁决。
- **回退点**：cherry 现状观感。**证据落点**：`test_reports/f30/v1_baseline/`。

### V2 动效一致性统一
- **边界**：只统一动效（呼吸三点对齐/点色）；不改文案/布局结构。
- **接口**：依赖=V1；装置=cherry dev。
- **判据**：C-V（reload computed style/截图：三点对齐 + 点色一致）。
- **回退点**：cherry 原 `animation.css`。**证据落点**：`test_reports/f30/v2_motion/`。

### V3 兜底收敛
- **边界**：只收口 UI 支线产出与既有 UI 的不一致；不改各支线功能。
- **接口**：依赖=V1/V2 + f25–f29。
- **判据**：C-V（一致清单闭合 + 人类坐签⑤）。
- **回退点**：各 UI 支线产出原样。**证据落点**：`test_reports/f30/v3_converge/`。

---

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| f30 → S5 总门 | 品牌身份/资源/更新/文案/侧边栏/视觉一致（C-B/C-BR/C-U/C-T/C-S/C-V） | S5 上游四锚 | cherry 表现层 |
| f30 → 各 UI 支线 | 品牌兜底（收敛段） | f25–f29 渲染层产出 | cherry 渲染层 |
| f30 ← S5 V5 | 品牌身份裁决 | 人类 | — |
| f30 ↔ f27（W1） | 侧边栏处理 | — | `AgentNavbar`/`pages/agents` |
| f30 ↔「品牌资产」 | logo/图标 | 人类（B2） | `build/**` |

---

## 十、失败回退锚点

| 工作包 | 回退锚点 |
|---|---|
| B1 | cherry 原身份字符串 |
| B2 | cherry logo |
| B3 | cherry 原图标族 |
| B4 | cherry 更新源 |
| B5 | cherry 原文案 |
| B6 | cherry 侧边栏原样 |
| V1 | cherry 现状观感 |
| V2 | cherry 原 `animation.css` |
| V3 | 各 UI 支线产出原样 |
| **支线级** | **cherry 原样**（S5 topology §九 f30 行） |

---

## 十一、树级自检 A–F

- **A 结构完整**：A1 判据↔工作包双向覆盖（C-B↔B1…C-V↔V1/V2/V3，见 checklist §一）✅；A2 六列填满 ✅；A3 边标型+依据 ✅。
- **B 并行合理性**：B1 独立集逐对复算（{B2,B1,B6} 两两无冲突）✅；B2 每条串行边给出「并行坏在哪」（同写 i18n/electron-builder.yml）✅；B3 逐点扫未归因串行 ✅；B4 独立集取最大（加入 B4/B5 均触冲突，size 3 为最大）✅。
- **C 调度**：C1 共享面均有调度（i18n 令牌/electron-builder 分时/dev 错峰/占位避让）✅；C2 验证批次合并（一次 dev 启动多断言）✅。
- **D 可复算**：D1 矩阵→冲突图→独立集重算一致 ✅；D2 假设清单（§十二）✅。
- **E 风险**：E1 回退点（§十）✅；E2 重开条件（§十三）✅。
- **F 树级**：F1 段级准入证据 ✅；F2 接口表 ✅；F3 工作包=单点工作包 ✅；F4 无空壳层 ✅；F5 净收益 ✅；F6 共享面调度 ✅。
- **通过标准**：A–F 全过 + 无「未归因」→ 可提交 T1。

---

## 十二、假设清单（推断项不得用于合并/拆分）

**已验证**：cherry v1.9.13 `package.json`（name=CherryStudio/author/homepage 指向 cherry）；`electron-builder.yml`（appId=com.kangfenmao.CherryStudio/productName=Cherry Studio/protocols=cherrystudio/publish=releases.cherry-ai.com）；`build/icons/` 16–1024 + icon.ico/icns + logo.png + tray*；`AppUpdater.ts` 用 electron-updater 且 `checkForUpdates`；`env.ts::APP_NAME='Cherry Studio'`；i18n locales = zh-cn/en-us/zh-tw，含「欢迎使用 Cherry Studio」「sidebar_title=智能体」；`animation.css` 呼吸点 `--pulse-color` 自定义。

**已验证（v3 补记，N1/N2/N3/N4）**：`packages/shared/config/constant.ts::APP_NAME='Cherry Studio'`（被 `AppUpdater.ts`/`AnalyticsService.ts` 消费）；`src/renderer/index.html <title>=Cherry Studio`；`src/main/index.ts` crashReporter `{companyName:'CherryHQ', productName:'CherryStudio'}` + `commandLine` `class/name='CherryStudio'` + `setAppUserModelId('com.kangfenmao.CherryStudio')`；`src/main/services/ProtocolClient.ts` `CHERRY_STUDIO_PROTOCOL='cherrystudio'`（含 `cherrystudio-url-handler.desktop`/`Name=Cherry Studio`）；`i18n/index.ts` 运行时加载 12 locale（`locales/*` 3 主 + `translate/*` 9 机翻，机翻含 cherry 文案）。

**推断（待刺探/裁决，不得据此合并/拆分）**：
- B6「智能体」侧边栏与 eureka 会话入口的**边界**（是否可完整切除）——**须刺探 + V5c**。
- 视觉不一致点的**完整清单**（备忘 10 仅举呼吸三点对齐/点色例）——**须 V1 梳理**。
- 品牌残留白名单（哪些 cherry 字样属合理保留，如开源署名）——**须人审**。
- cherry 更新源是否还有第二入口（设置页/关于页）——**须 B4 刺探**。
- f26 是否触 `build/**` 图标（影响 B3 占位）——低风险观察。

---

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| 人类对 V5/V5b/V5c 裁决与本 spec 假设不符 | 重评 B1/B2/V1/B6 与排程 |
| 刺探暴露「智能体」侧边栏与 eureka 入口强耦合 | 重评 B6（可能升级为独立设计） |
| UI 支线（f25–f29）落地形态与 §5.3 所有权图不符 | 重评 V 段收敛范围与占位避让 |
| cherry 渲染层写面与 f27 实况冲突 | 重评 §六 占位避让与 W1 排程 |
| 外部漂移（cherry 基底升级 / electron-updater 变更） | 重评 B4 与回退锚点 |
| **f30 写面扩张至 cherry 本体 与 `AGENTS.md §4.2`「本体零改动」张力（N5）** | **待人类裁决**：确认 §4.2 定向改造清单之外的表现层写面授权（承接 spec §五 授权来源 F4）；**未裁决前 B 段不落地**；**不实际改 `AGENTS.md`** |

---

## 十四、变更区（append-only · 原文保真）

> 变更须留三样：**变更日志 / 影响面 / 回退点**（先写后改）。不覆写已闭合结论。

- v1（2026-10-15）：初版——9 工作包（B1–B6 / V1–V3）、六列矩阵、冲突图、独立集（品牌段 size 3）、调度设计、逐工作包 brief、两阶段委派树、自检 A–F、假设清单、重开条件。
- v2（2026-10-15）：F1 修正——B1 身份串确认落 `package.json`/`env.ts`/窗口标题（**不写 i18n**）：删 `B1—B5` 边、§五 i18n 令牌组移除 B1（→ B4/B5/B6）、§3.2 改「B5—f25/f26/f28」；独立集 `{B2,B1,B6}` **size 3 复算成立**（`B1—B4` 边因 `electron-builder.yml` 确有交集而保留）。F5 修正——B5 扫描脚本时点统一为**委派 D2（R0→R1 前序）**（§一.1/§五 Round 3/§七一致）。
- v3（2026-10-15）：GN-004 v2 复审=警示放行（F1 HARD 已真修复）；就地修正残留覆盖漏——N1（§二/§六 B1 写面纳入 `packages/shared/config/constant.ts::APP_NAME`）；N2（§二/§六 B5 写面纳入 `i18n/translate/*.json` 9 语言机翻）；N3（B1 窗口标题载体校正为 `src/renderer/index.html <title>`）；N4（补记主进程身份串 `src/main/index.ts`/`ProtocolClient.ts`）；N5（§十二 记写面 vs `AGENTS.md §4.2` 张力，待人类裁决）。
- **v4（2026-10-16）· 结构统一（append-only 留痕）**：
  - **变更日志**：按 `s5-finalization/_统一写法规范.md` v1 就地归一——① 15 节结构/顺序重排（**内容块整体搬移，不重写文字**）；② §一 补 **mermaid 委派拓扑图**（原 §七 委派树**前移**至 §一，ASCII 保留为「拟委派树清单」）；③ 补「〇 支线定位」节（原文缺）；④ 术语按规范 §三 统一（`工作包` 收敛叶层称呼等）；⑤「独立闭合判据」列 **EARS 化**（判定强度/数值/文件名照抄，如 size 3、③⑤、`build/**` 等不变）；⑥ 节号引用同步（冲突图→§四 / 独立集→§五 / 调度→§六 / 委派→§七 / brief→§八 / 回退→§十 / 自检→§十一 / 假设→§十二 / 重开→§十三）。
  - **影响面**：**仅本文件**；**语义不变**——工作包集合（9 = B1–B6 / V1–V3）、独立集（品牌段 `{B2,B1,B6}` **size 3**、收敛段 `{V1}`）、冲突边（§4.1 十二条内 + §4.2 跨支线四条）、**两阶段 B/V** 划分逐条保持。
  - **回退点**：本次结构统一前原文 = 上文 v1–v3 条目所述内容 + 文首「修订记录 v1」（本文件为 append-only，未覆写任何已闭合结论）。
- **v5（2026-10-21）· H1 终裁登记（append-only）**：
  - **变更日志**：H1 人类终裁 = f30 批准闭合；品牌资产归档至 `modules/模块11_品牌资产/`（B2 final + B3 tray，24 资产 + 4 文档）；U15 ⑥~⑪ 落实；残余 ⑨ 另批 / ⑪ f26 W2 / V1–V3 未启动。
  - **影响面**：**仅状态登记**；工作包集合、冲突图、独立集、调度、brief、回退点**均不变**（结构面未变）。
  - **回退点**：本次登记前原文 = 上文 v1–v4；本文件 append-only，未覆写已闭合结论。
