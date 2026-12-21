#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
R15.5b · 全局杠杆矩阵证据抽取（只读，零 live）
输入：test_reports/r15/w1/e14/cases/c*/case.json（E14 每样本已含 metrics + longtask）
      + R13.5c / R14.5 报告口径（本脚本只做 E14 逐样本复算 + 相关性）
输出：test_reports/r15_5b/leverage_ledger.json（逐样本 + 聚合 + 相关性）
纪律：只读；不改产品/public/current-note；不跑 live。
复算：python test_reports/r15_5b/analyze_leverage.py
"""
import json, os, math, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
E14 = os.path.join(os.path.dirname(ROOT), "r15", "w1", "e14", "cases")

FIELDS = ["D_total", "A_main", "B_render", "D_commit", "D_DOM", "D_abort"]


def num(x):
    return float(x) if isinstance(x, (int, float)) else None


def pct(vals, p):
    xs = sorted(v for v in vals if v is not None)
    if not xs:
        return None
    if len(xs) == 1:
        return round(xs[0], 1)
    k = (len(xs) - 1) * (p / 100.0)
    f = math.floor(k); c = math.ceil(k)
    if f == c:
        return round(xs[int(k)], 1)
    return round(xs[f] * (c - k) + xs[c] * (k - f), 1)


def pearson(x, y):
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    n = len(pairs)
    if n < 3:
        return None
    mx = sum(a for a, _ in pairs) / n
    my = sum(b for _, b in pairs) / n
    sxx = sum((a - mx) ** 2 for a, _ in pairs)
    syy = sum((b - my) ** 2 for _, b in pairs)
    sxy = sum((a - mx) * (b - my) for a, b in pairs)
    if sxx <= 0 or syy <= 0:
        return None
    return round(sxy / math.sqrt(sxx * syy), 4)


def main():
    cases = []
    for cdir in sorted(glob.glob(os.path.join(E14, "c*"))):
        cj = os.path.join(cdir, "case.json")
        if not os.path.exists(cj):
            continue
        d = json.load(open(cj, encoding="utf-8"))
        m = d.get("metrics") or {}
        lt = d.get("longtask") or {}
        entries = lt.get("entries") or []
        dur_sum = sum(e.get("dur", 0) for e in entries if isinstance(e, dict))
        row = {
            "case": os.path.basename(cdir),
            "valid": bool(d.get("valid")),
            "sample_status": d.get("sample_status"),
            "sample_reason": d.get("sample_reason"),
            "D_total": num(m.get("D_total")),
            "A_main": num(m.get("A_main")),
            "B_render": num(m.get("B_render")),
            "D_commit": num(m.get("D_commit")),
            "D_DOM": num(m.get("D_DOM")),
            "D_abort": num(m.get("D_abort")),
            "kernel_clear_ms": num(d.get("kernel_clear_ms")),
            "lt_max_ms": num(lt.get("max_ms")),
            "lt_n": len(entries) if entries else (lt.get("n") or 0),
            "lt_sum_ms": round(dur_sum, 1),
            "route": d.get("route"),
        }
        # 逐样本恒等式与残差
        if all(row[k] is not None for k in ("D_total", "A_main", "B_render")):
            row["identity_resid"] = round(row["D_total"] - (row["A_main"] + row["B_render"]), 2)
        if all(row[k] is not None for k in ("B_render", "D_commit", "D_DOM")):
            row["brender_minus_commit_dom"] = round(row["B_render"] - (row["D_commit"] + row["D_DOM"]), 2)
        if row["D_total"] and row["D_DOM"] is not None:
            row["DOM_share"] = round(row["D_DOM"] / row["D_total"], 3)
        cases.append(row)

    valid = [r for r in cases if r["valid"]]
    allv = cases

    def dist(rows, key):
        vs = [r.get(key) for r in rows]
        return {"n": len([v for v in vs if v is not None]), "min": pct(vs, 0),
                "p50": pct(vs, 50), "p95": pct(vs, 95), "max": pct(vs, 100)}

    summary = {k: dist(valid, k) for k in
               ["D_total", "A_main", "B_render", "D_commit", "D_DOM", "D_abort",
                "kernel_clear_ms", "lt_max_ms", "lt_n", "lt_sum_ms", "DOM_share"]}

    ddom = [r.get("D_DOM") for r in valid]
    corr = {
        "D_DOM~lt_max_ms": pearson(ddom, [r.get("lt_max_ms") for r in valid]),
        "D_DOM~lt_sum_ms": pearson(ddom, [r.get("lt_sum_ms") for r in valid]),
        "D_DOM~lt_n": pearson(ddom, [r.get("lt_n") for r in valid]),
        "D_DOM~D_total": pearson(ddom, [r.get("D_total") for r in valid]),
        "D_DOM~D_commit": pearson(ddom, [r.get("D_commit") for r in valid]),
        "D_DOM~A_main": pearson(ddom, [r.get("A_main") for r in valid]),
        "D_DOM~kernel_clear_ms": pearson(ddom, [r.get("kernel_clear_ms") for r in valid]),
        "D_total~lt_max_ms": pearson([r.get("D_total") for r in valid], [r.get("lt_max_ms") for r in valid]),
    }

    out = {
        "source": "test_reports/r15/w1/e14/cases/*/case.json",
        "note": "timeOrigin 未持久化 ⇒ 精确 longtask↔epoch 对齐未复算；此处为分量账本 + 相关性（对齐结论沿用 R14.5 forensics 已证机制）",
        "n_cases_total": len(allv),
        "n_valid": len(valid),
        "summary_valid": summary,
        "correlations_valid": corr,
        "decomposition_valid_p50": {
            "D_total_p50": summary["D_total"]["p50"],
            "A_main_p50": summary["A_main"]["p50"],
            "B_render_p50": summary["B_render"]["p50"],
            "D_commit_p50": summary["D_commit"]["p50"],
            "D_DOM_p50": summary["D_DOM"]["p50"],
            "B_render_minus_(D_commit+D_DOM)_p50": pct([r.get("brender_minus_commit_dom") for r in valid], 50),
        },
        "cases_valid": valid,
        "cases_all": allv,
    }
    dst = os.path.join(ROOT, "leverage_ledger.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({k: out[k] for k in ("n_valid", "summary_valid", "correlations_valid",
                                          "decomposition_valid_p50")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
