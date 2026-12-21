# W46 · d 映射实测组 · 收口（D_MAPPING_W46）

> **角色**：W46·d 映射组 **中层（group lead）**。产物=本 md；整合自两个叶 R0-a / R0-b。
> **召回记录（逐节点）**：`G0-zero-mask-meta-discipline-ritual`（中层，已加载并读 `references/middle-layer.md`）· `M4-ringofamphoreus`（单支线只读勘察，无共享面冲突）· `cross-branch-coordination`/TSL（共享面只读，未重启/未起实例）。
> **写面**：本 md + `test_reports/f38/f38b_w46_dmap/`（脚本/方案）；未改 `modules/**`、`public/**`、`.eureka/**`、夹具、契约、锚点。未起实例/端口、未碰核桥/Cherry、未跑 live。
> **三值纪律**：`[已证实]`=脚本直接算出并可复算；`[推断]`=由数值/机理推出未独立复核；`[当前不可判定]`=缺字段/缺数据/越界。**不宣称闭合**，不宣称产品可用。
>
> **子叶 task_id（逐字捕获自 task 工具返回）**：
> - R0-a = `ses_de455335dffeu6Eu75hODjzVzC`
> - R0-b = `ses_de45510a7ffeTv1Oe7orthOiIb`
> - 本中层自身 task_id = 当前不可判定（由上级链捕获）；不编造。

---

## §1 一句话结论

**离线不能给出 1m/2m/4m 三档实测映射曲线**——缺一整维数据：仓内无 `context_length/context_window` 字段、无任何 1m/2m/4m 样本，观测上下文上限 `prompt_tokens≈31,935`（比 1M 低约两个数量级）。`[已证实]`
**离线只能给「观测域（≈2.2k–32k tokens）内的 回合% ↔ d 区间」**（每回合 tool-event 经验分布的 CDF 反演，带 bootstrap CI）。`[已证实]`
**1m/2m/4m 三档必须最小 live 采集**：推荐档 **R = 78 回合/档 × 3 = 234 回合（≈60 case / ≈15 批 / ≤10h / ≈1.2–2.3M tokens）**；本轮**未执行任何 live**。`[推断]`（预算为估算）

---

## §2 回合的操作化定义 + 歧义登记

**本次操作化（离线代理）**：以 raw_replay 的 `type=="message.user"`（`data.role=="user"`）为界——一次注入 prompt 起、到下一次 `message.user` 前 = 一回合（prompt→next-prompt）。`[已证实]`（唯一显式、稳定、可复算的边界事件；`n=472 回合 / 93 会话`）

**歧义登记（T1 未闭合，不得假装闭合）**：
1. **回合 ≠ 人类回合键**：上述只是「prompt 交换回合」代理；规格明确 `T1 人类回合键缺`（`note.md:224`；`GROUP_CONTRACT.md:67`），故**回合定义当前不可判定**。
2. **window ≠ turn**：`step_trace` 的 `decision_event=="tool_event"` + `window_index` 是 **synthetic producer bench 的策略决策窗**（`PLAN_AUDIT_W45.md:23-24`；`note.md:1126-1130`），每 turn 至多一窗、空 turn 可能无窗，**不是人类回合**。
3. **`arm_step_summary.turns` 不可直接当回合数**：它是采集配置的 bench turn 数；10/93 臂与 `message.user` 数不一致（重试追加 prompt）。
4. **`d` 的计量单位未冻结**：同一回合内三种计数不同——U1 全部 `tool.call`（读+写+被拒写）、U2 成功 `write`、U3 策略 `decision_event`（per-k 实际消费单位）。三者不可混用（见 §3/§6）。

> **向主线程/人类的一行裁决请求**：请冻结「回合」= 人类回合（T1）还是 prompt 交换代理，以及 `d` 采用 U1/U2/U3 哪个单位——二者不冻结，映射自变量与因变量都未定。

---

## §3 数据可用性（字段 / n / 分布）

### 3.1 字段（file:line 级）
| 维度 | 是否存在 | 证据 |
|---|---|---|
| **上下文长度** | **无显式字段** | `context_length/context_window` 在 93 raw_replay + 102 step_trace + 102 summary 中 **0 命中**；无 1m/2m/4m 独立标记 |
| 上下文长度**代理** | 有 | raw_replay assistant `data.usage.prompt_tokens`（`n=1617`，min 1842 / p50 5715 / p90 17910 / **max 31935**）`[已证实]` |
| **回合边界** | **无显式 turn 键** | 可用切分事件 = `type=="message.user"`；T1 未闭合（见 §2） |
| 工具事件 | 有 | `data.tool_calls[]`；同序 `type=tool.call`/`tool.result`（`data.name/data.ok/data.tool_call_id`） |
| 策略决策点 | 有（非回合） | `step_trace`：`decision_event`/`window_index`/`step.seq`/`bytes_logical`（synthetic bench 窗） |

### 3.2 可用样本规模与「每回合 tool-event」分布 `[已证实]`（复算命令见 §4 末）
- 语料：**93 会话 / 472 回合**（每会话 p50=5 回合）。

| 口径 | n | p50 | p90 | p95 | max | mean |
|---|---|---|---|---|---|---|
| **U1 全部 tool.call / 回合** | 472 | **9** | 21 | **26** | 38 | 9.63 |
| **U2 成功 write / 回合** | 472 | **6** | 12 | **18** | 24 | 5.62 |
| U3 策略 decision_event/窗（k=1） | 67 | 6 | 12 | 12 | 18 | 7.18 |

- U1 直方图为**双峰+右偏**（峰值在 3 与 9；长尾到 27/38）——**非正态**，故只能用经验 CDF + bootstrap，不可正态近似。
- `step_trace` 行数（761）远少于 raw 成功写（2653）：producer 仅登记部分写步 + k>1 子采样 ⇒ **step_trace 不是 tool-event 完备计数**。
- F 分布形状校验：`<4k` 上下文档 p50=3 / `16–32k` 档 p50=22——**表面正相关，但属「回合内工具输出累积抬高上下文」的反馈混淆**（pearson=0.879 / spearman=0.848，n=415），**不是「上下文越大→工具越密」的外生律**。`[推断]`

---

## §4 若可行：映射（观测域「回合% ↔ d」区间）

> **性质**：这是**观测域（≈2.2k–32k tokens）内的经验区间**，非 1m/2m/4m 曲线。1m/2m/4m 见 §5。

**映射定义**：`f(d) = P(每回合 tool-event 数 ≥ d)`（回合被「至少一个检查点」覆盖的比例）。给定目标 `X%`，取**最小整数 d 使 `f(d) ≥ X`**（经验 CDF 反演）。`d` 为定值输入。`[已证实]`

| 目标回合占比 X% | d（U1：全部 tool.call） | d（U2：成功 write） |
|---|---|---|
| 50% | 9 | 6 |
| 80% | 16 | 9 |
| 90% | 21 | 12 |
| 95% | **26** | **18** |

- **bootstrap 95% CI（回合级重采样）**：U1 p50=[9,9]、p90=[19,22]、p95=[22,27]；U2 p50=[6,6]、p90=[12,18]、p95=[18,24]。`[已证实]`
- **d 单位未冻结**：上表 U1 与 U2 两套并列，不可混用。若策略吃的是 U3（decision_event），当前只能给 per-window 代理（k=1：p50=6/p95=12），且 **window≠turn** ⇒ `[当前不可判定]`。

### 4.1 关于「1m/2m/4m 三档」的诚实结论
- **三档实测支撑 = 无**：观测 max prompt_tokens=31935 ≪ 1M（缺口 96.8%）。`[已证实]`
- 唯一可辩护的三档形式 = **「上下文无关常量近似」**：即假设每回合 tool-event 分布不随 1m/2m/4m 变化、直接沿用 §4 区间。**这是假设，不是结论**——未在任何 ≥1M 上下文实测；观测域内 U1 与 tokens 的正相关是反馈混淆，不能外推。`[假设]`
- 若主线程要求单一定值 d：建议取三档保守并集 `d_unified(X)=max_C d_C(X)`（保证三档均 ≥X，代价=小档过度打点）；是否允许按档分别给 d 需裁决（见 §6）。

**复算命令**（离线、无 live、脚本内建 240s deadline，实测≈24s）：
```powershell
$env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent\test_reports\f38\f38b_w46_dmap\R0a\probe_r0a.py"
```
（本中层已复跑一次，输出与叶一致：U1 n=472 p50=9 p95=26；U2 p50=6 p95=18；max=31935；verdict=`interval_only`。）

---

## §5 若不可行：最小 live 采集方案（plan-only，本轮不执行）

> 完整方案 = `test_reports/f38/f38b_w46_dmap/R0b/R0B_PLAN.md`；本节为上层可读摘要。**本轮未执行任何 live**。

### 5.1 统计口径（“可接受”）
- 主判据：回合占比 95% CI 半宽 **≤5pp**（Wilson）；`μ_C`（每回合 tool-event 均值）bootstrap 95% CI **相对半宽 ≤10%**。
- 最低档退让：`μ_C` 95% CI 半宽 **≤2 tool-events**（只保方向/粗映射，显式标未达 ±5pp）。
- `s` 初值取 **4.5 tool-events/回合**（据 S2 窗写步分布 `{2:1,4:1,6:6,12:2,18:1}`，n=11，SD≈4.5）；**须 pilot n=8/档 重估**。

### 5.2 每档 n 与规模
| 档（精度） | n/档 ×3 档 | case 数（@≤4 回合/case） | 说明 |
|---|---|---|---|
| **M（μ±2 te）** | 20 ×3 = **60 回合** | 15 | 粗映射 |
| **R（μ±1 te，推荐）** | 78 ×3 = **234 回合** | 60 | 映射主用 |
| S（回合占比±5pp） | 138–384/档（p=.5 最坏 384） | 104–288 | 总 414–1152 回合，**不排单波** |

### 5.3 时长 / 成本 / 资源（三行）
- **wall-clock**（串行单栈、60s/回合+~30s/案启动）：M ≈1.7–2.2h（记 **≤3h**）；**R ≈6.5–8.5h（记 ≤10h）**；S ≈10–25h。
- **调用/规模**：M 15 case/≈4 批；**R 60 case/≈15 批**；token：M ≈0.3–0.6M、**R ≈1.2–2.3M**、S ≈2–12M（单价 f38 未记 → `当前不可判定`）。
- **资源门**：`avail≥6144MB`（目标 8192）、本波自栈 RSS **≤1GB**、**单案 ≤5min**、私栈私端口、`EUREKA_LEASE_TTL_MS=300000`；模型固定 `deepseek-flash`，密钥只读注入、不打印不落盘。

### 5.4 采样与回合边界设计（防「任务类型×上下文长度」混淆）
- **3(context 档) × 4(任务原型：只读重/3写/6写/混合读写) 区组**；**同一 replicate 跨三档跑同一任务套件**（配对），任务顺序轮转（拉丁方）→ A 与 B 正交。
- 回合边界：每回合首行注入唯一标记 `[R0B|c=<档>|task=<型>|rep=<r>|turn=<n>]`；边界=`session.idle/terminal`；去重键=`durable.seq`；边界后 **settle=2s** 再发下一回合；检测 `turns_sent vs turns_observed` 不齐即记 `prompt_merge`。
- 计数：按 `tool_call_id` 计**全部** completed 工具（含读步）；`write_rejected` 单列。
- **禁止**「同 prompt 重复 N 轮」当多样本（deepseek-flash 对重复任务会不再调工具，`ARMS_ACQ_W10_REPORT.md:25`）。

### 5.5 风险与切批
| 风险 | 处置 |
|---|---|
| **P-0：`1m/2m/4m` 单位在 f38 无定义** | 未确认 = `BLOCKED`；须先定是 (a) tokens 窗口 / (b) 配置档 / (c) 时长 |
| **P-1：X% 语义 & d 重置 vs carryover 未定** | 交上层/契约裁决；本方案 A（每回合重置）与 B（carryover）并列不择一 |
| **literal 1M/2M/4M 预填** | 每回合输入≈C ⇒ 20×(1+2+4)M=**140M input tokens** 且 4M 撞 5min 墙 → literal 预填**判不可行**；须 P-2 确认 provider 是否支持「配置档不预填」 |
| 租约过期（W40 `TTL=30s`） | 起核设 `EUREKA_LEASE_TTL_MS=300000`；每案自检 `lease_expired==0` |
| prompt 合并 / 空窗 / 读步不入 trace | settle=2s；计全工具；空窗案重发 1 次仍不达则弃案，不伪造 |
| 切批 | **≤4 回合/案、4 case/批**；批间按 PID/端口 owner 精确清栈 + 复测 avail |

---

## §6 未闭合项与解锁条件

**未闭合（三值 = 当前不可判定，除非注明）**
1. **1m/2m/4m 三档各自「每回合 tool-event」实测** —— 无任何 ≥1M 样本、无分档字段。`[当前不可判定]`
2. **人类的「回合」定义（T1）** —— 现只有 prompt 交换代理；human-turn key 未建立。`[当前不可判定]`
3. **`d` 的计量单位（U1/U2/U3）** —— 三者在同一回合内计数不同，未冻结。`[当前不可判定]`
4. **「X% 回合」语义 & `d` 每回合重置 vs 跨回合累加** —— 未裁决。`[当前不可判定]`
5. **`1m/2m/4m` 单位（tokens/配置档/时长）** —— f38 文档无定义。`[当前不可判定]`
6. **provider 对三档的支持与是否需预填** —— 未查（本组禁碰运行面）。`[当前不可判定]`
7. **任务混合权重来源**（决定单一 μ 还是分类型 T） —— 未定。`[当前不可判定]`

**解锁条件（缺一不可）**
- ① **建立人类回合键（T1）**：trace 显式记录 human turn 边界/ID 并冻结其与 window 的对应关系。
- ② **采集 1m/2m/4m 三档**真实/受控样本，每档给出每回合 tool-event 的 n 与分位（推荐档 R：78/档，见 §5）。
- ③ **冻结 `d` 单位**（U1/U2/U3）与 **X% 语义**（每回合资格 vs carryover），并确认「单一定值 d（三档保守并集）」还是「按档分别给 d」。
- ④ **确认 `1m/2m/4m` 单位**与 provider 支持；若 literal 预填不可行，采纳「配置档不预填」路径。
- ⑤ 若在此之前必须离线交付：只能以**「上下文无关常量近似」假设**形式给出 §4 区间，并做敏感性分析，**不得当作 1m/2m/4m 实测结论**。

**本组声明**：不宣称闭合；映射曲线在 1m/2m/4m 三档上 `当前不可判定`；是否进入 live、执行哪一档（M/R/S）、是否批准 >5min 特殊轮次，均由主线程/人类裁决。

---

## 附：产物清单
- 本收口：`.trae/specs/f38-b-cui-strategy-search/execution/E6/D_MAPPING_W46.md`
- R0-a：`test_reports/f38/f38b_w46_dmap/R0a/probe_r0a.py`、`r0a_findings.json`（已复跑一致）
- R0-b：`test_reports/f38/f38b_w46_dmap/R0b/R0B_PLAN.md`
