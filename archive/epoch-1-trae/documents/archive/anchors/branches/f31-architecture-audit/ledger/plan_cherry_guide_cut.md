# f31 · D2 cherry 新手引导切除案（plan_cherry_guide_cut.md）

> **锚位**：f31「B2 执行批」D2 方案件（依据 = `reconcile_C01.md §九` D2 行、`note.md` 接续③、`tasks.md` 修订记录 v13）。用途 = 定位 + 分档切除方案 +「不碍 MDLT」判据 + 执行就绪度/边界判定。
> **人类原话（逐字，2026-10-18）**：「cherry 的那个引导（就是新agent会有个引导页的那个东西）不光非常不适配，并且非常阻碍 MDLT。那个东西尽早切掉。那个是毫无疑问要切的」。
> **纪律**：本批**只读 + 方案**；未执行任何切除；`cherry-studio-v1.9/` 零写入。写面 = 本档 + `test_reports/f31/guide/**`。执行批次待主线程放行。
> **撰写**：2026-10-19；执行者 = f31 B2 叶（D2）。

## 〇、三段交接

- **(1) 工程过程**：检索 `cherry-studio-v1.9/src/renderer/src/` 与 `packages/`（onboarding / welcome / guide / 新手 / start / empty / placeholder / suggestions）→ 锁定 `pages/onboarding` 全屏引导 → 读 Router / hook / 四个组件 / i18n → 追新实例 userData 与 seed 链路 → 读 MDLT 探针与聊天输入框挂载点 → 读 f30 对 Router.tsx 的邻接改动 → 形成三档方案、判据与边界结论。
- **(2) 交接状态**：定位完成；三档方案完成；判据完成；边界判定 = **边界内可实施（方案 b）**；执行未开始；本档断言脚本 RED/GREEN 在案（`test_reports/f31/guide/assert_d2.py`）。
- **(3) 最终结果**：目标 = `OnboardingPage`（cherry 上游 onboarding 全屏引导，非会话内欢迎卡/推荐卡/分步 tour）；推荐 = 方案 b（Router 移除引导门 + 保留组件文件与 seed 兼容面）；「不碍 MDLT」核心判据 = 新实例首屏 `textarea` 命中 ≥1 + 探针返回 `FILLED`/`ENTER_SENT` + 核侧可检索注入文本；执行前置 = 主线程放行 + 改前快照 + rules-6 变更档 + G-f31-1 覆盖写闸门 + f30 邻接面通告。

## 一、定位结论

### 1.1 形态（结论先行）

**目标 = cherry 上游的 onboarding 全屏引导页**（`pages/onboarding/OnboardingPage`）。它不是会话内欢迎屏、推荐 prompt 卡、分步 tour 或空态页，而是**路由级整页替换**：两步 `welcome → select-model`；右上「跳过引导」；底部隐私勾选；welcome 页含 CherryIN OAuth 登录与其他服务商入口。i18n 直接证据：`onboarding.skip` = 「跳过引导」（`i18n/locales/zh-cn.json:3085`），`onboarding.welcome.title` = 「欢迎使用 Cherry Studio」（`:3096`）。

人类语境的「新 agent 会有个引导页」= **新实例**（多开 / 自迭代 / 脚本直启）使用独立 userData（`start_dev.py:503`），其中无 `onboarding-completed` 键，引导门即成立；仓内已有同一现象的直接注记：`SelfIterationTrigger.tsx:20-22`（「fresh 数据根无 provider 会走 onboarding」）。多开 UI 默认携带 seed（`onboardingCompleted=true`）时不会出现；出现条件 = 未携带 seed / seed 落盘失败 / 脚本直启等（`SpawnInstanceButton.tsx:57`、`EurekaInstanceLauncher.ts:754-770`）。

### 1.2 组件树（file:line）

```text
App.tsx:56-60 PersistGate
└─ Router.tsx:50-102
   ├─ [门] Router.tsx:79-81  !onboardingCompleted → OnboardingPage
   │   └─ pages/onboarding/OnboardingPage.tsx:56-92
   │       ├─ :59 WindowControls
   │       ├─ :63 SkipButton → components/SkipButton.tsx:9-21（「跳过引导」）
   │       ├─ :64 step=welcome → components/WelcomePage.tsx:24-105
   │       │   └─ :66 ProviderPopup → components/ProviderPopup.tsx:6-14
   │       │        └─ ProviderList isOnboarding（settings/ProviderSettings/ProviderList.tsx:47-51,448）
   │       ├─ :65-67 step=select-model → components/SelectModelPage.tsx:15-49
   │       │   └─ :39 ModelSettings
   │       └─ :68-88 privacy Checkbox（enableDataCollection 联动）
   └─ 否则 → HashRouter + Routes + MadokaRuntime（Router.tsx:83-101）
```

抽样代码（每处 ≤5 行）：

```tsx
// Router.tsx:79-81
if (!onboardingCompleted) {
  return <OnboardingPage onComplete={completeOnboarding} />
}
```

```ts
// hooks/useOnboardingState.ts:13-15
const [onboardingCompleted, setOnboardingCompleted] = useState(
  () => localStorage.getItem(ONBOARDING_COMPLETED_KEY) === 'true'
)
```

```tsx
// OnboardingPage.tsx:57
<div className="flex h-screen w-screen flex-col">
```

### 1.3 触发链

1. **新实例 = 独立 userData**：`start_dev.py:480-503`（offset/self-iteration → `test_reports/instances/dev-<N>/userData` 或 `.eureka-self-iteration/.../userData`）；UI 多开由 `EurekaInstanceLauncher.spawnInstance` 准备同目录（`EurekaInstanceLauncher.ts:744-770`）。
2. **本地状态缺省**：引导门读 `localStorage['onboarding-completed'] === 'true'`（`hooks/useOnboardingState.ts:3,13-15`）。全新 userData 无该键 → false。
3. **路由级替换**：`Router.tsx:79-81` 在 HashRouter 之前直接 `return <OnboardingPage onComplete={completeOnboarding}/>` → 不挂任何 route/页面（无 chat/agents/inputbar）。
4. **退出路径**：SkipButton 点击（`OnboardingPage.tsx:63` → `completeOnboarding`，`useOnboardingState.ts:26-29`）或 SelectModelPage「开始使用」（`SelectModelPage.tsx:41-43`）；另 seed 导入会在启动后派发事件闭合门（`init.ts:49-70` → `ConfigSeedService.ts:85-88` → `useOnboardingState.ts:18-24`）。
5. **seed 的可选性**：多开 UI 默认携带 seed，但「不勾 = 不播种（新实例全新引导，旧行为）」（`SpawnInstanceButton.tsx:57`）；落盘失败/结构非法 = fail-open 到全新引导（`EurekaInstanceLauncher.ts:754-770`）；自迭代入口注释明确记录此路径的后果（`SelfIterationTrigger.tsx:20-22`）。

### 1.4 状态门控与 eureka 分支

- **唯一门控 = `onboardingCompleted`**（Router.tsx:79）；Router 无任何 eureka/Madoka 条件。**核侧 agent 类型 = eureka 不参与本判定**——引导门只读 renderer localStorage（`useOnboardingState.ts:13-15`），与 `agent='eureka'` 无关；因此不存在「eureka 模式已隐藏引导」的既有分支。
- **eureka 守卫不在引导期运行**：`MadokaRuntime` 仅挂在门后的两个布局分支（Router.tsx:90,99）——引导页期间 `MadokaRuntime` 的 OFF 守卫/首启落位（`MadokaRuntime.tsx:24-40`）不执行。
- **eureka 侧唯一「跳过」机制 = seed 置位**：`ConfigSeedService.ts:54` 导出恒 true；`:85-88` 写 localStorage + 派发 `SEED_IMPORTED_EVENT`；`init.ts:49-70` 异步导入。该机制只在 seed 被携带时生效，对新实例直启（脚本/未播种）不生效。
- **历史迁移**：`store/migrate.ts:3372-3374` 在迁移 205 时写 true——仅影响已有持久化 profile，不覆盖全新 userData。

### 1.5 它如何阻碍 MDLT（代码证据）

- MDLT 注入协议 = 找 `textarea` → 原生 setter 写值 → `input` 事件 → Enter（`test_reports/bb_fire_session_20260921.py:8-22`；`document.querySelector('textarea')` 在 :9/:18；`NO_TEXTAREA` 在 :10/:19）。
- 引导页期间**不存在 textarea**：`pages/onboarding/**` 内 `textarea|autoFocus|focus(` 命中 = 0（本档 §六 回显）；聊天输入框只在 route 内挂载（`pages/home/Inputbar/components/InputbarCore.tsx:656-670`；agents 侧经 `AgentSessionInputbar.tsx:623-639` 复用同一 `InputbarCore`）。
- **整页覆盖**：`OnboardingPage.tsx:57` `flex h-screen w-screen flex-col`——不是可关闭浮层，而是把整个路由界面替换掉；「跳过引导」只是右上角按钮（`SkipButton.tsx:16`），MDLT 注入协议不点击它。
- **附带副作用**：引导挂载即 `updateDataCollection(true)`（`OnboardingPage.tsx:27-34,52-54`）→ 改写 `enableDataCollection` 配置；切除后随组件不再挂载而消失。

## 二、影响面与依赖

### 2.1 引用者清单（全仓检索）

| # | 引用者 | 引用内容 | 类型 |
|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/Router.tsx:13,17,51,79-81` | `useOnboardingState` + `OnboardingPage` + 门 | 生产 |
| 2 | `.../services/ConfigSeedService.ts:19,54,85-88` | `ONBOARDING_COMPLETED_KEY` / `SEED_IMPORTED_EVENT` | 生产（eureka seed） |
| 3 | `.../init.ts:46-47,49-70` | 注释 + seed 导入调用 | 生产（eureka） |
| 4 | `.../store/migrate.ts:3372-3374` | 写 `onboarding-completed` | 生产（迁移，独立于 hook） |
| 5 | `.../services/__tests__/ConfigSeedService.f21r4b.test.ts:15,123,155,164` | 事件导入 + localStorage 断言 | 测试 |
| 6 | `.../pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx:95,107` | seed 形状 `onboardingCompleted:true` | 测试 |
| 7 | `.../pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx:262,265` | 同上 | 测试 |
| 8 | `.../pages/onboarding/**`（6 文件：`index.ts` + `OnboardingPage.tsx` + 4 components） | 组件本体 | 生产（仅被 Router 引入） |
| 9 | i18n 12 文件（3 locale + 9 translate） | `onboarding.*` 键 | 资源 |

### 2.2 测试影响

- **无 Router/OnboardingPage 渲染测试**：全仓 `*.test.*` 检索命中仅三个 seed 相关测试（ConfigSeedService / SpawnInstanceButton / SelfIterationTrigger），均断言 seed 形状或 localStorage，不渲染引导页。
- 方案 (b) 不改 seed 链路 → 上述三个测试无改动、应全绿。
- 方案 (c) 若删除 hook/seed 标志 → 必须同步改 `ConfigSeedService.ts` + 其测试 + `init.ts` 注释（f21 R4-B 面）→ 测试/回归面扩大。

### 2.3 i18n 影响

- `onboarding` 块存在于 3 个主 locale（`i18n/locales/zh-cn.json:3072-3098`、`zh-tw.json:3062`、`en-us.json:3072`）+ 9 个 translate（`de-de/el-gr/es-es/fr-fr/ja-jp/pt-pt/ro-ro/ru-ru/vi-vn` 各 :3039）= **12 文件**。
- 方案 (b) 保留键（未引用键不构成构建失败；`i18n:check` 只校验键集一致性）；方案 (c) 需删 12 处，且与 f30 B5/B6-i18n（`i18n/translate/*.json` 清理，`tasks.md` D9/D10）**写面相交**。

### 2.4 挂点交集与共用性

- **模块8/9/blackbox 六挂点：无交集**——引导页不在 agents 页周边组件树内，也不在 `@ide-panel` alias/Dock、module9 client、blackboxHost 挂点路径上。
- **与 f30 的交集 = Router.tsx**：f30 D5b（Madoka 开关/守卫）在 `Router.tsx:10,89-90,99` 增加 `MadokaRuntime`（2026-10-18 22:13 落盘，见 §六）；D2 只删 `useOnboardingState`/`OnboardingPage` 相关 4 处（`Router.tsx:13,17,51,79-81`），**不得触碰 83-101 行**。
- **Providers 组件共用**：`ProviderList`/`ProviderSetting` 的 `isOnboarding` prop 只被 `ProviderPopup`（引导页专用）以 true 传入；Providers 设置页默认 false。方案 (b) 保留引导文件 → 不产生死 prop 变更；方案 (c) 需登记该 prop 变为无引用（可选清理）。
- **非 eureka 路径共用**：onboarding 是上游 cherry 行为；本 fork 无 eureka 分支。切除 = 本 fork 全局行为变更（符合人类指令），保留文件时不改上游语义。

## 三、切除方案（分档）

### (a) 最小档：eureka 分支短路渲染

- **diff 要点**：
  - `Router.tsx:79`：条件改为 `if (!onboardingCompleted && !isEurekaNative())`；判定源二选一：① `Boolean(window.api?.eurekaInstance)`（本 fork 全实例恒在）；② `useAppSelector(s => s.settings.madokaEnabled)`（`store/settings.ts:162,356`，默认 false）。
  - 其余零改动；引导组件、hook、i18n、seed 标志全部保留。
- **风险**：
  - 用 ②（`madokaEnabled`）时，全新实例默认 false 且 seed 不携带 settings → **仍走引导页，不解决「新 agent」**；
  - 用 ①（实例信号）时，本 fork 内恒 true → 语义上是「保留分支的全局切除」，与 (b) 实际效果趋同但多一层条件；
  - 引导组件仍可能被未来代码路径误引，且「不适配」的界面资产仍在仓内。
- **判定**：可作为**可逆性最高的过渡档**，不建议作为终态。

### (b) 中档：移除组件调用 + 保留组件文件（推荐）

- **diff 要点（单文件 4 处删除 + 1 处注释校正）**：
  - `Router.tsx:13` 删除 `import { useOnboardingState } from './hooks/useOnboardingState'`；
  - `Router.tsx:17` 删除 `import { OnboardingPage } from './pages/onboarding'`；
  - `Router.tsx:51` 删除 `const { onboardingCompleted, completeOnboarding } = useOnboardingState()`（保留 :52 `useNavbarPosition`）；
  - `Router.tsx:79-81` 删除引导门三行（`if (!onboardingCompleted) { return <OnboardingPage ... /> }`）；
  - `Router.tsx:23` 注释「HomePage/AgentPage/OnboardingPage 为启动直达页」校正为「HomePage/AgentPage 为启动直达页」。
  - **保留**：`hooks/useOnboardingState.ts`（`ConfigSeedService` 仍引用其常量/事件）、`pages/onboarding/**`、i18n 12 文件、seed 的 `onboardingCompleted` 字段（变为无消费者，向后兼容）。
- **风险**：引导页文件与 i18n 键成为未引用资产（s0602 债务候选）；seed 标志不再影响启动（预期）；无 Router 测试，回归面小；回退 = 恢复上述 5 处即可。
- **判定**：**推荐**——改动面最小、可逆、避开 f21 seed 测试与 f30 i18n 写面；满足「切掉引导」的人类指令（不可达）。

### (c) 彻底档：删组件与引用

- **diff 要点**：
  - 执行 (b) 全部 Router 改动；
  - 删除 `pages/onboarding/**`（6 文件）；
  - 删除 12 个 i18n 文件的 `onboarding` 块（3 locale + 9 translate）；
  - hook 处理二选一：① 保留 `useOnboardingState.ts`（仅 seed 用常量/事件；`completeOnboarding` 成为死导出）；② 删除 hook → 同步改 `ConfigSeedService.ts:19,54,85-88`、`init.ts:46` 注释、`ConfigSeedService.f21r4b.test.ts` 的导入与断言；`migrate.ts:3374` 可保留（写无用键，无害）。
  - 可选：`ProviderPopup` 删除；`ProviderList.tsx:47-51,448` / `ProviderSetting.tsx:71-72,104,158-160,298-300` 的 `isOnboarding` prop 变为无引用（可后续 s0602 清理）。
- **风险**：触碰 f21 seed 链路与其测试；12 个 i18n 文件与 f30 D9/D10 写面相交；删除上游文件扩大与 cherry 上游的差异，未来升级合并成本更高；验证面从 1 文件扩到 19+ 文件。
- **判定**：不作为本轮执行档；(b) 验收后可另行以 s0602 债务项逐项处理。

### 3.4 推荐与理由

**推荐 (b)**：人类指令要求「切掉」的是引导页的**可达性**；(b) 以单文件 4 处删除使其不可达，同时保留 seed 兼容面与上游文件，回退成本最低。(a) 的 `madokaEnabled` 变体无法覆盖全新实例；`window.api` 变体与 (b) 等效但多一层条件。(c) 的收益（删除死资产）可在 (b) 验收后独立进行，不阻塞本指令。

## 四、验证判据（含「不碍 MDLT」）

### 4.1 静态判据（机判）

| ID | 判据 | 命令/表达式 | 期望 |
|---|---|---|---|
| S1 | Router 不再引用引导 | `Select-String -Path src/renderer/src/Router.tsx -Pattern "OnboardingPage|useOnboardingState|onboardingCompleted|completeOnboarding"` | 无输出（0 行） |
| S2 | 引导目录保留（b 档） | `Test-Path src/renderer/src/pages/onboarding/OnboardingPage.tsx` | True |
| S3 | 类型检查 | `python run_pnpm.py typecheck:web` | `EXIT_CODE = 0` |
| S4 | seed 回归 | `python run_pnpm.py test:renderer -- src/renderer/src/services/__tests__/ConfigSeedService.f21r4b.test.ts src/renderer/src/pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx src/renderer/src/pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx` | 全过 |
| S5 | i18n 一致性（b 档未改键） | `python run_pnpm.py i18n:check` | `EXIT_CODE = 0` |
| S6 | 引导目录外零引用 | `Get-ChildItem src/renderer/src -Recurse -File -Include *.ts,*.tsx | Where-Object { $_.FullName -notmatch 'pages\\onboarding' } | Select-String -Pattern "pages/onboarding"` | 无输出（b 档；c 档应全仓 0） |

### 4.2 运行期判据（新实例首屏，CDP 机判）

| ID | 判据 | 机判表达式 | 期望 |
|---|---|---|---|
| R1 | 首屏无引导文案/按钮 | `document.body.innerText` 不含 `跳过引导` / `Skip` / `欢迎使用 Cherry Studio` / `Welcome to Cherry Studio`；且 `[...document.querySelectorAll('button')].some(b => /跳过引导|Skip/.test(b.textContent||''))` | false（全部不含） |
| R2 | 聊天输入存在 | `document.querySelectorAll('textarea').length` | ≥1 |
| R3 | 路由/焦点正常 | `location.hash ∈ {'#/', '#/agents'}`；`document.activeElement.tagName ∈ {'BODY','TEXTAREA'}` | true |
| R4 | 引导 state 不改写副作用 | 引导组件 DOM 目标 `querySelector` 命中 = 0；启动日志无 `enableDataCollection` 写入 | true |
| R5 | MDLT 注入链路 | 原生 setter 写值 + `input` → `FILLED`；Enter → `ENTER_SENT` | 两值均命中 |
| R6 | 核侧消息可见 | `GET http://127.0.0.1:<kernel>/session/<id>/message` 含注入文本 | ≥1 条 user 消息 |

### 4.3 「不碍 MDLT」专节（可机判）

> **定义**：MDLT 通过标准 = 机械模拟人类注入提示词 → 驱动真实行为链 → 逐环可观测（AGENTS §4.13）。本项目既有注入配方 = `textarea` 原生 setter + `input` + Enter（`bb_fire_session_20260921.py:8-22`）。因此「不碍 MDLT」的充分必要条件 = **首屏可达聊天输入框 + 注入与发送链路正常 + 核侧收到消息**。

| # | 机判条目 | 判据 | 器械自检（观测动作发生性） |
|---|---|---|---|
| M1 | 首屏输入框命中 | `document.querySelectorAll('textarea').length ≥ 1` | 锚点命中数 > 0；CDP 目标页 URL 含本实例 vite 口 |
| M2 | 注入成功 | 探针返回 `FILLED` | 注入文本在核侧可检索 |
| M3 | 发送成功 | 探针返回 `ENTER_SENT` | 核侧 `session/<id>/message` 出现对应 user 消息 |
| M4 | 无引导替代/遮罩 | `innerText` 不含引导标题；`[...document.querySelectorAll('button')].filter(b => /跳过引导|Skip/.test(b.textContent||'')).length === 0`；且 `document.querySelectorAll('textarea').length ≥ 1` | 文案检索回显非空（证明页面文本确被读取） |
| M5 | 路由/焦点不被引导改写 | `location.hash` 正常；`document.activeElement` 非引导按钮 | `location.href` / `timeOrigin` 已捕获 |

**红先证（两跑制，强制）**：

- **RED（改前）**：全新 userData 实例（不播种）→ 引导页在场 → `textarea` 命中 = 0 → 探针返回 `NO_TEXTAREA`；留存页面文本含 `跳过引导`/`欢迎使用 Cherry Studio` 的回显。期望 = 该观测**确实为红**（证明判据能区分）。
- **GREEN（改后）**：另一全新 userData 实例 → 首屏无引导 → `textarea` 命中 ≥1 → 探针 `FILLED` → `ENTER_SENT` → 核侧消息命中。
- 两跑均须记录器械自检；若 GREEN 跑 `textarea` 命中 = 0，判「当前不可判定」，不得报产品红/绿。

### 4.4 执行批验证步骤（顺序固定）

1. **资源/实例前置**：按 §4.15 领用 offset + 登记 `OFFSET_REGISTRY.md`；spawn 前 `avail ≥ 6144MB`；单次测试 ≤5 分钟（§4.16），探针内建 deadline。
2. **RED 跑（改前）**：以全新 userData 启动实例（不播种）→ CDP 连本实例口（`9333+N`）→ 跑引导/MDLT 探针 → 记录 `NO_TEXTAREA` + 引导文案命中；留存 `test_reports/f31/guide/red/`。
3. **改前快照**：复制 `Router.tsx` 至 `test_reports/f31/guide/snapshot/`，记录 SHA256；`git -C cherry-studio-v1.9 diff -- src/renderer/src/Router.tsx` 存档。
4. **闸门/留痕**：G-f31-1 覆盖写闸门（人类选择题）；f30 邻接面通告/避让；rules-6 变更档落点确认（`YYYYMMDD_模块0_cherry引导切除.md`）。
5. **实施 (b)**：按 §三 (b) 的 4 处删除 + 1 处注释校正修改 `Router.tsx`。
6. **静态复算**：S1~S6（`typecheck:web` + 三个 seed 回归 + `i18n:check`）。
7. **GREEN 跑（改后）**：另一全新 userData 实例 → R1~R6 + M1~M5；留存 `test_reports/f31/guide/green/`。
8. **收尾**：按 PID/端口 owner 精确清场；证据与结论登记 note；失败回退从快照恢复。

## 五、执行就绪度与边界判定

| 项 | 判定 |
|---|---|
| 改动文件（b 档） | **1 个**：`cherry-studio-v1.9/src/renderer/src/Router.tsx`（4 处删除 + 1 处注释校正） |
| 是否 ⊆ cherry 渲染层 | **是**（`src/renderer/src/`）；不触主进程/preload/`packages/` |
| 是否涉核心写面 | **否**：`public/`、`.trae/rules/`、`.opencode/rules/`、`AGENTS.md`、`modules/`、核 `opencode/` 全部零写入 |
| 是否涉他支线在产面 | **f30 邻接**：同一文件 `Router.tsx`（MadokaRuntime，D5b 实施完成待验收）——改动行段不重叠；**执行前须通告/避让**。f24/f27 不涉；f30 D9/D10 的 i18n 写面仅在 (c) 档相交（故不选 c） |
| 结论 | **边界内可实施（方案 b）** |
| 执行前置 | ① 主线程放行；② 改前快照（SHA256 + diff）；③ rules-6 变更档落点确认；④ G-f31-1 覆盖写闸门（`ec7_action_gate`）；⑤ f30 `Router.tsx` 邻接面协同通告；⑥ §4.15/§4.16 资源门与单次 5 分钟时限 |
| 回退 | 从快照恢复 `Router.tsx`（恢复 2 个 import + 1 行 hook + 3 行门 + 注释），无数据面变更 |
| cherry 本体零改动口径 | 本次为**人类显式指令授权的定向改动**（原话见档头）；改动限单文件渲染层，未改上游资产；执行批须在 rules-6 变更档中记录该授权来源 |

## 六、证据索引 + 器械自检

### 6.1 证据索引（定位与影响面）

| ID | file:line | 内容 | 取法 |
|---|---|---|---|
| E1 | `cherry-studio-v1.9/src/renderer/src/Router.tsx:79-81` | 引导门（早退渲染） | Read 全文 104 行 |
| E2 | `cherry-studio-v1.9/src/renderer/src/Router.tsx:13,17,51` | hook/页面 import 与调用 | Read |
| E3 | `cherry-studio-v1.9/src/renderer/src/hooks/useOnboardingState.ts:3,13-15,26-29` | localStorage 键、状态、完成写 | Read 全文 35 行 |
| E4 | `cherry-studio-v1.9/src/renderer/src/pages/onboarding/OnboardingPage.tsx:52-54,57,63-67` | 全屏、副作用、跳过、两步 | Read 全文 95 行 |
| E5 | `cherry-studio-v1.9/src/renderer/src/pages/onboarding/components/WelcomePage.tsx:66,72-101` | welcome 主体与 ProviderPopup | Read 全文 107 行 |
| E6 | `cherry-studio-v1.9/src/renderer/src/pages/onboarding/components/SkipButton.tsx:13-18` | 「跳过引导」按钮 | Read 全文 23 行 |
| E7 | `cherry-studio-v1.9/src/renderer/src/pages/onboarding/components/SelectModelPage.tsx:39-43` | 模型选择与「开始使用」 | Read 全文 51 行 |
| E8 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json:3072-3098` | `onboarding` 文案块 | Read 片段（3072-3098） |
| E9 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json:3062` + `cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json:3072` + `cherry-studio-v1.9/src/renderer/src/i18n/translate/*.json:3039` | 其余 11 文件同键块 | Grep `"onboarding"` |
| E10 | `cherry-studio-v1.9/src/renderer/src/pages/home/Inputbar/components/InputbarCore.tsx:656-670` | 聊天 textarea 实际挂载 | Grep `<textarea|Textarea` |
| E11 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx:623-639` | agents 侧复用 InputbarCore | Read 片段 |
| E12 | `test_reports/bb_fire_session_20260921.py:8-22` | MDLT 注入配方 | Read 片段 |
| E13 | `start_dev.py:480-503` | 新实例独立 userData | Read 片段 |
| E14 | `cherry-studio-v1.9/src/main/services/EurekaInstanceLauncher.ts:744-770` | seed 可选/fail-open 全新引导 | Read 片段 |
| E15 | `cherry-studio-v1.9/src/renderer/src/services/ConfigSeedService.ts:19,54,85-88` + `cherry-studio-v1.9/src/renderer/src/init.ts:49-70` | seed 置位与事件闭合 | Read 全文 |
| E16 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SpawnInstanceButton.tsx:57` + `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SelfIterationTrigger.tsx:20-22` | 不播种 = 全新引导；历史根因注 | Read 片段 |
| E17 | `cherry-studio-v1.9/src/renderer/src/store/migrate.ts:3372-3374` | 迁移 205 置位 | Read 片段 |
| E18 | `cherry-studio-v1.9/src/renderer/src/pages/onboarding/**`（6 文件） | 组件文件清单 | Glob/目录枚举 |
| E19 | f30 邻接：`cherry-studio-v1.9/src/renderer/src/Router.tsx:10,89-90,99` + mtime 2026-10-18 22:13 | MadokaRuntime 挂点 | Read + `Get-ChildItem` |

### 6.2 器械自检（观测动作发生性）

| 检查 | 命令/动作 | 回显（实测） |
|---|---|---|
| 引导引用检索 | `Get-ChildItem cherry-studio-v1.9/src -Recurse -File -Include *.ts,*.tsx | Select-String -Pattern "OnboardingPage|useOnboardingState|onboarding-completed"` | 21 命中（Router 5 + hook 2 + ConfigSeedService 2 + init 1 + migrate 1 + tests 4 + onboarding 目录 6；非空） |
| i18n 使用检索 | `Get-ChildItem cherry-studio-v1.9/src/renderer/src/pages/onboarding -Recurse -File | Select-String -Pattern "t\('onboarding\."` | 17 命中（非空） |
| 引导目录文件枚举 | 目录枚举 `pages/onboarding` | 6 文件（index + OnboardingPage + 4 components；非空） |
| 引导目录 textarea 检索 | `Get-ChildItem cherry-studio-v1.9/src/renderer/src/pages/onboarding -Recurse -File | Select-String -Pattern "textarea|autoFocus|focus\("` | 0 命中（阴性证据，证明引导页无输入框） |
| packages 检索 | `Get-ChildItem cherry-studio-v1.9/packages -Recurse -File | Select-String -Pattern "onboarding|Onboarding"` | 0 命中 |
| MDLT 探针锚点 | `Select-String -Path test_reports/bb_fire_session_20260921.py -Pattern "querySelector\('textarea'\)"` | 2 命中（:9/:18） |
| 断言脚本 GREEN | `python test_reports/f31/guide/assert_d2.py` | 全检查 PASS |
| 断言脚本 RED | 副本删 §三 → `assert_d2.py --doc <copy>` | `AssertionError`（预期） |
| ledger 禁词回归 | `python test_reports/f31/c02/assert_c02.py`（扫描 ledger 全域） | CHECK-e PASS（0 命中） |
