# M0 · GL-THEORY 组级契约（崔判官系统 · 理论与验证首席）

> 归属：GL-THEORY（主线程 lead）
> 日期：2026-11-02
> 性质：**设计研究与可复核推导 + 验证库原型；不构成闭合**；不调用 question；不写锚点；只写本目录。
> 资源：spawn 前 avail ≈ 10357MB（≥6144 硬门）；分波次 3 个中层并行；叶分析在层内按序完成（资源紧张时缩宽度、不删语义层）。
> 证据纪律：`[推导]` 必附假设；`[拟合]` 必报 R²/CI/残差；`[样本]` 必标"不可外推"；`[实证]` 才可当事实；`[实证-合成]` = 合成台，不是产品运行期；未证明的界写"未证明/仅启发式"。

---

## 一、目标（回应人类 11 问）

把 11 个理论/机制问题做成：**可复核的推导 + 定义 + 验证库原型**，并明确"五个裁决点是否因此变化"。

| # | 问题 | 主责层 |
|---|---|---|
| Q1 | 投机判定开销是否过重（判定 vs 打点 vs 收益） | M4 |
| Q2 | 率失真 D(h) 怎么来；最大可接受损失判定；9.9 拟合是否有问题 | M1 |
| Q3 | R(D) 一般推导；a/D+b 形式；R·D≈const 何时成立 | M1 |
| Q4 | T* 推导；λ 来源；λ-鲁棒；平坦性/regret | M2 |
| Q5 | 灾难两层定义（物理/代理）、信号、阈值、代理误差 | M3 |
| Q6 | λ 动态估计；p 与 λ 映射；生存分析/贝叶斯/EWMA/变点/故障注入 | M2 + M3 |
| Q7 | FP/FN；自指循环（保护→回滚→标签→p→保护）；因果图/可识别性 | M3 |
| Q8 | 不依赖实践反馈就能判定的硬缺陷清单 | R1 + M0 |
| Q9 | 剧本式验证库（等价类/矩阵/oracle/null/不变量/软指标/灵敏度） | M5 |
| Q10 | 鲁棒性、退化源、措施、不过度防御判据 | M4 |
| Q11 | 融会贯通：不依赖实践反馈也站得住的数学与机制 | 全体 + REPORT |

---

## 二、组级共享定义（禁止各层自行漂移）

| 符号 | 定义 | 归属 |
|---|---|---|
| `W` | 一次"工作爆发"丢失量（小时），模型假设 `W ~ Pareto(x_m, α)` | M2 |
| `λ` | 灾难到达率（事件/单位时间），Poisson 基准；聚集时 `λ_eff = λ/(1−η)` | M2/M3 |
| `p` | 单动作导致灾难的条件概率 `P(y=1|a)` | M3 |
| `p*` | 单次决策阈值 `c/ΔL` | M2/M4 共用 |
| `c` | 一次 checkpoint/保护成本（秒） | M4 |
| `ΔL` | 保护成功避免的损失 | M2/M4 |
| `v` | 单位工作价值（货币/工作单位） | M2 |
| `T` | 打点间隔 | M2 |
| `R` | 快照占用 / 工作集（率） | M1 |
| `D` | 最大可接受工作损失（失真，小时） | M1 |
| `r` | 六维 noisy-OR 风险分 `∈[0,1]` | 已有规格 |
| `y` | 潜在灾难标签（1=需要回滚/止损） | M3 |
| `O` | 审计观测指示（1=被观测到） | M3 |
| `π(y)` | 检测率 `P(O=1|y)` | M3 |
| `ρ = ΔL/c` | 误报/漏报代价比 | M4 |

**两层灾难定义（M3 必须给出，其他层引用）**：
- 物理灾难 `Y_phys`：不可逆的工作/数据/外部副作用损失。
- 可观测代理 `Y_proxy`：可被审计通道捕获的事件（回滚、校验失败、错误率跳变等）。
- 代理误差 = `Y_proxy ≠ Y_phys` 的两类（FP/FN），必须有显式模型。

---

## 三、层间接口（谁消费谁的产物）

```
M1  R(D) 形式 + 拟合参数 + 适用域
      └──> M5（R(D) 曲线点）、REPORT（Q2/Q3）
M2  T*(λ,α,x_m,c,v) + λ-鲁棒规则 + regret 界
      └──> M4（成本预算）、M5（regret/latency）、REPORT（Q4/Q6）
M3  灾难两层定义 + 因果图 + 可识别性 + FP/FN
      └──> M5（oracle 的标签生成）、M2（λ 采样）、REPORT（Q5/Q7）
M4  判定成本预算 + 保护率预算 + 退化源 + 过度防御判据
      └──> M5（latency/protect_rate 指标）、REPORT（Q1/Q10）
M5  可运行验证库（scenarios/oracle/run/results + 灵敏度）
      └──> R1（攻击面）、REPORT（Q9）
R1  攻击所有假设 + 硬缺陷清单
      └──> REPORT（Q8）、DECISION_IMPACT
```

**禁止**：任何层把 eureka 私有阶段/F 支线/bash 命令模式写成一般理论；本项目只作 `[样本]` 回归。

---

## 四、各层交付物与独立闭合判据

| 层 | 文件 | 独立闭合判据（可机判/可复核） |
|---|---|---|
| M1 | `M1_rate_distortion.md` + `_bench/m1_*.py` | ① R(D) 推导含假设；② `R=a/D+b` 拟合报 R²/CI/残差；③ 9.9 回归复算；④ 常数成立条件；⑤ 脚本 rc=0 |
| M2 | `M2_interval_lambda.md` + `_bench/m2_*.py` | ① T* 从零推导；② λ vs p 显式映射 + 失效条件；③ λ-鲁棒规则 + regret/平坦性；④ RPO 驱动 vs 风险驱动；⑤ 脚本 rc=0 |
| M3 | `M3_disaster_selfref.md` + `_bench/m3_*.py` | ① 物理/代理两层定义 + 信号/阈值；② 代理误差模型；③ 因果 DAG + 可识别条件；④ FP/FN 显式；⑤ 自指结论（不得声称无偏）；⑥ 脚本 rc=0 |
| M4 | `M4_overhead_robustness.md` + `_bench/m4_*.py` | ① 判定路径逐段成本实测/估算；② 判定 vs 打点 vs 收益预算；③ 保护率预算；④ 退化源清单；⑤ 过度防御判据；⑥ 脚本 rc=0 |
| M5 | `M5_validation_lib/{README,scenarios,oracle,run}.py/.md` + `results.json` | ① 200–1000 场景可跑；② 输出混淆/ROC/PR/ECE/regret/latency/protect_rate/R(D)；③ null 生成器；④ 故障注入灵敏度；⑤ `python run.py` rc=0 |
| R1 | `R1_redteam.md` + `_bench/r1_*.py` | ① 攻击推导假设/常数拟合/λ 可识别/自指/验证泄漏；② 每条 RED 反事实断言 `AssertionError`；③ 硬缺陷清单（不依赖实践反馈可判）；④ 脚本 rc=0 |

**红先证纪律**：任何新判据必须有 RED（期望 `AssertionError`）+ GREEN（期望通过）两跑；记录复算命令。

---

## 五、五个裁决点（本轮只回答"是否变化"，不重裁）

1. 默认 safe vs cost
2. `r_hi` 0.70 vs 0.75；`verify=none` 是否允许 SKIP
3. I-G7 + 自报字段降级
4. rare-event 审计/探索预算
5. 550k 冷建实现 + SA 口径

> 本轮产出 `DECISION_IMPACT.md`：逐条"变/不变 + 理由"。**新增裁决点**（灾难定义、λ 口径、R(D) 形式等）单独列。

---

## 六、写作/运行边界（红线）

- 只读；只写 `test_reports/investigation/cui_theory_20261102/**`。
- 不碰共享核 4096 / 桥 8770、`~/.config/opencode`、`.opencode/opencode.json`、`opencode/` 基线、`public/**`、`.trae/rules`、根 `AGENTS.md`；不 kill 进程。
- 临时/基准目录只在 `_bench/`；排除 node_modules/.git/test_reports。
- 不写 `.trae/documents/`、不改锚点、不宣称闭合、不调用 question。
- Python 经 `python -u`（或按需 Python subprocess 调 node.exe）；一切循环内置 deadline/迭代上限；单轮 ≤5min；无窗旗标。
- **禁止**：用"常规备份/CI 都这样"代替推导；把 9.9、p*、π、λ 当普适常数；把样本内拟合冒充一般规律；为通过验证放宽判据。

---

## 七、台账（rules-7）

| 层 | actual_agent_id | 第二落点 | 状态 |
|---|---|---|---|
| GL-THEORY | 主线程（非 subagent） | 本文件 + `REPORT.md` + `DECISION_IMPACT.md` | 已收敛（不宣称闭合） |
| M1 | `ses_e61d3eae0ffeh7RrltBEncYxD7` | `M1_rate_distortion.md` | 已回（rc=0） |
| M2 | `ses_e61d3d0b9ffeDt08hXm7k8cmE2` | `M2_interval_lambda.md` | 已回（rc=0） |
| M3 | `ses_e61d3b830ffehstHRHwChe02qY` | `M3_disaster_selfref.md` | 已回（rc=0） |
| M4 | `ses_e61cc7400ffeUZicv0S9xyFeEc` | `M4_overhead_robustness.md` | 已回（rc=0） |
| M5 | `ses_e61cc54dbffeapX1R2nepxgFSJ` | `M5_validation_lib/README.md` | 已回（rc=0） |
| R1 | `ses_e61bf2398ffekSvbPrd5BAgKs7` | `R1_redteam.md` | 已回（rc=0） |

> 台账由主线程从 `task` 工具结果的 `task_id` 字段逐字捕获后回填；不得以 visible_label 代替。
