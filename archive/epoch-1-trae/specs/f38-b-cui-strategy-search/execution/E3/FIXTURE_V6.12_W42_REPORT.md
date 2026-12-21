# f38-b · FIXTURE_V6.12 / S2@k3 短窗 emit 修复报告（W42-A）

> **角色**：W42-A 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W41 fake_s2k3_emit + real V9-holdout），无涉争/停手 | 叶 ref：判闭合/接口 | 本文件 §1–§3 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | FIXTURE_V6.12_PREREG.md（body SHA `96513427…2310b`） |
| N3 生成/跑 | 叶：只新建 fixture_v6_12 | 卡4：不产产品红绿 | 叶 §二：只改短窗 emit、coverage 涌现 | bench/f38b/fixture_v6_12.py；adapter PASS |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 本报告 |

## §1 一句话状态

v6.12 **只改 fake S2@k3 每窗 emit 规则**（短窗也 emit ≥1：`m=max(1,ceil(n/3))`，等分块中心）；**S2 dense / S3(v6.8) / 故障密度(v6.9) / canvas 窗长(v6.11) / 估计器 / 阈值 / CB-1/CB-2 未改**；coverage **涌现、未拟合**。**同画布 |Δ|（real V9-holdout，consistency 快照 _w16_cov）前 .6471 → 后 .0000 ⇒ ≤0.10 PASS**。

## §2 FIXTURE_V6.12 + 短窗 emit 规则 + real 短窗证据
- **body SHA256**：`96513427eb31022603abffe9188ed129697bec1a7989968ff67d89658c72310b`（supersede v6.11 `8aabfb24…55018`；任务所引 `a3dbdb7f` 实为 v6.9，已作历史链保留）。
- **短窗 emit 规则**：每窗 `m = max(1, ceil(n_writes/3))`，落点 = 等分块中心 `local ordinal round((j-0.5)*n/m)`（j=1..m，clamp[1,n]、去重）→ 每非空窗 **≥1 点且首步有覆盖**。取代 v6.10/6.11「每 3 步、短窗<3 打 0 点」。
- **real 短窗行为证据**（只读实测 real V9-holdout 33 窗）：非空窗 n_writes `{1:2, 2:12, 4:2}`；real S2k3 每窗 checkpoint 落在 **每一步**（`n=1→[1]`、`n=2→[1,2]`、`n=4→[1,2,3,4]`）——**real 短窗确有 checkpoint（且首步必有）**；旧 fake「短窗 0 点」与之相悖。

## §3 S2k3 同画布 |Δ| 重算（同画布/同每写步密度/同 §4.1；consistency 快照只读）

| 项 | 值 |
|---|---|
| 画布 | real V9-holdout S2k3 窗（**33 窗 / 34 灾点**） |
| real cov d1 | **0.7059**（real_cps=34） |
| fake v6.11（every-3rd，短窗 0 点） | **0.0588**（f611_cps=**2**）→ \|Δ\|=.6471 **FAIL** |
| **fake v6.12（max(1,ceil(n/3)) 块中心）** | **0.7059**（f612_cps=**18**）→ **\|Δ\|=.0000 PASS** |

- 估计器 = `consistency_snapshot.py`（`bench/f38b/consistency.py` 只读副本，sha `72878383…38467`）的 `_w16_cov(d=1)`；**未改原件**。
- **前 .6471 → 后 .0000（≤0.10）**。由于 fake v6.12 每非空窗 ≥1 点且覆盖首步，与 real（每步有点）在「首步故障需前窗覆盖」这一 binding 约束上结构一致 ⇒ 覆盖一致，非拟合。
- 补充（生成 canvas，非同画布）：gen-canvas S2k3 d1=0.826（vs ref .7241，\|Δ\|.102；窗长更长，供参考，非本波交付判据）。

## §4 S3 / 故障密度 / 估计器未变确认 + 证据 + 四值
- **回归（机制未改）**：S3 d1=0.6878、S2 dense d1=0.8923（与 v6.11 逐位一致）；故障密度=每写步（v6.9，34→362 计数随画布而定，机制不变）；估计器公式/CB-1/CB-2/①②④门**不变**；代码逐字复用 v6.11，唯一差异 = S2@k3 emit 规则。
- **证据（唯一入口适配器）**：`test_reports/f38/f38b_w42_calib_20261126T161957Z/**`：`report/`(summary+arms_emergent) + `adapter/`(PASS rc=0 wall≈1.65s) + `consistency_snapshot.py`(只读副本) + `fake_s2k3_emit_v612.py` + `s2k3_same_canvas_v612.json`。
- **四值**：gen-canvas grid cell 全 PASS（可判读）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。
- **测试**：`bench/f38b/fixture_v6_12.py` + `tests/test_f38b_fixture_v6_12.py`（12）；f38b 套件 **238 passed**。
- **红线**：J_FROZEN（E2 mtime 11/24）未触碰；`consistency.py` 原件未改（mtime 1:54:14 为他支线既有改动；本叶仅复制只读副本）；fixture v1–v6.11 / smoke_outcome / arms / inject / oracle_arms / cui 未改。

## §5 结论 / 残差
- **任务达成**：只改 S2@k3 短窗 emit（max(1,ceil(n/3))，块中心）；同画布 |Δ| **.6471 → .0000（PASS ≤0.10）**；S2 dense / S3 / 故障密度 / 估计器未变。
- **残差**：gen-canvas S2k3=0.826（非同画布，仅参考）；同画布 real 短窗实测为「每步有点（dense）」，本规则用「≥1+块中心」在覆盖上等价（首步 binding），未改 real 口径。
- **诚实点**：本结果不证明 G3/策略/九成/causal；同画布 |Δ| 用 consistency 快照 `_w16_cov` 复算，coverage 涌现、未按覆盖率调参、未用 holdout 拟合。
