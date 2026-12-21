# -*- coding: utf-8 -*-
"""Red-first evidence for the operationalised t_ui predicate (deterministic; no live probe).

Writes `redfirst_tui_desc.json` next to this file.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tui_predicate_r17 as T  # noqa: E402


def main():
    out = T.red_first()
    path = os.path.join(HERE, "redfirst_tui_desc.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=True, indent=1))
    return 0 if out.get("pair_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
