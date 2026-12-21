# -*- coding: utf-8 -*-
"""Probe the shard-side wiring used by router.active_session_ids().

Read-only: starts an isolated server on 24190 against a DB copy, then calls the
shard endpoint `GET /session?state=busy` (the exact path active_session_ids
uses) plus shard `/session/status`, and a bogus state for a negative control.
Cleans up only its own PID tree.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import measure_verify as mv  # noqa: E402

OUT = os.path.join(HERE, "shard_wiring_probe.json")
FAST_DB = os.path.join(HERE, "db", "truth_fast.db")


def main() -> int:
    result = {"port": mv.FAST_PORT, "db": FAST_DB}
    proc, out, err, _op, _ep = mv.start_server(mv.FAST_PORT, FAST_DB, True, "wiring")
    try:
        health = mv.wait_health(mv.FAST_PORT, 60.0)
        result["health_ok"] = health.get("ok")
        if not health.get("ok"):
            result["status"] = "health_not_ready"
            return 1
        shards = health["body"]["pool"]["shards"]
        shard_port = int(shards[0]["port"])
        result["shard_port"] = shard_port
        # exact path active_session_ids uses
        r1 = mv.http_get(shard_port, "/session?state=busy&limit=200", 10.0)
        body1 = r1.pop("body")
        r1["json"] = json.loads(body1.decode("utf-8")) if body1 else None
        result["state_busy"] = r1
        # shard-native status (should be fast / O(busy))
        r2 = mv.http_get(shard_port, "/session/status", 10.0)
        r2.pop("body", None)
        result["shard_status"] = r2
        # negative control: bogus state must be rejected (route parses state)
        r3 = mv.http_get(shard_port, "/session?state=bogus", 10.0)
        r3.pop("body", None)
        result["state_bogus"] = r3
        result["status"] = "measured"
        return 0
    finally:
        result["cleanup"] = mv.stop_server(proc)
        for f in (out, err):
            try:
                f.close()
            except Exception:
                pass
        result["port_free_after"] = mv.port_free(mv.FAST_PORT)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(OUT)


if __name__ == "__main__":
    sys.exit(main())
