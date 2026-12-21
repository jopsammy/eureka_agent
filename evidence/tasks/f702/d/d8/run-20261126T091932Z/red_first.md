# D8 红先证（两跑制）— RED 必红 / GREEN 必绿

> 判据（新增 = 定向探针命中 `/state` / 请求数 1 / 无假终态 / unavailable fail-closed）在用于判绿前，**先证明能红**：
> RED = 反事实断言（期望 `AssertionError`），GREEN = 正向断言（期望通过）。两跑同时成立 ⇒ 判据非恒真。

## 装置

- 目标：`src/renderer/src/services/messageStreaming/__tests__/turnConvergenceSentinel.d8Directed.test.ts`
- 项目：vitest `renderer`（jsdom；纯函数逻辑，无 React 渲染 ⇒ 不触 §4.8 React 双实例问题；**不是** renderer-browser）。
- 正式入口：`test_reports/_harness/test_entry_adapter.py`（`--rss-limit-mb 2048`，见 verdict §5 闸门 G-1）。
- node.exe 经 Python subprocess 调用（本机安全层拦截直调）：`run_vitest_renderer.py`。

## RED 跑（反事实；期望 4 条 AssertionError）

```
$env:F702_D8_REDFIRST="1"
$env:D8_VITEST_EXTRA="-t RED-FIRST"
python test_reports\_harness\test_entry_adapter.py ^
  --script D:\miniconda3\python.exe ^
  --script-arg <run>\run_vitest_renderer.py ^
  --script-arg <run>\p1_red_2048\red_vitest.txt ^
  --script-arg src/renderer/src/services/messageStreaming/__tests__/turnConvergenceSentinel.d8Directed.test.ts ^
  --case-id red --evidence-dir <run>\p1_red_2048 ^
  --rss-limit-mb 2048 --approval-ref "F702-faceD-D8 / AGENTS-4.16-renderer-2048" ^
  --case-timeout-s 110 --whole-timeout-s 115 --stall-s 35
```

结果（`p1_red_2048/`，`counts={'FAIL':1}`，`rc=1` 为**预期**）：4 条全 `AssertionError`——
```
RED-1 断言命中 /session/status：expected '…/session/ses…' to be '…/session/sta…'   （实为 /state）
RED-2 断言请求数=103：expected 1 to be 103                                          （实为 1）
RED-3 断言 busy+静默收敛['D_div']：expected [] to deeply equal ['D_div']              （实为不收敛）
RED-4 断言 unavailable reachable=true：expected false to be true                      （实为 fail-closed）
Tests  4 failed | 19 skipped (23)
```

## GREEN 跑（正向；期望全绿）

```
（不设 F702_D8_REDFIRST / D8_VITEST_EXTRA）
python test_reports\_harness\test_entry_adapter.py ^
  --script D:\miniconda3\python.exe ^
  --script-arg <run>\run_vitest_renderer.py ^
  --script-arg <run>\p3_green_2048\green_vitest.txt ^
  --script-arg src/renderer/src/services/messageStreaming/__tests__/turnConvergenceSentinel.d8Directed.test.ts ^
  --case-id green --evidence-dir <run>\p3_green_2048 ^
  --rss-limit-mb 2048 --approval-ref "F702-faceD-D8 / AGENTS-4.16-renderer-2048" ^
  --case-timeout-s 110 --whole-timeout-s 115 --stall-s 35
```

结果（`p3_green_2048/`，`counts={'PASS':1}`，`rc=0`）：`Tests 19 passed | 4 skipped`。

## 两跑成立判据

| 判据 | RED | GREEN | 结论 |
|---|---|---|---|
| 定向命中 `/state`（非 `/session/status`） | AssertionError（RED-1） | 通过 | 非恒真 |
| 请求数 = 1（非 103） | AssertionError（RED-2） | 通过 | 非恒真 |
| 无假终态（busy 不结算） | AssertionError（RED-3） | 通过 | 非恒真 |
| unavailable fail-closed | AssertionError（RED-4） | 通过 | 非恒真 |

`all_red = true`（4/4 反事实断言失败）；`all_green = true`（19/19 正向断言通过）。
