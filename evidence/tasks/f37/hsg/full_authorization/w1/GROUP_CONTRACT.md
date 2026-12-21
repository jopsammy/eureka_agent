# W1 组级契约（GL-DATA · Prokaryon/HSG 生产接线）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）skill；本文件继续向下传递该召回块，未召回者不得执行。
>
> 版本：v0（2026-11-19）｜owner：GL-DATA（W1 组级 lead）
> 性质：**组级接口冻结**（叶必须按此实现；变更须经 lead 同意并回写本文件）。**不是完成声明**。
>
> 契约状态：`ChangeRecord.source=prokaryon_tool` 与 `anchor-header/v2` 已提交 Geass，`public/` **未落位**。因此本组一切 `prokaryon_tool` 生产写入**默认关闭**（feature flag），draft schema 仅用于验证，**不得**宣称契约已生效。

---

## 0. 输入事实（冻结基线）

| 项 | 事实 | 来源 |
|---|---|---|
| Prokaryon `tool.call` data | `{sessionID, message_id, tool_call_id, name, arguments(string JSON)}` | `modules/模块i_EurekaProkaryon/session/execution.py:918-951` + `session/http_api.py:160-165` 补 `sessionID` |
| Prokaryon `tool.result` data | `{sessionID, message_id, tool_call_id, name, ok(bool), content(any), error_code(str|null)}` | 同上 |
| Prokaryon builtin 工具集 | `f701_echo / task / bash / read / write / governance_submit`（**无 delete/rename/move**） | `session/builtin_tools.py` TOOL_SPECS |
| write 成功 content | `{"path": rel, "bytes": int}` | `builtin_tools.py:435-477` |
| write 失败 error_code | `tool_not_allowed/tool_bad_arguments/path_not_allowed/file_too_large/write_failed` | 同上 |
| 现有 D2 识别集 | `eureka.change/anchor.change/change.record`、`file.*`、`session.next.tool.success`、`message.part.updated`；**不含** `tool.call/tool.result` | `u0_anchor_d2.py:891-1133` |
| 现有 D2 ChangeRecord dict | 只有 `op/path/from/content_oid/anchor_id/seq/_bytes`；**无 `source/version/ts`** | `u0_anchor_d2.py:991-1036` |
| draft change_record v1.1.0 | 必填 `op/path/version/source/seq/ts`；modify/delete 需 `before_hash`；`source` 增 `prokaryon_tool` | `test_reports/f37/hsg/full_authorization/contract_v2/change_record_v2.schema.json` |
| 桥身份现状 | 8770 → base 23336，但 `kernel_backend={backend:opencode,strict:false,source:canonical}` | `02` §8 |
| 上游 501 体 | `{code:"EUREKA_CAPABILITY_MISSING", message, session_id:null, details}` | `session/http_api.py:590-600` |
| U0 `_request_json` 非 2xx | 只抛 `http_error_factory(message)`，**不附 error_code/http_status** | `u0_kernel_adapter.py:1144-1146` |
| CUI gate 现状 | `TrackARuntime._closure_policy` 已有 pending/freshness 语义；生产无 provider 注册；CLI `_build_runtime` 直接返回 CuiRuntime | `cui/compat.py:68-132`、`cui/cli.py:114-119` |
| module13 leaf | `push(boundary, leaves)` → `fold_constellation(leaves)`；`AnchorLeaf` 12 必填字段 | `signal_api/push.py:274-291`、`core/api.py:33-52` |

---

## 1. W1-C1 · D2 Prokaryon 事件契约

**入参**：U0 适配层透传的 durable 事件（`type` 保留，`data.sessionID` 已由 Prokaryon http_api 补齐）。

```text
tool.call   → {sessionID, message_id, tool_call_id, name, arguments}
tool.result → {sessionID, message_id, tool_call_id, name, ok, content, error_code}
```

**D2 责任**：在 `u0_anchor_d2.py` 内按 `(sessionID, tool_call_id)` 配对。

| 事件 | 行为 |
|---|---|
| `tool.call` name∈{write} | 入 pending-call 表（bounded ≤512，TTL 5min），**不产** ChangeRecord |
| `tool.call` name∈{read,bash,task,governance_submit,f701_echo} | 记为 `non_write_calls++`，**不产** ChangeRecord |
| `tool.call` 其他 name | `unsupported_tools++`，**显式 DEGRADED 观测**（不制造 absence） |
| `tool.result` ok=true + 配对 name=write | **恰好 1 条** ChangeRecord → `apply_change` |
| `tool.result` ok=false + 配对 name=write | `failed_writes++`，**0 条** ChangeRecord（explicit tool.failed 观测） |
| `tool.result` 无配对 call | `orphan_results++`，**0 条**，DEGRADED（不制造 absence） |
| 同 `(sessionID, tool_call_id)` 第二次 result | `replays++`，**0 条**（幂等） |

**ChangeRecord（唯一形状）**：

```json
{
  "op": "add | modify",
  "path": "<repo-relative posix>",
  "anchor_id": null,
  "content_oid": null,
  "before_hash": "sha256:<64>" ,   // 仅 modify 必填；取自 index 当前 body_hash
  "version": "1.1.0",
  "source": "prokaryon_tool",
  "seq": 0,
  "ts": 0,
  "_bytes": "<内部使用，落盘前剥离>"
}
```

- `op` = `add`（index 无该 path）/ `modify`（已有 row；`before_hash` 必填，缺失 → `D2-E-BEFORE` fail-closed）。
- `seq` = `data.seq` 若 int≥0 否则 `0`；**禁止 null**。`ts` = 采集时刻 ms（int≥0）。
- **禁止** delete/rename 由 Prokaryon tool 产生（不存在该工具）；若出现，`unsupported_tools++`，不猜。
- 校验：flag 开启时用 draft schema 全文校验（失败 → `D2-E-SCHEMA` fail-closed）；flag 关闭时不改变旧行为。

**Feature flag**：`EUREKA_ANCHOR_D2_PROKARYON_TOOL`。取值 `1/true/on/yes` 启用；**默认关闭（生产默认关闭，直到 public 1.1.0 经 Geass 落位）**。
draft schema 路径：env `EUREKA_ANCHOR_CHANGE_RECORD_SCHEMA`，缺省 `test_reports/f37/hsg/full_authorization/contract_v2/change_record_v2.schema.json`；文件不可读 → `D2-E-SCHEMA`（不得静默跳过）。

**观测块（add-only）**：`wire_status()["prokaryon_tool"] = {enabled, calls, results, paired, change_records, failed_writes, orphan_results, unsupported_tools, replays, degraded, last_error}`。

---

## 2. W1-C2 · default engine / pending 契约

- `configure_default_engine(*, pending_dir=None, root=None, index=None) -> None`（新模块函数；丢弃缓存 engine 后按参数重建）。传 `pending_dir` → `PendingStore` 激活；传 `index` → 持久索引对象（见 C4）。
- `default_pending_dir() -> str`：env `EUREKA_ANCHOR_PENDING_DIR` 优先，否则 `<project>/modules/模块0_核适配层/data/anchor_pending`。
- `pending_rows() -> list[dict]`：只读读取默认 engine 的 pending JSONL；**未配置 store → 返回 `[]` 且 `pending_available() == False`**（不得把“未配置”伪装成“无 pending”）。
- `pending_available() -> bool`。
- Pending 行保持 `state="pending"`、`closure_relevant=null`（→ CUI 视为 blocking）；**Homura 是唯一正式化者，本组不写 `.anchors`**。

---

## 3. W1-C3 · LeafProvider 契约（HSG push 真实叶）

- module13 `signal_api/leaves.py`：`from_anchor_records(rows) -> tuple[AnchorLeaf, ...]`。
  - `subject_kind="document"`、`subject_id=row["path"]`；
  - `asserted_status=row["status"]`、`status=row["status"]`；
  - `content_hash=row["body_hash"]`、`body_hash=row["body_hash"]`；
  - `provenance`：`declared→declared / imported→structured / inferred→heuristic / legacy→heuristic / unknown→heuristic`；
  - `asserted_at` = `row["asserted_at"]` 若存在否则当前 UTC ISO；
  - `claim={}`、`evidence=()`、`authority={}`（**不伪造 authority**；closure/evidence 缺 authority → fold 判 critical，保守）。
- `u0_hsg_signal.make_d2_leaf_provider(rows_provider=None) -> Callable[[], tuple]`：
  - 默认 rows_provider = `u0_anchor_d2.candidate_rows`；
  - 异常**向上抛**（push_boundary 会返回 `ok=False` + error，**不得**返回空叶冒充“无锚点”）；
  - 空候选 → 返回 `()`（此时由 D2 `is_confirmed_empty`/blind 语义决定卡，不由 provider 断言）。
- 桥 composition：`EUREKA_HSG_LEAF_PROVIDER`（默认 `1`，`0` 回退当前空叶）；D2 import 失败 → **保持 None 并记录 `leaf_provider_unavailable`**（fail-closed，不空叶）。

---

## 4. W1-C4 · 持久 index / formatter 契约

- env `EUREKA_ANCHOR_INDEX_DIR`：非空且 ≠`0` 时启用持久 index；缺省关闭（保现状，避免单写锁冲突）。
- 启用时：`u0_anchor_index.open_index(n_hint, data_dir)`；D2 `apply_change` 成功后按 `candidate_rows()` 单行 `upsert`。
- `IDX-E-BUSY` / `AnchorIndexError` → `wire_status()["index"]={enabled,degraded,last_error,...}`，**不阻断**治理消费（内存路径继续）。
- `u0_injection_formatter.build_segment(index, anchor_ids, watermark=...)` 经 add-only 只读端点 `GET /api/hsg/injection/segment?session_id=&max_items=` 暴露；index 不可用 → **503 显式错误**（不得返回空 segment）。

---

## 5. W1-C5 · CUI closure gate 契约

- 新文件 `modules/模块14_崔判官系统/cui/closure_provider.py`：
  - `d2_pending_provider(pending_dir=None) -> Callable[[], list[dict]]`：读 JSONL（arg → env → module0 默认路径）；**读失败/导入失败 → raise**（CUI 既有语义转 `pending_unavailable` fail-closed）。
  - `closure_policy(runtime, provider) -> Callable[[], dict]`：与 `compat.py` 既有顺序一致（pending blocking → provider error → homura_down → allowed）；pending `closure_relevant is not False` 即 blocking。
  - `attach_d2_closure_provider(runtime, ...) -> bool`。
- `cover`：`TrackARuntime._closure_policy` 改为委托 `closure_policy`（单源，防双份漂移）。
- 生产 composition root：`cui/cli.py::_build_runtime` 在 `create_runtime` 后 `runtime.set_closure_policy(closure_policy(runtime, d2_pending_provider()))`；env `EUREKA_CUI_CLOSURE_PROVIDER=0` 回退 `None`（不设 = 默认启用）。
- **语义边界**：CUI checkpoint gate 的 blocking ≠ Prokaryon closure 语义；本组只接同一 pending 真值源，不合并两条 closure 概念（写入 REPORT）。

---

## 6. W1-C6 · Bridge 身份 / 拒绝反馈契约

- `u0_kernel_adapter._request_json` 非 2xx：解析响应体 JSON，`code`/`error_code` 存在 → 附 `exc.error_code`；附 `exc.http_status=status`；message 保留可读 code。
- `u0_http_bridge.error_status`：`error_code==EUREKA_CAPABILITY_MISSING` → 501（既有）；新增 `http_status==501` → 501 兜底。
- `_error_payload`：已有 `error.code`（error_code 属性）→ 保留；新增带宽 `error.status`（若 http_status）与 `error.retryable`（501=false / 502=true / 504=true）——add-only。
- `kernel_backend_info`：env 未设但 `/healthz`/`/api/health` 探测体含 `prokaryon`（role/instance/service 任一，大小写不敏感）→ 报 `backend="prokaryon"`, `strict=False`, `source="canonical_probe"`（add-only 新值；**不改变** strict 行为，除非人类设 `EUREKA_KERNEL_BACKEND=prokaryon`）。
- 启动参数 patch（不重启，写 REPORT）：`EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`。

---

## 7. 测试纪律（每叶必做）

1. 单测脚本 = `python <test>.py`（unittest），必须可经 F40：
   `python test_reports/_harness/test_entry_adapter.py --script <abs test path>`（默认 case 120s / whole 300s）。
2. **红先证**：同一测试内 `--mode red`（或等价反事实分支）必须 `AssertionError`，`--mode green` 必须通过；红/绿两跑证据落 `w1/evidence/`。
3. fixture 使用**真实 Prokaryon 事件形状**（本文件 §0 表），不得自造简化形状。
4. 代码级墙 + 资源断言 + finally 清理（脚本内 `threading.Timer` / `deadline`）。
5. 不得启 dev/live/核/桥/模型；不得改 `public/`、`.eureka/`、`.anchors/`、prompt、UI、Cherry。

---

## 8. 叶写面（文件隔离，禁止越界）

| 叶 | 写面 |
|---|---|
| L1 · D2 pairing | `modules/模块0_核适配层/u0_anchor_d2.py` + `test_f37_w1_d2_prokaryon_tool.py` |
| L2 · adapter identity/error | `modules/模块0_核适配层/u0_kernel_adapter.py` + `test_f37_w1_kernel_identity.py` |
| L3 · bridge composition/index/formatter | `modules/模块0_核适配层/{u0_http_bridge.py,u0_anchor_index.py,u0_injection_formatter.py}` + `test_f37_w1_bridge_composition.py` |
| L4 · HSG leaf + CUI closure | `modules/模块0_核适配层/u0_hsg_signal.py`、`modules/模块13_Homura-s-gun锚点契约/signal_api/**`、`modules/模块14_崔判官系统/cui/**` + `test_f37_w1_leaf_cui.py` |

> 任一叶需要越界（新增 import、改他人文件）→ 停手回报 lead，不得自行扩面。

---

# W1 收口契约 v1（2026-11-19 晚 · 契约已落 public）

> 前提变更：Geass 已落 `public/schema/anchor/{anchor_header_v2,anchor_relations}.schema.json` 与 `change_record.schema.json` 1.1.0（source 含 `prokaryon_tool`）；v1 冻结。证据 `geass_landing/**`。本附录**覆盖** v0 中“默认关闭 / draft 默认路径”的条款；其余条款继续有效。

## 9. W1-C7 · public schema 默认路径

- 新增常量（`u0_anchor_d2.py` 单一来源）：
  - `PUBLIC_SCHEMA_DIR = <root>/public/schema/anchor`
  - `PUBLIC_CHANGE_RECORD_SCHEMA = PUBLIC_SCHEMA_DIR/change_record.schema.json`
  - `PUBLIC_HEADER_V1_SCHEMA = .../anchor_header.schema.json`
  - `PUBLIC_HEADER_V2_SCHEMA = .../anchor_header_v2.schema.json`
  - `PUBLIC_RELATIONS_SCHEMA = .../anchor_relations.schema.json`
  - `DEFAULT_CHANGE_RECORD_SCHEMA = PUBLIC_CHANGE_RECORD_SCHEMA`（**生产默认**；draft 路径仅由测试用 `EUREKA_ANCHOR_CHANGE_RECORD_SCHEMA` 显式覆盖）
- `public_schema_paths() -> {change_record, header_v1, header_v2, relations}`（只读观测；文件缺失时各值为字符串路径，取值方 fail-closed）。
- 生产校验：ChangeRecord 用 public `change_record`（1.1.0）；relations 用 public `anchor_relations`；v2 header 由 module13 capture 读取，D2 只校验 claim 级 relations。

## 10. W1-C8 · prokaryon_tool 生产默认

- `EUREKA_ANCHOR_D2_PROKARYON_TOOL`：**未设 = 开启**；显式 `0/false/off/no` = 关闭（唯一回退开关）。启停状态进 `wire_status()["prokaryon_tool"]["enabled"]`。
- `source` 仍只允许 `prokaryon_tool`；**禁止** `a1`/`reconcile` 冒充（契约测试钉）。
- 旧 v1-only 行为不受影响：未识别事件仍返回 None。

## 11. W1-C9 · pending ack / TTL / 总开关

- 新增（`u0_anchor_d2.py`）：
  - `PENDING_ENV = "EUREKA_ANCHOR_PENDING"`；`pending_disabled() -> bool`（`0/false/off/no`）。
  - `default_pending_dir() -> str`：`pending_disabled()` 时返回 `""`；env `EUREKA_ANCHOR_PENDING_DIR` 优先；否则 module0 `data/anchor_pending`。
  - `pending_store_dir() -> str`：当前默认 engine 实际 pending 目录（未配置 `""`）。
  - `ack_pending(*, candidate_id=None, idempotency_key=None, actor="", reason="", action="ack", until=None) -> dict`：向 `<pending_dir>/pending_ack.jsonl` **append-only** 写 ack 记录；两者都空 → `ValueError`；目录未配置 → `ValueError`（不静默）。`until` 为 ISO8601（过期 ack 自动失效，行重新 blocking）。
  - `pending_ack_rows() -> list[dict]`（只读）。
  - `pending_blocking_rows() -> list[dict]`：排除 **有效 ack** 的行；**TTL 过期不自动解除**（仍 blocking），但行带 `expired=True`；未配置 store → `[]` 且 `pending_available()==False`。
  - `pending_status() -> {available, disabled, store_dir, ack_path, total, blocking, acked, expired, last_error}`。
- **总开关语义**：`EUREKA_ANCHOR_PENDING=0` ⇒ ① D2 不创建 PendingStore（写面关）；② `default_pending_dir()` 返回 `""`；③ CUI `d2_pending_provider()` 在未显式给 `pending_dir` 时返回**空只读 provider**（不读默认目录、不 raise），并在 `closure_provider` 暴露 `disabled=True` 的可观测状态。显式传 `pending_dir=` 仍按显式路径读（测试/运维用）。
- TTL：沿用 pending 行 `hard_ttl_at`；只作观测与 ack 辅助，不自动解除 fail-closed。

## 12. W1-C10 · relations 捕获（真实 relations）

- `D2Result` 增 add-only `relations: tuple[dict, ...]`（默认 `()`）。
- `_map_claim` 读取 claim 级 `relations`（仅 list[dict]）；v1 header 携带 relations → `D2-E-SCHEMA`（v1 必须投影 `[]`）；每项按 public `anchor_relations` 校验，失败 → `D2-E-SCHEMA`。
- `AnchorD2` 维护 `self._relations: {anchor_id: [...]}`；delete 移除；rename 迁移；`relation_rows() -> [{"anchor_id","path","relations"}]`（只读）。
- 不写 `.anchors`；不改变 `anchor_record`（relations 不进 index 行，防 schema 违约）。

## 13. W1-C11 · 生产只读面

- `GET /api/hsg/pending`：`{status: pending_status(), rows: [...最多 200], disabled, store_dir}`；store 未配置 → `200` + `available=false`（显式，不伪装“无 pending”）；**不**因未配置 503（观测面）。
- `GET /api/hsg/snapshot`：
  - 数据源优先级：持久 index（`_ANCHOR_INDEX_BACKEND`）→ D2 `candidate_rows()`；两者皆不可用 → **503 `hsg_snapshot_unavailable`**。
  - 200 载荷：`{schema:"hsg-snapshot/v1", generated_at, session_id, anchors:[AnchorRecord…], relations:{schema:"anchor-relation/v2", items:[…], state:"captured"|"none"}, status:{total, by_status, by_source_state, blind, index_degraded}, coverage:{index,d2,pending,leaf,schema}, confirmed_empty}`。
  - 空结果：仅当来源可用且 D2 `is_confirmed_empty()` 为真才 200 + `confirmed_empty=true`；`blind>0` / index `degraded` → **503 `hsg_snapshot_degraded`**（禁止空段冒充无锚点）。
  - `relations.items` 来自 D2 `relation_rows()`；未捕获时 `state:"none"` + `items:[]`（**不得**伪造成“确认无关系”，`state` 必须显式）。
- `GET /api/hsg/injection/segment`：index `degraded` 时改 **503 `hsg_injection_degraded`**（修 P2-3：不再 200 空 complete）。

## 14. 收口叶写面

| 叶 | 写面 |
|---|---|
| L5 · D2 收口 | `u0_anchor_d2.py` + `test_f37_w1_d2_prokaryon_tool.py` + `test_f37_w1_d2_closeout.py` |
| L6 · bridge 收口 | `u0_http_bridge.py` + `test_f37_w1_snapshot.py` |
| L7 · CUI 总开关 | `modules/模块14_崔判官系统/cui/closure_provider.py` + `test_f37_w1_leaf_cui.py` |

> 同上：越界停手。所有正式执行经 F40；红先证两跑制；不启共享桥/核/live。
