# f26 WP5 · 贤者 / 指挥 / 疯狂拨动前端 —— 交付摘要（执行叶）

- 支线：f26-mode-switch-system · 工作包：WP5（依赖 WP4 已交付的 `<EurekaToggle>` 三态 + `useToggleTransition`）
- 日期：2026-11-02
- 证据落点：`test_reports/f26/wp5_mode_ui/`（`pytest.txt` / `pytest_regression.txt` / `red_first.txt` / `red_first_source.txt` / `typecheck_web.txt`）

---

## 一、文件清单与关键导出签名

| # | 文件 | 变更 |
|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/config/agent.ts` | 追加三档域（持久化 + applier 占位） |
| 2 | `cherry-studio-v1.9/src/renderer/src/pages/home/Inputbar/tools/permissionModeTool.tsx` | 整体置换为三档 `<EurekaToggle>` 拨动（旧四模式下拉清零） |
| 3 | `cherry-studio-v1.9/src/renderer/src/components/Popups/agent/AgentModal.tsx` | `soul_enabled` → 三档选择（旧布尔兼容读） |
| 4 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json` | 各追加 `eureka.mode.*` 5 key |
| 5 | `cherry-studio-v1.9/src/renderer/src/config/__tests__/agentTier.test.ts`（新） | 纯逻辑单测 12 例 |
| 6 | `cherry-studio-v1.9/src/renderer/src/pages/home/Inputbar/tools/__tests__/permissionModeTool.tier.test.ts`（新） | 静态断言 + 三语 key 集 7 例 |
| 7 | `test_reports/f26/wp5_mode_ui/**` | 本摘要与全部证据 |

### 1.1 `config/agent.ts` 关键导出签名

```ts
export const EUREKA_TIERS = ['sage', 'command', 'madness'] as const
export type EurekaTier = (typeof EUREKA_TIERS)[number]
export const EUREKA_TIER_ORDER: readonly EurekaTier[]
export const EUREKA_TIER_STORAGE_KEY = 'eureka.mode.tier'
export const DEFAULT_EUREKA_TIER: EurekaTier = 'sage'
export const TIER_LABEL_KEY: Record<EurekaTier, string>            // 仅 i18n key（无契约键语义）
export function isEurekaTier(value: unknown): value is EurekaTier
export function loadEurekaTier(): EurekaTier                        // 缺失/非法 → 'sage'
export function saveEurekaTier(tier: EurekaTier): void              // 非法档位抛错、不落盘
export type TierApplier = (tier: EurekaTier) => void | Promise<void>
export function setTierApplier(fn: TierApplier | null): void
export async function requestApplyTier(tier: EurekaTier): Promise<void>  // applier 先行，成功后落盘
export const permissionModeCards: PermissionModeCard[]              // 保留不动（旧权限模式面仍消费）
```

`requestApplyTier` 语义（与回滚判据咬合）：
- 未注入 applier → 仅落盘，**不抛错**（当前占位态）；
- applier 抛错 / reject → **向上抛出且不落盘** → `useToggleTransition.onCommit` 捕获 → 回滚前档 + `error` 相位。

### 1.2 `permissionModeTool.tsx` 接线

- 复用 WP4：`useToggleTransition({ mode: 'three', initialValue: loadEurekaTier(), onCommit: (next) => requestApplyTier(next) })`；
- 渲染：`<EurekaToggle value={tier} phase={phase} disabled={locked} onTransition={handleTransition} />` + 当前档显示 `<span className="tier-label">`；
- 已删除：`permissionModeCards` 引用、`quickPanelController.open(...)` 列表、四模式图标分支与 `updateSession/updateAgent` 旧联动。

### 1.3 `permissionModeCards` 导出保留与消费者（本 WP 不改其接线）

`config/agent.ts` 仍导出旧卡片表，消费方（既有权限模式面，非本 WP 写面）：

1. `src/renderer/src/pages/settings/AgentSettings/components/PermissionModeSettings.tsx`
2. `src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx`
3. `src/renderer/src/pages/settings/AgentSettings/components/ToolsSettings.tsx`
4. `src/renderer/src/components/Popups/agent/AgentModal.tsx`（权限模式 Select，档位 = 贤者时才展示）
5. `src/renderer/src/components/Popups/agent/__tests__/AgentModal.test.tsx`（mock `{ permissionModeCards: [] }`）

### 1.4 `AgentModal.tsx` 语义映射

| 方向 | 规则 |
|---|---|
| 读（兼容旧值） | `configuration.eureka_tier` 合法则用；否则 `soul_enabled === true → 'command'`，`false/缺失 → 'sage'` |
| 写 | `eureka_tier = tier`；`soul_enabled = (tier !== 'sage')`；非贤者档同时 `permission_mode = 'bypassPermissions'`（沿用旧 soul 语义） |
| 既有字段 | 其余表单字段（name/type/model/GitBash/路径/instructions/env）零改动 |

> 注：`AgentModal.tsx` **不新增** `@renderer/config/agent` 的新符号 import（该模块在既有 `AgentModal.test.tsx` 中被整体 mock 为 `{ permissionModeCards: [] }`，新增符号 import 会炸既有测试）；三档序取 `@renderer/hooks/useToggleTransition` 的 `TIER_ORDER`（WP4 单一真相源）。

---

## 二、逐条判据 ↔ 证据（topology §三 WP5）

| 判据 | 结论 | 证据 |
|---|---|---|
| 三档顺序固定「贤者 \| 指挥 \| 疯狂」 | ✅ 已闭合 | `agentTier.test.ts` 顺序用例；`permissionModeTool.tier.test.ts` 复用断言；`TIER_ORDER`（WP4）单一真相源 |
| UI 显示名 = i18n 文案（`eureka.mode.tier.*`） | ✅ 已闭合 | `TIER_LABEL_KEY` 只持 key；三语各 5 key（见 §四） |
| 渲染层不定义「显示名→契约键」映射 | ✅ 已闭合 | `TIER_LABEL_KEY` 断言不含 `常规档/指挥档/狂奔档/preset`；`eureka.mode.*` 断言不含契约键 |
| 复用 WP4 `<EurekaToggle>` 三态（不建第二套开关） | ✅ 已闭合 | 静态断言 import + `value={tier}` + `onTransition`；本 WP 未新增任何 Toggle 组件 |
| 旧 `permissionModeCards` 下拉置换干净 | ✅ 已闭合 | `permissionModeTool.tsx` 不含 `permissionModeCards` / `quickPanelController` / `getPermissionModeIcon` / `bypassPermissions` / `acceptEdits` |
| 切换失败回滚到前档 | ✅ 逻辑层已闭合（运行期未接线） | `requestApplyTier` 失败 → 抛出且不落盘（单测）；`onCommit` 抛错 → hook `rollbackTo(prev)` + `error` 相位（WP4 已测） |
| 显示态 = 持久态（`eureka.mode.tier`，非法回退 sage） | ✅ 已闭合 | `loadEurekaTier/saveEurekaTier` 往返 + 非法回退用例 |
| 拨动 → 档位切换 → U3 策略生效（不改代码） | ❌ **未闭合** | 应用入口未接线（见 §六） |
| CDP 机械活测（真机 UI 拨动） | 当前不可判定 | 本叶无装置窗口（单实例/CDP 调度由 WP8 收口批承载） |

---

## 三、测试命令与真实计数

### 3.1 新增（通道 A）

```
cd D:\eureka_agent; python run_pnpm.py vitest run --project renderer src/renderer/src/config/__tests__/agentTier.test.ts src/renderer/src/pages/home/Inputbar/tools/__tests__/permissionModeTool.tier.test.ts
```

- 结果：`Test Files 2 passed (2)` / `Tests 19 passed (19)` / `EXIT_CODE = 0`
- 明细：`agentTier.test.ts` = 12 tests；`permissionModeTool.tier.test.ts` = 7 tests
- 全量输出：`test_reports/f26/wp5_mode_ui/pytest.txt`

### 3.2 既有测试未回归（两态 + 三态 + AgentModal）

```
cd D:\eureka_agent; python run_pnpm.py vitest run --project renderer src/renderer/src/components/Eureka/__tests__/madokaCore.test.ts src/renderer/src/components/Eureka/__tests__/toggleTier.test.ts src/renderer/src/hooks/__tests__/useToggleTransition.test.ts src/renderer/src/components/Popups/agent/__tests__/AgentModal.test.tsx
```

- 结果：`Test Files 4 passed (4)` / `Tests 38 passed (38)` / `EXIT_CODE = 0`
- 明细：madokaCore 10 / toggleTier 18 / useToggleTransition 7 / AgentModal 3
- 输出：`test_reports/f26/wp5_mode_ui/pytest_regression.txt`

补跑（EurekaToggle / MadokaSwitch 静态面）：

```
cd D:\eureka_agent; python run_pnpm.py vitest run --project renderer src/renderer/src/components/Eureka/__tests__/madokaStatic.test.ts
```

- 结果：`Test Files 1 passed (1)` / `Tests 7 passed (7)` / `EXIT_CODE = 0`
- 输出：`test_reports/f26/wp5_mode_ui/pytest_regression_static.txt`

### 3.3 typecheck（L0-e）

```
cd D:\eureka_agent; python run_pnpm.py typecheck:web
```

- 结果：`EXIT_CODE = 2`，**全仓仅 2 条错误，均与本 WP 无关**：

```
src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx(17,10): error TS2305: Module '"@renderer/services/subagent/clusterIso"' has no exported member 'ISO_DEPTH_FACTOR'.
src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx(17,28): error TS2305: Module '"@renderer/services/subagent/clusterIso"' has no exported member 'ISO_SLOT_FACTOR'.
```

- 归因（非本 WP）：报错文件与 `services/subagent/clusterIso.ts` 的 mtime 均为 **2026-10-25**（早于本次会话 2026-11-02），且 `clusterIso.ts` 只是对 `modules/模块12_集群树可视化/src/domain/clusterIso` 的 re-export，缺失导出属他支线资产；**本 WP 的 5 个产出文件 0 条错误**。
- 判定：**全量 typecheck = 当前不可判定（环境既有红）；本 WP 文件类型面 = 已通过（tsgo 全量诊断列表中无本 WP 文件）**。不伪绿。
- 原样输出：`test_reports/f26/wp5_mode_ui/typecheck_web.txt`

---

## 四、i18n 追加 key 清单与三语一致证据

新增 key（三语同集，共 5 个/语）：

| key | zh-cn | en-us | zh-tw |
|---|---|---|---|
| `eureka.mode.tier.sage` | 贤者 | Sage | 賢者 |
| `eureka.mode.tier.command` | 指挥 | Command | 指揮 |
| `eureka.mode.tier.madness` | 疯狂 | Madness | 瘋狂 |
| `eureka.mode.title` | Eureka 档位 | Eureka mode | Eureka 檔位 |
| `eureka.mode.tooltip` | 点击切换档位：贤者 → 指挥 → 疯狂 | Click to switch tier: Sage → Command → Madness | 點擊切換檔位：賢者 → 指揮 → 瘋狂 |

一致证据（`permissionModeTool.tier.test.ts` 内两条断言）：

- 「每语各 5 key（无缺无多）」= 逐语 flatten 后与 `REQUIRED_KEYS` 集合严格相等 → 通过；
- 「三语 key 集逐字一致」= en-us / zh-tw 集合均等于 zh-cn → 通过；
- 落点校验（独立复算）：`zh-cn` 229116B / `en-us` 239114B / `zh-tw` 231569B，`eureka.mode` 下 key 均为 `tier{command,madness,sage}` + `title` + `tooltip`；
- **仅在 `eureka.*` 命名空间追加**，未改任何他支线 key（diff 仅 `"eureka"` 块尾新增 `"mode"`）。

---

## 五、红先证（两跑制）

- 路径：`test_reports/f26/wp5_mode_ui/red_first.txt`（含 RED 原样输出 + 反事实↔正式判据对照表）
- 反事实测试源文本归档：`test_reports/f26/wp5_mode_ui/red_first_source.txt`（临时文件已删除，正式交付面仅 2 个测试文件）
- 结论：RED 8 项反事实全失败（进度 `[8/8]`，`EXIT_CODE = 1`）；GREEN `19 passed`（`EXIT_CODE = 0`）→ 判据非恒真。

---

## 六、器械自检（§4.13 · 观测动作发生性断言）

| 项 | 证据 | 结论 |
|---|---|---|
| 被测文件读取真实发生 | 静态断言读取的 `permissionModeTool.tsx` 命中 `EurekaToggle` / `mode: 'three'` / `eureka.mode.title` 等正向锚点；反事实断言同时证明「读到的是真实内容」（否则 §5/§6 不会按预期红） | 观测动作成立 |
| i18n 解析真实发生 | 三语 `JSON.parse` 成功（若读空/坏文件即抛错）；key 数 = 5（与预期一致，反事实 §7 显示实际读到 5 而非 6） | 观测动作成立 |
| 测试自身执行真实性 | `Test Files 2 passed (2)` / `Tests 19 passed (19)`；分文件计数 12 + 7 = 19 | 观测动作成立 |
| 红/绿区分力 | RED `[8/8]` 失败 + GREEN 全绿，两跑均在同机同项目（renderer/jsdom） | 非恒真 |
| 器械假红/假绿排除 | 未使用 DOM selector / reload 类观测（本 WP 为纯逻辑 + 源码静态面，无 selector 命中风险）；GREEN 前先有 RED，排除「判据恒真」 | 成立 |

---

## 七、禁区未触碰声明

本叶**仅写**任务书列名路径（上述 7 项），**未触碰**：

- `EurekaToggle.tsx` / `useToggleTransition.ts` / `useToggleTransition.test.ts` / `madokaCore.ts` / `MadokaSwitch.tsx`（只 import，未编辑）
- `MadokaSwitch.tsx`、`useMadokaMode.ts`、`useEurekaEngage.ts`、`EurekaQuickStartButton.tsx`
- `Sidebar.tsx`、`TabContainer.tsx`、`AgentNavbar.tsx`、`AgentChat.tsx`
- `public/**`、`modules/**`（含 `modules/模块3`、`modules/模块7`）、cherry 主进程任何文件
- alias 三文件（`electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts`）
- `.trae/**`（含 `specs/**`、`documents/**`、`rules/**`）、`.eureka/**`、`.opencode/**`
- 其他既有测试文件（`AgentModal.test.tsx` 等仅被运行，未修改）

文件指纹（本次产出）：

| 文件 | bytes | md5 |
|---|---|---|
| `config/agent.ts` | 6590 | `fecb961ad0a2a8ae233d5d1abe7b857a` |
| `pages/home/Inputbar/tools/permissionModeTool.tsx` | 3894 | `68e655dd6cd6ad579ed440127ff104db` |
| `components/Popups/agent/AgentModal.tsx` | 24296 | `a6d3d7693e01b62b6ef2a75337c6c640` |
| `config/__tests__/agentTier.test.ts` | 5595 | `4c04cac1948c4f1055dc1d8da4a256c2` |
| `pages/home/Inputbar/tools/__tests__/permissionModeTool.tier.test.ts` | 4691 | `c6d23267d0d3907505e62f7ff9568d6d` |

---

## 八、未闭合项（显式登记）

1. **模块3「应用档位」接线 = 未接线（未闭合）**——`requestApplyTier(tier)` 目前内部仅 `saveEurekaTier` + 触发可注入回调 `setTierApplier(fn)`；**无消费方注入 applier**，因为：
   - 接线需写 cherry 主进程 / IPC 通道，**本 WP 无主进程写面授权**（AGENTS §4.2.1 未列名任何主进程文件）；
   - 模块3（`u3_control_plane_gate`）属 `modules/**`，本叶禁写。
   ⇒ 现状 = 「UI 拨动 → 本地持久化（显示态）」可用；「UI 拨动 → U3 策略生效」**未打通**。需由持有主进程/U0 桥写面的支线或 WP8 收口批注入 applier 后闭合。
2. **CDP 机械活测（真机拨动三档）未执行**——本叶未领用 dev 实例/offset（§4.15/§4.16 单一重栈与装置归属在批5/WP8 调度）；判定「当前不可判定」，不计为产品红/绿。
3. **全量 `typecheck:web` 环境既有红**（`R2C1DetailSafe.r2c1.test.tsx` 缺 `clusterIso` 导出，2026-10-25 他支线资产）——本 WP 文件无错误；全量项按「当前不可判定」登记，不由本叶修复（越界）。
4. **WP5 判据「UI 拨动 → U3 策略生效」** 与 **WP2↔WP5 接口级依赖** 随第 1 项一并未闭合；本叶只保证接口形状（`requestApplyTier` + `setTierApplier`）与回滚语义。
5. **`EurekaToggle` 两态/三态相位类型**：`permissionModeTool` 以 `phase as EurekaTogglePhase` 断言（hook 返回 `string`）；若后续 WP4 收紧 `phase` 类型，可去掉该断言（非缺陷，登记为弱类型点）。
