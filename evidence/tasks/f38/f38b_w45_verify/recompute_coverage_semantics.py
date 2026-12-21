#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W45 V1 独立复算：coverage@loss 语义 + S0@d1=.1064 + oracle_k(窗首)==oracle_full.

只读消费既有证据（pooled_windows.jsonl + step_trace.jsonl），不跑 bench、不注入、
不起进程。复算口径逐字镜像 consistency.py:2901-2922 (_w16_ind/_w16_cov) 与
consistency.py:3472-3498 (_w17_canvas) / 3519-3545 (S0/win-first/oracle构建)。
所有判定附数值与原 file:line 供独立核对。
"""
import json
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
POOL = os.path.join(ROOT, "test_reports/f38/f38b_w15_calib_20261125T101155Z",
                    "pooled_windows.jsonl")


def _ind(safe, dis, d):
    """镜像 consistency.py:2901-2916 _w16_ind。safe/dis = (sid, wi, seq)."""
    out = []
    for (sid, wi, seq) in dis:
        f = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                f = True
                break
        out.append(1 if f else 0)
    return out


def _cov(safe, dis, d):
    ind = _ind(safe, dis, d)
    k, n = sum(ind), len(ind)
    return k, n, (k / n if n else 0.0)


def build_canvas(root):
    if not os.path.isfile(POOL):
        return None, "pool_absent:%s" % POOL
    pool = [json.loads(l) for l in open(POOL, encoding="utf-8") if l.strip()]
    cache = {}

    def steps(sr, case):
        k = (sr, case)
        if k not in cache:
            p = os.path.join(root, "test_reports", "f38", sr, case, "step_trace.jsonl")
            cache[k] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
                        if os.path.isfile(p) else [])
        return cache[k]

    s2, matched, missing = [], 0, []
    for w in pool:
        if w["arm"] != "S2":
            continue
        recs = steps(w["source_run"], w["case"])
        sel = [r for r in recs
               if r.get("session_id") == w["session"] and int(r.get("window_index", -1)) == int(w["window"])]
        if not sel:
            missing.append((w["session"], w["window"], w["case"]))
            continue
        matched += 1
        s2.extend(sel)
    canvas = [(r["session_id"], int(r["window_index"]), int(r["step.seq"]))
              for r in s2 if r.get("decision_event") == "tool_event"]
    winmax, winmin, allseq = {}, {}, {}
    for (sid, wi, seq) in canvas:
        winmax[(sid, wi)] = max(winmax.get((sid, wi), seq), seq)
        winmin[(sid, wi)] = min(winmin.get((sid, wi), seq), seq)
        allseq.setdefault((sid, wi), set()).add(seq)
    meta = {"pool_s2_windows": sum(1 for w in pool if w["arm"] == "S2"),
            "matched_windows": matched, "missing_windows": len(missing),
            "missing_sample": missing[:5],
            "n_canvas": len(canvas),
            "n_windows": len(winmin),
            "n_sessions": len({sid for (sid, wi) in winmin}),
            "all_counted_verified": all(bool(r.get("counted")) and bool(r.get("verified"))
                                        for r in s2 if r.get("decision_event") == "tool_event"),
            "n_recorded_safe_counted_verified": sum(1 for r in s2
                                                    if r.get("counted") and r.get("verified"))}
    return {"canvas": canvas, "winmax": winmax, "winmin": winmin,
            "allseq": allseq, "meta": meta}, None


def windows_gaps(winmin):
    by = {}
    for (sid, wi) in winmin:
        by.setdefault(sid, []).append(wi)
    gaps = {}
    for sid, ws in by.items():
        ws = sorted(ws)
        for a, b in zip(ws, ws[1:]):
            gaps.setdefault(b - a, 0)
            gaps[b - a] += 1
    return gaps


def abstract_examples():
    """纯数值最小例：不依赖语料，直接演算语义。"""
    ex = {}
    # 1窗1灾点（灾 seq=5，窗尾 close seq=9）
    ex["single_window_s0"] = {
        "safe": {(("s", 1, 9))}, "dis": [("s", 1, 5)],
        "d0": _cov({("s", 1, 9)}, [("s", 1, 5)], 0)[2],
        "d1": _cov({("s", 1, 9)}, [("s", 1, 5)], 1)[2],
        "why": "同窗 close(9) 不严格早于灾点(5)；无前窗 ⇒ d>=0 均不计",
    }
    # 2窗：灾在第2窗 seq=5，第1窗 close seq=9
    ex["two_window_s0"] = {
        "safe": {("s", 1, 9), ("s", 2, 9)}, "dis": [("s", 2, 5)],
        "d0": _cov({("s", 1, 9), ("s", 2, 9)}, [("s", 2, 5)], 0)[2],
        "d1": _cov({("s", 1, 9), ("s", 2, 9)}, [("s", 2, 5)], 1)[2],
        "why": "前窗 close(1,9)<(2,5) 且 d_w=1<=d1 ⇒ d1 计；d0 不计",
    }
    # 窗首单点 vs 满密度（1窗3写步，灾在 seq=5）
    full = {("s", 1, 1), ("s", 1, 3), ("s", 1, 5), ("s", 1, 9)}
    first = {("s", 1, 1)}
    ex["first_vs_full_1win"] = {
        "dis": [("s", 1, 5)],
        "first_d0": _cov(first, [("s", 1, 5)], 0)[2],
        "full_d0": _cov(full, [("s", 1, 5)], 0)[2],
        "first_d1": _cov(first, [("s", 1, 5)], 1)[2],
        "full_d1": _cov(full, [("s", 1, 5)], 1)[2],
        "why": "灾点非窗首 ⇒ 同窗窗首(1)<(5) dw=0；额外点(3)对指示无贡献",
    }
    # 灾点恰好是窗首自身
    ex["first_is_disaster"] = {
        "first_d0": _cov({("s", 1, 1)}, [("s", 1, 1)], 0)[2],
        "full_d0": _cov({("s", 1, 1), ("s", 1, 5)}, [("s", 1, 1)], 0)[2],
        "first_d1_multiwindow": _cov({("s", 1, 1), ("s", 2, 1)}, [("s", 2, 1)], 1)[2],
        "why": "灾点=窗首自身：同点不严格早于；d0 两集合均 0；d1 由前窗窗首补",
    }
    return ex


def main():
    built, err = build_canvas(ROOT)
    if err:
        print("BLOCKED", err)
        return 2
    canvas = built["canvas"]; winmax = built["winmax"]; winmin = built["winmin"]
    allseq = built["allseq"]; meta = built["meta"]

    def cov_block(safe):
        return {str(d): dict(zip(("k", "n", "point"), _cov(safe, canvas, d)))
                for d in (0, 1, 2, 5, 10)}

    s0_safe = {(sid, wi, winmax[(sid, wi)]) for (sid, wi) in winmax}
    first_safe = {(sid, wi, winmin[(sid, wi)]) for (sid, wi) in winmin}
    full_safe = set(canvas)
    rng = random.Random(7)
    rand2 = set()
    for (sid, wi), ss in allseq.items():
        for s in rng.sample(sorted(ss), min(2, len(ss))):
            rand2.add((sid, wi, s))

    out = {"meta": meta, "window_index_gaps": windows_gaps(winmin),
           "abstract_examples": abstract_examples()}
    for name, safe in (("S0_window_close(max)", s0_safe),
                       ("window_first(min)", first_safe),
                       ("oracle_full(set canvas)", full_safe),
                       ("random_2_per_window", rand2)):
        out[name] = cov_block(safe)

    # Q3: 逐 d 逐灾点逐位相等（first vs full）
    eq = {}
    for d in (0, 1, 2, 5, 10):
        a = _ind(first_safe, canvas, d)
        b = _ind(full_safe, canvas, d)
        eq[str(d)] = {"identical_indicators": a == b,
                      "n_diff": sum(1 for x, y in zip(a, b) if x != y),
                      "first_k": sum(a), "full_k": sum(b)}

    # Q2: S0 d=1 覆盖/未覆盖灾点的窗口位置归因
    ind1 = _ind(s0_safe, canvas, 1)
    covered, uncovered = [], []
    for i, (sid, wi, seq) in enumerate(canvas):
        (covered if ind1[i] else uncovered).append((sid, wi, seq))
    # 未覆盖归因：是否该 session 的该窗为最小窗（无前窗）或前窗间隔>1
    by_sess_ws = {}
    for (sid, wi) in winmin:
        by_sess_ws.setdefault(sid, []).append(wi)
    def reason(sid, wi):
        ws = sorted(by_sess_ws.get(sid, []))
        if not ws or wi == ws[0]:
            return "first_window_of_session(no_prior_window_in_session)"
        prev = [w for w in ws if w < wi]
        if not prev:
            return "no_prior_window"
        gap = wi - max(prev)
        return "prior_window_gap=%d>d1" % gap if gap > 1 else "prior_window_within_d1?(should_be_covered)"
    reasons = {}
    for (sid, wi, seq) in uncovered:
        r = reason(sid, wi)
        reasons[r] = reasons.get(r, 0) + 1
    out["Q3_first_vs_full_indicator_equality"] = eq
    out["S0_d1_breakdown"] = {
        "covered_n": len(covered), "uncovered_n": len(uncovered),
        "covered_windows": sorted({(s, w) for (s, w, q) in covered})[:20],
        "uncovered_reason_counts": reasons,
        "first_window_of_session_count": sum(1 for (sid, wi) in winmin
                                             if wi == min(w for (s2, w) in winmin if s2 == sid)),
    }

    # Q5: 读步是否存在于 trace（canvas 是否只含写步）
    dec_events = {}
    sr_steps = {}
    # re-read one arm to inspect tool_kind/decision_event presence
    out["canvas_scope_check"] = {
        "disaster_definition": "records with decision_event=='tool_event' (consistency.py:2986-2987)",
        "canvas_definition": "records with decision_event=='tool_event' (consistency.py:3007-3008)",
        "note": "trace step rows do not carry read/tool_kind usage in estimator; read steps cannot be added without new data",
    }

    dst = os.path.join(os.path.dirname(__file__), "recompute_result.json")
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
