# session-hard-delete · 会话物理硬删（核 truth 面 + 冷面 + 桥 + Cherry + 备份/附件）· 定形面（spec.md）

> **状态**：**最终收口完成（D1–D12 + ND1–ND5）｜真实核 HTTP 端到端冒烟 31/31 PASS｜2026-12-14**。本文件**不宣称产品全绿**；通道 B（真实点击端到端）与远端备份真实连通未执行，归人类活测座签阶段；闭合须主线程 G2 + 测试证据 + 人类签收。
> **锚位**：任务四锚之「定形面」（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **进度五态**：`未开始 / 进行中 / 已完成 / 阻塞 / 当前不可判定`；**交接三值**：已完成→已闭合；未开始/进行中→未闭合；阻塞→未闭合（显式挂起）；当前不可判定→当前不可判定。
> **元纪律**：每节点显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）；向下委派 prompt 逐字携带召回块；未含召回块的委派无效。
> **上级依据**：人类 2026-12-14 裁决（本文件 §三）；`AGENTS.md §4.11`（奠基性构筑）/`§4.13`（双通道）/`§4.16`（资源与时间墙）；`rules-6`（先文档后代码）；`rules-7-a/b`（委派）。

---

## 〇、问题分析（Why）

当前「删除会话」在 Eureka 态下只是**表现层隐藏 / 本地登记簿软删**，核 truth 面（`event`/`outbox`/`rm_*`）、冷面（`cold_event`）、终止事务控制记录（`terminal_txn*`）、备份归档（本地/WebDAV/S3 zip）与附件文件仍然存留。用户的诉求是**真正的删除**——点删除即物理抹除，不可逆。

既有约束导致三处结构性缺口：

1. **truth 面只有受控回滚**（`event/rewind.py`，撤回某条 user 消息及其后），没有「整会话物理删除」的受控入口；且 `event.store` 的 append-only 纪律是「唯一删除入口 = rewind」。硬删需要**第二个受控落点**而不破坏静态守卫语义。
2. **冷面 append-only + 迟到 ingest**：直接删热面后，冷面消费者可能把迟到 outbox 重新 ingest，导致「删了又复活」。需要墓碑防复活。
3. **备份归档是整份 zip**：一个 zip 内含整库 `agents.db`，包含该会话即须整份删除；必然波及其他会话的备份（人类已裁决接受）。附件在 Files API 侧独立存在，需要按 `message.user.attachments[].file_id` 尽力删除。

---

## 一、目的与范围

**目的**：把「删除会话」升级为**核-first 物理硬删**——核侧单事务删热真相 + 派生读模型 + 冷面 + 终止事务记录 + 附件；桥与 Cherry 按核成功与否决定是否删本地；备份归档按命中整份删除。子会话级联删除。

**范围（可写面，按叶隔离）**：

| 叶 | 写面 | 职责 |
|---|---|---|
| **K**（核） | `modules/模块i_EurekaProkaryon/**` | event/purge、cold/purge、terminal_txn.purge_session、gateway PURGE 端点、port、session 层 `purge_session`（级联 + 预检）、router 转发、http_api `DELETE /session/{id}`、核单测 |
| **W**（桥 + Cherry 接线） | `modules/模块0_核适配层/u0_http_bridge.py`；`cherry-studio-v1.9/src/**`（**除** `BackupManager.ts` / 新增备份服务 / `EurekaFilesService.ts`） | 桥 kernel-first 删除路由；Cherry `SessionService.deleteSession` 物理删 + 目录墓碑 + 广播 + relay 注销 + 子链；消息按钮隐藏；主进程单测 |
| **B**（备份 + 附件） | `cherry-studio-v1.9/src/main/services/BackupManager.ts`、新增备份清理服务、`EurekaFilesService.ts`、相关测试 | `purgeBackupsForSession`、Files API 附件 best-effort 删除、备份单测 |

**禁止**：改 `public/**`；改 `.eureka/rules/**`；启动 GUI / 弹窗；用 `bash` 绕过工具层拒绝面；前缀/模糊匹配删除（一律精确 id）。

---

## 二、人类裁决（必须遵守，2026-12-14）

1. 点击删除 = **物理硬删、彻底不可逆**。
2. 父会话有子代理/子会话 → **级联删除全部子会话**。
3. **连整份备份归档一起删**：凡包含该会话的备份 zip（本地/WebDAV/S3）删除整份；**接受波及其他会话备份**。
4. U1 治理日志（append-only）**保留、不物理删**；冷归档 `archive/*.db.gz` 本波**不重写**（登记残差）；SSD/OS/文件系统残留**如实告知**。

---

## 三、设计合同（逐项遵守；偏离须在文档说明）

### A. 核热真相面单事务（同库）

`BEGIN IMMEDIATE` 事务内按序精确删除（`aggregate_id == session_id`）：

1. 删除前记录 `removed_events`（`SELECT COUNT(*) FROM event WHERE aggregate_id=?`）；
2. `DELETE FROM outbox WHERE aggregate_id=?`；
3. `DELETE FROM event_run_terminal WHERE aggregate_id=?`；
4. `DELETE FROM event WHERE aggregate_id=?`（**唯一 SQL 在 `event/purge.py`**）；
5. `DELETE FROM event_sequence WHERE aggregate_id=?`；
6. `DELETE FROM aep_lease WHERE session_id=?`；
7. `DELETE FROM rm_part WHERE session_id=?`；`rm_message`；`rm_terminal`；`rm_terminal_quarantine`（表存在才删）；
8. `DELETE FROM rm_session WHERE session_id=?`；`DELETE FROM rm_watermark WHERE aggregate_id=?`。

失败整体 rollback（无半删）；事务后按全表重算 `_event_count/_terminal_count`；连接 `PRAGMA secure_delete=ON`；提交后 `PRAGMA wal_checkpoint(TRUNCATE)`。

**受控第二落点**：新增 `event/purge.py` 作为**第二个**允许 `DELETE FROM event` 的文件；`EventStore.purge_session` **不写 SQL**（只开事务/调 purge/重算缓存/checkpoint）。更新 `event/test_event.py::test_rewind_is_sole_delete_path` 白名单为 `{event/rewind.py, event/purge.py}`，其余静态守卫（禁泛型 remove/delete/purge/erase API）保持绿。

### B. 冷面

新增 `cold/purge.py`；`ColdStore.purge_aggregate(aggregate_id)` 按 aggregate_id 删 `cold_event`；`cold_cursor` 不动；用 `cold_purged` 墓碑表（`aggregate_id` 主键 + `purged_at_ms`）标记；`ColdStore.ingest` 在聚合命中墓碑时返回 `skipped_purged`（不复活、不抛、游标可前进）。`cold/store.py` **源码不出现 `DELETE FROM cold_event`**（SQL 只在 `cold/purge.py`）；更新 `cold/test_cold.py` 守卫（append-only 守卫只扫 `store.py`；新增 purge 白名单断言）。

### C. terminal_txn

`TerminalTxnControlStore.purge_session(session_id)` 删 `terminal_txn` 与 `terminal_txn_target`（按 session_id）。若存在 `accepted/terminal_pending` 的 in-flight 事务 → **默认 409 保守拒绝**（不擅杀进行中事务）。

### D. 核 HTTP / 执行面

- 新增 `DELETE /session/{id}`（`http_api` 在 `_RE_SESSION_GET` 分支内按 `method == "DELETE"` 分发 `app.service.purge_session`）。
- **幂等**：不存在 → `200 {already_absent:true}`（桥侧视为成功）。
- `busy` / `terminal_txn` in-flight → `409`（复用错误码闭集，**不新增公开 schema 错误码**）。
- **子会户口径（裁决回灌，2026-12-14）**：人类裁决 #2（级联删除全部子会话）**优先于**「有子即 409」；即**有子会话 → 级联删除**，仅当「子会话 busy / terminal_txn in-flight / 预检失败 / 跨 shard 分段无法安全推进」时才 `409`。原 §三-D「有子会话（未预检）→409」据此收敛为「有子且预检失败→409」，不误伤正常级联。
- `service.purge_session(session_id)`：shard/执行面执行；`gateway` 写通道新增 `/internal/event/purge`；`EventWritePort` / `LocalEventStorePort` / `HttpEventWritePort`、`session/event_port.py` 的 `EventPort` / `GatewayEventPort`、`FakeEventPort` 增加 `purge`。
- `router.purge_session` 转发属主 shard（同 `rewind` 模式）；成功后复用 `_invalidate_readmodel_after_rewind()` 失效读模型前进信号。

### E. 子会话级联

kernel 递归收集子孙：以 `session.created.data.parentID`（真相事件）+ `SessionMeta.parent_id`（router 元数据）双源；预检全部目标（busy / 仍有未删子 → 409）；按**子→父**顺序 purge；跨 shard 无法单事务 → 分段执行并登记残差。Cherry 本地按 `sessions.parent_session_id` 递归删除。

### F. Files API 附件

purge 前从该会话 `message.user` 事件 `data.attachments[].file_id` 收集附件 id；best-effort `DELETE /api/files/:id`；失败登记 residual，**不阻断真相 purge**。

### G. Cherry（kernel-first）

handler 先解析核 id（`sessions.agent_session_id` / `getKernelSessionMapping`），调桥 `DELETE /api/session/{kid}`；**ND5 口径**：仅桥 `200` 且 body `already_absent:true` 视为 absent（继续本地删）；桥 `404` 视为路由/上游异常 → **阻断、不动本地**，除非其 body 明确 `already_absent:true`；`409/503` 阻断且**不动本地**（ND1：解析并记录 `partial/purged/failed_session_id/removed_events` 残差，不误报成功）；核成功后本地 `SessionService.deleteSessionWithDetails`：

- 物理删 `sessions` / `session_messages`；`channels` / `task_run_logs` 的会话引用置空；
- 目录墓碑 `deleted=1` + **name 擦除**（置空或「已删除」），保留 `agent_session_id` 供幂等；
- 补 `broadcastSessionsListChanged`；relay 注销；子链清理。
- 核 id 缺失（archived）→ 跳核、删本地、登记残差。

### H. 备份归档清理

新增服务（`AgentSessionBackupPurgeService.ts`，导出 `purgeBackupsForSession`）：

- 本地 `backupDir` 的 zip（内含 `Data/agents.db`）用 `adm-zip` 读出 `agents.db` 到临时目录，用 `@libsql/client` 只读查询 `sessions` 是否含该 `session id` / `agent_session_id`；命中 → 删整份 zip。
- WebDAV / S3：列远端 → 下载到临时 → 同样检查 → 命中 → `deleteFile` / 删除。
- 失败登记 residual；不得删非 zip / 非备份文件；临时文件必须清理；内建 deadline（单批 ≤120s，超时停手并上报）。
- **冻结接口（W↔B）**：`purgeBackupsForSession(sessionId, agentSessionId) -> {deleted: number, failed: Array<{backend:'local'|'webdav'|'s3', path: string, error: string}>}`。

### I. 消息级删除

Eureka 会话隐藏/禁用单条/组删除按钮（`MessageMenubar` / `MessageGroupMenuBar`）；**不实现**核消息级 purge。

### J. 通用纪律

所有删除精确匹配 id，禁止前缀/模糊；不修改 `public/`；不改 `.eureka/rules/**`；不启动 GUI、不弹窗；需要 node 时经 python subprocess 调 `node.exe`（本机安全层）。

---

## 三·补、复核修复 D1–D12 口径（2026-12-14 复核 FAIL 后）

> 独立复核判 FAIL：热真相面正确、测试绿，但冷面/附件/远端备份/跨 shard/部分失败等未接线。以下为修复口径（均已落代码+测试）。

| # | 口径 |
|---|---|
| **D1 冷面接线** | `ColdPlaneService.purge_session(aggregate_id)` + `_purge_lock`（RLock，与 `_rotate_now` 互斥）；`_cold is None` → `{removed_events:0, skipped:'cold_plane_not_started'}`；`server.py` 启动后 `router.set_cold_plane(cold_plane)`、停止置 None；`router.purge_session` 热删成功后对 `purged` 全量 best-effort cold purge，失败只 residual（`cold_not_started`/异常），不改热删结论。 |
| **D2 附件接线** | `tryKernelDeleteSession` 解析核 200 body `attachments`/`purged`（204/空体→空数组；解析失败不阻断）；核成功+本地删除后 `new EurekaFilesService().deleteFilesBestEffort(attachments)`，失败只 log residual，不记录附件内容；archived → residual `attachments_unknown_no_kernel_id`。 |
| **D3 远端/自选备份** | renderer 从 settings 构造 `backup`（WebDAV host/user/pass/path、s3、localBackupDir；`resolvePath` 解析自选目录）经 DELETE body 透传；handler 构造 deps（默认 temp backupDir + 自选、WebDAV host 非空、S3 endpoint+bucket 非空）；无配置 → 默认目录 + residual `remote_backup_config_absent`；凭据不落日志。 |
| **D4 级联/跨 shard** | router 按 `_meta.parent_id` BFS 收集根+全部已知子孙；terminal_txn 预检覆盖根+全部已知子孙（任一 open→409，不删任何）；跨 shard 先删其他 shard 的「最上层子孙」（其 shard 内级联），全成才删根；任一失败→`partial`+已删集合，不删根（可重试）。成功后对 `purged` 全量 txn+cold+meta 清理。 |
| **D4b 备份级联 id** | `SessionService.deleteSessionWithDetails` → `{deleted, localIds, kernelIds}`（原 `deleteSession` 保留 boolean 包装）；handler 把 `localIds`+`kernelIds` 传 `purgeBackupsForSession` 的 deps `sessionIds`/`agentSessionIds`；服务多值 `id IN(...) OR agent_session_id IN(...)`。 |
| **D5 中途失败** | `execution.purge_session` 某目标失败 → 非 2xx + `{partial:true, purged:[已删], failed_session_id, removed_events}`，不静默丢已删集合；可重试。 |
| **D6 zip 条目上限** | 解压前检查 `entry.header.size`（默认 1GiB，可配）；超限 residual `entry_too_large`、不 `getData()`（main/-wal/-shm 均校验）。 |
| **D7 只读** | 备份 DB 打开后 `PRAGMA query_only=ON`（实测 libsql 0.14 不支持 `?mode=ro`）；不可用时回调 residual `readonly_fallback`。 |
| **D8 旧库缺列** | zip 内 `sessions` 缺 `agent_session_id` 列 → 降级仅 `id IN(...)`，不抛断。 |
| **D9 并发删除幂等** | 本地行被并发删除 → 204 幂等成功；仅「本地不存在且无核 id」才 404。 |
| **D12 secure_delete 复位** | `EventStore.purge_session` 持锁期间 `PRAGMA secure_delete=ON`，`finally` 复位 `OFF`（成功/异常都复位）。 |
| **ND1 partial 透传** | `u0_kernel_adapter._request_json` 非 2xx add-only 挂 `err.response_json`；桥 `session.delete` 409/503 把 `partial/purged/failed_session_id/removed_events` 并入 `error.details` + 顶层 `partial`（不丢、状态码不塌）；Cherry 解析并 log residual、不误报成功。 |
| **ND3 冷面 stop/reopen 锁** | `ColdPlaneService.stop()` 的 `_close_resources()` 与 `_reopen_cold()` 纳入 `_purge_lock`（与 purge/rotate 互斥）；`stop-degraded`（join 超时线程仍活）仍不取锁关连接（避免损坏活连接）。 |
| **ND4 跨 shard 附件并集** | router `_delete` 合并各 shard `attachments`；成功 `merged["attachments"]` = 去重并集（空则 `[]`）；Cherry 已消费。 |
| **ND5 404 语义** | 桥在 `not_found_ok` 且核 404 时归一为显式 `200 {already_absent:true,attachments:[],purged:[]}`；Cherry 仅 `already_absent:true` 视为 absent，裸 404 阻断不动本地。 |

---

## 四、残差（如实登记，不得静默省略）

| # | 残差 | 性质 | 处置 |
|---|---|---|---|
| R1 | U1 治理日志（`modules/模块1_治理事件日志/data/events.jsonl`，append-only） | 人类裁决保留 | 不物理删；本波不改 |
| R2 | 冷归档 `archive/*.db.gz` | 人类裁决本波不重写 | 登记残差；历史归档可能仍含已删会话 |
| R3 | SSD / OS / 文件系统残留（WAL、secure_delete 后页、备份介质回收站） | 物理介质层 | 如实告知；`secure_delete=ON` + `wal_checkpoint(TRUNCATE)` 已尽力 |
| R4 | 备份整份删除波及其他会话 | 人类裁决接受 | 文档显式告知 |
| R5 | 跨 shard 级联无法单事务 | 架构限制 | 分段执行 + 残差登记 |
| R6 | 归档会话（核 id 缺失） | 数据缺口 | 跳核删本地 + 残差登记 |
| R7 | 备份 WebDAV/S3 与用户自选 `localBackupDir` 的**配置来源**未在主进程接线（配置由渲染层持有，主进程无持久化来源） | 集成缺口 | **已接线（D3）**：renderer 从 settings 构造 `backup` 经 DELETE body 透传 → handler 构造 deps（本地默认+自选、WebDAV host 非空、S3 endpoint+bucket 非空）；无配置 → 仅默认目录 + residual `remote_backup_config_absent`。凭据不落日志。**远端真实连通未活测**（R7 仍留真实连通项） |
| R8 | 既有测试 `event/test_rewind.py::test_rewind_is_single_transaction` 陈旧断言（`rm_terminal==1` vs 复合键按 run 实为 2） | **与 purge 无关的既有基线失败** | 该用例从不调用 purge；判定为既有陈旧断言，本波不擅自改测试；作为独立修复项登记，不计入本波红/绿 |
| R9 | **fork 非子会话**：fork 子会话在账本 `session.created.parentID=None`（个性化分支，fork 锚在 `metadata.fork_parent_session_id`），**不属 parentID 子链** | 语义边界 | 本波级联**不删** fork 子会话；如需删须显式单独删除（不误扩删） |
| R10 | **跨 shard 未知子**：router 仅按 `_meta.parent_id` 的**已知子孙**分组；已逐出内存 / 更深跨 shard 嵌套的子孙可能不可见 | 架构限制 | 归 R5 细分：分段 + 残差，不静默；深度/逐出子不纳入本波自动级联 |
| R11 | **新建未跑会话持有 create 期租约** → `purge_session` 判 busy 409（真实冒烟观测：仅 `session.created` 的会话 DELETE=409 `EUREKA_PURGE_BUSY`） | 既有 lease/busy 语义（非本波引入） | 本波不扩范围；冒烟改用「驱动到 terminal（lease 释放）」验证硬删；fresh-idle 是否应可删须人类/后续裁决（可考虑 create 后释放租约或 purge 前识别 idle-only） |

---

## 五、回滚

- 代码层：本波为**新增能力**（不改既有 append/rewind 语义）；回滚 = 移除新增盲接（`DELETE /session/{id}` 路由、桥路由、Cherry handler 回退到软删），既有 truth 面不受影响。
- 数据层：物理硬删**不可逆**（人类裁决）；无数据回滚。测试一律用临时 DB / 临时目录，绝不在真实库上跑删除。

---

## 六、测试计划（双通道）

**通道 A（过饱和机械化测试）**：

- K 核单测：`event/test_event.py` 扩展（purge 事务删除全部表、removed_events 正确、失败回滚、重复 purge 幂等、静态守卫双跑）；`cold/test_cold.py` 扩展（purge 删 cold_event、墓碑防迟到 ingest 复活、cursor 不动、静态守卫）；terminal_txn purge；gateway `/internal/event/purge` 端点；http_api `DELETE /session/{id}`（幂等/409 busy/409 children）。
- W 主进程单测：桥 `_handle_session_delete` kernel-first（核 404→成功；核 409/503→阻断不动本地）；Cherry `SessionService.deleteSession`（物理删 + 墓碑 + name 擦除 + 保 agent_session_id + 子链 + 广播/relay 桩）。
- B 单测（经 python subprocess 调 node.exe 跑 vitest）：`purgeBackupsForSession`（命中删除、未命中保留、失败 residual、临时文件清理、deadline、不删非 zip）。

**通道 B（MDLT）**：本波以通道 A 聚焦测试为主；端到端活测（真实核 + Cherry 点击删除）归人类活测座签阶段，登记为未执行。

**红先证**：每条新增/修改判据先证明能红（反事实断言 `AssertionError`）再转绿；两跑同时成立才算判据非恒真。

---

## 七、G2 主线程 closeout 判据

- 主线程在任务 closeout 时更新 `current-note.md` 七字段（做到哪了 / 为什么 / 未闭合项 / 接续入口 / 四锚读取 / 交接状态 / 残差），记录 K/W/B 三叶 `task_id`、测试命令与结果、残差 R1–R6。
- `C0–C7 + G2 = 全局闭合`；本波**只做 program-level 收口**，不宣称产品全绿（真实活测未执行）。
- 未过 G2 不得宣称全局闭合；子代理只读 `current-note`。
