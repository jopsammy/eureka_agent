# f34 W1 同窗 live 前置清单（可执行版）

> 版本：2026-11-01 W1-INFRA / f34 叶（**离线产出，未执行任何 live**）。
> 来源：`test_reports/f34/w0/R2-4_OFFLINE.md` §五 的 10 项，升级为「**检查命令 / 通过判据（可机判）/ 失败处置 / 证据落点**」四段式。
> 适用范围：f34 **T2 / T3** 两项真机判定。**root-auto 不在 W1 同窗范围**（人类批#2 裁决 #5：fake 不代 → 当前不可判定，留 S5 残余）。
> 纪律：任何一项「当前不可判定」都**不得**记为通过；源码在位 ≠ 运行期生效；fake 证据 ≠ 真实证据。

---

## 0. 执行前提（一次性总览）

| 前提 | 当前实测状态（2026-11-01 本叶只读） | 结论 |
|---|---|---|
| 共享核 4096 | `Get-NetTCPConnection -LocalPort 4096 -State Listen` → **空**；lease `pid=16972` 进程不存在、`state=degraded` | **核未运行** → 先决条件不满足 |
| 共享桥 8770 | `127.0.0.1:8770` LISTEN（pid 12320） | 在运行（本轮未连、未动） |
| 内核构建 M2/M3 运行期 | 无安全只读通道确认（禁止连 4096）；源码在位（见 §3） | **当前不可判定** |
| offset 实例 | 当前无 f34 专用户口实例；offset 14 已被 f27 R9 领用后释放 | 需领新槽 |

> **结论**：本轮**不能**进入 live；必须先满足 §1（窗口协同）+ §2（offset 实例）+ §3（部署态确认）三项，再走 §4~§6。

---

## 1. 窗口与共享面协同（cross-branch-coordination）

**检查命令**

```powershell
# 1.1 读当前运行期事实面（只读文件）
Get-Content "D:\eureka_agent\test_reports\runtime_ports.json" -Raw
Get-ChildItem "D:\eureka_agent\test_reports" -Filter "runtime_ports_dev-*.json" |
  Where-Object { $_.LastWriteTime -gt (Get-Date).AddDays(-2) } |
  Select-Object Name, LastWriteTime

# 1.2 读 offset 登记表尾部（计划面）
Get-Content "D:\eureka_agent\test_reports\instances\OFFSET_REGISTRY.md" -Tail 30

# 1.3 共享面 owner 现状（只读 TCP 表，不建连）
foreach ($p in 4096,8770) {
  Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue |
    Select-Object @{n='port';e={$p}}, LocalAddress, OwningProcess
}
```

**通过判据（可机判）**

| # | 判据 | 机判表达式 |
|---|---|---|
| 1-a | 与 f27 R9、f36 W6 的 live 窗口**不重叠** | 协同锚点文件存在且在案，且其中记录的 `window_start/window_end` 与本轮窗口区间交集 = ∅（字符串比较 ISO 时间即可） |
| 1-b | 对方 ack 显式在案 | 协同档中出现对方 ack 标记（`f27: ack` / `f36: ack` 各 1 次，非"沉默"） |
| 1-c | 本轮**不重启/不替换**共享核与桥 | 执行日志中 `start_dev`/`opencode serve`/桥 launcher 的启停计数 = 0（只 attach 消费） |
| 1-d | 共享面 owner 在执行前后不变 | 4096/8770 的 `OwningProcess` 集合前后 diff = ∅（若 4096 由本轮 offset 实例持有，则以其 owner 为唯一基准） |

**失败处置**

- 未取得 ack 或窗口重叠 → **停手**，不得"先跑再说"；按 `cross-branch-coordination` 落协同锚点 → 逐级请示 → 涉争面冻结。
- 需要重启共享核/桥才能跑 → **升级为人类裁决**（跨线影响全部分支），本轮任务不得自行执行。

**证据落点**：`test_reports/f34/w1_live/00_slot/coordination.md` + `preflight_owners_before.json` / `preflight_owners_after.json`

---

## 2. offset 实例（不得以 baseline 作 MDLT 前置门）

**检查命令**

```powershell
# 2.1 领用前三口 bind 实测（禁只看 netstat；W10 教训：幽灵套接字不可绑）
$N = <OFFSET>              # 例：40 → vite 5213 / cdp 9373 / api 23373
foreach ($p in (5173+$N), (9333+$N), (23333+$N)) {
  $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
  "{0}: {1}" -f $p, $(if ($c) { "OCCUPIED by " + $c.OwningProcess } else { "FREE" })
}

# 2.2 起实例（无窗旗标；本叶不执行）
#   python start_dev.py --offset <N>      （或既有 launcher，按 STARTUP.md）

# 2.3 就绪确认（只读）
Get-Content "D:\eureka_agent\test_reports\runtime_ports_dev-<N>.json" -Raw
```

**通过判据（可机判）**

| # | 判据 | 机判表达式 |
|---|---|---|
| 2-a | offset 未被占用且已登记 | 三口实测全 `FREE` **且** `OFFSET_REGISTRY.md` 新增本支线领用行（append 式，不改他人行） |
| 2-b | 实例就绪 | `runtime_ports_dev-<N>.json` 的 `ports.vite/cdp/api` == 计划值，**且**三口 LISTEN owner 一致（非幽灵） |
| 2-c | **不使用 baseline** | CDP 目标端口 ≠ 9333（`v4_probe.py` 默认拒绝 9333，除显式 `--allow-baseline`；**本轮禁止**使用该 flag） |
| 2-d | 单轮 ≤5min、装置有界 | 每案 `deadline` ≤300s **且** `--max-iterations`/`--deadline-s`（guard）或 `--deadline`（probe）非 0 |
| 2-e | 测试装置零可见窗 | 全部 spawn 调用带 `creationflags=0x08000000`；执行后 `Get-Process | Where-Object MainWindowTitle` 无新增窗口（人工确认 1 次即可） |

**失败处置**

- 端口 `OCCUPIED` → 换 offset（避开保留段 1~10、f17 保留段、近期已用槽），**不得**抢他人实例；
- 实例起不来 / CDP 不可连 → **不判产品红**，本轮判「当前不可判定」，登记原因（END 口径同 §4.13 器械自检）；
- 需要 baseline（9333）才能跑 → **拒绝**：baseline 是验收槽，不得作为 MDLT 前置门（f36 D4 语义）。

**证据落点**：`test_reports/f34/w1_live/00_slot/ports_before.json` / `ports_after.json` / `registry_append.md`

---

## 3. 核构建 M2/M3 部署态确认（只读）

**检查命令（按序，全部只读；**禁止启停核**）**

```powershell
# 3.1 先判核是否在运行——无监听即直接判「当前不可判定」，不得猜测
Get-NetTCPConnection -LocalPort 4096 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess

# 3.2 lease 事实面（文件只读）
Get-Content "D:\eureka_agent\modules\模块0_核适配层\data\logs\kernel_instance.json" -Raw

# 3.3 版本（仅在 3.1 有监听时；纯 GET，不写不启停）
curl.exe -s --max-time 5 http://127.0.0.1:4096/ | ConvertFrom-Json | Select-Object version
```

**M2/M3 源码基线（供比对，非判绿依据）**

| 构建面 | 文件:行 | 关键片段 |
|---|---|---|
| M2 Source 含 human | `opencode/packages/schema/src/cancel-reason.ts:7` | `Schema.Literals(["arbiter","engine","interrupted","human"])` |
| M2 Terminal | 同文件 `:47-64` | `frameId / state / cause / actor / confirmedAt / note? / tags? / reasonCode?` |
| M2 actor/state/cause 闭集 | 同文件 `:66-71` | `human → cancelled+human_terminated`；`guard → failed+(timeout|arbitrated)`；`subagent → cancelled+arbitrated` |
| M3 synthetic | `opencode/packages/opencode/src/tool/task.ts:292` | `synthetic: true` |
| M3 taskResult+frameId | 同文件 `:293` | `metadata: { taskResult: true, frameId: terminal.frameId }` |
| M3 cancelled 无 record 不伪造 | 同文件 `:275-282` | 直接 `return`（`parent not notified`） |

**通过判据（可机判）**

| # | 判据 | 机判表达式 |
|---|---|---|
| 3-a | 核在运行 | 4096 有 LISTEN 行，且 lease `pid` == 该 owner |
| 3-b | 版本可读 | `GET /` 返回 `version` 非空字符串，且记录到证据（与 `opencode/packages/opencode/package.json` 的 `1.18.11` 对比，**不同不等于红**，只登记实际值） |
| 3-c | M2 运行期生效 | 一次真实 terminate 的响应 `record.frameId` 为 `trm_*` 形态，且 `(actor,state,cause)` 命中 `cancel-reason.ts:66-71` 的合法集 |
| 3-d | M3 运行期生效 | 被终止的后台 task 在父会话留下 `taskResult=true` 且 `frameId` == 3-c 的同一值（**每一步都是等于比较，不接受"看起来有"**） |

**失败处置**

- 3-a 不成立 → 本轮判**当前不可判定**；**不得**自行起核（需人类窗口 + 协同通告）。
- 3-b 可读但 3-c/3-d 无样本 → 判**当前不可判定**；T3 的投影只能到 `unknown`，**不得判绿**。
- 3-c/3-d 与源码闭集冲突（例如出现 `actor=guard` 却 `state=cancelled`）→ **产品红 + 契约一致性缺陷**，登记 GN-004。

**证据落点**：`test_reports/f34/w1_live/01_kernel/kernel_probe.json`（含 3.1 原始行、lease 全文、version、record 样本）

---

## 4. guard 短窗口参数（实测命令）

**检查命令（先只读自证参数存在，不对真核执行）**

```powershell
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\f34_hang_guard.py" -Pattern "--window-ms|--tick-ms|--grace-ms|--confirm-ms|MIN_HANG_WINDOW_MS"
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\f34_eureka_guard.py" -Pattern "_build_parser|--no-repacing|--no-parent-fallback"
python "D:\eureka_agent\modules\模块0_核适配层\f34_hang_guard.py" --help    # 只打印，不运行
```

**已核实的参数表（本叶只读核对结论）**

| 参数 | 行 | 默认 | 备注 |
|---|---|---|---|
| `--window-ms` | `f34_hang_guard.py:2385` | `900_000`（`:85`） | 下限 `MIN_HANG_WINDOW_MS=1_000`（`:91`），上限 `86_400_000`（`:92`） |
| `--tick-ms` | `:2386` | `5_000`（`:86`） | — |
| `--grace-ms` | `:2387` | `30_000`（`:87`） | 一次性过渡窗 |
| `--confirm-ms` | `:2388` | `5_000`（`:88`） | 终止后确认 idle |
| `--stale-factor` | `:2389` | `3`（`:89`） | blind 判定 |
| `--deadline-s` / `--max-iterations` | `:2402` / `:2401` | `0` / `0` | **必须给非 0** |
| `--no-stream` | `:2406` | off | 仅诊断；根终止无 stream 时 fail-closed |
| eureka 侧继承 | `f34_eureka_guard.py:1293` | — | `base._build_parser()`，短窗口参数全部可用 |
| eureka 专属 | `:1315` / `:1316` / `:1309` | — | `--no-repacing` / `--no-parent-fallback` / `--main-action-sidecar` |

**实测命令模板（不执行；占位符落地时指向 w1_live）**

```powershell
$WS = "D:\eureka_agent"
$OUT = "$WS\test_reports\f34\w1_live\T2"
New-Item -ItemType Directory -Force -Path $OUT | Out-Null

python "$WS\modules\模块0_核适配层\f34_eureka_guard.py" `
  --window-ms 8000 --tick-ms 3000 --grace-ms 500 --confirm-ms 2000 `
  --deadline-s 120 --max-iterations 40 `
  --root-session-id <ROOT_SESSION_ID> `
  --no-repacing `
  --events "$OUT\events.jsonl" --heartbeat "$OUT\heartbeat.json" `
  --pidfile "$OUT\guard.pid" --log "$OUT\guard.log"
```

**通过判据（可机判）**

| # | 判据 | 机判表达式 |
|---|---|---|
| 4-a | 短窗生效 | `heartbeat.config.windowMs == 8000`（非 900000） |
| 4-b | 有界退出 | guard 退出码 ∈ {0} **且** `heartbeat.stopReason` ∈ {`deadline_s`,`max_iterations`}，进程消失（`Get-Process -Id <guardPid>` 为空） |
| 4-c | 无残留 | `guard.pid` 指向的 PID 已不存在；无 `python` 子进程残留（按精确 PID 判定，禁按名） |

**失败处置**：参数被静默忽略（`heartbeat.config.windowMs != 8000`）→ **器械假红/假绿风险**，本轮判**当前不可判定**，先修装置；guard 未在 deadline 内退出 → 立即精确停止（`--stop` / 精确 PID），登记资源护栏事件。

**证据落点**：`test_reports/f34/w1_live/T2/`、`test_reports/f34/w1_live/T3/` 下的 `heartbeat.json` / `events.jsonl` / `guard.log`

---

## 5. T2 机判链（逐环；真实双叶）

**执行器**：`test_reports/f27/r9/t3t5/probes/v4_probe.py --case f34_t2`（只读引用，不改其源）

```powershell
$env:R9_CDP_PORT = "<9333+offset>"
$env:R9_KERNEL_BASE = "http://127.0.0.1:<kernelPort>"
python "D:\eureka_agent\test_reports\f27\r9\t3t5\probes\v4_probe.py" `
  --case f34_t2 --deadline 290 --case-window 30 `
  --out-dir "D:\eureka_agent\test_reports\f34\w1_live\T2"
```

**逐环判据（必须**全环**成立；任一环缺 → 当前不可判定）**

| 环 | 判据 | 机判表达式（禁开放描述） |
|---|---|---|
| T2-1 heartbeat | guard 已连 stream 且有活动 | `heartbeat.stats.activity_events > 0` |
| T2-2 stream 主源 | 活动来自核 SSE 主源 | `heartbeat.stream.mode == "stream"` **且** `heartbeat.stream.kernelSource != null` **且** `frames > 0` |
| T2-3 仲裁 | 静默叶被判 terminated 且确认 | `events.jsonl` 中存在 `kind=="arbitration" && status=="terminated"` 且其 `result.confirmed == true` |
| T2-4 帧同值 | 主进程 `/terminate` 响应 `record.frameId` == 事件 `terminal.frameId` | `record.frameId == event.result.terminal.frameId`（**字符串完全相等**，非前缀/包含） |
| T2-5 渲染层 | 目标节点进 terminated 桶 | 快照 `nodes[i].bucket == "terminated"` 且该节点 id == 目标会话 id |
| T2-6 零父 user | 父会话 user 增量 = 0 | `kernel_deltas.parent.new_user_messages` 长度 == 0 |
| T2-7 器械自检 | 8 项自检全 True | `self_check_report.ok == true` 且 `failed == []` |

**失败处置**

- T2-1/T2-2 不成立（无 stream / frames=0）→ **fail-closed**：不得判绿，也不得判产品红（装置面未就绪），判「当前不可判定」并记录（历史 B3 教训：`--no-stream` 曾致 frames=0 假绿）。
- T2-4 不等 → **产品红**（M2/M3 投影不一致）。
- T2-6 ≠ 0 → **H2=E 违规**（父收到 user message）→ 产品红；若新增消息 `synthetic=true` 且 `taskResult=true`，登记为**契约争议**交 GN-004，**不得**自行判绿。
- T2-5 缺失但 1~4 全绿 → 渲染层缺陷，登记但本轮判「部分达成」，不得算 C-f34-3 通过。

**证据落点**：`test_reports/f34/w1_live/T2/v4_f34_t2_<stamp>.json` + `T2/guard_stdout.log`

---

## 6. T3 机判链（逐环；≥depth2 真实链 + 原子终止帧父投影）

**执行器**：`v4_probe.py --case f34_t3`（前置：`precondition_nested_parent` 必须 matched）

```powershell
$env:R9_CDP_PORT = "<9333+offset>"
python "D:\eureka_agent\test_reports\f27\r9\t3t5\probes\v4_probe.py" `
  --case f34_t3 --deadline 290 --case-window 45 `
  --out-dir "D:\eureka_agent\test_reports\f34\w1_live\T3"
```

**逐环判据（全环成立）**

| 环 | 判据 | 机判表达式 |
|---|---|---|
| T3-0 前置 | ≥depth2 真实链存在且目标有后代 | `preconditions.precondition_nested_parent.matched == true` **且** `actual.depth >= 2` **且** `actual.descendant_count >= 2` |
| T3-1 逐层解链 | 每层各得一次终止 | `count(kind=="arbitration" && status=="terminated")` ≥ 目标层数（depth2 链 → ≥2） |
| T3-2 父只收 terminal 投影 | 无 parent fallback、无 `/prompt` | `events` 中 `parent_notification_fallback` 计数 == 0 **且** `parent_notification_skipped` 计数 ≥ 1 **且** 桥 `/prompt` 调用计数 == 0 |
| T3-3 零父 user | 父 user delta = 0 | `kernel_deltas.parent.new_user_messages` 长度 == 0 |
| T3-4 H1=A 原因对 | 终止原因与驱动方式匹配（**两种闭集，不可互代**） | UI 人点终止：`(actor,state,cause) == ("human","cancelled","human_terminated")`；guard 仲裁：`(actor,state,cause) == ("guard","failed","arbitrated")`；subagent 仲裁：`("subagent","cancelled","arbitrated")` |
| T3-5 后代同终态 | 所有后代也进终态 | `terminal_events` 覆盖目标子树全部 sessionId（差集 = ∅） |
| T3-6 器械自检 | 8 项自检全 True | `self_check_report.ok == true` |

> **口径冲突预先登记（重要）**：任务派发口径写「`cancelled` + `cause=human_terminated`」，而 `cancel-reason.ts:66-71` 规定该组合**仅在 `actor=human` 时合法**；guard 仲裁必须是 `failed` + `arbitrated`。因此 **T3 必须先声明驱动方式再套判据**：`v4_probe.py` 走「真实 UI 点击终止」→ `actor=human` → `cancelled+human_terminated` 成立；若改由 `f34_eureka_guard.py` 驱动 → 必须按 `failed+arbitrated` 判定。**混用即判据错误（器械假红）**。

> **口径覆盖注记（2026-11-03，append-only）**：本节 T3-1（全树 `count >= 目标层数`）与 T3-2（`skipped>=1`）**已被 `spec.md` 2026-11-03 两次口径收紧覆盖**——现行正本 = **目标子树逐层、每层 ≥2 条独立证据（arbitration / kernel_terminal / projection，按 `(session,face)` 去重）**，T3-2 = `delivered=true` + 零裸父消息 + `fallback_count=0`（`skipped` 仅记录）。本节 T3-3 判据（父 user delta=0）仍有效，但 artifact 无独立 `criteria.T3_3` 键，由 `T6_zero_parent_root_user_delta` / `T3_2.parent_delta` 承载。收口基准以 `spec.md` + `checklist.md §十八/§十九` 为准。

**失败处置**

- T3-0 不成立（历史两轮均如此：DOM 只到 depth2、depth3 不可见）→ 判**当前不可判定**（**不是产品红**）；改法见 `v4_probe.py` 的 `nested3` 提示词或改用 f34 侧 `create_t3_nested.py` 造链。
- T3-2 出现 fallback → **H2=E 违规 → 产品红**（这正是 2026-10-22 旧轮失败原因）。
- T3-4 组合非法 → 产品红 + 契约缺陷（GN-004）。

**证据落点**：`test_reports/f34/w1_live/T3/v4_f34_t3_<stamp>.json` + `T3/guard_stdout.log` + 必要时 `T3/depth_probe.json`

---

## 7. root-auto（**W1 同窗不做**，仅登记口径）

**判据（仅在后续 S5 残余窗口执行）**

| # | 判据 | 机判表达式 |
|---|---|---|
| 7-a | 真实 provider / 真实核 | 事件中 `originSource == "synthetic_inherited"` **且** 非 fake provider（无 `fake` 标记、有真实 model id） |
| 7-b | root continuation 标记 | `syntheticContinuation == true` **且** `newTurn == false` |
| 7-c | fake 证据不得计入 | 证据 path 含 `root_auto/` 且 `summary.json` 的来源字段为 `fake` → **直接排除**，不得判绿 |

**当前状态**：`test_reports/f34/f34e/b6_live/root_auto/summary.json` 的 `syntheticContinuationMarked=false`，属 fake E-d 历史 → **当前不可判定**（人类批#2 裁决 #5）。

**失败处置**：直接用 fake 证据充当通过 → **假闭合**，按红线登记。**W1 同窗不执行本项**。

---

## 8. 红先证 + 器械自检（四类）

**8.1 红先证（两跑制，每案必留）**

| 跑 | 期望 | 机判 |
|---|---|---|
| RED（反事实） | 故意断言错误期望 | 进程输出含 `AssertionError`，退出码 ≠ 0 |
| GREEN（正向） | 正确期望 | 退出码 == 0，且断言数 > 0 |

**命令**：`python test_reports/f27/r9/t3t5/probes/v4_probe.py --selftest-judge`（离线、不触网、不触 CDP/核）；
f34 侧判据另用 `python -c "<assert>"` 形式两跑，RED/GREEN 各自落文件。

**通过判据**：`--selftest-judge` 输出的 `ok == true` **且** 其中每条 proof 的 `red.raised_assertion == true` 与 `green.passed == true` 同时成立。

**8.2 器械自检（四类，报结论前必须提交）**

| 类 | 自检项 | 机判（不成立 → 该案只能判「当前不可判定」） |
|---|---|---|
| reload 类 | 观测动作确实发生 | `timeOriginAfter != timeOriginBefore` **且** `navigationType == "reload"` |
| DOM 类 | 目标锚点存在 | `document.querySelector(<anchor>)` 命中数 > 0（命中数 0 时**禁止**报渲染缺陷） |
| 注入类 | 注入内容真实到达 | 注入串（含 nonce）在核侧消息/part 中可检索到（`count >= 1`） |
| 进程类 | 目标进程/端口归属一致 | 目标 PID 存在 **且** 端口 owner == 该 PID；IPv4/IPv6 双栈 owner 去重后集合大小 == 1（**禁用 `Select-Object -First 1`**） |

**失败处置**：任一类自检不成立 → 本案结论写「当前不可判定」，并按 AGENTS §4.13 登记器械假红/假绿风险；**不得**把器械问题报成产品红。

**证据落点**：`test_reports/f34/w1_live/02_selfcheck/{red.json,green.json,selfcheck.json}`

---

## 9. 零父 user message 硬判据（V10.3 H2=E）

**检查命令（对每个 T2/T3 案都跑）**

```powershell
# 父会话 user 消息前后计数（只读 sqlite；库路径见 AGENTS §4.7.1）
python - <<'PY'
import sqlite3, json, os
db = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(db)
sid = "<PARENT_SESSION_ID>"
rows = c.execute(
  "SELECT id, data, time_created FROM message WHERE session_id=?", (sid,)
).fetchall()
users = []
for mid, data, ts in rows:
    d = json.loads(data)
    if d.get("role") == "user":
        users.append({"id": mid, "created": ts,
                      "synthetic": bool(d.get("synthetic")),
                      "taskResult": bool((d.get("metadata") or {}).get("taskResult"))})
print(json.dumps({"parent": sid, "user_count": len(users), "users": users}, ensure_ascii=False))
PY
```

**通过判据（可机判）**

| # | 判据 | 表达式 |
|---|---|---|
| 9-a | 父 user 增量 = 0 | `after.user_count - before.user_count == 0` |
| 9-b | 无新增 user 行（逐 id 比对，防计数相等但内容替换） | `set(after.ids) - set(before.ids) == ∅` |
| 9-c | 无裸 prompt | 桥 `/prompt`（parent 目标）调用计数 == 0 |
| 9-d | root 侧同样为 0（H4=A 仅 root 自身 continuation 例外，且**本轮 T2/T3 不测 root 起搏**） | `root.user_count` 增量 == 0 |

**失败处置**：9-a/9-b 不成立 → **产品红**（H2=E 违规）。若新增行的 `synthetic=true && taskResult=true` 且 `frameId` 与 record 同值 → 仍属「父收 user 行」，登记**契约争议**（H4=A 仅允许 root 自身 continuation），交 GN-004；**不得**自行判绿。

**证据落点**：`test_reports/f34/w1_live/T2/parent_user_delta.json`、`.../T3/parent_user_delta.json`

---

## 10. 证据落点与目录规范

| 路径 | 内容 |
|---|---|
| `test_reports/f34/w1_live/00_slot/` | 协同档、offset 登记、端口前后快照 |
| `test_reports/f34/w1_live/01_kernel/` | 核探测（监听行 / lease / version / record 样本） |
| `test_reports/f34/w1_live/02_selfcheck/` | 红先证（red/green）+ 四类器械自检 |
| `test_reports/f34/w1_live/T2/` | `v4_f34_t2_*.json`、`events.jsonl`、`heartbeat.json`、`guard.log`、`parent_user_delta.json` |
| `test_reports/f34/w1_live/T3/` | `v4_f34_t3_*.json`、`events.jsonl`、`heartbeat.json`、`guard.log`、`parent_user_delta.json`、`depth_probe.json` |
| `test_reports/f34/w1_live/99_closeout/` | 三值表 + 未闭合项 + 回退点 |

**硬约束**

1. **不得**写入 `test_reports/f34/w0/**`（W0 离线基线，只读）；
2. **不得**写入 `test_reports/f27/**`（他支线写面，只读引用）；
3. 每份证据带 `stamp` + `offset` + `kernel_version` 三元标识，便于对账；
4. 结论汇总只允许三值：`已闭合` / `未闭合` / `当前不可判定`，**不得**使用"基本通过""看起来没问题"。

---

## 11. 三值速查（本轮结束时须原样填表）

| 项 | 本轮（离线） | 进窗口后判定所需 |
|---|---|---|
| R2-4 离线段 | **已闭合（离线段）** | — |
| T2 真机 | **当前不可判定**（未执行） | §1+§2+§3 满足 → §5 七环全绿 |
| T3 真机 | **当前不可判定**（未执行） | §1+§2+§3 满足 → §6 七环全绿 |
| root-auto 真实路径 | **当前不可判定（fake 不代）** | 移出 W1 同窗，S5 残余 |
| C-f34-3（双通道全绿） | **未达成** | T2+T3 全绿且 root-auto 另行闭合 |
| CP-f34-2 | **未闭合** | 同 C-f34-3 + 人类 final |

---

## 12. 2026-11-02 运行期复核补记（append-only；更正 §0 旧状态）

> 本节由 GL-S5-W1-INFRA / f34 叶于 2026-11-02 20:1x **只读**复核；未连接 4096/8770、未启停任何进程。**§0 的「核未运行 / lease degraded」为 2026-11-01 时点口径，已过期，以本节为准。**

| 项 | 2026-11-01（§0 旧口径） | **2026-11-02 20:1x 实测** |
|---|---|---|
| 共享核 4096 | 无监听；lease `pid=16972` 不存在、`state=degraded` | **在运行**：owner **34132**（opencode.exe，parent 8348 = kernel_guardian，created 2026-11-01 20:00:52）；lease `state=ready` / `actualPort=4096` / `pid=34132` / `guardPid=8348` / `adopted=false` / `fallback.used=false` / `generation=2` / `asOf=2026-11-02T20:13:34+08:00` |
| 运行中核构建 | 未确认 | **`0.0.0-dev-202610240406`**（dist `package.json` version + exe 176,447,488 B / mtime 2026-10-24 12:07:24，与 M13 部署记录同尺寸） |
| M2/M3 运行期 | 当前不可判定 | **仍为「当前不可判定」**——**抽样**只读扫描 21 个最近会话 4316 parts + 21 个 terminate/cancel 主题历史会话（≤800 parts/个）**0 条**结构化 `cancelReason`/`frameId`/`taskResult` 记录；非全库扫描（边界与方法 → `KERNEL_M2M3_READONLY_METHOD.md §1.6/§2.2`） |
| 共享桥 8770 | 在运行（pid 12320） | 在运行（owner **12320**，created 2026-11-01 16:48:47） |
| offset | offset 14 已释放 | **24（5197/9357/23557）与 26（5199/9359/23559）FREE**；**25 被未登记实例占用**（owner 34368/33068，2026-11-02 20:16 起） |
| 资源门 | 未采 | `avail ≈ 10497MB` ≥ 6144 |
| 核库落点 | 按 `opencode-dev.db` 查 | **运行中核写 `opencode.db`**（实时）；`opencode-dev.db` 自 2026-10-29 起无新数据 → 在该库查 M2/M3 = **假阴** |

- 结论不变：**T2 / T3 / root-auto 仍为「当前不可判定」**；本节只更正环境事实，**不构成任何通过判定**。
- 窗口申请单 = `test_reports/f34/w1/WINDOW_REQUEST.md`（未执行，待 D5 第二段授权）。
