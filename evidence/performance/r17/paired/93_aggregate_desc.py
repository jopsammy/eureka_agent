# -*- coding: utf-8 -*-
"""Aggregate R17-A W3 round-2 measurements under the operationalised t_ui.

Reads:
  * paired_desc.json  (root-stop, new predicate, fresh attempts d01..d08)
  * child_stop.json   (aux arm, a0x)
  * prior paired_stop.json (p02, pre-predicate run; raw MO flips re-derived -> labelled retro)

Writes `cases_desc.json` (machine table) and prints a compact table.
"""
import glob
import json
import os
import sys

ROOT = r"D:\eureka_agent\test_reports\r17\paired"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import tui_predicate_r17 as T  # noqa: E402


def rows():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "w3-d*", "paired_desc.json"))):
        j = json.load(open(p, encoding="utf-8"))
        out.append({
            "case": j.get("case_id"), "arm": "root-stop", "source": "fresh",
            "c2": j.get("c2_state"), "order": j.get("order_index"),
            "verdict": j.get("verdict"), "reason": j.get("reason"),
            "node": j.get("node_count_at_stop"), "label": j.get("label_count_at_stop"),
            "t_stop": j.get("t_stop"), "t_ui": j.get("t_ui"),
            "t_ui_root": j.get("t_ui_root"), "D_total": j.get("D_total"),
            "terminated_node": j.get("terminated_node_id"),
            "terminated_depth": j.get("terminated_depth"),
            "layout_hash": j.get("layout_hash"),
            "terminal_count": j.get("terminal_count"),
            "dom_flip": j.get("dom_flip"),
            "runId": j.get("runId"), "terminalId": j.get("terminalId"),
            "commit_seq": j.get("commit_seq"),
            "D_DOM": j.get("D_DOM"), "D_commit": j.get("D_commit"),
            "selfcheck_desc": j.get("selfcheck_desc"),
            "preboot_ok": (j.get("preboot") or {}).get("ok"),
            "file": os.path.relpath(p, ROOT).replace("\\", "/"),
        })
    for p in sorted(glob.glob(os.path.join(ROOT, "w3-a*", "child_stop.json"))):
        j = json.load(open(p, encoding="utf-8"))
        evt = ((j.get("read") or {}).get("evt") or {})
        tgt = j.get("child_stop_target")
        out.append({
            "case": j.get("case_id"), "arm": "auxiliary_child_stop", "source": "fresh",
            "c2": j.get("c2_state"), "order": None,
            "verdict": j.get("verdict"), "reason": j.get("reason"),
            "node": j.get("node_count_at_stop"), "label": j.get("label_count_at_stop"),
            "t_stop": j.get("t_stop"), "t_ui": j.get("t_ui"),
            "t_ui_root": {"value": None, "null_reason": "root_no_terminal_affordance"},
            "D_total": j.get("D_total"),
            "terminated_node": tgt,
            "terminated_depth": None,
            "layout_hash": T.layout_hash(j.get("ids_at_stop") or [], j.get("label_count_at_stop")),
            "terminal_count": (j.get("terminal") or {}).get("count"),
            "dom_flip": j.get("dom_flip"),
            "runId": j.get("runId"), "terminalId": j.get("terminalId"),
            "commit_seq": (j.get("selfcheck") or {}).get("commit_seq"),
            "D_DOM": {"value": None, "null_reason": "no_commit_timestamp"},
            "D_commit": {"value": None, "null_reason": "no_commit_timestamp"},
            "selfcheck_desc": {"mo_desc_hits": (j.get("observer_target_hits")),
                               "terminal_count_eq1": (j.get("terminal") or {}).get("count") == 1,
                               "process_ok": ((j.get("selfcheck") or {}).get("process") or {}).get("ok")},
            "ingress_ms": (round(evt[tgt] - j["t_stop"], 1)
                           if tgt in evt and j.get("t_stop") else None),
            "file": os.path.relpath(p, ROOT).replace("\\", "/"),
        })
    # prior run p02: raw MO flips re-derived under the new predicate (labelled retro, NOT paired)
    p = os.path.join(ROOT, "w3-p02-c2", "paired_stop.json")
    if os.path.exists(p):
        j = json.load(open(p, encoding="utf-8"))
        i = j.get("inner") or {}
        flips = i.get("flips") or {}
        root_id = (i.get("root") or {}).get("cherry")
        first = T.first_descendant_flip(flips, root_id)
        out.append({
            "case": "w3-p02-c2", "arm": "root-stop", "source": "retro_derived(predicate)",
            "c2": j.get("c2_state"), "order": j.get("order_index"),
            "verdict": "PASS(retro)" if first else "UNDECIDABLE",
            "reason": "retro_derived_from_raw_flips",
            "node": i.get("node_count_at_stop"), "label": i.get("label_count_at_stop"),
            "t_stop": i.get("t_stop"), "t_ui": (first[0] if first else None),
            "t_ui_root": {"value": i.get("t_ui"), "null_reason": "root_no_terminal_affordance"},
            "D_total": (round(first[0] - i["t_stop"], 1) if first and i.get("t_stop") else None),
            "terminated_node": (first[1] if first else None),
            "terminated_depth": None,
            "layout_hash": T.layout_hash(i.get("ids_at_stop") or [], i.get("label_count_at_stop")),
            "terminal_count": (i.get("terminal") or {}).get("count"),
            "dom_flip": i.get("dom_flip"),
            "runId": i.get("runId"), "terminalId": i.get("terminalId"),
            "commit_seq": {"value": (i.get("read") or {}).get("seq"), "null_reason": "product_seq_mark_absent"},
            "D_DOM": {"value": None, "null_reason": "no_commit_timestamp"},
            "D_commit": {"value": None, "null_reason": "no_commit_timestamp"},
            "selfcheck_desc": {"mo_root_hits": i.get("observer_root_hits"),
                               "terminal_count_eq1": (i.get("terminal") or {}).get("count") == 1,
                               "process_ok": ((i.get("selfcheck") or {}).get("process") or {}).get("ok")},
            "file": os.path.relpath(p, ROOT).replace("\\", "/"),
        })
    return out


def main():
    data = rows()
    json.dump(data, open(os.path.join(ROOT, "cases_desc.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(data, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
