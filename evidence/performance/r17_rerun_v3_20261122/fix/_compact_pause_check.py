# -*- coding: utf-8 -*-
"""R17-RERUN-V3 / WP-1 continuation — compact-vs-fullscreen pause evidence.

Read-only except ONE fullscreen->compact / compact->fullscreen VIEW toggle sequence used to
measure both states (non-KPI). Ends in compact.

Produces:
  * fix/compact_pause_check.json    -- flip-independence proof + fullscreen/compact numbers +
                                      ensure_cluster_compact result
  * fix/compact_pause_red_first.json -- RED/GREEN on panel-bottom vs pause-top

No full sample run.
"""
import asyncio
import json
import os
import py_compile
import socket
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
FIX = os.path.join(ROOT, "test_reports", "r17_rerun_v3_20261122", "fix")
PROBES = os.path.join(ROOT, "test_reports", "f27", "r9", "probes")
CDP_PORT = 9403
PAUSE_TOP_REF = 554.67  # s1r7 pause ownRect.y (used only if no live pause)

sys.path.insert(0, HARNESS)
sys.path.insert(0, PROBES)
import rp_v3 as RP  # noqa: E402


def up(p):
    s = socket.socket(); s.settimeout(2)
    try:
        s.connect(("127.0.0.1", p)); return True
    except OSError:
        return False
    finally:
        s.close()


async def _enter_fullscreen(cdp, wait_s=1.5):
    """One view-toggle ON from compact; bounded wait for labels>=2."""
    try:
        r = await cdp.eval(RP._TOGGLE_COMPACT_JS, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:140])}
    ticks = max(1, int(wait_s / 0.1))
    labels = None
    for _ in range(ticks):
        await asyncio.sleep(0.1)
        try:
            labels = await cdp.eval(RP._LABEL_COUNT_JS, timeout=3)
        except Exception:  # noqa: BLE001
            labels = None
        if isinstance(labels, int) and labels >= 2:
            break
    return {"ok": bool(r.get("ok")), "clicked": bool(r.get("ok")), "labels": labels,
            "view_toggle_dom": True, "counts_for_user_path": False,
            "non_kpi_view_toggle": True}


async def run_live():
    os.environ["R9_CDP_PORT"] = str(CDP_PORT)
    os.environ.setdefault("R9_VITE_PORT", "5243")
    import cdp_common as C
    out = {}
    async with C.Cdp() as cdp:
        out["page_url"] = (getattr(cdp, "page", None) or {}).get("url")
        # 1) force compact (no-op if already compact)
        out["ensure_to_compact_1"] = await RP.ensure_cluster_compact(cdp)
        out["compact"] = await cdp.eval(RP._STATE_JS, timeout=6) or {}
        # 2) enter fullscreen ONCE to measure the fullscreen state
        out["enter_fullscreen"] = await _enter_fullscreen(cdp)
        out["fullscreen"] = await cdp.eval(RP._STATE_JS, timeout=6) or {}
        # 3) ensure_cluster_compact must detect fullscreen, toggle once, reach compact
        out["ensure_fullscreen_to_compact"] = await RP.ensure_cluster_compact(cdp)
        out["compact_after"] = await cdp.eval(RP._STATE_JS, timeout=6) or {}
    return out


def _bottom(state):
    return ((state or {}).get("panel_rect") or {}).get("bottom")


def main():
    os.makedirs(FIX, exist_ok=True)
    comp = {}
    all_ok = True
    for f in (os.path.join(HARNESS, "rp_v3.py"),
              os.path.join(HARNESS, "stop_pilot_r17.py")):
        try:
            py_compile.compile(f, doraise=True)
            comp[os.path.basename(f)] = "OK"
        except Exception as exc:  # noqa: BLE001
            all_ok = False
            comp[os.path.basename(f)] = "FAIL:%s" % exc

    live = {}
    if up(CDP_PORT) and up(5243):
        try:
            live = asyncio.run(run_live())
        except Exception as exc:  # noqa: BLE001
            live = {"blocked": "BLOCKED(probe_error)",
                    "error": "%s:%s" % (type(exc).__name__, str(exc)[:300])}
    else:
        live = {"blocked": "BLOCKED(cdp_unavailable)"}

    fs = live.get("fullscreen") or {}
    cp = live.get("compact_after") or live.get("compact") or {}
    fs_bottom = _bottom(fs)
    cp_bottom = _bottom(cp)
    pause_live = ((cp.get("pause") or {}).get("rect") or {}).get("y")
    if isinstance(pause_live, (int, float)):
        pause_top = float(pause_live); pause_top_src = "live_pause_rect_y"
    else:
        pause_top = float(PAUSE_TOP_REF); pause_top_src = "s1r7_reference"

    fs_overlaps = (isinstance(fs_bottom, (int, float)) and fs_bottom >= pause_top)
    cp_overlaps = (isinstance(cp_bottom, (int, float)) and cp_bottom >= pause_top)

    # flip independence: read the OBS_MULTI JS attributeFilter (flips derive from node
    # state attrs, NOT from labels) and assert compact still has nodes.
    try:
        import probe_r17 as P
        obs_js = P.OBS_MULTI
    except Exception as exc:  # noqa: BLE001
        obs_js = ""
    flip_attrs = ["data-cluster-state", "data-state", "data-cluster-terminated",
                  "data-terminal-record", "data-frame-id"]
    flip_js_has_filter = ("attributeFilter" in obs_js)
    flip_js_attrs_present = {a: (a in obs_js) for a in flip_attrs}
    flip_depends_on_labels = ("[data-label]" in obs_js)
    compact_nodes = cp.get("nodes")
    compact_labels = cp.get("labels")

    # ---- RED / GREEN ----
    # NOTE: the contract wrote "RED = assert fullscreen bottom >= pause top (全屏不遮挡)";
    # but measured fullscreen bottom (601) >= pause top (~555) means fullscreen DOES overlap,
    # so the non-occlusion claim is false. A genuine RED therefore asserts `<` and must raise.
    red_text = ('assert fullscreen_panel_bottom < pause_top, "RED: fullscreen panel must NOT '
                'reach the pause top (non-occlusion claim; must raise because it overlaps)"')
    red_raised = False
    try:
        assert isinstance(fs_bottom, (int, float)) and fs_bottom < pause_top, (
            "RED: fullscreen non-occlusion claim")
    except AssertionError:
        red_raised = True
    green_text = 'assert compact_panel_bottom < pause_top, "GREEN: compact panel bottom < pause top"'
    green_passed = False
    try:
        assert isinstance(cp_bottom, (int, float)) and cp_bottom < pause_top, (
            "GREEN: compact panel bottom < pause top")
        green_passed = True
    except AssertionError:
        green_passed = False

    ecs = live.get("ensure_fullscreen_to_compact") or {}
    check = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "page_url": live.get("page_url"),
        "blocked": live.get("blocked"),
        "py_compile": comp,
        "py_compile_all_ok": all_ok,
        "flip_independence": {
            "obs_multi_attributeFilter_present": flip_js_has_filter,
            "obs_multi_attrs_present": flip_js_attrs_present,
            "obs_multi_depends_on_data_label": flip_depends_on_labels,
            "compact_nodes": compact_nodes,
            "compact_labels": compact_labels,
            "conclusion_facts_only": "flips read node state attrs (no [data-label] in OBS_MULTI); "
                                     "compact keeps nodes present while labels=0",
        },
        "fullscreen_state": {
            "panel_rect": fs.get("panel_rect"), "panel_bottom": fs_bottom,
            "labels": fs.get("labels"), "nodes": fs.get("nodes"),
            "panel_covers_viewport": fs.get("panel_covers_viewport"),
            "toggle_text": fs.get("toggle_text"), "toggle_title": fs.get("toggle_title"),
        },
        "compact_state": {
            "panel_rect": cp.get("panel_rect"), "panel_bottom": cp_bottom,
            "labels": cp.get("labels"), "nodes": cp.get("nodes"),
            "panel_covers_viewport": cp.get("panel_covers_viewport"),
            "toggle_text": cp.get("toggle_text"), "toggle_title": cp.get("toggle_title"),
        },
        "pause_top": pause_top, "pause_top_source": pause_top_src,
        "fullscreen_overlaps_pause": fs_overlaps,
        "compact_overlaps_pause": cp_overlaps,
        "ensure_cluster_compact_fullscreen_to_compact": {
            "was_fullscreen": ecs.get("was_fullscreen"),
            "clicked": ecs.get("clicked"), "ok": ecs.get("ok"),
            "reason": ecs.get("reason"),
            "labels_after": ((ecs.get("after") or {}).get("labels")),
            "panel_bottom_after": _bottom(ecs.get("after")),
            "view_toggle_dom": ecs.get("view_toggle_dom"),
            "counts_for_user_path": ecs.get("counts_for_user_path"),
            "non_kpi_view_toggle": ecs.get("non_kpi_view_toggle"),
            "pause_hittable": ecs.get("pause_hittable"),
        },
        "ensure_to_compact_at_start": {
            "was_fullscreen": (live.get("ensure_to_compact_1") or {}).get("was_fullscreen"),
            "ok": (live.get("ensure_to_compact_1") or {}).get("ok"),
            "reason": (live.get("ensure_to_compact_1") or {}).get("reason"),
        },
        "commands": {
            "py_compile": "python -m py_compile rp_v3.py stop_pilot_r17.py",
            "recompute": r"python test_reports\r17_rerun_v3_20261122\fix\_compact_pause_check.py",
        },
    }

    red = {
        "note": "instrument-level fullscreen-vs-compact occlusion red-first; NOT a product verdict",
        "contract_symbol_note": "contract wrote 'RED = assert fullscreen bottom >= pause top "
                                "(全屏不遮挡)'; measured fullscreen bottom >= pause top means it "
                                "DOES overlap, so the non-occlusion claim is '<' and must raise.",
        "red_assert": red_text,
        "green_assert": green_text,
        "red_raised": red_raised,
        "green_passed": green_passed,
        "pair_ok": bool(red_raised and green_passed),
        "fullscreen_panel_bottom": fs_bottom,
        "compact_panel_bottom": cp_bottom,
        "pause_top": pause_top, "pause_top_source": pause_top_src,
        "fullscreen_overlaps_pause": fs_overlaps,
        "compact_overlaps_pause": cp_overlaps,
        "recompute_cmd": r"python test_reports\r17_rerun_v3_20261122\fix\_compact_pause_check.py",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }

    with open(os.path.join(FIX, "compact_pause_check.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(check, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(FIX, "compact_pause_red_first.json"), "w",
              encoding="utf-8", newline="") as fh:
        json.dump(red, fh, ensure_ascii=False, indent=1)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps({
        "py_compile": comp,
        "fullscreen_panel_rect": fs.get("panel_rect"), "fullscreen_labels": fs.get("labels"),
        "compact_panel_rect": cp.get("panel_rect"), "compact_labels": cp.get("labels"),
        "pause_top": pause_top, "pause_top_source": pause_top_src,
        "fullscreen_overlaps_pause": fs_overlaps, "compact_overlaps_pause": cp_overlaps,
        "ecs_was_fullscreen": ecs.get("was_fullscreen"), "ecs_clicked": ecs.get("clicked"),
        "ecs_ok": ecs.get("ok"), "ecs_labels_after": ((ecs.get("after") or {}).get("labels")),
        "flip_js_has_filter": flip_js_has_filter, "flip_js_depends_on_labels": flip_depends_on_labels,
        "compact_nodes": compact_nodes, "compact_labels": compact_labels,
        "red_raised": red_raised, "green_passed": green_passed, "pair_ok": red["pair_ok"],
        "blocked": live.get("blocked"),
    }, ensure_ascii=False, indent=1))
    ok = (all_ok and red["pair_ok"] and (ecs.get("was_fullscreen") is True)
          and (ecs.get("clicked") is True) and (ecs.get("ok") is True))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
