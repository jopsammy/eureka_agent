# -*- coding: utf-8 -*-
"""F17 R3 离线检出器原型（K-d/K-c 设计判据的区分力验证；非产品实现）。

输入（全部既有产物，只读）：
  - R1 runs: ../f17_r1/run_{A1..B5}.json（79 轮；无 snap_hist → D 判据降级口径）
  - R3 runs: run_{X*,Y*}.json（snap_hist + inject 全量）
  - 桥时间线: pack_{tag}_r{i}/blackbox_*/timeline.jsonl（epoch ms 时轴）
  - R2 产物: ../f17_r2/_jank_out.json（burst_align[].gen.frames_per_delta = F2 数据源）

判据（阈值标定算式见 f17_r3_design.md §一/§二）：
  D_ack  : fire 后 T_ACK=90s 内零受理迹象（n 未增 ∧ st 未变）——在线口径需 snap_hist
  D_div  : processing 持续 ≥ T_DIV=15s ∧ 桥时间线该窗内 idle 证据在场 ∧ 无 message 类事件
  D_self : server.connected(重连) 后 T_SELF=15s 内无 message 事件 ∧ 仍 processing
  D_degraded(R1 无 snap_hist): timeout ∧ end ∈ {processing, error}（悬挂轮检出，口径降级登记）
  F1     : 滑窗 W=2s 帧数 ≥ F_HI=200（=100fps@120Hz×0.83）连续 ≥2 窗 → 翻涌
  F2     : gen 相位 frames_per_delta < 0.5 ∧ delta_n ≥ 10（R2 原判线）

输出：_detector_out.json（全轮全判据机判记录）+ 控制台汇总（区分力：误报/检出）。
"""
import json
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r3")
R1_DIR = Path(r"d:\eureka_agent\test_reports\f17_r1")
R2_JANK = Path(r"d:\eureka_agent\test_reports\f17_r2\_jank_out.json")

# ---- 判据参数（标定算式见设计稿；红先证两跑制会篡改这些值做反事实） ----
T_ACK = 90.0      # = max(fire→核受理)=59.6s (A5-r3, R2§1.1) × 1.5
T_DIV = 15.0      # = 10 × lag p90=1.086s (R2§1.1, n=77) ≈ 11 → 上取 15
T_SELF = 15.0     # 同 D_div 标定逻辑（重连后回补应在秒级；A5-r4 实测反例 176.2s）
F_HI = 200        # 帧/2s = 100fps = 120Hz 物理上限 240 × 0.83（R2 翻涌实测 100~120fps）
F1_MIN_WINDOWS = 2
F1_WIN_MS = 2000.0
FPD_LO = 0.5      # R2 §3.1 原判线（8/75 轮，极值 57 deltas→1 送显）
DELTAS_MIN = 10   # R2 实测塌缩轮 deltas 12~57，短回合排除

MSG_EV_HINTS = ("message", "session.next")   # 受理/流活动证据（message.updated / text.started...）


def fire_epoch_ms(run, rrec):
    """轮 fire 的 epoch ms（R2 时钟桥口径：finished_at − wall_total_s + t_submit）。"""
    from datetime import datetime
    fin = datetime.fromisoformat(run["finished_at"]).timestamp()
    return (fin - run["wall_total_s"] + rrec["t_submit"]) * 1000.0


def load_timeline(pack_dir):
    """pack 目录下最新 blackbox_*/timeline.jsonl → [{seq,atMs,type,summary}]。"""
    if not pack_dir.exists():
        return []
    bb = sorted([d for d in pack_dir.iterdir() if d.is_dir() and d.name.startswith("blackbox_")])
    if not bb:
        return []
    tl = bb[-1] / "timeline.jsonl"
    if not tl.exists():
        return []
    out = []
    for ln in tl.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict) and "atMs" in e:
            out.append(e)
    return out


def find_pack(runs_dir, tag, i):
    return runs_dir / f"pack_{tag}_r{i}"


def is_msg_ev(ev):
    t = str(ev.get("type") or "")
    return any(h in t for h in MSG_EV_HINTS)


def is_idle_ev(ev):
    return ev.get("type") == "session.status" and "idle" in str(ev.get("summary") or "")


def judge_d_ack(rrec):
    """在线口径：T_ACK 时点前可见证据零受理迹象（n 恒定 ∧ st 停在 processing）⇒ 触发。

    修（首跑红先证抓到的边界）：快轮首条 snap 可能已是受理后状态（fb 前无采样），
    受理迹象判据 = 终态可见（st ∈ success/error）∨ n 发生过变化——只看「相邻变化」
    会把快轮误判死窗（X1-r5 假红实证）。"""
    sh = rrec.get("snap_hist") or []
    if not sh:
        return None  # 降级口径另行处理
    at_t = [x for x in sh if x["t"] <= T_ACK]
    if not at_t:
        at_t = sh[:1]
    ns = [x.get("n") for x in at_t]
    sts = [x.get("st") for x in at_t]
    terminal_seen = any(s in ("success", "error") for s in sts)
    n_changed = len({v for v in ns if v is not None}) > 1
    acknowledged = terminal_seen or n_changed
    return not acknowledged


def judge_d_div(rrec, tl, fepoch_ms):
    """processing 持续 ≥ T_DIV ∧ 窗内 idle 证据 ∧ 窗内无 message 类事件。"""
    sh = rrec.get("snap_hist") or []
    if not sh:
        return None
    proc = [x for x in sh if x.get("st") == "processing"]
    if len(proc) < 2:
        return False
    # 最长连续 processing 段（snap 序保持时间序）
    best = (0, None, None)  # (dur, t_start, t_end)
    run_start = None
    prev_t = None
    for x in proc:
        if run_start is None:
            run_start = x["t"]
        elif prev_t is not None and x["t"] - prev_t > 5.0:   # 断档 >5s 视为新段
            dur = prev_t - run_start
            if dur > best[0]:
                best = (dur, run_start, prev_t)
            run_start = x["t"]
        prev_t = x["t"]
    if run_start is not None and prev_t is not None:
        dur = prev_t - run_start
        if dur > best[0]:
            best = (dur, run_start, prev_t)
    dur, t0, t1 = best
    if dur < T_DIV:
        return False
    # 桥时间线窗（epoch ms）
    w0 = fepoch_ms + t0 * 1000.0
    w1 = fepoch_ms + t1 * 1000.0
    in_win = [e for e in tl if w0 <= e["atMs"] <= w1]
    has_idle = any(is_idle_ev(e) for e in in_win)
    no_msg = not any(is_msg_ev(e) for e in in_win)
    return bool(has_idle and no_msg)


def judge_d_self(rrec, tl, fepoch_ms):
    """server.connected 后 T_SELF 内无 message 事件 ∧ 仍 processing。"""
    sh = rrec.get("snap_hist") or []
    if not sh:
        return None
    conns = [e for e in tl if e.get("type") == "server.connected"]
    for c in conns:
        # 重连点须在轮窗内（fire 后）
        t_conn = (c["atMs"] - fepoch_ms) / 1000.0
        if t_conn < 0:
            continue
        # T_SELF 时点仍 processing？
        after = [x for x in sh if x["t"] >= t_conn + T_SELF]
        if not after:
            continue
        ref = after[0]
        if ref.get("st") != "processing":
            continue
        # 窗 [t_conn, t_conn+T_SELF] 内零 message 类事件？
        w0 = c["atMs"]
        w1 = c["atMs"] + T_SELF * 1000.0
        if not any(is_msg_ev(e) for e in tl if w0 <= e["atMs"] <= w1):
            return True
    return False


def judge_d_degraded(rrec):
    """R1 降级口径（无 snap_hist）：timeout ∧ end ∈ {processing, error}。"""
    end = (rrec.get("end_snap") or {}).get("lastStatus")
    return bool(rrec.get("timeout") and end in ("processing", "error"))


def judge_f1(rrec):
    """滑窗 F1_WIN_MS 帧数 ≥ F_HI 的连续窗数 ≥ F1_MIN_WINDOWS → 翻涌触发。"""
    seq = (rrec.get("present") or {}).get("sequence_ts_ms") or []
    if len(seq) < F_HI:
        return {"windows": 0, "trigger": False, "max_frames_in_win": len(seq)}
    hot = 0
    maxcnt = 0
    j0 = 0
    consec = 0
    for j0 in range(len(seq)):
        j = j0
        while j < len(seq) and seq[j] - seq[j0] <= F1_WIN_MS:
            j += 1
        cnt = j - j0
        maxcnt = max(maxcnt, cnt)
        if cnt >= F_HI:
            consec += 1
        else:
            consec = 0
        hot = max(hot, consec)
        if j - 1 > j0:
            # 快进到窗尾，避免 O(n²)（帧序列 ~5k 条）
            pass
    # 上面的 O(n²) 在 5k 帧下 ~25M 次比较可接受（python 稍慢但一次性离线）；
    # 若慢可优化为双指针——离线原型优先正确性。
    return {"windows": hot, "trigger": hot >= F1_MIN_WINDOWS,
            "max_frames_in_win": maxcnt}


def judge_f2_r1(tag, i):
    """R1 轮：读 R2 burst_align gen 相位 fpd。"""
    if not R2_JANK.exists():
        return None
    j = json.loads(R2_JANK.read_text(encoding="utf-8"))
    for rec in j.get("burst_align", []):
        if rec.get("tag") == tag and rec.get("round") == i:
            gen = rec.get("gen") or {}
            dn, fpd = gen.get("delta_n"), gen.get("frames_per_delta")
            if dn is None or fpd is None:
                return {"eval": False, "delta_n": dn, "fpd": fpd}
            return {"eval": True, "delta_n": dn, "fpd": fpd,
                    "trigger": bool(fpd < FPD_LO and dn >= DELTAS_MIN)}
    return None


def judge_f2_r3(rrec, tl, fepoch_ms):
    """R3 轮：简化口径（不分相位）——timeline text.delta 计数 vs 轮帧数。"""
    seq = (rrec.get("present") or {}).get("sequence_ts_ms") or []
    w0 = fepoch_ms
    w1 = fepoch_ms + (rrec.get("wall_s") or 0) * 1000.0
    deltas = sum(1 for e in tl if w0 <= e["atMs"] <= w1 and "text.delta" in str(e.get("type") or ""))
    if deltas < DELTAS_MIN:
        return {"eval": False, "delta_n": deltas, "frames": len(seq)}
    fpd = len(seq) / deltas
    return {"eval": True, "delta_n": deltas, "frames": len(seq), "fpd_simple": round(fpd, 3),
            "trigger": bool(fpd < FPD_LO)}


def detect(runs_override=None, params_override=None):
    """主判定入口。params_override 供红先证反事实篡改阈值。"""
    global T_ACK, T_DIV, T_SELF, F_HI, F1_MIN_WINDOWS, FPD_LO, DELTAS_MIN
    if params_override:
        for k, v in params_override.items():
            globals()[k] = v
    runs = runs_override if runs_override is not None else collect_runs()
    results = []
    for tag, run_dir, run in runs:
        for rrec in run.get("rounds", []):
            i = rrec["i"]
            tl = load_timeline(find_pack(run_dir, tag, i))
            try:
                fems = fire_epoch_ms(run, rrec)
            except Exception:  # noqa: BLE001
                fems = None
            online = bool(rrec.get("snap_hist"))
            row = {
                "tag": tag, "round": i,
                "done": rrec.get("t_done_s") is not None,
                "timeout": bool(rrec.get("timeout")),
                "end_status": (rrec.get("end_snap") or {}).get("lastStatus"),
                "injected": bool(rrec.get("inject")),
                "online_snap": online,
                "d_ack": judge_d_ack(rrec) if online else None,
            }
            if online and fems is not None:
                row["d_div"] = judge_d_div(rrec, tl, fems)
                row["d_self"] = judge_d_self(rrec, tl, fems)
            else:
                row["d_div"] = None
                row["d_self"] = None
            row["d_degraded"] = judge_d_degraded(rrec)
            row["f1"] = judge_f1(rrec)
            if run_dir == R1_DIR:
                row["f2"] = judge_f2_r1(tag, i)
            elif fems is not None:
                row["f2"] = judge_f2_r3(rrec, tl, fems)
            else:
                row["f2"] = None
            # 悬挂判定汇总：在线轮 = D_div/D_self/D_ack 任一；降级轮 = d_degraded
            if online:
                row["hang_detected"] = bool(row["d_ack"] or row["d_div"] or row["d_self"])
            else:
                row["hang_detected"] = bool(row["d_degraded"])
            results.append(row)
    return results


def collect_runs():
    runs = []
    for p in sorted(R1_DIR.glob("run_*.json")):
        tag = p.stem[4:]
        if tag.upper().startswith(("A", "B")):
            runs.append((tag, R1_DIR, json.loads(p.read_text(encoding="utf-8"))))
    for p in sorted(HERE.glob("run_*.json")):
        tag = p.stem[4:]
        if tag.upper().startswith(("X", "Y")):
            runs.append((tag, HERE, json.loads(p.read_text(encoding="utf-8"))))
    return runs


def summarize(results):
    total = len(results)
    normal = [r for r in results if r["done"]]
    hung = [r for r in results if not r["done"]]
    fp = [r for r in normal if r["hang_detected"]]
    tp = [r for r in hung if r["hang_detected"]]
    fn = [r for r in hung if not r["hang_detected"]]
    injected = [r for r in results if r["injected"]]
    inj_hit = [r for r in injected if r["hang_detected"]]
    f1_trig = [r for r in results if (r["f1"] or {}).get("trigger")]
    f2_trig = [r for r in results if r.get("f2") and r["f2"].get("eval") and r["f2"].get("trigger")]
    return {
        "total_rounds": total,
        "normal_rounds": len(normal),
        "hang_rounds": len(hung),
        "false_positive_normal": len(fp),
        "fp_list": [(r["tag"], r["round"]) for r in fp],
        "true_positive_hang": len(tp),
        "tp_list": [(r["tag"], r["round"]) for r in tp],
        "false_negative_hang": len(fn),
        "fn_list": [(r["tag"], r["round"]) for r in fn],
        "injected_rounds": len(injected),
        "injected_detected": len(inj_hit),
        "injected_list": [(r["tag"], r["round"], r["hang_detected"]) for r in injected],
        "f1_trigger_rounds": [(r["tag"], r["round"]) for r in f1_trig],
        "f2_trigger_rounds": [(r["tag"], r["round"]) for r in f2_trig],
    }


def main():
    results = detect()
    s = summarize(results)
    out = {"params": {"T_ACK": T_ACK, "T_DIV": T_DIV, "T_SELF": T_SELF,
                      "F_HI": F_HI, "F1_MIN_WINDOWS": F1_MIN_WINDOWS,
                      "FPD_LO": FPD_LO, "DELTAS_MIN": DELTAS_MIN},
           "summary": s, "rounds": results}
    (HERE / "_detector_out.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
