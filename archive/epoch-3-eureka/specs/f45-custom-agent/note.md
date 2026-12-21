# f45-custom-agent · note（三段交接）

> **锚位**：跨断面状态接力锚点（与四锚并列的交接件）。
> **性质**：承载**工程过程 / 交接状态 / 最终结果**三段；**不作规范性判据**（判据见 `spec.md §三`）。
> **纪律**：**外置不占常驻**；审查记录**只追加不修改**。

## 一、工程过程（已完成哪些 task / check，以什么顺序）

1. **刚性前置**：显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）+ `X4-kongming-spec-forge`（kongming）。
2. **现状勘察（4 路只读叶）**：
   - 核/桥：`ses_dc85a5719ffeRpFvMxUz3LRL09`
   - GUI：`ses_dc85a3a9effeUY0aoXvGt2t4C1`
   - TUI：`ses_dc85a279dffeQSVXamdrrMn69d`
   - 测试基建：`ses_dc85a0bbaffemASnxeCuwD5kJn`
3. **人类裁决（5 项，回合启动集中）**：存储=工程仓 `.eureka/agents/<id>.md`；激活=叠加·按会话；task=完整对齐；模型=全量有效模型+多 provider；写面=执行期全部授权。
4. **设计中层 + 4 专项设计**：
   - 设计中层：`ses_dc84c93bdffeMG7xhbSeboDMAQ`
   - core/bridge：`ses_dc8484d74ffeiSulKofQg7Lxzs`
   - GUI（专门）：`ses_dc84823e5ffeawdk8DxrL1OgCF`
   - TUI（专门）：`ses_dc848036bffeaqZafoNEpinZoj`
   - 测试：`ses_dc847dca0ffebvC8NrRW5PnQLp`
5. **四锚草案落盘**：`.eureka/specs/f45-custom-agent/{spec,topology,tasks,checklist,note}.md`。

**过程纪律**：先取证再判（四路 recon 带文件:行号）；先结构后策略（设计中层先冻结共享契约再派四叶）；未 spawn 实现（四锚未 [V] 前不进入执行）。

### 1.1 关键勘察结论（事实摘录）

- opencode 原生 agent = `.opencode/agents/**/*.md`；frontmatter `description/mode/model/variant/temperature/top_p/tools(→permission)/permission/hidden/options/color/steps/disable`；正文=prompt；task 用 subagent_type 解析任意已注册 agent，child 用 next.model/variant。
- 新核 prokaryon：`create_session` 只校验 agent 非空；`prompt()` 忽略 body agent/model；`_project_model_body` 丢 variant；`ModelRunner` 单 provider 固定；工具权限硬编码、全量下发；`TASK_ALLOWED_SUBAGENTS` 固定 4 类；无 agent 列表/CRUD；`.eureka/agents/**` 当前零代码消费。
- 新桥：prompt 透传 top-level agent 但不读 model；无 agent 列表；spawn model 形态 bug。
- GUI：eureka composer=AgentSessionInputbar；主进程硬编码 `agent:'eureka'`，`instructions` 存库不下发；孤儿可复用 Agents/AgentItem/AgentSettingsPopup；无 `/settings/agents`；工具下拉缺核工具枚举。
- TUI：COMMAND_TABLE 9 命令 + `/agents` 静态旁路；composer 右侧无槽位；发送仅 `{prompt:{text}}`。
- 测试：adapter + mdlt runner + gh_lib(CDP) + pty_driver(ConPTY) + sem_GUI/sem_TUI 可复用；`gh_lib.py` 硬编码 CDP 9413 需参数化。

## 二、交接状态（当前处于哪个 task / check / 三值）

- **当前断面**：四锚固定（Homura gen1）；B1–B5 实现完成；B6 core/bridge 通道A PASS(228)+TUI单元 PASS(24)。
- **机器测试收口（B7d+B7f）**：**7/7 MDLT recipe 全部 PASS**——设置页 24/24、GUI inputbar 6/6 rings（B7e 修复「首发携带 agent」后 B7f 复验）、TUI 7/7、prompt e2e、model lock、tool restrict、task exposure。GUI 通道 A 拆分 147 PASS/153；5 FAIL 均为**与 f45 无关的既有测试**（Fva2B3/R0RedF2/R2Terminate/SemGuiMessageMenubar.f702/SemGuiSidebar.f702），1 BLOCKED 为 RSS 资源门。
- **三值**：FC1–FC12 证据已具备；**FC13 人类活测未签收** → 整体 **未闭合**。证据：`test_reports/f45_custom_agent/runs/{B7D_20261203T073543Z,B7F_*}` 与 `B7F_LIVE_SUMMARY.md`。
- **人类活测实例（2026-12-03 18:42）**：`dev-268`（`EUREKA_ISOLATION=full`，当前源码）已就绪并保持运行——vite 5441 / cdp 9601 / api 23601 / kernel 23604 / bridge 9038 / HSG 9047；`/api/agent` 200、provider present。供人类点设置页与输入栏/TUI；测试后 `EUREKA_SPECTRUM_OFFSET=268 python start_dev.py --stop`。
- **人类反馈修复（2026-12-03）**：按钮从输入栏正下方移入 `leftToolbar`（输入框左下角）；`ToolbarGroup` gap 0 对齐 `ToolWrapper` 6px 节奏；弹层改用 antd 弹层阴影 + 菜单式间距；选中态/弹层默认项文案改为「回到默认代理」；i18n 三语同步。**CDP 实测**：hover bg 均 `rgba(0,0,0,0.04)`、font 14/line-height 21、transition 0.1s antd 曲线、border 0.666667px 透明、radius 50%、SVG 18×18、水平间距 6px、垂直差 0.2px（不可见）。`customAgent.test` **11/11** + `planMode.test` **10/10**（21/21 PASS）；dev-268 HMR 供目视；B7f inputbar MDLT driver 待人类目视后补跑回归。
- **三值状态**：
  - 四锚 = **`未闭合`**
  - P1–P15 = 全部 `未闭合`（未开始）
  - [V] 节点 = V1/V4/V7/V8 已裁；V2/V3/V5/V6 `待裁`（推荐值已写入 spec §2.1）
- **未闭合项（显式列举）**：
  1. GN-004 首轮有 HARD（已修正），**待完整重审至无 HARD**。
  2. 人类 [V] V2/V3/V5/V6 未裁。
  3. Homura 未固定。
  4. 实现（P1–P15）未开始；7 recipe 未执行；通道 A 未跑。
  5. cherry 写面需逐文件列名/令牌。
- **未决风险**：prompt 顺序影响治理三族（缓解见 spec §八）；provider 热更新竞态；动态 task enum 模型不遵从。

## 三、最终结果（验证结论 / 产出物清单 / 接续入口）

- **产出物清单**：
  - `.eureka/specs/f45-custom-agent/spec.md`（定形面）
  - `.eureka/specs/f45-custom-agent/topology.md`（结构面，15 点，MIS-1 宽 5）
  - `.eureka/specs/f45-custom-agent/tasks.md`（执行面，B0–B6 + 台账）
  - `.eureka/specs/f45-custom-agent/checklist.md`（证据面，FC1–FC15）
  - `.eureka/specs/f45-custom-agent/note.md`（本文件）
- **验证结论（已完成部分）**：规划过程自洽；判据↔工作包双向覆盖；四值/红先证纪律在案；未开始实现，无产品结论。
- **接续入口**：`checklist.md §三 CP0` → 自检视图（SP-01..SP-09）→ `governance_submit GN-004`（target=`.eureka/specs/f45-custom-agent/`）→ 迭代至无 HARD → 人类 [V]（V2/V3/V5/V6 + 四锚）→ Homura 固定 → 进入 B1。

## 四、认知分区

- **阅读记录**：AGENTS.md、rules-MDLT、rules-8/7-b/7-a/6/5/4/3/2/1/0、current-note、`.opencode/agents/*.md`、`opencode.json`、prokaryon session 关键文件、`.eureka/specs/_template/*`、设计中层返回包。
- **诊断草稿**：核心矛盾 = opencode 的 agent 管理能力在 eureka 新核/桥/GUI/TUI 四层均缺位；最小闭环 = md 单一真相源 + 核 registry + 桥代理 + GUI/TUI 选择；最大风险 = 系统提示词装配与模型/provider 解析跨层。
- **自检记录（2026-12-03）**：SP-01..SP-09 逐条自查通过（判据↔点双向覆盖、点可独立判定、三向一致、四锚可重入、判据挂证据、假设/重开在案、[V] 双重闸门、共享面调度、审查密度在案）。自检通过仅标「可提交 GN-004」，不替代独立审查。
- **审查记录（只追加不修改）**：
  - **2026-12-03 GN-004 首轮**：治理入口 `gn004-f45-custom-agent-anchors-20261203-01`（session `ses_dc85cbd02ffemA0c4WKlTwrzO5`，child `ses_pcmsidwiu7zbiocfrhjucogu`）返回 `execution_succeeded`，但 `conclusion.raw_text` 仅为「加载审查仪器」前言，**未产出实质判据结论** → 判为不可采信的观测，改用等价入口 `task(subagent_type='GN-004')` 做实质复核（task_id `ses_dc8362fd6ffebDxmC3HBbh27cF`）。
  - **首轮实质结论**：**有 HARD（2）**——H-1 P4（provider 契约写者）缺独立闭合判据且证据错挂 P5；H-2 spec/checklist 三向映射不一致（P4/P12 无定形面 FC，FC4/FC8 承载列打架）。SOFT 8 项：S-1 P10/P13 骨架/集成口径歧义；S-2 P6↔P7 接口契约；S-3 P12 不变量缺直接断言；S-4 AGENTS §4.1.1 owner/流程；S-5 通道 A 未走唯一入口；S-6 system prompt 假设缺重开；S-7 V3/V5 影响面；S-8 变更档 N/A。
  - **修正（首轮）**：新增 FC14（P4）/FC15（P12）；spec §五输出契约补 P4/P12；checklist 证据统一走 `test_entry_adapter.py` + run-scoped；P10/P13 标注骨架/集成；P7 登记 P6 接口契约；B0 增 AGENTS §4.1.1 append（owner=主线程，s0401）；补 system prompt 重开条件；V3→P6/V5→P8 影响面；变更档记 N/A。
  - **2026-12-03 GN-004 复审（续接会话 `ses_dc8362fd6ffebDxmC3HBbh27cF`）**：**无 HARD，警示放行**；CP0 可提交人类 [V]。SP-01..SP-09 全 PASS（SP-03/05/08 附 SOFT）。SOFT A/B 组已就地修正：S-1 SessionState 调度行；S-2 B3 串行归因；S-3 FC10 走 adapter；S-4/S-5 P4/P12 判据引用改 FC14/FC15；S-6 spec §十二补全；S-7 P15/FC13 分工；S-8 note FC1–FC15；S-9 依赖列 C1/C4 可读化。
  - **[V] 人类裁决（2026-12-03）**：四锚**批准**；V2=A（桥写模块i provider 契约）；V3=**回合进行中冻结 GUI「自定义代理」按钮与 TUI `/agent` 命令，回合内不让改（bind busy 409）**；V5=A（write 前缀=会话工作区根）；V6=A（add-only durable 事件）。下一步 = Homura 固定 → B1 执行。
- **终态处理**：`未到终态`（规划草案）。

## 五、降级声明（如有）

- 无。四路 recon + 设计中层均正常返回；未使用降级路径。

## 六、失败回退点

| 触发 | 回退到 |
|---|---|
| GN-004 HARD | 修正四锚后完整重审 |
| 人类 [V] 否决推荐值 | 按 append 区修订后重审 |
| V1 白名单被否 | 退回“仅规划”态；改 V1-B |
| 实现前提推翻 | 回到 checklist §四对应检查点 |

## 七、证据落点

| 内容 | 主落点 | 第二落点 |
|---|---|---|
| 四锚草案 | `.eureka/specs/f45-custom-agent/` | 本 note |
| recon/design 结论 | 本 note §一 | `tasks.md §四.1` |
| GN-004 事务 | `governance_query`（submission_id） | 本 note §四 |
| 实现证据 | `test_reports/f45_custom_agent/**` | `checklist.md` |

## 2026-12-10 · program-level 闭合（人类授权；残余视作通过）

> 依据：人类 2026-12-10「锚点净化；除黄金基线/宣发外全部支线闭合；进入人类活测座签」。
> 原三值：`未闭合`（四锚草案；待 GN-004 + 人类 [V] + Homura 固定）；残余：见 `note.md` / `checklist.md`（原残余原值保留，不删除）。
> 活动态不再；复开 = 新立小 task，不续旧锚。

## 2026-12-19 闭合对齐（人类指令）

> 人类指令（2026-12-19）：「至今所有支线只剩下打包编译，以及黄金基线两条支线未完成，余已经全部完成。令所有除了这两个以外的支线都闭合。包括人类活测座签装修也已经完成」。
> 状态对齐：原三值 `未闭合`（2026-12-10 program-level 闭合记录：`已闭合（program-level，2026-12-10；残余视作通过）`）→ `已闭合`；残余按人类 2026-12-10/2026-12-19 口径视为 accepted，不再作为活动支线。
