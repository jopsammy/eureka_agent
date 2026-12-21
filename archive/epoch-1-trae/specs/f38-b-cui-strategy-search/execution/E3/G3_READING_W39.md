# G3 终判 W39（V9 + CB-7 弱认证；纯离线）· 非产品结论

> G3_status=**UNDECIDABLE**；快照 sha=7287838395292af6；S2 V9-holdout n=47
> 证据：test_reports/f38/f38b_w39_g3_20261126T220831Z/w39_g3.json

## ① CB-7 弱认证（real vs gen 理论 p；MC p + 95%上界 + 功效）

- real n=47：3-bin 经验 {'0': 0.5532, '1-2': 0.0213, '3+': 0.4255} vs gen 理论 {'0': 0.5692, '1-2': 0.0615, '3+': 0.3692}
- **点 TVD=0.056301；蒙特卡洛 H0 单侧 p（B=4000）=0.583；bootstrap 95%CI=[0.018985,0.205237]（上界≤0.18=False）**
- **功效 power(n=47)= 0.312 <0.8（n<n_power=150）**
- 判定：p≥0.05 & TVD≤0.10 ⇒ **UNDECIDABLE(95%upper one=0.1840 two=0.2052 >0.18)**

## ②③④ + validity

- ② UNDECIDABLE（S2dense=0.8571(n=133); S3 n=14; S2k3 n=22; S0 trace 0 ⇒ 排序不可判）
- ③ S3 n=14⇒**UNDECIDABLE(n_limited 14/30)**；S2k3 n=22⇒**UNDECIDABLE(n_limited 22/30)**；**W39b-B 未执行（采集质量结构性受阻：calB2 空窗 76.9%）**
- ④ PASS（6/6 class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明）

## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）

- S0 0.0902 UB 0.1511 < full LB 0.7876 = True；斜率=0.02528 CI=[0.019218, 0.032494] >0=True；canvas=133
- **CB-4 validity = PASS**

## 四维四值

| 维 | 四值 |
|---|---|
| distribution | **UNDECIDABLE(95%upper one=0.1840 two=0.2052 >0.18)** |
| ranking | **UNDECIDABLE** |
| effect | **UNDECIDABLE** |
| failure_mode | **PASS** |


### 精确缺口 + ③ 选项
- 缺口: CB-7 弱认证: n=47, TVD点=0.0563, MC p=0.5830, 95%上界单侧=0.1840/双侧=0.2052(≤0.18=False), power=0.31(<0.8, n<n_power=150) ⇒ UNDECIDABLE(95%upper one=0.1840 two=0.2052 >0.18)
- 缺口: S2dense=0.8571(n=133); S3 n=14; S2k3 n=22; S0 trace 0 ⇒ 排序不可判
- 缺口: S3 n=14 UNDECIDABLE(n_limited 14/30); S2k3 n=22 UNDECIDABLE(n_limited 22/30); dense NOT_APPLICABLE；**W39b-B 未执行（calB2 空窗 76.9%，模型高频只回文字不调 write，结构性采集质量受阻）**
- 选项: (接受) ③ 以 structural n_limited 登记（采集质量结构性受阻，非本叶可补），G3 仅 ① valid（weak）+④+CB-4 validity 可判，③ 留待采集质量修复后重判
- 选项: (换采集策略) 修复 W39b-B 采集质量（降低空窗/max重试/settle 与 5min 墙的冲突，如分离 settle 计时或放宽单 case），达 S3≥30、S2k3≥30
- 选项: (结构性登记) 若模型「写工具可靠性」属当前 provider/模型的固有边界，则 ③ 记为 structural_blocked 并上报人类裁决是否豁免 ③

