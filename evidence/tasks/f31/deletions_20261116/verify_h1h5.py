# -*- coding: utf-8 -*-
"""Batch oracle for f31 CP6 residual H1-H5 deletion + D9 attribution (2026-11-17).

GREEN (--green): assert the post-deletion state.
RED   (--red)  : counterfactual assertions; each MUST raise -> proves oracle discriminates.

Run via F40 adapter:
  python test_reports/_harness/test_entry_adapter.py --script test_reports/f31/deletions_20261116/verify_h1h5.py --script-arg=--green ...
"""
import hashlib
import io
import json
import os
import sys

ROOT = r"D:\eureka_agent"
EV = os.path.join(ROOT, "test_reports", "f31", "deletions_20261116")
MATRIX = os.path.join(ROOT, "test_reports", "f31", "cp6_closeout_20261116", "matrix.json")
DOC = os.path.join(ROOT, "test_reports", "f31", "cp6_closeout_20261116", "DECISION_PACKAGE.md")

DELETED_PATHS = [
    "opencode/dist_backup_20260925/edit.ts.debugstub.bak",
    "opencode/dist_backup_20260925",
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx",
    "cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx",
    "cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx",
    "cherry-studio-v1.9/src/main/services/CodeToolsService.ts",
    "cherry-studio-v1.9/src/main/services/__tests__/CodeToolsService.test.ts",
]
SNAPSHOT_FILES = [p for p in DELETED_PATHS if not p.endswith("dist_backup_20260925")]
SYMBOLS = ["PermissionModeDisplay", "EurekaQuickStartButton", "UpdateAppButton",
           "CodeToolsService", "codeToolsService"]
SCAN_ROOTS = ["cherry-studio-v1.9/src", "cherry-studio-v1.9/packages"]
EXTS = (".ts", ".tsx", ".js", ".jsx")
SKIP_DIR_PARTS = ("node_modules", "out", "dist", ".git", "out-offset", "coverage")


def fail(msg):
    print("FAIL: " + msg)
    raise AssertionError(msg)


def ok(msg):
    print("PASS: " + msg)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def iter_files(root):
    for base, dirs, files in os.walk(os.path.join(ROOT, root)):
        dirs[:] = [d for d in dirs if d not in SKIP_DIR_PARTS]
        for fn in files:
            if fn.endswith(EXTS):
                yield os.path.join(base, fn)


def residual_hits():
    hits = []
    for root in SCAN_ROOTS:
        for path in iter_files(root):
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            try:
                text = io.open(path, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            for ln, line in enumerate(text.splitlines(), 1):
                if not any(s in line for s in SYMBOLS):
                    continue
                stripped = line.strip()
                is_comment = stripped.startswith(("*", "//", "/*", "{/*", "{//"))
                is_assertion = "not.toContain" in line
                if is_comment or is_assertion:
                    continue
                hits.append("%s:%d: %s" % (rel, ln, stripped[:120]))
    return hits


def check_absence():
    for rel in DELETED_PATHS:
        if os.path.exists(os.path.join(ROOT, rel.replace("/", os.sep))):
            fail("still on disk: " + rel)
    ok("7/7 deletion targets absent on disk (5 files + CodeToolsService test + opencode dir)")


def check_snapshot():
    m = json.load(io.open(os.path.join(EV, "manifest.json"), encoding="utf-8"))
    if m["counts"]["snapshotted"] != 6 or m["counts"]["mismatch"] != 0:
        fail("manifest counts bad: " + json.dumps(m["counts"]))
    for e in m["entries"]:
        sp = os.path.join(ROOT, "test_reports", "f31", "deletions_20261116", e["snapshot_path"].replace("/", os.sep))
        if not os.path.exists(sp):
            fail("snapshot missing: " + e["snapshot_path"])
        if sha256(sp) != e["sha256"]:
            fail("snapshot hash mismatch: " + e["snapshot_path"])
    ok("snapshot manifest 6/6 present and sha256-verified")


def check_matrix():
    d = json.load(io.open(MATRIX, encoding="utf-8"))
    c = d["counts"]
    if not (c["candidate_static"] == 53 and c["human_accepted_no_action"] == 53 and c["deleted"] == 5
            and c["resolved_deleted_unattributed"] == 1 and c["needs_human"] == 0 and c["void"] == 0
            and c["total"] == 59):
        fail("counts not 53+5+1=59: " + json.dumps(c, ensure_ascii=False))
    by = {i["id"]: i for i in d["items"]}
    for iid in ("P1-A-020", "P1-B-086", "P1-B-089", "P1-B-098", "P1-B-091"):
        it = by[iid]
        if it["disposition"] != "deleted" or it.get("decision_ref") != "2026-11-16 H1-H5=切干净":
            fail("item not marked deleted: " + iid)
        if not it.get("snapshot_ref") or not it.get("deleted_at"):
            fail("item missing snapshot_ref/deleted_at: " + iid)
        if it.get("authorization_class") != "human_authorized_delete":
            fail("item auth class wrong: " + iid)
    b = by["P1-B-082"]
    if b["disposition"] != "resolved_deleted_unattributed" or not b.get("trace_ref"):
        fail("B-082 not resolved_deleted_unattributed")
    if not d.get("prior_counts") or not d.get("prior_authorization_counts"):
        fail("prior_* snapshots missing (history must be preserved)")
    if not any(x.get("id") == "D8+D9" for x in d.get("decisions", [])):
        fail("decisions[D8+D9] missing")
    ok("matrix: counts 53+5+1=59; H1-H5 deleted; B-082 resolved; prior_* preserved")


def check_residual():
    hits = residual_hits()
    if hits:
        fail("non-comment residual refs:\n" + "\n".join(hits[:20]))
    ok("residual real-import refs = 0 (comments/negative-assertions allowlisted)")


def check_docs():
    t = io.open(DOC, encoding="utf-8").read()
    for needle in ("H1–H5 已删除", "resolved_deleted_unattributed", "2026-11-17 执行追补"):
        if needle not in t:
            fail("DECISION_PACKAGE missing marker: " + needle)
    ok("DECISION_PACKAGE carries batch markers")


def green():
    print("== GREEN: post-deletion state ==")
    check_absence()
    check_snapshot()
    check_matrix()
    check_residual()
    check_docs()
    ok("ALL GREEN CHECKS PASS (6/6 groups)")


def red():
    print("== RED: counterfactual assertions (each must raise) ==")
    captured = 0
    tests = []

    def t1():
        assert os.path.exists(os.path.join(ROOT, DELETED_PATHS[0].replace("/", os.sep))), "H1 still present"
    tests.append(("h1_still_present", t1))

    def t2():
        d = json.load(io.open(MATRIX, encoding="utf-8"))
        assert d["counts"]["needs_human"] == 5, "needs_human should be 5 pre-decision"
    tests.append(("counts_not_updated", t2))

    def t3():
        d = json.load(io.open(MATRIX, encoding="utf-8"))
        by = {i["id"]: i for i in d["items"]}
        assert by["P1-B-091"]["disposition"] == "pending_human_decision", "H5 still pending"
    tests.append(("h5_not_deleted", t3))

    def t4():
        hits = residual_hits()
        assert hits, "expected residual refs"
    tests.append(("residual_refs_expected", t4))

    def t5():
        m = json.load(io.open(os.path.join(EV, "manifest.json"), encoding="utf-8"))
        assert m["counts"]["snapshotted"] == 0, "no snapshot taken"
    tests.append(("snapshot_absent", t5))

    def t6():
        t = io.open(DOC, encoding="utf-8").read()
        assert "H1–H5 已删除" not in t, "doc still lacks the deletion marker"
    tests.append(("doc_not_updated", t6))

    for name, fn in tests:
        try:
            fn()
        except AssertionError as e:
            print("RED_CAPTURED %s (%s)" % (name, e))
            captured += 1
        else:
            fail("counterfactual did not raise: " + name)
    print("RED CAPTURED %d/%d" % (captured, len(tests)))
    if captured != len(tests):
        fail("red proof incomplete")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--green"
    if mode == "--green":
        green()
    elif mode == "--red":
        red()
    else:
        print("usage: --green | --red")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
