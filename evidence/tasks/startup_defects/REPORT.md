# 启动面剩余缺陷收敛报告（D1–D8）

> 中层语义层收口 · 2026-11-21 · 上游 = `test_reports/dev_chain_audit/leaf1_start_dev.md` + `test_reports/guardian_audit/G2_report.md`。
> 生产栈（全程未动）：root 19740 / kernel guardian 9864 / 核 33908(23336) / bridge standalone 22560 / 桥 23496(8770) / HSG 18164(8779) / vite 33348(5251) / electron 39156(23411)。`EUREKA_ISOLATION=shared`。
> 不变约束：不碰 `public/`、cherry `port_spectrum.json`/`portSpectrum.ts`；禁按名杀（含新代码）；脚本 timeout ≤120s；资源门 avail ≥6144MB。

## 0. 结论一览

| id | 缺陷 | 状态 | 一句话 |
|---|---|---|---|
| D1 | `--scope=all` 按名全局杀 | **DONE** | 删除 `/IM` 按名杀；`all` = 兼容别名（语义=instance）+ 迁移提示 |
| D2 | `--no-kill` 语义退化 | **DONE** | 钉死「默认不清场」；`--no-kill` = 已废弃空操作；docstring/help/行为一致 |
| D3 | 核复用身份校验不完整 | **DONE** | 复用前校验 `session/server.py` + `--port` + `--db`；不符/不可判 → fail-loud |
| D4 | `runtime_ports` last-wins 合并 | **DONE** | 无 env 时按 tag 精确读单文件；env/path 显式覆盖保留 |
| D5 | `--status` pid 不跟踪 respawn | **DONE** | kernel/bridge.pid = 实时端口 owner；快照降级 `spawn_pid` |
| D6 | `--stop` 假停 + 旧 state 无条件删 | **DONE** | 无 state 核对「投影 pid==端口 owner」，不一致 `stop_refused`；活 pid 旧 state 拒删 |
| D7 | f34_hang_guard 是否纳入新看护 | **呈裁** | 端点已可达，但 API 面 404 + terminate 语义断层 = 架构取舍（A/B/C） |
| D8 | OS 层自启 | **方案（未执行）** | 登录触发单发检查器方案；本波零注册 |

## 1. 执行台账（叶 + task_id 逐字）

| 叶 | 任务 | subagent_type | actual_agent_id（逐字） | 产物 | 状态 |
|---|---|---|---|---|---|
| 叶-A | D1/D2/D3/D5/D6（`start_dev.py` 单写者） | general | `ses_e03ad3209ffeftMPrnPmaSJSQu` | `tests/test_start_dev_startup_defects.py`（20 例） | 已闭合 |
| 叶-B | D4（`runtime_ports.py` 单写者） | general | `ses_e03ad0ffeffeQ1SviuLC2yA0yt` | `tests/test_runtime_ports_tag_scoped.py`（6 例） | 已闭合 |
| 叶-C | D7 评估 + D8 方案（只读） | general | `ses_e03acee51ffek1FCgZl3Pfx4N1` | `test_reports/startup_defects/leafC_d7_d8.md` | 已闭合 |

- 三叶均无向下委派；组级写面隔离：`start_dev.py` 仅叶-A、`runtime_ports.py` 仅叶-B、测试文件互不重叠。
- 资源：三叶均离网单测、无 spawn；未触碰生产栈。

## 2. 环境与验收方式（诚实边界）

- **avail = 8870MB**。单 full 实例 ≈3.7GB → spawn 后 ≈5.1GB < 6144MB 运行期硬门（AGENTS §4.16-2），**故未起 full 栈做端到端活测**（若强起会触发资源护栏，属违规）。两 full 更需 ≥15GB，不满足。
- 替代验收（均已独立复核）：
  1. 通道 A 单测（离网、无 spawn、无真实端口）——D1–D6 全量；
  2. **真实 OS 只读对账**——D3 谓词对生产核 33908 的**真实 cmdline**接受/拒绝正确；D5 `_listen_owner_pid` 对 23336/8770 实读 33908/23496；D6 对真实端口 owner 判 `stop_refused`；
  3. **真实 OS respawn 模拟**（socket 级，真实 PID，精确清理）——验证「respawn 后 status 显示新 pid」，证据 `evidence_d5_respawn.json`（PASS）。
- 生产栈收尾复核：8 个 PID 全 ALIVE，5 个端口 owner 未变。

## 3. 逐项

### D1｜`--scope=all` 按名全局杀 — DONE
- **缺陷**：`cleanup()` 内 `if scope=='all': taskkill /F /IM node.exe|electron.exe`（原 ~589-596），跨支线误杀面（AGENTS §4.15 明令禁按名）。
- **修法**：删除 `/IM` 段；`scope='all'` 保留为兼容别名（等价 `instance`：仅按本实例端口 owner 精确清理），传旧值打印迁移提示。
- **file:line**：`start_dev.py:586`（`ALL_SCOPE_DEPRECATION`）、`:591-596`（`emit_scope_all_deprecation`）、`:599-609`（`cleanup` 无 `/IM`）；docstring `:8-9/23/28`；help `:3282-3285`；main 提示 `:3326-3327`。
- **红先证**：改前 `test_d1_cleanup_scope_all_never_kills_by_image` 命中 `/IM` → RED；改后 GREEN。全仓 grep `start_dev.py` 内 `/IM` = **0**。
- **验收**：`cleanup([], scope='all')` 无 `/IM` 调用 + 有迁移提示；`instance` 仍按端口 owner `/PID` 精确杀（`test_d1_cleanup_instance_scope_still_kills_exact_port_owner`）。

### D2｜`--no-kill` 语义退化 — DONE
- **缺陷**：默认已不清场，`--no-kill` 近乎空操作；docstring（原 :8）/help（原 :3047-3050）/实际行为三处漂移。
- **修法**：单一语义「默认不清场」；`--no-kill` = 已废弃别名（空操作，仅打印弃用提示）；删除原 `if args.no_kill and not (force or replace)` 特殊分支。
- **file:line**：`start_dev.py:3260-3262`（`NO_KILL_DEPRECATION`）、`:3265-3272`（`emit_no_kill_deprecation`）、`:3279-3281`（help「已废弃：默认即不清场」）、`:3324-3325`（main 提示）；docstring `:8`。
- **红先证**：改前 `build_arg_parser` 不存在 / help 无「已废弃」→ RED；改后 `test_d2_*` 4 例 GREEN。
- **验收**：help 文本含「已废弃」「默认即不清场」；`args.no_kill and not` 不再出现于源码（无行为特殊分支）。

### D3｜核复用身份校验 — DONE
- **缺陷**：复用判据仅「口 LISTEN + `/healthz` 2xx」，可复用别工程/别 worktree 的核。
- **修法**：复用前 `_kernel_identity_ok()`：psutil 读 owner cmdline，要求含 `模块i_EurekaProkaryon/session/server.py` ∧ `--port <port>` ∧ `--db` 归一化等于传入 `truth_db`；不符或不可判定 → `ProkaryonStartError`（fail-loud，不盲目复用）。
- **file:line**：`start_dev.py:1461`（`_norm_path`）、`:1466`（`_arg_after`）、`:1476`（`_process_cmdline`）、`:1488-1510`（`_kernel_identity_ok`）、`:1513`（签名加 `cmdline_fn`）、`:1554-1561`（复用前校验）。
- **红先证**：改前 `TypeError: unexpected kw cmdline_fn` / 无身份校验 → RED；改后 6 例 GREEN。
- **真机兼容复核**（只读）：生产核 33908 cmdline = `...\模块i_EurekaProkaryon\session\server.py --host 127.0.0.1 --port 23336 --db ...\data\truth_eureka.db` → `_kernel_identity_ok(33908,23336,该db)=True`；换 foreign db / foreign port → `False`。`PROKARYON_DEFAULT_TRUTH_DB`（`:106`）与真机 db 一致 ⇒ 正常复用不误伤。

### D4｜`runtime_ports` last-wins 合并 — DONE
- **缺陷**：无 `EUREKA_RUNTIME_PORTS_FILE` 时 `glob(runtime_ports*.json)` 全合并、last-wins。
- **修法**：`_runtime_files()` 改为**单文件**语义（env 显式文件 或 本 tag 投影）；`load_runtime()` 增加 `path` 显式参数（优先级 path > env > tag）；文件缺失返回空、不回退他实例。
- **file:line**：`test_reports/lib/runtime_ports.py:99-108`（`_runtime_files`）、`:111-131`（`load_runtime`）；docstring `:12-16`。
- **红先证**：改前 `test_default_reads_only_own_tag_not_last_wins` 读到 dev-91/api=2（last-wins）→ RED；改后 `6 passed`。
- **验收**：本 tag 投影优先；env 显式文件覆盖；`load_runtime(path=...)` 显式读；`instance` 过滤语义不变。`start_dev.py` 只用 `_rp.base()/instance_tag()/offset()`，不调 `load_runtime`（已核实），不受影响。

### D5｜`--status` pid 跟踪 respawn — DONE
- **缺陷**：`--status` 的 kernel/bridge pid 直接投影 state 快照；respawn 后失真。
- **修法**：`_annotate_live_pid()`：`pid` ← 实时端口 owner；快照值保留 `spawn_pid`；`pid_source=live_port_owner | state_spawn_snapshot`。cmd_status 应用并在人读行显示。
- **file:line**：`start_dev.py:2420-2443`（`_annotate_live_pid`）、`:2981-2991`（cmd_status 应用 + `live_pid:` 行）。
- **红先证**：改前 `100 != 200` → RED；改后 2 例 GREEN。
- **真实 OS 证据**：`evidence_d5_respawn.json` — 端口 23498 监听进程 40364 → 终止 → 新进程 38544；两次 `_annotate_live_pid` 均取到对应 owner，round2 `pid=38544`、`spawn_pid=40364`、`pid_source=live_port_owner`；`respawn_pid_changed=true`、`PASS=true`。另对生产 23336/8770 只读实读 owner=33908/23496。

### D6｜`--stop` 假停 + 旧 state 无条件删 — DONE
- **缺陷**：无 state 实例若回退投影，pid=electron → 杀 electron 树可能假停；`cmd_detach` 旧 state 清理守卫只覆盖 `starting/ready/degraded`，其余活 pid 状态会被无条件删。
- **修法**：①cmd_stop 无 state → 回退 `_state_from_runtime_ports`，用 `_verify_projection_owner` 核对「投影 pid == vite/api 端口 owner」；不一致/不可核对 → `stop_refused`/`stop_unverified`（退出码 2，零 terminate）。②`_should_clear_stale_state()`：活 pid 且未 `--force/--replace` → 不删、`stale_state_protected` 返回 1。
- **file:line**：`start_dev.py:2644-2655`（`_should_clear_stale_state`）、`:2832-2854`（cmd_detach 守卫）、`:3159-3199`（`_verify_projection_owner`）、`:3201-3255`（cmd_stop 回退+#核对）。
- **红先证**：改前无 state 返回 0/not_running、`_should_clear_stale_state` 缺失 → RED；改后 4 例 GREEN。
- **真实 OS 复核**：`_verify_projection_owner({'pid':999,'ports':{'vite':5251,'api':23411}})` → `stop_refused`（真实 owner 33348/39156）。

### D7｜f34_hang_guard_standalone 是否纳入新看护 — 呈裁
- **性质**：f34 = `OBJ-HANG` 会话挂起仲裁（terminate 会话，**不重启核**），与核/桥复活链非同类（`modules/模块0_核适配层/f34_hang_guard.py:2,11-24,26-27`）。
- **重要更正**：G2（11-20）「对 23336 不可达」的**端点层前提已失效**——新核 guardian 已写 lease（`kind=kernel_lease/state=ready/actualPort=23336/pid=33908/guardPid=9864`，独立复核），f34 `resolve_endpoint()` 只读解析成功（base=23336, source=lease）。
- **仍不可用**：prokaryon 缺 `GET /permission`、`GET /question`、`GET /session/{id}/children`（独立复核实测 **404**）；`terminate` 载荷语义不同（f34 `{mode:'subtree',reason:'hung',silenceMs}` vs prokaryon V2 `{schema_version,scope,cascade,request_id,reason∈{user_cancel,system}}`，且受理≠终止）。默认启用面为零（`start_dev.py`/`STARTUP.md` 对 f34 0 命中）。
- **归类**：**涉及架构取舍**（缺口在 API/契约面，非配置面；且「是否允许自动终止会话/由谁拉起仲裁进程」是价值判断）→ **只出方案呈裁**，未硬接：
  - A：f34 侧适配（不动产品核；awaiting 无信号源、需新轮询）；
  - B：核侧补 compat 读端点 + terminate 兼容旧形（产品核契约面扩展，需 s0601/compat 登记）；
  - C：暂不纳入（新核只留只读告警；`OBJ-HANG` 缺口保留）。
- 详见 `test_reports/startup_defects/leafC_d7_d8.md` §1。

### D8｜OS 层自启 — 方案（本波不执行）
- **方案要点**：Windows 计划任务 `EurekaGuardian_OnLogon`，**AtLogOn 当前用户 + PT1M 延迟**（不建 AtStartup，避 SYSTEM/会话 0）；动作 = 轻量单发 `u0_guard_oneshot.py --shared`（待批后建），检查 `u0_kernel_standalone --status` + `u0_bridge_standalone --status`，死才拉起、口活 HTTP 死**不重启不 kill**；退出码 0/3/30/≥10；证据 run-scoped。
- **权限**：当前用户 Interactive + Limited，无需管理员，不写 HKLM/服务。
- **单实例门**：只走既有 guard record + launch_lock；`already_running(RC=3)` 当成功；不碰 full 实例。
- **回退**：`Unregister-ScheduledTask -TaskName EurekaGuardian_OnLogon -Confirm:$false` → 删脚本 → 保留证据目录。
- **协调**：资源门/串行拉起/跨支线通告/禁按名杀/不无通告重启共享核桥。
- **硬缺口 O-1**：桥 sidecar 是实例级（`instances/dev-N/...`），机器级单发无确定 sidecar，落地前需裁决。**本波零注册/零系统变更**。详见 leafC §2。

## 4. 验证汇总（可复算）

```powershell
# 通道 A：D1–D6 红先证单测（离网、无 spawn）
python -m pytest tests/test_start_dev_startup_defects.py tests/test_runtime_ports_tag_scoped.py -q -p no:cacheprovider
# 独立复核结果：改后 26 passed；换入 pre_snapshot → 22 failed, 4 passed；恢复后 SHA256 一致

# 既有回归（无回归）
python -m pytest tests/test_start_dev_guardian_ensure.py tests/test_start_dev_live_kernel_port.py tests/test_start_dev_mirror_limit_env.py tests/test_start_dev_r9b_sidecar.py tests/test_start_dev_w3_w4.py "modules/模块0_核适配层/test_kernel_lease_ttl.py" -q -p no:cacheprovider
# → 52 passed

# 按名杀静态检查（期望 0）
Select-String -Path start_dev.py -Pattern '/IM'
```

- 预存失败（非本波引入）：`tests/test_start_dev_r95.py::test_all_subprocess_calls_audited`（9 行窗口从 `Popen(` 起看不到上文 `_NO_WINDOW`；该函数本波未改）。
- D5 respawn 证据：`test_reports/startup_defects/evidence_d5_respawn.json`（PASS）。

## 5. 残余与需人类裁决

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| R-1 | full 实例端到端活测 | **BLOCKED（资源）** | avail 8870MB；单 full spawn 后 <6144 运行期硬门。已用真实-owner 只读 + socket respawn 覆盖 D5；建议资源 ≥15GB 时补一次 full（offset 89/90）端到端。 |
| R-2 | D1 提示双发 | 观察项 | `--scope=all` 迁移提示在 main（父）与 cleanup（可能子）各一次；无行为副作用。 |
| R-3 | D6 保守语义 | 设计选择 | PID 被 OS 复用到无关进程时，重启会拒删旧 state（需 `--force/--replace`）；宁保留现场不误删。 |
| R-4 | D4 行为变化 | 已登记 | 无 env 的历史探针不再「总能扫到某存活实例」，改读本 tag 投影；env 指向不存在文件时不再回退扫描。 |
| H-1 | **D7 路线 A/B/C** | **需人类裁决** | 是否允许新核自动终止会话、由谁拉起仲裁进程、是否扩产品核 compat 面（B 涉 s0601）。 |
| H-2 | **D8 是否引入 OS 自启（V-5）** | **需人类裁决** | 含 O-1 桥 sidecar 实例级缺口；批准后再建 `u0_guard_oneshot.py` 并注册计划任务。 |
