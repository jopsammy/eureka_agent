# -*- coding: utf-8 -*-
"""补丁 v4：
  run_arm：DOM_CHECKS_JS 扩展（menubar/refresh 图标计数）+ INSTRUMENT_DUMP_JS（全量仪器读取，
           end-of-run 落盘；per-round 读取因 fire_pnow 历史缺失而不可用——裁决改用 dump + snap pn 锚）。
  analyzer：自检项分层（C1 不要求 SSE 仪器；C3/C4 要求 dump）/ C5 兜底口径 / Y 分析改用 dump。
"""
from pathlib import Path

C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")


def rep(s, old, new, n=1):
    c = s.count(old)
    assert c == n, f"anchor x{n} != {c}: {old[:80]!r}"
    return s.replace(old, new)


# ---------------- run_arm ----------------
ra = C / "f17_r4c_run_arm.py"
s = ra.read_text(encoding="utf-8")

old_dom = '''# DOM 级收敛断言（收敛文案在场 + 重试钮在场）。
DOM_CHECKS_JS = r"""
(() => {
  try {
    const main = document.querySelector('#messages');
    const txt = main ? (main.innerText || '') : '';
    const hasConvText = /按中断结算|回合中断|回合受理超时/.test(txt);
    const retryBtns = document.querySelectorAll('.group-menu-bar .anticon-reload').length;
    return { hasConvText, retryBtns, textSample: txt.slice(-500) };
  } catch (e) { return { err: String(e).slice(0, 200) }; }
})()
"""'''
new_dom = '''# DOM 级收敛断言（收敛文案在场 + 重试入口在场）。
# 口径（源码勘察）：单条 assistant 消息不构成 multi-model 组 ⇒ 无 .group-menu-bar；
# 重试入口 = MessageMenubar（.menubar，hover 显影但恒在 DOM）中的 lucide RefreshCw 图标
# （MessageMenubar.tsx:747-784 assistant-regenerate ⇒ <RefreshIcon> = lucide RefreshCw）。
DOM_CHECKS_JS = r"""
(() => {
  try {
    const main = document.querySelector('#messages');
    const txt = main ? (main.innerText || '') : '';
    const hasConvText = /按中断结算|回合中断|回合受理超时/.test(txt);
    const retryBtns = document.querySelectorAll('.group-menu-bar .anticon-reload').length;
    const refreshLike = document.querySelectorAll(
      '#messages .lucide-refresh-cw, #messages .anticon-reload').length;
    const menubarN = document.querySelectorAll('#messages .menubar').length;
    const menubarBtns = document.querySelectorAll('#messages .menubar .message-action-button').length;
    return { hasConvText, retryBtns, refreshLike, menubarN, menubarBtns, textSample: txt.slice(-500) };
  } catch (e) { return { err: String(e).slice(0, 200) }; }
})()
"""

# 全量仪器读取（end-of-run 落盘；per-round 读因历史 fire_pnow 缺失不可靠——离线按 snap 锚切片）。
INSTRUMENT_DUMP_JS = r"""
(() => {
  const st = window.__f17r4c;
  if (!st) return { __missing__: true };
  return {
    t0: st.t0, now: Math.round(performance.now()),
    arr: st.arr.slice(-30000), anim: st.anim.slice(-30000),
    disp: Object.assign({}, st.disp), errs: st.errs.slice(-40)
  };
})()
"""'''
s = rep(s, old_dom, new_dom)

s = rep(s, '        rec["end_snap"] = await cdp.ev(SNAP_JS)',
        '''        rec["end_snap"] = await cdp.ev(SNAP_JS)
        try:
            rec["instrument_dump"] = await cdp.ev(INSTRUMENT_DUMP_JS)
        except Exception as _de2:  # noqa: BLE001
            rec["instrument_dump"] = {"__err__": str(_de2)[:200]}''')

ra.write_text(s, encoding="utf-8")
print("run_arm v4 OK")

# ---------------- analyzer ----------------
an = C / "f17_r4c_analyze.py"
a = an.read_text(encoding="utf-8")

a = rep(a, '''def instrument_selfcheck(rec, inj_round):
    checks = {
        "batch_b_code_loaded": bool((rec.get("asserts") or {}).get("batch_b_code_loaded")),
        "bridge_base_url_ok": bool((rec.get("asserts") or {}).get("bridge_base_url_ok")),
        "snap_hist_nonempty": bool(inj_round and len(inj_round.get("snap_hist") or []) > 3),
        "instrument_present": bool(inj_round and isinstance(inj_round.get("instrument"), dict)
                                     and inj_round["instrument"].get("byType") is not None),
        "bridge_probes_visible": len(rec.get("bridge_status_probes") or []) >= 3,
    }
    checks["all_ok"] = all(checks.values())
    return checks''',
        '''def instrument_selfcheck(rec, inj_round, need_instrument=False):
    checks = {
        "batch_b_code_loaded": bool((rec.get("asserts") or {}).get("batch_b_code_loaded")),
        "bridge_base_url_ok": bool((rec.get("asserts") or {}).get("bridge_base_url_ok")),
        "snap_hist_nonempty": bool(inj_round and len(inj_round.get("snap_hist") or []) > 3),
        "bridge_probes_visible": len(rec.get("bridge_status_probes") or []) >= 3,
    }
    if need_instrument:
        dump = rec.get("instrument_dump") or {}
        checks["instrument_dump_present"] = bool(dump and not dump.get("__missing__")
                                                 and not dump.get("__err__"))
    checks["all_ok"] = all(checks.values())
    return checks''')

a = rep(a, "    sc = instrument_selfcheck(rec, r4)\n    out[\"instrument_selfcheck\"] = sc\n    if selfcheck and not sc[\"all_ok\"]:",
        "    sc = instrument_selfcheck(rec, r4, need_instrument=False)\n    out[\"instrument_selfcheck\"] = sc\n    if selfcheck and not sc[\"all_ok\"]:")

a = rep(a, '''    dom = r4.get("dom_checks") or {}
    out["dom_conv_text"] = bool(dom.get("hasConvText"))
    out["dom_retry_btn"] = int(dom.get("retryBtns") or 0)''',
        '''    dom = r4.get("dom_checks") or {}
    out["dom_conv_text"] = bool(dom.get("hasConvText"))
    out["dom_retry_btn"] = max(int(dom.get("retryBtns") or 0), int(dom.get("refreshLike") or 0))
    out["dom_menubar_n"] = int(dom.get("menubarN") or 0)''')

a = rep(a, '''def analyze_c5(rec, label):
    """收敛帧送显时延（XG run r4）：收敛可观测（snap error 采样 pnow）→ 首个送显帧。"""
    r4 = injected_round(rec)
    if not r4:
        return {"verdict": "当前不可判定", "why": "no injected round"}
    snap = r4.get("snap_hist") or []
    present = r4.get("present") or {}
    lt = r4.get("lt") or {}
    fire_pnow = lt.get("fire_pnow")
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    err_pnows = [h.get("pn") for h in snap if h.get("st") == "error" and h.get("pn")]
    if not err_pnows or fire_pnow is None or fire_ts is None or not seq:
        return {"verdict": "当前不可判定", "why": "缺收敛采样或帧序列"}
    t_conv_page = err_pnows[0]
    frames_page = sorted(fire_pnow + (t - fire_ts) for t in seq)
    after = [t for t in frames_page if t >= t_conv_page - 200]
    out = {
        "t_converge_page_ms": t_conv_page,
        "first_frame_after_ms": after[0] if after else None,
        "conv_to_first_frame_ms": round(after[0] - t_conv_page, 1) if after else None,
        "frames_after_converge": len(after),
    }
    out["verdict"] = ("绿" if (after and out["conv_to_first_frame_ms"] is not None
                               and out["conv_to_first_frame_ms"] <= 1500) else "红")
    out["label"] = label
    return out''',
        '''def analyze_c5(rec, label):
    """收敛帧送显时延（XG run r4）：收敛可观测（snap error 采样）→ 首个送显帧。

    口径（fire_pnow 历史缺失的兜底）：收敛 = python 轮询时刻 t_converge_s（fire 相对）；
    帧 = trace 时钟 (frame_ts - fire_mark_ts)/1000（同为 fire 相对）。两钟同率（ms）；
    残差 ≤ 一次轮询（0.6s）+ 一次 eval 时延（~0.1-0.5s），报告时标注。"""
    r4 = injected_round(rec)
    if not r4:
        return {"verdict": "当前不可判定", "why": "no injected round"}
    present = r4.get("present") or {}
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    conv_s = r4.get("t_converge_s")
    if conv_s is None or fire_ts is None or not seq:
        return {"verdict": "当前不可判定", "why": "缺收敛时刻或帧序列"}
    frames_rel = sorted((t - fire_ts) / 1000.0 for t in seq)
    conv_ms = conv_s * 1000.0
    after = [f for f in frames_rel if f * 1000.0 >= conv_ms - 200.0]
    out = {
        "t_converge_rel_fire_ms": round(conv_ms, 1),
        "first_frame_after_ms": round(after[0] * 1000.0, 1) if after else None,
        "conv_to_first_frame_ms": round(after[0] * 1000.0 - conv_ms, 1) if after else None,
        "frames_after_converge": len(after),
        "clock_note": "python 轮询钟 vs trace 钟，残差 ≤0.6s(poll)+eval 时延；仅作量级判读",
    }
    out["verdict"] = ("绿" if (after and out["conv_to_first_frame_ms"] is not None
                               and out["conv_to_first_frame_ms"] <= 1500) else "红")
    out["label"] = label
    return out''')

a = rep(a, '''def analyze_y_round(rec, r):
    """C3/C4 单轮分析：返回 dict（页时钟域，fire_pnow 锚）。"""
    present = r.get("present") or {}
    lt = r.get("lt") or {}
    fire_pnow = lt.get("fire_pnow")
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    inst = r.get("instrument") or {}
    if fire_pnow is None or fire_ts is None or not seq:
        return None
    frames_page = [fire_pnow + (t - fire_ts) for t in seq]
    anim = inst.get("anim") or []
    deltas = inst.get("deltas") or []
    disp = inst.get("disp_diff") or {}''',
        '''def _snap_fire_page(r):
    """由 snap pn 锚估计 fire 的页时钟（fire_pnow 历史缺失的兜底；误差 ≈ 一次轮询/评估）。"""
    snap = r.get("snap_hist") or []
    pts = [(h.get("pn"), h.get("t")) for h in snap if h.get("pn") and h.get("t") is not None]
    if not pts:
        return None
    return min(pn - t * 1000.0 for pn, t in pts)


def analyze_y_round(rec, r, dump):
    """C3/C4 单轮分析：返回 dict（页时钟域；fire 锚 = snap pn 兜底）。"""
    present = r.get("present") or {}
    lt = r.get("lt") or {}
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    if fire_ts is None or not seq or not dump:
        return None
    fire_page = _snap_fire_page(r)
    if fire_page is None:
        return None
    p0 = fire_page - 1000.0
    p1 = fire_page + (r.get("wall_s") or 0) * 1000.0 + 2500.0
    frames_page = [fire_page + (t - fire_ts) for t in seq]
    anim = [x for x in (dump.get("anim") or []) if p0 <= x[0] <= p1]
    deltas = [x for x in (dump.get("arr") or []) if p0 <= x[0] <= p1
              and x[1] in ("sse:text-delta", "sse:reasoning-delta")]
    disp = {}  # dump 为累计值：整轮差分需上次读数；改记 r 内 updateOneBlock 派发（无则 None）''')

a = rep(a, '''def analyze_y(rec, label):
    out = {"label": label, "tag": rec.get("tag"), "rounds": []}
    for r in rec.get("rounds", []):
        a = analyze_y_round(rec, r)
        if a:
            out["rounds"].append(a)''',
        '''def analyze_y(rec, label):
    out = {"label": label, "tag": rec.get("tag"), "rounds": []}
    dump = rec.get("instrument_dump") or {}
    if not dump or dump.get("__missing__") or dump.get("__err__"):
        out["verdict"] = "当前不可判定"
        out["why"] = "instrument_dump 缺席"
        return out
    for r in rec.get("rounds", []):
        a = analyze_y_round(rec, r, dump)
        if a:
            out["rounds"].append(a)''')

an.write_text(a, encoding="utf-8")
print("analyzer v4 OK")
