# f38-b · FIXTURE_V6.4 预注册（W19-B · 机制级校准 fake S2/S3 · 先冻后跑）

> **角色**：W19-B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.4 新版本预注册**——supersede v6.3；**只校准机制参数**（每窗打点数 density / step 位置分布 / k 采样节奏），**严禁直接校准 coverage 结果**（coverage 必须是机制校准后的**涌现结果**）。先冻结，后生成/跑；holdout 不参与拟合；不改真实侧参数。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略 / 九成 / causal。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W19-B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W18 real S2/S3 + W15 pooled + v6.3 历史 + §4.4.2/CB-1），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新增 fixture_v6_4 | 卡4：不产产品红绿 | 叶 §二：只改机制参数，coverage 涌现 | `bench/f38b/fixture_v6_4.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `FIXTURE_V6.4_W19_REPORT.md` |

---

## §1 背景：supersede v6.3 + ③ 唯一卡点

- **被取代件**：v6.3 预注册（旧 body SHA `6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd`）。历史引用保留。
- **③ 卡点（W18 G3）**：fake S3 coverage 0.8889 ≫ real 0.6897（fake S2 0.9167 vs real 0.8929）；根因 = fake 的 **S3/S2 机制参数（每窗打点密度 / step 位置分布 / k 采样节奏）未校准到 real sparse**。
- **B 修复**：**只校准机制参数**到 real S2/S3 的 checkpoints_per_window（density/step/k），coverage 为机制校准后的**涌现结果**（`GROUP_CONTRACT §4.4.2` CB-1，`δ_abs=0.10`）。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.4-BEGIN -->
FIXTURE_V6.4（W19-B）机制级校准 fake S2/S3 预注册（supersede v6.3 6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd；冻结 body）

[M1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量沿用 §4.1（同会话 + counted∧verified + 严格早于 + d_w≤d）。③ 门 = GROUP_CONTRACT §4.4.2 CB-1（δ_abs=0.10）。
[M2] 数据源（只读）：W15 pooled（calib/holdout 画布，test_reports/f38/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl）；W18 real S2/S3（test_reports/f38/f38b_w18_arms_*/ 与 G3_READING_W18：real S2=0.8929, S3=0.6897）。holdout 不参与拟合。
[M3] 机制参数（**只校准此四类，不碰 coverage**）：
   (a) S2 每窗打点数(density)：dense——每个 write step 打点（k=1，checkpoints/window = n_writes），对齐 real S2 dense。
   (b) S3 每窗打点数(density)：sparse——逐窗打点数 c 取自 **real S3 non-empty checkpoints_per_window 经验分布**（W15 pooled S3 non-empty ∪ W18 s3：{1:3,2:6,3:3,4:3,5:1}）。
   (c) step 位置分布：S3 在其窗内从 n_writes 个 write step 中**均匀无放回**采样 c 个位置（step 位置分布=均匀）。
   (d) k 采样节奏：S3 逐窗独立采样 c（种子化），非全局目标密度；S2 确定性每步。
   机制参数仅由 calibration 画布 + real S2/S3 checkpoints/window 标定；**coverage 不在校准目标内**。
[M4] 画布：calib 窗 bootstrap 生成多窗会话（WPS=3，非空窗入 trace），n_writes 来自 calib；fault=各「≥2 写步」窗的第 2 步（crash）。
[M5] 涌现 coverage：在上述画布 + 机制打点记录上，按 §4.1 逐 fault 计算 A/B/C（pre 存在 d-usable 打点；crash 后 post 仍存在），coverage@loss(d)=mean(C)。coverage 为打点机制 + fault 结构的下游**涌现结果**，**不 fit 目标**。
[M6] 校准后对比：fake 的 checkpoints_per_window 分布应≈real S2/S3（给 real vs fake 对比表）；报告 emergent coverage（S2/S3）并与 real 对比，③ 门判 |Δ|≤0.10（CB-1 δ_abs）。
[M7] ④/①/S0：沿用 v6.3（fail-closed 6/6、零噪声 ① 门 PASS、S0 校准）。本波不改。
[M8] 预期定性（**不写数值目标**）：机制校准后，(i) fake S3 每窗打点数变稀疏（不再等同 S2 密度）；(ii) fake S2/S3 checkpoints_per_window 分布与 real 对齐；(iii) emergent S3 coverage 应向 real sparse 方向移动（低于 v6.3 的 dense 0.8889）；(iv) ③ 门 CB-1 |Δ|≤0.10（S2、S3）。coverage 为涌现，非拟合。
[M9] 若不符合则说明什么（证伪口径）：
   F-a calib 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-b 若 S2/S3 的 |emergent coverage − real| > 0.10 ⇒ ③ 门 FAIL，如实报，**不得回填/改带值或 fit coverage**
   F-c 若 checkpoints_per_window 未对齐说明机制校准未达标，如实报
[M10] 不可变项：不改 J_FROZEN(4d78a70f…de571)/阈值/产品默认；不改 fixture*.py(v1-v6.3)/smoke_outcome/arms/inject/oracle_arms/consistency；不改真实侧参数；holdout 不参与拟合；只动机制参数、coverage 涌现；四值不压扁；合成只筛不证；先冻结后跑，跑后不改本 body（改=新开 v6.5）。
[M11] 解释边界：本任务只把 fake S2/S3 机制参数校准到 real，使 coverage 涌现趋近；不以「v6.4 也能 S0<oracle」证明区分力；网格四值仅器械核验；③ 门带值 CB-1 δ_abs=0.10 不改。
<!-- FIXTURE-V6.4-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.4-BEGIN -->` 与 `<!-- FIXTURE-V6.4-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.4_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.4-BEGIN -->')[1].split('<!-- FIXTURE-V6.4-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写；不进入冻结 body）

**执行计划（冻结后）**：生成器 `bench/f38b/fixture_v6_4.py`（`PREREG_SHA256` 自校）；经唯一入口适配器跑；证据 `test_reports/f38/f38b_w19_calib_<真实UTC>/**`；报告 `execution/E3/FIXTURE_V6.4_W19_REPORT.md`。

**结果**：_(运行后回填；不进入冻结 body，故 §3 body SHA 不受影响)_

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w19_calib_20261125T162020Z/**`（`adapter/` P0–P3；`report/` mechanism_calibration + summary）。适配器 `overall_status=PASS`（网格可判读）、`rc=0`、`wall≈0.59s`、`orphans=0`、`mdlt_gate=off`；RSS child≈15.1MB。
- **冻结 body SHA256（实跑复算一致）**：`78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`（生成器 `PREREG_SHA256` 一致；测试再钉）。
- **机制参数（只校准机制，不碰 coverage）**：S2 dense（每 write step 打点，k=1）；S3 sparse（逐窗打点数 c ~ real S3 non-empty dist `{1:3,2:6,3:3,4:3,5:1}`；step 位置=窗内均匀无放回；逐窗独立采样）。
- **checkpoints_per_window 对比**：

  | 臂 | real | fake v6.4 |
  |---|---|---|
  | S2 | {1:2,2:5,4:1,6:11,12:1}（dense=n_writes） | dense（n_writes，51 非空窗） |
  | S3 | {1:3,2:6,3:3,4:3,5:1} | {1:21,2:18,3:3,4:6,5:3}（51 窗采样，受窗步数上限截断） |

- **emergent coverage（机制涌现，非拟合）**：

  | 臂 | d0 | d1 | d2 | d5 | d10 | real(d1) | \|Δ\| d1 |
  |---|---|---|---|---|---|---|---|
  | S2 | 0.588 | **0.8627** | 0.8627 | 0.8627 | 0.8627 | 0.8929 | **0.0301** |
  | S3 | 0.529 | **0.8431** | 0.8431 | 0.8431 | 0.8431 | 0.6897 | **0.1534** |

  coverage 由机制打点 + fault 结构 + canvas 结构**涌现**，**未 fit 目标**（emergent≠real，且未回填）。
- **判定（实测）**：`matches_prereg = **False**`（诚实，未调参/未 fit）。
  - **P1** 机制 S2 dense / S3 sparse：成立。
  - **P2** checkpoints_per_window 对比：S3 密度已校正到 real sparse（不再等同 S2 dense）。
  - **P3** ③ 门 CB-1（δ_abs=0.10）：**S2 PASS（Δ0.0301）**、**S3 FAIL（Δ0.1534）** ⇒ 门 FALSE。
  - **P4** 网格可判读：成立（120 格 PASS）；**P5** ④ 6/6（沿用 v6.3）。
- **诚实解读（不 fit）**：S3 emergent 0.8431 仍 ≫ real 0.6897，**驱动不是 coverage 拟合**，而是**canvas 结构差异**：本波 canvas 用 calib bootstrap（WPS=3、全非空、n_writes≈6），而 real W18 canvas 工具/窗中位 9–17、含空窗、会话更短 ⇒ real 相邻前窗可用点更少、S3 sparse 覆盖更低。S2 因 dense 对结构不敏感（Δ0.030 通过）。
- **残差 / 下一跳建议**：v6.5 应以 **W18 real 逐窗结构（tools 9–17 / 空窗 / 会话长度）**作 canvas（只读复用），再按本波同机制参数涌现 —— 仍不得 fit coverage。本叶**未**为过门回填带值或改阈值。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W18 real S2/S3 + W15 pooled + v6.3 历史 + §4.4.2/CB-1 → N2 冻结本文件（SHA `78a024…a9594`）→ N3 实现 fixture_v6_4 → N4 经适配器实跑（`20261125T162020Z`）并回填 §4。
- **(2) 交接状态**：冻结 body=已冻结（复算一致）；生成器=已实现（测试钉死）；v6.4 实跑=已完成（合成筛查 PASS=网格可判读；**`matches_prereg=False`**：S2 ③ 门 PASS〔Δ0.0301〕、**S3 ③ 门 FAIL〔Δ0.1534〕**，emergent 非拟合）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：机制 S2 dense / S3 sparse 校准到 real checkpoints_per_window；emergent coverage S2 d1=0.8627（real 0.8929）、S3 d1=0.8431（real 0.6897）；canvas 结构差异导致 S3 仍 FAIL，如实报、未 fit。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
