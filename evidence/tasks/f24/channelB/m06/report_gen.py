"""Generate Markdown fragments for selfcheck_audit.md from audit_result.json."""
import json
from pathlib import Path

BASE = Path(r"D:\eureka_agent\test_reports\f24\channelB")
OUT = BASE / "m06"


def main():
    parsed = json.loads((OUT / "parsed.json").read_text(encoding="utf-8"))
    res = json.loads((OUT / "audit_result.json").read_text(encoding="utf-8"))
    chan = {e["id"]: e["channel"] for e in parsed["behavioral"]}

    lines = ["| # | id | 通道 | 映射路径 | 路径执行态 | 审计状态 | 归因 |", "|---:|---|---|---|---|---|---|"]
    for i, r in enumerate(res["mapping"]["rows"], 1):
        ps = ", ".join(f"{p}:{s}" for p, s in r["path_status"].items()) or "—"
        mp = ", ".join(r["mapped_paths"]) or "—"
        lines.append(f"| {i} | `{r['id']}` | {chan.get(r['id'],'?')} | {mp} | {ps} | {r['status']} | {r['attribution']} |")
    (OUT / "coverage_matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    sc = ["| 案 | 组 | 自检类 | 结论 | 证据 |", "|---|---|---|---|---|"]
    for c in res["selfcheck"]["cases"]:
        sc.append(f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} |")
    (OUT / "selfcheck_table.md").write_text("\n".join(sc) + "\n", encoding="utf-8")

    rd = ["| 案 | RED/GREEN 两跑 | 证据 | RED 条数 | GREEN 条数 |", "|---|---|---|---:|---:|"]
    for c in res["redproof"]["cases"]:
        rd.append(f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} |")
    (OUT / "redproof_table.md").write_text("\n".join(rd) + "\n", encoding="utf-8")

    groups = {}
    for r in res["mapping"]["rows"]:
        if r["status"] in ("unexecuted", "uncovered_new_path", "undecidable_restricted"):
            groups.setdefault(r["status"], []).append(r["id"])
    gl = ["| 归因 | 条数 | id |", "|---|---:|---|"]
    for k in ("unexecuted", "uncovered_new_path", "undecidable_restricted"):
        ids = groups.get(k, [])
        gl.append(f"| {k} | {len(ids)} | {', '.join(f'`{x}`' for x in ids)} |")
    (OUT / "uncovered_groups.md").write_text("\n".join(gl) + "\n", encoding="utf-8")

    print("wrote coverage_matrix.md / selfcheck_table.md / redproof_table.md / uncovered_groups.md")


if __name__ == "__main__":
    main()
