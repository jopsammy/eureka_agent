---
timestamp: "2026-12-15 16:00:00"
issue_id: "模块13-20261215-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_hsg_signal.py"
  - "d:/eureka_agent/modules/模块13_Homura-s-gun锚点契约/signal_api/push.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_hsg_signal_repo.py"
  - "d:/eureka_agent/.trae/documents/20261215_模块0_HSG信号按工程仓注入.md"
affected_modules: ["模块13", "模块0"]
---

# HSG 信号推送支持仓级 registry 与权威透传

## 第一章：问题分析

### 问题现象

W3 独立验证 `test_reports/anchor_chain_20261215/W3/evidence/verify_04_hsg.json`：合法已固定工程仓（5 件，authority=human、本地 `.eureka/.anchors/scopes.yaml` 已注册、evidence/valid_until 齐全）经 `u0_hsg_signal` repo leaves 后被 fold 判为 `critical: authority_insufficient + scope:unregistered`，卡片 `attention` 并注入误导文案（`media-modules::evidence | authority=insufficient`）。

### 影响范围

模块0 HSG repo 模式信号卡（`push_boundary` / `prepare_prompt`）与模块13 `signal_api.push`。仅影响 repo 模式 fold 输入；app 既有 D2 / 空 leaves 路径不变。

### 根因分析

1. `_repo_leaves` 经 `_anchor_rows_from_docs` → `signal_api.leaves.from_anchor_records`：该转换固定 `authority={}` / `claim={}` / `evidence=()` / `valid_until={}`，丢失 header 真实字段，evidence 簇被 I3 判 `authority_insufficient`。
2. `signal_api.push.push()` 调 `fold_constellation(leaves, include_root=True)` 未传 `registry`，默认读 app 仓 `core/scopes.yaml`（不含工程仓本地 scope）→ `scope_known=False` → `scope:unregistered`。

## 第二章：修复方案

### 方案描述

- **A（权威/证据透传）**：`u0_hsg_signal._repo_leaves` 改为从 repo `DeclaredDoc`/claim 直接构造 `core.api.AnchorLeaf`：保留 `anchor_id` / `generation` / `scope` / `subject_kind`+`subject_id`（claim.subject，缺失回退 document/relpath）/ `claim_type` / `asserted_status`（缺失回退 status）/ `status`（合法集合校验）/ `content_hash`+`body_hash` / `provenance` / `asserted_at` / `claim=dict(claim)` / `evidence`（dict 项）/ `authority=dict(...)` / `valid_until=dict(...)`；类型错误安全回退 `{}`/`()`，按 `(subject_id, anchor_id, generation, claim_type)` 确定性排序；仅 repo 模式使用。
- **B（仓级 registry）**：`signal_api/push.push()` 新增 add-only keyword `registry: str | Path | None = None`，透传 `fold_constellation(..., registry=registry)`；默认 `None` 行为逐字不变。
- **C（调用接线）**：`push_boundary` 在会话有 repo 映射且未显式传 `leaves` 时，取 `<repo>/.eureka/.anchors/scopes.yaml`（存在才传，否则 None）；用 `inspect.signature` 检测旧 monkeypatch `push_fn` 是否接受 `registry`，不接受则保持旧调用形状（不做异常吞噬）。
- **D（测试）**：健康 5 件 `media-modules` repo（本地 scopes.yaml 注册、authority=human、evidence/valid_until 齐全）→ 卡片 nominal / ok=True / total_leaves=5 / 无 items；`prepare_prompt` 只注入声明头不注入信号卡；非 OK（额外 closure authority=none）→ 注入信号卡且条件为 authority_insufficient，非 `scope:unregistered`；并断言 leaves 的 authority/evidence/valid_until 透传与 push 签名兼容。

### 替代方案

- 改 `from_anchor_records` 增加 authority/evidence 参数：会改变 D2 生产投影语义（现契约固定保守 `{}`），风险外溢，否决。
- 在 app `core/scopes.yaml` 注册所有工程仓 scope：跨仓注册污染且不可扩展，否决。

### 风险评估

- `AnchorLeaf` 字段来自被捕获的声明头原文，authority 不伪造（缺失即空）；坏类型仅安全回退，不静默改写语义。
- `push` 新参数默认 `None` 完全兼容；旧 `push_fn` 通过签名检查保持旧调用。`EUREKA_HSG_SIGNAL=0` / policy off / 预算与行序不变。

## 第三章：实现步骤

- [x] `u0_hsg_signal.py`：`_anchor_leaf_class` / `_repo_leaf_from_claim` / `_repo_leaves` 完整叶子构造
- [x] `u0_hsg_signal.py`：`_repo_registry_path` / `_push_accepts_registry` / `push_boundary` registry 接线与旧签名兼容
- [x] `signal_api/push.py`：`push(..., registry=None)` add-only 透传
- [x] `test_u0_hsg_signal_repo.py`：健康 OK、非 OK 条件、字段透传、签名兼容用例
- [x] 运行回归与 W3 fixture 复算；落档

## 第四章：预期效果

### 验证方式

- W3 fixture 复算：`push_boundary` → `ok=True / status=nominal / total_leaves=5 / items=[]`；`prepare_prompt` 注入声明头、不注入信号卡。
- 健康 repo 测试全绿；非 OK repo 仍注入且条件正确；既有 `test_u0_hsg_signal.py` 12 passed。

### 回滚方案

回退 `u0_hsg_signal.py` 的 `_repo_leaves`/`push_boundary` 与 `push.py` 的 registry 参数并删除新增测试用例即可；无公共契约变更。

## 实际结果

### 文件 sha256（SHA256）

| 文件 | sha256 |
|---|---|
| `modules/模块0_核适配层/u0_hsg_signal.py` | `1E73C330A6335C6969F9A215509388881B960C7F8050A0FD802F500236BEBBF8` |
| `modules/模块13_Homura-s-gun锚点契约/signal_api/push.py` | `75A65023DECCB3FCA9027F641DD858440B55DFB69DB5626E836F0D2C91231C63` |
| `modules/模块0_核适配层/test_u0_hsg_signal_repo.py` | `33F8C2E3263B3A5352F937AC91FE830879F5BFB317487FFC29F33411DC0EC96C` |

### 测试命令与结果（工作目录 `d:/eureka_agent/modules/模块0_核适配层`）

- `python -m py_compile` 上述三文件 → COMPILE_OK
- `python -m pytest test_u0_hsg_signal_repo.py -q` → `15 passed`
- `python -m pytest test_u0_hsg_signal.py test_u0_hsg_signal_repo.py -q` → `27 passed`
- `python -m pytest test_f45_p3_bridge_agent.py test_w6a2_prompt_location.py test_u0_bridge_run_start_seq.py -q` → `42 passed`
- `python -m pytest test_u0_http_bridge.py -q -k "prompt or hsg or send"` → `4 passed, 75 deselected`
- `python -m pytest test_f702_yellow_bridge_semantics.py -q -k "hsg or brg"` → 15 passed + 1 既有无关失败 `test_brg011_checkpoint_decodes_query_and_delegates`（旧测试桩缺 `session_id` kw，本次未触碰）

### W3 fixture 复算（真实证据）

对 `test_reports/anchor_chain_20261215/W3/fixture/exp-bay` 直接复算：
`leaves=5`，每条 `authority.kind=human`、`evidence_len=1`、`valid_until` 非空；`push_boundary("session_start")` → `ok=True`、`status=nominal`、`total_leaves=5`、`items=[]`；`prepare_prompt` → `header_banner=True`、`has_signal_card=False`、`injected=0`。

### 残差 / 未闭合项

- 仅 repo 模式使用完整叶子；app D2 / `from_anchor_records` 保守投影保持原样（非本次范围）。
- registry 仅取 `<repo>/.eureka/.anchors/scopes.yaml`；仓库若使用其他路径需后续按需扩展。
- 非 OK 条件优先级沿用模块13 templates（authority_insufficient 先于 closure_unsettled），未改动模板语义。
