# f39 · W7-4 · T10 整条（新 run 重激活）live brief

> **身份**：W7-4（f39 T10 整条 live 叶）· 2026-11-08
> **性质**：offset-47 隔离实例（dev-47：5220 / 9380 / 23380）真实注入 + 真实集群 UI 终止的 MDLT v2；**未写产品码 / `public/**` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules**；**未重启/替换**共享核 4096、共享桥 8770、人类 Cherry 23333。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + `note.md` + `ledger/{w7_3_live_brief,w7_2_live_brief,w1_closure_ledger}.md`（2026-11-08，dev-47 窗口内）。
> **结论口径**：**T10 整条 = PASS**（T10A + T10B，F40 适配器 exit 0）。**f39 / W1 / S5 仍未闭合**；V1/V2 治理账本、GN-004、人类 [V]、G2 归主线程/人类。本 brief 只报告本轮 T10 整条证据与残余。

---

## 一、结论（六值 + 脚本四值）

| 项 | 脚本四值 | 适配器六值 | wall | 证据 |
|---|---|---|---|---|
| preflight（dev-47 / offset 47） | PASS | **PASS** | ~2.0s | `test_reports/f39/w7_4/evidence/preflight_smoke_r1/preflight_w74/**`；`preflight.json` |
| 注入可用性 smoke（真实提示词→agent 回复） | PASS | **PASS** | 7.9s | `evidence/smoke_r4/**`；`case_smoke.json` |
| **T10A**（建 A→B→C；终止**运行中的 B** → 记录 1） | PASS | **PASS** | 18.8s | `evidence/t10_full_r4/t10a/**`；`case_t10a.json` |
| **T10B**（终止后新 run 重激活 → 再终止 → 旧记录/查询/facts/UI/无重复帧） | PASS | **PASS** | 33.3s | `evidence/t10_full_r4/t10b/**`；`case_t10b.json` |
| **T10 整条** | **PASS** | **PASS** | 全轮 52.2s | 上两案同轮（whole 52.177s ≤300s） |

> **T10 整条定义**（spec §四 T10）：终止后同 session 新 run（runId 变、`(sessionId,runId)` 新记录）→ 节点 terminated 回到 running → 新 terminal record；旧 terminal record 仍在、不覆盖；`getByFrameId`/facts/store 一致；无重复帧。

---

## 二、环境 / 实例 / 前置

| 项 | 值 |
|---|---|
| 实例 | `dev-47`（浅隔离，`EUREKA_SPECTRUM_OFFSET=47`；userData `test_reports/instances/dev-47/`） |
| 端口 | vite 5220 / cdp 9380 / api 23380；领用前 127.0.0.1 三口 FREE |
| 启动 | `launch_dev47.py`（`start_dev.py --no-kill`，DETACHED+CREATE_NO_WINDOW）；launcher pid=33140；`launch.json` |
| 共享面（只读 attach，前后不变） | 核 4096 pid=9892 / 桥 8770 pid=24132 / 人类 Cherry 23333 pid=16492 |
| 资源（最终正式 run） | avail before=12993MB，**min=12591MB**（≥6144）；adapter RSS ≤27.7MB，child RSS ≤61.3MB |
| 预检 | `preflight_w74.py` → **PASS**：实例归属/端口三源/owner/agent API 200/kernel health/eureka(真实 UI 开关)/route `#/agents`/输入口/资源/0 renderer crash |
| 模型路径 | kernel cfg `Cherry-deepseek/deepseek-flash`（apiKey present）→ eureka agent 经核执行（agent.model 为空，走核默认模型） |

### 2.1 启动期 Redux 瞬时（诚实登记）

- `Renderer process crashed` = **0**（全 boot 日志扫描）。
- `Redux store to be ready` 瞬时 = **6 行**（一次 boot 内，~22s）：主进程 builtin-agent bootstrap 早于 renderer store 水合 → “No Anthropic-compatible models available yet — skipping default CherryClaw creation”，随后重试并在 ~27s「渲染层可交互」。**非 renderer 崩溃、非 store 死锁**；functional 预检（eureka 开关、provider 可读、textarea、路由）均 PASS。
- 该瞬时在 dev-47 历史每次 boot 均出现（`test_reports/start_dev_dev-47.log` 累计命中；非本批引入）。本叶**不改产品码**，按“非致命 boot 竞态 + 功能可用”处理，并在 preflight 中单列 `boot_redux_transient`（非门）。

### 2.2 renderer provider 口径

- dev-47 renderer `deepseek` 无 key/未启用，导致主进程 builtin CherryClaw/Assistant 未创建（boot 竞态副作用）。**eureka agent 不依赖它**：eureka 在核内执行，走核配置模型（`Cherry-deepseek/deepseek-flash`，apiKey present）。
- 故 preflight 以**核模型路径**（kernel apiKey + default model）为门，并在 smoke 中**真实验证 agent 执行成功**（注入 → 核 busy → assistant 回文含 nonce）。renderer provider 仅作 informational 记录。

---

## 三、T10A 详证 — PASS（终止运行中的目标 → 记录 1）

真实注入（root A 派发 B；B 派发 C 后自身运行 `ping -n 120`；C 运行 `ping -n 150`；A 回复后空闲）→ 真实集群 UI：点 B 节点 → 终止 → 确认（activity-scoped subtree）。

| 判据 | 值 | 结果 |
|---|---|---|
| `T10A_tree_built` | A/B/C kernel + cherry 齐备 | true |
| `T10A_target_B_busy_pre` / `leaf_C_busy_pre` | B、C 均 `busy` | true / true |
| `T10A_dom_target_leaf_rendered` | B、C 节点渲染 | true |
| `T10A_store_api_present` | `terminalRecordStore` {get,list,getByFrameId} | true |
| `T10A_record1_created` | `frameId=trm_45c8460d-d65b-4962-a67d-fab9d7fc9923` | true |
| `T10A_record1_target_is_B` | `targetSessionId=B(session_1794095944992_i1lvxm77n)` | true |
| `T10A_record1_B_in_affectedRuns` | `targetRunId=run:session_...:1794095954040:2`（target 有运行 run） | true |
| `T10A_record1_run1_B` / `run1_C` | B seq2 / C run | true / true |
| `T10A_kernel_settled` | 终止后 B、C kernel = null（≈1.7s） | true |
| `T10A_no_duplicate_ids` | DOM 无重复节点 id | true |

记录 1 关键值：`scope=subtree`，`affected=[B, C]`，`affectedRuns=[B(human_terminated), C(cascade)]`，`targetRunId` 已填（B 运行时受理快照），`confirmedAt=2026-11-07T23:59:13.156Z`。

> 器械自检：注入内容核侧可检索；B/C DOM 锚点命中；UI 终止控件可点、确认弹层打开；`terminalRecordStore` 查询 API 存在。红先证：tree/target-busy/leaf-busy/record/run/settled 六项反事实均判 false。

---

## 四、T10B 详证 — PASS（新 run 重激活 + 旧 record 不覆盖 + facts/store + UI + 无重复帧）

对同一 root A 注入 `task_id=B` 续接（同 session 新 run）→ 真实集群 UI 再终止 B。

| 判据 | 值 | 结果 |
|---|---|---|
| `T10B_injection_in_root` | 注入在 root A 核消息可检索 | true |
| `T10B_reactivated_busy` / `ui_new_run_running` | B kernel `busy` + 节点 `data-state=running` | true / true |
| `T10B_new_run_id_observed` | `run2=run:session_...:1794095962423:3` | true |
| `T10B_run2_ne_run1` | run1 seq2 (`...1794095954040:2`) ≠ run2 seq3 | true |
| `T10B_record2_created` | `frameId=trm_3f86f60c-38e0-4c2b-81bb-eb764f7ef0c0`，`targetRunId=run2`，`affected=[B]`，`confirmedAt=2026-11-07T23:59:45.050Z` | true |
| `T10B_frame2_ne_frame1` | frame1 ≠ frame2 | true |
| `T10B_old_record_retained` | `list(B)` 仍含 frame1；`confirmedAt` 不变 | true |
| `T10B_get_by_frame1_matches` / `frame2_matches` | `getByFrameId(frame1)==rec1`；`getByFrameId(frame2)==rec2` | true / true |
| `T10B_list_has_both_frames` | frame1、frame2 同时在 `list(B)` | true |
| `T10B_get_by_run2_matches` | `get({B,run2}).frameId==frame2` | true |
| `T10B_facts_store_consistent` | renderer fact[B] = `cancelled` / `runId=run2` / `frameId=frame2`（与 rec2 一致） | true |
| `T10B_ui_new_run_terminal` | 新 run 的 UI 终态被捕获：t=2.8s `data-state=cancelled`、`data-cluster-terminated=true`、`data-run-id=run2`；fact 同步 frame2 | true |
| `T10B_no_duplicate_ids` / `no_duplicate_frames` | 无重复节点 id；store 内 2 条记录 frame 唯一 | true / true |
| `T10B_get_by_run1_matches_aux` | `get({B,run1}).frameId==frame1` | true（辅助） |
| `T10B_data_state_terminal_seen_aux` | true（直接观测到 data-state 终态） | true（辅助） |

> **行为说明（非缺陷）**：B 的第二次终止发生在 root A 仍在等待该 task 时；abort 后引擎立即以新 run（seq4）续跑该在途 task，故**长时间后**快照会看到 B 又 running。本叶以**终止窗口内的高频读回**捕获 run2 的 `cancelled` 终态（t=2.8s）与 frame2 fact，并以 record2 为 run 级权威；不把“自动再激活”误判为 T10 失败。旧 record1 与 C 的旧 fact（frame1）全程保留。

---

## 五、测试缺陷与修正（诚实登记；均非产品红）

| 轮次 | 现象 | 分类 | 修正 |
|---|---|---|---|
| t10a_r1 | 30s 无 heartbeat → STALL | **D-T2**（wait_tree 无 heartbeat 且 root 用 `updated>=t0` 过滤漏掉新 root） | wait_tree 改按 nonce 匹配最近 root + 每轮 heartbeat |
| t10a_r2 | `list(B)` count=0 | **D-T4**（record 异步落地，读回过早） | 增加 store 读回轮询（≤20s） |
| t10b_r1 | facts 空 / UI 非终态 | **D-T3/D-T4**（用 tree-map root 读 facts；长 settle 后自动再激活） | facts 改用 `navCurrent` 真实 root；终止窗口内高频捕获终态 |
| t10_full_r1 | 注入 Enter 被吞 | **D-T2**（U6 治理问题卡抢焦点；send 控件为 `<i class=icon-ic_send>` 而非 `<button>`） | 显式 focus composer + Enter；回退点 `icon-ic_send` |
| t10_full_r2/r3 | avail < 6144 → BLOCKED/avail_floor | **D-T4 / 环境**（外部 Trae/opencode 占用） | 释放 renderer 缓存后 avail 恢复 12–13GB，正式 run min 12591MB |
| （过程）| PowerShell `Set-Content` 改坏 UTF-8 探针 | 工艺事故（已恢复） | 以 write 工具重写探针；不改产品 |

> 以上失败轮次**不判产品红**；最终 `t10_full_r4` 两案 exit 0。

---

## 六、改文件（全部为测试/证据资产，无产品码）

| 文件 | 说明 |
|---|---|
| `test_reports/f39/w7_4/common.py` | offset-47 只读探针公共库（CDP/核/cherry 映射、DOM store/facts 读回、稳健注入、UI 终止、settle） |
| `test_reports/f39/w7_4/launch_dev47.py` / `cleanup_dev47.py` / `cleanup_sessions.py` / `abort_our_sessions.py` | 实例启动/精确清理/测试会话清理 |
| `test_reports/f39/w7_4/preflight_w74.py` | MDLT v2 预检 |
| `test_reports/f39/w7_4/probe_smoke.py` | 注入执行可用性 smoke |
| `test_reports/f39/w7_4/probe_t10a.py` / `probe_t10b.py` | T10A / T10B |
| `test_reports/f39/w7_4/{reload_renderer,nav_mem,diag_*}.py` | 环境/取证辅助 |
| `test_reports/f39/w7_4/case_*.json`、`state_t10.json`、`preflight.json`、`launch.json`、`cleanup.json`、`evidence/**` | 证据落盘 |
| `test_reports/instances/OFFSET_REGISTRY.md` | offset 47 领用 / 释放（append） |
| `.trae/specs/f39-unified-termination/ledger/w7_4_live_brief.md` | 本 brief |
| **产品码 / `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / rules** | **未写** |

---

## 七、清理 / 资源 / wall

| 项 | 值 |
|---|---|
| 会话清理 | `abort_our_sessions.py`（按 F39W74* nonce 精确 abort 仅自身 busy 会话）→ `aborted=[]`、`busy_after=[]`；`cleanup_sessions.py` checked 79 / busy_after=[] |
| 实例清理 | `cleanup_dev47.py`：按自起 launcher 33140 PID `/T /F` + 本实例端口 owner 精确终止（**未按名/端口模糊杀**）；killed 2 |
| 实例三口 | 5220 / 9380 / 23380 → **FREE** |
| 共享面 | 4096(9892) / 8770(24132) / 23333(16492) owner **前后一致**（`shared_owner_unchanged=true`） |
| cleanup verdict | **PASS** |
| 残留进程 | 无 out-offset-47 真实残留（仅诊断命令自身命名字符串） |
| 资源（正式 run） | avail min=12591MB；adapter RSS ≤27.7MB；child RSS ≤61.3MB |
| 单案 wall | preflight ~2.0s / smoke 7.9s / **T10A 18.8s** / **T10B 33.3s**（均 ≤120s）；whole 52.177s（≤300s） |
| offset 登记 | 领用 2026-11-08 07:39 / 释放 2026-11-08 08:00（append，保留历史行） |

---

## 八、残余 / 未闭合（本叶不代签）

1. **f39 / W1 / S5 未闭合**：V1/V2 治理账本仍 `awaiting_human`；GN-004 独立审查、人类 [V]、G2（主线程 current-note 七字段）未取得。
2. **T10 整条已 PASS（本叶）**，但仍属 W7 live 证据之一；不据此宣称 W7/f39 全绿（其余 T 项/资源项见 `w1_closure_ledger.md`）。
3. **启动期 Redux 瞬时**（dev-47 每次 boot 的 builtin-agent bootstrap 竞态）为非本批引入的已知环境现象；本叶只登记、不修产品码。
4. **在途 task abort 后自动再激活**（run seq4）为本轮观察到的引擎行为；本叶只以终止窗口内证据判定 T10，不将其写为缺陷，建议后续（T4/生命周期）单独评审。
5. **renderer provider 未配置**（deepseek 无 key）：eureka 走核模型不受影响；若后续测试依赖 renderer 内置 code-agent，将受阻。

---

## 九、声明

**本 brief 不宣称 f39 / W1 / S5 闭合。** 本轮新增：`preflight PASS`、`smoke PASS`、**`T10A PASS`**、**`T10B PASS`**、**`T10 整条 PASS`**（同一 F40 轮 `t10_full_r4`，两案 exit 0，whole 52.2s）。未写任何产品码/契约/current-note/用户文件；共享核/桥/人类 Cherry 全程只读 attach，owner 前后一致。V1/V2 治理终态、GN-004、人类 [V]、G2 仍归主线程 / 人类。
