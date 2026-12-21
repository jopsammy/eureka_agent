# PLAN_FREEZE · 会话映射全量幂等统一（2026-12-18）

> 角色：group lead（中层）。已加载并显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）。
> 冻结时间：2026-12-18 01:30。人类裁决（逐字语义）：**全量统一**——同一工程仓，任何浅隔离 GUI 实例（default、多开 dev-<offset>）与 TUI 看到相同会话集合/身份映射/标题/状态/排序/归档语义且幂等；不同工程仓严格隔离；仅深隔离 SI（self-iteration：`EUREKA_SELF_ITERATION=1` / tag `self-iteration-*`，独立核/桥/XDG/userData/truth DB）彻底真实隔离。

## 0. Phase 0 盘点复核

- 复用并复核 `inventory/B_tui.md`（53KB，TUI 全链盘点）：关键事实全部复核成立（TUI 列表源 = 桥 `/api/session` → 内核全量、id 全为 `ses_...`、按 id 排序、无 archived、忽略分页、无周期刷新、创建走桥 `POST /api/session` 带 `location.directory`）。
- GUI/Cherry main 侧复核（只读）：
  - `workspaceSessionDirectory.ts`：`instanceDirectoryScope()` 对任何非默认 tag/offset 隔离到 `.eureka/instances/<scope>/sessions.index.db`（浅多开也被隔离→主因）；目录 schema/upsert/tombstone/list 排序 `sort_order ASC, created_at DESC, id DESC`；`listAllLiveRootSessions`/`tombstoneRootSessions` 已有。
  - `SessionService.ts`：`listSessionsFromWorkspaceDirectory` 目录单源分页 + 本地 hydration（本地 `name` 覆盖目录名→改名跨实例不一致）；`registerKernelMirrorSession` 无父时用 `resolveFallbackSessionAccessiblePaths`（最近活动会话仓）→ 内核 `workspace_root` 丢失写错仓；新建随机 Cherry id → 多 GUI 实例可对同一内核会话各建一行。
  - `EurekaAgentService.ts`：`KernelMirrorSessionInfo` / `extractKernelMirrorPayload` / `mapKernelSessionRecord` 均未提取 `workspace_root`；`registerKernelMirrorSession` 调用未传 workspace。
  - `EurekaTuiLauncher.ts`：TUI 收到 `EUREKA_INSTANCE_TAG`（`dev-default`/`dev-N`/`self-iteration-N`），`EUREKA_SELF_ITERATION` 被消毒。
  - `portSpectrum.ts`：`isSelfIteration()`（env=1）、`instanceTag()`（SI=`self-iteration-<offset>`，否则 `dev-<offset>`/`dev-default`）。
  - `start_dev.py`：SI 置 `EUREKA_SELF_ITERATION=1` + 强 `EUREKA_ISOLATION=full` + 独立四 XDG/核/桥；非 SI full 也独立核/桥端口但非 SI。
- 内核/桥/数据差异复核（只读，未写 live 数据）：
  - `D:/视频与音乐产出模块/.eureka/sessions.index.db`：total 1209 / live root 21 / 全部 available / null kernel 1；`D:/eureka_agent/.eureka/sessions.index.db`：total 9616 / live root 1295 / null kernel 24；均无重复 kernel 组。
  - `instances/` 存量：`D:/视频...` 有 dev-100（live 1）；`D:/eureka_agent` 有 80 个历史 scope（dev-100/122/155/...，多为历史测试 scope）。
  - 差异归类：children/治理/委派 → 不进目录（保留）；kernel-only 根会话 → 由 GUI 镜像对账（修复 workspaceRoot 与目录登记）补齐；TUI 新建 → 桥 create 写目录；dev-100 等旧浅 scope → 不自动合并（保留磁盘，本地 DB backfill 可在下次启动写回共享目录）；GUI 无内核行/归档行 → 目录视为权威展示（TUI 同口径展示，不消失、不可打开）。
  - 桥新增 catalog 端点与创建写目录（Python stdlib sqlite3，无新依赖）；TUI 无 Rust sqlite 依赖（不引入 rusqlite，选桥 catalog 方案）。

## 1. 统一会话真相模型（冻结）

1. **列表真相源**：每工程仓一个共享工作区目录 DB `<workspaceKey>/.eureka/sessions.index.db` 表 `root_sessions`。所有浅实例 GUI 与 TUI 同读同一份。
2. **SI scope**：仅 SI 使用 `.eureka/instances/<scope>/sessions.index.db`（scope = sanitize(EUREKA_INSTANCE_TAG) 若以 `self-iteration-` 开头，或 `EUREKA_SELF_ITERATION=1` 时 sanitize(tag || `self-iteration-<offset||20000>`)）。非 SI（default、dev-<offset>、非 SI full）一律 scope=''（默认路径）。三端判定一致：TS `instanceDirectoryScope()` / Python `_instance_directory_scope()` / TUI 仅经桥（SI 专属桥带 SI env）。
3. **可见集合**：`deleted=0 AND parent_session_id IS NULL AND source='user'` AND `workspace_key = normalize(workspace_root)`；子会话/治理/委派不出现于主列表。`workspace_key` 归一化与 `workspaceKey.ts` 同构（trim、`\→/`、去尾`/`、盘符小写、win32 全小写）。
4. **排序**：`COALESCE(sort_order,0) ASC, created_at DESC, id DESC` 两端同。
5. **行语义（双端一致）**：
   - `id` = Cherry 目录 id；`agent_session_id` = 内核 `ses_...`（可空）；`name` = 显示标题（目录权威，空回退本地/short id）；`content_state` = 目录存储优先，缺省按 `agent_session_id` 非空→`available` 否则 `archived`。
   - 可打开判定：`agent_session_id` 非空 且 `content_state != 'archived'`；不可打开展示归档/无映射标记并拒绝切换（不改状态）。
   - GUI hydration 显示字段以目录行为权威（尤其 `name`），不覆盖本地 DB 事实；归档/可用状态按上述规则对齐。
6. **写入与幂等**：
   - GUI 新建/改名/删除/排序/切仓：写本地 DB + 共享目录（既有路径；共享后跨实例一致）。
   - 桥 `POST /api/session` 成功后：幂等 upsert 目录行（`agent_session_id` = 新内核 id；`id` = 确定性 `session_<sanitize(kernelId)>`；若同 workspace 已有 live 行同 `agent_session_id` 则复用其 id 不新增；`name` = title || agent || 'eureka'；`source='user'`、`parent=null`、`content_state='available'`、`deleted=0`、`sort_order=0`、`accessible_paths=[workspace]`）。
   - GUI 内核镜像登记（GES/冷启动/缺口自愈）：传播内核 `workspace_root` 为归属依据（优先于最近活动会话仓）；插入前在共享目录按 `(workspace_key, agent_session_id)` 查 live 根行，命中则复用其 Cherry id 作为本地镜像行 id；否则使用确定性镜像 id `session_<sanitize(kernelId)>`。已有本地行按 `agent_session_id` 幂等命中保持短路；目录缺失由既有 backfill 兜底。
   - 删除：GUI tombstone 本地+目录（删名/留内核映射按既有），其他 GUI 与 TUI 的目录源自然消失。
   - 跨实例并发：SQLite WAL + busy_timeout=5000；桥写只 upsert 不删；GUI repair/heal 不删无本地依据的远端行（既有跨实例安全语义保留）。
7. **TUI**：
   - `refresh_sessions`/启动水合/`/workspace` 优先经桥 `GET /api/session/catalog` 拉全量目录根行（分页跟随 offset）；成功时视图列表 = 目录行（保序、含 archived），并同步根行到 SSE 会话索引用于侧栏树/当前标记。
   - catalog 不可用（404/旧桥/网络失败）回退旧 `/api/session` 列表行为并保留本地 SSE 索引（非阻塞错误提示，不伪造空/失败）。
   - `/sessions` 标签显示 `name`；archived 行附 ` [已归档]`；`/switch` 接受目录 Cherry id 或内核 id，映射到内核 id 执行历史/发消息/fork；archived/无内核映射拒绝并提示，不改当前会话。
   - 新建：TUI 走桥 create（带 `location.directory`）→ 桥写目录 → 同时 GUI 可经目录立即可见。
8. **SI 深隔离**：SI 目录路径、核、桥、XDG、userData 均隔离；SI TUI 通过 SI 专属桥读 SI scope 目录；不与浅实例/TUI 共享数据。浅实例旧 `instances/dev-*` 目录保留不读、不删（不破坏存量）。

## 2. 人类裁决检查（是否需回闸门包）

- 不涉及修改 `public/**`（桥新增内部只读端点，非 public schema 契约）；不写 `.eureka/**`、`.trae/rules/**`、根 AGENTS.md、current-note.md。
- 无真分叉需人类二次裁决：人类裁决已明确全量统一 + 仅 SI 隔离；archived 采用「展示但不可打开」统一口径；TUI 选择桥 catalog（add-only）不引入 Rust sqlite；非 SI full 视作浅统一（仅 SI 深隔离）。

## 3. 实施拆分（并行叶）

- 叶 C（Cherry main）：`workspaceSessionDirectory.ts`、`SessionService.ts`、`EurekaAgentService.ts` + tests；重建 `out/`。
- 叶 B（Bridge）：`u0_http_bridge.py` catalog + create 登记 + tests。
- 叶 T（TUI）：`bridge/client.rs`、`app.rs`、`ui/layout.rs`、`bridge/event_adapter.rs` + tests + `cargo build --release` 重建。
- 叶 V（Phase 2 独立复核，只读）：重跑测试/审源码/写面/数据兼容/残余 → `verify/`。

## 4. 红先证与验证口径（两跑制）

- 每个新增/修改判据先红后绿（记录 RED 断言失败 -> GREEN 通过）。
- Cherry：`python D:\eureka_agent\run_pnpm.py exec vitest run --project main <target tests>`。
- Bridge：`python -X utf8 modules/模块0_核适配层/test_u0_session_catalog.py`（及既有 list 测试回归）。
- TUI：`cargo test`（workdir = modules/模块16_TUI终端面）+ `cargo build --release`。
- 构建：Cherry 备份 `out/` 后 `electron-vite build` rc=0 + markers；TUI 记录 release exe 路径/字节/mtime。

## 5. task_id 台账（rules-7-a）

| 节点 | subagent_type | actual task_id | 状态 | 落点 |
|---|---|---|---|---|
| group lead (本线程) | 主线程/中层 | （本会话不可见；由主线程捕获，不自造） | 已完成 Phase0/1 整合/回修 | 本文件/变更档/verify |
| 叶 C Cherry main | general | `ses_d7af68177ffea14sQOnhWvGvdM` | 已完成（含 R1 FAIL 回修+重建 out） | `cherry_*.log` / `cherry_build_evidence.md` |
| 叶 B Bridge | general | `ses_d7af651c7ffe3jWDGWP8JagxKl` | 已完成（含 content_state/trim 对齐） | `bridge_*.log` / test_u0_session_catalog.py |
| 叶 T TUI | general | `ses_d7af61fabffeCGsN02iqQmZ62j` | 已完成（cargo test + release exe） | `tui_*.log` / `tui_build_evidence.md` |
| 叶 V 独立复核 | general（只读） | `ses_d7aee240dffe3l0HUcg04tRolc` | R1 FAIL → 回修 → R2 PASS | `verify/INDEPENDENT_REVIEW*.md` |

> 续接：叶 C 经 same task_id 续接 3 次（backfill/改名保护、e62 对齐、R1 FAIL 修复）；叶 B 续接 1 次（content_state/trim 对齐）；叶 V 续接 1 次（R2 复验）。均未向下委派子节点。

## 6. 停止/风险边界

- 不重启/终止任何 live 实例/共享核/桥；不写 live 用户 DB 或目录 DB（测试用临时目录）；不改并行 OOM/GetHistory 线文件；不写 `public/**`、`.eureka/**`、`.trae/rules/**`、根 AGENTS.md、current-note.md；不 git commit。
