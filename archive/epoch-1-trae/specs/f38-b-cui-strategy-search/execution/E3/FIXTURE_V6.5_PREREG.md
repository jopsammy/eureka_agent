# f38-b · FIXTURE_V6.5 预注册（W20-A · 参数化 canvas + 沿用 v6.4 机制 · 先冻后跑）

> **角色**：W20-A 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.5 新版本预注册**——supersede v6.4；**canvas 参数化（从 calibration 集估计结构参数后用生成器采样，禁止 bootstrap 真实逐窗记录）**；S2/S3 机制参数沿用 v6.4；coverage 仍为涌现（严禁 fit coverage）。先冻结后跑；holdout 不参与参数估计。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略 / 九成 / causal。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W20-A 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W19 calib 参数 + W15 pooled + v6.4 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新增 fixture_v6_5 | 卡4：不产产品红绿 | 叶 §二：参数化采样、coverage 涌现 | `bench/f38b/fixture_v6_5.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `FIXTURE_V6.5_W20_REPORT.md` |

---

## §1 背景：supersede v6.4 + 方法学红线

- **被取代件**：v6.4 预注册（旧 body SHA `78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`）。历史引用保留。
- **方法学红线（主线程明令）**：**禁止**用 real 逐窗记录作 canvas / bootstrap 真实窗（拿真实数据回代 ⇒ ③ 同义反复、假一致性）。**只允许参数化**：把 canvas 的**结构参数**从 **calibration 集**估计，再用生成器采样。**holdout 不得参与任何参数估计**。
- **与 v6.4 差异**：v6.4 canvas = 对 calib 真实窗做 bootstrap（WPS=3 固定、全非空、n_writes≈6）；v6.5 = **参数化采样**（会话 turn 数、每窗 n_writes/tools〔含 0〕、空窗率、窗序）——**不再 bootstrap 真实窗**。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.5-BEGIN -->
FIXTURE_V6.5（W20-A）参数化 canvas 预注册（supersede v6.4 78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594；冻结 body）

[N1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）。
[N2] 数据源（只读）：W15 pooled（calib/holdout）；W18 real S2/S3 覆盖参考（S2=0.8929,S3=0.6897）；v6.4 机制参数。holdout 不入参数估计。
[N3] canvas 参数（**从 calibration 集估计结构参数，再生成器采样；不用 real 逐窗原样、不 bootstrap 真实窗**）：
   (a) 会话长度分布（turn 数）：由 calib 窗按 (arm,session) 分组计数 fit。
   (b) 每窗 n_writes 分布（含 0）：calib 经验分布（离散）。
   (c) 每窗 tools 分布（离散）：= 每窗 write 步数（real tools==n_writes）；calib 经验。
   (d) 空窗率（拒绝写窗占比）：calib 经验（P(n_writes==0)）。
   (e) 窗级先后/依赖：会话内窗按序；空窗为逐窗独立 Bernoulli(空窗率)（无跨窗依赖假设）。
   生成：采样 N_SESS 会话 → 每会话 K~turn 分布 → 每窗 empty~Bernoulli(空窗率)→若非空空 n_writes~calib 非空 n_writes 分布；seq 全局单调。
[N4] 机制参数沿用 v6.4（不改）：S2 dense（每 write step 打点 k=1）；S3 sparse（逐窗 c~real S3 non-empty checkpoints 分布，窗内均匀无放回 step 位置，逐窗独立节奏）。
[N5] emergent coverage：在上述参数化 canvas + 机制打点 + fault（各窗随机 step 位置，crash）上按 §4.1 逐 fault 计 A/B/C，coverage@loss(d)=mean(C)。**coverage 为下游涌现，严禁拟合目标**（emergent≠real 即证据）。
[N6] 三方对比：canvas 参数 **calib vs real holdout vs gen**（turn 数 / tools / 空窗率 / n_writes〔含 0〕/ 依赖）→ gen 应与 calib 一致（拟合保真），与 holdout 差异即「是否泛化」证据。
[N7] 沿用项：④ fail-closed 6/6（v6.2/v6.3）；① 零噪声 ① 门（v6.3）；本波不改。
[N8] 预期定性（**不写数值目标**）：(i) gen canvas 参数≈calib；(ii) 因参数化引入空窗（calib 空窗率）与会话长度分布，emergent S3 sparse coverage 应向 real 更稀方向移动（相对 v6.4 全非空 canvas 的 0.8431）；(iii) coverage 涌现、非拟合；(iv) ① 分布门零噪声仍 PASS。
[N9] 若不符合则说明什么（证伪口径）：
   F-a calib 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-b 若 gen canvas 参数显著偏离 calib（拟合失真）⇒ 如实报
   F-c 若 ③ CB-1（S2、S3）仍 |Δ|>0.10 ⇒ 如实报 FAIL，**不得 fit coverage / 回填带值**
[N10] 不可变项：不改 J_FROZEN(4d78a70f…de571)/阈值/产品默认；不改 fixture*.py(v1-v6.4)/smoke_outcome/arms/inject/oracle_arms/consistency；不改真实侧参数；holdout 不入参数估计；只参数化 canvas、coverage 涌现；四值不压扁；合成只筛不证；先冻结后跑，跑后不改本 body（改=新开 v6.6）。
[N11] 解释边界：本任务只把 canvas 结构参数化（calib 估计 + 采样），机制沿用 v6.4，coverage 涌现；不以「v6.5 也能 S0<oracle」证明区分力；网格四值仅器械核验；③ 带值 CB-1 δ_abs=0.10 不改。
<!-- FIXTURE-V6.5-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.5-BEGIN -->` 与 `<!-- FIXTURE-V6.5-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.5_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.5-BEGIN -->')[1].split('<!-- FIXTURE-V6.5-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写；不进入冻结 body）

**执行计划（冻结后）**：生成器 `bench/f38b/fixture_v6_5.py`（`PREREG_SHA256` 自校）；经唯一入口适配器跑；证据 `test_reports/f38/f38b_w20_calib_<真实UTC>/**`；报告 `execution/E3/FIXTURE_V6.5_W20_REPORT.md`。

**结果**：_(运行后回填；不进入冻结 body，故 §3 body SHA 不受影响)_

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w20_calib_20261125T162800Z/**`（`adapter/` P0–P3；`report/` canvas_three_way + summary）。适配器 `overall_status=PASS`（网格可判读）、`rc=0`、`wall≈0.59s`、`orphans=0`、`mdlt_gate=off`。
- **冻结 body SHA256（实跑复算一致）**：`224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede`（生成器 `PREREG_SHA256` 一致；测试再钉）。
- **canvas 参数（仅 calib 估计，非 bootstrap 真实窗）**：turn_count `{1:5,2:6,3:5,4:1,5:1}`；n_writes incl0 `{0:21,1:6,2:5,4:1,6:8}`；nonempty `{1:6,2:5,4:1,6:8}`；empty_rate=0.5122；per_write_median=4039.25。
- **canvas 参数三方对比（calib vs holdout vs gen）**：

  | 项 | calib | holdout | gen(采样) |
  |---|---|---|---|
  | turn_count dist | {1:5,2:6,3:5,4:1,5:1} | {1:10,2:6,3:3} | {1:17,2:14,3:20,4:4,5:5} |
  | n_writes incl0 | {0:21,1:6,2:5,4:1,6:8} | {0:13,1:8,2:3,3:1,4:1,5:1,6:3,12:1} | {0:68,1:24,2:29,4:4,6:21} |
  | empty_rate | 0.512 | 0.419 | 0.466 |

  **fit fidelity：gen empty_rate 0.466 vs calib 0.512，|Δ|=0.046≤0.10 ⇒ 成立**（gen≈calib）。**泛化证据**：holdout 含 calib 缺的 3/5/12-写窗，gen（源自 calib）不含 ⇒ 与 holdout 有差异（即「是否泛化」的观察）。
- **机制参数**：沿用 v6.4（S2 dense 每步 / S3 sparse：real S3 checkpoints 密度 + 窗内均匀 step + 逐窗节奏）；未改。
- **emergent coverage（机制涌现，非拟合）**：

  | 臂 | d0 | d1 | d2 | d5 | d10 | real(d1) | \|Δ\| d1 |
  |---|---|---|---|---|---|---|---|
  | S2 | 0.436 | **0.551** | 0.654 | 0.667 | 0.667 | 0.8929 | **0.3416** |
  | S3 | 0.346 | **0.513** | 0.615 | 0.628 | 0.628 | 0.6897 | **0.1769** |

  coverage 由参数化 canvas（含空窗/短窗）+ 机制打点 + fault 结构**涌现**，**未 fit**（emergent≠real）。
- **① 分布门（零噪声，calib-exact vs holdout）**：cost KS D=0.0928、tools KS D=0.0928、3-bin TVD=0.0928，均 ≤0.10 ⇒ **PASS**。
- **判定（实测）**：`matches_prereg = **False**`（诚实，未调参/fit）。
  - P1 参数化 canvas（calib 估计 + 采样、非 bootstrap）：成立；P4 网格可判读：成立；P2 fit fidelity：成立（0.046）。
  - **P3 ③ 门 CB-1 FAIL**：S2 Δ0.3416、S3 Δ0.1769（均 >0.10）。
- **诚实解读（关键）**：参数化 canvas 后 S3 emergent 0.513、S2 0.551 **低于** real（0.893/0.690）——与 v6.4（bootstrap 全非空 WPS=3，S3 0.843 **高于** real）**两侧夹住 real**。根因是 **canvas 数据源差异**：本波 calib 来自 **W15 pooled**（每窗步数少，中位≈2、空窗率 0.512），而 ③ 的 real 参考来自 **W18（tools 9–17、空窗≈0.20–0.25）**——两套真实语料分布不同。**coverage 为涌现、未 fit**；S2/S3 都对参数化 canvas 的步数/空窗率高度敏感。
- **残差 / 下一跳建议**：参数量纲须与 ③ 的真实参考同源（v6.6 用与 W18 同族的 real 做 calibration，或 ③ real 参考改用 W15-holdout 口径），仍只参数化、不 bootstrap、不 fit coverage。本叶**未**为过门回填带值或改阈值。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W19 calib 参数 + W15 pooled + v6.4 历史 → N2 冻结本文件（SHA `224ecf…a8ede`）→ N3 实现 fixture_v6_5（参数化 canvas）→ N4 经适配器实跑（`20261125T162800Z`）并回填 §4。
- **(2) 交接状态**：冻结 body=已冻结（复算一致）；生成器=已实现（测试钉死）；v6.5 实跑=已完成（合成筛查 PASS=网格可判读；**`matches_prereg=False`**：参数化 canvas 成立、fit fidelity 0.046、① 分布门 PASS，但 **③ 门 S2 Δ0.342 / S3 Δ0.177 FAIL**〔calib W15 vs real W18 跨语料〕；emergent 非拟合）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：canvas 参数化（calib 估计 + 采样）成立、gen≈calib；emergent S2 d1=0.551 / S3 d1=0.513（real 0.893/0.690），跨语料差异致 ③ FAIL，如实报、未 fit。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
