# C3 顶层指针：字面采信已解（C3-FIX）

> 本文件为 `test_reports/f702/c/c3/` 顶层**指针说明**，不覆盖旧 run。
> 旧 run（上轮 `BLOCKED`）保留原样：`run-20261125T190013Z/`（采信-等价 PASS；字面采信被 T-adapter 白名单阻断）。

## 解铃记录

- **C3-FIX run**：`test_reports/f702/c/c3fix/run-20261126T041702Z/`
- **结论**：**字面采信已解**（`已闭合`，机制级 + live；**待独立复核**）。
- **做了什么**：
  1. adapter：`run_start_seq` 作为**可选白名单键**纳入 `/state`/terminal 校验（native 不再 503）；
     `_tx_state_from_compat` / `_tx_terminal_view_from_event` 透出该字段（真实 compat 帧不再丢值）。
  2. bridge：终态 run 作用域改为**核值优先、BP-4 回退、两者皆无 -> None**；`/state` 出口核值优先；
     prompt 新 run 清核值缓存；**终态判定 `/state` 预读 = 0**（不复活白付）。
- **证据摘要**：
  - native 注入 200 + 值 5；compat 真实形状 200 + 值 5；`_bp3_run_scope` 核=5 覆盖 BP-4=40 → `rs5`；
  - m3 fallback/no-seal、m4 12/12、m5 `/state` 预读 0 全 PASS；
  - m7 live：隔离 prokaryon 核真实 `/state` 200，`run_start_seq=0` 被 adapter 透出；收尾端口/PID 清零；
  - R15 / BP-4 / C1 / A3 / E12 回归全 PASS。
- **P0 校正**：真实核 `/state` 是 **compat 帧（带顶层 `run_start_seq`）**，改前**不 503**（只是被 adapter 丢弃）；
  503 仅发生于 **native 注入**。详见 `c3fix/run-20261126T041702Z/p0/f40_p0/p0.json` 与 `p4/verdict.md §1`。
