# -*- coding: utf-8 -*-
"""Independent prewarm measurement driver (prewarm_opt verify leaf).

Launches a REAL dev instance via start_dev.py with chatbox+lazy+prewarm env,
waits for the runtime JSONL to record `prewarm_done` (async prewarm), then stops
the instance precisely via `start_dev.py --stop`. Read-only wrt product code.

Cold mode: full isolation at a dedicated offset (own kernel/bridge). Never touches
shared 23336/8770. Warm mode intentionally not offered here (shared face must not
be started/restarted without coordination).

Outputs one JSON row to --out (append). Writes only under the given evidence dir.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
NO_WINDOW = 0x08000000
PY = sys.executable


def free_mb():
    try:
        import psutil  # type: ignore
        return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
    except Exception:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        s = MS(); s.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return float(s.ullAvailPhys) / (1024.0 * 1024.0)


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def run_stop(env, timeout=90):
    try:
        p = subprocess.run([PY, "start_dev.py", "--stop"], cwd=str(ROOT), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=NO_WINDOW)
        return {"rc": p.returncode, "tail": (p.stdout or "")[-400:]}
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "tail": ""}
    except Exception as e:  # noqa: BLE001
        return {"rc": "error", "tail": "%s: %s" % (type(e).__name__, e)}


def snapshot_files(d):
    d = Path(d)
    if not d.exists():
        return set()
    return {p.name for p in d.glob("*.jsonl")}


def sample_resources(tag, kernel_port, bridge_port):
    """Best-effort: count shard_worker under this instance's guardian + RSS + avail."""
    try:
        import psutil
    except Exception:
        return None
    try:
        guardian = None
        for pr in psutil.process_iter(["pid", "cmdline"]):
            try:
                cmd = " ".join(pr.info["cmdline"] or [])
            except Exception:
                continue
            if "kernel_guardian" in cmd and (tag in cmd or str(kernel_port) in cmd):
                guardian = psutil.Process(pr.info["pid"])
                break
        procs = []
        if guardian is not None:
            procs = [guardian] + guardian.children(recursive=True)
        shards = 0
        rss = 0
        births = []
        for pr in procs:
            try:
                cmd = " ".join(pr.cmdline())
                rss += pr.memory_info().rss
                if "shard_worker" in cmd:
                    shards += 1
                    try:
                        births.append((pr.pid, pr.create_time()))
                    except Exception:
                        pass
            except Exception:
                continue
        return {"shards": shards, "rss_mb": rss / 1048576.0, "avail_mb": free_mb(), "births": births}
    except Exception:
        return None


def read_jsonl(p):
    out = []
    try:
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def analyze(events):
    events = sorted(events, key=lambda e: e.get("seq") or 0)
    run_ids = {e.get("run_id") for e in events}
    seq_ok = all(e.get("seq") == i + 1 for i, e in enumerate(events))
    run_id_const = len(run_ids) == 1
    def find(pred):
        for e in events:
            if pred(e):
                return e
        return None
    started = find(lambda e: e.get("event") == "prewarm_started")
    done = find(lambda e: e.get("event") == "prewarm_done")
    degraded = find(lambda e: e.get("event") == "prewarm_degraded")
    skipped = find(lambda e: e.get("event") == "prewarm_skipped")
    k = find(lambda e: e.get("event") == "prewarm_step" and e.get("step") == "kernel")
    b = find(lambda e: e.get("event") == "prewarm_step" and e.get("step") == "bridge")
    chatbox = find(lambda e: e.get("event") == "chatbox_ready")
    def interval(ev):
        if not ev:
            return None
        end = ev.get("elapsed_ms")
        dur = ev.get("duration_ms")
        if end is None or dur is None:
            return None
        return [int(end) - int(dur), int(end)]
    ki, bi = interval(k), interval(b)
    overlap = None
    if ki and bi:
        overlap = (min(ki[1], bi[1]) - max(ki[0], bi[0])) > 0
    total = None
    if started and done:
        total = int(done.get("elapsed_ms")) - int(started.get("elapsed_ms"))
    res_gate = any("resource_gate" in str(e.get("error_code") or "") for e in events) or bool(skipped and "resource_gate" in str((skipped or {}).get("error_code") or ""))
    k_ok = bool(k and k.get("status") == "ok")
    b_ok = bool(b and b.get("status") == "ok")
    done_ok = bool(done and done.get("status") == "ok")
    # Verdict
    if not events:
        verdict, reason = "UNDECIDABLE", "no_runtime_events"
    elif not seq_ok or not run_id_const:
        verdict, reason = "UNDECIDABLE", "seq_or_runid_broken"
    elif skipped or res_gate:
        verdict, reason = "FAIL", "prewarm_skipped_or_resource_gate"
    elif degraded and not done_ok:
        verdict, reason = "FAIL", "prewarm_degraded"
    elif not (started and k and b and done_ok):
        verdict, reason = "UNDECIDABLE", "prewarm_events_incomplete"
    elif not (k_ok and b_ok):
        verdict, reason = "FAIL", "kernel_or_bridge_not_ok"
    elif overlap is not True:
        verdict, reason = "FAIL", "no_interval_overlap(serial?)"
    else:
        verdict, reason = "PASS", None
    return {
        "seq_ok": seq_ok, "run_id_const": run_id_const, "event_count": len(events),
        "prewarm_started_ms": started.get("elapsed_ms") if started else None,
        "prewarm_done_ms": done.get("elapsed_ms") if done else None,
        "prewarm_total_ms": total,
        "kernel": {"status": (k or {}).get("status"), "elapsed_ms": (k or {}).get("elapsed_ms"),
                   "duration_ms": (k or {}).get("duration_ms"), "interval": ki,
                   "error_code": (k or {}).get("error_code")},
        "bridge": {"status": (b or {}).get("status"), "elapsed_ms": (b or {}).get("elapsed_ms"),
                   "duration_ms": (b or {}).get("duration_ms"), "interval": bi,
                   "error_code": (b or {}).get("error_code")},
        "overlap": overlap,
        "chatbox_ready_ms": chatbox.get("elapsed_ms") if chatbox else None,
        "resource_gate": res_gate,
        "prewarm_degraded": bool(degraded),
        "prewarm_skipped": bool(skipped),
        "verdict": verdict, "reason": reason,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cold"], default="cold")
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--idx", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--evdir", required=True)
    ap.add_argument("--timeout-s", type=float, default=150.0)
    ap.add_argument("--avail-floor-mb", type=float, default=6144.0)
    a = ap.parse_args()

    tag = "dev-%d" % a.offset
    evdir = Path(a.evdir).resolve()
    evdir.mkdir(parents=True, exist_ok=True)
    runtime_dir = ROOT / "test_reports" / "instances" / tag / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)

    row = {"schema": "prewarm-verify/v1", "mode": a.mode, "idx": a.idx, "tag": tag,
           "offset": a.offset, "ts": now_iso(), "evdir": str(evdir)}
    avail = free_mb()
    row["avail_mb_before"] = round(avail, 1)
    if avail < a.avail_floor_mb:
        row.update({"verdict": "BLOCKED", "reason": "avail_lt_floor"})
        _append(a.out, row)
        print("BLOCKED avail", round(avail))
        return 0

    env = os.environ.copy()
    env["EUREKA_LAZY_RUNTIME"] = "1"
    env["EUREKA_PREWARM"] = "1"
    env["EUREKA_TARGET"] = "chatbox"
    env["EUREKA_SPECTRUM_OFFSET"] = str(a.offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    env["EUREKA_ISOLATION"] = "full"
    env["EUREKA_RUNTIME_EVENT_DIR"] = str(runtime_dir)
    for k in ("EUREKA_RENDERER",):
        env.pop(k, None)  # use start_dev default (dev), avoid stale prebuilt gate

    ports = {"vite": 5173 + a.offset, "cdp": 9333 + a.offset, "api": 23333 + a.offset,
             "kernel": 23336 + a.offset, "bridge": 8770 + a.offset, "hsg": 8779 + a.offset}

    # idempotent pre-clean of THIS instance only
    run_stop(env)
    t_clean = time.monotonic()
    while time.monotonic() - t_clean < 30:
        if port_free(ports["vite"]) and port_free(ports["cdp"]):
            break
        time.sleep(0.5)

    # Cold precondition: private kernel/bridge/HSG must be truly free AND stay free
    # for a settle window. A leftover guardian may respawn the kernel ~50s after the
    # child dies; ensure we don't measure an attach as if it were a cold spawn.
    flapped = []
    settle_deadline = time.monotonic() + 14
    while time.monotonic() < settle_deadline:
        busy = [k for k in ("kernel", "bridge", "hsg") if not port_free(ports[k])]
        if busy:
            flapped += reclaim_own_leak(tag, ports, busy)
            time.sleep(0.6)
            continue
        stable = True
        for _ in range(8):
            time.sleep(0.4)
            if any(not port_free(ports[k]) for k in ("kernel", "bridge", "hsg")):
                stable = False
                break
        if stable:
            break
    busy = [k for k in ("kernel", "bridge", "hsg") if not port_free(ports[k])]
    if busy:
        row.update({"verdict": "BLOCKED", "reason": "private_ports_not_free:" + ",".join(busy),
                    "preflight_reclaim": flapped})
        _append(a.out, row)
        print("BLOCKED private ports still busy:", busy)
        run_stop(env)
        return 0
    row["preflight_reclaim"] = flapped

    before = snapshot_files(runtime_dir)
    t0 = time.monotonic()
    deadline = t0 + a.timeout_s
    parent = subprocess.Popen([PY, "start_dev.py", "--json", "--target", "chatbox"],
                              cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace",
                              creationflags=NO_WINDOW)

    new_files = []
    events = []
    target_file = None
    parent_out = ""
    peak_shards = 0
    peak_rss_mb = 0.0
    min_avail_mb = free_mb()
    shard_births = {}
    try:
        while time.monotonic() < deadline:
            cur = snapshot_files(runtime_dir)
            new = sorted(cur - before)
            if new:
                new_files = new
                candidates = [runtime_dir / n for n in new]
                best = None
                for c in candidates:
                    evs = read_jsonl(c)
                    if any(e.get("event") == "prewarm_started" for e in evs) or any(
                            e.get("event") == "prewarm_done" for e in evs):
                        best = (c, evs)
                        break
                if best:
                    target_file, events = best
                    if any(e.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped") for e in events):
                        break
            s = sample_resources(tag, ports["kernel"], ports["bridge"])
            if s:
                peak_shards = max(peak_shards, s.get("shards") or 0)
                peak_rss_mb = max(peak_rss_mb, s.get("rss_mb") or 0.0)
                if s.get("avail_mb") is not None:
                    min_avail_mb = min(min_avail_mb, s["avail_mb"])
                for pid, ct in s.get("births") or []:
                    shard_births[pid] = ct
            if parent.poll() is not None and not new_files:
                # parent exited without producing any runtime file -> wait a touch more
                pass
            time.sleep(0.3)
    finally:
        try:
            parent_out, _ = parent.communicate(timeout=5)
        except Exception:
            parent_out = ""
        if parent.poll() is None:
            try:
                parent.kill()
            except Exception:
                pass

    row["observed_wall_ms"] = int((time.monotonic() - t0) * 1000)
    row["peak_shards"] = peak_shards
    row["peak_rss_mb"] = round(peak_rss_mb, 1)
    row["min_avail_mb"] = round(min_avail_mb, 1)
    # structural proof of shard concurrency: spread of shard_worker birth times.
    if shard_births:
        times = sorted(shard_births.values())
        row["shard_count_observed"] = len(shard_births)
        row["shard_birth_spread_ms"] = int(round((times[-1] - times[0]) * 1000.0))
    else:
        row["shard_count_observed"] = 0
        row["shard_birth_spread_ms"] = None
    row["new_runtime_files"] = new_files
    row["target_file"] = str(target_file) if target_file else None
    row["parent_out_tail"] = (parent_out or "")[-500:]

    # Save snapshot of the target file
    if target_file and target_file.exists():
        (evdir / "runtime_snapshot.jsonl").write_text(
            target_file.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    (evdir / "parent_stdout.txt").write_text(parent_out or "", encoding="utf-8")

    analysis = analyze(events)
    row.update(analysis)
    row["avail_mb_after"] = round(free_mb(), 1)

    # Precise stop of THIS instance
    stop = run_stop(env)
    sd = time.monotonic() + 30
    residual = []
    while time.monotonic() < sd:
        residual = [k for k, p in ports.items() if not port_free(p)]
        if not residual:
            break
        time.sleep(0.5)
    # Own-instance leak reclaim: start_dev --stop in lazy/full isolation can miss a
    # prewarm-spawned kernel guardian whose guard record landed at the ROOT path.
    # Only reclaim PIDs whose cmdline provably references THIS tag (dev-<offset>),
    # i.e. our own instance. Otherwise leave untouched and report residual.
    leak_reclaim = []
    if residual:
        leak_reclaim = reclaim_own_leak(tag, ports, residual)
        time.sleep(0.8)
        residual = [k for k, p in ports.items() if not port_free(p)]
    row["stop"] = {"rc": stop["rc"], "residual_ports": residual, "leak_reclaim": leak_reclaim}
    _append(a.out, row)
    print("%s idx=%d verdict=%s total_ms=%s k_dur=%s b_dur=%s overlap=%s avail=%.0f residual=%s" % (
        a.mode, a.idx, row.get("verdict"), row.get("prewarm_total_ms"),
        (row.get("kernel") or {}).get("duration_ms"), (row.get("bridge") or {}).get("duration_ms"),
        row.get("overlap"), row.get("avail_mb_after", 0) or 0, residual))
    return 0


def reclaim_own_leak(tag, ports, residual):
    """Terminate ONLY processes provably belonging to this instance (cmdline has tag).

    Safety: requires the owner's cmdline to contain the instance tag (e.g. dev-236)
    AND to be bound to one of this instance's private ports. Never touches shared
    23336/8770 or other tags. Returns list of terminated pids.
    """
    import psutil
    killed = []
    tag_lc = tag.lower()
    for name in residual:
        p = ports.get(name)
        if not p:
            continue
        own = None
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.laddr and c.laddr.port == p and c.status == psutil.CONN_LISTEN:
                    own = c.pid
                    break
        except Exception:
            own = None
        if not own:
            continue
        try:
            pr = psutil.Process(own)
            lineage = []
            cur = pr
            while cur is not None and len(lineage) < 6:
                lineage.append(cur)
                try:
                    cur = cur.parent()
                except Exception:
                    cur = None
            # Prefer the persistent guardian supervisor (kernel_guardian / bridge
            # standalone) that respawns the port child; else the highest tagged proc.
            guardian = None
            tagged_highest = None
            for lp in lineage:
                try:
                    cmd = " ".join(lp.cmdline()).lower()
                except Exception:
                    cmd = ""
                if tag_lc not in cmd and str(p) not in cmd:
                    continue
                if tagged_highest is None:
                    tagged_highest = lp  # lineage[0] is the port owner; keep last tagged below
                tagged_highest = lp
                if ("kernel_guardian" in cmd) or ("bridge_standalone" in cmd) or ("_standalone" in cmd):
                    guardian = lp
                    break
            target = guardian or tagged_highest
            if target is None:
                continue  # cannot prove ownership -> do not touch
            # terminate the supervisor + its whole descendant tree
            tree = target.children(recursive=True)
            for c in tree:
                try:
                    c.terminate()
                except Exception:
                    pass
            for c in tree:
                try:
                    c.wait(timeout=5)
                except Exception:
                    try:
                        c.kill()
                    except Exception:
                        pass
            try:
                target.terminate(); target.wait(timeout=8)
            except Exception:
                try:
                    target.kill()
                except Exception:
                    pass
            killed.append(target.pid)
        except Exception:
            continue
    return killed


def _append(path, row):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
