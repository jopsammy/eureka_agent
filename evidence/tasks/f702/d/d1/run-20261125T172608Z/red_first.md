# Red-first 两跑（D1）

> 判据红先证（rules-MDLT §五）：新增判据用于判绿前，须先证能红（反事实断言失败）+ 正向通过。
> 测试文件 = `src/main/services/agents/services/__tests__/EurekaAgentService.d1KernelBaseUrl.test.ts`（新增）。
> 运行器 = `run_vitest_main.py`（node.exe 经 python subprocess；代码级墙 + 心跳；非 PIPE）。

## RED — 对**改前**源码（旧 `?? 'http://127.0.0.1:4096'`）运行
- 证据：`p1/red_vitest.txt`（+ `.vitest.log`）。
- 结果：`Test Files 1 failed (1)` / `Tests 6 failed | 1 passed (7)`，`EXIT_CODE=1`。
- 失败用例（期望拒绝却成功/缺 API）：
  - `s2` env 未设 → 期望 reject，实得 `resolved []`（经 4096 mock 成功）——暗路实证。
  - `s2b` env 未设 → `__resolveKernelMirrorBaseUrlForTest` 不存在（`typeof undefined ≠ function`）。
  - `s3` env 空串 → `resolved []`（脏值仍发请求）。
  - `s3b` env 非法 → `resolved []`。
  - `s5` / `s5b` 计数器 API 不存在（`get is not a function`）。
- 通过用例：`s2/s4`（env 设有效 4555）——与暗路无关，故改前后均绿（非红判据，作正向回归）。

## GREEN — 对**改后**源码运行
- 证据：`p3/green_vitest.txt`（+ `.vitest.log`）。
- 结果：`Test Files 1 passed (1)` / `Tests 7 passed (7)`，`EXIT_CODE=0`。
- 7/7 全绿：s2 / s2b / s3 / s3b / s2s4 / s5 / s5b。

## 回归（非 D1 判据，证明无副作用）
- `p3/regression_final.txt`：16 文件 / **191 tests 全 PASS**（含 D1 自身 + 所有核镜像读面 / stop 级联 / delegationBackfill / sessionStreamIpc）。
- **c13ShortCircuit P-1**（`p3/c13_*`）：该「预检腿②③并发首访 <100ms」计时断言在当前机器恒 162ms 失败。**已用对照实验证为既有失败、与 D1 无关**：临时把 resolver 还原为旧 `env ?? 4096`（`p3/c13_tempbaseline.txt`，TEMP 行已删除，`p4/integrity.md` 证），c13 仍 162ms 失败 ⇒ 非 D1 引入。根因为两腿计时/单飞时序（未在本叶写面内）。
