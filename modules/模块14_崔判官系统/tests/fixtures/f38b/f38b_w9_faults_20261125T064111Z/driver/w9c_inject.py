# -*- coding: utf-8 -*-
"""W9-C fault injector aligned to W9-B holdout windows (>=5 trials/class).

Targets are REAL W9-B holdout-window artifacts, copied read-only into the run
dir (CAS content/objects/checkpoints + truth DB copy). All mutations are strictly
under the run dir (private). Classes:
  crash (private bridge PID) / write_interrupt (real holdout file bytes,
  interrupted) / storage_window (holdout window checkpoint record corrupt) /
  silent_corruption (same-size object tamper; verified flag not detecting) /
  event_loss (holdout session event rows dropped -> seq jump) / total_loss
  (whole holdout arm data dir lost; single fail-closed, not in coverage numerator).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
REPO = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

CLASSES = ["crash", "write_interrupt", "storage_window", "silent_corruption",
           "event_loss", "total_loss"]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def sha_hex(b):
    return hashlib.sha256(b).hexdigest()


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
    files = []
    total = 0
    count = 0
    if not os.path.isdir(root):
        return {"root": root, "exists": False, "file_count": 0, "total_bytes": 0, "files": []}
    for base, _d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(base, f)
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            count += 1
            total += sz
            if len(files) < 3000:
                files.append({"path": os.path.relpath(p, root), "size": sz, "sha256": sha256_file(p)})
    return {"root": root, "exists": True, "file_count": count, "total_bytes": total, "files": files}


def tcp_free(host, port):
    s = None
    try:
        s = socket.create_connection((host, port), timeout=0.4)
        return False
    except OSError:
        return True
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass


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


# ---------- holdout CAS helpers ----------
def window_object(window):
    """Return (obj_path, obj_bytes, content_bytes, oid, content_sha) for window's first add file."""
    cd = window["copied_data_dir"]
    for f in window.get("files", []):
        if f.get("op") == "add" and f.get("cas_rel"):
            cjson = _read_json(os.path.join(cd, f["cas_rel"]))
            oid = cjson.get("raw")
            if not oid:
                continue
            obj = os.path.join(cd, "objects", oid[:2], oid)
            if not os.path.isfile(obj):
                continue
            ob = open(obj, "rb").read()
            content = ob[8:]  # 8-byte CUI header
            return {"file": f, "obj_path": obj, "obj_bytes": ob, "content": content,
                    "oid": oid, "content_sha": f.get("sha256"), "content_len": f.get("len")}
    return None


def win_label(w):
    return {"arm": w["arm"], "session_id": w["session_id"], "window_index": w["window_index"]}


# ---------- crash ----------
def crash_trial(i, ctx, deadline, win):
    import w9c_launch_bridge as lb
    bp, kp = ctx["bridge_port"], ctx["kernel_port"]
    h0 = http_status("http://127.0.0.1:%d/healthz" % bp)
    rec = {"trial": i, "class": "crash", "holdout_window": win_label(win),
           "crash_target": "private bridge child process (u0_bridge_standalone)",
           "holdout_alignment_note": "process-level crash on the private instance used for the W9-B holdout wave; window label = round-robin ordering"}
    if not (isinstance(h0, int) and 200 <= h0 < 300):
        rel = lb.launch_bridge(ctx["run_dir"], kp, bp, tag="crash_pre_%d" % i)
        rec["pre_relaunch"] = rel.get("status")
        h0 = http_status("http://127.0.0.1:%d/healthz" % bp)
    rep = _read_json(os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_main.json"))
    sc = _read_json(os.path.join(ctx["run_dir"], "logs", "bridge_instance_main.json"))
    guard_pid = rep.get("guard_pid")
    child_pid = sc.get("pid") or rep.get("bridge_child_pid")
    rec.update({"pre_health": h0, "guard_pid": guard_pid, "child_pid": child_pid,
                "alive_before_child": pid_alive(child_pid),
                "kill_wall": wall_iso()})
    if not (pid_alive(child_pid) or pid_alive(guard_pid)):
        rec["status"] = "BLOCKED"; rec["reason"] = "no_live_bridge_pid"; return rec
    print("PROGRESS crash trial=%d kill guard=%s child=%s" % (i, guard_pid, child_pid), flush=True)
    kill_tree(guard_pid); kill_tree(child_pid)
    t0 = time.monotonic(); dead = False
    while time.monotonic() - t0 < 10.0:
        if tcp_free("127.0.0.1", bp) and not pid_alive(guard_pid) and not pid_alive(child_pid):
            dead = True; break
        time.sleep(0.3)
    rec.update({"death_wall": wall_iso(), "death_latency_s": round(time.monotonic() - t0, 3),
                "alive_after_child": pid_alive(child_pid), "port_free_after": tcp_free("127.0.0.1", bp),
                "health_after": http_status("http://127.0.0.1:%d/healthz" % bp)})
    rec["process_died"] = bool(dead and not rec["alive_after_child"])
    print("PROGRESS crash trial=%d died=%s" % (i, rec["process_died"]), flush=True)
    rel = lb.launch_bridge(ctx["run_dir"], kp, bp, tag="crash_post_%d" % i)
    rec["relaunch_status"] = rel.get("status"); rec["relaunch_child_pid"] = rel.get("bridge_child_pid")
    if rel.get("status") == "PASS":
        try:
            shutil.copyfile(os.path.join(ctx["run_dir"], "logs", "bridge_instance_crash_post_%d.json" % i),
                            os.path.join(ctx["run_dir"], "logs", "bridge_instance_main.json"))
            shutil.copyfile(os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_crash_post_%d.json" % i),
                            os.path.join(ctx["run_dir"], "logs", "bridge_launch_report_main.json"))
        except OSError:
            pass
    rec["status"] = "PASS" if rec["process_died"] and rel.get("status") == "PASS" else "BLOCKED"
    rec["targets_under_run_dir"] = "N/A(pid+private_port)"
    return rec


# ---------- write_interrupt ----------
WORKER = r"""
import os,sys,time
path=sys.argv[1]; data=open(sys.argv[2],'rb').read()
total=len(data); step=1024
with open(path,'wb') as f:
    for off in range(0,total,step):
        f.write(data[off:off+step]); f.flush()
        try: os.fsync(f.fileno())
        except OSError: pass
        time.sleep(0.02)
"""


def write_interrupt_trial(i, ctx, deadline, win):
    duts = [d for d in win.get("dut_files", []) if d.get("size", 0) > 0]
    if not duts:
        return {"trial": i, "class": "write_interrupt", "status": "BLOCKED",
                "reason": "no_holdout_dut_file", "holdout_window": win_label(win)}
    src = duts[(i - 1) % len(duts)]  # real holdout window file (byte-identical copy)
    d = os.path.join(ctx["run_dir"], "private_data", "inject", "write_interrupt")
    os.makedirs(d, exist_ok=True)
    target = os.path.join(d, "trial_%d.bin" % i)
    before = {"exists": os.path.isfile(target), "size": fsize(target)}
    if os.path.isfile(target):
        os.remove(target); before = {"exists": False, "size": None}
    wsrc = os.path.join(d, "_worker.py")
    with open(wsrc, "w", encoding="utf-8") as fh:
        fh.write(WORKER)
    proc = subprocess.Popen([sys.executable, wsrc, target, src["copy_path"]],
                            creationflags=NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    full_len = src["size"]; full_sha = src["sha256"]
    interrupted_at = None; t0 = time.monotonic()
    # for small (~1.3KB) holdout files, read partial as soon as any bytes < full are flushed
    while time.monotonic() - t0 < 20.0:
        sz = fsize(target) or 0
        if 0 < sz < full_len and proc.poll() is None:
            interrupted_at = sz; break
        if proc.poll() is not None:
            break
        time.sleep(0.002)
    kill_wall = wall_iso()
    try:
        proc.kill(); proc.wait(timeout=10)
    except Exception:  # noqa: BLE001
        kill_tree(proc.pid)
    post_size = fsize(target); post_sha = sha256_file(target) if os.path.isfile(target) else None
    ok = (post_size is not None and 0 < post_size < full_len and interrupted_at is not None and post_sha != full_sha)
    return {"trial": i, "class": "write_interrupt", "holdout_window": win_label(win),
            "holdout_file": src["orig_path"], "align_real_content": True,
            "target": target, "worker_pid": proc.pid, "interrupt_wall": kill_wall,
            "size_at_interrupt": interrupted_at, "before": before,
            "after": {"size": post_size, "sha256": post_sha},
            "full_len": full_len, "full_sha256": full_sha,
            "partial_ratio": round((post_size or 0) / full_len, 4),
            "targets_under_run_dir": targets_under([target, src["copy_path"]], ctx["run_dir"]),
            "status": "PASS" if ok else "BLOCKED"}


# ---------- storage_window (checkpoint record of a holdout window) ----------
def storage_window_trial(i, ctx, deadline, win):
    arm = win["arm"]; cd = win["copied_data_dir"]
    src = os.path.join(cd, "checkpoints.jsonl")
    if not os.path.isfile(src):
        return {"trial": i, "class": "storage_window", "status": "BLOCKED", "reason": "no_checkpoints"}
    d = os.path.join(ctx["run_dir"], "private_data", "inject", "storage_window")
    os.makedirs(d, exist_ok=True)
    tgt = os.path.join(d, "trial_%d_checkpoints.jsonl" % i)
    shutil.copyfile(src, tgt)
    pre_sha = sha256_file(tgt); pre_size = fsize(tgt)
    # locate the line for this holdout session
    lines = open(tgt, "r", encoding="utf-8", errors="replace").read().splitlines()
    target_idx = None
    for idx, line in enumerate(lines):
        try:
            if json.loads(line).get("session_id") == win["session_id"]:
                target_idx = idx; break
        except ValueError:
            continue
    if target_idx is None:
        return {"trial": i, "class": "storage_window", "status": "BLOCKED",
                "reason": "window_record_not_found", "holdout_window": win_label(win)}
    # corrupt the checkpoint record's `root` field in place (same size, valid JSON)
    # so the window store now points to a wrong CAS root -> integrity break.
    raw = open(tgt, "rb").read()
    line_starts = []
    pos = 0
    for ln in raw.split(b"\n"):
        line_starts.append((pos, pos + len(ln))); pos += len(ln) + 1
    s, e = line_starts[target_idx]
    body = bytearray(raw[s:e])
    orig_root = (win.get("checkpoint") or {}).get("root")
    flipped = False
    if orig_root:
        needle = orig_root.encode("ascii")
        ridx = bytes(body).find(needle)
        if ridx >= 0:
            c = body[ridx]
            body[ridx] = ord("0") if c != ord("0") else ord("1")
            flipped = True
    if not flipped:
        mid = max(8, len(body) // 2)
        for off in range(mid, min(mid + 8, len(body))):
            body[off] ^= 0xFF
    raw2 = raw[:s] + bytes(body) + raw[e:]
    open(tgt, "wb").write(raw2)
    post_sha = sha256_file(tgt); post_size = fsize(tgt)
    parse_ok = True; got_root = None
    try:
        rec = json.loads(bytes(body).decode("utf-8", "replace")); got_root = rec.get("root")
    except ValueError:
        parse_ok = False
    integrity_broken = (not parse_ok) or (got_root != orig_root)
    return {"trial": i, "class": "storage_window", "holdout_window": win_label(win),
            "target": tgt, "corrupted_line_index": target_idx,
            "before": {"sha256": pre_sha, "size": pre_size},
            "after": {"sha256": post_sha, "size": post_size},
            "hash_changed": pre_sha != post_sha, "line_parse_ok": parse_ok,
            "orig_window_root": orig_root, "corrupt_window_root": got_root,
            "window_store_integrity_broken": bool(integrity_broken),
            "targets_under_run_dir": targets_under([tgt], ctx["run_dir"]),
            "status": "PASS" if (pre_sha != post_sha and integrity_broken) else "BLOCKED"}


# ---------- silent_corruption (same-size object tamper; verified not detecting) ----------
def silent_corruption_trial(i, ctx, deadline, win):
    duts = [d for d in win.get("dut_files", []) if d.get("size", 0) > 0]
    if not duts:
        return {"trial": i, "class": "silent_corruption", "status": "BLOCKED",
                "reason": "no_holdout_dut_file", "holdout_window": win_label(win)}
    src = duts[(i - 1) % len(duts)]
    d = os.path.join(ctx["run_dir"], "private_data", "inject", "silent_corruption")
    os.makedirs(d, exist_ok=True)
    tgt = os.path.join(d, "trial_%d.txt" % i)
    shutil.copyfile(src["copy_path"], tgt)
    pre_sha = sha256_file(tgt); pre_size = fsize(tgt)
    raw = bytearray(open(tgt, "rb").read())
    if len(raw) < 16:
        return {"trial": i, "class": "silent_corruption", "status": "BLOCKED", "reason": "dut_too_short"}
    # flip bytes at same offsets -> same size, different content
    for off in (len(raw) // 4, len(raw) // 2, (3 * len(raw)) // 4):
        if 0 <= off < len(raw):
            raw[off] ^= 0xFF
    open(tgt, "wb").write(bytes(raw))
    post_sha = sha256_file(tgt); post_size = fsize(tgt)
    # system verify == exists && size>0 (W6/W9 verified flag); byte content NOT checked
    def system_verify(p):
        return bool(os.path.isfile(p) and (fsize(p) or 0) > 0)
    detected = not system_verify(tgt)
    silent = (pre_sha != post_sha) and (pre_size == post_size) and (not detected)
    return {"trial": i, "class": "silent_corruption", "holdout_window": win_label(win),
            "holdout_file": src["orig_path"], "target": tgt,
            "before": {"sha256": pre_sha, "size": pre_size},
            "after": {"sha256": post_sha, "size": post_size},
            "sha_changed": pre_sha != post_sha, "size_unchanged": pre_size == post_size,
            "verify_rule": "exists && size>0 (W6 verify_files / W9 verified flag)",
            "verify_detected": detected, "silent": bool(silent),
            "targets_under_run_dir": targets_under([tgt], ctx["run_dir"]),
            "status": "PASS" if silent else "BLOCKED"}


# ---------- event_loss (holdout session event rows dropped -> seq jump) ----------
def event_loss_trial(i, ctx, deadline, win):
    src_db = ctx["truth_db"]
    if not (src_db and os.path.isfile(src_db)):
        return {"trial": i, "class": "event_loss", "status": "BLOCKED", "reason": "no_truth_db"}
    d = os.path.join(ctx["run_dir"], "private_data", "inject", "event_loss")
    os.makedirs(d, exist_ok=True)
    tgt = os.path.join(d, "trial_%d.db" % i)
    if os.path.isfile(tgt):
        os.remove(tgt)
    try:
        src = sqlite3.connect("file:%s?mode=ro" % src_db.replace("\\", "/"), uri=True)
        dst = sqlite3.connect(tgt)
        src.backup(dst); dst.close(); src.close()
    except Exception as exc:  # noqa: BLE001
        return {"trial": i, "class": "event_loss", "status": "BLOCKED", "reason": "db_backup_failed:%s" % exc}
    c = sqlite3.connect(tgt); cur = c.cursor()
    agg = win["session_id"]
    seqs = [r[0] for r in cur.execute("SELECT seq FROM event WHERE aggregate_id=? ORDER BY seq", (agg,))]
    if not seqs:
        c.close()
        return {"trial": i, "class": "event_loss", "status": "BLOCKED",
                "reason": "holdout_session_no_events", "holdout_window": win_label(win)}
    rows_before = cur.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    drop_n = 3 if len(seqs) >= 6 else max(1, len(seqs) // 3)
    mid = len(seqs) // 2
    drop = seqs[mid:mid + drop_n]
    cur.executemany("DELETE FROM event WHERE aggregate_id=? AND seq=?", [(agg, s) for s in drop])
    c.commit()
    seqs_after = [r[0] for r in cur.execute("SELECT seq FROM event WHERE aggregate_id=? ORDER BY seq", (agg,))]
    rows_after = cur.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    c.close()
    lo, hi = min(seqs_after), max(seqs_after); present = set(seqs_after)
    gaps = [s for s in range(lo, hi + 1) if s not in present]
    ok = (rows_before - rows_after) > 0 and len(gaps) > 0
    return {"trial": i, "class": "event_loss", "holdout_window": win_label(win),
            "truth_db_source": src_db, "mutated_copy": tgt, "aggregate_id": agg,
            "rows_before": rows_before, "rows_after": rows_after,
            "dropped_count": rows_before - rows_after, "dropped_seqs": drop,
            "seqs_after_contiguous": (len(present) == hi - lo + 1),
            "seq_gaps": gaps, "seq_jump_count": len(gaps),
            "targets_under_run_dir": targets_under([tgt], ctx["run_dir"]),
            "status": "PASS" if ok else "BLOCKED"}


# ---------- total_loss (whole holdout arm data dir lost; fail-closed) ----------
def total_loss_trial(i, ctx, deadline, win):
    arm = win["arm"]; src_arm_data = win["copied_data_dir"]
    d = os.path.join(ctx["run_dir"], "private_data", "inject", "total_loss")
    os.makedirs(d, exist_ok=True)
    root = os.path.join(d, "trial_%d_%s_data" % (i, arm))
    if os.path.isdir(root):
        shutil.rmtree(root, ignore_errors=True)
    shutil.copytree(src_arm_data, root)  # disposable copy of the holdout arm storage
    before = manifest(root)
    lost_wall = wall_iso()
    shutil.rmtree(root, ignore_errors=True)
    after_exists = os.path.isdir(root)
    after = manifest(root)
    backups = []
    for base, _dd, fs in os.walk(d):
        for fn in fs:
            if fn.endswith((".bak", ".wal", "-wal", ".shm", "-shm", "~")):
                backups.append(os.path.join(base, fn))
    ok = (before["file_count"] > 0) and (after["file_count"] == 0)
    return {"trial": i, "class": "total_loss", "holdout_arm": arm,
            "holdout_windows_in_arm": 3, "data_root": root, "lost_wall": lost_wall,
            "before": {"file_count": before["file_count"], "total_bytes": before["total_bytes"],
                       "files_sample": before["files"][:10]},
            "after": {"exists": after_exists, "file_count": after["file_count"],
                      "total_bytes": after["total_bytes"]},
            "recovery_attempted": True, "recovery_backups_found": len(backups),
            "recovered": bool(after["file_count"] > 0), "fail_closed": True,
            "in_coverage_numerator": False,
            "targets_under_run_dir": targets_under([root], ctx["run_dir"]),
            "status": "PASS" if ok else "BLOCKED",
            "note": "total_loss single-listed fail-closed; NOT in coverage numerator; PASS = honest loss report"}


DISPATCH = {
    "crash": crash_trial, "write_interrupt": write_interrupt_trial,
    "storage_window": storage_window_trial, "silent_corruption": silent_corruption_trial,
    "event_loss": event_loss_trial, "total_loss": total_loss_trial,
}


def build_ctx(args):
    run_dir = os.path.abspath(args.run_dir)
    idx = _read_json(os.path.join(run_dir, "holdout_index.json"))
    return {
        "run_dir": run_dir,
        "kernel_port": args.kernel_port, "bridge_port": args.bridge_port,
        "truth_db": os.path.join(run_dir, "private_data", "holdout_truth", "truth_eureka.db"),
        "windows": idx.get("windows", []),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="cls", required=True, choices=CLASSES)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--trials", type=int, default=5)
    ap.add_argument("--deadline-s", type=float, default=105.0)
    ap.add_argument("--kernel-port", type=int, default=24816)
    ap.add_argument("--bridge-port", type=int, default=24817)
    a = ap.parse_args(argv)
    ctx = build_ctx(a)
    run_dir = ctx["run_dir"]
    windows = ctx["windows"]
    evdir = os.path.join(run_dir, "evidence", a.cls)
    os.makedirs(evdir, exist_ok=True)
    if not windows:
        _dump(os.path.join(evdir, "inject_report.json"),
              {"fault_class": a.cls, "verdict": "BLOCKED", "reason": "no_holdout_windows"})
        return 3
    started = time.monotonic(); deadline = started + a.deadline_s
    trials = []; blocked_reason = None
    for i in range(1, a.trials + 1):
        if time.monotonic() > deadline:
            trials.append({"trial": i, "status": "BLOCKED", "reason": "class_deadline"})
            blocked_reason = "class_deadline"; continue
        win = windows[(i - 1) % len(windows)]
        try:
            print("PROGRESS class=%s trial=%d start win=%s/%s" % (a.cls, i, win["arm"], win["session_id"]), flush=True)
            r = DISPATCH[a.cls](i, ctx, deadline, win)
            print("PROGRESS class=%s trial=%d done status=%s" % (a.cls, i, r.get("status")), flush=True)
        except Exception as exc:  # noqa: BLE001
            import traceback
            r = {"trial": i, "status": "BLOCKED", "reason": "exception:%s: %s" % (type(exc).__name__, exc),
                 "tb": traceback.format_exc()[-800:]}
        r["elapsed_s"] = round(time.monotonic() - started, 2)
        trials.append(r)
    passed = sum(1 for t in trials if t.get("status") == "PASS")
    blocked = sum(1 for t in trials if t.get("status") == "BLOCKED")
    verdict = "PASS" if passed >= 5 else "BLOCKED"
    if verdict == "BLOCKED":
        blocked_reason = blocked_reason or ("only_%d_pass_need_5" % passed)
    report = {"schema_version": "w9c-inject-1.0.0", "fault_class": a.cls, "run_dir": run_dir,
              "holdout_window_count": len(windows), "aligned_to_holdout": True,
              "trials_attempted": len(trials), "trials_pass": passed, "trials_blocked": blocked,
              "verdict": verdict, "blocked_reason": blocked_reason,
              "in_coverage_numerator": (a.cls != "total_loss"),
              "code_level_deadline_s": a.deadline_s,
              "elapsed_s": round(time.monotonic() - started, 2), "trials": trials, "ts_utc": wall_iso()}
    _dump(os.path.join(evdir, "inject_report.json"), report)
    cr = os.environ.get("TEST_WALL_CASE_RESULT_FILE") or os.path.join(evdir, "case_result.json")
    _dump(cr, {"status": verdict, "case_verdict": verdict, "reason": "w9c_%s_%s" % (a.cls, verdict),
               "detail": {"class": a.cls, "trials_pass": passed, "trials_blocked": blocked},
               "ts": now_ms(), "script": os.path.abspath(__file__)})
    print(json.dumps({"class": a.cls, "verdict": verdict, "trials_pass": passed,
                      "trials_blocked": blocked, "elapsed_s": report["elapsed_s"]}))
    return 0 if verdict == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
