# W48-b 等打点预算对照（q-adaptive vs uniform-k）— summary
status=**completed** elapsed_s=0.763 wall_ok=True | cap: model-conditional / instrument-only (declared crash model; no real-world claim; not closed)

## 器械自检（S3 danger_front - uniform P(L<=1), 40 seeds, ±0.02）
- risk_conditioned|low: measured=0.0437 ref=0.0437 delta=+0.0000 within=True (n=160)
- risk_conditioned|medium: measured=0.1307 ref=0.1307 delta=-0.0000 within=True (n=199)
- risk_conditioned|high: measured=0.1784 ref=0.1784 delta=-0.0000 within=True (n=185)
- uniform_crash|low: measured=-0.0160 ref=-0.016 delta=-0.0000 within=True (n=125)
- uniform_crash|medium: measured=-0.0648 ref=-0.0648 delta=-0.0000 within=True (n=108)
- uniform_crash|high: measured=-0.0476 ref=-0.0476 delta=-0.0000 within=True (n=63)
selfcheck_ok=**True**

## 预算表（uniform / qa_global / qa_floor1 实际数；括号=相对误差）
- S3: k1:8/8(0.000)/8(0.000) k2:12/12(0.000)/12(0.000) k3:14/14(0.000)/14(0.000) k4:16/16(0.000)/16(0.000)
- S2k3: k1:7/7(0.000)/7(0.000) k2:10/10(0.000)/10(0.000) k3:11/11(0.000)/11(0.000) k4:11/11(0.000)/11(0.000)

## 关键格 S3 risk_conditioned|high k=1（点估计 / Wilson 单侧 LB）
- d=6 uniform 0.9799/0.9615 | qa_global 0.8758/0.8410 (Δ-0.1040) | qa_floor1 0.9664/0.9447 (Δ-0.0134)
- d=1 uniform 0.3960/0.3505 | qa_global 0.5302/0.4826 (Δ+0.1342) | qa_floor1 0.6007/0.5533 (Δ+0.2047)
- 阴性对照 uniform_crash|high d=1: uniform 0.3276 | qa_global 0.3448 (Δ+0.0172) | qa_floor1 0.3621 (Δ+0.0345)

## 判决概览
- 最大显著优势 **+0.2047** @ S3|risk_conditioned|high k=1 qa_floor1 d=1
- 最大显著劣势 **-0.1040** @ S3|risk_conditioned|high k=1 qa_global d=6
- PASS 8 / FAIL 376 / UNDECIDABLE 0

## 红先证（RED 必抛 / GREEN 必过）
- P1 rc|high d=1: RED raised=True GREEN passed=True pair_ok=True（负控=无保护语义·打在危险步本身）
  字面 reverse-q（最低 q 优先）significantly_better=True（结构性 confound，如实登记）
- P2 uc|high d=1: RED raised=True GREEN passed=True pair_ok=True
- all_pairs_ok=**True**

## Pareto S3（d=6 主 / d=1 辅；3-目标支配 cp↓/bytes↓/LB↑）
- risk_conditioned|high d6 dominated=8/12 frontier=[uni-k1(cp8,B27988.28,0.9615); uni-k2(cp12,B38333.52,0.9851); qag-k2(cp12,B38665.0,0.9910); qaf-k2(cp12,B38665.0,0.9910)]
- risk_conditioned|high d1 dominated=4/12 frontier=[uni-k1(cp8,B27988.28,0.3505); qaf-k1(cp8,B28167.0,0.5533); qag-k2(cp12,B38665.0,0.5907); qaf-k2(cp12,B38665.0,0.5907); qag-k3(cp14,B41425.0,0.6422); qaf-k3(cp14,B41425.0,0.6422); qag-k4(cp16,B44207.0,0.7119); qaf-k4(cp16,B44207.0,0.7119)]
- uniform_crash|high d6 dominated=10/12 frontier=[uni-k1(cp8,B27988.28,0.9141); uni-k2(cp12,B38333.52,0.9772)]
- uniform_crash|high d1 dominated=4/12 frontier=[uni-k1(cp8,B27988.28,0.2606); qaf-k1(cp8,B28167.0,0.2926); uni-k2(cp12,B38333.52,0.3744); uni-k3(cp14,B42832.42,0.4755); qag-k3(cp14,B41425.0,0.4669); qaf-k3(cp14,B41425.0,0.4669); qag-k4(cp16,B44207.0,0.6153); qaf-k4(cp16,B44207.0,0.6153)]

## 诚实边界
- model-conditional：受声明崩溃模型约束；不推真实世界/不宣称产品可用/不宣称因果。
- q̂ tier-blind（中性先验 risk_score medium；审计 tied to h，rate 分离弱→仅排序器用）；主 MC=60 seeds / 自检=40 seeds。
- 短 horizon（d=1）q 买保护；长 horizon（d=6）集中打点可能反损（如实登记显著劣势）。
- 三值：[已证实]=脚本直算（本器械内）；未做独立第三方复算。
