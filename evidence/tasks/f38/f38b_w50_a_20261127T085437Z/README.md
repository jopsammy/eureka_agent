# W50-a 证据目录（theory / pruning theorem）

- **叶**：W50-a（价值加权理论 / 剪枝定理），由 W50 group lead 拉起。
- **run（UTC）**：2026-11-27T08:54:37Z
- **task_id**：`由 group lead 从 task 工具返回捕获并逐字回填`（叶不可见自身 task_id；本叶如实标注，不猜测、不自造）。
- **召回（本节点）**：G0 lelouch（叶，读 references/leaf.md）· M4 翁法罗斯之环 · TSL 石心十人。共享面只读；未起实例/端口；未碰核/桥/Cherry。
- **claim 上限**：`model-conditional`（v2 声明崩溃模型内）；不推真实世界、不宣称产品可用/causal/闭合。
- **三值**：`[已证实]`=脚本直算且可复算；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/越界。

## 文件
| 文件 | 内容 |
|---|---|
| `theory_w50a.py` | 仿真/推导脚本副本（权威源：`modules/模块14_崔判官系统/bench/f38b/v2/w50/theory_w50a.py`） |
| `w50a_results.json` | 全量结果（自检 / 合成 2016 构型 / 真实 S3·S2k3 / 红先证） |
| `RED.log` / `GREEN.log` | 红先证两跑制输出 |

## 复算（纯离线，≤1s，代码级 deadline 120s）
```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"
python "modules\模块14_崔判官系统\bench\f38b\v2\w50\theory_w50a.py"
# 或指定输出目录：
python "modules\模块14_崔判官系统\bench\f38b\v2\w50\theory_w50a.py" --out "test_reports\f38\f38b_w50_a_<UTC>"
```

## 器械自检（通过）
- DP vs 暴力枚举：`max|Δ|=1.78e-15`；DP 返回选集的直接 V_lost 覆盖 = DP 值：`max|Δ|=1.78e-15`（tol 1e-9，`all_match=True`）。
- 覆盖模型与冻结 §2 的 `V_lost = Σ_{u∈(s(t),t]} v(u)` 同构（value-累积距离）。

## 关键产物摘要
- **修正后核心命题**：q 相对 v 的**唯一增量信息** = `Δ_resid`（v-informed 基线，q̂=E[q|v]）；`q=f(v) ⇒ Δ_resid=0.000pp`（全 d）。raw `Cov(q,v)` **不是**预测量（与 Δ_resid 相关 −0.27；与 `1−R²(q|v)` 相关 +0.34）。
- **可判定剪枝界**：`Δ_clean ≤ H`（2016/2016 构型成立，`max(Δ−H)=0.0000pp`），`H = q(可覆盖∧value-oracle 未覆盖)/Σq`。
- **真实数据**：S3/S2k3 × tier × k∈{1,2} × d∈{1,3,6}，`H=0 ⇒ Δ_clean=0.00pp`（结构性零空间）；d=1 时 39.5–56.3% 的 q 质量滞留在 `v>d` 不可覆盖步；d=3 S2k3 及 d=6 全档饱和。
