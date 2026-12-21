# f38-b · FIXTURE_V6.6 预注册（W21-B · 分层重划分后的参数化 canvas 重估 · 先冻后跑）

> **角色**：W21-B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.6 新版本预注册**——supersede v6.5；按 **SPLIT_V7 分层重划分**（同源同分布）的**新 calibration** 重估 canvas 结构参数；仍**只参数化、不 bootstrap、不 fit coverage**；S2/S3 机制沿用 v6.4；coverage 涌现。先冻结后跑；holdout 不入参数估计。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略 / 九成 / causal。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W21-B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（SPLIT_V7 + W11–W19 pooled + v6.5 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新增 fixture_v6_6 | 卡4：不产产品红绿 | 叶 §二：参数化采样、coverage 涌现 | `bench/f38b/fixture_v6_6.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `SPLIT_V7_AND_V6.6_W21_REPORT.md` |

---

## §1 背景：supersede v6.5 + 参数差异

- **被取代件**：v6.5 预注册（旧 body SHA `224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede`）。历史引用保留。
- **与 v6.5 差异**：
  - **划分**：v6.5 用 W15 hash（calib=W15-only 41，标 `DEFECT(confounded_split)`）；v6.6 用 **SPLIT_V7 分层重划分**（按 (wave,arm) 层内确定性哈希 50/50；calib=62 / holdout=45；calib 含 W18 窗 ⇒ 与 holdout 同源）。
  - **canvas 参数重估**：v6.6 从 **新 calib（62 窗，含 W18）** 重估 turn 数 / 每窗 tools(=n_writes) / 空窗率 / n_writes incl0 / per_write；不再用 W15-only 参数（会含更大 n_writes、不同空窗率）。
  - **双向 fidelity 必报**：fit fidelity（gen vs 新 calib）+ **泛化 fidelity**（gen vs 新 holdout）。
  - S2/S3 机制沿用 v6.4（dense/sparse）**不变**；coverage 涌现、不 fit。
- **预期定性（不写数值目标）**：新 calib 含 W18 的大窗（tools 9–17）⇒ 参数化 canvas 的每窗步数上移、n_writes 分布含大值 ⇒ emergent S2/S3 coverage 应向 real（S2 0.8929、S3 0.6897）方向移动（相对 W20 用 W15-only calib 的 0.551/0.513）；coverage 涌现非拟合；③ 门 CB-1 δ_abs=0.10。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.6-BEGIN -->
FIXTURE_V6.6（W21-B）分层重划分后的参数化 canvas 重估 预注册（supersede v6.5 224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede；冻结 body）

[Q1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）。
[Q2] 数据源（只读）：全部 pooled 真窗（W11–W19 各批次；总 107），按 SPLIT_V7 分层重划分（calib 62 / holdout 45）。holdout 不入参数估计。
[Q3] canvas 参数（**仅从 SPLIT_V7 新 calibration 估计，生成器采样；不 bootstrap 真实窗**）：会话 turn 数分布（calib 窗按 (arm,session) 计数）；每窗 n_writes 分布（含 0）；每窗 tools=n_writes；空窗率=calib 经验；窗序=会话内顺序、空窗逐窗独立 Bernoulli；per_write 取 calib 中位（网格用）。
[Q4] 机制参数沿用 v6.4（不改）：S2 dense（每步 k=1）；S3 sparse（real S3 checkpoints 密度 + 窗内均匀 step + 逐窗独立节奏）。
[Q5] emergent coverage：新参数化 canvas + 机制打点 + fault（各窗随机 step，crash）按 §4.1 计 A/B/C；coverage 涌现，**严禁 fit 目标**。
[Q6] 双向 fidelity（必报）：fit fidelity = gen canvas 参数 vs 新 calib（空窗率 |Δ|、n_writes 分布）；泛化 fidelity = gen vs 新 holdout（同指标）。canvas 三方对比（calib / holdout / gen）。
[Q7] 沿用项：④ fail-closed 6/6（v6.2/v6.3）；① 零噪声 ① 门（calib-exact vs holdout）；本波不改。
[Q8] 预期定性（不写数值）：见 §1。③ 门判 |Δ_coverage(real)|≤0.10（S2、S3）。
[Q9] 若不符合则说什么是：F-a calib 不足 ⇒ UNDECIDABLE；F-b 若参数化失真（gen 显著偏离 calib）⇒ 如实报；F-c 若 ③ 仍 |Δ|>0.10 ⇒ 如实报 FAIL，不得 fit coverage/回填。
[Q10] 不可变项：不改 J_FROZEN(4d78a70f…de571)/阈值/产品默认；不改 fixture*.py(v1-v6.5)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入参数估计；参数化非 bootstrap、coverage 涌现；四值不压扁；合成只筛不证；先冻结后跑，跑后不改本 body（改=新开 v6.7）。
[Q11] 解释边界：本任务按分层新划分重估 canvas 参数，机制沿用 v6.4，coverage 涌现；不以「v6.6 也能 S0<oracle」证明区分力；网格四值仅器械核验；③ 带值 CB-1 δ_abs=0.10 不改。
<!-- FIXTURE-V6.6-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.6-BEGIN -->` 与 `<!-- FIXTURE-V6.6-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.6_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.6-BEGIN -->')[1].split('<!-- FIXTURE-V6.6-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）

- **证据**：`test_reports/f38/f38b_w21_split_20261125T163411Z/**`（`report/` summary + canvas_three_way + split_v7_assignment.jsonl；`adapter/` PASS）。适配器 `PASS`（网格可判读）、rc=0、wall≈1.1s、orphans=0、mdlt_gate=off。
- **冻结 body SHA256（实跑复算一致）**：`3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`（SPLIT_V7 SHA `984797ff…30664a`）。
- **划分**：pool 107 → calib **62** / holdout **45**（SPLIT_V7）。
- **canvas 参数（新 calib 估计）**：turn 数 `{1:7,2:11,3:7,4:3}`；n_writes incl0 `{0:35,1:8,2:7,3:2,4:2,6:6,12:1,18:1}`（nonempty 同）；**空窗率 0.565**；per_write 中位 4367.5（含 W18 大窗 12/18）。
- **canvas 三方对比**：

  | 项 | calib | holdout | gen |
  |---|---|---|---|
  | 空窗率 | 0.565 | **0.378** | 0.561 |
  | n_writes incl0 | {0:35,1:8,2:7,3:2,4:2,6:6,12:1,18:1} | {0:17,1:10,2:6,3:1,4:2,5:1,6:7,12:1} | {0:78,1:17,2:21,3:7,4:1,6:13,12:1,18:1} |

- **双向 fidelity（必报）**：
  - **fit fidelity（gen vs 新 calib）**：空窗 |Δ|=**0.0034**（≤0.10）；n_writes TVD=**0.056** ⇒ **PASS**。
  - **泛化 fidelity（gen vs 新 holdout）**：空窗 |Δ|=**0.183**（>0.10）⇒ **FAIL**——因 calib/holdout 空窗率本身不齐（0.565 vs 0.378，见 SPLIT_V7 §4 诚实发现）。
- **emergent coverage（机制涌现，非拟合）**（机制沿用 v6.4）：

  | 臂 | d0 | d1 | d2/d5/d10 | real d1 | \|Δ\| d1 |
  |---|---|---|---|---|---|
  | S2 | 0.541 | **0.656** | 0.705 | 0.8929 | **0.2372** |
  | S3 | 0.492 | **0.607** | 0.656 | 0.6897 | **0.0831** |

  **S3 ③ 门 PASS（Δ0.083≤0.10）**（相对 W20 0.513、v6.4 0.843 显著收敛）；**S2 ③ 门 FAIL（Δ0.237）**。
- **判定（实测）**：`matches_prereg = **False**`（诚实，未调参/fit）。
  - P1 参数化/机制沿用：成立；P2 fit fidelity：PASS；**泛化 fidelity：FAIL（空窗率残留不均）**；P4 网格：成立。
  - **P3 ③ 门 CB-1**：S3 PASS、**S2 FAIL** ⇒ 门 FALSE。
- **残差 / 下一跳**：① 空窗率层内不均（(wave,arm) 分层不足，需 (wave,arm,empty-class) 或更多窗）；② S2 emergent 仍低于 real（calib 空窗 0.565 + 小窗居多），需 canvas 步数/空窗更贴 real；③ ① 分布门本波用 n_writes 结构代理（nw KS 0.187 FAIL，反映 calib/holdout n_writes 不均）。**未 fit coverage、未回填带值、未改阈值。**
