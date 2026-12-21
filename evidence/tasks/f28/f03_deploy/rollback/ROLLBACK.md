# F03-DEPLOY · 8770 回滚就绪（ROLLBACK）

> 归属：F03-DEPLOY（2026-11-09）。**不宣称**回滚已演练为「生产级」；本文件给出**可执行分级回滚**与**就绪核对**。
> 关键：本工程无 git commit、桥两文件/tree 未跟踪；**无 pre-W4M2 / pre-F05D10 的原始字节快照**（DF-2 残余）。

## 一、当前锚（部署后）

- 8770 = PID **7544**（python `-m 模块0_核适配层.u0_http_bridge`）；kernelBaseUrl=4096（lease）。
- 4096 = PID **21340**（opencode，guardian 13600）；**回滚全程不得触碰**。
- 23333 = 无监听。
- 部署目标 head 字节快照 = `pre_deploy/snapshot/`（含 `u0_http_bridge.py`、`u0_capability_ledger.py`、`u0_session_capability_bridge.py`、`u0_capability_semantics_consumer.py`、`u0_governance_consumer.py`、`capability_ledger.jsonl`、`kernel_instance.json`），逐文件 sha256 见 `pre_deploy/preflight.json.source_files`。

## 二、分级回滚（按代价升序）

### R0 · 原地再拉（首选，失败即重来）
适用：新桥起来但 healthz 不通 / kernelChannel 异常 / 启动异常。
动作：
1. 精确停止桥子树（仅 8770 owner PID 及其子进程；**不含** 21340/13600）。
2. 用**同一份 head 源**再次启动：`PYTHONPATH=d:\eureka_agent\modules`、`EUREKA_SPECTRUM_OFFSET=0`、`python -m 模块0_核适配层.u0_http_bridge`。
3. 复验：`/healthz` 200 + 一次路由读后 `kernelChannel=up`（注意：首访前恒 `unknown`，勿误判）。
说明：head 已静态/实时验证（W4-M2 + F05-D10 单测/回归），再拉确定性高。

### R1 · 回退到「W4-M2（不含 F05-D10）」（需改码）
适用：判定 F05-D10 生产侧同步发布引起回归，且需退回窗口前的运行行为。
动作（按变更档反向改码，非字节恢复）：
1. `u0_http_bridge.py`：移除 `configure_governance(... bus_publish_sync_fn=_sse_bus_publish_sync ...)` 接线（F05-D10）。
2. `u0_governance_consumer.py`：回退 `_publish_subagent_event_sync` / `bus_publish_sync_fn` 相关（F05-D10）。
3. （若还需退得更远）按 `20261108_模块0_f28W4M2_Q3Q5Q6Q7实现.md` 反向撤：Q3 `_capability_error_payload`、Q6 `content-v2` 键/目录锁/`migrate_legacy_compact_keys`、madoka 门控。
4. 重跑对应单测（`test_f28_w4m2_q3_q6.py` 等）须绿；再按 R0 重启。
说明：**这是代码级回退，不是字节恢复**；F05-D10 反向后与窗口前行为等价，但**不保证与历史字节逐字相同**。

### R2 · 仅停桥（最小止血）
适用：怀疑桥侧严重问题、需立即断开桥流量。
动作：精确停止 8770 owner PID 及子进程；核 4096 与 23333 不动；通知各 line。
代价：桥不可用（历史/治理经桥失效），需尽快 R0/R1 恢复。

### 不可逆点
- 账本：本窗**无**旧 compact 键被迁移（active_legacy=0，`migrate()` 两跑 `[]`），故本窗**无不可逆账本副作用**。
- 唯一不可逆风险来自「无原始字节快照」：R0 只能保证回到**当前 head**；回到「窗口前运行态（W4-M2 无 F05-D10）」只能经 R1 改码，**非字节级**。

## 三、就绪核对（本包已做）

- [x] `pre_deploy/snapshot/` 七件在场且 sha256 已记录（`pre_deploy/preflight.json.snapshot`）。
- [x] 精确停止范围 = 桥子树，明确排除 kernel/guardian（见 `restart/restart_result.json.steps`）。
- [x] 核 4096 在停止前后 owner 不变（21340）。
- [x] 新桥启动 + 复验链路已被本窗成功执行一次（证明 R0 可执行）。
- [x] F05-D10/W4-M2 反向改码配方已指向具体变更档与区段。
- [ ] 「R1 反向改码后单测绿 + 再拉」未实跑（需真实回滚时才执行；本窗无回滚触发）。
- [ ] DF-2 原始字节基线：**不可得**（残余）。

## 四、DF-2 说明（诚实登记）

coord 卷 / PRE_LIVE_DESIGN_FORKS 记录：桥文件 git 未跟踪、无历史、无 pre 快照。本包复核一致（无 `.bak/.orig/pre`、无 commit）。因此：
- **能给的**：部署目标 head 的字节快照（回滚到 head 精确）+ 反向改码配方（回滚到 W4-M2 等价）。
- **给不了的**：pre-W4M2 / pre-F05D10 的**原始字节逐字**基线。**不伪造**重建基线冒充字节基线。
