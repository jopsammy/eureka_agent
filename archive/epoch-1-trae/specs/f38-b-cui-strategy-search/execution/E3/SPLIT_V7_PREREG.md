# f38-b · SPLIT_V7 预注册（W21-A · 分层重划分：同源同分布 · 先冻后拟合）

> **角色**：W21-A 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**分层重划分冻结件**——修正 W20 已证的 **confounded split**（calibration 冻在旧语料 W15、holdout/real 混入新语料 W18 ⇒ ③ 测的是语料/时间差异）。**冻结划分键（确定性哈希）+ 比例 + SHA256**；**冻结后才拟合**。旧划分标 `DEFECT(confounded_split)`，旧读数保留并列。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W21-A/B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W11–W19 pooled 源 + W15 pooled + v6.5 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结（划分） | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后拟合 | 本文件冻结 body + SHA + assignment |
| N3 落盘归属 / 拟合 | 叶：只写自身写面 | 卡4：不产产品红绿 | 叶 §二：划分键确定、不挑 | `split_v7_assignment.jsonl` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `SPLIT_V7_AND_V6.6_W21_REPORT.md` |

---

## §1 语料与缺陷定性

- **缺陷（W20 已证）**：W20 calibration = W15 语料（旧），holdout/real = W18/19 新语料 ⇒ 不同源；③ 测的是语料/时间混杂，而非机制保真。
- **语料 = 全部 pooled 真窗（W11–W19 各批次）**：W11–W14 取自 W15 pooled；W18 取自 `f38b_w18_arms_20261125T153334Z` + `f38b_w18_arms2_20261125T160006Z`。按 `(arm, session, window)` 去重。
- **总数 = 107 窗（去重前后均 107，0 丢弃）**。来源分布（wave×arm）：

  | wave | S0 | S2 | S3 |
  |---|---:|---:|---:|
  | w11 | 2 | 5 | 2 |
  | w12 | 0 | 5 | 0 |
  | w13 | 2 | 8 | 4 |
  | w14 | 17 | 17 | 10 |
  | w18 | 4 | 7 | 24 |

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- SPLIT-V7-BEGIN -->
SPLIT_V7 分层重划分冻结件（同源同分布；先冻后拟合）

[P1] 语料：全部 pooled 真窗（W11–W19 各批次），按 (arm, session, window) 去重；总 107 窗（W11–W14 取自 W15 pooled；W18 取自 w18_arms + w18_arms2 的逐窗 step_trace/arm_step_summary）。
[P2] 分层键：stratum = (wave, arm)。
[P3] 划分键（确定性哈希）：window_key = "<arm>|<session>|<window>"；b = sha256(window_key.encode("utf-8")).digest()[-1]（末字节）；若 b < 128 → calibration，否则 holdout（层内 ~50/50）。
[P4] 比例：层内确定性哈希 ~50%。预期（按本规则 deterministic）：calib = 62，holdout = 45。
[P5] 纪律：划分键在拟合前固定，不因结果调整；**calibration 与 holdout 同源同分布**（去时间/语料混杂）；holdout 不参与任何参数估计。
[P6] 旧划分（W15 hash FIXTURE-V6 bucket<60，其 calib=W15-only、holdout/real=W18）标 `DEFECT(confounded_split)`；旧读数（W15–W20）保留并列，不回填、不改带值。
[P7] 归属清单：`split_v7_assignment.jsonl`（每行：window_key, wave, arm, split）。
[P8] 不可变：不改判据/阈值/J/产品默认；本划分仅用于 v6.6 参数估计（calib）与泛化检验（holdout）。
<!-- SPLIT-V7-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- SPLIT-V7-BEGIN -->` 与 `<!-- SPLIT-V7-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `984797ff43a2c782b22715feed46215957ed2759d09a61543c6e44c43030664a`**
>
> 旧划分标注：**`DEFECT(confounded_split)`**（W15-only calib vs W18 real）。
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/SPLIT_V7_PREREG.md',encoding='utf-8').read();b=s.split('<!-- SPLIT-V7-BEGIN -->')[1].split('<!-- SPLIT-V7-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结后填写）

- **证据**：`test_reports/f38/f38b_w21_split_20261125T163411Z/report/split_v7_assignment.jsonl`（每行 window_key/wave/arm/split）+ `pool_split_meta.json`。
- **实际窗数**：pool **107**（去重 107/0）；**calib = 62 / holdout = 45**（与冻结预期一致）。
- **各层窗数（calib+holdout）**：w11 S0 2/S2 5/S3 2；w12 S2 5；w13 S0 2/S2 8/S3 4；w14 S0 17/S2 17/S3 10；w18 S0 4/S2 7/S3 24。
- **归属清单路径**：`test_reports/f38/f38b_w21_split_20261125T163411Z/report/split_v7_assignment.jsonl`。
- **冻结纪律**：本划分键（`sha256("arm|session|window")[-1] < 128`，层 `(wave,arm)`）在拟合前冻结、由 fixture_v6_6 拟合前应用；未因结果调整。
- **诚实发现（同源同分布的边界）**：分层重划分按规则落地（calib 62/holdout 45），但 **calib vs holdout 的「空窗率」仍不同**（calib 空窗率 **0.565** vs holdout **0.378**；n_writes KS D=**0.187**）——因空窗集中在特定 (wave,arm) 层且层小，`(wave,arm)` 层内 50/50 哈希不足以完全平衡空窗率。**「同源同分布」只部分达成（去除了 W15-only vs W18 的语料硬错配，但空窗/大窗仍残留层内不均）**，须如实记录；不影响本划分作为「先冻后拟合」的确定性事实，但影响 v6.6 的泛化 fidelity 判读（见 v6.6 §4）。
