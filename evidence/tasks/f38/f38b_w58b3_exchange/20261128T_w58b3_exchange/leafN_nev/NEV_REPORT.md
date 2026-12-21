# W58-B3 · leaf N · N_ev learning curve

> claim ceiling = model-conditional. 不宣称产品可用 / 九成 / causal / 已闭合。seed=101, alpha=0.10, R_crash=200, R_reps=20, n∈{400,1600}, d∈{1,3,10}. harness=`harness_w58b3.py`(只读复用).

## 一句话结论
把 q̂ 学到"兑现可分辨"所需事件数**强烈依赖风险空间结构**：空间**簇聚**形状(window-cluster)只需 **10^2–10^3**（步级）/ **10^1**（窗级）；**点尖峰**(spike)在本网格内基本**未收敛**（其 κ_oracle≈6–10.6%，多数 ≤ r0=10%，按 §7 决策规则本就落到 q-blind）。

## N_ev 量级表（步级 / 窗级；按形状归纳，n×d 6 格范围）
| 形状 | CV | κ_oracle/ρ_S (%) | 步级最小 N_ev | 窗级最小 N_ev |
|---|---|---|---|---|
| A spike r=10 | 1.42 | 5.98–10.57 | 多数 `≥10^4+ (未收敛)`；仅 A@n1600,d10 = `10^3` | `≥10^4+ (未收敛)` |
| B spike r=30 | 2.65 | 8.40–8.87 | `≥10^4+ (未收敛)`（κ_oracle<10% ⇒ q-blind） | `≥10^4+ (未收敛)` |
| C spike r=50 | 3.46 | 8.18–10.27 | `≥10^4+ (未收敛)`（κ_oracle 逼近 r0） | `≥10^4+ (未收敛)` |
| D window-cluster(20,0.10) | 2.23 | 24.65–31.55 | `10^2`–`10^3` | `10^1` |

逐格：D 步级 = 10^2(n400 三档)/10^3(n1600 d1,d3)/10^2(n1600 d10)、窗级全 `10^1`；A@n1600d10 步级=10^3；其余 spike 格全部未收敛。

## 步级 vs 窗级（SPEC 问 5）
- **簇聚形状 D：窗级比步级低 1–2 个量级**（delta_orders=1.0–2.0，`recommend_window=True`）⇒ **建议改窗粒度（只建议）**。窗级把 20 个等宽窗的率平滑后，少量事件即可恢复簇结构。
- **点尖峰 A/B/C：窗级不占优**（等宽窗稀释点尖峰，反而更差/仍未收敛）⇒ 对尖峰**不建议**改窗粒度。
- 结论：**"改窗粒度"是形状条件性的**，不能一刀切；仅对空间连续/簇聚的高价值风险成立。

## 红先证（两跑制，均成立）
- RED：N_ev=0（q̂≡均匀）断言 `realized κ/ρ>5%` → **raised=True**（realized=0.0%，如应为≈0）。
- GREEN：N_ev=10^5（spike C, n1600, d1）断言 `realized κ/ρ>5%` → **passed=True**（realized=10.30%）。
- `both_ok=True`。

## 方法学要点（重要，避免误读）
- **评估协议 = 配对新鲜抽样**：每个 replicate 用**独立 crash draw**，ρ_S / ρ_oracle / ρ_q̂ 在同一 draw 上测 ⇒ realized κ 期望一致地随 N_ev→κ_oracle。
- **单一固定 crash draw 协议已实测证伪并弃用**：整数 C 量化 + h-权重 DP 只是启发式，会让 realized κ 超过 oracle 上限（前版曾出现 N_ev=316"通过"、更高 N 反而不通过的假象）。
- 速算：`fast_min_density`（向量化精确 inclusive-DP）与 harness `min_density_for_target` 逐格一致（含 n=1600: B d1 660/660、C d10 118/118），故矩阵可用；harness 仍用于校验与形状/碰撞模型。

## 三值状态
- "兑现可分辨"判据：**可证**（定义冻结，操作化）；κ_oracle 数值：**实测**（model-conditional）。
- 已收敛的 N_ev 量级（D 6 格 + A@1600d10）：**实测**。
- 未收敛的 N_ev 量级（17 格）：**当前不可判定**；解锁 = 网格扩到 >1e5，或承认 κ_oracle≤r0(10%) ⇒ 按 §7 落 q-blind（无需再学 q）。

## 未闭合项
- κ_oracle 仍是**启发式上限**（h-权重 DP 非 Wilson-crash 目标真最优），realized κ 有小幅振荡；配对协议压制但未消除。
- N_ev 网格止于 1e5；spike 高 n 格未收敛（见上解锁条件）。
- n_windows 固定 20（仅 D 受益）；未扫窗数对尖峰的折中。

## 证据路径（run-scoped）
`D:\eureka_agent\test_reports\f38\f38b_w58b3_exchange\20261128T_w58b3_exchange\leafN_nev\`
- `run_nev.py`（脚本，含 fast-DP、配对协议、红先证、deadline≤280s；本次 elapsed=127.2s，partial=False）
- `nev_results.json`（全矩阵 + 曲线 + 判据 + summary_table + three_value + 红先证 + seeds + 复算命令）
- 复算：在该目录 `python run_nev.py`
