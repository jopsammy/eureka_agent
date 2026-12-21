# -*- coding: utf-8 -*-
"""CUI checkpoint 生产端（桥事件流 → 真实 checkpoint）。

定位
----
消费桥 ``GET /api/event`` 的全局 SSE 透传（tool part：``write`` / ``edit`` /
``bash``），在**回合边界**把一个回合内工作区内的文件变更发布为一个真实 CUI
checkpoint。事件词汇同时支持：

- opencode：``part.type == "tool"``（pending/running 为执行前）+ ``session.idle``；
- prokaryon（dev 桥实测）：``tool.call`` / ``tool.result`` / ``session.terminal``。
  prokaryon 在工具执行后才追加 tool 事件，故 before image 由「上一窗口 after /
  启动基线快照」重建（``baseline_prefixes``），不以磁盘现值冒充 before。

    runtime.ingest(fs.change …) × N  →  runtime.checkpoint(trigger_id, coverage)  →  runtime.close()

**turn 语义 = checkpoint 粒度（降级语义）**：一个 turn = 一次已发布 checkpoint 的
变更窗口 ``(前一节点 seq, 本节点 seq]``；不是内核会话回合（prompt→assistant）
语义。``trigger_id = "turn:<session>:<n>"`` 仅自证"第 n 个已发布窗口"，禁止在收据 /
日志中声称"用户回合"。

纪律
----
- **纯逻辑 + 可注入事件流**：``feed(raw)`` 接收 SSE 行 / 字典；无网络依赖。
- **只在发布期持锁**：每次发布新建 runtime → ingest/checkpoint → ``close()``（释放
  ``<data-dir>/lock.json``）。锁冲突（他者持写锁）按上限退避重试，不长期占用。
- **不伪造**：before image 取"执行前读盘"，after 取"完成后读盘并与 tool input 核对"；
  读不到 / 对不上 / 有 bash / 有事件缺口 / 事件断连 / 路径越界 → coverage 降级
  （``partial`` / ``undecidable``），**宁 partial 不伪 complete**。
- **空窗口不 publish**（避免 ``status=applied, applied=[]`` 的假收据）；被跳过的
  降级窗口把 ``uncheckpointed_window`` 结转给下一个窗口，使下一次撤销诚实 blocked。
- 不写 ``public/**`` / ``.eureka/**``；不越 workspace。
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional

from . import strategy_arms

TURN_TRIGGER_PREFIX = "turn:"
#: S2/S3 per-step checkpoints use a distinct, still-opaque trigger prefix so a
#: step trigger never collides with the S0 ``turn:`` window registry semantics.
STEP_TRIGGER_PREFIX = "step:"

#: 会导致工作区写、但本生产端不建模的 tool 名（出现即降级，不伪 complete）
KNOWN_WRITE_TOOLS = frozenset({"write", "edit"})
BASH_TOOLS = frozenset({"bash"})
UNMODELED_WRITE_TOOLS = frozenset({"patch", "apply_patch", "multiedit", "multi_edit"})

COVERAGE_COMPLETE = "complete"
COVERAGE_PARTIAL = "partial"
COVERAGE_UNDECIDABLE = "undecidable"

_COVERAGE_ORDER = {COVERAGE_COMPLETE: 0, COVERAGE_PARTIAL: 1, COVERAGE_UNDECIDABLE: 2}


def _worst(*values: str) -> str:
    best = COVERAGE_COMPLETE
    for value in values:
        if _COVERAGE_ORDER.get(value, 2) > _COVERAGE_ORDER[best]:
            best = value
    return best


def _sha256(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------
# W84 · post-publish attestation side-band (closes the null verified/counted trap)
# --------------------------------------------------------------------------
#: Append-only attestation ledger written next to ``checkpoints.jsonl``.  The
#: checkpoint row keeps ``verified``/``counted = null`` (unknown at publish time),
#: while the authoritative verify read-back lands here afterwards.
ATTESTATION_FILE = "attestations.jsonl"
ATTESTATION_SCHEMA_VERSION = "cui.attestation/1.0.0"


def attestation_path(data_dir: str) -> str:
    """Return the attestation ledger path for ``data_dir``."""

    return os.path.join(os.path.abspath(data_dir), ATTESTATION_FILE)


def append_attestation(data_dir: str, record: Mapping[str, Any]) -> dict:
    """Append one attestation record (append-only; never rewrites history)."""

    path = attestation_path(data_dir)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    payload = dict(record)
    payload.setdefault("attestation_version", ATTESTATION_SCHEMA_VERSION)
    payload.setdefault("ts", time.time())
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    return payload


def read_attestations(data_dir: str) -> list[dict]:
    """Read the append-only attestation ledger (skips malformed lines)."""

    path = attestation_path(data_dir)
    out: list[dict] = []
    if not os.path.isfile(path):
        return out
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                text = line.strip()
                if not text:
                    continue
                try:
                    value = json.loads(text)
                except (TypeError, ValueError):
                    continue
                if isinstance(value, dict):
                    out.append(value)
    except OSError:
        return out
    return out


def attestation_for(
    data_dir: str,
    *,
    trigger_id: Optional[str] = None,
    root: Optional[str] = None,
    seq: Optional[int] = None,
) -> Optional[dict]:
    """Join a checkpoint row to its post-publish attestation (latest wins).

    Reading contract: a checkpoint ``verified``/``counted`` of ``null`` is a
    placeholder, **not** "verified".  Callers that need the authoritative value
    must join on ``trigger_id`` (preferred; unique per publish) or ``root`` and
    read ``verified``/``counted`` here.  ``None`` means "no attestation recorded".
    """

    for record in reversed(read_attestations(data_dir)):
        if trigger_id is not None and str(record.get("trigger_id")) == str(trigger_id):
            return record
        if root is not None and str(record.get("root")) == str(root):
            return record
        if seq is not None:
            try:
                if int(record.get("seq")) == int(seq):
                    return record
            except (TypeError, ValueError):
                continue
    return None


# --------------------------------------------------------------------------
# 事件归一化（桥 /api/event 的 data 帧；兼容 v2 data、v1 properties、扁平）
# --------------------------------------------------------------------------
def _as_mapping(value: Any) -> Optional[Mapping[str, Any]]:
    return value if isinstance(value, Mapping) else None


# W84 · structured S6 detection (decouple from the "public" error_text wording)
_DENY_DECISIONS = frozenset({"deny", "denied", "block", "blocked", "forbidden", "reject", "rejected"})
# W92 · real prokaryon deny shape: the kernel does NOT emit decision/resource/target
# (it uses ``error_code`` + ``content.detail``).  These are the codes the kernel's
# builtin tools return when a write/read is refused (see session/builtin_tools.py).
# A public target is still required, so a non-public ``path_not_allowed`` never
# raises S6 (the target filter below is the guard).
_DENY_ERROR_CODES = frozenset({
    "path_not_allowed",
    "tool_not_allowed",
    "permission_denied",
    "access_denied",
    "not_permitted",
    "forbidden",
    "denied",
    "rejected",
})

#: Token-level permission hints used **with** a structured public target path.
#: Deliberately not tied to the English word "public".
_PERMISSION_ERROR_TOKENS = (
    "rule which prevents",
    "permission",
    "not allowed",
    "not permitted",
    "operation not permitted",
    "access denied",
    "denied",
    "forbidden",
    "reject",
)


def _normalized_target(value: Any) -> str:
    text = "" if value is None else str(value).strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text


def _is_public_target(value: Any) -> bool:
    text = _normalized_target(value)
    return text == "public" or text.startswith("public/")


def _event_target_path(event: Mapping[str, Any]) -> Optional[str]:
    """Best-effort structured tool target (write/edit path) from a tool frame."""

    for key in ("filePath", "file_path", "path", "target", "resource"):
        value = event.get(key)
        if value:
            return str(value)
    input_map = _as_mapping(event.get("input")) or {}
    for key in ("filePath", "file_path", "path", "target", "resource"):
        value = input_map.get(key)
        if value:
            return str(value)
    return None


def _permission_info(event: Mapping[str, Any]) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Return ``(decision, resource, target)`` from structured permission fields.

    Upstream governance/permission payloads (if present) are preferred over the
    brittle ``error_text`` wording.  Any missing field stays ``None``.
    """

    decision: Optional[str] = None
    resource: Optional[str] = None
    target: Optional[str] = None
    permission = _as_mapping(event.get("permission"))
    for container in (event, permission):
        if not isinstance(container, Mapping):
            continue
        if decision is None:
            raw = container.get("decision") or container.get("verdict")
            if raw is not None:
                decision = str(raw)
        if resource is None:
            raw = container.get("resource")
            if raw is not None:
                resource = str(raw)
        if target is None:
            raw = container.get("target")
            if raw is not None:
                target = str(raw)
    target_decl = _as_mapping(event.get("target_decl"))
    if resource is None and isinstance(target_decl, Mapping):
        raw = target_decl.get("resource")
        if raw is not None:
            resource = str(raw)
    return decision, resource, target


def deny_facts(
    event: Mapping[str, Any],
    status: Optional[str],
    err_text: str,
    *,
    fallback_target: Optional[str] = None,
) -> dict:
    """Classify an S6 public deny and return the full structured fact set.

    Detection is **structured-first, text as fallback**:

    1. explicit deny ``decision``  + public ``resource``/``target``  -> structured;
    2. real prokaryon deny shape: ``status=error`` + public target + a deny
       ``error_code`` (``path_not_allowed`` …)  -> structured (W92);
    3. ``status=error`` + public target + a permission-flavoured error token
       (``rule which prevents`` / ``permission`` / …)  -> structured;
    4. ``status=error`` + ``"public"`` / ``"rule which prevents"`` in text -> text.

    ``fallback_target`` lets the caller supply the tool's target path recovered
    from the preceding ``tool.call`` (prokaryon ``tool.result`` does not carry the
    input), so a real deny is still classified structurally.  ``detector_basis``
    records *why* it matched (``decision`` / ``error_code`` / ``permission_token``
    / ``text``) so coverage is auditable.
    """

    decision, resource, target = _permission_info(event)
    target_path = target or resource or _event_target_path(event) or fallback_target
    public_target = _is_public_target(target_path)
    error_code = str(event.get("error_code") or "").strip().lower() or None
    deny_like = str(decision or "").strip().lower() in _DENY_DECISIONS
    error_code_deny = bool(error_code) and error_code in _DENY_ERROR_CODES
    text = (err_text or "").lower()
    is_public_deny = False
    detector = ""
    basis = ""
    if public_target and (deny_like or (status == "error" and error_code_deny)):
        is_public_deny = True
        detector = "structured"
        basis = "decision" if deny_like else "error_code"
    elif status == "error" and public_target and any(tok in text for tok in _PERMISSION_ERROR_TOKENS):
        is_public_deny = True
        detector = "structured"
        basis = "permission_token"
    elif status == "error" and ("public" in text or "rule which prevents" in text):
        is_public_deny = True
        detector = "text"
        basis = "text"
    return {
        "is_public_deny": is_public_deny,
        "detector": detector,
        "detector_basis": basis,
        "decision": decision,
        "resource": resource,
        "target": target,
        "target_path": target_path,
        "public_target": public_target,
        "error_code": error_code,
    }


def classify_public_deny(
    event: Mapping[str, Any],
    status: Optional[str],
    err_text: str,
    *,
    fallback_target: Optional[str] = None,
) -> tuple[bool, str]:
    """Return ``(is_public_deny, detector)``; see :func:`deny_facts`."""

    facts = deny_facts(event, status, err_text, fallback_target=fallback_target)
    return bool(facts["is_public_deny"]), str(facts["detector"])


def _unwrap_envelope(raw: Mapping[str, Any]) -> tuple[str, Mapping[str, Any], Optional[int]]:
    """返回 ``(type, payload, durable_seq)``。

    桥 ``/api/event`` 是核事件原样透传：v2 帧为 ``{id,type,data,durable}``，compat
    帧为 ``{id,type,data}``（BP-3 ``session.idle``），legacy 形态为
    ``{type,properties}``；三者统一到 payload。
    """

    event_type = str(raw.get("type") or raw.get("event") or raw.get("event_type") or "")
    payload = _as_mapping(raw.get("data"))
    if payload is None:
        payload = _as_mapping(raw.get("properties"))
    if payload is None:
        payload = raw
    durable = _as_mapping(raw.get("durable"))
    seq: Optional[int] = None
    if durable is not None:
        try:
            seq = int(durable.get("seq"))
        except (TypeError, ValueError):
            seq = None
    if seq is None and isinstance(raw.get("seq"), int):
        seq = int(raw["seq"])
    return event_type, payload, seq


def _tool_input(raw_arguments: Any) -> dict:
    """``tool.call.arguments`` -> dict（prokaryon 传 JSON 字符串；兼容 dict）。"""

    if isinstance(raw_arguments, Mapping):
        return dict(raw_arguments)
    if isinstance(raw_arguments, str) and raw_arguments.strip():
        try:
            parsed = json.loads(raw_arguments)
        except ValueError:
            return {}
        if isinstance(parsed, Mapping):
            return dict(parsed)
    return {}


def _extract_permission(raw, payload, part):
    """Collect structured permission info (decision/resource/target) from a frame.

    W84: this lets S6 detection key on the permission module's structured
    resource/target fields instead of parsing localized ``error_text``.  Any
    missing field stays ``None``; the text fallback in
    :func:`classify_public_deny` is retained.
    """

    decision = resource = target = None
    sources = [raw, payload, part]
    state = _as_mapping((part or {}).get("state")) if isinstance(part, Mapping) else None
    if state is not None:
        sources.append(state)
        metadata = _as_mapping(state.get("metadata"))
        if metadata is not None:
            sources.append(metadata)
    for source in sources:
        if not isinstance(source, Mapping):
            continue
        permission = _as_mapping(source.get("permission"))
        for container in (source, permission):
            if not isinstance(container, Mapping):
                continue
            if decision is None:
                value = container.get("decision")
                if value is None:
                    value = container.get("verdict")
                if value is not None:
                    decision = str(value)
            if resource is None:
                value = container.get("resource")
                if value is not None:
                    resource = str(value)
            if target is None:
                value = container.get("target")
                if value is not None:
                    target = str(value)
    if decision is None and resource is None and target is None:
        return None
    return {"decision": decision, "resource": resource, "target": target}


def normalize_event(raw: Mapping[str, Any]) -> dict:
    """把一条 SSE / 适配器帧归一为 ``{kind, session_id, tool, call_id, status, input}``。

    ``kind`` ∈ ``idle`` / ``tool`` / ``turn_start`` / ``other``。识别三类事件词汇：

    - **opencode**：tool **part**（``part.type == "tool"``）→ ``session.idle`` 定窗；
      其中 ``status in (pending, running)`` 为**执行前**帧（``pre_exec=True``，可读盘取
      before image）。
    - **prokaryon**（dev 桥实测）：``tool.call`` / ``tool.result`` /
      ``session.terminal``。prokaryon 在工具**执行后**才追加 ``tool.call``/``tool.result``，
      故 ``pre_exec=False``——before image 不能从磁盘读（读到的已是 after），必须由
      producer 用「上一窗口 after / 启动基线」重建。
    - **回合起点**（W87）：``message.user`` 在 prompt 受理时**先于** worker 落账
      （``pre_exec=True``），归一为 ``kind="turn_start"``，不是文件变更、不参与窗口。

    其余事件不参与变更集（但仍参与 seq 连续性观测）。
    """

    event_type, payload, durable_seq = _unwrap_envelope(raw)
    part = _as_mapping(payload.get("part"))
    session_id = None
    for holder in (part, payload):
        if holder is None:
            continue
        for key in ("sessionID", "session_id", "sessionId"):
            value = holder.get(key)
            if value:
                session_id = str(value)
                break
        if session_id:
            break
    if session_id is None:
        value = raw.get("aggregate_id") or raw.get("aggregateID")
        if value:
            session_id = str(value)

    permission = _extract_permission(raw, payload, part)
    normalized = {
        "kind": "other",
        "event_type": event_type,
        "session_id": session_id,
        "tool": None,
        "call_id": None,
        "message_id": None,
        "turn_role": None,
        "status": None,
        "input": {},
        "durable_seq": durable_seq,
        "pre_exec": False,
        "terminal_reason": None,
        "event_source": "opencode" if part is not None else "",
        # f38-b W75 (additive): v2 signal facts (S2 exit / dur_anom duration /
        # S6 deny text).  S0 ignores these; only arm=F1 --f1-v2 consumes them.
        "exit_code": None,
        "duration_ms": None,
        "error_text": None,
        # W84: structured permission facts (decision/resource/target) if present.
        "permission": permission,
        # W92: real prokaryon deny code (e.g. path_not_allowed); None if absent.
        "error_code": None,
    }
    if event_type == "session.idle":
        normalized["kind"] = "idle"
        normalized["event_source"] = "opencode"
        return normalized
    if event_type == "session.terminal":
        # prokaryon：会话终态（=回合边界）。reason ∈ completed/failed/interrupted。
        normalized["kind"] = "idle"
        normalized["event_source"] = "prokaryon"
        normalized["terminal_reason"] = str(payload.get("reason") or "") or None
        return normalized
    if event_type == "session.status":
        # 桥 canonical terminal 帧：{status:"idle", state:"terminal"}。
        status = str(payload.get("status") or payload.get("state") or "")
        if status in ("idle", "terminal"):
            normalized["kind"] = "idle"
            normalized["event_source"] = "prokaryon"
            terminal = _as_mapping(payload.get("terminal")) or {}
            normalized["terminal_reason"] = str(terminal.get("reason") or "") or None
            return normalized
    if event_type == "message.user":
        # W87 · 回合起点（人类发起新回合的固定点）。prokaryon 在 prompt 受理时
        # 由 `execution._admit_locked` **先落账 `message.user`，再 `_start_worker`**，
        # 因此该帧是**行动前**（pre_exec=True），而非工具执行后的回填。semantic:
        # 人类发送新 prompt ⇒ 新回合起点。message_id 供幂等重试去重；durable_seq
        # 供同帧精确去重。**不得**用 tool.completed / session.terminal 等 post-exec
        # 帧冒充 pre-action 起点。
        normalized["kind"] = "turn_start"
        normalized["event_source"] = "prokaryon"
        normalized["pre_exec"] = True
        mid = payload.get("message_id")
        normalized["message_id"] = str(mid) if mid else None
        role = payload.get("role")
        normalized["turn_role"] = str(role) if role else "user"
        admitted = payload.get("admitted_at_ms")
        normalized["admitted_at_ms"] = admitted if isinstance(admitted, int) else None
        return normalized
    if event_type in ("session.next.tool.called", "session.next.tool.success"):
        # 桥 **全局** ``/api/event`` 透传的 durable 工具帧（W2-A 映射词汇）。
        # 产品栈 stock spawn 的 producer 订阅全局流（无 ``--session-id``）时收到的
        # 就是这一族，而非 prokaryon 原始 ``tool.call``/``tool.result``。语义与
        # prokaryon 一致：均在工具**执行后**追加 → ``pre_exec=False``，before image
        # 由「启动基线 / 上一窗口 after」重建（见 ``_capture_before``）。
        input_map = _as_mapping(payload.get("input")) or {}
        result_map = _as_mapping(payload.get("result")) or {}
        if event_type == "session.next.tool.called":
            status = "pending"
        elif payload.get("ok") is False or result_map.get("error_code"):
            status = "error"
        else:
            status = "completed"
        normalized.update(
            {
                "kind": "tool",
                "tool": str(payload.get("tool") or ""),
                "call_id": str(payload.get("callID") or payload.get("tool_call_id") or "") or None,
                "status": status,
                "input": dict(input_map),
                "pre_exec": False,
                "event_source": "prokaryon",
                "error_code": str(result_map.get("error_code") or payload.get("error_code") or "") or None,
            }
        )
        return normalized
    if event_type in ("tool.call", "tool.result"):
        # prokaryon：tool.call 与 tool.result 均在工具执行后追加。
        input_map = _tool_input(payload.get("arguments"))
        if event_type == "tool.call":
            status = "pending"
        elif payload.get("ok") is False or payload.get("error_code"):
            status = "error"
        else:
            status = "completed"
        normalized.update(
            {
                "kind": "tool",
                "tool": str(payload.get("name") or ""),
                "call_id": str(payload.get("tool_call_id") or payload.get("callID") or "") or None,
                "status": status,
                "input": input_map,
                "pre_exec": False,
                "event_source": "prokaryon",
                "error_code": str(payload.get("error_code") or "") or None,
            }
        )
        meta = _as_mapping(payload.get("metadata")) or {}
        tm = _as_mapping(payload.get("time")) or {}
        content = _as_mapping(payload.get("content")) or {}
        exit_code = meta.get("exit")
        if exit_code is None:
            exit_code = content.get("exit_code")  # prokaryon tool.result error shape
        normalized["exit_code"] = exit_code
        try:
            if tm.get("start") is not None and tm.get("end") is not None:
                normalized["duration_ms"] = int(tm["end"]) - int(tm["start"])
        except (TypeError, ValueError):
            normalized["duration_ms"] = None
        err = payload.get("error")
        if err is None:
            err = content.get("detail") or payload.get("error_code")
        normalized["error_text"] = None if err is None else str(err)
        return normalized
    if part is not None and str(part.get("type") or "") == "tool":
        state = _as_mapping(part.get("state")) or {}
        input_map = _as_mapping(state.get("input")) or {}
        status = str(state.get("status") or "") or None
        normalized.update(
            {
                "kind": "tool",
                "tool": str(part.get("tool") or ""),
                "call_id": str(part.get("callID") or part.get("call_id") or "") or None,
                "status": status,
                "input": dict(input_map),
                "pre_exec": status in ("pending", "running"),
            }
        )
        meta = _as_mapping(state.get("metadata")) or {}
        tm = _as_mapping(state.get("time")) or {}
        normalized["exit_code"] = meta.get("exit")
        normalized["error_code"] = str(state.get("error_code") or "") or None
        try:
            if tm.get("start") is not None and tm.get("end") is not None:
                normalized["duration_ms"] = int(tm["end"]) - int(tm["start"])
        except (TypeError, ValueError):
            normalized["duration_ms"] = None
        err = state.get("error")
        normalized["error_text"] = None if err is None else str(err)
    return normalized


# --------------------------------------------------------------------------
# 回合内变更缓冲
# --------------------------------------------------------------------------
@dataclass
class _PendingChange:
    path: str
    kind: str
    before: Optional[bytes] = None
    before_known: bool = False
    after: Optional[bytes] = None
    after_known: bool = False


@dataclass
class _CallState:
    tool: str
    path: Optional[str] = None
    before: Optional[bytes] = None
    before_known: bool = False
    captured: bool = False
    input_map: dict = field(default_factory=dict)


@dataclass
class PublishResult:
    session_id: str
    turn: int
    trigger_id: str
    seq: int
    root: str
    coverage: str
    changes: list[dict]
    reverse: dict[str, dict]
    published_at: float
    # ---- f38-b trace schema (§4) metadata (additive; S0 keeps idle/null) ----
    arm_id: str = strategy_arms.ARM_S0
    decision_rule: str = strategy_arms.DECISION_RULE_IDLE
    seed: int = 0
    propensity: Optional[float] = None
    #: ``counted ⟺ persisted ∧ verified`` (INV-B3 / T2.4): verify = the published
    #: checkpoint tree was read back and matches the workspace after image.
    verified: bool = True

    def to_dict(self) -> dict:
        def _safe(change: Mapping[str, Any]) -> dict:
            before = change.get("before")
            after = change.get("after")
            return {
                "path": change.get("path"),
                "kind": change.get("kind"),
                "before_present": before is not None,
                "after_present": after is not None,
                "before_len": len(before) if before is not None else None,
                "after_len": len(after) if after is not None else None,
                "before_hash": _sha256(before) if before is not None else None,
                "after_hash": _sha256(after) if after is not None else None,
            }

        return {
            "session_id": self.session_id,
            "turn": self.turn,
            "trigger_id": self.trigger_id,
            "seq": self.seq,
            "root": self.root,
            "coverage": self.coverage,
            "changes": [_safe(item) for item in self.changes],
            "reverse_paths": sorted(self.reverse),
            "reverse": {path: dict(frame) for path, frame in self.reverse.items()},
            "published_at": self.published_at,
            # f38-b per-checkpoint trace metadata (arm_id / decision_rule / seed
            # / propensity per GROUP_CONTRACT §4; propensity null unless S3).
            "arm_id": self.arm_id,
            "decision_rule": self.decision_rule,
            "seed": self.seed,
            "propensity": self.propensity,
            "verified": bool(self.verified),
            "counted": self.counted,
        }

    @property
    def counted(self) -> bool:
        """``counted ⟺ persisted ∧ verified`` — persisted is implied by the result."""

        return bool(self.verified)


@dataclass
class _SessionBuffer:
    session_id: str
    changes: dict[str, _PendingChange] = field(default_factory=dict)
    calls: dict[str, _CallState] = field(default_factory=dict)
    bash_seen: bool = False
    degraded: set[str] = field(default_factory=set)
    carried: set[str] = field(default_factory=set)
    last_durable_seq: Optional[int] = None
    turn_counter: int = 0
    pending_turn: bool = False
    skipped_windows: int = 0
    # ---- S2/S3 per-step budget accumulation (reset at each checkpoint) ----
    tool_events_since_cp: int = 0
    bytes_since_cp: int = 0
    step_counter: int = 0
    #: f38-b W12: the current (open) turn had any tool activity (write OR read).
    #: At each turn boundary (idle/terminal) this advances ``turn_counter`` exactly
    #: once (then resets), so a read-only / all-rejected turn still consumes a
    #: window (no checkpoint => coverage A=0), and duplicate idle frames of the same
    #: turn do not double-count. Step emits never advance nor block the turn.
    turn_had_activity: bool = False
    #: f38-b W13: call_ids already observed. Used so a *new* tool_call (pre-exec or
    #: unseen call_id) arms the turn, while a stray/late ``tool.result`` of an
    #: already-seen call does NOT re-arm -> no double-advance of ``turn_counter``.
    seen_call_ids: set[str] = field(default_factory=set)
    #: f38-b W13 (I5): ``durable.seq`` of the last boundary processed; an exact
    #: duplicate boundary frame (same seq) is de-duped to a single advance.
    last_boundary_seq: Optional[int] = None
    #: W87: turn-start fixed points (append-only). Dedupe by message_id (idempotent
    #: prompt retry) and by durable.seq (exact duplicate frame). ``turn_start_counter``
    #: is the number of distinct turn starts observed for this session.
    seen_turn_starts: set[str] = field(default_factory=set)
    last_turn_start_seq: Optional[int] = None
    turn_start_counter: int = 0
    #: per-session S3 RNG (created lazily from the producer seed; reproducible).
    rng: Any = None
    # ---- f38-b W75 signal-layer-v2 live learning (arm=F1 + --f1-v2) ----
    v2_acc: Any = None
    v2_last_features: Any = None
    v2_interval_kept: int = 0
    v2_last_tool: Optional[str] = None
    v2_last_deny_tool: Optional[str] = None
    #: f38-b W84: built-in signal audit (A2) + monotonic signal sequence.
    v2_signal_audit: Any = None
    v2_signal_seq: int = 0
    v2_signal_gap_alerted: bool = False


class _ReadFailure(RuntimeError):
    pass


class CheckpointProducer:
    """把桥事件流消费成真实 CUI checkpoint（纯逻辑；发布时才建 runtime）。

    参数
    ----
    workspace: 工作区绝对路径（变更集只收其内部路径）。
    data_dir: CUI 数据目录（与桥读面一致，产出 ``checkpoints.jsonl``）。
    bridge_url: 事件源地址（仅记录 / 供入口使用；本类不主动连接）。
    on_event: 可选回调，发布成功 / 跳过 / 失败时收到结构化 dict。
    runtime_factory: 可注入（测试用），默认 ``create_runtime``。
    normalizer: 可注入的事件归一器（测试红先证用），默认 ``normalize_event``。
    baseline_prefixes: 启动时将工作区内这些相对前缀纳入 before-image 基线快照。
        prokaryon 的 ``tool.call`` 在执行后追加，磁盘读到的已是 after image；该基线
        用于首次变更时重建 before（前缀内不存在 → 视为新建）。为空则不建立基线，
        首次 prokaryon 变更只能降级 ``pre_image_unavailable``（诚实）。
    sleep: 可注入的退避等待（测试用）。
    clock: 可注入时钟（测试用）。
    strategy_enabled / arm / k / b_bytes / budget_tier / seed:
        f38-b 稀疏策略接线（默认**全关** ⇒ 完全 S0 idle-only，零行为变化）。
        ``strategy_enabled=False`` 或 ``arm="S0"`` 时仅 idle 打点。开启后：
        - ``arm="S2"``：确定性 per-step（每 ``k`` tool event / 每 ``b_bytes``
          bytes 发布一个 step checkpoint；纯函数，同输入同决策序列）；
        - ``arm="S3"``：同密度随机（每决策点 Bernoulli ``p=1/k``），每个决策点
          记录真实采样概率 ``propensity``（INV-P4）。
        ``arm="S1"``（五时点 producer 未接 T7）被拒绝并标 ``BLOCKED``；
        ``arm="S4"/"S5"``（``estimate_q`` 无消费者）被拒绝并标 ``UNDECIDABLE``。
    """

    def __init__(
        self,
        workspace: str,
        data_dir: str,
        *,
        bridge_url: Optional[str] = None,
        on_event: Optional[Callable[[dict], None]] = None,
        runtime_factory: Optional[Callable[..., Any]] = None,
        normalizer: Optional[Callable[[Mapping[str, Any]], dict]] = None,
        baseline_prefixes: Optional[list[str]] = None,
        max_attempts: int = 5,
        retry_base_s: float = 0.15,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
        strategy_enabled: bool = False,
        arm: str = strategy_arms.ARM_S0,
        k: int = 0,
        b_bytes: int = 0,
        budget_tier: float = 0.0,
        seed: int = 0,
        f1_policy: Any = None,
        f1_snapshot_path: Optional[str] = None,
        f1_policy_factory: Optional[Callable[[], Any]] = None,
        f1_v2: bool = False,
        live_learning: bool = True,
        f1_arch: str = "b3",
    ) -> None:
        self.workspace = os.path.abspath(workspace)
        self.data_dir = os.path.abspath(data_dir)
        self.bridge_url = bridge_url
        self._on_event = on_event
        self._runtime_factory = runtime_factory
        self._normalize = normalizer or normalize_event
        self._max_attempts = max(1, int(max_attempts))
        self._retry_base_s = max(0.0, float(retry_base_s))
        self._sleep = sleep
        self._clock = clock
        # W76: one-key kill switch. ``EUREKA_F1_DISABLE`` truthy forces S0 idle
        # (byte-for-byte) regardless of the requested arm; a warning is recorded
        # (never silent) after history is initialised below.
        from .f1_strategy import f1_disabled as _f1_disabled

        self._f1_disabled = bool(_f1_disabled())
        effective_enabled = False if self._f1_disabled else strategy_enabled
        effective_arm = strategy_arms.ARM_S0 if self._f1_disabled else arm
        # f38-b strategy wiring: validate up-front (blocked arms raise here, with
        # an actionable reason) so a bad config never silently runs as S0.
        self._arm_config = strategy_arms.validate_config(
            enabled=effective_enabled,
            arm=effective_arm,
            k=k,
            b_bytes=b_bytes,
            budget_tier=budget_tier,
            seed=seed,
        )
        self._arm = self._arm_config.arm
        self._strategy_enabled = self._arm_config.enabled
        self._k = self._arm_config.k
        self._b_bytes = self._arm_config.b_bytes
        self._budget_tier = self._arm_config.budget_tier
        self._seed = self._arm_config.seed
        self._strategy_active = strategy_arms.is_strategy_active(self._arm_config)
        self._sessions: dict[str, _SessionBuffer] = {}
        self._source_seq = 0
        self._published: list[PublishResult] = []
        self._dropped: list[dict] = []
        self._history: list[dict] = []
        if self._f1_disabled:
            self._note("f1_disabled_by_env", {"env": "EUREKA_F1_DISABLE", "fallback": "S0"})
        self._turn_floor = self._read_turn_floor()
        self._baseline_prefixes = [
            self._norm_prefix(item) for item in (baseline_prefixes or []) if self._norm_prefix(item)
        ]
        self._baseline: dict[str, Optional[bytes]] = {}
        self._path_after: dict[str, Optional[bytes]] = {}
        self._snapshot_baseline()
        # f38-b W64 F1 arm: fail-closed activation.  If arm=F1 but the policy
        # cannot be loaded, degrade to S0 (idle, byte-for-byte) and record a
        # warning — never fabricate a decision.
        self._f1_arm: Any = None
        #: f38-b W75/W76/W81: signal-layer-v2 flag + live-learning hand-off.
        #: Explicit ``F1-v2`` / ``F1-v1`` arm selectors win; legacy ``F1`` defers to
        #: the ``f1_v2`` flag (default false = v1).
        if self._arm == strategy_arms.ARM_F1_V2:
            self._f1_v2 = True
        elif self._arm == strategy_arms.ARM_F1_V1:
            self._f1_v2 = False
        else:
            self._f1_v2 = bool(f1_v2)
        self._live_learning = bool(live_learning)
        # W81: live-learner architecture ("b4" independent process / "b3" thread /
        # "inline" synchronous).  Explicit arg > EUREKA_F1_ARCH > library default b3
        # (the product entry / start_dev set "b4").  Unknown values warn and use b3.
        from .f1_strategy import F1_ARCHES, resolve_f1_arch as _resolve_arch

        requested_arch = _resolve_arch(f1_arch, default="b3")
        if requested_arch not in F1_ARCHES:
            self._note(
                "f1_arch_unknown",
                {"requested": requested_arch, "fallback": "b3"},
            )
            requested_arch = "b3"
        self._f1_arch = requested_arch
        self._f1_learner: Any = None
        self._b4_failclosed_noted = False
        #: W85 / GN-004 H1: one-shot upgrade signal when a dead learner's q is
        #: older than STALE_MAX (we downgrade to S0 rather than serve frozen q).
        self._b4_stale_noted = False
        #: W85 / GN-004 H2: one-shot record when a bad learner checkpoint was
        #: quarantined and the learner cold-started from the S0 baseline.
        self._b4_quarantine_noted = False
        if self._arm in strategy_arms.F1_ARMS and self._strategy_active:
            self._activate_f1(f1_policy, f1_snapshot_path, f1_policy_factory)
            if self._f1_v2 and self._f1_arm is not None and self._live_learning:
                self._start_learner()
                # b4 requires a v2 policy snapshot for the child; if b4 could not
                # start it has already degraded to b3 inside ``_start_learner``.
                if self._f1_arch == "b4" and self._f1_learner is None:
                    self._f1_arch = "b3"
        if self._arm_config.tier_clamped:
            # clamp + warn, never silently over-emit (WIRING_PLAN §2.2 / INV-B1).
            self._note(
                "budget_tier_clamped",
                {
                    "requested": float(budget_tier),
                    "applied": self._budget_tier,
                    "rho_max": strategy_arms.RHO_MAX,
                },
            )

    # ------------------------------------------------------------ 只读状态
    @property
    def published(self) -> list[PublishResult]:
        return list(self._published)

    @property
    def dropped(self) -> list[dict]:
        return [dict(item) for item in self._dropped]

    @property
    def history(self) -> list[dict]:
        return [dict(item) for item in self._history]

    @property
    def turn_starts(self) -> list[dict]:
        """W87: the append-only turn-start fixed points (one per distinct prompt)."""

        return [dict(item) for item in self._history if item.get("kind") == "turn_start"]

    def snapshot(self) -> dict:
        turn_starts = self.turn_starts
        return {
            "workspace": self.workspace,
            "data_dir": self.data_dir,
            "bridge_url": self.bridge_url,
            "source_seq": self._source_seq,
            "baseline_prefixes": list(self._baseline_prefixes),
            "baseline_files": len(self._baseline),
            "published": [item.to_dict() for item in self._published],
            "dropped": [dict(item) for item in self._dropped],
            "history": [dict(item) for item in self._history],
            "turn_starts": turn_starts,
            "turn_start_count": len(turn_starts),
            "arm": self._arm_config.to_dict(),
            "f1_v2": self._f1_v2,
            "f1_arch": self._f1_arch,
            "f1_learner": self.f1_learner_stats(),
            "sessions": {
                sid: {
                    "turn_counter": buf.turn_counter,
                    "pending_changes": sorted(buf.changes),
                    "bash_seen": buf.bash_seen,
                    "degraded": sorted(buf.degraded),
                    "carried": sorted(buf.carried),
                    "skipped_windows": buf.skipped_windows,
                    "step_counter": buf.step_counter,
                    "tool_events_since_cp": buf.tool_events_since_cp,
                    "bytes_since_cp": buf.bytes_since_cp,
                    "turn_start_count": buf.turn_start_counter,
                    "v2_signal_audit": (
                        buf.v2_signal_audit.snapshot()
                        if buf.v2_signal_audit is not None
                        else None
                    ),
                }
                for sid, buf in self._sessions.items()
            },
        }

    def status_payload(self) -> dict:
        """W99: small, bounded live-status payload for the ops heartbeat file.

        The long-running producer is normally reaped by the stack's own PID tree,
        so the exit report may never be written.  This payload is dumped
        periodically by the entry point (``f1_status.json``) so operators can see
        arm / disabled / learner health / recent alert kinds without waiting for
        exit.  It deliberately excludes the full history / published rows.
        """

        warn_prefixes = (
            "f1_",
            "verify_",
            "baseline_",
            "budget_",
            "malformed",
            "attestation_",
        )
        recent = [
            {"kind": entry.get("kind"), "ts": entry.get("ts")}
            for entry in self._history
            if str(entry.get("kind", "")).startswith(warn_prefixes)
        ][-50:]
        return {
            "v": "eureka.cui.f1.status/1",
            "ts": self._clock(),
            "arm": self._arm,
            "strategy_active": bool(self._strategy_active),
            "f1_v2": bool(self._f1_v2),
            "f1_arch": self._f1_arch,
            "disabled": bool(self._f1_disabled),
            "f1_learner": self.f1_learner_stats(),
            "published_count": len(self._published),
            "turn_start_count": len(self.turn_starts),
            "recent_alerts": recent,
        }

    # --------------------------------------------------------- F1 arm 激活
    def _activate_f1(
        self,
        policy_obj: Any,
        snapshot_path: Optional[str],
        policy_factory: Optional[Callable[[], Any]],
    ) -> None:
        """Load/attach the F1 policy; on any failure fall back to S0 (fail-closed)."""

        from .f1_strategy import (
            F1Arm,
            F1Unavailable,
            default_v2_snapshot_path,
            load_f1_policy,
        )

        try:
            if policy_obj is not None:
                arm = policy_obj if isinstance(policy_obj, F1Arm) else F1Arm(policy_obj)
            elif snapshot_path:
                arm = load_f1_policy(
                    snapshot_path,
                    policy_factory=policy_factory,
                    use_v2=self._f1_v2,
                )
            elif self._f1_v2:
                # W76 default-on: F1-v2 resolves the committed cold-start snapshot.
                # If it is missing/corrupt (or a version mismatch) load raises
                # F1Unavailable → fail-closed to S0 with a warning (never silent).
                default_path = default_v2_snapshot_path()
                arm = load_f1_policy(
                    default_path,
                    policy_factory=policy_factory,
                    use_v2=True,
                )
            else:
                raise F1Unavailable(
                    "arm=F1 requires f1_policy or --f1-snapshot (no policy to run)"
                )
        except Exception as exc:  # noqa: BLE001 — fail-closed to S0
            self._note(
                "f1_load_failed",
                {"detail": "%s: %s" % (type(exc).__name__, exc), "fallback": "S0"},
            )
            self._arm_config = strategy_arms.validate_config(
                enabled=False, arm=strategy_arms.ARM_S0
            )
            self._arm = strategy_arms.ARM_S0
            self._strategy_enabled = False
            self._strategy_active = False
            self._f1_arm = None
            return
        self._f1_arm = arm
        self._note(
            "f1_loaded",
            {"version": getattr(arm, "VERSION", None), "v2": self._f1_v2},
        )

    # ------------------------------------------- f38-b W75 v2 live learning
    def _start_learner(self) -> None:
        """Start the v2 live learner according to ``self._f1_arch``.

        * ``b4`` (product default): spawn an independent learner process and
          replace the decision arm with a q-snapshot view (see b4/).
        * ``b3`` (legacy): in-process SPSC ring + event-driven thread.
        * ``inline``: no learner; observations are applied synchronously.
        """

        if self._f1_arch == "inline":
            self._note("f1_learner_arch", {"arch": "inline"})
            return
        if self._f1_arch == "b4":
            try:
                from .f1.concurrency.b4 import B4PolicyView, ProcessLearner
                from .f1_strategy import F1Arm

                snapshot = dict(self._f1_arm.snapshot())
                out_path = os.path.join(self.data_dir, "b4_learner_snapshot.json")
                learner = ProcessLearner(snapshot, snapshot_out_path=out_path)
                self._f1_learner = learner
                self._f1_arm = F1Arm(B4PolicyView(learner))
                self._note(
                    "f1_learner_started",
                    {"arch": "b4", **learner.stats()},
                )
                return
            except Exception as exc:  # noqa: BLE001 — fall back to b3, never crash
                self._note(
                    "f1_b4_start_failed",
                    {
                        "detail": "%s: %s" % (type(exc).__name__, exc),
                        "fallback": "b3",
                    },
                )
                self._f1_arch = "b3"
        from .f1.live_learning import LiveLearner

        self._f1_learner = LiveLearner(self._f1_arm)
        self._f1_learner.start()
        self._note("f1_learner_started", {"arch": "b3", **self._f1_learner.stats()})

    def _submit_observation(self, features: Any, hit: bool) -> None:
        """Route one (features, hit) observation to the configured learner."""

        if features is None or self._f1_arm is None:
            return
        try:
            if self._f1_arch == "inline":
                self._f1_arm.observe(features, bool(hit))
            elif self._f1_learner is not None:
                self._f1_learner.submit(features, bool(hit))
        except Exception as exc:  # noqa: BLE001 — a bad observation must not kill the run
            self._note(
                "f1_observe_failed",
                {"arch": self._f1_arch, "detail": "%s: %s" % (type(exc).__name__, exc)},
            )

    def _f1_learner_available(self) -> bool:
        """B4 fail-closed gate: no usable snapshot + dead child -> decision stops.

        Returns ``True`` for b3/inline (their learner is in-process / synchronous).
        """

        if self._f1_arch != "b4" or self._f1_learner is None:
            return True
        try:
            ready = bool(self._f1_learner.is_ready())
        except Exception as exc:  # noqa: BLE001
            ready = False
            self._note(
                "f1_b4_health_failed",
                {"detail": "%s: %s" % (type(exc).__name__, exc)},
            )
        # W85 / GN-004 H1: a dead learner serving q older than STALE_MAX must not
        # silently continue.  Emit a one-shot `f1_stale_q` upgrade signal and force
        # S0 (never serve the frozen q past the bound).
        stale = False
        try:
            is_stale_fn = getattr(self._f1_learner, "is_stale", None)
            if callable(is_stale_fn):
                stale = bool(is_stale_fn())
        except Exception as exc:  # noqa: BLE001 — stale probe must not kill the run
            stale = False
            self._note(
                "f1_b4_stale_check_failed",
                {"detail": "%s: %s" % (type(exc).__name__, exc)},
            )
        if stale:
            ready = False
            if not self._b4_stale_noted:
                self._b4_stale_noted = True
                self._note(
                    "f1_stale_q",
                    {
                        "reason": "learner dead and q older than STALE_MAX",
                        "fallback": "S0",
                        "health": self.f1_learner_stats(),
                    },
                )
        # W85 / GN-004 H2: surface a quarantined checkpoint once (observable, not
        # silent); the learner has already cold-started from the S0 baseline.
        try:
            if (
                getattr(self._f1_learner, "checkpoint_quarantined", False)
                and not self._b4_quarantine_noted
            ):
                self._b4_quarantine_noted = True
                self._note(
                    "f1_b4_snapshot_quarantined",
                    {
                        "reason": getattr(self._f1_learner, "checkpoint_quarantine_reason", None),
                        "bad_path": getattr(self._f1_learner, "checkpoint_bad_path", None),
                        "fallback": "S0-baseline cold start",
                    },
                )
        except Exception:  # noqa: BLE001 — observation only
            pass
        if not ready and not self._b4_failclosed_noted:
            self._b4_failclosed_noted = True
            self._note(
                "f1_b4_failclosed",
                {
                    "reason": "learner process unavailable and no learner snapshot",
                    "fallback": "S0",
                    "health": self.f1_learner_stats(),
                },
            )
        return ready

    def close_learner(self, timeout: float = 5.0) -> Optional[dict]:
        """Stop the live learner (drain + final snapshot); safe to call twice."""

        if self._f1_learner is None:
            return None
        stats = self._f1_learner.close(timeout=timeout)
        self._note("f1_learner_closed", stats)
        return stats

    def f1_learner_stats(self) -> Optional[dict]:
        return self._f1_learner.stats() if self._f1_learner is not None else None

    def f1_live_snapshot(self) -> Optional[dict]:
        if self._f1_arm is None:
            return None
        try:
            return dict(self._f1_arm.snapshot())
        except Exception:  # noqa: BLE001
            return None

    def _ensure_v2(self, buf: _SessionBuffer) -> None:
        if buf.v2_acc is None:
            from .f1.features_v2 import FeatureAccumulatorV2

            buf.v2_acc = FeatureAccumulatorV2()

    def _v2_observe_tool(
        self, buf: _SessionBuffer, event: Mapping[str, Any], tool: str, status: str
    ) -> None:
        """Feed one completed/errored tool event to the v2 feature accumulator.

        S2 = command exited non-zero; S6 = non-Geass ``public/`` deny; dur_anom =
        tool duration over the live floor (3000 ms; the offline p95 prescan is not
        available online — documented proxy); deny_retry = same-tool retry right
        after an S6 deny.  S3/S4/S5 are v2-forbidden and never used here.
        """

        if not (self._arm in strategy_arms.F1_ARMS and self._f1_v2 and self._f1_arm is not None):
            return
        if status not in ("completed", "error"):
            return
        self._ensure_v2(buf)
        exit_code = event.get("exit_code")
        try:
            exit_nonzero = exit_code is not None and int(exit_code) != 0
        except (TypeError, ValueError):
            exit_nonzero = False
        try:
            duration_ms = int(event.get("duration_ms") or 0)
        except (TypeError, ValueError):
            duration_ms = 0
        err_text = str(event.get("error_text") or "").lower()
        # W84/W92: structured permission fields first (decision/resource/target,
        # prokaryon error_code, and the target recovered from the preceding
        # tool.call — prokaryon tool.result does not carry the input), text
        # fallback retained so existing streams keep working.
        call_id = str(event.get("call_id") or "")
        fallback_target = None
        call_state = buf.calls.get(call_id) if call_id else None
        if call_state is not None:
            fallback_target = _event_target_path({"input": call_state.input_map}) or call_state.path
        if fallback_target is None:
            fallback_target = _event_target_path(event)
        facts = deny_facts(event, status, err_text, fallback_target=fallback_target)
        public_deny = bool(facts["is_public_deny"])
        deny_detector = str(facts["detector"])
        kept_fail = bool(exit_nonzero or public_deny)
        dur_anom = bool(duration_ms >= 3000)  # live floor (offline p95 unavailable)
        deny_retry = bool(
            buf.v2_last_deny_tool is not None
            and tool == buf.v2_last_deny_tool
            and not public_deny
        )
        # W84 A2: built-in audit — count error frames that require a signal and
        # compare against S2/S6 signals actually emitted below.
        if buf.v2_signal_audit is None:
            from .f1.signal_audit import SignalAudit

            buf.v2_signal_audit = SignalAudit()
        error_frame = bool(exit_nonzero or public_deny)
        if error_frame:
            buf.v2_signal_audit.observe_error_frame()
        try:
            buf.v2_acc.observe_part(
                "tool",
                tool,
                kept_fail=kept_fail,
                dur_anom=dur_anom,
                deny_retry=deny_retry,
            )
        except Exception as exc:  # noqa: BLE001 — never kill the run on a bad feature
            self._note(
                "f1_v2_feature_failed",
                {"session_id": buf.session_id, "detail": "%s: %s" % (type(exc).__name__, exc)},
            )
            return
        if kept_fail:
            buf.v2_interval_kept += 1
        for sig, flag in (
            ("S2_exit_nonzero", exit_nonzero),
            ("S6_public_deny", public_deny),
            ("dur_anom", dur_anom),
            ("deny_retry", deny_retry),
        ):
            if flag:
                buf.v2_signal_seq += 1
                seq = buf.v2_signal_seq
                signal_id = "%s:%d" % (buf.session_id, seq)
                detail = {
                    "session_id": buf.session_id,
                    "signal_type": sig,
                    "signal_id": signal_id,
                    "seq": seq,
                    "tool": tool,
                    "exit": exit_code,
                    "duration_ms": duration_ms,
                }
                if sig == "S6_public_deny":
                    detail["detector"] = deny_detector or "text"
                    detail["detector_basis"] = facts.get("detector_basis") or ""
                    detail["decision"] = facts.get("decision")
                    detail["resource"] = facts.get("resource")
                    detail["target"] = facts.get("target")
                    detail["target_path"] = facts.get("target_path")
                    detail["error_code"] = facts.get("error_code")
                self._note("f1_v2_signal", detail)
                buf.v2_signal_audit.record(sig, seq=seq, signal_id=signal_id)
        # Suppression alert (internal accounting): emitted only when the audit
        # sees fewer error signals than error frames, or a sequence defect.
        audit = buf.v2_signal_audit
        if not audit.clean() and not buf.v2_signal_gap_alerted:
            buf.v2_signal_gap_alerted = True
            self._note(
                "f1_v2_signal_gap",
                {"session_id": buf.session_id, "audit": audit.snapshot()},
            )
        elif audit.clean():
            buf.v2_signal_gap_alerted = False
        buf.v2_last_deny_tool = tool if public_deny else None
        buf.v2_last_tool = tool

    # ------------------------------------------------------------- 事件入口
    def feed_line(self, line: str) -> Optional[PublishResult]:
        """消费一行 SSE 文本（``data: {...}`` / 空行 / 注释 / 裸 JSON）。"""

        text = (line or "").strip()
        if not text or text.startswith(":") or text.startswith("event:") or text.startswith("id:"):
            return None
        if text.startswith("data:"):
            text = text[len("data:"):].strip()
        if not text:
            return None
        try:
            raw = json.loads(text)
        except (TypeError, ValueError):
            self._note("malformed_frame", {"head": text[:160]})
            return None
        return self.feed(raw)

    def feed(self, raw: Any) -> Optional[PublishResult]:
        """消费一条事件（dict / JSON 字符串）；返回本次触发的发布结果（若有）。"""

        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except (TypeError, ValueError):
                self._note("malformed_frame", {"head": raw[:160]})
                return None
        if not isinstance(raw, Mapping):
            self._note("non_mapping_frame", {"type": type(raw).__name__})
            return None
        event = self._normalize(raw)
        session_id = event.get("session_id")
        if not session_id:
            return None
        buf = self._session(str(session_id))
        self._observe_durable_seq(buf, event.get("durable_seq"))
        kind = event.get("kind")
        if kind == "turn_start":
            return self._observe_turn_start(buf, event)
        if kind == "idle":
            # W13 (I5): de-dupe exact-duplicate boundary frames by durable.seq so a
            # repeated idle/terminal of the same turn advances at most once.
            key = event.get("durable_seq")
            if key is not None:
                try:
                    key = int(key)
                except (TypeError, ValueError):
                    key = None
            if key is not None and buf.last_boundary_seq is not None and key == buf.last_boundary_seq:
                return None
            if key is not None:
                buf.last_boundary_seq = key
            # W75 v2: at the turn/window close, label the last pending step with
            # "did a Tier-1 signal arrive in its interval?" then reset (past-only).
            if (
                self._f1_v2
                and self._live_learning
                and (self._f1_learner is not None or self._f1_arch == "inline")
                and buf.v2_last_features is not None
            ):
                self._submit_observation(
                    buf.v2_last_features, buf.v2_interval_kept > 0
                )
            buf.v2_last_features = None
            buf.v2_interval_kept = 0
            return self._finalize(buf, reason="session.idle", trigger_kind="turn")
        if kind == "tool":
            return self._observe_tool(buf, event)
        return None

    def mark_disconnected(self, reason: str = "disconnect") -> list[PublishResult]:
        """事件源断连：把各会话 pending 窗口以**至少 partial** 发布（绝不 complete）。"""

        results: list[PublishResult] = []
        for buf in sorted(self._sessions.values(), key=lambda item: item.session_id):
            if not buf.changes:
                continue
            buf.degraded.add("disconnected:%s" % reason)
            result = self._finalize(buf, reason="disconnect:%s" % reason)
            if result is not None:
                results.append(result)
        return results

    def close(self) -> None:
        """只清除会话缓冲（不隐式发布；断连语义走 ``mark_disconnected``）。"""

        self._sessions.clear()

    # --------------------------------------------------------- 事件细节处理
    def _session(self, session_id: str) -> _SessionBuffer:
        buf = self._sessions.get(session_id)
        if buf is None:
            buf = _SessionBuffer(session_id=session_id)
            buf.turn_counter = int(self._turn_floor.get(session_id, 0))
            self._sessions[session_id] = buf
        return buf

    def _observe_durable_seq(self, buf: _SessionBuffer, seq: Optional[int]) -> None:
        if seq is None:
            return
        seq = int(seq)
        if buf.last_durable_seq is None:
            buf.last_durable_seq = seq
            return
        if seq <= buf.last_durable_seq:
            if seq < buf.last_durable_seq:
                buf.degraded.add("seq_regression")
            return
        if seq > buf.last_durable_seq + 1:
            buf.degraded.add("seq_gap:%d->%d" % (buf.last_durable_seq, seq))
        buf.last_durable_seq = seq

    def _observe_turn_start(
        self, buf: _SessionBuffer, event: Mapping[str, Any]
    ) -> None:
        """Record one human-initiated turn-start fixed point (append-only).

        W87: ``message.user`` is written by the kernel at prompt admission, before
        the turn's worker starts, so this marker is pre-action (``pre_exec=True``).
        It is **not** a checkpoint (no file change) and never advances the window
        counter. Dedupe by ``message_id`` (idempotent prompt retry) and by exact
        ``durable.seq`` (repeated frame of the same turn) so each real prompt gets
        exactly one marker — no duplicate, no gap.
        """

        mid = event.get("message_id")
        mid = str(mid) if mid else None
        seq = event.get("durable_seq")
        try:
            seq_int = int(seq) if seq is not None else None
        except (TypeError, ValueError):
            seq_int = None
        if (
            seq_int is not None
            and buf.last_turn_start_seq is not None
            and seq_int == buf.last_turn_start_seq
        ):
            return None
        key = ("mid:%s" % mid) if mid else ("seq:%s" % seq_int)
        if key in buf.seen_turn_starts:
            return None
        buf.seen_turn_starts.add(key)
        if seq_int is not None:
            buf.last_turn_start_seq = seq_int
        buf.turn_start_counter = int(buf.turn_start_counter) + 1
        self._record(
            {
                "kind": "turn_start",
                "session_id": buf.session_id,
                "decision_rule": strategy_arms.DECISION_RULE_TURN_START,
                "turn_start_index": int(buf.turn_start_counter),
                "message_id": mid,
                "durable_seq": seq_int,
                "role": event.get("turn_role") or "user",
                "pre_exec": True,
                "admitted_at_ms": event.get("admitted_at_ms"),
            }
        )
        return None

    def _observe_tool(
        self, buf: _SessionBuffer, event: Mapping[str, Any]
    ) -> Optional[PublishResult]:
        # W13 (I2/I5): a turn is (re)armed ONLY by a NEW tool_call — a pre-exec
        # (pending/running) frame, or an unseen call_id. A tool.result of an
        # already-seen call (stray / late completion) must NOT re-arm the turn, or
        # two boundaries of the SAME turn double-advance window_index -> {1,3,5}.
        tool = str(event.get("tool") or "")
        status = str(event.get("status") or "")
        # W75 v2: feed every completed/errored tool (bash/read/write) to the v2
        # signal accumulator BEFORE the write-only early returns below.
        self._v2_observe_tool(buf, event, tool, status)
        real_call_id = str(event.get("call_id") or "")
        new_call = status in ("pending", "running")
        if real_call_id and real_call_id not in buf.seen_call_ids:
            new_call = True
        if real_call_id and real_call_id in buf.seen_call_ids and status in ("completed", "error"):
            new_call = False
        if new_call:
            buf.turn_had_activity = True
        if real_call_id:
            buf.seen_call_ids.add(real_call_id)
        call_id = real_call_id or "call:%s" % id(event)
        input_map = _as_mapping(event.get("input")) or {}

        if tool in BASH_TOOLS:
            if status in ("pending", "running", "completed", "error"):
                buf.bash_seen = True
            return None

        if tool not in KNOWN_WRITE_TOOLS:
            if tool in UNMODELED_WRITE_TOOLS:
                buf.degraded.add("unmodeled_write_tool:%s" % tool)
            return None

        call = buf.calls.get(call_id)
        if call is None:
            call = _CallState(tool=tool, input_map=dict(input_map))
            buf.calls[call_id] = call
        # OpenCode tool parts arrive as `pending` with an **empty** input first,
        # then `running`/`completed` carry the real input. Re-capture the path
        # when usable input arrives after the first (path-less) frame; otherwise
        # the whole turn is wrongly skipped as `path_out_of_workspace`.
        has_path = bool(
            input_map.get("filePath") or input_map.get("file_path") or input_map.get("path")
        )
        if not call.captured or (call.path is None and has_path):
            if input_map:
                call.input_map.update(input_map)
            call.path, call.before, call.before_known = self._capture_before(
                buf,
                tool,
                call.input_map,
                # 只信归一器标注的执行前语义；prokaryon tool.call 虽 status=pending，
                # 但事件在工具执行后追加，不能据此读盘当 before（会读成 after）。
                pre_exec=bool(event.get("pre_exec")),
            )
            call.captured = True
            if call.path is not None:
                buf.degraded.discard("path_missing:%s" % tool)

        if status in ("pending", "running"):
            buf.pending_turn = True
            return None

        path = call.path
        if path is None:
            buf.degraded.add("path_out_of_workspace:%s" % tool)
            return None
        if not call.before_known:
            buf.degraded.add("pre_image_unavailable:%s" % tool)
            return None

        # prokaryon 的 tool.result 不带 arguments；写入内容/编辑串来自同 call_id 的
        # tool.call（opencode 完成帧则来自自身 input）。事件 input 覆盖 call input。
        effective_input = dict(call.input_map)
        effective_input.update(input_map)

        if status == "error":
            self._register_after_error(buf, call, path)
            return None
        if status != "completed":
            return None

        added_bytes = self._register_completed(buf, call, path, tool, effective_input)
        return self._maybe_step_emit(buf, added_bytes)

    def _maybe_step_emit(
        self, buf: _SessionBuffer, added_bytes: Optional[int]
    ) -> Optional[PublishResult]:
        """S2/S3 per-step budget: accumulate one completed reversible write.

        Returns a :class:`PublishResult` only when a step checkpoint is emitted;
        for S0 (strategy off) this is always ``None`` so the S0 idle-only path is
        byte-for-byte unchanged.
        """

        if added_bytes is None:
            return None
        if not self._strategy_active:
            return None
        buf.tool_events_since_cp += 1
        buf.bytes_since_cp += max(0, int(added_bytes))

        if self._arm in strategy_arms.F1_ARMS:
            if self._f1_arm is None:
                return None
            # W81: b4 fail-closed — a dead learner with no published snapshot must
            # not fabricate decisions (stay S0: no extra step points).
            if not self._f1_learner_available():
                return None
            if buf.rng is None:
                buf.rng = strategy_arms.session_rng(self._seed, buf.session_id)
            if self._f1_v2:
                self._ensure_v2(buf)
                features = buf.v2_acc.features()
                # W75: hand the *previous* step's features + its interval label to
                # the live learner (lag-1 causal label; strictly past events).
                if self._live_learning and (
                    self._f1_learner is not None or self._f1_arch == "inline"
                ):
                    if buf.v2_last_features is not None:
                        self._submit_observation(
                            buf.v2_last_features, buf.v2_interval_kept > 0
                        )
                        buf.v2_interval_kept = 0
                buf.v2_last_features = features
            else:
                features = self._f1_features(buf, added_bytes)
            try:
                decision = strategy_arms.decide_f1(
                    policy=self._f1_arm, features=features, rng=buf.rng
                )
            except Exception as exc:  # noqa: BLE001 — a bad step must not kill the run
                self._note(
                    "f1_decision_failed",
                    {
                        "session_id": buf.session_id,
                        "detail": "%s: %s" % (type(exc).__name__, exc),
                    },
                )
                return None
            # INV-P4 analogue: record the real per-step probability at *every*
            # decision point (emitted or not); never fabricated.
            self._record(
                {
                    "kind": "f1_decision",
                    "session_id": buf.session_id,
                    "tool_events": buf.tool_events_since_cp,
                    "sampled": bool(decision.emit),
                    "propensity": decision.propensity,
                    "arm_id": self._arm,
                    "decision_rule": decision.decision_rule,
                    "seed": self._seed,
                    "p_calls": int(getattr(self._f1_arm, "p_calls", 0)),
                }
            )
            if not decision.emit:
                return None
            return self._finalize(
                buf,
                reason="step:f1",
                trigger_kind="step",
                decision_rule=decision.decision_rule,
                propensity=decision.propensity,
            )

        if self._arm == strategy_arms.ARM_S2:
            decision = strategy_arms.decide_s2(
                events_since=buf.tool_events_since_cp,
                bytes_since=buf.bytes_since_cp,
                k=self._k,
                b_bytes=self._b_bytes,
            )
            if not decision.emit:
                return None
            return self._finalize(
                buf,
                reason="step:s2",
                trigger_kind="step",
                decision_rule=decision.decision_rule,
                propensity=None,
            )

        if self._arm == strategy_arms.ARM_S3:
            if buf.rng is None:
                buf.rng = strategy_arms.session_rng(self._seed, buf.session_id)
            decision = strategy_arms.decide_s3(rng=buf.rng, k=self._k)
            # INV-P4: record propensity at *every* decision point (never faked).
            self._record(
                {
                    "kind": "s3_decision",
                    "session_id": buf.session_id,
                    "tool_events": buf.tool_events_since_cp,
                    "sampled": bool(decision.emit),
                    "propensity": decision.propensity,
                    "arm_id": strategy_arms.ARM_S3,
                    "decision_rule": decision.decision_rule,
                    "seed": self._seed,
                }
            )
            if not decision.emit:
                return None
            return self._finalize(
                buf,
                reason="step:s3",
                trigger_kind="step",
                decision_rule=decision.decision_rule,
                propensity=decision.propensity,
            )

        return None

    @staticmethod
    def _f1_features(buf: _SessionBuffer, added_bytes: Optional[int]) -> dict:
        """O(1) t-visible feature vector — scalars only, no future/signal leakage."""

        return {
            "tool_events_since_cp": int(buf.tool_events_since_cp),
            "bytes_since_cp": int(buf.bytes_since_cp),
            "step_counter": int(buf.step_counter),
            "turn_counter": int(buf.turn_counter),
            "added_bytes": int(max(0, added_bytes if added_bytes is not None else 0)),
        }

    def _capture_before(
        self,
        buf: _SessionBuffer,
        tool: str,
        input_map: Mapping[str, Any],
        *,
        pre_exec: bool,
    ) -> tuple[Optional[str], Optional[bytes], bool]:
        """解析 before image。

        ``pre_exec=True``（opencode pending/running）：执行前帧，直接读盘即可。
        ``pre_exec=False``（prokaryon tool.call 已执行完）：磁盘上是 after，必须重建：

        - ``edit``：由磁盘 after 反向应用 (new → old) 得到确定性的 before；
        - 其余（``write`` 等）：用「上一窗口 after」；首次变更用「启动基线快照」；
          前缀内确认不存在 → 视为新建（before=None）。
        - 三者皆不可得 → 降级 ``pre_image_unavailable``（不伪 complete）。
        """

        raw_path = input_map.get("filePath") or input_map.get("file_path") or input_map.get("path")
        if not raw_path:
            buf.degraded.add("path_missing:%s" % tool)
            return None, None, False
        path = self._workspace_rel(raw_path)
        if path is None:
            buf.degraded.add("scope_breach:%s" % tool)
            return None, None, False

        if pre_exec:
            try:
                before = self._read_disk(path)
            except _ReadFailure:
                buf.degraded.add("pre_image_read_failed:%s" % tool)
                return path, None, False
            # OpenCode emits the tool part `running` only *after* the write may
            # already be on disk, so a naive disk read can return the after image.
            # For a `write` whose disk content equals the declared content, use
            # the startup baseline to recover the true before image: a path
            # covered by a baseline prefix but absent from the baseline snapshot
            # (and not already rewritten in this process) is a brand-new file
            # (before = absent), not a no-op.
            if tool == "write" and before is not None and path not in self._path_after:
                declared = input_map.get("content")
                if (
                    isinstance(declared, str)
                    and before == declared.encode("utf-8")
                    and self._baseline_covered(path)
                    and path not in self._baseline
                ):
                    before = None
            self._path_after[path] = before
            buf.pending_turn = True
            return path, before, True

        # ---- prokaryon：tool.call 已在执行后追加（磁盘 = after image） ----
        if tool == "edit":
            old = input_map.get("oldString")
            new = input_map.get("newString")
            if isinstance(old, str) and isinstance(new, str):
                try:
                    after = self._read_disk(path)
                except _ReadFailure:
                    after = None
                if after is not None:
                    reconstructed = _apply_edit(after, new.encode("utf-8"), old.encode("utf-8"))
                    if reconstructed is not None:
                        buf.pending_turn = True
                        return path, reconstructed, True
        if path in self._path_after:
            before = self._path_after[path]
            buf.pending_turn = True
            return path, before, True
        if self._baseline_covered(path):
            # 启动基线覆盖该路径但快照中不存在 → 本窗口是创建（before=None）。
            buf.pending_turn = True
            return path, None, True
        buf.degraded.add("pre_image_unavailable:%s" % tool)
        return path, None, False

    def _register_completed(
        self,
        buf: _SessionBuffer,
        call: _CallState,
        path: str,
        tool: str,
        input_map: Mapping[str, Any],
    ) -> Optional[int]:
        """Register a completed write/edit and return its byte size.

        Return value: ``None`` when the call produced no reversible change (no-op
        or unresolved after image — not counted as a per-step tool event);
        otherwise ``len(after)`` logical bytes, signalling a count-able event.
        """

        try:
            disk_after = self._read_disk(path)
        except _ReadFailure:
            buf.degraded.add("after_read_failed:%s" % tool)
            disk_after = None
        after: Optional[bytes]
        if tool == "write":
            content = input_map.get("content")
            declared = content.encode("utf-8") if isinstance(content, str) else None
            if disk_after is None:
                buf.degraded.add("after_missing:%s" % tool)
                after = declared
                if after is None:
                    return None
            else:
                after = disk_after
                if declared is not None and declared != disk_after:
                    buf.degraded.add("after_mismatch:%s" % tool)
        else:
            old = input_map.get("oldString")
            new = input_map.get("newString")
            expected = None
            if isinstance(old, str) and isinstance(new, str) and call.before is not None:
                expected = _apply_edit(call.before, old.encode("utf-8"), new.encode("utf-8"))
            if disk_after is None:
                buf.degraded.add("after_missing:%s" % tool)
                after = expected
                if after is None:
                    return None
            else:
                after = disk_after
                if expected is not None and expected != disk_after:
                    buf.degraded.add("after_mismatch:%s" % tool)
        self._path_after[path] = after
        if call.before is not None and after is not None and after == call.before:
            # 执行前后内容一致 = 该 path 无可逆变更。before 已读取/重建且 known，
            # 故这是可判定的真实 no-op（不是「未能读盘」），不降级 coverage；
            # 该 path 不进变更集（无可撤内容），但不连累同窗口其它真实变更。
            return None
        self._merge_change(buf, path, call.before, after)
        return len(after) if after is not None else 0

    def _register_after_error(
        self, buf: _SessionBuffer, call: _CallState, path: str
    ) -> None:
        buf.degraded.add("tool_error:%s" % call.tool)
        try:
            disk_after = self._read_disk(path)
        except _ReadFailure:
            buf.degraded.add("after_read_failed:%s" % call.tool)
            return
        if disk_after is None or disk_after == call.before:
            self._path_after[path] = disk_after
            return
        buf.degraded.add("tool_error_after_change:%s" % call.tool)
        self._path_after[path] = disk_after
        self._merge_change(buf, path, call.before, disk_after)

    def _merge_change(
        self,
        buf: _SessionBuffer,
        path: str,
        before: Optional[bytes],
        after: Optional[bytes],
    ) -> None:
        existing = buf.changes.get(path)
        if existing is None:
            buf.changes[path] = _PendingChange(
                path=path,
                kind="add" if before is None else "change",
                before=before,
                before_known=True,
                after=after,
                after_known=after is not None,
            )
            return
        if not existing.before_known and before is not None:
            existing.before = before
            existing.before_known = True
            if before is not None:
                existing.kind = "change"
        existing.after = after
        existing.after_known = after is not None

    # --------------------------------------------------------------- 发布
    def _finalize(
        self,
        buf: _SessionBuffer,
        *,
        reason: str,
        trigger_kind: str = "turn",
        decision_rule: Optional[str] = None,
        propensity: Optional[float] = None,
    ) -> Optional[PublishResult]:
        is_step = trigger_kind == "step"
        changes = [buf.changes[key] for key in sorted(buf.changes)]
        bash_seen = bool(buf.bash_seen)
        if not is_step:
            # Window boundary (idle/terminal): reset per-call/window state as S0 did.
            buf.calls.clear()
            buf.pending_turn = False
            # W12: EVERY active turn boundary advances exactly one window, whether or
            # not it produced a checkpoint. ``turn_had_activity`` is set by any tool
            # event and reset here, so duplicate idle frames of the same turn never
            # double-advance, and read-only turns are not compressed away.
            if buf.turn_had_activity:
                buf.turn_counter = int(buf.turn_counter) + 1
                buf.turn_had_activity = False
        buf.bash_seen = False
        buf.changes = {}
        buf.tool_events_since_cp = 0
        buf.bytes_since_cp = 0
        if not changes:
            # W12: the turn-boundary advance was already applied above (exactly once
            # per active turn). A window with no checkpoint has no safe point (A=0);
            # it is NOT skipped from the window sequence.
            degraded = set(buf.carried) | set(buf.degraded)
            if degraded or bash_seen:
                buf.skipped_windows += 1
                buf.carried = degraded | {"uncheckpointed_window"}
            buf.degraded = set()
            self._record(
                {
                    "kind": "skipped",
                    "session_id": buf.session_id,
                    "reason": reason,
                    "detail": "no reversible change in window",
                    "degraded": sorted(degraded),
                    "bash_seen": bash_seen,
                }
            )
            return None

        degraded = set(buf.carried) | set(buf.degraded)
        coverage = self._coverage(degraded, bash_seen)
        buf.degraded = set()
        buf.carried = set()

        step_idx: Optional[int] = None
        turn: int
        if is_step:
            step_idx = int(buf.step_counter) + 1
            trigger = "%s%s:%d" % (STEP_TRIGGER_PREFIX, buf.session_id, step_idx)
            turn = int(buf.turn_counter)  # enclosing turn (not advanced by a step)
            if decision_rule is None:
                decision_rule = strategy_arms.DECISION_RULE_PER_K
        else:
            turn = int(buf.turn_counter)  # closed turn number (advanced at boundary)
            trigger = "%s%s:%d" % (TURN_TRIGGER_PREFIX, buf.session_id, turn)
            if decision_rule is None:
                decision_rule = (
                    strategy_arms.DECISION_RULE_WINDOW_CLOSE
                    if self._strategy_active
                    else strategy_arms.DECISION_RULE_IDLE
                )
            if (
                propensity is None
                and self._strategy_active
                and self._arm == strategy_arms.ARM_S3
            ):
                # window_close is a deterministic decision point in an S3 run:
                # propensity = 1.0 (still in (0, 1]; never fabricated as a sample).
                propensity = 1.0

        payload = [
            {
                "path": change.path,
                "kind": change.kind,
                "before": change.before,
                "after": change.after,
            }
            for change in changes
            if change.after_known
        ]
        if not payload:
            buf.carried = degraded | {"uncheckpointed_window"}
            self._record(
                {
                    "kind": "skipped",
                    "session_id": buf.session_id,
                    "reason": reason,
                    "detail": "window has no resolvable after image",
                    "degraded": sorted(degraded),
                }
            )
            return None

        result = self._publish(
            session_id=buf.session_id,
            turn=turn,
            trigger=trigger,
            coverage=coverage,
            payload=payload,
            reason=reason,
            degraded=degraded,
            decision_rule=decision_rule,
            propensity=propensity,
        )
        if result is None:
            buf.carried = degraded | {"uncheckpointed_window", "publish_failed"}
            return None
        if is_step and step_idx is not None:
            buf.step_counter = step_idx
        # turn_counter already advanced at the turn boundary (W12); nothing to set.
        self._published.append(result)
        buf.degraded = set()
        buf.carried = set()
        return result

    def _coverage(self, degraded: set[str], bash_seen: bool) -> str:
        if any(item.startswith("scope_breach") for item in degraded):
            return COVERAGE_UNDECIDABLE
        if bash_seen:
            degraded = set(degraded) | {"bash"}
        if degraded:
            return COVERAGE_PARTIAL
        return COVERAGE_COMPLETE

    def _publish(
        self,
        session_id: str,
        turn: int,
        trigger: str,
        coverage: str,
        payload: list[dict],
        reason: str,
        degraded: Optional[set[str]] = None,
        decision_rule: Optional[str] = None,
        propensity: Optional[float] = None,
    ) -> Optional[PublishResult]:
        last_error = ""
        for attempt in range(1, self._max_attempts + 1):
            if attempt > 1 and self._retry_base_s > 0:
                self._sleep(self._retry_base_s * (attempt - 1))
            runtime = self._new_runtime()
            if runtime is None:
                last_error = "runtime_unavailable"
                continue
            try:
                if getattr(runtime, "write_locked", False):
                    last_error = "write_locked"
                    continue
                for index, change in enumerate(payload):
                    self._source_seq += 1
                    runtime.ingest(
                        {
                            "event_type": "fs.change",
                            "source": "host",
                            "source_seq": self._source_seq,
                            "idempotency_key": "%s:%d:%d:%s"
                            % (trigger, attempt, index, change["path"]),
                            "session_id": session_id,
                            "attribution": "in_band",
                            "payload": {
                                "path": change["path"],
                                "op": change["kind"],
                                "before": change["before"],
                                "data": change["after"],
                                "before_hash": _sha256(change["before"])
                                if change["before"] is not None
                                else None,
                                "after_hash": _sha256(change["after"])
                                if change["after"] is not None
                                else None,
                            },
                        }
                    )
                trace_fields = None
                if self._arm in strategy_arms.F1_ARMS:
                    # W64/W76: arm provenance persists into the checkpoint record so the
                    # decision is auditable from storage. ``verified``/``counted``
                    # are unknown at publish time (verify is a post-publish
                    # read-back); the authoritative value lives on PublishResult /
                    # report. See execution/E12/WIRING_F1_W64.md §存储字段.
                    # ``propensity`` is serialized as a string: the checkpoint
                    # digest uses the float-free canonical JSON (cbor.canonical_json).
                    trace_fields = {
                        "arm_id": self._arm,
                        "decision_rule": str(
                            decision_rule or strategy_arms.DECISION_RULE_IDLE
                        ),
                        "seed": int(self._seed),
                        "propensity": (
                            None
                            if propensity is None
                            else format(float(propensity), ".12g")
                        ),
                        "verified": None,
                        "counted": None,
                    }
                ref = runtime.checkpoint(
                    trigger_id=trigger, coverage=coverage, trace_fields=trace_fields
                )
                try:
                    reverse = runtime.reverse_deltas_for(ref.root, int(ref.seq))
                except Exception:  # noqa: BLE001 —— 证据读取失败不影响发布事实
                    reverse = {}
                # T2.4 verify read-back: the published checkpoint tree must match
                # the workspace after image (`counted ⟺ persisted ∧ verified`).
                # A verify failure never changes the publish decision; it only
                # makes the record honest (verified=False).
                verified = False
                verify_paths = [change["path"] for change in payload]
                verifier = getattr(runtime, "verify", None)
                if callable(verifier):
                    try:
                        report = verifier(verify_paths) or {}
                        verified = bool(report.get("ok"))
                    except Exception as exc:  # noqa: BLE001
                        self._note("verify_failed", {"detail": "%s: %s" % (type(exc).__name__, exc)})
                result = PublishResult(
                    session_id=session_id,
                    turn=turn,
                    trigger_id=trigger,
                    seq=int(ref.seq),
                    root=str(ref.root),
                    coverage=str(getattr(ref, "coverage", coverage) or coverage),
                    changes=payload,
                    reverse={str(k): dict(v) for k, v in (reverse or {}).items()},
                    published_at=self._clock(),
                    arm_id=self._arm,
                    decision_rule=str(decision_rule or strategy_arms.DECISION_RULE_IDLE),
                    seed=self._seed,
                    propensity=propensity,
                    verified=verified,
                )
                self._record(
                    {
                        "kind": "published",
                        "session_id": session_id,
                        "reason": reason,
                        "attempt": attempt,
                        "seq": result.seq,
                        "root": result.root,
                        "coverage": result.coverage,
                        "degraded": sorted(degraded or ()),
                        "paths": sorted(result.reverse) or [p["path"] for p in payload],
                        "arm_id": result.arm_id,
                        "decision_rule": result.decision_rule,
                        "propensity": result.propensity,
                        "verified": result.verified,
                        "counted": result.counted,
                    }
                )
                # W84: persist the post-publish verify read-back to the side-band
                # attestation ledger.  The checkpoint row's null placeholder is
                # authoritative-unknown; this record is the join target.
                try:
                    append_attestation(
                        self.data_dir,
                        {
                            "session_id": result.session_id,
                            "trigger_id": result.trigger_id,
                            "seq": result.seq,
                            "root": result.root,
                            "arm_id": result.arm_id,
                            "verified": bool(result.verified),
                            "counted": bool(result.counted),
                            "verify_ok": bool(result.verified),
                            "published_at": result.published_at,
                            "paths": sorted(result.reverse) or [p["path"] for p in payload],
                        },
                    )
                except OSError as exc:  # noqa: BLE001 — attestation must not break publish
                    self._note(
                        "attestation_write_failed",
                        {"detail": "%s: %s" % (type(exc).__name__, exc)},
                    )
                return result
            except Exception as exc:  # noqa: BLE001 —— 发布失败必须有界退避 + 留痕
                last_error = "%s: %s" % (type(exc).__name__, exc)
            finally:
                try:
                    runtime.close()
                except Exception as exc:  # noqa: BLE001
                    self._note("runtime_close_failed", {"detail": str(exc)})
        self._dropped.append(
            {
                "session_id": session_id,
                "turn": turn,
                "trigger_id": trigger,
                "reason": reason,
                "error": last_error,
                "attempts": self._max_attempts,
                "paths": [item["path"] for item in payload],
            }
        )
        self._record(
            {
                "kind": "publish_failed",
                "session_id": session_id,
                "turn": turn,
                "error": last_error,
                "dropped": len(payload),
            }
        )
        return None

    # ----------------------------------------------------------- 基础设施
    def _new_runtime(self) -> Any:
        factory = self._runtime_factory or _default_runtime_factory()
        if factory is None:
            return None
        try:
            return factory(workspace=self.workspace, data_dir=self.data_dir, backend="fs")
        except Exception as exc:  # noqa: BLE001
            self._note("runtime_create_failed", {"detail": "%s: %s" % (type(exc).__name__, exc)})
            return None

    def _workspace_rel(self, raw_path: Any) -> Optional[str]:
        if not raw_path:
            return None
        text = str(raw_path)
        if text.startswith(("\\\\", "//")):
            return None
        candidate = text if os.path.isabs(text) else os.path.join(self.workspace, text)
        absolute = os.path.abspath(candidate)
        root = os.path.normcase(self.workspace)
        normalized = os.path.normcase(absolute)
        if normalized == root:
            return None
        prefix = root + os.sep
        if not normalized.startswith(prefix):
            return None
        return os.path.relpath(absolute, self.workspace).replace("\\", "/")

    @staticmethod
    def _norm_prefix(raw: Any) -> str:
        text = str(raw or "").strip().replace("\\", "/").strip("/")
        return text

    def _baseline_covered(self, rel_path: str) -> bool:
        for prefix in self._baseline_prefixes:
            if rel_path == prefix or rel_path.startswith(prefix + "/"):
                return True
        return False

    def _snapshot_baseline(self) -> None:
        """启动时快照 ``baseline_prefixes`` 下的文件（before image 重建基线）。

        prokaryon 的 ``tool.call`` 在执行后才追加，磁盘读到的已是 after；首次变更
        必须依赖该快照判定「原本存在 / 原本不存在」。快照失败只登记、不阻断。
        """

        for prefix in self._baseline_prefixes:
            absolute = os.path.join(self.workspace, prefix.replace("/", os.sep))
            if os.path.isfile(absolute):
                candidates = [absolute]
            elif os.path.isdir(absolute):
                candidates = []
                for base, _dirs, files in os.walk(absolute):
                    for name in files:
                        candidates.append(os.path.join(base, name))
            else:
                candidates = []
            for file_path in candidates:
                rel = os.path.relpath(file_path, self.workspace).replace("\\", "/")
                try:
                    with open(file_path, "rb") as handle:
                        self._baseline[rel] = handle.read()
                except OSError as exc:
                    self._note("baseline_read_failed", {"path": rel, "detail": str(exc)})
        # 已知状态 = 基线；不在基线且前缀覆盖的路径视为「启动时不存在」。
        self._path_after.update(self._baseline)

    def _read_disk(self, rel_path: str) -> Optional[bytes]:
        absolute = os.path.join(self.workspace, rel_path.replace("/", os.sep))
        try:
            with open(absolute, "rb") as handle:
                return handle.read()
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise _ReadFailure(str(exc)) from exc

    def _read_turn_floor(self) -> dict[str, int]:
        path = os.path.join(self.data_dir, "checkpoints.jsonl")
        floor: dict[str, int] = {}
        if not os.path.isfile(path):
            return floor
        try:
            with open(path, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue
                    trigger = str(record.get("trigger") or "")
                    session_id = str(record.get("session_id") or "")
                    if not session_id or not trigger.startswith(TURN_TRIGGER_PREFIX):
                        continue
                    tail = trigger[len(TURN_TRIGGER_PREFIX):]
                    prefix = session_id + ":"
                    if not tail.startswith(prefix):
                        continue
                    try:
                        number = int(tail[len(prefix):])
                    except ValueError:
                        continue
                    floor[session_id] = max(floor.get(session_id, 0), number)
        except OSError:
            return {}
        return floor

    def _record(self, entry: dict) -> None:
        entry = dict(entry)
        entry.setdefault("ts", self._clock())
        self._history.append(entry)
        self._emit(entry)

    def _note(self, kind: str, detail: Mapping[str, Any]) -> None:
        self._record({"kind": kind, **dict(detail)})

    def _emit(self, entry: Mapping[str, Any]) -> None:
        if self._on_event is None:
            return
        try:
            self._on_event(dict(entry))
        except Exception:  # noqa: BLE001 —— 观测回调不得影响生产语义
            pass


def _apply_edit(before: bytes, old: bytes, new: bytes) -> Optional[bytes]:
    if not old:
        return None
    position = before.find(old)
    if position < 0:
        return None
    return before[:position] + new + before[position + len(old):]


def _default_runtime_factory() -> Optional[Callable[..., Any]]:
    try:
        from .api import create_runtime
    except Exception:  # noqa: BLE001 —— 环境缺失时由调用方注入
        return None
    return create_runtime


__all__ = [
    "CheckpointProducer",
    "PublishResult",
    "normalize_event",
    "TURN_TRIGGER_PREFIX",
    "STEP_TRIGGER_PREFIX",
    "ATTESTATION_FILE",
    "ATTESTATION_SCHEMA_VERSION",
    "attestation_path",
    "append_attestation",
    "read_attestations",
    "attestation_for",
    "classify_public_deny",
    "deny_facts",
]
