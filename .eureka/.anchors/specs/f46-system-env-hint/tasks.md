# f46-system-env-hint · 执行面（tasks.md）

> **锚位**：四锚点之「执行面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = 本文件 / 证据 = `checklist.md`）。
> **状态**：**已闭合（最终）**；人类 [V] 已裁（2026-12-03）；GN-004 第三轮 `CAUTION`（无 HARD）+ 最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = `CAUTION`（无 HARD）；Homura 已固定 **v5/gen5**（`FIXED.json`）；P1–P6 已执行并回填证据；人类 2026-12-03 授权收口闭合。
> **三值**：`已闭合` / `未闭合` / `当前不可判定`；批次另用 `未开始` / `进行中` / `阻塞` / `已完成`。

## 〇、人类 [V] 裁决（2026-12-03）

| 节点 | 裁决 | 对执行的影响 |
|---|---|---|
| V1 作用域 | **`eureka + 子代理`**（治理三族 Geass/Homura/GN-004 不注入；`all` 留扩展开关） | P3 默认 scope = `eureka+subagents`；P3/P5 需测三种 scope |
| V2 默认开关 | **默认 on**（`EUREKA_SYSTEM_HINT=off` 逃生门） | P2 默认 `system_hint_enabled=True`；测试基线 off |
| V3 未知回退 | **两者未知不注入**（单侧已知只写已知侧） | P1 模板/回退；P3 unknown 用例 |
| V4 可观测 | **仅启动日志**（不新增 `/healthz` 字段） | P4 只写 `server.py` 日志；不改 `http_api.py` |
| V5 跨平台验收 | **接受残余 + 后续真机批**（Windows live + mock 矩阵；mac/linux 真机登记） | P5 证据按此收口；checklist CP2 标注残余 |

## 一、任务总览（波次 / 批次）

| 波次 | [P]组 | 成员 | 装置 / 约束 |
|---|---|---|---|
| **A** | A0 | P0 接口冻结 + 测试基线 | lead 自持；无代码交付；冻结 `SystemEnvHint`、config 字段、模板、日志格式、`conftest.py` off 基线、env 读取位置 |
| **G0（实现前门）** | — | P6b GN-004 最终版 → P6c 人类 [V] 记录 → P6d Homura 固定 | **必须在 B1/B2 之前完成**；A0 后执行；固定完成前不得进入实现 |
| **B1** | B1 | P1 检测器 + P2 配置 | 两叶并行；P1 新文件 / P2 `config.py`；写面不相交 |
| **B2** | B2 | P3 装配 + P4 启动可观测 | 依赖 P1/P2 的真实产物（非仅签名）；两叶并行；P3 `prompt_assembly.py` / P4 `server.py` |
| **C** | C1 | P5 通道 A + 回归 | 叶；单测/集成；不碰产品代码 |
| **D** | D1 | P5 通道 B + live | 叶；真实 prokaryon + 本地 capture provider；隔离实例 |
| **E（实现后）** | E1 | P6-post 四锚回填 + 最终检查 | lead + 独立复核叶；不替代 G0 门 |

**分配核对**：P1–P6 = 6 个交付点；A0 接口冻结不计 N；B1 = {P1,P2} = 2 点；B2 = {P3,P4} = 2 点；P5 子阶段；P6 分 G0（P6b/P6c/P6d）与 E（P6a/P6-post）。与 `topology.md §一/§五` 一致。

## 二、工作包任务清单（逐点勾选）

### 波次 A — 接口冻结（无代码交付）

- [x] **A0**：冻结 `SystemEnvHint` dataclass、`detect_system_env()`/`build_hint_text()` 签名、`ExecConfig` 新字段名/env 名、提示模板/回退、startup 日志格式、**off 基线策略**（`conftest.py` 单写；P3 回归用 `EUREKA_SYSTEM_HINT=off` env 直跑）与 **env 读取位置 = `build_system_text` 装配期运行时读 `os.environ`**。产出 `test_reports/f46/INTERFACE_FREEZE.md`（109 lines）。判据满足：B1/B2 据此并行；A0 未改产品代码。

### 波次 G0 — 实现前门（A0 后、B1 前）

- [x] **P6b GN-004 最终版**：第三轮 task 入口 `ses_dc6d8e7d6ffe07DYD4q7QPschi` = `CAUTION`（无 HARD）；H1/H2 已真正修好，S1–S3 已修。记录见 `spec.md §九`。
- [x] **P6c 人类 [V] 记录**：V1–V5 已于 2026-12-03 裁决并回填四锚（见 §〇）。
- [x] **P6d Homura 固定**：`.eureka/.anchors/specs/f46-system-env-hint/` 已生成 `FIXED.json`（当前 `version=v5`、`gen=5`、5 文件 sha256 全 MATCH；v1–v4 归档）。固定完成 → 最终闭合。

### 波次 B1 — 实现（[P] 并行：P1/P2）

- [x] **P1 检测器**：实现 `session/system_env_hint.py`（396 lines）；OS/中文检测、模板、`lru_cache(maxsize=1)`、override；只读、无每请求 subprocess/网络。证据：`test_reports/f46/channel_a/unit_system_env_hint.json`、`indep_verify_20261203T092905Z/run_matrix`。
- [x] **P2 配置**：`session/config.py` 追加 `system_hint_enabled/scope/os/chinese/text` + `from_env`（严格布尔：非法回退默认、非法≠off）；默认 on、测试 env off。证据：`indep_verify_20261203T092905Z/run_matrix`（FC3）。

### 波次 B2 — 实现（[P] 并行：P3/P4，依赖 B1 真实产物）

- [x] **P3 装配**：`session/prompt_assembly.py` 新增 step 6 + 指纹（enabled/scope/text）；保持 f45 顺序；on/off/unknown/scope 矩阵；env override 变化使缓存失效。证据：`test_reports/f46/channel_a/prompt_assembly.json`、`indep_verify_20261203T092905Z/run_matrix`。
- [x] **P4 启动可观测**：`session/server.py` 启动路径（`build_runtime` 前）调用 `log_startup_hint()`；一行日志；不逐请求。证据：`test_reports/f46/startup_log.txt`、`indep_verify_20261203T092905Z/run_live`、`http_fullstack/startup_log_on.txt`。

### 波次 C — 通道 A + 回归

- [x] **P5a 通道 A**：`test_system_env_hint.py` / `test_prompt_assembly_system_hint.py` / `test_server_system_hint.py`；`conftest.py` off 基线（单写）；红先证两跑；回归。证据：`channel_a/run_new_03`（新测）、`channel_a/run_reg_01`（f45 off）、`channel_a/run_red_01` + `run_green_01`（红先证）。
- [x] **P5b 集成**：in-process 真实 `ExecutionService` + `_CaptureRunner`；断言 system 只进模型请求、不进 durable/`/message`。证据：`test_execution_system_hint.py`、`channel_a/integration_execution.json`。

### 波次 D — 通道 B + live

- [x] **P5c 通道 B capture**：in-process 真实 prokaryon（ExecutionService + ModelRunner + 本地 HTTP capture）→ PASS（on 含 / off 不含）。证据：`test_reports/f46/channel_b/capture_{on,off}.json` + `capture_summary.json` + `REPORT.md`。
- [x] **P5c-httpfull（追加，非原计划）**：真实 `session/server.py` HTTP 全栈（gateway + exec router + shard_worker）+ 本地 capture provider → PASS（on 含 / off 不含；`/session` 201、`/prompt` 202、`messages[0]=system`）。执行叶 `ses_dc4c554ecffeL6uvKp6lZW1pYA`。证据：`test_reports/f46/http_fullstack/**`。
- [x] **P5d Windows live**：隔离真实进程启动 `server.py`，读启动日志得 `os=windows chinese=True`；按自身 PID 树清理。证据：`test_reports/f46/startup_log.txt`、`indep_verify_20261203T092905Z/run_live`。
- [x] **P5e 独立复核**：新起独立叶（`ses_dc4c58564ffeNtDgrrt0dNjdW5`）只读四锚+代码+原始事实，重跑 5 个独立脚本（全新 run-scoped 目录）→ 5/5 PASS；不复用实现者结论/零填充文件。证据：`test_reports/f46/INDEPENDENT_VERIFY.md`、`indep_verify_20261203T092905Z/**`。

### 波次 E — 实现后收口（P6-post）

- [x] **P6a 四锚回填 + 变更档**：`note.md`、`checklist.md`、`tasks.md`、`spec.md §九/§十` 与本文件已回填执行结果；变更档 `.trae/documents/20261203_模块0_系统环境提示.md` 已写（本次续接中层执行；主线程台账待回填）。
- [x] **P6-post 最终检查**：写面审计（baseline 176 文件对比：changed = config/prompt_assembly/server/conftest；added = 5 个 f46 白名单文件；missing=0；无白名单外命中）+ FC1–FC13 三值 + 交付前清单。不替代 G0 门与人类签收。

> 勾选至多表示**动作完成**；**闭合须证据**（见 `checklist.md`）。

## 三、[P] 并行合法性依据（可复算）

| 组 | 依据 |
|---|---|
| B1 = {P1,P2} | 写面两两不相交（P1 新文件 / P2 `config.py`）；二者均仅依赖 A0 冻结的接口；无相互严格依赖 → 可并行。 |
| B2 = {P3,P4} | P3/P4 均**真实依赖** P1/P2 的运行时产物（P3 import `system_env_hint` + 读 config 字段；P4 调 `get_system_hint`/config），故必须在 B1 完成后开工；P3 `prompt_assembly.py` 与 P4 `server.py` 写面不相交 → 可并行。 |
| C1 = {P5a,P5b} | P5a 写测试文件；P5b 写集成测试；文件级隔离；均不碰产品代码；默认串行以省上下文。 |
| D1 = {P5c,P5d,P5e} | P5c 用隔离实例 + capture；P5d 用另一隔离实例读日志；P5e 只读证据。装置共享但用 offset/实例隔离，按调度串行。 |

## 四、逐次委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持「待回填（启动后填入真实拉起 ID）」；**禁止填状态描述**。主线程内联执行注明「主线程（非 subagent）」。**禁止编造 ID**。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 组级包 / 组级 owner | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 | A0 | 主线程（非 subagent） | 接口冻结 + off 基线策略 | topology §八 | `test_reports/f46/INTERFACE_FREEZE.md` | `note.md §四` | 接口冻结包 / f46 lead（子代理） | 重开 A0 | 主线程（非 subagent） | 已完成 |
| P6b | G0 | GN-004 | 最终版独立观察 | checklist §五 对照物 | GN-004 记录（无 HARD 或 SOFT 分级） | `note.md §四` | G0 组级包（GN-004 审查）/ f46 lead（子代理） | 修正后完整重审 | `ses_dc6d8e7d6ffe07DYD4q7QPschi`（第三轮 task；第一轮 governance `ses_nxpxpnd766rmiu735elmhvmt`；第二轮 task `ses_dc6e4a240ffej4ZH5fPvXRu58e`） | 已完成：第三轮 CAUTION（无 HARD）；S1–S3 已修 |
| P6c | G0 | 主线程（非 subagent） | 人类 [V] 记录 | spec §2.1 | 人类裁决记录 | `note.md §四` | G0 组级包（人类 [V]）/ 人类 + f46 lead | 回到 V1–V5 选项 | 主线程（非 subagent） | 已裁（2026-12-03） |
| P6d | G0 | Homura | 固定 `.eureka/.anchors/specs/f46-system-env-hint/` | P6b 无 HARD + P6c 记录 | 固定指纹 | `checklist.md §三` | G0 组级包（Homura 固定）/ Homura | 回到 P6b/P6c | 未记录（Homura 执行；产物 `FIXED.json` v1 可溯） | 已完成（v1，2026-12-03T07:55:06+08:00） |
| P1 | B1 | general | 检测器 | topology §八 P1 | `system_env_hint.py` + 单测 | `note.md §四` | B1 组级包（检测器+config 接口）/ f46 lead（子代理） | 关闭开关/A0 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（证据 `unit_system_env_hint.json` / `indep_verify_.../run_matrix`） |
| P2 | B1 | general | 配置 | topology §八 P2 | `config.py` 新字段 + 单测 | `note.md §四` | B1 组级包（检测器+config 接口）/ f46 lead（子代理） | 删除新字段/A0 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（证据 `indep_verify_.../run_matrix` FC3） |
| P3 | B2 | general | 装配 | topology §八 P3 | `prompt_assembly.py` section 6 + 单测 | `note.md §四` | B2 组级包（依赖 B1 产物）/ f46 lead（子代理） | 移除 section 6/A0 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（证据 `channel_a/prompt_assembly.json`） |
| P4 | B2 | general | 启动日志 | topology §八 P4 | `server.py` + 单测 | `note.md §三` | B2 组级包（依赖 B1 产物）/ f46 lead（子代理） | 删除日志/A0 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（证据 `startup_log.txt` / `indep_verify_.../run_live`） |
| P5a | C1 | general | 通道 A + 回归 | topology §八 P5 | `test_*` + `test_reports/f46/channel_a/**` | `checklist.md §二` | C1 组级包（测试证据）/ f46 lead（子代理） | 修实现/回退 P1–P4 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（`run_new_03` / `run_reg_01` / `run_red_01` / `run_green_01`） |
| P5b | C1 | general | 集成/持久化检查 | topology §八 P5 | `test_execution_system_hint.py` + 证据 | `checklist.md §二` | C1 组级包（测试证据）/ f46 lead（子代理） | 修装配/回退 P3 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（`integration_execution.json`） |
| P5c | D1 | general | 通道 B capture | topology §八 P5 | `test_reports/f46/channel_b/capture_*.json` | `checklist.md §二` | D1 组级包（capture/live/复核）/ f46 lead（子代理） | 回退 P3/P4 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（`channel_b/capture_summary.json`） |
| P5c-httpfull | D1 | general | HTTP 全栈端到端（追加） | 本任务 §3 | `test_reports/f46/http_fullstack/**` | `checklist.md §二` | D1 组级包（capture/live/复核）/ f46 lead（子代理） | 回退 P3/P4 | `ses_dc4c554ecffeL6uvKp6lZW1pYA` | 已完成（PASS；`http_fullstack/REPORT.md`） |
| P5d | D1 | general | Windows live | topology §八 P5 | `test_reports/f46/startup_log.txt` | `note.md §三` | D1 组级包（capture/live/复核）/ f46 lead（子代理） | 回退 P1/P4 | 未记录（上一轮实现叶，中断未回填；禁止编造） | 已完成（`startup_log.txt`） |
| P5e | D1 | general | 独立复核 | topology §八 P5 | `INDEPENDENT_VERIFY.md` | `checklist.md §二` | D1 组级包（capture/live/复核）/ f46 lead（子代理） | 重跑 P5c/d | `ses_dc4c58564ffeNtDgrrt0dNjdW5` | 已完成（5/5 PASS；新 run-scoped `indep_verify_20261203T092905Z/**`） |
| P6a | E1 | 中层续接 lead（非主线程） | 四锚回填 + 变更档 | spec §九/§十 | 四锚回填 + 变更档 | `note.md §三` | E1 组级包（实现后收口）/ f46 lead（子代理） | 回到最近检查点 | 未记录（本中层执行，主线程台账待回填） | 已完成（本文件 + 变更档） |
| P6-post | E1 | 中层续接 lead（非主线程） | 最终检查/写面审计 | checklist §七 | 交付前清单 | `checklist.md §二` | E1 组级包（实现后收口）/ f46 lead（子代理） | 回到 P5/P6a | 未记录（本中层执行，主线程台账待回填） | 已完成（baseline 176 对比：changed 4 + added 5，missing 0，无白名单外命中） |

## 五、任务依赖

- **外部**：prokaryon 当前默认后端；f45 prompt assembly 语义稳定；Windows 本机可用；mac/linux 无真实机器（用 mock/override，V5 裁）。
- **内部严格链**：A0 → **P6b（GN-004 最终版）→ P6c（人类 [V] 记录）→ P6d（Homura 固定）** → B1{P1,P2} → B2{P3,P4} → P5a/P5b → P5c/P5d/P5e → P6a → P6-post。
- **门**：GN-004 无 HARD（P6b）→ 人类 [V]（P6c）→ Homura 固定（P6d）；**三者在 B1/B2 之前完成，固定完成前不得进入实现**。
- **三段交接**：`spec.md §十` + `note.md` 承载。

## 六、双通道测试计划（缺通道 B = 计划不完整，不得执行）

| 工作包 / 波次 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 端到端行为链 → 逐环机判） | 证据落点 |
|---|---|---|---|
| P1 检测器 | 平台/语言矩阵单测；ctypes mock；模板逐字；红先证两跑 | N/A（纯函数；集成由 P5c 覆盖） | `test_reports/f46/channel_a/unit_system_env_hint.json` |
| P2 配置 | env 矩阵单测；优先级/非法回退；既有字段回归 | N/A（纯配置；集成由 P5c 覆盖） | `test_reports/f46/channel_a/unit_config.json` |
| P3 装配 | prompt 顺序/末尾/一次/on-off/unknown/scope/缓存失效；f45 回归 | 真实 prokaryon + capture provider：发送 prompt，捕获 system message 含提示；off 不含 | `test_reports/f46/channel_a/prompt_assembly.json`、`channel_b/capture_*.json` |
| P4 启动 | 日志单测（一行/字段）；不逐请求 | 启动隔离实例，读 `kernel.log` 的 startup 行；确认 `os/chinese` | `test_reports/f46/startup_log.txt` |
| P5 测试/回归 | 全量 session 回归（off 基线）+ 新测试（on） | capture 真实路径 + live Windows；独立复核 | `test_reports/f46/regression.txt`、`INDEPENDENT_VERIFY.md` |
| P6-post 收口 | 文档自检/写面审计 | N/A（文档） | `.eureka/specs/f46-system-env-hint/**` |

**红线**：
- **器械自检**：报红/绿前提交“观测动作确实发生”的证据（capture 文件含 system message、日志含 startup 行、测试真跑）；不成立 → `当前不可判定`。
- **红先证（两跑制）**：新增/修改判据先证能红（RED = 反事实断言期望失败）；再证能绿（GREEN = 正向断言通过）；两跑都成立方判“非恒真”。
- **行为系统必须走提示词注入范式**：通道 B 用真实 `/api/session/:id/prompt` 注入，不得以 UI 点选代替。
- **资源/时间墙**：单案 ≤120s、整轮 ≤300s、并发 ≤4、`avail ≥6144MB`、RSS ≤1GB；真实实例用隔离 offset，结束按自身 PID 树清理；不重启共享核/桥。

## 七、追加批（append-only）

| 批次 | 内容 | 前置门 | 产物 / 证据 |
|---|---|---|---|
| 追加批 1（可选） | legacy opencode 后端等价注入 | prokaryon 路径闭合 + 人类确认 | 后端报告 + capture |
| 追加批 2（可选） | macOS/Linux 真实机器 live | 目标机可用 + 人类 [V] | live 日志 + capture |
| 追加批 3（可选） | `/healthz` 只读字段 | V4 裁 + 接口评审 | health 断言 |

## 八、交接（三段，强制）

- **(1) 工程过程**：A0 接口冻结 → G0（GN-004 第三轮 CAUTION 无 HARD / 人类 [V] / Homura 固定 v1）→ B1{P1,P2} → B2{P3,P4} → P5a/P5b（通道 A + 集成）→ P5c（in-process capture）→ P5c-httpfull（真实 HTTP 全栈尝试 PASS）→ P5d（Windows live）→ P5e（独立叶 5 脚本复核 PASS）→ P6a/P6-post（四锚回填 + 写面审计）。
- **(2) 交接状态**：**已闭合（最终）**；P1–P6 = `已完成`；四锚 = `已闭合（最终）`；V1–V5 = `已裁（2026-12-03）`；GN-004 = `最终 CAUTION（无 HARD）`；Homura = `已固定 v5/gen5`；独立复核 = `5/5 PASS`；HTTP 全栈 = `PASS`；人类 2026-12-03 授权收口。
- **(3) 最终结果**：执行面已回填（本文件 + `checklist.md` + `note.md` + `spec.md §九/§十`）；可接受残余 = macOS/Linux 真机未验（V5 接受残余 + 后续真机批）、真实 DeepSeek 行为未作证据、上一轮实现叶 `task_id` 未记录（禁止编造，主线程台账标缺失）；最终闭合由人类授权 + Homura v5 固定。
