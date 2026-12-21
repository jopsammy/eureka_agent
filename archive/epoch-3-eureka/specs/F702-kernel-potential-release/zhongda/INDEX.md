# F702 · zhongda 二次切分总索引（INDEX）

> **性质**：把 `.eureka/specs/F702-kernel-potential-release/`（v2.2 四锚 + note + FOLLOWUP）**二次切分**为人类可观察控制面（X5-zhongda P0–P14）。**派生件**：面锚点包是上游四锚的派生/指针，四锚仍是权威。
> **写面**：本目录 `.eureka/specs/F702-kernel-potential-release/zhongda/**`（只写此处）；**对上游四锚仅 append-only 回灌 P7 面归属（未改 v2.2 正文）**、未改 `.anchors/**`、`public/**`、`modules/**`、cherry、共享核/桥、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。未跑 live、未启进程、未写 `.anchors`。
> **三值**：切分产物 `未闭合`（草案已落；待全局 GN-004 → 人类终审 v2.2 + Homura 重新固定 → 门后执行）；不宣称闭合。

---

## 1. 一句总目标

**把 F702（29 缺口 + 增强总工程包：54 工作点 / 6 层 / 3 流）落成「人类能直接开终端指挥的 5 个控制面」——门与预置 / 核心执行与事件链 / 能力内建与子代理 / 渲染消费与集群树 / 验收·残差·发行——每面一个 leader；5 面文件级写面两两不相交，有效宽度≈3，门（R15 收口）前后台分离，迭代点带目标函数与微断面。**

---

## 2. 面清单（5 面；写面文件级两两不相交；面数 vs 有效宽度见注）

| 面 | 一句话语义 | leader | 依赖/何时可启 | 状态灯 | 面锚点包 |
|---|---|---|---|---|---|
| **面-A 门与预置** | 打开执行门，并在门前完成一切非产品准备（打包骨架/夹具/红队/清扫/决策包）+ C4a 容量 + F3 对照 | 面-A leader | 门已 OPEN（2026-11-25）；面-A 余项 FC10/FC12 | 🟡 黄 | `01-gate-preflight/INDEX_f.md` |
| **面-B 核心执行与事件链** | 门后核心写面块：事件/文本/读面/主进程消费(D1–D5)/增量投影 + 执行引擎(容量 B1/lease B3/tool_intent B8/淘汰 B9) | 面-B leader | 门过 + E1 契约(s0601) | ✅ 已闭合（人类签收 2026-11-26）+ 收口后补丁 B5/G20（D5 isTurnComplete + A3 run_start_seq，F1 21/21） | `02-core-delivery/INDEX_f.md` |
| **面-C 能力内建与子代理** | 门后：完整开放 shell(B2)/孤儿(B4)/深度(B5)/默认异步(B6)/结构化身份(B7) | 面-C leader | 门过 + 面-B 的 B1 安全阀基线 | ✅ 已收口（全栈 live PASS） | `03-capability-strategy/INDEX_f.md` |
| **面-D 渲染消费与集群树** | 门后渲染层：canonical 终态消费(D6)/集群树 BFS(D7)/收敛哨兵(D8) | 面-D leader | 面-B canonical/busy 接口冻结 | 🟡 **A+B 双通道 PASS**（D6/D7/D8；B5/G20 修复后 F1 21/21；待终裁） | `04-render-consumption/INDEX_f.md` |
| **面-E 验收·残差·发行** | 核心跑通后：测量验收（人类轴心/Baseline）→残差收口→集成/签名/干净机/座签 | 面-E leader | 面-B/面-C 已解锁；面-D 待签收；测量与渲染错峰 | 🟡 **在飞（2026-11-27）**：F1 21/21 PASS / F2 UNDECIDABLE / F4 BLOCKED | `05-acceptance-release/INDEX_f.md` |

> **面数 vs 有效宽度（必读）**：**面数 = 5**；**有效宽度 ≈ 3**（承 §4.15/§4.16：真写面族 bridge/adapter/cherry-main/cherry-renderer/session-exec/builtin/module12 + 内存 2–3 实例 + 统计证据单机独占）。**面数可 > 实际并发**：5 面不同时全跑，按「同文件不可并行」+ 资源门（avail≥6144MB）调度，常态并发 ≤3；`avail≥8192` 且注意力允许可临时 4，不得常态 >4。

> **命名（防撞名）**：控制面 = `面-A..面-E`；上游测量点 = `F1–F5`；上游支线 = `G1–G4`。**控制面一律写 `面-X`，裸 `F1–F5` 一律指测量点**（文中「F1→F2→F4」指测量点）。

---

## 3. 写面文件级两两不相交（V2 证明，5 面重构核心）

| 面 | 写面（文件级） |
|---|---|
| 面-A | ∅（产品）；`u0_capacity_params.py` + build/harness/docs（非产品） |
| 面-B | `u0_http_bridge.py`、`u0_kernel_adapter.py`、`EurekaAgentService.ts`、`OpenCodeKernelManager.ts`、`session/execution.py`（全段 A2/B1/B3/B9/E2/B8）、`event_port.py`、`http_api.py`、`router.py`、`config.py`、`tool_intent.py`、`model_runner.py`、`aep/**`、`contracts/**`＋`public/**`(Geass) |
| 面-C | `session/builtin_tools.py`、`u0_subagent_batch.py`、`u0_task_subagent_synthesizer.py`、`u0_capability_ledger.py`、governance 配置、`public/schema subagent_limits`(B5, Geass) |
| 面-D | `subagentState.ts`、`turnConvergenceSentinel.ts`、`useChildSessions.ts`、`api/agent.ts`、`routes/agents/index.ts`、`public/schema subtree`(D7, Geass) |
| 面-E | `module12`（3-03）+ 各残差支线自身目录 + 证据/发行物；无核心产品；F39 核侧 post-面-B 串行 |

**核对**：`session/execution.py` 全段仅面-B；`builtin_tools` 仅面-C；cherry-renderer 三文件仅面-D；cherry-main(EAS/OCM) 仅面-B；`module12` 仅面-E；`public/schema` 由 Geass 单写（不作为任何面的面写面，各面经 s0601 请求）。**⇒ 5 面写面两两交集为空（文件级），V2 PASS**。唯一运行期串行 `A2→B1→B3→B9→E2→B8` 全在面-B 内部（不再跨面）。

---

## 4. 断面计划（真实断面 = 执行门 R15 收口）

> F702 唯一真实断面 = 执行门（R15 收口 + F701-a program-level 形式校验）。门前 = 面-A；门后 = 面-B/面-C/面-D/面-E。

| 阶段 | 面 | 门前可做（已裁） | 门后 |
|---|---|---|---|
| 门前(pre-gate) | 面-A | 1-01 骨架（仅 1-01a/1-01c/1-01e+骨架，M4；1-01b/1-01d 门后）/ 1-02 / 1-03 / 1-04 / 1-05 + C4a（V9 已裁门前提早跑）+ F3（S0 对照） | 1-01b/1-01d |
| 门后(post-gate) | 面-B/C/D/E | — | 2 层核心 + 3 层残差 + 4 层发行 |

**断面四产物（P8，简化）**：
- **B1 不变量（门判据）**：INV-GATE-1 = R15 收口记录存在（独立证据=r15 台账）；INV-GATE-2 = F701-a 形式校验通过（FIXED.json 17/17 sha）；INV-GATE-3 = C4a 门前提早跑证据存在（`test_reports/f702/c/c4a/**`）。
- **B2 冻结物**：`event_envelope` 版本=E1 s0601 落盘后 MINOR（**当前=未定，门后 E1 首动作冻结，标 `TBD@gate`**）；canonical `session.status`/TX4 14 字段=R15 收口版本（**当前 R15 未收口=`TBD@gate`**）；`u0_capacity_params.py` 版本=门前提早跑版本（`v-c4a-1`）；readmodel 契约=模块内版本（`v-rm-1`）；**安全阀基线（B1，面-B→面-C，`TBD@gate`）**；**busy（C1，面-B→面-D，`TBD@gate`）**。→ **B2 未冻结项标 `TBD@gate`，门后由 E1/R15/B1 落定后回填版本（见 §9 变更）**。
- **B3 残留（三值）**：**门已 OPEN（2026-11-25）**；2026-11-27 现状——面-B **`已闭合（人类签收 2026-11-26）`**、面-C `已收口（全栈 live PASS）`、面-D `未闭合`（复核收尾·D6/D7/D8 实质 PASS）、面-E `在飞（2026-11-27：F1 21/21 PASS / F2 UNDECIDABLE / F4 BLOCKED）`（面-B/C 已解锁，面-D 待签收，测量与渲染错峰）；R18/B_bridge=后置只读归因(3-05)；F35=accepted residual；F38/Rb+=非本包(9-01)。
- **B4 可执行见证**：门闭合后首动作 = 面-B 起 E1（s0601 MINOR 落盘）；依赖在 B2（V2 已批）、判据在 B1（门已过），当前断面即可开始。

---

## 5. 并行结构（P13：就绪/阻塞/关键路径/瓶颈/门后宽度）

| 项 | 内容 |
|---|---|
| **NOW（就绪面集）** | 面-A 余项（FC10/FC12）、面-B 已闭合、面-C 已收口、面-D 复核收尾、**面-E 在飞（F1/F2/F4 已出四值）** |
| **阻塞面集（含阻塞者）** | 面-E = `在飞`（**非硬阻塞**：面-B/C 已解锁；与面-D 渲染错峰）；面-D = 复核收尾中（D6/D7/D8 实质 PASS，待签收）；面-B = 已闭合；面-C = 已收口 |
| **关键路径 CP** | CP_len ≈ 14.9 活日（1-05→0-01 R15→2-01 E1→2-02 A-ch→2-03 B-ch→2-07 F→1-01 PKG尾→4-01 INT→4-03 座签）；CP_lower = max(14.9, ⌈总工作量≈23/min(R=3,MIS=12)⌉≈8) = 14.9 |
| **瓶颈** | **R15 门**（上游硬约束、非 skill 限制；R15 至今无收口记录＝全局最脆弱单点）；bridge+execution 文件族长链次之 |
| **门质疑** | pre-gate 还有更多可并行？门前除非产品+C4a+F3 外，产品码受 V9/门约束；门可否放宽=人类 R15 写权 |
| **门后并行宽度** | 面-B/面-C/面-D 门后概念上可并起，但有效宽度 min(结构,注意力3,资源≈3)=3；面-E 已起测量腿，与面-D 错峰 |
| **有效宽度上限** | **≈3 → 最多同开 3 个终端**（5 面不全并行） |

---

## 6. 锚点支线清单（k_f 条，各面 INDEX_f 详列）

> `k_f` 由面内独立集/[P] 组涌现、不设上限；每条须 ≥1 面判据 + ≥1 台账行 + 可回追 L0。**总数 = 5 面 / 18 条支线**（不含 G2=主线程）。

| 面 | k_f | 支线（一句话） |
|---|---|---|
| 面-A | 4 | ①门收口(0-01/0-02) ②PKG 8 子点(1-01) ③预置支撑(1-02/1-03/1-04) ④决策包+C4a+F3(1-05/C4a/F3) |
| 面-B | 6 | ①契约E1 ②事件链A(A1–A6) ③读面C(C1–C3/C4b/C5) ④主进程消费D1–D5 ⑤增量投影E2 ⑥执行引擎(B1/B3/B8/B9) |
| 面-C | 2 | ①内建工具(B2/B4/B5) ②子代理治理(B6/B7) |
| 面-D | 2 | ①终态/哨兵(D6/D8) ②集群树(D7) |
| 面-E | 4 | ①人类轴心测量(F1–F5) ②残差收口(3-01/03/05/06/08/09) ③集成(4-01) ④发行/座签(4-02/4-03) |

---

## 7. P7 映射层（全局 → 面）

| 全局层/点 | 承载面 |
|---|---|
| 0 层（0-01 R15 / 0-02 F701-a） | 面-A（门） |
| 1 层（1-01..1-05）+ C4a + F3 | 面-A（1-01b→面-B；1-01d→面-D，门后） |
| 2-01 E1 / 2-02 A-ch / 2-04 C-ch / 2-06 E2 | 面-B |
| 2-03 B-ch → **execution 段(B1/B3/B8/B9)** | 面-B |
| 2-03 B-ch → **builtin 段(B2/B4/B5/B6/B7)** | 面-C |
| 2-05 D-ch → **D1–D5(main EAS/OCM)** | 面-B |
| 2-05 D-ch → **D6–D8(renderer)** | 面-D |
| 2-07 F（F1–F5 测量） | 面-E |
| 3 层（残差）/ 4 层（发行） | 面-E |
| 9 层（9-01 F38 / 9-02 F37 降级） | **非本包**（独立隔壁登记，不入主面 gate） |
| FC9 / G2（current-note closeout） | **主线程**（非本切分、非面；F702 只交差异输入） |

> 反向映射：每面锚点包各件标「派生自 F702 v2.2 §…」；派生链最终落上游四锚。

---

## 8. 三值状态（全局）

| 对象 | 三值 |
|---|---|
| 切分产物（本目录） | `未闭合`（草案已落；待全局 GN-004 → 人类终审 v2.2 + Homura 固定） |
| 面-A | `未闭合`（**门已 OPEN 2026-11-25**；面-A 交接完成；面级 FC10/FC12 待） |
| 面-B | **`已闭合`（人类签收 2026-11-26）**：22 点机制级+live 全覆盖、接口 5/5、GN-004 三审 CAUTION |
| 面-C | `已闭合（全栈 live PASS）`（人类 2026-11-26 批准收口） |
| 面-D | `未闭合`（复核收尾·D6/D7/D8 实质 PASS，未签收） |
| 面-E | `在飞（2026-11-27）`：F1 `PASS`（21/21）/ F2 `UNDECIDABLE`（缺 5 段器械）/ F4 `BLOCKED`（prereg 未冻结）；面-D 待签收 |
| 执行门（R15 收口 + F701-a 形式校验） | **`已闭合` / OPEN（2026-11-25 人类签收 R15 program-level 收口）** |
| 全局 GN-004 闸门 | `未执行`（先修齐再提交） |

---

## 9. 三段交接（强制）

- **(1) 工程过程**：读 F702 六件 v2.2 + 支线池 + current-note（只读）→ P0 混合 → P1 原子（26 标注/23 活跃/25 闭包/54 工作点，迭代点附 Gf）→ P2 聚类（三信号 + 写面块收缩：execution 全段归一面）→ P3 落位（**5 面**，>4 经用户裁「尽量并行扩到 5」）→ P4 面锚点包（5×5 件）→ P5 微断面 → P8 门断面 → P13 进度自评 → P14 依赖落位 → P7 映射 → P6 human md → P9 V1–V8 / P11 / P12 → 全局 GN-004（待）。
- **(2) 交接状态**：**`未闭合`（F702 整体）**。门已 OPEN（2026-11-25）；5 面进度（2026-11-27）：面-A 余项（FC10/FC12）、**面-B 已闭合（人类签收）**、**面-C 已收口（全栈 live PASS）**、面-D 复核收尾（待签收）、**面-E 在飞**（F1 21/21 PASS / F2 UNDECIDABLE / F4 BLOCKED）；待人类签收面-D + 面-E 收口。
- **(3) 最终结果**：5 面合法（3–5 内），**写面文件级两两不相交**，门前后台分离，迭代点 Gf/预算落实，P13 收敛式成立；未闭合项与不可判定见 `process/P9_验证.md §二`。

---

## 10. 文件清单

```
zhongda/INDEX.md（本文件）
zhongda/F702-control-surface.md
zhongda/process/{P0_任务类,P1_原子表,P2_P3_面向,P9_验证,P11_终止性,P12_三方对齐,P13_进度自评}.md
01-gate-preflight/{INDEX_f,face-spec,face-topology,face-tasks,face-checklist}.md
02-core-delivery/{...}.md
03-capability-strategy/{...}.md
04-render-consumption/{...}.md
05-acceptance-release/{...}.md
```

## 11. 变更区（append-only）

> v0（2026-11-24）：zhongda 二次切分首版（4 面）。
> v1（2026-11-24）：重落位至 `<上游>/zhongda/`；清会话纪律召回残留；修一致性；D9 面名撞名桥接注；F702 spec 增 §十三-11；旧目录删除。
> v2（2026-11-24）：**5 面重构（用户裁「尽量并行扩到 5，合理处理写面重叠」）**——面-B 吞并原面-C 的 B1/B3/B8/B9（execution.py 全段归面-B）；面-C 缩为 builtin+子代理（B2/B4/B5/B6/B7）；原面-B 的 D6/D7/D8 拆出为**新面-D 渲染消费**；原验收面改号 05/面-E。**写面文件级两两不相交（V2 PASS）**；human md 补段②并行结构 + 清禁项；B2 未冻结项标 TBD@gate；P7 映射更新。过程件 P1/P2_P3/P9/P12/P13 同步。
> v3（2026-11-26）：**面-B 已闭合（人类签收）**——§2 状态灯转 ✅、§4 B3 残留、§5 NOW/阻塞、§8 三值、§9 交接同步；面-E 核心依赖因面-B 闭合而部分解锁（仍待面-D 渲染）。
> v4（2026-11-27）：**面-E 在飞**（测量腿 F1/F2/F4 出四值）——§2 状态灯、§4 B3、§5 NOW/阻塞/宽度、§8 三值、§9 交接同步；面-B/C 已解锁，面-D 待签收。
