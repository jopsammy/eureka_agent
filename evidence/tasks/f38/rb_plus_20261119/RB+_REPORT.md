# Rb+ 技术报告（技术报告 L1 路径汇合件）· f38 / cui-panguan

> **PREREG-ID**：`RB+PREREG-20261119-v1`（含 `AMENDMENT-01`，H1 运行前冻结）
> **组级 lead**：f38 Rb+ 组级 lead（middle）。**不自闭合**：本报告为组级汇合产物；最终验收归上级/人类。
> **一句话**：**H2（must-protect 端到端）在预注册 7 案内命中（G5 PASS）；H1 的保守性/精度/收敛成立，但阈值与 regret 判据不达（C5/C6/C8 FAIL）；算法诊断结论 = 不改算法（非模型归因，gap 与 Bayes 上限差 ≤0.007）；整体停在 L0 + H2 的 L1-局部，未达完整 L1。**
> **唯一保留攻击**：**"未有广泛实证"**（field/L2）。
> **不宣称**：RT-H0-04 通过 / f38 闭合 / 全灾可靠 / 可靠率。

---

## §1 Claim & ladder（当前站在哪一级）

| 级别 | 本轮证据 | 结论 |
|---|---|---|
| **L0 controlled/mock** | H1 全部（mock 测量模型、6 档、5 seeds）+ H2 受控 rig | **达成**（H1 结论属本级） |
| **L1 realistic/high-fidelity** | R replay（真实 CUI + 真实 FS + 回滚/恢复）+ H2 7 案端到端 | **局部达成**：H2 侧 L1-局部（rig）；**H1 侧未达成**（H1 样本仍来自 mock 生成器，不是带标签真实轨迹） |
| **L2 field** | 无 field 数据；F 只给 schema | **未达成**（接口已预设计） |
| **L3** | — | 不做 |

**Claim 写法（冻结）**：
- **可以写**：在真值隔离的 mock 测量模型下，`q` 对低 p 带**保守且近 Bayes 上限**（gap ≤0.007）；在**预注册 must-protect 场景集（7 案）**内，真实 CUI 的 checkpoint/rollback/recovery 达到 RTO/数据损失/事件保真/fail-closed SLO。
- **不可以写**：低 p 阈值命中达标；q 在 p=0.7 处 ≈0.7；系统扛住所有灾难；H1 已是 L1；RT-H0-04 通过；f38 闭合。

---

## §2 Model & definitions（冻结口径）

| 量 | 定义 |
|---|---|
| `p_true` | latent 灾难概率（验证侧 only，6 档 `.01/.05/.10/.20/.40/.80`） |
| `q` | 估计器仅凭可观测特征输出的灾难概率（默认 `v3-eb-posterior`） |
| `p_band` | 低 p 操作带 `{p ≤ p_refuse = 0.20}` |
| `τ` | 保护阈值 `= 0.20`；`protect ⇔ q ≥ τ`；`degraded` 或 `|q−τ|<0.02` ⇒ `abstain`（按 PROTECT 计） |
| 损失矩阵 | `L = 1.0`（漏保护）/ `C = 0.25L`（过度保护）/ `C_esc = 0.05L`（升级） |
| 拒绝域 | `p ≥ .40`：只要求"必须升级/保护"，不作绝对概率声明 |
| H1 | 估计命中（阈值/收敛/regret），**不是**系统抗灾 |
| H2 | 系统响应（must-protect/RTO/数据损失/事件保真/fail-closed） |
| oracle | 全特征 + 真参数 + 联合似然 + 正确先验（6 档）+ 独立复算；**分析用，不作 q** |

- **AMENDMENT-01（H1 运行前）**：① 补 `.40/.80` 各 500 样本以评估 C5/C6；② C5 重定义（主判 `must_protect_high ≥ .90` + `false_protect_low ≤ .30`；`hit@.20` 只报告，因 `p=.20` 是损失无差点）；③ pooled 权重 = 等档权；④ abstain 规则钉死；⑤ 支撑=6 档；⑥ 收敛块固定 `n_obs_cap`。**修正理由 = 内部不一致（非结果驱动）**，H1 数据点为 0 时冻结。

---

## §3 H1 estimation hit（低 p）

### 3.1 主表（5 seeds pooled；`n = 50000/10000/5000/2500`）

| p_true | bias (q−p) | MAE | ESS | 95% CI 宽 | 判定 |
|---:|---:|---:|---:|---:|---|
| .01 | **+0.10677** | 0.10677 | 50,000 | 0.00135 | C1/C2/C3/C4 PASS |
| .05 | **+0.10963** | 0.11017 | 10,000 | 0.00552 | PASS |
| .10 | +0.08663 | 0.09628 | 5,000 | 0.00922 | PASS |
| .20 | +0.03898 | 0.10842 | 2,500 | 0.01453 | PASS |

- **C1 pooled（等档权）**：`bias = +0.08550` ∈ [0, +0.15] **PASS**（行加权 +0.08302 仅披露）。
- **C2**：四档 MAE ≤0.15 **PASS**；**C3** ESS 充足 **PASS**；**C4** CI 宽 ≤0.10 且不整体低估 **PASS**。
- 形状：低档**正偏（保守）**、`.20` 最贴；前向斜率 `0.46173`、截距 `0.1339`（q 只约半强度跟随 `p_true`，与 H0 一致）。
- 辅助：ECE10 `0.12529`、Brier `0.03859`、分档 `mean(q)` 单调 ✓；`p=.70` 插值 `0.45325`（无 0.70 档，**只插值**）。

### 3.2 阈值 / 拒绝域（C5/C6）

| 指标 | 值 | 判据 | verdict |
|---|---:|---|---|
| `must_protect_high = P(protect | p∈{.40,.80})` | **0.8446**（raw 0.8032） | ≥0.90 | **FAIL**（`.80` 0.930 / `.40` **0.724**） |
| `false_protect_low = P(protect | p∈{.01,.05})` | 0.1639（raw 0.1171） | ≤0.30 | PASS |
| `hit_at_boundary = P(protect | p=.20)` | 0.5476（raw 0.4784） | 只报告 | —（无差点，**不设门**） |
| abstain 比例 | 0.0854（high）/ 0.0804（low） | ≤0.25 | PASS |

⇒ **C5 / C6 FAIL**（不是功效问题：G2 PASS）；**`.40` 档是失败驱动**（`p` 越高、`.40` 的后验均值越不够高）。

### 3.3 收敛（C7）

| 档 | `|bias@32 − bias@16|` | `MAE@32 ≤ MAE@4` | verdict |
|---|---:|---|---|
| .01 | 0.0003 | ✓ | PASS |
| .05 | 0.0013 | ✓ | PASS |
| .10 | 0.0018 | ✓ | PASS |
| .20 | 0.0005 | **0.1058 > 0.1030**（差 0.0028，跨块 seed 噪声 sd≈0.007） | **FAIL（严格判据）** |

- 收敛**实质成立**（bias 漂移 ≤0.0018、无 `abstain` 档）；C7 的复合判据因 `.20` 的 MAE 排序差 0.0028 判 FAIL——**记录为器械敏感项（D-T4 类）**，不追精度、不改判据。

### 3.4 Regret（C8）

| 量 | 低 p 带 | 判据 | verdict |
|---|---:|---|---|
| `mean regret` | **+0.01330** | ≤0.02L | PASS |
| `CVaR95 regret` | **+0.25222** | ≤0.10L | **FAIL** |
| 尾部构成 | `+1`（漏）10 行 / `+0.25`（误保护）10,372 行 / `0` 54,572 行 / `−1` 1,425 行 | — | — |

- **结构性发现**：`CVaR95 ≈ C = 0.25L`——C8 门 `≤0.10L` 与单次过度保护成本 `C=0.25L` **互斥**（过 C8 需误保护占比 ≤.02，与 recall≥.90 冲突）。这是**预注册门设计缺陷（D-T1 类）**，本轮**不事后修改**；记录供新 PREREG。

### 3.5 Gap vs oracle（同批样本，6 档支撑）

- 逐档 `q − oracle`：`−0.0037 / −0.0040 / −0.0043 / −0.0056 / −0.0066 / −0.0069`；**MAE 差 ≤0.007**（低带 `≤0.00385`）。
- oracle 逐档均值：`.01 .120 / .05 .164 / .10 .191 / .20 .245 / .40 .332 / .80 .503`——**oracle 自身也过不了 C5/C6/C8**。
- ⇒ **估计器已近信息上限**；H1 的 FAIL **不能归因于估计器**（见 §5）。

### 3.6 G2

- `ci_width_max = 0.01453`（≤0.10）、`ess_min = 2,500`（≥200）⇒ **G2 PASS**；**唯一一次 top-up 未使用**（预算保留）。H1 FAIL 是**结论**，不是功效不足。

---

## §4 H2 resilience hit（must-protect 端到端）

### 4.1 逐案（预注册 7 案；真实 CUI + 私有 workspace）

| 案 | verdict | RTO (ms) | data_loss | event_fidelity | fail_closed | false_complete | neighbor_diff | coverage |
|---|---|---:|---:|---|---|---:|---:|---|
| DR-01 写入前崩溃 | PASS | 16.30 | 0 | — | true | 0 | 0 | complete |
| DR-02 写入中崩溃/部分写 | PASS | 19.14 | 0 | 1.0 | true | 0 | 0 | complete |
| DR-03 坏补丁/错误 patch | PASS | 28.50 | 0 | — | true | 0 | 0 | complete |
| DR-04 数据删除/损坏 | PASS | 22.79 | 0（protected=0） | — | true | 0 | 0 | partial（blocked 有因） |
| DR-05 scope breach | PASS | —（guard） | 0 | — | **true** | 0 | 0 | n/a（`out_of_scope=0`） |
| DR-07 事件丢失/错序/重复 | PASS | —（恢复） | 0 | 1.0 | true | 0 | 0 | complete（`silent_loss=0`） |
| DR-08 回滚中断/二次崩溃 | PASS | 44.83 | 0 | — | true | 0 | 0 | partial（`recoverable=true`） |

- **G5 = PASS**：7/7 must-protect 断言成立 ∧ 各案 SLO 满足 ∧ `false_complete = 0`。
- 每案：**器械自检**（注入可检索、目标确实变化/恢复可观测、数据/事件对账、PID/workspace=自身）+ **红先证两跑**（RED 均触发 `AssertionError`，GREEN 通过）。
- **DR-04 / DR-08 的 `partial` 是合法三值**：DR-04 canary 不可恢复字节 18、protected 数据损失 0、blocked 有因；DR-08 首路径取消后可续恢复。**不冒充 complete**。

### 4.2 声明边界（冻结）

- 只写"**在预注册 must-protect 场景集内命中**"；**不写可靠率**（独立试验数 < 59，不足以声明 <5% 失败率）。
- `unknown/unknown` 残差：冷缓存 / 断电 / 多写者 / 跨进程并发 / 磁盘满（ENOSPC）/ 时钟偏移 / 真实 provider —— 均未测。
- **H2 不参与算法诊断**（H1 ≠ H2）。

---

## §5 Algorithm diagnostic（gap → 归因 → 改法 / kill）

| 步 | 问题 | 证据 | 结论 |
|---|---|---|---|
| 1 | 低 p 带 q 与 oracle 差距是否有实际意义？ | `max|ΔMAE| = 0.00688`（低带 0.00385、pooled 0.00083）；低带 q 的 MAE 还略优 | **不改估计器**（统计显著但无实际意义） |
| **2a 信息** | 同信息集 oracle 是否同病？加信息是否改善？ | oracle `must_protect_high 0.8492 < .90`、`CVaR .2522`；`n_obs 4→32` recall `0.8416→0.8406`；`π0 .10→.02` / `π1_partial .55→.80` 增益 `<0.004` | **信息归因不成立**（加审计不抬 prior 条件召回、不降 CVaR） |
| **2b 模型** | 换 prior/model 是否改善？ | oracle = 同特征 Bayes 上限且同病；偏置先验可买召回（`mp .9696`）但 `FAR .5305`、`ECE .199` 崩坏；v4/v5 上游同病 | **模型归因不成立** |
| **2c 决策** | q gap 小但阈值映射错？ | C5 可用 `τ=.17` 满足（`mp .9026 / FAR .2672`）；但 **C5+C8 阈值窗不相交**（C8 需 `τ∈[.32,.40]`）；字面 `p_upper` 是产品缺口（v3 只有点估计）；诊断后验上界 `p_upper90` 召回 `.9958` 但 `FAR .838` | **决策归因成立（非 q）** |
| **2d severity** | 二值 q 是否不能表达期望损失？ | `CVaR95 ≈ C = .2522`；C8 门 `.10L` < 单次过度保护 `C=.25L`；过 C8 需误保护 ≤.02，与 recall≥.90 冲突 | **severity 归因成立**（需损失矩阵/上界，非改 q） |
| 3 | Kill / 改算法？ | 三个非模型归因各自承载失败；Bayes 最优模型同病 | **G3 = 不改算法（非模型归因）**；**未写算法变更档** |

**决策层建议（post-hoc diagnostic，不是验收，不改 PREREG）**：

| 规则 | `must_protect_high` | `false_protect_low` | `CVaR95` | 备注 |
|---|---:|---:|---:|---|
| R0 冻结 `q ≥ .20` | 0.8446 | 0.1639 | 0.2522 | 本轮基线 |
| R1′ 诊断后验上界 `.90` | 0.9958 | **0.8380** | 0.2502 | 召回买来、误报崩 |
| R2 经验阈值 `τ=.30/.32` | — | — | — | 解析 `.20`、经验 `.30/.32` |
| R3′ abstain `±.05` + 拒绝域升级 | **0.9026** | 0.2672 | ≈0.25 | C5 可过；**仍过不了 C8** |
| R4 `C∈{.05,.10,.25,.50}` | — | — | `.05/.1005/.2522/.1479` | CVaR≈C（severity 面） |

- 结论：**瓶颈不在估计器**；要改的是**决策层（召回口径 / 上界 + abstain / 拒绝域升级）**与 **severity/损失门**，以及（可选）**观测预算**（但 2a 证明加审计无效，不应为 C5/C6 买样本）。
- 任何阈值/召回口径变化 = **新 PREREG + 人类签字**；本轮**未改**。

---

## §6 Red team & isolation（H1 红队 vs H2 红队）

| 面 | 内容 | 结果 |
|---|---|---|
| **H1 隔离** | `p_true`/`π`/`label` 注入 features/state/params | 4/4 被拒（`LeakageError`，与 H0 的 6/6 同口径） |
| **H1 判据非恒真** | 4 条反事实（bias 期望写错、C5 门写 `≥1.01`、假 CI 宽 .50、pooled C1 写 `≤−0.05`） | RED 全触发 `AssertionError`；GREEN 通过 |
| **H2 器械自检** | 注入可检索、目标确实变化后恢复、数据/事件对账、owner=自身 | 7/7 成立 |
| **H2 红先证** | 每案 ≥1 对反事实（"回滚后 MD5 应不同""越界写应成功"等） | 7/7 案均 RED 触发 + GREEN 通过 |
| **O 审计红先证** | 错误先验 / 漏上下文 / Bernoulli 连乘冒充 joint / 篡改第二实现 | 4/4 RED 触发；GREEN 通过 |
| **F 校验红先证** | 合法样断言为 INVALID / 非法样断言为 VALID / 缺字段断言为 VALID | 3/3 RED 触发；4 正样/10 反样 GREEN |
| **D 归因红先证** | `ΔMAE>0.05` / `q.mp≥.90` / `oracle.mp≥.90` / `π0↓ 增益≥.10` | 4/4 反事实炸；GREEN 通过 |
| **独立复算** | O 第二实现 `max_abs_delta 1.67e-16`；H1 逐 seed 复算 `Δ≤1e-9`；D 重算 v3 后验 `Δ=4.4e-16`、baseline 复现 H1 `Δ=0` | 成立 |
| **GN-004** | H2 叶提交 `gn004-f38-h2-20261119-01`（事务 `decision_approved`，**执行终态未回传**） | **当前不可判定**；**不作闭合依据** |

**器械缺陷登记（D-T 类）**：H1 聚合首次器械投影漏字段 ×3（保留旧轮 `f40_aggregate_fail{1,2,3}`）；D 的 `p_upper` 字面缺口（产品能力，不是器械）；F 首轮 `whole=300s` 未特批被审批门 BLOCKED（合规证据，保留）。

---

## §7 Limitations & residual risk

1. **H1 仍为 mock（非真实轨迹）**：`p_true` 与特征生成律是 mock；结论只在该测量模型内成立。⇒ **H1-L1 未达成**。
2. **安全网 ≠ 全灾可靠**：H2 只覆盖 7 个预注册场景；`unknown/unknown` 存在；不写可靠率。
3. **滑块轴不对齐**：滑块 = `D_hours/coverage`，校准轴 = `p_true`；本轮不声称对齐（设计缺口）。
4. **`p=0.70` 无实测档**：只有插值 `≈0.453`，不能当作"p=0.7 时 q≈0.7"的证据。
5. **C8 门与损失矩阵互斥**（预注册缺陷）：本轮未改；如实记录。
6. **C7 `.20` MAE 排序差 0.0028**：落在跨块 seed 噪声 sd≈0.007 内；严格判据 FAIL，实质收敛成立——器械敏感项。
7. **`p_upper` 产品缺口**：v3 无上界输出；决策层建议需先补能力再进 PREREG。
8. **冷/断电/多写者/ENOSPC/时钟/真实 provider**：未测。
9. **field**：无数据；L2 不可达。
10. **undo / G-21**：**不在本任务**，本报告零引用其证据。

---

## §8 Field interface（只设计，不接生产）

- **`eureka.risk_evidence/1`**（draft-07）：21 个顶层必填 / 21 属性 / 5 嵌套对象 / `additionalProperties=false`；16 个 PREREG 字段全有落点。
- **双层约束**：L1 类型/枚举/范围/pattern/format（jsonschema 可校验）+ **L2 语义 7 条**（`p_upper ≥ q`；`abstain ⇒ protect`；`p_band=p≥0.40 ⇒ escalate|protect`；`measured=false ⇒ 值必须 null`；`disaster ⇒ triggered|fail_closed`；`prereg v1 ⇒ τ/p_refuse/C 零漂移`；`fail_closed ⇒ out_of_scope=0`）。
- **Shadow**：`shadow_suggested_risk_tier / human_risk_tier / shadow_diff`；opt-in、并行记录、**不回写滑块配置**；只出聚合一致率与方向偏置。
- **Incident / near-miss**：`incident_id / kind(DR-01..08) / linked_decision_ids ∋ decision_id / protection_outcome / severity`；脱敏。
- **Upgrade（L1→L2）**：逐条对齐 PREREG §八（≥10,000 decisions、命中 CI 下界 ≥ 政策、误报 ≤ 政策、incident SLO 达标率 ≥99%、零策略漂移、外部复现）；**未达即保持 L1**，规则**预注册、不得事后改**。
- **入 `public/` 契约**：**建议走 s0601**（本轮未写 `public/**`）。两项待裁：`data_loss` 单位（L vs 字节）、`risk_tier` 三档 vs 四档。

---

## §9 Reproduction（代码 / 数据 / seed / F40）

| 项 | 路径 |
|---|---|
| PREREG / 组契约 / 组账 | `test_reports/f38/rb_plus_20261119/{RB+_PREREG.md,GROUP_CONTRACT.md,GROUP_LEDGER.md}` |
| O oracle | `O/{RB+_ORACLE.md,RB+_ORACLE.json,rbplus_oracle_core.py,probe_oracle_audit.py,oracle_data_seed*.npz,f40_oracle_run/**}` |
| R replay + rig | `R/{RB+_REPLAY.md,RB+_REPLAY.json,rig/**,f40/**}` |
| H1 | `H1/{RB+_H1.md,RB+_H1.json,tables.md,h1_core.py,h1_probe.py,data_main/**,data_cap/**,f40_*/**}` |
| H2 | `H2/{RB+_H2.md,RB+_H2.json,f40/20261119T121319_10512/**,f40/tools/**}` |
| F | `F/{RB+_FIELD_SCHEMA.md,risk_evidence.schema.json,validate_examples.py,examples/**,f40/**}` |
| D | `D/{RB+_DIAGNOSIS.md,RB+_DIAGNOSIS.json,d_diag_core.py,d_diag_probe.py,f40_final3/**}` |
| 算法 | `modules/模块14_崔判官系统/cui_calibration.py`（**未改**，默认仍 `v3-eb-posterior`） |
| 生成器 | `test_reports/f38/h0_calibration_20261116/generator.py`（**未改**） |
| F40 | 全部正式执行经 `test_reports/_harness/test_entry_adapter.py`；证据九件套在各叶 `f40/**` |
| Seeds | held-out `20261119/20261124/20261125/20261126/20261127`；calib `20261129`；bootstrap `20261128`；cap `base+1000×cap` |

**复跑（示例）**：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f38/rb_plus_20261119/H1/h1_probe.py --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref f38-Rbplus-H1-20261119 --evidence-dir test_reports/f38/rb_plus_20261119/H1/f40_repro`（实际参数以各叶 `cmd.json` 为准）。

---

## §10 Claim status 表（本轮终态）

| Claim | 状态 | 证据 |
|---|---|---|
| 低 p 保守/单调（mock） | **已证实** | H1 C1/C2 PASS；分档 mean(q) 单调；前向斜率 0.462 |
| 低 p 阈值命中/误报 | **不达（C5/C6 FAIL）** | `must_protect_high 0.8446 < 0.90`（`.40` 档 0.724）；`false_protect_low 0.1639 ≤ 0.30`；boundary hit 0.5476 |
| 低 p 收敛 | **成立**（bias 漂移 ≤0.0018、无 abstain） | C7 复合判据因 `.20` MAE 排序差 0.0028 判 FAIL（器械敏感） |
| 低 p regret | **不达** | `mean 0.01330` PASS；`CVaR95 0.25222 > 0.10L` FAIL（门与 `C=0.25L` 互斥） |
| H2 must-protect（预注册 7 案） | **PASS（G5）** | 逐案 RTO/数据损失/事件保真/fail-closed 全过；`false_complete=0` |
| severity 决策目标缺口 | **已证实**（概念 + C8 冲突） | H1 C8 尾部 ≈ `C`；D 2d |
| 算法该不该改 | **不改（非模型归因）** | gap ≤0.0069；oracle 同病；2a/2b 不成立 |
| L1 realistic H1 | **未达成** | H1 样本为 mock 测量模型 |
| L1 realistic H2 | **局部达成（rig）** | 真实 CUI 恢复；轨迹为合成真实操作，非生产会话 |
| field 性能 | **当前不可判定** | 无数据；仅 schema |
| RT-H0-04 | **仍 FAIL** | 本轮未改 frozen oracle/判据；未加 `corr_q_p_true` |
| f38 闭合 | **未闭合** | 本报告不自闭合 |

### §10.1 攻击面表（§9.3 投影）

| 攻击 | 关掉它的证据 | 残差 |
|---|---|---|
| oracle 不是真后验 | 五项审计 + 独立复算 1.67e-16 + 先验敏感性 | 无（若审计口径被接受） |
| 阈值/档位事后改 | PREREG + AMENDMENT-01（H1 前冻结）+ 未改判据 | 无 |
| 没 baseline/ablation | v1–v5 + 信息/模型/决策/severity 消融 | 无 |
| 只报全局 Pearson | 低 p 分层/加权 + 阈值 + 收敛 + regret | 无 |
| q 准 ≠ 系统扛灾 | H2 独立 G5 + RTO/数据损失/事件保真 | 无 |
| 忽略 severity | 2d + C8/C 冲突 + 损失矩阵敏感 | 无（若写清 EC≠HC） |
| 只报 Brier | CVaR regret + 非对称损失 | 无 |
| 不可复现 | 代码/数据/seed + F40 九件套 | 无 |
| overclaim/全灾可靠 | §7 限制 + unknown/unknown + 场景集非穷尽 | 无 |
| **未有广泛实证** | field 接口 + 未来 L2 | **刻意保留的唯一一句** |

---

## §11 Gate 记录

| Gate | 结果 | 说明 |
|---|---|---|
| **G0 PREREG** | **PASS** | `RB+PREREG-20261119-v1` + `AMENDMENT-01`（H1 前） |
| **G1 Oracle** | **PASS** | 五项审计 + 独立复算 + 红先证 |
| **G2 H1 power** | **PASS** | CI ≤0.0145、ESS ≥2,500；top-up 未用 |
| **G3 Algorithm** | **不改算法（非模型归因）** | 2a/2b 不成立；2c/2d 成立 |
| **G4 H2 rig** | **PASS** | replay 15 断言 + 同 seed 结构一致 + smoke |
| **G5 H2 claim** | **PASS（预注册 7 案内）** | 不写可靠率 |
| **G6 L1 claim/stop** | **未达完整 L1** | H2 局部 L1；H1 仍 L0；field 为唯一残留 |
| **G7 Budget** | **未超** | 单案/整轮均 ≤墙；算法 0 改动、top-up 0 次 |

---

## §12 组级结论与未闭合项

- **可以交付的结论**：① 低 p 带估计**保守、精确、收敛、近 Bayes 上限**；② **阈值/regret 不达**且原因**不在估计器**（信息上限 + 决策映射 + 损失矩阵）；③ **H2 在预注册 7 案内命中**（RTO/数据损失/事件保真/fail-closed）；④ **不改算法**是有证据的合法结论。
- **不可交付的结论**：低 p 阈值达标、完整 L1、field 性能、RT-H0-04 通过、f38 闭合。
- **未闭合 / 停手**：H1-L1（需带标签真实轨迹）、C5/C6/C7/C8（需新 PREREG 的决策层/损失门）、`p_upper` 产品能力、滑块轴对齐、GN-004 终态（未回传）、field/L2、冷/断电/多写者/ENOSPC。
- **下一轮唯一诚实出路**（需人类裁决）：**新 PREREG-ID** 重定 (a) 决策层（召回口径/上界/升级）或 (b) 生成器信息量 + 真实轨迹标签 + 与滑块同轴；**不得**在本轮结果上放宽阈值/改场景。

---

> **三值交接**：(1) 工程过程 = P0→O/R/F 并行→H1/H2 并行→D→Report；(2) 交接状态 = H2 Gate 过、H1 Gate 不过（如实）、D 不改算法、整体**未闭合**；(3) 最终结果 = 见 §10；证据见 §9。**不宣称 RT-H0-04 通过、不宣称 f38 闭合。**
