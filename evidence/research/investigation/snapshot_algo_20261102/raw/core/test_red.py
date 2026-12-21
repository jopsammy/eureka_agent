"""Red-first proofs + correctness checks for the CAS/persistent-tree prototype.

Every new judge is first run as a counterfactual assertion that MUST raise
AssertionError, then as the positive assertion.  Also records a mechanical
self-check (counts) so a green result is only accepted when the observation
actually happened.
"""

import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cas_store import Store, EMPTY_ROOT, sha, Deadline  # noqa: E402

RESULTS = []


def record(name, red_ok, green_ok, detail):
    RESULTS.append({"name": name, "red_ok": red_ok, "green_ok": green_ok, "detail": detail})
    print(("PASS" if (red_ok and green_ok) else "FAIL"), name, detail)


def expect_assertion(fn):
    try:
        fn()
    except AssertionError:
        return True
    return False


def main():
    base = tempfile.mkdtemp(prefix="lcore_red_")
    try:
        st = Store(os.path.join(base, "s"), fsync=True, sync_db=True)
        dl = Deadline(120)

        # ---- judge 1: blob dedup ----
        d1 = b"hello world" * 100
        o1 = st.write_blob(d1)
        o2 = st.write_blob(d1)
        oid_ok = o1 == o2 == sha(d1)
        # counterfactual: same content must NOT map to different oids
        red = expect_assertion(lambda: _assert(o1 != o2))
        green = (o1 == o2 and oid_ok)
        record("blob_dedup", red, green, "o1==o2==sha256")

        # ---- judge 2: put/get correctness incl. prefix-like names ----
        # NOTE: a path may not be both a file and a directory, so use a/bb/c
        # (not a/b and a/b/c) to stay a legal file tree.
        paths = ["a/b", "a/bc", "a/bb/c", "x/y/z.txt", "x/y/zz.txt", "root.txt"]
        contents = {}
        root = EMPTY_ROOT
        for i, p in enumerate(paths):
            data = ("content-%d-%s" % (i, p)).encode()
            contents[p] = data
            root = st.tree_put(root, p, st.write_blob(data))
        dl.check()
        got_ok = all(st.tree_get(root, p) == sha(contents[p]) for p in paths)
        red = expect_assertion(lambda: _assert(st.tree_get(root, "a/b") == sha(contents["a/bc"])))
        record("tree_put_get", red, got_ok, "6 paths incl prefix collisions")

        # ---- judge 3: update one leaf changes root, others intact ----
        old_root = root
        new_data = b"updated-b"
        root = st.tree_put(root, "a/b", st.write_blob(new_data))
        root_changed = root != old_root
        others_ok = all(
            st.tree_get(root, p) == sha(contents[p]) for p in paths if p != "a/b"
        )
        new_ok = st.tree_get(root, "a/b") == sha(new_data)
        red = expect_assertion(lambda: _assert(root == old_root))
        record("root_changes_on_update", red, root_changed and others_ok and new_ok,
               "root changed, siblings intact")

        # ---- judge 4: diff ----
        # build root_b: change a/b, add a/new.txt, remove root.txt
        rb = root
        rb = st.tree_put(rb, "a/b", st.write_blob(b"diff-b"))
        rb = st.tree_put(rb, "a/new.txt", st.write_blob(b"new"))
        # removal: rebuild without root.txt by re-putting all except it
        rb2 = EMPTY_ROOT
        keep = dict(contents)
        keep["a/b"] = b"diff-b"
        keep["a/new.txt"] = b"new"
        keep.pop("root.txt")
        for p, d in keep.items():
            rb2 = st.tree_put(rb2, p, st.write_blob(d))
        changes = st.diff(root, rb2)
        expect = sorted(["a/b", "a/new.txt", "root.txt"])
        red = expect_assertion(lambda: _assert(sorted(changes) == ["a/b"]))
        record("diff_list", red, sorted(changes) == expect, "changes=%s" % changes)

        # ---- judge 5: persistence across reopen (nodes from sqlite) ----
        st.flush_nodes()
        st.save_root(root)
        st.close()
        st2 = Store(os.path.join(base, "s"), fsync=False, sync_db=False)
        reopened_ok = all(st2.tree_get(st2.root, p) == sha(contents[p]) for p in paths if p != "a/b")
        reopened_new = st2.tree_get(st2.root, "a/b") == sha(new_data)
        red = expect_assertion(lambda: _assert(st2.tree_get(st2.root, "a/b") == sha(contents["a/b"])))
        record("reopen_persist", red, reopened_ok and reopened_new,
               "root=%s" % st2.root.hex()[:12])
        st2.close()

        # ---- judge 6: journal append-only records ----
        st3 = Store(os.path.join(base, "j"), fsync=False, sync_db=False)
        st3.checkpoint(1, {"p/a.txt": b"aa", "p/b.txt": b"bb"}, dl)
        st3.checkpoint(2, {"p/a.txt": b"aa2"}, dl)
        with open(st3.journal_path, "r", encoding="utf-8") as f:
            lines = [json.loads(x) for x in f if x.strip()]
        j_ok = (
            len(lines) == 3
            and lines[0]["seq"] == 1
            and lines[2]["path"] == "p/a.txt"
            and lines[2]["before_oid"] == sha(b"aa").hex()
            and lines[2]["after_oid"] == sha(b"aa2").hex()
        )
        red = expect_assertion(lambda: _assert(len(lines) == 2))
        record("journal", red, j_ok, "3 records, seq/before/after ok")
        st3.close()

        # ---- judge 7: CDC partition + bounds ----
        data = bytes((i * 37 + 11) & 0xFF for i in range(200_000))
        chunks = Store.chunk_cdc(data)
        rebuilt = b"".join(c for _, c in chunks)
        partition_ok = rebuilt == data
        bounds_ok = all(4096 <= len(c) <= 65536 for _, c in chunks[:-1])
        red = expect_assertion(lambda: _assert(rebuilt != data))
        record("cdc_partition", red, partition_ok and bounds_ok,
               "nchunks=%d sizes=%s" % (len(chunks), [len(c[1]) for c in chunks[:4]]))

        # ---- mechanism self-check: physical counts ----
        sdir = os.path.join(base, "s")
        blob_files = sum(len(fs) for _, _, fs in os.walk(os.path.join(sdir, "blobs")))
        con = sqlite3.connect(os.path.join(sdir, "nodes.db"))
        node_rows = con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        con.close()
        tmp_files = sum(len(fs) for _, _, fs in os.walk(os.path.join(sdir, "tmp")))
        sc_ok = blob_files > 0 and node_rows > 0 and tmp_files == 0
        record("self_check_counts", expect_assertion(lambda: _assert(blob_files == 0)),
               sc_ok, "blobs=%d nodes=%d tmp=%d" % (blob_files, node_rows, tmp_files))

        ok = all(r["red_ok"] and r["green_ok"] for r in RESULTS)
        print("OVERALL", "PASS" if ok else "FAIL", "n=%d" % len(RESULTS))
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_red_result.json"), "w", encoding="utf-8") as f:
            json.dump({"overall": "PASS" if ok else "FAIL", "results": RESULTS}, f, indent=2)
        return 0 if ok else 1
    finally:
        shutil.rmtree(base, ignore_errors=True)


def _assert(cond):
    if not cond:
        raise AssertionError("expected true")


if __name__ == "__main__":
    raise SystemExit(main())
