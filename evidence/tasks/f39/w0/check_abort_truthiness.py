# -*- coding: utf-8 -*-
"""f39 W0 P1-5 truthiness oracle (design-level, no product code).

Shows why `if (await interruptKernelSessionById(...))` is unsafe after the
return type becomes an object, and that `.accepted` is required.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def old_truthy(resp):
    return bool(resp)


def new_accepted(resp):
    return bool(resp.get("accepted"))


def main() -> int:
    results = []

    def add(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": detail})

    accepted_false = {"accepted": False, "affectedSessionIds": ["ses_X"]}
    accepted_true = {"accepted": True, "affectedSessionIds": ["ses_X"]}

    # GREEN: new gate correctly rejects accepted=false
    add("GREEN .accepted correctly treats accepted=false as not accepted",
        new_accepted(accepted_false) is False)
    add("GREEN .accepted correctly treats accepted=true as accepted",
        new_accepted(accepted_true) is True)

    # RED: old truthiness would accept the object even when accepted=false
    add("RED old truthiness is truthy for accepted=false (bug reproduced)",
        old_truthy(accepted_false) is True,
        "old `if (await ...)` would pass even though accepted=false")

    ok_all = all(r["ok"] for r in results)
    out = {"generated_at": "2026-11-06", "scope": "f39 W0 P1-5 truthiness oracle",
           "all_ok": ok_all, "checks_total": len(results),
           "checks_failed": sum(1 for r in results if not r["ok"]), "results": results}
    (HERE / "abort_truthiness.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [("OK  " if r["ok"] else "FAIL") + " | " + r["name"] + ((" | " + r["detail"]) if r["detail"] else "")
             for r in results]
    lines.append(f"\nTOTAL {len(results)} | FAILED {out['checks_failed']} | ALL_OK={ok_all}")
    (HERE / "abort_truthiness.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
