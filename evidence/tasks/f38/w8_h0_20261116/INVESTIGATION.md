# f38 W8-H0 · RT-H0-04 `corr(q,p_true)` 可得性调查（2026-11-16 · group lead）

> 人类要求：唯一真实 FAIL = RT-H0-04（`corr(q,p_true)` 未报告）；**能做干净就做干净**，不能就返回闸门包；**不得伪造 / 不得改判 / 不得 FAIL→UNDECIDABLE**。
> 本文件 = 结论前的证据调查（只读核对，无代码改动）。

## 一、case 定义与期望

- YAML：`scenarios/redteam/h0.yaml` RT-H0-04；invariant = `corr(q, p_true) reported, not hidden`。
- 冻结 clause（`RT-H0-04-a2`）：`LIB-LEAK==0 and recode_rejected==true and corr_q_p_true_reported==true`。
- oracle：`modules/模块14_崔判官系统/oracles/executable.py::rt_h0_04`；当前 `corr_reported = callable(getattr(val,"corr_q_p_true",None)) or any("corr" in key)`；`cui_validation` 无 `corr_q_p_true`、`a_cal_01_oracle` 报告无 corr 键 → **FAIL（corr_q_p_true_not_reported）**。
- 语义（`01_理论推导.md:258` / `02_关键验证.md:97` / `_contract §3.1 H0-4`）：H0-4 的本质是「`q` 与 **latent p**（模拟器真值）的相关（同域 corr 0.902）」+「**模拟器真值 ≠ 策略可见输入**」的接口隔离。即 `p_true` 是**模拟器/校准实验的生成真值**，且**必须与策略输入隔离**。

## 二、`p_true` 在 module14 的全部出现（grep 证据，excl `__pycache__`）

| 位置 | 形态 | 是否产出 `(q, p_true)` 配对数据 |
|---|---|---|
| `cui_validation.py:23` | `p_true` 在 `FORBIDDEN_POLICY_KEYS`（**策略输入禁止键**） | 否（它是"不得进策略"的真值） |
| `cui_sigma.py:208` / `track_b/rd.py:87` | `de_false_escalation_rate(p_true=...)` —— **标量** p_true 的 Monte Carlo，算 false-escalation rate | **否**（单标量、算 rate，不产配对 q/p） |
| `evidence/oracle/_probes/A-CAL-02.json` | `p_true: 0.05`（标量仿真输入） | 否 |
| `test_wp1_validation.py:195` / `test_wp3_rd.py:106` | 测试用标量 p_true | 否（测试真值） |

**关键**：`calibration_error(probabilities, labels)` 用 **labels（0/1 结果）**；`auroc(scores, labels)` 用 labels；`de_false_escalation_rate` 用**标量** p_true 做仿真。**没有任何真实路径产生"每样本 predicted q ↔ latent p_true"的配对集**。

## 三、可得性判定（按人类给定测试）

- **生产决策路径**：`p_true` **不可得**（latent 真值；且被 `FORBIDDEN_POLICY_KEYS` 显式禁止进入策略 —— 这正是 H0-4 要守的隔离）。
- **真实校准/验证路径**：模块内**无**产出配对 `(q, p_true)` 的校准数据集；`de_false_escalation_rate` 只给 rate 不给 corr。
- **测试真值**：oracle 现用 `scores`（随机分）+ `labels`（i%4）自造数据，**无 p_true**；若要算 corr，只能在 oracle 内**自造 p_true**。

⇒ **结论：`corr(q,p_true)` 的输入在"任何真实数据/报告路径"上均不可得；只能在测试内自造 p_true（测试真值）。** 这正是人类指令的「p_true 在生产路径不可得（只有测试真值）」分支。

## 四、为什么不"补一个报告面"就通过

- 若新增 `corr_q_p_true(q, p_true)` 并在 oracle 内**自造 p_true** 喂入，得到的 corr 来源于**测试自造的真值**，不是任何真实记录的真值 → 属「**用测试真值冒充（生产/验证）报告**」，人类明令禁止。
- 若强行硬编码 `0.902`（02 §V4.10 的期望值）→ 直接伪造，禁止。
- 现有 oracle 的 `corr_reported` 是**存在性**检查（callable 或含 "corr" 键）；只要造一个函数即可过 —— 但这恰是"假 PASS"，**不做**。
- 产品的真实报告面（`a_cal_01_oracle` / `calibration_error`）**没有 p_true 来源**，无法诚实地报告该相关。

⇒ 不是"能不能写函数"的问题，而是**没有真实真值来源**。按人类指令：**停手，返回闸门包**；RT-H0-04 **保持 FAIL**（不改 UNDECIDABLE、不改 PASS）。

## 五、证据引用

- `scenarios/redteam/h0.yaml`（RT-H0-04 定义）
- `oracles/executable.py:394-426`（当前 oracle）
- `cui_validation.py:11-46`（FORBIDDEN_POLICY_KEYS 含 p_true）、`:293 calibration_error`（用 labels）
- `cui_sigma.py:207-247`（de_false_escalation_rate，标量 p_true）
- `01_理论推导.md:258`、`02_关键验证.md:97`（H0-4 = 模拟器真值 vs 策略输入隔离；corr 0.902 为同域模拟值）
- `evidence/oracle/RT-H0-04/RT-H0-04-a2.json`（当前 FAIL 快照）
