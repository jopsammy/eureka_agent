# R13.5a finalize 独立复核（只读重算）

- 复核角色：独立复核叶（只读；不改既有文件）
- 生成时间：2026-11-13（本机）
- 证据来源：raw 逐样本 `final_ledger_b_new.csv` / `final_ledger_b_new.json` / `stage_ledger_b_{old,new}.json` / `preflight_sublegs.json` / `pairing_audit.json`，以及 `redfirst/redfirst.json`、`f40/r13_5a_entry/**`、`summary/**`（summary 仅作对照）
- 复算方法：n=21，中位数 = 排序中位；p95 用线性插值（sorted, k=(n-1)*0.95），并与 nearest-rank 交叉核对（本数据两法结果一致）。全部数值从 raw 重算，未复用 summary.json 数字。
- 只读边界遵守：未启动任何栈/进程，未触碰共享核/桥/23333，未写任何既有文件；本文件为唯一写入。

## 一、逐项核验表

| # | 核验项 | 复算值 | 文档声称值 | 一致 | 备注 |
|---|---|---|---|---|---|
| 1 | `gap_A_minus_amk` 逐样本 p50 / p95 / min / max | 151.6 / 1333.8 / 35.7 / 1354.4 | 151.6 / 1333.8 / 35.7 / 1354.4 | 是 | n=21，来自 CSV 逐样本重算 |
| 2 | `A_main` p50 / p95 / min / max | 183.0 / 1360.8 / 52.7 / 1368.4 | 183.0 / 1360.8 / 52.7 / 1368.4 | 是 | 同上 |
| 3 | `preflight` p50 / p95 / min / max | 63.0 / 113.0 / 6 / 152 | 63.0 / 113.0 / 6 / 152 | 是 | 与 `preflight_sublegs.arms.b_new.r2p` 完全一致（63/113/6/152） |
| 4 | `post_idle_confirm` p50 / p95 / min / max | 67.0 / 1174.0 / 10 / 1234 | 67.0 / 1174.0 / 10 / 1234 | 是 | — |
| 5 | `frame_build_emit` p50 / p95 | 1.0 / 2.0 | 1.0 / 2.0 | 是 | min 0 / max 2 |
| 6 | `a_main_kernel_bridge` p50 / p95 | 23.0 / 39.0 | 23.0 / 39.0 | 是 | min 13 / max 47 |
| 7 | 8 段 p50 之和；文档是否明确“不可相加” | 和 = 164.0（≠151.6） | 164.0，且明确 `not additive` | 是 | `decision.md:14/35/110`、`report.md:27` 均写明“p50 分量不可相加（相加=164.0，不是 151.6）”；`summary.json` MF2 同述 |
| 8 | `recon_abs_err` 最大绝对值；恒等式性质 | 两臂 max abs = 1.0；`recon_abs_err == |emitted − t_frame_emit|` 逐样本 21/21 精确成立（与 stage_ledger `stage_times.emitted` 对算，最大偏差 0） | ≤1.0；恒等式 | 是 | 另验证：8 段分量逐样本之和 == `A_main` 21/21（容差 ≤1ms）；30ms 门确为结构性不可触发 |
| 9 | `A_main_kernel` 是否 21/21 落在 `stop_start..stop_end` 且同 session | pair_ok 21/21；child_kernel 同值 21/21；amk 长度 ≤ stop 段 21/21 | 21/21 配对 | 是 | `pairing_audit.n_ok=21`、`pick_anchor_counts.t_decide=21`、frame 负向项为空；final_ledger `pair_ok` 全 true |
| 10 | `stop_start_to_stop_end` p50：old vs new；p95 old vs new | old 111.0 / new 103.0；old 163 / new 1207 | old 111.0 / new 103.0；old 163 / new 1207 | 是 | 取自 `stage_ledger_b_old/new.json.summary`（n=21） |
| 11 | redfirst 是否 6/6、每条 red_ok+green_ok、是否含 F 项 | 6 条，all true，含 `F_pairing_window_session_must_reject_out_of_window`（red/green 均 true） | 6/6，含 F | 是 | `redfirst.json.all_ok=true`；C 已走 metric 路径（None + reason） |
| 12 | F40 唯一入口：PASS 1/1、墙 120/120/30/30、entry 是否含 build_summary+key_scan | PASS 1/1；case=120/whole=120/step=30/stall=30；源码确含两步 | PASS 1/1；120/120/30/30；含两步 | 是（含证据链缺口，见 §二） | 数值/配置均一致；但记录的 F40 运行早于脚本改动，两步未被该次 F40 证据覆盖 |
| 13 | 是否有 `unattributed_ms.value=0.0` 或“0ms 未归属=闭合”旧口径 | 无该等断言；仅见“旧判据/已否定”语境 | 无 | 是 | 一条旧阈值判据残留：`contract.md:16`（见 §二） |
| 14 | key 脱敏：`sk-` / `Bearer ` / API key 赋值形 等 | 严格模式 6 类（`sk-`、`DEEPSEEK_API_KEY` 赋值形、generic `api_key` 赋值形、`Bearer `、`gh_`、`AKIA`）扫描 45 文件 + 指定 e2e_result.json：**命中 0**；宽松 `sk-` 仅命中 `analysis/key_scan.py:17`（扫描器自身的正则字面量，非密钥） | 0 命中 | 是 | 未打印任何疑似密钥值；`deepseekapi.md` 仅在 `contract.md:80` 作路径注释引用 1 处，未见其值被复制（注：本行早先直接写出 env-assign 正则前缀，R1 复跑复扫时触发扫描器自匹配，已改写为散文形，扫描结论不变） |

## 二、独立发现（不一致 / 残留 / 缺口）

1. **F40 证据链缺口（对应 #12，非数值不一致）**：
   - 记录的 F40 case 证据 `f40/r13_5a_entry/**` 全部写于 `2026-11-13 21:23:29`；
   - 入口脚本 `analysis/r13_5a_entry.py` 的 `build_summary`/`key_scan` 两段是 `21:42:41` 才加入（MF9）；
   - 该次 F40 的 `progress.txt`/`stdout.log` 只含 reanalyze/stage_ledger/preflight/final_ledger/redfirst，**不含 build_summary / key_scan**；
   - `summary/summary.json`、`summary/key_scan.txt`、`summary/entry_result.json` 的 mtime 均为 `21:43:24`，晚于脚本改动且**不在该 F40 case 证据目录内**——说明定稿产物由其后一次未被 F40 适配器记录的运行生成。
   - 判定：源码“含两步”为真、summary/key_scan 内容有效；但 `MF9 detail` 中“single F40 case”所隐含的**单案覆盖**未被现有 F40 证据支撑。建议中层登记为追溯性缺口（不据此改判数值）。

2. **旧判据残留（对应 #13）**：`contract.md:16`（原文五问第 5 条）仍写「仍 >30ms 未归属 → `UNDECIDABLE`，不得进 R14」；同文件 `contract.md:70` 已明确宣告该判据因恒等式而**结构性不可触发、不可用**。属“保留原文 + 后文否定”的并存形态，不构成 “0ms 未归属=闭合” 的旧结论；但审阅时易误读，建议在 line 16 就地加“已作废，见 §5”标注。
   - 其余命中均为显式否定/FIXED 标签，不构成旧口径：`summary/gn004.json:21`、`summary/summary.json:48`（MF6 条目名/FIXED），`analysis/build_summary.py:156`、`summary/summary.json:406`（`not '0ms causal residual'`）。全树无 `unattributed_ms.value`。

## 三、复核判定

- 数值类 14 项：**全部复算一致**（无数字差）。
- 独立第二证据源结论：**`INDEPENDENT_CHECK=PASS`**（附 §二 两项非数值缺口：F40 单案证据追溯缺口 + contract.md:16 旧判据残留标注建议）。
- 不宣称 R13.5a 闭合：其结论为 CAUTION-PASS 级，preflight 子腿机制与 `post_idle_confirm` 机制仍为 `UNDECIDABLE`，与 summary `verdict_scope` 一致。

> **后续（2026-11-13，中层收口）**：§二.1 的 F40 单案证据追溯缺口（R-1）已由中层经唯一入口复跑闭合（`f40/r13_5a_entry_rerun_r1/`，run `20261113T141311Z_26524`：PASS 1/1、7/7 步、产物在案、82 文件 0 key）。本文件 §二.1 保留为**当时发现记录**，不回写。
