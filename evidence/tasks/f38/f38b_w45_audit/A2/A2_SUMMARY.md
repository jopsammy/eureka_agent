# W45-A2 · 灾点结构与 q 可分性（只读审计）

> 叶：W45-A2。产物：本文件 + `a2_report.json` + `a2_analyse.py`。
> 输入：`f38b_w15_calib_.../pooled_windows.jsonl` + 各 `step_trace.jsonl`（W15 真实 S2 画布）。
> 复算：`python test_reports/f38/f38b_w45_audit/A2/a2_analyse.py`

## 一分钟结论

- **coverage 的"灾点" = S2 臂全部 `tool_event` 步**（穷举，非随机抽样）：`consistency.py:2986-2987` / `w31_density.py:41`，`oracle_safe=set(canvas)`（`consistency.py:3022`）。
- **注入器的"灾点" ≠ coverage 灾点**：`inject.py` 是按冻结网格 `inject_seq`（`smoke_outcome.py:148` / `fixture_v3.py:98,111,112`）对**单点**施加 6 类故障的**器械**；`§4.1` 契约的灾点就是该单点。
- 于是 **"预测灾点"在 coverage 口径下无定义**：每个 `tool_event` 都是灾点，标签恒为 1（n=94, 正类 94, 负类 0）。
- q 的可预测信息：**0 bit**（恒标签 H=0；注入点对特征 AUC≈0.51 / MI 低于偏差地板）。
- 唯一"可预测"的是**位置/结构性**（窗口run首步），是定义性伪信号，不是内容风险。
- **隐含偏置**：canvas 全部是写步（bytes>0）；读步不在 trace，"灾点只在写步"成立。
- **构造污染**：canvas 混入 10/94 条 `s2k3` 稀疏记录（S2 自身隔三取一），非"全部步"的纯净总体。

## 关键数字（可复算）

| 量 | 值 |
|---|---|
| 灾点数 n / 窗 / 会话 | 94 / 20 / 10 |
| 灾点标签分布 | {1:94, 0:0} → H(y)=0 |
| 每窗 tool_event 数 | min=1, p25=2, 中位=6, 均值=4.7, p75=6, p95=6.3, max=12 |
| k1 稠密窗（16 窗） | 中位 6, 均值 5.25, max 12 |
| k3 稀疏窗（4 窗） | 中位 2, 均值 2.5, max 4 |
| 窗内步数 < k 的窗数 | k=2→2 窗；k=3→7 窗 |
| oracle@d1 | k=78/94, point=0.8298, Wilson lb=0.7413 |
| oracle 未覆盖=16 | 10=会话首步 + 6=窗口号断档首步；run 规则完美成立 |
| 注入网格命中画布 | 25/94 = 26.6% |
| MI(注入点; bytes三分位) | 0.0045 bit（插件偏差地板 0.0153 ⇒ 不可检出） |
| AUC(bytes→注入点) | 0.5055, CI95[0.371,0.643]; 5折均值 0.5102 |

## 证据锚（file:line）

- 灾点=全部 tool_event：`modules/模块14_崔判官系统/bench/f38b/consistency.py:2986-2987`, `:3007-3008`；`test_reports/f38/f38b_w31_density_20261126T124444Z/w31_density.py:41,46,66`
- oracle 全密度：`.../bench/f38b/arms.py:191-239`；random 同密度抽样 `:242-276`
- 注入是定点非 i.i.d.：`.../bench/f38b/inject.py:58-79,151-176`；网格 `.../f38b/smoke_outcome.py:148`, `.../f38b/fixture_v3.py:98,111,112`
- 契约灾点定义：`.trae/specs/f38-b-cui-strategy-search/execution/GROUP_CONTRACT.md:96-103`（§4.1）、`:199-210`（§6）
- 读步缺失/特征白名单：`.../bench/f38b/trace_loader.py:42-57,76-81`

## 三值

- 灾点=全部 tool_event（恒标签）：**已判定**。
- 注入点特征无关（上界≈0）：**已判定**（偏差地板内）。
- 真实每步故障概率/AUC：**UNDECIDABLE**（trace 禁 truth key，无自然故障标签）。
- canvas 混入 k3 的量化偏差：**UNDECIDABLE**（当前 W31 口径未拆分）。
