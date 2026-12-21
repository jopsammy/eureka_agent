
---

## 第五章：live 验证结果（2026-11-03，append-only）

> 执行：GL-S5-W1-INFRA / f34 叶；证据全文：`test_reports/f34/w1_live/guard_fix_20261103/SUMMARY.md`。
> 环境：offset 24（5197/9357/23357）；共享核 4096 owner **36228** / 桥 8770 owner **39560** 只 attach。
> 结果：**T2 = 未闭合（5/7 环绿）**；**T3 = 未闭合（6/7 环绿）**。不宣称 f34 闭合。

### 5.1 三项修复的 live 判定

| 修复 | live 结果 | 依据 |
|---|---|---|
| ① 禁止父/根裸 user message | **成立** | T2/T3 `parent_delta=0 / root_delta=0`；`parent_notification_skipped=1`；`parent_notification_fallback=0`；parent prompt 调用 0 |
| ② 守卫 terminal 投影 `guard/failed/arbitrated` | **未成立** | `arbitration.result.terminal` / `terminalAttribution` 均缺失；`skipped.reason=terminal_record_absent` |
| ③ timeout 竞态（同 key 重取、不回落、不补发） | **未触发** | 两案 main action 首调 ~1.8s 成功，无 timeout 样本；仅有离线 60 passed 证据 |

### 5.2 产品边界缺口（本轮只验证，未改码）

- 守卫把**核 `ses_*` id** 作为 `sessionId` 调用 Cherry 主进程 action；
  `terminateClusterNode` 生成 `record` 的分支需要解析 Cherry 父会话（`sessionRelay.parentOf`），
  核 id 解析不到 ⇒ 返回 `{ok:true,state:'cancelled',scope}`（**无 record**）。
- 真实 record 并非不存在：T2 `trm_bf10857b-276a-40a9-8d55-fbd30dc3da2c`、
  T3 `trm_c938e4ef-4c1d-4cce-a982-cc1b6cdbe7ba`，均在 target tool part / parent task part，
  归因 `human/cancelled/human_terminated`（即待授权契约例外的真实 record）。
- 因守卫拿不到 record，`_guard_terminal_projection` 无 frameId 锚点 → 不生成 terminal（符合"不伪造"），
  但直接后果是 **T2-4 不可求值、T3-4 归因不可核**，`mismatch` 无法表达。
- 同一 id 空间边界导致目标渲染层节点长期 `running`（T2-5 / T3 目标），数分钟后复核仍 running。

### 5.3 器械与资源

- 器械：`v4_probe --selftest-judge` = ok / 28 proofs；live RED 4/4 + GREEN 8/8 + 红环检测 5/5；
  T2/T3 自检 8/8 True；注入 nonce 核侧可检索。
- 资源：spawn 前 13544MB；全轮最低 **7796MB**（未触发 <6144）；单案 64.5s / 85.8s。
- 清理：自有 guard/dev 精确 PID 停止；三口 FREE；4096/8770 owner 前后不变；核异常未触发。

### 5.4 结论与接续

- 本变更档覆盖的**代码修复与离线单测仍成立**；live 证明 ② 在真实主行动边界上不可达。
- 待人类裁决：是否授权修改 `f34_eureka_guard.py`（把 Cherry id 传给 action）或
  `EurekaAgentService.ts` 的 terminate 入参解析（cherry 定向写面未授权）。
- 未闭合项：T2-4 / T2-5 / T3-4 / id 空间边界（N18–N23，详见 f34 note 与 SUMMARY）。
