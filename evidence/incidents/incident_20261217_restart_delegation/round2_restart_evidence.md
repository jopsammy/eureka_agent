# 第二轮受控重启与重启后只读验证证据（2026-12-17 23:14–23:16）

## 授权与操作边界
- 人类裁决：「改 Cherry C1（推荐）」；运行窗口「全权授权由你处理；已经在飞全部已停」。
- 仅按官方/守护精确单 PID 停止：`start_dev.py --stop --json`、`u0_kernel_standalone --restart`（内部按 guard/kernel PID 精确 stop）；未按进程名全局杀；未触碰用户 DB 写面/资产。

## 重启执行记录（精确 PID）
- **停止前**：start_dev child 15600；dev node 21048；electron 7240（树）；bridge guard 21636 → bridge 16856；kernel guard 17092 → kernel 20648；shard 6896。
- **start_dev --stop --json**：`status=stopped`，`killed=[["start_dev child",15600],["dev(owned)",21048]]`，`ports_released=true`；随后核查 8770/23336/5173/9333：仅 23336(20648) 在听（共享核独立守护）。
- **kernel --restart**：`stopped=true guardKilled=true kernelKilled=true`（旧 guard 17092 / 旧 kernel 20648）；`launched=true ready=true`，新 guard **16784**；新 kernel **23748**（`/healthz` ok，`build.stale=false`，modules.router.py mtime=新 1797519519347；`events_appended_since_start=0`，`stale_busy_healed_total=0`）。
- **引擎/桥重新拉起**：`start_dev.py --target chatbox --renderer prebuilt --json` → state `status=ready, phase=chatbox_ready`（首次返回 `degraded/prebuilt_no_cdp_first_screen_ready` 属 prebuilt 无 CDP 已知语义，随后 state=ready），dev node **5916**，electron **19752**（API 23333）；bridge guard **25944** → bridge **26268**（8770）。
- **重启后端口 owner**：8770=26268、23333=19752、23336=23748；kernel guard=16784、bridge guard=25944、f34 guard=25648（保证 running）。

## 重启后只读验证结果
| 项 | 结果 | 证据 |
|---|---|---|
| 内核健康/构建新鲜 | ✓ `/healthz` ok pid=23748，`build.stale=false`，`events_appended_since_start=0`，`stale_busy_healed_total=0` | 只读 GET `:23336/api/health` 23:15:xx |
| 桥健康 | ✓ pid=26268 ready（healthz/instance sidecar 一致；bridge_instance.json boundAtMs 1797520480226） | bridge_instance.json / bridge.log |
| 全局 tail 无历史回放 | ✓ 新 bridge 首次 `GET /api/event?tail=1` 返回 200，无历史帧洪泛；新 ring `eventTail.aggregatedCount=0`、`droppedCount=0`、`stateTimeline=0`、`turnTrace=0`（对比事故 59682 帧 / 20 turns / 101 transitions） | bridge.log 23:14:47.977/23:14:59/23:15:14；ring_1797520514582.json、ring_1797520544582.json |
| 无假 subagent 洪泛 | ✓ `envelopeMetrics.byType` 无 `session.created`/`subagent-start`/`message.user` 历史洪泛；ring.delegation 19 子全部 `status=idle`（事故时 mixed failed/idle/succeeded 且协调器 running） | ring_1797520544582.json |
| 主会话状态（kernel） | ✓ `state=terminal, lifecycle=interrupted, terminal_resumable=true, resumable=true, seq=2627, run_id=rs0` | GET `:23336/session/ses_k2wqv…/state` |
| G-B4 状态（kernel/bridge） | ✓ `state=terminal, lifecycle=interrupted, terminal_resumable=true, resumable=true, seq=319`；bridge `/api/session/.../state` 同 terminal confirmed；桥 `/api/governance/child/ses_vuvcq…/status` = `{ok:false, NOT_FOUND}`（task 类 → main 走 kernel truth 新映射 interrupted+resumable=true 非运行） | GET 23336/8770 |
| 主会话历史与首条指令 | ✓ kernel `/message` 63 条 vs bridge 投影 63 条一致；首条 user 内容保留（含 `[HSG 声明头…]` + `全面推进执行media-modules`） | GET 23336/8770 `/message?after_seq=-1&limit=200` |
| 主进程/渲染层 | △ 新启动应用落在 Home（rendererProbe.activeSessionId=null，未自动回到主线会话页）；delegation 采样 19 条全部 idle、无 running/failed 幽灵；无 F19 restore 帧风暴（app 日志未见 7×7 重发） | ring rendererProbe；app.2026-12-17.1.log 23:14:43 之后 |
| bridge 日志噪声 | △ `/api/session/…/state` 仍按 ~6s 轮询触发 `after_seq=2626/318` 回放（既有性能噪声，单次毫秒级）；已无 22:16 式的持续每 6s 固定 2626 卡点解释问题，且无 503 洪泛（仅冷启 22:14:47 一次性 5 行 503/404） | bridge.log 23:14–23:16 |
| backfill 可观测性 | ✓ `delegation presentation backfill done listed=401 backfilled=0 skippedRoot=400 skippedNoParent=1`（新 `skippedRoot` 生效，区别事故全 0） | app.log 23:15:05 |

说明：重启后初始阶段（23:14:47）bridge.log 出现数次一次性 `GET /api/event?session_id=…` 404/503（冷启 discovery 尚未就绪 + 旧 renderer 启动瞬间请求）；随后恢复，未复现重放洪泛。新应用落在 Home 而非主线会话页，故「G-B4 卡片上可视化文案/停止按钮」的屏幕级确认需人类点击主线会话复核；主进程/内核/ring 已证明其非运行态。
