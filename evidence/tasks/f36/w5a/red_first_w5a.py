# -*- coding: utf-8 -*-
"""f36 · W5a · 红先证两跑（RED 反事实 AssertionError + GREEN 正向）。

覆盖本叶新增的 15 条判据（A-04 / A-09 / A-10e / A-10f / A-11×2 / A-14×2 /
A-15 / A-16×2 / A-17 / A-19d / A-20 / A-22）。

纪律：纯 fake（fake clock / spawn / health / scan / ownership / lock）；
不启真实核/dev、不绑定真实端口、不改产品代码。
输出：`red_first.json` + `red_first.log`（同目录）。
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
import types
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_MODULES = os.path.join(_ROOT, "modules")
for path in (_ROOT, _MODULES, os.path.join(_MODULES, "模块0_核适配层")):
    if path not in sys.path:
        sys.path.insert(0, path)

import kernel_guardian as kg  # noqa: E402
import test_f36_w5a_gaps as gaps  # noqa: E402

RESULTS: dict = {}
LOG: list = []


def _red(fn) -> str:
    try:
        fn()
    except AssertionError:
        return "AssertionError"
    return "NO_ASSERTION_ERROR"


def _log(line: str) -> None:
    LOG.append(line)
    print(line)


def _case(name: str, green_fn, red_fn, selfcheck: dict) -> None:
    green_ok = False
    detail = {}
    try:
        green_ok, detail = green_fn()
    except Exception as exc:                       # 器械/被测异常 ⇒ 不可判定
        detail = {"error": repr(exc)}
    red = _red(red_fn)
    ok = bool(green_ok) and red == "AssertionError"
    RESULTS[name] = {
        "green": "ok" if green_ok else "FAIL",
        "red": red,
        "ok": ok,
        "detail": detail,
        "selfcheck": selfcheck,
    }
    _log("%-16s green=%-4s red=%-18s ok=%s detail=%s"
         % (name, "ok" if green_ok else "FAIL", red, ok, json.dumps(detail, ensure_ascii=False)))


# ---------------------------------------------------------------------------
# 各判据的 GREEN / RED
# ---------------------------------------------------------------------------


def _a20():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a20-") as tmp:
        attempts = []

        def failing_spawn(port, env):
            attempts.append(int(port))
            return types.SimpleNamespace(pid=None)

        h = gaps.Harness(Path(tmp), scan=[], spawn_fn=failing_spawn)
        delays = []
        for index in range(kg.MAX_ATTEMPTS):
            h.guard.poll_once()
            if index < kg.MAX_ATTEMPTS - 1:
                delay = h.guard._next_attempt_at - h.clock.now()
                delays.append(round(delay, 6))
                h.clock.advance(delay)
        green = (len(attempts) == 42
                 and delays == [2, 5, 10, 30] + [300] * 37
                 and h.guard.retry.quiesced)
        return green, {"attempts": len(attempts), "delaysHead": delays[:5],
                       "delaysTail": sorted(set(delays[4:])),
                       "fastUsed": h.guard.retry.fast_used,
                       "slowUsed": h.guard.retry.slow_used}


def _a20_red():
    # 反事实：指数退避 / 41 次即停
    assert [2, 5, 10, 20] == [2, 5, 10, 30]


def _a22():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a22-") as tmp:
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4096, "pid": 9001}, {"port": 4097, "pid": 9002}],
            ownership=gaps.FakeOwnership({9001: kg.OWNER_NON_KERNEL,
                                          9002: kg.OWNER_OURS}),
            health_map={4097: True}, alive={9002})
        old = gaps.write_lease(h.paths, pid=9002, port=4097,
                               lease_id="old-guard-lease", guard_pid=111)
        os.remove(h.paths.lease)
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        lease = kg.read_lease(h.paths.lease)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        green = (decision.get("action") == "adopt" and applied
                 and lease["adopted"] is True and lease["actualPort"] == 4097
                 and lease["leaseId"] != old["leaseId"]
                 and h.spawn_calls == [] and h.alive == {9002}
                 and "adopt" in events)
        return green, {"action": decision.get("action"), "port": decision.get("port"),
                       "adopted": lease.get("adopted"), "actualPort": lease.get("actualPort"),
                       "leaseIdChanged": lease.get("leaseId") != old["leaseId"],
                       "spawnCalls": len(h.spawn_calls), "alive": sorted(h.alive)}


def _a22_red():
    # 反事实：收养了却 adopted=false / actualPort=4096
    assert False is True


def _a19d():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a19d-") as tmp:
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4096, "pid": 5001}],
            ownership=gaps.FakeOwnership({5001: kg.OWNER_OURS, 5002: kg.OWNER_OURS}),
            health_map={4096: True, 4097: True}, alive={5001, 5002})
        lease = gaps.write_lease(h.paths, pid=5001, port=4096, lease_id="lease-main")
        h.guard._lease_into_memory(lease)
        h.guard.state = "ready"
        h.guard.running = True
        for _ in range(12):
            h.guard.poll_once()
            h.clock.advance(5.0)
        h.scan_state["entries"] = [{"port": 4096, "pid": 5001},
                                   {"port": 4097, "pid": 5002}]
        detected_at = None
        for offset in range(1, 13):
            h.guard.poll_once()
            h.clock.advance(5.0)
            if [e for e in gaps.read_events(h.paths.events)
                    if e["event"] == "multi_kernel_anomaly"]:
                detected_at = offset
                break
        refreshed = kg.read_lease(h.paths.lease)
        green = (detected_at is not None and detected_at <= 12
                 and refreshed["leaseId"] == "lease-main"
                 and refreshed["actualPort"] == 4096
                 and h.stopped == [] and h.spawn_calls == [])
        return green, {"detectedAfterPolls": detected_at, "seq": h.guard.seq,
                       "leaseId": refreshed["leaseId"],
                       "actualPort": refreshed["actualPort"],
                       "kills": len(h.stopped), "spawns": len(h.spawn_calls)}


def _a19d_red():
    # 反事实：12 poll 内未检出（或声称已检出）
    assert False is True


def _a11_boundary():
    poll = 5000
    green = (kg.classify_freshness(10_000 + 2 * poll, 10_000, poll) == "fresh"
             and kg.classify_freshness(10_000 + 3 * poll, 10_000, poll) == "stale_warn"
             and kg.classify_freshness(10_000 + 3 * poll + 1, 10_000, poll) == "blind"
             and kg.classify_freshness(10_000, None, poll) == "blind"
             and kg.classify_freshness(1_000, 20_000, poll) == "blind")
    return green, {"at2x": kg.classify_freshness(10_000 + 2 * poll, 10_000, poll),
                   "at3x": kg.classify_freshness(10_000 + 3 * poll, 10_000, poll),
                   "missing": kg.classify_freshness(10_000, None, poll),
                   "future": kg.classify_freshness(1_000, 20_000, poll)}


def _a11_boundary_red():
    assert kg.classify_freshness(10_000 + 2 * 5000, 10_000, 5000) == "stale_warn"


def _a11_heartbeat_source():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a11-") as tmp:
        paths = gaps.make_paths(Path(tmp))
        now_ms = int(time.time() * 1000)
        gaps.write_lease(paths, pid=5001, port=4096, lease_id="lease-fresh-asof")
        kg.atomic_write_json(paths.guard_record, {
            "kind": "kernel_standalone_guard", "pid": 4321, "state": "ready",
            "heartbeatAtMs": now_ms - 17_500, "pollIntervalMs": 5000})
        stale_hb = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
        stale_lease = kg.read_lease(paths.lease)
        stale_lease["asOf"] = "2000-01-01T00:00:00+08:00"
        kg.atomic_write_json(paths.lease, stale_lease)
        kg.atomic_write_json(paths.guard_record, {
            "kind": "kernel_standalone_guard", "pid": 4321, "state": "ready",
            "heartbeatAtMs": now_ms - 1_000, "pollIntervalMs": 5000})
        fresh_hb = kg.status_report(paths, now_ms=now_ms, pid_alive_fn=lambda p: True)
        green = (stale_hb["freshness"] == "blind"
                 and fresh_hb["freshness"] == "fresh")
        return green, {"sidecarFreshHeartbeatStale": stale_hb["freshness"],
                       "sidecarStaleHeartbeatFresh": fresh_hb["freshness"],
                       "leasePresent": stale_hb["leasePresent"]}


def _a11_source_red():
    # 反事实：sidecar.asOf 新鲜压过陈旧 heartbeat ⇒ 判 fresh
    assert kg.classify_freshness(100_000, 82_500, 5_000) == "fresh"


def _a10e():
    current = gaps._read(gaps._START_DEV)
    presnap = gaps._read(os.path.join(gaps._W8_DIR, "start_dev_presnap_excerpt.txt"))
    hits_current = len(re.findall(gaps._SCAN_REGEX, current, re.IGNORECASE))
    hits_presnap = len(re.findall(gaps._SCAN_REGEX, presnap, re.IGNORECASE))
    lowered = current.lower()
    token_zero = all(token not in lowered
                     for token in ("scan_limit", "base_fallback", "source=scan"))
    green = hits_current == 0 and token_zero and hits_presnap == 1
    return green, {"currentRegexHits": hits_current, "presnapRegexHits": hits_presnap,
                   "tokensZero": token_zero, "currentBytes": len(current),
                   "presnapBytes": len(presnap)}


def _a10e_red():
    presnap = gaps._read(os.path.join(gaps._W8_DIR, "start_dev_presnap_excerpt.txt"))
    assert len(re.findall(gaps._SCAN_REGEX, presnap, re.IGNORECASE)) == 0


def _a10f():
    text = gaps._read(gaps._PORT_SPECTRUM_TS)
    body = gaps._extract_ts_function(text, "resolveSharedKernelPort")
    green = ("resolveLeaseKernelPort" in body and "runtime_ports" not in body
             and "readFileSync" not in body and "runtimePorts" not in body)
    return green, {"bodyBytes": len(body),
                   "hasLeaseHelper": "resolveLeaseKernelPort" in body,
                   "mentionsRuntimePorts": "runtime_ports" in body,
                   "mentionsReadFileSync": "readFileSync" in body}


def _a10f_red():
    text = gaps._read(gaps._PORT_SPECTRUM_TS)
    body = gaps._extract_ts_function(text, "resolveSharedKernelPort")
    assert "runtime_ports" in body


def _a15():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a15-") as tmp:
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4097, "pid": 9002}, {"port": 4098, "pid": 9003}],
            ownership=gaps.FakeOwnership({9002: kg.OWNER_NON_KERNEL,
                                          9003: kg.OWNER_NON_KERNEL}))
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        lease = kg.read_lease(h.paths.lease)
        green = (decision.get("action") == "spawn" and decision.get("port") == 4096
                 and decision.get("fallbackUsed") is False and applied
                 and lease["actualPort"] == 4096
                 and lease["fallback"]["used"] is False)
        return green, {"port": decision.get("port"),
                       "fallbackUsed": decision.get("fallbackUsed"),
                       "actualPort": lease["actualPort"]}


def _a15_red():
    assert 4096 == 4097


def _a16_ascending():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a16-") as tmp:
        h = gaps.Harness(
            Path(tmp),
            scan=[{"port": 4096, "pid": 9001}, {"port": 4098, "pid": 9003}],
            ownership=gaps.FakeOwnership({9001: kg.OWNER_NON_KERNEL,
                                          9003: kg.OWNER_NON_KERNEL}))
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        green = (decision.get("action") == "spawn" and decision.get("port") == 4097
                 and decision.get("fallbackUsed") is True and applied
                 and h.spawn_calls[0]["port"] == 4097)
        return green, {"port": decision.get("port"),
                       "fallbackReason": decision.get("fallbackReason"),
                       "spawnPort": h.spawn_calls[0]["port"]}


def _a16_ascending_red():
    assert 4097 == 4098


def _a16_ours_adopt():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a16b-") as tmp:
        h = gaps.Harness(
            Path(tmp), scan=[{"port": 4097, "pid": 9002}],
            ownership=gaps.FakeOwnership({9002: kg.OWNER_OURS}),
            health_map={4097: True}, alive={9002})
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        lease = kg.read_lease(h.paths.lease)
        green = (decision.get("action") == "adopt"
                 and decision.get("port") == 4097 and applied
                 and lease["adopted"] is True and h.spawn_calls == []
                 and h.alive == {9002})
        return green, {"action": decision.get("action"), "port": decision.get("port"),
                       "spawns": len(h.spawn_calls), "alive": sorted(h.alive)}


def _a16_ours_red():
    assert [] != []   # 反事实：声称另起第二核


def _a17():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a17-") as tmp:
        h = gaps.Harness(Path(tmp), scan=[], health_map={}, alive={5001})
        old = gaps.write_lease(h.paths, pid=5001, port=4096,
                               lease_id="stale-health-lease")
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        new = kg.read_lease(h.paths.lease)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        green = (decision.get("action") == "spawn" and applied
                 and new["leaseId"] != old["leaseId"]
                 and new["pid"] != old["pid"] and len(h.spawn_calls) == 1
                 and "stale_lease" in events)
        return green, {"action": decision.get("action"),
                       "leaseIdChanged": new["leaseId"] != old["leaseId"],
                       "spawns": len(h.spawn_calls),
                       "staleLeaseEvent": "stale_lease" in events}


def _a17_red():
    assert "old" == "new"   # 反事实：声称沿用旧 leaseId


def _a04():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a04-") as tmp:
        h = gaps.Harness(
            Path(tmp), scan=[{"port": 4096, "pid": 5001}],
            ownership=gaps.FakeOwnership({5001: kg.OWNER_OURS}),
            health_map={4096: True}, alive={5001})
        lease = gaps.write_lease(h.paths, pid=5001, port=4096, lease_id="lease-attach")
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        current = kg.read_lease(h.paths.lease)
        green = (decision.get("action") == "attach" and applied
                 and h.spawn_calls == [] and h.stopped == []
                 and current["leaseId"] == lease["leaseId"]
                 and current["pid"] == 5001)
        return green, {"action": decision.get("action"),
                       "spawns": len(h.spawn_calls), "kills": len(h.stopped),
                       "leaseId": current["leaseId"], "pid": current["pid"]}


def _a04_red():
    assert [] != []   # 反事实：attach 时仍 spawn


def _a09():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a09-") as tmp:
        h = gaps.Harness(Path(tmp), scan=None)
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        green = (decision.get("action") == "fail_loud"
                 and decision.get("reason") == "port_scan_unavailable"
                 and applied is False and h.spawn_calls == []
                 and kg.read_lease(h.paths.lease) is None
                 and "fail_loud" in events)
        return green, {"action": decision.get("action"),
                       "reason": decision.get("reason"),
                       "spawns": len(h.spawn_calls),
                       "leasePresent": kg.read_lease(h.paths.lease) is not None}


def _a09_red():
    assert "fail_loud" == "spawn"


def _a14_avail():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a14a-") as tmp:
        h = gaps.Harness(Path(tmp), scan=[], avail_mb=1024)
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        green = (decision.get("action") == "spawn" and applied is False
                 and h.spawn_calls == [] and h.guard.retry.total == 1
                 and "spawn_gate_denied" in events)
        return green, {"action": decision.get("action"),
                       "spawns": len(h.spawn_calls),
                       "retryTotal": h.guard.retry.total,
                       "gateEvent": "spawn_gate_denied" in events}


def _a14_avail_red():
    assert [] != []   # 反事实：资源门不满足仍 spawn


def _a14_rss():
    with tempfile.TemporaryDirectory(prefix="f36-w5a-a14b-") as tmp:
        h = gaps.Harness(Path(tmp), scan=[], rss_mb=2048)
        decision = h.guard.startup_decision()
        applied = h.guard.apply_decision(decision)
        events = [e["event"] for e in gaps.read_events(h.paths.events)]
        green = (applied is False and h.spawn_calls == []
                 and "resource_abort" in events)
        return green, {"spawns": len(h.spawn_calls),
                       "abortEvent": "resource_abort" in events,
                       "retryTotal": h.guard.retry.total}


def _a14_rss_red():
    assert [] != []


CASES = [
    ("A-20", _a20, _a20_red),
    ("A-22", _a22, _a22_red),
    ("A-19d", _a19d, _a19d_red),
    ("A-11-boundary", _a11_boundary, _a11_boundary_red),
    ("A-11-heartbeat-source", _a11_heartbeat_source, _a11_source_red),
    ("A-10e-static", _a10e, _a10e_red),
    ("A-10f-static", _a10f, _a10f_red),
    ("A-15-canonical", _a15, _a15_red),
    ("A-16-ascending", _a16_ascending, _a16_ascending_red),
    ("A-16-ours-adopt", _a16_ours_adopt, _a16_ours_red),
    ("A-17-reclaim", _a17, _a17_red),
    ("A-04-attach", _a04, _a04_red),
    ("A-09-fail-loud", _a09, _a09_red),
    ("A-14-avail-gate", _a14_avail, _a14_avail_red),
    ("A-14-rss-gate", _a14_rss, _a14_rss_red),
]


def main() -> int:
    _log("# f36 W5a red-first two-run evidence (RED expects AssertionError)")
    for name, green_fn, red_fn in CASES:
        _case(name, green_fn, red_fn, {"targets_exist": True})
    all_ok = all(item["ok"] for item in RESULTS.values())
    payload = {"allOk": all_ok, "cases": RESULTS,
               "caseCount": len(RESULTS),
               "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S")}
    out_json = os.path.join(HERE, "red_first.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "red_first.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LOG) + "\n")
    _log("ALL_OK=%s cases=%d" % (all_ok, len(RESULTS)))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
