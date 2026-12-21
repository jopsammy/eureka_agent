# f39 W7 · 机器活测（MDLT） + f28 C8 回退冒烟 · SUMMARY

> 执行身份：G-LIVE 组级 lead（f39 W7 live + f28 C8）
> 时间：2026-11-06 22:40–23:20（本地）
> 实例：dev-45（vite 5218 / CDP 9378 / API 23378）；共享核 4096 pid 3300、共享桥 8770 pid 11180（只读 attach，未重启）；人类 Cherry 23333 pid 16492 未触碰。
> 写面：仅 `test_reports/f39/w7/live_20261105/**`、`test_reports/f28/w1/c8_live_20261105/**`。未写产品码 / public / specs / current-note。
> **不宣称 f39 闭合**；本文只给四值、证据与归因。

---

## 一、Preflight（不过门不注入）

**结论：PASS**（`preflight.json`）

| 门 | 结果 | 证据 |
|---|---|---|
| 实例归属 / offset 45 | PASS | runtime_ports_dev-45.json：pid 29196，offset 45 |
| 端口三源对账 | PASS | runtime_ports = 实际 LISTEN = {vite 30092, cdp/app 29196, kernel 3300, bridge 11180}；kernel lease=ready |
| agent API 200 | PASS | `GET 23378/health` → 200 |
| `madokaEnabled=true`（真实 UI 开关） | PASS | `[data-madoka-switch]` 由 chatbox→eureka，phase=idle（真实点击，非 store 直改） |
| 路由 `#/agents` | PASS | location.hash |
| provider / model / apiKey | PASS | Cherry-deepseek / deepseek-flash，v2 provider apiKey 存在 |
| 输入 textarea | PASS | textarea>0，未 disabled，Enter 注入成功 |
| 资源 | PASS | free ≥ 6144MB（观测最低 12056MB）；app 主进程 RSS 405.5MB（RSS<1GB 按进程口径；dev 整树约 2.1GB，符合 AGENTS 4.15「~2.6GB/实例」） |
| 器械自检 | PASS | CDP=127.0.0.1:9378；page=5218；timeOrigin 记录；DOM 锚点命中>0；注入 nonce 在核消息中可检索；进程 owner 与预期一致 |

---

## 二、逐案四值表

| 判据 | 四值 | 说明 / 证据 |
|---|---|---|
| **T2 单终止按钮** | **PASS** | 单弹层 `[data-terminate-entry]=1`、`[data-terminate-scope]=0`；文案含「及其下级」；预览「将终止该节点及 1 个仍在运行的下级」。`case_product_ui.json` |
| **T3 核 K_target（3 层递归）** | **PASS** | 真实注入形成 A→B（job 已完成、idle）→C（busy）；abort B → 响应 `affectedSessionIds=[C]`，B 不在 K（idle 正确排除）；C 13ms 内停；核 status/DB 对账一致。`case_t3_kernel_k.json` |
| **T4 affected 语义（activity-scoped）** | **PASS** | target B idle + 后代 C running；`affected=[C]`、`affectedRuns=[C/run:...:cascade]`、`targetRunId=null`、`targetTurnSource=unassigned`、`affectedIncludesTarget=false`。`case_product_ui.json` |
| **T5 cascade** | **PASS** | 后代 run `state=cancelled`、`cause=cascade`；`cascade=1`；顶层 `actor=human / state=cancelled / cause=human_terminated`。 |
| **T9 可观测性（record/frame/无残影）** | **PASS（frame 窗口除外）** | record 恰 1 条、`frameId=trm_943f...`；leaf `data-state=cancelled`、`data-cluster-terminated=true`；`runningResidue=0`。**同帧 `frameId` 相等 / ≤200ms 子项 = UNDECIDABLE**（DOM 不暴露 terminal frame 的 frameId；精确埋点被后述 session 绑定异常阻断；轮询差 1085ms 是器械粒度，不判产品红）。 |
| **T6 重试幂等** | **PASS** | 同 `idempotencyKey` 连调两次：两次 `record.frameId` 完全相同（`trm_fc124ca4-...`）；第二次 240ms 命中缓存；`affectedRuns`/`cascade` 均在；目标后代 C 被停。`case_idempotency.json`（raw record：actor=human/state=cancelled/cause=human_terminated；affected=[C]；targetRunId=null；targetTurnSource=unassigned；evidence 2 源：action_receipt(main)+idle_confirm(kernel)；kernelOnly=[]）。 |
| **T10 续接/重激活** | **FAIL（UI）** | 核侧成功：同 session C 收到新 user 消息、busy 约 15s（task_id 续接）。**UI 树始终只有 root（node_count=1），C/B 节点不再出现**。旧 record 查询 API（terminalRecordStore）不存在 → 该子项 UNDECIDABLE。`case_t10_resume_leaf.json` |
| **T11 回合存在性** | **FAIL（UI）** | turn1 原树 3 节点；通过 task_id 召回的 turn2/turn3 树仅 root；无 `[data-r9-instance-id]` / `[data-r9-usage-*]`；归档页对应回合「1 节点」。`case_t10_t11.json`、`panel_tabs.json` |
| **T13 waiting_children** | **PASS** | B `data-state=succeeded` + `data-node-activity=waiting_children`（C running）；子结束后重探为 `completed`（见 caveat）。`case_product_ui.json#/t13`、`toggle_panel.json` |
| **S9 父等待后代** | **PASS** | 同 T13 waiting_children。 |
| **S10 活动范围终止** | **PASS** | target idle + 后代 running ⇒ 入口可用（`data-terminate-disabled` 缺省、`data-terminate-subtree-active=true`）；终止后代 run；`targetRunId` 可缺省。 |
| **S3 输入栏停止主会话** | **PASS（核）/ UNDECIDABLE（UI）** | A（root busy）+ C（descendant busy）同时终止；会话保留。UI 残影/根记录未判：DOM 绑定到空 add-session root（见 §五 O4），root human record 未投递 renderer（W2 R5 残余）。`case_s3_s5.json` |
| **S5 全局停止（root human record）** | **PASS（核）/ UNDECIDABLE（record）** | 同上；未观测到 renderer 侧 root human record。 |
| **S4 子会话视图停止** | **UNDECIDABLE** | 本窗口未执行子会话视图导航+停止；观测动作未发生 ⇒ 不判红/绿。 |
| **f28 C8 i18n** | **PASS** | 真实 renderer i18n 模块（动态 import）三语实测：`compact/failed/fork/revert` 均有真实译文；`undo` 子树可解析（`undo.title` 等）；无 Missing key。locale 三语均含 5 顶层 key。`test_reports/f28/w1/c8_live_20261105/c8_i18n_live.json` |

---

## 三、红先证（两跑）

`red_first.json`：**11 个判据，11/11 判据非恒真**（green fixture 通过、red fixture 抛 `AssertionError`）。产品实测 9 PASS / 2 FAIL（T10、T11）。

复算：`python test_reports/f39/w7/live_20261105/red_first.py`

---

## 四、关键产品发现（最小复现 + 建议修法；未改产品码）

### F39-LIVE-1 · T10/T11：task_id 续接/复用未投影进集群树（产品红）

**现象**：核侧同一 session 被成功复用（新 user 消息 + busy run），但 UI 集群树只剩 root 节点；无 reuse 实例锚点；归档回合显示「1 节点」。

**最小复现**：
1) eureka root A 用 task 委派 B；B 用 task 委派 C；终止 C（或 B 子树）。
2) 向 A 注入新提示词，要求用 `task_id=<B 或 C>` 续接同一子会话。
3) 核 `/session/status` 显示该子会话 busy（真实新 run）；UI `[data-cluster-node]` 只有 root。

**证据**：`case_t10_resume_leaf.json`（C 新 user 消息 + busy；DOM node_count=1）、`case_t10_t11.json`、`panel_tabs.json`（turn1「3 节点」/ 续接回合「1 节点」）。

**建议修法**：在 usage/turn 投影链中，`children` 集不能只取「当前回合 registry 的 running child」；应把 task tool part 的 `metadata.sessionId`（跨回合）纳入 `planUsageInstances` 输入，渲染 origin + `reuse:<origin>:<child>` 实例及两者 `visibleInTurns` 并集；`data-r9-instance-id` 落在 reuse 节点上。节点身份仍保持 session 唯一。

### F39-LIVE-2 · 残留 `requested` run 使 root 永久 waiting_children（风险）

**现象**：核 `/session/status` 全空（无 busy），但 `clusterSubtreeActivity(rootCherry)` 仍返回 `runningRuns=[{state:'requested'}]`、`active=true`；root 节点 `data-node-activity=waiting_children` 持续。

**证据**：`subtree_activity_query.json`（15:10Z A=requested）、`nodes_dump.json`。

**建议**：`requested` run 在对应核 prompt/abort 结束后应 settle/过期（registry 与核状态对账），或对「核 idle 且超过宽限」的 requested 做收敛过滤。

### F39-LIVE-3 · T13 completed 不自动刷新（风险）

**现象**：C 结束后等待 >6s，B 仍 `waiting_children`；关闭/重开面板后立即变 `completed`。

**证据**：`nodes_dump.json`、`toggle_panel.json`。

**建议**：后代终态事件 / state version 变化即重探 `subtreeActivity`，不要只依赖 `vm` identity 变化。

---

## 五、其他观察

- **O1（器械/实例）**：多次「添加会话 + 注入」后，DOM 面板绑定到空 add-session root（root cherry 与核实际 root cherry 不同），导致后续 UI 观测（S3/S5 残影、T9 精确埋点）不可判。已按四值记 UNDECIDABLE，**未据此判产品红**。核侧停止行为仍独立成立。
- **O2（核行为，非 f39 记录缺陷）**：target B idle 时终止其后代 C，B 的 task tool 收到「Background task cancelled」合成 user 消息，B 短暂 busy ~1s 后 settle；该新 run 不在 record affected 中（record 正确排除 idle target）。属 task-tool onInterrupt 语义，建议与 f39 文档交叉登记。
- **O3**：子树查询 `activityUnknown` 未出现假 idle；本次未见 fail-open。
- **O4**：所有长 ping/子会话均已终止；结束时核 busy 会话 = 0。
- **O5（已登记残余 R3）**：record `affectedRuns[].runId` 形如 `run:session_...:1793978123684:1`，其中时间戳等于 `confirmedAt` 附近而非真实 run 起点（W2 已登记 acceptance-snapshot fallback 残余）；不影响本次 T4/T5/T6 判据，但 runId 语义需 WP8-C/WP8-R 收口。

---

## 六、Dev 健康度（结束时；未清理 dev-45）

| 项 | 值 |
|---|---|
| dev-45 | 保留运行（主线程 golden baseline） |
| vite / cdp / api | 5218(30092) / 9378(29196) / 23378(29196) LISTENING |
| 共享核 / 桥 | 4096(3300) / 8770(11180) LISTENING，**未重启/未替换** |
| 人类 Cherry | 23333(16492) LISTENING，**未触碰** |
| 核 busy 会话 | 0 |
| free | 12056MB（≥6144） |
| dev 树 RSS | ~2.1GB（app 主进程 405.5MB） |
| 额外探针子进程 | 无残留；所有脚本均 deadline 内退出 |

---

## 七、未闭合项

1. **T9 同帧**：`frameId` 相等 + ≤200ms 未可判（DOM 无 frame API；精确埋点被 session 绑定异常阻断）。
2. **T10 旧 record 查询**：`terminalRecordStore` API 在 preload 不存在（W8-R 未落）→ 旧 record 可查子项 UNDECIDABLE。
3. **S3/S5 root human record 投递**：renderer 未收到（W2 R5 残余）。
4. **S4 子会话视图停止**：未执行。
5. **f28 C8**：HOME chat 空 topic 无法打开 message menubar；改用真实 renderer i18n 模块 + 三语 locale 实测（5 key 均可解析、无 Missing key）。若要 UI 菜单级证据，需先有含消息的 HOME topic。

---

## 八、证据索引

- `preflight.json` / `preflight.log`
- `case_t3_kernel_k.json`（T3）
- `case_product_ui.json`（T2/T4/T5/T9/T13/S10 + record 详情）
- `case_idempotency.json`（T6 重试幂等 + raw TerminalRecord）
- `case_t10_t11.json`、`case_t10_resume_leaf.json`（T10/T11）
- `case_s3_s5.json`（S3/S5）
- `panel_tabs.json`（回合归档节点数）、`nodes_dump.json`、`toggle_panel.json`、`subtree_activity_query.json`
- `red_first.json`（10 判据两跑）
- `test_reports/f28/w1/c8_live_20261105/c8_i18n_live.json`
- 机器可读汇总：`results.json`

复跑入口：`probe_preflight.py` → `probe_case_t3_kernel_k.py` / `probe_case_product_ui.py` → `probe_case_t10_resume_leaf.py` → `red_first.py`。
