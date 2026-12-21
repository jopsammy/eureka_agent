# BP prep · V3 决策材料（D1–D5 选择题材料；**不替人类裁决**）

> **⚠️ 状态更新（2026-11-15）**：人类已就 V3 全部 A 方案作出批准，**落账见 `../v3/decision_record.md`**。本文件转为**呈裁前证据**，不再更新结论；冲突时以 decision_record 为准。

> **产出者**：F701-a-BP prep 叶（只读审计）· **日期**：2026-11-15
> **地位**：**材料**，不是裁决。V3 由主线程 `[V]` 出口（子代理不得 `question`；越权点返回闸门包）。
> **边界**：V3 未过 → BP 只能做**映射草案**（`bp/mapping/**` 草案）与**测试桩**；实现 `BLOCKED(v3)`（BP `spec §5` / `tasks.md G-3`）。
> **公共契约**：本材料**不写 `public/**`**；凡涉 pyi/schema 落盘一律 s0601 + V2/V3 + Geass。

---

## 〇、V3 输入事实（代码/锚点事实，可逐条复算）

| # | 事实 | 证据 |
|---|---|---|
| **F-1** | 桥**无** `EUREKA_BRIDGE_SEMANTICS` 开关（全模块 0 源码 0 命中） | `findstr /s /c:"EUREKA_BRIDGE_SEMANTICS" modules\模块0_核适配层\*.py` → 0 |
| **F-2** | 桥**无** `/state`、**无** `/api/session/active`、**无** `/aep/*` 路由 | `u0_http_bridge.py:3031-3144`（`_ROUTES`） |
| **F-3** | 桥**有** `/api/session/status`（全量 busy 派生）与 `/healthz`（桥自身死活 + `bridgeCounters`） | `:3097`、`:4367-4402` |
| **F-4** | permission/question 在新核（strict=prokaryon）**网络前 fail-closed 501** | `u0_kernel_adapter.py:1253-1256`、`:1320-1323`、`:1352-1355` |
| **F-5** | `children`：cherry **直连核** `GET /session/{id}/children`（`KERNEL_CHILDREN_MAX_NODES=5000` 仅护直连 BFS），失败回退全表 parentID 派生（回退腿**无**该上限，仅环保护）；核是否提供该端点**未证**（BP `spec §5.1` 自述"F701 当前无 children"，与本调用期望冲突）→ 按 `当前不可判定` 处理，不得单向硬编码 | `EurekaAgentService.ts:7261-7306`（直连 + 上限）、`:7276-7298` + `:7318-7323`（回退）；BP `spec §5.1`；独立复核 `ses_e219c3044ffe3umMFSuM67CbZk`（N1/N2 SUPPORTED） |
| **F-6** | 核 prokaryon **readmodel 缺 4 字段**：`fencing_token`/`executor_shard_id`/`executor_pid`/`active_message_id` → 只可显式 `not_projected`，**不得臆造** | `.eureka/specs/F701_eureka-prokaryon/note.md:486`（F-6） |
| **F-7** | opencode 1.19 **无** `/session/{id}/interrupt`、**无** `/state`；DB `event` 表列 = `id,aggregate_id,seq,type,data`，**无** `event_id/appended_at_ms`（基线臂用镜像合成 `event_id=id`、`appended_at_ms=观察时刻`） | `.eureka/specs/F701_eureka-prokaryon/note.md:482`（F-2）、`:531-532` |
| **F-8** | 读侧微合流 TTL 默认 500ms（`/api/session/status` 等只读端点经 `_coalesced_read`） | `u0_capacity_params.py:149`；`u0_http_bridge.py:3273-3278` |
| **F-9** | 旧消费者唯一 SSE 连接**不带**任何 replay 头，且只解析 `data:` 行 | `GlobalEventStream.ts:235`；`EurekaAgentService.ts:3012` |

> F-6/F-7 直接决定 D2/D4 的可行边界：**核没给的字段，桥只能 `not_projected`/`null+reason`，不得补造**（否则撞主 `checklist §14.3` 红旗 2「桥自建缓存/补偿掩盖核缺失字段」）。

---

## 一、V3-D1 · list / children：直连核 vs 收归桥

| 选项 | 做法 | 优点 | 风险 | 需要的证据 |
|---|---|---|---|---|
| **A（BP spec 默认）** | list/children **直连核只读**；桥不聚合、不存储 | 单一真相；桥不做第二 registry；与 cherry 现有 `listKernelSessionsFromKernel`/`childrenOfKernelSession` 一致 | 绕过桥计数/鉴权；核端点 shape 变更各消费方各自适配 | ① 核端点清单（`GET /session`、`/session/status`、`children` 有/无）；② cherry 直连调用点清单；③ 性能基线（MB-3） |
| **B** | 桥做只读 thin proxy（`/api/session/:id/children`、`/api/session`） | 统一鉴权/计数/形状 | 易被误当权威；须严格 `source=kernel`、`derived=false`、不落库 | 同 A + 代理不得聚合/建树的静态扫描方案 |
| **C** | 桥维护 parent/child 索引 | 查询快 | **第二真相**，与核分叉 | 不适用（**禁止**） |

**事实约束（供裁决，不作推荐依据以外的推断）**：
- F-5：**cherry 已在直连核 `/session/{id}/children`**（`EurekaAgentService.ts:7264`），且已有"失败 → 全表 parentID 派生"的 fail-safe 回退（`:7276-7298` + `:7318-7323`）；**注意** 5000 节点上限只护直连 BFS（`:7306`），回退腿仅环保护 → 大树上回退成本无界，属消费侧已知风险。→ **选项 A 的降级形态在消费侧已存在**，BP 不需要在桥里补树；核端点是否真存在仍须实测（`当前不可判定`）。
- 选 B 的话，`/api/session` 代理会与**既有** `/api/session/status` 语义相邻，须在接口表登记避免"两个 list 面"；且 cherry 已有直连，桥代理会造成**两条树路径**。
- 选 C 直接违反 J-BP-1/J6（禁第二真相），按纪律应否决。

**推荐（材料建议，不代裁）**：**A**；并在 V3 记录中显式写「children 无核端点时 `degraded=children_endpoint_missing`，消费侧回退全表（已存在）」。理由：与 J-BP-1 同向、无新增写面、且与 F-5 的消费侧现状一致（不引入第二树路径）。
**不通过的后果**：BP-1 只能出映射草案；list/children 相关实现 `BLOCKED(v3)`。

---

## 二、V3-D2 · AEP / fencing 暴露取舍

| 面 | 默认（BP spec） | 事实 | 若暴露的附加条件 |
|---|---|---|---|
| `/aep/leases`、`/aep/drain`、`/aep/shards/scale`、`/aep/scale-events` | **不暴露**给产品桥/UI | 桥 `_ROUTES` 无这些路由（F-2） | 仅 loopback + 机器令牌 + 只读 + 不进产品 UI + 独立审计；仍不得成为第二写者 |
| `/healthz` 的 `pool`/`counters` | 只读透传（可脱敏） | 桥 `/healthz` 现为**桥自身** `bridgeCounters`（F-3），**不是**核 AEP pool | 若透传核 pool，需新增只读代理与脱敏规则；不得作控制入口 |
| `fencing_token` | 只读出现在 `state`/`terminal`/`event` | TX 草案 `TerminalEvent/View/SessionStateView` 均含 `fencing_token`（但 F-6：prokaryon **readmodel 缺**该列 → 可能 `not_projected`） | 明确 `not_projected` 时的 null+reason；禁提供 acquire/release |
| lease 操作 | 仅核内部/管理脚本 | 桥无 lease 路由（F-2） | 保持现状 |

**关键冲突（须 V3 显式记）**：TX 契约把 `fencing_token` 列为 `required`（可空），但 F-6 说 readmodel 缺列 → 可能出现「契约要求必填、真相源无值」。这不是 BP 能裁决的，须 **V2/V3 共同确认**：要么 TX/核补投影（A0-ARCH 裁定），要么契约允许 `fencing_token=null + reason=not_projected`。

**推荐（材料建议）**：**不暴露 AEP 管理面；`/healthz` 只读；`fencing_token` 只读且允许 `null+reason=not_projected`**。
**不通过的后果**：不得新增 AEP 路由；`fencing_token` 一律 null+reason，BP-2 判据 `2a` 需放宽到"必填字段存在（值可 null）"。

---

## 三、V3-D3 · permission / question 旧面

| 选项 | 做法 | 事实/影响 |
|---|---|---|
| **A（默认）** | 保持旧路由；新核 **501 fail-closed**；V3 记录为已知能力缺口 | **已实现**（F-4）：`reply_permission`/`reply_question_answers`/`reject_question` 在 strict 后端网络前抛 `EUREKA_CAPABILITY_MISSING` |
| **B** | 新核实现 reply（TX/核契约） | 需 s0601 + TX/核改动；BP 只消费 → V3 记录接口即可 |
| **C** | 桥本地伪造 reply 成功 | **禁止**（假闭合/假裁决；撞 L-6/EC-7） |

**补充事实（BP-3 相关）**：桥 `interrupt` 的"确认"来源含 `abort_response.confirmedAt` 与 strict 后端的 busy 轮询（`u0_kernel_adapter.py:1399-1425`）；治理侧另有"消息 step-finish 或 busy 连续 3 次空"推断（`u0_governance_consumer.py:2685-2716`）。→ 这些都是**非 durable terminal** 的终止推断路径；V3 应记录其与 TX `confirmed_at` 的**优先级**（B 侧只能取 terminal 事件）。

**推荐（材料建议）**：**A**；并把"terminal 后迟到 reply 的语义"（409 由核返回 / 501 能力缺失 / 桥挂起）写进 V3 记录，避免各端各自解释。
**不通过的后果**：不得新增 reply 能力；BP-2/3 保持 501 断言。

---

## 四、V3-D4 · 原生面路由命名（+ 子项 D4.1 事件信封形状）

### 4.1 路由命名

| 原生面 | BP spec 默认 | 与核对齐情况 | 备注 |
|---|---|---|---|
| `GET /api/session/{id}/state` | 默认 | 核 prokaryon 有 `/state`（F-7 反向：opencode 1.19 无） | 需核 `/state` 实际字段集（F-6 缺列风险） |
| `GET /api/session/active` | 默认（或等价） | 核无 `/session/active`；现状由 `/session/status` 派生 | 可命名为 `/api/session/active` 但**必须 `source=kernel`+`observed_at_ms`** |
| `GET /api/event` | 默认 | 已存在（replay 待建） | 新增 `after_seq`/`Last-Event-ID` 为 **additive query/header**，不改旧语义 |
| `GET /api/session/{id}/message?after_seq&limit` | 默认 | 已存在（无参数） | 参数 additive；旧无参调用必须零变化 |

**推荐（材料建议）**：与核路径对齐的这三个名字 + additive 参数；**不新增**第二套命名。

### 4.2 D4.1（子项）事件信封形状：TX 扁平对象 vs BP `{data:...}`

> 这是本 prep 发现的**实质不一致**（`field_disposition_draft.md` M-1/M-2），必须在 V3 记录中定性，否则 BP-1 冻结的映射表与 TX 冲突。

| 选项 | 做法 | 影响 |
|---|---|---|
| **A** | **按 TX 扁平形状**：SSE `data:` 行 = TX `TerminalEvent` 对象本身（无 `data` 包裹） | BP 只需透传 + 加帧头 `id:`/`event:`；与 TX 校验器同源；**BP spec §3.2/§3.4.2 需改** |
| **B** | 桥包一层 `{event_id, ..., data:{...}}` | 与 TX 校验器不同源，易漂移；须定义"data 内字段来自 TX 哪一层"；增加第二转换点 |
| **C** | 两种都发（`data` 内既有扁平键又有 `payload`） | 假兼容、双形状，**禁** |

**业务影响（无论 A/B）**：`confirmed_at` 只能来自 TX `confirmed_at`；**不得**从 `appended_at_ms` 派生（TX 无此字段，F-7 实测基线 DB 亦无）——现有 BP spec 公式须作废（M-2）。

**推荐（材料建议）**：**A**（TX 扁平 + 桥只加帧头）。
**不通过的后果**：BP-1 映射表无法与 TX 对账，`VC-BP-N` 只能 `UNDECIDABLE`。

---

## 五、V3-D5 · 兼容窗口 / 开关默认

| 选项 | 做法 | 事实/影响 |
|---|---|---|
| **A（默认）** | 默认 `compat`；`native` opt-in；开关 `EUREKA_BRIDGE_SEMANTICS=compat|native` | **开关当前不存在**（F-1）→ BP-2..6 前置门 G-5 未满足 |
| **B** | 默认 `native`，`compat` 回退 | 与 P2「旧消费者兼容 > 新能力」相悖；风险高 |
| **C** | 不开开关，永久双发 | 双发 = 双路径/双收口风险（R-8），**禁** |

**推荐（材料建议）**：**A**；开关落点与默认值须在 CP1 写面登记（新增 env 读取点），并提供**回退演练**判据（切回 compat 后旧链零变化）。
**不通过的后果**：BP 实现 `BLOCKED(flag)`；仅允许出草案。

---

## 六、V3 之外、但必须同时呈 PL/V2 的接口差异（不新增 V3 编号）

> 来源：`field_disposition_draft.md §六 M-1..M-13`。这些不是 V3 的"侧门/AEP"决策，而是 **TX 草案 ↔ BP spec 的契约漂移**，须 PL（E2）或 V2 处理：

| 组 | 项 | 需要谁 |
|---|---|---|
| 形状/时刻 | M-1（扁平 vs data）、M-2（`appended_at_ms` 不存在） | V3-D4.1 + PL 登记 |
| TX 缺字段 | M-3（`terminal_seq`/`interrupt_id`/`final_message_id`/`failed_shard_id`/`error_details`）、M-6（`active_message_id`）、M-7（`title`/`parentID`） | V2 additive 或 `null+reason` |
| nullable/单位 | M-4（`terminal.confirmed_at` 可空）、M-8（`observed_at` ISO vs `updated_at_ms`） | BP-1 按 TX 改写 |
| 无契约面 | M-5（message/part 10 项 `UNCLASSIFIED`） | **V2 扩展或 s0601**（否则 FC-BP-1 不过） |
| 第二真相入口 | M-12（`payload` 边界） | BP-8 静态扫描 + 保留名黑名单 |
| 核能力缺口 | F-6（readmodel 缺 4 列） | F701 侧 A0-ARCH 裁定（BP 不修） |

---

## 七、不裁声明与 V3 未过时的合法产出

1. **本材料不替人类/PL 裁决**：以上"推荐"仅列材料建议；V3 结论须 `[V]` + `note.md`（PL 代写）+ `decision_register`（最终报告期）。
2. **V3 未过时 BP 允许**：映射草案（`bp/mapping/**` 草案）、测试桩、golden samples 草案、证据目录骨架。
3. **V3 未过时 BP 禁止**：写 U0/桥产品码、改 `public/**`、新增路由、声称"字段不丢/兼容不破"。
4. **本材料的三值**：材料齐 = `已证明（材料完备）`；V3 结论 = `未开始`；BP 实现 = `未闭合`。
