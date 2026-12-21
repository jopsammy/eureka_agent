# W1 REPORT · Prokaryon / HSG 生产接线（GL-DATA）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill；本文件继续向下传递该召回块。
>
> 日期：2026-11-19（首轮）／2026-11-19 晚 **收口补记**｜owner：GL-DATA（W1 中层）｜组级契约：[GROUP_CONTRACT.md](GROUP_CONTRACT.md)（v0 + 收口 v1 §9–§14）｜台账：[LEDGER.md](LEDGER.md)
> 判定：**代码 + 组内测试已收口；仍不宣称闭合**。契约已由 Geass 落 `public/`（1.1.0 + v2/relations），生产默认已切换；共享核/桥**未重启**，运行实例仍是旧装配；**未跑 live/模型**。
> 三值：完成项 = 已实现且绿+红证据齐；契约阻塞项 = **已解除（public 已落）**；未闭合项 = 见 §6（重启加载 / live / 残余）。

---

## 0. 交接三段

1. **工程过程**：首轮：读 01/02/04 与 draft contract、当前模块0/13/14 代码；冻结组级契约 v0；并行派 L1（D2 配对）/ L2（adapter 身份与错误）/ L3（bridge 装配）/ L4（leaf + CUI）；四叶各自 F40 双跑；组级集成 + 定向回归。**收口轮**：Geass 落 public 后，派 L5（D2 收口：public 默认路径 / 默认开启 / pending ack·TTL·总开关 / relations 捕获）/ L6（bridge 收口：snapshot / pending 只读面 / segment degraded）/ L7（CUI 总开关与 blocking 真值源）；组级更新集成（11 案）+ 公开契约 oracle + 定向回归。
2. **交接状态**：**未闭合（生产未加载 / 未 live）**。代码/测试/证据落盘；生产默认：`prokaryon_tool` **开（可 env=0 回退）**、public schema 默认、pending 开（ack/TTL/总开关）、持久 index 关、leaf provider 开、CUI provider 开。
3. **最终结果**：见 §2-§9；task_id 见 LEDGER。

---

## 1. 端点 / 数据流（本次真正接上的部分）

```text
Prokaryon tool.call / tool.result (durable, data.sessionID 已补)
  → U0 adapter 透传（_map_v1_event 未识别类型原样通行）
  → bridge 治理消费线程 _consume_governance_event
      ├─ u0_hsg_signal.observe_kernel_event（四边界，未改）
      └─ u0_anchor_d2.observe_kernel_event
            └─ [flag] tool.call/result 配对 → ChangeRecord(source=prokaryon_tool)
                 → AnchorD2.apply_change → AnchorIndex + PendingStore(JSONL)
                 →（可选）持久 u0_anchor_index 镜像
  → u0_hsg_signal.make_d2_leaf_provider → module13 signal_api.leaves.from_anchor_records
      → signal_api.push(boundary, leaves)（真实叶，不再空 fold）
  → u0_cui closure_provider（同一 pending JSONL 真值源）
      → CUI checkpoint closure gate（blocking / provider error / homura_down）
  → GET /api/hsg/injection/segment → u0_injection_formatter.build_segment（只读）
```

| 端点 / 装配点 | 变化 | 状态 |
|---|---|---|
| Prokaryon `tool.call/result` → D2 | L1 新增配对识别（flag 控） | 已接线（默认关） |
| `PendingStore`（D2 pending JSONL） | L1 暴露；L3 启动激活 | 已接线（默认开） |
| `u0_anchor_index` 持久 index | L3 `EUREKA_ANCHOR_INDEX_DIR` 注入 + 行镜像 | 已接线（默认关） |
| `GET /api/hsg/injection/segment` | L3 add-only 只读路由（BP2 表，不动 `_ROUTES` 冻结表） | 已接线（index 未启用 → 503 显式） |
| HSG push `leaf_provider` | L3 装配 L4 工厂（`EUREKA_HSG_LEAF_PROVIDER`，默认开） | 已接线 |
| CUI `checkpoint()` closure gate | L4 provider + CLI composition root（`EUREKA_CUI_CLOSURE_PROVIDER`，默认开） | 已接线 |
| `/healthz.kernel_backend` | L2 身份探测 `canonical_probe`（add-only） | 已实现（部署 env 未应用） |
| 501 拒绝反馈 | L2 异常附 `error_code/http_status`；L3 501 兜底 + `error.status/retryable` | 已实现 |

---

## 2. 完成项（按 W1 目标）

### 2.1 Bridge backend 身份与 501 可读性（目标 1）
- `u0_kernel_adapter.py`：`_request_json` 非 2xx 解析 JSON 体 `code/error_code` → 异常附 `error_code`、`http_status`；`kernel_backend_info()` 在 env 未显式设置时探测 `/healthz`→`/api/health`，prokaryon 标识 → `backend="prokaryon"`, `strict=False`, `source="canonical_probe"`（**不改 strict 行为**；strict 仍只由 `EUREKA_KERNEL_BACKEND` 决定）。
- `u0_http_bridge.py`：`error_status` 增加 `http_status==501 → 501` 兜底；`_error_payload` add-only `error.status` / `error.retryable`。
- **启动参数 patch（未应用、未重启）**：
  ```powershell
  $env:EUREKA_KERNEL_BACKEND = "prokaryon"
  $env:EUREKA_KERNEL_BASE_URL = "http://127.0.0.1:23336"
  ```
  应用后 strict fail-closed 生效，permission/question reply 在网络前返回 501 `EUREKA_CAPABILITY_MISSING`。不应用时，上游 501 也已能带 `error.code` 透出（L2/L3），不再退化为无 code 的 502。

### 2.2 Prokaryon tool.call/tool.result → D2（目标 2）
- `u0_anchor_d2.py`：`tool.call`/`tool.result` 按 `(sessionID, tool_call_id)` 配对（bounded 512 / TTL 300s）；成功 write → 恰好 1 条 ChangeRecord（`source=prokaryon_tool`, `version=1.1.0`, `seq`/`ts` int≥0，modify 带 index `before_hash`）；失败写 0 条 + `failed_writes`；无配对 0 条 + `orphan_results`；重放 0 条 + `replays`；`delete/rename/move`（Prokaryon 无此工具）→ `unsupported_tools` **显式 DEGRADED**（不制造 absence）。
- 重复/重放幂等；ChangeRecord 用 **public** `change_record`（1.1.0）校验，schema 不可读 → `D2-E-SCHEMA` fail-closed；`_bytes` 不进入 index/pending。
- **Flag**：`EUREKA_ANCHOR_D2_PROKARYON_TOOL` **默认开启**（Geass 已落 1.1.0）；显式 `0/false/off/no` 回退。**禁止** `a1`/`reconcile` 冒充。
- 观测：`wire_status()["prokaryon_tool"] = {enabled,calls,results,paired,change_records,failed_writes,orphan_results,unsupported_tools,replays,non_write_calls,degraded,pending_calls,seen_results,last_error}`。
- **relations**：v2 claim 级 `relations[]` 捕获并按 public `anchor_relations` 校验；v1 带 relations / 自指 / 非法项 → `D2-E-SCHEMA`；`relation_rows()` 只读，不写入 index 行。

### 2.3 pending / index / formatter / leaf provider（目标 3）
- `configure_default_engine(pending_dir, root, index)`、`default_pending_dir()`、`pending_rows()`、`pending_available()`（未配置 store ≠ “无 pending”）。
- **pending 生命周期（收口新增）**：`ack_pending()`（append-only `pending_ack.jsonl`，支持 `until` 临时 ack）、`pending_ack_rows()`、`pending_blocking_rows()`（排除有效 ack；**TTL 过期不解除**、标 `expired=True`）、`pending_status()`。`EUREKA_ANCHOR_PENDING=0` = D2 不建 store + `default_pending_dir()=""` + CUI 默认目录短路。
- bridge `run_bridge`：pending 激活（总开关 `EUREKA_ANCHOR_PENDING=0` 回退）；持久 index（`EUREKA_ANCHOR_INDEX_DIR`，失败降级 `degraded`，`IDX-E-BUSY` 不阻断消费）；`/healthz` add-only `anchorD2.index`。
- `GET /api/hsg/injection/segment`：index 可用 → 真实 `InjectionSegment`；不可用 → **503 `hsg_injection_unavailable`**；**degraded → 503 `hsg_injection_degraded`**；`max_items` 非法 → 400。
- `GET /api/hsg/snapshot`：index → D2 回退 → 皆无 503；返回真实 AnchorRecord/状态/relations/coverage；空结果仅 `confirmed_empty` 时 200。
- `GET /api/hsg/pending`：pending 观测面（未配置 → 200 `available=false`）。
- leaf provider：`u0_hsg_signal.make_d2_leaf_provider()` + `signal_api/leaves.from_anchor_records()`；provider 异常**上抛**（push 卡 `ok=False`，不伪装“无锚点”）；`authority={}` 不伪造（closure/evidence 在 fold 中保守判 critical）。
- `PendingCandidate` 保持 `state="pending"` / `closure_relevant=null`；Homura 仍是唯一正式化者，本组**未写 `.anchors`**。

### 2.4 CUI closure pending provider（目标 4）
- `cui/closure_provider.py`：`d2_pending_provider` / `closure_policy` / `attach_d2_closure_provider` / `pending_provider_status`；`compat.TrackARuntime._closure_policy` 改为**单源委托**（键集与 `pending_count` 不变）。
- 真值源：默认路径优先 `pending_blocking_rows()`（消费 ack；TTL 过期仍阻断）；总开关 `EUREKA_ANCHOR_PENDING=0` → 未显式 dir 的 provider 返回 `[]`（不读默认目录），CUI 显式 `disabled` 状态。
- CLI `_build_runtime`（唯一生产 composition root）默认注入（`EUREKA_CUI_CLOSURE_PROVIDER=0` 回退）；`bundle.closure_provider_status` 可观测。
- 语义：**CUI checkpoint gate ≠ Prokaryon closure**；只共用同一 pending 真值源，未合并两条 closure 概念。

### 2.5 测试 / 证据（目标 5）
- 4 叶 + 组级集成 + 定向回归全部经 F40；全部**红先证两跑制**通过。
- 证据根：`test_reports/f37/hsg/full_authorization/w1/evidence/{l1,l2,l3,l4,integration,regression}/`。

---

## 3. 契约 gate（public）——收口后状态

| 契约 | 状态 | 本组行为 |
|---|---|---|
| `ChangeRecord` 1.1.0（source 含 `prokaryon_tool`） | **已落 public**（Geass；`5fe0c593…`；v1 冻结；证据 `geass_landing/REPORT.md`） | `DEFAULT_CHANGE_RECORD_SCHEMA` = `public/schema/anchor/change_record.schema.json`；prokaryon_tool **默认开启**（`=0` 回退） |
| `anchor-header/v2` + `relations[]` | **已落 public**（`a9d2c8e0…` / `a6e73899…`） | D2 捕获并逐项按 public `anchor_relations` 校验；v1 带 relations → `D2-E-SCHEMA`；snapshot 暴露 relations |
| `anchor_header_v1` | 字节零改动（`70303af2…`） | v1 文档 relations 投影为 `[]`；双读 |

**生产默认值矩阵（收口后）**：`prokaryon_tool` **开**｜public schema **默认**｜persistent index 关｜pending **开**（ack/TTL/总开关）｜HSG leaf provider 开（D2 不可用则 fail-closed）｜CUI closure provider 开｜CUI 默认目录受 `EUREKA_ANCHOR_PENDING=0` 总开关约束。

> 唯一回退面：`EUREKA_ANCHOR_D2_PROKARYON_TOOL=0`（停止 prokaryon 写入）、`EUREKA_ANCHOR_D2=0`（整体 D2）、`EUREKA_ANCHOR_PENDING=0`（pending 写 + CUI 默认目录）、`EUREKA_ANCHOR_INDEX_DIR` 不设（持久 index 关）。

---

## 4. F40 执行与红先证

### 4.1 首轮（W1 实现）

| 运行 | 结果 |
|---|---|
| L1 green/red | PASS（15/15；red 15/15 AssertionError） |
| L2 green/red | PASS（12/12；red 12/12 RED_OK） |
| L3 green/red | PASS（17/17；red 17/17） |
| L4 green/red | PASS（29/29；red 29/29 RED_OK） |
| 组级集成 green/red（7 案） | PASS（run `20261119T031028Z_32052` / `20261119T031030Z_24336`） |
| 定向回归 | PASS（run `20261119T031446Z_33124`；63 passed） |

### 4.2 收口轮（public 落位 + P1/P2 + snapshot）

| 运行 | 证据（run / 结果） |
|---|---|
| **public landed oracle**（`geass_landing/landed_contract_test.py`）green | PASS（`20261119T042651Z_24744`；**60/60**） |
| 同 oracle red-first | PASS（`20261119T042652Z_8516`；60/60 AssertionError） |
| L5 D2 收口 green/red | PASS（`20261119T042654Z_6388` / `20261119T042657Z_17136`；6/6；red 6/6） |
| L6 snapshot/pending/segment green/red | PASS（`20261119T042700Z_23868` / `20261119T042703Z_3400`；12/12；red 12/12） |
| L7 CUI 总开关/blocking green/red | PASS（`20261119T042707Z_2932` / `20261119T042708Z_2228`；32/32；red 32/32） |
| L1 回归 green/red（默认开启后） | PASS（`20261119T042727Z_28516` / `20261119T042730Z_5684`；15/15） |
| **组级集成 green/red（11 案）** | PASS（`20261119T042637Z_29484` / `20261119T042640Z_11256`；新增 default-on / public schema / pending ack / 总开关 / snapshot+relations） |
| 定向回归 | PASS（`20261119T042733Z_35340`；63 passed） |
| draft `contract_v2_test.py`（历史包） | **39/40**：唯一失败 `v1-change-record-rejects-prokaryon` 是**落盘前**期望（public 1.0.0 必拒），落盘后该期望已被 landed oracle 取代；**不改历史 oracle 追绿**（证据 `closeout/draft_*.log`） |

证据根：`test_reports/f37/hsg/full_authorization/w1/evidence/{l1..l4,integration,regression,closeout}/`，以及 `geass_landing/evidence/`。
红先证结论：所有新增/变更判据均两跑成立（绿 PASS + 反事实全 AssertionError）；**不把失败/未观测写成 PASS/确认空**。

---

## 5. 共享面影响 / 未重启声明

- **未重启、未启停**共享核 / 桥 / Cherry / dev；未发 session/prompt/model；未直接写 `public/`（仅 Geass 依人类授权落盘）；未写 `.eureka/`、`.anchors/`、prompt、UI。
- `u0_http_bridge.py` 新增 **add-only 只读路由**（全部走 `_BridgeHandler._BP2_NATIVE_ROUTES`，`_ROUTES` 冻结表不动）：
  - `GET /api/hsg/injection/segment`（index 不可用 → 503；degraded → 503 `hsg_injection_degraded`）
  - `GET /api/hsg/pending`（store 未配置 → 200 `available=false`；观测面）
  - `GET /api/hsg/snapshot`（index → D2 回退；皆无 → 503；确认空才 200）
  - `/healthz` add-only：`anchorD2.index`、`hsg.leaf_provider`。
- bridge 启动路径：pending 激活（默认目录 `modules/模块0_核适配层/data/anchor_pending`，`EUREKA_ANCHOR_PENDING=0` 全关）；持久 index 默认关（单写锁，不可两实例共享同一目录）。
- **重启加载清单（未执行；主线程受控窗口执行）**：
  1. bridge 进程需重启才加载：新路由（当前运行实例对 `/api/hsg/snapshot|pending` 仍 404）、`prokaryon_tool` 默认开启、D2 public schema 默认、pending ack/TTL、segment degraded、身份探测、`/healthz` 新观测块。
  2. 若要将身份修正为 strict fail-closed：需在重启前写入 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`。
  3. CUI 侧：CLI 进程需下次启动才注入 `closure_provider`（`EUREKA_CUI_CLOSURE_PROVIDER` 默认 1）。
  4. 生效后必须运行期复核（读回）：新路由 200/503、`anchorD2.prokaryon_tool.enabled=true`、`anchorD2.index`、`hsg.leaf_provider`、`kernel_backend.source`；**不重启则一律记 `UNDECIDABLE(not_loaded)`**。

---

## 6. 未闭合 / 阻塞 / 风险

1. **生产运行期未加载**（`UNDECIDABLE(not_loaded)`）：本轮未重启；运行实例仍为旧装配（新路由 404、旧 flag 读取面）。解除 = 主线程受控重启 + 运行期读回复核（§5）。
2. **未 live**：D2 映射用**真实 Prokaryon 事件形状 fixture**驱动真实代码（成功/失败/孤儿/重放/不支持工具），但**未**跑 live Prokaryon session/model；`wire_status.ingested/rows` 与 durable ledger + 文件 hash 三方对账待 live 窗口。
3. **部署 env 未应用**：`EUREKA_KERNEL_BACKEND/BASE_URL` patch 仅文档化；strict fail-closed 未启用（501 仍可从上游透出，但非网络前 fail-closed）。
4. **新增共享只读 API**：`/api/hsg/injection/segment`、`/api/hsg/pending`、`/api/hsg/snapshot` 与错误码 `hsg_*` 属 add-only；若 UI 消费需 W0/契约登记（本批不接 UI）。
5. **pending ack 并发**：ack 文件为 append-only 无跨进程锁；重复 ack 语义幂等但并发追加原子性未证（Windows 小行追加通常安全，未证明）。**TTL 过期不自动解除**（仍 blocking、带 `expired=True`）——这是有意的 fail-closed。
6. **CUI 默认启用**：CLI 缺省注入 provider；某场景不希望 pending 阻断 → `EUREKA_CUI_CLOSURE_PROVIDER=0`。非 CLI 宿主（`create_runtime`/`TrackARuntime` 直用）仍不自动 attach（当前无此类生产宿主）。
7. **relations 捕获边界**：v2-only；`relation_rows()` 仅返回 ≥1 边的锚点，v2 的 `relations:[]`（捕获但零边）与“未捕获”在 D2 层不可区分；snapshot 以 `state:"none"|"captured"|"unavailable"` 显式标注，**不**作“确认无关系”强断言。
8. **index degraded 粘滞**：`_ANCHOR_INDEX_STATE.degraded` 当前无自动复位；一旦 BUSY，segment/snapshot 会持续显式 503 直至重启（保守）。持久 index 默认关，影响面受限。
9. **路径来源**：D2 用 `tool.call.arguments.path`（严格 canonical）；Prokaryon 成功写但路径非规范（`./`/反斜杠）只记 degraded、不产 ChangeRecord；未校验 `result.content.bytes` 与 recorded content 长度。
10. **`wire_status()["index"]` 未落地**：index 状态仅在 `/healthz.anchorD2.index` 与 `/api/hsg/snapshot.coverage.index` 暴露。
11. **authority 缺省降噪**：真实候选 `authority={}` → closure/evidence 在 fold 中判 critical（保守但可能噪声大）；需后续 authority/evidence 来源。
12. **环境阻塞（非本组红）**：`test_u0_hsg_signal.py::...test_create_session_emits_session_start` 需 eureka 态；回归以 `-k not …` 排除并留证。**既存失败（非本组引入）**：`test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep` 因 GB2 Wave3 `/api/session/:sid/children` 派生 `GET /session` 的陈旧期望；归属待定。
13. **历史 draft oracle 失效**：`contract_v2_test.py` 的 `v1-change-record-rejects-prokaryon` 是落盘前期望；落盘后以 `geass_landing/landed_contract_test.py`（60/60）为当前 oracle。历史包不改写。

---

## 7. 回滚

| 面 | 回滚 |
|---|---|
| prokaryon_tool 写入 | `EUREKA_ANCHOR_D2_PROKARYON_TOOL=0`（生产默认已开） |
| pending（写面 + CUI 默认目录） | `EUREKA_ANCHOR_PENDING=0`（单一总开关；显式 `pending_dir=` 的测试/运维路径不受影响） |
| pending 单条解除 | `ack_pending(candidate_id=…, actor=…, reason=…)`（append-only；`until` 可做临时 ack） |
| 持久 index | 不设 `EUREKA_ANCHOR_INDEX_DIR` 或 `=0` |
| HSG 真实叶 | `EUREKA_HSG_LEAF_PROVIDER=0`（回空叶） |
| CUI closure provider | `EUREKA_CUI_CLOSURE_PROVIDER=0`（回 `no_policy`） |
| 整体 D2 | `EUREKA_ANCHOR_D2=0` / `set_wired(False)` |
| schema 回退（测试/诊断） | `EUREKA_ANCHOR_CHANGE_RECORD_SCHEMA=<path>`（仅测试面；生产默认 public） |
| 身份探测 | 仅显示面；设显式 `EUREKA_KERNEL_BACKEND` 即覆盖 |
| 代码级 | 各叶改动集中在单文件+新增测试；按文件回退无跨文件数据迁移 |

---

## 8. 下一步（建议）

1. **主线程受控重启**（bridge；如需 CUI 生效则 CLI）并执行 §5 运行期读回复核；不重启前一律 `UNDECIDABLE(not_loaded)`。
2. 决定是否写入 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`（strict fail-closed；需重启窗口 + 跨线通告）。
3. **live 窗口**（真实 Homura/Prokaryon 写）→ `wire_status.ingested/rows` 与 Prokaryon durable ledger + 文件 hash 三方对账；同时观察 pending ack/TTL 与 CUI gate 的真实阻断/解除。
4. 决定 `/api/hsg/{snapshot,pending,injection/segment}` 是否登记为正式共享 API（W0 契约）+ UI 消费（另波，不接 UI）。
5. 清理历史 oracle 口径：在 W1 证据索引标注 `contract_v2_test.py` 的落盘前期望已被 `landed_contract_test.py` 取代（不改写历史文件）。
6. 处理 `test_u0_bridge_terminal_routes` 陈旧期望归属（GB2 owner）。
