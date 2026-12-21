# -*- coding: utf-8 -*-
"""Madoka 私有 submission 事务账本。

该账本只服务 S3a 治理上交事务，不是 public 契约。JSONL 是唯一事实源，内存投影
可由全量事件重建；调用方只能经本模块推进状态，不得以 UI 或 SSE 推断事务终态。
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import threading
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

if os.name == "nt":
    import msvcrt
else:
    import fcntl

_logger = logging.getLogger(__name__)

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_USER_DATA_DIR = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
# E59（F14d/SB8·L1）：事务账本落点 env 化（EUREKA_SUBMISSION_LEDGER_PATH）——多实例各写各自账本。
_DEFAULT_EVENTS_PATH = (
    os.environ.get("EUREKA_SUBMISSION_LEDGER_PATH")
    or (os.path.join(os.path.abspath(os.path.expanduser(_USER_DATA_DIR)),
                     "submission_events.jsonl") if _USER_DATA_DIR else None)
    or os.path.join(_MODULE_DIR, "data", "submission_events.jsonl")
)
_TERMINAL = {"rejected", "execution_succeeded", "execution_failed"}
_TRANSITIONS = {
    "accepted": (None, "submitted"),
    "question_asked": ("submitted", "awaiting_human"),
    "human_rejected": ("awaiting_human", "rejected"),
    "human_approved": ("awaiting_human", "decision_approved"),
    # E22（D12②，2026-09-29）：advisory 悬空批准后的留痕终态路径——
    # decision_approved → execution_succeeded（record_finalized 事件与真执行成功
    # 在事件流上可区分；仅 finalize_record() 方法内 advisory 守卫可写入）。
    "record_finalized": ("decision_approved", "execution_succeeded"),
    # WP-D（f34 产品接线）：exemption 批准后由 Madoka 发放时间墙 grant 并以本事件
    # 终态化（decision_approved → execution_succeeded）。与 record_finalized 同形但
    # 守卫严格限定 submission_type=exemption（见 finalize_grant）。
    "grant_issued": ("decision_approved", "execution_succeeded"),
    "dispatch_started": ("decision_approved", "dispatching"),
    "execution_started": ("dispatching", "executing"),
    "execution_succeeded": ("executing", "execution_succeeded"),
    # recovery_required 是重启失败关闭后的待恢复态；经人类/系统查明事实后
    # 允许按事实结算为 execution_failed（唯一出口，不允许直接成功）。
    "execution_failed": (("dispatching", "executing", "recovery_required"), "execution_failed"),
    # T-08（2026-08-27 时序故障注入测试族）：崩溃窗口覆盖全部无出口非终态——
    # submitted（submit 后 ask_question 前崩溃，请示永不可见）与
    # decision_approved（decide 后 dispatch 前崩溃，人类已批准却永不能执行/拒绝）
    # 重启后同样标 recovery_required，与 dispatching/executing 口径一致。
    # awaiting_human 不覆盖：请示已落账且 decide 入口仍存活（人类可裁决出口）。
    "recovery_required": (
        ("submitted", "decision_approved", "dispatching", "executing"),
        "recovery_required",
    ),
}

# 终态事件集合 = 转移表中目标状态落在 _TERMINAL 的事件类型（以既有状态机为准）。
# 注意：accepted 在本状态机映射到非终态 submitted，故不属终态事件。
_TERMINAL_EVENT_TYPES = frozenset(
    event_type
    for event_type, (_previous, target) in _TRANSITIONS.items()
    if target in _TERMINAL
)
_REPAIR_LOG_FILENAME = "submission_repairs.jsonl"


def _env_flag(name: str, default: bool) -> bool:
    """读取布尔开关；缺省 / 空串回落 default，0/false/no/off 视为关。"""
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip().lower() not in {"0", "false", "no", "off"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        _logger.warning("[WARN] %s=%r 非法，回落默认 %s", name, raw, default)
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        return float(str(raw).strip())
    except (TypeError, ValueError):
        _logger.warning("[WARN] %s=%r 非法，回落默认 %s", name, raw, default)
        return default


def _parse_iso(value: Any) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed


class SubmissionStoreError(RuntimeError):
    """事务事件不合法、版本冲突或账本损坏。"""


class SubmissionStore:
    """私有 append-only 账本及 submission_id 投影。"""

    def __init__(
        self,
        events_path: Optional[str] = None,
        repair_log_path: Optional[str] = None,
        strict: bool = False,
    ) -> None:
        """加载私有账本。

        strict=False（默认）：容错回放——同 seq 重复 / 跳号 / 终态后非终态 /
        未知事件类型等按确定性规则折叠，折叠痕迹写独立修复日志，账本本体不改写。
        strict=True：保留旧行为，任何序列 / 迁移异常直接抛 SubmissionStoreError。
        """
        self._events_path = events_path or _DEFAULT_EVENTS_PATH
        self._strict = bool(strict)
        self._repair_log_path = repair_log_path or self._resolve_repair_log_path()
        self._lock = threading.RLock()
        self._changed = threading.Condition(self._lock)
        self._projection: Dict[str, Dict[str, Any]] = {}
        self._repairs: List[Dict[str, Any]] = []
        self._repair_kinds: Dict[str, int] = {}
        self._repair_log_error: Optional[str] = None
        # Wave5 L-U3：保留 / 请示超时 / 增量尾读（默认启用，开关可逐项回退旧行为）。
        self._retention_enabled = _env_flag("EUREKA_SUBMISSION_RETENTION", True)
        self._terminal_max = _env_int("EUREKA_SUBMISSION_TERMINAL_MAX", 2000)
        self._terminal_ttl_s = _env_float("EUREKA_SUBMISSION_TERMINAL_TTL_S", 604800.0)
        self._awaiting_ttl_s = _env_float("EUREKA_AWAITING_HUMAN_TTL_S", 86400.0)
        self._incremental_tail = _env_flag("EUREKA_DURABLE_TAIL_INCREMENTAL", True)
        # 淘汰索引（仅最小元信息：发起会话 / 子会话），用于已淘汰 id 回退 durable 读取；
        # 有界 FIFO，防止索引本身无界增长。
        self._evicted_index: "OrderedDict[str, Dict[str, str]]" = OrderedDict()
        self._evicted_index_cap = max(self._terminal_max, 1000)
        self._awaiting_expired: Dict[str, str] = {}
        self._evictions = 0
        self._awaiting_expired_count = 0
        # 增量尾读缓存：按 submission 折叠所需事件 + 全局已消费字节 offset。
        self._tail_events: Dict[str, List[Dict[str, Any]]] = {}
        self._tail_offset = 0
        self._durable_bytes_read = 0
        self.load_report: Dict[str, Any] = {}
        self._load()
        self.sweep_retention()

    @staticmethod
    def content_hash(payload: Dict[str, Any]) -> str:
        data = {key: value for key, value in payload.items() if key not in {"wait", "timestamp", "status"}}
        encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def submit(self, payload: Dict[str, Any], session_id: str = "", wait: bool = False) -> Dict[str, Any]:
        submission_id = str(payload.get("submission_id") or "")
        if not submission_id:
            raise SubmissionStoreError("submission_id 不能为空")
        fingerprint = self.content_hash(payload)
        with self._lock:
            existing = self._projection.get(submission_id)
            if existing is not None:
                if existing["content_hash"] != fingerprint:
                    raise SubmissionStoreError("同一 submission_id 的内容摘要不一致")
                return self.snapshot(submission_id)
            # S3b 回传修复（2026-08-21）：发起会话与 wait 标志存 accepted 事件顶层
            # （与信封并列），不进信封本体——不污染 content_hash 与信封 schema。
            self._append("accepted", submission_id, {
                "payload": payload,
                "content_hash": fingerprint,
                "session_id": session_id,
                "wait": bool(wait),
            }, "madoka")
            return self.snapshot(submission_id)

    def ask_question(self, submission_id: str) -> Dict[str, Any]:
        with self._lock:
            current = self.snapshot(submission_id)
            if current["status"] == "awaiting_human":
                return current
            self._append("question_asked", submission_id, {}, "madoka", current["version"])
            return self.snapshot(submission_id)

    def decide(self, submission_id: str, decision: str, rationale: str = "", decision_id: str = "", expected_version: Optional[int] = None, actor: str = "human") -> Dict[str, Any]:
        """记录裁决事件。

        E22（D12④，2026-09-29）：新增 actor 参数（缺省 "human" 保持既有行为）——
        免裁决通路（skip_human_review=true，统一经 madoka 自动批准）传 "madoka"，
        事件 source 层面可审计区分人类裁决与系统自动批准。
        """
        with self._lock:
            current = self.snapshot(submission_id)
            event_type = "human_approved" if decision == "allow" else "human_rejected"
            if current["status"] in _TERMINAL:
                return current
            self._append(event_type, submission_id, {"decision": decision, "rationale": rationale, "decision_id": decision_id or uuid.uuid4().hex}, actor, expected_version)
            return self.snapshot(submission_id)

    def finalize_record(self, submission_id: str, rationale: str = "") -> Dict[str, Any]:
        """advisory 悬空留痕终态收口（E22/D12②，2026-09-29）。

        仅 submission_type=advisory 且已批准（decision_approved）的事务允许
        decision_approved → execution_succeeded（record_finalized 事件）——悬空
        advisory 批准后不 dispatch，若无终态路径将停 decision_approved（无出口
        非终态，重启被标 recovery_required 形成悬挂）。

        失败关闭守卫：非 advisory 型一律拒绝（SubmissionStoreError）——contract/
        anchor/GN-004 不存在「批准即完成」形态，防止经 record 路径洗白假闭合；
        非待收口状态（终态幂等返回，其余状态拒绝）。

        Args:
            submission_id: 上交 id。
            rationale: 留痕说明（随 record_finalized 事件落账）。

        Returns:
            Dict[str, Any]: 收口后事务快照。

        Raises:
            SubmissionStoreError: 非 advisory 型 / 状态不在可收口位。
        """
        with self._lock:
            current = self.snapshot(submission_id)
            payload = current.get("payload") or {}
            if payload.get("submission_type") != "advisory":
                raise SubmissionStoreError(
                    "record_finalized 仅适用于 advisory 型上交（实际：%r）"
                    % payload.get("submission_type")
                )
            if current["status"] in _TERMINAL:
                return current
            if current["status"] != "decision_approved":
                raise SubmissionStoreError(
                    "record_finalized 只能从 decision_approved 收口（实际状态：%s）"
                    % current["status"]
                )
            self._append(
                "record_finalized", submission_id, {"rationale": rationale}, "madoka",
                current["version"],
            )
            return self.snapshot(submission_id)

    def finalize_grant(
        self,
        submission_id: str,
        grant: Dict[str, Any],
        rationale: str = "",
    ) -> Dict[str, Any]:
        """exemption 批准后 grant 发放终态收口（WP-D，f34 产品接线）。

        仅 submission_type=exemption 且已批准（decision_approved）的事务允许从
        decision_approved → execution_succeeded（grant_issued 事件）——exemption 的
        「执行」就是发放时间墙 grant，不拉起任何 subagent；grant 摘要随终态事件落账，
        供 wait 返回 / governance_query / U1 镜像读同一份事实源。

        失败关闭守卫：非 exemption 型一律拒绝（SubmissionStoreError），防止经 grant
        路径洗白其它类型；非待收口状态（终态幂等返回，其余状态拒绝）。
        """
        with self._lock:
            current = self.snapshot(submission_id)
            payload = current.get("payload") or {}
            if payload.get("submission_type") != "exemption":
                raise SubmissionStoreError(
                    "grant_issued 仅适用于 exemption 型上交（实际：%r）"
                    % payload.get("submission_type")
                )
            if current["status"] in _TERMINAL:
                return current
            if current["status"] != "decision_approved":
                raise SubmissionStoreError(
                    "grant_issued 只能从 decision_approved 收口（实际状态：%s）"
                    % current["status"]
                )
            grant_id = str((grant or {}).get("grant_id") or "")
            self._append(
                "grant_issued",
                submission_id,
                {
                    "grant": dict(grant or {}),
                    "rationale": rationale,
                    "evidence": [grant_id] if grant_id else [],
                    "error": "",
                    "conclusion": {"grant": dict(grant or {})},
                },
                "madoka",
                current["version"],
            )
            return self.snapshot(submission_id)

    def dispatch_started(
        self,
        submission_id: str,
        agent: str,
        child_session_id: str,
        baseline: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            current = self.snapshot(submission_id)
            if current["status"] == "dispatching":
                return current
            self._append(
                "dispatch_started",
                submission_id,
                {"agent": agent, "child_session_id": child_session_id, "baseline": baseline or {}},
                "madoka",
                current["version"],
            )
            return self.snapshot(submission_id)

    def find_by_child_session_id(self, child_session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            for current in self._projection.values():
                dispatch = current.get("dispatch") or {}
                if dispatch.get("child_session_id") == child_session_id:
                    return json.loads(json.dumps(current, ensure_ascii=False))
            # 已淘汰终态：回退 durable 折叠，避免召回缺口。
            for submission_id, meta in list(self._evicted_index.items()):
                if meta.get("child_session_id") != child_session_id:
                    continue
                recovered = self._load_from_durable(submission_id)
                if recovered is not None:
                    return recovered
        return None

    def find_by_session_id(self, session_id: str) -> List[Dict[str, Any]]:
        """按发起会话列出上交投影（渲染层轮询用，按提交时间升序）。

        Wave5 L-U3：已淘汰终态 id 回退 durable 折叠，不因内存淘汰而使会话列表缺口。
        """
        with self._lock:
            items = [
                json.loads(json.dumps(current, ensure_ascii=False))
                for current in self._projection.values()
                if current.get("session_id") == session_id
            ]
            seen = {item.get("submission_id") for item in items}
            for submission_id, meta in list(self._evicted_index.items()):
                if meta.get("session_id") != session_id or submission_id in seen:
                    continue
                recovered = self._load_from_durable(submission_id)
                if recovered is not None:
                    items.append(recovered)
                    seen.add(submission_id)
        items.sort(key=lambda c: str(c.get("updated_at") or ""))
        return items

    def execution_started(self, submission_id: str) -> Dict[str, Any]:
        with self._lock:
            current = self.snapshot(submission_id)
            if current["status"] == "executing":
                return current
            self._append("execution_started", submission_id, {}, "kernel", current["version"])
            return self.snapshot(submission_id)

    def report_execution(self, submission_id: str, succeeded: bool, evidence: Iterable[str] = (), error: str = "", conclusion: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        with self._lock:
            current = self.snapshot(submission_id)
            if current["status"] in _TERMINAL:
                return current
            if succeeded and current["status"] != "executing":
                raise SubmissionStoreError("成功回执只能从 executing 状态提交")
            event_type = "execution_succeeded" if succeeded else "execution_failed"
            # S3b 回传修复（2026-08-21）：gn004 完整结论随终态事件落账，
            # 使 wait 返回 / query 召回 / push 注入读同一份事实源。
            event_payload: Dict[str, Any] = {"evidence": list(evidence), "error": error}
            if conclusion is not None:
                event_payload["conclusion"] = conclusion
            self._append(event_type, submission_id, event_payload, "governance_agent", current["version"])
            return self.snapshot(submission_id)

    def recover_unconfirmed(self) -> None:
        """重启恢复：把全部无出口非终态标 recovery_required，供人工/系统按事实结算。

        T-08（2026-08-27 时序故障注入测试族）：除 dispatching/executing 外，
        submitted（请示未发出）与 decision_approved（批准未派发）两崩溃窗口
        同样无出口，必须覆盖；awaiting_human/终态不动（前者 decide 出口存活）。
        """
        with self._lock:
            for submission_id, current in list(self._projection.items()):
                if current["status"] in {"submitted", "decision_approved", "dispatching", "executing"}:
                    self._append("recovery_required", submission_id, {}, "madoka", current["version"])

    def snapshot(self, submission_id: str) -> Dict[str, Any]:
        with self._lock:
            current = self._projection.get(submission_id)
            if current is None:
                if submission_id in self._evicted_index:
                    recovered = self._load_from_durable(submission_id)
                    if recovered is not None:
                        return recovered
                raise SubmissionStoreError("未找到上交记录：%s" % submission_id)
            return json.loads(json.dumps(current, ensure_ascii=False))

    def get(self, submission_id: str) -> Optional[Dict[str, Any]]:
        """按 id 读取投影；已淘汰 id 回退 durable 折叠（不伪造终态）。

        Returns:
            投影/durable 折叠快照；durable 亦无该 id 时返回 None。
        """
        with self._lock:
            current = self._projection.get(submission_id)
            if current is not None:
                return json.loads(json.dumps(current, ensure_ascii=False))
            return self._load_from_durable(submission_id)

    def wait_terminal(self, submission_id: str, timeout: Optional[float] = None) -> Dict[str, Any]:
        with self._changed:
            current = self.snapshot(submission_id)
            if current["status"] not in _TERMINAL:
                self._changed.wait_for(lambda: self.snapshot(submission_id)["status"] in _TERMINAL, timeout=timeout)
            return self.snapshot(submission_id)

    def _resolve_repair_log_path(self) -> str:
        """独立修复日志落点：显式账本旁边的同名修复日志；默认账本可用 env 覆盖。"""
        sibling = os.path.join(os.path.dirname(self._events_path), _REPAIR_LOG_FILENAME)
        if self._events_path != _DEFAULT_EVENTS_PATH:
            return sibling
        return os.environ.get("EUREKA_SUBMISSION_REPAIR_LOG_PATH") or sibling

    def _load(self) -> None:
        if not os.path.isfile(self._events_path):
            self._tail_offset = 0
            self.load_report = self._build_load_report("", 0, 0)
            return
        if self._strict:
            self._load_strict()
        else:
            self._load_tolerant()
        # 载入完成即认为已消费到文件末尾（增量尾读从末尾继续）。
        self._tail_offset = os.path.getsize(self._events_path)

    def _load_strict(self) -> None:
        """旧行为：任何损坏 / 序列 / 迁移异常直接抛错（strict=True 或人工诊断用）。"""
        applied = 0
        line_number = 0
        with open(self._events_path, encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    self._apply(json.loads(line))
                    applied += 1
                except (ValueError, TypeError, KeyError) as exc:
                    raise SubmissionStoreError("账本第 %d 行损坏: %s" % (line_number, exc)) from exc
        self.load_report = self._build_load_report("", line_number, applied)

    def _load_tolerant(self) -> None:
        """容错回放：按 submission 折叠后逐事件回放，异常折叠写独立修复日志。"""
        with open(self._events_path, "rb") as handle:
            raw = handle.read()
        ledger_sha = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", errors="replace")
        lines = text.splitlines()
        by_submission: Dict[str, List[Tuple[int, Dict[str, Any]]]] = {}
        order: List[str] = []
        for line_number, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except (ValueError, TypeError) as exc:
                self._record_repair("corrupt_json", line_number, None, None, str(exc))
                continue
            if (
                not isinstance(event, dict)
                or not event.get("submission_id")
                or not event.get("event_type")
                or not isinstance(event.get("sequence"), int)
            ):
                submission_id = event.get("submission_id") if isinstance(event, dict) else None
                sequence = event.get("sequence") if isinstance(event, dict) else None
                self._record_repair(
                    "malformed_event", line_number, sequence, submission_id,
                    "缺少 submission_id/event_type/sequence 或字段类型非法",
                )
                continue
            submission_id = str(event["submission_id"])
            if submission_id not in by_submission:
                by_submission[submission_id] = []
                order.append(submission_id)
            by_submission[submission_id].append((line_number, event))
        applied = 0
        for submission_id in order:
            applied += self._replay_submission(by_submission[submission_id])
        self._flush_repairs(ledger_sha)
        self.load_report = self._build_load_report(ledger_sha, len(lines), applied)

    def _replay_submission(self, entries: List[Tuple[int, Dict[str, Any]]]) -> int:
        """同一 submission 的事件按 seq 分组，折叠权威事件后回放；返回实际应用数。"""
        by_sequence: Dict[int, List[Tuple[int, Dict[str, Any]]]] = {}
        for line_number, event in entries:
            by_sequence.setdefault(int(event["sequence"]), []).append((line_number, event))
        applied = 0
        for sequence in sorted(by_sequence):
            candidates = by_sequence[sequence]
            winner_line, winner = self._choose_authoritative(candidates)
            for line_number, event in candidates:
                if event is winner:
                    continue
                self._record_repair(
                    "duplicate_sequence", line_number, sequence, str(winner["submission_id"]),
                    "被 L%d 的 %s（seq=%d）取代：终态优先，同类取最后写入"
                    % (winner_line, winner.get("event_type"), sequence),
                )
            if self._apply_event(winner, tolerant=True, line_number=winner_line):
                applied += 1
        return applied

    @staticmethod
    def _choose_authoritative(
        candidates: List[Tuple[int, Dict[str, Any]]]
    ) -> Tuple[int, Dict[str, Any]]:
        """终态事件优先；同类多事件取最后写入（行号最大）。"""
        terminal = [
            pair for pair in candidates
            if pair[1].get("event_type") in _TERMINAL_EVENT_TYPES
        ]
        pool = terminal or candidates
        return max(pool, key=lambda pair: pair[0])

    def _record_repair(
        self,
        kind: str,
        line_number: Optional[int],
        sequence: Optional[int],
        submission_id: Optional[str],
        detail: str,
    ) -> None:
        self._repairs.append({
            "kind": kind,
            "line": line_number,
            "sequence": sequence,
            "submission_id": submission_id,
            "detail": detail,
        })
        self._repair_kinds[kind] = self._repair_kinds.get(kind, 0) + 1

    def _flush_repairs(self, ledger_sha: str) -> None:
        """append-only 写修复日志；幂等键 = 账本 sha256 + 行号 + kind。失败不阻断加载。"""
        if not self._repairs:
            return
        try:
            existing: set = set()
            if os.path.isfile(self._repair_log_path):
                with open(self._repair_log_path, encoding="utf-8") as handle:
                    for line in handle:
                        try:
                            record = json.loads(line)
                        except (ValueError, TypeError):
                            continue
                        if record.get("ledger_sha256") == ledger_sha:
                            existing.add((record.get("line"), record.get("kind")))
            pending = [
                repair for repair in self._repairs
                if (repair["line"], repair["kind"]) not in existing
            ]
            if not pending:
                return
            os.makedirs(os.path.dirname(self._repair_log_path), exist_ok=True)
            recorded_at = datetime.now().astimezone().isoformat()
            with open(self._repair_log_path, "a", encoding="utf-8", newline="\n") as handle:
                for repair in pending:
                    record = dict(repair)
                    record.update({
                        "entry_type": "ledger_repair",
                        "ledger_sha256": ledger_sha,
                        "ledger_path": self._events_path,
                        "recorded_at": recorded_at,
                    })
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            self._repair_log_error = "%s: %s" % (type(exc).__name__, exc)
            _logger.warning(
                "[WARN] submission 账本修复日志写入失败（加载继续，healthz 可见）: %s", exc,
            )

    def _build_load_report(self, ledger_sha: str, lines_read: int, applied: int) -> Dict[str, Any]:
        return {
            "events_path": self._events_path,
            "repair_log_path": self._repair_log_path,
            "strict": self._strict,
            "ledger_sha256": ledger_sha,
            "lines_read": lines_read,
            "events_applied": applied,
            "submissions": len(self._projection),
            "repairs": len(self._repairs),
            "repair_kinds": dict(self._repair_kinds),
            "repair_log_error": self._repair_log_error,
        }

    @contextlib.contextmanager
    def _interprocess_write_lock(self):
        """跨进程写锁：独占 `<events_path>.lock`（win32 msvcrt / POSIX flock）。

        锁文件需 ≥1 字节供区域锁使用；异常一律向上抛，finally 解锁并关 fd。
        """
        lock_path = self._events_path + ".lock"
        lock_dir = os.path.dirname(lock_path)
        if lock_dir:
            os.makedirs(lock_dir, exist_ok=True)
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            if os.name == "nt":
                if os.fstat(fd).st_size < 1:
                    os.write(fd, b"\0")
                    os.fsync(fd)
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                yield
            finally:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def _read_raw(self) -> bytes:
        """整读账本（全量重建路径）；累计读取字节供增量收益自检。"""
        with open(self._events_path, "rb") as handle:
            raw = handle.read()
        self._durable_bytes_read += len(raw)
        return raw

    @staticmethod
    def _iter_events(raw: bytes) -> Iterable[Dict[str, Any]]:
        for line in raw.decode("utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except (ValueError, TypeError):
                continue
            if not isinstance(event, dict):
                continue
            if not event.get("event_type") or not isinstance(event.get("sequence"), int):
                continue
            yield event

    def _fold_events(self, submission_id: str, events: Iterable[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """把某 submission 的事件折叠为投影快照（tolerant，与容错回放同口径）。

        与 `_replay_submission` 一致：按 seq 分组，终态优先 / 同类取最后写入选权威事件，
        再按 seq 顺序回放——保证 durable 回退读取与内存投影对同一账本给出同一终态。
        只用于 durable 回退读取；不写修复日志、不触碰活动投影。
        """
        by_sequence: Dict[int, List[Dict[str, Any]]] = {}
        for event in events:
            if str(event.get("submission_id") or "") != submission_id:
                continue
            by_sequence.setdefault(int(event["sequence"]), []).append(event)
        current: Optional[Dict[str, Any]] = None
        for sequence in sorted(by_sequence):
            candidates = by_sequence[sequence]
            terminal = [
                candidate for candidate in candidates
                if candidate.get("event_type") in _TERMINAL_EVENT_TYPES
            ]
            pool = terminal or candidates
            event = pool[-1]
            event_type = event["event_type"]
            if event_type not in _TRANSITIONS:
                if current is not None and sequence > current["version"]:
                    current["version"] = sequence
                continue
            status = current["status"] if current is not None else None
            version = current["version"] if current is not None else 0
            if status in _TERMINAL:
                continue
            previous, target = _TRANSITIONS[event_type]
            valid_previous = previous if isinstance(previous, tuple) else (previous,)
            if status not in valid_previous:
                if current is not None and sequence > version:
                    current["version"] = sequence
                continue
            payload = event.get("payload") or {}
            if current is None:
                if "payload" not in payload or "content_hash" not in payload:
                    continue
                current = {
                    "submission_id": submission_id,
                    "payload": payload["payload"],
                    "content_hash": payload["content_hash"],
                    "session_id": str(payload.get("session_id") or ""),
                    "wait": bool(payload.get("wait", False)),
                }
            current["status"] = target
            current["version"] = sequence
            current["updated_at"] = event.get("occurred_at") or ""
            if event_type.startswith("human_"):
                current["decision"] = {
                    "value": payload.get("decision"),
                    "rationale": payload.get("rationale", ""),
                    "decision_id": payload.get("decision_id", ""),
                }
            if event_type == "dispatch_started":
                current["dispatch"] = {
                    "agent": payload.get("agent"),
                    "child_session_id": payload.get("child_session_id"),
                    "baseline": payload.get("baseline", {}),
                }
            if event_type in {"execution_succeeded", "execution_failed", "grant_issued"}:
                current["execution"] = {
                    "result": target,
                    "evidence": payload.get("evidence", []),
                    "error": payload.get("error", ""),
                }
                if payload.get("conclusion") is not None:
                    current["execution"]["conclusion"] = payload["conclusion"]
        return current

    def _tail_result(
        self, submission_id: str, events: List[Dict[str, Any]]
    ) -> Tuple[int, Optional[str], List[Dict[str, Any]]]:
        snapshot = self._fold_events(submission_id, events)
        if snapshot is None:
            return 0, None, events
        return int(snapshot.get("version") or 0), snapshot.get("status"), events

    def _durable_tail(self, submission_id: str) -> Tuple[int, Optional[str], List[Dict[str, Any]]]:
        """折叠出该 submission 的磁盘真实尾部 (version, status, events)。

        Wave5 L-U3：默认增量尾读——缓存全局已消费字节 offset + 按 submission 折叠事件，
        仅读新增字节；缓存未命中 / 文件截断 / 关闭开关时回退全量重建。坏行 / 非法事件 /
        未知类型按 tolerant 规则吸收（与 `_apply_event` 同口径），不伪造缺失事件。
        """
        if not os.path.isfile(self._events_path):
            self._tail_events.clear()
            self._tail_offset = 0
            return 0, None, []

        size = os.path.getsize(self._events_path)
        if not self._incremental_tail:
            # 回退开关：逐字节旧行为（每次全量扫），并清空增量缓存。
            events = [event for event in self._iter_events(self._read_raw())
                      if str(event.get("submission_id") or "") == submission_id]
            self._tail_events.clear()
            self._tail_offset = size
            return self._tail_result(submission_id, events)

        if self._tail_offset > size:  # 账本被截断 / 重写：重建
            self._tail_events.clear()
            self._tail_offset = 0

        cached = self._tail_events.get(submission_id)
        if cached is None:
            # 缓存未命中：整读一次为本次 submission 重建，并把已有缓存补到文件末尾。
            old_offset = self._tail_offset
            raw = self._read_raw()
            target = [event for event in self._iter_events(raw)
                      if str(event.get("submission_id") or "") == submission_id]
            if old_offset < len(raw):
                for event in self._iter_events(raw[old_offset:]):
                    other = str(event.get("submission_id") or "")
                    if other and other != submission_id and other in self._tail_events:
                        self._tail_events[other].append(event)
            self._tail_offset = size
            self._tail_events[submission_id] = target
            return self._tail_result(submission_id, target)

        # 缓存命中：只读自上次 offset 起的新增字节（只消费到最后一个完整行）。
        if self._tail_offset < size:
            with open(self._events_path, "rb") as handle:
                handle.seek(self._tail_offset)
                chunk = handle.read()
            self._durable_bytes_read += len(chunk)
            last_newline = chunk.rfind(b"\n")
            if last_newline >= 0:
                consumed = last_newline + 1
                for event in self._iter_events(chunk[:consumed]):
                    other = str(event.get("submission_id") or "")
                    if other and other in self._tail_events:
                        self._tail_events[other].append(event)
                self._tail_offset += consumed
        return self._tail_result(submission_id, cached)

    def _load_from_durable(self, submission_id: str) -> Optional[Dict[str, Any]]:
        """从 durable 折叠出快照；无该 id 返回 None（不伪造终态）。"""
        _version, _status, events = self._durable_tail(submission_id)
        if not events:
            return None
        snapshot = self._fold_events(submission_id, events)
        if snapshot is None:
            return None
        return json.loads(json.dumps(snapshot, ensure_ascii=False))

    def _evict_one(self, submission_id: str) -> None:
        current = self._projection.pop(submission_id, None)
        if current is None:
            return
        dispatch = current.get("dispatch") or {}
        self._evicted_index[submission_id] = {
            "session_id": str(current.get("session_id") or ""),
            "child_session_id": str(dispatch.get("child_session_id") or ""),
        }
        self._evicted_index.move_to_end(submission_id)
        while len(self._evicted_index) > self._evicted_index_cap:
            self._evicted_index.popitem(last=False)
        self._tail_events.pop(submission_id, None)
        self._evictions += 1

    def _evict_terminal(self, now: datetime) -> List[str]:
        terminal = [
            (submission_id, current)
            for submission_id, current in self._projection.items()
            if current.get("status") in _TERMINAL
        ]
        evict_ids: List[str] = []
        evicted_set = set()
        if self._terminal_ttl_s > 0:
            cutoff = now - timedelta(seconds=self._terminal_ttl_s)
            for submission_id, current in terminal:
                updated = _parse_iso(current.get("updated_at"))
                if updated is not None and updated < cutoff:
                    evict_ids.append(submission_id)
                    evicted_set.add(submission_id)
        remaining = [pair for pair in terminal if pair[0] not in evicted_set]
        if self._terminal_max >= 0 and len(remaining) > self._terminal_max:
            remaining.sort(key=lambda pair: _parse_iso(pair[1].get("updated_at")) or now)
            overflow = len(remaining) - self._terminal_max
            evict_ids.extend(pair[0] for pair in remaining[:overflow])
        for submission_id in evict_ids:
            self._evict_one(submission_id)
        return evict_ids

    def sweep_retention(self, now: Optional[datetime] = None) -> Dict[str, Any]:
        """执行保留清理：awaiting_human TTL 标记（不自动拒绝）+ 终态双上限淘汰。

        - TTL 到期只写内部派生标记 `awaiting_expired` + 告警日志 + 计数器；不改 status、
          不自动拒绝，人类裁决入口保持可用。
        - 终态淘汰只影响内存投影（durable 账本保留），先到（时间 / 数量）即淘汰。
        """
        now = now or datetime.now().astimezone()
        if now.tzinfo is None:
            now = now.astimezone()
        with self._lock:
            newly_expired = 0
            if self._awaiting_ttl_s > 0:
                for submission_id, current in self._projection.items():
                    if current.get("status") != "awaiting_human":
                        continue
                    updated = _parse_iso(current.get("updated_at"))
                    if updated is None:
                        continue
                    if (now - updated).total_seconds() <= self._awaiting_ttl_s:
                        continue
                    if submission_id in self._awaiting_expired:
                        continue
                    self._awaiting_expired[submission_id] = now.isoformat()
                    self._awaiting_expired_count += 1
                    newly_expired += 1
                    _logger.warning(
                        "[WARN] submission awaiting_human 超时（%ss）未自动拒绝，标记 stale: %s",
                        self._awaiting_ttl_s, submission_id,
                    )
            evicted: List[str] = []
            if self._retention_enabled:
                evicted = self._evict_terminal(now)
            return {
                "awaiting_expired": newly_expired,
                "evicted": evicted,
                "projection_size": len(self._projection),
            }

    def retention_metrics(self) -> Dict[str, Any]:
        """保留 / 超时 / 增量尾读的可观测快照（日志 / 计数器出口，不含公开字段）。"""
        with self._lock:
            terminal_count = sum(
                1 for current in self._projection.values()
                if current.get("status") in _TERMINAL
            )
            return {
                "enabled": self._retention_enabled,
                "terminal_max": self._terminal_max,
                "terminal_ttl_s": self._terminal_ttl_s,
                "awaiting_ttl_s": self._awaiting_ttl_s,
                "incremental_tail": self._incremental_tail,
                "projection_size": len(self._projection),
                "terminal_count": terminal_count,
                "evictions": self._evictions,
                "awaiting_expired": self._awaiting_expired_count,
                "awaiting_expired_ids": list(self._awaiting_expired),
                "evicted_index_size": len(self._evicted_index),
                "tail_cache_size": len(self._tail_events),
                "tail_offset": self._tail_offset,
                "durable_bytes_read": self._durable_bytes_read,
            }

    @staticmethod
    def _accepted_content_hash(events: Iterable[Dict[str, Any]]) -> Optional[str]:
        for event in events:
            if event.get("event_type") == "accepted":
                return (event.get("payload") or {}).get("content_hash")
        return None

    def _realign_projection(self, submission_id: str, events: Iterable[Dict[str, Any]]) -> None:
        """用账本事件重建该 submission 的本地投影（只动这一个 key，失败不波及其它）。"""
        self._projection.pop(submission_id, None)
        for event in events:
            self._apply_event(event, tolerant=True)

    def _append(self, event_type: str, submission_id: str, payload: Dict[str, Any], source: str, expected_version: Optional[int] = None) -> None:
        wrote = False
        with self._interprocess_write_lock():
            durable_version, durable_status, durable_events = self._durable_tail(submission_id)
            if event_type == "accepted" and durable_status is not None:
                if self._accepted_content_hash(durable_events) == payload.get("content_hash"):
                    self._realign_projection(submission_id, durable_events)
                    return
                raise SubmissionStoreError("同一 submission_id 的内容摘要不一致")
            previous, target = _TRANSITIONS[event_type]
            if durable_status == target:
                self._realign_projection(submission_id, durable_events)
                return
            valid_previous = previous if isinstance(previous, tuple) else (previous,)
            if durable_status not in valid_previous:
                raise SubmissionStoreError("非法状态迁移: %s -> %s" % (durable_status, event_type))
            version = durable_version
            if expected_version is not None and expected_version != version:
                raise SubmissionStoreError("事务版本冲突: expected=%s actual=%s" % (expected_version, version))
            event = {
                "event_id": str(uuid.uuid4()),
                "submission_id": submission_id,
                "sequence": version + 1,
                "occurred_at": datetime.now().astimezone().isoformat(),
                "source": source,
                "expected_version": version,
                "event_type": event_type,
                "payload": payload,
            }
            event_dir = os.path.dirname(self._events_path)
            if event_dir:
                os.makedirs(event_dir, exist_ok=True)
            with open(self._events_path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            self._realign_projection(submission_id, list(durable_events) + [event])
            self.sweep_retention()
            wrote = True
        if wrote:
            self._changed.notify_all()

    def _apply(self, event: Dict[str, Any]) -> None:
        """实时写入路径：严格校验（非法迁移 / 序列不连续一律抛错）。"""
        self._apply_event(event, tolerant=False)

    def _apply_event(
        self,
        event: Dict[str, Any],
        tolerant: bool = False,
        line_number: Optional[int] = None,
    ) -> bool:
        """应用单个事件；tolerant=True 时折叠异常并返回是否改变状态。"""
        submission_id = event["submission_id"]
        event_type = event["event_type"]
        current = self._projection.get(submission_id)
        current_status = current["status"] if current else None
        version = current["version"] if current else 0
        sequence = event["sequence"]

        if event_type not in _TRANSITIONS:
            if not tolerant:
                raise KeyError(event_type)
            self._record_repair(
                "unknown_event_type", line_number, sequence, submission_id,
                "未知事件类型 %r：不改变状态，仅吸收 seq 以保持后续连续" % (event_type,),
            )
            if current is not None and sequence > version:
                current["version"] = sequence
            return False

        previous, target = _TRANSITIONS[event_type]
        if current_status in _TERMINAL:
            if not tolerant:
                raise SubmissionStoreError("账本存在非法迁移: %s" % event_type)
            kind = "terminal_regression" if target not in _TERMINAL else "duplicate_sequence"
            self._record_repair(
                kind, line_number, sequence, submission_id,
                "终态 %s 之后的 %s 被丢弃（终态权威、不可逆）" % (current_status, event_type),
            )
            return False

        if sequence != version + 1:
            if not tolerant:
                raise SubmissionStoreError("事件序列不连续: %s" % submission_id)
            self._record_repair(
                "sequence_gap", line_number, sequence, submission_id,
                "期望 seq=%d，实见 seq=%d（按账本自报 seq 吸收，不伪造缺失事件）"
                % (version + 1, sequence),
            )

        valid_previous = previous if isinstance(previous, tuple) else (previous,)
        if current_status not in valid_previous:
            if not tolerant:
                raise SubmissionStoreError("账本存在非法迁移: %s" % event_type)
            self._record_repair(
                "illegal_transition", line_number, sequence, submission_id,
                "%s 不能从 %s 迁移（保留原状态）" % (event_type, current_status),
            )
            if current is not None and sequence > version:
                current["version"] = sequence
            return False

        payload = event.get("payload") or {}
        if current is None:
            if "payload" not in payload or "content_hash" not in payload:
                if not tolerant:
                    raise KeyError("payload")
                self._record_repair(
                    "malformed_event", line_number, sequence, submission_id,
                    "首个事件缺少 payload/content_hash，无法建立投影",
                )
                return False
            current = {"submission_id": submission_id, "payload": payload["payload"], "content_hash": payload["content_hash"]}
            # S3b 回传修复：发起会话/wait 标志回放兼容（旧账本事件无此字段，缺省 ""/False）
            current["session_id"] = str(payload.get("session_id") or "")
            current["wait"] = bool(payload.get("wait", False))
        current["status"] = target
        current["version"] = sequence
        current["updated_at"] = event.get("occurred_at") or ""
        if event_type.startswith("human_"):
            current["decision"] = {"value": payload["decision"], "rationale": payload.get("rationale", ""), "decision_id": payload.get("decision_id", "")}
        if event_type == "dispatch_started":
            current["dispatch"] = {
                "agent": payload["agent"],
                "child_session_id": payload["child_session_id"],
                "baseline": payload.get("baseline", {}),
            }
        if event_type in {"execution_succeeded", "execution_failed", "grant_issued"}:
            current["execution"] = {"result": target, "evidence": payload.get("evidence", []), "error": payload.get("error", "")}
            if payload.get("conclusion") is not None:
                current["execution"]["conclusion"] = payload["conclusion"]
        self._projection[submission_id] = current
        return True
