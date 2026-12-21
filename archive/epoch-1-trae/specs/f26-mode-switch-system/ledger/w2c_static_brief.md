# W2-C · f26 契约/语义分离 + 品牌清点 · 静态实施/材料 brief

> **角色**：W2-C（f26 契约/语义分离 + 品牌清点组 lead）。**本波 = 静态实现/材料，不跑 live、不起 dev、不改 `public/`、不改 `current-note`、不改用户 `DECISION_SHEET`。**
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md`（313 行）/`topology.md`（451 行）/`tasks.md`（281 行）/`checklist.md`（399 行）+ 同目录 `note.md`（567 行）；另读 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_03_alignment}.md`、`s5-finalization/ledger/branch_gap_audit.md`、`f25/ledger/w1a_semantic_freeze.md`、`f26/ledger/s_c2_package.md`、f26 现有代码/契约、`test_reports/f26/wp7_capability/*`、`test_reports/mdlt_v2_20261104/f25f26_rerun/*`。
> **task_id**：主线程内联执行（**未拉叶**，单线程；能单线程则不做空壳层）。若后续拉叶，由拉起方从 task 工具结果回填。
> **非声明**：本 brief **不宣称** f26 / C5 / C1–C9 / V3 / Q1–Q15 闭合；**不把计划写成通过**；三值以四锚 + 原始证据为准，冲突时以 `test_reports/f26/**` 原文为准。

---

## 〇、首屏结论（逐项状态）

| 项 | 状态 | 产物 / 证据 |
|---|---|---|
| **Q1** 四表面语义分离 | **s0601 包已备 / 未提交 / public 零改动** | `ledger/s0601_q1_semantic_separation.md`（U7 schema/pyi/presets + U1 + U3 + prompt diff/验收） |
| **Q2/Q8** C5 全能力 + WP7 30 项 | **C5 文本替换草案已给；WP7 30 项逐项 owner 表已给；均未实现/未验证** | 本文件 §二 |
| **Q5a** 品牌清点 | **可感知残留 ≠ 0（10 实例/4 类），逐条登记；代码面 best-effort 登记** | `ledger/w2c_brand_inventory.md` |
| **Q5b** 载波/接口只读校验 | **静态 PASS（零差异）** | 同品牌清点 §五 |
| **Q6** 删除空目录 | **已删除 + 留痕** | `.trae/documents/20261108_模块0_f26空目录删除与W2C静态包.md` |
| **Q7a** 共同意图 | **命中 Q10 + DECISION_ALIGNMENT §九 → 沿用，不另立** | 本文件 §三 |
| **Q7b** 坐签① | **未满足（C1–C9/T3 未全过）；不先挂账** | 本文件 §三 |
| **Q9** 2 快照随 V3=A 关闭 | **登记；人类 Cherry 操作；实体字节不变；本波不执行** | 本文件 §三 |
| **Q10** 分段/整体呈签 | **呈签口径已写（整体优先；分段仅当更利进度；局部不得称已签收）** | 本文件 §三 |
| **Q11** 叶测≠组级闭合 | **保持组级未闭（WP4/C6/CP2）** | 本文件 §三 |
| **Q12** C4 口径 A 追认 | **以人类 Q12=A 为裁决引用，补留痕；C4 维持条件闭合** | 本文件 §三 |
| **Q13** provider 链路 | **证据在案（根 key 存在 + preflight 未判/未配 chat provider → 401）；重测前置已给** | 本文件 §四 |
| **Q14** auto_continue 接线 | **接线设计 + 双通道/红队设计已给；未实现/未跑** | 本文件 §五 |
| **Q15** 损坏段重写 | **live current-note 已净化，536-542 段不存在；不臆造；给验证与替换模板** | 本文件 §三 |
| **public 直写** | **无**（Q1 只出 s0601 包） | — |

---

## 一、Q1 · 四表面语义分离（摘要；详包见 `s0601_q1_semantic_separation.md`）

**人类语义（冻结）**：治理在岗 ≠ 人类批准；疯狂档 = 人类**预授权**，语义上**不等于**人类批准。

**设计**：两个正交维度——`review_court_active`（治理在岗，三档恒 true）与 `decision_source`（`human_approved` / `preauthorized`）+ `human_approval_required`（bool）。

| 档 | review_court_active | decision_source | human_approval_required |
|---|---|---|---|
| 常规档（贤者） | true | human_approved | true |
| 指挥档 | true | human_approved | true |
| 狂奔档（疯狂） | true | **preauthorized** | **false** |

**四表面 diff/验收**（详见包 §二/§四）：

| 表面 | 改动 | 验收（可机判） |
|---|---|---|
| ① U7 schema/pyi/presets | schema 1.1.0→1.2.0 / pyi 1.1.0→1.2.0 / presets 1.0.0→1.1.0；新增两可选字段 + 三档取值 + `is_human_approval_required(mode_name)` 访问器 | A1/A2/A3（指挥 human_approved+true；疯狂 preauthorized+false+review true；缺字段归一） |
| ② U1 事件 | **方案 A（推荐）**：不改 U1 schema，沿用 `source=规则引擎` + `rationale` 前缀 `【疯狂档预授权】`；**方案 B（可选）**：U1 schema 1.1.0→1.2.0 加可选 `decision_source` | B1/B2（疯狂 source≠人类裁决 + 前缀；指挥人类批准 source=人类裁决） |
| ③ U3 策略 | `U3StrategyView` 加 `decision_source`/`human_approval_required` + `is_human_approval_required()`；`madoka_orchestrator.is_human_review_required` 改为**消费策略字段**（回落档名兼容） | C1/C2（疯狂 False / 指挥 True；编排消费策略） |
| ④ prompt | 指挥段加「决策来源 = 人类批准」；疯狂段加「预授权（≠人类批准）」+ 禁止误表述句 | D1（两段含/不含指定句） |
| 全局 | 检索无「预授权…人类批准」正向等同（排除否定式） | E1 |

**现状证据**（只读）：
- `u0_governance_consumer.py` L1735-1766：`actor=madness_preauthorized`、`_decision_source_for_actor()` → `规则引擎`、rationale 前缀 `【疯狂档预授权】`（**未冒充人类裁决**）。
- `madoka_orchestrator.py` L44-46/L272-300：`MADNESS_MODE_NAME="狂奔档"`；`is_human_review_required` 对狂奔档恒 False（**硬编码档名**，本包改为消费策略）。
- `u7_mode_runtime.py`：`U3StrategyView` 5 字段；`is_auto_continue_enabled` / `is_review_court_active`；**无** `is_human_approval_required`。

**s0601 元数据**：MINOR；影响 f26 WP1/WP2/WP9 + f28 WP1 + U3 编排；public 四文件由 **Geass + 人类**落盘；W2-C **不写 public**。
**待 token / 待裁**：s0601 批准（Geass/人类）；U1 方案 A/B 二选一（建议 A）；U3 代码改动属 f26 TK-2 区段（W4 实现）。

---

## 二、Q2 / Q8 · C5 按全能力 + WP7 30 项逐项 owner

### 2.1 C5 判据文本替换（草案，待主线程/人类定稿；本轮不改 spec 正文）

**现行**：`关(chat)=原生 chatbox（eureka 独有能力面不可达）；开(eureka)=启动演出 + eureka 满血；切换上下文保持。`

**替换（全能力口径）**：

> `关(chat)=原生 chatbox = 关 Madoka = 一切 eureka 特有面关掉`：eureka 特有 UI 按钮/入口、内部运行机制（治理派发、自压缩、委派/集群、U6 信号、IDE 面板、黑盒、多开等）、agent 核能力（agent.eureka 注册、三族注册、madoka 权限编译、U0 桥治理通路、eureka system prompt 等）在 chat 态均**不可达/不生效**；开(eureka)=全部恢复 + 启动演出 + 上下文保持。判据按 **WP7 43 项清单（spec §〇.2）逐项双向覆盖**（清单↔门控点无遗漏/无多余），**不得只做用户可见面**。

> **张力登记（f35-D5）**：chatbox 保留「输出完成/异常」两音 = **基础反馈**，不算 eureka 特有音景；与 Q8「关=纯 chatbox」以「基础反馈 vs eureka 专有」划界。

### 2.2 WP7 30 项逐项计划 / owner（open 列表，`madoka_manifest.json` v1.0.0）

> 全部 30 项目前 `gate_point=MISSING`（引擎在 chat 态仍全量存在，无显隐门控）。**gate owner 统一 = f26 WP7**；协作 owner 按层分配。验收统一为「chat 态不可达/不生效 + eureka 态恢复 + 清单↔门控双向覆盖」；通道 B 须 CDP 遍历。**本波不实现、不跑。**

| # | id | layer/kind | 计划门控点（chat 态关闭 / eureka 态恢复） | 协作 owner | 验收 |
|---:|---|---|---|---|---|
| 1 | eureka-agent-routing | main/registration | `SessionMessageService` eureka 路由分支仅在 madoka on 生效；off 走 chat | f28 | chat 不路由 eureka |
| 2 | eureka-agent-service | main/process | `EurekaAgentService` 仅 eureka 态构造/使用 | f28 | off 不访桥 |
| 3 | kernel-agent-config | kernel/registration | `OpenCodeKernelManager` 注入 `agent.eureka` 仅 madoka on | f29/f28 | off `/config` 无 agent.eureka |
| 4 | kernel-ensureready | main/process | `kernel.ensureReady()` 仅 eureka engage 链 | f29 | chat 不 ensure |
| 5 | geass-registration | kernel/registration | 三族注册（Geass）受 madoka 门控 | f28 | off 无 Geass |
| 6 | homura-registration | kernel/registration | 三族注册（Homura）受门控 | f28 | off 无 Homura |
| 7 | gn004-registration | kernel/registration | 三族注册（GN-004）受门控 | f28 | off 无 GN-004 |
| 8 | madoka-permission-compile | kernel/permission | `madoka_compiler` 权限编译仅 madoka on | f28 | off 纯 chat 权限 |
| 9 | a3-boundary | main/permission | `a3Boundary` 仅 eureka 路径 | f28 | off 无 A3 |
| 10 | u0-bridge-spawn | bridge/process | U0 桥 spawn 仅 madoka on（或桥在但治理端点惰性） | f28/f29 | off 无治理桥 |
| 11 | bridge-checkpoint-prompt | bridge/prompt | checkpoint 提示段不注入 | f28 | off 无 checkpoint 段 |
| 12 | u6-signal-gateway | main/registration | U6 信号网关惰性 | f28 | off 无 U6 |
| 13 | ide-capability | main/process | IDE panel 桥门控 | f27/f29 | off 无 IDE |
| 14 | blackbox-capability | main/process | blackbox 编排关闭 | f9/f29 | off 无黑盒 |
| 15 | multi-instance | main/process | 多开实例能力关闭 | f29 | off 无多开 |
| 16 | delegation-forest | main/process | 子会话委派森林关闭 | f27/f14 | off 无委派树 |
| 17 | eureka-system-prompt | main/prompt | `agent.eureka.prompt` 不注入 | f26 WP3/WP9 | off 纯 chat prompt |
| 18 | homura-prompt | main/prompt | Homura prompt 不注入 | f28 | off 无 Homura prompt |
| 19 | gn004-prompt | main/prompt | GN-004 prompt 不注入 | f28 | off 无 GN-004 prompt |
| 20 | geass-prompt | main/prompt | Geass prompt 不注入 | f28 | off 无 Geass prompt |
| 21 | self-compaction-discipline | main/prompt | 自压缩纪律段不注入 | f26 WP3 | off 无压缩段 |
| 22 | command-mode-discipline | main/prompt | 指挥纪律段不注入 | f26 WP9 | off 无指挥段 |
| 23 | cwd-anchor | main/process | cwd 锚定仅 eureka | f29 | off 不锚定 |
| 24 | empty-model-exemption | renderer/dom | AgentModal eureka 空 model 选项隐藏 | f26 WP5/f29 | off 不见 |
| 25 | topic-position-left | renderer/dom | eureka 会话栏约定不生效 | f29 | off 默认 |
| 26 | u6-signal-part | main/registration | U6 part 类型不注册 | f28 | off 无 part |
| 27 | kernel-mirror-session | main/registration | 核镜像会话登记门控 | f27/f14 | off 不登记 |
| 28 | bridge-watchdog | bridge/process | 桥看护仅在桥 spawn 时 | f29 | off 无看护 |
| 29 | dev-only-entry | renderer/dom | dev-only 入口隐藏 | f29 | off 不见 |
| 30 | self-iteration-instance | main/process | 自迭代实例关闭 | f29 | off 无实例 |

> **完成定义**：30 项每项 `gate_point ≠ MISSING`（双向覆盖）+ chat 态 CDP 遍历不可达 + eureka 态恢复；**叶测过 ≠ 组级闭合（Q11）**。当前 `covered 13 / gated 7 / exempt 6 / open 30`，**C5/CP4 保持未闭合**。

---

## 三、Q5a/Q5b / Q6 / Q7a/Q7b / Q9 / Q10 / Q11 / Q12 / Q15

### 3.1 Q5a 品牌清点（详 `ledger/w2c_brand_inventory.md`）
- 目标面 **311 文件 / 1343 处**命中；绝大多数为 `@cherrystudio` 导入、目录名、服务/测试/注释 = **预期内旧结构**。
- **可感知产品品牌残留 = 10 实例 / 4 类**（`bypassPermissions` 3 语、OVMS 路径 `.cherrystudio` 3 语、`cherrycss` 3 语、`code/index.ts` `label:'OpenCode'` 1）→ **未清，阻塞 f26 签收**；逐条登记 + 替换方案 + owner/token。
- 外部 provider 真名（`CherryAI`/`CherryIN`）按 f30 ⑥ **保留，不计残留**；工程内部面 best-effort 登记；README 架构说明保留。

### 3.2 Q5b 载波名/接口只读校验
- `MadokaSwitch`(44)/`EurekaToggle`(29)/`madokaCore`(27)/`useMadokaMode`(18)/`EurekaQuickStartButton`(8, 退役垫片)/`permissionModeTool`(8)/`AgentModal`(18)/`data-eureka-tier`(11)/`data-madoka-switch`(5)/`data-madoka-visual`(20)/`EurekaAgentService`(25) **全部实体存在、命名一致 → 零差异**。**静态 PASS**，不构成 live 证据。

### 3.3 Q6 删除空目录
- `.trae/specs/f26-s-cluster-generalization/` 递归 0 文件 → **已删除**；留痕 = `.trae/documents/20261108_模块0_f26空目录删除与W2C静态包.md`。`Test-Path` 后 = False。

### 3.4 Q7a 共同意图（先查再裁）
- Q7a（Q1–Q15 裁决时机）与 **Q10（整体优先/分段仅当更利进度）** + `DECISION_ALIGNMENT §九` 共同意图重合：**「现在裁 + 整体优先」已由 Q10 承载**。→ **沿用，不另立独立文档**；登记理由 = 同一「进度最大化/保护注意力带宽」原则。

### 3.5 Q7b 坐签①
- 门 = **C1–C9 + GN-004 T3 全过**；当前 **未满足**（C2/C5/C8/C9 部分；WP7 30 open；C7 双通道未全绿）。**禁止先签挂账**；坐签①未发生。

### 3.6 Q9 两张 V3 快照（随 V3=A）
- 对象：`f26-three-tier-1.1.0-20261101` / `s5-v3-f26-three-tier-20261101-r2`（当前仍 `awaiting_human`，见 s_c2 §2.3 D4）。
- 动作：**仅人类可在 Cherry 裁决端关闭/拒绝**；执行者只登记终态；**实体字节不动**（schema/pyi/presets/CHANGELOG）。**本波不执行**。
- V3 对齐：V3=A = 确认签发 + 关 2 快照；与 Q9 同构（DECISION_ALIGNMENT §四-7）。未关闭 → CP1 悬空请示（rules-0 §四-6），**不宣称 V3 终态**。

### 3.7 Q10 呈签模式口径（写明）
- **默认整体呈签**（保护人类注意力带宽）；**分段仅当更利整体进度**；理由须显式写入呈签方案；**任何局部/分段不得表述为「f26 已签收」**。本 brief 自身即为「分段材料」，**不构成签收**。

### 3.8 Q11 叶测 ≠ 组级闭合
- 不放宽：WP4（叶 25+17 passed）**组级未闭合**；C6/CP2 保持未闭至组级测试通过。**不得以叶级交付替代组级判据**。

### 3.9 Q12 C4「人类裁 A」追认
- **裁决引用 = 人类 Q12 答 A**（`DECISION_SHEET.md` 03 段；2026-11-07 裁决批；`volume_03_alignment.md §二 f26-Q12`）。人类明确「确认曾裁 A + 补留痕」。
- 处理：C4 **维持「条件闭合（口径 A）」**，留痕引用即 Q12 本身；**若后续无法追溯该引用，则立即下调「未闭合（口径待裁）」+ SB-A**。不伪造额外裁决 id。

### 3.10 Q15 current-note 损坏段
- **现状核对**：live `current-note.md` 已于 2026-11-07 净化至 **101 行**，**`536-542` 段已不存在**；历史 append-only 内容迁入 `note/31`（680 行，逐行检查无 U+FFFD/乱码块）。
- **诚实结论**：**无可重写的现存损坏段** → 不臆造替换文本；`current-note` 由主线程/Homura 执行（W2-C 不写）。若主线程能重新定位损坏段，按模板重写并 append 更正段：
  > `【更正】原段（旧 current-note L536-542）因 <原因> 损坏；按原文/可核证据重写如下：<正文>；来源：<证据>；不可判定部分显式标注「当前不可判定」，不臆补。`
- 本项**不阻塞**；登记为「已净化 / 无可重写段」。

---

## 四、Q13 · provider 链路证据 + 重测前置

### 4.1 证据（只读）

| 证据 | 内容 |
|---|---|
| 根 key 文件 | `deepseekapi.md`：`url=https://api.deepseek.cn/v1/chat/completions`，`modelid=deepseek-flash`，**存在 key-like token（长度 40，已 redact）** |
| 根 key 文件 | `deepseekapi-oc.md`：`url=https://opencode.ai/zen/go/v1/chat/completions`，`modelid=deepseek-flash`，**存在 key-like token（长度 72，已 redact）** |
| 预算 | 人类原话「预算充足」；**本地无预算查询 API，未独立机器核验** → 登记为人类断言，不作机器证据 |
| MDLT 前置 | `test_reports/mdlt_v2_20261104/f25f26_rerun/preflight36.py` L237-253：只检查 **kernel config provider apiKey + eureka agents + UI textarea/send**；**未**检查/模拟 **chatbox（renderer）provider 配置** |
| C2 chat 结果 | `c2_chat_v2.json`：`three_value=BLOCKED`、`blocked_code=chat_provider_401`、`reason=chatbox 默认 provider 401（api.cherry-ai.com）；fresh dev-36 userData 无有效 Cherry key`；治理子句 `u1_delta=0 / kernel delta=0 / 无 submission` = 成立 |

### 4.2 根因判读（与人类 Q13 假设一致）
- **不是产品缺陷**：治理子句（chat 态治理不生效）已成立；**是器械/前置缺陷**——新开实例未判「UI chat provider 未配置」，也未在 UI 上模拟配置 deepseek，导致 chatbox 401 → `no_error` 无法判定。**器械红不得转产品红**。

### 4.3 重测前置（下次 live 窗执行；本波不跑）
1. **provider 就绪两路**：① 复用已配置 chat provider 的 userData 实例；或 ② 在 MDLT 中**经真实 UI** 配置 deepseek（原生 setter + 点击，非直改 store/localStorage），使用根 key。
2. **preflight 补项**：新增 **renderer/chatbox provider 检查**（UI/store 只读读取 `providers[].apiKey` 存在性）与「send 后无 401/toast_error」；与现有 kernel provider 检查并列。
3. **唯一入口**：经 F40 `test_entry_adapter.py`；单案 ≤120s / 整轮 ≤300s；BLOCKED/UNDECIDABLE 照实写，禁假绿。
4. **判据**：C2 chat 子句 = 治理子句成立 **且** `no_error`（无 401）→ PASS；仍 401 且配置正确 → 记 BLOCKED 并回 Q13 条件升 R（C2 判据口径分歧）。

---

## 五、Q14 · `auto_continue` 本支线接线设计 + 双通道/红队

### 5.1 现状（只读）
- 字段流：U7 presets → `compile_to_u3_strategy` → `u7_mode_runtime.U3StrategyView.auto_continue` → 桥 `GET/POST /api/governance/mode`（`u0_http_bridge.py` L3473/L3500）→ `EurekaModeControlService` 类型。
- **无运行时消费方**：`u7_mode_runtime.is_auto_continue_enabled()` 注释明写「无运行时消费方，仅可观测」；cherry 仅类型定义 `auto_continue?: boolean`。**Q14 = B：本支线直接接线**。

### 5.2 接线设计（本支线）
- **语义**：`auto_continue=true` = 治理/检查点终态（human_approved / dispatch / execution_succeeded / question 已解决）后，**允许执行器无需人类「继续」消息即推进下一步**；**不**绕过 EC-7/设计分叉人类批准（指挥仍问；疯狂 EC-7 关）。
- **消费点（建议主选）**：`u0_governance_consumer` 终态处理器新增 `_maybe_auto_continue(session_id)`：
  - 读 `u7_mode_runtime.is_auto_continue_enabled()`；
  - `false` 或 chat 态 → 不动作（等待人类）；
  - `true` 且 eureka 态 → 向同会话发**一次**中性「继续」prompt（`POST /api/session/:id/prompt`），不新增人类卡；
  - **硬护栏**：单次自动续跑≤1 次 + 会话级最大续跑数（如 3）+ 代码级时间墙 + stall 判定；**禁止无界循环**；重复终态幂等（同 submission 不重复续跑）。
- **消费点（备选）**：renderer `EurekaAgentService` 在 U6 信号解决后读 `/api/governance/mode.auto_continue` 决定是否自动发送继续。主选优先（权威在主进程/桥侧，渲染层不复制策略）。
- **chat 态**：`auto_continue` 即使为 true 也**不得**续跑（chat=纯 chatbox）。

### 5.3 双通道 + 红队（设计；本波不跑）
- **通道 A**：单测 `_maybe_auto_continue`——true→调用恰 1 次；false→0 次；chat→0 次；重复终态→幂等 0 次；超限→停。
- **通道 B（MDLT）**：指挥档注入→检查点闭合后**无人类消息**仍继续；疯狂档→不暂停；常规档→等待人类。经 F40。
- **红队剧本**：`auto_continue=false` 强制续跑→必须 AssertionError（不得续）；`auto_continue=true` 在 chat 态续跑→必须 AssertionError；无界续跑→watchdog STALL/TIMEOUT 早停；错误续跑到错误会话→必须拒绝。
- **红先证**：以上反向断言先证明能红（期望失败），再绿。
- **前置**：Q1 契约语义一致（`auto_continue` 字段口径）；U3 消费点落地；live 窗（dev-48 主 / 47 备）+ 协同；F3-A 令牌门。

---

## 六、残余 / 未决 / 待 token

| # | 残余 / 未决 | 三值 | 归属 |
|---|---|---|---|
| R1 | Q1 s0601 包未提交/未批；public 未改 | **未闭合（包已备）** | Geass/人类 + f26 W4 |
| R2 | Q2/Q8 C5 全能力文本未定稿；WP7 30 项未实现 | **未闭合** | f26 WP7 + 各协作 owner |
| R3 | Q5a 可感知品牌残留 10 实例未清 | **未闭合（阻塞签收）** | f30/f26 集成叶（需 cherry token） |
| R4 | Q5b 静态 PASS（非 live） | **静态通过** | f26 |
| R5 | Q9 2 快照仍 `awaiting_human` | **未闭合（人类动作）** | 人类 Cherry + f26 登记 |
| R6 | Q12 C4 条件闭合（引用 = Q12 裁决） | **条件闭合** | f26 |
| R7 | Q13 provider 重测未做（器械前置缺） | **BLOCKED（待前置）** | f26 live 窗 |
| R8 | Q14 auto_continue 未实现/未跑 | **未闭合** | f26 W4 实现 + live |
| R9 | Q15 无现存损坏段（已净化） | **登记完成** | 主线程/Homura |
| R10 | Q7b 坐签①、f26 整支闭合 | **未闭合** | 人类/GN-004 |
| R11 | V3 终态（快照关闭 + 签发记录） | **未闭合** | 人类/Geass/主线程 |

**待 token**：cherry i18n（可感知品牌清理，§4.2.1 C 组，非 `eureka.*`）；cherry renderer `code/index.ts` 标签；`public/`（Geass 单通道）。
**未越界声明**：本波未写 `public/`、`current-note`、`DECISION_SHEET`、产品码、rules、AGENTS；未跑 live/测试；未 git 提交。

---

## 七、四锚 / ledger 更新记录（本波写入）

- `ledger/w2c_static_brief.md`（本文件）
- `ledger/s0601_q1_semantic_separation.md`（Q1 包）
- `ledger/w2c_brand_inventory.md`（Q5a/Q5b）
- `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`：append W2-C 段（见各文件尾部 `§W2-C`）
- `.trae/documents/20261108_模块0_f26空目录删除与W2C静态包.md`（Q6 留痕）

---

## 八、三段交接 + wall

- **(1) 工程过程**：读四锚 + 裁决对齐输入 → Q1 设计 s0601 包（U7/U1/U3/prompt 四表面 diff/验收）→ Q2/Q8 C5 全能力文本 + WP7 30 项 owner 表 → Q5a/Q5b 品牌清点 + 载波只读校验 → Q13 provider 证据/重测前置 → Q14 auto_continue 接线/双通道/红队设计 → Q6 删除空目录 → Q7a/Q7b/Q9/Q10/Q11/Q12/Q15 登记 → 落 ledger + 四锚 append。
- **(2) 交接状态**：**未闭合**。静态材料齐；Q1 包待审批；WP7 30 未实现；品牌残留未清；provider 待重测；auto_continue 待实现；V3/Q9 待人类；坐签①未发生。**不宣称任何闭合。**
- **(3) 最终结果**：本 brief + 两 companion ledger + Q6 变更档；四锚/ledger append。未跑 live、未写 public/current-note/DECISION_SHEET、未 git 提交。
- **wall / 资源**：纯静态只读 + 文档/ledger 写入；**无测试执行**（不触发 §4.13/§4.16 测试墙）；未起 dev、未占端口、未触共享核/桥/人类 Cherry；辅助脚本仅本地文件读/统计，均短时单发、无无界循环。累计 wall ≈ 60min（文档整理，未仪器化，登记为文档作业，不作产品判据）。

---

## 九、W2-C2 执行回执（2026-11-08 · append-only）

> 完整 = `ledger/w2c2_i18n_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C2品牌i18n清理.md`。

- **执行**：① 逐条核验 10 可感知残留（JSON key 取值）；② H2 三语 `eureka.f25.planEntry.inject` → `X4-kongming-spec-forge`；③ JSON/值/残留机判；④ token T1–T4 登记。
- **结果**：H2 = **已完成（授权内，3 文件）**；10 残留 = **0 修改（授权外）**；provider 真名保留；产品逻辑零改动；未跑 live。
- **对 brief 的修正**：R3 由「10 实例未清」更新为「10/10 已核验并登记 + token T1–T4 已出；仍未清，阻塞签收」。余项不变。

---

## 十、W2-C3 执行回执（2026-11-08 · append-only）

> 完整 = `ledger/w2c3_brand_cleanup.md`；变更档 = `.trae/documents/20261108_模块0_f26W2C3品牌可感知清理.md`。授权 = 人类 f26-Q5a 裁决 + W2-C3 任务单（TK-1）。

- **执行**：T1 `agent.cherryClaw.warning.bypassPermissions` ×3 / T2 `ovms.description` ×3（只中性化文案，路径功能不动）/ T3 `settings.display.custom.css.cherrycss` ×3 / T4 `pages/code/index.ts:39` label → `Built-in Code Tool`；三语同步。
- **结果**：可感知残留 **10/10 清零**；provider 真名 `CherryIN`/`CherryAI` 保留；内部路径/DB/日志/注释未改；产品逻辑零改动；未跑 live。
- **校验**：三语 `json.load` OK；值级品牌残留三语全 0；`check-i18n.ts` RC0；`tsgo typecheck:web` 唯一错误 = f35 `soundscape/__tests__/adapters.test.ts`（无关）。
- **对 brief 的修正**：R3 由「10 实例未清（阻塞签收）」更新为「**10/10 已清零，阻塞签收项解除**」；§六「待 token」中 cherry i18n / `code/index.ts` 两项已由本叶消化（provider 真名保留）。
