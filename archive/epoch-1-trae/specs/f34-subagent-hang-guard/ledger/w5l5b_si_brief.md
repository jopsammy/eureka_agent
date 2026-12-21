# W5-L5b · f34 三档测量 SI 重试叶（self-iteration-20500 / 全新 suffix 5）· 执行简报

> **身份**：W5-L5b（f34 终止/投影幂等「三档测量」SI 隔离重试叶）｜2026-11-08｜**SI 深隔离实例 `self-iteration-20500`（offset 20500；私有核 24596 / 私有桥 29270 / vite 25673 / cdp 29833 / api 43833）**。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（f34），`w5l5_live_brief.md`、`w3i_measurement_design.md`、`gn004_2g_request.md`、`probe_w3i_measure.py`、MDLT v2（AGENTS §4.13）、F40 README、STARTUP §二 SI。读取时间 2026-11-08。
> **写面**：本文件 + `test_reports/f34/w3i/w5l5b/**` + `OFFSET_REGISTRY.md`（领用/释放各一行）。**未改产品码 / public / current-note / 用户 DECISION_SHEET / 共享核 4096 / 共享桥 8770 / 人类 Cherry 23333。**
> **性质**：**live 执行结果 + 阻断登记**。**不宣称 T3-5/N13 闭合、不宣称系统性缺陷、不宣称 2G/预终止必要。** 六值按 F40 语义。

---

## 〇、首屏结论（诚实）

1. **SI 重试未取得任何有效样本：`BLOCKED(renderer_crash)`**。全新 SI profile（suffix 5，此前从无运行历史）启动后 **~56.4s** 渲染进程崩溃（`Renderer process crashed {"reason":"crashed","exitCode":-2147483645}` = 0x80000003，与 W5-L5 完全同签名），**且崩溃前无任何探针注入**。dev 树（vite/cdp/api）随之退出。
2. **SI 隔离未消除崩溃**：这证明 W5-L5 的 renderer 崩溃**不是 dev-45 / 共享核历史会话独有**，在**独占私有核/桥的全新 SI 实例**上同样复现，且更早（dev-45 首崩约 +80s / 本批 +56s）。
3. **崩溃与本批环境强相关（诊断）**：崩溃前 app-error 日志连续出现 `kernel mirror reconcile: list source unreachable (fail-closed)`、`Failed to select store value: Timeout waiting for Redux store to be ready`（×2）、`global event stream connect failed: HTTP 500`（×3）。**SI 核 24596 从未启动**（`opencode-data` 未生成 `opencode-dev.db`）⇒ kernel mirror/event stream 不可达 ⇒ Redux store 初始化超时 ⇒ 随后 renderer crash。**dev-45 先例**：即便共享核 4096 在线（P0-3-S1 governance 风暴）也是「Redux store 初始化超时 → 同签名崩溃」。**两例共同点 = eureka 渲染层启动期必须依赖健康的核/事件流，缺失时 Redux 初始化超时并崩溃。**
4. **一般档 / 极端档 / 重尾档样本：0 / 0 / 0**（未进入注入；崩溃发生在 preflight 之前）。**W5-L5 pilot n=1 仍为唯一实测样本**（本批未新增、未复算 record→UI 2.59s）。
5. **按纪律停手**：AGENTS §4.16「崩溃即停 + 上报」+ 任务 step 5「若再 crash：立即停手、保留 partial、判 `BLOCKED(renderer_crash)`，不得硬撑/伪造」⇒ **未做第二次启动、未注入、未重试猜测性配置**。
6. **清理 PASS**：SI 五口（25673/29833/43833/24596/29270）全 FREE；按自起 launcher 36816 PID 树 + SI 端口 owner **精确终止 3 PID（未 /T、未按名）**；共享核 4096(9892)/桥 8770(12960)/人类 Cherry 23333(16492) **owner 前后一致**；verdict=PASS。
7. **N13 / T3-5**：**UNDECIDABLE（样本不足 + 环境 `BLOCKED(renderer_crash)`）**；不宣称闭合、不下系统性缺陷结论、不判 2G/预终止。

---

## 一、前置门（MDLT v2）与实例归属

| 项 | 结果 |
|---|---|
| 资源门 | 启动前 avail **10997MB** ≥6144；启动后 **7863MB**；清理后 9081MB |
| SI 归属 | `runtime_ports_self-iteration-20500.json`：instanceTag=`self-iteration-20500`、spectrumOffset=20500、source=`si`；vite 25673 / cdp 29833 / api 43833 / kernel 24596 / bridge 29270 |
| 实际 owner（启动后） | vite 25673=node 36064；cdp 29833 + api 43833=electron 18472；bridge 29270=python 36192；**kernel 24596 未监听** |
| 共享面（只读） | 4096(9892) / 8770(12960) / 23333(16492) **全程在线、owner 未变、未启停/未替换** |
| F40 preflight | **未执行**（渲染进程在 preflight 前已崩溃；实例不可用 ⇒ 直接 `BLOCKED`，不伪造 preflight PASS） |

- **新 suffix 决策**：`EUREKA_SELF_ITERATION=1` + `EUREKA_SELF_ITERATION_SUFFIX=5`（不设 `EUREKA_SPECTRUM_OFFSET`）⇒ offset 20500、tag `self-iteration-20500`、**全新 profile 目录**（避免复用 dev-45 / 崩溃 profile）。
- **配置 seed**：从已知良好基线 `C:\Users\jopsa\.config\opencode\opencode.json` 复制到 `<base>/opencode-config/opencode/opencode.json`，仅把治理 checkpoint URL 端口 `127.0.0.1:8770 → 127.0.0.1:29270` 改写（1 处），避免 SI 代理误写共享桥锚点。provider `Cherry-deepseek` + apiKey + model `Cherry-deepseek/deepseek-flash` + `agent.eureka.permission.task=allow` 均在盘。
- 私面落点：`.eureka-self-iteration/self-iteration-20500/{opencode-data,opencode-config,opencode-state,opencode-cache,userData,logs,.anchors}`；桥 sidecar = `<base>/logs/bridge_instance.json`（私有）。

---

## 二、崩溃证据（BLOCKED 原文）

- 启动：`2026-11-08 04:13:5x`（launcher pid 36816）；端口就绪约 04:14:22。
- 崩溃行（`si_launcher_stdout.log` L451 / `app-error.2026-11-08.log`）：
  - `2026-11-08 04:14:57 [ERROR] [WindowService] Renderer process crashed with: {"reason":"crashed","exitCode":-2147483645}`
  - uptime ≈ **56.4s**；exitCode **-2147483645 = 0x80000003**（与 W5-L5 dev-45 四次崩溃同签名）。
- 崩溃前 app-error（`userData/logs/app-error.2026-11-08.log`）：
  - `kernel mirror reconcile: list source unreachable (fail-closed, no writes)`（04:14:40）
  - `delegation backfill: list source unreachable (fail-closed, no writes)`（04:14:40）
  - `Failed to select store value: Timeout waiting for Redux store to be ready`（×2）
  - `global event stream connect failed: Global event stream subscribe failed: HTTP 500`（04:14:41 / 47 / 54，×3）
  - `Failed to get providers from Redux store` / `Error getting models`（重复）
- **SI 核从未启动**：`<base>/opencode-data/opencode/opencode-dev.db` **未生成**；24596 崩溃后仍 free。
- 探针状态：**未注入任何提示词**（未进入测量）；CDP 仅由 start_dev/应用自身使用。

> 复现面：**全新 SI profile、独占私有核/桥、无探针介入** ⇒ renderer 崩溃为**环境/构建级不稳定**，非测量判据或 dev-45 共享核历史会话压力独有。**与 W5-L5 判读一致并加强：崩溃跨实例形态复现。**

---

## 三、三档样本与分段统计

| 档 | 目标 | 本批获得 | 判定 |
|---|---|---|---|
| 一般 general | ≥10 | **0**（崩溃在 preflight/注入前） | **UNDECIDABLE（环境 BLOCKED）** |
| 极端 extreme | ≥10 | **0**（未进入） | **UNDECIDABLE（未执行）** |
| 重尾 heavy_tail | 每类≥2 / ≥14 | **0**（未进入） | **UNDECIDABLE（未执行）** |

- **分段统计（D_abort / D_record / D_proj / D_total）**：本批 **无样本**，不产出任何分段数值（**未混总数、未用 pilot 顶替**）。
- **W5-L5 pilot n=1（历史，非本批结论）**：D_total≈2103.8ms、D_proj≈2589.8ms、D_record≈−486ms、D_abort≈2197.2ms。**本批未复现、未复算 record→UI 2.59s**（无样本可复算）。
- **红先证**：本批未运行（无 live 判定；`probe_w3i_measure_si.py` 内建 `red_first()` 沿用 W5-L5 已通过的合成用例，原函数逻辑未改，但**未在本批执行**，不据此报绿/红）。
- **器械自检**：本批**未建立观测**（无注入、无 t_ui/t_record/t_kernel 采集）⇒ 任何 `UNDECIDABLE` 均为「观测未发生」，**不据此报渲染缺陷**。

---

## 四、崩溃是否消失 / 是否复现 record→UI 2.59s

- **崩溃是否消失：否**。SI 隔离**未消除** renderer 崩溃；本批在全新 profile 上 **+56.4s 首次崩溃**，崩溃后 dev 树退出。
- **是否复现 record→UI 2.59s：无法判定（未产生样本）**。无终止测量 ⇒ 不能声称复现或未复现。**不得把 W5-L5 的 n=1 pilot 当作本批绿/红。**

---

## 五、清理与资源

- `cleanup.json`（`test_reports/f34/w3i/w5l5b/cleanup.json`）**verdict=PASS**：
  - 终止 = 自起 launcher **36816** PID 树 + SI 端口精确 owner，**共 3 PID（37788 / 36192 / 36816）**；**未用 `/T` 之外的按名/按端口模糊杀**（实际按记录的精确 PID 逐一 `taskkill /PID <pid> /F`）。
  - SI 口 **25673 / 29833 / 43833 / 24596 / 29270 全 FREE**（含 api fallback 43834）。
  - 共享核 4096(9892) / 桥 8770(12960) / 人类 Cherry 23333(16492) **owner 前后一致**（`shared_unchanged=true`）。
- 资源：清理后 avail **9081MB**；本批未触发资源断言。
- OFFSET_REGISTRY：`self-iteration-20500` **领用 + 释放各一行**已 append。

---

## 六、N13 / T3-5 结论（明确「不宣称」）

1. **T3-5 闭合**：**未宣称闭合**；本批 0 有效样本 + 环境 `BLOCKED(renderer_crash)` ⇒ **UNDECIDABLE**。
2. **N13 是否系统性缺陷**：**不下结论**。崩溃为**环境/渲染层启动期崩溃**（非终止投影测量结论）；W5-L5 pilot 的 D_proj/D_total ≥1s 仍仅为 n=1 观测，**不足以判系统性**。
3. **record→UI 2.59s 是否复现**：**UNDECIDABLE（未产生样本）**。
4. **是否需要 2G**：**当前不可判定**（本叶不批 2G，未提交 GN-004）。
5. **是否需要预终止态**：**当前不可判定**（重尾/长尾未测）。
6. **对设计的回喂（加强）**：W5-L5 的「建议改在隔离 SI 实例规避渲染层压力」**经本批证伪/收窄**——SI 独占核/桥**不能**规避崩溃；崩溃与「eureka 渲染层启动期核/事件流不可达 → Redux 初始化超时」相关。下一步可行方向（**本叶未执行，仅登记**）：先令 SI 核 24596 就绪、event stream 健康后再加载/重载渲染窗口，或从渲染层 Redux store 初始化超时路径定位崩溃根因（属产品面修复，非测量面）。

---

## 七、三段交接（rules-5）

### (1) 工程过程
读齐指定输入 → 规划 SI 新 suffix 5（offset 20500）+ seed 基线 config（checkpoint 端口改 SI 桥）→ 登记 OFFSET_REGISTRY 领用 → 起 SI 实例（launcher 36816；私有核/桥/vite/cdp/api 就绪）→ 观测到 +56.4s renderer 崩溃（无注入）→ 只读取证（launcher log + app-error + DB 未生成）→ 按纪律停手 → 精确清理 3 PID 并验证共享面不变 → 释放登记 → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| SI 实例 `self-iteration-20500` 领用/释放 | **已闭合** |
| SI 端口三源/归属 | **已通过（启动后一致；kernel 未启动）** |
| F40 preflight | **未执行（崩溃早于 preflight）** |
| 一般档 ≥10 | **未闭合（0；UNDECIDABLE）** |
| 极端档 ≥10 | **未闭合（未执行）** |
| 重尾档 ≥14 | **未闭合（未执行）** |
| 环境稳定性 | **`BLOCKED(renderer_crash)`（全新 SI profile +56.4s，无探针）** |
| 清理 | **PASS（共享面 owner 不变）** |
| T3-5 / N13 | **未闭合；UNDECIDABLE** |

### (3) 最终结果 / 接续入口

- 产物：`test_reports/f34/w3i/w5l5b/` 下 `w5l5b_common.py`、`probe_w3i_measure_si.py`（collector 逻辑同 W5-L5，仅 SI 化 port/DB 绑定）、`w5l5b_preflight.py`、`launch_si.py`、`cleanup_si.py`、`launch.json`、`crash_evidence.json`、`cleanup.json`、`si_launcher_stdout.log`。
- 未产出：任何 `timeline.json` / 分段统计 / F40 case 证据（无注入）。
- **接续（上提人类/middle）**：在**先保证 SI 核就绪 + event stream 健康**后重试用当前 SI collector；或先定位「Redux store 初始化超时 → renderer crash (-2147483645)」根因（产品面），再恢复三档测量。三档仍按 general→extreme→heavy_tail 分多轮、每轮 ≤5min、小 fanout。
- **不得**把本简报当作档位绿/红；**不得**据 0 样本判系统性缺陷；**不得**宣称 T3-5 闭合。

---

*W5-L5b（f34 三档测量 SI 重试叶）｜2026-11-08｜self-iteration-20500（全新 suffix 5）｜未改产品码/public/current-note/共享面｜三档未完成：`BLOCKED(renderer_crash)` + 0 样本｜不宣称 T3-5 闭合*
