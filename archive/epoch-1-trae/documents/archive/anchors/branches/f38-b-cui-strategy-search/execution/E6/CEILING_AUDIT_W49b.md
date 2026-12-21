# W49b · Δceiling 混淆审计（CEILING_AUDIT_W49b）

> **角色**：叶 · 对抗性审计（不是确认）。只读 W49 产物与其代码；不改冻结物；不起实例/端口；脚本 ≤5min（实测 ~4s，代码内 deadline 240s）。
> **召回**：翁法罗斯之环（M4-ringofamphoreus，本支线执行面可写，无跨线）/ TSL（共享面只读）/ lelouch（G0，叶角色）。
> **产物**：本 md + `test_reports/f38/f38b_w49b_audit/{audit_w49b.py,audit_w49b_results.json}`。
> **三值**：`[已证实]`=脚本直算可复算；`[推断]`=机理未独立核；`[当前不可判定]`=缺数据。**不宣称闭合**，验收归上级/人类。
> **claim 上限**：同 W49，`model-conditional`（声明 v2 崩溃模型内）。

---

## §0 一句话结论

**Δceiling 没有被"打点数"污染（oracle 实际用点 ≤ uniform，绝不多花），但被"放置自由度"污染**：uniform 被钉死为"每窗恰 min(k,|w|) 点、窗内随机"，oracle 可任意位置/任意窗内个数。把自由度对齐后（危险信息净价值 haz-info），**最大仅 +11.9pp，≥15pp 格数 = 0**；raw Δceiling 的 ≥15pp 全部来自"自由最优间距（盲）vs 每窗 1 点 uniform"的结构差——W49 自己已用 `flat Δ` 指出这点，但 §1 的"≥15pp⇒放置有空间"把结构差与危险信息混读了。`.859 @ k1/d1` 在该画布上**数学可能**，但只因 S2k3 画布极小（5–6 步/会话、C=3–4，≈每步一点），**不是"1 点保护多步"**。

---

## §1 打点数是否等量（Q1）

uniform 用点 = `place_uniform`（`crash_model.py:222,238`：每窗 `min(k,|w|)`）；oracle 预算 `C = Σ_w min(k,|w|)`（`oracle.py:100-102`），但 DP 在**并列最优时取更少点**（`oracle.py:166-202`，`best` 仅在 `>` 时更新）。

k=1·d=1 实测（`audit_w49b.py` Q1；per-window 明细见 JSON）：

| cell | uniform 总点 | oracle 总点 | N 步 | 总量相等 | 每窗对比（S3·medium） |
|---|---:|---:|---:|:--:|---|
| S3\|low/med/high\|k1\|d1 | 8 | **5** | 19 | **否** | ses1 win[4,7] C=2 用2；ses2 [2,2,1] C=3 用2；ses3 [1,1,1] C=3 用**1** |
| S2k3\|low/med/high\|k1\|d1 | 7 | 7 | 11 | 是 | ses1 [?,..] C=4 用4；ses2 C=3 用3 |

**结论**：S3 上**不等量**（uniform 8 / oracle 5），但方向是 **oracle 用得更少**——覆盖对加点单调不减，故"限制 oracle 到与 uniform 同计数"只会↑其覆盖、不会↓Δ。⇒ **Δ 未被打点预算虚增**。W49 §1/§2.1 "oracle 用同一 C" 表述不精确（应为"≤C，并列取最少"），但不改变结论方向。`[已证实]`

---

## §2 放置自由度是否对等（Q2）

**否，两个约束集不同**：
- uniform：每窗**恰好** `min(k,|w|)` 点，位置窗内随机（`crash_model.py:222-240`）。
- oracle：**任意位置 + 任意窗内个数**（0/1/>1 皆可），仅受总数 ≤C（`oracle.py:153-202` 自由选索引）。

证据：`oracle_selection_seq_by_cell` 与 Q1 的 `oracle_per_window`（如 S3 ses2 只落 2/3 窗、ses3 只落 1/3 窗）。**⇒ Δraw = oracle − uniform 同时含"自由度差"与"危险信息差"，不能整体读作 q/危险感知的价值。** W49 已用 `flat Δ`（同自由度但常数权重）拆出自由度差，方向正确。`[已证实]`

---

## §3 最小反例与 `.859` 可行性（Q3）

**单窗 6 步、只允许 1 点、d=1**（`oracle.py` DP 直算，W=4/5/6/8 同趋势）：

| W | C | 最大覆盖步数 | max P(L≤1) |
|---|---:|---:|---:|
| 6 | 1 | **2** | **0.333**（=2/6） |
| 4 | 1 | 2 | 0.500 |
| 8 | 1 | 2 | 0.250 |

- 为什么是 2 而非 1：**步 1 由虚拟起点 `seq0=min(seq)-1` 白送覆盖**（dist=1），点再覆盖其**下一**步；共 2。
- 即便按题面"1 点覆盖 1 个后续点"的严格读法，上界也只有 **1/6=0.167**。两者皆 **< 0.859**。

**真实 S2k3·medium·k1·d1**（Q3 feasibility）：ses_qevgqh `n=5,C=4,pts=4,covered=5/5,h_weight=1.00`；ses_yrq4jt `n=6,C=3,pts=3,covered=4/6,h_weight=0.743` → 加权 **0.859**。

**判定**：`.859` 在该画布上**数学可能**，但机制是**预算 C 相对 N 极大**（5 步配 4 点、6 步配 3 点 ≈ 每步一点），**不是**"1 点保护多步"。它是**画布极小伪影**，不可外推、不能反证原式有误。`[已证实]`（数值）/ 对"每点保护倍数"的解读 = **不可能**。

---

## §4 等计数 / 等自由度重算（Q4）

`audit_w49b.py` 全 96 格直算：`delta_exact = P_oracle − P_uniform_exact`；`flat = P_oracle(常数权重) − P_uniform_exact(常数权重)`；`haz = delta − flat`。

**k=1/d=1 六格**（与 W49 §3 数值一致，差 ≤0.2pp）：

| cell | Δ（等计数/recompute） | flat（自由度差） | **haz（等自由度）** |
|---|---:|---:|---:|
| S3·low | +8.89 | +6.02 | +2.88 |
| S3·medium | +14.41 | +6.02 | +8.39 |
| S3·high | +17.90 | +6.02 | **+11.89** |
| S2k3·low | +21.24 | +18.18 | +3.06 |
| S2k3·medium | **+24.13** | +18.18 | +5.95 |
| S2k3·high | +23.98 | +18.18 | +5.80 |

**全 96 格汇总（并列 W49 原表）**：

| 量 | max | max 格 | ≥5pp 格数 | ≥15pp 格数 |
|---|---:|---|---:|---:|
| **W49 原表 Δceiling**（MC 点） | +24.1pp | S2k3·med·k1d1 | 20 | 5（含 S3·med 实为 14.4pp exact / 15.3pp point） |
| **Δ（等计数，exact 重算）** | **+24.13pp** | S2k3·med·k1d1 | **19** | **4** |
| flat（自由度差 alone） | +18.18pp | S2k3·low·k1d1 | 15 | **3**（S2k3 全档） |
| **haz（等自由度）** | **+11.89pp** | S3·high·k1d1 | **5** | **0** |

> 注：Δ 等计数 ≈ 原表（不是被预算洗高的）；偏差仅"20→19、5→4"来自 exact vs MC 点、及 S3·med 恰在 15pp 边界（exact 14.41 < 15）。`[已证实]`

---

## §5 修正后判决（Q5，按 W49 冻结规则：max<5pp⇒关；≥15pp 且集中⇒开）

- **raw Δceiling（等计数）**：max +24.1pp、≥15pp 且集中 k1·d1 ⇒ 规则判"**开**"——但**全部 ≥15pp 由 flat 结构差贡献**（S2k3 flat 单独 +18.2pp 已越 15pp 线；S3 的 ≥15pp 靠 haz+flat 叠加）。
- **等自由度（haz-info，危险信息/放置智能的真正净价值）**：max **+11.9pp < 15pp**，**≥15pp 格数 = 0** ⇒ 冻结规则"≥15pp 且集中⇒开"**不触发**，落入 5–15pp 中间带。

**修正后判决 = `不可判定（中间带 5–15pp）`**，对"危险感知放置/可被 q 兑现的上限"而言：
- "开"仅在 **"盲的最优间距 vs 每窗 1 点 uniform"** 这一**结构能力**意义上成立（真实规划器可自由放置确实是可用增益）；
- 不能据此说"危险信息/放置上限有 ≥15pp 空间"——等自由度后无任何格达 15pp。

**这不翻转 W49 的操作结论**（`q 排序子线关`、`q 贡献 10–14%`）——反而**更强地支持**它。被修正/需降级的是 §1 的"≥15pp ⇒ 放置有空间"表述：应写成"**结构（自由间距）空间大，危险信息空间 ≤12pp**"。

---

## §6 复算命令 / 未闭合

```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"
python test_reports\f38\f38b_w49b_audit\audit_w49b.py   # ~4s，写 audit_w49b_results.json
```

**未闭合 / 不可判定**：① W49 原表 20/5 与 exact 19/4 的差需 W49 侧确认是否改写为 exact 口径（边界格 S3·med 14.41 vs 15.33）；② "自由放置 vs 每窗1点"是否算**合法可兑现能力**（真实规划器能否跳出每窗 1 点）——属设计口径，需上级/人类裁定；③ 本审计仅该模型内，真实世界聚集度仍 `[当前不可判定]`（同 W49 §4.2）。

---

## 附：证据索引

| 内容 | 路径 |
|---|---|
| 审计脚本 / 结果 | `test_reports/f38/f38b_w49b_audit/{audit_w49b.py,audit_w49b_results.json}` |
| 被审 W49 收口 | `.trae/specs/f38-b-cui-strategy-search/execution/E6/CEILING_W49.md` |
| 被审 oracle 代码 | `modules/模块14_崔判官系统/bench/f38b/v2/w49/oracle.py`（:100-102,:153-202,:311-339） |
| 被审 uniform 置点 | `modules/模块14_崔判官系统/bench/f38b/v2/crash_model.py:222-240` |
| 被审原始结果 | `test_reports/f38/f38b_w49_ceiling_20261127T075729Z/w49_ceiling_results.json` |
| 中层复算（flat） | `test_reports/f38/f38b_w49_group/verify_ceiling.json` |
