# INDEP_VERIFY_W74 — W74「信号层 v2」独立核验报告

> **核验叶**：f38-b / E14 独立核验叶（`subagent_type=general`）· **只读核验，未修改任何被审代码/文档**
> **被审交付**：`cui/f1/{hawkes.py, features_v2.py, policy_v2.py, run_v2_eval.py}` + `cui/f1_strategy.py`（v2 开关默认 off）+ `tests/test_f1_v2_*.py`
> **证据根**：`test_reports/f38/f38b_w74_v2/20261201T084149Z/`（`analysis/*`）
> **claim 上限**：`model-conditional`（未宣称产品/九成/causal/已闭合）
> **运行环境**：cwd = `modules/模块14_崔判官系统`；临时产出 = `%TEMP%/opencode/w74_indep_verify/eval_out`（运行后清理）

汇总：**5/5 项通过，verdict = 支持；未发现夸大或错误。**

---

## 1. 红先证复核 ✅

- `python -m pytest tests/test_f1_v2_features_hawkes.py tests/test_f1_v2_policy.py -q` → **24 passed**（exit 0），与文档「24 passed」一致。
- 自写片段：`cui.f1.features_v2.assert_no_s3_features({"s3_fail_rate":0.1})` → **抛出 `S3FeatureForbiddenError`**（`S3FeatureForbiddenError` 为 `AssertionError` 子类）。
- 结论：**ok**。

## 2. 真实 trace 指标独立复现 ✅

- 全新目录直跑 `python cui/f1/run_v2_eval.py --no-o5 --out <tmp>`（`overall_status=PASS`，9.94s）。
- 逐项对比 `real_trace_eval.json` 的 AUC / ECE / E_p（证据根 vs 复跑）：

| 臂 | AUC diff | ECE diff | E_p diff |
|---|---|---|---|
| v1_native_union | 0.0 | 0.0 | 0.0 |
| v1_tier1 | 0.0 | 0.0 | 0.0 |
| v2_tier1 | 0.0 | 0.0 | 0.0 |

- **max_abs_diff = 0.0**（容差 1e-6 内；实为逐位一致），远优于阈值。
- 结论：**ok**。（注：复现依赖核 DB 快照自 084149Z 以来未变；实测逐位一致，说明当前快照与取证时相同。）

## 3. O5 优势算术独立复核 ✅

自算公式：`adv = (O5_SDP − O5_v2)/O5_SDP`，`imp = (O5_v1 − O5_v2)/O5_v1`，与文件字段对比（容差 1e-9）：

| L | S-DP | v2 | v1 | adv 自算 | adv 文件 | diff | imp 自算 | imp 文件 | diff |
|---|---|---|---|---|---|---|---|---|---|
| 10⁴ | 0.02070000 | 0.01006250 | 0.02104583 | 0.5138888888888892 | 0.5138888888888892 | 0.0 | 0.5218768560681059 | 0.5218768560681059 | 0.0 |
| 10⁵ | 0.01913625 | 0.00727393 | 0.02416661 | 0.6198874611573028 | 0.6198874611573028 | 0.0 | 0.6990091108598792 | 0.6990091108598792 | 0.0 |

- 符号：两 L 均 `v2 < v1`（v2 优于 v1）且 `v2 < S-DP`（v2 优于 S-DP）——方向与文档「v2 稳定优于 v1 与 S-DP」一致。
- 结论：**ok**。

## 4. 数据一致性 ✅

`analysis/summary.json` `dataset.counts` 实测：

| 字段 | expected（W72-B 画布） | actual | ok |
|---|---|---|---|
| kept_fail_events | 209 | 209 | ✅ |
| s3_events | 6212 | 6212 | ✅ |
| s5_events | 4085 | 4085 | ✅ |
| dur_anom_events | 752 | 752 | ✅ |
| deny_retry_events | 16 | 16 | ✅ |

`redfirst`：`n_ok=9 / n=9`、`has_s3_forbidden=True`、`all_ok=True`；`overall_status=PASS`（reason=`redfirst_selfcheck_ok`）。全部一致。
- 结论：**ok**。

## 5. v1 回退安全抽查 ✅

- 自写片段：`F1PolicyV2().snapshot()` 落盘 → `load_f1_policy(path, use_v2=False)` → **抛 `F1Unavailable`**（fail-closed，不静默混用）。
- 结论：**ok**。

---

## 是否发现夸大 / 错误

**未发现。**
- 文档 §5/§6 与 §4 的取整数字（AUC 0.7212/0.6723、ECE 0.0046/0.0030、E_p 0.0218/0.0233、O5 +51.4%/+62.0%、v2-vs-v1 +52.2%/+69.9%）与证据根及独立复算逐一吻合（至展示精度）。
- 诚实口径成立：文档显式披露「v2 AUC 略降（S3 活跃度代理丢失）」为已知权衡；O5 为 v5 估计器级（R_ANTI/R_DUR/W_DUR/W_DENY 为建模假设、非逐事件重放）；未宣称产品可用 / 九成 / causal / 已闭合。
- 一处非矛盾说明：`o5_eval` 的 `config.d=19`（W73 生成器全维）与文档「d=5」（O_cov5 覆盖维）指代不同，非错误。

## 边界声明

- 仅只读被审代码与证据，未改动任何被审文件；临时脚本与临时目录已在核验后清理。
- 本报告为**核验叶自身结论**，非产品结论；不宣称闭合。
