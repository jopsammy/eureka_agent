# R17-A topology — 结构面（工作图 / 冲突 / 独立集 / 委派 / 调度）

> 四锚之一（结构面）。本文件定义**谁先谁后、谁并行、共享什么、失败回退到哪**。
> 结构纪律：组级契约由 group lead 冻结；叶不自闭合；组级交付物 = 可信 `D_total` + C2 产品接线 + 证据包。

---

## 1. 组级契约（冻结）

| 项 | 内容 |
|---|---|
| **交付物** | ①C2 产品接线（默认 ON，3 文件 + 测试）②真实代表树 valid ≥1（node≥10 / label>1）③C0 基线 + C2 paired（n≥21 valid）④`D_total` 首屏与 `<300ms` 判定 ⑤报告/GATE/arms/实施记录/台账 |
| **消费者** | 人类（[V] 产品 KPI 签收）、主线程（G2 closeout）、后续 build/label 支线（消费分解与残差） |
| **验收** | `spec.md §7` C0–C7 + `checklist.md` 硬闸门；独立复核（GN-004）不作闭合前提，但硬阻断须送达人类 |
| **基线** | R16.6 已证事实（`test_reports/r16_6/R16_6_GATE.json`）+ R15.5g/R15.5f 历史值；R17 自建基线必须同栈 paired 重测 |
| **失败回退** | 叶失败 → 回到组级「器械就绪」检查点；产品接线不变量失败 → 回滚对应区段后重测；树不成立 → `BLOCKED` 并如实报 |
| **依赖** | 隔离 dev 实例（自起）+ 专用 bridge + 隔离 kernel（自起）；共享核/桥只读 attach（当前 DOWN 时不代起） |
| **成本窗口** | 单案 ≤120s / 单批 ≤300s / stall ≤30s；实例 boot ~80s；资源门 avail≥6144MB |

---

## 2. 工作图（节点与边）

```
N0 group lead（中层，主线程调度者，不自闭合）
 ├─ W1  C2 产品接线（默认 ON）+ 单元测试/不变量      [纯代码，无 live]     已闭合
 ├─ W2  真实代表树（新 root + 现场多级子代理）+ 器械    [live]             树 PASS 11/3
 ├─ W3  测量：C0 基线 → C2 paired → 分解               [live]              0 对（结构性阻塞）
 ├─ W4  交付：报告 + GATE + arms 审计                  [交付]              已闭合（A1）
 └─ W5  独立复核（GN-004）                             [只读]              已闭合（0 硬 / 1 软）
```

**A2 追加（续批）**：

```
W6  root-stop 产品可见终态 marker（renderer）        [纯代码]            已闭合
W7  器械升级：A_main/B_render 时间戳 + 窗口 env       [live 器械]         部分（lease 不达 LeaseStore）
W8  n≥21 paired + 性能迭代                            [live，唯一实例]    待启动
W9  报告/GATE 更新 + GN-004 复核                       [交付+只读]         待启动
```

**边**：`W1 → W3`；`W2 → W3`；`W3 → W4`；`W3 → W5`；`W6 → W8`（`t_ui_root`）；`W7 → W8`（时间戳/窗口/配方）；`W8 → W9`。

---

## 3. 点级矩阵

| 节点 | 角色 | 可写面 | 禁写面 | 交付物 | 验收 |
|---|---|---|---|---|---|
| **N0** | 中层 / group lead | `.trae/specs/r17-dtotal-under-300/**`；`.trae/documents/…R17实施记录.md` | 产品代码、`test_reports/r17/**`（叶写，lead 只读复核） | 四锚、组级契约、整合结论、残差 | 叶独立验收 + 人类 [V] |
| **W1** | 叶（产品） | `useSubagentRunning.ts`、`AgentChat.tsx`、`subagentState.ts` + `__tests__` | `public/`、主进程、核、桥、`.trae/**` | 默认 ON 接线 + 测试 | typecheck + 单测 PASS |
| **W2** | 叶（live 树） | `test_reports/r17/{_harness,tree,instances}/**` | 产品代码、`public/`、核/桥源码 | harness + 代表树样本 | node≥10/label>1 + 器械自检 |
| **W3** | 叶（测量） | `test_reports/r17/{baseline,paired,decomp,causal,arms}/**` | 产品代码、`public/`、核/桥 | 基线/paired/分解 | n≥21 + 恒等式 + 不变量 |
| **W4** | 叶（交付） | `test_reports/r17/{REPORT.md,REPORT.html,GATE.json,arms/**}` | 产品代码、`public/` | 报告 + GATE | 首屏 D_total + 如实失败 |
| **W5** | 叶（复核） | 只读 + `test_reports/r17/independent_review.md` | 一切产品与证据原文 | 复核结论 | 独立读取原文 |
| **W6** | 叶（root marker） | `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts` / `terminalFacts.ts` 终端区段 + `__tests__` | `public/`、主进程、核/桥、module12 源码 | root 终态可见标记 + 测试 | root `data-state` 翻转 1 次 + 文案可见 |
| **W7** | 叶（器械） | `test_reports/r17/_harness/**`、`arms/instrument/**` | 产品代码、`public/`、核/桥、主进程契约 | `A_main/B_render` + 窗口注入 + 1 对 | 恒等式 ≤2ms；gate 命中率 |
| **W8** | 叶（n≥21 测量 + 迭代） | `test_reports/r17/{paired,decomp,causal}/**` | 产品代码（除 W6 已合入）、核/桥 | n≥21 paired + 每轮增益 | 不变量 + 分母纪律 |
| **W9** | 叶（交付 + 复核） | `test_reports/r17/REPORT.*`、`GATE.json`；GN-004 → `independent_review.md` | 产品代码、`public/` | 报告/GATE/复核 | 首屏 D_total；不判假 PASS |

---

## 4. 冲突图（写面/装置冲突）

| 冲突 | 双方 | 类型 | 处置 |
|---|---|---|---|
| CF-1 | W1 vs W3 | **写面冲突**：W3 需 C2 OFF 跑 C0 | W1 提供单行 override（`__eureka_c2='off'` / `EUREKA_C2='off'`），W3 只注入不写码 |
| CF-2 | W2 vs W3/W8 | **装置窗口冲突**：全机只允许 1 套重实例 | 串行；用完即释放 |
| CF-3 | W2/W7/W8 vs 共享面 | 共享核 23336 / 桥 8770 | 只读 attach；自起隔离 kernel + 专用 bridge |
| CF-4 | W1 vs W5 | **只读冲突** | W5 只读；缺陷回 W1 续接 |
| CF-5 | W4/W9 vs W3/W8 | **证据写冲突** | 汇总方只读原始证据 |
| CF-6 | 任何叶 vs 人类 Cherry 23333 / 他路实例 | 跨线资源 | 只按自起 PID 树清理；禁按名/端口杀 |
| CF-7 | W6 vs W7/W8 | 写面不相交（renderer vs harness） | 可并行 |
| CF-8 | W7 vs W8 | 共用 harness | 串行：W7 完成后 W8 只增不改核心 |
| CF-9 | W7 vs W8 | 唯一实例窗口 | 不得并存两套 dev 栈 |

---

## 5. 独立集与波次

| 波次 | 独立集 | 并行 | 依赖 | 说明 |
|---|---|---|---|---|
| **P1** | {W1, W2} | 并行 | 无 | 写面不相交（产品 vs 证据域） |
| **P2** | {W3} | 串行单点 | W1 + W2 | 唯一重实例窗口 |
| **P3** | {W4, W5} | 并行 | W3 | W5 读初稿独立复核 |
| **P4** | {N0 整合 + 人类 [V]} | — | P3 | 组级收口，不宣称全局闭合 |
| **P5** | {W6, W7} | 并行 | P4 | W6 renderer / W7 harness |
| **P6** | {W8} | 串行单点 | W6 + W7 | 唯一重实例窗口；n≥21 + 迭代 |
| **P7** | {W9 报告, GN-004 复核} | 并行 | W8 | A2 交付与复核 |

**并行理由**：同波次写面零交集、资源需求互斥（纯代码 vs live）；合并会拉长关键路径，净收益为负。
**不外置项**：四锚撰写与组级整合属 lead 职责，不下沉。

---

## 6. 委派台账（`task_id` 由各拉起方逐字捕获后回填）

| 节点 | `subagent_type` | 预期产物 | `actual_agent_id` | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|
| W1 | general | C2 默认 ON 接线 + 测试 | `ses_e0cf8db8affe3LxrMR4COdjTJ8` | `test_reports/r17/arms/c2/**` | 组级包 = C2 产品接线基线；owner=W1 | 回滚到 default-OFF | 已闭合 |
| W2 | general | harness + 代表树 | `ses_e0cf87119ffesKUAKLx4JwrbVP` | `test_reports/r17/tree/**` | 组级包 = 代表树与器械；owner=W2 | 回到器械就绪 | 已闭合（树） |
| W3 | general | baseline/paired/decomp | `ses_e0c6eeafcffee3p4k8Cq764zNe` | `test_reports/r17/paired/**` | 组级包 = 可信 D_total；owner=W3 | 回到 W2 valid 样本 | 未闭合（0 对） |
| W4 | general | REPORT/GATE | `ses_e0c18d00bffeF0M1qVeutHsT99` | `test_reports/r17/**` | 组级包 = 交付包；owner=W4 | 回到 W3 初稿 | 已闭合（A1） |
| W5 | GN-004 | 独立复核 | `ses_e0c2e9bccffeOdneKO4N1sPB6J` | `test_reports/r17/independent_review.md` | 组级包 = 复核；owner=W5 | —（只读） | 已闭合（A1） |
| W6 | general | root 终态 marker | `ses_e0c03d2e3ffe7lz3PJpLDBtDUz` | `test_reports/r17/arms/root_marker/**` | 组级包 = root 可见终态；owner=W6 | 回滚区段 | 已闭合 |
| W7 | general | 时间戳 + 窗口 + 1 对 | `ses_e0c037c23ffeeeaPnAPILCDPx7` | `test_reports/r17/arms/instrument/**` | 组级包 = 器械；owner=W7 | 回滚 harness | 未闭合（lease 不达 LeaseStore） |
| W8 | general | n≥21 paired + 迭代 | 待回填 | `test_reports/r17/{paired,decomp}/**` | 组级包 = 可信 D_total；owner=W8 | 回到 W7 配方 | 待启动 |
| W9 | general + GN-004 | 报告/GATE + 复核 | 待回填 | `test_reports/r17/REPORT.*` | 组级包 = 交付包；owner=W9 | 回到 W8 | 待启动 |

> 纪律：`actual_agent_id` 只能填 `task` 工具返回的真实 `task_id`。组级语义层 = 本 lead（中层，子代理承载）；叶有独立闭合不构成直派理由——本组多叶共享同一「可信 `D_total`」组级产物与同一装置窗口。

---

## 7. 共享面与资源调度

- **唯一重实例**：任一时刻最多 1 套 R17 dev 栈（vite/cdp/api + 专用 bridge + 隔离 kernel）；起前 `avail≥6144MB`。
- **offset 领用**：offset 70（vite 5243 / cdp 9403 / api 23403），专用 bridge 8781、隔离 kernel 23342；领用前实测空闲并登记。
- **共享核/桥**：只读 attach；owner 漂移 → `BLOCKED`。
- **清理**：finally 按自起 PID 树 `taskkill /PID <pid> /T /F`；清后复核端口 FREE + `orphans=[]`。

---

## 8. 拓扑复核触发点

批次开始/结束、C2 合入、代表树成立、paired 完成、出现新失败类别、资源变化 → 显式回答「串并行/深度/宽度/装置通道是否仍最优」；改变则调整并留痕，不变则继续。

---

## 9. R17-A2 拓扑追加（续批）

| 节点 | 角色 | 可写面 | 交付物 | 验收 |
|---|---|---|---|---|
| **W6** | 叶（root 终态 marker） | `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts` / `terminalFacts.ts` 终端区段 + `__tests__` | root 终态可见标记 + 测试/红先证 | root `data-state` 翻转 1 次 + 文案可见；子节点零回归 |
| **W7** | 叶（器械+窗口） | `test_reports/r17/_harness/**` | `atMs/confirmedAt` 消费 + env 注入 + 1 对验证 | 恒等式 ≤2ms；gate 命中率 |
| **W8** | 叶（n≥21 测量+迭代） | `test_reports/r17/{baseline,paired,decomp,causal}/**` | n≥21 valid、C0/C2 paired、逐项增益 | 不变量 + 红先证 + 分母纪律 |
| **W9** | 叶（交付+复核） | `test_reports/r17/REPORT.*`、`GATE.json`；GN-004 → `independent_review.md` | 报告/GATE/复核 | 首屏 D_total；不判假 PASS |

**波次**：P5 = {W6 ∥ W7}；P6 = {W8}；P7 = {W9 报告 ∥ GN-004 复核}。
**新冲突**：CF-7 W6（cherry renderer）vs W7/W8（harness）写面不相交；CF-8 W7/W8 共用 harness → 串行；CF-9 唯一实例窗口 → W7/W8 不得并存栈。

## 10. A2 台账

| 节点 | `subagent_type` | 预期产物 | `actual_agent_id` | 状态 |
|---|---|---|---|---|
| W6 | general | root 终态 marker | `ses_e0c03d2e3ffe7lz3PJpLDBtDUz` | 已闭合 |
| W7 | general | 时间戳消费 + 窗口 + 1 对 | `ses_e0c037c23ffeeeaPnAPILCDPx7` | 未闭合（lease 不达 LeaseStore → 核门包） |
| W8 | general | n≥21 paired + 迭代 | 待回填 | 待启动 |
| W9 | general + GN-004 | 报告/GATE + 独立复核 | 待回填 | 待启动 |

---

## 11. R17-A3 拓扑追加

| 节点 | 角色 | 可写面 | 交付物 | 验收 |
|---|---|---|---|---|
| **W10** | 叶（核 additive） | `modules/模块i_EurekaProkaryon/session/server.py`（仅 `_start_inline_gateway` 传参） | lease 接线 + 红先证 | 默认 30000 不变；env 生效；fencing 语义不变 |
| **W11** | 叶（只读 mark） | renderer 只读 mark 区段 + `__tests__`；必要时主进程只读插桩 | `D_commit/D_DOM` 可测 | mark 无副作用；有值或 `null+reason` |
| **W12** | 叶（n≥21 + 迭代） | `test_reports/r17/{paired,decomp,causal}/**` | n≥21 paired + 每轮增益 | 不变量 + 分母纪律 |
| **W13** | 叶（交付 + 复核） | `test_reports/r17/REPORT.*`、`GATE.json`；GN-004 → `independent_review_a3.md` | 报告/GATE/复核 | 首屏 D_total；不判假 PASS |

**波次**：P8 = {W10 ∥ W11}；P9 = {W12}（唯一实例窗口）；P10 = {W13 ∥ GN-004}。
**新冲突**：CF-10 W10（核源码）vs W11（renderer/主进程）写面不相交；CF-11 W12 需重新起实例以载入 W10 核改动（源码生效需新实例，不重启共享）。

## 12. A3 台账

| 节点 | `subagent_type` | 预期产物 | `actual_agent_id` | 状态 |
|---|---|---|---|---|
| W10 | general | G-LEASE-WIRE | `ses_e0b7f1a2cffend4DMS1oMhcSMQ` | 已闭合 |
| W11 | general | 只读 commit mark | `ses_e0b7ef175ffe1rTpM6iw7L8vDR` | 已闭合 |
| W12 | general | n≥21 paired + 迭代 | `ses_e0b622045ffeULj3e45hJdIzpA` | 未闭合（BLOCKED gate_hit_rate；R-PANEL） |
| W14 | general | R-PANEL 诊断 | `ses_e0b382d2effe1auSGsGxsWETz7` | 未闭合（闸门包 G-PANEL-LIST/REPARENT） |
| W15 | general | C0 t_main | `ses_e0b37f35effeT4LivNAGDUJObs` | 未闭合（闸门包 R-ROOT-NOOP） |
| W16 | general | 长窗 n≥21 | `ses_e0b1c797bffe0BHfsIa0xqEvt6` | 未闭合（DOM 1–9；n=1 operationalised；**HB-1 批墙超限**） |
| W13 | general + GN-004 | 报告/GATE + 复核 | `ses_e0ad5a8afffe17WUVNAawSTEpU` / GN `ses_e0ad57a26ffemy5VgsVgP77sso` | 已出报告；GN-004 A3 = 1 硬阻断（HB-1 时间墙）+ 高优先观察 |
