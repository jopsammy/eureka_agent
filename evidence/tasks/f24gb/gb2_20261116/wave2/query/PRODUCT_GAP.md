# PRODUCT_GAP · prokaryon/bridge 查询面（GB2 Wave2 · L-B）

> 生成：2026-11-18 · 叶 L-B · 只读探测，未改任何产品码 / 契约 / 实例 DB。
> 路线来源（先读表再探测，避免「猜不中就算缺席」）：`modules/模块i_EurekaProkaryon/session/http_api.py`（handler 表）、`modules/模块0_核适配层/u0_http_bridge.py` `_ROUTES` + `_BP2_NATIVE_ROUTES`。
> 器械自检：`selfcheck.json` — kernel/bridge 已知存在端点 200 + 已知不存在路径 404，`pair_ok=true`；未通过的族才会被判 `UNDECIDABLE(器械未通过自检)`（本次无需）。
> 复现器：`query/repro.py`（单发、10s 超时、不重试）。

---

## GAP-1 · undo（renderer → bridge）：`/undo` / `/recovery` 路径未注册

| 项 | 值 |
|---|---|
| 族 | undo |
| 已试路径 | `POST /api/session/<sid>/undo`、`POST /api/session/<sid>/recovery`、`GET /api/session/<sid>/undo` |
| 实际状态 | **404**，body = `{"error":{"name":"ValueError","message":"桥接未暴露端点: POST /api/session/<sid>/undo"}}` |
| shape | `dict{error}` |
| 证据 | `probe_raw/undo_bridge_ursl_undo_r3.json`、`undo_bridge_ursl_recovery_r3.json`、`undo_bridge_ursl_undo_get_r3.json` |
| 消费方（只读引用） | `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts:892`（undo）、`:897`（recovery） |
| 对应内核（存在但未接线） | `modules/模块3_控制面闸门/undo_semantics/bridge.py:40-49` 定义 `BRIDGE_UNDO_PATH` / `BRIDGE_RECOVERY_PATH` / `BRIDGE_ROUTES`；同文件 docstring 明说「Registering them in `u0_http_bridge` is a thin consumer patch owned by the f28 WP2 surface」；`modules/模块0_核适配层/*.py` 全文 grep `undo_semantics|/undo|/recovery` **零命中** |

```powershell
# 最小可验证复现（sid 不存在 → 无任何副作用）
python test_reports/f24gb/gb2_20261116/wave2/query/repro.py POST http://127.0.0.1:8770/api/session/ses_probe_nonexistent/undo --body "{}"
```

**性质**：路由未注册（不是语义缺失）。本叶**不自决接线**、不建议新增端点——是否把已存在的 URSL 内核注册进桥，属产品/契约级决定，见 §闸门包 Q-1。

---

## GAP-2 · undo（bridge → prokaryon）：`revert` / `unrevert` 在 prokaryon 无实现

| 项 | 值 |
|---|---|
| 族 | undo |
| 已试路径 | `POST /api/session/<sid>/revert`（桥）、`POST /api/session/<sid>/unrevert`（桥）、`POST /session/<sid>/revert`（核）、`POST /session/<sid>/unrevert`（核） |
| 实际状态 | 核 **404** `{"code":"EUREKA_SESSION_NOT_FOUND","message":"未知路径: POST /session/<sid>/revert"}`；桥 **502** `{"error":{"code":"not_found","category":"not_found","retryable":false,"message":"目标资源不存在","capability":"revert","internal":{"name":"KernelConnectionError","status":404,...}}}` |
| 证据 | `probe_raw/undo_kernel_revert_nonexistent_sid_r3.json`、`undo_kernel_unrevert_nonexistent_sid_r3.json`、`undo_bridge_revert_nonexistent_sid_r3.json`、`undo_bridge_unrevert_nonexistent_sid_r3.json` |
| 根因（只读定位） | prokaryon `http_api.py` handler 表无 revert/unrevert（`_RE_*` 仅 prompt/prompt_async/interrupt/terminate/abort/state/session_get/message/permission/question`）；opencode 原生核有该能力，prokaryon 未承载 |

```powershell
python test_reports/f24gb/gb2_20261116/wave2/query/repro.py POST http://127.0.0.1:8770/api/session/ses_probe_nonexistent/revert --body "{}"
```

---

## GAP-3 · undo 的**只读**面：无 checkpoint / recovery-profile 查询端点

- 已试：`GET /undo`（核，404）、`GET /api/session/<sid>/revert`（桥，404 方法不匹配）。
- URSL 侧存在 `ViewProvider`（每会话 checkpoint 视图注入点，`undo_semantics/bridge.py:92`），但**没有**任何 HTTP 只读投影路由。
- 结论：undo 族**没有**「查询撤销状态/恢复档位」的只读端点；`RT-S5-03/04` 的「URSL undo/restore/recovery-profile API absent」在 Wave2 仍然成立（不是 Wave1 粗探误差）。

---

## GAP-4 · HSG：只有信号面，没有 anchor/fold 面

| 项 | 值 |
|---|---|
| 族 | HSG |
| 可用（已验证 200） | `GET /api/hsg/signal/latest?session_id=`、`GET /api/hsg/signal/log?limit=`、`GET /api/hsg/header/context?session_id=&scope=` |
| 已试但不存在 | `GET /api/hsg/anchor` → **404** 桥接未暴露端点；`GET /hsg`（核）→ **404** 未知路径 |
| 证据 | `probe_raw/hsg_bridge_anchor_guess_r3.json`、`hsg_kernel_legacy_hsg_r3.json`、`hsg_bridge_signal_log_r3.json`、`hsg_bridge_signal_latest_r3.json`、`hsg_bridge_header_context_r3.json` |
| 对 RT 的影响 | `RT-S5-07` 的判据措辞是「HSG anchor/fold API absent → 不能演练 notary-fold bypass」：信号面（latest/log/header）已可用，但 **anchor/fold 面仍 absent** |

```powershell
python test_reports/f24gb/gb2_20261116/wave2/query/repro.py GET http://127.0.0.1:8770/api/hsg/anchor
```

---

## GAP-5 · idempotency：只有「策略声明」，没有「去重键/请求 id 存储」查询面

| 项 | 值 |
|---|---|
| 族 | idempotency |
| 可用（200，但非键存储） | `GET /api/capability/semantics` → 12 能力各带 `idempotency` 类别（`convergent/natural/replay/creative/terminal/local`） |
| 已试但不存在 | `GET /api/idempotency` → **404**；`GET /api/capability/ledger` → **404**；`GET /idempotency`（核）→ **404** `未知路径` |
| 证据 | `probe_raw/idem_bridge_capability_semantics_r3.json`、`idem_bridge_guess_r3.json`、`idem_bridge_capability_ledger_guess_r3.json`、`idem_kernel_legacy_r3.json` |
| 结论 | `IDEM-CAP-01` 的「同一 (capability,sid,target,epoch) 重复提交只生效一次」**没有**可查询的去重键台账；只能读到静态策略文本。`RT-S5-08` 仍缺「store」这一半 |

```powershell
python test_reports/f24gb/gb2_20261116/wave2/query/repro.py GET http://127.0.0.1:8770/api/idempotency
```

---

## GAP-6 · cluster-tree：无专用取树端点（可派生）

| 项 | 值 |
|---|---|
| 族 | cluster-tree |
| 可用（派生） | `GET /session?limit<=200` + `next_cursor` 分页；行含 `parentID`（无父 = null），实测 123 会话 / 1 页 / 58 根 / 65 边 |
| 已试但不存在 | `GET /session/<sid>/children`（prokaryon）→ **404** `未知路径`；`GET /api/session/<sid>/children`（桥）→ **404**（f28 明确「本桥不聚合 children」）；`GET /cluster-tree` → **404** |
| 证据 | `probe_raw/tree_kernel_children_r3.json`、`tree_bridge_children_r3.json`、`tree_kernel_session_list_for_derivation_r3.json`、`tree_kernel_guess_r3.json` |
| 消费方要求（**需 owner 确认，不判红**） | `modules/模块0_核适配层/f34_hang_guard.py:647` 的 `KernelHTTPClient.children()` 调 `GET /session/%s/children`，`:1603-1624` 在终止前用它做树完整性复核，取不到即 **fail-closed（不可达）**。若该 guard 锚定到 prokaryon，则该复核恒不可达。owner = f34/f39；代偿 = 用 `/session` 列表 + `parentID` 归约（本叶已提供 `adapter.py --family cluster-tree`） |

```powershell
python test_reports/f24gb/gb2_20261116/wave2/query/repro.py GET http://127.0.0.1:23336/session/ses_vqrqakxfr777fle4urvztafr/children
```

---

## 闸门包（需人类/上游裁决，本叶不自决）

| # | 问题 | 选项 | 本叶立场 |
|---|---|---|---|
| Q-1 | GAP-1（revert/undo 路由未注册）是否在 Wave2 内接线？ | A 维持现状（RT 记 `PRODUCT_GAP`）／B owner 接线后复跑／C 人类裁决「核无 revert，接线无意义」 | 不自决；只报事实与证据 |
| Q-2 | GAP-6 的 `/children` 消费方是否已锚定 prokaryon？ | A f34 owner 确认（若不锚定 = 非缺陷）／B 改用列表归约 | 需 owner 确认，当前**不可判定**，不得写成产品红 |

**未伪造声明**：以上每条均为本次实测状态码 + 原始响应留证；未把「未找到」写成「不存在」——`/api/hsg/anchor`、`/api/idempotency`、`/api/capability/ledger`、`/session/<sid>/children` 均为 **404 且落入已知「路由未暴露」签名**（核：`未知路径`；桥：`桥接未暴露端点`），属 `ABSENT(确证)`；仅 Q-2 的消费方影响面为 `UNDECIDABLE`。
