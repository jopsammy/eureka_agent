# f39 · 统一终止语义 · 证据面（checklist.md）

> **锚位**：四锚之「证据面」（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件）。
> **定位**：判据↔证据双向覆盖、检查点三值、红先证模板、器械自检、T1 对照物、停手条件、交付前锚点校验。
> **状态**：**未实现、未闭合**；本文件为规划取证面，未执行任何 live。**v14（T1 第十三轮 P2 回修）**：nodeActivity 载体定案（renderer `deriveNodeActivity`）；`coerceLegacyState` 不变 + `coerceNodeActivity`；`data-node-activity`；tree-leg kernel-only；API shape 统一；写面/authorization 补齐。**v15（2026-11-06）**：W0 产物已交付 + GN-004 W0 警示放行（P0=0/P1=6/P2=12）+ P1-1..P1-6/P2-1..P2-12 回修；**W1 未开始**。

---

## 一、闭合判据 ↔ 独立证据（T1–T13）

| 判据 | 内容（摘要，正本见 spec §四） | 独立证据形态 | 承载 WP | 进度态 |
|---|---|---|---|---|
| **T1 语义冻结** | 裁决五面一致；无 node **执行**分支（coerce/reject 兼容不计）；run/turn 术语一致；**无 occurrence 节点** | 五面对照表（模板见 §一.1）+ 静态检索（node 执行分支命中=0；coerce/reject 豁免；occurrence 命中=0）+ f27 F3/V10.3 同步登记 | WP1/WP2/WP3/WP4/WP8-C/WP8-R/WP9-F27/WP9-M12 | 未开始 |
| **T2 UI 单按钮** | 单次确认弹层内一个终止入口；无 node/subtree 控件 | browser 测试日志：**单弹层** `[data-terminate-entry]`=1、`[data-terminate-scope]`=0；或每节点入口无 scope 控件；**不得用全屏全局计数** | WP4 | 未开始 |
| **T3 核 affected ids** | 只取目标 abort 的 `K_target`；**3 层递归（v12）**：A→B（B job completed）→C（running），abort A 必停 C 且 K_target 含 C；`cancelBackgroundJobs` 沿 session parent 树；`/children` 树腿仅兜底（`R-KERNEL-RECURSE-GAP`）；**task-class 与 governance-child 两腿**：U0 adapter→bridge→cherry 可达，`terminateClusterNode` 用 K_target；governance-child `_handle_child_interrupt` 合并 K→`tryGovernanceChildInterruptOnce`→`interruptGovernanceChildConfirmed` 返回 abortK；**`stopGovernanceChild` 返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧 `.state/.reason` 保留）**；terminate 仅探针 | 真实核探针 JSON（两腿 abort 响应非空、bridge JSON 含字段且 `{"data":...}` unwrap、cherry 非 void、terminateClusterNode 用 K_target、abortK 非空；**`sessionStreamIpc:229-234`/`stopSessionCascade:6325-6361` 旧 `.state` 读取不变**；terminate 探针不计产品 PASS）+ 红先证 | WP1/WP3/WP6 | 未开始 |
| **T4 affected 语义（activity-scoped）** | **no-op 分支（v12）**：仅 `runningRuns(subtree)=∅` ⇒ `already_terminal`、`record=null`、无 K/frame；**record 分支**：`affectedRuns` = 实际取消的**运行 run**（target 有 run 则含 + 后代运行 run，**含 blocked**）；**全 kernel-only 时允许 `affectedRuns=[]`/`affected=[]` + `kernelOnlySessionIds` 非空**；**顶层 actor/state/cause = 终止事务归因，target run 归因在 affectedRuns（若存在）**；`targetRunId` 可缺省；`affected` = session 投影（target 仅自身有 run 时进入）；含可映射后代 + cherryLegConfirmed + treeLegConfirmed；kernelOnly 只放无 cherry 映射（**run 级豁免 R-KERNEL-RUN-1，session 级审计**）；K_target 分区互斥完备；**runId 经受理快照映射；R-RUN-UNMAPPED=0 才 PASS**；**3 层样本：中间 job completed + 孙 running ⇒ K_target 必含孙；缺失却由 `/children` 树腿补停 ⇒ R-KERNEL-RECURSE-GAP 红；tree-leg kernel-only 进 kernelOnlySessionIds + R-TREELEG-KERNEL-ONLY**；**outcomes 的 kernelSessionId 先经 M 映射到 cherry 面；仅 cancelled/failed 矛盾红；succeeded 未 preBusy-busy/unknown/refused/error 记残余不红；kernel-only 对 kernelOnlySessionIds，no-row 不误红**；差集闭集原因；root 例外（§2.1 公式）；**global stop 有 record 才纳入；F20 无 record 登记 R-F20-1**；**preBusy abort 前采集、abort 后过滤；仍 running ⇒ RED(MISSING_CANCEL)** | 契约测试 + 集成 + live 对账（§2.1 分区/并集；`affectedRuns` 按 `(sessionId,runId)` / `affected` 按 sessionId；task-class/governance-child/3 层递归三腿；具体 id/计数；targetRunId 可选；runId 快照；outcomes 映射后矛盾/残余；preBusy 前采后滤、仍 running 即红；F20 无 record 不作对账；不得 outcomes 兜底 governance-child） | WP1/WP2/WP3/WP6/WP8-R | 未开始 |
| **T5 cascade 语义（run 级）** | run 状态机 `cancelled`；记录 `cascade` 按 **`(sessionId,runId)`** 覆盖 affectedRuns 后代 run；root guard=failed/arbitrated（cause 含 hung/timeout）、human=cancelled/human_terminated；root affected 不含根；**F20 迁移前 human_aborted 残余 R-F20-1，迁移后=cascade**；global stop 有 record 才判 | schema 合法/非法矩阵 + live 逐 run 断言（状态机/record 分开）+ 静态禁写（F20 迁移前例外）+ root 两变体断言 + F20 残余登记 + runId 必填 | WP2/WP3/WP5/WP7/WP8-R | 未开始 |
| **T6 一条聚合 record（run 级）** | 一次调用一条；幂等；guard 归并（G1）；root 统一；run 级且旧 run record 不被覆盖（record store + terminalFacts history + 归档） | 单测（同 key 同 record）+ live record 计数 + `terminalRecordStore.get/list` 断言新 run 后旧 record 可查 + guard 计数（G2 已否决） | WP3/WP5/WP8-R | 未开始 |
| **T7 核权威** | 只确证核已停；缺失→unknown；不伪造；`K` 未确认即 T3/T7 失败（不落 unconfirmed 字段） | 对抗用例（不可达/已停/job 缺失）+ 三源对账 | WP1/WP3/WP7 | 未开始 |
| **T8 URSL 分轴** | 终止链无 delete/tombstone/undo/abandon | 静态调用图 + 契约测试 + 代码审查记录 | WP1/WP2 | 未开始 |
| **T9 可观测性** | 每 affected 收敛终态；root 自身由记录顶层/根帧收敛；kernel-only 审计可见；ReceiptDrawer 采用“affected 含 target 后的计数语义”；同帧=`frameId` 相等+时间窗≤200ms；残影=0；global stop 有 record 才判；F20 无 record 记 `R-F20-1`；旧 turn 保留 | MDLT DOM/registry/record 对账 + 残影计数 + kernel-only 审计行计数 + ReceiptDrawer 计数断言 + frameId/时间差断言 + root 帧断言 + 旧 turn 存在性 + F20 残余登记 | WP3/WP4/WP6/WP7/WP9 | 未开始 |
| **T10 续接/重激活** | **前置**：target 子树有任一运行 run 即可终止（activity-scoped；仅全静默走 no-op；target 自身 idle 不阻止终止）；终止 child → 父新信息 → 同 task_id → 同 session 新 run（新 runId）→ node running → 新 record；旧 record 保留（不覆盖）；等待后代期间父节点 `data-node-activity=waiting_children`（`data-state` 仍 succeeded） | **选择器** `[data-cluster-node]`/`[data-state]`/`[data-run-id]`（**新增锚点**）；**API** `terminalRecordStore.get/list`、`terminalFactOf/History`；**命令** `python test_reports/f39/live/t10_reincarnate.py --session <id> --run1 <run1> --run2 <run2> --cdp <9333+N>`；MDLT/集成；**父消费新结果断言**；红先证 | WP8-R/WP3/WP7 | 未开始 |
| **T11 回合存在性** | turn1 生成、turn2 召回：**同一 session 在 turn1/turn2 的 usage/回合视图都存在**（origin 实例 + `reuse:<origin>:<child>`）；**不重复节点 id**；turn1 旧 run 终态；turn2 新 run；归档保留旧 turn | **选择器（现役锚点）** `[data-cluster-node="<child>"]`（唯一）/`[data-r9-instance-id="reuse:..."]`/`[data-r9-usage-instance]`；**API** `planUsageInstances`/`annotateUsageNodes`/`projectUsageInstanceIds`/`buildTurnArchive`；**命令** `python test_reports/f39/live/t11_turn_existence.py --child <id> --turn1 <o1> --turn2 <o2> --cdp <9333+N>`；断言 **两实例 `visibleInTurns` 并集覆盖两回合**、0 交集、旧 turn 保留、无 occurrence；红先证 | WP9-F27/WP9-M12/WP7 | 未开始 |
| **T12 run 契约/状态（WP8-C）** | runId 不变式冻结；turnId 来源标签；`subagent_state` run incarnation + **`nodeActivity` 投影**（waiting_children 非 run 态/非 isRunning）；`subagent_tree` 1.0.0；无新 terminal→running 边；消费者审计 PASS；**`coerceLegacyState` 返回类型/行为不变（`waiting_children` 仍 unknown，不抛错）；新增独立 `coerceNodeActivity`；`deriveProjections(state)` 签名不变** | 契约测试 + 静态断言（runId 唯一/无 waiting 转移/isRunning 不含 waiting/coerce 签名不变/无 occurrence）+ 消费者审计表；红先证 | WP8-C | 未开始 |
| **T13 父节点投影 waiting_children** | 父 run 已 `succeeded`（run 状态不改写）、子树仍有运行 run ⇒ 节点 **`data-node-activity=waiting_children`**（nodeActivity 投影；`data-state` 仍 run state；不得 completed/succeeded）；全部结束 ⇒ completed/原终态；`subtreeActivity` cherry 聚合、renderer 只投影；unknown/spawn 宽限不判 completed/inactive | 选择器 `[data-cluster-node]` + **`[data-node-activity="waiting_children"]`**（不得断言 `data-state=waiting_children`）；API `subtreeActivity(sessionId)`（`{sessionId, active, runningRuns:RunRef[], runningSessionIds, activityUnknown, source, observedAt, spawnGraceUntil?}`）；命令 `python test_reports/f39/live/t13_waiting_children.py --parent <id> --child <id> --cdp <9333+N>`；红先证（子孙运行中父 completed / waiting 进 isRunning / 改 data-state 即 FAIL） | WP3/WP7/WP9-F27/WP9-M12 | 未开始 |

> **双向覆盖**：T1–T13 与 WP1–WP9 无漏无余（spec §四「承载 WP」列 ↔ topology §二 WP 列）；S1–S10 场景映射见 spec §4.1。空项必须登记理由，不得沉默。
>
> **三值口径（rules-5）= 已闭合 / 未闭合 / 当前不可判定**；上表「进度态」只是执行进度（未开始/进行中/阻塞/已完成），不替代三值。

### 一.1 T1 五面对照模板（P2）

| 面 | 对照物 | 判据 | 证据 |
|---|---|---|---|
| spec | spec §二/§2.0/§2.1 | 裁决 + run/turn + root/K 分区 | 行号引用 |
| 契约 | cluster_actions + root + state/tree schema | 字段/版本/root/run/turn 变体 | s0601 包/契约测试 |
| 核 | `affectedSessionIds` | `K` 与 status/DB | 探针 JSON |
| cherry | record/frame | 一条聚合 run record + root human/guard + F20 定案 | 主进程测试 |
| UI/测试 | module12/ReceiptDrawer/R2 | 单弹层入口 + 按 affected 含 target 语义计数 + node 断言改/迁 + **usageInstances reuse instance（无 occurrence 节点）** | browser 日志 |

---

## 二、检查点（CP0–CP6）三值 / 进度

> **三值（rules-5）= 已闭合 / 未闭合 / 当前不可判定**：下表当前全部为 **未闭合**；「未开始/待复审」是进度态，不替代三值。

| CP | 内容 | 门 | 进度态 |
|---|---|---|---|
| **CP0** | 四锚 + note 齐备 + 变更档落盘 + **W0 契约/核/投影草案已交付** + GN-004 T1（**W0 审查 = 警示放行 P0=0/P1=6/P2=12；回修 v15 已落纸**） | T1 组织审查 | **W0 产物已交付；T1 警示放行；三值=未闭合；待 V1/V2 复审** |
| **CP1** | V2 核授权 + 契约条件式版本（root 统一 + cluster_actions + **subagent_state/tree run/turn**）s0601 冻结（V1）；root 2.0.0 契约复验 38/38（**W0 draft 38/38 已自检；落位后复验待 V1**） | 人类 V2/V1 + Geass | **未开始（W0 草案已备）** |
| **CP2** | 核 affected ids 实现 + 契约测试（T3/T4） | 通道 A | **未开始** |
| **CP3** | cherry 聚合 + UI 单按钮 + ReceiptDrawer + **run/turn 投影**（T2/T5/T6/T9；module12 需 AUTH-UI/AUTH-TEST/V5） | 通道 A + 组件测试 | **未开始** |
| **CP4** | f34 guard 对齐（T6/T13；G1 已定，f34 ack/JOINT-F34 + T3-5 四覆盖重算 + **f34 不消费 waiting_children（边界：cherry gate 负责树级活动）**；**C-f34-3 双态：f34 §23.2 授权闭合 / f39 重算未达成；ERRATA 前不得引用为 f39 绿证**） | f34 ack + JOINT-F34 + 通道 A | **未开始** |
| **CP5** | 双通道全绿（T1–T13 全部证据齐；S1–S10；红先证 + 自检 + 四值） | 通道 A + 通道 B | **未开始** |
| **CP6** | 人类终验 [V]（体验/价值） | GN-004 + 人类 [V] | **未开始** |
| **CP-G2** | **主线程 G2 全局锚点同步**（`current-note.md` 七字段）；子代理只读 | 主线程 closeout | **未开始** |

> CP0–CP6 + CP-G2 为全局闭合前置；**任一未闭合不得宣称支线闭合**。若最终判定无全局影响，须显式 `G2=N/A + 理由`。

---

## 三、红先证两跑模板（每案必填）

```text
判据: <T#-子项>           复算命令: <command>
RED : 期望 AssertionError -> <red_run.log 摘要，含实际输出>
GREEN: 期望通过           -> <green_run.log 摘要>
结论: 判据非恒真 = RED+Green 同时成立
```

**纪律**：
- 新增/修改判据必须**先能红**；恒真判据 = 无区分力 = 不采信。
- 不得用「UI 点选通过」代替行为系统（MDLT 必须走提示词注入 → 端到端逐环机判）。
- 红先证记录为案卷必填项（含复算命令）。

---

## 四、器械自检项（报结论前必交）

| 观测类型 | 自检项 | 不成立后果 |
|---|---|---|
| **reload 类** | `timeOrigin` 已变 + `nav_type=reload` | 判 UNDECIDABLE，不报红/绿 |
| **DOM 类** | 目标锚点 `querySelector` 命中数 > 0 | 不得报「渲染缺陷」；UNDECIDABLE |
| **注入类** | 注入内容在核侧可检索到 | 视为观测未发生 → UNDECIDABLE |
| **进程/端口类** | 目标 PID / 端口 owner 与预期一致（IPv4/IPv6 全 owner 去重，禁 `Select -First 1`） | 判 BLOCKED/UNDECIDABLE |
| **前置配置门** | 实例归属、端口三源对账、agent API 200、`madokaEnabled=true`、路由、provider/model、输入口、资源（free≥6144MB、RSS<1GB） | 任一不满足 → BLOCKED，**不得注入** |

> **四值**：只有「前置 PASS + 器械自检 PASS + 逐环判据满足」才 PASS；`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿。

---

## 五、T1 对照物清单（GN-004 T1 必备输入）

> GN-004 必须**独立读取原文**，不接受节选摘要。

- [ ] `spec.md`（全文）
- [ ] `topology.md`（全文）
- [ ] `tasks.md`（全文）
- [ ] `checklist.md`（全文）
- [ ] `note.md`（全文）
- [ ] 分析全文 `.trae/documents/20261105_模块0_全局终止语义分析.md`（尤其 §2.1/§5/§6/§8/§11）
- [ ] **run 设计全文 `.trae/documents/20261105_模块0_run级生命周期与回合存在性.md`（§一/§二/§三/§五）**
- [ ] **父会话 idle 调查全文 `.trae/documents/20261105_模块0_父会话idle与后代运行态调查.md`（§6/§7）**
- [ ] f27 四锚（spec/topology/tasks/checklist）+ note；**特别核对 F3（node/subtree）、V10.3 冻结 UI**
- [ ] f34 四锚 + `ledger/v3/eng_terminate.md`（superseded 注记）+ `ledger/v3/f27_iface.md`
- [ ] `public/schema/subagent/{subagent_cluster_actions,root_terminal_record,subagent_state,subagent_tree}.schema.json` + `CHANGELOG.md`；**root 旧 const（guard/failed/human FORBIDDEN）**
- [ ] 现役代码证据：`EurekaAgentService.ts`（terminateClusterNode/stopSessionCascade/affectedFromOutcomes/全局停止/F20/**buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707**/**stopGovernanceChild:5296-5303 + 5360-5368**/**interruptKernelSession:1567**/**interruptKernelSessionById:4732**）、`useClusterTreeActions.ts`、**`ClusterTreeTrigger.tsx` terminalFacts 7 点（675/748/896/1058/1140/1167/1264）**、`terminalFacts.ts`/`useClusterTerminalFacts.ts`、**cherry renderer `services/subagent/subagentState.ts`（nodeActivity/coerceLegacyState）**、module12 `TerminationModal.tsx`/`NodeActionPanel.tsx`/`ReceiptDrawer.tsx`/**`src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts`**、`R2TerminationAtomic.r2.test.tsx`、**`u0_kernel_adapter.py:988-1008` / `u0_http_bridge.py:3707-3726`**、opencode `session.ts`/`run-state.ts`/`task.ts`/`background-job.ts`/httpapi session
- [ ] 变更档 `.trae/documents/20261105_模块0_f39统一终止语义立项.md`
- [ ] **spec §十三 人类授权记录（2026-11-05）** AUTH-K / AUTH-C / AUTH-CH / AUTH-UI / **AUTH-TEST** / **JOINT-F34** 与 `ledger/authorization.md` 一致
- [ ] 独立集 checker：`test_reports/f39/graph/{edges.json,check_independent_set.py}` + `P0..P7.log` + `ALL.log` + `ORDER.log` + `RED_conflict_expected.log` + `RED_order_expected.log`

---

## 六、停手条件（任一命中即停）

1. V2 核授权未获 / s0601 未批 / §4.2.1 未补列（含 R2/ReceiptDrawer）→ **停手**，不得越权；**A-AFFECTED 已定（A1），A2 已删除，不得回退**。
2. f34 ack / JOINT-F34 / T3-5 四覆盖重算未确认 → WP5 **停手**（G1 已定；C-f34-3=未达成；N6/N13 待裁）。
3. f27 owner 令牌 / V5（F3/V10.3 同步）未过 → WP4 **停手**。
4. 共享核/桥需重启 → 协同 §4.15，未 ack 不停。
5. 资源门失败（avail<6144）/ 单案 >5min → **停手上报**（§4.16）。
6. 器械自检不成立 / 观测动作未发生 → `UNDECIDABLE`，不得报产品红/绿。
7. 发现要改 `public/` 但无 s0601 / 要改 f27/f34 未授权区段 → **停手**，返回闸门包。
8. K 分区/映射（`M`）未冻结或 `kernelOnlySessionIds` 对账不闭合 → T4 **停手**。
9. root 版本未过 V1 → 不得落 root human 变体；旧 guard-only 语义保持。
10. F20 无 record 被当作有 record 对账 → **停手**，改记 `R-F20-1`，不得写「一律」。
11. `scope=node` 请求未 reject/coerce，或 affected 仍按 scope 截断 → **停手**（T3-5 重现）。
12. runId/turnId 不稳定或 key 漂移 / `R-RUN-UNMAPPED` 无法归因 → WP8/WP9 **停手**。
13. f27/f34「终态不可逆」ERRATA 未取 → WP8/WP9 **停手**，不得静默改判。
14. 出现 occurrence 节点 / `subagent_tree` id 重复 / `turnArchive` 跨原点 id 交集非 0 → WP9 **停手**（回退到 usageInstances reuse 实例口径）。
15. record store 覆盖旧 run record / retention 淘汰当前 run record → WP8-R **停手**。
16. terminalFacts 7 点任一直接读原始 map / 旧 fact 压制新 run → WP9-F27 **停手**。
17. `subtreeActivity` 查询失败/超时被当作 completed，或 renderer 自行 BFS 取代 cherry 聚合，或 **spawn→runner-busy 出生宽限内被判 inactive** → WP3/WP9 **停手**（判 `activityUnknown` / `nodeActivity=waiting_children`）。
18. 3 层递归样本（中间 job completed + 孙 running）核 abort 未停孙且 `/children` 树腿未兜底 → WP1/WP3 **停手**；`R-KERNEL-RECURSE-GAP` 未登记不得判 PASS。
19. 父在子孙运行中显示 `completed` / `succeeded` → T13 FAIL，WP9 停手。
20. `coerceLegacyState` 抛错/改签名，或缺少独立 `coerceNodeActivity`，或 `isRunning` 混入 waiting → WP8-C **停手**（nodeActivity 投影层）。
21. `subtreeActivity` BFS 无 deadline / 无界循环，或 cherry/核 id 空间混用，或 unmapped 核 child 未记 `R-SUBTREE-KERNEL-ONLY` → WP3/WP9 **停手**。
22. no-op 判定前未 merge cherry registry（blocked/requested/settling）→ WP3 **停手**；blocked-only 必须 active。
23. `activityUnknown`/spawn 宽限且 `K=∅` 时产 record/frame 或伪造 `already_terminal` → WP3 **停手**（应走 `R-ACTIVITY-UNKNOWN-NO-K` 无 record 路径）。

---

## 七、交付前锚点校验（rules-5 §4.3）

- [ ] 任务四锚闭合信号全部满足（T1–T13 + S1–S10）
- [ ] note 终态处理已标注（本支线：未终结）
- [ ] `.trae/documents/` 变更档最终结果已填
- [ ] 三段交接完整（过程 + 状态 + 结果）
- [ ] 未闭合项显式列出（非沉默）
- [ ] `current-note.md` G2 同步（**主线程 closeout；子代理只读**；CP-G2）
- [ ] f39 ledger（`ledger/{G-KERNEL,G-CHERRY,G-TEST,G-RUN,G-TURN,closure,authorization}.md`）齐备
- [ ] 独立集 checker 日志齐（`test_reports/f39/graph/P0..P7.log` + ALL/ORDER + RED_conflict/RED_order）
- [ ] root 统一/版本条件式/消费者审计记录齐
- [ ] 无代 GN-004 / 人类签收

---

## 八、三段交接（本文件）

- **(1) 工程过程**：读 spec 四锚 + run 设计全文 → 建 T1–T13↔证据表 → 定 CP0–CP6 + CP-G2 → 落红先证/自检/对照物/停手/交付校验；v9 run/turn；v10 第九轮；v11 第十轮；v12 第十一轮；v13 第十二轮；**v14 第十三轮（nodeActivity 载体 / coerceNodeActivity / data-node-activity / tree-leg kernel-only / API shape / 写面授权）**；**v15（W0 交付 + GN-004 W0 警示放行 + P1/P2 回修）**。
- **(2) 交接状态**：取证面规划已定义；**三值 = 未闭合、进度 = W0 已交付/W1–W7 未开始**；未执行任何 live；**v15 未实现、未闭合、T1 警示放行；V1/V2 可提交但不可冻结/开工；W1 不开始**。
- **(3) 最终结果**：W0 证据 = `test_reports/f39/w0/**`（34/34、root 38/38、oneOf 4/4、invariants 4/4、activity 11/11、truthiness 3/3、semantic 20/20）；无闭合声明。


## 2026-11-07 05:xx 证据现状（W7 部分）

- PASS（适配器）：T10 run-state、T11、T13 B级、T13 root级、LIVE-1/2/3；证据 = 	est_reports/f39/w7/fix_20261106/runstate_20261107/**。
- UNDECIDABLE：T10 主进程 runId 逐字一致（runId parity 任务取消，无 
esults.json/	ime_wall.json）。
- BLOCKED(resource)：cherry renderer-browser ≈1037MB、web typecheck ≈1243MB；人类批准 1536MB，待复跑。
- 测试事故：runId parity live 探针直跑、无适配器墙/同步调用超时；D-T2 + D-T4；不得写成产品红/绿。
- f39 未闭合；本清单不据上述 PASS 宣称 W7 全绿。

## 2026-11-07 06:xx 证据补充（T10 parity / heavy）

- **T10 main runId 逐字一致 = PASS**：`adapter_t10_parity_r1`（29.379s，4 samples exact，mismatches=[]，value `run:session_1793978118441_d9mfzv4eu:1794000867528:2`；red-first non-tautological）。
  - 证据：`test_reports/f39/w7/fix_20261106/runid_parity_20261107/adapter_t10_parity_r1/**`。
- **T11 本次 = UNDECIDABLE（D-T3 fixture）**：pre current scene 仅 root（node_count_pre=1），archive history=11 / current_turn_multinode=true；`T11_turn1_origin_nodes` 前置错误。前次 T11 PASS 仍为历史有效证据；本次不判产品 FAIL。
- **D-T1**：探针 `value=FAIL` 但 exit 0，适配器记 PASS；该 case 不得作为整体 PASS 证据；须修 exit code 映射。
- **T13/LIVE2/LIVE3 = PASS**：B waiting→completed 自动刷新，panel_reopened=false；idle active=false。
- **Heavy**：renderer-browser 3/4 PASS（ClusterTreeTrigger / ClusterTreeReuse / terminalFacts）；`R4Integration` BLOCKED(resource)（child RSS≈1529MB，1536 门）；`typecheck web` BLOCKED(resource)（4 次，child RSS≈1631MB，1536 门）；**不升 1536、不写 PASS**。
- 证据：`.../rb_1536_split/**`、`.../typecheck_web_1536*/**`。

## 2026-11-07 09:2x 证据补充（L-4：T11 专用 / D-T1 / heavy）

- **四锚已读**：spec / topology / tasks / checklist + note（2026-11-07 09:2x）。
- **preflight 45 = PASS**：`test_reports/f24gb/live_window/preflight_45.json`（14/14 checks；avail 15852MB）；F40 证据 `.../preflight45_20261107/**`（4.396s）。
- **D-T1 修复红绿**：`.../dt1_redgreen_20261107/**`（PASS 0.583s）；RED=`AssertionError: D-T1 counterfactual: FAIL->0 must be false`，GREEN=PASS，WIRING=PASS，`non_tautological=true`。映射 = PASS 0 / FAIL 1 / UNDECIDABLE 3 / BLOCKED 3；未知值保守 3。反向证据：`.../parity_rerun_20261107/**`（value=UNDECIDABLE → exit 3 → 适配器 FAIL，非 false green）。
- **T11 专用 turn1→turn2 = PASS**：`.../t11_dedicated_20261107_r2/**`（18.772s，12/12 checks）：
  - turn1 origin `msg_1b16da149001YfWmZ1qWo4t1fi` → points `[root, session_1793978118441_d9mfzv4eu, session_1793978119060_8c5n22ulk]`，turn2 后保留；
  - turn2 reuse `reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:session_1793978118441_d9mfzv4eu`，`usageOrigin == archive.currentOrigin`；无重复 id；archive history=13；无 renderer exception；
  - 自检 PASS；红先证 non-tautological；D-T3 口径 = turn1 以归档历史为准（不强制 current scene）。
  - 内部证据：`live/t11_dedicated/run_20261107T013018Z_r2/**`。
- **T11 r1 = UNDECIDABLE（测试缺陷，非产品红）**：新 oracle 误读 `history` 层级，red-first green 失败 → 器械门判 UNDECIDABLE；已修复后 r2 PASS。
- **T10 parity 旁证 = UNDECIDABLE（D-T4 采样）**：`.../parity_rerun_20261107/**` 仅 1 sample / main_run_id=null；T11 子检查 11/11 true；历史 T10 parity PASS 保留，不判产品红。
- **Heavy 1536**：`.../rb_1536_rerun_20261107/**` = ClusterTreeTrigger / ClusterTreeReuse.r5b / terminalFacts.r8e4 全 PASS（18.575 / 15.412 / 4.824s）；`.../rb_R4_1536_rerun_20261107/**` = R4Integration BLOCKED(resource)（child RSS max 1517.672MB + adapter 27.492MB > 1536；orphans=[]）；typecheck web 未复跑、保持历史 BLOCKED（≈1631MB，无 2G 审批），**不写 PASS**。
- **未闭合**：f39 整体、T10 parity 稳定采样、R4/typecheck 资源残余、G2（主线程）。本轮未写 current-note / public / 产品码 / rules / 根 AGENTS / offset47/48；未宣称 f39/S5 闭合。

## 2026-11-08 证据补充（D-PL-2：V1/V2 人类确认终态）

> 性质：落账 append；**不改写上方 T1–T13 / CP 表与既有证据**；不宣称 f39/W1/S5 闭合。人类确认动作 = D-PL-2（2026-11-08），本叶只落账。

| 原判据行 | 测量时点（保留） | 本次落账后口径 | 证据 |
|---|---|---|---|
| W1-22 V1 契约治理终态 | `awaiting_human`（`w1_closure_ledger.md` 原文） | **人类确认终态（D-PL-2）** | 人类 2026-11-08 裁决；`authorization.md` V2-1/V2-2 段；`decision_reconciliation/pl_record.md` |
| W1-01b V2 治理账本终态 | `awaiting_human`（同上） | **人类确认终态（D-PL-2）** | 同上 |
| W1-25 f39/W1 整体 | 未闭合 | **仍未闭合**（V1/V2 确认不改变残余） | 残余：W1-12/13/16/17/18/19/20/23/24；GN-004 + 人类 [V] + G2 |

- **边界**：本表是**治理终态的落账**，不是产品 PASS；`w1_closure_ledger.md` 未改（原文保留为测量时点，终态以人类裁决 + note/tasks/checklist 为准）。
- **未写**：current-note / public / 产品码 / rules / 用户 DECISION_SHEET。
