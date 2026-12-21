"""E2E AFTER-fix verification (busy-defer landed).

Isolated real gateway (temp DB) + real shard subprocesses. No shared kernel/bridge.
Bounded by wall-clock deadline + finally cleanup.

Scenario A (default adaptive, 7 shards):
  A1 busy on victim -> run_once must DEFER (no interrupt, no terminal, shards retained)
  A2 turn ends (idle) -> run_once must SHRINK to 1 (migrate idle), no terminal
Scenario B (fixed single shard): busy -> autoscaler holds, no interrupt.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback

REPO = r"D:\eureka_agent"
MOD = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
SESS = os.path.join(MOD, "session")
AEP = os.path.join(MOD, "aep")
for p in (REPO, MOD, SESS, AEP):
    if p not in sys.path:
        sys.path.insert(0, p)

from e2e_harness import (http as h_http, start_exec, start_gateway, stop_exec,
                         temp_db, wait as h_wait)
from autoscaler import Autoscaler

DEADLINE = time.monotonic() + 240.0


def _past():
    return time.monotonic() > DEADLINE


def _terminal_of(port, sid):
    try:
        rows = port.fetch_events(session_id=sid, after_seq=-1, limit=2000)
    except Exception:
        return None
    for row in reversed(rows):
        if row.get("type") == "session.terminal":
            return row
    return None


def _create(stack):
    st, frame = h_http(stack["host"], stack["http_port"], "POST", "/session",
                       {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
    assert st == 201, (st, frame)
    return frame["session_id"]


def scenario_a():
    print("\n===== SCENARIO A (default adaptive, 7 shards) =====")
    db = temp_db("busy_defer_a")
    gw = None
    stack = None
    try:
        gw, token = start_gateway(db)
        stack = start_exec(gateway_url=gw.write_url, token=token, shards=8,
                           mode="adaptive", min_shards=1, max_shards=8, target_shards=8,
                           target_sessions_per_shard=16, turn_steps=300, turn_step_ms=20,
                           scale_cooldown_ms=5000)
        pool, router, port = stack["pool"], stack["router"], stack["port"]
        host, hport = stack["host"], stack["http_port"]
        alive = pool.alive_shards()
        keep = alive[0]
        print(f"initial shards={len(alive)} -> {alive} (target=1 keeps {keep})")

        victim_sid = victim_shard = None
        for i in range(14):
            sid = _create(stack)
            shard = pool.shard_of(sid)
            print(f"  create[{i}] {sid} -> {shard}")
            if shard and shard != keep:
                victim_sid, victim_shard = sid, shard
                break
        assert victim_sid, "no victim placement"
        print(f"victim session={victim_sid} on {victim_shard}")

        st, _ = h_http(host, hport, "POST", f"/session/{victim_sid}/prompt", {"text": "hi"})
        print(f"prompt status={st}")
        h_wait(lambda: h_http(host, hport, "GET", f"/session/{victim_sid}/state")[1].get("state") == "busy",
               timeout=8.0, interval=0.05)
        _, stt = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
        active = pool.total_active_sessions()
        print(f"state_before_tick={stt.get('state')} active_total={active}")

        scaler = Autoscaler(pool, migrator=router.drain, avail_probe=lambda: 20000)
        d1 = scaler.run_once(active_sessions=active)
        term1 = _terminal_of(port, victim_sid)
        _, stt1 = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
        shards1 = pool.alive_shards()
        print(f"A1 run_once: action={d1.action} applied={d1.applied} "
              f"reason={d1.result.get('reason')} shards={len(shards1)} "
              f"state_after={stt1.get('state')} terminal={'NONE' if term1 is None else term1.get('data')}")
        a1 = {
            "action": d1.action, "applied": d1.applied,
            "reason": d1.result.get("reason"),
            "deferred_victims": d1.result.get("deferred_victims"),
            "busy_sessions": d1.result.get("busy_sessions"),
            "shards": len(shards1),
            "state_after": stt1.get("state"),
            "terminal": None if term1 is None else term1.get("data"),
        }

        # wait for turn to end (idle) then shrink
        def _idle():
            _, s = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
            return s.get("state") in ("idle", "terminal")
        h_wait(_idle, timeout=15.0, interval=0.1)
        _, stt2 = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
        d2 = scaler.run_once(active_sessions=pool.total_active_sessions())
        term2 = _terminal_of(port, victim_sid)
        shards2 = pool.alive_shards()
        print(f"A2 run_once: state_before={stt2.get('state')} action={d2.action} "
              f"applied={d2.applied} reason={d2.result.get('reason')} shards={len(shards2)} "
              f"terminal={'NONE' if term2 is None else term2.get('data')}")
        a2 = {
            "state_before": stt2.get("state"),
            "action": d2.action, "applied": d2.applied,
            "reason": d2.result.get("reason"),
            "shards": len(shards2),
            "terminal": None if term2 is None else term2.get("data"),
            "defer_total": scaler.status().get("defer_total"),
        }
        return {"A1": a1, "A2": a2}
    finally:
        try:
            if stack is not None:
                stop_exec(stack)
        except Exception:
            traceback.print_exc()
        try:
            if gw is not None:
                gw.stop()
        except Exception:
            traceback.print_exc()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db + suffix)
            except OSError:
                pass


def scenario_b():
    print("\n===== SCENARIO B (fixed single shard) =====")
    db = temp_db("busy_defer_b")
    gw = None
    stack = None
    try:
        gw, token = start_gateway(db)
        stack = start_exec(gateway_url=gw.write_url, token=token, shards=1, mode="fixed",
                           min_shards=1, max_shards=1, target_shards=1,
                           turn_steps=300, turn_step_ms=20)
        pool, router, port = stack["pool"], stack["router"], stack["port"]
        host, hport = stack["host"], stack["http_port"]
        alive = pool.alive_shards()
        print(f"initial shards={len(alive)} -> {alive}")
        sid = _create(stack)
        shard = pool.shard_of(sid)
        st, _ = h_http(host, hport, "POST", f"/session/{sid}/prompt", {"text": "hi"})
        h_wait(lambda: h_http(host, hport, "GET", f"/session/{sid}/state")[1].get("state") == "busy",
               timeout=8.0, interval=0.05)
        scaler = Autoscaler(pool, migrator=router.drain, avail_probe=lambda: 20000)
        d = scaler.run_once(active_sessions=pool.total_active_sessions())
        time.sleep(0.5)
        term = _terminal_of(port, sid)
        print(f"run_once: action={d.action} reason={d.result.get('reason') if d.result else d.reason} "
              f"shards={len(pool.alive_shards())} terminal={'NONE' if term is None else term.get('data')}")
        return {
            "shard": shard, "action": d.action,
            "shards": len(pool.alive_shards()),
            "terminal": None if term is None else term.get("data"),
        }
    finally:
        try:
            if stack is not None:
                stop_exec(stack)
        except Exception:
            traceback.print_exc()
        try:
            if gw is not None:
                gw.stop()
        except Exception:
            traceback.print_exc()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db + suffix)
            except OSError:
                pass


def main():
    out = {}
    try:
        out["A"] = scenario_a()
        if not _past():
            out["B"] = scenario_b()
        else:
            print("DEADLINE before B")
    except Exception:
        traceback.print_exc()
    print("\n===== SUMMARY (AFTER fix) =====")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
