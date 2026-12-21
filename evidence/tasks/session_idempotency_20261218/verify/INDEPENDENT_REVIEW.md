# 独立复核报告 · 会话映射全量幂等统一（2026-12-18）

> 角色：Phase 2 外置独立复核叶 V（只读；非实现者）。
> 唯一写面：`D:/eureka_agent/test_reports/session_idempotency_20261218/verify/**`（本报告 + 日志/临时只读脚本）。
> 已显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）。未向下委派（叶，只读）。
> 本叶 task_id：本叶不可见（未由拉起方回传；不自造）。
> 复核时间：2026-12-18 01:35 ~ 01:45（本地时间）。

## 0. 结论（四值）

**总体结论：FAIL** —— 机械测试/构建/写面/契约咬合全部通过，但发现 **1 项阻断性功能缺陷**：
`registerKernelMirrorSession` 在复用共享目录既有 live 行时，会以本地镜像行 `name`（内核 title/agent）
覆盖目录已有显示名（`SessionService.ts:2234-2252` + `:2305-2306` + `workspaceSessionDirectory.ts:111`），
在「另一浅实例冷启动/首次对账」场景会回滚目录改名（见 §6 FAIL-1）。其余检查项通过。

| # | 复核域 | 结果 | 关键数字/证据 |
|---|---|---|---|
| 1 | 冻结模型一致性 | **FAIL（1 项）** | scope/isolation/双 id/归档/backfill/update/sync 均符合；mirror 登记覆盖目录 name 不符合 |
| 2 | 契约咬合 | PASS | 字段逐项对齐；分页/404 回退/add-only 42/15/只读不建表 |
| 3 | 独立重跑 | PASS（附 1 预存在失败） | Cherry 7 文件 182 passed/0 failed；桥 catalog 18 OK；桥回归 45 OK；TUI 606 passed/0 failed/1 ignored；blackbox 1 预存在 stat 守卫失败 |
| 4 | 构建与产物 | PASS | out SHA256/size/mtime 与自述逐字一致；TUI exe 2905600 bytes / 01:29:26 晚于源码 |
| 5 | 写面/禁改/数据兼容 | PASS（附 live 漂移说明） | 改动文件与 BF 行一致；禁改面 mtime 未动；live DB 只读、无本次写入 |
| 6 | 残余/风险 | 1 阻断 + 若干非阻塞 | 见 §6 |

---

## 1. 冻结模型一致性（对照 PLAN_FREEZE.md §1 与人类裁决）

### 1.1 实例目录作用域（SI-only 深隔离）
- TS：`workspaceSessionDirectory.ts:148-154` `instanceDirectoryScope()` = `EUREKA_SELF_ITERATION === '1' || tag.startsWith('self-iteration-')`；
  raw = tag || `self-iteration-<EUREKA_SPECTRUM_OFFSET || '20000'>`；`sanitizeScopeSegment`（`:134-138`，`[^A-Za-z0-9._-] → _`）；
  `workspaceEurekaDir`（`:161-167`）仅 scope 非空时进 `instances/<scope>`。
- Python：`u0_http_bridge.py:5999-6018` `_directory_scope_for_env()` / `_workspace_directory_path()` 同构；
  `_sanitize_directory_token` `:5995-5996` 同一正则。
- 对照结论：env 缺失 / dev tag / `dev-default` / 非 SI offset=0 / SI+tag / SI+无 tag（offset||20000）/ 非法字符清洗均一致。
  - 测试：`workspaceSessionDirectory.test.ts`「实例作用域路径（仅 SI 深隔离）」6 项（默认 / dev-168、dev-169 / offset=0 / dev-default / SI tag / SI env 无 tag），
    独立重跑通过（`verify/cherry_review.log`）；`test_u0_session_catalog.py::TestCatalogSIScope` 4 项 + `TestRouteAddOnly.test_normalize_key_and_scope_rules` 通过（`verify/bridge_catalog_review.log`）。
  - 微小差异（非阻塞）：TS `process.env.EUREKA_SELF_ITERATION === '1'`（未 trim），Python `(env or "").strip() == "1"`（`u0_http_bridge.py:6002`）。launcher 注入恒为 `1`，实际路径一致；见 §6 R-6。

### 1.2 不同 workspace 严格隔离 / 归一化
- `workspaceKey.ts:21-35` 与 `u0_http_bridge.py:5979-5992` 逐条同构：trim → `\→/` → 去尾 `/` → 盘符小写 → win32 全小写。
- 目录查询：TS `listRootSessions` `WHERE workspace_key = ? ...`（`workspaceSessionDirectory.ts:619-642`）；桥 `_directory_query_rows` 同 WHERE（`u0_http_bridge.py:6136-6152`）。
- TUI：`apply_catalog` 以 `workspace_matches(self.workspace_root, row.workspace_root)` 过滤（`app.rs:1325-1334`），`merged_session_list` 再过滤（`app.rs:1392-1404`）；测试 `apply_catalog_filters_cross_workspace_and_empty_catalog_is_authoritative`（`app.rs:7211-7235`）通过。
- 桥测试：`test_workspace_isolation_and_key_normalization`（`test_u0_session_catalog.py:413`）通过。

### 1.3 可见集合 / 子会话 / 排序 / 归档 / 双 id
- 准入：TS `listRootSessions` `deleted=0 AND parent_session_id IS NULL AND source='user'` + workspace（`workspaceSessionDirectory.ts:619`）；桥同（`u0_http_bridge.py:6136-6139`）；TUI 目录行只来自桥 catalog（root），且 `parent: None`（`client.rs:1420-1431`）。子会话/治理/委派不进主列表。
- 排序：TS `COALESCE(sort_order,0) ASC, created_at DESC, id DESC`（`workspaceSessionDirectory.ts:640`）；桥逐字同（`u0_http_bridge.py:6149`）；TUI 不重排、保序（`app.rs:1392-1404`，`client.rs:527-556`）。测试：`catalog_rows_preserve_directory_order_not_id_order`（`app.rs:7096-7112`）、`list_catalog_follows_pagination_and_preserves_directory_order`（`client.rs:3268-3314`）通过。
- archived：桥 `stored_state or (available if kernel else archived)`，`openable = kernel && state != archived`（`u0_http_bridge.py:6156-6184`）；TUI 列表加 ` [已归档]`（`app.rs:1214-1218`），`switch_session` 对 archived / 无 kernel 拒绝并保持当前会话（`app.rs:1448-1467`）；测试 `archived_catalog_row_is_listed_tagged_and_rejected_on_switch`、`available_catalog_row_without_kernel_is_listed_but_not_openable` 通过。GUI renderer 既有 archived 标记/拒开（`src/renderer/src/pages/agents/components/SessionItem.tsx:100,243`、`Sessions.tsx:654-657`，本次未改、mtime 未动）；本复核未重跑 renderer 专用测试（见 §6 R-9）。
- 双 id：目录 `id`（Cherry）↔ `agent_session_id`（内核）；TUI `SessionInfo.id` 优先内核 id、`catalog_id` 保留目录 id（`client.rs:1419-1431`），`switch_session` 同时匹配 `id / catalog_id / agent_session_id`（`app.rs:1441-1445`），切换用内核 id（`:1468-1469`）；测试 `catalog_id_switch_maps_to_kernel_session_id` 通过。

### 1.4 跨实例写入路径
- `createSession`：本地 DB + 目录 upsert，新会话 content_state 标 available（`SessionService.ts:1091-1101`）。
- `updateSession`：显式 `updates.name` 写目录；非显式改名经 `preserveDirectoryDisplayName` 保留目录既有 name（`SessionService.ts:1745-1750`，helper `:420-435`）；搬仓时 `preserveAvailableContentState` 保留 available（`:442-463`，`:1751-1756`）。测试 g（`:2053-2094`）通过。
- `syncRootSessionToDirectory`：同样经 `preserveDirectoryDisplayName`（`SessionService.ts:1319-1322`）。测试 h（`:2096-2142`）通过。
- `backfillWorkspaceDirectoryOnce`：先 `listKnownRootSessionIds`（含墓碑，`workspaceSessionDirectory.ts:444-470`），已存在 id 一律跳过（`SessionService.ts:533-582`）；目录不可用返回 null 时不得当作空集（deferred `:536-541`）；失败移除 once 标记（`:578-580`、`:589`）。测试 e/f（`:1970-2051`）通过；`workspaceSessionDirectory.test.ts` `listKnownRootSessionIds` 用例通过。
- 桥 create 登记：`_directory_register_created_session`（`u0_http_bridge.py:6044-6127`）只对 `location.directory` 绝对路径写入；先查同 `(workspace_key, agent_session_id)` live 根行命中复用；否则 `session_<sanitize(kid)>`（冲突时加 uuid 后缀）；`INSERT OR IGNORE`；字段 `source='user', parent NULL, content_state='available', deleted=0, sort_order=0, accessible_paths=[ws]`。测试 `test_create_registers_deterministic_directory_row` / `test_create_reuses_existing_row_with_same_kernel_mapping` / `test_create_without_directory_does_not_write_directory` 通过。
- GUI 镜像登记：`registerKernelMirrorSession`（`SessionService.ts:2007-2374`）：
  - workspaceRoot 优先于父继承/最近活动仓（`:2152-2176`）；EurekaAgentService 三处调用均透传 `workspaceRoot`（`:11801/11886-11892/12090-12096`），提取路径覆盖 SSE 顶层/metadata/stringified metadata/冷启动 mapKernelSessionRecord（`:11743-11752`、`:13168-13172`）；测试 `EurekaAgentService.kernelMirrorWorkspace.test.ts` 8 项通过。
  - 目录 live 行 id 复用（`:2219-2223`）+ 确定性 id `kernelMirrorCherryId`（`workspaceSessionDirectory.ts:157-159`）+ 唯一冲突兜底（`:2317-2334`）；测试 c/d（`SessionService.sessionDirectory.test.ts:1907-1966`）通过。
  - **但**：新建镜像行根出生 upsert 未调用 `preserveDirectoryDisplayName`，覆盖目录 name —— **FAIL-1（§6）**。

---

## 2. 契约咬合

- 桥 catalog 响应（`u0_http_bridge.py:10938-10995`，`_send_success` 包 `{"data": ...}` `:9215-9222`）：
  `data.sessions[]` 含 `id, agent_id, agent_type, name/title, model, source, workspace_key, workspace_root, agent_session_id, content_state, sort_order, created_at, updated_at, openable`；
  `data.total / offset / limit / truncated / source / directory_exists`。
- TUI `parse_catalog_page` / `parse_catalog_row`（`client.rs:1341-1432`）逐字段核对：`id`→`catalog_id`，`agent_session_id`（兼容 agentSessionId），`name/title/label`，`workspace_root/workspace`，`content_state/state`，`sort_order`（number/string），`created_at/updated_at`（ISO 或 ms）；`data.sessions`/top-level `sessions`/`data[]`/裸数组均容忍；坏 JSON 报错；空 id 行跳过。测试 `parse_catalog_reads_dual_ids_state_sort_and_missing_fields` / `parse_catalog_handles_all_shapes_and_rejects_bad_payloads` 通过。
- 分页：桥 `truncated = offset + len(rows) < total`（`:6189`）；TUI `list_catalog` 每页 `limit=1000 offset=offset`，按 `raw_count.max(page_row_count)` 推进 offset，`!truncated || raw_count==0 || page_row_count==0` 终止，`MAX_PAGES=50` 上限（`client.rs:527-556`）；测试 `parse_catalog_page_exposes_truncated_and_raw_count`、`list_catalog_follows_pagination_and_preserves_directory_order` 通过（两页请求 offset=0/offset=2，保序去重）。
- 404 回退 legacy：TUI refresh 先 catalog 失败→`list_sessions`（`app.rs:1167-1187`），hydration worker 同理（`:1264-1276`）；测试 `catalog_fetch_failure_falls_back_to_legacy_session_list`（`:7238-7267`）确认请求了 `/api/session/catalog` 与 `GET /api/session?` 且 `session_catalog=None`。
- 桥 create hook：`POST /api/session` 成功解析 `id/sessionID/session_id`（含 `data.*` 嵌套）与 `location.directory` 后登记（`u0_http_bridge.py:9302-9353`）；失败仅 WARN 不影响创建响应。
- 只读不建表：`_directory_read_sessions` 缺失 DB→空 200，`mode=ro` 连接失败回退 `PRAGMA query_only=1`（`:6193-6226`），缺表→`ValueError`→503 typed（`:10975-10986`）；测试 `test_missing_db_is_empty_not_error_and_read_only` / `test_db_without_table_is_503_typed` / `test_catalog_is_pure_read_only` 通过。
- 路由 add-only：独立 `_SESSION_CATALOG_ROUTES`（`:8988-8992`），`_dispatch` 尾部追加（`:9250-9256`）；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 15 未变；`test_route_lists_frozen_counts_unchanged`、`test_u0_session_list_proxy.py::test_route_addonly`、`test_u0_gb2_endpoints.py::test_new_routes_only_in_bp2_native_list` 均通过。

---

## 3. 独立重跑（原始日志在 verify/）

| 项 | 命令（摘要） | 日志 | 结果 |
|---|---|---|---|
| Cherry main 7 文件 | `python D:\eureka_agent\run_pnpm.py exec vitest run --project main <7 files>` | `verify/cherry_review.log` | **Test Files 7 passed (7) / Tests 182 passed (182) / 0 failed，EXIT_CODE=0**（17.60s） |
| 桥 catalog | `python -X utf8 ...\test_u0_session_catalog.py` | `verify/bridge_catalog_review.log` | **Ran 18 tests ... OK，EXIT_CODE=0**（14.056s） |
| 桥回归 | `test_u0_session_list_proxy.py` / `test_u0_session_list_workspace_root.py` / `test_u0_gb2_endpoints.py` | `verify/bridge_review.log` | **14 OK / 3 OK / 28 OK，EXIT_CODE=0** |
| 桥 blackbox | `test_u0_blackbox.py` | `verify/bridge_review.log` | Ran 17 tests，**FAILED (failures=1)**，EXIT_CODE=1 —— 预存在 `test_no_stat_mtime_anywhere_in_bridge_source`：`u0_http_bridge.py:5192 os.stat(path)`（`_bridge_module_snapshot()`，R6 2026-12-10 build 握手块，位于全部 BF 改动区之外；新 catalog 代码无 stat/mtime）。非本次引入，非阻断（见 §6 R-3）。 |
| TUI | `cargo test`（workdir=`modules/模块16_TUI终端面`） | `verify/tui_review.log` | **606 passed；0 failed；1 ignored**（既有 `fc_perf_evidence_5k_50k`）；EXIT_CODE=0，4.60s；本轮未抖动、无需重跑 |

### 红先证（两跑制）核对
- `evidence/cherry_red.log`：EXIT_CODE=1，测试 3 文件失败，展示 `[17/17]` 失败断言（run_pnpm 仅保留尾部 50 行，摘要被截但失败输出与退出码真实）；`cherry_green.log`：3 files / 77 tests passed / rc=0。
- `evidence/cherry_red2.log`：**Test Files 2 failed | 1 passed；Tests 5 failed | 77 passed (82)**，EXIT_CODE=1（`listKnownRootSessionIds is not a function` + e/f/g/h 失败）；`cherry_green2.log`：3 files / 82 passed / rc=0。
- `evidence/cherry_regress2.log`：1 failed / 6 passed，失败项 = 既有 `SessionService.e62.test.ts` A4-dedup 旧期望 `local-authoritative` 冲突（`Expected: "local-authoritative" / Received: "stale-remote-copy"`）；BF 行明确授权该单用例期望对齐目录权威（`cherry-write-surface.md:229`），e62 实际已更新（`SessionService.e62.test.ts:685-707`，mtime 01:33:46）；`cherry_regress3.log`：182 passed / 0 failed（独立重跑一致）。
- `evidence/bridge_red.log`：EXIT_CODE=1，Ran 18，FAILED (failures=8, errors=8)，主因 404 未实现 + create 未写目录；`bridge_green.log`：18 tests OK / rc=0。
- `evidence/tui_red.log`：26 个 `error[E...]`，`could not compile eureka-tui (bin "eureka-tui" test) due to 26 previous errors`（缺 HydrateRows/apply_catalog/SessionInfo 字段/catalog_path/parse_catalog/list_catalog 等），红证据真实；`evidence/tui_test.log`：606 passed/0 failed/1 ignored，与本次重跑一致。
- 结论：红先证真实成立（非恒真判据）。

---

## 4. 构建与产物（独立计算，`verify/build_artifacts_review.log`）

### Cherry
- 路径：`D:\eureka_agent\cherry-studio-v1.9\out\main\index.js`
- 独立值：size **27,255,451**；mtime **2026-12-18T01:32:58.133974**（ns 1797528778133974100）；SHA256 **1891c6e46984d574e001e7a11883e6e604dd63ae88c3384713c958ce0815be17** —— 与 `evidence/cherry_build_evidence.md:22-24` 完全一致。
- 源码最新非测试 mtime：`SessionService.ts` 01:31:37.952753；`out` 晚于它 = **True**。
- 标记计数：`kernelMirrorCherryId` 2 / `findLiveRootSessionByKernelId` 2 / `self-iteration-` 7 / `listKnownRootSessionIds` 2 / `preserveDirectoryDisplayName` 3 / `workspaceRoot` 29 —— 与证据一致。
- `evidence/out_backup_pre_unify/` 存在：3064 文件、**124,346,947 bytes**（与自述逐字一致）；备份 `main/index.js` size 27,250,842 / SHA256 `9360884a...`（与现产物不同，备份有效）。
- 构建日志：`evidence/cherry_build.log` / `cherry_build2.log`（尾部 EXIT_CODE=0 由证据记载；本次未重建，仅核对产物）。

### TUI
- 路径：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`
- 独立值：bytes **2,905,600**；mtime **2026-12-18T01:29:26.648897**（ns 1797528566648897100）—— 与证据一致。
- 源码最新 `.rs`：`src/app.rs` 01:27:48.272096；exe 晚于它 = **True**。
- `evidence/tui_build.log`：`Finished \`release\` profile [optimized] target(s) in 1m 04s`，error token 计数 0。
- `event_adapter.rs` mtime 2026-12-17 02:27:08（未改，与自述一致）。

---

## 5. 写面 / 禁改 / 数据兼容

### 5.1 实际改动文件（mtime ≥ 01:20 扫描，`verify/modified_files_scan.log`）
实现/测试文件仅：
- Cherry：`workspaceSessionDirectory.ts`(01:31:32)、`SessionService.ts`(01:31:37)、`EurekaAgentService.ts`(01:27:56)；测试 `workspaceSessionDirectory.test.ts`(01:31:12)、`SessionService.sessionDirectory.test.ts`(01:31:17)、`EurekaAgentService.kernelMirrorWorkspace.test.ts`(01:27:07)、`SessionService.e62.test.ts`(01:33:46)。
- 桥：`u0_http_bridge.py`(01:27:31)、新 `test_u0_session_catalog.py`(01:27:55)。
- TUI：`src/bridge/client.rs`(01:27:23)、`src/app.rs`(01:27:48)、`src/ui/layout.rs`(01:27:25)；`event_adapter.rs` 未改。
- 文档/锚点：`.trae/documents/20261218_模块0_会话映射全量幂等统一.md`(01:24:29)、`.trae/specs/s5-finalization/cherry-write-surface.md`(01:33:36，BF 登记行)。
- 与 BF 行（`cherry-write-surface.md:226-230`）逐文件相符，无清单外源码改动。
- 说明：`宣传物料/05_概念剧本_长程实践/review/verify_w3/_tmp/eng/**` 中同名文件与仓库文件同 inode（`samefile=True`，非独立写面副本），扫描中的重复行不构成额外改动。

### 5.2 禁改面 mtime 核对（均早于任务窗口，未触碰）
- `public/` 最新 2026-12-15 20:24；`.trae/rules/` 最新 2026-10-15 12:43；根 `AGENTS.md` 2026-12-10 12:15；`current-note.md` 2026-12-18 **01:11:08（早于 PLAN_FREEZE 01:24）**；`vitest.config.ts` 2026-12-14；`packages/shared/` 最新 2026-12-12。
- 并行 OOM/GetHistory 文件：`WindowService.ts` 00:27:14、`rendererCrashRecovery.ts` 00:27:12、`AgentMessageDataSource.ts` 00:30:17、`sessionHistoryFetchGate.ts` 00:33:15、`useClusterTurnToolCount.ts`/`useClusterChildDetail.ts` 00:33:44、`finalReplyReconcile.ts` 00:39:16 —— 均早于任务窗口（< 01:20），未触碰。
- `.eureka/` 窗口内改动仅：`sessions.index.db-shm`(01:30:49，只读连接/live 触碰)、`config/mode_switch.jsonl`(01:31:46，actor=ui 的 live UI 档位审计事件，属既有 UI 通道，非本任务代码写入)。无 `public/**` / `.eureka/rules` 等写入。

### 5.3 live 数据只读核对（`mode=ro`，`verify/live_db_ro_review.log` / `live_db_ro_variants.log`）
- `D:\eureka_agent\.eureka\sessions.index.db`：**total 9616 / live roots 1295 / null-kernel 24 / dup kernel groups 0** —— 与基线完全一致；本次只读未写入。
- `D:\视频与音乐产出模块\.eureka\sessions.index.db`：**total 1211 / live roots 23 / null-kernel 2 / dup 0**；基线记录为 1209 / 21 / 1。差异归因：DB 内 `MAX(updated_at)=2026-12-17T17:34:19Z`（本地 01:34:19，晚于基线采集 01:24），且 live Electron GUI（PID 20336 等）持续运行；非本次实现/复核写入（本复核全程 `mode=ro`；测试用临时 `ssd-*` 目录）。
- 默认 `%APPDATA%\EurekaAgent\Data\agents.db`：session 表 **1817** 行（基线 1809）；`MAX(updated_at)=2026-12-17T17:37:56Z`（本地 01:37:56，晚于本复核 Cherry 测试 01:36:03-01:36:21），live GUI 持续写入；测试路径经 mock/tmpdir（`SessionService.test.ts` mock getDataPath，e62 用 tmpdir），非本任务/复核造成。
- 未重启/终止任何 live 进程/共享核/桥；未写 live DB；未 git commit。

---

## 6. 残余 / 风险

### FAIL-1（阻断性）：`registerKernelMirrorSession` 覆盖共享目录显示名（跨实例改名回滚）
- **缺陷**：镜像登记「目录已有同 kernel live 行 → 复用其 id」路径，新建本地镜像行后直接 `upsertRootSession(workspaceKey, rootRow)`（`SessionService.ts:2305-2306`），未调用 `preserveDirectoryDisplayName`；本地镜像行 `name = info.title ?? info.agent ?? kernelSessionId`（`:2187`，insert `:2234-2252`）；目录 UPSERT 无条件 `name = excluded.name`（`workspaceSessionDirectory.ts:111`）。因此目录既有非空 name 被镜像的（内核）标题覆盖。
- **可达场景**：浅实例 A（或 TUI 经桥）创建/改名的会话在共享目录有 name；另一浅实例 B（独立 userData，本地 DB 无该 kernel 行）冷启动 reconcile/GES 首次登记镜像（`EurekaAgentService.ts:11886-11892/12090-12096`）；`findLiveRootSessionByKernelId` 命中后复用 id 并 upsert，目录 name 被回滚为内核 title（Cherry rename 只写本地 DB+目录，不更新内核 title，`SessionService.ts:1741-1758`）。违反「目录权威」「改名跨实例一致且幂等」。
- **测试缺口**：`SessionService.sessionDirectory.test.ts` test c（`:1907-1943`）构造了目录行 `name:'custom-x'` + 镜像 `title:'custom-title'`，但只断言 id 复用与无重复行，未断言目录 name 保持，因此绿测未暴露。
- **证据文件:行**：`SessionService.ts:2187, 2234-2252, 2305-2306`；`workspaceSessionDirectory.ts:107-130(尤其111)`；测试 c `SessionService.sessionDirectory.test.ts:1907-1943`。
- **最小修复建议**：在 `registerKernelMirrorSession` 的根出生目录 upsert 前保留目录显示名：
  `const displayRow = await this.preserveDirectoryDisplayName(rootRow, workspaceKey, id); await upsertRootSession(workspaceKey, displayRow)`（目录 name 为空时仍写入镜像名，目录缺失行为不变）；并给 test c 增补断言 `rows[0].name === 'custom-x'`（及空名回填用例）。属 BF `SessionService.ts` / 测试区段内，不需上游裁决。

### 非阻塞残余
- **R-1** 旧 `instances/dev-*` 浅 scope 目录不自动合并，仅下次启动本地 DB backfill 写回共享目录（设计保留；存量磁盘不动）。
- **R-2** 桥登记行 `agent_id=''`（agent='eureka' 不以 `agent_` 开头，`u0_http_bridge.py:6094-6096`）；待 GUI 镜像/本地物化补全归属，TUI 展示不受影响。
- **R-3** `test_u0_blackbox.py` 全量 1 失败为预存在 `os.stat` 守卫冲突（`u0_http_bridge.py:5192` `_bridge_module_snapshot`，R6 build 握手块；BF 改动区外）。需另行修复/豁免，非本任务回归。
- **R-4** 旧 kernel-only 根会话（目录无行）仍需 GUI 重启对账/列表触发 backfill 才进入目录；在此之前 TUI catalog（目录真相）不可见。属既定兼容路径。
- **R-5** SI 隔离依赖 env 两端一致；轻微差异：TS `EUREKA_SELF_ITERATION === '1'` 未 trim，Python strip（见 §1.1）。launcher 注入规范值，风险低；建议后续统一 trim。
- **R-6** 早期 seed `content_state` 语义偏差（模型一致性残余）：`listSessionsFromWorkspaceDirectory` hydration 在本地有 kernel id 时强制 `available`（`SessionService.ts:840-852`），未优先遵循目录存储 `archived`；桥端为「存储优先」（`u0_http_bridge.py:6159-6160`）。正常写路径不会产生「archived + 非空 kernel」组合（UPSERT 规则强制 available），仅历史/损坏数据可出现；建议对齐冻结文本「目录存储优先」并补边界用例。
- **R-7** TUI 新建请求不携带 `title`（`client.rs:842-849`），桥目录 name 缺省为 `eureka`；在 FAIL-1 修复后 TUI 新会话将保持 `eureka` 直到显式改名（或后续让 create 带 title）。
- **R-8** TUI 既有性能敏感测试偶发（上轮曾抖动，本轮未复现：606 passed/0 failed/1 ignored）。
- **R-9** GUI renderer 的 archived 徽标/拒开逻辑为既有代码（`SessionItem.tsx:100,243`、`Sessions.tsx:654-657`），本次复核未重跑 renderer 专用测试（任务指定重跑 main 7 文件）；仅做静态核对。
- **R-10** live GUI 运行导致的 live DB 行数自然增长（§5.3）已在只读核对中如实记录，非实现/复核写入；若需严格基线对账，需在无 live 写入窗口复测。

---

## 7. 与自述差异

- 数字层面：自述的 Cherry 182 passed / 桥 18 OK / TUI 606 passed 1 ignored / out hash+size+mtime / 备份 124,346,947 bytes / TUI exe 2,905,600 bytes 01:29:26 **全部独立复现一致**。
- 证据/缺陷层面：自述未发现且测试未覆盖 **FAIL-1（镜像登记覆盖目录 name）**；其余自述的 blackbox 预存在失败经独立重跑复现并定位到 BF 改动区外代码，成立。
- live 数据基线：自述引用 1209/21/1 与 1809；当前只读为 1211/23/2 与 1817，已归因 live GUI 在基线后的写入（时间戳与运行进程佐证），非实现/复核造成。

---

## 8. 复核日志清单（本报告证据）

- `verify/cherry_review.log`（独立重跑 7 文件 vitest）
- `verify/bridge_catalog_review.log`（独立重跑 test_u0_session_catalog.py）
- `verify/bridge_review.log`（独立重跑 list_proxy / list_workspace_root / gb2 / blackbox）
- `verify/tui_review.log`（独立重跑 cargo test）
- `verify/build_artifacts_review.log`（out/exe/备份独立计算）
- `verify/modified_files_scan.log`（01:20 后改动文件扫描）
- `verify/live_db_ro_review.log`、`verify/live_db_ro_variants.log`（live DB 只读核对）
- 临时只读脚本：`verify/_ro_db_check.py`、`_ro_db_variants.py`、`_build_check.py`
