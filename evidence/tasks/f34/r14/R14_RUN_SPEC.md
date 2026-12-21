# R14 Run Spec（W20；父层冻结草案）

> 依据：`r13_5c/contract.md` + `r13_5c/report.md` + `r14/report_design/R14_REPORT_SPEC.md` + 人类 W20「现在跑 R14」。
> 本文件是**运行契约**，不是结果；R14 数据未产生前不得写入 HTML 结论。

## 1. 决策（对应 report_design O-1..O-8）

| # | 决策 |
|---|---|
| O-1 | 基线 = **R13.5c**（A_main p50 118.9 / B_render p50 190.6）；R13.5b raw 仅作 baseline，不当作 R14 样本 |
| O-2 | R14 范围 = A/B/C/D 四项；预算不足时按 A→B→C→D 降级，未跑项标 `NOT_RUN` |
| O-3 | R11 仅作附录 `BASELINE(R11)`，不与 R14 主图混算 |
| O-4 | R14-B 必须结构性触发 idle 缺失/`kernel_eof` 尾条件；未触发 = `UNDECIDABLE(target_not_exercised)`，不得报达标 |
| O-5 | R14-C 同构判据 = `layout_hash` 逐 case 完全一致；无同构证明不计收益；不启用 N++ 1-commit 漂移冒充 |
| O-6 | R14-A 目标 10–15ms 为 **p50 + 机制证据**（status_req_count 下降或 cache_hit 上升）；只有 p50 无机制 = `UNDECIDABLE(unattributed_gain)` |
| O-7 | R14-D G8 finish 词表未冻结前 = `UNDECIDABLE(vocab_unfrozen)`；G5 需双端点三时点；D_DOM 需 `commit_seq_len`/longtask |
| O-8 | 不重用 R13.5b raw 充当 R14 新样本；R14 必须新跑 n≥20 有效（不足 = `UNDECIDABLE`） |

## 2. 实例与边界

- **offset 60**：vite `5233` / cdp `9393` / api `23393`；tag `dev-60`。
- 共享核 `4096` / 共享桥 `8770` / 人类 Cherry `23333`：**只读 attach，不重启/不替换**；若必须自起核/桥，停手报告，不在本 spec 授权内。
- 绝不触碰隔壁 dev `8688`/`34464`、Homura UI `28548`；不按名杀；只按自起 PID 树清理。
- 单实例；F40 唯一入口；每 case ≤120s，whole ≤300s，step/stall 30s；R14 全 campaign 拆成 ≤5min 批次；超时按 `TIMEOUT/UNDECIDABLE`，不重试。
- 失败不重试；`BLOCKED`/`UNDECIDABLE` 不得写成 PASS。

## 3. 观测面与红先证

- 复用 R13.5b 直接插桩 marks / `per_sample_r135b` provenance；新增 R14-A status 端点 cache/hit 计数、R14-B mirror/abort confirmedAt、R14-C layout_hash、R14-D G5 双端点/G8/D_DOM。
- 红先证：
  - A：伪 `status_cache_hit=true` 无机制计数 → `UNDECIDABLE(unattributed_gain)`；
  - B：未触发 idle 缺失尾条件 → `target_not_exercised`；
  - C：微移 1px label → `layout_equiv=false`（同构判据能红）；
  - D：移除 terminal 事件 → G8 finish 缺失；伪 sid → G5 FAIL；注入确定性双 commit → `commit_seq_len==2`。
- 器械自检：offset/端口 owner、CDP 可连、注入命中、样本数、raw mtime；不满足 = `UNDECIDABLE`。

## 4. 产出

- `r14/raw/**`（每 sample timeline/dev stdout）
- `r14/summary.json`、`per_sample.json`、`verdicts.json`、`baseline.json`、`environment.json`
- `r14/R14_REPORT.html`（按 `report_design/R14_REPORT_SPEC.md` 模板；主图 M1–M7 + 必要辅图；自包含）
- `r14/REPORT.md`（方法与残余）
- `r14/verdicts.json` 必须含 Q1–Q7 + R14-A/B/C/D 四值；缺项视为失败。
- HTML 内 `baseline_id=R13.5c`；R11 仅附录；所有 `null` 显式 `null_reason`，不得当 0。

## 5. 判据

- 七类每类有效 n≥20，否则 `UNDECIDABLE`；若 campaign **已运行**但总有效 <20 = `UNDECIDABLE`；若 **F40 前置失败/资源门**，优先 `BLOCKED`（更保守，§6）。
- D_total <300ms = FAIL/PASS/UNDECIDABLE（按样本分布，不得单样本结论）。
- R14-A/B/C/D 各自四值；B 未触发尾条件 = UNDECIDABLE；C 无同构/缺 layout_hash = UNDECIDABLE（不写 BLOCKED）；D 词表未冻结 = UNDECIDABLE。
- 不宣称 f34 完全闭合 / R14 全 PASS；GN-004 复核不替代人类闭合。

## 6. 失败策略

- 启动/注入/端口/F40 前置失败 → `BLOCKED(reason)`，落证据，清理自起 PID 树，不重试。
- 样本不足/器械自检失败 → `UNDECIDABLE`，不补造样本。
- 若现有 harness 无法提供 A/B/C/D 新观测，标 `BLOCKED(observability_missing)` 并给最小补证清单；不得用旧数据冒充 R14。
