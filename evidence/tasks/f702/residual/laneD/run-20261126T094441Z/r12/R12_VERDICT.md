# R-12 · C1 `drift` 故障注入 → 由 `UNDECIDABLE` 转**机制级可判定**

> 真实核从不返回畸形 `/session/{id}/state`，故 C1 的 `drift` 在 live 侧只能 `UNDECIDABLE`。
> 本叶用 fake kernel（`httpx.MockTransport`）注入多种形状漂移，对 **PRODUCT** 定向读断言 fail-closed，
> 使 drift **转为机制级可判定**（无需真核）。

## 注入用例（`r12_drift_inject.py` / `r12_drift_inject.json`）

漂移形态（任务指定）：非 object（数组）、会话映射条目非 dict、**缺 `state`**、`state` **类型错**（int / list / null）。
良性对照：正常 busy / idle / terminal、**多未知键**（add-only，必须仍读对 busy）。

## 结果（两读面分别断言）

### `fetch_session_busy`（C1 busy 定向谓词）— **FAIL（fail-open 缺陷被注入暴露）**
- fail-closed 的：`drift_array`、`drift_sid_nondict`（→ `KernelShapeError`）。
- **未 fail-closed（静默返回 `False`，当 idle/unknown）**：
  - `drift_missing_state` `{"session_id":...,"version":1}`
  - `drift_state_int` `{"state":123}`
  - `drift_state_list` `{"state":["busy"]}`
  - `drift_state_null` `{"state":null}`
- 根因（`modules/模块0_核适配层/u0_kernel_adapter.py:2046-2057`）：`state` 非 str 时落到旧 status 表兼容分支
  `frame.get(session_id)`；`None → return False`（把「缺 state / 类型错」当成「会话不在 = 不繁忙」），
  未 fail-closed。
- 良性对照全绿：`ok_busy/ok_idle/ok_terminal/ok_busy_extra_unknown`（多未知键不误伤）。

### `fetch_session_state`（canonical 定向读）— **PASS（5/5 fail-closed）**
- 同一批漂移 → 全部 `TerminationError(TX_UNAVAILABLE)`（`_tx_state_from_compat` 对非 idle/busy/terminal 一律
  `TX_UNAVAILABLE`，不猜）。⇒「C1 等定向读 fail-closed」在 canonical 读面成立。

## 判定
- **drift 状态：`UNDECIDABLE` → `DECIDABLE(mechanism-level injection)`**（已可逐形态判定）。
- **R-12 产品收口：未闭合（FAIL）**——`fetch_session_busy` 对「缺 state / 类型错」fail-open。
- 该文件不在本叶写面（`T-adapter` **仅测试用**；纪律只许写 exec/router/http 三个产品文件）→ **不自行改**，
  随附**最小 fail-closed patch**（`R12_PROPOSED_PATCH.md`），需 adapter owner / 人类授权后应用。

## 应用补丁后的期望（红先证口径）
- 4 个静默漏点转 `KernelShapeError`；`drift_array` / `drift_sid_nondict` 保持 `KernelShapeError`；
  旧 status 表兼容（`{session_id: {"type": ...}}`）保留；`ok_*` 全绿 → 本 probe verdict 转 `PASS`。

## 复算
```
python test_reports/f702/residual/laneD/run-20261126T094441Z/r12/r12_drift_inject.py   # 当前 exit=1 (FAIL, 缺口在案)
```
