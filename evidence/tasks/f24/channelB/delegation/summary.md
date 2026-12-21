# f24 · 通道 B · B-03（叶工作包）：CS-12 单层委派（task 路径）+ 三方对账

> **锚位**：f24 支线 Route B · 叶工作包 **B-03**（并发/委派组 MDLT；本轮聚焦 **CS-12**）｜产物落点 = `test_reports/f24/channelB/delegation/`
> **日期**：2026-10-18（本机 +08:00）｜**实例**：dev-11（offset 11，vite **5184** / CDP **9344** / API **23344**；共享核 **4096** attach；共享桥 **8770** attach，均未操作）
> **环境事实源**：`test_reports/runtime_ports_dev-11.json`（asOf `2026-10-18T07:17:43.433Z`，pid 22840）
> **纪律**：AGENTS.md §4.13（MDLT + 器械自检 + 红先证）/ §4.14（三方对账）/ §4.16（资源护栏）；runbook B-03 §2.3 + §三/§四
> **写面**：只写 `test_reports/f24/channelB/delegation/**`；未改 f13 探针/产品代码/配置/`public/**`/`.trae/rules/**`/`AGENTS.md`/`modules/**`；未调用 question/GN-004；未重启/杀死共享核 4096、共享桥 8770、dev-11；未按名清场。

---

## 一、结论（三值）

| 项 | 状态 | 依据 |
|---|---|---|
| **CS-12 单层委派（task 路径）+ 三方对账** | **已坐实（绿）** | 两轮 `run1`/`run2` 全绿（另有 1 次预跑同案全绿，共 3 次同案执行观测，结果一致）；A/B/C/D 四环逐环机判通过，E 不适用（—） |
| 其余子案（嵌套/并发/异步/二次召回/委派 UX 其余案） | **本批未执行** | 显式登记见 §八 |
| 未归因项 | **无** | C2K 窗口命中行全部归因（前序轮次同父子会话，kernel_present=true）；K2C=0；无幽灵 |

**判定口径**：两轮 `verdict=green`；每轮满足「注入 marker 核侧命中≥1 ∧ 父回合 done ∧ task part 在场且 completed ∧ 核子会话≥1 ∧ K2C=0 ∧ 无 C2K 幽灵 ∧ 子会话文本含 STARTUP 第 1 行」；器械自检（注入类 + DOM 类 + 运行时父源）成立；红先证两跑制（RED=AssertionError / GREEN=通过）成立。

---

## 二、环境与装置

| 项 | 值 |
|---|---|
| 端口（运行期事实面） | vite 5184 / CDP 9344 / API 23344 / kernel 4096 / bridge 8770（`runtime_ports_dev-11.json`） |
| 本实例 agents.db（登记簿） | `test_reports/instances/dev-11/userData/Data/agents.db`（非 `%APPDATA%`；脚本内 patch `f13_b5_lib.CHERRY_DB`） |
| 注入配方 | CDP 9344 的 5184 page；`textarea` 原生 setter + `input` 事件 + 0.5s + `Enter` keydown（母本 `_smoke_inject.py`/f13_b3_lib 范式）；`fill=FILLED` / `fire=ENTER_SENT` |
| 复用与 patch | import `f13_b3/b4/b4b/b5_lib` 后 patch：`cdp_page→9344/5184`、`CORE→4096`、`BRG→8770`、`EV_ROOT→本目录 evidence/`、`CHERRY_DB→dev-11 agents.db`；**未改 f13 源文件** |
| 提示词（两轮同一母本 + 唯一 marker 后缀） | `请用 task 工具委派一个 eureka 类型子代理，任务：读 d:/eureka_agent/STARTUP.md 前 5 行，并只回复第 1 行内容。（本轮验证标记 <MARKER>）` |
| 资源门 | 两轮起始 avail = **10960MB / 10237MB**（≥6144MB）；单轮 elapsed **35.3s / 36.9s**（≤300s 硬上限）；无 spawn 子进程（无窗纪律不适用）；循环均内建 deadline |
| 共享面操作 | **零**（仅经 HTTP 只读/提示词通路与 CDP 只读 DOM 查询） |

---

## 三、两轮数字链

| 轮次 | 本地时间 | marker | parent session（运行时 marker 解析） | elapsed | 核子会话 | DB 子行 | rings A/B/C/D/E | verdict |
|---|---|---|---|---|---|---|---|---|
| run1 | 2026-10-18T16:08:21 | `F24B03-run1-1792310901-26868` | `ses_eb564517bffec2v01jFfXtA1Ev` | 35.3s | `ses_eb1f1e40dffeGWvmqEycmqGXoO`（eureka，parentID=父） | `session_1792310910027_nmamb0le9`（agent_session_id=子） | 绿/绿/绿/绿/— | **green** |
| run2 | 2026-10-18T16:09:02 | `F24B03-run2-1792310942-3748` | `ses_eb564517bffec2v01jFfXtA1Ev`（同上，UI 复用同一会话） | 36.9s | `ses_eb1f13c4dffeT5H81a6I86SFGp`（eureka，parentID=父） | `session_1792310952966_39k39wpj5`（agent_session_id=子） | 绿/绿/绿/绿/— | **green** |

> parent sid 由「注入 marker 在核用户消息中可检索」在运行时解析（`parent_locate.hit=user_text`），**未硬编码**；两轮 UI 均注入到同一在显会话（dev-11 当前 UI 会话）。

---

## 四、逐环判据（A–E）

**A 环 —— 注入与事件流**（绿）
- 注入动作：`ta_count=2`（可见消息输入框 + 隐藏镜像），`fill=FILLED`，`fire=ENTER_SENT`；
- marker 核侧可检索命中 **1/1**（run1、run2 各 1；`marker_hits=1`），用户消息 created 落在 t0 窗口内；
- 核日志：无 `permission` asking 行（`ask.lines=[]`，`GET /permission=[]`）。

**B 环 —— 会话状态迁移 / 父子链 / 回传**（绿）
- `parent_done=true`（两轮）；父消息末尾为 assistant 文本，无 running/pending 工具；
- 父会话 task part 在场且 `status=completed`；`output` 为 `<task id="ses_..." state="completed"><task_result># STARTUP.md——Eureka Agent 启动与重启指南</task_result></task>`；
- 父会话最终 assistant 文本明确返回子代理 task_id 与第 1 行内容（两轮均含 `task_id` 与首行）。

**C 环 —— 账本/治理/核真值（三方对账）**（绿）
- 核 children（`parentID=父` 且 `created≥t0-2.5s`）：run1=1、run2=1（子代理 `agent=eureka`，title `读STARTUP前5行 (@eureka subagent)`）；
- agents.db：按 `agent_session_id` 精确命中 **1/1**（两轮）；子行 `parent_session_id=session_1792242232918_8o7n2dyax`（= 父会话的 cherry 登记行 id），父登记行存在（F6-γ/环同源成立）；
- **出生→登记时延**：run1 核 created `08:08:29.938Z` → DB updated `08:08:30.027Z`（≈89ms）；run2 `08:09:12.882Z` → `08:09:12.966Z`（≈84ms）——D1 终态「登记失败告警」口径下无分叉；
- U1 `events.jsonl` / submission 账本 delta = **0**（task 直连委派不属于治理上交路径，符合路径语义；本环登记同源以 agents.db 为准）；
- **K2C = 0 / 0**；**C2K（幽灵）= 0 / 0**（窗口命中行归因见 §五）。

**D 环 —— UI 呈现 + 子会话内容取证**（绿）
- 子会话 assistant 文本（核真值）：`# STARTUP.md——Eureka Agent 启动与重启指南`（与 `STARTUP.md` 第 1 行逐字一致；`startup_hit.full=true`，两轮一致）；子会话 `done=true`；
- 主线委派块（`gov-block--delegated-block` / `[data-gov-block="delegated-block"]`）计数：run1 baseline 1 → post 2（**+1**）；run2 baseline 2 → post 3（**+1**）；`doneText`（「治理锚点已写入」）同步 1→2→3；`在委派区查看` 按钮在场（`dlgBtn=true`）；`writingText=0`（无悬挂运行标记）；
- 侧栏委派区 canonical 探针（f13 `DELEG_ZONE`）：`found=false` 且 `sessionsPanelMounted=true`——**观测差异**（选择器以英文 `Delegated` 文案过滤；当前视图 `#/agents` 下未命中该容器）。数据面（核∪DB）一致、主线委派块与入口在场，故不判红，登记待 B03-D07（子视图/委派区进入与返回）复验。

**E 环 —— 导出**：**—**（本案不触发导出；按 B-03 口径不适用）。

---

## 五、三方对账口径与归因（§4.14 · D1 终态）

| 口径 | run1 | run2 | 归因 |
|---|---|---|---|
| 核 children（t0 差分） | 1 | 1 | 本轮各 1 个（parentID=父） |
| DB 按 `agent_session_id` 命中 | 1 | 1 | 与核一一对应 |
| **K2C**（核有 / DB 无） | **0** | **0** | — |
| C2K 窗口行（DB 有 / 本轮核 children 无） | 1 | 2 | **全部归因**：为**前序轮次同父产物**（`ses_eb1f3154…` 预跑轮；`ses_eb1f1e40…` 即 run1），逐条 `kernel_present=true` 且 `kernel_parentID=父` → 非幽灵、非删除账 |
| **C2K 幽灵**（DB 有 / 核无） | **0** | **0** | — |
| UI 委派块计数（主线） | +1（1→2） | +1（2→3） | 计数增量与核 children 增量一致（1:1） |

**未归因项**：**无**。

---

## 六、器械自检与红先证（每轮均执行）

**器械自检（§4.13 观测动作发生性）**

| 类 | 判据 | run1 | run2 |
|---|---|---|---|
| 注入类 | marker 核侧可检索命中 ≥1 | 1 | 1 |
| DOM 类 | `textarea` 命中数 > 0 | 2 | 2 |
| 运行时父源 | parent sid 由 marker 运行时解析 + 端口来自 `runtime_ports_dev-11.json` | 成立 | 成立 |
| 资源类 | avail ≥6144MB + 单轮 ≤300s | 10960MB / 35.3s | 10237MB / 36.9s |

**红先证两跑制（`b03_redproof.py red|green <run>`）**

| 轮次 | RED（反事实断言，期望 AssertionError） | GREEN（真实断言） | 结论 |
|---|---|---|---|
| run1 | `children_应_0` / `db_rows_应_0` / `parent_应_未done` / `child_文本_应_无STARTUP首行` / `marker_核侧_应_0` **全部 raised=True**；变异证据（children/DB/回传/子文本/marker 清空）→ 合取判据 False | 7 项核心判据全 True | **两跑均成立** |
| run2 | 同上，全部 raised=True；变异 → 合取 False | 7 项全 True | **两跑均成立** |

> 红证记录：`evidence/redproof_run1.json`、`evidence/redproof_run2.json`（含 `counterfactual_asserts`、`mutated_judge`、`mutated_conjunction_false`）；明文原则：K2C/幽灵两项在「无子会话」时属真空真，故变异红证以**合取判据**为准（与主案 `c_ok = children≥1 且 K2C=0 且 无幽灵` 同口径）。

---

## 七、与 f13 历史基线对照（CS-12 语义）

| 维度 | f13 case25 run2（2026-09-23） | 本批（2026-10-18） |
|---|---|---|
| task 权限 | **ask**（`permission=task patterns=["eureka"]`，经 legacy `/permission/{rid}/reply` 批准 200） | **allow 直通**（eureka agent `task: {"*":"allow"}`；核日志无 asking、`/permission=[]`；请求原文=无） |
| DB 登记 | `db_children_of_new=[]`（懒登记缺口） | **K2C=0**（`agent_session_id` 精确登记，出生→登记 ≈84–89ms） |
| 子会话文本 | 首长行命中 | 逐字命中 STARTUP 第 1 行（两轮） |
| 委派块呈现 | 主线 SUBAGENT 块（f13 勘察） | 主线 `gov-block--delegated-block` +1/轮、done 态、入口按钮在场 |

> 结论：CS-12 的「核有 / DB 无」历史缺口在 D1 终态口径下未复现；ask 分支属历史配置形态，本批按现行配置直通（ask 处置代码路径已装载但未被触发，端点核实记录见 `evidence/kernel_endpoints_verified.json`）。

---

## 八、本批未执行子案登记（后续追加批）

> 依据：本轮指令「聚焦 CS-12；其余如可低成本追加则追加，否则显式登记」。以下均**未执行**，不得视为已覆盖：

| 子案 | 映射 | 状态 | 备注 |
|---|---|---|---|
| 嵌套委派（parentID 链 主→L1→L2） | B03-D06 / CS-13 | 本批未执行 | 复用 `f19_live/e8nest_construct.py`（需 P-N2 外层 300s 强杀收口）；另需核实 eureka 子代理 `task` 可用性/深度语义 |
| 并发委派（children 计数 + parentID 链、零串扰） | B03-D04 / CS-14 | 本批未执行 | `f13_b5_case33/34` 复用（经本目录同款 patch 层） |
| 异步长挂 / 恢复推进 | B03-D05 / CS-15 | 本批未执行 | `f13_b5_case35/36/37`；注意 §4.16 单轮 ≤5min 与 DUT 长任务边界 |
| 二次召回 / 补发（E28 族） | B03-D10 / CS-19-a | 本批未执行 | 本批 run1→run2 为**同父二次注入**之弱证据（各新增 1 子会话、无重复注册/无重复渲染），不替代 CS-19-a 专项 |
| 委派区进入/返回（子视图） | B03-D07 | 本批未执行 | 本批 `DELEG_ZONE found=false` 观测差异建议在该案复验 |
| 其余（D02/D03/D08/D09/D11） | CS-16 等 | 本批未执行 | 按 runbook §2.3 资产复用 |

---

## 九、产物清单与复算命令

**产物**

| 路径 | 内容 |
|---|---|
| `test_reports/f24/channelB/delegation/b03_delegation.py` | 主案探针（自包含；f13 库复用 + 本地 cdp_page/DB/EV patch；单轮 deadline 290s；marker 父解析；三方对账；ask v2/legacy reply） |
| `test_reports/f24/channelB/delegation/b03_redproof.py` | 红先证两跑制（red/green；反事实断言 + 变异数据判负） |
| `test_reports/f24/channelB/delegation/case_results.json` | 两轮数字链 + 逐环判据 + 自检 + redproof（按 run 合并） |
| `test_reports/f24/channelB/delegation/evidence/run1.json` / `run2.json` | 单轮全量证据（注入/ask/父子链/DB/DOM/子会话文本） |
| `test_reports/f24/channelB/delegation/evidence/redproof_run1.json` / `redproof_run2.json` | RED/GREEN 两跑记录 |
| `test_reports/f24/channelB/delegation/evidence/kernel_endpoints_verified.json` | 核 permission reply 端点/载荷核实（v2 + legacy） |
| `test_reports/f24/channelB/delegation/summary.md` | 本文件 |

**复算命令**（cwd=`d:\eureka_agent`）

```powershell
python -X utf8 test_reports/f24/channelB/delegation/b03_delegation.py run1     # 单轮 ≤300s
python -X utf8 test_reports/f24/channelB/delegation/b03_delegation.py run2
python -X utf8 test_reports/f24/channelB/delegation/b03_redproof.py red   run1
python -X utf8 test_reports/f24/channelB/delegation/b03_redproof.py green run1
python -X utf8 test_reports/f24/channelB/delegation/b03_redproof.py red   run2
python -X utf8 test_reports/f24/channelB/delegation/b03_redproof.py green run2
```

**数字链终态（复算对齐值）**：`kernel_children=1 / db_rows=1 / K2C=0 / C2K_ghost=0 / rings ABCD=green / E=— / verdict=green`（run1、run2 同）。

---

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：核实环境事实面（9344 CDP / 5184 page / 4096 核 / 8770 桥）→ 读头核实核 permission reply 端点（`/doc` + protocol 源码）→ 写主案探针（f13 库 patch 复用）→ 红先证脚本 → 执行 run1（green 35.3s）→ 修正自检字段后重跑 run1（green 35.3s）→ 执行 run2（green 36.9s）→ 红先证 red/green 两跑（4 次，全过）→ 汇总。
- **(2) 交接状态**：**CS-12 已闭合（绿，两轮 + 一次预跑）**；其余子案 = **本批未执行（后续追加批）**，见 §八。三值 = **已闭合**（仅限 CS-12 主案）；无人为 hide 的未归因项。
- **(3) 最终结果**：两轮全绿；三方对账 K2C=0 / C2K 幽灵=0（窗口行全部归因）；子会话逐字回传 STARTUP 第 1 行；UI 主线委派块 +1/轮且 done 态；ask 未触发（task=allow，端点已核实备装）；自检与红先证记录齐备（见 §六）。
