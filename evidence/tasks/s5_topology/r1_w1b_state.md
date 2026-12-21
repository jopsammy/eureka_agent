# S5 拓扑调优 · R1 侦察：W1-β 及 f27/f34/f36/f35 残余闭合状态

> 侦察类型：只读盘点（未改任何项目文件、未启停 dev/核/桥、未跑 live）。
> 时间基线：2026-11-01（以文件现状 + `current-note.md` 2026-11-01 块为准）。
> 三值纪律：**已闭合 / 未闭合 / 当前不可判定**，不二值化；无证据一律写“当前不可判定”或“未评估”。
> 本报告只提供事实与建议顺序，**不宣称任何 W1-β 支线闭合**。

---

## 1. 四支一行总表

| 支线 | 三值状态 | 一句话依据 | 主依据文件 |
|---|---|---|---|
| **f27 agent-cluster-tree** | **未闭合** | R9-1~R9-5 全未闭合；CP-V 缺 GN-004、CP5 缺 f28+人类坐签、CP6 缺 S5 全局；V1 live 绿但 V2a/V2b/V3/V4 未在冻结后重取 | `.trae/specs/f27-agent-cluster-tree/{spec,topology,tasks,checklist}.md`；`.trae/documents/20261027_模块0_W1beta_R9拓扑与串并行规划.md`；`.trae/documents/20261027_模块0_W1beta_R9_T3T5推进.md`；`test_reports/f27/r9/live/{L_LIVE.md,L2_LIVE.md}`；`test_reports/f27/r9/t3t5/{G2_FIX.md,LEDGER.md,G_T2B.md}` |
| **f34 subagent-hang-guard** | **未闭合** | CP-f34-2 未闭合：T2/T3 的父级 atomic terminal projection 未按 H2=E 真机重取，root auto 仅 fake provider；CP-f34-final 未闭合 | `.trae/specs/f34-subagent-hang-guard/{checklist.md,tasks.md}`；`test_reports/f34/f34e/b6_live/REPORT.md`；`.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §7.2；`.trae/documents/20261024_模块0_M13终止透传.md` |
| **f36 kernel-independence** | **未闭合** | W6 代码/消费面已集成，但 live 端到端未验证（当前不可判定）；W7 GN-004 T3 + 锚点回写未做 | `.trae/specs/f36-kernel-independence/tasks.md` §十四；`.trae/specs/f36-kernel-independence/checklist.md` §四；`test_reports/f36/w6_w7/G6_REPORT.md` |
| **f35 ux-soundscape** | **预留未启动**（仅 B0 设计面交付） | B0 事件普查/设计/测试计划已交付；B1~B4 未开始；D1–D5 五项待裁；四锚缺 topology/checklist | `.trae/specs/f35-ux-soundscape/{spec.md,tasks.md,note.md}`；`test_reports/f35/b0/{package.md,event_inventory.md,design.md,test_plan.md}` |

> 口径补充：
> - f27 的 **V1 G1–G8 在 r9/dev-14 已 live 绿**（`L2_LIVE.md`，2026-10-28 20:13），但 R9-4 作为检查点仍未闭合（R9-5/G-T3/CP5 未完成）。
> - f34 锚点最后回写为 2026-10-23；2026-10-24 的 R2-4 代码/单测与 M13 内核部署只在 `.trae/documents/20261024_*` 有记录，**f34 四锚未同步**，因此本表按“锚点现状 + 变更档”并列取值。
> - f36 四锚 CP 表仍多写“未开始”，但 2026-10-24 的 W6/W7 代码批已交付；本表以 tasks §十四 与 G6_REPORT 为准，并标注锚点滞后。

---

## 2. 残余项逐条

> 编号 `F27-R*` / `F34-R*` / `F36-R*` / `F35-R*` 为本报告内部编号，不改变项目既有锚点编号。
> “机判”= 可由测试/探针/命令复算；“人判”= 需要人类 `[V]`/坐签；“GN-004”= 独立审查。

### 2.1 f27（agent 集群树 / W1-β R9）

| 编号 | 残余项 | 闭合判据 | 当前证据路径 | 缺失证据 | 依赖 |
|---|---|---|---|---|---|
| **F27-R1** | **CP-V**（V10.3：无图例 + 状态语法 + 标签预算 + 呼吸阈值） | **双闸门**：GN-004 独立审查 + 人类 `[V]`（机判：组件/契约测试；人判：视觉裁决） | 冻样张 `test_reports/f27/redesign/v10.3-frozen/`；等轴测产品证据 `test_reports/f27/iso_review/screenshots/product_iso_380_final.png`；`ClusterTreeTrigger.r9phase/…` 等通道 A；`checklist.md` §四/§“2026-10-21 视觉裁决回执” | **缺 GN-004 对 V10.3 等轴测落地的独立审查结论**；人类视觉方向已裁（V10.3 冻结 2026-10-23），但 CP-V 的正式 `[V]` 记录需补齐 | 不需要 dev/核/桥窗口；需要 **GN-004 + 人类** |
| **F27-R2** | **CP5** 人类坐签③（f27+f28） | 人判：F1–F6（V10.3 重跑）+ 人类批准；**坐签单元 = f27+f28** | `checklist.md` §四（CP5 未闭合）；`spec.md` §八；S5 `checklist.md` §二.1 坐签③ | **缺 V10.3 F1–F6 真机/性能重跑**；**缺 f28 达判据**（f28 全部 WP 未启动）；缺人类坐签 | **dev-14 + 共享核 4096 + 桥 8770 的稳定 live 窗口**；**f28（W2）**；GN-004 T3；人类 |
| **F27-R3** | **CP6**（交付前 T3 + 人类终审） | 人判/机判：C9（S5）满足 + 交付前 T3 + 人类最终签收 | `checklist.md` §四；S5 `checklist.md` §二（CP6 未闭合）；`s5-finalization/spec.md` C1–C12 | 缺 S5 全量 C1–C12；缺 `f25/f26/f28/f29`（W2/W3 全未启动）；缺全量回归；缺 GN-004 T3；缺人类总签 | **S5 全支线**；f24-β（分发前再冻结）；全量回归窗口；人类 |
| **F27-R4** | **R9-1/R9-2** 预委派事件/状态机 + ghost 视觉交互 | 机判：intent 帧 + 相位机 + ghost 替换/失败/排除 + 通道 A；**live**：V2a 标定（2×8–10 轮，P50/P95）+ V2b 六例 | 代码/通道 A：`test_reports/f27/r9/t3t5/{V_REPORT.md,P_REPORT.md,H_REPORT.md}`；预取 live：`test_reports/f27/r9/live/{L_LIVE.md,v2a_open_L_20261028.json,v2b/**}`；`T3T5推进.md` §六 | **缺 G2-FIX 冻结后的 V2a 批量（n=1 不足，P50/P95=null）**；**缺 V2b 六例逐项签收**（5 例 observed 为旧码、restored 不可判定）；缺“`restored=true` 真 start”路径 | **dev-14 + 共享核/桥稳定窗口**；B7 稳定门（C-f37-9）；GN-004/C-CLOSE 判据 |
| **F27-R5** | **R9-3** 同 session 跨回合显示（origin + usage 实例） | 机判：usage 纯函数 + 实例装配 + 归档不抛；**live**：V3（旧回合保留、新回合实例、跳真实 session、archive 不抛、HUD=usage/null） | 代码/通道 A：`test_reports/f27/r9/t3t5/G2_FIX.md`、`leaf_G2U.md`、`leaf_G2T.md`；`usageInstances.ts`/`archiveGrouping.ts` 测试；预取 live：`v3_cross_turn_L3_20261028.json`（undecidable） | **缺冻结后 V3 live 重取**；**缺 `origin_kept` 判据与 CP-V S6 的口径裁决**（`G2_FIX.md` §八 设计分叉）；缺真实 usage 实例的 live 签收 | **dev-14 + 共享核/桥稳定窗口**；**人类/C-CLOSE 先裁 `origin_kept` 口径**；B7 稳定门 |
| **F27-R6** | **R9-4** 治理族终止崩溃（P0） | 机判：六触点 + 九态互逆；**live**：V1 G1–G8 | 六触点/测试：`test_reports/f27/r9/t3t5/G_GATE.md`、`H_REPORT.md`；**live 绿**：`test_reports/f27/r9/live/L2_LIVE.md`（r9/dev-14，G1–G8 全 true）、`v1_result_r2_20261028_201302.json`；旧轮：`L_LIVE.md` | 机制证据已绿；**作为检查点仍缺 R9-5/G-T3/CP5 收口**；若 G2-FIX 后代码再有变更，需复跑（当前冻结哈希未再变） | dev-14（已完成）；R9-5/G-T3；人类 |
| **F27-R7** | **R9-5** 双通道与 GN-004 | 机判：通道 A 全绿；live：V-A/V-L 全部；GN-004：G-T3 | 通道 A：`T3T5推进.md` §六（module12 208/208、cherry browser 58/31/63、main 32、typecheck 2 条基线）；G-T2b r9：`test_reports/f27/r9/t3t5/G_T2B.md`；G-T3 未执行 | **缺 V2a/V2b/V3/V4 冻结后重取与 V-A closure matrix**；**缺 GN-004 G-T3**；缺 CP5 材料 | 同上（live 窗口 + B7 稳定门 + 人类/GN-004） |
| **F27-R8** | **V2b restored** 子例 | 机判：真实 `restored=true` start 后 ghost=0 | `test_reports/f27/r9/live/v2b/v2b_restored_20261028_013725.json`（undecidable：无真实 restored start） | **缺可控 reload 产生真实 `restored=true` 的路径**；不得造假 | dev-14 + 可控 reload 窗口；B7 稳定门；GN-004 判据 |
| **F27-R9** | **f34_t3 深链（depth 3）真机** | 机判：内核 3 层链 + DOM 有 depth≥2 节点 + 终止/解链 | 诊断：`test_reports/f27/r9/t3t5/G2_F34_DIAG.md`；产品修复：`useChildSessions` 孙辈刷新（`20261028_模块0_F27孙辈子树刷新缺口修复.md`）；live：`v4/v4_f34_t3_20261028_032311.json`（undecidable） | **缺 G2-FIX 后 live 重取**；**缺探针窗口/前置口径修正**（`DEFAULT_WINDOW["f34_t3"]=45s` 与 36–40s 出链不匹配，`G2_F34_DIAG.md` §三/§四）；缺 GN-004 定性 | 同上；C-CLOSE 探针修正；f34_t3 归 f34/f27 边界 |
| **F27-R10** | module12 全量恢复 / `clusterIsoLayout` / `tsc=0` / build 解冻 | 机判：18/18 domain + tsc 0 + build 绿 | R9 子集 16/18：`20261027_…R9拓扑与串并行规划.md` §2.4；`test_reports/f27/r9/recovery/**`；冻结/备份：`r9/recovery/RECOVERY_LOCK.md` | 缺 `clusterIsoLayout` 反拆、全量 domain、`tsc=0`、build 解冻（需人类批准 + 四项硬校验 + restore drill） | **后置批**；人类批准；不阻塞 CP-V/CP5 证据面 |
| **F27-R11** | blackbox `rendererProbe.clusterTree` s0601 | 机判/人判：契约落 public/schema + Geass/人类批准 | `current-note.md` R6 段；`test_reports/f27/r5/blackbox_cluster_tree_live.json`；s0601 `f27-r6-blackbox-cluster-tree-20261025` 仍 awaiting_human | 缺 Geass 执行 + 人类批准；契约未落 `public/schema` | s0601 + 人类；不阻塞 R9 live |
| **F27-R12** | 全局停止按钮 H1 统一（根 turn abort 语义） | 人判/机判：根回合与集群树 terminate 统一 | 人类 2026-10-24 裁 **B：W1-β 外残余**；`20261024_模块0_R2R3终止与回合治理批.md` §7.2-6 | 缺单独立项；当前分离为设计裁决 | 人类另批；**可延后** |
| **F27-R13** | R5-22 聊天 [治理回传] 位置 / 组级 lead 缺口 / 历史回合持久化 | 机判/人判：submission↔message 关联契约；组级 lead 流程；持久化 | `current-note.md` R5/2026-10-25 段；`R5_CLOSURE_MATRIX.md`；`20261024_…P1+16条` 残余 | 缺 submission↔message 契约；缺组级 lead 真实流程；历史仅内存 | 后续批；**可延后** |

### 2.2 f34（subagent 无响应仲裁）

| 编号 | 残余项 | 闭合判据 | 当前证据路径 | 缺失证据 | 依赖 |
|---|---|---|---|---|---|
| **F34-R1** | **CP-f34-2** T2/T3（H2=E atomic terminal projection，父级零 user message） | 机判：父 task part 收 `TerminalRecord` 投影；`user_messages_added=0`；`parent_notification_fallback` 不再作主路径；真机多级解链 | 旧口径：`test_reports/f34/f34e/b6_live/REPORT.md` §8/§9（T2/T3 行为有证据，但父 fallback prompt = **[V10.3 失效] 违规证据**）；R2-4 代码/单测：`20261024_模块0_R2R3终止与回合治理批.md` §7.1、`ses_e964bb49bffe2ednpKTQLwifYw`；M13/M2 真机：`test_reports/f36/kernel_m13/live_m2/REPORT.md`；R2-7 terminal 透传：`test_reports/f36/kernel_m13/r2-7/REPORT.md` | **缺 M13/R2-7 之后 T2/T3 的 H2=E 真机重取**（父级零 user message）；缺 T3 父 task part 结构化 `cancelReason` 的最终证据（旧为 `interrupted/0`） | **dev + 真实 eureka + 真实多级 subagent + 稳定共享桥**；内核 M13 已部署，**不必然需要再次重启共享核**；需要 f27 V4 同窗口 |
| **F34-R2** | **CP-f34-2** root auto-repacing 真实路径（H4=A：仅 root 自身 continuation 例外） | 机判/人判：真实模型挂起 → root strict 自动终止 → root repacing continuation；**不得仅 fake provider** | fake 注入：`test_reports/f34/f34e/b6_live/root_auto/summary.json`、`root_auto/events.jsonl`；结论：仅 fake provider，**不能判真实通过**（`checklist.md` §五/§六；`b6_live/REPORT.md` §10） | **缺合法真实模型挂起样本**（root busy + 无 in-flight part + 无 part 变化）；或需人类裁决“接受故障注入证据 / 保持当前不可判定” | 真实 provider + dev/共享桥窗口；**人类证据口径裁决** |
| **F34-R3** | `parent_notification_fallback` 退役 | 机判：`M2/M3_landed` 后不再走父级 fallback prompt | `20261024_模块0_R2R3终止与回合治理批.md` §7.2-4（条件未满足）；M13/M2 已 land（`kernel_m13/live_m2`），但 f34 侧未重取 | 缺 T2/T3 真机证明父级只收 terminal projection；缺 fallback 退役后的回归 | 同 F34-R1；GN-004 |
| **F34-R4** | T2 stream 连接/断开过渡事件缺口 | 机判：guard 落 `stream connected/disconnected` 事件，不再靠 `frames=256` 推断 | `b6_live/REPORT.md` §8 器械自检缺口 | 缺 guard 事件增强（代码）；缺重跑证据 | f34 guard（模块0）；可与 F34-R1 同窗口；**可延后（不改变红绿归属）** |
| **F34-R5** | **CP-f34-final** W1-β 联合收口 | 人判：C-f34-3 双通道全绿 + 人类 final；与 f27 CP5 联合 | `checklist.md` §二（CP-f34-final 未闭合）；`current-note.md` 2026-10-22/24 残余 | 缺 F34-R1/R2/R3 + 人类 final | 同 F34-R1/R2；f27 CP5（f28） |

### 2.3 f36（内核独立）

| 编号 | 残余项 | 闭合判据 | 当前证据路径 | 缺失证据 | 依赖 |
|---|---|---|---|---|---|
| **F36-R1** | **W6** 集成 live 端到端 | 机判：guard + 核 + 桥 + 实例 attach；lease 解析/回退/归位；`runtime_ports.source` 真实重生成；0 客户端 CPU/健康 | 代码/静态：`test_reports/f36/w6_w7/G6_REPORT.md` §二；目标测试 7 files/58 pass、全 main 191/2149；`static_scan_w6.txt`；`portSpectrum.ts` 收紧 + `source` 投影 | **缺 live E2E**（G6_REPORT §六：当前不可判定）；缺共享面重启后的 lease/attach/归位实测；缺 `runtime_ports.json` 新 `source` 实测（现文件为旧投影） | **共享核 4096 / 桥 8770 重启 + dev 窗口 + 跨支线协同**；人类批准；**W6 是四支中唯一必须触碰共享面的项** |
| **F36-R2** | **W7** 收口 | 机判：变更档/快照/授权/回滚点；GN-004 T3；锚点回写（spec/checklist/note） | 材料：`20261024_模块0_f36_W6W7集成收口.md`；`test_reports/f36/w6_w7/snapshots/{pre,post}/SHA256_MANIFEST.json`；`STARTUP.md` 文档补齐；G6_REPORT §三 | **缺 GN-004 T3 收口审查**；**缺四锚回写**（spec 状态 / checklist CP / note / tasks）；缺人类 final | 主线程 + GN-004 + 人类；**不触碰共享核/桥**；可立即做 |
| **F36-R3** | W6 测试资产缺口 | 机判：`test_u0_http_bridge.py` 在 ≤5min 内跑完；W8 两条 lease 用例 hermetic | G6_REPORT §四.1/§六-2/3：`test_u0_http_bridge.py` >290s 被停；W8 fixture 读活租约导致器械假红；已有 hermetic 补测 8 pass | 缺正式 fixture 修正 / 桥测试时限内复跑 | 测试资产同步批；**可延后**（不阻塞 W6 语义） |
| **F36-R4** | 四锚 CP 表滞后 | 机判：CP 状态与 tasks §十四 一致 | `checklist.md` §四 CP-f36-0/1/2/2a/2b/3/4/5/final 仍多写“未开始”；`tasks.md` §十四 已交付 W6/W7 代码批 | 缺锚点同步（由 F36-R2 W7 完成） | 同 F36-R2 |

### 2.4 f35（关键行为音效）

| 编号 | 残余项 | 闭合判据 | 当前证据路径 | 缺失证据 | 依赖 |
|---|---|---|---|---|---|
| **F35-R1** | B0 设计面（已交付）/ B1 清单确认 | 人判：D1–D5 五项裁决 + spec C1 清单确认 | `test_reports/f35/b0/{package.md,event_inventory.md,design.md,test_plan.md}`；`note.md` §二.3（D1–D5 待裁） | 缺 D1–D5 人类裁决；缺清单 `[V]` 确认 | **人类裁决**；可立即做（零代码） |
| **F35-R2** | B2 实现（SoundBridge/设置/资产/观测面） | 机判：触发链 + 去重节流 + 设置持久化 + 失败关闭 | 设计：`b0/design.md`、`test_plan.md` | 无任何产品代码；缺实现 + 单测 | 依赖 F35-R1；写面预估 cherry renderer + main NotificationService；**与 f26/f29/f30 有潜在写面交集** |
| **F35-R3** | B3 双通道 + 人类听感 | 机判：通道 A（A1–A8）+ 通道 B（B1–B8）；人判：听感 `[V]` | `b0/test_plan.md` | 零测试结论；缺双通道 | 依赖 F35-R2；dev 窗口 + 人类 |
| **F35-R4** | B4 收口 | 人判/机判：C-f35 C1–C4 | `note.md` §三 | 缺全部收口材料 | 依赖前序 |
| **F35-R5** | 四锚不齐 | 机判：spec/topology/tasks/checklist | `note.md` §四：缺 `topology.md` / `checklist.md` | 缺两锚；本批未虚构补建 | 主线程决定是否补建；**可延后** |

---

## 3. 最小闭合集 vs 可延后残余

> 判断依据：S5 `checklist.md` C1–C12 / CP1–CP6 / §二.1 坐签；f27/f34/f36 自身四锚；`current-note.md` 七字段④。

### 3.1 对 S5（C1–C12 / CP6）是硬性的

| 项 | 是否硬性 | 判断依据 |
|---|---|---|
| **f27 CP-V（F27-R1）** | **硬性**（C9 的前置 `[V]` 闸门） | `s5-finalization/checklist.md` C9 = 集群树；f27 `checklist.md` CP-V 是交付前价值门；无 CP-V 不得进入 CP5/CP6 |
| **f27 R9 live 证据（F27-R4/R5/R6/R7）** | **硬性**（C9 活测 + 性能） | C9 = “多 subagent 委派 → 点开树 → 点进 → 终止+留言；帧率达标” |
| **f27 CP5（F27-R2）** | **硬性，但依赖 f28** | S5 坐签③ = **f27+f28 合并单元**；f28 全部 WP 未启动 → 当前不能坐签 |
| **f27 CP6（F27-R3）** | **硬性，属 S5 全局** | S5 CP6 = C1–C12 + C8 人类批准；C1 要求 f23–f31 九支线全部达判据；W2/W3 全未启动 |
| **f34 / f36 / f35** | **不是 S5 C1 的 9 支线成员** | S5 C1 支线清单 = f23/f24/f25/f26/f27/f28/f29/f30/f31；f34/f36/f35 是 W1-β 追加支线/基础设施支线，严格说**不进入 C1** |

### 3.2 对“W1-β 自身收尾”是硬性的（若人类把四支都算入 W1-β）

| 项 | 建议 | 理由 |
|---|---|---|
| **f27 CP-V** | 最小必做 | 纯离线（GN-004 + 人类），零共享面成本 |
| **f27 R9 live（V2a/V2b/V3/V4）** | 最小必做 | 否则 R9-1~R9-5、CP5 材料、C9 都无证据 |
| **f34 T2/T3（F34-R1）** | 最小必做 | f27 V4 的终止链证据需要它；且是 f34 自身 CP-f34-2 的主体 |
| **f36 W7（F36-R2）** | 最小必做（低成本） | 纯文书 + GN-004 T3，零共享面 |
| **f36 W6（F36-R1）** | 条件必做 | 只有它是共享核/桥项；若人类允许可显式延后并保留“当前不可判定” |
| **f34 root auto（F34-R2）** | **建议延后/人类裁决** | 真实模型挂起样本不可稳定构造；fake provider 不能判真实通过；不宜为它阻塞 W1-β |
| **f35 B1–B4** | **建议延后（预留）** | 未进入 S5 C1；B0 设计已交付，可保持“预留未启动” |

### 3.3 可延后的工程残余（不阻塞 S5 C1–C12 / 人类坐签）

- f27：**F27-R10** module12 全量恢复 / `clusterIsoLayout` / `tsc=0` / build 解冻（后置批）；**F27-R11** blackbox s0601；**F27-R12** 全局停止按钮（人类已裁 W1-β 外）；**F27-R13** R5-22 聊天位置 / 组级 lead / 历史持久化。
- f34：**F34-R2** root auto 真实（建议人类裁决“接受注入证据”或“保持不可判定”）；**F34-R3** fallback 退役；**F34-R4** T2 stream 事件缺口。
- f36：**F36-R1** W6 live（若人类允许后置）；**F36-R3** 测试资产缺口。
- f35：**F35-R1~R5** 全部（保持 B0 设计 + 预留）。

> 注意：以上“可延后”不等于“可删除”。删项必须走人类裁决；本报告只给判断依据。

---

## 4. 关键问题直接回答

### 4.1 f27 的 CP-V / CP5 / CP6 能否在 F37 不闭合的情况下独立完成？

| 检查点 | 能否不依赖 F37 闭合 | 需要的窗口 | 需要的人/裁决 |
|---|---|---|---|
| **CP-V** | **能** | **不需要 dev/核/桥窗口**；离线审查 + 已有通道 A/冻样张 | **GN-004 独立审查**（V10.3 等轴测/状态语法落地的实现对照）；**人类 `[V]` 记录** |
| **CP5** | **不能“独立”完成，但不依赖 F37 闭合** | **需要** dev-14 + 共享核 4096 + 桥 8770 的稳定 live 窗口（F1–F6 V10.3 重跑） | **必须等 f28**（坐签③ = f27+f28 合并单元，f28 WP0–WP7 全未启动）；GN-004 T3；**人类坐签** |
| **CP6** | **不能独立完成，但 F37 不是其正式前置** | **需要** S5 全量回归/交付窗口 | S5 **W2/W3（f25/f26/f28/f29）** + C1–C12 + GN-004 T3 + **人类总签** |

**关键边界**：
- R9 恢复 L2-LIVE 的正式前置于 **B7 稳定证据（C-f37-9）**，不是 **F37 最终闭合**（`f37-b7 spec.md` §三/§四；`current-note.md` 2026-10-28 裁决 6）。即：CP-V 现在可做；CP5 的 live 部分要等“桥稳定”，不一定等“F37 签收”。
- CP5 的真实阻塞不是 F37，而是 **f28 未启动 + V10.3 F1–F6 未重跑 + 人类坐签**。
- CP6 的真实阻塞是 **S5 W2/W3 全未启动**，不是 F37。

### 4.2 R9 的 V2b / V3 未闭合，阻塞点是什么？V2a“当前不可判定”的确切原因？

| 项 | 阻塞类型 | 具体事实 | 证据 |
|---|---|---|---|
| **V2b** | **窗口 + 证据版本 + 一个前置判据**（非代码） | 5 例 observed（replacement/start_before_reveal/timeout/governance/concurrency2）均在 **G2-FIX 冻结前的旧码**；G2-FIX §七要求 V2b **建议重取（回归）**；`restored` 无真实 `restored=true` start，探针未造假 → undecidable；L2-LIVE 因桥 CPU 风暴未执行 V2b | `test_reports/f27/r9/live/L_LIVE.md` §三/§七；`test_reports/f27/r9/t3t5/G2_FIX.md` §七；`test_reports/f27/r9/live/L2_LIVE.md` §三 |
| **V3** | **判据口径 + 窗口/证据**（代码已修） | 旧 V3 失败根因 = 宿主只读 `ToolMessageBlock.arguments`，真实参数在 `metadata.rawMcpToolResponse.arguments`；G2-FIX 已修并补 late-fill/归档分组/unassigned（通道 A 15/15 + e2e 3/3）；但 **V3 live 未重取**；且 `origin_kept` 探针判据与 CP-V S6 冲突，需先裁口径 | `test_reports/f27/r9/t3t5/G2_FIX.md` §一/§七/§八；`leaf_G2U.md`/`leaf_G2T.md`；`v3_cross_turn_L3_20261028.json` |
| **V2a** | **器械/观测源缺陷（已修）+ 样本不足 + 未批量重跑**（非产品红） | ① `ClusterTreeTrigger` 旧源用 `useRuntime().generating`，该值对 agents/eureka 会话**从不置 true** → `deriveRootPhase` 永远 `idle`，`preparing` 不可能出现（`T3T5推进.md` §一/§二）；② 修为 `topic_loading` + 真实活跃源后，L-LIVE 只取到 **n=1**（`intent→start` 38ms，P50/P95=null；`start→DOM` 1686ms，P50/P95=null）；③ 2×8–10 轮批量标定未执行（桥风暴后 L2-LIVE 中止） | `20261027_模块0_W1beta_R9_T3T5推进.md` §一/§六；`test_reports/f27/r9/live/L_LIVE.md` §二；`test_reports/f27/r9/live/L2_LIVE.md` §三 |

**结论**：V2b/V3 的代码缺口都不是“当前已知未修”；真正阻塞是 **(a) G2-FIX 冻结后的 live 重取窗口、(b) V3 判据口径待裁、(c) restored 真实前置缺失、(d) 共享桥 B7 风暴**。V2a 是**观测源缺陷 + 样本不足**，不能判产品红/绿。

### 4.3 f34 final / root auto 真实路径的阻塞点；是否必须等共享核窗口？

| 问题 | 回答 |
|---|---|
| **f34 final 阻塞点** | ① **T2/T3 的 H2=E 原子终止投影未真机重取**（旧口径 T2/T3 的父亲属 fallback prompt 是 [V10.3 失效] 违规证据）；② **root auto 真实路径缺合法样本**（只有 fake provider 注入）；③ **人类 final 未做**；④ f34 四锚未回写 R2-4/M13 后状态。 |
| **root auto 真实路径** | 需要“真实模型 root busy、无 in-flight part、无 part 变化”的合法挂起场景；当前不可稳定构造，fake provider 只能证明机制，不能证明真实路径。**需人类裁决**：接受故障注入证据 / 另设计可重复的真实注入 / 保持当前不可判定。 |
| **是否必须等共享核窗口？** | **不必然要重启共享核**：内核 M13 已部署（`0.0.0-dev-202610240406` 批次），M2 真机通过，R2-7 terminal 透传已落地；f34 的 T2/T3 需要的是 **dev + 真实 eureka + 真实多级子代理 + 稳定共享桥** 的 live 窗口。**必须等的是共享桥稳定（B7 稳定门）与 live 协调窗口，不是“共享核重启”本身**。若后续再改核（如 H1 task.ts）则需另评。 |

### 4.4 f36 W6/W7 的具体剩余与是否触碰共享核/桥

| 项 | 具体剩余 | 是否触碰共享核/桥 |
|---|---|---|
| **W6** | 代码/消费面已集成（D15 单源、lease/canonical/absent、`portSpectrum.source`）；**剩余 = live 端到端**：guard+核+桥+实例 attach、lease 失效回退/归位、`runtime_ports.source` 真重生成、0 客户端健康 | **是**：需要共享核 4096 / 桥 8770 的受控重启/切换窗口，且必须走 `cross-branch-coordination`；**这是四支中唯一必须触碰共享面的项** |
| **W7** | **剩余 = GN-004 T3 收口审查 + 四锚回写 + 人类 final**；材料（变更档/快照/授权/回滚点/锚点建议）已交付 | **否**：纯文书/锚点，可立即做，零共享面 |
| **W6 测试资产** | `test_u0_http_bridge.py` 单次 >5min 未复跑；W8 两条 lease 用例非 hermetic（活租约污染） | 否（测试资产批）；可延后 |

> f36 当前三值：**W6 = 当前不可判定（live 未验证）**；**W7 = 未闭合（T3/回写未做）**；f36 整体 **未闭合**。

---

## 5. 写面 / 装置冲突（W1-β 与 f25/f26/f28/f29/f37）

> 依据：S5 `topology.md` §6.3 + f27 spec I9 + R9 规划 §3.3 + f37 spec §三 + f35 B0 note。

| 冲突面 | 涉及方 | 冲突性质 | 处置建议 |
|---|---|---|---|
| **cherry renderer `pages/agents/**`** | **f27**（ClusterTreeTrigger/Panel/Node/Viewport、`AgentChat.tsx` 临时、hooks） vs **f26/f29**（AgentNavbar、EurekaQuickStartButton、permissionModeTool、AgentModal） vs **f25**（TabContainer、`.eureka` 入口） vs **f28**（MessageMenubar、Tabs/Topics） vs **f30**（视觉 token） | 同域多写；f27 的入口挂点是 **AgentNavbar**；R9 P0 临时改 `AgentChat.tsx`（`:634` ingest 防御），P0 完成后须回 AgentNavbar-only | f27 先完成 P0 + 回切 AgentNavbar；f25/f26/f28/f29 未启动前不改同一锚点；i18n/token 由 f30 统一；**f27 与 f26/f29 的 AgentNavbar 交集必须占位避让** |
| **`cherry/.../EurekaAgentService.ts`** | **f27 P-3**（intent 发送） vs **f34 X-1/R2-4**（终止投影去父级 fallback） | 同一文件、不同语义 | **P-3 先，X-1 后**，不得并发（R9 规划 §3.3） |
| **`modules/模块12/**`** | **仅 f27**（domain 恢复归 REC，view 归 P-1/P-2/P-4） | 内部写面互斥 | REC 独占 `src/domain/**`；P-1/P-2 分文件；P-4 单写 Trigger；**其他人只读** |
| **`modules/模块0/**`（U0/guard/bridge）** | **f34**（f34_eureka_guard.py / f34_hang_guard.py） vs **f36**（u0_kernel_adapter / u0_bridge_standalone / start_dev / portSpectrum） vs **f37**（u0_http_bridge.py / u0_governance_consumer.py / u1_* / u2_* / b7_*） | 同目录不同文件；**f27 不写模块0** | f34/f36/f37 文件级互斥；f27 只经 U0 桥/HTTP 消费；共享桥 live 窗口串行 |
| **`public/schema/`** | f27 `subagent/subagent_cluster_actions` 1.0.0；f36 `kernel/kernel_sidecar` 1.0.0；f26 `U7*` / `governance_mode_preset`；f28 顺序消费；f37 新增 4 schema + legacy；blackbox snapshot 1.9.0（f27/f36） | 契约级共享 | 一律 s0601 + Geass + 人类；**R9 intent 帧仅 HD4 临时豁免（main↔renderer raw chunk），不得扩展为 public 先例**；f27 不直接写 `public/` |
| **`modules/模块13/**` + `.anchors/` + U1 账本** | **仅 f37** | 与 f27 无文件交集 | f37 独占；f27 不写 `.anchors` / U1；f37 不写模块12/cherry 集群树 |
| **共享核 4096 / 桥 8770 / dev 窗口** | **f27 R9**（dev-14 live） vs **f34**（T2/T3 live） vs **f36 W6**（shared restart） vs **f37 B7**（bridge worker/CPU） | **装置级串行资源**，非文件冲突 | 任何共享面重启/替换必须 `cross-branch-coordination` + 协同通告；**R9 不重启共享面、不在 live 期改 B7 产品文件**；B7 live 与 R9 live 不得同窗 |
| **f35 未来写面** | f35 SoundBridge/Settings（cherry renderer + main NotificationService） vs f26/f29（settings/i18n） vs f30（brand） | 潜在同域写面；当前 f35 未启动 | f35 启动前先做写面登记；建议后置到 f26/f29/f30 稳定后 |
| **测试装置 / 端口** | f27 dev-14（5187/9347/23347）；f36/f34 各自实例；f37 SI/共享；baseline 5173/9333/23333 | 端口/资源门；baseline 人类自用 | f27 live 只连 offset 14；f34/f36 不占 baseline；共享桥健康度先判；**单轮 ≤5min + deadline + 无窗旗标** |

---

## 6. 结论：W1-β 以最小代价闭合的建议顺序（只建议，不宣称闭合）

### 6.1 最小代价路径（按依赖排序）

| 顺序 | 动作 | 并行性 | 价值 | 前置/窗口 |
|---|---|---|---|---|
| **0** | **冻结现状**：不再改产品代码；记录 R9 冻结哈希 + 三值清单；明确 V2a/V2b/V3/V4 旧证据不得直接沿用 | — | 防证据版本漂移 | 无 |
| **1** | **离线零共享面批**（可并行）：① f27 CP-V 的 GN-004 审查；② f36 W7 文书 + GN-004 T3 + 四锚回写；③ f34 R2-4 单测复跑；④ V3 `origin_kept` 口径裁决（人类/C-CLOSE）；⑤ f35 明确“预留未启动” | **高（无 dev）** | 低成本推进 2 个检查点 | **无 dev/核/桥**；需 GN-004 + 人类 |
| **2** | **解除唯一外部阻塞**：取得 **B7 稳定门 C-f37-9** 证据（单趟<2s / 第二趟 append=0 / 一次受控 eureka 回合 CPU 峰值<30% 5min 回落 / 0 客户端 CPU<1% / healthz 200），或人类批准的共享桥稳定窗口 | 串行 | 决定 R9 live 能否开始 | **f37/B7** + 协同；不得单方重启共享面 |
| **3** | **dev-14 单窗口 live 重取**（冻结 r9 代码，串行 ≤5min/案）：V1 复核 → V2a 批量（2×8–10）→ V2b 六例（含 restored 真实 reload）→ V3（口径修正后）→ V4（e2/e4/f34_t2/f34_t3/gov） | 串行 | 一次性补齐 R9-1~R9-5 主证据 | **dev-14 + 共享核/桥稳定**；f34 T2/T3 借同窗口 |
| **4** | **f34 收口**：用步骤 3 的 V4 证据判定 T2/T3；**root auto 交人类裁**（接受注入证据 / 另设计 / 保持不可判定）；然后 CP-f34-2 + CP-f34-final | 低并行 | 关闭 f34 主体 | 人类 + GN-004 |
| **5** | **f36 收口**：W7 已在步骤 1 完成；W6 live 另开**受控共享面窗口**（或人类批准显式后置“当前不可判定”） | 串行（共享面） | 关闭/显式挂起 f36 | 共享核/桥协同 + 人类 |
| **6** | **f27 CP5**：F1–F6 V10.3 重跑证据 + **f28 达判据** + GN-004 T3 + 人类坐签；f28 未达则只能写“CP5 材料就绪，坐签未达” | 串行 | W1-β 人类门 | **f28（W2）** + 人类 |
| **7** | **CP6 / S5 全局**：S5 W2/W3（f25/f26/f28/f29）+ C1–C12 + C8 + 人类总签 | 后续 | S5 收口 | 全局 |

### 6.2 明确不建议

- **不建议**在 B7 稳定门前硬跑 R9 live：会重复 `L2_LIVE` 的桥 CPU 风暴（699MB 日志 + 持续 checkpoint 对账），拿不到可用证据，且违反共享面纪律。
- **不建议**把 V2b/V3 旧 observed 直接当闭合证据：G2-FIX 改变了 usage/树/归档/孙辈刷新，旧证据版本不符（`G2_FIX.md` §七）。
- **不建议**为 root auto 真实样本阻塞 W1-β：fake provider 已证明机制，真实样本不可稳定构造，应交人类口径裁决。
- **不建议**让 f35 进入本波实现：B1–B4 未启动且不在 S5 C1 清单；保持 B0 设计 + 预留最省。
- **不建议**由 f27 单方签 CP5：坐签③ = f27+f28 合并单元，f28 未启动。

### 6.3 一句话

**W1-β 的最小代价闭合 = 先做零共享面的 CP-V / f36-W7 / f34-R2-4 单测 / V3 口径裁决；再用一个 B7 稳定后的 dev-14 窗口一次性重取 V1–V4（含 f34 T2/T3）；root auto 与 f36 W6 live 交人类决定“接受/后置”；CP5 必须等 f28，CP6 必须等 S5 全局。**

---

## 7. 关键证据索引（便于复算）

| 主题 | 文件 |
|---|---|
| S5 判据/坐签/CP | `.trae/specs/s5-finalization/{spec.md,checklist.md,topology.md}` |
| f27 四锚 | `.trae/specs/f27-agent-cluster-tree/{spec.md,topology.md,tasks.md,checklist.md,note.md}` |
| f27 R9 规划/推进 | `.trae/documents/20261027_模块0_W1beta_R9拓扑与串并行规划.md`；`.trae/documents/20261027_模块0_W1beta_R9_T3T5推进.md` |
| f27 R9 拓扑优化 | `test_reports/f27/r9/topology_optimization.md`；`.trae/specs/f27-agent-cluster-tree/ledger/r9_survey.md` |
| f27 R9 live | `test_reports/f27/r9/live/{L_LIVE.md,L2_LIVE.md,v2a_*.json,v2b/**,v3_cross_turn_*.json,v4/**}` |
| f27 R9 G2-FIX / G-T2b | `test_reports/f27/r9/t3t5/{G2_FIX.md,G2_F34_DIAG.md,G_T2B.md,G_GATE.md,LEDGER.md}` |
| f34 四锚 | `.trae/specs/f34-subagent-hang-guard/{spec.md,tasks.md,checklist.md,topology.md,note.md}` |
| f34 live | `test_reports/f34/f34e/{b6_live/REPORT.md,live/REPORT.md,main_action/REPORT.md}`；`test_reports/f34/f34e/b6_live/root_auto/**` |
| f36 四锚/报告 | `.trae/specs/f36-kernel-independence/{spec.md,tasks.md,checklist.md,topology.md,note.md}`；`test_reports/f36/w6_w7/G6_REPORT.md`；`test_reports/f36/kernel_m13/**` |
| f35 | `.trae/specs/f35-ux-soundscape/{spec.md,tasks.md,note.md}`；`test_reports/f35/b0/**` |
| f37 边界/B7 | `.trae/specs/f37-b7-reconcile-overhaul/{spec.md,checklist.md}`；`.trae/specs/f37-homura-s-gun/{spec.md,checklist.md,tasks.md}`；`test_reports/f27/r9/audit/{B7_TOPO.md,BRIDGE_SPIN_AUDIT.md}` |
| 运行时事实 | `test_reports/runtime_ports.json`（2026-10-30 19:30：dev-default 5173/9333/23333/4096/8770，source=lease）；`test_reports/instances/OFFSET_REGISTRY.md` |

---

**声明**：本报告为只读侦察；未改任何项目文件（唯一写入 = 本文件）；未启停 dev/核/桥；未跑 live；所有 observed 仅为器械级，闭合权归人类/GN-004；不宣称任何 W1-β/S5 支线闭合。
