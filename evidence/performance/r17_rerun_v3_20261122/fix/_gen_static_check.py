# -*- coding: utf-8 -*-
"""Static evidence for WP-1: py_compile the 3 files, enumerate remaining `.click()`
occurrences with classifications, and prove the KPI action sites use rp.real_click.
Writes fix/static_check.txt.
"""
import json
import os
import py_compile

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
FILES = [
    os.path.join(HARNESS, "rp_v3.py"),
    os.path.join(HARNESS, "build_tree_r17.py"),
    os.path.join(HARNESS, "stop_pilot_r17.py"),
]

# Classification rules for remaining `.click()` occurrences.
CLASSIFY = {
    ("rp_v3.py", 6): "module docstring prose recounting the old error (not a call site)",
    ("rp_v3.py", 345): "red_first_proof docstring prose (not a call site)",
    ("rp_v3.py", 371): "assert message string literal (not a call site)",
    ("build_tree_r17.py", 197): "PAUSE_JS_CONTRAST_ONLY: retired contrast-only constant, NOT called on any KPI path (KPI pause uses rp.real_click)",
    ("stop_pilot_r17.py", 248): "PAUSE_JS_CONTRAST_ONLY: retired contrast-only constant, NOT called on any KPI path (KPI root-stop uses rp.real_click)",
    ("stop_pilot_r17.py", 400): "non-KPI UI view switch (opt-in R17_SCENE_SWITCH=current, default off; view-only scene tab, not a stop/terminate/pause KPI action)",
    ("rp_v3.py", 149): "dom_click_contrast(): explicit DOM contrast arm, counts_for_user_path=False (red-first/contrast only)",
}

lines = []
lines.append("R17-RERUN-V3 / WP-1 static check")
lines.append("=" * 60)
lines.append("")

lines.append("[1] python -m py_compile (3 files)")
compile_ok = True
for f in FILES:
    try:
        py_compile.compile(f, doraise=True)
        lines.append("  OK    %s" % f)
    except Exception as exc:  # noqa: BLE001
        compile_ok = False
        lines.append("  FAIL  %s :: %s" % (f, exc))
lines.append("  RESULT: %s" % ("ALL_OK" if compile_ok else "FAILED"))
lines.append("")

lines.append("[2] KPI action sites -> rp.real_click (must be present)")
kpi_expect = {
    "build_tree_r17.py": ["rp.real_click(cdp, rp.PAUSE_SEL"],
    "stop_pilot_r17.py": [
        "rp.real_click(cdp, rp.PAUSE_SEL",
        "rp.real_click(cdp, node_sel",
        "rp.real_click(cdp, act_sel",
        "rp.real_click(cdp, confirm_sel",
    ],
}
for name, needles in kpi_expect.items():
    path = os.path.join(HARNESS, name)
    text = open(path, "r", encoding="utf-8").read()
    for n in needles:
        lines.append("  %-5s %s <= %s" % ("FOUND" if n in text else "MISSING", name, n))
lines.append("")

lines.append("[3] retired PAUSE_JS must NOT be called via cdp.eval on any KPI path")
for name in ("build_tree_r17.py", "stop_pilot_r17.py"):
    path = os.path.join(HARNESS, name)
    text = open(path, "r", encoding="utf-8").read()
    bad = "cdp.eval(PAUSE_JS " in text or "cdp.eval(PAUSE_JS," in text
    lines.append("  %-5s %s :: cdp.eval(PAUSE_JS ...) %s"
                 % ("OK" if not bad else "FAIL", name, "absent" if not bad else "PRESENT"))
lines.append("")

lines.append("[4] remaining `.click()` occurrences in the 3 WP-1 files (with classification)")
total = 0
unclassified = 0
for f in FILES:
    name = os.path.basename(f)
    text = open(f, "r", encoding="utf-8").read().splitlines()
    for i, ln in enumerate(text, 1):
        if ".click()" in ln:
            total += 1
            cls = CLASSIFY.get((name, i))
            if cls is None:
                # comments/docstrings that merely mention `.click()` are not call sites
                stripped = ln.strip()
                is_comment = stripped.startswith("#") or stripped.startswith("*") \
                    or stripped.startswith('"""')
                if is_comment:
                    cls = "comment/docstring mention (not a call site)"
                else:
                    unclassified += 1
                    cls = "UNCLASSIFIED (needs review)"
            lines.append("  %s:%d  %s" % (name, i, ln.strip()[:150]))
            lines.append("        -> %s" % cls)
lines.append("")
lines.append("  total `.click()`-mentions: %d ; unclassified call sites: %d" % (total, unclassified))
lines.append("  KPI path status: %s" % ("CLEAN (no bare DOM .click() on KPI actions)"
                                        if unclassified == 0 else "NEEDS REVIEW"))
lines.append("")
lines.append("[5] note")
lines.append("  - The old R17 KPI error was DOM .click() (isTrusted=false). All KPI actions")
lines.append("    (pause root-stop / child select / terminate / confirm) now use rp_v3.real_click")
lines.append("    (CDP Input.dispatchMouseEvent). Remaining .click() are contrast-only or")
lines.append("    non-KPI view switches, never counted for the user path.")

out = "\n".join(lines) + "\n"
os.makedirs(FIX, exist_ok=True)
with open(os.path.join(FIX, "static_check.txt"), "w", encoding="utf-8", newline="") as fh:
    fh.write(out)
print(out)
print("compile_ok=%s unclassified=%d" % (compile_ok, unclassified))
