# raw

- wiring/：A0-wiring 原始证据（端口/进程/代码检索/MANIFEST/README 原文）。
- 无 live 臂 raw.jsonl：性能臂 SKIPPED(WIRING_FAIL)。

## P6 追加（2026-11-13，wiring 修复后）

- `raw/b_old/*.jsonl`：B-old 21 样本（旧核 4096 / 旧桥 8770），每样本一行；字段含
  4 段（frame_to_stream / stream_to_store / store_to_commit / commit_to_ui）、A_main、
  B_render、D_commit、D_DOM、identity、frame_burst、core_queue/sse_delta。
- `raw/b_new/*.jsonl`：B-new 21 个 A_main_kernel 样本（prokaryon 23336 / bridge 8771）
  + 2 个 probe smoke 样本（`UNDECIDABLE`，F34 A_main 无忠实器械）。
- `*.frame_delta.log`：该 case 的 dev stdout 帧日志增量（F20 terminal frame 审计用）。
- 旧文本中的 SKIPPED(WIRING_FAIL) 为修复前阶段记录，保留原样；现行状态见
  `analysis/arms.json` 与 `harness/RUN_LOG.md`。
