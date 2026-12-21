# f38-b · 真实故障密度规则（W27-A · real coverage 的故障点布法）

> **角色**：W27-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **性质**：只读诊断——从估计器代码与真实证据读出「real coverage 计算时故障点如何布」，作为 v6.9 对齐依据。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/诊断 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（consistency.py + 真实 step_trace），无涉争/停手 | 叶 ref：判闭合/接口 | 本文件 |
| N2 收口 | 叶：交回，不自闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | 本文件 §2–§4 |

## §1 估计器口径（只读证据，含代码位置）

- **覆盖规则**（`consistency.py:2901 _w16_ind` / `fixture_v6_4.py:188 coverage_for` 同式）：
  对每个 disaster `(s_f,w_f,seq_f)`，存在 safe `(s,w,q)` 使 **同会话** s=s_f、`(w,q)<(w_f,seq_f)`（严格早于）、`d_w=(w_f-w if w<w_f else 0)≤d` ⇒ 该 disaster 被覆盖。`coverage@d = mean_trials(exists d-available)`。
- **disaster 集合（关键）**：
  - `consistency.py:2986-2987`（W16）：`dis = [(session_id, window_index, step.seq) for r in recs if r["decision_event"]=="tool_event"]`。
  - `consistency.py:3462-3464`（W17-B）：canvas = **pooled S2 real write steps**；S0 = 每窗 window_close（窗末步）当作 safe。
  - `consistency.py:5524-5537`（W25）：`dis = … decision_event=="tool_event"`；canvas = S2k1+S2k3 的 tool_event 步。
  - ⇒ **disaster = 每一个 `tool_event` 写步**（S2 稠密 canvas 上「每步一个试验」），**不是每窗一个**。

## §2 真实故障密度/相位实测（当前协议 = W14+W18 的 S2 canvas）

> 数据源（只读）：`f38b_w14_arms_*` / `f38b_w18_arms*` 的 `step_trace.jsonl`（`arm_id=="S2"`，`decision_event=="tool_event"` = disaster）。

| 指标 | 实测值 |
|---|---|
| S2 canvas 窗数 | **11** |
| disaster 试验总数 | **84** |
| 每窗平均 disaster 数（密度） | **7.64 / 窗** |
| 每窗 disaster 数直方图 | `{2:1, 4:1, 6:6, 12:2, 18:1}` |
| **tool_event 覆盖「每一步」的窗** | **11 / 11（100%）** |
| 相位（窗内相对步序号）直方图 | `{0:11, 1:11, 2:10, 3:10, 4:9, 5:9, 6:3, 7:3, 8:3, 9:3, 10:3, 11:3, 12:1, …, 17:1}` |

**判读**：
- **密度 = 每写步（per-write-step）一个 disaster**（不是每窗一个）；一窗贡献 = 其写步数（1..18），非固定 1。
- **相位 = 全覆盖**：窗内每一步都是 disaster（11/11 窗 tool_event 覆盖全部步），**无固定偏移/相位采样**；相位直方图按窗长自然累积（长窗多计、短窗只覆盖低位）。
- 分母 = 所有非空窗的**全部写步**；coverage 对每个写步独立计 1/0。

## §3 与 fake v6.8 的差异（对齐点）

- fake v6.8 `fixture_v6_4.py:169 faults_from_canvas`：**每非空窗仅 1 个 disaster**（`rng.randrange(len(seqs))` 均匀选 1 步）→ **窗级密度、单相位随机**。
- real：**每写步 1 个 disaster**（全步、全相位）→ **步级密度**。
- ⇒ 唯一对齐动作：fake 故障注入由「每窗 1 点」改为「**每写步 1 点**」（密度/相位与 real 完全一致）；**估计器公式、臂参数（S3 v6.8）、阈值/CB-1/CB-2/①②④门均不动**。

## §4 对齐后预期（定性，不写数值目标）

- 分母由「窗级 ~窗数」变为「步级 ~总写步数」，与 real 分母同口径；coverage 应对每个写步独立判定 ⇒ 向 real 收敛方向移动。
- **coverage 仍须涌现**（不 fit holdout、不以覆盖率为目标）；若仍不达 CB-1 ⇒ 如实 FAIL、停止迭代（须人类再裁）。
