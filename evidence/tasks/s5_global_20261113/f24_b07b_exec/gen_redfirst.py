# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: red-first (two-run) proof for the NEW judges used by this leaf.

For each judge class we run a deliberately corrupted input (RED, expected to be rejected)
and the original input (GREEN, already recorded by the shard runs / re-run here).
A judge that returns the same verdict on both is 恒真 and would be a test defect (D-T1).

Runs inside the F40 adapter (single entry); nested subprocesses are the checkers themselves.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")
TAMPER = os.path.join(EXEC_ROOT, "redfirst", "root")
NO_WINDOW = 0x08000000
CHK_READ = os.path.join(EXEC_ROOT, "gen_check_read.py")
CHK_SRC = os.path.join(EXEC_ROOT, "gen_check_src.py")
RECALC = os.path.join(EXEC_ROOT, "gen_recalc.py")


def run(script, arg, env_extra=None):
    env = dict(os.environ)
    env.pop("F24_EV_OVERRIDE", None)
    env.pop("F24_CASE20_EV_DIR", None)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([sys.executable, script, arg], cwd=ROOT, env=env,
                       capture_output=True, text=True, timeout=90,
                       creationflags=NO_WINDOW)
    out = p.stdout or ""
    tag = "CHECK_RESULT" if "CHECK_RESULT" in out else ("RECALC_RESULT" if "RECALC_RESULT" in out else None)
    payload = None
    if tag:
        i = out.find(tag)
        try:
            payload = json.loads(out[i + len(tag):].strip().splitlines()[0])
        except Exception:
            payload = None
    return p.returncode, payload


def cp(rel):
    src = os.path.join(ROOT, *rel.split("/"))
    dst = os.path.join(TAMPER, *rel.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def pair(name, script, arg, tamper_fn, env_extra, expect_red, red_key="status"):
    tamper_fn()
    red_rc, red = run(script, arg, env_extra)
    green_rc, green = run(script, arg, None)
    red_val = None
    if red:
        red_val = red.get(red_key) if red_key != "criterion" else any(not c["ok"] for c in red.get("criterion_checks", []))
    green_val = None
    if green:
        green_val = green.get(red_key) if red_key != "criterion" else all(c["ok"] for c in green.get("criterion_checks", []))
    ok = (red_val == expect_red) and (green_val is not None and green_val != expect_red)
    if red_key == "criterion":
        # red_val=True means "at least one criterion assertion rejected the tampered input";
        # green_val=True means "all criterion assertions accepted the original input".
        ok = (red_val is True) and (green_val is True)
    return {"judge": name, "red": red_val, "green": green_val,
            "expected_red": expect_red, "discriminating": bool(ok),
            "red_payload_status": (red or {}).get("status"),
            "green_payload_status": (green or {}).get("status")}


def tamper_ob6():
    p = cp(".trae/documents/f13-infra-sweep/evidence/B6/case46_restart_rebuild/ob6_reload.json")
    d = json.load(open(p, encoding="utf-8"))
    d["effective_rounds"] = 4
    d["fail_n"] = 1
    d["rounds"][0]["miss_n"] = 1
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def tamper_d_b6_b():
    p = cp("test_reports/f13_b6_fix_green_browser.txt")
    t = open(p, encoding="utf-8", errors="replace").read().replace("4666", "----")
    open(p, "w", encoding="utf-8").write(t)


def tamper_t17_2():
    p = cp(".trae/specs/converge-s45-unified/checklist.md")
    t = open(p, encoding="utf-8", errors="replace").read()
    t = t.replace("- [x] 案 ②-2", "- [ ] 案 ②-2", 1)
    open(p, "w", encoding="utf-8").write(t)


def tamper_src_pass():
    """Fabricate a file whose lines 62-76 DO hold the OB-31 anchor construct.
    Detector must then PASS (proves it is not always-BLOCKED)."""
    rel = "modules/模块8_IDE协同面/src/IdeFileTree.tsx"
    dst = os.path.join(TAMPER, *rel.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    head = ["// synthetic red-first fixture"] * 61
    body = ["const p = path.replace(/\\\\/g, '/')", "if (p === root || p.startsWith(prefix)) return true"]
    body += ["// padding"] * 13
    tail = ["export {}"]
    open(dst, "w", encoding="utf-8").write("\n".join(head + body + tail))


def tamper_case20():
    src = os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B4", "case20_threetype")
    dst = os.path.join(TAMPER, "case20_threetype")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    p = os.path.join(dst, "p2_1267227.json")
    d = json.load(open(p, encoding="utf-8"))
    d["envelope_check"]["pass"] = False
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def main():
    os.makedirs(TAMPER, exist_ok=True)
    pairs = []
    pairs.append(pair("S-read json judge (OB-6)", CHK_READ, "OB-6", tamper_ob6,
                      {"F24_EV_OVERRIDE": TAMPER}, "FAIL"))
    pairs.append(pair("S-read text judge (D-B6-B)", CHK_READ, "D-B6-B", tamper_d_b6_b,
                      {"F24_EV_OVERRIDE": TAMPER}, "FAIL"))
    pairs.append(pair("S-read checklist parser (T17-2)", CHK_READ, "T17-2", tamper_t17_2,
                      {"F24_EV_OVERRIDE": TAMPER}, "FAIL"))
    pairs.append(pair("S-src window detector (OB-31)", CHK_SRC, "OB-31", tamper_src_pass,
                      {"F24_EV_OVERRIDE": TAMPER}, "PASS"))
    pairs.append(pair("S-recalc criterion (case20)", RECALC, "case20", tamper_case20,
                      {"F24_CASE20_EV_DIR": os.path.join(TAMPER, "case20_threetype")}, "FAIL",
                      red_key="criterion"))
    all_ok = all(p["discriminating"] for p in pairs)
    out = {"case": "red-first two-run proof", "pairs": pairs,
           "all_discriminating": all_ok,
           "pytest_wrapper_two_run": {
               "green_ref": "CS-05 62 passed / CS-07 62 passed (exec_shard_test.json)",
               "red_ref": "CS-15 8 passed + 8 failed -> wrapper reported FAIL (exec_shard_test.json)"},
           }
    with open(os.path.join(EXEC_ROOT, "redfirst.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("REDFIRST_RESULT " + json.dumps(out, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
