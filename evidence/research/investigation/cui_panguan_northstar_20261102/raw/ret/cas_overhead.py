"""M2-a: measure real per-change metadata overhead of the L-CORE CAS prototype.

Reuses (read-only import) the already-measured prototype; does NOT rewrite it.
Purpose: validate/correct the 14.8 KB/change metadata anchor derived from the
L-CORE 200KB-file disk-amp run, for SMALL changed files (write p50 3.9KB).

Writes: raw/ret/cas_overhead.json ; spool under _bench/ret/cas/ (deleted after).
"""
import importlib.util
import json
import os
import random
import shutil
import statistics
import sys
import time

BASE = r"D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102"
OUT = os.path.join(BASE, "raw", "ret")
BENCH = os.path.join(BASE, "_bench", "ret", "cas")
CORE = r"D:\eureka_agent\test_reports\investigation\snapshot_algo_20261102\raw\core"


def load_cas():
    spec = importlib.util.spec_from_file_location("cas_store", os.path.join(CORE, "cas_store.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def dir_bytes(p):
    t = 0
    for root, _, files in os.walk(p):
        for f in files:
            try:
                t += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return t


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.isdir(BENCH):
        shutil.rmtree(BENCH)
    os.makedirs(BENCH, exist_ok=True)
    cas = load_cas()
    Deadline = cas.Deadline

    rng = random.Random(11)
    N_FILES = 2000
    N_CP = 120
    K = 3
    # realistic deep path (L-CORE tree used path depth 9-13; 70k dev tree too)
    DEPTH = 10
    prefix = "/".join("d%d" % i for i in range(DEPTH - 1))

    dl = Deadline(280)
    t0 = time.perf_counter()
    store = cas.Store(BENCH, fsync=False, sync_db=True)
    writes = {}
    for d in range(200):
        for f in range(10):
            writes["%s/b%03d/f%02d.txt" % (prefix, d, f)] = rng.randbytes(rng.randrange(200, 8000))
    root, _ = store.checkpoint(0, writes, deadline=dl)
    store.close()
    t_build = time.perf_counter() - t0

    base_bytes = dir_bytes(BENCH)
    db0 = os.path.getsize(os.path.join(BENCH, "nodes.db"))
    blob0 = dir_bytes(os.path.join(BENCH, "blobs"))

    # incremental checkpoints: K small-file changes each
    paths = list(writes.keys())
    t1 = time.perf_counter()
    store = cas.Store(BENCH, fsync=False, sync_db=True)
    change_sizes = []
    for cp in range(1, N_CP + 1):
        dl.check()
        cur = {}
        for _ in range(K):
            p = rng.choice(paths)
            sz = max(128, int(rng.gauss(3900, 2500)))
            cur[p] = rng.randbytes(sz)
            change_sizes.append(sz)
        store.checkpoint(cp, cur, deadline=dl)
        store.compact()
    store.close()
    t_inc = time.perf_counter() - t1

    end_bytes = dir_bytes(BENCH)
    db1 = os.path.getsize(os.path.join(BENCH, "nodes.db"))
    blob1 = dir_bytes(os.path.join(BENCH, "blobs"))
    journal = os.path.getsize(os.path.join(BENCH, "journal.jsonl"))
    n_changes = N_CP * K
    content = sum(change_sizes)
    db_growth = db1 - db0
    blob_growth = blob1 - blob0

    res = {
        "params": {"N_FILES": N_FILES, "N_CP": N_CP, "K": K, "n_changes": n_changes,
                   "content_bytes": content, "mean_change_B": statistics.fmean(change_sizes)},
        "timing_s": {"cold_build": t_build, "incremental": t_inc,
                     "per_checkpoint_ms": t_inc / N_CP * 1000},
        "bytes": {"total_before": base_bytes, "total_after": end_bytes,
                  "total_growth": end_bytes - base_bytes,
                  "db_before": db0, "db_after": db1, "db_growth": db_growth,
                  "blob_before": blob0, "blob_after": blob1, "blob_growth": blob_growth,
                  "journal": journal},
        "per_change": {
            "content_B": content / n_changes,
            "blob_growth_B": blob_growth / n_changes,
            "db_growth_B": db_growth / n_changes,
            "total_growth_B": (end_bytes - base_bytes) / n_changes,
            "meta_B_excl_content": (end_bytes - base_bytes - blob_growth) / n_changes,
        },
        "self_check": {
            "n_files_checked": N_FILES,
            "n_changes": n_changes,
            "db_growth_positive": db_growth > 0,
            "blob_growth_positive": blob_growth > 0,
            "journal_positive": journal > 0,
            "root_is_32B": os.path.getsize(os.path.join(BENCH, "ROOT")) == 32,
        },
    }
    with open(os.path.join(OUT, "cas_overhead.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
