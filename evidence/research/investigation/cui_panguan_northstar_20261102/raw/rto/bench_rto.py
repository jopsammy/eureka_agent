"""M2-d RTO bench: delta chain vs periodic baseline, parallel replay,
RTO decomposition, guard rollback, lazy vs full materialisation.

Usage:
  python bench_rto.py setup
  python bench_rto.py depth
  python bench_rto.py parallel
  python bench_rto.py decompose
  python bench_rto.py guard
  python bench_rto.py lazy
  python bench_rto.py lookup

All commands use a hard 280 s deadline and write raw/rto/*.json.
Blob reads go straight to the filesystem (no sqlite) during timed work, so
threads are safe; tree lookup is measured separately.
"""

import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cas_store import Store, Deadline  # noqa: E402
import rto_common as rc  # noqa: E402

INVEST = os.path.abspath(os.path.join(HERE, "..", ".."))
BENCH = os.path.join(INVEST, "_bench", "rto")
STORE = os.path.join(BENCH, "store")
WS = os.path.join(BENCH, "ws")
WS_SMALL = os.path.join(BENCH, "ws_small")
DL_S = 280

with open(os.path.join(HERE, "env_manifest.json"), encoding="utf-8") as f:
    M = json.load(f)

DEPTHS = [1, 7, 30, 90, 200]
BASELINE_KS = [7, 30, 90]


def blob_path(store_dir, oid_hex):
    return os.path.join(store_dir, "blobs", oid_hex[:2], oid_hex)


def read_blob(store_dir, oid_hex):
    with open(blob_path(store_dir, oid_hex), "rb") as f:
        return f.read()


def med(xs):
    return statistics.median(xs) if xs else None


def walk_all(st, root):
    """Recursive full-tree walk with path prefixes (enum_entries is per-dir)."""
    out = []

    def rec(node_oid, prefix):
        for name, (kind, target) in st.enum_entries(node_oid).items():
            p = prefix + name.decode("utf-8", "surrogateescape")
            if kind == 1:  # KIND_DIR
                rec(target, p + "/")
            else:
                out.append((p, target))

    rec(root, "")
    return out


def write_json(name, obj):
    p = os.path.join(HERE, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
    print("WROTE", p)
    return p


# ---------------------------------------------------------------- setup
def cmd_setup():
    dl = Deadline(DL_S)
    for d in (WS, WS_SMALL):
        os.makedirs(d, exist_ok=True)
    meta = M["paths"]
    t0 = time.perf_counter()
    n = 0
    for path, pm in meta.items():
        dl.check()
        data = rc.decompress(read_blob(STORE, pm["last_oid"]))
        assert rc.sha_hex(data) == pm["content_sha"][M["versions"]]
        out = os.path.join(WS, path.replace("chains/", ""))
        with open(out, "wb") as f:
            f.write(data)
        n += 1
    bm = M["big"]
    data = rc.decompress(read_blob(STORE, bm["last_oid"]))
    with open(os.path.join(WS, "big_200k.bin"), "wb") as f:
        f.write(data)
    out = {"workspace_files": n + 1, "setup_ms": round((time.perf_counter() - t0) * 1000, 1)}
    write_json("setup.json", out)
    print(json.dumps(out))


# ---------------------------------------------------------------- depth
def replay_detailed(store_dir, pm, target, k, out_path=None,
                    do_write=True, do_fsync=True, verify=True, seg=None):
    """Reconstruct version `target` from nearest baseline (k=None -> v0)."""
    if seg is None:
        seg = {}
    start = 0 if k is None else (target // k) * k
    # base full blob
    t = time.perf_counter()
    raw = read_blob(store_dir, pm["full_oids"][str(start)])
    seg["base_read"] = seg.get("base_read", 0.0) + (time.perf_counter() - t)
    t = time.perf_counter()
    content = rc.decompress(raw)
    seg["base_decomp"] = seg.get("base_decomp", 0.0) + (time.perf_counter() - t)
    bytes_logical = len(content)
    bytes_phys = len(raw)
    patch_read = 0.0
    patch_decomp = 0.0
    apply_t = 0.0
    for j in range(start, target):
        oid = pm["patch_oids"][j]
        t = time.perf_counter()
        praw = read_blob(store_dir, oid)
        patch_read += time.perf_counter() - t
        t = time.perf_counter()
        patch = rc.decompress(praw)
        patch_decomp += time.perf_counter() - t
        bytes_logical += len(patch)
        bytes_phys += len(praw)
        t = time.perf_counter()
        content = rc.apply_fwd(content, patch)
        apply_t += time.perf_counter() - t
    seg["patch_read"] = seg.get("patch_read", 0.0) + patch_read
    seg["patch_decomp"] = seg.get("patch_decomp", 0.0) + patch_decomp
    seg["apply"] = seg.get("apply", 0.0) + apply_t
    if verify:
        t = time.perf_counter()
        h = rc.sha_hex(content)
        seg["verify"] = seg.get("verify", 0.0) + (time.perf_counter() - t)
        assert h == pm["content_sha"][target], "replay content mismatch"
    if do_write and out_path:
        t = time.perf_counter()
        with open(out_path, "wb") as f:
            f.write(content)
        seg["write"] = seg.get("write", 0.0) + (time.perf_counter() - t)
        if do_fsync:
            t = time.perf_counter()
            with open(out_path, "rb+") as f:
                os.fsync(f.fileno())
            seg["fsync"] = seg.get("fsync", 0.0) + (time.perf_counter() - t)
    return content, bytes_logical, bytes_phys, start


def cmd_depth():
    dl = Deadline(DL_S)
    meta = M["paths"]
    sample = sorted(meta)[:5]
    out = {"per_depth": {}, "note": "single path replay + workspace write + fsync; "
                                    "3 runs, median"}
    tmp = os.path.join(WS, "_replay_tmp.bin")
    for target in DEPTHS:
        row = {}
        for mode in ["pure_delta"] + ["k%d" % k for k in BASELINE_KS]:
            k = None if mode == "pure_delta" else int(mode[1:])
            walls, rl, rp, starts = [], [], [], []
            cfg_seg = None
            for run in range(3):
                dl.check()
                path = sample[run % len(sample)]
                pm = meta[path]
                seg = {}
                t0 = time.perf_counter()
                _c, bl, bp, st = replay_detailed(STORE, pm, target, k,
                                                 out_path=tmp, seg=seg)
                walls.append((time.perf_counter() - t0) * 1000)
                rl.append(bl)
                rp.append(bp)
                starts.append(st)
                if run == 0:
                    cfg_seg = {kk: round(v * 1000, 3) for kk, v in seg.items()}
            row[mode] = {
                "runs_ms": [round(w, 3) for w in walls],
                "median_ms": round(med(walls), 3),
                "logical_bytes": med(rl),
                "physical_bytes": med(rp),
                "replay_steps": max(target - s for s in starts),
                "start_versions": starts,
                "segments_ms_first_run": cfg_seg,
            }
        out["per_depth"][str(target)] = row
        print("depth %d done" % target, flush=True)
    write_json("depth.json", out)


# ---------------------------------------------------------------- parallel
def _worker_replay(store_dir, pm, target, k, out_path, do_write, do_fsync):
    return replay_detailed(store_dir, pm, target, k, out_path=out_path,
                           do_write=do_write, do_fsync=do_fsync, verify=True)


def run_parallel(paths_meta, target, k, workers, do_write=True, do_fsync=True):
    if workers == 1:
        t0 = time.perf_counter()
        for i, pm in enumerate(paths_meta):
            _w_replay(store_dir=STORE, pm=pm, target=target, k=k,
                      out_path=os.path.join(WS, "_par_%d.bin" % i),
                      do_write=do_write, do_fsync=do_fsync)
        return (time.perf_counter() - t0) * 1000
    with ThreadPoolExecutor(max_workers=workers) as ex:
        t0 = time.perf_counter()
        futs = [ex.submit(_worker_replay, STORE, pm, target, k,
                          os.path.join(WS, "_par_%d.bin" % i), do_write, do_fsync)
                for i, pm in enumerate(paths_meta)]
        for f in futs:
            f.result()
        return (time.perf_counter() - t0) * 1000


def _w_replay(store_dir, pm, target, k, out_path, do_write, do_fsync):
    return replay_detailed(store_dir, pm, target, k, out_path=out_path,
                           do_write=do_write, do_fsync=do_fsync, verify=True)


def cmd_parallel():
    dl = Deadline(DL_S)
    meta = M["paths"]
    paths = sorted(meta)
    out = {"target_depth": 200, "paths": len(paths),
           "note": "pre-resolved oids; timed work = blob read+decompress+apply+"
                   "(write,fsync); threads; 3 runs median"}
    # variants separate I/O vs fsync vs CPU
    variants = {
        "full_write_fsync": dict(do_write=True, do_fsync=True),
        "write_nofsync": dict(do_write=True, do_fsync=False),
        "pure_cpu": dict(do_write=False, do_fsync=False),
    }
    for vname, vv in variants.items():
        row = {}
        base = None
        for w in [1, 4, 16]:
            vals = []
            for run in range(3):
                dl.check()
                ms = run_parallel([meta[p] for p in paths], 200, None, w, **vv)
                vals.append(ms)
            m = med(vals)
            row[str(w)] = {"runs_ms": [round(x, 1) for x in vals],
                           "median_ms": round(m, 1)}
            if w == 1:
                base = m
        for w in [1, 4, 16]:
            m = row[str(w)]["median_ms"]
            row[str(w)]["speedup"] = round(base / m, 3) if m else None
        # Amdahl parallel fraction fit
        ps = []
        for w in [4, 16]:
            s = row[str(w)]["speedup"]
            if s and s > 0:
                ps.append((1 - 1 / s) / (1 - 1 / w))
        row["amdahl_p_fit"] = round(sum(ps) / len(ps), 4) if ps else None
        out[vname] = row
        print("parallel %s done" % vname, flush=True)
    write_json("parallel.json", out)


# ---------------------------------------------------------------- decompose
def cmd_decompose():
    dl = Deadline(DL_S)
    meta = M["paths"]
    sample = sorted(meta)[0]
    tmp = os.path.join(WS, "_dec_tmp.bin")
    out = {"per_depth": {}, "note": "single path, pure delta from v0, 3 runs, "
                                    "first-run segment shares"}
    for target in [30, 90, 200]:
        runs = []
        for run in range(3):
            dl.check()
            seg = {}
            t0 = time.perf_counter()
            replay_detailed(STORE, meta[sample], target, None, out_path=tmp, seg=seg)
            total = (time.perf_counter() - t0) * 1000
            runs.append({"total_ms": total,
                         "seg": {k: v * 1000 for k, v in seg.items()}})
        # median per segment
        keys = set()
        for r in runs:
            keys |= set(r["seg"])
        med_seg = {k: round(med([r["seg"][k] for r in runs if k in r["seg"]]), 3)
                   for k in keys}
        mtotal = med([r["total_ms"] for r in runs])
        shares = {k: round(v / mtotal * 100, 2) for k, v in med_seg.items()}
        out["per_depth"][str(target)] = {
            "total_ms": round(mtotal, 3),
            "median_segments_ms": {k: round(v, 3) for k, v in med_seg.items()},
            "segment_share_pct": shares,
            "runs": runs,
        }
        print("decompose %d done" % target, flush=True)
    write_json("decompose.json", out)


# ---------------------------------------------------------------- guard rollback
def guard_rollback_path(store_dir, pm, from_v, to_v, ws_path, do_fsync=True):
    seg = {}
    t = time.perf_counter()
    with open(ws_path, "rb") as f:
        cur = f.read()
    seg["read_ws"] = time.perf_counter() - t
    t = time.perf_counter()
    h = rc.sha_hex(cur)
    seg["guard_after"] = time.perf_counter() - t
    if h != pm["content_sha"][from_v]:
        return {"conflict": True, "seg": seg, "guard_ok": False}, cur
    for j in range(from_v - 1, to_v - 1, -1):
        oid = pm["patch_oids"][j]
        t = time.perf_counter()
        raw = read_blob(store_dir, oid)
        seg["patch_read"] = seg.get("patch_read", 0.0) + (time.perf_counter() - t)
        t = time.perf_counter()
        patch = rc.decompress(raw)
        seg["patch_decomp"] = seg.get("patch_decomp", 0.0) + (time.perf_counter() - t)
        t = time.perf_counter()
        cur = rc.apply_rev(cur, patch)
        seg["apply"] = seg.get("apply", 0.0) + (time.perf_counter() - t)
    t = time.perf_counter()
    h2 = rc.sha_hex(cur)
    seg["guard_before"] = time.perf_counter() - t
    ok = h2 == pm["content_sha"][to_v]
    t = time.perf_counter()
    with open(ws_path, "wb") as f:
        f.write(cur)
    seg["write"] = time.perf_counter() - t
    if do_fsync:
        t = time.perf_counter()
        with open(ws_path, "rb+") as f:
            os.fsync(f.fileno())
        seg["fsync"] = time.perf_counter() - t
    return {"conflict": False, "guard_ok": ok, "seg": seg}, cur


def cmd_guard():
    dl = Deadline(DL_S)
    meta = M["paths"]
    paths = sorted(meta)
    out = {"per_case": {}, "note": "from v200 reverse to target; guard = sha256 "
                                   "of on-disk file vs recorded after/before; 3 runs"}
    tmp_dir = os.path.join(BENCH, "guard_ws")
    os.makedirs(tmp_dir, exist_ok=True)
    for dpaths in (10, 100):
        for roll_depth in (10, 100):
            to_v = 200 - roll_depth
            totals, per_path, all_ok = [], [], True
            for run in range(3):
                dl.check()
                # setup: write v200 contents to workspace
                for i, p in enumerate(paths[:dpaths]):
                    data = rc.decompress(read_blob(STORE, meta[p]["last_oid"]))
                    with open(os.path.join(tmp_dir, "g%03d.txt" % i), "wb") as f:
                        f.write(data)
                t0 = time.perf_counter()
                for i, p in enumerate(paths[:dpaths]):
                    res, _ = guard_rollback_path(
                        STORE, meta[p], 200, to_v,
                        os.path.join(tmp_dir, "g%03d.txt" % i))
                    all_ok = all_ok and res["guard_ok"]
                total = (time.perf_counter() - t0) * 1000
                totals.append(total)
                per_path.append(total / dpaths)
            key = "dpaths%d_rollback%d" % (dpaths, roll_depth)
            out["per_case"][key] = {
                "paths": dpaths, "rollback_depth": roll_depth,
                "runs_ms": [round(x, 3) for x in totals],
                "median_ms": round(med(totals), 3),
                "median_per_path_ms": round(med(per_path), 4),
                "guard_all_ok": all_ok,
            }
            print("guard", key, out["per_case"][key]["median_ms"], flush=True)

    # big 200KB direct comparison with L-CORE restore 3.58 ms/200KB
    bm = M["big"]
    big_ws = os.path.join(tmp_dir, "big.bin")
    for roll_depth in (1, 10):
        totals = []
        for run in range(3):
            dl.check()
            with open(big_ws, "wb") as f:
                f.write(rc.decompress(read_blob(STORE, bm["last_oid"])))
            t0 = time.perf_counter()
            res, _ = guard_rollback_path(STORE, bm, 200, 200 - roll_depth, big_ws)
            totals.append((time.perf_counter() - t0) * 1000)
            assert res["guard_ok"], "big guard failed"
        out["per_case"]["big200k_rollback%d" % roll_depth] = {
            "paths": 1, "rollback_depth": roll_depth, "file_bytes": M["big"]["content_len"][200],
            "runs_ms": [round(x, 3) for x in totals],
            "median_ms": round(med(totals), 3),
        }
        print("guard big200k rollback%d" % roll_depth, med(totals), flush=True)
    write_json("guard.json", out)


# ---------------------------------------------------------------- lazy vs full
def cmd_lazy():
    dl = Deadline(DL_S)
    meta = M["paths"]
    base_files = json.load(open(os.path.join(HERE, "base_files.json"), encoding="utf-8"))["files"]
    out = {"note": "lazy = rollback only affected paths; full = walk tree + read "
                   "every blob + write every file (measured at small F, extrapolated)"}
    # lazy: rollback 10 paths, depth 200 -> 190 (reuse guard path)
    tmp_dir = os.path.join(BENCH, "lazy_ws")
    os.makedirs(tmp_dir, exist_ok=True)
    totals = []
    for run in range(3):
        dl.check()
        for i, p in enumerate(sorted(meta)[:10]):
            with open(os.path.join(tmp_dir, "l%03d.txt" % i), "wb") as f:
                f.write(rc.decompress(read_blob(STORE, meta[p]["last_oid"])))
        t0 = time.perf_counter()
        for i, p in enumerate(sorted(meta)[:10]):
            guard_rollback_path(STORE, meta[p], 200, 190,
                                os.path.join(tmp_dir, "l%03d.txt" % i))
        totals.append((time.perf_counter() - t0) * 1000)
    out["lazy_rollback_10paths"] = {
        "runs_ms": [round(x, 3) for x in totals],
        "median_ms": round(med(totals), 3),
    }

    # full tree walk at 70k (read tree only, no blob materialisation)
    st = Store(STORE, fsync=True, sync_db=True)
    st.cache.clear()
    t0 = time.perf_counter()
    entries = walk_all(st, st.root)
    walk_ms = (time.perf_counter() - t0) * 1000
    out["full_tree_walk_70k"] = {"entries": len(entries), "ms": round(walk_ms, 3)}
    st.close()
    assert len(entries) >= 70000, "walk found %d" % len(entries)

    # full materialisation at small F (from the dedup-pool baseline files)
    out["full_materialize"] = {}
    for fsmall in (2000, 10000):
        ws = os.path.join(BENCH, "full_ws_%d" % fsmall)
        os.makedirs(ws, exist_ok=True)
        st = Store(STORE, fsync=True, sync_db=True)
        rows = base_files[:fsmall]
        # pre-resolve oids (tree lookup, untimed)
        oids = []
        for path, _ln in rows:
            oid = st.tree_get(st.root, path)
            assert oid is not None
            oids.append(oid)
        st.close()
        vals = []
        for run in range(3 if fsmall <= 2000 else 2):
            dl.check()
            t0 = time.perf_counter()
            for (path, _ln), oid in zip(rows, oids):
                data = read_blob(STORE, oid.hex())  # pool blobs are stored raw
                with open(os.path.join(ws, "m_%s" % path.replace("/", "_")), "wb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            vals.append((time.perf_counter() - t0) * 1000)
        out["full_materialize"][str(fsmall)] = {
            "runs_ms": [round(x, 1) for x in vals],
            "median_ms": round(med(vals), 1),
            "per_file_ms": round(med(vals) / fsmall, 4),
        }
        print("full materialize F=%d" % fsmall, med(vals), flush=True)
    # linear extrapolation to 70k
    pf = out["full_materialize"]["10000"]["per_file_ms"]
    out["full_materialize_extrapolated_70k_ms"] = round(pf * 70000, 1)
    out["lazy_vs_full"] = {
        "lazy_10paths_ms": out["lazy_rollback_10paths"]["median_ms"],
        "full_70k_extrapolated_ms": out["full_materialize_extrapolated_70k_ms"],
        "ratio": round(out["full_materialize_extrapolated_70k_ms"] /
                       out["lazy_rollback_10paths"]["median_ms"], 2),
    }
    write_json("lazy.json", out)


# ---------------------------------------------------------------- lookup
def cmd_lookup():
    dl = Deadline(DL_S)
    meta = M["paths"]
    st = Store(STORE, fsync=True, sync_db=True)
    paths = sorted(meta)
    vals = []
    for run in range(5):
        dl.check()
        st.cache.clear()  # cold node cache; nodes come from sqlite
        t0 = time.perf_counter()
        for p in paths:
            oid = st.tree_get(st.root, p)
            assert oid is not None
        vals.append((time.perf_counter() - t0) * 1000 / len(paths))
    out = {"paths": len(paths), "median_ms_per_lookup": round(med(vals), 5),
           "runs_ms_per_lookup": [round(v, 5) for v in vals],
           "note": "cold node cache each run (sqlite reads)"}
    st.close()
    write_json("lookup.json", out)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.perf_counter()
    if cmd == "setup":
        cmd_setup()
    elif cmd == "depth":
        cmd_depth()
    elif cmd == "parallel":
        cmd_parallel()
    elif cmd == "decompose":
        cmd_decompose()
    elif cmd == "guard":
        cmd_guard()
    elif cmd == "lazy":
        cmd_lazy()
    elif cmd == "lookup":
        cmd_lookup()
    else:
        raise SystemExit("unknown cmd %s" % cmd)
    print("ELAPSED_S=%.2f" % (time.perf_counter() - t0))


if __name__ == "__main__":
    main()
