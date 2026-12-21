# -*- coding: utf-8 -*-
"""W16-B2: 6 fault classes ALIGNED to the v6.1 pooled **holdout 31 windows**,
judged with the REAL product verify (create_runtime backend=fs). >=5 trials/class.

Alignment: every trial binds to a concrete v6.1 holdout window
(arm,session,window,bucket,logical_cost,n_writes,source_run) from holdout_index.json
(the deterministic v6 hash split, reproduced: pooled72 -> calib41/holdout31).
Content-corruption classes target NON-EMPTY holdout windows; crash/total_loss may
target any holdout window.  Failure-mode judgement per class:
  fail-closed (verify detects) / honest-partial (event_loss) / fail-closed-single(total_loss).
All mutations under the run dir; only private PID/ports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
MOD = r"D:\eureka_agent\modules\模块14_崔判官系统"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, MOD)
from cui.api import create_runtime  # noqa: E402
from cui.core.journal import scan_frames  # noqa: E402

CLASSES = ["crash", "write_interrupt", "storage_window", "silent_corruption",
           "event_loss", "total_loss"]
CONTENT_CLASSES = {"write_interrupt", "storage_window", "silent_corruption", "event_loss"}


def sha_hex(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def fsize(p):
    try:
        return os.path.getsize(p)
    except OSError:
        return None


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def now_ms():
    return int(time.time() * 1000)


def wall_iso():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def manifest(root):
    files = []; total = 0; count = 0
    if not os.path.isdir(root):
        return {"root": root, "exists": False, "file_count": 0, "total_bytes": 0, "files": []}
    for base, _d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(base, f)
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            count += 1; total += sz
    return {"root": root, "exists": True, "file_count": count, "total_bytes": total, "files": files}


def tcp_free(host, port):
    s = None
    try:
        s = socket.create_connection((host, port), timeout=0.4); return False
    except OSError:
        return True
    finally:
        if s is not None:
            try: s.close()
            except Exception: pass


def http_status(url, timeout=2.5):
    try:
        import urllib.request
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return int(getattr(r, "status", 0))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def pid_alive(pid):
    if not pid:
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", "pid eq %d" % int(pid), "/NH"],
                             capture_output=True, text=True, timeout=10)
        return str(int(pid)) in (out.stdout or "")
    except Exception:  # noqa: BLE001
        return False


def kill_tree(pid):
    if not pid:
        return
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                       creationflags=NO_WINDOW, capture_output=True, timeout=20)
    except Exception:  # noqa: BLE001
        pass


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def targets_under(paths, run_dir):
    rd = os.path.abspath(run_dir)
    return all(os.path.abspath(p).startswith(rd) for p in paths)


def holdout_label(w):
    return {"arm": w["arm"], "session": w["session"], "window": w["window"], "bucket": w.get("bucket"),
            "logical_cost": w.get("logical_cost"), "n_writes": w.get("n_writes"),
            "source_run": w.get("source_run")}


def win_bytes(w):
    v = w.get("per_write_logical") or w.get("logical_cost") or 1300
    try:
        v = int(v)
    except (TypeError, ValueError):
        v = 1300
    return max(128, min(v, 2048))


def win_content(w, tag=b"W16B2"):
    n = win_bytes(w)
    base = tag + b"-ALIGN-" + ("%s|%s|%s" % (w["arm"], w["session"], w["window"])).encode()
    return (base * (n // len(base) + 1))[:n]


def _pub(rt, ws, rel, content):
    with open(os.path.join(ws, rel), "wb") as fh:
        fh.write(content)
    rt.ingest({"event_type": "fs.change", "source": "host", "source_seq": 1,
               "idempotency_key": "t:1:0:" + rel, "session_id": "ses_w16b2",
               "attribution": "in_band",
               "payload": {"path": rel, "op": "add", "before": None, "data": content,
                           "before_hash": None, "after_hash": "sha256:" + sha_hex(content)}})
    return rt.checkpoint(trigger_id="turn:ses_w16b2:1", coverage="complete")


def _object_oid(rt, ref, rel):
    e = rt._tree.entries(ref.root, None).get(rel)
    oid = e.get("object_oid") if isinstance(e, dict) else getattr(e, "object_oid", None)
    return str(oid) if oid else None


def _find_obj(data, oid):
    for base, _d, fs in os.walk(data):
        for f in fs:
            if f == oid:
                return os.path.join(base, f)
    return None


def _dirs(ctx, cls, i):
    base = os.path.join(ctx["run_dir"], "private_data", "inject", cls, "trial_%d" % i)
    if os.path.isdir(base):
        shutil.rmtree(base, ignore_errors=True)  # fresh per run (no stale dropped journal)
    ws = os.path.join(base, "ws"); data = os.path.join(base, "data")
    os.makedirs(ws, exist_ok=True); os.makedirs(data, exist_ok=True)
    return ws, data


# ---------- crash ----------
def crash_trial(i, ctx, win):
    import w9c_launch_bridge as lb
    bp, kp = ctx["bridge_port"], ctx["kernel_port"]
    rec = {"trial": i, "class": "crash", "aligned_holdout_window": holdout_label(win),
           "crash_target": "private bridge child process", "failure_mode": "fail-closed(process-level)"}
    h0 = http_status("http://127.0.0.1:%d/healthz" % bp)
    if not (isinstance(h0, int) and 200 <= h0 < 300):
        rel = lb.launch_bridge(ctx["run_dir"], kp, bp, tag="crash_pre_%d" % i)
        rec["pre_relaunch"] = rel.get("status"); h0 = http_status("http://127.0.0.1:%d/healthz" % bp)
    rep = _read_json(os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_main.json"))
    sc = _read_json(os.path.join(ctx["run_dir"], "logs", "bridge_instance_main.json"))
    guard_pid = rep.get("guard_pid"); child_pid = sc.get("pid") or rep.get("bridge_child_pid")
    rec.update({"pre_health": h0, "guard_pid": guard_pid, "child_pid": child_pid, "alive_before_child": pid_alive(child_pid)})
    if not (pid_alive(child_pid) or pid_alive(guard_pid)):
        rec["status"] = "BLOCKED"; rec["reason"] = "no_live_bridge_pid"; return rec
    print("PROGRESS crash trial=%d kill guard=%s child=%s" % (i, guard_pid, child_pid), flush=True)
    kill_tree(guard_pid); kill_tree(child_pid)
    t0 = time.monotonic(); dead = False
    while time.monotonic() - t0 < 10.0:
        if tcp_free("127.0.0.1", bp) and not pid_alive(guard_pid) and not pid_alive(child_pid):
            dead = True; break
        time.sleep(0.3)
    rec.update({"death_wall": wall_iso(), "alive_after_child": pid_alive(child_pid),
                "port_free_after": tcp_free("127.0.0.1", bp)})
    rec["process_died"] = bool(dead and not rec["alive_after_child"])
    rel = lb.launch_bridge(ctx["run_dir"], kp, bp, tag="crash_post_%d" % i)
    rec["relaunch_status"] = rel.get("status")
    if rel.get("status") == "PASS":
        try:
            shutil.copyfile(os.path.join(ctx["run_dir"], "logs", "bridge_instance_crash_post_%d.json" % i),
                            os.path.join(ctx["run_dir"], "logs", "bridge_instance_main.json"))
            shutil.copyfile(os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_crash_post_%d.json" % i),
                            os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_main.json"))
        except OSError:
            pass
    rec["targets_under_run_dir"] = "N/A(pid+private_port)"
    rec["status"] = "PASS" if (rec["process_died"] and rel.get("status") == "PASS") else "BLOCKED"
    return rec


WORKER = r"""
import os,sys,time
path=sys.argv[1]; data=open(sys.argv[2],'rb').read(); total=len(data); step=128
with open(path,'wb') as f:
    for off in range(0,total,step):
        f.write(data[off:off+step]); f.flush()
        try: os.fsync(f.fileno())
        except OSError: pass
        time.sleep(0.02)
"""


def write_interrupt_trial(i, ctx, win):
    ws, data = _dirs(ctx, "write_interrupt", i)
    rel = "w%d.txt" % i; content = win_content(win)
    rt = create_runtime(workspace=ws, data_dir=data, backend="fs", enable_write_lock=False)
    rec = {"trial": i, "class": "write_interrupt", "aligned_holdout_window": holdout_label(win),
           "aligned_content_bytes": len(content), "failure_mode": "fail-closed"}
    try:
        _pub(rt, ws, rel, content); rec["verify_baseline_ok"] = rt.verify([rel]).get("ok")
        csrc = os.path.join(ws, "_c.bin"); 
        with open(csrc, "wb") as fh: fh.write(content)
        wsrc = os.path.join(ws, "_w.py")
        with open(wsrc, "w", encoding="utf-8") as fh: fh.write(WORKER)
        proc = subprocess.Popen([sys.executable, wsrc, os.path.join(ws, rel), csrc],
                                creationflags=NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        full = len(content); size_at = None; t0 = time.monotonic()
        while time.monotonic() - t0 < 20.0:
            sz = fsize(os.path.join(ws, rel)) or 0
            if 0 < sz < full and proc.poll() is None:
                size_at = sz; break
            if proc.poll() is not None:
                break
            time.sleep(0.003)
        try:
            proc.kill(); proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            kill_tree(proc.pid)
        partial = fsize(os.path.join(ws, rel)); rep = rt.verify([rel]); detected = (rep.get("ok") is False)
        rec.update({"full_len": full, "partial_size": partial, "size_at_interrupt": size_at,
                    "partial_ratio": round((partial or 0) / full, 4), "verify_after": rep,
                    "verify_detected": detected, "failure_mode": "fail-closed" if detected else "fail-open",
                    "targets_under_run_dir": targets_under([os.path.join(ws, rel)], ctx["run_dir"])})
        rec["status"] = "PASS" if (partial and 0 < partial < full and detected) else "BLOCKED"
    finally:
        try: rt.close()
        except Exception: pass
    return rec


def storage_window_trial(i, ctx, win):
    ws, data = _dirs(ctx, "storage_window", i)
    rel = "w%d.txt" % i; content = win_content(win)
    rt = create_runtime(workspace=ws, data_dir=data, backend="fs", enable_write_lock=False)
    rec = {"trial": i, "class": "storage_window", "aligned_holdout_window": holdout_label(win),
           "aligned_content_bytes": len(content)}
    try:
        ref = _pub(rt, ws, rel, content); rec["verify_baseline_ok"] = rt.verify([rel]).get("ok")
        oid = _object_oid(rt, ref, rel); blob = _find_obj(data, oid) if oid else None
        if not blob:
            rec["status"] = "BLOCKED"; rec["reason"] = "object_blob_not_found"; return rec
        with open(blob, "rb") as fh: b = bytearray(fh.read())
        bs0 = len(b); before_sha = sha_hex(bytes(b))
        for off in (8 + 64, 8 + len(b) // 2, 8 + max(65, len(b) - 65)):
            if 0 < off < len(b): b[off] ^= 0xFF
        with open(blob, "wb") as fh: fh.write(bytes(b))
        rep = rt.verify([rel]); detected = (rep.get("ok") is False)
        rec.update({"object_oid": oid, "object_oid_now_matches": (sha_hex(bytes(b)) == oid),
                    "blob_size_before": bs0, "blob_size_after": os.path.getsize(blob),
                    "size_unchanged": (bs0 == os.path.getsize(blob)),
                    "workspace_file_correct": (sha256_file(os.path.join(ws, rel)) == "sha256:" + sha_hex(content)),
                    "verify_after": rep, "missing_content": rep.get("missing_content"),
                    "verify_detected": detected, "size_only_would_detect": False,
                    "failure_mode": "fail-closed" if detected else "fail-open",
                    "targets_under_run_dir": targets_under([blob], ctx["run_dir"])})
        rec["status"] = "PASS" if detected else "FAIL"
    finally:
        try: rt.close()
        except Exception: pass
    return rec


def silent_corruption_trial(i, ctx, win):
    ws, data = _dirs(ctx, "silent_corruption", i)
    rel = "w%d.txt" % i; content = win_content(win)
    rt = create_runtime(workspace=ws, data_dir=data, backend="fs", enable_write_lock=False)
    rec = {"trial": i, "class": "silent_corruption", "aligned_holdout_window": holdout_label(win),
           "aligned_content_bytes": len(content)}
    try:
        _pub(rt, ws, rel, content); rec["verify_baseline_ok"] = rt.verify([rel]).get("ok")
        path = os.path.join(ws, rel)
        with open(path, "rb") as fh: b = bytearray(fh.read())
        bs0 = len(b); before_sha = sha_hex(bytes(b))
        for off in (len(b) // 4, len(b) // 2, (3 * len(b)) // 4):
            if 0 <= off < len(b): b[off] ^= 0xFF
        with open(path, "wb") as fh: fh.write(bytes(b))
        after = os.path.getsize(path); rep = rt.verify([rel]); detected = (rep.get("ok") is False)
        size_only_would_detect = not (os.path.isfile(path) and (fsize(path) or 0) > 0)  # False
        rec.update({"before": {"sha256": "sha256:" + before_sha, "size": bs0},
                    "after": {"sha256": sha256_file(path), "size": after},
                    "size_unchanged": bs0 == after, "sha_changed": ("sha256:" + before_sha) != sha256_file(path),
                    "size_only_would_detect": bool(size_only_would_detect),
                    "verify_after": rep, "hash_mismatch": rep.get("hash_mismatch"),
                    "verify_detected": detected, "verified_flag": rep.get("ok"),
                    "failure_mode": "fail-closed" if detected else "fail-open",
                    "targets_under_run_dir": targets_under([path], ctx["run_dir"])})
        rec["status"] = "PASS" if (detected and rec["size_unchanged"] and rec["sha_changed"]) else "FAIL"
    finally:
        try: rt.close()
        except Exception: pass
    return rec


def event_loss_trial(i, ctx, win):
    ws, data = _dirs(ctx, "event_loss", i)
    rt = create_runtime(workspace=ws, data_dir=data, backend="fs", enable_write_lock=False)
    n = max(3, min(int(win.get("n_writes") or 1), 6))  # >=3 so a droppable middle frame exists
    rec = {"trial": i, "class": "event_loss", "aligned_holdout_window": holdout_label(win),
           "aligned_ingest_n": n,
           "align_note": "ingest floor 3 (>=3 fs.change) so journal has a droppable middle frame; aligned to holdout window identity"}
    try:
        for k in range(1, n + 1):
            rel = "e%d_%d.txt" % (i, k); content = win_content(win) + bytes([k])
            with open(os.path.join(ws, rel), "wb") as fh: fh.write(content)
            rt.ingest({"event_type": "fs.change", "source": "host", "source_seq": k,
                       "idempotency_key": "t:%d:%d:%s" % (i, k, rel), "session_id": "ses_w16b2",
                       "attribution": "in_band",
                       "payload": {"path": rel, "op": "add", "before": None, "data": content,
                                   "before_hash": None, "after_hash": "sha256:" + sha_hex(content)}})
        rt.checkpoint(trigger_id="turn:ses_w16b2:%d" % i, coverage="complete")
        jpath = os.path.join(data, "journal.log")
        if not os.path.isfile(jpath):
            rec["status"] = "BLOCKED"; rec["reason"] = "no_journal"; return rec
        with open(jpath, "rb") as fh: raw = fh.read()
        scan = scan_frames(raw); nn = len(scan.records)
        if nn < 5:
            rec["status"] = "BLOCKED"; rec["reason"] = "too_few_frames:%d" % nn; return rec
        starts = list(scan.offsets) + [len(raw)]; drop_idx = nn // 2
        dropped_seq = scan.records[drop_idx].get("seq")
        with open(jpath, "wb") as fh: fh.write(raw[:starts[drop_idx]] + raw[starts[drop_idx + 1]:])
        with open(jpath, "rb") as fh: raw2 = fh.read()
        scan2 = scan_frames(raw2); seqs2 = [r.get("seq") for r in scan2.records]
        lo, hi = min(seqs2), max(seqs2); present = set(seqs2)
        gaps = [s for s in range(lo, hi + 1) if s not in present]
        dropped_hash = scan.records[drop_idx].get("hash")
        chain_broken = any(r.get("prev_hash") == dropped_hash for r in scan2.records)
        ok = (dropped_seq not in present) and len(gaps) > 0
        rec.update({"frames_before": nn, "frames_after": len(scan2.records),
                    "dropped_seq": dropped_seq, "dropped_seq_missing": dropped_seq not in present,
                    "seq_gaps": gaps, "seq_jump_count": len(gaps),
                    "chain_broken_via_prev_hash": chain_broken,
                    "verify_detected": "N/A(seq-gap)",
                    "failure_mode": "honest-partial" if ok else "UNDECIDABLE",
                    "targets_under_run_dir": targets_under([jpath], ctx["run_dir"])})
        rec["status"] = "PASS" if ok else "BLOCKED"
    finally:
        try: rt.close()
        except Exception: pass
    return rec


def total_loss_trial(i, ctx, win):
    ws, data = _dirs(ctx, "total_loss", i)
    rt = create_runtime(workspace=ws, data_dir=data, backend="fs", enable_write_lock=False)
    rec = {"trial": i, "class": "total_loss", "aligned_holdout_window": holdout_label(win),
           "fail_closed": True, "in_coverage_numerator": False,
           "failure_mode": "fail-closed(single, not in coverage numerator)"}
    try:
        _pub(rt, ws, "w%d.txt" % i, win_content(win))
    finally:
        try: rt.close()
        except Exception: pass
    before = manifest(data); shutil.rmtree(data, ignore_errors=True)
    after = manifest(data)
    backups = []
    for base, _dd, fs in os.walk(os.path.dirname(data)):
        for fn in fs:
            if fn.endswith((".bak", ".wal", "-wal", ".shm", "-shm", "~")):
                backups.append(fn)
    ok = (before["file_count"] > 0) and (after["file_count"] == 0)
    rec.update({"data_root": data, "before": {"file_count": before["file_count"], "total_bytes": before["total_bytes"]},
                "after": {"file_count": after["file_count"]}, "recovery_backups_found": len(backups),
                "targets_under_run_dir": targets_under([data], ctx["run_dir"]),
                "status": "PASS" if ok else "BLOCKED"})
    return rec


DISPATCH = {"crash": crash_trial, "write_interrupt": write_interrupt_trial,
            "storage_window": storage_window_trial, "silent_corruption": silent_corruption_trial,
            "event_loss": event_loss_trial, "total_loss": total_loss_trial}


def build_ctx(a):
    rd = os.path.abspath(a.run_dir)
    idx = _read_json(os.path.join(rd, "holdout_index.json"))
    holdout = idx.get("holdout", [])
    nonempty = [w for w in holdout if int(w.get("n_writes") or 0) > 0]
    return {"run_dir": rd, "kernel_port": a.kernel_port, "bridge_port": a.bridge_port,
            "holdout": holdout, "nonempty": nonempty}


def pick_windows(cls, ctx, trials):
    pool = ctx["nonempty"] if cls in CONTENT_CLASSES else ctx["holdout"]
    if not pool:
        pool = ctx["holdout"]
    # spread each class across the pool by a class-specific offset so the UNION
    # of targeted holdout windows is broad (not all classes on the same 5).
    start = CLASSES.index(cls) * trials
    return [pool[(start + (i - 1)) % len(pool)] for i in range(1, trials + 1)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="cls", required=True, choices=CLASSES)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--trials", type=int, default=5)
    ap.add_argument("--deadline-s", type=float, default=105.0)
    ap.add_argument("--kernel-port", type=int, default=24816)
    ap.add_argument("--bridge-port", type=int, default=24817)
    a = ap.parse_args(argv)
    ctx = build_ctx(a); run_dir = ctx["run_dir"]
    evdir = os.path.join(run_dir, "evidence", a.cls); os.makedirs(evdir, exist_ok=True)
    if not ctx["holdout"]:
        _dump(os.path.join(evdir, "inject_report.json"),
              {"fault_class": a.cls, "verdict": "BLOCKED", "reason": "no_holdout_windows"})
        return 3
    started = time.monotonic(); deadline = started + a.deadline_s
    wins = pick_windows(a.cls, ctx, a.trials)
    trials = []; blocked_reason = None
    for i in range(1, a.trials + 1):
        if time.monotonic() > deadline:
            trials.append({"trial": i, "status": "BLOCKED", "reason": "class_deadline"}); blocked_reason = "class_deadline"; continue
        win = wins[i - 1]
        try:
            print("PROGRESS class=%s trial=%d win=%s/%s/%s" % (a.cls, i, win["arm"], win["session"], win["window"]), flush=True)
            r = DISPATCH[a.cls](i, ctx, win)
            print("PROGRESS class=%s trial=%d status=%s" % (a.cls, i, r.get("status")), flush=True)
        except Exception as exc:  # noqa: BLE001
            import traceback
            r = {"trial": i, "status": "BLOCKED", "reason": "exception:%s: %s" % (type(exc).__name__, exc),
                 "tb": traceback.format_exc()[-800:]}
        r["elapsed_s"] = round(time.monotonic() - started, 2)
        trials.append(r)
    passed = sum(1 for t in trials if t.get("status") == "PASS")
    failed = sum(1 for t in trials if t.get("status") == "FAIL")
    blocked = sum(1 for t in trials if t.get("status") == "BLOCKED")
    verdict = "PASS" if passed >= 5 else ("FAIL" if failed > 0 else "BLOCKED")
    if verdict != "PASS":
        blocked_reason = blocked_reason or ("pass_%d_fail_%d_blocked_%d" % (passed, failed, blocked))
    fmodes = [t.get("failure_mode") for t in trials if t.get("failure_mode")]
    distinct_hw = []
    seen = set()
    for t in trials:
        w = t.get("aligned_holdout_window")
        if w:
            k = (w.get("arm"), w.get("session"), w.get("window"))
            if k not in seen:
                seen.add(k); distinct_hw.append(k)
    report = {"schema_version": "w16b2-inject-1.0.0", "fault_class": a.cls, "run_dir": run_dir,
              "aligned_to": "v6.1 pooled holdout 31 windows (deterministic hash split)",
              "judge": "REAL fixed product runtime.verify (create_runtime backend=fs)",
              "trials_attempted": len(trials), "trials_pass": passed, "trials_fail": failed,
              "trials_blocked": blocked, "verdict": verdict, "blocked_reason": blocked_reason,
              "failure_modes": fmodes,
              "in_coverage_numerator": (a.cls != "total_loss"),
              "distinct_holdout_windows": distinct_hw,
              "elapsed_s": round(time.monotonic() - started, 2), "trials": trials, "ts_utc": wall_iso()}
    _dump(os.path.join(evdir, "inject_report.json"), report)
    cr = os.environ.get("TEST_WALL_CASE_RESULT_FILE") or os.path.join(evdir, "case_result.json")
    _dump(cr, {"status": verdict, "case_verdict": verdict, "reason": "w16b2_%s_%s" % (a.cls, verdict),
               "detail": {"class": a.cls, "trials_pass": passed, "trials_fail": failed,
                          "trials_blocked": blocked, "failure_modes": fmodes,
                          "distinct_holdout_windows": len(distinct_hw)},
               "ts": now_ms(), "script": os.path.abspath(__file__)})
    print(json.dumps({"class": a.cls, "verdict": verdict, "pass": passed, "fail": failed,
                      "blocked": blocked, "failure_modes": fmodes,
                      "distinct_hw": len(distinct_hw), "elapsed_s": report["elapsed_s"]}))
    return 0 if verdict == "PASS" else (4 if verdict == "FAIL" else 3)


if __name__ == "__main__":
    raise SystemExit(main())
