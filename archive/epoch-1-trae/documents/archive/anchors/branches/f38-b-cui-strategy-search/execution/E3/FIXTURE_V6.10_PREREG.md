# f38-b · FIXTURE_V6.10 预注册（W29-B · 只新增 S2@k=3 稀疏臂；其余不动）

> **角色**：W29-B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.10 新版本预注册**——supersede v6.9（`a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`）。**本次只新增 S2@k=3 稀疏臂**（每 3 写步一个 checkpoint，确定性）；**S2 dense / S3 / 故障密度 / 其它机制全部不动**；coverage 涌现，不 fit holdout。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（arms.py:155 arm_s2 + v6.9），无涉争/停手 | 叶 ref：判闭合/接口 | arms.py 机制 + 本文件 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新建 fixture_v6_10 | 卡4：不产产品红绿 | 叶 §二：只加臂、coverage 涌现 | `bench/f38b/fixture_v6_10.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.9 + 唯一改动（新增 S2@k3）

- **被取代件**：v6.9 预注册（冻结 body SHA `a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`），历史引用保留。
- **背景**：W28 判 **S2k3 fake 未产出**（v6.9 只有 S2 dense 与 S3，无稀疏 k 臂）⇒ 需新增 S2@k=3 机制。
- **与 v6.9 差异（唯一）**：**新增 S2@k=3 臂**——每 3 写步一个 checkpoint（**确定性**；对齐 `arms.py:155 arm_s2` 的 `since_events>=k→emit→reset` 语义，**逐窗计数**、窗内本地序号 3/6/9/… 打点；窗长<3 不打点）。在**同一 canvas、同一每写步 fault**上评估。
- **不动**：S2 dense（每步）、S3（v6.8 连续块+cp+propensity）、故障密度（v6.9 每写步）、canvas 参数、fidelity、CB-1/CB-2、①②④门、估计器公式。
- **预期定性（不写数值目标）**：S2@k3 为稀疏确定性臂（约每 3 步 1 点），emergent coverage 应介于 dense S2 与 S3 之间、向 real S2k3（参考 .7241）方向；**不预设是否贴合**，不拟合、不以覆盖率为目标。

---

## §2 冻结 body（SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行）

<!-- FIXTURE-V6.10-BEGIN -->
FIXTURE_V6.10（W29-B）只新增 S2@k=3 稀疏臂 预注册（supersede v6.9 a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b；冻结 body）
[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议 = W14+W18（PROTOCOL_ATTRIBUTION），79 窗；SPLIT_V8 分层（arm,empty-class），calib 41 / holdout 38。holdout 不入拟合。
[S3] canvas 参数：从 SPLIT_V8 calib 估计（与 v6.7–v6.9 一致，不 bootstrap）。
[S4] 故障密度 = v6.9（每写步一个 disaster，全步全相位），不改。
[S5] 臂：
  - S2 dense（每步）——不改。
  - S3（v6.8：cp {1:1,2:1,3:3,4:2} + 连续块 + propensity .333/1.0）——不改。
  - **S2@k=3（本波新增，唯一改动）**：确定性稀疏——逐窗本地序数每 3 个 tool event 打 1 点（对齐 arm_s2 k=3 的 since_events>=k→emit→reset；窗长<3 该窗无点）。
[S6] emergent coverage：canvas + 各臂机制 + 每写步 fault 按 §4.1 求 d 曲线；S2k3 亦涌现，严禁 fit。
[S7] 双向 fidelity（必报）：fit（gen vs calib）+ 泛化（gen vs holdout），|Δempty|≤0.10。
[S8] 预期定性（不写数值目标）：S2k3 稀疏约 1/3 密度，emergent coverage 介于 dense S2 与 S3 之间、向 real S2k3 参考方向；不预设贴合。
[S9] 证伪：F-a calib 不足 → UNDECIDABLE；F-b 新增臂失败 → 如实报；F-c S2k3 |Δcov| 大 → 如实报（本波不以 CB-1 判 S2k3，仅报涌现值；不调参）。
[S10] 不可变：不改 J_FROZEN/阈值/CB-1/CB-2/估计器公式/既有臂参数/故障密度；不改 fixture*.py(v1-v6.9)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入拟合；不以覆盖率为目标；四值不压扁；合成只筛不证；先冻结后跑，跑后不改 body（改=新开 v6.11）。
[S11] 解释边界：本任务只新增 S2@k3 臂，不保证贴合 real；不以本结果证明 G3/策略/九成/causal；网格四值仅器械核验。
<!-- FIXTURE-V6.10-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.10-BEGIN -->` 与 `<!-- FIXTURE-V6.10-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.10_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.10-BEGIN -->')[1].split('<!-- FIXTURE-V6.10-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）
- **证据**：`test_reports/f38/f38b_w29_calib_20261125T182721Z/**`（`report/` summary + arms_emergent；`adapter/` PASS rc=0 wall≈0.60s）。
- **冻结 body SHA256（实跑复算一致）**：`4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`。
- **新增 S2@k=3 涌现 coverage**：d1=**0.362**（d0 0.270 / d2 0.448）；vs real S2k3 参考 .7241，**|Δ|0.362**（如实报、未调参）。机制：逐窗每 3 步打点，短窗(<3)打 0 点；n=40，cp/window `{1:20,2:7,6:1}`。
- **回归（未变项）**：S2 dense d1=0.7607、S3 d1=0.6871、fake_faults=163 —— 与 v6.9 **逐位一致**。
- **判定**：`gate_CB1_pass=False`（S2/S3 未变，Δ0.132/0.0026）、`matches_prereg=False`（诚实）。fit PASS（0.0083）/ 泛化 PASS（0.0166）。本波只加臂、不拟合。
