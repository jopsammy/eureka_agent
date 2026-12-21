# session-hard-delete · 结构面（topology.md）

> **锚位**：任务四锚之「结构面」（定形=spec.md / 结构=本文件 / 执行=tasks.md / 证据=checklist.md / 交接=note.md）。
> **元纪律**：每节点显式召回 `G0-zero-mask-meta-discipline-ritual`；向下委派逐字携带召回块。

---

## 一、工作图（Work Graph）

```
主线程（cluster root, G2 closeout）
└── 中层 group lead（本波次，子代理承载）
    ├── 冻结组级契约（purge 语义/幂等/残差口径/W↔B 接口）—— 先于派叶
    ├── K 叶（核 purge）        [modules/模块i_EurekaProkaryon/**]
    ├── W 叶（桥 + Cherry 接线） [u0_http_bridge.py + cherry src 除 B 面]
    ├── B 叶（备份 + Files API） [BackupManager.ts / 新服务 / EurekaFilesService.ts]
    └── 整合 + 聚焦测试 + 残差登记 + 回报闸门包
```

- 中层不自行宣称整体闭合；最终验收归主线程 / 人类。
- 三叶可并行（写面隔离），但 **W 的本地删除依赖 K 的 `DELETE /session/{id}` 语义**、**W 调用 B 的 `purgeBackupsForSession`**——通过冻结契约解耦（接口先冻结、桩可测），不阻塞并行。

---

## 二、点级矩阵（WP → 叶 → 产物 → 验收）

| WP | 叶 | 交付物 | 验收判据 |
|---|---|---|---|
| K1 event/purge | K | `event/purge.py` + `EventStore.purge_session` + test | 单事务删全表；removed_events 正确；rollback；幂等；静态守卫白名单双跑绿 |
| K2 cold/purge | K | `cold/purge.py` + `ColdStore.purge_aggregate` + 墓碑 + test | 删 cold_event；墓碑防复活；cursor 不动；store.py 无 DELETE |
| K3 terminal_txn purge | K | `TerminalTxnControlStore.purge_session` + test | 删 txn/target；in-flight 409 |
| K4 gateway/port | K | `PURGE_PATH` + port/EventPort/Gateway/Fake purge + test | `/internal/event/purge`；四实现齐 |
| K5 session 级联 + HTTP | K | execution `purge_session`（级联+预检）、router 转发、http_api DELETE、Files 附件收集 | 幂等 200；busy/children/in-flight 409；子→父；readmodel 失效 |
| W1 桥路由 | W | `u0_http_bridge.py` `_handle_session_delete` kernel-first | 核 404→成功；409/503→阻断不动本地 |
| W2 Cherry 本地删 | W | `SessionService.deleteSession` | 物理删 + 墓碑 + name 擦除 + 保 agent_session_id + 子链 + 广播/relay |
| W3 消息按钮 | W | `MessageMenubar` / `MessageGroupMenuBar` | Eureka 会话隐藏单条/组删除 |
| W4 备份调用 | W | 调用 `purgeBackupsForSession` | 命中删除、失败 residual（经 B 接口） |
| B1 备份清理服务 | B | `AgentSessionBackupPurgeService.ts` | 命中删整份；未命中保留；失败 residual；临时清理；deadline |
| B2 Files API | B | `EurekaFilesService.ts` 扩展 | best-effort 删附件；失败 residual 不阻断 |

---

## 三、冲突图（写面冲突）

| 面 | K | W | B | 冲突处置 |
|---|---|---|---|---|
| `modules/模块i_EurekaProkaryon/**` | 写 | 只读 | 只读 | K 独占 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 只读 | 写 | 只读 | W 独占 |
| `cherry-studio-v1.9/src/**`（除 B 面） | 只读 | 写 | 只读 | W 独占 |
| `BackupManager.ts` / 新备份服务 / `EurekaFilesService.ts` | 只读 | 只读 | 写 | B 独占 |
| `public/**` / `.eureka/rules/**` | 禁 | 禁 | 禁 | 全禁 |
| `.trae/**`（四锚/文档） | 只读 | 只读 | 只读 | 中层独占 |

**W↔B 唯一接口**（冻结）：`purgeBackupsForSession(sessionId, agentSessionId) -> {deleted, failed}`。W 通过该函数调用 B；W 测试用桩，B 测试直接用。

---

## 四、独立集（可并行）

- **第一并行集**：{K, W, B} 三叶同时启动（写面两两不相交）。
- K 内部 K1→K2→K3 可顺可并（同库不同文件，但 K 叶内串行最稳）；K4 依赖 K1；K5 依赖 K1/K2/K3/K4。
- W 内部 W1→W2→W3 串行（同一主进程链路）；W4 依赖 B1 接口（桩先行）。
- B 内部 B1 与 B2 可并行。

---

## 五、委派（Delegation）

| 节点 | subagent_type | 角色 | 可写面 | 关键契约 |
|---|---|---|---|---|
| 中层 group lead | 本层（子代理承载） | 中层 | `.trae/docs + specs` | 冻结组级契约、整合验收、残差 |
| K 叶 | `general` | 叶 | `modules/模块i_EurekaProkaryon/**` | 见 tasks.md §K 契约 |
| W 叶 | `general` | 叶 | bridge + cherry src（除 B） | 见 tasks.md §W 契约 |
| B 叶 | `general` | 叶 | BackupManager/新服务/EurekaFilesService | 见 tasks.md §B 契约 |

约束：
- 每个委派 prompt **逐字包含召回块**；写清七项契约（角色边界 / 交付物 / 消费者 / 验收 / 失败回退 / 拓扑依赖 / 成本窗口）。
- 子代理可在自身范围发起 GN-004；**不得越级宣称闭合**；人类裁决点 / 越界 → 返回闸门包（证据 + 选项 + 待决 + parent_task_id）→ 中层 → 主线程。

---

## 六、调度（Scheduling）

- **先冻结组级契约**（purge 语义、幂等、409 口径、残差口径、W↔B 接口）→ 再派三叶（[P] 并行）。
- 中层**不把叶活吸上来**：K/W/B 的成块实现下沉；中层只做契约冻结、交叉校验、整合、测试收口、残差登记。
- 叶失败 → 按契约回退到各自检查点；中层接管或重派；不留悬空。
- 同 offset / 共享核 / 桥属全机共享面：本波为代码实现，不启动 dev/GUI，不涉及多开。

---

## 七、回退点

| 检查点 | 回退到 |
|---|---|
| K 任一子项失败 | K 检查点（该子项前）；不污染 truth 面（测试临时 DB） |
| W 失败 | W 检查点（桥或 Cherry 单文件）；核-first 未成功不得动本地 |
| B 失败 | B 检查点；备份删除/附件删除失败只登记 residual，不阻断 |
| 整合测试红 | 回退到对应叶检查点；红先证双跑不成立即判该判据无效 |

---

## 八、每轮拓扑复核

批次开始 / 结束、关键检查点、阻塞解除、资源变化 → 显式回答串并行 / 嵌套深度 / 并行宽度 / 装置通道是否仍最优；本波结构 = 1 中层 + 3 叶并行（写面隔离），无组级共享窗口冲突，维持。
