# -*- coding: utf-8 -*-
"""F20 t_conv 分段归因分析器（只读）。

把「点停止 -> 界面收敛」t_conv 拆成 5 段（对齐任务书分段定义）：
  ① seg_ipc   : click -> main 进程收到停链（第一个 P2 stopGovernanceChild invoked）
  ② seg_pre   : -> 第一个短路预检落盘（F20 C1-3 stop short-circuit）
  ③ seg_intr  : -> 最慢子内核 cancel（kernel_cancel_rel_s 最大值；会话流 interrupt POST->桥->核 abort）
  ④ seg_conf  : -> 最后一个 C2 终态帧发射（F20 terminal frame emitted；confirm 轮询 + 协调器两停确证）
  ⑤ seg_render: -> t_conv（探针双计数器 DOM 收敛；渲染收口 + 采样量化）

证据源（全只读）：
  - 逐轮 JSON: test_reports/f20_live/wave/b63k2_*.json（probe 产出）
  - dev stdout: test_reports/f20_live/env/start_dev_f20.log（毫秒级）
用法: python -X utf8 f20_seg_attr.py
"""
from __future__ import annotations
import datetime
import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
DEV_LOG = os.path.join(HERE, "..", "env", "start_dev_f20.log")

TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")


def local_sec(epoch: float) -> float:
    dt = datetime.datetime.fromtimestamp(epoch)
    return dt.hour * 3600 + dt.minute * 60 + dt.second + dt.microsecond / 1e6


def parse_dev_log(path):
    """返回 5 类锚点事件的本地秒-of-day 列表 {kind: [sec,...]}。"""
    out = {"ipc": [], "sc": [], "frame": [], "p3": [], "cascade": []}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            kind = None
            if "P2 stopGovernanceChild invoked" in line:
                kind = "ipc"
            elif "F20 C1-3 stop short-circuit" in line:
                kind = "sc"
            elif "F20 terminal frame emitted" in line:
                kind = "frame"
            elif "P3 interruptGovernanceChildConfirmed bridge response" in line:
                kind = "p3"
            elif "F20-E1 cascade stop" in line:
                kind = "cascade"
            if kind is None:
                continue
            m = TS_RE.search(line)
            if not m:
                continue
            h, mi, s, ms = (int(x) for x in m.groups())
            out[kind].append(h * 3600 + mi * 60 + s + ms / 1000.0)
    return out


def in_window(vals, lo, hi):
    return [v for v in vals if lo <= v <= hi]


def load_rounds():
    """收集所有 b63k2 逐轮样本（含 click/mb2/c1_3）。"""
    rounds = []
    for path in sorted(glob.glob(os.path.join(HERE, "b63k2_*.json"))):
        base = os.path.basename(path)
        if re.match(r"b63k2_r\d+_", base):  # 逐轮快照，跳过（run 文件已含 rounds）
            continue
        try:
            rec = json.load(open(path, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[warn] {base}: {e}")
            continue
        for r in rec.get("rounds", []):
            if not r.get("click") or not r.get("mb2"):
                continue
            click = (r.get("click") or {}).get("wall")
            t_conv = (r.get("mb2") or {}).get("t_conv")
            c13 = r.get("c1_3") or {}
            cancel = c13.get("kernel_cancel_rel_s") or {}
            rounds.append({
                "file": base, "round": r.get("round"),
                "click_wall": click, "t_conv": t_conv,
                "polluted": bool(r.get("pollution")),
                "clean": not r.get("pollution"),
                "cancel_rel": cancel,
                "cancel_max": max(cancel.values()) if cancel else None,
                "mb1_dt_ms": (r.get("mb1") or {}).get("anchor_dt_ms"),
                "lifecycle_failed": (c13.get("lifecycle_click_to_failed_s") or {}),
                "raw": r,
            })
    return rounds


def seg_one(rnd, ev):
    click = rnd["click_wall"]
    t_conv = rnd["t_conv"]
    if click is None or t_conv is None:
        return None
    lo = local_sec(click)
    hi = lo + t_conv + 6.0
    t_ipc = in_window(ev["ipc"], lo - 0.5, hi)
    t_sc = in_window(ev["sc"], lo - 0.5, hi)
    t_frame = in_window(ev["frame"], lo - 0.5, hi)
    t_p3 = in_window(ev["p3"], lo - 0.5, hi)
    click_abs = lo
    # C2 终态帧口径：t_frame_conv = t_conv 之前最后一帧（渲染收口的因果锚；t_conv 之后的帧
    # 属 cascade 清理/孙辈冗余发射，非本期 3 子收敛触发源）。同时记录首帧/末帧供审计。
    frames_before = [x for x in t_frame if (x - click_abs) <= t_conv]
    seg = {
        "click": round(click_abs, 3),
        "t_ipc": (round(min(t_ipc) - click_abs, 3) if t_ipc else None),
        "t_sc_first": (round(min(t_sc) - click_abs, 3) if t_sc else None),
        "t_sc_last": (round(max(t_sc) - click_abs, 3) if t_sc else None),
        "cancel_max": rnd["cancel_max"],
        "t_frame_first": (round(min(t_frame) - click_abs, 3) if t_frame else None),
        "t_frame_last": (round(max(t_frame) - click_abs, 3) if t_frame else None),
        "t_frame_conv": (round(max(frames_before) - click_abs, 3) if frames_before else None),
        "n_frame_after_conv": len(t_frame) - len(frames_before),
        "t_p3_last": (round(max(t_p3) - click_abs, 3) if t_p3 else None),
        "n_ipc": len(t_ipc), "n_sc": len(t_sc), "n_frame": len(t_frame), "n_p3": len(t_p3),
        "t_conv": t_conv,
    }
    # 分段
    a1 = seg["t_ipc"]
    a2 = seg["t_sc_first"]
    a3 = seg["cancel_max"]
    a4 = seg["t_frame_conv"]
    seg["seg_ipc"] = round(a1, 3) if a1 is not None else None
    seg["seg_pre"] = round(a2 - a1, 3) if (a1 is not None and a2 is not None) else None
    seg["seg_intr"] = round(a3 - a2, 3) if (a2 is not None and a3 is not None) else None
    seg["seg_conf"] = round(a4 - a3, 3) if (a3 is not None and a4 is not None) else None
    seg["seg_render"] = round(t_conv - a4, 3) if (a4 is not None) else None
    parts = [seg[k] for k in ("seg_ipc", "seg_pre", "seg_intr", "seg_conf", "seg_render")]
    seg["seg_sum"] = round(sum(p for p in parts if p is not None), 3) if all(
        p is not None for p in parts) else None
    seg["resid"] = (round(t_conv - seg["seg_sum"], 3)
                    if seg.get("seg_sum") is not None else None)
    return seg


def main():
    ev = parse_dev_log(DEV_LOG)
    print(f"dev log anchors: ipc={len(ev['ipc'])} sc={len(ev['sc'])} "
          f"frame={len(ev['frame'])} p3={len(ev['p3'])} cascade={len(ev['cascade'])}")
    rounds = load_rounds()
    print(f"loaded rounds: {len(rounds)}")
    rows = []
    for r in rounds:
        s = seg_one(r, ev)
        if s is None:
            continue
        s.update({"file": r["file"], "round": r["round"], "clean": r["clean"],
                  "polluted": r["polluted"], "mb1_dt_ms": r["mb1_dt_ms"]})
        rows.append(s)

    clean = [s for s in rows if s["clean"]]
    print("\n=== per-round segments (clean) ===")
    hdr = ["file", "round", "t_conv", "seg_ipc", "seg_pre", "seg_intr", "seg_conf",
           "seg_render", "seg_sum", "resid", "n_sc"]
    print("\t".join(hdr))
    for s in sorted(clean, key=lambda x: x["t_conv"]):
        print("\t".join(str(s.get(h)) for h in hdr))

    # 汇总
    keys = ["seg_ipc", "seg_pre", "seg_intr", "seg_conf", "seg_render"]
    print("\n=== aggregate (clean, n=%d) ===" % len(clean))
    print("seg\tmean\tmedian\tshare%")
    for k in keys:
        vals = [s[k] for s in clean if s.get(k) is not None]
        if not vals:
            print(f"{k}\tNA")
            continue
        vals_sorted = sorted(vals)
        mean = sum(vals) / len(vals)
        med = (vals_sorted[len(vals_sorted) // 2] if len(vals_sorted) % 2
               else (vals_sorted[len(vals_sorted)//2 - 1] + vals_sorted[len(vals_sorted)//2]) / 2)
        tconv_mean = sum(s["t_conv"] for s in clean) / len(clean)
        print(f"{k}\t{mean:.3f}\t{med:.3f}\t{100*mean/tconv_mean:.1f}")

    tconvs = sorted(s["t_conv"] for s in clean)
    print(f"\nt_conv clean: {[round(x,3) for x in tconvs]}")
    print(f"t_conv mean={sum(tconvs)/len(tconvs):.3f} median={tconvs[len(tconvs)//2]:.3f}")

    out = {"dev_anchor_counts": {k: len(v) for k, v in ev.items()},
           "rows": rows, "clean_n": len(clean), "t_conv_clean": tconvs}
    outp = os.path.join(HERE, "f20_seg_attr_out.json")
    json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nsaved -> {outp}")


if __name__ == "__main__":
    main()
