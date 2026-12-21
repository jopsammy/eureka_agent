# G3 终判 W23（CC-1 共同画布 real S2 写步；real vs fake 同画布同灾点同相位；fake v6.7）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**PASS**；**G3 候选通过=True**
> 共同画布：real S2 写步稠密 canvas（n=66 步/7 窗/4 会话；leaf n=84 含 baseline_prior）。证据：test_reports/f38/f38b_w23_g3_20261125T164633Z/w23_g3_judgement.json

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1(holdout38, unchanged): n_writes KS D=0.0964, 3-bin TVD=0.0741 ⇒ PASS |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **PASS** | CB-1(CC-1 共同画布) |Δ|≤0.10: S2 |Δ|=0.0000(PASS), S3 |Δ|=0.0606(PASS) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.7, unchanged) |

## ③ CB-1（共同画布；|Δ_fake−Δ_real|≤0.10）

| 臂 | fake Δ | real Δ | |Δ| | pass |
|---|---|---|---|---|
| S2 | 0.7273 | 0.7273 | **0.0000** | True |
| S3 | 0.5606 | 0.6212 | **0.0606** | True |

## B 表：real vs fake 逐臂逐 d coverage（点/Wilson；同画布同灾点同相位）

| 臂 | side | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|---|
| oracle | real | 0.9091/0.8155 | 0.9091/0.8155 | 0.9394/0.8543 | 0.9394/0.8543 |
| oracle | fake | 0.9091/0.8155 | 0.9091/0.8155 | 0.9394/0.8543 | 0.9394/0.8543 |
| random | real | 0.8636/0.7607 | 0.8636/0.7607 | 0.9242/0.8346 | 0.9242/0.8346 |
| random | fake | 0.8636/0.7607 | 0.8636/0.7607 | 0.9242/0.8346 | 0.9242/0.8346 |
| S0 | real | 0.1818/0.1072 | 0.1818/0.1072 | 0.6364/0.5158 | 0.6364/0.5158 |
| S0 | fake | 0.1818/0.1072 | 0.1818/0.1072 | 0.6364/0.5158 | 0.6364/0.5158 |
| S2 | real | 0.9091/0.8155 | 0.9091/0.8155 | 0.9394/0.8543 | 0.9394/0.8543 |
| S2 | fake | 0.9091/0.8155 | 0.9091/0.8155 | 0.9394/0.8543 | 0.9394/0.8543 |
| S3 | real | 0.803/0.6916 | 0.803/0.6916 | 0.8636/0.7607 | 0.8636/0.7607 |
| S3 | fake | 0.7424/0.6257 | 0.7424/0.6257 | 0.9091/0.8155 | 0.9091/0.8155 |

## ① 分布 / ② 排序 / ④ / 有效性复算（应不变）

- ① nw KS=0.0964 / 3-bin=0.0741（v6.7 dist，不变）⇒ PASS
- ② real(共同画布){S0:0.1818,S2:0.9091,S3:0.8030} vs fake{S0:0.1818,S2:0.9091,S3:0.7424} ⇒ PASS
- ④ 6/6 fail-closed aligned (v6.7, unchanged)；有效性 **PASS**（W17-B 应不变）

## ✅ G3 候选通过（≠产品可用/九成；claim 仍 model-conditional）

### 阶段 4 就绪清单（stage4_ready=True）
- q 现状：S4 (q>τ) 条件外 / UNDECIDABLE（estimate_q 无 H/标签/成熟/删失/消费者）
- 阶段4 所需数据：["q 标签 (disaster in (t,t+H])", "成熟", "删失", "漂移", "H 冻结", "calibration split"]
- 第一代臂集：S0/S1/S2/S3；S4 条件外；S5 后置
- 停止规则：S-R1..S-R6（J_FROZEN 只读）
- 新采集：q 标签注灾/长程 trace + maturity + censoring；H 冻结；批次按注灾×H×seed

## 卡点排序

- distribution=PASS → ranking=PASS → effect=PASS → failure_mode=PASS

## 残差

- CC-1 共同画布: real vs fake 同画布同灾点同§4.1；S2 dense 恒等(Δ0)，S3 real({1: 1, 2: 7, 3: 2, 4: 2, 5: 1}) vs v6.7({1: 3, 2: 6, 3: 3, 4: 3, 5: 1}) 密度近 ⇒ CB-1 S3 |Δ|=0.0606 ≤0.10.
- 共同画布重建 n=%d（leaf n=84 含 baseline_prior 未在 dirs）；CB-1 robust <0.10.
- ① v6.7 dist holdout38 PASS（不变）; ② 序 S2>S3>S0; ④ 6/6; validity W17-B PASS（应不变）.

