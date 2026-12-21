# f31 · D3 MDLT 新开实例 provider 注入/继承缺口 —— 排查与修复方案（plan_mdlt_provider_fix.md）

> **锚位**：f31「B2 执行批」D3 方案件（依据 = `reconcile_C01.md §九` 人类 D3 指令 + `tasks.md` 修订 v13 第 4 行）。性质 = **只读排查 + 根因 + 修复方案 + 验证判据**；本批**不执行修复**、**不启停任何 dev 实例**（资源与多开纪律）。
> **人类原话（2026-10-18，经主线程转达）**：「MDLT 过程中新开实例经常没有正确把真实 api 灌进去或者继承主进程的 api 配置……provider 不正确……是不是 MDLT 一直没有注意注入或者继承？也是应该把这部分缺口补上」。
> **写面**：本档（`.trae/specs/f31-architecture-audit/ledger/plan_mdlt_provider_fix.md`）+ `test_reports/f31/provider/**`。**密钥纪律**：本档只出现键名与在场性描述，**不转写任何密钥值**。
> **撰写时间**：2026-10-19；执行者：f31 L1 下属 D3 叶（只读探针 + 静态证据 + 既有日志/档案）。

> **结论先行**：缺口为**双层结构**——① **MDLT 直起路径无 provider 注入/继承步骤**：offset 实例经 `start_dev.py` 直起（产品 UI 多开入口的配置 seed 通道未被走），新实例 userData 分置后 provider store 为空 ⇒ eureka agent 默认模型为空 ⇒ 逐回合 provider 同步直接跳过，回合退回**核全局默认模型**；该默认模型来自**主实例上一世代**写入的机级全局配置（=`~/.config/opencode/opencode.json`），本质是共享残留而非继承机制。② **即便临时补齐 provider，同步写入面也对共享核不生效**：共享 offset 实例把配置写进 `EUREKA_KERNEL_CONFIG_PATH` 指向的 per-instance 文件（核**不读**该路径，`opencode/**` 源码零命中），且共享实例**跳过核重启**（写全局也不热加载）；空绑定/解析失败处**静默降级**（仅 warn 日志，无用户可见提示）。产品侧正规 seed 继承通道（F21 R4-B）**已存在且覆盖 providers**，但只挂在产品 UI 多开入口，MDLT 直起路径绕开了它。

## §〇 三段交接

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读受保护上下文（`tasks.md` D3 行、`reconcile_C01.md §九`、`cleanup_list.md` C02-D3 行）；② 静态排查六面：实例启动链（`start_dev.py` / `run_pnpm.py` / `bridge_guardian.py` / `OFFSET_REGISTRY.md` / `runtime_ports*.json`）、env 注入面、cherry 配置面（userData 分置与 provider 存储）、核配置面（XDG 全局 config / per-instance 文件 / U0 桥）、MDLT 探针面（既有探针与手册配方）、交叉事实（本进程 env 键名对照）；③ 只读取证：四实例日志指纹扫描（dev-11 / dev-120 / dev-20 / dev-31）、sqlite 直查（agents.db / cherrystudio.sqlite，仅计数与在场性）、两份 opencode.json 结构对照（键名/条数，不含密钥值）；④ 历史旁证检索（f17 器械补丁、f24 手工助手脚本、手册 seed 条）；⑤ 撰写本档；⑥ 通道 A 断言 `test_reports/f31/provider/assert_d3.py`（RED/GREEN 两跑）。 |
| (2) 交接状态 | **D3 排查/方案 = 已完成**（本档落盘 + 断言两跑过）；**修复 = 未执行**（涉产品写面/root 脚本，按本档 §四 分档待执行批放行）；**执行批 = 未启动**。 |
| (3) 最终结果 | 根因链与本档 §三 五条假设判定齐备；修复分档（最小/完整）与逐档改动点/影响面/风险/回退在 §四；可机判验证条目与 RED 反事实设计在 §五；证据索引与器械自检在 §七。 |

## §一 问题现象与证据

### 1.1 人类描述映射

| 人类语句 | 仓库内可查痕迹 |
|---|---|
| 「新开实例……没有正确把真实 api 灌进去」 | 新实例 userData 分置（`EUREKA_DEV_USER_DATA=test_reports/instances/<tag>/userData`）后 provider store 为空；eureka agent 创建时 `model:""`（dev-11：`test_reports/instances/dev-11/userData/logs/app.2026-10-17.log:88`） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-11/userData/logs/app.2026-10-17.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| 「或者继承主进程的 api 配置」 | 无继承机制走 MDLT 直起路径；实际「能跑」时靠机级全局 kernel config 的**上一世代残留**（`~/.config/opencode/opencode.json`：`model=Cherry-deepseek/deepseek-flash`，mtime 2026-10-16 21:19:37 早于 dev-11 会话时刻） |
| 「provider 不正确」 | 同步失败盘面：`No syncable providers for opencode kernel` / `Eureka model provider not found among enabled Cherry providers` / `Eureka session has no bound model; kernel will fall back to its default`（四实例日志指纹，§1.2） |
| 「MDLT 一直没有注意注入或者继承？」 | 手册注入配方（`.trae/documents/工艺锚点族/10_机器活测与对账手册.md:148-159`）无 provider 前置步骤；仅 onboarding 屏障有专项条目（同档 `:206`）；f17/f24 各自以「器械补丁/手工脚本」临场补齐（§1.3） |

### 1.2 直接证据（既有日志指纹，四实例横向）

| 实例 | 指纹 | 位置（示例行号） |
|---|---|---|
| dev-120（offset 120） | `Failed to get providers from Redux store`（首启 store 未就绪）；`No syncable providers for opencode kernel`（total:1）；`Synced providers to opencode config` path=**per-instance** `test_reports/instances/dev-120/opencode.json`；`Eureka model provider not found among enabled Cherry providers` providerId=deepseek | `test_reports/instances/dev-120/userData/logs/app.2026-10-08.log:87,800,802,809`（复现于 `:1502,:1506`） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-120/userData/logs/app.2026-10-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| dev-11（offset 11，f24 用） | `No syncable providers for opencode kernel`（total:2）×26+；`Eureka session has no bound model…`（model:""，sessionId=`session_1792242232918_8o7n2dyax`）×25+ | `test_reports/instances/dev-11/userData/logs/app.2026-10-18.log:872,874`（同文件与 `.1`/`app-error` 重复计 120 命中） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-11/userData/logs/app.2026-10-18.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| dev-20（offset 20，f30 用） | `not found among enabled Cherry providers`+`No syncable providers` 共 16 命中 | `test_reports/instances/dev-20/userData/logs/app.2026-10-03.log` / `app.2026-10-04.log`（同 app-error） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-20/userData/logs/app.2026-10-03.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| dev-31（offset 31，f30 用） | `No syncable providers for opencode kernel` ×4 | `test_reports/instances/dev-31/userData/logs/app.2026-10-18.log` |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-31/userData/logs/app.2026-10-18.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| **主实例对照**（dev-default） | `kernel provider already synced` ×9（成功路径） | `%APPDATA%\CherryStudioDev\logs\app.2026-10-13.log` |

补充事实（同一盘面）：dev-11 首启创建的 eureka agent 行 `model=''`（`app.2026-10-17.log:88`「Created built-in eureka agent」model 字段回显空）；dev-11 的 per-instance `opencode.json` **无 `provider` 段、无 `model`**（键集仅 `agent`；mtime 2026-10-17 23:43:50）；同期核全局 config 才有 `provider.Cherry-deepseek` 与默认 model。
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-11/userData/logs/app.2026-10-17.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。

**如实说明（直接日志有限的边界）**：四实例日志中**没有**字面「provider 不正确/ProviderError」硬错误串——实际形态是**静默降级 + 回退到与用户选择脱钩的核默认模型**（回合多数仍完成：dev-11 `Eureka stream finished` ×29、dev-120 ×1）。故本档以「警告指纹 + 配置面结构 + 数据面空绑定」作直接证据链，「provider 不正确」的用户体感对应**回退模型与当前实例/provider 选择不一致 + 缺省不可控**（相邻线索见 §1.3）。

### 1.3 相邻线索（历史与产品面旁证）

- **f17 器械补丁（临场补齐的先例）**：`test_reports/f17_r3/f17_r3_run_arm.py:627-653`「provider 启用门」——因红证 `Eureka model provider not found among enabled Cherry providers` 导致会话 error，补丁在启动期经渲染层 store dispatch `llm/updateProvider` 置 `enabled=true` 并补 apiKey；种子 userData 另经整体复制（`test_reports/f17_r3/f17_r3_seq.py:12-13,85-105`）。
- **f24 手工助手（同样临场）**：`test_reports/f24/channelB/_copy_prov_db.py:1-14`（把主实例 `cherrystudio.sqlite` 复制进 dev-11 userData）、`_set_model.py:1-7`（直改 agents.db 的 eureka model）。二者均为**散落脚本**，未入 runbook；`f24/channelB/runbook.md:182,243-250` 的实例适配层（P-N2）只处理端口/落点/CHERRY_DB 读取 patch，**不含 provider 播种**。
- **产品侧 seed 继承通道已存在**：主进程 `EurekaInstanceLauncher.ts:727-770`（spawn 前写 `<实例 userData>/eureka_config_seed.json`）+ `:892-939`（首启一次性读后即删）；渲染层 `ConfigSeedService.ts:29-56`（白名单含 `providers`）/`:81-90`（导入合并）；`init.ts:49-71`（首启导入）；入口 = `SpawnInstanceButton.tsx` / `SelfIterationTrigger.tsx`。手册 `10_…手册.md:1227-1234`（F21-B-42）实证 self-iteration seed `providers=61 / withKey=1`。**该通道仅走产品 UI 多开入口——MDLT 经 `start_dev.py` 直起，绕开之。**
- **实例领用登记**（直起事实）：`test_reports/instances/OFFSET_REGISTRY.md:43-48`（dev-11 / dev-20 / dev-31 各起栈记录）；`test_reports/f30/b1_identity/run_dev20.py:40-49`（`EUREKA_SPECTRUM_OFFSET=20` + 直调 `start_dev.py --no-kill`，无 seed 步骤）。

## §二 链路图（实例启动 → env 注入 → cherry 配置读取 → provider 解析 → 核侧使用）

| # | 环节 | 谁提供 | 是否继承 | 缺省值 | 锚点（file:line） |
|---|---|---|---|---|---|
| 1 | MDLT 拉起点 | 探针/脚本直调 `python start_dev.py --no-kill`（`EUREKA_SPECTRUM_OFFSET=N`） | 不携带任何 provider 面 | — | `OFFSET_REGISTRY.md:43-48`；`f30/b1_identity/run_dev20.py:40-49` |
| 2 | 实例 env 构造 | `start_dev.build_instance_env`：端口谱 + tag + 数据落点 + sidecar/runtime 文件 | 子进程继承 `os.environ` 并叠加注入（`env=dict(os.environ)` / Popen `env=env`） | **无任何 provider/apiKey 键** | `start_dev.py:410-550`（端口 `:445-477`；落点 `:479-513`；XDG 仅 SI `:530-540`；dev spawn `:699-703`） |
| 3 | userData 分置 | `EUREKA_DEV_USER_DATA=<root>/test_reports/instances/<tag>/userData` | **不继承**主实例 userData | 基线 `<userData>Dev` | `start_dev.py:503`；`cherry config.ts:7-17`；`port_spectrum.json:57` |
| 4 | provider 配置真相源 | 实例内渲染层 Redux store（持久落 `Data/cherrystudio.sqlite` 的 `user_provider` 表） | 新实例为空（出厂默认仅少量系统项） | 系统预置（无密钥） | `cherry src/main/apiServer/utils/index.ts:14-59`；sqlite 探针（主实例 63 条 / 启用 3；dev-11 首启无 provider 行） |
| 5 | eureka agent 默认模型 | `AgentService.resolveEurekaDefaultModel`（`modelsService` 首个可用模型） | 依赖 4；provider 空 ⇒ 绑定空 | `''` | `AgentService.ts:444-456`；`initEurekaAgent:402-437`；dev-11 日志 `app.2026-10-17.log:88` |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-11/userData/logs/app.2026-10-17.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| 6 | session.model | `SessionService.createSession` 默认继承 agent.model | 视 agent 行为 | `''`（NOT NULL） | `SessionService.ts:239-271` |
| 7 | 逐回合 provider 同步 | `EurekaAgentService.syncKernelProvider`：session.model → Cherry provider → **核全局 config** 合并写 | 要求 model 非空且 provider 启用；解析失败/缺失 ⇒ return null（静默） | null ⇒ 核走默认 | `EurekaAgentService.ts:1263-1347`（空检查 `:1266-1273`、拆分 `:1275`、查找 `:1281-1286`、全局路径 `:1295-1296`、写盘 `:1334-1337`）；调用点 `:1127-1128` |
| 8 | 核配置读取面 | 核读 `$XDG_CONFIG_HOME/opencode/opencode.json`（共享模式 = 全局 `~/.config/opencode/opencode.json`） | 共享核**不读** per-instance `EUREKA_KERNEL_CONFIG_PATH` | 全局 config 既有内容（可过期） | `opencode/packages/core/src/global.ts:11-14,64`；`config.ts:142,173`；`EUREKA_KERNEL_CONFIG_PATH` 在 `opencode/**` **零命中**（grep 空集） |
| 9 | 实例侧配置写入面 | `OpenCodeKernelManager.syncAllProviders` / `applyMadokaProductionConfig` → `KERNEL_CONFIG_PATH`（offset 实例 = per-instance 文件） | 共享模式写向死文件（核不读）；全局 config 仅 `syncKernelProvider` 在绑定成功时写 | before==after 时零写 | `OpenCodeKernelManager.ts:100,269-499`；dev-120 日志 `:802`（写 per-instance 路径实证）；dev-11 per-instance 文件键集=`['agent']` |
| 10 | 核默认模型 | `config.model`（"provider/model"）；`syncAllProviders` 缺失时从 canonical 全局解析后注入——**仅当该 config 的 provider 段可解析** | 共享 offset 实例的 per-instance config 无 provider ⇒ 注入失败（不写） | 无默认 ⇒ unbound 会话无可用模型 | `OpenCodeKernelManager.ts:470-493`；dev-11 per-instance 文件 `model=None` |
| 11 | 核进程生命周期 | shared 非基线实例**跳过核重启**（config 变更不生效，仅 WARN） | 共享核归属主实例/人类 | 新写 provider/model 不热加载 | `OpenCodeKernelManager.ts:557-565`；`ensureRunning` 共享守卫 `:503-543` |
| 12 | U0 桥 | 只透传 `session/prompt`（`model` 原样透传；不注入 provider/apiKey） | — | 无默认模型时读核 `/config` 降级不传 | `u0_http_bridge.py:1618-1626`；`u0_kernel_adapter.py:483-496` |
| 13 | MDLT 注入侧 | 手册配方 = 原生 setter + input + Enter（`10_…手册.md:148-159`）；provider 前置**无条目** | 仅 onboarding 有专项（`:206`） | — | 同左 |
| 14 | 产品 seed 通道（本项目已有，MDLT 未用） | `SpawnInstanceButton` → `buildSeedPayload`（llm 白名单含 providers）→ 主进程写 seed 文件 → 首启导入即删 | 仅产品 UI 入口 | 无 seed = 全新引导 | `EurekaInstanceLauncher.ts:453-477,727-770,892-939`；`ConfigSeedService.ts:29-56,81-90`；`init.ts:49-71` |
| 15 | 交叉事实（对照） | 当前 agent 宿主进程 env：`EUREKA_*` **0 键**；`OPENCODE_PID/OPENCODE_CALLER` 非空（仅键名） | — | — | 本批只读 env 枚举（不回显值；§七 器械自检） |

## §三 根因分析（假设逐条验证）

> 判定口径三值：成立 / 不成立 / 证据不足。「最可能根因排序」= H2 > H3 > H4 > H1 > H5。

### H1 · env 注入链缺 provider/API 面（「未传递 / 未导出」假设）

- **证据**：`start_dev.build_instance_env` 全函数（`:410-550`）不含任何 provider/apiKey 键；核 spawn env 只做代理剥离 + `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS` 注入（`OpenCodeKernelManager.ts:644-655`）；桥 spawn env 同（`start_dev.py:601-603,676-679`）；agent 宿主进程 env 对照（`EUREKA_*` 0 键）说明 provider 面从不经 env 承载。
- **反证**：普通 env 继承本身无恙——`env=dict(os.environ)`（`:425`）叠加注入，Popen 显式 `env=env`（`:700`、`:703`）；dev 子链（npm→node→electron-vite）实测按 env 解析端口/落点（dev-11 启动日志端口谱逐字命中，`start_dev_dev-11.log:2`）。故「子进程没继承父环境」不成立。
- **判定**：**成立**（准确表述 = 机制面**不承载** provider/API 通道；≠ 继承机制坏掉）。

### H2 · userData 分置致 provider 配置缺失（新实例空 store → 空绑定 → 同步跳过）

- **证据**：`start_dev.py:503` 分置 `EUREKA_DEV_USER_DATA`；`config.ts:7-17` 据此重定向 userData；dev-11 首启 eureka agent `model=''`（`app.2026-10-17.log:88`）；dev-120 `No syncable providers` + 默认模型查找失败（`app.2026-10-08.log:800,809`）；dev-11 全程 `has no bound model`（`app.2026-10-18.log:874`）；主实例对照 = 有 provider（sqlite 启用 3）+ agent model 非空 + `kernel provider already synced`。
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-11/userData/logs/app.2026-10-17.log`、`test_reports/instances/dev-120/userData/logs/app.2026-10-08.log`、`test_reports/instances/dev-11/userData/logs/app.2026-10-18.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
- **反证**：f24 在 dev-11 手工复制 `cherrystudio.sqlite` 并改 agents.db（`_copy_prov_db.py`/`_set_model.py`）后同实例可持久跑（f24 B2~B5 大量回合 done）——证明「配置补齐即可用」，不构成 gap 排除；dev-20 agents.db 含主实例 agent 行（同 id）说明历史上曾有整体 Data 复制，属**人工继承**，同样不排除系统性缺口。
- **判定**：**成立**（主根因）。

### H3 · MDLT 探针/配方未按实例口径注入 provider，且未把「provider 就绪」设为注入前置

- **证据**：手册注入配方（`10_…手册.md:148-159`）只覆盖发送链；onboarding 有专项（`:206`）、provider 无专项；f17 以「器械补丁」临场补齐（`f17_r3_run_arm.py:627-653`）；f24 手工脚本（`_copy_prov_db.py`/`_set_model.py`）不在 runbook；f24 P-N2 适配层只 patch 读取面（`runbook.md:182`、`:243-250`）；f30 `run_dev20.py` 无任何 provider 前置；f31 本轮亦无。
- **反证**：未发现任何「探针已显式注入 provider 的通用实现」可反驳；产品 seed 通道存在但不属 MDLT 路径（§二 #14）。
- **判定**：**成立**（与 H2 同为主因：H2 = 实例侧无配置，H3 = 探针侧不补且无纪律）。

### H4 · provider 解析/覆盖/生效规则脆弱（放大器）

- **证据**：
  - **H4a 空绑定静默回退**：`syncKernelProvider` 空 model ⇒ warn + `return null`（`EurekaAgentService.ts:1266-1273`），会话继续且**不向用户可视报错**；实测四实例均有该指纹。
  - **H4b 解析不稳健**：`:1275` `model.split(':')` 无 limit——含多段冒号的串（现版 `user_model.id` 形如 `provider::model_path`，参见主实例 sqlite `user_model` 行）会拆出空 `modelId` ⇒ 同样静默 null；f24 `_set_model.py:4` 写入的正是双冒号形态值，即属该形态（该实例后续走核默认兜底）。
  - **H4c 写入面对共享核失效**：共享 offset 实例 `KERNEL_CONFIG_PATH`（env 由 `start_dev.py:498-503` 注入）核**不读**（零命中）；`syncAllProviders` 写向该文件（dev-120 日志 `:802` 实证路径），dev-11 per-instance 文件键集仅 `agent`（无 provider/model）；且 `restart()` 对共享实例**跳过**（`:557-565`）——即便 `syncKernelProvider` 写了全局，也不热加载，依赖「核启动时既有内容」。
- **反证**：`syncKernelProvider` 的全局写入路径对**基线**实例有效（主实例 `already synced` 成功）；共享核若恰在全局 config 已带目标 provider（历史残留），表现正常——缺陷被掩盖，不能据此判 H4 不成立。
- **判定**：**成立**（三个子项均成立；级别 = 放大器：把「缺配置」放大为「不可控回退/难诊断」）。

### H5 · 桥/核配置面缺省与 fail-visible 不足

- **证据**：U0 桥不注入 provider（`u0_http_bridge.py:1618-1626`）；`u0_kernel_adapter.get_default_model` 从核 `/config` 读、失败降级不传（`:483-496`）；`syncAllProviders` 无候选默认模型时仅 `logger.warn`（`OpenCodeKernelManager.ts:490-492`）；手册与产品未见「unbound + 核默认缺失」面向用户的显式阻断提示。
- **反证**：桥不注入 provider 属架构分工（provider 归 cherry 主进程同步，`EurekaAgentService` 注释与实现同证），单独看**不构成**独立缺失；核默认模型在全局 config 有 provider 时可解析（当前机器即如此），缺省面「通常可用」。
- **判定**：**成立**（次要/subsumed：修复含 fail-visible 强化，不单独定为主根因）。

### 最可能根因排序（结论）

1. **H2 实例侧 provider 配置缺失**（userData 分置 + 无继承 → 空绑定）。
2. **H3 MDLT 探针不注入且无前置纪律**（配方与 runbook 双缺位）。
3. **H4 同步/解析/生效规则的静默降级与共享核失效**（放大器）。
4. **H1 机制面不承载 provider env 通道**（结构性背景，非故障点）。
5. **H5 缺省面 fail-visible 不足**（体验与可诊断性问题）。

## §四 修复方案（分档）

> 分档原则：**A 档 = 最小修复**（MDLT 侧，零产品码）；**B 档 = 完整修复**（产品/root 脚本面，涉闸门与授权）。两档均须在执行批放行后实施；本批**不执行**。

### 档位 A · 最小修复（MDLT 侧；零产品写面）

| 项 | 改动点（文件 + 行为） | 影响面 | 风险 | 回退 |
|---|---|---|---|---|
| A1 实例种子助手（新档） | 新增 `test_reports/f31/provider/seed_instance.py`（或并入 `test_reports/lib/`）：① 从运行中父实例（CDP 5173/9333 页内 `state.llm` 白名单）或 `%APPDATA%\CherryStudioDev\Data\cherrystudio.sqlite` 提取 providers；② 组装 `eureka_config_seed.json`（`schemaVersion=1`、`llm.providers`，与 `ConfigSeedService`/`EurekaInstanceLauncher` 校验同构；③ 写入 `<新实例 userData>/eureka_config_seed.json`，**先于 spawn**（主进程首启读后即删，一次性单向） | 仅 test_reports 证据域；复用产品既有导入路径，零产品改动 | seed 含密钥 ⇒ 仅同机文件、首启即删（与既有 seed 通道同边界）；错写路径 = 导入失败降级全新引导（fail-safe） | 停用助手/不执行前置步骤即可；对实例无残留（seed 消费后即删） |
| A2 探针标准前置序列（口径） | 定义「五步」：`seed → launch → onboard（`lib/onboarding.py`）→ provider/model 断言（§五 条目 1-3）→ 注入`；写入 §五 并以现成资产落地 | 全部新 MDLT 案；不改既有探针 | 旧案未补断言时产出仍是「可跑但 provider 不可控」——需按新纪律复跑敏感案 | 逐案回退到旧流程（登记） |
| A3 手册固化（craft 通道） | `10_…手册.md` 追加：① §二「注入前置：provider 就绪」条目；② §B-增补 条目「新实例 provider 播种（seed 直写 + 首启导入验证）」。走 craft 流程（候选 → GN-004 → H4 → s0401） | 方法论文档 | 无 | 撤销追加条目 |

**闸门标注**：A 档无产品写面；若新增/合并脚本与 f24/f30 探针资产**发生共用面**⇒ 登记 **G-f31-3**（跨支线协调）；手册追加 = **craft 通道**（`rules-8 §5.6` + spec §11.3），不属 G-f31-1 破坏性清理门。

### 档位 B · 完整修复（产品/root 脚本面；待授权与变更档）

| 项 | 改动点（文件 + 行为） | 影响面 | 风险 | 回退 |
|---|---|---|---|---|
| B1 继承入口（start_dev.py） | `start_dev.py` 增参 `--inherit-profile[=<父 userData 来源>]`（缺省父 = `%APPDATA%\CherryStudioDev`）：spawn 前从父 `Data/cherrystudio.sqlite` 提取 `user_provider/user_model` 或复制整库到实例 `userData/Data/`，并写 onboarding 置标；或直接写 `eureka_config_seed.json`（复用 A1 构造，父源 = 磁盘 sqlite 直读） | 全部直起实例（MDLT/自动化）；行为面 = 新实例首启携带 provider | 跨实例泄露面扩大（同机单用户场景可控）；父库读取时点竞态（关闭时 WAL）需重试 | 删参数/不启用即回到现状（`--no-kill` 语义不变） |
| B2 EurekaAgentService 同步强化 | ① 空绑定/解析失败从「静默 warn」升级为**可行动**：向渲染层回传显式 `provider_unresolved` 状态（或写入会话可见提示）；② `model.split(':')` 改稳健解析（首个 `:` 前为 providerId；或同时接受 `::` 形态）；③ 写盘后**校验生效**：核 `/config` 或会话创建错误路径上抛（防「写了但核没加载」） | cherry 主进程（`EurekaAgentService.ts`） | 误报风险（核 `/config` 读取超时）需 fail-open 分级 | 改前快照 + 逐项回退（函数级） |
| B3 共享实例配置落点对齐 | 二选一（策略裁定）：① 共享 offset 实例跳过 per-instance 写，统一写核实际读取的全局路径；或 ② 保持 per-instance 写，但共享实例检测到「写入面非核读取面」时**显式 WARN + 拒绝声称已同步**；另修 `restart()` 共享分支的「变更不生效」提示为可见 | `OpenCodeKernelManager.ts`（共享语义面） | 触及共享核行为 ⇒ 需跨支线协调；错误改动可能引发核重启/会话抖动 | 保留原分支（恢复 `restart` 跳过 + 现日志） |

**闸门标注**：B1 = root 脚本（§4.1 自建资产）⇒ **人类授权 + rules-6 变更档**；B2/B3 = cherry 产品写面 ⇒ **人类显式授权 + 变更档**，按触及面过 **G-f31-4**（受保护资产门）/ **G-f31-2**（策略裁定门）；B3 涉共享核运行期行为 ⇒ 另加 **G-f31-3** 协同（`cross-branch-coordination`，重启/生效验证须避让他支线窗口）。

## §五 验证判据（可机判）

> 总原则：新开 offset 实例在**注入 prompt 之前**完成「provider 就绪」机判；每条均为等值/计数/结构判据；探针单跑 ≤5min（§4.16），内建 deadline。

- **机判条目 1（种子消费发生性）**：`Test-Path <inst>/userData/eureka_config_seed.json` 首启后为 `False`（读后即删）；或日志含 `配置 seed 已导入`。若走 B1 库复制路线：`Data/cherrystudio.sqlite` 存在且 `user_provider` 计数 ≥1。
  - 命令：`Test-Path D:\eureka_agent\test_reports\instances\dev-<N>\userData\eureka_config_seed.json`；`Select-String <inst>/userData/logs/app.*.log -Pattern "配置 seed 已导入"`。
- **机判条目 2（实例 store provider 就绪，不回显密钥）**：CDP 5173+N 页内 `Runtime.evaluate`：`state.llm.providers.filter(p=>p.enabled && (p.apiKey||'').length>0).length` ≥1。
  - 探针口径：复用 `test_reports/lib` CDP 连接法；只输出计数，禁止输出 apiKey 内容。
- **机判条目 3（绑定与解析）**：实例 `agents.db`：`select model from agents where type='eureka'` 非空；且按 B2 解析规则可拆出非空 providerId/modelId。
  - 命令：`python -c "import sqlite3;print(sqlite3.connect(r'<inst>/userData/Data/agents.db').execute(\"select model from agents where type='eureka'\").fetchall())"`。
- **机判条目 4（同步日志指纹）**：启动+首回合后：`No syncable providers for opencode kernel` 计数 = 0；`Eureka session has no bound model` 计数 = 0；`kernel provider synced|already synced` ≥1（或核 `/config` 内含目标 provider key + model 条目）。
  - 命令：`Select-String <inst>/userData/logs/app*.log -Pattern "No syncable providers"`（期望空）；`Select-String <inst>/userData/logs/app*.log -Pattern "kernel provider (already )?synced"`（期望 ≥1）。
- **机判条目 5（核侧可用性端到端）**：核口（共享 4096，或实例核口）`GET /config` 的 `provider[<key>].models` 含目标 modelId；经 MDLT 注入一条 prompt 后：核 user part 含 marker ∧ 回合 done ∧ assistant 文本非空。
  - 命令：`python -c "import json,urllib.request;d=json.load(urllib.request.urlopen('http://127.0.0.1:4096/config'));print(sorted((d.get('provider') or {}).keys()), d.get('model'))"` + 既有注入资产（`bb_fire_session` 模式）。
- **RED 反事实设计（判据能红）**：**故意缺 seed**（或跳过 A2 前置）直起新 offset 实例 ⇒ 预期复现两条指纹：`No syncable providers for opencode kernel` + `Eureka session has no bound model…`（与 dev-11/dev-120 历史盘面同型）；GREEN = 播种后同位置计数 0 + 条目 1~5 全过。两跑均留存输出（红先证 C-2-2 模板；本档断言脚本自身 RED/GREEN 见 §七）。
- **边界**：条目 4 的「写盘生效」验证在共享核上需核重启窗口（B3 落地前，条目 4 以「全局 config 写入 + 核启动时已加载」为口径——即验证目标 provider 出现在核 `/config`，而非仅日志）。

## §六 边界与执行建议

- **本批边界（已完成）**：只读排查 + 根因 + 方案 + 判据；未改任何产品码/配置；**未启停任何实例**；未触共享核 4096 / 共享桥 8770；写面仅本档 + `test_reports/f31/provider/**`。
- **执行批前置条件**：① f31 执行批放行（本档 §四 待批）；② 涉产品/root 脚本项 → 人类授权 + rules-6 变更档（文件名 `YYYYMMDD_模块N_变更简述.md`）；③ 改前快照（现有 f31 惯例：manifest + hash）；④ offset 领用登记（`OFFSET_REGISTRY.md`，避开保留段）；⑤ 资源门（§4.16：avail ≥6144MB、单次测试 ≤5min）；⑥ 实例窗口（新起实例与本实例若需核相关验证，避免共享核重启撞他支线 ⇒ `cross-branch-coordination`）。
- **建议顺序**：先 **A 档**（零产品面，可独立验证与复跑，直接补上 MDLT 短板）→ 复验通过后再评估 **B 档**（B1 继承入口为根治；B2/B3 为强化，需策略裁定）。B 档不建议与他支线高负载窗口并行（共享核行为面）。
- **不建议**：把「复制整库/整体 userData」固化为 MDLT 默认（含过量偏好数据、读取竞态多）；优先走 seed 白名单（与产品同构）。

## §七 证据索引 + 器械自检

### 7.1 证据索引

| # | 证据 | 位置 |
|---|---|---|
| E1 | 实例 env 构造（端口/落点，无 provider 键） | `start_dev.py:410-550`（`:425`、`:445-477`、`:479-513`、`:503`、`:699-703`） |
| E2 | userData 分置 | `cherry-studio-v1.9/src/main/config.ts:7-17`；`port_spectrum.json:57` |
| E3 | 逐回合 provider 同步（空绑定静默 null） | `EurekaAgentService.ts:1127-1128,1263-1347`；`createKernelSession:1356-1413` |
| E4 | 共享实例配置死文件 + 跳重启 | `OpenCodeKernelManager.ts:100,269-499,470-493,557-565`；`EUREKA_KERNEL_CONFIG_PATH` 于 `opencode/**` 零命中 |
| E5 | 核配置读取面 | `opencode/packages/core/src/global.ts:11-14,64`；`config.ts:142,173` |
| E6 | 产品 seed 继承通道（未用于 MDLT） | `EurekaInstanceLauncher.ts:453-477,727-770,892-939`；`ConfigSeedService.ts:29-56,81-90`；`renderer init.ts:49-71` |
| E7 | 四实例日志指纹 + 主实例对照 | `instances/dev-120/.../app.2026-10-08.log:87,800,802,809`；`instances/dev-11/.../app.2026-10-17.log:88`、`app.2026-10-18.log:872,874`；`instances/dev-20|dev-31/.../app*.log`；`%APPDATA%\CherryStudioDev\logs\app.2026-10-13.log`（对照） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-120/userData/logs/app.2026-10-08.log`、`test_reports/instances/dev-11/userData/logs/app.2026-10-17.log`、`test_reports/instances/dev-11/userData/logs/app.2026-10-18.log`、`test_reports/instances/dev-20/userData/logs/app.2026-10-03.log`、`test_reports/instances/dev-31/userData/logs/app.2026-10-18.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| E8 | 手工补齐先例（f17/f24） | `f17_r3_run_arm.py:627-653`；`f17_r3_seq.py:12-13,85-105`；`f24/channelB/_copy_prov_db.py:1-14`；`_set_model.py:1-7`；`f24/channelB/runbook.md:182,243-250` |
| E9 | 手册配方/seed 条 | `10_机器活测与对账手册.md:148-159,206,1227-1234,1397` |
| E10 | 实例领用与直起形态 | `OFFSET_REGISTRY.md:43-48`；`f30/b1_identity/run_dev20.py:40-49` |
| E11 | sqlite 对照（计数/在场性，无密钥值） | 主实例 `cherrystudio.sqlite`（user_provider 63 / 启用 3）；dev-11 `agents.db` eureka 行；`user_model` id 形态 |
| E12 | 核全局 config 结构（键名/条数，无密钥值） | `~/.config/opencode/opencode.json`（model=`Cherry-deepseek/deepseek-flash`；provider 键 1；mtime 对照） |
| E13 | 交叉对照（本进程 env） | 本批只读枚举：`EUREKA_*` 0 键；`OPENCODE_PID/OPENCODE_CALLER` 非空（仅键名） |

### 7.2 器械自检（观测动作发生性）

| 自检项 | 取法 | 结果 |
|---|---|---|
| 日志扫描发生性 | 四实例 `app*.log` 逐文件读取 + 指纹计数（非空命中） | 通过（dev-11 120 命中 / dev-120 8 / dev-20 16 / dev-31 4 / 主实例对照命中） |
| sqlite 观测发生性 | 只读 URI 连接 + `count(*)`/行回读 | 通过（主库 63/启用 3；dev-11 eureka 行回读；file not found 分支如实记录） |
| 配置文件观测发生性 | JSON 解析 + 键集/条数打印（不含值） | 通过（全局 config 顶层键 5；dev-11 per-instance 键集 `['agent']`、`model=None`） |
| env 对照发生性 | 枚举过滤键名 + 非空标记 | 通过（`EUREKA_*`=0 键；`OPENCODE_*`=2 键非空） |
| 断言 RED/GREEN | `test_reports/f31/provider/assert_d3.py`（RED=副本删 §三 期望 `AssertionError`；GREEN=原件全过）；输出 `red.txt`/`green.txt` | 通过（GREEN：SECTIONS=8 / HYP=5 / VERDICTS=5 / TIERS=2 / MACHINE_ITEMS=5 / BANNED=0 / SECRET=0；RED：`RED_EXPECTED_ASSERTION=OK`，红因=（a）缺节断言命中） |
| 禁词扫描（官方工具）+ 正对照 | `f31_tools.py scan --pattern "\u672a\u5f52\u56e0|\u5f85\u5b9a" --regex`（口径与 B-02 同）；ledger 全域 + 含禁词夹具正对照 | 通过（ledger：FILES_SCANNED=19 / MATCHES_TOTAL=0；正对照夹具：MATCHES_TOTAL=1 —— 证明 pattern 实际生效、负结果非恒真） |
| 密钥不外泄 | 断言脚本正则抽查（`sk-/cs-sk-` 长串与 `OPENCODE_API_KEY_*=值` 形态） | 通过（0 命中；本档仅键名与在场性） |

### 7.3 扫描与断言回执（复算命令）

```powershell
# 断言 GREEN（原件全过）
python test_reports\f31\provider\assert_d3.py green
# 断言 RED（副本删 §三 → 期望 AssertionError）
python test_reports\f31\provider\assert_d3.py red
# 禁词扫描（ledger 全域；官方单点工具）
python test_reports\f31\tools\f31_tools.py scan --pattern "\u672a\u5f52\u56e0|\u5f85\u5b9a" --regex --roots .trae/specs/f31-architecture-audit/ledger --exts .md --deadline 120 --out test_reports/f31/provider/banned_scan.txt
# 正对照（含禁词夹具 → 期望 MATCHES_TOTAL>0）
python test_reports\f31\tools\f31_tools.py scan --pattern "\u672a\u5f52\u56e0|\u5f85\u5b9a" --regex --roots test_reports/f31/provider/fixture_banned_control.md --exts .md --deadline 60 --out test_reports/f31/provider/banned_control_scan.txt
```

- 回执文件：`test_reports/f31/provider/{green.txt, red.txt, banned_scan.txt, banned_control_scan.txt, fixture_red_section3_removed.md}`；正对照夹具常驻（后续复跑同口径）。
<!-- 2026-11-23 证据删除登记 · 依据 MANIFEST_P1B.tsv · 执行者 Lelouch/Zero 集群 -->
