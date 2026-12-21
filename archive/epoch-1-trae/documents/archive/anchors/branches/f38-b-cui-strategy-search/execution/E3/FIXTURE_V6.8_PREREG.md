# f38-b · FIXTURE_V6.8 预注册（W26-B · S3 机制对齐 calib 观测 real S3 · 先冻后跑）

> **角色**：W26-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.8 新版本预注册**——supersede v6.7（`61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`）。**只对齐 S3 机制**到 calib 观测的 real S3（每窗 cp/window 分布、落点规则、propensity 采样方式）；**不 fit 覆盖率、不以覆盖率为目标、不碰 holdout 做拟合**；coverage 涌现。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（S3_MECH_DIAG_W26 + v6.7），无涉争/停手 | 叶 ref：判闭合/接口 | S3_MECH_DIAG_W26.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新建 fixture_v6_8 | 卡4：不产产品红绿 | 叶 §二：机制对齐、coverage 涌现 | `bench/f38b/fixture_v6_8.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.7 + 机制差异（诊断依据）

- **被取代件**：v6.7 预注册（冻结 body SHA `61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`），历史引用保留。
- **诊断依据（S3_MECH_DIAG_W26）**：在 SPLIT_V8 calib（7 个可匹配 real S3 窗）上：
  - real S3 cp/window = `{1:1,2:1,3:3,4:2}`，落点=**连续写步块**（7/7 连续），propensity=`0.333`（中间）+`1.0`（终端）；
  - fake v6.7 S3 = cp `REAL_S3_CP_DIST {1:3,2:6,3:3,4:3,5:1}`，落点=`rng.sample` **均匀离散散布**，**无 propensity**；
  - **根因 = 落点不同（连续块 vs 散布）+ 缺 propensity 分层**；cp 分布次之。
- **与 v6.7 差异**：只改 **S3 机制**（cp 分布、落点、propensity）；canvas 结构参数、S2 机制（dense）、fault（uniform step）、fidelity、CB-1 判据**均不变**。
- **预期定性（不写数值目标）**：S3 落点对齐为连续块后，emergent S3 coverage 应由当前（散布）向 real 方向移动；**是否达 CB-1 δ_abs=0.10 不预设**——不达则如实 FAIL。

---

## §2 冻结 body（SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行）

<!-- FIXTURE-V6.8-BEGIN -->
FIXTURE_V6.8（W26-B）S3 机制对齐 calib 观测 real S3 预注册（supersede v6.7 61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62；冻结 body）
[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议 = W14+W18（PROTOCOL_ATTRIBUTION），79 窗；SPLIT_V8 分层（arm,empty-class），calib 41 / holdout 38。holdout 不入机制参数估计、不入拟合。
[S3] canvas 参数：仅从 SPLIT_V8 calib 估计（与 v6.7 一致，不 bootstrap）；生成器采样。
[S4] S3 机制对齐（本波唯一改动，源自 calib 观测 real S3）：
  (a) 每窗 checkpoints_per_window 分布 = CALIB_S3_CP_DIST {1:1,2:1,3:3,4:2}（calib real S3，n=7），截断到窗长。
  (b) 落点规则 = 窗内连续写步块 [start, start+c)（start 在可行范围按机制采样）；取代 v6.7 的 rng.sample 均匀散布。
  (c) propensity = 0.333（非终端步）/ 1.0（会话终端步），对齐 real 分层采样；propensity 仅对齐记录形态，coverage 按点数计、不被 propensity 加权。
[S5] S2 机制沿用 v6.4 dense（每步），不改。
[S6] emergent coverage：新 canvas + 对齐后 S3 打点 + fault（各非空窗随机 step，crash）按 §4.1 求 d 曲线；coverage 涌现，严禁 fit。
[S7] 双向 fidelity（必报）：fit（gen vs calib）+ 泛化（gen vs holdout），|Δempty|≤0.10。
[S8] 预期定性（不写数值目标）：S3 落点由散布改连续块后，emergent S3 应向 real 方向移动；是否达 CB-1 不预设。
[S9] 证伪：F-a calib 不足 → UNDECIDABLE；F-b 机制对齐失败 → 如实报；F-c 对齐后 |Δcov|>0.10 → 如实判 FAIL，不再迭代调参。
[S10] 不可变：不改 J_FROZEN/阈值/产品默认；不改 fixture*.py(v1-v6.7)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入机制估计/拟合；不以覆盖率为目标；四值不压扁；合成只筛不证；先冻结后跑，跑后不改 body（改=新开 v6.9）。
[S11] 解释边界：本任务只对齐 S3 机制，不保证达 CB-1；不以本结果证明 G3/策略/九成/causal；网格四值仅器械核验。
<!-- FIXTURE-V6.8-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.8-BEGIN -->` 与 `<!-- FIXTURE-V6.8-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.8_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.8-BEGIN -->')[1].split('<!-- FIXTURE-V6.8-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）
- **证据**：`test_reports/f38/f38b_w26_calib_20261125T174444Z/**`（`report/` summary + protocol_three_way + split_v8_assignment；`adapter/` PASS rc=0 wall≈0.54s）。
- **冻结 body SHA256（实跑复算一致）**：`4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`。
- **对齐机制（前→后）**：cp `{1:3,2:6,3:3,4:3,5:1}`→`{1:1,2:1,3:3,4:2}`；落点 `rng.sample` 散布→连续块；propensity 无→`0.333/1.0`。
- **emergent coverage**：S3 d1 **0.536**（real 0.6897，|Δ|0.154；v6.7 为 0.518）；S2 d1 0.571（Δ0.321，未在范围）。
- **判定**：`gate_CB1_pass=False`、`matches_prereg=False`（诚实，coverage 涌现、未 fit；对齐后仍不达 ⇒ **如实 FAIL、停止迭代**）。fit fidelity PASS（0.0083）/ 泛化 PASS（0.0166）。
