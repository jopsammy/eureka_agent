# f43 S5 终局 warm 阻塞修复 · 委派台账与结果（证据）

- 日期：2026-12-02
- task_id（逐字）：`ses_dc8fe69a3ffel7BVM2L2jkyCvL`（general）
- 授权：S4 已授权 `EurekaAgentService.ts`；本波未新增 cherry 文件
- 修复：`F20-MIRROR-DIAG` 门控+节流+惰性字段；kernel-mirror 回填 idle-gate 延后 + 逐会话 `setImmediate` 切片 + `DEFER_TO_IDLE` 消融开关
- warm n=21：p50 64.11s / p95 73.39s，CI [62.66,68.89]；S4 119.9→64.1（−47%）；S1 39.3→64.1（+24.8s，CI[22.7,30.3] 不含0 = 共享核背压随数据增长漂移，非代码回退）；best 3 轮 28.6–31.9s
- 残差：`channels/GlobalEventStream.ts:270-303` `consume()` O(n²) `buffer.slice` + 无让出；核重放积压时 29s 空窗；module-top 3.4s 却 +72.5s 落盘
- cold n=21（20P/1F 单列）：p50 40.80s / p95 44.46s，CI [40.36,41.27]；vs S1 中位差 −3.11s CI[−6.75,−1.10]；≤24s 未达（自有核/桥冷启 14.2/13.7s）
- E2E（adapter 同 W2 口径 rss 3072，DUT 豁免在案；adapter 自身 31.6MB<1GB）：PASS 15/15，total 70.3s，renderer 56.7s
- 回归/HMR：main-process 146/146（16 套）+ 核心 53/53；HMR .tsx PASS（md5 复原）
- 红先证：S4 旧实现 RED 119.9s；同二进制 RED 消融（DEFER=0+DIAG=1）n=2 = 72.0s vs GREEN 64.1s
- 闸门（未自行扩写）：需第 9 个 cherry 文件 `GlobalEventStream.ts` 授权，改 `consume()` 为「索引游标免逐帧重切 + 每 N 帧 setImmediate 让出」（语义不变）；预计 warm 回落到 ~29s 档，再叠 ports 优化冲 ≤20s
- 证据：`test_reports/f43/speed/WARM_FIX.md`、`baseline_warm_s5.jsonl`、`baseline_cold_s5.jsonl`、`WARM_S5_stats.json`、`S5_stats.json`、`_ablate_red_s5.jsonl`、`_runs/e2e_s5_run1/`、`_runs/hmr_s5/`；变更档 `.trae/documents/20261202_模块0_f43warm主进程阻塞修复.md`；快照 `_backup/EurekaAgentService.ts.pre_s5`
- 三值：F20/回填修复 = 已闭合（本波范围）；性能目标 ≤20s = 未闭合；残差 GES O(n²) = 未闭合（授权外）
