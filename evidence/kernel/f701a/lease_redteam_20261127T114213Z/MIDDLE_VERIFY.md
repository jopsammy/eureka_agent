# 中层独立核验（红队 lead，非叶自证）

> 本文件由中层对各叶产物做**独立复核**（不同主体重算），不是叶报告的复述。复核时间 UTC 2026-11-27T03:58Z 前后。

## 1. 独立重算（本人直接只读打开两个 truth DB，未采信叶的 jsonl 汇总）

| 项 | RED（ablation 无心跳） | GREEN（control 有心跳） |
|---|---|---|
| seq3 | `session.status{fence=3, status=idle, reason=lease_expired}` @ prompt+36,052ms | `message.assistant{fence=3, text=A1-OK, ttft_ms=42025}` @ prompt+42,032ms |
| seq4 | `session.terminal{fence=3, reason=interrupted, cause=interrupt}` @ +42,033ms | `part.text{text=A1-OK}` @ +42,034ms |
| seq5 | — | `session.terminal{reason=completed, cause=run_completed}` @ +42,036ms |
| assistant/part.text | **0** | 有（A1-OK） |
| aep_lease | span = 30,000ms（takeover acquire@+36.05s） | span = 55,128ms（心跳续租） |

结论与叶一致：**RED_PASS ∧ GREEN_PASS，台架有区分力**。RED 的丢写由「事件账本无 assistant/part.text」证明（非 UI 观测）。

## 2. 消融等价性复核

- 冻结在 T0 读取 `execution.py` = `8ced60bb…c25e`；control 副本 = 同值（`control_matches_production=true`）。
- ablation = `433e3736…`；unified diff 仅在 `_start_lease_heartbeat` 定义行后新增 1 行 `return None  # REDTEAM_ABLATION`；本人复核 ablation 含该标记、control 不含（0 命中）。
- 冻结副本 `_freeze/E2B_20261111/src` 无 `reclaim`/`_start_lease_heartbeat`（也无 lease_expired 路径），**不能**复现本缺陷；故「当前树 − 心跳」是精确 pre-fix，等价性论证成立。

## 3. 边界 / 清理复核（本人实测）

- 23554 / 23555：无 LISTEN；PIDs 30928 / 35332 / 24708 均已不存在。
- 共享面 owner **未变**：23336→18600、8770→28544、8779→27472、23333→32644（与启动前基线一致）。
- avail 复核当前 ≈12871MB（≥6144）。
- 生产 `execution.py` 现为 `647384fa…`（mtime 03:42:27Z），与 T0 快照 `8ced…` 不同 → **另一条线并发改动**；本支线零写生产。Phase B 必须对**冻结后的最终代码**重新快照，不得沿用本轮的 8ced 快照下结论。

## 4. 局限（如实）

1. 计时为墙钟 + DB `appended_at_ms`，非受控时钟；reclaim 由**读路径按需触发**（+36s 的 GET 才发生），不是定时器扫描——这本身是台架能力限制，也正好暴露「无读请求则过期不回收」的另一面。
2. `GET /session/{id}/messages` 在红/绿两跑均 404（消息投影读路未打通），故「消息面读」未取证；RED 判据不依赖它。
3. 单机单次，未做重复稳定性统计；未做并发两会话 / renew 失败注入 / 停网关 / 墙钟跳变。

## 5. 四值（中层整合，供主线程 + GN-004 复核）

- **Phase A（台架 + 器械自检）：PASS**（RED 能红、GREEN 能绿、可区分、已清理）。
- 未对当前生产源码下任何结论（并发漂移中）；Phase B 待冻结后触发。
