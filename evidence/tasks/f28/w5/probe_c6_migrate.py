# -*- coding: utf-8 -*-
"""f28 W5 C6 live probe — legacy compact ledger key migration (append-only tombstone).

Two live layers:
  (A) The private bridge (28778) started AFTER the launcher seeded one LEGACY compact key and
      one v2 compact key into its private ledger. Its `main()` runs `migrate_legacy_compact_keys()`
      at startup. Assert: legacy key tombstoned (reason=legacy_compact_key_migrated), v2 + fork
      rows still active.
  (B) Current module `u0_capability_ledger.migrate_legacy_compact_keys()` on a fresh temp ledger:
      first call migrates legacy (returns it), second call is a no-op (idempotent); lookup(legacy)
      is None, lookup(v2) is not None.

`W5_RED=1` = counterfactual (assert legacy still active; expect AssertionError).
Code-level time wall: whole<=30s. Writes c6_migrate.json.
"""
import json
import os
import sys
import tempfile
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "c6_migrate.json")
LIVE_LEDGER = os.path.join(HERE, "bridge", "capability_ledger.jsonl")
SEED_LEGACY = "cap.compact:ses_w5seedlegacy:content-2-5ad100367af56761"
SEED_V2 = "cap.compact:ses_w5seedlegacy:content-v2-2-0123456789abcdef-Cherry-deepseek_deepseek-flash"
FORK_KEEP = "cap.fork:ses_w5seedlegacy:msg_seed:req_seed"
RED = os.environ.get("W5_RED") == "1"

WHOLE = 30.0
T0 = time.monotonic()
_abort = {"flag": False}
_timer = threading.Timer(WHOLE, lambda: _abort.__setitem__("flag", True))
_timer.daemon = True
_timer.start()


def check():
    if _abort["flag"] or (time.monotonic() - T0) > WHOLE:
        raise TimeoutError("whole_deadline (30s) exceeded")


def active_and_tombstoned(path):
    active, tombstoned = {}, {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            k = row.get("key")
            if not isinstance(k, str):
                continue
            if row.get("invalidated") is True:
                tombstoned[k] = row
                active.pop(k, None)
            else:
                active[k] = row
    return active, tombstoned


def main():
    result = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "red": RED, "layers": {},
              "verdict": "UNDECIDABLE"}
    # ---- (A) live bridge startup migration ----
    check()
    assert os.path.isfile(LIVE_LEDGER), "live private ledger missing"
    active, tomb = active_and_tombstoned(LIVE_LEDGER)
    result["layers"]["live_bridge"] = {
        "legacy_tombstoned": SEED_LEGACY in tomb,
        "legacy_tomb_reason": (tomb.get(SEED_LEGACY) or {}).get("reason"),
        "legacy_active": SEED_LEGACY in active,
        "v2_active": SEED_V2 in active,
        "fork_active": FORK_KEEP in active,
        "active_keys": sorted(active.keys()),
    }
    if RED:
        assert SEED_LEGACY in active, "RED counterfactual: legacy key NOT active after startup migration"
    assert SEED_LEGACY in tomb, "seeded legacy key not tombstoned by live bridge startup"
    assert (tomb[SEED_LEGACY].get("reason") == "legacy_compact_key_migrated"), "tombstone reason wrong"
    assert SEED_LEGACY not in active, "legacy key still active"
    assert SEED_V2 in active, "v2 key wrongly invalidated"
    assert FORK_KEEP in active, "fork key wrongly invalidated"

    # ---- (B) module-level migrate on a fresh temp ledger (idempotent) ----
    check()
    sys.path.insert(0, r"D:\eureka_agent\modules")
    tmp = tempfile.mkdtemp(prefix="f28_w5_migrate_")
    path = os.path.join(tmp, "ledger.jsonl")
    legacy = "cap.compact:ses_miglegacy:content-3-aaaaaaaaaaaaaaaa"
    v2 = "cap.compact:ses_miglegacy:content-v2-3-bbbbbbbbbbbbbbbb-Cherry-deepseek_deepseek-flash"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": legacy, "capability": "compact", "response": True,
                             "session_id": "ses_miglegacy", "resource_ids": [], "ts": int(time.time() * 1000)}) + "\n")
        fh.write(json.dumps({"key": v2, "capability": "compact", "response": True,
                             "session_id": "ses_miglegacy", "resource_ids": [], "ts": int(time.time() * 1000)}) + "\n")
    os.environ["EUREKA_CAPABILITY_LEDGER_PATH"] = path
    import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
    ledger.reset_cache()
    first = ledger.migrate_legacy_compact_keys()
    second = ledger.migrate_legacy_compact_keys()
    result["layers"]["module"] = {
        "first_migrated": first, "second_migrated": second,
        "legacy_lookup_is_none": ledger.lookup(legacy) is None,
        "v2_lookup_not_none": ledger.lookup(v2) is not None,
    }
    assert first == [legacy], "first migrate did not tombstone exactly the legacy key: %r" % (first,)
    assert second == [], "migrate not idempotent (second call returned %r)" % (second,)
    assert ledger.lookup(legacy) is None, "legacy still active after migrate"
    assert ledger.lookup(v2) is not None, "v2 wrongly removed"

    result["checks"] = {"live_startup_legacy_tombstoned": True, "live_v2_retained": True,
                        "module_migrate_idempotent": True}
    result["verdict"] = "PASS"
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.monotonic() - T0, 2)
    _write(result)
    print(json.dumps({"verdict": "PASS", "live": result["layers"]["live_bridge"],
                      "module_first": first, "elapsed_s": result["elapsed_s"]}, ensure_ascii=False))
    return 0


def _write(obj):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    try:
        rc = main()
    except AssertionError as exc:
        _write({"red": RED, "verdict": "RED_EXPECTED_FAIL" if RED else "FAIL",
                "error": "AssertionError: %s" % exc, "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ASSERTION", exc, flush=True)
        rc = 1
    except Exception as exc:  # noqa: BLE001
        _write({"red": RED, "verdict": "UNDECIDABLE", "error": "%s: %s" % (type(exc).__name__, exc),
                "elapsed_s": round(time.monotonic() - T0, 2)})
        print("ERROR", type(exc).__name__, exc, flush=True)
        rc = 2
    finally:
        _timer.cancel()
    sys.exit(rc)
