# f43 P0 · 委派台账与结果（证据）

- 日期：2026-12-02
- task_id（逐字）：`ses_dc8206624ffeUD5JwbuIamgy9I`（general）
- 权威：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md`；采纳登记 `test_reports/f43/spec/GUIDE_ADOPTION.md`
- F7：`packaged_prewarm = blocked`（已审计）——缺 Python 运行时、`modules/模块0_核适配层`、`modules/模块i_EurekaProkaryon`、sidecar 可写落点、f44 本地模型 runtime；`electron-builder.yml` 未改；补齐走 F44 packaging
- Step 1 chatbox-only：n=2 PASS，82.4s / 107.1s；p50≈94.7s / p95≈107.1s；n<9 → UNDECIDABLE；≤20s 未达；chatbox_ready 由渲染层真实首屏主导
- 事件契约 `eureka-runtime-event/v0.1`（dev 侧）：`modules/模块0_核适配层/runtime_events.py`；字段 run_id/seq/phase_id/status/detail/evidence_ref/terminal/elapsed_ms；单测 5/5（含红先证）
- chatbox_ready 埋点：复用 App.tsx honest first-screen probe（module-top）→ dev stdout → runtime JSONL；主进程 owner 属 P1
- `--target {chatbox,eureka,full}` / `EUREKA_TARGET` opt-in；默认 full 不变；chatbox 不 eager 起 kernel/bridge/HSG/CUI；父 detach 按 pid+vite 就绪
- 默认行为/回归：默认不变；py_compile OK；`--status` 可用；P0 未改 cherry/TS（renderer 套件/HMR N/A）
- 证据：`test_reports/f43/p0/{F7_AUDIT,F1_F8_CHECK,EVENT_CONTRACT,P0_REPORT}.md`、`_runs/step1_c/**`；变更档 `.trae/documents/20261202_模块0_f43P0chatbox基线与F7审计.md`；`tasks.md §十六`
- 三值：P0 埋点/F7 审计/事件契约 = 已闭合（本波范围）；Step 1 性能目标 = 未闭合（n 不足 + 未达）；P1 入口 = EurekaRuntimeManager
