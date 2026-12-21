"""Crash-consistency simulations (no process killing; state is constructed).

Scenarios:
  A: crash after blob write, before tree/journal/root  -> orphan blob
  B: crash during blob write (tmp left behind)         -> tmp residue
  C: crash after nodes flushed + journal written, before root save
                                                       -> orphan nodes + uncommitted journal
  D: atomic root replace (tmp root left)               -> old root intact

Each scenario re-opens the store and reports what survives.
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cas_store import Store, EMPTY_ROOT, sha  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", "..", "_bench", "core", "crashsim"))


def red(fn):
    """Return True iff the counterfactual assertion raises AssertionError."""
    try:
        fn()
    except AssertionError:
        return True
    return False


def _a(cond):
    if not cond:
        raise AssertionError("expected true")


def fresh():
    if os.path.exists(BASE):
        shutil.rmtree(BASE)
    return Store(BASE, fsync=False, sync_db=False)


def blob_files(st):
    n = 0
    for _, _, fs in os.walk(st.blob_dir):
        n += len(fs)
    return n


def main():
    out = {}
    # ---- scenario A ----
    st = fresh()
    st.checkpoint(1, {"a.txt": b"v1"}, journal=True)
    r1 = st.root
    orphan_oid = st.write_blob(b"orphan-content")   # blob only
    st.close()
    st = Store(BASE, fsync=False, sync_db=False)
    out["A"] = {
        "root_unchanged": st.root == r1,
        "root_red_ok": red(lambda: _a(st.root != r1)),
        "a_still_v1": st.read_blob(st.tree_get(st.root, "a.txt")) == b"v1",
        "orphan_blob_on_disk": os.path.exists(st._blob_path(orphan_oid)),
        "orphan_referenced_by_tree": st.tree_get(st.root, "a.txt") == orphan_oid,
        "orphan_ref_red_ok": red(lambda: _a(st.tree_get(st.root, "a.txt") == orphan_oid)),
        "blob_files": blob_files(st),
        "recovery": "old root valid; orphan blob has no reference -> mark/sweep GC",
    }
    st.close()

    # ---- scenario B: tmp residue from a half-written blob ----
    st = Store(BASE, fsync=False, sync_db=False)
    tmp_path = os.path.join(st.tmp_dir, "crashed_write.tmp")
    with open(tmp_path, "wb") as f:
        f.write(b"half")
    st.close()
    st = Store(BASE, fsync=False, sync_db=False)
    out["B"] = {
        "tmp_residue_exists": os.path.exists(tmp_path),
        "tmp_red_ok": red(lambda: _a(not os.path.exists(tmp_path))),
        "tmp_count": sum(len(fs) for _, _, fs in os.walk(st.tmp_dir)),
        "recovery": "tmp/* is not a blob; delete on startup (safe)",
    }
    st.close()

    # ---- scenario C: nodes + journal written, root not saved ----
    st = fresh()
    st.checkpoint(1, {"c.txt": b"c1"}, journal=True)
    r1 = st.root
    prev_nodes = st.db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    # partial checkpoint: blobs + tree + nodes + journal, but NO root save
    oid = st.write_blob(b"d2")
    r2 = st.tree_put(st.root, "d.txt", oid)
    st.flush_nodes()
    st.append_journal([{"seq": 2, "path": "d.txt", "before_oid": None,
                        "after_oid": oid.hex(), "ts": 0}])
    nodes_after = st.db.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    st.close()
    st = Store(BASE, fsync=False, sync_db=False)
    out["C"] = {
        "persisted_root_is_r1": st.root == r1,
        "root_red_ok": red(lambda: _a(st.root == r2)),
        "r2_not_persisted": st.root != r2,
        "d_not_in_tree": st.tree_get(st.root, "d.txt") is None,
        "d_in_tree_red_ok": red(lambda: _a(st.tree_get(st.root, "d.txt") is not None)),
        "nodes_before": prev_nodes,
        "nodes_after": nodes_after,
        "orphan_nodes": nodes_after - prev_nodes,
        "journal_has_uncommitted_seq2": "d.txt" in open(st.journal_path, encoding="utf-8").read(),
        "recovery": "root is the commit point; ignore/truncate journal seq > last root; "
                    "unreachable nodes GC",
    }
    st.close()

    # ---- scenario D: half-written root tmp ----
    st = Store(BASE, fsync=False, sync_db=False)
    r1 = st.root
    with open(st.root_path + ".tmp", "wb") as f:
        f.write(b"\x00" * 32)  # simulate crash before replace
    st.close()
    st = Store(BASE, fsync=False, sync_db=False)
    out["D"] = {
        "root_still_r1": st.root == r1,
        "root_red_ok": red(lambda: _a(st.root != r1)),
        "root_tmp_residue": os.path.exists(st.root_path + ".tmp"),
        "recovery": "os.replace is atomic; stale ROOT.tmp is deleted on startup",
    }
    st.close()

    with open(os.path.join(HERE, "crash_sim.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    shutil.rmtree(BASE, ignore_errors=True)


if __name__ == "__main__":
    main()
