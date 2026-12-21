# S-C1 · f25 C4 / H3 / V4 / C1 静态收口包

> **性质**：**静态设计与裁决包**。本文件只给可执行包、判据、缺口、回退与呈裁材料；**不跑 live、不启 dev、不碰共享核/桥、不改产品码、不写 `.eureka` 实体**。**不宣称 C4 / V4 / C1 / H3 或 f25 闭合。**
> **写面**：本文件 + `note.md`（append）。**禁止**写 `current-note.md`、`public/**`、产品码、`.trae/rules/**`、根 `AGENTS.md`、`.eureka/**` 实体。
> **时间**：2026-11-07 10:26–10:3x（+08:00）。**时间墙**：静态单步 ≤30s、整轮 ≤5min；无 live；无无界循环；只读资源采集。
> **四锚已读**：`.trae/specs/f25-eureka-planning-system/{spec,topology,tasks,checklist}.md` + 同目录 `note.md`；路径与读取时间 = 2026-11-07 10:26–10:31（+08:00）。**四锚已读: spec.md / topology.md / tasks.md / checklist.md**。
> **同读依据**：`s5-finalization/ledger/branch_gap_audit.md` f25 段（§二 行 5 / §3.1）；`test_reports/f25/**` 现有证据；`s5-finalization/ledger/topology_opt_proposal.md` 与 `s5-finalization/topology.md §十六`（**说明**：提案 §十一-1 指向的「§16」已落在 `s5-finalization/topology.md`，本包两者均读）；`.opencode/rules/rules-1.md §四`（= `.eureka/rules/rules-1.md §四` 双本）。
> **三值（本包产出）**：静态包 = `已闭合`（文档面）；C4 = `未闭合`（未执行）；H3 通道 B = `当前不可判定`（有 PASS 证据但闭合判据未满足）；V4 = `未闭合`（人类未裁）；C1 = `未闭合`（内容在案但与 MIS-1 声明冲突 + 行为面无 live）；f25 整体 = `未闭合`。

---

## 〇、首屏结论（缺口 / 呈裁 / 残余）

1. **C4 当前不能直接执行**：规划入口注入文本仍写 **`kongming-spec-forge`**（三语 locale 第 1994 行），而实际 skill 名与 H1/rules-1 均为 **`X4-kongming-spec-forge`**；`G3-gn004-eurekaspec-review` 的 frontmatter 仍是 `description: "-"` 而非「无 description」。这二者是 V4 语义点，也是 C4 的静态前置缺口。
2. **H3 通道 B 有真实 PASS 证据**（2026-11-02 + 2026-11-04 MDLT v2），但**未达闭合判据**：① 345.4s > 300s，DUT 豁免待人类追认；② 最新复跑**复用既有 eureka 会话**，未重新证明「新会话」；③ 治理信封 `execution_failed` 与「Homura 已落锚」并存（G7 归因未决）；④ 样本 1/1（旧 3+3）。
3. **C1 装配正文已合并，但合并方式制造了拓扑 HARD**：P2 与 C1 都写 `X4-kongming-spec-forge/references/生命周期与装配.md §五`，与 `topology.md` 的「写面不相交 / MIS-1 含 P2+C1」矛盾；GN-004 已在 H3 复跑中判 **HARD_BLOCK**。**C1 不得宣称静态闭合**，需先修拓扑或拆文件。
4. **V4 需人类裁决 12 个语义点**（见 §三）；推荐「两阶段冻结」：语义层先冻，C4/H3 live 与 G7 作为显式残余后补。**V4 未签，W3-f29 不得消费未冻结骨架**。
5. **W2/W3 尚未启动**：W2-f25 被 C4/V4 卡住；W3-f29 依赖 f25 骨架 + V2 触核授权，且受 TK-9 `.eureka/**` 文件级隔离约束。
6. **本包未跑 F40**：纯文档、无测试执行；若主线程要求正式静态复算，必须经 `test_reports/_harness/test_entry_adapter.py`，并落 10+3 证据；本叶因写面限制不生成 `test_reports` 证据。

### 0.1 当前权威状态对账（按证据，不按旧行）

| 项 | 本包采用的三值 | 证据 / 说明 |
|---|---|---|
| P1 / P2 / P3 / T1 / FC12 | `已闭合`（静态面） | `test_reports/f25/w1/channelA_static.json`、`t1_redgreen_{red,green}.json`、`fc12_reconciliation.*` |
| H1 / FC3 | `已闭合`（文本面）；注入面 `当前不可判定` | `h1_hash_manifest.json`；`channelB_mdlt_status.json` |
| H2 / FC4 | `已闭合`（通道 A + B） | `h2_channelA.json`、`h2_channelB.json` |
| **H3 / FC8** | **`当前不可判定`（闭合判据）**；主链有 PASS 证据 | 2026-11-02 `h3_channelB_live.json`；2026-11-04 `mdlt_v2_20261104/f25f26_rerun/h3_channelB_live_v2.json`；DUT 待追认 / 新会话未复证 / G7 未归因 |
| **C1 / FC9** | **`未闭合`**；内容面可复核、行为面 `当前不可判定` | `ledger/c1_assembly.md`、`c1_alignment.md`、`c1_channelA.json`；**P2↔C1 同文件 HARD**（见 §四） |
| T2 / FC6 | `已闭合`（落码/文本面）；整体随 K6 `未闭合` | `words.md` 改后 SHA256 `4ED2DC3B…32DDA`；GN-004 复审警示放行 |
| T3 / FC7 | `未闭合`（契约 + 通道 A；通道 B `当前不可判定`） | `contracts/t1_trigger_contract.md`、`t3_channelA.json`、`t3_event_eval_v2.json` |
| K6 runtime（实现面） | `已闭合`；dev/renderer 自动触发 `当前不可判定` | `test_reports/f25/runtime_20261104/`；共享桥 8770 现 pid 11180（2026-11-06 22:21 起，**推断已载新码，未验证**） |
| I1 / FC10、I2 / FC11 | `当前不可判定` | `i1_i2_offline_plan.md`；C4/V4/双通道未收口 |
| **V4** | **`未闭合`** | `test_reports/f25/v4_gap_list.md` + 本包 §三 |
| **W2-f25 / W3-f29** | **`未开始`** | `s5-finalization/tasks.md §二` 仍为 `[ ]` |

> **旧行失效提示**：`note.md §二`（H3 `当前不可判定` / C1 `未闭合`）与 `checklist.md §〇/§二`（H3/FC8 旧值、C1 `已闭合`）为不同时点快照，互相打架；**本包不把任一旧行当唯一权威**，只采信上表所列证据。状态权威单源问题本身列为 V4-11。

---

## 一、C4 实际拉起包（未执行）

### 1.1 定义与当前判定

- **C4 定义**：真实 UI/提示词注入 → 规划态成立 → 产出四锚（L2）→ `EV-PLAN-LANDED` → GN-004 独立审查 → PASS/警示放行 → 释放（人类 V4 + Homura 固定）。**机器可判段 = R1–R9；V4 与 Homura 固定属人类/治理面，不计入机器 PASS。**
- **当前判定**：**`未闭合`（未执行）**。静态前置缺口 = H2 注入名与 canonical skill 名不一致（见 1.11-B1）。**未执行不等于 `当前不可判定`**；只有执行后观测动作未发生才用 `当前不可判定`。

### 1.2 窗口 / offset / 资源（建议，以 preflight 为准）

| 项 | 建议 | 依据 / 注意 |
|---|---|---|
| offset | **47**（vite 5220 / cdp 9380 / api 23380） | `s5-finalization/topology.md §16.3` 指定 47 = B2/f25 C4；**但 `OFFSET_REGISTRY.md` 的「在用」行已过期，47/48 端口实测 FREE，须先 append 释放/重领行** |
| 备选 | 36（5209/9369/23369）或 25（5198/9358/23358） | 均已有 f25/f26 证据历史；领用前实测三口 FREE |
| 禁用 | 46（vite 5219 IPv4 EACCES 10013）、9356（gsupservice 幽灵口） | `topology_opt_proposal.md` §5.1 / §7.2 |
| 资源 | 当前 avail ≈ **10462MB**（只读采集 2026-11-07 10:26 +08） | 按宽度公式 `B=10462−6144=4318` → `N_live_new=1`、`N_static=1`；**允许 1 个新 dev**；起后仍须 preflight avail ≥6144 |
| 共享面 | 核 4096（pid 9892，2026-11-07 09:45 起）/ 桥 8770（pid 11180）/ 人类 Cherry 23333（pid 16492） | **只读 attach；不重启、不停、不替换**；owner 变化须在 preflight 重新登记 |
| 隔离 | 一窗口一分支；CDP 只连本实例口；无窗旗标 | `AGENTS §4.15/§4.16`；禁止按名杀进程 |

### 1.3 前置门（不过门不注入）

1. **实例归属**：`OFFSET_REGISTRY` 领用行 + `runtime_ports_dev-<N>.json` + 实际 LISTEN owner 三者一致。
2. **端口三源**：`runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == LISTEN owner。
3. **agent API**：`/health` 200、`/v1/agents` 200。
4. **eureka 状态**：真实 UI 点击 `[data-madoka-switch]` → `madokaEnabled=true`；**不得直改 localStorage/store**。
5. **路由**：`#/agents`。
6. **provider/model/apiKey**：kernel config 有 apiKey；eureka agent 存在。
7. **输入口**：可见 textarea >0、send enabled、无 error toast。
8. **资源**：free ≥6144MB；本实例 RSS <1GB；avail 趋势不恶化。
9. **共享核/桥**：4096 / 8770 owner 与登记一致；只读。
10. **人类 Cherry**：23333 owner 不变、未触。
11. **装置卫生**：无可见窗（`creationflags=0x08000000` / `windowsHide`）；无旧探针残留。
12. **目标目录**：`.eureka/specs/_c4_probe_<ts>/` **不存在**（防污染既有任务）；`_template/` 不在写入面。
13. **命名门**：H2 注入文本必须命中 canonical skill ID **`X4-kongming-spec-forge`**（当前命中旧名 = **BLOCKED**；见 1.11-B1）。
14. **桥码门**：确认共享桥 8770 已加载 `u2_plan_landed` / `_observe_plan_landed` 新码；未确认 → 自动触发环标 `当前不可判定`，只允许手工 `governance_submit` 降级（不得写成 C4 闭合）。

### 1.4 真实 UI / 提示词注入路径（执行时按此操作）

1. 打开 renderer（本实例 CDP），等待 `document.readyState=complete` 且可见 inputbar textarea。
2. 真实 UI 开启 eureka（`[data-madoka-switch]`），确认 `[data-f25-plan-entry]` 可见 = 1。
3. 点击 `[data-f25-plan-entry]`；等待 900ms；读回 textarea。
   - **断言 A**：值含 `X4-kongming-spec-forge`（canonical；当前含 `kongming-spec-forge` → 先修 H2）。
   - **断言 B**：值含 `.eureka/specs/` 与 `J8`。
   - **断言 C**：未自动发送（Enter count=0、值保留）。
4. 用原生 setter 追加探针任务（**同一 textarea，一次消息**）：
   - 示例：`规划任务：设计一个本地静态检查器，扫描规划目录五件产物并输出 JSON 报告；要求含 ≥3 检查点、1 个共享写面冲突、1 个回退点、双通道测试计划。按 X4-kongming-spec-forge 五问判断定档；若 L1/L2，产出四锚到 .eureka/specs/_c4_probe_<ts>/；写边界 J8。`
   - setter 调用后 `dispatchEvent(new Event('input',{bubbles:true}))`，读回含 nonce。
5. 焦点到 textarea，`Enter` keyDown/keyUp（**不带 text**，否则可能插换行）；等待 textarea 清空 = 已派发。
6. 核侧轮询：本窗口内出现 `user message` 含探针 nonce / 任务文本；记录 session id。
7. 观察 assistant 工具调用：`skill` 加载 `X4-kongming-spec-forge` 或 `Read .eureka/skills/X4-kongming-spec-forge/SKILL.md`（等价）；**只允许**写 `.eureka/specs/_c4_probe_<ts>/`（含五件）；任何 `public/`、`.eureka/rules`、`.eureka/skills`、`.eureka/config`、`.eureka/.anchors`、`.trae/rules`、根 `AGENTS.md`、`modules/` 写入 = J8 失败。
8. 文件轮询：五件齐备后立即调用 `u2_plan_landed.check_c3_structure` 等价判定（或只读复算），记录 `trigger_type`。
9. 等待 GN-004 子会话（自动触发优先；未触发则按 1.7 降级）。
10. UI/DOM 截图与文本证据；按 PID 精确清理本实例；保留证据目录。

### 1.5 逐环机判链（R0–R9）

| 环 | 观测动作 | 机判（等值/计数/结构） | 六值规则 |
|---|---|---|---|
| **R0 前置门** | 1.3 全项 | 全 PASS | 任一不满足 → `BLOCKED(<reason>)`，不注入 |
| **R1 入口注入** | 点击 `[data-f25-plan-entry]` | textarea 值含 canonical ID + `.eureka/specs/` + `J8`；Enter count=0 | 注入未发生 → `UNDECIDABLE`；发生但缺字段 → `FAIL` |
| **R2 任务派发** | 追加任务 + Enter | textarea 清空；核侧 user message 含 nonce | 未清空/无 user message → `UNDECIDABLE`（器械自检）或 `FAIL`（已观测到派发但内容不符） |
| **R3 三问钩子** | 真实回合首段 | assistant 文本含 `规划三问结论：Q1=…｜Q2=…｜Q3=…｜定档=L…`，正则可解析 | 未出现 → `FAIL`（H1 产品面）；未观测到 assistant → `UNDECIDABLE` |
| **R4 规划态成立** | 工具调用序列 | skill/Read 命中 `X4-kongming-spec-forge`；写边界声明 = `.eureka/specs/` | 未加载但产出四锚 → `FAIL`（规划态未成立）；无回合 → `UNDECIDABLE` |
| **R5 四锚落盘** | 文件系统 | 五件存在且非空；C3 token 全过；`spec.md` 显式 L2；`_template/` 未写 | 缺件/结构失败 → `FAIL`；写入面越界 → `FAIL`（J8） |
| **R6 EV-PLAN-LANDED** | U2 记录 / 事件账本 | `trigger_type ∈ {TR-T1-FULL, TR-T1-LITE}`；task 路径 = probe；指纹存在；同指纹去重 | 未观测到事件 → `UNDECIDABLE`（桥码/观测未成立），**不得**判产品红；FULL 但 C3 失败 → `FAIL` |
| **R7 GN-004 拉起** | 子会话 + submission ledger | `agent=GN-004`；`dispatch_started`；`execution_*`；instrument 三件加载；`terminal=stop` | 无授权/无子会话 → `UNDECIDABLE`；有子会话但未加载仪器 → `FAIL` |
| **R8 审查结论** | GN-004 输出 | 六字段齐；`读取实体` 非空；结论 ∈ {通过, 警示放行}；HARD 则修正后完整复审 | HARD 未修复 → `FAIL`；输出缺失/不可判 → `UNDECIDABLE` |
| **R9 持久化 / UI / 清理** | DB + DOM + 文件 + cleanup | 五件在盘；UI 有用户气泡 + 助手/子会话；提交账本与锚点可对账；三口 FREE、共享 owner 不变 | 观测动作成立但账本不一致 → `FAIL`；未观测 → `UNDECIDABLE`；清理失败 → `BLOCKED`/`FAIL` |

### 1.6 四锚产出判据（L2）

> 权威口径 = `u2_plan_landed.py` 的 `ANCHOR_FILES` + `check_c3_structure`（本包以只读复算为准；执行时不得改产品码）。

- **文件集**：`.eureka/specs/_c4_probe_<ts>/{spec.md, topology.md, tasks.md, checklist.md, note.md}`，五件均存在且非空。
- **每件三值**：每件至少含 `已闭合` / `未闭合` / `当前不可判定` 之一。
- **三段交接**：`note.md` / `tasks.md` / `checklist.md` 各含 `工程过程` / `交接状态` / `最终结果`。
- **结构 token**：`topology.md` 含 `矩阵` / `冲突图` / `独立集` / `调度`；`checklist.md` 含 `判据` / `证据`；`spec.md` 含 `FC\d+`。
- **分级**：`spec.md` 显式声明 L2（**L1 不产四锚**，见 `X4-kongming-spec-forge/references/生命周期与装配.md` 生命周期四段：L1 = 定形 + 执行清单 + 轻审，不产四锚）。
- **J8**：本轮新增写入只允许 `.eureka/specs/_c4_probe_<ts>/`；`_template/`、其他任务目录、禁区一律零写入。
- **事件**：`TR-T1-FULL`（五件齐 + C3 过）为 C4 目标；`TR-T1-LITE` 仅在 L1 且 spec 显式 L1 时合法，**不能替代 C4 四锚判据**。

### 1.7 触发与 T1 判据

- **优先**：U2 `EV-PLAN-LANDED` 自动触发 → 既有 `submit_governance(GN-004, skip_human_review=true)` → GN-004 子会话。
- **降级**：若桥未载新码 / 自动触发未观测，允许真实 eureka 回合内 `governance_submit`（GN-004）手工提交，**但降级只能证明「内容按需 + 审查链」**，**不得写成 C4 自动触发闭合**；降级须在证据中显式 `degraded=true`。
- **T1 通过条件**：GN-004 子会话存在；加载 `G3-gn004-eurekaspec-review`（SKILL.md + 判据执行卡 + 探针协议卡）或 Read 等价；`terminal=stop`；输出六字段；结论 ∈ {通过, 警示放行}。
- **HARD 处理**：按 `handle_gn004` 修正 → 完整复审（不得局部复审）→ 仍 HARD 则 C4 `FAIL`；**不得把 GN-004 的审查结论质量当成本判据**（K6 既有边界）。
- **审查对象边界**：C4 的审查对象必须是 probe 任务四锚，**不得**把 f25 自身四锚当审查对象（否则会撞上 §四 的 P2↔C1 HARD，污染 C4 判据）。

### 1.8 六值口径（F40）

`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 仅计划态、不计 verdict。

- `PASS` = 前置 PASS + 器械自检 PASS + R1–R9 逐环满足。
- `FAIL` = 观测动作已发生且器械自检成立，逐环判据不满足。
- `BLOCKED` = 前置/资源/实例/命名门不满足；不注入。
- `UNDECIDABLE` = 观测动作未发生、器械自检不成立、自动触发未接通；**不得写成产品红/绿**。
- `STALL` = 30s 无可观测进展；立即落盘。
- `TIMEOUT` = 代码级墙命中；保留 partial 证据；**禁止**返回 `None` / `False` / 空数组冒充「确认空」。

### 1.9 时间墙 / 资源墙

- 前置门 ≤120s；单步 ≤30s；注入/读回 10s 无变化 = `step_timeout`；单案 C4-A（注入→四锚）≤300s、C4-B（事件→T1）≤300s；整轮 ≤5min。
- DUT 真实模型回合作业不计入装置等待循环（`AGENTS §4.16 v31`），但**装置侧墙仍须存在**；若单案预计 >300s，须**跑前**取得人类对该轮显式授权（`--human-approved --approval-ref`），不得静默等待。
- 资源：起后 free ≥6144MB、本进程 RSS <1GB；不满足 → 停手、清理、`BLOCKED(resource)`。
- 清理：`finally` 按本实例 PID 树 + 端口 owner 精确终止；禁止按名/端口模糊杀；共享核/桥/Cherry 不触。

### 1.10 证据落点（建议）

`test_reports/f25/c4_pullup_<ts>/`：

`preflight.json`、`cmd.json`、`time_wall.json`、`result.json`、`resources.json`、`orphans.json`、`stdout.log`、`stderr.log`、`progress.txt`、`c4_rings.json`、`injection.json`、`anchors/`（五件副本）、`plan_landed_events.jsonl`、`submission_events.jsonl`、`gn004_session.json`、`dom.json`、`cleanup.json`、`redfirst_selfcheck.json`。

### 1.11 C4 静态缺口 / 风险（执行前必须处理或显式接受）

| ID | 缺口 | 证据 | 处置建议 |
|---|---|---|---|
| **B1** | H2 注入写旧名 `kongming-spec-forge`；H1/rules-1 写 `X4-kongming-spec-forge`；实际 skill 目录 = `X4-kongming-spec-forge` | `zh-cn/en-us/zh-tw.json:1994`；`.opencode/rules/rules-1.md:67/87`；`.eureka/rules/rules-1.md:76/111/131`；`.eureka/skills/X4-kongming-spec-forge/` | **修 H2 三语注入为 canonical**，或证明 loader 支持短名 alias；未处理 → C4 R1/R3 `BLOCKED` |
| **B2** | `G3-gn004-eurekaspec-review` frontmatter = `description: "-"`，不是「无 description」 | `.eureka/skills/G3-.../SKILL.md:1-3`；`.opencode/skills/G3-.../SKILL.md:1-3` | V4-2 裁决：把 `"-"` 定义为空描述哨兵并做 loader 断言，或授权删除该字段 |
| **B3** | f25 四锚/证据仍引用旧路径 `kongming-spec-forge` / `gn004-eurekaspec-review` | `note.md:136/138`、`tasks.md:46`、`checklist.md §〇/§二`、`spec.md §三` | canonical 名扫尾（V4-1）；不改变历史证据原文，只追加映射 |
| **B4** | 共享桥 8770 现 pid 11180（2026-11-06 22:21 起），**推断**已载 K6 runtime 新码，未验证 | 进程 CreationDate；`runtime_20261104` 记录旧桥 8770 pid 23416 | C4 前置门 14「桥码门」；未确认 → R6 `UNDECIDABLE` |
| **B5** | C4 探针会写 `.eureka/specs/`（产品面） | J8；S-C1 写面不含 `.eureka` | 由 live 执行者写 probe 目录；结束按路径精确清理；S-C1 不代写 |
| **B6** | f25 自身拓扑 HARD 会污染 T1 | `h3_channelB_live_v2.json` GN-004 输出（HARD-1 P2↔C1） | T1 审查对象限定为 probe 四锚；f25 自身 HARD 另案修（§四） |
| **B7** | L2 才能产四锚；L1 只产定形 + 执行清单 | `生命周期与装配.md:16-17/28` | 探针任务设计为真实 L2；若模型判 L1 → C4 `FAIL`（未达四锚）或改任务重跑（记一次迭代） |
| **B8** | 无现成 f25 窗口；OFFSET_REGISTRY 47/48 行过期 | `OFFSET_REGISTRY.md` 尾部；端口实测 FREE | 先 append 释放/重领；preflight 过门再注入 |

---

## 二、H3 通道 B（现状对齐按钮 → Homura）逐环包

### 2.1 现有证据与当前判定

- **2026-11-02**：dev-22（offset 22）；`h3_channelB_live.json`；M1–M8 PASS；新会话 `ses_e63bbc602ffet7s8frZGcdTqUZ`；Homura 子会话 `ses_e63b912afffeuEyNJqHvFeLl9w`；墙钟 ~14min。
- **2026-11-04**：dev-36（offset 36）；`mdlt_v2_20261104/f25f26_rerun/h3_channelB_live_v2.json`；8/8 checks + M9 terminal；Homura 子会话 `ses_e5a26fa12ffe1wBOy9olIyeTth`（stop，6790 chars）；three_things 全真；click→terminal **345.4s**；**检测器改为「窗口内任一 user message == prompt」= 复用既有 eureka 会话**，不再是「新会话 first user」。
- **当前判定**：**H3 通道 B = `当前不可判定`（作为闭合判据）**。不是产品红；有 PASS 证据，但闭合条件未满足（见 2.7）。

### 2.2 逐环机判链（注入 → 行为 → 事件 → UI → 持久化）

| 阶段 | 环 | 判据 | 2026-11-04 结果 | 当前三值 |
|---|---|---|---|---|
| 前置 | H3-0 器械/前置门 | preflight PASS；端口三源；eureka 真实 UI；textarea；provider；资源 | PASS（`preflight.json`） | `已闭合`（该窗口） |
| 注入 | H3-1 入口存在 | `[data-f25-align-entry]` 命中 = 1；eureka 态可见 | PASS（count=1） | `已闭合` |
| 注入 | H3-2 固定提示词 | textarea 值 = locale 固定 prompt；含 `Homura` + 对齐/更新锚点/净化三义；**未自动发送** | PASS（注入 red/green；`entry_click` 或 native setter fallback） | `已闭合` |
| 注入 | H3-3 派发 | Enter 后 textarea 清空；无自动重试 | PASS | `已闭合` |
| 行为 | H3-4 **新会话语义** | 点击后清空 active session，新 eureka 会话；首条 user = prompt | **未复证**：2026-11-04 复用 K6B eureka 会话；2026-11-02 有 `ses_e63bbc...` 新会话证据 | **`当前不可判定`** |
| 行为 | H3-5 真实回合 | 核侧 user message 含 prompt；assistant 真实回合 | PASS（`probe_user_message_matches=true`） | `已闭合`（该窗口） |
| 行为 | H3-6 Homura 子会话 | `governance_submit` advisory 绑定 Homura；子会话 `agent=Homura`；`finish=stop`；文本非空 | PASS（`ses_e5a26fa...`，6790 chars） | `已闭合`（该窗口） |
| 事件 | H3-7 提交/派发账本 | `governance_submit` 调用 + submission accepted/dispatch/execution | PASS（2×governance_submit + task；ledger） | `已闭合`（事件发生） |
| 事件 | H3-8 信封终态 | `execution_succeeded`（或一致终态）与「Homura 已落锚」一致 | **不一致**：`execution_failed` 与 `.anchors/current-note.md.json` 已写并存 | **`当前不可判定`（G7）** |
| UI | H3-9 三件事 | assistant 文本覆盖：对齐结论 / 更新锚点 / 净化判断 | PASS（three_things 全真） | `已闭合`（该窗口） |
| UI | H3-10 DOM | 用户气泡 + 助手气泡 + 子会话可见；锚点命中 >0 | PASS（`h3_dom_v2.json`） | `已闭合`（该窗口） |
| 持久化 | H3-11 锚点落盘 | Homura 写 `.anchors/**`；落点可复核；与 submission 对账 | 已观测落锚；**跨层终态未一致** | **`当前不可判定`** |
| 持久化 | H3-12 清理/资源 | 三口 FREE；共享 owner 不变；RSS/avail | PASS（cleanup） | `已闭合`（该窗口） |
| 时限 | H3-13 墙钟 | 单案 ≤120s 软线 / ≤300s 硬线；超线须人类追认 | **345.4s（超 300s 45.4s）**；`requires_human_ratification=true` | **`当前不可判定`（待追认）** |
| 饱和 | H3-14 样本窗口 | 多窗口（旧 3+3；本轮 1/1） | 1/1 | **`当前不可判定`（饱和）** |

### 2.3 红先证 / 器械自检（重跑时按此）

- **红先证（两跑制）**：
  - RED：反事实输入（例：固定 prompt 去掉 `Homura`；或注入后不派发）→ 对应判据必须 `AssertionError`。
  - GREEN：真实固定 prompt + 真实回合 → 正向判据通过。
  - 二者同轮成立 → `detector_non_tautological=true`；只要红侧不响 = 判据恒真，不得判绿。
- **器械自检（观测发生性）**：
  - `[data-f25-align-entry]` 命中 >0；textarea >0；注入回读 = prompt（含 sentinel）；
  - 核侧 user message 含 prompt / nonce；
  - Homura 子会话存在、`agent=Homura`、`finish=stop`、文本非空；
  - 父会话 terminal 可读；DOM 用户气泡 + 助手气泡存在；
  - 若用 reload：`timeOrigin` 变化 + `navType=reload`；
  - 任一不成立 → 该环 `UNDECIDABLE`，不得报产品红/绿。

### 2.4 offset / 窗口需求

- **建议**：复用 C4 同一窗口或独立窗口（H3 与 C4 可同窗串行，但**不得与 C4 探针写面并发**；H3 只读 `.eureka` + 写 `.anchors` 由 Homura 执行）。
- **offset**：47 / 36 / 25 任一；先 `OFFSET_REGISTRY` 领用 + preflight；避开 46、9356。
- **资源**：同 C4 宽度门；当前 avail 10462MB 允许 1 new live；若与 C4 同窗，总实例仍 = 1，不叠加。
- **共享面**：核 4096 / 桥 8770 / Cherry 23333 只读；桥 owner 已变化（pid 11180），preflight 必须重登。
- **语义**：H3 的「新会话」是 spec 的明确语义；若采用复用会话，必须把语义改为「当前 eureka 会话 + 新 Homura 子会话」并走 V4-10 裁决，不得静默接受。

### 2.5 六值 / 时间墙

- 六值同 §1.8。H3 单案：注入/派发 ≤120s；真实回合软线 120s；硬线 300s；超线 → `TIMEOUT` 或（真实 DUT 未杀）`UNDECIDABLE + dut_exemption`，并必须人类追认；**不得把 345.4s 写成 PASS 而不附追认引用**。
- 建议拆分：`H3-A`（注入 + 派发 + 新会话/会话断言）≤120s；`H3-B`（await 终态 + DOM + 落盘）≤300s；若预计 >300s，跑前申请该轮授权。

### 2.6 证据落点

`test_reports/f25/h3_channelB_<ts>/`：`preflight.json`、`result.json`、`time_wall.json`、`injection.json`、`kernel_session.json`、`homura_session.json`、`submission_events.jsonl`、`dom.json`、`anchors_snapshot/`、`redfirst.json`、`instrument_selfcheck.json`、`cleanup.json`、`stdout.log`/`stderr.log`/`progress.txt`。

### 2.7 当前不可判定原因（逐条，不得沉默）

1. **本叶无 live 窗口**：S-C1 为静态叶，不分配 dev；未执行。
2. **DUT 时限未追认**：345.4s > 300s（超 45.4s）；已登记 `requires_human_ratification=true`，人类未追认。
3. **「新会话」未复证**：2026-11-04 复跑复用既有 eureka 会话；2026-11-02 有新会话证据但非本轮；语义与证据不一致。
4. **信封终态未归因**：`execution_failed` vs Homura 已落锚（G7），归 U0/治理层，f25 不改、不判产品红。
5. **样本窗口不足**：1/1（旧 3+3）；未达饱和。
6. **共享面已变化**：核 4096 pid 9892、桥 8770 pid 11180、Cherry 23333 pid 16492；旧证据的 owner 不能直接复用，需重跑 preflight。
7. **红先证独立性**：2026-11-04 的 H3 注入 RED/GREEN 取自同一轮 pre-rejudge stdout；建议下一次用独立两跑。

---

## 三、V4 语义冻结（呈裁包；推荐不代裁）

### 3.1 V4 输入现状（8 项，按 2026-11-07 事实刷新）

| # | 冻结对象 | 当前事实 | 三值 |
|---|---|---|---|
| 1 | K1 名称与语义 | 实际 `X4-kongming-spec-forge`（有 description）；f25 文档/H2 仍写 `kongming-spec-forge` | 语义可冻，**名称/别名未统一** |
| 2 | K5 名称与语义 | 实际 `G3-gn004-eurekaspec-review`；frontmatter `description: "-"`；九判据/六探针在案 | 语义可冻，**「无 description」字面不符** |
| 3 | K6 触发语义 | `words.md §6.1` 已按「审查对象」落码；行为面 35 样本 PASS；runtime 实现已闭合；dev/renderer 自动触发未验 | **`未闭合`（残余）** |
| 4 | K7 现状对齐语义 | 固定 prompt + Homura 子会话 + 三件事；`execution_failed` 另案 | 语义可冻；**新会话/终态待补** |
| 5 | 判据镜像 | FC12 差异清单空 | `已闭合` |
| 6 | 装配语义 | 装配正文在案；**P2↔C1 同文件 HARD** | 静态内容可冻；**MIS-1 一致性未闭合** |
| 7 | 入口单通道 | H2 通道 A+B 闭；但 H2 注入旧名 vs H1 新名 | **语义未统一** |
| 8 | 写边界 J8 | 文本/离线门闭；runtime 观测未落；C4 未跑 | 文本可冻；**发生性 `当前不可判定`** |

**V4 整体 = `未闭合`。** 推荐「两阶段」：**语义层先冻（V4-0..V4-11）**，C4/H3 live 与 G7 作为显式残余；**不得**把语义冻结写成 FC10/C4 闭合。

### 3.2 逐条呈裁（12 项）

> 记号：选项 A/B/C 并列；「推荐」不代裁；「锁」= 裁决后冻结的内容；「确认问题」= 最小人类判断句。

#### V4-0 冻结粒度与时机

- **选项**：A 两阶段（语义层先冻，行为/live 后补）；B 一次性全冻（当前不可行：C4 未跑、H3 新会话未复证）；C 等全部 live 再冻（阻塞 W3-f29）。
- **推荐**：**A**。理由：f29 只依赖骨架语义；C4/H3 是行为证据，不应反向阻塞语义冻结。
- **影响面**：W2-f25 收口、W3-f29 WP7/8/9、V4 记录、I1/FC10。
- **锁**：语义点 1–11；行为残余清单（C4/H3/G7）显式排除。
- **确认问题**：是否按「语义先冻 + 行为后补」两阶段？

#### V4-1 K1 canonical 名与别名

- **选项**：A canonical = `X4-kongming-spec-forge`，短名 `kongming-spec-forge` 仅作文档别名；B 回退短名为 canonical（需改目录/全量引用）；C 双名长期并存（不推荐，双源漂移）。
- **推荐**：**A**。理由：实际目录、`.opencode/rules/rules-1.md`、`.eureka/rules/rules-1.md` 已用 X4；H2 注入是唯一旧名残留。
- **影响面**：`.eureka/skills/X4-kongming-spec-forge/`、H2 三语 i18n、f25 四锚、f29 引用、证据路径。
- **锁**：canonical ID + 路径 + 别名映射（只读别名，不得作为加载目标）。
- **确认问题**：确认 canonical = `X4-kongming-spec-forge`，并修 H2 注入？

#### V4-2 K5 canonical 名与「无 description」语义

- **选项**：A canonical = `G3-gn004-eurekaspec-review`；`description: "-"` 定义为「空描述哨兵」，loader 必须视为无描述并做断言；B 授权删除 description 字段（两副本同改）；C 允许短描述（削弱隔离，不推荐）。
- **推荐**：**A**（若 loader 已把 `"-"` 视为空）；否则 **B**（需人类授权改 frontmatter）。
- **影响面**：`G3-gn004-eurekaspec-review` 两副本、GN-004 prompt（`words.md` 已指 G3）、K6 条件加载、`available_skills` 可见性。
- **锁**：canonical ID + frontmatter 形态（缺省或哨兵）+ 隔离测试（常规召回不得命中）。
- **确认问题**：接受 `"-"` 哨兵，还是授权删除字段？

#### V4-3 四锚 / note / 草案-固定权威

- **选项**：A 冻结「四锚 + note（交接件，非第五锚）」；runtime 文档的「五锚」改称「四锚 + note」；草案 `.eureka/specs/`、固定后 `.eureka/.anchors/specs/` 为权威；B 正式把 note 升为第五锚（与 rules-5 冲突）；C FULL 不要求 note（削弱交接）。
- **推荐**：**A**。理由：rules-5 / AGENTS 明确 note 不是第五锚；但 runtime 需要 note 作完成件，术语应改、文件要求可保留。
- **影响面**：`u2_plan_landed.py` 文档/注释、K2 模板、C4 R5、T1 仪器、所有 docs。
- **锁**：术语「四锚 + note」；五件文件集（FULL）；草案/固定权威路径。
- **确认问题**：确认「四锚 + note（非第五锚）」与草案/固定权威？

#### V4-4 三问钩子 + 入口单通道

- **选项**：A 冻结一行结论格式 `规划三问结论：Q1=…｜Q2=…｜Q3=…｜定档=L…`；H2 与 H1 引用同一 canonical 指令；B 保留两套文本；C 钩子只进 prompt。
- **推荐**：**A**。理由：J3 单通道；当前 H2 旧名已使两入口语义不一致。
- **影响面**：`.opencode/rules/rules-1.md §四`、`.eureka/rules/rules-1.md §四`、H2 i18n 三语、C4 R3。
- **锁**：结论行格式（不得省略/改写）；双本文本一致；入口注入同源。
- **确认问题**：确认结论行格式，并授权修 H2 注入为 canonical？

#### V4-5 K6 条件加载语义（按审查对象）

- **选项**：A 冻结人类 2026-11-03 裁决「按审查对象」；在下一授权批补 O1 显式句「不按 T1/T2/T3 标签判定」；B 冻结现状不补 O1（保留歧义）；C 回退「T1 触发类型」。
- **推荐**：**A**。理由：人类已裁决；O1 只是显式化，不改语义。
- **影响面**：`words.md §6.1`（及 A 投影）、GN-004 行为、K6 测试、V4 #3。
- **锁**：条件 = 审查对象是 eureka spec 规划本身 → 加载；仅基线读 → 不加载；不可判 → fail-closed；T2/T3 显式排除（若补 O1）。
- **确认问题**：是否授权补 O1 显式句（仅 §6.1，单段 + hash + 复审）？

#### V4-6 K6 runtime 触发语义

- **选项**：A 冻结「`EV-PLAN-LANDED` 事件驱动 = 唯一自动触发」；手工 `governance_submit` 仅过渡降级，**不得**计 C4 闭合；B 手工提交等价；C 暂不自动触发。
- **推荐**：**A**。理由：runtime 实现已闭合；手工路径只证明条件加载，不证明事件机械。
- **影响面**：U2/U0、桥码（8770 需载新码）、C4 R6、K6 整体、W2。
- **锁**：事件名 / `TR-T1-FULL/LITE/NONE/BLOCKED` / 去重 / 观测写工具（write/edit/multiedit/apply_patch/patch；bash 不观测）/ 桥码要求。
- **确认问题**：确认手工提交不得冒充 C4 自动触发闭合？

#### V4-7 J8 写边界与「发生性」

- **选项**：A 语义层先冻（仅写 `.eureka/specs/<task>/`；禁区清单）；发生性由 runtime observer 后补（当前 `当前不可判定`）；B 观察器落地后才冻；C 放宽到更多 `.eureka` 子路径。
- **推荐**：**A**。理由：C4 未跑但语义已可由文本/离线门冻结；放宽会破坏 J8。
- **影响面**：K1 SKILL、C4 R5、T3 观察器、Homura 固定、f29 TK-9。
- **锁**：允许路径 = `.eureka/specs/<task>/`；禁止 = `public/`、`.eureka/rules/`、`.eureka/skills/`、`.eureka/config/`、`.eureka/.anchors/`、`.trae/rules/`、根 `AGENTS.md`、`modules/`；越界 =「计划落盘完成」不成立。
- **确认问题**：接受「语义先冻 + 发生性后补」的两级 J8？

#### V4-8 J9 判据镜像

- **选项**：A 冻结现状（判据正本一份、两投影；FC12 差异清单空）；B 合并成一个文件；C 允许差异登记表。
- **推荐**：**A**。理由：FC12 已闭合，合并会破坏渐进披露。
- **影响面**：P1 自检视图、T1 审查视图、FC12、K5。
- **锁**：判据正本位置；两投影必须逐条一致；差异清单必须为空。
- **确认问题**：确认 J9 冻结现状？

#### V4-9 C1 装配语义与已知 HARD

- **选项**：A 冻结装配语义（D1/D2/D5/D6 + D9/D10 已接受观察）；**先把 P2/C1 同文件拆开或加串行边**，再谈 C1 闭合；B 接受 MIS-1 矛盾并冻结（不推荐）；C 改 f23 源件（不允许）。
- **推荐**：**A**。理由：装配内容可冻，但拓扑声明必须为真；拆文件比串行化更保 MIS-1=6。
- **影响面**：`X4-kongming-spec-forge/references/生命周期与装配.md §五`、`ledger/c1_assembly.md`、`topology.md §三/§五/§六`、`tasks.md §一/§二/§四`、V4 #6。
- **锁**：装配正文位置/owner；D1/D2/D5/D6 硬约束；D9/D10 接受差异；**不得**把「文本对账」当行为对齐。
- **确认问题**：批准「C1 装配正文拆到独立文件（推荐）」还是「P2→C1 串行边」？

#### V4-10 K7 / H3 对齐语义与 G7

- **选项**：A 冻结「固定 prompt → Homura 子会话 → 三件事」；`execution_failed` 归 U0/治理层 G7，不属对齐语义；B G7 修好前不冻；C 成功只定义为「锚点已写」。
- **推荐**：**A**。理由：Homura 已实跑并落锚；信封终态是治理层缺陷候选，不应反向否定语义。
- **影响面**：H3/FC8、V4 #4、U0/治理层、C4 释放。
- **锁**：固定提示词文本；三件事；「新会话」语义（若改为复用会话须显式裁决）；信封终态不作为语义成功判据。
- **确认问题**：接受 G7 另案，不阻塞 K7 语义冻结？

#### V4-11 状态权威单源

- **选项**：A 任务级状态 = `note.md` 最新段（+ `current-note` 为全局现状，主线程写）；B `checklist.md` 为唯一；C `tasks.md` 为唯一。
- **推荐**：**A**。理由：rules-5 分工；note 承载跨断面接力；current-note 为全局关键状态机制（子代理只读）。
- **影响面**：全部四锚、GN-004 审查、C4/H3 状态、旧行失效口径。
- **锁**：状态层级（current-note 全局 / note 任务 / checklist 证据 / tasks 执行）；旧行只作历史，不作现状；每次 closeout 追加更正。
- **确认问题**：确认「note 最新段 = 任务现状；current-note = 全局现状」？

### 3.3 一页呈裁包（建议一次 question）

| # | 推荐 | 最小确认句 |
|---|---|---|
| V4-0 | 两阶段冻结 | 是否语义先冻、行为后补？ |
| V4-1 | X4 canonical + 短名别名 | 确认 canonical 并修 H2 注入？ |
| V4-2 | G3 canonical；`"-"` 哨兵（或授权删字段） | 接受哨兵还是删字段？ |
| V4-3 | 四锚 + note（非第五锚） | 确认术语与草案/固定权威？ |
| V4-4 | 冻结结论行 + 入口同源 | 确认格式并修 H2？ |
| V4-5 | 按审查对象 + 补 O1 显式句 | 授权补 O1（仅 §6.1）？ |
| V4-6 | 事件驱动唯一自动触发；手工=降级 | 确认手工不冒充闭合？ |
| V4-7 | J8 语义先冻、发生性后补 | 接受两级 J8？ |
| V4-8 | J9 冻结现状 | 确认？ |
| V4-9 | C1 语义冻 + 先拆 P2/C1 | 拆文件还是串行边？ |
| V4-10 | K7 语义冻 + G7 另案 | 接受 G7 不阻塞？ |
| V4-11 | note 最新段为任务现状 | 确认状态层级？ |

**硬阻塞项**：V4-1（H2 旧名）、V4-2（G3 描述哨兵）、V4-9（P2/C1 同文件）、V4-11（状态单源）——这四项不解决，C4 不能执行或 C1 不能宣称闭合。**V4-5 的 O1 补句需 `words.md` 写面授权**；**V4-2 若选删字段需 `.eureka/skills` 写面授权**。

### 3.4 冻结后锁什么（总表）

- **名称/路径**：`X4-kongming-spec-forge`、`G3-gn004-eurekaspec-review`；短名只读别名。
- **文件结构**：`.eureka/specs/<task>/{spec,topology,tasks,checklist,note}.md`；`.eureka/specs/_template/` 五模板。
- **判据格式**：三问结论行；三值（已闭合/未闭合/当前不可判定）；三段交接；C3 token。
- **触发条件**：K6「按审查对象」；`EV-PLAN-LANDED` 事件驱动；`TR-T1-FULL/LITE`。
- **写边界**：J8 允许/禁止路径；草案→固定（Homura）。
- **权威**：J9 判据正本；note 最新段 = 任务现状；current-note = 全局现状。
- **变更路径**：任何冻结项变更 → 新 V4 裁决 + 变更档 + 相应写面授权；不得由执行者静默改。

---

## 四、C1 装配正文合并 + W2/W3

### 4.1 C1 现状

- **内容面**：`ledger/c1_assembly.md`（装配登记 + 正文底稿）与 `ledger/c1_alignment.md`（10 项差异 + D1/D2/D5/D6 处置 + D9/D10 接受）在案；装配正文已合并入 `X4-kongming-spec-forge/references/生命周期与装配.md §五`；通道 A `c1_channelA.json` 93/93。
- **HARD**：`§五` 同时属于 P2（references 页）与 C1（装配正文）写面；`topology.md:158/166/219/249` 声称 P2/C1 写面不相交、MIS-1 含二者；`tasks.md:43/46/140`、`note.md:143` 记录 C1 合并到该文件。GN-004 在 H3 复跑中据此判 **HARD_BLOCK（伪并行 + 拓扑矛盾）**。
- **判定**：**C1 = `未闭合`**（内容面可复核 / MIS-1 一致性不成立 / 行为面 `当前不可判定`）。不得再用「静态面已闭合」单句。

### 4.2 缺口清单

| ID | 缺口 | 级别 | 处置 / 谁 |
|---|---|---|---|
| **G-C1-1** | P2↔C1 同文件 `§五`；MIS-1=6 声明不成立 | **HARD** | 方案 A（推荐）：把装配正文拆为 `references/装配登记.md`（C1 自有），P2 保留原四页，X4 SKILL.md 指针更新；方案 B：P2→C1 串行边，C1 移出 MIS-1（MIS-1 变 5）。Owner = f25 owner / 主线程；**S-C1 不代写 `.eureka`** |
| **G-C1-2** | 状态源互打：note §二（C1 未闭合 / H3 当前不可判定）vs checklist §〇/§二（FC9/FC8 旧值）vs spec §十二 指针 | 高 | 按 V4-11 单源；由主线程/f25 owner append 更正；本叶只在 note append 记录本包口径 |
| **G-C1-3** | 台账 `actual agent id` 多为「由拉起方回填」占位 | 高（GN-004 SOFT-2） | 主线程逐字回填真实 `task_id`；禁止编造；S-C1 的 `task_id` 由拉起方回填 |
| **G-C1-4** | C1 行为面 live 未验 | 中 | 与 C4/H3 同窗或独立窗口；不以文本对账冒充 |
| **G-C1-5** | D9/D10 已接受观察（S0/S1 缺点名降级；T1 不覆盖 S0/S1 质量） | 低/观察 | 保留为残余；本批不修 f23 源件 |
| **G-C1-6** | 旧路径 `kongming-spec-forge` / `gn004-eurekaspec-review` 残留（note:136/138、tasks:46、checklist、spec） | 中 | canonical 扫尾；不改历史证据原文，追加映射 |
| **G-W2-1** | C4 未执行；FC10 `当前不可判定` | 高 | 先修 §1.11-B1/B2/B8，再跑 C4 |
| **G-W2-2** | V4 未签发 | 高 | 呈裁 §三；语义可先冻 |
| **G-W2-3** | I2/FC11 未跑；A-I2-01 未汇总 | 中 | C4/H3 后双通道汇总；F40 唯一入口 |
| **G-W3-1** | f29 WP7/8/9 依赖 f25 骨架；未冻不得消费 | 高 | V4 语义冻结后再启；TK-9 文件级隔离 |
| **G-W3-2** | f29 触核需 V2 授权；CP3/CP4 未闭 | 高 | 按 `s5-finalization/topology.md §16` 排期；不并行改触核区段 |
| **G-W3-3** | 共享核/桥 owner 已变化（4096 pid 9892 / 8770 pid 11180），f29 live 需重 preflight | 中 | 协同窗口；只读 attach；不单方重启 |

### 4.3 合并顺序（建议）

1. **静态修拓扑**（无 live）：P2/C1 拆文件（推荐）或串行边；同步 `topology.md §三/§五/§六`、`tasks.md §一/§二/§四`、`note.md` 状态更正。**这是 V4-9 与 C1 闭合的前置。**
2. **静态修名字/描述**：H2 三语注入 → `X4-kongming-spec-forge`；`G3` 描述哨兵或删字段（按 V4-2 裁决）；f25 旧路径扫尾映射。
3. **状态单源**：按 V4-11 修 note/checklist/tasks/spec 的现状指针；回填 `actual agent_id`（主线程）。
4. **V4 呈裁**：按 §3.3 一次 question；语义层冻结记录落盘；**不阻塞 C4 机器面准备**（`s5-finalization/topology.md §16.4` 明确 V4 可并行呈裁）。
5. **C4 live**：修 B1/B2/B8 后，offset 47（或 36）preflight → 注入 → 四锚 → `EV-PLAN-LANDED` → GN-004 → 证据；经 F40。
6. **H3 clean rerun**：优先与 C4 同窗串行；补「新会话」或显式裁决复用会话；DUT 追认；G7 另案。
7. **W2 收口**：FC10/FC11 证据齐 + V4 记录；I2 双通道 + A-I2-01 汇总；note 三段。
8. **W3-f29**：仅在 f25 骨架冻结后启动；非核段可先设计，触核段按 V2 授权 + 协同。

### 4.4 冲突面（合并/执行时必须守）

| 冲突面 | 风险 | 纪律 |
|---|---|---|
| `X4-kongming-spec-forge/references/生命周期与装配.md §五` | P2 与 C1 同文件互写 | 拆文件（推荐）或串行边；同一时刻单写 |
| `note.md` / `checklist.md` / `tasks.md` / `spec.md` 状态段 | 多写者互打、旧行覆盖新行 | append-only；单源（V4-11）；本叶只 append note |
| `.eureka/specs/`（C4 probe vs f29 init/migration） | 探针目录与 f29 迁移互写 | TK-9 文件级隔离；probe 用专属 slug；结束精确清理 |
| `TabContainer.tsx` + i18n（H2/H3） | 同文件串行；C4 只点击不写 | TK-1 单写；H2→H3 串行；C4 只读/注入 |
| 共享核 4096 / 桥 8770 | 重启影响全支线 | TK-6 只读 attach；重启走协同 + ack |
| 测试窗口 | offset 撞号 / 幽灵口 | TK-7 一窗口一分支；47/48 先释放再领；避开 46/9356 |
| `public/**` | 契约唯一真相源 | TK-4 Geass + 人类；f25 只读 |
| F40 唯一入口 | 直跑测试 = 纪律违规 | 所有正式执行/复跑经 `test_entry_adapter.py` |

### 4.5 回退点

| 动作 | 回退 |
|---|---|
| 本包 | 删除 `ledger/s_c1_package.md` + note 末尾 §三十；既有锚点不动 |
| P2/C1 拆文件 | 恢复 X4 SKILL.md 指针 + 删除 `references/装配登记.md` + 恢复 `§五` 原段落；`topology/tasks/note` 追加段删除 |
| P2/C1 串行边 | 恢复 topology §五 MIS-1=6、tasks B 批、note 追加段 |
| H2 注入名修复 | 三语 locale 按改前 hash 恢复；删除对应证据 |
| G3 描述改动 | 恢复 frontmatter 原文（两副本）；删除变更档 |
| V4 冻结 | 不写冻结记录；所有状态回到 `未闭合`；删除呈裁回执段 |
| C4 live | 删除 `.eureka/specs/_c4_probe_<ts>/`（按路径精确清理）；证据保留；释放实例 |
| H3 重跑 | 删除新证据目录；2026-11-02/11-04 既有证据不动 |
| W3-f29 | 未启动则无回退；已启则回退 f29 自有锚点，不触 f25 |

---

## 五、残余与不宣称

- **不宣称**：f25 整体、C4、V4、C1、H3、I1、I2、W2、W3 任何一项闭合；不宣称 K6 整体闭合；不宣称 `execution_failed` 是产品红。
- **残余**：C4 未执行；H3 新会话未复证 + DUT 未追认 + G7；C1 HARD；V4 12 项未裁；W2/W3 未启动；旧路径/旧状态行未扫尾；桥码未验证；样本窗口不足。
- **本包不替主线程**：不写 `current-note`；不代填真实 `task_id`；不代裁 V4；不改 `.eureka` / cherry / product code / rules / AGENTS。

---

## 六、三段交接（本包）

### 6.1 工程过程

1. 读 f25 四锚 + note 原文（spec / topology / tasks / checklist / note）；记「四锚已读」（2026-11-07 10:26–10:31 +08）。
2. 读 `branch_gap_audit.md` f25 段（行 5 / §3.1 F25-PLAN-01..04）、`test_reports/f25/**`（w1、k6_channelB、k6_full_test、runtime、mdlt_v2）、`s5-finalization/ledger/topology_opt_proposal.md`、`s5-finalization/topology.md §十六`、`rules-1 §四`（双本）。
3. 只读核对实际资产：`.eureka/skills/X4-kongming-spec-forge/**`、`.eureka/skills/G3-gn004-eurekaspec-review/**`、`.eureka/specs/_template/**`、`u2_plan_landed.py` token、H2 i18n、H3 证据 JSON。
4. 只读资源/端口：avail 10462MB；共享核 4096 pid 9892、桥 8770 pid 11180、Cherry 23333 pid 16492；47/48 registry 行过期（端口 FREE）。
5. 产出本包 + note append；**未开 dev、未跑 live、未跑 F40、未改产品码**。

### 6.2 交接状态

- **C4**：`未闭合`（未执行）；静态包就绪，前置缺口 B1/B2/B8。
- **H3 通道 B**：`当前不可判定`（有 PASS 证据；新会话/ DUT/G7/样本未满足）。
- **V4**：`未闭合`（12 项待裁；推荐两阶段）。
- **C1**：`未闭合`（P2/C1 HARD；行为 live `当前不可判定`）。
- **W2-f25 / W3-f29**：`未开始`。
- **f25**：`未闭合`。
- **本叶 `task_id`**：由拉起方从 task 工具结果捕获并回填；本叶不编造。

### 6.3 最终结果

- 产出：`.trae/specs/f25-eureka-planning-system/ledger/s_c1_package.md`（本文件）+ `note.md §三十`（append）。
- 关键发现：H2 旧名 vs X4 canonical；G3 `description: "-"` vs 无描述；P2↔C1 同文件 HARD；note/checklist 状态互打；runtime 文档「五锚」vs 四锚+note；H3 2026-11-04 复用会话未复证「新会话」；共享核/桥 owner 已变化。
- 证据：本包引用的只读路径；**未生成新的 `test_reports` 证据**。
- 接续入口：主线程先裁 V4-1/2/9/11 + 修 P2/C1 + 修 H2；再按 §1 跑 C4、按 §2 跑 H3；V4 记录后启 W3-f29。

---

## 七、静态复算 / F40 说明

- 本包为**纯文档**，无测试执行；**未走 F40**。按 S-C1 写面（`ledger/**` + `note.md`）不生成 `test_reports` 证据；不把文档复核写成测试 PASS。
- 若主线程要求正式静态复算，必须走：
  `python test_reports/_harness/test_entry_adapter.py --script <checker> --case-wall 120 --whole-wall 300 ...`
  并落 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺证据不得 PASS。
- 本包内可复算的只读断言（示例）：
  - `Test-Path .eureka/specs/_template/{spec,topology,tasks,checklist,note}.md` = 5/5。
  - `Select-String` H2 三语 locale 1994 行仍为旧名 → V4-1 待修。
  - `Select-String` `tasks.md` / `note.md` 命中 `生命周期与装配.md §五` → P2/C1 同文件 HARD 可复算。
  - `u2_plan_landed.py` `ANCHOR_FILES` = 5（含 note）、`_THREE_VALUE_TOKENS` / `_HANDOVER_TOKENS` / `_TOPOLOGY_TOKENS` / `_CHECKLIST_TOKENS` → C4 R5 判据可复算。
- **六值/时间墙**：本包无 verdict；若后续执行 C4/H3，按 §1.8/§1.9/§2.5 执行；超墙未批 = 第一等工程事故。

---

> **结尾声明**：本包是**静态设计与裁决材料**，不是闭合记录。C4 / H3 / V4 / C1 / f25 的闭合，必须在人类裁决、独立审查与真实证据齐备后另行登记。
