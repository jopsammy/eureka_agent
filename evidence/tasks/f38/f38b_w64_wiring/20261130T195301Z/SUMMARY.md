# f38-b W64 · F1 wiring evidence (`20261130T195301Z`)

> 中层：W64（F1 接线）｜写面：`modules/模块14_崔判官系统/**`、`modules/模块0_核适配层/**`、`execution/E12/**`、`test_reports/f38/f38b_w64_*`。
> 未起实例 / 端口；未连 / 重启核·桥·Cherry；未改 `public/**`、`.eureka/**`、模块i。
> 三值口径：本证据为**模块内自检（通道 A 底层）**，**不宣称闭合**；正式 MDLT 证据须经 `test_reports/_harness/test_entry_adapter.py`。

## 命令与结果

| 套件 | 命令（cwd=`modules/模块14_崔判官系统`） | 结果 |
|---|---|---|
| F1 接线（新） | `python tests/test_f38b_wiring_f1.py` | `Ran 8 tests` · **OK** |
| S0 回归 | `python tests/test_f38b_wiring_s0_regression.py` | `Ran 3 tests` · **OK** |
| S2/S3 回归 | `python tests/test_f38b_wiring_strategy.py` | `Ran 14 tests` · **OK** |
| 核心 checkpoint/rollback | `python test_wp2_checkpoint_rollback.py` | `Ran 9 tests` · **OK** |

原始 stdout：`test_f38b_wiring_f1.stdout.txt` / `s0_regression.stdout.txt` / `s2s3_strategy.stdout.txt` / `wp2_checkpoint_rollback.stdout.txt`。

## 红先证（8 对，RED=反事实必抛 / GREEN=正向通过）

| # | 不变量 | RED（必触发） | GREEN（必通过） |
|---|---|---|---|
| 1 | 固定点不可减（I-G7） | `assert_fixed_points_not_reduced(required, 缺一个)` → `F1InvariantError` | 追加 step 点仍含全部固定点 |
| 2 | `p()` 无 IO | `F1Arm(open 于 p 内).p()` → `F1IOViolation` | 纯策略 → 返回 clamp 概率 |
| 3 | O(1) / 每核步一次 | 非标量 features → `F1InvariantError` | 每次完成的可逆写恰好 1 次 `p()`；3 写=3 决策 |
| 4 | 加载失败 fail-closed | 坏 snapshot 路径 → 降级 `_arm=="S0"` + `f1_load_failed`，无 step 点 | 注入策略 → `_arm=="F1"` + `f1_loaded` |
| 5 | 每决策点记录真实 propensity | 缺 propensity → 断言失败 | 全部 `∈(0,1]` 且 == 策略 p |
| 6 | 默认 off / S0 记录不变 | —（S0 记录不得含 `arm_id`/`counted`） | 默认构造 → 无 step 点、arm=S0、存储记录无 arm 键 |
| 7 | 五时点不减 + 回合编号不变 | 削减 `mandatory_checkpoints` → `CUI-E-407` | 全量五时点通过；F1 与 S0 `turn_counter` 相等；step 记录含 `arm_id=="F1"` |
| 8 | snapshot 加载 + digest 安全 | 无 factory → 降级 S0 | 注入 factory → F1 激活；记录 `propensity` 为字符串（digest 无 float） |

## 关键实证

- 默认 off：`CheckpointProducer` 默认 `arm="S0"` 时无 `step:` 打点，S0 决策轨迹/seq/history 与改前基线一致（`s0_regression` OK）。
- F1 只追加：`p=1` 时每个完成的可逆写发一个 `step:` checkpoint；`turn_counter` 与 S0 相同。
- 记录溯源：F1 的存储记录含 `arm_id / decision_rule / seed / propensity(字符串) / verified:null / counted:null`；S0 记录不含这些键（byte-for-byte 保持）。
- fail-closed：`--arm F1` 无策略/坏 snapshot → 降级 S0 并写 `f1_load_failed` 告警，不伪造决策。
