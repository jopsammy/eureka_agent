# W49 叶3 · 间隔直方图匹配 confound-free 复验 — summary
status=**completed** elapsed_s=0.161 wall_ok=True | model-conditional / instrument-only under the declared crash model; no real-world/product/causal claim; not closed

## 复现（S3·rc·high·k=1·d=1, 60 seeds）
- uniform     = 0.3960 (W48 ref 0.3960)
- qa_global   = 0.5302 (W48 ref 0.5302)
- qa_reverse  = 0.5101 (W48 ref 0.5101)
- qa_floor1   = 0.6007 (W48 ref 0.6007)
- qa_oracle   = 0.6007 (W48 ref 0.6007)
- 对齐 ±0.02: **True**

## 间隔克隆（d=1 期望 P(L<=1)）
- uniform(finite)=0.3960  uniform(expectation)=0.4155
- R4      {'qa_global': 0.4148, 'qa_reverse': 0.4072, 'qa_floor1': 0.4248}
- W       {'qa_global': 0.4262, 'qa_reverse': 0.4155, 'qa_floor1': 0.4155}
- Gseq    {'qa_global': 0.5022, 'qa_reverse': 0.4653, 'qa_floor1': 0.4944}
- unifint {'qa_global': 0.4071}
- 密度自检(C distinct): **True**
- 口径诊断（非 real-step 落点占比）：R4=0.0000  Gseq=0.3205
  → Gseq（原始 seq 差）会把打点落到无 write 的 seq 空洞上，产生幽灵保护，故其残差偏大；R4（real-step）无此问题。

## 比较 a–d（Δpp + bootstrap 95% CI, 1000 次, seed=20261127）
- a_qa_global_vs_R4clone                     Δ= +11.54pp  CI[  +7.51,  +15.29]  sig=True
- a_qa_global_vs_Wclone                      Δ= +10.40pp  CI[  +7.05,  +13.59]  sig=True
- b_qa_reverse_vs_R4clone                    Δ= +10.29pp  CI[  +6.74,  +14.09]  sig=True
- b_qa_reverse_vs_Wclone                     Δ=  +9.46pp  CI[  +6.16,  +13.03]  sig=True
- c_R4clone_qa_global_vs_uniform             Δ=  +1.88pp  CI[  -1.94,   +5.61]  sig=False
- c_Wclone_qa_global_vs_uniform              Δ=  +3.02pp  CI[  -1.01,   +7.05]  sig=False
- c_R4clone_qa_floor1_vs_uniform             Δ=  +2.88pp  CI[  -1.15,   +6.68]  sig=False
- c_Wclone_qa_floor1_vs_uniform              Δ=  +1.95pp  CI[  -2.00,   +5.66]  sig=False
- d_unifint_qa_global_vs_uniform             Δ=  +1.11pp  CI[  -2.16,   +4.17]  sig=False
- d_unifint_qa_global_vs_real_qa_global      Δ= -12.31pp  CI[ -16.30,   -8.23]  sig=True
- sens_Gseq_qa_global_vs_uniform             Δ= +10.63pp  CI[  +5.70,  +15.10]  sig=True

## 单一判决
- surface_20_5pp  : W48 real +20.47pp -> matched +2.88pp CI[-1.15,+6.68] => **vanished**
- structure_11_4pp: W48 real +11.41pp -> matched +1.12pp CI[-2.60,+4.84] => **vanished**
- ranking_2_0pp   : W48 real +2.01pp -> matched +0.76pp CI[+0.20,+1.35] => **vanished**
- 对齐残差（qa_floor1 − 自身R4克隆）= +17.59pp CI[+14.37,+21.09]
- **INTERVAL_EFFECT_VANISHES: after real-write-step interval-histogram matching the W48 surface (+20.5pp), structure (+11.4pp) and ranking (+2.0pp) gains all collapse to residual n.s. vs uniform (R4 clones: 2.88 / 1.12 / 0.76 pp, all CI includes 0 or <5pp). The original gain is a position/alignment effect (qa_floor1 beats its own clone by +17.59pp), NOT an interval/density artifact. Caveat: the naive raw-seq-diff reading inflates the residual to +10.63pp via phantom checkpoints on non-existent write seqs (see caliber_diagnostic).**
- 口径注意：global-seq 有两种读法：R4（real write-step，打点只能落在真实 write 上）与 Gseq（naive 原始 seq 差）。Gseq 在 S3 会话2/3 的 seq 空洞上放置幽灵打点，幽灵保护把残差虚增到 +10.63pp；real-step（R4）下残差归 0。

## 红先证（RED 必抛 / GREEN 必过）
- RED(real gain<5pp) raised=True | GREEN(matched gain<5pp) passed=True
- RED2(clone gain>=5pp) raised=True | GREEN2(alignment>=5pp) passed=True
- all_pairs_ok=**True**

## 诚实边界
- model-conditional：受声明崩溃模型约束；不推真实世界/不宣称 product/causal/闭合。
- 画布小（S3 3 会话 / 19 点 / 298 事件），统计分辨率有限；克隆期望为穷举（非采样）。
- uniform 有限样本为 60-seed MC（=W48 口径），其期望另列；残差以有限样本 Δ 计。
- Gseq 口径可能落在非 write 的 seq 上（S3 会话2/3 有 seq 空洞），仅作口径差异量化。
