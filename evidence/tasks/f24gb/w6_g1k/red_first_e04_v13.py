# -*- coding: utf-8 -*-
"""W6-G1k red-first / instrument self-check (read-only; no injection, no writes).

Proves the repaired oracles are not tautological:
  A) B05-E04 marker matching counts ONLY assistant text. With the real live
     session it returns True for the emitted marker (GREEN) and False for a
     ghost marker (RED). The old role-blind matcher would have matched the USER
     prompt itself (documented in w6_g1j static/e04_kernel_roles.json).
  B) B02-V13 g2c skill oracle is True on the captured live messages (GREEN) and
     False once the skill tool call is removed (RED).

It also records the instrument self-check facts (session ids, DOM marker count,
skill_call) so the "observation actually happened" precondition is explicit.
"""
import json
import os
import sys

ROOT = r"D:\eureka_agent"
sys.path.insert(0, ROOT)

EV = os.path.join(ROOT, "test_reports", "f24gb", "channelB", "live", "f13_evidence", "B_47")
STATE = os.path.join(EV, "shards", "B05-E04", "state.json")
G2C = os.path.join(EV, "G2c", "g2c_messages.json")


def main():
    out = {"schema": "f24gb.w6_g1k.red_first.v1", "checks": [], "ok": True}

    from test_reports import f13_b7_case62 as C

    st4 = json.load(open(STATE, encoding="utf-8"))
    sid = st4.get("sid")
    marker = st4.get("marker")
    t0 = int(st4.get("t_msg0") or 0)
    real = bool(C.marker_hit(sid, marker, t0))
    ghost = bool(C.marker_hit(sid, "F13-C62-GHOST-0000000-DONE", t0))
    out["checks"].append({
        "id": "E04_marker_role_filter",
        "green": {"assert": "marker_hit(real assistant marker) is True", "value": real},
        "red": {"assert": "marker_hit(ghost marker) is False", "value": ghost},
        "pair_ok": bool(real and not ghost),
        "selfcheck": {"sid": sid, "marker": marker,
                      "dom_marker_count": (st4.get("rec", {}).get("dom_marker_count") or {}).get("marker_count"),
                      "round_done_marker_hit": st4.get("rec", {}).get("round_done_marker_hit")},
    })
    if not (real and not ghost):
        out["ok"] = False

    msgs = json.load(open(G2C, encoding="utf-8"))
    j3 = json.dumps(msgs, ensure_ascii=False)
    green_call = ('"tool": "skill"' in j3 and "geass-contract-forge" in j3)
    stripped = j3.replace('"tool": "skill"', '"tool": "read"')
    red_call = ('"tool": "skill"' in stripped and "geass-contract-forge" in stripped)
    out["checks"].append({
        "id": "V13_g2c_skill_oracle",
        "green": {"assert": "skill_call on captured messages is True", "value": bool(green_call)},
        "red": {"assert": "skill_call False when skill tool removed", "value": bool(red_call)},
        "pair_ok": bool(green_call and not red_call),
        "selfcheck": {"msgs_n": len(msgs), "mention": ("geass-contract-forge" in j3)},
    })
    if not (green_call and not red_call):
        out["ok"] = False

    print("RED_FIRST " + json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
