# f44-runtime-bundle / **F44-D 独立验证报告**（非实现者）

> **角色**：F44-D 独立验证负责人（非 A/B/C 实现者）。**证据落点**：`test_reports/f44/d/`（run 唯一目录，未覆盖他人）。
> **纪律**：未改任何 `src/**` / `resources/**` / `.eureka/**` / `public/**` / 四锚 / `current-note.md`；未重启/杀共享核(23336)/共享桥(8770)/人类 Cherry(23333)/他路实例；只按自起 PID 清理自己的 llama-server 与临时 dev-250 实例。
> **G0 召回（逐节点）**：本报告各节点（N0 读锚 → N1 通道A → N2 live llama → N3 FC2/FC3 → N4 FC4 → N5 FC5 → N6 e2e dev/CDP → N7 f29W6 → N8 benchmark → N9 收口）均显式召回 skill `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），并保留下方召回块。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同目录 `note.md`（`D:\eureka_agent\.trae\specs\f44-runtime-bundle\`，2026-12-02）+ 变更档 `20261202_模块0_f44-runtime-bundle.md` 已读。
> **环境**：Windows x64；测试时段 `AvailMB` 9.6–14.9GB（≥6144 资源门通过）；单次 ≤5min；全程无可见窗口（`creationflags=0x08000000` / PowerShell `-WindowStyle Hidden`）。
> **task_id**：本 F44-D 会话为独立验证根会话，**未再下拉子代理**（核对/复算/取证属主线程审计脚手架；e2e 为设备窗口自持），故本会话侧无自产 `task_id`；拉起本会话的父 `task_id` 由主线程捕获，本侧不可见 → **缺失/当前不可判定**（不伪造）。

---

## 0. 一句话结论

**在独立复跑与独立 live 取证下：FC1/FC2/FC4/FC5 = PASS；FC3 = PASS（通道A + 代码）而「真 eureka 会话内工具调用→审计落盘」live = BLOCKED；FC6 = BLOCKED（复合未全绿：FC3 live 未进入被测路径 + 热加载 live 未独立驱动），但 f29 W6 回归 = PASS（39/39）。** 另：真实隔离 dev（offset 250）实测本地降级服务在真 Electron 主进程内以 **Vulkan 后端（port 11822 / pid 29624）** 起服务、横幅双态切换、默认模型切到 `eureka-local`、该端点真实中文对话 200——这些是 A/B/C 报告之外的独立 live 证据。**不宣称 f44 闭合**（残余见 §9）。

### 四值总表

| 判据 | 四值 | 关键证据 / 子项 |
|---|---|---|
| **FC1** 本地模型运行时 | **PASS** | 独立通道A 49/49；独立 live CPU+Vulkan（health/chat 200、中文）；model sha/size、三后端、CUDA none、无残留；**真 dev 服务 running vulkan@11822**；`no-standard→eureka-local 默认 + 端点 200 中文`。子项：**UI chatbox/eureka 实际回合 = UNDECIDABLE**（未驱动，见 §3.4） |
| **FC2** 降级默认与横幅 | **PASS** | 独立通道A 14/14（hook 11 + banner 3）；App 挂载核对；**live DOM 双态**：无标准 provider → banner 可见 `mode=vulkan`+配置按钮+默认本地；配标准 provider → banner 消失+默认 deepseek |
| **FC3** 降级工具审计 | **PASS（通道A+代码）** / live **BLOCKED** | 独立通道A 6/6；代码核对 `degraded` 非阻断 best-effort；**真 eureka 会话工具调用→审计落盘全链未驱动 = BLOCKED** |
| **FC4** 三层根/Resolver | **PASS** | 独立通道A `runtimePaths` 18/18；变异体红先证 2 failed/16 passed（真实证据），还原 18 passed；设计档+manifest 核对（J1 不回退 / system 生效 / PATH 仅子进程） |
| **FC5** 技能一般化 | **PASS** | 独立 `scan_generality.py` PASS exit0；`test_generality.py` 5 passed；独立 RED：植入 `D:\eureka_agent\modules` → FAIL exit1；移除 → PASS exit0；22 skill 目录；抽查 X1/G2 |
| **FC6** 综合 | **BLOCKED（复合未全绿）** | 通道A 全绿（49+18+回归39）+ live 本地模型/横幅 PASS + f29 W6 回归 39/39 PASS + benchmark 包可复现（自测 PASS）；**欠**：FC3 live BLOCKED、热加载 live 未独立驱动（UNDECIDABLE）→ 不宣布 FC6 PASS |
| **f44 整体** | **未闭合** | 不越级宣称；残余见 §9 |

---

## 1. FC1 本地模型运行时

### 1.1 通道 A（独立复跑，非看报告）
运行器 `test_reports/f44/d/channelA/run_suite.py`（Python `subprocess` 调 `node.exe`→`vitest.mjs`，`creationflags=0x08000000` 无窗，单次 <5min）。日志 `test_reports/f44/d/channelA/*.log`。

| suite | project | passed | failed | RC | 耗时(s) |
|---|---|---|---|---|---|
| `EurekaLocalModelService.test.ts` | main | 16 | 0 | 0 | 7.8 |
| `eurekaLocalProvider.test.ts` | main | 13 | 0 | 0 | 8.3 |
| `eurekaDegradedToolAudit.test.ts` | main | 6 | 0 | 0 | 5.0 |
| `useLocalModelFallback.test.ts` | renderer | 11 | 0 | 0 | 4.9 |
| `ModelFallbackBanner.test.tsx` | renderer-browser | 3 | 0 | 0 | 5.8 |
| `runtimePaths.test.ts`（FC4） | main | 18 | 0 | 0 | 3.8 |

**A 面合计 49/49；FC4 18/18。** 与 A 报告数字一致但**由 D 独立复跑得出**。

### 1.2 独立 live llama-server（真二进制、随机端口、自 PID 清理）
驱动：`test_reports/f44/d/live/live_backend.py`（`creationflags=0x08000000`；端口 socket 随机；health 轮询 deadline 90s；结束 `terminate→kill`）。证据 `live/{live-cpu,live-vulkan}.json`、`live/summary.json`。

- **模型校验**：sha256 = `590d2479d401db206fe12a4562294d2de6211e06338a6e34fbad64b32f1469d0`（✔ 与 spec J3 一致）；size = `432,041,824`（✔）。三后端目录 `cpu/cuda/vulkan` 均存在 ✔。
- **`--list-devices`**：cuda = `(none)`；vulkan = `Vulkan0: RTX 4070 (12010 MiB)` + `Vulkan1: AMD Radeon 780M (18018 MiB)`；cpu = `(none)`。
- **CPU**：`/health` **200**（1.6s）→ `/v1/chat/completions` **200**，内容中文 `我是来自阿里云的超大规模语言模型，我叫Qwen。`（`chat_has_cjk=true`），pid 30740，清理后 `pid_alive=false`。
- **Vulkan**：`-ngl 99`，`/health` **200**（4.6s）→ chat **200** 中文，pid 12596；日志真 GPU 证据 `layer 0 is assigned to device Vulkan0 but Flash Attention over K/V rows is assigned to device CPU`（层卸载到 Vulkan0、FA 回落 CPU = llama.cpp 正常行为，未伪报）；清理后无残留。
- **残留检查**：`tasklist /FI "IMAGENAME eq llama-server.exe"` → 无任务；无自起端口残留。

> **路径事实修正**：实际运行时位于 `cherry-studio-v1.9/resources/runtime/`（非任务描述/部分文档写的仓根 `resources/runtime/`）。`EurekaLocalModelService.resolveEurekaLocalModelPaths` dev 取 `<repoRoot>/resources/runtime`，dev 下 `repoRoot`=cherry 工程 cwd，故一致（`EurekaLocalModelService.ts:108-130`）。

### 1.3 真实隔离 dev 端到端（offset 250，shallow attach）
- 安全前提：自有 `userData`=`test_reports/instances/dev-250/userData`；`--allow-no-provider`；共享核 23336(pid 25248)/桥 8770(pid 26840) **只 attach 不重启**；自有口 5423/9583/23583(+1 23584)；在 `OFFSET_REGISTRY.md` 领用并释放登记。
- 启动：`start_dev.py --allow-no-provider --json` → **status=ready**（39s），`health.healthy=true`，`kernel.reused=true`，`bridge.mode=shared-standalone-attach`。
- **真主进程服务 live**：CDP 调 `window.api.eurekaLocalModel.status()` → `{running:true, backend:"vulkan", port:11822, pid:29624, model:"qwen2.5-0.5b-instruct-q3_k_m", degraded:true}`。**这证明 A1 service 在真 Electron 主进程内成功探测并启动真实 llama-server（Vulkan）**——强于 A 的 redfirst 桩。
- **provider 注入**：强制「无标准 provider」（禁用 dev-250 自身 deepseek + 清 defaultModel，仅动实例隔离 userData）后 → 默认模型 = `eureka-local:qwen2.5-0.5b-instruct-q3_k_m`，provider `eureka-local` enabled，`apiHost=http://127.0.0.1:11822/v1`（指向真服务）。
- **端点真对话**：对 `11822/v1/chat/completions` POST → **200**（1.4s）中文回复，usage total=98。证明渲染层被接线的本地端点确实可对话。
- 证据：`e2e/probe_status.out.txt`、`e2e/probe_default.out.txt`、`e2e/chat_11822.out.txt`、`e2e/probe_providers.out.txt`。

### 1.4 FC1 未覆盖子链（诚实边界）
- **UI 层「chatbox 实际发消息」与「eureka 会话实际发消息」**：未驱动成功。dev-250 在强制切换后 chatbox 渲染出与本批无关的 `Assistant model is not set for assistant with name: 默认助手` 错误、无输入框（`e2e/dom_inputs.out.txt`），未强推规避以免污染。故 **UI 会话回合 = UNDECIDABLE**（服务/provider/端点层已 PASS，UI 回合未进入被测路径）。**不把 unit 当 live。**
- 热加载（核 `/config/reload`）未在 D 侧独立驱动 → 归 FC6 UNDECIDABLE（见 §7）。

---

## 2. FC2 降级默认与横幅

- **通道 A**：`useLocalModelFallback` 11 passed、`ModelFallbackBanner` 3 passed（renderer-browser 真 DOM 锚点）。
- **挂载核对**：`App.tsx:16` import、`App.tsx:60` `<ModelFallbackBanner />`（PersistGate 内、`U6Gate` 后）。
- **机判锚**：`ModelFallbackBanner.tsx:20-34` — `data-model-fallback-banner="on"` / `data-model-fallback-mode` / `data-model-fallback-configure="on"`；`visible` 由 `useLocalModelFallback.ts:93-94`（`!isStandardProviderConfigured`）决定。
- **live DOM 双态（真 dev-250，CDP 9583）**：
  - 无标准 provider（禁 deepseek + 清默认）→ `bannerPresent=true`，`bannerMode="vulkan"`，文案「本地降级模型（GPU Vulkan）建议配置标准模型 去配置」，`configureBtn=true`；默认模型切 `eureka-local`。证据 `e2e/banner_no_standard.out.txt`。
  - 配回标准 provider（deepseek enabled + 默认 deepseek-flash）→ 重载后 `bannerPresent=false`、`configureBtn=false`、默认 `deepseek-flash`。证据 `e2e/banner_with_standard.out.txt`。
- **判定：FC2 = PASS**（两态真实互逆，mode 与后端一致）。

---

## 3. FC3 降级工具审计

- **通道 A**：`eurekaDegradedToolAudit.test.ts` 6 passed（独立复跑）。
- **代码核对**（非只看报告）：
  - `eurekaDegradedToolAudit.ts:59-62` `isDegradedModelRef`（`eureka-local:` / `Cherry-eureka-local:`）。
  - `:78-96` `appendDegradedToolAudit`：**写失败只 warn、绝不 throw（不阻断工具）**；env `EUREKA_DEGRADED_TOOL_AUDIT_PATH` 覆盖。
  - `EurekaAgentService.ts:1327-1364`：仅 `degraded && (tool-call/result/error)` 时 append，`ok = kind!=='failed'`，置 `anyChunk.degraded=true`；`:1414-1416` 以 `isDegradedModelRef(session.model) || providerID==='Cherry-eureka-local'` 判 degraded。
  - `apiServer/utils/index.ts:26-30/47/84`：`withLocalProviderFallback` 仅无标准 provider 且服务 running 时注入。
- **live 真会话链路 = BLOCKED**：未在真 eureka 会话内触发一次读类工具并回读 `test_reports/f44/a/audit/degraded_tools.jsonl`（或 env 覆盖路径）的 `degraded=true`。原因：需「无标准 provider + eureka 代理回合 + 工具调用」全链，dev-250 已按纪律停止，且强行驱动会污染共享核会话面；不伪造工具链。
- **判定：FC3 = PASS（单元+代码）/ live = BLOCKED**。

---

## 4. FC4 三层根 / Resolver

- **通道 A**：`runtimePaths.test.ts` **18 passed**（独立复跑）。
- **红先证（独立复核变异体证据，非仅信报告）**：`test_reports/f44/b/red_runtimePaths.txt` 实测 `2 failed | 16 passed`：
  - M1（projectRoot 回退 appRoot）→ `RD-1 ... expected [Function] to throw an error` 失败（证明 J1 红线可红）。
  - M2（system→bundled）→ `RD-2 ... expected {path:'python'} got 'C:\\app\\resources\\runtime\\python\\python.exe'` 失败（证明 system 覆盖可红）。
  - 还原后 `green_runtimePaths_final.txt` 18 passed。
- **测试断言有意义**（`runtimePaths.test.ts`）：RD-1 `toThrow(/拒绝回退为 appRoot/)`；RD-2 `source==='system'` 且 path 不含 `runtime`；RD-3 env 覆盖三 mode；RD-4 `buildRuntimeEnv` 前 env 不变、PATH 前置保留原 PATH；posix 分隔符；llama backends 顺序 CUDA→Vulkan→CPU。
- **实现核对**：`runtimePaths.ts:69-93`（三根，projectRoot 缺失 throw `拒绝回退为 appRoot`）；`:53-56`（mode 三值，非法回落 bundled）；`:180-195`（system 返回命令名、非 bundled 绝对路径）；`:237-276`（`buildRuntimeEnv` 返回新对象，仅前置 bundled/env 绝对目录，`PYTHONNOUSERSITE` bundled/hybrid，不改全局）。
- **设计档**：`ledger/runtime_architecture.md`（J1/J2/PATH 注入/Doctor RD-1..RD-6/manifest 字段）+ `runtime-manifest.example.json`（`TODO_` 标注、模型 sha 小写）。**残余**：manifest `sizeBytes=0`、版本/sha 为 `TODO_`（打包批 F44-E defer），属设计档预期，不阻断 FC4。
- **判定：FC4 = PASS。**

---

## 5. FC5 技能一般化

- **独立 GREEN**：`python test_reports/f44/c/scan_generality.py` → `PASS: 0 operational hardcode violations`，**exit 0**（`fc5/scan_generality.txt`）。
- **独立 pytest**：`python -m pytest test_reports/f44/c/test_generality.py -q` → `5 passed`，exit 0（`fc5/pytest.txt`）。
- **独立 RED（D 自建，尊重 C 写面：用 `--skills-root` 临时根，不改 `.eureka/skills`）**：
  - 临时 skill 植入 `D:\eureka_agent\modules\...` → `FAIL: 1 operational hardcode violation(s) ... [D:\eureka_agent]`，**exit 1**（`fc5/red_injected.txt`）。
  - 移除探针 → `PASS: 0 ...`，**exit 0**（`fc5/red_removed_green.txt`）。
- **覆盖率事实**：`.eureka/skills` **22 个目录**（G0/G1/G2/G3/M1/M2/M3/M4-ring/M4-ten/S0/S1-gen/S1-merge/S2/S3/S5/S7-adapt/S7-scan/X1/X2/X4/X5/eureka-migration）。整树扫描 105 文件（C 报告口径）。
- **抽查关键路径**：`X1-anchor-purification/scripts/craft_audit.py` 默认 root/dirs 已 `.eureka`（:29/:82/:233/:259）；`G2-homura-agentsmd-forge/references` 用 `{MODULES_ROOT}`/`{SPECS_ROOT}` 占位、无绝对仓路径。
- **判定：FC5 = PASS。**（残余：X1 `selftest.py` T1 全仓 >5min、`BARE_RE` 潜在误报——C 已登记，D 复核不阻断。）

---

## 6. FC6 综合

### 6.1 通道 A 汇总（D 独立复跑）
FC1 49 + FC4 18 + f29 W6 回归 39 = **106 passed / 0 failed / 全 RC=0**。

### 6.2 f29 W6 回归（工程仓初始化 + 模型热加载未被 f44 改动回归）
f44 改动触及 `EurekaAgentService.ts`(degraded 区)、`apiServer/utils/index.ts`、`App.tsx`、`ipc.ts`、`preload`、new files；对 f29 W6 的初始化/模型绑定做只读关键单测：

| suite | passed | failed |
|---|---|---|
| `EurekaProjectInitService.test.ts`（W6-B 初始化） | 12 | 0 |
| `portSpectrum.siIsolation.test.ts`（projectRoot/隔离） | 4 | 0 |
| `portSpectrum.r8c.test.ts` | 19 | 0 |
| `AgentService.w9model.test.ts`（模型绑定） | 4 | 0 |

**39/39 passed → 未见 f44 引发的回归。**（热加载 live `/config/reload` 未独立驱动 → UNDECIDABLE，见 §7。）

### 6.3 benchmark 包（i5-8265U / E3-1230 v3）
落点 `test_reports/f44/d/benchmark_package/`：
- `run_bench.ps1`（ASCII-only，PS5.1 兼容；资源门 ≥6144MB；校验 model sha/size；随机端口；`/health` 轮询；`/completion` 取 llama.cpp 原生 `timings.predicted_per_second`；`-MaxSeconds` 代码级时限；自 PID 清理；结果追加 `results.csv`）。
- `README.md`（模型 sha `590D2479…1469D0` / size / 命令 / 预期字段 / 目标 CPU 估算 20–25 与 15–18 t/s / 诚实边界）。
- `results.csv`（字段：timestamp/host/cpu/backend/ngl/threads/model_sha/size/run/predicted_n/prompt_n/predicted_tps/prompt_tps/wall_s/status/note）。
- **本机自测（证明脚本可跑，非目标机数据）**：CPU 后端 → `predicted_tps=53.14`、`predicted_n=128`、`prompt_n=13`、status=PASS，sha 校验通过，自 PID 清理（`selftest_cpu.out.txt`）。**目标 i5/E3 真机数据待目标机执行者填入**（F44-D 不要求真机跑目标 CPU）。

### 6.4 FC6 判定
- PASS 子项：通道 A 全绿、live 本地模型（CPU/Vulkan/端点）、降级横幅双态、f29 W6 回归、benchmark 包可复现。
- **未绿**：FC3「真 eureka 会话工具调用→审计落盘」= **BLOCKED**；热加载 live = **UNDECIDABLE**。
- **FC6 = BLOCKED（复合未全绿），不宣布 PASS。** f44 整体 = 未闭合。

---

## 7. 未覆盖 / UNDECIDABLE / BLOCKED（诚实清单）

| # | 项 | 四值 | 原因 / 处置 |
|---|---|---|---|
| R1 | FC3 真 eureka 会话内工具调用→`degraded=true` 审计落盘 | **BLOCKED** | 需「无标准 provider + eureka 回合 + 工具调用」全链；dev-250 按纪律已停，强驱会污染共享核会话面；未进入被测路径，不伪造 |
| R2 | UI 层 chatbox / eureka **实际发消息回合** | **UNDECIDABLE** | 强制切 provider 后 chatbox 报无关 `Assistant model is not set` 错误、无输入框；服务/provider/端点层已独立验证 |
| R3 | 热加载 `/config/reload` live（不重启核） | **UNDECIDABLE** | 未在 D 侧独立驱动；仅核对既有机制（`OpenCodeKernelManager.ts:686`）与 f29 W6 单测 |
| R4 | benchmark 目标机（i5-8265U / E3-1230 v3）真机数据 | 待目标机 | 本包交付 + 本机自测通过；真机数据非 F44-D 本机要求 |
| R5 | 观测：标准 provider 在场时本地 llama 仍被起（启动 hydration 竞态） | 观察项（非 FAIL） | dev-250 初态有 deepseek 标准 provider，但 `eureka-local` 已注入且服务 running(vulkan@11822)；疑为 providers 空窗期 hook 触发 ensure。不影响正确性，但与「有标准 provider 不 ensure」预期有资源层偏差，建议主线程评估（`useLocalModelFallback.ts:97-126`） |
| R6 | manifest 真实版本/sha/size | 设计档预期 | `runtime-manifest.example.json` 为 `TODO_` 结构示例；打包批 F44-E defer |
| R7 | `.nodejs/...-win-x64/` 解压目录不完整 | 既有事实 | B 已登记；打包从 zip 重建 |
| R8 | traceAggregator typecheck 既有错误 | 既有 | 非本批；未修（边界） |

---

## 8. 复算命令（全部可独立复跑）

```powershell
# 通道 A（独立复跑 5 A suite + FC4 + f29 W6）
$P="D:\eureka_agent\test_reports\f44\d\channelA\run_suite.py"
python $P main src/main/services/__tests__/EurekaLocalModelService.test.ts main_EurekaLocalModelService
python $P main src/main/services/__tests__/eurekaLocalProvider.test.ts main_eurekaLocalProvider
python $P main src/main/services/__tests__/eurekaDegradedToolAudit.test.ts main_eurekaDegradedToolAudit
python $P renderer src/renderer/src/hooks/__tests__/useLocalModelFallback.test.ts renderer_useLocalModelFallback
python $P renderer-browser src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx rendererbrowser_ModelFallbackBanner
python $P main src/main/services/runtime/__tests__/runtimePaths.test.ts main_runtimePaths
python $P main src/main/services/__tests__/EurekaProjectInitService.test.ts f29w6_EurekaProjectInitService
python $P main src/main/apiServer/__tests__/portSpectrum.siIsolation.test.ts f29w6_portSpectrum_siIsolation
python $P main src/main/apiServer/__tests__/portSpectrum.r8c.test.ts f29w6_portSpectrum_r8c
python $P main src/main/services/agents/services/__tests__/AgentService.w9model.test.ts f29w6_AgentService_w9model

# FC1 live（CPU + Vulkan + list-devices + sha；自 PID 清理）
python D:\eureka_agent\test_reports\f44\d\live\live_backend.py

# FC5
python D:\eureka_agent\test_reports\f44\c\scan_generality.py
python -m pytest D:\eureka_agent\test_reports\f44\c\test_generality.py -q
# 独立 RED（临时根，tf 逾期不改 .eureka/skills）
# 见 §5；D 侧证据 test_reports/f44/d/fc5/{red_injected,red_removed_green}.txt

# benchmark（本机自测；目标机换 -Backend/-Threads）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\eureka_agent\test_reports\f44\d\benchmark_package\run_bench.ps1 -Backend cpu -Runs 1
```

### 补充原始证据（e2e dev-250，已停）
- `e2e/probe_status.out.txt`：`running:vulkan port:11822 pid:29624`
- `e2e/banner_no_standard.out.txt`：`bannerPresent:true mode:vulkan configureBtn:true`
- `e2e/probe_default.out.txt`：`defaultModel={provider:eureka-local}`
- `e2e/chat_11822.out.txt`：HTTP 200 + 中文
- `e2e/banner_with_standard.out.txt`：`bannerPresent:false`
- 启动/停止结果：`test_reports/instances/dev-250/start_dev_state.json`；`OFFSET_REGISTRY.md` 领用/释放行。

---

## 9. 给主线程的结论 + 建议修复点

**PASS**：FC1（服务/单元/live/端点）、FC2、FC4、FC5；f29 W6 回归 39/39 无回归；benchmark 包可复现。
**BLOCKED**：FC3 真会话工具审计落盘；**UNDECIDABLE**：UI chatbox/eureka 实际回合、热加载 live；**FC6 = BLOCKED（复合未全绿）**；**f44 整体未闭合**。

需要关注/修复（file:line）：
1. （R5 观察）标准 provider 在场时本地 llama 仍被起：核实 `useLocalModelFallback.ts:97-126` 在 `providers` 首帧为空（persist 未水合）时触发 `ensure()` 的时序，避免有标准 provider 仍无谓启动本地模型（资源层，非正确性）。
2. （R1）若需 FC3 live 闭合：在**隔离且无标准 provider** 的环境跑一次 eureka 读类工具回合并回读 `degraded_tools.jsonl`；建议主线程在跨线协同窗口内安排（需共享核会话面协调）。
3. （R2）UI 回合验证：建议用 playwright（python 已装）在干净 profile 下驱动；本机 dev-250 因 assistant-model 绑定错误未驱动。
4. 文档路径口径：运行时实际在 `cherry-studio-v1.9/resources/runtime/`，建议 spec/README 明确 dev 与 packaged 的 runtimeRoot 差异（`EurekaLocalModelService.ts:108-130`）。
5. 打包批（F44-E defer）：manifest `TODO_` 版本/sha/size、`.nodejs` 从 zip 重建。

---

## 10. 逐节点召回块（向下传递，逐字保留）

> 每次委派 / 每个节点 / 每个检查点必须显式召回：
> - skill 名：`G0-zero-mask-meta-discipline-ritual`
> - 别名：Zero / lelouch
> - 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。
>
> 本节点（F44-D）已逐节点召回；本报告被下游读取/续接时须继续召回。
