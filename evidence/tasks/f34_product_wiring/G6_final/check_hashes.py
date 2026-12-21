# -*- coding: utf-8 -*-
import hashlib, os, re, sys

BASE = r"D:\eureka_agent"
SNAP = os.path.join(BASE, "test_reports", "f34_product_wiring", "snapshots")

FILES = [
    r"modules\模块0_核适配层\f34_hang_guard.py",
    r"modules\模块0_核适配层\f34_prokaryon_adapter.py",
    r"modules\模块0_核适配层\f34_eureka_guard.py",
    r"modules\模块0_核适配层\f34_eureka_guard_standalone.py",
    r"modules\模块0_核适配层\guardian_config.py",
    r"modules\模块0_核适配层\time_wall_grant.py",
    r"modules\模块0_核适配层\u0_governance_consumer.py",
    r"modules\模块0_核适配层\test_f34_prokaryon_adapter.py",
    r"modules\模块0_核适配层\test_time_wall_grant.py",
    r"modules\模块0_核适配层\test_u0_governance_exemption.py",
    r"modules\模块i_EurekaProkaryon\session\builtin_tools.py",
    r"modules\模块i_EurekaProkaryon\session\test_bash_process_tree.py",
    r"modules\模块i_EurekaProkaryon\session\test_governance_entry.py",
    r"modules\模块3_控制面闸门\madoka_orchestrator.py",
    r"modules\模块3_控制面闸门\submission_store.py",
    r"start_dev.py",
    r"tests\test_f34_eureka_guard_standalone.py",
    r".opencode\skills\mdlt-machinery\references\recipes.yaml",
    r".opencode\skills\mdlt-machinery\references\manifests\f34_hang_guard_live.md",
]

def read_sums(path):
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8", "gbk", "utf-8-sig"):
        try:
            text = raw.decode(enc); break
        except Exception:
            continue
    expected = {}
    if text is None:
        return expected
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([0-9A-Fa-f]{64})\s+(.+)$", line)
        if m:
            expected[os.path.normpath(m.group(2))] = m.group(1).lower()
    return expected

def actual(path):
    p = os.path.join(BASE, path)
    if not os.path.isfile(p):
        return None
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "20261202_213500_terminal"
    snapdir = os.path.join(SNAP, which)
    sums = read_sums(os.path.join(snapdir, "SHA256SUMS"))
    exp_hashes = set(sums.values())
    print("snapshot=%s entries=%d" % (which, len(sums)))
    allok = True
    for f in FILES:
        h = actual(f)
        if h is None:
            print("MISSING " + f); allok = False; continue
        # match by relative basename path (snapshot path encoded may be mojibake)
        ok = h in exp_hashes
        if not ok:
            allok = False
        print(("OK   " if ok else "DIFF ") + h[:16] + "  " + f)
    print("ALL_MATCH" if allok else "SOME_DIFF")

if __name__ == "__main__":
    main()
