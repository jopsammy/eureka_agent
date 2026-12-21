# E15 · TUI_PTY_W102 — 真实交互式 TUI `/undo` 走 cui + 文件真回滚（PTY）

> **角色**：中层 W102（真实 TUI PTY 验证）。写面：模块 0/14（+ 证据域）；`opencode/packages/tui` 只读。
> **逐字召回**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（人类显式授权改 TUI/核侧；本支线可写模块0/14）＋ `cross-branch-coordination`（TSL：共享面只读、不重启；起自身实例前登记）。
> **判定口径**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称闭合**。
> **证据根**：`test_reports/f38/f38b_w102_tuipty/20261202T124610Z/`。
> **时间**：2026-12-02 21:11–21:19（+08:00），端到端 ~51s（远低于 5min）。

---

## §1 启动方式（可复现）

真实 TUI = `@opencode-ai/tui` 源码（含 W101 eureka undo 补丁）。本仓 TUI 的 legacy sync 依赖 `/config/providers`、`/provider`、`/agent`、`/config`；**v2 `packages/cli serve` 只提供 `/api/*`，不兼容**。故用 legacy `packages/opencode` CLI（默认命令 `$0 [project]`）跑 TUI，并加 `--port` 让 TUI 的 worker 起一个**真实 HTTP opencode server**：

```powershell
$env:EUREKA_BRIDGE_BASE_URL = 'http://127.0.0.1:18770'   # URSL 撤销端点（自身端口）
$env:XDG_DATA_HOME  = '<evid>/xdg2/data'                 # 每轮独立 DB（不碰共享 opencode 数据）
$env:XDG_STATE_HOME = '<evid>/xdg2/state'
$env:XDG_CACHE_HOME = '<evid>/xdg2/cache'
$env:TERM='xterm-256color'; $env:COLORTERM='truecolor'
# cwd = opencode/packages/opencode（bunfig preload=@opentui/solid/preload）
& "C:\Users\jopsa\.bun\bin\bun.EXE" run --cwd "D:\eureka_agent\opencode\packages\opencode" `
  --conditions=browser src/index.ts "D:\eureka_agent" `
  --port 18772 --model Cherry-deepseek/deepseek-flash --agent build --auto
```

- `--port 18772` ⇒ `external=true`，TUI worker 用 `Server.listen` 起真实 server；TUI 经 global fetch 访问它。**不绑定共享核 23336 / 不重启共享桥 8770**。
- `--model Cherry-deepseek/deepseek-flash` 是 `~/.config/opencode/opencode.json` 中 provider 的**有效** model（默认 `deepseek-v4-flash` 不是 provider 的 models key）。
- 证据：`trace.jsonl` 的 `tui_spawn/tui_ready`；`raw_frames.jsonl`。

**配套（隔离，不碰共享面）**：
- Producer：`python -m 模块0_核适配层.u0_cui_producer --bridge-url http://127.0.0.1:18772 --event-path /event --workspace D:\eureka_agent --data-dir <evid>/cui --baseline-prefix sandbox --arm S0 --timeout 240 --step-timeout 30 --idle-timeout 60 --capture-raw <evid>/raw_frames.jsonl --report <evid>/producer_report.json`（`PYTHONPATH=modules`）。
- URSL 端点：`ursl_server.py`（`W102_URSL_PORT=18770`、`EUREKA_CUI_DATA_DIR=<evid>/cui`、`EUREKA_URSL_WORKSPACE=D:\eureka_agent`）——调用与真实桥**同一组合根** `u0_gb2_endpoints.handle_ursl`；因「不重启共享桥」约束，未复用 8770。

---

## §2 驱动脚本（PTY，硬超时/非阻塞）

`w102_e2e.py`（编排）＋ `ursl_server.py`（端点）＋ 复用 `test_reports/f42/mdlt/harness/pty_driver.py`（pywinpty ConPTY，`read(blocking=False)`，每步/总时长有界）。

流程（全部经真实 TUI 键入，Δ 见 `trace.jsonl`）：
1. 起 URSL（18770）→ 起 TUI（18772，PTY）→ 等 home 渲染（t=23.8s）→ 起 producer。
2. **Turn 1**：键入「写 `w102_baseline.txt`（baseline）」→ 等 checkpoint seq1（t=36.7s）——为 URSL 的 turn 窗口造前驱。
3. **Turn 2**：键入「写 `w102_a.txt`(alpha) / `w102_b.txt`(beta)」→ 两文件落盘（t=40.9s）→ checkpoint seq2（t=42.5s）。
4. 键入 `/undo` + Enter（t=44.5s）→ 文件消失（t=45.3s）→ 取证（t=46.9s）。

---

## §3 观测（端点 / 回执 / 文件）

- **会话**：`ses_dc917d580ffe0dlfGtTGlK9gWS`（真实 opencode server）。
- **URSL 命中**：`POST /api/session/ses_dc917d580ffe0dlfGtTGlK9gWS/undo`，intent `actor=human`、`scope.kind=turn`、`allow_partial=true`；HTTP 200。
- **回执**：`eureka.undo.receipt/1`、`status=applied`、`verdict=complete`、`applied=[sandbox/undo_turn_e2e/f38_w102_tuipty/w102_a.txt, .../w102_b.txt]`、`residuals=0`（`ursl_requests.jsonl`）。
- **文件哈希**：写后 `w102_a.txt` 5B `sha256:8ed3f6…` / `w102_b.txt` 4B `sha256:f44e64…`；undo 后两文件 **exists=false**（`summary.json.evidence.files_after_undo`）。
- **无原生 revert**：URSL 日志 `revert_requests=[]`；legacy server `GET /session/<sid>` 的 `revert=null`（`evidence.session_revert_field=null`）。
- **producer**：`checkpoints_for_session=2`（seq1 baseline、seq2 目标），`published` 两条均 `coverage=complete/verified=true/counted=true`，reverse 为 `unlink`（`producer_report.json`、`cui/checkpoints.jsonl`）。

---

## §4 四值

- **主断言 = `PASS`**：真实 TUI 键入 `/undo` → 命中 cui 端点 → 两文件真回滚 → 无原生 `/revert`。
- **子面（TUI 可见 toast）= `UNDECIDABLE`**：`/undo` 命令的「恢复输入框」可见副作用已观察到；但 toast 文本未在 PTY/VT 快照中独立捕获（opentui 全屏网格重建限制，线性 strip 流无连续 toast 文本）。toast 代码路径已接线（`describeCuiUndoResult` + session route `<Toast />`），不作为路由失败。
- **首次回合 = `UNDECIDABLE`（既有语义，非本缺陷）**：URSL turn 投影按 checkpoint 窗口 `(prev,seq]` 构造，**首个 checkpoint 无前驱**（`no_predecessor_window`），单独一回合不能 turn-undo；本验证用 baseline 回合造前驱，符合「回滚一个回合」语义。

---

## §5 清理

- TUI：PTY 子进程 Ctrl-C + 按**自身 PID** 终止（`pty_close.exit_code=1, alive_after=false`）；worker server 随之退出。
- producer / URSL：按各自 PID 精确 kill；`cleanup_done` 显示 `18770=false / 18772=false`（端口已释放），无 `u0_cui_producer` / `ursl_server` 残留。
- 未重启/未触碰共享核 23336 / 共享桥 8770；未杀非自身 PID；未领用 offset。测试件仅 `sandbox/undo_turn_e2e/f38_w102_tuipty/*`；`xdg*` 独立数据目录已删除（含 auth 硬链接，密钥不留证）。

---

## §6 边界

1. **端点载体**：URSL 端点为隔离 harness（同 `handle_ursl` 组合根），非共享桥进程；共享桥真实路由由 W101/F24 GB2 另行确立（`/api/session/:sid/undo` 已注册）。本件不据此宣称桥进程级闭合。
2. **server 选择**：v2 `packages/cli serve` 不兼容本 TUI 的 legacy sync（实测 `/session` 404、provider 空 → Connect a provider）。故用 legacy `packages/opencode` server；这是本仓 TUI 的真实可用宿主，非绕过。
3. **producer 修复**：opencode tool part `pending` 空 input / `running` 后才带 input 且写已落盘 → 原 producer 丢路径/误判 no-op。已在模块14 修（`_ingest` 路径晚到重捕获 + `write` baseline-absent 前像）；回归 `test_cui_producer.py` T1–T6+E2E **全 PASS**（`producer_regression/result_producer.json`）。变更档 = `.trae/documents/20261202_模块14_cui_producer_opencode前后像修复.md`。
4. **共享 producer 观测（如实，非本支线动作）**：本轮末 `modules/.../dev-default/cui_producer_report.json` 显示共享 producer **已 absent**（`exit_reason=eof`，`21:05:16`，先于本件最终 PASS 轮 `21:11`）。本支线未连接/未重启共享核 `23336`、共享桥 `8770`，仅按自身 PID 清理；`taskkill` 目标均为本件私有进程。该 producer 无重连/看护属 W99 §3-① 已登记缺口；未在本支线单方重启（共享面需协同）。
5. **未宣称**：不宣称阶段闭合/产品全绿；UI toast 可见性、安装版路径、共享桥进程内路由未在本件独立复验。

---

## §7 台账

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W102 中层） | —（直接执行；未起 subagent） | `当前不可判定`（本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方捕获回填） | 本文件 + `w102_e2e.py`/`ursl_server.py` + 证据 | 不宣称闭合 |

### 证据清单

`summary.json`（四值+前后哈希+URSL 回执）· `trace.jsonl`（逐阶段时间线）· `producer_report.json`/`producer.log` · `raw_frames.jsonl`（真实 SSE 帧）· `cui/checkpoints.jsonl` · `ursl_requests.jsonl` · `evidence/tui_screen{,.txt,.raw}`（PTY 捕获）· `producer_regression/`（回归）。
