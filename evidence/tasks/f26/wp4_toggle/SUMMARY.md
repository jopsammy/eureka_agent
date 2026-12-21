# f26 · WP4 三态拨动与通用过渡控制器 —— 执行叶交付报告

- **批次 / 角色**：S5 f26 WP4 执行叶（EurekaToggle 状态位扩展 + useToggleTransition）
- **时间**：2026-11-01（CST）
- **变更档**：`.trae/documents/20261101_模块8_三态拨动与Madoka开关.md`（已存在，**不在本叶写面**，status 仍为「修复中」，由变更档 owner 维护）
- **结论状态**：**未闭合**（本叶交付 = WP4 代码 + 通道 A 纯逻辑/静态测；WP4 整体闭合待组级 lead 合并 + GN-004 + 需要时的渲染层/活测通道）
- **回退点**：两态 `EurekaToggle` 现状（`value: boolean`）——本叶改动为**加法**（联合类型 + 可选 `onTransition` + `data-eureka-tier`），回退只需还原本叶 4 个文件

---

## 一、器械自检（观测动作确实发生）

| 自检项 | 判据 | 实测 | 结论 |
|---|---|---|---|
| 测试被收集（收集数 > 0） | `vitest run --project renderer` 报出文件与用例数 | `Test Files 2 passed (2)` / `Tests 25 passed (25)` | ✅ |
| 退出码 | `EXIT_CODE` | `0` | ✅ |
| 判据可红（红先证两跑） | RED 跑必须 AssertionError 且 exit≠0 | `2 failed (2)` / `12 failed | 13 passed` / `EXIT_CODE = 1` | ✅ |
| 静态断言能读源（非恒真） | 反事实顺序断言曾红；源文件读得到 | 见 §三 | ✅ |
| 两态回归未退化 | 既有 madokaCore / madokaStatic 全绿 | `Tests 17 passed (17)` / `EXIT_CODE = 0` | ✅ |

---

## 二、交付物与写面

| 文件 | 性质 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/useToggleTransition.ts` | **新建** | 纯函数状态机 + hook；两态/三态共用同一控制器 |
| `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaToggle.tsx` | **扩展** | `value: boolean \| TierValue`；两态路径零语义变化；新增 `onTransition` / `data-eureka-tier`；三态静息与 `switching` 呼吸样式 |
| `.../components/Eureka/__tests__/toggleTier.test.ts` | 新建 | 三档顺序 / 环形推进 / 锁定 / 视觉 / 回滚 + 4 组静态断言（18 例） |
| `.../hooks/__tests__/useToggleTransition.test.ts` | 新建 | 导出面 + 常量 + 纯函数组合语义（7 例，不渲染 hook） |
| `test_reports/f26/wp4_toggle/**` | 证据 | `pytest.txt` / `red_first.txt` / `red_first_full.txt` / `two_state_regression.txt` / `typecheck_web.txt` / `eslint.txt` / `prettier.txt` |

**硬约束落实**：
- 单一拨动机制：三态 = `EurekaToggle` 状态位扩展，**未新建第二套开关组件**（静态断言钉死：components 下 `*Toggle*` 文件集合 = `['EurekaToggle.tsx']`；`THREE_STATE_PHASES` 全仓仅一处 export）。
- `madokaCore.ts` **零改动**（本叶未写该文件；静态断言钉死其不含 `nexttier/tierindex/tier_order/rollbacktarget/round-robin/switching/three_state`）。
- `EurekaToggle` 仍 `import { deriveVisual } from './madokaCore'`（静态断言钉死）。
- 三档顺序固定 **贤者 | 指挥 | 疯狂** = `TIER_ORDER = ['sage','command','madness']`（U7 契约键 常规档 | 指挥档 | 狂奔档）。

---

## 三、红先证（两跑制）

- 证据：`test_reports/f26/wp4_toggle/red_first.txt`（RED + GREEN 两跑原文）、`red_first_full.txt`（RED 全量输出）
- 命令（Windows，经 Python subprocess 调 pnpm）：
  ```
  cd D:\eureka_agent
  python run_pnpm.py vitest run --project renderer ^
    src/renderer/src/components/Eureka/__tests__/toggleTier.test.ts ^
    src/renderer/src/hooks/__tests__/useToggleTransition.test.ts
  ```
- **RED 跑**：`Tests 12 failed | 13 passed (25)`，`EXIT_CODE = 1`（全部 `AssertionError`，无模块解析/收集错误）
- **GREEN 跑**：`Tests 25 passed (25)`，`EXIT_CODE = 0`

被反证（先红后绿）的判据清单：

| # | 反事实断言（RED） | 真值（GREEN） | 断言对象 |
|---|---|---|---|
| 1 | `TIER_ORDER` toEqual `['command','sage','madness']` | `['sage','command','madness']` | 三档顺序固定 |
| 2 | `tierIndex('madness')` toBe `0` | `2` | 档位下标 |
| 3 | `nextTier('sage', 1)` toBe `'madness'` | `'command'` | 环形推进（前进） |
| 4 | `nextTier('sage', -1)` toBe `'command'` | `'madness'` | 环形推进（后退） |
| 5 | `isLocked('idle')` toBe `true` | `false` | 锁定判定（idle 不锁） |
| 6 | `deriveTierVisual('eureka','idle')` toBe `'chatbox'` | `'eureka'` | idle → 状态位本身 |
| 7 | `deriveTierVisual('sage','switching')` toBe `'sage'` | `'switching'` | 过渡 → 相位名 |
| 8 | `rollbackTarget(TIER_ORDER,0)` toBe `'madness'` | `'sage'` | 回滚目标（环形归一） |
| 9 | `rollbackTarget(TIER_ORDER,1)` toBe `'sage'` | `'command'` | 同上 |
| 10 | `typeof useToggleTransition` toBe `'string'` | `'function'` | 导出面完整 |
| 11 | `deriveTierVisual('command','idle')` toBe `'switching'` | `'command'` | 锁定/视觉解耦 |
| 12 | `rollbackTarget([],0)` **not**.toThrow | `toThrow()` | 空序列拒绝 |

> 附带发现并修正的**判据自身缺陷**（RED 跑暴露）：静态扫描最初把控制器 `useToggleTransition.ts` 误判为「第二个开关实现」（文件名含 `toggle`）。已把「开关实现」扫描收敛到 `components/` 子树（controllers 在 `hooks/`），并另用 `THREE_STATE_PHASES` 唯一声明覆盖 hooks 面。该修正本身也经 RED（真实失败）→ GREEN 验证。

---

## 四、逐条判据（对照 WP4 gap audit §二 R1–R8）

| # | 要求 | 本叶交付 | 判定 | 证据 |
|---|---|---|---|---|
| R1 | `EurekaToggle.tsx` 存在 | 已存在（f30 载波），本叶**扩展**而非新建 | ✅ 落定（口径漂移已登记于 gap audit） | 文件 + 静态断言 |
| R2 | `hooks/useToggleTransition.ts` | 新建（纯函数 + hook 分离） | ✅ | `pytest.txt`（7 例） |
| R3 | 支持两态与三态 | `value: boolean \| TierValue`；两态走 `deriveVisual`，三态走 `deriveTierVisual` | ✅ | `toggleTier.test.ts` 视觉/静态断言 |
| R4 | 过渡中态 + 失败回滚 | `isLocked`（含 `switching`/`error`）+ `rollbackTarget` + hook `onCommit` 抛错→回前档+`error` | ✅ 纯逻辑面；hook 运行时未见活测 | 单测 + 源码 |
| R5 | 单一组件/控制器复用（I7） | 同一 `EurekaToggle` + 同一 `useToggleTransition`；无第二套 | ✅ | 静态扫描断言 |
| R6 | 静态断言无第二套拨动 | `*Toggle*` 实现集合 + `THREE_STATE_PHASES` 唯一声明 + `madokaCore` 无三态实现 | ✅ | 静态断言 3 例 |
| R7 | 组件单测 | 纯逻辑/静态 25 例（**未做 React 渲染用例**，按本叶口径） | ⚠️ 部分（渲染/点击未取证） | 见 §六 |
| R8 | 回退 = 两态现状 | 两态路径零语义变化；回退 = 还原本叶 4 文件 | ✅ | 两态回归 + 静态断言 |

**两态回归（零回归证明）**：

- 命令：`python run_pnpm.py vitest run --project renderer src/renderer/src/components/Eureka/__tests__/madokaCore.test.ts src/renderer/src/components/Eureka/__tests__/madokaStatic.test.ts`
- 结果：`Test Files 2 passed (2)` / `Tests 17 passed (17)`（madokaCore 10 + madokaStatic 7）/ `EXIT_CODE = 0` → `two_state_regression.txt`
- 语义面：`aria-checked` 两态分支仍是**严格 boolean**（`typeof value === 'boolean' ? value : ...`）；`data-madoka-visual` 仍由 `deriveVisual(value, phase)` 推导；`data-eureka-tier` **仅三态挂载**（两态为 `undefined`）；`data-madoka-switch/-state/-phase` 属外层 `MadokaSwitch`，本文件未触碰（静态断言钉其仍 `value={enabled}` / `phase={phase}` / `onActivate={toggle}`）。
- `MadokaSwitch.tsx` / `useMadokaMode.ts` / `madokaCore.ts` **零改动**。

**类型 / 风格**：

- `python run_pnpm.py typecheck:web` → 本叶 4 文件 **零错误**；仅剩 2 条**预存在**错误（`pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx` 引用 `@renderer/services/subagent/clusterIso` 的 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，该文件 mtime = 2026-10-25、`modules/模块12` 源无此导出）——非本叶引入，见 §六。
- `python run_pnpm.py exec eslint <4 files>`（含 `--fix` 排序 imports）→ `EXIT_CODE = 0`，0 problem。
- `prettier` 在本仓顶层不可执行（`ERR_PNPM_RECURSIVE_EXEC_FIRST_FAIL`，非本叶问题）→ 格式由 eslint 面覆盖，prettier 检查**未执行**。

---

## 五、三态 API 签名（供 WP5 / WP6 复用）

`@renderer/hooks/useToggleTransition`：

```ts
export type ToggleMode = 'two' | 'three'
export type TierValue = 'sage' | 'command' | 'madness'      // 贤者 | 指挥 | 疯狂
export type Tier = TierValue | 'chatbox' | 'eureka'          // 统一状态位

export interface TransitionSpec { phases: readonly string[]; lockMs: Partial<Record<string, number>> }

export const TIER_ORDER: readonly TierValue[]                        // ['sage','command','madness']
export const TWO_STATE_PHASES: readonly string[]                     // engaging/arriving/leaving/searching/to-chatbox/error
export const THREE_STATE_PHASES: readonly string[]                   // ['switching','error']
export const LOCK_PHASES: readonly string[]                          // 两者并集（isLocked 缺省集合）
export const TWO_STATE_SPEC: TransitionSpec
export const THREE_STATE_SPEC: TransitionSpec
export const DEFAULT_LOCK_MS: number                                 // 600
export const DEFAULT_ERROR_MS: number                                // 900

export function tierIndex(t: TierValue): 0 | 1 | 2
export function nextTier(current: TierValue, direction: 1 | -1): TierValue
export function isLocked(phase: string, phases?: readonly string[]): boolean
export function deriveTierVisual(value: Tier, phase: string): string   // idle→value；否则 phase
export function rollbackTarget(states: readonly TierValue[], index: number): TierValue

export interface UseToggleTransitionOptions {
  mode: ToggleMode
  initialValue?: Tier
  states?: readonly TierValue[]                     // 缺省 TIER_ORDER
  spec?: TransitionSpec                             // 缺省按 mode
  onCommit?: (next: Tier, prev: Tier) => void | Promise<void>   // 抛错/reject → 回前档 + 'error'
  onSettled?: (value: Tier) => void                 // 回落 idle 时回调
}
export interface UseToggleTransitionResult {
  value: Tier; phase: string; locked: boolean
  select: (direction?: 1 | -1) => Tier               // 两态忽略 direction（直接翻转）
  rollback: () => Tier
}
export function useToggleTransition(opts: UseToggleTransitionOptions): UseToggleTransitionResult
```

`@renderer/components/Eureka/EurekaToggle`（默认导出组件）：

```ts
export type EurekaTogglePhase = MadokaPhase | 'switching'
export interface EurekaToggleProps {
  value: boolean | TierValue            // boolean=两态；TierValue=三态
  phase: EurekaTogglePhase
  disabled?: boolean
  ariaLabel: string
  title?: string
  size?: number
  onActivate?: () => void               // 两态回调（原语义）
  onTransition?: (direction: 1 | -1) => void   // 三态推进回调（当前实现 click 缺省 direction=1）
}
```

机判锚：`root[data-madoka-visual]`（两态 `deriveVisual`；三态 `deriveTierVisual`）、`root[data-eureka-tier]`（**仅三态**：`sage|command|madness`）、`aria-checked`（两态严格 boolean；三态近似 `value !== 'sage'`）。三态静息配色：sage `#C2410C/#F5A623`（默认）、command `#B45309/#FBBF24`、madness `#9A3412/#EF4444`；`switching` = 信号弧呼吸。

---

## 六、未闭合 / 不可判定项

| # | 项 | 性质 | 说明 |
|---|---|---|---|
| 1 | WP4 整体闭合 | **未闭合** | 本叶 = 代码 + 通道 A 纯逻辑/静态；闭合需组级 lead 合并 + GN-004（+ 需要时的渲染/活测通道） |
| 2 | 三态渲染与点击（React 组件级） | **未取证** | 按本叶口径「测试只测纯逻辑、不渲染 React 组件」；`renderer-browser` 渲染/点击/`data-eureka-tier` DOM 断言待渲染面任务 |
| 3 | hook 运行时行为（锁定时序 / 定时器清理 / 异步 reject 回滚） | **不可判定** | jsdom 下 React 19 双实例（§4.8）不跑 hook；仅静态审阅 + 纯函数单测覆盖 |
| 4 | 三态接入点（谁消费 `useToggleTransition`） | 待 WP5/WP6 | 本叶未接 `permissionModeTool`/`AgentModal`/`MadokaSwitch`（不属本叶写面） |
| 5 | `typecheck:web` 预存在 2 错 | 外部残留 | `R2C1DetailSafe.r2c1.test.tsx` → `modules/模块12` `clusterIso` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`；文件 mtime 2026-10-25，非本叶写入，需模块12/WP owner 处理 |
| 6 | 变更档 status 未推进 | 非本叶写面 | `.trae/documents/20261101_模块8_三态拨动与Madoka开关.md` 属 `.trae/**`（禁写），需变更档 owner 依 rules-6 填写结果章节 |
| 7 | `prettier` 格式检查 | 不可判定 | 仓库顶层无 `prettier` 可执行（`ERR_PNPM_RECURSIVE_EXEC_FIRST_FAIL`）；eslint 面已绿 |

---

## 七、禁区确认（是否未触碰）

| 禁区 | 状态 |
|---|---|
| `components/Eureka/madokaCore.ts` | ✅ 未写（仅被 `EurekaToggle` import `deriveVisual`，方向不变） |
| `MadokaSwitch.tsx` / `useMadokaMode.ts` | ✅ 未写（只读；静态断言证明其两态消费面未变） |
| `Sidebar.tsx` / `Tab/TabContainer.tsx` / `AgentNavbar.tsx` | ✅ 未写 |
| `public/**` / `modules/**` | ✅ 未写（`modules/模块12` 仅只读排查 typecheck 预存在错误） |
| alias 三文件（`electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts`） | ✅ 未写（新测试落 `src/renderer/**`，被现有 `renderer` project include 覆盖，无需改配置） |
| `.trae/**` | ✅ 未写 |
| 其它 cherry 文件（`i18n` / `config/agent.ts` / `permissionModeTool.tsx` / `AgentModal.tsx`） | ✅ 未写（属 WP5/WP6） |

> 本叶全部写操作 = 上述 4 个源/测文件 + `test_reports/f26/wp4_toggle/**`。
