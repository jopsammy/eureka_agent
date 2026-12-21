"""S5-PARALLEL E4 verifier: human gate sheet + V2 state (read-only).

No network, no subprocess, no unbounded loops.
Outputs: verify.json, manifest.json (into this directory).
Red-first mode: --redfirst proves the checks can fail.
"""
import argparse
import hashlib
import glob
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
HERE = ROOT / "test_reports" / "s5_parallel_20261113" / "human_gates"
SHEET = HERE / "DECISION_SHEET.md"
STALE = HERE / "STALE_CORRECTIONS.md"
UPSTREAM = ROOT / "test_reports" / "s5_global_20261113" / "human_gates"
V2DIR = ROOT / "test_reports" / "s5_parallel_20261113" / "v2_state"
V2STATE = V2DIR / "v2_state.json"
PREV = ROOT / "test_reports" / "s5_global_20261113" / "v2" / "pre_validate.json"
CAND = ROOT / "modules" / "\u6a21\u5757i_EurekaProkaryon" / "compat" / "proposed_schemas" / "prokaryon"
PUBLIC_TARGET = ROOT / "public" / "schema" / "prokaryon"

ITEM_RE = re.compile(r"^##\s+([A-Z]+\d*-D\d+)\s+·\s*(.+?)\s*$")
OPT_RE = re.compile(r"^\s{2,}-\s+\*\*([A-D])\*\*")
EVID_RE = re.compile(r"^- 证据：(.+)$")
TOKEN_RE = re.compile(r"`([^`]+)`")
UP_ITEM_RE = re.compile(r"^###\s+([A-Z]+\d*-D\d+)\s+·")
UP_OPT_RE = re.compile(r"^\|\s*\*{0,2}([A-D])(?:\*\*|（|\s*\||\s|$)")

BRANCH_ORDER = ["F36", "F29", "F38", "F39", "URSL"]
UP_FILES = {
    "F36": "f36.md",
    "F29": "f29.md",
    "F38": "f38_v1_550k.md",
    "F39": "f39.md",
    "URSL": "ursl.md",
}


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] == b"\xff\xfe" or raw[:2] == b"\xfe\xff":
        return raw.decode("utf-16")
    if raw[:3] == b"\xef\xbb\xbf":
        return raw.decode("utf-8-sig")
    return raw.decode("utf-8")


def parse_sheet(text: str):
    items = []
    cur = None
    for line in text.splitlines():
        m = ITEM_RE.match(line)
        if m:
            cur = {"id": m.group(1), "title": m.group(2), "options": [], "evidence": []}
            items.append(cur)
            continue
        if cur is None:
            continue
        om = OPT_RE.match(line)
        if om:
            cur["options"].append(om.group(1))
            continue
        em = EVID_RE.match(line)
        if em:
            cur["evidence"] = TOKEN_RE.findall(em.group(1))
    return items


def path_ok(token: str):
    token = token.strip()
    if not token:
        return False, "empty"
    if any(ch in token for ch in "*?["):
        hits = glob.glob(str(ROOT / token), recursive=True)
        return (len(hits) > 0), ("glob_hits=%d" % len(hits))
    p = ROOT / token
    return p.exists(), ("exists" if p.exists() else "missing")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def parse_upstream():
    out = {}
    for br, name in UP_FILES.items():
        p = UPSTREAM / name
        if not p.exists():
            out[br] = {"file": name, "exists": False, "items": 0, "options": 0}
            continue
        text = read_text(p)
        cur = None
        n_items = 0
        n_opts = 0
        for line in text.splitlines():
            im = UP_ITEM_RE.match(line)
            if im:
                cur = im.group(1)
                n_items += 1
                continue
            if cur and UP_OPT_RE.match(line):
                n_opts += 1
        out[br] = {"file": name, "exists": True, "items": n_items, "options": n_opts}
    return out


def count_stale():
    if not STALE.exists():
        return 0
    return len(re.findall(r"^##\s+SC-\d+", read_text(STALE), flags=re.M))


def v2_check():
    res = {"ok": True, "problems": [], "files": {}}
    if not CAND.exists():
        res["ok"] = False
        res["problems"].append("candidate_dir_missing")
        return res
    pre = json.loads(read_text(PREV))
    pre_prop = pre.get("proposed", {})
    for p in sorted(CAND.iterdir()):
        if not p.is_file():
            continue
        h = sha256(p)
        entry = {"bytes": p.stat().st_size, "sha256": h, "upstream_sha256": None, "match": False}
        if p.name in pre_prop:
            entry["upstream_sha256"] = pre_prop[p.name].get("sha256")
            entry["match"] = entry["upstream_sha256"] == h
        else:
            res["problems"].append("candidate_missing_in_upstream:" + p.name)
        res["files"][p.name] = entry
    if len(res["files"]) != 5:
        res["problems"].append("candidate_file_count=%d" % len(res["files"]))
    res["public_target_exists"] = PUBLIC_TARGET.exists()
    res["upstream_public_pre_exists"] = bool(pre.get("public_pre", {}).get("prokaryon_dir_exists"))
    if res["public_target_exists"]:
        res["problems"].append("public_target_unexpectedly_exists")
    if res["public_target_exists"] != res["upstream_public_pre_exists"]:
        res["problems"].append("public_pre_mismatch")
    if V2STATE.exists():
        st = json.loads(read_text(V2STATE))
        ids = [i.get("id") for i in st.get("items", [])]
        res["v2_state_ids"] = ids
        res["v2_state_count"] = len(ids)
        res["v2_statuses"] = [i.get("query", {}).get("status") for i in st.get("items", [])]
        if len(ids) != 5:
            res["problems"].append("v2_state_count=%d" % len(ids))
        for i in st.get("items", []):
            fn = i.get("target", "").split("/")[-1]
            if fn in res["files"] and i.get("candidate_sha256") != res["files"][fn]["sha256"]:
                res["problems"].append("v2_state_sha_mismatch:" + fn)
    else:
        res["problems"].append("v2_state.json_missing")
    res["ok"] = len(res["problems"]) == 0
    return res


def redfirst():
    checks = []
    text = read_text(SHEET)
    items = parse_sheet(text)

    # R1: wrong expected item total must be detected by assertion
    try:
        assert len(items) == 43, "expected 43 (counterfactual)"
        checks.append(("R1", "FAIL", "no_assertion_error"))
    except AssertionError:
        checks.append(("R1", "PASS", "assertion_error_as_expected"))

    # R2: nonexistent evidence token must be reported missing
    ok, why = path_ok("test_reports/__definitely_missing__/nope.json")
    checks.append(("R2", "PASS" if not ok else "FAIL", why))

    # R3: option bound check must flag an injected 5-option item
    fake = {"id": "FAKE-D1", "options": list("ABCDE")}
    bad = [x["id"] for x in items + [fake] if not (2 <= len(x["options"]) <= 4)]
    checks.append(("R3", "PASS" if "FAKE-D1" in bad else "FAIL", "flagged=%s" % bad))

    # R4: upstream total mismatch must be detected
    up = parse_upstream()
    up_opts = sum(v["options"] for v in up.values())
    checks.append(("R4", "PASS" if up_opts != 128 else "FAIL", "upstream_options=%d" % up_opts))

    all_pass = all(c[1] == "PASS" for c in checks)
    print("REDFIRST", "PASS" if all_pass else "FAIL", "%d/%d" % (sum(1 for c in checks if c[1] == "PASS"), len(checks)))
    for c in checks:
        print(json.dumps({"case": c[0], "result": c[1], "detail": c[2]}, ensure_ascii=False))
    return 0 if all_pass else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redfirst", action="store_true")
    args = ap.parse_args()
    if args.redfirst:
        return redfirst()

    items = parse_sheet(read_text(SHEET))
    by_branch = {b: {"items": [], "options": 0, "evidence_refs": 0, "evidence_unique": 0} for b in BRANCH_ORDER}
    evidence_missing = []
    option_violations = []
    all_evidence = set()

    for it in items:
        br = it["id"].split("-D")[0]
        if br not in by_branch:
            by_branch[br] = {"items": [], "options": 0, "evidence_refs": 0, "evidence_unique": 0}
        by_branch[br]["items"].append(it["id"])
        by_branch[br]["options"] += len(it["options"])
        by_branch[br]["evidence_refs"] += len(it["evidence"])
        if not (2 <= len(it["options"]) <= 4):
            option_violations.append({"id": it["id"], "options": len(it["options"])})
        if len(it["evidence"]) == 0:
            evidence_missing.append({"id": it["id"], "path": "<none>"})
        for tok in it["evidence"]:
            all_evidence.add(tok)
            ok, why = path_ok(tok)
            if not ok:
                evidence_missing.append({"id": it["id"], "path": tok, "why": why})

    for br in by_branch:
        uniq = set()
        for it in items:
            if it["id"].split("-D")[0] == br:
                uniq.update(it["evidence"])
        by_branch[br]["evidence_unique"] = len(uniq)

    up = parse_upstream()
    up_total_items = sum(v["items"] for v in up.values())
    up_total_opts = sum(v["options"] for v in up.values())

    upstream_xcheck = {}
    mismatches = []
    for br in BRANCH_ORDER:
        mine = {"items": len(by_branch[br]["items"]), "options": by_branch[br]["options"]}
        theirs = {"items": up[br]["items"], "options": up[br]["options"]}
        same = mine == theirs
        upstream_xcheck[br] = {"sheet": mine, "upstream": theirs, "match": same}
        if not same:
            mismatches.append({"branch": br, "sheet": mine, "upstream": theirs})

    v2 = v2_check()
    stale_count = count_stale()
    total_items = len(items)
    total_opts = sum(len(i["options"]) for i in items)

    checks = {
        "items_eq_44": total_items == 44,
        "options_eq_129": total_opts == 129,
        "option_bounds_2_4": len(option_violations) == 0,
        "evidence_all_exist": len(evidence_missing) == 0,
        "upstream_counts_match": len(mismatches) == 0 and up_total_items == 44 and up_total_opts == 129,
        "v2_ok": bool(v2.get("ok")),
        "stale_corrections_present": stale_count >= 4,
    }
    status = "PASS" if all(checks.values()) else "FAIL"

    verify = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "role": "E4 (general) leaf",
        "sheet": str(SHEET.relative_to(ROOT)).replace("\\", "/"),
        "counts": {
            "items": total_items,
            "options": total_opts,
            "per_branch": {br: {"items": len(by_branch[br]["items"]), "options": by_branch[br]["options"]} for br in BRANCH_ORDER},
            "evidence_refs": sum(len(i["evidence"]) for i in items),
            "evidence_unique": len(all_evidence),
            "evidence_missing": evidence_missing,
        },
        "option_bounds": {"min": 2, "max": 4, "violations": option_violations},
        "upstream_crosscheck": {
            "files": up,
            "per_branch": upstream_xcheck,
            "mismatches": mismatches,
            "upstream_totals": {"items": up_total_items, "options": up_total_opts},
        },
        "stale_corrections": {"file": str(STALE.relative_to(ROOT)).replace("\\", "/"), "count": stale_count},
        "v2": v2,
        "checks": checks,
        "status": status,
        "not_claimed": [
            "not an adjudication",
            "no branch closure claimed",
            "no public write",
            "no window opened",
        ],
    }

    manifest = {
        "artifact": "S5-PARALLEL E4 human gate manifest (refreshed)",
        "generated_at": verify["generated_at"],
        "role": "E4 leaf (general)",
        "write_surface": "test_reports/s5_parallel_20261113/human_gates/**",
        "nature": "materials only; no adjudication; no closure claim",
        "totals": {
            "pending_items": total_items,
            "options": total_opts,
            "evidence_refs": verify["counts"]["evidence_refs"],
            "evidence_unique": verify["counts"]["evidence_unique"],
            "evidence_missing": len(evidence_missing),
            "stale_corrections": stale_count,
        },
        "branches": {
            br: {
                "items": len(by_branch[br]["items"]),
                "options": by_branch[br]["options"],
                "evidence_refs": by_branch[br]["evidence_refs"],
                "evidence_unique": by_branch[br]["evidence_unique"],
                "upstream_match": upstream_xcheck[br]["match"],
            }
            for br in BRANCH_ORDER
        },
        "upstream": {
            "path": "test_reports/s5_global_20261113/human_gates/**",
            "declared_items": 44,
            "declared_options": 129,
            "recomputed_match": len(mismatches) == 0,
        },
        "v2_state": {
            "file": "v2_state/v2_state.json",
            "count": v2.get("v2_state_count"),
            "statuses": v2.get("v2_statuses"),
            "public_target_exists": v2.get("public_target_exists"),
            "candidate_sha_match_all": all(f.get("match") for f in v2.get("files", {}).values()),
        },
        "items": [
            {
                "id": it["id"],
                "branch": it["id"].split("-D")[0],
                "options": it["options"],
                "option_count": len(it["options"]),
                "evidence_paths": it["evidence"],
                "evidence_all_exist": all(path_ok(t)[0] for t in it["evidence"]),
            }
            for it in items
        ],
        "cannot_open_now": [
            "f36 shared-kernel stop window",
            "f38 550k execution",
            "f29 WP8 live (channel B)",
            "f39 WP3/WP4/WP5 cherry writes / f34 interleaved sections",
            "URSL public PATCH / P2c-P5 live",
            "shared kernel 4096 / bridge 8770 / Cherry 23333 restart-stop-replace",
        ],
        "verify": "verify.json",
        "not_claimed": verify["not_claimed"],
    }

    (HERE / "verify.json").write_text(json.dumps(verify, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": status,
        "items": total_items,
        "options": total_opts,
        "evidence_refs": manifest["totals"]["evidence_refs"],
        "evidence_missing": len(evidence_missing),
        "stale": stale_count,
        "upstream_match": len(mismatches) == 0,
        "v2_ok": v2.get("ok"),
        "checks": checks,
    }, ensure_ascii=False))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
