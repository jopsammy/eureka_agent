# -*- coding: utf-8 -*-
"""W1 live structural probe: measure REAL shard_worker birth-time spread during cold start.

Concurrency proof independent of wall-time: if 7 shard_workers are born within a
short window (vs ~n*per serial), spawn is concurrent. Also reads kernel /healthz.pool.

Only touches this instance's ports (offset); never shared 23336/8770.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_prewarm_round as R  # noqa: E402

ROOT = R.ROOT
PY = R.PY
NO_WINDOW = R.NO_WINDOW


def attributed_shards(tag, kernel_port):
    """(pid, create_time) for aep.shard_worker whose ancestor chain references our instance."""
    import psutil
    out = []
    for pr in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmd = " ".join(pr.info["cmdline"] or [])
        except Exception:
            continue
        if "aep.shard_worker" not in cmd and "shard_worker" not in cmd:
            continue
        try:
            p = psutil.Process(pr.info["pid"])
            anc_ok = False
            cur = p
            for _ in range(6):
                try:
                    c = " ".join(cur.cmdline())
                except Exception:
                    c = ""
                if tag in c or str(kernel_port) in c:
                    anc_ok = True
                    break
                try:
                    cur = cur.parent()
                except Exception:
                    break
                if cur is None:
                    break
            if anc_ok:
                out.append((p.pid, p.create_time()))
        except Exception:
            continue
    return out


def _pool_shards(port):
    """Return list of (pid, shard_id) from kernel /healthz.pool; {} on failure."""
    try:
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", int(port), timeout=0.8)
        conn.request("GET", "/healthz", headers={"Connection": "close"})
        r = conn.getresponse(); body = r.read(); conn.close()
        j = json.loads(body)
        pool = j.get("pool") or (j.get("data") or {}).get("pool")
        if not isinstance(pool, dict):
            return []
        out = []
        for sh in pool.get("shards") or []:
            if isinstance(sh, dict) and isinstance(sh.get("pid"), int):
                out.append((sh["pid"], sh.get("shard_id")))
        return out
    except Exception:
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, default=236)
    ap.add_argument("--out", required=True)
    ap.add_argument("--evdir", required=True)
    ap.add_argument("--avail-floor-mb", type=float, default=6144.0)
    a = ap.parse_args()
    tag = "dev-%d" % a.offset
    evdir = Path(a.evdir).resolve(); evdir.mkdir(parents=True, exist_ok=True)
    runtime_dir = ROOT / "test_reports" / "instances" / tag / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    if R.free_mb() < a.avail_floor_mb:
        print("BLOCKED avail"); return 0
    env = os.environ.copy()
    env.update({"EUREKA_LAZY_RUNTIME": "1", "EUREKA_PREWARM": "1", "EUREKA_TARGET": "chatbox",
                "EUREKA_SPECTRUM_OFFSET": str(a.offset), "EUREKA_INSTANCE_TAG": tag,
                "EUREKA_ISOLATION": "full", "EUREKA_RUNTIME_EVENT_DIR": str(runtime_dir)})
    env.pop("EUREKA_RENDERER", None)
    ports = {"vite": 5173 + a.offset, "cdp": 9333 + a.offset, "api": 23333 + a.offset,
             "kernel": 23336 + a.offset, "bridge": 8770 + a.offset, "hsg": 8779 + a.offset}
    # clean precondition
    R.run_stop(env)
    t = time.monotonic()
    while time.monotonic() - t < 25:
        if R.port_free(ports["vite"]) and R.port_free(ports["cdp"]):
            break
        time.sleep(0.5)
    busy = [k for k in ("kernel", "bridge", "hsg") if not R.port_free(ports[k])]
    pre_reclaim = R.reclaim_own_leak(tag, ports, busy) if busy else []

    before = R.snapshot_files(runtime_dir)
    t0 = time.monotonic()
    parent = subprocess.Popen([PY, "start_dev.py", "--json", "--target", "chatbox"],
                              cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    births = {}
    first_seen = {}
    max_shards_live = 0
    events = []
    done = False
    while time.monotonic() - t0 < 150:
        now_t = time.monotonic()
        sh = _pool_shards(ports["kernel"])
        if sh:
            max_shards_live = max(max_shards_live, len(sh))
            for pid, sid in sh:
                if pid not in first_seen:
                    first_seen[pid] = now_t
        for pid, ct in attributed_shards(tag, ports["kernel"]):
            births[pid] = ct
        new = sorted(R.snapshot_files(runtime_dir) - before)
        for n in new:
            evs = R.read_jsonl(runtime_dir / n)
            if any(e.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped") for e in evs):
                events = evs; done = True; break
        if done:
            break
        time.sleep(0.1)
    try:
        parent.communicate(timeout=5)
    except Exception:
        try: parent.kill()
        except Exception: pass

    a_res = R.analyze(events)
    # kernel /healthz.pool (read BEFORE stop; shards still alive)
    pool_block = None
    try:
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", ports["kernel"], timeout=1.5)
        conn.request("GET", "/healthz", headers={"Connection": "close"})
        r = conn.getresponse(); body = r.read(); conn.close()
        try:
            j = json.loads(body)
            pool_block = j.get("pool") or j.get("data", {}).get("pool") if isinstance(j, dict) else None
        except Exception:
            pool_block = None
    except Exception as e:
        pool_block = {"error": str(e)[:120]}

    # Reliable shard birth times: pids reported by kernel /healthz.pool -> psutil create_time.
    shard_pids = []
    if isinstance(pool_block, dict):
        for sh in pool_block.get("shards") or []:
            if isinstance(sh, dict) and isinstance(sh.get("pid"), int):
                shard_pids.append(sh["pid"])
    try:
        import psutil
        for pid in shard_pids:
            try:
                births[pid] = psutil.Process(pid).create_time()
            except Exception:
                pass
    except Exception:
        pass
    times = sorted(births.values())
    spread = round((times[-1] - times[0]) * 1000.0, 1) if len(times) > 1 else 0.0
    diffs = [round((times[i + 1] - times[i]) * 1000.0, 1) for i in range(len(times) - 1)]

    fs_times = sorted(first_seen.values())
    fs_spread = round((fs_times[-1] - fs_times[0]) * 1000.0, 1) if len(fs_times) > 1 else 0.0
    fs_diffs = [round((fs_times[i + 1] - fs_times[i]) * 1000.0, 1) for i in range(len(fs_times) - 1)]

    res = {
        "offset": a.offset, "kernel_step_ms": (a_res.get("kernel") or {}).get("duration_ms"),
        "bridge_step_ms": (a_res.get("bridge") or {}).get("duration_ms"),
        "prewarm_total_ms": a_res.get("prewarm_total_ms"), "overlap": a_res.get("overlap"),
        "shard_count_observed": len(births),
        "shard_birth_spread_ms": spread,
        "shard_birth_diffs_ms": diffs,
        "concurrent_birth": (len(births) >= 2 and spread < 2500.0),
        "max_shards_live": max_shards_live,
        "healthz_first_seen_count": len(first_seen),
        "healthz_first_seen_spread_ms": fs_spread,
        "healthz_first_seen_diffs_ms": fs_diffs,
        "kernel_healthz_pool": pool_block,
        "pre_reclaim": pre_reclaim,
    }
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("shards_obs=%d birth_spread_ms=%s concurrent=%s kernel_ms=%s bridge_ms=%s recs=%s" % (
        res["shard_count_observed"], res["shard_birth_spread_ms"], res["concurrent_birth"],
        res["kernel_step_ms"], res["bridge_step_ms"], pre_reclaim))
    # stop + precise clean
    R.run_stop(env)
    busy = [k for k in ("kernel", "bridge", "hsg") if not R.port_free(ports[k])]
    if busy:
        print("post-stop reclaim:", R.reclaim_own_leak(tag, ports, busy))
    return 0


if __name__ == "__main__":
    sys.exit(main())
