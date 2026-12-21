# -*- coding: utf-8 -*-
"""F17 clump 刺探轮 · 阶段1：既有 R4C 数据深勘（YG1/YOFF 的 r1 极端 clump 原始证据）。

目的：
  1) 用原始 instrument_dump/arr/anim/present 重算 r1 窗口——确认 98/85 deltas 与 4 帧不是分析层假象；
  2) 检查 dart：delta 到达簇的构成（text/reasoning）、时长、与帧停顿的对齐；
  3) 器械自检：snap_hist/t0/now/arr_all/anim 非空、时钟域一致（pn vs t 线性拟合残差）；
  4) 对照：R4C 所有 Y run + R3/R2 的 Y run（若有同类数据）逐轮 burst 表。
只读；输出打印 + 落 d_dive_existing.json。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"d:\eureka_agent\test_reports\f17_r4\c")
import f17_r4c_analyze as az  # noqa: E402  (az 自带 stdout utf-8 包装)

C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
R3 = Path(r"d:\eureka_agent\test_reports\f17_r3")
R2 = Path(r"d:\eureka_agent\test_reports\f17_r2")
OUT = Path(r"d:\eureka_agent\test_reports\f17_r4\d")

D_TYPES = ("sse:text-delta", "sse:reasoning-delta")


def max_window(dt, width_ms):
    """最大密度滑窗 → (cnt, w0, w1)。"""
    best = (0, None, None)
    j = 0
    for i in range(len(dt)):
        while dt[i] - dt[j] > width_ms:
            j += 1
        cnt = i - j + 1
        if cnt > best[0]:
            best = (cnt, dt[j], dt[i])
    return best


def round_dive(rec, r, dump):
    fire_ts = (r.get("present") or {}).get("fire_mark_ts")
    seq = (r.get("present") or {}).get("sequence_ts_ms") or []
    fire_page = az._snap_fire_page(r)
    out = {"i": r.get("i"), "is_sub": r.get("is_subagent_round"),
           "t_fb": r.get("t_first_byte_s"), "t_done": r.get("t_done_s"),
           "wall": r.get("wall_s"), "reply_len": r.get("reply_len"),
           "polls": r.get("polls"),
           "cdp_poll_slow": [x for x in (r.get("cdp_poll_log") or []) if len(x) >= 2 and x[1] > 1.0],
           "snap_n": len(r.get("snap_hist") or []),
           "frames_n_present": len(seq)}
    if fire_ts is None or fire_page is None:
        out["err"] = "no fire_ts/fire_page"
        return out
    p0 = fire_page - 1000.0
    p1 = fire_page + (r.get("wall_s") or 0) * 1000.0 + 2500.0
    arr = dump.get("arr") or []
    deltas = sorted([x for x in arr if p0 <= x[0] <= p1 and x[1] in D_TYPES], key=lambda x: x[0])
    dt = [x[0] for x in deltas]
    out["deltas_n_win"] = len(dt)
    if dt:
        out["deltas_by_type"] = {}
        for x in deltas:
            out["deltas_by_type"][x[1]] = out["deltas_by_type"].get(x[1], 0) + 1
        out["delta_span_ms"] = round(dt[-1] - dt[0], 1)
        out["delta_first_rel_fire_ms"] = round(dt[0] - fire_page, 1)
        out["delta_last_rel_fire_ms"] = round(dt[-1] - fire_page, 1)
        for w in (300.0, 500.0, 600.0, 1000.0):
            cnt, w0, w1 = max_window(dt, w)
            out[f"d{w:.0f}"] = {"cnt": cnt, "w": [round(w0 - fire_page, 1), round(w1 - fire_page, 1)]}
        # 主窗 = 500ms
        cnt, w0, w1 = max_window(dt, 500.0)
        frames_page = sorted(fire_page + (t - fire_ts) for t in seq)
        f_in = [t for t in frames_page if w0 - 50 <= t <= w1 + 50]
        out["burst500_frames"] = len(f_in)
        out["burst500_fpd"] = round(len(f_in) / cnt, 3) if cnt else None
        # 帧前后缺口：窗口前最后帧 / 窗口后第一帧
        before = [t for t in frames_page if t < w0]
        after = [t for t in frames_page if t > w1]
        out["frame_gap_around_burst_ms"] = {
            "last_frame_before": round(before[-1] - fire_page, 1) if before else None,
            "first_frame_after": round(after[0] - fire_page, 1) if after else None,
        }
        # 全程帧缺口最大者（rel fire）
        if len(frames_page) >= 2:
            gaps = [(round(frames_page[i + 1] - frames_page[i], 1), round(frames_page[i] - fire_page, 1),
                     round(frames_page[i + 1] - fire_page, 1)) for i in range(len(frames_page) - 1)]
            gaps.sort(reverse=True)
            out["top_frame_gaps_ms"] = gaps[:5]
    # 全轮 fpd（与分析脚本口径一致：帧/全部 delta）
    if dt:
        out["fpd_overall"] = round(len(seq) / len(dt), 3)
    # snap_hist 首尾（时钟拟合 + 完成相位）
    sh = r.get("snap_hist") or []
    if sh:
        out["snap_head"] = [{k: h.get(k) for k in ("t", "n", "st", "pn")} for h in sh[:3]]
        out["snap_tail"] = [{k: h.get(k) for k in ("t", "n", "st", "pn")} for h in sh[-3:]]
    return out


def run_dive(path, label):
    rec = az.load(path)
    dump = rec.get("instrument_dump") or {}
    res = {"label": label, "path": str(path),
           "selfcheck": {
               "dump_present": bool(dump and not dump.get("__missing__") and not dump.get("__err__")),
               "arr_n": len(dump.get("arr") or []),
               "anim_n": len(dump.get("anim") or []),
               "t0": dump.get("t0"), "now": dump.get("now"),
               "errs": (dump.get("errs") or [])[:5],
           },
           "rounds": []}
    if not res["selfcheck"]["dump_present"]:
        return res
    for r in rec.get("rounds", []):
        res["rounds"].append(round_dive(rec, r, dump))
    return res


def scan_dir(d, pat="run_Y*.json"):
    out = []
    for p in sorted(Path(d).glob(pat)):
        rec = az.load(p)
        if not (rec.get("instrument_dump") or {}).get("arr"):
            continue
        for r in rec.get("rounds", []):
            pr = r.get("present") or {}
            if not pr.get("sequence_ts_ms"):
                continue
            fire_ts = pr.get("fire_mark_ts")
            fp = az._snap_fire_page(r)
            if fire_ts is None or fp is None:
                continue
            arr = (rec["instrument_dump"].get("arr") or [])
            p0 = fp - 1000.0
            p1 = fp + (r.get("wall_s") or 0) * 1000.0 + 2500.0
            dt = sorted(x[0] for x in arr if p0 <= x[0] <= p1 and x[1] in D_TYPES)
            if not dt:
                continue
            cnt, w0, w1 = max_window(dt, 500.0)
            frames_page = sorted(fp + (t - fire_ts) for t in pr["sequence_ts_ms"])
            f_in = len([t for t in frames_page if w0 - 50 <= t <= w1 + 50])
            out.append({"run": str(p.name), "i": r.get("i"), "is_sub": r.get("is_subagent_round"),
                        "del": len(dt), "max500": cnt, "frames_in": f_in,
                        "fpd500": round(f_in / cnt, 3) if cnt else None,
                        "fpd_overall": round(len(frames_page) / len(dt), 3)})
    return out


def main():
    res = {"yg1": run_dive(C / "run_YG1.json", "YG1"), "yoff": run_dive(C / "run_YOFF.json", "YOFF")}
    res["scan_r4c"] = scan_dir(C)
    res["scan_r3"] = scan_dir(R3)
    res["scan_r2"] = scan_dir(R2)
    (OUT / "d_dive_existing.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    for key in ("yg1", "yoff"):
        r = res[key]
        print(f"\n=== {r['label']} selfcheck: {json.dumps(r['selfcheck'], ensure_ascii=False)}")
        for rd in r["rounds"]:
            line = (f" r{rd['i']} sub={rd['is_sub']} done={rd['t_done']} wall={rd['wall']} "
                    f"reply={rd['reply_len']} del={rd.get('deltas_n_win')} span={rd.get('delta_span_ms')}ms "
                    f"d300={rd.get('d300', {}).get('cnt')} d500={rd.get('d500', {}).get('cnt')} "
                    f"d600={rd.get('d600', {}).get('cnt')} d1000={rd.get('d1000', {}).get('cnt')} "
                    f"burstfpd={rd.get('burst500_fpd')} overall={rd.get('fpd_overall')}")
            print(line)
            if rd["i"] == 1 and "d500" in rd:
                print("   delta_by_type:", rd.get("deltas_by_type"),
                      "first_rel:", rd.get("delta_first_rel_fire_ms"),
                      "last_rel:", rd.get("delta_last_rel_fire_ms"))
                print("   d500w:", rd["d500"]["w"], "frames_in:", rd["burst500_frames"],
                      "gap_around:", rd.get("frame_gap_around_burst_ms"))
                print("   top_frame_gaps:", rd.get("top_frame_gaps_ms"))
                print("   cdp_poll_slow:", rd.get("cdp_poll_slow"))
                print("   snap_head:", rd.get("snap_head"))
                print("   snap_tail:", rd.get("snap_tail"))
    print("\n=== scan r4c (all Y runs):")
    for x in res["scan_r4c"]:
        print(" ", x)
    print("\n=== scan r3:", res["scan_r3"][:30])
    print("\n=== scan r2:", res["scan_r2"][:30])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
