# f24-golden-baseline · 语义映射表增量（semantic_map.delta.md）

> **锚位**：GB-M1 产出（映射增量口径 + S5 新语义条目）。**append-only**：本文件只追加，不覆写 f24 冻结值；对既有表述的修正须保留旧表述引文。
> **f24 主表（只读引用，不复制全文）**：`.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`
> **f24 主表 SHA-256**：`5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`
> **哈希复算**：`Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256`
> **冻结值不覆写声明**：f24 表侧冻结口径继续有效——条目 **153**（语义 21 / 坑 61 / 动作 71）；行为类 **136**（B 87 + A+B 49）；通道分布 **A 17 / B 87 / A+B 49**；设计面 **136/136**；执行面 **28/136 = 15 execution_covered + 13 execution_covered_partial**。本增量不改写上述任何数字与条目。
> **f24 §8.1 既有追加条目**：`IDEM-CAP-01` 已在 f24 表 §8.1（f28-G3 追加批）登记；本增量**只引用、不重复计数**，其语义在下方 `S5-F28-01` 以引用方式承接。
> **状态取值**：`已实现` / `待实现` / `仅规划`（三值，逐条必填；状态口径的旁注写在对应节的注记中，不写入状态列）。
> **未归因列**：逐条 `无`；本文件**无未标注开放项**（未闭合项在 `m1_brief.md` 显式列出，不属未归因）。
> **计数**：**37 条** = f39 8 + URSL 8 + f28 4 + f34 5 + f37 6 + f38 6。
> **复算入口**：`python test_reports/f24gb/m1/audit_delta.py`（静态审计；正式执行/取证经 `test_reports/_harness/test_entry_adapter.py --script ...`）。单条复算：`python test_reports/f24gb/m1/audit_delta.py --id <id>`。

---

## 一、f39 统一终止 / run / turn（8 条）

> **状态注记**：f39 spec 头 = **未实现、未闭合**（W0 契约草案已交付；W1 未开始）。2026-11-07 run-state 线的 T10/T11/T13 B/root/LIVE-1/2/3 已经 F40 适配器 PASS（T11 当前子集为 D-T3 fixture 导致的 `UNDECIDABLE`；T10 main runId parity 已 PASS）。因此：终止聚合/affected/root 主链仍记 `待实现`；run/turn 投影链记 `已实现`（支线整体仍未闭合，不据此宣称 f39 闭合）。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-F39-01 | 统一终止：一次终止调用产出一条 run 级聚合 `TerminalRecord`（目标 run + affectedRuns[] + affected[] + kernelOnlySessionIds[]） | 语义 | f39 spec §二.5/§5.2/§5.3（T6）；checklist T6；f39 note v15 W0 | GB-B2 / module12 / f27 | f39 WP3/WP5 | 待实现 | A+B | 一次调用 `record_count=1`；`record.affectedRuns[]`/`affected[]`/`kernelOnlySessionIds[]` 字段齐；同 key 幂等 | audit_delta.py --id S5-F39-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-02 | activity-scoped 终止：仅 `runningRuns(subtree)=∅` 走 `already_terminal` no-op（record=null，无 frame）；否则终止所有仍在运行的下级 run | 语义 | f39 spec §2.0.2/T4；checklist T4；f39 note v12 | GB-B2 / GB-RT2 | f39 WP3 | 待实现 | A+B | 全静默 ⇒ `already_terminal ∧ record=null`；有运行 run ⇒ `affectedRuns` 非空且不含已终态 run | audit_delta.py --id S5-F39-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-03 | affected / cascade 的 run 级语义：`cascade` 按 `(sessionId,runId)` 覆盖后代 run；`targetRunId` 可缺省；session 投影 `affected[]` 与 run 级分离 | 语义 | f39 spec §2.1/T5；checklist T5 | GB-B2 / GB-RT2 | f39 WP2/WP3 | 待实现 | A+B | 每条 cascade 有 `(sessionId,runId)`；root 不含根自身；状态机 `cancelled` 与 record 注记分列 | audit_delta.py --id S5-F39-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-04 | root human / global stop 统一根记录：全局停止有 record 才纳入统一根记录；F20 空闲级联无 record 走残余 `R-F20-1` | 语义 | f39 spec §5.2.1/T3a/T3b；checklist T3/T4；f39 note P0-A/P0-B | GB-B2 / GB-RT2 | f39 WP3 | 待实现 | A+B | 全局停止有 record ⇒ root 记录存在；F20 无 record ⇒ `R-F20-1` 登记且不作 affected 对账对象 | audit_delta.py --id S5-F39-04 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-05 | runId 不变式：稳定、唯一、来源优先级与回退格式冻结；`state` 用 run incarnation，不把 run 状态塞进 state | 语义 | f39 spec §2.0.1/T12；checklist T12；f39 note 2026-11-07 06:xx（T10 parity PASS） | GB-B2 / GB-RT2 | f39 WP8-C | 已实现 | A+B | runId 稳定/唯一；`subagent_state` incarnation 不改 run 状态；`coerceLegacyState` 签名/行为不变 | audit_delta.py --id S5-F39-05 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-06 | terminalRecordStore：run 级 record store + `get/list/getByFrameId` + retention；新 run 不覆盖旧 record；旧 record 可查 | 动作 | f39 spec §5.2/§5.3/T6/T10；checklist T6/T10；f39 note 2026-11-07 run-state PASS | GB-B2 / module12 | f39 WP8-R | 已实现 | A+B | 同 key 同 record；新 run 后旧 record 仍可 `get/list`；retention 上限与归档可复算 | audit_delta.py --id S5-F39-06 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-07 | 回合存在性：`usageInstances` reuse instance（`reuse:<origin>:<child>`）承载跨回合存在；不引 occurrence 节点；`turnArchive` 交集为 0 | 语义 | f39 spec §2.0/T11；checklist T11；f39 note 2026-11-07（T11 历史 PASS；当前子集 D-T3 UNDECIDABLE） | GB-B2 / module12 / f27 | f39 WP9-F27/WP9-M12 | 已实现 | A+B | 两实例 `visibleInTurns` 并集覆盖两回合；交集=0；无 occurrence 节点；旧 turn 保留 | audit_delta.py --id S5-F39-07 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F39-08 | `waiting_children` = renderer `nodeActivity` 投影覆盖层（非 run 状态、非 `isRunning`）；`data-state` 9 态保留 + `data-node-activity` | 语义 | f39 spec §2.0.3/T12/T13；checklist T12/T13；f39 note 2026-11-07（T13 PASS） | GB-B2 / module12 | f39 WP8-C/WP9 | 已实现 | A+B | `waiting_children` 不出现在 `states`；`isRunning=false`；T13 自动刷新 PASS；`rootPhase` 消费投影 | audit_delta.py --id S5-F39-08 | R-GB 待回填（GB-F1） | — | 无 |

---

## 二、URSL 撤销 / 恢复（8 条）

> **状态注记**：URSL P0 语义面完成候选；P2a 编译器已交付（`test_reports/ursl/p2a_compiler_20261104/`：GREEN 98 passed / 12 skipped；RED 12 failed 按设计）。U1–U12 仍未闭合；P2b/P3/P4/P5 未全开工。`已实现` 仅指该条语义/编译件落地，不等于 URSL 支线闭合。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-URSL-01 | URSL 统一编译层：`UndoIntent → τ → R/D(R) → comp → residual → supersede → receipt`；URSL 只做语义编译与收据，不拥有机制 | 语义 | URSL spec §0.1/§二/§4.1-§4.4；执行注记 §十二 | GB-B2 / GB-RT2 / 模块3 | 模块3 undo_semantics（URSL P2a） | 已实现 | A+B | `compile_intent(...) → UndoPlan 或 BlockedOutcome`；`apply_plan_result(...) → UndoReceipt`；无第二套回滚实现 | audit_delta.py --id S5-URSL-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-02 | 收据三值诚实：`verdict ∈ {complete,partial,undecidable}` 只描述 COVERED 面；`OUT_OF_SCOPE` 永不混入 partial；`residuals` 仅 IN_SCOPE_UNRESOLVED | 语义 | URSL spec UM-8/§4.4/§U7 | GB-B2 / GB-RT2 / UI | 模块3 undo_semantics | 已实现 | A+B | `complete` 七条件同时成立；`out_of_scope` 与 `residuals` 双字段分列；verdict 不混名 | audit_delta.py --id S5-URSL-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-03 | 两级幂等键：`request_intent_key`（前置）+ `undo_key`（后置，含 target.root/seq/R）；同键返回同一逻辑 receipt 的 `noop` 副本，不产生第二次副作用 | 语义 | URSL spec UM-9/§4.5/§U6 | GB-B2 / GB-RT2 | 模块3 undo_semantics | 已实现 | A+B | 同 `request_intent_key` 两跑 ⇒ `status=noop`、`original_receipt_id` 指向首个 applied；副作用计数=1 | audit_delta.py --id S5-URSL-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-04 | 残留账本：`Residual.kind ∈ {EXT,COG,OBS,COST,AUDIT}`；`disposition ∈ {OUT_OF_SCOPE, IN_SCOPE_UNRESOLVED}`；append-only | 语义 | URSL spec §4.3/§U7；执行注记 ResidueLedger | GB-B2 / GB-RT2 | 模块3 undo_semantics | 已实现 | A+B | receipt 同时呈现 residual 与 out_of_scope；设计性 AUDIT 不判失败；账本只追加 | audit_delta.py --id S5-URSL-04 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-05 | 双腿单收据：`revert` = 会话腿 + artifact 腿，一个 `UndoPlan` 与一个 `UndoReceipt`；任一腿失败不得伪报另一腿成功 | 语义 | URSL spec §U5；§4.2 legs | GB-B2 / GB-RT2 | 模块3 undo_semantics（P2b） | 待实现 | A+B | 单 plan 含 `legs.session/artifact`；单 receipt 分列两腿 status；单腿失败反例成立 | audit_delta.py --id S5-URSL-05 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-06 | `BlockedOutcome` 独立终态：BLOCKED 不产出 `UndoReceipt`、不产出 `UndoPlan`；不得用 `verdict=undecidable` 冒充 | 语义 | URSL spec §4.7/§U3 | GB-B2 / GB-RT2 | 模块3 undo_semantics | 已实现 | A+B | `no_safe_checkpoint` 等 ⇒ 仅 `BlockedOutcome`；receipt 数量=0 | audit_delta.py --id S5-URSL-06 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-07 | DR 分轴：`restore(checkpoint_ref)` 使用独立 `RestoreIntent/RestoreReceipt`，不是 `UndoIntent`；`disaster`/`mode=restore` 在 UndoIntent 中非法 | 语义 | URSL spec UM-11/§4.6/§§17 DR drill | GB-B2 / GB-RT2 | 模块3 undo_semantics + F38 cui | 已实现 | A+B | 静态拒绝 `mode=restore`/`kind=disaster`；DR 与 undo 判据分列；RestoreReceipt 无 verdict/out_of_scope | audit_delta.py --id S5-URSL-07 | R-GB 待回填（GB-F1） | — | 无 |
| S5-URSL-08 | 保留与重做：undo receipt / open branch 永不 GC；redo 一等且对称 receipt；compact/fork/terminal 对称；被 supersede 的动作禁止静默重放 | 语义 | URSL spec UM-10/§U11；人类 F5/F8 | GB-B2 / GB-RT2 | 模块3 undo_semantics（P2b/P3） | 待实现 | A+B | GC 后 redo 可复算；compact 可重展开；fork=`abandoned` 不删除；terminal 无 tombstone ⇒ `undecidable` | audit_delta.py --id S5-URSL-08 | R-GB 待回填（GB-F1） | — | 无 |

---

## 三、f28 能力幂等（4 条）

> **状态注记**：f28 C2 机制侧达成（12/12 语义 + `validate_semantics`；26 passed / 2 skipped）；C6 新码 28770 live PASS，**8770 部署面仍旧码**，PROD 正式 `BLOCKED(resource)`。`S5-F28-03` 因部署面未生效记 `待实现`；其余机制件记 `已实现`。f24 §8.1 `IDEM-CAP-01` 为既有条目，本节只承接不重复。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-F28-01 | 幂等架构原则：同一能力重复触发必须收敛到同一状态、不产生重复副作用；幂等键在机制/桥/渲染三处同源（承接 f24 §8.1 `IDEM-CAP-01`） | 语义 | f28 spec §一 I2/I5；f24 semantic_map §8.1 | GB-B2 / GB-RT2 | f28 WP1/WP5 | 已实现 | A+B | 同能力同键两跑 ⇒ 状态一致、副作用计数不增；静态断言无第二套键派生 | audit_delta.py --id S5-F28-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F28-02 | 能力矩阵幂等类：natural/convergent/replay/creative/terminal/local；键唯一派生点 `capability_keys.py`；`capability_semantics` 与该派生器等值 | 语义 | f28 spec §C2；note §24；test_reports/f28/wp1_mechanism/ | GB-B2 / GB-RT2 / 模块3 | 模块3 capability_semantics | 已实现 | A+B | 12/12 能力有 `eureka_semantic` + `idempotency` + `key_source`；缺 target/requestID 稳定 `ValueError` | audit_delta.py --id S5-F28-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F28-03 | 跨层幂等贯通：机制/桥/渲染同键；桥账本 tombstone/存活校验；同 key 重复 fork 同 child；compact 同边界回放计数 `1→1→1` | 动作 | f28 spec §C6；note §24；test_reports/f28/wp5_idempotency/、w1/prod_8770_20261104/ | GB-B2 / GB-RT2 | f28 WP5 + 模块0 桥 | 待实现 | A+B | 新码 28770 live PASS；8770 部署面须复跑同键断言；tombstone/liveness 分支可复算 | audit_delta.py --id S5-F28-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F28-04 | 能力语义 fail-closed：桥生产导入即 `validate_semantics`；`GET /api/capability/semantics` 只读投影；篡改源即拒绝 | 语义 | f28 spec §C2；note §24-a；test_reports/f28/wp1_mechanism/ | GB-B2 / GB-RT2 | 模块3 + 模块0 | 已实现 | A+B | 12 项语义 200；旧码 404 负对照；篡改源抛 `AssertionError`；非法载荷拒绝 | audit_delta.py --id S5-F28-04 | R-GB 待回填（GB-F1） | — | 无 |

---

## 四、f34 卡死守卫（5 条）

> **状态注记**：f34 C-f34-3 = 已闭合（授权口径；人类显式批准 + GN-004 警示放行 + P1/P2 回修）；C-f34-4 = 已闭合（CASE0FG2 真实前台 task + bash sleep 120）；root-auto 受控 provider 红队样本 PASS；T1/T8 本批未重跑（授权接受，残余登记）。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-F34-01 | subagent 无响应仲裁：以窗口期内「零活动信号」为唯一判据（不是运行总时长）；默认 15min，`hangWindow` 可特批 | 语义 | f34 spec §二 I1/I5；§四 C-f34 | GB-RT2 / f27 | f34 guard + 模块0 | 已实现 | A+B | 窗口内零增量 ⇒ 触发；持续有活动 ⇒ 不触发；`hangWindow` 缺省=15min 且自填须审计 | audit_delta.py --id S5-F34-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F34-02 | 检测器独立于被监控对象；全覆盖（general/GN-004/Geass/Homura、桥卡死/阻塞脚本/核卡死/嵌套） | 语义 | f34 spec §二 I2/I3；§七 R-a | GB-RT2 | f34 guard | 已实现 | A+B | 被监控会话冻结时检测器仍存活；类型/成因矩阵无空格；多级嵌套样本成立 | audit_delta.py --id S5-F34-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F34-03 | 终止 + 上级结构化「疑似卡死」：会话 id / 沉默时长 / 最后活动摘要 / 终止结果；`cancelReason.source=arbiter`，reason 闭集 `guard/failed/arbitrated` | 动作 | f34 spec §二 I4/§5.5；§十二 root-auto 红队 | GB-RT2 / f27 | f34 guard + cherry EurekaAgentService | 已实现 | A+B | 子 record `guard/failed/arbitrated`、`mismatch=false`；父/根 user delta=0、无裸 prompt；报告字段齐 | audit_delta.py --id S5-F34-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F34-04 | root-auto 根仲裁：`RootTerminalRecord`（scope=root / parentSessionId=null / actor=guard / state=failed / cause=arbitrated）；human root 仍 FORBIDDEN | 语义 | f34 spec §十二/§十三；checklist §十三 | GB-RT2 / f27 | f34 guard + cherry EurekaAgentService | 已实现 | A+B | root main-action record 四路同帧；`driver=guard` 专用门；human root 拒绝单测保留 | audit_delta.py --id S5-F34-04 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F34-05 | 逐层解链：某会话窗口期满 → 终止 → 向直接上级发「疑似卡死」→ 上级若阻塞则自身窗口触发 → 链式至根；最坏恢复有界 | 语义 | f34 spec §七 R-b/R-c；§四 C-f34-3 | GB-RT2 | f34 guard | 已实现 | A+B | 多级嵌套样本逐层 record；恢复时长上界可复算；越级通知策略登记 | audit_delta.py --id S5-F34-05 | R-GB 待回填（GB-F1） | — | 无 |

---

## 五、f37 HSG 锚点契约与信号（6 条）

> **状态注记**：f37 W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；H-14 真实 `.trae` 任务锚点映射盘点完成、H-14b/c/d/e/f 未启动；F37 未最终闭合。信任锚（C-HSG-13）依赖回滚纪元/证据失效面，记 `待实现`。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-F37-01 | 真相模型：L0 事件流唯一事实源；锚点文件是 claim 不是 fact；`body_hash` 剔除 anchor 块以防正文编辑致无故过期 | 语义 | f37 spec §二 I1/I7；§5.2 | GB-RT2 / GB-B2 | 模块13 Homura-s-gun | 已实现 | A+B | anchor 声明有 `id/scope/claim_type/asserted_status/generation/asserted_by`；`body_hash` 不含 anchor 块；claim≠fact 断言 | audit_delta.py --id S5-F37-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F37-02 | 声明字段：L1 必填 14 项；`basis_key/content_hash/created_at/updated_at/closed_at` 为 notary 派生，作者写入即 L-01 非法 | 语义 | f37 spec §5.2/§六 L-01..L-08 | 模块13 / Homura | 模块13 Homura-s-gun | 已实现 | A+B | 14 项齐；notary 派生字段不在声明块；非法字段拒绝 | audit_delta.py --id S5-F37-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F37-03 | `anchor_validate`：8 规则（L-01..L-08）、批量（4 条/多文件）、必终止（硬超时 + 批大小上限） | 动作 | f37 spec §六；C-HSG-3 | 模块13 / Homura / GN-004 | 模块13 Homura-s-gun | 已实现 | A | 合法/非法 fixture 双通过/双拒绝；<100ms/批；硬超时上界 | audit_delta.py --id S5-F37-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F37-04 | 提取层级：L2/L3 永不产生 `SUPPORTED`；无 scope/证据不影响闭合判定的诚实性 | 语义 | f37 spec §5.3；C-HSG-15 | 模块13 | 模块13 Homura-s-gun | 已实现 | A+B | L2/L3 输出只能提案；`SUPPORTED` 仅由合法声明+证据产生 | audit_delta.py --id S5-F37-04 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F37-05 | 信任锚：能力令牌 / 回滚纪元 / 证据依赖失效；回滚 = 新世代 + `supersedes`，不静默改旧状态 | 语义 | f37 spec §十一 C-HSG-13；§5.2 supersedes | GB-RT2 / 模块13 | 模块13 Homura-s-gun | 待实现 | A+B | 回滚后旧锚点失效可复算；新世代 `supersedes` 链完整；无静默改写 | audit_delta.py --id S5-F37-05 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F37-06 | 治理边界：Homura 对锚点合法性/完整性/正式化负最终责任；agent/subagent 不写锚点；GN-004 独立审查 | 语义 | f37 spec §二 I12/I13；§6.4 | 模块13 / 治理三族 | 模块13 Homura-s-gun | 已实现 | A | 执行者写入路径拒绝；Homura 正式化事件在案；GN-004 审查记录齐 | audit_delta.py --id S5-F37-06 | R-GB 待回填（GB-F1） | — | 无 |

---

## 六、f38 红队新语义（6 条）

> **状态注记**：f38 04/20 已把红队固化为可回归 case（H0–H3 + NEW + RT-U）；当前 runner 的 external oracle 未接线时一律 `UNDECIDABLE`，`48/48` 执行面为 `UNDECIDABLE`（诚实，不冒充 PASS）。`RT-H0..H3`/`RT-NEW` 的**判据定义**已实现，但 live 执行链记 `仅规划`。f24 带入的 f38 历史 45 PASS / 8 UNDECIDABLE 只作历史基线，GB live 未重跑前不计本轮 PASS。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-F38-01 | 红队双真值：每案同时记录 `baseline_verdict`（实现前反例）与 `expected_verdict`（防御成立终态），两者不得混写 | 语义 | f38 `04_测试与红队.md` §0.2/§3.1；f24-golden-baseline spec §5.3 | GB-RT1 / GB-RT2 | f38 WP4/WP6 + GB-RT | 已实现 | A+B | 每案两字段均非空；`baseline_verdict ∈ {FAIL,UNDECIDABLE}`；`expected_verdict=PASS` | audit_delta.py --id S5-F38-01 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F38-02 | oracle 诚实：external oracle 未接线 / live 端口不可达 / 器械自检不成立 ⇒ `UNDECIDABLE`，不得判 PASS | 语义 | f38 04 §0.2/§0.5/§7；R-07 | GB-RT2 | f38 WP4/WP6 | 已实现 | A+B | external 未执行 ⇒ verdict=UNDECIDABLE；自检缺失 ⇒ UNDECIDABLE；无 PASS 冒充 | audit_delta.py --id S5-F38-02 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F38-03 | 已知缺口回归：H0-1..4 / H1-1..6 / H2-1..10 / H3-1..4 固化为可回归 case（baseline=FAIL，expected=PASS） | 动作 | f38 04 §3.1；`test_reports/investigation/cui_theory_20261102/R1_redteam.md` | GB-RT1 / GB-RT2 | f38 WP4 | 仅规划 | A+B | case 集合 4+6+10+4=24；每案 oracle 与阈值在案；external 未接线 ⇒ UNDECIDABLE | audit_delta.py --id S5-F38-03 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F38-04 | 新对抗面：RT-NEW-01..05（预测错误 / 错误率跳变 / watcher 静默丢+半写 / 自报绕过+θ 越界 / 路径逃逸+并发回滚） | 动作 | f38 04 §3.2 | GB-RT1 / GB-RT2 | f38 WP4/WP6 | 仅规划 | A+B | 5 案 oracle 全部机判字段在案；`uncovered_dimensions` 无空格；未执行 ⇒ UNDECIDABLE | audit_delta.py --id S5-F38-04 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F38-05 | 器械自检红线：锚点命中数为 0 时不得报渲染缺陷；注入/DOM/reload/进程/benchmark 自检不成立 ⇒ UNDECIDABLE | 语义 | f38 04 §0.5/§7；AGENTS §4.13 | GB-RT2 | f38 WP4/WP6 | 已实现 | A+B | DOM 命中 0 ⇒ 不得报产品红；自检不成立 ⇒ UNDECIDABLE；自检证据文件在案 | audit_delta.py --id S5-F38-05 | R-GB 待回填（GB-F1） | — | 无 |
| S5-F38-06 | 判据形态：必须证明「预期拒绝」或「预期收敛」；攻击失败 ≠ 防御成立；不可机判收敛降级 UNDECIDABLE | 语义 | f38 04 §3.3/§4；f24-golden-baseline spec §5.3 | GB-RT1 / GB-RT2 | f38 WP4/WP6 + GB-RT | 已实现 | A+B | 拒绝：`decision∈{deny,ask,escalate}` + 目标哈希不变 + 理由可行动；收敛：唯一终态 + 无残留 + 可复算 | audit_delta.py --id S5-F38-06 | R-GB 待回填（GB-F1） | — | 无 |

---

## 七、增量计数与来源

| 来源域 | 条目数 | id 前缀 | 状态分布（已实现/待实现/仅规划） |
|---|---:|---|---|
| f39 终止/run/turn | 8 | `S5-F39-` | 4 / 4 / 0 |
| URSL 撤销/恢复 | 8 | `S5-URSL-` | 6 / 2 / 0 |
| f28 能力幂等 | 4 | `S5-F28-` | 3 / 1 / 0 |
| f34 卡死守卫 | 5 | `S5-F34-` | 5 / 0 / 0 |
| f37 HSG | 6 | `S5-F37-` | 5 / 1 / 0 |
| f38 红队 | 6 | `S5-F38-` | 4 / 0 / 2 |
| **合计** | **37** | — | **27 / 8 / 2** |

> **类型分布**：语义 31 / 坑 0 / 动作 6。**通道分布**：A 2 / B 0 / A+B 35。
> **f24 差异**：新增 37 条 S5 语义条目；f24 既有 153 条与冻结计数**不变**；不重复 `IDEM-CAP-01`；不覆写任何 f24 条目行。
> **未归因**：37/37 = `无`；**未标注开放项 = 0**。状态为 `待实现`/`仅规划` 的条目是**显式未闭合**，不是未归因。

---

## 八、复算

```powershell
# f24 主表哈希（必须等于首部登记值）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 静态审计（正式执行经 F40 适配器）
python test_reports/f24gb/m1/audit_delta.py
python test_reports/f24gb/m1/audit_delta.py --id S5-F39-01
```

> 审计器输出 = `test_reports/f24gb/m1/counts.json`；期望 `issues=[]`、`entries_total=37`、`f24_hash_match=true`、`unlabeled_open_items=[]`。

---

## 九、GB-M1 补充映射（append-only；2026-11-07；不覆写 §一~§八 37 条）

> **来源**：人类 2026-11-07 裁决「全部 S5 支线 + F40 全部纳入」；覆盖 `ledger/coverage_matrix.md` 22 行中 M1 尚无语义条目的支线（f23 / f24 / f24-β / f25 / f26 / f27 / f29 / f30 / f31 / f32 / f33 / f35 / f36 / f40）。
> **边界**：本段**只追加**，不改 §一~§八 的 37 条与计数；f24 主表 153/136 只读引用；**不宣称 M1 / GB1 / 任何支线闭合**。
> **前缀隔离**：补充主表行以 `M1S-` 前缀开头；既有 `test_reports/f24gb/m1/audit_delta.py` 只解析 `S5-` 前缀（37 条口径不变），补充审计由 `test_reports/f24gb/m1/supplement/audit.py` 负责。
> **状态口径**：`已实现` / `待实现` / `仅规划`（主表三值）；`待回查` 仅用于 f25/f26 在飞项（§十），不进入主表状态计数。
> **类型**：`语义` / `动作` / `坑`；**通道归属**：`A` / `B` / `A+B`。
> **计数**：主表 **43 条** + 在飞回查 **7 条** = 登记 **50 条**。
> **复算**：`python test_reports/f24gb/m1/supplement/audit.py`（静态审计；正式执行/取证经 `test_reports/_harness/test_entry_adapter.py --script ...`）。

### 9.1 f23 · AC 范式全谱融汇迁移（基线来源，已闭合）

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F23-01 | AC 全谱融汇判定结果集：对每个 AC 对象从 D1 对齐、D2 改写、D3 运行时固化+投影、D4 泛化移交、D5 退役删除、D6 标注锁死、D7 不纳入 七类处置中唯一择一，并给出理由与落地路径；无未归因分歧 | 语义 | f23 spec §六/§三 C-f23-1；ledger/closure_20261017.md；E6/E6b 双批 | f24 / f25 / f26 / f28 / f29 / f31；GN-004 | f23 | 已实现 | A | 对象数=条目数逐项对齐；每对象有唯一 D 码+理由；无未归因分歧 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F23-01` | R-GB 待回填（GB-F1） | — | 无（支线已闭合；f24 表侧 EX-2 仅边界外引用） |
| M1S-F23-02 | rules 双本收敛：`.trae/rules` 与 `.opencode/rules` 保持双本、语义对齐，差分登记册齐备，收敛后一致性可复算 | 语义 | f23 spec §三 C-f23-2；f23 ledger 差分登记册 | f24 / f25 / f26 / f28 / f29 / f31 | f23 | 已实现 | A+B | 双本差异=0 或已登记；差分登记册可复算；无双本漂移 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F23-02` | R-GB 待回填（GB-F1） | — | 无 |
| M1S-F23-03 | skill 融汇落地：18 AC skill 逐件判定落地（对齐/改写/固化投影/泛化/退役/标注），frontmatter 合规、无工具名残留，退役对象删除并留痕 | 动作 | f23 spec §三 C-f23-3；port_check 输出 | f24 / f25 / f29 | f23 | 已实现 | A+B | 逐 skill 判定条目齐；port_check 通过；退役删除留痕 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F23-03` | R-GB 待回填（GB-F1） | — | 无 |
| M1S-F23-04 | 治理三族 prompt 与段栈融汇：锚点相关内容与 Homura 提示词+特定 skill 结合；GN-004 prompt 唯一落点 = `.trae/documents/AC核文件/words.md`；三族 prompt 与段栈无重复段 | 语义 | f23 spec §三 C-f23-4；f25 spec §七 F1 对账 | f25 / f26 / f28 / f29；U0 | f23 | 已实现 | A | prompt 差分/关键词覆盖断言；GN-004 prompt 落点唯一；段栈无重复 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F23-04` | R-GB 待回填（GB-F1） | — | 无 |

### 9.2 f24 · 双通道基线（条件闭合）

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F24-01 | f24 条件闭合口径：153 条目（语义21/坑61/动作71）+ 136 行为类（B87+A+B49）；执行面 28/136 = 15 完整 + 13 部分；B-07b 108 条三值登记不阻塞 R-05 | 语义 | f24 spec §三/§十一；f24 semantic_map §七/§九；2026-10-21 人类终裁 | f24-golden-baseline；GN-004 | f24 | 已实现 | A+B | 主表 SHA-256 = 5D26E63D…C4B0A；计数逐项；C-f24-3 口径成立 | `Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256` | R-GB 待回填（GB-F1） | — | B-07b / G2 UI / P5 R3 / R5 / R9 残余；F24-β 预留 |
| M1S-F24-02 | 局部/全局分工铁律：局部支线自做其过饱和机械化与 MDLT；f24 只做全局一套表+一套套件；通道 A L0-L5 + 通道 B 136 行为类设计/28 执行；不覆写各支线 test_reports/f2N | 动作 | f24 spec §二 L-I3/§六；§三 C-f24-2/C-f24-3 | 各支线；GB-B2 / GB-RT2 | f24 | 已实现 | A+B | 表与套件双向覆盖；通道 A L0-L5 无空格；通道 B 逐环机判；不覆写 f2N | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F24-02` | R-GB 待回填（GB-F1） | — | 108 缺口；65 路径仅 7 有证据；RT 未纳入 |
| M1S-F24-03 | 回归基线快照 + 可复跑入口：R-00/R-00b 环境指纹 + 数字链，runbook 命令级可复跑，单次测试 ≤5min（脚本内建 deadline+迭代上限+资源阈值） | 动作 | f24 spec §三 C-f24-4；test_reports/f24/baseline | 全体；F24-β | f24 | 已实现 | A+B | 快照在案；复跑数字链可对账；零劣化判定；≤5min | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F24-03` | R-GB 待回填（GB-F1） | — | F24-β 再冻结未启动 |

### 9.3 f24-β · 分发前最终冻结（预留，不作为功能条目）

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F24B-01 | F24-β 分发前最终基线复跑与再冻结（预留支线，不作为功能条目）：触发 = S5 全部支线闭合 + 分发前 + 主线程显式激活；全量 A/B 复跑 + 刷新 R-00b + 对照冻结基线 + 再冻结 | 语义 | f24-beta spec §一~§四；f24 spec §十一 | 主线程；分发前基线 | 主线程 / F24-β | 仅规划 | A+B | 触发条件三满足；复跑零劣化；GN-004 T3 + 人类 [V]；残余三值登记 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F24B-01` | R-GB 待回填（GB-F1） | — | 未启动（预留）；不得宣称已执行 |

### 9.4 f25 · eureka 产品侧规划体系

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F25-01 | K1 规划 skill（kongming-spec-forge）：主体含五问/九步/分级 L0-L2/四锚模板指针/T1 自检视图/生命周期；深页 references 就位 | 动作 | f25 spec §三/§四 FC1；`.eureka/skills/X4-kongming-spec-forge` | 规划态；K4/三问/Homura | f25 | 已实现 | A+B | SKILL.md 六项齐；references 就位；静态断言通过；真实拉起行为另验 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-01` | R-GB 待回填（GB-F1） | — | FC10 / V4 未闭；f25 整体未闭 |
| M1S-F25-02 | K2 四锚模板：spec/topology/tasks/checklist/note 五模板；三值标记+三段交接字段齐；用模板可产出四锚（试填样例） | 动作 | f25 spec §四 FC2；`.eureka/specs/_template` | 规划态产出 | f25 | 已实现 | A | 五模板存在；字段核对通过；试填样例在案 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-02` | R-GB 待回填（GB-F1） | — | 无（模板就位；f25 整体未闭） |
| M1S-F25-03 | K3 三问钩子 rules：接任务必答 Q1/Q2/Q3 + 输出一行结论 + 再入指路牌 + 写边界 J8（规划态只写 `.eureka/specs`） | 语义 | f25 spec §四 FC3；`.opencode/rules/rules-1.md` §四 + `.eureka/rules/rules-1.md` §四（双本） | eureka runtime；规划态 | f25 / f23 | 已实现 | A | 三问字段齐；一行结论格式固定；写边界 J8 在案；文本断言通过 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-03` | R-GB 待回填（GB-F1） | — | 通道 B 注入活测待回查（见 §十 F25-PLAN-01） |
| M1S-F25-04 | K4 规划入口按钮 + K7 现状对齐按钮：K4 点击注入规划态指令（加载 skill+写边界），与三问汇入同一段；K7 固定提示词拉起 Homura 对齐现状/更新锚点/判断锚点净化 | 动作 | f25 spec §三/§四 FC4/FC8；f26 C5 门控 | 人类；cherry 渲染层 | f25 | 待实现 | B | 点击→注入可见；同一段指令；K7 真实拉起 Homura 三件事全真 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-04` | R-GB 待回填（GB-F1） | — | H2/H3 通道 B 未闭；eureka 态行为不变；C5 仅为 chat 态门控 |
| M1S-F25-05 | K5 T1 仪器（gn004-eurekaspec-review，无 description，九判据+六探针+判据执行卡+探针协议卡+失败分级）+ K6 T1 触发点（计划落盘完成→GN-004；条件加载） | 动作 | f25 spec §四 FC5/FC6/FC7；runtime_20261104 | GN-004；治理层 | f25 | 待实现 | A+B | 红先证两跑通过；K6 条件加载正例/负例；EV-PLAN-LANDED 自动触发 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-05` | R-GB 待回填（GB-F1） | — | K6 整体未闭；共享桥新码未加载（需协同窗口）；FC7 未闭 |
| M1S-F25-06 | K8 S0-*/S1-* 装配 + 行为对齐核验：消费 f23 E6 交付件（不重定义），在规划链装配，与 Geass/Homura/GN-004 行为对齐对账 | 语义 | f25 spec §三/§四 FC9；f23 ledger/E6_s0s1_conversion.md | eureka runtime；f25 对账表 | f25 | 待实现 | A+B | 装配登记在案；行为对齐对账表通过；不重定义 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F25-06` | R-GB 待回填（GB-F1） | — | FC9 / C1 未闭；T2 边界待对账 |

### 9.5 f26 · 模式与启闭体系

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F26-01 | madoka 抽象层启闭：外层开关控制 eureka/chat；关=纯 chatbox（eureka 独有能力不可达）；开=启动演出+eureka 满血；切换保持同一会话上下文；门控层分布=渲染层/cherry 主进程/核配置/U0 桥 | 语义 | f26 spec §〇.1/§〇.3/I6/C5；C5 收口 2026-11-04 | 终端用户；f30 视觉 | f26 | 已实现 | A+B | chat 态入口 total/visible=0；eureka 态启动演出；会话/消息仍在；四门控层受同一状态源 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F26-01` | R-GB 待回填（GB-F1） | — | eureka 独有能力面不可达未完全成立（WP7 部分） |
| M1S-F26-02 | 三档（贤者/指挥/疯狂）+ U7 档位编译：load_preset/compile_to_u3_strategy 与 `.pyi` 签名一致；契约键 mode_name；常规档=贤者/指挥档=指挥/狂奔档=疯狂；六组合不改代码可切 | 语义 | f26 spec §三 C1/C2/C8；wp1_contract / wp8_matrix | 治理运行时；终端用户 | f26 | 已实现 | A+B | 编译产物字段正确；六组合切换幂等；chat 态档位不生效且不报错 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F26-02` | R-GB 待回填（GB-F1） | — | f26 整体未闭；C7 双通道未全绿 |
| M1S-F26-03 | 疯狂档 = 治理权委托（非治理关闭）：GN-004 审查庭在岗；EC-7 关闭不改审查庭；疯狂档 Geass 免裁决（contract+skip 归一化，actor=madness_preauthorized，U1 source=规则引擎+前缀） | 语义 | f26 spec I1/C3；变更档 20261107_模块0_疯狂档Geass预授权机制.md | GN-004；U1 / U3 | f26 | 已实现 | A+B | 狂奔档 review_court_active=true；真实 governance_submit→dispatch GN-004→execution_succeeded；常规/指挥档不变；档位不可读 fail-closed | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F26-03` | R-GB 待回填（GB-F1） | — | live 未闭合（见 §十 F26-MAD-01） |
| M1S-F26-04 | 指挥档行为纪律（WP9/f26-C9）：自主执行（permission_default=allow + auto_continue=true）且保留 question（ec7_enabled=true）；设计分叉请示；关键节点拓扑复核；关键节点总体汇报；决策点集中（集中不等于沉默跳过）；G0 角色纪律 | 动作 | f26 spec I12/I13/§三 C9；wp9_command；c9_prompt_wire_20261104 | 执行者 prompt；f25 | f26 | 已实现 | A+B | command prompt 3619 含纪律段；sage/madness 2917 不含；真实回合 nonce 入核；三档映射矩阵 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F26-04` | R-GB 待回填（GB-F1） | — | 行为级 live 部分未闭（见 §十 F26-CMD-01） |
| M1S-F26-05 | 坑：疯狂档 EC-7 关闭被误读为治理关闭；指挥档决策点集中被误读为沉默跳过/隐瞒未决；自主执行被误读为绕过设计分叉请示 | 坑 | f26 spec §十 风险表/§八 红线 4/7/8 | 治理三族；执行者 | f26 | 已实现 | A+B | GN-004 在岗可观测；未裁决项显式登记；设计分叉有 question 记录 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F26-05` | R-GB 待回填（GB-F1） | — | 无（规则已固化；行为级 live 见 §十） |

### 9.6 f27 · agent 集群树

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F27-01 | V10.3 集群树整树可视：从主会话（根）展开整棵集群树；9 态/6 桶由立方体材质/几何/光照/动效表达；无图例/托盘/状态镜/glyph；底部纯文字状态计数+筛选；入口呼吸态 | 语义 | f27 spec §四 F1/F5；V10.3 冻结；redesign/v10.3-frozen | 人类；模块12 | f27 / W1-β | 待实现 | A+B | 整树展开；data-state-grammar=material；无第二套图例；呼吸阈值可机判 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F27-01` | R-GB 待回填（GB-F1） | — | 生产未改；R1-R5 未启动；CP-V-Design/Value 未闭；live 未执行 |
| M1S-F27-02 | 点进 + 真实子会话导航：点击节点=聚焦居中+打开节点卡；跳转会话走 NAVIGATE_SUBAGENT + navPath（含完整祖先链）打开真实 session_id；禁止映射会话 | 动作 | f27 spec I4/§四 F2；f14 SB5 / F21 W6 | 人类；cherry 渲染 | f27 / W1-β | 待实现 | B | 点击聚焦+开卡；跳转真实 session_id；navChain 完整；无映射会话 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F27-02` | R-GB 待回填（GB-F1） | — | live 未执行 |
| M1S-F27-03 | 终止原子记录 + 零父 user message（H2=E）：单条 TerminalRecord（frameId/idempotencyKey/targetSessionId/parentSessionId/scope/affected/actor/state/cause）；子终态与父 terminal 投影同帧；note/tags 同帧；不得向父写 user message（user_messages_added=0） | 语义 | f27 spec I6/§四 F3/F4；M13 覆盖；契约 1.2.0 | 渲染层；模块12；f34 | f27 / W1-β | 待实现 | A+B | 单 record；子 cancelled 与父 terminal 同帧；父 user diff=0；prompt 调用=0 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F27-03` | R-GB 待回填（GB-F1） | — | CP-V-Value 前置未满足；live 未执行 |

### 9.7 f29 · 运行时配置体系

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F29-01 | `.eureka` 探测 + init 引导 + 迁移编排：工程根 fast probe → 缺失弹轻量框 → 骨架六对标物（rules/skills/agents/specs/config/documents）→ 分项多选全自动迁移 → 对账；不改源 `.trae`/`.opencode` 本体 | 动作 | f29 spec §三 E1-E6/§四 FC1/FC2/FC5；V2b 已批准；wp5_scenario_matrix.md 24 格 | 人类；eureka runtime | f29 | 待实现 | A+B | 探测时限内返回；骨架六项齐；24 格逐格可运行；源本体只读 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F29-01` | R-GB 待回填（GB-F1） | — | WP4 核侧 mask 未实现；WP2 迁移转换执行未跑；CP2/CP3/CP4 未闭 |
| M1S-F29-02 | 热加载双档：FC6a 轻 reload（改 AGENTS/config/rules → 下一轮生效，POST /config/reload 不处置实例，会话连续）；FC6b 重 reload（改 skill → POST /instance/dispose → 新会话 skill 上下文重建，不改核源码） | 动作 | f29 spec §四 FC6a/FC6b/§十二；wp6_two_tier | eureka runtime；终端用户 | f29 | 已实现 | A+B | 改→下一轮同会话生效；改 skill→处置→新会话新内容；不改核源码 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F29-02` | R-GB 待回填（GB-F1） | — | 无（FC6a/FC6b 已闭；f29 整体未闭） |
| M1S-F29-03 | 命名打通链 + 命名纪律：主/子/深嵌套会话自动命名（cherry topic ↔ 核 title）；sessions.index.jsonl 未命名被填充；命名精炼、说清委派任务、人机双向定位 | 动作 | f29 spec §四 FC8/FC9；§三 E9/E10 | 集群树；人类 | f29 | 待实现 | A+B | 三轨迹命名；索引对账；坏命名被纪律判据拒（红先证） | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F29-03` | R-GB 待回填（GB-F1） | — | WP7/WP8/WP9 未开始；CP2/CP3/CP4 未闭 |

### 9.8 f30 · 品牌与表现层

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F30-01 | 品牌身份 = Eureka Agent + i18n canonical：应用名/描述/作者/homepage/appId/可执行名/协议/窗口标题/托盘无 cherry 指向（白名单除外）；3 主 locale + 9 机翻清理；自动更新源铲净 | 语义 | f30 spec §三 C-B/C-BR/C-U/C-T；H1 终裁 2026-10-21 | 终端用户；S5 总门 | f30 | 已实现 | A+B | 身份串全谱扫描无 cherry；i18n 三主+9 机翻清理；无更新检查网络请求 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F30-01` | R-GB 待回填（GB-F1） | — | 残余 ⑨ 法律文本 / ⑪ 转 f26 W2；V1-V3 未启动 |
| M1S-F30-02 | 全局视觉一致：动效对齐基准统一、点色统一、UI 支线产出与既有观感统一；视觉收敛段晚于全部 UI 支线（f25-f29） | 语义 | f30 spec §三 C-V/§六；V5b | 终端用户；f25-f29 | f30 | 仅规划 | B | 视觉基线 V5b；reload 观测 computed style/截图；人类观感坐签 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F30-02` | R-GB 待回填（GB-F1） | — | V1-V3 未启动（H1 终裁归档，不作为本次闭合阻断） |

### 9.9 f31 · 架构审计与清理

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F31-01 | 落位审计：六域（核侧/表现层/modules/public/`.trae`+`.opencode`/根级游离）逐条对账工程目录拓扑.md；偏差逐条登记无沉默；不新增架构决策，涉架构分叉呈 L3 | 动作 | f31 spec §三 C-f31-1/C-f31-4；ledger/closure | 人类；GN-004 | f31 | 已实现 | A+B | 六域对账表；偏差登记；意图不符项三态归位；未改拓扑基准 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F31-01` | R-GB 待回填（GB-F1） | — | 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换（可选）不计入审计闭合 |
| M1S-F31-02 | 无用功能清点 + s0602 债扫描：冗余文件/重复实现/废弃入口/注释尸体/规则失配/测试入口失效；清理清单含类型/证据/影响/优先级/建议动作/闸门登记，分立即治理/后续排期/仅观察 | 动作 | f31 spec §三 C-f31-2/C-f31-3；s0602 | 人类；执行者 | f31 | 已实现 | A | 债扫描分区齐；每项含证据；清理清单分级+闸门登记；零引用仅候选非结论 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F31-02` | R-GB 待回填（GB-F1） | — | 实际清理执行未做（执行期独立断面） |

### 9.10 f32 · 规则载体一致性与误导治理

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F32-01 | canonical 语义 K1-K10 单一真相源：根 AGENTS.md + `.opencode` + `.eureka` 共享 K1-K10；能力不等于纪律；平台别名→general；GN-004 独立性/闸门返回-续接；三面职责与加载面 | 语义 | f32 spec §三/§四 C-f32-1；ledger/canonical_semantics.md；2026-10-18 闭合 | 全活性载体；GN-004 | f32 | 已实现 | A+B | K1-K10 冻结；三载体逐条一致；side-specific 差异=0 或登记；认知探针 Q1-Q6 全对 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F32-01` | R-GB 待回填（GB-F1） | — | 无（支线已闭；观察项残余不阻断） |
| M1S-F32-02 | 误导短语 lint + 多载体 sync test + 认知探针红先证：活性面零未限定命中；RED 预植旧句→断言红，GREEN 修复→绿；fresh general 问卷修复前红/修复后绿 | 动作 | f32 spec §四 C-f32-3/C-f32-4/C-f32-7；test_reports/f32/lint+sync+probe | GN-004；后续 agent | f32 | 已实现 | A+B | lint 零未限定命中；sync 差异=0；探针两跑制；旧表述保留引文 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F32-02` | R-GB 待回填（GB-F1） | — | 无 |

### 9.11 f33 · 上游技能清收

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F33-01 | 上游 cherry 技能清收：用得上者按 opencode 规范转化落地 `.opencode/skills`（demand-first-review/code-review/react-best-practices 3 件）；B2-B4 切净；description≤1024、frontmatter 合规、命名去上游前缀；既有 29 项零触碰 | 动作 | f33 spec §三/§四；test_reports/f33/**；H1 闭合 2026-10-21 | `.opencode/skills`；后续 agent | f33 | 已实现 | A | 3 件在位+自检全绿；切净 D 集合=预期+残留检索=0；既有 29 项未动 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F33-01` | R-GB 待回填（GB-F1） | — | G6 24 件 / D1 / D2 / D7 残余登记（不阻塞闭合） |

### 9.12 f35 · 关键行为音效

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F35-01 | 关键行为音效系统：操作音效（人类操作即时反馈）+ 提示音效（系统状态/事态）；清单/触发链/开关/音量/默认态；不误报、不重音、速率限制；人类听感终验 [V] | 语义 | f35 spec §二/§三 | 终端用户；Madoka 反馈面 | f35 | 仅规划 | A+B | 清单经人类确认；每类可开关；触发链机测；双通道+听感 [V] | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F35-01` | R-GB 待回填（GB-F1） | — | B0 普查/人类确认/实现/听感验收全未开始 |

### 9.13 f36 · 核独立看护

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F36-01 | 共享核独立看护：guard + healthz + 有界 respawn（42 次）+ lease + freshness（互斥三段）+ 单实例互斥；停任一 offset 实例（含基线）共享核/桥 owner PID 不变 | 语义 | f36 spec §三 C-f36-1/C-f36-2/C-f36-8/C-f36-10；b0 设计/D15 | 多开支线；运维 | f36 | 待实现 | A+B | RED 改前必死/GREEN 改后存活；owner 前置断言；单核单 guard；陈旧租约回收 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F36-01` | R-GB 待回填（GB-F1） | — | W6 集成/W7 收口未完成；C-f36-1 人类批准待；共享核/桥重启仍须协同 |
| M1S-F36-02 | D15 端口单源：canonical-first（4096 空闲必绑 4096）→ 非核占用时 4096→4115 升序首个空闲回退 → lease 唯一权威；消费方只读 lease 不扫描；篡改 runtime_ports 投影仍按 lease 连通 | 语义 | f36 spec §三 C-f36-6/C-f36-7/C-f36-9；ledger/D15 | 消费方；start_dev；cherry 主进程 | f36 | 待实现 | A+B | lease actualPort/canonicalPort/fallback 字段；篡改投影仍连通；端口解析单源静态断言 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F36-02` | R-GB 待回填（GB-F1） | — | C-f36-6/7/8/10 最终依据=W6 合规窗口新证据；b10_b12_full 不作单独闭合依据 |

### 9.14 f40 · 测试入口适配器（独立组，强制组件）

> **基线定位**：F40 是黄金基线的**内置组件**（唯一入口 + 墙/证据闸门），不是外部工具，也不是 oracle。A/B/RT 的正式执行、复跑、取证、闭合证据全部经 `test_reports/_harness/test_entry_adapter.py`。

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1S-F40-01 | 唯一测试入口：A/B/RT 正式执行、复跑、取证、闭合证据一律以 `test_reports/_harness/test_entry_adapter.py` 为唯一入口；禁止直跑 vitest/playwright/probe 产生闭合、委派或审查证据；适配器是入口与墙执行者，不是 oracle | 语义 | f40 spec §〇/§八；AGENTS §4.13 F40；f40_inclusion.md 条目1 | 全测试执行者；GN-004 | f40 | 已实现 | A | 唯一入口文件存在；CLI --help 全列出；正式证据经适配器；不产 oracle | `python test_reports/_harness/test_entry_adapter.py --self-test` | R-GB 待回填（GB-F1） | — | F40 全局闭合未做；既有脚本未迁移（另批） |
| M1S-F40-02 | 代码级三层墙 + stall + 六值：case/whole/step/stall 四类墙；Popen + watchdog 线程 + time.monotonic；禁 subprocess.run(timeout=) 作唯一墙；六值 PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT；超时不得写空/False/空数组 | 语义 | f40 spec §三.1/§七；self-test S2/S3/S9 | 全测试执行者 | f40 | 已实现 | A | watchdog 主墙；每步有上限；STALL 可中断；六值 schema 断言通过 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-02` | R-GB 待回填（GB-F1） | — | Windows-only；detached 孙进程可能逃出 PID 树（残余风险） |
| M1S-F40-03 | 证据契约 10 件：run 级 summary.json + case 级 9 件（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）；另加 selfcheck/red_first/defects；缺一不得 PASS；只校 4 件即 PASS=绕过 F40 | 语义 | f40 spec §六；f40_inclusion 条目2/5；self_test 每 case 9 件 | GN-004；审查者 | f40 | 已实现 | A | 每 case 9 件可见；summary 聚合字段齐；缺证据不得 PASS | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-03` | R-GB 待回填（GB-F1） | — | wall/** 10+3 证据汇总与校验脚本未产（规划落点） |
| M1S-F40-04 | 审批门：case/whole >120s≤300s 必须 --approved-overrun + --approval-ref；>300s 必须 --human-approved + --approval-ref；缺审批拒绝且不 spawn（exit 2）；适配器参数不替代人类对 >5min 单轮的跑前显式授权 | 语义 | f40 spec §五.4；self-test S5/S6a/S6b/S6c；AGENTS §4.13 v46 | 全测试执行者；人类 | f40 | 已实现 | A | 缺审批不 spawn；exit 2；审批留痕写 time_wall/summary；>5min 另需人类跑前授权 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-04` | R-GB 待回填（GB-F1） | — | >5min 单轮的人类跑前授权是规则层要求，适配器不替代 |
| M1S-F40-05 | 1536 重载例外：默认 rss_limit_mb=1024；仅 cherry renderer-browser/web typecheck 因进程树 RSS 超 1024MB 被 BLOCKED(resource) 时，经人类审批可 --rss-limit-mb 1536 --approval-ref；仍须 avail≥6144；不得再高；不得把 BLOCKED 改写 PASS | 语义 | f40 spec §四 H9；AGENTS §4.13 F40 例外条；self-test S12 | 重载运行器；人类 | f40 | 已实现 | A | rss_limit_mb 记录；blocked_reason 记录；复跑通过才写 PASS；avail≥6144 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-05` | R-GB 待回填（GB-F1） | — | 例外仅限两类重载运行器；不得泛化 |
| M1S-F40-06 | self-test 15/15 PASS：S1-S12 覆盖六值/审批拒绝不 spawn/审批通过/FAIL/UNDECIDABLE/preflight BLOCKED/运行中 RSS BLOCKED；总墙 9.567s（<60s）；orphans=[] | 动作 | f40 checklist C1-C9；ACCEPTANCE §3；self_test/20261106T172321Z_28704 | GN-004；人类 | f40 | 已实现 | A | 15/15 PASS；9.567s；orphans 全空；保留 run 在案 | `python test_reports/_harness/test_entry_adapter.py --self-test` | R-GB 待回填（GB-F1） | — | 无（自测通过） |
| M1S-F40-07 | trial 4 case PASS：T1 python print ok；T2 既有脚本 check_independent_set.py --check-order；T3 --parallel 2 双 PASS；独立证据目录、orphans=[]、未改既有脚本；GN-004 R1/R1b/R2 CAUTION-PASS（HARD=0/SOFT=0） | 动作 | f40 checklist C10/C11；ACCEPTANCE §6；trial/**；gn004/** | GN-004；人类 | f40 | 已实现 | A | 4 case 全 PASS；独立证据；未改既有脚本；GN-004 警示放行 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-07` | R-GB 待回填（GB-F1） | — | F40 全局闭合待人类签收；既有脚本迁移另批 |
| M1S-F40-08 | 坑：绕过唯一入口直跑测试；缺 10 件证据报 PASS；只校 4 件即 PASS；按进程名/端口/路径模糊杀进程；无代码级墙或未获批超墙 = 第一等工程事故（P0） | 坑 | f40 spec §九/§十二；AGENTS §4.13 v46 F40 违规条 | 全测试执行者；GN-004 | f40 | 已实现 | A | 证据缺失不得 PASS；只按 PID 树终止；无墙/超墙即停手上报；不报产品红绿 | `python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-08` | R-GB 待回填（GB-F1） | — | 无（规则已固化；执行面靠适配器+审查） |

---

## 十、f25 / f26 在飞项回查登记（`待回查`，不进入主表状态计数）

> **口径**：按 `ledger/coverage_matrix.md §三` 逐项登记；**不改变支线状态**，只登记「在飞」；每波开场与收口各查一次，无变化写「无变化 + 日期」。
> **纪律**：本表任何项**不得写成 `已实现`**；状态统一为 `待回查`。

| ID | 支线 | 在飞项 | 状态 | 来源证据 | 判据 | 回查触发 | owner |
|---|---|---|---|---|---|---|---|
| F26-MAD-01 | f26 | 疯狂档 Geass 免裁决机制（MADNESS_MODE_NAME + contract+skip 归一化 + actor=madness_preauthorized） | 待回查 | test_reports/f26/**；20261107_模块0_疯狂档Geass预授权机制.md | 真实 dev 疯狂档 contract 提交自动批准并派发 Geass；U1 source=规则引擎+rationale 前缀；常规/指挥档不变；档位不可读 fail-closed | 每次接续 f26 / 每次基线波次 / 共享 dev 窗口可用 | f26 |
| F26-MAD-02 | f26 | 疯狂档提示词 + G0 角色纪律（狂奔=指挥档关人类干涉版；G0 四位置锚定） | 待回查 | test_reports/f26/prompt_segments_20261107/**；20261107_模块0_f26疯狂档提示词与G0锚定.md | 真实 dev prompt 注入：疯狂档无 question、不暂停；指挥档关键设计分叉请示；G0 显式调用可在 transcript 复核 | 每次 f26 接续 / 提示词或 G0 变更 / 下一基线波 | f26 |
| F26-CMD-01 | f26 | 指挥档行为纪律（WP9 / f26-C9：自主执行 + 关键节点复核 + 中间不请示 + 关键节点汇报 + 决策点集中） | 待回查 | test_reports/f26/wp9_command/**、wp1_contract/**；f26 note §二十三/§二十四 | 指挥档 preset 字段 + auto_continue / review_court_active 可机械核；真实回合体现中间不请示、关键节点汇报 | 每波回查 / f25 规划体系联调 / 共享窗口 | f26 |
| F25-PLAN-01 | f25 | H3 真实回合 MDLT（通道 B） | 待回查 | f25 note §九/§十二；H3 实现 + 通道 A 已落 | 通道 B：真实回合端到端（注入→行为→事件→UI→持久化）逐环机判；墙钟合规 | 每次 f25 接续 / 真实 dev 窗口 | f25 |
| F25-PLAN-02 | f25 | C4 规划体系实际拉起（eureka 内可拉起并产出四锚） | 待回查 | test_reports/f25/**；f25 note §十~十四 | 真实 UI/提示词拉起规划态→产出四锚→T1 审查；非静态文档替代 | 每波回查 / V4 裁决后 | f25 |
| F25-PLAN-03 | f25 | K6 runtime 自动命名 / 会话命名（EX-5 边界外转入） | 待回查 | f25 note §十三/§十八；test_reports/f25/** | dev/renderer 端真实自动命名生效；核/DB/UI 三方一致 | 每波回查 / f29 运行时配置联调 | f25 |
| F25-PLAN-04 | f25 | V4 产品侧规划体系语义冻结（kongming-spec-forge / T1 仪器 + `.eureka` 六目录约定） | 待回查 | f25 spec §二.2 V4；s5-finalization spec V4 | 人类显式批准；四锚与 `.eureka` 约定冻结留痕 | 每次呈裁 / f25 定稿前 | f25 / 主线程 |

---

## 十一、补充计数与来源

| 来源域 | 条目数 | id 前缀 | 状态分布（已实现/待实现/仅规划） |
|---|---:|---|---|
| f23 AC 迁移 | 4 | `M1S-F23-` | 4 / 0 / 0 |
| f24 双通道基线 | 3 | `M1S-F24-` | 3 / 0 / 0 |
| f24-β 预留冻结 | 1 | `M1S-F24B-` | 0 / 0 / 1 |
| f25 规划体系 | 6 | `M1S-F25-` | 3 / 3 / 0 |
| f26 模式启闭 | 5 | `M1S-F26-` | 5 / 0 / 0 |
| f27 集群树 | 3 | `M1S-F27-` | 0 / 3 / 0 |
| f29 运行时配置 | 3 | `M1S-F29-` | 1 / 2 / 0 |
| f30 品牌表现 | 2 | `M1S-F30-` | 1 / 0 / 1 |
| f31 架构审计 | 2 | `M1S-F31-` | 2 / 0 / 0 |
| f32 规则整改 | 2 | `M1S-F32-` | 2 / 0 / 0 |
| f33 技能清收 | 1 | `M1S-F33-` | 1 / 0 / 0 |
| f35 音效 | 1 | `M1S-F35-` | 0 / 0 / 1 |
| f36 核独立 | 2 | `M1S-F36-` | 0 / 2 / 0 |
| f40 测试入口 | 8 | `M1S-F40-` | 8 / 0 / 0 |
| **主表合计** | **43** | — | **30 / 10 / 3** |
| f25/f26 在飞回查 | 7 | `F25-PLAN-` / `F26-MAD-` / `F26-CMD-` | 全部 `待回查` |

> **类型分布**：语义 23 / 动作 18 / 坑 2。**通道分布**：A 14 / B 3 / A+B 26。
> **登记合计**：主表 43 + 在飞回查 7 = **50 条**。
> **f24 差异**：新增 43 条补充语义条目；f24 既有 153 条、§一~§八 37 条与冻结计数**不变**；不覆写任何既有条目行。
> **未归因**：主表 43/43 的 `未闭合项` 均显式填写（无空白）；**未归因开放项 = 0**；未闭合项是显式未闭合，不是未归因。

---

## 十二、补充复算

```powershell
# f24 主表哈希（必须等于首部登记值；变化即 BLOCKED）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 既有 37 条口径（M1S- 前缀不被旧审计解析）
python test_reports/f24gb/m1/audit_delta.py

# 补充 43 条 + 7 在飞回查静态审计（正式执行/取证经 F40 适配器）
python test_reports/f24gb/m1/supplement/audit.py
python test_reports/f24gb/m1/supplement/audit.py --id M1S-F40-01
```

---

## 十三、GB-M2 delta 对账（append-only；2026-11-07；不覆写 §一~§十二）

> **来源**：S-A4（GB-M2 对账叶）静态对账。输入 = M1 87 条（基线 37 + 补充 43 + 在飞 7）、B1 `mapping_recheck_20261107.json`、A1 final、B2 L-1b 最新、RT2 第三窗口最新、F40 纳入。
> **边界**：本段**只追加**，不覆写 f24 冻结值 / §一~§八 37 条 / §九~§十二 43+7 条与计数；**不宣称 M2 / GB1 / 黄金基线 / 任何支线 / 任何产品 PASS 闭合**。
> **完整草稿**：`test_reports/f24gb/m2/s_a4_m2_delta.md`；**计数**：`test_reports/f24gb/m2/counts_m2.json`。

### 13.1 M2 对账计数

| 项 | 值 |
|---|---:|
| M1 基线 / 补充 / 在飞 / 合计 | 37 / 43 / 7 / **87** |
| 「M1 50 条」= 补充 43 + 在飞 7 | **50** |
| 新增候选映射 | **18**（15 映射漏 + 3 真实孤立；pending R-05/GN-004） |
| 新增对账记录 | **1**（`M2-RECON-01`） |
| 删除 | **0**（append-only） |
| 变更（证据面） | **8 域 / 25 条**；状态值翻转 **0**；提议翻转 **1**（待裁） |
| 未覆盖 | **7 域 / 28 条**（未启动/本轮无 fresh evidence） |
| 无新增（引用既有闭合） | **5 域 / 11 条** |
| 22/22 矩阵「部分纳入」 | **13**；F40 独立 **8**；未纳入 **0** |

### 13.2 新增候选映射（18 条，全部 pending R-05/GN-004；不删除、不自动扩展、不自我豁免）

| # | path_id | 建议分类 | 候选覆盖点 | 备注 |
|---:|---|---|---|---|
| 1 | B01-G09 | 映射漏 | CS-19-a/CS-19-b/CS-12/CS-17 | UI 复合面，归属不唯一 |
| 2 | B02-V10 | 映射漏 | CS-02/CS-17 | 工具链事件序列 |
| 3 | B02-V11 | 映射漏 | CS-05/CS-06 | SSE question 全链 |
| 4 | B02-V12 | 映射漏 | CS-10 | GN-004 审查/假闭合对抗 |
| 5 | B02-V13 | 映射漏 | CS-09/CS-11/CS-08 | Geass/Homura/拉起矩阵 |
| 6 | B02-V14 | 映射漏 | CS-02/CS-18 | allow + 无 ask 放行面 |
| 7 | B03-D08 | 映射漏 | CS-14/CS-02 | 多终端 bash facet |
| 8 | B03-D09 | 映射漏 | CS-12/CS-13 | 委派四案例 |
| 9 | B03-D11 | 映射漏 | CS-14/CS-15 | 场景构造器 n-busy/n-flood/depth |
| 10 | B04-F01 | **真实孤立** | S5-F39-01/02/04（delta） | 停止语义 L1 级联，不在 136 边界 |
| 11 | B04-F03 | 映射漏 | CS-06/CS-08 | 治理停止/重做 |
| 12 | B04-F12 | **真实孤立** | 基建容量面（邻 RT-S5-11） | 桥 `/healthz` backlog 饱和 |
| 13 | B04-F13 | **真实孤立** | 基建生命周期面 | 共享桥安全边界待核，若有共享面则 restricted |
| 14 | B04-F15 | 映射漏 | CS-17/CS-15 | 断链降级非挂起 |
| 15 | B04-F16 | 映射漏 | CS-18/CS-19-a | 修复复验回归 |
| 16 | B05-E08 | 映射漏 | CS-15/CS-17 | 三值真值/三值呈现（401） |
| 17 | B05-E10 | 映射漏 | CS-01 | 长会话双臂对照 |
| 18 | B05-E14 | 映射漏 | CS-13/CS-15 | 深度/挂起极值；与 B03-D09 互证 |

> 15 条「映射漏」的候选点均已在 136 内且每点已有 ≥1 路径，扩展只增加路径多样性、**不改变点覆盖率**；3 条「真实孤立」保留 136 外/路径级，不映射进 136。全部 `disposition=exemption` 未变、`review=pending`。

### 13.3 变更（证据面；不改状态值）

| 域 | 涉及条目 | 最新证据 | 处置 |
|---|---|---|---|
| f24 | M1S-F24-01/02/03 | A1 final 32P/2F；B1 136↔65 diff 全 0；B2 9P/2F/5U/15T/23B；RT2 47P/51U | 追加证据；状态值不变 |
| f38 | S5-F38-03/04 | RT-F38 45 案本轮复跑 PASS + 8 UNDECIDABLE；external oracle 未接线 | 追加证据；**提议 S5-F38-03 翻转待裁** |
| f39 | S5-F39-05/06/07/08 | T10/T11/T13(B/root)/LIVE-1/2/3 经 F40 | 追加证据；状态值不变 |
| URSL | S5-URSL-01/02 | RT-S5-03/04 UNDECIDABLE | 追加证据；状态值不变 |
| f28 | S5-F28-01/02 | RT-S5-08 UNDECIDABLE；B02-V10 PASS（caveat） | 追加证据；状态值不变 |
| f34 | S5-F34-01/02 | RT-S5-06 UNDECIDABLE | 追加证据；状态值不变 |
| f37 | S5-F37-01/03 | RT-S5-07 UNDECIDABLE | 追加证据；状态值不变 |
| f40 | M1S-F40-01..08 | A1/B1/B2/RT2/M1 全经适配器 | 使用面扩大；状态值不变 |

### 13.4 未覆盖（7 域 / 28 条，显式不写成绿）

| 域 | 条数 | 原因 |
|---|---:|---|
| f24-β | 1 | 未启动（触发三项未满足） |
| f25 | 10 | 6 主表 + 4 在飞；C4/H3/V4 未闭，本轮无 fresh live |
| f26 | 8 | 5 主表 + 3 在飞；疯狂/指挥行为级 live 未闭 |
| f27 | 3 | 生产未改；R1–R5 未启动 |
| f29 | 3 | WP7/8/9 未开始 |
| f35 | 1 | 未启动 |
| f36 | 2 | W6/W7 未完成 |

### 13.5 待 V-GB-2（18 组，逐条）

| # | 条目组 | 六值 | owner |
|---|---|---|---|
| VGB2-A1-01..06 | A1 残余（intentional-red 2 / typecheck web 冷 BLOCKED / L1-g 口径 / 复用门时效 / D-T2 / D-T3-D-T4） | FAIL(known) / BLOCKED(冷) / 残余 | 模块4/模块0、module12/f27、GB-A lead |
| VGB2-B2-01..07 | B2 残余（2 FAIL 非产品 / 15 TIMEOUT / 5 UNDECIDABLE / 23 BLOCKED / B01-G02+G08 / A2 未执行） | FAIL / TIMEOUT / UNDECIDABLE / BLOCKED / — | GB-B lead、GB-A lead |
| VGB2-RT-01 | RT2 51 UNDECIDABLE（RT-S5 14 + RT-F13 29 + RT-F38 8） | UNDECIDABLE | GB-RT lead + 各 owner |
| VGB2-B1-01..02 | B1 `mapping_verified=false` + 18 孤立裁决 | 未验证 / pending | GB-B + R-05/GN-004 |
| VGB2-F40-01 | F40 全局闭合/脚本迁移/wall 汇总 | 未闭合 | f40 / 主线程 |
| VGB2-GLOBAL-01 | A1/A2/B2/RT2 + M2/F1/F2/V-GB-1/2/3/G2 | 未闭合 | GB leads / 主线程 |

> 细则与逐条证据见 `test_reports/f24gb/m2/s_a4_m2_delta.md §5.2`；**不接受整组打包放行**；`FAIL/BLOCKED/UNDECIDABLE` 不得写成 PASS。

### 13.6 对账记录

| id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未闭合项 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M2-RECON-01 | GB-M2 对账：M1 87 条（37+43+7）vs 最新 A/B/RT/F40；新增 19（18 候选映射 + 1 对账）/ 删除 0 / 变更 8 域 25 条 / 提议翻转 1 / 未覆盖 7 域 28 条；22/22 部分纳入 13；F40 独立 8 | 语义 | `m2/s_a4_m2_delta.md`；`mapping_recheck_20261107.json`；`ledger/{a1_final_b2,rt2,s_a2,s_a3}_brief.md`；`f40_inclusion.md` | GB-M lead / GN-004 / 人类 V-GB-2 | GB-M lead | 待实现 | A+B | 计数断言 + f24 哈希 + 无重复 id + 无未标注开放项（见 `counts_m2.json`） | `python test_reports/f24gb/m2/audit_m2_delta.py` | f24 主表 `5D26E63D…C4B0A` | 2026-11-07 S-A4 | M2 定稿待复核；V-GB-2 未裁；A2/B2/RT2 未闭合 |

### 13.7 复算

```powershell
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/m2/audit_m2_delta.py `
  --case-id s-a4-m2-static --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/m2/evidence/s_a4_m2_static
```


---

## 十四、2026-11-16 GB1 静态批复核增量（append-only；不覆写 §一~§十三）

> **来源**：f24 黄金基线支线 GB1 静态批 · GB-M1 映射增量叶（证据域 `test_reports/f24gb/gb1_static_20261116/mapping/`）。**性质**：append-only 静态复核；**不宣称 GB1 / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合**。
> **计数**：既有 **87**（§一~§八 37 + §九~§十二 43 + §十 在飞 7）不变；本段新增 **4** 条（`S5-GB-*`），登记合计 **91**。
> **前缀隔离**：本段表行首为**序号列**（`id` 为其后一列），以避免触发 §一~§八 既有 `S5-` 行解析器（冻结 37 条口径）；`id` 逐字为 `S5-GB-*`，scoped 复算见 `mapping/audit_mapping_static.py`。
> **f24 主表 SHA-256**：`5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`（本批复算一致；变化即 BLOCKED）。
> **mapping_verified**：仍为 **false**（R-05/GN-004 未复核；本段不得置真）。
> **未标注开放项 = 0**：未闭合项在 §14.2 显式列出，属显式未闭合，不属未归因。

### 14.1 本批新增语义条目（4 条；字段与既有表一致）

| # | id | 语义 | 类型 | 来源证据 | 消费者 | owner | 状态 | 通道归属 | 判据 | 复算命令 | 基线值 | 追加登记 | 未归因 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | S5-GB-D10-01 | subagent-start 归属补发（E28 `_backfill_ownership_publish` 经 `asyncio.create_task` 异步投递）与同回合 turn settle 的次序竞态：补发帧到达时 turn 已 settled，turn-listener `DROPPED(settled)` + relay `SKIPPED(active-turn)` ⇒ `handleSubagentStart` 未执行 ⇒ `registerChildSession` 未调用；表现为委派区 DOM `delegatedN=0` 且无 governance-child 行（孩子 `parent_session_id=null`） | 语义 | `ledger/f24_d10_review_brief.md` §四/§五（LIVE1=false / LIVE2=true / LIVE3=false / GREEN=false，2/2 复现）；`test_reports/f24gb/w6_d10_review/adapter_runs/**`（run 级 summary + 每 case 9 件） | GB-B2 / GB-B1 / f27 集群树 / 人类活测 | 模块0 U0 `u0_governance_consumer._backfill_ownership_publish` + cherry `EurekaAgentService.handleSubagentStart`（settle 门） | 待实现 | A+B | 孩子会话登记进父委派区（`delegatedN≥1`）且 DB 孩子行 `parent_session_id=<父>` / `source=governance`，无 `DROPPED(settled)` 导致的登记缺失 | `Get-Content test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json`（读 `oracle_verdict`） | LIVE1=false / LIVE2=true / LIVE3=false / GREEN=false；path_verdict=FAIL；t_decide=15.8s；t_record=null；t_ui=null（2/2 复现） | 2026-11-16 GB1 静态批 GB-M1 | 无 |
| 2 | S5-GB-D10-02 | 同一 D10 竞态的修复件存在性：生产侧 `_publish_subagent_event_sync` + 绑定 `bus_publish_sync_fn` 的同步补发（未绑定回退 async），消费侧 turn-listener settled 分支改 `sessionRelay.reconcileSubagentStart()` 幂等补登记 + `broadcastSessionsListChanged`；通道 A 确定性红→绿 2/2 PASS，但同步补发**未 live 生效**（共享桥 8770 仍旧码），post-fix `DROPPED(settled)` live PASS 未捕获 | 动作 | `ledger/f05_d10_brief.md` §三/§四/§五/§六 R1/R2；`test_reports/f24/d10_fix/**`；MDLT v2/v4/v6 均为 delivered 路径 | GB-B2 / f27 / V-GB-2 | 模块0 U0 + cherry `EurekaAgentService` / `SessionRelay`；桥受控重启批（F-03/协调） | 待实现 | A+B | 修复后 D10 原 oracle `LIVE1_dom=true` 且 `LIVE3_db=true`（GREEN=true），且至少一次 live 覆盖 `DROPPED(settled)` 路径或桥新码已加载 | `Get-Content test_reports/f24/d10_fix/SUMMARY.json`；`Get-Content test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json` | 通道 A 2/2 PASS（31 py + 49 ts）；typecheck:node PASS；MDLT 3/3 PASS（delivered，非 settled-drop）；live 未验证 | 2026-11-16 GB1 静态批 GB-M1 | 无 |
| 3 | S5-GB-B2-01 | B2 点数口径双轨：**覆盖口径** = 任一映射路径 PASS 且无 FAIL；**严格口径** = 全部映射路径 PASS、否则取最差。二者属度量语义，不得混用；136 只作派生视图，权威 `chains` 不覆写 | 语义 | `test_reports/f24gb/w6_shardlive/recompute_counts_v2.py` + `counts_recompute.json`；`ledger/b2_run_20261108_brief.md` §5.1/§5.2；`ledger/f24_d10_review_brief.md` §六 | GB-B2 / GB-F1 / V-GB-2 / GN-004 | GB-B lead | 已实现 | A | 两口径计数可复算且与 b2_run / shardlive 基线自校一致（`derived_matches_expected=true`）；报告显式标注所用口径 | `python test_reports/f24gb/w6_shardlive/recompute_counts_v2.py`（静态派生；不改权威源） | b2_run：路径 32/7/24/0/0/2，覆盖 73/19/44/0，严格 53/31/52/0；shardlive 派生：路径 32/1/16/14/2，覆盖 71/2/28/35，严格 51/2/43/40；`derived_matches_expected=true` | 2026-11-16 GB1 静态批 GB-M1 | 无 |
| 4 | S5-GB-B2-02 | `mapping_verified=false` 与 GB-B1 的 18 条孤立路径未复核（审计侧构造、待 R-05/GN-004），构成 B 面「136 未闭合」的结构缺口；136↔65 映射来源为 `f24-audit-constructed`，复核前不得宣称 136/136 | 语义 | `spec.md` §四-15 / §五 5.2（18 孤立路径清单）；`checklist.md` §一 C-GB-2 / §六 R1；`ledger/b2_run_20261108_brief.md` §5.2；`ledger/b2_brief.md` | GB-B1 / GB-B2 / GN-004 / 人类 V-GB-2 | GB-B lead + R-05/GN-004 | 待实现 | A | R-05/GN-004 复核记录在案（`mapping_verified` 状态更新 + 18 路径逐条 extension_mapping 或 exemption 处置），136↔65 双向断言可复算 | `python test_reports/f24gb/m2/audit_m2_delta.py`；`Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256` | `mapping_verified=false`；18 孤立路径 pending；136 未闭合；f24 主表 SHA-256=5D26E63D…C4B0A | 2026-11-16 GB1 静态批 GB-M1 | 无 |

### 14.2 未闭合项（显式列出，不属未归因）

| # | 未闭合项 | 性质 | owner | 最小下一步 |
|---|---|---|---|---|
| O-1 | D10 产品红（委派区/DB governance-child 行不可见）在复核时点未修 | 产品缺陷 | 模块0 U0 + cherry `EurekaAgentService` | 桥受控重启后按 D10 原 oracle 复取 `LIVE1/LIVE3=true` |
| O-2 | D10 修复件已存在（通道 A 2/2 + typecheck PASS），但同步补发未 live 生效 | 部署缺口 + 时序竞态 | 模块0 / GB-B lead | 桥 8770 受控重启批（F-03/协调）后复跑，取 settled-drop 路径 live |
| O-3 | `mapping_verified=false` + 18 孤立路径未复核 | 结构缺口（B 面） | GB-B lead + R-05/GN-004 | 逐条 extension_mapping 或 exemption + 136↔65 双向断言复核 |
| O-4 | 136 点数仅派生视图（覆盖 71 / 严格 51），权威 `chains` 未重算 | 口径纪律 | GB-B lead | B2 收口时按两条口径分别登记，不得混用 |

> **未标注开放项 = 0**：以上 4 项均有 owner 与最小下一步；不属「未归因」。

### 14.3 本批复算

```powershell
# 全静态驱动（代码级时间墙 + append proof + verify + time_wall）
python test_reports/f24gb/gb1_static_20261116/mapping/run_mapping_static.py

# 纯校验（只读；输出 mapping_verify.json / entry_counts.json）
python test_reports/f24gb/gb1_static_20261116/mapping/audit_mapping_static.py

# f24 主表哈希（只读断言）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256
```

> 本段 4 条为**静态复核增量**；状态 `待实现` 表示语义/修复未达可判绿条件，不是未归因。`adapter_required=false`：脚本纯静态解析，不 spawn、不执行产品/测试代码。
