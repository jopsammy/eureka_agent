# F3-A r3 通道 A 证据索引（2026-11-07）

> 主题：`IpcChannel.js` 与 `.ts` 同步守卫 + main/renderer 回归。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`。

## 结果

| 项 | 值 | 证据 |
|---|---|---|
| GREEN | shared 2 passed；main 14 passed / 1 skipped；renderer 17 passed / 1 skipped | `adapter_green/`（run `20261107T014056Z_33192`） |
| RED | guard 反事实 AssertionError；main/renderer 红先证 AssertionError | `adapter_red/`（run `20261107T014115Z_31544`） |
| 墙 | case 120s / whole 120s / step 30s / stall 30s | `summary.json` |
| 资源 | child RSS max ≈415.7MB；avail min ≈11573.5MB；无 BLOCKED(resource) | `resources.json` |

红先证要点：`GUARD_RED_FIRST green=True stale_green=False expect_raise=True ok=True`
（把 `IpcChannel.js` 的 `EurekaApplyTier` 行删去构造 stale 变体，反事实断言必须抛 `AssertionError`）。
`RED_FIRST_EXPECTED_FAILURE_OK[main]=True`、`[renderer]=True`、`RED_FIRST_ALL_OK=True`。

## 复现

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/mdlt_r3/channel_a/run_green.py `
  --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/mdlt_r3/channel_a/adapter_green"

python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f26/f3_ui_only_20261107/mdlt_r3/channel_a/run_red.py `
  --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f26/f3_ui_only_20261107/mdlt_r3/channel_a/adapter_red"
```
