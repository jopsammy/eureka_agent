# f27 R8 E3 — 汇报来源「数据未接入」根因与红先证

> 叶：E3（report）。结论只闭合 E3；不宣称 R8 / T3 / 全闭合。
> 契约：`test_reports/f27/r8/GROUP_CONTRACT.md` §3。

## 1. 根因（file:line 三件套）

| # | 位置 | 缺陷 |
|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:268-276`（修前） | 非终止节点 `outputMd = blockDecision ?? childReport`：**块 decision 压过真实子会话 report**，与 GROUP_CONTRACT §3「子会话消息优先」相反。 |
| 2 | `modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:291-296`（修前） | `outputDisplay` 为空时一律渲染 `emptyText = detailEmptyTextOf(state)`（非运行固定 `数据未接入`）——**loading / error / 真无汇报 / 读取失败不可区分**。 |
| 3 | `modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:176`（修前） | 抽屉默认 `emptyText='数据未接入'`，把「无来源」与「读取失败」混同。 |
| 4 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:606-611`（修前） | `hostDetailOf` 把任意非 stale 的 `block.decision` 标为 `block` 真实来源——**协调器通用对账文案（`核态对账：…（协调器观测）`）冒充汇报**。 |
| 5 | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts:337-349`（修前） | 无 raw 即返回 EMPTY_DETAIL；刷新失败时 `error` 被 `error:null` 覆盖，读取失败不可见。 |

**直接现象链**：选中节点 → `useClusterChildDetail` 处于 `loading`（约 0.6–1s）→ 抽屉已可打开 → `childReport=null`、块 decision 为空/通用 → `数据未接入`；即使 childDetail 就绪，直派叶的**通用对账 decision 仍覆盖真实汇报**（如 `并行测试A` 显示「核态对账…」而非 `general`）。

## 2. pre-fix 红（真实 live）

- 证据：`test_reports/f27/r8/e3/pre_fix.json`（同内容 `archive_pre_fix.json`；01:05 实跑，provenance 已注记）。
- 环境：CDP 9333 page websocket；`live_lock('E3')`；归档场景选中旧回合节点；每轮 4.89s。
- 关键观测：

| 节点 | GetHistory（IPC） | 核 assistant 原文 | 修前抽屉 |
|---|---|---|---|
| `session_1792942043924_08hesyz0b`（嵌套叶「汇报名字」） | `ok` / 2 条 | `我是 opencode CLI agent，模型标识为 Cherry-deepseek/deepseek-flash。` | 任务/汇报均 `数据未接入`，`data-review-source=none` |
| `session_1792942013736_op6rg720u`（并行测试A） | `ok` / 2 条 | `general` | 任务=委派块；汇报 `数据未接入`，source=`block` |
| `session_1792942017541_k6764vlta`（并行测试D） | `ok` / 2 条 | 真实汇总表 | 任务=委派块；汇报 `数据未接入`，source=`block` |
| `session_1792942095624_hlaj7eb5w`（叶长文本） | `ok` / 2 条 | 空（真无汇报） | 汇报=**通用对账文案**（`核态对账：…（协调器观测）`），source=`block` |

- 加载竞态证据（01:18 fiber）：同一真实节点 `childDetail` current=`loading`、alternate=`ready`（report `E1R8R3OK`, source `message`）→ 抽屉在 loading 窗口落 `数据未接入`。
- 红先证（反事实）：修前 `op6rg720u` 抽屉文本**不含** `general` 且含 `数据未接入`；若判据声称「有 general」应抛 `AssertionError`（已实际观察到失败态）。

## 3. 必须排除的候选来源链（逐一）

| 候选 | 结论 | 证据 |
|---|---|---|
| a) 选中节点不在 `delegatedSessions` | **排除** | op6rg720u / k6764vlta 的 `hostDetailOf` 返回了块 task（抽屉「任务=委派块」）；08hesyz0b 为嵌套叶，DB 行存在（`agents.db` `sessions` 查询命中，parent=k6764vlta），节点在归档 VM 中可选中。 |
| b) `AgentMessage_GetHistory` unavailable / confirmed-empty | **排除** | 四个节点的 IPC 信封均为 `status=ok`（2 条消息）；核 `/session/{kernelId}/message` 原文可取（映射见 `agents.db.agent_session_id`）。 |
| c) 子会话 assistant 存在但 `parseChildSessionDetail` 选错 | **排除** | 同一信封数据在 post-fix 渲染出 59 字 / 7 字真实汇报（source=message）；纯解析模型单测覆盖 message/block/termination/none。修前失败点是 **loading 窗口** 与 **块优先级**，不是解析。 |
| d) 块 decision 有值但被 stale/decisionSource 误判 | **部分成立（另一缺陷）** | 08hesyz0b / op6rg720u 的空白不是 stale 导致；但 hlaj7eb5w 的通用对账被当真实 block（`decisionSource=block`）。已在 `hostDetailOf` + 来源模型双重过滤。 |
| e) 父消息已收到汇报但 UI 未使用 | **存在但本轮不使用（残余）** | 根 assistant 文本含 `A … general` / `D1 …`；k6764vlta assistant 含子代理摘要（`parent_evidence_probe.py`）。但渲染层只有 **kernel `ses_...` id**，无法在 E3 写面内精确映射到 cherry child id（需主进程 `agents.db` 映射，跨 E2/主进程写面）。按契约「无法定位就不使用」，不把父自身文字当子汇报。 |
| f) 根/当前回合 scoping 过滤子会话消息 | **排除** | 归档节点选择时 `originInputId=null`（仅根卡传 origin）；子会话 GetHistory 返回 2 条且 post-fix 渲染成功。 |

## 4. 修复

- 新增纯模型 `modules/模块12_集群树可视化/src/view/reportSourceModel.ts`：
  - `resolveReportSource` 输出 `{kind:'real'|'termination'|'none', source:'message'|'block'|'termination'|'none', text, placeholder, loading, error}`；
  - 优先级：message → 真实 block（非终止摘要/非通用对账）→ termination → none；
  - 通用对账/终止回执识别（`isCoordinatorReconciliationText` / `isTerminationSummaryText` / `isRealBlockDecision`）；
  - `loading` → `正在读取子会话…`；`error` → `数据未接入（读取失败：…）`；真无 → `无汇报`。
- `NodeDetailCard` 只消费模型；loading 不再显示 `数据未接入`；任务/汇报各自空态；`data-detail-source` 增补 `none`。
- `ClusterTreeReviewDrawer` 默认空态 `无汇报`，支持 `taskEmptyText` / `reportEmptyText`。
- `hostDetailOf`：通用对账 decision 不投影为真实 block（保留真实 decision）。
- `useClusterChildDetail`：刷新失败保留 `error`（可见），不再静默覆盖。

## 5. post-fix 绿（真实 live）

- 证据：`test_reports/f27/r8/e3/post_fix.json`。
- 器械自检：`archiveRows=8`、`domAnchor=29`、`timeOrigin` 前后一致（`1792951456682.8`）、`duration=87.58s < 300s`。
- 断言 **10/10 通过**，三态各 ≥1：

| 态 | 节点 | 实测 |
|---|---|---|
| real / message | `session_1792942013736_op6rg720u` | `general`（不再显示通用对账） |
| real / message | `session_1792942043924_08hesyz0b` | `我是 opencode CLI agent，模型标识为 Cherry-deepseek/deepseek-flash。` |
| termination | `session_1792942044192_lvejxna1p` | source=`termination`，`终止摘要（无真实子会话汇报）` + `（无最终汇报；终止原因见「终止」行）` |
| none | `session_1792942095624_hlaj7eb5w` | source=`none`，`无汇报`（通用对账不再冒充） |

- loading 态实测（首次 post-fix 运行未就绪时）：`正在读取子会话…`，**不含** `数据未接入`。

## 6. 测试数字

- module12 全量：**10 files / 108 tests passed**（包含新增 `reportSourceModel.r8e3.test.ts` 12 tests）。
- cherry renderer-browser 相关：**3 files / 61 tests passed**（`NodeDetailReportSource.r7` 8、`R4CardJump.r4` 36、`ClusterTreeTrigger` 17；R8 E3 用例并入 R7 文件以命中既有 include）。
- 追加回归：**5 files / 36 tests passed**（ReviewDrawerOverflow、NodeDetailTerminationReport、R4ArchiveGovernance、R4Integration、ClusterTreeDetail）。
- typecheck：module12 `tsc --noEmit` RC=0；cherry `tsgo --noEmit -p tsconfig.web.json` RC=0。
- 红先证：单测/组件测试均含反事实 `expect(() => ...).toThrow()` 断言；live 红见 §2，绿见 §5。
- 既有断言更新（非放宽）：`R4CardJump.r4` 的 R5b「块投递优先」与 R5-24「非运行=数据未接入」按 GROUP_CONTRACT §3 改为「子会话消息优先 / 真无汇报=无汇报」，反事实断言保留；未删除或弱化任何区分力断言。

## 7. 残余 / 需重启项

- **残余 1（父消息来源）**：父 assistant/tool 结果确实含子代理回报，但渲染层无法把 kernel `ses_...` 精确反查到 cherry child id（需主进程映射）；本轮按契约不使用，留待主进程/跨叶能力补齐。
- **残余 2（通用对账文案来源）**：`hostDetailOf` 直接按文本模式过滤协调器文案；若未来出现新的通用文案形态，需扩展 `isCoordinatorReconciliationText`（已有单测锁三种前缀）。
- **残余 3（历史块决策）**：无终止事实、块文本为人类终止回执的旧数据，归 `termination`（由 `isTerminationSummaryText` 识别），不保证 reasonCode 字段存在（仅展示块原文）。
- **需重启项**：**无**。本轮只改渲染层（cherry renderer + module12 view），HMR 已生效并用 live 验证；主进程 bundle 未改。
- 未宣称 R8/T3/全闭合；组级回归与 GN-004 由 group lead 执行。
- 本次未拉起任何子代理（无 task_id）。
