#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 independent flag extractor: runs `<adapter> <sub> --help`, pulls every long
option token out of the real argparse output, and dumps raw text for the record.

usage: python c7_flags.py <image|video|music>
Writes: test_reports/c7_mmx_independent/help_<cap>_<sub>.txt  (raw)
        test_reports/c7_mmx_independent/flags_<cap>.json       (parsed)
"""
import json
import os
import re
import subprocess
import sys

ADAPTER = {"image": "宣传模块/adapters/mmx_image.py",
           "video": "宣传模块/adapters/mmx_video.py",
           "music": "宣传模块/adapters/mmx_music.py"}
SUBS = {
    "image": ["generate", "subject-ref", "h3-generate", "h3-edit", "h3-edit-upload",
              "h3-context-ir"],
    "video": ["generate", "v2-generate", "query", "list", "download", "delete"],
    "music": ["generate", "cover", "preprocess", "lyrics"],
}
OUT = "test_reports/c7_mmx_independent"
FLAG_RE = re.compile(r"--[A-Za-z][A-Za-z0-9-]*")


def run(args):
    p = subprocess.run([sys.executable] + args, capture_output=True, timeout=180)
    return p.returncode, (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")


def main():
    cap = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    result = {}
    rc_top, top = run([ADAPTER[cap], "--help"])
    with open("%s/help_%s_TOP.txt" % (OUT, cap), "w", encoding="utf-8") as fh:
        fh.write(top)
    global_flags = sorted(set(FLAG_RE.findall(top)) - {"--help"})
    result["__GLOBAL__"] = {"rc": rc_top, "flags": global_flags}
    for sub in SUBS[cap]:
        rc, txt = run([ADAPTER[cap], sub, "--help"])
        with open("%s/help_%s_%s.txt" % (OUT, cap, sub), "w", encoding="utf-8") as fh:
            fh.write(txt)
        flags = sorted(set(FLAG_RE.findall(txt)) - {"--help"})
        result[sub] = {"rc": rc, "flags": flags}
        print("\n### %s %s (rc=%d) : %d flags" % (cap, sub, rc, len(flags)))
        print("   " + " ".join(flags))
    with open("%s/flags_%s.json" % (OUT, cap), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print("\n### %s GLOBAL : %d flags" % (cap, len(global_flags)))
    print("   " + " ".join(global_flags))


if __name__ == "__main__":
    main()
