#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C7 independent flag extractor v2: runs `<adapter> <sub> --help` and parses ONLY
real argparse option-definition lines (exactly 2-space indent, optional short alias),
so flags merely *mentioned* in the epilog examples are NOT counted.

usage: python c7_flags2.py <image|video|music>
Writes: help_<cap>_<sub>.txt (raw) + flags_<cap>.json (parsed)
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
OPT_RE = re.compile(r"^  (?:-[A-Za-z], )?(--[A-Za-z][A-Za-z0-9-]*)", re.MULTILINE)


def run(args):
    p = subprocess.run([sys.executable] + args, capture_output=True, timeout=180)
    return p.returncode, (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")


def main():
    cap = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    result = {}
    rc, top = run([ADAPTER[cap], "--help"])
    with open("%s/help_%s_TOP.txt" % (OUT, cap), "w", encoding="utf-8") as fh:
        fh.write(top)
    g = sorted(set(OPT_RE.findall(top)) - {"--help"})
    result["__GLOBAL__"] = {"rc": rc, "flags": g}
    print("### %s GLOBAL (rc=%d) : %d option-definition flags" % (cap, rc, len(g)))
    print("   " + " ".join(g))
    for sub in SUBS[cap]:
        rc, txt = run([ADAPTER[cap], sub, "--help"])
        with open("%s/help_%s_%s.txt" % (OUT, cap, sub), "w", encoding="utf-8") as fh:
            fh.write(txt)
        flags = sorted(set(OPT_RE.findall(txt)) - {"--help"})
        result[sub] = {"rc": rc, "flags": flags}
        print("\n### %s %s (rc=%d) : %d flags" % (cap, sub, rc, len(flags)))
        print("   " + " ".join(flags))
    with open("%s/flags_%s.json" % (OUT, cap), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
