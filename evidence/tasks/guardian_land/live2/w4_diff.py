# -*- coding: utf-8 -*-
"""Read-only diff of pre_snapshot vs current files -> change hunks (file:line)."""
import difflib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SNAP = os.path.join(ROOT, "test_reports", "guardian_land", "pre_snapshot")
PAIRS = [
    ("kernel_guardian.py", os.path.join(ROOT, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42", "kernel_guardian.py")),
    ("u0_kernel_standalone.py", os.path.join(ROOT, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42", "u0_kernel_standalone.py")),
    ("u0_bridge_standalone.py", os.path.join(ROOT, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42", "u0_bridge_standalone.py")),
    ("start_dev.py", os.path.join(ROOT, "start_dev.py")),
]


def main():
    out = {}
    for name, cur in PAIRS:
        old_path = os.path.join(SNAP, name)
        a = io.open(old_path, encoding="utf-8", errors="replace").read().splitlines()
        b = io.open(cur, encoding="utf-8", errors="replace").read().splitlines()
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        hunks = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            hunks.append({"tag": tag, "oldLines": [i1 + 1, i2], "newLines": [j1 + 1, j2],
                          "newCount": j2 - j1, "oldCount": i2 - i1,
                          "sample": b[j1:min(j2, j1 + 3)]})
        out[name] = {"current": cur, "oldLineCount": len(a), "newLineCount": len(b),
                     "hunkCount": len(hunks),
                     "addedOrChangedLines": sum(h["newCount"] for h in hunks),
                     "hunks": hunks}
    dest = os.path.join(ROOT, "test_reports", "guardian_land", "live2", "diff_out.json")
    with io.open(dest, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, ensure_ascii=False, indent=1))
    print(dest)


if __name__ == "__main__":
    main()
