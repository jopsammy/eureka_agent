# BP · V3 裁决落账记录（人类批准 2026-11-15，全部 A 方案）

> **性质**：裁决**落账**（decision record），不是材料。材料见 `prep/v3_decision_materials.md`（保留为呈裁前证据）。
> **裁决主体**：人类（主线程出口）。**落账执行**：F701-a BP lead。
> **同日 V2**：TX 终止事务契约 **A 方案**已批（7 schema + `U0_kernel_adapter.pyi` 2.1.0；D1=256 / D2 best_effort 关 / D3=600000 / D4 `conflict_scope` 可选 / D5 全字段 required + 可空显式 null / D6 `scope.targets[]` required / D7 不加专用成功码）。
> **关键状态**：V2 已批，但 **`public/` 零写入**（治理不可达；`public/schema/terminal/` 不存在）⇒ **契约未冻结**。BP 只做映射/草案/样例，不写产品码、不写 public。

## 〇、落账总表

| 决策 | 裁决 | 落点（本支线产物） | 状态 |
|---|---|---|---|
| V3-D1 list/children | **A：直连核；桥不建树** | `mapping_table.json.flags` / `invariants INV-10` / `consumers/update_plan.md`（C-07b 保持） / `bp_write_surface_proposal_v2.md`（无 children 路由） | 已落账 |
| V3-D2 AEP/`fencing_token` | **A：不暴露 AEP；`fencing_token` 允许 `null+reason=not_projected`** | `mapping_table.json`（TV-15 / SS-13 备注）/ `blockers B-4` / 写面提案（无 AEP 路由）/ golden samples（`fencing_token` 可 null） | 已落账 |
| V3-D3 permission/question | **A：旧路由 + 新核 501 fail-closed** | `mapping_table.json`（BR-08/09）/ consumer plan（C-09/C-10 保持）/ 写面提案（不改这两组路由） | 已落账 |
| V3-D4 原生路由 | **A：`/api/session/{id}/state`、`/api/session/active`、`/api/event`、`message?after_seq`；`/healthz` 只读** | 写面提案 v2 §1 / consumer plan §3（新路由字段清单）/ mapping `C_STATE` 消费者 | 已落账 |
| V3-D4.1 信封形状 | **A：TX 顶层对象 + 桥只加帧头；默认 compat、native opt-in** | `mapping_table.json.flags` / `blockers B-2` / golden `native/*`（顶层 TX 对象）/ 写面提案 §1（`id:`/`event:` 仅 native） | 已落账 |
| V2 契约 | **A**（见上） | `mapping_table.json.source_contracts` + 版本 1.0.0 对齐 | 已落账（**public 未落盘**） |

---

## 一、V3-D1 · list/children = A（直连核）

- **裁决**：list 与 children **直连核只读**；桥**不新增** `/api/session`、`/api/session/{id}/children` 代理，不维护 parent/child 索引。
- **落点**：
  1. `mapping_table.json` → `flags` 无 children 项；`invariants INV-10`（"bridge 不建第二树路径"）。
  2. `consumers/update_plan.md` → **C-07b 保持**（cherry 已直连 `/children` + 全表回退，`EurekaAgentService.ts:7263-7298`）。
  3. `bp_write_surface_proposal_v2.md` → 路由清单**不含** children/list 代理。
- **影响**：BP-2..8 无 children 相关工作；`VC-BP-*` 不覆盖树构建（归 IS/集成）。
- **已知残余（不阻塞裁决）**：核是否真提供 `/session/{id}/children` 未证（B-6）；cherry 回退腿无节点上限（消费侧风险，已登记 `legacy_consumers.md C-07b`）。
- **回滚**：若后续发现核无 children 且回退不可接受 → 重新开 V3（不在 BP 内私建代理）。

## 二、V3-D2 · AEP = 不暴露；`fencing_token` 可 `null+reason`

- **裁决**：`/aep/leases`、`/aep/drain`、`/aep/shards/scale`、`/aep/scale-events` **不暴露**；`/healthz` 只读；`fencing_token` 只读，**允许 `null + reason=not_projected`**（原生字段仍在）。
- **落点**：
  1. `mapping_table.json` → `TV-15`、`SS-13` 备注；`blockers B-4`（readmodel 缺列，F701 note F-6）。
  2. golden samples → `native_no_terminal.state.json` 中 `terminal.fencing_token=null`（TX schema 对 `status=none` 强制 null，天然对齐）。
  3. 写面提案 → **无 `/aep/*`**；`/healthz` 不改写。
- **影响**：`/state` 判据 `2a` 读作"字段存在、值可 null + reason"；**不**把 null 当"缺失未实现"。
- **回滚**：若 F701 补 readmodel 列 → 去 `null+reason`，不改契约（PATCH 级）。

## 三、V3-D3 · permission/question = A（501 fail-closed）

- **裁决**：旧路由保持；新核（prokaryon）**网络前** 501 `EUREKA_CAPABILITY_MISSING`；**禁止**桥本地伪造成功；terminal 后迟到 reply 依赖核 409 或 501，桥不挂起。
- **落点**：
  1. `mapping_table.json` → `BR-08` / `BR-09`（"新核 501 fail-closed（不合成）"）。
  2. `consumers/update_plan.md` → **C-09 / C-10 / C-10b 保持**（不改调用面）。
  3. 写面提案 → 这两组 handler **零改动**（不列入写面）。
- **现状证据**：`u0_kernel_adapter.py:1253-1256 / 1320-1323 / 1352-1355` 已在 strict 后端网络前抛 `EUREKA_CAPABILITY_MISSING`。
- **影响**：BP-4..8 不新增 reply 能力；`FC-BP-*` 不覆盖该能力。
- **回滚**：若新核实现 reply → 走 s0601 + V3 重开；BP 只消费。

## 四、V3-D4 · 原生路由 = A

- **裁决**：
  - `GET /api/session/{id}/state`
  - `GET /api/session/active`
  - `GET /api/event?session_id=&after_seq=` + `Last-Event-ID`（单会话保证；全局流显式 `replay_scope:"global_unsupported"`）
  - `GET /api/session/{id}/message?after_seq=&limit=`
  - `/healthz` 只读（不改写）
- **落点**：`bp_write_surface_proposal_v2.md §1`（逐文件/区段）；`consumers/update_plan.md §3`（新路由字段清单）；`mapping_table.json`（`C_STATE` 消费者 = `new:state`）。
- **影响**：`/api/session/status` **保持**（C-07 形状 `{data:string[]}` 冻结）；新面 additive。
- **回滚**：新路由不注册即回到现状（旧面不受影响）。

## 五、V3-D4.1 · 信封 = A（TX 顶层 + 桥只加帧头；默认 compat）

- **裁决**：
  - SSE `data:` 行内容 = **TX 顶层对象**（`session.terminal` 事件即 TX `TerminalEvent` 本体），**不包 `{data:{...}}`**；
  - 桥只加帧头 `id: <event_id>` / `event: <type>`（**native 模式**；compat 默认仍只 `data:`）；
  - **默认 `compat`**，`native` 由 `EUREKA_BRIDGE_SEMANTICS=native` opt-in（开关**尚不存在**，B-7）。
- **落点**：
  1. `mapping_table.json` → `flags.default_semantics=compat`、`native_opt_in_flag`；`INV-9`。
  2. golden `native/*` 全部为**顶层 TX 对象**（已通过 TX 校验器）。
  3. `prep/field_disposition_draft.md` 的 **M-1 / M-2 作废**（"BP 假设 `{data}`" 不再成立；以本裁决为准）。
- **影响**：`confirmed_at` 只能用 TX `confirmed_at`（`appended_at_ms` 不存在，红线保留）。
- **回滚**：`EUREKA_BRIDGE_SEMANTICS=compat`（默认）即回到旧行为。

## 六、V2 = A（契约批准，但未落盘）

| 项 | 裁决值 | 对 BP 的约束 |
|---|---|---|
| 7 schema + pyi 2.1.0 | 批准 | BP 映射表以 1.0.0 字段集为准；pyi 新函数待 s0601 落盘后才能实现 |
| D1 `set.ids` ≤256 | 批准 | BP 不解析/裁剪 scope；只投影计数与 `targets[]` |
| D2 `best_effort` 关 | 批准 | BP 不暴露该开关 |
| D3 `deadline_ms` ≤600000 | 批准 | BP 只透传 |
| D4 `conflict_scope` 可选 | 批准 | BP 不投影（不在 V2 五对象外自造） |
| D5 全 required + 显式 null | 批准 | BP 必须逐字段判 null，**不得补默认** |
| D6 `scope.targets[]` required | 批准 | `/state.terminal.scope.targets[]` 必投影（TV-S1） |
| D7 无新成功码 | 批准 | BP 不改错误码集合 |

**契约冻结门**：`public/schema/terminal/**` 未落盘 ⇒ **未冻结**。BP-2..8 产品码 `BLOCKED(public_not_landed)`；BP-1 仅映射/样例/提案。

---

## 七、回滚总表

| 决策 | 回滚动作 | 触发 |
|---|---|---|
| D1 | 重开 V3（不私建桥代理） | 核无 children 且消费侧回退不可接受 |
| D2 | 去掉 `null+reason=not_projected` | F701 补 readmodel 列 |
| D3 | 走 s0601 增 reply 能力 | 新核实现 permission/question reply |
| D4 | 不注册新路由 | 路由命名/契约冲突（E2） |
| D4.1 | 切 `compat`（默认） | native 组件异常 / 旧端解析不兼容 |
| V2 | 保留草案；不得实现先跑 | 人类撤回 / 字段回调 |

## 八、未决与上呈（不私裁）

| id | 未决 | 影响 | 归属 |
|---|---|---|---|
| **B-1** | `public/schema/terminal/**` 未落盘（治理不可达） | 契约冻结 / 实现门 | Geass + s0601 |
| **B-2** | 非 terminal 事件 `seq` 来源未证 | 全事件 replay（FC-BP-4） | MB-3 / TX-2 |
| **B-3** | message/part 无 V2 契约（10 项 unsupported） | `message?after_seq` 原生形状 | PL / V2 |
| **B-4** | readmodel 缺 `fencing_token`/`executor_*`/`active_message_id` | `/state` 字段完整性 | F701 A0-ARCH |
| **B-5** | `status=none` 仍要求 `scope.targets>=1`（M-14） | `/state` 无终止时的占位语义 | TX/V2 澄清 |
| **B-6** | 核 `children` 端点有无未证 | V3-D1 的降级形态 | MB-3 / 核 |
| **B-7** | `EUREKA_BRIDGE_SEMANTICS` 不存在（G-5 未满足） | native opt-in | BP-1 落点 + PL 登记 |

> **边界句**：V3/V2 裁决已落账；**契约未冻结**（public 未落盘）；**BP 未实现、未闭合；F701-a 未闭合；R14 未跑。**
