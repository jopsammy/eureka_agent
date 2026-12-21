# -*- coding: utf-8 -*-
"""Read-only guard wrapper: proves the case20 re-derivation writes nothing outside.

Snapshots (size, mtime_ns) of every file under the watched evidence dir before and
after calling rederive_case20.build_facts(), then prints GUARD {outside_writes, ...}.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import rederive_case20  # noqa: E402


def snap(root):
    out = {}
    for base, _dirs, files in os.walk(root):
        for name in files:
            p = os.path.join(base, name)
            st = os.stat(p)
            out[p] = [st.st_size, st.st_mtime_ns]
    return out


def main():
    ev = rederive_case20.EV_DIR
    before = snap(ev)
    facts = rederive_case20.build_facts()
    after = snap(ev)
    outside = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    print("GUARD " + json.dumps({
        "watched_dir": os.path.relpath(ev, rederive_case20.ROOT),
        "files_watched": len(after),
        "outside_writes": outside,
        "matrix_key_count": facts["original_matrix_key_count"],
        "criterion_level_pass": facts["criterion_level_pass"],
    }, ensure_ascii=True, sort_keys=True))
    return 0 if not outside else 1


if __name__ == "__main__":
    sys.exit(main())
