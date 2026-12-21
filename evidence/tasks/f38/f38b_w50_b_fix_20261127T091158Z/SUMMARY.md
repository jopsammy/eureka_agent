# W50-b 价值加权三档策略对照 — summary
status=**completed** elapsed_s=4.01 wall_ok=True | cap: model-conditional (declared crash model / hazard); no real-world / product / causal claim; not closed

## 器械自检（REPRO：q_weighted v=const S3·rc·high·k1·d1 ≈ W48 .5302）
- measured=0.5302 ref=0.5302 delta=0.0 tol=±0.02 ok=**True**

## 预算逐格核对
- 格数=72，不匹配=0 
- S3|high|const|k1: uniform=8 spacing=8 value=8 qweighted=8 floor1=8 full=8 match=True
- S3|high|bytes|k1: uniform=8 spacing=8 value=8 qweighted=8 floor1=8 full=8 match=True
- S3|high|graded|k1: uniform=8 spacing=8 value=8 qweighted=8 floor1=8 full=8 match=True

## 关键格 S3 · risk_conditioned · high · k=1
（event = W48口径 事件级点估计/WilsonLB；sU/sQ = step-level uniform/q 口径）
### v=const
- d=1:
  - uniform        event 0.3960/0.3505 | sU 0.3483 | sQ 0.4017 | E[V_lost]q 2.131
  - q_weighted     event 0.5302/0.4826 | sU 0.4210 | sQ 0.5388 | E[V_lost]q 2.356
  - spacing        event 0.4966/0.4492 | sU 0.4210 | sQ 0.5140 | E[V_lost]q 2.567
  - value_oracle   event 0.4966/0.4492 | sU 0.4210 | sQ 0.5140 | E[V_lost]q 2.567
  - full_oracle    event 0.6007/0.5533 | sU 0.4210 | sQ 0.6018 | E[V_lost]q 1.565
- d=3:
  - uniform        event 0.8356/0.7973 | sU 0.7860 | sQ 0.8381 | E[V_lost]q 2.131
  - q_weighted     event 0.7920/0.7507 | sU 0.7368 | sQ 0.8132 | E[V_lost]q 2.356
  - spacing        event 0.8758/0.8410 | sU 0.8947 | sQ 0.8868 | E[V_lost]q 1.900
  - value_oracle   event 0.8758/0.8410 | sU 0.8947 | sQ 0.8868 | E[V_lost]q 1.900
  - full_oracle    event 0.9429/0.9166 | sU 0.8947 | sQ 0.9519 | E[V_lost]q 1.682
- d=6:
  - uniform        event 0.9799/0.9615 | sU 0.9588 | sQ 0.9688 | E[V_lost]q 2.131
  - q_weighted     event 0.8758/0.8410 | sU 0.8947 | sQ 0.8868 | E[V_lost]q 2.356
  - spacing        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.175
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.175
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.175
- d=12:
  - uniform        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.131
  - q_weighted     event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.356
  - spacing        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.567
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.567
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 1.803
### v=bytes
- d=1:
  - uniform        event 0.1812/0.1474 | sU 0.1903 | sQ 0.1858 | E[V_lost]q 2.236
  - q_weighted     event 0.2617/0.2221 | sU 0.2105 | sQ 0.2706 | E[V_lost]q 1.779
  - spacing        event 0.2047/0.1690 | sU 0.2105 | sQ 0.2342 | E[V_lost]q 2.757
  - value_oracle   event 0.2819/0.2411 | sU 0.2632 | sQ 0.2948 | E[V_lost]q 2.319
  - full_oracle    event 0.2953/0.2538 | sU 0.2632 | sQ 0.2967 | E[V_lost]q 1.784
- d=3:
  - uniform        event 0.7080/0.6630 | sU 0.7026 | sQ 0.7319 | E[V_lost]q 2.236
  - q_weighted     event 0.6678/0.6216 | sU 0.6316 | sQ 0.6903 | E[V_lost]q 1.779
  - spacing        event 0.7852/0.7436 | sU 0.8421 | sQ 0.7900 | E[V_lost]q 1.948
  - value_oracle   event 0.8658/0.8300 | sU 0.8947 | sQ 0.8771 | E[V_lost]q 1.981
  - full_oracle    event 0.8658/0.8300 | sU 0.8947 | sQ 0.8771 | E[V_lost]q 1.981
- d=6:
  - uniform        event 0.9765/0.9572 | sU 0.9588 | sQ 0.9637 | E[V_lost]q 2.236
  - q_weighted     event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 1.779
  - spacing        event 0.9094/0.8782 | sU 0.9474 | sQ 0.9129 | E[V_lost]q 2.216
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.140
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.140
- d=12:
  - uniform        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.236
  - q_weighted     event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 1.779
  - spacing        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.757
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.757
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.051
### v=graded
- d=1:
  - uniform        event 0.2081/0.1721 | sU 0.2053 | sQ 0.2156 | E[V_lost]q 2.146
  - q_weighted     event 0.2953/0.2538 | sU 0.2632 | sQ 0.3206 | E[V_lost]q 1.914
  - spacing        event 0.2953/0.2538 | sU 0.2632 | sQ 0.3206 | E[V_lost]q 2.705
  - value_oracle   event 0.3725/0.3278 | sU 0.3158 | sQ 0.3811 | E[V_lost]q 2.378
  - full_oracle    event 0.3859/0.3407 | sU 0.3158 | sQ 0.3831 | E[V_lost]q 1.591
- d=3:
  - uniform        event 0.7852/0.7436 | sU 0.7298 | sQ 0.7899 | E[V_lost]q 2.146
  - q_weighted     event 0.7550/0.7119 | sU 0.6316 | sQ 0.7680 | E[V_lost]q 1.914
  - spacing        event 0.7785/0.7366 | sU 0.7895 | sQ 0.7770 | E[V_lost]q 1.860
  - value_oracle   event 0.8591/0.8227 | sU 0.8421 | sQ 0.8642 | E[V_lost]q 1.934
  - full_oracle    event 0.9262/0.8972 | sU 0.8421 | sQ 0.9292 | E[V_lost]q 1.735
- d=6:
  - uniform        event 0.9530/0.9285 | sU 0.9281 | sQ 0.9492 | E[V_lost]q 2.146
  - q_weighted     event 0.8825/0.8484 | sU 0.7895 | sQ 0.9003 | E[V_lost]q 1.914
  - spacing        event 0.9094/0.8782 | sU 0.9474 | sQ 0.9129 | E[V_lost]q 2.252
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.047
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.047
- d=12:
  - uniform        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.146
  - q_weighted     event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 1.914
  - spacing        event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.705
  - value_oracle   event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 2.705
  - full_oracle    event 1.0000/0.9910 | sU 1.0000 | sQ 1.0000 | E[V_lost]q 1.851

## 判决量（event-level 点估计；★ q_weighted − value_oracle；d=1 与 d=6）
- ★ 最大 q 增量(event 点) +0.0503 @ S3|risk_conditioned|high|const|k4 significant=False
- ★ 最小 q 增量(event 点) -0.4000 @ S2k3|uniform_crash|high|graded|k1 significant=False
- ★ event 口径显著为正格数：0

### S3·rc·high·v=const·k1 成对增量（A−B）
- q_weighted_minus_uniform: d1 ev Δ=+0.1342 LB=+0.1321 (sig=True) sUΔ=+0.0728 sQΔ=+0.1371 | d6 ev Δ=-0.1040 (sig=False)
- q_weighted_minus_spacing: d1 ev Δ=+0.0336 LB=+0.0333 (sig=False) sUΔ=+0.0000 sQΔ=+0.0248 | d6 ev Δ=-0.1242 (sig=False)
- q_weighted_minus_value_oracle: d1 ev Δ=+0.0336 LB=+0.0333 (sig=False) sUΔ=+0.0000 sQΔ=+0.0248 | d6 ev Δ=-0.1242 (sig=False)
- value_oracle_minus_uniform: d1 ev Δ=+0.1007 LB=+0.0987 (sig=False) sUΔ=+0.0728 sQΔ=+0.1123 | d6 ev Δ=+0.0201 (sig=False)
- full_oracle_minus_value_oracle: d1 ev Δ=+0.1040 LB=+0.1041 (sig=False) sUΔ=+0.0000 sQΔ=+0.0878 | d6 ev Δ=+0.0000 (sig=False)
- q_weighted_minus_full_oracle: d1 ev Δ=-0.0705 LB=-0.0707 (sig=False) sUΔ=+0.0000 sQΔ=-0.0630 | d6 ev Δ=-0.1242 (sig=False)

## Cov(q,v) 表（pooled；per-session 见 JSON）
- S3|low|const: n/a (Var(v)=0) (Var(v)=0.0)
- S3|medium|const: n/a (Var(v)=0) (Var(v)=0.0)
- S3|high|const: n/a (Var(v)=0) (Var(v)=0.0)
- S3|low|bytes: Pearson(q̂,v)=0.02888 Spearman=0.23722 Cov=0.00528265 Var(v)=0.36715126 Pearson(h,v)=0.48226
- S3|medium|bytes: Pearson(q̂,v)=0.02888 Spearman=0.23722 Cov=0.00528265 Var(v)=0.36715126 Pearson(h,v)=0.47914
- S3|high|bytes: Pearson(q̂,v)=0.02888 Spearman=0.23722 Cov=0.00528265 Var(v)=0.36715126 Pearson(h,v)=0.44679
- S3|low|graded: Pearson(q̂,v)=-0.02614 Spearman=-0.06212 Cov=-0.00295157 Var(v)=0.13993961 Pearson(h,v)=0.16363
- S3|medium|graded: Pearson(q̂,v)=-0.02614 Spearman=-0.06212 Cov=-0.00295157 Var(v)=0.13993961 Pearson(h,v)=0.18919
- S3|high|graded: Pearson(q̂,v)=-0.02614 Spearman=-0.06212 Cov=-0.00295157 Var(v)=0.13993961 Pearson(h,v)=0.19167

## 红先证（RED 必抛 / GREEN 必过）
- P0（brief 字面，如实登记）: q_weighted 显著优于 uniform? **True**；RED raised=False
- P1（q 隔离）: ev★Δ=+0.0336 LB=+0.0333 bootLB=+0.0000 sUΔ=+0.0000 sQΔ=+0.0248；RED raised=True GREEN passed=True pair_ok=True
- P2（天花板 sanity）: full−uni evΔ=+0.2047；RED raised=True GREEN passed=True pair_ok=True
- REPRO ok=**True**；all_pairs_ok=**True**

## Pareto S3（3 目标 cp↓/bytes↓/LB↑；d=1 / d=6；每 v-arm）
- const|risk_conditioned|high d1 frontier=[spac-k1(cp8,B23853.0,0.4492); valu-k1(cp8,B23853.0,0.4492); full-k1(cp8,B26613.0,0.5533); full-k2(cp12,B37471.0,0.6319); full-k3(cp14,B40231.0,0.6839); full-k4(cp16,B42920.0,0.7401)]
- const|risk_conditioned|high d6 frontier=[spac-k1(cp8,B25140.0,0.9910); valu-k1(cp8,B25140.0,0.9910); full-k1(cp8,B25140.0,0.9910)]
- const|uniform_crash|high d1 frontier=[spac-k1(cp8,B23853.0,0.2845); valu-k1(cp8,B23853.0,0.2845); full-k1(cp8,B26613.0,0.2926); full-k2(cp12,B37471.0,0.4077); spac-k3(cp14,B41562.0,0.5185); valu-k3(cp14,B41562.0,0.5185); full-k3(cp14,B40231.0,0.5099); full-k4(cp16,B42920.0,0.6243)]
- const|uniform_crash|high d6 frontier=[spac-k1(cp8,B25140.0,0.9772); valu-k1(cp8,B25140.0,0.9772); full-k1(cp8,B25140.0,0.9772)]
- bytes|risk_conditioned|high d1 frontier=[spac-k1(cp8,B23853.0,0.1690); valu-k1(cp8,B26613.0,0.2411); full-k1(cp8,B26706.0,0.2538); full-k2(cp12,B37542.0,0.3019); full-k3(cp14,B40231.0,0.3538); valu-k4(cp16,B44322.0,0.3701); full-k4(cp16,B44322.0,0.3701)]
- bytes|risk_conditioned|high d6 frontier=[valu-k1(cp8,B23853.0,0.9910); full-k1(cp8,B23853.0,0.9910)]
- bytes|uniform_crash|high d1 frontier=[spac-k1(cp8,B23853.0,0.1078); valu-k1(cp8,B26613.0,0.1446); full-k1(cp8,B26706.0,0.1748); full-k2(cp12,B37542.0,0.2685); full-k3(cp14,B40231.0,0.3744); valu-k4(cp16,B44322.0,0.4161); full-k4(cp16,B44322.0,0.4161)]
- bytes|uniform_crash|high d6 frontier=[valu-k1(cp8,B23853.0,0.9772); full-k1(cp8,B23853.0,0.9772)]
- graded|risk_conditioned|high d1 frontier=[spac-k1(cp8,B23853.0,0.2538); valu-k1(cp8,B26613.0,0.3278); full-k1(cp8,B26706.0,0.3407); valu-k2(cp12,B37471.0,0.3832); full-k2(cp12,B37542.0,0.3898); valu-k3(cp14,B40231.0,0.4426); full-k3(cp14,B40231.0,0.4426)]
- graded|risk_conditioned|high d6 frontier=[valu-k1(cp8,B23853.0,0.9910); full-k1(cp8,B23853.0,0.9910)]
- graded|uniform_crash|high d1 frontier=[spac-k1(cp8,B23853.0,0.1446); valu-k1(cp8,B26613.0,0.1824); full-k1(cp8,B26706.0,0.2133); valu-k2(cp12,B37471.0,0.2926); full-k2(cp12,B37542.0,0.3088); valu-k3(cp14,B40231.0,0.4161); full-k3(cp14,B40231.0,0.4161)]
- graded|uniform_crash|high d6 frontier=[valu-k1(cp8,B23853.0,0.9772); full-k1(cp8,B23853.0,0.9772)]

## 诚实边界
- model-conditional：受声明崩溃模型约束；不推真实世界，不宣称产品可用 / causal / 闭合。
- q̂ tier-blind（中性先验 medium，仅作 q̂·v 排序器）；主 MC=60 seeds；自检=40 seeds；bootstrap=500。
- 画布极小（S3 3 会话/19 点；S2k3 2/11），统计分辨率有限，一律报 Wilson / bootstrap CI。
- v=const 为阴性对照，复现 W48 距离口径（seq 单位；gap 填中性 1.0）。
- event 口径 = 崩溃事件从 hazard 采样（≈q 采样），用于 W48 可比的头条点估计；step-level sU/sQ 为 GROUP_FREEZE §2 的精确公式；两套都报。
- value-oracle-perwindow 敏感度变体本轮未跑（如实登记，非闭合）。
- 三值：[已证实]=脚本直算（本器械内，待独立盲复算）；[推断]=机理归因；[当前不可判定]=缺数据/越界。
- 叶不宣称闭合；最终验收归 group lead / 上级 / 人类。
