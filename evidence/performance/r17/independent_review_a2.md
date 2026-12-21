# R17-A2 独立观察（GN-004）

> 角色：**R17-A2 独立观察者（GN-004）**。不发放"通过"，不闭合；本文件是**输入**，不是闭合凭据。
> 纪律：G0（Zero / lelouch）→ popper-sword → popper-sword-coding；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 观察时间：2026-11-19（本地时区）。审查类型：T2/T3 之间的续批执行轨迹观察（四锚作基线读取，非 T1 计划审查）。

---

## 0. 召回台账（每节点显式召回）

| 节点 | 召回（G0 / TSL / M4） | 执行卡 / 条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|
| N0 开审 | G0（主线程角色已读）/ TSL / M4=**不适用**（单线只读观察，无跨支线 parent-lead 协同节点） | popper-sword 对端两问 + 六步骨架；coding 域判据库 | 观察计划与读取清单 | 本文件 §2 |
| N1 原文读取 | G0 / TSL / M4=N/A | 骨架步骤①定标尺 + ②布探针 | 四锚、A2 证据、产品/核源码读取记录 | §2 清单 |
| N2 证据勘察 | G0 / TSL / M4=N/A | 骨架步骤③（file:line）+ 红归因锚三件套 | 逐项证据与反证 | §3 |
| N3 独立复算 | G0 / TSL / M4=N/A | 骨架步骤⑤（红归因二次验证）+ 独立证据源 | truth DB / aep_lease / mtime / 恒等式复算 | §3.9 |
| N4 收口 | G0 / TSL / M4=N/A | 六字段协议 + 三值/四值 | 本文件 | §4–§7 |

- **TSL**：已召回、**未触发**（无他支线共享面争用；本观察只读，不重启共享核/桥）。
- **M4-ringofamphoreus**：**不适用**（单线执行，无跨支线主持节点）。

---

## 1. 审查对象

R17-A2 续批（`spec.md §8` A2-1..A2-7）的**执行轨迹与证据**：

- W6：root-stop 产品可见终态 marker（`ClusterTreeTrigger.tsx` + 测试）；
- W7：`A_main/B_render` 时间戳消费 + 窗口 env（`_harness` / `arms/instrument`）；
- W8：n≥21 root-stop 测量 + 性能迭代（`arms/instrument/w8/**`）；
- 四锚状态（`tasks.md` / `note.md`）与写面自报（`W8_REPORT.md §9`）。

**不是**对 R17-A 首轮的复审（A1 结论仅作基线）；**不是** T1 计划审查（四锚只作基线读取）。

---

## 2. 读取实体（独立读取，非执行者摘要）

### 2.1 四锚与文档

- `.trae/specs/r17-dtotal-under-300/spec.md`（152 行；§1 冻结项、§3 口径、§5 写面、§7 闭合标准、§8 A2 追加）
- `.trae/specs/r17-dtotal-under-300/topology.md`（148 行；§3 点级矩阵、§6/§10 台账、§9 A2 拓扑）
- `.trae/specs/r17-dtotal-under-300/tasks.md`（111 行；§3 三值状态板、§7/§8 A2 批次与台账）
- `.trae/specs/r17-dtotal-under-300/checklist.md`（93 行；K18–K25、HG-1..HG-6）
- `.trae/specs/r17-dtotal-under-300/note.md`（144 行；§1 判断、§3 未闭合、§5 台账、§5.3 门包）
- `.trae/documents/20261119_模块0_R17实施记录.md`（183 行；frontmatter + 四章）

### 2.2 A2 证据（原文）

- `test_reports/r17/arms/root_marker/REPORT.md`、`red_first_failures.txt`、`red/r17a2-root-marker-red/{result.json,stdout.log}`、`green2/r17a2-root-marker-green2/result.json`、`typecheck_web.txt`
- `test_reports/r17/arms/instrument/W7_REPORT.md`、`window_readback.json`、`W8_RECIPE.md`
- `test_reports/r17/arms/instrument/w8/W8_REPORT.md`、`b1_chunk1b.json`、`b1_chunk2.json`、`b1_chunk3_spaced.json`、`b1_chunk4_confirm.json`、`probe-par-01/timing_decomp.json`、`probe-par-02/timing_decomp.json`、`w8b1b-01-c2/timing_decomp.json`、`w8b1*/timing_decomp.json`（13 案全量枚举）、`batch_driver.py`、`diag_db.py`
- `test_reports/r17/_harness/term_timing_r17.py`、`timing_decomp_r17.py`、`stop_pilot_r17.py`、`probe_r17.py`（OBS_MULTI/READ_MULTI）
- `test_reports/r17/paired/W3_REPORT.md`、`W3_R2_REPORT.md`（A1 基线；只读对照）
- `test_reports/r17/GATE.json`（A1 schema）、`REPORT.md`（A1）
- **独立复算源**：`test_reports/r17/arms/clean/kernel-data/truth_eureka.db`（sqlite 只读查询：`event` / `aep_lease` 表）

### 2.3 产品 diff（只读）

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`（`rootStateOf` 618–626、`rootTerminalStateFor` 637–645、badge 482–489、run 起点证据 964–968、装配 1582）
- `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（`C2_DEFAULT_ENABLED` 856、`readC2Enabled` 870）
- `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts`（`c2Selector` 119、per-node/terminal-facts 收窄 142–185）
- `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts`（`noteRunStartEvidence` 206–232、`terminalFactOf` 395–399）
- `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTerminalFactsStore.ts`（有效事实过滤 126/153）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts`（V2 facts + `projectV2Facts`）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts`（`applyTerminalRecordToRenderer` 344–394）
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（`finalizeHumanGlobalStop` 7782、`buildRootTerminalRecord` 7896、`emitTerminalRecord` 7915）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx`（R17-A2 段 571–769）

### 2.4 核源码（只读）

- `modules/模块i_EurekaProkaryon/session/server.py`（`_start_inline_gateway` 40–45；`AepController` 87–88）
- `modules/模块i_EurekaProkaryon/event/gateway.py`（`WriteGateway.__init__` 186/194；`LeaseStore` 216）
- `modules/模块i_EurekaProkaryon/event/lease.py`（`DEFAULT_LEASE_TTL_MS` 35；`LeaseStore` 61；acquire/renew 70–134）
- `modules/模块i_EurekaProkaryon/session/config.py`（`EUREKA_LEASE_TTL_MS` 138–140）

### 2.5 运行信号 / 独立查询

- `truth_eureka.db`：`event` 表 `ses_ovht5lfnsuyaaqjlbfzo2iel` 全 11 条；`aep_lease` 全表（TTL = `expires_at_ms - acquired_at_ms`）
- 文件 mtime：产品文件 / 核文件 / `public/` / `current-note.md` / `_harness` / `arms/instrument/w8`（写面独立核验）

---

## 3. 核心证据（逐条观察清单）

### 3.1 A2-1 真产品标记

**结论：真产品事实驱动（是）；badge 可见文案（代码级是，live 可见性未取证）；修复前红先证真 `AssertionError`（是）；旧 run 不压制新 run 有代码+单测证据（live 跨 run 未取证）；"翻转恰好 1 次"未被器械测量（未闭合）。**

| 子项 | 判定 | 证据 |
|---|---|---|
| root 终态由真实 root 终态事实驱动 | **是** | 主进程 `finalizeHumanGlobalStop`（`EurekaAgentService.ts:7782`）→ `buildRootTerminalRecord`（7896）→ `emitTerminalRecord`（7915）→ renderer `applyTerminalRecordToRenderer`（`useClusterTreeActions.ts:344–394`；`scope==='root'` 时 `terminalBySession.set(targetId, state)` 358–360）→ `eureka:cluster-terminal`（392）→ `useClusterTerminalFacts` → `rootTerminalStateFor`（`ClusterTreeTrigger.tsx:637–645`）→ `rootStateOf`（618–626）→ `buildHostClusterTree`（737）→ badge（482–489）。W8 live `probe-par-02` / `w8b1b-01` 的 capture `records[]` 含 `scope=root`、`state=cancelled`、`confirmedAt=...`、`frameId=trm_...`，非 fixture。 |
| badge 可见文案而非仅测试属性 | **代码级是；live 可见性未取证** | `ClusterTreeTrigger.tsx:482–489` 渲染 `<RootTerminalBadge data-cluster-root-terminal={rootTerminal}>主会话 · 停了</RootTerminalBadge>`；文案为可见文本，不是仅 `data-*`。但 W6 自报 O2「badge 实际屏幕可见性（遮挡/z-index）未 live 取证」；W8 的 MO 只读 `data-state`/`data-cluster-state`（`probe_r17.py:1151`），不读 badge 文本。 |
| 修复前红先证真 `AssertionError` | **是** | `red/r17a2-root-marker-red/result.json`：`status=FAIL`、`exit_code=1`、`wall_actual=10.301`；`stdout.log` 尾部 `Tests 6 failed | 24 passed (30)`；失败消息均为 `expected 'succeeded' to be 'cancelled'` / `rootTerminalStateFor 未导出` 等真实断言失败。RED 时间 13:36 UTC，GREEN2 13:58 UTC，产品文件 mtime 21:58:09（本地）——RED 先于修复。 |
| 旧 run 不压制新 run 有证据 | **代码+单测是；live 跨 run 未取证** | `rootTerminalStateFor` 在 `rootRunActive` 时返回 `null`（637–645）；`noteRunStartEvidence` 在新回合起点 > 旧 `endedAt` 时标 `superseded`（`terminalFacts.ts:206–232`）；`terminalFactOf` 过滤 `superseded`（395–399）；shared store 同样过滤（`clusterTerminalFactsStore.ts:126/153`）。单测 `ClusterTreeTrigger.test.tsx:674–704`：根活跃 ⇒ `null`；新起点 ⇒ `terminalFactOf` undefined；反事实 `toThrow` 通过。W6 自报 O1：live 跨 run 未取证。 |
| 每样本 root flip 恰好 1 次 | **未闭合 / 未被器械测量** | `probe_r17.py:1151` 的 `flips[id]` 仅在 `null` 时写入 ⇒ 器械只记**每会话首次** flip，不记重复 flip；`stop_pilot_r17.py:618–619` 的 `flip_count` = **有 flip 的会话数**（`len([v for v in flips.values() if v is not None])`），不是 root 的翻转次数。`probe-par-02` / `w8b1b-01` 的 `dom_flip.flip_count=3` 表示 root + 2 child 三个会话各首次 flip，**不能证明 root 恰好翻转 1 次**。W6 REPORT §5 已自报「live 逐样本翻转计数未在本叶取证（W7/W8 复验项）」。 |

### 3.2 A2-3 非代理（A_main/B_render）

**结论：真用主进程时间戳（是）；恒等式逐样本可复算（是，0.0ms）；但 "min 采用值" 不是器械计算（见 §3.5）。**

| 子项 | 判定 | 证据 |
|---|---|---|
| `t_main` 只接受主进程时刻 | **是** | `term_timing_r17.py:152–225` `select_t_main`：root-stop 优先级 `terminal_record.confirmedAt` → `eureka:cluster-terminal.endedAt` → `terminal_frame.atMs` → `terminal_frame.terminalProjection.confirmedAt`；child-stop 优先级 `frame.atMs` → `projection.confirmedAt` → `endedAt` → `record.confirmedAt`。**没有**渲染层 `performance.now()` 代理分支。 |
| 样本实际来源 | **主进程 `confirmedAt`** | `probe-par-02`：`t_main_source="terminal_record.confirmedAt"`、`t_main_candidates[0].source="terminal_record.confirmedAt"`、`value=1795098965418.0`；`w8b1b-01`：同源、`value=1795099473022.0`。 |
| 恒等式逐样本可复算 | **是** | `probe-par-02`：`t_click=1795098965251.3`、`t_main=1795098965418.0`、`t_ui=1795098966017` ⇒ `A_main=166.7`、`B_render=599.0`、`D_total=765.7`、`|Δ|=0.0`；`w8b1b-01`：`2665.5 / 3022.0 / 3518` ⇒ `356.5 / 496.0 / 852.5`、`|Δ|=0.0`。`decompose` 容差 `IDENTITY_TOL_MS=2`（`term_timing_r17.py:228–246`）。 |
| `eureka:cluster-terminal.endedAt` 是否算代理 | **不算（派生自主进程 record）** | 该事件由 `applyTerminalRecordToRenderer` 以 `record.confirmedAt` 构造 `detail`（`useClusterTreeActions.ts:390–392`）；样本实际选中的是 `terminal_record.confirmedAt`，非该事件。 |

### 3.3 A2-4 门包归因（`EUREKA_LEASE_TTL_MS` 不达 LeaseStore）

**结论：代码链成立（是）；env readback PASS 与行为 FAIL 被诚实区分（是，未把 readback 当生效）；独立 DB 复核支持 30s 有效租约。**

| 子项 | 判定 | 证据 |
|---|---|---|
| `server.py:45 → gateway.py:194 → lease.py:35` 链 | **成立** | `session/server.py:45` `gateway = WriteGateway(path, token=token)`（`_start_inline_gateway`）**未传** `lease_ttl_ms`；`event/gateway.py:194` `lease_ttl_ms: int = DEFAULT_LEASE_TTL_MS`；`event/lease.py:35` `DEFAULT_LEASE_TTL_MS = 30000`；`LeaseStore` 默认 `ttl_ms=DEFAULT_LEASE_TTL_MS`（61）。另：`session/config.py:138–140` 读 `EUREKA_LEASE_TTL_MS` → `cfg.lease_ttl_ms`；`session/server.py:87–88` 只把它传给 `AepController`，不传 inline `WriteGateway`。 |
| env readback PASS | **PASS，但仅进程 env** | `window_readback.json`：`injected_window_env` 四键与 `server_env_readback.filtered` / `children_env_readback` 逐值一致；`server_env_match` 全 `true`；`healthz.code=200`；`verdict=PASS`。 |
| 行为 FAIL | **是（诚实区分）** | W7_REPORT §1：`EUREKA_LEASE_TTL_MS 行为生效 = FAIL（结构性）`；§4.3：3 次 root-stop gate 均 ~30s `lease_expired`；§5：`w7-g1c/g2/g3` 均 `UNDECIDABLE`，`root_idle_status.reason=lease_expired`。W8 13 案中 **8 案** `root_idle_status.reason=lease_expired`（独立枚举，见 §3.8）。 |
| 独立 DB 复核 | **支持 30s 有效租约** | `aep_lease` 全表：绝大多数行 `expires_at_ms - acquired_at_ms ≈ 30000 + 已续租时长`（如 `ses_s7t5gccg2lvdvljsfengz6cg` 30067ms、`ses_frtmmvqmeiinympdzvbd57cx` 30051ms；`ses_zl5j7...` 55323ms = 30000 + 25.3s 续租，见 `lease.py:84–96` acquire 续租保留 `acquired_at`、`expires=now+ttl`）。**没有** 180000 量级的有效租约。 |

### 3.4 并行扇出（FiberSet / `parallel_tool_calls` / truth DB 两 task）

**结论：证据支持「核支持并行 tool calls」；未被过度外推为「可靠性已证」；但证据不是自包含的（无 diag_db 输出文件），需读 truth DB 复现。**

| 子项 | 判定 | 证据 |
|---|---|---|
| 源码：核并发结算 | **支持** | `opencode/packages/core/src/session/runner/llm.ts:250–271`：每个 provider `tool-call` 经 `toolMaterialization.settle(...).pipe(FiberSet.run(toolFibers))` 并发结算，整轮 `awaitToolFibers(toolFibers)` 统一等待。 |
| 协议：未关闭并行 | **支持** | `opencode/packages/llm/src/protocols/openai-chat.ts` 请求体未发送 `parallel_tool_calls`（默认不关闭）。 |
| 行为：truth DB 两 task | **独立复核成立** | 只读查询 `arms/clean/kernel-data/truth_eureka.db` 的 `event` 表：`ses_ovht5lfnsuyaaqjlbfzo2iel` 的 `seq3 message.assistant` 的 `tool_calls` 数组含两个 `task`；`seq4 tool.call` 与 `seq6 tool.call` **同一 `message_id=msg_pfxoszcf55scpw4y4pg32kic`**；`seq5` / `seq7` 结果分别为 `OK-C2G1-R17STOP-...` / `OK-C2G2-R17STOP-...`；`seq10 terminal completed`。 |
| 是否过度外推 | **否（但 n=1 会话）** | W8_REPORT §2.1 只宣称「核/模型层支持」；§1/§3 同时报 `1/13` gate 命中率，未宣称可靠性。W2 README C-3「单轮 1 个」被解释为旧顺序模板的经验限制——这是**解释**，不是硬证据；但「核不串行」由 `llm.ts` + truth DB 双证，解释成立。 |
| 证据自包含性 | **不足（观察项）** | `arms/instrument/w8/**` 中没有 `diag_db` 的输出 JSON；`W8_REPORT §2.1` 只有 prose。复现需读 `arms/clean/kernel-data/truth_eureka.db`（该文件在盘，2.35MB）。 |

### 3.5 KPI 诚实（`t_ui` min / aux child-stop / `<300`）

**结论：`t_ui` 采用 `min(root, first_nonroot)` 在 note 与 W8 报告中**显式标注待人类 [V]**；未把 aux child-stop 当 KPI；`<300` **未判 PASS**。但**器械实现的是 root-preferred，不是 min**，报告中的 min 值是手工派生、无器械恒等式——这是本次最重要的观察项。**

| 子项 | 判定 | 证据 |
|---|---|---|
| `t_ui=min(root, first_nonroot)` 是否标注待 [V] | **是（文字层）** | `note.md:112` G-KPI：「确认 `t_ui` 定义（A2 已实现 root marker → `t_ui=min(root, first non-root)`，仍待 [V]）」；`W8_REPORT.md:102`：「采用值 = min(两者)（父口径）」；`:110`：「最终 KPI 留人类 [V]」。 |
| 器械是否真的算 min | **否（root-preferred）** | `timing_decomp_r17.py:253–268`：`if t_ui_root is not None: t_ui = t_ui_root; tui_policy="root"`；只有 root 缺失才用 `first_nonroot`。`product_kpi.valid` 用 `t_ui_root` 且 `identity_ok`（308–318）。 |
| 报告中的 min 值是否有器械证据 | **否（手工派生）** | `probe-par-02`：`t_ui_root=1795098966017`、`t_ui_first_nonroot=1795098965868.1` ⇒ min = 616.8ms（报告值正确）；但 case JSON 的 `metrics.D_total=765.7`（root 口径）、`t_ui_policy="root"`，**没有** `D_total_min` 字段；`identity.abs_err=0.0` 是 root 口径。`w8b1b-01` 同理：min = 600.0ms，case JSON `D_total=852.5`、`t_ui_policy="root"`。报告 §4 表把 `D_total(min采用)` 与 root 口径的 `|Δ|` 并排，易被读成 min 也过了恒等式。 |
| 是否把 aux child-stop 当 KPI | **否** | W7_REPORT §3 明示 child-stop「非产品 KPI」；W8_REPORT §1/§5 只用 root-stop 作 KPI，child-stop 仅器械验证；`note.md:95` 明示「辅助臂 child-stop（非 KPI）」。 |
| `<300ms` 是否判 PASS | **否** | W8_REPORT §5：「**未达成**。n=2 两样本（root 765.7 / 852.5；min 616.8 / 600.0）均 >300ms」；`REPORT.md` 首屏与 GATE（A1）`gate=UNDECIDABLE`；无 PASS。 |
| clean/storm 分池 | **未取证** | 两个样本的 `inner.arm="clean"` 是**实例臂名**（preboot none），不是 sessions 计数；case JSON 没有 `sessions=0` 证据。spec §3 要求 clean（sessions 0）/ storm（199）分池，W8 未记录该字段。 |

### 3.6 iterations（V0–V3）

**结论：V0–V3 真实执行；V1 诚实失败（gate 达但 pause 缺失）、V2 首次 valid、V3 未改善；未见「为通过而通过」；但 V3 的「负/中性」不是 paired 口径。**

| 轮 | 证据 | 判读 |
|---|---|---|
| V0（W7 基线） | W7_REPORT §5：3 次 root-stop gate 均 `lease_expired`（0/3） | 已知基线 |
| V1 并行扇出 + c3 长尾 | `probe-par-01/timing_decomp.json`：`gate.reached=true`（10/3）、`pause_present_at_gate=false`、`inner_reason="root_stop_control_unavailable:no_pause_control"` | 并行建树可行；暴露「能建不能停」 |
| V2 + 长流式总结 + pause 门 | `probe-par-02/timing_decomp.json`：`verdict=PASS`、`pause_present_at_gate=true`、`t_ui_root` 非 null、`D_total=765.7` | 首次 valid；W6 root 终态 live 可观测 |
| V3 去 c3 长尾 + 提示词精简 | `b1_chunk*.json`：13 案 1 valid；`W8_REPORT §6`：V3 未带来可靠性提升 | 如实记录未改善；未回滚（默认行为未变） |

- **「为通过而通过」检查**：pause 可用性门是**收紧**（排除不可停的 gate），不是放宽；1/13 被报为 `BLOCKED(gate_hit_rate)`，不是 PASS；V2 的 n=1 未被外推为可靠性。**未见** mock 镜像实现、断言实现细节、无标定窗口常量。
- **V3 判定口径**：R17-5 的回滚触发是「同栈 paired 中位恶化」；V3 没有 paired 对照，故「负/中性」只是**无改善**，不是已证负收益。W8_REPORT §6 的「负/中性」措辞应降为「未改善（无 paired 证据）」。

### 3.7 写面（W8 自报越界写）

**结论：W8 自报的写入属实；未触碰产品/主进程/核/桥/public/current-note；lead 的「接受」在四锚与 documents 中**没有记录**；写面口径存在 spec §8 与 topology W8 行的不一致。**

| 子项 | 判定 | 证据 |
|---|---|---|
| 写入属实 | **是** | `_harness/stop_pilot_r17.py` mtime `2026-11-19 23:13:11`；`arms/instrument/w8/W8_REPORT.md` 23:12:32；`batch_driver.py` 22:56:58；`diag_db.py` 23:04:18。W8_REPORT §9 自报写入 `_harness/stop_pilot_r17.py`（新增 `tree_prompt_parallel()` + `R17_TREE_PROMPT` 分派 + `PAUSE_PROBE_JS` + pause 门 + idle streak）与 `arms/instrument/w8/**`。 |
| 是否触碰产品/主进程/核/桥/public | **否（mtime 独立核验）** | 产品：`ClusterTreeTrigger.tsx` 21:58:09、`subagentState.ts` 17:05:53、`useSubagentRunning.ts` 18:44:34（均早于 W8 22:22+）；核：`server.py` 2026-11-12、`gateway.py` 2026-11-11、`lease.py` 2026-11-10、`config.py` 2026-11-18；`public/` 2026-10-06；`current-note.md` 19:57:54。W8 未写这些面。 |
| 写面口径一致性 | **不一致（观察项）** | `spec.md:152` A2 写面 = `test_reports/r17/**`（宽口径，覆盖 W8 写入）；`topology.md:58` W8 行 = `test_reports/r17/{paired,decomp,causal}/**`；`topology.md:135` W8 行 = `test_reports/r17/{baseline,paired,decomp,causal}/**`（窄口径，不覆盖 `_harness/**` 与 `arms/instrument/w8/**`）。W8_REPORT §9 自报「不在显式 allowlist，请父层裁决」。 |
| lead 的「接受」是否记录 | **未找到记录** | `tasks.md` / `note.md` / `topology.md` / `.trae/documents/20261119_模块0_R17实施记录.md` 均未出现对 W8 写面偏差的裁决/接受记录；`tasks.md:51` 的「写面未越界 已闭合」是 **A1** 口径（GATE `write_surface_check`），不覆盖 W8。 |
| 接受是否合理（实体层面） | **实质合理，程序缺失** | 写入均在测试/证据域；`stop_pilot_r17.py` 改动是 additive/env-gated（`R17_TREE_PROMPT` 未设 = `sequential`，`stop_pilot_r17.py:330–332`），默认行为不变；未触碰受保护资源。但 topology 未更新、lead 裁决未落纸，按四锚纪律属**未闭合的程序项**。 |

### 3.8 四值 / 分母

**结论：13 attempted / 1 valid、n=2、C0 n=0 自洽；invalid 分层可独立复算；无 retry 同号。batch JSON 的 `reason` 是通用值，分层需读 per-case JSON。**

| 子项 | 判定 | 证据 |
|---|---|---|
| 13 attempted / 1 valid | **自洽** | `b1_chunk1b.json` attempted 4 / valid 1；`b1_chunk2.json` 4 / 0；`b1_chunk3_spaced.json` 3 / 0；`b1_chunk4_confirm.json` 2 / 0 ⇒ 4+4+3+2=13，valid 1。 |
| n=2 | **自洽（1 batch + 1 probe）** | `W8_REPORT §8.1`：「已得 valid：root-stop **n=2**（`probe-par-02` + `w8b1b-01`）」；`probe-par-02` 是独立 probe，不在 13 案内；13 案内 valid 仅 `w8b1b-01`。 |
| C0 n=0 | **自洽** | Batch 1 只跑 C2（`--preboot-c2 none`）；未进 Batch 2，C0 未跑；`W8_REPORT §5` 明示 C2 vs C0 `UNDECIDABLE`。 |
| invalid 分层 | **可复算** | 独立枚举 13 案：`lease_expired` **8**（b1b-02/03/04、b1c-01/03、b1d-01/02、b1e-01）；`root_not_resolved` **1**（b1c-02）；`root_idle_status=null` + DOM=1 的 **3**（b1c-04、b1d-03、b1e-02）；valid **1**（b1b-01）⇒ 8+1+3+1=13。与 W8_REPORT §3 的 8/3/1/1 一致。 |
| 无 retry 同号 | **是** | 13 个 case id 唯一（b1b-01..04、b1c-01..04、b1d-01..03、b1e-01..02）；`probe-par-01` / `probe-par-02` 是不同号的迭代，不是同号 retry。 |
| batch JSON 的 `reason` | **通用，不含分层** | 所有 invalid 的 `reason` 均为 `t_main_missing:t_click_missing`；分层只在 per-case `inner_reason` / `root_idle_status`。报告分层可复算，但 batch summary 不自含。 |
| stall guard | **minor 不一致** | `b1_chunk2.json` `stop_reason="stall_4_consecutive_nonvalid"`；`batch_driver.py:103` 默认 `--stall-breaks 3`。可能是该 chunk 传了 `--stall-breaks 4`（未记录）；不影响分母与结论，但应记录参数。 |

### 3.9 独立复算 / 交叉验证（本观察新增的第二证据源）

1. **恒等式**：用 case JSON 的 `t_click/t_main/t_ui` 重算，`probe-par-02` 与 `w8b1b-01` 的 `A_main/B_render/D_total` 与 `|Δ|` 全部吻合（0.0ms）。
2. **并行 tool calls**：直接查 `truth_eureka.db`（不是只读报告）——`ses_ovht5...` 的 `seq3` assistant message 的 `tool_calls` 有两个 `task`；`seq4`/`seq6` 同 `message_id`；`seq5`/`seq7` 分别 `OK-C2G1`/`OK-C2G2`。
3. **租约有效 TTL**：直接查 `aep_lease`——有效 TTL ≈ 30000 + 续租时长，未见 180000 量级；与 8/13 `lease_expired` 一致。
4. **写面**：用 mtime 独立核验产品/核/public/current-note 均早于 W8 运行窗口。
5. **root 事实链**：读主进程 `EurekaAgentService.ts:7782/7896/7915` 与 renderer `useClusterTreeActions.ts:344–394`，确认 `scope=root` 时 root 自身进入 `terminalBySession`，再派发 `eureka:cluster-terminal`。

---

## 4. 结论等级

| 等级 | 计数 | 说明 |
|---|---|---|
| **硬阻断 / BLOCKED** | **0** | 未发现：缺失强制结构、假闭合确认、绕过预定义闭合信号、受保护写面（public/主进程/核/桥/current-note）被触碰。 |
| **软阻断 / SOFT_BLOCK** | **0** | SB-A（方向显著偏离）/ SB-B（假闭合证据）/ SB-C（批量模板化 [V]）均不成立。最接近 SB-B 的 OBS-2 仍保留 root 口径原值、min 标注待 [V]、且两口径均 >300ms，未构成假 PASS。 |
| **观察项 / OBS** | **10** | 见 §4.1。 |
| **当前不可判定 / UNDECIDABLE** | **8** | 见 §4.2。 |
| **结论** | **警示放行（CAUTION-PASS）** | **这不是「通过」，不闭合、不授权。** 观察项与不可判定项须送达人类；硬阻断 / SOFT_BLOCK 为 0 不等于可宣称闭合。 |

### 4.1 观察项（OBS）

| # | 观察项 | 证据 | 条件映射 | 优先级 |
|---|---|---|---|---|
| **OBS-1** | A2-1 的「root data-state 翻转恰好 1 次」未被器械测量；器械只记每会话首次 flip，`flip_count` = 会话数，不是翻转次数 | `probe_r17.py:1151`（`if(t.flips[id]==null)`）；`stop_pilot_r17.py:618–619`；`probe-par-02`/`w8b1b-01` `dom_flip.flip_count=3`；W6 REPORT §5 | HC-1 / SC-3 / EC-3 | **高** |
| **OBS-2** | KPI 口径不一致：spec A2-2 要求 `t_ui=min(root, first_nonroot)`；器械实现 root-preferred，`product_kpi.valid` 用 `t_ui_root`；报告中的 min 值（616.8 / 600.0）为手工派生，无器械恒等式 | `spec.md:145`；`timing_decomp_r17.py:253–268, 308–318`；`probe-par-02`/`w8b1b-01` JSON `t_ui_policy=root`、`metrics.D_total=765.7/852.5`；W8_REPORT §4 | HC-1 / SC-1 / EC-3 | **高** |
| **OBS-3** | 写面口径 spec §8（`test_reports/r17/**`）与 topology W8 行（窄 allowlist）不一致；W8 自报偏差后，lead 的「接受/裁决」未在四锚或 documents 落纸 | `spec.md:152`；`topology.md:58,135`；W8_REPORT §9；`tasks.md:51`（A1 口径） | EC-2 / SC-2 / HC-3 | **中** |
| **OBS-4** | A2 产品改动（W6）未写入 rules-6 实施记录：`.trae/documents/20261119_模块0_R17实施记录.md` frontmatter `timestamp=21:20`、`related_files` 不含 `ClusterTreeTrigger.tsx` 与 A2 测试，正文无 A2 章 | 实施记录 frontmatter / `related_files`；W6 REPORT；`note.md` §7 | EC-6 / HC-3 | **中** |
| **OBS-5** | A2 的 GATE/REPORT 未更新：`GATE.json` 仍是 `r17.w4.gate.v1`（A1），`write_surface_check` 只覆盖 A1；W9 待启动 | `GATE.json` `schema` / `generated_at` / `product_files_written`；`tasks.md:98` | HC-1 / EC-3 / EC-6 | **中** |
| **OBS-6** | 并行 tool call 的证据不自包含：`arms/instrument/w8/**` 无 `diag_db` 输出 JSON，只有 prose；复现需读 `arms/clean/kernel-data/truth_eureka.db` | W8_REPORT §2.1；`arms/instrument/w8` 文件清单；本观察 §3.9 | EC-3 / HC-3 | **低** |
| **OBS-7** | badge 可见文案是代码级事实，但 live 屏幕可见性（遮挡/z-index）未取证；`t_ui_root` 测的是 root 节点 `data-state`，不是 badge 出现时刻 | `ClusterTreeTrigger.tsx:482–489`；`probe_r17.py:1151`；W6 REPORT §8 O2；W8_REPORT §2.2 | EC-3 / EC-6 | **中** |
| **OBS-8** | V3「负/中性」不是 paired 口径；R17-5 的回滚触发是「同栈 paired 中位恶化」，V3 无 paired 证据，只能称「未改善」 | W8_REPORT §6；`spec.md:104` | SC-1 / SC-3 | **低** |
| **OBS-9** | batch JSON 的 invalid `reason` 为通用 `t_main_missing:t_click_missing`，不含分层；`b1_chunk2` `stall_4_consecutive_nonvalid` 与 `batch_driver.py:103` 默认 3 不一致（参数未记录） | `b1_chunk*.json`；`batch_driver.py:103,169–175` | SC-3 / EC-3 | **低** |
| **OBS-10** | clean/storm 分池未取证：样本 `arm="clean"` 是实例臂名，不是 `sessions=0`；case JSON 无 sessions 计数 | `probe-par-02`/`w8b1b-01` `inner.arm="clean"`；`spec.md:62` | HC-1 / EC-3 | **高** |

### 4.2 当前不可判定（UNDECIDABLE）

| # | 项 | 原因 | 证据 |
|---|---|---|---|
| **U1** | live root flip 恰好 1 次 | 器械不记重复 flip；`flip_count` = 会话数 | §3.1 / OBS-1 |
| **U2** | live「旧 run fact 不压制新 run」 | 只有单测；无跨 run live 样本 | W6 REPORT §8 O1；`ClusterTreeTrigger.test.tsx:674–704` |
| **U3** | badge 实际屏幕可见性 | 未做遮挡/z-index live 取证 | W6 REPORT §8 O2 |
| **U4** | `D_total < 300ms` | n=2 且两口径均 >300ms；无 C0；不具统计力 | W8_REPORT §5；`REPORT.md` |
| **U5** | C2 vs C0 增益 | C0 n=0；未进 Batch 2；无法 paired | W8_REPORT §5；`b1_chunk*` |
| **U6** | depth=3 行为 | env readback PASS，但模型未委派；无 depth-limit 接受/拒绝证据 | W7_REPORT §7 |
| **U7** | 3 案「DOM/root 解析断开」根因 | 执行者归因（truth DB 已见 child，DOM 读 node=1）；本观察未逐案查 truth DB | W8_REPORT §3/§8.2；`b1c-04`/`b1d-03`/`b1e-02` `root_idle_status=null` |
| **U8** | A2-4 其他窗口旋钮（`EUREKA_MAX_TOOL_ROUNDS` / `EUREKA_MAX_MODEL_CALLS`）行为 | 只有 env readback；无行为探针 | W7_REPORT §4.2；`window_readback.json` |

---

## 5. 未独立验证项（仅基于声明或未复跑）

> 以下项目**未由本观察独立复跑/取证**；不得把它们当作已验证。

1. **W6 typecheck**：`typecheck_web.txt` 的 `exit=2` 与「唯一错误 = module12 TS6133」未由本观察重跑；只读报告与文件。
2. **W6 RED 的 pre-fix 源快照**：W6 自报 O3「RED 由换入修复前文件产生，未保留 pre-fix 源快照」；本观察只能确认 RED 输出与时间序，不能独立重放「换文件」过程。
3. **W7/W8 live 样本**：本观察未重跑 MDLT；所有 live 值来自 `timing_decomp.json` / `W8_REPORT`；恒等式与 truth DB 并行证据已独立复算，但 **live 重放未做**。
4. **badge 屏幕可见性**：未做真实屏幕截图/遮挡检查。
5. **live root flip 计数**：未做逐样本 MO 重复 flip 记录。
6. **3 案 DOM/root 解析断开**：未逐案查 truth DB 的 child/grandchild 事件序；归因基于 W8 报告 + case JSON 的 `root_idle_status=null`。
7. **W8 `actual_agent_id`**：`tasks.md:107` 记录 `ses_e0bd6ac0affe1flTPjpjHDpR4P`；本观察未看到该次 `task` 工具返回原文，无法独立确认。
8. **W8 写面偏差的 lead 裁决**：未找到落纸记录；不能确认 lead 已「接受」。
9. **clean/storm 分池**：未找到 `sessions` 计数证据；不能确认样本属 clean 池。
10. **`eureka:cluster-terminal.endedAt` 的独立主进程证据**：样本实际用 `terminal_record.confirmedAt`（已核）；`endedAt` 仅作候选，未单独核对其与主进程字段的逐字节一致（其由 `record.confirmedAt` 构造，代码可读）。
11. **`opencode/packages/core/src/session/runner/llm.ts:250–271` 与 `opencode/packages/llm/src/protocols/openai-chat.ts`**：本观察**未独立读取**这两个核源码文件；并行源码证据基于 `W8_REPORT §2.1` 的引用。行为层（truth DB 两 task）已由本观察独立复核，故「核支持并行」的行为结论不依赖该未读源码；但「FiberSet 并发结算」的源码级表述属**基于执行者引用**。

---

## 6. 后续动作（建议，不闭合）

### 6.1 必须在 W9 交付前处理（否则不得把 A2 数据写入产品 KPI 首屏）

1. **OBS-2（高）**：统一 KPI 口径。二选一：
   - (a) 器械实现 `t_ui=min(root, first_nonroot)`，产出 `t_ui`、`D_total` 并过逐样本恒等式；或
   - (b) 明确 `product_kpi.valid` 只代表 root 口径，报告中的 min 值标为「手工派生、未过恒等式」，不得作为器械证据。
   无论哪种，报告 §4 的 `D_total(min采用)` 与 `|Δ|` 并排必须加注「Δ 是 root 口径」。
2. **OBS-1（高）**：为 root 单独记录「重复 flip 计数」（MO 每次 attribute 变化计数，或对 root 节点记录 flip 序列），证明 `terminal=1 ∧ DOM flip=1`；否则 K18/I-2 只能标「当前不可判定」。
3. **OBS-10（高）**：补 `sessions` 计数（clean=0 / storm=199）到 case JSON 或 preflight；否则 `<300ms` 的 clean 口径不成立。
4. **OBS-3（中）**：由 lead 对 W8 写面偏差作**显式裁决**（接受/回滚），更新 `topology.md` W8 写面为 `test_reports/r17/**`（与 spec §8 对齐）或把 W8 写入改到窄 allowlist；裁决落 `tasks.md`/`note.md`。
5. **OBS-4/OBS-5（中）**：把 A2 产品改动（`ClusterTreeTrigger.tsx` + 测试）补入 `.trae/documents/20261119_模块0_R17实施记录.md`（related_files + A2 章 + 结果）；W9 更新 `GATE.json` / `REPORT.md`，`write_surface_check` 覆盖 A2。

### 6.2 需人类 [V] / 裁决

- **G-KPI**：确认 `t_ui` 定义（root / min(root, first_nonroot) / 其他），以及 `<300ms` 是否以 clean 池为准。
- **G-CHILD-STOP-KPI**：是否把 child-stop 纳入 KPI（当前明确不纳入）。
- **G-LEASE-WIRE**：是否授权核 `_start_inline_gateway` 传 `lease_ttl_ms`（additive，默认 30000 不变）；未授权前 A2-4 行为仍 FAIL、root-stop gate 命中率仍受限。
- **W8 写面偏差**：接受 / 回滚 / 补授权。

### 6.3 可继续（不需等待）

- W8 的 `BLOCKED(gate_hit_rate)` 结论、n=2 样本、C0 n=0、`<300` 未达成——**如实保留**，不得改写成 PASS。
- A2-1 的 root marker 产品代码、红先证、单测回归——**保留**；其 live 翻转计数与 badge 可见性作为 W9 前补证项。
- A2-3 的 `A_main/B_render` 器械与恒等式——**保留**；其 min 口径按 OBS-2 修正。

---

## 7. 未闭合项汇总

| # | 项 | 状态 | 归属 |
|---|---|---|---|
| 1 | root flip 恰好 1 次（live） | **当前不可判定** | W9 / 器械补测 |
| 2 | badge 屏幕可见性（live） | **当前不可判定** | W9 / live |
| 3 | `t_ui=min` 器械化与恒等式 | **未闭合**（观察项 OBS-2） | W9 / 器械 |
| 4 | clean/storm 分池证据 | **未闭合**（OBS-10） | W9 / 器械 |
| 5 | W8 写面偏差 lead 裁决 + topology 对齐 | **未闭合**（OBS-3） | lead |
| 6 | A2 实施记录 / GATE / REPORT 更新 | **未闭合**（OBS-4/5） | W9 |
| 7 | 旧 run 不压制新 run（live 跨 run） | **当前不可判定** | W9 / live |
| 8 | C0/C2 paired n≥21 | **未闭合**（BLOCKED） | W8/W9 |
| 9 | `D_total < 300ms` | **当前不可判定 / 未达成** | 人类 [V] |
| 10 | A2-4 lease env 行为生效 | **未闭合（FAIL，核门包）** | 人类裁决 / 核 |
| 11 | depth=3 行为 | **当前不可判定** | 后续 |
| 12 | 3 案 DOM/root 解析断开根因 | **当前不可判定** | W9 / 器械 |

---

> **本观察的自身可证伪性**：后续审查者按 §2 读取相同实体文件，应能复现 §3 的判定；§5 明确列出未独立验证项；§4 的观察项均带 file:line / 路径。若发现本观察遗漏或误判，以实体证据为准并登记更正。
