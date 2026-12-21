# MB-2-live · Profiler live 臂（report_live.md）

**AD-1 意图对齐（首段，必读）**：本叶服务 **FC-MB-2** 的 live 增量——回答「终止发生时，100ms 究竟落在
render / commit / layout / paint 的哪一段」，而不是再报一个笼统端到端数字。四问：①**回答哪个设计问题**——
终止卡的 100ms 属哪一段（fixture 轴已证判据可执行，本叶负责看**真实实例**能否产出该 trace）；②**服务谁的
哪个决策**——服务 **IS** 的段优化与底座选择、以及 INT 的归因对账；③**若结论翻转会改变什么**——若真实大头在
commit/layout 而非 render，IS 优化优先级会从「减少重渲」转向「提交/布局切分」；④**是否仍是输入而非 gate**——
是：本叶只产出 live 采集基线与可复算证据，不作准入、不判产品红绿。

---

## 一、三值状态（artifact / 叶）

| 轴 | adapter | artifact | 理由（一句） |
|---|---|---|---|
| **noop 臂（live）** | `PASS`（exit 0） | `PASS` | 真实 CDP 采集：开关置位 + reload 成立 + 静置窗 delta=0 → `commit_count=0`；器械自检（sentinel 差分）成立 |
| **state_only 臂（live）** | `PASS`（exit 0，脚本不注入） | `UNDECIDABLE(no_injection_surface)` | 产品无「只读改单节点 status」注入面；不点击冒充、不写 store |
| **terminal 臂（live）** | `PASS`（exit 0，脚本不注入） | `UNDECIDABLE(no_terminal_event_available)` | 无不发 prompt/不改产品的真实终止事件源；`frame_emit` 源存在（`EurekaAgentService.ts:5583`）但实例 idle 未触发 |

**三值结论：`未闭合`**（live 段分解）。FC-MB-2 的「≥1 条**可区分 render/commit/layout** 的 trace」
**未被本 live 增量满足**：noop 是控制 trace（无段分解），terminal/state_only 为 `UNDECIDABLE`。
fixture 轴（MB-2 既有）仍是唯一段分解证据。

## 二、环境事实（本叶实测，2026-11-15）

- `env_manifest_live.json`：`env_id=594cc592`；offset 52；vite 5225 / **CDP 9385** / api 23385；main pid **30016**。
- LISTEN owner 实测：9385→pid 30016(electron)、5225→28604(node)、23385→30016；共享核 4096→13844、桥 8770→13364；
  人类 Cherry 23333→27940（**未触碰**）。
- 三方对账：`runtime_ports_dev-52.json.cdp=9385` == 页 URL 端口(5225 为 vite) == LISTEN owner 9385/pid 30016 ==
  manifest `main_pid=30016` → `instance_owner_three_source=true`。
- 资源：运行前 `avail=10801MB`（≥6144）、本进程 `self_rss=31MB`（<1024）。
- **未**改产品代码/契约/默认开关、**未**改 DB、**未**发 prompt、**未**动 4096/8770/23333。

## 三、三臂结论

### 3.1 noop（必做，PASS —— 空控制，非接线验证）
- 采集：`Page.addScriptToEvaluateOnNewDocument` 置 `globalThis.__eureka_f02_instrument=true`（产品既有只读开关）
  + `Runtime.evaluate` 置当前文档 → `Page.reload` → settle **7.47s**（`timeOrigin` 1794739599566.8→1794739723279.2，
  `readyState=complete`，锚点 trigger=1/panel=2）→ 静置窗 **426.7ms**。
- 结果：`window_delta_marks=[]`、`commit_count=0`、`noop_quiet=true`、`__f02TermId=null`。
- 器械自检：sentinel 差分（pre/post-reload 各一次）证明读/差分管不恒空；**另做 noop 判据红先证**：
  注入假 `commit` mark → 判据必须报 `commit_delta=1`（RED），删除 → 归 0（GREEN）。
- **口径限制（reviewer 校正）**：noop PASS 是**空控制**，只证「该窗口无状态变化」。因 mark 受 `__f02TermId`
  门控（仅终止时设置），「空」在结构上被保证；它**不验证** `f02Mark/r12Mark` 的产品接线（sentinel 与假 commit
  都是器械自检、绕过产品插桩门）。不得把 noop PASS 当 FC-MB-2 段分解或插桩接线证据。

### 3.2 state_only（必做，UNDECIDABLE(no_injection_surface)）
- 探测（reviewer 校正后精确化）：**存在写/合成注入面**——`window.store`（`store/index.ts:169`）与
  可派发的 `eureka:cluster-terminal` 合成事件（`useClusterTreeActions.ts:392`）。
- 但**无「只读」单节点 status tick 注入面**：写 store / 派发合成终止事件 / 鼠标点击都不是**只读状态 tick**，
  且派发合成终止事件等于伪造事件（禁止）。故按纪律不冒充。
- 结论：`UNDECIDABLE(no_injection_surface)`（token 沿用任务口径）；证据
  `state_only.blocked.json#checks[injection_surface_probe]`（含写面和 `readonly_surface_present=false`）。

### 3.3 terminal（尽力做，UNDECIDABLE(no_terminal_event_available)）
- reload 后 `__f02TermId=null`、`__f02m={}` → 无真实终止事件。
- 不发 prompt：会写入实例 DB（与 MB-1 还原的 8430 行冲突）；不手写假事件、不伪造 trace。
- **`frame_emit` 源存在（reviewer 校正）**：主进程 `EurekaAgentService.ts:5583` 的
  `logger.info('F20 terminal frame emitted', { childSessionId, ..., atMs })` 就是 frame_emit 来源（键
  `childSessionId`、时间 `atMs`）。本实例 `dev52_stdout.log` 中该行 **0** 次（idle，无终止事件）。
  因此**唯一阻断是「无真实终止事件」**；若取得真实终止，`__f02m` 的 10 个渲染 mark + 该日志行的 `frame_emit`
  外接合并，**有可能凑齐 11/11**（需真跑验证，不得假设）。
- 结论：`UNDECIDABLE(no_terminal_event_available)`；证据 `terminal.blocked.json#checks` + `frame_emit_source`。

## 四、段分解数值 / abs_err / commit_count

| 臂 | render | commit | layout | label | iso | paint | sum | total | abs_err | commit_count |
|---|---|---|---|---|---|---|---|---|---|---|
| noop | null | null | null | null | null | null | null | null | null | **0** |
| state_only | null | null | null | null | null | null | null | null | null | **null**（无 trace） |
| terminal | null | null | null | null | null | null | null | null | null | **null**（无 trace） |

- `abs_err` 未产生：live 无可用段 trace（spec：缺必需 mark → 不做段分解，不硬凑）。
- `commit_count`：noop 真实 0（合法）；其余无 trace → `null`，不伪造成 0/1。
- `commit_count` 口径警示：`__f02m` 为 **first-only**，未来 terminal/state_only trace 的 commit 计数应写
  `null + reason("marks_first_only_not_countable")`，除非有独立 commit 事件源（见 `segment_map_live.md §五`）。

## 五、mark 实测清单（实到 vs 必需 11）

| 项 | 值 |
|---|---|
| 必需 mark | `frame_emit / stream / store_pre / store_post / render_start / render_end / label_end / label_layout / iso / commit / paint`（11） |
| live 窗口实到 | **0 / 11**（`__f02m` stage 数 0，`mark_counts={}`） |
| `__f02TermId` | `null` |
| `frame_emit` | 源 = 主进程 `EurekaAgentService.ts:5583` `'F20 terminal frame emitted'`（字段 `atMs`，键 `childSessionId`）；dev52 stdout 该行出现 **0** 次（idle，无终止） |
| 产品可写 stage（源码盘点） | `evt / stream / route_chunk / route_dedicated / shell_start / shell_end / render_start / render_end / probe_skip / vm / commit / paint / handle / bridge / settle / store_pre / store_post / canvas_start / canvas_layout / canvas_end / iso_start / iso_layout / iso_end / panel_start / panel_end / cube_start / cube_end / label_start / label_layout / label_end` |

> 结论：不是「mark 全到但拼错」，而是**本窗口根本没有事件驱动 mark**（实例 idle，无终止事件）。
> 段归属脚本未变（fixture 轴已红先证）；live 缺的**只是真实终止事件**——`frame_emit` 源（主进程日志）本身存在，
> 但需有终止事件才会写行。

## 六、器械自检证据（不得只看「已检查」）

`instrument_self_check_live.json`：

- CDP：`ws://127.0.0.1:9385/devtools/page/55FC64751F4BDA1E8A25D8D9D36499AC`；`timeOrigin` 前/后并记，`changed=true`。
- 开关：`addScriptToEvaluateOnNewDocument` + `Runtime.evaluate`；`instrument_flag_after_reload=true`；
  `product_code_modified=false`；结束后 `Page.removeScriptToEvaluateOnNewDocument` + 清 flag。
- 读/差分管自检：sentinel 写入 → 差分必须命中 → 删除；**pre-reload 与 post-reload 各一次**均成立；
  `read_pipe_ok` 由实际结果计算（非硬编码）。
- **noop 判据红先证（新增）**：注入假 `commit` mark → 判据报 `commit_delta=1`（RED）→ 删除 → `0`（GREEN）；
  `oracle_not_constant_true=true`。假 mark 属器械自检、已清理。
- DOM 观测发生性：reload 后 `readyState=complete`，锚点 `trigger=1 / panel=2`（命中数 > 0）。
- `frame_emit` 源扫描：needle=`F20 terminal frame emitted`（**不是**字面 `frame_emit`），`EurekaAgentService.ts:5583`，
  字段 `atMs`/键 `childSessionId`；本实例 count=0（另 1224 行 `F20-MIRROR-DIAG seed` = idle 佐证）。
- 六值不落空：noop PASS / state_only UNDECIDABLE / terminal UNDECIDABLE 均有 reason。
- fixture 轴红先证不变：`profiler/redfirst_profiler.json`（RED=AssertionError / GREEN=PASS）。

## 七、墙实值 + 九件套

- adapter：`test_reports/_harness/test_entry_adapter.py`，case `mb2_live_all`，**PASS / exit 0**。
- case `wall_actual=12.482s`（whole 总 12.5s；case 墙 120s / whole 墙 300s，`wall_violation=false`）；
  审批：`--approved-overrun --approval-ref human-20261115-MB-live-300`。
- 代码级墙：case deadline 100s（脚本内）+ adapter 120s；step 30s；stall 30s；RSS≤1024MB；avail≥6144MB；finally 关连接。
- 九件套齐：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt /
  resources.json / orphans.json`（最终证据目录 `test_reports/f701a/mb/runs/20261115T104842Z_mb2_live/mb2_live_all/`）。
- `orphans=[]`；`stderr.log` 空。

## 八、残差 / 未闭合项 / 阻塞门（缺什么、需要谁）

| # | 项 | 状态 | 缺什么 | 需要谁 |
|---|---|---|---|---|
| 1 | live 终止 trace | `UNDECIDABLE(no_terminal_event_available)` | 一条**真实**终止事件（不改产品/不发 prompt） | MB lead / IS/产品侧提供真实终止触发窗口 |
| 2 | live `frame_emit` | **源存在**（`EurekaAgentService.ts:5583` `F20 terminal frame emitted` / `atMs`）；本实例 0 行 | 一条真实终止事件（触发该行） | MB lead / IS/产品侧提供真实终止触发窗口 |
| 3 | live `state_only` | `UNDECIDABLE(no_injection_surface)` | 只读「单节点 status tick」注入入口（现有 `window.store`/合成事件是写面，不可用） | 产品侧/IS |
| 4 | 若改走 prompt 驱动终止 | **未采用** | 会写实例 DB（与 MB-1 8430 行冲突）；且需真实终止确实触发 10 个渲染 mark | 人类显式授权（且需解决 DB 冲突） |
| 5 | `commit_count` first-only | 已登记口径 | 独立 commit 事件源 | 产品侧（`__f02seq` 需 `EUREKA_F02R9B_SEQ='on'`，上限 32） |

**不是 gate**：本叶不阻断 TX/BP/IS 设计起步；**不写产品红/绿**；`UNDECIDABLE` 一律未落成「通过」。

## 九、复算命令

```text
$utc = <utc>
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f701a/mb/profiler/live/capture_trace_live.py ^
  --script-arg --arm --script-arg all ^
  --script-arg --out-dir --script-arg test_reports/f701a/mb/runs/${utc}_mb2_live_repro/deliverables ^
  --cwd D:\eureka_agent ^
  --case-id mb2_live_all ^
  --evidence-dir test_reports/f701a/mb/runs/${utc}_mb2_live_repro ^
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 ^
  --approved-overrun --approval-ref human-20261115-MB-live-300
```

> `--out-dir` 指 scratch：复算**不覆盖**受审的 `profiler/live/**` 产物（reviewer finding R1 的修复口径）。

预期：adapter `PASS`/exit 0；`ARM_STATUS noop PASS`；
`state_only UNDECIDABLE(no_injection_surface)`；`terminal UNDECIDABLE(no_terminal_event_available)`。

## 十、审查驱动修正（independent review → fixes）

首轮独立复核（`runs/review_mb2_live/review_note.md`）判「statuses not inflated，但 evidence 有缺陷」，
已修正并留痕：

1. **`frame_emit` 假阴性**：原脚本用字面 `frame_emit` 当 needle（产品用 `F20 terminal frame emitted`）→ 改成正确 needle，
   并在报告/segment_map 更正「产品无发射点」为「源存在（`EurekaAgentService.ts:5583` / `atMs`），本实例 0 行 = 无终止」。
2. **state_only 断言过宽**：原称「无注入面/仅两个全局」→ 改为「存在 `window.store` 与可派发 `eureka:cluster-terminal`，
   但均为写/合成面，非只读 status tick」；`ok` 由计算结果决定，不再硬编码。
3. **器械自检硬编码**：`read_pipe_ok` 改为实算；新增 **noop 判据红先证**（假 commit → RED → 删除 → GREEN）。
4. **noop 假绿风险**：明确 noop 是**空控制**，不验证 `f02Mark/r12Mark` 接线（`noop_arm_interpretation`）。
5. **`--arm` 被忽略 / 复跑覆盖受审产物**：`--arm` 现在按臂写出；新增 `--out-dir`，复算走 scratch。

第二轮独立复核（同一 reviewer 续接）剩余项已修：

6. **stale 文案**：§一 terminal 行仍写「`frame_emit` 产品从不发射」→ 已改为「源存在、实例 idle 未触发」，与 §3.3 一致。
7. **同义反复检查**：`cluster_terminal_event_dispatchable = typeof window.dispatchEvent==='function'`（浏览器恒真）
   → 删除；改为源码引用 `useClusterTreeActions.ts:392` + 明确「window.dispatchEvent 不作产品面证据」。
8. **字面常量检查**：`readonly_surface_present` 改由显式候选探测结果计算（`present_readonly`）；
   `terminal_event_present` 由 `emitted_terminal_frame_count>0 or term_id!=null` 计算；noop `observed` 由
   `settled && flag && read_pipe_ok` 计算（不再沿用 analyze_trace 的固定 True）。

## 十一、口径声明

- **MB-2 live 增量未闭合**（FC-MB-2 的 live 段 trace 未取得）；MB-2 fixture 轴结论不变。
- 只读产品；写面仅 `test_reports/f701a/mb/profiler/live/**` 与 `test_reports/f701a/mb/runs/**`；
  未写 `.eureka/**`、`public/**`、产品源码、根 `AGENTS.md`、`current-note.md`、`.anchors/**`。
- 未使用真实 provider；未改模型；未改 DB。
