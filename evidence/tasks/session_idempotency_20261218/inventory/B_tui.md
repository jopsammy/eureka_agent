# Phase 0 只读盘点 · 叶 B（TUI 侧）— 会话列表/工程仓/新建/依赖/接入方案盘点

> 时间：2026-12-18（只读盘点；未改任何源码/配置/DB；未重启/终止进程；未跑 cargo build/test）。
> 唯一写入：本文件。
> 子节点：本叶未向下委派任何子节点（无子节点 task_id 可上交）；本叶自身 `task_id` 按 rules-7-a 由拉起方从 task 工具返回捕获（本会话不可自获、不自造）。
> 已加载并显式召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；按叶纪律（最小可验收单元 = 本盘点报告）执行。

## 复验范围与方法

- 逐个读取：`modules/模块16_TUI终端面/Cargo.toml`、`Cargo.lock`、`src/**`（重点 `app.rs`、`bridge/client.rs`、`bridge/event_adapter.rs`、`workspace.rs`、`main.rs`、`ui/command.rs`、`ui/layout.rs`、`ui/cluster_tree.rs`、`completion/scan.rs`）、`modules/模块0_核适配层/u0_http_bridge.py`、`modules/模块0_核适配层/u0_kernel_adapter.py`、`modules/模块i_EurekaProkaryon/session/router.py` / `execution.py`、`start_dev.py`、`cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionDirectory.ts` / `SessionService.ts` / `workspaceKey.ts`、`EurekaAgentService.ts`、`EurekaTuiLauncher.ts`、`portSpectrum.ts`、`Sessions.tsx`。
- 变更档：`.trae/documents/20261217_模块16_TUI工程仓过滤与GUI初始仓传递.md`、`.trae/documents/20261217_模块0_会话侧栏按工程仓过滤.md`、`.trae/documents/20261217_模块0_会话列表排序二次修复.md`、`.trae/documents/20261218_模块0_会话搬仓误归档修复.md`、`.trae/documents/20261129_模块0_隔离实例会话目录落点.md`。
- 只读命令：python 读文件/列目录/统计 `#[test]`、`rustc -vV` / `cargo --version`；**未**执行 build/test、未写 DB、未启动/停止任何进程。

---

## B1. TUI 列表全链（列表拉取 / 合并 / 过滤 / 排序 / 展示 / id 语义）

### B1.1 入口与刷新触发

- `/sessions` → `Intent::ListSessions` → `self.refresh_sessions()`：`src/ui/command.rs:253`（canonical usage `/sessions`）→ `src/app.rs:3169`。
- 启动水合（非阻塞）：`run()` 中 `if env EUREKA_TUI_HYDRATE_SESSIONS != "0" { app.start_hydrate_sessions(); }`（`src/app.rs:3584-3588`）；`/fork` 成功后也调 `start_hydrate_sessions()`（`src/app.rs:2269-2271`）；`/workspace` 切换后调用（`src/app.rs:3241`）。
- Leader 键：Ctrl+X `s` → `refresh_sessions()`（`src/app.rs:946-949`）。
- 没有周期性刷新；也没有「他实例创建会话」的主动拉取触发（仅启动水合、`/sessions`、`/fork` 后、`/workspace` 后 + SSE 实时 `session.created/updated` 索引）。

### B1.2 `refresh_sessions`（同步拉桥 + 合并 + 弹列表）

`src/app.rs:1159-1220` 关键摘录：

- `let workspace = self.workspace_root.clone(); match self.client.list_sessions(Some(&workspace)) { Ok(rows) => self.merge_bridge_sessions(rows), Err(e) => fetch_err = ... }`（`:1161-1164`）——**始终带当前 workspace 过滤**。
- `let list = self.merged_session_list(); self.view.sessions_list = list.clone(); bridge::event_adapter::rebuild_cluster(&mut self.view, &self.workspace_root);`（`:1166-1168`）。
- 拉取失败非阻塞：保留本地 SSE 索引，error_banner + toast，列表来源标注 `桥拉取失败·本地索引` / `桥+本地索引`（`:1170-1181`）。
- 列表 modal 条目（`:1190-1219`）：`label = "{>| }i. {display_title}{ [子·父xxxx]}{  (当前)}"`；`display_title`（`:3407-3413`）= `title.trim()` 非空则用 title，否则 `short_id(id)`（前 8 字符 + `…`，`:3396-3403`）。
- **无 archived 标记、无时间、无状态字段展示**（`SessionInfo` 仅 id/title/parent/created_at/updated_at/workspace_root；见下）。

### B1.3 启动水合

`start_hydrate_sessions`（`src/app.rs:1228-1250`）：

- 单飞：`if self.sessions_hydrate.is_some() { return; }`。
- 后台线程 `eureka-hydrate` 调 `client.list_sessions(Some(&worker_workspace))`，`SessionHydrate { rx, workspace_root: workspace }`。

`poll_hydrate_sessions`（`src/app.rs:1254-1280`，每 tick 调用，`tick` 在 `:409`）：

- 收到结果后清槽；**旧仓结果丢弃**：`if !workspace_matches(&self.workspace_root, Some(&fetched_workspace)) { return; }`（`:1269-1274`）。
- `Ok(rows)` → `merge_bridge_sessions(rows)` → `view.sessions_list = merged_session_list()` → `rebuild_cluster`（`:1275-1279`）；失败静默保留本地索引。

### B1.4 合并、过滤、排序、展示模型

- 本地索引类型：`ViewState.sessions: BTreeMap<String, (Option<String>, String, Option<String>)>` = `(parent, title, workspace_root)`（`src/ui/layout.rs:39-40`）；`sessions_list: Vec<SessionInfo>`（`:63`）；`workspace_root: String`（`:80-82`）。
- `merge_bridge_sessions`（`src/app.rs:1282-1285`）→ `merge_session_rows(&mut view.sessions, rows, &workspace)`（`:3459-3491`）：
  - `if r.id.is_empty() { continue; }`（`:3465-3467`）；
  - **严格 workspace 过滤**：`if !workspace_matches(workspace_root, r.workspace_root.as_deref()) { continue; }`（`:3468-3470`）——缺失/空/异仓一律丢弃，绝不跨仓显示；
  - 按 id 去重：已有条目时仅「补空」（空 title 才填、parent 缺失才填、ws 缺失才填），**非空 title 永不覆盖**（`:3471-3482`）；新 id 插入三元组（`:3483-3488`）。
- `merged_session_list`（`src/app.rs:1308-1324`）——**排序与展示面**：
  - 遍历 `view.sessions`（`BTreeMap`）→ 顺序 = **id 升序（字典序）**，不是 `created_at` / `sort_order`；整条链无按时间/`sort_order` 排序。
  - filter：`workspace_matches(&self.workspace_root, ws.as_deref())`（`:1312-1314`）。
  - map：`SessionInfo { id, title, parent, created_at: None, updated_at: None, workspace_root: ws.clone() }`（`:1315-1322`）——**桥返回的 created_at/updated_at 在展示列表里被丢弃**（`created_at/updated_at` 字段存在但恒 None）。
  - 没有 `archived`/`content_state`/`state`/`source` 字段；TUI 整个 crate 无 archived 概念（grep `archiv` 仅 `completion/scan.rs` 的二进制扩展名列表/目录跳过；无会话归档语义）。
- `remember_local_session_workspace`（`src/app.rs:1294-1306`）：新建成功后把当前 workspace 写进本地索引 `entry.2`，使 SSE 事件缺 `workspace_root` 时仍能在本仓显示。
- 侧栏展示用 `view.cluster`（`src/ui/layout.rs:664-681`），不是 `sessions_list`；`rebuild_cluster` 见 B1.5。`cluster_tree.rs:92-94` 对 kids/roots 按 id 排序。
- `switch_session` 的「已知」判定（`src/app.rs:1339-1382`）：
  - `known_here` = 本地索引该 id 的 ws 匹配当前仓 或 `sessions_list` 中该 id 的 ws 匹配（`:1343-1357`）；
  - `known_elsewhere` = 本地索引有该 id 但 `!known_here` → 报错「属于其它工程仓，不能跨仓切换；请先 /workspace」并**不改变状态**（`:1358-1366`）；
  - `known_any = !view.sessions.is_empty() || !view.sessions_list.is_empty()`；空索引时保持 permissive；非空索引且 `!known_here` → 「会话不存在→Home」（`:1373-1382`）；
  - 通过后 `navigate_session(sid)`（`:1385`, `:1393-1424`）：bump epoch、清 per-session 状态、按 `sid` 异步拉历史（`start_history_load` → `fetch_messages_at(&base, &sid, cursor)`，`client.rs:1518-1534` → `GET /api/session/{sid}/message?after_seq&limit`，`client.rs:1463-1465`，legacy 回退 `/api/session/{sid}/message`）。

### B1.5 本地 SSE 索引（`event_adapter.rs`）

- SSE 订阅端：`GET {bridge}/api/event`（`src/bridge/client.rs:645-646`），全局事件流（注释：bridge `/api/event` stream is GLOBAL，`event_adapter.rs:269-273`）。
- `apply_event`（`src/bridge/event_adapter.rs:163`）→ 会话生命周期分支（`:239-250`）：
  - `is_session_meta(tl)`：`(tl.starts_with("session.") || tl.contains("session.created")) && !next. && !text && !delta && !tool`（`:767-773`）；
  - `deleted` → `delete_session(v, view)`（`:938-948`：从 `view.sessions` 移除 + `rebuild_cluster_from_view`）；
  - `created` / `updated` → `index_session(v, view)`（`:951-972`）：
    - id = `data.session_id/sessionID/id` 或 `data.info.id`（`:952-956`），空则返回；
    - parent = `data.parentID/parent_id/parentId` 或 `info.parentID/parent_id`（`:960-961`）；
    - label = `data.title/label/agent` 或 `info.title/agent`（`:962-964`，空串兜底）；
    - workspace_root = `extract_event_workspace_root(v, data, info)`，**缺省时保留既有索引值**（`:965-969`）；`extract_event_workspace_root` 查 `data`/`info`/`v` 顶层 `workspace_root` 及 `metadata`（含字符串化 JSON）（`:977-1010`）；
    - `view.sessions.insert(id, (parent, label, workspace_root))`（三元组，`layout.rs:39-40`）+ `rebuild_cluster_from_view`（`:970-971`）。
- `rebuild_cluster(view, workspace_root)`（`:1015-1025`）：从 `view.sessions` 严格 `workspace_matches` 过滤后 `ClusterTree::build(&refs)`；事件路径用 `view.workspace_root`（`rebuild_cluster_from_view`，`:1028-1031`）。
- 注意：SSE 索引**不持久化**（进程内存 `ViewState.sessions`），重启后靠 bridge 水合重建。

### B1.6 `bridge/client.rs` 列表请求 / 解析 / 分页语义 / create body / id 使用

- `list_sessions(&self, workspace_root: Option<&str>) -> Result<Vec<SessionRow>, ListSessionsError>`（`src/bridge/client.rs:505-519`）：
  - primary = `session_list_path("/api/session", workspace_root)`，fallback = `session_list_path("/session", workspace_root)`；primary 失败再试 fallback，否则按 primary 错误分类（`classify_list_error`，`:1180-1201`）。
  - `session_list_path`（`:770-777`）：仅当 `workspace_root` trim 非空时附加 `?workspace_root=<percent-encoded>`（`percent_encode_query`，`:756-768`）；**不传 `limit`/`cursor`/`state`**。
  - `parse_sessions`（`:1203-1252`）：接受裸数组 / `{data:[...]}` / `{data:{sessions:[...]}}` / `{sessions:[...]}`；每项可取 `item.info` 或 `item`；id 取 `id|sessionID|session_id`（info 优先，再 item），空 id 跳过；title `title|name|label`；parent `parentID|parent_id|parentId`；created_at/updated_at 原样字符串（数字转字符串）；workspace_root 由 `workspace_field`（`:1256-1280`）从 top-level 或 `metadata`（含字符串化 JSON）提取，trim 空视为 None。`SessionInfo` 定义 `:1000-1019`（id/title/parent/created_at/updated_at/workspace_root；`SessionRow = SessionInfo`）。
  - **不解析 `next_cursor`/`truncated`**：响应里的分页元数据全部被忽略。
- 桥 `GET /api/session` 语义（`modules/模块0_核适配层/u0_http_bridge.py`）：
  - `_handle_session_list`（`:10570-10624`）：`limit` 缺省 200、范围 1..1000（`_bp2_int_query`，`:10582-10591`；常量 `_SESSION_LIST_LIMIT_DEFAULT=200` / `_SESSION_LIST_LIMIT_MAX=1000` / `_SESSION_LIST_PAGE_LIMIT=200` / `_SESSION_LIST_MAX_PAGES=5`，`:5714-5717`）；透传 `cursor`/`state`，**仅当 query 有 `workspace_root` 键时才转发**（`:10594-10598`）；响应 `{sessions: [投影行], next_cursor, truncated, source:"kernel:/session"}`（`:10619-10624`；`_send_success` 包 `data`）。
  - `_fetch_session_list`（`:5985-6038`）：有界翻页：每页 `min(200, remaining)` 调核 `GET /session`（带 limit/cursor/state/workspace_root），**累计到 limit 即停**；TUI 不传 limit ⇒ limit=200 ⇒ **最多 1 页 200 条**（`remaining<=0` 即 break），`next_cursor`/`truncated` 返回但 TUI 丢弃。
  - `_session_list_row`（`:5910-5948`）：白名单投影：`id`/`session_id`=核 sid（`sid = row.get("session_id") or row.get("id")`），`title`，`parent_id`/`parentID`，`created_at`/`updated_at`（epoch-ms，缺失 null），`state`，`agent`；`workspace_root` 仅核行有非空字符串时投影（`:5937-5939`）；另透传 canonical axes 键（`:5940-5947`）。**不含 archived/content_state/sort/source**。
- 核 `GET /session` 语义（`modules/模块i_EurekaProkaryon/session/router.py`）：
  - 无 `workspace_root`：`list_sessions`（`:3836-3870`）→ readmodel 优先（`_readmodel_list_sessions`，`:3970-4009`），回落内存 `_meta`；排序 `(-created_at_ms, session_id)`（`:3856`），cursor = `"{created_at_ms}:{session_id}"`（`:3857-3869`）。
  - 带 `workspace_root`：`_list_sessions_filtered`（`:3933-3968`）：`discover_shard_sessions()` → 候选全集 `_all_session_rows_for_workspace_filter()`（readmodel 全量枚举 ∪ `_meta` 补集，`:3800-3834`，每行带有效 `workspace_root`）→ 归一化匹配过滤（`:3943-3949`）→ state/start 过滤 → 排序 `(-created_at_ms, session_id)`（`:3954`）→ cursor → `limit ≤ 200` + 同格式 `next_cursor`（`:3965-3968`）。**先过滤后分页**。
  - **无 parent/来源过滤**：核列表包含子/治理/委派/fork 会话（只要 `workspace_root` 匹配）；TUI 会把它们一并并入 `view.sessions` 与 `sessions_list`（`merged_session_list` 不按 parent 过滤），modal `/sessions` 逐条列出（父 id 仅作标签 `[子·父xxxx]`）。这与 GUI 侧栏「仅根用户行」（见 B5.1）语义不同。
  - 有效 `workspace_root` 生成：`execution.py:1499-1503` / `router.py:3732-3738`：`metadata.workspace_root` → 会话 `repo_root` → 配置默认根（`execution.py:1064-1101`）；创建时 `location.directory` 写入 `metadata.workspace_root`（`router.py:417-428`, `execution.py:2767-2785`）；也支持 `fork` 继承 / prompt 内切仓（`execution.py:3019, 3460-3504`）。
- create body / id 使用：
  - `create_session`（`client.rs:222-227`）：POST `/api/session`，body=`create_session_body`（`:787-797`）：`{"agent":"eureka","model":{"id":<model>,"providerID":<provider>}}` + `attach_workspace_location`（`:779-785`，仅 workspace trim 非空时加 `location: {"directory": <workspace_root>}`）；响应 `parse_session_id`（`:970-976`）取 `data.id` 或顶层 `id`。
  - `create_session_with_agent`（`:229-241`）同构，agent 显式；body v2 `:799-819`（同样 `attach_workspace_location`）。
  - `post_prompt` / `post_prompt_with_agent_model_and_variant`（`:272-289`, `:308-326`）：`POST /api/session/{session_id}/prompt`，body `{"prompt":{"text":...}, agent?, model?{id,providerID}, variant?}`（`prompt_body`，`:823-852`）。
  - 历史：`fetch_messages_at` → `GET /api/session/{sid}/message?after_seq=..&limit=`（`:1463-1465`），legacy 回退 `/api/session/{sid}/message`（`:1532-1535`）；fork `POST /api/session/{sid}/fork`（`:854-856`）；bind agent `/api/session/{sid}/agent`（`:1437-1438`）。
  - **id 空间结论**：TUI 会话 id 全部是 **kernel `ses_...` id**（桥列表 `id` 即核 `session_id`；SSE `session.created` 索引的是核 sessionID；创建解析的是核 create 返回 id；history/prompt/fork/bind 全用该 id 拼 `/api/session/{sid}/...`）。TUI 中**没有任何 Cherry `session_...` id**；与 GUI（`id=session_...`、`agent_session_id=ses_...`）尚未打通映射。

---

## B2. 工作区状态（`workspace.rs` / `main.rs` / `/workspace` / 数据读取面）

- `src/workspace.rs:5`：`pub const WORKSPACE_ROOT_ENV: &str = "EUREKA_TUI_WORKSPACE_ROOT";`
- `resolve_initial_workspace(env, cwd)`（`:9-23`）：env trim 非空优先 → 进程 cwd trim 非空 → `"."`。
- `normalize_workspace_key` / `_with(raw, windows)`（`:29-52`）：trim + `\`→`/` + 去尾 `/`（保留根 `/`）+ 仅 `windows || 盘符形态` 全小写；`workspace_matches(current, candidate)`（`:56-68`）：双方归一化非空且相等，缺失/空永不匹配；`workspace_basename`（`:72-83`，状态栏显示用）。
- `main.rs:10` 注册 `mod workspace`；env 仅在 `App::new` 读取（`src/app.rs:342-358`）：
  - `cwd = std::env::current_dir().ok()...`；
  - `workspace_root = resolve_initial_workspace(std::env::var(WORKSPACE_ROOT_ENV).ok(), cwd)`；
  - `view.cwd = workspace_basename(&workspace_root)`；`view.workspace_root = workspace_root.clone()`；
  - 注释（`:263-264`）：`Active workspace root (env EUREKA_TUI_WORKSPACE_ROOT -> cwd fallback; switchable via /workspace <abs path>). Not persisted across restarts.`
- `/workspace` 命令：`src/ui/command.rs:163-166`（`WorkspaceInfo` / `SetWorkspace(String)`），canonical 表 `:288`（`usage: "/workspace [path]"`），dispatch `:421-423`；`app.rs:3185-3186` 路由到 `show_workspace` / `set_workspace`。
- `show_workspace`（`app.rs:3192-3196`）：modal 显示当前 `workspace_root`。
- `set_workspace(path)`（`app.rs:3203-3245`）：
  - 校验：`trimmed.is_empty() || !Path::new(trimmed).is_absolute() || !is_dir()` → 报错 modal/toast 并**保留原值**（`:3204-3214`）；
  - 成功：写 `workspace_root` + `view.workspace_root` + `view.cwd = basename`（`:3215-3217`）；
  - 在途保护：`session_epoch` +1、`send.take()` 清 busy/phase/stalled（`:3218-3229`）；
  - 清理：`sessions_hydrate = None`、`view.sessions_list.clear()`、重置 `file_complete` 根并 `prewarm_file_index()`（`:3230-3237`）；
  - 用新仓刷新本地过滤列表 + cluster，然后 `start_hydrate_sessions()` 向桥重新水合（`:3238-3241`）；
  - **不持久化**，重启回 env/cwd。
- 是否读取 `.eureka` / Cherry 数据：
  - **不读**：TUI 会话列表链只走桥 HTTP（`/api/session`、`/api/event`、`/api/session/:id/*`）+ 进程内内存索引；全 crate 无 `.eureka` 会话 DB/JSONL 读取（grep `.eureka` 仅 `completion/scan.rs:16,177,202-224` 的 `@` 文件补全**跳过** `.eureka` 目录；`src/control/mod.rs:8` 注释引 Cherry 控制端点契约；`src/ui/deep_link.rs:3` 注释引 Cherry deep-link scheme；无 Cherry `agents.db` / `sessions.index.db` 访问）。
  - TUI 自身落盘仅：`EUREKA_TUI_INFO_LOG` 日志（`app.rs:22-30`）、`EUREKA_TUI_GRID_DUMP` 网格样本（`layout.rs:1615`）、`EUREKA_SURFACE_LISTEN_FILE`（`app.rs:3597-3602`）；**无会话持久化**（`view.sessions` 仅内存）。
- `src/completion/scan.rs:16`：`SKIP_DIRS = [".git","target","node_modules",".trae",".eureka"]`——`@` 补全根随 workspace 切换（`set_workspace` 重置 + prewarm；`FileComplete.root` 记录）。
- 初始仓来源：GUI 拉起时 `EurekaTuiLauncher.buildTuiSpawnEnv(process.env, control, opts?.workspaceRoot)` 在消毒后注入 `env.EUREKA_TUI_WORKSPACE_ROOT`（`EurekaTuiLauncher.ts:235-257`，仅 trim 非空时，`:251-255`）；`TUI_SANITIZE_ENV_KEYS` 含 `EUREKA_TUI_WORKSPACE_ROOT` 防父 env 串染（`:126-127`）。`buildTuiArgs` 只传 `--surface-origin human:gui --bridge <url>`（`:225-227`）。

---

## B3. TUI 新建会话 / 是否留 Cherry 痕迹 / 查看打开他实例会话

### B3.1 新建会话诞生链

- `/new` 不发任何网络请求：`create_new_session`（`app.rs:1428-1464`）只重置本地 UI（`session_id = None`、清 transcript/busy/agent 等），下一轮 prompt 懒创建。
- 发送：`send_prompt`（`app.rs:1998-2094`）起 `eureka-send` 线程 `send_prompt_worker`（`:3517-3572`）：
  - `known_sid` 空 → `agent == "eureka"` 走 `client.create_session(workspace_root)`，否则 `create_session_with_agent(&agent, workspace_root)`（`:3540-3550`）；
  - 成功拿到 `sid`（核 `ses_...`）→ `post_prompt_with_agent_model_and_variant(&sid, text, Some(&agent), Some((model_id,model_provider)), variant)`（`:3555-3561`）；
  - 结果 `SendOutcome::Ok { session_id, agent }`（或 `PostFailed` 仍带已创建 sid）→ `poll_send_prompt`（`:2100-2175`）写 `session_id`/`current_session` + `remember_local_session_workspace(&session_id, &inflight_workspace)` + `adopt_binding`（epoch + workspace 双锁校验后再落地，`:2123-2130`）。
- `client.create_session` 请求：`POST /api/session`，body 含 `location: {"directory": <当前 workspace_root>}`（`client.rs:787-797` + `attach_workspace_location` `:779-785`）；`parse_session_id` 取 `data.id` / `id`（`:970-976`）。
- 桥接收：`_handle_create_session`（`u0_http_bridge.py:9017-9041`）：读 `id/agent/model/location` → `create_session(...)`（adapter `u0_kernel_adapter.py:1915-1963`：仅 `location.directory` 非空 str 时注入核 create payload）；核 create 以 `_workspace_root_from_create_body`（`router.py:417-428`：`location.directory` 优先，其次 `metadata.workspace_root`）落 `metadata.workspace_root` 并回 kernel `ses_...` id；TUI 从响应解析得到该 id。核 `session.created` SSE 事件携带 `sessionID` + `info`（含 metadata/workspace_root 公开键：`execution.py:974 _PUBLIC_METADATA_KEYS` 含 `workspace_root`）。
- 因此：TUI 新建会话 = 桥→核 HTTP create（`location.directory`=TUI 当前 workspace）→ 核 `ses_...`；TUI 只把 id/ws 记在**进程内**本地索引。

### B3.2 是否会在 Cherry 目录留痕迹

- **TUI 进程自身：不会**。TUI 不写 `<workspace>/.eureka/sessions.index.db`，也不写 Cherry `agents.db`；无 sqlite/文件持久化会话逻辑（见 B2 落盘面）。TUI 创建的会话在 kernel 中带 `metadata.workspace_root`。
- **间接痕迹（需注意）**：若同一 kernel 上有 Cherry GUI 主进程在跑，其 GES tap 会观察核全局事件流：
  - `startKernelMirrorRegistration`（`EurekaAgentService.ts:12115-12147`）对 `session.created/updated` 调 `handleKernelMirrorBirthEvent`（`:11737-11794`）；
  - `sessionService.registerKernelMirrorSession`（`SessionService.ts:1952-2247`）会插入一条 Cherry 行（id = `session_${Date.now()}_...`，`:2139`）并（根 user 出生行）`upsertRootSession(workspaceKey, rootRow)` 写 `<workspace>/.eureka/sessions.index.db`（`:2202-2238`）；
  - **关键缺口**：出生事件载荷提取 `extractKernelMirrorPayload`（`EurekaAgentService.ts:11709-11734`）只取 `parentKernelSessionId/parentCherrySessionId/agent/title`，**不取 `info.metadata.workspace_root`**；`registerKernelMirrorSession` 在无父行时用 `accessiblePaths = ownerPaths ?? agentDefaultPaths`，其中 `ownerPaths = resolveFallbackSessionAccessiblePaths(agentId)` = 该 agent **最近更新的根会话的 accessible_paths**（`SessionService.ts:2111-2114`；`:923-946`），否则 agent 默认根。因此 TUI 在仓 B 新建的会话被 GUI 镜像登记时，`workspace_key` 可能被写成 GUI 侧的「最近活动会话仓」而非 kernel 的 B 仓 → 跨界面可见性/归属漂移。
  - 若 GUI 未运行 / GES tap 未收到 / 冷启动差集未跑：Cherry 侧无任何痕迹；该会话只在 kernel 中存在。

### B3.3 查看/打开 GUI 创建的会话（当前能力）

- 前提：共享核/桥时（浅隔离 shared），GUI 创建的会话在 kernel 里可见。TUI 能否看到取决于本地索引：
  - 启动水合 / `/sessions` 成功：`client.list_sessions(Some(workspace))` → 桥转发核 `GET /session?workspace_root=<当前仓>&limit=200` → 核 `_list_sessions_filtered` 按有效 workspace 返回（含 GUI 在共享 kernel 创建的会话）→ `merge_session_rows` 因 ws 匹配而纳入 → `merged_session_list` 列出 → `/switch <id>` `known_here=true` → `navigate_session` 按 kernel id 拉历史（`/api/session/{sid}/message`）可打开；发消息 `send_prompt` 复用 `session_id` 走 `POST /api/session/{sid}/prompt` 可继续。
  - SSE 实时：若 GUI 创建事件带 `workspace_root`（data/info/metadata 任一），`index_session` 直接入索引（`event_adapter.rs:951-1010`）；若事件稀疏/缺 ws 且无本地记录，则不显示（直到桥水合补齐）。
  - 水合失败且本地 SSE 索引无该条目：若 `view.sessions` 非空 → `/switch <id>` 走 `known_any && !known_here` → 「会话不存在（已返回 Home）」（`app.rs:1373-1382`）；若本地索引为空 → permissive，`navigate_session` 仍会按 id 开历史（若 kernel 有该会话可加载）。
  - 排序/展示限制：TUI 只展示前 200 条（bridge 默认 limit）、丢弃时间、按 id 排序；**不能显示 GUI 的 archived 历史行**（无 kernel id 的行在核列表根本不存在，且 TUI 无目录数据源）；**不能显示 Cherry 重命名标题**（核 title 为准；SSE `session.updated` 若有 title 会更新本地 title，但 `merge_session_rows` 规则是非空本地 title 不被桥覆盖——`app.rs:3471-3475`）。
  - TUI 不自动定时刷新，跨实例新会话需等 SSE 带 ws 或手动 `/sessions`（或重启）。

---

## B4. 依赖与构建

### B4.1 依赖（`Cargo.toml` / `Cargo.lock`）

- `modules/模块16_TUI终端面/Cargo.toml:17-23` 全部依赖：
  `crossterm = "0.29.0"`、`ratatui = "0.30.2"`、`serde = { version="1.0.229", features=["derive"] }`、`serde_json = "1.0.154"`、`unicode-width = "0.2.3"`、`ureq = "2"`。
- **无任何 sqlite/rusqlite/libsql/turso/diesel 依赖**；`Cargo.lock` 245 个包中匹配 `sql|rusq|libsql|sqlite|turso|diesel` 的包 = **[]**；`cc` 存在（传递依赖）、`libsqlite3-sys` 不存在、`windows-sys` 存在。
- 依赖缓存/工具链实测（只读）：
  - `rustc 1.99.1 (58cf8f9c3 2026-10-13)`，host `x86_64-pc-windows-msvc`；`cargo 1.99.1`（`rustc -vV` / `cargo --version`）。
  - `C:\Users\jopsa\.cargo\registry\cache` 与 `...\src` 中检索 `rusqlite/libsqlite3-sys/sqlite` 命中 **0**（新增依赖需联网拉取或 vendoring）。
  - `cl.exe` 不在 PATH；`C:\Windows\System32\sqlite3.dll` 不存在（存在 `winsqlite3.dll`，但非标准可链接 SQLite 库）；仓库中未发现 `sqlite3.lib` / `libsqlite3.a` 预编译件（仅有 Python/Node 的 libsql 包与 readmodel sqlite 数据文件）。
  - ⇒ 若选 rusqlite `bundled`：需引入 `rusqlite` + `libsqlite3-sys`（+ 其依赖）→ 在线获取 + `cc` 编译 SQLite C amalgamation（MSVC C 编译器需可用；本项目已能构建 MSVC Rust 目标，但 `cl` 未在当前 PATH，未实测）。若系统 sqlite 动态链接：无可用 `sqlite3.lib`，不可行。

### B4.2 现有产物与构建/测试命令

- Release 产物：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`，**2,888,192 字节，mtime `2026-12-17 02:43:56`**（另有 `eureka-tui.exe.prev_7m_pre` 2,550,272 字节，`2026-11-27 21:26:46`）；debug：`target/debug/eureka-tui.exe` 7,754,240 字节 `2026-12-16 18:34:14`。与变更档第六轮（`.trae/documents/20261217_模块16_TUI工程仓过滤与GUI初始仓传递.md:224-232`）一致。
- 构建命令（同变更档 `:229`）：`cargo build --release`（workdir = `modules/模块16_TUI终端面`），实测 `Finished release profile ... in 47.22s`。
- GUI 拉起路径：`EurekaTuiLauncher.ts:79-86` `TUI_BINARY_REL = modules/模块16_TUI终端面/target/release/eureka-tui.exe`（dev）；packaged → `process.resourcesPath/eureka-tui/eureka-tui.exe`（`:296-302`）；缺失时抛「先 cargo build --release」（`:423-427`）。
- 测试方式：`cargo test`（同 workdir），变更档记录 `594 passed; 0 failed; 1 ignored`（`:198/203/231`；1 ignored = `fc_perf_evidence_5k_50k`）。源码中无 `tests/` 目录，全部为内联 `#[cfg(test)] mod tests`；共 **595 个 `#[test]`**：
  - `app.rs` 132、`ui/layout.rs` 92、`bridge/event_adapter.rs` 62、`bridge/client.rs` 51、`ui/command.rs` 40、`ui/transcript.rs` 39、`surface/protocol.rs` 19、`ui/composer.rs` 19、`ui/modal.rs` 16、`decision/mode.rs` 15、`control/client.rs` 13、`ui/cluster_tree.rs` 12、`ui/markdown.rs` 9、`ui/cjk.rs` 8、`ui/theme.rs` 8、`ui/deep_link.rs` 8、`completion/tests.rs` 7、`ui/scroll.rs` 7、`workspace.rs` 6、`decision/reply.rs` 6、`surface/retarget.rs` 6、`completion/scan.rs` 4、`ui/palette.rs` 4、`completion/score.rs` 3、`decision/root_spawned.rs` 3、`surface/client.rs` 3、`surface/server.rs` 3。
  - 列表/工程仓相关现有测试（可作为回归基线）：`app.rs` `sessions_fetch_failure_keeps_local_index_nonblocking`(:4060)、`empty_session_list_is_not_fabricated`(:4093)、`merge_session_rows_dedupes_and_keeps_title`(:4111)、`merge_bridge_sessions_filters_strict_workspace`(:4177)、`merged_session_list_excludes_local_entries_without_workspace`(:4219)、`switch_unknown_session_returns_home`(:4436)、`initial_workspace_drives_status_cwd`(:6471)、`workspace_command_shows_switches_and_rejects_invalid`(:6483)、`hydrate_filters_by_workspace_and_discards_stale_results`(:6572)、`poll_send_prompt_records_local_session_workspace`(:6616)、`lazy_create_body_carries_location_directory`(:6646)、`switch_session_rejects_cross_repo_id_and_keeps_state`(:6673)、`switch_session_cross_repo_rejected_even_when_current_repo_has_zero_rows`(:6728)、`switch_session_allows_same_workspace_id`(:6756)、`set_workspace_invalidates_inflight_send_and_discards_old_workspace_outcome`(:6770)、`remember_local_session_workspace_uses_creation_workspace_not_current`(:6838)；`client.rs` `parse_session_id_handles_both_shapes`(:2155)、`create_session_body_*`(:2166/2195/2204)、`create_session_bodies_carry_location_when_workspace_known`(:2646)、`session_list_path_appends_encoded_workspace_only_when_provided`(:2676)、`parse_sessions_reads_workspace_root_from_row_info_and_metadata`(:2690)、`parse_sessions_handles_wrapped_and_bare_shapes`(:2708)、`parse_sessions_data_sessions_with_timestamps_red_first`(:2722)；`event_adapter.rs` `index_session_extracts_workspace_root_and_preserves_it_on_update`(:2906)、`rebuild_cluster_filters_by_current_workspace_strictly`(:2954)；`workspace.rs` 6 例（`:90-172`）；`command.rs` `dispatch_workspace_command`(:622)、`dispatch_session_management_commands`(:653)。

---

## B5. 最小接入方案评估

### B5.0 现状口径与已发现的根本不一致（先摆事实）

1. **数据源不同**：
   - GUI 侧栏唯一列表源 = 每 workspace 的 `<workspaceKey>/.eureka/sessions.index.db` 表 `root_sessions`（`workspaceSessionDirectory.ts:1-16, 76-101`）；查询 `listRootSessions`（`:562-599`）：`WHERE workspace_key = ? AND deleted = 0 AND parent_session_id IS NULL AND source = 'user'`，`ORDER BY COALESCE(sort_order,0) ASC, created_at DESC, id DESC`，`LIMIT ? OFFSET ?`（1..200，默认 20，`:72-73, 509-515`）。行含 `id`（Cherry `session_...`）、`agent_session_id`（kernel `ses_...` 或 NULL）、`content_state`（`'available'` / `'archived'`）、`name`（显示标题）、`sort_order`、`created_at/updated_at`、`workspace_key`、`parent_session_id`、`source`。archived 行在目录里仍返回（`SessionService.ts:774-807` 保留 `content_state`；`Sessions.tsx:654-657` archived 不可打开）。GUI 打开内容用 `agent_session_id` 反查 kernel（`SessionService.ts:438-468`, `EurekaAgentService.ts:8097` 注释）；Cherry id 用于本地行/重命名/删除/排序。
   - TUI 侧唯一列表源 = 桥代理的核 `GET /session`（+ 本地 SSE 索引）；核行 id 是 `ses_...`、无 archived、无 `sort_order`、无 Cherry id/name（有 title）、且**包含子/治理/委派/fork 全量会话**（无 parent 过滤），只取最多 200 条、TUI 再按 id 排序、丢时间。→ 与 GUI **不可能幂等**。
2. **实例作用域路径与人类裁决冲突（关键）**：
   - `workspaceSessionDirectory.ts:138-157`：`instanceDirectoryScope()`：`EUREKA_INSTANCE_TAG` 非空且 != `dev-default` → `tag`；否则 `EUREKA_SPECTRUM_OFFSET` 非空且 != 0 且纯数字 → `offset-<N>`；否则 `''`。`workspaceEurekaDir`：scope 非空 → `<workspaceKey>/.eureka/instances/<scope>/sessions.index.db`，否则 `<workspaceKey>/.eureka/sessions.index.db`。变更档 `.trae/documents/20261129_模块0_隔离实例会话目录落点.md` 确认这是为 full 隔离实例引入的。
   - 但当前 **浅隔离多开 `dev-<offset>`（shared，非 SI）也满足非默认 tag/offset** → 各自写 `<ws>/.eureka/instances/dev-<N>/sessions.index.db`；`docs`（`workspaceSessionDirectory.test.ts:548,585-606` 的用例命名）也按此。**与人类裁决「浅隔离 GUI 实例（default、多开 dev-<offset>）看到同一会话集合，只有深隔离 SI 完全隔离」直接冲突**——需先改作用域判定（仅 SI/深隔离才分作用域，浅多开统一回 `<ws>/.eureka/sessions.index.db`）。这本身是架构分叉（且影响现有 dev-<N> 存量数据落点），按 §4.11 应人类裁决后再实施，不在本叶自裁。
   - SI 判定：`EUREKA_SELF_ITERATION=1` + `self-iteration-<offset>` tag（`portSpectrum.ts:86-108`；`start_dev.py:1487-1504, 3451-3454, 5560`；SI 强制 `EUREKA_ISOLATION=full`，`start_dev.py:5770-5781`）；SI 走独立核/桥端口 + 四 XDG 根 + `EUREKA_BRIDGE_ANCHORS_DIR`（`start_dev.py:3554-3620`）。full 隔离（非 SI 的 `EUREKA_ISOLATION=full`，如 dev-100/268）也有独立核/桥端口（`start_dev.py:3464-3469, 3513-3517`）——是否也保持目录隔离、或只有 SI 隔离，同属需人类确认的口径（当前 full 与 SI 都因 tag/offset 被判非默认而隔离目录）。
3. **跨界面 UI 运行依赖**：`root_sessions` 的唯一写者是 Cherry 主进程（`SessionService.createSession/updateSession/tombstone/syncRootSessionToDirectory/registerKernelMirrorSession` 等）。TUI 进程不写该 DB。若 GUI 主进程不在场（纯 TUI/无 GUI），TUI 新建会话不会进目录；反向地，TUI 的「重建/刷新」依赖 GUI 或在桥侧补路径。
4. **id 映射**：目录行 `id`（`session_...`）与 `agent_session_id`（`ses_...`）双 id；TUI 现有一切业务按 `ses_...` 走桥/核。接入目录时必须明确：展示/识别主键用 Cherry id 还是 kernel id；打开/发消息/历史必须用 `agent_session_id`（不存在 → archived，不可打开），重命名/删除/排序（若 TUI 后续支持）必须用 Cherry id。TUI 目前没有重命名/删除/排序命令（`command.rs:223-288` canonical 表只有 `/help /quit /clear /mode /retarget /new /sessions /switch /fork /compact /theme /think /agent /workspace`）。
5. **TUI 拿不到隔离模式**：`EurekaTuiLauncher.ts:88-128` 消毒删除了 `EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG` / `EUREKA_SELF_ITERATION` / `EUREKA_ISOLATION` / `EUREKA_BRIDGE_*` / `XDG_*` 等；之后若 `control` 存在则注入 `EUREKA_CONTROL_BASE_URL` / `EUREKA_CONTROL_TOKEN` / `EUREKA_INSTANCE_TAG = control.instanceTag` / `EUREKA_CONTROL_DESCRIPTOR_PATH`（`:244-250`）。因此 TUI 只知道 `EUREKA_INSTANCE_TAG`（可区分 `dev-default`/`dev-N`/`self-iteration-N`？`instanceTag()` 返回 `self-iteration-<offset>` 或 `dev-N` 或 `dev-default`，见 `portSpectrum.ts:102-108`），但不知道 `EUREKA_ISOLATION`，也没有 offset 数值（除非从 tag 解析）；`TUI_SANITIZE_ENV_KEYS` 里也没有 `EUREKA_TUI_WORKSPACE_ROOT` 之外的新目录口径 env。
6. **桥进程的实例归属**：浅隔离 shared 模式下全机共享一个桥进程（`start_dev.py:3488-3517`：shared 桥钉 base 8770、不随 offset；全机 1 桥），桥进程 env 只有**拉起它的那个**实例的 tag/offset；它无法凭自身 env 为每个 `dev-<N>` 推导各自 scope 目录。full/SI 下桥为本实例独占（`EUREKA_ISOLATION=full` → `ports['bridge'] = _rp.base('bridge')` + dedicated standalone；`start_dev.py:3513-3517`；`_resolve_instance_tag` `u0_http_bridge.py:13678-13692`），此时桥 env 的 tag 与 GUI 一致，可推导 scope。
7. **桥是 Python，自带 stdlib `sqlite3`**（`u0_http_bridge.py` 为 Python HTTP 服务，无新增依赖即可只读 SQLite）；而 TUI 是 Rust，目前无 sqlite 依赖（B4）。

### B5.1 选项 (a)：TUI 直接只读共享 `<workspace>/.eureka/sessions.index.db`

- 路径：默认 `workspace_root/.eureka/sessions.index.db`；若保留 SI/实例作用域则需 `<workspace_root>/.eureka/instances/<scope>/sessions.index.db`，TUI 只能从 `EUREKA_INSTANCE_TAG` 按 `instanceDirectoryScope` 规则推导（当前 TUI 有 `EUREKA_INSTANCE_TAG` 但需确认 `control.instanceTag` 在最外层单开/默认与打包路径下必注入；`resolveControlEnv` 可返回 null：`EurekaTuiLauncher.ts:318-335`）。
- 只读连接注意：DB 以 `PRAGMA journal_mode=WAL` + `busy_timeout=5000` 打开（`workspaceSessionDirectory.ts:218-219`）；Rust 侧需要 `mode=ro`（URI）与 busy_timeout，且不能触发建表/迁移/写 `-shm`；Windows 下 WAL 只读要求对 `-wal/-shm` 的读权限与目录可访问性（若目录/文件权限受限或 `-shm` 不存在时可能失败）— 需在实现前做本机只读连接验证（本轮未写/未试）。
- 查询口径需逐字对齐：root user 过滤 + deleted=0 + parent_session_id IS NULL + source='user' + `ORDER BY COALESCE(sort_order,0) ASC, created_at DESC, id DESC`；含 archived 行；显示 `name`（空则回退）；映射 `agent_session_id` 给打开/发消息；`id` 保留作 Cherry 主键。
- 本地 SSE 合并规则：需新定义（建议：目录行为权威展示行；仅当本地 SSE/kernel 条目属于当前 workspace 且目录暂无对应 `agent_session_id` 时作为「暂定会话」展示，待镜像落目录后由目录接管；须处理 Cherry id ↔ kernel id 双向去重；archived 不合并自 kernel 行）。这会改变现有 `merge_session_rows` 的「以 id=kernel id 为主」的模型。
- 代价：
  - 需新增 Rust SQLite 依赖（rusqlite/libsqlite3-sys；当前无缓存、需联网；`bundled` 需 C 编译链；二进制体积增大；`cargo build --release` 需重验证；替代：手写 FFI 调 `winsqlite3.dll` 风险高/非标准，或 TUI 调外部进程（慢、脆弱），不推荐）。
  - 路径作用域/版本 schema 逻辑在 TS/Python/Rust 三处重复（存在漂移风险）；目录 schema 变更需三端同步。
  - 与 GUI 写并发：SQLite WAL 只读应可并发，但需验证 Windows 锁行为与 `database is locked` 降级（fail-visible，不可把失败当空表）。
- 耦合度：**低**（无新 HTTP 契约，TUI 直读）；一致性：**高**（同一 DB，但需先统一浅隔离 scope 路径）；实时性：**请求时读**（/sessions、启动水合、/workspace 后；无推送；SSE 更新不变）；实现面：中（Rust 新依赖 + SQL + 合并规则 + 测试）；风险：中高（依赖/构建链/Windows WAL/scope 口径/双 id 映射/无 GUI 时目录不更新）。

### B5.2 选项 (b)：经桥新增统一列表端点（桥读目录，add-only）

- 形态：`GET /api/session/catalog?workspace_root=<abs path>[&scope=...]`（或给 `GET /api/session` 加可选参数，如 `catalog=1`/`source=catalog`；纯 add-only，无参行为逐字不变）。桥用 Python stdlib `sqlite3` 以 `file:...?mode=ro` + `busy_timeout` 只读 `root_sessions`，返回与 GUI 同口径字段：`id`（Cherry id）、`agent_session_id`（kernel id，可空）、`name`/`title`、`content_state`、`sort_order`、`created_at`、`updated_at`、`parent_session_id`、`workspace_key`（另可带 `source`/`deleted` 过滤后结果）；错误 fail-loud（目录缺失/不可读/坏 schema → typed 5xx/404，不冒充空表）；**不写 DB**。
- 桥如何拿路径：
  - 统一浅隔离后（人类裁决项）：共享桥读 `<workspace_root>/.eureka/sessions.index.db`（无需实例 scope；桥的「谁拉起」不再重要）；
  - SI/full 独占桥：桥有自身 `EUREKA_INSTANCE_TAG` / `EUREKA_SPECTRUM_OFFSET` / `EUREKA_SELF_ITERATION`（`start_dev.py:3451-3469`），按 `instanceDirectoryScope` 同口径读 `<workspace_root>/.eureka/instances/<tag>/sessions.index.db`，或由 TUI 显式传 `scope`（TUI 有 `EUREKA_INSTANCE_TAG`），桥只做路径合法性校验（禁止 `..`/绝对注入）。须明确 SI 与浅隔离各自目录口径，避免桥/TS 双实现漂移。
  - 注意：若保留 dev-<offset> 实例目录隔离（不采纳裁决统一），共享桥无法凭自身 env 定位各实例目录 → 必须 TUI 传 `instance_tag`/请求头，或拒绝该组合；这是与裁决一致的推进方向（先统一浅隔离目录）。
- id 映射暴露：目录行同时返回 Cherry id 与 kernel id（`agent_session_id`）。TUI 规则：展示行身份 = 目录行；打开/发消息/拉历史用 `agent_session_id`（空/archived → 不可打开，仅展示归档态）；`switch` 判定对当前仓目录行同样按 kernel id 或 Cherry id 接受（需要明确 `/switch <id>` 接受哪种；当前 TUI 只按 kernel id）。重命名/删除/排序若后续支持，走 Cherry id + 既有 Cherry API/或新增桥代理（本轮不在范围）。
- 实时性/合并：`/sessions`、启动水合、`/workspace` 切换时调 catalog；SSE `session.created/updated` 继续用于本地即时索引与实时更新；需定义合并优先级（目录为权威根列表；本地 SSE 仅补「目录尚未登记的新会话」，或在 GUI 不运行时作为临时集合）。TUI 新建会话仍按 B3.1 懒创建；其行在 GUI mirror 登记前不在目录——需决定临时展示规则（见 B5.4）。
- 耦合度：**中**（桥新增一个只读契约 + 目录 schema 知识；TUI 走 HTTP 无新 Rust 依赖）；一致性：**高**（同 DB 同查询口径；唯一列表源仍是目录）；实时性：**请求时 + SSE**；实现面：中（桥 Python + TUI client/parse/merge/UI；无需 C 工具链）；风险：中（桥/TS 路径/scope 双实现；GUI 不在场时目录不更新；桥成为 Cherry 目录的第二读者需版本对齐；SI 路径参数校验）。
- 附带最小必改（作为 (b) 的配套，非替代）：
  - 修 `EurekaAgentService.extractKernelMirrorPayload` / `registerKernelMirrorSession`：把核事件/`GET /session` 的 `info.metadata.workspace_root` 作为镜像行 workspace 依据（优先 kernel workspace_root，而非 `resolveFallbackSessionAccessiblePaths`），否则 TUI 新建/他端新建会话进目录时 `workspace_key` 可能错仓（`EurekaAgentService.ts:11709-11734`；`SessionService.ts:2092-2115`）。
  - 统一浅隔离目录作用域（`workspaceSessionDirectory.ts:138-157`）：移除对浅多开 `dev-<N>` 的 `instances/<scope>` 分叉（保留 SI / 深隔离分叉），与裁决「default、多开 dev-<offset> 同集合」对齐；涉架构口径 + 存量数据迁移（`instances/dev-*` 下已有行如何合并/保留），应人类裁决并走留痕。

### B5.3 选项 (c)：其他更小耦合方案

- **(c1) TUI 直调 Cherry 主进程 API server**（`http://127.0.0.1:<api>/v1/agents/eureka/sessions?workspaceKey=...`）：Cherry 侧已实现目录列表（含 archived/sort_order/id 映射、分页）；TUI 只需新增 HTTP 调用与 env 注入（当前 launcher 消毒掉 `EUREKA_API_PORT`，需在 `buildTuiSpawnEnv` 额外注入本实例 API base，如 `EUREKA_TUI_API_BASE_URL`）。耦合：依赖 Cherry API server 契约/鉴权（本轮未核实鉴权与 paging 参数细节）+ launcher 改动；实时性请求式；仅 GUI 运行时可用（与 (b) 同源依赖 GUI 存活）。一致性最高（直接消费 GUI 同一服务）。风险：Cherry API 变更直穿 TUI；SI 需注入私有 API 口。
- **(c2) TUI 继续读核全量 + GUI/桥 reconciliation 补登目录**：只解决「目录补齐」（TUI 新建会话最终被 GUI 登记），**不解决** archived 历史行/排序/标题/TUI 无 GUI 场景，仍需目录数据源；只能作为 (a)/(b) 的补丁，不能单独满足「同一会话集合/标题状态排序归档语义」。
- **(c3) 反向统一（GUI 改读核列表 + 目录补 archived）**：改 GUI 列表语义（现以目录为唯一源，含 sort_order/archived/重命名）→ 影响面极大、与既有多次修复冲突；不推荐。

### B5.4 对比与推荐（含需人类裁决的架构分叉）

| 维度 | (a) TUI 直读 SQLite | (b) 桥 catalog 端点 | (c1) TUI 调 Cherry API |
|---|---|---|---|
| 新依赖/构建 | 新增 rusqlite + C 构建（无缓存） | 无（Python stdlib sqlite3） | 无（ureq 已有） |
| 单一真相源 | 同一 DB（逻辑 Rust 重写） | 同一 DB（桥逻辑，TUI 薄） | Cherry 服务（逻辑复用） |
| id 映射 | Rust 侧组合 | 端点显式返回双 id | API 响应已含 |
| 浅隔离统一 scope 前置 | 需要 | 需要（共享桥读默认路径时更依赖统一） | 取决于 API 侧目录路径（同需统一） |
| GUI 不在场语义 | 目录可能为空/旧 → 需合并本地 SSE | 同左 → 需合并本地 SSE | 服务不存在 → 需降级 |
| 实时性 | 请求时读 | 请求时 + SSE | 请求时 + SSE |
| 耦合/风险 | TUI↔目录 schema；Windows WAL；Rust 新依赖 | 桥↔Cherry 目录 schema；scope 校验 | TUI↔Cherry API/鉴权/env |

- **推荐（若人类选择「统一列表源 = workspace 目录」路线）**：**(b) 桥 add-only catalog 端点 + TUI 目录权威/本地 SSE 暂定合并 + 修镜像登记 workspace_root 来源 + 统一浅隔离目录作用域**。理由：零 Rust 新依赖、利用桥 Python 既有 sqlite3；TUI HTTP 接入面小；目录仍是唯一列表源与 GUI 同口径；配套修镜像登记后 TUI 新建会话能正确落入同一目录；SI 独占桥天然隔离。
- **(a) 作为备选**：若人类不接受桥新增目录契约（保持桥纯核代理），则 (a) 可行但成本/风险更高（新增 Rust sqlite + C 工具链 + Windows WAL 只读验证 + 三端 schema 漂移）；须先接受构建链新增。
- **以下属需人类裁决的架构分叉（本叶不自裁）**：
  1. **浅隔离磁盘目录是否统一**：是否将 `dev-<offset>`（非 SI）的 `root_sessions` 落点从 `.eureka/instances/<scope>/` 收回默认 `.eureka/sessions.index.db`（仅 SI/深隔离保留 `instances/self-iteration-*`）？以及对现有 `instances/dev-*` 存量目录行的处置（迁移/弃用/只读保留）。这是「多开见同一集合」的必要前提，且推翻 2026-11-29 BP-2 落点（非无条件回退——需保留 full/SI 隔离）。
  2. **full 隔离（非 SI，`EUREKA_ISOLATION=full`）算浅还是深**：人类裁决只点名 SI 完全隔离；full 多开（dev-100/268 等）目录是否也属「浅隔离共享」需明确。
  3. **无 GUI 主进程时的 TUI 会话集合语义**：目录由 Cherry 主进程单写；GUI 不在场时，TUI 是 (i) 退回核 `GET /session` 视图（与 GUI 在有 GUI 时不一致）还是 (ii) 拒绝/空列表，还是 (iii) 由 TUI/桥补写目录（需新写权限与写路径，超出只读/单写现状）？另：TUI 新建会话到其进入目录之间的「暂定行」是否显示。
  4. **TUI 展示集合范围**：仅显示目录根行（与 GUI 侧栏同集合，子/治理/fork 进集群树另论）还是保留核全量（含子/治理/委派）在 `/sessions` 列表？「同一会话集合」按人类裁决应取目录根行口径（archived 亦展示、不可打开）。
  5. **标题/归档/排序口径**：TUI 是否显示 archived 标记/不可打开、并按 `sort_order ASC, created_at DESC, id DESC` 排序（现 TUI 按 id 排序、无时间/归档）。本项可由主线程按裁决「标题状态排序归档语义幂等」直接对齐，不属分叉。

---

## B6. TUI 侧改动文件清单与需要新增/调整的 Rust 测试（只读盘点，不实现）

### B6.1 预计改动文件（TUI 侧；具体落点取决于 B5 选型）

- `modules/模块16_TUI终端面/src/bridge/client.rs`
  - 若 (b)：新增 catalog 请求 + `parse_catalog`（双 id/archived/sort/name）；保留 `list_sessions` 既有测试；catalog 解析容错与错误分类。
  - 若 (a)：仅增类型/无 HTTP（SQL 层另起模块）。
- `modules/模块16_TUI终端面/src/workspace.rs`（仅 (a)）：scope 路径派生 helper（`instanceDirectoryScope` 对齐：仅 SI/深隔离 scope；`dev-default`/浅 `dev-N` 用默认路径）+ 归一化/校验；纯函数可单测。
- `modules/模块16_TUI终端面/src/app.rs`
  - 列表/水合改从 catalog（或本地 DB）拉取；`merge_session_rows` / `merged_session_list` 改为目录权威 + 本地 SSE 暂定合并；排序按 `sort_order ASC, created_at DESC, id DESC`；保留时间字段；archived 行展示但 `/switch` 拒绝打开并提示；kernel id（`agent_session_id`）与 Cherry id 双 id 处理；`/sessions` 展示 archived/标题；`/workspace` 切换后重查目录；stale hydrate 丢弃保持。
  - `switch_session` 的 `known_here`/`known_elsewhere` 需按目录行 + 暂定行统一判定。
  - `send_prompt` 懒创建成功后本地暂定行与目录行去重（新行以 kernel id 记，待目录登记后合并）。
- `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`
  - SSE `session.created/updated` 与目录行合并/去重策略；`rebuild_cluster` 视图过滤与根/子关系口径；archived 行不参与可切换集合；可能需要保留 kernel id → Cherry id 映射（若事件带 Cherry id 则关联）。
- `modules/模块16_TUI终端面/src/ui/layout.rs` / `src/ui/cluster_tree.rs`
  - 列表/侧栏展示 archived 标记、排序输入（`sessions_list` 顺序）；如有「目录根行」口径调整 cluster 根过滤；`ViewState` 可能需要扩展字段（如 `catalog_id`/`archived`/标题来源）并保持 `Default`/测试夹具更新。
- `modules/模块16_TUI终端面/src/ui/command.rs`
  - 预计无需改 canonical 表（`/sessions`、`/switch` 已存在）；如需新命令（如归档展示/刷新）再登记；`dispatch_workspace_command` 既有测试保持。
- `modules/模块16_TUI终端面/Cargo.toml` / `Cargo.lock`（仅 (a)）：新增 `rusqlite`（bundled）→ 需重锁 lockfile 并重建 release。
- 参考（非 TUI，视选型/裁决另派）：
  - `modules/模块0_核适配层/u0_http_bridge.py`（(b) catalog 端点 + 单测）+ 对应 `test_u0_session_catalog*.py`；
  - `cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionDirectory.ts`（浅隔离 scope 统一，若人类裁决）+ 既有 `workspaceSessionDirectory.test.ts`；
  - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` / `SessionService.ts`（镜像登记 workspace_root 来源修复）+ 单测；
  - `cherry-studio-v1.9/src/main/services/EurekaTuiLauncher.ts`（仅当需要新增 env，如 scope/API base）。

### B6.2 需要新增/调整的 Rust 测试（建议清单，最小覆盖）

- 解析/传输（`bridge/client.rs` 的 `mod tests`）：
  - catalog 响应解析：`data.catalog`/数组/`info` 包装、双 id（`id` 与 `agent_session_id`）、`content_state='archived'` 且 kernel id 空、`sort_order`/`created_at` 保真、缺字段不伪造、坏 payload 分类错误；
  - workspace 过滤参数仍仅非空时附加（既有 `session_list_path_*` 保持）；
  - 反事实（红先证）：archived 行的 kernel id 空时不得被当成可打开 sid；同仓过滤缺失/空/异仓。
- 合并/排序/身份（`app.rs` 的 `mod tests`）：
  - 目录行优先于本地 SSE 行（标题/归档/顺序）；本地暂定行（新建未入目录）同仓显示且不与目录行重复；
  - 排序：`sort_order ASC, created_at DESC, id DESC`（构造乱序输入断言输出顺序）；
  - archived 行：`merged_session_list`/列表展示存在，`/switch` 拒绝并给出归档不可打开提示（不得 navigate/不得清状态）；
  - `/workspace` 切换：重查目录、旧仓 in-flight hydration 丢弃（扩展既有 `hydrate_filters_by_workspace_and_discards_stale_results`）；
  - 双 id：`/switch` 接受当前仓 kernel id；发消息/历史使用 `agent_session_id`（断言请求 URL 用 kernel id 而非 Cherry id）。
- 引用/索引（`bridge/event_adapter.rs` 的 `mod tests`）：
  - SSE `session.created/updated` 与目录行的合并/去重（含缺 workspace_root 时不跨仓、目录登记后由目录接管）；archived 行不进入可切换索引；
  - `rebuild_cluster` 过滤（扩展既有 `rebuild_cluster_filters_by_current_workspace_strictly`）。
- 路径/作用域（`workspace.rs` 的 `mod tests`，仅 (a)）：
  - 默认/浅 `dev-N` 均解析默认 `.eureka/sessions.index.db`；SI `self-iteration-*` 解析 `.eureka/instances/self-iteration-*/sessions.index.db`；非法 tag 拒绝（路径穿越）。
- 命令/展示（`ui/command.rs` / `ui/layout.rs`）：
  - 既有 `/workspace`、`/sessions`、`/switch` 测试保持；新增 archived 标记渲染/label 断言（列表与侧栏）。
- 回归基线：`cargo test`（workdir=`modules/模块16_TUI终端面`）保持全绿（当前文档记录 `594 passed; 0 failed; 1 ignored`）；改动后重跑并重出 `cargo build --release`（GUI dev 拉起用 `target/release/eureka-tui.exe`，注意变更档第六轮教训：二进制 mtime 必须晚于源码）。
- 注：若 (b) 同时加桥端点，桥侧 Python 单测（同 `test_u0_session_list_workspace_root.py` 风格：目录缺失/不可读/archived/排序/只读不写/workspace_root 与 scope 路径）需独立列出；本轮未实现、未跑任何测试（只读边界）。

---

## 未闭合 / 待人类或主线程裁决

1. 浅隔离目录作用域统一（`dev-<N>` 是否回默认 `.eureka/sessions.index.db`；`EUREKA_ISOLATION=full` 非 SI 的口径；存量 `instances/dev-*` 数据处置）——架构分叉，B5 已列事实，未自裁。
2. 无 GUI 主进程时 TUI 会话集合语义 + TUI 新建会话入目录前暂定展示规则。
3. TUI 列表是否严格对齐目录根行集合（含 archived、排序、标题）以达「完全幂等」；以及 `/switch` 对 Cherry id 的接受口径。
4. 桥 catalog（b）vs TUI 直读（a）的最终选型；本叶推荐 (b) + 配套镜像修复（理由见 B5.4），但属接入架构取舍。
5. 本叶未做真实运行/构建/测试验证；以上代码行为均来自源码与变更档的只读复验，运行期生效需主线程/人类活测确认（共享核/桥/实例本轮一律未动）。
