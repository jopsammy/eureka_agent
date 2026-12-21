# -*- coding: utf-8 -*-
"""f28 W5 C6 live probe — cross-process directory lock (real processes, real FS).

Uses the current `模块0_核适配层.u0_capability_ledger.interprocess_key_lock` (directory lock,
os.mkdir atomic + stale reclaim). Two child processes race for the same key while one holds it:
  - B must acquire only AFTER A releases (no overlapping hold);
  - lock dir is removed on release;
  - a stale lock dir (old mtime) is reclaimed and acquired.

`W5_RED=1` = counterfactual (assert overlap; expect AssertionError).
Code-level time wall: whole<=60s. Writes c6_lock.json.
"""
import json
import os
import subprocess
import sys
import threading
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "c6_lock.json")
WORKER = os.path.join(HERE, "lock_worker.py")
BASE = os.path.join(HERE, "locktest")
LEDGER = os.path.join(BASE, "ledger.jsonl")
RED = os.environ.get("W5_RED") == "1"
KEY = "cap.compact:ses_w5lock:content-v2-0-empty"

WHOLE = 60.0
T0 = time.monotonic()
_abort = {"flag": False}
_timer = threading.Timer(WHOLE, lambda: _abort.__setitem__("flag", True))
_timer.daemon = True
_timer.start()


def check():
    if _abort["flag"] or (time.monotonic() - T0) > WHOLE:
        raise TimeoutError("whole_deadline (60s) exceeded")


def read_events(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return []


def lock_dir_for(key):
    sys.path.insert(0, r"D:\eureka_agent\modules")
    os.environ["EUREKA_CAPABILITY_LEDGER_PATH"] = LEDGER
    import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
    return ledger, ledger._lock_path(key)


def main():
    result = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "red": RED,
              "steps": {}, "verdict": "UNDECIDABLE"}
    os.makedirs(BASE, exist_ok=True)
    ledger, lock_dir = lock_dir_for(KEY)
    out_a = os.path.join(BASE, "a.json")
    out_b = os.path.join(BASE, "b.json")
    for p in (out_a, out_b):
        try:
            os.remove(p)
        except OSError:
            pass
    try:
        os.rmdir(lock_dir)
    except OSError:
        pass

    env = os.environ.copy()
    env["EUREKA_CAPABILITY_LEDGER_PATH"] = LEDGER
    env["PYTHONPATH"] = r"D:\eureka_agent\modules"
    nowin = 0x08000000 if os.name == "nt" else 0
    a = subprocess.Popen([sys.executable, WORKER, LEDGER, KEY, "1.5", out_a],
                         env=env, creationflags=nowin,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # wait until A has actually acquired, then launch B
    acquired_a = False
    end = time.monotonic() + 8
    while time.monotonic() < end:
        check()
        ev = read_events(out_a)
        if ev and ev[0].get("acquired"):
            acquired_a = True
            break
        time.sleep(0.05)
    b = subprocess.Popen([sys.executable, WORKER, LEDGER, KEY, "0.0", out_b],
                         env=env, creationflags=nowin,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a.wait(timeout=20)
    b.wait(timeout=20)
    ev_a, ev_b = read_events(out_a), read_events(out_b)
    acq_a = next((e["t"] for e in ev_a if "acquired" in e and e["acquired"]), None)
    rel_a = next((e["released"] for e in ev_a if "released" in e), None)
    acq_b = next((e["t"] for e in ev_b if "acquired" in e and e["acquired"]), None)
    result["steps"]["race"] = {"acquired_a": acquired_a, "acq_a": acq_a, "rel_a": rel_a,
                               "acq_b": acq_b, "ev_a": ev_a, "ev_b": ev_b}
    assert acquired_a and acq_a, "worker A never acquired"
    assert acq_b, "worker B never acquired"
    # no overlap: B acquired only after A released
    no_overlap = acq_b >= (rel_a if rel_a else acq_a) - 0.05
    result["steps"]["no_overlap"] = no_overlap
    result["steps"]["lock_dir_after_release"] = {"exists": os.path.isdir(lock_dir)}
    assert not os.path.isdir(lock_dir), "lock dir not removed after release"
    if RED:
        # counterfactual: if the lock were absent, B would acquire while A still held.
        assert acq_b < acq_a, "RED counterfactual: B did NOT acquire before A (lock held)"
    assert no_overlap, "overlapping hold: B acquired before A released (no mutual exclusion)"

    # stale reclaim
    stale_key = "cap.compact:ses_w5lockstale:content-v2-0-empty"
    stale_dir = ledger._lock_path(stale_key)
    os.makedirs(ledger.locks_dir(), exist_ok=True)
    os.makedirs(stale_dir, exist_ok=True)
    old = time.time() - 3600
    os.utime(stale_dir, (old, old))
    t_st = time.monotonic()
    with ledger.interprocess_key_lock(stale_key, timeout_s=3.0, stale_s=60.0) as acquired:
        stale_ok = bool(acquired)
        stale_elapsed = round(time.monotonic() - t_st, 3)
    result["steps"]["stale_reclaim"] = {"acquired": stale_ok, "elapsed_s": stale_elapsed,
                                        "dir_after": os.path.isdir(stale_dir)}
    assert stale_ok, "stale lock not reclaimed"
    assert not os.path.isdir(stale_dir), "stale lock dir not removed"

    result["checks"] = {"mutual_exclusion_no_overlap": no_overlap,
                        "release_removes_dir": True, "stale_reclaimed": True}
    result["verdict"] = "PASS"
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.monotonic() - T0, 2)
    _write(result)
    print(json.dumps({"verdict": "PASS", "no_overlap": no_overlap,
                      "acq_idx": result["steps"]["race"]["acq_a"], "acq_b": acq_b,
                      "stale_elapsed_s": stale_elapsed, "elapsed_s": result["elapsed_s"]}, ensure_ascii=False))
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
