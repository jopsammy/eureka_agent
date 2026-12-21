# W1 独立验证报告 · Prokaryon/HSG 生产接线（INDEPENDENT_VERIFY）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill；本文件继续向下传递该召回块。
>
> 角色：lelouch/Zero 全面授权支线下的**独立验证叶**（非 W1 参与者）。
> 日期：2026-11-19（验证窗口约 11:19–11:45 本地）。
> 唯一写面：本文件。另仅写系统临时目录下的只读探针脚本与其输出（`C:\Users\jopsa\AppData\Local\Temp\opencode\**`）。**未修改**任何代码/测试/数据/`public/`/`.eureka/`/`.anchors/`/prompt/UI/Cherry；**未启停**共享核/桥/Cherry；未跑 live/真实模型；测试经 F40 唯一入口且未改测试。

---

## 0. 交接三段

1. **工程过程**：读 `02_prokaryon_hsg_wiring_audit.md`、`04_full_authorization_plan.md`、`contract_v2/**`（README / CONTRACT_DIFF / S0601_REQUEST / 草案 schema / 测试）、`w1/REPORT.md`、`w1/GROUP_CONTRACT.md`、`w1/LEDGER.md`、`w1/test_w1_integration.py`；逐段读 W1 改动实现（模块0 `u0_anchor_d2/u0_kernel_adapter/u0_http_bridge/u0_hsg_signal/u0_anchor_index/u0_injection_formatter`、模块13 `signal_api/leaves.py`、模块14 `cui/closure_provider|compat|cli`、`core/runtime`、`core/freshness`）与 Prokaryon 事实源（`session/execution.py`、`session/http_api.py`、`session/builtin_tools.py`）；经 F40 复跑 W1 集成 + 4 叶（绿/红）+ contract_v2（绿/红）；写独立只读探针复算 D2/leaf/CUI/segment/501 与 schema fail-closed；只读 GET 当前运行实例；核对保护面 mtime；核对契约治理事务终态。
2. **交接状态**：**未闭合（组级实现 PASS；生产生效 UNDECIDABLE(not_loaded)；契约 gate 未解除）**。
3. **最终结果**：见 §2–§9。W1 在其声明边界内的实现与测试判据经独立复算**成立**；但**不等于契约已落、不等于 live 已证、不等于产品闭合**。

---

## 1. 四值总体结论

| 对象 | 结论 | 依据 |
|---|---|---|
| W1 组级实现（D2 配对 / pending / index / formatter / leaf / CUI provider / 身份与 501） | **PASS（边界内）** | 独立探针复算 + F40 复跑全绿红 |
| W1 测试判据（非恒真 / 真实事件形状 / 驱动真实代码） | **PASS（附测试设计局限）** | 见 §4、§7-D-T |
| 生产运行期生效（新路由/新观测块/身份探测/strict） | **UNDECIDABLE(not_loaded)** | 运行实例 pid 19076 启动于 11-19 07:16，早于 W1 代码落盘（10:31–11:01）；`/api/hsg/injection/segment`=404，`/healthz` 无 `anchorD2.index`/`hsg`，`kernel_backend.source=canonical` |
| 契约 gate（`change_record.source=prokaryon_tool` / anchor-header v2） | **未解除（awaiting_human）** | `public/` 未变；治理事务 `f37-hsg-contract-v2-change-record-20261119`=awaiting_human |
| live / 真实模型 / 产品闭合 | **未证（N/A）** | 本叶未跑 live；W1 亦未跑 |

**一句话**：W1 的「代码 + 组内测试证据」独立复算为 PASS；「生产生效」「契约生效」「live」「产品闭合」四项均不成立。

---

## 2. 逐项验证结论（PASS / FAIL / UNDECIDABLE）

### 2.1 tool.call / tool.result 配对（`u0_anchor_d2.py`）

独立探针（直接驱动真实实现、临时 pending 目录、不改测试）结果：

| 场景 | 观测 | 判定 |
|---|---|---|
| flag 默认关（成功写） | `prokaryon_tool.enabled=false`，`change_records=0`，`rows=0`，返回 None | ✅ PASS |
| flag 开 + 成功写 | `change_records=1`，`rows=1`，`pending=1`，`anchor_id=A-IND` | ✅ PASS |
| 失败写（ok=false） | `Δchange_records=0`，`failed_writes=1` | ✅ PASS |
| 孤儿 result（无 call） | `Δchange_records=0`，`orphan_results=1` | ✅ PASS |
| 重放（同 result 两次） | `Δrefire=0`，`replays=1` | ✅ PASS |
| delete / rename（Prokaryon 无此工具） | `Δchange_records=0`，`unsupported_tools=2`（显式 DEGRADED，不制造 absence） | ✅ PASS |
| read / 非写工具 | `Δchange_records=0`，`non_write_calls=1` | ✅ PASS |
| draft schema 不可读 | 抛 `D2Error code=D2-E-SCHEMA`，`rows=0`，`change_records=0`，`wire.failed=1` | ✅ PASS（fail-closed） |

补充核对：
- Prokaryon `ALLOWED_TOOL_NAMES = (f701_echo, task, bash, read, write, governance_submit)`，**确无 delete/rename/move**；`unsupported` 分支属防御正确。
- `source=prokaryon_tool` 仅在 flag 开启时进入；flag 默认关；`public/schema/anchor/change_record.schema.json` 仍为 `a1/rdcw/usn/git/reconcile`（**未落 prokaryon_tool**）。
- 真实事件形状：Prokaryon `_append_tool` 的 durable `data` 不含 `sessionID`；`http_api._opencode_event_payload` 把 `aggregate_id` 注入 `properties.sessionID`。U0 经 `/api/event` SSE 消费，fixture 带 `sessionID` 是**送达 U0 的真实形状**（合理）。注意：直读 durable store 的 future consumer 不会自动带 `sessionID`。

### 2.2 pending / index / formatter / leaf_provider

| 断言 | 观测 | 判定 |
|---|---|---|
| 真实 `AnchorRecord`→`AnchorLeaf` | 1 leaf，`subject_id=docs/…`、`body_hash` 匹配、`authority=={}` | ✅ PASS |
| 无源不空 fold（provider 异常上抛→push `ok=False`） | 注入 raising leaf_provider：`push_boundary` 返回 `ok=False` + `error` | ✅ PASS |
| injection segment 无 index → 503 | `_ANCHOR_INDEX_BACKEND=None` → `503 hsg_injection_unavailable` | ✅ PASS |
| `max_items=0` → 400 语义 | `hsg_injection_segment_payload` 抛 `ValueError`（经 `_send_error`→400） | ✅ PASS |
| 新路由登记 | `_BP2_NATIVE_ROUTES` 含 `^/api/hsg/injection/segment$` | ✅ PASS |
| 持久 index 单写 / BUSY 降级 | `_PersistentD2Index.upsert` 捕获 `IDX-E-BUSY`→`degraded`，不向消费线程抛；L3 覆盖 | ✅ PASS |
| pending 未配置 ≠ 无 pending | `pending_available()=False` 且 `pending_rows()=[]` 有区分 | ✅ PASS |

### 2.3 CUI closure pending provider（模块14）

| 断言 | 观测 | 判定 |
|---|---|---|
| production composition root 注入 | `cui/cli.py::_build_runtime` 默认 `attach_d2_closure_provider`，`EUREKA_CUI_CLOSURE_PROVIDER=0` 回退 | ✅ PASS（CLI 路径） |
| pending blocking | block 行 → `REJECTED/pending_candidates`，`pending_count>=1` | ✅ PASS |
| provider error fail-closed | provider raise → `REJECTED/pending_unavailable` | ✅ PASS |
| homura_down | `PENDING_ARBITRATION/homura_not_fresh` | ✅ PASS |
| fresh + 无阻塞才放行 | `closure_relevant=false` + FRESH → `ALLOWED/ok` | ✅ PASS |
| 单源委托（防双份漂移） | `compat.TrackARuntime._closure_policy` 委托 `closure_provider.closure_policy` | ✅ PASS |
| 语义边界 | 代码/注释明确 CUI checkpoint ≠ Prokaryon closure，只共用 pending 真值源 | ✅ PASS |

> 说明：`cui.api.create_runtime` / `compat.TrackARuntime` 这两条非 CLI 入口**不自动注入** provider（TrackARuntime 构造时 `_closure_pending_provider=None`）。仓内未发现非 CLI 的非测试生产宿主；若未来出现 IPC 宿主直用 `create_runtime`，需显式 attach（见 §8-P2）。

### 2.4 bridge backend 身份探测 / 501 / 错误反馈

| 断言 | 观测/代码 | 判定 |
|---|---|---|
| `_request_json` 非 2xx 附 `error_code`/`http_status` | `u0_kernel_adapter.py:1273-1291` 从响应体 JSON 提取 `code/error_code`，挂 `http_status` | ✅ PASS（代码） |
| `error_status` 501 不被 502 掩盖 | `error_code==EUREKA_CAPABILITY_MISSING`→501（优先）；`http_status==501`→501（在 PermissionReplyError→502 之前） | ✅ PASS（探针：E501→501） |
| `_error_payload` add-only `status/retryable` | `error.status=501`、`retryable=false` | ✅ PASS |
| 身份探测 `canonical_probe` | 代码存在；**运行实例未加载**（`source=canonical`） | **UNDECIDABLE(not_loaded)** |

> 注：探针用「仅带 `http_status=502` 无 `error_code`」的合成异常得到 `500`（既有分支，非 W1 改动引入）；W1 只新增 501 兜底，未改非 501 映射。

### 2.5 未写保护面 / 未启用真实生产 flag

| 检查 | 结果 |
|---|---|
| `public/` 今日 09:00 后被改 | **无** |
| `.eureka/` 今日 09:00 后被改 | 仅 `sessions.index.db(-wal/-shm)`（09:29–09:40，opencode 运行时会话索引，非 W1） |
| `.anchors/` 今日 09:00 后被改 | **无**（最近 06:02，早于 W1 窗口） |
| 三份 Homura prompt | **未变**（11-16 21:21） |
| `modules/模块8_IDE协同面`（UI）| 今日 09:00 后**无**写 |
| `.opencode/` | 今日 09:00 后**无**写 |
| `public/schema/anchor/anchor_header_v2.schema.json` | **不存在**（未落位） |
| `prokaryon_tool` 生产写入 | flag 默认关（代码默认 False）；且 public schema 无该枚举 → 即便误开也会 `D2-E-SCHEMA` fail-closed |

### 2.6 运行期端点只读状态

只读 GET（127.0.0.1）：

| 端点 | 观测 | 判定 |
|---|---|---|
| `8770 /healthz` | 200；`anchorD2` **无 `index` 块**、**无 `hsg` 块**；`kernel_backend={backend:opencode,source:canonical,strict:false}`；pid 19076，`startedAt=1795043767.962`（11-19 07:16:07） | **UNDECIDABLE(not_loaded)**：进程早于 W1 代码落盘 |
| `8770 /api/hsg/injection/segment` | **404**「桥接未暴露端点」 | 新路由未加载 |
| `23336 /healthz` | 200 `ready=true, role=executor, pid=9568` | 共享核存活（未干预） |
| `8770 /api/madoka/state` | `enabled=true, mode=eureka`（rev 82） | 当前 eureka 态；与 W1 回归时的「madoka OFF」历史理由不同（见 §7） |

> 结论：W1 的新路由/新观测块/身份探测**尚未在运行实例生效**，按纪律记 `UNDECIDABLE(not_loaded)`，**不得**写成“已生效”。

---

## 3. 契约 gate 与生产 flag

| 项 | 状态 |
|---|---|
| `ChangeRecord.source` 增 `prokaryon_tool` | **未落位**：public 仍 5 值；治理事务 `f37-hsg-contract-v2-change-record-20261119` = `awaiting_human`（`governance_query` 实测） |
| `anchor-header/v2` + `relations[]` | **未落位**：`f37-hsg-contract-v2-header-20261119` 亦 `question_asked/awaiting_human`；public 无 v2 文件 |
| 生产 flag 默认值 | `EUREKA_ANCHOR_D2_PROKARYON_TOOL` 默认**关**；持久 index 默认**关**（无 `EUREKA_ANCHOR_INDEX_DIR`）；pending 默认**开**；HSG leaf provider 默认**开**（D2 不可用则 fail-closed）；CUI closure provider 默认**开**（仅 CLI 根） |
| 运行实例实际 env | **UNDECIDABLE(not_loaded)**：旧装配不含 W1 flag 读取面 |

> 契约未解 → 生产写入被 flag 关断；W1 的「生产默认安全」与「不宣称契约生效」判断成立。

---

## 4. F40 复跑（唯一入口；证据写临时目录，不改仓内测试）

所有命令均经 `test_reports/_harness/test_entry_adapter.py`。

| 复跑 | 结果 | 关键数值 |
|---|---|---|
| 集成 `test_w1_integration.py --mode green` | **PASS 7/7** | wall 2.613s；child RSS 峰值 60.9MB；avail min 9895.7MB；exit 0 |
| 集成 `--mode red` | **PASS（RED_PROOF_OK 7/7）** | 7/7 全 AssertionError |
| L1 `test_f37_w1_d2_prokaryon_tool.py` green/red | **PASS / PASS** | red：15 tests 全 AssertionError（RED_PROOF_OK） |
| L2 `test_f37_w1_kernel_identity.py` green/red | **PASS / PASS** | red：12/12 RED_OK |
| L3 `test_f37_w1_bridge_composition.py` green/red | **PASS / PASS** | red：17 tests 全 AssertionError |
| L4 `test_f37_w1_leaf_cui.py` green/red | **PASS / PASS** | red：29/29 全 AssertionError |
| `contract_v2_test.py` green/red | **PASS / PASS** | green 40 cases；red 40 全 AssertionError |

- 复跑与 W1 REPORT §4 声明的计数一致（15/12/17/29/7/40）。
- **观察**：W1 自己的 `evidence/integration/f40_green/adapter.log` 显示 03:08、03:09 两次 green `FAIL(rc=1)` 后 03:09:52、03:10:30 才 PASS；本叶 03:21 复跑一次即 PASS。未能复现该早期失败（可能是作者期中间态），登记为观察，不作产品结论。

---

## 5. 红先证复核（区分力 / 非镜像）

| 判据 | 红先证形式 | 区分力结论 |
|---|---|---|
| 失败写不产 ChangeRecord | L1/integration red 断言反事实→AssertionError | 判据可红（非恒真） |
| pending 阻断 closure | integration `cui_gate_blocks_on_pending` red 变红 | 可红 |
| 无源不产生空 fold / 空 segment | integration `push_raising` / `segment_no_index` 正向断言；red 变红 | 可红 |
| 非法 source 拒绝 | contract_v2 red + `invalid_change_record_source.json` 双拒绝 | 可红 |

**局限（必须记录）**：
- 集成的 red 模式是「反事实断言」——`RED` 时 `assert red`（`red` 为 green 条件的取反）。它证明「红分支可触发」，但**结构上无法证明实现“错而稳定”**时会被发现（恒真反驳力弱）。这是本项目既有红先证口径，非本叶可改。
- 集成/L1–L4 直接 **import 真实实现**并驱动真实代码（故非“镜像实现造绿”）；但 oracle 与实现同源（无独立重写），因此绿只证明「真实代码行为如断言」，不是「独立证明正确」。fixture 使用真实 Prokaryon 形状（`tool.call/result`，`arguments` 为 JSON 字符串，`sessionID` 已补），已与 `execution.py`/`http_api.py` 源对照。

---

## 6. 关键源码事实（本叶独立核对，非引述）

- `_map_v1_event` 对 `tool.call`/`tool.result` **原样透传**（`return [event]`），D2 能收到带 `sessionID` 的事件。
- `_consume_governance_event` 分三条独立 try：`feed_kernel_event` / `hsg observe` / `d2 observe`，互不饿死。
- `_prok_record_result` 用 **tool.call 的 arguments.content** 计算 body_hash；Prokaryon `_run_write` 以 `content.encode("utf-8")` **逐字原子写**，故二者当前一致。
- `cui/core/runtime.closure_gate()`：无 policy→`ALLOWED/no_policy`；policy 抛异常/非 mapping/缺键→`REJECTED`（fail-closed）；`checkpoint()` 首行消费该 gate。
- `closure_policy` 读 `runtime.freshness.snapshot()`，`FreshnessTracker.snapshot()` 确含 `homura_down`。

---

## 7. `test_u0_bridge_terminal_routes` 失败归因（D-T vs 产品）

- 复跑（F40，`--out` 写临时目录）：`Ran 31 tests`，**唯一失败** `test_green_no_bridge_aggregation_or_aep`：`AssertionError: 0 != 1` 于 `self.assertEqual(0, self._request_count("/session"))`。
- 根因：测试（最后改动 11-16）早于 **GB2 Wave3**（`u0_gb2_endpoints`，11-17 证据）新增 `/api/session/:sid/children`；该路由经 `_gb2.fetch_children` **有意派生自 `GET /session`**。测试仍断言「children 不触达 `/session`」，属于**陈旧期望**。
- 归因：**D-T5（stale/契约漂移）+ D-T3（fixture 期望）**，**非 W1 引入，非产品红**。W1 未改 `_ROUTES` 冻结表，仅向 `_BP2_NATIVE_ROUTES` add-only 新增 segment 路由；children 由 GB2 落地。是否「children 应聚合」属 GB2 owner 决策，超出 W1。
- 附：W1 回归 `63 passed, 1 deselected`；deselect 项 `test_create_session_emits_session_start` 的理由为「madoka OFF」。本叶当前只读 `/api/madoka/state` 显示 `enabled=true/eureka`，该理由**可能是运行时点差异**，登记为观察（未重跑该案，避免越界 live 面）。

---

## 8. 残余风险（本叶独立发现；含 W1 自述项）

### P0（阻断）：无
无保护面写入、无 production flag 误开、无 live 冒充、无假闭合声明。

### P1（需在下一波前解决/明示）
1. **pending 永不清理 → CUI 永久阻断**：PendingStore 只 append；CUI 每次 checkpoint 读全量 JSONL，凡 `closure_relevant is not False` 即 REJECTED，无 ack/TTL 过滤。一旦产生 blocking pending，除非外部（Homura 正式化/人工）移除该行，closure 将**持续 REJECTED**（fail-closed 方向安全，但会过度阻断）。
2. **bridge 关闭 pending 与 CUI 门控不同步**：`EUREKA_ANCHOR_PENDING=0` 只关 D2 写面；CUI provider 仍读默认目录（可能旧行），出现「桥不写但 CUI 仍拦」的一致性缺口。

### P2（记录，下一波处理）
1. **生产默认 schema 路径指向 test_reports**：`DEFAULT_CHANGE_RECORD_SCHEMA` 默认 `test_reports/f37/hsg/full_authorization/contract_v2/change_record_v2.schema.json`。契约落 `public/` 后必须改指 `public/schema/anchor/change_record.schema.json`；若 test_reports 被清理，flag-on 会 fail-closed（当前 flag 默认关，风险受控）。
2. **路径来源与字节未对账**：D2 用 `tool.call.arguments.path`（严格 canonical，`./`、反斜杠、冗余段直接拒绝→degraded），而非结果 `tool.result.content.path`（权威 rel）。合法但非规范路径的“成功写”可被 Prokaryon 写入却**不产生 ChangeRecord**（仅 degraded 计数）。亦未校验 `tool.result.content.bytes == len(recorded content)`。
3. **degraded index 下 segment 可返回“空但 complete”**：`/api/hsg/injection/segment` 只要 backend 对象存在即返回 200；`build_segment` 对缺失行 `continue`，在 BUSY upsert 后可能产出 `items=[]` 且 `coverage.state=complete`，被下游 `is_confirmed_empty` 误读为「确认无锚点」。建议 index `degraded` 时改 503 或 coverage not_ready。默认 index 关，概率低。
4. **`wire_status()` 无 `index` 块**（仅 `/healthz.anchorD2.index`）；W1 已自述，属观测缺口。
5. **真实叶 `authority={}`** → fold 保守判 critical（噪声）；W1 已自述，待 authority/evidence 来源。
6. **非 CLI CUI 宿主不入 provider**：`create_runtime`/`TrackARuntime` 不自动 attach；当前无此类生产宿主，需在引入前补。

### D-T（测试缺陷类，记录）
- D-T5/D-T3：`test_green_no_bridge_aggregation_or_aep` 陈旧期望（§7）。
- D-T1（弱）：集成 red 为反事实断言，反驳力弱（§5）。
- 环境并发观察：验证窗口内 `modules/模块0_核适配层/u0_governance_consumer.py`（11:39）、`test_u0.py`（11:37）被**非本叶、非 W1** 改动；本叶全部测试运行（≤11:26）早于该改动，证据未受污染；后续复跑应在该并发写入稳定后进行。

---

## 9. 下一波是否可进（建议）

- **W1 组级实现/测试：可判 PASS 并继续**（在“契约未落、生产默认关、未重启”的边界内）。
- **不可**据此进入：live 对账、生产启用 prokaryon_tool、契约“已生效”声明、UI/迁移波次。
- 进入下一波前的最小动作：
  1. 人类裁决两条 contract 事务（`f37-hsg-contract-v2-header-20261119` / `...-change-record-20261119`）→ Geass 落 `public/` + CHANGELOG + 重跑同一 oracle；
  2. 落位后把 `DEFAULT_CHANGE_RECORD_SCHEMA` 改指 public，并决定 `prokaryon_tool` 生产默认开启的受控窗口（需重启 + 跨线通告）；
  3. 明确 pending 生命周期（谁消费/清理、TTL 如何参与 CUI gate），解除 §8-P1；
  4. 处理 GB2 children 陈旧测试归属（owner 决策，D-T5）；
  5. 受控重启后进行运行期复核（新路由 404→503/200、`/healthz.anchorD2.index`、`hsg.leaf_provider`、`canonical_probe`），本轮记 `UNDECIDABLE(not_loaded)`。

---

## 10. 边界声明（强制）

- **W1 ≠ 契约已落**：`prokaryon_tool` / anchor-header v2 均未落 `public/`，治理事务 `awaiting_human`。
- **W1 ≠ live 已证**：未跑真实 Prokaryon session/model；`wire_status.ingested/rows` 的实机三方对账未发生。
- **W1 ≠ 产品闭合**：运行实例为旧装配；CUI/leaf/index 的生产生效点均为“下次启动”。
- 本报告是**独立验证结论**，非闭合判决；闭合由主张者 + 人类裁定。

---

## 11. 收口补记（**lead 追加，非独立复核**；2026-11-19 晚）

> 性质声明：以下由 W1 组 lead 追加，用于**更新引用与状态**；**不改写**本报告 §1–§10 的原独立结论（其结论对应的是“契约未落 / 代码首轮”时点）。独立复核应在受控重启后另行执行。

### 11.1 状态更新（取代 §1/§3 的契约 gate 行）

| 项 | 首轮验证（§1/§3） | 收口后 |
|---|---|---|
| `change_record` `prokaryon_tool` | 未落位 / awaiting_human | **已落 public 1.1.0**（`5fe0c593…`；v1 冻结；`geass_landing/REPORT.md`） |
| `anchor-header/v2` + `relations[]` | 未落位 | **已落 public**（`a9d2c8e0…` / `a6e73899…`） |
| 生产默认 schema | draft `contract_v2/` | **`public/schema/anchor/change_record.schema.json`**（draft 仅测试 env 覆盖） |
| `EUREKA_ANCHOR_D2_PROKARYON_TOOL` | 默认关 | **默认开**；显式 `0/false/off/no` 回退 |
| 生产运行期 | `UNDECIDABLE(not_loaded)` | **仍 `UNDECIDABLE(not_loaded)`**：本轮未重启（见 §11.4） |

### 11.2 §8-P1/P2 处置

- **P1-1（pending 永不清理 / 永久阻断）**：已加 `ack_pending()`（append-only `pending_ack.jsonl`，支持 `until` 临时 ack）+ `pending_status()` + `pending_blocking_rows()`。**TTL 过期不自动解除**（仍 blocking 且 `expired=True`）——有意保持 fail-closed；解除须显式 ack。
- **P1-2（`EUREKA_ANCHOR_PENDING=0` 不同步）**：已改为单一总开关——D2 不建 store、`default_pending_dir()==""`、CUI `d2_pending_provider()` 在未显式 dir 时短路返回 `[]`（不读默认目录）并暴露 `pending_provider_status().disabled=True`。测试覆盖 `EUREKA_ANCHOR_PENDING=0`。
- **P2-1（默认 schema 指 test_reports）**：已改 public；`public_schema_paths()` 暴露 change_record/header_v1/header_v2/relations。
- **P2-3（degraded index 可返回空 complete segment）**：已改为 index `degraded` → **503 `hsg_injection_degraded`**；snapshot 在 `blind>0`/degraded 且零行时 503。
- 另补：**relations 捕获**（v2-only，逐项 public schema + 自指拒绝）、`GET /api/hsg/snapshot`、`GET /api/hsg/pending`、`relation_rows()`（模块级包装由 lead 集成补齐）。

### 11.3 F40 复跑证据（收口轮；绿 + 红先证）

| 运行 | 结果 |
|---|---|
| public landed oracle `geass_landing/landed_contract_test.py` | green **60/60**（`20261119T042651Z_24744`）；red 60/60 AssertionError（`…42652Z_8516`） |
| L5 `test_f37_w1_d2_closeout.py` | green 6/6、red 6/6（`…42654Z_6388` / `…42657Z_17136`） |
| L6 `test_f37_w1_snapshot.py` | green 12/12、red 12/12（`…42700Z_23868` / `…42703Z_3400`） |
| L7 `test_f37_w1_leaf_cui.py` | green 32/32、red 32/32（`…42707Z_2932` / `…42708Z_2228`） |
| L1 回归（默认开启） | green 15/15、red 15/15（`…42727Z_28516` / `…42730Z_5684`） |
| 组级集成（11 案） | green PASS、red PASS（`…42637Z_29484` / `…42640Z_11256`） |
| 定向回归 | PASS 63（`…42733Z_35340`） |

证据：`w1/evidence/closeout/**`、`w1/evidence/integration/**`、`geass_landing/evidence/**`。

### 11.4 重启加载清单（未执行）

1. bridge：新路由（`/api/hsg/snapshot|pending`；`injection/segment` 已在代码但旧实例 404）、`prokaryon_tool` 默认开启、public schema 默认、pending ack/TTL、segment degraded、身份探测、healthz 新块。
2. CUI：CLI 下次启动注入 provider（`EUREKA_CUI_CLOSURE_PROVIDER` 默认 1）。
3. 若需 strict fail-closed：重启前设 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`。
4. 重启前一切运行期行为保持 `UNDECIDABLE(not_loaded)`；重启后须做 §2.6 同口径读回复核并另立独立验证。

### 11.5 仍存残余（未因收口消除）

- **未 live**：D2 映射仍为真实 Prokaryon 形状 fixture，未跑 live session/model；三方对账待 live 窗口。
- **ack 并发**：append-only 无跨进程锁；重复 ack 语义幂等、并发追加原子性未证。
- **relations 可区分性**：`relation_rows()` 仅返回 ≥1 边；v2 `relations:[]` 与“未捕获”在 D2 层不可区分；snapshot 用 `state` 显式标注，不作“确认无关系”强断言。
- **index degraded 粘滞**：BUSY 后需重启复位（保守 503）。
- **非 CLI CUI 宿主**：`create_runtime`/`TrackARuntime` 直用仍不自动 attach（当前无此类生产宿主）。
- **历史 draft oracle**：`contract_v2_test.py` 39/40，唯一失败项是落盘前期望；当前 oracle = `landed_contract_test.py`（不改历史文件）。
- **D-T 类**：§7 的 GB2 children 陈旧测试；§5 反事实红先证反驳力弱（既有口径）。
