# G3 离线补算 W25（real step traces 既有+W25新臂；③ 决策依赖臂）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；候选通过=False
> 证据：test_reports/f38/f38b_w25_g3_20261125T173424Z/w25_g3_recompute.json

## B · holdout38 对账（real step-level）

| 臂 | holdout | 有real | 缺 |
|---|---|---|---|
| S0 | 10 | 5 | 5 |
| S2k1 | 11 | 5 | 6 |
| S2k3 | 11 | 0 | 11 |
| S3 | 17 | 7 | 10 |

> W25-A 新增臂（s2k3_1..5/s3_n1..3）在全新 session（0 命中 split/holdout），扩展真实语料但未填 holdout38

## B · 6 臂 coverage@loss（real 语料；点/Wilson，k/n）

| 臂 | d=1 | d=2 | d=5 | d=10 | n |
|---|---|---|---|---|---|
| oracle | 0.8242/0.7623(k=150,n=182) | 0.8462/0.7866(k=154,n=182) | 0.8736/0.8175(k=159,n=182) | 0.8736/0.8175(k=159,n=182) | 182 |
| random | 0.7143/0.6448(k=130,n=182) | 0.7637/0.697(k=139,n=182) | 0.8187/0.7563(k=149,n=182) | 0.8187/0.7563(k=149,n=182) | 182 |
| S0(window_close) | 0.1538/-/n=182 | 182 |
| S2k1 | 0.875/0.8111(k=126,n=144) | 0.8889/0.8271(k=128,n=144) | 0.9097/0.8517(k=131,n=144) | 0.9097/0.8517(k=131,n=144) | 144 |
| S2k3 | 0.6316/0.4728(k=24,n=38) | 0.6842/0.5254(k=26,n=38) | 0.7368/0.5799(k=28,n=38) | 0.7368/0.5799(k=28,n=38) | 38 |
| S3 | 0.6909/0.5597(k=38,n=55) | 0.7091/0.5786(k=39,n=55) | 0.7091/0.5786(k=39,n=55) | 0.7091/0.5786(k=39,n=55) | 55 |

## C · ③ 决策依赖臂（CB-2）

- **S3**：real subset d1=0.6909 (n=55) / W22(34窗) d1=0.6897 / fake v6.7 d1=0.5179 ⇒ CB-1 subset=0.1730, W22=0.1718（横跨0.10=False）
- **S2k3**：real d1=0.6316 (n=38) / fake d1=0.5714 ⇒ CB-1=0.0602；holdout real=0（需补采集）
- dense **S2k1 = NOT_APPLICABLE(canvas_determined)**（CB-2）。
- 防退化：real(safe=counted∧verified) vs fake(v6.7 emergent) distinct; independent checkpoints

## D · 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1 holdout38: n_writes KS D=0.0964, 3-bin TVD=0.0741 ⇒ PASS |
| ranking | **PASS** | real S2k1>S3>=S2k3>S0 方向一致 |
| effect | **FAIL** | CB-2 决策依赖臂：S3 CB-1=0.1730(subset n=55)≈0.1718(W22 34窗) 一致 >0.10 ⇒ FAIL；S2k3 CB-1=0.0602⇒PASS；dense S2k1=NOT_APPLICABLE(canvas_determined) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.7, B2) |

- 有效性 **PASS**：oracle>random strict=True (Δ=0.1099 CI=[0.065934, 0.159341]); oracle>S0 strict=True (S0 window_close cov=0.1538 n=182)

## 残差 / 精确缺口

- ③ 决策依赖臂 S3 CB-1 口径敏感：subset(n=55)=0.1730 vs W22(34窗)=0.1718，横跨 0.10 ⇒ 需 frozen complete real step-level set 认证。
- holdout38 仍欠覆盖（S0 5/10,S2k1 5/11,S2k3 0/11,S3 7/17）；W25 新臂在全新 session 未填 holdout。
- S2k3 holdout real=0；dense S2k1=NOT_APPLICABLE(canvas_determined)。
- validity oracle>random 严格(Δ=0.1099)但 S0 window_close n_limited。

