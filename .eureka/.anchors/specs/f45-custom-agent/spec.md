# f45-custom-agent · 定形面（spec.md）

> **锚位**：四锚点之「定形面」（定形 = 本文件 / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = `checklist.md`）；另配 `note.md`（三段交接）。
> **定位**：承载**不变量 / 闭合判据 / 接口 / 红线**。读者 = 验证者、人类、独立审查方。
> **生命周期**：**基线（少变）**；新工作走**追加批**（append-only），不覆写已闭合结论。

## 〇、元信息

| 字段 | 值 |
|---|---|
| 任务标识 | `f45-custom-agent`（套皮 agent 通用管理能力 / 自定义代理） |
| 分级 | `L2` |
| 版本 | `v1` |
| 建立日期 | `2026-12-03` |
| 三值状态 | `已闭合`（2026-12-19 人类指令：除打包编译与黄金基线外全部支线闭合；状态推进，不改判据） |
| 规划执行者 | 主线程（Lelouch/指挥档）+ 设计中层 `ses_dc84c93bdffeMG7xhbSeboDMAQ` |
| 独立审查 | `待拉起`（本文件落盘后提交 GN-004） |

## 一、Why（目的与价值）

- **目的**：为 eureka 新核 prokaryon / 新桥 / GUI（cherry）/ TUI（模块16）补齐 opencode 语义级 **agent 管理能力**——以 `.eureka/agents/<id>.md` 为唯一真相源定义 agent（frontmatter + prompt 正文），支持创建/编辑/删除、锁定供应商模型与思考档位、限制工具、暴露到 `task` 工具；并在 GUI 增加「自定义代理」设置页与输入栏套皮按钮、在 TUI 增加命令与输入栏标识。
- **价值判据**：
  1. 用户可在 GUI 设置页新建/管理自定义 agent，并选择锁定模型/思考档位、限制工具；保存后重进仍生效（md 落盘可回读）。
  2. GUI 输入栏「自定义代理」按钮/TUI `/agent` 命令可进入套皮模式；进入后系统提示词追加该 agent prompt，退出后不再追加；锁定模型/工具限制仅在模式内生效。
  3. 语义级对齐 opencode：`mode:subagent` 的自定义 agent 可被 `task` 工具作为 `subagent_type` 调用，子会话使用其自身 prompt/model/variant/工具限制。
  4. 双通道验证：通道 A 过饱和 + MDLT 对 GUI 设置页逐栏/逐选项/逐按钮、GUI 按钮可用度、TUI 命令可用性分别剧本测试，全部经唯一入口取证。

## 二、不变量（基线，少变）

| # | 不变量 | 理由（为什么不能被执行便利性侵蚀） |
|---|---|---|
| J1 | `.eureka/agents/<id>.md` 为自定义 agent 唯一真相源；治理三族 `Geass/`、`Homura/`、`GN-004/` 子目录保持只读，不被自定义 agent 覆盖 | 单一真相源；防止用户 agent 冒充治理族 |
| J2 | 写 `.eureka/agents/*.md` 走**唯一写者**（核 `AgentRegistry`，经桥 REST CRUD 代理）；GUI 主进程与 TUI 不直接写文件 | 避免 Node/Rust/Python 多写者竞态与漂移 |
| J3 | 激活语义 = **叠加**：system = 基础（instructions/rules + 档位段 + skills 索引）+ 该 agent prompt **追加末尾**；治理三族内置人设保持现有前缀语义不变；关闭后恢复 | 与用户「拼接」语义一致；不得破坏治理三族 |
| J4 | 锁模型/思考档位/工具限制**仅绑定模式内生效**；按会话保持；切会话/新建会话重置为 `eureka` | 防止锁定状态跨会话泄漏 |
| J5 | 失败 fail-closed / fail-loud：非法 md 从可运行清单排除并带错误；未知 agent 不静默获得全量工具；模型/工具不可用返回 typed 错误，不假绿 | 安全面与可诊断性 |
| J6 | 一切正式测试经 `test_reports/_harness/test_entry_adapter.py`；四值（PASS/FAIL/BLOCKED/UNDECIDABLE）不压扁；红先证两跑 | AGENTS §4.10/§4.13 纪律 |
| J7 | 不改 `public/` 契约（必要变更走 s0601）；不改 `opencode/` 参考仓基线；不引入 claudecode | 资产边界 |
| J8 | `.eureka/agents/**` 当前在 AGENTS §4.1.1 为只读，本次需人类授权并 append 白名单条目；授权不替代 s0401 闸门 | 治理纪律 |

### 2.1 [V] 价值判断节点（双重闸门：独立审查 + 人类裁决）

| # | [V] 节点 | 状态 | 说明 / 推荐值 |
|---|---|---|---|
| V1 | `.eureka/agents/*.md` 受控写授权 + 更新 AGENTS §4.1.1 白名单 | **已裁（Q5：授权执行期全部写面）** | 执行期 append 白名单：`.eureka/agents/*.md` 可由 `AgentRegistry` 写；治理三族子目录仍只读 |
| V2 | provider 契约写者归属 | **已裁（A）** | A：桥 `u0_provider_catalog.py` 原子写模块i `contracts/provider_contract.json`（经 `EUREKA_PROVIDER_CONTRACT` 路径）；核热更新。 |
| V3 | 解绑语义 / busy 绑定策略 | **已裁（人类 2026-12-03，回合冻结）** | 解绑 = 绑定回 `{agent:"eureka"}`；**回合进行中冻结 GUI「自定义代理」按钮与 TUI `/agent` 命令（禁用），bind 端点 busy 返回 409；回合结束后才可切**；影响 P6/P11/P13 |
| V4 | prompt 顺序 | **已裁（Q2：拼接）** | A：自定义 prompt 追加末尾；治理三族前缀不变；精确块去重 |
| V5 | 自定义 agent 的写工具/写面范围 | **已裁（A）** | A：仅当 `allowed_tools` 含 `write` 时允许，写前缀 = 会话工作区根（禁 `public/`、`.anchors/`）；**影响 P8** |
| V6 | durable 事件 `session.agent.bound` / `session.model.selected` | **已裁（A）** | A：add-only 事件（MINOR，不破坏现有消费）；如契约要求则走 s0601 |
| V7 | `name` 字段 / variant 空值/未知语义 | **已裁（推荐 A）** | 显示名 = id（v0，不增 name）；variant 空 = 用 provider 默认；未知 variant = fail-loud |
| V8 | 会话绑定允许的 mode | **已裁（推荐 A）** | A：会话绑定仅 `primary\|all`；`subagent` 仅经 task；`hidden` 不显示 |

> **集中裁决**：V2/V3/V5/V6 在四锚 [V] 审批时一并裁决（推荐值已写入；若人类选其它值，按 append 区修订）。

## 三、闭合判据（每条挂独立证据，见 `checklist.md`）

| # | 闭合判据 | 承载工作包 | 证据形态 |
|---|---|---|---|
| FC1 | `AgentRegistry` 可发现/解析/校验 `.eureka/agents/*.md`；非法 md fail-loud 进 `errors[]`；CRUD 原子写（temp+fsync+replace+锁）；保留名拒绝 | P1 | 单测 + 临时目录两跑 |
| FC2 | 核 REST `/api/agent*`、`/api/session/:id/agent`、`/api/agent/tools` 形状/状态码/错误信封正确 | P2 | HTTP 契约测试 |
| FC3 | 桥代理 `/api/agent*`、prompt 透传 `model/variant`、`spawn_subagent` model 形态修复 | P3 | 桥单测 + 跨进程契约 |
| FC4 | `ProviderRunnerPool` 多 provider 池化、variant→options 映射、缺件 typed 不回落 | P5 | 单测（fake provider） |
| FC5 | `execution` 支持 create/prompt/bind 的 agent+model+variant+锁；durable 事件可重放；router 一致 | P6 | 单测 + 重启重放 |
| FC6 | `prompt_assembly` 自定义 prompt 末尾追加、去重、缓存指纹失效；治理三族回归不变 | P7 | 单测（读文件计数） |
| FC7 | 工具限制精确子集 + 运行时 dispatch 防御；`TASK_ALLOWED_SUBAGENTS` 动态；task child 自身 model/prompt/tools | P8/P9 | 单测 + 集成 |
| FC8 | GUI `/settings/agents` 页每栏/每选项/每按钮可用：新建/编辑/删除、name/description/prompt、锁模型(模型+variant 下拉)、限制工具(多选)、mode、空态/错误/确认/i18n/aria | P10 | 组件 + renderer-browser + MDLT |
| FC9 | GUI 输入栏「自定义代理」按钮 + 左上角标识块 + 选择弹层 + 再次点击退出；发送时 agent 精确传递；切会话重置 | P11 | renderer-browser + MDLT |
| FC10 | TUI `/agent` 命令族（info/list/set/off）、退出、输入栏右侧 badge、发送 body 携带 agent | P13 | Rust 单测 + PTY MDLT |
| FC11 | 通道 A 全绿 + 红先证两跑（每个新增/修改判据可红可绿） | P14 | adapter 证据 |
| FC12 | MDLT 7 recipe PASS：`f45_gui_settings_fields` / `f45_gui_inputbar_agent` / `f45_tui_agent_cmd` / `f45_prompt_assembly_e2e` / `f45_model_lock_live` / `f45_tool_restrict_live` / `f45_task_exposure_live` | P14 | run-scoped 证据 |
| FC13 | 人类活测签收（GUI 设置页逐项、GUI 按钮、TUI 命令、端到端套皮） | P15 | 人类 [V] 记录 |
| FC14 | provider 契约原子写（temp+fsync+os.replace+文件锁）、非法内容不改动、不落密钥；`u0_provider_catalog.py` 单测可复算 | P4 | 单测 + 文件/密钥探针 |
| FC15 | 主进程/IPC：7 个 IPC → HTTP method/path/body 映射正确；**不写 `.eureka`**；同会话 bind 串行队列 | P12 | 主进程单测 + fs 探针 |

> **判据粒度要求**：每条闭合判据至少映射一个工作包；每个工作包至少承载一条闭合判据（双向覆盖无漏无余）。跨点判据：FC7 横切 P8/P9；FC11/FC12 横切全部实现点；FC13 横切人类验收。

## 四、输入契约（我接收什么）

| # | 输入 | 来源 | 稳定性 | 不可用降级 |
|---|---|---|---|---|
| 1 | `.eureka/agents/<id>.md`（frontmatter + prompt） | 工程仓 | 稳定 | 缺失 = 空清单；非法 = errors[] 排除 |
| 2 | provider 目录 / 有效供应商模型 | cherry GUI 有效 provider store → 桥 `u0_provider_catalog` | 波动 | 缺失 = 模型下拉为空 + typed 提示；不回落其它 provider |
| 3 | 核/桥 agent API | 本次新建 | 新建 | 未就绪 = 设置页可编辑定义（CRUD 前置于 not_ready），绑定需执行面就绪 |
| 4 | 会话绑定状态 | 核 `SessionState` + durable 事件 | 稳定 | 缺失 = 默认 `eureka` |
| 5 | 既有 recon / 设计包 | 4 侦察叶 + 设计中层 | 已回 | — |

## 五、输出契约（我产出什么）

| # | 产出 | 消费方 | 闭合判据 | 载体 |
|---|---|---|---|---|
| 1 | `session/agent_registry.py` + `provider_runner_pool.py` | 核执行/路由/桥 | FC1/FC4 | `modules/模块i_EurekaProkaryon/session/` |
| 1b | `u0_provider_catalog.py`（provider 契约唯一写者） | 核/桥/GUI | FC14 | `modules/模块0_核适配层/` |
| 2 | `GET/POST/PUT/DELETE /api/agent*`、`/api/session/:id/agent` | GUI/TUI/桥 | FC2 | 核 `http_api.py` |
| 3 | 桥 `/api/agent*` 代理 + prompt model/variant + spawn fix | GUI/TUI | FC3 | `modules/模块0_核适配层/` |
| 4 | GUI `/settings/agents` 页 + 输入栏套皮按钮/标识 | 人类用户 | FC8/FC9 | cherry renderer 新文件/区段 |
| 4b | 主进程 `EurekaAgentRegistryService.ts` + preload/ipc | GUI/TUI | FC15 | cherry 主进程 |
| 5 | TUI `/agent` 命令族 + 右侧 badge | 人类用户 | FC10 | `modules/模块16_TUI终端面/src/` |
| 6 | 通道 A + MDLT 证据 | 人类/GN-004 | FC11/FC12 | `test_reports/f45_custom_agent/**` |

## 六、与相邻单元的接口

| 相邻单元 | 我依赖 | 我产出 | 共享面 | 边型 |
|---|---|---|---|---|
| 模块i prokaryon | 既有 session/execution/tools | agent registry/runner pool/API | 核 session 写面 | 严格 |
| 模块0 核适配层（桥） | 核 API | `/api/agent*` 代理、prompt model/variant、provider catalog 写者 | 桥写面 | 严格 |
| cherry renderer + 主进程 | 桥 API | 设置页、输入栏按钮、IPC/主进程 service | cherry 写面（需授权） | 接口 |
| 模块16 TUI | 桥 API | `/agent` 命令、badge | 模块16 写面 | 接口 |
| 测试基建 | adapter/mdlt/gh_lib/pty_driver | 7 recipe + 通道 A 证据 | 证据域 | 弱 |
| AGENTS §4.1.1 | 白名单授权 | `.eureka/agents/*.md` 写白名单 append | 规则面（[V]） | 严格 |

## 七、红线（写边界与禁止操作）

- **写面白名单（执行期，已授权 Q5）**：`.eureka/agents/*.md`（仅自定义扁平文件）、`modules/模块i_EurekaProkaryon/session/*`、`modules/模块0_核适配层/u0_*`、`modules/模块16_TUI终端面/src/*`、cherry renderer 新文件/区段（逐文件列名）、cherry 主进程新增/改动 service、`test_reports/f45_custom_agent/**`、`.eureka/specs/f45-custom-agent/**`（规划）。
- **禁止写入**：`public/**`（除 s0601）、`.eureka/agents/Geass|Homura|GN-004/**`（治理族只读）、`opencode/**` 基线、`.trae/rules/**`、`.eureka/rules/**`、`claudecode` 任何形态。**根 `AGENTS.md` 仅允许经 V1 授权的 §4.1.1 白名单 append（经 s0401 留痕），其余区段不写。**
- **禁止动作**：多写者写 `.eureka/agents`；用 `prompt` 文本前缀冒充 system（必须核侧装配）；把 BLOCKED/UNDECIDABLE 写成红绿；未经人类授权重启共享核/桥；按进程名/端口模糊清理。

## 八、风险与降级

| 风险 | 缓解 |
|---|---|
| prompt 顺序改动影响治理三族 | J3 默认末尾+前缀不变；治理回归测试；回滚 env |
| 动态 task enum 模型不遵从 | 运行时 + dispatch 双校验；伪造 tool_call 拒绝带理由 |
| 工具子集双源漂移 | 同一 `effective_tool_names()` 生成 spec 与校验 |
| provider 热更新竞态 | 在途请求保留旧 runner；mtime/size 热更新 |
| 会话绑定与 router/readmodel 漂移 | 三处统一重放 + 对账断言 |
| cherry 写面未逐文件列名 | 执行前取令牌/逐文件登记；未列名不写 |
| `.eureka/agents` 写授权与 §4.1.1 冲突 | V1 已裁授权；append 白名单 + s0401 |

## 九、独立审查记录

- `未拉起`（四锚落盘后提交 GN-004）。

## 十、交接状态（三段，强制）

- **(1) 工程过程**：加载 G0/kongming → 4 路侦察（核/桥、GUI、TUI、测试）→ 5 项分叉人类裁决 → 设计中层冻结共享契约 + 4 专项设计（GUI/TUI 专门子代理）→ 本四锚草案落盘。
- **(2) 交接状态**：四锚草案落盘完成 · 三值 = **未闭合**；下一步 = 自检视图 → GN-004 → 人类 [V] → Homura 固定。
- 2026-12-19 状态推进：人类指令「除打包编译（1.0.0-c 目标机安装/首启待验）与黄金基线外全部支线闭合（含人类活测座签装修完成）」→ 三值 = **已闭合**（固定 gen1→gen2；不改判据/证据正文）。
- **(3) 最终结果**：四锚草案 + note 产出；未闭合项 = GN-004 未跑、人类 [V] 未裁、Homura 未固定、实现未开始。

## 十一、失败回退点

| 触发 | 回退到 |
|---|---|
| GN-004 HARD | 修正后完整重审（非只审修正点） |
| 人类 [V] 否决某推荐值 | 按 append 区修订 spec/topology/tasks/checklist 后重审 |
| V1 白名单被否 | 退回“仅规划”态；改写到已授权路径（V1-B） |
| 核不持久化完整 system prompt | FC6/FC12 改用行为探针；重评 P7/P14 |
| 实现中前提推翻 | 回到对应检查点（见 checklist §四） |

## 十二、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC1–FC7 / FC14 / FC15 | `test_reports/f45_custom_agent/<batch>/run-<UTC>/` | `note.md` |
| FC8/FC9/FC10/FC12 | `test_reports/f45_custom_agent/<batch>/run-<UTC>__<recipe>__dev-N/` | `tasks.md §四` |
| FC13 | 人类 [V] 记录（Homura 固定） | `note.md` |

## 十三、变更区（append-only）

> v1（`2026-12-03`）：初版四锚草案（规划态，未闭合）。
