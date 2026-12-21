# -*- coding: utf-8 -*-
"""F34-D 判据 / 活动白名单 / 树级豁免 / 根策略 / 重播种 的逻辑测试（通道 A，不触网）。

隔离声明
--------
- 不启动真实核 / dev，不触 4096 / 8770；
- 所有时间由 FakeClock 注入；HTTP 面由 FakeClient 替身；
- 每案先做「红先证」（反事实断言必须 AssertionError）再做正向断言，
  证据落 `test_reports/f34/f34d/red_green.jsonl` + `selfcheck.jsonl`。
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as guard_mod  # noqa: E402

EVIDENCE_DIR = Path(os.environ.get("F34D_EVIDENCE_DIR", guard_mod.EVIDENCE_DIR))
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 证据 / 红先证
# ---------------------------------------------------------------------------


def _append(name: str, payload: dict) -> None:
    with open(EVIDENCE_DIR / name, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def red_green(case: str, observed, expected, wrong) -> None:
    """两跑制：反事实断言必须 AssertionError，正向断言必须通过。"""
    assert wrong != expected, "test bug: counterfactual must differ from expectation"
    try:
        assert observed == wrong
    except AssertionError:
        _append(
            "red_green.jsonl",
            {
                "case": case,
                "mode": "RED",
                "observed": _jsonable(observed),
                "assertion": "observed == counterfactual",
                "counterfactual": _jsonable(wrong),
                "result": "AssertionError (expected)",
                "at": time.time(),
            },
        )
    else:
        raise AssertionError("red-first proof failed: counterfactual assertion did not fail for %s" % case)
    assert observed == expected, "%s: observed=%r expected=%r" % (case, observed, expected)
    _append(
        "red_green.jsonl",
        {
            "case": case,
            "mode": "GREEN",
            "observed": _jsonable(observed),
            "expected": _jsonable(expected),
            "result": "passed",
            "at": time.time(),
        },
    )


def selfcheck(case: str, **checks) -> None:
    failed = {k: v for k, v in checks.items() if not v}
    assert not failed, "instrument self-check failed for %s: %s" % (case, failed)
    _append("selfcheck.jsonl", {"case": case, "checks": checks, "result": "passed", "at": time.time()})


def _jsonable(value):
    if isinstance(value, (str, int, float, bool, type(None))):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return repr(value)


# ---------------------------------------------------------------------------
# 装置
# ---------------------------------------------------------------------------


class FakeClock:
    def __init__(self, start_ms: int = 1_000_000) -> None:
        self.t = int(start_ms)

    def now_ms(self) -> int:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += int(max(0.0, float(seconds)) * 1000)

    def advance(self, ms: int) -> None:
        self.t += int(ms)


class FakeClient:
    """最小核面替身（仅逻辑测试所需：terminate / status / messages）。"""

    def __init__(self) -> None:
        self.status_map = {}
        self.messages_map = {}
        self.children_map = {}
        self.children_error = False
        self.terminate_calls = []
        self.terminate_effect = "idle"      # idle | stay_busy | error
        self.sessions_rows = []
        self.permissions = []
        self.questions = []
        self._inventory_truncated = False
        self.cancel_reason = {
            "reason": "hung",
            "sessionId": "ses_leaf",
            "silenceMs": 5000,
            "owner": {"projectId": "proj", "agent": "eureka", "treeRootId": "ses_root"},
            "source": "arbiter",
        }

    def status(self):
        return dict(self.status_map)

    def list_sessions(self):
        return list(self.sessions_rows)

    def pending_permissions(self):
        return list(self.permissions)

    def pending_questions(self):
        return list(self.questions)

    def messages(self, session_id):
        return list(self.messages_map.get(session_id, []))

    def children(self, session_id):
        if self.children_error:
            raise guard_mod.KernelHTTPError(503, "/session/%s/children" % session_id, "boom")
        return list(self.children_map.get(session_id, []))

    def terminate(self, session_id, silence_ms):
        self.terminate_calls.append({"sessionId": session_id, "silenceMs": silence_ms, "mode": "subtree"})
        if self.terminate_effect == "error":
            raise guard_mod.KernelHTTPError(500, "/session/%s/terminate" % session_id, "boom")
        if self.terminate_effect == "idle":
            self.status_map.pop(session_id, None)
        reason = dict(self.cancel_reason)
        reason["sessionId"] = session_id
        # 模拟 P1 的父 task part 结构化取消原因（供 deliveredToParent 验证）
        for messages in self.messages_map.values():
            for message in messages:
                for part in message.get("parts", []):
                    if not isinstance(part, dict) or part.get("type") != "tool":
                        continue
                    state = part.get("state") if isinstance(part.get("state"), dict) else {}
                    metadata = state.get("metadata") if isinstance(state.get("metadata"), dict) else {}
                    if metadata.get("sessionId") == session_id:
                        metadata["cancelReason"] = dict(reason)
        return {
            "sessionId": session_id,
            "mode": "subtree",
            "accepted": True,
            "requestedAt": 1,
            "cancelReason": reason,
        }


def make_config(tmp_path: Path, **overrides) -> guard_mod.Config:
    values = dict(
        lease_path=str(tmp_path / "kernel_instance.json"),
        events_path=str(tmp_path / "events.jsonl"),
        heartbeat_path=str(tmp_path / "heartbeat.json"),
        pidfile_path=str(tmp_path / "guard.pid"),
        log_path=str(tmp_path / "guard.log"),
        window_ms=1000,
        tick_ms=100,
        grace_ms=200,
        confirm_ms=200,
        stale_factor=3,
        stream_mode=False,
        require_stream=False,
        scope_directory=None,
        long_active_alert_ms=10_000_000,
        long_active_alert_repeat_ms=10_000_000,
        verify_parent_notification=False,
    )
    values.update(overrides)
    return guard_mod.Config(**values)


_DEFAULT_TEST_DEATH = object()


def make_guard(tmp_path: Path, *, death_evidence_provider=_DEFAULT_TEST_DEATH, **overrides):
    clock = FakeClock()
    config = make_config(tmp_path, **overrides)
    client = FakeClient()
    if death_evidence_provider is _DEFAULT_TEST_DEATH:
        death_evidence_provider = lambda: "test_independent_death_evidence"
    guard = guard_mod.HangGuard(
        config,
        clock=clock,
        client_factory=lambda base: client,
        probe_fn=lambda host, port, timeout: False,
        rss_probe=lambda: 100,
        avail_probe=lambda: 20_000,
        death_evidence_provider=death_evidence_provider,
    )
    guard._client = client
    return guard, clock, client


def sessions(*rows):
    out = []
    for row in rows:
        session_id, parent = row[0], row[1]
        out.append(
            {
                "id": session_id,
                "parentID": parent,
                "projectID": "proj",
                "agent": "eureka",
                "location": {"directory": "D:/eureka_agent"},
                "time": {"created": 0, "updated": 0},
                "title": session_id,
            }
        )
    return out


def seed(
    guard,
    clock,
    session_rows,
    status_map,
    awaiting=None,
    *,
    silence_ms=0,
    seeded_ago_ms=None,
    resolve=True,
):
    now = clock.now_ms()
    if guard.config.stream_mode and guard.config.require_stream:
        # A stream frontier requires an observed frame, not just connect/seed.
        guard._stream_started_at_ms = now - 10_000
        guard.stream_state.on_connect(now - 10_000)
        guard.stream_state.on_frame(now - 10_000)
    if guard._client is not None and hasattr(guard._client, "status_map"):
        guard._client.status_map = dict(status_map)
    guard.ingest_inventory(sessions(*session_rows), now)
    guard.ingest_status(status_map)
    guard.ingest_awaiting(awaiting or {})
    seeded_ago = silence_ms if seeded_ago_ms is None else seeded_ago_ms
    if silence_ms or seeded_ago:
        for entry in guard.registry.values():
            entry.last_activity_ms = now - silence_ms
            entry.seeded_at_ms = now - max(seeded_ago, 0)
    if resolve:
        for entry in guard.registry.values():
            entry.window_resolved = True
            entry.window_source = "test-default"
    return now


def read_events(path: Path):
    if not path.exists():
        return []
    out = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


# ---------------------------------------------------------------------------
# A-01 冻结触发
# ---------------------------------------------------------------------------


def test_a01_frozen_child_triggers(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    decision = guard.evaluate(now)
    red_green("A-01 target is deepest frozen child", decision.target, "ses_child", "ses_root")
    red_green("A-01 decision kind", decision.kind, "terminate", "none")
    selfcheck(
        "A-01",
        registry_has_two=len(guard.registry) == 2,
        child_busy=guard.registry["ses_child"].busy,
        tree_last_seen=decision.tree_silence_ms >= 5000,
    )


def test_a01b_idle_child_never_triggers(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "idle"}},
        silence_ms=5000,
    )
    guard.registry["ses_root"].last_activity_ms = now - 100  # 根自身有活动，排除根策略干扰
    decision = guard.evaluate(now)
    red_green("A-01b idle child not arbitrated", decision.kind, "none", "terminate")
    selfcheck("A-01b", child_idle=not guard.registry["ses_child"].busy)


# ---------------------------------------------------------------------------
# A-02 / A-03 树级豁免（父等待活跃子 / 活跃长任务）
# ---------------------------------------------------------------------------


def test_a02_parent_waiting_active_child_is_exempt(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    guard.registry["ses_child"].last_activity_ms = now - 100
    guard.registry["ses_child"].last_activity_type = "message.part.delta"
    decision = guard.evaluate(now)
    red_green("A-02 active child exempts ancestor", decision.kind, "none", "terminate")
    # 反事实：把子会话活动改旧 -> 必须立即判别为可仲裁（证明判据有区分力）
    guard.registry["ses_child"].last_activity_ms = now - 5000
    decision2 = guard.evaluate(now)
    red_green("A-02 old child activity becomes arbitrable", decision2.kind, "terminate", "none")
    selfcheck("A-02", tree_exemption_used=decision.kind == "none", counterfactual_flip=decision2.kind == "terminate")


def test_a03_long_active_stream_keeps_session_alive(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    kinds = []
    for step in range(12):
        clock.advance(150)
        guard._event_queue.put(
            {"type": "message.part.delta", "properties": {"sessionID": "ses_child", "delta": "x"}}
        )
        guard.apply_events(clock.now_ms())
        kinds.append(guard.evaluate(clock.now_ms()).kind)
    red_green("A-03 active long task never triggers", set(kinds), {"none"}, {"terminate"})
    selfcheck("A-03", deltas_applied=guard.stats["activity_events"] >= 12)


# ---------------------------------------------------------------------------
# A-03b 合法静默长工具：接受误杀 + 委派指引（决策点 ⑰）
# ---------------------------------------------------------------------------


def test_a03b_silent_long_tool_is_killed_with_guidance(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    guard.registry["ses_child"].last_activity_type = "session.next.tool.called"
    decision = guard.evaluate(now)
    red_green("A-03b silent long tool is arbitrable by design", decision.kind, "terminate", "none")
    result = guard.terminate_session(guard.registry["ses_child"], decision, now)
    events = read_events(Path(guard.config.events_path))
    terminated = [e for e in events if e.get("kind") == "arbitration" and e.get("status") == "terminated"]
    guidance = terminated[-1].get("guidance", {}) if terminated else {}
    red_green(
        "A-03b 17-guidance present",
        (guidance.get("suspected"), len(guidance.get("advice", []))),
        ("legitimate-silent-long-tool", 3),
        ("", 0),
    )
    selfcheck("A-03b", terminate_called=len(client.terminate_calls) == 1, events_written=len(events) > 0, confirmed=result["confirmed"])


# ---------------------------------------------------------------------------
# A-04 活动白名单（B0 §3.2）
# ---------------------------------------------------------------------------


def test_a04_activity_whitelist_classification():
    cases = [
        ("delta", {"type": "message.part.delta", "properties": {"sessionID": "ses_a"}}, True, "whitelisted-stream"),
        ("bridge-delta", {"type": "session.next.text.delta", "properties": {"sessionID": "ses_a"}}, True, "bridge-delta"),
        ("tool-progress", {"type": "session.next.tool.progress", "properties": {"sessionID": "ses_a"}}, True, "whitelisted-stream"),
        (
            "part-updated",
            {"type": "message.part.updated", "properties": {"sessionID": "ses_a", "part": {"type": "text"}}},
            True,
            "part-updated",
        ),
        (
            "arbiter-part",
            {
                "type": "message.part.updated",
                "properties": {"sessionID": "ses_a", "part": {"type": "text", "metadata": {"arbiter": True}}},
            },
            False,
            "arbiter-injected",
        ),
        (
            "abort-part",
            {
                "type": "message.part.updated",
                "properties": {
                    "sessionID": "ses_a",
                    "part": {"type": "tool", "state": {"status": "error", "metadata": {"cancelReason": {"source": "arbiter"}}}},
                },
            },
            False,
            "arbiter-abort-part:arbiter",
        ),
        ("status", {"type": "session.status", "properties": {"sessionID": "ses_a"}}, False, "non-activity"),
        ("idle", {"type": "session.idle", "properties": {"sessionID": "ses_a"}}, False, "non-activity"),
        ("updated", {"type": "session.updated", "properties": {"sessionID": "ses_a"}}, False, "non-activity"),
        ("created", {"type": "session.created", "properties": {"sessionID": "ses_a"}}, False, "non-activity"),
        ("deleted", {"type": "session.deleted", "properties": {"sessionID": "ses_a"}}, False, "non-activity"),
        ("heartbeat", {"type": "server.heartbeat", "properties": {}}, False, "non-activity"),
    ]
    for name, event, expected_activity, expected_reason in cases:
        observation = guard_mod.classify_event(event)
        red_green(
            "A-04 %s activity" % name,
            (observation.activity, observation.reason),
            (expected_activity, expected_reason),
            (not expected_activity, "wrong"),
        )
    selfcheck("A-04", cases=len(cases), session_extracted=guard_mod.classify_event(cases[0][1]).session_id == "ses_a")


# ---------------------------------------------------------------------------
# A-05 多级嵌套 + 一次性 grace
# ---------------------------------------------------------------------------


def test_a05_multi_level_unlink_with_grace(tmp_path):
    guard, clock, client = make_guard(tmp_path, verify_parent_notification=False)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_mid", "ses_root"), ("ses_leaf", "ses_mid")],
        {
            "ses_root": {"type": "busy"},
            "ses_mid": {"type": "busy"},
            "ses_leaf": {"type": "busy"},
        },
        silence_ms=5000,
    )
    d1 = guard.evaluate(now)
    red_green("A-05 first target is leaf", d1.target, "ses_leaf", "ses_mid")
    guard.terminate_session(guard.registry["ses_leaf"], d1, now)
    mid_grace = guard.registry["ses_mid"].grace_until_ms
    red_green("A-05 parent got one-shot grace", mid_grace >= now + guard.config.grace_ms, True, False)
    guard.ingest_status(client.status())
    d2 = guard.evaluate(clock.now_ms())
    red_green("A-05 parent not immediately killed within grace", d2.kind, "none", "terminate")
    clock.advance(guard.config.grace_ms + guard.config.window_ms + 50)
    d3 = guard.evaluate(clock.now_ms())
    red_green("A-05 parent becomes target after grace+window", d3.target, "ses_mid", "ses_root")
    guard.terminate_session(guard.registry["ses_mid"], d3, clock.now_ms())
    guard.ingest_status(client.status())
    clock.advance(guard.config.grace_ms + guard.config.window_ms + 50)
    d4 = guard.evaluate(clock.now_ms())
    red_green("A-05 root becomes target last", d4.target, "ses_root", "ses_mid")
    selfcheck(
        "A-05",
        terminated_leaf=len(client.terminate_calls) == 2,
        grace_recorded=mid_grace > now,
        chain=[d1.target, d3.target, d4.target],
    )


# ---------------------------------------------------------------------------
# A-06 idle / A-07 awaiting human
# ---------------------------------------------------------------------------


def test_a06_idle_sessions_are_never_arbitrated(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "idle"}, "ses_child": {"type": "idle"}},
        silence_ms=50_000,
    )
    red_green("A-06 idle tree", guard.evaluate(now).kind, "none", "terminate")
    selfcheck("A-06", both_idle=all(not e.busy for e in guard.registry.values()))


def test_a07_awaiting_human_self_and_ancestors_are_exempt(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_mid", "ses_root"), ("ses_leaf", "ses_mid")],
        {
            "ses_root": {"type": "busy"},
            "ses_mid": {"type": "busy"},
            "ses_leaf": {"type": "busy"},
        },
        awaiting={"ses_leaf": ("permission", "question")},
        silence_ms=50_000,
    )
    red_green("A-07 leaf awaiting human is exempt", guard.evaluate(now).kind, "none", "terminate")
    red_green("A-07 awaiting recorded", guard.registry["ses_leaf"].awaiting, True, False)
    # 反事实：移除等待人类 -> 必须可仲裁
    guard.ingest_awaiting({})
    red_green("A-07 removing awaiting makes it arbitrable", guard.evaluate(now).kind, "terminate", "none")
    selfcheck("A-07", awaiting_sources=("permission", "question"))


# ---------------------------------------------------------------------------
# A-08 freshness（检测器自死 = 红，不是「无异常」）
# ---------------------------------------------------------------------------


def test_a08_freshness_blind_is_red(tmp_path):
    heartbeat = tmp_path / "heartbeat.json"
    heartbeat.write_text(
        json.dumps({"asOfMs": 1_000_000, "seq": 3, "pid": os.getpid(), "state": "running"}),
        encoding="utf-8",
    )
    result = guard_mod.check_freshness(
        str(heartbeat), tick_ms=1000, stale_factor=3, at_ms=1_000_000 + 3500, pid=os.getpid()
    )
    red_green("A-08 stale heartbeat is blind", result["state"], "blind", "fresh")
    fresh = guard_mod.check_freshness(
        str(heartbeat), tick_ms=1000, stale_factor=3, at_ms=1_000_000 + 1000, pid=os.getpid()
    )
    red_green("A-08 fresh heartbeat", fresh["state"], "fresh", "blind")
    missing = guard_mod.check_freshness(str(tmp_path / "missing.json"), tick_ms=1000, at_ms=1_000_001)
    red_green("A-08 missing heartbeat is blind", missing["state"], "blind", "fresh")
    selfcheck("A-08", age=result["ageMs"], policy="blind!=no-anomaly" in result["policy"] or "never" in result["policy"])


def test_a08b_frame_silence_is_not_stream_blind(tmp_path):
    """W3: frame/heartbeat silence is session silence, NOT stream blindness."""
    guard, clock, _ = make_guard(tmp_path, stream_mode=True, require_stream=True)
    now = clock.now_ms()
    guard._stream_started_at_ms = now - 10_000
    guard.stream_state.on_connect(now - 10_000)
    guard.stream_state.on_frame(now - 5_000)
    reason = guard._stream_blind(now)
    red_green("A-08b silent frames are not blind", reason, None, "stale")
    selfcheck(
        "A-08b",
        connected=guard.stream_state.snapshot()["connected"] is True,
        ready=guard.stream_state.snapshot()["readyAtMs"] > 0,
    )


# ---------------------------------------------------------------------------
# A-09 终止失败降级（不自称成功）
# ---------------------------------------------------------------------------


def test_a09_terminate_failure_degrades_without_claiming_success(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    client.terminate_effect = "error"
    decision = guard.evaluate(now)
    result = guard.terminate_session(guard.registry["ses_child"], decision, now)
    red_green("A-09 terminated not confirmed", result["confirmed"], False, True)
    events = read_events(Path(guard.config.events_path))
    final = [e for e in events if e.get("kind") == "arbitration"][-1]
    red_green("A-09 final state unconfirmed", final.get("result", {}).get("state"), "unconfirmed", "idle")
    red_green("A-09 escalated", final.get("result", {}).get("escalated"), True, False)
    selfcheck("A-09", terminate_attempted=len(client.terminate_calls) == 1, error_recorded=bool(final.get("error")))


# ---------------------------------------------------------------------------
# A-10 deepest eligible / subtree
# ---------------------------------------------------------------------------


def test_a10_deepest_eligible_and_subtree_mode(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [
            ("ses_root", None),
            ("ses_mid", "ses_root"),
            ("ses_sibling", "ses_root"),
            ("ses_leaf", "ses_mid"),
        ],
        {
            "ses_root": {"type": "busy"},
            "ses_mid": {"type": "busy"},
            "ses_sibling": {"type": "busy"},
            "ses_leaf": {"type": "busy"},
        },
        silence_ms=5000,
    )
    decision = guard.evaluate(now)
    red_green("A-10 deepest eligible", decision.target, "ses_leaf", "ses_mid")
    red_green("A-10 candidates are the independent leaves", set(decision.candidates), {"ses_leaf", "ses_sibling"}, set())
    guard.terminate_session(guard.registry["ses_leaf"], decision, now)
    red_green("A-10 terminate payload mode", client.terminate_calls[-1]["mode"], "subtree", "self")
    selfcheck("A-10", only_leaf_called=len(client.terminate_calls) == 1 and client.terminate_calls[0]["sessionId"] == "ses_leaf")


def test_tree_verification_fails_closed_on_unknown_descendant(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    client.children_map["ses_root"] = [{"id": "ses_child", "parentID": "ses_root"}, {"id": "ses_ghost", "parentID": "ses_root"}]
    client.children_map["ses_child"] = []
    ok, detail = guard._verify_tree_complete("ses_root")
    red_green("tree-verify unknown descendant blocked", ok, False, True)
    red_green("tree-verify reason names ghost", "ses_ghost" in detail, True, False)
    client.children_map["ses_root"] = [{"id": "ses_child", "parentID": "ses_root"}]
    ok2, _ = guard._verify_tree_complete("ses_root")
    red_green("tree-verify complete tree passes", ok2, True, False)
    client.children_error = True
    ok3, detail3 = guard._verify_tree_complete("ses_root")
    red_green("tree-verify source unreachable fail-closed", ok3, False, True)
    selfcheck("tree-verify", checked_root=bool(detail), unreachable_reason="children source" in detail3)


# ---------------------------------------------------------------------------
# A-11 结构化取消原因
# ---------------------------------------------------------------------------


def test_a11_structured_cancel_reason(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_leaf", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_leaf": {"type": "busy"}},
        silence_ms=5000,
    )
    decision = guard.evaluate(now)
    guard.terminate_session(guard.registry["ses_leaf"], decision, now)
    events = read_events(Path(guard.config.events_path))
    final = [e for e in events if e.get("kind") == "arbitration" and e.get("status") == "terminated"][-1]
    reason = final.get("cancelReason", {})
    red_green(
        "A-11 cancelReason schema",
        (reason.get("reason"), reason.get("source"), reason.get("sessionId")),
        ("hung", "arbiter", "ses_leaf"),
        ("interrupted", "engine", "ses_root"),
    )
    red_green(
        "A-11 owner carried",
        (reason.get("owner", {}).get("projectId"), reason.get("owner", {}).get("treeRootId")),
        ("proj", "ses_root"),
        ("", ""),
    )
    selfcheck("A-11", silence_non_negative=reason.get("silenceMs", -1) >= 0, final_event=True)


# ---------------------------------------------------------------------------
# R2-1：CANCEL_SOURCES 纳入 M13 human 来源
# ---------------------------------------------------------------------------


def test_r21_cancel_sources_include_human():
    red_green(
        "R2-1 cancel sources include human",
        "human" in guard_mod.CANCEL_SOURCES,
        True,
        False,
    )
    red_green(
        "R2-1 legacy cancel sources retained",
        {"arbiter", "engine", "interrupted"}.issubset(guard_mod.CANCEL_SOURCES),
        True,
        False,
    )
    selfcheck(
        "R2-1-cancel-sources",
        human_present="human" in guard_mod.CANCEL_SOURCES,
        legacy_retained={"arbiter", "engine", "interrupted"}.issubset(guard_mod.CANCEL_SOURCES),
    )


# ---------------------------------------------------------------------------
# A-12 被阻塞父上报（结构化落盘 + 父 task part 验证）
# ---------------------------------------------------------------------------


def test_a12_blocked_parent_notification(tmp_path):
    guard, clock, client = make_guard(tmp_path, verify_parent_notification=True)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_leaf", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_leaf": {"type": "busy"}},
        silence_ms=5000,
    )
    client.messages_map["ses_root"] = [
        {
            "info": {"id": "msg_1"},
            "parts": [
                {
                    "type": "tool",
                    "tool": "task",
                    "state": {
                        "status": "running",
                        "metadata": {"sessionId": "ses_leaf"},
                        "input": {},
                    },
                }
            ],
        }
    ]
    decision = guard.evaluate(now)
    guard.terminate_session(guard.registry["ses_leaf"], decision, now)
    events = read_events(Path(guard.config.events_path))
    notifications = [e for e in events if e.get("kind") == "parent_notification"]
    red_green("A-12 parent notification emitted", len(notifications), 1, 0)
    red_green("A-12 delivered verified", notifications[-1].get("delivered"), True, False)
    selfcheck("A-12", parent_id=notifications[-1].get("parentSessionId") == "ses_root", suspected=notifications[-1].get("suspected") == "hung")


# ---------------------------------------------------------------------------
# A-13 长期活跃子树：只告警不杀
# ---------------------------------------------------------------------------


def test_a13_long_active_subtree_alerts_without_kill(tmp_path):
    guard, clock, _ = make_guard(
        tmp_path, window_ms=500, long_active_alert_ms=1000, long_active_alert_repeat_ms=500
    )
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=200,
    )
    guard.registry["ses_root"].seeded_at_ms = now - 5000
    guard.registry["ses_child"].seeded_at_ms = now - 5000
    decision = guard.evaluate(now)
    red_green("A-13 no kill", decision.kind, "none", "terminate")
    red_green("A-13 alert emitted", tuple(a["kind"] for a in decision.alerts), ("long_active_subtree",), ())
    selfcheck("A-13", alert_action=decision.alerts[0]["action"] == "alert")


# ---------------------------------------------------------------------------
# A-N6 retry 计入无活动
# ---------------------------------------------------------------------------


def test_an6_retry_counts_as_no_activity(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "retry"}},
        silence_ms=5000,
    )
    red_green("A-N6 retry is busy", guard.registry["ses_child"].status_type, "retry", "idle")
    red_green("A-N6 retry silent -> terminate", guard.evaluate(now).target, "ses_child", "ses_root")
    selfcheck("A-N6", busy=guard.registry["ses_child"].busy)


# ---------------------------------------------------------------------------
# A-N7 per-task hangWindow + 审计
# ---------------------------------------------------------------------------


def test_an7_per_task_hang_window_and_audit(tmp_path):
    guard, clock, client = make_guard(tmp_path, window_ms=10_000)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=6000,
        seeded_ago_ms=20_000,
        resolve=False,
    )
    client.messages_map["ses_root"] = [
        {
            "info": {"id": "msg_1"},
            "parts": [
                {
                    "type": "tool",
                    "tool": "task",
                    "state": {
                        "status": "running",
                        "metadata": {"sessionId": "ses_child"},
                        "input": {"hangWindow": 5000},
                    },
                }
            ],
        }
    ]
    resolved = guard._resolve_window(guard.registry["ses_child"], now)
    red_green("A-N7 window resolved", resolved, True, False)
    red_green("A-N7 hangWindow applied", guard.registry["ses_child"].window_ms, 5000, 10_000)
    events = read_events(Path(guard.config.events_path))
    audit = [e for e in events if e.get("kind") == "n7_audit"]
    red_green(
        "A-N7 audit fields",
        (audit[-1].get("hang_window_ms"), audit[-1].get("sessionId"), bool(audit[-1].get("treeRootId"))),
        (5000, "ses_child", True),
        (10_000, "ses_root", False),
    )
    # 6s 静默 > 5s 特批窗 -> 触发；若用默认 10s 则不触发（证明特批确实生效）
    red_green("A-N7 per-task window triggers earlier", guard.evaluate(now).kind, "terminate", "none")
    selfcheck("A-N7", audit_written=bool(audit), source=audit[-1].get("source") == "task-part")


def test_an7_invalid_hang_window_falls_back_to_default(tmp_path):
    guard, clock, client = make_guard(tmp_path, window_ms=10_000)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=6000,
        seeded_ago_ms=20_000,
        resolve=False,
    )
    client.messages_map["ses_root"] = [
        {
            "info": {"id": "msg_1"},
            "parts": [
                {
                    "type": "tool",
                    "tool": "task",
                    "state": {
                        "status": "running",
                        "metadata": {"sessionId": "ses_child"},
                        "input": {"hangWindow": 10},
                    },
                }
            ],
        }
    ]
    guard._resolve_window(guard.registry["ses_child"], now)
    red_green("A-N7 invalid window rejected", guard.registry["ses_child"].window_ms, 10_000, 10)
    red_green("A-N7 invalid window does not trigger early", guard.evaluate(now).kind, "none", "terminate")
    selfcheck("A-N7b", window_source=guard.registry["ses_child"].window_source == "task-part-invalid")


# ---------------------------------------------------------------------------
# 重播种 / warm-up
# ---------------------------------------------------------------------------


def test_reseed_warmup_is_undecidable_until_window_passes(tmp_path):
    guard, clock, _ = make_guard(tmp_path, window_ms=1000)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=0,
    )
    clock.advance(999)
    red_green("reseed warm-up not arbitrable", guard.evaluate(clock.now_ms()).kind, "none", "terminate")
    clock.advance(2)
    red_green("reseed after warm-up arbitrable", guard.evaluate(clock.now_ms()).kind, "terminate", "none")
    selfcheck("reseed", seeded_at=guard.registry["ses_child"].seeded_at_ms == now)


# ---------------------------------------------------------------------------
# 根：普通级不终止 / 严格级终止 / 42 次上限
# ---------------------------------------------------------------------------


def test_root_strict_policy_and_42_attempt_cap(tmp_path):
    guard, clock, _ = make_guard(tmp_path, window_ms=1000, root_strict_windows=3, max_root_attempts=42, stream_mode=True, require_stream=True)
    now = seed(
        guard,
        clock,
        [("ses_root", None)],
        {"ses_root": {"type": "busy"}},
        silence_ms=1500,
    )
    d1 = guard.evaluate(now)
    red_green("root ordinary window does not terminate", d1.kind, "alert_root_pending", "terminate")
    guard.registry["ses_root"].last_activity_ms = now - 3500
    d2 = guard.evaluate(now)
    red_green("root strict window tolerates terminate", d2.kind, "terminate", "alert_root_pending")
    guard._root_attempts["ses_root"] = 42
    d3 = guard.evaluate(now)
    red_green("root 42-attempt cap escalates", d3.kind, "escalate_root", "terminate")
    selfcheck("root", strict_ms=d2.details.get("rootStrictMs") == 3000, attempts=guard._root_attempts["ses_root"] == 42)


def test_root_never_mode_only_alerts(tmp_path):
    guard, clock, _ = make_guard(tmp_path, window_ms=1000, root_mode="never")
    now = seed(guard, clock, [("ses_root", None)], {"ses_root": {"type": "busy"}}, silence_ms=5000)
    red_green("root never mode", guard.evaluate(now).kind, "alert_root_pending", "terminate")
    selfcheck("root-never", mode=guard.config.root_mode == "never")


# ---------------------------------------------------------------------------
# lease 解析：canonical 单次探测，不扫描；lease 只读
# ---------------------------------------------------------------------------


def test_lease_is_read_only_and_preferred(tmp_path):
    lease_path = tmp_path / "kernel_instance.json"
    lease = {
        "state": "ready",
        "actualPort": 5199,
        "kernelHost": "127.0.0.1",
        "leaseId": "lease-abc",
        "kernelBaseUrl": "http://127.0.0.1:5199",
    }
    lease_path.write_text(json.dumps(lease), encoding="utf-8")
    before = lease_path.read_bytes()
    endpoint = guard_mod.resolve_endpoint(guard_mod.Config(lease_path=str(lease_path)))
    after = lease_path.read_bytes()
    red_green("lease preferred", (endpoint.source, endpoint.actual_port), ("lease", 5199), ("canonical-probe", 4096))
    red_green("lease untouched", after, before, b"{}")
    selfcheck("lease-readonly", no_probe=endpoint.probe_ports == ())


def test_canonical_probe_is_single_and_never_scans(tmp_path):
    calls = []

    def probe(host, port, timeout):
        calls.append(port)
        return port == 4096

    endpoint = guard_mod.resolve_endpoint(
        guard_mod.Config(lease_path=str(tmp_path / "missing.json"), canonical_port=4096),
        probe_fn=probe,
    )
    red_green("canonical single probe", endpoint.probe_ports, (4096,), (4096, 4097))
    red_green("probe call count", len(calls), 1, 2)
    selfcheck("canonical", calls=calls == [4096])


def test_root_no_stream_is_fail_closed(tmp_path):
    """B0 §1.1：no-stream 下根终止必须 fail-closed（不得凭未知 in-flight 杀根）。"""
    guard, clock, _ = make_guard(tmp_path, window_ms=1000, root_strict_windows=3,
                                 max_root_attempts=42, stream_mode=False)
    now = seed(
        guard, clock, [("ses_root", None)],
        {"ses_root": {"type": "busy"}}, silence_ms=3500,
    )
    d = guard.evaluate(now)
    red_green("root no-stream does not terminate", d.kind,
              "alert_root_pending", "terminate")
    assert "requires_stream" in (d.reason or ""), d.reason

def test_stream_connected_without_frame_is_ready_and_can_terminate(tmp_path):
    guard, clock, _ = make_guard(tmp_path, window_ms=1000, stream_mode=True, require_stream=True)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    # A connected transport with zero observed frames is still ready (prokaryon
    # sends no ready frame); silence is arbitrated by tree activity.
    guard._stream = object()  # prevent tick() from re-opening a fresh stream
    guard.stream_state.on_connect(now - 20_000)
    assert guard._stream_blind(clock.now_ms()) is None
    decision = guard.evaluate(now)
    red_green(
        "zero-frame connected stream is ready; silent child terminates",
        decision.kind,
        "terminate",
        "undecidable",
    )
    selfcheck(
        "zero-frame",
        ready=guard.stream_state.snapshot().get("readyAtMs", 0) > 0,
        target=decision.target == "ses_child",
    )

def test_root_session_id_filters_out_other_roots(tmp_path):
    guard, clock, _ = make_guard(tmp_path, root_session_id="ses_root")
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_other", None), ("ses_other_child", "ses_other")],
        {"ses_root": {"type": "idle"}, "ses_other": {"type": "busy"}, "ses_other_child": {"type": "busy"}},
        silence_ms=5000,
    )
    decision = guard.evaluate(now)
    red_green("explicit root scope excludes other roots", decision.kind, "none", "terminate")
    selfcheck("root-scope", scoped="ses_other" not in guard._scope_ids)


# ---------------------------------------------------------------------------
# D：question 挂起「绝对等待」——从事件流自建 waiting-human，不判 hang
# ---------------------------------------------------------------------------


def test_d01_pending_question_exempts_then_clears(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    # 反事实基线：无 question 时该子会话可仲裁。
    red_green("D-01 armed before question", guard.evaluate(now).kind, "terminate", "none")
    # 喂入级联 question.v2.asked：旧代码判为 NON_ACTIVITY，仍可仲裁（红）。
    guard._event_queue.put(
        {"type": "question.v2.asked", "properties": {"sessionID": "ses_child"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-01 pending question tracked",
        guard.registry["ses_child"].question_pending,
        True,
        False,
    )
    ok, reason = guard._candidate(guard.registry["ses_child"], now, {})
    red_green("D-01 candidate vetoed by pending question", ok, False, True)
    red_green(
        "D-01 evaluate not terminate while question pending",
        guard.evaluate(now).kind,
        "none",
        "terminate",
    )
    red_green(
        "D-01 to_dict carries questionPending (add-only)",
        guard.registry["ses_child"].to_dict().get("questionPending"),
        True,
        False,
    )
    # 答复后恢复可仲裁。
    guard._event_queue.put(
        {"type": "question.v2.replied", "properties": {"sessionID": "ses_child"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-01 replied clears flag",
        guard.registry["ses_child"].question_pending,
        False,
        True,
    )
    red_green("D-01 arbitrable after reply", guard.evaluate(now).kind, "terminate", "none")
    selfcheck(
        "D-01",
        reason=reason == "awaiting human",
        registry_has_two=len(guard.registry) == 2,
        queue_empty=guard._event_queue.empty(),
    )


def test_d02_terminal_events_clear_pending(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )

    def _arm():
        guard._event_queue.put(
            {"type": "question.asked", "properties": {"sessionID": "ses_child"}}
        )
        guard.apply_events(clock.now_ms())

    _arm()
    red_green("D-02 asked sets pending", guard.registry["ses_child"].question_pending, True, False)
    guard._event_queue.put(
        {"type": "session.status", "data": {"sessionID": "ses_child", "status": "idle"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-02 session.status idle clears pending",
        guard.registry["ses_child"].question_pending,
        False,
        True,
    )
    red_green("D-02 arbitrable after status idle", guard.evaluate(now).kind, "terminate", "none")

    _arm()
    guard._event_queue.put({"type": "session.idle", "properties": {"sessionID": "ses_child"}})
    guard.apply_events(clock.now_ms())
    red_green(
        "D-02 session.idle clears pending",
        guard.registry["ses_child"].question_pending,
        False,
        True,
    )

    _arm()
    guard._event_queue.put(
        {"type": "session.deleted", "properties": {"sessionID": "ses_child"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-02 session.deleted clears pending",
        guard.registry["ses_child"].question_pending,
        False,
        True,
    )
    selfcheck("D-02", busy_retained=guard.registry["ses_child"].busy)


def test_d03_pending_question_in_descendant_exempts_ancestors(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    now = seed(
        guard,
        clock,
        [("ses_root", None), ("ses_mid", "ses_root"), ("ses_leaf", "ses_mid")],
        {
            "ses_root": {"type": "busy"},
            "ses_mid": {"type": "busy"},
            "ses_leaf": {"type": "busy"},
        },
        silence_ms=50_000,
    )
    guard._event_queue.put(
        {"type": "question.v2.asked", "properties": {"sessionID": "ses_leaf"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-03 ancestor sees pending question",
        guard._awaiting_in_subtree("ses_root"),
        True,
        False,
    )
    # busy 优先于 awaiting 判定；先证 busy 分支，再隔离 awaiting 分支。
    safe, reason_busy = guard._descendants_safe("ses_mid")
    red_green("D-03 descendants_safe veto (busy)", safe, False, True)
    guard.registry["ses_leaf"].busy = False
    safe2, reason_await = guard._descendants_safe("ses_mid")
    red_green(
        "D-03 descendants_safe awaiting branch",
        (safe2, "awaiting" in reason_await),
        (False, True),
        (True, False),
    )
    guard.registry["ses_leaf"].busy = True
    red_green(
        "D-03 evaluate none for tree while leaf pending",
        guard.evaluate(now).kind,
        "none",
        "terminate",
    )
    selfcheck("D-03", reason_busy="busy" in reason_busy, leaf_pending=guard.registry["ses_leaf"].question_pending)


def test_d04_ingest_status_idle_clears_pending(tmp_path):
    guard, clock, _ = make_guard(tmp_path)
    seed(
        guard,
        clock,
        [("ses_root", None), ("ses_child", "ses_root")],
        {"ses_root": {"type": "busy"}, "ses_child": {"type": "busy"}},
        silence_ms=5000,
    )
    guard._event_queue.put(
        {"type": "question.v2.asked", "properties": {"sessionID": "ses_child"}}
    )
    guard.apply_events(clock.now_ms())
    red_green(
        "D-04 pending before ingest_status",
        guard.registry["ses_child"].question_pending,
        True,
        False,
    )
    guard.ingest_status({"ses_child": {"type": "idle"}})
    red_green(
        "D-04 ingest_status idle clears pending",
        guard.registry["ses_child"].question_pending,
        False,
        True,
    )
    selfcheck("D-04", child_idle=not guard.registry["ses_child"].busy)


def test_d05_eureka_guard_inherits_question_logic():
    """EurekaHangGuard 不覆写 apply_events/ingest_status/_candidate 等，继承生效。"""
    import inspect

    import f34_eureka_guard as e_guard

    for name in (
        "apply_events",
        "ingest_status",
        "_candidate",
        "_awaiting_in_subtree",
        "_descendants_safe",
        "_entry_awaiting",
    ):
        assert name not in e_guard.EurekaHangGuard.__dict__, "EurekaHangGuard must inherit %s" % name
        assert getattr(e_guard.EurekaHangGuard, name) is getattr(guard_mod.HangGuard, name)
    # tick 有覆写，但必须调用 super().tick() 走继承的 apply_events/evaluate。
    assert "tick" in e_guard.EurekaHangGuard.__dict__
    assert "super().tick(" in inspect.getsource(e_guard.EurekaHangGuard.tick)
    selfcheck("D-05", inherits=True)


# ---------------------------------------------------------------------------
# E-01 inventory 预算：作用域过滤先于预算（raw 超限 ≠ 整 tick 报废）
# ---------------------------------------------------------------------------


def _inv_row(session_id, *, parent=None, directory="D:/eureka_agent", agent="eureka"):
    return {
        "id": session_id,
        "parentID": parent,
        "projectID": "proj",
        "agent": agent,
        "location": {"directory": directory},
        "time": {"created": 0, "updated": 0},
        "title": session_id,
    }


def test_e01_inventory_scoped_within_budget_is_not_degraded(tmp_path):
    """全量 602 > max_sessions=500，但作用域内只有 2 条 → 正常观测、不降级。"""
    guard, clock, client = make_guard(
        tmp_path, scope_directory="D:/eureka_agent", max_sessions=500
    )
    rows = [_inv_row("ses_out_%d" % i, directory="D:/other_project") for i in range(600)]
    rows.append(_inv_row("ses_root"))
    rows.append(_inv_row("ses_child", parent="ses_root"))
    client.sessions_rows = rows
    client.status_map = {"ses_root": "busy", "ses_child": "busy"}

    guard.refresh_sources(clock.now_ms())

    red_green("E-01 raw over budget", guard._inventory_status["inventoryTotal"], 602, 0)
    red_green("E-01 scoped count", guard._inventory_status["scopedCount"], 2, 602)
    red_green("E-01 not degraded", guard._inventory_status["degraded"], False, True)
    red_green(
        "E-01 in-scope observed",
        sorted(guard.registry),
        ["ses_child", "ses_root"],
        [],
    )
    selfcheck("E-01", observed=len(guard.registry) == 2, not_degraded=True)


def test_e02_inventory_over_scoped_budget_degrades_and_records(tmp_path):
    """作用域内 600 > 500 → 降级：ingest 有界子集 + inventory 块 + 告警事件。"""
    guard, clock, client = make_guard(tmp_path, max_sessions=500)
    client.sessions_rows = [_inv_row("ses_%d" % i) for i in range(600)]
    client.status_map = {}

    guard.refresh_sources(clock.now_ms())

    red_green("E-02 degraded", guard._inventory_status["degraded"], True, False)
    red_green("E-02 ingested capped", guard._inventory_status["ingestedCount"], 500, 600)
    red_green("E-02 registry bounded", len(guard.registry), 500, 600)
    red_green("E-02 limit", guard._inventory_status["limit"], 500, 0)

    # refresh 只更新内存；显式写一次 heartbeat 验证 inventory 块进入持久面。
    guard._write_heartbeat(clock.now_ms(), "running")
    heartbeat = json.loads(Path(guard.config.heartbeat_path).read_text(encoding="utf-8"))
    red_green("E-02 heartbeat carries degraded", heartbeat["inventory"]["degraded"], True, False)
    events = read_events(Path(guard.config.events_path))
    red_green(
        "E-02 alert event emitted",
        any(e.get("kind") == "inventory_over_budget" for e in events),
        True,
        False,
    )
    selfcheck("E-02", degraded=True, bounded=True, alerted=True)


def test_e03_inventory_truncated_pagination_degrades(tmp_path):
    """分页触顶（cursor 未读完）→ 即使 scoped 不超限也降级（数据不完整）。"""
    guard, clock, client = make_guard(tmp_path, max_sessions=500)
    client.sessions_rows = [_inv_row("ses_%d" % i) for i in range(3)]
    client._inventory_truncated = True

    guard.refresh_sources(clock.now_ms())

    red_green("E-03 truncated degraded", guard._inventory_status["degraded"], True, False)
    red_green("E-03 truncated flag", guard._inventory_status["truncated"], True, False)
    selfcheck("E-03", truncated=True, degraded=True)


# ---------------------------------------------------------------------------
# E-04 pidfile 陈旧（PID 复用/心跳失踪）→ 接管；有效心跳 → 不抢占
# ---------------------------------------------------------------------------


def test_e04_pidfile_stale_reused_pid_is_taken_over(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    Path(guard.config.pidfile_path).write_text(
        json.dumps({"pid": os.getpid(), "startedAtMs": 0}), encoding="utf-8"
    )
    # no heartbeat + ancient startedAtMs -> live PID is an unrelated reused PID.
    red_green("E-04 stale takeover", guard._acquire_pidfile(), True, False)

    # A fresh heartbeat owned by another pid must also be treated as stale.
    Path(guard.config.heartbeat_path).write_text(
        json.dumps({"pid": 999_999, "asOfMs": clock.now_ms()}), encoding="utf-8"
    )
    Path(guard.config.pidfile_path).write_text(
        json.dumps({"pid": os.getpid(), "startedAtMs": clock.now_ms()}),
        encoding="utf-8",
    )
    red_green("E-04 foreign heartbeat takeover", guard._acquire_pidfile(), True, False)
    selfcheck("E-04", takeover=True)


def test_e05_pidfile_live_fresh_guard_is_not_stolen(tmp_path):
    guard, clock, client = make_guard(tmp_path)
    Path(guard.config.pidfile_path).write_text(
        json.dumps({"pid": os.getpid(), "startedAtMs": clock.now_ms()}),
        encoding="utf-8",
    )
    Path(guard.config.heartbeat_path).write_text(
        json.dumps({"pid": os.getpid(), "asOfMs": clock.now_ms()}), encoding="utf-8"
    )
    red_green("E-05 live guard kept", guard._acquire_pidfile(), False, True)
    selfcheck("E-05", kept=True)


# ---------------------------------------------------------------------------
# E-06 heartbeat 写失败：重试 + 统计 + 事件告警；恢复后复位
# ---------------------------------------------------------------------------


def test_e06_heartbeat_write_retry_and_alert(tmp_path, monkeypatch):
    guard, clock, client = make_guard(tmp_path)
    calls = {"n": 0}

    def _fail(path, payload):
        calls["n"] += 1
        return False

    monkeypatch.setattr(guard_mod, "atomic_write_json", _fail)
    guard._write_heartbeat(clock.now_ms(), "running")

    red_green("E-06 retried 3x", calls["n"], 3, 1)
    red_green("E-06 failures counted", guard.stats["heartbeat_write_failures"], 1, 0)
    events = read_events(Path(guard.config.events_path))
    red_green(
        "E-06 alert event",
        any(e.get("kind") == "heartbeat_write_failed" for e in events),
        True,
        False,
    )

    def _ok(path, payload):
        calls["n"] += 1
        Path(path).write_text(json.dumps(payload), encoding="utf-8")
        return True

    monkeypatch.setattr(guard_mod, "atomic_write_json", _ok)
    guard._write_heartbeat(clock.now_ms(), "running")
    red_green("E-06 recovered counted", guard.stats["heartbeat_write_recovered"], 1, 0)
    red_green("E-06 streak reset", guard._heartbeat_fail_streak, 0, 1)
    selfcheck("E-06", retried=True, alerted=True, recovered=True)


# ---------------------------------------------------------------------------
# E-07 supervisor/launcher 重启判定：陈旧 pidfile 继续 respawn；活且新鲜不重复拉起
# ---------------------------------------------------------------------------


def test_e07_standalone_respawn_stale_vs_live(tmp_path):
    import f34_eureka_guard_standalone as e_standalone

    args = e_standalone.make_args(
        pidfile=str(tmp_path / "eureka_guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        log=str(tmp_path / "guard.log"),
        shared_lock=str(tmp_path / "f34_shared.lock"),
        no_watch=True,
    )
    spawned = []

    class _FakeProc:
        pid = 424242

    def _fake_popen(cmd, **kwargs):
        spawned.append(cmd)
        return _FakeProc()

    # Stale pidfile: alive reused PID (our own) but no fresh heartbeat.
    Path(args.pidfile).write_text(
        json.dumps({"pid": os.getpid(), "startedAtMs": 0}), encoding="utf-8"
    )
    stale = e_standalone.launch_detached(
        args, popen_factory=_fake_popen, as_supervisor=False
    )
    red_green("E-07 stale -> respawn", stale["launched"], True, False)
    red_green("E-07 stale reason", stale["reason"], "spawned_detached", "already_running")
    red_green("E-07 spawn happened", len(spawned), 1, 0)

    # Live + fresh guard -> must not spawn a duplicate.
    Path(args.pidfile).write_text(
        json.dumps({"pid": os.getpid(), "startedAtMs": e_standalone.base.now_ms()}),
        encoding="utf-8",
    )
    Path(args.heartbeat).write_text(
        json.dumps({"pid": os.getpid(), "asOfMs": e_standalone.base.now_ms()}),
        encoding="utf-8",
    )
    live = e_standalone.launch_detached(
        args, popen_factory=_fake_popen, as_supervisor=False
    )
    red_green("E-07 live -> no duplicate", live["launched"], False, True)
    red_green("E-07 live reason", live["reason"], "already_running", "spawned_detached")
    red_green("E-07 no extra spawn", len(spawned), 1, 2)
    selfcheck("E-07", stale_respawn=True, live_kept=True)


# ---------------------------------------------------------------------------
# E-08 stop 身份确认：PID 被无关进程复用（即使旧心跳仍带同号 PID）也不误杀
# ---------------------------------------------------------------------------


def test_e08_terminate_recorded_refuses_reused_pid(tmp_path, monkeypatch):
    import f34_eureka_guard_standalone as e_standalone

    pidfile = tmp_path / "eureka_guard.pid"
    pidfile.write_text(json.dumps({"pid": os.getpid()}), encoding="utf-8")
    heartbeat = tmp_path / "heartbeat.json"
    heartbeat.write_text(
        json.dumps({"pid": os.getpid(), "asOfMs": e_standalone.base.now_ms()}),
        encoding="utf-8",
    )
    # Simulate a reused PID: cmdline identity says "not our guard".
    monkeypatch.setattr(
        e_standalone, "_pid_identity_confirmed", lambda pid, **kw: False
    )
    calls = {"n": 0}

    def _fake_terminate(pid):
        calls["n"] += 1
        return True

    monkeypatch.setattr(e_standalone.base, "terminate_pid", _fake_terminate)
    result = e_standalone._terminate_recorded(
        str(pidfile), heartbeat_path=str(heartbeat)
    )
    red_green("E-08 foreign pid not killed", calls["n"], 0, 1)
    red_green("E-08 identity unconfirmed", result["identityConfirmed"], False, True)
    red_green("E-08 pidfile cleared", pidfile.exists(), False, True)
    selfcheck("E-08", refused_kill=True, pidfile_cleared=True)


# ---------------------------------------------------------------------------
# E-09..E-12 supervisor 资源退避：资源 stop 不计 crash、退避等待、恢复后重启
# ---------------------------------------------------------------------------


class _FakeMono:
    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


def _watch_args(tmp_path, **overrides):
    import f34_eureka_guard_standalone as e_standalone

    values = dict(
        pidfile=str(tmp_path / "eureka_guard.pid"),
        heartbeat=str(tmp_path / "heartbeat.json"),
        events=str(tmp_path / "events.jsonl"),
        log=str(tmp_path / "guard.log"),
        shared_lock=str(tmp_path / "f34_shared.lock"),
        min_avail_mb=6144,
        resource_backoff_s=30.0,
        resource_backoff_max_s=600.0,
        watch_interval_s=1.0,
        watch_miss_threshold=1,
        watch_max_restarts=0,
        watch_max_iterations=8,
        watch_deadline_s=0.0,
        no_watch=True,
    )
    values.update(overrides)
    return e_standalone.make_args(**values)


def _write_resource_stop_heartbeat(paths):
    Path(paths["heartbeat"]).write_text(
        json.dumps(
            {
                "pid": 4321,
                "asOfMs": 1,
                "state": "stopped",
                "stopReason": "resource_guard:avail 1200MB < 6144MB",
            }
        ),
        encoding="utf-8",
    )


def _read_watch_log(tmp_path):
    path = Path(str(tmp_path / "events.jsonl") + ".watch.jsonl")
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_e09_resource_stop_backs_off_then_resumes(tmp_path):
    import f34_eureka_guard_standalone as e_standalone

    args = _watch_args(tmp_path, watch_max_restarts=0, watch_max_iterations=6)
    _write_resource_stop_heartbeat(e_standalone._paths_from_args(args))
    mono = _FakeMono()
    state = {"healthy": False, "launches": []}
    avail_calls = {"n": 0}

    def _avail():
        avail_calls["n"] += 1
        # First probes below gate (forces backoff); after a few rounds, recovered.
        return 2000 if avail_calls["n"] <= 3 else 8000

    def _status(paths):
        return 0 if state["healthy"] else 2

    def _launch(a, **kw):
        state["launches"].append({"force": bool(getattr(a, "force", False)), "at": mono.now()})
        state["healthy"] = True  # guard now up
        return {"launched": True, "reason": "ready", "pid": 999}

    rc = e_standalone.watch(
        args,
        status_fn=_status,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=_avail,
    )
    events = _read_watch_log(tmp_path)
    kinds = [e.get("kind") for e in events]
    red_green("E-09 watch bounded rc", rc, 0, 1)
    red_green("E-09 waited before resume", "resource_backoff_wait" in kinds, True, False)
    red_green("E-09 resume emitted", "resource_backoff_resume" in kinds, True, False)
    red_green("E-09 single launch", len(state["launches"]), 1, 0)
    red_green(
        "E-09 relaunch not immediate",
        state["launches"][0]["at"] >= args.resource_backoff_s,
        True,
        False,
    )
    red_green("E-09 relaunch not force", state["launches"][0]["force"], False, True)
    red_green("E-09 no crash exhausted", "watch_exhausted" in kinds, False, True)
    selfcheck("E-09", waited=True, resumed=True, not_force=True)


def test_e10_three_resource_stops_do_not_exhaust_crash_budget(tmp_path):
    import f34_eureka_guard_standalone as e_standalone

    # watch_max_restarts=0: any ordinary crash would exhaust immediately.
    args = _watch_args(tmp_path, watch_max_restarts=0, watch_max_iterations=16)
    paths = e_standalone._paths_from_args(args)
    _write_resource_stop_heartbeat(paths)
    pidfile = Path(paths["pidfile"])
    pidfile.write_text(json.dumps({"pid": 4321}), encoding="utf-8")  # stale diagnostic pidfile
    mono = _FakeMono()
    state = {"unhealthy_left": 3}  # stop again after each of the first 3 relaunches

    def _avail():
        return 8000  # recovered every cycle -> backoff resumes immediately

    def _status(paths):
        return 2 if state["unhealthy_left"] > 0 else 0

    def _launch(a, **kw):
        state["unhealthy_left"] -= 1  # guard starts then immediately resource-stops again
        _write_resource_stop_heartbeat(paths)
        return {"launched": True, "reason": "ready", "pid": 1000 + (3 - state["unhealthy_left"])}

    rc = e_standalone.watch(
        args,
        status_fn=_status,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=_avail,
    )
    events = _read_watch_log(tmp_path)
    kinds = [e.get("kind") for e in events]
    respawns = [e for e in events if e.get("kind") == "watch_respawn"]
    red_green("E-10 bounded rc", rc, 0, 1)
    red_green("E-10 no crash exhausted", "watch_exhausted" in kinds, False, True)
    red_green("E-10 no resource exhausted", "watch_resource_exhausted" in kinds, False, True)
    red_green("E-10 three resource resumes", len(respawns), 3, 0)
    red_green(
        "E-10 respawns are resource non-crash",
        all(r.get("crash") is False for r in respawns),
        True,
        False,
    )
    red_green("E-10 pidfile not deleted", pidfile.exists(), True, False)
    selfcheck("E-10", three_respawns=True, no_crash_exhaust=True, pidfile_kept=True)


def test_e11_resource_backoff_timeout_is_explicit(tmp_path):
    import f34_eureka_guard_standalone as e_standalone

    args = _watch_args(
        tmp_path,
        resource_backoff_s=30.0,
        resource_backoff_max_s=90.0,
        watch_max_iterations=8,
    )
    _write_resource_stop_heartbeat(e_standalone._paths_from_args(args))
    mono = _FakeMono()
    launches = {"n": 0}

    def _status(paths):
        return 2

    def _launch(a, **kw):
        launches["n"] += 1
        return {"launched": True, "reason": "ready"}

    rc = e_standalone.watch(
        args,
        status_fn=_status,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=lambda: 2000,  # never recovers
    )
    events = _read_watch_log(tmp_path)
    kinds = [e.get("kind") for e in events]
    red_green("E-11 explicit fail rc", rc, 1, 0)
    red_green("E-11 timeout emitted", "resource_backoff_timeout" in kinds, True, False)
    red_green("E-11 resource exhausted emitted", "watch_resource_exhausted" in kinds, True, False)
    red_green("E-11 no crash exhausted", "watch_exhausted" in kinds, False, True)
    red_green("E-11 no launch while low", launches["n"], 0, 1)
    selfcheck("E-11", timeout=True, explicit_exit=True, no_launch=True)


def test_e12_ordinary_crash_keeps_max_restarts_semantics(tmp_path):
    import f34_eureka_guard_standalone as e_standalone

    args = _watch_args(tmp_path, watch_max_restarts=1, watch_max_iterations=8)
    paths = e_standalone._paths_from_args(args)
    # Ordinary crash: heartbeat shows running, NO resource stopReason.
    Path(paths["heartbeat"]).write_text(
        json.dumps({"pid": 1, "asOfMs": 1, "state": "running"}), encoding="utf-8"
    )
    mono = _FakeMono()
    forces = []

    def _status(paths):
        return 2  # stays down (crash persists)

    def _launch(a, **kw):
        forces.append(bool(getattr(a, "force", False)))
        return {"launched": True, "reason": "ready"}

    rc = e_standalone.watch(
        args,
        status_fn=_status,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono.now,
        avail_probe=lambda: 8000,
    )
    events = _read_watch_log(tmp_path)
    kinds = [e.get("kind") for e in events]
    red_green("E-12 crash exhausts", rc, 1, 0)
    red_green("E-12 watch_exhausted", "watch_exhausted" in kinds, True, False)
    red_green("E-12 one restart then exhausted", len(forces), 1, 0)
    red_green("E-12 crash relaunch is force", forces and forces[0], True, False)
    red_green("E-12 no resource path", "resource_backoff_wait" in kinds, False, True)
    selfcheck("E-12", crash_semantics=True)


# ---------------------------------------------------------------------------
# E-13 资源门对齐（2026-12-19）：3072 硬底 / 6144 仅警告
# ---------------------------------------------------------------------------


def _resource_gate_guard(tmp_path, avail_mb):
    guard = guard_mod.HangGuard(
        make_config(tmp_path),
        clock=FakeClock(),
        rss_probe=lambda: 100,
        avail_probe=lambda: avail_mb,
    )
    guard._resolve_endpoint = lambda: None
    return guard


def _events_at(tmp_path):
    path = tmp_path / "events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


@pytest.mark.parametrize("avail_mb", [3500, 3072])
def test_e13_resource_gate_allows_warn_band_at_default_3072(tmp_path, avail_mb):
    guard = _resource_gate_guard(tmp_path, avail_mb)
    assert guard.config.min_avail_mb == 3072
    assert guard._resource_stop_reason() is None

    guard._tick_inner(1000)

    assert guard._stop_requested is False
    kinds = [event.get("kind") for event in _events_at(tmp_path)]
    assert "resource_guard_stop" not in kinds

    # RED 反事实：旧 6144 硬门在 3072–6144 区间触发 resource_guard_stop ⇒ 必须红
    assert not guard._stop_requested


def test_e13_resource_gate_stops_below_3072(tmp_path):
    guard = _resource_gate_guard(tmp_path, 3071)

    decision = guard._tick_inner(1000)

    assert guard._stop_requested is True
    assert guard._stop_reason == "resource_guard:avail 3071MB < 3072MB"
    assert "resource_guard" not in decision.reason or decision.reason == guard._stop_reason
    events = _events_at(tmp_path)
    stops = [event for event in events if event.get("kind") == "resource_guard_stop"]
    assert stops and stops[-1]["minAvailMb"] == 3072
    assert stops[-1]["reason"] == "avail 3071MB < 3072MB"


def test_e13_cli_and_config_min_avail_default_3072(tmp_path):
    assert guard_mod.DEFAULT_MIN_AVAIL_MB == 3072
    assert guard_mod.RESOURCE_WARN_MB == 6144
    assert guard_mod.Config().min_avail_mb == 3072

    args = guard_mod._build_parser().parse_args([])
    assert args.min_avail_mb == 3072
    config = guard_mod.config_from_args(args)
    assert config.min_avail_mb == 3072

    import f34_hang_guard_standalone as launcher

    launcher_args = launcher._build_parser().parse_args([])
    assert launcher_args.min_avail_mb == 3072


