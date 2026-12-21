# E15 · TUI_UNDO_CUI_W101 — TUI 撤销统一到 cui（与 GUI 语义一致）

> **角色**：中层 W101（TUI/核侧；人类显式授权改 TUI，不再受 opencode 基线零改动约束）。
> **逐节点召回**：`G0-zero-mask-meta-discipline-ritual`（lelouch）＋ `M4-ringofamphoreus`（翁法罗斯之环）＋ `cross-branch-coordination`（TSL/石心十人）。共享核/桥只读、未重启。
> **判定口径**：四值 `PASS / FAIL / BLOCKED / UNDECIDABLE`；**不宣称闭合**。
> **证据根**：`test_reports/f38/f38b_w101_tuiundo/20261202T121544Z/`
> **时间**：2026-12-02 12:15–12:40（+08:00）。

---

## §1 cui undo 的 HTTP 端点与载荷

| 项 | 事实 | 锚点 |
|---|---|---|
| 端点 | `POST /api/session/<sessionID>/undo` | `modules/模块0_核适配层/u0_http_bridge.py:6771`（路由）、`:7644-7684`（handler） |
| 语义路由 | bridge 侧 `UrsLBridgeRouter.undo` | `modules/模块3_控制面闸门/undo_semantics/bridge.py:40`、`:194-225` |
| GUI 意图构造 | `buildUrslUndoIntent` / `humanTurnUndoOptions` / `humanCheckpointUndoOptions` | `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts:819-886` |
| GUI 端点拼接 | `urslUndoPath` | 同文件 `:914-917` |
| GUI 实际调用 | `callUrslUndo` → `fetch(JSON)` | 同文件 `:1055-1078` |
| GUI 点击入口 | MessageMenubar 5 项（turn/action/checkpoint/selection/turn-preempt） | `MessageMenubar.tsx`（W91 记录 `:562/:594/:895`） |

**意图 JSON（`eureka.undo.intent/1`）字段**：`v / request_id / actor / session_id / kind / scope{kind,ref,paths} / policy{version,mode,allow_partial,confirmation,priority,max_latency_ms}`。人类手动路径强制 `actor=human`、`allow_partial=true`（compiler `_safe` 的 `partial ∧ allow_partial ∧ actor=human` 放行条件，`compiler.py:411-417`）。

**可复制请求样例（本回合人类撤销本回合，与 GUI 逐字段一致）**：

```http
POST /api/session/ses_w101/undo HTTP/1.1
Content-Type: application/json

{
  "v": "eureka.undo.intent/1",
  "request_id": "ui-<uuid>",
  "actor": "human",
  "session_id": "ses_w101",
  "kind": "action",
  "scope": { "kind": "turn", "ref": null, "paths": null },
  "policy": {
    "version": "ursl.ui/1",
    "mode": "in_place",
    "allow_partial": true,
    "confirmation": "none",
    "priority": "normal",
    "max_latency_ms": 0
  }
}
```

---

## §2 改动

### 2.1 新增（TUI cui 客户端，纯逻辑、可单测）

`opencode/packages/tui/src/eureka/undo.ts`

| 导出 | 作用 | 行 |
|---|---|---|
| `resolveEurekaBridgeBaseUrl` | `EUREKA_BRIDGE_BASE_URL`（去尾斜杠）→ `EUREKA_BRIDGE_PORT`（loopback）→ `null`（非 eureka） | `:103` |
| `buildCuiUndoIntent` | 与 GUI `buildUrslUndoIntent` 同构 | `:126` |
| `humanTurnUndoOptions` | `scope.kind=turn` + `allowPartial=true`，extra 不可降级 | `:171` |
| `humanCheckpointUndoOptions` | `scope.kind=checkpoint` + `{seq,root}` + `allowPartial=true` | `:179` |
| `cuiUndoPath` | `/api/session/<sid>/undo` | `:187` |
| `executeCuiUndo` | 真实 HTTP POST + 回执/blocked 解析；无桥 → `no_bridge`（fail-closed） | `:260` |
| `dispatchTuiTurnUndo` | **唯一路由决策**：eureka 有桥 → cui（失败也不回退）；无桥 → 原生 | `:320` |
| `describeCuiUndoResult` | 面向终端的可见反馈文案 | `:341` |

### 2.2 接线（TUI）

| 入口 | 之前 | 现在 | 锚点 |
|---|---|---|---|
| `/undo`、`<leader>u`（`messages_undo` → `session.undo`） | 原生 `session.revert` | `dispatchTuiTurnUndo`：eureka → cui `turn`；非 eureka → 原生 | `routes/session/index.tsx:611-661` |
| 消息对话框 `Revert` | 原生 `session.revert` | 同上（复用同一 dispatch） | `routes/session/dialog-message.tsx:36-76` |
| 消息对话框 `Revert to checkpoint`（新增） | — | 输入 `seq root` → cui `checkpoint`（`allow_partial=true`） | `routes/session/dialog-message.tsx:77-113` |
| `Redo` | 原生 `revert/unrevert` | eureka：用上一笔 cui undo receipt 发 `kind=redo`；无 receipt 或无桥时 fail-closed；非 eureka 保留原生 | `routes/session/index.tsx:662-710` |

**移除/停用原生路径**：eureka 模式下，turn undo / dialog revert / checkpoint 均不再调用 `sdk.client.session.revert`；redo 的原生分支仅在 `resolveEurekaBridgeBaseUrl()` 为 `null` 时到达。失败一律 toast 可见、**不静默回退**。

**非 eureka 模式判断依据**：TUI 进程未注入 `EUREKA_BRIDGE_BASE_URL` / `EUREKA_BRIDGE_PORT` ⇒ 视为普通 opencode TUI，保留原生 `session.revert`。这是唯一判据，不做端口猜测（避免静默连错桥）。

**preempt**：TUI 目前没有 preempt 入口；helper 支持 `priority=preempt` 且已单测（`humanTurnUndoOptions({priority:'preempt'})`），但不新增 UI 绑定。

---

## §3 与 GUI 的逐字段一致性

同一组 options（`requestId=ui-golden`）分别由 **真实 GUI builder**（vitest renderer project）与 **TUI builder** 生成，结果：

| case | 结果 | 证据 |
|---|---|---|
| turn | `equal=true` | `gui_intents.json` / `tui_intents.json` / `intent_equality.json` |
| turn-preempt | `equal=true` | 同上 |
| checkpoint `{seq:1,root:2c8be66e}` | `equal=true` | 同上 |

字段级：`v=eureka.undo.intent/1`；`actor=human`；`kind=action`；`scope.kind=turn|checkpoint`；`policy.version=ursl.ui/1`；`mode=in_place`；`allow_partial=true`；`confirmation=none`；`priority=normal|preempt`；`max_latency_ms=0`。`intent_equality.json.all_equal=true`。

---

## §4 验证

| # | 项 | 结果 | 证据 |
|---|---|---|---|
| 1 | TUI 单测（意图构造/端点/解析/fail-closed/路由） | **PASS** 20/20 | `tests_green.out.txt` |
| 2 | L0-e typecheck（`packages/tui`） | **PASS** rc=0 | `typecheck.out.txt` |
| 3 | 红先证 6 对（见 §5） | **PASS（6 对均按预期 RED）** | `tests_red.out.txt` |
| 4 | TUI↔GUI 请求体逐字段相等（turn/preempt/checkpoint） | **PASS** | `intent_equality.json` |
| 5 | 真实进程 HTTP 往返（真实 Bun 进程 + 本地 fake bridge） | **PASS**：命中 `/api/session/ses_w101/undo`，`mode=cui`，`nativeCalls=0`，收到 `status=applied`，请求体与 GUI turn 相等（忽略随机 `request_id`） | `real_probe_summary.json`、`real_bridge_received.json` |
| 6 | 真实交互式 TUI（PTY 驱动 `/undo` → 真实核写回合 → 文件回滚） | **BLOCKED**：本机无 pexpect/pywinpty，TUI 为全屏 ConPTY 应用；驱动需真实核+PTY，超出本轮 ≤5min/不重启共享面约束 | 见 §6 |

---

## §5 红先证（6 对，`W101_TUI_UNDO_RED=1`）

| # | RED 反事实 | 正向（GREEN） | RED 实测 |
|---|---|---|---|
| 1 | eureka 模式仍调用原生 `session.revert` | `dispatchTuiTurnUndo` eureka → `nativeCalls=0` | `Expected: 1, Received: 0` |
| 2 | 人类 turn 用 `allow_partial=false` | `allow_partial=true` | `Expected: false, Received: true` |
| 3 | cui 不可用时静默回退原生 | bridge 失败仍 `mode=cui`、`nativeCalls=0` | `Expected: "native", Received: "cui"` |
| 4 | TUI 打原生 `/revert` | 打到 `/api/session/<sid>/undo` | 期望含 `/revert`，实际 `/undo` |
| 5 | checkpoint 用 `allow_partial=false` | `allow_partial=true` | `Expected: false, Received: true` |
| 6 | TUI 以 `actor=agent` 发送 | `actor=human` | `Expected: "agent", Received: "human"` |

GREEN = 20 pass / 0 fail；RED = 14 pass / **6 fail**（6 个反事实全部按预期失败）。复算见 §7。

---

## §6 边界（诚实三值，不宣称闭合）

- **已确认**：TUI 意图构造与 GUI 逐字段一致；eureka 模式走 cui、原生 revert 不再被调用；失败 fail-closed 且有可见提示；6 对红先证成立；真实 Bun 进程 HTTP 往返命中 cui 端点。
- **BLOCKED（真实交互式 TUI）**：未能在 ≤5min 且不重启共享面/不杀非自身 PID 的约束内，用 PTY 驱动真实 TUI + 真实核写回合并验证文件回滚。替代证据：真实进程发起的 HTTP 请求体 == GUI 请求体 + 本地 fake bridge 回执。真实文件回滚由 W91 已在 GUI 侧验证 cui 执行器行为，本支线未重复。
- **未覆盖入口**：TUI 无 selection/action 撤销入口；preempt 仅 helper 级，无 UI 绑定。
- **eureka 模式信号**：依赖进程 env `EUREKA_BRIDGE_BASE_URL`（或 `EUREKA_BRIDGE_PORT`）。若宿主启动器未注入，TUI 会按非 eureka 保留原生路径——这是显式选择，不是静默回退。
- **真正交互 TUI 的 UI 反馈一致性**（Terminal toast vs 服务端 receipt）未在真实 TUI 中观察 → `UNDECIDABLE`。
- **共享面**：全程未重启共享核/桥；未杀非自身 PID；fake bridge 由本进程按 PID 精确终止。

---

## §7 复算入口

```powershell
# GREEN（20 pass）
python -c "import subprocess;print(subprocess.run([r'C:\Users\jopsa\.bun\bin\bun.EXE','test','test/eureka/undo.test.ts','--timeout','30000'],cwd=r'D:\eureka_agent\opencode\packages\tui').returncode)"

# RED（6 fail，env 注入）
python -c "import subprocess,os; e=dict(os.environ); e['W101_TUI_UNDO_RED']='1'; print(subprocess.run([r'C:\Users\jopsa\.bun\bin\bun.EXE','test','test/eureka/undo.test.ts','--timeout','30000'],cwd=r'D:\eureka_agent\opencode\packages\tui',env=e).returncode)"

# typecheck
python -c "import subprocess;print(subprocess.run([r'C:\Users\jopsa\.bun\bin\bun.EXE','run','typecheck'],cwd=r'D:\eureka_agent\opencode\packages\tui').returncode)"

# 真实进程 HTTP 往返（fake bridge，自动清理）
python "D:\eureka_agent\test_reports\f38\f38b_w101_tuiundo\20261202T121544Z\real_probe_orchestrator.py"
```

---

## §8 台账

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W101 中层） | —（直接执行；未起 subagent） | `当前不可判定`（本会话未见 `task` 工具返回的 `ses_…`；按 `rules-7-a §四` 记不可判定，由拉起方捕获回填） | 本文件 + TUI 代码 + 测试 + 证据 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（单中层内聚实现 + 本机验证） | — | N/A |
