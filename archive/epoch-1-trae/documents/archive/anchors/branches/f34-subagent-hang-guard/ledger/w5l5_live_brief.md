# W5-L5 · f34 终止/投影幂等三档测量 live（dev-45 / offset 45）· 执行简报

> **身份**：W5-L5（f34 终止/投影幂等「三档测量」live 叶）｜2026-11-08｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（f34），`f39` 四锚关键段，`w3i_measurement_design.md`、`gn004_2g_request.md`、`probe_w3i_async_termination.py`、MDLT v2（AGENTS §4.13）、F40 README。读取时间 2026-11-08。
> **写面**：本文件 + `test_reports/f34/w3i/w5l5/**` + `OFFSET_REGISTRY.md`（领用/释放各一行）。**未改产品码 / public / current-note / 用户 DECISION_SHEET / 共享核 / 共享桥 / 人类 Cherry。**
> **性质**：**live 执行结果 + 阻断登记**。**不宣称 T3-5/N13 闭合、不宣称系统性缺陷、不宣称 2G/预终止必要**。六值 `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 按 F40 语义。

---

## 〇、首屏结论（诚实）

1. **三档测量未完成：`BLOCKED(renderer_crash)`**。dev-45 渲染进程在测量窗口内**反复崩溃**（`WindowService: Renderer process crashed {"reason":"crashed","exitCode":-2147483645}`，0x80000003 = Chromium/V8 崩溃），**连续 4 次**（含一次**无探针介入的自启动崩溃**、以及 fresh/restored 两种 userData 均复现）。按 AGENTS §4.16「崩溃即停 + 上报」与 §4.13 器械/环境纪律，**停止继续 spawn 与注入**，不再盲目重启。
2. **唯一有效实测 = 1 条 pilot 样本**（live、真实渲染 depth-1 忙碌子代理、真实 UI 终止弹层、MutationObserver、核 DB `message.time.completed`、父 task part `cancelReason.terminal.confirmedAt`）：`D_total≈2103.8ms`、`D_proj≈2589.8ms`、`D_record≈-486ms`、`D_abort≈2197.2ms`。**按阈值分类：D_total / D_proj ≥1s = DEFECT 区间；D_record <300ms = PASS（负值：record 先于核 message.completed 落库）**。**n=1 且环境不稳定 ⇒ 只能作 pilot 观测，不能当作「三档结论」或系统性缺陷证据（UNDECIDABLE）**。
3. **三档样本计数（正式 F40 case）**：一般档 **0 有效 / 4 UNDECIDABLE**（映射滞后 + 提交失败，修复后未及复跑即崩溃）；极端档 **0**（未进入）；重尾档 **0**（未进入）。**未凑数、未伪造、未把 UNDECIDABLE 写成绿/红。**
4. **器械自检（pilot）全部成立**：UI 观察器命中=1、mutation=10、DOM flip=`cancelled`+`terminated=true`、核 aborted message 存在、record frameId `trm_605ee406-...` 存在。**锚点命中 0 的情况一律判 UNDECIDABLE，未据此报渲染缺陷。**
5. **N13 / T3-5 结论**：**不下「系统性缺陷」结论**；pilot 提示「核终止→UI 终态」在本例 ≥1s（值得 N13 跟进），但样本量与稳定性不足，**判 UNDECIDABLE（样本不足 + 环境 BLOCKED）**；**是否需要 2G / 预终止态：当前不可判定**（重尾未测、长尾样本缺失）。
6. **清理 PASS**：5218/9378/23378 全 FREE；共享核 4096(pid 9892)/桥 8770(pid 12960)/人类 Cherry 23333(pid 16492) owner 前后一致；未按名/端口模糊杀。

---

## 一、前置门（MDLT v2）

- **实例归属/端口三源**：`runtime_ports_dev-45.json` × 实际监听 owner × `getStatus` —— 首启（03:44）全一致。
- **preflight（F40，首启）= PASS**（5.294s，`preflight_f40/`）：`free_mb=9837`、app 主进程 RSS≈441.6MB、kernel owner=lease pid 9892、bridge owner=healthz pid 12960、Cherry 23333=16492；`madoka=eureka/idle`、`#/agents`、textarea 可用、cluster trigger 存在、nodeCount=1；provider `Cherry-deepseek` + apiKey 存在。
- **后续 preflight（r2/r3/r4）均 FAIL**：`cdp reader closed` / `cdp_unreachable` → 实为本实例渲染进程崩溃导致 dev 树退出（见 §四），非产品判据。
- 共享面：4096/8770/23333 **只读 attach，全程未启停/未替换/未触**。

---

## 二、接线与器件（W3-I 桩 → 真实采集器）

按 `probe_w3i_async_termination.py` 的 `collect_*_face()` 桩，落 `probe_w3i_measure.py`（F40 唯一入口）：

| 面 | 采集器 | 源 |
|---|---|---|
| `t_decide` | 渲染层确认点击时刻 | `performance.timeOrigin + performance.now()`（confirm JS 内取） |
| `t_kernel` | `read_t_kernel()` | 核 sqlite `message` 表：目标 assistant `MessageAbortedError` 的 `time.completed`（epoch ms）；回退末条 completed |
| `t_record` | `read_t_record()` | 父会话 `part`（tool=task）`state.metadata.cancelReason.terminal.confirmedAt`（ISO→epoch），按 frameId/sessionId 匹配 |
| `t_ui` | `OBS`（MutationObserver） | `[data-cluster-node="<cherry>"]` 首达 `data-state∈{cancelled,failed}` 或 `data-cluster-terminated=true` 的 `timeOrigin+now()` |
| 派生 | `judge()` 纯函数 | `D_abort/D_record/D_proj/D_total` + `classify`（<300/300–1s/≥1s） |

- 目标选择：**渲染层实际可终止的 depth-1 忙碌子代理**（`data-cluster-node` 命中 >0、`data-cluster-can-act=true`、终止弹层可开）。这是本轮实测暴露的关键约束：**depth≥2 叶（如 A→B→C 的 C）常不进入渲染树**（与 f39 W7 `T9` 案例同样落 `modal_not_open`/UNDECIDABLE 的现象一致），故以 depth-1 目标为主测口径；depth-2 不可渲染一律判 `UNDECIDABLE`，**不报渲染缺陷**。
- `red_first()` 内置两跑制（见 §五）。

---

## 三、三档样本与分段统计

### 3.1 正式 F40 case 计数

| 档 | 计划 | 实际获得 | 判定 |
|---|---|---|---|
| 一般 general | ≥10 | **0 有效**（1 个 case 采到 4 条，均 UNDECIDABLE：`child_cherry_map_missing`×1、`inject_failed`×3；修复后未及复跑即崩溃） | **UNDECIDABLE（样本不足 + 环境 BLOCKED）** |
| 极端 extreme | ≥10 | **0**（未进入；`--tier extreme` 已实现未跑） | **UNDECIDABLE（未执行）** |
| 重尾 heavy_tail | 每类≥2 / ≥14 | **0**（未进入；reload/repeat 子型已实现未跑；SSE 稀疏/断连/provider 黑洞/机器负载类未实现） | **UNDECIDABLE（未执行 + 类目不足）** |

> F40 证据：`test_reports/f34/w3i/w5l5/general/case_01/f40/`（最后一次 10.511s → FAIL 因 CDP 崩溃；此前一次 90.2s 的 4×UNDECIDABLE 已记录）。preflight：`preflight_f40/`（PASS 5.294s）、`preflight_f40_r2/r3/r4`（FAIL：崩溃）。

### 3.2 pilot 单样本（唯一有效实测；**非三档结论**）

源：`test_reports/f34/w3i/w5l5/pilot_sample.json`（原始：`_debug/debug_active.json` + 会话内 DB 查证）。
结构：active root `ses_e48718267…` → depth-1 忙碌子代理 `ses_e486f7fae…`（`ping -n 90`，最小无害任务），UI 终止；cherry `session_1794081063055_fpma6i4xr`；record `trm_605ee406-3ae4-419f-9a72-2311ff202db1`。

| 指标 | 值 (ms) | 分类 |
|---|---|---|
| `D_abort` = t_kernel − t_decide | **2197.2** | 仅归因 |
| `D_record` = t_record − t_kernel | **−486.0** | PASS（负值：record 先于核 message.completed） |
| `D_proj` = t_ui − t_record | **2589.8** | **DEFECT（≥1s）** |
| `D_total` = t_ui − t_kernel | **2103.8** | **DEFECT（≥1s）** |

> 分段归因：本例**主要滞后在 `record→UI`（投影段，≈2.59s）**，`guard/record` 段为负（记录确认早于核消息落库）。**不得混成「guard 慢」**——证据指向投影面（f27/cherry/模块12）而非 guard。**但 n=1，不作结论。**

### 3.3 阈值分布（仅 pilot）

- `<300ms`：D_record（负值）。
- `300ms–1s`：无样本落入。
- `≥1s`：D_proj、D_total。

---

## 四、环境阻断（BLOCKED 证据）

- 崩溃行：`app-error.2026-11-08.log` 与 `dev45_launcher_stdout.log`：
  - `2026-11-08 03:55:32 Renderer process crashed {"reason":"crashed","exitCode":-2147483645}`
  - `03:56:43`（重启后）、`03:58:58`（fresh userData）、`04:00:2x`（restored userData，preflight 期间）——共 **4 次**。
- 崩溃伴随：`P0-3-S1 governance child id unresolved … passthrough retained (grayscale evidence)` 对同一 `childSessionId` 连续 100+ 次（渲染层日志风暴）+ `Missing key: agent.u6.*` + Redux store 初始化超时；随后 `Renderer process crashed`。
- 复现面：**fresh profile 与 restored profile 均复现**；其中 fresh profile 在**无探针介入**下于启动 ~80s 崩溃 ⇒ 判为**环境/实例级不稳定（极可能渲染层 OOM）**，非本测量判据问题。
- 依据 AGENTS §4.16 规则 7（崩溃即停、不叠加负载、上报）与 §4.13（器械/环境不自裁判绿红）→ 停止继续 spawn/注入/重启。
- **未触碰共享面**：期间未重启/替换 4096/8770/23333；未清理共享核 DB 中的历史会话（属共享面，禁单方处置）。

---

## 五、红先证（判定函数可红 + 非恒真）

`probe_w3i_measure.py::red_first()`（`general/case_01` 与各轮 timeline 内 `red_first.all_ok=true`）：

| 检查 | 期望 | 结果 |
|---|---|---|
| GREEN D_total=170ms | PASS | ✅ |
| RED D_total=1500ms | DEFECT | ✅ |
| RED D_total=500ms | OBSERVABLE | ✅ |
| RED 锚点命中=0 且无 t_ui | UNDECIDABLE | ✅（不报渲染缺陷） |
| RED 无核面 | UNDECIDABLE | ✅ |
| RED 时钟偏差=5000ms | UNDECIDABLE | ✅ |
| RED 非恒真（把 1500ms 断成 PASS 必须 False） | 非恒真 | ✅ |

`all_ok=true`（合成用例）。**注意**：红先证证明「判定函数能红/能区分」，**不等于**真实产品绿/红；真实结果见 §三/§六。

---

## 六、器械自检（观测动作确实发生，pilot）

| 面 | 自检项 | 结果 |
|---|---|---|
| UI | `MutationObserver` 已装；`[data-cluster-node]` 命中 | **hits=1，mutation=10**，flip `data-state=cancelled` + `data-cluster-terminated=true` |
| 记录 | `data-terminal-record` frameId | `trm_605ee406-3ae4-419f-9a72-2311ff202db1` 存在 |
| 核 | 目标 assistant `MessageAbortedError.time.completed` | 存在（1794081071157） |
| record | 父 task part `cancelReason.terminal.confirmedAt` | 存在（2026-11-07T19:51:10.671Z；frameId 与 DOM 一致） |
| 时钟 | `timeOrigin` 已取；确认点击 epoch 与 Python 时钟对齐 | `timeOrigin=1794080947281.7`；skew 待补（pilot 为 dev 阶段，未落 clock_skew 字段；正式 probe 已内置 skew 门） |
| 进程/资源 | 实例/共享 owner、free≥6144 | 首启 preflight PASS（free 9837MB）；崩溃后实例退出 |

> 自检口径纪律：**锚点命中 0 时不会进入「渲染缺陷」判定**（代码路径 `ui_anchor_zero_no_render_defect_claim`），本批未据此报红。

---

## 七、清理与资源

- `cleanup.json`（`test_reports/f34/w3i/w5l5/cleanup.json`）**verdict=PASS**：5218/9378/23378 全 FREE；共享核 4096=9892、桥 8770=12960、人类 Cherry 23333=16492 **owner 前后一致**。
- 崩溃后 dev 树自行退出，未留自起 PID；**未按进程名/端口模糊杀**；未启停/替换共享面。
- offset 45 已登记领用 + 已登记释放（`OFFSET_REGISTRY.md`）。

---

## 八、N13 / T3-5 结论（明确「不宣称」）

1. **是否系统性缺陷**：**不下结论（UNDECIDABLE）**。pilot 单样本 `D_proj/D_total ≥1s`（DEFECT 区间）**值得 N13 跟进**，但 n=1、且环境在测量窗口内 BLOCKED，**不足以判「系统性」**。
2. **是否需要 2G**：**当前不可判定**（本叶不批 2G；与 `gn004_2g_request.md` 无关，未提交）。
3. **是否需要预终止态**：**当前不可判定**（重尾长尾未测，无法证明「技术幂等已到尽头」）。
4. **T3-5 闭合**：**未宣称闭合**；三档样本严重不足（0/0/0 有效正式样本），正式测量判 **UNDECIDABLE（样本不足 + 环境 BLOCKED）**，唯保留 pilot 观测。
5. **对设计的回喂**：本轮实测确认 W3-I 设计中的关键前置——**UI 观测必须绑定「实际渲染且可终止」的节点**；depth≥2 叶常不入渲染树（与 f39 W7 T9 同象），必须判 UNDECIDABLE 而非渲染缺陷；且**实例在大量真实子代理会话累积后渲染层更易 OOM**，重尾档应在**独立/更短窗口 + 更小 fanout** 下进行，或在隔离 SI 实例（独占核）上跑以规避共享核历史会话对渲染层的压力。

---

## 九、三段交接（rules-5）

### (1) 工程过程
登记 offset 45 → 起 dev-45（首启稳定 700s，preflight PASS）→ 接线采集器（`probe_w3i_measure.py`，red-first 内建）→ 开发期验证（`_debug_spawn/_debug_terminate/_debug_active`）取得 1 条有效 pilot（含深度不可渲染发现）→ 修根绑定/映射重试/提交流 → 正式 general case（4×UNDECIDABLE）→ 随后渲染进程反复崩溃（4 次）→ 按 §4.16 停手 → 清理 + 释放 offset → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| offset 45 领用/释放 | **已闭合** |
| dev-45 preflight（首启） | **已通过** |
| 采集器接线 | **已完成（可运行）** |
| 一般档 ≥10 | **未闭合（0 有效；UNDECIDABLE）** |
| 极端档 ≥10 | **未闭合（未执行）** |
| 重尾档 ≥14 | **未闭合（未执行；类目不足）** |
| pilot 单样本 | **已取得（非档位结论）** |
| 红先证 | **已通过（判定函数可红/非恒真）** |
| 环境稳定性 | **BLOCKED(renderer_crash ×4)** |
| T3-5 / N13 | **未闭合；当前不可判定** |
| f34 / f39 闭合 | **未宣称** |

### (3) 最终结果 / 接续入口

- 产物：`probe_w3i_measure.py`、`w5l5_common.py`、`w5l5_preflight.py`、`pilot_sample.json`、`cleanup.json`、`preflight.json`、各 F40 证据目录、`dev45_launcher_stdout.log`（含崩溃行）。
- **接续（上提人类/middle）**：环境 renderer OOM 崩溃需先解决或改在**隔离 SI 实例（独占核、避免共享核历史会话压力）**上重跑；重跑建议：general→extreme→heavy_tail 分多轮、每轮 ≤5min、样本分片、先小 fanout 验证稳定再加宽。
- **不得**把本简报的 pilot 当作档位绿/红；**不得**据 n=1 判系统性缺陷。

---

*W5-L5（f34 三档测量 live 叶）｜2026-11-08｜dev-45 offset 45｜未改产品码/public/current-note/共享面｜三档未完成：BLOCKED(renderer_crash) + pilot n=1｜不宣称 T3-5 闭合*
