# session-hard-delete · 证据面（checklist.md）

> **锚位**：任务四锚之「证据面」（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件 / 交接=note.md）。
> **五态/三值**：已完成→已闭合；未开始/进行中→未闭合；阻塞→未闭合（显式挂起）；当前不可判定→当前不可判定。
> **元纪律**：每节点显式召回 `G0-zero-mask-meta-discipline-ritual`。

---

## 一、闭合信号（预定义，逐项可判定）

| # | 闭合信号 | 证据载体 | 判据 |
|---|---|---|---|
| C0 | 四锚 + 2 变更档落盘 | `.trae/specs/session-hard-delete/{spec,topology,tasks,checklist}.md` + `.trae/documents/20261214_*.md` | 文件存在 + 内容含问题分析/方案/范围/人类裁决/表级顺序/残差/回滚/测试/G2 |
| C1 | 核 truth 面单事务硬删 | `event/purge.py` + `EventStore.purge_session` + test | 删全表；removed_events；rollback；幂等；失败无半删 |
| C2 | 冷面删除 + 防复活 | `cold/purge.py` + `ColdStore.purge_aggregate` + 墓碑 + test | 删 cold_event；迟到 ingest 不复活；cursor 不动 |
| C3 | terminal_txn purge | `TerminalTxnControlStore.purge_session` + test | 删 txn/target；in-flight 409 |
| C4 | gateway/port 接线 | `PURGE_PATH` + 四实现 purge + test | `/internal/event/purge`；实现齐 |
| C5 | HTTP 幂等 + 拒绝 | `http_api DELETE /session/{id}` + test | already_absent/200；busy/children/in-flight 409 |
| C6 | 子会话级联 | execution `purge_session` 级联 + test | 子→父；预检全 busy/children；跨 shard 残差 |
| C7 | Cherry kernel-first | bridge handler + `SessionService.deleteSession` + test | 核 404 成功；409/503 不动本地；物理删+墓碑+name 擦除+保 agent_session_id+子链+广播/relay |
| C8 | 消息按钮隐藏 | MessageMenubar/MessageGroupMenuBar | Eureka 会话无单条/组删除按钮 |
| C9 | 备份清理 | `purgeBackupsForSession` + test | 命中删整份；未命中保留；失败 residual；不删非 zip；临时清理；deadline |
| C10 | Files 附件 best-effort | `EurekaFilesService` + test | 失败 residual 不阻断真相 purge |
| C11 | 静态守卫双跑 | `event/test_event.py` / `cold/test_cold.py` | 白名单含新文件；泛型 API 守卫绿；反事实红 + 正向绿 |
| C12 | G2 closeout | `current-note.md` 七字段 | 主线程更新；三叶 task_id + 测试 + 残差 |

---

## 二、K 叶硬闸门

- [ ] `event/` 静态扫描：`DELETE FROM event` 只出现在 `{rewind.py, purge.py}`（反事实：任一其它文件出现即红）。
- [ ] `EventStore` 无泛型 `remove/delete/purge/erase` 公开 API（守卫保持绿）。
- [ ] purge 事务失败（注入异常）→ 全部表行数不变（无半删）。
- [ ] 重复 purge 同一 session → 第二次 `removed_events=0`，不报错（幂等）。
- [ ] 其它 session 的 event/cold/rm 行不受影响（只删目标）。
- [ ] `cold/store.py` 源码无 `DELETE FROM cold_event`。
- [ ] 墓碑命中后 `ingest` 返回 `skipped_purged`，cold_event 行数不回升。
- [ ] gateway `/internal/event/purge` 200/409 映射；无 token 401。
- [ ] `DELETE /session/{id}`：不存在→already_absent/200；busy→409；有子→409；terminal_txn in-flight→409。
- [ ] 级联：父删→子孙全删；子→父顺序（证据：中断/日志顺序）。
- [ ] readmodel 失效：purge 后 router `_invalidate_readmodel_after_rewind` 被调用（或等效），下一读不重建被删会话。
- [ ] projector catch-up 不重建已删会话（事件已删，投影无源）。

## 三、W 叶硬闸门

- [ ] 核返回 404（不存在）→ 桥视为成功（继续本地删）。
- [ ] 核返回 409/503 → 桥阻断，**本地 sessions/session_messages 不变**（证据：前后行数/哈希）。
- [ ] 核成功后本地物理删 sessions/session_messages；channels/task_run_logs 置空。
- [ ] 目录墓碑 `deleted=1` + name 擦除 + 保留 `agent_session_id`（幂等可复删）。
- [ ] 子链：按 `sessions.parent_session_id` 递归删除。
- [ ] `broadcastSessionsListChanged` 被调用；relay 注销。
- [ ] Eureka 会话 MessageMenubar/MessageGroupMenuBar 无单条/组删除按钮。

## 四、B 叶硬闸门

- [ ] `purgeBackupsForSession` 命中（zip 内 agents.db 含 session id 或 agent_session_id）→ 删整份 zip。
- [ ] 未命中 → 保留。
- [ ] 失败 → residual 记录（backend/path/error），不抛断主流程。
- [ ] 非 zip / 非备份文件不删。
- [ ] 临时解压目录 finally 清理。
- [ ] deadline：单批 >120s 停手并上报。
- [ ] WebDAV/S3 命中 → `deleteFile`；失败 residual。

---

## 五、双通道

- **通道 A**：上述 K/W/B 单测（过饱和，红先证）；本波执行。
- **通道 B（MDLT）**：端到端真实点击删除归人类活测座签阶段；本波**未执行**，登记为未闭合（如实）。

---

## 六、红先证（两跑制）

每条新增/修改判据必做两跑：
- **RED**：反事实断言（如「不放墓碑 → 迟到 ingest 复活」）→ 期望 `AssertionError`。
- **GREEN**：正向断言（有墓碑 → `skipped_purged`）→ 期望通过。
两跑同时成立才算判据非恒真；记录复算命令。

---

## 七、盲审（独立核对）

- 自建产物（purge 逻辑/静态守卫/墓碑/备份命中）须由**独立主体**核对：叶间交叉或 GN-004。
- 自审不算独立验证；无独立核对 → 收口前先外置核对。

---

## 八、停手条件

- 任一实例/脚本 RSS >1GB 或系统 `avail <6144MB` → 停手。
- 单案 >120s / 整轮 >300s / stall 30s → 停手上报。
- 触及 `public/**` / `.eureka/rules/**` → 禁止，立即停手。
- 误删非目标（非精确 id 命中）→ 立即停手上报。

---

## 九、验收清单（最终）

只删目标（含子）会话；其他会话/投影可读；projector catch-up 不重建；重复删除幂等；busy/子会话/terminal_txn 拒绝；冷面不复活；静态守卫双跑；Cherry 核失败不动本地；备份命中删除、未命中保留；Files 失败残差；临时文件清理；测试不宽松凑数、须红先证。

---

## 十、测试执行记录（由中层 H2 实填，不虚填）

> 本轮 = 复核 FAIL 后 D1–D12 修复的二次独立复跑（2026-12-14）。

| 测试 | 命令 | 结果 | 证据 |
|---|---|---|---|
| K（含 D1/D4/D5/D12） | `python -m pytest "event/test_event.py" "event/test_gateway.py" "event/test_terminal_txn.py" "cold/test_cold.py" "session/test_purge.py" "session/test_router_purge.py" -k "purge or barrel or already_absent" -q`（workdir=模块i） | **25 passed** | K 叶 `ses_d8be981b5ffeenImG8asQOmFsG` |
| K 回归 | `event`+`cold` 全量；`session/test_execution.py+test_rewind.py+test_router_rewind.py` | **122 passed/1 failed（R8）**；**29 passed** | K 叶 |
| W 桥 W1 | `python -m pytest test_u0_session_delete_bridge_w1.py -q` | **4 passed** | W 叶 `ses_d8be9483cffe1EoDCoX8kgyxnk` |
| W+B 主进程（含 D2/D3/D4b/D6/D7/D8/D9） | `python run_pnpm.py exec vitest run --project main <sessions/SessionService/Backup/Files>` | **4 files / 96 tests passed** | W/B task_id |
| W3+useSessions 渲染 | `python run_pnpm.py exec vitest run --project renderer <sessionDeleteBackup/messageMenubar.f28/useSessions.paging/useSessions.r17d5>` | **4 files / 29 tests passed** | W 叶 |
| 既有基线（非本波） | `python -m pytest "event/test_rewind.py::test_rewind_is_single_transaction" -q` | **1 failed（既有陈旧断言）** | 残差 R8，不计本波红/绿 |

> 中层独立复跑，不单凭叶自报。全仓 `typecheck`/`lint` 未跑（时间墙），如实登记。

### 十·补、最终收口轮（ND1–ND5 + 真实核 HTTP 冒烟，2026-12-14）

| 测试 | 命令 | 结果 |
|---|---|---|
| K（ND3/ND4） | `pytest "session/test_router_purge.py" "session/test_purge.py" "cold/test_cold.py" "cold/test_rotation.py" -k "purge or cold or rotate" -q` | **39 passed** |
| K 聚焦 | `pytest event/test_event.py event/test_gateway.py event/test_terminal_txn.py cold/test_cold.py session/test_purge.py session/test_router_purge.py -k "purge or barrel or already_absent"` | **27 passed** |
| 桥（ND1/ND5） | `pytest test_u0_session_delete_bridge_w1.py test_u0_compaction_inflight_ack.py test_f28_route_coverage.py test_u0_session_capability_bridge.py -q` | **35 passed, 4 skipped, 67 subtests** |
| 主进程 | `vitest --project main <sessions/SessionService/Backup/Files>` | **98 passed** |
| 渲染 | `vitest --project renderer <sessionDeleteBackup/messageMenubar.f28/useSessions>` | **29 passed** |
| **真实核 HTTP 冒烟** | 临时目录/DB/端口 + `e2e_harness`（`shards=1`,`turn_steps=3`）+ 手工 cold | **31/31 PASS** |

**冒烟关键证据**：DELETE A→200 `purged=[C,A]` `removed_events=14`；GET A→404 / B→200；truth `event/outbox/event_run_terminal/event_sequence/aep_lease` A/C=0、B 7→7 不变；`rm_*` A/C=0；cold A/C=0、B=7；terminal_txn A/C=0；重启同 DB→A 404/B 200；临时进程按 pool.shutdown 精确清理（本冒烟 shard-1 已清；残留 shard-10 非本冒烟未动）。
**观察 R11**：仅 `session.created` 未跑会话因 create 期 active 租约 → DELETE 409 `EUREKA_PURGE_BUSY`；冒烟改用 terminal 会话验证；fresh-idle 可删性待裁决。

## 十一、复核 D1–D12 闸门（本轮新增）

- [x] D1：`ColdPlaneService.purge_session` + `_purge_lock` 与 `_rotate_now` 互斥；`server.py` 挂/卸 `router.set_cold_plane`；router 热删后 cold purge 全量、失败仅 residual。
- [x] D2：核 200 body `attachments`/`purged` 解析；附件 `deleteFilesBestEffort` 被调；失败仍 204；archived residual。
- [x] D3：renderer settings→`backup`→DELETE body；handler deps（本地/WebDAV/S3）构造；无配置 residual；凭据不落日志。
- [x] D4：router BFS 已知子孙；txn 预检覆盖全部；跨 shard 子先于根、全成才删根、失败 partial。
- [x] D4b：`deleteSessionWithDetails` 返回 localIds/kernelIds；handler 传数组；服务多值命中。
- [x] D5：中途失败返回 partial/purged/failed_session_id；可重试。
- [x] D6：zip 条目 `header.size` 上限、超限不 `getData()`。
- [x] D7：备份 DB `query_only=ON` 只读（或等价），失败 `readonly_fallback`。
- [x] D8：旧库缺 `agent_session_id` 列 → 仅按 id 查。
- [x] D9：并发删除 → 204 幂等；仅本地无且无核 id → 404。
- [x] D12：`secure_delete` 持锁 ON、finally OFF。

## 十一·补、ND1–ND5 闸门（最终收口）

- [x] ND1：桥 `session.delete` 409/503 透传 `partial/purged/failed_session_id/removed_events`（error.details+顶层 partial）；Cherry 解析 log residual，不误报成功。
- [x] ND3：`ColdPlaneService.stop()`/`_reopen_cold()` 纳入 `_purge_lock`（`stop-degraded` 除外）。
- [x] ND4：router 跨 shard `attachments` 去重并集，成功 `merged["attachments"]` 必含。
- [x] ND5：桥 404 归一 `200 already_absent`；Cherry 仅 `already_absent:true` 视为 absent，裸 404 阻断不动本地。
- [x] 真实核 HTTP 冒烟 31/31 PASS（见十·补）。

---

## 十一、G2 判据

主线程在 `current-note.md` 七字段记录：做到哪了 / 为什么 / 未闭合项 / 接续入口 / 四锚已读（路径+时间）/ 交接状态 / 残差 R1–R6 + 三叶 task_id + 测试结果。`C0–C7 + G2 = 全局闭合`（program-level）。
