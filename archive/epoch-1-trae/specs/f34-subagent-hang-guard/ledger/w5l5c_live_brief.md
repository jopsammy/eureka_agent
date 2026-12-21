# W5-L5c · f34 终止/投影幂等三档测量重跑叶（dev-45 / offset 45）· 执行简报

> **身份**：W5-L5c（f34 三档测量重跑叶）｜2026-11-08｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 共享桥 8770 / 人类 Cherry 23333 只读 attach）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（f34），`w5l5_live_brief.md`、`w5l5b_si_brief.md`、`w3i_measurement_design.md`、`f35/ledger/debug_renderer_crash.md`、MDLT v2（AGENTS §4.13）、F40 README。读取时间 2026-11-08。
> **写面**：本文件 + `test_reports/f34/w3i/w5l5c/**` + `OFFSET_REGISTRY.md`（领用/释放各一行）。**未改产品码 / public / current-note / 用户 DECISION_SHEET / 共享核 / 共享桥 / 人类 Cherry。**
> **性质**：live 执行结果。**不宣称 T3-5 闭合、不据 n 判「系统性」以外的结论、不批 2G/预终止。** 六值 `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 按 F40 语义。

---

## 〇、首屏结论（诚实）

1. **渲染层崩溃已消失**：DEBUG-F35 修复（Redux middleware 三层形态）在本批全程生效——dev-45 冷启后**连续运行 ~18 分钟、0 次 `Renderer process crashed`、0 次 `Timeout waiting for Redux store`**，期间完成 14 轮 F40 live（含 21 个真实终止样本）。**证据：`dev45c_launcher_stdout.log` 崩溃行计数=0；`cleanup.json` shared_unchanged=true。**
2. **一般档（general）达标且全部 DEFECT**：**10/10 有效样本，10/10 DEFECT**（D_total 3370.5–6845.4ms，均值 4636.2ms）。
3. **极端档（extreme）达标且全部 DEFECT**：**11/11 有效样本，11/11 DEFECT**（D_total 1844.0–10671.3ms，均值 4579.7ms；D_proj 最差 **11489.3ms**）。
4. **pilot 的 `record→UI 2.59s` 已复现，且更大**：21/21 有效样本的**主导滞后段都是 `record→UI`（投影段）**——general D_proj 均值 **5063.0ms**（3733.5–7181.4），extreme 均值 **5408.3ms**（2990.0–11489.3）；`D_record` 始终为**负**（record 早于核 message.completed：general −590…−311，extreme −1146…−652，与 pilot −486ms 同向）。**不是 n=1 偶发，而是跨档、跨轮稳定复现。**
5. **重尾档（heavy_tail）仍 UNDECIDABLE**：reload 2 次、repeat 2 次，**0 有效计时样本（4/4 UNDECIDABLE）**；SSE 稀疏/断连、provider 黑洞、机器负载三类**未实现**。**重尾长尾未表征**。
6. **分类汇总（有效样本）**：DEFECT **21** / OBSERVABLE **0** / PASS **0**（仅 `D_record` 分段单独 PASS，整体仍 DEFECT）/ UNDECIDABLE **4**（全部重尾）。
7. **N13 / T3-5**：N13 缺陷线（`D_total ≥1s`）在 **general+extreme 21/21** 有效样本中**全部越过**，`record→UI` 投影滞后为**稳定复现的系统性信号**；但重尾未测 ⇒ **N13 长尾表征与 T3-5 闭合仍 UNDECIDABLE，未宣称闭合**。2G / 预终止态：**仍当前不可判定**。
8. **清理 PASS、无崩溃**：5218/9378/23378 全 FREE；共享核 4096(9892)/桥 8770(12960)/人类 Cherry 23333(16492) owner 前后一致；自起 PID 全灭（未按名/端口模糊杀）；offset 45 已释放。

---

## 一、前置门（preflight，经 F40）

- **启动**：`launch_dev45c.py`（`EUREKA_SPECTRUM_OFFSET=45`，`start_dev.py --no-kill`，detached+无窗）。launcher_pid=25948；electron=12004；vite=16428。三口约 04:46:50 就绪。
- **runtime_ports_dev-45.json**：pid=12004、instanceTag=dev-45、spectrumOffset=45、ports={vite 5218, cdp 9378, api 23378, kernel 4096, bridge 8770}。
- **F40 preflight（`preflight_f40/`）= PASS（2.191s）**：
  - free_mb=6611（≥6144）；app 主进程 RSS=472MB（<1024）。
  - owner 三源一致：vite 5218=16428、cdp/api 23378/9378=12004；kernel 4096=9892（=lease pid）、bridge 8770=12960（=healthz pid）、cherry 23333=16492。
  - `madoka=eureka/idle`、`#/agents`、textarea 可用、cluster trigger/panel 就绪、nodeCount=1；provider `Cherry-deepseek` + apiKey 存在。
  - 自检：cdp_connected=true、timeOrigin=1794084406831.9、anchor_hits_gt0=true、shared_unchanged=true。
- 共享面全程**只读 attach、未启停/未替换/未触**。

---

## 二、器械（collector/probe）与修复（D-T1/D-T2 登记）

复用 W5-L5 的采集器，落到 `test_reports/f34/w3i/w5l5c/`（`w5l5c_common.py` / `probe_w3i_measure_c.py` / `w5l5c_preflight.py` / `launch_dev45c.py`，仅改 OUT/import 落点）。首跑暴露并修复 **3 个器械缺陷**（均为测试缺陷，非产品红/绿）：

| # | 类型 | 现象 | 修复 | 影响 |
|---|---|---|---|---|
| D-T2 | 器械（语法合并） | `read_t_kernel` 定义前一行被并进注释 `...collectorsdef read_t_kernel(...)` ⇒ `NameError`，首个 pilot case FAIL | 拆行恢复函数定义 | 修复后 `has read_t_kernel=True`，重跑 PASS |
| D-T1 | 判据/器械（键名漂移，**假性 UNDECIDABLE**） | `judge()` 读 `observer_hits`，但 collector 只存 `observer`/`dom_hits` ⇒ 真实观测被误判 UNDECIDABLE（**器械假不可判定**，非产品） | collector 显式写 `observer_hits`/`mutation_events` | 重判 pilot_r2：`UNDECIDABLE→DEFECT`（D_total 5586.5）；随后 g1–g3 分类正确 |
| D-T2 | 器械（heartbeat 缺口） | 首次 `heavy_tail_reload` 在 20s flip 等待 + 重载窗口内无 heartbeat ⇒ adapter `STALL`（30s） | 等待循环写 `PROGRESS` heartbeat + 重载后 bounded 重挂 | h1 记为器械 STALL（非产品），h1r2/h2 正常返回 |

> 说明：D-T1 修复前的那条样本**不是产品绿/红**；修复后重跑得到 DEFECT。所有最终样本均在修复后取得。
> **红先证**：`red_first()` 内建两跑制，7/7 全 OK（GREEN 170=PASS；RED 1500=DEFECT；RED 500=OBSERVABLE；RED 锚点0/t_ui 缺失=UNDECIDABLE；RED 无核=UNDECIDABLE；RED 时钟偏差 5000=UNDECIDABLE；RED 非恒真）。各 timeline `red_first.all_ok=true`。
> **器械自检**：21/21 有效样本均满足 observer hits>0（1）、mutation 计数>0（数十至 235）、DOM flip=`cancelled`+`data-cluster-terminated=true`、核 `MessageAbortedError.time.completed` 存在、record `matched_frame`（frameId 存在）；clock_skew<1500ms。

---

## 三、三档样本与分段统计

### 3.1 计数与判定

| 档 | 目标 | 实际有效 | 判定 |
|---|---|---|---|
| 一般 general | ≥10 | **10**（pilot_r2 1 + g1 3 + g2 3 + g3 3） | **DEFECT 10/10** |
| 极端 extreme | ≥10 | **11**（e1 2 + e2 3 + e3 3 + e4 3） | **DEFECT 11/11** |
| 重尾 heavy_tail | 每类≥2 / ≥14 | **0 有效**（reload 2、repeat 2，均 UNDECIDABLE；SSE/provider/负载未实现） | **UNDECIDABLE（样本不足 + 类目不足）** |

### 3.2 分段统计（ms，仅有效样本；`summary.json` 复算）

**一般档 general（n=10）**

| 指标 | n | min | max | mean | <300 | 300–1s | ≥1s | 分类 |
|---|---|---|---|---|---|---|---|---|
| `D_record` | 10 | −590.0 | −311.0 | −426.8 | 10 | 0 | 0 | **PASS（负值）** |
| `D_proj` | 10 | 3733.5 | 7181.4 | 5063.0 | 0 | 0 | 10 | **DEFECT** |
| `D_total` | 10 | 3370.5 | 6845.4 | 4636.2 | 0 | 0 | 10 | **DEFECT** |
| `D_abort`* | 10 | 1574.9 | 4222.5 | 2754.3 | — | — | — | 仅归因 |

**极端档 extreme（n=11）**

| 指标 | n | min | max | mean | <300 | 300–1s | ≥1s | 分类 |
|---|---|---|---|---|---|---|---|---|
| `D_record` | 11 | −1146.0 | −652.0 | −828.5 | 11 | 0 | 0 | **PASS（负值）** |
| `D_proj` | 11 | 2990.0 | **11489.3** | 5408.3 | 0 | 0 | 11 | **DEFECT** |
| `D_total` | 11 | 1844.0 | **10671.3** | 4579.7 | 0 | 0 | 11 | **DEFECT** |
| `D_abort`* | 11 | 2328.0 | 5128.9 | 3330.7 | — | — | — | 仅归因 |

\* `D_abort` 按设计仅作归因，不单独判红。

**分段归因结论**：两档**主导滞后段均为 `record→UI`（投影段）**；`D_record` 为负（终止记录确认早于核 `message.completed` 落库），故**不是 guard/record 慢**，证据指向**投影面（f27/cherry/模块12）**与 abort 传播。此归因与 W5-L5 pilot 一致。

### 3.3 最差段

- 单样本最差：extreme 某样本 `D_total=10671.3ms`、`D_proj=11489.3ms`。
- general 最差：`D_proj=7181.4ms`、`D_total=6845.4ms`。
- 全 21 有效样本 `D_total` 最小值仍为 **1844.0ms**（远大于 1000ms 缺陷线）。

---

## 四、pilot 2.59s 是否复现

**是（且更大），不是偶发。**
- W5-L5 pilot：`D_record=−486ms`、`D_proj=2589.8ms`、`D_total=2103.8ms`。
- 本批：`D_record` 全为负且量级相近（−311…−1146ms）；`D_proj`/`D_total` 在两档、多轮、21 个样本上**全部 ≥1s**，general 均值 5.06s / extreme 均值 5.41s，最大 11.49s。
- **同段、同向、跨轮稳定** ⇒ pilot 的 record→UI 投影滞后是**可复现的系统性现象**，非单样本噪声。

---

## 五、分类汇总（DEFECT / OBSERVABLE / UNDECIDABLE）

| 类别 | 计数 | 说明 |
|---|---|---|
| **DEFECT** | **21** | general 10 + extreme 11；`D_total`/`D_proj` 全 ≥1s |
| **OBSERVABLE** | **0** | 无 300ms–1s 落点 |
| **PASS** | **0**（整体） | `D_record` 分段单独 PASS（负值）10/11，但 `D_total` 仍 DEFECT |
| **UNDECIDABLE** | **4** | 重尾 reload 2 + repeat 2（观测/记录未建立，非产品红/绿） |
| **BLOCKED** | 0 | 无 |
| **TIMEOUT** | 0 | 无 |

> 锚点 0（reload 后 `read_post_reload.hits=0`）一律判 **UNDECIDABLE**，**未据此报渲染缺陷**。
>
> **口径澄清（防误读）**：F40 `summary.json` 的 case `PASS` 仅表示「探针在墙内自然退出 rc=0（执行成功/未触墙）」，**不是测量判定**。本批 measurement verdict 一律以各轮 `timeline.json` / `summary.json` 的 `DEFECT`/`UNDECIDABLE` 与分段 `D_*` 为准（general 10/10、extreme 11/11 均 DEFECT）。`general_pilot_f40` 的 FAIL（D-T2 NameError）与 `heavy_reload_h1_f40` 的 STALL（D-T2 heartbeat 缺口）均为**器械事件**，修复后已重跑，不计入产品红/绿。

---

## 六、重尾档明细（UNDECIDABLE）

| 子类 | 尝试 | 结果 | 证据/原因 |
|---|---|---|---|
| reload | 2 | **0 有效 / 2 UNDECIDABLE** | confirm 后 `Page.reload`，重挂后 `document.readyState=complete`，但目标 `[data-cluster-node]` 命中 **0**（`read_post_reload.hits=0`）⇒ t_ui 缺失 ⇒ UNDECIDABLE（锚点 0，不报渲染缺陷）。样本：`heavy_reload_h1r2`、`heavy_reload_h2` |
| repeat | 2 | **0 有效 / 2 UNDECIDABLE** | 首次 UI 终止后连续两次核 abort 均 `code=200`；UI flip=`cancelled` 正常，但父 task part **无 `cancelReason.terminal`**（`no_terminal_record_in_parent`，重试 5s 仍无）⇒ t_record 缺失 ⇒ UNDECIDABLE（未「确认无 record」）。样本：`heavy_repeat_r1` |
| SSE 稀疏/断连 | 0 | **未实现** | 需扰动共享桥/SSE；按纪律不触共享面，未实现 |
| provider 黑洞 | 0 | **未实现** | 需受控上游，未实现 |
| 机器负载 | 0 | **未实现** | 未实现 |

> 首次 reload 的 `STALL`（`heavy_reload_h1`）为**器械 heartbeat 缺口**，已修复，不计入产品判定。

---

## 七、红先证与器械自检

- **红先证**：`red_first()` 两跑制 7/7 `all_ok=true`（详见 §二）。判定函数**能红、非恒真**。
- **器械自检（21 有效样本）**：全部满足 kernel/guard/ui/clock 四面成立（见 §二末尾）；观测动作确发生。
- **诚实边界**：`D_proj=11489.3ms` 等极端值来自真实 MutationObserver flip（`performance.timeOrigin+now`）与真实 record `confirmedAt`（frameId 与 DOM `data-terminal-record` 一致），并经 clock_skew<1500ms 门；但 `D_abort` 本身亦达 1.5–5.1s，说明 abort 传播也慢——本研究只归因到「投影段 + abort 传播」，未把长滞后的**内部根因**钉死（属 f27/cherry/模块12 产品面，非本叶闭合范围）。

---

## 八、稳定性 / 崩溃

- 全程 **0 次** `Renderer process crashed` / `0 次` `Timeout waiting for Redux store`（`dev45c_launcher_stdout.log` 计数=0）。
- electron 12004 在 21 样本 + 14 轮 live 后仍存活（RSS ~471MB 起、稳定）；avail 从未跌破 6144（启动后 6746，清理前 11235）。
- **F35 修复（actionBus 三层 `Middleware` + 去 `as any`）在本实例全程成立。**

---

## 九、清理与资源

- `cleanup.json` **verdict=PASS**：按自起 launcher **25948** PID `/T /F` 精确终止（含 electron 12004 / vite 16428 及记录子 PID）；**未按名/端口模糊杀**。
- 实例口 **5218 / 9378 / 23378 全 FREE**；共享核 4096(9892) / 桥 8770(12960) / 人类 Cherry 23333(16492) **owner 前后不变**（`shared_unchanged=true`）。
- 记录 PID 复查：25948/12004/16428/3712/4584/28184/7628/35392/8432 **全部 False（已灭）**。
- offset 45：`OFFSET_REGISTRY.md` 领用 + 释放各一行。

---

## 十、N13 / T3-5 结论（不宣称）

1. **N13 缺陷线**：`D_total ≥1s` 在 **general+extreme 21/21** 有效样本**全部越过**（max 10.7s）；`record→UI` 投影滞后稳定复现（均值 5.0–5.4s，max 11.5s），**跨档、跨轮一致** ⇒ 在已测两档内构成**系统性投影滞后信号**（pilot 2.59s 复现并更大）。
2. **N13 长尾表征**：**UNDECIDABLE**——重尾档 0 有效样本，reload/repeat 均 UNDECIDABLE，SSE 断连/provider 黑洞/负载未实现。
3. **T3-5 闭合**：**未宣称闭合**。general/extreme 样本充足（≥10/≥10），但重尾不足且需独立审查/人类裁决；本叶仅交付测量证据。
4. **2G / 预终止态**：**当前不可判定**（重尾长尾未测，无法证明技术幂等已到尽头）。本叶**不批 2G、不主张预终止**。
5. **对设计与产品的回喂**：pilot 的 record→UI 滞后**经两档 21 样本确证**，可在无崩溃环境下稳定复现；建议 f27/cherry/模块12 面按此分段归因定位投影段根因。重尾须在**器械补齐 heartbeat/重挂 + 独立扰动注入**后再测（SSE 断连等不得触碰共享面）。

---

## 十一、三段交接（rules-5）

### (1) 工程过程
读齐指定输入 → 领用 offset 45 → 起 dev-45（F35 修复后）→ F40 preflight PASS → 修 3 个器械缺陷（D-T2 语法/心跳 + D-T1 键名）→ 红先证 7/7 → general 4 轮（pilot_r2/g1/g2/g3，10 有效）→ extreme 4 轮（e1–e4，11 有效）→ 重尾 reload 2 次 / repeat 2 次（4 UNDECIDABLE）→ 全程 0 崩溃 → 精确清理 + 释放 offset 45 → 聚合 `summary.json` → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| offset 45 领用/释放 | **已闭合** |
| dev-45 preflight（F40） | **已通过（PASS 2.191s）** |
| collector/probe 接线 | **已修复可用（3 器械缺陷已登记）** |
| 一般档 ≥10 | **已取得（10/10 DEFECT）** |
| 极端档 ≥10 | **已取得（11/11 DEFECT）** |
| 重尾档 ≥14 | **未闭合（0 有效；UNDECIDABLE）** |
| pilot 2.59s 复现 | **已复现（record→UI 3.7–11.5s）** |
| 红先证 / 器械自检 | **已通过** |
| 环境稳定性 | **稳定（0 崩溃，F35 修复生效）** |
| N13 长尾 / T3-5 | **未闭合；UNIDECIDABLE（重尾不足）** |

### (3) 最终结果 / 接续入口

- 产物：`test_reports/f34/w3i/w5l5c/` 下 `probe_w3i_measure_c.py`、`w5l5c_common.py`、`w5l5c_preflight.py`、`launch_dev45c.py`、`cleanup_w5l5c.py`、`aggregate_w5l5c.py`、`summary.json`、`preflight.json`、`cleanup.json`、各轮 `timeline.json` 与 F40 证据目录、`dev45c_launcher_stdout.log`（崩溃行 0）。
- **接续（上提人类/middle）**：① 重尾补充——先补齐 reload 后节点重渲染/record 落库的重挂与心跳，再加 SSE 断连（不触共享面）等扰动，凑 ≥14；② 投影段根因定位属 f27/cherry/模块12 产品面；③ T3-5 闭合需 GN-004 + 人类裁决，不由本叶宣称。
- **不得**把重尾 4 条 UNDECIDABLE 当作产品红/绿；**不得**据 general/extreme 判 T3-5 闭合；**不得**据本简报批 2G/预终止。

---

*W5-L5c（f34 三档测量重跑叶）｜2026-11-08｜dev-45 offset 45｜未改产品码/public/current-note/共享面｜general 10/10 DEFECT + extreme 11/11 DEFECT + heavy_tail UNDECIDABLE｜pilot 2.59s 已复现｜0 崩溃｜不宣称 T3-5 闭合*
