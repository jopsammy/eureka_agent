# O_SIM_REPORT — f38 / Rc 回合轴离线仿真（O-sim 叶）

> **角色**：O-sim 叶（不越级宣称闭合；最终 claim/验收归 group lead / 人类）。
> **性质**：证据轮离线仿真；**不改算法、不改产品、不改 PREREG**。
> **权威依据**：`RC_PREREG.md`（RCPREREG-20261119-v1）+ `RC_PREREG_AMENDMENT-01.md`（有效 v1.1）。
> **G0**：每节点显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）。
> **产物**：`RC_OFFLINE.json` / `RC_OFFLINE.md` / `features_offline.json` / `features_offline.jsonl` / 本报告 + F40 证据。

---

## 1. 交付物清单（仅写 `offline/sim/**`）

| 文件 | 说明 |
|---|---|
| `rc_sim.py` | 单臂主仿真（`--arm A0|A1|A2`；写 `PROGRESS` 到 `TEST_WALL_PROGRESS_FILE`） |
| `merge_sim.py` | 合并三臂 + paired bootstrap + 特征 + `RC_OFFLINE.*` |
| `partial_A0.json` / `partial_A1.json` / `partial_A2.json` | 各臂 partial（含逐 episode 判定数组、自检、红先证） |
| `RC_OFFLINE.json` | 机器可读：每 arm×d 的 A/B/C、CI、joint、密度/成本、共同失效、independent、p_turn/p_cap、假设/限制 |
| `RC_OFFLINE.md` | 人类可读摘要（d=10 主基线、全曲线、arms、共同失效、不能写什么） |
| `features_offline.json` / `features_offline.jsonl` | 5000 行对齐特征（仅对齐，不参与 C_d） |
| `O_SIM_REPORT.md` | 本报告 |
| `f40/20261119T103627Z_arms/` | F40 三臂 case 证据（A0/A1/A2，parallel 3） |
| `f40/20261119T103944Z_merge_fix/` | F40 merge case 证据（**最终**；修复 MD 表头后重跑） |
| `f40/20261119T103641Z_merge/` | F40 merge 首次跑（历史保留；其输出已被最终 run 覆盖） |

---

## 2. 冻结口径逐字实现（要点）

- 回合 = 人类一次请求；30 回合/日；d∈{1,2,5,10,30}，d=10 主基线。
- **d≥1 安全点候选 = 回合级 checkpoint**（回合边界 + A1 中点 + A2 q 触发中点）；**五时点不计入 d≥1 的 C_d**（AMENDMENT-01 A-1），仅计入密度/成本与 `p_cap`。
- `p_turn = 1 − Σ_f P(f)·c_f`，c_f=1.0（O-rig n=30 定向；Wilson 低界 0.886483）→ 点估计 0.875，区间 [0.875, 0.8892]。
- `p_cap`（五族）= `1 − Σ_f P(f_family)·c_f`；opaque 乘子 Geass始1.0/Geass末0.8/Homura始0.9/Homura末0.7/GN004始1.3；五族每回合全发生（A-4）。
- 灾变：`T~U{1..30}`、`φ~U[0,1)`、`onset=(T-1)+φ`；边界时刻 `t-1`，中点 `t-1+0.5`；类别权重按 1.01 归一。
- 故障：每点四种 fault 独立抽样（同一回合可多 fault），任一 fault 命中即该点捕获失败（c_f=1）。
- 安全点：捕获成功 + 可读/verify（O-rig baseline all_verify_ok=true，折叠进捕获）+ 未污染（`point_time<onset`）+ `loss≤d`；选**最新**者；`p_rb*=0.998^age`；Bernoulli。
- 共同失效：`storage_window_fault` 损坏连续 `K∈{2,3,4,5}` 个回合级点（随机起点）；`silent_corruption` 仅允许 onset 前点（发现延迟 Δ∈[1,5] 仅录污染持续，不放大 loss）；`total_loss` 无安全点。
- A2 q：`y_t=2.0·exp(−|t−T|/1.5)+N(0,σ_q²)`，`q_t=sigmoid(1.5y_t−3.0)`，`τ=0.20`；σ_q 在独立校准 seed `20261121` 上按 AUC 0.72±0.02 校准（**只看 AUC，不看 C_d**）。
- 样本 1000 episode/臂；三臂共享 `episode_seed=20261119+idx*7919`（配对；由 `worlds_signature` 逐字校验）。
- CI：A_d/B_d 用 Wilson 95%；C_d 用 paired bootstrap（seed `20261120`，2000 次）percentile 95%；同时报 Wilson-on-joint 交叉核对。

---

## 3. 精确命令（唯一入口 = F40）

工作目录：`D:\eureka_agent`

三臂（parallel 3）：

```text
python test_reports/_harness/test_entry_adapter.py --parallel 3 \
  --evidence-dir test_reports/f38/rc_20261119/offline/sim/f40/20261119T103627Z_arms \
  --case-id rc-sim-A0 --script test_reports/f38/rc_20261119/offline/sim/rc_sim.py --script-arg --arm --script-arg A0 \
  --case-id rc-sim-A1 --script test_reports/f38/rc_20261119/offline/sim/rc_sim.py --script-arg --arm --script-arg A1 \
  --case-id rc-sim-A2 --script test_reports/f38/rc_20261119/offline/sim/rc_sim.py --script-arg --arm --script-arg A2 \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

merge：

```text
python test_reports/_harness/test_entry_adapter.py --parallel 1 \
  --evidence-dir test_reports/f38/rc_20261119/offline/sim/f40/20261119T103944Z_merge_fix \
  --case-id rc-sim-merge --script test_reports/f38/rc_20261119/offline/sim/merge_sim.py \
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

> 说明：case/whole 均取 120s（**无需特批**；whole=300 在适配器语义下属 `(120,300]` 需 `--approved-overrun`）。实际整轮 7.86s / 1.08s，远低于墙。

---

## 4. 实际墙与资源（来自 F40 evidence，非自述）

| Case | 状态 | exit | wall_actual (s) | child RSS max (MB) | avail min (MB) |
|---|---|---:|---:|---:|---:|
| rc-sim-A0 | PASS | 0 | 0.586 | 18.8 | 12378.4 |
| rc-sim-A1 | PASS | 0 | 0.585 | 19.2 | 12378.4 |
| rc-sim-A2 | PASS | 0 | 7.819 | 50.0 | 12376.6 |
| rc-sim-merge (final) | PASS | 0 | 1.048 | 109.8 | 14677.3 |

- 三臂 run：`exit_code=0`，`counts={"PASS":3}`，`wall_actual_total=7.856s`，`effective_concurrency=3`，preflight avail=12412.7MB。
- merge run（final）：`exit_code=0`，`counts={"PASS":1}`，`wall_actual_total=1.048s`，preflight avail=14677.3MB（首次 merge run 为 1.083s；最终 run 覆盖输出）。
- 资源门：RSS 上限 1024MB（实测最大 108.9MB）；avail 下限 6144MB（实测 ~12.35GB）。**无 orphan**（各 case `orphans.json`）。

---

## 5. 器械自检（全部通过；证据 = `RC_OFFLINE.json.self_check` + 各 `partial_*.json.self_check`）

- `n_episodes_ok`：每臂 1000 episode。
- `paired_signature_identical`：A0/A1/A2 `worlds_signature` 逐字一致（`0832bf013d83…`），`world_counts_identical`（各类计数三臂一致）。
- `recompute_consistent`：merge 从逐 episode 数组独立复算 A/B/C，与各臂上报值 `max_delta=0.0`。
- `features_rows_ok`：`features_offline.jsonl` 行数 = 5000。
- `q_calibration_present`：σ_q=2.259741，AUC=0.72（`within_tolerance=true`）。
- JSON 可解析（merge 正常读取并组装）。
- `A_in_unit_interval` / `C_le_A` / `A_monotone_nondecreasing` / `p_turn_in_stated_interval` 均真。

---

## 6. 红先证（≥3 条，RED 先失败再 GREEN；证据 = `RC_OFFLINE.json.red_first` + `partial_*.json.red_first`）

| 判据 | RED（反事实，期望 AssertionError） | GREEN（正断言） | 结果 |
|---|---|---|---|
| A_d 随 d 单调不降 | `assert A_1 > A_10` → 失败（A_1<A_10） | `A_1≤A_2≤A_5≤A_10≤A_30` | ✅ red_raised + green_ok |
| C_d ≠ p_turn | `assert C_10 == p_turn` → 失败（0.9558≠0.875） | `C_10≠p_turn` 且 `C_10=A_10·B_10` | ✅ |
| total_loss 下 A_d=0 | `assert A_total_loss_10 > 0` → 失败（=0） | 所有 d 的 `A_total_loss_d==0` | ✅ |
| 三臂配对签名一致（merge） | `assert len(set(sig))>1` → 失败（全等） | `len(set(sig))==1` | ✅ |
| 复算一致（merge） | `assert max_delta > 1e-6` → 失败 | `max_delta < 1e-9` | ✅ |

三臂 `red_first.valid=true`，merge `red_first.valid=true`。

---

## 7. 关键结果（详见 `RC_OFFLINE.md` / `.json`）

### d=10 主基线（点估计 / Wilson 95% / bootstrap 95%）

| Arm | C_d | Wilson [low, high] | bootstrap [low, high] | 点估计≥0.90 | Wilson 下界≥0.90 |
|---|---:|---|---|---|---|
| A0 | 0.9558 | [0.9392, 0.9653] | [0.9479, 0.9624] | 是 | 是 |
| A1 | 0.9613 | [0.9460, 0.9705] | [0.9550, 0.9667] | 是 | 是 |
| A2 | 0.9601 | [0.9437, 0.9688] | [0.9531, 0.9660] | 是 | 是 |

### 全曲线 C_d（A_d × B_d）

| d | A0 A_d / C_d | A1 A_d / C_d | A2 A_d / C_d |
|---:|---|---|---|
| 1 | 0.8640 / 0.8376 | 0.9800 / 0.9507 | 0.9320 / 0.9041 |
| 2 | 0.9690 / 0.9395 | 0.9890 / 0.9594 | 0.9830 / 0.9535 |
| 5 | 0.9840 / 0.9539 | 0.9910 / 0.9613 | 0.9900 / 0.9601 |
| 10 | 0.9860 / 0.9558 | 0.9910 / 0.9613 | 0.9900 / 0.9601 |
| 30 | 0.9860 / 0.9558 | 0.9910 / 0.9613 | 0.9900 / 0.9601 |

- **A2 d=1：点估计 0.9041≥0.90，但 Wilson 下界 0.8809<0.90** → 「点估计达到、区间未确证」。
- d≥2 三臂的点估计与 CI 下界均 ≥0.90。

### p_turn / p_cap / 密度成本 / 共同失效 / q

- `p_turn`：点估计 0.875，区间 [0.875, 0.8892]；仿真经验捕获 0.8807（独立 fault 并集，落在区间内）。
- `p_cap`（五族）：Geass始 0.928 / Geass末 0.938 / Homura始 0.933 / Homura末 0.943 / GN004始 0.913（均值 0.931）。
- 密度（checkpoints/回合）：A0 6.0 / A1 7.0 / A2 6.358；成本（bytes/回合）：A0 12476 / A1 14556 / A2 13220。
- 过度保护（d=10，额外点未被选为恢复点比例）：A1 0.499 / A2 0.670。
- 共同失效（A0）：storage_window class d=2 A_d=0.9231（低于其它类）；d=10 回升到 0.9915；total_loss 的 A_d 恒 0。independent 诊断（无窗口）：A0 d=2 A_d 0.969→0.977；A2 d=2 0.983→0.990（差异主要在 storage_window）。
- q 校准：σ_q=2.259741，AUC=0.720（目标 0.72±0.02，`within=true`）；A2 触发率整体 0.3578、onset 回合 0.675、灾前有用触发 0.942。

---

## 8. 限制 / 未闭合 / 不可判定（诚实边界）

- **model-conditional**：本结果为 O-sim；在 A 叶特征对齐（G1）闭合前，不得当端到端真实覆盖。
- **p_turn 口径**：冻结式 `1−ΣP(f)c_f=0.875`；仿真按“每点四 fault 独立、任一失败”抽样（经验 0.8807）。两者差异 ~0.6pp，均在预注册区间 [0.875, 0.889] 内；不据此改口径。
- **共同失效模型选择**：`storage_window_fault` 在**各臂自己的**回合级链上损坏 K 个连续点（K 与归一化起点跨臂共享）——物理上损坏的是该臂真实存在的点；不用“60 点物理链”分摊到不存在的点。
- **event_loss 类**：仅 `p_rb=0.92` + 通用逐点 fault 抽样，无额外“最近边界不可用”专属规则（以 AMENDMENT A-1/A-2 与任务共同失效清单为准）。
- **silent_corruption**：post-onset 点本就被“安全点须早于 onset”排除；Δ∈[1,5] 只记录污染持续，不放大 loss。
- **特征**：`bash_ratio` 为声明值、**不可对齐**（watcher 缺失）；五时点每回合全发生（发生≠捕获）。
- **不宣称**：本叶不宣称“九成整体达成 / 五时点=捕获保证 / d<1 九成 / undo A 闭合”。是否达九成需 E、G1 与人类裁决。
- **未验证**：真实 CUI 端到端（E 叶）与人因（H 叶）不在本叶 scope。

---

## 9. 共享面 / 写面合规

- **未触碰**共享面：无网络监听、无 4096/8770/23333/23336、未启停核/桥、未按名/端口杀进程（F40 `orphans.json` 为空）。
- **写面**：仅 `test_reports/f38/rc_20261119/offline/sim/**`。未写 `current-note.md` / `public/**` / `.eureka/**` / rules / AGENTS / cherry / 其它任务四锚 / 产品代码 / `RC_PREREG*` / `offline/rig/**`。
- 所有子进程由 F40 以 `CREATE_NO_WINDOW` 拉起（无可见窗）。
