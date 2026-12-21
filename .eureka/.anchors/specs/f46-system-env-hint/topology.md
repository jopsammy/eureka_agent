# f46-system-env-hint · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **生命周期**：滚动；本文件 v1 为规划草案，执行期变更走 §十四 append。
> **拆点纪律**：点 = 最小可独立闭合交付单元；矩阵六列填满；矩阵 → 冲突图 → 独立集 → 调度可复算。

## 〇、单元定位

f46 是一个**单点 choke point + 跨平台检测 + 测试证据**的整体方案：启动时确定 OS/中文，之后每轮模型请求由 `prompt_assembly.build_system_text()` 在 system 末尾追加一句。它不是“给某个工具加提示”，而是**在模型请求的统一装配点**加一个运行环境事实层；因此是一个整体闭包，不是散件。

## 一、工作图总览

- **根**：`f46-system-env-hint`
- **分支（闭包单元）**：`P0 接口冻结` / `G0 实现前门` / `P1 检测器` / `P2 配置` / `P3 装配` / `P4 启动可观测` / `P5 测试与证据` / `P6-post 收口`
- **当前工作包层（单点工作包）**：**6 个**（P1–P5 + P6-post；P0 接口冻结与 G0 门不计 N）
- **可选叶层**：P5 可下钻为“通道 A 单测叶 / 通道 B capture 叶 / 回归叶”，不改变 N=6。

```mermaid
flowchart TD
  ROOT["f46-system-env-hint"]
  P0["P0 接口冻结<br/>SystemEnvHint + config 字段 + 模板"]
  G0["G0 实现前门<br/>GN-004 最终版 → 人类 [V] 记录 → Homura 固定"]
  P1["P1 检测器<br/>system_env_hint.py"]
  P2["P2 配置<br/>config.py"]
  P3["P3 装配<br/>prompt_assembly.py"]
  P4["P4 启动可观测<br/>server.py"]
  P5["P5 测试与证据<br/>test_* + test_reports"]
  P6P["P6-post 收口<br/>note + 变更档 + 终检"]
  ROOT --> P0
  P0 --> G0
  G0 --> P1
  G0 --> P2
  P1 --> P3
  P2 --> P3
  P1 --> P4
  P2 --> P4
  P3 --> P5
  P4 --> P5
  P5 --> P6P
```

**图例**：实线 = 严格依赖；**P1/P2 在 P0 冻结后可并行；P3/P4 必须等 B1 真实产物后并行；G0（GN-004→[V]→Homura）在 B1/B2 之前；P5/P6-post 串行**（见 §五）。

**拟委派树清单**：

```
根 主线程（集群根）
 └─ f46 lead（中层子代理；组级契约/集成/证据/主跑）
     ├─ A0 接口冻结（执行=主线程；组级包 owner=f46 lead）
     ├─ G0 实现前门（执行=GN-004 → 主线程 [V] 记录 → Homura；组级包 owner=f46 lead）
     ├─ B1 P1 检测器 / P2 配置（两叶并行；执行=f46 lead 派叶）
     ├─ B2 P3 装配 / P4 启动可观测（两叶并行，依赖 B1；执行=f46 lead 派叶）
     ├─ P5 测试与证据（执行=f46 lead 派叶，可下钻通道 A/B/独立复核）
     └─ P6-post 收口（执行=主线程 G2；组级包 owner=f46 lead）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| `session/system_env_hint.py`：`SystemEnvHint`、`detect_system_env()`、`build_hint_text()`、`get_system_hint()` | P1 |
| `session/config.py`：`system_hint_enabled/scope/os/chinese/text` + `from_env` | P2 |
| `session/prompt_assembly.py`：section 6 + 指纹 | P3 |
| `session/server.py`：startup log | P4 |
| `session/test_*`、`test_reports/f46/**` | P5 |
| 四锚回填 + GN-004 包 + 变更档 | P6 |

**第 2 步 闭合检验**：每个候选点都能写出独立闭合判据（见 §三）；P0 不是交付点，只是接口冻结，故不计入 N。

**第 3 步 粒度双界（E1）**：`L_min` = 一个可独立判定的源码/测试交付物（如 detector 的矩阵）；`S` = 单上下文可稳定完成（每个叶 ≤1 个文件 + 其测试，≈100–250 行）；P1–P4 均落在界内；P5 拆为通道 A/B 两个子叶仍不超界。

**第 4 步 冲突面标注**：见 §四。

**良构点五标准核对**：P1–P4 各有独立闭合判据、可交付产物、单一写面、可隔离上下文、粒度在界内；P5 的写面为测试目录，独立；P6 为收口，不作为代码点。

## 三、点级矩阵（六列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **G0**（门，不计 N） | —（只读四锚/代码/证据） | — | P0 | VB-0 | 门 | 当 GN-004 最终版无 HARD、人类 [V] 记录、Homura 固定指纹在案，B1/B2 才可开工 |
| **P1** | `session/system_env_hint.py`（新）：`SystemEnvHint`、`detect_system_env()`、`build_hint_text()`、`get_system_hint()` | 无（纯 stdlib/ctypes） | P0 | VB-1 | 可隔离 | 当 mock `sys.platform/os.name/env/ctypes` 矩阵运行，`detect_system_env()` 的 `os_family/is_chinese` 与 `build_hint_text()` 逐字符合 §1.2；未知不伪造 |
| **P2** | `session/config.py`：`ExecConfig` 新字段 + `from_env` 解析 | 无 | P0 | VB-1 | 可隔离 | 当 `EUREKA_SYSTEM_HINT*` env 矩阵运行，字段值/优先级/非法回退符合 §1.2；既有字段不变 |
| **P3** | `session/prompt_assembly.py`：`_system_hint_text()`、`_build_system_text_uncached` section 6、`_fingerprint` 新项 | 无 | P0/P1/P2 | VB-2 | 可隔离 | 当 `build_system_text()` 在 on/off/unknown/scope(`eureka+subagents`/`all`/`eureka`) 矩阵运行，提示是最后 block 且恰好一次；f45 顺序与前缀不变；override 变化使缓存失效 |
| **P4** | `session/server.py`：`build_runtime`/启动路径调用 `log_startup_hint()` | 真实 kernel 启动 | P1/P2 | VB-3 | 启动上下文 | 当 `build_runtime`/启动路径执行，日志恰好一行且含 `os/chinese/enabled/text`；不逐请求刷日志 |
| **P5** | `session/test_system_env_hint.py`、`test_prompt_assembly_system_hint.py`、`test_execution_system_hint.py`、`test_server_system_hint.py`、`session/conftest.py`、`test_reports/f46/**` | 真实 prokaryon + 本地 capture provider（通道 B） | P1–P4 | VB-4 | 可隔离/真实 | 当通道 A 单测 + 通道 B capture 运行，FC1–FC10、FC13 证据齐；off 基线回归全绿；红先证两跑成立 |
| **P6-post** | `.eureka/specs/f46-system-env-hint/**`、`.trae/documents/20261203_模块0_系统环境提示.md` | 无 | P0–P5 + G0 | VB-5 | 可隔离 | 当四锚回填完整、交付前清单逐项打勾、写面审计通过；GN-004/人类 [V]/Homura 已由 G0 门完成，不在 P6-post 重复 |

> 六列填满；没有“待定”列。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享接口（P0 冻结） | P0 → P1/P2；P0 → P3/P4（仅签名） | **严格依赖（接口冻结）** | P0 冻结字段/签名/模板；P1/P2 先实现，P3/P4 在 B1 后使用真实产物 |
| 共享写面（同文件） | P3 ↔ f45 prompt_assembly | **串行边（f45 回归）** | P3 单写；先跑 f45 回归，再合并 |
| 共享写面（同文件） | P2 ↔ config 既有字段 | **串行边（同文件）** | P2 只追加字段/解析；不改既有字段；全量 config 测试 |
| 共享写面（同文件） | P4 ↔ server 启动路径 | **串行边（同文件）** | P4 只加一行启动日志；不改启动顺序 |
| 共享装置（真实 kernel） | P5 通道 B ↔ 其他实例 | **调度边** | 使用隔离 offset/独占实例；不重启共享核/桥 |
| 严格依赖（运行时） | P1/P2 → P3；P1/P2 → P4 | **串行边** | B1 完成后 B2 开工；P3 真实 import `system_env_hint` + 读 config 字段；P4 调 `get_system_hint`/config |
| 严格依赖（运行时） | P3/P4 → P5 | **串行边** | P5 在实现后执行 |
| 非严格依赖 | P1 ↔ P2 | **并行边 + 风险** | 接口冻结后并行；P1 新文件 / P2 `config.py` |
| 并行边 | P3 ↔ P4 | **并行边** | 均在 B1 后；写面不相交 |

### 4.2 冲突图

```
P0 ──(接口冻结·严格)──> {P1, P2}
{P1, P2} ──(运行时/接口·严格)──> {P3, P4}
P1 ──(检测器接口)──> P3
P2 ──(config 字段)──> P3
P1 ──(检测器接口)──> P4
P2 ──(config 字段)──> P4
P3 ══(同文件 f45 回归·串行)══ f45
P2 ══(同文件 config·串行)══ config 既有
P4 ══(同文件 server·串行)══ server 既有
{P3,P4} ──(严格)──> P5 ──(严格)──> P6
P5 ──(真实 kernel 装置·调度)── 隔离实例
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-1 = { P1, P2 }   （2 点，B1；P0 接口冻结后）
MIS-2 = { P3, P4 }   （2 点，B2；B1 真实产物之后）
SER-1 = { P5 }       （1 点，实现后；串行层，非最大独立集）
SER-2 = { P6-post }  （1 点，证据后；串行层，非最大独立集）
```

- **逐对复算**：
  - P1 写新文件；P2 写 `config.py` —— **写面不相交**；均只依赖 P0 接口，故可并行。
  - P3 写 `prompt_assembly.py`；P4 写 `server.py` —— **写面不相交**；但二者均**真实依赖** P1/P2 的运行时产物（P3 import `system_env_hint` + 读 config 字段；P4 调 `get_system_hint`/config），故 B2 必须在 B1 后；B2 内部 P3/P4 可并行。
  - P5 依赖 P1–P4 的产物；串行。
  - P6 依赖 P5 证据；串行。
- **B4 取最大核对**：B1 宽 2、B2 宽 2；没有人为缩宽，也没有谎称四叶同波并行。实际宽度 = min(2, 主线程注意力, 失效隔离, 资源余量)。

> **宽度声明**：结构可并行宽 = **2（B1）/ 2（B2）**；实际建议 B1 两叶、B2 两叶；P5/P6 串行。

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `session/prompt_assembly.py`（f45） | P3 单写；开工前跑 f45 `test_prompt_assembly_suffix.py` + `test_prompt_assembly_cache.py` 基线；P3 完成后重跑；不允许 P5 同时改该文件 |
| `session/config.py` | P2 单写；只追加字段与 `from_env` 行；不改既有字段；P2 完成后跑 `test_settings.py`/config 相关回归 |
| `session/server.py` | P4 单写；只在 `build_runtime` 后加一行 `log_startup_hint`；不改启动顺序/端口/资源门 |
| 真实 prokaryon 实例（P5 通道 B） | 使用隔离 offset/独占实例；`EUREKA_SYSTEM_HINT`/`_OS`/`_CHINESE` 由测试 env 注入；不重启共享核/桥；结束后按自身 PID 树清理 |
| 测试基线 env | P5a 在 `session/conftest.py` **单写** `EUREKA_SYSTEM_HINT=off`；P3 回归用 env var 直跑；`build_system_text` 装配期运行时读 `os.environ`（env off > config field）保证直调 `ExecConfig` 的既有测试也被保护 |

> **不靠减路回避**：P1–P4 共享接口是事实，但通过 P0 冻结 + 文件级隔离排程，不砍点。

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| P1 检测器 | 有独立矩阵判据 | 接口 = `SystemEnvHint` + `build_hint_text` | 单文件 + 单测，父层省去平台细节 | **直派叶** |
| P2 配置 | 有 env 矩阵判据 | 接口 = 字段名/类型 | 单文件，父层省去解析细节 | **直派叶** |
| P3 装配 | 有 prompt 矩阵判据 | 接口 = `build_system_text` | 单文件，需 f45 回归上下文 | **直派叶** |
| P4 启动日志 | 有日志判据 | 接口 = `log_startup_hint` | 单文件，父层省去启动路径细节 | **直派叶** |
| P5 测试/证据 | 有通道 A/B 判据 | 接口 = 测试夹具/capture | 多测试文件 + 真实实例，父层不宜包揽 | **直派叶（可再下钻通道 A/B）** |
| G0 门 | 有门判据（GN-004 无 HARD + [V] 记录 + Homura 指纹） | 接口 = 四锚/证据 | 父层必须保留人类信号与固定 | **组级 owner=f46 lead（子代理）；执行=GN-004 → 主线程 [V] 记录 → Homura** |
| P6-post 收口 | 有交付清单 | 接口 = 四锚/写面/证据 | 父层保留验收与最终检查 | **组级 owner=f46 lead（子代理）；执行=主线程 G2** |

**深度自定**：默认 2 层（f46 lead（子代理）→ 叶）；P5 若测试量大，可下钻“通道 A 叶 / 通道 B 叶 / 回归叶”，每加一层须过闭包/接口/净收益三问。不固定级数。

## 八、逐点委派就绪 brief

**P1 检测器**
- 边界：只写 `session/system_env_hint.py`；不改 `config.py`/`prompt_assembly.py`。
- 接口：`SystemEnvHint(os_family: str, is_chinese: bool|None, source: dict)`；`detect_system_env() -> SystemEnvHint`；`build_hint_text(hint) -> str|None`；`get_system_hint(config, agent="") -> str|None`（缓存）。
- 判据：FC1–FC2。
- 禁区：每请求 subprocess/网络；写 hostname/user/path；引入第三方依赖。

**P2 配置**
- 边界：只写 `session/config.py` 的新增字段与 `from_env` 行。
- 接口：字段名 `system_hint_enabled/system_hint_scope/system_hint_os/system_hint_chinese/system_hint_text`；env 名 `EUREKA_SYSTEM_HINT*`。
- 判据：FC3。
- 禁区：改既有字段默认/语义；把 override 写成必填。

**P3 装配**
- 边界：只写 `session/prompt_assembly.py` 的 section 6 + `_fingerprint`；不改 `execution.py`。
- 接口：`build_system_text(sess, config)` 保持签名；新增内部 `_system_hint_text(config, agent)`；作用域默认 `eureka+subagents`（eureka + 所有非治理 agent，含 general/自定义/未知非治理；治理三族不注入；空 agent 不注入），`all`/`eureka` 为开关值。
- 判据：FC4–FC7。
- 禁区：改治理前缀/自定义末尾顺序；把 system 写 durable；每请求重检测。

**P4 启动可观测**
- 边界：只写 `session/server.py` 的启动日志调用。
- 接口：`log_startup_hint(logger, config)`；日志格式 `system_hint: enabled=%s os=%s chinese=%s text=%r`。
- 判据：FC8。
- 禁区：改启动顺序/端口/资源门；每请求刷日志；打敏感信息。

**P5 测试与证据**
- 边界：只写 `session/test_system_env_hint.py`、`test_prompt_assembly_system_hint.py`、`test_execution_system_hint.py`、`test_server_system_hint.py`、`session/conftest.py`、`test_reports/f46/**`。
- 接口：复用 `ExecConfig`、`build_system_text`、fake model runner/capture provider。
- 判据：FC1–FC10、FC13。
- 禁区：改产品代码来让测试过；用 UI 点选代替通道 B；伪造 capture 证据。

**G0 实现前门**
- 边界：只读四锚/代码/证据；不改实现文件。
- 接口：GN-004 最终版观察 → 人类 [V] 记录 → Homura 固定。
- 判据：GN-004 无 HARD；人类 [V] 记录在案；Homura 固定指纹。
- 禁区：未无 HARD 就固定；把人类输入当门通过；固定前进入 B1/B2。

**P6-post 收口**
- 边界：四锚回填、变更档、note、写面审计、交付前清单；不改实现文件。
- 接口：`spec.md §九/§十`、`checklist.md`、`.trae/documents/`。
- 判据：FC11–FC12 + 交付前终检（覆盖 FC1–FC13）。
- 禁区：把 P6-post 当成 G0 门；未过 G0 就宣称闭合。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| P1 | `test_reports/f46/channel_a/unit_system_env_hint.json` | `note.md §四` | `tasks.md §四` |
| P2 | `test_reports/f46/channel_a/unit_config.json` | `note.md §四` | `tasks.md §四` |
| P3 | `test_reports/f46/channel_a/prompt_assembly.json` | `note.md §四` | `tasks.md §四` |
| P4 | `test_reports/f46/startup_log.txt` | `note.md §三` | `tasks.md §四` |
| P5 | `test_reports/f46/channel_b/capture_*.json` | `checklist.md §二` | `tasks.md §四` |
| P6 | `.eureka/specs/f46-system-env-hint/**` | `note.md §三` | `tasks.md §四` |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| `prompt_assembly`（f45） | section 6 + 指纹项 | 既有装配顺序/缓存 | 同文件；P3 单写 |
| `config` | 新字段/env | `ExecConfig.from_env` | 同文件；P2 单写 |
| `execution` | 无代码改动 | `build_system_text` 调用点 | 调用点只读 |
| `server` | startup log | 启动路径/logger | 同文件；P4 单写 |
| `http_api` | 默认无改动 | `/healthz` 既有 | 不触碰 |
| `AgentRegistry` / 治理三族 | 末尾提示 | 既有 prefix/suffix | prompt 文本只追加 |
| `session/conftest.py` | off 基线 | 测试夹具 | 测试面；P5 单写 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P1 | 关闭 `EUREKA_SYSTEM_HINT`，detector 不被调用；保留新文件不影响主路径 |
| P2 | 回退 `config.py` 新增字段/env；既有字段不变 |
| P3 | 回退 `prompt_assembly.py` 到未注入版本；f45 顺序不变 |
| P4 | 删除启动日志调用；不影响 prompt 行为 |
| P5 | 删除 `test_reports/f46` 证据；保留测试文件待修 |
| **单元级** | `EUREKA_SYSTEM_HINT=off` 全局回退；恢复到 f46 前的 prompt 装配字节 |

## 十一、树级自检（A–E + F）

- **A 结构完整**：P1–P6 双向覆盖 FC1–FC13；P0 接口冻结不计 N；六列填满；边标型。
- **B 并行合理性**：MIS-1={P1,P2} 写面不相交、均只依赖 P0；P3/P4 **真实依赖** P1/P2 的运行时产物，故 MUST B2 在 B1 后；MIS-2={P3,P4} 内部写面不相交、可并行；未谎称四叶同波，也未人为缩宽。
- **C 调度**：每个共享文件有单写者；真实 kernel 有隔离/清理；测试基线 env 由 P5a 单写 `conftest.py`，A0 只冻结策略。
- **D 可复算**：P1 矩阵/P2 env 矩阵/P3 prompt 矩阵均可复算；假设清单见 §十二。
- **E 风险**：回退点齐全；重开条件见 §十三；mac/linux live 残余已登记。
- **F 树级**：F1 根与叶命名一致；F2 每叶有 brief；F3 每叶有证据落点；F4 无空壳层；F5 深度 2 层合理；F6 中层保留人类信号/GN-004 收口。

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证**：
- `prompt_assembly.build_system_text()` 是 prokaryon 每轮模型请求的 system 文本装配点；`execution.py:2230` 在 `_run_turn_model_inner` 内调用（源码已读）。
- `build_system_text` 有输入源指纹缓存；新增提示需纳入指纹（源码已读）。
- f45 已有 `test_prompt_assembly_suffix.py`/`test_prompt_assembly_cache.py` 回归基线（源码已读）。
- 当前默认后端 = prokaryon；`start_dev.py` 默认注入 `EUREKA_KERNEL_BACKEND=prokaryon`（源码已读）。

**推断（不得用于合并 / 拆分）**：
- macOS `defaults read -g AppleLocale` 在目标机可用；若不可用，回退 `LANG`/`locale`/unknown。
- 治理三族 owner 接受 `scope=all`；默认 `eureka+subagents` 不涉治理，`all` 仅在扩展时需回归。
- 真实工具描述可能已含 Windows PowerShell；若冗余，真实 runtime 的增量可能小于预实验值。
- 20B token/day 的任务结构与 WCEA 16 族任务同分布；若不成立，外推只作量级参考。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| `prompt_assembly` 被其他支线重写 / f45 语义变更 | 重评 P3 接口与回归；必要时重写 P3 |
| prokaryon 默认后端切换 / legacy opencode 成为主路径 | 重评 choke point；本规格只覆盖 prokaryon，另开后端点 |
| 治理三族 owner 要求 `scope=all` 或反对默认 `eureka+subagents` | 重评 V1；按 owner 意见调整 scope 并重跑 P3/P5 |
| 真实 Windows 检测 API 不可用 | P1 回退 env/locale；重跑矩阵；必要时 V3 改回退 |
| 真实 runtime capture 不显示提示 | 重评 P3/P4 装配点与缓存；阻断交付 |
| 公开面/契约需要变更 | 停止执行，按 s0601/接口评审重开 |

## 十四、变更区（append-only）

> v1（`2026-12-03`）：初版。P0 接口冻结 + P1–P6 六点；MIS-1={P1,P2}、MIS-2={P3,P4}；P5/P6 串行；待 GN-004/人类 [V]/Homura。
> v1.1（`2026-12-03`）：人类 [V] 裁决——作用域默认 `eureka+subagents`（治理三族不注入，`all` 留扩展）；默认 on；两者未知不注入；仅启动日志；mac/linux 接受残余 + 后续真机批。P3 作用域矩阵更新。
> v1.2（`2026-12-03`）：GN-004 HARD 修正——门序改为 A0 → GN-004 最终版 → 人类 [V] 记录 → Homura 固定 → B1 → B2 → P5 → P6-post；MIS 改两波（B1={P1,P2}、B2={P3,P4}），删除“四叶同波”与 P1↔P4“无关系”矛盾；补 FC13/off 基线/组级台账列/写面白名单。
> v1.3（`2026-12-03`）：执行回填——P1/P2/P3/P4 实现；P5 通道 A 88 passed / f45 off 29 passed / 红先证；通道 B in-process + 真实 HTTP 全栈 PASS；Windows live PASS；独立复核 5/5 PASS；FC1–FC13 程序级闭合；Homura 固定 v4/gen4（v1–v3 归档）。
> v1.4（`2026-12-03`）：最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = CAUTION（无 HARD）；人类授权“无硬阻断后 f46 收口闭合”；Homura v5/gen5 固定最终闭合。

## 十五、交接（三段，强制）

- **(1) 工程过程**：已读 `prompt_assembly.py` / `execution.py:2227-2232` / `config.py` / `server.py` / f45 测试；已定 P0–P6、MIS、调度与回退；已写本文件；GN-004 第一/第二轮 HARD（门序/MIS/图例）已修，第三轮 `CAUTION（无 HARD）`；B1/B2 实现完成；P5 通道 A/B + HTTP 全栈 + Windows live + 独立复核全 PASS；P6-post 四锚回填与写面审计完成。
- **(2) 交接状态**：**已闭合（最终）**；四锚 = `已闭合（最终）`；P1–P6 = `已完成`；V1–V5 = `已裁（2026-12-03）`；GN-004 = `最终 CAUTION（无 HARD）；人类授权收口`；Homura = `已固定 v5/gen5（v1–v4 归档）`。
- **(3) 最终结果**：结构面与执行证据见 `tasks.md`/`checklist.md`/`note.md`；关键证据 = `test_reports/f46/INDEPENDENT_VERIFY.md`（5/5 PASS）、`test_reports/f46/http_fullstack/REPORT.md`（HTTP 全栈 PASS）、`test_reports/f46/startup_log.txt`（Windows live）、`test_reports/f46/regression.txt`；变更档 = `.trae/documents/20261203_模块0_系统环境提示.md`；可接受残余 = mac/linux 真机、真实 DeepSeek 行为、实现叶 task_id 缺失。
