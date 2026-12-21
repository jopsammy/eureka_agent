# -*- coding: utf-8 -*-
"""F17 clump 刺探轮 · burst 分析器（d/ 侧；复用 c/ 分析器口径与 az 助手，不改 c/）。

用法：
  python d_d_analyze_burst.py scan <run_json...>     # 逐轮 burst 指标（含输出 _burst_<tag>.json 到 d/）
  python d_d_analyze_burst.py redfirst               # 判据红先证（两跑制；参考例 = YG1-r1 clump / YG1-r2 normal）
  python d_d_analyze_burst.py crosscheck <tag> <rundir> [pack_prefix]  # blackbox 时间线独立核验（pack 在 rundir）

口径（本文件为唯一权威定义，记录于第二落点）：
  · delta = instrument_dump.arr 中 sse:text-delta / sse:reasoning-delta；页时钟 performance.now()；
  · 帧 = present.sequence_ts_ms（trace 钟），经 fire 锚映射到页钟（az._snap_fire_page 估计）；
  · burst600(n) = 最密 600ms 滑窗 delta 数 n；frames_in = 帧落于 [w0-50, w1+50] 数；
  · fpd600 = frames_in / n；**clump600 = (n ≥ 50 ∧ fpd600 < 0.2)**（人类指示定义；500ms 版并列用于与 c/ 对照）；
  · 附注：frames 为 Display::DrawAndSwap 送显帧——装饰动画在场时会抬升 frames_in（器械混淆项，须以 anim 采样标注）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"d:\eureka_agent\test_reports\f17_r4\c")
import f17_r4c_analyze as az  # noqa: E402

D = Path(r"d:\eureka_agent\test_reports\f17_r4\d")
D_TYPES = ("sse:text-delta", "sse:reasoning-delta")
CLUMP_N = 50
CLUMP_FPD = 0.2


def max_window(dt, width_ms):
    if not dt:
        return (0, None, None)
    best = (0, None, None)
    j = 0
    for i in range(len(dt)):
        while dt[i] - dt[j] > width_ms:
            j += 1
        cnt = i - j + 1
        if cnt > best[0]:
            best = (cnt, dt[j], dt[i])
    return best


def anchor_info(r):
    """fire 锚：snap_hist 的 pn-t*1000 最小值 + 估计离散度（≥2 点时 = max-min，反映估计可信度）。"""
    pts = [(h.get("pn"), h.get("t")) for h in (r.get("snap_hist") or [])
           if h.get("pn") and h.get("t") is not None]
    if not pts:
        return None, None, 0
    vals = [pn - t * 1000.0 for pn, t in pts]
    return min(vals), (max(vals) - min(vals) if len(vals) >= 2 else None), len(vals)


def round_metrics(r, dump):
    ft = (r.get("present") or {}).get("fire_mark_ts")
    seq = (r.get("present") or {}).get("sequence_ts_ms") or []
    fp, spread, n_pts = anchor_info(r)
    out = {"i": r.get("i"), "is_sub": r.get("is_subagent_round"),
           "t_fb": r.get("t_first_byte_s"), "t_done": r.get("t_done_s"),
           "wall": r.get("wall_s"), "reply_len": r.get("reply_len"),
           "frames_n": len(seq), "anchor_pts": n_pts, "anchor_spread_ms": spread}
    if ft is None or fp is None:
        out["skip"] = "no fire anchor"
        return out
    arr = dump.get("arr") or []
    p0 = fp - 1000.0
    p1 = fp + (r.get("wall_s") or 0) * 1000.0 + 2500.0
    dl = sorted([x for x in arr if p0 <= x[0] <= p1 and x[1] in D_TYPES], key=lambda x: x[0])
    out["deltas_n"] = len(dl)
    if not dl:
        out["skip"] = "no deltas"
        return out
    dt = [x[0] for x in dl]
    types = {}
    for x in dl:
        types[x[1][4:]] = types.get(x[1][4:], 0) + 1
    out["types"] = types
    out["span_ms"] = round(dt[-1] - dt[0], 1)
    out["first_rel_ms"] = round(dt[0] - fp, 1)
    out["last_rel_ms"] = round(dt[-1] - fp, 1)
    frames_page = sorted(fp + (t - ft) for t in seq)
    for w in (500.0, 600.0):
        n, w0, w1 = max_window(dt, w)
        f_in = len([t for t in frames_page if w0 - 50 <= t <= w1 + 50])
        key = f"w{int(w)}"
        out[key] = {"n": n, "frames_in": f_in,
                    "fpd": round(f_in / n, 3) if n else None,
                    "w_rel": [round(w0 - fp, 1), round(w1 - fp, 1)]}
    out["fpd_overall"] = round(len(seq) / len(dt), 3)
    # 装饰动画语境（anim 1Hz 采样；runK+pauK>0 = 装饰在场）——frames 混淆项标注
    w0 = out["w600"]["w_rel"][0] + fp
    w1 = out["w600"]["w_rel"][1] + fp
    anim = [a for a in (dump.get("anim") or []) if w0 - 2000 <= a[0] <= w1 + 2000]
    deco = [a for a in anim if (a[1] + a[2]) > 0]
    out["anim_ctx"] = {"samples_near": len(anim), "deco_samples_near": len(deco),
                       "deco_in_window": len([a for a in anim if w0 <= a[0] <= w1 and (a[1] + a[2]) > 0])}
    # 帧内容节奏：burst 窗内帧间隔（页钟）——区分「内容帧稀疏」vs「连续合成」
    inw = [t for t in frames_page if w0 <= t <= w1]
    gaps = [round(inw[i + 1] - inw[i], 1) for i in range(len(inw) - 1)]
    out["frames_in_burst"] = len(inw)
    out["burst_frame_gaps_ms"] = gaps[:12]
    out["is_clump600"] = bool(out["w600"]["n"] >= CLUMP_N and out["w600"]["fpd"] is not None
                              and out["w600"]["fpd"] < CLUMP_FPD)
    out["is_burst600"] = bool(out["w600"]["n"] >= CLUMP_N)
    # d/ 仪器增强（本批新 run 才有）：提交簇（updateOneBlock dispatch 时刻）与 SSE chunk 读记
    w0_abs = out["w600"]["w_rel"][0] + fp
    w1_abs = out["w600"]["w_rel"][1] + fp
    uob = dump.get("uob") or []
    if uob:
        cin = [x[0] for x in uob if w0_abs - 50 <= x[0] <= w1_abs + 50]
        out["uob_in_burst"] = len(cin)
        out["uob_in_burst_rel_ms"] = [round(t - fp, 1) for t in cin][:40]
        out["uob_round"] = len([x for x in uob if p0 <= x[0] <= p1])
        # F17 R6 / H4：commit_fpd = 窗内可见提交 / 窗内 delta 段数（提交密度新指标，
        # 免 fpd 的合成器混淆）。判据口径：洪峰轮 commit_fpd600 ≥ 0.2（= 每 5 段 ≥1 提交）。
        if out["w600"]["n"]:
            out["commit_fpd600"] = round(out["uob_in_burst"] / out["w600"]["n"], 3)
            out["commit_fpd600_target"] = round(out["uob_in_burst"] / max(1, out["w600"]["n"]), 3) >= 0.2
        # R6 揭示态口径：分帧揭示**有意**把提交拉开到帧节拍（尾拍 ≈ 批数×帧间隔），
        # +50ms 窗会漏计拉伸后的提交 ⇒ 另报 stretched 口径（尾拍 +1000ms 容纳
        # ≤120 批 × 8.3ms ≈ 1000ms）；R6 判据以 stretched 为准，双口径都留档。
        cin_s = [x[0] for x in uob if w0_abs - 50 <= x[0] <= w1_abs + 1050]
        out["uob_in_burst_stretched"] = len(cin_s)
        if out["w600"]["n"]:
            out["commit_fpd600_stretched"] = round(len(cin_s) / out["w600"]["n"], 3)
        out["reveal_tail_ms"] = round((cin_s[-1] - w1_abs), 1) if cin_s and cin_s[-1] > w1_abs else None
    reads = dump.get("reads") or []
    if reads:
        rin = [x for x in reads if w0_abs - 50 <= x[0] <= w1_abs + 50]
        out["reads_in_burst"] = {"n": len(rin), "bytes": sum(x[1] for x in rin),
                                 "max_chunk": max((x[1] for x in rin), default=0),
                                 "mean_chunk": round(sum(x[1] for x in rin) / len(rin), 1) if rin else None}
    return out


def scan(path):
    rec = az.load(path)
    dump = rec.get("instrument_dump") or {}
    label = Path(path).stem
    out = {"file": str(path), "tag": rec.get("tag"), "label": label,
           "selfcheck": {
               "dump_present": bool(dump and not dump.get("__missing__") and not dump.get("__err__")),
               "arr_n": len(dump.get("arr") or []), "anim_n": len(dump.get("anim") or []),
               "instrument_install": bool((rec.get("instrument_install") or {}).get("ok")),
               "raf_healthy": bool((rec.get("refresh") or {}).get("raf_healthy")),
           },
           "rounds": []}
    for r in rec.get("rounds", []):
        out["rounds"].append(round_metrics(r, dump))
    return out


def print_scan(out):
    sc = out["selfcheck"]
    print(f"== {out['label']} selfcheck: dump={sc['dump_present']} arr={sc['arr_n']} anim={sc['anim_n']} "
          f"inst={sc['instrument_install']} raf={sc['raf_healthy']}")
    for m in out["rounds"]:
        if m.get("skip"):
            print(f"  r{m['i']} sub={m['is_sub']} SKIP: {m['skip']}")
            continue
        w6, w5 = m["w600"], m["w500"]
        a = m["anim_ctx"]
        extra = ""
        if "uob_in_burst" in m:
            extra += f" | uob_burst={m['uob_in_burst']} uob_round={m['uob_round']}"
        if "reads_in_burst" in m:
            rb = m["reads_in_burst"]
            extra += f" | reads_burst n={rb['n']} max={rb['max_chunk']} mean={rb['mean_chunk']}"
        print(f"  r{m['i']} sub={m['is_sub']} del={m['deltas_n']} {m['types']} span={m['span_ms']}ms "
              f"first={m['first_rel_ms']} last={m['last_rel_ms']} | w600 n={w6['n']} fr={w6['frames_in']} "
              f"fpd={w6['fpd']} {'CLUMP' if m['is_clump600'] else ''} | w500 n={w5['n']} fr={w5['frames_in']} "
              f"fpd={w5['fpd']} | frames_burst={m['frames_in_burst']} gaps={m['burst_frame_gaps_ms'][:6]} "
              f"| anim_near={a['samples_near']} deco={a['deco_samples_near']}/{a['deco_in_window']} "
              f"| anchor_pts={m['anchor_pts']} spread={m['anchor_spread_ms']}{extra}")


def redfirst():
    """两跑制（红先证）：RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言。"""
    res = {"items": {}}
    yg1 = scan(r"d:\eureka_agent\test_reports\f17_r4\c\run_YG1.json")
    r1 = next(m for m in yg1["rounds"] if m["i"] == 1)
    r2 = next(m for m in yg1["rounds"] if m["i"] == 2)
    # GREEN：正向断言（参考例区分；含 d/ 批新参考例 YD2-r1）
    yd2 = scan(r"d:\eureka_agent\test_reports\f17_r4\d\run_YD2.json")
    y1 = next(m for m in yd2["rounds"] if m["i"] == 1)
    y2 = next(m for m in yd2["rounds"] if m["i"] == 2)
    try:
        assert r1["is_clump600"] is True and r2["is_clump600"] is False
        assert y1["is_clump600"] is True and y2["is_clump600"] is False
        res["items"]["green_discriminates"] = {"ok": True,
            "YG1r1": {"n": r1["w600"]["n"], "fpd": r1["w600"]["fpd"]},
            "YG1r2": {"n": r2["w600"]["n"], "fpd": r2["w600"]["fpd"]},
            "YD2r1": {"n": y1["w600"]["n"], "fpd": y1["w600"]["fpd"]},
            "YD2r2": {"n": y2["w600"]["n"], "fpd": y2["w600"]["fpd"]}}
    except AssertionError as e:
        res["items"]["green_discriminates"] = {"ok": False, "err": str(e)}
    # RED：反事实断言——「正常轮 r2 是 clump」必须断言失败（两 run 各试）
    for name, rr in (("yg1", r2), ("yd2", y2)):
        try:
            assert rr["is_clump600"] is True, f"{name}-r2 非 clump"
            res["items"][f"red_counterfactual_{name}"] = {"ok": False,
                "why": "反事实断言未触发 AssertionError（判据可疑）"}
        except AssertionError:
            res["items"][f"red_counterfactual_{name}"] = {"ok": True,
                "why": "期望的 AssertionError 已触发（判据非恒真）"}
    # RED2：窗口探针本身——「r2 的 600ms 窗 ≥50 deltas」必须失败
    try:
        assert r2["w600"]["n"] >= CLUMP_N, "r2 窗未达 50"
        res["items"]["red_window_probe"] = {"ok": False, "why": "未触发 AssertionError"}
    except AssertionError:
        res["items"]["red_window_probe"] = {"ok": True, "why": "期望的 AssertionError 已触发",
                                            "r2_w600_n": r2["w600"]["n"]}
    # 合成反例（判据对合成正常/合成 clump 的区分力）
    syn_norm = [i * 500.0 for i in range(30)]          # 30 deltas / 14.5s：最密 600ms = 2
    syn_clump = [i * 5.0 for i in range(100)]           # 100 deltas / 495ms：最密 600ms = 100
    res["items"]["synth"] = {
        "norm_w600": max_window(syn_norm, 600.0)[0],
        "clump_w600": max_window(syn_clump, 600.0)[0],
        "ok": max_window(syn_norm, 600.0)[0] < CLUMP_N <= max_window(syn_clump, 600.0)[0]}
    (D / "_burst_redfirst.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def crosscheck(tag, rundir, pack_prefix="pack"):
    """blackbox 时间线独立核验：从 pack_<tag>_rN（累计快照）差分出每轮事件，取 stream 聚合行
    （×N · 跨度）与 tee 到达簇对照；span 差 ≤ 3s 视为同源一致（时间线 atMs 为 1s 桶近似）。"""
    import re
    rundir = Path(rundir)
    packs = sorted([p for p in rundir.glob(f"{pack_prefix}_{tag}_r*") if p.is_dir()],
                   key=lambda p: int(re.sub(r"\D", "", p.name.split("_r")[-1]) or 0))
    def load_tl(p):
        g = list(p.glob("blackbox_*/timeline.jsonl"))
        if not g:
            return None
        return [json.loads(ln) for ln in open(g[0], encoding="utf-8") if ln.strip()]
    out = {"tag": tag, "rounds": []}
    prev_max_seq = -1
    for p in packs:
        tl = load_tl(p)
        if tl is None:
            out["rounds"].append({"pack": p.name, "err": "no timeline"})
            continue
        evs = [x for x in tl if not x.get("kind") and isinstance(x.get("seq"), int)]
        new = [x for x in evs if x["seq"] > prev_max_seq]
        prev_max_seq = max([x["seq"] for x in evs] or [prev_max_seq])
        streams = [x for x in new if x.get("type") == "stream"]
        steps_end = [x for x in new if x.get("type") == "session.next.step.ended"]
        out["rounds"].append({
            "pack": p.name,
            "streams": [{"atMs": s.get("atMs"), "summary": s.get("summary")} for s in streams],
            "step_ended": [{"atMs": s.get("atMs"), "summary": s.get("summary")} for s in steps_end],
        })
    (D / f"_burst_crosscheck_{tag}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if cmd == "scan":
        outs = []
        for p in sys.argv[2:]:
            o = scan(p)
            print_scan(o)
            outs.append(o)
        if outs:
            (D / "_burst_scan_last.json").write_text(json.dumps(outs, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0
    if cmd == "redfirst":
        redfirst()
        return 0
    if cmd == "crosscheck":
        crosscheck(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "pack")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
