# R15 · CLOSURE_V2（闭合**候选**，含口径更正；不宣称闭合）

> ⚠️ 候选：闭合由主张者 + 人类裁决 + GN-004 独立复核。本中层不自称闭合。
> 证据根：`test_reports/f702/r15/{round8,round9,round10}/**`。

## 三组数据并列（R16）
| 数据集 | 结构 | n_valid | post_idle p50/p95/max | A-1(truth.terminal) | ≤6/instance |
|---|---|---|---|---|---|
| round9 clean（**已更正**） | 4 实例，**inst1 实 16 attempted/8 valid**（OFF+ON 同实例） | 26（8+6+6+6） | 34.5/~67/70 | — | **违反（inst1）** |
| round9 storm | 1 实例，预置 151 kernel sessions | 6 | 34.5/51.0/52 | — | ok(6) |
| **round10 strict6** | **4 实例 × 恰好 ≤6**（prereg 先于采样） | **24** | **31.0/57.35/60** | **24/24** | **PASS（每实例 6）** |

## 逐锚（判据原文 / 实测 / 三值 / 证据 / 口径更正）
### A-1「terminal 按 run 生效；旧 run 不封新 run；live 送达」
- **判据**：`(sessionId, runId)` 键；旧 run `_terminated` 不抑制新 run；两回合复用 trace。
- **实测（strict6）**：**truth.terminal present 24/24**（核侧真值，替代旧 `needle_found` 误标）+ live F20 frame 24/24 + canonical>0 24/24。**runId 对齐**：truth 导出仅含 `sid`+terminal `seq`，**无 `run_start_seq`** ⇒ `(sessionId, runId=rs<run_start_seq>)` 精确对齐 = **partial（当前不可判定该字段）**。
- **两回合/run 级复用**：本批未 live 重跑；**unit 级 run 级复活证据在案**（`EurekaAgentService.r15ConcurrentReuse.test.ts` 11/11 + E7 核 run 级复活契约闭合）。**live 两回合 = residual（方法：同 session stop→restart→stop，验 2nd run 不被 1st terminal 封口；需 run_start_seq 采集）。**
- **口径更正**：旧 `needle_found`（用户消息回声）→ 改 **truth.terminal**（核真值）。三值：**送达面 已证（truth 24/24）；run 级 live 复用 未测 → 整体 未闭合**。

### A-2「stop 解锁不来自 ageMs≥1200」→ **口径更正**
- **新判据**：`branch=fresh-confirm ∧ 末拍 confirm_poll(result=false) ∧ fallback=0`（不再用 age<1200 作判据——旧口径蕴含循环论证）。
- **实测（strict6）**：**24/24 满足**（all fresh-confirm、末拍 false、无 fallback/expired）。三值：**PASS（strict6）**。

### A-3「post_idle p95 ≤100」
- **实测（strict6）**：n=24，**p50=31.0 / p95=57.35 / max=60.0**（全<100）。三值：**PASS（strict6）**。（round9 storm p95 51 同向。）

### R16「n≥21 / clean+storm 分报 / ≤6 例实例 / seq·attr 分落 / HTML」
- **clean（strict6）**：n=24、**每实例 ≤6（PASS）**、p95 57.35、HTML 齐。**storm**：n=6（preseed 151，idle SSE 弱）。**seq/attr 分落**：已分写（round9 seq/attr）；**seq 全 null（既存事实）**、attr_seen 30/30。
- **clean 定义澄清**：**clean = kernel 会话面（sessions=0，fresh kernel DB）**；**renderer dev-64 userData 共享 457 cherry 会话（harness 硬编码 userData）= known limitation（renderer 非冷）**。
- 三值：**clean-arm 结构 PASS（strict6）、storm 已跑、seq 全 null 为既存、GN-004 复核待** ⇒ **R16 未完全闭合（候选）**。

## 汇总三值（候选）
| 项 | 三值 |
|---|---|
| A-1 送达(truth) | 已证 24/24；run 级 live 复用 **未闭合** |
| A-2(新口径) | **PASS（strict6 24/24）** |
| A-3 | **PASS（strict6 p95 57.35）** |
| R16 | clean 结构 PASS(strict6) + storm 已跑 + HTML + seq/attr；**seq 全 null 既存 / GN-004 待 ⇒ 未完全闭合** |

> **结论**：strict6 起 **A-2(新)/A-3 具备 PASS 数据（n=24, 每实例≤6, HTML）**；A-1 送达 truth 已证、run 级 live 复用待补；R16 结构（≤6/双臂/HTML）strict6 已正、seq 全 null 既存。**R15 整体 = 未闭合候选**；须 GN-004 复核 + 人类裁决。**不得据本文件自称闭合。**

---
## 附录3（round11 GN-004 二次复核整改，append）
### A-2 口径更正（撤 fallback 判据 + 补红先证）
- **撤销** allback=0 作判据 → **降为观察项**：case 级 fallback/expired = **0/24**；raw 日志**旁路 fallback 探针 10/24**（GN-004 观测，属探针旁路，**非停止解锁结算路径**）。
- **新判据** = 「结算拍 ranch=fresh-confirm ∧ 该拍 confirm_poll.result=false」× **24/24**（逐案表 ound10/strict6/a2_lastpoll.json）。
- **红先证（两跑）**：ound10/strict6/redfirst/{red.json,green.json} —— **RED_CONFIRMED**（4 反事实 fast/fallback/expired/result=true 均触发 AssertionError）+ **GREEN PASS**（24/24 实案）。→ 满足 rules-MDLT 两跑制。
- 三值：**A-2 = PASS（strict6，n=24，含红先证）**。

### A-1 表述更正（run_start_seq）
- **更正**：event_run_terminal.run_start_seq **字段存在**（CLOSURE_V2 旧称"不可判定字段"错误）；实测 **48 行 distinct={0}** ⇒ 字段存在但**值恒 0** ⇒ runId 不可区分。
- 三值：送达 **已证 24/24**；run 级 live **UNDECIDABLE**（harness 无 run2 tier + run_start_seq恒0）；机制=unit E7/r15ConcurrentReuse。

### MDLT 正式凭据缺口（登记残差，不自行改 skill 资产）
- 三组数据均 mdlt_gate=off / manifest=null（rules-MDLT §四.3）⇒ **不构成 MDLT 正式证据**。需 mdlt-machinery owner 登记 702_r15_* recipe 后经 --mdlt-gate hard 复跑方为正式凭据。**登记为残差，不改 .opencode/skills/****。

> 仍为**候选，不宣称闭合**；须 GN-004 复核 + 人类裁决。
