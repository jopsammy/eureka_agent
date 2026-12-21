"""Read-only root-cause reproduction: default adaptive autoscale drains (interrupts)
an in-flight turn shortly after a prompt.

Isolated: real gateway on a temp DB + real shard subprocesses on ephemeral ports.
No shared kernel (23336) / bridge touched. Bounded by wall-clock deadline + finally cleanup.

Scenario A (default adaptive): min=1, max=8, target=8 -> initial_n=7 shards.
Scenario B (control, fixed single shard): min=max=1 -> 1 shard.

Synthetic turn (EUREKA_MODEL_RUNNER=legacy, EUREKA_TURN_STEPS) keeps the turn busy
without any real model/provider call.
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

DEADLINE = time.monotonic() + 240.0  # hard budget for the whole script


def _now():
    return time.monotonic()


def _past_deadline():
    return _now() > DEADLINE


def _events(port, sid):
    try:
        return port.fetch_events(session_id=sid, after_seq=-1, limit=2000)
    except Exception:
        return []


def _terminal(port, sid):
    for row in reversed(_events(port, sid)):
        if row.get("type") == "session.terminal":
            return row
    return None


def run_scenario(name, *, shards, mode, min_shards, max_shards, target_shards,
                 do_autoscale):
    print(f"\n===== SCENARIO {name} =====")
    print(f"config: mode={mode} min={min_shards} max={max_shards} "
          f"target_shards={target_shards} autoscale_tick={'on' if do_autoscale else 'off'}")
    db_path = temp_db(f"autoscale_repro_{name}")
    gateway = None
    stack = None
    try:
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token, shards=shards,
                           mode=mode, min_shards=min_shards, max_shards=max_shards,
                           target_shards=target_shards, target_sessions_per_shard=16,
                           turn_steps=1000, turn_step_ms=20, scale_cooldown_ms=5000)
        pool = stack["pool"]
        router = stack["router"]
        port = stack["port"]
        host, hport = stack["host"], stack["http_port"]

        alive = pool.alive_shards()
        print(f"initial shards = {len(alive)} -> {alive}")

        # create session
        st, frame = h_http(host, hport, "POST", "/session",
                           {"agent": "eureka", "model": {"provider": "p", "model_id": "m"}})
        assert st == 201, (st, frame)
        sid = frame["session_id"]
        shard = pool.shard_of(sid)
        print(f"session={sid} placed_on={shard}")

        # submit prompt -> busy turn
        st, pf = h_http(host, hport, "POST", f"/session/{sid}/prompt", {"text": "hello"})
        print(f"prompt status={st}")

        # wait until busy (bounded)
        def _busy():
            s, stt = h_http(host, hport, "GET", f"/session/{sid}/state")
            return stt.get("state") == "busy"
        h_wait(_busy, timeout=8.0, interval=0.05)
        s, stt = h_http(host, hport, "GET", f"/session/{sid}/state")
        active_total = pool.total_active_sessions()
        print(f"state_before_tick={stt.get('state')} active_total={active_total} "
              f"shards_now={len(pool.alive_shards())}")

        term_before = _terminal(port, sid)
        print(f"terminal_before_tick={'NONE' if term_before is None else term_before.get('data',{}).get('reason')}")

        result = None
        decision = None
        if do_autoscale:
            # Mirror server.py: Autoscaler(pool, migrator=router.drain); avail probe pinned high
            # so the resource guard is out of the picture -> isolate occupancy-based shrink.
            scaler = Autoscaler(pool, migrator=router.drain, avail_probe=lambda: 20000)
            decision = scaler.evaluate(active_sessions=active_total)
            print(f"autoscale_decision: action={decision.action} reason={decision.reason} "
                  f"desired={decision.desired} current={decision.current} "
                  f"occupancy={decision.occupancy} cooldown_hit={decision.cooldown_hit}")
            result = scaler.run_once(active_sessions=active_total)
            print(f"autoscale_run_once: action={result.action} applied={result.applied} "
                  f"result={json.dumps(result.result, ensure_ascii=False)}")
        else:
            print("autoscale skipped (fixed control)")

        # give interrupt a moment to land
        time.sleep(1.2)
        term = _terminal(port, sid)
        s, stt2 = h_http(host, hport, "GET", f"/session/{sid}/state")
        out = {
            "scenario": name,
            "initial_shards": len(alive),
            "shard_ids": alive,
            "placed_on": shard,
            "state_before_tick": stt.get("state"),
            "active_total_before_tick": active_total,
            "decision": None if decision is None else decision.to_dict(),
            "run_once": None if result is None else {
                "action": result.action, "applied": result.applied,
                "result": result.result,
            },
            "state_after": stt2.get("state"),
            "terminal": None if term is None else {
                "reason": term.get("data", {}).get("reason"),
                "cause": term.get("data", {}).get("cause"),
                "interrupt_id": term.get("data", {}).get("interrupt_id"),
                "executor_shard_id": term.get("data", {}).get("executor_shard_id"),
                "error_code": term.get("data", {}).get("error_code"),
            },
        }
        print("RESULT: " + json.dumps(out, ensure_ascii=False))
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


def main():
    print(f"avail_check_start now={_now():.1f} deadline={DEADLINE:.1f}")
    results = []
    try:
        results.append(run_scenario("A_default_adaptive",
                                    shards=8, mode="adaptive", min_shards=1, max_shards=8,
                                    target_shards=8, do_autoscale=True))
        if not _past_deadline():
            results.append(run_scenario("B_fixed_single",
                                        shards=1, mode="fixed", min_shards=1, max_shards=1,
                                        target_shards=1, do_autoscale=False))
        else:
            print("DEADLINE hit before scenario B; skipping control")
    except Exception:
        traceback.print_exc()
    print("\n===== SUMMARY =====")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
