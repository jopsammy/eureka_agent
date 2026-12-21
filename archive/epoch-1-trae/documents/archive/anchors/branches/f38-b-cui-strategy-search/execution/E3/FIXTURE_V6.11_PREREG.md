# f38-b · FIXTURE_V6.11 预注册（W30-A · 只修 fake 画布窗长承载 → calib S2 臂；其余不动）

> **角色**：W30-A 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.11 新版本预注册**——supersede v6.10（`4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`）。**本次只改 fake 画布每窗写步数采样分布**（全臂 pooled → calib **S2 臂**窗长）；**S2 dense / S3 机制 / 故障密度 / 估计器全部不动**；coverage 涌现，不 fit holdout。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（CANVAS_WINDOWLEN_DIAG_W30 + v6.10），无涉争/停手 | 叶 ref：判闭合/接口 | CANVAS_WINDOWLEN_DIAG_W30.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新建 fixture_v6_11 | 卡4：不产产品红绿 | 叶 §二：只改窗长、coverage 涌现 | `bench/f38b/fixture_v6_11.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.10 + 唯一改动（窗长承载）

- **被取代件**：v6.10 预注册（冻结 body SHA `4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`），历史引用保留。
- **诊断依据（CANVAS_WINDOWLEN_DIAG_W30）**：fake 画布窗长 ≈ 全臂 pooled（短：<3 步占 50%）→ 确定性 k=3 在短窗打 0 点 → S2k3 d1=0.362（W29-D FAIL |Δ|=.362）；real coverage 画布口径 = **S2 臂**窗（{2,4,6,12,18}，无 <2）。
- **唯一改动**：`n_writes_nonempty_dist` 由「全臂 pooled calib」→「**calib S2 臂窗长** `{2:1,4:1,6:3,18:1}`」（仅 calib，不触 holdout）；turn 结构 / empty_rate 不变。
- **不动**：S2 dense（每步）、S3（v6.8 连续块+cp+propensity）、故障密度（v6.9 每写步）、估计器公式、CB-1/CB-2、①②④门、S2k3 k=3 规则。
- **预期定性（不写数值目标）**：窗长对齐 real coverage 画布口径后，短窗 0 点消除，S2k3 emergent 向 real 方向移动；S3/S2 dense 机制不变（涌现值随画布结构调整）。coverage 涌现、不 fit。

---

## §2 冻结 body（SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行）

<!-- FIXTURE-V6.11-BEGIN -->
FIXTURE_V6.11（W30-A）只修 fake 画布窗长承载 → calib S2 臂 预注册（supersede v6.10 4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605；冻结 body）
[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议 = W14+W18，79 窗；SPLIT_V8 分层（arm,empty-class），calib 41 / holdout 38。holdout 不入拟合。
[S3] canvas 参数：从 SPLIT_V8 calib 估计（不 bootstrap）。**本波唯一改动**：每窗写步数非空采样分布 = calib **S2 臂**窗长 {2:1,4:1,6:3,18:1}（real coverage 画布口径）；turn 结构 / empty_rate 不变。
[S4] 故障密度 = v6.9（每写步一个 disaster，全步全相位），不改。
[S5] 臂：S2 dense（每步，不改）；S3（v6.8：cp {1:1,2:1,3:3,4:2} + 连续块 + propensity .333/1.0，不改）；S2@k=3（v6.10：确定性逐窗每 3 tool event，不改）。
[S6] emergent coverage：新 canvas 窗长 + 各臂机制 + 每写步 fault 按 §4.1 求 d 曲线；coverage 涌现，严禁 fit。
[S7] 双向 fidelity（必报）：fit（gen vs calib）+ 泛化（gen vs holdout），|Δempty|≤0.10。
[S8] 预期定性（不写数值目标）：窗长对齐后 S2k3 短窗 0 点消除，向 real 移动；S3/S2 dense 机制不变。
[S9] 证伪：F-a calib 不足 → UNDECIDABLE；F-b 对齐失败 → 如实报；F-c 仍偏差大 → 如实报，不 fit/不调参。
[S10] 不可变：不改 J_FROZEN/阈值/CB-1/CB-2/估计器公式/臂参数/故障密度；不改 fixture*.py(v1-v6.10)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入拟合；不以覆盖率为目标；四值不压扁；合成只筛不证；先冻结后跑，跑后不改 body（改=新开 v6.12）。
[S11] 解释边界：本任务只改画布窗长承载，不保证全部贴合；不以本结果证明 G3/策略/九成/causal；网格四值仅器械核验。
<!-- FIXTURE-V6.11-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.11-BEGIN -->` 与 `<!-- FIXTURE-V6.11-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.11_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.11-BEGIN -->')[1].split('<!-- FIXTURE-V6.11-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）
- **证据**：`test_reports/f38/f38b_w30_calib_20261126T041356Z/**`（`report/` summary + windowlen_and_arms；`adapter/` PASS rc=0 wall≈1.05s）。
- **冻结 body SHA256（实跑复算一致）**：`8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018`。
- **唯一改动**：画布每窗写步数采样分布 全臂 pooled（<3 步 50%）→ calib S2 臂 `{2:1,4:1,6:3,18:1}`；生成后 fake 非空窗 `{2:8,4:13,6:28,18:7}`（lt3=14.3%）。turn/empty/臂机制/故障密度/估计器均未变。
- **涌现 coverage**：S2 d1=0.8923（Δ0.0006）、S3 d1=0.6878（Δ0.0019）、S2k3 d1=0.6685（vs ref .7241，Δ0.0556）——三项均达 CB-1。
- **判定**：`gate_CB1_pass=True`（S2/S3 均 ≤0.10）、`matches_prereg=True`（fit PASS 0.0083 / 泛化 PASS 0.0166 / grid / fail_modes 6/6）。窗长=结构参数（calib S2 臂），coverage 涌现、非按覆盖率调参、未用 holdout 拟合。
