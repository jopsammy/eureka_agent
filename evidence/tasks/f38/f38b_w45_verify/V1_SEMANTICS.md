# V1 · `coverage@loss` 语义钉死 + S0@d1=.106 最小反例（W45·V1）

> 角色：叶（只读）。输入仅 `consistency.py` + `GROUP_CONTRACT.md` + W31 密度审计/证据 + 既有 trace 证据。
> 只读复算：`test_reports/f38/f38b_w45_verify/recompute_coverage_semantics.py`（离线读现有 `pooled_windows.jsonl` + `step_trace.jsonl`，不跑 bench、不注入、不起进程）。
> 证据落盘：`recompute_result.json`（本目录）。三值标注：**[已证实]/[推断]/[当前不可判定]**。

## 0. 复算自检（先证器械真的在算，非空跑）

- 复算 canvas 重建与发布数字一致：`n_canvas=94`、`n_windows=20`、`n_sessions=10`、全 `counted=True/verified=True`（94 条）——与 DENSITY_AUDIT_W31「20 窗/94 灾点」一致。
- 交叉核对：random 2/窗 seed7 `d1=69/94=0.7340` 与 DENSITY_AUDIT_W31 `random@2/窗 d1=0.734` 一致；S0 `d1=10/94=0.10638` 与 `.1064` 一致。**[已证实]**

## ① `coverage@loss` 精确定义（一句话 + file:line）

**一句话**：安全点 = `counted∧verified` 的决策记录；灾点 = `decision_event=="tool_event"` 的 step；对每个灾点 `(sid,w_f,seq_f)` 判「同会话、字典序严格更早 `(w,q)<(w_f,seq_f)`、且 `d_w≤d`」是否存在安全点；`coverage@loss(d)=存在率`（Wilson 下界另算）。**`loss` 单位 = 被回退丢失的完整窗口数（window-index 距离），不是写步/事件序号。**

- `loss/d` 单位：`d_w = w_f − r.window_index`（`r` 与灾点同窗则 `d_w=0`）；`d` 单位 = 完整窗口数 —— `GROUP_CONTRACT.md:100-101`。
- 四条件（同会话 / counted∧verified / 严格早于 / d_w≤d）：`GROUP_CONTRACT.md:100④`。
- 实现：`_w16_ind` 逐灾点扫安全点，严格早于判据 `consistency.py:2909`，`d_w` 计算 `:2911`，`d_w≤d` `:2912`；`_w16_cov=sum/n` `:2919-2922`。
- 安全点集合产生：真实臂 `safe=[r for r in recs if r.get("counted") and r.get("verified")]` `consistency.py:2984-2985`；灾点 `[r ... if r.get("decision_event")=="tool_event"]` `:2986-2987`。
- `counted⟺persisted∧verified`：invariant 在 `bench.py:118-122`（`counted = persisted and verified`，违规抛 `InvariantError`），契约声明 `GROUP_CONTRACT.md:85`。**估计器只消费 `counted∧verified` 字段**（`:2984-2985`），不自行复算 persisted。
- 口径注记：canvans 侧 oracle=`set(canvas)`、random=采样均**不查 counted**（`:3007-3008/3017-3022`）；本数据全 counted/verified 故数值无差，但口径不齐（见 ⑤）。

## ② S0 在 d=1 只有 .106 的机理 + 最小反例

**机理（两因，主因是放置方向 + d 单位 = 窗口距离）**：

1. **同窗恒 0**：S0 每窗唯一 checkpoint 置于 `window_close=max(seq)`（`consistency.py:3531-3532`，`winmax` 由 `:3495-3497` 取 `max(seq)`）。同窗任何灾点 `seq_f < max(seq)` ⇒ close 不严格更早 ⇒ `d_w=0` 分支永不计。复算：**S0 d=0 = 0/94**（与 `consistency.py:3464-3465` 注释一致）。**[已证实]**
2. **d=1 只能靠“紧邻前窗”**：d=1 下唯一可用的是**同会话、`window_index` 恰为 `wi−1`** 的前窗 close。复算未覆盖 84 条归因：首窗（会话内无前窗）**48** + 前窗间隔=2 **12** + 间隔=3 **24**；仅 10 条落在“前窗=wi−1”的窗里 ⇒ **10/94=.106**. **[已证实]**

**最小反例（1 会话 · 1 窗 · 1 灾 · 数值演算）**：窗 1，灾点 `(s,1,5)`，S0 close `(s,1,9)`。判据：`(1,9)<(1,5)`? 否 ⇒ 覆盖 0。**coverage@d1 = 0/1 = 0**。对照加一前窗：安全 `{(s,1,9),(s,2,9)}`、灾 `(s,2,5)` ⇒ 前窗 `(1,9)<(2,5)`、`d_w=1≤1` ⇒ **1/1 = 1**。即 S0 的符号完全由“灾点是否在同一窗”与“是否存在紧邻前窗”决定，与窗内其它点无关。

## ③ `oracle_k(窗内首个写步)` 是否 == `oracle_full`？

**成立，且强于问题所设：对 d∈{0,1,2,5,10} 逐灾点指示位完全相同（`n_diff=0`）。** 复算点估计：

| 集合 | d0 | d1 | d2 | d5 | d10 |
|---|---|---|---|---|---|
| 窗首单点 (min seq/窗) | 74/94 | **78/94** | 80/94 | 84/94 | 84/94 |
| oracle_full=set(canvas) | 74/94 | **78/94** | 80/94 | 84/94 | 84/94 |

- **机理（放置 + 度量结构，二者合一）**：对灾点 `(sid,w_f,seq_f)`——(a) 若 `seq_f>winmin(w_f)`：同窗窗首 `(w_f,winmin)<(w_f,seq_f)`、`d_w=0` ⇒ 必覆盖，额外点零贡献；(b) 若 `seq_f==winmin`（灾点即窗首）：同点不严格早于，只能由“同会话、`d_w≤d` 的前窗任一点”覆盖，而“前窗是否存在/距离”与选前窗哪个点无关。⇒ 指示位只取决于**哪些窗有安全点**，不取决于**窗内点数/位置**。故窗首 1 点与满密度等价，且任何“含窗首”的 k≥1 密度（介于首点与满集之间）亦等价。
- 这揭示**度量对窗内密度零敏感**；“放置优势”是它在窗级别上的表现（窗首即每窗的最小充分领先点），random 的密度响应只是“随机点逼近窗首/领先点”的概率效应，不是窗内加密本身有增益。**[已证实（本 canvas）]**

## ④ 度量是否匹配产品意图（固定 RPO 下少丢工作）？

**判定：不匹配（一般情形）[已证实]。** 该度量是 `P(∃ 安全点)` 的**二元存在性**，且 `d` 只按窗口计，**丢弃窗内位置**（`d_w=0` 不区分提前 1 步还是 100 步）。产品要的是“丢失工作量/时间”的大小。

**不等价数值例（度量饱和但实际丢失不同）**：会话窗 1..6，窗 6 灾点 `seq=2`。
- 策略 P（窗首）：点 `(6,1)` ⇒ `d1` 即覆盖；丢失 = 窗 6 的 `seq1` = **1 个 tool_event**。
- 策略 Q（只在窗 1 尾打点）：点 `(1,last)`，`d_w=6−1=5≤d5` ⇒ `coverage@d5=1`；丢失 = 窗 2..5 全窗（设 10 写/窗=40）+ 窗 6 `seq1` = **41 个写**。
- 两者 `coverage@d5` 同为 1（且 d5/d10 在本 canvas 上双双饱和到 84/94，1点/窗→满密度增量为 0），但实际丢失 1 vs 41。⇒ 度量饱和 ≠ 实际少丢工作。

**等价成立的条件（须同时）**：(i) 恢复恒成功（`B=1`，`C_d=A_d×B_d` 的 B 恒真）；(ii) 产品只关心“d 窗内是否存在可回滚点”（存在性），不关心丢失量级；(iii) 视任何同窗回滚为“零窗丢失”（认可丢弃窗内 step 粒度）。任一不成立即不等价；当前 `R0` 下 (i)(ii) 均未证明。

## ⑤ 画布语义与 §4.1 的一致性 + 读步纳入的影响

- **canvas 定义**：`[r ... if r.get("decision_event")=="tool_event"]`（`consistency.py:3007-3008`），即 **S2 臂自身的 `tool_event` 决策记录**（CC-1“real S2 写步稠密 canvas”，`GROUP_CONTRACT.md:137-139`）。**[已证实]**
- **与 PLAN §4.1「决策单位一律 step / tool_event / window 关闭事件」是否冲突**：**不构成直接违规，但存在代表性问题 [推断]**。§4.1 允许三类决策单位；本 canvas 只用 tool_event 一类：(a) `window_close`（合法决策单位、S0 原生单位）不作为 canvas 灾点/候选点（S0 仅以重建 safe 参与），故“窗关闭事件灾害”缺失；(b) canvas 是 **S2 自己的决策集**（混入 `s2k3_a` 等稀疏档），非“全写步穷举”；`pool S2 35 窗仅 20 窗可 join`（15 窗静默丢弃），且有 `window_index` 断档（gap=2 计 2、gap=3 计 4）——这正是 ② 中 S0 被压低的结构性来源。
- **读步纳入 canvas**：**当前不可判定 [当前不可判定]**。原因：`step_trace.jsonl` 只落“已产出的决策记录”（实测键无 `tool_kind`，S0 case 仅 `window_close`、S2 case 仅 `tool_event`），**根本不含读步行**；且按 `INV-B3`（`GROUP_CONTRACT.md:114`、`:85`）读步非持久写，**不得作安全点**。纳入读步作灾点还需新数据：**全窗逐 step trace（含只读窗）且每行带 `{step.seq, tool_kind(read/write), persisted, verified, bytes_logical}`**；缺此 ⇒ 只能 `UNDECIDABLE(caliber)`。定性方向（供参考、非结论）：补齐只读窗会填补 `window_index` 断档，可能改变 `d_w` 距离；但因读步不能当安全点、也不是“已丢工作”，对覆盖分子/分母的净效应不可预先定型。

## 附：口径残差（不作结论）

- S0 的 10/94 与窗首 78/94 均限本 W31 canvas（20 窗/94 点）；V9-holdout S2（47 窗）未复跑 ⇒ 不外推。
- 复算中 S0 重建 `winmax` 未另查 `counted∧verified`（镜像 `w31_density.py:47` 风格），本数据全 True 故数值无差；严格应加 `counted` 过滤（口径与 `arm_block` 齐）。
- `oracle_full` 此为 `set(canvas)`（不含 `arms.py:216-238` 的 pre-fault 安全点），与 `arm_oracle` 非同一物。
- 诚实披露：对 `execution/` 目录做关键词检索时，工具回显误命中 `E5/PLAN_AUDIT_W45.md` 片段；**本文件结论均由 `consistency.py` 代码 + 本目录独立复算得出，未引用、未采信该文任何数值/判断**。
