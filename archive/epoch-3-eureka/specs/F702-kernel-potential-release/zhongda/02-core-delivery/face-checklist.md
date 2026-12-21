# 面-B · 核心执行与事件链面 · face-checklist（证据面，派生）

> **派生**：派生自 F702 v2.2 checklist §一（FC→证据）/§二（三值）/§六（双通道）/§12.2（迭代检查点）。

## 一、判据 → 独立证据（双落点）

| 判据 | 独立证据（可复算） | 主落点 | 第二落点 |
|---|---|---|---|
| FC1（A1–A6/D5） | 端口速率/投递对账/契约测试/S2 H1/H2 | `test_reports/f702/a/**`、`d/d5/**` | tasks 台账 |
| FC3（C1–C3/C4b/C5） | N=103 读写对比/catch_up 计时/饱和/桥 trace | `test_reports/f702/c/**` | tasks 台账 |
| FC4 主线（D1–D5） | 静态解析/canonical 注入/live | `test_reports/f702/d/d1..d5/**` | tasks 台账 |
| FC5（E1–E2） | 契约测试/probe4 首可见/回归 | `test_reports/f702/e/**` | tasks 台账 |
| FC2(B1/B3/B8/B9) | 5 步账本/lease 对账/策略测试/长跑曲线 | `test_reports/f702/b/b1,b3,b8,b9/**` | tasks 台账 |

## 二、检查点（三值）

| 检查点 | 判据 | 三值 |
|---|---|---|
| CP-B-CP1 | E1/C4b/A1/A2/A3/D5/B1 达判据；F1 可采 | **`已闭合`（人类签收 2026-11-26）**；F1 可采（D5 live PASS），F1 实测归面-E |
| CP-B-core | FC1+FC3+FC4(D1–D5)+FC5+FC2(B1/B3/B8/B9) 全满足 | **`已闭合`（人类签收 2026-11-26）** |
| CP-B-B9（per-shard bound） | **B9 上限为 per-shard bound**（`EUREKA_MAX_SESSIONS` = 单分片 `_sessions` 上限；全局总量 = 分片数×上限；不改淘汰实现、不引入跨分片全局锁）。单分片连续建 >上限会话后 `resident ≤ 上限` 且确有淘汰；两独立分片合计可 > 单分片上限、≤ 分片数×上限 | **`已闭合`（人类签收 2026-11-26）**；证据 = `session/test_b9_per_shard_bound.py` 3 passed |

## 三、微断面检查点（迭代点 A1/A2/A5/B1/C1/C2/E2）

| 检查点 | 判据（可机判） | 失败 |
|---|---|---|
| CP-iter-G1 | `prereg.mtime < P1 采样 start` | 违反 = invalid → `BLOCKED(prereg_invalid)` |
| CP-iter-thr | 仅当 thresholds=UNMEASURED：`P1.end<threshold_manifest.mtime<P3.start` | 违反 = invalid |
| CP-iter-P2 | P2 只改实现不改阈值/判据；fail 走新 round | 改判据凑绿 = invalid |
| CP-iter-red | 每 metric 有 RED+GREEN 两跑落盘 | 缺 = UNDECIDABLE |
| CP-iter-P4 | 四值之一；证据齐；判定 owner≠实现者 | 缺证 = UNDECIDABLE；不得 PASS |

## 四、重开条件

- 门未过/写面冻结变化 → 重评令牌与波次。
- G01 根因确定 → 重评 A1 修形、A2 证据门。
- V1=A 受阻（TX4 不可用）→ 回退方案②须人类重裁。
- V2 s0601 被拒/改形 → 重评 E1/E2/A4/D5。
- 29 口径变化 → 更新 FOLLOWUP+矩阵。

## 五、GN-004 提醒（7 列点）

> 本面锚点包产出后提交 GN-004 独立观察记录（无硬阻断）+ 人类裁决。GN-004 审查本语境应额外注意：
> 1. 本面是否**真独立闭合**、是否**假面**；〔本面含 execution.py 全段（A2/B1/B3/B9/E2/B8），T-exec 面内串行，非假面〕
> 2. 面间**接口是否缺消费者/缺提供者**（event_envelope/canonical terminal/readmodel/安全阀基线）；
> 3. 闭合证据是否**独立**（非自证）；
> 4. 路由是否**漏掉该由人裁的裁决点**（s0601 / C4a 墙 / A2 触 public）；
> 5. 人类 md 与篮子是否**同源**；
> 6. **P13 收敛式成立**或「约束性局部最优」`[V]` 已裁；〔**已回填**：全局 P13 = 收敛 PASS（见 process/P13）〕
> 7. **P14 无伪并行/无运行期产物依赖未串行/无过远**；〔**已回填**：execution 全段面内 T-exec 串行；与本面外无写面共享；[P] 组写面互斥〕**+ 文件级写面与面-C/面-D/面-E 两两不相交（V2 口径）**

**落地校验**：☑ 5 件齐；☑ 每件 ≥1 可判定项；☑ 命名连续；☑ 状态词与 md 一致（**✅ 已闭合（人类签收 2026-11-26）**）；☑ 三值一致；☑ 7 列点齐（⑥⑦ 已回填）。

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 checklist §一/二/六/12.2。
- **(2) 交接状态**：**`已闭合`（人类签收 2026-11-26）**；CP-B-CP1 / CP-B-core / CP-B-B9 均 `已闭合`；三轮 GN-004 CAUTION（HARD 0 / SOFT_BLOCK 0）。
- **(3) 最终结果**：判据→证据+检查点+微断面检查点+重开+7 列点在案；随签残差见 `face-tasks.md §八 v24`。

## 七、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——FC2(B1/B3/B8/B9) 并入；移出 D6/D7/D8 证据至面-D。
> v3（2026-11-26）：**面-B 已闭合（人类签收）**——CP-B-CP1 / CP-B-core / CP-B-B9 转 `已闭合`；落地校验状态词同步；三段交接更新。
> v2（2026-11-26）：残差收尾（laneB）——§二 新增 `CP-B-B9（per-shard bound）`（B9 上限 = 每分片，全局 = 分片数×上限；不改淘汰实现、不引入跨分片全局锁）。
> v4（2026-11-27）：**收口后补丁 B5/G20（面-D 越面修，人类授权）**——`EurekaAgentService.ts isTurnComplete` 认 durable terminal（排除 native-pump 合成投影）+ `u0_http_bridge.py _resolve_run_start_seq` monotonic max；红先证 + 回归 30 tests 全绿；**F1（S2 H1/H2）21/21 PASS**（`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`）。面-B 闭合结论不变（人类签收 2026-11-26）；`CP-B-CP1` 的「F1 可采」由补丁后 21/21 坐实。
