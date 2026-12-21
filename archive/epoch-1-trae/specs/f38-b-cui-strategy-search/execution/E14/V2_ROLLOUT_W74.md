# V2_ROLLOUT_W74 — 信号层 v2 上线记录 + 回退开关 + 证据

> **性质 / claim 上限**：`model-conditional`。**不宣称**产品可用 / 九成 / causal / 已闭合。三值口径：已确认 / 未闭合 / 当前不可判定。
> **人类裁决（2026-12-01）**：① 验收主判据 = **只用 `O5`**；② 先把 v2 信号上线。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用）＋ `M4-ringofamphoreus`（本支线执行面可写；涉他支线返回闸门包）＋ `cross-branch-coordination`（TSL：共享面只读，不重启、不起实例）。
> **定义正本**：`execution/E14/SIGNAL_V2_DEF.md`。本文件只记**上线 / 开关 / 回退 / 证据 / 台账**。

---

## §1 上线状态：可切，默认 **off**

- **默认仍是 v1**：`cui/f1_strategy.py::load_f1_policy` 未设开关时选 v1 `F1Policy`（`f1-policy/1.0.0`）——**既有臂语义零变化**，v1 为回退目标。
- **v2 开关（二选一，均默认关）**：
  - 环境变量 `EUREKA_F1_V2=1`（`true/yes/on/v2` 亦可）。
  - 程序式 `load_f1_policy(path, use_v2=True)`（显式参数优先于 env）。
- **两版同接口**：`F1Policy`（v1）与 `F1PolicyV2`（`f1-policy-v2/2.0.0`）实现**同一冻结面**（`p/observe/snapshot/load/VERSION`），可透明切换；`F1Arm` 适配器不变。
- **回退安全（已测）**：v2 快照经 v1 路径载入 → `load` 版本不符抛 `ValueError` → `F1Unavailable`（fail-closed，不静默混用）；反之亦然（`tests/test_f1_v2_policy.py`）。

```python
# 默认（v1，冻结基线）
arm = load_f1_policy(snapshot_path)
# 切到 v2（信号层上线）
import os; os.environ["EUREKA_F1_V2"] = "1"
arm = load_f1_policy(snapshot_path, use_v2=True)
```

---

## §2 交付物清单

| 类型 | 路径 |
|---|---|
| 表示法 | `modules/模块14_崔判官系统/cui/f1/hawkes.py`（`HawkesIntensity` 递归 O(1) + `squash_lambda` + `HawkesCalibrator` λ→p 校准） |
| 特征 | `cui/f1/features_v2.py`（`FeatureAccumulatorV2` + v2 分桶 + `assert_no_s3_features` S3 守卫） |
| 策略 | `cui/f1/policy_v2.py`（`F1PolicyV2` 冻结接口；S3 拒绝 + Hawkes 分桶标定 + `p_hawkes`） |
| 接线 | `cui/f1_strategy.py`（v2 开关，默认 off，v1 回退） |
| 评估 | `cui/f1/run_v2_eval.py`（真实 trace AUC/ECE/slope/E[p] v1-vs-v2 + v5 O5 + 红先证 + case_result） |
| 测试 | `tests/test_f1_v2_features_hawkes.py`＋`tests/test_f1_v2_policy.py`（**24 passed**，含 RED=S3 必抛） |
| 文档 | `execution/E14/SIGNAL_V2_DEF.md`＋本文件 |

---

## §3 证据（run-scoped，经唯一入口适配器）

**证据根**：`test_reports/f38/f38b_w74_v2/20261201T084149Z/`

```
adapter/01_run_v2_eval.py/   # result.json / time_wall.json / preflight.json / resources.json / case_result.json / phases.jsonl
adapter/summary.json         # 聚合
analysis/                    # summary.json / real_trace_eval.json / o5_eval.json / redfirst.json / method.json / run_meta.json
```

- **adapter**：`status=PASS`、`case_verdict=PASS`、`verdict_conflict=False`、`exit_code=0`、`wall_actual=12.76s`（<120s 墙）。
- **资源配置**：`avail_before=11991.9MB`（≫6144 硬门）、`child_rss_max=66.5MB`、`adapter_rss_max=32.1MB`（≪1024MB）、`blocked=None`。
- **analysis**：`overall_status=PASS reason=redfirst_selfcheck_ok`、`redfirst 9/9 all_ok`、`has_s3_forbidden=True`。
- **诚实口径**：adapter `PASS` 仅表示「墙内跑完且产出证据 + 自身红先/自检通过」——**不是产品 PASS、不宣称闭合**。

**复现入口**：
```
python test_reports/_harness/test_entry_adapter.py \
  --script modules/模块14_崔判官系统/cui/f1/run_v2_eval.py \
  --script-arg --out --script-arg <evid>/analysis \
  --evidence-dir <evid>/adapter --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off
```

---

## §4 关键结果（v1 vs v2；主判据 = O5）

**真实 trace（bounded H=3，val n=3883）**：

| 臂 | AUC | ECE | Brier | slope | E[p] |
|---|---|---|---|---|---|
| v1_tier1（公平基线） | 0.7212 | 0.0046 | 0.0249 | 1.147 | 0.0218 |
| **v2_tier1（提议）** | 0.6723 | **0.0030** | 0.0246 | 1.477 | 0.0233 |

**O5（主判据，d=5，v5 生成器；v2=`qhat-v2-anom`, v1=`qhat-v1`）**：

| L | S-DP | oracle | **v2** | v1 | **v2 O5 优势%** | **v2 相对 v1 提升%** |
|---|---|---|---|---|---|---|
| 10⁴ | 0.02070 | 0.00109 | **0.01006** | 0.02105 | **+51.4** | **+52.2** |
| 10⁵ | 0.01914 | 0.00218 | **0.00727** | 0.02417 | **+62.0** | **+69.9** |

**判读**：主判据 O5 上 **v2 稳定优于 v1（+52.2% / +69.9%）与 S-DP（+51.4% / +62.0%）**；v1 在 `E[L]` 上「看似更好」是把 `E[p]` 抬到 ≈3×μ 过布点买来的，O5 正确否决。真实 trace 上 v2 **校准更好（ECE 0.0030<0.0046）但排序略降（AUC 0.672<0.721）**——排序损失来自删 S3（高频活跃度代理），是 W72-B 已知权衡；O5（含成本）才是验收尺。

---

## §5 红先证（9/9）

模块级 6 对 + v5 O5 3 对（详见 `SIGNAL_V2_DEF.md §7` 与 `analysis/redfirst.json`）：`s3_feature_forbidden`（**RED=使用 S3 特征必抛**）✅、`hawkes_self_excites_then_decays`、`hawkes_calibration_range`、`v2_update_direction`、`v2_snapshot_version_guard`、`bounded_window_label_direction`、`R1/R3/R5`（O5 方向性）。pytest `tests/test_f1_v2_*.py` **24 passed**。

---

## §6 三值状态 / 残差（不宣称闭合）

- **已确认（model-conditional）**：v2 信号层可机械断言（计数与 W72-B 逐位一致：kept 209 / S3 6212 / S5 4085 / dur 752 / deny 16）；Hawkes 递归 O(1)+λ→p 校准落地；红先 9/9；**O5 主判据 v2 ≫ v1**。
- **未闭合**：
  - 真实 trace 的 v2 AUC 略降（S3 活跃度代理丢失）——预期权衡，非缺陷。
  - v5 O5 集成为**估计器级**（R_ANTI/R_DUR/W_DUR/W_DENY 为假设，非逐事件重放），方向稳健、量级依赖假设（W73 敏感性）。
  - 产品级稀疏/覆盖 / 产品核步计数器：**当前不可判定**（本 DB 快照不可重建细窗口）。
  - S1/S4 本快照无数据 ⇒ **当前不可判定**。
- **不宣称**：产品可用 / 九成 / causal / 已闭合。

---

## §7 task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层 W74（本会话） | — | 由拉起方（主线程）捕获 | v2 代码 + 文档 + 证据 | 不宣称闭合 |
| 独立核验叶 | `general` | `ses_dcf3a4f4fffexU6Pabb7tyKMX7` | `INDEP_VERIFY_W74.md` + `indep_verify_w74.json`（all_ok=true，verdict=支持，未发现夸大/错误） | 已完成 |

## §8 独立核验（G0 独立核对段）

独立核验叶（不同 agent、自写代码、未改被审文件）在证据根 `test_reports/f38/f38b_w74_v2/20261201T084149Z/` 下产出 `INDEP_VERIFY_W74.md` / `indep_verify_w74.json`：
- 红先证 pytest **24 passed** + `assert_no_s3_features({"s3_fail_rate":0.1})` 抛 `S3FeatureForbiddenError`；
- 真实 trace AUC/ECE/E_p 三臂逐项 **diff=0.0**；
- O5 优势/提升算术 **diff=0.0**（两 L 均 v2<S-DP、v2<v1，符号正确）；
- counts 209/6212/4085/752/16、redfirst 9/9、has_s3=True、overall=PASS 全符；
- v2 快照经 v1 路径 `use_v2=False` 抛 `F1Unavailable`（回退 fail-closed）。
- **结论：all_ok=true，verdict=支持；未发现数字夸大或错误。**
