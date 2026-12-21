# -*- coding: utf-8 -*-
"""F20 O9 判别分析器（只读）。

输入：
  - f20_o9_r{n}_<ts>.json （driver 产出：click_wall / stop_ids / poller_samples / frames）
  - 核 opencode.log        （cancel 行，ISO UTC → epoch）
  - dev stdout             （F20 terminal frame emitted，多行 JSON 块）

对每个受控子（stop_ids）双时间轴对齐：
  t_click    = 点击「终止」墙钟
  t_cancel*  = 核日志 cancel 时刻（first=核首受 abort；last=coordinator 会话流 interrupt）
  t_idle     = 直连核 /session/status 高频采样中，该子 busy→非busy 的真实时刻
  t_frame    = dev stdout C2 终态帧（atMs = Date.now() → epoch）
计算：
  (a) 核结算  = t_idle − t_cancel_first   （核收到 abort → 会话真正 idle；cherry 侧不可压）
  (a')      = t_idle − t_cancel_last    （以 coordinator 自身 abort 为锚，供对照）
  (b) 检测    = t_frame − t_idle          （核 idle → coordinator 观测并发帧；可压）
  ④_总      = t_frame − t_cancel_first   （与既有分段④口径一致）
临界子 = t_frame 最晚者；占比 = (a)/(④)、 (b)/(④)。

用法: python -X utf8 f20_o9_analyze.py
"""
from __future__ import annotations
import datetime
import glob
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
KLOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
DEV = os.path.join(HERE, "..", "env", "start_dev_f20.log")
TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")


def dev_local_to_epoch(ts: str) -> float | None:
    m = TS_RE.search(ts or "")
    if not m:
        return None
    h, mi, s, ms = (int(x) for x in m.groups())
    today = datetime.date.today()
    return datetime.datetime(today.year, today.month, today.day, h, mi, s, ms * 1000).timestamp()


def load_cancels(lo: float, hi: float):
    """返回 {sid: [epoch,...]}（窗口内，run=5d67fb05 即 dev 核）。"""
    out = {}
    with io.open(KLOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if "run=5d67fb05" not in line or "message=cancel" not in line:
                continue
            ts = line[10:34]
            try:
                e = datetime.datetime.fromisoformat(ts).timestamp()
            except Exception:  # noqa: BLE001
                continue
            if not (lo <= e <= hi):
                continue
            m = re.search(r"session\.id=(ses_\w+)", line)
            if m:
                out.setdefault(m.group(1), []).append(e)
    return out


def parse_dev_frames(lo: float, hi: float):
    """解析 dev stdout 的 C2 帧块 → {sid: [epoch,...]}。"""
    out = {}
    lines = io.open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i, n = 0, len(lines)
    while i < n:
        L = lines[i]
        if "F20 terminal frame emitted" in L and L.rstrip().endswith("{"):
            m = TS_RE.search(L)
            blob = [L]
            j, depth = i + 1, L.count("{") - L.count("}")
            while j < n and depth > 0 and j < i + 40:
                blob.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                today = datetime.date.today()
                e = datetime.datetime(today.year, today.month, today.day, h, mi, s, ms * 1000).timestamp()
                if lo <= e <= hi:
                    b = "\n".join(blob)
                    ks = re.search(r"childKernelSessionId['\"]?\s*[:=]\s*['\"]([^'\"]+)", b)
                    if ks:
                        out.setdefault(ks.group(1), []).append(e)
            i = j
            continue
        i += 1
    return out


def idle_of(sid, samples, t_click):
    """返回 (t_idle, was_busy, t_first_busy_after_click) 或 (None, ...)。"""
    win = [s for s in samples if s[0] >= t_click - 0.5]
    flags = [(s[0], (isinstance(s[4], dict) and (s[4].get(sid) == "busy"))) for s in win]
    first_busy = next((t for t, b in flags if b and t >= t_click - 0.5), None)
    if first_busy is None:
        return None, False, None
    # 最后一个 busy 之后的首个非 busy
    last_busy_idx = None
    for idx, (t, b) in enumerate(flags):
        if b:
            last_busy_idx = idx
    for t, b in flags[last_busy_idx + 1:]:
        if not b:
            return t, True, first_busy
    return None, True, first_busy


def main():
    rounds = []
    for path in sorted(glob.glob(os.path.join(HERE, "f20_o9_r[0-9]*.json"))):
        R = json.load(open(path, encoding="utf-8"))
        if not R.get("click_wall") or not R.get("stop_ids"):
            continue
        t_click = R["click_wall"]
        stop_ids = R["stop_ids"]
        samples = R.get("poller_samples") or []
        cancels = load_cancels(t_click - 2, t_click + 10)
        frames = parse_dev_frames(t_click - 2, t_click + 12)
        per = []
        for sid in stop_ids:
            t_idle, was_busy, t_fb = idle_of(sid, samples, t_click)
            cs = sorted(cancels.get(sid, []))
            fs = sorted(frames.get(sid, []))
            t_cf = cs[0] if cs else None
            t_cl = cs[-1] if cs else None
            t_fr = fs[0] if fs else None
            row = {"sid": sid[:16], "was_busy": was_busy, "t_idle_rel": round(t_idle - t_click, 3) if t_idle else None,
                   "n_cancel": len(cs), "t_cf_rel": round(t_cf - t_click, 3) if t_cf else None,
                   "t_cl_rel": round(t_cl - t_click, 3) if t_cl else None,
                   "t_frame_rel": round(t_fr - t_click, 3) if t_fr else None}
            if t_idle and t_cf:
                row["a_settle_first"] = round(t_idle - t_cf, 3)
            if t_idle and t_cl:
                row["a_settle_last"] = round(t_idle - t_cl, 3)
            if t_idle and t_fr:
                row["b_detect"] = round(t_fr - t_idle, 3)
            if t_cf and t_fr:
                row["confirm_total"] = round(t_fr - t_cf, 3)
            per.append(row)
        crit = max([p for p in per if p.get("t_frame_rel") is not None],
                   key=lambda p: p["t_frame_rel"], default=None)
        rounds.append({"file": os.path.basename(path), "t_click_rel_hb": R.get("healthz_before", {}).get("counters", {}).get("bridgeCounters"),
                       "hb": R.get("healthz_before", {}).get("counters", {}).get("bridgeCounters"),
                       "ha": R.get("healthz_after", {}).get("counters", {}).get("bridgeCounters"),
                       "crit": crit, "per": per,
                       "poll_dt_med": _dt_med(samples)})

    # 打印
    for r in rounds:
        print("=" * 70)
        print(r["file"], "| bridgeCounters before:", r["hb"])
        print("  crit:", json.dumps(r["crit"], ensure_ascii=False))
        for p in r["per"]:
            print("   ", json.dumps(p, ensure_ascii=False))
    # 汇总（临界子）
    agg = {}
    for key in ("t_cf_rel", "t_cl_rel", "t_idle_rel", "t_frame_rel",
                "a_settle_first", "a_settle_last", "b_detect", "confirm_total"):
        vals = [r["crit"][key] for r in rounds if r["crit"] and r["crit"].get(key) is not None]
        if vals:
            agg[key] = {"n": len(vals), "mean": round(sum(vals) / len(vals), 3), "vals": vals}
    print("=" * 70)
    print("CRITICAL aggregate:", json.dumps(agg, ensure_ascii=False, indent=1))
    out = {"rounds": rounds, "critical_aggregate": agg}
    json.dump(out, open(os.path.join(HERE, "f20_o9_analysis_out.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("saved -> f20_o9_analysis_out.json")


def _dt_med(samples):
    dts = sorted(round(samples[i + 1][0] - samples[i][0], 4) for i in range(len(samples) - 1))
    return dts[len(dts) // 2] if dts else None


if __name__ == "__main__":
    main()
