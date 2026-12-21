# C3 实现段（P2）

## 产品改动：**0 行**（有意停手于跨写面边界）

- `u0_http_bridge.py` sha256 与本叶开工前**逐字节一致**（`33FFFFECC6509D87…BF1D3A9`，mtime 2026-11-25T17:09:33 未变）。
- `u0_kernel_adapter.py` sha256 未变（`1D173353A1EFD1C6…A16FEF`；本叶仅未触碰）。
- `public/**` 三文件 mtime 未变（session_state_view / terminal_view 2026-11-16；event_envelope 2026-11-25 15:34 为本叶开工前既有）。
- 注：`session/execution.py` mtime 于 19:03:29 变化（sha `37429ED…`→`A085AAF…`）——**非本叶改动**，系并行支线 **B9（T-exec 车道，face-tasks v5 同波次）** 编辑；本叶的 in-process 桥测试用 fake 核，不依赖真实 execution.py。

## 为什么不改桥

「字面采信核返回的 `run_start_seq`」= 桥 `/state` 输出直接用核 `view.run_start_seq`。但：
1. adapter `_tx_validate_state_view` 对核 `/state` body 严格键核对，`run_start_seq` 不在 `_TERMINAL_STATE_VIEW_KEYS` → 未知键 → `fetch_session_state` 503（见 `p0/adapter_reject_runstart.json`）。
2. 故核值**根本到不了桥**；在桥内写「prefer kernel run_start_seq」是**死代码**（且属投机扩展，违反 demand-first）。
3. 让采信成立的前提在 **T-adapter**（`u0_kernel_adapter.py` 白名单 + 校验），属 A2/C1 写面，**不在 C3 的 T-bridge 令牌内**；跨写面须按 §4.15 协同 / 闸门包由上级裁。

→ 符合任务「停手返回闸门包」与「不得改 u0_kernel_adapter.py（除 provider 接线外）」纪律。

## 采信-等价（BP-4 路径）现状——已工作，无需改

- prompt 期从核 `last_event_seq`（`/state` 的合法字段）派生 run 起点 → BP-4；终态判定直接读 BP-4（0 次 `/state`）；`/state` 出口以 BP-4 填 `run_start_seq`（顶层+terminal）。
- 12/12 非 null、None→null 不封口——`p1/f40_green` 实证。

## 建议的后续（交 leader/人类裁，非本叶执行）

1. **T-adapter**（A2/C1）：`_TERMINAL_STATE_VIEW_KEYS` + `_TERMINAL_VIEW_KEYS` 增 `run_start_seq`，`_tx_validate_state_view` 增 `int-not-bool|null, ≥0` 校验；`_tx_terminal_view_from_event` 视需要透传。
2. 之后 **C3（T-bridge）** 再把 `_handle_native_session_state` 改为「核值优先、BP-4 回退」（采信）。
3. 附带排雷：若真实核 `/state`（module-i frame 含 `run_start_seq`）直连 adapter，当前会 503（白名单缺口）——须与 T-adapter 修复同批验证（本叶 live 腿 BLOCKED(kernel_window)，无法验证）。
