# GN1 · module13 前端「星轨页未启动」粘滞态自愈 + 红先证

- 支线：Eureka 启动修复组 · 第二波 · GN1（前端自愈）
- 角色：叶（只改 module13 react 源码 + 新增测试；不 build dist，不触 cherry/public/kernel）
- 时间：2026-12-08

## 1. 根因（复核确认）

`modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx`

- `loadSummary` 仅由 `useEffect([loadSummary])` 在**挂载时跑一次**；失败 `setSummaryState('unreachable')` 后**无重试**。
- `handleTrigger`：`summaryState==='unreachable'` → toast「星轨页未启动：请运行 serve.py」且不打开。
- chatbox lazy 下 8779 随 engage 后守护晚起（实测进入 eureka ~5.5min 后才起）→ 首探已失败且永不重探，晚起也不自愈。

## 2. 变更文件

- 改：`modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx`
- 增：`modules/模块13_Homura-s-gun锚点契约/ui/react/src/__tests__/selfheal.h13b.test.tsx`

### diff 摘要（HsgEntry.tsx，纯新增式最小改动）

- `HsgEntryProps` 新增可选 prop `summaryRetryMs?: number`（默认基准 1500ms；测试传小值）。不改任何既有必填 props。
- 新增常量：`SUMMARY_RETRY_MS = 1500`、`SUMMARY_RETRY_MAX_MS = 5000`、`SELFHEAL_MARKER = 'hsg-selfheal-v2'`。
- 新增 refs：`retryTimerRef`（重探定时器）、`retryStepRef`（退避步数）、`disposedRef`（卸载守卫）、`probeRef`（供定时器回调的探测入口，打断 probe↔schedule 循环依赖）。
- 新增 `clearRetryTimer` / `scheduleRetry`：单发 `setTimeout`（非无界 `setInterval`）自调度重探；`delay = clamp(base * 2^step, base, 5000)` 温和退避。
- `loadSummary`：探前 `clearRetryTimer`；成功→`ready` + 重置退避步数 + 清定时器；失败→`unreachable` + `scheduleRetry`；`.then/.catch` 均加 `disposedRef` 守卫防卸载后 `setState`。
- 新增 effect：`probeRef.current = loadSummary`（卸载复位为 noop）。
- 卸载 cleanup effect 扩展：`disposedRef=true` + `clearRetryTimer()`（cache ready/message 定时器清理不变）。
- overlay 根 div 新增 `data-hsg-selfheal={SELFHEAL_MARKER}`。

### 未改（保持既有语义）

- iframe 默认 `src='http://127.0.0.1:8779/'` 未改；`?source=prokaryon` 仍非默认。
- handshake timeout / toast（unreachable 点击仍提示 serve.py）/ body overflow / Esc / 焦点归还 全部保留。

## 3. marker

- 字符串：`hsg-selfheal-v2`
- 定义：`HsgEntry.tsx:53` `const SELFHEAL_MARKER = 'hsg-selfheal-v2'`
- 运行时使用位置：`HsgEntry.tsx:349` overlay 根 `<div data-hsg-selfheal={SELFHEAL_MARKER}>`
- 说明：字符串在 JSX 属性值中被引用，构建（含 esbuild minify）会保留为 `"hsg-selfheal-v2"`；group lead 可在 `ui/dist` 与 `out/renderer` grep 该串验证已进包。

## 4. RED（未改源码）

命令（经 Python subprocess 调 node.exe，root=ui）：
```
node node_modules/vitest/vitest.mjs run react/src/__tests__/selfheal.h13b.test.tsx
```

关键输出：
```
selfheal.h13b.test.tsx (2 tests | 1 failed)
× first probe fails, then recovers to ready without remount and stops retrying  2055ms
  → waitFor timeout: self-heal -> ready without remount
  Test Files  1 failed (1)
       Tests  1 failed | 1 passed (2)
```

结论：修复前「首探失败后自动 ready」判据确实失败（永远 unreachable），判据具备区分力。

## 5. GREEN（修复后）

新测试命令同上，输出：
```
selfheal.h13b.test.tsx (2 tests) 458ms
  Test Files  1 passed (1)
       Tests  2 passed (2)
```

module13 全套（root=ui）：
```
node node_modules/vitest/vitest.mjs run
Test Files  6 passed (6)
     Tests  42 passed (42)
 Duration  6.60s
```

- 基线（改动前）：5 files / 40 tests passed。
- 增量：+1 file / +2 tests（新增 selfheal 用例）；其余 40 全绿，含 `unreachable summary blocks opening a blank iframe and shows a toast` 与 `redfirst entry_iframe_targets_8779`。
- 类型自检：`node node_modules/typescript/bin/tsc --noEmit` → RC 0（无输出）。
- **未执行 `vite build`**：`ui/dist` 属 GN2 构建/staleness 写面，遵守「互不写重叠」契约；dist 进包 grep 交由 group lead / GN2。

## 6. 残余 / 不确定（三值）

- GN1 本叶闭合范围：已闭合（源码自愈 + 红先证 + 全套不回归）。
- 不确定性（不属于本叶）：真实 8779 晚起约 5.5min 的端到端时序未在本叶实测（需真实 chatbox lazy + 守护拉起，属第二证据源/group lead 活测）；本叶仅以 mock fetch「首失败→后成功」证明自愈逻辑正确。
- dist 进包未验证：由 GN2/group lead 构建后 grep `hsg-selfheal-v2` 落定（本叶不写 dist）。

## 7. 判定

GN1「先 fail 后 8779 恢复 → 自动 ready」逻辑：**PASS（本叶闭合范围内）**。
不宣称整体（含真实端到端 / 构建进包 / 治理整体）闭合——归 group lead 独立验收。
