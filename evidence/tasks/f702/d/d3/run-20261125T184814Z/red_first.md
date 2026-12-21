# Red-first 两跑（D3 · W4-02 看门狗证据源改 canonical /state）

> 判据红先证（rules-MDLT §五）：新增判据用于判绿前，须先证能红（反事实失败）+ 正向通过。
> 测试文件 = `src/main/services/agents/services/__tests__/EurekaAgentService.d3WatchdogStateSource.test.ts`（新增）。
> 运行器 = `run_vitest_main.py`（node.exe 经 python subprocess；代码级时间墙 + 心跳；非 PIPE）。

## RED — 对**改前**源码（证据源重放 `/message`）

- **改前代码完整性**：RED 前把 EAS 还原为改前版本并校验 sha256 =
  `C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37`（与 D4 P0 `sha256_pre` 一致）——
  证明 RED 跑在**逐字改前**代码上。
- 证据：`p1/red_d3_vitest.txt`（+ `.vitest.log`）。
- 结果：`Test Files 1 failed (1)` / `Tests 3 failed (3)`，`EXIT_CODE=1`。

失败用例（改前反事实）：

- **m1**（90s 零事件不重放 `/message`）：改前对账命中 `/message`（`messageFetches>0`）、`stateFetches=0`
  ⇒ `/message 请求计数必须为 0` 断言失败。
- **m2**（证据源不可用 → 失败关闭、不静默放行）：/state 不可达时改前仍重放 `/message`（返回“假完成”）
  ⇒ `outcome='settled'`（静默 resolved），断言 `toBe('rejected')` 失败。
- **m3**（canonical 只读消费）：改前不看 `/state`，`/message` 返回 `[]` ⇒ `'stalled'`（期望 `'completed'`），
  且 `stateFetches=0`（期望 1）——断言失败。

## GREEN — 对**改后**源码运行

- 证据：`p3/green_d3_vitest.txt`（+ `.vitest.log`）。
- 结果：`Test Files 1 passed (1)` / `Tests 3 passed (3)`，`EXIT_CODE=0`。
- m1：仅 GET /state、`messageFetches=0`；m2：/state 不可达 → 3 次重试后 `settleReject`（`rejected`）、`messageFetches=0`；
  m3：confirmed terminal ⇒ completed、running/pending ⇒ busy、仅 GET、零 /message。

## 回归（证明无副作用）

- `p3/regression_r15bc_timing_vitest.txt`：`r15bc`（C-1 迁移为 canonical 映射 6 + 集成 1）+ `timing`（T-01 迁移 3 例）
  = **2 files / 48 tests PASS**。
- `p3/regression_broad_vitest.txt`：subagentRestoredReplay / getHistoryEnvelope / saveAllOrder / f20b3 / f20b3nest /
  f20b4m / identityPassthrough / d1KernelBaseUrl / r17Fix / r1AbsentUnknown / d4runningstate / kernelMirrorR17 /
  d2HotWatchIncremental = **13 files / 123 tests PASS**。
- `p2/typecheck_node.txt`：`tsgo --noEmit -p tsconfig.node.json` = `rc=0`。
- `p4/c13_post_vitest.txt`：c13 P-1 既有残差复跑（见 verdict §五 归属）——`1 failed | 12 passed`，delta 161ms（改前 159ms，
  非 D3 引入/未修复）。
