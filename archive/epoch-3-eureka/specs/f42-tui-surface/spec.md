# f42-tui-surface · 定形面（spec.md）

> **锚位**：四锚点之「定形面」（定形=本文件 / 结构=`topology.md` / 执行=`tasks.md` / 证据=`checklist.md`）；另配 `note.md`。
> **定位**：承载 f42（模块16 终端表面）的**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：基线（少变）；新工作走追加批。
> **并行纪律**：与 F702（`F702-kernel-potential-release`）**并行**；不写 F702 面，Phase 2 只接线。
> **修订**：v2（2026-11-26）按 GN-004 硬阻断 H1–H11 修正（见 §十九）。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f42-tui-surface` |
| 分级 | `L2` |
| 版本 | `v2.1` |
| 建立日期 | `2026-11-26` |
| 三值状态 | `已闭合`（旧表述引文：`已闭合（program-level，2026-12-10；残余视作通过）`） |
| 规划执行者 | 主线程（`X4-kongming-spec-forge` + `G0`） |
| 独立审查 | GN-004 2026-11-26 = **硬阻断（H1–H11）**；v2 待重审 |

## 一、Why（目的与价值）

- **目的**：为 eureka agent 增加一个**全保真终端表面（TUI surface）**——桥的又一个显示投影（业务走桥、不新建第二桥），带一个**后端口**供上层（GUI/TUI/agent）拉起、操控、观测；**两阶段**：Phase 1 不等 F702 独立落地，Phase 2 由判据触发"二次启动"接线 F702。
- **功能语义基准**：**对标 opencode TUI**（通用交互/面板/命令/键位/主题），**除 eureka GUI 特有语义外**；**不复刻 eureka GUI 的 IDE 面**（编辑器/diff/文件树/PTY）。opencode TUI 版本需在 P1.2 起始时 pin（commit/tag）。
- **价值判据**：
  1. Rust 单文件 TUI，连已有桥完成对话/工具/thinking/档位/会话树（只读）/root 裁决；
  2. 后端口让 GUI/TUI/agent 拉起+操控+观测 TUI，人类裁决仍只归 root；
  3. 多实例 + 运行期 retarget；
  4. 与 F702 并行不互阻。

## 二、不变量（基线，少变）

| # | 不变量 | 理由 |
|---|---|---|
| J1 | **TUI = 正常全保真 TUI + 后端口**；业务通信一律走桥，不新建第二桥 / 不写第二真相 | 桥是唯一真相源 |
| J2 | **裁决三分**：`root`（人类直起）有裁决；`spawned`（任何上层拉起）无裁决；**后端口协议无「裁决」消息类**（任何父、任何子都发不了） | 防 agent 替人裁决 |
| J3 | **栈 = Rust**（Tier-1 实测：**空程序运行时的下界**——内存 ~12×、分发 0.1MB vs 93MB、启动 ~4×；**真实 TUI 为推断**）；单文件、零外部运行时依赖 | 多开/零摩擦/远程；不把下界当实测 |
| J4 | TUI 只认 endpoint（`bridge_url`）；`workspace` 由 TargetResolver 解析；不写死 localhost | 远程/分布式可升级 |
| J5 | **不写 F702 面**：`session/**`、`u0_http_bridge.py`、`u0_kernel_adapter.py`、`session/builtin_tools.py`、`u0_capability_ledger.py`、`u0_subagent_batch.py`、`u0_task_subagent_synthesizer.py`、`EurekaAgentService.ts`、`OpenCodeKernelManager.ts`、`subagentState`/cluster tree、f29 文件。**列表外 F702 文件一律按 F702 面处理** | 并行写面隔离 |
| J6 | **Phase 1 只消费契约**（`public/schema`），不依赖当前帧偶然形状；事件适配器吸收 `V2/G07` delta 与 `TX4` 14 字段 | 防返工 |
| J7 | 跨目录拉起 = 开放（A4 已裁）+ 留痕（审计、root 可见）；不是策略门 | 人类明示开放，但不隐身 |
| J8 | **"拉起"与"完整 eureka"分离**：拉起可直接（chatbox 级）；完整 eureka = 目标未 init 则走 f29 init、首次由 root 人批；已 init 直开 madoka | 等价于点 eureka 启动，含必要人决策 |
| J9 | 双通道闸门；红先证 | 机测纪律 |
| J10 | `public/` 保护；契约变更走 s0601；核零改动 | 契约载体 |
| J11 | **规划态写边界** = `.eureka/specs/f42-tui-surface/**` + **`test_reports/f42/**`（证据域，按 AGENTS §4.7）**；不写产品代码 / 其他模块 / F702 面 | 证据可落、不越界 |
| J12 | G2 closeout 归主线程；note 不替代 current-note | 全局唯一权威 |
| J13 | **语义基准 = opencode TUI**（pin 版本于 P1.2 起始），**排除其 IDE 特性**；eureka 特有（档位/治理/后端口/裁决/集群树）按本 spec；不复刻 eureka GUI IDE 面 | 有参照、防重新发明、防误搬 |
| J14 | **SurfaceMode 不可伪造**：`root` ⇔ 无 `--surface-parent` 令牌 **且** stdin 为交互控制台（非管道/文件）**且** 无控制 socket 父；否则 `spawned`。spawned **不加载**裁决代码路径（非仅隐藏） | 防 argv/管道伪造 root |
| J15 | **后端口为跨进程公开契约** → 权威定义落 `public/schema/` + s0601（版本+CHANGELOG）；模块内不得存第二份权威 | §4.12 单一真相源 |

### 2.1 [V] 价值判断节点

| # | [V] 节点 | 触发时机 | 说明 |
|---|---|---|---|
| V1 | 栈 = Rust 定型 | **已裁（2026-11-26）** | 人类"锁定 Rust"；语义基准 = opencode TUI（除 eureka GUI 特有外） |
| V2 | Phase 2 二次启动 | Phase 2 启动前 | 人类显式批准（即使 T1/T2/T3 满足也不自动开） |
| V3 | cherry 写面授权（深链/一键） | P1.8/P1.9 前 | 逐文件 token；未授权则阻塞该两点 |
| V4 | 跨目录"直接可拉 + 留痕" | **已裁（2026-11-26）** | A4 |
| V5 | 后端口 public 契约（s0601） | P1.5 定稿前 | 后端口协议落 `public/schema`；走 s0601 + Geass |
| V6 | SurfaceMode 安全模型 | P1.4 定稿前 | root/spawned 不可伪造判定 + 消息类 allowlist |

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| FC1 | Rust TUI 构建 + 连桥流式（对话/工具/thinking、CJK 宽度） | P1.0, P1.1, P1.2 | 构建产物 + MDLT recipe |
| FC2 | 输入/命令面（composer/IME/斜杠/档位/权限显示） | P1.3 | recipe `f42.p13` |
| FC3 | root 可裁 / spawned 摘除（无裁决入口 + 等 root） | P1.4 | 正/负向（recipe `f42.p14`） |
| FC4 | 后端口双向 + 裁决禁传 + SurfaceMode 不可伪造 | P1.5 | 协议契约 + 两跑红先证（recipe `f42.p15`） |
| FC5 | retarget（切桥重置、旧任务不终止） | P1.6 | recipe `f42.p16` |
| FC6 | 极简只读集群树（无写/无控制） | P1.7 | 只读断言 |
| FC7 | TUI→IDE 深链（器械自检） | P1.8 | 器械自检 + 机判 |
| FC8 | 多实例连接 + GUI 一键（已有实例；**拉起的 TUI = spawned、无裁决**） | P1.9 | recipe `f42.p19`（含负向） |
| **FC9** | **Phase 2 入口门**：T1∧T2∧T3 + [V2] + C1/C2/C3 绑定记录 + Phase 1 收口 | P2.0 | 门记录 |
| **FC9a** | TargetResolver：workspace→bridge_url、起栈/复用、过资源门 | P2.1 | recipe `f42.p21` |
| **FC9b** | init：未 init→root 人批→init→madoka on；已 init 直开 | P2.2 | recipe `f42.p22` |
| **FC9c** | `spawn_tui` 库（**F702 面-C 注册由 F702 执行；f42 只产库+约定**）；agent 可拉起/观测 | P2.3 | 注册记录 + recipe `f42.p23` |
| **FC9d** | canonical 对齐（事件/终态/树；不写第二真相） | P2.4 | recipe `f42.p24`（T4 门） |
| **FC9e** | 跨目录审计（谁/何时/目录/surface_id）+ root 可见 | P2.5 | 审计样本 + root 可见证据 |
| FC10 | G2 全局锚点同步（主线程） | G2 | current-note 差异 |

> **覆盖**：FC1–FC8 ↔ P1.x；FC9 ↔ P2.0（门）；FC9a–FC9e ↔ P2.1–P2.5（功能）；FC10 ↔ G2。详见 `checklist.md §一`。

## 四、输入契约

| # | 输入 | 来源 | 稳定性 | 降级 |
|---|---|---|---|---|
| 1 | 桥 REST+SSE | `u0_http_bridge.py` + `public/schema` | 波动 | 只消费契约 + 适配器 |
| 2 | Tier-1 数据 | `test_reports/f42/tier1_ablation/` | 稳定 | 下界；独立复跑可选 |
| 3 | F702 面-C 工具注册面 | `builtin_tools.py` + `capability_ledger.py` | Phase 2 | 未就绪→Phase 2 不开 |
| 4 | F702 1-01b launcher | 门后面 + `OpenCodeKernelManager.ts` + sidecar | Phase 2 | 未就绪→Phase 2 不开 |
| 5 | F702 3-09（f29）**无头 init 调用面** | f29 + F702 3-09 | Phase 2 | 未就绪→Phase 2 不开 |
| 6 | F702 面-B/面-D canonical | `public/schema` | Phase 2 | 未就绪→P2.4 `当前不可判定` |
| 7 | `current-note.md` | 主线程 | 只读 | 子代理只读 |

## 五、输出契约

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | Rust TUI 单文件 + 源码 | 人类/上层 | FC1–FC8 | `modules/模块16_TUI终端面/**` |
| 2 | 后端口协议（public 契约） | GUI/TUI/agent | FC4 | `public/schema/**`（s0601） |
| 3 | Phase 2 绑定契约清单（C1–C5）+ seam（S1–S4） | F702 协同/Phase 2 | FC9 | 本 spec §十四/§十七 |
| 4 | 机测证据 | 验证者/GN-004 | FC1–FC9e | `test_reports/f42/**` |
| 5 | G2 closeout 输入 | 主线程 | FC10 | `current-note.md`（主线程写） |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| 桥（U0） | REST+SSE 契约 | 只读消费方 | `public/schema` | 严格 |
| F702 面-C | 工具注册 + 能力台账 | `spawn_tui` 库 + 约定 | `builtin_tools.py`/`capability_ledger.py`（F702 写） | 严格（Phase 2） |
| F702 1-01b | launcher（cwd 栈） | TargetResolver 调用 | `OpenCodeKernelManager.ts`（F702 写） | 严格（Phase 2） |
| F702 3-09（f29） | 无头 init 调用面 + 请示 | DecisionRouter 调用 | f29 文件（F702 写） | 严格（Phase 2） |
| F702 面-B/面-D | canonical event/tree | StateReader 对齐 | `public/schema` | 接口（P2.4） |
| cherry 主进程 | 深链/一键/内嵌 PTY | 深链载荷 | cherry 写面（token） | 接口（P1.8/P1.9） |
| 模块8 | IDE reveal | `eureka://reveal` | 模块8 reveal | 接口 |

## 七、红线

- **写白名单**：`modules/模块16_TUI终端面/**`、`.eureka/specs/f42-tui-surface/**`、`test_reports/f42/**`；cherry 写面（P1.8/P1.9）逐文件 token；`public/schema` 仅经 s0601+Geass。
- **禁止写入**：J5 所列 F702 面 + **列表外 F702 文件**；`public/` 直改；`.eureka/rules/**`；根 `AGENTS.md`；其他模块目录。
- **禁止动作**：新建第二桥/第二真相；后端口承载裁决；spawned 面加载裁决路径；argv/管道伪造 root；重启共享核/桥；按进程名清场。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| F702 接口 ≠ 假设 | S1–S4 seam 隔离；Phase 2 前 TSL 对表 |
| 桥契约变动 | 只消费 `public/schema` + 适配器（人类述破坏性概率低，不做重型版本机） |
| Rust 开发速度 | 语义优先、渐进；两阶段解耦 |
| CJK/IME 差异 | 只保证 WT + 现代终端；MDLT CJK/IME 用例 |
| cherry token 未批 | P1.8/P1.9 阻塞，其余照常 |
| T4 未冻结 | P2.4 保持 `当前不可判定`，不阻塞 Phase 2 其余 |

## 九、独立审查记录

- GN-004 2026-11-26（task `ses_dec59c5ceffeASwhc7545LHZv0`）：**硬阻断** H1–H11；v2 已逐条修正，待重审。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：F702 归属核查 → 两阶段 → Tier-1 → 四锚 v1 → GN-004（H1–H11）→ 四锚 v2。
- **(2) 交接状态**：v2 待重审 →（无 HARD 后）人类 [V] → Homura 固定 · 三值 = **未闭合**。
- **(3) 最终结果**：四锚 v2；**未闭合项（显式）**：① Phase 2 全点 = 当前不可判定（等 T1/T2/T3 + [V2]）；② P2.4 另等 T4；③ P1.8/P1.9 等 cherry token；④ 后端口 public 契约等 s0601 + [V5]；⑤ SurfaceMode 安全模型等 [V6]；⑥ `工程目录拓扑.md` 未登记 module16（执行前补，S11）。**接续入口 = `tasks.md §一 W1`（P1.0 先行）。**

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| Phase 1 不可用 | 删除模块16目录 |
| Phase 2 seam 不匹配 | 保留 Phase 1 可用态，回退"只连已有桥" |
| cherry token 未批 | P1.8/P1.9 延后 |

## 十二、证据落点

| 判据 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC8 | `test_reports/f42/phase1/**` | `tasks.md §四` |
| FC9/FC9a–FC9e | `test_reports/f42/phase2/**` | `spec.md §十四` |
| FC10 | `current-note.md` 差异 | `note.md` |
| Tier-1 | `test_reports/f42/tier1_ablation/` | `note.md` |

## 十三、变更区（append-only）

> v1（2026-11-26）：初版。
> v2（2026-11-26）：按 GN-004 H1–H11 修正（FC9a–e、§十、T3、SurfaceMode、S1–S4、F702 清单、Cargo 单写、Phase1→P2 边、J11、public/schema、MDLT recipe）。
> v2.1（2026-11-26）：按 GN-004 v2 硬阻断 N1/N2/N11 + SOFT N3–N12 修正（Phase1 收口单一含义、P2.3 写面权属、MIS-4 宽、TSL 操作、远程 root、recipe 补全、版本登记）。

## 十四、Phase 2 启动信号与绑定契约

### 14.1 启动信号

**Phase 2 入口门（CP3）= T1∧T2∧T3 硬信号全成立 + 人类 [V2] + C1/C2/C3 绑定记录 + Phase 1 收口（至少 P1.0/P1.4/P1.5 已闭合）。** 缺一 → `BLOCKED`。

| # | 信号 | 归属面 | 唯一记录证据 | 级别 |
|---|---|---|---|---|
| **T1** | 工具注册面可注入：`builtin_tools.py` 注册接口 + `u0_capability_ledger.py` schema 冻结/可注入 | **面-C** | `test_reports/f702/c/tool_registry_freeze.md`（面-C 产出）+ 面-C leader 通知 | 硬 |
| **T2** | launcher 支持按 cwd 起/复用栈 | **1-01b** | `test_reports/f702/pkg/launcher_1_01b.md` + `bridge_instance.json`/`runtime_ports*.json` 解析样本 | 硬 |
| **T3** | **显式无头 init 调用面**（API/CLI + 签名 + 错误 + 测试），不是"WP1 已闭合" | **3-09（f29）** | `test_reports/f702/residual/init_headless_contract.md`（f29/3-09 产出）+ f29 台账（WP1/FC1 已闭合、环7 当前不可判定） | 硬 |
| **T4** | canonical 事件/终态/树冻结 | **面-B / 面-D** | `test_reports/f702/b/canonical_freeze.md` / `d/canonical_freeze.md` | **仅 P2.4 硬门** |

> T1/T2/T3 + Phase 1 收口（P1.0/P1.4/P1.5）对 Phase 2 入口是硬门；T4 只对 P2.4 是硬门；**P1.8/P1.9（cherry token）不阻塞 Phase 2 入口**。

### 14.2 绑定契约（C1–C5）+ seam（S1–S4）

| # | 绑定对象 | 契约/接口 | seam | 跨语言通道 | 硬门 |
|---|---|---|---|---|---|
| **C1** | 面-C | `builtin_tools.py` 注册签名 + `capability_ledger` schema | S2 | Rust 库 → CLI/local-RPC（绑定前定：CLI 优先） | 入口 |
| **C2** | 1-01b | `OpenCodeKernelManager.ts` spawn/cwd + sidecar 解析 | S1 | Rust 调 launcher（CLI/HTTP，绑定前定） | 入口 |
| **C3** | 3-09（f29） | 无头 init 调用面 + 请示事件 | S1（解析）+ S4（裁决） | Rust 调 init（CLI/HTTP，绑定前定） | 入口 |
| **C4** | 面-B | `public/schema` V2/G07 + TX4 + `session.status` | S3 | Rust 直读 `public/schema` | P2.4 |
| **C5** | 面-D | canonical 终态/树 | S3 | Rust 直读；若强制 | P2.4 |

> **不绑定 = 不开**：入口前须在 `test_reports/f42/phase2/contract_bind.md` 逐条记录 C1–C5 的实际签名/版本（以及跨语言通道选型），未记录不得接线。人类已述破坏性变更概率低，适配器吸收小变。

### 14.3 TSL 协同操作（Phase 2 前）

按 `cross-branch-coordination` skill：**落协同锚点 → 逐级请示 → 涉争面（F702 面-C / 1-01b / 3-09 与 f42 共享面）冻结 → 与 F702 逐条显式共识 + 任务安排逐方确认 → 解冻续推**。未达成共识不得接线；死局呈人类（选择题）。

## 十五、附：两阶段分界

- **Phase 1**：桥客户端 + 后端口 + retarget + 裁决规则 + 只读树 + 深链/一键（已有实例）。现在可开，不依赖 F702。
- **Phase 2**：新目录起栈 + 无头 init + `spawn_tui` 工具注册 + canonical 对齐。T1∧T2∧T3 + [V2] 触发。

## 十六、SurfaceMode 与后端口消息类契约（H4 修正）

### 16.1 SurfaceMode 判定（不可伪造）

- **root** ⇔ 三条件全真：
  (a) 无 `--surface-parent` 令牌；
  (b) stdin 为**交互控制台**（Windows `GetConsoleMode` 成功；非管道/文件）；
  (c) 无控制 socket/管道父。
- 否则 **spawned**。
- spawned **不加载裁决代码路径**（编译期 feature 或运行期拒绝启用，非仅隐藏 UI）。
- 人类裁决只来自 root 的**本地人体输入**（控制台按键 / GUI human-IPC 带人体在场令牌）；**后端口、argv、管道一律不能产生裁决**。
- **远程（SSH）**：stdin 非控制台 → 恒 `spawned`、无裁决；远程裁决须在本地 root 面（GUI/本地 TUI）完成（fail-safe，Phase 1 明确声明）。

### 16.2 后端口消息类（allowlist，无 decision 类）

- 允许：`surface.spawn` / `surface.attach` / `surface.navigate` / `surface.resize` / `surface.observe` / `surface.close` / `surface.state`（子→父）/ `surface.human_notice`（仅通知，**非裁决**）。
- **禁止**：任何 `decision.*`（permission allow/deny、EC-7 选项、治理裁决）——schema 层不存在该类。
- 负向测试：spawned + argv 决策 → 拒绝；spawned + 管道 stdin 决策 → 拒绝；spawned + 后端口 `decision.*` → 未知类拒绝。

## 十七、Seam 定义（S1–S4，H5 修正）

| seam | 方向 | 输入 | 输出 | 数据/错误 | 所有权 |
|---|---|---|---|---|---|
| **S1 TargetResolver** | 上层→TUI | `bridge_url` 或 `workspace` | `{bridge_url, needs_init?}` | JSON；错误码 `E_NOT_FOUND/E_RESOURCE/E_INIT_NEEDED` | 模块16（调用 F702） |
| **S2 SurfaceTool** | agent/GUI→TUI | spawn/control 命令 | surface 句柄 + 事件流 | 命令/事件 schema（§十六.2）；错误 `E_SPAWN/E_PARENT` | 模块16 库；F702 注册 |
| **S3 StateReader** | 桥→TUI | SSE/REST | 视图模型 | `public/schema`；容忍版本差 | 模块16（只读） |
| **S4 DecisionRouter** | TUI→root | 裁决需求 | 裁决结果 / 升级句柄 | 裁决事件；错误 `E_NOT_ROOT` | 模块16 + 桥治理 |

## 十八、MDLT recipe 计划（H11 修正）

| 判据 | recipe_id | manifest 落点 | 适配器命令 |
|---|---|---|---|
| FC1 | `f42.p11` / `f42.p12` | `.../manifests/f42.p11.md`、`f42.p12.md` | `--recipe f42.p11` / `f42.p12` |
| FC2 | `f42.p13.input` | `.../manifests/f42.p13.input.md` | `--recipe f42.p13.input` |
| FC3 | `f42.p14.decision` | `.../manifests/f42.p14.decision.md` | `--recipe f42.p14.decision` |
| FC4 | `f42.p15.surface` | `.../manifests/f42.p15.surface.md` | `--recipe f42.p15.surface` |
| FC5 | `f42.p16.retarget` | `.../manifests/f42.p16.retarget.md` | `--recipe f42.p16.retarget` |
| FC6 | `f42.p17` | `.../manifests/f42.p17.md` | `--recipe f42.p17` |
| FC7 | `f42.p18` | `.../manifests/f42.p18.md` | `--recipe f42.p18` |
| FC8 | `f42.p19.multi` | `.../manifests/f42.p19.multi.md` | `--recipe f42.p19.multi` |
| FC9a | `f42.p21` | `.../manifests/f42.p21.md` | `--recipe f42.p21` |
| FC9b | `f42.p22` | `.../manifests/f42.p22.md` | `--recipe f42.p22` |
| FC9c | `f42.p23` | `.../manifests/f42.p23.md` | `--recipe f42.p23` |
| FC9d | `f42.p24` | `.../manifests/f42.p24.md` | `--recipe f42.p24` |
| FC9e | `f42.p25` | `.../manifests/f42.p25.md` | `--recipe f42.p25` |

> manifest 注册属 `mdlt-machinery` 资产面，**需 mdlt 负责人协作登记（跨资产写按 TSL）**；登记前该 FC 判 `当前不可判定`，不冒充实测。FC4/FC7 的器械自检与 CDP 探针按 `mdlt-machinery` runbook 执行。

## 十九、GN-004 v1 硬阻断处置（H1–H11）

| # | 处置 |
|---|---|
| H1 | 新增 FC9a–FC9e 承载 P2.1–P2.5；FC9 仅作入口门 |
| H2 | §十(3) 改显式未闭合清单；接续入口改 `tasks.md §一 W1` |
| H3 | T3 改绑"显式无头 init 调用面"；f29 状态统一为 WP1/FC1 已闭合、环7 不可判定 |
| H4 | 新增 §十六 SurfaceMode 不可伪造 + 消息类 allowlist |
| H5 | 新增 §十七 S1–S4 定义；T4 改为仅 P2.4 硬门（不再与入口冲突） |
| H6 | J5/§七 补全 F702 写面（capability_ledger/subagent_batch/task_subagent_synthesizer/EurekaAgentService） |
| H7 | P1.0 预建 `mod` 声明 + 冻结 `Cargo.toml`/`main.rs`（单写令牌） |
| H8 | 新增 `Phase 1 收口 → P2.0` 严格边（入口门含 Phase 1 收口） |
| H9 | J11 增加 `test_reports/f42/**` 证据写权（§4.7） |
| H10 | J15 + §五-2：后端口落 `public/schema` + s0601（[V5]） |
| H11 | §十八 MDLT recipe 计划（recipe_id + manifest + 适配器命令） |
