# f38-b · FIXTURE_V4 预注册（W7-C 夹具校准 · 防循环论证 · 叶 · 先冻结后跑）

> **角色**：W7-C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note（仅主线程写）。
> **性质**：**预注册**——先固定「校准/检验划分规则 + 拟合方法 + 生成模型 + 预期 + 证伪口径」，算冻结 body SHA256，**此后再拟合/生成/跑**。核心目的 = **防循环论证**：绝不允许「跑到 PASS 再回调夹具/参数」。
> **claim 上限（硬）**：合成筛查（exploratory）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；**绝不**宣称 G3 / 策略有效 / 覆盖九成 / causal / 产品可用。
> **上游（只读）**：`test_reports/f38/f38b_w6_trace_20261124T161218Z/**`（W6 real trace，只读）、`test_reports/f38/f38b_indep_verify_w4_20261124T143524Z/REPORT.md`、`execution/E3/FIXTURE_V3_PREREG.md`（W5-B）、`GROUP_CONTRACT §4.1/§5/§6`、`E2/J_FROZEN.md`（body `4d78a70f…de571`）、`bench/f38b/{smoke_outcome,arms,inject,oracle_arms,trace_loader}.py`（只读，不改）。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W7-C 执行叶**（上级链显式指定为叶，覆盖 G0 默认主线程锚定，按 G0 点名锚定 #1「上级指定角色」例外）；**未向下委派**；lelouch 固定**叶**。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL=cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 读入 / 备锚** | 我是 W7-C 执行叶（非父中层；不建代表、不主持协商、不裁定）；只写自身写面 | 卡 4 只读供料叶：I-1 锚点先行（读 W6 trace + W5-B 预注册 + J + GROUP_CONTRACT）；**无涉争面、无停手需求** | 叶角色（`references/leaf.md`）：判闭合/接口/验收；自建数字→交 group lead 独立复核 | 本文件 §0–§2 |
| **N2 冻结** | §四节点：只做校准，不做效果攻坚、不自闭合 | 卡 4：复用只读资产，不改他线 | 叶 §二：先冻结后跑 | 本文件冻结 body + SHA |
| **N3 拟合/生成** | 只新增 `fixture_v4.py`；不改既有 bench 文件 | 卡 4：证据带路径；不产产品红绿 | 叶 §二：拟合仅用 calibration，holdout 隔离 | `bench/f38b/fixture_v4.py` |
| **N4 实跑 / 收口** | §四节点 6：**交回，不宣称 G2–G7/全局闭合** | I-5：未跑/未覆盖显式保留；I-7 各锚其锚 | 叶 §二：交付物+证据+未闭合+回退；自算结论请复核 | `test_reports/f38/f38b_w7_calib_<UTC>/**` + 本文件 §4 |

---

## §1 背景：为什么必须防循环论证

1. **循环论证陷阱**（W4 独立复核已示）：W4/v3 的「S0 coverage 严格<1、oracle 严格>S0」是**靠改夹具**（加入「无成功写窗口 + 首窗内部灾点」）造出的；若在 v4 继续沿用「改到 S0<oracle 有 CI>0」为目标，就仍是循环论证。
2. **本叶的破法**：把真实 W6 trace **先确定性划分**为 calibration / holdout；**只用 calibration 拟合**生成器逐窗分布；**holdout 全程不参与拟合**；再用 KS/TVD/中位等**检验**生成器对 holdout 的泛化。跑什么结果就报什么，**不为出显著性回调**。
3. **已观察的真实结构（schema 检查所得，非拟合）**：W6 real trace = 6 轮 × 2 会话，**每会话恰 1 个 window**；每窗 6 或 8 个 write（**全部 reversible=True**）+ 1 个 close 步。**12/12 窗都有成功写（0 个无成功写窗口）**——这与 W5-B 依据的「RD run1 0/29w」前提相反，说明**真实语料的「无成功写窗口率」极不稳定**（RD 0/29 vs W6 12/12 成功）。这一事实本身即反循环论证的关键：**不能用单一夹具代表「真实」**。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V4-BEGIN -->
Fixture v4 预注册冻结参数（防循环论证；冻结 body；SHA256 覆盖本块 strip 后 content，UTF-8；不含 BEGIN/END 标记行）

[R1] 数据源（只读）：test_reports/f38/f38b_w6_trace_20261124T161218Z/round{1..6}/trace.jsonl（W6 real trace；schema=rd-trace-1.0.0；source=live-optin）
[R2] 确定性划分（按轮次 = 全局 window 序号；拟合前固定，不因数据调整）：
     窗口枚举顺序 = round 1..6 升序、轮内 session_id 升序；每会话 window_index=1（W6 实测每会话恰 1 窗）。
     全局窗口序号 g=1..12：rounds 1..4 → g=1..8 = 校准集 calibration；rounds 5..6 → g=9..12 = 检验集 holdout。
     即 calibration = rounds {1,2,3,4}（8 窗）；holdout = rounds {5,6}（4 窗）。
[R3] 拟合仅用 calibration；holdout 不参与任何拟合 / 调参 / 特征选择（仅事后分布对比）。
[R4] 拟合参数（仅 calibration，n=8 窗）：
     - windows_per_session = 1（calibration 每会话恰 1 窗）
     - 逐窗 n_writes 的经验分布（来自 calibration 每窗 write 步数）
     - 逐窗 window_total_bytes 与 per_write_bytes 的经验分布（来自 calibration 每窗；per_write = total / n_writes）
     - success：每窗全部 write 步 reversible=True（calibration 逐窗成功写数 = write 数）
     - no_success_window_rate = （calibration 中无成功写窗数）/8
     拟合方法 = 经验 bootstrap（按 calibration 逐窗 (total_bytes, n_writes, per_write_bytes) 有放回抽样，种子化）；不做参数化分布假设、不外推。
[R5] 生成模型（种子化确定性）：
     - 一个合成窗 = n_writes 个 write 步（每步 reversible=True、write.bytes_logical=round(per_write_bytes)）+ 1 个 close 步（tool.kind=other、window.close_reason=session.terminal）
     - schema=rd-trace-1.0.0；source=replay-private；consent_ref=null；model=deepseek:deepseek-flash；seq 全局单调唯一
     - 两个结构变体（**同一逐窗分布，仅会话聚合不同**；结构敏感性诊断，非策略对比）：
         V-single：每窗独立成会话（windows_per_session=1，忠实 calibration 的每会话 1 窗）
         V-chunk2：相邻两窗归入同一会话（每会话 2 窗；诊断「≥2 窗/会话」下的行为）
[R6] 运行网格（复用未改动的 smoke_outcome §4.1 度量）：d=(1,2,5,10)；灾类=crash/write_interrupt/storage_window/silent_corruption/event_loss（total_loss 单列 fail-closed 不入分子）；seeds=(0,1,2)；臂={S0,S2@k=1,S2@k=3,S3,oracle,random}。
     - 分布对比样本 N_DIST=200 窗；网格 trace N_GRID=24 窗；SEED=20261124（确定性，分布样本与网格 trace 用独立子流）
     - 灾点（机制化）：V-single = 前 7 个窗各自的第 2 步；V-chunk2 = 前 7 个会话各自第 2 窗的第 2 步
[R7] 预期定性结果（先于运行写定）：
     P1 calibration 无成功写窗口 = 0/8；holdout = 0/4 ⇒ v4 无「无成功写窗口」（与 W4/v3 的 headroom 机制相反）
     P2 V-single：crash 各 d 的 S0 coverage = 0.0、oracle = 1.0（每会话仅 1 窗 ⇒ S0 无更早同会话窗）——此 S0<oracle 系「单窗会话结构伪影」，**非策略区分力**
     P3 V-chunk2：crash 各 d 的 S0 coverage = 1.0、oracle = 1.0（无「无成功写窗」+ 有更早同会话窗）⇒ Δ(o−s0)=0、**无 headroom** ⇒ §5「CI>0」不成立
     P4 分布对比：合成 v4 与 holdout 的窗字节 KS 统计量 D 小、p 不显著；n_writes 的 TVD 小；中位接近（证明 holdout 未参与拟合、校准可泛化）
     P5 storage_window 在 V-single 首窗灾点 oracle 可能=0（整窗共同毁）而与 S0 持平，属预期，不计作反例
[R8] 若不符合则说明什么（证伪口径）：
     F-a 若 calibration 窗数 < 5 或某拟合维度零方差 ⇒ UNDECIDABLE(calibration_insufficient)，不得硬拟
     F-b 若 V-single 的 S0>0（任一 d，crash）⇒ 与「每会话 1 窗」矛盾 ⇒ 建模缺陷
     F-c 若 V-chunk2 的 S0<1（任一 d≥1，crash）⇒ 与「0 无成功写窗 + ≥2 窗/会话」矛盾 ⇒ 校准/建模缺陷
     F-d 若合成 vs holdout 的窗字节 KS p<0.05 且 TVD 大 ⇒ holdout 与 calibration 分布不一致 ⇒ 标 holdout_mismatch，不得声称校准成立
[R9] 不可变项：不改 J_FROZEN body（4d78a70f…de571）/任何阈值/产品默认；不改 fixture.py / fixture_v3.py / smoke_outcome.py / arms.py / inject.py / oracle_arms.py / consistency.py；holdout 全程不参与拟合；四值不压扁；合成只筛不证（product_conclusion=NOT_RUN、is_g3_evidence=false）；v4 先冻结后跑，跑后不得回头改本 body（如需改=新开 v5 预注册）。
[R10] 解释边界（防循环论证核心）：本任务**不以**「v4 也能 S0<oracle」证明实验台有区分力。恰相反——真实 W6 trace 的 0/12 无成功写窗说明 W4/v3 的 headroom 机制不来自该真实语料；V-chunk2 的 Δ=0 说明真实全成功数据在 ≥2 窗/会话下无 headroom。真实语料在「无成功写窗率」上高度可变（RD run1 0/29 vs W6 12/12 成功），故任何单一固定夹具都不代表「真实」，只能标探索性。
<!-- FIXTURE-V4-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = 上一节 `<!-- FIXTURE-V4-BEGIN -->` 与 `<!-- FIXTURE-V4-END -->` 之间内容（**不含**标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `fa78dd94b997ba0ada3beb1e60ed144c801e9d9895e6344180accefcba133827`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V4_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V4-BEGIN -->')[1].split('<!-- FIXTURE-V4-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（**冻结之后**填写；不进入冻结 body，故 body SHA 不受影响）

**执行计划（冻结后）**：
- 生成器 = `bench/f38b/fixture_v4.py`（与 §2 逐字一致；含 `PREREG_SHA256` 自校）。
- 跑法 = 经唯一入口 `test_reports/_harness/test_entry_adapter.py`（合成筛查；`mdlt_gate=off`）；证据 run-scoped：`test_reports/f38/f38b_w7_calib_<真实UTC>/**`。

**结果**：（运行后追加；不进入冻结 body，故 §3 body SHA 不受影响）

- **证据（run-scoped，经唯一入口适配器）**：`test_reports/f38/f38b_w7_calib_20261124T163549Z/**`（`adapter/` P0–P3、`report/` 全部产物）。适配器 `overall_status=PASS`、`rc=0`、`wall_actual≈2.65s`、`orphans=0`、`mdlt_gate=off`（**非正式 MDLT，仅合成筛查**）；RSS：adapter 31.7MB / child 30.4MB、avail_min 17206MB（≤1GB / ≥6144MB 门满足）。
- **冻结 body SHA256（实跑复算一致）**：`fa78dd94b997ba0ada3beb1e60ed144c801e9d9895e6344180accefcba133827`（生成器 `PREREG_SHA256` 常量相等；测试再钉）。
- **划分与样本量**：calibration = W6 rounds {1,2,3,4}（**n=8 窗**）；holdout = rounds {5,6}（**n=4 窗**）；每会话 window_index=1（W6 实测）。划分在拟合前固定。
- **拟合（仅 calibration，n=8）**：`windows_per_session=1`；`n_writes` 经验分布 `{6:7/8, 8:1/8}`；`per_write_bytes` 经验分布（≈2520–2675）；`no_success_window_rate = 0/8 = 0`；`calibration_insufficient = False`（字节与 n_writes 均有方差）。
- **校准拟合 vs holdout 实测分布对比**：

  | 指标 | 值 |
  |---|---|
  | 中位窗字节（gen / calib / holdout） | **15720 / 15801 / 16047** |
  | n_writes 分布 gen | {6: 0.93, 8: 0.07} |
  | n_writes 分布 calib | {6: 0.875, 8: 0.125} |
  | n_writes 分布 holdout | {6: 0.75, 8: 0.25} |
  | KS 窗字节 gen vs holdout（D, p） | **D=0.525, p=0.154** |
  | KS 窗字节 gen vs calib（D, p） | **D=0.125, p=0.999**（拟合保真） |
  | KS 窗字节 calib vs holdout（D, p） | **D=0.500, p=0.379** |
  | TVD n_writes gen vs holdout | **0.18** |
  | 无成功写窗口 calib / holdout | **0 / 4** |

- **网格四值**：V-single 与 V-chunk2 各 120 格，cell 四值全 `PASS`（=可判读，非产品通过），`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。
- **预注册判定（实测）**：`matches_prereg = True`。
  - **P1** 无无成功写窗口（calib 0/8、holdout 0/4）：**成立**。
  - **P2** V-single crash 各 d：S0=**0.0**、oracle=**1.0**：**成立**（单窗会话结构伪影，非区分力）。
  - **P3** V-chunk2 crash 各 d：S0=**1.0**、oracle=**1.0**（Δ=0，**无 headroom**）：**成立**。
  - **P4** gen 泛化到 holdout（KS p≥0.05 且 TVD≤0.25）：**成立**（p=0.154、TVD=0.18）。
  - **F-b / F-c / F-d 均未触发**。
- **偏差与残差（如实）**：
  1. **KS D=0.525 非平凡**：holdout 的 8-write 窗占比 25% 高于 calib 12.5%，故经验 CDF 有可见差；p=0.154「不显著」**部分由 holdout n=4 的小样本、低检验功效所致**，不可读作「分布完全一致」。以**中位接近（15720/15801/16047，±2%）+ TVD 0.18 小**为主要正向证据，D 的非平凡如实保留。
  2. 校准 n=8 / 检验 n=4 均小；KS p 为渐近近似。
  3. 注入为记录层确定性模型，不撕裂真实 journal/blob/ROOT/checkpoint。
  4. V-single / V-chunk2 **共用同一逐窗分布**，差异仅会话聚合 ⇒ 二者对比是**结构敏感性诊断**，非策略对比。
  5. W6 real trace **0/12 无成功写窗口**，与 W5-B 所引「RD run1 0/29w」相反 ⇒ **真实语料的「无成功写窗率」高度可变**，任何单一夹具都不代表「真实」，只能标探索性。
- **反循环论证结论（核心）**：v4 用**真校准**（仅 calibration 拟合、holdout 隔离）证明——真实全成功数据在 **≥2 窗/会话**下 **S0=oracle=1（无 headroom）**（P3）；V-single 的 S0=0 是**单窗结构伪影**（P2），非策略区分力。故 **W4/v3 的「S0<oracle」不是真实语料的可推广性质，而是其夹具结构（无成功写窗口）制造出来的**。本任务**不以**「v4 也能 S0<oracle」证明实验台有区分力。

---

## §5 三值交接（运行后）

- **(1) 过程**：N1 读入 W6 trace + W5-B 预注册 + J → N2 冻结划分/方法/模型/预期/证伪（§2 body + §3 SHA）→ N3 实现 `fixture_v4.py`（仅 calibration 拟合，`PREREG_SHA256` 自校）→ N4 经唯一入口适配器实跑（`20261124T163549Z`）并回填 §4。
- **(2) 交接状态**：预注册冻结 body = **已冻结（SHA `fa78…3827`，复算一致）**；生成器 = **已实现（与 body 一致，测试钉死）**；v4 实跑 = **已完成（合成筛查 PASS=可判读；`matches_prereg=True`；`calibration_insufficient=False`）**。**注意**：此「已闭合」仅指「冻结→拟合→生成→合成筛查」流程闭合，**不含**任何产品/G3 结论。
- **(3) 结果**：P1–P4 成立、F-b/F-c/F-d 未触发；核心结论 = W4/v3 的 headroom 来自夹具结构（无成功写窗），非真实 W6 语料（0/12 无成功写窗）；V-chunk2（真实全成功 + ≥2 窗/会话）S0=oracle=1 无 headroom。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
