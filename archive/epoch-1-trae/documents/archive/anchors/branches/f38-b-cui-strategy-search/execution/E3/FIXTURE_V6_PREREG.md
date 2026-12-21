# f38-b · FIXTURE_V6 预注册（W15-A · pooled real 校准 · pure-logical §4.2 · 先冻结后跑）

> **角色**：W15-A 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6 新版本预注册**——先落盘去重后窗口清单、冻结「pool 规则 + 划分规则 + 拟合方法 + 生成模型 + 预期 + 证伪」，算 body SHA256，**此后再拟合/生成/跑**；holdout 全程不参与拟合。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；**绝不**宣称 G3 / 策略有效 / 覆盖九成 / causal / 产品可用。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W15-A 执行叶**（上级链显式指定为叶；G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W11–W14 + W10 v6 历史 + GROUP_CONTRACT §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 落盘 pool | 叶：不做他线动作 | 卡4：只读复用 | 叶 §二：先落盘再冻结 | `<ts>/pooled_windows.jsonl` |
| N3 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N4 拟合/生成/跑 | 叶：只新增 fixture_v6 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合 | `bench/f38b/fixture_v6.py` |
| N5 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `FIXTURE_V6_W15_REPORT.md` |

---

## §1 背景：supersede W10 版及其错误根因

- **被取代件**：W10-B 的 `FIXTURE_V6` 预注册（旧 body SHA = `sha256:caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb`）。**作历史引用保留，不再有效。**
- **W10 错误根因**：W10 把「prokaryon 单窗（step 记录 `window_index` 恒=1、`d_w` 退化、holdout<15）」当作**结构性**，据此阻塞进入 C。**真实根因是 producer step-flush**（多 turn 未正确 flush 成多窗），已在 W11–W14 由 producer 修复后产出**多窗 real trace**（`step_trace` 出现 window_index∈{1,3,5}/{2,4} 等非连续多窗）。
- **本 v6**：不再「先补规模」；直接用**当前 pooled real 窗**（W11/W12/W13/W14）做校准，采用 **pure-logical 单写口径（`GROUP_CONTRACT §4.2`）**，并把**空窗（拒绝写 turn，checkpoints=0）计入生成器参数**（真实分布的一部分）。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6-BEGIN -->
FIXTURE_V6（W15-A）pooled real 校准 预注册（pure-logical §4.2；supersede W10 版 caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb；冻结 body）

[V1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）：bytes_logical = 单次写的逻辑字节（非累计）；window_cost = Σ(该窗 counted∧verified 写的 bytes_logical)；disk_size 仅自检，不作 cost。
[V2] pool 来源（只读，W11–W14 real arms）：
   test_reports/f38/f38b_w11_arms_20261125T073344Z
   test_reports/f38/f38b_w11_arms_scale_20261125T075155Z
   test_reports/f38/f38b_w12_arms_20261125T081441Z
   test_reports/f38/f38b_w13_arms_20261125T083048Z
   test_reports/f38/f38b_w14_arms_20261125T090304Z
   test_reports/f38/f38b_w14_arms_b2_20261125T094225Z
[V3] 逐窗抽取规则（确定性）：
   对每个含 step_trace.jsonl 的 arm case：
   - 非空窗：按 (arm_id, session_id, window_index) 聚合 step_trace 记录；n_writes=记录数；tools=记录数（tools/n_writes 在本证据 1:1，已对齐后冻结）；checkpoints=counted∧verified 计数；logical_cost=Σ counted∧verified 的 bytes_logical；is_empty_window=(checkpoints==0)。
   - 空窗（拒绝写 turn）：读 arm_step_summary.json 的 turn_info；type!=W 或无新增 writes（writes_so_far 不增）且该 (arm,sid,turn) 不在 step_trace → 记空窗（logical_cost=0,n_writes=0,tools=0,checkpoints=0,is_empty_window=True）。
[V4] 去重规则：键=(arm, session, window)；跨来源按 V2 顺序、case 排序、抽取顺序保留**首次出现**，其后丢弃。落盘 test_reports/f38/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl（每窗：arm/session/window/logical_cost/n_writes/tools/checkpoints/is_empty_window/source_run/case/per_write_logical）。预期：去重前 72 / 去重后 72 / 丢弃 0（本数据无跨来源键冲突）。
[V5] 确定性划分（先于拟合）：对每窗键计算 h=sha256("FIXTURE-V6|arm|session|window") 取 int，bucket=h%100；bucket<60 → calibration；否则 holdout。预期 calib=41 窗 / holdout=31 窗（holdout≥15 满足）。
[V6] 拟合仅用 calibration（含空窗）；holdout 不参与任何拟合/调参/选择。拟合=经验 bootstrap（按 calibration 逐窗 (n_writes, logical_cost, per_write_logical) 有放回抽样，种子化）；无参数化假设。不足判据：calibration<5 窗或 logical_cost 与 n_writes 均零方差 ⇒ UNDECIDABLE(calibration_insufficient)。
[V7] holdout 门槛：holdout<15 ⇒ UNDECIDABLE(holdout_insufficient: 实际/15)，不硬拟、不跑拟合结论。
[V8] 生成模型（种子化确定性）：一个合成窗 = n_writes 个 write 步（每步 reversible=True、write.bytes_logical=round(per_write_logical)）+ 1 个 close 步（tool.kind=other、close_reason=session.terminal）；n_writes=0 ⇒ 仅 1 个 close 步（空窗、无成功写）。schema=rd-trace-1.0.0；source=replay-private；consent_ref=null；model=deepseek:deepseek-flash；seq 全局唯一单调。网格会话结构：多窗会话，每会话 WPS=3 窗（=pooled real windows/session 中位；real dist {2:7,3:5,4:7,5:3}）。N_DIST=200 窗；N_GRID=24 窗；SEED=20261125（独立子流）。
[V9] 运行网格（复用未改动 smoke_outcome §4.1 度量）：d=(1,2,5,10)；灾类=crash/write_interrupt/storage_window/silent_corruption/event_loss；seeds=(0,1,2)；臂={S0,S2@k=1,S2@k=3,S3,oracle,random}；灾点=前 7 个「≥2 写步」窗的第 2 步（机制化）。
[V10] 预期定性结果（先于运行写定）：
   P1 holdout ≥15 窗：成立（预期 31）
   P2 calibration 充足：成立（预期 41 窗；logical_cost 与 n_writes 有方差）
   P3 生成器泛化到 holdout：KS(gen logical_cost vs holdout) 的 p ≥ 0.05 且 TVD(n_writes: gen vs holdout) ≤ 0.25
   P4 网格四值可判读（instrument_ok）
   结构事实（非拟合）：pool 空窗 = 34/72（拒绝写 turn）；non-empty 窗 checkpoints==n_writes（本证据全部成立）。
[V11] 若不符合则说明什么（证伪口径）：
   F-a holdout<15 ⇒ UNDECIDABLE(holdout_insufficient: 实际/15)
   F-b calibration 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-d KS p<0.05 且 TVD>0.25 ⇒ holdout 与 calibration 分布不一致 ⇒ 标 holdout_mismatch，matches_prereg=False，不得声称校准成立
[V12] 不可变项：不改 J_FROZEN（4d78a70f…de571）/阈值/产品默认；不改 fixture*.py(v1-v5)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 全程不参与拟合；四值不压扁；合成只筛不证（product_conclusion=NOT_RUN、is_g3_evidence=false）；先冻结后跑，跑后不改本 body（改=新开 v7）。
[V13] 解释边界：本任务不以「v6 也能 S0<oracle」证明区分力；v6 目的是在 pure-logical 口径下检验「真校准（含空窗）能否在 ≥15 窗 holdout 上复现真实窗口分布」；网格四值仅器械核验。
<!-- FIXTURE-V6-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6-BEGIN -->` 与 `<!-- FIXTURE-V6-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6-BEGIN -->')[1].split('<!-- FIXTURE-V6-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（**冻结之后**填写；不进入冻结 body，故 body SHA 不受影响）

**执行计划（冻结后）**：生成器 = `bench/f38b/fixture_v6.py`（`PREREG_SHA256` 自校）；经唯一入口适配器跑（合成筛查，mdlt_gate=off）；证据 run-scoped `test_reports/f38/f38b_w15_calib_<真实UTC>/**`；报告 `execution/E3/FIXTURE_V6_W15_REPORT.md`。

**结果**：_(运行后回填；不进入冻结 body，故 §3 body SHA 不受影响)_

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w15_calib_20261125T101155Z/**`（顶层 `pooled_windows.jsonl` + `pool_meta.json`；`adapter/` P0–P3；`report/` 全部产物）。适配器 `overall_status=PASS`（网格可判读）、`rc=0`、`wall≈0.59s`、`orphans=0`、`mdlt_gate=off`（非正式 MDLT，仅合成筛查）；RSS child≈12.8MB、avail_min≈12603MB（门满足）。
- **冻结 body SHA256（实跑复算一致）**：`715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d`（生成器 `PREREG_SHA256` 常量相等；测试再钉）。
- **pool 去重**：去重前 **72** / 去重后 **72** / 丢弃 **0**；键 `(arm, session, window)`；空窗（拒绝写 turn）**34/72**；臂分布 S0=21 / S2=35 / S3=16。non-empty 窗 `checkpoints==n_writes` 全部成立。
- **划分（hash bucket 60/40）**：calibration = **41 窗**；holdout = **31 窗**（≥15 满足）。
- **拟合（仅 calib, n=41）**：`empty_calib=21`；`n_writes` 经验分布 `{0:21,1:6,2:5,4:1,6:8}`；`calibration_insufficient=False`。
- **校准拟合 vs holdout 对比**：

  | 指标 | 值 |
  |---|---|
  | 中位 logical_cost gen/calib/holdout | **0 / 0 / 1693**（空窗占比 calib 51%、holdout 42%） |
  | n_writes 分布 gen | {0:0.555,1:0.115,2:0.110,4:0.020,6:0.200} |
  | n_writes 分布 calib | {0:0.512,1:0.146,2:0.122,4:0.024,6:0.195} |
  | n_writes 分布 holdout | {0:0.419,1:0.258,2:0.097,3:0.032,4:0.032,5:0.032,6:0.097,12:0.032} |
  | **KS logical_cost gen vs holdout** | **D=0.1356, p=0.6745** |
  | KS gen vs calib（拟合保真） | D=0.0637, p=0.9987 |
  | KS calib vs holdout | D=0.0928, p=0.9968 |
  | **TVD n_writes gen vs holdout** | **0.2521** |
  | TVD gen vs calib | 0.0477 |
  | 空窗 calib/holdout | 21 / 13 |

- **网格四值**：多窗会话（WPS=3）trace，120 格 cell 四值全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；faults=6（生成 trace 中「≥2 写步」窗只有 6 个，因空窗占比高），n=18/cell。
- **预注册判定（实测）**：`matches_prereg = **False**`。
  - **P1** holdout ≥15：**成立**（n=31）。
  - **P2** calibration 充足：**成立**（n=41；有方差）。
  - **P3** gen 泛化到 holdout：**不成立**——KS p=0.6745 ≥0.05（成立）但 **TVD=0.2521 > 0.25（差 0.0021，临界超出）**。
  - **P4** 网格可判读：**成立**。
  - **F-d 未触发**（F-d 需 p<0.05 且 TVD>0.25；此处 p≥0.05）。
- **诚实解读**：logical_cost 分布匹配良好（KS p=0.67，D=0.136）；唯一临界失败是 **n_writes 离散类别 TVD=0.2521**，驱动来自真实 calib/holdout 方差（holdout 1-写窗占比 25.8% > calib 14.6%；calib 6-写窗 19.5% > holdout 9.7%；holdout 另有 1 个 12-写离群）。阈值 0.25 为**冻结前设定**，**不事后放宽**；故如实记 `matches_prereg=False`。
- **残差**：(1) 空窗按 `(arm,session,turn)`（turn_info）键、非空按 step_trace `window_index` 键——producer step-flush 使 window_index 非连续，turn/ window 映射为代理，如实登记；(2) 字节为 pure-logical 单写口径（§4.2），非 disk_size；(3) holdout n=31，KS p 渐近；(4) 注入为记录层确定性模型，不撕裂真实文件。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 → N2 落盘 pooled（`20261125T101155Z/pooled_windows.jsonl`，72 窗，去重 72/72/0）→ N3 冻结本文件（SHA `715aca…e765d`）→ N4 实现 fixture_v6 → N5 经适配器实跑（`20261125T101155Z`）并回填 §4。
- **(2) 交接状态**：pooled 落盘 = **已完成（72/72/0）**；冻结 body = **已冻结（SHA 复算一致）**；生成器 = **已实现（测试钉死）**；v6 实跑 = **已完成（合成筛查 PASS=网格可判读；`matches_prereg=False`：P3 的 TVD 临界超出；`holdout=31≥15`、`calibration_insufficient=False`）**。此「已完成」仅指流程闭合，**不含**产品/G3 结论。
- **(3) 结果**：pool 72（34 空）/ calib 41 / holdout 31；KS logical_cost gen-vs-holdout D=0.136/p=0.675；TVD n_writes=0.2521（临界>0.25）；P1/P2/P4 成立、P3 不成立、F-d 未触发 ⇒ `matches_prereg=False`。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
