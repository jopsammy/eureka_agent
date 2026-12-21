# f38-b · FIXTURE_V6.9 预注册（W27-B · 只对齐故障密度：窗级→写步级；S3 机制 v6.8 不动）

> **角色**：W27-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.9 新版本预注册**——supersede v6.8（`4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`）。**本次只改一个结构：fake 侧故障点的注入密度/相位**（窗级→写步级，与 real 估计器一致）；**S3 机制保持 v6.8、估计器公式/CB-1/CB-2/①②④门不动**；coverage 涌现，不 fit holdout。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（consistency.py + W14/W18 step_trace），无涉争/停手 | 叶 ref：判闭合/接口 | FAULT_DENSITY_RULE.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新建 fixture_v6_9 | 卡4：不产产品红绿 | 叶 §二：只改故障密度、coverage 涌现 | `bench/f38b/fixture_v6_9.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.8 + 唯一改动（依据 A）

- **被取代件**：v6.8 预注册（冻结 body SHA `4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`），历史引用保留。
- **依据 A（FAULT_DENSITY_RULE）**：real coverage 的 disaster = **每一个 `tool_event` 写步**（`consistency.py:2986/3462/5524`；实测当前协议 S2 canvas：11 窗/84 试/密度 7.64/窗、11/11 窗 tool_event 覆盖全步、相位全覆盖）；fake v6.8 为**每非空窗 1 点**（窗级密度）。
- **与 v6.8 差异（唯一）**：`faults_from_canvas` 由「每非空窗 1 点（`rng.randrange` 单相位）」→「**每写步 1 点**（全步、全相位）」。
- **不动**：S3 机制（v6.8：cp `{1:1,2:1,3:3,4:2}` + 连续块 + propensity `.333/1.0`）、S2 dense、canvas 参数、fidelity、CB-1/CB-2、①②④门、估计器公式 `coverage_for`/`_w16_ind`。
- **预期定性（不写数值目标）**：分母由窗级（~窗数）变步级（~总写步），与 real 同口径；coverage 应对每写步独立判定，向 real 方向移动；**是否达 CB-1 不预设**，不达则如实 FAIL、停止迭代。

---

## §2 冻结 body（SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行）

<!-- FIXTURE-V6.9-BEGIN -->
FIXTURE_V6.9（W27-B）只对齐故障密度：窗级→写步级 预注册（supersede v6.8 4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd；冻结 body）
[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议 = W14+W18（PROTOCOL_ATTRIBUTION），79 窗；SPLIT_V8 分层（arm,empty-class），calib 41 / holdout 38。holdout 不入拟合。
[S3] canvas 参数：从 SPLIT_V8 calib 估计（与 v6.7/v6.8 一致，不 bootstrap）。
[S4] S3 机制 = **v6.8 保持不变**：cp `CALIB_S3_CP_DIST {1:1,2:1,3:3,4:2}`；落点=连续写步块；propensity `.333`（中间）/`1.0`（终端）。S2 = dense（每步）。本波均不改。
[S5] 故障密度（本波唯一改动，源自 FAULT_DENSITY_RULE 的真实口径）：fake faults 由「每非空窗 1 点」改为「**每写步（窗内每一步）1 点**」——disaster = 非空窗全部 (sid,wi,seq)，与 consistency.py 的 disaster=tool_event 每步规则一致；相位=全步（无偏移采样）。
[S6] emergent coverage：canvas + S3(v6.8) + 每步 fault 按 §4.1 求 d 曲线；coverage 涌现，严禁 fit。
[S7] 双向 fidelity（必报）：fit（gen vs calib）+ 泛化（gen vs holdout），|Δempty|≤0.10。
[S8] 预期定性（不写数值目标）：步级分母与 real 同口径，coverage 向 real 方向移动；是否达 CB-1 不预设。
[S9] 证伪：F-a calib 不足 → UNDECIDABLE；F-b 对齐失败 → 如实报；F-c 仍 |Δcov|>0.10 → 如实判 FAIL、停止迭代（须人类再裁）。
[S10] 不可变：不改 J_FROZEN/阈值/CB-1/CB-2/估计器公式/臂参数；不改 fixture*.py(v1-v6.8)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入拟合；不以覆盖率为目标；四值不压扁；合成只筛不证；先冻结后跑，跑后不改 body（改=新开 v7.0）。
[S11] 解释边界：本任务只对齐故障密度，不保证达 CB-1；不以本结果证明 G3/策略/九成/causal；网格四值仅器械核验。
<!-- FIXTURE-V6.9-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.9-BEGIN -->` 与 `<!-- FIXTURE-V6.9-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.9_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.9-BEGIN -->')[1].split('<!-- FIXTURE-V6.9-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）
- **证据**：`test_reports/f38/f38b_w27_calib_20261125T175210Z/**`（`report/` summary + fault_density + protocol_three_way；`adapter/` PASS rc=0 wall≈0.60s）。
- **冻结 body SHA256（实跑复算一致）**：`a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`。
- **唯一改动**：fake 故障密度 窗级（56 点）→ 写步级（163 点；直方图 `{1:21,2:7,3:12,4:8,6:7,18:1}`）；S3 机制 v6.8 不变。
- **emergent coverage**：S3 d1 **0.687**（real 0.6897，**|Δ|0.0026 ⇒ 达 CB-1**；v6.8 为 0.536）；S2 d1 0.761（Δ0.132，未达）。
- **判定**：`gate_CB1_pass=False`（因 S2 Δ0.132）、`matches_prereg=False`（诚实，coverage 涌现、未 fit）。S3 已对齐；**合臂仍不达 ⇒ 如实 FAIL、停止迭代（须人类再裁）**。fit PASS（0.0083）/ 泛化 PASS（0.0166）。
