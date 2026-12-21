# 用户消息撤回 · 执行面（tasks.md）

> 承接 `spec.md` / `topology.md`；本文件给批次、`[P]` 标记、subagent 台账、双通道测试计划。三值：**未闭合**。
> 台账纪律：`actual_agent_id` 由拉起方从 `task` 工具返回结果中的 `task_id` 捕获并逐字回填；未看到写「当前不可判定」，不得猜。

---

## 一、批次与任务

| 批次 | 任务 | `[P]` | 产物 | 状态 |
|---|---|---|---|---|
| **B0 W0 文档** | T0.1 变更档（rules-6 §五） | — | `.trae/documents/20261209_模块i_用户消息撤回与内核会话截断.md` | 已完成 |
| | T0.2 四锚（spec/topology/tasks/checklist） | — | `.trae/specs/ursl-user-message-undo/{spec,topology,tasks,checklist}.md` | 已完成（本次按 W4 回填三值/台账） |
| | T0.3 cherry 写面 AM 行追加（append-only） | — | `.trae/specs/s5-finalization/cherry-write-surface.md`（仅追加一行） | 已完成 |
| **B1 W1 内核** | T1.1 `EventStore.rewind` 单事务（删 + 隐藏耦合收敛） | — | `event/rewind.py` + `event/store.py` + 测试 | 已完成（独立复跑 12 passed；U1–U4 PASS） |
| | T1.2 写通道接线 | — | `event/gateway.py` | 已完成 |
| | T1.3 HTTP 路由 + shard 转发 | — | `session/http_api.py`、`session/router.py` | 已完成 |
| | T1.4 模型上下文重建/复位 | — | `session/execution.py` | 已完成 |
| | T1.5 守卫受控豁免登记 | — | `event/test_event.py` | 已完成（守卫保留；rewind 为唯一删除路径） |
| **B2 W2 桥** | T2.1 `POST /api/session/:sid/rewind` 组合端点 | — | `u0_http_bridge.py` + `test_u0_bridge_rewind.py` | 已完成（U5 PASS；D1/D2/D5 已修；独立复跑 12 passed） |
| | T2.2 artifact best-effort + 收据形状 | — | `u0_http_bridge.py`（收据/artifact 腿在桥内实现；未单改 `u0_cui_producer.py`） | 已完成 |
| **B3 W3 渲染** | T3.1 registry 注册 user undo 按钮 | — | `config/registry/messageMenubar.ts` | 已完成 |
| | T3.2 MessageMenubar user 内联按钮 + confirm + 收据面板 | — | `pages/home/Messages/MessageMenubar.tsx` | 已完成 |
| | T3.3 rewind 调用 helper | — | `hooks/useMessageOperations.ts` | 已完成 |
| | T3.4 i18n `messageMenubar.eureka.undo.*` 三语 | — | 三 `i18n/locales/*.json` | 已完成 |
| | T3.5 渲染测试（如需） | — | `__tests__/SemGuiMessageMenubar.f702.test.tsx`、`__tests__/messageMenubar.f28.test.ts` | 已完成（f28 15 / f702 12 passed；U6 PASS 残余 D4） |
| **B4 W4 验证** | T4.1 通道 A | — | `test_reports/ursl-user-message-undo/channel_a/**` | 已完成（组合集成 32/32 + 适配器 PASS） |
| | T4.2 通道 B / MDLT | — | `test_reports/ursl-user-message-undo/mdlt/**` | `BLOCKED(no_recipe)` |

> `[P]` 说明：W0→W1→W2→W3→W4 为强串行关键路径（桥形状/渲染依赖），**当前无安全并行的独立叶**，故本表不标 `[P]`。实现期若确认 W1 内部可拆两个文件级独立闭合且不共享事务契约，再评估 `[P]`。

---

## 二、Subagent 台账

| 阶段标签 | `[P]`组 | subagent_type | 预期产物 | actual_agent_id | 第二落点 | 组级包 / 组级 owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| W0 文档 | — | 主线程（本叶，非 subagent） | 变更档 + 四锚 + AM 行 | `ses_da4886735ffe8MIy5rJmvwdM29` | 本目录四锚 + `.trae/documents/` | — | 修订文档 | 已完成 |
| W1 内核 | — | `general` | `event/rewind.py` + store/gateway/http_api/router/execution + 测试 | `ses_da4828e3fffeERNM9PDgfcv9CS` | `test_reports/ursl-user-message-undo/channel_a/` | `W1-rewind-tx`（owner=W1 叶；组级契约=事务原子性+隐藏耦合一致性） | R1 | 已完成（U1–U4 PASS；独立复跑 12 passed） |
| W2 桥 | — | `general` | 桥 rewind 端点 + artifact best-effort + 收据 | `ses_da46b43fcffehH05RrdqFj3nUk` | `test_reports/ursl-user-message-undo/channel_a/` | — | R2 | 已完成（U5 PASS；D1/D2/D5 已修；独立复跑 12 passed） |
| W3 渲染 | — | `general` | user undo 按钮 + confirm + 收据 + i18n | `ses_da48246d0ffepdrtrN0gM0D7zA` | `test_reports/ursl-user-message-undo/channel_a/` | `W3-user-undo-ui`（owner=W3 叶；组级契约=user-only 按钮+收据诚实） | R3 | 已完成（U6 PASS 残余 D4；f28 15 / f702 12 passed） |
| W4-A 通道A | — | `general` | 通道 A 证据 | `ses_da45680ffffe3g9zSDnDN4Ge0a` | `test_reports/ursl-user-message-undo/channel_a/` | — | 回 W1/W2/W3 | 已完成（组合集成 32/32 + adapter PASS） |
| W4-B MDLT | — | `general` | 通道 B 证据（recipe） | `ses_da45680ffffe3g9zSDnDN4Ge0a` | `test_reports/ursl-user-message-undo/mdlt/` | — | 回 W1/W2/W3 | `BLOCKED(no_recipe)` |

> 组级 owner：`W1-rewind-tx` 与 `W3-user-undo-ui` 为由子代理承载的组级语义层（主线程不兼任）。W1 内部文件不拆叶以保事务契约单一 owner；W3 内部文件不拆叶以保按钮/收据契约单一 owner。

---

## 三、双通道测试计划

### 3.1 通道 A（过饱和机械化测试）

| 判据 | 测试类型 | 最小用例 | 红先证 |
|---|---|---|---|
| U1 撤回边界 | 单元/集成 | 多消息 fixture 撤回第 k 条 → 断言保留 `seq<k`、删 `seq>=k` | 反事实：不删或误删前项 → 断言失败 |
| U2 单事务 + 豁免 | 故障注入 + 静态 | 事务中途抛错 → 全表未变；守卫仍在、豁免仅 rewind | 反事实：半删 → 断言失败 |
| U3 隐藏耦合 | 集成（DB 断言） | 逐表断言 outbox / event_run_terminal / event_sequence / rm_watermark / aep_lease 一致 | 反事实：残留悬挂键/水印越界 → 断言失败 |
| U4 上下文失效 | 单元 | 撤回后 `_model_messages` 不含被删文本 + 8 字段复位 | 反事实：上下文仍含被删文本 → 断言失败 |
| U5 桥收据诚实 | 集成（两跑） | 无 checkpoint → artifact blocked/skipped + verdict≠complete；有 checkpoint → 完整 | 反事实：无 checkpoint 却报 complete → 断言失败 |
| U6 渲染入口 | 渲染测试（browser 优先） | user 有按钮 / agent 无；点击→confirm→刷新后消息消失 | 反事实：agent 也挂按钮 / 刷新不生效 → 断言失败 |

- 契约级：桥端点返回形状钉 `eureka.undo.receipt/1` 消费方断言。
- 权限/边界：守卫豁免仅限 rewind 路径的静态断言。

### 3.2 通道 B（MDLT / 机械活测）

- 必须经 `test_reports/_harness/test_entry_adapter.py`（AGENTS §4.13 / rules-MDLT），不得直跑探针构成证据。
- 注入链：真实发送一条用户消息 → 触发 UI 撤销按钮 → confirm → 驱动真实内核 rewind。
- 逐环机判：
  1. UI 历史：该消息及其后消失（DOM/环读回）；
  2. DB：`rm_message`/`rm_part`/事件行截断至 `seq < k`；
  3. 模型上下文：不含被撤回内容；
  4. 收据：artifact 腿诚实（blocked/skipped 或 ok），`verdict` 与证据一致。
- 判定值：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`；不得把过程态压扁成产品红绿。
- 新事物驱动：本能力为"直接删事件行 + 模型上下文失效"的新型行为，**需新增**对应 MDLT recipe（旧 URSL recipe 不能覆盖），评估结论记入实现 note。

---

## 四、三值

- W0：已完成（文档 + AM 行）。
- W1–W4：已完成（W1/W2/W3 落地并独立复跑；W4 通道 A PASS，通道 B `BLOCKED(no_recipe)`）。
- U1–U6：**U1–U5 PASS；U6 PASS（有残余 D4）**。
- 能力整体：**未宣称闭合**（待人类活测/裁决）。

### 4.1 W4 独立验证结果

- 依据：`test_reports/ursl-user-message-undo/VERIFICATION.md`。
- 通道 A：组合集成 **32/32 PASS**；经唯一入口适配器 **PASS**（`channel_a/adapter_run3/`）。
- 通道 B：`BLOCKED(no_recipe)`（`mdlt/BLOCKED_no_recipe.md`；`recipes.yaml` 检索 rewind/undo/撤回/truncat 0 命中）。
- 残余：R1（`target.coverage` 固定 complete）、D3（aep_lease 依赖 busy 门）、D4（无浏览器 DOM e2e）、D6（本次更新即闭合）。
