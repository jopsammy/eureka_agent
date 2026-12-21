# f38-b W27 · 独立复核报告（独立复核叶 · S3 |Δ| 突破真实性/非退化核查）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`execution/E3/G3_READING_W27.md`、`test_reports/f38/f38b_w27_g3_20261125T175418Z/w27_g3_judge.json`、`f38b_w27_calib_20261125T175210Z/report/summary.json`、`execution/E3/FAULT_DENSITY_RULE.md`、`E3/FIXTURE_V6.9_PREREG.md`、`bench/f38b/fixture_v6_9.py`、`bench/f38b/consistency.py`（`run_w27_g3`）、`GROUP_CONTRACT §4.4.2/§4.4.4`、`E2/J_FROZEN.md`。
> **写面**：本文件（唯一）。未改 `.trae/**`/`modules/**`/`public/**`/`current-note.md`；未启实例、未碰共享核/桥、未调用 `question`。（`_fixture_repro/` 为我独立复跑 fixture_v6_9 的自证据目录，未覆盖他 run。）
> **claim 上限**：只判本突破；不构成产品/九成/causal。
> **生成时间（UTC）**：2026-11-25T17:55:32Z

---

## §0 召回记录（每节点点名；未点名=未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读+只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口/验收；自算≠独立验证⇒从零复算 | 本文件头+§1 |
| N2 独立性/规则 | 只读复算，不自闭合 | 证据带路径 | 读 run_w27_g3 + fixture_v6_9 | §2 / §3 |
| N3 复跑/数字 | 给判据与三值，不裁 | 逐条判据；结构不一致处标"限定" | 独立重跑 fixture_v6_9 + 自写 Wilson | §4 / §5 |
| N4 收口 | 交回，不宣称 G2–G7 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §6 |

---

## §1 判定速览

- **S3 ③ PASS：成立但需强限定。** real 与 fake **独立数据**（非 W23 同义反复），且我**独立重跑 fixture_v6_9 复现** 0.6871/163/Δ0.002583；fault-density 确是 v6.8→v6.9 跳变的根因。**但**它是**单一均值、n 与画布结构不一致（real n=55 / fake n=163，fake 56 窗均 2.91 写/窗 vs real 11 窗均 7.64）、Wilson CI 大幅重叠**的单点对照，非分布统计检验。
- **G3 总体 = UNDECIDABLE（非 PASS）**；S3 是唯一 PASS 臂，S2k3 UNDECIDABLE(holdout_real=0)，dense S2k1 NOT_APPLICABLE。**执行组自身也未宣称 G3 PASS**。
- **只改故障密度：成立**；**未用 holdout 拟合：成立**（但 S3 real 为全语料 n=55，非 holdout）。
- **外部 `consistency.py` mtime 17:54:14 改动不影响本判定数字**（数字可从 w27_calib 17:52 + w25 JSON + 我独立重跑复现）。

---

## §2 Q1｜S3 的 real 与 fake 是否用**独立** checkpoint 集合 — **独立（成立）**

- 代码（`consistency.py::run_w27_g3`）：
  - **real S3** `:5975 real_s3 = w25["arms_real"]["S3"]["coverage"]["1"]["point"]=0.6909`，`real_s3_n=55`（来自**真实** W25 arms）。
  - **fake S3** `:5967-5968 v69_s3 = w27["emergent_coverage"]["S3"]["1"]=0.687117…`（来自 v6.9 在 **合成 canvas** 上的 emergent；`fixture_v6_9.py:187-194`：`canvas = F66.sample_canvas(...)` + `s3_recs = F68.s3_checkpoints_v68(canvas, Random(SEED+2))` + `coverage_for(s3_recs, faults, d)`）。
  - `real_s3_w27 = w27["real_coverage"]["S3"]=0.6897`（v6.9 跑的 real 侧，仍为真实）。
- ⇒ **real（真 trace）与 fake（合成 canvas）是不同对象/不同数据**；**不是 W23 那种"同一 safe 集合对象传给双方"**。`anti_degradation` 声明与代码一致。**三值：独立（成立）。**

---

## §3 Q2/Q3/Q4

**Q2｜故障密度是否对双方一致 — 规则一致，但画布写密度不同（结构不一致）。**
- 规则：real = 每 `tool_event` 写步 1 个 disaster、全相位（`FAULT_DENSITY_RULE §2`；`consistency.py` disaster=`decision_event=="tool_event"`）。fake v6.9 = `fixture_v6_9.py:148 faults_per_step(canvas)`「非空窗每一步 1 点、全相位」。⇒ **注入 mode/相位/§4.1 同一条规则**。
- **但**：fake canvas 写密度 = `{1:21,2:7,3:12,4:8,6:7,18:1}`（56 窗 / 163 步，均 **2.91 写/窗**）；real 参考 = `{2:1,4:1,6:6,12:2,18:1}`（11 窗 / 84 试，均 **7.64 写/窗**）。⇒ **每窗写数分布不同**（fake 大量短窗、real 少数长窗）。**三值：规则一致；画布结构不一致。**

**Q3｜是否只改了故障密度 — 只改故障密度（成立）。**
- `fixture_v6_9.py:188 faults = faults_per_step(canvas)  # <-- ONLY change`；`S3` 用 `F68.s3_checkpoints_v68`（v6.8 机制，`:190`）；canvas 仍 `F66.sample_canvas`（同参/同 seed）；估计器 `F64.coverage_for`、CB-1(0.10)/CB-2、①②④门均未动（`FIXTURE_V6.9_PREREG [S4][S10]`）。W27 判定侧 `run_w27_g3` 用固定阈值（无放宽）。**三值：只改故障密度（成立）。**

**Q4｜是否用了 holdout 拟合 — 未用（成立，附 caveat）。**
- `fixture_v6_9.py:224 "holdout_in_param_estimation": False`；canvas 参数从 SPLIT_V8 **calib**(41) 估计，holdout(38) 仅用于 fidelity 检查（`three_way_canvas.holdout`）；`[S3]/[S10]` 明确"holdout 不入拟合 / 不以覆盖率为目标"。
- **caveat**：S3 real 侧 = W25 **全语料 arms_real**（n=55），**非 holdout-restricted**；故 ③ S3 不是严格的 holdout 泛化检验，而是"calib-派生 fake vs 全语料真值"。**三值：未用 holdout 拟合（成立）；③ 非 holdout 泛化（限定）。**

---

## §4 Q5｜数字复算 — **一致（我独立重跑复现）**

我**未依赖执行组脚本**，直接运行 `python fixture_v6_9.py`（离线、确定性、seed 固定）到自证据目录 `_fixture_repro/`，复现：

| 量 | 执行组(w27 calib) | 我独立重跑 | 一致 |
|---|---|---|---|
| fake_n_faults | 163 | **163** | ✔ |
| fake_per_window_hist | {1:21,2:7,3:12,4:8,6:7,18:1} | **同** | ✔ |
| emergent S3 d1 | 0.6871165644 | **0.6871165644** | ✔ |
| emergent S2 d1 | 0.7607361963 | **0.7607361963** | ✔ |
| Δ S3 (vs real 0.6897) | 0.002583 | **0.002583** | ✔ |
| Δ S2dense (vs real 0.8929) | 0.132164 | **0.132164** | ✔ |

自写 Wilson（z=1.959964）d=1：

| 侧 | k/n | point | Wilson LB |
|---|---|---|---|
| S3 real(W25) | 38/55 | 0.6909 | **0.5597** |
| S3 fake(v6.9) | 112/163 | 0.6871 | **0.6123** |

点差 |Δ| = |0.6909−0.6871| = **0.0038**（W25 real）/ **0.0026**（W27 real 0.6897）——与声明一致。**但两 Wilson CI 大幅重叠**（real[0.56,0.80] vs fake[0.61,0.76]），|Δ|=0.0038 **在噪声内**，CB-1(点 |Δ|≤0.10) 是粗阈值、非 CI 检验。

**fake 163 vs real 84 是否解释：** fake=163 点/56 窗（均 2.91/窗）；real=84 点/11 窗（均 7.64/窗）。**差异由"窗数(56 vs 11) + 每窗写数分布不同"共同造成**，非单一"窗数缩放"⇒ **口径对齐在 mode(每步1点)，但画布写密度未对齐**。coverage 为按点均值（n 不直接偏置均值），但**结构与 n 均不同**，故两均值近似为"不同总体的单点巧合"风险，非"匹配等价"。**三值：数字一致（复现）；结构/n 不一致（限定）。**

---

## §5 Q6｜这个 PASS 可采信吗 + S2k3 是否阻断

**判断：S3 ③ PASS 是"真突破但不等于 G3 PASS"，需强限定。**
- **可采信的部分**：① real/fake **独立**（非 W23 退化）；② 我**独立复现** 0.6871/163/Δ0.002583；③ **fault-density 对齐确为 v6.8(0.536)→v6.9(0.687) 跳变的根因**（只改此一处，跳变复现）——这是真实的机制信号：把 fake 故障注入对齐到 real 的"每写步 1 点"后，emergent S3 coverage 落到 real 附近。
- **须限定的部分**：① 它是 **单一均值、n 与画布结构不一致**（real n=55/11窗 vs fake n=163/56窗；写密度 7.64 vs 2.91）、**Wilson CI 大幅重叠**的单点对照；② CB-1 只是粗点阈值 |Δ|≤0.10；③ S3 是**唯一** PASS 臂（S2k3 UNDECIDABLE、dense NOT_APPLICABLE）；④ **G3 总体仍 UNDECIDABLE（非 PASS）**。
- **诚实措辞（建议）**：
  > "S3 决策依赖臂在 v6.9（仅对齐故障密度=每写步1点）下，fake emergent coverage d1=0.687 与 real 0.690 点差 |Δ|=0.0026–0.0038 ≤ CB-1 0.10 ⇒ **S3 子判定 PASS（限定）**：real/fake 独立、可复现、fault-density 为根因；**但为不同画布结构/不同 n 的单一均值对照，差异在 Wilson 噪声内，非等价性证明**。**G3 总体不因此 PASS**（S2k3 holdout_real=0 ⇒ UNDECIDABLE；dense S2k1 NOT_APPLICABLE），仍为 **UNDECIDABLE**。"

**S2k3 UNDECIDABLE(holdout_real=0) 是否阻断 G3 — 应阻断"G3=PASS"。**
- 严格 CB-2 把 S2k3 列为决策依赖臂；其 holdout 真实点=0 ⇒ 不可判。按 §7「四值不压扁；UNDECIDABLE 不得写 PASS」与 `run_w27_g3:5992-5997`（s3_pass & s2k3 UNDECIDABLE ⇒ eff_status=UNDECIDABLE），**effect 维应 UNDECIDABLE，G3 不得 PASS**——执行组已如此处理（G3=UNDECIDABLE），**方向正确、应维持**。
- **建议**：**维持 G3=UNDECIDABLE，不采 Option B 的"S3-only ⇒ G3 通过"作为真 G3 PASS**；优先 **Option A**（≤1 批补采 S2k3 holdout 窗使 S2k3 可判）后再判。若人类坚持 Option B，必须标注为 **"S3-only 限定 gate"**（明确：③ 仅 S3；S2k3 holdout 数据缺不作闭合；dense NOT_APPLICABLE；①④validity 沿用 holdout/他跑），**不得表述为完整 G3 PASS**，且 claim 仍封顶 `model-conditional`。

---

## §6 外部 `consistency.py` 改动是否影响本判定

- `consistency.py` mtime **17:54:14**（342607B；W23 时 281564B ⇒ 期间大幅增长），W27 g3 run **17:54:18**（`run_meta.duration_s=0.002`）。
- **本判定的数字不依赖该改动**：fake emergent S3 来自 `f38b_w27_calib_20261125T175210Z`（17:52，**早于**17:54:14）的 fixture_v6_9 输出；real S3 来自 `f38b_w25_g3`（17:34）。`run_w27_g3` 只是**读这些 JSON 的 reducer**（`:5963-5988`），且我**已用 fixture_v6_9 独立重跑复现** 0.6871/163/Δ（不经过 consistency.py 的 W27 reducer）。
- **结论**：外部改动**不影响** S3 |Δ| 判定的数字与结论。**但属流程风险**：一个 342KB 共享估计器在 g3 run 前 4s 被（可能他支线）编辑——建议 W27 判定以 JSON 证据 + 独立 fixture 复跑为准，并对 consistency.py 的并发写面做隔离/留痕。

---

## §7 三值交接

- **(1) 过程**：N1 读入（G3_READING_W27/w27 judge/w27 calib/FAULT_DENSITY_RULE/v6.9 prereg/fixture_v6_9/run_w27_g3）→ N2 核 real/fake 来源（独立）+ 核 fault-density 规则 + 核 v6.9 唯一改动 + 核 holdout 拟合 → N3 独立重跑 fixture_v6_9 复现 0.6871/163/Δ + 自写 Wilson → N4 成文。
- **(2) 交接状态**：**S3 ③ PASS=成立但需强限定**（独立、可复现、fault-density 为根因；但单点/噪声内/结构 n 不一致/唯一 PASS 臂）；**G3 总体=UNDECIDABLE（非 PASS，执行组已如此，应维持）**；S2k3 UNDECIDABLE 应阻断 G3=PASS。Q1 独立成立；Q2 规则一致/结构不一致；Q3 只改故障密度成立；Q4 未用 holdout 拟合（③非 holdout 泛化）；Q5 数字一致（结构 n 不一致）。**本叶不宣称 G2–G7/全局闭合。**
- **(3) 结果**：见 §1–§6。报告唯一写面=本文件。
