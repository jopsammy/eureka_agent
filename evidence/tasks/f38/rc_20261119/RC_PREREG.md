# RC_PREREG — f38 / Rc 回合轴证据轮（G0 冻结）

> **PREREG-ID**：`RCPREREG-20261119-v1`
> **状态**：**已冻结（G0 PASS）**；冻结时间 = 2026-11-19 17:54 +08:00 / 2026-11-19 09:54Z。
> **冻结证据**：`RC_PREREG.freeze.json`（本文件 SHA256 + 四锚 SHA256 + 冻结时间）。
> **权威依据**：《20261119_模块0_Rc回合轴证据指导.md》§〇/§一/§二/§三/§四/§五/§八/§九。
> **边界**：仅回合轴证据；undo A 不在本轮 scope。
> **纪律**：冻结后不得据数据调参；任何事后校准 = 新 PREREG ID，不改本文件。

---

## 一、冻结定义（与 spec §1 逐字一致）

| 概念 | 冻结定义 |
|---|---|
| 回合 | 人类一次请求 = 一个回合 |
| 回合边界 | 每个回合开始前 / 请求边界 = checkpoint，可回滚 |
| 五时点 | Geass 始、Geass 末、Homura 始、Homura 末、GN-004 始；I-G7 强制不可减 |
| 五时点性质 | checkpoint 边界，**不是捕获边界**；边界发生 ≠ 捕获成功 |
| 30 回合/日 | 人类交互上限基线 |
| d | 1/2/5/10/30 回合；**d=10 主基线** |
| 动作 | 工具/子代理动作发生在回合内部，不是 checkpoint 单位 |
| 安全点 | 已捕获 + 持久化 + 可读/verify 通过 + 未污染 + `loss≤d`（loss = onset−point，单位回合） |
| `C_d` | `A_d × B_d`；`A_d = P(∃安全点∧loss≤d)`；`B_d = P(恢复成功|A_d)` |

**硬结论**：回合边界 ≤30/日；五时点 ≤150/日；合计 ≤180 边界事件/日。五时点未发生 ⇒ 回合边界兜底，不得把“未发生”当“无保护”。

---

## 二、Arms（三臂，同灾 episode 配对）

| Arm | 策略 | 额外点 |
|---|---|---|
| **A0** | 回合边界 + 五时点，零投机 | 0 |
| **A1** | A0 + 每回合 1 个投机点（回合中点，确定性） | 1/回合 |
| **A2** | A0 + q 风险档触发补点（`q ≥ τ=0.20` 时补 1 点） | 触发率/回合（预注册期望 10–20%，实测如实） |

- **配对**：同一 `episode_index` 的三臂共享同一 seed（`20261119 + idx*7919`）、同一灾变类型/相位/故障剖面。
- **A2 q**：Rb+ 组件证据的近 oracle 风险分数（`gap vs oracle ≤0.0069` 低带）；q 的 AUC 预注册为 **0.72**（保守，不重拟合）。`q = sigmoid(1.5·z − 3.0)`，`z` 为回合风险标准化分数（回合长度、写量、bash 比例、工具数的固定线性组合）；`τ=0.20`。
- **不预选**哪一臂为最终；由 C_d 与成本反馈决定。

---

## 三、故障模型与真实测量（p_turn / p_cap）

### 3.1 真实测量（O-rig，前提）

- 真实 CUI（`modules/模块14_看守系统/cui`）+ 真实文件系统 + 私有 workspace；30 回合 replay；每回合 2–5 次真实写；回合边界 + 五时点真实 checkpoint。
- **基线（无故障）**：验证 checkpoint 捕获率；若基线 <1.0，按实测值作为上限，不强行写 1.0。
- **故障注入（真实操作，非模拟）**：
  1. `drop_event`：不产生该边界事件（checkpoint 不触发/事件缺失）；
  2. `backlog`：延迟 fsync/未落盘即中断（可读性/完整性受损）；
  3. `restart`：checkpoint 中途关闭 runtime 并重开；
  4. `opaque_bash`：绕过 journal 直接写 workspace 后再 checkpoint（checkpoint 缺失脏路径 → partial）。
- 每个故障 × 边界类型（回合边界 / 五时点各族）在 30 回合上逐一注入；记录条件捕获失败率 `c_f` 与 partial/undecidable 计数。
- 产出 `offline/rig/rig_measurements.json`（原始逐次记录 + 聚合 + 器械自检 + 红先证）。

### 3.2 声明式故障发生率（冻结；真实注入率无法直接观测的组件）

| 故障 | 回合边界发生率 | 五时点发生率（每点） |
|---|---:|---:|
| `drop_event` | 0.020 | 0.010 |
| `backlog` | 0.015 | 0.008 |
| `restart` | 0.010 | 0.004 |
| `opaque_bash` | 0.080 | 0.050 |

- 五时点家族乘子（仅作用于 `opaque_bash`）：Geass 始 1.0 / Geass 末 0.8 / Homura 始 0.9 / Homura 末 0.7 / GN-004 始 1.3（GN-004 观测链更长）。
- `p_turn = 1 − Σ_f P(f)·c_f`，`c_f` 取 O-rig 实测；`p_cap` 按家族同式。
- **降级路径**：若 O-rig 不可用（BLOCKED），使用声明式 `c_f` 兜底（`drop_event=1.0, backlog=0.8, restart=0.9, opaque_bash=0.6`；五时点 `opaque_bash=0.5`），并**全部离线结论标 `model-conditional`**。

---

## 四、灾变类型与共同失效（不假设独立）

| 类 | 概率 | 描述 |
|---|---:|---|
| `hard_crash_boundary` | 0.20 | 回合边界处硬崩溃；loss=0（若该边界捕获） |
| `crash_mid_turn` | 0.25 | 回合内随机相位 φ 崩溃；loss=φ |
| `silent_corruption` | 0.20 | 回合内开始静默污染；污染后 checkpoint 不可用，直至发现（见下） |
| `bad_patch` | 0.10 | 坏补丁/错误写；回滚到回合边界 |
| `event_loss` | 0.15 | 事件丢失/错序/torn journal；最近边界可能不可用 |
| `storage_window_fault` | 0.10 | 存储故障损坏相邻 2–5 个边界（共同失效） |

**共同失效（强制）**：

1. **相邻边界损坏**：`storage_window_fault` 损坏窗口长度 `K ~ Uniform{2,3,4,5}` 个连续边界（回合边界与五时点同链）；窗口内 checkpoint 不可作为安全点。
2. **污染后再 checkpoint**：`silent_corruption` 起点后产生的 checkpoint 标记 `contaminated`，不可安全；发现延迟 `Δ ~ 1 + Geometric(0.5)`，`Δ ∈ [1,5]`。
3. **延迟发现**：安全点按 **onset** 评估（非发现时刻）；Δ 只决定污染持续，不放大 loss 定义。
4. `total_loss`（附加 0.01）：无任何安全点（`A_d=0`）。

**独立基线（诊断用）**：另跑 `independent` 模式（无相邻窗口、无污染链）作对照，**不得用独立基线冒充主结果**。

---

## 五、恢复模型（p_rb）

`B_d` 由所选安全点的恢复成功概率决定；同类同点按 Bernoulli 抽样。

| 类 | 基础 p_rb |
|---|---:|
| `hard_crash_boundary` | 0.99 |
| `crash_mid_turn` | 0.99 |
| `silent_corruption` | 0.97 |
| `bad_patch` | 0.98 |
| `event_loss` | 0.92 |
| `storage_window_fault` | 0.96 |
| `total_loss` | 0（无安全点） |

- 年龄惩罚：`p_rb *= 0.998^age`（age = onset−point，单位回合；10 回合约 ×0.98）。
- 选点规则：在 `loss≤d` 的安全点中选**最新**者。
- **E 真实校准**：E 用真实 CUI 测得的同类 `p_rb` 与上表比较；若 |Δ|>0.05，GL **并列报告**（模型值 vs 实测值），**不得静默重拟合**；必要时开 Amendment。

---

## 六、特征向量与对齐阈值（G1）

**特征**：回合长度、工具数/回合、写量 bytes/回合、bash 比例、checkpoint 大小 bytes、事件类型分布（五时点发生/捕获）。

**真实侧来源（按优先级）**：① Rc E 的真实 CUI 轨迹；② 若 E 不可达，使用 O-rig 真实 CUI 30 回合轨迹作代理，并显式标注「proxy，不是 Rc E2E」。

**对齐判据（预注册）**：

- 连续特征（回合长度、工具数、写量、checkpoint 大小）：**KS 检验 p ≥ 0.05** 且 **中位数比 ∈ [0.70, 1.43]**（±30%）。
- 分类/分箱特征（bash 比例分箱、事件类型）：**卡方 p ≥ 0.05** 或 **TVD ≤ 0.15**。
- 真实侧 n < 30：KS 仅描述性；以分箱 TVD ≤ 0.20 为准，否则 `model-conditional`。
- **重加权**：按回合长度五分位 × 工具数三分位分层；重加权后 ESS ≥ 200 且上述判据全过 → 可对齐；否则 `model-conditional`，停外推。
- **G1 判定**：全部核心特征过 → `对齐`；部分过且重加权后过 → `重加权对齐`；否则 `model-conditional`（G1 未闭合）。

---

## 七、样本量、种子、分片

- **1000 独立灾 episode / 臂 / 档**（≥200 满足下限；d=1/2/5/10/30 分列，同 episode 派生，不合并）。
- 种子：`base = 20261119`；`episode_seed = base + idx*7919`（idx=0..999）；三臂共享同一 episode_seed。
- Bootstrap：2000 次，seed `20261120`；报告 **Wilson 95%**（A_d、B_d）与 **bootstrap percentile 95%**（C_d 乘积）。
- **分片**：按臂分 3 片（A0/A1/A2），每片一个 F40 case，case 墙 ≤120s、whole ≤300s；每片输出自己的 partial JSON，GL 合并。
- 最低全成功口径：29/29 单侧 95% 下界≈90.2%；**7/7 只写“场景通过”**。

---

## 八、Go/No-Go 与止损（冻结阈值）

| Gate | 阈值 |
|---|---|
| G0 | 本文件冻结 + SHA256 记录 |
| G1 | §六 判据；不齐 → `model-conditional`，停外推 |
| G2 | `p_turn`、`p_cap` 有 CI；partial/undecidable 计入分母；禁止边界=捕获 |
| G3 | **d=10 A0 点估计 ≥0.90 且 Wilson 95% 下界 ≥0.90** → 达九成；点估计≥0.90 但下界<0.90 → “点估计达到、区间未确证”；点估计<0.90 → 未达，看 A1/A2 |
| G4 | d=1/2/5/30 报曲线 + CI；不强制九成 |
| G5 | 1/2/10 回合回滚感知安全；无真实人类 → `未验证` |

**止损**：

- `p_turn < 0.70` → 停在捕获/边界缺陷结论，不加投机点。
- 特征不齐且无法重加权 → `model-conditional`，停外推。
- 共同失效下 d=10 不稳（CI 跨 0.90 且宽） → `UNDECIDABLE`。
- 预算/时间到 / 资源不足 / 共享面风险 → 停，报 `当前不可判定`。

---

## 九、成本与密度指标

- 密度 `ρ`：checkpoints/回合（turn 边界 + 五时点 + 额外点），按臂实测。
- 成本：`checkpoint_bytes × ρ`（bytes/回合）；过度保护 = 未被任何 `loss≤d` 窗口使用的额外点。
- 边际：`ΔC_d / Δρ`（相对 A0，配对）；A2 另报 q 的触发率与灾前可见率。

---

## 十、E2E（E）预注册场景

真实 CUI + 私有 workspace；每场景 30 回合 replay；评估 d=1/2/10。

| ID | 场景 | 期望 |
|---|---|---|
| RCE-01 | 回合边界 checkpoint 前崩溃 | 恢复到该边界；loss 0 |
| RCE-02 | 回合内中途崩溃 | loss φ；回滚到最近边界 |
| RCE-03 | torn journal / 事件丢失 | 检出 + 已提交完好；p_turn 条件失败如实 |
| RCE-04 | 坏补丁/错误写 | 只回滚受影响路径；邻域不变 |
| RCE-05 | 污染后再 checkpoint | 污染点不可安全；回退到 onset 前 |
| RCE-06 | 相邻窗口损坏 | 窗口内不可用；窗口外可用 |
| RCE-07 | 延迟发现 | 安全点按 onset 评估；不夸大为成功 |
| RCE-08 | 回滚中断/二次崩溃 | partial → 恢复续做；不 fake complete |
| RCE-09 | 越权/scope breach | fail-closed；0 越权写 |
| RCE-10 | 存储总失效 | 预期无安全点；报失败/partial，不粉饰 |

**E 判据**：每场景 must-protect 断言全过 = “场景通过”；不写可靠率；`p_rb` 与离线同类的偏差 >0.05 → 并列报告。

---

## 十一、H（人因）预注册

6–8 理解 pilot（理解“回合/损失/回滚”概念）+ 20–30 探索性配对（丢 1/2/10 回合）。
**无真实人类触达 → `RC_HUMAN.md` 写 `NOT_RUN / 未验证`**；不伪造数据、不写“90% 人群满意”。

---

## 十二、变更政策

- 冻结后**不得**因看到 C_d 而改阈值、样本、模型或臂定义。
- 仅允许“数据前缺陷修正”（如 PREREG 内部不一致），须开 `AMENDMENT-01` 并保留原文；数据后校准 = 新 PREREG ID。
- 本轮**不改算法、不改产品代码**。

---

## 十三、证据清单

- `test_reports/f38/rc_20261119/offline/rig/**`（真实 CUI 测量 + F40 九件套）
- `test_reports/f38/rc_20261119/offline/sim/**`（仿真 + F40）
- `test_reports/f38/rc_20261119/e2e/**`
- `test_reports/f38/rc_20261119/align/**`
- `test_reports/f38/rc_20261119/human/**`
- `RC_OFFLINE.json` / `RC_E2E.json`（机器可读）
- `GROUP_LEDGER.md`（task_id / 状态 / 证据 / 回退）
