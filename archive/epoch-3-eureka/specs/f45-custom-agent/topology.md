# f45-custom-agent · 结构面（topology.md）

> **锚位**：四锚点之「结构面」（定形 = `spec.md` / 结构 = 本文件 / 执行 = `tasks.md` / 证据 = `checklist.md`）。
> **定位**：承载**工作图 / 点级矩阵 / 冲突图 / 最大独立集 / 委派结构 / 调度设计 / 逐点 brief / 回退 / 证据落点**。
> **生命周期**：**滚动（高频变）**；变更走 append 区，不覆写已闭合结论。
> **拆点纪律**：点 = **最小可独立闭合交付单元**；矩阵六列必须填满、可复算。

## 〇、单元定位

f45 是「套皮 agent 通用管理能力」的端到端整体方案：以 `.eureka/agents/<id>.md` 为单一真相源，贯通核（定义/发现/模型/variant/工具/task）、桥（代理/透传）、GUI（设置页/输入栏套皮）、TUI（命令/badge）四层，并配套双通道验证。它不是四个散件——共享契约（md schema + API + 激活语义）是四层共同前置。

## 一、工作图总览

- **根**：f45-custom-agent
- **分支（闭包单元）**：B-core（核/桥） / B-gui（GUI） / B-tui（TUI） / B-test（测试）
- **当前工作包层（单点工作包）**：**15 个**（P1–P15）
- **可选叶层**：P1/P5/P10/P13/P14 内部可按文件再下钻，不改变 15 的计数。

```mermaid
flowchart TD
  ROOT["f45-custom-agent"]
  BCORE["B-core 核/桥"]
  BGUI["B-gui"]
  BTUI["B-tui"]
  BTEST["B-test"]
  ROOT --> BCORE
  ROOT --> BGUI
  ROOT --> BTUI
  ROOT --> BTEST
  BCORE --> P1["P1 registry"]
  BCORE --> P5["P5 runner pool"]
  BCORE --> P2["P2 core API"]
  BCORE --> P6["P6 execution"]
  BCORE --> P7["P7 prompt"]
  BCORE --> P8["P8 tools"]
  BCORE --> P9["P9 task"]
  BCORE --> P3["P3 bridge"]
  BCORE --> P4["P4 provider catalog"]
  BGUI --> P10["P10 settings page"]
  BGUI --> P11["P11 inputbar"]
  BGUI --> P12["P12 main/IPC"]
  BTUI --> P13["P13 TUI"]
  BTEST --> P14["P14 tests/recipes"]
  ROOT --> P15["P15 docs/anchors"]
  P1 -.-> P2 -.-> P3
  P1 -.-> P7
  P1 -.-> P8 -.-> P9
  P1 -.-> P6
  P5 -.-> P6
  P3 -.-> P10 -.-> P11 -.-> P12
  P3 -.-> P13
  P6 -.-> P13
```

**图例**：实线 = 严格依赖边；虚线 = 接口/协同边；装置调度边不入图（见 §六）。

**拟委派树清单**：

```
根 f45（主线程）
 ├─ core group lead（B-core：P1–P9）
 │    ├─ registry/provider-pool 叶（P1/P5）
 │    ├─ execution/prompt 叶（P6/P7）
 │    └─ tools/bridge 叶（P8/P9/P3/P4/P2）
 ├─ GUI group lead（B-gui：P10–P12）
 │    ├─ settings 叶（P10）
 │    └─ inputbar/IPC 叶（P11/P12）
 ├─ TUI 叶（B-tui：P13）
 └─ test group lead（B-test：P14，贯穿）
```

## 二、从交付物反推拆点

**第 1 步 列交付物**：

| 交付物 | 候选点 |
|---|---|
| `session/agent_registry.py` | P1 |
| 核 `/api/agent*` | P2 |
| 桥代理 + prompt model/variant + spawn fix | P3 |
| provider 契约写者 | P4 |
| `provider_runner_pool.py` + model_runner options | P5 |
| `execution` 绑定/模型/重放 | P6 |
| `prompt_assembly` 末尾追加 | P7 |
| `builtin_tools` 工具子集 + 动态 task | P8/P9 |
| GUI 设置页 | P10 |
| GUI 输入栏 | P11 |
| GUI 主进程/IPC | P12 |
| TUI 命令/badge | P13 |
| 通道 A + MDLT | P14 |
| 四锚/文档/G2 | P15 |

**第 2 步 闭合检验**：每个候选点均可写出独立闭合判据（见 §三）；P9 与 P8 同文件不同区段，按区段拆分并串行。

**第 3 步 粒度双界（E1）**：`L_min` = 单个可机判的语义单元（如 registry CRUD）；`S` = 单上下文中等规模改动（≈1 模块/1 端点/1 组件页）；各点均落在 `[L_min, S]`。

**第 4 步 冲突面标注**：→ §三矩阵。

**良构点五标准核对**：① 有独立闭合判据 ✔ ② 产出可交付 ✔ ③ 写面单一或已声明 ✔ ④ 上下文可隔离 ✔ ⑤ 粒度在界内 ✔。

## 三、点级矩阵（七列）

| 点 | 写面（文件 / 函数 / 区段） | 装置 | 依赖 | 验证批次 | 上下文 | **独立闭合判据** |
|---|---|---|---|---|---|---|
| **P1** | `session/agent_registry.py`, `config.py`, `errors.py` | 单测 | C1（md schema） | B1-A | 独立 | 合法 md 装载；非法 fail-loud 进 errors[]；原子写并发安全；CRUD 码正确；保留名拒绝 |
| **P2** | `session/http_api.py`, `errors.py` | HTTP 契约 | P1 | B1-C | 共享 errors | `/api/agent*`、`/api/session/:id/agent`、`/api/agent/tools` 形状/码/错误信封正确 |
| **P3** | `u0_kernel_adapter.py`, `u0_http_bridge.py` | HTTP 契约 | P2 | B6 | 共享桥 | 代理 method/path/body；prompt 透传 model/variant；spawn model 形态修复 |
| **P4** | `u0_provider_catalog.py` | 单测 | C4（provider/variant） | B1-B | 跨模块写 [V2] | 原子写、非法不改、无密钥落盘（FC14） |
| **P5** | `provider_runner_pool.py`, `model_runner.py` | 单测（fake provider） | C4（provider/variant） | B1-B | 独立 | 多 provider 隔离；variant 映射；缺件 typed 不回落 |
| **P6** | `execution.py`, `router.py` | 单测/重启 | P1/P5 | B2/B3/B5 | **冲突枢纽** | create/prompt/bind 的 agent/model/variant/锁；durable 重放；router 一致 |
| **P7** | `prompt_assembly.py` | 单测（读文件计数） | P1（+P6 SessionState 接口契约） | B2 | 独立 | 末尾追加；精确去重；缓存指纹失效；治理三族回归 |
| **P8** | `builtin_tools.py` | 单测 | P1/P6 | B4 | 独立 | 动态 task 清单；工具子集精确；dispatch 防御带理由 |
| **P9** | `builtin_tools.py`（task 区段） | 单测/集成 | P8 | B4 | 同 P8 区段 | child agent/model/prompt/tools 使用子 agent 自身配置 |
| **P10** | cherry renderer 新文件 + `SettingsPage.tsx` 区段 | 组件/浏览器 | P2/P3（B1 骨架无外部依赖；B4 集成依赖） | B1/B4 | cherry dev token | 每字段/选项/按钮可用；round-trip；删除确认；i18n/aria |
| **P11** | `AgentSessionInputbar.tsx` 区段 + 新组件 | 浏览器/CDP | P3/P6 | B7 | cherry dev token | 按钮/badge/弹层/解绑/切会话重置；发送 agent 精确 |
| **P12** | `EurekaAgentRegistryService.ts`, preload, ipc | 主进程单测 | P3 | B7 | 共享 preload（串行） | IPC→HTTP 映射；不写 `.eureka`；同会话串行队列 |
| **P13** | `command.rs`, `client.rs`, `app.rs`, `layout.rs` | PTY | P3/P6（B1 骨架无外部依赖；B5 集成依赖） | B1/B5 | TUI-PTY token | `/agent` 命令族；右侧 badge；发送 body；竞态 |
| **P14** | `test_reports/f45_custom_agent/**` + manifests + `gh_lib` 参数化 | 适配器/MDLT | 全 | B9 贯穿 | 证据域 | 红先证；四值；覆盖清单；run-scoped |
| **P15** | `.eureka/specs/f45-custom-agent/**` | — | 全 | B0/B9 | 主线程 | 四锚齐 + 自检 + GN-004 + [V] + G2 |

> 六列填满，无「待定」。
>
> **FC 映射（与 spec §三 逐字一致）**：P1→FC1 / P2→FC2 / P3→FC3 / P4→FC14 / P5→FC4 / P6→FC5 / P7→FC6 / P8→FC7 / P9→FC7 / P10→FC8 / P11→FC9 / P12→FC15 / P13→FC10 / P14→FC11·FC12 / P15→FC13。
> **骨架/集成口径**：P10、P13 在 B1 只交付「无外部依赖骨架」；其 `P2/P3`、`P3/P6` 依赖在 B4/B5 集成阶段成立（消除 §4.1「严格门禁」与 §五「无严格依赖」的歧义）。

## 四、冲突图（边型四分类）

### 4.1 边分类

| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享写面（同文件） | P1 ↔ P2（errors.py） | **串行边** | errors 归 P1 所有，P2 只读引用 |
| 共享写面（同文件） | P8 ↔ P9（builtin_tools.py） | **串行边** | 先 P8 后 P9（同文件区段） |
| 共享写面（同文件） | P6 ↔ P7（execution/prompt 通过 SessionState） | **接口边** | 先 P1/P6 定义状态，P7 读 |
| 共享写面（同目录，文件不相交） | P10 ↔ P11 ↔ P12（cherry） | **调度边** | 文件级隔离 + preload/i18n 串行 |
| 共享装置 | P10/P11/P13/P14（dev 实例/CDP/PTY） | **调度边** | 令牌/offset 错峰 |
| 严格依赖 | P1 → P2 → P3 → P10/P11/P13 | **串行边** | 阻断性门禁 |
| 严格依赖 | P5 → P6 | **串行边** | 阻断性门禁 |
| 严格依赖 | P1 → P7；P1 → P8 → P9 | **串行边** | 阻断性门禁 |
| 非严格依赖 | P4 ↔ P5（provider 契约↔池） | **并行边+风险** | 约定契约形状后并行 |
| 无关系 | P1 ↔ P5；P10 ↔ P13（不同写面） | **并行边** | 进入独立集 |

### 4.2 冲突图

```
P1 ══(errors 同文件·串行)══ P2 ──(严格)── P3 ──(严格)── P10/P11/P13
P5 ──(严格)── P6 ──(接口)── P7
P1 ──(严格)── P7
P1 ──(严格)── P8 ══(builtin_tools 同文件·串行)══ P9
P4 ──(契约约定·并行+风险)── P5
{P10,P11,P12} ──(preload/i18n 共享·串行)──
{P10,P11,P13,P14} ──(dev/CDP/PTY 装置·调度)──
```

## 五、最大独立集（MIS）+ 宽度声明

```
MIS-1 = { P1(registry+config+errors), P5(runner pool), P10(settings 新文件), P13(TUI), P14(测试基座) }   （5 点）
MIS-2 = { P2(core HTTP), P6(execution), P7(prompt) }   （3 点，B2 集成集；P6↔P7 为接口并行——SessionState 字段接口在 B2 入口先行产出，P7 读）
MIS-3 = { P3(bridge), P4(provider catalog) }   （2 点，接口约定后可并行；B3 实际串行因 P4 待 V2 裁决，见 tasks §三）
```

- **逐对复算（MIS-1）**：写面 = P1(session/*.py) / P5(session/model_runner.py+新文件) / P10(cherry 新文件) / P13(modules/模块16/src) / P14(test_reports) —— 两两不相交；无严格依赖；装置可共存（P10 用 cherry dev、P13 用 PTY、其余单测）。
- **B4 取最大核对**：未人为缩宽；P10 对 `SettingsPage.tsx` 的编辑因与 P11/P12 共享 preload/i18n，移入 B4，不计入 MIS-1。

> **宽度声明**：结构可并行宽 = **5**；实际宽度 = min(结构机会, 主线程注意力, 失效隔离, 资源护栏)。

## 六、调度设计（共享装置 / 共享写面）

| 共享面 / 装置 | 调度设计 |
|---|---|
| `.eureka/agents/*.md` | 唯一写者 P1；测试 id 一律 `f45t-*`；改全局配置串行 + 备份 sha256 |
| provider 契约 `contracts/provider_contract.json` | P4 单写者（桥）；原子写；核热更新 |
| cherry preload / i18n | P10/P11/P12 串行（B4），文件级隔离 + 令牌 |
| cherry dev 实例 / CDP | offset 领用（§4.15）；CDP 只连本实例 `9333+N`；`gh_lib.py` 参数化 |
| TUI PTY | `EUREKA_SPECTRUM_OFFSET` 本实例桥；`pty_driver` 无窗 ConPTY；PTY token |
| 共享核 / 桥 | 全机共享；重启/替换走协同通告；本批不改共享核启动语义 |
| SessionState（P6↔P7） | B2 入口由 P1/P6 先行产出字段接口；P6 写 / P7 读；MIS-2 中二者为接口并行（接口先行产物在 B2 入口） |
| 证据目录 | 每 run 唯一 `test_reports/f45_custom_agent/.../run-<UTC>__<recipe>__dev-N/` |

> 不靠减路回避：冲突一律排程，不因共享而砍点。

## 七、委派结构与深度

**中层准入三问（每分支带证据）**：

| 分支 | ① 闭包证据 | ② 接口证据 | ③ 净收益 | 结论 |
|---|---|---|---|---|
| B-core | P1–P9 各有独立闭合判据 | 共享 errors/session 状态/bridge 接口 | 省主线程注意力 > 开销 | **建层**（core group lead） |
| B-gui | P10–P12 有独立组件/主进程判据 | 共享 preload/i18n/桥接口 | 省主线程注意力 > 开销 | **建层**（GUI group lead） |
| B-tui | P13 单闭包 + PTY 装置 | 桥接口 | 单点，无需中层 | **扁平叶** |
| B-test | P14 贯穿，独立证据域 | 消费全接口 | 省主线程注意力 > 开销 | **建层**（test group lead） |

**深度自定**：core/GUI 可再下钻文件级叶；不固定级数；每加一层须过三问。

## 八、逐点委派就绪 brief

**P1**：边界=`session/agent_registry.py`+config+errors；接口=被 P2/P6/P7/P8 引用；判据=FC1；禁区=不写 cherry/TUI。
**P2**：边界=`http_api.py` agent 路由区段；接口=消费 P1；判据=FC2；禁区=不改既有 session 语义。
**P3**：边界=桥 adapter/bridge；接口=代理 P2；判据=FC3；禁区=不重启共享核。
**P4**：边界=`u0_provider_catalog.py`；接口=写 provider 契约；判据=FC14；禁区=不落密钥。
**P5**：边界=`provider_runner_pool.py`+`model_runner.py` options；接口=被 P6 引用；判据=FC4；禁区=不改既有 `from_env` 行为。
**P6**：边界=`execution.py`+`router.py`；接口=消费 P1/P5；判据=FC5；禁区=不破坏既有 turn 语义。
**P7**：边界=`prompt_assembly.py`；接口=消费 P1；判据=FC6；禁区=不改治理三族前缀。
**P8/P9**：边界=`builtin_tools.py` 两区段；接口=消费 P1/P6；判据=FC7；禁区=同文件串行。
**P10/P11/P12**：边界=cherry 新文件/区段；接口=消费 P3；判据=FC8(P10)/FC9(P11)/FC15(P12)；禁区=未列名 cherry 文件不写。**P11 附加：回合进行中「自定义代理」按钮冻结（禁用，V3）。**
**P13**：边界=`modules/模块16_TUI终端面/src/*`；接口=消费 P3/P6；判据=FC10；禁区=不改 ConPTY 保留键。**回合进行中 `/agent` 命令冻结（禁用，V3）。**
**P14**：边界=`test_reports/f45_custom_agent/**`+manifests；接口=消费全；判据=FC11/FC12；禁区=不伪造 PASS。
**P15**：边界=四锚；接口=全；判据=四锚齐+GN-004+[V]；禁区=不越权写 `.anchors`。

**证据落点（双落点）**：

| 点 | 主落点 | 第二落点 | 台账行 |
|---|---|---|---|
| P1–P9 | `test_reports/f45_custom_agent/<batch>/` | `note.md` | `tasks.md §四` |
| P10–P13 | `test_reports/f45_custom_agent/<batch>/run-*` | `note.md` | `tasks.md §四` |
| P14 | `test_reports/f45_custom_agent/**` | `checklist.md` | `tasks.md §四` |

## 九、接口表（跨界边）

| 相邻单元 | 我产出 | 我依赖 | 共享面 |
|---|---|---|---|
| 模块i prokaryon | registry/runner/API | 既有 session | 核 session 写面 |
| 模块0 桥 | `/api/agent*` 代理 | 核 API | 桥写面 |
| cherry renderer/主进程 | 设置页/输入栏/IPC | 桥 API | cherry 写面（授权） |
| 模块16 TUI | 命令/badge | 桥 API | 模块16 写面 |
| 测试基建 | 7 recipe + 通道 A | adapter/mdlt | 证据域 |

## 十、失败回退锚点

| 点 | 回退锚点 |
|---|---|
| P1 | 删除新增 registry，回到静态 `_GOVERNANCE_PROMPTS` |
| P2/P3 | 关闭新端点，GUI/TUI 回到单 agent |
| P5/P6 | 回退单 provider 固定 runner |
| P10–P13 | 移除新 UI，保留核/桥能力 |
| **单元级** | 四锚草案可作废重建；V=0 ⇒ 文件级快照 |

## 十一、树级自检（A-E + F）

- **A 结构完整**：P1–P15 双向覆盖；六列填满；边标型 ✔
- **B 并行合理性**：MIS-1/2/3 逐对复算；串行边归因；前置真需；未缩宽 ✔
- **C 调度**：每共享面有调度；验证批次合并 ✔
- **D 可复算**：重算一致；假设清单在案 ✔
- **E 风险**：回退点；重开条件 ✔
- **F 树级**：委派树逐层三问；无空壳层 ✔

## 十二、假设清单（推断项不得用于合并 / 拆分）

**已验证**：见 `spec.md §四` 与 `note.md §一`（核/桥/GUI/TUI/测试 recon 证据）。
**推断（不得用于合并/拆分）**：
- GUI 路由/testid/组件结构（待 P0 冻结）。
- TUI `/agent` 语法与 badge 精确坐标（待实现冻结）。
- 错误码精确映射、保留 id 集合、未知 variant/工具/空 body 语义。
- 核是否持久化完整 system prompt（决定 capture vs 行为探针）。
- `gh_lib.py` 参数化后能否连非 9413 CDP（待 P0 验证）。

## 十三、重开条件

| 触发 | 动作 |
|---|---|
| `.eureka/agents/**` 写授权被否 | 重评 P1/P10/P11/P12/P13，改 V1-B |
| provider 契约写路径改（V2） | 重评 P4/P5/P6 |
| 核不提供 agent CRUD/绑定端点 | 重评 P2/P3/P6，回退 GUI/TUI |
| durable 事件被拒（V6） | 重评 P6，改内存态 |
| 核不持久化完整 system prompt | FC6/FC12 改用行为探针；重评 P7/P14 |
| prompt 顺序回归破坏治理三族 | 重评 P7，回 V4-C |

## 十四、变更区（append-only）

> v1（`2026-12-03`）：初版拓扑（15 点；MIS-1 宽 5）。

## 十五、交接（三段，强制）

- **(1) 工程过程**：4 路侦察 → 5 分叉裁决 → 设计中层 + 4 专项设计 → 四锚草案。
- **(2) 交接状态**：拓扑 v1 落盘 · 三值 = **未闭合**；下一步 = GN-004 → [V] → Homura 固定。
- **(3) 最终结果**：15 点矩阵 / 冲突图 / MIS-1 宽 5 / 调度 / 委派树 / brief；未闭合项见 spec §十。
