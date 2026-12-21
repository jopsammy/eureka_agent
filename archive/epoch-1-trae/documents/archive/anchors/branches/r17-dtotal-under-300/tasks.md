# R17-A tasks — 执行面（批次 / [P] 组 / 三值状态 / 台账 / 回退点）

> 四锚之一（执行面）。顺序不得替代 `topology.md` 的结构；判据不得替代 `checklist.md` 的硬闸门。
> 状态三值：`已闭合` / `未闭合` / `当前不可判定`（禁止二值化）。

---

## 1. 批次表（R17-A 首轮）

| 批次 | 子项 | 节点 | [P]组 | 前置门 | 产出 | 状态 |
|---|---|---|---|---|---|---|
| **P0** | 四锚 + 组级契约冻结 | N0 | — | 人类 R17-A 授权 | 本目录 4 文件 + note | **已闭合** |
| **P1a** | C2 产品接线（默认 ON） | W1 | **P1** | P0 | 3 文件接线 + 单行 OFF override | 已闭合 |
| **P1b** | C2 单元测试 + 不变量 | W1 | **P1** | P1a | 测试 PASS 输出 | 已闭合 |
| **P1c** | 真实代表树 bring-up | W2 | **P1** | P0 | harness + 配方 | 已闭合 |
| **P1d** | 代表树 valid ≥1（node≥10/label>1） | W2 | **P1** | P1c | 树 PASS 11/3 + 器械自检 | 已闭合（树） |
| **P2a** | C0 基线（observer OFF，代表树） | W3 | **P2** | P1a + P1d | `baseline/**` | 未闭合（1 valid，n=1） |
| **P2b** | C2 vs C0 paired（7→21 对） | W3 | **P2** | P2a | `paired/**` | 未闭合（0 对） |
| **P2c** | 逐项优化迭代 | W3 | **P2** | P2b | 每轮增益 | 未闭合（测量链受阻） |
| **P3a** | 独立复核 | W5 | **P3** | P2 初稿 | `independent_review.md` | 已闭合（A1；0 硬 / 1 软） |
| **P3b** | 报告 + GATE + arms 审计 | W4 | **P3** | P2 + P3a | `REPORT.{md,html}` + `GATE.json` | 已闭合（A1） |
| **P4** | 组级整合 + 人类 [V] | N0 | — | P3 | 组级交付声明 + 残差 | 未闭合（待 A2 数据） |
| **G2** | 主线程 closeout 写 `current-note.md` | 主线程 | — | P4 | current-note 七字段 | 未闭合（非本线程） |

---

## 2. 顺序与依赖

1. **P1** 并行：W1（产品代码）∥ W2（live 代表树）。
2. **W1 收口**后，W2 释放实例。
3. **P2** 串行：W3 起自有实例，先 C0 基线再 C2 paired，再迭代。
4. **P3** 并行：W5 读初稿复核 ∥ W4 汇总报告；W5 结论并入 W4 后再交 N0。
5. **P4**：N0 整合 + 呈人类 [V]；G2 归主线程。
6. **A2**：P5 = {W6 ∥ W7}；P6 = {W8}；P7 = {W9 报告 ∥ GN-004 复核}。

**不可并行项**：任何两叶不得同时持实例（单一重栈）。

---

## 3. 三值状态板

| 项 | 状态 | 依据 | 残差 |
|---|---|---|---|
| C2 产品接线默认 ON | 已闭合 | `subagentState.ts:856` + 默认参数 + 测试/红先证 | typecheck 既有错误非本臂 |
| 代表树 valid ≥1 | 已闭合（树） | `tree/w2_tree_sample.json`：11 nodes / 3 labels，双侧一致 | 采样链受 lease/登记滞后限制 |
| C0 基线 n≥21 | 未闭合 | root-stop C0 仅 1 valid（566.1ms，n=1） | gate 命中率 12.5% |
| C2 paired n≥21 | 未闭合 | 0 对（C2 0 fresh valid） | AEP lease 30s + 登记滞后 |
| `D_total` < 300ms | 未闭合 / 当前不可判定 | 已测点值 566.1 / 436.2 / 390.3ms 均 >300 | KPI 口径 + n 不足 |
| 每轮增益 | 不适用（A1 无性能迭代） | 测量链受阻，未做盲优化 | A2 继续 |
| 物理下限估计 | 当前不可判定 | `A_main/B_render` 无时间戳（A1）；A2 已可测 | 待 A2 分解 |
| 写面未越界 | 已闭合 | GATE `write_surface_check` + GN-004 复核 | `current-note.md` 19:57 mtime 归属不可判定（非本线程） |
| **A2-1 root 可见终态** | 已闭合 | W6：`rootStateOf(generating, terminalState?)` + badge；红先证/30 测试 PASS | live 翻转计数交 W8 |
| **A2-3 A_main/B_render 可测** | 已闭合（器械） | W7：`atMs`/`confirmedAt` 消费；child-stop 样本恒等式 Δ=0 | root-stop 样本待 W8 |
| **A2-4 采样窗口** | 未闭合 | env readback PASS，但 **`EUREKA_LEASE_TTL_MS` 不达 LeaseStore**（`server.py:45` 内联 `WriteGateway` 未传 TTL）→ 核门包 | 需人类裁核 additive 修复 |
| **A2-5 n≥21 paired** | 未闭合 | 待 W8 | 受 lease/门包影响 |

---

## 4. 执行台账（R17-A 首轮）

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | `task_id_used` | `previous_task_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|
| P1a/P1b | W1 | general | **ses_e0cf8db8affe3LxrMR4COdjTJ8** | 同 ID 续接 | — | `test_reports/r17/arms/c2/**` + note | 已闭合 |
| P1c/P1d | W2 | general | **ses_e0cf87119ffesKUAKLx4JwrbVP** | 同 ID 续接 ×2 | — | `test_reports/r17/tree/**` + note | 已闭合（树） |
| P2a/P2b/P2c | W3 | general | **ses_e0c6eeafcffee3p4k8Cq764zNe** | 同 ID 续接 ×3 | — | `test_reports/r17/{baseline,paired}/**` + note | 未闭合（0 对） |
| P3a | W5 | GN-004 | **ses_e0c2e9bccffeOdneKO4N1sPB6J** | — | — | `test_reports/r17/independent_review.md` | 已闭合（0 硬 / 1 软） |
| P3b | W4 | general | **ses_e0c18d00bffeF0M1qVeutHsT99** | — | — | `test_reports/r17/REPORT.*` + `GATE.json` | 已闭合 |

---

## 5. 回退点

| 检查点 | 含义 | 回退动作 |
|---|---|---|
| **CP-0** | 四锚冻结 | — |
| **CP-1** | 器械就绪（实例 + bridge + kernel + CDP 可连 + provider 200） | 未过 → 清理后重起 |
| **CP-2** | 代表树 valid ≥1 | 未过 → `BLOCKED`；不得用 micro/fixture 冒充 |
| **CP-3** | C0 基线 n≥21 valid | 未过 → invalid 分层；不 retry 同号 |
| **CP-4** | C2 paired + 不变量 | 不变量失败 → 回滚区段；负收益 → 回滚区段 |
| **CP-5** | 交付包 | 缺证据 → 不得 `PASS` |

---

## 6. 主线程 G2

`G2 = N/A（execution thread；main-thread closeout writes current-note.md）`；未过 G2 不得宣称全局闭合。

---

## 7. R17-A2 批次（续批）

| 批次 | 子项 | 节点 | [P]组 | 前置门 | 状态 |
|---|---|---|---|---|---|
| **P5a** | root-stop 产品终态 marker | W6 | **P5** | spec §8 | 已闭合 |
| **P5b** | 主进程时间戳消费 + 窗口 env | W7 | **P5** | spec §8 | 未闭合（lease 不达 LeaseStore → 核门包） |
| **P6a** | C0/C2 同栈 paired n≥21 | W8 | **P6** | P5a+P5b | 未闭合 |
| **P6b** | 逐项性能迭代 | W8 | **P6** | P6a | 未闭合 |
| **P7a** | 报告/GATE 更新（A2） | W9 | **P7** | P6 | 未闭合 |
| **P7b** | GN-004 独立复核（A2） | GN-004 | **P7** | P6 | 未闭合 |

## 8. A2 执行台账

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| P5a | W6 | general | **ses_e0c03d2e3ffe7lz3PJpLDBtDUz** | `test_reports/r17/arms/root_marker/**` | 已闭合（root marker + 测试；GN 观察 CAUTION-PASS） |
| P5b | W7 | general | **ses_e0c037c23ffeeeaPnAPILCDPx7** | `test_reports/r17/arms/instrument/**` | 未闭合（A_main/B_render 可测；窗口 env 不达 LeaseStore=核缺陷） |
| P6a/P6b | W8 | general | **ses_e0bd6ac0affe1flTPjpjHDpR4P** | `test_reports/r17/{paired,decomp}/**` | 未闭合 → `BLOCKED(gate_hit_rate)`（13 尝试 / 1 valid；root-stop n=2；C0 n=0） |
| P7a | W9 | general | **ses_e0b9fb81cffeq4tl6gMsFTteBE** | `test_reports/r17/REPORT.*` | 已闭合（A2 报告/GATE 更新；器械化 min + 限制如实） |
| P7b | GN-004 | GN-004 | **ses_e0b9f9508ffe0BZhK0xCAEp7KT** | `test_reports/r17/independent_review_a2.md`（A2 段） | 已闭合（0 硬 / 0 软 / 10 观察 / 8 不可判定；CAUTION-PASS） |

回填规则：`task_id` 由拉起方从 `task` 工具返回结果逐字捕获、立即写入本表与 `note.md`；未写入前不得宣称记录完成。

---

## 9. R17-A3 批次（续批「全部批准」）

| 批次 | 子项 | 节点 | [P]组 | 前置门 | 状态 |
|---|---|---|---|---|---|
| **P8a** | G-LEASE-WIRE 核 additive | W10 | **P8** | 人类批准（本批） | 未闭合 |
| **P8b** | 只读 commit 标记（D_commit/D_DOM） | W11 | **P8** | 人类批准（只读插桩） | 未闭合 |
| **P9a** | n≥21 valid + C0/C2 paired | W12 | **P9** | P8a+P8b | 未闭合 |
| **P9b** | 性能迭代（B_render 主刀） | W12 | **P9** | P9a | 未闭合 |
| **P10a** | 报告/GATE 更新（A3） | W13 | **P10** | P9 | 未闭合 |
| **P10b** | GN-004 独立复核（A3） | GN-004 | **P10** | P9 | 未闭合 |

## 10. A3 执行台账

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| P8a | W10 | general | **ses_e0b7f1a2cffend4DMS1oMhcSMQ** | `test_reports/r17/arms/lease_wire/**` | 已闭合（默认 30000 不变 / env 180000 生效 / lease_expired 0 / fencing 回归 34 passed） |
| P8b | W11 | general | **ses_e0b7ef175ffe1rTpM6iw7L8vDR** | `test_reports/r17/arms/commit_mark/**` | 已闭合（只读 applied/notified/committed mark；零副作用；live 样本待 W12） |
| P9a/P9b | W12 | general | **ses_e0b622045ffeULj3e45hJdIzpA** | `test_reports/r17/{paired,decomp}/**` | 未闭合 → `BLOCKED(gate_hit_rate 2/14)`；lease/commit mark 前置 PASS；n=2/1 对；R-PANEL/R-C0-MAIN 待查 |
| P10a | W13 | general | **ses_e0ad5a8afffe17WUVNAawSTEpU** | `test_reports/r17/REPORT.*` | 已闭合（A3 报告/GATE；待 GN-004 OBS 修正） |
| P10b | GN-004 | GN-004 | **ses_e0ad57a26ffemy5VgsVgP77sso** | `test_reports/r17/independent_review_a3.md` | 已闭合（1 硬阻断 HB-1 / 高优先观察 / 8 不可判定） |
| P9c | W14 | general | **ses_e0b382d2effe1auSGsGxsWETz7** | `test_reports/r17/arms/r_panel/**` | 未闭合（根因=主进程 kernel session list 契约漂移；闸门包 G1/G2；未改产品） |
| P9d | W15 | general | **ses_e0b37f35effeT4LivNAGDUJObs** | `test_reports/r17/arms/c0_main/**` | 未闭合（C0 t_main 真缺失=主进程 finalize 活动快照判空；闸门包 A/B/C） |
| P9e | W16 | general | **ses_e0b1c797bffe0BHfsIa0xqEvt6**（续接同 ID） | `test_reports/r17/paired/w16/**` | 未闭合 → `BLOCKED(R-PANEL DOM)`：v1 1/7、v2 0/10；kernel 10–21 但 DOM 1–9；n=1（638.4ms） |

---

## 11. R17-RERUN（2026-11-20，新中层独立；无下级委派）

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| R17-RERUN | N0（本线程，单装置串行闭包） | —（无 subagent） | **null**（无 `task` 拉起，如实登记） | `test_reports/r17_rerun/REPORT.md` + `GATE-rerun.json` | **FIX 复核 PASS / LIVE `BLOCKED(dev_bringup)`** |

- FIX 复核 PASS：129/129 tests + HB-1 守卫 + 源码 file:line（`test_reports/r17_rerun/fix_verify/**`）。
- LIVE BLOCKED：隔离 offset-70 dev 三次未就绪（cache port 修复后仍 NOT_READY 0/3）；offset-59 他路实例在场 + start_dev 2026-11-20 幂等/detached + D: ≈3.17GB。
- `D_total` / `n≥21` / `<300ms` / 物理剩余 = `UNDECIDABLE`（无 live 样本；非产品 PASS/FAIL）。详见 note §9。

---

## 12. R17-TREE-FIX（2026-11-20，新中层独立；簇树可测）

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| T0 | 组级契约 + 静态勘察 | general ∥ general | **`ses_e08468b0affevMSG33POfvj4fw`**（A）/ **`ses_e08466fbeffevxfheHNMG4R4HH`**（B） | `test_reports/r17_tree_fix/analysis/{A_renderer_chain.md,B_main_registration.md}` | 已闭合（只读；未起停实例） |
| T1 | bringup（offset-77，启动脚本未改） | 本中层（装置窗口） | 由拉起方回填 | `test_reports/r17_tree_fix/evidence/bringup_*.log` | 已闭合（readiness 8/8） |
| T2 | A/B 归因（C2 ON/OFF） | 本中层 | 由拉起方回填 | `test_reports/r17_tree_fix/measure/cases/{tf-d03-c2on-fast,tf-d05-c2off-fast}` | **未闭合（窄义证据）**：C2 ON 亦可达 10/2/root_k/root_busy ⇒ 先前 null 不归因 C2；**非同 root/同实例**，强义不宣称；d05 stop 语义 UNDECIDABLE（GN-004 SB-B 已降标） |
| T3 | 树可测 valid ≥1 | 本中层 | 由拉起方回填 | `tf-d03-c2on-fast/timing_decomp.json` | **已闭合（valid，one-shot）**：10/2/root_k/root_busy/t_ui；稳态未建立（1 poll） |
| T4 | 稳定性补样 | 本中层 | 由拉起方回填 | `tf-d06-c2on-fast/**`、`tf-d04-c2off-fast/**` | **BLOCKED(resource)**：avail_min 6129.4 / 5919.1 <6144；d07 未跑 |
| T5 | 报告/锚点 | 本中层 | 由拉起方回填 | `test_reports/r17_tree_fix/{REPORT.md,RECIPE.md}` + note §10 + 变更档 | 已闭合（含 GN-004 处置） |
| T6 | 清场 | 本中层 | — | `evidence/stack_final_stop.log` | 已闭合（residue=[]） |
| T7 | GN-004 独立观察 | GN-004 | **`ses_e082ba15fffemC8v2L9AyemTlo`** | `test_reports/r17_tree_fix/REPORT.md §12` | **CAUTION-PASS（无 HARD；1 SOFT_BLOCK 候选 SB-B 已降标）** |

- 结论：**TREE_READY（one-shot 可测）**；产品 renderer/main 零改动（mtime 级）；根因 = 测量配方合取（per-offset env/DB + leaf ping 2 + refresh），非 C2、非树生成；**稳态未建立**。
- 不宣称 R17 全量 / C0-C2 paired n≥21 / `<300ms` / `D_total` KPI / “稳定出现”。

---

## 13. R17-CLEAN（2026-11-20，新中层独立）

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| C0 | 配方冻结 + harness 振荡修复（红先证） | 本中层（device-window owner） | 由拉起方回填 | `test_reports/r17_clean/{RECIPE.md,evidence/redfirst_stable_gate.json}` + 变更档 | **已闭合**（PASS，predicate-level；legacy 默认保留） |
| C1 | offset-77 bringup（provision→kernel→bridge→dev） | 本中层 | 由拉起方回填 | `test_reports/r17_clean/evidence/bringup/**` | **器械就绪**（kernel/bridge/dev READY） |
| C2 | 3 稳定树样本 | 本中层 | — | `test_reports/r17_clean/measure/**` | **BLOCKED(resource_avail_low)** |
| C3 | C0/C2 paired n≥21 | 本中层 | — | 同上 | **BLOCKED(resource_avail_low)** |
| C4 | 报告/GATE + GN-004 独立观察 | 本中层 + GN-004 | GN-004 `ses_e08105b98ffeySz5F3mTuf2mzi` | `test_reports/r17_clean/{REPORT.md,GATE.json}` + 本文件 | 报告已落；GN-004 = CAUTION-PASS（SB-1/OBS 已处置） |

- 资源：栈起来后 avail 稳定 5546–5668MB（37 样本，100% <6144，34/34 个 1.5s 窗）→ 真实不足；未降 6144、未伪造。
- `D_total` / `<300ms` / 物理剩余 = UNDECIDABLE（无 live 有效样本，非产品红/绿）。
- 本中层无下级 live 委派（单装置窗口持有，避免 live PID 移交脆弱 + 资源已阻）。

---

## 14. R17-CLEAN2（2026-11-20，新中层独立；干净 R17）

| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| D0 | bringup（offset-77；provision→kernel/bridge/dev→readiness） | 本中层（device-window owner） | 由拉起方回填 | `test_reports/r17_clean2/evidence/{bringup/**,bringup_clean2.json}` | **PASS**（kernel 38900/23349 + bridge 8252/8788 + dev READY；readiness 8/8） |
| D1 | 干净重跑 C0/C2 交错采样 | 本中层 | —（无 subagent） | `test_reports/r17_clean2/measure/**` + `ANALYSIS.json` | **PARTIAL**：valid 9 strict（5 C2 + 4 C0）/ attempted 18；invalid 9 不计；n=9<21 |
| D2 | 注入硬化（Enter 吞键回退）+ 分类红先证 | 本中层 | — | `.trae/documents/20261120_模块0_R17CLEAN2注入硬化.md` + `evidence/redfirst_classify.json` | **PASS**（all_pass=true；8 RED + 4 GREEN） |
| D3 | 报告/GATE + 锚点 | 本中层 | — | `test_reports/r17_clean2/{REPORT.md,GATE.json}` + 本文件/note | 已落 |

- **树门 9/9 PASS**（node≥10, label=2, root_busy）；稳定门修复 live 首证。
- **`D_total` p50=1002.5ms**（min 776.0 / max 1830.0；C2 p50 946.4 / C0 p50 1209.0）；**`<300ms` 未达 = FAIL**；n=9<21 残差。
- **分解**：B_render 主导；`notify_gap`（t_main→render_start）p50 748.9ms 主导，React render 仅 114.3ms（佐证 UI 非根因）；消除需主/桥改动=闸门项。
- **不变量 9/9 PASS**；清场 PASS（residue=[]；共享/offset-59 未变）。
- **约束遵守**：产品 renderer/main、C2、树算法零改动；仅测量域注入硬化。`task_id=null`（人类直接派单）。

---

## 15. R17-NOTIFY-FIX（2026-11-20，新中层独立）
| 批次 | 节点 | `subagent_type` | `actual_agent_id` | 第二落点 | 状态 |
|---|---|---|---|---|---|
| E0 | 只读静态定位（9 样本量化 + file:line + 候选） | general | `ses_e079c7103ffeSC92kGcF58bln6` | `test_reports/r17_notify/analysis_L1.md` | **已完成**（n=9 四段 + 机制证实/等式证伪） |
| E1 | offset-77 bringup（provision→start→readiness） | 本中层（device owner） | — | `test_reports/r17_notify/measure/**` | **PASS**（readiness 8/8） |
| E2 | 最小修复（合帧 + root 同步 flush + root 优先）+ 单测 | 本中层 | —（非 subagent） | `.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md` | **已落**（单测 5 套 PASS） |
| E3 | 3–5 干净样本确认 notify_gap | 本中层 | — | `test_reports/r17_notify/{REPORT.md,GATE.json,ANALYSIS.json}` | **PARTIAL**：valid 4（最终变体 1，nf-007 notify 638.1）；nf-008/009 BLOCKED(resource) |
| E4 | n≥21 paired | 本中层 | — | 同上 | **NOT MET / BLOCKED(resource_avail_low)** |

- 结论：定位 PASS；修复已落；单例 −110.8ms；`D_total<300` = FAIL；`D_total` 1016.9；残差主源 = 终态处理前的 sibling 整树 commit 阻塞（需 send_at/ipc_recv/lag 锚再切分）。
