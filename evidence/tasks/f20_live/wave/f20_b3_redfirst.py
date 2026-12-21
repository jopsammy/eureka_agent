# -*- coding: utf-8 -*-
"""F20 刺探B · 红先证 / 器械自检（⑤ render 分解 + ③ 桥内占比）。

对本次新增判据做 RED（反事实断言，期望 AssertionError）+ GREEN（正向断言，期望通过）两跑。
数据源 = w11_render_decomp_*.json（⑤）+ f20_b3_bridge_rtt_out.json（③桥路径）+ f20_b3_decomp_out.json（③日志锚）。
用法: python -X utf8 f20_b3_redfirst.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wlib  # noqa: E402


def load(fn):
    p = os.path.join(HERE, fn)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def main():
    rec = {"entry": "F20 刺探B 红先证", "i8": []}

    # ---- ⑤ 数据（run2/run3 有 marks；run1 有 first 无 marks；统一用 first + c2_frames + t_conv）----
    w11 = []
    for p in sorted(glob.glob(os.path.join(HERE, "w11_render_decomp_*.json"))):
        r = json.load(open(p, encoding="utf-8"))
        wr = r.get("watch_read") or {}
        click = (r.get("click") or {}).get("pnow")
        first = wr.get("first")
        t_conv = (r.get("mb2") or {}).get("t_conv")
        c2 = (r.get("c2_frames") or [])
        if click is None or first is None or t_conv is None or not c2:
            continue
        flip_rel = (first - click) / 1000.0
        frame_rel = max(f["rel_s"] for f in c2 if f["rel_s"] <= t_conv + 1.0)
        w11.append({"file": os.path.basename(p), "flip_rel": flip_rel, "t_conv": t_conv,
                    "frame_rel": frame_rel, "product_flip": flip_rel - frame_rel,
                    "label_offset": flip_rel - t_conv, "evals": wr.get("evals"),
                    "pre_conv": (wr.get("pre") or {}).get("conv"),
                    "max_gap": (wr.get("maxGap") or 0) / 1000.0,
                    "marks": wr.get("marks") or []})
    print("w11 usable runs:", len(w11))
    for x in w11:
        print(f"  {x['file']}: frame={x['frame_rel']:.3f} flip={x['flip_rel']:.3f} "
              f"t_conv={x['t_conv']:.3f} product={x['product_flip']:.3f} "
              f"label_offset={x['label_offset']:.3f} evals={x['evals']}")

    brtt = load("f20_b3_bridge_rtt_out.json")
    b3 = load("f20_b3_decomp_out.json")

    # ---------------- RED/GREEN ----------------
    def _r_watch():
        assert all(x["evals"] == 0 for x in w11) if w11 else True, \
            "counterfactual『in-page watcher 从未执行（evals=0）』失败（实测 evals>0）"
    def _g_watch():
        assert w11, "无 w11 可用轮——观测动作未发生"
        for x in w11:
            assert x["evals"] and x["evals"] > 0, f"watcher evals=0：{x['file']}"
            assert x["pre_conv"] is False, f"点击前 pred.conv=True（基线异常）：{x['file']}"
            assert any(m.get("conv") for m in x["marks"]) or x["flip_rel"] > 0, "无收敛标记"
    wlib.red_first(rec, "w11-watcher-observed", _r_watch, _g_watch)

    def _r_offset():
        assert all(x["label_offset"] <= 0 for x in w11), \
            "counterfactual『t_conv 标签不早于真实 DOM 翻转（offset<=0）』失败（实测 offset>0）"
    def _g_offset():
        assert w11, "无数据"
        for x in w11:
            assert x["label_offset"] > 0, \
                f"t_conv 标签未早于真实翻转（offset={x['label_offset']}）：{x['file']}"
    wlib.red_first(rec, "w11-tconv-label-early", _r_offset, _g_offset)

    def _r_product():
        assert all(x["product_flip"] <= 0.05 for x in w11), \
            "counterfactual『C2→DOM 产品翻转≈0（≤50ms）』失败（实测 ~0.5s）"
    def _g_product():
        assert w11, "无数据"
        for x in w11:
            assert x["product_flip"] > 0.1, f"产品翻转过小：{x['file']} {x['product_flip']}"
    wlib.red_first(rec, "w11-product-flip-nontrivial", _r_product, _g_product)

    def _r_bridge_rtt():
        bs = {b["name"]: b for b in (brtt or {}).get("batches", [])}
        bm = bs.get("bridge_bogus_interrupt", {}).get("median_ms", 0)
        km = bs.get("kernel_bogus_abort_direct", {}).get("median_ms", 0)
        assert bm <= km, \
            "counterfactual『桥路径 RTT ≤ 核直连 RTT』失败（实测桥 RTT 远大于核直连）"
    def _g_bridge_rtt():
        bs = {b["name"]: b for b in (brtt or {}).get("batches", [])}
        bm = bs["bridge_bogus_interrupt"]["median_ms"]
        km = bs["kernel_bogus_abort_direct"]["median_ms"]
        dd = (brtt or {}).get("counters_delta") or {}
        assert bm > km * 3, f"桥 RTT 未显著高于核直连：{bm} vs {km}"
        assert dd.get("rejected", 0) == 0, f"桥 rejected≠0：{dd}"
    wlib.red_first(rec, "b3-bridge-overhead-real", _r_bridge_rtt, _g_bridge_rtt)

    def _r_cancel_vs_bridge():
        rows = [r for r in (b3 or {}).get("rows", []) if r.get("role") == "task"
                and r.get("emit_to_bridge_resp") is not None]
        assert rows and all(r["emit_to_bridge_resp"] <= 0 for r in rows), \
            "counterfactual『桥 interrupt 完成早于短路（emit_to_bridge<=0）』失败（实测 >0，即桥 interrupt 在短路之后）"
    def _g_cancel_vs_bridge():
        rows = [r for r in (b3 or {}).get("rows", []) if r.get("role") == "task"
                and r.get("bridge_resp_to_cancel") is not None]
        assert rows, "无 ③ 锚样本"
        pos = sum(1 for r in rows if r["bridge_resp_to_cancel"] < 0)
        assert pos >= len(rows) * 0.6, \
            f"桥 interrupt 完成晚于核 cancel 的比例不足（{pos}/{len(rows)}）——③ 非桥 interrupt 驱动"
    wlib.red_first(rec, "b3-cancel-not-bridge-driven", _r_cancel_vs_bridge, _g_cancel_vs_bridge)

    out = {"w11_runs": w11, "i8": rec["i8"]}
    json.dump(out, open(os.path.join(HERE, "f20_b3_redfirst_out.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    ok = sum(1 for e in rec["i8"] if e["criterion_valid"])
    print(f"\n[I8] criterion_valid {ok}/{len(rec['i8'])}")
    for e in rec["i8"]:
        print(f"  {e['name']:34} red={'P' if e['red']['pass'] else 'F'} green={'P' if e['green']['pass'] else 'F'} valid={e['criterion_valid']}")


if __name__ == "__main__":
    main()
