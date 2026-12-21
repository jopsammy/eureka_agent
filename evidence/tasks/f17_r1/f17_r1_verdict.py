# -*- coding: utf-8 -*-
"""F17 R1 verdict 复算脚本（可独立复算：python f17_r1_verdict.py）

口径：
- T1' jank_ratio   = 送显帧间隔 > budget(8.33ms 标定) 的占比（逐轮，由 sequence_ts_ms 复算）
- T1' gap_p99_ms   = 送显帧间隔 p99（逐轮）
- T4' t_first_present_ms = fire→首个 DrawAndSwap 帧（事件级，trace 时钟域）
- 分臂聚合 = 逐 run 先聚合（均值），再跨 run 报 min/median/max（run 为独立单元）
- 三值判定（spec §5.5）：绿 = 两臂主判据分离（中位数带不交叠 或 交叠<25%）；红 = 不可分离且
  检出差为 0；当前不可判定 = 器械缺件导致无法判。
"""
import io
import json
import sys
from pathlib import Path
from statistics import median, mean

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = Path(__file__).parent
BUDGET_MS = 8.33  # 120Hz 标定（e1_refreshrate.json；跨 run 60Hz 漂移已在 STATUS 登记，分层解读）


def pctl(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    k = max(0, min(len(xs) - 1, int(round(q / 100 * (len(xs) - 1)))))
    return xs[k]


def round_metrics(present):
    seq = present.get("sequence_ts_ms") or []
    if len(seq) < 2:
        return None
    gaps = [b - a for a, b in zip(seq, seq[1:]) if b >= a]
    if not gaps:
        return None
    jank = sum(1 for g in gaps if g > BUDGET_MS) / len(gaps)
    return {
        "jank_ratio": round(jank, 4),
        "gap_p99_ms": round(pctl(gaps, 99), 2),
        "gap_median_ms": round(pctl(gaps, 50), 2),
        "frames_n": len(seq),
    }


def load_run(tag):
    p = HERE / f"run_{tag}.json"
    if not p.exists():
        return None
    d = json.load(open(p, encoding="utf-8"))
    rs = d.get("rounds") or []
    rounds = []
    for r in rs:
        m = round_metrics(r.get("present") or {})
        rounds.append({
            "i": r.get("i"),
            "done": r.get("t_done_s") is not None,
            "t_first_present_ms": (r.get("present") or {}).get("t_first_present_ms"),
            "reply_len": r.get("reply_len"),
            "wall_s": r.get("wall_s"),
            "sub_seen": bool(r.get("sub_seen")),
            **(m or {}),
        })
    a = d.get("asserts") or {}
    return {
        "tag": tag,
        "rounds_completed": a.get("rounds_completed"),
        "i7": [a.get("baseline_pack_ok"), a.get("final_pack_ok"),
               a.get("presented_ordered"), a.get("stored_eq_recalc")],
        "raf": a.get("raf_health_ok"),
        "window_s": a.get("window_s"),
        "rounds": rounds,
    }


def agg(runs, key, only_done=True, only_sub=False, only_nosub=False):
    per_run = []
    for r in runs:
        vals = [x.get(key) for x in r["rounds"]
                if x.get(key) is not None
                and (x["done"] or not only_done)
                and ((x["sub_seen"] and only_sub) if only_sub
                     else ((not only_sub) if only_nosub else True))]
        per_run.append(mean(vals) if vals else None)
    flat = [v for v in per_run if v is not None]
    return per_run, flat


def band(flat):
    if not flat:
        return None
    return {"min": round(min(flat), 2), "median": round(median(flat), 2),
            "max": round(max(flat), 2), "n": len(flat)}


def overlap(a_band, b_band):
    if not a_band or not b_band:
        return None
    lo = max(a_band["min"], b_band["min"])
    hi = min(a_band["max"], b_band["max"])
    if hi < lo:
        return 0.0
    a_span = a_band["max"] - a_band["min"] or 1e-9
    b_span = b_band["max"] - b_band["min"] or 1e-9
    return round(min((hi - lo) / a_span, (hi - lo) / b_span), 3)


def main():
    tags = [f"A{i}" for i in range(1, 6)] + [f"B{i}" for i in range(1, 6)]
    runs = {}
    for t in tags:
        r = load_run(t)
        if r:
            runs[t] = r
    missing = [t for t in tags if t not in runs]
    if missing:
        print(f"[WARN] 缺 run: {missing}（按可得样本计算，判定降级为'当前不可判定'如关键臂不足 3）")
    A = [runs[t] for t in tags if t in runs and t.startswith("A")]
    B = [runs[t] for t in tags if t in runs and t.startswith("B")]

    print("== 逐 run 概览 ==")
    for t in sorted(runs):
        r = runs[t]
        print(f"{t}: {r['rounds_completed']} I7={r['i7']} raf={r['raf']} win={r['window_s']}s")

    criteria = {}
    for key, label in [
        ("jank_ratio", "T1' jank_ratio（>8.33ms 占比）"),
        ("gap_p99_ms", "T1' gap_p99_ms"),
        ("t_first_present_ms", "T4' t_first_present_ms"),
        ("wall_s", "轮墙钟 wall_s"),
        ("frames_n", "送显帧数 frames_n"),
    ]:
        a_pr, a_flat = agg(A, key)
        b_pr, b_flat = agg(B, key)
        ab, bb = band(a_flat), band(b_flat)
        ov = overlap(ab, bb)
        criteria[key] = {"A": ab, "B": bb, "overlap": ov}
        print(f"\n-- {label} --")
        print(f"   A per-run: {[round(v,3) if v is not None else None for v in a_pr]}")
        print(f"   B per-run: {[round(v,3) if v is not None else None for v in b_pr]}")
        print(f"   A band: {ab}  B band: {bb}  overlap(交叠比): {ov}")

    # 主判据 = T1' jank_ratio；辅 = gap_p99 / t_first_present / frames_n
    main_ov = criteria["jank_ratio"]["overlap"]
    aux_ovs = [criteria[k]["overlap"] for k in
               ("gap_p99_ms", "t_first_present_ms", "frames_n", "wall_s")]
    print("\n== 三值判定 ==")
    if len(A) < 3 or len(B) < 3:
        verdict = "当前不可判定（样本不足：关键臂 run 数 <3）"
    elif main_ov is None:
        verdict = "当前不可判定（主判据数据缺）"
    elif main_ov < 0.25:
        verdict = "绿（可分离）：T1' jank_ratio 两臂中位数带不交叠/交叠<25%"
    else:
        sep_aux = [o for o in aux_ovs if o is not None and o < 0.25]
        verdict = (f"主判据交叠 {main_ov}——按 spec §5.5 需补样或看辅助判据；"
                   f"辅助判据分离项: {len(sep_aux)}/{len(aux_ovs)}")
    print(verdict)
    print("\n（复算：python f17_r1_verdict.py；budget=8.33ms 标定，60Hz 漂移分层见 STATUS 19:40 条目）")


if __name__ == "__main__":
    main()
