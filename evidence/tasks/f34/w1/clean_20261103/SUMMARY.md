# f34「做干净」叶 · 交付证据包（clean_20261103）

> **叶**：S5 f34 做干净叶（2026-11-03/04）。
> **人类特批**：允许单次实测 >2 分钟，但每个测试必须代码级保证 ≤10 分钟（脚本内 deadline / 硬 watchdog；超时即停）。
> **环境**：共享核 4096（owner **30864**）/ 桥 8770（owner **25880**）全程只读 attach，**未重启/未停/未替换**；人类 Cherry 23333（owner **3620**）未触碰；dev 使用 offset 26（vite 5199 / cdp 9359 / api 23359），结束按 PID 精确清理。
> **写面**：仅 `test_reports/f34/w1/clean_20261103/**`、`test_reports/f34/mechanism_table.md`、f34 四锚 append、S5 tasks.md append、`current-note.md` append。未改产品代码 / cherry / public / `.eureka/` / git。

---

## 一、结论（三值）

| 项 | 三值 | 依据 |
|---|---|---|
| **C-f34-4（case 0 复验）** | **已闭合** | `CASE0FG2/case0fg2_unlock.json`：真实前台 task → 子会话 bash `sleep 120` 静默 → guard 12259ms 判卡死 → terminate 确认 idle → 子 `TerminalRecord` `guard/failed/arbitrated` → 父 task part settle → 根恢复；父/根 user delta=0、无裸 prompt。另 `CASE0/` 提供 **stdout-hold 形态**（`subprocess.Popen(... stdout=sys.stdout) + sleep 600`）真实样本：子 bash 被掐断、孙进程继承管道；父收 M3 `synthetic=true + taskResult=true + frameId 同值` 的 tool_result continuation 并恢复。 |
| **T3-5（后代终态 / terminal_events）** | **已闭合（guard 驱动 subtree 样本）** | `T3/t3_5_terminal_events_strict.json`：目标子树 3 会话（target depth2 + 2 后代）**各自**有终止 record；`guard_main_action_record` 覆盖 3/3、`missing=[]`；核 parts 以 frameId 交叉支持（`kernel_support_complete=true`）。**node-scope 变体**（UI 默认）仍按 N6/N7/N13 待裁，未冒充。 |
| **C-f34-3（双通道全绿）** | **未达成** | 通道 A 全绿；通道 B 的 T3 / case 0 / **根策略门**均有真实样本；但 **根严格级终止 + 自动起搏（root-auto）真实样本仍为当前不可判定**（需根模型/provider 挂起且无 in-flight part；fake 不代）。不把「根策略门真实样本」冒充为「root-auto 已绿」。 |
| root-auto（严格级终止+起搏） | **当前不可判定（fake 不代）** | `ROOTGATE/root_gate.json`：真实样本只到严格门（busy + in-flight ⇒ `root_strict_pending`，**未终止根**）；`strict_level_termination_sample=false`。 |
| 根策略真实门样本 | **已取得（真实 kernel/model）** | `ROOTGATE/root_gate.json`：`busy_observed=true`、`root_strict_pending=true`、reason=`root_strict_not_met: treeSilence=9302ms < 24000ms or in-flight part`、`root_not_terminated=true`。 |
| T1 / T8 | **当前不可判定（未在本批重跑）** | 历史 2026-10-21/22 旧代码证据；本批未重跑，维持原三值。 |
| T2 | **未在本批重跑** | 本批 T3 样本同时给出 heartbeat/stream 环（`T1_heartbeat_activity` / `T2_stream` 绿）；T2 作为独立 case 仍按既有「条件签收」口径，本批不重判。 |
| M2 / M3 | M2 **生效（guard 路径）**；M3 **已取得真实样本（case0 后台）** | 本批 T3/CASE0 的 `guard/failed/arbitrated` record；CASE0 的 `synthetic=true + taskResult=true + frameId` 真实 M3 continuation。 |
| C-f34-1 / C-f34-2 / C-f34-5 | 维持已闭合（C-f34-2 附 G-5） | 本批未改契约；C-f34-5 本批再 append 四锚 |
| CP-f34-2 / CP-f34-final | **未闭合** | C-f34-3 未达成 |

---

## 二、通道 A（过饱和机械化回归）

| 检查 | 结果 | 命令 / 日志 |
|---|---|---|
| guard pytest（logic + integration + eureka + session_mapping） | **90 passed**（56.2s） | `channelA_pytest.log`（deadline 420s） |
| 主行动 vitest（`F34EMainActionServer.test.ts`） | **22 passed**（1.58s） | `vitest_main_action.log`（deadline 600s） |
| 终止回归 vitest（f27ClusterActions / m13AbortTerminal / terminalFrame / e1e2） | **68 passed**（7.3s） | `vitest_terminal_regression.log`（deadline 600s） |
| `typecheck:node` | **exit 2**，唯一错误 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（**既有基线、未改动文件**） | `typecheck_node.log`（deadline 600s） |

---

## 三、通道 B（MDLT：真实模型 / 真实核 / 提示词注入）

### 3.1 T3 逐层（真实 4 层链，guard 驱动）

- 目标 `ses_e5dc64897ffe84uG0AGlz1iuWn`（depth2），后代 `ses_e5dc63e9affeCXlh44HCuokA1D` / `ses_e5dc63fc8ffex3k6KIbvlug4HB`（depth3）；全部以 `time.sleep(300)` 挂起。
- guard 参数：window 8000 / tick 3000 / grace 500 / confirm 2000 / deadline 120 / `--root-mode never` / `--no-repacing` / main-action enabled。
- 结果：
  - `T0_precondition` 绿（depth2 + 2 后代）
  - `T1_heartbeat_activity` 绿（activity_events=422）
  - `T2_stream` 绿（connected / frames≈892 / kernelSource=lease）
  - `T3_arbitration` 绿（terminated + confirmed）
  - `T3_1_layered_strict` 绿（required `[0,1]`；layer0 evidence=3、layer1 evidence=6）
  - `T3_2_parent_notification` 绿（delivered 3/3、fallback=0、parent_delta=root_delta=0、parent_message_calls=0）
  - **T3-5 严格覆盖绿**（3/3 会话各有独立 terminal record；`missing=[]`）
  - `T7_self_checks` 8/8 绿
  - 归因：3/3 `record = guard/failed/arbitrated`、`mismatch=false`
- **披露**：原生 `T4_frame_match.evaluable=false`（`result.record` 顶层缺失；record 在 `mainActionResult.record` / `terminalAttribution.record`，frameId 与 terminal 同值）——即已知 N30 键位问题；`T5_dom_terminated=false`（目标 B DOM 窗口内仍 `running`，两后代 `failed/terminated`）。**不据此把 T3-4 判红**，但如实披露。

### 3.2 case 0（C-f34-4）

| 样本 | 形态 | 结果 |
|---|---|---|
| `CASE0FG2` | 真实前台 task（`background=false`），子代理 bash `python -c "time.sleep(120)"` 静默 | **已闭合**：silence 12259ms → terminated + confirmed；子 record `guard/failed/arbitrated`；父 task part settle；`unlocked=true`；`bare_user_prompt_count=0`；父/根 user delta=0；`T6` 绿 |
| `CASE0` | 真实**后台** task；子代理 bash `subprocess.Popen([...], stdout=sys.stdout, stderr=sys.stderr); time.sleep(600)`（**stdout 管道持有**） | **已闭合（stdout-hold 形态）**：bash tool 被掐断（`interrupted=true`，`cancelReason.source=arbiter`，terminal frame 同值）；父收 **M3 synthetic task-result continuation**（`synthetic=true + taskResult=true + frameId=trm_e89477f5…`）并恢复；无裸 prompt（`bare_user_prompt_count=0`）。 |
| `CASE0FG`（第一次前台尝试） | 前台 + 600s stdout-hold | **当前不可判定（器械/行为面）**：子代理识别到 §4.16 5min 硬限后**拒绝执行**该命令（未产生 bash 挂起），故无仲裁样本；不是产品红，也不冒充通过。 |

> case 0 的两条证据互补：`CASE0` 证明 **stdout 管道持有导致 bash 不返回** 的形态可被掐断并解除父级；`CASE0FG2` 证明**前台阻塞父**在子被终止后 task part 落定、父/根恢复。两者合起来覆盖 C-f34-4「同类冻结不再无限级联」。

### 3.3 根策略真实门样本（ROOTGATE）

- 真实模型/真实核：根会话直接前台 bash `sleep 60`（无委派）；guard `--root-mode strict` / window 8000 / tick 3000。
- 结果：`busy_observed=true`；`root_strict_pending=true`；reason=`root_strict_not_met: treeSilence=9302ms < 24000ms or in-flight part`；`root_not_terminated=true`。
- 结论：**普通/严格门在真实样本上生效（有 in-flight part 时根不被杀）**；**严格级终止 + 自动起搏仍未取得真实样本**（结构性不可得，见机制表 §E.1）。

---

## 四、红先证 + 器械自检 + deadline

| 项 | 结果 | 证据 |
|---|---|---|
| 红先证（两跑制） | **RED 全部 AssertionError / GREEN 全部通过**（T3-5 覆盖 / case0 unlock / root gate 三组） | `red_first_clean.json` |
| 器械自检 | **12/12 true**（目标 depth2、后代覆盖、frame 存在、核支持、case0 子终态/解锁/无裸 prompt、root busy/pending/未终止/in-flight） | `red_first_clean.json.selfcheck` |
| deadline（每个脚本） | run_live：300s case deadline + 600s 硬 watchdog；root_gate：150s case + 300s 硬 watchdog；channel A：420s；node：600s；全部按时退出 | `result_clean.json.clean_leaf` / `root_gate.json` / 各 `.log` 首行 |
| 超时即停 | 本批无超时（T3 97.8s / CASE0 57.4s / CASE0FG 166.2s / CASE0FG2 87.3s / ROOTGATE 38.6s） | 同上 |

---

## 五、资源与清理

| 项 | 值 |
|---|---|
| preflight free | **13695MB** |
| live 运行最低 free | **11081MB**（T3 12053 / CASE0 11577 / CASE0FG 11497 / CASE0FG2 11081） |
| 阈值 6144 | **未触发**（全程 ≥11081） |
| 共享核 4096 owner | 前 **30864** / 后 **30864** |
| 共享桥 8770 owner | 前 **25880** / 后 **25880** |
| 人类 Cherry 23333 owner | 前 **3620** / 后 **3620** |
| offset 26 三口 | 清理后 **5199/9359/23359 全 FREE** |
| 清理 | `cleanup.json`：`verdict=PASS`，按 launcher/端口 owner 精确 PID 停止（未 /T、未按名）；无 `time.sleep(600/120)` 残留 |
| 硬 deadline | 见 §四 |

---

## 六、文件清单

| 文件 / 目录 | 内容 |
|---|---|
| `preflight.py` / `preflight.json` | 只读前置快照（端口/owner/lease/sidecar/DB） |
| `launch_dev26.py` / `wait_dev26.py` / `dev26_ready.json` | offset 26 无窗启动与就绪 |
| `run_channelA.py` / `channelA_pytest.log` | 通道 A pytest（90 passed） |
| `run_node_checks.py` / `vitest_*.log` / `typecheck_node.log` | 主行动 + 终止回归 + typecheck 基线 |
| `run_live.py` / `T3/` / `CASE0/` / `CASE0FG/` / `CASE0FG2/` | MDLT 驱动器与四个真实样本 |
| `reanalyze_t3.py` / `T3/t3_5_terminal_events_strict.json` | T3-5 严格归属覆盖 |
| `root_gate.py` / `ROOTGATE/` | 根策略真实门样本 |
| `red_first_clean.py` / `red_first_clean.json` | 红先证 + 器械自检 |
| `cleanup_dev26.py` / `cleanup.json` | 精确 PID 清理 |
| `../mechanism_table.md` | 条件→判定→动作→证据 + 精确参数 + file:line |

---

## 七、不宣称事项

- ❌ 不宣称 **C-f34-3 全绿**（root-auto 严格级终止+起搏真实样本仍当前不可判定）。
- ❌ 不宣称 root-auto 已闭合（fake 不代；本批真实样本只到严格门）。
- ❌ 不宣称 T3-5 的 **node-scope** 变体闭合（N6/N7/N13 仍待裁）；只宣称 guard 驱动 subtree 样本闭合。
- ❌ 不把 `T4/T5` 原生 false 隐去；已在 §3.1 披露键位/驱动语义。
- ❌ 不把 `CASE0FG`（子代理拒绝执行）写成通过或产品红。
