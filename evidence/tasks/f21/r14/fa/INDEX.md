# F21 R14 Lane A 证据索引（test_reports/f21/r14/fa/）

## 报告与变更档
- `REPORT.md` — 修复报告（≤600 字）
- `.trae/documents/20261011_模块8_R14A_回合中断修复.md` — 变更档（rules-6；四章 + G⑥ 连带论证 + 最终结果）

## 快照（改前/改后）
- `snapshots_before/{turnConvergenceSentinel,connectionRecoveryCoordinator,messageThunk}.ts.before`
  （改前 SHA：`853B8D13…` / `3DF41312…` / `D5E5F2C6…`）
- `snapshots_after/*.after`（改后 SHA：`2C3496F0…` / `76365B1E…` / `EAF3E878…`）

## 红先证（预修跑红）
- `red_pre_sentinel2.txt` — sentinel：2 断言红（busy 误收敛 / blip 误 latch）
- `red_pre_r14a6.txt` — messageThunk 集成：3 断言红（SSE/频道 busy 落错误块 + 迟到终态未清理；FATAL 审计 0）

## 后修跑绿 + RED 反事实
- `green_sentinel.txt`（19P+4skip）/ `green_r14a.txt`（3P）/ `green_b3.txt`（24P+4skip）
- `redproof_sentinel.txt`（RED-FIRST 4/4 AssertionError）/ `redproof_b3.txt`（4/4 AssertionError）

## 回归（A/B 对照）
- `regression_messageStreaming.txt`（修后）/ `regression_baseline_prefix.txt`（修前源文件回植同注入）——失败文件集恒等（15 环境态文件）
- `regression_r12b.txt` / `regression_r12b_prefix2.txt`（6/7 vs 6/7；G-B1 恒败=环境）
- `regression_f17r4_env2.txt` / `regression_f17r4_prefix3.txt`（4/8 vs 4/8；余 2 项恒败=环境）

## live（MDLT，CDP 9333 热重载页）
- `fa2_repro_original_blip.py` + `.json` — l2 原脚本重跑：`REPRO-ALPHA-MISS` / `FA2-BLIP-NO-LATCH-GREEN`（113.5s）
- `fa1_repro_sustained_busy.py` + `.json` — 持续断（≥1拍）+busy：`REPRO-ALPHA-MISS` / `FA1-SUSTAINED-BUSY-GREEN`（115.0s）
- `fa3_repro_lateterminal_cleanup.py` + `.json` — idle 收敛→迟到终态清理：`FA3-LATE-TERMINAL-CLEANUP-GREEN`（errs 1→0+success；128.5s）
  （fa3 迭代 1 因 phase4 提前收口未观测迟到段，迭代 2 为权威证据）
- `fa0_preflight_reload.py` — 预检（页面 reload 保证修复码在场）

## 运行器与辅助
- `run_vitest.py` — 测试运行器（python subprocess / 无窗 / deadline 290s；REDFIRST=1 透传）
- `trace_idepanel_import.py` — `@ide-panel` 静态图触达链取证（环境退化归因）
- `append_note.py` — note §7.4 追加脚本

## 环境退化说明（分支级，另案）
R13B（10-11 02:26）module8 dist 重建后，凡 import messageThunk 图的 jsdom 套件在 collect 期
`@ide-panel`（→ dist → xterm.css）炸；另有 rolldown-vite 传递导入绕 mock 族噪声。已以
per-file 环境替身（`@ide-panel` / `window.electron` / `window.api.trace` / 具名 allowlist 过滤器）
恢复可运行性；过滤器仅吞 `MissingAPIError`/`DatabaseClosedError`（审计判据：`R14A_UR_FATAL` 出现次数=0）。
