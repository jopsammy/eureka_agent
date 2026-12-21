# f38-b · FIXTURE_V6.12 预注册（W42-A · 只改 fake S2@k3 短窗 emit：max(1,ceil(n/3)) · 其余不动）

> **角色**：W42-A 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.12 新版本预注册**——supersede v6.11（`8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018`）。**本次只改 fake S2@k3 臂的每窗 emit 规则**（短窗也 emit ≥1 点）；**S3 / 故障密度 / 估计器 / 阈值 / CB-1/CB-2 全部不动**；coverage 涌现，不 fit。
> ⚠️ **注**：任务所引「supersede v6.11 `a3dbdb7f…`」的 SHA 实为 **v6.9**（`a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`）；当前最新 = **v6.11**（`8aabfb24…55018`）。本件按事实 supersede **v6.11**；`a3dbdb7f` 作为历史链保留引用。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W41 fake_s2k3_emit + real V9-holdout），无涉争/停手 | 叶 ref：判闭合/接口 | 本文件 §1 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新建 fixture_v6_12 | 卡4：不产产品红绿 | 叶 §二：只改短窗 emit、coverage 涌现 | `bench/f38b/fixture_v6_12.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.11 + 唯一改动（S2@k3 短窗 emit）

- **依据（W41 fake_s2k3_emit）**：同画布（real V9-holdout S2k3 窗，33 窗/34 灾点）上，real cov d1=**0.7059**，fake v6.11 S2@k3「every-3rd」在短窗（1–2 写步）**不 emit**（仅 2 窗≥3 步 → 2 点）→ fake cov **0.0588**，**|Δ|=0.6471 FAIL**。
- **real 短窗行为核实**（本叶实测，只读）：holdout 非空窗 n_writes ∈ {1:2, 2:12, 4:2}；real S2k3 每窗 checkpoint 落在**每一步**（n=1→[1]、n=2→[1,2]、n=4→[1,2,3,4]）——即 real 短窗确有 checkpoint（且每步），首步必有 cp。
- **唯一改动**：fake S2@k3 每窗 emit 规则 → **m = max(1, ceil(n_writes/3))**，落点=等分块的**中心**（local ordinal `round((j-0.5)*n/m)`，j=1..m，clamp[1,n]、去重）。保证每非空窗 **至少 1 点且首步有覆盖**（对齐 real 短窗行为），长窗≈每 3 步。
- **不动**：S2 dense、S3（v6.8）、故障密度（v6.9 每写步）、canvas 窗长（v6.11）、估计器公式、CB-1/CB-2/①②④门、阈值。
- **预期定性（不写数值目标）**：短窗 emit ≥1 后 fake S2k3 同画布覆盖显著上升、向 real 靠拢；|Δ| 应显著低于 0.6471；**是否 ≤0.10 由涌现结果决定，不预设、不调参**。

---

## §2 冻结 body（SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行）

<!-- FIXTURE-V6.12-BEGIN -->
FIXTURE_V6.12（W42-A）只改 fake S2@k3 短窗 emit=max(1,ceil(n/3)) 预注册（supersede v6.11 8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018；a3dbdb7f=v6.9 历史；冻结 body）
[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议 W14+W18；SPLIT_V8 calib 41 / holdout 38（生成 canvas 用）；同画布 |Δ| 用 real V9-holdout S2k3 窗（33 窗/34 灾点，W41 s2k3_rebuild_v9）。holdout 不入拟合。
[S3] canvas：生成 canvas 窗长 = v6.11（calib S2 臂）；同画布 eval = real V9-holdout 窗。
[S4] 故障密度 = v6.9（每写步），不改；估计器 coverage_for / 快照 consistency 不改（快照只读副本）。
[S5] 臂：S2 dense（不改）；S3（v6.8 不改）；**S2@k=3（本波唯一改动）**：每窗 m=max(1,ceil(n_writes/3)) 点，落点=等分块中心 `round((j-0.5)*n/m)`（clamp[1,n]、去重）——取代 v6.10/6.11「每 3 步、短窗 0 点」。
[S6] emergent coverage：各臂机制 + 每写步 fault 按 §4.1 求 d 曲线；S2@k3 同画布 |Δ| = |real_cov − fake_cov|（同画布/同密度/同 §4.1）；coverage 涌现，严禁 fit。
[S7] 双向 fidelity（生成 canvas，必报）：fit + 泛化，|Δempty|≤0.10。
[S8] 预期定性（不写数值目标）：短窗 emit≥1 后 S2k3 同画布 |Δ| 显著低于 0.6471、向 real .7059 靠拢；是否 ≤0.10 不预设。
[S9] 证伪：F-a calib 不足 → UNDECIDABLE；F-b emit 失败 → 如实报；F-c 同画布 |Δ| 仍大 → 如实报，不 fit/不调参。
[S10] 不可变：不改 J_FROZEN/阈值/CB-1/CB-2/CB-4/CB-7/①②④门/夹具参数/产品默认/估计器公式；不改 fixture*.py(v1-v6.11)/consistency.py 原件/smoke_outcome/arms/inject/oracle_arms；holdout 不入拟合；四值不压扁；合成只筛不证；先冻结后跑，跑后不改 body（改=新开 v6.13）。
[S11] 解释边界：本任务只改 S2@k3 短窗 emit，不保证全部贴合；不以本结果证明 G3/策略/九成/causal；网格四值仅器械核验。
<!-- FIXTURE-V6.12-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.12-BEGIN -->` 与 `<!-- FIXTURE-V6.12-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `96513427eb31022603abffe9188ed129697bec1a7989968ff67d89658c72310b`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.12_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.12-BEGIN -->')[1].split('<!-- FIXTURE-V6.12-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）
- **证据**：`test_reports/f38/f38b_w42_calib_20261126T161957Z/**`（`report/` + `adapter/` PASS rc=0 wall≈1.65s + `consistency_snapshot.py` 只读副本 + `fake_s2k3_emit_v612.py` + `s2k3_same_canvas_v612.json`）。
- **冻结 body SHA256（实跑复算一致）**：`96513427eb31022603abffe9188ed129697bec1a7989968ff67d89658c72310b`。
- **短窗 emit 规则**：`m=max(1,ceil(n/3))`，等分块中心 `round((j-0.5)*n/m)`；每非空窗 ≥1 点、首步覆盖。real 短窗实测每步有点（n=1→[1]、n=2→[1,2]、n=4→[1,2,3,4]）。
- **同画布 |Δ|（real V9-holdout，consistency 快照 _w16_cov d=1；33 窗/34 灾点）**：real=0.7059；fake v6.11=0.0588（2 点）→ **|Δ|=.6471 FAIL**；fake v6.12=0.7059（18 点）→ **|Δ|=.0000 PASS**。**前 .6471 → 后 .0000（≤0.10）**。
- **回归（未变）**：S3 d1=0.6878、S2 dense d1=0.8923（与 v6.11 逐位一致）；故障密度每写步；估计器/CB-1/CB-2/①②④门未改。fit PASS / 泛化 PASS。
- **判定**：同画布 S2k3 |Δ|≤0.10（PASS）；coverage 涌现、非同画布 S2k3（gen 0.826）仅参考；未按覆盖率调参、未用 holdout 拟合。
