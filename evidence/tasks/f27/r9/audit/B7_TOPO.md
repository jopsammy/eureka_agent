# B7 重构拓扑摘要（f37）

> **状态**：**已批准基线 v1.2（2026-10-28 人类裁决；实施未启动）**；**未实现、未启停桥/dev/核、未 build、未改产品/锚点/契约/rules、未宣称闭合**。
> **日期**：2026-10-28（v1.2 状态对齐）。
> **正本**：`.trae/specs/f37-b7-reconcile-overhaul/{spec,topology,tasks,checklist}.md`。本文件只是摘要，不替代四锚；冲突以四锚为准。
> **裁决落点**：`.trae/documents/20261028_模块0_B7裁决与f37基线.md`（裁决 1–7）；本摘要已按裁决对齐（G1-C + G2-A、W4-CUT 单变体、CH-1/CH-2、SI + 共享 8770、R9 稳定门）。
> **支线**：`f37-b7-reconcile-overhaul`（独立于 f27 / R9）。

---

## 〇、一句话

把 B7 从「每个 step 在桥进程内全量重算 86 个锚点（804 s/趟、单核 100%、每趟 +12 行）」改为 **LDR 五层**：账本增量 fold（O(Δ)）+ 锚点每趟全扫（O(A)）+ 分段哈希/manifest + 独立低优先级 worker（进程隔离、容量 1）+ 按依据发射（basis/span/解除）+ 桥只留 O(1) 脏标记与只读状态面。

**第一性原理**：增量用在贵维度（账本行 M），全扫用在便宜维度（锚点 A）。不是六条补丁，是算法 + 证据模型 + 执行拓扑 + 完整性模型的同步改写。

---

## 一、工作流（DAG，不是阶段）

| 工作流 | 内容 | 组级产物 | 可立即启动 |
|---|---|---|---|
| **W1 INTEGRITY** | manifest/段哈希/committed_bytes/历史一次/审计 | manifest `format/1` + 审计报告 | ✅ |
| **W2 READMODEL** | SQLite fold/冷建/增量/水位/记忆化/重建 | readmodel v1 + fold API + 基准 | ✅ |
| **W3 WORKER** | 协议/worker 进程/tick/outbox/桥宿主/legacy | tick/outbox/status 协议 v1 | ✅（W3A 骨架） |
| **W4 SEMANTICS** | basis/span/解除/reason_code/12 条（W4-CUT 单变体） | emission contract | ✅（G-SEM 已闭合 = G1-C + G2-A） |
| **W5 OBS/GUARD** | healthz b7/guard/日志/telemetry | healthz/status 字段契约 | ✅ |
| **W6 VERIFY** | 合成 10k/100k/1M/差分/崩溃/故障/性能/回归 | 语料 + 差分 oracle + 红先证 | ✅（harness） |
| **W7 INTEGRATION** | 冻结/SI live/共享单窗口/R9 交接/回滚 | live 证据 + 桥稳定门 | ❌（等 W1–W6） |

依赖要点：W1→W3B（committed_bytes）；W2→W3A/W4；W3-0→W3A/W3B；W4A→W4B；W1..W6→W7。

---

## 二、并行宽度与关键路径

- **建议宽度 5–6**（W1 / W2 / W3-0+W3A / W4A / W5 / W6-harness）；**不设固定并行自限**，实际上限 = 资源门/端口/单桥单窗口/写面互斥。P1 后收敛到 3–5；P3 = 1（单 live）。
- **资源门**：avail ≥6144 MB 硬门（目标 8192）；宽度 5–6 需 ≥8192；6144–8192 降为 4；<6144 不 spawn。单测试 ≤5 min；无界循环禁止；所有装置无窗 + deadline。
- **关键路径 = 依赖链**：W1 ∥ W2 → W3A/W3B → W4-CUT → W6 交叉验证 → W7；**不以日历衡量**。
- **不存在日历承诺**；进度以门与依赖满足度衡量。资源不足时只减宽度/串行化，**不得删除语义层**。

---

## 三、工作流画像（非时间口径）

> **人类裁决 7（2026-10-28）**：废止以日历或人时单位作为工程量基准；改用工作流、依赖深度、门数、测试层、风险、并行宽度、资源量级。

| 工作流 | 依赖深度 | 门 | 主要测试层 | 风险 | 并行宽度 |
|---|---|---|---|---|---|
| W1 完整性 | 起点（无上游） | G-F37-1（已闭合）+ C-f37-2 | L0/L1/L3/L5 | 中 | 2–3 |
| W2 读模型 | spec + W1 侧车（软）+ CH-1 草案 | C-f37-3、C-f37-10 | L0/L1/L2/L3/L4 | 中 | 2–3 |
| W3 worker | W2 fold + W1 append 缝 + 协议 | C-f37-4、C-f37-7 | L0/L3 + 真实进程 + L5 | 高（热路径/进程存续） | 2–3 |
| W4 语义/发射 | W2 fold + W4A 离线前置 | C-f37-5、C-f37-6 | L0/L1/L3/L4 | 高（证据模型） | 2 |
| W5 可观测 | W3 status/worker + 桥接线 | C-f37-7 | L0/L1 + 故障注入 | 中 | 2–3 |
| W6 验证 | 全上游只读 | C-f37-8 | L1–L5 + 全通道 B harness | 中 | 4–5 |
| W7 集成/live | 全上游 | G-F37-3、G-F37-4 + C-f37-9/11/12 | L4 + live 证据 | 高（单 live 窗口） | 1（串行收口） |

**Tier A（最小档）与 Tier C（分阶段串行）已被人类 2026-10-28 裁决否决/撤回**，仅作历史备选，不再作为执行计划。

---

## 四、写面互斥（每文件唯一 owner）

| 写面 | owner |
|---|---|
| `u1_governance_ledger.py` / `u1_ledger_manifest.py` / `tools/ledger_audit.py` | **W1** |
| `u2_upgrade_reconcile.py` / `u2_annotation_span.py` | **W4** |
| `u0_governance_consumer.py` / `u0_http_bridge.py` | **W3B** |
| `b7_protocol.py` / `b7_worker.py` | **W3A** |
| `b7_readmodel.py` | **W2** |
| `u0_bridge_standalone.py` / `u0_log_rotation.py` | **W5** |
| `public/interface_stub/U1_*.pyi`（CH-1）/ `U2_*.pyi`（CH-2 可选） | **W2C，经 s0601 + Geass**（不直改） |
| `public/schema/**` / `.anchors/**` | **Geass / Homura**（B7 零直写） |
| `test_reports/f37/w1..w7/**` | 各自工作流（分目录） |
| `.trae/specs/f37.../**` | 主线程 + GN-004 |

硬规则：U1 单写；worker 不 append（只 outbox）；桥单写；`u0_http_bridge.py` 只有 W3B 能改，W5 提需求单。

---

## 五、语义决策（G-SEM 已闭合 = G1-C + G2-A）

> 人类 2026-10-28 裁决 2/3：**GN-004 从 B7 对账语义中切掉（G1-C）**；**12 条 = gauge + span + UNVERIFIED（G2-A，U1-only）**。GN-004 留在质量层，**不作为锚点对账真相源**。

| 项 | 已裁 | 已否决/不做 |
|---|---|---|
| GN-004 | **G1-C CUT**（从求值路径移除；不消费 `审查_结论`） | KEEP / SHADOW / 真接线（均撤回） |
| `consistent` | **evidence-based 四值**：SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM | 假二元「一致/不一致」 |
| 12 条 | **gauge + annotation_span + `evidence_state=UNVERIFIED`**；`persistentInconsistencies=12` 可见；`supportedCount=0` 显式 | 逐条裁决 / scope 过滤 / 显式抑制；不做 U3 join |
| reason_code | **四值**：`R-SUPPORTED` / `R-CONTRADICTED` / `R-UNVERIFIED` / `R-NO-CLAIM` | 旧词典（VACUOUS / CONST-PROJECTION / NO-PROJECTION / OUT-OF-SCOPE / UNRESOLVED）已被取代 |

**W4 唯一变体 = W4-CUT**；`basis_key` **必须纳入 `evidence_state`**；W4A 公共前置（basis_key、anchor_basis_hash 不用 mtime、历史 span 只读构建、审计工具）保留。历史 6,486 行不回写/不删除，折成 12 个 open span。

---

## 六、与 R9 的关系

- B7 是 **R9 人类活测的前置基础设施门**；**B7 不并入 R9 闭合，R9 不代 B7 闭合**。
- R9 恢复 L2-LIVE 的条件（B7 稳定门 5 项）：**①单趟 <2s；②第二趟 append=0；③一次受控 eureka 回合 CPU 峰值 <30% 且 5 min 回落；④0 客户端 CPU <1%；⑤healthz 200**。**R9 不并行跑 SI 替代**。
- R9 live 期间不得写 B7 产品文件；B7 W7 与 R9 不并发占用共享面；共享桥重启走 `cross-branch-coordination` + 单 PID/standalone，不碰 baseline。
- f27 不受 B7 写面影响；B7 不改 UI/IPC/契约。

---

## 七、共享面 / 单 live 窗口

- 开发期主体 **无 dev**；不碰 4096/8770。W3B/W5 的桥集成**允许 1 套开发期 SI 私面**（自管核 24096 / 桥 28770），单实例、≤5 min/轮、集成完即停、与 W7 不同时存在——否则 C-f37-4/7 会被隐式并入 W7 收口（GN-004 P0-2）。
- W7：**SI 私面先做功能证据**（自管核 24096 / 桥 28770；offset 实例），**共享面单窗口做验收**（单 PID/standalone，协同通告，0 客户端冷启基线）。
- 任一时刻本支线 **最多 1 套重实例**；单 live 窗口串行；窗口内冻结产品写面；记录 bundle/二进制指纹。
- 清场只按自有 PID/端口 owner；禁按名；可见窗禁止。

---

## 八、主要风险

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 去重是治理语义变更 | **人类批准**（G-SEM 已裁 G1-C：GN-004 不参与对账语义）；per-trip 开关（W≥300s）；span/trips 补证 |
| R2 | 读侧 schema 降级 | 写侧 + 历史一次 + 段哈希 + schema 漂移；`STRICT=1` 回退 |
| R3 | 误把 GN-004 审查结论当对账真相源 | **已由裁决 2 消除**（GN-004 不参与对账求值）；文档显式边界 |
| R4 | SQLite/WAL Windows/杀软 | 压测；重建；JSON 退路 |
| R5 | worker 双活/可见窗 | 分片锁 + watchdog + `CREATE_NO_WINDOW` |
| R6 | outbox 丢/重 | 幂等键 + 账本回读 + degraded |
| R7 | 1k+ 锚点成本 | 目录通知/回退全扫/分片 |
| R8 | 双跑掩盖差异 | ≥50 趟差分；差异即停 |
| R9 | 安静=一致 | gauge + reason_code + 12 条持续可见 |
| R10 | W4-CUT 实施偏差 | G-SEM 已闭合；W4A 先做；W1/W2/W3/W5/W6 不等 |
| R11 | 共享桥/单窗口冲突 | SI 替代；协同；单 PID；baseline 不动 |
| R12 | CH-1 被拒 | F9-b 内部导入并登记 |
| R13 | 资源崩溃/超 5 min | spawn 门；宽度 4/3；deadline；停手上报 |

---

## 九、本轮不做 / 未派

- 未实现、未测试、未 live、未启停任何进程、未 build、未改产品/锚点/public/rules/current-note。
- **未派实现 subagent**；四锚台账 `actual agent id` 全部「待回填」。
- **G-F37-0 设计审查（历史保留）**：GN-004 `ses_e7cf5a35fffeQPfev30XN6lzuX` = **r1 BLOCK → r2 CAUTION-PASS**（无 P0；P1 已修）。
- **C-f37-1 = 已闭合（人类批准，2026-10-28）**；**G-F37-1 = 已闭合（批准门）**；G-F37-2/3/4 未执行。
- 本文件位于 `test_reports/f27/r9/audit/` 是交付要求（R9 审计目录便于交接），**不是 R9 闭合证据**；B7 正本与闭合判据在 `.trae/specs/f37-b7-reconcile-overhaul/`。

---

## 十、一跳入口

- 定形：`.trae/specs/f37-b7-reconcile-overhaul/spec.md`
- 结构：`.trae/specs/f37-b7-reconcile-overhaul/topology.md`
- 执行：`.trae/specs/f37-b7-reconcile-overhaul/tasks.md`
- 证据：`.trae/specs/f37-b7-reconcile-overhaul/checklist.md`
- 设计正本：`test_reports/f27/r9/audit/B7_ARCH_DESIGN.md`
- 根因正本：`test_reports/f27/r9/audit/BRIDGE_SPIN_AUDIT.md`

---

## 十一、修订记录（append-only）

- **v1（2026-10-28）**：拓扑摘要初稿；工作流/宽度/工作量口径/写面/语义门/R9/风险。
- **v1.1（2026-10-28，GN-004 阻断修复）**：按 GN-004 r1（BLOCK）修 P0——语义归属（W4 独占 reason_code/gn004 argmax，W2/W5 只透传）、开发期 SI 私面（W3B/W5 集成，单实例，不碰 baseline/4096/8770，与 W7 不并行）、任务级单 owner（W1-05 [S]/W4-01 证据面/W5-04 需求单）；移除「硬上限 6」误读；补当时对工作量的时间型推导（已于 v1.2 按人类裁决撤回）；R9 门加 19:35 CLOSE_WAIT 不覆盖声明。GN-004 r2 = **CAUTION-PASS（无 P0；P1 已修）**，可呈人类批准（条件：批准同批修 P1 留痕）。task_id `ses_e7cf5a35fffeQPfev30XN6lzuX`。
- **v1.2（2026-10-28，人类最终裁决）**：状态 → **已批准基线 v1.2（实施未启动）**；G-SEM 已闭合（**G1-C + G2-A**），W4 收为 **W4-CUT 单变体**（删 α/β 与 KEEP/SHADOW/真接线待选）；reason_code **四值**；§三 工程量表改为**工作流画像（非时间口径）**，Tier A/C 标已否决；R9 稳定门写明 5 项 + 不并行 SI 替代；C-f37-1 / G-F37-1 已闭合；G-F37-0 r1 BLOCK / r2 CAUTION-PASS 保留。
