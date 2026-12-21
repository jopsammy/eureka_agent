"""Targeted reproduction: session placed on a NON-kept shard (shrink_to keeps only
the first `target` shards; with target=1 keep=[shard-1], victims=shard-2..7).
This mirrors the field report `executor_shard_id=shard-4`.

Isolated real gateway (temp DB) + real shard subprocesses. No shared kernel/bridge.
Bounded by wall-clock deadline + finally cleanup.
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


def _past_deadline():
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


def main():
    print(f"start now={time.monotonic():.1f} deadline={DEADLINE:.1f}")
    db_path = temp_db("autoscale_repro_targeted")
    gateway = None
    stack = None
    try:
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token, shards=8,
                           mode="adaptive", min_shards=1, max_shards=8, target_shards=8,
                           target_sessions_per_shard=16, turn_steps=1000, turn_step_ms=20,
                           scale_cooldown_ms=5000)
        pool, router, port = stack["pool"], stack["router"], stack["port"]
        host, hport = stack["host"], stack["http_port"]
        alive = pool.alive_shards()
        keep_first = alive[0]
        print(f"initial shards={len(alive)} -> {alive} (shrink target=1 keeps {keep_first})")

        # create sessions until one lands on a NON-kept shard (a victim)
        victim_sid = None
        victim_shard = None
        created = []
        for i in range(14):
            st, frame = h_http(host, hport, "POST", "/session",
                               {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
            assert st == 201, (st, frame)
            sid = frame["session_id"]
            created.append(sid)
            shard = pool.shard_of(sid)
            print(f"  create[{i}] {sid} -> {shard}")
            if shard and shard != keep_first:
                victim_sid, victim_shard = sid, shard
                break
        assert victim_sid is not None, "no victim-shard placement found"
        print(f"chosen busy session={victim_sid} on VICTIM shard={victim_shard}")

        # prompt only the victim session -> busy turn
        st, pf = h_http(host, hport, "POST", f"/session/{victim_sid}/prompt", {"text": "hello"})
        print(f"prompt status={st}")

        def _busy():
            s, stt = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
            return stt.get("state") == "busy"
        h_wait(_busy, timeout=8.0, interval=0.05)
        s, stt = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
        active_total = pool.total_active_sessions()
        print(f"state_before_tick={stt.get('state')} active_total={active_total} "
              f"shards_now={len(pool.alive_shards())}")
        print(f"terminal_before_tick={'NONE' if _terminal_of(port, victim_sid) is None else 'PRESENT'}")

        scaler = Autoscaler(pool, migrator=router.drain, avail_probe=lambda: 20000)
        decision = scaler.evaluate(active_sessions=active_total)
        print(f"autoscale_decision: action={decision.action} reason={decision.reason} "
              f"desired={decision.desired} current={decision.current} occupancy={decision.occupancy}")
        result = scaler.run_once(active_sessions=active_total)
        print(f"autoscale_run_once: action={result.action} applied={result.applied} "
              f"result={json.dumps(result.result, ensure_ascii=False)}")

        time.sleep(1.5)
        term = _terminal_of(port, victim_sid)
        s, stt2 = h_http(host, hport, "GET", f"/session/{victim_sid}/state")
        out = {
            "initial_shards": len(alive),
            "shard_ids": alive,
            "keep_shard": keep_first,
            "victim_session": victim_sid,
            "victim_shard": victim_shard,
            "state_before_tick": stt.get("state"),
            "active_total_before_tick": active_total,
            "decision": decision.to_dict(),
            "run_once": {"action": result.action, "applied": result.applied, "result": result.result},
            "state_after": stt2.get("state"),
            "terminal": None if term is None else {
                "reason": term.get("data", {}).get("reason"),
                "cause": term.get("data", {}).get("cause"),
                "interrupt_id": term.get("data", {}).get("interrupt_id"),
                "executor_shard_id": term.get("data", {}).get("executor_shard_id"),
                "error_code": term.get("data", {}).get("error_code"),
            },
        }
        print("RESULT: " + json.dumps(out, ensure_ascii=False, indent=2))
        return out
    finally:
        try:
            if stack is not None:
                stop_exec(stack)
        except Exception:
            traceback.print_exc()
        try:
            if gateway is not None:
                gateway.stop()
        except Exception:
            traceback.print_exc()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass


if __name__ == "__main__":
    main()
