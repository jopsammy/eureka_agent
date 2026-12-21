# R17-TREE-FIX 报告（新中层，独立）· 2026-11-20

> 目标：把集群树 UI/消费链修到 live 真实新 root 可测（`node≥10 / label>0 / root_k / root_busy`，停止后终态 DOM 可见）。
> 不跑 R17 全量 n≥21；不宣称 `<300ms` / `D_total` / R17 重跑完成。
> 纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证。

## 0. 一句话结论

**TREE_READY（树可测）。** 真实新 root 在 offset-77 live 达到 `node=10 / label=2 / root_k 已解析 / root_busy=true / 停止后 root 终态 DOM 可见`。
**关键归因：先前 `9/0/root_k=null/root_busy=false` 不是 C2 收窄、也不是树生成本身，而是测量配方（probe env 默认端口/DB 错、leaf ping 过长导致树在 100s 窗内未建完）。** 修正配方后，**产品 renderer/main 零改动**即可测。

## 1. A/B 归因（**非同 root / 非同实例**——见限制；C2 ON vs OFF）

| 臂 | case | root | node(max) | label@gate | root_k | root_busy | t_ui_root | D_total | inner |
|---|---|---|---|---:|---|---|---|---:|---|
| C2 ON（产品默认） | `tf-d03-c2on-fast` | `session_1795158427558_7jyjev3ui` | **10** | **2** | `ses_5vay…` 已解析 | **true** | **valid** | 1310.6ms | PASS |
| C2 OFF（legacy 覆盖） | `tf-d05-c2off-fast` | `session_1795158754067_pqr07n9bd` | **10** | **2** | `ses_f2t2…` 已解析 | **true** | 有值 | 1676.4ms | UNDECIDABLE(terminal_ingress=0；且 stop 后核侧无 terminal/继续扇出) |

- **窄义结论（证据支持）**：**C2 ON 本身即可达到 10/2/root_k/root_busy** ⇒ 先前 `9/0/root_k=null/root_busy=false` **不能归因到“C2 ON 收窄”**。静态勘察同向（C2 只影响子节点状态通知，不参与 node 发现/label/root_k/root_busy）。
- **强义结论（证据不支持，**不宣称**）**：两臂**不是同 root / 同实例**（d03 `pid=31216/kernel=14996`，d05 `pid=29928/kernel=12536`，中间整栈重启；见 `evidence/stack_restart.log`）。因此不能宣称“C2 无影响/两臂等效”。
- **d05 的 stop 语义 = 当前不可判定，不是单纯器械差异**：truth DB 中 `ses_f2t2…` 无 `session.terminal`，且点击停止后仍创建 `TREE-C3/C3G*/TOPUP-*`，DB 子树 10→23（GN-004 OBS-2）。本报告不把它记作产品红/绿；C2 OFF 的停止语义需单独立项拆分。
- 产品默认 C2 ON 保留；C2 OFF 只作对照。

## 2. 根因（先红后绿：配方错 → 树可测）

| # | 根因 | 证据（file:line） | 修复 |
|---|---|---|---|
| R1 | 现场探针 env 默认指向**非 per-offset** 的桥/核/DB：`bridge=8781 / kernel=23342`；`R155F_AGENTS_DB=arms/clean/userData/Data/agents.db`（4 行基库）；`F34_KERNEL_DB=arms/clean/kernel-data/truth_eureka.db`（4096B 空库） | `timing_decomp_r17.py:45-49`；`build_tree_r17.py:48-58`；`r17_rerun3/_harness/batch_driver_r17r3.py:181-183`（只 setdefault 两个 R17_*，未传 offset/DB） | 显式传 `R17_BRIDGE_PORT=8788 / R17_KERNEL_PORT=23349 / R155F_AGENTS_DB=instances/dev-77/userData/Data/agents.db / F34_KERNEL_DB=kernel-data-77/truth_eureka.db` |
| R2 | `db_nodes` 读**硬编码基库**（4 行）→ `dbn=0` → `refresh_trigger` 不触发（除非 `R17_PANEL_REFRESH=kernel`） | `build_tree_r17.py:48` + `agents_db_tree():165-188` | 用 `R17_PANEL_REFRESH=kernel` 以核新会话数触发面板刷新；`dbn` 作为残差（harness 内建） |
| R3 | 树构建 workload 过慢：`leaf_ping_n=10`（≈9s/叶）使 10 节点在 ~100s 窗内未建完；窗结束时 kernel 已 11 会话但 DOM 仍 9 | `stop_pilot_r17.py:172-175`（v2 prompt）+ 实测 d02：`knew=9`、最后会话在 probe 结束后才创建 | `--leaf-ping-n 2`（root_ping 仍 70s 保 root busy；**不改 gate**） |
| R4 | `label_count` 在 compact 浮窗恒 0；`>0` 需 fullscreen，而 fullscreen 仅在 `node≥10 ∧ root_busy` 时进入 | `stop_pilot_r17.py:446-458` | 树达 10 后自动进 fullscreen（已生效，label=2）；不降 gate |

> 红先证：d01（env 缺 bridge/kernel）→ `BLOCKED(preflight: bridge_healthy…)`；d02（env 全、leaf=10）→ `max_node=9 / root_k 解析但 label=0 / gate_not_reached`；d03（env 全、leaf=2 + `R17_PANEL_REFRESH=kernel`）→ **PASS 10/2/root_busy/t_ui**。
> **限制（GN-004 OBS-5）**：d02→d03 **同时**改了 `leaf_ping_n 10→2` 与 `R17_PANEL_REFRESH=kernel`（d02 `panel_refreshes=None`，d03=7），**不是单变量消融**；“变量隔离”不成立。根因归属（env 错 / leaf 过慢 / 刷新缺失）为合取，不拆分单因。

## 3. 三源对账（valid 样本 d03：`session_1795158427558_7jyjev3ui` / `ses_5vaykr6j5vzbt7alaoinp35u`）

| 源 | 结果 |
|---|---|
| agents.db（`instances/dev-77/userData/Data/agents.db`） | 子树 **11 行**（root + 10）；root `agent_session_id = ses_5vay…`（停止后已落库） |
| kernel `/session`（23349） | root 在；后代 **10**；root 有 `session.terminal(reason=interrupted)` |
| DOM（集群树面板） | `node_count=10`、`label_count=2`、`root_busy=true`、`pause_present=true`、fullscreen entered |

> **11 / 10 / 10 差额可解释**（GN-004 复算）：DB 第 11 个后代 `session_1795158484510_to0q6pgau`（TREE-C3）`created_at=…484510ms`，晚于 `t_stop=…483895.8` **614ms**，故停止时 DOM 快照 10（root+9）不含它；三源一致。
> `poll_trace_summary.max_label=0` 是 trace 在 fullscreen **之前**追加的顺序产物；fullscreen 后 `last_poll.label_count=2`（`stop_pilot_r17.py:437-456`）。**label 已达成，不应据 max_label 判未达成。**

## 4. 停止后终态 DOM

- d03：`t_ui_root` **valid**（`product_kpi.valid=true`），按 root 终态 flip 计；`D_total = A_main 487.2 + B_render 823.4 = 1310.6ms`（恒等式 abs_err=0）。
- **不宣称 `<300ms`**；本轮只证明“终态 DOM 可见 + 树可测”。1310.6ms 为产品当前实测值（非 R17 KPI 判定）。

## 5. 产品 / 写面

- **产品 renderer / main：零改动（mtime 级证据，非字节级）**：`cherry-studio-v1.9/src/{renderer,main}` 在任务窗口内无写入；但仓无 git 提交、cherry 未被跟踪，**无法字节级证伪“替换后还原”**（GN-004 OBS-11）。产品零改动按 mtime + 本线程未调用任何产品编辑动作陈述。
- 写面：`test_reports/r17_tree_fix/**`、`.trae/specs/r17-dtotal-under-300/{note.md,tasks.md}`、`.trae/documents/20261120_模块0_R17集群树可测修复.md`。
- **未写** `test_reports/r17/{REPORT.md,GATE.json}`（先前声明已更正；GN-004 OBS-9）。
- 未写：`public/**`、核、桥、`start_dev.py` / `launch_dev70_r17.py`、`current-note.md`、offset-59、共享核桥。
- 共享面：23336/8770/8779/23333 未由本线程启停；`stack_stop.log`（15:10:56）`verdict=FAIL` 的唯一原因是 `record_only_unchanged.23333=false`（外部 owner 变化，非本线程操作）；`stack_final_stop.log`（15:20:05）`verdict=PASS / residue=[]`。

## 6. 残差（不掩盖）

1. **产品残差 H-M1**：长回合首回合在飞窗内，UI root 行 `agent_session_id` 为空，核镜像行另立（`EurekaAgentService.ts:1280-1297` 仅 emit init；`SessionMessageService.ts:314` 回合末才 persist；`SessionService.ts:1328+` 镜像登记）。本树门用 nonce 解析 root_k，未受阻塞；但若消费者直接读 DB 映射，会在窗口内得到 null。**建议另立支线修（持久化时机），不在本任务擅改。**
2. **探针残差**：`build_tree_r17.py:48` 的 `CHERRY_DB` 仍硬编码基库 → `db_nodes=0`（本报告用正确 DB 独立对账）。属 harness 缺陷，可在干净 R17 前修。
3. **C2 OFF stop 语义 = 当前不可判定**（不是单纯器械差异）：d05 truth DB `ses_f2t2…` 无 `session.terminal`，且 stop 后仍创建 `TREE-C3/C3G*/TOPUP-*`（DB 子树 10→23）。`terminal_ingress_gt0=false` 只是其中一个信号；成因需单独立项拆分（产品停止语义 vs prompt 补偿扇出）。**不记产品红/绿。**
4. **稳态性未建立**：d03/d05 的 `node=10` 均为 **1 次 poll** 命中（`polls_with_node_ge_10=1`），且 trace 存在 `node=1↔10` 振荡（探针 close/open refresh 自扰；`stop_pilot_r17.py:404-405` 自述）。本报告只宣称“可测（one-shot valid）”，**不宣称“稳定出现”**。
5. **性能**：D_total 1310.6/1676.4ms，B_render 823/772ms 主导；`<300ms` 未判定，不在本任务范围。
6. 复跑配方：`R17_V2=1` 等 env 未进 case artifact（GN-004 OBS-8）；补充见 `test_reports/r17_tree_fix/RECIPE.md`。

## 7. 稳定性样本（真实新 root；C2 ON，leaf=2）

| case | node | label@gate | root_k | root_busy | t_ui_root | D_total | verdict |
|---|---:|---|---|---|---|---:|---|
| tf-d03-c2on-fast | 10 | 2 | 已解析 | true | valid | 1310.6 | **PASS（valid）** |
| tf-d05-c2off-fast | 10 | 2 | 已解析 | true | 有值 | 1676.4 | tree-gate 达；inner UNDECIDABLE(terminal_ingress=0) |
| tf-d04-c2off-fast | — | — | — | — | — | — | **BLOCKED(resource_avail_low)**：`avail_min=5919.1 < 6144`（15:08，首次 C2 OFF 尝试） |
| tf-d06-c2on-fast | — | — | — | — | — | — | **BLOCKED(resource_avail_low)**：`avail_min=6129.4 < 6144`（before 6458.5）；已运行至第 25 个 poll（node=2/busy_n=2）后被资源门 mid-run 杀掉 |
| tf-d07 | — | — | — | — | — | — | 未跑（资源门持续 <6144，按 §4.16 停手，不叠加负载） |

> 稳定性样本受系统 `avail` 门约束（≥6144MB）。本轮 1 valid（d03）+ 1 C2 OFF tree-gate（d05）；d04/d06 均 `BLOCKED(resource)`（avail_min 5919.1 / 6129.4），d07 未跑；未硬闯、未伪造。

## 8. 证据落点

- 主证据：`test_reports/r17_tree_fix/measure/cases/{tf-d03-c2on-fast,tf-d05-c2off-fast}/timing_decomp.json`
- F40 适配器：`test_reports/r17_tree_fix/measure/cases/f40_*/**`
- 日志：`test_reports/r17_tree_fix/evidence/{bringup_*,stack_*,diag_*}.log`
- 静态勘察：`test_reports/r17_tree_fix/analysis/{A_renderer_chain.md,B_main_registration.md}`
- 组级契约：`test_reports/r17_tree_fix/GROUP_CONTRACT.md`
- 变更/归因档：`.trae/documents/20261120_模块0_R17集群树可测修复.md`

## 9. 判定

| 项 | 判定 |
|---|---|
| 真实新 root 树可测（1 valid） | **PASS**（d03：10/2/root_k/root_busy/t_ui；one-shot） |
| C2 ON vs OFF 归因 | **窄义成立**：C2 ON 本身可达 10/2/root_k/root_busy ⇒ 先前 null 不归因 C2；**非同 root/同实例，强义不宣称** |
| 根因 | **测量配方合取（env/DB + leaf ping + refresh）**；非产品树生成；单变量未拆 |
| 产品改动 | **无（mtime 级）** |
| 稳态性 | **未建立**（node=10 仅 1 poll；refresh 自扰振荡） |
| 稳定性 2–3 样本 | **BLOCKED(resource)**：1 valid + 1 C2 OFF tree-gate；d04/d06 BLOCKED（5919/6129<6144）；d07 未跑 |
| `TREE_READY` | **是（one-shot 可测）**；不宣称“稳定出现”/R17 全量/`<300ms` |

## 10. 台账（task_id 逐字）

| 节点 | task_id | 产物 |
|---|---|---|
| 叶 A（renderer 链静态） | `ses_e08468b0affevMSG33POfvj4fw` | `analysis/A_renderer_chain.md` |
| 叶 B（main/registration 静态） | `ses_e08466fbeffevxfheHNMG4R4HH` | `analysis/B_main_registration.md` |
| GN-004 独立观察 | `ses_e082ba15fffemC8v2L9AyemTlo` | 本报告 §12（CAUTION-PASS，无 HARD） |
| 本中层（TREE-FIX） | 由拉起方从 `task` 工具结果回填 | 本报告 + 证据 |

## 12. GN-004 独立观察与处置（CAUTION-PASS；无 HARD；1 项 SOFT_BLOCK 候选 SB-B）

- **SB-B 候选（闭合声明与证据不符）**：`tasks.md` 曾把 T2“C2 不是主因”记为 `已闭合`。**处置：已将 T2 降级为 `未闭合（窄义证据）`**；本报告 §1 同步改为窄义结论。
- **已修正**：OBS-1（非同 root）、OBS-2（d05 stop 不可判定）、OBS-4（one-shot/振荡）、OBS-5（非单变量）、OBS-6（d04/d06 事实）、OBS-9（r17{REPORT,GATE} 未写）、OBS-10（stack_stop FAIL 原因）、OBS-11（mtime 级）、OBS-12（max_label 顺序产物）。
- **保留为未独立验证（诚实边界）**：未复跑；offset-59/共享面是否被触碰无事后证据（仅自述）；d05 stop 后扇出成因 UNDECIDABLE；`label=2` 的节点身份未记录；产品零改动无 VCS byte-diff。
- **结论**：本组交付为 **CAUTION-PASS（独立观察）**；T1/T2 的闭合由主张者/人类裁决，本报告不宣称 GN-004“通过”。

## 11. 闭合口径

- 本报告只宣称 **R17-TREE-FIX 组级交付：树可测**；**不宣称** R17 全量、C0/C2 paired n≥21、`<300ms`、`D_total` KPI、干净 R17 重跑。
- 产品 renderer/main 零改动；修复落在**测量配方**（env/DB/leaf ping）与**探针触发**（kernel refresh）——这是本任务证据支持的唯一必要修复。
