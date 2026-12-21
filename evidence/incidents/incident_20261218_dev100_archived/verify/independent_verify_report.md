# 独立复核报告：新会话搬仓误归档修复 + 默认实例恢复

- 复核时间：2026-12-18 00:41–00:45（本机时间）
- 复核角色：独立复核叶（只读；未改生产源码/测试/out；未重启/终止任何进程；未写用户 DB/目录/current-note/public；仅写本证据目录）
- 复核对象：`.trae/documents/20261218_模块0_会话搬仓误归档修复.md` 交付
- 结论：**PASS**（无阻断发现；含 4 条非阻断发现，分级见 §5）

---

## 1. 源码/测试/写面核对

### 1.1 变更档与实际改动一致

| 项 | 变更档声称 | 实际核对 | 结果 |
|---|---|---|---|
| 空 kernel 归档根因 | `rootRowFromSession` :400-403 | `SessionService.ts:396-403`：`agent_session_id` 去空白后为空 → `content_state='archived'` | 一致 |
| helper | `preserveAvailableContentState` 邻近 `rootRowFromSession` :415 | `SessionService.ts:415-436`（private async；`rootRow.content_state==='available'` 直返；候选 key 去重/trim/跳过空；`getRootSessionByIdIncludingDeleted` 命中 `content_state==='available'` 才返回 `{...rootRow, content_state:'available'}`；异常 catch 保持默认） | 一致 |
| updateSession | 搬仓/同仓 upsert 前保留 available :1696 | `SessionService.ts:1686-1703`：搬仓先 `tombstoneRootSession(oldWorkspaceKey,id)`（:1689），再 `getSession`（:1692），`rootRowFromSession`（:1694）→ helper 候选 `[newWorkspaceKey, oldWorkspaceKey]`（:1696-1700）→ `upsertRootSession(newWorkspaceKey, rootRow)`（:1701） | 一致 |
| syncRootSessionToDirectory | 同防护 :1272 | `SessionService.ts:1264-1281`：`rootRowFromSession(row)`（:1270）→ helper 候选 `[row.workspace_key]`（:1272）→ upsert（:1273） | 一致 |
| createSession 显式 available 未动 | — | `SessionService.ts:1044-1054`：upsert 前显式 `content_state='available'`（:1051） | 保持原语义 |
| UPSERT 保留规则未动 | `workspaceSessionDirectory.ts` 不改 | 文件 mtime `2026-12-14 18:34:29`（本次未改）；`UPSERT_SQL` :103-130，:118-126：有 kernel id → available；否则若 existing `content_state='available'` → available；否则 excluded | 一致 |
| `getRootSessionByIdIncludingDeleted` | 含已墓碑行 | `workspaceSessionDirectory.ts:605-632`：`WHERE workspace_key=? AND id=?`（无 `deleted=0` 过滤），异常 catch 返回 null | 一致 |
| 测试 M1/M2/M3 | `SessionService.sessionDirectory.test.ts` 追加 | 文件 `:1746-1826`：M1 :1747-1775（create→搬 B→搬回 A，目录+列表 available）、M2 :1777-1810（历史 archived 搬仓保持 archived）、M3 :1812-1825（同仓 patch 保持 available） | 一致 |
| 写面 BE 行 | `cherry-write-surface.md` BE 行 | 文件 `:221-222` 存在；逐文件列名 `SessionService.ts`（helper + updateSession + sync 区段）+ 测试文件；边界含不改 `workspaceSessionDirectory.ts`/`public/**`/`.eureka/**`/`.trae/rules/**`/根 `AGENTS.md`/`current-note.md`/用户 DB/目录/OOM 并行线文件 | 一致 |
| 变更档状态 | `已完成` | frontmatter `status: "已完成"`，timestamp 00:45；mtime 00:41:10 | 一致 |

### 1.2 逻辑正确性评估

- **候选 key**：`updateSession` 用 `[newWorkspaceKey, oldWorkspaceKey]` 覆盖「搬去新仓」与「搬回旧仓」两向（旧仓行虽被 tombstone 但 `deleted=1` 行仍可经 `IncludingDeleted` 读到且 `content_state` 未被 tombstone 改写）；同仓 patch 两 key 相同，`seen` 去重后只查一次。合理。
- **不会洗白历史 archived**：仅当既有目录行 `content_state === 'available'` 才提升；历史 archived 行（M2）既有行 archived → 不命中；新仓无既有行 → 不命中；`rootRowFromSession` 默认 archived 原样写。与「历史 archived 行搬仓仍 archived」语义一致。唯一理论边界：若目标仓存在**同 id 的陈旧 tombstone available 行**而本地是历史 archived 行，会被提升——同 id 冲突需目录漂移才可能，非现实路径（非阻断说明）。
- **测试红先证可复算**：`vitest_red.log`（mtime 00:39:05）`Tests 1 failed | 38 passed (39)`，M1 `expected 'archived' to be 'available'`；`SessionService.ts` mtime 00:39:08（红后改）；`vitest_green.log`（mtime 00:39:16）`Tests 39 passed (39)`。红→改→绿时序自洽，M1 非恒真。M2/M3 为回归守护（改前即绿，变更档只声称 M1 RED，一致）。
- **其它路径降级风险排查**（均非阻断，见 §5）：
  - `registerKernelMirrorSession`（:1952-1956）：空 `kernelSessionId` 直接 `return null`，其目录 upsert（:2236-2237）必带非空 kernel id → `rootRowFromSession` 产出 available，无降级风险。
  - `bindKernelSessionMapping`（:1298-1431）：先写 `agent_session_id=kernelId`（:1370-1377）再 `syncRootSessionToDirectory`（:1390）→ rootRow available；无降级风险。
  - `backfillWorkspaceDirectoryOnce`（:533-538）：仍直接 `rootRowFromSession`；正常路径下既有目录行 available 会被 UPSERT :124 保留；仅当目录行缺失（目录库被删/重建/该行从未落目录）时，空 kernel 本地行会被 backfill 写成 archived。列为非阻断残余。
  - `syncRootSessionToDirectory` 候选仅本仓 key：当前唯一调用方是 bind（kernel 非空），无实害；若未来在目录行缺失/已归档时对空 kernel 活会话调用，仍会写 archived。列为非阻断说明。
  - `SessionMessageService.ensureSessionRowForAbortPersistence`（:635-671）：只写本地 DB 不写目录；若在 kernel 绑定前触发目录 backfill 且目录无该行，可能短暂 archived；kernel 绑定后 sync 纠正。既有路径，非阻断。
  - 已误归档存量行（如 dev-100 测试行）：本修复不回溯洗白；默认实例目录 archived=0，无用户面影响。与变更档残余声明一致。

---

## 2. 根因解释与 dev-100 现场核对（只读）

### 2.1 用户症状与两重根因对得上

- 症状「原始内容和内核映射失败」：`SessionItem.tsx:101` archivedHint = `'该历史会话仅保留摘要，原始内容与内核映射已丢失'`；`:211` 标题追加「仅摘要（原始内容与内核映射已丢失）」；`Sessions.tsx:658` toast 同文。archived 判定来源 = `rootRowFromSession` 空 kernel → archived；`getSession`（`SessionService.ts:1088-1096`）对本地空 kernel + 目录 archived 返回 null（不可打开/未知会话感）。**根因二成立**。
- 症状「所有历史会话消失」：dev-100 为隔离实例（独立 userData + `EUREKA_INSTANCE_TAG=dev-100` → 目录落 `.eureka/instances/dev-100/`）；默认 userData/默认目录数据仍在（§4）。**根因一成立**。

### 2.2 dev-100 现场（与修复假设一致）

- `D:\eureka_agent\.eureka\instances\dev-100\sessions.index.db`：
  - `live=1 available=0 archived=1 other=0 total_incl_deleted=2`
  - 目标行：`session_1797524921317_nf2woyn8e` / `未命名` / `agent_session_id=''` / `content_state='archived'` / `deleted=0` / `workspace_key='d:/eureka_agent'` / created `2026-12-17T16:28:41.317Z` / updated `2026-12-17T16:28:59.841Z`
  - 另一行（已墓碑）：`session_1797514860463_b6zomtm2g`（有 kernel id `ses_x62...`，available，deleted=1）
- `D:\视频与音乐产出模块\.eureka\instances\dev-100\sessions.index.db`：
  - `live=1 available=1 archived=0 total_incl_deleted=2`
  - 同 id 行：`content_state='available'`、`deleted=1`（tombstone 保留搬仓前 available；与修复前提「旧仓行曾为 available」一致）
- dev-100 隔离 userData DB `test_reports/instances/dev-100/userData/Data/agents.db`：
  - `sessions_total=4307`（根 user 主要落其自身 userdata workspace 2440 行）
  - 目标行 `agent_session_id=''`、`accessible_paths=["D:\\eureka_agent"]`、updated `16:28:59.841Z`
- 默认 DB `C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db`：`has_dev100_session_1797524921317_nf2woyn8e=0`（隔离确认）。

---

## 3. 独立重跑测试、out 产物与构建

### 3.1 独立重跑（经 `run_pnpm.py`，cwd=cherry-studio-v1.9，未改文件）

命令：

```
python run_pnpm.py exec vitest run --project main src/main/services/agents/services/__tests__/SessionService.sessionDirectory.test.ts src/main/services/agents/services/__tests__/workspaceSessionDirectory.test.ts src/main/services/agents/services/__tests__/SessionService.test.ts
```

原始结果（00:41:56，Duration 4.39s，`EXIT_CODE = 0`）：

- `SessionService.sessionDirectory.test.ts` — **39 tests passed**
- `workspaceSessionDirectory.test.ts` — **22 tests passed**
- `SessionService.test.ts` — **51 tests passed**
- **Test Files 3 passed (3)；Tests 112 passed (112)**

与实现叶声称（39 / 22 / 51）逐项一致。另核对实现叶留存日志：`vitest_red.log` 1 failed | 38 passed (39)；`vitest_green.log` 39 passed；`vitest_workspace_dir.log` 22 passed；`vitest_session_service.log` 51 passed（均 EXIT_CODE=0，除 red 外）。测试运行在 `%TEMP%` 留下 libsql 临时目录（测试自清理限制），非仓库/用户数据写面。

### 3.2 out 产物独立核对

- `out/main/index.js`：size `27250842`，mtime `2026-12-18 00:39:59`，SHA256 `9360884A60CCBE94FEEA195D6A191DEFA8DA904C5B7D128CE70DBB38EEA1DAED` — 与实现叶声称逐字一致。
- 标记计数（out/main/index.js）：`preserveAvailableContentState` = 3，`rootRowFromSession` = 6，`getRootSessionByIdIncludingDeleted` = 3。
- out 子目录 mtime：main / preload / proxy = `00:39:59`；renderer = `00:40:07`；main 内无早于 00:39:59 的陈旧文件。
- `build_out.log`：`EXIT_CODE = 0`。
- 并行线 OOM/GetHistory 标记仍在 out（未被覆盖丢失）：
  - main：`decideRendererCrashRecovery`=2、`oom-auto-reload-suppressed`=1、`reload-rate-limit`=1、`rendererCrashRecovery`=2
  - renderer：含 `SessionHistoryFetchGate`、`FinalReplyReconciler`、`nextAllowedAt`=6、`deferredWhileCooldown`=2、`bypassCooldownOnce`=4、`forceReload`=18
- 全 `cherry-studio-v1.9/src` 最大 mtime = `2026-12-18 00:39:16`（`finalReplyReconcile.ts`）< 构建 `00:39:59` → 构建覆盖了并行线全部源码改动，且构建后无源码再改。

---

## 4. 运行实例、端口与默认实例数据（只读）

### 4.1 进程 / 端口

- dev-100 已停：无 dev-100 相关进程；端口 `23433` 未监听；`test_reports/instances/dev-100/start_dev_state.json` `status=stopped`、`updatedAt 00:40:04`、`stoppedAt 00:40:16`、`ports_released=true`；`stop_dev100.json` killed `[["start_dev child",7420],["dev(owned)",11024]]`、`ports_released=true`。
- 默认实例在跑：`python start_dev.py --target chatbox --renderer prebuilt --foreground` PID **14936**（parent 13052）→ `electron-vite preview --skipBuild` node 6736 → electron 主进程 **23284**，子进程（crashpad/gpu/network/renderer/audio）均带 `--user-data-dir=C:\Users\jopsa\AppData\Roaming\EurekaAgent`（默认 userData，非 dev-100）。
- 端口 owner：`23333` = electron PID **23284**（API）；`23336` = python PID **16464**（Prokaryon server）；`8770` = python PID **24080**（u0_http_bridge，父 23308）；`23433` 无。
- `test_reports/instances/dev-default/start_dev_state.json`：`status=ready / phase=chatbox_ready / pid=14936 / updatedAt 00:42:09 / kernelBackend=prokaryon / bridgeMode=shared`。`start_default_result.json` 外层 `status=degraded / reason=owner_check_unavailable (prebuilt_no_cdp_first_screen_ready)`，但 `health.api=true / chatbox_ready_claimed=true / child_tree_size=11`，随后 state 文件已转 ready —— 判为 prebuilt 模式 owner 核对的既有局限，非启动失败（非阻断说明）。

### 4.2 默认实例数据（独立只读 SQLite）

- 默认 DB `C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db`：`sessions_total=1809`；根 user：`d:/eureka_agent` **1291**、`d:/视频与音乐产出模块` **21**、其他仓 25/5/1/1；`root_user_empty_kernel=24`；不含 dev-100 测试会话。
- 默认目录：`D:\eureka_agent\.eureka\sessions.index.db` `live=1295 available=1295 archived=0 other=0 total_incl_deleted=9616`；`D:\视频与音乐产出模块\.eureka\sessions.index.db` `live=21 available=21 archived=0 total_incl_deleted=1209`。与实现叶声称及主线程读数一致（DB 1291 vs 目录 1295 的 4 行差为既有口径/远端行，非本次引入）。
- 默认日志 `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-18.log`（size 9521，mtime 00:40:55）：`API server started port 23333`、`API Server started successfully`、`Agents listed total 3`；`out of memory / OOM / render-process-gone / RangeError / Uncaught / FATAL` 计数均为 **0**；`app-error.2026-12-18.log` size 0。既有噪声：`Missing key: eureka.contextUsage.attributedModel`、`Failed to update memory config ...`、`kernel mirror gap heal done created:1 failed:1`。
- 默认实例「能看到历史会话」证据：最新 blackbox ring `C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797525724202.json`（mtime `00:42:04`）原始 JSON 显示 `sessionRing.totalCount=1785`、`tree.totalCount=1809, truncatedCount=1745`（与默认 DB `sessions_total=1809` 一致），tree 节点含大量 user 根会话（含历史标题如「规划固定完成汇报」等）；`APP` 快照 `apiListening=true apiPort=23333`。
  - 边界：以上为登记簿/blackbox 树计数层面的证据；**前端列表逐项渲染/点击打开历史会话的 UI 层未在只读复核中直接观测**（无 CDP 注入/无截图），该子项为「当前不可判定（需人类活测/或 CDP 快照）」，非阻断。

---

## 5. 写保护检查

- `public/**`：最近 mtime `2026-12-15 20:24:15`（`public/schema/module17/CHANGELOG.md`），本次窗口无修改。
- `.trae/rules/**`：最近 mtime `2026-10-15 12:43:02`，无修改。
- 根 `AGENTS.md`：mtime `2026-12-10 12:15:33`，无修改。
- `.eureka/**`：00:30 后仅两个 `-shm` 共享内存文件（`.eureka/sessions.index.db-shm`、`.eureka/instances/dev-100/sessions.index.db-shm`）mtime `00:42:30` —— 系**本次复核只读 SQLite 打开 WAL 库**引起（非数据写；数据行只读核对见 §2/§4）；`.eureka` 规则/specs/anchors 无修改。
- `current-note.md`：mtime `2026-12-18 00:41:50`（size 598049）。仅凭 mtime 无法判定写者；时间点在实现叶变更档（00:41:10）之后、本复核开始前；本复核未写。按主线程 G2 closeout 惯例推测为主线程更新，**归因不可判定（非阻断记录）**。
- 用户 DB/目录：默认实例由实现叶拉起后应用自行写日志/DB（运行天然写面）；内容核对：默认 DB 仍 1809 行、无 dev-100 测试会话、默认目录 1295/21 全 available archived=0；dev-100 隔离库误归档行未被回写（仍 archived，符合边界）。未发现越界改写的行级证据；但「mtime 变化 vs 应用自身写入」无法完全区分（记录边界）。
- 并行 OOM/GetHistory 线：其源码文件 mtime 分布 `00:27:12–00:39:16`（rendererCrashRecovery.ts 00:27:12 / WindowService.ts 00:27:14 / AgentMessageDataSource.ts 00:30:17 / sessionHistoryFetchGate.ts 00:33:15 / useClusterChildDetail.ts 00:33:44 / useClusterTurnToolCount.ts 00:33:44 / finalReplyReconcile.ts 00:39:16），均早于构建 `00:39:59`；构建后无源码改动；out 中其标记齐全（§3.2）。SessionService.ts 为 BE 写面文件（mtime 00:39:08），未含 OOM/GetHistory 改动语义；**逐文件作者归因无法仅凭 mtime 证明**（记录边界，但无回退/丢失迹象）。

---

## 6. 非阻断发现（分级）

| # | 级别 | 发现 | 证据/影响 | 建议 |
|---|---|---|---|---|
| F1 | 低（残余） | `backfillWorkspaceDirectoryOnce`（`SessionService.ts:533-538`）仍直接用 `rootRowFromSession`，无 preserve 防护 | 正常路径目录行已有 available 时 UPSERT :124 保留；仅目录行缺失（目录 DB 丢失/重建/该行未落目录）时空 kernel 活会话会被 backfill 写成 archived | 后续可考虑在 backfill 前对空 kernel 本地行按本地活跃语义保留（或列入已知残余） |
| F2 | 低（说明） | `syncRootSessionToDirectory`（:1264-1281）候选仅本仓 key，且空 kernel 本地行依赖既有目录行 available | 当前唯一调用方 `bindKernelSessionMapping` 在 kernel id 已写入后调用 → rootRow available，无实害；未来新增调用方若在目录缺失/已归档时对空 kernel 活会话调用仍会写 archived | 在注释/后续调用约定中标注前置条件 |
| F3 | 低（边界） | 已误归档存量行不自动洗白（dev-100 测试行仍 archived）；同 id 陈旧 tombstone available 行理论上可提升目录漂移的历史 archived 行 | 默认实例目录 archived=0 无影响；与变更档残余声明一致 | 无需本轮处理；重建目录类运维后留意 |
| F4 | 低（证据/归因边界） | (a) 默认实例「前端实际渲染/打开历史会话」仅由 blackbox 树总计 1809 + sessionRing 1785 + DB 1809 支撑，未做 UI 级直接观测；(b) `start_default_result.json` 外层 degraded（prebuilt owner-check unavailable，随后 state=ready）；(c) `current-note.md` mtime 00:41:50 写者归因不可判定（推测主线程 G2）；(d) 用户 DB 写面无法仅凭 mtime 区分应用自身写入与人为写入 | 均非产品功能缺陷证据；默认实例后端/登记簿数据与日志健康 | (a) 如需 UI 级闭合，交人类活测或后续 CDP 快照；(c) 由主线程/台账确认 |

- **阻断发现：0**。

---

## 7. 结论与 task_id

- **三值结论：PASS**（阻断=0；上述 F1–F4 为非阻断，其中 F4(a) 的「默认实例 UI 实际渲染/打开」子项为当前不可判定，需人类活测或 CDP 观测补齐）。
- **本人 task_id**：本叶内部不可见 task 工具返回结果，按 `rules-7-a` 由拉起方从 task 工具返回的 `task_id`（`ses_...`）捕获并逐字登记；本复核叶不自行编造/自述 ID。
- **子节点 task_id**：无——本复核为单叶只读任务，未向下委派任何子节点（0 个子 subagent，0 个子 task_id）。

### 7.1 复核产物（仅落本证据目录）

- `test_reports/incident_20261218_dev100_archived/verify/independent_verify_report.md`（本报告）
- `test_reports/incident_20261218_dev100_archived/verify/verify_script.py` / `verify_output.log`
- `test_reports/incident_20261218_dev100_archived/verify/verify_script2.py` / `verify_output2.log`
