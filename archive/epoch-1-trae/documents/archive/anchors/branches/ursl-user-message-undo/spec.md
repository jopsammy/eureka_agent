# 用户消息撤回 · 定形面（spec.md）

> **锚位**：本目录是支线 **ursl-user-message-undo** 的四锚之「定形面」（定形=本文件 / 结构=topology.md / 执行=tasks.md / 证据=checklist.md）。
> **层级**：产品级竖向切片（一条用户消息的撤回），不重开 URSL 全局语义层；复用 `ursl-undo-semantics` 的收据形状（`eureka.undo.receipt/1`）。
> **上游权威**：
> - 变更档 `.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md`（现象/根因/方案/步骤/回滚）。
> - 人类 2026-12-09 本回合裁决（逐字定档）：① 撤回语义 = 撤回该用户消息及其后全部；② sqlite LLM 内容回滚 = 直接删 `rm_message`/`rm_part` 与事件行（不走 event-sourced rewind），收敛为单一受控内核事务；③ UI 落点 = 用户消息直接显示撤销按钮（授权新增 cherry 受控写面行）。
> **三值状态**：**代码已落地；通道 A U1–U6 PASS（U3/U6 有前提/残余）；通道 B `BLOCKED(no_recipe)`；未宣称整体闭合**。依据 = `test_reports/ursl-user-message-undo/VERIFICATION.md`；等待人类活测/裁决。
> **写边界（本叶）**：只写 `.trae/documents/` 与 `.trae/specs/ursl-user-message-undo/`，以及 `.trae/specs/s5-finalization/cherry-write-surface.md` 的 append-only 追加行。不写代码、不跑测试、不起 dev；不碰 `public/` / `modules/` / `.eureka/` / `current-note.md` / 根 `AGENTS.md` / 其它 `.trae/specs`。

---

## 一、目标

1. 用户在 user 消息上可见并可触发**撤销**，语义为「撤回该用户消息及其后全部」——回到发送该消息之前。
2. 撤回在内核**单一受控事务**内完成：读模型（`rm_message`/`rm_part`/事件行）截断 + 隐藏耦合收敛 + 模型上下文失效。
3. 提供给渲染层的桥端点 `POST /api/session/:sid/rewind` 返回与现有 URSL 收据面板兼容的形状，诚实标注 artifact 腿。
4. 以人类裁决覆盖 append-only：例外受控、单点、可审计（记录截断范围）。

## 二、非目标

- 不重开/修改 `ursl-undo-semantics` 四锚；不把本切片升级为 URSL 通用编译器改造。
- 不做"撤回任意单条历史消息"或"只撤回某条 agent 回复"（语义固定为该 user 消息及其后全部）。
- 不做 event-sourced rewind（人类已否决）。
- 不覆盖跨会话/共享面撤回（跨面能力/审批属 URSL 全局面，不在本切片）。
- 不改 `revert` / `fork` / `message.delete` 既有语义；不降级既有守卫。
- 不在本切片内做 packaged 打包/签名/体积工作。

## 三、语义定义

| 项 | 定义 |
|---|---|
| 撤回目标 | 某条 user 消息（`message.user.data.message_id`；事件列 `seq` 为其定位） |
| 撤回范围 | **该用户消息及其后全部**：该消息、其后所有 message/part/事件行（`seq >= 目标 seq`） |
| 保留范围 | 目标消息之前的一切（`seq < 目标 seq`）不变 |
| append-only 例外 | 直接删 `rm_message`/`rm_part`/事件行 + 收敛隐藏耦合；仅本事务 |
| 模型上下文 | 撤回后 `_sessions[sid].messages` 重建为截断后历史并复位执行态字段 |
| artifact 腿 | best-effort：能解析目标回合 checkpoint 才回滚；否则收据诚实标 `blocked`/`skipped` |

## 四、闭合判据 U1–U6（可机判）

> 每条必须可机判或可复算，并挂独立证据（映射见 `checklist.md §一`）。**U1–U5 PASS；U6 PASS（有残余）；通道 B `BLOCKED(no_recipe)`**；逐条三值与依据见 `test_reports/ursl-user-message-undo/VERIFICATION.md §六`。
> 红先证：每条判据在判绿前必须先证明能红（反事实断言 + 正向断言两跑成立）。

| # | 闭合判据 | 机判方式（最小） | 承载 W |
|---|---|---|---|
| **U1** | **撤回边界正确**：对含多条消息的 fixture 撤回第 k 条 user 消息，保留 `seq < k` 的全部行、删除 `seq >= k` 的全部 message/part/事件行；不误删目标之前内容。 | 构造 fixture → 调用 rewind → 断言读模型/事件表剩余集合 == `seq < k`。 | W1 |
| **U2** | **单一受控事务 + append-only 受控豁免**：`EventStore.rewind` 为单事务（原子），注入中途失败 → 全部回滚、无半删；守卫对 rewind 路径为**受控豁免登记**（守卫本体保留，不删 `DELETE FROM event` 扫描）。 | 故障注入（事务中途抛错）→ 断言表与事件行完全未变；静态断言守卫仍存在且豁免仅限 rewind。 | W1 |
| **U3** | **隐藏耦合一致**：同一事务内收敛 `outbox`（唯一键 `(aggregate_id,seq)`）、`event_run_terminal`（PK + `event_run_terminal_once` 唯一索引）、`event_sequence`、`rm_watermark`（**显式回退**）、`aep_lease`；撤回后无悬挂唯一键 / seq gap / 水印越界 / 僵尸租约。 | 撤回后逐表断言：outbox 无落在截断区间的行；event_run_terminal 无残留；`rm_watermark.projected_seq` == 截断后最大保留 seq；event_sequence 与后续 append 不冲突；aep_lease 无命中区间。 | W1 |
| **U4** | **模型上下文失效复位**：撤回后 `_model_messages` 不含被撤回内容；`sess.messages` 重建为截断后历史，且 `seq / run_start_seq / expected_next_seq / active_message_id / assistant_message_id / messages_evicted_upto_seq / pending / prompts` 全部复位到正确基线。 | 撤回后取模型消息断言不含被删文本；断言上述 8 个执行态字段等于重建基线。 | W1 |
| **U5** | **桥端点 + 收据诚实**：`POST /api/session/:sid/rewind` 组合"内核截断 + 可选 CUI artifact 腿"，返回 `eureka.undo.receipt/1` 兼容形状；artifact 腿不可解析 / 无 checkpoint 时收据标 `blocked`/`skipped` 且 `verdict` 非 `complete`；可解析时完整执行。 | 两跑：无 checkpoint（纯对话）→ 断言 artifact 腿 `blocked`/`skipped` + `verdict != complete`；有 checkpoint → 断言 artifact 腿 `ok` + 完整形状。 | W2 |
| **U6** | **渲染入口正确**：user 消息显示内联撤销按钮并可触发 confirm；成功后刷新历史（`clearSessionDirty` + `loadAgentSessionMessagesThunk`）使被撤回消息及其后从 UI 消失；agent/assistant 消息不显示该按钮；i18n 仅 `messageMenubar.eureka.undo.*`。 | DOM 断言 user 消息有撤销按钮、agent 消息无；点击 → confirm → 刷新后旧消息不在 DOM；i18n key 前缀断言。 | W3 |

## 五、红线 / 写边界

1. **append-only 例外仅限于本事务**：不得把"直接删事件行"扩成通用删除能力；`EventStore.rewind` 为唯一受控入口。
2. **单一事务**：删 + 回退水印 + 清租约 + 失效上下文不得拆成多事务；失败整体回滚。
3. **守卫不删**：`FORBIDDEN_API_NAMES` 与 `DELETE FROM event` 静态扫描保留，仅对 rewind 路径做受控豁免登记。
4. **不假 complete**：artifact 腿 `blocked`/`skipped` 时 `verdict` 不得为 `complete`。
5. **不改既有能力**：`revert`/`fork`/`message.delete` 语义与既有 URSL 收据面板行为不变。
6. **写面隔离**：W1 只写 `模块i`；W2 只写 `模块0_核适配层`；W3 只写 `cherry-write-surface.md` AM 行列名文件；不得跨面写、不得按目录/同类文件外推。
7. **不碰 `public/`**：本切片不新增/变更 `public/` 契约；收据形状复用既有 `eureka.undo.receipt/1` 语义（渲染层消费，不在本切片落 public schema）。
8. **本叶 W0 边界**：只写文档与 AM 授权行；不写代码、不跑测试、不起 dev、不碰 `modules/` / `.eureka/` / `current-note.md` / 根 `AGENTS.md` / 其它 `.trae/specs`。

## 六、与 URSL 的关系（为什么不唯一走 URSL）

- URSL 编译器面向 sandbox artifact 腿，需目标回合 checkpoint；**纯对话回合可能无 checkpoint** → 会 `BlockedOutcome(no_safe_checkpoint)`，把撤回消息误判为 blocked。
- 故本切片：内核 rewind 为主通道；CUI artifact 腿 best-effort；URSL 仅提供收据形状兼容。
- 不修改 `ursl-undo-semantics` 四锚；本切片的收据消费与该 spec 的 DTO 语义一致（`verdict` 只描述 COVERED 面、artifact 腿诚实）。

## 七、未闭合项（现状 / 诚实登记）

> 现状（W4 独立验证后，2026-12-10）：**代码已落地；通道 A U1–U6 PASS；通道 B `BLOCKED(no_recipe)`；未宣称整体闭合**。依据 = `test_reports/ursl-user-message-undo/VERIFICATION.md`。

### 7.1 U1–U6 三值（指向 VERIFICATION.md §六）

| 判据 | 三值 | 备注 |
|---|---|---|
| U1 撤回边界 | **PASS** | 事件/读模型/模型回放只留 `seq<k` |
| U2 单事务 + 受控豁免 | **PASS** | 故障注入零半删；守卫静态 3 passed |
| U3 隐藏耦合一致 | **PASS（有前提）** | D3：`aep_lease` 依赖执行面 busy 门 |
| U4 模型上下文失效 | **PASS** | 8 字段复位 |
| U5 桥收据诚实 | **PASS** | R1：`target.coverage` 固定 `complete` |
| U6 渲染入口 | **PASS（有残余）** | D4：缺浏览器 DOM e2e |
| 通道 B / MDLT | **BLOCKED(no_recipe)** | `mdlt/BLOCKED_no_recipe.md` |

### 7.2 残余（交主线程 / 人类裁决）

| # | 残余 | 性质 | 处置 |
|---|---|---|---|
| R1 | `target.coverage` 固定 `complete`（artifact 状态由 `verdict`/`residuals` 表达） | 口径 | 若需随 artifact 状态降级，走契约/口径裁决 |
| D3 | `EventStore.rewind` 不按区间收敛 `aep_lease`，依赖执行面 busy 门 | 边界 | 需 W1/人类裁决（或在事务内置 released） |
| D4 | U6「刷新后旧消息从 DOM 消失」缺浏览器 DOM e2e（仅静态+接线证据） | 证据 | 后续补 UI 形态 e2e，或并入通道 B UI 环 |
| D6 | 四锚三值滞后 | 锚点 | **本次更新即闭合** |
| 通道B | `BLOCKED(no_recipe)`：需新增 recipe + manifest + 确证桥 base URL/healthz | 验证 | 按 `rules-MDLT` P0–P3 执行 |

> 旧 O1–O5 处置：O1（artifact best-effort）/O3（守卫受控豁免）已在 W1/W2 落地；O5（`vitest.config.ts`）未触发（复用既有测试）；O2（审计补偿）已由收据记录截断范围承载；O4（跨会话/共享面）仍在范围外。
