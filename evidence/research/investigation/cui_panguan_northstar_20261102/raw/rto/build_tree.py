"""Phase 1: build a 70k-file baseline CAS tree in _bench/rto/store.

Content uses an 8-blob dedup pool (0..4096 B), so tree cost dominates and the
build stays under the 280 s deadline (L-CORE cold build was 191 s with unique
blobs).  Saves raw/rto/base_files.json for later full-tree materialisation.
"""

import json
import os
import random
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cas_store import Store, EMPTY_ROOT, Deadline  # noqa: E402

INVEST = os.path.abspath(os.path.join(HERE, "..", ".."))
BENCH = os.path.join(INVEST, "_bench", "rto")
STORE = os.path.join(BENCH, "store")
F = 70000
D = 7000
POOL_SIZES = [0, 1, 3, 64, 256, 1024, 2048, 4096]


def gen_dirs(n):
    out = []

    def rec(prefix, depth):
        if len(out) >= n:
            return
        cur = prefix + "d%06d" % len(out)
        out.append(cur)
        if depth > 0:
            for _ in range(2):
                if len(out) >= n:
                    return
                rec(cur + "/", depth - 1)

    rec("", 12)
    return out[:n]


def gen_files(count, dirs, seed=20261102):
    rng = random.Random(seed)
    deep = [d for d in dirs if d.count("/") >= 8] or dirs
    files = []
    for i in range(count):
        d = deep[i % len(deep)]
        files.append((d + "/f%06d.txt" % i, POOL_SIZES[i % len(POOL_SIZES)]))
    return files


def main():
    dl = Deadline(280)
    t_all = time.perf_counter()
    if os.path.exists(STORE):
        shutil.rmtree(STORE)
    os.makedirs(STORE)
    dirs = gen_dirs(D)
    files = gen_files(F, dirs)
    print("dirs=%d files=%d" % (len(dirs), len(files)), flush=True)

    st = Store(STORE, fsync=True, sync_db=True)
    st.root = EMPTY_ROOT

    # unique contents for the pool
    pool_oid = {}
    t_blob = 0.0
    for ln in POOL_SIZES:
        data = bytes((i * 37 + ln) & 0xFF for i in range(ln))
        t0 = time.perf_counter()
        pool_oid[ln] = st.write_blob(data)
        t_blob += time.perf_counter() - t0

    t0 = time.perf_counter()
    n = 0
    batch = 2000
    for bs in range(0, len(files), batch):
        dl.check()
        for path, ln in files[bs:bs + batch]:
            st.root = st.tree_put(st.root, path, pool_oid[ln], dl)
            n += 1
        if (bs // batch) % 5 == 0:
            print("[tree] %d/%d elapsed=%.1fs" % (n, len(files),
                  time.perf_counter() - t_all), flush=True)
    t_tree = time.perf_counter() - t0

    print("[tree] puts done %.1fs; flushing nodes..." % t_tree, flush=True)
    st.begin_bulk()
    st.end_bulk()
    st.save_root(st.root)
    wall = time.perf_counter() - t_all

    node_rows = st.db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    out = {
        "F": F, "D": len(dirs),
        "files_processed": n, "files_expected": len(files),
        "blob_writes": st.stats["blob_writes"],
        "blob_dedup_hits": st.stats["blob_dedup_hits"],
        "node_rows": node_rows,
        "root": st.root.hex(),
        "tree_put_ms": round(t_tree * 1000, 1),
        "wall_s": round(wall, 2),
        "deadline_s": 280,
    }
    assert n == len(files) and n == F
    assert st.stats["blob_writes"] == len(POOL_SIZES)  # only the dedup pool
    with open(os.path.join(HERE, "base_files.json"), "w", encoding="utf-8") as f:
        json.dump({"files": [[p, ln] for p, ln in files]}, f)
    with open(os.path.join(HERE, "build_tree.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    st.close()
    print(json.dumps(out, indent=2))
    print("ELAPSED_S=%.2f" % (time.perf_counter() - t_all))


if __name__ == "__main__":
    main()
