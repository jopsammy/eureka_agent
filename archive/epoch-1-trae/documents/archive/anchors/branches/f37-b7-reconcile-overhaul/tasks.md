# f37 · B7 对账重构 · 执行面（tasks.md）

> **2026-10-30 升级**：本目录已冻结为 predecessor；活跃计划 = [f37-homura-s-gun](../f37-homura-s-gun/tasks.md)。本文件仅作历史基线，不再新增 W1–W7 工作。

> **状态：已批准基线 v1.2 + 实施进行中（2026-10-29 现状对齐）。** **四锚 v1.2 基线有效；W1–W7 主体已实施；W7 共享真实回合未跑、B7 未闭合。** 本文件是任务级清单与委派台账；**当前实际三值/证据/task_id = §十三**；上方 W1–W7 表格保留 v1.2 基线，不得再据其「待启动」判现状。
>
> **写前闸门（s0401，历史 v1.2 记录）**：目标 = `.trae/specs/f37-b7-reconcile-overhaul/tasks.md`（工程交接锚点）；动作 = 状态对齐编辑；场景 = 工程交接锚点；判定 = **ALLOWED**；历史三值 = 未闭合（v1.2 基线）；**当前三值见 §十三**。本次不新建/不删除文件、不动 `public`。
>
> **依据**：`.trae/documents/20261028_模块0_B7裁决与f37基线.md`（Lead 收口档；Lead 同步产出）+ `.trae/documents/20261028_模块0_B7对账重构设计与裁决.md` + `spec.md` / `topology.md` / `checklist.md`。
>
> **锚位**：f37 四锚之「执行面」。定形 = `spec.md`；结构 = `topology.md`；证据 = `checklist.md`。
> **维护口径**：滚动；新工作走追加批（append-only），不覆盖已执行记录。

---

## 〇、三段交接

### (1) 工程过程

1. 按 `topology.md` 的 W1–W7 工作流拆任务；每任务有单一写面、单一 owner、可独立闭合判据。
2. 把 `[P]` 标在**跨工作流**无写面冲突、无组级依赖的任务上；`[S]` 标在必须等组级契约/语义门/live 窗口的任务上。**`[P]` 不代表同一 owner 可并行写同一文件**——同一工作流内写同一文件的任务必须由 lead 串行落盘（可并行准备/测试，写盘排队）；若需真正并行，必须拆文件。
3. 为每任务登记 subagent 台账字段（`subagent_type` / `actual agent id` / 状态 / 失败回退），`actual agent id` 未启动一律「待回填」。
4. 识别 W4 的语义门依赖（后经人类 2026-10-28 裁决闭合）、W7 的单 live 窗口、CH-1/CH-2 契约门；不把它们藏进任务细节。

### (2) 交接状态

- **实施进行中 / B7 未闭合**（2026-10-29）：W1–W6 代码/测试已落地；W7-02 SI 私面绿；W7-03 共享 8770 手动 tick 绿，**共享真实回合未执行**；W7-01/04/05（共享回滚）/06 未闭合。
- **当前阻塞/挂起**：CH-1 `f37-ch1-u1-pyi-1.1.0-20261029` 仍 `awaiting_human`（public 未改）；最终真实回合探针判据尚未改成 B7 trip/watermark；**主线程已收到「不要继续」指令，未跑最终真实回合**。
- 下一接续点：**等待人类指令** → 先改最终探针判据 → 仅跑一次 120s 硬墙真实回合 → 失败即 `interrupt` 并登记不可判定，不自动重试。
- G-SEM 已闭合（G1-C + G2-A）；CH-2 暂缓。若语义门/资源/契约变化：先改本文件与 topology，再派活。

### (3) 最终结果

- 任务清单 + 并行波次 + 委派台账 + 失败回退。
- 无代码、无测试、无 live、无闭合。

---

## 一、委派台账（组级，rules-0 §四-11 / rules-7）

> 字段不可删减。`actual agent id` 必须填 `task` 工具返回的 `task_id`；未启动保持「待回填（启动后填入真实拉起ID）」。禁止用「已完成/成功/第 N 次重拉」替代 ID。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 组级包 / owner | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| **本规划批** | — | 主线程（非 subagent） | 读设计/审计/接缝，产出四锚 | 只读 | 四锚 + B7_TOPO | `.trae/specs/f37.../**` + `test_reports/f27/r9/audit/B7_TOPO.md` | — | — | —（主线程） | 已完成（已升 v1.2 基线） |
| W1 lead | P0 | `general` | 完整性/manifest/历史/审计 | 只传 spec §三/§六 + W1 任务 | manifest v1 + 审计报告 | `test_reports/f37/w1/**` | manifest format/1 | 回退 W1-01 格式冻结 | 待回填 | 待启动 |
| W2 lead | P0 | `general` | 读模型/索引/基准/契约草案 | 只传 spec §三/§六 + W2 任务 | readmodel v1 + 基准 | `test_reports/f37/w2/**` | readmodel schema/watermark | 删 DB 重建 / F9-b | 待回填 | 待启动 |
| W3 lead | P0 | `general` | worker/桥宿主/协议 | 只传 topology §三/§六 + W3 任务 | protocol v1 + worker + 桥宿主 | `test_reports/f37/w3/**` | tick/outbox/status 协议 | `EUREKA_B7_ENGINE=legacy` | 待回填 | 待启动 |
| W4 lead | P0（W4A）/P1（W4-CUT） | `general` | 语义/发射/span/12 条 | 只传 spec §七（G-SEM 已闭合：G1-C + G2-A） | basis/span/reason_code | `test_reports/f37/w4/**` | emission contract | `EUREKA_B7_EMIT=per_trip` | 待回填 | 待启动 |
| W5 lead | P0 | `general` | healthz/guard/日志/telemetry | 只传 spec §六 + W5 任务 | b7 块 + guard + 轮转 | `test_reports/f37/w5/**` | status/healthz 字段语义 | 回单文件 append | 待回填 | 待启动 |
| W6 lead | P0（harness）/P1–P2（全量） | `general` | 合成/差分/崩溃/故障/性能/回归 | 只传 spec §二/§五 + W6 任务 | 语料 + oracle + 红先证 | `test_reports/f37/w6/**` | 合成语料 + 差分 oracle | 回上一绿检查点 | 待回填 | 待启动 |
| W7 lead | P3 | `general` | 集成/live/交接/回滚 | 只传门证据 + W7 任务 | live 证据 + R9 交接 | `test_reports/f37/w7/**` | live 窗口 + 证据包 | 单 PID 停本栈 / 回 legacy | 待回填 | 待启动 |
| G-F37-0 | — | `GN-004` | 设计审查 r1/r2（拓扑/写面/语义门/边界） | 四锚 + B7_TOPO + 设计/根因 | r1 BLOCK → r2 CAUTION-PASS（无 P0） | 本目录 | — | P0/P1 已修；P2 登记 | `ses_e7cf5a35fffeQPfev30XN6lzuX` | 已完成（CAUTION-PASS） |
| G-F37-1 | — | `GN-004` | 设计审查（四锚/写面/契约/回退） | 四锚全文 + 相关文档 | 审查结论：批准门通过 | 本目录 | — | 修正后复审 | —（未单拉；批准门 + G-F37-0 r2） | 已闭合（人类批准 2026-10-28 + G-F37-0 r2 CAUTION-PASS） |
| G-F37-2 | — | `GN-004` + 人类 | 语义门（G1/G2） | spec §七 + W4 单变体 | 裁决：G1-C + G2-A | 本目录 | — | 回 W4A | 待回填 | 未执行（未闭合；语义门已由人类裁决 2/3 闭合，不构成 W4-CUT 前置） |
| G-F37-3 | — | `GN-004` | live 前审查（通道 A/红先证/自检/回滚） | checklist + 证据 | 审查结论 | 本目录 | — | 修复后复审 | 待回填 | 未执行（未闭合） |
| G-F37-4 | — | `GN-004` + 人类 | 收口审查（T3） | 全证据 + 交接 | 接受/警示放行 | 本目录 | — | 未闭合项登记 | 待回填 | 未执行（未闭合） |

> **本轮只派了 G-F37-0 设计审查（GN-004）**；其余均为计划行。实现类 subagent 未派；`task_id` 捕获规则见 §六。

---

## 二、W1 完整性 / manifest

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W1-01 | `[P]` | — | `test_reports/f37/w1/manifest_format.md` | `format/1` 字段、段阈值（4 MiB/20k 行/段龄 7 日/干净关机）、5 代、tmp+replace、quarantine、schema_sha | 格式文档 + fixture 双通过/双拒绝 | `general` | 待回填 | 待启动 | 回 spec §六 |
| W1-02 | `[P]` | W1-01 | `u1_ledger_manifest.py`（新） | 段表/段 SHA-256/`sealed_head_hash`/`committed_bytes`/quarantine/5 代 | 守恒断言：`Σ段长+尾长==file_size`、`Σ行数==行数` | `general` | 待回填 | 待启动 | 关 manifest |
| W1-03 | `[P]` | W1-02 | `u1_governance_ledger.py` | append 后 best-effort 喂哈希；侧车失败只记日志 + `manifest_stale` | append 永不因侧车失败阻断；故障注入 | `general` | 待回填 | 待启动 | 回单文件 append |
| W1-04 | `[P]` | W1-02 | `tools/ledger_audit.py`（新）+ `test_reports/f37/w1/audit/**` | 历史 10,107 行一次性校验；12 区间/6,486 行/同一 rationale 报告 | 报告可复算；不改账本 | `general` | 待回填 | 待启动 | 只读回退 |
| W1-05 | `[S]` | W1-02/W1-03/W1-04 | `u1_governance_ledger.py` | 读侧 schema 降级：写侧校验 + 历史一次 + 段哈希 + schema_drift；`EUREKA_LEDGER_STRICT=1` 回退 | 检测力等价测试；坏行登记；strict 抛错；与 W1-03 同文件串行 | `general` | 待回填 | 待启动 | 回逐行 schema |
| W1-06 | `[P]` | W1-02..05 | `test_reports/f37/w1/**` + 单测 | 守恒/篡改/撕裂尾/5 代/append 不阻断/schema 漂移 | 全绿 + 红先证 + 自检 | `general` | 待回填 | 待启动 | 回 W1-01 |

---

## 三、W2 读模型 / 索引

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W2-01 | `[P]` | spec §六 | `b7_readmodel.py`（新）+ `test_reports/f37/w2/schema.md` | SQLite WAL：`meta/ref_fold/anchor/reconcile/annotation_span/integrity/telemetry`；`schema_version` | schema 文档 + 迁移/重建测试 | `general` | 待回填 | 待启动 | 删 DB |
| W2-02 | `[P]` | W2-01 | `b7_readmodel.py` | 冷建单遍二进制解析（offset/seq；CRLF/尾半行；时间戳不作水位） | 10k/100k/1M 冷建达标 ±50% | `general` | 待回填 | 待启动 | 回全量 replay |
| W2-03 | `[P]` | W2-02 | `b7_readmodel.py` | `O(Δ)` 增量 + 9bit support_mask + gn004 argmax（**可空数据列，取值/语义归 W4；未接线时恒空；W2 不定义**）+ 水位事务 | 差分 fold == 全量 replay（≥50 组）；G1-C 下只换列来源不改 W2 结构 | `general` | 待回填 | 待启动 | 回冷建 |
| W2-04 | `[P]` | W2-01 | `b7_readmodel.py` | 锚点 stat/hash 缓存 + 全扫 + 半写不稳定 | 锚点半写不发射新结论；重试 | `general` | 待回填 | 待启动 | 回全量读 |
| W2-05 | `[P]` | W2-03 | `b7_readmodel.py` | 记忆化 `(ref,last_seq,anchor_hash,policy_version)`；`reason_code` 只作**不透明透传**（不定义 `R-*` 取值/分类） | 同输入同结论；policy 变重建；W4 语义冻结后不改 W2 | `general` | 待回填 | 待启动 | 回全量求值 |
| W2-06 | `[P]` | W2-01 | `b7_readmodel.py` | 重建/删索引/文件 identity（dev/ino/size）/分片键 | 删 DB 重建同结论；双账本隔离 | `general` | 待回填 | 待启动 | 归档旧 DB |
| W2-07 | `[P]` | W2-02..06 | `test_reports/f37/w2/bench/**` | 10k/100k/1M 冷建/增量/内存 | 目标值 + 负载敏感标注 | `general` | 待回填 | 待启动 | 标边界 |
| W2-08 | `[P]` | spec §六 | `public/interface_stub/U1_governance_ledger.pyi`（草案）+ s0601 记录 | CH-1（已裁）：`replay_fold(ref)` / `watermark()`（MINOR 1.1.0）；`manifest_status()` 为可选附加、非必需 | **P0 冻结草案**；Geass 写入 + 契约测试双通过/双拒绝（s0601 未提交；人类已裁 CH-1） | `general`（草案）+ Geass | 待回填 | 待启动 | F9-b 内部导入并登记 |
| W2-09 | `[P]` | spec §六 | `public/interface_stub/U2_state_projection.pyi`（草案）+ s0601 记录 | CH-2（**暂缓/非本期**）：`reconcile_from_fold(folds, anchors, policy_version)` | 暂缓；不阻塞 W3A；若未来重启再出草案 + 双通过/双拒绝 | `general`（草案）+ Geass | 待回填 | 暂缓（非本期）/ 未启动 | 内部导入并登记 |

> W2C（W2-08/W2-09）只产出草案与测试，**不直接编辑 public**；实际写入由 Geass 经 s0601。W2-03 可先按 CH-1 草案实现，**合入前**须 s0601 落地（CH-1 已裁，s0601 未提交）或回退 F9-b。**CH-2 暂缓/非本期**，不阻塞 W3A（走内部导入并登记偏差）。
>
> **同文件串行**：W2-01..06 均写 `b7_readmodel.py`，由 W2 lead 串行落盘；`[P]` 只表示可与其他工作流并行，不表示同一文件可并行写。W1/W3A/W3B/W4/W5 同理。

---

## 四、W3 worker / 解耦

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W3-00 | `[P]` | — | `b7_protocol.py`（新）+ `test_reports/f37/w3/protocol.md` | tick/outbox/status/trips/shard.lock 协议 v1；版本号 | 协议文档 + 双端 fixture + 不匹配拒绝 | `general` | 待回填 | 待启动 | 回 legacy |
| W3A-01 | `[P]` | W3-00 | `b7_worker.py`（新） | 独立进程、低优先级、无窗、CPU 预算、单趟 deadline 5 s、可强杀 | 启动/停止/崩溃测试；PID 证据 | `general` | 待回填 | 待启动 | 停 worker |
| W3A-02 | `[P]` | W3A-01 | `b7_worker.py` | tick 容量 1 latest-wins；200 ms 节流；`SAFETY_TICK=300 s` | 100 submit → ≤2 趟；队列 ≤1 | `general` | 待回填 | 待启动 | 回桥内合并器 |
| W3A-03 | `[P]` | W3A-01 | `b7_worker.py` | outbox 写（≤12 行/趟）+ 幂等键 + 解除事件 | 重复不放大；溢出 degraded | `general` | 待回填 | 待启动 | 停发射 |
| W3A-04 | `[P]` | W3A-01 | `b7_worker.py` | status.json 心跳 + 单实例分片锁 + stale 检测 | 双 worker 单活；status 可读 | `general` | 待回填 | 待启动 | 单 PID 重启 |
| W3A-05 | `[P]` | W3A-01..04 | `test_reports/f37/w3/worker/**` | 崩溃恢复/租约/锁/无窗 | 6 点恢复 + 无重复注记 | `general` | 待回填 | 待启动 | 回 W3-00 |
| W3B-01 | `[P]` | W3-00 | `u0_governance_consumer.py` | `b7_kick(reason)`：内存 gen++，200 ms 节流写 tick；退役线程池（legacy 开关） | step.ended 路径 O(1)；legacy 可回 | `general` | 待回填 | 待启动 | 回旧 submit |
| W3B-02 | `[P]` | W3-00/W3A-01 | `u0_http_bridge.py` | 桥宿主：spawn/watchdog worker（无窗，仅自有 PID）；出站 attach | 桥 200；worker 挂可重启；不杀桥 | `general` | 待回填 | 待启动 | 停 worker |
| W3B-03 | `[P]` | W3A-03/W3B-02 | `u0_http_bridge.py` | outbox → `u1.append()` 轻提交器（单写者） | 账本单写；键幂等；桥不阻塞 | `general` | 待回填 | 待启动 | 停提交器 |
| W3B-04 | `[P]` | W3B-02 | `u0_http_bridge.py` | `/api/governance/reconcile` 返回 result.json 快照 + `X-B7-Lag` | 形状不变；无生产消费者回归 | `general` | 待回填 | 待启动 | 回同步 |
| W3B-05 | `[S]` | W3B-02 + W5-01 | `u0_http_bridge.py` | healthz `b7` 块 add-only 接线（消费 W5 契约） | JSON 双通过/双拒绝；字段齐全 | `general` | 待回填 | 待启动 | 去块 |
| W3B-06 | `[S]` | W3B-02 + W5-03 | `u0_http_bridge.py` | 日志轮转接线（消费 W5 helper） | 归档不删；无可见窗 | `general` | 待回填 | 待启动 | 回单文件 |
| W3B-07 | `[P]` | W3B-01..06 | `test_reports/f37/w3/bridge/**` | 热路径无对账/队列/单写/legacy | 通道 A 绿 + 自检 | `general` | 待回填 | 待启动 | 回 legacy |

> W3B 是 `u0_http_bridge.py` 与 `u0_governance_consumer.py` 的唯一 owner；W5 只提交需求单，不并改。

---

## 五、W4 语义 / 发射

> **W4 单变体 = W4-CUT（G1-C + G2-A）**；**G-SEM 已闭合**（人类 2026-10-28 裁决 2/3），可直接按 W4-CUT 实施。W4A 可先行；W4B 依赖 W4A/W2 + 已闭合语义门（不再「等门」）。

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W4-00 | `[P]` | — | `u2_annotation_span.py`（新，若拆）+ `test_reports/f37/w4/basis.md` | `basis_key` 规范化；`anchor_basis_hash`（`content_fingerprint` 优先，缺失规范 JSON SHA-256；不用 mtime） | 同状态重写不产生新 key；fixture | `general` | 待回填 | 待启动 | 回旧注记 |
| W4-01 | `[S]` | W4-00 | `test_reports/f37/w4/history_span/**`（只读）；**不写** `u2_annotation_span.py`（该文件 owner = W4-00） | 历史 6,486 行 → 12 个 open span（只读）；审计报告 | 12 区间/6,486 行可复算；账本不变 | `general` | 待回填 | 待启动 | 只读回退 |
| W4-02 | `[S]` | W2-03/W2-05 + G-SEM | `u2_upgrade_reconcile.py` | `reconcile_from_fold(folds, anchors, policy_version)`；五字段逐字一致 | 差分 50 组全等 | `general` | 待回填 | 待启动 | 回全量 replay |
| W4-02b | `[S]` | G-SEM=G1-C（已闭合） | `u2_upgrade_reconcile.py` | 从 B7 求值路径移除 GN-004；`consistent` 改 evidence-based 四值（SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM） | 无 GN-004 调用断言 / 四值逐条对照 | `general` | 待回填 | 待启动 | 回 W4-02 |
| W4-03 | `[S]` | W4-00/W4-02 + G-SEM（已闭合） | `u2_upgrade_reconcile.py` | basis 发射：依据变 1 条开放证据；不变 append=0；解除 1 条；`[b7:<key>]` | 第二趟 append=0；span 计数 | `general` | 待回填 | 待启动 | `EUREKA_B7_EMIT=per_trip` |
| W4-04 | `[S]` | W4-02/W4-03 + G-SEM（已闭合） | `u2_upgrade_reconcile.py` | `reason_code` 四值（R-SUPPORTED / R-CONTRADICTED / R-UNVERIFIED / R-NO-CLAIM）+ gauge；`persistentInconsistencies=12`、`supportedCount=0` 显式 | 四值覆盖；12 条不静默 | `general` | 待回填 | 待启动 | 回 gauge 只读 |
| W4-04b | `—` | G2-B/C/D（已否决） | — | **不执行**（G2-B 逐条裁决 / G2-C scope / G2-D suppress 均已被人类否决） | — | — | — | 不执行 | — |
| W4-05 | `[S]` | W4-03 | `u2_upgrade_reconcile.py` | `EUREKA_B7_EMIT=per_basis|per_trip`；per_trip W≥300 s 登记 | 开关测试；per_trip 显式告警 | `general` | 待回填 | 待启动 | 回 per_basis |
| W4-06 | `[S]` | W4-02..05 | `test_reports/f37/w4/**` | 差分/幂等/解除/span/12 条/红先证 | 全绿 + 红先证 + 自检 | `general` | 待回填 | 待启动 | 回 W4-01 |

> **W4 单变体（W4-CUT）**：G-SEM 已闭合 = **G1-C + G2-A**，可直接按 W4-CUT 实施；执行 W4-00/01/02/02b/03/04/05/06。**W4-04b（G2-B/C/D）已否决、不执行**；不存在 α/β 两变体。见 spec §七。

---

## 六、W5 可观测 / guard / 日志

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W5-01 | `[P]` | spec §六 | `test_reports/f37/w5/healthz.md` | `b7` 块**传输/单位/缺省/stale** 语义；`persistentInconsistencies` 只定义为「W4 给出的计数的透传」，**不解释取值来源、不定义计数规则/分类** | 契约 fixture 双通过/双拒绝；不含 `R-*` 语义 | `general` | 待回填 | 待启动 | 去块 |
| W5-02 | `[P]` | W5-01 | `u0_bridge_standalone.py` | guard 读 status/CPU/队列；只重启 worker；退避；阈值 | worker 挂→重启；桥不杀；无可见窗 | `general` | 待回填 | 待启动 | 只告警 |
| W5-03 | `[P]` | — | `u0_log_rotation.py`（新） | maxBytes/backupCount、归档不删、B7 独立日志 | 归档清单；无删除；无可见窗 | `general` | 待回填 | 待启动 | 回单文件 |
| W5-04 | `[P]` | W5-01 | `test_reports/f37/w5/trips.md` + 需求单（**不写** `b7_worker.py`；该文件 owner = W3A） | trips/telemetry 有界轮转与保留**契约**；由 W3A-04 实现 | 契约可机判；W3A 实现后投影测试通过 | `general` | 待回填 | 待启动 | 关闭 telemetry |
| W5-05 | `[P]` | W5-01..04 | `test_reports/f37/w5/**` | healthz/guard/日志/telemetry 测试 | 全绿 + 红先证 | `general` | 待回填 | 待启动 | 回 W5-01 |

---

## 七、W6 验证 / 1M / 混沌

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W6-01 | `[P]` | — | `test_reports/f37/w6/corpus/**` | 合成 10k/100k/1M（确定性、无平台产物） | 生成器可复算；行数/大小校验 | `general` | 待回填 | 待启动 | 回 10k |
| W6-02 | `[P]` | W6-01 | `test_reports/f37/w6/diff/**` | 差分：fold vs 全量 replay（随机前缀/锚点 ≥50 组） | 五字段逐字相等；**随案红先证**（丢 support bit 必红） | `general` | 待回填 | 待启动 | 回全量 |
| W6-03 | `[P]` | W6-01 | `test_reports/f37/w6/crash/**` | 6 点崩溃注入（append/manifest/DB/outbox/桥提交前后） | 每点恢复后不变量成立；无重复；**随案红先证** | `general` | 待回填 | 待启动 | 回 W1 |
| W6-04 | `[P]` | W6-01 | `test_reports/f37/w6/fault/**` | 撕裂尾/位翻转/schema 漂移/坏行/锚点半写/DB 损坏/账本替换/时钟回拨 | 三值正确；完整性 fail-closed；0 条 consistent；**随案红先证** | `general` | 待回填 | 待启动 | 回 W1/W2 |
| W6-05 | `[P]` | W6-01 | `test_reports/f37/w6/concurrency/**` | 双 worker/读中写/outbox 溢出 | 单活；无撕裂；无死锁；**随案红先证** | `general` | 待回填 | 待启动 | 单 worker |
| W6-06 | `[P]` | W6-01..05 | `test_reports/f37/w6/perf/**` | 10k/100k/1M p50/p95/p99（≥50 趟）；冷建；100 submit | 10k p95<50 ms；100k<150 ms；1M<300 ms；桥 p99<100 ms；**随案红先证** | `general` | 待回填 | 待启动 | 标「负载敏感」 |
| W6-07 | `[P]` | W6-01（harness 先行） | `test_reports/f37/w6/redgreen/**` | **汇总/复核**红先证两跑 + 器械自检；不替代各案随案红先证 | RED 必败 + GREEN 通过；自检项成立；各案缺红先证即列为缺口 | `general` | 待回填 | 待启动 | 该案「当前不可判定」 |
| W6-08 | `[P]` | W1..W5 落地 | `test_reports/f37/w6/regression/**` | U1/U2/桥/F20–F24/f27 回归 | 0 新增失败；差异逐条归因 | `general` | 待回填 | 待启动 | 回上一绿 |

> W6 的测试文件 owner 为各工作流（W1–W5）或 W6；**同一文件不得双 owner**。W6 主 owner 是跨切面 `test_b7_*` 与 `test_reports/f37/w6/**`。

---

## 八、W7 集成 / live / R9 交接

| ID | [P] | 依赖 | 写面 | 交付物 | 闭合判据 | subagent_type | actual agent id | 状态 | 失败回退 |
|---|---|---|---|---|---|---|---|---|---|
| W7-01 | `[S]` | W1..W6 全绿 | `test_reports/f37/w7/freeze.md` | 代码冻结清单、二进制/bundle 指纹、版本 pin | 窗口内零产品写面改动 | `general` | 待回填 | 待启动 | 解冻重跑 |
| W7-02 | `[S]` | W7-01 | `test_reports/f37/w7/si/**` | SI 私面：单趟 <2s、第二趟 append=0、一次受控 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落、0 客户端 CPU <1%、healthz 200 | 5 项判据 + 器械自检；**SI 证据不能替代人类签收** | `general` | 待回填 | 待启动 | 停本栈 |
| W7-03 | `[S]` | W7-02 + 协同 | `test_reports/f37/w7/shared/**` | 共享 8770 单窗口（单 PID/standalone）：单趟 <2s、第二趟 append=0、CPU 峰值 <30% 且 5 分钟内回落、0 客户端 CPU <1%、healthz 200、无 100% | 5 项门判据；无 baseline；**SI 不替代共享面验收** | `general` | 待回填 | 待启动 | 标「替代覆盖」 |
| W7-04 | `[S]` | W7-02/03 | `test_reports/f37/w7/r9_handoff.md` | R9 交接：门证据、L2-LIVE 条件、B7 不代闭合 | 双签 + 边界声明 | `general` | 待回填 | 待启动 | 回 W7-02 |
| W7-05 | `[S]` | W7-02 | `test_reports/f37/w7/rollback/**` | `legacy` / manifest off / worker off 回滚演练 | 桥 200；账本只追加；指纹不变 | `general` | 待回填 | 待启动 | 停 live |
| W7-06 | `[S]` | W7-01..05 | `test_reports/f37/w7/**` + 收口材料 | 证据包 + GN-004 T3 材料 | 全证据可复核 | `general` | 待回填 | 待启动 | 未闭合登记 |

---

## 九、并行波次（任务级）

| 波次 | 任务（`[P]`） | 串行门 |
|---|---|---|
| **P0** | W1-01/02/03/04；W2-01/02/04/06/07/08（CH-1 草案）/09（CH-2 草案）；W3-00/W3A-01；W4-00；W5-01/02/03；W6-01/02/07（harness）；W6-03/04/05 可早启 | 写面互斥；无 dev；同 owner 同文件串行 |
| **P1** | W1-05；W2-03/05；W3A-02/03/04/05；W3B-01/02/03/04；W4-01（W4-00 后）/W4-02/02b/03（W4-CUT）；W5-04/05；W6-06/08 | W3-0 协议冻结；CH-1 草案；G-SEM 已闭合（W4-CUT） |
| **P2** | W2-08/09 契约审批（CH-2 暂缓则跳过 W2-09）；W3B-05/06/07；W4-04/05/06（W4-04b 不执行）；W6 全量收口 | CH-1 批准（或 F9-b）；通道 A 绿 |
| **P3** | W7-01..06 | 全工作流合并；单 live 窗口 |

> 波次不是阶段；任务可在满足依赖时提前/延后。每轮按 `topology.md §十` 复核。

### 9.1 W6 用例可执行性（G-SEM 已闭合）

- **全部用例可执行**：G-SEM 已闭合（G1-C + G2-A），W4-CUT 为唯一变体；原「待门」用例 A-L1-03/04、A-L3-02/03/04、A-L7-01/04、B-B1/B-B2/B-B7 不再受阻。
- **口径**：W6 仍只按**实际执行结果**报绿；未执行面不得以「可跑」冒充「已绿」；「通道 A 全绿」仍须全部用例实跑通过。

---

## 十、依赖与失败回退

- **硬依赖**：W1-02 → W3B-03；W2-03 → W3A-02/W4-02；W3-00 → W3A/W3B；W4-02 → W4-03；W1..W6 → W7。
- **软依赖**：W1-01 与 W2-01 可并行（manifest 格式与 readmodel schema 独立）；W5 的 healthz 契约可先冻结，W3B 后接线。
- **失败回退**：见每行「失败回退」；通用回退点 = 上一个绿检查点 + `legacy` 开关 + 删侧车/DB 重建；账本永不回写。
- **停止条件**：单测 >5 min、无界循环、avail <6144 MB、RSS >1 GB、可见窗、双写/双活、账本指纹异常、契约未批先改 → 立即停手上报。

---

## 十一、task_id 捕获与回填（rules-7）

1. 每级 `task_id` 由**其拉起方**从 `task` 工具结果逐字捕获；未看到则写「当前不可判定」，不得写「系统无此能力」。
2. 首次看到 → 立即回填本表 + `.trae/specs/f37.../tasks.md` + 至少一个第二落点（`test_reports/f37/w*/LEDGER.md`）。
3. 续接用同一 `task_id`；不得新建「回忆上一次」。
4. 子代理不得越级宣称闭合；越级/人类裁决点返回闸门包（证据 + 选项 + 待决 + 产物 + `parent_task_id`）→ 上级裁决 → 同一 `task_id` 续接。
5. 本规划批 = 主线程（非 subagent），无 `task_id`。

---

## 十二、修订记录（append-only）

- **v1（2026-10-28）**：四锚草案。W1–W7 任务清单、写面、依赖、`[P]`/`[S]`、台账字段、波次、失败回退、task_id 规则；未实现、未派 subagent、未宣称闭合。
- **v1.1（2026-10-28，GN-004 阻断修复）**：① 语义门泄漏（P0-1）——W2-05 改为 `reason_code` 不透明透传，W5-01 只做传输/单位/stale，不定义 `R-*`/计数规则；② 任务级写面（P0-3）——W1-05 `[S]` 与 W1-03 同文件串行、W4-01 不再写 `u2_annotation_span.py`、W5-04 只出契约/需求单不写 `b7_worker.py`；③ CH-1 提前到 P0 草案、新增 W2-09 CH-2；④ 红先证随案（W6-02..06），W6-07 只汇总；⑤ `[P]` 语义钉死（跨工作流；同 owner 同文件串行）。GN-004 r1 = BLOCK → r2 = **CAUTION-PASS（无 P0；P1-1/P1-2 已修）**；`ses_e7cf5a35fffeQPfev30XN6lzuX`。
- **v1.2（2026-10-28，人类最终裁决）**：**状态对齐编辑**（不新建/不删除文件、不动 `public/`）；状态 → **已批准基线 v1.2（实施未启动）**；**W1–W7 与所有实现任务状态保持「未启动/未闭合」，`actual agent id` 全部「待回填」**。逐条落裁决：
  - ① Tier B 批准 + 独立支线 + **W1–W7 并行**（不是「先 T0 再 T1」串行提交）；不采用分阶段/最小档。
  - ② **G1-C**：GN-004 从 B7 对账语义切掉，`consistent` 改 evidence-based 四值；GN-004 留质量层。
  - ③ **G2-A**：12 条 = gauge + span + UNVERIFIED（U1-only）；不做 U3 join/scope/suppress；历史不回写；`persistentInconsistencies=12` 可见；0 supported 显式。
  - ④ **CH-1 chosen**（`.pyi` MINOR，add-only `replay_fold(ref)` / `watermark()`）；**CH-2 暂缓**（W2-09 可跳过，不阻塞 W3A）。
  - ⑤ **live = SI 私面功能/性能证据 + 共享 8770 单窗口验收（H-F37-4）**；SI 证据不能替代人类签收。
  - ⑥ **R9 等 B7 稳定门**（5 项判据）；R9 不并行跑 SI 替代，不代 B7 闭合，B7 不代 R9 闭合。
  - ⑦ **工程量表述纪律**：废止以日历或人时单位作为工程量基准；本文件无时间估算，保持非时间口径。
  - 同步：W4 只保留 **W4-CUT 单变体**（G-SEM 已闭合，可直接实施）；W4-04b（G2-B/C/D）标**不执行**；§9.1 改为「全部用例可执行」；G-F37-1 = 已闭合，G-F37-2/3/4 = 未执行（未闭合）。

---

## 十三、实施现状（2026-10-29 追加，当前进度唯一摘要）

> 本节覆盖上方 v1.2「实施未启动」的历史口径；上方 W1–W7 表格仍作基线保留，不得再据其「待启动」判现状。所有状态按实际证据；**B7 未闭合**。

| 工作流/项 | 实际三值 | 产物/证据 | actual agent id |
|---|---|---|---|
| W1 完整性/manifest | 已实现/测试绿；未收口 | `u1_ledger_manifest.py`、`u1_governance_ledger.py`、`tools/ledger_audit.py`；46 passed；审计 10,107 行 / 6,486 注记 / 12 区间 | `ses_e7c32485cffeXZGKF6yBRxpXCl` |
| W2 读模型/契约草案 | 已实现/测试绿；未收口 | `b7_readmodel.py`；42 passed；CH-1 草案最终版 `test_reports/f37/w2/contract/U1_governance_ledger.pyi.draft` | `ses_e7c323b74ffenda6GEs1c6Y8aP` |
| W3 worker/协议/桥宿主 | 已实现/测试绿；未收口 | `b7_protocol.py`、`b7_worker.py`、`u0_governance_consumer.py`、`u0_http_bridge.py`；159 passed（含 bridge/worker/blackbox） | `ses_e7c322efdffeh5TI6oH1GY0q8d` |
| W3B 桥收口叶 | 已闭合（叶级） | healthz/outbox/日志接线；12 bridge integration + 40 subtests 等 | `ses_e7bb7bd94ffex23a1n7KZPx45T` |
| W4 语义/发射 | 已实现/测试绿；未收口 | `u2_annotation_span.py`、`u2_upgrade_reconcile.py`；49 passed；模块2 222 passed；12/0/74、发射 12 / 第二趟 0 | `ses_e7c322331ffe3evTXaP0mGL9Lk` |
| W5 可观测/guard/日志 | 已实现/测试绿；未收口 | `u0_bridge_standalone.py`、`u0_log_rotation.py`；68 passed + 40 subtests | `ses_e7c3216c4ffeyECKajnvih40XP` |
| W6 验证 | 部分（40 绿/1 红/2 未执行） | `test_reports/f37/w6/**`；红 = A-L0-04（CH-1 未落 public）；未执行 = A-L4-03/A-L8-03；1M 冷建 8.725s / worker 0.274s | `ses_e7c320a94ffeaUct1UciV3sHRb` |
| W7-02 SI 私面 | 已闭合（SI 证据） | 28770/24096；trip1 175ms/12、trip2 44ms/0；healthz p99 27.328ms；worker 0.586% / bridge 0.391%；legacy 回滚绿 | `ses_e7a89b357ffeo56p7Uyy7sXTC6` |
| W7-03 共享 8770 | **未闭合（部分）** | 手动 tick1 347ms/12、tick2 126ms/0；真实回合曾出现 kernel 21–25s 完成但桥 SSE 无终态、B7 trips 3→3/watermark 0；**最终修复后真实回合未跑** | 主线程（非 subagent） |
| W7 修复组（D1–D4/X1/X2/B1/B1.2/W2/W3/W4） | 已闭合（代码/测试） | `test_reports/f37/w7/fix/**`；166 passed + 34 subtests、桥核心 94、adapter 78+14；残余 W1/W5/W6 | 组长 `ses_e78791654ffeQN21ITKIpDD4aR`；叶 A `ses_e786ba29dffeUNGAZzFXsaEfkM`；叶 B `ses_e786b87eaffeN3uPRTf09J92nx` |
| 独立复核（Popper） | 已执行（B1 阻断→已修） | 复核 `ses_e78198006ffeaPJKrLXNkASKE0`；发现 B1 多步假闭合，已由 B1/B1.2 收口 | `ses_e78198006ffeaPJKrLXNkASKE0` |
| W7-01/04/05/06 | 未闭合 | 冻结/R9 交接/共享回滚/收口证据未完成 | 待回填 |
| CH-1 | `awaiting_human` | `f37-ch1-u1-pyi-1.1.0-20261029`；public 仍 1.0.0 | — |
| B7 / R9 | **B7 未闭合；R9 L2-LIVE 暂停** | R9 代码 r9 / G-T2b r9 CAUTION-PASS；B7 门未过 | — |

**当前现场（不得误判）**：共享 8770 = bridge `10088` / worker `25792`，新代码已加载，`watermark=0`，无活跃回合；核 4096 未重启；最终 120s 真实回合**未执行**（人类指令「不要继续」）。

**下一步（等待人类）**：先把最终探针判据从 `step.ended` 改为 B7 trip/watermark；再跑一次 120s 硬墙真实回合；失败即 interrupt 并登记「当前不可判定」，不自动重试。

## 十四、修订记录追加

- **v1.3（2026-10-29）**：实施现状对齐；W1–W6 已实现/测试绿、W7-02 SI 绿、W7-03 部分、B7 未闭合；回填 W1–W7/修复组/复核 task_id；CH-1 `awaiting_human`；最终真实回合待人类指令。

## 十五、诊断批（2026-10-30，Popper's Sword · 未闭合）

> **触发**：人类裁决「先诊断，不批准真实回合」。本轮只诊断，**未跑真实回合、未重启/杀共享 bridge/worker/核、未改产品代码**。报告 = `.trae/documents/20261030_模块0_F37卡滞根因诊断.md`；三叶原文 = `test_reports/f37/w7/diag/**`。

| 角色 | subagent_type | actual agent id | 产物 | 状态 |
|---|---|---|---|---|
| 诊断组组长 | `general` | `ses_e7791da17ffezjO2WaudRTdwUC` | 报告 + 根因清单 + 修复拓扑 | 已完成（诊断，未闭合） |
| L-A 取证/时间线 | `general` | `ses_e779090bfffe2Rs33qxSTUu45y` | `test_reports/f37/w7/diag/LA_timeline.md` | 已完成（只读） |
| L-B SSE/桥链路 | `general` | `ses_e77907ca9ffeT7PIrVjpH99iNs` | `test_reports/f37/w7/diag/LB_sse.md` | 已完成（只读 + 本地 harness） |
| L-C B7 内核链路 | `general` | `ses_e7790683cffe0txjt76PyFa7EX` | `test_reports/f37/w7/diag/LC_b7.md` | 已完成（temp 副本红先证 E3/E4/E7） |

**诊断三值（当前）**：

| 项 | 三值 | 要点 |
|---|---|---|
| 历史真实回合失败（19:39/19:45） | **已归因（旧构建）** | 均跑在 19:05:02 启动的桥 pid 4572；最终修复源码 mtime 22:27–22:46；`test_reports/bridge_guardian_events.log:20099-20101` |
| 「脚本卡死」 | **已归因（装置/逻辑等待）** | 探针到点自退并写 JSON（`elapsedS=110.0`）；非线程/IO 死锁。`b7_gate_turn.py` 114s 贴线 120s 外壳属装置风险 |
| RC-1 SSE 停推补偿 | **未闭合** | stall 只重连不 kick（`u0_http_bridge.py:3783-3802`）；D2 上限 120s 且仅桥发起回合（`:1980-1982`） |
| RC-2 假就绪 | **未闭合（结构性红 E3）** | idle worker 恒 `running`（`b7_worker.py:969-976, 995-996`）；healthz 无进度判据（`u0_http_bridge.py:1501-1531`） |
| RC-3 tick/watermark | **未闭合（结构性红 E4/E7）** | flush 先清 pending 再写（`b7_protocol.py:553-561`）；失败 trip 覆盖 watermark 为 `{0,0}`（`b7_worker.py:362, 375-398, 637-641`） |
| RC-4 锁/exit 4 | **未闭合（装置触发 + 鲁棒性）** | 锁只认 PID（`b7_protocol.py:1034-1100`）；exit 4 按普通崩溃重启（`b7_worker.py:957-964`） |
| RC-5 探针/可观测 | **未闭合（装置）** | `b7_gate_turn.py` sse_reader 硬编码 8770、deadline 105s + settle 8s 贴线；桥无逐帧/停流/kick 结构化日志 |
| F37 内生性缺陷 | **是（RC-2/3/4 + RC-1 补偿缺口）；最终构建 live 仍未验证** | 历史失败不能外推到当前构建 |

**下一步（待人类裁决）**：① 是否先修 RC-2/3/4 + RC-1 补偿再 live；② healthz 语义扩展走 add-only 还是改 `state` 语义（契约/下游影响）；③ 是否接受「历史失败 = 旧构建」归因并封存旧证据；④ W7-05 共享回滚建议与修复后的共享重启合并为同一窗口。

## 十六、Homura-s-gun System 升级（2026-10-30，人类授权；诊断/架构阶段）

> **定义**：f37 自本节起**升级定义为 Homura-s-gun System**——从「B7 对账性能重构」上升为「锚点记账的系统架构」。原 f37 四锚保留为**前身与实施基线**，不删除；本节的架构正本 = `.trae/documents/20261030_模块0_Homura-s-gun_系统诊断与架构.md`（500 行，含 4 叶证据附录 `.trae/documents/f37-homura-s-gun/leaf-L{1..4}.md`）。**未改产品代码、未跑 live、未碰共享面、未宣称闭合。**

### 16.1 诊断批 task_id（逐字）

| 角色 | subagent_type | actual agent id | 产物 |
|---|---|---|---|
| 架构诊断组组长 | `general` | `ses_e776903caffejZbeoeksIyZ1gz` | 系统诊断与架构正本 |
| L1 本体/生命周期 | `general` | `ses_e77689da0ffeO6lN5h1TeIOt6f` | `leaf-L1.md` |
| L2 真相/证据模型 | `general` | `ses_e776890deffestNk2MY6AnJ3sS` | `leaf-L2.md` |
| L3 范围/身份/规模 | `general` | `ses_e77688552ffeAeTv8PR9z2MwsY` | `leaf-L3.md` |
| L4 治理/契约/消费面 | `general` | `ses_e77687899ffejCt6ttmdgRWKy0` | `leaf-L4.md` |

### 16.2 本质根因（5 条；卡滞档 RC-1~RC-5 降为下游表征）

| 编号 | 根因 | 决定性证据 |
|---|---|---|
| **RC-A** | 锚点没有本体（仅 5 字段覆盖式快照；无 scope/世代/authority/supersedes） | 62/86 同一 `content_fingerprint=69fcde9f`；`open(w)` 覆盖（`u0_governance_consumer.py:698`）；`public/schema/` 无 Anchor 本体 |
| **RC-B** | 证据协议不存在（支撑 = 从未写入的自由文本标记） | `【锚点域】` 全账本 **0 次**；`ref_fold` 960/960 `support_mask=0`；`supportedCount` 恒 0 |
| **RC-C** | 观测与事实混同（B7 自指回环） | 12 条 × 538–542 ≈ 6,480 行，全为 `source=系统自动` 的 B7 注记；`_projected_status` 恒「当前不可判定」（`u2_upgrade_reconcile.py:316,319-331`） |
| **RC-D** | 范围与身份混同（两套键空间共用 `checkpoint_ref`） | 960 ref / 86 锚点；940 无锚点；66 锚点零事件；`per_*` 由 U3 直接写入 `checkpoint_ref`（`u3_control_plane_gate.py:154-156`） |
| **RC-E** | 权责与强制分离（规则/闸门在，但无执行点能阻断） | B5 校验失败只 log 后继续写（`u0_governance_consumer.py:682-687`）；direct 模式 U0 直写（`:990-993`）；T2 靠 ref 子串命中 |

**对「无架构性」假设判定**：三层同时成立——契约/本体层 = 从未设计；执行/强制层 = 意图存在但未强制；**真相模型层 = 选错（结构性根因）**。一句话：它缺的不是扫描架构，而是**记账的定义**。

### 16.3 架构提案摘要（正本见诊断档 §五）

- **真相四级**：L0 事件流（唯一权威）/ L1 `.anchors`（claim，非 fact）/ L2 U2（纯派生）/ L3 sqlite（可弃缓存）。
- **Anchor 本体**：`anchor_id(ULID)` 与 `display_ref` 分离；scope/subject/generation/supersedes/claim/evidence/authority/content_fingerprint(sha256)；状态机含 `quarantined/archived` 与非法迁移。
- **证据协议**：claim+evidence 同事务；typed event + witness==content_fingerprint + basis_key 幂等 + `origin!=b7`；B7 永不认自由文本/`状态_标注`/`系统自动`/自己的注记。
- **范围**：`in_scope` 谓词 + ref 五类（anchor/permission/submission/probe/other）；排除≠丢弃，全部计数可审计。
- **解决生命周期**：open→acknowledged→resolved/superseded/archived；每 `basis_key` 至多一条 open；发射条件 = 证据态/世代变化，不是「跑了一趟」。
- **存储/水位**：`(ledger_id,last_seq)` 水位；稳定快照 `(seq,size,head_hash)`；span 归档；锁带进程身份；flush 先写后清。
- **故障/可观测**：healthz 四元 `liveness/progress/lag/evidenceCoverage`；`evidenceCoverage=0 且 anchorCount>0` 必须变红。
- **契约落位**：4 个新 schema 走 s0601 MINOR（add-only，8 字段不动）；manifest/tick/outbox/span 留 internal。
- **迁移**：66 孤儿→`legacy_placeholder|legacy_unbacked`；12 条→冻结 `legacy_open`；6,480 行→只读折叠；940 ref→打标 excluded；995 空 ref→`orphan_annotation`；账本 append-only。

### 16.4 拓补计划（正本见诊断档 §六）

`GL-0 组级语义层（子代理承载）` → **W1 契约面**（C1/C2/C3 并行，不写 public；GN-004+人类+s0601）→ **W2 生产者面**（P1 U0 事务 / P2 U3 去语义化 / P3 U2 纯求值，模块互斥）→ **W3 消费者面**（D1 typed evidence / D2 seq 水位 / D3 healthz 四元）→ **W4 数据债**（M1~M4 只读）→ **W5 集成**（差分/崩溃/并发/SI 私面；GN-004 T3 + 人类签收；SI 不代共享）。串行点：W1→W2→W3→W5；其余波内并行。

### 16.5 对 f37 验收门的影响（必须登记）

**C-f37-9 原有 5 项（单趟<2s / 第二趟 append=0 / CPU / 0 客户端 / healthz 200）不足以作为 B7 闭合门**：即使全绿，`evidenceCoverage=0` 与自指注记增长仍可共存。Homura-s-gun 新增验收判据（待人类批准后并入 checklist）：①真实锚点 `evidenceCoverage > 0`；②`origin=b7` 事件不计入支撑；③第二趟不新增注记（按 basis/证据态变化发射）；④scope 分类计数守恒；⑤healthz 四元齐全。

### 16.6 当前三值

| 项 | 三值 | 说明 |
|---|---|---|
| Homura-s-gun 系统诊断 | **已闭合（测量与归因）** | 数字可复算；5 根因跨层证据齐 |
| 架构方案 | **未闭合** | 待 GN-004 对抗审查 + 人类裁决；未做原型 |
| 迁移方案 | **未闭合** | 未执行；只读分类未启动 |
| B7 / R9 | **B7 未闭合；R9 L2-LIVE 继续暂停** | 原门不足以证明「说对了」 |
| CH-1 | `awaiting_human` | public 仍 1.0.0 |

**下一步（待裁决）**：① 是否让 GL-0 先做 Wave 0（GN-004 对架构提案做对抗审查）；② 是否先启动 W1 契约草案 + W4 只读迁移分类（低风险，不写 public、不改产品）；③ 6 项人类裁决（写权归属 / status 枚举 / 证据足够性 / 12 条定位 / 历史注记 / coverage 红线）。

## 十七、Homura-s-gun 设计裁决 v1（2026-10-30 讨论收敛；实施未启动）

> **2026-10-30 升级**：本节的实施子任务（H-01~H-08）已被 [f37-homura-s-gun](../f37-homura-s-gun/tasks.md)（H-00~H-12）取代；本节保留为**讨论决策记录**，不再作为活跃执行清单。

> **性质**：设计对齐记录，不是实现、不是闭合。人类已裁决的方向在此固化；仍待确认的三项标 `[待确认]`。**未改产品代码、未跑 live、未碰共享面。**

### 17.1 已裁决原则

1. **系统名**：Homura-s-gun System（名称保留）。
2. **真相模型**：L0 事件流唯一权威；L1 锚点是 claim（声明），不是 fact；L2 投影纯派生；L3 sqlite 可弃缓存。
3. **机械化断言**：不证明语义为真；只验证 `完整性 + 绑定 + 时效 + 覆盖`。语义由见证权威负责，谓词只验见证是否合格。
4. **信任锚**：`人类 > GN-004 > 规则引擎 > 系统自动`；闭合类至少 GN-004/人类；`系统自动` 永不产生 `SUPPORTED`。权威格**有序但流动**：能力令牌（委托/撤销/quorum）+ 回滚纪元 + 证据依赖失效；不采用自由浮动排名。
5. **结构**：完整性/版本层 = Merkle DAG；语义关系层 = 类型化属性图；管辖层 = 范围偏序；渐进明细 = `refines` 边；视图 = 同一图的投影。暂不上超图/ZK。
6. **信号**：三维正交（I 完整性 / V 有效性 / C 覆盖度）+ S 结算度；同一状态向量服务恢复与闭合；不做两套信号。
7. **交付**：推（边界时刻一行/短卡）+ 拉（`anchor_view` 多视图）；信号必须**自描述**（含 meaning/action），不考验 LLM 猜语义；目标：push ≤200 tokens、pull ≤1k、drill ≤2k。
8. **UI**：默认宝石星座（clusters as gems/stars），语义缩放；任务/证据/时间/责任四视图；标签切换；热锚点绕轨、冷锚点淡出；点击下钻到卡片/证明。
9. **模块落位**：`modules/模块13_Homura-s-gun锚点契约/`（core / extractors / adapters / predicates / views / signal_api / ui）；不另立 AC v7 口号（Eureka 本身就是工程化实现）。
10. **不采用 ZK**：ZK 不压算法复杂度，反而隐藏语义、增加 prover/电路/审计成本；保留为未来跨组织隐私的可选 backend。

### 17.2 声明义务（Homura 提示词硬规则，必须明确固定）

1. 每次写锚点必须同时写：`id / scope / subject / claim_type / asserted_status / evidence_refs / authority / valid_until / generation / supersedes / provenance=declared`。
2. 禁止占位锚点、批量生成、无见证写“已闭合”。
3. 无 `scope` 拒写；无 `evidence` 只能 `unbacked`，不能 `supported`。
4. `系统自动` 永不确认闭合；闭合类至少 GN-004/人类。
5. 禁止把 `状态_标注` 当证据；禁止把自身注记写进它读取的账本。
6. 修正必须新 `generation` + `supersedes`，禁止无声覆盖。
7. `valid_until` 必须写（seq/时间/依赖哈希）；闭合类不得永久有效。
8. 写锚点与证据事件同事务；失败即拒绝，不得 log-and-continue。
9. legacy 锚点只做一次性分类/隔离，不得重新声明成新状态。
10. 声明块必须对信号 API 可见，不得有隐藏状态。
11. **写后必须运行声明校验夹具**（`anchor_validate --strict`）；不合法即回滚/隔离并报错，禁止留下非法活跃锚点。

### 17.3 声明块与校验夹具（落地形态）

- **声明块（已裁决：文档级唯一，不引入 sidecar/逐锚点文件）**：每个锚点承载文档最多一个 fenced ` ```anchor ` JSON 块，块内含 `claims[]`；legacy 统一收敛为一份 legacy 文档级块。示例：

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/b7",
  "claims": [{
    "id": "f37.b7.c-f37-9",
    "subject": {"kind": "checkpoint", "id": "C-f37-9"},
    "claim_type": "closure",
    "asserted_status": "未闭合",
    "generation": 1,
    "supersedes": null,
    "evidence": [{"kind": "report", "ref": "test_reports/f37/w7/shared/b7_gate_turn.json", "hash": "sha256:..."}],
    "authority": {"kind": "human", "actor": "jopsa", "decided_at": "2026-10-30T..."},
    "valid_until": {"seq": 10200},
    "provenance": "declared"
  }]
}
```

- **校验夹具（已裁决：轻量合法性脚本，不做复杂规则引擎）**：只做**机械合法性**（schema/必填/枚举/引用存在/哈希/世代/scope/自指/重复），语义是否足够交 GN-004/LLM 判断。核心规则收敛为：
  - L-01 schema/必填/枚举非法；
  - L-02 `scope` 缺失或不在注册表；
  - L-03 证据不存在/哈希不匹配；
  - L-04 闭合类权威不足（`系统自动` 禁止）；
  - L-05 闭合无 `valid_until`；
  - L-06 `generation` 非单调 / `supersedes` 无效；
  - L-07 占位/模板文本（如 62/86 同指纹）；
  - L-08 自指（证据指向 B7 注记/自身）。
- **输出**：`path / pointer / rule / severity / message / fix`；必须能指出“错在哪一行/哪个字段”。
- **批量与性能**：支持一次校验多个文件/多条 claim（例如 4 条锚点一起夹）；纯本地、无网络、无 LLM，目标 **<100ms/批**；有硬超时与批大小上限，**保证终止**，不得让 LLM 陷入死循环。
- **失败语义**：`block` 级 → Homura 回滚/隔离，不得写入活跃集；`warn` 级记录并可见。
- **通道**：Homura / GN-004 的提示词中固定一个直接命令/工具入口（如 `anchor_validate <path...>`），写完即跑；不需要它们理解规则分类，读错误清单即可。

### 17.4 折叠/塌缩（星座折叠，当前数据验证）

- **现状数据**：86 锚点 / 139,401 B / 约 35k–70k tokens（比 `current-note.md` 还大）；62/86 同一占位指纹；66/86 零账本事件；12 条永久不一致约 6,480 行。**原样注入已过载。**
- **两阶段**：① 分类/去重/隔离（62 占位、66 无记录、12 legacy_open、8 占位有事件）；② 对活动集做有界格 fold（I/V/C/S）+ top-k 异常 + 计数。
- **星座折叠**：结构聚类（`scope × claim_type`）+ 时间增量（since last ack）+ 注意力热/冷 + 语义 meaning/action + 证明引用；卡片自然保持小，**token 预算不是系统约束，是工程验收期望**（实现后测；既不卡死也不夸张）；热簇超预算时必须明说“还有 K 个，按需拉”，不得静默截断；关键簇永远保留。
- **数学框架**：anchor 状态在有序格 L 上；cluster 状态 = 成员 join；fold 满足结合/交换/幂等；信号 = 按 `severity × recency × impact` 的预算背包，保留高价值 cluster；冷 cluster 只计数。
- **当前折叠卡（示例）**：`86 anchors; 66 legacy (54 placeholder + 12 unbacked); 8 no-claim; 12 legacy_open; 0 supported; action: quarantine 66 / freeze 12`。

### 17.5 子任务（实施待启动）

| ID | 任务 | 写面 | 闭合判据 |
|---|---|---|---|
| H-01 | 声明块 schema + 示例（anchor/v1） | `.trae/specs/f37.../` + `public/schema` 草案 | schema + 正反 fixture；GN-004 |
| H-02 | 轻量合法性夹具 CLI（anchor_validate；支持批量/4 条同夹/硬超时） | `modules/模块13.../validators/` | 8 条机械规则；非法 fixture 精确 pointer；<100ms/批；必终止 |
| H-03 | Homura 提示词硬规则 + 写后强制校验（直接命令/工具入口） | `modules/模块2.../agent_config/Homura/` | 11 条规则落文本；拒绝/回滚测试；GN-004 同入口 |
| H-04 | legacy 分类/隔离（62 占位/66 无记录/12 open；统一 legacy 文档级块） | 只读迁移脚本 + 报告 | 86 分类守恒；人类复核 |
| H-05 | 星座折叠（cluster + delta + hot/cold + 严重度优先） | `modules/模块13.../core/` | 86→5–8 cluster；卡片自然小；红先证 |
| H-06 | 信号 API（push/pull 多视图；预算作验收指标） | `modules/模块13.../signal_api/` | push/pull 可读；无猜语义；实测体积达标 |
| H-07 | UI 宝石星座 + 任务/证据/时间/责任视图 | `modules/模块13.../ui/` | 默认星座；语义缩放；标签切换 |
| H-08 | 集成/回归/GN-004 | `test_reports/f37/hsg/**` | 双通道；红先证；SI 私面；人类签收 |

### 17.6 已裁决（本轮）

1. 声明块：**文档级唯一**，不引入 sidecar/逐锚点文件；legacy 统一为一份 legacy 文档级块。
2. cluster 键：**确定性 `scope × claim_type`** 认可；不采用动态社区检测。
3. 校验夹具：**轻量合法性脚本**，只做机械合法性；Homura/GN-004 只需知道直接命令/工具入口；支持批量（如 4 条同夹）；必须瞬间完成、必终止、不得自身缺陷导致 LLM 死循环。
4. token 预算：**工程验收期望**，不是系统约束，也不进入 LLM 的显式约束；实现后实测，不过度卡死/夸张。

### 17.7 仍待对齐（本轮提出）

| # | 不一致点 | 建议 |
|---|---|---|
| A | **`.anchors` 目录的定位**：若声明块改为文档级，`.anchors/*.json` 是否降为 legacy 归档、不再作活跃真相源？ | 是：文档级块 + 账本为活跃输入；`.anchors` 一次性迁移为 legacy 文档级块并归档（不删） |
| B | **断言者 vs 认证者**：agent 可以写声明块，但“声明”不等于“认证”；当前字段只有 `authority` | 增加 `asserted_by`（agent/human）与 `authority`（认证者）分离；闭合仍由 authority 决定 |
| C | **正文编辑导致锚点过期**：声明块在文档里，正文一改，文件哈希就变 | 证据哈希用 **剔除 anchor 块后的 body_hash**；只有声明/证据变才产生新 generation |
| D | **校验器边界**：合法性 vs 语义足够性 | 校验器只判机械合法性；语义是否足够由 GN-004/LLM；不在夹具里做语义裁判 |
| E | **scope 注册表**：`scope × claim_type` 需要稳定 scope 字符串，否则簇键碎片化 | 模块13 维护一个小 `scopes.yaml`（或路径派生规则）；未知 scope 拒绝/隔离 |
| F | **文档跨 scope**：一个文档可能同时涉及多个 scope | 块级 `scope` 为默认，claim 可覆盖；校验器检查覆盖合法性；不做跨 scope 自动推断 |

**当前三值**：设计对齐 = 已闭合（讨论收敛 + 本轮裁决）；实现 = 未启动；B7/R9 状态不变（B7 未闭合、R9 L2-LIVE 继续暂停）。

---

## 十八、2026-11-04 B7 五项活测推进（append-only）

> 证据 = `test_reports/f37/b7/run_20261104/`；状态见 `spec.md §十三` / `checklist.md §十`；不重开 W1–W7。

| 项 | shared 8770 单窗口 | private isolated | 组合 |
|---|---|---|---|
| B7-1 | 已闭合（89/44/72/48ms） | 已闭合（45/35ms 暖；冷启 471ms） | 已闭合 |
| B7-2 | 已闭合（emitted=0, ledgerDelta=0） | 已闭合（emitted=0） | 已闭合 |
| B7-3 | 当前不可判定（2 被动客户端 / bridge idle 20.3%；worker 9.36%） | 已闭合（1s 3.12/6.24%） | 已闭合（私面） |
| B7-4 | 当前不可判定（非 0 客户端） | 已闭合（0 客户端 15s 0.5/0.3%） | 已闭合（私面） |
| B7-5 | 已闭合（8/8, p99 24.841ms） | 已闭合（8/8, p99 18.191ms） | 已闭合 |

- **f27 CP-V-Value 前置 = 未满足（严格共享单窗口口径）**；技术面 5/5；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- 私面桥 28772（bridge 32560 / worker 30348）已 stopped；共享 4096/8770/23333 owner 未变；未改产品代码 / `public/` / cherry。
