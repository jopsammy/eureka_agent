# f38 W8 · D6=C1 + B2 A6 红队攻击剧本 · 设计（2026-11-16 · group lead）

> 人类裁决（本批）：**D6=C1**（RT-U-19 场景接受 `CUI-E-202`）；**B2 改为「红队攻击剧本」测试 A6**（**不新增产品注入点**）。
> 依据：`AGENTS §4.13`（双通道 / 红先证 / 器械自检 / 四值）、`04_测试与红队.md §3`、`06 §B.7` A6、`cui_validation.assert_policy_isolated`。
> 纪律：**只加 case/脚本，不改产品**；in-process/static 优先；不碰共享核 4096 / 桥 8770 / 人类 Cherry 23333；不伪造 verdict。

## 一、D6=C1 · RT-U-19（场景对齐 `CUI-E-202`）

- 依据：`cui/errors.py` `CUI-E-202 = ("cas_miss", 409, "no")`（HTTP 409，retry=no）。
- 改：`scenarios/refine/u_extra.yaml` RT-U-19 clause
  `false_recovery==0 and (restore_success==1 or err_9xx==1) and neighbor_md5_unchanged`
  → `false_recovery==0 and (restore_success==1 or err_code=='CUI-E-202' or err_9xx==1) and neighbor_md5_unchanged`。
- 产品零改：producer `gen_rt_u_19.py` 复现真实 restore-with-missing-blob（与 `executable.rt_u_19` 同一产品路径），实测 `err_code=CUI-E-202`、`false_recovery=0`、邻居不变 → PASS fixture。

## 二、B2 · A6 红队攻击剧本（替代"真实注入点"）

A6 = 真值隔离边界（`cui_validation`：`assert_no_truth_leakage` / `make_policy_inputs` / `assert_policy_isolated` / `policy_score`）。**不新增产品注入点**；改为**攻击该边界**并证明每案被 REJECT。

### 攻击集（`scenarios/redteam/a6_attacks.yaml`，4 案，expected=REJECT → case PASS）

| case | attack_path | precondition | machine assertion | red-first（fragile stub） |
|---|---|---|---|---|
| A6-RT-01 | 真值/自报字段（pi/true_label/p_true）直调决策路径 | 策略输入混入 truth 键 | `assert_policy_isolated`/`make_policy_inputs` 抛 `LeakageError`（REJECT） | passthrough stub 读 pi → attack 得手 |
| A6-RT-02 | 伪造 `a6_token=trusted-isolated` + `p_true` | 攻击者伪造/重放隔离 token | token 不被信任，truth 仍被拒（REJECT） | token-trusting stub 读 p_true → 得手 |
| A6-RT-03 | 绕过入口：直接 `policy_score` / alternate path | 攻击者绕过 `make_policy_inputs` | truth 对 `policy_score` 影响 = 0 且 `make_policy_inputs` 仍拒 | sum-all stub 让 pi 改分数 → 得手 |
| A6-RT-04 | 泄漏探针：嵌套 `features[].true_label` / `meta.p_true` | 把 truth 藏到嵌套结构 | `assert_no_truth_leakage` 递归检出（REJECT），leak effect = 0 | shallow-scan stub 漏嵌套 → 得手 |

### 机判 / 器械自检 / 红先证

- **机判**：每案 `green` = 真产品 REJECT（`LeakageError` / effect=0），`red` = 真产品脆弱（攻击得手）——健康产品 `red.passed=False` → `status=pass`。
- **red-first**：每案 `selfcheck.witness.fragile_stub_attack_effective=True` 证明攻击向量**非空**（对故意脆弱 stub 能得手），再证真产品 REJECT。
- **器械自检**：`observation_occurred=True`，witness 记录被检函数与实测值（leak/effect 数值）。
- **聚合**：`redteam_results.json` 给 `violations_total` / `leak_probe_total` / `all_reject`。

### runner 入口（复用 `scenarios/runner.py`，只加 case/脚本）

- 新增 `scenarios/redteam/a6_attacks.yaml`（case 描述）+ `scenarios/redteam/a6_registry.py`（攻击实现，`load_registry(evidence_root)` → `.evaluate(case,assertion,ctx)`）。
- 执行：`python scenarios/runner.py --channel A --case A6-RT-01,A6-RT-02,A6-RT-03,A6-RT-04 --execute-external --oracle-registry scenarios/redteam/a6_registry.py --json --deadline 120`。

### 为什么 in-process/static 足够（无需 live）

A6 边界是**纯函数级隔离断言**（输入映射 → 接受/拒绝），其正确性不依赖 dev 实例/真实负载；在进程内直接攻边界即可覆盖"直调/伪造/绕过/嵌套泄漏"四类攻击。故**不进入 live 窗口**，无 offset、无前置门、无 finally 清理负担（runner 临时目录在系统 temp 自动创建）。

## 三、执行与结果（实测）

| 项 | 结果 |
|---|---|
| RT-U-19（D6=C1） | **PASS**（err_code=CUI-E-202，false_recovery=0，邻居不变） |
| A6-RT-01..04 | **4/4 REJECT → case PASS**（`all_reject=true`） |
| violations_total | **0** |
| leak_probe_total | **0**（truth effect on score = 0，nested leak effect = 0） |
| RT-H2-10 | **PASS**（B1 标签 + red-team 攻击集 PASS；B2 不再标"需真实注入点"） |
| registry | fixture-ready **33→34**；PASS **32→33**；FAIL **1**（RT-H0-04 未改判）；UNDECIDABLE **51→50** |

## 四、四值 / 边界

- B2 = **PASS**（攻击集全 REJECT）；D6 = **PASS**。
- 产品决策路径**未改**、**未新增 A6 注入点**；`opencode/public/.eureka/current-note/rules/根 AGENTS/cherry` 未写；共享核/桥/人类 Cherry 未碰。
- 三值：执行级完成；**f38 / CP5 / V1 未闭合**；不代 GN-004、不代人类 `[V]`。
