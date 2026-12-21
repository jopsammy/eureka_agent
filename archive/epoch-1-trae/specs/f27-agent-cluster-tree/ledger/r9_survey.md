# f27 R9-0 调研台账（预委派 / 跨回合 / 治理终止 / module12）

> 日期：2026-10-27。状态：**调研完成，拓扑待人类裁决**；不宣称 R9 / W1-β 闭合。
> 依据锚点：[20261027_模块0_W1beta_预委派与集群树反馈.md](file:///d:/eureka_agent/.trae/documents/20261027_模块0_W1beta_预委派与集群树反馈.md)；f27 四锚。
> 本表为 R9-0 的第二落点；子代理 `task_id` 由主线程从 task 工具结果逐字捕获。

## 一、子代理台账（rules-7 §四 / §十一）

| 阶段标签 | [P]组 | subagent_type | description | actual agent id (task_id) | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| R9-P1 | P1 | general | 预委派 T1/事件链/插入点 | `ses_e86ed7ccbffejrogAqrInqPiaG` | `test_reports/f27/r9/survey_predelegation.md` | 已完成 |
| R9-P2 | P1 | general | 同 session 跨回合归属 | `ses_e86ed5de3ffeVvE4T4EZcxsHwt` | `test_reports/f27/r9/survey_cross_turn.md` | 已完成 |
| R9-P3 | P2（独占 live 窗口） | general | 治理族终止崩溃 P0 复现 | `ses_e86ed3a7cffedqXqpJUqquc8Ju` | `test_reports/f27/r9/survey_governance_crash.md` + `governance_crash/` | 已完成（复现 2 次） |
| R9-P4 | P1 | general | module12 恢复可行性 | `ses_e86ed1c5bffeG1CP9wYykBm7hy` | `test_reports/f27/r9/survey_module12_recovery.md` | 已完成 |
| R9-OPT | — | general | 拓扑策略优化提案 | `ses_e867cae85ffec4HZhkrj2oDcGH` | `test_reports/f27/r9/topology_optimization.md` | 已完成 |
| R9-GT1 | — | GN-004 | G-T1 轻审查（拓扑） | `ses_e865d1857ffe0zizRYG5K3NM5D` | 本文件 §五 | 已完成（BLOCK 轻/单点 P0-1；已修正待复呈） |

## 二、结论摘要（逐项，含证据）

### 2.1 预委派 / T1（P1）

- **T1 无可用提前量**：核 `tool/task.ts` 的 `ctx.ask` 权限求值与 child `sessions.create` 相差约 1ms；task tool part / 桥 `tool.called` 均晚于 child 4.6–11.7s（工具先执行、part 后发布）。`block.createdAt` 是父占位块时间（可早至 T0+234ms），**不是委派时刻**，不得当 T1/run 起点。
- **T0→T2 是核内 pre-stream**：R1 日志可见 snapshot/git（~1.7s）、watcher/project copy（~0.7s）、location services（~1.4s）；其余 ~3.9s 无日志，当前不可判定。不是“模型在思考”。
- **T3→T4 的 2.1–2.5s 是投影链**：T3 DB 行已存在；当前回合过滤 + BFS reload + VM 重建造成延迟，不是 child/首 token 慢。
- 推荐：**A（根“准备中”相位 + T3 真实节点以 requested 提前入树）**；B（T2 `subagent-intent` ghost）仅在人类坚持“注册前幽灵”时追加；C（改核 task 前事件）因提前量 ~1ms 否决；T0 直接画子立方体因无真实委派语义禁止。

### 2.2 同 session 跨回合（P2）

- `task_id` resume **复用同一核 child session**；cherry DB 不新增行、`created_at`/`parent_session_id` 不变；SUBAGENT block 不新建、`createdAt`/`messageId` 不变。
- 当前回合过滤只用 DB `created_at` ⇒ 旧回合 child 被归入旧回合 history，新回合 `currentChildIds=[]` ⇒ 树中不可见（与人类实测一致）。
- “同一 node id 进两个回合”会触发 `buildTurnArchive` 的跨 origin 交集 fail-loud（`TurnArchiveError`），不是纯 UI 改动。
- 推荐：**A 创建 origin 保留 + usage 投影（复用实例/边）**；B 迁到最近使用（改 H3=D origin 定义）；C 同 id 两处（破坏归档不变量）；D 仅角标/边（过渡）。
- usage 第一版可从 renderer 父会话 task tool `input.task_id` 派生（覆盖直接子）；孙辈需 U0 事件或 child user message 反推。

### 2.3 治理族终止崩溃（P3，P0）

- **已真实复现两次**（GN-004 治理子代理，UI 治理 dock 行内终止；约 1.5–2s 后整页 `role=alert`，需 reload；`timeOrigin` reload 前后变化）。
- 根因：同一次 `cancelled` 被双路径投影为 block `failed`（`subagentTerminal.ts:107`、`subagentCallbacks.ts:445-451`）与 registry/block `cancelled`（`useClusterTreeActions.ts:200/276`）；`AgentChat.tsx:634` 无保护 `ingestBlockStatus('failed')` → `SubagentStateError: cancelled → failed`（`subagentState.ts:556`）→ 全局 `ErrorBoundary` 接管主聊天。
- 修复方向（未实施）：统一取消词汇表（block/registry/terminal 三面）、`ingestBlockStatus` 防御不 throw、`AgentChat`/消息区局部错误边界；红先证已具备（`governance_crash/repro_attempt3.py`）。
- module12 shim **不是**本次直接原因（堆栈无 module12 帧），但恢复债务影响后续验证可信度。

### 2.4 module12 恢复（P4）

- 当前 `src` 47 文件；18 个 domain：**A 可直恢复 9 / B 可高置信重建 5 / C 只能反拆 4**（`clusterIsoLayout`/`time`/`turnContinuation`/`workTime`，合计约 110 行）。
- `dist` 无 sourcemap；`index.js` 与独立备份 MD5 一致（`65FDEF0E…`），字节可信；但目录 19:24:21 曾整体重写，来历不可判定。
- **构建自指成立**（outDir=dist + d.ts 默认 + 源码 import dist）⇒ 恢复前绝对禁止 `vite build`。
- 当前 `tsc --noEmit` = **RC2 / 23 errors**（domain shim 致类型退化），不能以“typecheck 绿”为基线。
- 6 个丢失测试：1 个可逐字恢复（domainParity），5 个可重写等价；“48 tests 分解”差 13，**不能承诺 117 精确等值**。
- 建议：先备份 + 冻结基线，走 A；R9-2/R9-4 纯 view 可并行；R9-1/R9-3 的 domain 部分必须等恢复。

## 三、待人类裁决（选择题）

详见本轮 `question`；对应人类反馈锚点 §七 的开放项与 P2 §6。

1. **预委派语义**：A 根准备中 + T3 真节点提前 / B + T2 birth intent ghost / C 严格 T1 改核 / D T0 装饰（禁）。
2. **跨回合显示**：A origin + usage 实例 / B 最近使用迁移 / C 同 id 两处 / D 角标过渡。
3. **usage 覆盖**：Q3=A 仅 renderer 直接子（第一版）/ Q3=B U0 事件全深度 / Q3=C child user 消息反推。
4. **module12 路线**：A 先恢复再 R9-1/3（R9-2/4 并行）/ B 仅 view-only 先行 / C 冻结 domain。
5. **R8 残余**：E2 subtree post-fix live、E4 flow live、R8 GN-004 是否并入 R9 验证。

## 四、现场与纪律

- dev 在跑：5173 / CDP 9333 / API 23333 / 共享核 4096 / 桥 8770；本轮 P3 复现后已 reload 恢复；未重启共享核/桥/dev。
- P3 使用的真实 GN-004 治理子代理为验证产物，未改代码；后续 live 建议改用独立 offset 实例，保护基线会话。
- 未改 `public/`；未宣称任何闭合。

## 五、人类裁决（2026-10-27，原文语义保真）

1. **预委派 = B**：“根准备中 + T3 真节点提前”的基础上做 T2 birth intent ghost；两种状态对应两种立方体语义，过渡要丝滑；核心是“不能让人类觉得发呆，必须时刻有明确反馈”；若 P95 永远低于 300ms，ghost 意义不大（允许按数据降级）。
2. **同 session 跨回合 = A + usage 第一版 renderer 直接子**：origin 保留 + usage 实例/边；后续补全深度。
3. **module12 = A**：先备份 + 恢复 domain，R9-2/R9-4 纯 view 并行；接受 C 类反拆与测试等价重写。
4. **R8 残余 = 直接并入 R9**：E2/E4 live、R8 GN-004 一并处理；但 R9 不代 R8 宣称闭合（R8-GN004 发起方/时点另指派）。
5. **全局**：要求给出 W1-β 串并行/拓扑策略，进度最大化；已委派策略优化 subagent 并做 GN-004 G-T1；待人类批准拓扑后执行。

## 六、GN-004 G-T1 结论（拓扑轻审查）

- **结论 = BLOCK（轻，单点）**：P0-1 `planUsageInstances` 归属与“domain 由 REC 独占”矛盾；按现文派工会双写唯一恢复基线或空转。
- **修正**：usage 纯函数改落新建 `modules/模块12.../src/view/usageInstances.ts`（renderer C1），不写 domain；P-2 保持 T1 并行；P-4 单写宿主接线。
- P1-1~P1-10 已逐条处置（intent §4.12 显式豁免、restored 发点不可知、P-1 不写 cherry、live 冻结前端写面、G-T2 前置于所有 live、spec I1/I9 调优、闭合边界、CP 口径、typecheck 临时口径、快速路径字面偏离）。
- 复呈：修正后按 GN-004 指引可复呈人类批准；G-T1b 轻确认结论见本轮对话/提案 §七。
- **本文件不宣称 R9 / W1-β 闭合。**

## 七、T0 执行台账（2026-10-27）

| 项 | 状态 | 证据 |
|---|---|---|
| B1 备份 + RECOVERY_LOCK + drill | ✅ 完成 | `test_reports/f27/r9/recovery/module12_backup_20261027_034750/`；`RECOVERY_LOCK.md`；`BACKUP_MANIFEST_20261027_034750.json`；source↔backup、backup↔drill 逐文件相等 |
| module12 冻结基线 | ✅ | 97 文件 / 1,041,110 B（不含 node_modules）；`dist/index.js` 474,121 B / SHA-256 `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` |
| spec I1/I9 调优 | ✅ | f27 spec v3：module12 归属 + AgentChat 临时交集；S5 topology v8 §6.3 |
| 资源事实 | ✅ | avail 13.5GB；baseline 5173/9333/23333 在跑；offset 14（5187/9347/23347）空闲；**T0 不启 offset 14**（双 dev 门未过） |

### 八、T0/T1 执行台账（2026-10-27）

| 工作项 | task_id | 状态 | 证据 |
|---|---|---|---|
| P0 取消词汇表 + ingest 防御 + 局部边界 | `ses_e86310b14ffeTyhBK3LiGT20jC` | 通道 A 绿；live 未跑 | `test_reports/f27/r9/p0/REPORT.md`；109/109 中相关回归 |
| P-3 intent 帧（turn+relay） | `ses_e8630e40cffe7v1DooyaHe6Cyo` | 11/11；帧真实发出 | `test_reports/f27/r9/p3/REPORT.md` |
| V-P 探针资产 | `ses_e8630c3d1ffe9DU19F1DLzP62b` | 静态自检绿；live 未跑 | `test_reports/f27/r9/probes/` |
| f36 W7 材料包 | `ses_e8630ad28ffe6ZtllaupB0G0bf` | 完成；不闭合 f36 | `test_reports/f27/r9/doc/f36_w7_closeout_package.md` |
| CP-V 设计样张 | `ses_e8630902affeUNX0pDLvwlfZIQ` | 初版 + 修订 | `test_reports/f27/r9/cp_v/` |
| CP-V 修订（P1/P2/O） | `ses_e85b5e2f4ffec87rud4hJyycGl` | 完成；0 硬分叉 | `CP_V_REVISION.md`；11 样例；json rc=0 |
| CP-V GN-004 设计审 | `ses_e85bc837cffe1aEDq2iXapNiC3` | **CAUTION-PASS，无 P0** | P1-1~P1-4 已修；待人类 [V] |
| REC R-A 9 A 文件 | `ses_e85f82075ffeDIpTstDd6ySaex` | 9/9 落盘 | `R_A_REPORT.md`；B-1 已由 lead 修 `governanceGroup` 变体 |
| REC R-B B 类 + barrel | `ses_e85f808cdffeFXFbiPIXtQhLYa` | 4 文件落盘 | `R_B_REPORT.md` |
| REC R-C 3 C 文件 | `ses_e85f7f7a5ffe1VXhc8N5dpNxIQ` | 159/159 差分等值 | `R_C_REPORT.md` |
| P-2 usage 纯函数 | `ses_e85f7dd01ffeE7iZtzWIwWZpbz` | 8/8（并入 109/109） | `P2_REPORT.md` |
| R-T domain parity / turnTimeline | `ses_e85d3db02ffeKgCRW8XrEeJUsY` | 63/63（并入 109/109） | `R_T_REPORT.md` |
| lead 复核（tsc=0 / 109/109 / dist hash） | 主线程（非 subagent） | ✅ | `test_reports/f27/r9/recovery/LEAD_VERIFY.md` |

**T1 收口事实**：module12 16/18 子集 + 窄 shim 修复后，`tsc --noEmit` **RC=0**；5 测试文件 **109/109**；`dist/index.js` 仍 474,121B / `b95bc139…e8732f`。**不宣称 R9 闭合 / P0 live 闭合 / cherry 全仓 typecheck 绿。**

## 九、T2 / V1 执行台账（2026-10-27）

| 项 | 状态 | 证据 |
|---|---|---|
| P-4 宿主接线（intent 桥 / 根相位 / chip / ghost props） | ✅ 通道 A 10/10；既有 22/22 + 6/6 | `test_reports/f27/r9/p4/REPORT.md` |
| `vitest.config.ts` 登记 P-4 测试 | ✅ | 标准命令复跑 10/10 |
| G-T2 GN-004（live 前） | **CAUTION-PASS，无 P0** | `ses_e85543031ffejdOIy5uLv0fu1o` |
| dev-14 启动 | ⚠️ 已起但全新实例无 agent/Provider；未用于 live | 5187/9347/23347；`test_reports/instances/dev-14/**` |
| V1 G1–G8 | ✅ **GREEN** | `test_reports/f27/r9/live/v1_result.json`；target `session_1793072831369_t7u6xh5pg` |
| V1 G3 口径修正 | ✅ 结构判据（textarea+send+bodyLen>800）替代 bodyLen>2000 启发式；修前 alert 红锚仍成立 | `v1_assert.py`；实测窄布局 bodyLen=1533 但聊天存活 |
| V1 运行实例 | 偏离计划：**baseline 9333/5173**（dev-14 无 agent/Provider） | 不改 baseline 进程；P0 红复现同实例；已登记为 live 口径偏差 |
| V1 残余 | V2b/V3 未跑；ghost 注入钩子/usage UI/slot 未接（GN-004 P1） | G-T2 P1 清单 |

**V1 判定**：G1–G8 全绿；**P0 进入“live 通道已证”**。仍不宣称 R9 闭合；V2/V3 未闭合。

## 十、V2a 试跑与发现（2026-10-27）

- V2a 首次在 baseline 试跑：**未观察到 preparing**，且 `generating=false` 时相位仍 working。
- 根因（真实缺陷）：`ClusterTreeEntry` 的 `hasProgress` 把**全部历史委派节点**（22 个）计入；`rootActive` 又把**全部 running 子会话**计入相位生成态 ⇒ 根一启动即 working，preparing 被吞。
- 修复：`hasProgress` 只认**本回合新建**节点（`created_at/createdAt >= rootTurn.startedAt`）+ rootActivity + toolCount；相位生成态 = `generating || 当前回合子节点 || pendingIntents`，历史 running 不再钉住 working。
- HMR 伪红：热更新新增 hook 导致 `ClusterTreeEntry` Hook 顺序变化（React 明确报错）；整页 reload 后消失。属 HMR 限制，不是生产态缺陷；V2/V3 live 必须先 reload 再采样。
- V2a 当前状态：**当前不可判定**（两次试跑 `generating` 全程 false；会话/模型未真正开跑，观测动作未发生 ⇒ 按器械自检不得判产品红/绿）。修复后的根相位逻辑仅由通道 A/tsc 背书，**未取得有效 live 绿**。**不宣称 V2a 闭合。**
- V2b/V3 仍未闭合：ghost 注入钩子已补（`__R9_GHOST_REVEAL_DELAY_MS__`），但 slot/不跳位、usage UI 未接。
- dev-14 已按精确 PID 释放（5187/9347/23347 closed；baseline 未动）；V1 实际在 baseline 9333/5173 跑。
