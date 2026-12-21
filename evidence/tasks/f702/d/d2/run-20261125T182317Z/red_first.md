# Red-first 两跑（D2 · W4-01）

> 判据红先证（rules-MDLT §五）：新增判据用于判绿前，须先证能红（反事实失败）+ 正向通过。
> 测试文件 = `src/main/services/agents/services/__tests__/EurekaAgentService.d2HotWatchIncremental.test.ts`（新增）。
> 运行器 = `run_vitest_main.py`（node.exe 经 python subprocess；代码级墙 + 心跳；非 PIPE）。

## RED — 对**改前**源码（固定 1000ms setInterval + 无 since/start + 无事件订阅）

证据：`p1/red_vitest.txt`（+ `.vitest.log`）。
结果：`Test Files 1 failed (1)` / `Tests 5 failed | 1 passed (6)`，`EXIT_CODE=1`。

失败用例（改前反事实）：
- `m2`：第二次热扫 URL 无 `start=`（收 `.../api/session?limit=200`）⇒ 断言失败。
- `m3`：第二次拉取仍 **200 行**（期望 20，增量未生效）⇒ 断言失败。
- `m1`：活跃 turn + 无事件 + 3.5s ⇒ 实测 **3 次**热扫（1Hz），期望 0 ⇒ 断言失败。
- `m2 事件驱动`：dispatch `session.created`（不推进定时器）⇒ 实测 **0 次**（无 tap），期望 1 ⇒ 断言失败。
- `m4`：安全间隔设 2000ms 但改前 1000ms 节拍 ⇒ 2000ms 内 **2 次**，期望 1 ⇒ 断言失败。

通过用例（非红判据 / 正向性质）：`m1 green`（空闲无活跃 turn ⇒ 0 请求）——改前亦成立（timer 未武装），作正向回归。

## GREEN — 对**改后**源码运行

证据：`p3/green_d2_vitest.txt`（+ `.vitest.log`）。
结果：`Test Files 1 passed (1)` / `Tests 6 passed (6)`，`EXIT_CODE=0`。
- m2 `start=<cursor>` 命中；m3 首屏 200 → 增量 20（1 请求/拍）；m1 活跃无事件 3.5s=0、空闲 10s=0；事件驱动 1 次；m4 2000ms 内恰 1 次、间隔内不叠加、下一间隔第 2 次。

## 回归（证明无副作用）

- `p3/regression_hotwatch_vitest.txt`：f19r4 + f20b4m + kernelMirrorR17 + delegationBackfill = **4 files / 41 tests PASS**（其中热扫三用例已从定时器驱动改为 `session.created` 事件驱动，语义/断言保持不变）。
- `p3/regression_d1_r17_vitest.txt`：d1KernelBaseUrl + r17Fix = **2 files / 18 tests PASS**（D1 不回退）。
- `p3/regression_broad_vitest.txt`：D1 16 文件集 + f19r4 + f20b4m = **18 files / 202 tests PASS**。
