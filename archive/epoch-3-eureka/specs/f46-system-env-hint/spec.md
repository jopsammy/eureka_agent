# f46-system-env-hint · 定形面（spec.md）

> **锚位**：四锚点之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）。
> **状态**：**已闭合（最终，2026-12-03）**；人类 [V] V1–V5 已裁、GN-004 第三轮 `CAUTION`（无 HARD）、最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = `CAUTION`（无 HARD）、人类授权收口；Homura v5/gen5 固定（v1–v4 归档）。
> **写边界**：本文件及其同目录四锚只写 `.eureka/specs/f46-system-env-hint/`；不写 `.eureka/.anchors/`、`public/`、`modules/`、`opencode/`、`cherry-studio-v1.9/`。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f46-system-env-hint` |
| 分级 | `L2` |
| 版本 | `v1` |
| 建立日期 | `2026-12-03` |
| 三值状态 | `已闭合（最终）` |
| 规划执行者 | 主线程（Zero/lelouch）+ f46 规划组 |
| 独立审查 | 最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = `CAUTION（无 HARD）` |

## 一、Why（目的与价值）

- **目的**：eurekaagent（prokaryon 核）启动时检测本机 OS 家族（windows / mac / linux）与系统语言是否中文；此后每次模型请求的 system 文本末尾追加一句与检测结果一致的运行环境提示，使模型在命令选择、路径分隔符、shell 语义、编码与区域设置上不依赖猜测。
- **价值判据（可验收，不写形容词）**：
  1. **prokaryon 后端**下，每次模型请求的 system 文本**包含且仅包含一条**与启动检测一致的提示；关闭 / 未知时**不得伪造**。
  2. Windows / mac / linux × 中文 / 非中文 组合下，提示文本与回退规则可被单测逐格复算。
  3. 不改变 durable 事件、对外 `/message` 投影、`public/` 契约；现有 f45 prompt 装配顺序与治理三族人设前缀不变。
  4. 启动日志可读到 `os_family / is_chinese / enabled / text`；测试可用 override 确定性复现，不依赖宿主机真实语言。
  5. 预实验效应与 20B 日均 token 外推在规格中可追溯（§1.1），作为本任务的动机与预期收益基线。

### 1.1 动机：人类实践 + 预实验 + 20B 外推（本规格的证据底座）

**人类实践（动机；人类 2026-12-03 陈述）**：eureka 的工程使用按**日均约 20B 工程 token** 的量级运行。这个量级下，工具/命令调用失败不是“偶发噪声”，而是会**迅速放大**：一次错误命令 → 重试 → 上下文膨胀 → 后续回合被失败历史压制 → 整体系统性能被拉低。人类实践判断与预实验结果一致：**在 20B 日均 token 规模，失败率会直接压制上下文、拖低整体系统性能**。因此本任务不是“加一句提示”的装饰性优化，而是针对规模化 agent 运行时的一个**低成本、可跨平台、每请求生效**的可靠性干预。

**预实验（WCEA，2026-12-03；完整记录 = `.trae/documents/20261203_模块0_Windows提示词消融实验.md`；原始数据 = `test_reports/wcea_20261203/`）**：

| 项 | 结果 |
|---|---|
| 设计 | 2 臂配对消融；A_native（不提 OS/locale）/ B_hint（system 末尾追加“本机是 Windows 系统，且为中文系统”）；deepseek-flash；T=0.7；160 task instances/臂；316 completed run；1,043 次工具调用 |
| 主终点 | call-level 硬失败率 **A 23.35%（120/514）→ B 18.34%（97/529）**，绝对差 **−5.01pp**；95% CI [−7.72, −2.46]；置换 p=0.0009；OR 0.732 [0.588, 0.911] |
| 任务级 | “至少一次工具/命令失败” **67.31% → 50.64%**，**−16.67pp**（p=4.23e-5）；“≥1 次重试” **67.31% → 47.44%**，**−19.87pp**（p=1.64e-6）；retry mean 1.776 → 1.269（Wilcoxon p=0.00057） |
| 最终成功率 | 96.15% → 97.44%（+1.28pp，CI [−2.69, +5.25]，p=0.754）——**未检出**；基线接近天花板，成功率终点功效不足 |
| 独立复核 | 叶 D 盲复算（未读分析结论）主终点点估计逐位一致；bootstrap CI 端点略异但同号且均排除 0；次终点逐项一致 |
| 失败结构 | 改善主要来自 H1 非零退出（22.37%→17.20%）与 S1/S2 软 shell/编码错误；H3 工具异常基本不变；编码往返族未检出改善 |
| 边界 | mini-harness（4 工具 + PowerShell 子进程）≠ eureka runtime；单模型、单温度、合成 16 族任务；f38-b 空窗主因是 prokaryon 30s lease（另案） |

**20B 外推（人类实践口径：日均约 20B 工程 token ≈ 20B token 预算）**：

| 指标 | 20B token 预算下（按当前 3,466 tokens/run） |
|---|---|
| 可执行任务执行 | **≈ 5.77M（577 万）** |
| 少发生“至少一次失败”的任务 | **≈ 0.96M（96 万）** |
| 少重试次数 | **≈ 2.92M（292 万）** |
| 少“≥1 次重试”的任务 | **≈ 1.15M（115 万）** |
| 少硬失败工具调用 | **≈ 0.95M（95 万）** |
| 提示词自身开销 | **≈ 0.51B（5.1 亿）tokens，约占 2.6%** |

> **口径**：放大的是**总量**，不是单位效应；5.01pp / 16.67pp 是局部任务分布下的估计。20B 规模的真实任务混合、长程、模型漂移、工具 schema 变化都会改变效应；本规格把它作为**动机与预期收益基线**，不把它写成已兑现的产品指标。
> **不可外推**：mini-harness ≠ eureka runtime；f38-b 空窗的 lease 根因不由本任务修复；若真实工具描述已含 OS，系统提示的增量可能小于预实验值——因此执行面必须做真实 runtime 的 capture/live 验证（见 `checklist.md`）。
> **措辞边界**：WCEA 的 B_hint 原文 = “本机是 Windows 系统，且为中文系统（中文区域设置）”；产品模板 = “本系统属于 {os} 系统，是{中文|非中文}系统。”两者语义等价但不逐字相同；效应可迁移性按实际模板复核。

### 1.2 设计选择与边界（本规格要钉死的形态）

| 项 | 选择 | 理由 / 边界 |
|---|---|---|
| 检测时机 | **启动时一次**（`build_runtime` / 首次 use 兜底） | 每请求检测会引入 subprocess/IO，且结果不变；启动检测满足“启动后检查” |
| 注入时机 | **每次模型请求**：`build_system_text()` 装配 system 文本时追加 | 单点 choke point：`execution.py:2230` 每轮模型调用前调用；不散落在各工具/各 agent |
| 注入位置 | system 文本**最后一个 block**（自定义 agent prompt 之后） | 不改变治理前缀、rules、档位段、skill 索引、自定义 agent 的既有顺序 |
| 提示模板 | 两者已知：`本系统属于 {windows|mac|linux} 系统，是{中文|非中文}系统。`；OS 已知/语言未知：`本系统属于 {os} 系统。`；OS 未知/语言已知：`本系统是{中文|非中文}系统。`；两者未知：**不注入** | 不伪造未知信息；未知时 fail-closed（省略）而不是猜 |
| 作用域 | 默认 `eureka+subagents`：`eureka` + **所有非治理 agent（含 general/自定义/未知非治理）**；治理三族 Geass/Homura/GN-004 **不注入**；空 agent 不注入。`EUREKA_SYSTEM_HINT_SCOPE=all` 扩到治理三族，`=eureka` 仅主 agent | 工具/命令失败对执行面最密集；治理三族 prompt 契约较硬，默认不碰；扩展留开关 |
| 开关 | `EUREKA_SYSTEM_HINT`：`on`（生产默认）/ `off`；`EUREKA_SYSTEM_HINT_OS` / `EUREKA_SYSTEM_HINT_CHINESE` / `EUREKA_SYSTEM_HINT_TEXT` 测试 override | 生产默认 on；测试基线 off 以保护既有精确 prompt 断言；新测试显式 on |
| 测试基线 | `session/conftest.py` 由 **P5a 单写** `EUREKA_SYSTEM_HINT=off`；P3 回归用 env var 直跑；`build_system_text` **装配期运行时读 `os.environ`**（env off > config field），保证直调 `ExecConfig` 的既有测试也受保护；新测试显式 on | f45 既有精确 prompt 断言不被破坏；off 是统一逃生门；避免 conftest 双写者 |
| 后端 | **prokaryon 后端**（当前默认） | legacy opencode 后端是另一条 prompt 路径；本任务不声称覆盖；登记为后续/非本包 |
| 隐私 | 只注入 OS 家族 + 中文布尔；不含 hostname / username / 路径 / 版本 / 密钥 | 最小信息原则 |
| 持久化 | system 文本**只进模型请求**，不写 durable 事件、不进 `/message` 投影 | 沿用 f45 K-1/K-2/K-5/K-6 语义；避免污染事件账本与隐私面 |
| 缓存 | 纳入 `prompt_assembly` 输入指纹；override 变化必须失效 | 避免“改了 env 但缓存仍旧”的假闭合 |
| 可观测 | 启动日志一行；不新增公开 API（除非 [V] 另裁） | 低风险；测试可捕获日志 |
| 公开契约 | **不改** `public/`；不改 `/healthz` 必需字段 | 本任务是 prompt 装配行为，不是契约变更；若需新增 health 字段，另走 s0601/接口评审 |

### 1.3 非目标（明确不做）

- 不修复 f38-b 空窗；不修改 prokaryon lease TTL。
- 不改变模型、temperature、工具 schema、工具描述。
- 不实现 macOS/Linux 的**真实机器**活测（本任务只做检测代码单测 + override 矩阵；真实 mac/linux 机器验证登记为残余）。
- 不把提示写入 `.eureka/rules`、`AGENTS.md` 或 `public/` 契约；它是 runtime system 文本，不是规则正本。
- 不在每请求重新检测 OS/locale；不跑 `systeminfo` / `Get-WinSystemLocale` 等子进程。Windows 用 ctypes，macOS 允许**启动时最多一次** `defaults read -g AppleLocale`（2s 超时、失败 → unknown、无窗旗标），Linux 用 env/locale。

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被执行便利性侵蚀） |
|---|---|---|
| J1 | system 提示只进入模型请求对象；**不写 durable 事件、不进 `/message` 投影** | f45 既有语义；事件账本是治理证据，不能被环境提示污染 |
| J2 | 现有 prompt 装配顺序不变：治理前缀 → instructions/rules → 档位段 → skill 索引 → 自定义 agent prompt → **环境提示（新，最后）** | 改顺序会改变治理/规则优先级与缓存语义 |
| J3 | 检测只读；只产出 `os_family ∈ {windows,mac,linux,unknown}` 与 `is_chinese ∈ {true,false,unknown}`；不含敏感信息 | 最小信息 + 隐私 |
| J4 | 检测结果缓存；不得每请求 subprocess / 网络 / 大文件扫描 | 20B token 规模下，每请求开销会放大 |
| J5 | 未知不伪造：两者未知时**不注入**；单侧未知时只写已知侧 | 错误环境声明比不声明更危险 |
| J6 | 同一输入（env/config/platform）下输出逐字节确定；无时间戳、随机数、请求 ID | 可复算、可缓存、可红先证 |
| J7 | 不改 `public/` 契约；不改治理三族人设正文；不改 f45 的 agent prompt 追加语义 | 本任务是 additive runtime behavior，不是契约/人设变更 |
| J8 | 写面逐文件列名；不得写 `.eureka/.anchors/`、`opencode/`、`cherry-studio-v1.9/`、其他支线 | 规划态/执行态边界 |

### 2.1 [V] 价值判断节点（双重闸门：独立审查 + 人类裁决）

| # | [V] 节点 | 触发时机 | 说明 | 裁决（2026-12-03） |
|---|---|---|---|---|
| V1 | **作用域**：默认 `eureka+subagents`、`all`、还是 `eureka` only | 实现前（已裁） | 治理三族 prompt 契约较硬；默认 `eureka+subagents` 覆盖工具密集执行面，治理三族不碰；`=all` 留作扩展 | **`eureka + 子代理`**（治理三族不注入；`all` 留扩展开关） |
| V2 | **生产默认开关**：`EUREKA_SYSTEM_HINT` 默认 on，还是默认 off 由启动器显式打开 | 实现前（已裁） | 用户要求“启动后即生效”；默认 on + 测试基线 off，既有回归不受影响 | **默认 on**（`off` 逃生门保留） |
| V3 | **未知回退**：两者未知时不注入（推荐）还是注入“未知系统/未知语言” | 实现前（已裁） | 不伪造；单侧已知只写已知侧；两者未知省略 | **两者未知不注入** |
| V4 | **可观测**：仅启动日志（推荐）还是新增 `/healthz`/`/settings` 只读字段 | 实现前（已裁） | 零公开面变更；测试捕获日志；capture 证明 system message | **仅启动日志** |
| V5 | **macOS/Linux 真实机器验证**：接受“代码单测 + override 矩阵 + Windows live”作为本轮闭合，还是要求真实 mac/linux 机器 live | 交付前（已裁） | 当前只有 Windows 机器；接受残余并登记后续真机批，不冒充全平台 live | **接受残余 + 后续真机批** |

> **时序**：V1–V5 已于 2026-12-03 裁决；G0 门仍要求 `P6b GN-004 最终版无 HARD → P6c 记录裁决 → P6d Homura 固定` 在 B1/B2 之前。**人类输入 ≠ G0 门通过**；P6c 的“已裁”不替代 P6b/P6d。

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| FC1 | 平台矩阵：Windows/mac/linux/unknown × 中文/非中文/unknown 的 `detect_system_env()` 输出符合定义；不依赖宿主机真实语言 | P1 | 单测参数矩阵 + 红先证两跑 |
| FC2 | 提示模板与回退：两者已知/单侧未知/两者未知四种输出逐字符合 §1.2；无多余标点/空白 | P1 | 单测逐字断言 + 快照 |
| FC3 | 配置/override：`EUREKA_SYSTEM_HINT`、`_OS`、`_CHINESE`、`_TEXT`、`_SCOPE` 的优先级、默认值、非法值回退符合规格 | P2 | 单测 env 矩阵 |
| FC4 | 装配：提示是 system 文本最后一个 block，且恰好出现一次；关闭/未知时不出现；f45 既有顺序与治理前缀不变 | P3 | prompt_assembly 单测 + 精确字符串断言 |
| FC5 | 缓存：**env override 改变**（`EUREKA_SYSTEM_HINT` / `_OS` / `_CHINESE` / `_TEXT` / `_SCOPE`）后 `build_system_text()` 必须反映新值；相同输入命中缓存且输出不变 | P3 | 缓存失效单测 + 两跑一致 |
| FC6 | 作用域：默认 `eureka+subagents`（eureka + 非治理 agent）覆盖；`all` 覆盖治理三族；`eureka` 仅主 agent；未命中 agent 不注入 | P3 | 参数化单测 |
| FC7 | 持久化：durable 事件 / `/message` 投影 / transcript 中不含该提示；system 只出现在模型请求对象 | P3 + P5 | 集成测试 + 事件检查 |
| FC8 | 启动可观测：`build_runtime`/启动路径输出一行 `os/chinese/enabled/text`；不每请求刷日志 | P4 | 单测捕获日志 + Windows live 日志 |
| FC9 | 端到端：真实 prokaryon 路径 + 本地 capture provider，发送 prompt 后捕获的 system message 含提示；off 时不含 | P5 | 通道 B capture + 证据 JSON |
| FC10 | 回归：既有 `test_prompt_assembly_suffix.py` / `test_prompt_assembly_cache.py` / `test_execution*` 在 `EUREKA_SYSTEM_HINT=off` 下全绿；新测试在 on 下全绿 | P5 | 测试报告 + 命令 |
| FC11 | 文档：本规格 §1.1 的预实验、20B 外推、人类实践、动机完整；`note.md` 三段交接完整 | P6 | 文档自检 + GN-004 对照 |
| FC12 | 写面：`git diff`/文件清单只命中 §七白名单；未改 `public/`、`.eureka/agents`、治理人设、f45 语义 | P6 | 写面审计 + 哈希清单 |
| FC13 | 检测只做一次：同一进程内 `detect_system_env()` 结果缓存；模型请求路径不触发 subprocess/网络；`build_system_text` 多次调用不重复探测 | P1 + P3 | 单测计数/桩 + 代码审查 |

> **双向覆盖**：FC1–FC2→P1；FC3→P2；FC4–FC7→P3；FC8→P4；FC9–FC10→P5；FC11–FC12→P6；FC13→P1+P3。无漏无余；跨点判据 FC7/FC10 横切 P3/P5，FC12 横切全部，FC13 横切 P1/P3。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | 平台事实：`sys.platform`、`os.name`、Windows `GetSystemDefaultUILanguage`/`GetUserDefaultUILanguage` + `GetLocaleInfoW` | Python stdlib / ctypes | 稳定 | 平台 API 失败 → `unknown`；继续用 env/locale 回退 |
| 2 | 语言事实：`LANG`/`LC_ALL`/`LC_MESSAGES`/`LANGUAGE`；macOS `AppleLocale`（如需）；`locale.getlocale()` | 环境 / stdlib / 一次性 `defaults` 读取（可选） | 波动 | 全部失败 → `unknown`；不注入假值 |
| 3 | 配置：`ExecConfig` 新字段 + `EUREKA_SYSTEM_HINT*` env | `session/config.py` | 稳定 | 非法值回退默认；`off` 全局关闭 |
| 4 | 既有 prompt 源：rules、档位段、skills、自定义 agent prompt | `prompt_assembly.py` | 稳定 | 任一缺失跳过（既有行为）；提示仍可独立存在 |
| 5 | 既有 f45 语义：治理前缀 / 自定义末尾 / 缓存指纹 | `test_prompt_assembly_suffix.py` / `test_prompt_assembly_cache.py` | 稳定 | 回归失败即阻断；不得改 f45 语义迁就本任务 |
| 6 | 真实核算力 / provider | prokaryon + DeepSeek | 波动 | 通道 B 的 capture provider 不依赖真实模型；live 行为检查可 BLOCKED |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | `SystemEnvHint` 检测/模板函数 | P3/P4/tests | FC1–FC2 | `session/system_env_hint.py`（新） |
| 2 | `ExecConfig` 新字段 + env 解析 | P3/P4/tests | FC3 | `session/config.py` |
| 3 | system 文本末尾环境提示 + 指纹 | 模型请求（经 `build_system_text`） | FC4–FC7 | `session/prompt_assembly.py` |
| 4 | 启动日志一行 | 运维/测试 | FC8 | `session/server.py` |
| 5 | 单测/集成/通道 B 证据 | 验证者/GN-004 | FC9–FC10 | `session/test_*`、`test_reports/f46/**` |
| 6 | 规格/交接/变更档 | 人类/Homura/GN-004 | FC11–FC12 | `.eureka/specs/f46-system-env-hint/**`、`.trae/documents/20261203_模块0_系统环境提示.md` |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| `session/prompt_assembly.py`（f45） | 既有装配顺序/缓存 | 新增 section 6 + 指纹项 | 同文件（P3 单写） | 严格：P3 必须保持 f45 顺序 |
| `session/config.py` | `ExecConfig` 加载 | 新字段/env | 同文件（P2 单写） | 接口：字段名/类型冻结 |
| `session/execution.py` | `build_system_text` 调用点 | 无代码改动（若需要仅只读确认） | 调用点（不写） | 弱：行为经 prompt_assembly 生效 |
| `session/server.py` | 启动路径 | 一行 startup log | 同文件（P4 单写） | 接口：日志格式冻结 |
| `session/http_api.py` | `/healthz` / `/settings` | 默认不改；若 V4 加字段则只读 additive | 公开面 | 弱：默认不触碰 |
| 治理三族 / f45 自定义 agent | 既有 prefix/suffix 语义 | 末尾环境提示 | prompt 文本 | 弱：仅追加，不改变前缀 |
| `session/conftest.py` / tests | 测试夹具 | A0 冻结 off 基线**策略**；P5a 单写 `conftest.py` + 新测试 on | 测试面 | 调度：P5a 单写 conftest；P3 用 env var 直跑 |

## 七、红线（写边界与禁止操作）

- **写面白名单（执行态，逐文件）**：
  - `modules/模块i_EurekaProkaryon/session/system_env_hint.py`（新建）
  - `modules/模块i_EurekaProkaryon/session/config.py`
  - `modules/模块i_EurekaProkaryon/session/prompt_assembly.py`
  - `modules/模块i_EurekaProkaryon/session/server.py`
  - `modules/模块i_EurekaProkaryon/session/conftest.py`（仅测试基线 env）
  - `modules/模块i_EurekaProkaryon/session/test_system_env_hint.py`（新建）
  - `modules/模块i_EurekaProkaryon/session/test_prompt_assembly_system_hint.py`（新建）
  - `modules/模块i_EurekaProkaryon/session/test_execution_system_hint.py`（新建）
  - `modules/模块i_EurekaProkaryon/session/test_server_system_hint.py`（新建，若 P4 单测）
  - `test_reports/f46/**`
  - `.eureka/specs/f46-system-env-hint/**`（规划草案）
  - `.trae/documents/20261203_模块0_系统环境提示.md`（变更档，执行态）
- **命名说明**：变更档按 rules-6 `YYYYMMDD_模块N_变更简述.md` 规范记 `模块0`（核适配层）；代码落点为 `modules/模块i_EurekaProkaryon`，文档不写 `.eureka/documents/**`（该区仅 f25 白名单）。
- **禁止写入**：`public/**`、`.eureka/.anchors/**`（Homura 专属）、`.eureka/rules/**`、`.eureka/agents/**`、`.eureka/skills/**`（除本任务明确列名）、`opencode/**`、`cherry-studio-v1.9/**`、其他支线目录、`current-note.md`（主线程专属）。
- **禁止动作**：
  - 每请求 subprocess / 网络 / `systeminfo` / `Get-WinSystemLocale` 轮询。
  - 把提示写入 durable 事件、`/message` 投影、日志逐请求刷屏。
  - 改治理三族人设正文、f45 前缀/后缀语义、工具 schema、模型/温度。
  - 为通过测试而修改既有 f45 断言（应通过 `EUREKA_SYSTEM_HINT=off` 基线保持原断言）。
  - 在 `.eureka/specs/` 外向 Anchors 固定区写文件（Homura 固定前）。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| Windows 检测 API 失败 / 非中文 Windows 被误判 | ctypes 主路径 + `LANG`/locale 回退；失败 → `unknown`；`EUREKA_SYSTEM_HINT_CHINESE` override；单测覆盖 |
| macOS 无 `defaults` 权限 / Linux 无 `LANG` | env/locale 优先；`defaults` 一次性读取失败 → `unknown`；不注入假值 |
| 既有测试断言精确 system 文本被新提示破坏 | `session/conftest.py` 及测试基线设 `EUREKA_SYSTEM_HINT=off`；新测试显式 on；全量 session 回归 |
| 每请求 token 开销（27 tokens/call） | 20B 预算下约 2.6%；预实验重试下降可能抵消；若产品灰度不接受，`EUREKA_SYSTEM_HINT=off` 回退 |
| 提示与工具描述重复（真实 bash 工具可能已写 Windows PowerShell） | 真实 runtime capture/live 验证；若冗余，V1/rollout 可收窄或只保留 start 日志；不把预实验 5pp 直接当产品收益 |
| 缓存陈旧（override 改变但缓存未失效） | 提示文本/开关/作用域纳入 `_fingerprint`；单测两跑 |
| 作用域误伤治理三族 | V1 裁决；`scope=eureka` 收窄；治理回归测试 |
| 公开面变更 | 默认不改 `/healthz`；若 V4 要加字段，另走接口评审/s0601 |
| macOS/Linux 无真实机器 | 单测 + override 矩阵 + Windows live；V5 接受残余并登记 |
| 启动日志泄露敏感信息 | 只打 os/chinese/enabled/text；不打 hostname/user/path/key |

## 九、独立审查记录

- `2026-12-03`：已提交 GN-004 独立观察（`submission_id=f46-system-env-hint-gn004-20261203-01`；child session `ses_nxpxpnd766rmiu735elmhvmt`；parent session `ses_dc827247fffekCVwPBfYJh19Zd`）。
- **GN-004 结果 = `HARD_BLOCK`**：H1 门序自相矛盾（tasks 链把 P6b/P6c/P6d 排在实现后，与“固定完成前不得执行”冲突）；H2 `MIS-1={P1,P2,P3,P4}` 与边分类不可复算（P1/P2→P3/P4 是真实运行时依赖，四元子图 MIS size=2）。另有 5 项 SOFT（off 基线未冻结、基线件交付顺序、J4 无编号判据、台账缺组级列、写面漏 `test_execution_system_hint.py`）与观察项（状态双源、FC5 驱动歧义、scope 语义、变更档命名）。
- **已修**：门序改为 A0 → GN-004 最终版 → 人类 [V] 记录 → Homura 固定 → B1{P1,P2} → B2{P3,P4} → P5 → P6-post；MIS 改两波；A0 冻结 `conftest.py` off 基线与“装配期运行时读 env”；新增 FC13（检测只做一次/无每请求 subprocess）；台账补组级包/owner 列；写面补 `test_execution_system_hint.py`；scope 语义与 FC5 env 驱动方式钉死。
- **第二轮（task 入口 GN-004，`ses_dc6e4a240ffej4ZH5fPvXRu58e`）仍 = `HARD_BLOCK`**：H1 门序残留（tasks 波次 E/台账行序/topology P6 合并）；H2 `topology.md §一` 图例仍称四叶并行，与 §五 B1/B2 矛盾。已修：波次 G0 拆出、台账重排、P6 拆成 G0 + P6-post、图例改两波、conftest 单写者、FC5 主开关、FC13 证据、写面/命名。
- **第三轮（task 入口 GN-004，`ses_dc6d8e7d6ffe07DYD4q7QPschi`）= `CAUTION`（无 HARD）**：H1/H2 已真正修好；S1 conftest 单写者残留、S2 `.eureka/documents` 路径残留、S3 组级 owner/执行者归属混用已修；O1/O3 已顺手修。**无 HARD，可进入人类 [V] 记录与 Homura 固定。**
- **最终 GN-004（task 入口，`ses_dc4811e5effeZPAyP16AWQ7qtw`）= `CAUTION`（无 HARD）**：独立复核 FC1–FC13、HTTP 全栈、独立 5/5、写面 172/4/0、public 全树 0 变化；残差分级 mac/linux 真机、真实 DeepSeek 行为、实现叶 task_id 缺口为可接受/SOFT；无 HARD。人类 2026-12-03 授权“无硬阻断后 f46 收口闭合”。
- **待办**：Homura v5/gen5 固定最终闭合；固定后 f46 收口闭合。GN-004 反馈是输入，不发放“通过”；闭合权在人类。

### 9.1 执行记录（append-only，2026-12-03；不改上文判据）

- **G0 完成**：GN-004 第三轮 `CAUTION`（无 HARD）；人类 [V] V1–V5 已裁；Homura 固定 **v4/gen4**（`FIXED.json`，5 文件 sha256 MATCH；v1/v2/v3 归档）。
- **实现完成**：P1 `system_env_hint.py`、P2 `config.py`、P3 `prompt_assembly.py` step 6 + 指纹、P4 `server.py` 启动日志；写面 baseline 176 对比 changed 4（config/conftest/prompt_assembly/server）、added 5（f46 白名单）、missing 0。
- **通道 A**：新测 88 passed；f45 off 回归 29 passed；红先证 RED(expected fail)/GREEN(pass) 两跑成立。
- **通道 B**：in-process 真实 prokaryon capture PASS；**追加真实 HTTP 全栈**（`/session` 201 → `/prompt` 202 → `/chat/completions`）PASS（叶 `ses_dc4c554ecffeL6uvKp6lZW1pYA`）。
- **Windows live**：真实进程启动日志 `system_hint: enabled=True os=windows chinese=True text='本系统属于 windows 系统，是中文系统。'`。
- **独立复核**：叶 `ses_dc4c58564ffeNtDgrrt0dNjdW5` 5/5 PASS（全新 `indep_verify_20261203T092905Z/**`；旧零填充 `indep_run_0_smoke/` 作废）。
- **最终 GN-004**：`ses_dc4811e5effeZPAyP16AWQ7qtw` = `CAUTION`（无 HARD）；人类 2026-12-03 授权收口；Homura v5/gen5 固定。
- **闭合口径**：FC1–FC13 三值与证据见 `checklist.md §一-A`；本节只记执行事实；最终闭合由人类授权 + Homura v5 固定。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：已加载 G0/lelouch 与 X4-kongming；已读四锚模板、`prompt_assembly.py`、`execution.py:2227-2232`、`config.py`、`server.py`、f45 prompt assembly 测试；已定位单点 choke point；已写四锚草案；GN-004 第一/第二轮 HARD 已修，第三轮 `CAUTION`（无 HARD）；B1/B2 实现、P5 通道 A/B + HTTP 全栈 + Windows live + 独立复核、P6-post 回填均完成。
- **(2) 交接状态**：**已闭合（最终）**；四锚 = `已闭合（最终）`；P1–P6 = `已完成`；V1–V5 = `已裁（2026-12-03）`；GN-004 = `最终 CAUTION（无 HARD）；人类授权收口`；Homura = `已固定 v5/gen5（v1–v4 归档）`。
- **(3) 最终结果**：产出 = 本目录 `spec.md / topology.md / tasks.md / checklist.md / note.md`；关键证据 = `test_reports/f46/INDEPENDENT_VERIFY.md`（5/5 PASS）、`http_fullstack/REPORT.md`（HTTP 全栈 PASS）、`startup_log.txt`（Windows live）、`regression.txt`；变更档 = `.trae/documents/20261203_模块0_系统环境提示.md`；可接受残余 = mac/linux 真机、真实 DeepSeek 行为、实现叶 task_id 缺失（不伪造）。

### 10.1 执行记录（append-only，2026-12-03；不改上文判据）

- **(1) 工程过程**：G0（GN-004 CAUTION / 人类 [V] / Homura v1）→ P1–P4 → P5a/P5b → P5c → P5c-httpfull → P5d → P5e → P6a/P6-post。
- **(2) 交接状态**：四锚 = `已闭合（最终）`；P1–P6 = `已完成`；独立复核 5/5 PASS；HTTP 全栈 PASS；最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = CAUTION（无 HARD）；人类 2026-12-03 授权收口；Homura v5/gen5。
- **(3) 最终结果**：FC1–FC13 回填于 `checklist.md §一-A`；证据 = `test_reports/f46/{channel_a,channel_b,http_fullstack,indep_verify_20261203T092905Z,startup_log.txt,INDEPENDENT_VERIFY.md,lead_accept_20261203T173557Z}`；变更档 = `.trae/documents/20261203_模块0_系统环境提示.md`；残差 = macOS/Linux 真机、真实 DeepSeek 行为、上一轮实现叶 task_id 未记录。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| 现有 f45 回归失败 / 顺序被破坏 | 关闭 `EUREKA_SYSTEM_HINT`，回到未注入的 `prompt_assembly.py` 版本 |
| 检测在真实 Windows 上误判 | 关闭开关；用 `EUREKA_SYSTEM_HINT_OS`/`_CHINESE` override 校正；修 detector 后重跑矩阵 |
| 真实 runtime capture 不显示提示 | 回到 P3 单测与 `build_system_text` 直调；修装配点/缓存后再跑 |
| 治理三族 owner 反对注入 | 切 `EUREKA_SYSTEM_HINT_SCOPE=eureka`；保留 eureka 主路径 |
| 公开面/契约影响 | 停止执行，回到规划态，按 s0601/接口评审重开 |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC3 | `test_reports/f46/channel_a/unit_*.json` | `note.md §四` |
| FC4–FC7、FC13 | `test_reports/f46/channel_a/prompt_assembly_*.json` | `tasks.md §四` |
| FC8 | `test_reports/f46/startup_log.txt` | `note.md §三` |
| FC9–FC10 | `test_reports/f46/channel_b/capture_*.json`、`test_reports/f46/regression.txt` | `checklist.md §二` |
| FC11–FC12 | `.eureka/specs/f46-system-env-hint/**`、`.trae/documents/20261203_模块0_系统环境提示.md` | `note.md §三` |

## 十三、变更区（append-only）

> v1（`2026-12-03`）：初版。基于 WCEA 预实验 + 20B 日均 token 外推 + 人类实践动机，建立 f46 L2 规划草案；单点 choke point = `prompt_assembly.build_system_text()`；待 GN-004、人类 [V]、Homura 固定。
> v1.1（`2026-12-03`）：人类 [V] 裁决回填——V1 `eureka+subagents`（治理三族不注入，`all` 留扩展）、V2 默认 on、V3 两者未知不注入、V4 仅启动日志、V5 接受残余 + 后续真机批。GN-004 需按最终版复核。
> v1.2（`2026-12-03`）：GN-004 HARD 修正——门序改为 A0 → GN-004 最终版 → 人类 [V] 记录 → Homura 固定 → B1 → B2 → P5 → P6-post；MIS 改两波（B1={P1,P2}、B2={P3,P4}）；A0 冻结 conftest off 基线 + 装配期运行时读 env；新增 FC13；补台账组级列与 `test_execution_system_hint.py` 写面；scope 语义与 FC5 env 驱动钉死。待最终版重审。
> v1.3（`2026-12-03`）：执行回填（append-only，不改判据）——G0 收口（GN-004 第三轮 CAUTION / 人类 [V] / Homura 固定 v4）；P1–P6 完成；通道 A/B + Windows live + 真实 HTTP 全栈 + 独立复核 5/5 PASS；FC1–FC13 三值与证据入 `checklist.md §一-A`；执行事实见 §9.1/§10.1。程序级闭合。
> v1.4（`2026-12-03`）：最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = CAUTION（无 HARD）；人类授权“无硬阻断后 f46 收口闭合”；Homura v5/gen5 固定最终闭合。
