"""Benchmark harness for the CAS + persistent tree prototype.

Usage examples:
  python bench_core.py cold --F 70000 --run 1
  python bench_core.py ckpt --dir _bench/core/main
  python bench_core.py diff --dir _bench/core/main
  python bench_core.py restore --dir _bench/core/main
  python bench_core.py diskamp --dir _bench/core/amp
  python bench_core.py cdc
  python bench_core.py calibrate

Every command enforces a hard deadline (< 5 min) and records scale
self-checks (counts) alongside timing.
"""

import argparse
import ctypes
import json
import os
import random
import shutil
import sqlite3
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cas_store import Store, EMPTY_ROOT, sha, Deadline  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INVEST = os.path.abspath(os.path.join(HERE, "..", ".."))
BENCH = os.path.join(INVEST, "_bench", "core")


# ---------------- memory ----------------
class PMC(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def mem_mb():
    # measurement only (not part of the stdlib-only prototype)
    try:
        import psutil
        pr = psutil.Process()
        mi = pr.memory_info()
        return {
            "ws_mb": round(mi.rss / 1048576, 1),
            "peak_ws_mb": round(mi.peak_wset / 1048576, 1) if hasattr(mi, "peak_wset") else None,
        }
    except Exception:
        p = PMC()
        p.cb = ctypes.sizeof(p)
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        h = k.GetCurrentProcess()
        fn = ctypes.windll.psapi.GetProcessMemoryInfo
        fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
        fn(h, ctypes.byref(p), p.cb)
        return {
            "ws_mb": round(p.WorkingSetSize / 1048576, 1),
            "peak_ws_mb": round(p.PeakWorkingSetSize / 1048576, 1),
        }


# ---------------- synthesis ----------------
def gen_dirs(D):
    out = []

    def rec(prefix, depth):
        if len(out) >= D:
            return
        cur = prefix + "d%06d" % len(out)
        out.append(cur)
        if depth > 0:
            for _ in range(2):
                rec(cur + "/", depth - 1)
                if len(out) >= D:
                    return

    rec("", 12)
    return out[:D]


def gen_files(F, D=7000, seed=20261102):
    rng = random.Random(seed)
    dirs = gen_dirs(D)
    deep = [d for d in dirs if d.count("/") >= 8]
    if not deep:
        deep = dirs
    files = []
    for i in range(F):
        d = deep[i % len(deep)]
        files.append((d + "/f%06d.txt" % i, rng.randint(0, 4096)))
    return files


def content_for(rng, n):
    return rng.randbytes(n)


# ---------------- helpers ----------------
def count_store(base):
    blob_bytes = 0
    blob_files = 0
    for root, _, fs in os.walk(os.path.join(base, "blobs")):
        for fn in fs:
            blob_files += 1
            try:
                blob_bytes += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    db_bytes = 0
    for suf in ("nodes.db", "nodes.db-wal"):
        p = os.path.join(base, suf)
        if os.path.exists(p):
            db_bytes += os.path.getsize(p)
    node_rows = 0
    try:
        con = sqlite3.connect(os.path.join(base, "nodes.db"))
        node_rows = con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        con.close()
    except Exception:
        pass
    return {
        "blob_files": blob_files,
        "blob_bytes": blob_bytes,
        "db_bytes": db_bytes,
        "node_rows": node_rows,
        "total_bytes": blob_bytes + db_bytes,
    }


def write_json(name, obj):
    p = os.path.join(HERE, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
    print("WROTE", p)


def median(xs):
    s = sorted(xs)
    return s[len(s) // 2] if s else None


# ---------------- cold build ----------------
def cmd_cold(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, args.dirname)
    if os.path.exists(base):
        shutil.rmtree(base)
    os.makedirs(base)
    files = gen_files(args.F, args.D)
    rng = random.Random(args.seed)
    st = Store(base, fsync=not args.no_fsync, sync_db=True)
    st.root = EMPTY_ROOT
    t0 = time.perf_counter()
    n = 0
    t_blob = t_tree = 0.0
    batch = args.batch
    for bs in range(0, len(files), batch):
        dl.check()
        chunk = files[bs:bs + batch]
        datas = [content_for(rng, ln) for _, ln in chunk]
        tb = time.perf_counter()
        oids = st.write_blobs(datas, workers=args.workers)
        t_blob += time.perf_counter() - tb
        tt = time.perf_counter()
        for (path, _), oid in zip(chunk, oids):
            st.root = st.tree_put(st.root, path, oid, dl)
        t_tree += time.perf_counter() - tt
        n += len(chunk)
        if (bs // batch) % 10 == 0:
            print("[cold] %d/%d elapsed=%.1fs blob=%.1fs tree=%.1fs"
                  % (n, len(files), time.perf_counter() - t0, t_blob, t_tree), flush=True)
    print("[cold] loop done elapsed=%.1fs, flushing nodes (bulk)..." % (time.perf_counter() - t0), flush=True)
    st.begin_bulk()
    st.end_bulk()
    st.save_root(st.root)
    wall = time.perf_counter() - t0
    print("[cold] persisted elapsed=%.1fs, writing result..." % wall, flush=True)
    mem = mem_mb()
    node_rows = st.db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    counts = {
        "blob_files": st.stats["blob_writes"],
        "blob_bytes": None,
        "db_bytes": (os.path.getsize(os.path.join(base, "nodes.db")) if os.path.exists(os.path.join(base, "nodes.db")) else 0),
        "wal_bytes": (os.path.getsize(os.path.join(base, "nodes.db-wal")) if os.path.exists(os.path.join(base, "nodes.db-wal")) else 0),
        "node_rows": node_rows,
    }
    out = {
        "F": args.F,
        "D": args.D,
        "run": args.run,
        "fsync": not args.no_fsync,
        "wall_ms": round(wall * 1000, 1),
        "blob_ms": round(t_blob * 1000, 1),
        "tree_ms": round(t_tree * 1000, 1),
        "files_written": n,
        "expected": len(files),
        "root": st.root.hex()[:16],
        "mem": mem,
        "store": counts,
        "stats": st.stats,
        "deadline_s": args.deadline,
        "scale_check": {
            "files_expected": len(files),
            "files_processed": n,
            "blob_writes_plus_dedup": st.stats["blob_writes"] + st.stats["blob_dedup_hits"],
        },
    }
    assert n == len(files)
    assert st.stats["blob_writes"] + st.stats["blob_dedup_hits"] == len(files)
    # compaction is outside the recorded cold-build wall clock
    t_c0 = time.perf_counter()
    st.compact()
    out["compact_s"] = round(time.perf_counter() - t_c0, 2)
    out["store_after_compact"] = {
        "db_bytes": os.path.getsize(os.path.join(base, "nodes.db")),
        "wal_bytes": (os.path.getsize(os.path.join(base, "nodes.db-wal")) if os.path.exists(os.path.join(base, "nodes.db-wal")) else 0),
    }
    if args.walk:
        tw = time.perf_counter()
        out["physical_walk"] = count_store(base)
        out["physical_walk_s"] = round(time.perf_counter() - tw, 2)
    st.close()
    write_json("cold_run%s.json" % args.run, out)
    print(json.dumps(out, indent=2))


# ---------------- checkpoints ----------------
def _fresh_store(base):
    return Store(base, fsync=True, sync_db=True)


def _apply(st, writes, seq, dl):
    root, t = st.checkpoint(seq, writes, dl)
    return root, t


def cmd_ckpt(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, args.dirname)
    results = {"empty": [], "d1": [], "d3": [], "d10": [], "d100": []}
    meta = {}
    for run in range(args.runs):
        dl.check()
        st = _fresh_store(base)
        # disjoint path prefix per run/seq to avoid stacking changes
        for label, delta in (("empty", 0), ("d1", 1), ("d3", 3), ("d10", 10), ("d100", 100)):
            writes = {}
            for j in range(delta):
                path = "cp/r%d_%s/f%06d.txt" % (run, label, j)
                writes[path] = (("run%d-%s-%d-" % (run, label, j)).encode() * 64)[:2048]
            seq = 1000 * (run + 1) + delta
            root, t = _apply(st, writes, seq, dl)
            results[label].append(round(t["total"] * 1000, 2))
            meta.setdefault(label, []).append({k: round(v * 1000, 2) for k, v in t.items() if k != "n"})
        st.close()
    out = {}
    for k, v in results.items():
        out[k] = {"runs_ms": v, "median_ms": median(v)}
    out["components_last_run"] = meta
    out["note"] = "each run uses a fresh Store (cold node cache; nodes read from sqlite)"
    write_json("ckpt.json", out)
    print(json.dumps(out, indent=2))


# ---------------- diff ----------------
def cmd_diff(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, args.dirname)
    out = {}
    for label, delta in (("d1", 1), ("d10", 10), ("d100", 100)):
        vals = []
        for run in range(args.runs):
            dl.check()
            st = _fresh_store(base)
            root_a = st.root
            wa = {}
            for j in range(delta):
                wa["df/a%d_%d/f%03d.txt" % (run, delta, j)] = b"before" * 100
            root_a, _ = st.checkpoint(900000 + run * 10 + delta, wa, dl)
            wb = {}
            for j in range(delta):
                wb["df/a%d_%d/f%03d.txt" % (run, delta, j)] = b"after" * 100
            root_b, _ = st.checkpoint(950000 + run * 10 + delta, wb, dl)
            st.cache.clear()
            t0 = time.perf_counter()
            changed = st.diff(root_a, root_b, dl)
            dt = (time.perf_counter() - t0) * 1000
            vals.append(round(dt, 2))
            st.close()
        out[label] = {
            "runs_ms": vals,
            "median_ms": median(vals),
            "changed_count": len(changed),
        }
    write_json("diff.json", out)
    print(json.dumps(out, indent=2))


# ---------------- restore ----------------
def cmd_restore(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, args.dirname)
    st = _fresh_store(base)
    # ensure a target exists
    target = "rs/target.bin"
    data = os.urandom(200 * 1024)
    root, _ = st.checkpoint(777001, {target: data}, dl)
    vals = []
    for run in range(args.runs):
        dl.check()
        st.cache.clear()  # force tree nodes from sqlite
        t0 = time.perf_counter()
        oid = st.tree_get(st.root, target)
        blob = st.read_blob(oid)
        with open(os.path.join(BENCH, "restore_out.bin"), "wb") as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        dt = (time.perf_counter() - t0) * 1000
        vals.append(round(dt, 2))
        assert blob == data, "restore content mismatch"
    out = {
        "runs_ms": vals,
        "median_ms": median(vals),
        "bytes": len(data),
        "note": "cache cleared before each run; includes tree lookup + blob read + write-back+fsync",
    }
    st.close()
    write_json("restore.json", out)
    print(json.dumps(out, indent=2))


# ---------------- disk amplification ----------------
def cmd_diskamp(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, args.dirname)
    if os.path.exists(base):
        shutil.rmtree(base)
    os.makedirs(base)
    st = Store(base, fsync=True, sync_db=True)
    st.root = EMPTY_ROOT
    N = args.base_files
    size = 200 * 1024
    rng = random.Random(4242)
    # base set
    base_writes = {}
    for i in range(N):
        base_writes["amp/base/f%03d.bin" % i] = rng.randbytes(size)
    st.checkpoint(1, base_writes, dl)
    before = count_store(base)
    for c in range(args.checkpoints):
        dl.check()
        w = {}
        for j in range(3):
            idx = (c * 3 + j) % N        # modify an existing file (same path)
            w["amp/base/f%03d.bin" % idx] = rng.randbytes(size)
        st.checkpoint(2 + c, w, dl)
    after = count_store(base)
    full_version_bytes = args.checkpoints * N * size  # every version = N x 200KB
    cas_delta = after["total_bytes"] - before["total_bytes"]
    out = {
        "base_files": N,
        "file_size": size,
        "checkpoints": args.checkpoints,
        "delta_per_ckpt": 3,
        "before_store_bytes": before["total_bytes"],
        "after_store_bytes": after["total_bytes"],
        "cas_delta_bytes": cas_delta,
        "full_version_bytes": full_version_bytes,
        "amplification_vs_full": round(cas_delta / full_version_bytes, 4),
        "theoretical_ratio_delta_over_N": round(3 / N, 4),
        "store": after,
    }
    st.close()
    shutil.rmtree(base, ignore_errors=True)
    write_json("diskamp.json", out)
    print(json.dumps(out, indent=2))


# ---------------- CDC vs full blob ----------------
def cmd_cdc(args):
    dl = Deadline(args.deadline)
    # 200KB file (2048 random text lines x 100 bytes), 100 edits, one line each.
    # Random (non-periodic) lines are required for content-defined boundaries to
    # fire; purely periodic text defeats gear-hash CDC (noted in the report).
    rng = random.Random(99)
    alphabet = b"abcdefghijklmnopqrstuvwxyz0123456789"
    lines = [bytes(rng.choice(alphabet) for _ in range(99)) + b"\n" for _ in range(2048)]
    versions = []
    cur = list(lines)
    for v in range(args.edits + 1):
        versions.append(b"".join(cur))
        idx = rng.randrange(len(cur))
        cur = list(cur)
        cur[idx] = bytes(rng.choice(alphabet) for _ in range(99)) + b"\n"
    assert all(len(v) == 204800 for v in versions)

    # full-blob: every version stored whole
    full_bytes = sum(len(v) for v in versions)
    t0 = time.perf_counter()
    seen_full = set()
    full_written = 0
    for v in versions:
        o = sha(v)
        if o not in seen_full:
            seen_full.add(o)
            full_written += len(v)
    full_cpu = (time.perf_counter() - t0) * 1000

    # CDC
    t0 = time.perf_counter()
    seen = set()
    cdc_written = 0
    chunk_sizes = []
    tail_sizes = []
    for v in versions:
        dl.check()
        chs = Store.chunk_cdc(v)
        for off, ch in chs:
            o = sha(ch)
            if o not in seen:
                seen.add(o)
                cdc_written += len(ch)
        chunk_sizes.extend(len(c) for _, c in chs[:-1])
        tail_sizes.append(len(chs[-1][1]))
    cdc_cpu = (time.perf_counter() - t0) * 1000

    out = {
        "versions": len(versions),
        "bytes_per_version": len(versions[0]),
        "full_blob_bytes": full_bytes,
        "full_blob_written": full_written,
        "full_blob_amp": round(full_written / full_bytes, 4),
        "cdc_bytes_written": cdc_written,
        "cdc_amp": round(cdc_written / full_bytes, 4),
        "cdc_unique_chunks": len(seen),
        "cdc_total_chunks": len(chunk_sizes) + len(tail_sizes),
        "cdc_chunk_min_nonfinal": min(chunk_sizes),
        "cdc_chunk_max_nonfinal": max(chunk_sizes),
        "cdc_chunk_avg_nonfinal": round(sum(chunk_sizes) / len(chunk_sizes), 1),
        "cdc_tail_min": min(tail_sizes),
        "cdc_tail_max": max(tail_sizes),
        "full_blob_cpu_ms": round(full_cpu, 1),
        "cdc_cpu_ms": round(cdc_cpu, 1),
        "cdc_cpu_per_version_ms": round(cdc_cpu / len(versions), 2),
    }
    write_json("cdc.json", out)
    print(json.dumps(out, indent=2))


def cmd_calibrate(args):
    dl = Deadline(args.deadline)
    base = os.path.join(BENCH, "cal")
    if os.path.exists(base):
        shutil.rmtree(base)
    files = gen_files(args.F, args.D)
    rng = random.Random(1)
    st = Store(base, fsync=True, sync_db=True)
    st.root = EMPTY_ROOT
    t0 = time.perf_counter()
    for path, ln in files:
        dl.check()
        st.root = st.tree_put(st.root, path, st.write_blob(content_for(rng, ln)), dl)
    st.flush_nodes()
    st.save_root(st.root)
    wall = (time.perf_counter() - t0) * 1000
    counts = count_store(base)
    print(json.dumps({"F": args.F, "D": args.D, "wall_ms": round(wall, 1), "mem": mem_mb(), "store": counts}, indent=2))
    st.close()
    shutil.rmtree(base, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("cold")
    c.add_argument("--F", type=int, default=70000)
    c.add_argument("--D", type=int, default=7000)
    c.add_argument("--run", type=int, default=1)
    c.add_argument("--seed", type=int, default=20261102)
    c.add_argument("--dirname", default="cold_run1")
    c.add_argument("--no-fsync", action="store_true")
    c.add_argument("--batch", type=int, default=1024)
    c.add_argument("--workers", type=int, default=16)
    c.add_argument("--walk", action="store_true")
    c.add_argument("--deadline", type=float, default=280)

    for name in ("ckpt", "diff", "restore", "diskamp"):
        p = sub.add_parser(name)
        p.add_argument("--dir", dest="dirname", default="main")
        p.add_argument("--runs", type=int, default=3)
        p.add_argument("--deadline", type=float, default=280)
        if name == "diskamp":
            p.add_argument("--base-files", type=int, default=50)
            p.add_argument("--checkpoints", type=int, default=100)

    p = sub.add_parser("cdc")
    p.add_argument("--edits", type=int, default=100)
    p.add_argument("--deadline", type=float, default=280)

    p = sub.add_parser("calibrate")
    p.add_argument("--F", type=int, default=2000)
    p.add_argument("--D", type=int, default=200)
    p.add_argument("--deadline", type=float, default=280)

    args = ap.parse_args()
    t0 = time.perf_counter()
    try:
        {
            "cold": cmd_cold,
            "ckpt": cmd_ckpt,
            "diff": cmd_diff,
            "restore": cmd_restore,
            "diskamp": cmd_diskamp,
            "cdc": cmd_cdc,
            "calibrate": cmd_calibrate,
        }[args.cmd](args)
    except Exception:
        traceback.print_exc()
        return 1
    print("ELAPSED_S=%.2f" % (time.perf_counter() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
