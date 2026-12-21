# f38-b · FIXTURE_V6.1 预注册（W16-B1 · 空窗建模重校准 · pure-logical §4.2 · 先冻结后跑）

> **角色**：W16-B1 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.1 新版本预注册**——supersede v6；先冻结「划分 + 空窗/tools 建模 + 拟合方法 + 预期 + 证伪」，算 body SHA256，**此后再拟合/生成/跑**；只 fit calibration，holdout 不参与拟合。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略 / 九成 / causal。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W16-B1 执行叶**（上级链显式指定为叶；G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W15 pooled + v6 历史 + §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 拟合/生成/跑 | 叶：只新增 fixture_v6_1 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合；空窗 tools=0 | `bench/f38b/fixture_v6_1.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `FIXTURE_V6.1_W16_REPORT.md` |

---

## §1 背景：supersede v6 及空窗建模缺陷

- **被取代件**：v6 预注册（旧 body SHA `715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d`）。**历史引用保留，不再有效。**
- **v6 缺陷（W15 G3 读数）**：①分布 FAIL 主因 = **tools KS D≈0.472**：v6 生成器对**每个窗（含空窗）都发了 1 个 close「tool 事件」** ⇒ fake 空窗 `tools=1`（真实空窗 `tools=0`，无 tool 事件）；fake `tools = n_writes + 1`（真实 `tools = n_writes`，1:1）。cost KS 已好（D=0.1356）。
- **B1 修复（无采集）**：生成器改为 **空窗 tools=0**、**tools==n_writes**、**空窗比例按真实经验分布建模**（calib/holdout 各自真实比）。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.1-BEGIN -->
FIXTURE_V6.1（W16-B1）空窗建模重校准预注册（pure-logical §4.2；supersede v6 715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d；冻结 body）

[W1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）：bytes_logical=单次写逻辑字节（非累计）；window_cost=Σ(counted∧verified 写的 bytes_logical)；disk_size 仅自检。
[W2] 数据源（只读）：复用 W15 已落盘 pooled 清单 test_reports/f38/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl（72 窗；每窗 arm/session/window/logical_cost/n_writes/tools/checkpoints/is_empty_window/source_run/case/per_write_logical）。**不重新采集。**
[W3] 关键真实事实（据此对齐后再冻）：真实 **tools == n_writes**（非空窗 tools=n_writes，空窗 n_writes=0 ⇒ tools=0）；空窗=拒绝写 turn（checkpoints=0，无 tool 事件）。
[W4] 划分：沿用 v6 确定性 hash 规则——对每窗键 h=sha256("FIXTURE-V6|arm|session|window") 取 int，bucket=h%100；bucket<60 → calibration，否则 holdout。预期 calib=41 / holdout=31。
[W5] 拟合仅用 calibration（含空窗）；holdout 不参与任何拟合/调参/选择。拟合=经验 bootstrap（按 calib 逐窗 (n_writes, logical_cost, per_write_logical) 有放回抽样，种子化）。不足判据：calib<5 或 logical_cost 与 n_writes 均零方差 ⇒ UNDECIDABLE(calibration_insufficient)。
[W6] 生成模型（种子化确定性）：
   - 一个合成窗 spec = {n_writes, per_write_logical, logical_cost, is_empty=(n_writes==0), tools=n_writes}（**tools 恒 = n_writes；空窗 tools=0**）。
   - 空窗比例 = calib 经验空窗比（bootstrap 自动复现；不另行强设 47%）。
   - 网格 trace：多窗会话，WPS=3 窗/会话（=pooled real 中位）；**为保持 trace 每窗 tool 事件==n_writes，构建 trace 时仅用非空窗**（空窗无 tool 事件、不贡献 checkpoint；其分布已在 spec 层计入 ① 对比），非空窗的最后一 write 步携带 close_reason（不额外发 close tool 事件）。
   - schema=rd-trace-1.0.0；source=replay-private；consent_ref=null；model=deepseek:deepseek-flash；seq 全局唯一单调。N_DIST=200 窗；N_GRID=24 窗；SEED=20261125（独立子流）。
[W7] ① 分布对比（gating 主项）：fake v6.1 gen（N_DIST=200，仅 calib bootstrap）vs real pooled **holdout（31 窗）**：
   - window_cost KS（D, p）
   - **tools/窗 KS（D, p）**〔核心修复项〕
   - 空窗比（gen / calib / holdout / pooled）
   - n_writes TVD（gen vs holdout）
   前后对比：**before = v6 口径**（每窗额外 close tool 事件 ⇒ tools_before = n_writes+1；空窗 tools=1）；**after = v6.1 口径**（tools = n_writes；空窗 tools=0）。二者用同一 gen spec 流，仅 tools 口径不同，隔离修复效果。
[W8] 运行网格（复用未改动 smoke_outcome §4.1 度量）：d=(1,2,5,10)；灾类=crash/write_interrupt/storage_window/silent_corruption/event_loss；seeds=(0,1,2)；臂={S0,S2@k=1,S2@k=3,S3,oracle,random}；灾点=生成 trace 中前 7 个「≥2 写步」窗的第 2 步（机制化）。
[W9] 预期定性结果（先于运行写定）：
   P1 空窗 tools=0：成立（结构性）。
   P2 tools==n_writes（全窗，含空窗 0）：成立（结构性）。
   P3 空窗比例对齐：|gen 空窗比 − real pooled 空窗比(34/72≈0.472)| ≤ 0.10（并报告 calib 0.512 / holdout 0.419）。
   P4 ① 分布改善：tools KS D(v6.1) < D(v6, before)；且 ① 通过 = tools KS p ≥ 0.05 且 cost KS p ≥ 0.05。
   （预期：before tools KS D≈0.47；after ≈ n_writes KS D≈0.10，p≫0.05；cost KS p≈0.67。）
[W10] 若不符合则说明什么（证伪口径）：
   F-a calib 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-b 若 tools KS(after) 未显著小于 before（D_after ≥ D_before）⇒ 修复无效，如实报
   F-c 若 ① 仍未过（tools KS p<0.05 或 cost KS p<0.05）⇒ 如实报 FAIL，**不得为过门调参**
[W11] 不可变项：不改 J_FROZEN(4d78a70f…de571)/阈值/产品默认；不改 fixture*.py(v1-v6)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不参与拟合；空窗 tools=0；四值不压扁；合成只筛不证（product_conclusion=NOT_RUN、is_g3_evidence=false）；先冻结后跑，跑后不改本 body（改=新开 v6.2）。
[W12] 解释边界：本任务不以「v6.1 也能 S0<oracle」证明区分力；本任务只修空窗/tools 建模并如实报 ① 分布前后；网格四值仅器械核验。
<!-- FIXTURE-V6.1-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.1-BEGIN -->` 与 `<!-- FIXTURE-V6.1-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.1_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.1-BEGIN -->')[1].split('<!-- FIXTURE-V6.1-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写；不进入冻结 body）

**执行计划（冻结后）**：生成器 `bench/f38b/fixture_v6_1.py`（`PREREG_SHA256` 自校）；经唯一入口适配器跑；证据 `test_reports/f38/f38b_w16_calib_<真实UTC>/**`；报告 `execution/E3/FIXTURE_V6.1_W16_REPORT.md`。

**结果**：_(运行后回填；不进入冻结 body，故 §3 body SHA 不受影响)_

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w16_calib_20261125T101942Z/**`（`adapter/` P0–P3；`report/` 全部产物）。适配器 `overall_status=PASS`（网格可判读）、`rc=0`、`wall≈0.59s`、`orphans=0`、`mdlt_gate=off`；RSS child≈15.2MB、avail_min≈11357MB（门满足）。
- **冻结 body SHA256（实跑复算一致）**：`7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024`（生成器 `PREREG_SHA256` 常量相等；测试再钉）。
- **划分**：pooled 72 → calib **41** / holdout **31**（沿用 v6 hash 规则 `<60`）。
- **① 分布前后对比（gen N_DIST=200 vs real holdout 31）**：

  | 指标 | v6 (before) | v6.1 (after) | real holdout |
  |---|---|---|---|
  | **tools/窗 KS D** | **0.4194** | **0.1356** | — |
  | tools/窗 KS p | 9.4e-05（FAIL） | **0.6745（PASS）** | — |
  | window_cost KS D / p | 0.1356 / 0.6745 | 0.1356 / 0.6745 | — |
  | 空窗比（by n_writes==0） | ≈0.555（同一 gen 流） | **0.555** | 0.419 |
  | 中位 tools（gen/real） | 1 / 1 | **0 / 1** | 1 |
  | TVD n_writes gen vs holdout | 0.2521 | 0.2521 | — |

  （空窗比：gen 0.555 / calib 0.512 / holdout 0.419 / pooled 0.472；|gen−pooled|=0.083 ≤0.10。）
- **判定（实测）**：`matches_prereg = **True**`。
  - **P1** 空窗 tools=0：**成立**（结构性）。
  - **P2** tools==n_writes（含空窗 0）：**成立**（结构性）。
  - **P3** 空窗比例对齐（|gen−pooled|≤0.10）：**成立**（0.083）。
  - **P4** ① 分布改善 + 通过：**成立**——tools KS D **0.4194→0.1356**（deltaD=0.2837），tools p 9.4e-05→**0.6745**（≥0.05），cost KS p=0.6745（≥0.05）。
  - **F-b**（无改善）/ **F-c**（仍 FAIL）：**均未触发**。
- **网格四值**：多窗会话（WPS=3，仅非空窗、末写承载 close）trace，120 格 cell 全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；windows=8、faults=6、n=18/cell。
- **残差**：TVD n_writes gen vs holdout 仍 0.2521（n_writes 离散类别差异，与 tools 修复无关，如实保留）；holdout n=31，KS p 渐近；empty windows 仅进 spec 层 ① 分布、不作 trace 窗（无 tool 事件）；网格 windows=8 系 N_GRID=24 抽样约 55% 空窗所致（器械核验，不影响 ① 的 N_DIST=200 稳定估计）。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W15 pooled（72）+ v6 历史 + §4.2 → N2 冻结本文件（SHA `7994a5…91024`）→ N3 实现 fixture_v6_1 → N4 经适配器实跑（`20261125T101942Z`）并回填 §4。
- **(2) 交接状态**：冻结 body=已冻结（复算一致）；生成器=已实现（测试钉死）；v6.1 实跑=已完成（合成筛查 PASS=网格可判读；`matches_prereg=True`；calib41/holdout31；`calibration_insufficient=False`）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：空窗 tools=0、tools==n_writes；① 分布 tools KS D 0.4194→0.1356（p 9.4e-05→0.6745）；cost KS p=0.6745；P1–P4 成立、F-b/F-c 未触发 ⇒ `matches_prereg=True`。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
