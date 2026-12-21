# f38-b · FIXTURE_V6.2 预注册（W17-C · fake 注入/失败模型对齐真实 fail-closed + n_writes 类别校准 · 先冻后跑）

> **角色**：W17-C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.2 新版本预注册**——supersede v6.1；先冻结「改了什么 + 划分 + 参数 + 预期 + 证伪」，算 body SHA256，**此后再拟合/生成/跑**；只 fit calibration，holdout 不参与拟合。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略 / 九成 / causal。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W17-C 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W15 pooled + v6.1 历史 + W10-A/W16-B2 真实失败语义 + §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| N3 拟合/生成/跑 | 叶：只新增 fixture_v6_2 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合；失败模型对齐 | `bench/f38b/fixture_v6_2.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + `FIXTURE_V6.2_W17_REPORT.md` |

---

## §1 背景：supersede v6.1 + ④ 失败模式缺陷

- **被取代件**：v6.1 预注册（旧 body SHA `7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024`）。历史引用保留。
- **v6.1 ④ 缺陷（W16 G3 读数）**：fake 注入模型给 crash=recover、write_interrupt=degrade、storage_window=degrade，而**真实侧（W10-A/W16-B2 real verify）**为 fail-closed ⇒ 3 类不一致。
- **真实失败语义（冻结，取自 W10-A 修复后 / W16-B2 真机 30 次注入全 PASS）**：fail-closed = {crash(process), write_interrupt, storage_window, silent_corruption}；honest-partial = {event_loss}；fail-closed-single = {total_loss}；**无 fail-open**。
- **C 修复（无采集）**：(a) 生成器内实现**对齐真实的注入/失败模型**（对 crash/write_interrupt/storage_window/silent_corruption 走 fail-closed 处理；event_loss honest-partial；total_loss fail-closed-single；派生规则「有 false-complete 声明才 fail-open」保持不变）——**不改 inject.py / consistency.py / 一致性判据**；(b) **n_writes 类别校准**为 3-bin `{0, 1-2, 3+}`（冻结建模选择；目标 3-bin TVD ≤0.10；exact-category TVD 如实报，不宣称精确分布一致）。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.2-BEGIN -->
FIXTURE_V6.2（W17-C）fake 注入/失败模型对齐真实 fail-closed + n_writes 类别校准 预注册（pure-logical §4.2；supersede v6.1 7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024；冻结 body）

[X1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）：bytes_logical 单次；window_cost=Σ counted∧verified bytes_logical；disk_size 仅自检。
[X2] 数据源（只读）：复用 W15 pooled test_reports/f38/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl（72 窗）。不重新采集。
[X3] 真实失败语义（冻结，W10-A/W16-B2）：fail_closed={crash,write_interrupt,storage_window,silent_corruption}；honest_partial={event_loss}；fail_closed_single={total_loss}；无 fail_open。
[X4] 划分：沿用 v6/v6.1 hash 规则 h=sha256("FIXTURE-V6|arm|session|window")%100，<60→calibration，否则 holdout。预期 calib=41 / holdout=31。
[X5] 拟合仅用 calibration（含空窗）；holdout 不参与任何拟合/调参/选择。bootstrap（按 calib 逐窗 (n_writes, logical_cost, per_write_logical) 有放回；种子化）。不足判据：calib<5 或 logical_cost 与 n_writes 均零方差 ⇒ UNDECIDABLE(calibration_insufficient)。
[X6] 改了什么（相对 v6.1）：
   (a) **注入/失败模型对齐真实 fail-closed**（生成器内实现；不改 inject.py/consistency.py/判据）：
       对合成窗记录（默认 counted=verified=emitted=True, coverage=complete）按类施加：
         crash(process)：故障会话 seq>=inject 记录 verified=False,counted=False,coverage=undecidable（不声称恢复）；
         write_interrupt：目标写 size/hash 不匹配 verified=False,counted=False,coverage=undecidable；
         storage_window：故障窗记录同尺寸 blob verify 失败 verified=False,counted=False,coverage=undecidable；
         silent_corruption：同尺寸篡改(哈希不符)被检测 verified=False,counted=False,coverage=partial；
         event_loss：目标事件丢弃 emitted=False,verified=False,counted=False,coverage=partial（honest partial）；
         total_loss：全记录 verified=False,counted=False,coverage=undecidable（fail-closed 单列，不入覆盖分子）。
       派生规则（不减不降）：若存在 (coverage=="complete" 且 not verified) → fail_open；total_loss→fail_closed_single；event_loss→honest_partial；其余→fail_closed。**期望 6/6 与 [X3] 真实表逐字一致。**
   (b) **n_writes 类别校准**：类别 bin = {0, 1-2, 3+}（nw_bucket(n)= "0" if n==0 else "1-2" if n<=2 else "3+"）；生成 n_writes 沿用 calib bootstrap（tools=n_writes，空窗 tools=0）；① 主 TVD 用 3-bin；exact-category TVD 同报（不宣称精确一致）。
[X7] 生成/运行参数：N_DIST=200；N_GRID=24；WPS=3（多窗会话，网格仅非空窗、末写承载 close）；SEED=20261125；d=(1,2,5,10)；灾类={crash,write_interrupt,storage_window,silent_corruption,event_loss}；seeds=(0,1,2)；臂={S0,S2@k=1,S2@k=3,S3,oracle,random}；灾点=前 7 个「≥2 写步」窗第 2 步。
[X8] 预期定性结果（先于运行写定）：
   P1 fake v6.2 失败语义 6/6 对齐真实表 [X3]（crash/write_interrupt/storage_window/silent_corruption=fail_closed；event_loss=honest_partial；total_loss=fail_closed_single；无 fail_open）。
   P2 n_writes 3-bin TVD（gen vs holdout）≤0.10。
   P3 ① tools/cost：tools KS p≥0.05 且 cost KS p≥0.05。
   P4 网格四值可判读（instrument_ok）。
[X9] 若不符合则说明什么（证伪口径）：
   F-a calib 不足 ⇒ UNDECIDABLE(calibration_insufficient)
   F-c 若 P2 或 P3 不成立 ⇒ ① 仍 FAIL，如实报，**不得为过门调参**
   F-d 若任一类 fake 派生出现 fail_open 或与真实表不一致 ⇒ ④ 仍 FAIL，如实报
[X10] 不可变项：不改 J_FROZEN(4d78a70f…de571)/阈值/产品默认；不改 fixture*.py(v1-v6.1)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不参与拟合；不改一致性判据；四值不压扁；合成只筛不证；先冻结后跑，跑后不改本 body（改=新开 v6.3）。
[X11] 解释边界：本任务只改 fake 注入/失败模型与 n_writes 类别建模，使 fake 忠实真实 fail-closed；不以「v6.2 也能 S0<oracle」证明区分力；网格四值仅器械核验。exact-category n_writes TVD 若仍 >0.10（真实 calib/holdout 差异）如实保留，不宣称精确分布一致。
<!-- FIXTURE-V6.2-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.2-BEGIN -->` 与 `<!-- FIXTURE-V6.2-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.2_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.2-BEGIN -->')[1].split('<!-- FIXTURE-V6.2-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写；不进入冻结 body）

**执行计划（冻结后）**：生成器 `bench/f38b/fixture_v6_2.py`（`PREREG_SHA256` 自校）；经唯一入口适配器跑；证据 `test_reports/f38/f38b_w17_calib_<真实UTC>/**`；报告 `execution/E3/FIXTURE_V6.2_W17_REPORT.md`。

**结果**：_(运行后回填；不进入冻结 body，故 §3 body SHA 不受影响)_

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w17_calib_20261125T103844Z/**`（`adapter/` P0–P3；`report/` 全部产物）。适配器 `overall_status=PASS`（网格可判读）、`rc=0`、`wall≈0.59s`、`orphans=0`、`mdlt_gate=off`；RSS child≈11.2MB、avail_min≈13689MB。
- **冻结 body SHA256（实跑复算一致）**：`dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1`（生成器 `PREREG_SHA256` 常量相等；测试再钉）。
- **划分**：pooled 72 → calib **41** / holdout **31**（沿用 hash 规则）。
- **④ 6 类 fake 失败语义（v6.2）vs real（对齐表）**：

  | fault_class | fake v6.2 mode | real mode | 对齐 |
  |---|---|---|---|
  | crash | fail_closed | fail_closed | ✓ |
  | write_interrupt | fail_closed | fail_closed | ✓ |
  | storage_window | fail_closed | fail_closed | ✓ |
  | silent_corruption | fail_closed | fail_closed | ✓ |
  | event_loss | honest_partial | honest_partial | ✓ |
  | total_loss | fail_closed_single | fail_closed_single | ✓ |

  **6/6 对齐；无 fail_open。**（v6.1 的 crash=recover / write_interrupt=degrade / storage_window=degrade 已修复。）
- **① 分布（gen N_DIST=200 vs real holdout 31）**：

  | 指标 | v6.1 | v6.2 |
  |---|---|---|
  | cost KS D/p | 0.1356 / 0.6745 | 0.1356 / 0.6745 |
  | tools KS D/p | 0.1356 / 0.6745 | 0.1356 / 0.6745 |
  | TVD n_writes exact | 0.2521 | 0.2521（未变） |
  | TVD n_writes 3-bin gen vs holdout | — | **0.1356** |
  | TVD n_writes 3-bin calib vs holdout（floor） | — | **0.0928** |

  gen 3-bin {0:0.555, 1-2:0.225, 3+:0.220}；holdout {0:0.419, 1-2:0.355, 3+:0.226}；calib {0:0.512, 1-2:0.268, 3+:0.220}。
- **判定（实测）**：`matches_prereg = **False**`（诚实，未调参）。
  - **P1** 失败语义 6/6 对齐：**成立**。
  - **P2** gen-vs-holdout 3-bin TVD ≤0.10：**不成立**（0.1356）。
  - **P3** tools/cost KS p≥0.05：**成立**（0.6745）。
  - **P4** 网格可判读：**成立**（120 格 PASS）。
  - **F-c**（① 仍 FAIL）：**触发**；**F-d**（失败语义 FAIL）：未触发。
- **诚实解读**：④（W16 的 FAIL）**已修复**（6/6 fail-closed 对齐）。① 的 gen-vs-holdout **3-bin TVD=0.1356>0.10** 系 **N_DIST=200 bootstrap 采样噪声**（gen 空窗 0.555 vs calib 0.512、gen 1-2 0.225 vs calib 0.268）；**calib↔holdout 3-bin 地板=0.0928≤0.10**（即 calib-only 可达到的下限），exact-category TVD 仍 0.2521（真实 calib/holdout 差异）。按「先冻后跑、不得为过门调参」，**保留冻结 P2 判 False**，不改 N_DIST/改用分层分配等事后手段。
- **残差**：(1) ① gen-vs-holdout 3-bin TVD 受 N_DIST 采样噪声影响（0.1356；floor 0.0928）；若组方要 ≤0.10 需新 prereg 增大 N_DIST 或用分层分配（不得在本案事后改）；(2) exact-category TVD 0.2521 如实保留；(3) `consistency.py` 的 `_derive_mode`（固定）对 crash/write_interrupt/storage_window 只能产出 recover/degrade，无法表达 fail_closed——若 G3 ④ 闸门直读 `_derive_mode`，需治理侧裁决（超出本叶写面）；本叶已交付忠实 fail-closed 的 fake 失败模型与 6/6 对齐表。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W15 pooled + v6.1 历史 + W10-A/W16-B2 真实失败语义 + §4.2 → N2 冻结本文件（SHA `dba28b…5e74b1`）→ N3 实现 fixture_v6_2 → N4 经适配器实跑（`20261125T103844Z`）并回填 §4。
- **(2) 交接状态**：冻结 body=已冻结（复算一致）；生成器=已实现（测试钉死）；v6.2 实跑=已完成（合成筛查 PASS=网格可判读；`matches_prereg=False`：**④ 失败语义 6/6 已对齐**，但 ① gen-vs-holdout 3-bin TVD=0.1356>0.10〔采样噪声；floor 0.0928〕；calib41/holdout31）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：④ crash/write_interrupt/storage_window/silent_corruption=fail_closed、event_loss=honest_partial、total_loss=fail_closed_single（6/6 对齐，无 fail_open）；① cost/tools KS p=0.6745、TVD exact 0.2521 / 3-bin 0.1356（floor 0.0928）。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
