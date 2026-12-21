# f38-b · FIXTURE_V6.2 W17-C 报告（fake 注入/失败模型对齐真实 fail-closed + n_writes 3-bin · 合成筛查，非产品结论，非 G3）

> **角色**：W17-C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`execution/E3/FIXTURE_V6.2_PREREG.md`（body SHA `dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W17-C 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W15 pooled + v6.1 历史 + W10-A/W16-B2 真实语义 + §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | `FIXTURE_V6.2_PREREG.md`(SHA) |
| N3 拟合/生成/跑 | 叶：只新增 fixture_v6_2 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合；失败模型对齐 | `fixture_v6_2.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 supersede v6.1 + 改了什么

- **被取代件**：v6.1 预注册（旧 body SHA `7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024`），历史引用保留。
- **改了什么**（相对 v6.1，**只改 fake 模型不改判据/阈值/产品默认**）：
  1. **注入/失败模型对齐真实 fail-closed**：fixture 内实现 per-class 真实处理（crash/write_interrupt/storage_window/silent_corruption 走 fail-closed；event_loss honest-partial；total_loss fail-closed-single）；派生规则不变（有 false-complete 声明 → fail-open）。不动 `inject.py` / `consistency.py` / 一致性判据。
  2. **n_writes 类别校准**为 3-bin `{0, 1-2, 3+}`（冻结建模选择），目标 3-bin TVD ≤0.10；exact-category TVD 如实报。

---

## §2 ④ 6 类 fake v6.2 失败语义 vs real（对齐表）

| fault_class | fake v6.2 | real (W10-A/W16-B2) | 对齐 |
|---|---|---|---|
| crash | fail_closed | fail_closed | ✓ |
| write_interrupt | fail_closed | fail_closed | ✓ |
| storage_window | fail_closed | fail_closed | ✓ |
| silent_corruption | fail_closed | fail_closed | ✓ |
| event_loss | honest_partial | honest_partial | ✓ |
| total_loss | fail_closed_single | fail_closed_single | ✓ |

**6/6 对齐，无 fail_open**（v6.1 的 crash=recover / write_interrupt=degrade / storage_window=degrade 已修复）。

---

## §3 ① 分布 v6.1 vs v6.2（gen N_DIST=200 vs real holdout 31）

| 指标 | v6.1 | v6.2 |
|---|---|---|
| cost KS D/p | 0.1356 / 0.6745 | 0.1356 / 0.6745 |
| tools KS D/p | 0.1356 / 0.6745 | 0.1356 / 0.6745 |
| **TVD n_writes exact** | 0.2521 | **0.2521**（未变） |
| **TVD n_writes 3-bin gen vs holdout** | — | **0.1356** |
| TVD n_writes 3-bin calib vs holdout（floor） | — | **0.0928** |

holdout 3-bin {0:0.419, 1-2:0.355, 3+:0.226}；gen 3-bin {0:0.555, 1-2:0.225, 3+:0.220}；calib 3-bin {0:0.512, 1-2:0.268, 3+:0.220}。

**诚实判定**：gen-vs-holdout 3-bin TVD=0.1356 **>0.10**（frozen P2 判 False）。驱动 = **N_DIST=200 bootstrap 采样噪声**（gen 空窗 0.555 vs calib 0.512；gen 1-2 0.225 vs calib 0.268）。**calib↔holdout 3-bin 地板=0.0928≤0.10**（calib-only 可达下限）；exact TVD 0.2521 为真实 calib/holdout 差异。

---

## §4 判定与四值

- **P1** 失败语义 6/6 对齐：**成立**（④ 已修复）。
- **P2** gen-vs-holdout 3-bin TVD ≤0.10：**不成立**（0.1356）。
- **P3** tools/cost KS p≥0.05：**成立**（0.6745）。
- **P4** 网格可判读：**成立**（120 格 PASS）。
- **F-c**（① 仍 FAIL）**触发**；**F-d**（失败语义 FAIL）**未触发** ⇒ **`matches_prereg = False`**（诚实，**未调参**：未改 N_DIST、未改分层、未用 holdout）。
- **四值**：多窗会话（WPS=3、仅非空窗、末写承载 close）trace，120 格 cell 全 `PASS`（=可判读，非产品通过）；windows=8、faults=6、n=18/cell；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w17_calib_20261125T103844Z/**`；`PASS`（网格可判读）、rc=0、wall≈0.59s、orphans=0、mdlt_gate=off；RSS child≈11.2MB、avail_min≈13689MB。
- **生成器/测试**：`bench/f38b/fixture_v6_2.py` + `tests/test_f38b_fixture_v6_2.py`（10 测试）；含 v3–v6.2 在内 f38b 套件 **130 passed**。

---

## §5 残差与三值交接

- **残差**：(1) ① gen-vs-holdout 3-bin TVD 0.1356 受 N_DIST=200 采样噪声影响（floor 0.0928）；若要 ≤0.10 须**新 prereg** 增大 N_DIST 或用分层分配（不得在本案事后改）；(2) exact-category TVD 0.2521 为真实 calib/holdout 差异，如实保留、不宣称精确一致；(3) **治理侧提示**：`consistency.py` 的 `_derive_mode`（固定，非本叶写面）对 crash/write_interrupt/storage_window 只能产 recover/degrade、**无法表达 fail_closed**；若 G3 ④ 闸门直读 `_derive_mode`，需治理侧裁决（超出本叶写面）。本叶已交付忠实 fail-closed 的 fake 失败模型 + 6/6 对齐表。
- **(1) 过程**：N1 读入 W15 pooled + v6.1 历史 + W10-A/W16-B2 真实语义 + §4.2 → N2 冻结 → N3 fixture_v6_2 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：冻结=已冻结；生成器=已实现；v6.2 实跑=已完成（合成筛查 PASS=可判读；`matches_prereg=False`：④ 6/6 对齐、① TVD 3-bin 0.1356>0.10）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：④ FIXED（fail-closed 6/6）；① cost/tools KS p=0.6745、TVD exact 0.2521 / 3-bin 0.1356（floor 0.0928）。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
