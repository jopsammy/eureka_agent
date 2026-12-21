# W51 叶 2 · 独立复算（independent recompute）— NOTE

- 角色：**W51 叶 2（独立复算 / independent recompute）**
- 证据目录：`D:\eureka_agent\test_reports\f38\f38b_w51_leaf2_20261127T093439Z\`
- 产物：`recompute.py`（自写计算回路）/ `recompute.json`（逐格对账）/ 本 `NOTE.md`
- 组级对照源：`test_reports/f38/f38b_w51_group_20261127T092923Z/w51_results.json`
- 状态标注（三值）：**叶级复算已完成；本 episode 全局闭合 = 未闭合（叶不越级宣称闭合）**

> **性质**：本复算为**只读基线 + 仅写自有证据目录**；未修改 bench 代码 / 组级目录；未触碰 shared 核 / 桥 / Cherry / 端口。
> **独立性**：未 import 组级 `w51/run_w51.py`；`place_uniform` 在本脚本内**重写**（未从 crash_model / 组级取用）；事件组装、策略放置、Δ 计算回路均自写。仅 import 允许的通用件：`crash_model_v3`、`trace_source`、`w50/value_loss`、`w48/equal_budget`。

---

## 〇、三项纪律逐节点显式召回记录（M4 / TSL / G0-lelouch，每节点点名）

| 节点 | 召回口令（最小记录） | 本节点产物 |
|---|---|---|
| 检测/路由 | 翁法罗斯之环 `M4-ringofamphoreus`：我是 W51 叶 2，节点=检测/路由，执行叶行为（只读基线、只写自有证据目录）；石心十人 `cross-branch-coordination`（TSL）卡4「对方/复算方」：只读共享面、不约束他方资产；lelouch `G0-zero-mask-meta-discipline-ritual`：按上级指定角色=叶读 `leaf.md` | 角色与边界确认 |
| 复算执行 | 三项点名再召回；执行 M4 §六「独立复算拓扑」（单叶、无共享写面、写面仅自有证据目录）+ TSL 卡4（不碰他方/共享面）+ G0 叶卡「自建结论→外置独立复算，自审不算」 | `recompute.py` 运行、`recompute.json` |
| 比对 | 同三项再召回；执行「独立核对」——把我的直算与组级 JSON 逐格比 abs diff | 逐格 diff、counts 表 |
| 收口 | 同三项再召回；执行 M4 §八 证据留痕 + G0 叶卡「返回交付物+证据+未闭合项+回退点，不越级宣称闭合」 | 本 NOTE.md |

---

## 一、工程过程（已完成，按顺序）

1. 读取基线口径：`run_w51.py`（只读，理解口径，**不 import**）、`crash_model_v3.py`、`w48/equal_budget.py`、`w50/value_loss.py`、`trace_source.py`、`crash_model.py`（`place_uniform` 语义用于重写）。
2. 自写 `recompute.py` 计算回路：加载 S3 / 标定 W15S2 q̂ → 逐会话 `SessionValue`(bytes/graded/const) + `budget_count` → 生成 60 seeds 崩溃事件链（`generate_crashes_v3(...,'risk_conditioned',tier,rho,seed)`，事件=`y_phys`，`qev=hazard_v3`）→ 六策略等预算放置 → 事件级 `P(V_lost≤d)` → Δ 计算。
3. 运行（内置 180s 代码级看门狗 + finally）：`status=completed`，`elapsed_s=0.216`，`wall_ok=True`，24 格全部产出。
4. 与组级 JSON 逐格比对，生成 `recompute.json`（含每格组级值 / 我算值 / abs diff / 点数 counts_match / n 对照）。

---

## 二、交接状态（三值）

| 项 | 三值 | 说明 |
|---|---|---|
| 独立复算脚本执行 | **已闭合**（叶单元） | 24/24 格产出，脚本 `status=completed`，无超时/异常 |
| 组级 vs 独立复算数值一致 | **已闭合**（叶单元） | Δclean / Δqdp / value_oracle.point / full_oracle.point 四量 24 格 max abs diff = **0.0** |
| 点数逐格一致 | **已闭合**（叶单元） | 每格六策略点数均 = C_total；`counts_match=True`（24/24）；逐会话点数均 = 该会话 C |
| 事件数一致 | **已证实** | 每格 `n` 与组级 `n` 全部相等（如 high|rho0.00 = 282） |
| 全局 episode 闭合 | **未闭合** | 叶不越级宣称闭合；本证据交组级/上层消费 |
| 数值口径外的机理/因果结论 | **当前不可判定** | 本复算仅核对数字，不裁定 W51 的机理结论 |

---

## 三、最终结果（逐格组级 vs 独立复算）

四量最大绝对差：`delta_clean_pp=0.0` / `delta_qdp_pp=0.0` / `value_oracle_point=0.0` / `full_oracle_point=0.0`（tol=1e-6，`overall_match=True`）。

范围：S3，tier∈{high,medium}，arm∈{bytes,graded}，rho∈{0.00,0.50,1.00}，k=1，d∈{1,3}，共 24 格。S3 = 3 sessions / 10 working windows / 19 points；各格 C_total=8（会话 C=2,3,3）。

| cell | group Δclean | recompute Δclean | group Δqdp | recompute Δqdp | absΔclean | absΔqdp |
|---|---:|---:|---:|---:|---:|---:|
| S3\|high\|rho0.00\|bytes\|k1\|d1 | 5.319 | 5.319 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.00\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.00\|graded\|k1\|d1 | 7.093 | 7.093 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.00\|graded\|k1\|d3 | 4.610 | 4.610 | 3.546 | 3.546 | 0.0 | 0.0 |
| S3\|high\|rho0.50\|bytes\|k1\|d1 | 2.083 | 2.083 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.50\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.50\|graded\|k1\|d1 | 2.083 | 2.083 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho0.50\|graded\|k1\|d3 | 3.472 | 3.472 | 3.472 | 3.472 | 0.0 | 0.0 |
| S3\|high\|rho1.00\|bytes\|k1\|d1 | 1.342 | 1.342 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho1.00\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho1.00\|graded\|k1\|d1 | 1.343 | 1.343 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|high\|rho1.00\|graded\|k1\|d3 | 6.711 | 6.711 | 6.711 | 6.711 | 0.0 | 0.0 |
| S3\|medium\|rho0.00\|bytes\|k1\|d1 | 4.255 | 4.255 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.00\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.00\|graded\|k1\|d1 | 6.383 | 6.383 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.00\|graded\|k1\|d3 | 2.128 | 2.128 | 1.330 | 1.330 | 0.0 | 0.0 |
| S3\|medium\|rho0.50\|bytes\|k1\|d1 | 2.616 | 2.616 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.50\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.50\|graded\|k1\|d1 | 2.616 | 2.616 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho0.50\|graded\|k1\|d3 | 4.070 | 4.070 | 4.070 | 4.070 | 0.0 | 0.0 |
| S3\|medium\|rho1.00\|bytes\|k1\|d1 | 0.314 | 0.314 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho1.00\|bytes\|k1\|d3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho1.00\|graded\|k1\|d1 | 0.314 | 0.314 | 0.000 | 0.000 | 0.0 | 0.0 |
| S3\|medium\|rho1.00\|graded\|k1\|d3 | 4.389 | 4.389 | 4.389 | 4.389 | 0.0 | 0.0 |

**点数对照**：每格六策略（uniform/spacing/value_oracle/q_weighted/q_dp_qhat/full_oracle）总点数均 = C_total=8；`counts_match=24/24`；逐会话点数 = 该会话 C（2/3/3）。

---

## 四、未闭合项 / 残差

1. 本复算只核对**数值**，不裁定 W51 的机理/因果结论（该层归组级与人类）。
2. `value_oracle_point` / `full_oracle_point` 汇总在 `recompute.json → compare[*].abs_diff`；本 NOTE 表列 Δ 与 abs diff，点估计逐格亦为 0.0。
3. 未覆盖范围：tier=low、其他 k∈{2,3,4}、d∈{6,12}、S2k3 数据集、rho∈{0.25,0.75}（任务未要求，组级 JSON 仍含）。

---

## 五、回退点

- 复算脚本可原地重跑（固定种子，确定性）：`python recompute.py`，约 0.2s，内置 180s 看门狗。
- 若组级 JSON 版本变更：改 `GROUP_JSON` 常量为新路径重跑即可。

---

## 六、诚实边界

- [已证实]（本器械内脚本直算）：24 格四量 max abs diff = 0.0，点数/事件数逐格一致。
- [推断]：abs diff=0.0 因两侧共享同一底层通用件（dp_exact / place_q / hazard_v3 / qhat 标定），属**同口径确定性复算**——它证明「组级事件组装 + 策略放置 + Δ 循环」无算术/配对/预算错误，**不证明**机型假设真伪。
- [当前不可判定]：W51 的机理/因果含义；跨数据集/未覆盖格。
- 本 NOTE 不宣称全局闭合。
