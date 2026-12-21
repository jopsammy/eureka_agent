# RC_REPORT — f38 / Rc 回合轴证据轮（人类摘要）

> **轮次**：Rc（2026-11-19）｜**PREREG**：`RCPREREG-20261119-v1` + `AMENDMENT-01`（有效 v1.1）
> **性质**：证据轮。**不改算法、不改产品、不越级闭合。**
> **状态**：G0 PASS｜G1 **未闭合（model-conditional）**｜G2 PASS｜G3 **model-conditional pass**｜G4 已报告｜G5 **未验证**
> **读法**：§〇 一句话 → §一 G0–G5 → §二 关键数字 → §三 能写/不能写 → §四 限制 → §五 证据索引。

---

## 〇、一句话

Rc 三腿（O 真实 CUI 捕获 + O-sim 1000/臂/档 + E 10 场景端到端）与 A 对齐、H 协议均已完成。**在离线 model-conditional 模型内**，d=10 的 `C_d`：A0 `0.9558` [0.9392, 0.9653]、A1 `0.9613` [0.9460, 0.9705]、A2 `0.9601` [0.9437, 0.9688]；**但 G1 特征对齐未闭合**（核心特征 tools/checkpoint 分布失败，重加权 ESS=40.8），所以这些数字**不是真实覆盖**，只能写 `model-conditional`。d=1：A0 `0.8376`、A1 `0.9507`（S1/S2 稳健）、A2 `0.9041`（区间未确证；S1 下点估计 `0.8953`）；**q 单独不足以救 d=1，A1 的每回合 1 点更稳**。

---

## 一、G0–G5（三值 + 判据）

| Gate | 判定 | 证据 / 说明 |
|---|---|---|
| **G0 定义冻结** | **PASS** | `RC_PREREG.md` + `RC_PREREG.freeze.json`（2026-11-19 17:54 +08:00）；`AMENDMENT-01` 数据前澄清（18:05） |
| **G1 特征对齐** | **未闭合 / model-conditional** | `tools_per_turn` KS D=0.714、p=1.6e-146、中位数比 0.429；`checkpoint_bytes` D=0.953、p≈0、比 15.93；重加权 ESS=40.8<200；事件类型（发生口径）TVD 0.060 通过；turn/write/bash `NOT_ALIGNABLE`。见 `RC_ALIGN.md` |
| **G2 捕获链** | **PASS** | O-rig 真实 CUI：baseline 180/180 captured+verify；4 类故障定向注入各 30 次，`c_f=1.000`（Wilson 低界 0.886）；E 场景级 p_turn/p_cap 分母含 not-run/partial；边界发生≠捕获已分开 |
| **G3 d=10 基线** | **model-conditional pass** | A0 点估计 0.9558、Wilson 下界 0.9392 ≥0.90；A1/A2 同向。**因 G1 未闭合，不得写成“真实九成达成”** |
| **G4 d=1/2/5** | **已报告（不强制九成）** | d=1：A0 0.8376 / A1 0.9507 / A2 0.9041；d=2：0.9395 / 0.9594 / 0.9535；d=5：0.9539 / 0.9613 / 0.9601 |
| **G5 人因** | **未验证（NOT_RUN）** | 无真实人类触达通道；`RC_HUMAN.md` 仅协议，未伪造数据 |

---

## 二、关键数字

### 2.1 `p_turn` / `p_cap` / `p_rb`

| 指标 | 数值 | 口径 / 备注 |
|---|---:|---|
| `p_turn`（回合边界） | **0.875**，区间 [0.8750, 0.8892] | 冻结式 `1−ΣP(f)c_f`；O-rig 定向 `c_f=1.0`（n=30）；仿真经验 0.8807（在区间内） |
| `p_cap`（五时点均值） | **0.931** | 族：Geass始 .928 / Geass末 .938 / Homura始 .933 / Homura末 .943 / GN004始 .913 |
| `B_d`（恢复成功\|安全点） | **0.9693–0.9701** | O-sim 模型值（p_rb 表 + age 惩罚）；E 实测 9/9 非总失效恢复成功 |
| E pooled `p_turn` / `p_cap` | 0.9533 / 0.9567 | **场景条件口径**，不是 fault-rate 加权；**不可与 O-sim 0.875 直接比较** |
| E `p_rb` | 9/9 非总失效场景 = 1.0；RCE-10 = 0；均值 0.9 | n=1/场景；RCE-09 为 fail-closed 正确性；不写可靠率 |

> O-rig 的 `c_f=1.0` 是**定向注入的条件失败率**（故障瞄准关键持久化步），不是无条件 per-event 率；必须与声明发生率 `P(f)` 组合，O-rig 与 O-sim 均已如此标注。

### 2.2 `C_d` 曲线（1000 episode/臂/档；严格 `C_d=A_d×B_d`；Wilson 95%）

| d | A0 C_d [CI] | A1 C_d [CI] | A2 C_d [CI] |
|---:|---|---|---|
| **1** | **0.8376** [0.8118,0.8577] | **0.9507** [0.9336,0.9610] | **0.9041** [0.8809,0.9180] |
| **2** | **0.9395** [0.9202,0.9505] | **0.9594** [0.9437,0.9688] | **0.9535** [0.9358,0.9627] |
| **5** | **0.9539** [0.9369,0.9636] | **0.9613** [0.9460,0.9705] | **0.9601** [0.9437,0.9688] |
| **10（基线）** | **0.9558** [0.9392,0.9653] | **0.9613** [0.9460,0.9705] | **0.9601** [0.9437,0.9688] |
| **30** | **0.9558** [0.9392,0.9653] | **0.9613** [0.9460,0.9705] | **0.9601** [0.9437,0.9688] |

- `A_d`（安全点覆盖）与 `B_d` 的分解见 `RC_OFFLINE.json`；`C_d` 已独立复算 `max|A×B−C|=0`。
- **d=1 A2**：点估计 ≥0.90，但 Wilson 下界 0.8809 <0.90 → **“点估计达到、区间未确证”**；S1（中点按 checkpoint 真实故障率）下点估计 **0.8953 <0.90**，不稳健。
- **d=1 A1**：S1 `0.9352`、S2 `0.9516`，点估计与 Wilson 下界均 ≥0.90 → 稳健。
- **d=10 三臂**：S1/S2 下点估计与 Wilson 下界仍全部 ≥0.90 → 稳健（model-conditional）。

### 2.3 密度 / 成本 / 过度保护

| Arm | checkpoints/回合 | 额外点/回合 | 成本 bytes/回合 | d=10 过度保护率 |
|---|---:|---:|---:|---:|
| A0 | 6.000 | 0 | 12476 | n/a |
| A1 | 7.000 | 1.000 | 14556 | 0.499 |
| A2 | 6.358 | 0.358 | 13220 | 0.670 |

- A2 q 校准 AUC=0.720（seed 20261121，仅看 AUC）；触发率 0.358，**onset 回合触发率 0.675**，灾前有用触发 0.942。
- A1 每回合 1 点把 d=1 的“1 回合窗口”变成始终含中点，因此 d=1 提升最大；A2 只在 q 触发时补点，故 d=1 收益较小且对中点捕获率假设敏感。

### 2.4 共同失效（不假设独立）

| 类（A0） | n | d=2 A_d / C_d | d=10 A_d / C_d |
|---|---:|---|---|
| storage_window_fault（相邻 2–5 点） | 117 | 0.9231 / **0.8547** | 0.9915 / **0.9231** |
| silent_corruption（污染后 checkpoint） | 190 | 0.9684 / 0.9474 | 0.9895 / **0.9684** |
| total_loss | 6 | 0 / 0 | 0 / 0 |
| event_loss | 155 | 0.9871 / 0.9032 | 1.0000 / 0.9161 |

- **共同失效确实拉低 d=2/d=10**；d=10 仍高于 0.90（model-conditional）。
- S2（按回合槽损坏，保守化）下 A1 相对 A0 的 d=2 优势从 +0.0513 收窄到 +0.0085，排序不变；主模型略微高估了“点更密”的抗共同失效优势，已如实登记。

### 2.5 E 端到端（真实 CUI + 私有 workspace；10 场景）

| 项 | 结果 |
|---|---|
| 场景通过 | **10/10**（RCE-01..10；must-protect 断言全过） |
| 场景级安全点 | d=1 **8/10**、d=2 **8/10**、d=10 **9/10** |
| 失败/降级 | RCE-06（相邻窗口）d=1/d=2 不安全；RCE-10（存储总失效）无安全点、p_rb=0；**RCE-10 的 PASS = 如实报告失败，不是恢复成功** |
| `p_rb` 偏差 >0.05 | RCE-03 event_loss 实测 1.00 vs PREREG 0.92（Δ+0.08，n=1 描述性，未重拟合） |
| 特征 | 300 行（30×10）；`bash_ratio=null`（watch/归因缺失，未伪造） |

### 2.6 特征对齐（G1）

| 特征 | 离线中位数 | E 中位数 | 判定 |
|---|---:|---:|---|
| `tools_per_turn` | 7.0 | 3.0 | **FAIL**（KS p=1.6e-146；比 0.429） |
| `checkpoint_bytes` | 1321 | 21048 | **FAIL**（KS p≈0；比 15.93） |
| 事件类型（发生口径） | — | — | PASS（TVD 0.060） |
| `turn_length_s` / `write_bytes` / `bash_ratio` | — | — | **NOT_ALIGNABLE**（E 是合成 real replay 夹具；无生产 turn/write 轨迹；watcher 缺失） |

- 重加权（tools 五分位 × checkpoint 三分位）：ESS=40.8<200，支撑域不重叠 → **失败**。
- **G1 = model-conditional**：离线 `C_d` **不可外推**为真实覆盖。

---

## 三、能写 / 不能写

| 可以写（有证据） | 不能写（无证据/越界） |
|---|---|
| d=10 model-conditional：A0 0.9558、A1 0.9613、A2 0.9601（CI 如上） | “真实九成已达成” / “d=10 真实覆盖 95.58%” |
| A1 d=1 model-conditional 0.9507，S1/S2 稳健 | “d=1 零投机已九成” |
| A2 d=1 点估计 0.9041、区间未确证；S1 下 0.8953 | “q 是主机制 / q 已足够” |
| 真实 CUI baseline 180/180 捕获；4 类故障定向 c_f=1.0（n=30） | “五时点=捕获保证” |
| E 10/10 预注册场景通过（must-protect） | “可靠率 / 所有灾难扛住” |
| 共同失效会拉低 d=2/d=10；storage/silent 结论 | “相邻边界独立” |
| G1 未闭合 → 离线 model-conditional | “离线=端到端真实覆盖” |
| H 未运行 | “用户接受丢 10 回合 / 90% 人群满意” |
| Rc 证据轮不改算法 | “undo A 已产品级闭合”（域外，主线程另一叶） |

---

## 四、限制与残差（不静默）

1. **G1 未闭合**：无生产 turn-length / 写量 / bash 归因轨迹；E 是真实 CUI 的合成 real replay，不是生产会话捕获。核心 tools/checkpoint 分布亦不齐；重加权失败。→ 离线 `C_d` 只能 `model-conditional`。
2. **E 覆盖**：10 场景 × n=1/场景；RCE-10 预期失败；RCE-09 为 fail-closed；不写可靠率。E 的 pooled p_turn/p_cap 是场景条件口径，不能与 O-sim 的 fault-rate 加权 `p_turn` 混用。
3. **H 人因**：`NOT_RUN/未验证`；协议已交付，需真实人类执行。
4. **A2 d=1 不稳健**：S1 下点估计跌破 0.90；q 不是第一杠杆。
5. **共同失效口径**：主模型按 K 个连续 checkpoint 损坏；S2 按 K 个连续回合槽损坏后，A1 的 d=2 优势收窄（已报告）。
6. **p_turn 口径差**：冻结式 0.875 vs 仿真经验 0.8807（≈0.6pp，区间内）；未据此改口径。
7. **RCE-03 p_rb 偏差**：n=1 描述性，未重拟合。
8. **未使用真实 provider**；无 L2/field 证据。
9. **undo A 域外**：主线程另一叶执行；Rc 不等待、不争共享端口。
10. **共享面**：Rc 各叶未触碰 4096/8770/23333/23336；未重启核/桥；未按名杀进程。其他支线同期有并发活动（非 Rc 所致）。

---

## 五、证据索引

| 内容 | 路径 |
|---|---|
| PREREG / 冻结 / 澄清 | `test_reports/f38/rc_20261119/{RC_PREREG.md,RC_PREREG.freeze.json,RC_PREREG_AMENDMENT-01.md}` |
| O-rig（真实 CUI） | `test_reports/f38/rc_20261119/offline/rig/{rig_measurements.json,rig_raw.jsonl,O_RIG_REPORT.md,RIG_API.md}` + `f40/**` |
| O-sim（离线） | `test_reports/f38/rc_20261119/offline/sim/{RC_OFFLINE.json,RC_OFFLINE.md,RC_SENSITIVITY.json,RC_SENSITIVITY.md,features_offline.jsonl}` + `f40/**` |
| E（端到端） | `test_reports/f38/rc_20261119/e2e/{RC_E2E.json,RC_E2E.md,features_e2e.jsonl,E_REPORT.md}` + `f40/**` |
| A（对齐） | `test_reports/f38/rc_20261119/{RC_ALIGN.md,align/RC_ALIGN.json,align/A_REPORT.md}` + `f40/**` |
| H（人因） | `test_reports/f38/rc_20261119/{RC_HUMAN.md,human/RC_HUMAN.json,human/PROTOCOL_APPENDIX.md}` |
| 组账 | `test_reports/f38/rc_20261119/GROUP_LEDGER.md` |
| GL 独立复算 | `test_reports/f38/rc_20261119/gl_audit/GL_AUDIT.json` + `gl_audit/f40/gl_audit/` |
| 四锚 | `.trae/specs/f38-rc-turn-axis/{spec.md,topology.md,tasks.md,checklist.md,note.md}` |

---

## 六、结论（按实）

- **Rc 跑到哪**：三腿与 A/H 均完成；G0/G2/G4 通过；G1 未闭合；G3 仅 model-conditional；G5 未验证。
- **d=10**：A0/A1/A2 的 `C_d` 在 model-conditional 模型内均 ≥0.90（A0 0.9558、A1 0.9613、A2 0.9601）；**不是真实覆盖**。
- **d=1**：A0 0.8376；A1 0.9507（稳健）；A2 0.9041（区间未确证，S1 0.8953）。
- **是否 model-conditional**：**是**（G1 未闭合）。
- **能否进入人类摘要/技术报告改写**：**可以按 model-conditional 口径改写；不得写真实九成/可靠率**（详见 `RC_HANDOFF.md`）。
