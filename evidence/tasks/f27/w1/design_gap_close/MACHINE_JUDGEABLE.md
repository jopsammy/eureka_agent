# f27 · CP-V 样例可机判性总表（Design 补齐批 · 2026-11-02）

> 配套：`CP_V_SAMPLES_V2.json`（判据定义）、`DISCRIMINATOR_MAP.md`（逐条改写）、`probe_output.json`（静态/判据级红绿）。
> **性质**：可机判性判定 ≠ 产品通过判定；本批**未起实例**，运行态三值见 §二。

---

## 一、11 样例总表

| # | 样例 | 可机判性 | 判据条数 | red 条数 | 观测手段 | 当前产品静态预期 | 不可判定原因 |
|---|---|---:|---:|---:|---|---|---|
| 1 | CPV-S1 fast-path | **可机判** | 14 | 4 | DOM | 预期绿 | — |
| 2 | CPV-S2 slow-path | **可机判** | 15 | 5 | DOM + FRAME + CSS | **主链预期绿；S2-C15 淡入预期红（`prefers-reduced-motion: no-preference`）** | 无（判据可执行）；产品缺 `REAL_FADE_IN` 实现 |
| 3 | CPV-S3 ghost-timeout | **可机判** | 12 | 4 | DOM + FRAME + UNIT | 预期绿 | — |
| 4 | CPV-S4 register-failure-cancel | **可机判** | 13 | 4 | DOM + FRAME + UNIT | 预期绿 | — |
| 5 | CPV-S5 restored-discard | **可机判** | 13 | 4 | DOM + FRAME | 预期绿（历史视图需进入归档/回放） | — |
| 6 | CPV-S6 cross-turn-reuse | **可机判** | 11 | 6 | DOM + UNIT | 预期绿 | — |
| 7 | CPV-S7 cancelled-terminal | **可机判** | 14 | 5 | DOM + UNIT | 预期绿 | — |
| 8 | CPV-S8 concurrent-intents | **可机判** | 13 | 4 | DOM + FRAME + UNIT | 预期绿 | — |
| 9 | CPV-S9 non-delegation | **可机判** | 9 | 4 | DOM | 预期绿 | — |
| 10 | CPV-S10 reload-no-preparing-flash | **可机判** | 6 | 3 | DOM + FRAME | 预期绿 | — |
| 11 | CPV-S11 intent-contract-payload | **可机判** | 6 | 5 | UNIT（+DOM 副证） | 预期绿（guard 已落地） | — |
| **合计** | **11** | **11** | **126** | **48** | — | **10 绿 / 1 红（S2-C15）** | **0** |

---

## 二、三值口径（必须分开读）

| 层面 | 三值 | 依据 |
|---|---|---|
| **判据形态可机判性** | **判据形态可机判（11/11；未执行）** | 每条 criteria 都有确定性 selector / 结构 / 等值 / 帧序 / unit 断言；`run_probe.py` 的 `V2-GREEN-01/02/03` 只校验**声明形态**（结构字段 / 无未实现锚点 / selector 可解析），**不等于已执行**。故不再自称「11/11 已验证」。 |
| **UNIT 类实跑（离线）** | **2 个样例族实测通过** | S6：`usageInstances.r9.test.ts`（10 tests）+ `archiveGrouping.r9.test.ts`（5 tests）全过；S11：`EurekaAgentService.R9Intent.test.ts`（13 tests）全过。仅覆盖 UNIT 判据底座，不覆盖 DOM/FRAME 端到端。 |
| **本轮运行态证据** | **当前不可判定（11/11 未执行）** | 本批**未起 offset 实例**、未连 CDP 9357 / 共享核 4096 / 桥 8770；没有真实 DOM 采样。`frame_probe_design.md §五` 给出窗口内一次性取证步骤 |
| **按现产品代码的静态预期** | **10 绿 / 1 红** | S2-C15：`REAL_FADE_IN` 生产 0；真实节点插入用 `clusterGrowIn` 700ms，svg 0% `opacity:0`（`ClusterTreeCanvas.tsx:1197-1202,1507-1509`）→ 首帧 opacity <0.6，**预期红**（属实现缺口，不是判据缺口） |

> **结论**：本批把「纸面可机判」修成了「判据可执行（离线）」；但**不得**把 11/11 可机判写成「11/11 产品通过」。S2-C15 的红是产品实现缺口（SUP-R9-05 的淡入子项），已在 `SUP_R9_DISPOSITION.md` 登记为「待实现 → Design 未闭合」。

---

## 三、不可判定原因分布

| 原因 | 样例数 | 说明 |
|---|---:|---|
| 缺失锚点（node-kind / turn-visibility / error-boundary） | **0** | 已全部改写为现存锚点/结构（`DISCRIMINATOR_MAP.md §二`） |
| 须帧级采样 | **0** | 已纳入 `FRAME` 判据；采样算法由 `run_probe.py` 红先证（`RED_FIRST.md`） |
| 产品实现缺失（REAL_FADE_IN） | **1 子项（S2-C15）** | 判据可执行，但按现产品预期红；不影响「可机判」计数，影响产品通过 |
| 需人类观感（本批无） | **0** | 本批不含主观观感判据；人类 [V] 归 CP-V-Value |

---

## 四、复算

```powershell
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
# 期望末行：results total=40 red=19 green=21 ok=40 failed=0
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\verify_selfcheck.py"
# 期望：MATCH 27/27
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f27\w1\design_gap_close\CP_V_SAMPLES_V2.json',encoding='utf-8'));print(d['summary'])"
# UNIT 实跑（离线，各自 cwd）：
#   modules/模块12_集群树可视化: node node_modules/vitest/vitest.mjs run src/__tests__/usageInstances.r9.test.ts src/__tests__/archiveGrouping.r9.test.ts
#   cherry-studio-v1.9: node node_modules/vitest/vitest.mjs run --project main src/main/services/agents/services/__tests__/EurekaAgentService.R9Intent.test.ts
```
