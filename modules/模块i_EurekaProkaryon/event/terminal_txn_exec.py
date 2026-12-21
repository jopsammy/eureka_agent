"""TX4-EXEC：accepted 终止事务的**实际执行**（execution slice 1）。

定位
----
`TerminalTxnControlStore` 只负责 durable 受理；本模块把 `accepted` 事务推进到终止：
对 `resolved_targets` 逐个经 **executor/shard `/interrupt`** 停止，轮询已验证的
`session.terminal`，生成 `cascade_report`，并显式收口父/子失败与迟到子。

硬边界
------
* **不直接写 `session.terminal`**：唯一写者是 executor（shard `/interrupt` →
  `port.request_terminal`）。本模块只写控制面结果（`terminal_txn` / `terminal_txn_target`）。
* **fail-closed**：idle/noop 且 deadline 内无 terminal = `missing`（不得当 confirmed）；
  probe 不可读 / 状态不一致 → `failed`（不得 fail-open）。
* **确定性**：`run_once(txn_id)` 的所有外部动作（interrupt / state / probe / tree /
  discover / clock / sleep）均可注入；单 worker 由 `store.claim()` 保证。
* 执行使用受理时落库的 `resolved_targets`，**不跨进程重算树**；`tree_version` 仍为进程内。
"""
from __future__ import annotations

import time
from typing import Any, Callable, Iterable, Mapping, Optional

try:  # pragma: no cover - 导入面随启动方式变化
    from .terminal_txn import TxnError, build_cascade_report
except ImportError:  # pragma: no cover
    from terminal_txn import TxnError, build_cascade_report  # type: ignore[no-redef]

CASCADE_CHILD_FAILED = "TX_CASCADE_CHILD_FAILED"
TERMINAL_REASON_FAILED = "failed"
CONFIRMED_REASONS = ("interrupted", "completed")
DEFAULT_POLL_INTERVAL_MS = 50
DEFAULT_DRAIN_DEADLINE_MS = 30000
MAX_LATE_ROUNDS = 8


class TerminalTxnExecutor:
    """把 accepted 事务推进到终止（单 worker / 可注入 / 有界轮询）。"""

    def __init__(
        self,
        store: Any,
        *,
        interrupt: Callable[[str, Optional[Mapping[str, Any]]], tuple[int, Mapping[str, Any]]],
        state: Callable[[str], Mapping[str, Any]],
        probe_terminal: Callable[[str], Optional[Mapping[str, Any]]],
        tree_snapshot: Optional[Callable[[], Mapping[str, Any]]] = None,
        discover: Optional[Callable[..., Any]] = None,
        clock_ms: Optional[Callable[[], int]] = None,
        sleep: Optional[Callable[[float], None]] = None,
        drain_deadline_ms: int = DEFAULT_DRAIN_DEADLINE_MS,
        poll_interval_ms: int = DEFAULT_POLL_INTERVAL_MS,
    ) -> None:
        self.store = store
        self._interrupt = interrupt
        self._state = state
        self._probe = probe_terminal
        self._tree_snapshot = tree_snapshot
        self._discover = discover
        self._clock = clock_ms or (lambda: int(time.monotonic() * 1000))
        self._sleepus = sleep or time.sleep
        self._drain_deadline_ms = max(1, int(drain_deadline_ms or DEFAULT_DRAIN_DEADLINE_MS))
        self._poll_interval_ms = max(1, int(poll_interval_ms or DEFAULT_POLL_INTERVAL_MS))

    # ------------------------------------------------------------------ entry
    def run_once(self, transaction_id: str) -> dict[str, Any]:
        """执行一次（幂等入口；重复 claim 拒绝）。"""
        view = self.store.get(transaction_id)
        state = view.get("state")
        if state != "accepted":
            return {
                "claimed": False,
                "transaction_id": transaction_id,
                "state": state,
                "reason": "already_claimed" if state == "terminal_pending" else "already_finished",
                "report": view.get("cascade_report"),
            }
        try:
            self.store.claim(transaction_id)
        except TxnError as exc:
            return {
                "claimed": False,
                "transaction_id": transaction_id,
                "state": exc.details.get("state"),
                "reason": "claim_rejected",
                "error": exc.as_dict(),
            }
        view = self.store.get(transaction_id)
        return self._execute(transaction_id, view)

    # --------------------------------------------------------------- recovery
    def recover_open(self) -> list[dict[str, Any]]:
        """恢复上一进程/崩溃遗留的 open 事务（HARD-3，显式 fail-closed）。

        `accepted` / `terminal_pending` 残留 → `finish(failed, cause=execution_lost)`；
        已终态行跳过；按 txn 幂等（已处理行不再出现在 `list_open`）。绝不静默悬挂。
        """
        recovered: list[dict[str, Any]] = []
        for row in self.store.list_open():
            transaction_id = str(row.get("transaction_id") or "")
            if not transaction_id:
                continue
            try:
                if row.get("state") == "accepted":
                    try:
                        self.store.claim(transaction_id)
                    except TxnError:
                        pass  # 并发 claim/已终态：按当前状态重新判读
                view = self.store.get(transaction_id)
                if view.get("state") not in ("accepted", "terminal_pending"):
                    continue
                resolved = [str(sid) for sid in (view.get("resolved_targets") or [])]
                recorded = view.get("target_outcomes") or {}
                outcomes = {
                    sid: str((recorded.get(sid) or {}).get("outcome") or "missing")
                    for sid in resolved
                    if sid in recorded
                }
                report = build_cascade_report(
                    {"resolved_targets": resolved}, outcomes,
                    late_targets=view.get("late_targets"),
                )
                report["complete"] = False
                self.store.finish(transaction_id, "failed", "execution_lost", report)
                recovered.append(
                    {
                        "transaction_id": transaction_id,
                        "state": "failed",
                        "cause": "execution_lost",
                        "targets_total": report["targets_total"],
                    }
                )
            except TxnError:
                continue  # 已被其他 worker 收口/状态竞态：不伪造，继续扫描
        return recovered

    # ------------------------------------------------------------------ core
    def _execute(self, transaction_id: str, view: Mapping[str, Any]) -> dict[str, Any]:
        scope = view.get("scope") or {}
        cascade = view.get("cascade") or {}
        kind = scope.get("kind")
        ordering = cascade.get("ordering") or "independent"
        on_late = cascade.get("on_late_child") or "report_only"
        resolved = [str(sid) for sid in (view.get("resolved_targets") or [])]
        budget_total = int(view.get("deadline_ms") or self._drain_deadline_ms)
        started = self._clock()

        outcomes: dict[str, str] = {}
        causes: dict[str, str] = {}
        late: list[str] = []
        post_terminal_late = False
        cascade_failed = False
        discovery_error: Optional[str] = None

        if not resolved:
            report = {
                "targets_total": 0,
                "confirmed": [],
                "failed": [],
                "missing": [],
                "late_targets": [],
                "complete": False,
            }
            return self._finish(transaction_id, "failed", "missing_targets", report)

        tree = self._snapshot()
        # SOFT-2：children_first 依赖树做父屏障/迟到子；树不可用必须 fail-closed，
        # 不得退化为“按 id 顺序盲发 interrupt”。
        if ordering == "children_first":
            nodes = self._nodes(tree)
            if tree is None or not nodes or any(sid not in nodes for sid in resolved):
                report = build_cascade_report(
                    {"resolved_targets": resolved}, {}, late_targets=[]
                )
                report["complete"] = False
                return self._finish(
                    transaction_id, "failed", "tree_unavailable", report
                )
        order = self._order(ordering, resolved, tree)

        for sid in order:
            if sid in outcomes:
                continue
            remaining = self._remaining(budget_total, started)

            # 父 interrupt 前：discover(force, strict) 纳入迟到子（subtree 才可能有迟到子）。
            if kind == "subtree" and self._discover is not None:
                try:
                    self._discover(force=True, strict=True)
                    tree = self._snapshot() or tree
                except Exception as exc:  # noqa: BLE001 - 发现失败 fail-closed
                    discovery_error = f"{type(exc).__name__}: {exc}"
                    break
                known = set(resolved) | set(late) | set(outcomes)
                new_kids = self._descendants(sid, tree) - known - {sid}
                if new_kids:
                    late.extend(sorted(new_kids))
                    self.store.add_late_targets(transaction_id, sorted(new_kids))
                    if on_late == "inherit_and_block_parent_confirm":
                        for kid in self._order(ordering, sorted(new_kids), tree):
                            if kid in outcomes:
                                continue
                            kid_outcome, kid_cause = self._terminate_one(
                                kid, fail=False, budget_ms=self._remaining(budget_total, started)
                            )
                            outcomes[kid] = kid_outcome
                            if kid_cause:
                                causes[kid] = kid_cause
                            self._record(transaction_id, kid, kid_outcome, kid_cause)

            fail_parent = False
            if ordering == "children_first":
                descendants = self._descendants(sid, tree) & (set(resolved) | set(late))
                fail_parent = any(outcomes.get(kid) != "confirmed" for kid in descendants)
                if fail_parent:
                    cascade_failed = True

            if fail_parent:
                outcome, cause = self._terminate_one(
                    sid, fail=True, budget_ms=self._remaining(budget_total, started)
                )
            else:
                outcome, cause = self._terminate_one(
                    sid, fail=False, budget_ms=self._remaining(budget_total, started)
                )
            outcomes[sid] = outcome
            if cause:
                causes[sid] = cause
            self._record(transaction_id, sid, outcome, cause)

        # 结束后再发现一次：父已 terminal 后出现的迟到子只登记（不重写父 terminal）。
        if kind == "subtree" and self._discover is not None and discovery_error is None:
            rounds = 0
            while rounds < MAX_LATE_ROUNDS:
                rounds += 1
                try:
                    self._discover(force=True, strict=True)
                    tree = self._snapshot() or tree
                except Exception as exc:  # noqa: BLE001 - 收口发现失败：fail-closed 登记
                    discovery_error = f"{type(exc).__name__}: {exc}"
                    break
                known = set(resolved) | set(late) | set(outcomes)
                new_kids: set[str] = set()
                for sid in resolved:
                    new_kids |= self._descendants(sid, tree) - known - {sid}
                if not new_kids:
                    break
                late.extend(sorted(new_kids))
                self.store.add_late_targets(transaction_id, sorted(new_kids))
                post_terminal_late = True

        report = build_cascade_report(
            {"resolved_targets": resolved}, outcomes, late_targets=late
        )
        for kid in late:
            kid_outcome = outcomes.get(kid)
            if kid_outcome == "confirmed":
                continue
            bucket = "failed" if kid_outcome == "failed" else "missing"
            report[bucket] = sorted(set(report[bucket]) | {kid})
        all_late_confirmed = all(outcomes.get(kid) == "confirmed" for kid in late)
        complete = (
            not report["failed"]
            and not report["missing"]
            and all_late_confirmed
            and not post_terminal_late
            and discovery_error is None
        )
        report["complete"] = complete

        if complete:
            return self._finish(transaction_id, "confirmed", None, report)
        if discovery_error is not None:
            cause = "discovery_unavailable"
        elif cascade_failed or any(
            outcomes.get(sid) == "failed" and causes.get(sid) == "cascade_child_failed"
            for sid in resolved
        ):
            cause = "cascade_child_failed"
        elif post_terminal_late or late:
            cause = "late_child"
        elif report["missing"] and not report["failed"]:
            cause = "missing_targets"
        elif "stop_timeout" in causes.values():
            cause = "stop_timeout"
        else:
            cause = "target_failed"
        return self._finish(transaction_id, "failed", cause, report)

    # --------------------------------------------------------------- one target
    def _terminate_one(
        self, session_id: str, *, fail: bool, budget_ms: int
    ) -> tuple[str, Optional[str]]:
        """返回 `(outcome ∈ confirmed|failed|missing, cause)`；terminal 只由 executor 写。"""
        try:
            terminal = self._probe(session_id)
        except Exception:  # noqa: BLE001 - probe 不可读 = 不可判定，不得 fail-open
            return "failed", "probe_unavailable"
        if self._is_terminal(terminal):
            self._sync_state(session_id)
            return self._classify(terminal), None

        body: dict[str, Any] = {}
        if fail:
            body = {
                "terminal_reason": TERMINAL_REASON_FAILED,
                "error_code": CASCADE_CHILD_FAILED,
                "error_details": {"cause": "cascade_child_failed"},
            }
        try:
            status, payload = self._interrupt(session_id, body)
        except Exception:  # noqa: BLE001 - 分片不可达 → 不得视为已停
            return "failed", "interrupt_error"
        if status == 404:
            return "missing", "not_found"
        if status >= 400:
            return "failed", "interrupt_rejected"
        noop = status == 200 and bool((payload or {}).get("noop"))

        deadline = self._clock() + max(0, int(budget_ms))
        while True:
            try:
                terminal = self._probe(session_id)
            except Exception:  # noqa: BLE001
                terminal = None
            if self._is_terminal(terminal):
                self._sync_state(session_id)
                return self._classify(terminal), None
            now = self._clock()
            if now >= deadline:
                break
            step = min(self._poll_interval_ms, max(1, deadline - now))
            try:
                self._sleepus(step / 1000.0)
            except Exception:  # noqa: BLE001 - 注入 sleep 失败也算 stall
                break
        if noop:
            return "missing", "noop_no_terminal"
        return "failed", "stop_timeout"

    def _sync_state(self, session_id: str) -> None:
        try:
            self._state(session_id)
        except Exception:  # noqa: BLE001 - 只是元数据刷新，不能反噬执行结果
            pass

    def _record(
        self, transaction_id: str, session_id: str, outcome: str, cause: Optional[str]
    ) -> None:
        """逐目标结果落库（terminal ref 由 probe 读取；缺失不伪造）。"""
        ref: Optional[dict[str, Any]] = None
        try:
            terminal = self._probe(session_id)
        except Exception:  # noqa: BLE001
            terminal = None
        if isinstance(terminal, Mapping):
            data = terminal.get("data") if isinstance(terminal.get("data"), Mapping) else {}
            ref = {
                "terminal_id": data.get("terminal_id"),
                "terminal_event_id": terminal.get("event_id"),
                "session_id": session_id,
            }
        self.store.record_target_outcome(
            transaction_id, session_id, outcome, terminal_ref=ref, cause=cause
        )

    @staticmethod
    def _is_terminal(terminal: Optional[Mapping[str, Any]]) -> bool:
        return isinstance(terminal, Mapping) and terminal.get("type") == "session.terminal"

    @staticmethod
    def _classify(terminal: Optional[Mapping[str, Any]]) -> str:
        data = terminal.get("data") if isinstance(terminal, Mapping) else None
        reason = data.get("reason") if isinstance(data, Mapping) else None
        if reason in CONFIRMED_REASONS:
            return "confirmed"
        # reason=failed / 缺失 / 未知 → fail-closed（不得 confirmed）。
        return "failed"

    # ---------------------------------------------------------------- ordering
    def _snapshot(self) -> Optional[Mapping[str, Any]]:
        if self._tree_snapshot is None:
            return None
        try:
            return self._tree_snapshot()
        except Exception:  # noqa: BLE001 - 树不可读：使用落库 targets（不重算）
            return None

    def _order(
        self, ordering: str, ids: Iterable[str], tree: Optional[Mapping[str, Any]]
    ) -> list[str]:
        ids = [str(sid) for sid in ids]
        if ordering != "children_first":
            return sorted(ids)
        nodes = self._nodes(tree)
        return sorted(ids, key=lambda sid: (-self._depth(sid, nodes), sid))

    @staticmethod
    def _nodes(tree: Optional[Mapping[str, Any]]) -> dict[str, str]:
        raw = (tree or {}).get("nodes") or {}
        out: dict[str, str] = {}
        for sid, meta in raw.items():
            parent = meta.get("parent") if isinstance(meta, Mapping) else meta
            out[str(sid)] = str(parent) if parent else ""
        return out

    def _depth(self, session_id: str, nodes: Mapping[str, str]) -> int:
        depth = 0
        cursor = nodes.get(session_id) or ""
        seen: set[str] = set()
        while cursor and cursor in nodes and cursor not in seen and depth < len(nodes) + 1:
            seen.add(cursor)
            depth += 1
            cursor = nodes.get(cursor) or ""
        return depth

    def _descendants(
        self, session_id: str, tree: Optional[Mapping[str, Any]]
    ) -> set[str]:
        nodes = self._nodes(tree)
        children: dict[str, list[str]] = {}
        for sid, parent in nodes.items():
            if parent:
                children.setdefault(parent, []).append(sid)
        found: set[str] = set()
        stack = [session_id]
        guard = 0
        limit = len(nodes) + 1
        while stack and guard <= limit * max(1, len(children) + 1):
            guard += 1
            current = stack.pop()
            for kid in sorted(children.get(current, [])):
                if kid == session_id or kid in found:
                    continue
                found.add(kid)
                stack.append(kid)
        return found

    def _remaining(self, total_ms: int, started: int) -> int:
        return max(0, int(total_ms) - (self._clock() - started))

    # ------------------------------------------------------------------ finish
    def _finish(
        self, transaction_id: str, state: str, cause: Optional[str], report: Mapping[str, Any]
    ) -> dict[str, Any]:
        view = self.store.finish(transaction_id, state, cause, report)
        return {
            "claimed": True,
            "transaction_id": transaction_id,
            "state": view.get("state"),
            "cause": view.get("cause"),
            "report": view.get("cascade_report"),
            "outcomes": view.get("target_outcomes"),
            "late_targets": view.get("late_targets"),
        }
