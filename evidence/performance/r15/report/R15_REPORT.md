# R15 终止链报告 · 停止作用域与集群树身份

> 基线：R13.5c（n=21）/ R14.5（n=18）｜生成 2026-11-18T17:09:48｜只读数据再分析（未跑 live / 未启 dev）。
> `BLOCKED`/`UNDECIDABLE`/`NOT_RUN` 只说明未取得可判定证据，既不证明通过也不证明失败。

## S0 一页结论

**R15 修好了什么**：canonical/terminal 已真正送达（21/21 清 busy、historicalSuppressed=0、valid 内 canonical 42）；post_idle p50 从 E5R 1017.5 → **65.0**。

**没修好什么**：A-2 `fast` 0/21（口径待裁）；A-3 p95 196>100 且 4/21 尾；泵 churn；A-1 BLOCKED；W3 未启动。

三句可直接复述：
1. **A-2**：canonical/terminal 已真正送达（21/21 清 busy、historicalSuppressed=0），但结算路径 `fast` 0/21（bounded-fresh 20 + fallback-fresh 1）⇒ 字面 FAIL，口径待裁。
2. **A-3**：p50 65ms（E5R 1017.5 → 65），但 p95 196ms>100 且 4/21 尾 ⇒ FAIL；尾部已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 主进程 fresh），代码根因未钉死。
3. **下一步**：先裁 E14-U1/U2，再另立核/泵尾延迟叶，W3 未启动。

| 项 | 状态 |
|---|---|
| W0 语义冻结 | 已闭合 |
| W1 停止链 | 未闭合（A-1 BLOCKED / A-2 FAIL / A-3 FAIL / A-4 PASS(契约层，live 未覆盖)） |
| W2 集群树 | 已闭合（E1/E2/E3） |
| W3 R14-C | 未启动（C-1..C-5 = NOT_RUN） |
| D-1 / D-2 | 本报告满足 / manifest + F40 |

## S1 R1–R15 总曲线

![fig1](charts/r15_fig1_dtotal_rounds.png)

| 轮 | D_total p50 | n | 口径/标注 |
|---|---:|---:|---|
| R1 | 1553.3 | 12 | baseline（pre-O1） |
| R2 | 2080.1 | 52 | pre-O1 pooled |
| R3 | 2080.1 | 52 | estimate / no new live（同 R2 样本） |
| R4 | 636.0 | 10 | post-O1 |
| R5 | 475.0 | 8 | O2/O3 |
| R6 | 535.1 | 22 | O5 binary rebuild |
| R7 | 597.4 | 20 | P1-a/P1-b/P2/F6 |
| R8 | 485.0 | 25 | P1-b default OFF |
| R9 | 753.4 | 31 | fresh dev-45 |
| R10 | 363.4 | 21 | renderer 主线程减负四项 |
| R11 | 317.8 | 21 | B_render 收口/收窄 |
| R12 | 355.2 | 9 | ON arm；small-scale（<300 未达，停止规则） |
| R13 | 439.6 | 21 | N++（ON） |
| R13.5c | 352.1 | 21 | 直接拆段（per-sample D_total） |
| R14 | 1439.8 | 20 | observed_with_retries；spec 违规（no_retry）→ campaign UNDECIDABLE |
| R14.5 | 1192.4 | 18 | 只读取证；no retry；owner 全程不变 |
| R15 | 未采 | 21 | D_total 未测（仅 A-2/A-3） |

> R15 缺口：仅采 A-2/A-3，D_total 未测 ⇒ 图上灰虚线标“未采”，不补点（`series.D_total.R15 = null`）。

## S2 分量曲线

![fig2](charts/r15_fig2_components_rounds.png)

![fig2b](charts/r15_fig2b_preflight_postidle.png)

括号口径：R9/R10 的 D_commit/D_DOM 为 B_render 内部分量，空心点 + 脚注。缺口：R1–R5 无 A/B；R12 无 A/B 汇总；R11 无 A_main；R15 仅 post_idle。

## S3 R15 专章

- 样本账：attempted 53 / valid 21 / invalid 32（ui_anchor_zero 9 / sample_wall 7 / route_mismatch 4 / child_cherry_map_missing 3 / 空 status 9；F40 BLOCKED resource 6 / STALL 3）。
- 栈：测试核 23334（PID 40832）/ 专用桥 8772（PID 39112，guard 37136）/ dev-64（vite 5237 / cdp 9397 / api 23397）；共享 8770/23336/23333/4096 只读，owner 前后一致。
- 桥计数（cleanup 前）：native 176 / canonical 73（valid 内 42）/ legacy 73 / unavailable 0 / duplicate 30 / historicalSuppressed 0 / pumpConnects 1868 / reconnects 5753 / backfills 5753 / gaveUp 0 / nativeUnavailable 3678 / freshRequests 21。
- A-2：fast 0 / bounded-fresh 20 / fallback-fresh 1；terminal_clear 21/21（均在帧后）。
- A-3：n=21；min 0 / p50 65 / p95 196 / max 234；4/21 ≥100ms。

## S4 4 个尾样本

![fig3](charts/r15_fig3_a3_distribution.png)

![fig6](charts/r15_fig6_tail_segments.png)

| case | post_idle | 归因段 |
|---|---:|---|
| c03 | 100.0 | 主进程 fresh 复核（kernel_clear 62.2 在窗口外；终止清 busy 帧后 +210ms） |
| c07 | 109.0 | 核 busy 清除 42 + 发帧 67（终止清 busy 帧后 +1613ms） |
| c16 | 196.0 | 核 busy 清除 70 + 发帧 126（终止清 busy 帧后 +8085ms） |
| c18 | 234.0 | 核 busy 清除 69 + 发帧 165（终止清 busy 帧后 +1035ms） |

> 结论口径：**已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 为主进程 fresh 复核），但代码根因未钉死。**

## S5 A-2 结算路径

![fig4](charts/r15_fig4_a2_branches.png)

canonical/terminal 已真正送达，但结算由 bounded fresh 复核驱动（每案 freshRequests=1），不是 fast 分支；fallback ageMs≥1200 仅 1/21（c28 age 5365）。

## S6 R14.5 vs R15

![fig5](charts/r15_fig5_r145_vs_r15.png)

post_idle p50 852.5→65.0 / p95 1395.8→196.0 / max 1531.0→234.0。**不同栈 / 不同轮，不可直接配对相减**，仅作方向性。

## S7 R15 验收矩阵

**PASS / FAIL 组**：A-2 FAIL · A-3 FAIL · A-4 PASS(契约层)。

**BLOCKED / UNDECIDABLE / NOT_RUN 组**：A-1 BLOCKED · C-1..C-5 NOT_RUN。

W0 已闭合 · W1 未闭合 · W2 已闭合 · W3 未启动。D-1 满足 · D-2 manifest+F40。PASS/FAIL 与 BLOCKED/UNDECIDABLE/NOT_RUN 分列。

## S8 残余与下一步

1. A-2 口径冲突（E14-U1）待裁；2. A-3 尾部 4/21（E14-U2）；3. 泵 churn（reconnects 5753 / nativeUnavailable 3678 / drops 522，E14-U3）；4. 无效案 32/53（E14-U4）；5. A-1 共享核未重启（G-3）；6. E12 lease 回收未部署共享核；7. P0 E5R 批作废；8. W3 未启动（C-1..C-5）；9. TX-7 `run_start_seq` 投影漂移（Q-4，不计 R15 绿）。

> **P0 事故**：E5R 批 c16–c18 实测 **316.7s > 300s** 且未获该轮授权 ⇒ 该批**作废、不得作为证据**（§4.13 v46 第一等时间墙违规；非本 E14 批）。

## S9 数据源与复算

复算：`python test_reports/r15/report/make_r15_report.py`；R15 原始：`python test_reports/r15/_harness/e14/run_e14.py --aggregate`。详见 `manifest.json`。

> 页脚：只读再分析，未跑 live；PASS/FAIL 仅限本报告判据与样本范围；BLOCKED/UNDECIDABLE 不得读成产品绿。
