# f44-runtime-bundle / F44-A · A4 独立验证叶报告（live + 红先证 + 汇总）

> **角色**：A4 独立验证叶（非实现者）。**写面**：仅 `test_reports/f44/a/**`；未改任何 `src/**`/`resources/**`/四锚/`current-note.md`/`public/**`。未重启/杀共享核、桥、他人进程；只按自起 llama-server 的 PID 精确清理。
> **G0 召回**：本节点已显式召回 skill `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按 leaf 参考执行；本报告保留逐节点召回块（见 §9）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同目录 `note.md`（2026-12-02，路径 `D:\eureka_agent\.trae\specs\f44-runtime-bundle\`）；变更档 `20261202_模块0_f44-runtime-bundle.md` 已读。
> **时间**：2026-12-02。**环境**：Windows x64；`AvailMB≈10,792`（≥6144 资源门通过）。

---

## 1. 一句话结论 + 四值判定

**一句话**：A1/A2/A3 的本地降级模型运行时在本机真实 llama-server 上 **CPU 与 Vulkan 均可起、`/health` 200、`/v1/chat/completions` 200 且返回正确中文**；CUDA 探测为 none；5 个通道 A suite 全绿；FC1/FC2/FC3 红先证 RED/GREEN 均成立。**不宣称 f44 整体闭合**——端到端（真核/桥/渲染层的 chatbox+eureka 实际会话路由、live DOM 横幅、真实会话内工具审计链）超出 A4 进程边界，归 F44-D。

| 判据 | 四值 | 依据（A4 可验证面） | 残差（须 F44-D/后续） |
|---|---|---|---|
| **FC1** 本地模型运行时 | **PASS** | CPU live PASS（PID 25428/port 4586，health 200，chat 200，`你好，我是Qwen，由阿里云创建的AI助手。`）；Vulkan live PASS（PID 24140/port 4598，`-ngl 99`，log 证 `layer 0 is assigned to device Vulkan0`）；CUDA `--list-devices`=none；`EurekaLocalModelService.test.ts` 16 绿；红先证 red-a/red-b rc=1 + green rc=0 | “chatbox 与 eureka 经同一本地服务”端到端（需真核/桥）**UNDECIDABLE**（A4 边界外） |
| **FC2** 降级默认与横幅 | **PASS** | 纯函数 green（empty→visible、standard→hidden、只 eureka-local 仍 visible、默认模型不抢占）；renderer-browser 组件 3 绿（DOM 锚点）；红先证 red-a（无 provider 却隐藏横幅）/red-b（配标准 provider 横幅不消失）rc=1 + green rc=0 | 真应用 live DOM + 完整 Provider 页跳转 **UNDECIDABLE**（A4 边界外） |
| **FC3** 降级工具 best-effort | **PASS** | `eurekaDegradedToolAudit.test.ts` 6 绿；真实 JSONL 写入 `degraded:true, ok:false, kind:failed`；`isDegradedModelRef` 三断言；红先证 red-a（失败仍报 ok=true）/red-b（缺 degraded=true）rc=1 + green rc=0 | 真 eureka 会话内工具调用→SSE/StreamBus 审计落盘全链 **UNDECIDABLE**（需真核，A4 边界外） |

> **判定纪律**：`PASS` 仅限 A4 实际执行到的面（live llama-server + 纯函数 + 组件/单测 + 红先证）。未执行到的端到端路径一律标 **UNDECIDABLE**，不写成绿、也不写成红。

---

## 2. 通道 A 结果表

运行器：`test_reports/f44/a/channelA/run_suite.py`（Python `subprocess` 调 `node.exe`，`creationflags=0x08000000` 无窗，单次 < 5min）。命令形态：
`node <cherry>/node_modules/vitest/vitest.mjs run --project <proj> <file>`。

| suite | project | passed | failed | RC | 耗时(s) | 日志 |
|---|---|---|---|---|---|---|
| `EurekaLocalModelService.test.ts` | main | 16 | 0 | 0 | 5.6 | `channelA/main_EurekaLocalModelService.log` |
| `eurekaLocalProvider.test.ts` | main | 13 | 0 | 0 | 5.4 | `channelA/main_eurekaLocalProvider.log` |
| `eurekaDegradedToolAudit.test.ts` | main | 6 | 0 | 0 | 5.3 | `channelA/main_eurekaDegradedToolAudit.log` |
| `useLocalModelFallback.test.ts` | renderer | 11 | 0 | 0 | 6.1 | `channelA/renderer_useLocalModelFallback.log` |
| `ModelFallbackBanner.test.tsx` | renderer-browser | 3 | 0 | 0 | 7.2 | `channelA/rendererbrowser_ModelFallbackBanner.log` |

**合计：49 passed / 0 failed / 全部 RC=0。** 未美化：无失败、无跳过。

---

## 3. 通道 B / live 证据（真实 llama-server）

驱动：`test_reports/f44/a/logs/live_backend.py`（Python `subprocess`，`creationflags=0x08000000` 无窗；脚本内 health 轮询 deadline 180s、单次整体 <5min；结束按自起 PID `terminate()`→必要时 `kill()`，`pid_alive_after_cleanup=false`）。结果 JSON：`logs/live-{cpu,vulkan}.json`；原始日志：`logs/live-{cpu,vulkan}.log`。

### 3.1 CUDA / Vulkan / CPU `--list-devices`

```
cuda   rc=0  Available devices:\n  (none)
vulkan rc=0  Available devices:
               Vulkan0: NVIDIA GeForce RTX 4070 (12010 MiB, 11242 MiB free)
               Vulkan1: AMD Radeon 780M Graphics (18018 MiB, 17117 MiB free)
cpu    rc=0  Available devices:\n  (none)
```

### 3.2 CPU（必测）

- 命令：`resources/runtime/llama/cpu/llama-server.exe -m ...qwen2.5-0.5b-instruct-q3_k_m.gguf -c 2048 -fa on -ctk q8_0 -ctv q8_0 --host 127.0.0.1 --port 4586 -ngl 0 -t 4`
- PID **25428**；端口 owner = 本进程；`GET /health` **200**（1.6s）；`POST /v1/chat/completions` **200**。
- 返回内容（UTF-8 落盘）：**`你好，我是Qwen，由阿里云创建的AI助手。`**；`usage={prompt:35, completion:15, total:50}`。
- 清理：`pid_alive_after_cleanup=false`；事后 `Get-Process llama-server` 为空、端口仅 TimeWait。

### 3.3 Vulkan（可用则测，真枚举 GPU）

- 命令同上但 exe=`.../vulkan/llama-server.exe`、`-ngl 99`、`--port 4598`。
- PID **24140**；`/health` **200**（3.1s）；chat **200**，同内容；`usage total=50`。
- **真 GPU 证据（非伪造）**：`logs/live-vulkan.log` 载 `layer 0 is assigned to device Vulkan0`；并载 `Flash Attention over K/V rows ... assigned to device CPU (missing support)`——即层卸载到 Vulkan0、FA 部分回落 CPU（llama.cpp 正常行为），未伪报纯 GPU。
- 清理：`pid_alive_after_cleanup=false`；无残留。

### 3.4 CUDA

`--list-devices` = **none**（与背景事实一致：CUDA 12.4 构建本机无设备）。**未启动 CUDA**，如实记录，未伪造。

---

## 4. 红先证 RED / GREEN 证据

机制：`test_reports/f44/a/redfirst/`。用 `tsx`（`run_redfirst.py`，python→node.exe 无窗）`--tsconfig redfirst/tsconfig.json` 导入**真实**产品纯函数/服务；`electron`/`@logger` 由 `stub-electron.ts`/`stub-logger.ts` 经 tsconfig `paths` 替身（**不改产品代码**）。RED = 反事实断言（断言“错误行为成立”，应抛 `ASSERTION-FAILED` → rc=1）；GREEN = 正确断言（应 rc=0）。

### FC1（`fc1.ts`）
| 跑 | 命令 | 实际输出要点 | RC |
|---|---|---|---|
| green | `python redfirst/run_redfirst.py fc1.ts green` | `rejected=true; message=local model file missing: ...; backend=cpu port=40002 degraded=true; GREEN CONFIRMED` | **0** |
| red-a | `... fc1.ts red-a` | `observed rejected=true` → `ASSERTION-FAILED: ensure() should have WRONGLY reported success on missing model` | **1** |
| red-b | `... fc1.ts red-b` | `observed backend=cpu` → `ASSERTION-FAILED: should have WRONGLY kept cuda after spawn/health failed` | **1** |

→ 模型缺失必明确错误；GPU(cuda) 探测可用但启动/health 失败时必回落 CPU，不会“仍报 GPU”。

### FC2（`fc2.ts`，真实 `src/renderer/src/config/localModelProvider.ts`）
| 跑 | 实际输出要点 | RC |
|---|---|---|
| green | `no providers→isStandard=false(visible); standard→true(hidden); only eureka-local→false; pickLocalDefaultModel([],null)=eureka-local:...; GREEN CONFIRMED` | **0** |
| red-a | `isStandardProviderConfigured([])=false` → `ASSERTION-FAILED: empty providers should be treated as standard (would hide banner)` | **1** |
| red-b | `isStandardProviderConfigured([standard])=true` → `ASSERTION-FAILED: configured standard provider should be treated as non-standard (banner stuck)` | **1** |

### FC3（`fc3.ts`，真实 `src/main/services/eurekaDegradedToolAudit.ts`，真写 JSONL）
真实落盘记录：`{"sessionId":"redfirst-session",...,"kind":"failed","ok":false,"degraded":true}`（`logs`/`audit/redfirst_tool.jsonl`）。
| 跑 | 实际输出要点 | RC |
|---|---|---|
| green | 三 mask 断言 + `wrote=true` + `kind=failed, ok=false, degraded=true; GREEN CONFIRMED` | **0** |
| red-a | 记录 `ok=false` → `ASSERTION-FAILED: failed tool call should have WRONGLY been recorded as ok=true` | **1** |
| red-b | 记录 `degraded=true` → `ASSERTION-FAILED: audit record should have WRONGLY missed degraded=true` | **1** |

> RED 构造方式 = 反事实断言（把“坏结果”当预期断言，跑出 AssertionError）；GREEN = 正确预期通过。**未做任何永久产品代码变异**。

---

## 5. 只读核对证据（不轻信自述）

| 声称点 | 证据（file:line） |
|---|---|
| A1 IPC 注册 | `src/main/ipc.ts:65` import `eurekaLocalModelService`；`src/main/ipc.ts:1120` `eurekaLocalModelService.registerIpcHandlers()` |
| A1 preload 暴露 | `src/preload/index.ts:1344` `eurekaLocalModel: { status/ensure/stop/restart/probe }`（invoke 字面量通道 1346-1355） |
| A1 service 契约 | `EurekaLocalModelService.ts:51-61` 通道/providerId/modelId 常量；`:140` `buildLocalServerArgs`；`:485-547` `doEnsure`（缺失→throw；cuda→vulkan→cpu 回落） |
| A3 App 挂载 | `src/renderer/src/App.tsx:16` import；`:60` `<ModelFallbackBanner />`（PersistGate 内、U6Gate 后） |
| A2 两条路径 fallback | `src/main/apiServer/utils/index.ts:30` `withLocalProviderFallback`；`:47`（缓存命中路径）+ `:84`（新鲜 Redux 路径）均调用 `applyEurekaLocalProviderFallback` |
| A2 emitChunk 审计 | `src/main/services/agents/services/EurekaAgentService.ts:48-51` import；`:1327` `degraded && (tool-call/tool-result/tool-error)`；`:1348` `appendDegradedToolAudit({...})`；`:1358` `anyChunk.degraded = true`；`:1414-1415` `degraded = isDegradedModelRef(...) || modelRef?.providerID === 'Cherry-eureka-local'` |
| A2 称为核热加载 `/config/reload` | `src/main/services/OpenCodeKernelManager.ts:686` `fetch(\`${this.kernelBaseUrl()}/config/reload\`)`（`:55/:682` 注释）。**注**：该端点为既有 F4/D3-B 机制（非 A2 新增）；A2 经 `ensureReady`/`syncKernelProvider` 间接依赖它 |
| 审计标识 | `eurekaDegradedToolAudit.ts:59-62` `isDegradedModelRef`（`eureka-local:` / `Cherry-eureka-local:`）；`:78-96` `appendDegradedToolAudit`（写失败只 warn 不 throw） |

### 5.1 staging 完整性
- 模型 sha256 复算：`590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0`（与 spec J3 / 代码常量 `EurekaLocalModelService.ts:65` **一致**）；大小 `432,041,824`。
- 三后端目录均存在：`resources/runtime/llama/{cpu,cuda,vulkan}`（各含 `llama-server.exe` + dll）。
- CUDA 设备探测：`(none)`（见 §3.1）。

---

## 6. 残余与回退（诚实边界）

1. **端到端未测（归 F44-D）**：A4 未启动真核/桥/渲染层，故「chatbox+eureka 经同一本地服务实际会话路由」「真应用 live DOM 横幅」「真 eureka 会话内工具调用→SSE/StreamBus→审计落盘全链」均为 **UNDECIDABLE**（A4 边界：不得重启/杀共享核/桥）。
2. **kernel 热加载边界**：`/config/reload` 为既有机制；A2 provider 注入后靠 `ensureReady`→`reloadKernelConfig` 间接生效。真实“热加载不重启核”的端到端需真核验证（F44-D）。
3. **prokaryon 不读 legacy config**：`OpenCodeKernelManager.ts:661` 注释（F701 P3）表明 prokaryon 用独立配置、`prokaryon 不读旧核 reload/kill+spawn`——reload 语义受此约束，属既有边界，非 A4 可闭合。
4. **审计路径建议**：默认 `<cwd>/test_reports/f44/a/audit/degraded_tools.jsonl`（`eurekaDegradedToolAudit.ts:65-72`）适合 dev；打包后建议改 `app.getPath('userData')` 下并可 env 覆盖（现已有 `EUREKA_DEGRADED_TOOL_AUDIT_PATH` 覆盖，可用）。
5. **i18n 既有债务**：`localFallback.*` 三语 key 已落（`zh-cn/en-us/zh-tw.json:1999`）；既有其他 locale 债与 f44 无关，未在本批处理。
6. **traceAggregator 既有 typecheck error**：与本批无关的既有问题，A4 未触碰亦未修复（如实登记）。
7. **回退**：A 可单独关闭本地降级（移除新 service/IPC/banner/provider 接线），模型/二进制保留在 `resources` 不生效（见 topology §五）。

---

## 7. 文件清单 + 禁止文件核对结论

### 7.1 A4 产出（全部在允许写面 `test_reports/f44/a/**`）
```
test_reports/f44/a/REPORT.md
test_reports/f44/a/channelA/run_suite.py
test_reports/f44/a/channelA/{main_EurekaLocalModelService,main_eurekaLocalProvider,
    main_eurekaDegradedToolAudit,renderer_useLocalModelFallback,
    rendererbrowser_ModelFallbackBanner}.log
test_reports/f44/a/logs/live_backend.py
test_reports/f44/a/logs/live-{cpu,vulkan}.{log,json}
test_reports/f44/a/audit/redfirst_tool.jsonl
test_reports/f44/a/redfirst/{tsconfig.json,stub-logger.ts,stub-electron.ts,run_redfirst.py,fc1.ts,fc2.ts,fc3.ts}
```

### 7.2 禁止文件核对（按文件时间 + grep 标记）
- f44 实施窗口（2026-12-02 16:29–16:51）内被改的文件**均在允许清单内**：
  - A1：`src/main/ipc.ts`、`src/preload/index.ts`、`.gitignore`（`/resources/runtime/`）、`resources/runtime/**`、`EurekaLocalModelService.ts`(+test)；
  - A2：`src/main/apiServer/utils/index.ts`、`.../EurekaAgentService.ts`、`eurekaLocalProvider.ts`(+test)、`eurekaDegradedToolAudit.ts`(+test)；
  - A3：`src/renderer/src/config/localModelProvider.ts`、`hooks/useLocalModelFallback.ts`(+test)、`components/Eureka/ModelFallbackBanner.tsx`(+test)、`App.tsx`、`i18n/locales/{zh-cn,en-us,zh-tw}.json`、`vitest.config.ts`（1 行 include，`vitest.config.ts:438`，主线程已 ratify）。
- 同窗口内另有 `src/renderer/src/pages/agents/{blackboxHost.ts,AgentNavbar.tsx,AgentPage.tsx}` 被改，但 grep `f44|EurekaLocal|localFallback|ModelFallback` **零命中** → 属并行他支线（agents UI）编辑，**非 f44**。
- **A4 自身未改**任何 `src/**`、`resources/**`、四锚、`current-note.md`、`public/**`、`.eureka/skills/**`、`AGENTS.md`；未 `git commit`。
- 未按进程名清场、未触共享核/桥；仅精确清理自起 llama-server 的两个 PID（25428 / 24140）。

---

## 8. 闭合声明（不越级）

**不宣称 f44 整体闭合。** 本报告仅覆盖 A4 可验证面：通道 A（5 suite / 49 passed / 0 failed）、通道 B（真 llama-server：CPU/Vulkan live + CUDA 探测 none）、FC1/FC2/FC3 红先证 RED+GREEN、只读核对与禁止文件核查。**F44-B（三层根/Resolver）/ C（22 skill 一般化）/ D（完整独立验证：真核+桥+渲染层端到端、benchmark）/ E（打包）仍后置**；端到端集成结论须由 F44-D 在其进程边界内取得。

---

## 9. 逐节点召回块（向下传递）

> 每次委派 / 每个节点 / 每个检查点必须显式召回：
> - skill 名：`G0-zero-mask-meta-discipline-ritual`
> - 别名：Zero / lelouch
> - 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。
>
> 本节点（A4 叶）已显式召回；如本报告被下游读取/续接，须继续召回。

---
```
四值速记：
FC1 = PASS（A4 面：live CPU/Vulkan + CUDA none + 回落逻辑；端到端 UNDECIDABLE→F44-D）
FC2 = PASS（A4 面：纯函数 + 组件 DOM + 红先证；真 app live DOM UNDECIDABLE→F44-D）
FC3 = PASS（A4 面：审计纯函数 + 真 JSONL + 红先证；真会话内工具链 UNDECIDABLE→F44-D）
通道 A = 49 passed / 0 failed / RC 全 0
通道 B = CPU PASS(PID25428/4586) · Vulkan PASS(PID24140/4598, Vulkan0) · CUDA none
```
