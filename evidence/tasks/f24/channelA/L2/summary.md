# f24 · 通道 A · L2 跨进程契约层 · 执行记录（A-03 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-03**（[P] 组 {A-00..A-06} 之一）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ **上游** = A-00 runbook §三 L2（4 组 8 片）+ §七 L2 自检/红先证要求。
> **执行窗口**：2026-10-17 21:57:35 → 22:02:16（全量 8 片，wall 281.27s）+ 22:03:31 → 22:03:35（L2-d-1 校正复跑并入，4.0s）→ 合计 **285.27s**。另有 21:50 首轮全量（L2-c-2 写盘时 runner 元数据键缺陷中断，其 a-1..c-1 红集与次轮逐字一致——见 §六）。
> **环境**：avail 9802 → 10655MB 区间（全程 ≥ 硬门 6144MB；实测最低 9802）｜ 0 abort / 0 timeout / 0 undecidable ｜ 无窗旗标全施 ｜ 未启停共享核(4096)/桥(8770)/任何 dev 实例 ｜ 未调 question / GN-004。
> **写面合规**：只写 `test_reports/f24/channelA/L2/**`；未改测试、测试配置、`public/**`、`.trae/rules/**`、`AGENTS.md`、`modules/**`。

---

## 一、逐片结果总表（8/8 片已执行）

| 片 | 组 | 命令（要点） | collect（器械自检） | run rc | elapsed | 关键计数 | 状态 | 归因 |
|---|---|---|---|---|---|---|---|---|
| L2-a-1 | 桥接端点 | `pytest` 7 文件（backlog/capacity_params/coalesce/errors/overload/slot_decouple/sse_pool） | rc=0, **59 collected** | 1 | 51.65s | **58 passed + 1 failed** | 🔴 red（已归因） | 1F = 登记环境条件红（U0 测试债·活核在场）· §四-1 |
| L2-a-2 | 桥接端点 | `pytest` 4 文件（standalone/connection_pool_limits/governance_consumer/governance_submission） | rc=0, **101 collected** | 0 | 29.28s | **101 passed** | 🟢 green | 与 T18.1 批3（101P）逐数一致 |
| L2-a-3 | 桥接端点 | `pytest` test_u0_http_bridge.py | rc=0, **59 collected** | 1 | 181.45s（in-test 174.32s） | **57 passed + 2 failed** | 🔴 red（已归因） | 2F = 登记「2 项 kernel_unreachable 环境红」原对；+4 新增用例（允许）· §四-2 |
| L2-a-4 | 桥接端点 | `pytest` test_u0_timing.py | rc=0, **16 collected** | 1 | 2.06s | **15 passed + 1 failed** | 🔴 red（已归因） | 1F = T18.1 已登记 F2（timing fake 缺 `server`）· §四-3 |
| L2-b-1 | U6 信号 schema（三面） | `pytest` u6 网关 + e22 裁决路由（模块3面）+ e22 消费（模块0面） | rc=0, **84 collected** | 0 | 1.93s | **84 passed** | 🟢 green | 构成面在 T18.1 均绿（u6 归批8 绿组；e22 归批1/批7） |
| L2-c-1 | IPC+双拒绝+契约投影（py） | `pytest tests/contract` | rc=0, **114 collected** | 1 | 1.80s | **105 passed + 9 failed** | 🔴 red（已归因） | 9F = blackbox 契约历史债务（E35 起未更新，多档登记）；ide_panel 56/56 全绿 · §四-4 |
| L2-c-2 | IPC+双拒绝+契约投影（ts） | m9 `protocol.contract` + m10 `registry.contract`（各 1 文件） | vitest 自检行在案 | 0 | 4.16s | **m9 41 passed / m10 15 passed**（Test Files 1+1） | 🟢 green | 首值记录（无同粒度历史基线） |
| L2-d-1 | 消费方 schema 钉死 | cherry main 4 文件（SessionService / sessions / idePanelIpc / sessionStreamIpc.r17d5） | vitest 自检行在案 | 0 | 4.0s | **Test Files 4 passed (4) / Tests 71 passed (71)** | 🟢 green | 首值记录；全量 main 参照 T9G 1379（本 4 件 38+4+27+2=71） |

**总计**：8/8 执行；**4 green / 4 red（全部登记归因，0 未归因差异）**；wall 285.27s；avail 全程 ≥9802MB（每片前断言 ≥6144，无触发）。落盘原始输出 = 本目录 `L2-a-1..4.txt` / `L2-b-1.txt` / `L2-c-1.txt` / `L2-c-2.txt` / `L2-d-1.txt` + 6 个 `*.collect.txt` + `run_l2_results.json`。

---

## 二、重点证据

### 2.1 消费方 schema 钉死（逐项）

| # | 证据 | 测试 | 结果 |
|---|---|---|---|
| 1 | **样板：insert→deserialize→safeParse 全回路**（2026-08-26 逃逸点契约级回归；渲染端 `AgentSessionEntitySchema.safeParse` 整响应数组，一行不合规即全列表「获取会话失败」） | `SessionService.test.ts:360` “registered child row passes renderer AgentSessionEntitySchema after deserialize round-trip”（DB 存取全回路：insert 载荷→`deserializeJsonFields`→`safeParse`） | 38/38 ✔（L2-d-1） |
| 2 | 会话删除/注销 relay + 404 路径 + 创建 201 定向广播 + 失败不广播 | `sessions.test.ts`（4 用例） | 4/4 ✔ |
| 3 | ide-panel IPC 契约（gateState/sessionBaseline/ripgrep 等消费面） | `idePanelIpc.test.ts`（27 用例） | 27/27 ✔ |
| 4 | 会话流 IPC：登记新增⇒全量广播 / 定向透传 | `sessionStreamIpc.r17d5.test.ts`（2 用例） | 2/2 ✔ |
| 5 | 契约投影双端对账（合法【ajv 通过→decode 通过】/ 非法【ajv 拒→decode 抛对应错误码】） | m9 `protocol.contract.test.ts` | 41/41 ✔（L2-c-2） |
| 6 | registry 投影逐字段对齐 `probes.registry.json` | m10 `registry.contract.test.ts` | 15/15 ✔ |
| 7 | host_protocol 信封面钉死（16 type const / 崩溃签名字段 / 默认值回填） | `tests/contract/ide_panel`（R4/R5/R6） | 56/56 ✔（L2-c-1 的 ide_panel 面） |

### 2.2 非法载荷双拒绝（成对：合法样本先过 + 非法样本全拒）

| 面 | 合法（双接受） | 非法（双拒绝） | 证据 |
|---|---|---|---|
| host_protocol（py） | **26/26 全过** | **26/26 全拒**（缺必填/类型错/越界/未知型/未知字段/条件必填违例/FsEventFrame 投影违例） | `redproof_l2.py green` 独立复验（§三）；pytest R1/R2 参数化全绿 |
| host_protocol（m9 ts） | 合法样本【ajv 通过 → decode 通过】 | 非法样本【ajv 拒绝 → decode 抛对应错误码】（双向对账，防投影过宽/过窄） | `protocol.contract.test.ts` 41/41 |
| blackbox（py） | R2 合法快照样本过 | 缺 asOfMs/未知字段/枚举越界/processBus 非 6 行/eventTail 超限 全拒 | `tests/contract/blackbox` 拒收面全绿（9F 在版本钉死面，非拒收判据——§四-4） |

> 「双拒绝成对」= 同一判据面**两方向同时成立**（永真拒绝或永真接受都会破坏成对性）；本节两方向均有独立断言在案。

### 2.3 器械自检（观测动作发生性——8/8 片全部成立）

- pytest 片：`--co -q` 预收集 + 运行输出双证 —— L2-a-1 **59** / a-2 **101** / a-3 **59** / a-4 **16** / b-1 **84** / c-1 **114**（`collected N`，N>0 全成立）。
- vitest 片：`Test Files` 计数行在案 —— L2-c-2「Test Files 1 passed (1)」（×2 文件）、L2-d-1「Test Files 4 passed (4) / Tests 71 passed (71)」。
- **无一片落入 undecidable**（runner 内建门：rc=0 且自检成立才判 green，否则 undecidable——本批未触发）。

---

## 三、红先证（两跑制 · 全案）

> 明细与原始输出 → [redproof.md](redproof.md) / [redproof.json](redproof.json)；脚本 = `redproof_l2.py`（只读）。

- **GREEN** = `python test_reports/f24/channelA/L2/redproof_l2.py green` → **EXIT=0**（26/26 双接受 + 26/26 双拒绝 + 8 片观测在案）。
- **RED** = `... red` → **EXIT=0**；**4/4 反事实断言如期 `AssertionError`**：①双拒绝翻转双接受（喂非法样本）②双接受翻转双拒绝（喂合法样本）③计数 expected+999（L2-a-1 collected=59）④vitest 计数翻造（Test Files 999）。
- **判定 = 判据非恒真 ✔**（任一恒真会使对应反事实通过并使 fired 断言失败）。

---

## 四、差异归因（vs R-00 / 历史基线；0 未归因）

### 4-1 · L2-a-1 的 1F（登记环境条件红·U0 测试债）

- **失败**：`test_u0_bridge_errors.py::TestBridgeHistoryThreeValue::test_g2_kernel_unreachable_maps_502`（:187）——期望 `核不可达`，实得 `核返回错误状态 GET /api/session/ses_t9b/message: HTTP 404 {"_tag":"SessionNotFoundError",...}`（**活核应答**）。
- **根因（已登记机制）**：`u0_kernel_adapter.py:574` 核请求连接失败 → `reanchor_kernel_base()` 解析活核口并**重试原请求**；本窗口活核在场 ⇒「死口」请求被送达活核，错误语义从「核不可达」变为活核 404。
- **登记链**：`20261008_模块0_桥容量参数化增强.md` L139（**点名本用例** + http_bridge 2 项：「F20 支线 live 内核在场 → 重锚自愈把『死口』请求送活核」）；`20261010_模块0_桥C′写侧批量化修复.md` L43 / `20261010_模块0_R11P0治理结算假失败根修.md` L94（「既有环境红」「**登记为 U0 测试债（非本次回归）**」）；T18.1 §四（环境干净时未复现，「符合『环境条件行为』定性」）。
- **环境证据（本批实测）**：`test_reports/runtime_ports.json` kernel=**4096** 且 LISTENING（PID 13648）；`candidate_kernel_ports()`=[4096..4115]；`_probe_kernel_port(4096)=True`。
- **确定性**：两轮独立全量跑（21:50 / 21:57）红集逐字一致——非 flake，确定性环境条件红。

### 4-2 · L2-a-3 的 2F（登记「2 项 kernel_unreachable 环境红」原对）+ 4 新增用例

- **失败**：`test_kernel_unreachable_maps_502`（`AssertionError: 200 != 502`——POST /api/session 经重锚在**活核上实际执行**）+ `test_sse_kernel_unreachable_returns_500`（`httpx.ReadTimeout`——SSE 经重锚接上活核流，客户端 15s 超时而非 500）。二者即 `20261010` 两档登记的「2 例既有环境红」**原对**（同源同机制：用例假设无活核）。
- **增值数据**：collected 55→**59**（+4 新增用例，全部绿；新增允许并归因，明细归 A-07/A-08 台账）；in-test 174.32s vs T18.1 60.05s——负路径重锚+15s 超时+并发窗口负载叠加（<300s 硬限，非超限）。
- **副作用登记（重要）**：重锚使该负路径测试在**共享核上实际创建了一个会话** —— `ses_eb5d70470ffeSLY04DLx6utUsP`（2026-10-17T21:59:22，shared kernel 4096；只读查询确认）。归口 = U0 测试债的副作用面（用例假设无活核）；**本叶不处置**（共享核非本写面；处置/清账归 A-07/A-08 或 U0 债主）。若后续黑盒对账出现「核有/cherry 无」差分，此条即成因（K2C 归因锚）。

### 4-3 · L2-a-4 的 1F（T18.1 已登记 F2）

- `test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof`：`AttributeError: '_SseFlowHandler' object has no attribute 'server'` @ `u0_http_bridge.py:2216`（C′ 合流写泵演进后测试 fake 未同步 `server` 属性）。T18.1 §三-F2 已逐字登记（行号由 2186→2216 为代码演进），用户 T18.1 9F 清单（批 5 ×1）。

### 4-4 · L2-c-1 的 9F（blackbox 契约历史债务；非拒收判据）

- **9 项**（全在 `tests/contract/blackbox/test_blackbox_contract.py`）：probes version 钉 1.0.1 vs 实 1.2.0 / Probe.id enum 多 `BRG-HIST-ERRSEM`·`BRG-ABORT-ERRSEM` / registry 探针数 11≠9 / snapshot schemaVersion 钉 vs 实 1.8.0（valid/degraded/sessionRing/activityHistogram 四处）/ frames oneOf / ipc 通道多 `blackbox:renderReport`。
- **登记链**：`20261003_模块10_黑盒探针桥口参数化.md` L127（「过时…E35 起未更新；不在本批白名单——登记历史债务」）；f14 SB8 证据（`s0601_contract_change_schema.md`「可延后复核…已过时」；`L3_e60_e61/U4b_batch1`「9 failed 全部为既有契约漂移」；`U4b_batch4`「10 failed/141 passed = 9×blackbox + 1×gn004_chain」）；与 f14 登记的 **9F 精确同数同文件**。
- **判定**：测试资产债务（schema 侧经 E29/E35/E50/E57 等 s0601 批演进，测试侧未同步）；**拒收判据面（R2/R3/R4 负例）全绿**——不属产品劣化；不计入 f24 新增红。
- 附带：ide_panel 侧 **56/56 全绿**（host_protocol 冻结面零漂移）。

### 4-5 · 绿色片对照

- L2-a-2 **101P** == T18.1 批3 **101P**（逐数一致）。
- L2-b-1 **84P**：构成面（u6 / e22×2）在 T18.1 对应批均为绿组；无同粒度历史单列基线 → 记首值。
- L2-c-2 **41P/15P**、L2-d-1 **71P**：首值记录（后续复跑以此为对照）。

---

## 五、不可判定项

- **无**（8/8 片观测动作发生性成立；0 abort / 0 timeout / 0 undecidable）。
- 登记一项**后续复核项**（不改变本轮归因）：负路径环境条件红（§4-1/4-2）的「干净窗口零复现」复核需共享核停摆窗口或跨线协同窗口（共享核/桥不可由本通道启停，§4.15）；本轮已以「登记链 + 确定性 + 机制实测」三证据完成归因。

---

## 六、登记与校正（器械/命令层，防漂移）

1. **vitest CLI 校正**：runbook §三 L2-d 原位形态 `vitest run --project main --silent <4 files>` 实测被 vitest cac 解析吞参（`TypeError: Unexpected value "--silent=src/..."`，rc=1，0.7s）→ 校正为 `... <4 files> --silent`（**仅 --silent 置尾，语义不变**）→ rc=0（4 files/71 tests 全绿）。原形态失败为器械解析错误，非产品红；校正已落 runner（`run_l2.py` L2-d-1 desc 含注）。
2. **runner 缺陷修复**：首轮全量（21:50）在 L2-c-2 写盘时因 `header_meta` 缺 `exit_rc` 键中断（`KeyError`）；修复（`.get`）+ 补 merge 逻辑。首轮已完成片（a-1..c-1）产物被次轮全量覆写，**两轮红集逐字一致**（红集稳定性证据）。
3. **结果 JSON 元数据修正**：`--only` 复跑合并后 window 字段曾为局部值 → 已人工修正登记（全量窗口 21:57:35→22:02:16 + 复跑 22:03:31→22:03:35；`merge_note` 含说明）。逐片 rc/elapsed/计数与各 `.txt` 头字段为原始落盘，未改。
4. **护栏实况**：每片 subprocess `timeout=300`（0 触发）；全局 deadline 2580s（wall 285.27s）；迭代上限 = 8 片定长断言；子进程无窗 `creationflags=0x08000000` 全施；每片前 avail 断言 ≥6144MB（实测最低 9802）；未展开任何压测/长循环。

---

## 七、三段交接（rules-5 §二）

- **(1) 工程过程**：读 A-00 runbook §三 L2/§七 + spec §6.2/§七 + checklist §2.2 + `AGENTS.md §4.10/§4.13/§4.16` + R-00 基线 → 逐文件核实 8 片目标存在性（tests/contract×2、桥系 13、u6/e22×3、m9/m10 契约、cherry main×4）→ 写 `run_l2.py`（分片定义照 runbook，仅改 OUTDIR/timeout；内建护栏）→ 冒烟（L2-a-4）→ 全量两轮（修 runner 元数据键缺陷 + --silent 校正）→ `redproof_l2.py` 两跑（GREEN/RED 双 0）→ 归因取证（reanchor 机制实测 / 登记链检索 / 共享核只读核验 / 副作用会话定位）→ 本记录定稿。
- **(2) 交接状态**：**本层执行已完成，未闭合→待 A-07（覆盖审计/白名单化）与 A-08（全量复跑汇总）判定**。8/8 片在案；4 green + 4 red 全部登记归因（0 未归因）；红线项（资源护栏 / 无窗 / 写面 / 不启停共享面 / 不调 question）全部合规。**建议动作**：将 §4-1/4-2/4-3/4-4 四条登记项纳入 `channelA/known_diffs.md` 白名单（逐条归因，引用本文件）；副作用会话 `ses_eb5d7047…` 处置归口。
- **(3) 最终结果**：产物 = 本 `summary.md` + `run_l2.py` + 8 片运行 txt + 6 片 collect txt + `run_l2_results.json` + `redproof_l2.py` / `redproof.md` / `redproof.json`（均在本目录）。核心数字：**8 片 / 执行 285.27s / 4 green / 4 red-attributed / 0 undecidable**；双拒绝判据面两方向成立；红先证 RED 4/4 + GREEN 全过。

---

*文件：`test_reports/f24/channelA/L2/summary.md`｜产出：f24 A-03（2026-10-17）｜状态：已执行，待 A-07/A-08 收口*
