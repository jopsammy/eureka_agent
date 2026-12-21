"""GN-004 批 3.4 独立复算脚本（一次性审查器械，审查后可删）。"""
import json
import os
import hashlib

for f in ["human_run_2026-09-20T19-30-41.json", "human_run_2026-09-20T19-36-45.json"]:
    p = os.path.join(r"d:\eureka_agent\test_reports\bringup_frames4", f)
    rec = json.load(open(p, encoding="utf-8"))
    print("====", f, "====")
    print("env=", json.dumps(rec.get("env"), ensure_ascii=False))
    for ri, run in enumerate(rec.get("runs", [])):
        samples = run["samples"]
        life = (run["unmountWall"] - run["mountWall"]) if run["unmountWall"] else None
        first_at = {}
        for s in samples:
            rv = s["revealed"]
            if rv > 0 and rv not in first_at and s["veil"] is not None and s["veil"] < 0.02:
                first_at[rv] = s["wall"] / 1000
        seq = sorted(first_at.items())
        gaps = [round(seq[i][1] - seq[i - 1][1], 3) for i in range(1, len(seq))]
        t_lit = next((s["wall"] / 1000 for s in samples if s["veil"] is not None and s["veil"] < 0.02), None)
        t_zero = next((s["wall"] / 1000 for s in samples
                       if t_lit and s["wall"] / 1000 > t_lit and s["noise"] is not None and s["noise"] < 0.02), None)
        visible = round(t_zero - t_lit, 2) if (t_lit and t_zero) else None
        ok = (len(seq) >= 5 and min(gaps) >= 0.55 * 0.7) if gaps else False
        print("run{0} mount={1} samples={2} life={3}s".format(
            ri, run["mountDate"], len(samples), round(life / 1000, 2) if life else None))
        print("  seq=", [(n, round(t, 2)) for n, t in seq], "gaps=", gaps)
        print("  t_lit={0} t_zero={1} visible={2}".format(
            round(t_lit, 2) if t_lit else None, round(t_zero, 2) if t_zero else None, visible))
        print("  verdict(>=5 stages & min gap>=0.385)=", ok, "min_gap=", min(gaps) if gaps else None)
        rev0 = [s["wall"] / 1000 for s in samples if s["revealed"] == 0]
        print("  revealed=0 samples:", len(rev0), "last t:", round(rev0[-1], 2) if rev0 else None)
        prev = None
        jumps = []
        for s in samples:
            if prev is not None and s["revealed"] < prev:
                jumps.append((round(s["wall"] / 1000, 2), prev, s["revealed"]))
            prev = s["revealed"]
        print("  revealed regressions:", jumps)

d = r"d:\eureka_agent\modules\模块10_黑盒真相感知\dist\index.js"
data = open(d, "rb").read()
print("==== dist ====")
print("size=", len(data), "md5=", hashlib.md5(data).hexdigest().upper())
for m in [b"revealedCountAt", b"data-revealed", b"ITEM_BEAT_SEC"]:
    print("marker", m.decode(), "hits=", data.count(m))
