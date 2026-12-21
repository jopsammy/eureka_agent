# W6 批次汇总报告模板（跨 W6-01..08）

> 用途：每个批次结束后填一份；不复述各案细节，只回答「到哪了 / 为什么 / 未闭合 / 从哪接」。
> 状态必须三值：**已闭合 / 未闭合 / 当前不可判定**（rules-5 §二）。

## (1) 工程过程

| 序 | 动作 | 命令 | 结果 |
|---|---|---|---|
| 1 | 生成 10k 语料 | `python test_reports/f37/w6/corpus/gen_corpus.py --rows 10000 --validate-schema` | 行数/字节/sha256 |
| 2 | 差分装置自检 | `python test_reports/f37/w6/diff/run_diff.py --self-test` | 组数/差异数/红先证 |
| 3 | 崩溃装置自检 | `.../crash/run_crash.py --self-test` | 点数/绿数 |
| 4 | 故障装置自检 | `.../fault/run_fault.py --self-test` | 案数/绿数 |
| 5 | 并发装置自检 | `.../concurrency/run_concurrency.py --self-test` | 案数/绿数 |
| 6 | 性能装置自检 | `.../perf/run_perf.py --self-test` | 样本/百分位 |
| 7 | 回归装置自检 | `.../regression/run_regression.py --self-test` | 面数/执行数 |
| 8 | 汇总校验 | `.../redgreen/check_redgreen.py` | 缺口清单 |

## (2) 交接状态

- 本批 phase：**P0（harness + 10k 语料）**
- 已闭合：装置层（`evidence_kind=harness-self-test`），逐案带 `self_checks` + `red_first`
- 未闭合：**全部产品用例**（`evidence_kind=product-case` 尚为 0 条）
- 当前不可判定：无（或逐条列出原因）
- 明确不宣称：**B7 闭合**、通道 A 全绿、C-f37-8 达成

## (3) 最终结果（证据清单）

| 交付物 | 路径 | 关键数字 |
|---|---|---|
| 语料 10k | `corpus/corpus_10k.jsonl` + `.manifest.json` | rows=10000 / bytes / sha256 |
| 差分 harness | `diff/run_diff.py` + `diff/evidence/diff_self_test.json` | groups≥50 / mismatches=0 / red 必红 |
| 崩溃 harness | `crash/run_crash.py` + `crash/evidence/*.json` | 10 点 |
| 故障 harness | `fault/run_fault.py` + `fault/evidence/*.json` | 8 类 |
| 并发 harness | `concurrency/run_concurrency.py` + `concurrency/evidence/*.json` | 3 案 |
| 性能 harness | `perf/run_perf.py` + `perf/evidence/perf_self_test.json` | n≥50 / 负载敏感 |
| 回归 harness | `regression/run_regression.py` + `regression/evidence/*.json` | 面数 / 执行 0 |
| 红先证汇总 | `redgreen/*.md` + `redgreen/evidence/redgreen_summary.json` | 缺口 0 / 矩阵 43 |

## 未闭合项（逐条，不沉默）

1. 产品级 A-L* 用例全部 **未执行**（依赖 W1/W2/W3/W4 落地；P1/P2）。
2. 1M 语料 **未生成**（P2 分片：`--allow-large --start-ordinal`）。
3. 真实差分适配（`--adapter real`）待 W2 提供 `fold_at/replay_at` 或等价钩子。
4. live / 桥 healthz p99（A-L8-03）属 W7 单窗口，不在 W6 P0。

## 接续入口

- 下一步（P1）：把 `diff/fault/crash/concurrency` 的 toy 换成真实模块路径，**断言保持不变**；
  只有 `evidence_kind=product-case` 才能进入 C-f37-8 矩阵。
- 1M（P2）：`--rows 250000 --start-ordinal {0,250000,500000,750000} --allow-large`，
  按序 `cat` 拼接后 sha256 必须等于单次全量生成的 sha256。
