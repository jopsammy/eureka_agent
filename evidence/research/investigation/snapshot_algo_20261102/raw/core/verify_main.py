"""Fresh-process persistence + integrity verification on the 70k tree."""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cas_store import Store, sha  # noqa: E402
from bench_core import gen_files, content_for  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", "..", "_bench", "core", "main"))


def main():
    t0 = time.perf_counter()
    st = Store(BASE, fsync=False, sync_db=False)
    files = gen_files(70000, 7000)
    rng = random.Random(20261102)
    checked = 0
    ok = 0
    for i, (path, ln) in enumerate(files[:50]):
        data = content_for(rng, ln)
        oid = st.tree_get(st.root, path)
        if oid is not None and st.read_blob(oid) == data and sha(data) == oid:
            ok += 1
        checked += 1
    # sample from the middle / end too (skip generating earlier contents by
    # checking only blob integrity: oid -> sha(blob))
    mid_ok = 0
    mid_checked = 0
    for path, _ in files[35000:35020]:
        oid = st.tree_get(st.root, path)
        if oid is None:
            continue
        blob = st.read_blob(oid)
        mid_checked += 1
        if sha(blob) == oid:
            mid_ok += 1
    journal_lines = 0
    if os.path.exists(st.journal_path):
        with open(st.journal_path, "r", encoding="utf-8") as f:
            journal_lines = sum(1 for line in f if line.strip())
    root_file_size = os.path.getsize(st.root_path) if os.path.exists(st.root_path) else None
    tmp_files = sum(len(fs) for _, _, fs in os.walk(st.tmp_dir))
    nodes = st.db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    out = {
        "root": st.root.hex(),
        "root_file_size": root_file_size,
        "first50_checked": checked,
        "first50_ok": ok,
        "mid20_checked": mid_checked,
        "mid20_sha_ok": mid_ok,
        "journal_lines": journal_lines,
        "tmp_files": tmp_files,
        "node_rows": nodes,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "note": "fresh process; nodes loaded from sqlite via content id",
    }
    st.close()
    with open(os.path.join(HERE, "verify_main.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    assert ok == 50 and mid_ok == mid_checked and root_file_size == 32


if __name__ == "__main__":
    main()
