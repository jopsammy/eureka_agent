# S1 扩样 · 器械修正后的方法（METHOD_FIXED）

> 2026-11-19（本地）。S1 = 旧核 opencode serve @24096（XDG 隔离，old-config）+ dev 25173 / CDP 29333 / api 43333 / bridge 28770，eureka/Madoka ON，模型 `Cherry-deepseek/deepseek-flash`。
> 只读产品；未改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/REPORT.*`。
> 执行：`s1_scale/rig/run_s1_scale.py`（boot keeper → 3 个 F40 adapter case → stop → merge）；每个 case 仍经唯一入口 `test_reports/_harness/test_entry_adapter.py`。

## 0. 结论先行

| 端点 | n | p50 | p95 | min / max |
|---|---|---|---|---|
| **H1** 发送→首字可见 | 21 | **1914.4 ms** | **2129.1 ms** | 1571.2 / 2137.8 |
| **H2** 发送→回合完成可见 | 21 | **2165.0 ms** | **2303.2 ms** | 1716.7 / 2328.9 |
| **H4** 点击停止→终止可见（D_total） | 5 | **1602.0 ms** | **2135.1 ms** | 817.6 / 2142.3 |

- 无效样本：H1/H2 **0**（21/21 有效）；H4 **0**（5/5 有效）。
- 与核内 ~0.9s 参考（final/REPORT §2.3：旧核 0.92–1.18s / prokaryon ~0.95s）的差：**H1 p50 − 900 = +1014.4 ms**；H2 p50 − 900 = +1265.0 ms。
- H4 逐样本 D_total：817.6 / 2142.3 / 1066.4 / 2106.1 / 1602.0 ms；`stop_seen→click` 1028.6–1830.8 ms；4/5 核侧 assistant 明示 `MessageAbortedError`（第 0 条短 D_total 817.6 ms，未见 error 字段）。

## 1. 器械修复点（本轮）

### FIX-1 每样本新建会话（消除“第 4 次起无新 assistant”）
- 每条样本点击 i18n **「添加会话」**，等待 `store.runtime.chat.activeSessionIdMap[activeAgentId]` 变化，再等 **800 ms**。
- 若 10s 内 `activeSessionId` 未变 → 该样本 `UNDECIDABLE(session_not_changed)`，继续下一条。
- 结果：21/21 H1/H2 均使用**互不相同**的 cherry session（`sessions_unique=21`），旧“同会话第 4 次起 stop 0.3–2s 消失、无新 assistant”未再出现。

### FIX-2 完成节流 + 核行数核对（区分“完成”与“被拒”）
- 每样本完成（`stopGone` 或末次 DOM mutation）后**等 1.5 s**。
- 读取核 `GET /session/<sid>/message`，要求 **user +1 且 assistant +1**：
  - 若 target 核会话在“添加会话”时尚未创建，则在完成后再按 `会话 id 差分` 解析（懒创建兼容）。
  - 不满足 → `UNDECIDABLE(post_complete_reject)`，**不计入样本**，循环继续。
- 结果：26/26 样本 `row_delta={user:1,assistant:1}`，`model=deepseek-flash`。核会话与 cherry 会话一一对应（样本内 `kernel_session` / `cherry_session`）。

### FIX-3 H4 停止按钮定位（根因：选中了同名 lucide 图标的窗口按钮）
- 旧 `STOP_RECT_JS` 只查 `svg.lucide-circle-pause` 且未限定作用域；实际长文回合中：
  - 首次 dump 时输入栏停止键尚未出现，而页面右上角**窗口“最大化”按钮也是 `lucide-square`**；
  - 旧逻辑把该窗口按钮当作 stop（rect 中心 `(893, 22)`），点击后并未中止生成，D_total 退化为自然完成时间（10.6–15.5 s）。
- 新逻辑：
  1. **作用域限定可见 `.inputbar`**（含 textarea 的那个根），只在该根内查 stop 图标；
  2. 等待**输入栏内可见的** `svg.lucide-circle-pause`（真实停止键）出现；
  3. 发送后让长任务运行至 `now − sendT ≥ 2000 ms`，再重新 dump 取**新鲜 rect 中心**；
  4. 用 CDP `Input.dispatchMouseEvent`（mouseMoved / mousePressed / mouseReleased）真实点击；
  5. 记录 `stop_seen→click`、`t_click`、`t_terminal`，并以 `stop 消失 + 文本尾稳定 3 tick` 为终止可见判据；
  6. 连续 3 条不可点 → H4 `UNDECIDABLE(stop_not_clickable)` 并附完整 DOM dump。
- 结果：5/5 选中 `lucide-circle-pause`，D_total 回到 **817.6–2142.3 ms**，4/5 核侧 `MessageAbortedError`。

### FIX-4 器械自检（附带修复）
- H4 中 `performance.now()` 的 CDP `Runtime.evaluate` 已返回值（float），旧代码再 `json.loads` → `TypeError`，导致 h4 首跑 rc=4；已改为 `float(await c.js("performance.now()"))`。

## 2. 采样流程（复现）

1. boot keeper：`launch_stack_v2.py --stack s1 --keep`；等待 `per_stack/s1_ready.json`（本轮 ~20–28 s）。
2. 每个 adapter case：
   - **h1h2 A**：`n=11 start=100`，2 条 warmup（同流程，不计入）；wall 280 s。
   - **h1h2 B**：`n=10 start=200`，`--skip-warmup`；wall 280 s。
   - **h4**：`n=5 start=0`，`--skip-warmup`；wall 240 s。
3. 每样本：新建会话 → 等 800 ms → 装载 in-page MutationObserver（baseline=当前 `.message-assistant` 数）→ native setter 填 `.inputbar textarea` + input 事件 → 点 `.inputbar .icon-ic_send` → 等首字（≤30 s）→ 等完成（≤30 s）→ 等 1.5 s → 核行数核对。
4. H4 额外：等输入栏 `lucide-circle-pause` 可见 → 运行至 2 s → CDP 鼠标点击 → 等 stop 消失 + 尾稳定。
5. finally：写 `s1.stop`，仅按 keeper 记录的 PID 树 `taskkill /PID /T /F`；共享 4096/8770/23336/23333/dev-58 不触碰。

## 3. 时间墙与证据

- 适配器：`case ≤ 290 s`、`whole ≤ 295 s`、`step ≤ 30 s`、`stall ≤ 30 s`、`--approved-overrun --approval-ref wave5b-s1-scale`；probe 内另有 `threading.Timer` 代码级 watchdog（`--wall`）。
- 协调器：整轮 `≤1500 s`；每 case 外层 `subprocess.run(timeout)` 只作第二层。
- 证据：`s1_scale/f40_runs/{h1h2_a,h1h2_b,h4}/**`（result/time_wall/preflight/stdout/stderr/progress/resources/orphans）、`s1_scale/raw/*.json`、`samples.jsonl`、`summary.json`、`cleanup.json`、`runner.log`。

## 4. 清理

- 自有 5 口（24096/25173/29333/43333/28770）全部 FREE；`own_all_free=true`。
- `8770` / `23336` 为**运行前已存在**的共享面（`shared_preexisting`），运行前后 owner 未变（`shared_touched_by_runner=[]`）；未触碰。
- 适配器孤儿：`orphans=[]`。

## 5. 残留 / 未闭合

1. **首回合冷启动**：warmup i0 = 9929.3 ms（boot 后首次发送），i1 = 1929.5 ms；正式 21 样本 p50 1914.4 ms，与 warmup i1 同量级。冷启动不计入 21 样本，但需在跨栈比较时固定 warmup 口径。
2. **H4 第 0 条**：D_total 817.6 ms（最短），核侧 assistant 未见 `MessageAbortedError` 字段（其余 4 条均有）；可能为点击瞬间恰好自然收束或 error 字段尚未落库。不影响“真实停止键已点击 + 终止可见”的机械判据，但若上层要求逐条 abort 证据，可将 idx0 标 `UNDECIDABLE(abort_marker_absent)`。
3. **H3 未采样**（本轮范围外）；S0/S2 未在本轮执行。
4. **H1/H2 端点**：H2 以 `stopGone`（缺失时回退 `lastMutT`）为完成态，与旧的 `stop 消失` 判据一致；未改用“操作栏出现”。
5. **数据目录**：旧 active 会话 `session_1791626435608_rscmypr4u` 仍为 stale 映射，本轮全部靠新建会话绕开，未复用。

## 6. 与旧 METHOD 的差异（一句话）

旧 METHOD 已打通“发送→首字”，但同会话复用与 H4 选择器缺陷使第 4 次起/H4 不可判；本轮以**每样本新会话 + 1.5 s 节流 + 核行数核对 + 输入栏作用域停止键**四项修复，首次得到 S1 的 **21 条 H1/H2 有效样本 + 5 条 H4 有效样本**。
