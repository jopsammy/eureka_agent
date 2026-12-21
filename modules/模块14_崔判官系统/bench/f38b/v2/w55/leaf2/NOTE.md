# W55 叶2 — q 的真实价值（<1/(d+1) 区域）NOTE

> 角色：叶2（独立闭合判据，不做组级收口）。claim = model-conditional；不宣称闭合。

## 1. 工程过程（做了什么、顺序）

- 读了 GROUP_CONTRACT / params / common / strategies / w54.instrument（只读）。
- 实验 A：tier×d×ρ，六策略标定到同密度，3 画布池化事件，protection+Wilson，
  三条对照事件级配对 bootstrap（B=2000，多重分布-精确等价）。
- 实验 B：rho 扫 + spike 构造找 CV 阈值；采样核验。
- 红先证 RED/GREEN 双跑。

## 2. 交接状态（三值）

- 状态：**completed**（壁钟 wall_ok=True，elapsed=21.32s，RSS=46.1MB）。
- 契约：不改 params/common/strategies/w54/v2/v3；不写 GROUP_*；不起实例。

## 3. 最终结果（判断依据 + 数字）

- 实验 A：75 格，q-class 值得/不值得/不可判定 = {"值得": 0, "不值得": 75, "不可判定": 0}；oracle ≥5pp 的格 = 8。
- RED raised=True（x_hazard lift=-0.1515，oracle 上界=+0.0197）。
- GREEN raised=False passed=True（max oracle lift=+0.1053）。
- 异质阈值：rho 扫 max CV≈0.31、oracle lift≈1pp（未交叉）；spike f=0.15 在 
  ρ=0.95×ref 处 CV*≈2.28；f=0.20 在 CV≤1.98 内始终 <5pp。

## 4. 未闭合项 / 判断依据说明

- q 类（x_hazard/q_tilt）在真实 v3 hazard 的 <1/(d+1) 区间**不值得**：
  不仅无 5pp 提升，且因启发式弱于 q-blind DP 而常为负。
- oracle 上界（已知真 hazard）在该区间亦仅 ~1–2pp → 上限本身不足以证明 q 价值。
- CV 阈值是**形状依赖**的：f=0.20 即便 CV=1.98 也达不到 5pp。
- alpha 维度在 lift 判据下不变（仅影响 1-alpha 达标辅助位）。

## 5. 接续入口

- 证据目录：D:\eureka_agent\modules\模块14_崔判官系统\tests\fixtures\f38b\f38b_w55_qvalue_20261127T152750Z
- result.json / SUMMARY.md / RED.log / GREEN.log。
- 组级整合：把本叶的 grid 判决与叶1 最小密度表、验证叶独立复算合并；
  若要把 oracle 上界纳入判决口径，需人类裁决（超出本叶契约）。

## 6. 三值

- 已证实: 上述数字（model-conditional）。未证实: 真实世界。不可判定: high tier 全量 rho 扫。
- **不宣称闭合。**