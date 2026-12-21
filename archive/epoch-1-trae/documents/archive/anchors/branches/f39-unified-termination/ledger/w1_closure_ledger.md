# f39 · W1 收口 ledger（closure ledger）

> **身份**：S-D3b（f39 W1 机器收口叶）· 2026-11-07
> **范围**：W1（WP1 核 + WP6 桥）及 W1 收口所需的交叉证据（T3/T4/T10/T11/T13/heavy）。
> **口径**：**f39 未闭合、W1 未闭合、V2 治理账本未签收、GN-004 / 人类 [V] 未取得**。本表只做「判据 → 证据 → 三值」归位，不宣称闭合。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + `note.md`（2026-11-07，只读）。
> **形式纪律**：正式运行证据一律经 F40 `test_entry_adapter.py`；历史 direct-run 证据只作行为证据，不与适配器证据混算。

三值定义：`已闭合` = 判据有可复算证据且形式合纪律；`未闭合` = 判据未满足或证据缺失；`当前不可判定` = 观测不可建立/不可判（不得写成红或绿）。

| ID | W1 判据 | 三值 | 证据 | 口径 / 缺口 |
|---|---|---|---|---|
| W1-01a | V2 核授权已登记（advisory 留痕） | **已闭合（登记）** | `ledger/authorization.md` V2 段；`test_reports/f39/geass_landing_20261105/V2_KERNEL_AUTHORIZATION.md`；人类 2026-11-05 chat 批准 | 登记 ≠ 治理账本终态；不得写已签发 |
| W1-01b | V2 治理账本终态 | **未闭合** | `governance_query`：`f39-v2-kernel-affected-ids-20261105` = `awaiting_human` | 本叶未改账本、未伪造签发；需人类终态 |
| W1-02 | V2-1 `abort` 返回 `affectedSessionIds`（响应变体） | **已闭合（实现 + T3）** | `groups/session.ts:100-106,276-289`；`handlers/session.ts:272-305`；`test_reports/f39/w1/adapter_20261107/t3_r2/**`（PASS，17.45s） | 本次 T3 真实返回 `AbortResult`；V2 治理终态仍缺（W1-01b） |
| W1-03 | V2-2 `cancelBackgroundJobs` 沿 session parent 树闭包（3 层；中间 job completed 仍找到孙） | **已闭合（实现 + T3）** | `run-state.ts:113-114`；`session.ts:945-953,990-1068`；T3 r2：A→B（job completed）→C（running），abort B 后 `K_target` 含 C 且 C 17ms 内停 | 3 层样本为真实核 live；单测历史见 W1-05 |
| W1-04 | 只保留 session id（过滤非 `ses_*` job id）；target idle 正确排除 | **已闭合（实现 + T3）** | `session.ts` `isSessionID(...)` 过滤；T3 r2 `K_target=[ses_e4c0bc509...]`、`target_in_K=false` | target busy 收录见 W1-06（单测） |
| W1-05 | 核单测 / HTTP 测试 / 红先证 | **已闭合（历史 direct-run；形式未过 F40）** | `test_reports/f39/w1/kernel_20261105/SUMMARY.md`：3layer 4 pass、target 1 pass、prompt cancel 9 pass、session 7 pass、httpapi-session 24 pass、session-actions 3 pass、task-tool 34 pass；`RED_3layer.log` / `RED_target.log` 非恒真 | 这批是 F40 强制前的 direct-run；本次 T3/T4 适配器复跑是正式补证，**不把 direct-run 直接写成当前闭合** |
| W1-06 | target running 时合入 `cancelledSessionIds`（不依赖 background job） | **已闭合（单测）** | `run-state.ts:98-133`；`GREEN_target.log`（1 pass）；`RED_target.log`（改前 `Received: []`） | 未在本轮 T3/T4 单独构造 target busy 样本；单测证据有效 |
| W1-07 | WP6 桥透传：`interrupt_session` 返回对象、bridge JSON 非空 body、`{"data":...}` 可 unwrap、`_handle_child_interrupt` 合并 K 保留 settlement | **已闭合（单测 + T4 端到端）** | `u0_kernel_adapter.py:988-1016`；`u0_http_bridge.py:3707-3729,3942-3980`；`GREEN_u0_adapter.log`（38 tests OK）、`GREEN_u0_bridge.log`（11 tests OK）；`RED_u0_bridge.log`（`-> None` ⇒ JSONDecodeError）、`RED_u0_child_merge.log`（去掉 K ⇒ KeyError）；T4 r6 产品 UI 终止链 PASS | 桥单测为 direct-run（同 W1-05 口径）；T4 走真实 cherry → bridge → 核链 |
| W1-08 | SDK `generate` + dist 含 `affectedSessionIds` 且核已加载新 dist | **已闭合（构建 + T3 实证）** | `w1/kernel_20261105/sdk_generate.log`（EXIT=0）；`build_20261105/dist_strings.txt`；`BUILD_SUMMARY.md`；T3 真实核响应含字段（当前 kernel owner=9892，已非 3300 epoch） | 共享核曾被其他支线重启（owner 3300→9892），本次未重启、只读 attach；T3 证明当前加载版本有该字段 |
| W1-09 | T3 核 affected ids（3 层、K_target 非空、只含 session、目标 idle 排除） | **已闭合（F40 适配器 PASS）** | `test_reports/f39/w1/adapter_20261107/t3_r2/summary.json`：PASS 17.451s；`case_t3_kernel_k.json`：K=[C]、leaf_in_K=true、leaf_stopped=true、target_in_K=false | 适配器 PASS 与产品值 PASS 一致；单案 ≤120s |
| W1-10 | T4 affected 语义（activity-scoped；target idle + 后代 running；affectedRuns/cascade/targetRunId 可选；无 running residue） | **已闭合（F40 适配器 PASS）** | `test_reports/f39/w1/adapter_20261107/t4_r6/summary.json`：PASS 26.894s（整轮 26.921s）；`case_product_ui.json` checks 12/12；`affected=leaf only`、`cascade=1`、`targetRunId=null`、`running_residue=0` | 该次为产品 UI 真实终止链；r2–r5 的 FAIL/UNDECIDABLE 属测试 fixture/D-T2/D-T3/D-T4（见 brief），不判产品红 |
| W1-11 | T10 main runId 逐字一致（子项） | **已闭合（子项 PASS）** | `.../runid_parity_20261107/adapter_t10_parity_r1/summary.json` PASS 29.379s；stdout `T10_run_id_main_exact_match=true`；值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2` | 该 probe **整体** product=FAIL，唯一失败项是 `T11_turn1_origin_nodes=false`（D-T3 fixture）；**不得把整案写成 PASS** |
| W1-12 | T10 旧 record 查询（`terminalRecordStore.get/list`） | **未闭合** | 静态 grep `terminalRecordStore` 在 `EurekaAgentService.ts` = 0（W5-R 未落） | 旧 record 查询 = 当前不可判定；不属 W1 核/桥，但属 T10 整条 |
| W1-13 | T10 稳定采样（≥4 samples、B run 持续 ≥15s） | **当前不可判定** | `parity_rerun_20261107` 仅 1 sample / `main_run_id=null`（D-T4） | 不得写成产品红；需稳定复跑 |
| W1-14 | T11 回合存在性（turn1 origin 保留 + turn2 reuse + archive） | **已闭合（F40 适配器 PASS）** | `.../t11_dedicated_20261107_r2/summary.json` PASS 18.747s；stdout 12/12 checks；turn1 origin `msg_1b16da149001YfWmZ1qWo4t1fi` points=[root,B,C]；turn2 reuse `reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:session_1793978118441_d9mfzv4eu`；history=13；selfcheck PASS；red-first non-tautological | 专用重跑；`live_20261105/case_t10_t11.json` 为历史旧红，已被 2026-11-06 投影修复覆盖，不得引用为当前红 |
| W1-15 | T13 / LIVE-1/2/3（waiting_children / 自动刷新 / panel 不重开） | **已闭合（适配器 PASS）** | `.../runstate_20261107/live_t13_root/**`（37.07s，7/7）；`live_t10_t11_t13/**`（16.24s，18/18）；`panel_reopened=false`；red-first non-tautological | 来自既有 runstate 证据；未在本轮重复执行 |
| W1-16 | T9 同帧（frameId 相等 + ≤200ms） | **当前不可判定** | `live_20261105/results.json`：DOM 不暴露 terminal frame frameId；埋点被 session 绑定异常阻断 | 不得写成红/绿 |
| W1-17 | S3 / S5 root human record 投递 | **未闭合（kernel PASS / record UNDECIDABLE）** | `live_20261105/case_s3_s5.json`：核 A/C 停止；renderer 未收到 root human record（W2 R5 残余） | 属 W2/W3 残余，不属 W1 核/桥 |
| W1-18 | S4 子会话视图停止 | **当前不可判定** | 本轮/历史窗口均未执行 | 不得写成红/绿 |
| W1-19 | Heavy：R4Integration 拆 shard 后 1536 内 | **未闭合（3 shard PASS，1 项 BLOCKED）** | `test_reports/f39/w1/adapter_20261107/heavy_r4/**`：R4-8 PASS（17.49s，child max 1325.2MB）、R5_UX PASS（19.64s，1487.2MB）、R5_F1 PASS（17.53s，1331.2MB）；R4-7 **BLOCKED(resource)**（24.05s，child max 1526.9MB + adapter 27.5 >1536） | 按 describe 分 shard（无文件修改）；R4-7 是单条最大用例，拆分不能降低其单条峰值；**未申 2G、未写 PASS** |
| W1-20 | Heavy：typecheck web | **未闭合（保持 BLOCKED）** | 历史 `typecheck_web_1536*/**` 5 组均 `BLOCKED(resource)`（child 1513.1–1744.3MB）；本轮**未复跑** | 无「1536/≤300s 分段通过」证据，按任务口径保持 BLOCKED；不申 2G |
| W1-21 | rules-6 变更档 | **已闭合（本批）** | `.trae/documents/20261107_模块0_f39W1收口.md`（元数据 + 四章 + 结果 + 三段交接；status=`修复中`，未进入终态） | 文档记录本次 W1 代码/测试/证据清单 |
| W1-22 | V1 契约治理终态 | **未闭合** | `geass_landing_20261105/LANDING.md`（public 落位 75/75）；`governance_query`：`f39-v1-cluster-actions-2.0.0-20261105` = `awaiting_human` | public 落位 ≠ 人类签收；不得混写 |
| W1-23 | §4.2.1 补列 / f27/f34 ERRATA / JOINT-F34 / G-KERNEL/G-CHERRY/G-TEST ledger | **未闭合** | `ledger/authorization.md` §4.2.1 待补列 9 条；`ledger/` 仅 authorization / G-RUN / G-TURN / 本表 / s_d3*；f34 ERRATA 未见 | 属主线程 / 其他支线 owner，不在本叶写面 |
| W1-24 | GN-004 独立审查 + 人类 [V]（W1/f39） | **未闭合** | 本叶未发起、未取得 | 不得以本表代替审查/裁决 |
| W1-25 | f39 / W1 整体闭合 | **未闭合** | 以上缺项：V1/V2 治理终态、V2 签收、T10 旧 record / 稳定采样、T9 同帧、S3/S5/S4、heavy R4-7/typecheck、§4.2.1/ERRATA/组级 ledger、GN-004/人类 [V] | **本表不宣称任何闭合** |

## 归位说明（T10/T11/T3/T4）

1. **T10**：只有「main runId 逐字一致」子项可判 PASS（`adapter_t10_parity_r1`）；整案 probe product=FAIL 因 `T11_turn1_origin_nodes` D-T3 fixture，**不得**写成 T10 FAIL 或 T10 整条 PASS。旧 record 查询与稳定采样仍未闭。
2. **T11**：专用 `t11_dedicated_20261107_r2` = PASS（12/12，18.747s），可作当前有效证据。历史 `live_20261105/case_t10_t11.json` 的 FAIL 已被 2026-11-06 投影修复覆盖，只作历史对照。
3. **T3/T4**：`w7/live_20261105/case_t3_kernel_k.json` / `case_product_ui.json` 为 direct-run 行为证据；本轮已由 F40 适配器复跑（T3 r2 PASS、T4 r6 PASS）。**r2–r5 的失败是测试 fixture / 器械 / 采样缺陷，不是产品红**（详见 `s_d3b_w1_brief.md` §一）。
4. **不得**用本表替代 `checklist.md` / `tasks.md` 原文判据；本表是证据归位，不是新判据。

---

## S-D3c 静态复核补记（2026-11-07；append-only，不改主表三值）

> 身份：S-D3c（W1 机器残余叶）· 静态 / 适配器 / 证据整理；**不跑 live、不改产品码**。
> 证据：`test_reports/f39/w1/s_d3c_static_20261107/observability_and_gaps.md`；brief：`ledger/s_d3c_brief.md`。
> **f39 / W1 仍未闭合**；以下只细化主表行的口径，不产生闭合。

| 主表 ID | 主表三值 | S-D3c 口径细化 | 静态证据 |
|---|---|---|---|
| W1-12（T10 旧 record） | 未闭合 | 确认 `terminalRecordStore` 在 `cherry-studio-v1.9/src` 与 `modules/` 均 0 命中；`getByFrameId`/`recordHistory` 无实现；现存仅 `clusterTerminateResults`（256 幂等表）与 `rootTerminalRecords`（根停止 Map）。外部依赖 = WP8-R / W5-R（AUTH-CH + G-RUN + JOINT-F34 + 人类） | `EurekaAgentService.ts:5652-5663,6565`；grep 结果见证据 §四 |
| W1-16（T9 同帧） | 当前不可判定 | DOM 侧只有 `ReceiptDrawer` 暴露 `data-frame-id={record.frameId}`；`ClusterTreeNode` 只有 `data-cluster-terminated`/`data-cluster-state`，**无 frameId**；渲染层 `terminalFacts.ts` 有 frameId（服务层）。现有 probe 只判「receipt frameId 存在 + Δ≤200ms」，未判 frameId 相等 / root 帧 / 对账。main 侧同帧按构造同源（`terminalContext.frameId` → `terminalProjection.frameId` → record） | `ClusterTreeNode.tsx:145-151`、`ReceiptDrawer.tsx:196-199`、`terminalFacts.ts:24,149,261`、`EurekaAgentService.ts:6303,6351-6359,5546-5562,6487/6525` |
| W1-17（S3/S5 root record） | **口径细化：未闭合（kernel PASS / root record renderer 投递缺失）** | 历史 `root_record_delivered=false` 不是单纯观测问题：root record 在 main 侧 `finalizeHumanGlobalStop` 已生产并存入 `rootTerminalRecords`，但全 src 无 preload/IPC 把 root record 推给 renderer；`getRootTerminalRecord` 仅测试/诊断导出。归 W2/W3（AUTH-CH） | `EurekaAgentService.ts:6589-6708,6675-6693,6562-6570`；`sessionStreamIpc.ts:380-401` |
| W1-18（S4） | 当前不可判定 | 静态：stop 按钮 → `agentSessionStream.abort` → `finalizeHumanGlobalStop`；非根在 `EurekaAgentService.ts:6655` 直接 `return null`（cascade 已做、不产 subtree record）；`terminateClusterNode` 可产非根 record 但该按钮不调用它 → 与 spec S4「parentOf 非空 ⇒ 产 TerminalRecord(scope=subtree)」存在静态不一致嫌疑。live 未执行，不判红/绿 | `AgentSessionInputbar.tsx:408`、`AgentSessionMessages.tsx:416,537`、`sessionStreamIpc.ts:380-401,541`、`EurekaAgentService.ts:6287-6540,6654-6655` |
| W1-19（R4-7） | 未闭合（BLOCKED） | 不变：child 1526.918MB + adapter 27.539MB >1536；wall 24.047s；avail min 9540.8MB | `f39/w1/adapter_20261107/heavy_r4/R4-7/r4_7/resources.json` |
| W1-20（typecheck web） | 未闭合（BLOCKED） | 不变：历史 5 组 child 1513.1–1744.3MB；本轮未复跑，无 1536/≤300s 分段通过证据；未申 2G | `f39/w7/fix_20261106/runid_parity_20261107/typecheck_web_1536*/summary.json` |

**新增登记（不替代主表）**：

| ID | 事项 | 三值 | 证据 / 缺口 |
|---|---|---|---|
| W1-26 | S-D3c 静态证据落盘 | **已闭合（证据）** | `test_reports/f39/w1/s_d3c_static_20261107/observability_and_gaps.md` |
| W1-27 | T9 可观测面地图（record 侧有 / node 侧无 frameId） | **已闭合（静态）** | 同 W1-26 §一 |
| W1-28 | S3/S5 root record 投递通道缺失（静态确认） | **未闭合** | 同 W1-26 §二 |
| W1-29 | S4 非根 stop 不产 subtree record（静态提示） | **当前不可判定（静态嫌疑）** | 同 W1-26 §三；live 未执行 |

> 本补记**不**宣称 W1 / f39 闭合；主表 W1-25「f39 / W1 整体闭合」仍 = **未闭合**。

---

## W3-I 测量/验证设计登记（2026-11-08；append-only）

> 身份：W3-I（测量/验证设计叶）。**静态设计；未跑 live / 未起 dev / 未注入 / 未改产品码·current-note·public·用户 DECISION_SHEET**。本段不改变主表三值。

| 关联主表 | 设计输入 / 结论 | 证据指针 |
|---|---|---|
| W1-16（T9 同帧）/ W1-19（R4-7）/ W1-20（typecheck web） | T3-5/N13 测量与 f39 投影验收共用「record↔UI」时延口径；`D_total = t_ui − t_kernel`，`D_record = t_record − t_kernel`，分段归因 | `f34/ledger/w3i_measurement_design.md §二` |
| W1-12 / W1-17 / W1-18（record/投影缺口） | N7「已终止后代终态帧」归 f27/cherry + f39 `subtreeActivity`/`deriveNodeActivity`/`terminalFacts`；**不作 f34 门**；f39 T13/T9 承载产品验收 | 同 §四；`w0/W0-C3_projection_design.md` |
| 2G / A1-02（资源例外） | 冷构建「巧压 1536」证据与 GN-004 验证问题；**不批准 2G**；成立直接做、不成立且语义分歧才升 R | `f34/ledger/gn004_2g_request.md`；`vgb2_dossier_20261107.md §二` |
| W5-L5（待执行） | 三档 live 测量的前置门 / F40 / 墙 / 清理 runbook | 设计 §2.10/§2.13；骨架 `test_reports/f34/w3i/probe_w3i_async_termination.py`（未执行） |

> **三值**：设计 = 已完成；实测 = 未执行（当前不可判定）；本段不宣称 f39 / W1 闭合。
