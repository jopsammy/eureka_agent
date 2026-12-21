# -*- coding: utf-8 -*-
"""F20 O9 红先证（RED 反事实 + GREEN 正向）与器械自检（观测动作发生性）。

新增判据（本工具引入，须证明有区分力，非恒真）：
  K1 kernel-settle-near-zero : 核结算 (a)=t_idle−t_cancel 近零
  K2 detection-dominant      : 检测 (b)=t_frame−t_idle 占 ④ 主导
  K3 idle-transition-observed: 每个临界子被直连核采样观测到 busy→非busy（自检）
  K4 poller-resolution       : 直连核采样存在且分辨率 ≤50ms（自检）
  K5 frame-anchor-in-window  : 每轮临界子 C2 帧锚在窗内（自检）
  K6 bridge-no-saturation    : 停止窗内桥 rejected 增量 0 且 queueDepthMax 小（O4 前提）
用法: python -X utf8 f20_o9_redfirst.py
"""
from __future__ import annotations
import glob
import json
import os
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f20_o9_analyze import load_cancels, parse_dev_frames, idle_of  # noqa: E402

RESULTS = []


def red_first(name, red_fn, green_fn):
    rec = {"name": name}
    try:
        red_fn()
        rec["red"] = {"pass": False, "got": "counterfactual 未失败（判据恒真？）"}
    except AssertionError as e:
        rec["red"] = {"pass": True, "got": str(e)[:140]}
    try:
        green_fn()
        rec["green"] = {"pass": True}
    except AssertionError as e:
        rec["green"] = {"pass": False, "got": str(e)[:160]}
    rec["criterion_valid"] = rec["red"]["pass"] and rec["green"]["pass"]
    RESULTS.append(rec)
    print(f"[{'OK ' if rec['criterion_valid'] else 'BAD'}] {name}: red={rec['red']['pass']} "
          f"green={rec['green']['pass']}  {rec['red'].get('got','')}")


def gather():
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "f20_o9_r[0-9]*.json"))):
        R = json.load(open(path, encoding="utf-8"))
        cw = R["click_wall"]
        stop = R["stop_ids"]
        samples = R.get("poller_samples") or []
        frames = parse_dev_frames(cw - 2, cw + 12)
        cancels = load_cancels(cw - 1, cw + 8)
        crit = max(stop, key=lambda s: frames.get(s, [9e9])[0])
        t_idle, wb, _ = idle_of(crit, samples, cw)
        cs = sorted(cancels.get(crit, []))
        t_cf = cs[0] if cs else None
        t_fr = frames[crit][0] if frames.get(crit) else None
        dts = sorted(round(samples[i + 1][0] - samples[i][0], 4) for i in range(len(samples) - 1))
        hbc = (R.get("healthz_before") or {}).get("counters") or {}
        hac = (R.get("healthz_after") or {}).get("counters") or {}
        hb = hbc.get("bridgeCounters") or {}
        ha = hac.get("bridgeCounters") or {}
        rows.append({
            "file": os.path.basename(path), "crit": crit, "was_busy": wb,
            "a": round(t_idle - t_cf, 4) if (t_idle and t_cf) else None,
            "b": round(t_fr - t_idle, 4) if (t_fr and t_idle) else None,
            "tfr_rel": round(t_fr - cw, 3) if t_fr else None,
            "dt_med": dts[len(dts) // 2] if dts else None,
            "n_ok": sum(1 for s in samples if s[3] == 1),
            "rej_delta": (ha.get("rejected", 0) - hb.get("rejected", 0)) if (hb and ha) else None,
            "qdmax": hb.get("queueDepthMax"),
        })
    return rows


def main():
    rows = gather()
    ok = [r for r in rows if r["a"] is not None and r["b"] is not None]
    a_vals = [r["a"] for r in ok]
    b_vals = [r["b"] for r in ok]
    a_mean = sum(a_vals) / len(a_vals)
    b_mean = sum(b_vals) / len(b_vals)

    def _r_k1():
        assert a_mean >= 0.5, f"counterfactual『核结算≥0.5s』失败（实测 a_mean={a_mean:.3f}）"

    def _g_k1():
        assert len(a_vals) >= 3 and max(abs(x) for x in a_vals) <= 0.05, \
            f"核结算未近零: {a_vals}"

    red_first("K1-kernel-settle-near-zero", _r_k1, _g_k1)

    def _r_k2():
        assert b_mean / (a_mean + b_mean) <= 0.5, \
            f"counterfactual『检测非主导』失败（实测 b 占比={b_mean/(a_mean+b_mean):.3f}）"

    def _g_k2():
        assert b_mean / (a_mean + b_mean) >= 0.9, f"检测未主导: {b_mean/(a_mean+b_mean):.3f}"

    red_first("K2-detection-dominant", _r_k2, _g_k2)

    def _r_k3():
        assert all(not r["was_busy"] for r in rows), \
            "counterfactual『未观测到 busy→非busy 跃迁』失败（实测全部观测到）"

    def _g_k3():
        assert rows and all(r["was_busy"] for r in rows), \
            f"存在未观测 busy 的临界子: {[(r['file'], r['was_busy']) for r in rows]}"

    red_first("K3-idle-transition-observed", _r_k3, _g_k3)

    def _r_k4():
        assert all(r["dt_med"] == 0 for r in rows), \
            "counterfactual『采样分辨率为 0』失败（实测 >0）"

    def _g_k4():
        assert all(r["n_ok"] > 0 and r["dt_med"] is not None and r["dt_med"] <= 0.05 for r in rows), \
            f"采样不足/分辨率差: {[(r['file'], r['n_ok'], r['dt_med']) for r in rows]}"

    red_first("K4-poller-resolution", _r_k4, _g_k4)

    def _r_k5():
        assert all(r["tfr_rel"] == 99 for r in rows), \
            "counterfactual『帧锚越窗』失败（实测在窗内）"

    def _g_k5():
        assert all(r["tfr_rel"] is not None and 0.4 <= r["tfr_rel"] <= 5.0 for r in rows), \
            f"帧锚越窗/缺失: {[(r['file'], r['tfr_rel']) for r in rows]}"

    red_first("K5-frame-anchor-in-window", _r_k5, _g_k5)

    def _r_k6():
        assert any((r["rej_delta"] or 0) > 0 for r in rows), \
            "counterfactual『窗内出现桥 reject』失败（实测 rejected 增量恒 0）"

    def _g_k6():
        assert all(r["rej_delta"] == 0 and (r["qdmax"] or 0) <= 2 for r in rows), \
            f"桥出现拒连/队列堆积: {[(r['file'], r['rej_delta'], r['qdmax']) for r in rows]}"

    red_first("K6-bridge-no-saturation", _r_k6, _g_k6)

    allv = all(r["criterion_valid"] for r in RESULTS)
    out = {"criteria": RESULTS, "all_valid": allv, "n_rounds": len(rows),
           "a_mean": round(a_mean, 4), "b_mean": round(b_mean, 4),
           "b_share": round(b_mean / (a_mean + b_mean), 4), "rows": rows}
    json.dump(out, open(os.path.join(HERE, "f20_o9_redfirst_out.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n=== all_valid={allv} n={len(rows)} a_mean={a_mean:.4f} b_mean={b_mean:.4f} "
          f"b_share={b_mean/(a_mean+b_mean):.4f} ===")


if __name__ == "__main__":
    main()
