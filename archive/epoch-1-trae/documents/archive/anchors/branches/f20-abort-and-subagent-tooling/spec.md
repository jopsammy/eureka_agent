---
支线: F20 — 停止语义与子代理工具面
文档: spec（三件套之一·计划锚点）
独立 note: 本目录 `note.md`（唯一进度源）
change-id: f20-abort-and-subagent-tooling
创建: 2026-10-05
状态: **已闭合（2026-10-10 人类批准闭合〔含协同〕）**——G1（t_conv ≤2s）= 条件绿（达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3；主修复 = C′〔桥，F21〕）；运行态修复批 1~4 闭合（2026-10-13）；残余 = FV-2 活账 / C2b 边界拍 / 冷却粒度 / 未跑面 + F2 等（完整口径 → note §7.39/§7.40）；闭合前过程链（执行中·收尾攻坚 + B6 全链）→ 归档 13 §A1。
上游: F16（**硬依赖**：停止链路「人类可见收敛」判据的验证前置）
上游主控: `.trae/specs/converge-s45-render-alignment/spec.md` §二.五 / §3.2 / §3.3 / §四（F20 映射行）
并行: F17 / F18 / F19 / F21（文件级不相交时可并行）
机械活测 API: `d:/eureka_agent/deepseekapi.md`
性质: 独立支线（**完整 spec 规划支线任务**，非降级分支）
---

# F20 — 停止语义与子代理工具面 —— spec

> **状态块**：**已闭合（2026-10-10 人类批准闭合〔含协同〕）**——G1（t_conv ≤2s）= 条件绿（达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3；主修复 = C′〔桥，F21〕）；运行态修复批 1~4 闭合（2026-10-13）；残余 = FV-2 活账 / C2b 边界拍 / 冷却粒度 / 未跑面 + F2 等（完整口径 → note §7.39/§7.40）；闭合前过程链 → 归档 13 §A1。
> **一句话**：收敛「终止不生效 / 不级联 / 子会话停不掉」的停止语义（E1/E2），并落地治理族能力矩阵**全平齐**（E3，2026-10-05 人类裁决：三族与主线程/普通 subagent 能力平齐 + 三个 additions + 全体共守红线）——规格深度达到「**可直接作为某系统/agent 的唯一行动依据**」。
> **独立 note**：本支线进度/交接/台账一律写本目录 [note.md](file:///d:/eureka_agent/.trae/specs/f20-abort-and-subagent-tooling/note.md)（唯一进度源）。
> **验证前置**：渲染类 / 人类可见类判据经 **F16** 复核（F16 已就绪 2026-10-05；判据升级为 §5.1 P1'/P2'，按四步闸门求证）；**不得把机测绿当闭合**。

---

## 〇、支线定位与其双重问题（人类指令·最高约束）

> 人类对本支线初版的批评：**「规划了等于没规划」级别的粗浅**。本支线同时存在 **F17 类问题**与 **F18 类问题**，必须同时对齐：

| 问题域 | 人类原话要求 | 本支线的对齐动作（落到本 spec 何处） |
|---|---|---|
| **类 F17（渐进/深化不足）** | 需给出**可操作的推进协议**，且**首步不能模糊**（第一轮须是可执行的具体起点：具体链路对账、具体故障注入、具体产物） | §一.3 R1「首轮可执行起点」给定**六环节对账 + 五个故障注入点 + 分段表产物**；§六 推进协议；§八 checkpoint 含跃迁语义 |
| **类 F18（须明确依赖 F16）** | **必须明确依赖 F16**，并**显式写入指引**——根据 F16 的情况对 F20 进行**二次规划与深化**（触发条件 + 待补清单：如「停止的**人类可见收敛**判据」现在先证不了，必须等 F16） | §一.1 依赖声明；§一.2 二次规划协议（触发条件 + GAP 待补清单）；§三「F16 依赖」列；§四 逐 E「F16 标注」；§八 CP-F20-3 跃迁判据标「当前不可判定」 |

> **纪律**：本支线 lenient 启发式不等于含糊。凡无法独立验证的判断一律显式标注验证方式或「未验证/当前不可判定」，禁止以叙述充数。

---

### 〇.1 路径基准表（短名 → 全路径；保「可独立验证」）

> 本 spec 使用短名引用文件；下表给出全路径基准，任何执行者均可据此独立定位（GN-004 要求补入）。

| 短名 | 全路径 |
|---|---|
| `AgentChat.tsx` | `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx` |
| `AgentSessionInputbar.tsx` | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx` |
| `sessionStreamIpc.ts` | `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts` |
| `ChannelMessageHandler.ts` | `cherry-studio-v1.9/src/main/services/agents/services/channels/ChannelMessageHandler.ts` |
| `EurekaAgentService.ts` | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` |
| `ChildSessionCoordinator.ts` | `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts` |
| `OpenCodeKernelManager.ts` | `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts` |
| `u0_http_bridge.py` | `modules/模块0_核适配层/u0_http_bridge.py` |
| `u0_kernel_adapter.py` | `modules/模块0_核适配层/u0_kernel_adapter.py` |
| `handlers/session.ts` | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts` |
| `run-state.ts` | `opencode/packages/opencode/src/session/run-state.ts` |
| `task.ts` | `opencode/packages/opencode/src/tool/task.ts` |
| `subagent-permissions.ts` | `opencode/packages/opencode/src/agent/subagent-permissions.ts` |
| `config.ts` | `opencode/packages/core/src/v1/config/config.ts` |
| `permission/index.ts` | `opencode/packages/opencode/src/permission/index.ts` |
| `session/llm/request.ts` | `opencode/packages/opencode/src/session/llm/request.ts` |

> 注：`opencode/**` 为内核基线（**零改动**），仅作只读定位依据。

---

## 一、依赖 F16 + 二次规划协议 + 首轮可执行起点（**置于首部**）

### 1.1 硬依赖声明（F16）

- **F20 硬依赖 F16**。具体依赖面：
  1. **人类可见收敛判据**（停止后 UI 是否真显示已停、是否无滞留「停止中/正在委派」、主/子双面是否收敛一致）——**现在先证不了**，必须等 F16 的**送显帧真值 + 渲染成功探针**；
  2. **终止点击的复现脚本**——现在只能手工点击，须等 F16 的**人类输入/点击模拟**（F16 E2）；
  3. **P1/P2 判据的人类可见面**——机测（核端 busy→idle）与人类所见可能不一致（E51 教训：机测闭合≠人类所见），须经 F16 E4「机测可信度判据」复核。
- **F16 未就绪时**：凡命中上述三面的判据一律标「**当前不可判定**」，`[ ]` 不得勾选，不得以机测单独顶替闭合。
- **F20 的非 F16 依赖部分可先做**（见 §七 串并行）：E3 工具面全部；E1/E2 的**核侧/主进程侧真值**（分段表、id 错配、`ok`、树级递归的核端 busy 观测、background 取消通道）——这些不依赖人类可见面。

### 1.2 二次规划协议（F16 就绪后）

> **触发登记（2026-10-05）**：触发条件**已满足**——F16 于 2026-10-05 人类复呈终审批准正式闭合（二次规划重写已执行：§一.3 R1 脚本化 / §5.1 P1'/P2' / CP-F20-3 升级；留痕 = `.trae/documents/20261005_模块0_F20支线开工与二次规划.md`）。**GAP 终态**：GAP-2 / GAP-4 = 绿；GAP-1 = 判红（2026-10-06 终波 strict 12.329s > 2s）⇒ 归追加批 F20-B6 → 已随 B6 全链收口。**全过程链（触发登记原文 + 2026-10-06 终波更新）** → 归档 13 §A2。

- **触发条件（同时满足）**：F16 宣告就绪 ⇒ F16 E1（送显帧真值）+ E3（渲染成功探针）+ E4（机测可信度判据，含 I7 前置硬判据）通过，且 F16 已按主控 §3.2 把手法**写回工艺锚点族 + rules-8**（F16 未注入者视为未闭合）。
- **触发后动作**：对 F20 进行**二次规划与深化**——用送显帧真值 / 人类输入点击模拟 / 渲染成功探针，**重写**下列内容并落 note + 本 spec 增量：
  1. 重写 §五 P1/P2 的**人类可见面判据**；
  2. 重写 §一.3 R1 的**复现脚本**（由手工改为 F16 点击模拟）；
  3. 重写 §八 CP-F20-3 的跃迁判据（由「核端 idle」升级为「核端 idle **且** 送显帧证明 UI 已收敛」）；
  4. 复核 §七 串并行（非 F16 部分完成后再评估依赖面）。
- **待补内容清单（现先证不了，必须等 F16）**：

| 编号 | 待补判据/脚本 | 现状态（2026-10-05 迁移后） | 依赖 F16 的哪项 |
|---|---|---|---|
| GAP-1 | 停止后**人类可见收敛**（UI 显示已停、无滞留「停止中」） | **已收口（2026-10-10 闭合）：G1 = 条件绿**——达标域 = 暖态 ∧ push-on ∧ p50 ∧ 停止子≤3；主修复 = C′（桥，F21）；过程链（判红 strict 12.329s → 归追加批 B6 → 复跑）→ 归档 13 §A2/§A5（详见 note §7.39） | F16 E1 送显帧真值 + E3 渲染成功探针（已就绪） |
| GAP-2 | **主/子双面收敛一致**（点一次终止，主视图与子视图呈现同一终态） | **已绿 = §5.1 P2'（2026-10-06 修正探针复跑 G4=T；子视图「已中止」徽章 + 三面上屏证明）** | F16 E1 + E2（子视图进入/点击模拟，已就绪） |
| GAP-3 | 终止点击**复现脚本**（模拟人类在多 subagent 并发下点终止） | **已脚本化并于 R1/终波实证 = playwright 主轨 `r1_abort_replay.py`（§一.3）** | F16 E2 人类输入/点击模拟（已就绪） |
| GAP-4 | 机测（核端 busy→idle）与人类所见一致性 | **已建立并完成同窗对账（并入 §5.1 P2'/G4；M(C) 核端全 idle=T）** | F16 E4 机测可信度判据（已就绪） |

### 1.3 首轮可执行起点（R1，**不得模糊**）

> **R1 = 停止链路全链路对账 + 故障注入**。第一轮不追求修复，先**钉住真值**。

**R1 场景（受控复现）**：用 `d:/eureka_agent/deepseekapi.md` 拉起一次**多 subagent 并发委派**（≥2 个 `eureka` task 子会话 + 至少 1 个**无委派块子会话**背景态），然后在主视图点**终止**。

> **R1 复现脚本化（2026-10-05 二次规划落地，GAP-3 闭合路径）**：终止点击与并发场景拉起一律走 **F16 playwright 主轨**（手册 F16-E2-7 配方：`pw_prewarm.py` → `connect_over_cdp(9333)`；锚点/断言同 `e2_pw_replay_stop_button.py`，扩展为多 subagent 并发版新探针 `test_reports/f20_live/r1_abort_replay.py`）。两道强制前置闸门：① **核侧持久化前置**（F16-E2-4：轮询核 `/session/{id}/message` 至 needle 命中后才允许点终止，防 v1 假绿）；② **CDP 单点锁**（F16-E2-6：`cdp_run.lock` 协议）。「手工点击」降级为人工抽查对照，不再是 R1 的取证通道。

**R1 产物（三件，缺一即 R1 不闭合）**：

1. **停止链路分段表**：六环节逐段对账，列为
   `环节 | 入口函数(file:line) | 输入 id 形态 | 期望 | 实测真值 | 采集方式 | 是否达核 | 落点`；
2. **每段真值**：六环节均须判 `accepted` / `unknown` / `失败` 三值之一（禁止「跑通」这类非真值表述）；
3. **红先证清单**：对下列五个故障注入点各产一条「注入 → 期望 → 实测（红/绿）」。

**六环节分段表骨架**（逐段采集）：

| 段 | 入口（file:line） | 输入 id 形态 | 需采集真值 |
|---|---|---|---|
| S1 渲染 | `AgentChat.tsx:439-462` / `AgentSessionInputbar.tsx:391-439`（停止对象 `:395-397`） | Cherry id | 被判停的 child 集合、是否为委派块枚举 ∩ running |
| S2 IPC | `sessionStreamIpc.ts:68-81`（`ok = status.state === 'failed'` `:77`） | Cherry id | `ok` 值与 `status.state` |
| S3 服务 | `EurekaAgentService.ts:3107-3129`（含 `resolveGovernanceChildId` `:3080-3100`） | Cherry id → 核 `ses_` id | 解析结果（命中/未命中/透传）、`coordinatorState` |
| S4 协调器 | `ChildSessionCoordinator.ts:166-223` | 核 `ses_` id | 是否终态短路、是否走 interrupt→轮询、落 `failed(human_aborted)`/`unknown` |
| S5 桥 | `u0_http_bridge.py:1324-1355` | 核 `ses_` id（URL sid） | interrupt 请求是否真达核、busy 轮询结果、事务结算 |
| S6 核 | `u0_kernel_adapter.py:488-502` → 内核 `handlers/session.ts:232-235` + `run-state.ts:77-86` | 核 `ses_` id | 核端 session 是否 idle（真停） |

**故障注入点（R1 明确）**：

| 注入点 | 注入方式 | 期望（修复后绿） | 现状推定（待 R1 实测） |
|---|---|---|---|
| FI-1 id 错配 | 传入未注册映射的 Cherry id（不经 `ses_` 前缀） | S3 **失败关闭**（不得原样透传核不认识的 id） | 推定红（`:3098-3099` 原样 `return childSessionId`） |
| FI-2 桥/核不可达 | 切断桥或核，触发 interrupt | S4 落 `unknown` 且**可重试**（不永久毒化） | 待实测（`ChildSessionCoordinator.ts:186-190` 已允许 unknown 重试，需复核） |
| FI-3 无委派块子会话 | 起一个不在 `delegatedBlocks` 的子会话，主 abort | 该子会话被**级联**（核端 idle） | 推定红（停止对象 = 委派块枚举 ∩ running） |
| FI-4 background 子代理 | 起 `background=true` 的 task 子会话，取消 | 与前台**同一确认语义**（busy→idle + 结算） | 待实测（`task.ts:337-338` 另走取消通道） |
| FI-5 树级递归 | 起父+子(+孙) 树，abort 父 | 子/孙均 idle（宿主补偿或显式登记） | 推定红（内核 `handlers/session.ts:232-235`/`run-state.ts:77-86` 无树级递归） |

> FI-6（人类点击终止 + 送显帧验证 UI 收敛）属 **R2（F16 就绪后）**，R1 不执行，标「当前不可判定」。
> **〔R1 实测更正（2026-10-05）〕** 本表「现状推定」列仅存历史口径；**以 R1 证据为准**（`evidence/r1_segment_table.md` + `evidence/r1_fi_redfirst.md`）：**FI-1 = 绿**（现状已失败关闭，推定红不成立）；**FI-3 = 绿**（核原生 task 子树级联，15ms 内 cancel×4）；**FI-4 = 对象不存在**（当前不可判定，需重设计）；**FI-5 = 红**（确认，parentID 树不级联）；**FI-2 = 部分钉死**（桥死不假成功；可重试语义余项待治理子会话对象）。

---

## 二、现状与缺口（据实·file:line）

| # | 现状 / 证据（file:line 级） | 缺口 |
|---|---|---|
| 1 | 主进程「暂停」只 abort 主 invocation；主会话 idle 时不级联子会话（历史立项 `20260828_模块0_GN004权限探针红线实证与停止链路立项.md`）〔**R1 更正登记（2026-10-05，`evidence/r1_segment_table.md` S6）**：「主 abort 时无级联」已不成立——核对 **task 工具子树**原生级联（cancel×4 实证）；本行残余有效面 = **主 idle 后补停**场景（未测）〕 | ~~主 abort 无级联~~ → 主 idle 补停场景 + 核 task 树之外子会话的级联缺口 |
| 2 | 渲染层 `abortAgentSession`（`AgentSessionInputbar.tsx:391-439`）停止对象 = 委派块枚举 ∩ running（`:395-397`）〔**R1 更正登记（2026-10-05）**：渲染层枚举口径不再是级联实际来源——级联 = 核原生 task 子树（bg 子会话不在委派块枚举内亦被级联停）；渲染层枚举的剩余语义待 E2 对账（是否仍发子向 interrupt / 主 idle 时兜底）〕 | ~~无委派块的子会话不被停~~ → 渲染层枚举与核级联的双源一致性待钉 |
| 3 | id 错配（Cherry id vs 核 `ses_`）：`resolveGovernanceChildId`（`EurekaAgentService.ts:3080-3100`）解析不到则**原样透传**（`:3098-3099`）〔**R1 更正登记（2026-10-05，`evidence/r1_fi_redfirst.md` FI-1）**：实测现状 = **失败关闭**（`{ok:false}`、无桥 POST、无核幽灵条目）——本行口径过时；E2-①（id 错配透传）修复面**已不成立**，降级为回归钉定项〕 | ~~解析失败未失败关闭~~ → 已关闭；转为回归测试钉定 |
| 4 | `ok = status.state === 'failed'`（`sessionStreamIpc.ts:77`） | 判定过窄，漏 `human_aborted`（口径待 R1 对账确认） |
| 5 | 内核 abort 只 cancel 单 session、**无树级递归**（`opencode/.../server/.../handlers/session.ts:232-235`、`session/run-state.ts:77-86`） | 无树级递归语义 |
| 6 | background 子代理走不同取消通道（`opencode/.../tool/task.ts:337-338`） | 取消通道分叉 |
| 7 | 历史实证 F-A id 错配 / F-D unknown 毒化（`20260829_模块0_停止链路id错配与假闭合实证.md`） | 遗留未收口 |
| 8 | 内核 blanket-deny：子代理自身 `permission` 无 `task` 规则即注入 `{permission:"task",pattern:"*",action:"deny"}`（`opencode/packages/opencode/src/tool/task.ts:139-171`，尤其 `:146-148`；`.../agent/subagent-permissions.ts:17-27`，尤其 `:21-26`）→ `permission/index.ts:204-214` + `session/llm/request.ts:208-214` 摘除工具 | 工具面默认摘除，无统一暴露策略 |
| 9 | 宿主写死 `task:'deny'`（`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts:309/332/373`，Homura/GN-004/Geass）；`general`/`explore` 无 task 规则 ⇒ 同被摘除；仅 `eureka` 显式 `task:{"*":"ask"}` 豁免 | 三态并存（deny/豁免/无规则），无显式原因 |
| 10 | `subagent_depth`（`opencode/packages/core/src/v1/config/config.ts:84-86`）实际值 = `1000000`（**已核**；证据 = `.trae/documents/f14-session-abstraction/evidence/SB0/02_环境自检.md:15,21` + `03_内核能力核实.md:101`）〔**R1 更正登记（2026-10-05）**：E3 静态对账实测当前 = **999**（`opencode.json:3`），与 f14 SB0 读数（1000000）不一致——漂移无留痕，E3 `[V]` 裁决时须一并定值〕 | 深度已开但工具面未收敛 |
| 11 | **〔R1 新增 2026-10-05〕abort 后登记链全灭**：主回合被中止 → `persistAgentSessionId` 永不执行（`SessionMessageService.ts:347` 注释自证）→ agents.db 零新行（父映射+子登记全无；完整回合对照有行） | abort 路径的登记持久化缺口（E1/E2 修复目标；「出生-登记分叉」活体） |
| 12 | **〔R1 新增 2026-10-05〕治理 interrupt = 上交记录门**：桥 `/api/governance/child/{id}/interrupt` 先打核 abort（200）再查上交记录结算，无记录 → `{ok:false,"未找到子会话对应的上交记录"}`——task 子会话不可经此路径手动停 | FI-2 余项/FI-4 的对象约束：治理通道仅服务治理子会话 |
| 13 | **〔R1 新增 2026-10-05〕主 abort 首跳桥外直连**：核 cancel 早于桥转发 abort 0.5s（`r1_segment_table.md`「首跳传输悬置项」） | 首跳通道 file:line 待 E2 钉死 |
| 14 | **〔R1 新增 2026-10-05〕bg 环境门**：产品核 env 带 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`（`OpenCodeKernelManager.ts:473`）；手工起核不传则 bg 全灭（`task.ts:100`）——STARTUP.md 手工起核命令缺该 env（陷阱登记） | 环境操作陷阱（非产品缺口）；测试环境须按产品 env 起核 |
| 15 | **〔E3 深化 2026-10-05〕权限设计正本 = A3 声明层**：`modules/模块3_控制面闸门/a3_declaration.py`（14 条内置声明——`public→Geass`、`.anchors→Homura` 独占 + `*` 兜底 deny；GN-004「读一切 + 写 sandbox + `run *`」；`* run` 受保护路径词法拦截）；编译管线 = 声明层 → `madoka_compiler`（工具键级合并 + findLast 重排 + 原子写回 + 回读校验）→ 核配置 `~/.config/opencode/opencode.json`（`OpenCodeKernelManager.applyMadokaProductionConfig` 每次核启动收敛）；**提示词由宿主硬编码每次同步覆盖**（改配置 prompt 会被冲掉）；校验强制 eureka 受保护路径 deny | E3 落地落点 = 声明层/编译器/提示词/配置四类，**非仅 opencode.json** |
| 16 | **〔E3 深化 2026-10-05〕治理族能力面现状缺口清单**：① Homura/Geass 无 `run` 声明，且提示词含「不执行 bash / 不拉起其他代理 / 不访问网络」能力性条款；② GN-004 写面=仅 sandbox（低于平齐意图）；③ `general`/`explore` 缺公共红线分发（编译器 `*` 规则只覆盖 eureka+三族）——越权写真相源的口子；④ GN-004 核侧 bash 与声明层语义不对称（已知）+ `* run sandbox/**` 拦截与「sandbox 是允许区」矛盾；⑤ 网络 deny、delete deny；⑥ `.opencode/opencode.json` 脚手架双源（GN-004 prompt=GN-004.md + task:allow；有效合并值待 `GET /config` 钉死） | 全平齐落地清单（见 §四 E3） |
| 17 | **〔E3 裁决 2026-10-05 · 人类批准〕全平齐**：三族与主线程/普通 subagent 能力平齐（read/write/edit/delete/bash/网络/嵌套委派全开，**无信任性削减**）+ 三个 additions（Geass→public 写独占；Homura→anchors 写独占；GN-004→审查身份/方法论〔身份层〕）+ 全体共守红线；`task` 六类型显式 allow、`subagent_depth` 定格 `1000000`（保险丝语义）；**依据** = 人类裁决 + 理论命题（黑圣杯 `07_eukaryon_extensions.tex:27-30`「不应约束子 Agent 的任何能力和深度」；`02_answers.tex:140` 决策框架）；核查档 = `evidence/e3_theory_check.md`；终版矩阵 = `evidence/e3_matrix_decision.md`；变更档 = `.trae/documents/20261005_模块0_F20E3治理族能力平齐裁决.md` | E3 `[V]` 人类半边闭合；GN-004 独立审查随 CP-F20-2；GN-004 残余风险登记（接收/审计层，非能力帽） |
> **〔#18~#22 已抽离〕**批 2-B F-1 / 批 3 E1E2 / 终波活测 / B6-1 定位 / 批 4 P2' 修复五条过程链全文 → 归档 13 §A3。（终态概要：F-1 三层闭环；批 3 代码相闭合〔253 用例 + tsgo 双 0〕；终波 L-1~L-5 全绿〔L-3b 残留〕；B6-1 根因 = 15s 反查冷却窗；批 4 G2/G3/G4 绿）

> **未验证项**：除上表所列 file:line 外，本 spec 不扩展任何新事实；凡未列出处者，状态标「未验证」，不得据以闭合。
> **⚠️ 内核零改动约束**：现状 #5（树级递归）、#8（blanket-deny）均位于内核 `opencode/**`。本支线**不得改内核源码**；只能宿主侧补偿，或**显式登记**为「设计上禁止 + 原因」，**不得伪装闭合**。

---

## 三、范围与 E 项

| E | 名称 | 定位 | 交付判据 | F16 依赖 |
|---|---|---|---|---|
| **E1** | **停止级联（主 abort → 子会话）** | 主线程暂停/停止时，主 abort 必须级联其**全部子会话**（含无委派块的子会话、主 idle 场景），消除「主会话 idle ⇒ 子会话无人停」 | P1（核端级联可独立验证）+ 人类可见面（**待 F16**） | 部分（人类可见面 GAP-1） |
| **E2** | **子会话 abort 确认收敛** | 收敛六环节链路并修四缺陷：① id 错配透传 ② `ok` 过窄 ③ 核无树级递归 ④ background 通道分叉 | P2~P6（核端/主进程可独立验证）+ 人类可见面（**待 F16**） | 部分（GAP-1/2/4） |
| **E3** | **治理族能力矩阵全平齐**（原「subagent `task` 工具暴露策略」深化；2026-10-05 人类裁决） | 三族与主线程/普通 subagent 能力**全平齐**（无信任性削减）+ 三个 additions（Geass→`public/**` 写独占 / Homura→`.anchors/**` 写独占 / GN-004→审查身份与方法论〔身份层〕）+ 全体共守红线；`task` 六类型显式 allow、`subagent_depth` 定格；收敛「声明层 ↔ 编译产物 ↔ 提示词 ↔ 配置」四层不一致 | P7（更新口径，含三层对账） | 无（工具面/权限面） |

---

## 四、E 项深化（逐 E：根因 / 可独立验证判据 / 红先证 / 闭环判据 / 易翻车点）

### E1 — 停止级联（主 abort → 子会话）

- **根因（file:line）**〔**R1 更正（2026-10-05）**：核原生 **task 子树级联**已实证（FI-3 绿）——本块残余有效面 = **主 idle 后补停**（未测）+ **核 task 树之外**子会话（FI-5 红）；下列为原文保真〕：
  - 主进程「暂停」只 abort 主 invocation、主 idle 不级联（历史立项 `20260828_…立项.md`「问题现象」第 7 点 + 根因段）；
  - 渲染层停止对象 = `delegatedBlocks.filter(childSessionId ∈ runningChildIds)`（`AgentSessionInputbar.tsx:395-397`）——**级联面被收窄为「委派块枚举 ∩ running」**；
  - 子会话视图停止同理（`AgentChat.tsx:439-462`，`actor = navPath 首元素`）。
- **可独立验证判据**：
  1. **代码级**：级联面必须由「会话树全集」（父 `parentID` 链 / 子会话注册表）派生，而非 `delegatedBlocks`；判据 = 台账中列出的级联面来源不再是委派块枚举。
  2. **行为级（主进程/核端，不依赖 F16）**：构造一个**不在 `delegatedBlocks`** 的子会话，主 abort 后其核端 session 必须 `idle`（见 FI-3）。采集方式 = 主进程 logger 落盘被级联 child id 集合（历史教训：渲染层 info/warn 不落盘，主进程落盘是唯一观测面）。
  3. **主 idle 场景**：主会话处于 idle（异步等回传）时点暂停，子会话仍被级联（核端 idle）。
- **红先证路径（故障注入）**：FI-3（无委派块子会话）+ FI-5（父 abort）——先跑出「子会话核端仍 busy」，修复后核端 idle。
- **闭环判据**：P1 成立（§五）；**人类可见面**（UI 显示所有子会话已停）待 F16（GAP-1）。
- **易翻车点**：
  - ① 级联面误用 `delegatedBlocks` ⇒ 永漏 task 路径 / 未回填 `childSessionId` 的子会话；
  - ② **actor 越权语义**（f14 SB4b：actor 须为被停子会话的**严格祖先**）——级联时若 actor 传错，`guardChildAction` 会 **fail-loud 拒绝**（`EurekaAgentService.ts:3109`）；
  - ③ **「idle 即不发」陷阱**：`getStatus` 对未注册 key 返回默认 `idle`（历史 F-A）——把「查无此 key」当「已 idle」会漏停；
  - ④ 主 idle 判定的语义不明（未验证）——须 R1 对账确认。
- **F16 标注**：人类可见面 = GAP-1，**当前不可判定**。

### E2 — 子会话 abort 确认收敛（六环节）

- **根因（file:line）**：六环节链路
  `AgentChat.tsx:439-462` → `sessionStreamIpc.ts:68-81` → `EurekaAgentService.ts:3107-3129` → `ChildSessionCoordinator.ts:166-223` → `u0_http_bridge.py:1324-1355` → `u0_kernel_adapter.py:488-502`（→ 内核 `handlers/session.ts:232-235` + `run-state.ts:77-86`）。四缺陷：
  ① **id 错配透传**〔**R1 更正（2026-10-05）**：现状已**失败关闭**（FI-1 绿）——本条降级为回归钉定项，非修复项〕——原文保真：「`resolveGovernanceChildId`（`EurekaAgentService.ts:3080-3100`）解析不到时 `return childSessionId`（`:3098-3099`）」；
  ② **`ok` 过窄**——`ok = status.state === 'failed'`（`sessionStreamIpc.ts:77`）漏 `human_aborted`；
  ③ **核无树级递归**——`handlers/session.ts:232-235` 只 `promptSvc.cancel(sessionID)`；`run-state.ts:77-86` 只 cancel 目标 session；
  ④ **background 通道分叉**——`task.ts:337-338` 走 `cancel + background.cancel` 双通道。
  历史：`20260829_…实证.md` F-A（id 错配）/ F-D（unknown 毒化 + `{ok:false}` 静默）。
- **可独立验证判据**：
  1. **六环节分段表**（R1 产物）：每段判 `accepted` / `unknown` / `失败`，且 S6 核端真值独立采集（核端 busy 查询），不采信 HTTP 200（20260828/20260829 教训：`u0_http_bridge.py:1324-1355` 注释即「HTTP 200 不是证据」）。
  2. **P3 id 不出错配**：注入 FI-1 → S3 必须**失败关闭**（不向桥/核传核不认识的 id）。
  3. **P4 `ok` 覆盖 human_aborted**：构造 human_aborted 结算 → IPC `ok` 必须为 `true`（红先：现状 pending 待 R1 实测口径）。
  4. **P5 树级递归口径**：FI-5 → 子/孙核端 idle；若受内核零改动不可达，则**显式登记**「内核单 session abort 无树级递归；宿主补偿方式 = ___（待定）」。
  5. **P6 background 一致**：FI-4 → background 子会话取消与前台**同一确认语义**。
- **红先证路径**：FI-1（id 透传）、FI-2（不可达 → unknown 可重试）、FI-4（background）、FI-5（树级）。
- **闭环判据**：P2~P6 成立（§五）；**人类可见面**（UI 无滞留「停止中」、双面一致）待 F16（GAP-1/2）。
- **易翻车点**：
  - ① **HTTP 200 当证据**——`u0_http_bridge.py:1324-1355` 明确「HTTP 200 一律不算证据」，必须轮询 busy→idle；
  - ② **双层轮询叠加**：桥内 `u0_http_bridge.py:1337-1340`（10×0.2s）与协调器 `ChildSessionCoordinator.ts:196`（10×200ms）叠加，时序混淆可能导致误判；
  - ③ **假停 vs 真停**：桥 `settle_submission_human_aborted` 结算事务 ≠ 核真停（历史 F-B 假闭合教训）——须**分别**验证「核端 idle」与「事务 human_aborted」两层；
  - ④ **unknown 毒化**（历史 F-D）：`ChildSessionCoordinator.ts:186-190` 已允许 unknown 重试，但须复核 isTerminal 短路不复发；
  - ⑤ **background 通道**（`task.ts:337-338`）与前台确认语义不同——勿以「同一入口」假设同一行为。
- **F16 标注**：人类可见面 = GAP-1/2/4，**当前不可判定**。

### E3 — 治理族能力矩阵全平齐（原 task 工具暴露策略 · 2026-10-05 人类裁决深化）

- **裁决（2026-10-05 人类批准）**：**全平齐**——三族 subagent 与主线程/普通 subagent 能力平齐（read/write/edit/delete/bash/网络/嵌套委派全开，**无任何信任性削减**）；嵌套深度有效无限。差异仅三个 **additions**：Geass→`public/**` 写独占（含 `sandbox/public` 草稿区）、Homura→`.anchors/**` 写独占、GN-004→审查身份与方法论（身份层）。**依据** = 人类显式裁决 + 理论核查（黑圣杯 `07_eukaryon_extensions.tex:27-30` 命题「不应约束子 Agent 的任何能力和深度；约束应施加在模型底层行为 / 治理层对产出的接收与验证 / 规划层对子任务的抽象与闭合判据」+ `02_answers.tex:140` 决策框架「不约束子Agent的推理深度和工具」）；核查全文 = `evidence/e3_theory_check.md`；终版矩阵 = `evidence/e3_matrix_decision.md`；变更档 = `.trae/documents/20261005_模块0_F20E3治理族能力平齐裁决.md`。
- **全体共守红线**（对全部角色一致，**非三族限制**）：`public/**`/`.anchors/**` 非属主写+删 deny；`sandbox/public/**` 非 Geass 写+删 deny。
- **`[V]` 闭合状态**：人类半边 = **已闭合（2026-10-05 明确批准）**；GN-004 独立审查半边 = 随 CP-F20-2 执行（不得免）。
- **落地五落点**（写面见 §十）：
  1. **声明层**（`a3_declaration.py`）：Homura/Geass +`run` 声明；GN-004 write 平齐化（去 `write * deny` 兜底、保 sandbox 显式）；`* run sandbox/**` 拦截收窄至 `sandbox/public/**`（sandbox 是允许区）；run 词法拦截为属主留例外（Geass 的 public 校验脚本 / Homura 的 .anchors 核对 / GN-004 的 sandbox 脚手架运行不被误伤）；受保护路径 delete 纳入红线。
  2. **编译器**（`madoka_compiler.py`）：`*` 兜底规则分发覆盖**全部活跃 agent**（补 `general`/`explore` 红线缺口）。
  3. **提示词**（`OpenCodeKernelManager.ts` 硬编码）：三族**能力性条款**移除（「不执行 bash」「不拉起其他代理」「不访问网络」等）；**身份/方法论条款保留**（EC-7 前置、三档裁决、五诊断、U2 下发纪律、三值纪律等）。**注意：配置里的 prompt 会被宿主同步覆盖——必须改硬编码源。**
  4. **配置**（`C:/Users/jopsa/.config/opencode/opencode.json`）：六类型（`eureka`/`general`/`explore`/`GN-004`/`Geass`/`Homura`）显式 `task:{"*":"allow"}`；`subagent_depth` 定格 `1000000`（语义 = 失控递归保险丝，非策略限制）；`.opencode/opencode.json` 脚手架双源（GN-004 prompt=GN-004.md + task:allow）按 `GET /config` 实测有效合并值后处置（防分裂脑）。
  5. **验证**（批 2 三层对账）：声明层单测快照 → 编译产物断言 → **运行探针矩阵**（每角色 run/write/delete 尝试 + `GET /config` 有效配置直读 + bash 匹配语义标定〔词法 vs 前缀〕）；显式调用 `popper-sword-coding`；红先证（先跑现状出红 → 落地后绿）。
- **残余风险登记（非能力帽）**：GN-004 全能力后可修改被审物 → 保护位在**接收/审计层**（U1 事件日志 / 核日志 / 指纹与三方对账；深嵌套血缘依赖 E1/E2 修复）；成本/失控 → 平台侧（F15 调度器/预算/可观测），**不预造权限帽**。
- **取代与更正**：取代 `20260923_模块0_嵌套委派永久启用配置.md` 的 `ask`/硬编码 deny 口径；更正登记 = question 中「判断不可外包」框架（理论无依据，已撤回，见 `e3_theory_check.md` §二）。
- **易翻车点**：
  - ① **blanket-deny 是「无规则即注入 deny」**——「未配置规则」≠「设计禁止」，必须显式声明（保留原陷阱）；
  - ② **声明层-核侧语义不对称**：U3 组内 `deny>ask>allow` 取最高 vs 核 `findLast` 末条命中者胜——改声明后以**核侧实际求值**（探针）为准对账（GN-004 已知不对称，其余同法）；
  - ③ **bash 匹配语义未标定**（词法 vs 前缀）——批 2 先标定再判读；
  - ④ **双源配置**（全局 vs `.opencode` 脚手架）——有效值一律以 `GET /config` 为准；
  - ⑤ 提示词修改落点 = `OpenCodeKernelManager.ts` 硬编码（配置侧改动会被同步覆盖）。
- **F16 标注**：无硬依赖（工具面/权限面）。

---

## 五、判据形态

```yaml
P1_主中止必级联: 主 abort ⇒ 其全部子会话被 abort（含无委派块者、主 idle 场景）
P2_子中止真达内核: 子 abort 请求真达核 /session/:id/abort 且核端 idle（无静默假停；HTTP 200 不算证据）
P3_id不错配: Cherry id → 核 ses id 解析失败不得原样透传（显式失败关闭）
P4_ok覆盖human_aborted: ok 判定覆盖 human_aborted（非仅 state === 'failed'）
P5_树级递归有口径: 内核单 session abort 的树级语义有明确口径（宿主补偿或显式登记，内核零改动）
P6_background通道一致: background 子代理取消与前台收敛到同一确认语义
P7_能力面平齐可解释: 每 role/authority 的工具面（task/run/write/delete/网络）与「全平齐 + 三个 additions + 全体共守红线」一致，且「声明层 → 编译产物 → 运行行为」三层对账通过（`GET /config` 直读 + 探针矩阵）
```

### 5.1 P1'/P2' 人类可见面判据（2026-10-05 二次规划重写；**2026-10-06 人类裁定升级 P1'→v2**；**2026-10-07 人类裁定升级 P1'→v3 终稿**——F16 手法承载，替代原「待 F16」占位）

> 全部人类可见面判据强制走 **F16-E4-1 四步闸门**（I7 器械自检前置 → 效度〔断言输入 ∩ 呈现面变量集，负载代理不得单独收口〕→ I9 覆盖矩阵〔人类真实格命中〕→ 一致性〔机测 vs 人类操作模拟同窗对账〕）；每条登记 `criterion_ref` 四元组。
> **裁定记录（2026-10-06 夜，人类）**：批 4 修正探针复跑判 **P1' = 红**——委派区组头「N 运行中」计数 **12.329s** 才归零（strict 口径；spec 字面子集 0.741s 被裁为不足以判绿）；判定 **「太长绝对 = bug」**；**1~2s 延迟可接受**；深嵌套/多 subagent 允许「正在整体终止集群 / 终止命令传递中」文案。⇒ 追加批 **F20-B6** 攻坚（进度见 §十四）；**P2' = 绿**（G4 首次成立，2026-10-06）。
> **裁定记录（2026-10-07，人类；随协同 MD §10.5）**：**P1' 判据口径终稿 = 完整口径采纳**（a~d 四要素，见下方 v3 终稿；**停留下限判初值 5s**，上限随 B6-3 实测标定、算式记变更档）；**主进程装载窗口 = 授权主线程受控重启**（B6-2 代码完成时执行一次 + 环境验证）。Q1/Q3/Q4 两线共识确认（协同 MD §十一：Q1=A 不新增枚举 / Q3=B 分相 / Q4=分层预留）——**呈人类定稿（呈报中）**，本节不写成已终裁。

```yaml
〔原文保真·v2〕P1'_级联人类可见收敛（v2·2026-10-06 人类裁定升级；历史原文保留，现行判据 = 下方 v3 终稿）:
  判据: 终止点击后 **≤2s 内不得再显示运行态**——须为「终止中（半终止态）」或终态呈现；终态收敛 ≤ 合理窗（**C 方向目标 ≈2s；最终值随跨支线架构协同 MD 定**——`.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`）；全部呈现经送显帧证明已上屏
  手法: 终止 marker 注入（performance.now + elementtiming 属性）→ element-timing paint 证据 → 送显帧轴（Display::DrawAndSwap）首个 ≥ t_paint 帧存在（F16-E3-1 口径 v1）；滞留检测 = strict 口径（DOM 运行态文本 `[1-9][0-9]* 运行中` 命中数 == 0）且该 DOM 状态已上屏；「终止中（半终止态）」为合法中间呈现（v2 新增）
  criterion_ref: {coordinates: [委派区/状态条, 终止点击, 多subagent并发深度≥2, 单实例], human_real_cell: 命中（pw 终止路径承载）, validity.vars: [送显帧序列, marker element-timing, 感知窗 coverage], consistency: r1_abort_replay 同窗对账}
  I7前置: DOM 锚点命中>0 ∧ 送显帧>0 ∧ paint 条目>0 ∧ 时钟桥一致（<20ms）
  〔原文保真·v1 判据〕: 「终止点击后，主视图全部子会话条目（委派区+消息流委派块+运行状态条）的「停止中/正在委派」滞留呈现，在 2s 感知窗内收敛为终态呈现，且该收敛经送显帧证明已上屏」——v1 字面未含「半终止态（终止中）」选项与「运行态不得再显示」双口径，由 2026-10-06 裁定升级为 v2
P1'_级联人类可见收敛（v3 终稿·2026-10-07 人类裁定「完整口径采纳」；现行判据）:
  a_感知达标: 「终止中」（半终止态）呈现上屏 **≤300ms**——机判锚 `[data-delegation-stopping]` / `[data-subagent-stopping]` 命中 >0 且经送显帧证明已上屏（文案在场 = C1 感知达标线）
  b_收敛达标: 终态「N 运行中」归零 **≤2s**（**C2 达标线**；**C1 观测线 ≤3s 呈报实测值**）——组头/块**双计数器口径**（running==0 ∧ stopping==0 ∧ 块全终态；协同 MD §10.2-3）
  c_滞留口径: 「终止中」停留在场**不计滞留**（半终止态是正确呈现，非滞留）
  d_停留下限判: stopping/intent 在场且块零终态进展 **>5s（初值）⇒ 判红/告警**（反向护栏，防「正确呈现」粉饰真滞留、12.3s 类问题换形态复发；上限随 B6-3 实测标定、算式记变更档）
  criterion_ref: {coordinates: [委派区/状态条, 终止点击, 多subagent并发深度≥2, 单实例], human_real_cell: 命中（pw 终止路径承载）, validity.vars: [送显帧序列, marker element-timing, 感知窗 coverage, stopping 停留时长], consistency: r1_abort_replay 同窗对账}
  I7前置: DOM 锚点命中>0 ∧ 送显帧>0 ∧ paint 条目>0 ∧ 时钟桥一致（<20ms）（沿用 v2 口径）
P2'_双面收敛一致:
  判据: 同一次终止后，主视图（委派区）与子视图（子会话视图头部/状态）呈现同一终态；双面更新均经送显帧证明上屏；机测（核端 busy→idle + 事务 human_aborted）与人类所见一致
  手法: 主/子双视图各挂 marker + 状态文本终态断言；一致性 = F16-E4-1 第④步（M(C) vs H(C) 同窗对账，双定值不一致 ⇒ 当前不可判定，不得二选一采信）
  criterion_ref: {coordinates: [主视图+子视图双面, 终止点击+子视图进出, 并发深度≥2, 单实例], human_real_cell: 命中（pw 子视图进出脚本承载）, validity.vars: [送显帧序列, element-timing, 状态文本终态], consistency: 双面同窗对账}
J_渲染类经F16:
  P1'/P2' 即 F16 复核后的判据形态；四步闸门任一步不过 ⇒ 该项「当前不可判定」，不得机测顶替
```

---

## 六、首轮可执行起点（R1）与推进协议

- **R1**：见 §一.3（六环节分段表 + 每段真值 + 五注入点红先证清单）。
- **推进协议（渐进深化，防「一步到位冲动」）**：
  1. **每轮 = 一次可独立验证的刺探/对账**，产出实体证据（分段表 / 红绿对照 / 日志）；
  2. **每轮结束落 note**（做到哪/为什么/未闭合项/接续入口）+ 本 spec 增量更新；
  3. **未闭合项显式登记**，不伪装闭合；「当前不可判定」为合法状态，不得偷换为「默认完成」；
  4. **不得在 R1 就对人类可见面下结论**（须等 F16）。

---

## 七、串并行策略（支线内）

```
R1（停止链路对账 + 故障注入，串行起点，须先做）
 │
 ├─[P]──── A 组：非 F16 依赖部分（可先做，与 F16 无关）
 │           ├ E3 Task3（治理族能力矩阵全平齐——人类 [V] 已裁〔2026-10-05〕，落地 + 三层对账）
 │           └ E1/E2 的核侧/主进程侧真值（分段表 / id / ok / 树级 / background）
 │
 └────── B 组：F16 就绪后二次深化（**已解除阻塞**：F16 于 2026-10-05 闭合，判据已升级为 §5.1 P1'/P2'）
             ├ E1/E2 人类可见收敛判据（GAP-1/2/4 → P1'/P2' 验证）
             ├ R1 复现脚本 = playwright 点击模拟（GAP-3 闭合路径，见 §一.3）
             └ CP-F20-3 控制面跃迁判据（送显帧证明 UI 收敛，见 §八）
```

- **串行链（A 组内）**：`E3` 与 `E1/E2 核侧` 属**不同写面**可 `[P]` 并行；`E1 → E2`（E2 的确认链路依赖 E1 先定「级联面 = 会话树全集」）。
- **`[P]` 组**：
  - **P-1**：`E3 能力矩阵全平齐` ∥ `E1/E2 停止链路（核侧/主进程侧）`（写面：模块3 声明层+编译器 / `OpenCodeKernelManager` / 核配置 vs 渲染+`EurekaAgentService`/`ChildSessionCoordinator`/桥）。
- **非 F16 依赖部分（A 组）**：E3 全部；E1/E2 的分段表、id 错配、`ok`、树级递归核端 busy 观测、background 取消通道。
- **F16 就绪后二次深化（B 组）**：见 §八。**〔2026-10-05 复核〕** B 组阻塞已解除；**活测 run 串行约束**：R1 与 B 组全部活测共享 CDP 9333 单点观测面，须持 `cdp_run.lock`（F16-E2-6 协议），文件级不相交的**代码改动**仍可并行。
- **同文件冲突**：F20 与 F18/F19 可能同触渲染层（`AgentChat.tsx` / `AgentSessionInputbar.tsx`），由人类在并发指挥时**按文件级串行**（参照 f14 §6.4）。
- **人类多环境并发**：允许本支线独立 run；F20 与 F17/F18/F19/F21 文件不相交处全并行。

---

## 八、Checkpoint 设计（含跃迁/闭环语义与回退）

| CP | 名称 | 类型 | 判据 | 回退 |
|---|---|---|---|---|
| **CP-F20-0** | 支线启动 | 基线 | 主控批准 + 本支线改前基线快照（SHA256）落 note | 本支线启动点 |
| **CP-F20-1** | 停止链路全链路对账闭合 | 闭环 | R1 分段表六段真值齐 + FI-1/2/4/5 红绿 + P3/P4/P5/P6 机测成立（**不含人类可见面**） | CP-F20-0 |
| **CP-F20-2** | **能力矩阵全平齐闭合** | 闭环 | 人类裁决 2026-10-05 已闭合（留痕）；四落点落地（声明层/编译器/提示词/配置）+ P7 三层对账通过（声明→编译产物→运行探针）+ GN-004 独立审查 | CP-F20-0（E3 独立） |
| **CP-F20-3** | **控制面跃迁：多 subagent 并发下终止即停且主/子双面收敛一致** | **跃迁点** | **F16 已就绪（2026-10-05）⇒ 判据升级生效；〔2026-10-07〕G1 口径同步 §5.1 P1' v3 终稿**：送显帧真值证明 UI 已收敛（§5.1 P1' v3：a 感知 ≤300ms / b「N 运行中」归零 ≤2s〔C2 达标线〕/ c「终止中」不计滞留 / d 停留下限判 5s 初值）+ 核端全子会话 idle + 事务全 human_aborted + 主/子双面一致（§5.1 P2'）；四步闸门逐格核验 | CP-F20-1 |
| **CP-F20-4** | 收口 | 闭环 | P1~P7 全通过（渲染类经 F16 复核）+ GN-004 + 主控登记 | CP-F20-3 |

> **跃迁语义（CP-F20-3）**：这是一次**控制面跃迁**——从「部分级联 / 部分确认 / 人类不可见」跃迁到「全级联 / 全确认 / 人类可见收敛」。不是打勾，而是有「当前手法 → 更高阶手法」的可验证跨越：核端真值（CP-F20-1 已立）**叠加**F16 送显帧真值（人类所见）双面一致。
> **CP-F20-3 判据已升级生效**（2026-10-05 二次规划；F16 已就绪 ⇒ 原「F16 就绪前一律『当前不可判定』」冻结解除）；四步闸门任一格不过仍回「当前不可判定」。
> **CP-F20-3 终波复跑结果（2026-10-06）**：四要件 **3/4**——**G2/G3/G4 绿**（G4 = P2' 首次成立：子视图「已中止」徽章 + 三面上屏证明 ok）、**G1 红**（委派区「3 运行中」**12.329s** 才归零，>2s 感知窗；人类裁定 P1' 判红）；判定 = **跃迁未达**；G1 归追加批 **F20-B6** 攻坚（见 §十四）。
> **CP-F20-3 判据 v3 同步（2026-10-07）**：G1 口径引用 §5.1 P1' v3 终稿（a~d 四要素 + MB-2 双计数器 + 停留下限判 5s 初值）；〔原文保真·v2 口径〕原 CP 行判据文字「终止 marker 后 2s 感知窗内滞留『停止中/正在委派』命中数==0 且已上屏（§5.1 P1'）」保留于此。

---

## 九、依赖与二次规划

- **前置（硬）**：F16（人类可见收敛判据 / 点击模拟 / 机测可信度判据的验证前置），见 §一.1。
- **二次规划触发条件**：F16 就绪（E1/E3/E4 通过 + 手法写回工艺锚点族 + rules-8）⇒ 触发 §一.2 动作，重写 GAP-1/2/3/4 与 CP-F20-3。
- **待补清单**：§一.2 GAP 表（GAP-1~4）。
- **与 F17/F18/F19/F21**：文件级不相交时可并行；同文件（渲染层）按文件级串行。
- **内部依赖**：`E1 → E2`；`E3` 独立 `[P]`。

---

## 十、边界与写面

- **写面**：`cherry-studio-v1.9/src/main/services/agents/**`、`cherry-studio-v1.9/src/renderer/src/**`、`modules/模块0_核适配层/**`；**E3 扩展写面**（CP-F20-0b 快照 = `evidence/cp0b_writesurface_extension_sha256.json`）：`modules/模块3_控制面闸门/{a3_declaration.py,madoka_compiler.py}`（声明层与编译分发）、`C:/Users/jopsa/.config/opencode/opencode.json`（核配置）、`.opencode/opencode.json`（脚手架双源处置）；E3 提示词落点 = `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（已在 CP-F20-0 快照）。
- **内核 `opencode/**` 基线零改动**：现状 #5/#8 不得改内核源码；改走宿主侧补偿或显式登记。
- **`public/**` 零擅动**：本支线零契约改动；若意外触契约须 **s0601 + 人类授权**（`[V]`）。
- **渲染类判据必须经 F16 复核**；F16 未就绪一律「当前不可判定」。
- 机械活测统一使用 `d:/eureka_agent/deepseekapi.md`。

---

## 十一、风险与降级

| 风险 | 缓解 |
|---|---|
| 改级联/终止语义引入回归（既有停止确认闭环测试） | 红先证 + 回归既有停止确认套件（`20260829` 修复档的 F-A/F-D 用例） |
| 内核基线零改动下树级递归无法根治 | 宿主侧补偿或**显式登记**「当前不可判定」，不伪装闭合 |
| 全平齐后治理族能力面扩大（GN-004 可写被审物；深嵌套血缘登记脆弱 R1-F1）+ 成本/失控 | 保护位在**接收/审计层**（U1/核日志/指纹/三方对账；血缘修复 = E1/E2）；成本 = 平台侧（F15 调度器/预算），**不设能力帽**（人类 2026-10-05 裁决 + 理论） |
| 渲染层日志不落盘 ⇒ 停止行为事后不可考（`20260828` 教训） | 主进程侧落盘观测面；活测经 F16 |
| 人类可见面未证却宣告闭合（E51 教训） | §五 J + §八 CP-F20-3 标「当前不可判定」；机测不得单独顶替 |
| 一步到位冲动（违反渐进深化） | §六 推进协议；每轮须落 note + spec 增量 |

**降级路径**：
- F16 长期未就绪 ⇒ A 组（非 F16 依赖部分）先行闭合，B 组与 CP-F20-3 显式标「阻塞（依赖 F16）」，作为未闭合项在交付前显式列出。
- 内核零改动下 P5（树级递归）不可达 ⇒ 显式登记为「设计禁止/宿主补偿口径」，**不算闭合失败但须人类知悉**。

---

## 十二、验收与闭合

- **判据**：P1~P7 逐条通过（P7 含「声明层→编译产物→运行行为」三层对账）；**渲染类判据经 F16 复核**（J）。
- **红线**：内核 `opencode/**` 零改动、`public/**` 零擅动；未以机测单独结论替代人类可见验证；未把「当前不可判定」偷换为「默认完成」。
- **闭环判据（支线终态）**：E1+E2+E3 判据全通过 + CP-F20-3 控制面跃迁成立（经 F16）+ GN-004 独立审查 + 主控登记。
- **失败回退点**：`CP-F20-0`（支线启动点）；分支内各 CP 见 §八。

---

## 十三、交接状态（三段）

- **(1) 工程过程**：主控 S4.5 立项 → 六路代码只读深挖 → 首版 spec → 深化（依赖 F16 + 二次规划协议 + 首轮起点 R1）→ 批 1~4（代码相 + 终波活测 + P2' 修复）→ 追加批 F20-B6（B6-1~B6-5）→ Task 7（C2 独立批）→ 运行态修复批 1~4。
- **(2) 交接状态**：**F20 = 已闭合（2026-10-10 人类批准闭合〔含协同〕）**；G1 = 条件绿（主修复 = C′〔桥，F21〕）；残余 → note §7.39/§7.40。
- **(3) 最终结果**：R1 证据三件 + E3 裁决案 + 批 2/3 变更档 + CP-F20-0b 快照 + GN-004 CP-F20-2 报告 + 终波活测证据 + B6 全链（B6-1 定位 / C1 半终止态 / C2 终态帧 / 三态框架）+ 批 4 P2' 修复档；零契约改动、内核零改动。
- **三段全文（逐字；含 2026-10-07 前态）** → 归档 13 §A4。

---

## 十四、追加批 F20-B6 与跨支线协同（2026-10-06 夜 / 2026-10-07；已收口）

- **结论**：B6-1 深度定位（根因 = 15s 反查冷却窗拦委派块收口链）→ B6-2 方向 C（事件驱动终止传播）分相 C1（立即）/ C2（独立批）→ B6-3 复跑 → B6-4 三态框架 → B6-5 收口；跨支线协同（F20×F19 终止语义协同 MD + 桥 episode）已收束；人类 2026-10-10 批准闭合（含协同）。
- **全文（14.1 开启依据 / 14.2 B6 任务分解与进展 / 14.3 F19 叫停与跨支线协同 / 14.4 B6 工程规划定稿）** → 归档 13 §A5。
