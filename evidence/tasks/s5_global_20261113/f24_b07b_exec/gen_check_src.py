# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: S-src source assertion reviewer (read-only).

Usage: gen_check_src.py <item-id>
Rule (leaf brief): file:line assertion; **line drift => BLOCKED(src_drift)**, never edit product code.
If the window no longer holds the asserted construct, the check is BLOCKED and the
actual location of the construct (if any) is recorded for the parent.
"""
import json
import os
import re
import sys

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")


EV_OVERRIDE = os.environ.get("F24_EV_OVERRIDE")  # red-first tampering root


def P(rel):
    if EV_OVERRIDE:
        return os.path.join(EV_OVERRIDE, *rel.split("/"))
    return os.path.join(ROOT, *rel.split("/"))


def lines(rel):
    with open(P(rel), "r", encoding="utf-8", errors="replace") as f:
        return f.read().split("\n")


def win(L, a, b):
    return "\n".join(L[a - 1:min(b, len(L))])


def find_all(L, pattern):
    rx = re.compile(pattern)
    return [i + 1 for i, s in enumerate(L) if rx.search(s)]


def run(cid, rel, window, must, probes):
    if not os.path.exists(P(rel)):
        return {"status": "BLOCKED", "reason": "evidence_missing:" + rel, "checks": []}
    L = lines(rel)
    w = win(L, *window)
    checks = []
    for name, pat in must:
        hit = re.search(pat, w) is not None
        checks.append({"ok": hit, "detail": "window %d-%d contains %s (%s)" % (window[0], window[1], name, pat)})
    located = {}
    for name, pat in probes:
        located[name] = find_all(L, pat)
    drift = not all(c["ok"] for c in checks)
    if drift:
        status = "BLOCKED"
        reason = "src_drift: window %d-%d no longer holds criterion anchors; located=%s" % (
            window[0], window[1], json.dumps(located, ensure_ascii=False))
    else:
        status = "PASS"
        reason = "window %d-%d holds criterion anchors" % window
    return {"status": status, "reason": reason, "window": window,
            "window_text_head": w[:400], "checks": checks, "located": located}


def check_OB_31():
    return run(
        "OB-31",
        "modules/模块8_IDE协同面/src/IdeFileTree.tsx",
        (62, 76),
        [("strict-prefix match", r"startsWith"), ("path normalisation", r"replace\(/")],
        [("startsWith", r"startsWith"), ("backslash-normalise", r"replace\(/\\\\/g"),
         ("ancestorChain", r"ideTreeAncestorChain"), ("drive-letter-case", r"toLowerCase\(\)"),
         ("toPosix", r"toPosix")],
    )


def check_OB_32():
    return run(
        "OB-32",
        "cherry-studio-v1.9/src/renderer/src/pages/agents/components/u6/U6AdjudicationCenter.tsx",
        (300, 339),
        [("global selector", r"useAppSelector|selector"), ("session dimension", r"sessionId")],
        [("useAppSelector", r"useAppSelector"), ("sessionId-prop", r"sessionId"),
         ("per-session-level-store", r"centerLevelBySessionId")],
    )


def check_OB_33():
    return run(
        "OB-33",
        "cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts",
        (207, 238),
        [("tool enum", r"enum|submission_type|advisory"), ("three-family list", r"Homura|GN-004|Geass")],
        [("GOVERNANCE_AGENT_NAMES", r"GOVERNANCE_AGENT_NAMES"), ("advisory", r"advisory"),
         ("skip_human_review", r"skip_human_review"), ("enum", r"enum\b")],
    )


CHECKS = {"OB-31": check_OB_31, "OB-32": check_OB_32, "OB-33": check_OB_33}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print("usage: gen_check_src.py <%s>" % "|".join(sorted(CHECKS)))
        return 2
    cid = sys.argv[1]
    res = CHECKS[cid]()
    out = {"id": cid, "subtype": "S-src", "status": res["status"], "reason": res["reason"],
           "window": res.get("window"), "checks": res["checks"], "located": res.get("located", {})}
    os.makedirs(os.path.join(EXEC_ROOT, "exec_logs"), exist_ok=True)
    with open(os.path.join(EXEC_ROOT, "exec_logs", "src_" + cid.replace("-", "_") + ".json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("CHECK_RESULT " + json.dumps(out, ensure_ascii=False))
    return 0 if res["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
