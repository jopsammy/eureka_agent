# PRE-EXISTING 失败：TX-7 schema_projection_consistent（非本改动）

## 现象
`test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract` → `green 4/5`。
失败断言（`tx7_green_isolate.txt`）：
```
_green_schema_projection_consistent
  assert f["keys"]["view_adapter"] == f["schemas"]["view_props"]   # line 322
```
其中 `view_adapter = sorted(kernel._TERMINAL_VIEW_KEYS)`（adapter 必需键），
`view_props = sorted(terminal_view.schema.json properties)`（public schema 属性）。

## 根因（本次实测 diff，`tx7_schema_diff.txt`）
```
adapter_only = []
schema_only  = ['run_start_seq']
adapter_n = 22   props_n = 23
optional_keys = ('run_start_seq',)
```
即 public schema `terminal_view.schema.json` 含 `run_start_seq`，但 adapter `_TERMINAL_VIEW_KEYS`
（必需键，22）未含它（它被登记在 `_TERMINAL_VIEW_OPTIONAL_KEYS`）。

## 归属判定（非本 laneF 改动）
- 本叶改动仅 `u0_kernel_adapter.py:1102-1312`（prewarm/就绪闸门），**未触碰** `_TERMINAL_VIEW_KEYS`
  （adapter:~3320 区段）与 `public/schema/**`。
- 该漂移源自 C3-FIX（2026-11-26，`run_start_seq` optional 键引入）与 public schema/adapter 必需键集
  的既有不一致；属 schema owner / C3-FIX 支线范围。
- 本叶按禁令不改 `public/**`、不改终端视图键集，故记录为 **pre-existing 未闭合**，不由本叶收口。
