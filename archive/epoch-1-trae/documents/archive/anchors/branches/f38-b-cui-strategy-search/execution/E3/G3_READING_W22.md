# G3 终判 W22（SPLIT_V8 calib41/holdout38, current protocol W14+W18；fake v6.7）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；**G3 候选通过=False**
> 参照总体(§4.4.3)=当前协议 W14+W18（79 窗）；证据：test_reports/f38/f38b_w22_g3_20261125T164321Z/w22_g3_judgement.json

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1(holdout38, current protocol): n_writes KS D=0.0964, 3-bin TVD=0.0741, exact12=0.2081(诊断) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | CB-1 |Δ|≤0.10: S2 |Δ|=0.3205(FAIL), S3 |Δ|=0.1708(FAIL) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.7) |

## ③ CB-1（|Δ_fake−Δ_real|≤0.10）

| 臂 | fake Δ | real Δ | |Δ| | pass |
|---|---|---|---|---|
| S2 | 0.4660 | 0.7865 | **0.3205** | False |
| S3 | 0.4125 | 0.5833 | **0.1708** | False |

## ③ FAIL 三分类判定

- 双向 fidelity：**fit True（|Δ|=0.0083）** / **gen True（|Δ|=0.0166）**
- calib/holdout/gen 空窗率：0.561 / 0.553 / 0.569
- **判定：参照总体定义仍有问题: 双向 fidelity 均 PASS(fit .0083/gen .0166, SPLIT_V8 已去混杂) ⇒ 非生成器能力、非数据不足; 但 real coverage 在 S2 写步稠密 canvas(n=84/29, 灾点在写步)测得 vs fake 参数化 canvas(current protocol 79 窗, 空窗.56, 小窗, uniform-step fault) ⇒ coverage 估计器 canvas/灾点结构未对齐 ⇒ emergent S2 .571/S3 .518 ≪ real .893/.690**
- canvas 结构差：real=S2 write-step dense (n=84/29) vs fake=uniform-step param canvas (79 win, empty .56, small)
- 逐维残差：S2 |Δ|=0.3205、S3 |Δ|=0.1708；**未调参/回填**

### 后续选项（含成本）

- **离线波·对齐灾点canvas**（低（1 次离线运行，无采集））：fake canvas 灾点改为写步(S2 write-step dense)+参数化，使估计器同结构；仍 emergent 不 fit
- **估计算子统一**（中（离线复算，无采集））：real/fake coverage 统一为同一 canvas 定义（S2 写步 canvas n=84/29），消除结构差
- **采集批·稠密写步窗**（高（采集 1–2 轮，每臂 5/5 私实例））：补采 current-protocol S2/S3 写步稠密窗，real 与 fake 同结构对齐

## ① 分布 / ② 排序 / ④ / 有效性

- ① nw KS=0.0964、3-bin TVD=0.0741、exact12=0.2081(诊断) ⇒ PASS
- ② real={S0:0.1064,S2:0.8929,S3:0.6897} vs fake={S0:0.1054,S2:0.5714,S3:0.5179} ⇒ PASS
- ④ 6/6 fail-closed aligned (v6.7)
- 有效性 **PASS**：oracle>random Δ=0.095745 CI=[0.042553, 0.159574]；oracle>S0 Δ=0.723404 CI=[0.638298, 0.808511]

## 卡点排序

- distribution=PASS → ranking=PASS → failure_mode=PASS → effect=FAIL

## 残差

- ③ FAIL both S2/S3: 三分类=参照总体定义仍有问题（双向 fidelity PASS → 非生成器/非数据；real S2 写步稠密 canvas vs fake uniform-step 参数化 canvas ⇒ 估计器结构未对齐）。
- ① nw KS=0.0964 / 3bin=0.0741（n_writes 代理；cost/tools per-window 未落盘）.
- ② real holdout38 vs fake v6.7 序 S2>S3>S0 一致; τ PASS.
- ④ 6/6 fail-closed; validity W17-B PASS.

