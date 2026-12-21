# f38-b · SPLIT_V7 + FIXTURE_V6.6 W21-A/B 报告（分层重划分 + 参数化 canvas 重估 · 合成筛查，非产品结论，非 G3）

> **角色**：W21-A/B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`execution/E3/SPLIT_V7_PREREG.md`（body SHA `984797ff43a2c782b22715feed46215957ed2759d09a61543c6e44c43030664a`）、`execution/E3/FIXTURE_V6.6_PREREG.md`（body SHA `3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W21-A/B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W11–W19 pooled 源 + W15 pooled + v6.5 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后拟合 | `SPLIT_V7_PREREG` / `FIXTURE_V6.6_PREREG`(SHA) |
| N3 落盘/拟合/跑 | 叶：只写自身写面 | 卡4：不产产品红绿 | 叶 §二：划分键确定、参数化采样、coverage 涌现 | `split_v7_assignment.jsonl` + `fixture_v6_6.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 A｜分层重划分（SPLIT_V7）

- **语料**：全部 pooled 真窗（W11–W19），按 `(arm,session,window)` 去重。**总数 107（去重前后 107，0 丢弃）**。
- **来源分布（wave×arm）**：w11 S0 2/S2 5/S3 2；w12 S2 5；w13 S0 2/S2 8/S3 4；w14 S0 17/S2 17/S3 10；w18 S0 4/S2 7/S3 24。
- **划分键**：stratum=`(wave,arm)`；`window_key="arm|session|window"`；`sha256(window_key)[-1] < 128` → calibration，否则 holdout（层内 ~50/50）。
- **窗数**：**calib 62 / holdout 45**。
- **`SPLIT_V7` body SHA256**：`984797ff43a2c782b22715feed46215957ed2759d09a61543c6e44c43030664a`。
- **旧划分 DEFECT 标注**：W15 hash（calib=W15-only / holdout/real=W18）**标 `DEFECT(confounded_split)`**；旧读数（W15–W20）保留并列、不回填。
- **归属清单**：`test_reports/f38/f38b_w21_split_20261125T163411Z/report/split_v7_assignment.jsonl`（每行 window_key/wave/arm/split）。
- **诚实发现**：分层落地，但 **calib 空窗率 0.565 vs holdout 0.378（nw KS 0.187）仍不齐** ⇒「同源同分布」**只部分达成**（去除了 W15-only vs W18 硬错配，但空窗/大窗残留层内不均；(wave,arm) 层小且空窗聚集）。

---

## §2 B｜fixture v6.6（新 calib 重估，仍只参数化）

- **FIXTURE_V6.6 body SHA256**：`3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`（supersede v6.5 `224ecfb5…a8ede`）。
- **参数清单（新 calib 估计）**：turn 数 `{1:7,2:11,3:7,4:3}`；n_writes incl0 `{0:35,1:8,2:7,3:2,4:2,6:6,12:1,18:1}`；空窗率 **0.565**；per_write 中位 4367.5（含 W18 大窗 12/18）。
- **与 v6.5 差异**：v6.5 calib=W15-only 41 窗（DEFECT）；v6.6 calib=SPLIT_V7 62 窗（含 W18），参数重估；**增加双向 fidelity**；机制沿用 v6.4 不变。
- **canvas 三方对比**：

  | 项 | calib | holdout | gen |
  |---|---|---|---|
  | 空窗率 | 0.565 | 0.378 | 0.561 |
  | n_writes incl0 | {0:35,1:8,2:7,3:2,4:2,6:6,12:1,18:1} | {0:17,1:10,2:6,3:1,4:2,5:1,6:7,12:1} | {0:78,1:17,2:21,3:7,4:1,6:13,12:1,18:1} |

---

## §3 双向 fidelity（必报）+ emergent coverage（非拟合）

- **fit fidelity（gen vs 新 calib）**：空窗 |Δ|=**0.0034**；nw TVD=**0.056** ⇒ **PASS**。
- **泛化 fidelity（gen vs 新 holdout）**：空窗 |Δ|=**0.183**（>0.10）⇒ **FAIL**（因 calib/holdout 空窗率本身不齐，见 §1 诚实发现）。
- **机制参数**：沿用 v6.4（S2 dense / S3 sparse），未改。
- **emergent coverage（涌现，非拟合）**：

  | 臂 | d0 | d1 | d2/d5/d10 | real d1 | \|Δ\| d1 |
  |---|---|---|---|---|---|
  | S2 | 0.541 | **0.656** | 0.705 | 0.8929 | **0.2372** |
  | S3 | 0.492 | **0.607** | 0.656 | 0.6897 | **0.0831** |

  **S3 ③ 门 PASS（Δ0.083≤0.10）**（相对 W20 0.513、v6.4 0.843 显著收敛）；**S2 ③ 门 FAIL（Δ0.237）**。coverage 由参数化 canvas + 机制 + fault 结构涌现，emergent≠real（未 fit）。

---

## §4 判定与证据 + 四值

- **判定**：`matches_prereg = **False**`（诚实，未调参/fit）。P1 参数化/机制沿用成立；P2 fit fidelity PASS；**泛化 fidelity FAIL**；P4 网格成立；**P3 ③ 门：S3 PASS / S2 FAIL ⇒ 门 FALSE**。
- **四值**：grid 120 格 cell 全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；④ 6/6（沿用）。
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w21_split_20261125T163411Z/**`；`PASS`（网格可判读）、rc=0、wall≈1.1s、orphans=0、mdlt_gate=off。
- **生成器/测试**：`bench/f38b/fixture_v6_6.py`（复用 v6.2/v6.4 只读；SPLIT_V7 + 参数化 canvas）+ `tests/test_f38b_fixture_v6_6.py`（8）；f38b 套件 **164 passed**。
- **残差/下一跳**：① 空窗率层内不均（(wave,arm) 分层不足，需 (wave,arm,empty-class) 或更多窗）；② S2 emergent 仍低（calib 空窗 0.565+小窗居多）；③ ① 分布门本波用 n_writes 结构代理（KS 0.187，反映 calib/holdout n_writes 不均）。**未 fit coverage、未回填带值、未改阈值。**

---

## §5 三值交接

- **(1) 过程**：N1 读入 → N2 冻结 SPLIT_V7（SHA `984797…`）+ v6.6（SHA `3577fb…`）→ N3 落盘 assignment + 参数化采样 + 跑 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：SPLIT_V7=已冻结并落地（calib62/holdout45；但空窗率 0.565/0.378 残留不均）；v6.6=已实现并跑（`matches_prereg=False`：S3 ③ PASS、S2 ③ FAIL、泛化 fidelity FAIL；emergent 非拟合）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：SPLIT_V7 部分达成同源（去除硬错配、残留空窗不均）；v6.6 S3 ③ 收敛到 Δ0.083 PASS、S2 仍 FAIL（Δ0.237）；诚实报、未 fit。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
