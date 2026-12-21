# -*- coding: utf-8 -*-
# 分层复算：逐 run 用其实测刷新率作 budget（60Hz run → 16.67ms），消除跨 run 刷新率漂移的误判
import io, json, sys
from pathlib import Path
from statistics import mean, median

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = Path(__file__).parent


def pctl(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = max(0, min(len(xs) - 1, int(round(q / 100 * (len(xs) - 1)))))
    return xs[k]


for tag in [f"A{i}" for i in range(1, 6)] + [f"B{i}" for i in range(1, 6)]:
    d = json.load(open(HERE / f"run_{tag}.json", encoding="utf-8"))
    rf = d.get("refresh") or {}
    hz = rf.get("inferred_hz")
    # raf 逐轮实测取中位（inferred_hz 可能 null 时回退 p10 多数）
    rounds_hz = [r.get("inferred_hz") for r in (rf.get("rounds") or []) if r.get("inferred_hz")]
    eff_hz = hz or (median(rounds_hz) if rounds_hz else None)
    budget = round(1000 / eff_hz, 2) if eff_hz else 8.33
    janks, janks_fixed = [], []
    for r in d.get("rounds") or []:
        seq = (r.get("present") or {}).get("sequence_ts_ms") or []
        if len(seq) < 2 or r.get("t_done_s") is None:
            continue
        gaps = [b - a for a, b in zip(seq, seq[1:]) if b >= a]
        if not gaps:
            continue
        janks.append(sum(1 for g in gaps if g > 8.33) / len(gaps))
        janks_fixed.append(sum(1 for g in gaps if g > budget) / len(gaps))
    anom = "; ".join(a[:70] for a in d.get("anomalies", []))
    notdone = [r.get("i") for r in d.get("rounds") or [] if r.get("t_done_s") is None]
    print(f"{tag}: hz={eff_hz} budget={budget} jank@8.33={round(mean(janks),3) if janks else None} "
          f"jank@budget={round(mean(janks_fixed),3) if janks_fixed else None} "
          f"notdone_rounds={notdone}")
    print(f"   anomalies: {anom[:200]}")
