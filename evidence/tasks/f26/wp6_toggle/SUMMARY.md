# f26 WP6 · 启闭（madoka 层）拨动 —— 可测性/断言收口

> 执行叶：f26 WP6（Eureka Agent / cherry 渲染层）。日期 2026-11-02。
> 规格锚：`.trae/specs/f26-mode-switch-system/spec.md` §〇.1/§〇.3、§二 I6、§三 f26-C5；`topology.md` §三 WP6。
> 变更档：`.trae/documents/20261101_模块8_三态拨动与Madoka开关.md`。

## 一、结论（工程过程）

WP6 现状已由 f30 B6 D5b 落地（`MadokaSwitch` + `EurekaToggle` + `madokaCore` + `useMadokaMode` 两态启闭）。
本叶**不重写演出**，只做「适配 + 可测性/降级显式化」的最小改动：

| 文件 | 改动 | 说明 |
|---|---|---|
| `src/renderer/src/hooks/useMadokaMode.ts` | 新增 `MADOKA_TIMINGS`、`buildEnterPlan()`；`enter()` 内联算式改为复用该纯函数 | 默认行为不变（同算式同值）；时序常量集中为只读对象 |
| `src/renderer/src/components/Eureka/MadokaSwitch.tsx` | 新增 `resolveSwitchTitleKey(phase, enabled)` 导出纯函数并复用 | 文案选择逻辑原样搬出，title 结果不变 |
| `src/renderer/src/hooks/useEurekaEngage.ts` | **未改动** | 无需适配（不读写 madokaEnabled，不构成第二状态源） |

### 新增导出签名

```ts
// hooks/useMadokaMode.ts
export const MADOKA_TIMINGS: Readonly<{
  ARCS_ENTERED_MS: 900
  ARRIVE_SETTLE_MS: 1050
  LEAVE_MS: 520
  SEARCH_MS: 2540
  TO_CHATBOX_MS: 700
  ERROR_SETTLE_MS: 1300
  MADOKA_MIN_BREATH_MS: 1200
}>
export interface MadokaEnterPlan { minRemainMs: number }
export function buildEnterPlan(startedAt: number, now: number): MadokaEnterPlan

// components/Eureka/MadokaSwitch.tsx
export function resolveSwitchTitleKey(phase: MadokaPhase, enabled: boolean): string
```

### 硬约束核对

- **单一状态源**：`settings.madokaEnabled` + `runtime.madoka.phase` 未变；无新增布尔源（T5 静态扫描：属性写入仅 `store/settings.ts`（定义/reducer）+ `store/migrate.ts`（一次性 backfill）；`setMadokaEnabled` 引用仅 `store/settings.ts` + `hooks/useMadokaMode.ts`）。
- **上下文保持（I6）**：`leave()` 未改——不停核、不删/重建会话、保留 `navigate('/')`（T4 静态断言）。
- **机判锚**：`data-madoka-switch` / `-state` / `-phase` 与 `EurekaToggle` 装配未动（T3 静态断言）。
- 未起 dev、未打网络、未引入资源路径常量。

## 二、测试（交接状态 = 已闭合；通道 A WP6 片）

文件：`src/renderer/src/components/Eureka/__tests__/madokaSwitch.wp6.test.ts`（jsdom / renderer project）

| 项 | 结果 |
|---|---|
| GREEN（`test_reports/f26/wp6_toggle/pytest.txt`） | **14 passed / 14，exit 0** |
| 回归 `madokaCore.test.ts` + `toggleTier.test.ts`（`pytest_regression.txt`） | **28 passed，exit 0** |
| 红先证（`red_first.txt`，`WP6_RED_FIRST=1`） | **1 failed / 13 passed，exit 1**（T0 反事实断言失败，其余不变） |

命令：

```
python run_pnpm.py vitest run --project renderer src/renderer/src/components/Eureka/__tests__/madokaSwitch.wp6.test.ts
python run_pnpm.py typecheck:web   # 受既有无关错误阻断，见 §四
```

## 三、红先证判据

`WP6_RED_FIRST=1` 时，T0 把期望值改为 `-1`（反事实），实际 `buildEnterPlan(0,0).minRemainMs = 2100` → 必失败；
未设时同断言期望 2100 → 通过。两跑并存证明该判据**能红能绿、非恒真**（真实输出见 `red_first.txt`）。

## 四、未闭合项（必须显式）

1. **挂点残余：C5 可能不可达**——`components/app/Sidebar.tsx:74`（rail）与 `components/Tab/TabContainer.tsx:240`（tab）**未获授权，本叶未改动**；两挂点仍为 f30 既有落位（非本叶落位）。若挂点在上游被移除/改写，WP6 开关将不可达 → **C5 判据当前可能不可达**。
2. **无 live 证据**：本叶未起 dev / 未做 CDP（f26-C5 的「关=不可达 / 开=满血 / 上下文保持」端到端仍待通道 B MDLT）。
3. **契约残余（W0 缺口 R6）**：本叶仅静态证明 `leave()` 不删会话；「同一会话 id 的消息序列连续」尚无运行时证据。
4. **`typecheck:web` 未通过（与本叶无关）**：报错均来自既有 `pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx`（`clusterIso` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR` 导出），本叶 3 个源文件无 TS 报错；登记为既有缺陷，未越权修改。

## 五、禁区未触碰声明

`EurekaToggle.tsx` / `useToggleTransition.ts` / `madokaCore.ts` / `Sidebar.tsx` / `TabContainer.tsx` / `AgentNavbar.tsx` / `permissionModeTool.tsx` / `AgentModal.tsx` / `config/agent.ts` / i18n / `public/**` / `modules/**` / cherry 主进程 / alias 三文件 / `.trae/**` —— **均未改动**。

## 六、接续入口

- 上游：WP4「两态 `EurekaToggle` 现状」为回退基线。
- 下游：WP7（`test_reports/f26/wp7_capability/`）消费本叶启闭状态源；WP8 六组合矩阵与 C5 活测待挂点授权后补齐。
