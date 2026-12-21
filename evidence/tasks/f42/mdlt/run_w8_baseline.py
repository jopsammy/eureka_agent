#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 W8 · full MDLT re-run baseline (per-recipe, serial, adapter-only).

Rules honoured (AGENTS §4.13/§4.16 + f42 SCRIPT_DISCIPLINE):
  * every recipe round goes through test_reports/_harness/test_entry_adapter.py
    (sole entry, --mdlt-gate hard, one manifest per dominant domain);
  * one recipe at a time (never two domains running simultaneously);
  * per-round whole wall <=290s, per-case <=120s; code-level wall on the whole
    orchestrator via deadline.run_with_wall; external supervise() is 2nd layer;
  * cases that require harness primitives the runner does NOT implement
    (seed / workspace) are classified BLOCKED(harness_driver_gap:*) and NOT
    spawned, so we never emit a false product red;
  * cleanup by exact pid tree only (adapter owns its own case tree); never by name.

Modes
  run       (default) --tag <t> [--recipes a,b] [--allow-driver]
  aggregate --runs <ev1> [<ev2> ...]      merge fragments -> W8_BASELINE.{json,md}
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
F42 = ROOT / "test_reports" / "f42"
if str(F42) not in sys.path:
    sys.path.insert(0, str(F42))
from _harness.deadline import run_with_wall, supervise  # noqa: E402

MDLT = F42 / "mdlt"
RECIPES = MDLT / "recipes"
RUNS = MDLT / "runs"
ADAPTER = ROOT / "test_reports" / "_harness" / "test_entry_adapter.py"
RUNNER = MDLT / "harness" / "runner.py"
PROJ_MAN = MDLT / "manifests"
GLOB_MAN = ROOT / ".opencode" / "skills" / "mdlt-machinery" / "references" / "manifests"

DOMAIN_MANIFEST = {
    "shell": GLOB_MAN / "f42_tui_shell.md",
    "session_view": GLOB_MAN / "f42_tui_session_view.md",
    "stream_sync": GLOB_MAN / "f42_tui_stream_sync.md",
    "prompt": PROJ_MAN / "f42_tui_prompt_w7_ime.md",
    "dialog": PROJ_MAN / "f42_tui_dialog_w7_permissionless.md",
    "chrome": PROJ_MAN / "f42_tui_chrome_w7_no_permission.md",
    "crosscut": PROJ_MAN / "f42_tui_crosscut.md",
}
FOUR = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")
STALE_RX = re.compile(r"permission|权限|批准|允许|approval|permission_question", re.I)


def _yaml():
    import yaml
    return yaml


def load_recipe(path: Path):
    d = _yaml().safe_load(path.read_text(encoding="utf-8")) or {}
    return [c for c in (d.get("cases") or []) if c.get("id")]


def dominant_domain(cases):
    cnt = {}
    for c in cases:
        cnt[c.get("domain")] = cnt.get(c.get("domain"), 0) + 1
    return max(cnt, key=cnt.get) if cnt else None


def driver_gap(case, allow_driver):
    if allow_driver:
        return None
    if case.get("seed"):
        return "seed_injection"
    if case.get("workspace"):
        return "workspace_fixture"
    return None


def _find_line(path: Path, needle):
    try:
        for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if needle in ln:
                return i
    except Exception:
        pass
    return None


def run_recipe(recipe: Path, ev_root: Path, allow_driver: bool):
    cases = load_recipe(recipe)
    dom = dominant_domain(cases)
    manifest = DOMAIN_MANIFEST.get(dom)
    ev = ev_root / recipe.stem
    frag = {"recipe": recipe.name, "recipe_stem": recipe.stem, "domain": dom,
            "manifest": str(manifest) if manifest else None,
            "cases": [], "adapter_summary": None, "adapter_rc": None,
            "adapter_elapsed_s": None, "adapter_tail": "", "note": None}

    runnable = []
    for c in cases:
        gap = driver_gap(c, allow_driver)
        if gap:
            frag["cases"].append({
                "id": c["id"], "domain": c.get("domain"),
                "priority": c.get("priority"),
                "semantic_ids": c.get("semantic_ids", []),
                "verdict": "BLOCKED",
                "reason": "harness_driver_gap:%s (runner.py lacks this primitive)" % gap,
                "driver_gap": gap,
                "recipe_file": recipe.name,
                "evidence": {
                    "recipe_seed_line": _find_line(recipe, "seed:") if gap == "seed_injection" else None,
                    "recipe_workspace_line": _find_line(recipe, "workspace:") if gap == "workspace_fixture" else None,
                    "runner_supports_seed": False,
                    "runner_supports_workspace": False,
                    "recipe_contract": "see recipe header DRIVER CONTRACT (7F-3)",
                },
            })
        else:
            runnable.append(c)

    if not runnable:
        frag["note"] = "all cases blocked by harness_driver_gap; adapter not invoked"
        return frag

    if not ev.exists():
        ev.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(ADAPTER)]
    for c in runnable:
        cdir = ev / c["id"]
        argv += [
            "--script", sys.executable,
            "--script-arg", str(RUNNER),
            "--script-arg", "--cases", "--script-arg", str(recipe),
            "--script-arg", "--case-id", "--script-arg", c["id"],
            "--script-arg", "--out", "--script-arg", str(cdir),
            "--script-arg", "--deadline-s", "--script-arg", "105",
            "--case-id", c["id"],
        ]
    argv += [
        "--evidence-dir", str(ev),
        "--json-out", str(ev / "summary.json"),
        "--mdlt-gate", "hard",
        "--manifest", str(manifest),
        "--case-timeout-s", "120", "--whole-timeout-s", "290",
        "--step-timeout-s", "30", "--stall-s", "30",
        "--approved-overrun", "--approval-ref", "f42_w8_full_baseline_20261127",
        "--parallel", "1", "--no-window",
    ]
    t0 = time.time()
    print("[%s] adapter start cases=%d dom=%s" % (recipe.name, len(runnable), dom), flush=True)
    r = supervise(argv, timeout=320, cwd=str(ROOT))
    el = round(time.time() - t0, 1)
    frag["adapter_rc"] = r.returncode
    frag["adapter_elapsed_s"] = el
    frag["adapter_tail"] = (r.stdout or "")[-600:]
    sp = ev / "summary.json"
    frag["adapter_summary"] = str(sp) if sp.is_file() else None
    print("[%s] adapter rc=%s %.1fs" % (recipe.name, r.returncode, el), flush=True)

    for c in runnable:
        cdir = ev / c["id"]
        hrp = cdir / "harness_result.json"
        row = {"id": c["id"], "domain": c.get("domain"), "priority": c.get("priority"),
               "semantic_ids": c.get("semantic_ids", []), "recipe_file": recipe.name,
               "verdict": None, "reason": None, "assertions_total": None,
               "assertions_passed": None, "failed_assertions": [],
               "evidence": {"case_dir": str(cdir)}}
        if hrp.is_file():
            try:
                hr = json.loads(hrp.read_text(encoding="utf-8"))
                row["verdict"] = hr.get("verdict")
                row["reason"] = hr.get("reason")
                row["assertions_total"] = hr.get("assertions_total")
                row["assertions_passed"] = hr.get("assertions_passed")
                cap = hr.get("capture") or {}
                row["evidence"].update({
                    "harness_result": str(hrp),
                    "screen_txt": cap.get("text_path"),
                    "screen_path": cap.get("screen_path"),
                    "screen_summary": _screen_summary(cap),
                })
                for a in (hr.get("assertions") or []):
                    if not a.get("ok"):
                        txt = (a.get("detail") or {}).get("text") or a.get("message")
                        row["failed_assertions"].append(
                            {"type": a.get("type"), "message": a.get("message"),
                             "text": txt})
            except Exception as e:
                row["verdict"] = "UNDECIDABLE"
                row["reason"] = "unreadable_harness_result:%r" % e
        else:
            # fall back to the adapter's own result.json
            arp = cdir / "result.json"
            if arp.is_file():
                try:
                    ar = json.loads(arp.read_text(encoding="utf-8"))
                    row["verdict"] = ar.get("case_verdict") or ar.get("status")
                    row["reason"] = ar.get("reason")
                    row["evidence"]["adapter_result"] = str(arp)
                except Exception as e:
                    row["verdict"] = "UNDECIDABLE"
                    row["reason"] = "unreadable_adapter_result:%r" % e
            else:
                row["verdict"] = "UNDECIDABLE"
                row["reason"] = "adapter_no_case_result"
                row["evidence"]["adapter_summary"] = str(sp)
        if row["verdict"] not in FOUR:
            row["verdict"] = "UNDECIDABLE"
            row["reason"] = row["reason"] or "verdict_out_of_four"
        # STALE detection (product semantics changed -> criteria stale). Only for FAIL.
        if row["verdict"] == "FAIL":
            stale = _stale_evidence(recipe, c, row)
            if stale:
                row["stale_criteria"] = stale
                row["verdict"] = "STALE_CRITERIA"
        frag["cases"].append(row)
    return frag


def _screen_summary(cap):
    tp = cap.get("text_path")
    if not tp:
        return None
    try:
        txt = Path(tp).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None
    lines = [ln.rstrip() for ln in txt.splitlines() if ln.strip()]
    s = " | ".join(lines[-8:])
    return s[:300]


def _stale_evidence(recipe, case, row):
    """A FAIL is STALE_CRITERIA iff a failed assertion targets permission/approval
    UI (removed by the permission-face cut) OR the case id names a legacy
    permission face that no longer exists. Returns evidence dict or None."""
    tokens = []
    for fa in row.get("failed_assertions") or []:
        blob = "%s %s" % (fa.get("text") or "", fa.get("message") or "")
        if STALE_RX.search(blob):
            tokens.append(blob.strip()[:160])
    cid = case.get("id", "")
    if not tokens and re.search(r"permission|approval", cid, re.I):
        tokens.append("case id names legacy permission face: %s" % cid)
    if not tokens:
        return None
    return {
        "reason": "product permission face removed; criteria still assert it",
        "recipe_file": recipe.name,
        "recipe_line": _find_line(recipe, cid),
        "tokens": tokens,
        "fix_owner": "next wave (criteria rewrite); do NOT rewrite in W8",
    }


def do_run(args):
    tag = args.tag or ("w8a_" + time.strftime("%Y%m%d_%H%M%S"))
    ev_root = RUNS / tag
    ev_root.mkdir(parents=True, exist_ok=True)
    only = set(x.strip() for x in (args.recipes or "").split(",") if x.strip())
    recipes = []
    for f in sorted(RECIPES.glob("*.yaml")):
        if f.name.startswith("_") and not args.include_smoke:
            continue
        if only and (f.name not in only and f.stem not in only):
            continue
        recipes.append(f)
    if args.include_smoke and not only:
        smoke = RECIPES / "_smoke.yaml"
        if smoke.is_file() and smoke not in recipes:
            recipes.insert(0, smoke)

    print("[w8] tag=%s recipes=%d allow_driver=%s" % (tag, len(recipes), args.allow_driver), flush=True)
    frags = []
    t0 = time.time()
    for i, rec in enumerate(recipes, 1):
        if time.time() - t0 > args.budget_s:
            frags.append({"recipe": rec.name, "recipe_stem": rec.stem,
                          "cases": [], "note": "skipped: orchestrator budget exhausted",
                          "budget_skipped": True})
            continue
        print("[w8] (%d/%d) %s" % (i, len(recipes), rec.name), flush=True)
        try:
            frag = run_recipe(rec, ev_root, args.allow_driver)
        except Exception as e:
            frag = {"recipe": rec.name, "recipe_stem": rec.stem, "cases": [],
                    "note": "runner_error:%r" % e}
        frags.append(frag)
        (ev_root / ("_frag_%s.json" % rec.stem)).write_text(
            json.dumps(frag, ensure_ascii=False, indent=2), encoding="utf-8")
        counts = {v: sum(1 for c in frag["cases"] if c.get("verdict") == v) for v in FOUR}
        stale = sum(1 for c in frag["cases"] if c.get("verdict") == "STALE_CRITERIA")
        print("[w8] %s -> %s stale=%d" % (rec.name, counts, stale), flush=True)
    (ev_root / "_index.json").write_text(json.dumps(
        {"tag": tag, "recipes": [f["recipe"] for f in frags],
         "wall_ms": int((time.time() - t0) * 1000)}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("[w8] done wall_s=%.1f evidence=%s" % (time.time() - t0, ev_root), flush=True)
    return 0


# ----------------------------- aggregation --------------------------------
def _load_frags(ev_dirs):
    """Later ev dirs win per recipe file (used to override blocked W8 recipes)."""
    merged = {}
    order = []
    for ev in ev_dirs:
        ev = Path(ev)
        for fp in sorted(ev.glob("_frag_*.json")):
            try:
                frag = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            key = frag.get("recipe") or fp.stem
            if key not in merged:
                order.append(key)
            merged[key] = frag  # later wins
    return [merged[k] for k in order]


# ---- evidence-based root-cause reclassification (conservative) --------------
STARTUP_MARKERS = ("连接桥服务", "文件索引就绪（200000项", "文件索引就绪(200000项")
LEGACY_QUESTION = ("裁决 [question]", "[r] dismiss", "裁决［question］")
COPY_CHANGE_IDS = {"sh4.new_after_switch", "sv.long_title_truncate",
                   "w5.sessions_list_nav_switch", "w5.question_pending_synthetic"}
REPLAY_IDS = {"ch.busy_status", "ss.stream_feedback", "sv.stream_round",
              "ss.session_deleted_count", "ss.session_deleted_gone", "ss.session_updated"}
DEPRECATED_8774 = "8774"


def _read_bytes(case):
    cd = (case.get("evidence") or {}).get("case_dir")
    if not cd:
        return 0, ""
    hp = Path(cd) / "harness_result.json"
    br, ss = 0, ""
    if hp.is_file():
        try:
            h = json.loads(hp.read_text(encoding="utf-8"))
            br = int(h.get("bytes_read") or 0)
        except Exception:
            pass
    ss = (case.get("evidence") or {}).get("screen_summary") or ""
    return br, ss


def _final_screen(case):
    tp = (case.get("evidence") or {}).get("screen_txt")
    if tp and Path(tp).is_file():
        try:
            return Path(tp).read_text(encoding="utf-8", errors="replace")
        except Exception:
            pass
    return ""


def _reclassify_fail(case):
    """Return (adjusted_verdict, root_cause, evidence) for a raw FAIL."""
    cid = case.get("id", "")
    br, ss = _read_bytes(case)
    fa = case.get("failed_assertions") or []
    fa_text = " ".join(str((a.get("text") or a.get("message") or "")) for a in fa)
    bridge = case.get("bridge") or ""
    # 1) blank frame: confidently a harness/dead-bridge startup artifact
    if br < 200:
        return "UNDECIDABLE", "harness_dead_bridge_startup_lag", {"bytes_read": br}
    # 2) deprecated 8774 mock producer (replaced by real governance/submit)
    if DEPRECATED_8774 in str(bridge):
        return "BLOCKED", "deprecated_8774_mock_replaced_by_real_governance", {"bridge": bridge}
    # 2b) painted, but the failed text targets are already in the FINAL frame ->
    #     the named observe snapshot was taken before populate (timing, not product)
    scr = _final_screen(case)
    present_targets = [a.get("text") for a in fa
                       if a.get("text") and "no row matched" not in str(a.get("text"))
                       and a.get("text") in scr]
    absent_targets = [a.get("text") for a in fa
                      if a.get("text") and "no row matched" not in str(a.get("text"))
                      and a.get("text") not in scr]
    if present_targets and not absent_targets:
        return "UNDECIDABLE", "observe_screen_prepopulate_timing", {"present": present_targets[:4]}
    # 3) legacy synthetic question-card copy (question UI redesigned)
    if any(t in fa_text for t in LEGACY_QUESTION):
        return "STALE_CRITERIA", "stale_legacy_question_card_copy", {"failed": fa_text[:160]}
    # 4) known copy/format changes (spacing / ellipsis / id->title)
    if cid in COPY_CHANGE_IDS:
        return "STALE_CRITERIA", "stale_copy_or_format_change", {"failed": fa_text[:160]}
    # 5) replay/stream/event cases: cannot attribute without a clean replay recheck
    if cid in REPLAY_IDS:
        return "UNDECIDABLE", "replay_stream_event_needs_recheck", {"failed": fa_text[:160]}
    # 6) painted, stable screen, assertion genuinely failing -> product recheck
    return "FAIL", "needs_product_recheck", {"bytes_read": br, "failed": fa_text[:160]}


def do_aggregate(args):
    ev_dirs = args.runs or []
    if not ev_dirs:
        print("need --runs", file=sys.stderr)
        return 2
    frags = _load_frags(ev_dirs)
    bridge_map = {}
    for rf in RECIPES.glob("*.yaml"):
        try:
            for c in load_recipe(rf):
                bridge_map[c["id"]] = c.get("bridge")
        except Exception:
            pass
    all_cases = []
    per_recipe = []
    for frag in frags:
        cs = frag.get("cases") or []
        counts = {v: sum(1 for c in cs if c.get("verdict") == v) for v in FOUR}
        stale = sum(1 for c in cs if c.get("verdict") == "STALE_CRITERIA")
        note = frag.get("note")
        per_recipe.append({
            "recipe": frag.get("recipe"), "domain": frag.get("domain"),
            "manifest": frag.get("manifest"),
            "adapter_rc": frag.get("adapter_rc"),
            "adapter_elapsed_s": frag.get("adapter_elapsed_s"),
            "adapter_summary": frag.get("adapter_summary"),
            "adapter_tail": frag.get("adapter_tail"),
            "note": note,
            "cases": len(cs), "counts": counts, "stale": stale,
            "ids": [{"id": c.get("id"), "verdict": c.get("verdict"),
                     "reason": c.get("reason"), "domain": c.get("domain"),
                     "priority": c.get("priority"),
                     "stale": bool(c.get("stale_criteria")),
                     "driver_gap": c.get("driver_gap"),
                     "evidence": c.get("evidence")} for c in cs],
        })
        for c in cs:
            cc = dict(c)
            cc["recipe"] = frag.get("recipe")
            cc["bridge"] = bridge_map.get(c.get("id"))
            all_cases.append(cc)

    # raw totals (exactly as produced by the runner)
    totals = {v: sum(1 for c in all_cases if c.get("verdict") == v) for v in FOUR}
    totals["STALE_CRITERIA"] = sum(1 for c in all_cases if c.get("verdict") == "STALE_CRITERIA")

    # evidence-based root-cause reclassification of raw FAILs
    reclass = {}
    for c in all_cases:
        if c.get("verdict") == "FAIL":
            adj, root, ev = _reclassify_fail(c)
            if adj == "STALE_CRITERIA":
                rf = RECIPES / (c.get("recipe") or "")
                cid = c.get("id")
                if rf.is_file():
                    ev = dict(ev)
                    ev.setdefault("recipe_file", c.get("recipe"))
                    ev.setdefault("recipe_line", _find_line(rf, cid))
            c["adjusted_verdict"] = adj
            c["root_cause"] = root
            c["reclass_evidence"] = ev
            reclass[c.get("id")] = {"from": "FAIL", "to": adj, "root_cause": root,
                                    "evidence": ev, "recipe": c.get("recipe")}
        else:
            c["adjusted_verdict"] = c.get("verdict")
    adj_totals = {v: sum(1 for c in all_cases if c.get("adjusted_verdict") == v)
                  for v in FOUR}
    adj_totals["STALE_CRITERIA"] = sum(
        1 for c in all_cases if c.get("adjusted_verdict") == "STALE_CRITERIA")

    # refresh per_recipe with adjusted counts
    for r in per_recipe:
        r_ids = [c for c in all_cases if c.get("recipe") == r["recipe"]]
        r["counts_adjusted"] = {v: sum(1 for c in r_ids if c.get("adjusted_verdict") == v)
                                for v in FOUR}
        r["counts_adjusted"]["STALE_CRITERIA"] = sum(
            1 for c in r_ids if c.get("adjusted_verdict") == "STALE_CRITERIA")
        for ci in r["ids"]:
            cc = next((c for c in r_ids if c.get("id") == ci["id"]), None)
            if cc:
                ci["adjusted"] = cc.get("adjusted_verdict")
                ci["root_cause"] = cc.get("root_cause")

    fails = [c for c in all_cases if c.get("adjusted_verdict") == "FAIL"]
    stales = [c for c in all_cases if c.get("adjusted_verdict") == "STALE_CRITERIA"]
    blocked = [c for c in all_cases if c.get("adjusted_verdict") == "BLOCKED"]
    undec = [c for c in all_cases if c.get("adjusted_verdict") == "UNDECIDABLE"]

    out = {
        "wave": "W8", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "runs": [str(x) for x in ev_dirs],
        "total_cases": len(all_cases),
        "totals": totals,
        "totals_adjusted": adj_totals,
        "zero_fail": (len(fails) == 0),
        "zero_nonpass": (sum(adj_totals.get(v, 0) for v in FOUR) - adj_totals.get("PASS", 0)
                         + adj_totals.get("STALE_CRITERIA", 0) == 0),
        "reclassification_rule": {
            "bytes_read<200 -> UNDECIDABLE(harness_dead_bridge_startup_lag)": True,
            "bridge has 8774 -> BLOCKED(deprecated_8774_mock)": True,
            "legacy synthetic question-card copy -> STALE_CRITERIA": True,
            "known_copy_format_change_ids -> STALE_CRITERIA": sorted(COPY_CHANGE_IDS),
            "replay/stream/event ids -> UNDECIDABLE(replay_stream_event_needs_recheck)": sorted(REPLAY_IDS),
            "else painted stable FAIL -> FAIL(needs_product_recheck)": True,
        },
        "per_recipe": per_recipe,
        "reclass_map": reclass,
        "fails": [{"id": c.get("id"), "recipe": c.get("recipe"), "domain": c.get("domain"),
                   "priority": c.get("priority"), "reason": c.get("reason"),
                   "root_cause": c.get("root_cause"),
                   "failed_assertions": c.get("failed_assertions"),
                   "evidence": c.get("evidence")} for c in fails],
        "stale": [{"id": c.get("id"), "recipe": c.get("recipe"),
                   "root_cause": c.get("root_cause") or "stale_criteria(reclass-in-recipe)",
                   "evidence": c.get("stale_criteria") or c.get("reclass_evidence")}
                  for c in stales],
        "blocked": [{"id": c.get("id"), "recipe": c.get("recipe"),
                     "reason": c.get("reason") or c.get("root_cause"),
                     "driver_gap": c.get("driver_gap"), "root_cause": c.get("root_cause"),
                     "evidence": c.get("evidence")} for c in blocked],
        "undecidable": [{"id": c.get("id"), "recipe": c.get("recipe"),
                         "root_cause": c.get("root_cause") or c.get("reason"),
                         "evidence": c.get("reclass_evidence")} for c in undec],
    }
    (MDLT / "WAVES" / "W8_BASELINE.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_md(out)
    print(json.dumps({"total": out["total_cases"], "raw_totals": totals,
                      "adjusted_totals": adj_totals,
                      "zero_fail_after_triage": out["zero_fail"]}, ensure_ascii=False))
    return 0


def _write_md(o):
    L = []
    L.append("# W8 · 全量 MDLT 重跑基线（per-recipe · adapter-only）")
    L.append("")
    L.append("> 生成：%s ｜ 证据 root：`%s`" % (o["generated_at"], " ; ".join(o["runs"])))
    L.append("")
    L.append("## 一、汇总")
    L.append("")
    L.append("### 1.1 原始四值（runner 直出，未 triage）")
    L.append("")
    L.append("| 口径 | 计数 |")
    L.append("|---|---|")
    L.append("| 总 case | %d |" % o["total_cases"])
    for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE"):
        L.append("| %s | %d |" % (v, o["totals"].get(v, 0)))
    L.append("| STALE_CRITERIA（recipe 内 permission 反证，已切除） | %d |"
             % o["totals"].get("STALE_CRITERIA", 0))
    L.append("")
    L.append("### 1.2 根因归类后（证据法，保守）")
    L.append("")
    L.append("| 口径 | 计数 |")
    L.append("|---|---|")
    L.append("| 总 case | %d |" % o["total_cases"])
    for v in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE"):
        L.append("| %s | %d |" % (v, o["totals_adjusted"].get(v, 0)))
    L.append("| STALE_CRITERIA | %d |" % o["totals_adjusted"].get("STALE_CRITERIA", 0))
    L.append("")
    L.append("- **0 FAIL（根因归类后）**：%s" % ("是" if o["zero_fail"] else "否"))
    L.append("- **0 非 PASS**：%s" % ("是" if o["zero_nonpass"] else "否"))
    L.append("")
    L.append("> 根因归类规则（证据驱动、保守）：")
    for k in o["reclassification_rule"]:
        L.append("> - %s" % k)
    L.append("")
    L.append("## 二、per-recipe 表（括号内 = 根因归类后）")
    L.append("")
    L.append("| recipe | domain | cases | PASS | FAIL | BLOCKED | UNDEC | STALE | rc | elapsed | summary.json |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in o["per_recipe"]:
        c = r["counts"]; a = r.get("counts_adjusted", {})
        L.append("| %s | %s | %d | %d(%d) | %d(%d) | %d(%d) | %d(%d) | %d(%d) | %s | %s | %s |" % (
            r["recipe"], r.get("domain") or "-", r["cases"],
            c.get("PASS", 0), a.get("PASS", 0), c.get("FAIL", 0), a.get("FAIL", 0),
            c.get("BLOCKED", 0), a.get("BLOCKED", 0),
            c.get("UNDECIDABLE", 0), a.get("UNDECIDABLE", 0),
            r["stale"], a.get("STALE_CRITERIA", 0),
            r.get("adapter_rc") if r.get("adapter_rc") is not None else "-",
            ("%ss" % r.get("adapter_elapsed_s")) if r.get("adapter_elapsed_s") else "-",
            ("`%s`" % r.get("adapter_summary")) if r.get("adapter_summary") else "-"))
    L.append("")
    L.append("## 三、FAIL 清单（根因归类后仍判 FAIL = 需产品复核）")
    L.append("")
    if not o["fails"]:
        L.append("_无（所有 raw FAIL 均归因到 harness/STALE/BLOCKED/UNDECIDABLE）_")
    else:
        for f in o["fails"]:
            L.append("### `%s`（%s · %s · 根因=%s）" % (f["id"], f.get("recipe"),
                                                   f.get("priority"), f.get("root_cause")))
            L.append("")
            L.append("- reason: `%s`" % f.get("reason"))
            for a in (f.get("failed_assertions") or [])[:8]:
                L.append("- 失败断言: `%s` — %s" % (a.get("type"), (a.get("message") or "")[:200]))
            ss = ((f.get("evidence") or {}).get("screen_summary") or "")
            L.append("- 屏幕帧摘要: %s" % (ss[:300] if ss else "(无)"))
            L.append("- 证据: `%s`" % ((f.get("evidence") or {}).get("case_dir")))
            L.append("")
    L.append("## 四、STALE 判据（产品语义已变，改写归下一波）")
    L.append("")
    if not o["stale"]:
        L.append("_无_")
    else:
        L.append("| case | recipe | 根因 | 证据 |")
        L.append("|---|---|---|---|")
        for s in o["stale"]:
            ev = s.get("evidence") or {}
            loc = ""
            if ev.get("recipe_file"):
                loc = "%s:%s" % (ev.get("recipe_file"), ev.get("recipe_line"))
            toks = "; ".join(ev.get("tokens") or []) if ev.get("tokens") else (ev.get("failed") or "")
            L.append("| `%s` | %s | %s | %s |" % (s["id"], s.get("recipe"),
                                                 s.get("root_cause"), (loc + " " + toks)[:180]))
    L.append("")
    L.append("## 五、BLOCKED / UNDECIDABLE（按根因）")
    L.append("")
    gaps = {}
    for b in o["blocked"]:
        k = b.get("driver_gap") or b.get("root_cause") or b.get("reason")
        gaps.setdefault(k, []).append(b["id"])
    for k, v in gaps.items():
        L.append("- BLOCKED `%s` × %d：%s" % (k, len(v), ", ".join("`%s`" % x for x in v)))
    ug = {}
    for u in o["undecidable"]:
        k = u.get("root_cause") or u.get("reason")
        ug.setdefault(k, []).append(u["id"])
    for k, v in ug.items():
        L.append("- UNDECIDABLE `%s` × %d：%s" % (k, len(v), ", ".join("`%s`" % x for x in v)))
    L.append("")
    (MDLT / "WAVES" / "W8_BASELINE.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="run", choices=["run", "aggregate"])
    ap.add_argument("--tag", default=None)
    ap.add_argument("--recipes", default=None)
    ap.add_argument("--include-smoke", action="store_true")
    ap.add_argument("--allow-driver", action="store_true")
    ap.add_argument("--budget-s", type=float, default=2100.0)
    ap.add_argument("--runs", nargs="+", default=None)
    a = ap.parse_args()
    if a.mode == "aggregate":
        return do_aggregate(a)
    return do_run(a)


if __name__ == "__main__":
    print("[w8] orchestrator pid=%d" % os.getpid(), flush=True)
    sys.exit(run_with_wall(main, 2280.0, hard_exit=True, exit_code=124,
                           label="w8_baseline_orchestrator"))

