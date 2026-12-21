# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: aggregate shard results into three-value exec ledger + report."""
import datetime
import io
import json
import os

ROOT = r"d:\eureka_agent"
EXEC = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")
LEDGER = os.path.join(ROOT, "test_reports", "f24", "b07b_static_20261112", "three_value_ledger.json")

ATTR = {
    "CS-14": ("BLOCKED", "resource_rss_limit",
              "D-T4 (test-runner resource): vitest child RSS 1102.66MB > 1024MB cap; F40 killed it at 2.5s "
              "(child_rss samples 13.9->176->251->921->1102MB). Retry path = --rss-limit-mb 1536 + human "
              "approval per AGENTS §4.13 reload-runner exception; NOT executed in this leaf."),
    "CS-15": ("FAIL", "pytest 8 passed / 8 failed",
              "D-T5 (test fixture stale): failures are AttributeError '_SubmitHandlerHost' object has no "
              "attribute '_reject_if_madoka_off' raised inside the test's fake host; product red NOT "
              "established by this unit test. 8 pass / 8 fail reproducible."),
    "case20": ("FAIL", "recalc script aggregate verdict = 失败; criterion-level recomputation = PASS",
               "D-T1 (recalc oracle defect: matrix keyed by round-kind text => len(matrix)>=6 unsatisfiable; "
               "chain_final_now_consistent compares archived evidence final vs current ledger terminal state) "
               "+ D-T2 (9 UI-injection-lost rounds, already registered). product_red=false."),
    "OB-31": ("BLOCKED", "src_drift: window 62-76 no longer holds the anchor construct",
              "D-T5 (stale anchor line numbers): construct now at 115 (p===root||p.startsWith(prefix)), "
              "140-141 (backslash normalise), 158-170 (drive-letter case), 186 (ideTreeAncestorChain); "
              "toPosix absent from this file. Read-only; product code not edited."),
    "OB-32": ("BLOCKED", "src_drift: window 300-339 is styled-components, no selector/sessionId",
              "D-T5 (stale anchor + semantic change): U6AdjudicationCenter now takes sessionId prop (361), "
              "filters per session (380), per-session level store centerLevelBySessionId (371/393); AgentChat "
              "passes sessionId={activeSessionId} at 1035. The registered defect no longer exists (E26 fix)."),
    "OB-33": ("BLOCKED", "src_drift: window 207-238 is canonical-model/kernel-port code, no tool enum",
              "D-T5 (stale anchor + semantic change): GOVERNANCE_AGENT_NAMES at 174 = [Homura, GN-004, Geass]; "
              "advisory/skip_human_review now present in governance prompt text (413, 421-427). Registered "
              "defect (no advisory in out-of-repo tool enum) no longer matches source."),
}


def load(name):
    p = os.path.join(EXEC, name)
    if not os.path.exists(p):
        return None
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    ledger = load_ledger()
    rows = [r for r in ledger if r.get("tier") == "可立即静态执行"]
    shards = {k: load("exec_shard_%s.json" % k) for k in ("read", "src", "test", "recalc")}
    by_id = {}
    for shard, d in shards.items():
        if not d:
            continue
        for r in d["results"]:
            r["shard"] = shard
            by_id[r["id"]] = r
    items = []
    for row in rows:
        cid = row["id"]
        r = by_id.get(cid)
        subtype = row["subtype"]
        status, evidence, wall, attribution, note, extra = "BLOCKED", None, None, None, "", {}
        if r is None:
            status, attribution = "BLOCKED", "not executed (no shard record)"
        else:
            payload = r.get("payload") or {}
            evidence = r.get("evidence_dir")
            wall = r.get("adapter_wall_s")
            if cid in ATTR:
                status, evidence_detail, attribution = ATTR[cid]
                extra["detail"] = evidence_detail
            elif subtype == "S-test":
                if (r.get("adapter_rc") not in (0,) and payload.get("timed_out")):
                    status = "UNDECIDABLE"
                elif payload and payload.get("passed") is not None:
                    ok = payload.get("exit_code") == 0 and not payload.get("failed") and not payload.get("errors")
                    status = "PASS" if ok else "FAIL"
                    extra.update({"passed": payload.get("passed"), "failed": payload.get("failed"),
                                  "errors": payload.get("errors"), "pytest_log": payload.get("log")})
                else:
                    status = "BLOCKED"
                    attribution = "adapter did not produce a recognisable payload"
            elif subtype in ("S-read", "S-src", "S-recalc"):
                status = payload.get("status", "BLOCKED")
                note = payload.get("note", "") or ""
                extra["checks"] = len(payload.get("checks") or payload.get("criterion_checks") or [])
                if payload.get("outside_writes"):
                    extra["outside_writes"] = payload["outside_writes"]
                if cid == "case35":
                    extra["exec_mode"] = "recalc_redirected_readonly"
            if cid == "case20":
                extra["criterion_checks"] = payload.get("criterion_checks")
                extra["product_red"] = payload.get("product_red")
        items.append({
            "id": cid, "type": row.get("type"), "channel": row.get("channel"),
            "subtype": subtype, "criterion": row.get("criterion"),
            "static_scope": row.get("static_scope"),
            "exec": row.get("cmd"), "status": status,
            "evidence": evidence, "wall_s": wall,
            "attribution": attribution, "note": note, "extra": extra,
        })

    counts = {}
    for it in items:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    red = load("redfirst.json")
    total_wall = round(sum((it["wall_s"] or 0) for it in items), 2)
    out = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "scope": "f24 B-07b static slice: 31 immediately-static-executable items",
        "not_executed": {"live_required": 72, "undecidable_restricted": 5},
        "counts": counts,
        "items": items,
        "redfirst": red,
        "total_case_wall_s": total_wall,
        "entry": "test_reports/_harness/test_entry_adapter.py",
        "walls": {"case_s": 120, "whole_s": 120, "step_s": 30, "stall_s": 30,
                  "rss_mb": 1024, "avail_floor_mb": 6144, "parallel": 1, "no_window": True},
        "not_claimed": ["B-07b closure", "f24 closure", "C-f24-3 status change",
                        "live 72 execution", "restricted 5 execution"],
    }
    with io.open(os.path.join(EXEC, "three_value_exec.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # markdown ledger
    lines = ["# f24 B-07b 静态切片 · 三值执行台账（31 条）", "",
             "> 执行入口：`test_reports/_harness/test_entry_adapter.py`（每案独立墙 + 证据目录）。",
             "> 本表**不宣称** B-07b / f24 闭合；**live 72 条与 restricted 5 条未执行**。", "",
             "| # | id | 子型 | 三值 | wall(s) | 证据 | 归因/备注 |", "|---:|---|---|---|---:|---|---|"]
    for i, it in enumerate(items, 1):
        note = (it["attribution"] or "") if it["status"] != "PASS" else (it["note"] or "")
        note = (it["extra"].get("detail") or note or "").replace("|", "/")
        if len(note) > 260:
            note = note[:260] + "…"
        lines.append("| %d | %s | %s | **%s** | %s | %s | %s |" % (
            i, it["id"], it["subtype"], it["status"],
            ("%.2f" % it["wall_s"]) if it["wall_s"] is not None else "—",
            "`" + (it["evidence"] or "").replace("|", "/") + "`", note))
    lines += ["", "计数：`" + json.dumps(counts, ensure_ascii=False) + "`", "",
              "红先证（两跑制）：见 `redfirst.json`（5 类判据，全部有区分力）。", ""]
    with io.open(os.path.join(EXEC, "three_value_exec.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("AGGREGATE " + json.dumps(counts, ensure_ascii=False) + " wall=" + str(total_wall))
    return 0


def load_ledger():
    with io.open(LEDGER, encoding="utf-8") as f:
        return json.load(f)["rows"]


if __name__ == "__main__":
    raise SystemExit(main())
