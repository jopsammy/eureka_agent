"""测试用事件面双（FakeEventPort）——**仅限单测**，不得在生产路径启用。

它把 truth_hot_contract@0 §四 的 append 协议、§五 去重/拒绝语义、§七 终态恰好一次
按内存实现，用来验证执行面行为；它不是执行面的一部分，也不是事件账本实现。
"""

from __future__ import annotations

import threading
import time
from typing import Callable

from errors import ExecutionError, EventPlaneUnavailable
from event_port import AppendResult, Envelope, EventPort, Lease, TERMINAL_REASONS, validate_envelope
from ids import new_event_id


def _clean_row(row: dict) -> dict:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def _types_list(types) -> list[str]:
    if types is None:
        return []
    if isinstance(types, str):
        raw = [types]
    else:
        try:
            raw = list(types)
        except TypeError:
            return []
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if isinstance(item, str) and item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


class FakeEventPort(EventPort):
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._events: dict[str, dict] = {}
        self._by_session: dict[str, list[dict]] = {}
        self._last_seq: dict[str, int] = {}
        self._terminal: dict[str, dict] = {}
        # R15 W1-E7：每 run 恰好一次终态（run 键 = 上一 terminal 的 seq；run 1 = 0）。
        self._run_terminal_keys: dict[str, set[int]] = {}
        self._leases: dict[str, Lease] = {}
        self._counter: dict[str, int] = {}
        self._subs: list[Callable[[dict], None]] = []
        self._last_ts = 0
        self._read_rows_total = 0
        self._read_calls_total = 0
        self._counters = {
            "events_appended_total": 0,
            "events_appended_since_start": 0,
            "deduped_total": 0,
            "lease_acquired_total": 0,
            "lease_conflicts_total": 0,
            "terminal_written_total": 0,
        }

    # ---------------------------------------------------------------- clock
    def now_ms(self) -> int:
        with self._lock:
            now = int(time.time() * 1000)
            self._last_ts = max(now, self._last_ts + 1)
            return self._last_ts

    # ------------------------------------------------------------- internals
    def _notify(self, row: dict) -> None:
        for cb in list(self._subs):
            try:
                cb(dict(row))
            except Exception:  # 订阅者故障不得影响落账
                pass

    def _append_locked(self, env: Envelope, *, terminal: bool = False) -> AppendResult:
        sid = env.aggregate_id
        lease = self._leases.get(sid)
        if lease is None:
            raise ExecutionError("EUREKA_FENCING_STALE", "无 lease（不得静默成功）", sid,
                                 {"expected_token": env.fencing_token, "actual_token": None})
        allowed_states = ("active", "draining") if terminal else ("active",)
        if lease.state not in allowed_states:
            raise ExecutionError("EUREKA_FENCING_STALE", f"lease 状态不允许写入: {lease.state}", sid,
                                 {"expected_token": env.fencing_token, "actual_token": lease.fencing_token})
        if lease.fencing_token != env.fencing_token:
            raise ExecutionError("EUREKA_FENCING_STALE", "fencing_token 不匹配（不落账）", sid,
                                 {"expected_token": env.fencing_token, "actual_token": lease.fencing_token})

        eid = env.event_id or new_event_id()
        existing = self._events.get(eid)
        if existing is not None:
            if existing["_payload_key"] == env.payload_key():
                self._counters["deduped_total"] += 1
                return AppendResult(existing["event_id"], existing["aggregate_id"], existing["seq"],
                                    existing["appended_at_ms"], deduped=True)
            raise ExecutionError("EUREKA_EVENT_ID_CONFLICT", "同 event_id 异载荷", sid,
                                 {"event_id": eid})

        latest = self._last_seq.get(sid, -1)
        last_term = self._terminal.get(sid)
        closed = last_term is not None and latest == int(last_term["seq"])
        run_start = (int(last_term["seq"]) if last_term is not None else 0)
        if not terminal:
            # R15 W1-E7（run 级）：关闭态只允许新 run 的 prompt opener；其余仍 409。
            if closed and env.type != "message.user":
                raise ExecutionError("EUREKA_SESSION_TERMINAL", "当前 run 已终态（仅允许新 run 的 prompt）",
                                     sid, {"terminal_event_id": last_term["event_id"]})
        else:
            if closed:
                prev = last_term
                if prev["data"].get("reason") == env.data.get("reason") and \
                        prev["data"].get("interrupt_id") == env.data.get("interrupt_id"):
                    self._counters["deduped_total"] += 1
                    return AppendResult(prev["event_id"], prev["aggregate_id"], prev["seq"],
                                        prev["appended_at_ms"], deduped=True)
                raise ExecutionError("EUREKA_SESSION_TERMINAL", "终态事实第二条（恰好一次）", sid,
                                     {"terminal_event_id": prev["event_id"]})
            if run_start in self._run_terminal_keys.get(sid, set()):
                raise ExecutionError("EUREKA_SESSION_TERMINAL", "本 run 已有终态（每 run 恰好一次）",
                                     sid, {"run_start_seq": run_start})
        if env.expected_seq is not None and int(env.expected_seq) != latest + 1:
            raise ExecutionError("EUREKA_SEQ_GAP", "期望 seq 与账本不符", sid,
                                 {"expected_seq": int(env.expected_seq), "next_seq": latest + 1})

        new_seq = latest + 1
        ts = self.now_ms()
        row = env.to_row(event_id=eid, seq=new_seq, appended_at_ms=ts)
        row["_payload_key"] = env.payload_key()
        self._events[eid] = row
        self._by_session.setdefault(sid, []).append(row)
        self._last_seq[sid] = new_seq
        self._counters["events_appended_total"] += 1
        self._counters["events_appended_since_start"] += 1
        if terminal:
            self._terminal[sid] = row
            self._run_terminal_keys.setdefault(sid, set()).add(run_start)
            self._counters["terminal_written_total"] += 1
        return AppendResult(eid, sid, new_seq, ts, deduped=False)

    # ------------------------------------------------------------ event plane
    def append(self, env: Envelope) -> AppendResult:
        validate_envelope(env)
        with self._lock:
            result = self._append_locked(env)
        if not result.deduped:
            row = dict(self._events[result.event_id])
            row.pop("_payload_key", None)
            self._notify(row)
        return result

    def rewind(self, *, session_id: str, before_seq: int) -> dict:
        """单测双的受控回滚：截断 ``seq >= before_seq`` 的内存事件 + 收敛派生状态。"""
        with self._lock:
            events = list(self._by_session.get(session_id, []))
            created = next((e for e in events if e["type"] == "session.created"), None)
            if created is None:
                raise ExecutionError(
                    "EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
            if isinstance(before_seq, bool) or not isinstance(before_seq, int) \
                    or before_seq <= int(created["seq"]):
                raise ExecutionError("EUREKA_BAD_REQUEST", "before_seq 非法", session_id)
            target = next((e for e in events if int(e["seq"]) == int(before_seq)), None)
            if target is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "before_seq 越界", session_id)
            removed = [e for e in events if int(e["seq"]) >= int(before_seq)]
            kept = [e for e in events if int(e["seq"]) < int(before_seq)]
            for row in removed:
                self._events.pop(row["event_id"], None)
            self._by_session[session_id] = kept
            new_head = int(before_seq) - 1
            self._last_seq[session_id] = new_head
            terminals = [e for e in kept if e["type"] == "session.terminal"]
            if terminals:
                self._terminal[session_id] = terminals[-1]
            else:
                self._terminal.pop(session_id, None)
            run_keys: set[int] = set()
            last_term = None
            for row in kept:
                if row["type"] == "session.terminal":
                    run_keys.add(0 if last_term is None else int(last_term["seq"]))
                    last_term = row
            self._run_terminal_keys[session_id] = run_keys
            self._counters["events_appended_total"] = max(
                0, int(self._counters["events_appended_total"]) - len(removed))
            return {"removed_events": len(removed), "new_head_seq": new_head}

    def purge_session(self, *, session_id: str) -> dict:
        """单测双的整会话物理硬删：抹除内存事件 + 派生状态 + 租约。"""
        with self._lock:
            events = list(self._by_session.get(session_id, []))
            removed = len(events)
            for row in events:
                self._events.pop(row["event_id"], None)
            self._by_session.pop(session_id, None)
            self._last_seq.pop(session_id, None)
            self._terminal.pop(session_id, None)
            self._run_terminal_keys.pop(session_id, None)
            self._leases.pop(session_id, None)
            self._counter.pop(session_id, None)
            self._counters["events_appended_total"] = max(
                0, int(self._counters["events_appended_total"]) - removed)
            return {
                "aggregate_id": session_id,
                "removed_events": removed,
                "already_absent": removed == 0,
            }

    def request_terminal(self, *, session_id: str, fencing_token: int, reason: str,
                         interrupt_id: str | None = None,
                         final_message_id: str | None = None,
                         failed_shard_id: str | None = None,
                         error_code: str | None = None,
                         error_details: dict | None = None,
                         resumable: bool | None = None,
                         run_opener_seq: int | None = None) -> AppendResult:
        if reason not in TERMINAL_REASONS:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"terminal reason 非法: {reason!r}")
        with self._lock:
            next_seq = self._last_seq.get(session_id, -1) + 1
            data = {
                "session_id": session_id,
                "reason": reason,
                "terminal_seq": next_seq,
                "fencing_token": int(fencing_token),
                "interrupt_id": interrupt_id,
                "final_message_id": final_message_id,
                "failed_shard_id": failed_shard_id,
                "error_code": error_code,
                "error_details": error_details,
            }
            # 模块17 四轴：resumable 仅 interrupted 终态携带（add-only；None 时不落键）。
            if resumable is not None:
                data["resumable"] = bool(resumable)
            # L1-A（2026-12-14）：run 身份证 = 开 run 的 message.user seq。
            if run_opener_seq is not None:
                data["run_opener_seq"] = int(run_opener_seq)
            env = Envelope(
                aggregate_id=session_id,
                type="session.terminal",
                data=data,
                fencing_token=int(fencing_token),
                correlation_id=interrupt_id,
            )
            result = self._append_locked(env, terminal=True)
        if not result.deduped:
            row = dict(self._events[result.event_id])
            row.pop("_payload_key", None)
            self._notify(row)
        return result

    # ------------------------------------------------------------------ lease
    def acquire(self, *, session_id: str, executor_id: str, shard_id: str, ttl_ms: int) -> Lease:
        with self._lock:
            now = self.now_ms()
            lease = self._leases.get(session_id)
            if lease is not None and lease.state == "active" and lease.expires_at_ms > now:
                if lease.executor_id == executor_id and lease.shard_id == shard_id:
                    lease = Lease(lease.session_id, lease.executor_id, lease.shard_id,
                                  lease.fencing_token, lease.state, lease.acquired_at_ms,
                                  now + int(ttl_ms), now)
                    self._leases[session_id] = lease
                    return lease
                self._counters["lease_conflicts_total"] += 1
                raise ExecutionError(
                    "EUREKA_LEASE_HELD", "他人持有 active lease（不自动抢锁）", session_id,
                    {"holder_executor_id": lease.executor_id, "holder_shard_id": lease.shard_id,
                     "expires_at_ms": lease.expires_at_ms},
                )
            token = int(self._counter.get(session_id, 0)) + 1
            self._counter[session_id] = token
            lease = Lease(session_id, executor_id, shard_id, token, "active",
                          now, now + int(ttl_ms), now)
            self._leases[session_id] = lease
            self._counters["lease_acquired_total"] += 1
            return lease

    def renew(self, *, session_id: str, executor_id: str, fencing_token: int, ttl_ms: int) -> Lease:
        with self._lock:
            now = self.now_ms()
            lease = self._leases.get(session_id)
            if lease is None or lease.executor_id != executor_id or \
                    lease.fencing_token != int(fencing_token) or lease.state != "active" or \
                    lease.expires_at_ms <= now:
                actual = None if lease is None else lease.fencing_token
                raise ExecutionError("EUREKA_FENCING_STALE", "renew 被拒（token 不匹配或已过期）",
                                     session_id, {"expected_token": int(fencing_token),
                                                  "actual_token": actual})
            lease = Lease(lease.session_id, lease.executor_id, lease.shard_id,
                          lease.fencing_token, lease.state, lease.acquired_at_ms,
                          now + int(ttl_ms), now)
            self._leases[session_id] = lease
            return lease

    def release(self, *, session_id: str, executor_id: str, fencing_token: int) -> Lease:
        with self._lock:
            now = self.now_ms()
            lease = self._leases.get(session_id)
            if lease is None or lease.executor_id != executor_id or \
                    lease.fencing_token != int(fencing_token) or lease.state not in ("active", "draining"):
                actual = None if lease is None else lease.fencing_token
                raise ExecutionError("EUREKA_FENCING_STALE", "release 被拒（token 不匹配）",
                                     session_id, {"expected_token": int(fencing_token),
                                                  "actual_token": actual})
            lease = Lease(lease.session_id, lease.executor_id, lease.shard_id,
                          lease.fencing_token, "released", lease.acquired_at_ms,
                          lease.expires_at_ms, now)
            self._leases[session_id] = lease
            return lease

    def get_lease(self, session_id: str) -> Lease | None:
        with self._lock:
            return self._leases.get(session_id)

    def list_leases(self) -> list[Lease]:
        with self._lock:
            return [self._leases[k] for k in sorted(self._leases)]

    def mark_draining(self, *, session_id: str, executor_id: str, fencing_token: int) -> Lease:
        with self._lock:
            now = self.now_ms()
            lease = self._leases.get(session_id)
            if lease is None or lease.executor_id != executor_id or \
                    lease.fencing_token != int(fencing_token):
                actual = None if lease is None else lease.fencing_token
                raise ExecutionError("EUREKA_FENCING_STALE", "drain 被拒（token 不匹配）",
                                     session_id, {"expected_token": int(fencing_token),
                                                  "actual_token": actual})
            if lease.state == "draining":
                return lease
            if lease.state != "active":
                raise ExecutionError("EUREKA_FENCING_STALE", f"drain 被拒（state={lease.state}）", session_id)
            lease = Lease(lease.session_id, lease.executor_id, lease.shard_id,
                          lease.fencing_token, "draining", lease.acquired_at_ms,
                          lease.expires_at_ms, now)
            self._leases[session_id] = lease
            return lease

    def restore_active(self, *, session_id: str, executor_id: str, fencing_token: int) -> Lease:
        with self._lock:
            now = self.now_ms()
            lease = self._leases.get(session_id)
            if lease is None or lease.executor_id != executor_id or \
                    lease.fencing_token != int(fencing_token) or lease.state != "draining":
                actual = None if lease is None else lease.fencing_token
                raise ExecutionError("EUREKA_FENCING_STALE", "restore 被拒（token 不匹配或状态不符）",
                                     session_id, {"expected_token": int(fencing_token),
                                                  "actual_token": actual})
            lease = Lease(lease.session_id, lease.executor_id, lease.shard_id,
                          lease.fencing_token, "active", lease.acquired_at_ms,
                          lease.expires_at_ms, now)
            self._leases[session_id] = lease
            return lease

    # ------------------------------------------------------------- read plane
    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        with self._lock:
            cursor = int(after_seq)
            if after_event_id:
                ref = self._events.get(after_event_id)
                if ref is None or (session_id is not None
                                   and ref["aggregate_id"] != session_id):
                    raise ExecutionError(
                        "EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于该聚合",
                        session_id, {"event_id": after_event_id})
                cursor = max(cursor, int(ref["seq"]))
            if session_id is not None:
                rows = [r for r in self._by_session.get(session_id, []) if int(r["seq"]) > cursor]
                rows = sorted(rows, key=lambda r: int(r["seq"]))
            else:
                rows = [r for r in self._events.values() if int(r["seq"]) > cursor]
                rows = sorted(rows, key=lambda r: (int(r["appended_at_ms"]), r["aggregate_id"], int(r["seq"])))
            out = []
            for row in rows[: int(limit)]:
                out.append(_clean_row(row))
            self._note_read_locked(len(out))
            return out

    def latest_events_by_type(self, *, session_id: str, types) -> list[dict]:
        wanted = _types_list(types)
        if not wanted:
            self._note_read_locked(0)
            return []
        wanted_set = set(wanted)
        with self._lock:
            rows = self._by_session.get(session_id, [])
            found: dict[str, dict] = {}
            for row in reversed(rows):
                event_type = row.get("type")
                if event_type in wanted_set and event_type not in found:
                    found[event_type] = _clean_row(row)
                    if len(found) == len(wanted_set):
                        break
            out = sorted(found.values(), key=lambda item: int(item.get("seq", -1)))
            self._note_read_locked(len(out))
            return out

    def latest_event(self, *, session_id: str) -> dict | None:
        with self._lock:
            rows = self._by_session.get(session_id, [])
            event = _clean_row(rows[-1]) if rows else None
            self._note_read_locked(0 if event is None else 1)
            return event

    def fetch_events_by_type(self, *, session_id: str, types, after_seq: int = -1,
                             limit: int = 200) -> list[dict]:
        wanted = _types_list(types)
        if not wanted:
            self._note_read_locked(0)
            return []
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            return []
        wanted_set = set(wanted)
        after = int(after_seq)
        with self._lock:
            rows = [
                r for r in self._by_session.get(session_id, [])
                if r.get("type") in wanted_set and int(r.get("seq", -1)) > after
            ]
            rows = sorted(rows, key=lambda item: int(item["seq"]))[:limit]
            out = [_clean_row(row) for row in rows]
            self._note_read_locked(len(out))
            return out

    def get_event(self, *, event_id: str) -> dict | None:
        with self._lock:
            row = self._events.get(event_id)
            event = _clean_row(row) if row is not None else None
            self._note_read_locked(0 if event is None else 1)
            return event

    def read_stats(self) -> dict:
        with self._lock:
            return {
                "read_rows_total": self._read_rows_total,
                "read_calls_total": self._read_calls_total,
            }

    def _note_read_locked(self, rows: int) -> None:
        with self._lock:
            self._read_calls_total += 1
            self._read_rows_total += max(0, int(rows))

    def subscribe(self, callback: Callable[[dict], None]) -> Callable[[], None]:
        with self._lock:
            self._subs.append(callback)

        def _unsub() -> None:
            with self._lock:
                if callback in self._subs:
                    self._subs.remove(callback)

        return _unsub

    def events_for(self, session_id: str) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._by_session.get(session_id, [])]

    def terminal_count(self, session_id: str) -> int:
        with self._lock:
            return sum(1 for r in self._by_session.get(session_id, []) if r["type"] == "session.terminal")

    def counters(self) -> dict:
        with self._lock:
            snapshot = dict(self._counters)
            snapshot["queue_depth"] = 0
            snapshot["queue_depth_max"] = self._counters.get("queue_depth_max", 0)
            snapshot["rejected_total"] = self._counters.get("rejected_total", 0)
            snapshot["terminal_total"] = self._counters["terminal_written_total"]
            return snapshot


def assert_fake_is_test_only(env: dict | None = None) -> None:
    """生产路径防护：显式使用 Fake 时必须有测试授权标志。"""
    import os

    env = dict(os.environ if env is None else env)
    if str(env.get("EUREKA_ALLOW_FAKE_EVENT_PLANE", "")).strip() != "1":
        raise EventPlaneUnavailable(
            "FakeEventPort 仅限单测；生产路径须设置 EUREKA_ALLOW_FAKE_EVENT_PLANE=1 才允许显式启用"
        )
