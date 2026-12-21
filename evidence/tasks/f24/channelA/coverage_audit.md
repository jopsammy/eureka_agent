# f24 · 通道 A · 覆盖审计（A-07 · coverage_audit.md）

> **锚位**：f24 Route A · 工作包 **A-07**（B4 审计批；依赖 M-05 映射表定稿 + A-01..A-06 六层输出）｜ **承载判据** = C-f24-2（矩阵三态无空格 + 以映射表为对照无漏）与 C-f24-6（器械自检 + 红先证）｜ 上游 = spec §六/§7、tasks L3-A-07、checklist §2.2、semantic_map §五/§七、channelA L0–L5 输出。
> **执行时点**：2026-10-20（+0800）｜ **执行方式**：**纯只读 + 只写 `test_reports/f24/channelA/m07/**` 与本文件**；未启动 dev / 核 / 桥 / CDP，未执行任何测试套件，未调 `question` / GN-004。
> **审计性质**：本文件回答「**覆盖矩阵是否无空格**」与「**映射表 A / A+B 条目是否有 L0–L5 承载**」；**不回答「当前是否全绿」**——绿态与零劣化复跑归 **A-08**。凡映射到的套件在 A-06 时点为红/不可判定者，本文件照实标注「承载存在、绿态待 A-08」。
> **机器可读结果**：`test_reports/f24/channelA/m07/audit_result.json`；红先证：`m07/selftest_result.{json,txt}`；审计器：`m07/coverage_audit.py`。

---

## 〇、结论摘要（先看这里）

| 项 | 结果 | 判定 |
|---|---|---|
| 矩阵规模 | **21 行 × 9 列 = 189 格** | ✅ 结构成立 |
| 空格 | **0** | ✅ 三态无空格（C-f24-2 空格判据通过） |
| 三态实算 | **✅ 49 / ⛔ 42 / ➖ 97**；另有 **➠ 1**（第 4 态） | ⚠️ 见 F-01/F-02 |
| 源表声明计数 | `✅ 68 / ⛔ 32 / ➖ 89`（B1 §一末行） | ❌ 与本体不符（F-01） |
| `➠` 格 | `19-c × K5 = ➠¹⁶`（X-6 待定） | ⚠️ 登记未闭合（F-02；待 B1 表维护批同步） |
| 映射目标 | 语义 21 + 坑 61 + 动作 71 = **153**；A **17** / B **87** / A+B **49** | ✅ 与 semantic_map §7.3 逐数一致 |
| 通道 A 覆盖 | **63 / 66**（A **14/17**；A+B **49/49**） | ⚠️ 3 条未覆盖 |
| 未覆盖 id | **OB-15、OB-22、OB-24** | 逐条理由见 §3.2（不虚报） |
| 红先证 | **RED 7/7 如期 `AssertionError`；GREEN 7/7 恢复 + 全局 GREEN 1/1** | ✅ 判据非恒真 |
| 器械自检 | 读文件 **59**、**869,104 B**；矩阵 189 格；映射 153 条；套件 48 个 | ✅ 观测动作确实发生 |
| 审计结论 | **覆盖审计完成；C-f24-2 未闭合**（3 条未覆盖 + F-01/F-02 待同步 + 绿态待 A-08） | **未闭合** |

---

## 一、输入、口径与复算入口

### 1.1 输入（逐项，均只读）

| # | 输入 | 路径 | SHA256（前 16） | 用途 |
|---|---|---|---|---|
| 1 | f13 覆盖矩阵审计表 | `.trae/documents/f13-infra-sweep/evidence/B1/02_覆盖矩阵审计表.md` | `E6304F63DBD9D5A7` | 21×9 矩阵三态 |
| 2 | f24 全工程语义映射表 | `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md` | `2C7FD14238CA34A3` | §五 三谱 153 条 + §七 分布 |
| 3 | A-00 runbook | `test_reports/f24/channelA/runbook.md` | — | L0–L5 层定义/分片 |
| 4 | L0–L5 输出 | `test_reports/f24/channelA/L0..L5/**` | — | 48 个唯一承载套件证据 |
| 5 | 白名单/归因 | `test_reports/f24/channelA/known_diffs.md` | — | 红项归因口径（不在本审计重裁） |
| 6 | 基线 | `test_reports/f24/baseline/**` | — | 数字链对照（供 A-08） |

### 1.2 口径

- **矩阵格值** = 该 CS × 该层/阶梯「是否已有可引证据的覆盖」；四类符号：`✅` 覆盖 / `⛔` 缺口 / `➖` 不适用（附理由上标）/ `➠` 第 4 态（待定登记，**三态契约不承认**）。
- **空格** = 格值为空字符串；**任何空格判红**。本审计另查：列数≠9、非法符号、`⛔` 缺缺口号、`➖` 缺理由上标、`➠` 多于 1 条。
- **覆盖映射** = 映射表条目 → **至少一个真实存在的 L0–L5 套件/case 证据**（文件存在 + 标记命中）。**承载存在 ≠ 当前绿**；红/绿归 A-08。
- **未覆盖** = 无任何 A 侧套件承载且**不冒充**（显式登记理由，不静默、不借用不相关套件凑数）。

### 1.3 复算入口（命令 + 期望）

```powershell
# 主审计（期望 exit 2：审计完成但存在未覆盖/finding；不是执行失败）
python -X utf8 test_reports/f24/channelA/m07/coverage_audit.py

# 红先证两跑制（期望 RED 7/7 fired + GREEN true + exit 0）
python -X utf8 test_reports/f24/channelA/m07/coverage_audit.py --selftest

# 源文件指纹
Get-FileHash ".trae/documents/f13-infra-sweep/evidence/B1/02_覆盖矩阵审计表.md" -Algorithm SHA256
Get-FileHash ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256
```

> **exit code 口径**：`0` = 全覆盖且无未闭合 finding；`2` = 审计完成但有未覆盖/未闭合 finding（**结果有效**）；`3` = 输入缺失/器械自检不成立/判据异常。本次 = **2**。

---

## 二、矩阵三态审计（21 × 9 = 189 格）

### 2.1 三态实算与空格

| 符号 | 数量 | 占比 | 说明 |
|---|---:|---:|---|
| ✅ 已有覆盖 | **49** | 25.9% | 含带脚注的部分覆盖（如 `✅⁴`、`✅¹¹`） |
| ⛔ 缺口 | **42** | 22.2% | 每格均带 `G-*` 缺口号，已转 `04_缺口清单` |
| ➖ 不适用 | **97** | 51.3% | 每格均带 `¹..¹⁶` 理由上标 |
| ➠ 第 4 态 | **1** | 0.5% | `19-c × K5`，三态契约外（F-02） |
| **合计** | **189** | 100% | **空单元格 = 0** |

**空格判据**：**通过**（189/189 非空；行数 21、列数 9、行 id 集与 `CS-01..18 + 19-a/b/c` 完全一致）。

### 2.2 逐行分布（21 行）

| CS | ✅ | ⛔ | ➖ | ➠ | 格数 |
|---|---:|---:|---:|---:|---:|
| 01 | 3 | 3 | 3 | 0 | 9 |
| 02 | 1 | 4 | 4 | 0 | 9 |
| 03 | 0 | 5 | 4 | 0 | 9 |
| 04 | 3 | 1 | 5 | 0 | 9 |
| 05 | 3 | 2 | 4 | 0 | 9 |
| 06 | 3 | 2 | 4 | 0 | 9 |
| 07 | 2 | 2 | 5 | 0 | 9 |
| 08 | 2 | 1 | 6 | 0 | 9 |
| 09 | 2 | 2 | 5 | 0 | 9 |
| 10 | 3 | 2 | 4 | 0 | 9 |
| 11 | 2 | 2 | 5 | 0 | 9 |
| 12 | 2 | 2 | 5 | 0 | 9 |
| 13 | 1 | 1 | 7 | 0 | 9 |
| 14 | 2 | 2 | 5 | 0 | 9 |
| 15 | 3 | 2 | 4 | 0 | 9 |
| 16 | 1 | 3 | 5 | 0 | 9 |
| 17 | 8 | 0 | 1 | 0 | 9 |
| 18 | 4 | 4 | 1 | 0 | 9 |
| 19-a | 1 | 1 | 7 | 0 | 9 |
| 19-b | 2 | 0 | 7 | 0 | 9 |
| 19-c | 1 | 1 | 6 | 1 | 9 |
| **合计** | **49** | **42** | **97** | **1** | **189** |

### 2.3 F-01｜源表「空格校验」声明计数与本体实算不一致（ATTRIBUTED，未闭合）

- **源表原文**（B1 §一末行）：`21 行 × 9 列 = 189 格，全部非空（✅ 68 / ⛔ 32 / ➖ 89；2026-09-23 B2 期勘误：CS-16 L1 由 ⛔ 修正为 ✅）`。
- **本体实算**：`✅ 49 / ⛔ 42 / ➖ 97 / ➠ 1`（合计 189）。
- **核对**：`68 + 32 + 89 = 189`，总数对得上，但三态**逐项均不符**；且声明行**未包含 `➠` 第 4 态**。这不是空格（空格 = 0），而是**源表声明行漂移**：声明值不可引用，复算以本审计实算为准。
- **可能成因（不臆断）**：声明行写于较早修订；后续 B2–B7 证据回填修改了格值但未同步统计行。**本审计只读，不改源表**。
- **处置**：登记 **F-01 未闭合**，交 B1 表维护方（f13 侧）同步；f24 侧引用矩阵统计时**只用本审计实算值**。

### 2.4 F-02｜`➠` 第 4 态（登记未闭合；X-6 待定条件已满足）

- **格**：`CS-19-c × K5 = ➠¹⁶`；源表脚注 ¹⁶：`➠ 待 B7 X-6（桥死态导出 null+reason）后按结果定值；当前归缺口清单 X-6 条目（不适用「最边缘」单独定值）`。
- **核实结果**：
  1. `➠` **不在 C-f24-2 的三态集合**（`✅/⛔/➖`）内 → 属**状态契约违约**；
  2. X-6 的待定条件**已满足**：f13 B7 `case63`（桥活基线导出→杀桥→死窗导出→断言→复起）在案，`semantic_map` case63 行 **`未归因 = 无`**（脚本实测 `x6_case63_found=true`）；
  3. 因此技术上可归 `✅`（已有覆盖：case63 四件导出 + `BRG state=FAILED + null/reason` + 复起恢复）。
- **处置**：**登记未闭合**（不冒充已闭合）——`➠` 不是合法终态，且 A-07 无权改 B1 表。建议 B1 表维护批将 `19-c × K5` 归 `✅` 并附 case63 证据；同步前该格**不计入**三态覆盖结论，也不计入 `⛔`/`➖`。
- **不选 `⛔`/`➖` 的理由**：`⛔` 需有未解缺口（X-6 已绿，不符）；`➖` 需「不适用」理由（X-6 恰是适用面，不符）。故只能「登记未闭合 + 建议 ✅」。

### 2.5 F-03｜标题口径笔误（INFO，既有登记）

B1 标题仍写「19 能力面 × 6 层 × 5 阶梯」，与本体 21 行 × 9 列不符。`semantic_map §3.1` 已登记为笔误算式（`19×6×5=570≠189`），本审计以 **21×9=189** 为准，不另立缺陷。

---

## 三、映射表 → 通道 A 覆盖

### 3.1 计数（可复算）

| 口径 | 总数 | 覆盖 | 未覆盖 | 覆盖率 |
|---|---:|---:|---:|---:|
| 通道 `A`（§5.2 坑，纯机械化） | 17 | **14** | **3** | 82.4% |
| 通道 `A+B`（§5.1 语义 21 + §5.2 坑 24 + §5.3 动作 4） | 49 | **49** | **0** | 100% |
| **合计（A + A+B）** | **66** | **63** | **3** | **95.5%** |

- 全表 153 条分布复核：`A=17 / B=87 / A+B=49`（与 `semantic_map §7.3` 逐数一致；脚本 `gate_channel_counts` 硬断言）。
- 每条目标条目均映射到 ≥1 个**真实存在**的套件/case（文件存在 + 标记命中）；**无「映射到不存在套件」**（selftest RED-6 已证该判据能红）。

### 3.2 未覆盖 3 条（逐 id + 理由，不虚报）

| id | 谱 | 通道 | 未覆盖理由 | 建议 |
|---|---|---|---|---|
| **OB-15** | 5.2 坑 | A | A 层无 dev 代理日志/时间线 fs 噪声套件；该坑是**观测噪声登记类**，不是机制套件对象。强行映射到 L5 时间线属牵强。 | 归 B 侧案卷或追加批（若需机判，新增「日志帧噪声计数」片）。 |
| **OB-22** | 5.2 坑 | A | A 层无 `typecheck:web` 分片（runbook L0–L5 未含 typecheck）；该坑属静态类型检查面。 | 追加批新增 **L0-e typecheck** 片（web/node 两腿）。 |
| **OB-24** | 5.2 坑 | A | A 层无 `typecheck:node` 分片（同上）。 | 与 OB-22 合并为 L0-e typecheck 追加批。 |

> 这 3 条**不是**「映射表漏登记」（它们在表内、四要素齐备），而是**通道 A 套件面缺口**。已按 C-f24-2「以映射表为对照无漏」判 **未闭合**，不得用「表内有条目」冒充「套件已覆盖」。

### 3.3 逐条映射表（66 条：A 17 + A+B 49）

> 列义：`承载套件/case` = 至少一个 L0–L5 套件 id（证据见 §3.4）；`承载方式` = 该套件如何承载该语义（直接 / 同族 / 环境面 / 静态守卫）。**承载存在 ≠ 当前绿**。

| id | 谱 | 通道 | 承载套件/case | 承载方式 | 结论 |
|---|---|---|---|---|---|
| CS-01 | 5.1 | A+B | L4-g1、L1-g-11、L3-a | L4 g1 单轮注入→核/UI；L1 AgentChat；L3 会话链 | 覆盖 |
| CS-02 | 5.1 | A+B | L4-g3、L1-g-70、L3-b | L4 g3 read+bash 工具链；L1 ToolDispatch；L3 写/deny 链 | 覆盖 |
| CS-03 | 5.1 | A+B | L4-g2、L1-g-59 | L4 g2 todowrite 两条；L1 PinnedTodoPanel | 覆盖 |
| CS-04 | 5.1 | A+B | L1-a-7、L3-b | L1-a-7 模块3 test_a3 63 用例（规则引擎）；L3 GN-004 真核 ④a deny | 覆盖 |
| CS-05 | 5.1 | A+B | L1-a-7、L2-b-1、L1-g-55 | L1-a-7 test_u3 Ec7AskGate；L2 U6 schema；L1 U6QuestionCard | 覆盖 |
| CS-06 | 5.1 | A+B | L1-a-7、L3-b、L2-b-1 | L1-a-7 test_u3/submission_store；L3 裁决/账本；L2 e22 路由 | 覆盖 |
| CS-07 | 5.1 | A+B | L1-a-3、L1-a-7、L2-a-2、L2-b-1 | L1-a-3 governance_submission；L1-a-7 madoka；L2 三型 + e22 | 覆盖 |
| CS-08 | 5.1 | A+B | L1-a-7、L2-b-1、L3-c | L1-a-7 madoka compiler/orchestrator；L2 e22 信封；L3 事务链 | 覆盖 |
| CS-09 | 5.1 | A+B | L1-a-6、L3-c | L1-a-6 test_u2_b2 等 checkpoint；L3 homura 子案（见 L3 §4-3） | 覆盖 |
| CS-10 | 5.1 | A+B | L1-a-8、L3-b、L3-c | L1-a-8 s3b_e2e/u5；L3 GN-004 链 + dual 双请示 | 覆盖 |
| CS-11 | 5.1 | A+B | L1-a-7、L3-c | L1-a-7 test_geass_agent_config；L3 geass 真实派发 | 覆盖 |
| CS-12 | 5.1 | A+B | L1-e-1、L1-g-63、L4-g3 | L1-e-1 SessionService 登记；L1 委派对抗日；L4 三方对账 | 覆盖 |
| CS-13 | 5.1 | A+B | L1-g-63 | L1 DelegationNxMAdversarial（N 层×M 并行） | 覆盖 |
| CS-14 | 5.1 | A+B | L1-c-1 | L1 m9 concurrency.6a4 风暴/并发族 | 覆盖 |
| CS-15 | 5.1 | A+B | L1-a-5、L5-b、L5-a | L1-a-5 timing 单测；L5 时序注入 I-01/06 + 故障注入 | 覆盖（承载红已归因） |
| CS-16 | 5.1 | A+B | L1-a-3、L2-a-2 | L1-a-3 governance_submission 召回单测；L2 同文件桥面 | 覆盖 |
| CS-17 | 5.1 | A+B | L0-a、L1-a-1、L2-c-2、L1-d-1 | L0 blackbox 契约；L1-a-1 test_u0_blackbox；L2 registry 投影；L1 m10 全量 | 覆盖 |
| CS-18 | 5.1 | A+B | L0-a、L1-g-42、L2-c-2 | L0 host_protocol 契约；L1 E7 门控对抗；L2 protocol 投影 | 覆盖 |
| CS-19-a | 5.1 | A+B | L1-g-21、L4-g3 | L1 historyPaging；L4 三方对账 | 覆盖 |
| CS-19-b | 5.1 | A+B | L1-g-64 | L1 ExecutionGroupSubagentVisibility（呈现序） | 覆盖 |
| CS-19-c | 5.1 | A+B | L4-g3、L2-d-1 | L4 K2C/C2K；L2 消费方 schema 全回路 | 覆盖 |
| D-1 | 5.2 | A | L0-d-3、L1-e-1 | L0 mock 守卫；L1 cherry main 186 文件收集成功 | 覆盖 |
| D-2 | 5.2 | A | L0-d-3、L1-e-1 | L0 mock 守卫；L1 pnpm 通路全量 | 覆盖 |
| D-3 | 5.2 | A+B | L1-g-21、L1-g-27 | L1 historyPaging + snapshotLoop（reload 回填） | 覆盖 |
| D-3a' | 5.2 | A+B | L1-g-21、L1-g-27 | 同族：历史分页/reload 回填消费方 | 覆盖（同族） |
| D-B4-A | 5.2 | A+B | L3-c | L3 contract target 域内执行链 | 覆盖 |
| D-B4-B | 5.2 | A+B | L2-b-1、L1-g-51 | L2 e22 裁决路由；L1 U6AdjudicationCenter 16T | 覆盖 |
| D-B5-1 | 5.2 | A+B | L1-g-68、L1-g-63 | L1 SubagentBlock + 委派对抗日 | 覆盖（同族） |
| D-B5-2 | 5.2 | A+B | L1-g-53、L1-g-48 | L1 U6AwaitingRecovery + AwaitingElsewhereBanner | 覆盖 |
| D-B6-A | 5.2 | A+B | L1-g-45、L1-g-46、L1-g-47 | L1 MarkdownPreview 三件（link/chip 渲染） | 覆盖 |
| D-B6-B | 5.2 | A+B | L1-g-43、L1-g-44 | L1 IdePanel 10T + IdePanelBatch3 13T（编辑器挂载） | 覆盖 |
| D-B6-C | 5.2 | A+B | L1-a-1 | L1-a-1 含 test_u0.py（桥 tool 帧链路） | 覆盖（同族） |
| D-B6-E | 5.2 | A+B | L1-g-42、L1-g-43 | L1 E7 门控对抗 + IdePanel 门控态 | 覆盖 |
| D-B6-F | 5.2 | A+B | L1-g-42 | L1 E7AdversarialBrowser（锁/写盘对抗） | 覆盖 |
| D-B7-A | 5.2 | A+B | L5-b、L1-e-1 | L5-b 重连；L1 main 冷启动订阅族 | 覆盖（同族） |
| OB-1 | 5.2 | A | L1-g-all | L1-g 逐文件 BATCH=1（81 分片，规避同进程挂死） | 覆盖 |
| OB-2 | 5.2 | A | L1-g-all | L1-g 预检 ghost=1（include 82/real 81） | 覆盖 |
| OB-4 | 5.2 | A | L3-a、L3-b、L3-c | L3 三片均单文件口径（规避 session fixture 次序效应） | 覆盖 |
| OB-5 | 5.2 | A | L1-e-1 | L1-e-1 带 filter 全量 186 文件 | 覆盖 |
| OB-10 | 5.2 | A | L4-preflight、L0-d-1 | L4 端口解析断言（5184/9344/23344/4096/8770）+ L0 live_kernel_port | 覆盖（环境面） |
| OB-13 | 5.2 | A | L0-d-1、L5-a | L0 live_kernel_port/guardian；L5 pre/post listen_owners 全 owner 快照 | 覆盖（环境面） |
| OB-14 | 5.2 | A | L5-b | L5-b I-03 超时 fail-closed / 中止语义 | 覆盖（同族） |
| **OB-15** | 5.2 | A | **—** | **无 A 承载套件** | **未覆盖** |
| OB-17 | 5.2 | A+B | L1-e-1 | L1 LoggerRotation（winston 轮转） | 覆盖 |
| OB-21 | 5.2 | A | L1-e-1 | L1-e-1 cherry main 全量收集/运行 | 覆盖 |
| **OB-22** | 5.2 | A | **—** | **无 A 承载套件（typecheck:web 不在 L0–L5）** | **未覆盖** |
| OB-23 | 5.2 | A | L2-a-1、L5-b | L2-a-1 SSE pool；L5-b I-01 断连重连 | 覆盖 |
| **OB-24** | 5.2 | A | **—** | **无 A 承载套件（typecheck:node 不在 L0–L5）** | **未覆盖** |
| OB-25 | 5.2 | A+B | L1-g-35、L1-g-64 | L1 委派区 Sessions.f20b3delegationArea + 可见性 | 覆盖 |
| OB-26 | 5.2 | A+B | L0-d-1、L5-a | L0 bridge guardian/supervisor 守卫；L5-a 私有桥 | 覆盖 |
| OB-27 | 5.2 | A | L4-preflight、L0-d-1 | L4 端口事实面断言；L0 live kernel port 守卫 | 覆盖（环境面） |
| OB-28 | 5.2 | A+B | L1-g-44 | L1 IdePanelBatch3（E21 reveal/树） | 覆盖 |
| D-B75-A | 5.2 | A | L1-g-11、L1-g-68 | L1 AgentChat 32T + SubagentBlock 11T（import 守卫同族） | 覆盖 |
| D-T9-1 | 5.2 | A+B | L0-d-1 | L0 六守卫含 start_dev 无窗/端口守卫 | 覆盖 |
| D-T9B-1 | 5.2 | A+B | L2-a-1 | L2 桥历史端点 502/空响应语义 | 覆盖 |
| D-T9B-2 | 5.2 | A+B | L1-g-73 | L1 字段级幂等 6T | 覆盖（同族） |
| D-T9B-3 | 5.2 | A | L1-g-73、L1-e-1 | L1 BlockFieldLevelIdempotency 6T；L1 main 全量 | 覆盖 |
| D-T9C-1 | 5.2 | A+B | L1-g-63 | L1 委派生命周期呈现族 | 覆盖（同族） |
| D-T9C-2 | 5.2 | A+B | L1-e-1、L2-d-1、L1-g-38 | L1-e-1 SessionService 全量；L2 safeParse 全回路；L1 Sessions 9T | 覆盖 |
| D-T9D-1 | 5.2 | A+B | L1-g-64、L1-g-63 | L1 子会话可见性 31T + 委派对抗日 | 覆盖 |
| D-T9D-2 | 5.2 | A+B | L1-g-43、L1-g-45 | L1 IDE 面板 + Markdown link 呈现 | 覆盖 |
| D-T9H-1 | 5.2 | A+B | L0-d-1 | L0 bridge guardian 守卫（6 件之一） | 覆盖 |
| case40 | 5.3 | A+B | L1-g-45 | L1 MarkdownPreview.f21e1（role=link/chip 跳转） | 覆盖 |
| case45 | 5.3 | A+B | L1-g-42 | L1 E7AdversarialBrowser（三通路对抗） | 覆盖 |
| case47 | 5.3 | A+B | L1-g-43、L1-e-1 | L1 IdePanel 10T + main 全量（s0402 E2E 同族） | 覆盖（同族） |
| case51 | 5.3 | A+B | L5-a | L5-a 私有桥重启/投影重建 | 覆盖 |

### 3.4 套件证据目录（实际承载 48 个唯一 id；文件存在 + 标记命中）

> 下表按层列出**可解析路径**（供人工核对）；实际被 66 条映射命中的唯一 id = **48**（脚本 `selfcheck.suites_verified`）。表中少量同层路径为家族引用（如 `L1-a-1 … L1-a-8` 的落点形态），不代表每条都被本表映射命中；命中关系以 §3.3 为准。

| 层 | 套件 id | 证据路径（相对工程根） | 自检标记 |
|---|---|---|---|
| L0 | L0-a | `test_reports/f24/channelA/L0/L0-a.txt` | `collected 114` |
| L0 | L0-d-1 | `test_reports/f24/channelA/L0/L0-d-1_py_guards.txt` | `collected 42` |
| L0 | L0-d-3 | `test_reports/f24/channelA/L0/L0-d-3_cherry_mock_guard.txt` | `test_files_total` |
| L1 | L1-a-1 … L1-a-8 | `test_reports/f24/channelA/L1/L1-a-N.txt` + `L1-a-N.collect.txt` | 运行 `### status=` + 收集 `collected` |
| L1 | L1-c-1 / L1-d-1 / L1-e-1 | `.../L1/L1-c-1.txt` / `L1-d-1.txt` / `L1-e-1.txt`（+ `.full.txt`） | `### status=OK` + full `Test Files` |
| L1 | L1-g-11、21、27、35、38、42、43、44、45、46、47、48、51、53、55、59、63、64、68、70、73 | `test_reports/f24/channelA/L1/L1-g-NN.txt` | `### status=` |
| L1 | L1-g-all | `test_reports/f24/channelA/L1/L1-g_precheck.txt` | `include=82/real=81/ghost=1/shards=81` |
| L2 | L2-a-1、L2-a-2 | `.../L2/L2-a-1.txt` / `L2-a-2.txt` | `### exit_rc` |
| L2 | L2-b-1 | `.../L2/L2-b-1.txt` | `### status=OK` |
| L2 | L2-c-2 / L2-d-1 | `.../L2/L2-c-2.txt` / `L2-d-1.txt` | `Test Files` |
| L3 | L3-a / L3-b / L3-c | `.../L3/L3-a.txt` / `L3-b.txt` / `L3-c.txt` | `1 passed` / `1 failed`（已归因） / `3 passed` |
| L4 | L4-g1 / L4-g2 / L4-g3 | `.../L4/cases/g1.json` / `g2.json` / `g3.json` | `verdict=PASS`（g2 携 UI 待核登记） |
| L4 | L4-preflight | `.../L4/run_l4_results.json` | `preflight.ports.ok=true` + 五口等值 |
| L5 | L5-a / L5-b | `.../L5/L5-a.txt` / `L5-b.txt` | `### status=`（红已归因） |
| L5 | L5-c | `.../L5/L5-c.txt` | 条件片登记（A-06 时点「当前不可判定」） |

> **L5-c 补充**：`known_diffs.md §九` 记载 CG-C3 已以 SI 私面（24096/28770）完成 F-KILL-KERNEL / F-KILL-BRIDGE 并转绿；那是**后续批证据**，不改变 A-06 原始登记的时点事实。本审计既不把它算作「A-06 已执行」，也不重复计入覆盖计数。

---

## 四、盲区扫描与反向验证（≥3 格；实测 5 格 + 2 判据）

> **方法**：对矩阵原文做**内存内变异**（不落盘、不改源文件），运行同一 `matrix_gate` 判据；**RED = 变异后必须抛 `AuditError`**；**GREEN = 恢复原文后必须通过**。脚本 = `m07/coverage_audit.py --selftest`；原始记录 = `m07/selftest_result.json` / `.txt`。

| # | 盲区/变异 | 变异内容 | RED 期望 | RED 实测消息 | GREEN 恢复 |
|---|---|---|---|---|---|
| 1 | 空格 | CS-01 × L1 置空 | 空单元格 | `空单元格：01 × L1` | ✅ 通过 |
| 2 | 行缺失 | 删除 CS-13 整行 | 行数 21→20 | `矩阵行数 20 != 21` | ✅ 通过 |
| 3 | 非法四态 | CS-17 × K1 改 `❓` | 非法符号 | `非法状态符号：17 × K1 = '❓'` | ✅ 通过 |
| 4 | `➖` 缺理由 | CS-01 × K3 改 `➖`（去上标） | 缺不适用理由 | `➖ 缺不适用理由上标：01 × K3 = '➖'` | ✅ 通过 |
| 5 | `➠` 重复 | CS-19-b × K5 改 `➠⁵` | 第 4 态 >1 | `➠ 第 4 态数量 2 > 1` | ✅ 通过 |
| 6 | 映射套件不存在 | 将映射指向 `L1-g-999` | 未知套件 | `未知套件 id：L1-g-999` | ✅ 通过 |
| 7 | 通道分布漂移 | D-1 的通道 `A` 改 `B` | 分布 ≠ 17/87/49 | `通道分布 {'A':16,'B':88,'A+B':49} != {'A':17,'B':87,'A+B':49}` | ✅ 通过 |

**判定**：**RED 7/7 fired + GREEN 7/7 恢复 + 全局 GREEN 1/1**。判据**非恒真**；盲区格（空格/非法态/缺理由/重复 `➠`）均能被抓出。

---

## 五、红先证与器械自检

### 5.1 红先证（两跑制）

| 跑 | 命令 | 结果 |
|---|---|---|
| RED | `python -X utf8 test_reports/f24/channelA/m07/coverage_audit.py --selftest`（内部 RED 段） | **RED 7/7** 如期 `AssertionError`（见 §四） |
| GREEN | 同上（内部 GREEN 段） | **GREEN 7/7**（逐案恢复）+ **全局 GREEN 1/1**（原文矩阵 + 通道分布均通过） |
| 判定 | — | **判据非恒真 ✅**（任一恒真会使对应 RED 不 fired） |

### 5.2 器械自检（观测动作发生性）

| 项 | 值 | 说明 |
|---|---:|---|
| 读取文件数 | **59** | 2 个输入 + 48 个套件 id（含 6 个 L1-a collect + 3 个 L1 full 附档；按绝对路径去重后） |
| 读取字节数 | **869,104 B** | 全部 `io.open(..., encoding='utf-8')` 实读 |
| 矩阵行 / 格 | **21 / 189** | 非零，行 id 集严格匹配 |
| 映射条目 | **153** | 三谱全表解析成功 |
| A / A+B 目标 | **17 / 49**（=66） | 与 §7.3 一致 |
| 套件验证数 | **48** | 每个映射 id 均命中文件 + 标记 |
| 矩阵 SHA256 | `E6304F63DBD9D5A7…` | 输入指纹 |
| 映射 SHA256 | `2C7FD14238CA34A3…` | 输入指纹 |

**自检结论**：观测动作**确实发生**（文件实读、计数非零、哈希在案）；不存在「读了空文件/0 行却报绿」的器械假绿。若任一计数为 0，脚本直接 `exit 3`（`selfcheck.nonzero=false` → `AuditError`），不产出结论。

### 5.3 资源与红线合规

- **未启动** dev 实例 / 核 / 桥 / CDP；**无子进程**；纯文件 IO，单次运行 < 5s（远低于 §4.16 v32 5min 与脚本 deadline）。
- 写面仅 `test_reports/f24/channelA/m07/**` + 本文件；**未改** `public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`、`opencode/**`、`.trae/specs/f24-*/`（含 B1 源表只读）。
- 无可见窗（无 spawn）；无 `question` / GN-004 调用。

---

## 六、诚实边界与未闭合清单

### 6.1 未闭合（显式，不得读作通过）

| # | 项 | 性质 | 为什么未闭合 | 下一步 |
|---|---|---|---|---|
| 1 | **3 条 A 侧未覆盖**：OB-15 / OB-22 / OB-24 | 套件面缺口 | A 层无对应套件（日志噪声 / typecheck:web / typecheck:node） | 追加批新增 L0-e typecheck 片 + 日志噪声片，或人类裁定不纳入 |
| 2 | **F-01 源表声明漂移** | 源表维护 | B1「空格校验」行 `68/32/89` ≠ 本体 `49/42/97` | B1 表维护批同步统计行（A-07 只读） |
| 3 | **F-02 `➠` 第 4 态** | 状态契约违约 | `19-c × K5` 非三态；X-6 case63 已绿但表未同步 | B1 表维护批归 `✅` 并附 case63；同步前登记未闭合 |
| 4 | **C-f24-2 全绿** | 判据整体 | 本审计只证「覆盖/无空格」；A-06 时点仍有已归因红（L0-a 9F / L1 7 red / L2 4 red / L3-b 1 red / L5 红族），绿态与零劣化归 **A-08 复跑** | A-08 按 `known_diffs.md §八` 现行口径复跑并给出绿/红数字链 |

### 6.2 本审计不覆盖的边界

- **不重跑**任何套件：覆盖 = 「承载套件证据存在」，不是「刚跑过且绿」。A-08 才能回答「当前是否绿」。
- **不重裁** `known_diffs.md` 的归因：L3-b ④a（E3 全平齐）、L5-a/L5-b（reanchor × 共享核）、L1-e providersReadFailure（P1）、FV-2（P2 活账）、P4（治理红线）等均按既有归因引用，不在此翻案。
- **不改映射表**：`semantic_map.md` 已于 **V-f24-3（2026-10-20）人类批准知悉并冻结**；本审计只读解析，不改一条、不追加 §八。
- **不把 `➠` 算入 ✅/⛔/➖**：三态统计只统计三态；`➠` 单列。
- **不把 `L5-c` 后续 SI 绿证**算作 A-06 当时已执行；两件事分列。
- **映射的「同族」项**（D-3a' / D-B5-1 / D-B6-C / D-B7-A / D-T9B-2 / D-T9C-1 / case47 / OB-14 / OB-10 / OB-13 / OB-27）为**同族/环境面承载**，非原始探针逐字复跑；已在表中显式标注，供 R-05/GN-004 复核。

### 6.3 与 C-f24-2 的对照

| C-f24-2 要求 | 本审计结果 |
|---|---|
| L0–L5 分层齐备 | ✅ A-00 runbook 六层；A-01..A-06 均有输出 |
| 覆盖矩阵无空格（三态） | ✅ 0 空格；⚠️ 但存在 1 个第 4 态 `➠`（F-02 登记未闭合） |
| 每案红先证 + 器械自检 | ✅ 本审计 RED 7/7 + GREEN；六层各自 A-01..A-06 已有红先证（见各 summary） |
| 以映射表为对照无漏 | ⚠️ **63/66**，3 条未覆盖（OB-15/22/24） |
| **总体** | **未闭合**（覆盖审计完成，缺口已定位；不得宣称 C-f24-2 已闭合） |

### 6.4 当前不可判定项（显式；不得把「未执行」写成通过）

| 项 | 判定 | 缺什么 / 后续 |
|---|---|---|
| **L5-c 共享面故障注入（A-06 时点）** | **当前不可判定**（A-06 原始登记） | 缺「自起私有栈 + 非共享 4096/8770」窗口（共享面禁单方杀）。后续 **CG-C3** 已以 SI 私面（24096/28770）完成 F-KILL-KERNEL / F-KILL-BRIDGE 并转绿（`known_diffs.md §九`），但那是**后续批证据**，不计入 A-06 当时已执行，也不改变本审计的覆盖计数。 |
| 其余矩阵格 / 映射项 | 可判定 | 无。矩阵格值均可读；映射承载套件均有文件 + 标记证据。 |

> 本审计**没有**把任何「未执行」写成「通过」：L5-c 单列，3 条未覆盖单列，`➠` 单列，源表声明漂移单列。

---

## 七、复算命令与关键数字（一处可复算）

```powershell
# 1) 主审计（exit 2 = 审计完成但有未覆盖/finding）
python -X utf8 test_reports/f24/channelA/m07/coverage_audit.py
# 期望 stdout: matrix_counts ✅49/⛔42/➖97/➠1; blanks=0;
#              map A17/B87/A+B49; coverage covered=63 uncovered=3;
#              selfcheck 21/189/153/48 suites/59 files/869104B; verdict 未闭合

# 2) 红先证（exit 0 = RED 7/7 + GREEN true）
python -X utf8 test_reports/f24/channelA/m07/coverage_audit.py --selftest

# 3) 机器可读结果
Get-Content test_reports/f24/channelA/m07/audit_result.json -Raw | ConvertFrom-Json |
  Select-Object -ExpandProperty matrix
```

**关键数字链**：`21 行 × 9 列 = 189 格`；`✅49 + ⛔42 + ➖97 + ➠1 = 189`；`空格 0`；`153 条 = 语义21 + 坑61 + 动作71`；`A17 / B87 / A+B49`；`目标 66 = A17 + A+B49`；`覆盖 63 / 未覆盖 3`；`RED 7/7 + GREEN 7/7 + 全局GREEN 1`；`59 文件 / 869,104 B / 48 套件`。

---

## 八、三段交接（rules-5 §二）

- **(1) 工程过程**：读 spec §六/C-f24-2、tasks L3-A-07、checklist §2.2、semantic_map §五/§七、B1 矩阵、channelA L0–L5 输出与 known_diffs → 写 `m07/coverage_audit.py`（矩阵门 + 通道分布门 + 48 套件证据验证 + 66 条映射 + 红先证）→ 先跑 `--selftest`（RED 7/7 + GREEN）→ 再跑主审计（exit 2）→ 核实 `➠` 与 X-6 case63 → 产出 `audit_result.json` / `selftest_result.*` / 本文件。
- **(2) 交接状态**：**A-07 覆盖审计已执行完成；未闭合**。矩阵空格判据通过（0/189），但源表声明计数漂移（F-01）、第 4 态 `➠` 未同步（F-02）、A 侧 3 条未覆盖（OB-15/22/24）；C-f24-2 整体未闭合，绿态待 A-08。**未越级宣称闭合**。
- **(3) 最终结果**：产物 = 本文件 + `m07/coverage_audit.py` + `m07/audit_result.json` + `m07/selftest_result.json` + `m07/selftest_result.txt`。核心结论：**189 格 0 空格；实算 ✅49/⛔42/➖97/➠1；映射 153 条（A17/B87/A+B49）；A 侧覆盖 63/66（A 14/17、A+B 49/49）；未覆盖 OB-15/OB-22/OB-24；RED 7/7 + GREEN；器械自检 59 文件/869,104B/48 套件**。

---

*文件：`test_reports/f24/channelA/coverage_audit.md`｜产出：f24 A-07（2026-10-20）｜状态：审计完成，未闭合（3 未覆盖 + F-01/F-02 待同步 + 绿态待 A-08）*
