# R17-A note — 过程 / 判断 / 未闭合 / 接续入口

> 四锚同族交接锚点（**不是第五锚**）。三段交接：过程 / 状态（三值）/ 结果。
> 写权：本执行线程（group lead）写本文件；`current-note.md` 归主线程（G2），本线程不写。

---

## 0. 四锚读取记录

- 时间：2026-11-19（R17-A 启动；R17-A2 续批同日）
- `四锚已读: spec.md / topology.md / tasks.md / checklist.md`（`D:\eureka_agent\.trae\specs\r17-dtotal-under-300\`）
- 上游已读：R16.6 指导书（§0/§2/§3/§6/§7/§12/§13）、`R16_6_GATE.json`、`R16_6_REPORT.md`、`U5_DIAGNOSIS.md`。
- A2 前已读：`test_reports/r17/paired/W3_R2_REPORT.md`、`tree/stop_pilot/STOP_PILOT_REPORT_2.md`、`independent_review.md`。

---

## 1. 关键判断（诊断草稿区）

1. **R16.6 的断点是「渲染集 = kernel 已知会话 ∩ agents.db」**：隔离 kernel 重建 fixture root 会话后只知 2 个会话，故 fixture 树收敛为 2。人类已否决 fixture 核真值路线（R17-1）→ 必须走**现场真实树**。
2. **C2 已有骨架**（R16.6 写成 default OFF）：`readR166C2()` / `subscribePerNode()` / `notifyCoalesced()` 已存在，`useRunningChildSessions(blocks, c2Selector)` 已接 per-node 分支。R17 增量：①默认 ON；②`useSubagentRunning.ts:131` 的 terminal facts 全局订阅也需收窄；③合并 notify；④不变量与测试。
3. **C0 臂不需要改代码**：C2 提供 OFF override 即可在同 build 上跑 C0。
4. **代表树只能现场生成**：新 root + 多级子代理；node≥10 需约 10 个真实子会话。
5. **物理下限**：R13.5c `D_total 352.1` 已证明接近 300 可达；`A_main` 历史 ~110–123ms。
6. **写面纪律**：三文件是 R17-A / H-2 授权；主进程/核/桥/public 仍禁写；需动 → 闸门包。
7. **A2 新发现（lead 勘察）**：
   - **环境旋钮已存在，无需改核源码**：`EUREKA_LEASE_TTL_MS`（`session/config.py:138`）、`EUREKA_TASK_MAX_DEPTH`（`builtin_tools.py:249`）、`EUREKA_MAX_TOOL_ROUNDS`（`config.py:146`）。
   - **主进程时间戳已存在**：`SubagentTerminalRawValue.atMs` + `terminalProjection.confirmedAt`。
   - **root 终态缺失根因在渲染投影**：`ClusterTreeTrigger.rootStateOf(generating) = generating ? 'running' : 'succeeded'`；root 终态事实已由 `finalizeHumanGlobalStop → buildRootTerminalRecord → emitTerminalRecord` 产生。
   - **但 W7 实测：`EUREKA_LEASE_TTL_MS` 不达实际 LeaseStore**——`server.py:45` 内联 `WriteGateway(path, token)` 未传 TTL，`event/gateway.py:194` 用默认值，`event/lease.py:35` 硬编码 30000 ⇒ 行为上仍 ~30s `lease_expired`。修它需核源码（additive 形参）→ **闸门包**。

---

## 2. 已做（工程过程）

| 时间 | 动作 | 结果 |
|---|---|---|
| 2026-11-19 | 读 R16.6 指导书 + GATE + REPORT + U5 诊断 | 建立起点 |
| 2026-11-19 | 读产品 C2 现状 | 确认增量面 |
| 2026-11-19 | 四锚落盘 | 完成 |
| 2026-11-19 | s0401 判定：specs/证据/实施记录 ALLOWED；产品三文件 ALLOWED（R17-A/H-2）；主进程/核/桥/public BLOCKED | 完成 |
| 2026-11-19 | P1–P3 首轮（W1–W5） | C2 ON 闭合；树 PASS 11/3；0 对；报告/GATE 落 |
| 2026-11-19 | A2 P5（W6/W7） | root marker 闭合；A_main/B_render 可测；lease 不达 LeaseStore |
| 2026-11-19 | **四锚编码事故修复**：PowerShell `Add-Content/Set-Content` 以 ANSI 追加导致 5 文件中文损坏（replacement chars 137–613）→ 已用 UTF-8 全量重写恢复 | 已修复（本文件即重写版） |

---

## 3. 未闭合项（显式）

| # | 项 | 性质 |
|---|---|---|
| O-1 | C2 默认 ON | **已闭合** |
| O-2 | 真实代表树 valid ≥1 | 树已闭合；`t_ui` 样本链受 lease 限制 |
| O-3 | C0/C2 paired | A1：0 对；A2：待 W8 |
| O-4 | `D_total` 是否 <300ms | `当前不可判定` |
| O-5 | post-MO 段 | 沿用 R16.6 `UNDECIDABLE` |
| O-6 | 物理下限（`A_main`/核终态） | A2 已可测（W7 child-stop 样本 Δ=0），root-stop 分布待 W8 |
| O-7 | `current-note.md` G2 | 归主线程 |
| O-8 | **AEP lease env 不达 LeaseStore** | **核源码 additive 修复 = 闸门包**（W7 证据） |
| O-9 | root-stop gate 命中率 | W7 实测 0/3（node 5–6）；A2 需扩窗或改注入策略 |

---

## 4. 接续入口

- 四锚：`.trae/specs/r17-dtotal-under-300/`
- 首轮叶产物：`test_reports/r17/{tree,paired,arms,REPORT.*,GATE.json}`
- A2 叶产物：`test_reports/r17/arms/{root_marker,instrument}/**`
- 变更档：`.trae/documents/20261119_模块0_R17实施记录.md`

---

## 5. 台账（`task_id` 逐字回填）

| 节点 | 拉起时间 | `task_id` | 状态 |
|---|---|---|---|
| W1 | 2026-11-19 | **ses_e0cf8db8affe3LxrMR4COdjTJ8**（续接同 ID） | 已闭合 |
| W2 | 2026-11-19 | **ses_e0cf87119ffesKUAKLx4JwrbVP**（续接同 ID ×2） | 已闭合（树）/ 样本 UNDECIDABLE |
| W3 | 2026-11-19 | **ses_e0c6eeafcffee3p4k8Cq764zNe**（续接同 ID ×3） | 未闭合（0 对） |
| W4 | 2026-11-19 | **ses_e0c18d00bffeF0M1qVeutHsT99** | 已闭合 |
| W5 | 2026-11-19 | **ses_e0c2e9bccffeOdneKO4N1sPB6J** | 已闭合（0 硬 / 1 软） |
| W6 | 2026-11-19 | **ses_e0c03d2e3ffe7lz3PJpLDBtDUz** | 已闭合（root marker） |
| W7 | 2026-11-19 | **ses_e0c037c23ffeeeaPnAPILCDPx7** | 未闭合（lease 不达 LeaseStore） |
| W8 | 2026-11-19 | **ses_e0bd6ac0affe1flTPjpjHDpR4P** | 未闭合 → `BLOCKED(gate_hit_rate)`；root-stop n=2；C0 n=0 |
| W9 | 2026-11-19 | **ses_e0b9fb81cffeq4tl6gMsFTteBE** | 已闭合（REPORT/GATE A2；器械化 min + 限制） |
| GN-004(A2) | 2026-11-19 | **ses_e0b9f9508ffe0BZhK0xCAEp7KT** | 已闭合（CAUTION-PASS；0 硬 / 0 软 / 10 观察 / 8 不可判定） |

---

## 5.1 首轮结果（三值）

| 交付物 | 状态 | 关键值 |
|---|---|---|
| C2 产品接线（默认 ON） | **已闭合** | `C2_DEFAULT_ENABLED=true`；`readC2Enabled()`；per-node registry + terminal-facts 快照收窄 + coalesced notify；全部测试 PASS |
| 真实代表树 | **已闭合（树）** | 11 nodes / 3 labels / depth2；agents.db 11 行 + kernel matched 10/10；非 fixture |
| 产品 `D_total`（root-stop） | **当前不可判定**（A1） | C0 1 valid = 566.1ms（n=1）；C2 0 valid；`t_ui_root = null + root_no_terminal_affordance`（A1；A2 已修） |
| 辅助臂 child-stop（非 KPI） | 已取得 | 436.2ms / 390.3ms（2 valid，10/3）；W7 补 445.5 / 556.3ms（含 A_main/B_render） |
| C0/C2 paired | **未闭合** | A1 0 对；A2 待 W8 |
| `<300ms` | **未达成 / 不可判定** | 已测点值均 >300ms；不判 PASS |
| `A_main/B_render` | **已可测（A2）** | W7 child-stop：`A_main=156.6/168.0`、`B_render=288.9/388.3`、Δ=0.0ms |
| 异常候选 e08 | 登记 | 10/3 busy3，truth terminal=1 但 12s 内无 cluster-terminal 事件/终态 DOM（需 ≥3 复现） |

## 5.2 结构性发现

1. **root == 主会话 ⇒ root 节点无 terminate affordance**；「点击停止」= 输入栏 pause（H4 同义）。
2. **AEP `lease_ttl_ms=30000`**；且 env 旋钮未接线到 LeaseStore（W7）——行为仍 30s。
3. **树上限（默认）1+3+6=10**（`TOOL_ROUND_LIMIT=3` × 深度≤2）；env 可扩，但 lease 30s 仍卡。
4. 集群树按回合渲染 + root 无终态 → A1 KPI 不可得；A2 由 W6 root marker 补可见终态。

## 5.3 闸门包（6 条 A1 + A2 新增）

| ID | 归属 | 内容 |
|---|---|---|
| G-KPI | 人类口径 | 确认 `t_ui` 定义（A2 已实现 root marker → `t_ui=min(root, first non-root)`，仍待 [V]） |
| G-LEASE-WIRE | **核（BLOCKED）** | `_start_inline_gateway` 增加 `lease_ttl_ms` 形参并由 `ExecConfig.lease_ttl_ms` 传入（默认 30000 不变，纯 additive）；备选 `event/lease.py` 读 env |
| G-LEASE | 核（BLOCKED） | 或续租心跳（行为变更，需 fencing 语义论证） |
| G-MAIN-TS | 主进程（**已不需要**） | 既有 `atMs/confirmedAt` 已够 |
| G-DOM-LAG | 主进程（BLOCKED） | 集群树改读内存 registry 而非 60s flush DB |
| G-DOM-FLIP-ANOMALY | 产品 | e08 需 ≥3 复现 |
| G-CHILD-STOP-KPI | 人类口径 | 是否改 KPI 为子节点 terminate（A2 明确不采用） |

## 5.4 独立观察（GN-004）

- A1：0 硬阻断 / **1 软阻断 SB-A**（`t_ui` 算子化未经 [V] 却给 case 级 PASS）/ 14 观察 / 10 不可判定。
- A2-W6：CAUTION-PASS（无 HARD/SOFT_BLOCK）；O1 已修，O2–O4 残差移交 W8。

## 5.5 交付物

- `test_reports/r17/REPORT.md` / `REPORT.html`（A1；A2 待更新）
- `test_reports/r17/GATE.json`（A1；A2 待更新）
- `test_reports/r17/arms/NINE_PIECE_AUDIT.md` + `nine_piece_audit.json`
- `.trae/documents/20261119_模块0_R17实施记录.md`

---

## 6. G2

`G2 = N/A（execution thread；main-thread closeout writes current-note.md）`

---

## 7. R17-A2（续批）

- 时间：2026-11-19（人类续批：产品改动允许 / 主进程只读时间戳 / 窗口可配 / n≥21 / 继续迭代）。
- 结论：A2-1 = renderer 投影修复（真·产品可见终态，W6 已闭合）；A2-3 = 消费既有时间戳（W7 已可测）；A2-4 受核缺陷阻塞（lease env 未接线）→ 闸门包；A2-5 = `BLOCKED(gate_hit_rate)`（root-stop n=2）。
- 编码事故：本轮 lead 的 PowerShell 追加造成 5 文件中文损坏，已 UTF-8 全量重写；后续一律用 write 工具（UTF-8），禁止 `Add-Content/Set-Content` 写中文锚点。

### 7.1 Lead 裁决落纸（回应 GN-004 A2 OBS-3）

| 项 | 裁决 | 依据 |
|---|---|---|
| W8 写入 `_harness/stop_pilot_r17.py`（env 门控、legacy 默认行为已还原） | **接受**（测试域，非产品/public/核/桥/主进程；可回滚不影响产品） | `test_reports/r17/arms/instrument/w8/W8_REPORT.md` §8 自报；W9 已在报告/GATE 原样登记 |
| W8 写入 `arms/instrument/w8/**` | **接受**（证据域） | 同上 |
| topology W8 窄 allowlist 与 W8 实际写面 | **以本节裁决为准**：允许 `_harness/**` 与 `arms/**`（仅为测量器械，不触碰产品） | 本表 |
| GN-004 OBS-1（root flip 计数未测）/ OBS-10（clean 池 sessions=0 未取证） | **按 `UNDECIDABLE` 报告**，不得写成 PASS | 见 W9 更新后的 REPORT/GATE |
| GN-004 OBS-2（`t_ui=min` 器械化） | **要求器械实现 min 并由器械输出**；报告中的手工派生值在器械化前只能标 `derived_manual` | 见 W8 续接与 W9 补丁 |

---

## 8. R17-A3（续批「全部批准、能继续就打」）

- 时间：2026-11-19（人类批准 G-LEASE-WIRE + 只读 commit 标记 + 继续迭代）。
- 目标：解除 lease 硬阻断 → n≥21 valid + C0/C2 paired → 以 `B_render` 为主刀迭代 → `<300ms` 判定。

### 8.1 Lead 勘察（已确认）

1. **G-LEASE-WIRE 的最小面**：`WriteGateway.__init__` **已支持** `lease_ttl_ms`（`event/gateway.py:194`，默认 `DEFAULT_LEASE_TTL_MS`）；`AepController` 已收 `config.lease_ttl_ms`（`session/server.py` build_runtime）。**唯一断点 = `_start_inline_gateway(db_path, token)` 未传 TTL**。修复 = 该函数加 `lease_ttl_ms` 形参 + `build_runtime` 传 `config.lease_ttl_ms`；默认 30000 不变；**无需改 `event/lease.py`**。
2. **commit 标记**：`D_DOM/D_commit` 当前 `null+no_commit_timestamp`；只读 mark 应落在 renderer 事实应用/提交后（不改变语义）。
3. **迭代主刀**：`B_render_adopted` 243.5–450.1ms；`A_main` 166.7–356.5ms；先压 B_render。

### 8.2 A3 波次

P8 = {W10 核 additive ∥ W11 只读 mark}；P9 = {W12 n≥21 + 迭代}；P10 = {W13 报告 ∥ GN-004 A3 复核}。
注意：W10 源码改动需**新起隔离实例**才生效；不重启共享核/桥。

### 8.3 进展

| 节点 | task_id | 结果 |
|---|---|---|
| W10 | `ses_e0b7f1a2cffend4DMS1oMhcSMQ` | **已闭合**：`server.py:40/45/62` 传 `lease_ttl_ms`；默认 30000 不变；env 180000 生效；`lease_expired` 0；fencing 回归 34 passed |
| W11 | `ses_e0b7ef175ffe1rTpM6iw7L8vDR` | **已闭合**：`window.__r17commit`（applied/notified/committed，≤64，`__eureka_f02_instrument` 门控）；零副作用（渲染/通知计数相等）；harness 已接线；live D_commit 待 W12 |
| W12 | `ses_e0b622045ffeULj3e45hJdIzpA` | **未闭合**：lease 180194ms / commit mark 生效（D_commit 106.2 / D_DOM 20.3）；14 attempts / 2 gate hits（14%）→ `BLOCKED(gate_hit_rate)`；唯一完整 C2 样本 757.0ms（A_main 378.6 + B_render 378.4）；C0 无 t_main（R-C0-MAIN）；面板 ≥10 渲染仅 2/14（R-PANEL） |
| W14 | `ses_e0b382d2effe1auSGsGxsWETz7` | **未闭合（闸门包）**：R-PANEL 根因 = 主进程 kernel session list 契约漂移（`/api/session` 404 → `/session` 200 `{sessions,next_cursor}` 行键 `session_id`，主进程只认 Array/`{data}`+`r.id` → backfill/reconcile/heal 永久 fail-closed；`EurekaAgentService.ts:9634/9701/9764`）；次因登记滞后 ~79s + 嵌套父链断（子树=4）。未改产品，闸门包 G1（解析兼容）/G2（补锚 sweep） |
| W15 | `ses_e0b37f35effeT4LivNAGDUJObs` | **未闭合（闸门包）**：C0 与 C2 主进程同路径；C0 缺失非器械问题——`finalizeHumanGlobalStopInner` 活动快照判空（`:7849`）→ root record 从未产；器械已补 store 直读（只读）。闸门包 A（修 busy/活动判定）/B（paired 仅 D_total）/C（先查竞态；建议 C→A） |
| W16 | `ses_e0b1c797bffe0BHfsIa0xqEvt6` | **未闭合（R-PANEL 硬阻断）**：v1 1/7（C2 638.4ms：A_main 111.6 + B_render 526.8 + D_commit 148.5 + D_DOM 29.0）；v2 补偿扇出 + rounds=12 → kernel 10–21，但 **DOM 1–9（从未 ≥10）** → gate 0/10。结论修正：**瓶颈不是模型扇出，是 DOM 面板登记/渲染链**（承 W14）。n=1；C0 n=0；`<300` 未达 |

### 8.4 A3 关键结论（lead 汇总）

1. **G-LEASE-WIRE 成功**：lease 180194ms；8/13 → 0 `lease_expired`；默认 30000 不变；fencing 回归 34 passed。
2. **只读 commit mark 成功**：`D_commit` / `D_DOM` 可测（C2 148.5 / 29.0；恒等式 Δ=0）。
3. **n≥21 仍不可达**：v1 1/7、v2 0/10；kernel 10–21 vs DOM 1–9。根因链：
   `kernel /session` 契约漂移（`/api/session` 404 → `/session` 200 `{sessions,next_cursor}` 行键 `session_id`）→ 主进程 `EurekaAgentService.ts:9634/9701/9764` 解析失败 → backfill/reconcile/heal **永久 fail-closed** → 登记滞后/父链断 → 面板 DOM 不足（R-PANEL）。
   **主进程行为修复 = 闸门包**（本次 A3 只授权「只读插桩」）。
4. **root 终态记录 no-op**（W15）：`finalizeHumanGlobalStopInner` 活动快照判空（`:7849`）→ root record 不产 → `t_ui_root` 偶发 null（W16 p01）。**主进程行为修复 = 闸门包**。
5. **性能现状**：唯一完整 C2 样本 638.4ms（B_render 526.8 主导，A_main 111.6）；`<300` 未达；n=1 无统计力。迭代 V4a（长总结）/V4b（scene switch 默认关）/V4c（kernel 刷新负收益回滚）/V4d（selfcheck 假阴修复）/V4e（poll trace）——无 ms 级产品优化进入。

### 8.5 GN-004 A3 复核（1 硬阻断）与 lead 处置

- W13 `ses_e0ad5a8afffe17WUVNAawSTEpU`；GN-004 A3 `ses_e0ad57a26ffemy5VgsVgP77sso`（文件 `independent_review_a3.md`）。
- **HB-1（P0 流程红线，如实登记）**：W16 批驱动整轮墙默认 **1180s**；实测 chunk `359.2 / 361.7 / 541.9s`（>300s）且未取 `--approved-overrun`/人类审批 → 按 `AGENTS §4.13 v46` 属**第一等工程事故候选**，该批**不得作为合规闭合证据**。处置：本线程承认；后续一律单批 ≤300s；补审批或禁止该驱动。
- 高优先观察：lease 红先证是格式化字符串非真实 `assert`；R-PANEL 不应写成单一 primary 根因（006 同窗 DOM=10，00:40–00:55 仍 379 行 fail-closed）；W16 v2 `agents.db 11–16` 无持久证据；`stop_pilot_r17.py` 源缺失（pyc 回退）；tasks/topology 台账滞后（已由 lead 补）；GATE `file_line_drift` 方向反；GATE 写面漏 `vitest.config.ts`；clean 池未取证。
- 口径统一（lead 裁定）：报告必须分列 **`valid_full` / `valid_d_total_only` / `operationalised`**；`pairs=0` 与 `rejudge.paired[0]` 必须显式解释；`<300` 不得据 PASS。

---

## 9. R17-RERUN（2026-11-20，新中层独立；不复用旧 lead）

- 四锚已读：`spec.md / topology.md / tasks.md / checklist.md` + 本 note（2026-11-20，全文原读）。FIX 报告 `test_reports/r17_fix/REPORT.md` 仅作输入，不采信。
- 纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口。

### 9.1 FIX 复核 = PASS（独立）

- **源码 file:line 真实生效**：R-PANEL `EurekaAgentService.ts:9679`（`r.id ?? r.session_id`）/ `:9708-9726`（`{sessions,next_cursor}`）/ `:9748-9766`（复用解析、非法仍 throw）；R-ROOT-NOOP `:7849-7886`（fresh busy 复核）/ `:7926-7933`（`targetRunId !== null` 才不 null）。
- **单测**：F40 adapter 复跑 8 files / **129 tests PASS**（含 r17Fix 11）；**HB-1 守卫 PASS**（默认 285/112/30；`--whole-s 301`/`--per-case-s 118`/`--stall-s 31` spawn 前拒绝；消融红对照承重）。证据 `test_reports/r17_rerun/fix_verify/**`。

### 9.2 LIVE 重跑 = BLOCKED(dev_bringup)

- 三次 `start-dev`（offset 70：kernel 23342 / bridge 8781 / dev 5243·9403·23403）：① `--start` kernel READY、dev 未 spawn；② `--start-bridge` bridge READY；③ `--start-dev` → `BLOCKED api_config_cache_port_mismatch:23404!=23403`（已把 arm 证据 `api-server-config-cache.json` 的 port 23404→23403，数据面）；修后 → `dev_not_ready:NOT_READY`，`post_ports` 0/3，无 offset-70 electron-vite，start_dev 日志无本次写入。
- 归因（真实证据）：他路 offset-59 实例（5232/9392/23392，起于 **2026-11-19 17:58**）在场且**非本线程所有**；`start_dev.py` 2026-11-20 改「detached + 实例状态 + 幂等 + HSG」；D: ≈3.17GB（clean arm ≈1,029MB，含 291MB ide_panel baselines；dev70_stdout.log 724MB）。
- **额外**：launcher `RECONCILE_DELAY_MS=3600000 / MAX_ATTEMPTS=0` ⇒ 即便 dev 就绪，R-PANEL reconcile 解析路径在本配方下不被 live 触发。

### 9.3 判定（四值）

| 项 | 判定 |
|---|---|
| FIX 复核 | **PASS** |
| 真实代表树 valid ≥1 | **BLOCKED(dev_bringup)** |
| C0/C2 paired `n≥21` | `UNDECIDABLE` |
| `D_total` / `<300ms` / 物理剩余 | `UNDECIDABLE`（无 live 样本，非产品 PASS/FAIL） |
| 写面 / 清理 / 不伪造 | PASS |

### 9.4 写面与台账

- 写：`test_reports/r17_rerun/**`；`test_reports/r17/arms/clean/userData/api-server-config-cache.json`（数据面 port 定点）；`test_reports/r17/{GATE.json,REPORT.md}`（RERUN 段）；本 note + `tasks.md`。
- 未写：产品 renderer、主进程、`public/**`、核、桥、`current-note.md`。
- 本线程＝单装置串行闭包（唯一重实例窗口，不可并行），未向下委派；`task_id = null`（无 `task` 拉起，如实登记）。
- 清理：自起 kernel 23342 + bridge 8781 已停；offset-59 与 shared 23336/8770 未触碰；orphans=[]。

### 9.5 接续（供人类 [V] / 主线程 G2）

- LIVE 未跑：需**无他路实例占用窗口**，或清 D: 空间（`dev70_stdout.log` 724MB / 旧 baselines），或显式允许停 offset-59（非本线程权限）。
- 若要 live 验证 R-PANEL 解析：需在隔离 launcher **开启 reconcile**（测量配方变更，需 lead/人类决定；不改产品）。
- 交付：`test_reports/r17_rerun/REPORT.md` + `GATE-rerun.json`。

---

## 10. R17-TREE-FIX（2026-11-20，新中层独立；簇树可测）

- 四锚已读：`spec.md / topology.md / tasks.md / checklist.md` + 本 note（2026-11-20，全文原读）。纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证。
- 组级契约：`test_reports/r17_tree_fix/GROUP_CONTRACT.md`；报告：`test_reports/r17_tree_fix/REPORT.md`；变更档：`.trae/documents/20261120_模块0_R17集群树可测修复.md`。

### 10.1 A/B 归因（**非同 root/同实例**；窄义结论）

| 臂 | case | root | node | label@gate | root_k | root_busy | t_ui_root | D_total | inner |
|---|---|---|---:|---|---|---|---|---:|---|
| C2 ON | `tf-d03-c2on-fast` | `…7jyjev3ui` | 10 | 2 | `ses_5vay…` | true | valid | 1310.6ms | PASS |
| C2 OFF | `tf-d05-c2off-fast` | `…pqr07n9bd` | 10 | 2 | `ses_f2t2…` | true | 有值 | 1676.4ms | UNDECIDABLE(terminal_ingress=0；stop 后核侧无 terminal/继续扇出) |

- **窄义成立**：C2 ON 本身可达 10/2/root_k/root_busy ⇒ 先前 `9/0/root_k=null/root_busy=false` **不归因到 C2 收窄**；静态同向。
- **强义不宣称**：两臂**非同 root / 同实例**（d03 pid 31216/kernel 14996；d05 pid 29928/kernel 12536；中间整栈重启），不能称“C2 无影响/等效”。
- 先前 null 的根因 = **测量配方合取**：
  1) `timing_decomp_r17.py:45-49` / `build_tree_r17.py:48-58` 默认指向非 per-offset 的桥/核/DB（8781/23342、基库 4 行、空 truth DB）；`batch_driver_r17r3.py:181-183` 未传 offset/DB。
  2) `leaf_ping_n=10` 使 10 节点在 100s 窗内未建完（d02 `knew=9`）。
  3) label 在 compact 恒 0；fullscreen 仅在 node≥10 ∧ root_busy 时进入。
- 修正：显式 per-offset env（8788/23349/`userData-77`/`kernel-data-77`）+ `--leaf-ping-n 2` + `R17_PANEL_REFRESH=kernel`；**gate 未降、无 fixture、产品零改动（mtime 级）**。
- **非单变量**（GN-004 OBS-5）：d02→d03 同时改 leaf 10→2 与 refresh，未拆单因。

### 10.2 树可测（valid，one-shot）

- d03：`node=10 / label=2 / root_k 已解析 / root_busy=true / pause_present=true / t_ui_root valid`；`D_total=A_main 487.2+B_render 823.4=1310.6ms`（identity abs_err=0）。
- 三源：agents.db 子树 11（root+10；第 11 个在 stop 后 614ms 创建）/ kernel 后代 10 / DOM 10；fullscreen entered。
- **稳态未建立**：`node=10` 仅 1 次 poll；trace 有 `node=1↔10` 振荡（探针 close/open refresh 自扰，`stop_pilot_r17.py:404-405`）。只称“可测”，不称“稳定出现”。
- 稳定性补样：d04/d06 `BLOCKED(resource)`（avail_min 5919.1/6129.4<6144）；d07 未跑。**不伪造、不硬闯。**

### 10.3 残差

1. 产品 H-M1：长回合首回合在飞窗 UI root 行 `agent_session_id` 为空、核镜像行另立（`EurekaAgentService.ts:1280-1297` / `SessionMessageService.ts:314` / `SessionService.ts:1328+`）；本树门用 nonce 规避，建议另立支线修持久化时机。**证据口径**：H-M1 的 DB 证据来自 r3v2d 的窗口，`struct.rows=0` 是错库伪信号，不作“映射缺失”直接证据。
2. harness：`build_tree_r17.py:48` 的 `CHERRY_DB` 仍硬编码基库（`db_nodes=0`）；干净 R17 前参数化为 per-offset。
3. **C2 OFF stop 语义 = 当前不可判定**（不是单纯器械差异）：d05 truth DB 无 terminal，stop 后仍扇出（子树 10→23）；需单独立项拆分。
4. 性能 `D_total` 1310.6/1676.4ms（B_render 主导）；`<300ms` 未判定。
5. 复跑：`R17_V2=1` 等 env 未进 case artifact；配方见 `test_reports/r17_tree_fix/RECIPE.md`。

### 10.4 台账

- 叶 A `ses_e08468b0affevMSG33POfvj4fw`（renderer 链静态）；叶 B `ses_e08466fbeffevxfheHNMG4R4HH`（main/registration 静态）；GN-004 `ses_e082ba15fffemC8v2L9AyemTlo`（CAUTION-PASS，无 HARD，SB-B 已降标）；本中层 `task_id` 由拉起方回填。
- 写面：`test_reports/r17_tree_fix/**` + 四锚/note + 变更档；未写 `public/**`、核、桥、启动脚本、`current-note.md`、offset-59、`test_reports/r17/{REPORT,GATE}`；共享面未由本线程启停。
- 清场：offset-77 自起栈已 `run_r17 --stop`（精确 PID 树），residue=[]；`stack_stop.log` 15:10 FAIL 仅因 23333 外部 owner 变化，`stack_final_stop` PASS。

### 10.5 状态

- **TREE_READY（one-shot 可测）**；**不宣称** R17 全量、C0/C2 paired n≥21、`<300ms`、`D_total` KPI、干净 R17 重跑、“稳定出现”。GN-004 = CAUTION-PASS（独立观察，不作闭合）。

---

## 11. R17-CLEAN（2026-11-20，新中层独立）

- 四锚已读：`spec.md / topology.md / tasks.md / checklist.md` + 本 note（2026-11-20 全文原读）。纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证。
- **先修 harness 振荡**（任务第 2 条）：`build_tree_r17.py` 加 `advance_stable_streak/stable_gate_ok`；`stop_pilot_r17.py` opt-in `R17_GATE_STABLE_POLLS`（默认1=legacy）+ `R17_SUPPRESS_REFRESH_AFTER_BIG`（默认0=legacy；用 `seen_node_ge_min` 触发，覆盖 label<2 阶段 per GN-004 OBS-3）。红先证 `all_pass=true`。变更档 `.trae/documents/20261120_模块0_R17-CLEAN振荡修复.md`。
- **配方冻结**：offset77/userData-77/kernel-data-77/bridge8788/kernel23349；每次 `--provision`。
- **bringup**：PROVISIONED（sessions 199→0）→ kernel READY（28992/23349）→ bridge READY（36108/8788）→ dev READY（30012，5250/9410/23410）→ readiness `BLOCKED(resource_avail_low:5745)`。
- **live 采样 = BLOCKED(resource_avail_low)**：栈起来后 avail 稳定 5546–5668MB（37 样本、34/34 个 1.5s 窗 <6144，100% 低于）→ 真实不足（他路 59/71 + ~6GB 会话，非本线程）。n=0 valid；`D_total`/`<300`/物理剩余 = UNDECIDABLE。未降 6144、未伪造。
- **清场**：`--stop` PASS，residue=[]；本实例 5 口 FREE；共享 8770/23336/8779/23333 与 offset-59 未变。
- **GN-004**（`ses_e08105b98ffeySz5F3mTuf2mzi`）= CAUTION-PASS（技术无硬阻断；SB-1 over-claim + OBS-1 rules-6 文档 + OBS-3 覆盖 + OBS-5 四锚 已本轮处置）。
- **残差/接续**：起栈前需 `avail≥8192MB` 稳定或人类给独占窗口；续跑按 `test_reports/r17_clean/RECIPE.md`；再跑时把 avail 原始序列落盘以复算 1.5s 窗。

---

## 12. R17-CLEAN2（2026-11-20，新中层独立）

- 四锚已读（2026-11-20 全文原读）：`spec.md / topology.md / tasks.md / checklist.md` + 本 note。纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证；clean 池独立取证。约束（人类派单）：产品 UI 不是根因；不改 C2/树算法；只跑干净 R17。
- **bringup PASS**：provision（sessions 199→0）→ kernel 38900/23349 + bridge 8252/8788 + dev READY（5250/9410/23410）→ readiness 8/8；ownership ok / preflight PASS。清场前 avail 7189–8477，硬门 6144 未降。
- **干净重跑（clean 池）**：attempted 18（9 C2 + 9 C0）/ **valid 9 strict（5 C2 + 4 C0）** / invalid 9（不计分母）：`root_idle_before_gate`×2、`100s timeout`×2、`c2_override_not_established`×2、`capture_install_failed`×3。树门 9/9（node≥10, label=2, root_busy）；稳定门修复 **live 首证**（连续 3 poll 稳定触发，无 `node=1↔10` 振荡）。
- **`D_total` p50=1002.5ms**（min 776.0 / max 1830.0；C2 p50 946.4 / C0 p50 1209.0）；`A_main` p50 199.0、`B_render` p50 838.0、`D_commit` p50 114.0、`D_DOM` p50 16.7。**`<300ms` 未达 = FAIL（非 PASS）**；n=9<21 为分母残差。
- **分解关键**：`B_render = notify_gap + render`；`notify_gap`（t_main 确认→根节点 React render_start）p50 **748.9ms** 主导，真实 React render 仅 p50 114.3ms → 佐证「产品 UI 不是根因」；消除 notify 间隙需主进程/桥改动（**闸门项，未授权**）。物理剩余估计：去 notify≈ `A_main+render`≈313ms median / 184ms best（估计，非实测 PASS）。
- **不变量 9/9 PASS**：terminal=1 / root DOM flip / ids unique / commit_seq 有值 / 恒等式 `D_total=A_main+B_render` abs_err=0。
- **器械**：`probe_r17.inject_robust` 注入硬化（pre-boot reload 后 Enter 吞键 → 原生 setter + send 控件点击回退；Enter 成功路径不变）；变更档 `.trae/documents/20261120_模块0_R17CLEAN2注入硬化.md`；分类判据红先证 `evidence/redfirst_classify.json all_pass=true`（8 RED + 4 GREEN）。
- **清场 PASS**：residue=[]；本实例 5 口 FREE；共享 8770/23336/23333/8779 与 offset-59 未变。
- **台账/残差**：本中层 `task_id=null`（人类直接派单，非 task 工具拉起；无子代理 live 委派）。残差：n<21（真实模型扇出 ~50% + 单实例 ~10 案后 CDP 降级，需周期性受控重启）；`<300` 未达（notify_gap 主导，属主/桥面）；B_render 方差大（首案最低 776ms）。GN-004 本轮未发起（非闭合前提）。
- **交付**：`test_reports/r17_clean2/{REPORT.md,GATE.json,ANALYSIS.json,evidence/**,measure/**}`；`test_reports/r17/{REPORT.md,GATE.json}` CLEAN2 指针段。
---

## 13. R17-NOTIFY-FIX（2026-11-20，新中层独立）
- 四锚已读（2026-11-20 全文原读）：`spec.md / topology.md / tasks.md / checklist.md` + 本 note。纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证；offset-77 配方；共享不重启；offset-59 不碰；按 PID 清场。
- **定位**：基线 notify_gap p50 748.9 = S1 668.3（89.2%）+ S2 0.1 + S3 11.2；S1 内部 = pre 192.6 + Σ前序 sibling 整树 commit 222.0 + post 129.4；每周期 `render_start→iso_layout` 137.5–352.6ms（`label_end→label_layout` p50 171.2）；root 恒最后。等式「ng≈Σsibling commit」证伪（p50 ratio 0.41，pearson 0.819）。证据/行号：`test_reports/r17_notify/analysis_L1.md`。
- **修复（最小）**：`terminalEventQueue.ts`（新增）终态窗口事件同帧合并；`subagentTerminal.ts:106`、`useClusterTreeActions.ts:388-398,457-458` 改走合帧；root record 投影后同步 flush；root 优先派序。回退 `__eureka_terminal_event_batch=false`。变更档 `.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md`。
- **消融**：A 臂（仅延迟合并）3 例 notify 900.9/903.3/998.1（root 被排队 sibling 压后）；`entry_narrow=true` 无影响（已回退默认 OFF）。最终 B 臂 `nf-007-c2` notify **638.1**（−110.8/−14.8% vs 基线 p50）、D_total 1016.9、A_main 128.4、B_render 888.5、render_ms 250.4；invariants PASS；evt 三事件同 task 跨度 1.8ms。
- **判定**：n=1（最终变体），未确认显著；`D_total<300` = FAIL；n≥21/paired = NOT MET（`nf-008/nf-009` `BLOCKED(resource_avail_low)`，avail 5657–6271MB，外部会话 ~7.5GB；未降 6144）。
- **残差主源**：剩余 ~616ms = 渲染器主线程在终态处理前被 sibling 整树 commit 阻塞；缺 `send_at/ipc_recv/lag` 锚 → 主 send 延迟 vs renderer busy 当前不可判定。
- **清场**：本实例 5 口 FREE、residue=[]；stop FAIL 因外部 8770 owner 漂移（23188→13996），非本线。交付：`test_reports/r17_notify/**` + `test_reports/r17/{REPORT.md,GATE.json}` 指针。本中层 task_id=null；L1 `ses_e079c7103ffeSC92kGcF58bln6`。
