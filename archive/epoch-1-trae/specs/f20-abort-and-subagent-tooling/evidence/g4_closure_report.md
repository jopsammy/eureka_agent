# F20 支线 G4/P2' 收口报告（G4 收口执行者 · 2026-10-06 晚）

> 执行体：F20 G4/P2' 收口执行者。目标 = 跑已校准的 `w6_p1p2.py` 把「P2' 双面收敛一致」判到绿，或如实报「当前不可判定」。
> 纪律：不改产品代码（cherry src 零触碰）；探针校准逐处留痕；I8 两跑红先证；「当前不可判定」为合法结论，不硬判绿。
> 证据根：`test_reports/f20_live/wave/**`；本报告：`evidence/g4_closure_report.md`。

---

## 〇、最终判定（先说结论）

| 项 | 判定 | 依据 |
|---|---|---|
| **G4 = P2' 双面收敛一致** | **当前不可判定** | 三次场景构造失败（run2/3/4 `ready-wait` 未就绪）——无法执行「停止点击」⇒ P2' 判据链（sub_terminal / 子视图上屏 / M(C) 同窗）不可达。归因证据见 §三。 |
| **CP-F20-3** | **当前不可判定** | G4 缺；且本轮 G1/G2/G3 亦未测得（三跑均未通过场景就绪门，无 stop 点击、无 I8 判定执行）——**不存在可引用的本轮数字**，不以历史数字冒称。 |
| G1 = P1' | 本轮未测得（场景阻断） | 同上。run1（唯一到达 stop 点击的轮次，18:39）P1' 收敛样本在案（首零 0.9s / 确认样本 5.9s，见 §四校准#2），但该轮在子视图段因探针 JS 语法缺陷崩溃，未进入判据计算。 |
| G2 / G3 | 本轮未测得（场景阻断） | 同上。 |

**一句话归因**：三次场景构造失败同因——**桥（U0，pid 23168）对「桥→客户端」面的事件中继在并行活测重载下产生分钟级滞后**：核侧回合正常执行并完成（子会话消息采样证实），但 cherry 主进程/渲染层收到子会话事件迟到 2~17 分钟，委派区 DOM 直到核回合结束后才物化，就绪门（live busy≥2 ∧ 暂停钮 ∧ 委派 DOM）永远无法同时成立；探针按设计拒绝带病继续（正确行为，未硬判绿）。

---

## 一、前置自检（2026-10-06 18:38-18:39）

证据：`w7_preflight.json`（本执行者新建 `w7_preflight.py`）。

| 项 | 结果 | 证据 |
|---|---|---|
| 端口 owner（5173/4096/8770/9333，IPv4/IPv6 双栈全列 + owner 去重） | renderer=**5168** / core=**32164**（=主线程交接 pid）/ bridge=**23168**（=主线程交接 pid）/ cdp=**21836**；单栈单 owner | `w7_preflight.json` ports |
| 核 4096 `/api/health` | **200** `{"healthy":true}`；`/config` 模型抽验 `eureka -> Cherry-deepseek/deepseek-flash`（A-4 阻断已解除） | 同上 + 直查 |
| 桥 8770 `/healthz` | **200**（pid 23168，uptimeMs 1821912） | 同上 |
| `prepare()` 前置面 | `onboarding-completed='true'`（**无需处置**）；hash 空 → w6 自带导航 `#/agents`；textarea=2 | `w7_preflight.json` onboarding |
| CDP 9333 | prewarm + `connect_over_cdp` 通过（146.0.7680.188）；双 SSE 探针（核直连 / 桥两跳）均见 `server.connected` | `wdiag3.py` 输出 |
| dev 窗口可见门 | run1 恢复（SW_RESTORE）；后续轮 `already_visible` | 各轮 REC.i7.dev_window |

**未杀/未重启任何进程**（全程遵守）。

---

## 二、逐次运行记录

### Run 1（18:39:11 起，t≈45s 到达就绪，崩溃于子视图段）

- **场景构造：成功**——`ready: children=3 busy>=2 deleg=1/1`（t=37.4s）；真实点击暂停 t_click=216064；收敛观测在案。
- **崩溃**：`SUBVIEW_STATE2_JS` **语法错误**（校准引入的探针缺陷）：`...slice(0, 260) });` 多一个 `)`（node --check 实锤：`SyntaxError: Unexpected token ')'` 于该行）。**产品无涉**。
- 处置：修复（§四校准#1）；run1 部分证据先防覆盖复制 → `w6_p1p2_run1_1840.json`。
- 附带观测：收敛确认样本受渲染层主线程阻塞迟到（dt 0.9→5.9 均为 0）→ 触发校准#2（收敛时刻归属首零样本）。

### Run 2（18:43:38 起，18:52:17 止）——场景构造失败 #1

- **形态**：`ready-wait n=3 busy=2 deleg=False pause=True`（18:45:44-18:46:15）→ busy 归零后 `deleg=False` 至窗末；`verdict=当前不可判定：并发场景未就绪`。
- **核侧真值**：3 子会话创建（18:45:13-16）、运行至 ~18:46:38；task parts 三连（bg/bg/fg）全部 completed（`kernel_task_parts_background` 实查）。
- **cherry 主进程面**：全程 **零事件**——`Eureka turn watchdog fired (no events in idle window)` 18:46:43 → reconcile 18:46:44；无 `subagent-start` 处理、**无子会话登记**（18:54 查 DB = 空）。
- **迟到补齐**：19:02:34-19:03:27 事件被补投（`[probe] delivered` + `Governance child session registered` ×3，DB 行 created 19:02:34/46、19:03:27）；触发点 = 并行执行体 **blackbox `bb-probe` 导航**（19:02:00 `/#/agents`）+ 会话视图重订阅（`[DBG-U6] ipc subscribe` 19:02:01、`GetHistory` 19:02:02）→ 恢复重放路径。滞后 ≈ **17 分钟**。
- **证据**：app 日志（见 §三）；`wdiag25_after_run2.json`（18:54 DB/DOM 实勘：delegation DOM 缺席 + 子会话零登记）。
- ⚠️ **O-7 部分复现（如实登记）**：run2 详档 `w6_p1p2.json` **未先防覆盖即被 run3 重跑覆盖**（同档名），全量 JSON 不可再取；关键字段已在此前诊断读取中留存（会话 id / 样本 / 日志行 / DB 核查），不掩。

### Run 3（19:11:10 起，19:19:02 止）——场景构造失败 #2

- **形态**：`n=3 busy=3`（19:12:32）→ `busy=1`（19:13:05）→ `busy=0` 后 `deleg=False` 至窗末；同 verdict。
- **cherry 主进程面**：仍零事件——watchdog `no events in idle window` 19:13:26 → reconcile 19:13:29；无登记（19:19 查 DB = 空）。
- **迟到补齐**：19:22:44 经 **kernel mirror reconcile** 登记 3 行（`Kernel mirror session registered` + `already registered (idempotent hit)`）；滞后 ≈ **11 分钟**。
- **证据**：`w6_p1p2_run3_1919.json`；`w9_three_strike_evidence.txt`（子会话消息采样 + 迟到登记日志行）。

### Run 4（19:25:57 起，19:40:17 止）——场景构造失败 #3（最接近的一次）

- **特殊过程**：起跑即遇 **F19 并行执行体持 CDP 锁**（`f19-e9-nest2`，19:22-19:32，age 611s 判 stale 后破锁）——并行占用的直接书证。
- **形态**：`n=3 busy=3`（19:33:45 / 19:34:17）→ `busy=0`（19:34:48）→ **`deleg=True` 首现于 19:35:49（此时 busy=0、pause 转瞬即失）** → 就绪门（busy≥2 ∧ pause ∧ deleg 同时成立）永未满足。
- **核侧真值**：主会话 19:33:12 创建、**回合 19:34:32 已完结**；3 子会话 19:33:19-21 创建、19:34:22-27 完结；子会话消息采样 = 三连计数任务全部正常执行（逐行数字，采样见 `w9_three_strike_evidence.txt`）。
- **桥→客户端面直接观测（w8 被动观测器，独立 SSE 客户端）**：run4 家族事件 **3021 条**；子会话 `session.created` 到达客户端面时刻 vs 核创建时刻：afb8 **19:35:23 vs 19:33:19（滞后 2m04s）**、aa88 **19:35:33 vs 19:33:20（2m13s）**、44d **19:37:12 vs 19:33:21（3m51s）**；`subagent-start` 到达时刻（19:35:23/33、19:37:12）与 cherry 登记时刻**逐秒一致** ⇒ 事件不丢、只是**滞后**；cherry 主进程按到达即处理。
- **负载相关**：run4 回合窗（19:33-19:34）桥 `units/touch` 风暴 **10,499 → 14,205 次/分钟**（最高峰）；19:35 起回落 ~800-950/min，滞后同步于 19:35 起泄洪。桥日志已 434MB。
- **证据**：`w6_p1p2_run4_1940.json`；`w8_sse_watch_1922.jsonl`（观测器全量 1.37MB，19:25:37-19:41:37）。

**三连败成立**（run2/3/4 连续三次场景构造失败，同因），按任务令报「当前不可判定 + 归因证据」。

---

## 三、归因证据链（三层对照）

| 层 | 观测 | 结论 |
|---|---|---|
| ① 核侧真值（HTTP 直查） | 三轮均：主+3 子会话创建/运行/完结正常；子会话消息采样 = 计数任务正常执行（无讨价还价、无拒绝）；`/session/status` busy 循环正常 | **被测系统能力面正常**；失败不在核 |
| ② 桥→客户端面（w8 观测器 + 桥日志） | run4：子会话事件到达客户端面滞后 2-4 分钟（不丢、按序泄洪）；滞后窗与 touch 风暴峰（10-14k/min）重合，风暴回落后滞后泄洪；run2 滞后 17 分钟、run3 ≈11 分钟（经 mirror reconcile 补登记） | **事件中继滞后 = 直接根因**（桥侧） |
| ③ cherry 主进程面（app 日志） | run2/3 回合内 **零事件**（watchdog no-events）；无 `global event dropped`（事件根本没到 GES）；无 GES 断连日志（连接名义存活）；run4 按到达即处理（登记时刻==事件到达时刻） | cherry 侧**无缺陷迹象**——上游不来，非下游吞 |
| ④ 环境负载面（桥日志统计） | `units/touch` 风暴自 ~18:39 持续（峰值 10-14k/min），检查点回放环每 ~2.5min 循环（`restart_r3→…→health_check` 全套），F19 e9-nest2 持 CDP 锁 10 分钟，并行 E9R3 嵌套委派链 + 并行会话同窗运行 | 共享 dev 实例处于**并行活测重载**——与 O-2/A-2 慢性病同族 |

**机制候选（留给 U0/桥侧确认，探针侧不可再下钻）**：桥单进程内 SSE 中继线程在重载下受 GIL/队列背压/核流背压影响而节流（桥自身有「有界 dropping 队列 + 写协程」背压设计，见 `u0_http_bridge.py:1517+`；本观测显示的是**滞后泄洪**而非丢帧——中继任务被挤压的形态）；精确微机制需桥 owner 复核。

**为何就绪门无法绕过（证明探针未误判）**：就绪门要求 live `busy≥2 ∧ 暂停钮 ∧ 委派 DOM` 同时成立——这是「停止一个**正在运行**的回合」的语义前提。滞后使 DOM 证据晚于核回合完结（子会话运行 ~60-70s ≪ 滞后 2-17min），故：
- 若放宽（e.g. 在 busy=0 时点停止）⇒ 级联停的是已完结回合，G3 的 `human_aborted` 全量终态**结构性不可达** ⇒ 即使放行也是假绿。
- run4 实证「deleg=True 时 busy=0」——正是该结构性错位的最接近形态。**不放宽是正确行为。**

---

## 四、探针校准留痕（逐处 改前/改后）

文件：`test_reports/f20_live/wave/w6_p1p2.py`（18:43 保存；产品代码零触碰）。

**#1 SUBVIEW_STATE2_JS 语法修复（必改——run1 崩溃根因）**
- 改前（18:43 前，主线程校准引入）：
  ```js
  return { readonlyBadges, subviewBack, statusTexts: headings, chips, leafScan,
           head: (document.querySelector('main') || document.body).textContent.replace(/\s+/g, ' ').slice(0, 260) });
  })()
  ```
- 改后：末行 `});` → `};`（多余 `)` 移除）。验证：`node --check` 四段 JS 全 rc=0（STALL/MARKER/SUBVIEW/calib_dump）。
- 影响：修复 run1 崩溃；不改任何判据语义。

**#2 P1' 收敛时刻归属校准（器械假红修复）**
- 改前：`conv["t_conv"] = round(time.time() - t_click_wall, 3)`（= **确认样本**的墙钟时刻）。
- 改后：`t_conv = zero_since_dt`（= **首个零滞留样本**时刻；另存 `t_conv_confirm` 供复算）。阈值（≤2s）与「连续两拍零滞留」要求**不变**。
- 依据：run1 实证 stall_n 首样本（dt=0.9s）即为 0，但确认样本因渲染层主线程阻塞迟到至 dt=5.9s——原口径把**观测者采样延迟**计入收敛时延（器械假红类）。此修复把收敛时刻归属回「UI 首次确证无滞留」的保守上界，不放松判据。
- I8 两跑：判据函数未动（RED=反事实断言期望 AssertionError；GREEN=正向断言），仍由 `red_first` 执行。

**#3 新增 w8 被动观测器（纯观测器械，零副作用）**
- `w8_sse_watch.py`：独立连桥 `/api/event`，记录全部到达客户端面的事件（type/sessionID/接收时刻）→ `w8_sse_watch_1922.jsonl`。不建会话、不发消息、不动产品。用途：run4 归因的「桥→客户端面」直接书证。

**未改动项**：`w6_p1p2.py` 的子任务模板（9000 行/禁讨价还价）、就绪门谓词、四步闸门判据、M(C)/I8 逻辑——全部维持主线程校准原样。

---

## 五、证据清单（防覆盖副本名）

| 文件 | 内容 |
|---|---|
| `wave/w6_p1p2_run1_1840.json` | run1 部分档（场景就绪 + 收敛样本 + 崩溃点） |
| `wave/w6_p1p2_run3_1919.json` | run3 全档（127 样本、verdict） |
| `wave/w6_p1p2_run4_1940.json` | run4 全档（同上） |
| `wave/w6_p1p2.json` | 当前 = run4（同内容） |
| `wave/w8_sse_watch.py` / `w8_sse_watch_1922.jsonl` | 桥→客户端面观测器 + 全量事件日志（1.37MB） |
| `wave/w9_three_strike_evidence.txt` | 三连败归因证据：子会话消息采样（run4×3 + run3×3）+ 迟到登记日志行 |
| `wave/w7_preflight.py` / `w7_preflight.json` | 前置自检 |
| `wave/wdiag25_after_run2.json` | run2 后 DB/DOM 实勘（迟到登记缺席证据） |
| `wave/wdiag3.py`（既有） | 双 SSE 探针（核直连/桥两跳） |
| app 日志（`%APPDATA%\cherrystudioDev\logs\app.2026-10-06.26x.log`） | watchdog no-events / 迟到补投 / GES 生命周期 / 登记行（行文见 §二） |
| 桥日志（`modules/模块0_核适配层/data/logs/bridge.log`） | touch 风暴分时统计（§二 run4；扫描脚本在案） |
| ⚠️ run2 详档 | **丢失**（O-7 部分复现，见 §二 run2） |

---

## 六、观察项（呈主线程/人类）

1. **桥事件中继滞后（本轮直接阻断点，建议处置）**：形态 = 分钟级滞后 + 按序泄洪（非丢帧）；与并行 touch 风暴/检查点回放重载强相关。**建议**：① 在安静窗口（touch 基线 <2k/min、并行活测停歇）单跑 `w6_p1p2.py` 复证 G4；② 若安静窗仍复现，交 U0/桥 owner 复核中继线程调度（GIL/背压）；任何桥重启须人类授权（本执行体未动进程）。
2. **F19 并行执行体持 CDP 锁**（`f19-e9-nest2` 19:22-19:32，611s 判 stale 破锁）——共享实例多执行体并发协调观察。
3. **run1 P1' 收敛的器械采样延迟**（首零 0.9s vs 确认 5.9s）——校准#2 已修；该现象本身 = 渲染层重载期主线程阻塞的观测量（与 §六.1 同源可能）。
4. **O-7 部分复现**（run2 详档被覆盖，如实登记，不掩）。
5. **§5.5「target 未登记（无树上下文）」警告环**：迟到登记的子会话上，relay 侧观测反复失败（19:22 起每 ~10s 一轮）——登记/树上下文时序的副产品观察，建议随 F19/F21 域排查。
6. **桥日志体量**：434MB（风暴持续），O-2 慢性病仍在活跃。

---

## 七、结论与接续入口

- **本轮收口判定：G4 = 当前不可判定；CP-F20-3 = 当前不可判定**（三连败，同因；归因证据链完整）。
- **未硬判绿、未放宽判据、未动产品代码**；探针三处校准全部留痕（§四）。
- **接续入口**：安静窗口单跑 `python -X utf8 w6_p1p2.py`（workdir `test_reports/f20_live/wave`）→ 若就绪门过，脚本自动走完 P1'/P2'/CP-F20-3 全链（I8 两跑在案）；G4 绿时立即防覆盖复制 `w6_p1p2.json → w6_p1p2_g4green_<HHMM>.json`（O-7 纪律）。
