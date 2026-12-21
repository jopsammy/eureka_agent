import copy
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RES59 = os.path.join(ROOT, "test_reports", "f31", "cp6_residual_20261112", "res59.json")
CANDIDATES = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f31_cp6_static_candidates", "candidates.json")
DISPOSITION = os.path.join(ROOT, "test_reports", "s5_parallel_20261113", "f31_closeout", "disposition.json")
BRIEF = os.path.join(ROOT, ".trae", "specs", "f31-architecture-audit", "ledger", "f31_rem_brief.md")
MATRIX = os.path.join(HERE, "matrix.json")
SNAP0 = os.path.join(HERE, "snapshot_t0.json")
SNAP1 = os.path.join(HERE, "snapshot_t1.json")
PACKAGE = os.path.join(HERE, "DECISION_PACKAGE.md")
NOWRITE = os.path.join(HERE, "no_write_verify.json")
DEADLINE_S = 120.0
T0 = time.monotonic()


def guard():
    if time.monotonic() - T0 > DEADLINE_S:
        raise SystemExit(3)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_fingerprint(p):
    rows = []
    files = 0
    total = 0
    for dp, dn, fn in os.walk(p):
        dn.sort()
        for name in sorted(fn):
            fp = os.path.join(dp, name)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            rows.append("%s|%d|%d" % (os.path.relpath(fp, p).replace("\\", "/"), st.st_size, st.st_mtime_ns))
            files += 1
            total += st.st_size
    return {"files": files, "bytes": total, "fingerprint": hashlib.sha1("\n".join(rows).encode("utf-8")).hexdigest()}


def snapshot(res59, ids):
    snap = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "root": ROOT, "items": {}}
    for it in res59["items"]:
        if it["id"] not in ids:
            continue
        guard()
        p = it["path"]
        entry = {"path": os.path.relpath(p, ROOT).replace("\\", "/"), "kind": it["kind"]}
        if not os.path.exists(p):
            entry["present"] = False
            snap["items"][it["id"]] = entry
            continue
        entry["present"] = True
        st = os.stat(p)
        entry["mtime_ns"] = st.st_mtime_ns
        if it["kind"] == "dir":
            entry["recursive"] = dir_fingerprint(p)
        else:
            entry["size"] = st.st_size
            entry["sha256"] = sha256_file(p)
        snap["items"][it["id"]] = entry
    git = {}
    for name, cwd in (("root", ROOT), ("opencode", os.path.join(ROOT, "opencode"))):
        try:
            r = subprocess.run(["git", "--no-optional-locks", "-C", cwd, "status", "--porcelain"],
                               capture_output=True, timeout=20)
            lines = r.stdout.decode("utf-8", "replace").splitlines()
            git[name] = {"status_sha1": hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest(),
                         "status_lines": len(lines), "returncode": r.returncode}
        except Exception as exc:
            git[name] = {"error": type(exc).__name__}
    snap["git"] = git
    return snap


def diff_snapshots(s0, s1):
    changed = []
    ids = sorted(set(s0["items"]) | set(s1["items"]))
    for rid in ids:
        a = s0["items"].get(rid)
        b = s1["items"].get(rid)
        if a != b:
            changed.append({"id": rid, "t0": a, "t1": b})
    git_same = s0.get("git", {}).get("opencode") == s1.get("git", {}).get("opencode") and \
        s0.get("git", {}).get("root") == s1.get("git", {}).get("root")
    return changed, git_same


def parse_brief_counts():
    sec = {"3.1": 0, "3.2": 0, "3.3": 0}
    cur = None
    for line in open(BRIEF, encoding="utf-8"):
        if line.startswith("### 3.1"):
            cur = "3.1"
        elif line.startswith("### 3.2"):
            cur = "3.2"
        elif line.startswith("### 3.3"):
            cur = "3.3"
        elif line.startswith("## "):
            cur = None
        if cur and line.startswith("|"):
            cells = line.split("|")
            if len(cells) > 1:
                first = cells[1].strip().strip("*").strip()
                if first.startswith("P1-"):
                    sec[cur] += 1
    return sec


def load():
    matrix = json.load(open(MATRIX, encoding="utf-8"))
    res59 = json.load(open(RES59, encoding="utf-8"))
    candidates = json.load(open(CANDIDATES, encoding="utf-8"))
    disposition = json.load(open(DISPOSITION, encoding="utf-8"))
    return matrix, res59, candidates, disposition


def check_structure(matrix, res59, candidates, disposition):
    items = matrix["items"]
    ids = [e["id"] for e in items]
    assert len(items) == 59, "matrix item count != 59: %d" % len(items)
    assert len(set(ids)) == len(ids), "duplicate ids in matrix"
    counts = matrix["counts"]
    assert counts.get("candidate_static") == 53, counts
    assert counts.get("needs_human") == 5, counts
    assert counts.get("void") == 1, counts
    static_ids = {e["id"] for e in items if e["class"] == "candidate_static"}
    human_ids = {e["id"] for e in items if e["class"] == "needs_human"}
    void_ids = {e["id"] for e in items if e["class"] == "void"}
    r_static = {i["id"] for i in res59["items"] if i["category"] == "static"}
    r_human = {i["id"] for i in res59["items"] if i["category"] == "human"}
    r_void = {i["id"] for i in res59["items"] if i["category"] == "void"}
    assert static_ids == r_static, "static id set mismatch vs res59: %s" % (static_ids ^ r_static)
    assert human_ids == r_human, "human id set mismatch: %s" % (human_ids ^ r_human)
    assert void_ids == r_void, "void id set mismatch: %s" % (void_ids ^ r_void)
    assert len(r_static) == 53 and len(r_human) == 5 and len(r_void) == 1
    assert res59["remaining_ledger"] == 59
    c_ids = {i["id"] for i in candidates["items"]}
    d_ids = {i["id"] for i in disposition["items"]}
    assert c_ids == static_ids, "candidates.json ids != matrix static: %s" % (c_ids ^ static_ids)
    assert d_ids == static_ids, "disposition.json ids != matrix static: %s" % (d_ids ^ static_ids)
    assert len(candidates["items"]) == 53 and len(disposition["items"]) == 53


def check_static_surface(matrix):
    st = [e for e in matrix["items"] if e["class"] == "candidate_static"]
    bad = []
    for e in st:
        if not e["repo_path"].startswith("opencode/"):
            bad.append((e["id"], e["repo_path"]))
        if e["disposition"] != "human_accepted_no_action":
            bad.append((e["id"], e["disposition"]))
        if e["authorization_class"] != "permanently_forbidden":
            bad.append((e["id"], e["authorization_class"]))
        if not e.get("evidence"):
            bad.append((e["id"], "evidence"))
        if e.get("prior_disposition") != "register_no_action":
            bad.append((e["id"], "prior_disposition", e.get("prior_disposition")))
    assert not bad, "static items violating opencode/human_accepted_no_action: %s" % bad[:5]


def check_d7(matrix):
    st = [e for e in matrix["items"] if e["class"] == "candidate_static"]
    assert len(st) == 53, len(st)
    bad = []
    for e in st:
        if e.get("disposition") != "human_accepted_no_action":
            bad.append((e["id"], "disposition", e.get("disposition")))
        if e.get("decided_by") != "human":
            bad.append((e["id"], "decided_by", e.get("decided_by")))
        if e.get("decision_ref") != "2026-11-16 D7=A":
            bad.append((e["id"], "decision_ref", e.get("decision_ref")))
    assert not bad, "D7 assertion failed: %s" % bad[:5]
    assert matrix["counts"].get("human_accepted_no_action") == 53, matrix["counts"]
    assert matrix["counts"].get("candidate_static") == 53
    assert matrix["counts"].get("needs_human") == 5
    assert matrix["counts"].get("void") == 1
    decisions = {d["id"]: d for d in matrix.get("decisions", [])}
    assert decisions.get("D7", {}).get("decision") == "A", decisions.get("D7")
    assert decisions["D7"].get("decided_by") == "human"
    assert "D8" in decisions["D7"].get("not_decided", []) and "D9" in decisions["D7"].get("not_decided", [])
    removed = [e["id"] for e in matrix["items"] if e.get("disposition") in ("deleted", "removed", "closed")]
    assert not removed, "deletion/closure disposition found (must not execute deletion): %s" % removed[:5]


def check_addressable(matrix):
    missing = []
    for e in matrix["items"]:
        p = os.path.join(ROOT, e["repo_path"])
        present = os.path.exists(p)
        if present != bool(e["on_disk"]):
            missing.append({"id": e["id"], "path": e["repo_path"], "expected": e["on_disk"], "actual": present})
    assert not missing, "on_disk drift: %s" % missing[:5]


def check_human_options(matrix):
    human = [e for e in matrix["items"] if e["class"] == "needs_human"]
    assert len(human) == 5
    bad = []
    for e in human:
        n = len(e["options"])
        if not (2 <= n <= 4):
            bad.append((e["id"], "options", n))
        if not e.get("impact"):
            bad.append((e["id"], "impact", ""))
        if not e.get("fallback"):
            bad.append((e["id"], "fallback", ""))
        for o in e["options"]:
            if not o.get("label") or not o.get("impact") or not o.get("preconditions"):
                bad.append((e["id"], "option-fields", o.get("key")))
    assert not bad, "human option defects: %s" % bad[:5]
    by = {e["id"]: len(e["options"]) for e in human}
    assert by["P1-B-091"] == 4 and by["P1-A-020"] == 2 and by["P1-B-086"] == 2 \
        and by["P1-B-089"] == 2 and by["P1-B-098"] == 2, by


def check_void(matrix):
    v = [e for e in matrix["items"] if e["class"] == "void"]
    assert len(v) == 1 and v[0]["id"] == "P1-B-082"
    assert v[0]["disposition"] == "pending_attribution"
    assert 2 <= len(v[0]["options"]) <= 4
    assert v[0]["on_disk"] is False


def check_authorization(matrix):
    auth = matrix["authorization_counts"]
    assert auth.get("permanently_forbidden") == 55, auth
    assert auth.get("needs_per_file_auth") == 3, auth
    assert auth.get("no_action_void") == 1, auth
    assert auth.get("actionable_now", 0) == 0, auth
    assert sum(auth.values()) == 59


def check_three_source(matrix):
    sec = parse_brief_counts()
    assert sec["3.1"] == 43 and sec["3.2"] == 11 and sec["3.3"] == 5, sec
    assert sec["3.1"] + sec["3.2"] + sec["3.3"] == 59, sec
    assert sec["3.1"] + sec["3.2"] == 54
    assert matrix["counts"]["candidate_static"] + matrix["counts"]["needs_human"] + \
        matrix["counts"]["void"] == 59


def check_no_write(res59, matrix):
    s0 = json.load(open(SNAP0, encoding="utf-8"))
    ids = {e["id"] for e in matrix["items"] if e["class"] == "candidate_static"}
    s1 = snapshot(res59, ids)
    changed, git_same = diff_snapshots(s0, s1)
    with open(SNAP1, "w", encoding="utf-8") as f:
        json.dump(s1, f, ensure_ascii=False, indent=1)
    verdict = {
        "schema_version": "1.0.0",
        "kind": "f31_cp6_closeout_no_write_verify",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "scope": "53 candidate_static 对象（opencode/**）",
        "t0": "snapshot_t0.json",
        "t1": "snapshot_t1.json",
        "objects": len(ids),
        "changed": changed,
        "git": {"t0": s0.get("git"), "t1": s1.get("git"), "same": git_same},
        "batch2_live": {"executed": False, "state": "未执行（待 CP6 live 门）"},
        "opencode_write_ops": 0 if not changed else len(changed),
        "conclusion": "PASS" if (not changed and git_same) else "FAIL",
        "note": "文件对象比 sha256+size+mtime；目录对象比递归 (relpath|size|mtime) 指纹；git status 摘要比对 root + opencode。",
    }
    with open(NOWRITE, "w", encoding="utf-8") as f:
        json.dump(verdict, f, ensure_ascii=False, indent=1)
    assert not changed, "opencode objects changed during batch: %s" % [c["id"] for c in changed][:5]
    assert git_same, "git status digest changed during batch"
    return verdict


def check_package():
    assert os.path.exists(PACKAGE), "DECISION_PACKAGE.md missing"
    lines = open(PACKAGE, encoding="utf-8").read().splitlines()
    assert len(lines) <= 250, "DECISION_PACKAGE.md lines = %d > 250" % len(lines)
    text = "\n".join(lines)
    for needle in ["## 一、结论首发", "## 二、53 项登记包", "## 三、5 项人类选择题",
                   "## 四、`P1-B-082` void 归因", "## 五、授权矩阵", "## 六、无写入取证",
                   "## 七、batch2 live 冒烟", "## 八、未闭合与三值", "## 九、证据与复算"]:
        assert needle in text, "missing section: %s" % needle
    assert "59 = 53 + 5 + 1" in text
    assert "未执行" in text
    assert "53 项已聚合接受" in text
    assert "不构成删除授权" in text
    assert "CP6 未闭合" in text
    assert "D7=A" in text
    return len(lines)


def green():
    matrix, res59, candidates, disposition = load()
    checks = []
    check_structure(matrix, res59, candidates, disposition)
    print("CHECK 1 59=53+5+1 且 matrix/res59/candidates/disposition ID 集一致 ... PASS")
    checks.append("structure")
    check_static_surface(matrix)
    print("CHECK 2 53/53 位于 opencode/** 且 human_accepted_no_action（保留 register_no_action 前置） ... PASS")
    checks.append("static_surface")
    check_d7(matrix)
    print("CHECK 2b D7=A：53/53 human_accepted_no_action + decided_by=human + decision_ref 一致，且无删除处置 ... PASS")
    checks.append("d7")
    check_addressable(matrix)
    print("CHECK 3 59 项 on_disk 与现盘一致（可寻址） ... PASS")
    checks.append("addressable")
    check_human_options(matrix)
    print("CHECK 4 5 项 needs_human 各 2-4 选项 + impact + fallback ... PASS")
    checks.append("human_options")
    check_void(matrix)
    print("CHECK 5 void 1 项（B-082）3 选项 + pending_attribution ... PASS")
    checks.append("void")
    check_authorization(matrix)
    print("CHECK 6 授权矩阵 55 永久禁触 / 3 逐文件授权 / 1 void / 0 可立即执行 ... PASS")
    checks.append("authorization")
    check_three_source(matrix)
    print("CHECK 7 计数三源一致（res59 59 / brief 43+11+5 / matrix 53+5+1） ... PASS")
    checks.append("three_source")
    verdict = check_no_write(res59, matrix)
    print("CHECK 8 53 对象 mtime/指纹 + git 摘要 T0->T1 无变化 ... PASS (%d objects)" % verdict["objects"])
    checks.append("no_write")
    n = check_package()
    print("CHECK 9 DECISION_PACKAGE.md 结构齐 + %d 行 <= 250 ... PASS" % n)
    checks.append("package")
    print(json.dumps({"green_checks": len(checks), "checks": checks,
                      "no_write": verdict["conclusion"],
                      "matrix_counts": matrix["counts"],
                      "authorization_counts": matrix["authorization_counts"],
                      "wall_s": round(time.monotonic() - T0, 3)}, ensure_ascii=False))


def red():
    matrix, res59, candidates, disposition = load()
    captured = []

    def expect_fail(name, fn):
        try:
            fn()
        except AssertionError:
            captured.append(name)
            print("RED_CAPTURED %s" % name)
            return
        raise AssertionError("RED case not captured (judge is vacuous): %s" % name)

    m1 = copy.deepcopy(matrix)
    m1["counts"]["candidate_static"] = 54
    expect_fail("static_count_54", lambda: check_structure(m1, res59, candidates, disposition))

    m2 = copy.deepcopy(matrix)
    for e in m2["items"]:
        if e["id"] == "P1-B-091":
            e["options"] = e["options"][:1]
    expect_fail("human_single_option", lambda: check_human_options(m2))

    m3 = copy.deepcopy(matrix)
    for e in m3["items"]:
        if e["class"] == "candidate_static":
            e["repo_path"] = "cherry-studio-v1.9/" + e["repo_path"]
            break
    expect_fail("static_outside_opencode", lambda: check_static_surface(m3))

    m4 = copy.deepcopy(matrix)
    for e in m4["items"]:
        if e["class"] == "void":
            e["disposition"] = "closed"
    expect_fail("void_marked_closed", lambda: check_void(m4))

    s0 = json.load(open(SNAP0, encoding="utf-8"))
    s1 = copy.deepcopy(s0)
    first = sorted(s1["items"])[0]
    s1["items"][first]["mtime_ns"] = int(s1["items"][first]["mtime_ns"]) + 1
    changed, git_same = diff_snapshots(s0, s1)

    def detector():
        assert not changed, "snapshot detector missed synthetic change"

    expect_fail("snapshot_change_detected", detector)

    m5 = copy.deepcopy(matrix)
    m5["authorization_counts"]["actionable_now"] = 1
    expect_fail("actionable_now_nonzero", lambda: check_authorization(m5))

    m6 = copy.deepcopy(matrix)
    for e in m6["items"]:
        if e["class"] == "candidate_static":
            e["decided_by"] = "proxy"
            break
    expect_fail("d7_decided_by_not_human", lambda: check_d7(m6))

    m7 = copy.deepcopy(matrix)
    for e in m7["items"]:
        if e["class"] == "candidate_static":
            e["decision_ref"] = "2026-11-16 D7=tbd"
            break
    expect_fail("d7_decision_ref_mismatch", lambda: check_d7(m7))

    m8 = copy.deepcopy(matrix)
    for e in m8["items"]:
        if e["class"] == "candidate_static":
            e["disposition"] = "deleted"
            break
    expect_fail("d7_deletion_executed", lambda: check_d7(m8))

    print(json.dumps({"red_cases": len(captured), "captured": captured,
                      "wall_s": round(time.monotonic() - T0, 3)}, ensure_ascii=False))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--green"
    if mode == "--green":
        green()
    elif mode == "--red":
        red()
    else:
        raise SystemExit("usage: verify_decision_package.py --green|--red")
