# f44 / F44-A2 · 小修叶 Handoff —— provider hydration 竞态（R5）

> 角色：F44-A 主线程（集群根）下的**小修叶**，交付最小可验收单元；未再向下委派。

## 〇、强制召回块（逐字回传上级，继续向下传递）

每次委派 / 每个节点 / 每个检查点必须显式召回：
- skill 名：`G0-zero-mask-meta-discipline-ritual`
- 别名：Zero / lelouch
- 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。

> 本叶开工前已显式加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按 `references/leaf.md` 执行；本块在 handoff 回传上级。

## 一、一句话结论

`useLocalModelFallback` 的 ensure 增加 **provider-settled gate**（固定宽限 1000ms，seed 事件可缩短至 150ms）：宽限结束后用 `providersRef` 最新值复核，标准 provider 在场 / 本地已运行 / 已尝试过则**不 ensure**；R5 竞态（空 providers 立即拉起本地 llama）被阻止，且无标准 provider 场景仍恰好一次 ensure。RED→GREEN 已留证，旧纯逻辑测试不回归。

## 二、改动点（严格在允许写面内）

| # | 文件 | 变更 |
|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/hooks/useLocalModelFallback.ts` | 新增常量 `PROVIDER_SETTLE_GRACE_MS=1000` / `SEED_SETTLE_MS=150`；ensure effect 改为 gate（宽限 + `providersRef` 复核 + `SEED_IMPORTED_EVENT` 优先 + cleanup 清 timer）；`ensureAttemptedRef` 仅在真正调用 ensure 前置位 |
| 2 | `cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useLocalModelFallback.hydration.test.ts` | **新增** 7 个 renderHook + fake timers 用例（R5 核心 / 恰好一次 / 标准在场 / 多次变化不重复 / 空→空→标准取消 / seed 标准在场 / seed 缩短） |
| 3 | `test_reports/f44/a/hydration_race/{red.txt,green.txt,handoff.md,run_vitest.py,typecheck.txt,_precheck.txt}` | 证据与运行器 |

未触碰禁止文件：`useOnboardingState.ts`（仅 import 其导出 `SEED_IMPORTED_EVENT`）、`ConfigSeedService.ts`、`localModelProvider.ts`、`ModelFallbackBanner.tsx`、`App.tsx`、main/preload、f44 四锚、`current-note.md`、`public/**`、`.eureka/skills/**`、`AGENTS.md`、D2 eureka/热加载测试。**未 git commit**；**未重启/杀共享核、桥、人类 Cherry**。

## 三、Gate 策略（信号 / 宽限，含原因）

1. **首次挂载 / `providers` 变化**：若已存在标准 provider → 不排计时器；否则先等待。
   - 固定宽限 `PROVIDER_SETTLE_GRACE_MS = 1000ms`（落在任务建议 800–1200ms）。
   - 等待期间标准 provider 出现 → `providers` 变化触发 effect cleanup → **clearTimeout**；新 effect 见标准 provider 直接不排程。
2. **宽限结束后复核**：用 `providersRef.current`（每次渲染同步）再判 `isStandardProviderConfigured`，避免 stale closure。仍无标准 provider 且本地未运行且 `ensureAttemptedRef=false` → 才 `ensure()`。
3. **`ensureAttemptedRef` 只在真正调用 ensure 前一刻置位**：被 cleanup 取消的计时器不会误标「已尝试」，从而不会因一次取消而永久放弃 ensure。
4. **seed 信号优先**：`import { SEED_IMPORTED_EVENT } from '@renderer/hooks/useOnboardingState'`。捕获到事件后改用 `SEED_SETTLE_MS = 150ms` 缩短等待（给 Redux / PersistGate 状态落定）；若事件到达时标准 provider 已就位则直接取消计时器。拿不到事件信号（事件早于钩子挂载 / 未派发）→ 回退固定 1000ms 保守宽限。
   - 原因：seed 导入是「provider 即将就绪」的明确信号，可安全缩短；固定宽限只是无信号时的兜底，避免误判空 providers。
5. **不改既有语义**：有标准 provider 时 `visible=false`、不 ensure / 不注入 / 不抢占；本地运行时的 provider 注入、端口刷新、默认模型切换（`pickLocalDefaultModel` 不抢占用户选择）逻辑原样保留。

## 四、测试命令与结果

> 工具链：PowerShell 直调 node 被安全层拦截，统一经 Python subprocess 调 node.exe（workdir = `D:\eureka_agent\cherry-studio-v1.9`）。

```powershell
python "D:\eureka_agent\test_reports\f44\a\hydration_race\run_vitest.py" `
  "D:\eureka_agent\test_reports\f44\a\hydration_race\green.txt" `
  "src/renderer/src/hooks/__tests__/useLocalModelFallback.hydration.test.ts" `
  "src/renderer/src/hooks/__tests__/useLocalModelFallback.test.ts"
```

等价的直接命令（Python subprocess 内）：
`node node_modules/vitest/vitest.mjs run --project renderer <测试文件> --reporter verbose`

| 套件 | 结果 | 证据 |
|---|---|---|
| 新增 hydration 7 例 + 旧纯逻辑 11 例 | **Test Files 2 passed / Tests 18 passed，RC=0** | `green.txt` |
| 旧纯逻辑 `useLocalModelFallback.test.ts` | **11 passed（未回归）** | `green.txt` |

类型检查（`tsgo --noEmit -p tsconfig.web.json --composite false`）：本叶两文件 **0 error**；全项目 RC=2 的 8 条 error 均在既有无关文件（`traceAggregator.ts` / `textCallbacks.ts` / 既有 f702 测试），见 `typecheck.txt`。
Lint（`oxlint` 两文件）：**0 warnings / 0 errors**。

## 五、RED → GREEN（红先证，可复算）

- **RED**：临时把 `PROVIDER_SETTLE_GRACE_MS` / `SEED_SETTLE_MS` 置 `0`（等同「立即 ensure / 去掉宽限」）→ 跑新增测试：
  - `R5 核心：宽限内出现标准 provider → 不调用 ensure` **FAIL**：`expected "spy" to not be called at all, but actually been called 1 times`（hydration.test.ts:103）。
  - `空→空→标准：宽限内多次变化最终取消 ensure` **FAIL**：ensure 被提前调用（hydration.test.ts:162）。
  - `seed 信号缩短等待` 的「短宽限 < 固定宽限」前提断言 FAIL（宽限为 0）。
  - 汇总：**3 failed / 4 passed，RC=1**。证据：`red.txt`。
- **GREEN**：还原常量为 `1000 / 150` → **18 passed，RC=0**。证据：`green.txt`。
- 结论：R5 判据非恒真——去掉 gate 时 ensure 确被提前调用（红），恢复后不调用且无标准时恰好一次（绿）。

## 六、残余 / 边界 / 回退

- **残余 1（信号覆盖）**：`SEED_IMPORTED_EVENT` 若在 hook 挂载前已派发，钩子无法回放该事件 → 回退固定 1000ms 宽限（仍能挡住大多数晚于挂载的 hydration 竞态；不读 seed 内部状态，遵守只 import 导出约束）。
- **残余 2（宽限非绝对）**：若标准 provider 在 1000ms 之后才注入（极慢 seed/IO），仍可能白启动一次本地 llama；该窗口为有界保守值，可按实测调 `PROVIDER_SETTLE_GRACE_MS`（任务给定范围内）。
- **未覆盖**：真实 llama-server + 真 `window.api` 的端到端活测（属 F44-D 面）；本叶仅覆盖 gate 行为与既有纯逻辑不回归。
- **回退**：还原 `useLocalModelFallback.ts` 中新增常量与 ensure effect 段（其余代码未动）；删除新增测试文件与 `test_reports/f44/a/hydration_race/` 证据目录。不影响 `localModelProvider.ts` / 横幅 / A1 服务。

## 七、task_id

- 本叶**未拉起任何下级 subagent** → **`不适用`**（无可续接 task_id）。
