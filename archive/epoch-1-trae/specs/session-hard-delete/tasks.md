# session-hard-delete · 执行面（tasks.md）

> **锚位**：任务四锚之「执行面」（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md / 交接=note.md）。
> **进度五态**：未开始 / 进行中 / 已完成 / 阻塞 / 当前不可判定。
> **纪律**：`actual agent id` 未启动保持「待回填（启动后填入真实拉起 ID）」；缺失写「缺失（原因）」；主线程内联注明「主线程（非 subagent）」。

---

## 〇、批次总览

| 批次 | 内容 | [P] | 三值 |
|---|---|---|---|
| H0 规划闸门 | 中层写 2 变更档 + 四锚（spec/topology/tasks/checklist） | — | 未开始 |
| H1 并行实施 | K / W / B 三叶 [P]×3 并行 | [P]×3 | 未开始 |
| H2 整合验收 | 聚焦测试（K/W/B）+ 交叉校验 + 残差 | — | 未开始 |
| H3 收口 | 中层回报闸门包 → 主线程 G2 closeout | — | 未开始 |

**检查点**：`CP-H0`（四锚/文档）｜`CP-H1-K`（核）｜`CP-H1-W`（桥+Cherry）｜`CP-H1-B`（备份+附件）｜`CP-H2`（整合测试绿）｜`CP-H3`（G2）。

---

## 一、逐次委派台账

> 字段不可删减。`time_wall`（委派契约/计划层）：`step≤30s / case≤120s / whole≤300s / stall 30s / avail≥6144MB / RSS<1GB / finally 精确清理 / 证据 run-scoped / wall_violation 必记`。本波为代码实现 + 单测（非 MDLT 正式案），测试执行不启动 dev/GUI。

### 1.1 支线级

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| H0 | — | 中层（子代理承载） | 2 文档 + 四锚 | 只读上游，只写 `.trae/documents` + `.trae/specs/session-hard-delete` | 2 md + 4 锚 | 本目录 | H0 前 | —（纯规划，不执行测试） | 缺失（本层 task_id 由主线程捕获；本层不自指） | 已完成 |

### 1.2 叶级（[P]×3 并行）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 隔离 brief | 预期产物 | 第二落点 | 失败回退 | time_wall | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| H1-K | H1 | `general` | 核 purge（event/gateway/port/session/cold/terminal_txn + 测试） | 写面=`modules/模块i_EurekaProkaryon/**` | 见 §K | `tasks.md`/`checklist.md` | `CP-H1-K` | step≤30s / case≤120s / whole≤300s / stall 30s / avail≥6144MB / RSS<1GB / finally / wall_violation | `ses_d8be981b5ffeenImG8asQOmFsG` | 已完成 |
| H1-W | H1 | `general` | 桥 + Cherry 接线（级联/目录/广播/消息按钮 + 测试） | 写面=`u0_http_bridge.py` + cherry src（除 B 面） | 见 §W | 同上 | `CP-H1-W` | 同上 | `ses_d8be9483cffe1EoDCoX8kgyxnk` | 已完成 |
| H1-B | H1 | `general` | 备份归档清理 + Files API 附件 + 测试 | 写面=BackupManager/新服务/EurekaFilesService | 见 §B | 同上 | `CP-H1-B` | 同上 | `ses_d8be9110bffeJ4aQVGFWlGnCIG` | 已完成 |

**复核修复轮（2026-12-14 复核 FAIL → D1–D12，续接原 task_id）**

| 叶 | 修复项 | actual agent id（续接） | 状态 |
|---|---|---|---|
| K | D1 冷面接线 / D4 级联+跨shard / D5 partial / D12 secure_delete 复位 | `ses_d8be981b5ffeenImG8asQOmFsG` | 已完成 |
| W | D2 附件 / D3 远端+自选备份 / D4b 备份级联 id（handler/SessionService） / D9 并发幂等 | `ses_d8be9483cffe1EoDCoX8kgyxnk` | 已完成 |
| B | D4b 多 id / D6 条目上限 / D7 只读 / D8 缺列 fallback | `ses_d8be9110bffeJ4aQVGFWlGnCIG` | 已完成 |

**最终收口轮（2026-12-14 ND1–ND5，续接原 task_id）**

| 叶 | 修复项 | actual agent id（续接） | 状态 |
|---|---|---|---|
| K | ND3 stop/reopen 锁 / ND4 跨 shard 附件并集 | `ses_d8be981b5ffeenImG8asQOmFsG` | 已完成 |
| W | ND1 partial 透传 / ND5 404 语义 | `ses_d8be9483cffe1EoDCoX8kgyxnk` | 已完成 |
| B | （本轮无 ND 项） | `ses_d8be9110bffeJ4aQVGFWlGnCIG` | 无变更 |

### 1.3 整合

| 阶段标签 | [P]组 | subagent_type | 任务包 | 预期产物 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| H2 | — | 中层（子代理承载） | 整合 + 聚焦测试 + 交叉校验 + 残差 | 测试命令/结果记录 + 残差表 | 本目录 | 已完成 |

---

## 二、K 叶契约（核 purge）

**角色/边界**：叶；写 `modules/模块i_EurekaProkaryon/**`；不写 bridge/cherry/public/.eureka/rules。
**交付物**（逐项）：
1. K1 `event/purge.py`：`purge_session(conn, aggregate_id) -> {removed_events}` 单事务 SQL（见 spec §三-A 顺序）；`event/store.py::EventStore.purge_session` 开 `BEGIN IMMEDIATE`→调 purge→重算 `_event_count/_terminal_count`→提交→`wal_checkpoint(TRUNCATE)`；连接 `PRAGMA secure_delete=ON`；失败 rollback。源码 `EventStore` 不出现 `DELETE FROM event`。
2. K1 test：`event/test_event.py` 扩展；更新 `test_rewind_is_sole_delete_path` 白名单 `{event/rewind.py, event/purge.py}`；保持泛型 API 守卫绿；红先证。
3. K2 `cold/purge.py` + `ColdStore.purge_aggregate` + `cold_purged` 墓碑 + `ingest` 命中墓碑返回 `skipped_purged`；`cold/store.py` 无 DELETE；`cold/test_cold.py` 更新守卫 + 新增 purge/防复活测试。
4. K3 `TerminalTxnControlStore.purge_session(session_id)`（删 terminal_txn/terminal_txn_target；in-flight 409）+ 测试。
5. K4 `event/gateway.py` 新增 `PURGE_PATH=/internal/event/purge` + `_op_purge` + `_STATUS_BY_CODE` 复用闭集；`event/port.py` `EventWritePort.purge` + `LocalEventStorePort.purge` + `HttpEventWritePort.purge` + `PurgeResult`；`session/event_port.py` `EventPort.purge_session` + `GatewayEventPort.purge_session`；`session/fake_event_port.py` purge；测试。
6. K5 `session/execution.py::purge_session`（级联收集 parentID、预检 busy/children/in-flight、子→父、Files 附件 id 收集后 best-effort 调桥/port）；`session/router.py::purge_session`（转发属主 shard；成功 `_invalidate_readmodel_after_rewind()`）；`session/http_api.py` `_RE_SESSION_GET` 分支内 `method=="DELETE"` 分发；测试（幂等 200 / 409 busy / 409 children / 404 或 already_absent）。
**消费者**：W（`DELETE /session/{id}` 语义）；主线程整合。
**验收**：见 checklist §二；红先证双跑。
**失败回退**：`CP-H1-K`；测试用临时 DB。
**拓扑依赖**：K4 依赖 K1；K5 依赖 K1–K4。
**成本窗口**：K1–K5 串行；单测 ≤120s/案；整轮 ≤300s。

---

## 三、W 叶契约（桥 + Cherry 接线）

**角色/边界**：叶；写 `modules/模块0_核适配层/u0_http_bridge.py` + `cherry-studio-v1.9/src/**`（**除** BackupManager/新备份服务/EurekaFilesService）；不写 K/B 面/public/.eureka/rules。
**交付物**：
1. W1 `u0_http_bridge.py::_handle_session_delete` 改 kernel-first：解析核 id → 调核 `DELETE /session/{kid}`；404 视为成功；409/503 阻断且不动本地；成功后调用 W2；核 id 缺失（archived）→ 跳核删本地 + 残差。
2. W2 Cherry `SessionService.deleteSession`：物理删 `sessions`/`session_messages`，`channels`/`task_run_logs` 置空；目录墓碑 `deleted=1` + name 擦除 + 保留 `agent_session_id`；`broadcastSessionsListChanged`；relay 注销；按 `sessions.parent_session_id` 递归子链。
3. W3 `MessageMenubar` / `MessageGroupMenuBar`：Eureka 会话隐藏/禁用单条/组删除按钮。
4. W4 调用 `purgeBackupsForSession(sessionId, agentSessionId)`（B 提供；W 用 import + 桩测试）。
5. 主进程单测（vitest；经 python subprocess 调 node.exe）：kernel-first 分支、物理删/墓碑/子链/广播/relay、按钮隐藏。
**消费者**：Cherry 渲染层（点击删除）；店 主线程整合。
**验收**：checklist §三；核失败不动本地；幂等。
**失败回退**：`CP-H1-W`。
**拓扑依赖**：W1 依赖 K `DELETE /session/{id}` 语义（契约冻结）；W4 依赖 B 接口（桩先行）。
**成本窗口**：W1→W2→W3 串行；单测 ≤120s/案。

---

## 四、B 叶契约（备份 + Files API）

**角色/边界**：叶；写 `BackupManager.ts` / 新增 `AgentSessionBackupPurgeService.ts` / `EurekaFilesService.ts` / 相关测试；不写其他 cherry src。
**交付物**：
1. B1 `AgentSessionBackupPurgeService.ts`：导出 `purgeBackupsForSession(sessionId, agentSessionId) -> {deleted, failed}`；本地 backupDir zip（`Data/agents.db`）用 `adm-zip` 解到临时→`@libsql/client` 只读查 `sessions` 命中→删整份；WebDAV/S3 列→下载→查→`deleteFile`；失败 residual；非 zip/非备份不删；临时清理；deadline ≤120s。
2. B2 `EurekaFilesService.ts`：`deleteFile(fileId)` / 批量 best-effort；失败返回 residual。
3. 单测（vitest，经 node.exe）：命中删除、未命中保留、失败 residual、临时清理、deadline、不删非 zip。
**消费者**：W（`purgeBackupsForSession`）；K（Files API 附件删除）。
**验收**：checklist §四。
**失败回退**：`CP-H1-B`。
**拓扑依赖**：无（接口先冻结）。
**成本窗口**：B1 与 B2 可并行；单测 ≤120s/案。

---

## 五、整合与测试（H2）

| 测试 | 命令（经 python subprocess 调 node.exe / pytest） | 判据 |
|---|---|---|
| K 核单测（含 D1/D4/D5/D12） | `python -m pytest "event/test_event.py" "event/test_gateway.py" "event/test_terminal_txn.py" "cold/test_cold.py" "session/test_purge.py" "session/test_router_purge.py" -k "purge or barrel or already_absent" -q`（workdir=`modules/模块i_EurekaProkaryon`） | **25 passed** |
| K 回归 | `event`+`cold` 全量 | **122 passed / 1 failed（仅 R8 既有陈旧断言）**；`session/test_execution.py + test_rewind.py + test_router_rewind.py` **29 passed** |
| W 桥单测 | `python -m pytest test_u0_session_delete_bridge_w1.py -q`（workdir=`modules/模块0_核适配层`） | **4 passed** |
| W+B 主进程单测（含 D2/D3/D4b/D9/D6/D7/D8） | `python run_pnpm.py exec vitest run --project main src/main/apiServer/routes/agents/__tests__/sessions.test.ts src/main/services/agents/services/__tests__/SessionService.test.ts src/main/services/__tests__/AgentSessionBackupPurgeService.test.ts src/main/services/__tests__/EurekaFilesService.deleteBestEffort.test.ts` | **4 files / 96 tests passed** |
| W3 渲染 + useSessions | `python run_pnpm.py exec vitest run --project renderer src/renderer/src/hooks/agents/__tests__/sessionDeleteBackup.test.ts src/renderer/src/pages/home/Messages/__tests__/messageMenubar.f28.test.ts src/renderer/src/hooks/agents/__tests__/useSessions.paging.test.tsx src/renderer/src/hooks/agents/__tests__/useSessions.r17d5.test.tsx` | **4 files / 29 tests passed** |

> 以上命令与结果由中层 H2 于 2026-12-14 实跑（本轮为复核 FAIL 后 D1–D12 修复的二次独立复跑）；`typecheck`/`lint` 全仓未跑（时间墙，如实登记，不由单测冒充）。

### 5.1 最终收口轮（ND1–ND5 + 真实核 HTTP 冒烟，2026-12-14）

| 项 | 命令 | 结果 |
|---|---|---|
| K（ND3/ND4） | `python -m pytest "session/test_router_purge.py" "session/test_purge.py" "cold/test_cold.py" "cold/test_rotation.py" -k "purge or cold or rotate" -q` | **39 passed** |
| K 聚焦 | `pytest event/test_event.py event/test_gateway.py event/test_terminal_txn.py cold/test_cold.py session/test_purge.py session/test_router_purge.py -k "purge or barrel or already_absent"` | **27 passed** |
| 桥（ND1/ND5） | `pytest test_u0_session_delete_bridge_w1.py test_u0_compaction_inflight_ack.py test_f28_route_coverage.py test_u0_session_capability_bridge.py -q` | **35 passed, 4 skipped, 67 subtests** |
| 主进程（含 ND1/ND5） | `vitest --project main <sessions/SessionService/Backup/Files>` | **4 files / 98 passed** |
| 渲染 | `vitest --project renderer <sessionDeleteBackup/messageMenubar.f28/useSessions.paging/useSessions.r17d5>` | **4 files / 29 passed** |
| **真实核 HTTP 冒烟** | 临时目录/DB/端口起真 gateway+exec+cold（`shards=1`, `turn_steps=3`）；见 §5.2 | **31/31 PASS** |

### 5.2 真实核 HTTP 端到端冒烟证据（核心）

- 环境：`tempfile.mkdtemp` 临时目录；`truth.db`（EventStore 初始化）+ `cold.db`（ColdPlaneService 派生）+ `EUREKA_TERMINAL_TXN_DB` 临时；`make_server`/`e2e_harness` 临时端口（非 23336）；`EUREKA_COLD_CONSUMER=0` 手工起冷面并 `router.set_cold_plane`；`shards=1`、`turn_steps=3`；无 GUI。
- 动作：POST `/session` 建 A/B + 子 C（`parentID=A`）；合法 `message_id` prompt A/B/C 驱动到 `session.terminal`；等冷面消费（A=7,B=7）。
- DELETE `/session/A` → **200**，`purged=[C, A]`，`removed_events=14`，`cold_residual=[]`。
- GET A→**404**，GET B→**200**。
- truth DB 直查：A/C 在 `event/outbox/event_run_terminal/event_sequence/aep_lease` = **0**；`rm_session/rm_message/rm_part/rm_terminal/rm_terminal_quarantine/rm_watermark` A/C = **0**（先 catch_up 建读模型）；B `event` 7→7 不变。
- cold.db：A/C `cold_event` = **0**，B = 7。
- terminal_txn 临时库：A/C = **0**。
- 重启同一 truth DB（同路径新临时端口/新 exec+cold）→ A **404**、B **200**（持久删除）。
- 清理：冷面 stop → pool.shutdown → stop_exec → gateway.stop → 删除临时目录；本冒烟产生的 `shard-1` 已清（残留的 `shard-10` 非本冒烟，未跨任务杀）。
- **观察（R11）**：仅 `session.created`、未跑的会话因 create 期 active 租约被判 busy（DELETE 409 `EUREKA_PURGE_BUSY`）；冒烟改为「驱动到 terminal（lease 释放）」验证；fresh-idle 可删性留人类/后续裁决。

---

## 六、收口（H3）

- 中层汇总：改动文件清单、测试证据、三叶 `task_id`、残差 R1–R6、待主线程/人类裁决闸门包（如有）。
- 主线程 G2：更新 `current-note.md` 七字段；`C0–C7 + G2 = 全局闭合`（本波 program-level，不宣称产品全绿）。
