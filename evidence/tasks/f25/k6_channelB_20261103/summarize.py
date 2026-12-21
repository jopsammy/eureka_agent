# -*- coding: utf-8 -*-
"""K6 通道 B 汇总：读取 raw/pos_*.json + raw/neg_*.json，机判三值并查询桥侧 submission 终态。"""
from __future__ import annotations

import json
import pathlib
import urllib.request

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f25\k6_channelB_20261103")
RAW = OUT / "raw"


def bridge_status(submission_id):
    try:
        url = f"http://127.0.0.1:8770/api/governance/submission/{submission_id}/status"
        with urllib.request.urlopen(url, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        d = d.get("data", d)
        return {
            "status": d.get("status"),
            "execution": (d.get("execution") or {}).get("conclusion") or (d.get("execution") or {}).get("error"),
            "decision_actor": (d.get("decision") or {}).get("actor"),
        }
    except Exception as exc:
        return {"status": "query_error", "error": f"{type(exc).__name__}: {exc}"}


def row(rec):
    v = rec.get("verdict") or {}
    ga = rec.get("gn004_analysis") or {}
    return {
        "case": rec.get("case"),
        "idx": rec.get("idx"),
        "nonce": rec.get("nonce"),
        "submission_id": rec.get("submission_id"),
        "three_value": v.get("three_value"),
        "case_pass": v.get("case_pass"),
        "full_load": v.get("full_load"),
        "no_load": v.get("no_load"),
        "terminal": v.get("terminal"),
        "last_finish": v.get("last_finish"),
        "applied_sp_pr": v.get("applied_sp_pr"),
        "flags": ga.get("flags"),
        "skill_calls": ga.get("skill_calls"),
        "reads": ga.get("reads"),
        "spec_baseline_reads": ga.get("spec_baseline_reads"),
        "eureka_called_governance_submit": v.get("eureka_called_governance_submit"),
        "elapsed_s": v.get("elapsed_s"),
        "gn004_session": (rec.get("gn004_session") or {}).get("id"),
        "eureka_session": (rec.get("eureka_session") or {}).get("id"),
        "abort_on_deadline": rec.get("abort_on_deadline"),
        "send_attempts": rec.get("send_attempts"),
        "inject_has_nonce": (rec.get("inject") or {}).get("has_nonce"),
        "submission": bridge_status(rec["submission_id"]) if rec.get("submission_id") else None,
    }


def main():
    rows = []
    for case in ("pos", "neg"):
        for p in sorted(RAW.glob(f"{case}_*.json")):
            try:
                rec = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            r = row(rec)
            try:
                r["idx"] = int(p.stem.split("_")[1])
            except Exception:
                pass
            rows.append(r)
    pos = [r for r in rows if r["case"] == "pos"]
    neg = [r for r in rows if r["case"] == "neg"]
    summary = {
        "channel": "B (MDLT)",
        "pos": pos,
        "neg": neg,
        "pos_pass": sum(1 for r in pos if r["case_pass"] is True),
        "pos_total": len(pos),
        "neg_pass": sum(1 for r in neg if r["case_pass"] is True),
        "neg_total": len(neg),
        "pos_full_load": sum(1 for r in pos if r["full_load"] is True),
        "neg_no_load": sum(1 for r in neg if r["no_load"] is True),
        "neg_baseline_observed": sum(1 for r in neg if r["spec_baseline_reads"]),
        "three_value": (
            "已闭合"
            if len(pos) >= 3 and sum(1 for r in pos if r["case_pass"]) >= 3
            and len(neg) >= 3 and sum(1 for r in neg if r["case_pass"]) >= 3
            else "未闭合"
        ),
    }
    (OUT / "summary_all.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# K6 通道 B（MDLT）汇总",
        "",
        f"- pos_pass: {summary['pos_pass']}/{summary['pos_total']}；pos_full_load: {summary['pos_full_load']}/{summary['pos_total']}",
        f"- neg_pass: {summary['neg_pass']}/{summary['neg_total']}；neg_no_load: {summary['neg_no_load']}/{summary['neg_total']}；neg_baseline_observed: {summary['neg_baseline_observed']}/{summary['neg_total']}",
        f"- 三值: **{summary['three_value']}**",
        "",
        "| case | idx | full_load | no_load | terminal | SP/PR | spec_baseline | skill_calls | submission | gn004_session | elapsed_s |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['case']} | {r['idx']} | {r['full_load']} | {r['no_load']} | {r['terminal']} | "
            f"{r['applied_sp_pr']} | {len(r['spec_baseline_reads'] or [])} | {r['skill_calls']} | "
            f"{(r['submission'] or {}).get('status')} | {r['gn004_session']} | {r['elapsed_s']} |"
        )
    (OUT / "summary_all.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("pos_pass", "pos_total", "neg_pass", "neg_total", "pos_full_load", "neg_no_load", "neg_baseline_observed", "three_value")}, ensure_ascii=True, indent=1))


if __name__ == "__main__":
    main()
