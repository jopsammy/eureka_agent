# -*- coding: utf-8 -*-
"""F20 刺探B · ③ interrupt 段分解（只读日志锚，跨样本）。

③ 定义（b6_3k3 报告口径）= 短路落盘(dev stdout) → 核 cancel(opencode.log)。
本脚本把 ③ 拆为可观测的日志锚段：
  t_sc        : cherry main 'F20 C1-3 stop short-circuit'（客户端发出 interrupt 前的最近锚）
  t_bridge    : bridge.log 访问行 'POST /api/session/<kid>/interrupt 200'（桥处理完成时刻；uvicorn access=completion）
  t_cancel    : opencode.log 'message=cancel session.id=<kid>'（核 abort 处理落地）
段：
  emit→bridge_resp = t_bridge − t_sc   （客户端发出 + 桥收 + 转发核 + 核回 + 桥应答的 client 侧总往返）
  bridge_resp→cancel = t_cancel − t_bridge（核 cancel 相对桥应答；负值=核先 cancel 后桥才应答）
  bridge_internal  = 独立实测的桥路径 RTT（见 f20_b3_bridge_rtt.py）作为“桥内”上界估计

时钟：dev/bridge 为本地时（UTC+8）；opencode.log 为 UTC。统一转本地秒-日。
用法: python -X utf8 f20_b3_decomp.py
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
DEV = os.path.join(HERE, "..", "env", "start_dev_f20.log")
BRIDGE_LOG = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
OPENCODE_LOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")

TS = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
BRG_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2}):(\d{2}),(\d{3})")
BRG_REQ = re.compile(r'"(POST|GET) (/api/(?:session|governance/child)/([^/]+)/(?:interrupt|status))[^"]*" (\d+)')
OC_CANCEL = re.compile(r"timestamp=(\S+) level=\S+ .*message=cancel session\.id=(\S+)")


def tod(h, mi, s, ms):
    return h * 3600 + mi * 60 + s + ms / 1000.0


def parse_dev_blocks(marker, keys):
    """返回 [(tod, {key: val})]；块 = marker 行 + 后随 JSON 块。"""
    out = []
    lines = open(DEV, encoding="utf-8", errors="replace").read().splitlines()
    i, n = 0, len(lines)
    while i < n:
        L = lines[i]
        if marker in L and L.rstrip().endswith("{"):
            m = TS.search(L)
            blob = [L]
            j, depth = i + 1, L.count("{") - L.count("}")
            while j < n and depth > 0 and j < i + 40:
                blob.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            if m:
                h, mi, s, ms = (int(x) for x in m.groups())
                b = "\n".join(blob)

                def g(k):
                    mm = re.search(k + r"['\"]?\s*:\s*['\"]([^'\"]+)['\"]", b)
                    return mm.group(1) if mm else None

                out.append((tod(h, mi, s, ms), {k: g(k) for k in keys}))
            i = j
            continue
        i += 1
    return out


def local_tod(utc_iso):
    try:
        dt = datetime.datetime.fromisoformat(utc_iso.replace("Z", "+00:00")).astimezone()
        return dt.hour * 3600 + dt.minute * 60 + dt.second + dt.microsecond / 1e6
    except Exception:  # noqa: BLE001
        return None


def scan_bridge():
    """单遍流式扫 bridge.log，只留 /interrupt 业务行。返回 [(tod, kid, endpoint, code)]。"""
    hits = []
    with open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if "/interrupt" not in line:
                continue
            m = BRG_REQ.search(line)
            if not m:
                continue
            tm = BRG_LINE.match(line)
            if not tm:
                continue
            _, h, mi, s, ms = tm.groups()
            hits.append((tod(int(h), int(mi), int(s), int(ms)), m.group(3), m.group(2), m.group(4)))
    return hits


def scan_opencode_cancel():
    hits = []
    with open(OPENCODE_LOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if "message=cancel" not in line:
                continue
            m = OC_CANCEL.search(line)
            if not m:
                continue
            t = local_tod(m.group(1))
            if t is not None:
                hits.append((t, m.group(2)))
    return hits


def lsec_epoch(e):
    d = datetime.datetime.fromtimestamp(e)
    return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6


def main():
    print("scanning bridge.log ...")
    bridge = scan_bridge()
    print(f"  bridge /interrupt business lines: {len(bridge)}")
    print("scanning opencode.log ...")
    cancels = scan_opencode_cancel()
    print(f"  kernel cancel lines: {len(cancels)}")
    scs = parse_dev_blocks("F20 C1-3 stop short-circuit", ["childSessionId", "kernelSessionId"])
    print(f"  dev short-circuit blocks: {len(scs)}")

    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "b63k2_2*.json"))):
        if re.match(r"b63k2_r\d+_", os.path.basename(path)):
            continue
        rec = json.load(open(path, encoding="utf-8"))
        for r in rec.get("rounds", []):
            if not r.get("click") or r.get("pollution"):
                continue
            click = r["click"]["wall"]
            lo = lsec_epoch(click)
            gov = r.get("gov_child")
            k2c = r.get("kernel_to_cherry") or {}
            cancel_rel = (r.get("c1_3") or {}).get("kernel_cancel_rel_s") or {}
            for sid in (r.get("stop_ids") or []):
                role = "gov" if sid == gov else "task"
                # t_sc matching this kernel id (earliest in its window)
                sc = [t for (t, d) in scs if d.get("kernelSessionId") == sid and lo - 1.0 <= t <= lo + 30]
                t_sc = min(sc) if sc else None
                # kernel cancel (earliest in window)
                kc = [t for (t, kid) in cancels if kid == sid and lo - 1.0 <= t <= lo + 30]
                t_kc = min(kc) if kc else None
                # bridge interrupt line: cancel-anchored (bridge completion ≈ just after kernel cancel);
                # pick the kid line closest to t_kc within ±1.0s (multiple interrupts/cascade otherwise confound).
                cand = [t for (t, kid, ep, code) in bridge if kid == sid and t_kc is not None and abs(t - t_kc) <= 1.0]
                t_br = min(cand, key=lambda t: abs(t - t_kc)) if cand else None
                row = {"file": os.path.basename(path), "round": r.get("round"), "role": role,
                       "kid8": sid[-8:],
                       "sc_rel": round(t_sc - lo, 3) if t_sc else None,
                       "br_rel": round(t_br - lo, 3) if t_br else None,
                       "kc_rel": round(t_kc - lo, 3) if t_kc else None,
                       "cancel_rel_report": cancel_rel.get(sid[-8:])}
                if t_sc and t_br:
                    row["emit_to_bridge_resp"] = round(t_br - t_sc, 3)
                if t_br and t_kc:
                    row["bridge_resp_to_cancel"] = round(t_kc - t_br, 3)
                if t_sc and t_kc:
                    row["seg3_total_sc_to_cancel"] = round(t_kc - t_sc, 3)
                rows.append(row)

    print("\n=== per-child ③ anchors (rel to click, s) ===")
    hdr = ["file", "round", "role", "kid8", "sc_rel", "br_rel", "kc_rel", "emit_to_bridge_resp",
           "bridge_resp_to_cancel", "seg3_total_sc_to_cancel"]
    print("\t".join(hdr))
    for x in sorted(rows, key=lambda z: (z["file"], z["round"] or 0, z["role"])):
        print("\t".join(str(x.get(h)) for h in hdr))

    # aggregate task-class (critical) children
    tasks = [x for x in rows if x["role"] == "task" and x.get("emit_to_bridge_resp") is not None]
    print(f"\n=== aggregate task-class (n={len(tasks)}) ===")
    for k in ("emit_to_bridge_resp", "bridge_resp_to_cancel", "seg3_total_sc_to_cancel"):
        vals = sorted(v for v in (x.get(k) for x in tasks) if v is not None)
        if vals:
            print(f"{k}\tmean={sum(vals)/len(vals):.3f}\tmedian={vals[len(vals)//2]:.3f}\tmin={vals[0]:.3f}\tmax={vals[-1]:.3f}")

    out = {"rows": rows, "bridge_interrupt_lines": len(bridge), "kernel_cancel_lines": len(cancels),
           "dev_shortcircuit_blocks": len(scs)}
    p = os.path.join(HERE, "f20_b3_decomp_out.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n[saved]", p)


if __name__ == "__main__":
    main()
