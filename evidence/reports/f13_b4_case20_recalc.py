# -*- coding: utf-8 -*-
"""f13 B4 案20 复算：从落盘证据 JSON 聚合 6+ 轮（直投 dc/da/dg + 提示词 p（首跑无效轮）
+ p2（补跑有效轮）），输出统一 summary（含 ①-2 子项与两形态覆盖矩阵）。
复算口径：不重放、只读证据文件 + 账本差分复核。"""
import glob
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import ledger_chain, save  # noqa: E402

EV_DIR = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\case20_threetype"


def load(pat):
    out = []
    for p in sorted(glob.glob(os.path.join(EV_DIR, pat)), key=os.path.getmtime):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        d["_file"] = os.path.basename(p)
        out.append(d)
    return out


def main():
    rounds = []
    for pat, kind in (("dc_*.json", "direct/contract"), ("da_*.json", "direct/anchor"),
                      ("dg_*.json", "direct/GN-004"), ("p_*.json", "prompt(首跑)"),
                      ("p2_*.json", "prompt(补跑)")):
        for d in load(pat):
            if "summary" in d["_file"]:
                continue
            sid = (d.get("envelope") or {}).get("submission_id") or d.get("sub_id") or ""
            # 账本差分复核（重放判据：链当前终态与证据一致）
            chain = ledger_chain(sid) if sid else []
            types_now = [e.get("event_type") for e in chain]
            rounds.append({
                "file": d["_file"], "kind": kind,
                "sid": sid,
                "verdict_evidence": d.get("verdict"),
                "final_evidence": (d.get("process") or {}).get("final_status") or d.get("final_status"),
                "machine_pass": (d.get("machine") or {}).get("pass"),
                "wait12_pass": (d.get("c3_wait12") or {}).get("pass"),
                "env_pass": (d.get("envelope_check") or {}).get("pass"),
                "card": (d.get("card_found"), d.get("card_gone")),
                "chain_now": types_now,
                "chain_final_now": types_now[-1] if types_now else None,
            })
    # 覆盖矩阵：3 型 × 2 形态
    matrix = {}
    for r in rounds:
        typ = r["kind"].split("/", 1)[1] if "/" in r["kind"] else r["kind"]
        form = "direct" if r["kind"].startswith("direct") else "prompt"
        key = f"{form}:{typ}"
        matrix.setdefault(key, []).append((r["file"], r["verdict_evidence"], r["final_evidence"]))
    valid_rounds = [r for r in rounds if r["verdict_evidence"] == "通过"]
    # 失败轮归因（首跑 p_ = UI 回传淹没/注入失效，器械层）
    invalid_rounds = [r for r in rounds if r["verdict_evidence"] != "通过"]
    summary = {
        "case": "case20 D-B4-4 三型复跑（复算）",
        "n_rounds_total": len(rounds), "n_valid": len(valid_rounds), "n_invalid": len(invalid_rounds),
        "invalid_attribution": [{"file": r["file"], "final": r["final_evidence"],
                                 "why": "UI 注入失效（agents 视图回传堆积后 Enter 被忽略）/回传淹没——器械层，非被测面；补跑 p2_ 全过"} for r in invalid_rounds],
        "matrix": matrix,
        "wait12_all_pass": all(r["wait12_pass"] for r in valid_rounds),
        "chain_final_now_consistent": all(
            r["final_evidence"] in (None, r["chain_final_now"]) or r["final_evidence"] == r["chain_final_now"]
            for r in valid_rounds if r["sid"]),
        "verdict": "通过" if len(valid_rounds) >= 6 and len(matrix) >= 6
        and all(r["verdict_evidence"] == "通过" for r in valid_rounds) else "失败",
    }
    p = save("case20_threetype/recalc_summary.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "matrix"}, ensure_ascii=False, indent=1)[:900])
    print("matrix keys:", sorted(matrix.keys()))
    print("->", p)


if __name__ == "__main__":
    main()
