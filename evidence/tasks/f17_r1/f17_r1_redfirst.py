# -*- coding: utf-8 -*-
"""F17 R1 红先证：判据两跑制（RED 反事实断言期望 AssertionError / GREEN 正向期望通过）。

判据覆盖（合成数据静态验证，不依赖真 run）：
  J1 stored==recalc（recompute_stored 复算一致性）
  J2 presented_ordered（送显帧序列有序判据，判据逻辑复刻 = run_arm 内联表达式原样）
  J3 analyze_round_trace 的 t_first_present（fire→mut→首个 ≥mut 送显帧，trace 时钟域）
  J4 raf_healthy 判据（rr_analyze + min(means)<50ms + samples>=60 双条件）
  J5 jank_ratio 以 refresh_budget 为阈（>8.33ms 占比）

任一判据 RED 跑未抛 AssertionError = 判据恒真/无区分力 ⇒ 脚本非零退出（红先证失败）。
复算命令：python f17_r1_redfirst.py
"""
import os
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r1")
os.environ.setdefault("EUREKA_INSTANCE_TAG", "f17")
os.environ.setdefault("EUREKA_RUNTIME_PORTS_FILE",
                      r"d:\eureka_agent\test_reports\runtime_ports_f17.json")
sys.path.insert(0, str(HERE))

from f17_r1_run_arm import (analyze_round_trace, percentile, recompute_stored,  # noqa: E402
                            REFRESH_BUDGET_MS_DEFAULT)
from e1_refreshrate import analyze as rr_analyze  # noqa: E402

RESULTS = []


def run_judge(jid, green_fn, red_fn):
    """两跑制：GREEN 必须通过；RED 必须抛 AssertionError。"""
    out = {"judge": jid}
    try:
        green_fn()
        out["green"] = "PASS"
    except AssertionError as e:
        out["green"] = f"FAIL({e})"
    try:
        red_fn()
        out["red"] = "VACUOUS（未抛 AssertionError——判据恒真！）"
    except AssertionError:
        out["red"] = "PASS（如期 AssertionError）"
    out["ok"] = out["green"] == "PASS" and out["red"].startswith("PASS")
    RESULTS.append(out)
    return out


def mk_marks(fire_us, mut_us, fire_name="f17Xr1fire", mut_name="f17Xr1mut"):
    evs = [{"name": fire_name, "cat": "blink.user_timing", "ts": fire_us, "ph": "R"}]
    if mut_us is not None:
        evs.append({"name": mut_name, "cat": "blink.user_timing", "ts": mut_us, "ph": "R"})
    return evs


def mk_frames(start_us, n, gap_us, name="Display::DrawAndSwap"):
    return [{"name": name, "cat": "cc,viz", "ts": start_us + i * gap_us, "ph": "X", "dur": 1000}
            for i in range(n)]


# ---------------- J1 stored==recalc ----------------
def j1():
    seq = [1000.0 + i * 8.333 for i in range(120)]
    p = {"sequence_ts_ms": seq}
    rc = recompute_stored(p, REFRESH_BUDGET_MS_DEFAULT)
    p["gap_ms"] = rc["gaps"]
    p["jank_ratio"] = rc["jank_ratio"]
    p["frame_gap_p99_ms"] = rc["frame_gap_p99_ms"]

    def green():
        rc2 = recompute_stored(p, REFRESH_BUDGET_MS_DEFAULT)
        assert rc2["jank_ratio"] == p["jank_ratio"] and rc2["gaps"] == p["gap_ms"]

    def red():
        bad = dict(p, jank_ratio=0.7777)
        assert recompute_stored(bad, REFRESH_BUDGET_MS_DEFAULT)["jank_ratio"] == bad["jank_ratio"], \
            "J1-RED"

    return run_judge("J1 stored==recalc", green, red)


# ---------------- J2 presented_ordered ----------------
def j2():
    good = [1000.0, 1008.3, 1016.6, 1025.0]
    bad = [1000.0, 1025.0, 1008.3, 1016.6]

    def green():
        assert good == sorted(good), "J2-GREEN"

    def red():
        assert bad == sorted(bad), "J2-RED"

    return run_judge("J2 presented_ordered", green, red)


# ---------------- J3 t_first_present ----------------
def j3():
    fire_us, mut_us = 1_000_000, 1_050_000
    kept = mk_marks(fire_us, mut_us) + mk_frames(1_060_000, 30, 8333)
    r = analyze_round_trace(kept, "f17Xr1fire", "f17Xr1mut", REFRESH_BUDGET_MS_DEFAULT, len(kept))

    def green():
        assert r["t_first_present_ms"] is not None
        assert abs(r["t_first_present_ms"] - 60.0) < 0.5, f"tfp={r['t_first_present_ms']}"
        assert abs(r["t_fire_to_mut_ms"] - 50.0) < 0.5

    def red():
        assert r["t_first_present_ms"] == 999.0, "J3-RED"

    def red_no_mut():
        """区分力补证：mut mark 缺席 ⇒ t_first_present 必须为 None（非乱给值）。"""
        r2 = analyze_round_trace(mk_marks(fire_us, None) + mk_frames(1_060_000, 30, 8333),
                                 "f17Xr1fire", "f17Xr1mut", REFRESH_BUDGET_MS_DEFAULT, 31)
        assert r2["t_first_present_ms"] is None

    out = run_judge("J3 t_first_present", green, red)
    try:
        red_no_mut()
        out["red_no_mut"] = "PASS（mut 缺席 ⇒ None）"
    except AssertionError:
        out["red_no_mut"] = "FAIL"
        out["ok"] = False
    return out


# ---------------- J4 raf_healthy ----------------
def j4():
    def healthy_of(intervals):
        # 复刻 refresh_probe 的记录结构：samples = rAF tick 数 = intervals+1（页内返回），
        # 非 rr_analyze 输出键（analyze 只给 n=间隔数）。第一版复刻误用 a["samples"] 致 GREEN 假红——
        # 红先证抓到的是复刻保真度缺陷，非生产判据缺陷（修后两跑）。
        a = rr_analyze(intervals)
        means = [a.get("mean_ms")]
        samples = [len(intervals) + 1]
        return bool(means) and min(means) < 50.0 and min(samples) >= 60

    def green():
        assert healthy_of([8.33] * 200) is True, "J4-GREEN"

    def red():
        assert healthy_of([1000.1] * 100) is True, "J4-RED（节流数据应判不健康）"

    return run_judge("J4 raf_healthy", green, red)


# ---------------- J5 jank_ratio ----------------
def j5():
    seq_smooth = [1000.0 + i * 8.3 for i in range(120)]
    seq_janky = [1000.0] + [1000.0 + i * 50.0 for i in range(1, 120)]

    def green():
        rc = recompute_stored({"sequence_ts_ms": seq_smooth}, REFRESH_BUDGET_MS_DEFAULT)
        assert rc["jank_ratio"] is not None and rc["jank_ratio"] < 0.05, rc["jank_ratio"]

    def red():
        rc = recompute_stored({"sequence_ts_ms": seq_janky}, REFRESH_BUDGET_MS_DEFAULT)
        assert rc["jank_ratio"] < 0.05, f"J5-RED（50ms 帧间隔应判高 jank，实得 {rc['jank_ratio']}）"

    return run_judge("J5 jank_ratio", green, red)


# ---------------- percentile 边界 ----------------
def j6():
    def green():
        assert percentile([], 0.99) is None
        assert percentile([5.0], 0.99) == 5.0
        assert percentile([1.0, 3.0], 0.5) == 2.0

    def red():
        assert percentile([1.0, 3.0], 0.5) == 999.0, "J6-RED"

    return run_judge("J6 percentile", green, red)


def main():
    j1(); j2(); j3(); j4(); j5(); j6()
    ok_all = True
    for r in RESULTS:
        line = f"[{r['judge']}] GREEN={r['green']} | RED={r['red']}" + \
               (f" | no_mut={r.get('red_no_mut')}" if "red_no_mut" in r else "")
        print(line)
        ok_all = ok_all and r["ok"]
    print(f"\n红先证总判：{'ALL OK（六判据全具区分力）' if ok_all else 'FAILED（有判据恒真/恒假）'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
