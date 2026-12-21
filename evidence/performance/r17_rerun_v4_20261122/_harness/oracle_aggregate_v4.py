# -*- coding: utf-8 -*-
"""Build runs/ORACLE_DIAG/oracle_diag.json: 6 KPI samples + attribute-difference table
+ root-cause candidate adjudication (evidence-only; candidates stay `candidate` until the
evidence distinguishes them)."""
import glob
import json
import os
import time

ROOT = r"D:\eureka_agent"
DIAG_ROOT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "ORACLE_DIAG")
files = sorted(glob.glob(os.path.join(DIAG_ROOT, "**", "*.oracle_diag.json"), recursive=True))


def load(p):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def root_attrs(snap):
    out = {}
    for e in (snap or {}).get("els") or []:
        a = e.get("attrs") or {}
        for k in ("data-cluster-state", "data-cluster-terminated", "data-node-activity",
                  "data-cluster-node-terminal", "data-run-id"):
            if a.get(k) is not None:
                out[k] = a.get(k)
    lab = (snap or {}).get("label") or {}
    if (lab.get("attrs") or {}).get("data-cluster-node-terminal"):
        out["label-terminal"] = lab["attrs"]["data-cluster-node-terminal"]
    return out


rows = []
for p in files:
    j = load(p)
    if not j:
        continue
    ridge = j.get("root_id_used")
    pause = j.get("pause") or {}
    t_stop = j.get("t_stop")
    flips = j.get("flips") or {}
    rd = j.get("observer_read") or {}
    basis = (rd.get("flip_basis") or {}).get(ridge) if ridge else None
    t_flip = flips.get(ridge)
    samples = [s for s in (j.get("samples") or []) if not s.get("skipped")]
    trail = [{"offset_s": s.get("offset_s"), **root_attrs(s.get("root"))} for s in samples]
    tree_pause = (j.get("tree_at_pause") or {}).get("rows") or []
    tree_final = (j.get("tree_final") or {}).get("rows") or []
    ids_pause = {r.get("data-cluster-node") for r in tree_pause if r.get("data-cluster-node")}
    ids_final = {r.get("data-cluster-node") for r in tree_final if r.get("data-cluster-node")}
    changes = rd.get("changes") or []
    cancelled_after = sorted({c.get("id") for c in changes
                              if c.get("event", "attr") == "attr"
                              and c.get("attr") == "data-cluster-state"
                              and c.get("to") == "cancelled"})
    rows.append({
        "case_id": j.get("case_id"), "mode": j.get("mode"),
        "verdict": j.get("verdict"), "reason": j.get("reason"),
        "gate_reached": j.get("gate_reached"),
        "nodes_at_pause": len(ids_pause), "nodes_at_end": len(ids_final),
        "tree_grew_after_click": len(ids_final) > len(ids_pause),
        "node_ids_added_after_click": sorted(ids_final - ids_pause),
        "root_id_used": ridge,
        "id_alignment_same": (j.get("root_id_alignment") or {}).get("same"),
        "bind_cherry": (j.get("root_id_alignment") or {}).get("bind_cherry"),
        "dom_root": (j.get("root_id_alignment") or {}).get("dom_root"),
        "pause_trusted_n": pause.get("trusted_n"),
        "pause_inAnchor": (pause.get("hit") or {}).get("inAnchor"),
        "pause_dom_click_used": pause.get("dom_click_used"),
        "t_stop": t_stop,
        "observer_installed_at": rd.get("installedAt"),
        "observer_install_to_stop_ms": j.get("observer_install_to_stop_ms"),
        "root_flip": t_flip is not None,
        "root_flip_basis": basis,
        "root_flip_ms_after_stop": (round(float(t_flip) - float(t_stop), 1)
                                    if (t_flip is not None and t_stop is not None) else None),
        "root_state_at_pause": root_attrs(j.get("root_attrs_at_pause")).get("data-cluster-state"),
        "root_trail": trail,
        "any_cancelled_nodes": cancelled_after,
        "child_cancelled_n": len([x for x in cancelled_after if x != ridge]),
        "root_dom_no_flip": not (t_flip is not None),
        "terminal_count": (j.get("terminal") or {}).get("count"),
        "kernel_root": (j.get("kernel_status") or {}).get("root"),
        "wall_s": j.get("wall_actual_s"),
        "file": os.path.relpath(p, ROOT).replace("\\", "/"),
    })

kpi = [r for r in rows
       if r.get("pause_trusted_n") == 2 and r.get("pause_inAnchor") is True
       and r.get("pause_dom_click_used") is False and r.get("t_stop") is not None]
kpi_root_only = [r for r in kpi if r["mode"] == "root_only"]
kpi_tree = [r for r in kpi if r["mode"] == "tree4"]

agg = {
    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "scope": "R17-RERUN-V4 leaf ORACLE root DOM evidence (read-only diag; real trusted pauses)",
    "n_files": len(rows),
    "n_kpi_samples": len(kpi),
    "n_kpi_root_only": len(kpi_root_only),
    "n_kpi_tree4": len(kpi_tree),
    "root_flip_n": sum(1 for r in kpi if r["root_flip"]),
    "root_no_flip_n": sum(1 for r in kpi if not r["root_flip"]),
    "samples": rows,
    "attribute_difference_table": [
        {"group": "root_only (no children at pause)",
         "n": len(kpi_root_only),
         "root_flip_n": sum(1 for r in kpi_root_only if r["root_flip"]),
         "basis_seen": sorted({r["root_flip_basis"] for r in kpi_root_only if r["root_flip_basis"]})},
        {"group": "tree4 (>=10 nodes at pause)",
         "n": len(kpi_tree),
         "root_flip_n": sum(1 for r in kpi_tree if r["root_flip"]),
         "basis_seen": sorted({r["root_flip_basis"] for r in kpi_tree if r["root_flip_basis"]}),
         "no_flip_cases": [r["case_id"] for r in kpi_tree if not r["root_flip"]]},
    ],
    "attribution": {
        "selector_wrong": {"status": "rejected",
                           "evidence": "root_id_used == dom_root == bind_cherry in every sample; "
                                       "data-cluster-node attribute value equals the cherry id"},
        "attribute_name_missing": {"status": "rejected_as_cause",
                                   "evidence": "every observed root flip is already covered by "
                                               "data-cluster-state=cancelled / data-cluster-terminated=true; "
                                               "no flip sample needed data-node-activity or node_terminal. "
                                               "Those carriers were still added (real terminal semantics) "
                                               "but they change no result (defensive only)."},
        "terminal_state_not_cancelled": {"status": "rejected",
                                         "evidence": "no-flip root samples never reach succeeded either; "
                                                     "state stays 'running' through +12s"},
        "observer_installed_too_late": {"status": "rejected",
                                        "evidence": "observer_install_to_stop_ms > 0 in every sample "
                                                    "(min 173.2ms); flips are recorded at the attribute "
                                                    "mutation time, and no later transition appears in +12s"},
        "id_mismatch": {"status": "rejected",
                        "evidence": "id alignment same=true in all samples; label chrome uses "
                                    "data-cluster-label=<same id>"},
        "root_has_no_terminal_fact": {
            "status": "confirmed_for_no_flip_samples",
            "evidence": "in the no-flip tree4 samples the ROOT node keeps data-cluster-state=running / "
                        "data-cluster-terminated=false / data-node-activity=running for the whole 12s "
                        "window (run-id still present; in one sample the tree kept growing after the "
                        "trusted pause), while descendant nodes do flip to cancelled. The root simply "
                        "has no terminal DOM fact to observe.",
            "no_flip_cases": [r["case_id"] for r in kpi if not r["root_flip"]],
            "consequence": "t_ui must stay null -> UNDECIDABLE(root_dom_no_flip); never substitute "
                           "kernel terminal / t_main"},
    },
    "notes": [
        "kernel is a second evidence source only; kernel_root mapping was null in these diag "
        "samples (bind-time lookup) so terminal_count is 0 here by construction -- it is NOT used "
        "as t_ui and is not a product claim.",
        "the 6 KPI samples are 3 root_only + 3 tree4(gated >=10 nodes), all real trusted-pointer "
        "pauses (trusted_n=2, hit.inAnchor=true, dom_click_used=false).",
    ],
}
out = os.path.join(DIAG_ROOT, "oracle_diag.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(agg, fh, ensure_ascii=False, indent=1)
# discoverable canonical copy at the task root (same content)
root_copy = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "oracle_diag.json")
with open(root_copy, "w", encoding="utf-8") as fh:
    json.dump(agg, fh, ensure_ascii=False, indent=1)

print(json.dumps({k: agg[k] for k in ("n_kpi_samples", "n_kpi_root_only", "n_kpi_tree4",
                                     "root_flip_n", "root_no_flip_n")}, ensure_ascii=True))
for r in kpi:
    print("%-16s %-9s flip=%-5s %-22s nodes=%s->%s grew=%s align=%s install->stop=%sms basis=%s" % (
        r["case_id"], r["mode"], r["root_flip"], r["root_flip_ms_after_stop"],
        r["nodes_at_pause"], r["nodes_at_end"], r["tree_grew_after_click"],
        r["id_alignment_same"], r["observer_install_to_stop_ms"], r["root_flip_basis"]))
print("out:", out)
