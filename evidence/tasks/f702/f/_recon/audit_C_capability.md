# F702 面-C「能力内建与子代理面」· 独立二次检查叶（只读）· 审计

> **角色**：独立二次检查叶（只读），非面-C 自审；只核不写、不跑测试、不起进程、不连端口。
> **对象**：F702 面-C（`03-capability-strategy/`）B2/B4/B5/B6/B7；核实「5/5 机制级闭合」是否真、有无假 PASS/缺口。
> **方法（诚实边界）**：**未执行** `verify_all.py`/各 `probe_b*.py`、**未连** truth DB/端口、**未起栈**——故本审计**不复跑 oracle**，而是**读证据工件 + 读现码交叉核对**：证据是否自洽、判据是否可红、声明是否与工件/代码一致。凡"真"指"证据存在且与代码一致、非伪造"，**不等于**我亲自重跑了真值库复算。
> **产出落点**：`test_reports/f702/f/_recon/audit_C_capability.md`（本件；未改任何面包/证据/产品码）。
> **依据**：`03-capability-strategy/{face-spec,face-checklist,face-tasks,face-topology,INDEX_f}.md`、`test_reports/f702/b/**`、`live_fullstack_{,redo_}20261126/FINDING.md`、`_fs_harness/verify_all.py`、`modules/模块i_EurekaProkaryon/session/{builtin_tools,execution}.py`、`test_task_bash.py`、`test_governance_file_tools.py`、`test_a1_model.py`、协同锚点 `20261126_模块0_F702面C面B_sessionkind与spawn去重协同.md`。

---

## 〇、一句话结论

**5/5 是"真"的——不是假 PASS**：B2/B4/B5/B6/B7 的 RED 核心在**真核+真模型+真提示注入+事件账本 oracle**下取得决定性 PASS，且证据/判据/现码三方一致、有可红的反事实（非恒真）。但**"5/5 已闭合"是"机制级/定向全栈 live PASS + 显式残余登记"，不是"技术全绿/全四类/全崩溃场景的真绝对闭合"**。主要缺口不在"造绿"，而在**文档口径漂移**（若干 anchor 仍写过时的"OS 拒绝/待落/prompt 未做"）与**三点残余仍开**（B7 三类 no_producer + gov spawn 去重、B4 进程级硬崩溃孤儿、B6 async 跨父回合）。

---

## 一、逐点「声明 vs 证据 vs 真伪」

> 证据根：`test_reports/f702/b/b{n}/live-fs-*/`（决定性 run）、`b{n}/unit-evidence.md`；复核器 `_fs_harness/verify_all.py`（只读 `truth_eureka.db mode=ro`）。现码：`session/builtin_tools.py`、`session/execution.py`。

### B2 — 完整开放 shell + public 工具层保护

| 项 | 内容 |
|---|---|
| 声明 | 任意命令可执行、无审批门/沙箱/命令解析拦截；`public/` 保护=**工具层拒绝+引导 Geass(s0601)**（人类 2026-11-26 裁决，**非 OS 硬只读**）。三值 `已闭合（全栈 live PASS）`。 |
| 证据（工件） | `b2/live-fs-20261126T094832Z/b2_metrics.json`：`bash tool.call`×3、`tool.result`×3，stdout 命中唯一 marker `B2_FS_LIVE_OK_1795686512`（seq5/14）、第二发 `B2_SHELL_OPEN_*` 命中 → **真 subprocess 执行**；`approval_gate_signals=[]`、terminal=completed。`test_governance_file_tools.py::test_public_write_rejected_guides_to_geass`（param 覆盖 eureka/general/GN-004/Homura）真断言：`ok=False`+`path_not_allowed`+detail 含 `Geass`&`s0601`+文件未产生。 |
| 证据（现码） | `_run_bash` = `subprocess.Popen(command, shell=True)`，仅 halt/timeout，**无 allowlist/approval**（`builtin_tools.py:570-631`）。`_run_write` 对非 Geass 写 `public/**` 返回 `path_not_allowed`+引导"经 Geass（s0601）/governance_submit"（`:499-511`）。 |
| 真伪判定 | **真（非假 PASS）**。但**仅限"重裁后判据"**：原始 V3 判据写"public **OS 只读**"，GN-004 曾实测 ACL `Authenticated Users:Modify`→OS 只读**不成立**；人类 2026-11-26 显式改判为工具层拒绝+引导，B2 才成立。 |
| **文档漂移（缺口）** | `face-topology.md §二/§六`、`INDEX_f.md §二` **仍写"public 写 OS 拒绝 / public 只读仍 OS"**，与已更新的 `face-spec INV-C-1`/`face-checklist` 矛盾 → 读者若按 topology/INDEX 判据会误以为 OS 只读成立。`face-tasks.md` B2 行"prompt 全栈 live 未做（机制已证）"**过时**（v5 已做全栈 prompt live）。 |

### B4 — 父停止→子孤儿中断

| 项 | 内容 |
|---|---|
| 声明 | 异常分支 child interrupt；孤儿=0。`已闭合（全栈 live PASS）`。 |
| 证据（工件） | `b4/live-fs-20261126T100538Z/b4_metrics.json`：父 `interrupt` 于父 bash 在途（111ms 内）注入 → 父 `interrupted`(…566303) → 子 `interrupted`(…566363，+60ms) → `orphans=[]`；attempt1 miss 如实保留（未伪绿）。 |
| 证据（现码/单测） | `_halt_watcher`（daemon，阻塞 `parent.halt.wait()`，无 busy loop）→ 遍历在途 child `_safe_interrupt`（`builtin_tools.py:651-690`）；`test_parent_halt_interrupts_all_async_children_no_orphans` 真断言 child 终态 interrupted + 登记表清空。 |
| 真伪判定 | **真（机制场景内）**。**残余仍开**：父**进程级硬崩溃**（executor 进程死亡）时 in-process daemon 无法执行 → 超进程内 daemon 的孤儿（登记，`builtin_tools.py:62-67`）。 |

### B5 — 嵌套深度=契约

| 项 | 内容 |
|---|---|
| 声明 | 实际深度=契约 maxDepth；`maxDepth` 漂移消除（public 默认 0 vs 核默认 2）。`已闭合（全栈 live PASS）`。 |
| 证据（工件） | `b5/live-fs-20261126T095802Z-att2/b5_metrics.json`：父(d0)→子(d1)→孙(d2)，链 parentID 正确，`measured_depth=2`；`task_depth_exceeded_hits=[]`；`contract_max_depth.raw=0`（`properties.defaults.properties.maxDepth.default`，0=不设上限）。att1 模型未嵌套如实记 UNDECIDABLE。 |
| 证据（现码/单测） | `_effective_max_depth`=env(数字,含0) > public `properties.defaults.properties.maxDepth.default` > None；0/None=无上限；超限 fail-loud `task_depth_exceeded` 不建 child（`builtin_tools.py:708-748, 810-815`）。**无硬编码"核默认 2"**。`test_task_contract_nested_default_max_depth_enforced` 用 maxDepth=1 → depth2 fails-loud，**专测嵌套读路径**。 |
| 真伪判定 | **真（但 live 证据区分力有限）**：**depth=2 在"契约0=无限"与"旧核默认2"下都会 PASS**，故仅凭 live depth=2 **不能单独证伪"核默认2漂移"**；漂移消除由**现码（读 public 契约、无硬 2）+ 单测（maxDepth=1 强制生效）**坐实。属证据强度 nuance，**非假 PASS**。 |

### B6 — task 默认异步 + 同步开关

| 项 | 内容 |
|---|---|
| 声明 | 默认臂父释放/fan-out>1；同步开关臂一致；迁移/回滚证据（V4=B）。`已闭合（全栈 live PASS）`。 |
| 证据（工件） | `b6/live-fs-20261126T100427Z/b6_metrics.json`：单 prompt 3×`task` tool.call（seq5/6/7），3×`tool.result` `arm=async,status=running` 延迟 27/43/57ms，`fanout_degree=3`、`sync_blocked=false`，3 子 `session.created` 均 parentID=父。 |
| 证据（现码/单测） | async 缺省 = 创建+prompt 即返回 `{child_session_id,arm:async,status:running}`（`:866-874`）；sync 开关=`EUREKA_TASK_ASYNC_DEFAULT=0`（`:643-648, 876+`）。`test_task_default_async_fanout_exceeds_one`（fanout>1/父释放<3s）、`test_task_async_default_returns_running_and_registers` 真断言；红先证"sync arm 阻塞2.02s→AssertionError"。 |
| 真伪判定 | **真（async 臂）**。**残余仍开 2 项**：① async 臂**不回取 child 终文**（父只拿 running，需父按 child_session_id 自取——V4=B 设计后果）；② `execution.py:_terminate_locked` **任何终态（含 completed）无条件 `sess.halt.set()`**（`execution.py:1888-1900`，已核现码）→ **async 子只存活父回合内**，"派长异步任务→结束回合"拿不到结果（与 B4 halt→interrupt 有张力，待 owner 确认是否预期）。**证据缺口**：acceptance 写"同步开关臂一致 + 迁移/回滚证据"，实际 **sync 臂仅单测（env=0 + 既有用例），无 live；无独立"迁移/回滚"证据工件**。 |

### B7 — 结构化身份（parentID 主判据 + 四类入账）

| 项 | 内容 |
|---|---|
| 声明 | parentID 结构化；fork/branch/compact/spawn 四类入账；misattributed=0；树正确。`已闭合（全栈 live PASS）`。 |
| 证据（工件） | `b7/live-fs-20261126T095619Z/b7_metrics.json`：子 `session.created` `parentID`(top+info)==父 且 `session_kind`(top+info)=="spawn"；child depth=1；`misattributed_entry_count=0`；四类探针 `fork/branch/compact=no_producer`、`spawn=produced`（`builtin_tools.py:832`）。 |
| 证据（现码/单测） | 生产者侧：`_run_task` create metadata 带 `session_kind="spawn"`（`:824-833`）。投影侧（面-B）：`execution.py:750-836` 合法 kind → `created_data.session_kind`+`info_block.session_kind`（add-only，缺省不写；`test_a1_model.py::test_session_kind_projected_to_info_and_data_when_spawn`）。合成器：`u0_task_subagent_synthesizer.py` parentID 为主、title 降兜底、四类分类；ledger `admit_session` 四类。单测 `test_task_creation_metadata_carries_session_kind_spawn`、synth/ledger 29/23 passed。 |
| 真伪判定 | **部分真（关键缺口）**：**"四类入账"实际只有 `spawn` 取得 live/全栈证据**；`fork/branch/compact` prokaryon **无生产者** → `UNDECIDABLE(no_producer)`（如实登记，**未记 PASS**）——这一点 anchor 正文诚实，但 **checklist §二 把 B7 点信号写成"四类入账 → 已闭合（全栈 live PASS）"是口径夸大**（全栈只证 spawn）。 |
| **文档漂移（缺口）** | `face-tasks §三`/`face-checklist`/协同锚点 §十二 **仍写"R-1-b（面-B 投影 info/data 顶层）待落"**，但**现码已落**（`execution.py:832-836`）+ 单测 + live 工件 `session_kind(top+info)=spawn` 均证明 R-1-b **实际已完成** → 该残余应标"已落/待正式复核"，不应再挂"待落"。 |

---

## 二、面-C 面级三值裁定

**`已闭合（机制级 / 定向全栈 live PASS，残余登记）`——成立，但须精确化，不是"技术全绿"。**

- **成立的根据**：5 个 RED 核心各自有 (a) run-scoped 决定性 live 工件、(b) 可红先证/区分性单测、(c) 与现码一致；(d) 更有 `verify_all.py` 直读真值库的独立复算脚本（逻辑健全，`PASS` 谓词非恒真）。**未发现伪造 PASS/BLOCKED 冒绿**。
- **须精确化的边界**：① 5/5 是**定向场景**（bash echo / interrupt / depth2 / fanout3 / spawn）的真，不覆盖"全四类/全崩溃/跨回合"；② B7 四类只 live 了 spawn；③ B5 live 不独立证漂移（靠码+单测）；④ B2 是"重裁后"成立，原"OS 只读"不成立。
- **等级**：`已闭合（余项显式登记）` 可接受作为**机器可验证部分收口**；**不构成"绝对真闭合/技术全绿"**。

---

## 三、残余清单（是否仍开）

| # | 残余 | 现状（现码/工件核对） | 仍开? | owner |
|---|---|---|---|---|
| R-A | **B7 精确 fork/branch/compact refine**（需生产者 `session_kind`） | 投影管道（R-1-b）**已落码**（`execution.py:832-836`+单测+live）；但 prokaryon **三类无创建端点** → 仍 `UNDECIDABLE(no_producer)`，无可见 delta | **是（三类不可达，机制在、生产者缺）** | 面-B（生产者） |
| R-B | **gov spawn 去重**（R-2） | `u0_governance_consumer` 有 `_SPAWN_TOKEN_BY_CHILD`/`_SEEN_EVENT_IDS`，但**未见"与 B7 合成器 `task_<childId>` 跨源去重"落地证据**；prokaryon 后端不触发（gov spawn 省 parentID），**opencode 后端潜在双块** | **是（latent，后端切换前）** | 治理面 |
| R-C | **B4 进程级硬崩溃孤儿** | `_halt_watcher` 为 in-process daemon，进程死亡即消失；超进程外监督 | **是（设计边界）** | 面-B/架构 |
| R-D | **B6 async 不回取终文 / 子寿命受父回合约束** | 现码 `_terminate_locked` 任何终态 `halt.set()`（`execution.py:1900`）→ async 子仅存活父回合；async 终文不回父 | **是（语义待 owner 确认）** | 面-B |

> 另：**证据缺口**（非产品红）— B6 "同步开关臂一致 + 迁移/回滚证据" 仅单测、无 live/独立工件；B5 live 深度 2 区分力有限。**文档漂移** — topology/INDEX 的"OS 只读"、face-tasks B2"prompt live 未做"、B7"R-1-b 待落"均过时。

---

## 四、对 F702 进人类活测的门影响

**面-C 不构成进人类活测的硬阻塞。** 理由：5 个 RED 核心已在机器侧取得定向真 PASS（含真核+真模型+事件账本 oracle），残余 R-A..R-D 皆为**非 RED 核心**（三类 no_producer / 后端 latent / 设计边界 / 语义待确认），已显式登记、不伪造绿。

**但进人类活测/签认前须做两件低风险收尾（不影响门开）：**
1. **修正文档漂移**（防误导人类）：topology/INDEX 的"OS 拒绝/OS 只读"→改为"工具层拒绝+引导 Geass"；face-tasks B2"prompt live 未做"删除；B7"R-1-b 待落"→"已落、待正式复核"；checklist B7"四类入账"→标注"仅 spawn live，其余 no_producer"。
2. **残余可见性**：R-A..R-D 在人类 md/篮子与 current-note 保持可见（尤其 R-B 后端切换前、R-D 长异步语义），不得以"5/5 PASS"压平。

---

## 五、自检（本审计叶）

- 只读核对：读证据工件 + 读现码 + 读单测；**未写产品/未改面包/未跑测试/未起进程/未连端口**；唯一写入=本文件（面-E 侧 `_recon/`，非产品面、非他面证据）。
- 诚实边界：未亲自复跑 `verify_all.py`/probe，故"真"= 证据自洽+与码一致+判据可红，**非**我重跑真值库复算。
- 四值纪律：未把残余/`no_producer` 写成 PASS；未把机制级写成技术全绿。
- 回退点：仅新建本文件；回退=删除本文件，无其他副作用。
