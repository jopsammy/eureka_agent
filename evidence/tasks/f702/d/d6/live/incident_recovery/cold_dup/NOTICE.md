# 协同通告 · 共享核 prokaryon@23336 受控重启（F702 面-D · 核冷面修复组）

- 时间：2026-11-26（本地）
- 事由：修复共享核冷面 `COLD_TERMINAL_DUPLICATE` 重复终态 error 环（~5s/次，`test_reports/kernel_stdout.log`）后，**需重启共享核以载入新冷面代码**。
- 授权：人类 2026-11-26（F702 面-D，「修缺陷 + 协调重启共享核」）。
- 影响面：**共享核 23336 被多支线 attach；重启会重置全部 attach 支线的核侧会话面**。共享桥 8770 与 HSG 8779 进程**不杀、不替换**（仅核重启；桥会短暂 `kernelChannel=down→up`）。
- 并行现状核查（§4.15）：
  - `test_reports/instances/OFFSET_REGISTRY.md`：近期专用 offset（30/46/48/49/50/60/65）均已 **RELEASED**，无「IN USE」专用实例。
  - `runtime_ports.json`（18:28）/`runtime_ports_dev-11.json`（13:28）为陈旧投影，无在飞 offset 实例活动。
  - 空闲内存 avail ≈ 13.8GB ≥ 6144MB。
- 动作（仅本组，按自身 guard/kernel PID 精确停启，不按名杀）：
  1. `python -m 模块0_核适配层.u0_kernel_standalone --stop`（停 guard + 其核，精确单 PID）
  2. `python -m 模块0_核适配层.u0_kernel_standalone --backend prokaryon --port 23336 --truth-db modules/模块i_EurekaProkaryon/data/truth_eureka.db --provider-contract modules/模块i_EurekaProkaryon/contracts/provider_contract.json --model-ref Cherry-deepseek/deepseek-v4-flash`
- 验证：`:23336/healthz=200`、桥 `:8770` `kernelChannel=up`；重启后 `kernel_stdout.log` **不再新增** `COLD_TERMINAL_DUPLICATE`（≥60s 观测窗，短周期单发检查）。
- 证据：`test_reports/f702/d/d6/live/incident_recovery/cold_dup/run-20261126T145328Z/**`
