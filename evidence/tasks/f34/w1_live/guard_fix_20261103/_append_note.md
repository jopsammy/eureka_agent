
## 2026-11-03 守卫三项修复 · live 复验（append-only）

> 证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`。
> 状态：**T2 = 未闭合（5/7）**；**T3 = 未闭合（6/7）**。不宣称 f34 闭合。

### 做到哪了
- 单 dev（offset 24）+ 每案单 guard + 单目标单窗口完成 T2/T3 全链观测。
- T2 目标 `ses_e6274c919…`（depth1）、guard 前置；T3 目标 `ses_e626e7369…`（depth2，2 后代）、
  `--guard-stage after_target`（先成立形态再起 guard；同一目标/窗口，guard 驱动）。
- 修复①（父/根零 user message）**live 成立**：两案 `parent_delta=0 / root_delta=0`，
  `parent_notification_skipped=1`、`parent_notification_fallback=0`、parent prompt 调用 0。
- 修复②（守卫 terminal 投影）**live 未成立**：`arbitration.result.terminal` 与
  `terminalAttribution` 均缺失，`skipped.reason=terminal_record_absent`。
- 修复③（timeout 竞态）**未触发**：主 action 首调 ~1.8s 成功，无 timeout 样本。

### 为什么（关键判断）
- 守卫把核 `ses_*` id 作为 `sessionId` 调 Cherry 主行动；`terminateClusterNode` 的 record 生成
  需要解析 Cherry 父会话，核 id 解析不到 ⇒ 回执 `{ok,state:'cancelled',scope}` 无 `record`。
- 真实 record 仍存在（target tool part / parent task part）：T2 `trm_bf10857b-…`、
  T3 `trm_c938e4ef-…`，`human/cancelled/human_terminated`；守卫未取得 → 无投影。
- 同一 id 边界导致目标渲染层节点长期 `running`（T2-5 / T3 目标），数分钟后复核仍 running。
- 这是**产品/边界缺陷（红候选）**，不是器械假红：红先证 RED 4/4、GREEN 8/8、红环检测 5/5。

### 未闭合项
| # | 项 | 三值 |
|---|---|---|
| N18 | T2-4 record↔terminal 帧一致 | **未闭合**（不可求值） |
| N19 | T2-5 目标渲染层 terminated 桶 | **未闭合 / 产品红候选** |
| N20 | T3-4 守卫驱动归因 | **未闭合** |
| N21 | 守卫→主进程 action id 空间边界 | **产品红候选（待人类裁是否授权修）** |
| N22 | 修复③ timeout live 样本 | **当前不可判定（未触发）**；离线 60 passed |
| N23 | T2-5 DOM 不收敛（与 N21 同域） | 已观测不收敛，不作窗口后收敛判绿 |

### 接续入口
- 绕开 id 边界的修复需改 `modules/模块0_核适配层/f34_eureka_guard.py`（把 Cherry id 传给 action）
  或改 `EurekaAgentService.ts` 的 terminate 入参解析（cherry 定向写面未授权）→ 先呈人类裁决。
- 修复后复验顺序：复用 `guard_fix_20261103/guard_case.py --case t2|t3`，判据不变。
- 共享面：4096=36228 / 8770=39560 前后不变；核异常未触发。
