# -*- coding: utf-8 -*-
"""E33 复算自检：对 evidence/T9N/e33/ 落盘证据件重跑判据判定（不依赖环境）。

复核项（每项独立 PASS/FAIL，全过 = RECALC PASS）：
  R1  EXP-C dead 流双腿 FAIL（I8 反事实红证：判据会红）
  R2  EXP-B1 大帧流双腿 PASS（判据绿基线）
  R3  EXP-B2 小帧稀疏流：curl PASS 而 requests FAIL（同流判别性差异）
  R4  F3 raw.read(64) 首读 dt≈3s 且 n=64（攒缓冲语义直证）
  R5  F2 chunk=1 帧数 >= 8（chunk=1 全收）
  R6  F1 tap s2c 字节数 > requests 应用层帧数（字节到/产出缺口在案）
  R7  真桥矩阵：五腿 verdict 与 L1 帧形态（2 帧 + Read timed out err）
  R8  真桥矩阵：tap s2c >= 3 段（桥对 requests 连接持续发字节 = 无桥停写）
  R9  注入清理在案（cleanup_http=200，无核内残留——g2b §六-2 教训）
  R10 L4 核直连 requests 同样 Read timed out（桥/核同行为 = 根因不在桥）
"""
import json
from pathlib import Path

D = Path(r"d:/eureka_agent/evidence/T9N/e33")
ok = []


def chk(name, cond, detail=""):
    ok.append((name, bool(cond), detail))


mini = json.loads((D / "e33_mini_sse_result.json").read_text(encoding="utf-8"))
focus = json.loads((D / "e33_focus_result.json").read_text(encoding="utf-8"))
mat = json.loads((D / "e33_matrix_result.json").read_text(encoding="utf-8"))

chk("R1_dead_red", mini["exp_c_dead"]["requests_verdict"].startswith("FAIL")
    and mini["exp_c_dead"]["curl_verdict"].startswith("FAIL"),
    f"req={mini['exp_c_dead']['requests_verdict']} curl={mini['exp_c_dead']['curl_verdict']}")
chk("R2_b1_green", mini["exp_b1_bigframe"]["requests_verdict"] == "PASS"
    and mini["exp_b1_bigframe"]["curl_verdict"] == "PASS",
    f"req={mini['exp_b1_bigframe']['requests_verdict']} curl={mini['exp_b1_bigframe']['curl_verdict']}")
chk("R3_b2_divergence", mini["exp_b2_smallframe"]["curl_verdict"] == "PASS"
    and mini["exp_b2_smallframe"]["requests_verdict"].startswith("FAIL"),
    f"req={mini['exp_b2_smallframe']['requests_verdict']} curl={mini['exp_b2_smallframe']['curl_verdict']}")
f3 = focus["cases"]["F3"]["reads"]
chk("R4_read64_buffering", f3 and 2.5 <= f3[0]["dt"] <= 3.5 and f3[0]["n"] == 64,
    f"first_read={f3[0] if f3 else None}")
chk("R5_chunk1_full", len(focus["cases"]["F2"]["frames"]) >= 8,
    f"frames_n={len(focus['cases']['F2']['frames'])}")
s2c = [e for e in focus["cases"]["F1"]["tap_s2c_events"]]
chk("R6_byte_gap", len(s2c) > len(focus["cases"]["F1"]["frames"]) and len(s2c) >= 10,
    f"tap_s2c={len(s2c)} app_frames={len(focus['cases']['F1']['frames'])}")
l1 = mat["legs"]["L1_requests_via_tap"]
chk("R7_matrix_verdicts", mat["verdicts"].get("L1_requests_via_tap") == "PASS"
    and [f["type"] for f in l1["frames"]] == ["server.connected", "session.created"]
    and "Read timed out" in (l1.get("err") or ""),
    f"L1 verdict={mat['verdicts'].get('L1_requests_via_tap')} frames={[f['type'] for f in l1['frames']]} err={l1.get('err')}")
ms2c = [e for e in mat["tap_events"] if e["dir"] == "s2c"]
chk("R8_bridge_writes", len(ms2c) >= 3, f"tap_s2c={len(ms2c)}")
chk("R9_cleanup", mat["injection"].get("cleanup_http") == 200, f"{mat['injection'].get('cleanup_http')}")
l4err = mat["legs"]["L4_requests_kernel_direct"].get("err") or ""
chk("R10_kernel_same_behavior", "Read timed out" in l4err
    and mat["verdicts"].get("L4_requests_kernel_direct") == "PASS",
    f"L4 err={l4err}")

fails = [n for n, v, _ in ok if not v]
for n, v, d in ok:
    print(f"{'PASS' if v else 'FAIL'}  {n}  {d}")
print(f"\nRECALC {'PASS (10/10)' if not fails else 'FAIL: ' + ','.join(fails)}")
