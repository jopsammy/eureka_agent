# f38-b · FIXTURE_V5 预注册（W8-C holdout 扩样 + 真校准 · 叶 · 先冻结后跑）

> **角色**：W8-C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note（仅主线程写）。
> **性质**：**预注册**——先固定「pool 来源/臂 + 确定性划分 + 拟合方法 + 生成模型 + 预期 + 证伪」，算冻结 body SHA256，**此后再拟合/生成/跑**；holdout 全程不参与拟合。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；**绝不**宣称 G3 / 策略有效 / 覆盖九成 / causal / 产品可用。
> **上游（只读）**：`test_reports/f38/f38b_w8_arms_20261125T053820Z/**`（W8-A real 多臂，真核 prokaryon + 真 provider deepseek-flash，经 hard 闸门）、`test_reports/f38/f38b_w6_trace_20261124T161218Z/**`（W6 real S0）、`execution/E3/FIXTURE_V4_PREREG.md`、`E2/J_FROZEN.md`（body `4d78a70f…de571`）、`bench/f38b/{smoke_outcome,arms,inject,oracle_arms,trace_loader}.py`（只读，不改）。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W8-C 执行叶**（上级链显式指定为叶；G0 点名锚定 #1 例外）；**未向下委派**；lelouch 固定**叶**。

| 节点 | ① M4（翁法罗斯之环） | ② TSL（cross-branch-coordination） | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W6+W8-A+FIXTURE_V4+J），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：只读复用，不改他线 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 拟合/生成 | 叶：只新增 fixture_v5 | 卡4：证据带路径；不产产品红绿 | 叶 §二：仅 calib 拟合 | `bench/f38b/fixture_v5.py` |
| N4 实跑/收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `test_reports/f38/f38b_w8_calib_<UTC>/**` |

---

## §1 背景与目的

1. **续接**：W5-B（v3）/W7-C（v4）已建立「先冻结划分、再拟合、holdout 隔离」的方法学。W8-C 把 **real 多臂（W8-A）+ W6** 汇成大样本 pool，要求 **holdout ≥5 窗**（W7-C 的 holdout 仅 4，偏小），检验真校准能否在更大 holdout 上复现真实窗口分布。
2. **不循环论证**：拟合只用 calibration；holdout 仅事后对比；冻结前不改任何参数；跑后不改冻结体。
3. **已观察的真实结构（schema 检查所得，非拟合）**：W6 每会话 1 窗、每窗 6/8 个全成功写（`write.bytes_logical` 制式，中位≈15.9k/窗）；W8-A 每窗 6 个写（`disk_sizes` 制式，中位≈8.0k/窗），含 **1 个空窗**（tools=0，W8 S2k3 r2 w4）。pool = 40 窗，**无成功写窗 = 1/40**（远低于 W4/v3 的 2/8）——再次说明改夹具造出的 headroom 不可推广。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V5-BEGIN -->
Fixture v5 预注册冻结参数（real-calibrated；防循环论证；冻结 body；SHA256 覆盖本块 strip 后 content，UTF-8；不含 BEGIN/END 标记行）

[S1] 数据源（只读）：
   W6 = test_reports/f38/f38b_w6_trace_20261124T161218Z/round{1..6}/trace.jsonl + smoke4/trace.jsonl（S0 real；source=live-optin）。排除 W6 smoke（timeout、0 写、非成功真实窗）。
   W8-A = test_reports/f38/f38b_w8_arms_20261125T053820Z/{s0_regress, s2_k1_r1, s2_k1_r2, s2_k3_r1, s2_k3_r2, s3_r1, s3_r2}/arm_round_report.json（真核 prokaryon + 真 provider deepseek-flash，经 hard 闸门；取 windows_detail）。
[S2] pool 单元 = (source, arm, window)；按来源+臂分组与确定性序号：
   G1 (W6, S0): rounds1..6 依 round 升序、轮内 session_id 升序，再接 smoke4 → 13 窗
   G2 (W8-A, S0): s0_regress.windows_detail 依 i 升序 → 3 窗
   G3 (W8-A, S2k1): s2_k1_r1 再 s2_k1_r2，各依 i 升序 → 8 窗
   G4 (W8-A, S2k3): s2_k3_r1 再 s2_k3_r2，各依 i 升序 → 8 窗
   G5 (W8-A, S3): s3_r1 再 s3_r2，各依 i 升序 → 8 窗
   合计 40 窗。逐窗记 (n_writes, total_bytes, per_write_bytes, n_success)：
     W6：bytes = Σ write.bytes_logical；n_writes = write 步数；n_success = 成功可逆写数。
     W8-A：bytes = Σ windows_detail.disk_sizes；n_writes = len(disk_sizes)；n_success = windows_detail.write_ok。
[S3] 确定性划分（先于拟合；按来源+臂分层）：每组内按上述序号 1-based i；holdout iff (i % 3 == 0)，否则 calibration。
   预期：calibration = 29 窗；holdout = 11 窗（holdout≥5 满足）。
[S4] 拟合仅用 calibration；holdout 不参与任何拟合/调参/选择（仅事后分布对比）。
   拟合方法 = 经验 bootstrap（按 calibration 逐窗 (n_writes, total_bytes, per_write_bytes, n_success) 有放回抽样，种子化）；无参数化假设、不外推。
   不足判据：若 calibration 窗数 < 5 或 n_writes 与 total_bytes 均零方差 ⇒ UNDECIDABLE(calibration_insufficient)，不硬拟。
[S5] 生成模型（种子化确定性）：
   一个合成窗 = n_writes 个 write 步（每步 reversible=True、write.bytes_logical=round(per_write_bytes)）+ 1 个 close 步（tool.kind=other、close_reason=session.terminal）；n_writes=0 ⇒ 仅 1 个 close 步（无成功写）。
   schema=rd-trace-1.0.0；source=replay-private；consent_ref=null；model=deepseek:deepseek-flash；seq 全局唯一单调。
   会话结构：忠实 real（每会话 1 窗 ⇒ 每窗独立成会话）。
   N_DIST=200 窗（分布样本）；N_GRID=24 窗（网格 trace）；SEED=20261124（分布样本与网格 trace 用独立子流）。
[S6] 运行网格（复用未改动的 smoke_outcome §4.1 度量）：d=(1,2,5,10)；灾类=crash/write_interrupt/storage_window/silent_corruption/event_loss（total_loss 单列 fail-closed 不入分子）；seeds=(0,1,2)；臂={S0,S2@k=1,S2@k=3,S3,oracle,random}；灾点=前 7 个「≥2 写步」窗各自的第 2 步（机制化）。
[S7] 预期定性结果（先于运行写定）：
   P1 holdout ≥5 窗：成立（预期 11）
   P2 calibration 充足：成立（预期 29 窗；n_writes 与 total_bytes 均有方差）
   P3 生成器泛化到 holdout：KS(gen 窗字节 vs holdout) 的 p ≥ 0.05 且 TVD(n_writes: gen vs holdout) ≤ 0.25
   P4 网格四值可判读（faithful 1 窗/会话的 instrument selfcheck ok）
   结构事实（非拟合）：pool 无成功写窗 = 1/40（唯一空窗 W8 S2k3 r2 w4）；字节存在两制式（W6 write.bytes_logical 中位≈15.9k vs W8-A 盘上 disk_sizes 中位≈8.0k）——按来源+臂分层划分使两制式在 calib/holdout 比例相近，KS 在混合分布上比较，制式异质如实登记。
[S8] 若不符合则说明什么（证伪口径）：
   F-a calibration 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-d KS p<0.05 且 TVD>0.25 ⇒ holdout 与 calibration 分布不一致 ⇒ 标 holdout_mismatch，不得声称校准成立（matches_prereg=False）
[S9] 不可变项：不改 J_FROZEN body（4d78a70f…de571）/任何阈值/产品默认；不改 fixture*.py(v1-v4) / smoke_outcome.py / arms.py / inject.py / oracle_arms.py / consistency.py；holdout 全程不参与拟合；四值不压扁；合成只筛不证（product_conclusion=NOT_RUN、is_g3_evidence=false）；v5 先冻结后跑，跑后不得回头改本 body（如需改=新开 v6 预注册）。
[S10] 解释边界：本任务**不以**「v5 也能 S0<oracle」证明实验台有区分力；v5 目的是检验「真校准（含 holdout 隔离）能否在 ≥5 窗 holdout 上复现真实窗口分布」，网格四值仅器械核验。真实 pool 无成功写窗率 1/40 远低于 W4/v3 的 2/8，再次说明改夹具造出的 headroom 不可推广。
<!-- FIXTURE-V5-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = 上一节 `<!-- FIXTURE-V5-BEGIN -->` 与 `<!-- FIXTURE-V5-END -->` 之间内容（**不含**标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `000cb00d6f8b38ff8c9dbac050f5e7a834d8b79a445204ddb676d597653fd6e7`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V5_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V5-BEGIN -->')[1].split('<!-- FIXTURE-V5-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（**冻结之后**填写；不进入冻结 body，故 body SHA 不受影响）

**执行计划（冻结后）**：
- 生成器 = `bench/f38b/fixture_v5.py`（与 §2 逐字一致；含 `PREREG_SHA256` 自校）。
- 跑法 = 经唯一入口 `test_reports/_harness/test_entry_adapter.py`（合成筛查；`mdlt_gate=off`）；证据 run-scoped：`test_reports/f38/f38b_w8_calib_<真实UTC>/**`。

**结果**：（运行后追加；不进入冻结 body，故 §3 body SHA 不受影响）

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w8_calib_20261125T061607Z/**`（`adapter/` P0–P3、`report/` 全部产物）。适配器 `overall_status=PASS`、`rc=0`、`wall_actual≈1.10s`、`orphans=0`、`mdlt_gate=off`（**非正式 MDLT，仅合成筛查**）；RSS：child ≈29.4MB、avail_min 18750MB（≤1GB / ≥6144MB 门满足）。
- **冻结 body SHA256（实跑复算一致）**：`000cb00d6f8b38ff8c9dbac050f5e7a834d8b79a445204ddb676d597653fd6e7`（生成器 `PREREG_SHA256` 常量相等；测试再钉）。
- **pool 构成（40 窗）**：W6/S0 = **13**；W8-A/S0 = **3**、S2k1 = **8**、S2k3 = **8**、S3 = **8**。**无成功写窗 = 1/40**（唯一空窗：W8 S2k3 r2 w4，tools=0）。
- **划分（分层 mod3）**：calibration = **29 窗**；holdout = **11 窗**（≥5 满足）。每组内 holdout = 序号 i%3==0。
- **拟合（仅 calibration，n=29）**：`n_writes` 经验分布 `{0:1, 6:26, 8:2}`；`calibration_insufficient=False`；`no_success_calib=1`。
- **校准拟合 vs holdout 实测分布对比**：

  | 指标 | 值 |
  |---|---|
  | 中位窗字节（gen / calib / holdout） | **8028 / 8015 / 8032** |
  | 中位窗字节 按源（calib：W6 / W8-A） | 15882 / 7959 |
  | 中位窗字节 按源（holdout：W6 / W8-A） | 15973 / 7909 |
  | n_writes 分布 gen | {0: 0.01, 6: 0.905, 8: 0.085} |
  | n_writes 分布 calib | {0: 0.034, 6: 0.897, 8: 0.069} |
  | n_writes 分布 holdout | {6: 1.0} |
  | **KS 窗字节 gen vs holdout** | **D=0.2327, p=0.5649** |
  | KS 窗字节 gen vs calib（拟合保真） | D=0.1062, p=0.9233 |
  | KS 窗字节 calib vs holdout | D=0.2038, p=0.8538 |
  | **TVD n_writes gen vs holdout** | **0.095** |
  | 无成功写窗 calib / holdout | 1 / 0 |

- **网格四值**：faithful（1 窗/会话）trace，120 格 cell 四值全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。crash 各 d：S0=**0.0**、oracle=**1.0**（单窗会话结构伪影）。
- **预注册判定（实测）**：`matches_prereg = True`。
  - **P1** holdout ≥5：**成立**（n=11）。
  - **P2** calibration 充足：**成立**（n=29；n_writes 与 bytes 均有方差）。
  - **P3** gen 泛化到 holdout：**成立**（KS p=0.5649 ≥0.05；TVD=0.095 ≤0.25）。
  - **P4** 网格可判读：**成立**（instrument_ok）。
  - **F-d 未触发**。
- **偏差与残差（如实）**：
  1. **字节两制式**：W6 用 `write.bytes_logical`（中位≈15.9k/窗），W8-A 用盘上 `disk_sizes`（中位≈8.0k/窗）；分层 mod3 使两制式在 calib/holdout 比例相近，KS 在混合分布上比较；制式异质如实登记，不作「同单位」宣称。
  2. holdout n=11（含 W6 4 + W8 7），KS p 为渐近近似；holdout 恰好无 0/8 写窗（mod3 落入 calib），故 holdout n_writes 全 6（TVD 0.095 来自 gen 小比例 0/8）。
  3. 真实 pool 无成功写窗 1/40，远低于 W4/v3 的 2/8 ⇒ 改夹具造的 headroom 不可推广。
  4. 注入为记录层确定性模型，不撕裂真实文件；1 窗/会话 ⇒ S0 无更早同会话窗（结构），grid 仅供器械核验。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W6 + W8-A + FIXTURE_V4 + J → N2 冻结 pool/划分/方法/模型/预期/证伪（§2 body + §3 SHA）→ N3 实现 `fixture_v5.py`（仅 calib 拟合，`PREREG_SHA256` 自校）→ N4 经唯一入口适配器实跑（`20261125T061607Z`）并回填 §4。
- **(2) 交接状态**：预注册冻结 body = **已冻结（SHA `000cb0…d6e7`，复算一致）**；生成器 = **已实现（与 body 一致，测试钉死）**；v5 实跑 = **已完成（合成筛查 PASS=可判读；`matches_prereg=True`；`calibration_insufficient=False`）**。**注意**：此「已闭合」仅指「冻结→拟合→生成→合成筛查」流程闭合，**不含**任何产品/G3 结论。
- **(3) 结果**：holdout=11（≥5）、calib=29；KS gen-vs-holdout D=0.233/p=0.565、TVD=0.095、中位 8028/8015/8032；P1–P4 成立、F-d 未触发。真实 pool 无成功写窗 1/40。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
